"""uroboros.harness.receiver_output — exact repetition observation on a receiver's output stream.

The detector interprets nothing: it looks only at the exact UTF-8 bytes of the
tail and reports a contiguous periodic suffix.
"""

from __future__ import annotations

import hashlib

MIN_PERIOD = 64
MAX_PERIOD = 4096
MIN_COPIES = 4
MIN_BYTES = 1024


def repetition(text: str) -> dict | None:
    """Evidence that the end of ``text`` is an exact repeated block, else None.

    A suffix of period P (64..4096 bytes) repeats when the final bytes equal the
    block shifted by P; a partial final cycle counts when the tail is periodic.
    Requires at least four complete copies totaling at least 1024 bytes.
    """
    if not isinstance(text, str):
        return None
    data = text.encode("utf-8", errors="surrogatepass")
    n = len(data)
    if n < MIN_BYTES:
        return None
    window = data[-MAX_PERIOD * 16 :]
    m = len(window)
    for period in range(MIN_PERIOD, min(MAX_PERIOD, m // MIN_COPIES) + 1):
        copies = max(MIN_COPIES, (MIN_BYTES + period - 1) // period)
        extent = copies * period
        block = window[-period:]
        if extent > m or not block.strip():
            continue
        if window[-extent:] != block * copies:
            continue
        while extent + period <= m and window[-extent - period : -extent] == block:
            extent += period
        return {
            "code": "receiver:exact_output_repetition",
            "period_bytes": period,
            "copies": extent // period,
            "repeated_bytes": extent,
            "block_sha256": hashlib.sha256(block).hexdigest(),
        }
    return None
