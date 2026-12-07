"""Security property tests for AegisPQ Hybrid PQXDH + Double Ratchet."""

from __future__ import annotations

import base64
import copy
import pytest

from crypto_suite.protocol import (
    DoubleRatchetSession,
    IdentityBundle,
    ReplayAttackError,
    SignatureVerificationError,
    TamperDetectedError,
    compute_safety_number,
)


def test_full_pqxdh_and_bidirectional_double_ratchet():
    alice = IdentityBundle.generate("alice")
    bob = IdentityBundle.generate("bob")

    # Safety numbers must match identically on both sides
    assert compute_safety_number(alice.ik_sign_pub, bob.ik_sign_pub) == compute_safety_number(
        bob.ik_sign_pub, alice.ik_sign_pub
    )

    s_alice = DoubleRatchetSession.initiate(alice, bob.public_bundle_dict())
    env1 = s_alice.encrypt("Hello Bob, secured with ML-KEM-768 + X25519!")
    assert env1["envelope_type"] == "handshake_message"

    s_bob, pt1 = DoubleRatchetSession.accept_from_envelope(bob, env1)
    assert pt1 == "Hello Bob, secured with ML-KEM-768 + X25519!"

    # Multiple messages in a row + ping-pong DH ratchet turns
    env2 = s_bob.encrypt("Hi Alice! DH Ratchet step #1.")
    assert env2["envelope_type"] == "ratchet_message"
    assert s_alice.decrypt(env2) == "Hi Alice! DH Ratchet step #1."

    env3 = s_alice.encrypt("Message #2 from Alice")
    env4 = s_alice.encrypt("Message #3 from Alice")
    # Deliver out of order!
    assert s_bob.decrypt(env4) == "Message #3 from Alice"
    assert s_bob.decrypt(env3) == "Message #2 from Alice"


def test_mid_session_pq_rekey_rotates_root_key():
    alice = IdentityBundle.generate("alice")
    bob = IdentityBundle.generate("bob")

    s_alice = DoubleRatchetSession.initiate(alice, bob.public_bundle_dict())
    env1 = s_alice.encrypt("Init")
    s_bob, _ = DoubleRatchetSession.accept_from_envelope(bob, env1)

    env2 = s_bob.encrypt("Reply")
    assert s_alice.decrypt(env2) == "Reply"

    rk_before = s_alice.root_key
    env_rekey = s_alice.encrypt("Fresh ML-KEM-768 encapsulation!", trigger_pq_rekey=True)
    assert env_rekey["envelope_type"] == "pq_rekey_message"
    assert len(base64.b64decode(env_rekey["handshake"]["pq_ciphertext"])) == 1088
    assert s_alice.root_key != rk_before

    assert s_bob.decrypt(env_rekey) == "Fresh ML-KEM-768 encapsulation!"
    # Continue chatting seamlessly after PQ re-key, plus test mid-turn burst PQ re-key!
    env_after = s_bob.encrypt("Post-rekey confirmation")
    assert s_alice.decrypt(env_after) == "Post-rekey confirmation"
    env_burst_rekey = s_bob.encrypt("Mid-turn PQ rekey!", trigger_pq_rekey=True)
    assert s_alice.decrypt(env_burst_rekey) == "Mid-turn PQ rekey!"


def test_ciphertext_bit_flip_detected_and_state_preserved():
    alice = IdentityBundle.generate("alice")
    bob = IdentityBundle.generate("bob")

    s_alice = DoubleRatchetSession.initiate(alice, bob.public_bundle_dict())
    env1 = s_alice.encrypt("Hello")
    s_bob, _ = DoubleRatchetSession.accept_from_envelope(bob, env1)

    env2 = s_alice.encrypt("Transfer $500")
    tampered = copy.deepcopy(env2)
    ct = bytearray(base64.b64decode(tampered["ciphertext"]))
    ct[len(ct) // 2] ^= 0x01
    tampered["ciphertext"] = base64.b64encode(bytes(ct)).decode("ascii")

    with pytest.raises(TamperDetectedError):
        s_bob.decrypt(tampered)

    # Session state must roll back cleanly so the legitimate envelope still decrypts!
    assert s_bob.decrypt(env2) == "Transfer $500"


def test_aad_header_tampering_detected():
    alice = IdentityBundle.generate("alice")
    bob = IdentityBundle.generate("bob")

    s_alice = DoubleRatchetSession.initiate(alice, bob.public_bundle_dict())
    env1 = s_alice.encrypt("Hello")
    s_bob, _ = DoubleRatchetSession.accept_from_envelope(bob, env1)

    env2 = s_alice.encrypt("Authentic header")
    tampered = copy.deepcopy(env2)
    tampered["header"]["msg_num"] += 1

    with pytest.raises(TamperDetectedError):
        s_bob.decrypt(tampered)


def test_replay_attack_blocked():
    alice = IdentityBundle.generate("alice")
    bob = IdentityBundle.generate("bob")

    s_alice = DoubleRatchetSession.initiate(alice, bob.public_bundle_dict())
    env1 = s_alice.encrypt("Authorize payment")
    s_bob, pt1 = DoubleRatchetSession.accept_from_envelope(bob, env1)
    assert pt1 == "Authorize payment"

    with pytest.raises(ReplayAttackError):
        s_bob.decrypt(env1)


def test_mitm_prekey_swap_caught_by_ed25519_signature():
    alice = IdentityBundle.generate("alice")
    bob = IdentityBundle.generate("bob")
    bundle = bob.public_bundle_dict()

    # Attacker replaces ML-KEM-768 public key in transit
    raw_pq = bytearray(base64.b64decode(bundle["signed_prekey_pq_pub"]))
    raw_pq[0] ^= 0xFF
    bundle["signed_prekey_pq_pub"] = base64.b64encode(bytes(raw_pq)).decode("ascii")

    with pytest.raises(SignatureVerificationError):
        DoubleRatchetSession.initiate(alice, bundle)
