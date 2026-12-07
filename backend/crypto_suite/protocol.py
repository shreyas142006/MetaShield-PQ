"""Reference Python implementation of AegisPQ Hybrid PQXDH + Double Ratchet.

Primitives:
- Identity Signing: Ed25519
- Classical DH & Ratchet: X25519
- Post-Quantum KEM: ML-KEM-768 (NIST FIPS 203 via kyber-py)
- KDF: HKDF-SHA256 & HMAC-SHA256
- AEAD: AES-256-GCM with canonical header + PQ ciphertext binding in AAD
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey,
    X25519PublicKey,
)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from kyber_py.ml_kem import ML_KEM_768

DOMAIN_IK_DH = b"AegisPQ-v1-IK-DH:"
DOMAIN_SPK_DH = b"AegisPQ-v1-SPK-DH:"
DOMAIN_SPK_PQ = b"AegisPQ-v1-SPK-PQ:"

MAX_SKIP = 50


class AegisCryptoError(Exception):
    """Base error for AegisPQ cryptographic violations."""


class SignatureVerificationError(AegisCryptoError):
    """Raised when an Ed25519 pre-key signature fails (potential MITM)."""


class TamperDetectedError(AegisCryptoError):
    """Raised when AES-256-GCM tag verification fails (ciphertext or AAD modified)."""


class ReplayAttackError(AegisCryptoError):
    """Raised when a previously processed (dh_pub, msg_num) envelope is replayed."""


def b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def b64d(data: str) -> bytes:
    return base64.b64decode(data)


def hkdf_sha256(salt: bytes, ikm: bytes, info: bytes, length: int) -> bytes:
    return HKDF(
        algorithm=hashes.SHA256(),
        length=length,
        salt=salt,
        info=info,
    ).derive(ikm)


def kdf_rk(rk: bytes, dh_out: bytes) -> tuple[bytes, bytes]:
    out = hkdf_sha256(salt=rk, ikm=dh_out, info=b"AegisPQ-v1-DR-RK", length=64)
    return out[:32], out[32:64]


def kdf_rk_pq(rk: bytes, pq_ss: bytes) -> tuple[bytes, bytes]:
    """Mix ML-KEM-768 shared secret into Root Key and derive a PQ-hardened Chain Key."""
    out = hkdf_sha256(salt=rk, ikm=pq_ss, info=b"AegisPQ-v1-DR-PQ-REKEY", length=64)
    return out[:32], out[32:64]


def kdf_ck_pq(ck: bytes, pq_ss: bytes) -> bytes:
    """Mix ML-KEM-768 shared secret into an active symmetric Chain Key mid-turn."""
    return hkdf_sha256(salt=ck, ikm=pq_ss, info=b"AegisPQ-v1-DR-PQ-CHAIN", length=32)


def kdf_ck(ck: bytes) -> tuple[bytes, bytes, bytes]:
    """Advance symmetric chain key -> (next_ck, aes256_key, gcm_nonce)."""
    next_ck = hmac.new(ck, b"\x02", hashlib.sha256).digest()
    mk_seed = hmac.new(ck, b"\x01", hashlib.sha256).digest()
    material = hkdf_sha256(
        salt=bytes(32), ikm=mk_seed, info=b"AegisPQ-v1-DR-MSG", length=44
    )
    return next_ck, material[:32], material[32:44]


def compute_safety_number(ik_sign_a: bytes, ik_sign_b: bytes) -> str:
    """Compute a 60-digit deterministic Safety Number from two Ed25519 public keys."""
    first, second = sorted([ik_sign_a, ik_sign_b])
    base = hashlib.sha256(b"AegisPQ-v1-SAFETY:" + first + second).digest()
    groups: list[str] = []
    for i in range(12):
        digest = hashlib.sha256(base + bytes([i])).digest()
        val = int.from_bytes(digest[:4], "big") % 100000
        groups.append(f"{val:05d}")
    return " ".join(groups)


def build_aad(
    session_id: str,
    sender: str,
    recipient: str,
    envelope_type: str,
    dh_pub_b64: str,
    prev_chain_len: int,
    msg_num: int,
    pq_rekey_pub_b64: Optional[str],
    pq_ciphertext_b64: Optional[str],
) -> bytes:
    pq_ct_hash = (
        hashlib.sha256(b64d(pq_ciphertext_b64)).hexdigest()
        if pq_ciphertext_b64
        else ""
    )
    canonical = (
        f"AegisPQ-v1|{session_id}|{sender}|{recipient}|{envelope_type}|"
        f"{dh_pub_b64}|{prev_chain_len}|{msg_num}|{pq_rekey_pub_b64 or ''}|{pq_ct_hash}"
    )
    return canonical.encode("utf-8")


def _x25519_pub_bytes(priv: X25519PrivateKey) -> bytes:
    return priv.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )


def _ed25519_pub_bytes(priv: Ed25519PrivateKey) -> bytes:
    return priv.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )


@dataclass
class IdentityBundle:
    """Long-term identity + signed classical/post-quantum pre-keys for a user."""

    username: str
    ik_sign_priv: Ed25519PrivateKey
    ik_dh_priv: X25519PrivateKey
    spk_dh_priv: X25519PrivateKey
    spk_pq_pub: bytes
    spk_pq_priv: bytes

    @classmethod
    def generate(cls, username: str) -> "IdentityBundle":
        ik_sign_priv = Ed25519PrivateKey.generate()
        ik_dh_priv = X25519PrivateKey.generate()
        spk_dh_priv = X25519PrivateKey.generate()
        spk_pq_pub, spk_pq_priv = ML_KEM_768.keygen()
        return cls(
            username=username,
            ik_sign_priv=ik_sign_priv,
            ik_dh_priv=ik_dh_priv,
            spk_dh_priv=spk_dh_priv,
            spk_pq_pub=spk_pq_pub,
            spk_pq_priv=spk_pq_priv,
        )

    @property
    def ik_sign_pub(self) -> bytes:
        return _ed25519_pub_bytes(self.ik_sign_priv)

    @property
    def ik_dh_pub(self) -> bytes:
        return _x25519_pub_bytes(self.ik_dh_priv)

    @property
    def spk_dh_pub(self) -> bytes:
        return _x25519_pub_bytes(self.spk_dh_priv)

    def public_bundle_dict(self) -> dict:
        return {
            "username": self.username,
            "identity_sign_pub": b64e(self.ik_sign_pub),
            "identity_dh_pub": b64e(self.ik_dh_pub),
            "identity_dh_sig": b64e(self.ik_sign_priv.sign(DOMAIN_IK_DH + self.ik_dh_pub)),
            "signed_prekey_dh_pub": b64e(self.spk_dh_pub),
            "signed_prekey_dh_sig": b64e(
                self.ik_sign_priv.sign(DOMAIN_SPK_DH + self.spk_dh_pub)
            ),
            "signed_prekey_pq_pub": b64e(self.spk_pq_pub),
            "signed_prekey_pq_sig": b64e(
                self.ik_sign_priv.sign(DOMAIN_SPK_PQ + self.spk_pq_pub)
            ),
        }


def verify_remote_bundle(bundle: dict) -> None:
    """Verify Ed25519 signatures on a peer's Pre-Key Bundle locally (Zero Trust)."""
    ik_sign_pub = Ed25519PublicKey.from_public_bytes(b64d(bundle["identity_sign_pub"]))
    checks = [
        ("identity_dh_sig", b64d(bundle["identity_dh_sig"]), DOMAIN_IK_DH + b64d(bundle["identity_dh_pub"])),
        (
            "signed_prekey_dh_sig",
            b64d(bundle["signed_prekey_dh_sig"]),
            DOMAIN_SPK_DH + b64d(bundle["signed_prekey_dh_pub"]),
        ),
        (
            "signed_prekey_pq_sig",
            b64d(bundle["signed_prekey_pq_sig"]),
            DOMAIN_SPK_PQ + b64d(bundle["signed_prekey_pq_pub"]),
        ),
    ]
    for field_name, sig, payload in checks:
        try:
            ik_sign_pub.verify(sig, payload)
        except InvalidSignature as exc:
            raise SignatureVerificationError(
                f"MITM Warning: {field_name} failed Ed25519 verification!"
            ) from exc


@dataclass
class DoubleRatchetSession:
    """Hybrid Post-Quantum Double Ratchet session state."""

    session_id: str
    local_user: str
    peer_user: str
    peer_ik_sign_pub: bytes
    root_key: bytes
    dhs_priv: X25519PrivateKey
    dhr_pub: Optional[bytes] = None
    cks: Optional[bytes] = None
    ckr: Optional[bytes] = None
    ns: int = 0
    nr: int = 0
    pn: int = 0
    # Pending initial PQXDH handshake metadata attached to initiator's first message
    pending_handshake: Optional[dict] = None
    # PQ re-keying state
    local_pq_pub: bytes = b""
    local_pq_priv: bytes = b""
    peer_pq_pub: bytes = b""
    # Replay & out-of-order protection
    mk_skipped: dict[tuple[str, int], tuple[bytes, bytes]] = field(default_factory=dict)
    seen_messages: set[tuple[str, int]] = field(default_factory=set)

    @classmethod
    def initiate(
        cls,
        local_id: IdentityBundle,
        peer_bundle: dict,
        session_id: Optional[str] = None,
    ) -> "DoubleRatchetSession":
        """Initiator side (Alice) of Hybrid PQXDH + Double Ratchet."""
        verify_remote_bundle(peer_bundle)

        peer_ik_sign_pub = b64d(peer_bundle["identity_sign_pub"])
        peer_ik_dh_pub = X25519PublicKey.from_public_bytes(b64d(peer_bundle["identity_dh_pub"]))
        peer_spk_dh_pub_bytes = b64d(peer_bundle["signed_prekey_dh_pub"])
        peer_spk_dh_pub = X25519PublicKey.from_public_bytes(peer_spk_dh_pub_bytes)
        peer_spk_pq_pub = b64d(peer_bundle["signed_prekey_pq_pub"])

        ek_priv = X25519PrivateKey.generate()
        ek_pub_bytes = _x25519_pub_bytes(ek_priv)

        dh1 = local_id.ik_dh_priv.exchange(peer_spk_dh_pub)
        dh2 = ek_priv.exchange(peer_ik_dh_pub)
        dh3 = ek_priv.exchange(peer_spk_dh_pub)
        pq_ss, pq_ct = ML_KEM_768.encaps(peer_spk_pq_pub)

        ikm = dh1 + dh2 + dh3 + pq_ss
        rk0 = hkdf_sha256(
            salt=bytes(32), ikm=ikm, info=b"AegisPQ-v1-PQXDH-RK", length=32
        )

        # Initialize Alice's sending ratchet by performing one DH step against Bob's SPK_dh
        dhs_priv = X25519PrivateKey.generate()
        rk1, cks = kdf_rk(rk0, dhs_priv.exchange(peer_spk_dh_pub))

        sid = session_id or uuid.uuid4().hex[:16]
        pending_hs = {
            "sender_identity_sign_pub": b64e(local_id.ik_sign_pub),
            "sender_identity_dh_pub": b64e(local_id.ik_dh_pub),
            "sender_ephemeral_dh_pub": b64e(ek_pub_bytes),
            "pq_ciphertext": b64e(pq_ct),
        }

        return cls(
            session_id=sid,
            local_user=local_id.username,
            peer_user=peer_bundle["username"],
            peer_ik_sign_pub=peer_ik_sign_pub,
            root_key=rk1,
            dhs_priv=dhs_priv,
            dhr_pub=peer_spk_dh_pub_bytes,
            cks=cks,
            ckr=None,
            pending_handshake=pending_hs,
            local_pq_pub=local_id.spk_pq_pub,
            local_pq_priv=local_id.spk_pq_priv,
            peer_pq_pub=peer_spk_pq_pub,
        )

    @classmethod
    def accept_from_envelope(
        cls, local_id: IdentityBundle, envelope: dict
    ) -> tuple["DoubleRatchetSession", str]:
        """Responder side (Bob) of Hybrid PQXDH + Double Ratchet; decrypts first message."""
        hs = envelope.get("handshake")
        if not hs:
            raise AegisCryptoError("Initial envelope missing PQXDH handshake metadata")

        peer_ik_sign_pub = b64d(hs["sender_identity_sign_pub"])
        peer_ik_dh_pub = X25519PublicKey.from_public_bytes(b64d(hs["sender_identity_dh_pub"]))
        peer_ek_dh_pub = X25519PublicKey.from_public_bytes(b64d(hs["sender_ephemeral_dh_pub"]))
        pq_ct = b64d(hs["pq_ciphertext"])

        dh1 = local_id.spk_dh_priv.exchange(peer_ik_dh_pub)
        dh2 = local_id.ik_dh_priv.exchange(peer_ek_dh_pub)
        dh3 = local_id.spk_dh_priv.exchange(peer_ek_dh_pub)
        pq_ss = ML_KEM_768.decaps(local_id.spk_pq_priv, pq_ct)

        ikm = dh1 + dh2 + dh3 + pq_ss
        rk0 = hkdf_sha256(
            salt=bytes(32), ikm=ikm, info=b"AegisPQ-v1-PQXDH-RK", length=32
        )

        session = cls(
            session_id=envelope["session_id"],
            local_user=local_id.username,
            peer_user=envelope["sender"],
            peer_ik_sign_pub=peer_ik_sign_pub,
            root_key=rk0,
            dhs_priv=local_id.spk_dh_priv,
            dhr_pub=None,
            cks=None,
            ckr=None,
            local_pq_pub=local_id.spk_pq_pub,
            local_pq_priv=local_id.spk_pq_priv,
            peer_pq_pub=b64d(envelope["header"]["pq_rekey_pub"])
            if envelope["header"].get("pq_rekey_pub")
            else b"",
        )
        plaintext = session.decrypt(envelope)
        return session, plaintext

    def encrypt(self, plaintext: str, trigger_pq_rekey: bool = False) -> dict:
        """Encrypt a message using the Double Ratchet (optionally with ML-KEM-768 PQ re-key)."""
        handshake_meta: Optional[dict] = None
        env_type = "ratchet_message"

        if self.pending_handshake is not None:
            handshake_meta = self.pending_handshake
            self.pending_handshake = None
            env_type = "handshake_message"
        elif trigger_pq_rekey and self.peer_pq_pub and self.dhr_pub:
            pq_ss, pq_ct = ML_KEM_768.encaps(self.peer_pq_pub)
            if self.ns == 0:
                # Start of turn: mix ML-KEM-768 secret directly into Root Key & Sending Chain
                self.root_key, self.cks = kdf_rk_pq(self.root_key, pq_ss)
            else:
                # Mid-turn burst: mix ML-KEM-768 secret into active Sending Chain Key
                if self.cks is None:
                    raise AegisCryptoError("Sending chain key not initialized")
                self.cks = kdf_ck_pq(self.cks, pq_ss)
            env_type = "pq_rekey_message"
            handshake_meta = {
                "sender_identity_sign_pub": "",
                "sender_identity_dh_pub": "",
                "sender_ephemeral_dh_pub": b64e(_x25519_pub_bytes(self.dhs_priv)),
                "pq_ciphertext": b64e(pq_ct),
            }

        if self.cks is None:
            raise AegisCryptoError("Sending chain key not initialized")

        self.cks, msg_key, nonce = kdf_ck(self.cks)
        msg_num = self.ns
        self.ns += 1

        dh_pub_b64 = b64e(_x25519_pub_bytes(self.dhs_priv))
        # Only transmit our 1,184-byte ML-KEM-768 pubkey during handshake or PQ re-key turns
        pq_rekey_pub_b64 = (
            b64e(self.local_pq_pub)
            if (self.local_pq_pub and env_type in ("handshake_message", "pq_rekey_message"))
            else None
        )
        pq_ct_b64 = handshake_meta["pq_ciphertext"] if handshake_meta else None

        aad = build_aad(
            session_id=self.session_id,
            sender=self.local_user,
            recipient=self.peer_user,
            envelope_type=env_type,
            dh_pub_b64=dh_pub_b64,
            prev_chain_len=self.pn,
            msg_num=msg_num,
            pq_rekey_pub_b64=pq_rekey_pub_b64,
            pq_ciphertext_b64=pq_ct_b64,
        )

        ciphertext = AESGCM(msg_key).encrypt(nonce, plaintext.encode("utf-8"), aad)

        return {
            "id": uuid.uuid4().hex[:12],
            "session_id": self.session_id,
            "sender": self.local_user,
            "recipient": self.peer_user,
            "timestamp": time.time(),
            "envelope_type": env_type,
            "header": {
                "dh_pub": dh_pub_b64,
                "prev_chain_len": self.pn,
                "msg_num": msg_num,
                "pq_rekey_pub": pq_rekey_pub_b64,
            },
            "handshake": handshake_meta,
            "nonce": b64e(nonce),
            "ciphertext": b64e(ciphertext),
        }

    def _skip_message_keys(self, until: int) -> None:
        if self.ckr is None or self.dhr_pub is None:
            return
        if self.nr + MAX_SKIP < until:
            raise AegisCryptoError("Too many skipped messages")
        dhr_b64 = b64e(self.dhr_pub)
        while self.nr < until:
            self.ckr, mk, nonce = kdf_ck(self.ckr)
            self.mk_skipped[(dhr_b64, self.nr)] = (mk, nonce)
            self.nr += 1

    def _dh_ratchet(self, peer_dh_pub_bytes: bytes, pq_ss: Optional[bytes] = None) -> None:
        self.pn = self.ns
        self.ns = 0
        self.nr = 0
        self.dhr_pub = peer_dh_pub_bytes
        peer_dh_key = X25519PublicKey.from_public_bytes(peer_dh_pub_bytes)
        self.root_key, self.ckr = kdf_rk(
            self.root_key, self.dhs_priv.exchange(peer_dh_key)
        )
        if pq_ss is not None:
            # Mix ML-KEM-768 shared secret into Root Key and Receiving Chain Key
            self.root_key, self.ckr = kdf_rk_pq(self.root_key, pq_ss)
        self.dhs_priv = X25519PrivateKey.generate()
        self.root_key, self.cks = kdf_rk(
            self.root_key, self.dhs_priv.exchange(peer_dh_key)
        )

    def decrypt(self, envelope: dict) -> str:
        """Decrypt and authenticate an envelope; rejects replays and tampered packets."""
        header = envelope["header"]
        dh_pub_b64: str = header["dh_pub"]
        msg_num: int = header["msg_num"]
        prev_chain_len: int = header["prev_chain_len"]
        pq_rekey_pub_b64: Optional[str] = header.get("pq_rekey_pub")
        hs = envelope.get("handshake")
        pq_ct_b64 = hs["pq_ciphertext"] if hs else None

        msg_key_id = (dh_pub_b64, msg_num)
        if msg_key_id in self.seen_messages:
            raise ReplayAttackError(
                f"Replay attack blocked: envelope ({dh_pub_b64[:10]}..., msg #{msg_num}) already processed"
            )

        aad = build_aad(
            session_id=envelope["session_id"],
            sender=envelope["sender"],
            recipient=envelope["recipient"],
            envelope_type=envelope["envelope_type"],
            dh_pub_b64=dh_pub_b64,
            prev_chain_len=prev_chain_len,
            msg_num=msg_num,
            pq_rekey_pub_b64=pq_rekey_pub_b64,
            pq_ciphertext_b64=pq_ct_b64,
        )
        ct_bytes = b64d(envelope["ciphertext"])

        # 1. Check skipped message keys (out-of-order delivery)
        if msg_key_id in self.mk_skipped:
            mk, expected_nonce = self.mk_skipped[msg_key_id]
            try:
                pt = AESGCM(mk).decrypt(expected_nonce, ct_bytes, aad)
            except InvalidTag as exc:
                raise TamperDetectedError(
                    "AES-256-GCM authentication tag failed (ciphertext or AAD tampered!)"
                ) from exc
            del self.mk_skipped[msg_key_id]
            self.seen_messages.add(msg_key_id)
            return pt.decode("utf-8")

        # Snapshot mutable ratchet state so tampered packets CANNOT corrupt session state!
        snap_rk = self.root_key
        snap_dhs = self.dhs_priv
        snap_dhr = self.dhr_pub
        snap_cks = self.cks
        snap_ckr = self.ckr
        snap_ns = self.ns
        snap_nr = self.nr
        snap_pn = self.pn
        snap_skipped = dict(self.mk_skipped)

        try:
            peer_dh_bytes = b64d(dh_pub_b64)
            pq_ss: Optional[bytes] = None
            if envelope["envelope_type"] == "pq_rekey_message" and pq_ct_b64:
                pq_ss = ML_KEM_768.decaps(self.local_pq_priv, b64d(pq_ct_b64))

            did_dh_ratchet = False
            if self.dhr_pub != peer_dh_bytes:
                self._skip_message_keys(prev_chain_len)
                self._dh_ratchet(peer_dh_bytes, pq_ss=pq_ss)
                did_dh_ratchet = True

            self._skip_message_keys(msg_num)
            if self.ckr is None:
                raise AegisCryptoError("Receiving chain key not initialized")

            if not did_dh_ratchet and pq_ss is not None:
                # Mid-turn PQ re-key: mix ML-KEM-768 secret into active Receiving Chain Key
                self.ckr = kdf_ck_pq(self.ckr, pq_ss)

            self.ckr, mk, expected_nonce = kdf_ck(self.ckr)
            self.nr += 1

            try:
                pt = AESGCM(mk).decrypt(expected_nonce, ct_bytes, aad)
            except InvalidTag as exc:
                raise TamperDetectedError(
                    "AES-256-GCM authentication tag failed (ciphertext or AAD tampered!)"
                ) from exc

            if pq_rekey_pub_b64:
                self.peer_pq_pub = b64d(pq_rekey_pub_b64)
            self.seen_messages.add(msg_key_id)
            return pt.decode("utf-8")
        except Exception:
            # Roll back state on any decryption/auth error!
            self.root_key = snap_rk
            self.dhs_priv = snap_dhs
            self.dhr_pub = snap_dhr
            self.cks = snap_cks
            self.ckr = snap_ckr
            self.ns = snap_ns
            self.nr = snap_nr
            self.pn = snap_pn
            self.mk_skipped = snap_skipped
            raise
