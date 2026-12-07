"""Loopix-inspired Poisson Constant-Rate Traffic Shaper & Mix-Window Batcher.

Defines the 5 comparative privacy defense configurations (Config A through Config E)
used across both the live relay/UI and the empirical side-channel ablation suite.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Literal

from .padding import PaddingMode

DefenseConfigId = Literal["A", "B", "C", "D", "E"]


@dataclass(frozen=True)
class PrivacyDefenseConfig:
    """Declarative specification of a MetaShield-PQ privacy configuration."""

    config_id: DefenseConfigId
    name: str
    short_label: str
    padding_mode: PaddingMode
    fixed_cell_bytes: int
    sealed_sender: bool
    constant_rate_chaff: bool
    poisson_rate_hz: float  # Average emission rate when constant_rate_chaff=True
    mix_window_ms: int      # Relay batch-shuffle window (0 = immediate forward)
    description: str


DEFENSE_CONFIGS: dict[DefenseConfigId, PrivacyDefenseConfig] = {
    "A": PrivacyDefenseConfig(
        config_id="A",
        name="Config A: Raw Hybrid PQXDH + Double Ratchet",
        short_label="A: Raw E2EE",
        padding_mode="none",
        fixed_cell_bytes=0,
        sealed_sender=False,
        constant_rate_chaff=False,
        poisson_rate_hz=0.0,
        mix_window_ms=0,
        description="Baseline post-quantum E2EE with no padding, plaintext sender header, and immediate forwarding.",
    ),
    "B": PrivacyDefenseConfig(
        config_id="B",
        name="Config B: + Padmé Length Padding",
        short_label="B: +Padmé",
        padding_mode="padme",
        fixed_cell_bytes=128,
        sealed_sender=False,
        constant_rate_chaff=False,
        poisson_rate_hz=0.0,
        mix_window_ms=0,
        description="Adds Padmé padding (<=12% overhead, O(log log L) leakage) to hide exact plaintext lengths.",
    ),
    "C": PrivacyDefenseConfig(
        config_id="C",
        name="Config C: + PQ Sealed Sender",
        short_label="C: +Sealed",
        padding_mode="padme",
        fixed_cell_bytes=128,
        sealed_sender=True,
        constant_rate_chaff=False,
        poisson_rate_hz=0.0,
        mix_window_ms=0,
        description="Wraps envelopes in an ephemeral ML-KEM-768 + X25519 Sealed Sender shell so the relay never observes sender identity.",
    ),
    "D": PrivacyDefenseConfig(
        config_id="D",
        name="Config D: + Poisson Chaff & Mix Window",
        short_label="D: +Chaff/Mix",
        padding_mode="padme",
        fixed_cell_bytes=128,
        sealed_sender=False,
        constant_rate_chaff=True,
        poisson_rate_hz=1.25,
        mix_window_ms=400,
        description="Shapes client emissions to a homogeneous Poisson schedule with decoy chaff packets and 400 ms mix batching.",
    ),
    "E": PrivacyDefenseConfig(
        config_id="E",
        name="Config E: Full MetaShield-PQ Stack (Fixed-Cell + Sealed + Chaff + Mix)",
        short_label="E: Full Stack",
        padding_mode="fixed_cell",
        fixed_cell_bytes=4096,
        sealed_sender=True,
        constant_rate_chaff=True,
        poisson_rate_hz=1.25,
        mix_window_ms=400,
        description="Complete defense: uniform 4 KB cells, PQ Sealed Sender, Poisson cover traffic, and mix-window shuffling.",
    ),
}


def sample_poisson_schedule(
    duration_s: float, rate_hz: float, rng: random.Random
) -> list[float]:
    """Generate homogeneous Poisson emission timestamps over [0, duration_s]."""
    if rate_hz <= 0.0:
        return []
    t = 0.0
    ticks: list[float] = []
    while True:
        t += rng.expovariate(rate_hz)
        if t > duration_s:
            break
        ticks.append(t)
    return ticks
