"""Padmé and Fixed-Cell padding primitives to mitigate payload-length side channels.

Reference: Nikitin et al., "Reducing Metadata Leakage from Encrypted Files and
Communication with PURBs", IEEE S&P 2019 (Padmé algorithm).
"""

from __future__ import annotations

import math
import struct
from typing import Literal

PaddingMode = Literal["none", "padme", "fixed_cell"]

LEN_PREFIX_BYTES = 4
DEFAULT_PADME_MIN_BYTES = 128
DEFAULT_FIXED_CELL_BYTES = 512


def padme_target_length(raw_len: int, min_bytes: int = DEFAULT_PADME_MIN_BYTES) -> int:
    """Compute the Padmé-padded byte length (<= 12% overhead, O(log log L) leakage)."""
    effective = max(raw_len, min_bytes)
    if effective <= 1:
        return max(1, min_bytes)
    e = int(math.floor(math.log2(effective)))
    s = int(math.floor(math.log2(e))) + 1 if e > 0 else 1
    last_bits = max(0, e - s)
    bit_mask = (1 << last_bits) - 1
    padded = (effective + bit_mask) & ~bit_mask
    return max(padded, min_bytes)


def pad_payload(
    data: bytes,
    mode: PaddingMode = "padme",
    min_bytes: int = DEFAULT_PADME_MIN_BYTES,
    fixed_cell_bytes: int = DEFAULT_FIXED_CELL_BYTES,
) -> bytes:
    """Apply length-hiding padding to plaintext or inner envelope bytes."""
    if mode == "none":
        return data

    body = struct.pack(">I", len(data)) + data
    if mode == "padme":
        target = padme_target_length(len(body), min_bytes=min_bytes)
    elif mode == "fixed_cell":
        # Pad to exact multiple of fixed_cell_bytes (uniform 1-cell for standard messages)
        cells = max(1, math.ceil(len(body) / fixed_cell_bytes))
        target = cells * fixed_cell_bytes
    else:
        raise ValueError(f"Unknown padding mode: {mode}")

    pad_len = max(0, target - len(body))
    return body + (b"\x00" * pad_len)


def unpad_payload(padded: bytes, mode: PaddingMode = "padme") -> bytes:
    """Remove length-hiding padding and return original payload bytes."""
    if mode == "none":
        return padded
    if len(padded) < LEN_PREFIX_BYTES:
        raise ValueError("Padded payload shorter than length prefix")
    (real_len,) = struct.unpack(">I", padded[:LEN_PREFIX_BYTES])
    end = LEN_PREFIX_BYTES + real_len
    if end > len(padded):
        raise ValueError("Corrupted padding length prefix")
    return padded[LEN_PREFIX_BYTES:end]
