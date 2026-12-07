# MetaShield-PQ Threat Model & Security Analysis

This document specifies the adversary model, verified cryptographic and metadata-privacy guarantees, and explicit non-goals for **MetaShield-PQ (`v2.0.0`)**.

---

## 1. Adversary Model

1. **Passive Network Eavesdropper & "Harvest Now, Decrypt Later" Quantum Adversary:** Records all network traffic today and is assumed to possess a future Cryptographically Relevant Quantum Computer (CRQC) capable of breaking classical `X25519` and `Ed25519`. Also runs adaptive machine-learning traffic-analysis classifiers over packet sizes, counts, and inter-arrival timing.
2. **Honest-but-Curious or Actively Malicious Relay Server:** Observes all routed WebSocket/HTTP frames and SQLite pre-key tables, attempts to reconstruct the communication social graph, and may actively bit-flip ciphertexts, tamper with AAD headers, replay captured envelopes, or substitute pre-keys in transit.
3. **Transient State Compromise:** Briefly compromises a session's active symmetric chain or DH state, testing **Forward Secrecy** and **Post-Compromise Security**.

---

## 2. Verified Security Guarantees

| Threat | Defense Mechanism | Verification |
| :--- | :--- | :--- |
| **Quantum Decryption (HNDL)** | Hybrid `ML-KEM-768` (FIPS 203) + `X25519` PQXDH + on-demand PQ re-key | `test_protocol.py`, `crypto.test.ts` |
| **Ciphertext & AAD Tampering** | 128-bit `AES-256-GCM` over canonical AAD + atomic state rollback | `test_protocol.py`, live Attack Bar |
| **Packet Replay Attacks** | Double Ratchet `seen_messages` guard + immediate key erasure | `test_protocol.py`, `test_api.py` |
| **MITM Pre-Key Substitution** | Local client `Ed25519` domain-separated signature check + 60-digit Safety Numbers | `test_api.py`, live Attack Bar |
| **Social-Graph Reconstruction** | **PQ Sealed Sender** (`X25519 + ML-KEM-768` outer shell, `sender = null`) | `test_privacy_and_queue.py` (`100% → 20%`) |
| **Length & Timing Traffic Analysis** | **Config E** (4 KB Fixed-Cell + PQ Sealed + 1.25 Hz Poisson Chaff + 400 ms Mix) | `ablation_report.json` (`100% → 18.9%`, `MI = 0.00 b`) |
| **Relay Overload / Silent Drop** | Bounded `asyncio.Queue` (`HTTP 429`), 100k two-key LRU dedup | `queue_load_report.json` (`0` unexplained loss) |
| **Unauthorized Admin Ops & Secret Leaks** | Constant-time `hmac.compare_digest` (`401`/`403` fail-closed) + redacted DLQ | `test_privacy_and_queue.py` |

---

## 3. Explicit Non-Goals & Known Limitations

1. **Single-Relay Topology:** PQ Sealed Sender hides `sender` and chaff-vs-real status from the relay, but a single relay still sees `recipient` and client network sockets. Multi-hop Sphinx onion routing across independent administrative domains is out of scope.
2. **Browser-Memory Key Storage:** Keys reside in volatile browser memory for interactive demonstration; endpoint compromise or XSS is out of scope.
3. **Post-Quantum Identity Signatures:** Pre-key bundles are signed with classical `Ed25519`; dual-signing with `ML-DSA-65` (FIPS 204) is a planned enhancement.
4. **In-Memory Relay Queue:** `BoundedRelayQueue` reports `is_durable = False`; graceful shutdown drains in-flight work, but abrupt process crashes drop queued envelopes.
5. **Synthetic Traffic Benchmark:** Empirical side-channel numbers come from a controlled 300-session synthetic benchmark rather than live WAN packet captures.
6. **Bandwidth/Latency Trade-off:** Achieving Config E's near-random-chance anonymity (`18.9%`) requires `33.16×` wire bandwidth and `+1,348 ms` mean shaping/mix delay.
