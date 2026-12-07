# MetaShield-PQ — Post-Quantum Metadata-Private Messaging & Empirical Side-Channel Evaluation Platform

**MetaShield-PQ (`v2.0.0`)** is a full-stack applied cryptography and network security engineering platform combining:
* **Zero-Trust Hybrid Post-Quantum E2EE (`ML-KEM-768` NIST FIPS 203 + `X25519` PQXDH + Double Ratchet + `AES-256-GCM`)** running exclusively on the client (TypeScript/React 19 + Python reference suite),
* **Composable Metadata-Privacy Defenses (Configs A–E):** Padmé / 4 KB Fixed-Cell Padding, **Post-Quantum Sealed Sender** (`sender = null` on the wire), **Poisson Constant-Rate Cover Traffic (Chaff)**, and **400 ms Relay Mix-Window Batching**,
* **Hardened FastAPI Zero-Knowledge Relay:** Bounded async queue (`HTTP 429` back-pressure), 100k-entry two-key LRU deduplication, redacted dead-letter queue, constant-time admin auth, and an opt-in **Active Attacker Simulator** (Bit-Flip, AAD Tamper, Replay, MITM Key Swap),
* **Leakage-Free Adversarial Traffic-Analysis Evaluation Suite** with reproducible JSON artifacts, 8 publication-grade figures, and a complete **[Technical Report](docs/METASHIELD_PQ_REPORT.md)**.

---

## Headline Empirical Results (5-Config Ablation Study)

Evaluated across **300 session-grouped scenarios** (1,658 messages, 5 activity archetypes, 5 independent random seeds, **zero session overlap**, random-chance floor = `20.0%`):

| Defense Configuration | Adversary Acc (5-seed) | Relay Sender Attribution | MI(Class; Size) | Bandwidth | Added Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **A: Raw PQXDH E2EE** | `100.0% ± 0.0%` | `100%` | `2.302 bits` | `1.00×` | `+0 ms` |
| **B: +Padmé Padding** | `100.0% ± 0.0%` | `100%` | `1.808 bits` | `1.07×` | `+0 ms` |
| **C: +PQ Sealed Sender** | `100.0% ± 0.0%` | **`20%`** | `0.691 bits` | `4.63×` | `+0 ms` |
| **D: +Poisson Chaff & Mix** | `79.8% ± 2.7%` | `100%` | `1.215 bits` | `2.71×` | `+1,425 ms` |
| **E: Full MetaShield-PQ Stack** | **`18.9% ± 5.1%`** | **`20%`** | **`0.000 bits`** | `33.16×` | `+1,348 ms` |

* **Key Finding:** Partial metadata defenses (Padmé alone or Chaff alone) fail against an adaptive traffic-analysis classifier. Only composing **4 KB uniform cells + PQ Sealed Sender + Poisson Chaff + 400 ms Mix Batching (Config E)** collapses adversary accuracy to random guessing (`18.9%`) and eliminates wire-size Mutual Information (`0.000 bits`).
* **Queue Reliability:** Bounded async admission achieves **`39,566–50,958 EPS`** with **`0` unexplained event loss** across 100–1,000 burst workloads (`500` explicit `HTTP 429` rejections under burst saturation).

---

## 4-View Operational Dashboard

1. **Live Studio:** Split-screen dual zero-trust clients (`Alice ↔ Bob`) or Single-User multi-tab mode, live Defense Config A–E switcher, `Emit Decoy Chaff` button, Active Attacker Simulator bar, 60-digit Safety Number modal, and Live Wire Inspector (`plaintext = null`, `sender = NULL`).
2. **Traffic-Analysis Lab:** Live KPI cards, interactive 5-config ablation comparison table, and side-by-side Config A vs. Config E Confusion Matrix heatmaps.
3. **Metadata & Ratchet Graph:** Live SVG Relay-Observed Social Graph (`EXPOSED` vs. `SEALED (null)` edges), packet-size distribution sparkline, Shannon size-entropy meter, and Double Ratchet Key-Schedule visualizer.
4. **Audit Reports:** Per-stage cryptographic latency profile, sustained-load bounded-queue accounting table, and one-click **Export Audit Report (JSON)** / **Export Wiretap Log (CSV)**.

---

## Quickstart

### 1. Start the Hardened FastAPI Relay
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
$env:PYTHONPATH="."
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8010
```

### 2. Start the 4-View React + TypeScript Dashboard
```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```
Open **http://127.0.0.1:5173/**.

### 3. Run Tests, Ablations & Figure Generation
```powershell
# Backend tests (14 passed)
cd backend; $env:PYTHONPATH="."; .\.venv\Scripts\pytest.exe -v

# Frontend crypto & Poisson chaff tests (6 passed) & production build
cd ..\frontend; npm test; npm run build

# Reproduce JSON evaluation artifacts, dark-HUD figures & Word report
cd ..\backend; $env:PYTHONPATH="."
.\.venv\Scripts\python.exe -m evaluation.traffic_benchmark
.\.venv\Scripts\python.exe -m evaluation.performance_suite
.\.venv\Scripts\python.exe -m evaluation.render_publication_figures
.\.venv\Scripts\python.exe -m evaluation.build_docx_report
```

---

## Deployment (Docker, Render & Vercel)

### 1. Full Stack via Docker Compose
```bash
docker compose up --build
# Frontend HUD: http://localhost:8080  |  Backend Relay: http://localhost:8010/api/health
```

### 2. Cloud Deploy from GitHub (Render + Vercel)
- **Backend Relay (Render):** Connect this GitHub repo to Render using [`render.yaml`](render.yaml) (builds [`backend/Dockerfile`](backend/Dockerfile), auto-generates `METASHIELD_ADMIN_KEY`, and probes `/api/health`). Set `METASHIELD_CORS_ORIGINS` to your Vercel URL.
- **Frontend SPA (Vercel):** Import the `frontend/` directory in Vercel (uses [`frontend/vercel.json`](frontend/vercel.json)) and set `VITE_API_BASE` to your deployed Render relay URL (see [`frontend/.env.example`](frontend/.env.example)).

---

## Documentation
* **[Word Technical Report](docs/MetaShield-PQ_Report_Final.docx)** — Publication-formatted DOCX report with dark-HUD architecture diagrams, empirical ablation charts, and live UI screenshots.
* **[Threat Model & Security Analysis](SECURITY.md)** — Adversary model, guarantees, and explicit non-goals.
