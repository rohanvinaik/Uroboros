"""Run the ordinary build with local analyzers, sandboxed checks and scripted replies."""

import json
import shutil

import pytest

from uroboros.harness import build, detective, source_diagnostics


def _tools():
    if detective.sandbox_state() != "sandboxed" or not any(shutil.which(t) for t in ("ruff", "ty")):
        pytest.skip("requires candidate isolation and a local analyzer")


STARTER = '''class Book:
    def __init__(self):
        self.asks = [[7, 2]]

    def fill(self, qty):
        offer = self.asks[0]
        filled = min(qty, rest[1])
        self.asks.remove(tuple(offer))
        return filled

    def quote(self):
        return self.asks[0][0] if self.asks else None

    def independent(self):
        return 42
'''


def test_binding_prerequisite_precedes_quote_and_keeps_new_fault_separate(tmp_path):
    _tools()
    attempts = []
    spec = {
        "path": "book.py",
        "prose": 'quote() returns 7\nfill(2) returns 2\nquote() returns None\n\nindependent() returns 42',
        "interface": {
            "module": None, "source": STARTER, "starter": STARTER,
            "tests": {"test_book.py": '''from unittest import TestCase
from book import Book

class Public(TestCase):
    def test_fill(self):
        book = Book()
        self.assertEqual(book.fill(2), 2)
        self.assertIsNone(book.quote())

    def test_independent(self):
        self.assertEqual(Book().independent(), 42)
'''},
        },
    }

    def writer(endpoint, payload, timeout, api):
        attempts.append(payload)
        if len(attempts) == 1:
            assert set(payload["format"]["properties"]) == {"replacement"}
            # Not merely a prompt instruction: an unrelated body rewrite is refused.
            return json.dumps({"bodies": {"fill": "return 2"}}), {}
        return json.dumps({"replacement": {"_type": "Name", "id": "offer", "ctx": "Load"}}), {}

    dest = tmp_path / "book"
    result = build.build(spec, dest, "qwen3.5-4b", chat=writer, interface_attempts=2)
    first, repaired = result["attempts"]
    assert first["code"] == "construction:scope"
    assert "candidate" not in first
    assert repaired["code"] == "interface:observed", repaired
    # The ordinary selector may retain the incumbent (the suite still errors).
    # Executability evidence is available either way and is not a delivery verdict.
    assert not repaired["gained"] and not repaired["lost"]
    warrant = repaired["construction"]["warrant"]
    assert warrant["type"] == "checked_binding_prerequisite"
    assert warrant["method"] == "fill" and warrant["site"]["name"] == "rest"
    assert warrant["site"]["qualname"] == "Book.fill"
    assert warrant["slot"]["incumbent"] == {"_type": "Name", "id": "rest", "ctx": "Load"}
    assert repaired["wire_construction"]["site"] == warrant["slot"]
    assert repaired["checked_refusals"] == [first["construction_refusal"]]
    assert warrant["source_sha256"] == repaired["baseline"]
    assert warrant["observer_sha256"] == result["observer_sha256"]
    assert [step["method"] for step in warrant["prefix"]] == ["quote", "fill"]
    assert {f["code"] for f in warrant["corroboration"]} & {"unresolved-reference", "F821"}
    checked = repaired["binding_followup"]
    assert checked["row"] == warrant["row"]
    assert checked["execution"] == "different_exception"
    assert checked["before"] == {"raises": "NameError"}
    assert checked["after"] == {"raises": "ValueError"}
    assert checked["effect"]["status"] == "contradicted"
    assert checked["effect"]["expected"] == {"return": 2}
    before = json.loads((dest / "baseline" / "observations.json").read_text())
    after = json.loads((dest / "attempt_02" / "candidate" / "observations.json").read_text())
    assert before["test_inventory"] == after["test_inventory"] and len(after["test_inventory"]) == 2
    for receipt in (before, after):
        rows = {r["id"]: r for r in receipt["rows"]}
        assert rows["history:0:2"]["observed"] == {"return": 7}
        assert rows["history:0:2"]["status"] == "contradicted"
        assert rows["history:1:0"]["status"] == "passed"
    assert result["outcome"] == "refused"  # The effect remains blocked, not delivered.


@pytest.mark.parametrize("case", ["value", "explicit_name", "unbound_local", "foreign_source", "wrong_site", "static_only"])
def test_noncorroborated_observations_stay_on_ordinary_wire(tmp_path, monkeypatch, case, typed_receiver_reply):
    _tools()
    body = {
        "value": "if False: return rest\n        raise ValueError('rest')",
        "explicit_name": "if False: return rest\n        raise NameError('rest', name='rest')",
        "unbound_local": "if False: rest = 1\n        return rest",
        "foreign_source": "return rest",
        "wrong_site": "if False: return rest\n        return rest",
        "static_only": "if False: return rest\n        return 0",
    }[case]
    starter = "class Counter:\n    def get(self):\n        " + body + "\n"
    spec = {"path": "counter.py", "prose": 'get() returns 1\nget() returns 1',
            "interface": {"source": starter, "starter": starter, "module": None}}
    if case == "foreign_source":
        observe = source_diagnostics.observe

        def foreign(*args, **kwargs):
            return dict(observe(*args, **kwargs), source_sha256="foreign")

        monkeypatch.setattr(source_diagnostics, "observe", foreign)
    elif case == "wrong_site":
        observe = source_diagnostics.observe

        def omit_throwing_site(*args, **kwargs):
            report = observe(*args, **kwargs)
            for tool in report["tools"].values():
                tool["findings"] = [f for f in tool["findings"] if f["start"]["line"] != 4]
            return report

        monkeypatch.setattr(source_diagnostics, "observe", omit_throwing_site)

    def writer(endpoint, payload, timeout, api):
        assert "bodies" in payload["format"]["properties"]
        return typed_receiver_reply("def get(self): return 1")

    result = build.build(spec, tmp_path / "control", "qwen3.5-4b", chat=writer, interface_attempts=1)
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert "construction" not in result["attempts"][0]
