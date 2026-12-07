"""FastAPI Zero-Knowledge Post-Quantum Relay Server for MetaShield-PQ."""

from __future__ import annotations

import json
import os
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .database import KeyDirectoryDB
from .models import (
    AttackArmRequest,
    AttackState,
    EncryptedEnvelope,
    PreKeyBundleResponse,
    PreKeyBundleUpload,
    PrivacyConfigUpdate,
    ReplayAttackRequest,
    SealedEnvelope,
    UserSummary,
    WirePacketEvent,
)
from .queue import QueueFullError
from .relay import RelayHub
from .security import verify_admin_access
from .verify import verify_prekey_bundle

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
EVAL_DATA_DIR = PROJECT_ROOT / "data" / "eval"


def create_app(
    db_path: str | Path | None = None,
    *,
    queue_max_size: int | None = None,
    queue_workers: int | None = None,
) -> FastAPI:
    """Application factory with isolated SQLite DB and bounded async relay queue."""
    resolved_db = (
        db_path
        if db_path is not None
        else os.environ.get(
            "METASHIELD_DB_PATH",
            str(Path(__file__).resolve().parent.parent / "metashield_relay.db"),
        )
    )
    q_size = queue_max_size or int(os.environ.get("METASHIELD_QUEUE_MAX_SIZE", "1000"))
    q_workers = queue_workers or int(os.environ.get("METASHIELD_QUEUE_WORKERS", "2"))

    db = KeyDirectoryDB(resolved_db)
    hub = RelayHub(db, queue_max_size=q_size, queue_workers=q_workers)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        await hub.queue.start()
        try:
            yield
        finally:
            await hub.queue.stop()

    app = FastAPI(
        title="MetaShield-PQ Zero-Knowledge & Metadata-Private Relay",
        version="2.0.0",
        description=(
            "Zero-knowledge key directory, PQ Sealed Sender relay, bounded async queue, "
            "and empirical traffic-analysis evaluation API for MetaShield-PQ."
        ),
        lifespan=lifespan,
    )

    default_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]
    extra_origins = [
        o.strip()
        for o in os.environ.get("METASHIELD_CORS_ORIGINS", "").split(",")
        if o.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=default_origins + extra_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Zero-Knowledge-Relay"] = "true"
        return response

    app.state.db = db
    app.state.hub = hub

    @app.get("/health")
    @app.get("/api/health")
    async def health():
        return {
            "status": "ok",
            "service": "MetaShield-PQ Zero-Knowledge & Metadata-Private Relay",
            "version": "2.0.0",
            "protocol": "Hybrid PQXDH (ML-KEM-768 + X25519) + Double Ratchet + PQ Sealed Sender + Padmé",
            "active_defense_config": hub.active_config_id,
            "online_users": len(hub.user_sockets),
            "queue_depth": hub.queue.get_metrics()["queue_depth"],
        }

    @app.post("/api/users/register", response_model=PreKeyBundleResponse)
    async def register_user(bundle: PreKeyBundleUpload):
        try:
            fingerprint = verify_prekey_bundle(bundle)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        registered_at = db.upsert_bundle(bundle, fingerprint)

        raw_dict = bundle.model_dump()
        await hub.emit_wire_event(
            WirePacketEvent(
                event_id=uuid.uuid4().hex[:12],
                timestamp=time.time(),
                direction=f"{bundle.username} -> Relay (PKI)",
                event_type="prekey_upload",
                summary=(
                    f"Registered signed Pre-Key Bundle for {bundle.username} "
                    f"(Ed25519 + X25519 + ML-KEM-768 1,184B pubkey)"
                ),
                plaintext_visible_to_server=None,
                sender_visible_to_server=bundle.username,
                sealed=False,
                payload_bytes=len(json.dumps(raw_dict).encode("utf-8")),
                pq_ciphertext_bytes=0,
                raw_packet={
                    "username": bundle.username,
                    "identity_fingerprint": fingerprint,
                    "identity_sign_pub": bundle.identity_sign_pub,
                    "signed_prekey_dh_pub": bundle.signed_prekey_dh_pub,
                    "signed_prekey_pq_pub_preview": bundle.signed_prekey_pq_pub[:48] + "... (1,184 B)",
                    "signatures_verified_by_relay": True,
                },
            )
        )

        return PreKeyBundleResponse(
            **bundle.model_dump(),
            registered_at=registered_at,
            online=hub.is_online(bundle.username),
        )

    @app.get("/api/users", response_model=list[UserSummary])
    async def list_users():
        rows = db.list_users()
        return [
            UserSummary(
                username=r["username"],
                identity_fingerprint=r["identity_fingerprint"],
                registered_at=r["registered_at"],
                online=hub.is_online(r["username"]),
            )
            for r in rows
        ]

    @app.get("/api/users/{username}/bundle", response_model=PreKeyBundleResponse)
    async def get_user_bundle(username: str, requester: Optional[str] = None):
        row = db.get_bundle(username)
        if row is None:
            raise HTTPException(status_code=404, detail=f"User '{username}' not found")

        bundle_dict = {k: v for k, v in row.items() if k != "identity_fingerprint"}
        served_dict, attack_desc = await hub.maybe_apply_mitm_bundle_swap(bundle_dict)

        who = requester or "Client"
        await hub.emit_wire_event(
            WirePacketEvent(
                event_id=uuid.uuid4().hex[:12],
                timestamp=time.time(),
                direction=f"Relay (PKI) -> {who}",
                event_type="attack_triggered" if attack_desc else "prekey_fetch",
                summary=(
                    f"[ATTACK] {attack_desc}"
                    if attack_desc
                    else f"Served signed Pre-Key Bundle of {username} to {who}"
                ),
                plaintext_visible_to_server=None,
                sender_visible_to_server=None,
                sealed=False,
                payload_bytes=len(json.dumps(served_dict).encode("utf-8")),
                pq_ciphertext_bytes=0,
                attack_applied=attack_desc,
                raw_packet={
                    "target_username": username,
                    "identity_sign_pub": served_dict["identity_sign_pub"],
                    "signed_prekey_dh_pub": served_dict["signed_prekey_dh_pub"],
                    "signed_prekey_pq_pub_preview": served_dict["signed_prekey_pq_pub"][:48] + "...",
                    "tampered_in_transit": bool(attack_desc),
                },
            )
        )

        return PreKeyBundleResponse(**served_dict, online=hub.is_online(username))

    # --- Privacy Defense Configurations & Live Metadata Telemetry ---

    @app.get("/api/privacy/config")
    async def get_privacy_config():
        return hub.get_privacy_config()

    @app.post("/api/privacy/config")
    async def update_privacy_config(req: PrivacyConfigUpdate):
        return await hub.set_privacy_config(req.config_id)

    @app.get("/api/privacy/telemetry")
    async def get_privacy_telemetry():
        return hub.get_live_telemetry()

    # --- Bounded Async Queue Admission & Reliability Endpoints ---

    @app.post("/api/relay/enqueue")
    async def enqueue_envelope_http(payload: dict[str, Any]):
        """Asynchronous HTTP admission with LRU deduplication & HTTP 429 back-pressure."""
        is_sealed = payload.get("protocol") == "MetaShield-PQ-Sealed-v1"
        try:
            if is_sealed:
                parsed = SealedEnvelope.model_validate(payload)
                item_id = parsed.sealed_id
                recipient = parsed.recipient
                kind = "sealed"
            else:
                parsed = EncryptedEnvelope.model_validate(payload)
                item_id = parsed.id
                recipient = parsed.recipient
                kind = "standard"
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Invalid envelope: {exc}") from exc

        try:
            status = await hub.queue.enqueue(item_id, recipient, kind, parsed.model_dump())
        except QueueFullError as exc:
            raise HTTPException(status_code=429, detail=str(exc)) from exc

        return {"status": status, "item_id": item_id, "kind": kind}

    @app.get("/api/relay/queue/metrics")
    async def get_queue_metrics():
        return hub.queue.get_metrics()

    # --- Privileged Admin Endpoints (Constant-Time Admin Key Auth) ---

    @app.get("/api/admin/dead-letter", dependencies=[Depends(verify_admin_access)])
    async def get_dead_letters():
        return {"items": hub.queue.get_dead_letters()}

    @app.post("/api/admin/queue/reset", dependencies=[Depends(verify_admin_access)])
    async def reset_queue_metrics():
        hub.queue.reset_metrics()
        return {"status": "queue_metrics_reset"}

    # --- Wiretap & Active Attacker Simulator ---

    @app.get("/api/wiretap/events", response_model=list[WirePacketEvent])
    async def get_wiretap_events():
        return list(hub.wire_events)

    @app.post("/api/wiretap/clear")
    async def clear_wiretap():
        hub.clear_wiretap()
        return {"status": "cleared"}

    @app.get("/api/attacks/state", response_model=AttackState)
    async def get_attack_state():
        return hub.get_attack_state()

    @app.post("/api/attacks/arm", response_model=AttackState)
    async def arm_attack(req: AttackArmRequest):
        return await hub.arm_attack(req.mode, req.target_user)

    @app.post("/api/attacks/replay", response_model=WirePacketEvent)
    async def replay_attack(req: ReplayAttackRequest):
        try:
            return await hub.replay_envelope(req.event_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/reset")
    async def reset_server():
        await hub.reset()
        return {"status": "reset"}

    # --- Empirical Evaluation & Audit Report Artifacts ---

    @app.get("/api/evaluation/report")
    async def get_evaluation_report():
        """Serve reproducible JSON evaluation artifacts for the Traffic-Analysis Lab & Reports view."""
        ablation_path = EVAL_DATA_DIR / "ablation_report.json"
        bench_path = EVAL_DATA_DIR / "performance_benchmarks.json"
        load_path = EVAL_DATA_DIR / "queue_load_report.json"

        result: dict[str, Any] = {
            "available": ablation_path.exists(),
            "ablation": json.loads(ablation_path.read_text(encoding="utf-8")) if ablation_path.exists() else None,
            "benchmarks": json.loads(bench_path.read_text(encoding="utf-8")) if bench_path.exists() else None,
            "queue_load": json.loads(load_path.read_text(encoding="utf-8")) if load_path.exists() else None,
        }
        return result

    # --- WebSockets ---

    @app.websocket("/ws/chat/{username}")
    async def chat_websocket(websocket: WebSocket, username: str):
        await hub.connect_user(username, websocket)
        try:
            while True:
                data = await websocket.receive_json()
                msg_type = data.get("type")
                if msg_type == "envelope":
                    try:
                        env = EncryptedEnvelope.model_validate(data["payload"])
                    except Exception as exc:
                        await websocket.send_json({"type": "error", "detail": f"Invalid envelope: {exc}"})
                        continue
                    if env.sender != username:
                        await websocket.send_json({"type": "error", "detail": "Sender mismatch for WebSocket session"})
                        continue
                    event = await hub.route_envelope(env)
                    await websocket.send_json({"type": "ack", "envelope_id": env.id, "event_id": event.event_id})
                elif msg_type == "sealed_envelope":
                    try:
                        sealed = SealedEnvelope.model_validate(data["payload"])
                    except Exception as exc:
                        await websocket.send_json({"type": "error", "detail": f"Invalid sealed envelope: {exc}"})
                        continue
                    event = await hub.route_sealed_envelope(sealed)
                    await websocket.send_json(
                        {"type": "ack", "envelope_id": sealed.sealed_id, "event_id": event.event_id}
                    )
                elif msg_type == "ping":
                    await websocket.send_json({"type": "pong", "ts": time.time()})
        except WebSocketDisconnect:
            hub.disconnect_user(username, websocket)
        except Exception:
            hub.disconnect_user(username, websocket)

    @app.websocket("/ws/wiretap")
    async def wiretap_websocket(websocket: WebSocket):
        await hub.connect_wiretap(websocket)
        try:
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            hub.disconnect_wiretap(websocket)
        except Exception:
            hub.disconnect_wiretap(websocket)

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        return JSONResponse(status_code=500, content={"detail": f"Internal error: {exc}"})

    return app


app = create_app()
