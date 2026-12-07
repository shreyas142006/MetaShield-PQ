"""Server-side cryptographic validation for uploaded public pre-key bundles."""

from __future__ import annotations

import base64
import hashlib
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .models import PreKeyBundleUpload

DOMAIN_IK_DH = b"AegisPQ-v1-IK-DH:"
DOMAIN_SPK_DH = b"AegisPQ-v1-SPK-DH:"
DOMAIN_SPK_PQ = b"AegisPQ-v1-SPK-PQ:"

ED25519_PUB_LEN = 32
ED25519_SIG_LEN = 64
X25519_PUB_LEN = 32
MLKEM768_PUB_LEN = 1184


def _decode_b64_exact(value: str, expected_len: int, field_name: str) -> bytes:
    try:
        raw = base64.b64decode(value, validate=True)
    except Exception as exc:
        raise ValueError(f"{field_name}: invalid base64 encoding") from exc
    if len(raw) != expected_len:
        raise ValueError(
            f"{field_name}: expected {expected_len} bytes, got {len(raw)}"
        )
    return raw


def verify_prekey_bundle(bundle: PreKeyBundleUpload) -> str:
    """Verify key lengths and Ed25519 signatures on a PreKeyBundleUpload.

    Returns the short hex fingerprint of the user's Ed25519 identity key.
    Note: Clients MUST STILL verify these signatures locally to defend against a
    compromised relay server.
    """
    ik_sign_bytes = _decode_b64_exact(
        bundle.identity_sign_pub, ED25519_PUB_LEN, "identity_sign_pub"
    )
    ik_dh_bytes = _decode_b64_exact(
        bundle.identity_dh_pub, X25519_PUB_LEN, "identity_dh_pub"
    )
    ik_dh_sig = _decode_b64_exact(
        bundle.identity_dh_sig, ED25519_SIG_LEN, "identity_dh_sig"
    )
    spk_dh_bytes = _decode_b64_exact(
        bundle.signed_prekey_dh_pub, X25519_PUB_LEN, "signed_prekey_dh_pub"
    )
    spk_dh_sig = _decode_b64_exact(
        bundle.signed_prekey_dh_sig, ED25519_SIG_LEN, "signed_prekey_dh_sig"
    )
    spk_pq_bytes = _decode_b64_exact(
        bundle.signed_prekey_pq_pub, MLKEM768_PUB_LEN, "signed_prekey_pq_pub"
    )
    spk_pq_sig = _decode_b64_exact(
        bundle.signed_prekey_pq_sig, ED25519_SIG_LEN, "signed_prekey_pq_sig"
    )

    pub_key = Ed25519PublicKey.from_public_bytes(ik_sign_bytes)

    checks = [
        ("identity_dh_sig", ik_dh_sig, DOMAIN_IK_DH + ik_dh_bytes),
        ("signed_prekey_dh_sig", spk_dh_sig, DOMAIN_SPK_DH + spk_dh_bytes),
        ("signed_prekey_pq_sig", spk_pq_sig, DOMAIN_SPK_PQ + spk_pq_bytes),
    ]
    for name, sig, msg in checks:
        try:
            pub_key.verify(sig, msg)
        except InvalidSignature as exc:
            raise ValueError(f"{name}: Ed25519 signature verification failed") from exc

    return hashlib.sha256(ik_sign_bytes).hexdigest()[:16].upper()
