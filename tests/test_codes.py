"""The code table matches docs/BUILD_SPEC.md, The code table, row for row (codes.py)."""

from pathlib import Path

import pytest

from uroboros import codes

SPEC = Path(__file__).resolve().parent.parent / "docs" / "BUILD_SPEC.md"

SOURCE_NAMES = {
    "Brief": "brief",
    "Reader": "reader",
    "Proposal checker": "checker",
    "GSE reader": "gse_reader",
    "Independent reviewer": "reviewer",
    "Solver": "solver",
    "Operator generator": "operator_generator",
    "Separator planner": "separator_planner",
    "Rival state": "rival_state",
    "Resolvers": "resolvers",
    "Form planner": "form_planner",
    "Writer": "writer",
    "Compiler": "compiler",
    "Runtime observer": "observer",
    "Budget measurement": "budget_measurement",
    "Each taste bank": "taste_bank",
    "Form controller": "form_controller",
    "Transition comparator": "comparator",
    "Run record": "run_record",
    "Controller": "controller",
    "Admission": "admission",
    "Sign": "sign",
    "Partition": "partition",
    "Frame default": "frame_default",
    "Closure": "closure",
    "Example compiler": "example_compiler",
    "Example check": "example_check",
    "Deterministic reader": "code_reader",
    "Clauses": "clauses",
    "Confirmer": "confirmer",
}
EXCLUDED_SOURCES = {"Detective/Wesker", "Authored form"}


def _spec_rows():
    lines = SPEC.read_text(encoding="utf-8").splitlines()
    start = lines.index("## The code table")
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("## "))
    rows = []
    for line in lines[start:end]:
        if not line.startswith("| ") or line.startswith("| Source") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        assert len(cells) == 4, line
        rows.append(cells)
    return rows


def _expected():
    out = []
    for source, code, remedy, consumer in _spec_rows():
        if source in EXCLUDED_SOURCES:
            continue
        out.append((
            SOURCE_NAMES[source],
            code.replace("−", "-"),
            remedy.replace("`", ""),
            consumer.replace("`", ""),
        ))
    return out


def test_excluded_rows_are_the_three_named_in_the_spec():
    excluded = [r for r in _spec_rows() if r[0] in EXCLUDED_SOURCES]
    assert [r[1] for r in excluded] == [
        "Detective's own codes",
        "carried unchanged",
        "as for any obligation",
    ]


def test_table_equals_spec_row_for_row():
    expected = _expected()
    actual = [(r.source, r.code, r.remedy, r.consumer) for r in codes.TABLE.values()]
    assert actual == expected
    assert len(expected) == 140


def test_source_names_cover_spec_sources_in_order():
    spec_sources = []
    for source, *_ in _spec_rows():
        if source not in EXCLUDED_SOURCES and source not in spec_sources:
            spec_sources.append(source)
    assert codes.SOURCES == tuple(SOURCE_NAMES[s] for s in spec_sources)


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


def test_codes_of_comparator_in_table_order():
    assert codes.codes_of("comparator") == (
        "gained",
        "preserved",
        "lost",
        "still_open",
        "rung_up",
        "same_rung",
        "rung_down",
    )


def test_codes_of_closure_in_table_order():
    assert codes.codes_of("closure") == (
        "resolved",
        "ask",
        "certified_none",
        "abstain",
        "silent",
        "proposed_only",
        "bounded",
    )


def test_taste_bank_codes_use_ascii_minus():
    assert codes.codes_of("taste_bank") == ("+1", "0", "-1", "unmeasured")


def test_is_code():
    assert codes.is_code("writer", "reply_incomplete")
    assert not codes.is_code("writer", "passed")
