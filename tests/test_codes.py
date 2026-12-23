"""The code table (codes.py): its keys, its rows, and the reads of it."""


import pytest

from uroboros import codes


def test_keys_are_unique_and_match_rows():
    keys = list(codes.TABLE)
    assert len(keys) == len(set(keys))
    for (source, code), r in codes.TABLE.items():
        assert (r.source, r.code) == (source, code)


def test_passthrough_constants_are_not_rows():
    assert codes.DETECTIVE_PASSTHROUGH == "detective"
    assert codes.AUTHORED_FORM_AS_OBLIGATION == "authored_form"
    sources = {source for source, _ in codes.TABLE}
    assert codes.DETECTIVE_PASSTHROUGH not in sources
    assert codes.AUTHORED_FORM_AS_OBLIGATION not in sources


def test_row_raises_key_error_naming_unknown_pair():
    with pytest.raises(KeyError, match="writer"):
        codes.row("writer", "passed")


def test_row_returns_existing_row():
    r = codes.row("writer", "reply_incomplete")
    assert r.remedy == "narrow the slot"
    assert r.consumer == "reconstruct"


def test_codes_of_unknown_source_raises():
    with pytest.raises(KeyError):
        codes.codes_of("no_such_source")


def test_taste_bank_codes_use_ascii_minus():
    assert codes.codes_of("taste_bank") == ("+1", "0", "-1", "unmeasured")


def test_is_code():
    assert codes.is_code("writer", "reply_incomplete")
    assert not codes.is_code("writer", "passed")
