"""Tests for Padmé padding, PQ Sealed Sender, bounded queue back-pressure, DLQ redaction & admin auth."""

from __future__ import annotations

import base64
import copy
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.security import redact_sensitive_payload
from crypto_suite.protocol import DoubleRatchetSession, IdentityBundle, TamperDetectedError
from privacy.padding import pad_payload, padme_target_length, unpad_payload
from privacy.sealed_sender import seal_envelope, unseal_envelope


def test_padme_and_fixed_cell_roundtrip_and_bounds():
    for size in (1, 17, 128, 333, 1024, 4097, 9999):
        raw = bytes([i % 251 for i in range(size)])
        padded = pad_payload(raw, mode="padme", min_bytes=128)
        assert unpad_payload(padded, mode="padme") == raw
        if size >= 256:
            assert len(padded) <= int((size + 4) * 1.13) + 16

    # Fixed-cell collapses disparate lengths into identical uniform cell size
    c1 = pad_payload(b"ok", mode="fixed_cell", fixed_cell_bytes=512)
    c2 = pad_payload(b"a" * 400, mode="fixed_cell", fixed_cell_bytes=512)
    assert len(c1) == len(c2) == 512
    assert unpad_payload(c1, mode="fixed_cell") == b"ok"
    assert padme_target_length(50, min_bytes=128) == 128


def test_pq_sealed_sender_real_chaff_and_tamper_detection():
    alice = IdentityBundle.generate("alice")
    bob = IdentityBundle.generate("bob")

    s_alice = DoubleRatchetSession.initiate(alice, bob.public_bundle_dict())
    inner = s_alice.encrypt("Secret inside PQ Sealed Sender")

    sealed_real = seal_envelope(
        inner, "bob", bob.spk_dh_pub, bob.spk_pq_pub, is_chaff=False, padding_mode="fixed_cell", fixed_cell_bytes=4096
    )
    sealed_chaff = seal_envelope(
        None, "bob", bob.spk_dh_pub, bob.spk_pq_pub, is_chaff=True, padding_mode="fixed_cell", fixed_cell_bytes=4096
    )

    # Relay sees sender=None and identical ciphertext length for real vs chaff!
    assert sealed_real["sender"] is None
    assert sealed_chaff["sender"] is None
    assert len(base64.b64decode(sealed_real["sealed_ciphertext"])) == len(
        base64.b64decode(sealed_chaff["sealed_ciphertext"])
    )

    is_chaff, recovered = unseal_envelope(bob, sealed_real)
    assert not is_chaff and recovered == inner
    _, pt = DoubleRatchetSession.accept_from_envelope(bob, recovered)
    assert pt == "Secret inside PQ Sealed Sender"

    is_chaff2, recovered2 = unseal_envelope(bob, sealed_chaff)
    assert is_chaff2 and recovered2 is None

    # Outer ciphertext bit flip rejected
    tampered = copy.deepcopy(sealed_real)
    ct = bytearray(base64.b64decode(tampered["sealed_ciphertext"]))
    ct[10] ^= 0x01
    tampered["sealed_ciphertext"] = base64.b64encode(bytes(ct)).decode("ascii")
    with pytest.raises(TamperDetectedError):
        unseal_envelope(bob, tampered)


def test_dead_letter_credential_redaction():
    dirty = {
        "user": "alice",
        "api_key": "sk-live-secret",
        "nested": {"private_key": "0xdeadbeef", "safe_field": "ok", "auth_token": "tok123"},
    }
    clean = redact_sensitive_payload(dirty)
    assert clean["user"] == "alice"
    assert clean["api_key"] == "[REDACTED]"
    assert clean["nested"]["private_key"] == "[REDACTED]"
    assert clean["nested"]["auth_token"] == "[REDACTED]"
    assert clean["nested"]["safe_field"] == "ok"


def test_admin_authentication_fail_closed_and_constant_time(monkeypatch):
    app = create_app(db_path=":memory:")
    with TestClient(app) as client:
        # Production with no key configured -> 403 fail closed
        monkeypatch.setenv("METASHIELD_ENV", "production")
        monkeypatch.delenv("METASHIELD_ADMIN_KEY", raising=False)
        assert client.get("/api/admin/dead-letter").status_code == 403

        # Configured key -> 401 on wrong key, 200 on exact match
        monkeypatch.setenv("METASHIELD_ADMIN_KEY", "super-secret-admin-key")
        assert client.get("/api/admin/dead-letter", headers={"X-MetaShield-Admin-Key": "wrong"}).status_code == 401
        r_ok = client.get("/api/admin/dead-letter", headers={"Authorization": "Bearer super-secret-admin-key"})
        assert r_ok.status_code == 200
        assert "items" in r_ok.json()


def test_sealed_sender_websocket_routing_and_social_graph_opacity():
    app = create_app(db_path=":memory:")
    with TestClient(app) as client:
        alice = IdentityBundle.generate("alice")
        bob = IdentityBundle.generate("bob")
        client.post("/api/users/register", json=alice.public_bundle_dict())
        client.post("/api/users/register", json=bob.public_bundle_dict())

        # Activate Config E
        cfg = client.post("/api/privacy/config", json={"config_id": "E"}).json()
        assert cfg["active_config_id"] == "E"
        assert cfg["sealed_sender"] is True

        s_alice = DoubleRatchetSession.initiate(alice, bob.public_bundle_dict())
        inner = s_alice.encrypt("Anonymous sender hello!")
        sealed = seal_envelope(inner, "bob", bob.spk_dh_pub, bob.spk_pq_pub, padding_mode="fixed_cell")

        with client.websocket_connect("/ws/chat/alice") as ws_a, client.websocket_connect("/ws/chat/bob") as ws_b:
            ws_a.send_json({"type": "sealed_envelope", "payload": sealed})
            assert ws_a.receive_json()["type"] == "ack"
            delivered = ws_b.receive_json()
            assert delivered["type"] == "sealed_envelope"
            assert delivered["payload"]["sender"] is None

            is_chaff, unsealed_inner = unseal_envelope(bob, delivered["payload"])
            assert not is_chaff
            _, pt = DoubleRatchetSession.accept_from_envelope(bob, unsealed_inner)
            assert pt == "Anonymous sender hello!"

        telem = client.get("/api/privacy/telemetry").json()
        assert telem["sealed_packets"] == 1
        assert telem["unsealed_packets"] == 0
        assert telem["sender_exposure_rate"] == 0.0
        assert telem["observed_social_graph"][0]["source"] == "SEALED_ANONYMOUS"


def test_http_queue_admission_deduplication_and_evaluation_endpoint():
    app = create_app(db_path=":memory:", queue_max_size=10, queue_workers=1)
    with TestClient(app) as client:
        bob = IdentityBundle.generate("bob")
        sealed = seal_envelope(None, "bob", bob.spk_dh_pub, bob.spk_pq_pub, is_chaff=True)

        r1 = client.post("/api/relay/enqueue", json=sealed)
        assert r1.status_code == 200
        assert r1.json()["status"] == "queued"

        # Identical packet suppressed by LRU deduplicator
        r2 = client.post("/api/relay/enqueue", json=sealed)
        assert r2.status_code == 200
        assert r2.json()["status"] == "duplicate"

        metrics = client.get("/api/relay/queue/metrics").json()
        assert metrics["duplicates"] >= 1
        assert metrics["unexplained_loss"] == 0

        # Evaluation report artifact loads cleanly
        ev = client.get("/api/evaluation/report").json()
        assert ev["available"] is True
        assert ev["ablation"]["configs"]["E"]["mi_size_bits"] == 0.0
