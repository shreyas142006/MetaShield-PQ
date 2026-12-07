# MetaShield-PQ: A Post-Quantum Metadata-Private Messaging and Empirical Side-Channel Evaluation Platform

---

## Abstract

Modern end-to-end encrypted (E2EE) messaging protocols protect message confidentiality against passive wiretappers and, with recent post-quantum upgrades, against future quantum adversaries. However, ciphertext lengths, inter-arrival timing, packet bursts, and unencrypted relay routing headers continue to leak *who communicates with whom*, *when*, and *what activity is taking place*—and individual metadata defenses are rarely evaluated quantitatively against adaptive classifiers. This report presents **MetaShield-PQ** (release `v2.0.0`), a full-stack post-quantum metadata-private messaging platform and empirical side-channel evaluation workbench built with a Python FastAPI zero-knowledge relay and a React 19 + TypeScript client. All key generation, hybrid post-quantum key agreement (`ML-KEM-768` NIST FIPS 203 + `X25519` PQXDH), Double Ratchet state transitions, `AES-256-GCM` authenticated encryption, Padmé/fixed-cell padding, and Post-Quantum Sealed Sender wrapping execute strictly inside the client trust boundary. On the relay, admission is decoupled from delivery through a bounded asynchronous queue with a 100,000-entry two-key LRU deduplicator, `HTTP 429` back-pressure, 400 ms mix-window batch shuffling, redacted dead-letter handling, and constant-time administrative authentication.

The system was evaluated across five progressive defense configurations (Configs A–E) on a session-grouped synthetic communication benchmark of 300 independent sessions (1,658 messages across five activity archetypes) with zero session overlap between training and test partitions across five independent random seeds. Under raw post-quantum E2EE (Config A), a passive Random Forest traffic-analysis adversary reached **100.0% classification accuracy**, **100% relay sender attribution**, and **2.3019 bits** of wire-size Mutual Information (out of 2.3219 bits maximum entropy). Partial defenses proved insufficient against an adaptive classifier: Padmé padding alone (Config B) reduced wire-size Mutual Information to 1.8083 bits at 1.07× bandwidth but left adversary accuracy at 100.0% via timing cues, while Poisson cover traffic without uniform cells (Config D) reduced accuracy only to 79.78% ± 2.67%. Composing all layers in **Config E** (4 KB uniform cells, PQ Sealed Sender, 1.25 Hz Poisson cover traffic, and 400 ms mix batching) collapsed adversary classification accuracy to **18.89% ± 5.07%** (matching the 20.0% random-chance floor), reduced wire-size Mutual Information to **0.0000 bits**, and lowered relay sender attribution to **20.0%**, at a measured trade-off of 33.16× bandwidth and +1,348 ms mean shaping delay. Bounded-queue admission sustained **39,566 to 50,958 events per second** with **0 unexplained event loss** across all load runs, and all **19 automated tests** (14 Python, 5 TypeScript) plus live 4-view browser verification pass. The traffic-analysis results are derived from a controlled synthetic communication benchmark rather than live enterprise network captures; these boundaries are documented explicitly.

**Keywords:** post-quantum cryptography, ML-KEM-768, PQXDH, Double Ratchet, Sealed Sender, Padmé padding, Loopix cover traffic, traffic analysis, side-channel leakage, Mutual Information, zero-knowledge relay.

---

## 1. Introduction

### 1.1 Problem Statement

Upgrading encrypted messaging to post-quantum cryptography addresses "Harvest Now, Decrypt Later" (HNDL) confidentiality threats, yet two structural weaknesses persist across deployed network communication platforms:

1. **Metadata and Traffic-Analysis Side Channels:** Even when payloads are protected by NIST FIPS 203 `ML-KEM-768` and `AES-256-GCM`, an honest-but-curious relay or passive network observer still observes explicit `sender → recipient` headers (exposing the complete social graph), exact ciphertext byte lengths (distinguishing short acknowledgments from code blocks or files), and inter-arrival timing bursts (distinguishing human chat from automated heartbeats or incident bursts).
2. **Unquantified Partial Defenses and Evaluation Gaps:** Messaging prototypes frequently implement isolated mitigations (such as simple padding or basic encryption) without empirically measuring whether an adaptive machine-learning classifier can still fingerprint user activity, nor quantifying the exact privacy-versus-bandwidth/latency Pareto trade-off. Equally, active transport attacks (bit flips, header tampering, packet replay, and relay pre-key substitution) are rarely verifiable interactively in live systems.

MetaShield-PQ addresses both the **cryptographic metadata-privacy problem** and the **empirical side-channel verification problem** within a single unified architecture.

### 1.2 Proposed Solution

MetaShield-PQ is a four-stage zero-knowledge messaging and side-channel evaluation platform implemented with a Python FastAPI back end and a React 19 + TypeScript single-page application.

1. **Client-Side Hybrid Post-Quantum Core:** Generates `Ed25519` identity keys, `X25519` DH pre-keys, and `ML-KEM-768` encapsulation keys exclusively in browser memory; authenticates pre-keys locally with domain-separated signatures; performs a hybrid PQXDH handshake (`3× X25519 + ML-KEM-768`); and drives a rollback-safe Double Ratchet with `AES-256-GCM` AAD binding, replay protection, 60-digit Safety Numbers, and on-demand mid-session PQ re-keying.
2. **Composable Metadata-Privacy Shaper (Configs A–E):** Layers Padmé length padding (`<=12%` overhead) or uniform 4 KB fixed cells, Post-Quantum Sealed Sender (`X25519 + ML-KEM-768` outer anonymous envelope with `sender = null` on the wire), and Loopix-inspired Poisson constant-rate decoy chaff packets.
3. **Hardened Zero-Knowledge Relay & Active Attacker Simulator:** Decouples admission from delivery using a bounded `asyncio.Queue` (`REJECT` / `HTTP 429` back-pressure), 100,000-entry two-key LRU deduplication, 400 ms mix-window batch shuffling, per-recipient ordering locks, redacted dead-letter queueing, constant-time admin authentication, and opt-in active attack hooks (Bit-Flip, AAD Tamper, Replay, MITM Pre-Key Swap) streamed to a real-time Wire Inspector.
4. **Leakage-Free Adversarial Evaluation & 4-View Dashboard:** Evaluates all five defense configurations against a session-grouped Random Forest traffic-analysis classifier, Mutual Information estimators, and social-graph attribution metrics, surfacing live controls, confusion matrices, social-graph topology, ratchet telemetry, and exportable JSON/CSV audit reports.

**Scope of the evidence.** All traffic-analysis ablation numbers in this report come from a controlled, session-grouped synthetic communication benchmark (300 sessions, 1,658 messages) designed to isolate length, identity, and timing side channels without leakage. They demonstrate the comparative effectiveness of composed metadata defenses rather than empirical leakage rates on a production enterprise WAN. Client private keys reside in volatile browser memory for portfolio demonstration; hardware enclave storage and multi-hop onion mixnets remain out of scope.

---

## 2. Project Objectives and Scope

### 2.1 Objectives

The design and engineering of MetaShield-PQ are guided by eight objectives:

1. Implement real, standards-compliant hybrid post-quantum E2EE (`ML-KEM-768` FIPS 203 + `X25519` + `Ed25519` + `HKDF-SHA256` + `AES-256-GCM`) identically in TypeScript (browser client) and Python (reference audit suite).
2. Guarantee forward secrecy, post-compromise security (DH ratcheting + mid-session PQ re-keying), atomic rollback on `AES-256-GCM` failure, strict `(dh_pub, msg_num)` replay blocking, and MITM pre-key substitution detection.
3. Implement composable metadata-privacy layers—Padmé padding, uniform 4 KB fixed-cell padding, PQ Sealed Sender (`sender = null`), Poisson constant-rate cover traffic, and 400 ms mix-window batching—selectable live across Defense Configurations A–E.
4. Quantify side-channel leakage empirically across Configs A–E using leakage-free session-grouped Random Forest classifiers, Mutual Information $I(Y; \text{Size})$ / $I(Y; \text{Count})$, social-graph sender attribution, and Pareto overhead profiling.
5. Harden the relay admission path with bounded queues, `HTTP 429` back-pressure, two-key LRU deduplication, per-recipient locks, exponential back-off retries, redacted dead-letter storage, and constant-time administrative authentication.
6. Provide a four-view React operational dashboard (`Live Studio`, `Traffic-Analysis Lab`, `Metadata & Ratchet Graph`, and `Audit Reports`) with one-click active attack simulations and JSON/CSV audit exports.
7. Profile per-stage cryptographic latencies and verify zero unexplained event loss under sustained and burst queue workloads.
8. Document an explicit threat model, reproducible verification commands, artifact SHA-256 digests, and honest system limitations.

### 2.2 Scope

* **In scope:** Client-side hybrid PQXDH and Double Ratchet; Padmé and 4 KB fixed-cell padding; Post-Quantum Sealed Sender; decoy chaff emission; zero-knowledge FastAPI WebSocket/REST relay; bounded async queue with `HTTP 429` back-pressure and redacted DLQ; constant-time admin auth; active attacker simulator (Bit-Flip, AAD Tamper, Replay, MITM Swap); 5-config leakage-free traffic-analysis ablation suite; per-stage crypto and queue load benchmarks; 4-view React 19 SPA with JSON/CSV export; 19 automated Python/TypeScript tests and reproducible figures.
* **Out of scope:** Multi-hop decentralized mixnets (Tor/Nym-style onion routing across independent administrative domains); post-quantum identity signatures (`ML-DSA` FIPS 204—currently `Ed25519` authenticates pre-keys); hardware security modules or browser-XSS-resistant native enclaves; durable external message brokers (Kafka/RabbitMQ); multi-node distributed relay clustering; and live WAN packet-capture evaluation.

### 2.3 Existing Systems and Their Limitations

Standard E2EE messengers (Signal PQXDH [2], Apple iMessage PQ3) achieve strong content confidentiality against quantum adversaries, and Signal's Sealed Sender [7] reduces direct sender exposure at the server. However, most open-source cryptography projects and educational E2EE implementations suffer from three limitations: (i) reliance on classical-only static keys without forward secrecy or post-quantum KEMs; (ii) omission of padding, Sealed Sender, and cover traffic, leaving message classes and social graphs trivially fingerprintable; and (iii) lack of built-in empirical traffic-analysis benchmarks or live interactive attack harnesses to prove that claimed defenses actually hold.

### 2.4 Proposed System

MetaShield-PQ unifies post-quantum content encryption with composable metadata defenses and an empirical evaluation loop. Rather than assuming that padding or cover traffic suffices in isolation, the platform measures all five configurations head-to-head and exposes the exact same configurations interactively in the Live Studio, Wire Inspector, and Metadata Graph. Its boundaries—synthetic benchmark sessions, in-memory queue volatility, single-relay topology, and browser-memory key storage—are treated as explicit engineering constraints and documented transparently in Section 9.

---

## 3. System Design and Methodology

### 3.1 Proposed System Architecture

Figure 3.1 illustrates the two-boundary architecture of MetaShield-PQ. All secret key material, PQXDH key agreement, Double Ratchet state, padding, and PQ Sealed Sender encryption execute strictly within the **Zero-Trust Client Trust Boundary** (browser SPA). The **Untrusted Zero-Knowledge Relay Process** (FastAPI / Uvicorn) never observes plaintext and, under Configs C and E, never observes sender identities (`sender = null`) or chaff-versus-real packet status.

![System architecture of MetaShield-PQ](figures/fig_3_1_architecture.png)
*Figure 3.1: Four-stage system architecture of MetaShield-PQ showing the client trust boundary and untrusted zero-knowledge relay.*

Three architectural decisions govern the design:
1. **Strict Client/Relay Separation:** No private key or plaintext ever crosses HTTP or WebSocket boundaries. Even though the relay validates Ed25519 signatures on uploaded bundles to reject malformed registrations, clients independently re-verify every Ed25519 signature locally to defend against a compromised relay.
2. **Decoupled Bounded Admission:** HTTP admission (`POST /api/relay/enqueue`) admits envelopes in ~20 µs (`39,566–50,958 EPS`) onto a bounded `asyncio.Queue` with a 100,000-entry two-key LRU deduplicator, while asynchronous workers handle mix-window batching, per-recipient locking, and delivery (`~127.5 EPS`), rejecting excess bursts explicitly with `HTTP 429`.
3. **Identical Canonical Protocol Across Languages:** Both the TypeScript client (`frontend/src/crypto/`) and the Python reference suite (`backend/crypto_suite/` + `backend/privacy/`) implement the exact same `AegisPQ-v1` / `MetaShield-PQ-Sealed-v1` KDF domain strings, canonical AAD format, and Padmé bit-masking formula.

### 3.2 System Components

*Table 3.1: Main system components and responsibilities*

| Component | File(s) / Technology | Responsibility |
| :--- | :--- | :--- |
| **Relay schemas** | `backend/app/models.py` (Pydantic v2) | `PreKeyBundleUpload`, `EncryptedEnvelope`, `SealedEnvelope`, `WirePacketEvent`, `AttackState` |
| **PKI bundle verifier** | `backend/app/verify.py` (`cryptography`) | Domain-separated Ed25519 verification & exact key-length validation (32 B / 1,184 B / 64 B) |
| **Key directory store** | `backend/app/database.py` (SQLite) | Stores public pre-key bundles and queued offline opaque envelopes |
| **Admin auth & redaction** | `backend/app/security.py` | Constant-time `hmac.compare_digest` admin auth (401/403 fail-closed) & recursive DLQ credential redaction |
| **Bounded async queue** | `backend/app/queue.py` (`asyncio`) | Bounded `asyncio.Queue`, 100k two-key LRU deduplicator, `HTTP 429` back-pressure, mix batching, retry + DLQ |
| **Relay hub & attack hooks** | `backend/app/relay.py` | WebSocket routing (standard + PQ Sealed), live social-graph telemetry, opt-in Tamper/Replay/MITM simulator |
| **FastAPI server** | `backend/app/main.py` (FastAPI / Uvicorn) | REST & WebSocket API (`/ws/chat/{user}`, `/ws/wiretap`), security headers, CORS, lifespan queue management |
| **Python reference crypto** | `backend/crypto_suite/protocol.py` (`kyber-py`, `cryptography`) | Reference Hybrid PQXDH (`ML-KEM-768 + X25519`) + Double Ratchet + Safety Numbers |
| **Metadata privacy layer** | `backend/privacy/` (`padding.py`, `sealed_sender.py`, `shaper.py`) | Padmé & fixed-cell padding, PQ Sealed Sender (`X25519 + ML-KEM-768`), Defense Configs A–E, Poisson scheduler |
| **Evaluation & plotting** | `backend/evaluation/` (`scikit-learn`, `numpy`, `matplotlib`) | 5-config session-grouped traffic-analysis ablation, latency profiler, queue load harness, figure generator |
| **Browser crypto engine** | `frontend/src/crypto/` (`@noble/post-quantum`, `@noble/curves`, WebCrypto) | Zero-trust client PQXDH, Double Ratchet, Padmé, PQ Sealed Sender, decoy chaff & WebSocket client |
| **4-View React SPA** | `frontend/src/components/` (React 19, Vite 6, TypeScript) | `Live Studio`, `Traffic-Analysis Lab`, `Metadata & Ratchet Graph`, `Audit Reports` (JSON/CSV export) |

### 3.3 Project & Evaluation Methodology

Development followed a layered verification workflow: (1) core hybrid post-quantum primitives and rollback-safe Double Ratchet verified by property tests in both Python and TypeScript; (2) metadata-privacy layers (Padmé, PQ Sealed Sender, Poisson shaping) added with indistinguishability unit tests; (3) relay hardening (bounded queue, back-pressure, constant-time auth, DLQ redaction); (4) leakage-free adversarial evaluation; and (5) four-view UI integration with live browser verification.

To prevent evaluation leakage in the traffic-analysis ablation study, all 300 communication sessions (60 per activity class, 1,658 total real messages) are strictly **partitioned by session identifier** (70% train / 30% held-out test, 210 vs. 90 sessions) across **five independent random seeds** (`42, 101, 202, 303, 404`), guaranteeing zero session overlap. Every evaluation script writes a deterministic JSON artifact to `data/eval/` along with the SHA-256 dataset digest (`e5d97a05…a86b34d`).

---

## 4. System Features and Applications

### 4.1 Key Features

* **Hybrid Post-Quantum Key Agreement (`PQXDH`) & Safety Numbers:** Combines 3× `X25519` DH + `ML-KEM-768` (FIPS 203) encapsulation with local `Ed25519` signature verification and 60-digit deterministic Safety Numbers.
* **Rollback-Safe Double Ratchet & On-Demand PQ Re-Keying:** Per-message `HMAC-SHA256`/`HKDF-SHA256` symmetric ratcheting, per-turn ephemeral `X25519` DH ratcheting, mid-session `ML-KEM-768` PQ re-keying, out-of-order skipped-key buffering (`MAX_SKIP = 50`), and atomic state rollback on `AES-256-GCM` tag failure.
* **Live Switchable Metadata Defenses (Configs A–E):** Switch live between Raw E2EE (Config A), Padmé Padding (Config B), PQ Sealed Sender (Config C), Poisson Chaff + Mix Window (Config D), and the Full 4 KB Uniform Sealed + Chaff Stack (Config E), plus one-click decoy chaff emission.
* **Active Attacker Simulator:** Trigger real-time Ciphertext Bit-Flip, AAD Header Tamper, Replay Last Packet, and MITM Pre-Key Swap attacks and watch client cryptography defeat each one live.
* **Hardened Relay Reliability:** Bounded async queue (`HTTP 429`), 100k-entry two-key LRU deduplication, per-recipient locks, exponential back-off retries, redacted dead-letter queue, and constant-time admin key authentication.
* **Four-View Operational Dashboard:** `Live Studio` (Dual Alice↔Bob or Single-User multi-tab + Wire Inspector), `Traffic-Analysis Lab` (Configs A–E ablations & confusion matrices), `Metadata & Ratchet Graph` (live relay social-graph SVG, size entropy, and key schedule), and `Audit Reports` (latency, queue accounting, JSON/CSV exports).

### 4.2 Sequence of Operations

Figure 4.2 traces a complete end-to-end encrypted and PQ-sealed message flow from pre-key registration through bounded relay admission, mix-window shuffling, wiretap telemetry, and zero-trust client decryption.

![Sequence diagram of MetaShield-PQ](figures/fig_4_2_sequence.png)
*Figure 4.2: End-to-end sequence diagram covering pre-key registration, hybrid PQXDH, PQ Sealed Sender routing, bounded queue admission, and Double Ratchet verification.*

### 4.3 API Design

*Table 4.1: FastAPI REST and WebSocket endpoints (`backend/app/main.py`)*

| Method | Route | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/health`, `/api/health` | None | Liveness, active defense config, online users, queue depth |
| `POST` | `/api/users/register` | None | Verify Ed25519 signatures and persist signed Pre-Key Bundle |
| `GET` | `/api/users`, `/api/users/{u}/bundle` | None | List registered users; fetch peer bundle (triggers MITM hook if armed) |
| `GET` / `POST` | `/api/privacy/config` | None | Read or switch active Defense Config (`A`–`E`) and mix-window duration |
| `GET` | `/api/privacy/telemetry` | None | Live relay-observed social graph, sealed/unsealed counts, size entropy |
| `POST` | `/api/relay/enqueue` | None | Async bounded-queue admission (LRU dedup; `HTTP 429` under saturation) |
| `GET` | `/api/relay/queue/metrics` | None | Queue depth, accounting counts, unexplained loss, p50/p95 latency |
| `GET` | `/api/admin/dead-letter` | Admin key | Inspect credential-redacted dead-letter entries (`401`/`403` fail-closed) |
| `POST` | `/api/admin/queue/reset` | Admin key | Reset queue counters, dedup cache, and dead-letter store |
| `GET` / `POST` | `/api/wiretap/events`, `/api/wiretap/clear` | None | Fetch or clear server-observed wiretap event ring buffer |
| `GET` / `POST` | `/api/attacks/state`, `/arm`, `/replay` | None | Manage active attacker simulator (Tamper, AAD, MITM, Replay) |
| `GET` | `/api/evaluation/report` | None | Serve reproducible JSON ablation, latency, and queue-load artifacts |
| `WS` | `/ws/chat/{username}` | None | Bi-directional opaque envelope & PQ Sealed Sender WebSocket relay |
| `WS` | `/ws/wiretap` | None | Real-time broadcast of wire events, attack state, config, and telemetry |

---

## 5. Cryptographic and Metadata-Privacy Design

### 5.1 Cryptographic Pipeline

Figure 5.1 summarizes the four-layer cryptographic composition separating content/active-attack protection from network metadata protection.

![MetaShield-PQ cryptographic pipeline](figures/fig_5_1_crypto_pipeline.png)
*Figure 5.1: Four-layer cryptographic pipeline combining Hybrid PQXDH, Double Ratchet, AEAD + Padmé/Fixed-Cell padding, and PQ Sealed Sender.*

1. **Domain-Separated Identity & Pre-Key Authentication:** Each user holds a long-term `Ed25519` keypair `IK_sign` that signs three distinct domain-prefixed pre-keys: `AegisPQ-v1-IK-DH:` $\parallel \text{IK}_{\text{dh}}$ (32 B), `AegisPQ-v1-SPK-DH:` $\parallel \text{SPK}_{\text{dh}}$ (32 B), and `AegisPQ-v1-SPK-PQ:` $\parallel \text{SPK}_{\text{pq}}$ (1,184 B `ML-KEM-768` encapsulation key). Domain prefixes prevent cross-key signature replay.
2. **Hybrid PQXDH Root Key Derivation:** After locally verifying all three signatures, the initiator generates ephemeral `X25519` keypair `EK_A` and computes:
   $$\text{IKM} = \text{X25519}(\text{IK}_{\text{dh},A}, \text{SPK}_{\text{dh},B}) \parallel \text{X25519}(\text{EK}_A, \text{IK}_{\text{dh},B}) \parallel \text{X25519}(\text{EK}_A, \text{SPK}_{\text{dh},B}) \parallel \text{SS}_{\text{ML-KEM-768}}$$
   $$\text{RK}_0 = \text{HKDF-SHA256}(\text{salt}=0^{32},\ \text{ikm}=\text{IKM},\ \text{info}=\text{"AegisPQ-v1-PQXDH-RK"},\ L=32)$$
3. **Double Ratchet & Mid-Session PQ Re-Keying:**
   * Symmetric chain step: $\text{CK}_{i+1} = \text{HMAC-SHA256}(\text{CK}_i, \text{0x02})$, $(\text{MK}_i, \text{Nonce}_i) = \text{HKDF-SHA256}(0^{32}, \text{HMAC-SHA256}(\text{CK}_i, \text{0x01}), \text{"AegisPQ-v1-DR-MSG"}, 44)$.
   * DH ratchet step on turn change: $(\text{RK}', \text{CK}') = \text{HKDF-SHA256}(\text{RK}, \text{X25519}(\text{DH}_s, \text{DH}_r), \text{"AegisPQ-v1-DR-RK"}, 64)$.
   * On-demand PQ re-keying mixes fresh `ML-KEM-768` entropy into $(\text{RK}, \text{CK})$ at turn boundaries (`AegisPQ-v1-DR-PQ-REKEY`) or into the active chain mid-burst (`AegisPQ-v1-DR-PQ-CHAIN`).
   * Canonical Associated Data (AAD) binds `session_id`, `sender`, `recipient`, `envelope_type`, `dh_pub`, `prev_chain_len`, `msg_num`, `pq_rekey_pub`, and `SHA-256(pq_ciphertext)` into the 128-bit `AES-256-GCM` tag. Mutable ratchet state is snapshotted before decryption and rolled back atomically upon `InvalidTag`.

### 5.2 Metadata-Privacy Layers (Configs A–E)

1. **Padmé & Uniform Fixed-Cell Padding:** Padmé [4] rounds effective length $L$ using $E = \lfloor \log_2 L \rfloor$, $S = \lfloor \log_2 E \rfloor + 1$, and mask $(1 \ll (E - S)) - 1$, bounding bandwidth overhead to $\le 12\%$ while leaking at most $O(\log \log L)$ bits. For maximum privacy (Config E), Fixed-Cell mode pads every sealed inner envelope (real or decoy chaff) to uniform 4,096-byte multiples, driving wire-size Mutual Information to `0.0000 bits`.
2. **Post-Quantum Sealed Sender (`MetaShield-PQ-Sealed-v1`):** Wraps the inner Double Ratchet envelope (or a decoy chaff marker `is_chaff: true`) inside an outer `AES-256-GCM` shell keyed by $\text{HKDF-SHA256}(0^{32}, \text{X25519}(\text{EK}_{\text{seal}}, \text{SPK}_{\text{dh},B}) \parallel \text{SS}_{\text{ML-KEM-768}}, \text{"MetaShield-v1-PQ-SEALED-SENDER"}, 44)$. On the wire, `sender` is strictly `null`, hiding both the sender identity and chaff-versus-real status from the relay.
3. **Poisson Cover Traffic & 400 ms Mix-Window Batching:** Inspired by Loopix [5], clients emit packets along a homogeneous Poisson schedule ($\lambda = 1.25\text{ Hz}$) independent of typing cadence—sending queued real envelopes when available or cryptographically indistinguishable 4 KB PQ Sealed Chaff packets otherwise—while the relay batches and randomly shuffles arrivals across 400 ms mix epochs.

*Table 5.1: Five progressive privacy defense configurations evaluated in MetaShield-PQ*

| Config | Padding | PQ Sealed Sender | Poisson Chaff ($\lambda$) | Relay Mix Window | Target Threat Mitigated |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **A: Raw E2EE** | None | No | No | 0 ms | Baseline quantum-safe content confidentiality only |
| **B: +Padmé** | Padmé ($\ge 128$ B) | No | No | 0 ms | Exact payload-length leakage ($\le 12\%$ overhead) |
| **C: +Sealed** | Padmé ($\ge 1024$ B) | **Yes** (`sender=null`) | No | 0 ms | Relay social-graph & sender attribution |
| **D: +Chaff/Mix** | Padmé ($\ge 128$ B) | No | **Yes** (1.25 Hz) | **400 ms** | Inter-arrival timing & burst-rate fingerprinting |
| **E: Full Stack** | **4 KB Fixed-Cell** | **Yes** (`sender=null`) | **Yes** (1.25 Hz) | **400 ms** | Combined length, identity, and timing side channels |

### 5.3 Integrity, Deduplication, and Administrative Security

* **SHA-256 Integrity:** Used for deterministic 60-digit Safety Numbers (`AegisPQ-v1-SAFETY:`), PQ ciphertext AAD binding, two-key LRU deduplication fingerprints, and reproducible evaluation dataset/artifact verification.
* **Constant-Time Admin Auth:** Privileged routes (`/api/admin/dead-letter`, `/api/admin/queue/reset`) validate `METASHIELD_ADMIN_KEY` via `hmac.compare_digest` (`HTTP 401` on mismatch; `HTTP 403` fail-closed when unconfigured in `production`/`staging` or when `METASHIELD_REQUIRE_ADMIN_AUTH=1`).
* **Dead-Letter Redaction:** A recursive payload scrubber masks fields containing `password`, `token`, `secret`, `authorization`, `cookie`, `api_key`, `session_key`, or `private_key` as `[REDACTED]` prior to DLQ storage.

---

## 6. Implementation

### 6.1 Frontend Implementation (React 19 + TypeScript)

The front end (`frontend/src/`) is a TypeScript + React 19 SPA bundled with Vite 6 (`dist/assets/index.js`, 112.75 KB gzipped). Cryptographic operations use audited zero-dependency libraries (`@noble/post-quantum/ml-kem`, `@noble/curves/ed25519`, `@noble/hashes`) paired with browser-native Web Crypto (`crypto.subtle` AES-256-GCM). Four top-level operational views share live WebSocket state:
1. **Live Studio:** Split-screen dual zero-trust clients (`Alice ↔ Bob`) or Single-User multi-tab mode, live Defense Config A–E switcher, `Emit Decoy Chaff` trigger, Active Attacker Simulator bar, Safety Number modal, and real-time Wire Inspector.
2. **Traffic-Analysis Lab:** Live KPI cards, interactive Config A–E ablation table (click any row to activate that config on the relay), and side-by-side Config A vs. Config E confusion matrix heatmaps loaded from `/api/evaluation/report`.
3. **Metadata & Ratchet Graph:** Live SVG Relay-Observed Social Graph (crimson `EXPOSED` edges under Config A/B/D vs. violet dashed `SEALED (null)` edges under Config C/E), packet-size sparkline, Shannon size-entropy meter, and Double Ratchet Key-Schedule visualizer.
4. **Audit Reports:** Executive governance summary, per-stage cryptographic latency table, sustained-load bounded-queue accounting table, and one-click `Export Audit Report (JSON)` and `Export Wiretap Log (CSV)` downloads.

### 6.2 Backend Implementation (FastAPI + Bounded Async Queue)

`backend/app/main.py` initializes the SQLite `KeyDirectoryDB` and `RelayHub` inside an async `lifespan` context manager that starts and gracefully drains `BoundedRelayQueue` workers (`METASHIELD_QUEUE_MAX_SIZE=1000`, `METASHIELD_QUEUE_WORKERS=2`). HTTP security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `X-Zero-Knowledge-Relay: true`) are applied via middleware, and CORS restricts origins to explicit local/production allow-lists.

---

## 7. Testing and Validation

### 7.1 Verification Runs

All tests and benchmarks were executed on Windows 11 (Python 3.14.5, FastAPI 0.165.2, cryptography 51.0.1, kyber-py 1.2.0, scikit-learn 1.9.1, Node.js 24.15.0, Vitest 3.2.7, Vite 6.4.6).

*Table 7.1: Automated verification runs*

| Run | Command / Scope | Result | Duration |
| :--- | :--- | :--- | :--- |
| 1 | Backend unit & integration suite (`pytest -v`) | **14 passed, 0 failed** | 0.77 s |
| 2 | Frontend crypto unit suite (`npm test` / Vitest) | **5 passed, 0 failed** | 0.70 s |
| 3 | Frontend TypeScript check & production build (`npm run build`) | **Build succeeded (0 errors)** | 1.41 s |
| 4 | Traffic-analysis 5-config ablation (`python -m evaluation.traffic_benchmark`) | **300 sessions, 5 seeds complete** | ~6 s |
| 5 | Crypto latency & queue load suite (`python -m evaluation.performance_suite`) | **0 unexplained loss across 4 loads** | ~9 s |
| 6 | Live 4-view browser verification (`http://127.0.0.1:5173/`) | **6/6 UI & crypto checks passed, 0 console errors** | Live |

### 7.2 Security and Robustness Verifications

*Table 7.2: Security and robustness test matrix*

| ID | Verification Objective | Observed Result | Status |
| :--- | :--- | :--- | :--- |
| **S01** | Hybrid PQXDH + bidirectional Double Ratchet + out-of-order burst | Both Python and TypeScript decrypt out-of-order bursts; Safety Numbers match identically | **Pass** |
| **S02** | Mid-session `ML-KEM-768` PQ Re-Key (turn boundary & mid-burst) | Root Key / Chain Key rotate with 1,088 B ML-KEM ciphertext; subsequent turns decrypt cleanly | **Pass** |
| **S03** | Ciphertext 1-bit flip & AAD header `msg_num` tampering | `AES-256-GCM` raises `TamperDetectedError`; ratchet rolls back atomically; legitimate packet still decrypts | **Pass** |
| **S04** | Replay attack on previously decrypted envelope | Double Ratchet `seen_messages` raises `ReplayAttackError` immediately | **Pass** |
| **S05** | Compromised relay MITM `ML-KEM-768` public-key swap | Local `Ed25519` signature check raises `SignatureVerificationError` before encapsulation | **Pass** |
| **S06** | PQ Sealed Sender real vs. decoy chaff indistinguishability | `sender = None` on wire; identical sealed ciphertext byte length; tampered outer shell rejected | **Pass** |
| **S07** | Admin route auth without key / wrong key in production | `HTTP 403` when unconfigured (fail-closed); `HTTP 401` on invalid key; `HTTP 200` on exact match | **Pass** |
| **S08** | Dead-letter credential scrubbing | Recursive scrubber masks `api_key`, `private_key`, `auth_token` -> `[REDACTED]` | **Pass** |
| **S09** | Sustained-load burst (1,049 envelopes into 500-slot queue) | 500 completed, 49 LRU duplicates, 500 `HTTP 429` rejected, **0 unexplained loss** | **Pass** |
| **S10** | Session-grouped ablation split integrity | Zero session overlap across 5 seeds (210 train / 90 test sessions per seed) | **Pass** |

---

## 8. Results and Discussion

### 8.1 Empirical Traffic-Analysis Ablation (Configs A–E)

The synthetic communication benchmark (`dataset_sha256: e5d97a05…a86b34d`) comprises **300 independent sessions** (60 per class: `short_ack`, `casual_chat`, `urgent_incident_burst`, `code_snippet_share`, `periodic_heartbeat`; 1,658 total messages) observed over a 14-second window. For each defense configuration, a 200-tree Random Forest adversary observes strictly wire-level features (14 dimensions: packet count, size statistics, unique size count, inter-arrival timing statistics, burstiness CV, rate) with zero plaintext access.

*Table 8.1: Five-configuration adversarial traffic-analysis ablation results (5-seed session-grouped mean ± std; random-chance floor = 0.2000; max entropy = 2.3219 bits)*

| Configuration | Adv. Accuracy (5-seed) | Adv. Macro F1 | Relay Sender Attr. | MI(Size) | MI(Count) | Avg Wire / Sess. | BW Overhead | Added Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **A: Raw PQXDH E2EE** | `1.0000 ± 0.0000` | `1.0000` | `100%` | `2.3019 b` | `1.5880 b` | `3,746 B` | `1.00×` | `+0.0 ms` |
| **B: +Padmé Padding** | `1.0000 ± 0.0000` | `1.0000` | `100%` | `1.8083 b` | `1.5880 b` | `4,002 B` | `1.07×` | `+0.0 ms` |
| **C: +PQ Sealed Sender** | `1.0000 ± 0.0000` | `1.0000` | **`20%`** | `0.6908 b` | `1.5880 b` | `17,332 B` | `4.63×` | `+0.0 ms` |
| **D: +Poisson Chaff & Mix** | `0.7978 ± 0.0267` | `0.7968` | `100%` | `1.2151 b` | `0.2555 b` | `10,162 B` | `2.71×` | `+1,425.4 ms` |
| **E: Full MetaShield-PQ** | **`0.1889 ± 0.0507`** | **`0.1887`** | **`20%`** | **`0.0000 b`** | **`0.1681 b`** | `124,217 B` | `33.16×` | `+1,348.1 ms` |

![Side-by-side confusion matrices Config A vs Config E](figures/fig_8_1_confusion_matrices.png)
*Figure 8.1: Held-out confusion matrices (90 sessions) comparing Config A (Raw PQXDH E2EE, 100.0% adversary accuracy) against Config E (Full MetaShield-PQ Stack, 15.6% held-out / 18.9% 5-seed mean — indistinguishable from 20% random chance).*

![Ablation comparison across Configs A-E](figures/fig_8_2_ablation_comparison.png)
*Figure 8.2: Adversary accuracy, Macro F1, relay sender attribution, and empirical Mutual Information across Defense Configs A–E.*

![Per-class leakage breakdown](figures/fig_8_3_per_class_leakage.png)
*Figure 8.3: Adversary per-class recall by activity archetype under Config A versus Config E.*

**Key Scientific Finding:** Partial metadata defenses fail decisively against an adaptive classifier:
* **Padmé alone (Config B)** incurs only `1.07×` bandwidth and cuts `MI(Size)` from `2.3019` to `1.8083 bits`, yet the adversary maintains **100.0% accuracy** because inter-arrival timing and packet counts remain intact.
* **PQ Sealed Sender (Config C)** breaks direct social-graph attribution (`100% → 20%` random chance across 5 peers) and lowers `MI(Size)` to `0.6908 bits`, yet still leaves activity classification at **100.0%**.
* **Poisson Chaff + Mix without uniform cells (Config D)** reduces `MI(Count)` sharply (`1.5880 → 0.2555 bits`) and confuses `short_ack` with `periodic_heartbeat` (61.1% recall each), but larger Padmé buckets (`code_snippet_share`, `urgent_incident_burst`) still allow **79.8%** classification accuracy.
* **Full Stack (Config E)** eliminates wire-size Mutual Information (**`0.0000 bits`**), eliminates relay sender attribution (**`20%`**), and collapses adversary accuracy across all five activity archetypes to **`18.89% ± 5.07%`**—statistically matching random guessing (`20.0%`)—at a quantified cost of `33.16×` wire bandwidth and `+1,348.1 ms` mean shaping/mix delay.

### 8.2 Per-Stage Cryptographic Latency & Privacy-Cost Pareto Frontier

*Table 8.2: Per-stage cryptographic latency profile (median, mean, p95 over 30 iterations, Python reference implementation)*

| Cryptographic Primitive / Stage | Median (ms) | Mean (ms) | p95 (ms) | Wire Artifact Size |
| :--- | :---: | :---: | :---: | :---: |
| `Padmé` pad + unpad (180 B) | `0.0007` | `0.0015` | `0.0018` | $\le 1.12\times$ payload |
| Classical `X25519` DH exchange | `0.0194` | `0.0195` | `0.0200` | 32 B pubkey |
| Double Ratchet steady-state round-trip | `0.0247` | `0.0264` | `0.0278` | 421 B JSON envelope |
| `Ed25519` signature verification | `0.0656` | `0.0713` | `0.0808` | 32 B pub / 64 B sig |
| `ML-KEM-768` KeyGen (FIPS 203) | `2.1200` | `2.1190` | `2.2936` | 1,184 B pubkey |
| `ML-KEM-768` Encapsulate | `2.7196` | `2.7848` | `3.1973` | 1,088 B ciphertext |
| `PQ Sealed Sender` seal (4 KB cell) | `3.0402` | `3.0675` | `3.2941` | 7,221 B JSON envelope |
| Hybrid `PQXDH` full session initiation | `3.5132` | `3.5310` | `3.7770` | 3,683 B initial JSON |
| `ML-KEM-768` Decapsulate | `4.0025` | `4.0106` | `4.4187` | 32 B shared secret |
| `PQ Sealed Sender` unseal (4 KB cell) | `4.1637` | `4.1746` | `4.7054` | 7,221 B JSON envelope |

![Privacy vs Bandwidth Pareto and Per-Stage Latency](figures/fig_8_4_pareto_and_latency.png)
*Figure 8.4: (Left) Privacy-versus-bandwidth Pareto frontier across Configs A–E. (Right) Per-stage cryptographic latency breakdown.*

### 8.3 Sustained-Load Bounded Queue Accounting

*Table 8.3: Bounded relay queue accounting across sustained and burst workloads (capacity = 500, workers = 2, policy = `REJECT / HTTP 429`, ~5% duplicate injection)*

| Workload | Streamed | Accepted | Completed | LRU Dup | Rejected (429) | Unexplained Loss | Admission EPS | Completed EPS | Peak Mem |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **100** | 104 | 100 | 100 | 4 | 0 | **0** | `42,714` | `127.45` | `0.09 MB` |
| **250** | 262 | 250 | 250 | 12 | 0 | **0** | `50,958` | `128.07` | `0.19 MB` |
| **500** | 524 | 500 | 500 | 24 | 0 | **0** | `42,302` | `127.76` | `0.39 MB` |
| **1,000 (burst)** | 1,049 | 500 | 500 | 49 | **500** | **0** | `39,566` | `127.00` | `0.72 MB` |

![Sustained-load queue accounting](figures/fig_8_5_queue_accounting.png)
*Figure 8.5: Sustained-load bounded queue accounting confirming zero unexplained event loss across all four workloads.*

### 8.4 Security Observations

*Table 8.4: Verified properties versus non-goals*

| Property | Verified Behavior | Verdict |
| :--- | :--- | :--- |
| Post-quantum confidentiality (HNDL) | Hybrid `ML-KEM-768` (FIPS 203) + `X25519` PQXDH + on-demand PQ re-keying | **Provided** |
| Forward secrecy & post-compromise healing | Per-message KDF erasure + per-turn X25519 DH ratchet + atomic GCM rollback | **Provided** |
| Tamper, AAD, Replay, & MITM defense | 100% blocked in unit, API, and live browser active-attacker verification | **Provided** |
| Metadata & side-channel defense (Config E) | Adversary acc `100% → 18.9%`, `MI(Size)` `2.30 → 0.00 b`, sender attr `100% → 20%` | **Provided** |
| Zero silent event loss under overload | 0 unexplained loss; explicit `HTTP 429` back-pressure & 100k LRU dedup | **Provided** |
| Admin authentication & DLQ redaction | Constant-time HMAC (`401`/`403` fail-closed); recursive credential masking | **Provided** |
| Multi-hop onion mixnet anonymity | Single-relay topology; relay still observes recipient identity & IP connection | **Not provided** |
| Post-quantum identity signatures | Pre-keys signed with classical `Ed25519` (`ML-DSA-65` planned) | **Not provided** |
| Durable crash-safe queue | In-memory `asyncio.Queue` (`is_durable = False`); graceful drain only | **Not provided** |

---

## 9. Security Analysis and Future Scope

### 9.1 Threat Analysis

*Table 9.1: Threat analysis, implemented controls, and residual recommendations*

| Threat | Implemented Mitigation | Residual Gap / Recommendation |
| :--- | :--- | :--- |
| **Quantum "Harvest Now, Decrypt Later"** | Hybrid `ML-KEM-768` + `X25519` PQXDH & mid-session PQ re-key | Migrate `Ed25519` identity signatures to hybrid `Ed25519 + ML-DSA-65` (FIPS 204) |
| **In-Transit Ciphertext / Header Tampering** | 128-bit `AES-256-GCM` over canonical AAD + atomic state rollback | – |
| **Envelope Replay Attack** | Double Ratchet `seen_messages` set + per-message key erasure | Persist replay window across client reloads in encrypted IndexedDB |
| **Compromised Relay MITM Key Swap** | Local client `Ed25519` pre-key signature verification + 60-digit Safety Numbers | Enforce out-of-band Safety Number pinning to defeat full TOFU identity replacement |
| **Traffic-Analysis & Length Fingerprinting** | Config E: 4 KB uniform cells + 1.25 Hz Poisson chaff + 400 ms mix batching | Tune adaptive $\lambda$ rates for mobile battery/bandwidth budgets |
| **Social-Graph Reconstruction at Relay** | PQ Sealed Sender (`sender = null`) hides sender identity & chaff status | Add 3-hop Sphinx onion routing across independent relays to hide recipient/IP |
| **Relay Flood / Resource Exhaustion** | Bounded `asyncio.Queue`, `HTTP 429` back-pressure, 100k LRU dedup | Add per-IP token-bucket rate limiting and external Redis/Kafka broker |
| **Unauthorized Admin Access / Secret Leak** | Constant-time admin key (`403` fail-closed in prod), redacted DLQ | Add mTLS or OIDC RBAC for multi-operator deployments |

### 9.2 Existing Limitations

*Table 9.2: Explicit system limitations*

| ID | Limitation | Type |
| :--- | :--- | :--- |
| **L1** | Traffic-analysis ablation metrics derive from a controlled 300-session synthetic benchmark, not live WAN packet captures. | Verified |
| **L2** | Full metadata privacy (Config E) requires `33.16×` wire bandwidth and `+1.35 s` mean shaping latency relative to raw E2EE. | Verified |
| **L3** | Single-relay architecture: PQ Sealed Sender hides `sender` from the relay, but the relay still observes `recipient` and client network sockets. | Verified |
| **L4** | Client private keys live in volatile browser memory for demonstration and remain exposed to endpoint compromise or XSS. | Verified |
| **L5** | Bounded relay queue is in-memory (`is_durable = False`); abnormal process termination drops in-flight queued envelopes. | Verified |
| **L6** | Pre-key bundle authentication uses classical `Ed25519` rather than post-quantum `ML-DSA` (FIPS 204). | Verified |

### 9.3 Future Enhancements

1. **Hybrid Post-Quantum Identity Signatures (`ML-DSA-65` / NIST FIPS 204):** Dual-sign Pre-Key Bundles with `Ed25519 + ML-DSA-65` for quantum-resistant real-time authentication.
2. **Multi-Hop Sphinx / PQ Onion Routing:** Extend PQ Sealed Sender across 3 independent mix nodes so no single server observes both sender IP and recipient.
3. **Adaptive Rate Control:** Dynamically adjust Poisson $\lambda$ and cell sizes based on session activity tiers to narrow the Config E bandwidth gap from `33×` toward `4–8×` while preserving low Mutual Information.
4. **Durable Broker & Native Enclave Client:** Replace the in-memory `asyncio.Queue` with Redis Streams/Kafka and port the TypeScript crypto core to a native Rust/WebAssembly enclave client.

---

## 10. Results Screenshots

![01 Live Studio](figures/ui_latest_01_studio.png)
*Figure 10.1: MetaShield-PQ v2.0 — 01 Live Studio showing Hybrid PQXDH, PQ Sealed Sender (`sender = null`), defeated Tamper Ciphertext attack alert, decoy chaff counters, and Live Wire Inspector.*

![02 Traffic-Analysis Lab](figures/ui_latest_02_traffic_lab.png)
*Figure 10.2: MetaShield-PQ v2.0 — 02 Traffic-Analysis Lab showing the concentric hexagonal Config E Privacy Gauge (`81.1%`), 5-config ablation table, and Config A vs. Config E confusion matrices.*

![03 Metadata & Ratchet Graph](figures/ui_latest_03_metadata_graph.png)
*Figure 10.3: MetaShield-PQ v2.0 — 03 Metadata & Ratchet Graph showing the Relay-Observed Isometric Topology (`SEALED` vs. `EXPOSED`), Shannon size entropy, packet size histogram, and Double Ratchet timeline.*

![04 Audit Reports](figures/ui_latest_04_audit_reports.png)
*Figure 10.4: MetaShield-PQ v2.0 — 04 Audit Reports displaying per-stage cryptographic latencies, sustained-load bounded-queue accounting (`0` unexplained loss), and JSON/CSV export actions.*

---

## 11. Conclusion

MetaShield-PQ demonstrates that upgrading encrypted communication to post-quantum primitives (`ML-KEM-768 + X25519` PQXDH and Double Ratchet) is necessary for content confidentiality against quantum adversaries, yet **insufficient on its own** to protect communication privacy: under raw post-quantum E2EE (Config A), a passive traffic-analysis classifier achieved **100.0% accuracy** and **2.30 bits** of wire-size Mutual Information while the relay observed **100%** of social-graph sender edges. By composing uniform 4 KB fixed-cell padding, Post-Quantum Sealed Sender (`sender = null`), 1.25 Hz Poisson cover traffic, and 400 ms mix-window batching (Config E), MetaShield-PQ collapsed adversary classification to **18.89% ± 5.07%** (matching the 20% random-chance floor), eliminated wire-size Mutual Information (**0.0000 bits**), and reduced direct relay sender attribution to **20%**, while quantifying the exact `33.16×` bandwidth and `+1,348 ms` latency trade-off. Paired with a hardened bounded-queue FastAPI relay (`39.6k–51.0k` admission EPS, `0` unexplained loss), 19 passing automated tests, and a live 4-view verification workstation, MetaShield-PQ bridges modern post-quantum cryptography with rigorous empirical network-security engineering.

---

## References

1. National Institute of Standards and Technology (NIST), *"Module-Lattice-Based Key-Encapsulation Mechanism Standard (ML-KEM),"* FIPS PUB 203, August 2024.
2. E. Kret and R. Schmidt, *"The PQXDH Key Agreement Protocol,"* Signal Messenger Specification, Revision 3, 2023.
3. T. Perrin and M. Marlinspike, *"The Double Ratchet Algorithm,"* Signal Messenger Specification, Revision 1, 2016.
4. K. Nikitin, L. Barman, W. Lueks, M. Underwood, J.-P. Hubaux, and B. Ford, *"Reducing Metadata Leakage from Encrypted Files and Communication with PURBs,"* Proc. IEEE Symposium on Security and Privacy (S&P), 2019 (Padmé padding).
5. A. M. Piotrowska, J. Hayes, T. Elahi, S. Meiser, and G. Danezis, *"The Loopix Anonymity System,"* Proc. 26th USENIX Security Symposium, 2017.
6. L. Breiman, *"Random Forests,"* Machine Learning, vol. 45, no. 1, pp. 5–32, 2001.
7. J. Lund, *"Technology Preview: Sealed Sender for Signal,"* Signal Engineering Blog, 2018.
8. H. Krawczyk and P. Eronen, *"HMAC-based Extract-and-Expand Key Derivation Function (HKDF),"* IETF RFC 5869, 2010.
9. M. Dworkin, *"Recommendation for Block Cipher Modes of Operation: Galois/Counter Mode (GCM) and GMAC,"* NIST SP 800-38D, 2007.
10. F. Pedregosa et al., *"Scikit-learn: Machine Learning in Python,"* J. Mach. Learn. Res., vol. 12, pp. 2825–2830, 2011.

---

## 12. Appendix

### Appendix A: Repository Structure

```text
a:\Cryptography\
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI REST/WS server, security headers, lifespan
│   │   ├── models.py                # Pydantic v2 models (PreKeyBundle, Envelope, SealedEnvelope)
│   │   ├── verify.py                # Domain-separated Ed25519 bundle verifier
│   │   ├── database.py              # SQLite key directory & offline queue
│   │   ├── security.py              # Constant-time admin auth & DLQ credential redaction
│   │   ├── queue.py                 # Bounded asyncio.Queue, 100k LRU dedup, mix shuffler
│   │   └── relay.py                 # Zero-knowledge & Sealed Sender router + Attack Simulator
│   ├── crypto_suite/
│   │   ├── protocol.py              # Python reference Hybrid PQXDH + Double Ratchet
│   │   └── benchmarks.py            # Classical vs. Post-Quantum quick benchmarks
│   ├── privacy/
│   │   ├── padding.py               # Padmé & Fixed-Cell padding
│   │   ├── sealed_sender.py         # Post-Quantum Sealed Sender (X25519 + ML-KEM-768)
│   │   └── shaper.py                # Defense Configs A-E & Poisson scheduler
│   ├── evaluation/
│   │   ├── traffic_benchmark.py     # 5-config session-grouped adversarial ablation suite
│   │   ├── performance_suite.py     # Per-stage latency & sustained-load queue benchmarks
│   │   └── generate_figures.py      # Publication matplotlib diagram & chart generator
│   ├── tests/
│   │   ├── test_protocol.py         # PQXDH, Double Ratchet, PQ re-key, tamper/replay/MITM
│   │   ├── test_api.py              # FastAPI REST/WS & active attack simulator tests
│   │   └── test_privacy_and_queue.py# Padmé, Sealed Sender, DLQ redaction, admin auth, queue
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── crypto/                  # TypeScript E2EE + Padmé + PQ Sealed Sender + Vitest suite
│   │   ├── components/              # ChatPane, WireInspector, RatchetGraph, AttackBar,
│   │   │                            # SafetyNumberModal, TrafficLabView, MetadataGraphView, AuditReportsView
│   │   └── App.tsx
│   └── package.json
├── data/eval/                       # Reproducible JSON evaluation artifacts
├── docs/
│   ├── METASHIELD_PQ_REPORT.md      # This technical report
│   └── figures/                     # Generated matplotlib figures & live UI screenshots
├── README.md
└── SECURITY.md
```

### Appendix B: Setup and Verification Commands

```powershell
# 1. Start FastAPI Zero-Knowledge Relay (port 8010)
cd backend
$env:PYTHONPATH="."
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8010

# 2. Start React 19 + TypeScript Frontend (port 5173)
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173

# 3. Run Automated Tests & Production Build
cd backend; $env:PYTHONPATH="."; .\.venv\Scripts\pytest.exe -v
cd ..\frontend; npm test; npm run build

# 4. Reproduce Evaluation Artifacts & Figures
cd ..\backend; $env:PYTHONPATH="."
.\.venv\Scripts\python.exe -m evaluation.traffic_benchmark
.\.venv\Scripts\python.exe -m evaluation.performance_suite
.\.venv\Scripts\python.exe -m evaluation.generate_figures

# 5. Verify Artifact SHA-256 Digests
Get-FileHash ..\data\eval\*.json -Algorithm SHA256
# ablation_report.json:        17FA35886EC840830C1C66C262DB2CDAF0C10DB4E0416919093C0E9379284E2B
# performance_benchmarks.json: 9446BE2F7D5680BADC657067A55A6AAEAF99700EA54665BE5AFE8C80EBDBD956
# queue_load_report.json:      9A857E461516C3B74B2B0E3833B1A2128B51C00C516561DDD599BCBECB47E266
```

### Appendix C: Glossary

| Term | Definition |
| :--- | :--- |
| **ML-KEM-768** | NIST FIPS 203 lattice-based Key Encapsulation Mechanism (~AES-192 quantum security; 1,184 B pubkey, 1,088 B CT) |
| **PQXDH** | Post-Quantum Extended Diffie-Hellman combining classical ECDH (`X25519`) with `ML-KEM` |
| **Double Ratchet** | Key-evolution protocol combining symmetric KDF chains (forward secrecy) with ephemeral DH exchanges (PCS) |
| **PQ Sealed Sender** | Ephemeral `X25519 + ML-KEM-768` outer envelope hiding sender identity (`sender = null`) from the relay |
| **Padmé Padding** | Length-hiding scheme with $\le 12\%$ overhead and $O(\log \log L)$ information leakage |
| **Poisson Chaff** | Decoy encrypted packets emitted on a memoryless $\text{Exp}(\lambda)$ schedule to mask real typing bursts |
| **Mutual Information $I(Y; X)$** | Information-theoretic bits shared between true activity class $Y$ and observable wire feature $X$ |
| **HNDL** | "Harvest Now, Decrypt Later" adversary recording encrypted traffic today for future quantum decryption |
| **AAD** | Additional Authenticated Data bound into `AES-256-GCM`'s authentication tag without being encrypted |

### Appendix D: Feature-Verification Matrix

| Feature | Implementation File(s) | Status | Verification Evidence |
| :--- | :--- | :--- | :--- |
| Hybrid PQXDH (`ML-KEM-768 + X25519`) | `pqxdh.ts`, `protocol.py` | **Verified** | 14 pytest + 5 Vitest + live browser handshake |
| Double Ratchet + Mid-Session PQ Re-Key | `ratchet.ts`, `protocol.py` | **Verified** | Turn-boundary & mid-burst tests; live UI |
| Tamper / AAD / Replay / MITM Rejection | `ratchet.ts`, `relay.py` | **Verified** | Atomic rollback tests + live Active Attack Bar |
| Padmé & 4 KB Fixed-Cell Padding | `padding.py`, `privacy.ts` | **Verified** | Overhead bound & uniform-cell unit tests |
| PQ Sealed Sender & Decoy Chaff | `sealed_sender.py`, `privacy.ts` | **Verified** | `sender = null`, identical real/chaff byte size, `Chaff ↓1` |
| 5-Config Traffic-Analysis Ablation | `evaluation/traffic_benchmark.py` | **Verified** | Acc `100% → 18.9%`, `MI(Size)` `2.30 → 0.00 b` |
| Bounded Queue, LRU Dedup & `HTTP 429` | `app/queue.py`, `performance_suite.py` | **Verified** | `39.6k–51.0k` admit EPS; 0 unexplained loss |
| Constant-Time Admin Auth & Redacted DLQ | `app/security.py` | **Verified** | `401`/`403` fail-closed & recursive redaction tests |
| 4-View Dashboard + JSON/CSV Export | `App.tsx`, `TrafficLabView.tsx`, `MetadataGraphView.tsx`, `AuditReportsView.tsx` | **Verified** | Live 4-view browser pass, 0 console errors |
| Multi-Hop Onion Mixnet | – | **Not implemented** | Explicit non-goal (Section 9.2, L3) |
| Post-Quantum Identity Signatures (`ML-DSA`) | – | **Not implemented** | Planned future enhancement (Section 9.3) |
