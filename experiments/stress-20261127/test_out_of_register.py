"""The three board_shop wordings stay recorded reader refusals; the receipt is reproduced, not trusted.

The receipt is reader evidence for those wordings only; no test here claims a whole-build outcome."""

import json
from pathlib import Path

from out_of_register import preflight

HERE = Path(__file__).resolve().parent / "out_of_register"


def test_receipt_is_reproduced_by_the_reader_now():
    # Falsifier: a reader or lexicon change that alters any reading makes the stored receipt stale and fails here.
    assert json.loads((HERE / "reader_preflight.json").read_text()) == preflight.observe()


def test_no_wording_of_the_word_count_reads():
    report = preflight.observe()
    assert report["model_calls"] == 0
    assert all(row["premises"] is None and row["refused"] for row in report["readings"])


def test_the_replacement_brief_is_a_different_case():
    convoy = (HERE.parent / "convoy_toll.txt").read_bytes()
    assert preflight.hashlib.sha256(convoy).hexdigest() != preflight.observe()["brief_sha256"]
