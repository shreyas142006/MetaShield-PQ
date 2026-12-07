"""Post-Quantum Sealed Sender (X25519 + ML-KEM-768 outer anonymous routing envelope).

Hides sender identity, envelope type, ratchet metadata, and chaff-vs-real status
from the relay server and passive network eavesdroppers.
"""

from __future__ import annotations

import hashlib
import json
import time
import uuid
from typing import Any, Optional

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey,
    X25519PublicKey,
)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from kyber_py.ml_kem import ML_KEM_768

from crypto_suite.protocol import (
    IdentityBundle,
    TamperDetectedError,
    b64d,
    b64e,
    hkdf_sha256,
)
from .padding import PaddingMode, pad_payload, unpad_payload

SEALED_INFO = b"MetaShield-v1-PQ-SEALED-SENDER"


def _build_sealed_aad(recipient: str, ek_pub_b64: str, pq_ct_b64: str, padding_mode: str) -> bytes:
    pq_hash = hashlib.sha256(b64d(pq_ct_b64)).hexdigest()
    return f"MetaShield-v1-SEAL|{recipient}|{ek_pub_b64}|{pq_hash}|{padding_mode}".encode("utf-8")


def seal_envelope(
    inner_envelope: Optional[dict[str, Any]],
    recipient: str,
    recipient_spk_dh_pub: bytes,
    recipient_spk_pq_pub: bytes,
    *,
    is_chaff: bool = False,
    padding_mode: PaddingMode = "fixed_cell",
    fixed_cell_bytes: int = 4096,
) -> dict[str, Any]:
    """Wrap an E2EE envelope (or decoy chaff) in a Post-Quantum Sealed Sender shell.

    The relay server observes ONLY `recipient` and opaque fixed-size ciphertext:
    `sender` is literally None on the wire.
    """
    inner_record = {
        "is_chaff": is_chaff,
        "envelope": None if is_chaff else inner_envelope,
        "pad_ts": time.time(),
    }
    raw_inner = json.dumps(inner_record, separators=(",", ":")).encode("utf-8")
    padded_inner = pad_payload(
        raw_inner,
        mode=padding_mode,
        min_bytes=1024,
        fixed_cell_bytes=fixed_cell_bytes,
    )

    ek_priv = X25519PrivateKey.generate()
    ek_pub_bytes = ek_priv.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    peer_dh = X25519PublicKey.from_public_bytes(recipient_spk_dh_pub)
    dh_shared = ek_priv.exchange(peer_dh)
    pq_shared, pq_ct = ML_KEM_768.encaps(recipient_spk_pq_pub)

    material = hkdf_sha256(
        salt=bytes(32),
        ikm=dh_shared + pq_shared,
        info=SEALED_INFO,
        length=44,
    )
    seal_key, seal_nonce = material[:32], material[32:44]
    ek_pub_b64 = b64e(ek_pub_bytes)
    pq_ct_b64 = b64e(pq_ct)

    aad = _build_sealed_aad(recipient, ek_pub_b64, pq_ct_b64, padding_mode)
    sealed_ct = AESGCM(seal_key).encrypt(seal_nonce, padded_inner, aad)

    return {
        "sealed_id": uuid.uuid4().hex[:12],
        "protocol": "MetaShield-PQ-Sealed-v1",
        "sender": None,  # Zero-knowledge: relay NEVER sees sender identity!
        "recipient": recipient,
        "timestamp": time.time(),
        "padding_mode": padding_mode,
        "sealed_ek_pub": ek_pub_b64,
        "sealed_pq_ciphertext": pq_ct_b64,
        "sealed_ciphertext": b64e(sealed_ct),
    }


def unseal_envelope(
    local_id: IdentityBundle,
    sealed: dict[str, Any],
) -> tuple[bool, Optional[dict[str, Any]]]:
    """Unseal a Post-Quantum Sealed Sender envelope.

    Returns `(is_chaff, inner_envelope_dict)`.
    """
    recipient = sealed["recipient"]
    padding_mode: PaddingMode = sealed.get("padding_mode", "fixed_cell")
    ek_pub_b64 = sealed["sealed_ek_pub"]
    pq_ct_b64 = sealed["sealed_pq_ciphertext"]
    sealed_ct = b64d(sealed["sealed_ciphertext"])

    ek_pub = X25519PublicKey.from_public_bytes(b64d(ek_pub_b64))
    dh_shared = local_id.spk_dh_priv.exchange(ek_pub)
    pq_shared = ML_KEM_768.decaps(local_id.spk_pq_priv, b64d(pq_ct_b64))

    material = hkdf_sha256(
        salt=bytes(32),
        ikm=dh_shared + pq_shared,
        info=SEALED_INFO,
        length=44,
    )
    seal_key, seal_nonce = material[:32], material[32:44]
    aad = _build_sealed_aad(recipient, ek_pub_b64, pq_ct_b64, padding_mode)

    try:
        padded_inner = AESGCM(seal_key).decrypt(seal_nonce, sealed_ct, aad)
    except InvalidTag as exc:
        raise TamperDetectedError(
            "Sealed Sender AES-256-GCM tag failed (outer metadata or ciphertext tampered!)"
        ) from exc

    raw_inner = unpad_payload(padded_inner, mode=padding_mode)
    record = json.loads(raw_inner.decode("utf-8"))
    if record.get("is_chaff"):
        return True, None
    return False, record.get("envelope")
