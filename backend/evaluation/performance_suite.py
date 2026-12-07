"""Per-stage cryptographic latency profiler & sustained-load bounded-queue benchmark."""

from __future__ import annotations

import asyncio
import json
import statistics
import time
import tracemalloc
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from kyber_py.ml_kem import ML_KEM_768

from app.queue import BoundedRelayQueue, QueueFullError, QueuedEnvelopeItem
from crypto_suite.protocol import DoubleRatchetSession, IdentityBundle
from privacy.padding import pad_payload, unpad_payload
from privacy.sealed_sender import seal_envelope, unseal_envelope


def run_crypto_stage_benchmarks(iterations: int = 30) -> dict[str, Any]:
    """Measure per-stage cryptographic latency (median & mean ms) and wire artifact sizes."""
    def bench(fn) -> dict[str, float]:
        times: list[float] = []
        for _ in range(iterations):
            t0 = time.perf_counter()
            fn()
            times.append((time.perf_counter() - t0) * 1000.0)
        return {
            "median_ms": round(statistics.median(times), 4),
            "mean_ms": round(statistics.mean(times), 4),
            "p95_ms": round(sorted(times)[int(0.95 * len(times)) - 1], 4),
        }

    # Pre-generated fixtures
    ed_priv = Ed25519PrivateKey.generate()
    ed_pub = ed_priv.public_key()
    ed_sig = ed_priv.sign(b"MetaShield-PQ-bench-payload")

    x_a = X25519PrivateKey.generate()
    x_b = X25519PrivateKey.generate()
    x_b_pub = x_b.public_key()

    ek, dk = ML_KEM_768.keygen()
    _, sample_ct = ML_KEM_768.encaps(ek)

    alice = IdentityBundle.generate("alice")
    bob = IdentityBundle.generate("bob")
    bob_bundle = bob.public_bundle_dict()

    s_alice = DoubleRatchetSession.initiate(alice, bob_bundle)
    first_env = s_alice.encrypt("Benchmark init message")
    s_bob, _ = DoubleRatchetSession.accept_from_envelope(bob, first_env)

    # Full PQXDH + Sealed Sender roundtrip fixtures
    sealed_sample = seal_envelope(
        first_env, "bob", bob.spk_dh_pub, bob.spk_pq_pub, padding_mode="fixed_cell", fixed_cell_bytes=4096
    )
    ratchet_env_sample = s_alice.encrypt("Steady state benchmark payload")
    s_bob.decrypt(ratchet_env_sample)

    stages = {
        "x25519_exchange": bench(lambda: x_a.exchange(x_b_pub)),
        "ed25519_sign_verify": bench(lambda: ed_pub.verify(ed_sig, b"MetaShield-PQ-bench-payload")),
        "mlkem768_keygen": bench(lambda: ML_KEM_768.keygen()),
        "mlkem768_encaps": bench(lambda: ML_KEM_768.encaps(ek)),
        "mlkem768_decaps": bench(lambda: ML_KEM_768.decaps(dk, sample_ct)),
        "padme_pad_unpad": bench(lambda: unpad_payload(pad_payload(b"A" * 180, mode="padme"), mode="padme")),
        "pqxdh_initiate": bench(lambda: DoubleRatchetSession.initiate(alice, bob_bundle)),
        "double_ratchet_roundtrip": bench(lambda: s_bob.decrypt(s_alice.encrypt("Steady-state msg"))),
        "pq_sealed_sender_seal": bench(
            lambda: seal_envelope(
                ratchet_env_sample, "bob", bob.spk_dh_pub, bob.spk_pq_pub, padding_mode="fixed_cell", fixed_cell_bytes=4096
            )
        ),
        "pq_sealed_sender_unseal": bench(lambda: unseal_envelope(bob, sealed_sample)),
    }

    sizes_bytes = {
        "x25519_pubkey": 32,
        "ed25519_pubkey": 32,
        "ed25519_signature": 64,
        "mlkem768_pubkey": 1184,
        "mlkem768_ciphertext": 1088,
        "pqxdh_initial_envelope_json": len(json.dumps(first_env).encode("utf-8")),
        "steady_state_ratchet_json": len(json.dumps(ratchet_env_sample).encode("utf-8")),
        "pq_sealed_sender_4kb_json": len(json.dumps(sealed_sample).encode("utf-8")),
    }

    return {
        "iterations": iterations,
        "stages": stages,
        "sizes_bytes": sizes_bytes,
    }


async def _run_single_queue_workload(
    target_events: int,
    *,
    queue_capacity: int = 500,
    workers: int = 2,
    duplicate_rate: float = 0.05,
    simulated_work_ms: float = 1.5,
) -> dict[str, Any]:
    """Run a sustained-load or burst workload against BoundedRelayQueue with strict accounting."""
    async def worker_handler(_item: QueuedEnvelopeItem) -> None:
        if simulated_work_ms > 0:
            await asyncio.sleep(simulated_work_ms / 1000.0)

    q = BoundedRelayQueue(
        worker_handler,
        max_size=queue_capacity,
        workers=workers,
        policy="REJECT",
    )
    await q.start()

    tracemalloc.start()
    t0 = time.perf_counter()

    # Build stream including deterministic duplicates
    stream: list[tuple[str, dict[str, Any]]] = []
    for i in range(target_events):
        eid = f"env-{target_events}-{i}"
        payload = {"id": eid, "recipient": f"user_{i % 6}", "seq": i}
        stream.append((eid, payload))
        if i > 0 and i % int(round(1.0 / duplicate_rate)) == 0:
            stream.append((eid, payload))  # Intentional duplicate

    t_admit_start = time.perf_counter()
    for eid, payload in stream:
        try:
            await q.enqueue(eid, payload["recipient"], "sealed", payload)
        except QueueFullError:
            pass
    admit_elapsed = max(1e-6, time.perf_counter() - t_admit_start)

    # Drain all accepted work cleanly
    await q.stop(drain_timeout_s=15.0)
    total_elapsed = max(1e-6, time.perf_counter() - t0)
    _, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    metrics = q.get_metrics()
    return {
        "workload_label": f"{target_events} (burst)" if target_events > queue_capacity else str(target_events),
        "target_events": target_events,
        "streamed": metrics["submitted"],
        "accepted": metrics["accepted"],
        "completed": metrics["completed"],
        "duplicates": metrics["duplicates"],
        "rejected_429": metrics["rejected_429"],
        "dead_letter": metrics["dead_letter"],
        "unexplained_loss": metrics["unexplained_loss"],
        "peak_queue_depth": metrics["peak_depth"],
        "admission_eps": round(metrics["submitted"] / admit_elapsed, 2),
        "completed_eps": round(metrics["completed"] / total_elapsed, 2),
        "p50_latency_ms": metrics["p50_latency_ms"],
        "p95_latency_ms": metrics["p95_latency_ms"],
        "peak_memory_mb": round(peak_mem / (1024 * 1024), 2),
    }


def run_queue_load_benchmarks() -> dict[str, Any]:
    """Run sustained-load accounting across 100, 250, 500, and 1,000-event bursts."""
    async def _all():
        runs = []
        for count in (100, 250, 500, 1000):
            runs.append(
                await _run_single_queue_workload(
                    count, queue_capacity=500, workers=2, duplicate_rate=0.05, simulated_work_ms=1.5
                )
            )
        return runs

    runs = asyncio.run(_all())
    return {
        "queue_capacity": 500,
        "workers": 2,
        "policy": "REJECT (HTTP 429)",
        "runs": runs,
        "all_zero_unexplained_loss": all(r["unexplained_loss"] == 0 for r in runs),
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent.parent
    eval_dir = root / "data" / "eval"
    eval_dir.mkdir(parents=True, exist_ok=True)

    crypto_bench = run_crypto_stage_benchmarks(iterations=30)
    (eval_dir / "performance_benchmarks.json").write_text(
        json.dumps(crypto_bench, indent=2), encoding="utf-8"
    )
    print("Crypto stage benchmarks saved:", json.dumps(crypto_bench["sizes_bytes"]))

    queue_bench = run_queue_load_benchmarks()
    (eval_dir / "queue_load_report.json").write_text(
        json.dumps(queue_bench, indent=2), encoding="utf-8"
    )
    for r in queue_bench["runs"]:
        print(
            f"  Workload {r['workload_label']}: streamed={r['streamed']} completed={r['completed']} "
            f"dup={r['duplicates']} rej429={r['rejected_429']} loss={r['unexplained_loss']} "
            f"admitEPS={r['admission_eps']} compEPS={r['completed_eps']}"
        )
