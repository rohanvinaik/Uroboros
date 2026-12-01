"""Exact worked evidence narrows ordinary receiver roles before review."""

import json
import runpy

import pytest

from scripts import record_run
from uroboros.harness import (
    build,
    detective,
    local_calls,
    model,
    receiver_basis,
    receiver_intake,
    receiver_norms,
    receiver_program,
    receiver_roles,
    receiver_source,
    state_contract,
)

SOURCE = """\
class Marker:
    def __init__(self): pass
    def move(self, amount: int) -> int: raise NotImplementedError
    def where(self) -> int: raise NotImplementedError
"""
PROSE = """\
Requirements:
The marker begins at position two.
move(amount) adds amount and returns the position before the move.
where() reports the stored position without changing it.
Worked example:
move(3) returns 2
where() returns 5
move(-1) returns 5
where() returns 4
"""


def _op(name, **fields):
    return {"op": name, **fields}


def _branch(line, effect, value):
    return {"when": _op("always"), "effect": effect, "outcome": _op("return", value=value), "lines": [line]}


def _program(state, operations):
    return {"decision": "program", "state": state, "operations": operations, "non_normative": [], "open": []}


def _marker(output):
    return _program(
        {"kind": "scalar", "sort": "int", "initial": 2, "lines": [2]},
        {"move": [_branch(3, _op("assign", value=_op("add", arg="amount")), _op(output))],
         "where": [_branch(4, _op("identity"), _op("current"))]},
    )


def _run(raw, source, prose, answer, *, writer=None):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the ordinary candidate sandbox")
    raw.mkdir()
    (raw / "marker.py").write_text(source)
    (raw / "brief.txt").write_text(prose)
    (raw / "provenance.json").write_text(json.dumps({"argv": ["uroboros", "build", "brief.txt", "--interface", "marker.py"]}))
    sent = []

    def chat(_endpoint, payload, _timeout, _api):
        if writer is not None and "answer" not in payload.get("format", {}).get("properties", {}):
            return writer(payload)
        question = json.loads(payload["messages"][-1]["content"])
        sent.append(question)
        return json.dumps({"answer": answer(question, len(sent))}), {}

    run = build.build({"path": "marker.py", "prose": prose, "interface": {
        "source": source, "starter": source, "module": None,
    }}, raw / "run", "qwen3.5-4b", chat=chat, interface_attempts=1)
    return run, sent


def _review():
    return {"decision": "confirm", "reason": "The admitted branch matches the cited source."}


def test_first_source_choice_uses_an_independent_basis_and_archives_it(tmp_path):
    def answer(question, number):
        if number == 1:
            assert "literal_histories" not in question
            reading, = question["program_choices"]["program:1"]["methods"]["move"]
            assert "adds amount to the running value" in reading and "the value before this call" in reading
            return {"decision": "choose", "choice": "program:1"}
        assert all(row["standing"] == "consistent" for row in question["compiled_intake"])
        return _review()

    raw = tmp_path / "raw"
    run, sent = _run(raw, SOURCE, PROSE, answer)
    assert run["outcome"] == "checked_histories", run["residuals"]
    assert len(sent) == 2 and run["compiled_programs"][0]["selected"]
    out = raw / "run"
    case = tmp_path / "case.json"
    case.write_text(json.dumps({
        "project_id": "intake", "family_id": "register", "run_id": "formerly-refuted",
        "split": "development", "mode": "scripted", "entrypoint": "build",
        "inputs": ["brief.txt", "marker.py"], "provenance": "provenance.json", "execution_roots": ["run"],
    }))
    record = record_run.pack(raw, case, tmp_path / "record")
    assert record_run.verify(tmp_path / "record") == record
    path = out / "receiver_roles.json"
    original = path.read_text()
    receipt = json.loads(original)
    receipt["basis_intake"]["basis"] = "unrelated context"
    path.write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="keyed grounding"):
        record_run.pack(raw, case, tmp_path / "forged")


def test_bad_draft_at_multiple_sites_does_not_seed_the_public_basis():
    signatures = {"__init__": "def __init__(self):", "move": "def move(self, amount: int) -> int:",
                  "where": "def where(self) -> int:"}
    catalog = receiver_norms.catalog(PROSE, signatures)
    histories = state_contract.derive(PROSE, signatures, norm_lines=catalog["excluded"])["histories"]
    bad = _marker("current")
    bad["operations"]["move"][0]["lines"] = [4]
    bad["operations"]["where"][0]["outcome"]["value"] = _op("literal", value=True)
    bad["state"]["initial"] = "amount"
    unusable = receiver_intake.analyze(bad, catalog, signatures, histories)
    assert unusable["draft"][0]["standing"] == "inadmissible" and not unusable["candidates"]
    basis = receiver_basis.reconsider(catalog, signatures, histories)
    assert [candidate["proposal"] for candidate in basis["candidates"].values()] == [_marker("previous")]


@pytest.mark.parametrize(("bind", "check", "sort", "first", "second"), [
    ("enroll", "listed", "str", "sun", "moon"),
    ("claim", "has", "int", -3, 8),
])
def test_independent_search_reaches_both_duplicate_and_new_entry(bind, check, sort, first, second):
    signatures = {"__init__": "def __init__(self):", bind: f"def {bind}(self, key: {sort}) -> bool:",
                  check: f"def {check}(self, key: {sort}) -> bool:"}
    prose = f"""\
Requirements:
The registrar starts empty.
{bind}(key) remembers a new key and returns True. A duplicate returns False without changing the registrar.
{check}(key) returns whether that key is registered.
Worked example:
{check}({first!r}) returns False
{bind}({first!r}) returns True
{check}({first!r}) returns True
{check}({second!r}) returns False
{bind}({first!r}) returns False
{bind}({second!r}) returns True
{check}({first!r}) returns True
"""
    catalog = receiver_norms.catalog(prose, signatures)
    histories = state_contract.derive(prose, signatures, norm_lines=catalog["excluded"])["histories"]
    basis = receiver_basis.reconsider(catalog, signatures, histories)
    assert 0 < basis["work"] <= 9000
    expected = _program({"kind": "keyed", "sort": "null", "key_sort": sort, "lines": [2]}, {
        bind: [{**_branch(3, _op("identity"), _op("literal", value=False)), "when": _op("present", arg="key")},
               _branch(3, _op("store", key="key", value=_op("literal", value=None)), _op("literal", value=True))],
        check: [_branch(4, _op("identity"), _op("member", arg="key"))],
    })
    assert expected in [candidate["proposal"] for candidate in basis["candidates"].values()]


def test_cross_family_question_is_about_grounded_public_prefix(tmp_path):
    source = """\
class Tags:
    def __init__(self): pass
    def mark(self, label: str) -> bool: raise NotImplementedError
    def known(self, label: str) -> bool: raise NotImplementedError
"""
    prose = """\
Requirements:
The register starts with no labels known.
mark(label) remembers that label and returns True.
known(label) tests for that particular label without changing anything.
Worked example:
mark("a") returns True
known("a") returns True
"""
    def answer(question, number):
        if number == 1:
            public = question["public_question"]
            assert public["prefix"] and public["prefix"][0]["method"] == "mark"
            assert public["call"] == {"method": "known", "args": ["b"]}
            choice = next(key for key, value in public["choices"].items() if value == {"return": False})
            return {"decision": "choose", "choice": choice}
        if "program_choices" in question:
            choice = next(key for key, item in question["program_choices"].items()
                          if item["starting_behavior"] == "There are initially no entries."
                          and "leaves the existing values unchanged" in item["methods"]["known"][0])
            return {"decision": "choose", "choice": choice}
        return _review()

    run, sent = _run(tmp_path / "raw", source, prose, answer)
    assert run["outcome"] == "checked_histories", run["residuals"]
    assert len(sent) == 3


def test_claimed_review_counterexample_cannot_change_a_given_outcome(tmp_path):
    def answer(question, number):
        if number == 1:
            return {"decision": "choose", "choice": "program:1"}
        if number == 3:
            assert question["previous_review"]["counterexample"]["given"]["expected"] == {"return": 2}
            return {"decision": "dissent", "reason": "The source reading remains unresolved."}
        return {"decision": "dissent", "reason": "The example must give a different number.",
                "example": {"row": "history:0:0", "expected": {"return": 8}}}

    raw = tmp_path / "raw"
    source = """\
class Marker:
    def __init__(self): self.value = 2
    def move(self, amount: int) -> int:
        prior = self.value
        self.value += amount
        return prior
    def where(self) -> int: return self.value
"""
    run, sent = _run(raw, source, PROSE, answer)
    assert run["outcome"] == "checked_histories"
    assert run["receiver_unmeasured"][0]["code"] == "receiver_roles:review_open"
    assert len(sent) == 3
    receipt = json.loads((raw / "run" / "receiver_roles.json").read_text())
    assert receipt["review_counterexample"]["standing"] == "unattested"
    assert receipt["review_counterexample"]["given"]["expected"] == {"return": 2}


@pytest.mark.usefixtures("archived_v6_receiver_wire")
def test_recorded_author_can_supply_initializer_outside_finite_choices(tmp_path):
    source = """\
class Pointer:
    def __init__(self): pass
    def relocate(self, position: int) -> None: raise NotImplementedError
    def where(self) -> int: raise NotImplementedError
"""
    prose = """\
Requirements:
The pointer starts at 17.
relocate(position) stores the supplied position and returns None.
where() returns the current position without changing it.
Worked example:
relocate(99) returns None
where() returns 99
"""

    def answer(question, number):
        if number == 1:
            assert question["public_question"]["call"]["method"] == "where"
            return {"decision": "outside", "reason": "The construction clause gives 17."}
        if number == 2:
            assert question["literal_histories"]
            return _program({"kind": "scalar", "sort": "int", "initial": 17, "lines": [2]}, {
                "relocate": [_branch(3, _op("assign", value=_op("arg", arg="position")), _op("literal", value=None))],
                "where": [_branch(4, _op("identity"), _op("current"))],
            })
        return _review()

    raw = tmp_path / "raw"
    result, sent = _run(raw, source, prose, answer)
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert len(sent) == 3
    plan = json.loads((raw / "run" / "receiver_roles.json").read_text())
    assert plan["proposal"]["state"]["initial"] == 17


def test_given_initial_value_survives_an_unanswered_public_inquiry(tmp_path):
    source = """\
class Pointer:
    def __init__(self): self.value = 17
    def relocate(self, position: int) -> None: self.value = position
    def where(self) -> int: return self.value
"""
    prose = """\
The pointer starts at 17 and can be reset to a specified position.
Worked example:
where() returns 17
relocate(99) returns None
where() returns 99
"""
    def no_reading(question, _number):
        assert "history" in question and "literal_histories" not in question
        raise model.TransportError("the optional public inquiry has no answer")

    result, sent = _run(tmp_path / "raw", source, prose, no_reading)
    assert result["outcome"] == "checked_histories" and len(sent) == 1
    assert result["observations_passed"] == 3


def test_formal_spelling_is_not_a_guard_literal_without_a_source_token():
    signatures = {"__init__": "def __init__(self):", "match": "def match(self, label: str) -> bool:"}
    prose = 'Requirements:\nInitialize a flag to False.\nmatch(label) tests the given label.\n'
    program = _program({"kind": "scalar", "sort": "bool", "initial": False, "lines": [2]}, {
        "match": [{**_branch(3, _op("identity"), _op("literal", value=True)),
                   "when": _op("equal", arg="label", value="label")},
                  _branch(3, _op("identity"), _op("literal", value=False))],
    })
    assert not local_calls.matches(program, receiver_program.form(receiver_norms.catalog(prose, signatures), signatures,
                                                                   sourced_guards=True))
    quoted = prose.replace("the given label", "whether the argument equals 'label'")
    assert local_calls.matches(program, receiver_program.form(receiver_norms.catalog(quoted, signatures), signatures,
                                                               sourced_guards=True))


def test_whole_clause_links_exact_formals_with_shared_scope():
    signatures = {"__init__": "def __init__(self):", "add": "def add(self, tag: str) -> bool:",
                  "listed": "def listed(self, tag: str) -> bool:"}
    assert receiver_source.references(
        "If `listed(tag=tag)` is false, call `book.add(tag)`; ignore `misadd(tag)`, `listed(label)` and `add('tag')`.",
        signatures,
    ) == {"listed": ["tag"], "add": ["tag"]}
    prose = "A new register is empty.\nIf `listed(tag)` is false, `add(tag)` records it.\nThis is illustrative context.\n"
    catalog = receiver_norms.catalog(prose, signatures, whole_clauses=True)
    sites = receiver_source.sites(catalog, signatures, ("add", "listed"))
    assert sites["linked"] == {"__init__": [1], "add": [2], "listed": [2]}
    assert sites["shared"] == [2] and sites["contextual"] == [3]


def test_rare_guard_asks_about_later_state_from_same_licensed_prefix():
    signatures = {"__init__": "def __init__(self):", "revise": "def revise(self, count: int) -> None:",
                  "total": "def total(self) -> int:"}
    prose = """\
Requirements:
Start at zero.
revise(count) stores a positive integer and returns None. For count less than one, raise ValueError and preserve the prior total.
total() returns the current total.
Worked example:
total() returns 0
revise(9) returns None
total() returns 9
revise(3) returns None
total() returns 3
"""
    catalog = receiver_norms.catalog(prose, signatures, whole_clauses=True)
    histories = state_contract.derive(prose, signatures, norm_lines=catalog["excluded"])["histories"]
    basis = receiver_basis.reconsider(catalog, signatures, histories)
    assert basis["latent_sites"] and all("raises" not in step["expect"] for step in histories[0]["steps"])
    public = basis["question"]
    assert public["call"] == {"method": "revise", "args": [0]}
    assert public["prefix"][-1]["args"] == [9]
    rejected = next(key for key, item in public["choices"].items() if item["expected"] == {"raises": "ValueError"})
    refinement = public["refinements"][rejected]
    assert refinement["dependent_prefix"] and refinement["call"]["method"] == "total"
    assert {item["expected"]["return"] for item in refinement["choices"].values()} == {0, 9}
    sent = []

    def read(question, _form):
        sent.append(question)
        if len(sent) == 1:
            return {"decision": "outside", "reason": "Give the exact language for the invalid case."}
        if len(sent) == 2:
            return {"decision": "correct", "expected": {"raises": "ValueError"}, "line": 3}
        if len(sent) == 3:
            choices = question["public_question"]["choices"]
            choice = next(key for key, item in choices.items() if item == {"return": 9})
            return {"decision": "choose", "choice": choice, "lines": [3]}
        return {"decision": "choose", "choice": next(iter(question["program_choices"])), "lines": [2, 3, 4]}

    candidate = receiver_roles._basis_pick(prose, signatures, catalog, basis, read, histories)
    assert candidate["operations"]["revise"][0]["effect"] == {"op": "identity"}
    assert len(sent) in {3, 4}
    assert sent[2]["public_question"]["candidate_agreement"]
    assert receiver_roles._basis_pick(prose, signatures, catalog, basis, lambda *_: {
        "decision": "open", "reason": "The source does not decide this result.",
    }, histories) is None


@pytest.mark.parametrize(("reported", "answer_value"), [("previous", 3), ("resulting", 4)])
def test_plain_brief_grounds_unexercised_public_return(reported, answer_value, tmp_path, python_receiver_reply):
    source = """\
class Gauge:
    def __init__(self): self.value = 0
    def load(self, amount: int) -> None: self.value = amount
    def read(self) -> int: return self.value
    def advance(self) -> int: return -20
"""
    prose = f"""\
The gauge starts at 0.
Supplying an amount replaces the stored value and returns None.
Reading the gauge reports the stored value without modifying it.
Advancing adds 1 to the stored value and returns the {reported} value.
Worked example:
load(7) returns None
read() returns 7
load(3) returns None
read() returns 3
"""
    scope = {"R2": "load", "R3": "read", "R4": "advance"}

    def answer(question, _number):
        if "effects" in question:
            return {"effect": next(name for name, text in question["effects"].items() if "plus 1" in text)}
        if "probe" in question.get("history", {}):
            return {"answers": {name: {"return": answer_value if row["call"]["method"] == "advance" else 4}
                                for name, row in question["history"]["probe"].items()}}
        if "test" in question.get("history", {}):
            return _review()
        if "literal_histories" in question:
            effect = _op("assign", value=_op("add", value=1))
            return _program({"kind": "scalar", "sort": "int", "initial": 0, "lines": [1]}, {
                "load": [_branch(2, _op("assign", value=_op("arg", arg="amount")), _op("literal", value=None))],
                "read": [_branch(3, _op("identity"), _op("current"))],
                "advance": [_branch(4, effect, _op("previous" if reported == "previous" else "current"))],
            })
        if "requirement" in question:
            assert "declarations" not in question
            return {"decision": "bind", "operations": [scope[question["requirement"]["id"]]]}
        if "public_question" in question:
            public = question["public_question"]
            assert "source_sites" not in question
            expected = answer_value if public["call"]["method"] == "advance" else 4
            choice = next(key for key, value in public["choices"].items() if value == {"return": expected})
            return {"decision": "choose", "choice": choice}
        if "program_choices" in question:
            choice = next(key for key, reading in question["program_choices"].items() if "starting value is 0" in reading["starting_behavior"]
                          and "adds 1" in reading["methods"]["advance"][0])
            return {"decision": "choose", "choice": choice}
        assert "customer_requirements" in question
        return _review()

    raw = tmp_path / "raw"
    def writer(payload):
        value = "previous" if reported == "previous" else "self.value"
        return python_receiver_reply(
            f"def advance(self) -> int:\n    previous = self.value\n    self.value += 1\n    return {value}", payload,
        )

    result, sent = _run(raw, source, prose, answer, writer=writer)
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert "customer_request" in sent[0] and "history" in sent[0] and "requirement" not in sent[0]
    receipt = json.loads((raw / "run" / "receiver_roles.json").read_text())
    assert receipt["public_history"]["code"] == "receiver_history:ready"
    assert "public_survivors" in receipt and "public_completion" not in receipt
    contract = json.loads((raw / "run" / "receiver_contract.json").read_text())
    assert contract["method_disposition"] == {"load": "given", "read": "given", "advance": "grounded"}
    gauge = runpy.run_path(result["selected"])["Gauge"]()
    gauge.load(5)
    assert (gauge.advance(), gauge.read()) == (5 if reported == "previous" else 6, 6)


def test_different_typed_outcomes_exclude_only_the_tested_scalar_shape():
    signatures = {"__init__": "def __init__(self):", "read": "def read(self, key: str) -> int:"}
    prose = "Requirements:\nInitially use a register.\nread(key) answers for a key.\n"
    catalog = receiver_norms.catalog(prose, signatures)
    original = [
        {"steps": [{"method": "read", "args": ["a"], "expect": {"return": 1}}]},
        {"steps": [{"method": "read", "args": ["b"], "expect": {"return": 2}}]},
    ]
    semantics = state_contract.derive(prose, signatures, original, norm_lines=catalog["excluded"], allow_single=True)
    premise = receiver_intake.evidence(signatures, semantics["histories"])
    association, = premise["different_arguments"]
    assert association["earlier"]["return"] == 1 and association["later"]["return"] == 2
