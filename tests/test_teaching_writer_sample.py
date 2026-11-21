"""Check the writer's bounded teaching view against the full verification rendering."""

import ast
import copy
import hashlib

from uroboros.harness import teaching

DIGEST = "a" * 64


def _case(literal, **outcome):
    return {"call": {"args": [literal], "kwargs": {}}, "env": {"value": literal}, **outcome}


def _taught():
    return {
        "function": "measure",
        "qualname": "measure",
        "digest": DIGEST,
        "skipped": {kind: [] for kind in ("silent", "undecided", "unevaluable", "conflict", "properties")},
        "tests": [
            {
                "name": "test_measure_kind",
                "kind": "holds",
                "premise": "kind",
                "clause": "The returned value is an integer.",
                "holds": "raised is not None or type(result) is int",
                "closed": True,
                "cases": [
                    _case("100000"), _case("-10000", raises="ValueError"),
                    _case("-1", raises="ValueError"), _case("2"), _case("3"),
                ],
            },
            {
                "name": "test_measure_value",
                "kind": "defines",
                "premise": "value",
                "clause": "Return the value.",
                "cases": [_case("10", value="10"), _case("2", value="2")],
            },
        ],
    }


def test_writer_samples_the_shortest_call_per_sign_with_stable_ties():
    taught = _taught()
    before = copy.deepcopy(taught)
    source = teaching.render(taught)
    sample = teaching.writer_sample(taught, source)
    expected = copy.deepcopy(taught)
    held, defined = expected["tests"]
    held["cases"] = [held["cases"][2], held["cases"][3]]
    defined["cases"] = [defined["cases"][1]]
    assert sample == {
        "source": teaching.render(expected),
        "full_source_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "restatement": DIGEST,
        "omitted_cases": 4,
    }
    tree = ast.parse(sample["source"])
    assert [node.name for node in tree.body] == ["test_measure_kind", "test_measure_value"]
    assert taught == before
    assert len(sample["source"].encode("utf-8")) < len(source.encode("utf-8"))


def test_writer_sample_bounds_utf8_bytes_and_keeps_short_calls_by_utf8_size():
    taught = _taught()
    rule = taught["tests"][1]
    rule["cases"] = [_case("'é'", value="1"), _case("'a'", value="2")]
    sample = teaching.writer_sample(taught, teaching.render(taught))
    assert "measure('a')" in sample["source"]
    assert "measure('é')" not in sample["source"]

    rule["clause"] = "é" * (teaching.WRITER_SAMPLE_BYTES // 2)
    source = teaching.render(taught)
    assert len(source) < teaching.WRITER_SAMPLE_BYTES < len(source.encode("utf-8"))
    assert teaching.writer_sample(taught, source) is None


def test_writer_sample_declines_a_mismatch_or_a_suite_that_has_no_cases_to_omit():
    taught = _taught()
    source = teaching.render(taught)
    assert teaching.writer_sample(taught, source + "\n") is None
    assert teaching.writer_sample({}, source) is None
    taught["tests"][0]["cases"] = taught["tests"][0]["cases"][:2]
    taught["tests"][1]["cases"] = taught["tests"][1]["cases"][:1]
    assert teaching.writer_sample(taught, teaching.render(taught)) is None
