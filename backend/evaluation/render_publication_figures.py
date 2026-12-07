"""MetaShield-PQ v2.0 Architectural HUD Diagram & Empirical Chart Renderer.

Unified dark-obsidian visual language matching the live MetaShield-PQ v2.0 UI:
- Canvas: Deep Obsidian (#07080B) with etched orthogonal + 45 deg isometric drafting grid
- Geometry: Strictly sharp 0px architectural HUD panels, hairline dividers, corner L-brackets,
  concentric hexagonal / chamfered motifs echoing Traffic-Analysis Lab & Metadata Graph views
- Palette: Electric Lime (#C8F200), Periwinkle Indigo (#8B7CFF), Emerald (#22C55E),
  Crimson Rose (#EF4444), Amber (#F59E0B), Chalk White (#F4F5F7), Muted Steel (#9AA1B0)
- Every figure accurately reflects the implemented codebase and verified data/eval/*.json artifacts.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
EVAL_DIR = PROJECT_ROOT / "data" / "eval"
FIG_DIR = PROJECT_ROOT / "docs" / "figures"

# Exact CSS custom properties from frontend/src/index.css
BG_ROOT = "#07080B"
BG_CANVAS = "#0A0C10"
BG_SURF = "#0F1117"
BG_ELEV = "#151923"
GRID_ORTHO = "#131720"
GRID_ISO = "#151528"
BDR_SUB = "#232836"
BDR_STRONG = "#384152"

TXT_PRI = "#F4F5F7"
TXT_SEC = "#9AA1B0"
TXT_MUT = "#676E7D"

LIME = "#C8F200"
LIME_BG = "#141A0B"
INDIGO = "#8B7CFF"
INDIGO_BG = "#141226"
EMERALD = "#22C55E"
EMERALD_BG = "#0B1B13"
ROSE = "#EF4444"
ROSE_BG = "#211014"
AMBER = "#F59E0B"
AMBER_BG = "#1E160B"
CYAN = "#38BDF8"
CYAN_BG = "#0D1A24"
SLATE = "#64748B"
SLATE_BG = "#12151E"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "text.color": TXT_PRI,
        "axes.labelcolor": TXT_SEC,
        "xtick.color": TXT_SEC,
        "ytick.color": TXT_SEC,
        "axes.edgecolor": BDR_SUB,
        "axes.linewidth": 0.9,
        "figure.facecolor": BG_ROOT,
        "axes.facecolor": BG_SURF,
        "savefig.facecolor": BG_ROOT,
        "savefig.dpi": 240,
    }
)


def _draw_logo_mark(ax, cx: float, cy: float, r: float, color: str = LIME) -> None:
    """Mini 3-axis isometric cube mark mirroring the website top-left brand box."""
    ang = np.deg2rad([90, 150, 210, 270, 330, 30])
    pts = [(cx + r * np.cos(a), cy + r * np.sin(a)) for a in ang]
    ax.add_patch(patches.Polygon(pts, closed=True, fill=False, ec=color, lw=1.0, zorder=10))
    for k in (0, 2, 4):
        ax.plot([cx, pts[k][0]], [cy, pts[k][1]], color=color, lw=0.85, zorder=10)


def _hud_canvas(
    fig,
    ax,
    chapter: str,
    title: str,
    *,
    grid_step_x: float = 0.08,
    grid_step_y: float = 0.08,
    header_y: float = 0.955,
) -> None:
    """Apply etched isometric drafting grid, sharp outer frame, corner ticks, and HUD header bar."""
    fig.patch.set_facecolor(BG_ROOT)
    ax.set_facecolor(BG_ROOT)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Subtle etched orthogonal grid + 45 deg periwinkle isometric diagonals
    for gx in np.arange(grid_step_x, 1.0, grid_step_x):
        ax.plot([gx, gx], [0.006, 0.994], color=GRID_ORTHO, lw=0.55, zorder=0)
    for gy in np.arange(grid_step_y, 1.0, grid_step_y):
        ax.plot([0.006, 0.994], [gy, gy], color=GRID_ORTHO, lw=0.55, zorder=0)
    for offset in np.arange(-1.0, 2.0, grid_step_x * 2.0):
        ax.plot([0.006, 0.994], [offset, offset + 0.988], color=GRID_ISO, lw=0.45, alpha=0.75, zorder=0)

    # Outer architectural frame + electric-lime corner L-brackets
    ax.add_patch(patches.Rectangle((0.006, 0.006), 0.988, 0.988, fill=False, ec=BDR_SUB, lw=1.0, zorder=1))
    tk = 0.018
    for (cx, cy, dx, dy) in [
        (0.006, 0.006, tk, tk),
        (0.994, 0.006, -tk, tk),
        (0.006, 0.994, tk, -tk),
        (0.994, 0.994, -tk, -tk),
    ]:
        ax.plot([cx, cx + dx], [cy, cy], color=LIME, lw=1.6, zorder=10)
        ax.plot([cx, cx], [cy, cy + dy], color=LIME, lw=1.6, zorder=10)

    # Top Architectural Header Strip
    strip_h = 0.994 - header_y
    ax.add_patch(patches.Rectangle((0.006, header_y), 0.988, strip_h, fc="#0B0D13", ec=BDR_SUB, lw=0.85, zorder=2))
    # Brand square box
    box_w = strip_h * 0.92
    ax.add_patch(patches.Rectangle((0.006, header_y), box_w, strip_h, fc=LIME_BG, ec=LIME, lw=0.8, zorder=3))
    _draw_logo_mark(ax, 0.006 + box_w / 2, header_y + strip_h / 2, strip_h * 0.28, LIME)

    mid_y = header_y + strip_h / 2
    ax.text(
        0.012 + box_w + 0.008,
        mid_y,
        f"{chapter}  //  {title}",
        ha="left",
        va="center",
        fontsize=8.2,
        fontweight="bold",
        family="monospace",
        color=TXT_PRI,
        zorder=4,
    )
    ax.text(
        0.982,
        mid_y,
        "METASHIELD-PQ v2.0  ·  ZERO-TRUST HUD",
        ha="right",
        va="center",
        fontsize=6.9,
        family="monospace",
        color=LIME,
        zorder=4,
    )


def _hud_box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str = "",
    *,
    fc: str = BG_SURF,
    ec: str = BDR_STRONG,
    lw: float = 1.25,
    fs: float = 8.0,
    bold: bool = False,
    ls: str = "-",
    top_bar: str | None = None,
    left_bar: str | None = None,
    corners: bool = False,
    text_color: str = TXT_PRI,
    mono: bool = False,
    zorder: int = 3,
):
    """Strictly 0px sharp architectural HUD panel with optional accent bar & corner ticks."""
    rect = patches.Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=zorder)
    ax.add_patch(rect)
    if top_bar:
        ax.plot([x, x + w], [y + h, y + h], color=top_bar, lw=2.3, solid_capstyle="butt", zorder=zorder + 1)
    if left_bar:
        ax.plot([x, x], [y, y + h], color=left_bar, lw=2.6, solid_capstyle="butt", zorder=zorder + 1)
    if corners:
        t = min(w, h) * 0.14
        t = max(0.007, min(t, 0.015))
        for cx, cy, dx, dy in [
            (x, y, t, t),
            (x + w, y, -t, t),
            (x, y + h, t, -t),
            (x + w, y + h, -t, -t),
        ]:
            ax.plot([cx, cx + dx], [cy, cy], color=ec, lw=1.6, zorder=zorder + 2)
            ax.plot([cx, cx], [cy, cy + dy], color=ec, lw=1.6, zorder=zorder + 2)
    if text:
        ax.text(
            x + w / 2,
            y + h / 2,
            text,
            ha="center",
            va="center",
            fontsize=fs,
            fontweight="bold" if bold else "normal",
            family="monospace" if mono else "DejaVu Sans",
            color=text_color,
            linespacing=1.32,
            zorder=zorder + 2,
        )


def _hud_chamfer(
    ax,
    cx: float,
    cy: float,
    w: float,
    h: float,
    text: str,
    *,
    fc: str = BG_SURF,
    ec: str = LIME,
    fs: float = 7.9,
    bold: bool = False,
    chamfer: float = 0.018,
    zorder: int = 3,
):
    """Architectural chamfered/octagonal capsule echoing MetaShield-PQ geometric cutouts."""
    hw, hh = w / 2, h / 2
    c = min(chamfer, hw * 0.35, hh * 0.48)
    pts = [
        (cx - hw + c, cy + hh),
        (cx + hw - c, cy + hh),
        (cx + hw, cy + hh - c),
        (cx + hw, cy - hh + c),
        (cx + hw - c, cy - hh),
        (cx - hw + c, cy - hh),
        (cx - hw, cy - hh + c),
        (cx - hw, cy + hh - c),
    ]
    ax.add_patch(patches.Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, linewidth=1.35, zorder=zorder))
    # Subtle inner top highlight line
    ax.plot([cx - hw + c + 0.004, cx + hw - c - 0.004], [cy + hh - 0.003, cy + hh - 0.003],
            color=ec, lw=0.7, alpha=0.55, zorder=zorder + 1)
    ax.text(
        cx,
        cy,
        text,
        ha="center",
        va="center",
        fontsize=fs,
        fontweight="bold" if bold else "normal",
        color=TXT_PRI,
        linespacing=1.24,
        zorder=zorder + 2,
    )


def _hud_hex(ax, cx: float, cy: float, rx: float, ry: float, text: str, *, fc=LIME_BG, ec=LIME, fs=8.0, bold=True):
    """Concentric architectural hexagon echoing the Config E Privacy Gauge cutout."""
    ang = np.deg2rad([30, 90, 150, 210, 270, 330])
    outer = [(cx + rx * np.cos(a), cy + ry * np.sin(a)) for a in ang]
    inner = [(cx + rx * 0.91 * np.cos(a), cy + ry * 0.91 * np.sin(a)) for a in ang]
    ax.add_patch(patches.Polygon(outer, closed=True, facecolor=fc, edgecolor=ec, linewidth=1.6, zorder=4))
    ax.add_patch(patches.Polygon(inner, closed=True, fill=False, edgecolor=ec, linewidth=0.65, linestyle="--", alpha=0.55, zorder=5))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal",
            color=TXT_PRI, linespacing=1.30, zorder=6)


def _hud_diamond(ax, cx: float, cy: float, hw: float, hh: float, text: str, fc=AMBER_BG, ec=AMBER, fs=7.8):
    outer = [(cx, cy + hh), (cx + hw, cy), (cx, cy - hh), (cx - hw, cy)]
    inner = [(cx, cy + hh * 0.86), (cx + hw * 0.86, cy), (cx, cy - hh * 0.86), (cx - hw * 0.86, cy)]
    ax.add_patch(patches.Polygon(outer, closed=True, facecolor=fc, edgecolor=ec, linewidth=1.35, zorder=4))
    ax.add_patch(patches.Polygon(inner, closed=True, fill=False, edgecolor=ec, linewidth=0.55, alpha=0.40, zorder=5))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color=TXT_PRI, linespacing=1.26, zorder=6)


def _arrow(ax, x1: float, y1: float, x2: float, y2: float, color=TXT_SEC, lw=1.35, ls="-", zorder=6):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.48,head_width=0.28",
            color=color,
            lw=lw,
            linestyle=ls,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=zorder,
    )


def _biarrow(ax, x1: float, y1: float, x2: float, y2: float, color=LIME, lw=1.45, zorder=6):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="<|-|>,head_length=0.44,head_width=0.26",
            color=color,
            lw=lw,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=zorder,
    )


# =============================================================================
# FIGURE 3.1: SYSTEM ARCHITECTURE (Dark Obsidian Architectural HUD)
# =============================================================================
def draw_architecture():
    fig, ax = plt.subplots(figsize=(9.4, 11.0))
    _hud_canvas(fig, ax, "FIG 3.1", "SYSTEM ARCHITECTURE & ZERO-TRUST BOUNDARY", header_y=0.958)

    # Top Client Trust Boundary
    _hud_box(ax, 0.03, 0.835, 0.94, 0.108, fc="#0B1018", ec=CYAN, lw=1.35, ls="--", corners=True, zorder=2)
    ax.text(0.048, 0.927, "CLIENT TRUST BOUNDARY  //  ZERO-TRUST BROWSER SPA (REACT 19 + TYPESCRIPT · PRIVATE KEYS LOCAL)",
            fontsize=7.6, fontweight="bold", family="monospace", color=CYAN, va="center", zorder=3)
    _hud_box(
        ax, 0.055, 0.850, 0.89, 0.060,
        "Hybrid PQXDH (ML-KEM-768 + X25519)  |  Double Ratchet + PQ Re-Key  |  Padmé / 4 KB Cell  |  PQ Sealed Sender\n"
        "4 Views: 01 Live Studio  ·  02 Traffic-Analysis Lab  ·  03 Metadata & Ratchet Graph  ·  04 Audit Reports",
        fc=CYAN_BG, ec=CYAN, top_bar=CYAN, fs=7.9,
    )

    # Transport bidirectional arrows
    _biarrow(ax, 0.30, 0.835, 0.30, 0.805, LIME, lw=1.6)
    ax.text(0.315, 0.820, "HTTPS / REST (/api/*)", fontsize=7.8, family="monospace", color=LIME, va="center")
    _biarrow(ax, 0.67, 0.835, 0.67, 0.805, INDIGO, lw=1.6)
    ax.text(0.685, 0.820, "WebSocket (/ws/chat, /ws/wiretap)", fontsize=7.8, family="monospace", color=INDIGO, va="center")

    # Main Untrusted Relay Boundary (Crimson dashed)
    _hud_box(ax, 0.03, 0.112, 0.94, 0.693, fc="#0B0B10", ec=ROSE, lw=1.45, ls="--", corners=True, zorder=1)
    ax.text(0.048, 0.789, "UNTRUSTED RELAY (FASTAPI / UVICORN)  //  ZERO-KNOWLEDGE ROUTER · PLAINTEXT = NULL · SENDER = NULL",
            fontsize=7.4, fontweight="bold", family="monospace", color=ROSE, va="center", zorder=2)

    # Stage 1
    _hud_box(ax, 0.052, 0.630, 0.896, 0.142, fc="#0D1017", ec=BDR_STRONG, lw=1.1, ls="--", zorder=2)
    ax.text(0.068, 0.757, "STAGE 01 // PKI VALIDATION, ADMISSION & BOUNDED ASYNC QUEUEING",
            fontsize=7.7, fontweight="bold", family="monospace", color=INDIGO, va="center", zorder=3)
    _hud_box(ax, 0.070, 0.648, 0.180, 0.090, "Signed Pre-Key\nEd25519 Verify\nX25519 + ML-KEM\n(1,184 B pubkey)", fc=SLATE_BG, ec=SLATE, top_bar=SLATE, fs=7.6)
    _hud_box(ax, 0.274, 0.648, 0.180, 0.090, "Envelope Schema\nPydantic v2 Check\nStandard or\nPQ Sealed Shell", fc=INDIGO_BG, ec=INDIGO, top_bar=INDIGO, fs=7.6)
    _hud_box(ax, 0.478, 0.648, 0.180, 0.090, "LRU Deduplicator\n100,000 entries\nitem_id +\nSHA-256 digest", fc=CYAN_BG, ec=CYAN, top_bar=CYAN, fs=7.6)
    _hud_box(ax, 0.682, 0.648, 0.248, 0.090, "Bounded asyncio.Queue\nREJECT (HTTP 429) policy\nper-recipient locks\nretry + redacted DLQ", fc=AMBER_BG, ec=AMBER, top_bar=AMBER, fs=7.6)
    _arrow(ax, 0.250, 0.693, 0.274, 0.693, TXT_SEC)
    _arrow(ax, 0.454, 0.693, 0.478, 0.693, TXT_SEC)
    _arrow(ax, 0.658, 0.693, 0.682, 0.693, TXT_SEC)

    # Vertical arrow Stage 1 Queue -> Stage 2
    _arrow(ax, 0.806, 0.648, 0.806, 0.602, AMBER, lw=1.55)

    # Stage 2
    _hud_box(ax, 0.052, 0.452, 0.896, 0.150, fc="#0D1017", ec=BDR_STRONG, lw=1.1, ls="--", zorder=2)
    ax.text(0.068, 0.587, "STAGE 02 // METADATA-PRIVACY SHAPING, MIX-WINDOW BATCHING & SEALED ROUTING",
            fontsize=7.7, fontweight="bold", family="monospace", color=LIME, va="center", zorder=3)
    _hud_box(ax, 0.070, 0.508, 0.262, 0.063, "Mix-Window Shuffler\n400 ms batch epoch (Config D/E)\nbreaks arrival-order timing", fc=INDIGO_BG, ec=INDIGO, top_bar=INDIGO, fs=7.5)
    _hud_box(ax, 0.369, 0.508, 0.262, 0.063, "PQ Sealed Sender Router\nroutes strictly by recipient\nsender = null · chaff opaque", fc=CYAN_BG, ec=CYAN, top_bar=CYAN, fs=7.5)
    _hud_box(ax, 0.668, 0.508, 0.262, 0.063, "Active Attacker Simulator\nTamper CT · AAD Mod · Replay\nMITM ML-KEM-768 key swap", fc=ROSE_BG, ec=ROSE, top_bar=ROSE, fs=7.5)
    _hud_box(ax, 0.070, 0.464, 0.860, 0.031, "UNIFORM 4 KB SEALED WIRE CELL  ·  PLAINTEXT = NULL  ·  SENDER = NULL (CONFIG E)",
             fc=LIME_BG, ec=LIME, left_bar=LIME, fs=7.7, bold=True, mono=True, text_color=LIME)
    _arrow(ax, 0.201, 0.508, 0.201, 0.495, TXT_SEC)
    _arrow(ax, 0.500, 0.508, 0.500, 0.495, TXT_SEC)
    _arrow(ax, 0.799, 0.508, 0.799, 0.495, TXT_SEC)

    # 3 vertical arrows Stage 2 -> Stage 3
    for cx in (0.201, 0.500, 0.799):
        _arrow(ax, cx, 0.464, cx, 0.382, BDR_STRONG, lw=1.25)

    # Stage 3
    _hud_box(ax, 0.052, 0.292, 0.896, 0.136, fc="#0D1017", ec=BDR_STRONG, lw=1.1, ls="--", zorder=2)
    ax.text(0.068, 0.413, "STAGE 03 // LIVE TELEMETRY, SIDE-CHANNEL ABLATION & ADMIN SECURITY",
            fontsize=7.7, fontweight="bold", family="monospace", color=CYAN, va="center", zorder=4,
            bbox=dict(facecolor="#0D1017", edgecolor="none", pad=1.2))
    _hud_box(ax, 0.070, 0.308, 0.262, 0.074, "Live Wiretap & Social Graph\nsealed vs. unsealed edges\nShannon size entropy H(Size)", fc=CYAN_BG, ec=CYAN, top_bar=CYAN, fs=7.6)
    _hud_box(ax, 0.369, 0.308, 0.262, 0.074, "Side-Channel Ablation Suite\nConfigs A–E (300 sessions)\nRF adversary + Mutual Info", fc=LIME_BG, ec=LIME, top_bar=LIME, fs=7.6)
    _hud_box(ax, 0.668, 0.308, 0.262, 0.074, "Admin Security & Redaction\nconstant-time HMAC (401/403)\nrecursive DLQ scrubbing", fc=AMBER_BG, ec=AMBER, top_bar=AMBER, fs=7.6)

    # Collector bus Stage 3 -> Stage 4
    bus_y = 0.278
    ax.plot([0.201, 0.799], [bus_y, bus_y], color=BDR_STRONG, lw=1.25, zorder=5)
    for cx in (0.201, 0.500, 0.799):
        ax.plot([cx, cx], [0.308, bus_y], color=BDR_STRONG, lw=1.25, zorder=5)
    _arrow(ax, 0.201, bus_y, 0.201, 0.222, LIME, lw=1.35)

    # Stage 4
    _hud_box(ax, 0.052, 0.130, 0.896, 0.132, fc="#0D1017", ec=BDR_STRONG, lw=1.1, ls="--", zorder=2)
    ax.text(0.068, 0.247, "STAGE 04 // ENVELOPE DELIVERY, AUDIT REPORTING & WEBSOCKET BROADCAST",
            fontsize=7.7, fontweight="bold", family="monospace", color=EMERALD, va="center", zorder=3)
    _hud_box(ax, 0.070, 0.146, 0.242, 0.076, "Offline Queue & Delivery\nWebSocket push or SQLite\ndrain on reconnect", fc=AMBER_BG, ec=AMBER, top_bar=AMBER, fs=7.6)
    _hud_box(ax, 0.336, 0.146, 0.198, 0.076, "Evaluation API\n/api/evaluation/report\nJSON / CSV export", fc=INDIGO_BG, ec=INDIGO, top_bar=INDIGO, fs=7.6)
    _hud_box(ax, 0.558, 0.146, 0.198, 0.076, "Queue Accounting\nadmit vs. comp EPS\n0 unexplained loss", fc=EMERALD_BG, ec=EMERALD, top_bar=EMERALD, fs=7.6)
    _hud_box(ax, 0.780, 0.146, 0.150, 0.076, "REST API +\n/ws/chat +\n/ws/wiretap", fc=LIME_BG, ec=LIME, top_bar=LIME, fs=7.8, bold=True, text_color=LIME)
    _arrow(ax, 0.312, 0.184, 0.336, 0.184, TXT_SEC)
    _arrow(ax, 0.534, 0.184, 0.558, 0.184, TXT_SEC)
    _arrow(ax, 0.756, 0.184, 0.780, 0.184, TXT_SEC)

    # Persistent Store on Disk
    _biarrow(ax, 0.50, 0.112, 0.50, 0.086, AMBER, lw=1.55)
    _hud_box(
        ax, 0.03, 0.020, 0.94, 0.066,
        "PERSISTENT DISK ARTIFACTS  //  metashield_relay.db (public pre-keys & offline queue)\n"
        "data/eval/{ablation_report, performance_benchmarks, queue_load_report}.json  ·  docs/figures/*.png",
        fc=AMBER_BG, ec=AMBER, left_bar=AMBER, fs=6.8, mono=True, text_color="#FDE68A",
    )

    fig.savefig(FIG_DIR / "fig_3_1_architecture.png", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


# =============================================================================
# FIGURE 4.1: USE-CASE DIAGRAM (Sharp Chamfered HUD Capsules)
# =============================================================================
def draw_use_case():
    fig, ax = plt.subplots(figsize=(9.6, 8.4))
    _hud_canvas(fig, ax, "FIG 4.1", "SYSTEM USE-CASE TOPOLOGY & ACTOR PERMISSIONS", header_y=0.946)

    ax.text(0.50, 0.922, "Private keys stay strictly in browser memory; privileged relay routes require METASHIELD_ADMIN_KEY (constant-time HMAC).",
            ha="center", fontsize=7.6, style="italic", color=TXT_SEC)
    _hud_box(ax, 0.21, 0.028, 0.58, 0.870, fc="#0A0D13", ec=BDR_STRONG, lw=1.35, corners=True, zorder=2)
    ax.text(0.50, 0.876, "METASHIELD-PQ SYSTEM BOUNDARY", ha="center", fontsize=8.8, fontweight="bold", family="monospace", color=LIME, zorder=3)

    def stick(cx, cy, label, col):
        ax.add_patch(patches.Circle((cx, cy + 0.040), 0.017, fc=BG_SURF, ec=col, lw=1.6, zorder=4))
        ax.plot([cx, cx], [cy + 0.023, cy - 0.020], color=col, lw=1.6, zorder=4)
        ax.plot([cx - 0.022, cx + 0.022], [cy + 0.008, cy + 0.008], color=col, lw=1.6, zorder=4)
        ax.plot([cx, cx - 0.018], [cy - 0.020, cy - 0.052], color=col, lw=1.6, zorder=4)
        ax.plot([cx, cx + 0.018], [cy - 0.020, cy - 0.052], color=col, lw=1.6, zorder=4)
        ax.text(cx, cy - 0.068, label, ha="center", va="top", fontsize=7.9, fontweight="bold", family="monospace", color=col, zorder=5)

    stick(0.10, 0.69, "COMMUNICATING\nUSERS (ALICE/BOB)", CYAN)
    stick(0.10, 0.22, "SECURITY ANALYST\n/ EVALUATOR", LIME)
    stick(0.90, 0.60, "ADMINISTRATOR\n(ADMIN_KEY)", ROSE)
    stick(0.90, 0.20, "ACTIVE ADVERSARY\nSIMULATOR", INDIGO)

    ucs = [
        (0.805, "Register Ed25519-signed\nX25519 + ML-KEM-768 bundle", CYAN_BG, CYAN),
        (0.715, "Establish Hybrid PQXDH session &\nDouble Ratchet messaging", CYAN_BG, CYAN),
        (0.625, "Trigger PQ Re-Key, Safety # check\n& emit 4 KB PQ Sealed decoy chaff", CYAN_BG, CYAN),
        (0.520, "Inspect redacted Dead-Letter\nQueue & reset queue metrics", ROSE_BG, ROSE),
        (0.430, "Configure bounded queue &\nverify constant-time admin auth", ROSE_BG, ROSE),
        (0.325, "Switch Defense Configs A–E &\ninspect Wiretap / Social Graph", LIME_BG, LIME),
        (0.235, "Run 5-Config Ablation Lab &\nexport JSON / CSV audit reports", LIME_BG, LIME),
        (0.145, "Submit HTTP enqueue bursts\n(LRU dedup & HTTP 429 test)", LIME_BG, LIME),
        (0.062, "Arm Bit-Flip, AAD Tamper,\nMITM Key Swap & Replay Packet", INDIGO_BG, INDIGO),
    ]
    for cy, txt, fc, ec in ucs:
        _hud_chamfer(ax, 0.50, cy, 0.44, 0.068, txt, fc=fc, ec=ec, fs=7.7)

    for y in (0.805, 0.715, 0.625):
        ax.plot([0.150, 0.280], [0.69, y], color=CYAN, lw=1.15, alpha=0.88, zorder=3)
    for y in (0.520, 0.430):
        ax.plot([0.850, 0.720], [0.60, y], color=ROSE, lw=1.15, alpha=0.88, zorder=3)
    for y in (0.325, 0.235, 0.145):
        ax.plot([0.150, 0.280], [0.22, y], color=LIME, lw=1.15, alpha=0.88, zorder=3)
    for y in (0.062,):
        ax.plot([0.850, 0.720], [0.20, y], color=INDIGO, lw=1.15, alpha=0.88, zorder=3)

    fig.savefig(FIG_DIR / "fig_4_1_use_case.png", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


# =============================================================================
# FIGURE 4.2: SEQUENCE DIAGRAM (Dark Architectural HUD Lifelines + Self-Loops)
# =============================================================================
def draw_sequence():
    fig, ax = plt.subplots(figsize=(10.8, 8.8))
    _hud_canvas(fig, ax, "FIG 4.2", "END-TO-END PROTOCOL SEQUENCE & MIX ROUTING", header_y=0.946)

    xs = [0.095, 0.255, 0.415, 0.575, 0.735, 0.900]
    actors = [
        (xs[0], "Alice Client\n(PQXDH + Shaper)", LIME_BG, LIME),
        (xs[1], "FastAPI Relay\n(Admission API)", ROSE_BG, ROSE),
        (xs[2], "LRU Dedup &\nBounded Queue", AMBER_BG, AMBER),
        (xs[3], "Mix-Window &\nSealed Router", INDIGO_BG, INDIGO),
        (xs[4], "Bob Client\n(Unseal + Ratchet)", CYAN_BG, CYAN),
        (xs[5], "Wire Inspector\n(/ws/wiretap)", EMERALD_BG, EMERALD),
    ]
    for x, lbl, fc, ec in actors:
        _hud_box(ax, x - 0.070, 0.862, 0.140, 0.068, lbl, fc=fc, ec=ec, top_bar=ec, fs=7.5, bold=True)
        ax.plot([x, x], [0.056, 0.862], ls="--", color=ec, lw=1.1, alpha=0.65, zorder=1)

    # Phase banners
    _hud_box(ax, 0.022, 0.802, 0.956, 0.032, fc="#111520", ec=BDR_STRONG, left_bar=LIME, zorder=2)
    ax.text(0.036, 0.818, "PHASE A  //  PRE-KEY REGISTRATION & PQ SEALED ADMISSION",
            fontsize=7.6, fontweight="bold", family="monospace", color=LIME, va="center", zorder=3)

    _hud_box(ax, 0.022, 0.432, 0.956, 0.032, fc="#111520", ec=BDR_STRONG, left_bar=INDIGO, zorder=2)
    ax.text(0.036, 0.448, "PHASE B  //  MIX-WINDOW ROUTING, WIRETAP BROADCAST & ZERO-TRUST DECRYPTION",
            fontsize=7.6, fontweight="bold", family="monospace", color=INDIGO, va="center", zorder=3)

    label_bg = dict(facecolor=BG_ROOT, edgecolor="none", pad=1.3, alpha=0.92)

    def msg(y, i1, i2, text, col, ls="-"):
        x1, x2 = xs[i1], xs[i2]
        _arrow(ax, x1, y, x2, y, col, lw=1.45, ls=ls)
        ax.text((x1 + x2) / 2, y + 0.010, text, ha="center", va="bottom", fontsize=7.5, color=TXT_PRI, bbox=label_bg, zorder=7)

    def self_loop(y, idx, text, col):
        x = xs[idx]
        lw_u = 0.034
        lh_u = 0.026
        ax.plot([x, x + lw_u, x + lw_u], [y, y, y - lh_u], color=col, lw=1.45, zorder=6)
        _arrow(ax, x + lw_u, y - lh_u, x, y - lh_u, col, lw=1.45)
        ax.text(x + lw_u + 0.009, y - lh_u / 2, text, ha="left", va="center", fontsize=7.3, color=TXT_PRI, bbox=label_bg, zorder=7)

    # Phase A
    msg(0.758, 0, 1, "01  POST /api/users/register & GET /bundle", LIME)
    self_loop(0.714, 0, "02  Ed25519 verify · PQXDH · 4 KB Cell · PQ Seal (sender=null)", LIME)
    msg(0.640, 0, 1, "03  WS sealed_envelope (ML-KEM-768 1,088 B CT)", ROSE)
    msg(0.584, 1, 2, "04  enqueue(item_id, SHA-256 fp)", AMBER)
    self_loop(0.542, 2, "05  100k LRU dedup · bounded capacity check", AMBER)
    msg(0.486, 1, 0, "06  ack | duplicate | HTTP 429", ROSE, ls="--")

    # Phase B
    msg(0.390, 2, 3, "07  dequeue (recipient lock) · 400 ms mix shuffle", INDIGO)
    msg(0.332, 3, 5, "08  broadcast wire_event (plaintext=null, sender=null)", EMERALD)
    msg(0.274, 3, 4, "09  deliver sealed_envelope (opaque WS)", CYAN)
    self_loop(0.228, 4, "10  ML-KEM-768 + X25519 unseal\n       (silent drop if decoy chaff)", CYAN)
    self_loop(0.158, 4, "11  replay guard · Double Ratchet\n       AES-256-GCM AAD verify", CYAN)
    self_loop(0.092, 4, "12  erase key & display plaintext", LIME)

    ax.text(0.50, 0.026, "FAILURE PATHS: InvalidTag triggers atomic ratchet rollback & alert; permanent relay errors route to credential-redacted DLQ.",
            ha="center", fontsize=7.3, family="monospace", color=TXT_SEC)

    fig.savefig(FIG_DIR / "fig_4_2_sequence.png", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


# =============================================================================
# FIGURE 4.3: ACTIVITY DIAGRAM (Dual-Column Dark HUD Flow)
# =============================================================================
def draw_activity():
    fig, ax = plt.subplots(figsize=(10.2, 10.8))
    _hud_canvas(fig, ax, "FIG 4.3", "RELAY ADMISSION & ZERO-TRUST CLIENT ACTIVITY FLOWS", header_y=0.956)

    ax.text(0.245, 0.928, "01 // RELAY ADMISSION & MIX ROUTING", ha="center", fontsize=8.8, fontweight="bold", family="monospace", color=LIME)
    ax.text(0.745, 0.928, "02 // CLIENT UNSEAL & DOUBLE RATCHET", ha="center", fontsize=8.8, fontweight="bold", family="monospace", color=INDIGO)
    ax.plot([0.50, 0.50], [0.025, 0.942], color=BDR_SUB, lw=1.0, ls="--", zorder=2)

    # --- Left (a) ---
    lx = 0.22
    ax.add_patch(patches.Circle((lx, 0.888), 0.013, fc=LIME, zorder=5))
    _arrow(ax, lx, 0.875, lx, 0.838, TXT_SEC)
    _hud_box(ax, lx - 0.145, 0.774, 0.290, 0.064, "Envelope received\n(standard or PQ sealed)", fc=CYAN_BG, ec=CYAN, top_bar=CYAN, fs=8.0)
    _arrow(ax, lx, 0.774, lx, 0.728, TXT_SEC)

    _hud_diamond(ax, lx, 0.670, 0.142, 0.058, "Schema valid?\n(Pydantic v2)", fc=AMBER_BG, ec=AMBER)
    _arrow(ax, lx + 0.142, 0.670, 0.394, 0.670, ROSE)
    ax.text(0.376, 0.683, "NO", fontsize=7.1, family="monospace", color=ROSE, ha="center")
    _hud_box(ax, 0.394, 0.638, 0.094, 0.064, "Reject:\nHTTP 422", fc=ROSE_BG, ec=ROSE, left_bar=ROSE, fs=7.5)

    _arrow(ax, lx, 0.612, lx, 0.566, TXT_SEC)
    ax.text(lx + 0.014, 0.589, "YES", fontsize=7.1, family="monospace", color=LIME, ha="left")

    _hud_diamond(ax, lx, 0.508, 0.142, 0.058, "Duplicate?\nitem_id / SHA-256", fc=AMBER_BG, ec=AMBER)
    _arrow(ax, lx + 0.142, 0.508, 0.394, 0.508, SLATE)
    ax.text(0.376, 0.521, "YES", fontsize=7.1, family="monospace", color=TXT_SEC, ha="center")
    _hud_box(ax, 0.394, 0.476, 0.094, 0.064, "Discard\n(duplicate)", fc=SLATE_BG, ec=SLATE, left_bar=SLATE, fs=7.5)

    _arrow(ax, lx, 0.450, lx, 0.404, TXT_SEC)
    ax.text(lx + 0.014, 0.427, "NO", fontsize=7.1, family="monospace", color=LIME, ha="left")

    _hud_diamond(ax, lx, 0.346, 0.142, 0.058, "Queue full?\n(REJECT policy)", fc=AMBER_BG, ec=AMBER)
    _arrow(ax, lx + 0.142, 0.346, 0.394, 0.346, ROSE)
    ax.text(0.376, 0.359, "YES", fontsize=7.1, family="monospace", color=ROSE, ha="center")
    _hud_box(ax, 0.394, 0.314, 0.094, 0.064, "Reject 429\n(backpress.)", fc=ROSE_BG, ec=ROSE, left_bar=ROSE, fs=7.4)

    _arrow(ax, lx, 0.288, lx, 0.242, TXT_SEC)
    ax.text(lx + 0.014, 0.265, "NO", fontsize=7.1, family="monospace", color=LIME, ha="left")

    _hud_box(ax, lx - 0.145, 0.174, 0.290, 0.068, "Enqueue → 400 ms mix shuffle\n(partition lock = recipient)", fc=INDIGO_BG, ec=INDIGO, top_bar=INDIGO, fs=7.9)
    _arrow(ax, lx, 0.174, lx, 0.122, LIME)
    ax.add_patch(patches.Circle((lx, 0.102), 0.019, fill=False, ec=LIME, lw=1.6, zorder=5))
    ax.add_patch(patches.Circle((lx, 0.102), 0.011, fc=LIME, zorder=5))

    # --- Right (b) ---
    rx = 0.702
    ax.add_patch(patches.Circle((rx, 0.888), 0.013, fc=INDIGO, zorder=5))
    _arrow(ax, rx, 0.875, rx, 0.838, TXT_SEC)
    _hud_box(ax, rx - 0.145, 0.774, 0.290, 0.064, "If PQ Sealed: unseal outer shell\n(ML-KEM-768 + X25519 + GCM)", fc=INDIGO_BG, ec=INDIGO, top_bar=INDIGO, fs=7.8)
    _arrow(ax, rx + 0.145, 0.806, 0.892, 0.806, ROSE)
    ax.text(0.869, 0.820, "FAIL", fontsize=6.9, family="monospace", color=ROSE, ha="center")
    _hud_box(ax, 0.892, 0.774, 0.092, 0.064, "Tamper\nalert", fc=ROSE_BG, ec=ROSE, left_bar=ROSE, fs=7.5)
    _arrow(ax, rx, 0.774, rx, 0.728, TXT_SEC)

    _hud_diamond(ax, rx, 0.670, 0.142, 0.058, "is_chaff == true?\n(decoy cover)", fc=AMBER_BG, ec=AMBER)
    _arrow(ax, rx + 0.142, 0.670, 0.892, 0.670, SLATE)
    ax.text(0.869, 0.684, "YES", fontsize=7.0, family="monospace", color=TXT_SEC, ha="center")
    _hud_box(ax, 0.892, 0.638, 0.092, 0.064, "Silent drop\n(chaff ↓+1)", fc=SLATE_BG, ec=SLATE, left_bar=SLATE, fs=7.4)

    _arrow(ax, rx, 0.612, rx, 0.566, TXT_SEC)
    ax.text(rx + 0.014, 0.589, "NO", fontsize=7.1, family="monospace", color=LIME, ha="left")

    _hud_diamond(ax, rx, 0.508, 0.142, 0.058, "(dh_pub, msg_n)\nalready seen?", fc=AMBER_BG, ec=AMBER)
    _arrow(ax, rx + 0.142, 0.508, 0.892, 0.508, ROSE)
    ax.text(0.869, 0.522, "YES", fontsize=7.0, family="monospace", color=ROSE, ha="center")
    _hud_box(ax, 0.892, 0.476, 0.092, 0.064, "Block\nreplay", fc=ROSE_BG, ec=ROSE, left_bar=ROSE, fs=7.5)

    _arrow(ax, rx, 0.450, rx, 0.404, TXT_SEC)
    ax.text(rx + 0.014, 0.427, "NO", fontsize=7.1, family="monospace", color=LIME, ha="left")

    _hud_box(ax, rx - 0.145, 0.336, 0.290, 0.068, "Snapshot state → DH/PQ step\nAES-256-GCM decrypt + AAD", fc=AMBER_BG, ec=AMBER, top_bar=AMBER, fs=7.8)
    _arrow(ax, rx + 0.145, 0.370, 0.892, 0.370, ROSE)
    ax.text(0.869, 0.384, "FAIL", fontsize=6.9, family="monospace", color=ROSE, ha="center")
    _hud_box(ax, 0.892, 0.336, 0.092, 0.068, "Rollback\n& alert", fc=ROSE_BG, ec=ROSE, left_bar=ROSE, fs=7.5)

    _arrow(ax, rx, 0.336, rx, 0.284, TXT_SEC)
    _hud_box(ax, rx - 0.145, 0.214, 0.290, 0.070, "Unpad Padmé, erase msg key &\nrender verified plaintext", fc=LIME_BG, ec=LIME, top_bar=LIME, fs=7.9, text_color=LIME)
    _arrow(ax, rx, 0.214, rx, 0.122, LIME)
    ax.add_patch(patches.Circle((rx, 0.102), 0.019, fill=False, ec=LIME, lw=1.6, zorder=5))
    ax.add_patch(patches.Circle((rx, 0.102), 0.011, fc=LIME, zorder=5))

    fig.savefig(FIG_DIR / "fig_4_3_activity.png", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


# =============================================================================
# FIGURE 4.4: LEVEL-1 DFD (Zero-Crossing S-Flow Dark HUD)
# =============================================================================
def draw_dfd():
    fig, ax = plt.subplots(figsize=(9.8, 8.6))
    _hud_canvas(fig, ax, "FIG 4.4", "LEVEL-1 DATA-FLOW DIAGRAM (D1–D5 STORES)", header_y=0.946)

    ax.text(0.50, 0.922, "Solid vectors: authenticated / opaque data flow   ·   Dashed vector: exception / redacted dead-letter route",
            ha="center", fontsize=7.6, family="monospace", color=TXT_SEC)

    # Top stores D1, D2
    _hud_box(ax, 0.22, 0.805, 0.22, 0.080, "D1  SQLite key directory\n(public bundles only)", fc=AMBER_BG, ec=AMBER, left_bar=AMBER, fs=7.8)
    _hud_box(ax, 0.52, 0.805, 0.22, 0.080, "D2  bounded queue +\n100k LRU dedup cache", fc=AMBER_BG, ec=AMBER, left_bar=AMBER, fs=7.8)

    # Row 1: Client A -> P1 -> P2
    _hud_box(ax, 0.025, 0.590, 0.135, 0.125, "CLIENT A\n(Zero-Trust\nE2EE)", fc=LIME_BG, ec=LIME, top_bar=LIME, corners=True, fs=7.9, bold=True, text_color=LIME)
    _hud_chamfer(ax, 0.33, 0.652, 0.23, 0.136, "P1\nVerify PKI &\ndeduplicate", fc=ROSE_BG, ec=ROSE, fs=8.1, bold=False, chamfer=0.026)
    _hud_chamfer(ax, 0.63, 0.652, 0.23, 0.136, "P2\nQueue &\nmix-window", fc=ROSE_BG, ec=ROSE, fs=8.1, bold=False, chamfer=0.026)

    # Row 2: D3 <-> P4 <- P3 -> Client B / D5
    _hud_box(ax, 0.025, 0.352, 0.150, 0.092, "D3  live wiretap\n& social graph", fc=AMBER_BG, ec=AMBER, left_bar=AMBER, fs=7.7)
    _hud_chamfer(ax, 0.33, 0.398, 0.23, 0.136, "P4\nEmit telemetry\n& attack hooks", fc=INDIGO_BG, ec=INDIGO, fs=8.0, chamfer=0.026)
    _hud_chamfer(ax, 0.63, 0.398, 0.23, 0.136, "P3\nSealed routing\n& delivery", fc=INDIGO_BG, ec=INDIGO, fs=8.0, chamfer=0.026)

    _hud_box(ax, 0.79, 0.395, 0.185, 0.088, "CLIENT B\n(Zero-Trust WS)", fc=CYAN_BG, ec=CYAN, top_bar=CYAN, corners=True, fs=7.9, bold=True, text_color=CYAN)
    _hud_box(ax, 0.79, 0.242, 0.185, 0.088, "D5  dead-letter\nqueue (redacted)", fc=AMBER_BG, ec=AMBER, left_bar=AMBER, fs=7.7)

    # Row 3: Admin -> P5 -> Analyst UI + D4
    _hud_box(ax, 0.025, 0.062, 0.142, 0.098, "ADMINISTRATOR\n(HMAC Key)", fc=ROSE_BG, ec=ROSE, top_bar=ROSE, corners=True, fs=7.7, bold=True, text_color=ROSE)
    _hud_chamfer(ax, 0.33, 0.130, 0.23, 0.132, "P5\nServe REST,\nEval & Wiretap", fc=INDIGO_BG, ec=INDIGO, fs=8.0, chamfer=0.026)
    _hud_box(ax, 0.815, 0.062, 0.160, 0.112, "ANALYST UI\n(4-View HUD)", fc=CYAN_BG, ec=CYAN, top_bar=CYAN, corners=True, fs=7.9, bold=True, text_color=CYAN)
    _hud_box(ax, 0.56, 0.056, 0.19, 0.082, "D4  eval artifacts\n(data/eval/*.json)", fc=AMBER_BG, ec=AMBER, left_bar=AMBER, fs=7.6)

    # Clean non-crossing vectors
    _arrow(ax, 0.160, 0.652, 0.215, 0.652, LIME)
    ax.text(0.188, 0.668, "sealed", fontsize=7.5, family="monospace", ha="center", color=LIME)

    _biarrow(ax, 0.33, 0.720, 0.33, 0.805, AMBER)
    _arrow(ax, 0.445, 0.652, 0.515, 0.652, TXT_SEC)
    ax.text(0.480, 0.668, "valid", fontsize=7.5, family="monospace", ha="center", color=TXT_PRI)
    _biarrow(ax, 0.63, 0.720, 0.63, 0.805, AMBER)

    _arrow(ax, 0.63, 0.584, 0.63, 0.466, LIME)
    ax.text(0.646, 0.525, "4 KB cell", fontsize=7.6, family="monospace", ha="left", color=LIME)

    _arrow(ax, 0.745, 0.435, 0.790, 0.435, CYAN)
    _arrow(ax, 0.728, 0.352, 0.790, 0.292, ROSE, ls="--")
    ax.text(0.735, 0.296, "failed", fontsize=7.4, family="monospace", ha="right", color=ROSE)

    _arrow(ax, 0.515, 0.398, 0.445, 0.398, TXT_SEC)
    ax.text(0.480, 0.415, "wire_ev", fontsize=7.5, family="monospace", ha="center", color=TXT_PRI)
    _biarrow(ax, 0.215, 0.398, 0.175, 0.398, AMBER)

    _arrow(ax, 0.33, 0.330, 0.33, 0.196, TXT_SEC)
    ax.text(0.345, 0.264, "telemetry", fontsize=7.5, family="monospace", ha="left", color=TXT_PRI)

    _arrow(ax, 0.167, 0.112, 0.215, 0.128, ROSE)
    ax.text(0.100, 0.176, "admin ops\n(HMAC)", fontsize=7.3, family="monospace", ha="center", color=ROSE)

    _arrow(ax, 0.56, 0.104, 0.445, 0.118, AMBER)
    _arrow(ax, 0.445, 0.152, 0.815, 0.152, CYAN)
    ax.text(0.645, 0.168, "REST + /ws/wiretap", fontsize=7.6, family="monospace", ha="center", color=CYAN)

    fig.savefig(FIG_DIR / "fig_4_4_dfd.png", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


# =============================================================================
# FIGURE 4.5: DATA MODEL (Sharp Dark HUD Schema Panels)
# =============================================================================
def draw_data_model():
    fig, ax = plt.subplots(figsize=(10.0, 9.4))
    _hud_canvas(fig, ax, "FIG 4.5", "ENTITY DATA MODEL (SQLITE + VOLATILE QUEUE)", header_y=0.950)

    entities = [
        (0.025, 0.595, 0.295, 0.335, "01 // PreKeyBundle (SQLite)", CYAN,
         "username : str (PK)\nidentity_sign_pub : b64 (32B)\nidentity_dh_pub : b64 (32B)\nidentity_dh_sig : b64 (64B)\nsigned_prekey_dh_pub : b64\nsigned_prekey_dh_sig : b64\nsigned_prekey_pq_pub : 1184B\nsigned_prekey_pq_sig : b64\nidentity_fingerprint : str\nregistered_at : float"),
        (0.352, 0.615, 0.274, 0.315, "02 // EncryptedEnvelope", EMERALD,
         "id : str (PK)\nsession_id : str\nsender, recipient : str\nenvelope_type : enum\nheader.dh_pub : b64 (32B)\nheader.prev_chain_len : int\nheader.msg_num : int\nhandshake.pq_ct : 1088B\nnonce (12B), ciphertext"),
        (0.680, 0.645, 0.295, 0.285, "03 // SealedEnvelope (PQ)", LIME,
         "sealed_id : str (PK)\nprotocol : MetaShield-PQ-v1\nsender : None  (NULL)\nrecipient : str\npadding_mode : enum\nsealed_ek_pub : b64 (32B)\nsealed_pq_ciphertext : 1088B\nsealed_ciphertext : 4KB cell"),
        (0.025, 0.312, 0.295, 0.215, "04 // QueuedEnvelopeItem", INDIGO,
         "item_id : str\nrecipient : str (lock key)\nkind : standard | sealed\nenqueued_at : float\nattempts : int (max 3)\nis_durable : False"),
        (0.025, 0.072, 0.295, 0.188, "05 // DeadLetterItem (Redacted)", SLATE,
         "item_id : str\nfailed_at : float\nfailure_reason : str\ntransient : bool\npayload : dict (scrubbed)"),
        (0.352, 0.288, 0.274, 0.240, "06 // QueueMetrics", AMBER,
         "queue_depth / capacity\nsubmitted / accepted\ncompleted / duplicates\nrejected_429 / dead_letter\nunexplained_loss : 0\np50 / p95_latency_ms\nis_durable : False"),
        (0.680, 0.158, 0.295, 0.370, "07 // WirePacketEvent", ROSE,
         "event_id : str (PK)\ntimestamp : float\ndirection : str\nevent_type : enum\nplaintext_visible : None\nsender_visible : str | None\nsealed : bool\npayload_bytes : int\npq_ciphertext_bytes : int\nattack_applied : str | None"),
    ]
    for x, y, w, h, title, col, body in entities:
        ax.add_patch(patches.Rectangle((x, y), w, h, fc=BG_SURF, ec=col, lw=1.25, zorder=2))
        ax.add_patch(patches.Rectangle((x, y + h - 0.040), w, 0.040, fc="#131722", ec=col, lw=1.1, zorder=3))
        ax.plot([x, x + w], [y + h, y + h], color=col, lw=2.4, solid_capstyle="butt", zorder=4)
        ax.text(x + 0.010, y + h - 0.020, title, ha="left", va="center", fontsize=7.6, fontweight="bold", family="monospace", color=col, zorder=5)
        ax.text(x + 0.011, y + h - 0.052, body, ha="left", va="top", fontsize=7.2, family="monospace", color=TXT_PRI, linespacing=1.32, zorder=5)

    _arrow(ax, 0.320, 0.775, 0.352, 0.775, TXT_SEC)
    ax.text(0.336, 0.790, "1:N", fontsize=7.1, family="monospace", color=LIME, ha="center")

    _arrow(ax, 0.626, 0.795, 0.680, 0.795, LIME)
    ax.text(0.653, 0.810, "wraps", fontsize=6.9, family="monospace", color=LIME, ha="center")

    _arrow(ax, 0.172, 0.595, 0.172, 0.527, INDIGO)
    ax.text(0.186, 0.561, "queues", fontsize=7.3, family="monospace", color=INDIGO, ha="left")

    _arrow(ax, 0.172, 0.312, 0.172, 0.260, ROSE)
    ax.text(0.186, 0.286, "on failure", fontsize=7.3, family="monospace", color=ROSE, ha="left")

    _arrow(ax, 0.827, 0.645, 0.827, 0.528, ROSE)
    ax.text(0.842, 0.586, "emits (1:1)", fontsize=7.3, family="monospace", color=ROSE, ha="left")

    ax.text(0.50, 0.028, "SQLite persists public pre-keys & offline queue; BoundedRelayQueue & wiretap reside in volatile memory (is_durable = False).",
            ha="center", fontsize=6.7, family="monospace", color=TXT_SEC)

    fig.savefig(FIG_DIR / "fig_4_5_data_model.png", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


# =============================================================================
# FIGURE 5.1: CRYPTOGRAPHIC PIPELINE (Concentric Hex Hub + 4 Defense Layers)
# =============================================================================
def draw_crypto_pipeline():
    fig, ax = plt.subplots(figsize=(10.6, 5.6))
    _hud_canvas(fig, ax, "FIG 5.1", "FOUR-LAYER HYBRID PQ CRYPTO & METADATA-PRIVACY STACK", header_y=0.922)

    _hud_box(ax, 0.025, 0.355, 0.155, 0.220, "PLAINTEXT +\nPEER PRE-KEY\nBUNDLE", fc=CYAN_BG, ec=CYAN, top_bar=CYAN, corners=True, fs=7.9, bold=True, mono=True, text_color=CYAN)

    layers = [
        (0.715, 0.575, "01 // Hybrid PQXDH Key Agreement\n3× X25519 + ML-KEM-768 → RK0", CYAN_BG, CYAN, "FIPS 203"),
        (0.495, 0.505, "02 // Double Ratchet + PQ Re-Key\nper-msg KDF · AES-256-GCM AAD", INDIGO_BG, INDIGO, "FS + PCS"),
        (0.275, 0.425, "03 // Padmé / 4 KB Fixed-Cell\nhides exact ciphertext byte length", AMBER_BG, AMBER, "0.00 b MI"),
        (0.055, 0.355, "04 // PQ Sealed Sender + Poisson Chaff\nML-KEM shell · Exp(1.25 Hz) live + eval", LIME_BG, LIME, "400 ms mix"),
    ]
    tag_bg = dict(facecolor=BG_ROOT, edgecolor="none", pad=1.4, alpha=0.95)
    for y, target_y, txt, fc, ec, tag in layers:
        _hud_box(ax, 0.225, y, 0.310, 0.155, txt, fc=fc, ec=ec, left_bar=ec, fs=7.7)
        _arrow(ax, 0.180, 0.465, 0.225, y + 0.077, TXT_SEC, lw=1.2)
        _arrow(ax, 0.535, y + 0.077, 0.630, target_y, ec, lw=1.4)
        ax.text(0.582, (y + 0.077 + target_y) / 2, tag, fontsize=7.0, family="monospace", color=ec, fontweight="bold",
                ha="center", va="center", bbox=tag_bg, zorder=8)

    # Central Concentric Hexagon (Signature Config E Gauge Motif!)
    _hud_hex(
        ax, 0.735, 0.465, 0.112, 0.255,
        "METASHIELD-PQ\nDEFENSE STACK\n(CONFIGS A–E)\n\nplaintext = null\nsender = null\n4 KB cell",
        fc=LIME_BG, ec=LIME, fs=7.4, bold=True,
    )
    _arrow(ax, 0.835, 0.465, 0.875, 0.465, LIME, lw=1.6)
    _hud_box(ax, 0.875, 0.355, 0.102, 0.220, "OPAQUE\nWIRE\nCELL", fc=INDIGO_BG, ec=INDIGO, top_bar=INDIGO, corners=True, fs=7.9, bold=True, mono=True, text_color=LIME)

    fig.savefig(FIG_DIR / "fig_5_1_crypto_pipeline.png", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


# =============================================================================
# FIGURE 6.1: DEPLOYMENT ARCHITECTURE (Accurate Local Runtime + Optional Edge)
# =============================================================================
def draw_deployment():
    fig, ax = plt.subplots(figsize=(10.6, 5.9))
    _hud_canvas(fig, ax, "FIG 6.1", "DEPLOYMENT & RUNTIME TOPOLOGY (LOCAL + DOCKER / VERCEL / RENDER)", header_y=0.922)

    _hud_box(ax, 0.028, 0.30, 0.155, 0.28, "ZERO-TRUST\nBROWSER\nCLIENT\n(Web Crypto)", fc=CYAN_BG, ec=CYAN, top_bar=CYAN, corners=True, fs=8.0, bold=True, text_color=CYAN)

    # Frontend Vite / Vercel / Nginx container
    _hud_box(ax, 0.265, 0.10, 0.265, 0.62, fc="#0C111A", ec=INDIGO, lw=1.35, ls="--", corners=True, zorder=1)
    ax.text(0.397, 0.688, "FRONTEND (VITE / VERCEL / NGINX)", ha="center", fontsize=7.6, fontweight="bold", family="monospace", color=INDIGO)
    _hud_box(ax, 0.288, 0.425, 0.218, 0.215, "React 19 + TypeScript SPA\nfrontend/vercel.json · Dockerfile\n4-View Architectural HUD", fc=BG_SURF, ec=INDIGO, left_bar=INDIGO, fs=7.5)
    _hud_box(ax, 0.288, 0.145, 0.218, 0.225, "vite.config.ts / nginx.conf\n/api/* → Relay :8010\nVITE_API_BASE / VITE_WS_BASE", fc=BG_SURF, ec=CYAN, left_bar=CYAN, fs=6.8, mono=True)

    # Backend FastAPI / Uvicorn Relay container
    _hud_box(ax, 0.610, 0.08, 0.362, 0.68, fc="#110C10", ec=ROSE, lw=1.35, ls="--", corners=True, zorder=1)
    ax.text(0.791, 0.728, "BACKEND RELAY (DOCKER / RENDER :8010)", ha="center", fontsize=7.6, fontweight="bold", family="monospace", color=ROSE)
    _hud_box(ax, 0.634, 0.535, 0.314, 0.148, "backend/Dockerfile · render.yaml\nuvicorn app.main:app --port ${PORT:-8010}", fc=BG_SURF, ec=ROSE, left_bar=ROSE, fs=6.8, mono=True)
    _hud_box(ax, 0.634, 0.325, 0.314, 0.172, "METASHIELD_ENV=production · HMAC ADMIN_KEY\nMETASHIELD_CORS_ORIGINS · QUEUE=1000\nNON-ROOT USER · HEALTHCHECK /api/health", fc=AMBER_BG, ec=AMBER, left_bar=AMBER, fs=6.6, mono=True)
    _hud_box(ax, 0.634, 0.115, 0.314, 0.172, "metashield_relay.db (public pre-keys)\n100k LRU · in-mem queue · data/eval/*.json\ndocker-compose.yml (full local stack)", fc=LIME_BG, ec=LIME, left_bar=LIME, fs=6.7, mono=True)

    _arrow(ax, 0.183, 0.44, 0.265, 0.44, CYAN, lw=1.5)
    ax.text(0.224, 0.472, "HTTPS", ha="center", fontsize=7.6, family="monospace", color=CYAN, fontweight="bold")

    _arrow(ax, 0.530, 0.40, 0.610, 0.40, ROSE, lw=1.5)
    ax.text(0.570, 0.432, "REST", ha="center", fontsize=7.6, family="monospace", color=ROSE, fontweight="bold")

    # Clean dashed top arc passing well above Frontend container
    ax.annotate(
        "",
        xy=(0.634, 0.665),
        xytext=(0.105, 0.58),
        arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.3", color=LIME, lw=1.6, ls="--", connectionstyle="arc3,rad=-0.28"),
        zorder=6,
    )
    ax.text(0.42, 0.865, "WebSocket (wss://.../ws/chat & /ws/wiretap) · opaque 4 KB PQ Sealed cells only",
            ha="center", fontsize=7.6, family="monospace", color=LIME, fontweight="bold")

    ax.text(0.50, 0.032, "Shipped manifests: backend/Dockerfile · frontend/Dockerfile · frontend/nginx.conf · docker-compose.yml · render.yaml · frontend/vercel.json",
            ha="center", fontsize=6.4, family="monospace", color=TXT_SEC)

    fig.savefig(FIG_DIR / "fig_6_1_deployment.png", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


# =============================================================================
# EMPIRICAL CHARTS (FIGS 8.1 - 8.5) — UNIFIED METASHIELD-PQ DARK HUD THEME
# =============================================================================
def _style_dark_axes(ax):
    ax.set_facecolor(BG_SURF)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(BDR_STRONG)
        ax.spines[spine].set_linewidth(0.9)
    ax.tick_params(colors=TXT_SEC, labelsize=8.3)
    ax.grid(color=BDR_SUB, linestyle="--", linewidth=0.65, alpha=0.75)


def _add_chart_banner(fig, tag: str, title: str):
    fig.patch.set_facecolor(BG_ROOT)
    fig.text(0.015, 0.985, f"{tag}  //  {title}", fontsize=8.4, fontweight="bold", family="monospace", color=LIME, va="top", ha="left")
    fig.text(0.985, 0.985, "METASHIELD-PQ v2.0  ·  EMPIRICAL TELEMETRY", fontsize=7.0, family="monospace", color=TXT_MUT, va="top", ha="right")


def draw_confusion_matrices(ablation: dict[str, Any]):
    classes = ["short_ack", "casual", "burst", "code_share", "heartbeat"]
    cm_a = np.array(ablation["configs"]["A"]["heldout_confusion_matrix"], dtype=float)
    cm_e = np.array(ablation["configs"]["E"]["heldout_confusion_matrix"], dtype=float)

    cmap_rose = LinearSegmentedColormap.from_list("ms_rose", ["#0F1117", "#4C1520", "#EF4444"])
    cmap_lime = LinearSegmentedColormap.from_list("ms_lime", ["#0F1117", "#364514", "#C8F200"])

    fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.9), gridspec_kw={"wspace": 0.34, "top": 0.82, "bottom": 0.18})
    _add_chart_banner(fig, "FIG 8.1", "HELD-OUT ADVERSARY CONFUSION MATRICES (90 SESSIONS)")

    for idx, (ax, cm, cmap, title, col) in enumerate([
        (axes[0], cm_a, cmap_rose, f"CONFIG A: RAW PQXDH E2EE\nAdversary Accuracy = {ablation['configs']['A']['adversary_accuracy_heldout']*100:.1f}%", ROSE),
        (axes[1], cm_e, cmap_lime, f"CONFIG E: FULL METASHIELD-PQ STACK\nAdversary Accuracy = {ablation['configs']['E']['adversary_accuracy_heldout']*100:.1f}% (vs. 20% random)", LIME),
    ]):
        norm = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1.0)
        im = ax.imshow(norm, cmap=cmap, vmin=0.0, vmax=1.0)
        ax.set_xticks(range(len(classes)))
        ax.set_yticks(range(len(classes)))
        ax.set_xticklabels(classes, rotation=22, ha="right", fontsize=8.4, family="monospace", color=TXT_SEC)
        ax.set_yticklabels(classes, fontsize=8.4, family="monospace", color=TXT_SEC)
        ax.set_xlabel("Adversary predicted class", fontsize=8.8, color=TXT_SEC, labelpad=6)
        if idx == 0:
            ax.set_ylabel("Actual activity class", fontsize=8.8, color=TXT_SEC, labelpad=6)
        ax.set_title(title, fontsize=9.0, fontweight="bold", family="monospace", pad=10, color=col)
        for spine in ax.spines.values():
            spine.set_color(BDR_STRONG)
            spine.set_linewidth(0.9)
        for i in range(len(classes)):
            for j in range(len(classes)):
                val = int(cm[i, j])
                txt_col = BG_ROOT if (idx == 1 and norm[i, j] > 0.55) else TXT_PRI
                ax.text(j, i, str(val), ha="center", va="center", color=txt_col, fontweight="bold", family="monospace", fontsize=9.2)
        cbar = fig.colorbar(im, ax=ax, shrink=0.82, pad=0.03)
        cbar.ax.tick_params(colors=TXT_SEC, labelsize=7.6)
        cbar.outline.set_edgecolor(BDR_STRONG)
        cbar.set_label("Row fraction", fontsize=8.0, color=TXT_SEC)

    fig.savefig(FIG_DIR / "fig_8_1_confusion_matrices.png", bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)


def draw_ablation_comparison(ablation: dict[str, Any]):
    cids = ["A", "B", "C", "D", "E"]
    labels = [ablation["configs"][c]["short_label"] for c in cids]
    accs = [ablation["configs"][c]["five_seed_mean_accuracy"] for c in cids]
    f1s = [ablation["configs"][c]["five_seed_mean_macro_f1"] for c in cids]
    sender_attr = [ablation["configs"][c]["sender_attribution_rate"] for c in cids]
    mi_size = [ablation["configs"][c]["mi_size_bits"] for c in cids]
    mi_cnt = [ablation["configs"][c]["mi_packet_count_bits"] for c in cids]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.9), gridspec_kw={"wspace": 0.24, "top": 0.82, "bottom": 0.20})
    _add_chart_banner(fig, "FIG 8.2", "5-CONFIGURATION ABLATION & INFORMATION-THEORETIC LEAKAGE")
    x = np.arange(len(cids))
    w = 0.25

    _style_dark_axes(ax1)
    b1 = ax1.bar(x - w, accs, w, label="Adversary accuracy", color=LIME, edgecolor=BG_ROOT, linewidth=0.6)
    ax1.bar(x, f1s, w, label="Adversary macro F1", color=INDIGO, edgecolor=BG_ROOT, linewidth=0.6)
    b3 = ax1.bar(x + w, sender_attr, w, label="Relay sender attribution", color=ROSE, edgecolor=BG_ROOT, linewidth=0.6)
    ax1.axhline(0.20, color=TXT_MUT, ls="--", lw=1.1, label="Random chance (20%)")
    ax1.set_ylim(0, 1.38)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=14, ha="right", fontsize=8.0, family="monospace")
    ax1.set_ylabel("Adversary success rate (lower = better)", fontsize=8.6)
    ax1.set_title("SIDE-CHANNEL LEAKAGE BY DEFENSE CONFIG", fontsize=9.0, fontweight="bold", family="monospace", pad=9, color=TXT_PRI)
    ax1.legend(fontsize=7.4, loc="upper center", ncol=2, facecolor=BG_ELEV, edgecolor=BDR_STRONG, labelcolor=TXT_PRI)
    for bars in (b1, b3):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.025, f"{h*100:.0f}%", ha="center", fontsize=7.3, family="monospace", fontweight="bold", color=TXT_PRI)

    _style_dark_axes(ax2)
    w2 = 0.34
    m1 = ax2.bar(x - w2 / 2, mi_size, w2, label="MI(Class; Wire size)", color=INDIGO, edgecolor=BG_ROOT, linewidth=0.6)
    m2 = ax2.bar(x + w2 / 2, mi_cnt, w2, label="MI(Class; Packet count)", color=AMBER, edgecolor=BG_ROOT, linewidth=0.6)
    ax2.axhline(ablation["max_entropy_bits"], color=TXT_MUT, ls=":", lw=1.1, label=f"Max entropy ({ablation['max_entropy_bits']:.2f} b)")
    ax2.set_ylim(0, 2.88)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, rotation=14, ha="right", fontsize=8.0, family="monospace")
    ax2.set_ylabel("Empirical Mutual Information (bits)", fontsize=8.6)
    ax2.set_title("INFORMATION-THEORETIC METADATA LEAKAGE", fontsize=9.0, fontweight="bold", family="monospace", pad=9, color=TXT_PRI)
    ax2.legend(fontsize=7.4, loc="upper right", facecolor=BG_ELEV, edgecolor=BDR_STRONG, labelcolor=TXT_PRI)
    for bars in (m1, m2):
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.055, f"{h:.2f}", ha="center", fontsize=7.3, family="monospace", color=TXT_PRI)

    fig.savefig(FIG_DIR / "fig_8_2_ablation_comparison.png", bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)


def draw_per_class_leakage(ablation: dict[str, Any]):
    classes = ablation["activity_classes"]
    rec_a = [ablation["configs"]["A"]["heldout_per_class_recall"][c] * 100 for c in classes]
    rec_e = [ablation["configs"]["E"]["heldout_per_class_recall"][c] * 100 for c in classes]

    fig, ax = plt.subplots(figsize=(9.8, 4.4), gridspec_kw={"top": 0.82, "bottom": 0.16})
    _add_chart_banner(fig, "FIG 8.3", "TRAFFIC-ANALYSIS RECALL BY ACTIVITY ARCHETYPE (CONFIG A VS. CONFIG E)")
    _style_dark_axes(ax)
    x = np.arange(len(classes))
    w = 0.34
    b1 = ax.bar(x - w / 2, rec_a, w, label="Config A: Raw PQXDH E2EE", color=ROSE, edgecolor=BG_ROOT, linewidth=0.7)
    b2 = ax.bar(x + w / 2, rec_e, w, label="Config E: Full MetaShield-PQ Stack", color=LIME, edgecolor=BG_ROOT, linewidth=0.7)
    ax.axhline(20.0, color=INDIGO, ls="--", lw=1.2, label="Random chance floor (20%)")
    ax.set_ylim(0, 134)
    ax.set_xticks(x)
    ax.set_xticklabels(classes, fontsize=8.6, family="monospace")
    ax.set_ylabel("Adversary per-class recall (%)", fontsize=8.8)
    ax.legend(fontsize=7.7, loc="upper center", ncol=3, facecolor=BG_ELEV, edgecolor=BDR_STRONG, labelcolor=TXT_PRI)
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 2.4, f"{h:.1f}%", ha="center", fontsize=8.0, family="monospace", fontweight="bold", color=TXT_PRI)

    fig.savefig(FIG_DIR / "fig_8_3_per_class_leakage.png", bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)


def draw_pareto_and_latency(ablation: dict[str, Any], bench: dict[str, Any]):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 5.0), gridspec_kw={"wspace": 0.34, "top": 0.82, "bottom": 0.16})
    _add_chart_banner(fig, "FIG 8.4", "PRIVACY-BANDWIDTH PARETO FRONTIER & CRYPTOGRAPHIC LATENCY PROFILE")

    _style_dark_axes(ax1)
    cids = ["A", "B", "C", "D", "E"]
    colors = [ROSE, AMBER, INDIGO, CYAN, LIME]
    bws = [ablation["configs"][c]["bandwidth_overhead_x"] for c in cids]
    priv = [(1.0 - ablation["configs"][c]["five_seed_mean_accuracy"]) * 100.0 for c in cids]
    offsets = {"A": (16, 18), "B": (16, 38), "C": (18, -4), "D": (16, 6), "E": (-128, -24)}
    for i, cid in enumerate(cids):
        ax1.scatter(bws[i], priv[i], s=115, color=colors[i], zorder=5, edgecolors=BG_ROOT, linewidths=1.0)
        dx, dy = offsets[cid]
        ax1.annotate(
            f"Config {cid} ({bws[i]:.1f}×, +{ablation['configs'][cid]['mean_added_latency_ms']:.0f}ms)",
            (bws[i], priv[i]), xytext=(dx, dy), textcoords="offset points",
            fontsize=7.5, family="monospace", fontweight="bold", color=colors[i],
            arrowprops=dict(arrowstyle="-", color=BDR_STRONG, lw=0.85),
        )
    ax1.axhline(80.0, color=TXT_MUT, ls="--", lw=1.1, label="Ideal 5-class anonymity (80% error)")
    ax1.set_ylim(-6, 98)
    ax1.set_xlim(-1.2, max(bws) * 1.15)
    ax1.set_xlabel("Wire bandwidth multiplier (× vs. Config A)", fontsize=8.6)
    ax1.set_ylabel("Adversary classification error (%)", fontsize=8.6)
    ax1.set_title("PRIVACY VS. BANDWIDTH PARETO FRONTIER", fontsize=8.8, fontweight="bold", family="monospace", pad=9, color=TXT_PRI)
    ax1.legend(fontsize=7.4, loc="center right", facecolor=BG_ELEV, edgecolor=BDR_STRONG, labelcolor=TXT_PRI)

    _style_dark_axes(ax2)
    stages = bench["stages"]
    items = [
        ("PQ Sealed Unseal", stages["pq_sealed_sender_unseal"]["median_ms"]),
        ("ML-KEM-768 Decaps", stages["mlkem768_decaps"]["median_ms"]),
        ("Hybrid PQXDH Init", stages["pqxdh_initiate"]["median_ms"]),
        ("PQ Sealed Seal", stages["pq_sealed_sender_seal"]["median_ms"]),
        ("ML-KEM-768 Encaps", stages["mlkem768_encaps"]["median_ms"]),
        ("ML-KEM-768 KeyGen", stages["mlkem768_keygen"]["median_ms"]),
        ("Ed25519 Verify", stages["ed25519_sign_verify"]["median_ms"]),
        ("Double Ratchet RT", stages["double_ratchet_roundtrip"]["median_ms"]),
        ("X25519 DH", stages["x25519_exchange"]["median_ms"]),
        ("Padmé Pad/Unpad", stages["padme_pad_unpad"]["median_ms"]),
    ]
    items.sort(key=lambda t: t[1])
    names = [i[0] for i in items]
    vals = [i[1] for i in items]
    bar_cols = [LIME if v < 0.2 else INDIGO if v < 3.0 else ROSE for v in vals]
    bars = ax2.barh(names, vals, color=bar_cols, height=0.64, edgecolor=BG_ROOT, linewidth=0.5)
    ax2.set_xlim(0, max(vals) * 1.35)
    ax2.set_xlabel("Median latency per operation (ms)", fontsize=8.6)
    ax2.set_title("PER-STAGE CRYPTOGRAPHIC LATENCY (30 RUNS)", fontsize=8.8, fontweight="bold", family="monospace", pad=9, color=TXT_PRI)
    ax2.tick_params(axis="y", labelsize=8.0)
    for bar, val in zip(bars, vals):
        ax2.text(val + max(vals) * 0.025, bar.get_y() + bar.get_height() / 2, f"{val:.3f} ms",
                 va="center", fontsize=7.6, family="monospace", fontweight="bold", color=TXT_PRI)

    fig.savefig(FIG_DIR / "fig_8_4_pareto_and_latency.png", bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)


def draw_queue_accounting(qload: dict[str, Any]):
    runs = qload["runs"]
    labels = [r["workload_label"] for r in runs]
    completed = np.array([r["completed"] for r in runs])
    dups = np.array([r["duplicates"] for r in runs])
    rej = np.array([r["rejected_429"] for r in runs])

    fig, ax = plt.subplots(figsize=(9.2, 4.5), gridspec_kw={"top": 0.82, "bottom": 0.16})
    _add_chart_banner(fig, "FIG 8.5", "SUSTAINED-LOAD BOUNDED QUEUE ACCOUNTING (0 UNEXPLAINED LOSS)")
    _style_dark_axes(ax)
    x = np.arange(len(labels))
    ax.bar(x, completed, 0.50, label="Completed", color=LIME, edgecolor=BG_ROOT, linewidth=0.6)
    ax.bar(x, dups, 0.50, bottom=completed, label="LRU duplicate suppressed", color=INDIGO, edgecolor=BG_ROOT, linewidth=0.6)
    ax.bar(x, rej, 0.50, bottom=completed + dups, label="Rejected (HTTP 429)", color=ROSE, edgecolor=BG_ROOT, linewidth=0.6)

    for i, r in enumerate(runs):
        ax.text(i, r["streamed"] + 24, f"{r['streamed']:,} streamed\n(0 loss)",
                ha="center", va="bottom", fontsize=7.9, family="monospace", fontweight="bold", color=TXT_PRI)

    ax.set_ylim(0, max(r["streamed"] for r in runs) * 1.26)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.8, family="monospace")
    ax.set_xlabel("Target workload (envelopes)", fontsize=8.8)
    ax.set_ylabel("Envelopes", fontsize=8.8)
    ax.legend(fontsize=7.9, loc="upper left", facecolor=BG_ELEV, edgecolor=BDR_STRONG, labelcolor=TXT_PRI)

    fig.savefig(FIG_DIR / "fig_8_5_queue_accounting.png", bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    ablation = json.loads((EVAL_DIR / "ablation_report.json").read_text(encoding="utf-8"))
    bench = json.loads((EVAL_DIR / "performance_benchmarks.json").read_text(encoding="utf-8"))
    qload = json.loads((EVAL_DIR / "queue_load_report.json").read_text(encoding="utf-8"))

    draw_architecture()
    draw_use_case()
    draw_sequence()
    draw_activity()
    draw_dfd()
    draw_data_model()
    draw_crypto_pipeline()
    draw_deployment()
    draw_confusion_matrices(ablation)
    draw_ablation_comparison(ablation)
    draw_per_class_leakage(ablation)
    draw_pareto_and_latency(ablation, bench)
    draw_queue_accounting(qload)
    print(f"Rendered all 13 MetaShield-PQ HUD-themed 240-DPI diagrams in {FIG_DIR}")


if __name__ == "__main__":
    main()
