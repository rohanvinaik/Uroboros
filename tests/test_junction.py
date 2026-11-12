"""Intent-authored tests for the junction (``uroboros/harness/junction.py``; docs/ARCHITECTURE.md, The build, item 1):
where Detective's pins meet the function's intent. The judge is driven with a scripted ``chat``, so no model is needed;
the records are read through the real Detective store in its own interpreter where a test says so."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from uroboros.harness import contract, decisions, detective, junction
from uroboros.harness.cassette import find_cassette

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def undeclared(form: dict) -> dict:
    """The usage-billing brief as first authored, before its input domain was declared: these tests exercise the
    path where the intent does not decide negative inputs, so the shipped example's domain is removed."""
    for node in form.get("body") or []:
        node.pop("domain", None)
    return form
WRITER = contract.LINE_MODEL


class FakeChat:
    """Replays scripted replies; records every payload it was sent."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = 0
        self.payloads: list = []

    def __call__(self, endpoint, payload, timeout_s, api="ollama"):
        self.calls += 1
        self.payloads.append(payload)
        return self.replies.pop(0), {"done_reason": "stop"}


def reply(**verdicts) -> str:
    """The judge's reply: each named record ``entailed`` unless given ``(verdict, expected, clause)``."""
    out = {}
    for rid, given in verdicts.items():
        verdict, expected, clause = given if isinstance(given, tuple) else (given, None, None)
        out[rid] = {"verdict": verdict, "expected": expected, "clause": clause}
    return json.dumps({"verdicts": out})


def seated(name: str) -> dict:
    form = json.loads((EXAMPLES / name).read_text())
    code, built = contract.seat_contract(undeclared(form) if name == "usage-bill.form.json" else form)
    assert code == "ok"
    return built


def bands_node(domain: str | None = None) -> dict:
    node = contract._find(seated("age-bands.form.json"), "age_band")[0]
    return {**node, **({"domain": domain} if domain else {})}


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


# ── The declared domain ──────────────────────────────────────────────────────────────────────────────────────────


def test_a_record_outside_the_declared_domain_is_found_without_eval():
    """The domain is evaluated by a small interpreter over the call's arguments bound to the parameters, by position or
    by name. Only a domain that evaluates false puts a record outside; one that cannot be evaluated at this call leaves
    it inside, where the judge reads it."""
    bill = contract._find(seated("usage-bill.form.json"), "total_cents")[0]
    node = {**bill, "domain": "used >= 0 and included >= 0 and rate_cents >= 0 and base_cents >= 0"}
    outside = {"call": "total_cents(used=-1, included=-1, rate_cents=-1, base_cents=-1)"}
    assert junction.outside_domain(node, outside) is True
    assert junction.outside_domain(node, {"call": "total_cents(5, 0, 5, 0)"}) is False
    assert junction.outside_domain(node, {"call": "total_cents(5, 0, rate_cents=-5, base_cents=0)"}) is True
    assert junction.outside_domain(bill, outside) is False  # no domain declared
    for unknown in ("total_cents(x, 0, 5, 0)", "total_cents(5, 0, 5)", "total_cents(5, 0, 5, 0, 9)", "total_cents(5, 0, 5, used=1)", "total_cents(*a)", "nonsense("):
        assert junction.outside_domain(node, {"call": unknown}) is False, unknown
    assert junction.outside_domain(node, {"id": "r0", "unread": "form"}) is False
    typed = bands_node("isinstance(age, int) and 0 <= age <= 150 and len((age,)) == 1")
    assert [junction.outside_domain(typed, {"call": f"age_band(age={a})"}) for a in ("12", "-1", "151", "'x'", "1.5")] == [False, True, True, True, True]
    for undecidable in ("age ** 100000 > 0", "age // 0 > 0", "nothing > 0", "(age << 100000) > 0"):
        assert junction.outside_domain(bands_node(undecidable), {"call": "age_band(age=7)"}) is False, undecidable
    assert junction.outside_domain(bands_node("__import__('os')"), {"call": "age_band(age=7)"}) is False  # never evaluated


# ── The judge ────────────────────────────────────────────────────────────────────────────────────────────────────


def test_the_judge_is_a_profile_other_than_the_writer_where_one_is_configured(monkeypatch):
    """Falsifiability: a judge that cannot disagree with the writer certifies nothing. The writer's profile names its
    judge; the writer judges itself only when no other profile is named, and the junction then records it."""
    models = {"w": {"judge": "j"}, "j": {}, "self": {"judge": "self"}, "lost": {"judge": "nowhere"}, "plain": {}}
    monkeypatch.setattr(contract, "MODELS", models)
    assert [junction.judge_key(k) for k in ("w", "self", "lost", "plain", "unknown")] == ["j", "self", "lost", "plain", "unknown"]


def test_the_judge_is_one_call_held_to_the_four_verdicts():
    """One call per function reads its prose, intent tests and coverage lines and each readable, in-domain record, one
    line each by the record's own id; its reply is held at decode time to one entry per record sent: a verdict that
    cites nothing, with expected and clause null, or a contradiction citing one of the function's intent tests or
    coverage lines, with both. Unread and out-of-domain records are never sent."""
    node = bands_node("age >= -1")
    records = [returns("r0", "age_band(age=12)", "'teen'"), {"id": "r1", "unread": "form", "source": "test_file"}, returns("r2", "age_band(age=-5)", "'child'"), returns("r3", "age_band(age=20)", "'adult'")]
    chat = FakeChat(reply(r0=("contradicts:covers[0]", "'child'", "0 through 12 is 'child'"), r3="entailed"))
    code, judged = junction.judge(node, "age_band", records, WRITER, chat)
    assert (code, chat.calls) == ("checked", 1)
    assert judged == {"r0": {"verdict": "contradicts:covers[0]", "expected": "'child'", "clause": "0 through 12 is 'child'"}, "r3": {"verdict": "entailed", "expected": None, "clause": None}}
    sent = chat.payloads[0]
    citations = junction.cited(node)
    assert citations == ["contradicts:test_age_band_each_band_over_its_stated_range", "contradicts:test_age_band_at_each_edge", "contradicts:test_age_band_has_no_upper_limit", "contradicts:test_age_band_depends_on_the_age", "contradicts:test_age_band_refuses_a_negative_age", "contradicts:test_age_band_does_not_refuse_zero"] + [f"contradicts:covers[{j}]" for j in range(7)]
    assert sent["format"]["properties"]["verdicts"] == junction.judge_form(["r0", "r3"], citations)
    message = sent["messages"][-1]["content"]
    assert re.findall(r"^- (r\d+): (.*?) -> (.*)$", message, re.MULTILINE) == [("r0", "age_band(age=12)", '{"returns": "\'teen\'"}'), ("r3", "age_band(age=20)", '{"returns": "\'adult\'"}')]
    assert "0 through 12 is 'child'" in message and "- covers[0]:" in message and "age >= -1" in message
    assert not re.findall(r"^- r\d+: ", find_cassette("intent-check").template, re.MULTILINE)  # the template itself holds no record line


def test_the_harness_not_the_judge_compares_the_intents_value_with_the_calls():
    """The judge reads what the intent decides; whether that differs from what the call gave is mechanical, and the
    harness makes the comparison. Measured 2026-11-12 with Qwen3.5 4B judging the off-by-one bands: it called
    ``age_band(age=0) -> 'child'`` a contradiction with expected ``'child'``. By its own reading that is entailed. Equal
    means one literal of one type: ``1`` is not ``True`` or ``1.0``, and a raise is never equal to a value."""
    node = bands_node()
    records = [returns("r0", "age_band(age=0)", "'child'"), returns("r1", "age_band(age=12)", "'teen'"), returns("r2", "f(1)", "True"), {**returns("r3", "age_band(age=-1)", ""), "observed": {"raises": "ValueError", "message": "-1"}}]
    said = {rid: ("contradicts:covers[0]", value, "0 through 12 is 'child'") for rid, value in (("r0", "'child'"), ("r1", "'child'"), ("r2", "1"), ("r3", "'child'"))}
    code, judged = junction.judge(node, "age_band", records, WRITER, FakeChat(reply(**said)))
    assert code == "checked" and {rid: j["verdict"] for rid, j in judged.items()} == {"r0": "entailed", "r1": "contradicts:covers[0]", "r2": "contradicts:covers[0]", "r3": "contradicts:covers[0]"}
    assert judged["r0"] == {"verdict": "entailed", "expected": None, "clause": None}


def test_a_judge_call_that_cannot_be_acted_on_is_named_and_leaves_no_verdicts():
    """Nothing readable in the domain makes no call; an unknown profile makes none either. A failed call, and a reply
    whose contradiction cites what the function does not state, gives no clause, or gives an expected value that is
    not a Python literal (a derived test could not be written from it), are the call's own codes, with no verdicts."""
    node, records = bands_node(), [returns("r0", "age_band(age=12)", "'teen'")]
    chat = FakeChat()
    assert junction.judge(node, "age_band", [{"id": "r0", "unread": "form", "source": "test_file"}], WRITER, chat) == ("nothing_to_check", {})
    assert junction.judge(node, "age_band", records, "nowhere", chat) == ("unknown_model", {}) and chat.calls == 0
    code, judged = junction.judge(node, "age_band", records, WRITER, FakeChat("not json", "not json"))
    assert code.startswith("call_") and judged == {}
    for bad in (("contradicts:test_elsewhere", "'child'", "x"), ("contradicts:covers[0]", "child", "x"), ("contradicts:covers[0]", "'child'", "")):
        assert junction.judge(node, "age_band", records, WRITER, FakeChat(reply(r0=bad))) == ("call_admitted:bad_verdict:r0", {}), bad
    assert junction.judge(node, "age_band", records, WRITER, FakeChat(reply(r0="entailed", r9="entailed"))) == ("call_admitted:bad_verdict:r9", {})
    assert junction.verdicts({"r0": {"verdict": "not_entailed", "expected": "x", "clause": "y"}}, ["r0"], []) == ("ok", {"r0": {"verdict": "not_entailed", "expected": None, "clause": None}})
    assert junction.verdicts({}, ["r0"], [])[0] == "bad_verdict:r0"


# ── The junction ─────────────────────────────────────────────────────────────────────────────────────────────────


def pinned_unit(tmp_path: Path, records: list, monkeypatch) -> tuple:
    """A unit with a pin file, whose records the store is scripted to give."""
    unit = tmp_path / "unit"
    (unit / "tests" / "detective").mkdir(parents=True)
    pin = unit / "tests" / "detective" / "test_x_synth.py"
    pin.write_text("# pinned\n")
    monkeypatch.setattr(junction, "read_records", lambda *_a, **_k: records)
    return unit, str(pin)


def test_each_verdict_is_its_own_sign_and_routes_to_its_own_receiver(tmp_path, monkeypatch):
    """Five signs, five remedies. A contradiction proposes a derived intent test (the judge's reading, not the
    teacher's word) and goes back with it to be reissued; a record the intent does not decide is the contract author's
    question; one the judge cannot tell is the founder's; an unreadable pin is the harness's; an out-of-domain witness
    is recorded and never asked or handed back."""
    records = [
        returns("r0", "age_band(age=12)", "'teen'"),
        returns("r1", "age_band(age=20)", "'adult'"),
        returns("r2", "age_band(age=200)", "'senior'"),
        returns("r3", "age_band(age=7)", "'child'"),
        {"id": "r4", "unread": "form", "source": "test_file"},
        returns("r5", "age_band(age=-3)", "'child'"),
    ]
    unit, pin = pinned_unit(tmp_path, records, monkeypatch)
    built = seated("age-bands.form.json")
    contract._find(built, "age_band")[0]["domain"] = "age >= 0"
    chat = FakeChat(reply(r0=("contradicts:covers[0]", "'child'", "0 through 12 is 'child'"), r1="entailed", r2="not_entailed", r3="cannot_tell"))
    found = junction.run(unit, built, "age_band", pin, WRITER, chat)
    assert chat.calls == 1 and "r5" not in chat.payloads[0]["messages"][-1]["content"]
    assert set(found) == {"judge", "writer", "self_judged", "pin_file", "pin_digest", "check", "sandbox", "records", "judged", "derived", "handbacks"}
    assert found["sandbox"] == detective.sandbox_state()
    assert (found["judge"], found["writer"], found["self_judged"], found["check"]) == (WRITER, WRITER, True, "checked")
    assert found["pin_file"] == "tests/detective/test_x_synth.py" and found["pin_digest"] == hashlib.sha256(b"# pinned\n").hexdigest()
    assert {rid: j["verdict"] for rid, j in found["judged"].items()} == {"r0": "contradicts:covers[0]", "r1": "entailed", "r2": "not_entailed", "r3": "cannot_tell", "r4": "unread", "r5": "outside_domain"}
    assert found["derived"] == [{"call": "age_band(age=12)", "expected": "'child'", "clause": "0 through 12 is 'child'", "provenance": "judge", "witness": records[0]}]
    assert contract._derived_ok(found["derived"])
    every = list(decisions.RECEIVER_DECISIONS)
    assert found["handbacks"] == [
        {"function": "age_band", "ending": "intent:contradicts", "evidence": {"record": records[0], "judged": found["judged"]["r0"], "derived": found["derived"][0]}, "receivers": ["lead", "sol"], "decisions": every},
        {"function": "age_band", "ending": "intent:not_entailed", "evidence": {"record": records[2], "judged": found["judged"]["r2"]}, "receivers": ["contract_author"], "decisions": every},
        {"function": "age_band", "ending": "intent:cannot_tell", "evidence": {"record": records[3], "judged": found["judged"]["r3"]}, "receivers": ["founder"], "decisions": every},
        {"function": "age_band", "ending": "intent:unread", "evidence": {"record": records[4], "judged": found["judged"]["r4"]}, "receivers": ["harness"], "decisions": every},
    ]


def test_a_derived_test_written_from_a_contradiction_renders_as_intent(tmp_path, monkeypatch):
    """The derived test a contradiction proposes is one the contract accepts and renders beside the authored tests, so
    Detective holds the next fill to it until the teacher confirms or rejects it."""
    unit, pin = pinned_unit(tmp_path, [returns("r0", "age_band(age=12)", "'teen'")], monkeypatch)
    built = seated("age-bands.form.json")
    found = junction.run(unit, built, "age_band", pin, WRITER, FakeChat(reply(r0=("contradicts:test_age_band_at_each_edge", "'child'", "assert age_band(12) == 'child'"))))
    contract._find(built, "age_band")[0]["intent_test"]["derived"] = found["derived"]
    status, source = contract.render_tests(built)
    assert status == "ok" and "assert age_band(age=12) == 'child'" in source


def test_a_failed_judge_call_hands_the_function_back_unchecked_and_is_never_reused(tmp_path, monkeypatch):
    """With no verdict there is nothing to pass: the function goes back once, ``intent:unchecked`` with the call's code
    (a machine fault, replayed once by the line), beside the harness's own unread records; nothing is derived, and
    admission makes the check again rather than reuse it."""
    records = [returns("r0", "age_band(age=12)", "'teen'"), {"id": "r1", "unread": "form", "source": "test_file"}]
    unit, pin = pinned_unit(tmp_path, records, monkeypatch)
    found = junction.run(unit, seated("age-bands.form.json"), "age_band", pin, WRITER, FakeChat("not json", "not json"))
    assert found["check"].startswith("call_") and found["derived"] == []
    assert found["judged"] == {"r1": {"verdict": "unread", "expected": None, "clause": None}}
    every = list(decisions.RECEIVER_DECISIONS)
    assert found["handbacks"] == [
        {"function": "age_band", "ending": "intent:unread", "evidence": {"record": records[1], "judged": found["judged"]["r1"]}, "receivers": ["harness"], "decisions": every},
        {"function": "age_band", "ending": "intent:unchecked", "evidence": {"check": found["check"]}, "receivers": ["founder"], "decisions": every},
    ]
    assert not junction.reusable(found, unit)
    assert junction.run(unit, seated("age-bands.form.json"), "age_band", pin, "nowhere")["handbacks"][-1]["evidence"] == {"check": "unknown_model"}


def test_a_billing_input_the_prose_never_describes_is_a_teacher_question_or_outside_the_domain(tmp_path, monkeypatch):
    """Detective pins ``total_cents`` at negative inputs the billing prose never mentions. Read against the intent that
    is ``not_entailed``: a question for the contract author, with nothing derived. Once the teacher declares the domain,
    the same record is outside it: recorded, never asked, never handed back."""
    record = returns("r0", "total_cents(used=-1, included=-1, rate_cents=-1, base_cents=-1)", "-1")
    unit, pin = pinned_unit(tmp_path, [record], monkeypatch)
    built = seated("usage-bill.form.json")
    found = junction.run(unit, built, "total_cents", pin, WRITER, FakeChat(reply(r0="not_entailed")))
    assert [(h["ending"], h["receivers"]) for h in found["handbacks"]] == [("intent:not_entailed", ["contract_author"])] and found["derived"] == []
    contract._find(built, "total_cents")[0]["domain"] = "used >= 0 and included >= 0 and rate_cents >= 0 and base_cents >= 0"
    chat = FakeChat()
    found = junction.run(unit, built, "total_cents", pin, WRITER, chat)
    assert chat.calls == 0 and found["check"] == "nothing_to_check" and found["handbacks"] == []
    assert found["judged"] == {"r0": {"verdict": "outside_domain", "expected": None, "clause": None}}


def test_a_recorded_junction_is_reused_only_while_its_pin_file_is_unchanged(tmp_path, monkeypatch):
    """Admission reuses the loop's verdicts when the pin file's digest is unchanged and the record is consistent about
    who judged: a judge other than the writer, or the writer recorded as self-judged. An edited or missing pin file,
    or a record claiming independence it does not have, is judged again."""
    unit, pin = pinned_unit(tmp_path, [returns("r0", "age_band(age=12)", "'teen'")], monkeypatch)
    found = junction.run(unit, seated("age-bands.form.json"), "age_band", pin, WRITER, FakeChat(reply(r0="entailed")))
    assert junction.reusable(found, unit)
    assert junction.reusable({**found, "judge": "other", "self_judged": False}, unit)
    assert not junction.reusable({**found, "self_judged": False}, unit)  # judged by the writer, recorded as independent
    assert not junction.reusable({**found, "judge": "other", "self_judged": True}, unit)
    assert not junction.reusable({**found, "pin_file": "tests/detective/absent.py"}, unit)
    assert not junction.reusable(None, unit) and not junction.reusable({}, unit)
    (unit / found["pin_file"]).write_text("# pinned, then edited\n")
    assert not junction.reusable(found, unit)


# ── Refusals: the intent may decide a raise as well as a value ───────────────────────────────────────────────────


def raised(rid: str, call: str, name: str, message: str = "") -> dict:
    return {"id": rid, "call": call, "observed": {"raises": name, "message": message}, "mutant_id": "", "category": "VALUE", "source": "detective_store"}


def test_a_contradiction_may_expect_a_refusal_as_raises_and_its_exception():
    """A derived test can state a refusal (``raises:<ExceptionName>``, one identifier) as well as a value, so the judge's
    form accepts both for a contradiction's expected, and the prompt tells the judge which to write. A bare exception
    name, or anything that is neither, is a reply the junction cannot act on."""
    for good in ("raises:ValueError", "raises:ZeroDivisionError", "'child'", "13"):
        assert junction.expected_ok(good), good
    for bad in ("ValueError", "raises:", "raises:Value Error", "raises:a.b", "raises:ValueError()", "child", ""):
        assert not junction.expected_ok(bad), bad
    cite = ["contradicts:covers[2]"]
    given = {"r0": {"verdict": "contradicts:covers[2]", "expected": "raises:ValueError", "clause": "refused with ValueError"}}
    assert junction.verdicts(given, ["r0"], cite) == ("ok", given)
    assert junction.verdicts({"r0": {**given["r0"], "expected": "ValueError"}}, ["r0"], cite) == ("bad_verdict:r0", {})
    assert "raises:<ExceptionName>" in find_cassette("intent-check").template


def test_the_harness_compares_a_refusal_by_the_exception_raised():
    """``raises:<Name>`` agrees with a record that raised exactly that class and disagrees with a returned value or
    another exception: the first is entailed by the judge's own reading, the others stand as contradictions."""
    records = [raised("r0", "age_band(age=-1)", "ValueError", "-1"), raised("r1", "age_band(age=-2)", "TypeError"), returns("r2", "age_band(age=-3)", "'child'")]
    said = {rid: ("contradicts:covers[2]", "raises:ValueError", "A negative age is refused with ValueError") for rid in ("r0", "r1", "r2")}
    code, judged = junction.judge(bands_node(), "age_band", records, WRITER, FakeChat(reply(**said)))
    assert code == "checked" and {rid: j["verdict"] for rid, j in judged.items()} == {"r0": "entailed", "r1": "contradicts:covers[2]", "r2": "contradicts:covers[2]"}


def test_a_negative_age_that_returns_a_band_derives_a_refusal_not_an_unchecked_call(tmp_path, monkeypatch):
    """The bands case: ``age_band(-1)`` returning 'child' where the prose says a negative age is refused with
    ValueError. The judge's reading becomes a derived intent test expecting ``raises:ValueError``, handed back to be
    reissued; the call is checked, never ``intent:unchecked``. The rendered test fails on the returned band and passes
    on the refusal."""
    record = returns("r0", "age_band(age=-1)", "'child'")
    unit, pin = pinned_unit(tmp_path, [record], monkeypatch)
    built = seated("age-bands.form.json")
    chat = FakeChat(reply(r0=("contradicts:covers[2]", "raises:ValueError", "A negative age is refused with ValueError.")))
    found = junction.run(unit, built, "age_band", pin, WRITER, chat)
    assert found["check"] == "checked"
    assert found["derived"] == [{"call": "age_band(age=-1)", "expected": "raises:ValueError", "clause": "A negative age is refused with ValueError.", "provenance": "judge", "witness": record}]
    assert contract._derived_ok(found["derived"])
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


# ── A judge that echoes the record's own shape ───────────────────────────────────────────────────────────────────


def test_an_expected_value_echoed_in_the_records_shape_is_read_as_the_value_it_names(tmp_path, monkeypatch):
    """Measured 2026-11-12 on the live billing line: Qwen3.5 4B, self-judging, answered a correct record with the
    record's own shape as ``expected``. Read literally, that is a dict unequal to 11, and the derived test
    ``assert total_cents(...) == {"returns": "11"}`` reissued correct code until it escalated. Read as the value it
    names, it is 11, the value the call gave: entailed, nothing derived, nothing handed back."""
    record = returns("r2", "total_cents(used=50, included=9, rate_cents=0, base_cents=11)", "11")
    unit, pin = pinned_unit(tmp_path, [record], monkeypatch)
    built = seated("usage-bill.form.json")
    contract._find(built, "total_cents")[0]["domain"] = "used >= 0 and included >= 0 and rate_cents >= 0 and base_cents >= 0"
    echoed = json.dumps({"verdicts": {"r2": {"verdict": "contradicts:test_total_cents", "expected": "{\"returns\": \"11\"}", "clause": "assert total_cents(50, 9, 0, 11) == 11"}}})
    found = junction.run(unit, built, "total_cents", pin, WRITER, FakeChat(echoed))
    assert found["check"] == "checked"
    assert found["judged"] == {"r2": {"verdict": "entailed", "expected": None, "clause": None}}
    assert found["derived"] == [] and found["handbacks"] == []


def test_a_records_shape_is_never_an_expected_value():
    """``{"returns": X}`` names the value X, whether X is a literal's repr (as records store it), a plain string, or
    a value; ``{"raises": <Name>}``, with or without its message, names the refusal. A dict that still speaks of
    ``returns`` or ``raises`` after that is the record's form, not a value, and the reply cannot be acted on."""
    named = {
        '{"returns": "11"}': "11",
        "{'returns': \"'child'\"}": "'child'",
        '{"returns": "child"}': "'child'",
        '{"returns": 11}': "11",
        '{"raises": "ValueError", "message": "-1"}': "raises:ValueError",
        '{"raises": "ValueError"}': "raises:ValueError",
        "'child'": "'child'",
        "raises:ValueError": "raises:ValueError",
        "{'band': 'child'}": "{'band': 'child'}",
    }
    assert {given: junction.outcome_named(given) for given in named} == named
    for unusable in ('{"returns": 1, "type": "int"}', '{"raises": "Value Error"}', '{"raises": 3}'):
        assert not junction.expected_ok(junction.outcome_named(unusable)), unusable
    assert junction.expected_ok("{'band': 'child'}")  # a dict is a value when it is not a record's shape
    cite = ["contradicts:test_total_cents"]
    stray = {"r0": {"verdict": "contradicts:test_total_cents", "expected": '{"returns": 1, "type": "int"}', "clause": "x"}}
    assert junction.verdicts(stray, ["r0"], cite) == ("bad_verdict:r0", {})
