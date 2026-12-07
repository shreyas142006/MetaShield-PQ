"""Integration tests for FastAPI Zero-Knowledge Relay & Attack Simulator."""

from __future__ import annotations

import base64
from fastapi.testclient import TestClient

from app.main import create_app
from crypto_suite.protocol import (
    DoubleRatchetSession,
    IdentityBundle,
    ReplayAttackError,
    SignatureVerificationError,
    TamperDetectedError,
)


def make_client() -> TestClient:
    return TestClient(create_app(db_path=":memory:"))


def test_register_verify_and_e2ee_websocket_relay():
    client = make_client()
    alice = IdentityBundle.generate("alice")
    bob = IdentityBundle.generate("bob")

    r_a = client.post("/api/users/register", json=alice.public_bundle_dict())
    assert r_a.status_code == 200
    r_b = client.post("/api/users/register", json=bob.public_bundle_dict())
    assert r_b.status_code == 200

    # Reject forged pre-key bundle at registration
    forged = bob.public_bundle_dict()
    raw_dh = bytearray(base64.b64decode(forged["signed_prekey_dh_pub"]))
    raw_dh[0] ^= 0xAA
    forged["signed_prekey_dh_pub"] = base64.b64encode(bytes(raw_dh)).decode("ascii")
    assert client.post("/api/users/register", json=forged).status_code == 400

    # Alice fetches Bob's bundle, initiates PQXDH, and sends over WebSocket
    bundle_resp = client.get("/api/users/bob/bundle", params={"requester": "alice"})
    assert bundle_resp.status_code == 200
    s_alice = DoubleRatchetSession.initiate(alice, bundle_resp.json())

    with client.websocket_connect("/ws/chat/alice") as ws_a, client.websocket_connect(
        "/ws/chat/bob"
    ) as ws_b:
        env = s_alice.encrypt("Zero-knowledge relay test!")
        ws_a.send_json({"type": "envelope", "payload": env})
        ack = ws_a.receive_json()
        assert ack["type"] == "ack"

        delivered = ws_b.receive_json()
        assert delivered["type"] == "envelope"
        s_bob, pt = DoubleRatchetSession.accept_from_envelope(bob, delivered["payload"])
        assert pt == "Zero-knowledge relay test!"

        # Verify wiretap recorded plaintext_visible_to_server = None
        events = client.get("/api/wiretap/events").json()
        env_events = [e for e in events if e["event_type"] == "encrypted_envelope"]
        assert len(env_events) == 1
        assert env_events[0]["plaintext_visible_to_server"] is None
        assert env_events[0]["pq_ciphertext_bytes"] == 1088


def test_attack_simulator_tamper_replay_and_mitm():
    client = make_client()
    alice = IdentityBundle.generate("alice")
    bob = IdentityBundle.generate("bob")
    client.post("/api/users/register", json=alice.public_bundle_dict())
    client.post("/api/users/register", json=bob.public_bundle_dict())

    # 1. MITM Pre-Key Swap Attack
    arm = client.post("/api/attacks/arm", json={"mode": "mitm_prekey_swap"}).json()
    assert arm["armed_mode"] == "mitm_prekey_swap"
    swapped_bundle = client.get("/api/users/bob/bundle", params={"requester": "alice"}).json()
    try:
        DoubleRatchetSession.initiate(alice, swapped_bundle)
        assert False, "Expected SignatureVerificationError on MITM pre-key swap"
    except SignatureVerificationError:
        pass

    # Clean handshake succeeds after one-shot MITM attack disarms
    clean_bundle = client.get("/api/users/bob/bundle", params={"requester": "alice"}).json()
    s_alice = DoubleRatchetSession.initiate(alice, clean_bundle)

    with client.websocket_connect("/ws/chat/alice") as ws_a, client.websocket_connect(
        "/ws/chat/bob"
    ) as ws_b:
        env1 = s_alice.encrypt("Message 1")
        ws_a.send_json({"type": "envelope", "payload": env1})
        ws_a.receive_json()
        delivered1 = ws_b.receive_json()["payload"]
        s_bob, pt1 = DoubleRatchetSession.accept_from_envelope(bob, delivered1)
        assert pt1 == "Message 1"

        # 2. Tamper Ciphertext Attack
        client.post("/api/attacks/arm", json={"mode": "tamper_ciphertext"})
        env2 = s_alice.encrypt("Tampered payload")
        ws_a.send_json({"type": "envelope", "payload": env2})
        ws_a.receive_json()
        delivered2 = ws_b.receive_json()["payload"]
        try:
            s_bob.decrypt(delivered2)
            assert False, "Expected TamperDetectedError"
        except TamperDetectedError:
            pass

        # 3. Replay Attack (automatically replays last untampered delivered envelope = env1)
        replay_resp = client.post("/api/attacks/replay", json={})
        assert replay_resp.status_code == 200
        replayed_env1 = ws_b.receive_json()["payload"]
        try:
            s_bob.decrypt(replayed_env1)
            assert False, "Expected ReplayAttackError"
        except ReplayAttackError:
            pass
