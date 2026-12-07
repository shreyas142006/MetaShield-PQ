"""Pydantic v2 data models for MetaShield-PQ relay protocol, Sealed Sender, and Wire Inspector."""

from __future__ import annotations

import re
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator

USERNAME_RE = re.compile(r"^[A-Za-z0-9_-]{2,32}$")
DefenseConfigId = Literal["A", "B", "C", "D", "E"]


class PreKeyBundleUpload(BaseModel):
    """Public-key bundle uploaded by a client. Private keys never leave the client."""

    username: str = Field(..., min_length=2, max_length=32)
    identity_sign_pub: str = Field(..., description="Base64 32-byte Ed25519 public key")
    identity_dh_pub: str = Field(..., description="Base64 32-byte X25519 identity public key")
    identity_dh_sig: str = Field(..., description="Base64 64-byte Ed25519 signature over IK_dh")
    signed_prekey_dh_pub: str = Field(..., description="Base64 32-byte X25519 signed pre-key")
    signed_prekey_dh_sig: str = Field(..., description="Base64 64-byte Ed25519 signature over SPK_dh")
    signed_prekey_pq_pub: str = Field(..., description="Base64 1184-byte ML-KEM-768 encapsulation key")
    signed_prekey_pq_sig: str = Field(..., description="Base64 64-byte Ed25519 signature over SPK_pq")

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        if not USERNAME_RE.match(v):
            raise ValueError("Username must be 2-32 alphanumeric, underscore, or hyphen characters")
        return v


class PreKeyBundleResponse(PreKeyBundleUpload):
    registered_at: float
    online: bool = False


class UserSummary(BaseModel):
    username: str
    identity_fingerprint: str
    registered_at: float
    online: bool


class RatchetHeader(BaseModel):
    dh_pub: str = Field(..., description="Base64 32-byte ephemeral X25519 ratchet public key")
    prev_chain_len: int = Field(..., ge=0)
    msg_num: int = Field(..., ge=0)
    pq_rekey_pub: Optional[str] = Field(
        default=None,
        description="Optional fresh base64 1184-byte ML-KEM-768 key for PQ ratcheting",
    )


class HandshakeMetadata(BaseModel):
    sender_identity_sign_pub: str
    sender_identity_dh_pub: str
    sender_ephemeral_dh_pub: str
    pq_ciphertext: str = Field(..., description="Base64 1088-byte ML-KEM-768 ciphertext")


class EncryptedEnvelope(BaseModel):
    """Standard unsealed E2EE envelope routed through the zero-knowledge relay."""

    id: str
    session_id: str
    sender: str
    recipient: str
    timestamp: float
    envelope_type: Literal["handshake_message", "ratchet_message", "pq_rekey_message"]
    header: RatchetHeader
    handshake: Optional[HandshakeMetadata] = None
    nonce: str = Field(..., description="Base64 12-byte AES-256-GCM nonce")
    ciphertext: str = Field(..., description="Base64 AES-256-GCM ciphertext + 16-byte auth tag")


class SealedEnvelope(BaseModel):
    """Post-Quantum Sealed Sender outer envelope: relay NEVER sees sender or chaff status."""

    sealed_id: str
    protocol: Literal["MetaShield-PQ-Sealed-v1"] = "MetaShield-PQ-Sealed-v1"
    sender: None = None
    recipient: str
    timestamp: float
    padding_mode: Literal["none", "padme", "fixed_cell"] = "fixed_cell"
    sealed_ek_pub: str = Field(..., description="Base64 32-byte ephemeral X25519 pubkey")
    sealed_pq_ciphertext: str = Field(..., description="Base64 1088-byte ML-KEM-768 ciphertext")
    sealed_ciphertext: str = Field(..., description="Base64 AES-256-GCM sealed payload + 16B tag")


class PrivacyConfigUpdate(BaseModel):
    config_id: DefenseConfigId


AttackMode = Literal["none", "tamper_ciphertext", "tamper_aad", "mitm_prekey_swap"]


class AttackArmRequest(BaseModel):
    mode: AttackMode
    target_user: Optional[str] = None


class AttackState(BaseModel):
    armed_mode: AttackMode = "none"
    target_user: Optional[str] = None
    captured_envelopes: int = 0
    total_attacks_executed: int = 0


class ReplayAttackRequest(BaseModel):
    event_id: Optional[str] = None


class WirePacketEvent(BaseModel):
    """Exact server/network observation emitted to the Live Wire Inspector."""

    event_id: str
    timestamp: float
    direction: str
    event_type: Literal[
        "prekey_upload",
        "prekey_fetch",
        "encrypted_envelope",
        "sealed_envelope",
        "attack_triggered",
    ]
    summary: str
    plaintext_visible_to_server: None = None
    sender_visible_to_server: Optional[str] = None
    sealed: bool = False
    payload_bytes: int
    pq_ciphertext_bytes: int = 0
    attack_applied: Optional[str] = None
    raw_packet: dict[str, Any]
