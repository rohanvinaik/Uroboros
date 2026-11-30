"""Exact worked evidence narrows ordinary receiver roles before review."""

import json

import pytest

from scripts import record_run
from uroboros.harness import (
    build,
    detective,
    local_calls,
    receiver_basis,
    receiver_intake,
    receiver_norms,
    receiver_program,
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


def _run(raw, source, prose, answer):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the ordinary candidate sandbox")
    raw.mkdir()
    (raw / "marker.py").write_text(source)
    (raw / "brief.txt").write_text(prose)
    (raw / "provenance.json").write_text(json.dumps({"argv": ["uroboros", "build", "brief.txt", "--interface", "marker.py"]}))
    sent = []

    def chat(_endpoint, payload, _timeout, _api):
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
            return {"decision": "choose", "choice": "program:1", "lines": [2, 3, 4]}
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
            return {"decision": "choose", "choice": choice, "lines": [4]}
        if "program_choices" in question:
            choice = next(key for key, item in question["program_choices"].items()
                          if item["starting_behavior"] == "There are initially no entries."
                          and "leaves the existing values unchanged" in item["methods"]["known"][0])
            return {"decision": "choose", "choice": choice, "lines": [2, 3, 4]}
        return _review()

    run, sent = _run(tmp_path / "raw", source, prose, answer)
    assert run["outcome"] == "checked_histories", run["residuals"]
    assert len(sent) == 3


def test_claimed_review_counterexample_cannot_change_a_given_outcome(tmp_path):
    def answer(question, number):
        if number == 1:
            return {"decision": "choose", "choice": "program:1", "lines": [2, 3, 4]}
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
    assert run["residuals"][0]["code"] == "receiver_roles:review_open"
    assert len(sent) == 3
    receipt = json.loads((raw / "run" / "receiver_roles.json").read_text())
    assert receipt["review_counterexample"]["standing"] == "unattested"
    assert receipt["review_counterexample"]["given"]["expected"] == {"return": 2}


def test_source_initializer_outside_finite_choices_still_reaches_review(tmp_path):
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
