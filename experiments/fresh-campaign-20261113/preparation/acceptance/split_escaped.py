"""Held-out escape grammar checks generated from fields, without a decoding oracle."""

import itertools
import random

from acceptance_common import main


SEED = 2026111202


def encode(fields):
    return ",".join("".join("\\" + char if char in ",\\" else char for char in field) for field in fields)


def cases():
    atoms = ["", "a", ",", "\\", " ", "β", "\n"]
    for count in range(1, 5):
        for fields in itertools.product(atoms, repeat=count):
            yield {"class": "generated_field_products", "args": (encode(fields),), "expected": list(fields)}
    rng = random.Random(SEED)
    alphabet = ["a", "Z", "0", ",", "\\", " ", "\t", "\n", "\r", "β", "🐍", "\x00", "\u0301", "\ud800"]
    for _ in range(500):
        fields = ["".join(rng.choice(alphabet) for _ in range(rng.randrange(30))) for _ in range(rng.randrange(1, 12))]
        yield {"class": "seeded_unicode_fields", "args": (encode(fields),), "expected": fields}
    for fields in [[""], ["", "", ""], ["," * 1000], ["\\" * 1000], ["a" * 10000, "", "b"], ["", "\\,", " , ", ""]]:
        yield {"class": "long_and_empty_fields", "args": (encode(fields),), "expected": fields}
    invalid_chars = ["a", "n", "0", " ", "\n", "\x00", "β", "🐍", "\ud800"]
    prefixes = ["", "abc", ",", "\\", "tail\\", "a,b", "🐍"]
    for prefix in prefixes:
        for char in invalid_chars:
            for suffix in ["", ",", "rest", "\\\\"]:
                text = encode([prefix]) + "\\" + char + suffix
                yield {"class": "invalid_escape", "args": (text,), "raises": "ValueError"}
        yield {"class": "trailing_backslash", "args": (encode([prefix]) + "\\",), "raises": "ValueError"}
    for count in range(1, 64, 2):
        yield {"class": "odd_trailing_backslash_run", "args": ("head," + "\\" * count,), "raises": "ValueError"}


def shape(value):
    return type(value) is list and all(type(field) is str for field in value)


if __name__ == "__main__":
    raise SystemExit(main("split_escaped", cases, shape,
                         oracle="Generate valid texts by encoding known fields; inject prohibited escapes only at token boundaries and odd trailing backslash runs. No parsing implementation or generated intent tests supply expectations."))
