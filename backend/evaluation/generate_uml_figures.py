"""Generate remaining UML & architecture diagrams matching AEGIS-ML's figure suite."""

from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
FIG_DIR = PROJECT_ROOT / "docs" / "figures"

plt.rcParams.update({"font.family": "DejaVu Sans", "figure.facecolor": "white", "savefig.dpi": 180})


def _box(ax, x, y, w, h, title, body="", fc="#e8f1fb", ec="#1e40af", lw=1.3, fs=8.5):
    rect = patches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.018",
        facecolor=fc, edgecolor=ec, linewidth=lw,
    )
    ax.add_patch(rect)
    if body:
        ax.text(x + w / 2, y + h * 0.72, title, ha="center", va="center", fontsize=fs, fontweight="bold", color="#0f172a")
        ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center", fontsize=fs - 1.3, color="#334155")
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=fs, fontweight="bold", color="#0f172a")


def _oval(ax, cx, cy, w, h, text, fc="#dbeafe", ec="#1d4ed8", fs=8.2):
    el = patches.Ellipse((cx, cy), w, h, facecolor=fc, edgecolor=ec, linewidth=1.3)
    ax.add_patch(el)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color="#0f172a")


def _stick_actor(ax, cx, cy, label, color="#1d4ed8"):
    head = patches.Circle((cx, cy + 0.045), 0.018, fill=False, ec=color, lw=1.6)
    ax.add_patch(head)
    ax.plot([cx, cx], [cy + 0.027, cy - 0.022], color=color, lw=1.6)
    ax.plot([cx - 0.024, cx + 0.024], [cy + 0.012, cy + 0.012], color=color, lw=1.6)
    ax.plot([cx, cx - 0.02], [cy - 0.022, cy - 0.06], color=color, lw=1.6)
    ax.plot([cx, cx + 0.02], [cy - 0.022, cy - 0.06], color=color, lw=1.6)
    ax.text(cx, cy - 0.09, label, ha="center", va="top", fontsize=8.3, fontweight="bold", color=color)


def _arrow(ax, x1, y1, x2, y2, color="#475569", label="", ls="-"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.32", color=color, lw=1.3, linestyle=ls),
    )
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.016, label, ha="center", va="bottom", fontsize=7.5, color=color, fontweight="bold")


def draw_use_case():
    fig, ax = plt.subplots(figsize=(10.2, 7.6))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.97, "Zero-trust client keys stay in browser memory; privileged relay routes require METASHIELD_ADMIN_KEY.",
            ha="center", va="center", fontsize=8.3, style="italic", color="#475569")
    boundary = patches.Rectangle((0.20, 0.05), 0.60, 0.88, fill=False, ec="#0f172a", lw=1.8)
    ax.add_patch(boundary)
    ax.text(0.50, 0.905, "MetaShield-PQ System", ha="center", va="center", fontsize=11, fontweight="bold", color="#0f172a")

    _stick_actor(ax, 0.08, 0.66, "Communicating\nUsers (Alice/Bob)", "#1d4ed8")
    _stick_actor(ax, 0.08, 0.24, "Security Analyst /\nEvaluator", "#15803d")
    _stick_actor(ax, 0.92, 0.66, "Relay Administrator\n(Admin Key)", "#b91c1c")
    _stick_actor(ax, 0.92, 0.24, "Active Adversary\nSimulator", "#7c3aed")

    ucs = [
        (0.50, 0.83, "Register Ed25519-signed\nX25519 + ML-KEM-768 bundle", "#dbeafe", "#1d4ed8"),
        (0.50, 0.74, "Establish Hybrid PQXDH session &\nDouble Ratchet messaging", "#dbeafe", "#1d4ed8"),
        (0.50, 0.65, "Trigger PQ Re-Key, Safety #\nverification & PQ Sealed chaff", "#dbeafe", "#1d4ed8"),
        (0.50, 0.56, "Switch Defense Configs A–E &\ninspect Wiretap / Social Graph", "#dcfce7", "#15803d"),
        (0.50, 0.46, "Run 5-Config Traffic-Analysis\nAblation & export JSON / CSV", "#dcfce7", "#15803d"),
        (0.50, 0.35, "Inspect redacted Dead-Letter\nQueue & reset queue metrics", "#ffe4e6", "#b91c1c"),
        (0.50, 0.24, "Arm Bit-Flip / AAD Tamper /\nMITM Key Swap & Replay Packet", "#ede9fe", "#7c3aed"),
        (0.50, 0.13, "Submit HTTP enqueue bursts\n(LRU dedup + HTTP 429 test)", "#ffedd5", "#c2410c"),
    ]
    for cx, cy, txt, fc, ec in ucs:
        _oval(ax, cx, cy, 0.44, 0.078, txt, fc=fc, ec=ec, fs=8.0)

    # Actor lines
    for y in (0.83, 0.74, 0.65):
        ax.plot([0.12, 0.28], [0.66, y], color="#1d4ed8", lw=1.1)
    for y in (0.56, 0.46, 0.13):
        ax.plot([0.12, 0.28], [0.24, y], color="#15803d", lw=1.1)
    for y in (0.35, 0.13):
        ax.plot([0.88, 0.72], [0.66, y], color="#b91c1c", lw=1.1)
    for y in (0.24, 0.56):
        ax.plot([0.88, 0.72], [0.24, y], color="#7c3aed", lw=1.1)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_4_1_use_case.png", bbox_inches="tight")
    plt.close(fig)


def draw_activity():
    fig, ax = plt.subplots(figsize=(10.5, 7.6))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.25, 0.96, "(a) Relay Admission & Mix-Window Routing", ha="center", fontsize=10.5, fontweight="bold", color="#1e3a8a")
    ax.text(0.75, 0.96, "(b) Client Zero-Trust Unseal & Double Ratchet", ha="center", fontsize=10.5, fontweight="bold", color="#1e3a8a")
    ax.plot([0.5, 0.5], [0.04, 0.94], color="#cbd5e1", lw=1.2, ls="--")

    # Left column: Admission
    ax.add_patch(patches.Circle((0.20, 0.90), 0.015, fc="#1e3a8a"))
    _arrow(ax, 0.20, 0.885, 0.20, 0.835)
    _box(ax, 0.06, 0.76, 0.28, 0.075, "Envelope Received\n(Standard or PQ Sealed)", fc="#ffedd5", ec="#c2410c", fs=8)
    _arrow(ax, 0.20, 0.76, 0.20, 0.70)
    _box(ax, 0.06, 0.625, 0.28, 0.075, "Pydantic Schema Valid?\n& Not in 100k LRU Cache?", fc="#fef3c7", ec="#b45309", fs=8)
    _arrow(ax, 0.34, 0.662, 0.38, 0.662, "#b91c1c", "no")
    _box(ax, 0.38, 0.625, 0.105, 0.075, "422 / Dup\nDiscard", fc="#ffe4e6", ec="#b91c1c", fs=7.5)
    _arrow(ax, 0.20, 0.625, 0.20, 0.56, "#15803d", "yes")
    _box(ax, 0.06, 0.485, 0.28, 0.075, "Bounded Queue Full?\n(REJECT policy)", fc="#fef3c7", ec="#b45309", fs=8)
    _arrow(ax, 0.34, 0.522, 0.38, 0.522, "#b91c1c", "yes")
    _box(ax, 0.38, 0.485, 0.105, 0.075, "HTTP 429\nBackpressure", fc="#ffe4e6", ec="#b91c1c", fs=7.5)
    _arrow(ax, 0.20, 0.485, 0.20, 0.415, "#15803d", "no")
    _box(ax, 0.06, 0.34, 0.28, 0.075, "400 ms Mix-Window Shuffle\n(Config D/E) + Recipient Lock", fc="#ede9fe", ec="#6d28d9", fs=8)
    _arrow(ax, 0.20, 0.34, 0.20, 0.275)
    _box(ax, 0.06, 0.20, 0.28, 0.075, "Forward via WebSocket &\nEmit Wiretap (plaintext=null)", fc="#dcfce7", ec="#15803d", fs=8)
    _arrow(ax, 0.20, 0.20, 0.20, 0.13)
    ax.add_patch(patches.Circle((0.20, 0.105), 0.02, fill=False, ec="#1e3a8a", lw=1.6))
    ax.add_patch(patches.Circle((0.20, 0.105), 0.012, fc="#1e3a8a"))

    # Right column: Client Unseal & Ratchet
    ax.add_patch(patches.Circle((0.70, 0.90), 0.015, fc="#1e3a8a"))
    _arrow(ax, 0.70, 0.885, 0.70, 0.835)
    _box(ax, 0.56, 0.76, 0.28, 0.075, "If PQ Sealed: Unseal via\nX25519 + ML-KEM-768 + GCM", fc="#ede9fe", ec="#6d28d9", fs=8)
    _arrow(ax, 0.84, 0.797, 0.88, 0.797, "#b91c1c", "bad tag")
    _box(ax, 0.88, 0.76, 0.105, 0.075, "Tamper\nAlert", fc="#ffe4e6", ec="#b91c1c", fs=7.5)
    _arrow(ax, 0.70, 0.76, 0.70, 0.70)
    _box(ax, 0.56, 0.625, 0.28, 0.075, "is_chaff == true?\n(Decoy Cover Packet)", fc="#fef3c7", ec="#b45309", fs=8)
    _arrow(ax, 0.84, 0.662, 0.88, 0.662, "#64748b", "yes")
    _box(ax, 0.88, 0.625, 0.105, 0.075, "Silent Drop\n(Chaff ↓+1)", fc="#f1f5f9", ec="#475569", fs=7.5)
    _arrow(ax, 0.70, 0.625, 0.70, 0.56, "#15803d", "no")
    _box(ax, 0.56, 0.485, 0.28, 0.075, "(dh_pub, msg_num) in\nseen_messages Replay Guard?", fc="#fef3c7", ec="#b45309", fs=8)
    _arrow(ax, 0.84, 0.522, 0.88, 0.522, "#b91c1c", "yes")
    _box(ax, 0.88, 0.485, 0.105, 0.075, "Block\nReplay", fc="#ffe4e6", ec="#b91c1c", fs=7.5)
    _arrow(ax, 0.70, 0.485, 0.70, 0.415, "#15803d", "no")
    _box(ax, 0.56, 0.34, 0.28, 0.075, "Snapshot Ratchet State ->\nDH/PQ Step + AES-256-GCM AAD", fc="#dbeafe", ec="#1d4ed8", fs=8)
    _arrow(ax, 0.84, 0.377, 0.88, 0.377, "#b91c1c", "InvalidTag")
    _box(ax, 0.88, 0.34, 0.105, 0.075, "Rollback &\nAlert", fc="#ffe4e6", ec="#b91c1c", fs=7.5)
    _arrow(ax, 0.70, 0.34, 0.70, 0.275, "#15803d", "valid")
    _box(ax, 0.56, 0.20, 0.28, 0.075, "Unpad Padmé, Erase Msg Key,\nRecord Seen & Render Plaintext", fc="#dcfce7", ec="#15803d", fs=8)
    _arrow(ax, 0.70, 0.20, 0.70, 0.13)
    ax.add_patch(patches.Circle((0.70, 0.105), 0.02, fill=False, ec="#1e3a8a", lw=1.6))
    ax.add_patch(patches.Circle((0.70, 0.105), 0.012, fc="#1e3a8a"))

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_4_3_activity.png", bbox_inches="tight")
    plt.close(fig)


def draw_dfd():
    fig, ax = plt.subplots(figsize=(10.2, 6.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.965, "Solid arrows: data flow; dashed arrows: exception / dead-letter flow",
            ha="center", fontsize=8.5, style="italic", color="#475569")

    # External entities
    _box(ax, 0.03, 0.54, 0.15, 0.12, "Client A\n(Zero-Trust)", fc="#dcfce7", ec="#15803d", fs=8.3)
    _box(ax, 0.82, 0.54, 0.15, 0.12, "Client B\n(Zero-Trust)", fc="#dbeafe", ec="#1d4ed8", fs=8.3)
    _box(ax, 0.03, 0.12, 0.15, 0.11, "Administrator\n(HMAC Key)", fc="#ffe4e6", ec="#b91c1c", fs=8.3)
    _box(ax, 0.82, 0.12, 0.15, 0.11, "Analyst UI\n(4-View SPA)", fc="#ede9fe", ec="#6d28d9", fs=8.3)

    # Data stores
    _box(ax, 0.22, 0.82, 0.22, 0.08, "D1 SQLite Key Directory\n(Public Bundles Only)", fc="#ffedd5", ec="#c2410c", fs=7.8)
    _box(ax, 0.54, 0.82, 0.24, 0.08, "D2 Bounded Queue + 100k LRU", fc="#ffedd5", ec="#c2410c", fs=7.8)
    _box(ax, 0.54, 0.32, 0.24, 0.08, "D3 Redacted Dead-Letter Q", fc="#f1f5f9", ec="#475569", fs=7.8)
    _box(ax, 0.22, 0.32, 0.22, 0.08, "D4 Eval JSON Artifacts\n(data/eval/*.json)", fc="#fef3c7", ec="#b45309", fs=7.8)

    # Processes
    _oval(ax, 0.33, 0.60, 0.21, 0.14, "P1\nVerify PKI &\nAdmit Envelope", fc="#ffe4e6", ec="#b91c1c", fs=8.2)
    _oval(ax, 0.66, 0.60, 0.21, 0.14, "P2\nMix-Window &\nSealed Routing", fc="#ffe4e6", ec="#b91c1c", fs=8.2)
    _oval(ax, 0.49, 0.17, 0.22, 0.14, "P3\nWiretap, Telemetry\n& Eval Report API", fc="#ffe4e6", ec="#b91c1c", fs=8.2)

    _arrow(ax, 0.18, 0.60, 0.225, 0.60, "#15803d", "sealed / env")
    _arrow(ax, 0.33, 0.67, 0.33, 0.82, "#c2410c")
    _arrow(ax, 0.435, 0.60, 0.555, 0.60, "#475569", "queued")
    _arrow(ax, 0.66, 0.67, 0.66, 0.82, "#c2410c")
    _arrow(ax, 0.765, 0.60, 0.82, 0.60, "#1d4ed8", "opaque WS")
    _arrow(ax, 0.66, 0.53, 0.66, 0.40, "#64748b", "failed", ls="--")
    _arrow(ax, 0.60, 0.54, 0.53, 0.24, "#475569", "wire_event")
    _arrow(ax, 0.33, 0.32, 0.42, 0.22, "#b45309")
    _arrow(ax, 0.18, 0.175, 0.38, 0.175, "#b91c1c", "admin ops")
    _arrow(ax, 0.60, 0.175, 0.82, 0.175, "#6d28d9", "REST + /ws/wiretap")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_4_4_dfd.png", bbox_inches="tight")
    plt.close(fig)


def draw_data_model():
    fig, ax = plt.subplots(figsize=(10.5, 6.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    entities = [
        (0.03, 0.56, 0.29, 0.38, "PreKeyBundle (SQLite)", "#1d4ed8",
         "username : str (PK)\nidentity_sign_pub : b64 (32B)\nidentity_dh_pub : b64 (32B)\nidentity_dh_sig : b64 (64B)\nsigned_prekey_dh_pub : b64\nsigned_prekey_dh_sig : b64\nsigned_prekey_pq_pub : 1184B\nsigned_prekey_pq_sig : b64\nidentity_fingerprint : str"),
        (0.36, 0.56, 0.28, 0.38, "EncryptedEnvelope", "#15803d",
         "id : str (PK)\nsession_id : str\nsender / recipient : str\nenvelope_type : enum\nheader.dh_pub : b64 (32B)\nheader.prev_chain_len : int\nheader.msg_num : int\nhandshake.pq_ciphertext : 1088B\nnonce (12B) · ciphertext (+16B)"),
        (0.68, 0.56, 0.29, 0.38, "SealedEnvelope (PQ)", "#6d28d9",
         "sealed_id : str (PK)\nprotocol : MetaShield-PQ-v1\nsender : None  (NULL)\nrecipient : str\npadding_mode : none|padme|cell\nsealed_ek_pub : b64 (32B)\nsealed_pq_ciphertext : 1088B\nsealed_ciphertext : 4KB cell\n(inner: is_chaff + envelope)"),
        (0.03, 0.08, 0.29, 0.36, "QueuedEnvelopeItem (Mem)", "#c2410c",
         "item_id : str\nrecipient : str (lock key)\nkind : standard | sealed\npayload : dict\nenqueued_at : float\nattempts : int (max 3)\npolicy : REJECT (HTTP 429)\nis_durable : False"),
        (0.36, 0.08, 0.28, 0.36, "DeadLetterItem (Redacted)", "#475569",
         "item_id : str\nrecipient : str\nfailed_at : float\nattempts : int\nfailure_reason : str\ntransient : bool\npayload : dict (scrubbed)\n  api_key/token -> [REDACTED]"),
        (0.68, 0.08, 0.29, 0.36, "WirePacketEvent & Metrics", "#b91c1c",
         "event_id : str\ndirection : str\nevent_type : enum\nplaintext_visible : None\nsender_visible : str | None\nsealed : bool\npayload_bytes : int\npq_ciphertext_bytes : int\nattack_applied : str | None"),
    ]
    for x, y, w, h, title, col, body in entities:
        rect = patches.Rectangle((x, y), w, h, fc="white", ec=col, lw=1.4)
        ax.add_patch(rect)
        hdr = patches.Rectangle((x, y + h - 0.06), w, 0.06, fc=col, ec=col)
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - 0.03, title, ha="center", va="center", fontsize=8.5, fontweight="bold", color="white")
        ax.text(x + 0.012, y + h - 0.08, body, ha="left", va="top", fontsize=7.6, family="monospace", color="#0f172a", linespacing=1.35)

    _arrow(ax, 0.64, 0.75, 0.68, 0.75, "#6d28d9", "wraps")
    _arrow(ax, 0.17, 0.56, 0.17, 0.44, "#c2410c")
    _arrow(ax, 0.32, 0.26, 0.36, 0.26, "#475569", "on fail")
    _arrow(ax, 0.82, 0.56, 0.82, 0.44, "#b91c1c", "emits")

    ax.text(0.5, 0.025, "SQLite persists public pre-keys & offline queue; BoundedRelayQueue and wiretap ring buffer are in-memory (is_durable = False).",
            ha="center", fontsize=8.2, style="italic", color="#475569")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_4_5_data_model.png", bbox_inches="tight")
    plt.close(fig)


def draw_deployment():
    fig, ax = plt.subplots(figsize=(10.2, 5.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    _box(ax, 0.03, 0.30, 0.18, 0.38, "Zero-Trust\nBrowser Client",
         "Private keys in RAM\n@noble/post-quantum\nWebCrypto AES-GCM", fc="#dbeafe", ec="#1d4ed8", fs=8.6)
    _box(ax, 0.29, 0.16, 0.26, 0.66, "", fc="#f0fdf4", ec="#15803d", lw=1.5)
    ax.text(0.42, 0.78, "Frontend Hosting (Vite / Vercel)", ha="center", fontsize=8.8, fontweight="bold", color="#15803d")
    _box(ax, 0.315, 0.52, 0.21, 0.19, "Static React 19 SPA", "4-View Dashboard\nVensa Architectural UI", fc="white", ec="#15803d", fs=8)
    _box(ax, 0.315, 0.23, 0.21, 0.22, "Reverse Proxy Rules", "/api/* -> FastAPI :8010\n/ws/*  -> WSS Relay", fc="white", ec="#15803d", fs=8)

    _box(ax, 0.63, 0.12, 0.34, 0.76, "", fc="#fff8f6", ec="#b91c1c", lw=1.5)
    ax.text(0.80, 0.84, "Backend Relay Service (FastAPI / Uvicorn)", ha="center", fontsize=8.8, fontweight="bold", color="#b91c1c")
    _box(ax, 0.655, 0.62, 0.29, 0.16, "uvicorn app.main:app", "Python 3.14 · Async Lifespan\nCORS + Security Headers", fc="white", ec="#b91c1c", fs=8)
    _box(ax, 0.655, 0.40, 0.29, 0.18, "Runtime Env Controls", "METASHIELD_ADMIN_KEY\nMETASHIELD_ENV=production\nQUEUE_MAX_SIZE=1000", fc="#fef3c7", ec="#b45309", fs=7.8)
    _box(ax, 0.655, 0.17, 0.29, 0.18, "State & Evaluation Store", "SQLite Public Pre-Keys\nIn-Memory Queue + 100k LRU\ndata/eval/*.json Artifacts", fc="#ffedd5", ec="#c2410c", fs=7.8)

    _arrow(ax, 0.21, 0.55, 0.29, 0.55, "#1d4ed8", "HTTPS")
    _arrow(ax, 0.55, 0.46, 0.63, 0.46, "#b91c1c", "REST")
    ax.annotate(
        "", xy=(0.63, 0.72), xytext=(0.21, 0.66),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.35", color="#6d28d9", lw=1.4, ls="--", connectionstyle="arc3,rad=-0.18"),
    )
    ax.text(0.42, 0.90, "WebSocket (WSS: /ws/chat/{user} & /ws/wiretap) — Opaque Ciphertexts Only",
            ha="center", fontsize=8.3, fontweight="bold", color="#6d28d9")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_6_1_deployment.png", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    draw_use_case()
    draw_activity()
    draw_dfd()
    draw_data_model()
    draw_deployment()
    print("Generated 5 additional UML/architecture figures in", FIG_DIR)
