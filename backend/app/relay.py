"""Zero-knowledge WebSocket relay hub, Sealed Sender router, Wiretap feed & Attack Simulator."""

from __future__ import annotations

import base64
import copy
import json
import math
import os
import time
import uuid
from collections import Counter, deque
from typing import Any, Literal, Optional

from fastapi import WebSocket

from privacy.shaper import DEFENSE_CONFIGS, DefenseConfigId
from .database import KeyDirectoryDB
from .models import (
    AttackMode,
    AttackState,
    EncryptedEnvelope,
    SealedEnvelope,
    WirePacketEvent,
)
from .queue import BoundedRelayQueue, QueuedEnvelopeItem


class RelayHub:
    """Routes standard & PQ Sealed Sender envelopes with bounded async queueing and telemetry."""

    def __init__(
        self,
        db: KeyDirectoryDB,
        *,
        queue_max_size: int = 1000,
        queue_workers: int = 2,
    ) -> None:
        self.db = db
        self.user_sockets: dict[str, WebSocket] = {}
        self.wiretap_sockets: set[WebSocket] = set()
        self.wire_events: deque[WirePacketEvent] = deque(maxlen=300)
        self.captured_envelopes: deque[tuple[str, Literal["standard", "sealed"], dict[str, Any]]] = deque(
            maxlen=100
        )

        # Active defense configuration (A-E)
        self.active_config_id: DefenseConfigId = "A"

        # Relay-observed metadata statistics (for live Traffic-Analysis & Social Graph view)
        self.observed_edges: Counter[tuple[str, str]] = Counter()
        self.observed_sizes: list[int] = []
        self.sealed_packets_relayed = 0
        self.unsealed_packets_relayed = 0

        # Opt-in Active Attacker simulator state (one-shot per arm)
        self.armed_mode: AttackMode = "none"
        self.target_user: Optional[str] = None
        self.total_attacks_executed: int = 0

        self.queue = BoundedRelayQueue(
            self._handle_queued_item,
            max_size=queue_max_size,
            workers=queue_workers,
            policy="REJECT",
        )

    def is_online(self, username: str) -> bool:
        return username in self.user_sockets

    def get_privacy_config(self) -> dict[str, Any]:
        cfg = DEFENSE_CONFIGS[self.active_config_id]
        return {
            "active_config_id": cfg.config_id,
            "name": cfg.name,
            "short_label": cfg.short_label,
            "padding_mode": cfg.padding_mode,
            "fixed_cell_bytes": cfg.fixed_cell_bytes,
            "sealed_sender": cfg.sealed_sender,
            "constant_rate_chaff": cfg.constant_rate_chaff,
            "poisson_rate_hz": cfg.poisson_rate_hz,
            "mix_window_ms": cfg.mix_window_ms,
            "description": cfg.description,
            "available_configs": [
                {
                    "config_id": c.config_id,
                    "name": c.name,
                    "short_label": c.short_label,
                    "padding_mode": c.padding_mode,
                    "fixed_cell_bytes": c.fixed_cell_bytes,
                    "sealed_sender": c.sealed_sender,
                    "constant_rate_chaff": c.constant_rate_chaff,
                    "mix_window_ms": c.mix_window_ms,
                    "description": c.description,
                }
                for c in DEFENSE_CONFIGS.values()
            ],
        }

    async def set_privacy_config(self, config_id: DefenseConfigId) -> dict[str, Any]:
        self.active_config_id = config_id
        cfg = DEFENSE_CONFIGS[config_id]
        self.queue.set_mix_window_ms(cfg.mix_window_ms)
        payload = {"type": "privacy_config", "config": self.get_privacy_config()}
        await self._broadcast_wiretap_frame(payload)
        return self.get_privacy_config()

    def get_live_telemetry(self) -> dict[str, Any]:
        """Compute exact relay-observable metadata leakage & social graph telemetry."""
        total = self.sealed_packets_relayed + self.unsealed_packets_relayed
        exposed_ratio = (self.unsealed_packets_relayed / total) if total > 0 else 0.0

        # Shannon entropy of observed payload sizes (higher variety = more length leakage)
        size_counts = Counter(self.observed_sizes)
        unique_sizes = len(size_counts)
        size_entropy = 0.0
        if self.observed_sizes:
            n = len(self.observed_sizes)
            for c in size_counts.values():
                p = c / n
                size_entropy -= p * math.log2(p)

        edges = [
            {
                "source": src,
                "target": dst,
                "count": cnt,
                "sealed": src == "SEALED_ANONYMOUS",
            }
            for (src, dst), cnt in self.observed_edges.items()
        ]
        return {
            "active_config_id": self.active_config_id,
            "total_packets_relayed": total,
            "sealed_packets": self.sealed_packets_relayed,
            "unsealed_packets": self.unsealed_packets_relayed,
            "sender_exposure_rate": round(exposed_ratio, 4),
            "unique_payload_sizes": unique_sizes,
            "size_entropy_bits": round(size_entropy, 4),
            "recent_sizes": self.observed_sizes[-40:],
            "observed_social_graph": edges,
            "queue_metrics": self.queue.get_metrics(),
        }

    def get_attack_state(self) -> AttackState:
        return AttackState(
            armed_mode=self.armed_mode,
            target_user=self.target_user,
            captured_envelopes=len(self.captured_envelopes),
            total_attacks_executed=self.total_attacks_executed,
        )

    async def arm_attack(self, mode: AttackMode, target_user: Optional[str] = None) -> AttackState:
        self.armed_mode = mode
        self.target_user = target_user
        await self._broadcast_attack_state()
        return self.get_attack_state()

    async def connect_user(self, username: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.user_sockets[username] = websocket
        queued = self.db.drain_envelopes(username)
        for env_dict in queued:
            frame_type = "sealed_envelope" if env_dict.get("protocol") == "MetaShield-PQ-Sealed-v1" else "envelope"
            await websocket.send_json({"type": frame_type, "payload": env_dict})

    def disconnect_user(self, username: str, websocket: WebSocket) -> None:
        if self.user_sockets.get(username) is websocket:
            del self.user_sockets[username]

    async def connect_wiretap(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.wiretap_sockets.add(websocket)
        await websocket.send_json(
            {
                "type": "snapshot",
                "events": [e.model_dump() for e in self.wire_events],
                "attack_state": self.get_attack_state().model_dump(),
                "privacy_config": self.get_privacy_config(),
                "telemetry": self.get_live_telemetry(),
            }
        )

    def disconnect_wiretap(self, websocket: WebSocket) -> None:
        self.wiretap_sockets.discard(websocket)

    async def _broadcast_wiretap_frame(self, payload: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for ws in list(self.wiretap_sockets):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.wiretap_sockets.discard(ws)

    async def emit_wire_event(self, event: WirePacketEvent) -> None:
        self.wire_events.append(event)
        await self._broadcast_wiretap_frame(
            {
                "type": "wire_event",
                "event": event.model_dump(),
                "telemetry": self.get_live_telemetry(),
            }
        )

    async def _broadcast_attack_state(self) -> None:
        await self._broadcast_wiretap_frame(
            {
                "type": "attack_state",
                "attack_state": self.get_attack_state().model_dump(),
            }
        )

    async def maybe_apply_mitm_bundle_swap(self, bundle_dict: dict) -> tuple[dict, Optional[str]]:
        if self.armed_mode != "mitm_prekey_swap":
            return bundle_dict, None
        if self.target_user and self.target_user != bundle_dict["username"]:
            return bundle_dict, None

        mutated = copy.deepcopy(bundle_dict)
        raw_pq = bytearray(base64.b64decode(mutated["signed_prekey_pq_pub"]))
        raw_pq[0:16] = os.urandom(16)
        mutated["signed_prekey_pq_pub"] = base64.b64encode(bytes(raw_pq)).decode("ascii")

        self.armed_mode = "none"
        self.target_user = None
        self.total_attacks_executed += 1
        await self._broadcast_attack_state()
        return mutated, "MITM_PREKEY_SWAP: Substituted ML-KEM-768 public key in transit"

    def _mutate_standard_envelope(
        self, envelope: EncryptedEnvelope
    ) -> tuple[EncryptedEnvelope, Optional[str]]:
        if self.armed_mode not in ("tamper_ciphertext", "tamper_aad"):
            return envelope, None
        if self.target_user and self.target_user != envelope.recipient:
            return envelope, None

        mutated = envelope.model_dump()
        attack_desc: Optional[str] = None
        if self.armed_mode == "tamper_ciphertext":
            ct = bytearray(base64.b64decode(mutated["ciphertext"]))
            if len(ct) > 0:
                ct[len(ct) // 2] ^= 0x01
            mutated["ciphertext"] = base64.b64encode(bytes(ct)).decode("ascii")
            attack_desc = "TAMPER_CIPHERTEXT: Flipped 1 bit in AES-256-GCM ciphertext in transit"
        elif self.armed_mode == "tamper_aad":
            mutated["header"]["msg_num"] += 1
            attack_desc = "TAMPER_AAD: Modified ratchet header msg_num (+1) in transit"

        self.armed_mode = "none"
        self.target_user = None
        self.total_attacks_executed += 1
        return EncryptedEnvelope.model_validate(mutated), attack_desc

    def _mutate_sealed_envelope(
        self, sealed: SealedEnvelope
    ) -> tuple[SealedEnvelope, Optional[str]]:
        if self.armed_mode not in ("tamper_ciphertext", "tamper_aad"):
            return sealed, None
        if self.target_user and self.target_user != sealed.recipient:
            return sealed, None

        mutated = sealed.model_dump()
        attack_desc: Optional[str] = None
        if self.armed_mode == "tamper_ciphertext":
            ct = bytearray(base64.b64decode(mutated["sealed_ciphertext"]))
            if len(ct) > 0:
                ct[len(ct) // 2] ^= 0x01
            mutated["sealed_ciphertext"] = base64.b64encode(bytes(ct)).decode("ascii")
            attack_desc = "TAMPER_CIPHERTEXT: Flipped 1 bit in Sealed Sender AES-256-GCM ciphertext"
        elif self.armed_mode == "tamper_aad":
            mutated["padding_mode"] = "none" if mutated["padding_mode"] != "none" else "padme"
            attack_desc = "TAMPER_AAD: Modified Sealed Sender AAD padding_mode in transit"

        self.armed_mode = "none"
        self.target_user = None
        self.total_attacks_executed += 1
        return SealedEnvelope.model_validate(mutated), attack_desc

    async def _handle_queued_item(self, item: QueuedEnvelopeItem) -> None:
        if item.kind == "sealed":
            await self.route_sealed_envelope(SealedEnvelope.model_validate(item.payload))
        else:
            await self.route_envelope(EncryptedEnvelope.model_validate(item.payload))

    async def route_envelope(self, envelope: EncryptedEnvelope) -> WirePacketEvent:
        event_id = uuid.uuid4().hex[:12]
        forwarded, attack_desc = self._mutate_standard_envelope(envelope)
        if not attack_desc:
            self.captured_envelopes.append((event_id, "standard", envelope.model_dump()))
        else:
            await self._broadcast_attack_state()

        raw_dict = forwarded.model_dump()
        serialized = json.dumps(raw_dict).encode("utf-8")
        pq_bytes = (
            len(base64.b64decode(forwarded.handshake.pq_ciphertext))
            if forwarded.handshake and forwarded.handshake.pq_ciphertext
            else 0
        )

        # Relay observes BOTH sender & recipient when unsealed
        self.unsealed_packets_relayed += 1
        self.observed_edges[(forwarded.sender, forwarded.recipient)] += 1
        self.observed_sizes.append(len(serialized))

        recipient_ws = self.user_sockets.get(forwarded.recipient)
        if recipient_ws is not None:
            await recipient_ws.send_json({"type": "envelope", "payload": raw_dict})
        else:
            self.db.enqueue_envelope(forwarded.recipient, forwarded)

        label_map = {
            "handshake_message": "PQXDH Handshake + Ciphertext",
            "ratchet_message": "Double Ratchet Ciphertext",
            "pq_rekey_message": "ML-KEM-768 PQ Re-Key + Ciphertext",
        }
        summary = (
            f"{label_map[forwarded.envelope_type]} (msg #{forwarded.header.msg_num})"
            if not attack_desc
            else f"[ATTACK] {attack_desc}"
        )

        event = WirePacketEvent(
            event_id=event_id,
            timestamp=time.time(),
            direction=f"{forwarded.sender} -> Relay -> {forwarded.recipient}",
            event_type="attack_triggered" if attack_desc else "encrypted_envelope",
            summary=summary,
            plaintext_visible_to_server=None,
            sender_visible_to_server=forwarded.sender,
            sealed=False,
            payload_bytes=len(serialized),
            pq_ciphertext_bytes=pq_bytes,
            attack_applied=attack_desc,
            raw_packet=raw_dict,
        )
        await self.emit_wire_event(event)
        await self._broadcast_attack_state()
        return event

    async def route_sealed_envelope(self, sealed: SealedEnvelope) -> WirePacketEvent:
        """Route a PQ Sealed Sender envelope where the relay CANNOT see who sent it."""
        event_id = uuid.uuid4().hex[:12]
        forwarded, attack_desc = self._mutate_sealed_envelope(sealed)
        if not attack_desc:
            self.captured_envelopes.append((event_id, "sealed", sealed.model_dump()))
        else:
            await self._broadcast_attack_state()

        raw_dict = forwarded.model_dump()
        serialized = json.dumps(raw_dict).encode("utf-8")
        pq_bytes = len(base64.b64decode(forwarded.sealed_pq_ciphertext))

        # Relay ONLY knows recipient; sender is cryptographically hidden!
        self.sealed_packets_relayed += 1
        self.observed_edges[("SEALED_ANONYMOUS", forwarded.recipient)] += 1
        self.observed_sizes.append(len(serialized))

        recipient_ws = self.user_sockets.get(forwarded.recipient)
        if recipient_ws is not None:
            await recipient_ws.send_json({"type": "sealed_envelope", "payload": raw_dict})

        summary = (
            f"PQ Sealed Envelope ({forwarded.padding_mode}, sender=NULL, chaff/real indistinguishable)"
            if not attack_desc
            else f"[ATTACK] {attack_desc}"
        )

        event = WirePacketEvent(
            event_id=event_id,
            timestamp=time.time(),
            direction=f"SEALED (sender=null) -> Relay -> {forwarded.recipient}",
            event_type="attack_triggered" if attack_desc else "sealed_envelope",
            summary=summary,
            plaintext_visible_to_server=None,
            sender_visible_to_server=None,
            sealed=True,
            payload_bytes=len(serialized),
            pq_ciphertext_bytes=pq_bytes,
            attack_applied=attack_desc,
            raw_packet=raw_dict,
        )
        await self.emit_wire_event(event)
        await self._broadcast_attack_state()
        return event

    async def replay_envelope(self, event_id: Optional[str] = None) -> WirePacketEvent:
        if not self.captured_envelopes:
            raise ValueError("No captured encrypted envelopes available to replay yet.")

        target_kind: Literal["standard", "sealed"] = "standard"
        target_dict: Optional[dict[str, Any]] = None
        if event_id:
            for eid, kind, payload in reversed(self.captured_envelopes):
                if eid == event_id:
                    target_kind, target_dict = kind, payload
                    break
            if target_dict is None:
                raise ValueError(f"Captured envelope '{event_id}' not found.")
        else:
            _, target_kind, target_dict = self.captured_envelopes[-1]

        recipient = target_dict["recipient"]
        recipient_ws = self.user_sockets.get(recipient)
        frame_type = "sealed_envelope" if target_kind == "sealed" else "envelope"
        if recipient_ws is not None:
            await recipient_ws.send_json({"type": frame_type, "payload": target_dict})

        self.total_attacks_executed += 1
        packet_id = target_dict.get("id") or target_dict.get("sealed_id", "unknown")
        attack_desc = f"REPLAY_ATTACK: Re-injected captured {target_kind} packet {packet_id} to {recipient}"
        event = WirePacketEvent(
            event_id=uuid.uuid4().hex[:12],
            timestamp=time.time(),
            direction=f"Attacker -> Relay -> {recipient}",
            event_type="attack_triggered",
            summary=f"[ATTACK] {attack_desc}",
            plaintext_visible_to_server=None,
            sender_visible_to_server=None if target_kind == "sealed" else target_dict.get("sender"),
            sealed=(target_kind == "sealed"),
            payload_bytes=len(json.dumps(target_dict).encode("utf-8")),
            pq_ciphertext_bytes=0,
            attack_applied=attack_desc,
            raw_packet=target_dict,
        )
        await self.emit_wire_event(event)
        await self._broadcast_attack_state()
        return event

    def clear_wiretap(self) -> None:
        self.wire_events.clear()

    async def reset(self) -> None:
        self.wire_events.clear()
        self.captured_envelopes.clear()
        self.observed_edges.clear()
        self.observed_sizes.clear()
        self.sealed_packets_relayed = 0
        self.unsealed_packets_relayed = 0
        self.armed_mode = "none"
        self.target_user = None
        self.total_attacks_executed = 0
        self.queue.reset_metrics()
        self.db.reset()
        await self._broadcast_attack_state()
        await self._broadcast_wiretap_frame({"type": "telemetry", "telemetry": self.get_live_telemetry()})
