"""Performance & bandwidth benchmarks: Classical X25519 vs Hybrid PQXDH (ML-KEM-768 + X25519)."""

from __future__ import annotations

import json
import statistics
import time

from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from kyber_py.ml_kem import ML_KEM_768

from .protocol import DoubleRatchetSession, IdentityBundle


def run_benchmarks(iterations: int = 30) -> dict:
    """Measure keygen, handshake latency, message encryption, and wire sizes."""
    # 1. Classical X25519 Key Exchange
    x25519_times: list[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        a = X25519PrivateKey.generate()
        b = X25519PrivateKey.generate()
        _ = a.exchange(b.public_key())
        x25519_times.append((time.perf_counter() - t0) * 1000)

    # 2. ML-KEM-768 Keygen + Encaps + Decaps
    mlkem_keygen_times: list[float] = []
    mlkem_encaps_times: list[float] = []
    mlkem_decaps_times: list[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        ek, dk = ML_KEM_768.keygen()
        t1 = time.perf_counter()
        _, ct = ML_KEM_768.encaps(ek)
        t2 = time.perf_counter()
        _ = ML_KEM_768.decaps(dk, ct)
        t3 = time.perf_counter()
        mlkem_keygen_times.append((t1 - t0) * 1000)
        mlkem_encaps_times.append((t2 - t1) * 1000)
        mlkem_decaps_times.append((t3 - t2) * 1000)

    # 3. Full Hybrid PQXDH Session Initiation + Acceptance
    alice = IdentityBundle.generate("alice")
    bob = IdentityBundle.generate("bob")
    bob_bundle = bob.public_bundle_dict()

    pqxdh_init_times: list[float] = []
    pqxdh_accept_times: list[float] = []
    handshake_bytes = 0
    for _ in range(iterations):
        t0 = time.perf_counter()
        s_alice = DoubleRatchetSession.initiate(alice, bob_bundle)
        env = s_alice.encrypt("Post-quantum hello!")
        t1 = time.perf_counter()
        s_bob, pt = DoubleRatchetSession.accept_from_envelope(bob, env)
        t2 = time.perf_counter()
        assert pt == "Post-quantum hello!"
        pqxdh_init_times.append((t1 - t0) * 1000)
        pqxdh_accept_times.append((t2 - t1) * 1000)
        handshake_bytes = len(json.dumps(env).encode("utf-8"))

    # 4. Double Ratchet steady-state message encrypt + decrypt
    ratchet_times: list[float] = []
    ratchet_bytes = 0
    for i in range(iterations):
        t0 = time.perf_counter()
        env = s_alice.encrypt(f"Steady-state message #{i}")
        pt = s_bob.decrypt(env)
        t1 = time.perf_counter()
        assert pt == f"Steady-state message #{i}"
        ratchet_times.append((t1 - t0) * 1000)
        ratchet_bytes = len(json.dumps(env).encode("utf-8"))

    return {
        "iterations": iterations,
        "x25519_exchange_ms": round(statistics.median(x25519_times), 3),
        "mlkem768_keygen_ms": round(statistics.median(mlkem_keygen_times), 3),
        "mlkem768_encaps_ms": round(statistics.median(mlkem_encaps_times), 3),
        "mlkem768_decaps_ms": round(statistics.median(mlkem_decaps_times), 3),
        "pqxdh_initiate_ms": round(statistics.median(pqxdh_init_times), 3),
        "pqxdh_accept_ms": round(statistics.median(pqxdh_accept_times), 3),
        "double_ratchet_roundtrip_ms": round(statistics.median(ratchet_times), 3),
        "sizes_bytes": {
            "x25519_pubkey": 32,
            "mlkem768_pubkey": 1184,
            "mlkem768_ciphertext": 1088,
            "pqxdh_initial_envelope_json": handshake_bytes,
            "steady_state_ratchet_envelope_json": ratchet_bytes,
        },
    }


if __name__ == "__main__":
    results = run_benchmarks(iterations=25)
    print(json.dumps(results, indent=2))
