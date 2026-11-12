"""Independent held-out acceptance oracle for ``parse_duration(text)``.

Written from the prose brief alone, without reading any contract, pattern
or other oracle for duration. ``expected`` is a character-by-character
state machine with no regular expressions and no ``int()`` call, so it does
not share construction with a regex-based or ``int()``-based implementation.

Brief: read a duration like '1h30m', '45s', '2h', '1h5s' or '10m0s' and
return the total number of seconds as an int. The text is one or more parts,
each a run of ASCII digits 0-9 followed by a unit letter h (3600), m (60) or
s (1). Each unit appears at most once, in the order h, m, s. No spaces, signs
or other characters; unit letters are lowercase only. Anything else,
including '', a number without a unit, or a unit without a number, is
refused with ValueError.

Usage: python examples/acceptance_duration_independent.py <module_dir>
where <module_dir> holds duration.py defining parse_duration.
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import random
import sys
from pathlib import Path

NAME = "duration-independent"
ASCII_DIGITS = "0123456789"
UNIT_ORDER = "hms"
UNIT_SECONDS = (3600, 60, 1)
EXHAUSTIVE_ALPHABET = "0129hms"
EXHAUSTIVE_MAX_LEN = 4
RANDOM_ALPHABET = "0123456789hmsHMS +-._"
RANDOM_SEED = 20261112
RANDOM_COUNT = 2000
RANDOM_MAX_LEN = 8
MAX_EXAMPLES = 6

REFUSED = ("raises", "ValueError")

BRIEF_EXAMPLES = ["1h30m", "45s", "2h", "1h5s", "10m0s"]

EDGE_CASES = [
    "",
    "h",
    "m",
    "s",
    "1",
    "1H",
    "1M",
    "1S",
    " 1h",
    "1h ",
    "1 h",
    "+1h",
    "-1h",
    "1.5h",
    "1_0h",
    "1hm",
    "1hs",
    "1h1h",
    "1m1h",
    "1s1m",
    "1s1h",
    "1h5",
    "h1",
    "١h",  # ARABIC-INDIC DIGIT ONE: a decimal digit, but not ASCII
    "１h",  # FULLWIDTH DIGIT ONE
    "²h",  # SUPERSCRIPT TWO: str.isdigit() is True, int() refuses it
    "1h\n",
    "\n1h",
    "\n",
    "1h\x00",
    "\t1h",
    "01h",
    "00h",
    "0s",
    "0h0m0s",
    "hms",
    "1" * 30 + "h",
    "9" * 30 + "s",
    "1h2m3s",
    "10m0s",
    "1h2m3s4",
    "1h2m3s4s",
    "3m2h",
]

# Ground truth stated in the brief itself, independent of any reading of it.
BRIEF_TRUTH = {"1h30m": 5400, "45s": 45, "2h": 7200, "1h5s": 3605, "10m0s": 600}


def _digit_value(ch: str) -> int:
    """Return the value of one ASCII digit character, or -1 if it is not one."""
    return ASCII_DIGITS.find(ch)


def expected(text: str) -> tuple[str, object]:
    """Return ("ok", seconds) or ("raises", "ValueError") for ``text``.

    States: "start" (nothing read), "digits" (inside a digit run),
    "after_unit" (a part just closed). Only "after_unit" accepts at the end.
    A unit's rank must strictly exceed the previous unit's rank, which
    enforces both "at most once" and "in the order h, m, s".
    """
    state = "start"
    run_value = 0
    last_rank = -1
    total = 0
    for ch in text:
        digit = _digit_value(ch)
        rank = UNIT_ORDER.find(ch)
        if digit >= 0:
            run_value = (run_value * 10 + digit) if state == "digits" else digit
            state = "digits"
        elif rank >= 0 and state == "digits" and rank > last_rank:
            total += run_value * UNIT_SECONDS[rank]
            last_rank = rank
            run_value = 0
            state = "after_unit"
        else:
            return REFUSED
    if state != "after_unit":
        return REFUSED
    return ("ok", total)


def _exhaustive() -> list[str]:
    out: list[str] = []
    for length in range(EXHAUSTIVE_MAX_LEN + 1):
        for letters in itertools.product(EXHAUSTIVE_ALPHABET, repeat=length):
            out.append("".join(letters))
    return out


def _random_strings() -> list[str]:
    rng = random.Random(RANDOM_SEED)
    out: list[str] = []
    for _ in range(RANDOM_COUNT):
        length = rng.randint(0, RANDOM_MAX_LEN)
        out.append("".join(rng.choice(RANDOM_ALPHABET) for _ in range(length)))
    return out


def cases() -> list[str]:
    """Every input the oracle checks, deterministic and de-duplicated in order."""
    ordered = BRIEF_EXAMPLES + EDGE_CASES + _exhaustive() + _random_strings()
    return list(dict.fromkeys(ordered))


def _load(module_dir: str):
    path = Path(module_dir) / "duration.py"
    # module_from_spec does not register in sys.modules, so each call loads afresh.
    spec = importlib.util.spec_from_file_location("_duration_under_test", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.parse_duration


def _observe(fn, text: str) -> tuple[str, object]:
    """Run the target once and describe its outcome in expected()'s terms."""
    try:
        value = fn(text)
    except ValueError:
        return REFUSED
    except Exception as exc:  # noqa: BLE001 - any other exception is a failure
        return ("raises", type(exc).__name__)
    if type(value) is not int:
        return ("wrong-type", f"{type(value).__name__}: {value!r}")
    return ("ok", value)


def check(module_dir: str) -> dict:
    """Compare ``parse_duration`` in ``module_dir/duration.py`` with expected()."""
    inputs = cases()
    try:
        fn = _load(module_dir)
    except Exception as exc:  # noqa: BLE001 - an unloadable target fails every case
        return {
            "name": NAME,
            "cases": len(inputs),
            "failures": len(inputs),
            "examples": [
                {
                    "input": None,
                    "expected": "importable parse_duration",
                    "got": f"{type(exc).__name__}: {exc}",
                }
            ],
        }
    failures = 0
    examples: list[dict] = []
    for text in inputs:
        want = expected(text)
        got = _observe(fn, text)
        if got != want:
            failures += 1
            if len(examples) < MAX_EXAMPLES:
                examples.append(
                    {"input": text, "expected": list(want), "got": list(got)}
                )
    return {
        "name": NAME,
        "cases": len(inputs),
        "failures": failures,
        "examples": examples,
    }


for _text, _seconds in BRIEF_TRUTH.items():
    assert expected(_text) == ("ok", _seconds), (_text, expected(_text))


if __name__ == "__main__":
    print(json.dumps(check(sys.argv[1])))
