"""Intent-authored tests for the junction (``uroboros/harness/junction.py``; docs/ARCHITECTURE.md, The build, items 1
and 7): where Detective's pins meet the function's teacher-confirmed premises. The records are decided by the real
deciders (``premises``: rules through ``entail``, relations in the sandbox), and no model is ever called; the records
are read through the real Detective store in its own interpreter where a test says so."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_premises import BANDS as BAND_PREMISES
from tests.test_premises import BILL, RANGES, confirmed
from tests.test_premises import seated as premised
from uroboros.harness import contract, decisions, detective, junction, premises

WRITER = contract.LINE_MODEL
ENG = {"state": "detective_unset", "python": sys.executable, "pythonpath": ""}  # read_records is scripted where it is used
EVERY = list(decisions.RECEIVER_DECISIONS)


def bands(rules: list | None = None, domain: str | None = None, confirm: bool = True) -> dict:
    """The age bands with these rules (the brief's own by default), confirmed unless ``confirm`` is False."""
    built = premised("age-bands.form.json", {"age_band": {**BAND_PREMISES, **({"rules": rules} if rules is not None else {})}}, {"age_band": domain} if domain else {})
    return confirmed(built) if confirm else built


def returns(rid: str, call: str, value: str) -> dict:
    return {"id": rid, "call": call, "observed": {"returns": value}, "mutant_id": "", "category": "VALUE", "source": "detective_store"}


# ── Records: through Detective's own store, exactly the set its pin file holds ───────────────────────────────────

# The properties Detective's store held for the off-by-one age bands (``age < 12``), measured 2026-11-12 on the real
# line over weak intent tests: its first, a golden capture, is the bug.
STORE = [
    {"category": "VALUE", "setup_code": "from bands import age_band", "assertion_code": "result = age_band(age=12)\nassert result == 'teen'", "preconditions": ["golden capture (pure + deterministic)"], "confidence": 0.9, "source_lenses": ["golden_capture"], "needs_oracle": False, "function_key": "", "mutant_id": "", "golden_case": ["(12,)", "'teen'"]},
    {"category": "VALUE", "setup_code": "from bands import age_band", "assertion_code": "result = age_band(age=20)\nassert result == 'adult'", "preconditions": ["distinguishing witness (equivalence search)"], "confidence": 0.95, "source_lenses": ["witness"], "needs_oracle": False, "function_key": "", "mutant_id": "", "golden_case": None},
    {
        "category": "VALUE",
        "setup_code": "from bands import age_band\nimport pytest",
        "assertion_code": (
            "try:\n    _result = age_band(age=-1)\nexcept ValueError as _exc:\n    assert str(_exc) == '-1'\nexcept BaseException as _exc:\n"
            '    pytest.fail(f"expected ValueError, got {type(_exc).__name__}: {_exc!r}")\nelse:\n'
            '    pytest.fail(f"expected ValueError, but the call returned {_result!r}")'
        ),
        "preconditions": ["distinguishing witness (original raises ValueError: -1)"],
        "confidence": 0.95,
        "source_lenses": ["witness"],
        "needs_oracle": False,
        "function_key": "",
        "mutant_id": "",
        "golden_case": None,
    },
]
BANDS = "def age_band(age):\n    if age < 0:\n        raise ValueError(age)\n    return 'child' if age < 12 else 'teen' if age < 20 else 'adult' if age < 65 else 'senior'\n"
KEY, DIGEST, PIN = "bands.py::age_band", "a27fe0956c490054", "tests/detective/test_bands_age_band_synth.py"

# Detective writes a pin file as ``certify._write`` does: its renderer over the properties, under its content stamp.
WRITE = r"""
import sys
from Detective import pins
from Detective.certify import _stamp_content_digest
from Detective.synthesis.writer import render_module
root, key, digest, out = sys.argv[1:]
with open(out, "w", encoding="utf-8") as fh:
    fh.write(_stamp_content_digest(render_module(key, pins.load(root, key, digest), function_digest=digest)))
"""


def store_unit(tmp_path: Path) -> tuple:
    """A unit holding the bands module, Detective's store for it, and the pin file Detective renders from that store."""
    eng = detective.engine()
    if eng["state"] != "ok":
        pytest.skip("Detective is not installed beside the harness")
    unit = tmp_path / "unit"
    (unit / ".detective").mkdir(parents=True)
    (unit / "tests" / "detective").mkdir(parents=True)
    (unit / "bands.py").write_text(BANDS)
    (unit / ".detective" / "pins.json").write_text(json.dumps({f"{KEY}::{DIGEST}": STORE}))
    env = {**os.environ, "PYTHONPATH": eng["pythonpath"], "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run([eng["python"], "-c", WRITE, str(unit), KEY, DIGEST, str(unit / PIN)], cwd=unit, env=env, check=True, capture_output=True)
    return unit, eng


def test_records_are_read_through_detectives_store_when_it_renders_to_the_pin_file(tmp_path):
    """The store is Detective's reader of its own pins, so the format has one owner; but it accumulates, and the
    certificate rests on the minimized pin file. So the store is used only when its verified properties render, by
    Detective's renderer, to the pin file byte for byte. The call is the one the test states (keywords), the value the
    golden case's own."""
    unit, eng = store_unit(tmp_path)
    assert junction.read_records(unit, "age_band", PIN, eng) == [
        returns("r0", "age_band(age=12)", "'teen'"),
        returns("r1", "age_band(age=20)", "'adult'"),
        {"id": "r2", "call": "age_band(age=-1)", "observed": {"raises": "ValueError", "message": "-1"}, "mutant_id": "", "category": "VALUE", "source": "detective_store"},
    ]


def test_records_come_from_the_pin_file_when_the_store_does_not_correspond(tmp_path):
    """A store holding more or less than the certified file is not what the certificate rests on: the records are read
    from the file itself, by Detective's test forms. A file that cannot be read, or that belongs to another function,
    is one unread record, never a guess."""
    unit, eng = store_unit(tmp_path)
    (unit / ".detective" / "pins.json").write_text(json.dumps({f"{KEY}::{DIGEST}": STORE[:2]}))
    read = junction.read_records(unit, "age_band", PIN, eng)
    assert [(r["call"], r["observed"], r["source"], r["category"]) for r in read] == [
        ("age_band(age=12)", {"returns": "'teen'"}, "test_file", "VALUE"),
        ("age_band(age=20)", {"returns": "'adult'"}, "test_file", "VALUE"),
        ("age_band(age=-1)", {"raises": "ValueError", "message": "-1"}, "test_file", "VALUE"),
    ]
    assert junction.read_records(unit, "age_band", "tests/detective/absent.py", eng) == [{"id": "r0", "unread": "pin_file:FileNotFoundError", "source": "test_file"}]
    assert junction.read_records(unit, "excess_units", PIN, eng) == [{"id": "r0", "unread": f"owner:{KEY}", "source": "detective_store"}]
    assert junction.read_records(unit, "age_band", PIN, {"state": "detective_unset"})[0]["source"] == "test_file"


def test_store_records_take_the_call_from_the_assertion_and_the_value_from_detectives_own_fields():
    """Each stored property is read from Detective's fields: the call as its assertion states it, the value from its
    golden case where it carries one. One that needs an oracle pins nothing (Detective renders it skipped), and one in
    a form the harness does not read is unread."""
    golden = {**STORE[0], "assertion_code": "result = age_band(age=12)\nassert result == 'teen'\nassert type(result) is str", "golden_case": ["(12,)", "'teen'"]}
    oracle = {**STORE[1], "needs_oracle": True}
    odd = {**STORE[1], "assertion_code": "assert age_band(3) in ('child',)"}
    broken = {**STORE[1], "assertion_code": "result = ("}
    assert junction.store_records([golden, oracle, odd, broken, STORE[2]]) == [
        returns("r0", "age_band(age=12)", "'teen'"),
        {"id": "r1", "unread": "needs_oracle", "source": "detective_store"},
        {"id": "r2", "unread": "form", "source": "detective_store"},
        {"id": "r3", "unread": "syntax", "source": "detective_store"},
        {"id": "r4", "call": "age_band(age=-1)", "observed": {"raises": "ValueError", "message": "-1"}, "mutant_id": "", "category": "VALUE", "source": "detective_store"},
    ]


def test_file_records_number_every_pin_and_name_its_category():
    """From a pin file, every test is a record, numbered in order, unread ones included; a golden table's rows are
    VALUE records with positional calls, as the table states them."""
    source = (
        "import pytest\n\n\n@pytest.mark.detective\ndef test_f_boundary_0():\n    result = f(a=1)\n    assert result == 2\n\n\n"
        "@pytest.mark.detective\n@pytest.mark.parametrize(\n    'args, expected',\n    [((0,), 1), ((3,), 2)],\n)\n"
        "def test_f_golden(args, expected):\n    assert f(*args) == expected\n\n\ndef test_f_property():\n    assert f(1) in (1,)\n"
    )
    assert junction.file_records(source) == [
        {"id": "r0", "call": "f(a=1)", "observed": {"returns": "2"}, "mutant_id": "", "category": "BOUNDARY", "source": "test_file"},
        {"id": "r1", "call": "f(0)", "observed": {"returns": "1"}, "mutant_id": "", "category": "VALUE", "source": "test_file"},
        {"id": "r2", "call": "f(3)", "observed": {"returns": "2"}, "mutant_id": "", "category": "VALUE", "source": "test_file"},
        {"id": "r3", "unread": "form", "source": "test_file"},
    ]
    assert junction.file_records("def test_x(:\n") == [{"id": "r0", "unread": "syntax", "source": "test_file"}]


# ── The junction: records decided by the premises, never by a model ─────────────────────────────────────────────


def pinned_unit(tmp_path: Path, records: list, monkeypatch) -> tuple:
    """A unit with a pin file, whose records the store is scripted to give."""
    unit = tmp_path / "unit"
    (unit / "tests" / "detective").mkdir(parents=True)
    pin = unit / "tests" / "detective" / "test_x_synth.py"
    pin.write_text("# pinned\n")
    monkeypatch.setattr(junction, "read_records", lambda *_a, **_k: records)
    return unit, str(pin)


def raised(rid: str, call: str, name: str, message: str = "") -> dict:
    return {"id": rid, "call": call, "observed": {"raises": name, "message": message}, "mutant_id": "", "category": "VALUE", "source": "detective_store"}


def harness(verdict: str) -> dict:
    return {"verdict": verdict, "expected": None, "clause": None, "by": []}


def test_each_verdict_is_its_own_sign_and_routes_to_its_own_receiver(tmp_path, monkeypatch):
    """Each sign has its own remedy. A contradiction gives a derived intent test computed from the confirmed premises
    (provenance ``premise``, no confirmation needed) and goes back with it to be reissued; a record no premise decides is
    the contract author's question; one that cannot be told is the founder's; an unreadable pin is the harness's; an
    out-of-domain witness is recorded and never asked or handed back. The judge is the premises, never the writer."""
    records = [
        returns("r0", "age_band(age=12)", "'teen'"),
        returns("r1", "age_band(age=20)", "'adult'"),
        returns("r2", "age_band(age=-1)", "'child'"),
        returns("r3", "age_band(age=x)", "'child'"),
        {"id": "r4", "unread": "form", "source": "test_file"},
        returns("r5", "age_band(age=-9)", "'child'"),
    ]
    unit, pin = pinned_unit(tmp_path, records, monkeypatch)
    built = bands(rules=BAND_PREMISES["rules"][:4], domain="age >= -5")
    found = junction.run(unit, built, "age_band", pin, WRITER, eng=ENG)
    assert set(found) == {"judge", "writer", "self_judged", "pin_file", "pin_digest", "check", "sandbox", "records", "judged", "derived", "handbacks"}
    assert found["sandbox"] == detective.sandbox_state()
    assert (found["judge"], found["writer"], found["self_judged"], found["check"]) == ("premises", WRITER, False, "checked")
    assert found["pin_file"] == "tests/detective/test_x_synth.py" and found["pin_digest"] == hashlib.sha256(b"# pinned\n").hexdigest()
    assert {rid: j["verdict"] for rid, j in found["judged"].items()} == {"r0": "contradicts:rule:child", "r1": "entailed", "r2": "not_entailed", "r3": "cannot_tell", "r4": "unread", "r5": "outside_domain"}
    assert found["judged"]["r0"] == {"verdict": "contradicts:rule:child", "expected": "'child'", "clause": "0 through 12 is 'child'", "by": ["child"]}
    assert found["derived"] == [{"call": "age_band(age=12)", "expected": "'child'", "clause": "0 through 12 is 'child'", "provenance": "premise", "witness": records[0]}]
    assert contract._derived_ok(found["derived"])
    assert found["handbacks"] == [
        {"function": "age_band", "ending": "intent:contradicts", "evidence": {"record": records[0], "judged": found["judged"]["r0"], "derived": found["derived"][0]}, "receivers": ["lead", "sol"], "decisions": EVERY},
        {"function": "age_band", "ending": "intent:not_entailed", "evidence": {"record": records[2], "judged": found["judged"]["r2"]}, "receivers": ["contract_author"], "decisions": EVERY},
        {"function": "age_band", "ending": "intent:cannot_tell", "evidence": {"record": records[3], "judged": found["judged"]["r3"]}, "receivers": ["founder"], "decisions": EVERY},
        {"function": "age_band", "ending": "intent:unread", "evidence": {"record": records[4], "judged": harness("unread")}, "receivers": ["harness"], "decisions": EVERY},
    ]


def test_premises_deciding_differently_at_a_witness_go_to_the_author_as_a_spec_conflict(tmp_path, monkeypatch):
    record = returns("r0", "age_band(age=13)", "'teen'")
    unit, pin = pinned_unit(tmp_path, [record], monkeypatch)
    built = bands(rules=[{**BAND_PREMISES["rules"][0], "when": [["age", ">=", 0], ["age", "<=", 13]]}, *BAND_PREMISES["rules"][1:]])
    found = junction.run(unit, built, "age_band", pin, WRITER, eng=ENG)
    assert (found["check"], found["derived"]) == ("checked", [])
    assert [(h["ending"], h["receivers"], sorted(h["evidence"]["judged"]["by"])) for h in found["handbacks"]] == [("intent:spec_conflict", ["contract_author"], ["child", "teen"])]


def test_a_derived_test_computed_from_a_contradiction_renders_as_intent(tmp_path, monkeypatch):
    """The derived test is one the contract accepts and renders beside the authored tests, so Detective holds the next
    fill to it; computed from confirmed premises, it says so."""
    unit, pin = pinned_unit(tmp_path, [returns("r0", "age_band(age=12)", "'teen'")], monkeypatch)
    built = bands()
    found = junction.run(unit, built, "age_band", pin, WRITER, eng=ENG)
    contract._find(built, "age_band")[0]["intent_test"]["derived"] = found["derived"]
    status, source = contract.render_tests(built)
    assert status == "ok" and "assert age_band(age=12) == 'child'" in source and "Computed from the confirmed premise: 0 through 12 is 'child'" in source


def test_a_negative_age_that_returns_a_band_derives_a_refusal(tmp_path, monkeypatch):
    """The bands case: ``age_band(-1)`` returning 'child' where rule ``negative`` decides a refusal. The derived test
    expects ``raises:ValueError``, fails on the returned band and passes on the refusal."""
    record = returns("r0", "age_band(age=-1)", "'child'")
    unit, pin = pinned_unit(tmp_path, [record], monkeypatch)
    built = bands()
    found = junction.run(unit, built, "age_band", pin, WRITER, eng=ENG)
    assert found["derived"] == [{"call": "age_band(age=-1)", "expected": "raises:ValueError", "clause": "A negative age is refused with ValueError", "provenance": "premise", "witness": record}]
    assert [(h["ending"], h["evidence"]["derived"]["expected"]) for h in found["handbacks"]] == [("intent:contradicts", "raises:ValueError")]
    contract._find(built, "age_band")[0]["intent_test"]["derived"] = found["derived"]
    status, source = contract.render_tests(built)
    assert status == "ok"
    test = source[source.index("def test_age_band_derived_0"):]
    for band, passes in (("return 'child'", False), ("raise ValueError(age)", True)):
        space: dict = {}
        exec(compile(f"def age_band(age):\n    {band}\n\n\n{test}", "<derived>", "exec"), space)  # noqa: S102 — the harness's own rendering
        try:
            space["test_age_band_derived_0"]()
            outcome = True
        except AssertionError:
            outcome = False
        assert outcome is passes, band


def test_a_property_the_witness_breaks_derives_what_it_must_not_be(tmp_path, monkeypatch):
    """merge_ranges' premises state properties: a witness that leaves two ranges overlapping is refuted with no value
    named, so the derived test is negative, and it fails on exactly that output."""
    record = returns("r0", "merge_ranges([(1, 3), (2, 5)])", "[(1, 3), (2, 5)]")
    unit, pin = pinned_unit(tmp_path, [record], monkeypatch)
    built = confirmed(premised("ranges.form.json", {"merge_ranges": RANGES}))
    found = junction.run(unit, built, "merge_ranges", pin, WRITER, eng=ENG)
    assert [(d["expected"], d["provenance"]) for d in found["derived"]] == [("!=[(1, 3), (2, 5)]", "premise")]
    contract._find(built, "merge_ranges")[0]["intent_test"]["derived"] = found["derived"]
    status, source = contract.render_tests(built)
    assert status == "ok" and "assert merge_ranges([(1, 3), (2, 5)]) != [(1, 3), (2, 5)]" in source


def test_a_function_whose_premises_cannot_decide_goes_back_whole_to_the_author(tmp_path, monkeypatch):
    """Strict: without confirmed premises nothing is decided and nothing passes. The function goes back once, to the
    contract author, ``premises:missing`` (none, or none that compile) or ``premises:unconfirmed``, beside the harness's
    own unread records; and a junction left so is never reused. With nothing to decide, no premise is read."""
    records = [returns("r0", "age_band(age=12)", "'teen'"), {"id": "r1", "unread": "form", "source": "test_file"}]
    unit, pin = pinned_unit(tmp_path, records, monkeypatch)
    for built, ending in ((bands(confirm=False), "premises:unconfirmed"), (premised("age-bands.form.json", {}), "premises:missing")):
        found = junction.run(unit, built, "age_band", pin, WRITER, eng=ENG)
        assert (found["check"], found["derived"], found["judged"]) == (ending, [], {"r1": harness("unread")})
        assert found["handbacks"] == [
            {"function": "age_band", "ending": "intent:unread", "evidence": {"record": records[1], "judged": harness("unread")}, "receivers": ["harness"], "decisions": EVERY},
            {"function": "age_band", "ending": ending, "evidence": {"check": ending}, "receivers": ["contract_author"], "decisions": EVERY},
        ]
        assert not junction.reusable(found, unit)
    uncompilable = premised("age-bands.form.json", {"age_band": {**BAND_PREMISES, "inputs": {"age": "list"}}})
    assert junction.run(unit, uncompilable, "age_band", pin, WRITER, eng=ENG)["handbacks"][-1]["ending"] == "premises:missing"
    monkeypatch.setattr(junction, "read_records", lambda *_a, **_k: records[1:])
    assert junction.run(unit, bands(confirm=False), "age_band", pin, WRITER, eng=ENG)["check"] == "nothing_to_check"
    assert junction.unchecked_ending("premises:uncompilable:inputs") == "premises:missing"


def test_a_relation_evaluation_that_leaves_no_answer_is_a_machine_fault_never_a_verdict(tmp_path, monkeypatch):
    record = returns("r0", "total_cents(used=15, included=9, rate_cents=12, base_cents=125)", "197")
    unit, pin = pinned_unit(tmp_path, [record], monkeypatch)
    monkeypatch.setattr(premises, "_evaluate", lambda *_a, **_k: ("timeout", None))
    found = junction.run(unit, confirmed(premised("usage-bill.form.json", BILL, {})), "total_cents", pin, WRITER, eng=ENG)
    assert (found["check"], found["judged"], found["derived"]) == ("relations_failed:timeout", {}, [])
    assert found["handbacks"] == [{"function": "total_cents", "ending": "intent:unchecked", "evidence": {"check": "relations_failed:timeout"}, "receivers": ["founder"], "decisions": EVERY}]
    assert not junction.reusable(found, unit)


def test_a_billing_input_outside_the_declared_domain_is_recorded_and_never_asked(tmp_path, monkeypatch):
    """Detective pins ``total_cents`` at negative inputs the billing prose never describes. With no domain declared,
    the relations decide it (here it agrees with them); once the teacher declares the domain, the same record is outside
    it: recorded, never decided, never handed back. The domain is part of what the teacher confirms, so declaring it is
    confirmed again (as ``answer.apply_answers`` does in the teacher's name)."""
    record = returns("r0", "total_cents(used=-1, included=-1, rate_cents=-1, base_cents=-1)", "-1")
    unit, pin = pinned_unit(tmp_path, [record], monkeypatch)
    built = confirmed(premised("usage-bill.form.json", BILL, {}))
    found = junction.run(unit, built, "total_cents", pin, WRITER, eng=ENG)
    assert (found["check"], found["judged"]["r0"]["verdict"], found["handbacks"]) == ("checked", "entailed", [])
    contract._find(built, "total_cents")[0]["domain"] = "used >= 0 and included >= 0 and rate_cents >= 0 and base_cents >= 0"
    built = confirmed(built)
    found = junction.run(unit, built, "total_cents", pin, WRITER, eng=ENG)
    assert found["check"] == "nothing_to_check" and found["handbacks"] == [] and found["judged"] == {"r0": harness("outside_domain")}
    wrong = returns("r0", "total_cents(used=15, included=9, rate_cents=12, base_cents=125)", "999")
    monkeypatch.setattr(junction, "read_records", lambda *_a, **_k: [wrong])
    found = junction.run(unit, built, "total_cents", pin, WRITER, eng=ENG)
    assert [(d["expected"], d["clause"]) for d in found["derived"]] == [("197", "the base fee plus rate_cents per excess unit")]


def test_a_recorded_junction_is_reused_only_while_its_pin_file_is_unchanged_and_the_premises_decided_it(tmp_path, monkeypatch):
    """Admission reuses the loop's verdicts when the pin file's digest is unchanged and the premises decided them. A
    junction a first-stage model judge left (any other judge, or self-judged), an edited or missing pin file, is decided
    again."""
    unit, pin = pinned_unit(tmp_path, [returns("r0", "age_band(age=12)", "'child'")], monkeypatch)
    found = junction.run(unit, bands(), "age_band", pin, WRITER, eng=ENG)
    assert found["check"] == "checked" and junction.reusable(found, unit)
    assert not junction.reusable({**found, "judge": WRITER, "self_judged": True}, unit)
    assert not junction.reusable({**found, "judge": "other", "self_judged": False}, unit)
    assert not junction.reusable({**found, "self_judged": True}, unit)
    assert not junction.reusable({**found, "pin_file": "tests/detective/absent.py"}, unit)
    assert not junction.reusable(None, unit) and not junction.reusable({}, unit)
    (unit / found["pin_file"]).write_text("# pinned, then edited\n")
    assert not junction.reusable(found, unit)


def test_the_junction_reads_the_domain_through_the_premises_one_interpreter():
    """One owner: the junction asks ``premises`` whether a call lies outside the declared domain."""
    node = contract._find(bands(domain="age >= 0"), "age_band")[0]
    assert junction.outside_domain is premises.outside_domain
    assert junction.asked(node, [returns("r0", "age_band(age=-1)", "'child'"), returns("r1", "age_band(age=3)", "'child'"), {"id": "r2", "unread": "form"}]) == [returns("r1", "age_band(age=3)", "'child'")]
