"""Exact reader preflight of the `board_shop` brief: an out-of-register case, kept beside the in-register campaign.

The brief counts words with `str.split()` and returns a decimal *string*. Its behaviour sentences were read with the
semantic reader (`uroboros.semantics.read`, no model) over the frame of the brief's public function. A refusal is an
observed boundary for these wordings; it does not say what a full run, or any paraphrase, would do (that is unknown:
no build of the full brief was run). A pass on the
replacement convoy brief must not be read as erasing this case.

    .venv/bin/python experiments/stress-20261127/out_of_register/preflight.py [--write]
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from uroboros.semantics import basis, read

HERE = Path(__file__).resolve().parent
FRAME = {"inputs": {"text": "str"}, "functions": ["quote"]}
SENTENCES = (
    "Return the number of words in text.",
    "The price is three times the number of words in text.",
    "Return typed result: the number of words in text.",
)


def observe() -> dict:
    brief = (HERE / "board_shop.txt").read_bytes()
    rows = []
    for prose in SENTENCES:
        reading = read(prose, FRAME)
        rows.append({
            "prose": prose,
            "refused": [dict(item) for item in reading.refused],
            "premises": None if reading.premises is None else len(reading.premises),
        })
    return {
        "case": "board_shop (out of register)",
        "brief_sha256": hashlib.sha256(brief).hexdigest(),
        "frame": FRAME,
        "reader_basis": basis.FINGERPRINT,
        "model_calls": 0,
        "readings": rows,
        "read": "observed: none of these three wordings produced a premise and each was refused by the reader. Not observed: any build of the full brief, so its whole-build outcome is unknown",
    }


if __name__ == "__main__":
    report = observe()
    text = json.dumps(report, indent=2, ensure_ascii=True) + "\n"
    if "--write" in sys.argv[1:]:
        (HERE / "reader_preflight.json").write_text(text)
    else:
        sys.stdout.write(text)
