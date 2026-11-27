"""Bind advisory projections to the measured class, test source and observed assertion."""

import ast
import hashlib
import textwrap
from pathlib import Path

import pytest

from uroboros.harness import test_repair_evidence as evidence

IMPL = "class Counter:\n    def add(self, n):\n        return n\n    def peek(self):\n        return 0\n"
HEADER = """import unittest
from counter import Counter

class Example(unittest.TestCase):
    def setUp(self):
        self.counter = Counter()

"""


def basis(body, message="0 != 1"):
    filename = "test_counter.py"
    case = "    def test_flow(self):\n" + textwrap.indent(
        body.strip() + "\n", "        "
    )
    text = HEADER + case
    method = ast.parse(text).body[-1].body[-1]
    key = "test:test_counter.py:1:supplied_test_counter.Example.test_flow"
    row = {
        "id": key,
        "status": "contradicted",
        "source": case,
        "detail": f'Traceback (most recent call last):\n  File "/work/tests/{filename}", line {method.body[-1].lineno}, in test_flow\nAssertionError: {message}\n',
    }
    return {filename: text}, {
        "code": "interface:observed",
        "test_inventory": [key],
        "rows": [row],
    }


def project(files, observed, **overrides):
    return evidence.project(
        Path("/work/counter.py"),
        IMPL,
        "Counter",
        files,
        observed,
        **{
            "source_sha256": hashlib.sha256(IMPL.encode()).hexdigest(),
            "editable_methods": ["add", "peek"],
            **overrides,
        },
    )


def test_trace_binds_source_prefix_and_measured_failure_to_an_editable_body():
    files, measured = basis(
        "self.counter.add(1)\nself.counter.add(2)\nself.assertEqual(self.counter.peek(), 1)"
    )
    report = project(files, measured, prior_source=IMPL.replace("return 0", "return 2"))
    assert report["standing"] == "advisory"
    assert report["reported_failure"] == "0 != 1"
    assert report["editable_methods"] == ["add", "peek"]
    assert [item["method"] for item in report["prefix"]] == ["add", "add", "peek"]
    assert report["unchanged_method_bodies"] == ["add"]
    assert "compares equal to 1" in report["writer_hint"]


@pytest.mark.parametrize(
    ("assertion", "predicate"),
    [
        ("assertTrue", "is truthy"),
        ("assertFalse", "is falsy"),
        ("assertIsNone", "is None"),
    ],
)
def test_assertion_predicate_preserves_its_own_type_authority(assertion, predicate):
    files, measured = basis(
        f"self.{assertion}(self.counter.peek())", "reported failure"
    )
    witness = project(files, measured)
    assert witness["prefix"][-1]["predicate"] == predicate
    assert "expect" not in witness["prefix"][-1]


@pytest.mark.parametrize(
    "mutation",
    [
        "different_file",
        "different_line",
        "different_recorded_source",
        "changed_suite",
        "ambiguous_id",
        "unbound_fixture",
        "different_scope",
        "unknown_method",
        "error",
        "custom_assertion",
    ],
)
def test_ambiguous_and_stale_evidence_abstains(mutation):
    files, measured = basis("self.assertEqual(self.counter.peek(), 1)")
    row = measured["rows"][0]
    if mutation == "different_file":
        row["detail"] = row["detail"].replace("/work/tests/", "/other/tests/")
    elif mutation == "different_line":
        row["detail"] = row["detail"].replace(
            f", line {len(files['test_counter.py'].splitlines())},", ", line 1,"
        )
    elif mutation == "different_recorded_source":
        row["source"] = row["source"].replace("peek(", "add(")
    elif mutation == "changed_suite":
        measured["test_inventory"] = []
    elif mutation == "ambiguous_id":
        measured["rows"].append(dict(row))
    elif mutation == "unbound_fixture":
        files["test_counter.py"] = files["test_counter.py"].replace(
            "= Counter()", "= Other()"
        )
    elif mutation == "different_scope":
        files["test_counter.py"] = files["test_counter.py"].replace(
            "unittest.TestCase", "OtherBase"
        )
    elif mutation == "unknown_method":
        return assert_abstained(project(files, measured, editable_methods=[]))
    elif mutation == "error":
        row["status"] = "error"
    elif mutation == "custom_assertion":
        files["test_counter.py"] += "    def assertEqual(self, a, b): pass\n"
    assert_abstained(project(files, measured))


def assert_abstained(result):
    assert result["standing"] == "abstained"
    assert "editable_methods" not in result


@pytest.mark.parametrize(
    "body",
    [
        "for n in [1, 2]: self.counter.add(n)\nself.assertEqual(self.counter.peek(), 1)",
        "self.assertEqual(self.counter.peek(), self.counter.add(1))",
        'self.assertEqual(getattr(self.counter, "peek")(), 1)',
        "self.other.add(1)\nself.assertEqual(self.counter.peek(), 1)",
    ],
)
def test_dynamic_calls_and_mixed_receivers_abstain(body):
    files, measured = basis(body)
    assert_abstained(project(files, measured))


def test_source_identity_is_required():
    files, measured = basis("self.assertEqual(self.counter.peek(), 1)")
    assert (
        project(files, measured, source_sha256="incorrect")["code"]
        == "test_guidance:source_mismatch"
    )
