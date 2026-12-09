"""2L unit 15: what is retired. The per-span reviewer, the abstention check, the reading counter and the Independent reviewer's rows are gone."""

import re
from pathlib import Path

import pytest

from uroboros import budget, codes, review

PACKAGE = Path(__file__).resolve().parent.parent / "uroboros"
RETIRED = (
    r"review_abstention|review_messages|abstention_messages|review_schema|example_turns|after_reading|reading_exhausted"
    r"|ReviewResult|abstention_schema|ABSTENTION_SYSTEM|gse_disagrees|GSE_CONDITION_LINE|review\.review\b|def review\("
)


@pytest.mark.parametrize("name", ["review", "review_abstention"])
def test_the_reviewer_calls_are_absent(name):
    assert not hasattr(review, name)


@pytest.mark.parametrize("name", ["after_reading", "reading_exhausted"])
def test_the_reading_budget_calls_are_absent(name):
    assert not hasattr(budget, name)


def test_the_reading_counter_is_absent():
    assert "reading" not in budget.Counters.__dataclass_fields__


def test_the_code_table_holds_137_rows():
    assert len(codes.TABLE) == 137


def test_the_independent_reviewer_source_is_absent_and_gse_stays():
    assert "reviewer" not in codes.SOURCES
    with pytest.raises(KeyError):
        codes.codes_of("independent_reviewer")
    with pytest.raises(KeyError):
        codes.codes_of("reviewer")
    assert codes.codes_of("gse_reader") == ("structured", "unread", "partial")


def test_no_row_has_the_retired_module_as_its_consumer():
    assert [row for row in codes.TABLE.values() if row.consumer == "review.py"] == []


def test_the_package_names_none_of_the_retired_identifiers():
    found = [f"{path.name}: {match.group(0)}" for path in sorted(PACKAGE.glob("*.py"))
             for match in re.finditer(rf"\b(?:{RETIRED})", path.read_text(encoding="utf-8"))]
    assert found == []
