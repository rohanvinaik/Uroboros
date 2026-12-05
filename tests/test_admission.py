"""Tests for uroboros/admission.py: delivery of the exact bytes (L5, unit 4)."""

import hashlib

import pytest

from uroboros import admission, codes
from uroboros.admission import admit, digest

SOURCE = b"def size(xs):\n    return len(xs)\n"


def test_the_digest_is_sha256_hex_of_the_bytes():
    assert digest(b"") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    assert digest(SOURCE) == hashlib.sha256(SOURCE).hexdigest()


def test_matching_bytes_with_no_withheld_reasons_are_admitted():
    result = admit(SOURCE, digest(SOURCE))
    assert result.code == "admitted"
    assert result.reasons == ()
    assert result.digest == digest(SOURCE)


def test_a_digest_mismatch_is_withheld_with_the_mismatch_reason():
    result = admit(SOURCE, digest(b"other"))
    assert result.code == "withheld"
    assert result.reasons == (admission.MISMATCH_REASON,)
    assert result.digest == digest(SOURCE)


def test_withheld_reasons_alone_withhold_matching_bytes():
    result = admit(SOURCE, digest(SOURCE), ("the span is unread",))
    assert result.code == "withheld"
    assert result.reasons == ("the span is unread",)


def test_reasons_keep_their_order_with_the_mismatch_last():
    result = admit(SOURCE, digest(b"other"), ("first", "second"))
    assert result.reasons == ("first", "second", admission.MISMATCH_REASON)


def test_the_digest_compares_exact_bytes_not_text():
    assert admit(SOURCE + b"\n", digest(SOURCE)).code == "withheld"


def test_every_code_emitted_is_in_the_admission_table():
    emitted = {admit(SOURCE, digest(SOURCE)).code, admit(SOURCE, digest(b"x")).code}
    assert emitted == set(codes.codes_of("admission"))


def test_an_unknown_admission_code_is_refused_by_the_record():
    with pytest.raises(ValueError):
        admission.Admission("delivered", "", ())
