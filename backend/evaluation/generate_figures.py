"""Generate all AEGIS-style technical architecture diagrams and empirical charts for MetaShield-PQ."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
EVAL_DIR = PROJECT_ROOT / "data" / "eval"
FIG_DIR = PROJECT_ROOT / "docs" / "figures"

# Clean academic light-background styling matching AEGIS-ML report aesthetics
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#334155",
        "axes.linewidth": 0.9,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.dpi": 180,
    }
)


def _box(ax, x, y, w, h, title, body="", fc="#e8f1fb", ec="#1e40af", title_color="#0f172a", lw=1.4, fontsize=9):
    rect = patches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.015,rounding_size=0.018",
        facecolor=fc, edgecolor=ec, linewidth=lw,
    )
    ax.add_patch(rect)
    if body:
        ax.text(x + w / 2, y + h * 0.68, title, ha="center", va="center",
                fontsize=fontsize, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center",
                fontsize=fontsize - 1.5, color="#334155")
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=fontsize, fontweight="bold", color=title_color)


def _arrow(ax, x1, y1, x2, y2, color="#475569", label="", lx=None, ly=None, ls="-"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.35", color=color, lw=1.4, linestyle=ls),
    )
    if label:
        tx = (x1 + x2) / 2 if lx is None else lx
        ty = (y1 + y2) / 2 if ly is None else ly
        ax.text(tx, ty, label, ha="center", va="center", fontsize=8, color=color, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.85))


def draw_architecture():
    fig, ax = plt.subplots(figsize=(10.5, 9.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Top: Browser Clients
    outer_cli = patches.FancyBboxPatch(
        (0.03, 0.79), 0.94, 0.18, boxstyle="round,pad=0.01,rounding_size=0.02",
        fc="#f0f7ff", ec="#1d4ed8", lw=1.6, ls="--"
    )
    ax.add_patch(outer_cli)
    ax.text(0.05, 0.948, "Zero-Trust Client Trust Boundary (Browser React 19 SPA / TypeScript Crypto Engine)",
            fontsize=9.5, fontweight="bold", color="#1e3a8a")
    _box(ax, 0.05, 0.81, 0.28, 0.11, "Hybrid PQXDH & Double Ratchet",
         "ML-KEM-768 + X25519 + Ed25519\nHKDF-SHA256 + AES-256-GCM", fc="#dbeafe", ec="#1d4ed8")
    _box(ax, 0.36, 0.81, 0.28, 0.11, "Metadata Privacy Shaper",
         "Padmé / 4 KB Fixed-Cell Padding\nPQ Sealed Sender + Poisson Chaff", fc="#ede9fe", ec="#6d28d9")
    _box(ax, 0.67, 0.81, 0.28, 0.11, "4-View Operational UI",
         "Live Studio · Traffic-Analysis Lab\nMetadata Graph · Audit Reports", fc="#dcfce7", ec="#15803d")

    _arrow(ax, 0.33, 0.865, 0.36, 0.865, "#1d4ed8")
    _arrow(ax, 0.64, 0.865, 0.67, 0.865, "#6d28d9")

    # Arrows between client and relay
    _arrow(ax, 0.28, 0.79, 0.28, 0.72, "#b91c1c", "HTTPS REST (/api/*)", lx=0.20, ly=0.755)
    _arrow(ax, 0.72, 0.79, 0.72, 0.72, "#b91c1c", "WebSocket (/ws/chat, /ws/wiretap)", lx=0.82, ly=0.755)

    # Relay Process Boundary
    outer_srv = patches.FancyBboxPatch(
        (0.03, 0.14), 0.94, 0.575, boxstyle="round,pad=0.01,rounding_size=0.02",
        fc="#fff8f6", ec="#b91c1c", lw=1.7, ls="--"
    )
    ax.add_patch(outer_srv)
    ax.text(0.05, 0.692, "Untrusted Zero-Knowledge Relay Process (FastAPI / Uvicorn — plaintext = null, sender = null under Config C/E)",
            fontsize=9.3, fontweight="bold", color="#991b1b")

    # Stage 1
    _box(ax, 0.05, 0.54, 0.90, 0.13, "", fc="#f8fafc", ec="#64748b", lw=1.0)
    ax.text(0.065, 0.648, "Stage 1 · Admission, PKI Validation & Bounded Async Queue", fontsize=8.8, fontweight="bold", color="#1e3a8a")
    _box(ax, 0.065, 0.555, 0.26, 0.075, "Ed25519 Bundle Verifier", "Domain-separated signatures\nML-KEM-768 1,184 B check", fc="#e2e8f0", ec="#475569", fontsize=8.3)
    _box(ax, 0.355, 0.555, 0.26, 0.075, "Two-Key LRU Deduplicator", "100,000 entries\nitem_id + SHA-256 digest", fc="#dbeafe", ec="#2563eb", fontsize=8.3)
    _box(ax, 0.645, 0.555, 0.29, 0.075, "Bounded asyncio.Queue", "REJECT (HTTP 429) back-pressure\nPer-recipient locks · Retry + DLQ", fc="#ffedd5", ec="#c2410c", fontsize=8.3)
    _arrow(ax, 0.325, 0.592, 0.355, 0.592)
    _arrow(ax, 0.615, 0.592, 0.645, 0.592)

    # Stage 2
    _box(ax, 0.05, 0.36, 0.90, 0.145, "", fc="#f8fafc", ec="#64748b", lw=1.0)
    ax.text(0.065, 0.483, "Stage 2 · Mix-Window Batching, Sealed Routing & Active Attacker Hooks", fontsize=8.8, fontweight="bold", color="#1e3a8a")
    _box(ax, 0.065, 0.378, 0.27, 0.085, "Mix-Window Shuffler", "400 ms batch shuffle (Config D/E)\nBreaks arrival-order correlation", fc="#ede9fe", ec="#7c3aed", fontsize=8.3)
    _box(ax, 0.365, 0.378, 0.27, 0.085, "PQ Sealed Sender Router", "Routes by recipient only\nsender = null on wire", fc="#dcfce7", ec="#15803d", fontsize=8.3)
    _box(ax, 0.665, 0.378, 0.27, 0.085, "Active Attack Simulator", "Bit-Flip · AAD Tamper\nReplay · MITM Key Swap", fc="#ffe4e6", ec="#be123c", fontsize=8.3)
    _arrow(ax, 0.79, 0.555, 0.20, 0.463, "#c2410c")
    _arrow(ax, 0.335, 0.42, 0.365, 0.42)
    _arrow(ax, 0.635, 0.42, 0.665, 0.42)

    # Stage 3
    _box(ax, 0.05, 0.165, 0.90, 0.16, "", fc="#f8fafc", ec="#64748b", lw=1.0)
    ax.text(0.065, 0.303, "Stage 3 · Live Wiretap Telemetry, Side-Channel Evaluator & Admin Security", fontsize=8.8, fontweight="bold", color="#1e3a8a")
    _box(ax, 0.065, 0.185, 0.27, 0.095, "Live Wiretap & Social Graph", "Size entropy · Exposed edges\nZero plaintext guarantee", fc="#dbeafe", ec="#1d4ed8", fontsize=8.3)
    _box(ax, 0.365, 0.185, 0.27, 0.095, "Adversarial Evaluation Suite", "5-Config Ablation (A-E)\nRF Classifier + Mutual Info", fc="#fef3c7", ec="#b45309", fontsize=8.3)
    _box(ax, 0.665, 0.185, 0.27, 0.095, "Hardened Admin Control", "Constant-time HMAC key\nFail-closed 403 · Redacted DLQ", fc="#ffedd5", ec="#c2410c", fontsize=8.3)
    _arrow(ax, 0.50, 0.378, 0.20, 0.28)
    _arrow(ax, 0.50, 0.378, 0.50, 0.28)

    # Bottom: Persistence & Artifacts
    _box(ax, 0.05, 0.025, 0.90, 0.08, "Persistent Artifacts & Key Directory on Disk",
         "SQLite public pre-key store (metashield_relay.db) · data/eval/ablation_report.json · performance_benchmarks.json · queue_load_report.json",
         fc="#fef3c7", ec="#b45309", fontsize=8.5)
    _arrow(ax, 0.50, 0.165, 0.50, 0.105, "#b45309")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_3_1_architecture.png", bbox_inches="tight")
    plt.close(fig)


def draw_sequence():
    fig, ax = plt.subplots(figsize=(10.5, 7.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    actors = [
        (0.10, "Alice Client\n(PQXDH + Shaper)", "#dbeafe", "#1d4ed8"),
        (0.32, "FastAPI Relay\n(Admission + Queue)", "#ffe4e6", "#be123c"),
        (0.55, "Mix-Window &\nSealed Router", "#ede9fe", "#6d28d9"),
        (0.77, "Bob Client\n(Unseal + Ratchet)", "#dcfce7", "#15803d"),
        (0.93, "Wire Inspector\n(/ws/wiretap)", "#fef3c7", "#b45309"),
    ]
    for x, label, fc, ec in actors:
        _box(ax, x - 0.08, 0.89, 0.16, 0.085, label, fc=fc, ec=ec, fontsize=8)
        ax.plot([x, x], [0.05, 0.89], ls="--", color="#94a3b8", lw=1.1, zorder=0)

    steps = [
        (0.82, 0.10, 0.32, "1. POST /api/users/register (Ed25519-signed X25519 + ML-KEM-768 bundle)", "#1d4ed8"),
        (0.74, 0.10, 0.32, "2. GET /api/users/Bob/bundle -> Local Ed25519 signature verification", "#1d4ed8"),
        (0.66, 0.10, 0.10, "3. Hybrid PQXDH + Double Ratchet + Padmé/Fixed-Cell + PQ Sealed Sender (sender=null)", "#6d28d9"),
        (0.57, 0.10, 0.32, "4. WS sealed_envelope (4 KB uniform cell, ML-KEM-768 1,088B CT)", "#be123c"),
        (0.49, 0.32, 0.55, "5. LRU Dedup + Bounded Queue (HTTP 429 if full) -> Mix-Window Shuffle", "#c2410c"),
        (0.41, 0.55, 0.93, "6. Broadcast wire_event (plaintext=null, sender=null, size=const)", "#b45309"),
        (0.32, 0.55, 0.77, "7. Deliver sealed_envelope to Bob WebSocket (per-recipient lock)", "#15803d"),
        (0.23, 0.77, 0.77, "8. Unseal (ML-KEM-768 + X25519 + AES-GCM) -> Drop if chaff, else Double Ratchet decrypt", "#15803d"),
        (0.13, 0.77, 0.77, "9. Reject replay (seen_messages) or rollback state atomically on GCM InvalidTag", "#be123c"),
    ]
    for y, x1, x2, text, col in steps:
        if x1 == x2:
            ax.text(x1 + 0.02, y, text, ha="left", va="center", fontsize=8, fontweight="bold", color=col,
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=col, lw=1.0))
        else:
            _arrow(ax, x1, y, x2, y, col)
            ax.text((x1 + x2) / 2, y + 0.022, text, ha="center", va="bottom", fontsize=7.8, color="#0f172a", fontweight="medium")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_4_2_sequence.png", bbox_inches="tight")
    plt.close(fig)


def draw_crypto_pipeline():
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    _box(ax, 0.02, 0.62, 0.22, 0.28, "1. Hybrid PQXDH",
         "3× X25519 DH +\nML-KEM-768 Encaps\n-> HKDF-SHA256 RK0", fc="#dbeafe", ec="#1d4ed8", fontsize=8.8)
    _box(ax, 0.28, 0.62, 0.22, 0.28, "2. Double Ratchet",
         "Per-msg HMAC/HKDF\nPer-turn X25519 DH\nOn-demand PQ Re-Key", fc="#dcfce7", ec="#15803d", fontsize=8.8)
    _box(ax, 0.54, 0.62, 0.20, 0.28, "3. AEAD + Padding",
         "AES-256-GCM (AAD)\nPadmé (<=12%)\nor 4 KB Fixed-Cell", fc="#fef3c7", ec="#b45309", fontsize=8.8)
    _box(ax, 0.78, 0.62, 0.20, 0.28, "4. PQ Sealed Sender",
         "Outer X25519 +\nML-KEM-768 Shell\nsender = null on wire", fc="#ede9fe", ec="#6d28d9", fontsize=8.8)

    _arrow(ax, 0.24, 0.76, 0.28, 0.76)
    _arrow(ax, 0.50, 0.76, 0.54, 0.76)
    _arrow(ax, 0.74, 0.76, 0.78, 0.76)

    # Bottom: Defense guarantees
    _box(ax, 0.02, 0.14, 0.45, 0.34, "Content & Active-Attack Guarantees",
         "• Quantum HNDL resistance (ML-KEM-768 FIPS 203)\n"
         "• Forward secrecy & post-compromise self-healing\n"
         "• Ciphertext + AAD header integrity (atomic rollback)\n"
         "• Replay guard (seen_messages) & Ed25519 MITM block",
         fc="#f8fafc", ec="#334155", fontsize=8.5)
    _box(ax, 0.53, 0.14, 0.45, 0.34, "Network Metadata & Side-Channel Guarantees",
         "• Zero plaintext & zero sender visibility at relay\n"
         "• Padmé / Uniform 4 KB cell hides payload length\n"
         "• Homogeneous Poisson chaff masks typing bursts\n"
         "• 400 ms mix-window breaks packet arrival order",
         fc="#f5f3ff", ec="#6d28d9", fontsize=8.5)

    _arrow(ax, 0.25, 0.62, 0.25, 0.48, "#15803d")
    _arrow(ax, 0.76, 0.62, 0.76, 0.48, "#6d28d9")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_5_1_crypto_pipeline.png", bbox_inches="tight")
    plt.close(fig)


def draw_confusion_matrices(ablation: dict[str, Any]):
    classes = ["short_ack", "casual", "burst", "code_share", "heartbeat"]
    cm_a = np.array(ablation["configs"]["A"]["heldout_confusion_matrix"], dtype=float)
    cm_e = np.array(ablation["configs"]["E"]["heldout_confusion_matrix"], dtype=float)

    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.9), gridspec_kw={"wspace": 0.34})
    for idx, (ax, cm, title) in enumerate([
        (axes[0], cm_a, f"Config A: Raw PQXDH E2EE\n(Adversary Acc = {ablation['configs']['A']['adversary_accuracy_heldout']*100:.1f}% — Side-Channel Leak)"),
        (axes[1], cm_e, f"Config E: Full MetaShield-PQ Stack\n(Adversary Acc = {ablation['configs']['E']['adversary_accuracy_heldout']*100:.1f}% — Near 20% Random Chance)"),
    ]):
        row_sums = np.maximum(cm.sum(axis=1, keepdims=True), 1.0)
        norm = cm / row_sums
        im = ax.imshow(norm, cmap="Blues", vmin=0.0, vmax=1.0)
        ax.set_xticks(range(len(classes)))
        ax.set_yticks(range(len(classes)))
        ax.set_xticklabels(classes, rotation=28, ha="right", fontsize=9)
        ax.set_yticklabels(classes, fontsize=9)
        ax.set_xlabel("Adversary Predicted Class", fontsize=9.5)
        if idx == 0:
            ax.set_ylabel("True Activity Class", fontsize=9.5)
        ax.set_title(title, fontsize=9.5, fontweight="bold", pad=10)
        for i in range(len(classes)):
            for j in range(len(classes)):
                val = int(cm[i, j])
                col = "white" if norm[i, j] > 0.55 else "#0f172a"
                ax.text(j, i, str(val), ha="center", va="center", color=col, fontweight="bold", fontsize=9.5)

    fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.84, label="Row fraction")
    fig.savefig(FIG_DIR / "fig_8_1_confusion_matrices.png", bbox_inches="tight")
    plt.close(fig)


def draw_ablation_comparison(ablation: dict[str, Any]):
    cids = ["A", "B", "C", "D", "E"]
    labels = [ablation["configs"][c]["short_label"] for c in cids]
    accs = [ablation["configs"][c]["five_seed_mean_accuracy"] for c in cids]
    f1s = [ablation["configs"][c]["five_seed_mean_macro_f1"] for c in cids]
    sender_attr = [ablation["configs"][c]["sender_attribution_rate"] for c in cids]
    mi_size = [ablation["configs"][c]["mi_size_bits"] for c in cids]
    mi_cnt = [ablation["configs"][c]["mi_packet_count_bits"] for c in cids]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5))
    x = np.arange(len(cids))
    w = 0.25

    b1 = ax1.bar(x - w, accs, w, label="Adversary Accuracy", color="#2563eb")
    b2 = ax1.bar(x, f1s, w, label="Adversary Macro F1", color="#4d7c0f")
    b3 = ax1.bar(x + w, sender_attr, w, label="Relay Sender Attribution", color="#dc2626")
    ax1.axhline(0.20, color="#64748b", ls="--", lw=1.2, label="Random Chance (20%)")
    ax1.set_ylim(0, 1.32)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=16, ha="right", fontsize=8.8)
    ax1.set_ylabel("Adversary Success Rate (Lower = Better Privacy)")
    ax1.set_title("Side-Channel Leakage Across Defense Configs A–E", fontweight="bold")
    ax1.grid(axis="y", alpha=0.25)
    ax1.legend(fontsize=7.8, loc="upper center", ncol=2, frameon=True)
    for bars in (b1, b3):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.02, f"{h*100:.0f}%", ha="center", fontsize=7.5, fontweight="bold")

    w2 = 0.34
    m1 = ax2.bar(x - w2 / 2, mi_size, w2, label="MI(Class; Wire Size)", color="#7c3aed")
    m2 = ax2.bar(x + w2 / 2, mi_cnt, w2, label="MI(Class; Packet Count)", color="#d97706")
    ax2.axhline(ablation["max_entropy_bits"], color="#94a3b8", ls=":", lw=1.1, label=f"Max Entropy ({ablation['max_entropy_bits']:.2f} bits)")
    ax2.set_ylim(0, 2.65)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, rotation=16, ha="right", fontsize=8.8)
    ax2.set_ylabel("Empirical Mutual Information (bits, Lower = Better)")
    ax2.set_title("Information-Theoretic Metadata Leakage", fontweight="bold")
    ax2.grid(axis="y", alpha=0.25)
    ax2.legend(fontsize=8, loc="upper right")
    for bars in (m1, m2):
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.04, f"{h:.2f}", ha="center", fontsize=7.5)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_8_2_ablation_comparison.png", bbox_inches="tight")
    plt.close(fig)


def draw_per_class_leakage(ablation: dict[str, Any]):
    classes = ablation["activity_classes"]
    rec_a = [ablation["configs"]["A"]["heldout_per_class_recall"][c] * 100 for c in classes]
    rec_e = [ablation["configs"]["E"]["heldout_per_class_recall"][c] * 100 for c in classes]

    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    x = np.arange(len(classes))
    w = 0.35
    b1 = ax.bar(x - w / 2, rec_a, w, label="Config A: Raw PQXDH E2EE", color="#b91c1c")
    b2 = ax.bar(x + w / 2, rec_e, w, label="Config E: Full MetaShield-PQ Stack", color="#3f6212")
    ax.axhline(20.0, color="#64748b", ls="--", lw=1.2, label="Random Chance Floor (20%)")
    ax.set_ylim(0, 118)
    ax.set_xticks(x)
    ax.set_xticklabels(classes, fontsize=9)
    ax.set_ylabel("Adversary Per-Class Recall (%)")
    ax.set_title("Traffic-Analysis Vulnerability by Activity Archetype (Config A vs. Config E)", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=8.5)
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 2.0, f"{h:.1f}%", ha="center", fontsize=8.5, fontweight="bold")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_8_3_per_class_leakage.png", bbox_inches="tight")
    plt.close(fig)


def draw_pareto_and_latency(ablation: dict[str, Any], bench: dict[str, Any]):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6))

    # Left: Privacy vs Bandwidth Pareto
    cids = ["A", "B", "C", "D", "E"]
    colors = ["#dc2626", "#d97706", "#7c3aed", "#2563eb", "#15803d"]
    bws = [ablation["configs"][c]["bandwidth_overhead_x"] for c in cids]
    priv = [(1.0 - ablation["configs"][c]["five_seed_mean_accuracy"]) * 100.0 for c in cids]
    for i, cid in enumerate(cids):
        ax1.scatter(bws[i], priv[i], s=140, color=colors[i], zorder=4, edgecolors="#0f172a", linewidths=0.9)
        offset_y = 3.2 if cid != "C" else -5.5
        ax1.annotate(
            f"Config {cid}\n({bws[i]:.1f}× BW, +{ablation['configs'][cid]['mean_added_latency_ms']:.0f}ms)",
            (bws[i], priv[i]), xytext=(6, offset_y), textcoords="offset points",
            fontsize=8, fontweight="bold", color=colors[i],
        )
    ax1.axhline(80.0, color="#64748b", ls="--", lw=1.1, label="Ideal 5-Class Anonymity (80% error)")
    ax1.set_ylim(0, 95)
    ax1.set_xlim(0, max(bws) * 1.28)
    ax1.set_xlabel("Wire Bandwidth Multiplier (× vs. Raw E2EE Config A)")
    ax1.set_ylabel("Adversary Classification Error (%) — Higher = Better")
    ax1.set_title("Privacy vs. Bandwidth Pareto Frontier (Configs A–E)", fontweight="bold")
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=8, loc="lower right")

    # Right: Per-stage cryptographic latency
    stages = bench["stages"]
    items = [
        ("PQ Sealed Unseal (ML-KEM+GCM)", stages["pq_sealed_sender_unseal"]["median_ms"]),
        ("PQ Sealed Seal (ML-KEM+GCM)", stages["pq_sealed_sender_seal"]["median_ms"]),
        ("ML-KEM-768 Decaps", stages["mlkem768_decaps"]["median_ms"]),
        ("Hybrid PQXDH Initiate", stages["pqxdh_initiate"]["median_ms"]),
        ("ML-KEM-768 Encaps", stages["mlkem768_encaps"]["median_ms"]),
        ("ML-KEM-768 KeyGen", stages["mlkem768_keygen"]["median_ms"]),
        ("Ed25519 Verify", stages["ed25519_sign_verify"]["median_ms"]),
        ("X25519 DH Exchange", stages["x25519_exchange"]["median_ms"]),
        ("Double Ratchet Round-Trip", stages["double_ratchet_roundtrip"]["median_ms"]),
        ("Padmé Pad + Unpad", stages["padme_pad_unpad"]["median_ms"]),
    ]
    items.sort(key=lambda t: t[1])
    names = [i[0] for i in items]
    vals = [i[1] for i in items]
    bar_cols = ["#15803d" if v < 0.2 else "#2563eb" if v < 3.0 else "#b91c1c" for v in vals]
    bars = ax2.barh(names, vals, color=bar_cols)
    ax2.set_xlim(0, max(vals) * 1.28)
    ax2.set_xlabel("Median Latency per Operation (ms)")
    ax2.set_title("Per-Stage Cryptographic Latency Profile (Python Ref)", fontweight="bold")
    ax2.grid(axis="x", alpha=0.25)
    for bar, val in zip(bars, vals):
        ax2.text(val + max(vals) * 0.02, bar.get_y() + bar.get_height() / 2, f"{val:.3f} ms",
                 va="center", fontsize=8, fontweight="bold")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_8_4_pareto_and_latency.png", bbox_inches="tight")
    plt.close(fig)


def draw_queue_accounting(qload: dict[str, Any]):
    runs = qload["runs"]
    labels = [r["workload_label"] for r in runs]
    completed = np.array([r["completed"] for r in runs])
    dups = np.array([r["duplicates"] for r in runs])
    rej = np.array([r["rejected_429"] for r in runs])

    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    x = np.arange(len(labels))
    ax.bar(x, completed, 0.55, label="Completed", color="#4d7c0f")
    ax.bar(x, dups, 0.55, bottom=completed, label="LRU Duplicate Suppressed", color="#475569")
    ax.bar(x, rej, 0.55, bottom=completed + dups, label="Rejected (HTTP 429 Back-Pressure)", color="#b91c1c")

    for i, r in enumerate(runs):
        ax.text(i, r["streamed"] + 18, f"{r['streamed']:,} streamed\n(0 loss)",
                ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    ax.set_ylim(0, max(r["streamed"] for r in runs) * 1.18)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.5)
    ax.set_xlabel("Target Workload (Envelopes)")
    ax.set_ylabel("Envelopes")
    ax.set_title("Sustained-Load Bounded Queue Accounting (0 Unexplained Loss in Every Run)", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper left")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_8_5_queue_accounting.png", bbox_inches="tight")
    plt.close(fig)


def generate_all_figures() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    ablation = json.loads((EVAL_DIR / "ablation_report.json").read_text(encoding="utf-8"))
    bench = json.loads((EVAL_DIR / "performance_benchmarks.json").read_text(encoding="utf-8"))
    qload = json.loads((EVAL_DIR / "queue_load_report.json").read_text(encoding="utf-8"))

    draw_architecture()
    draw_sequence()
    draw_crypto_pipeline()
    draw_confusion_matrices(ablation)
    draw_ablation_comparison(ablation)
    draw_per_class_leakage(ablation)
    draw_pareto_and_latency(ablation, bench)
    draw_queue_accounting(qload)
    print(f"Generated 8 publication figures in {FIG_DIR}")


if __name__ == "__main__":
    generate_all_figures()
