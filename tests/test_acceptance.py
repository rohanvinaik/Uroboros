"""Acceptance (docs/BUILD_SPEC.md, Acceptance): BUILD_SPEC's ten separate checks and one per form verdict, each driven end to end
through cli.main, and each judged on the run record (<out>/record/run.jsonl) and the report, which is what a reader of the record
would use.

Rohan (2026-12-05): "acceptance splits the deterministic derivation check (readings supplied) from live end-to-end rates", and no
new prompt examples during acceptance. So the sources a model would stand behind are supplied, not run: the reader returns the
reading a test hands it, the reviewer confirms, GSE is unread, and the writer is a scripted sequence of replies. Everything else
is the real one: the brief, the checker and the lifting, the operators, the separator planner, the solver, the rival states, the
resolvers, the controller, the renderers, the compiler and graft, the observer (a real sandbox over the written module), the
transition comparator, admission, the record and the report. Detective's standing is not run (--no-detective) except in the
survivor check, where the standing is scripted and the adapter's own classification of its survivors is the real one. The banks
and the instruments behind them (votes, lint, decompose, measure) are silenced, and scripted only in the form-verdict checks, which
are about them: the real banks' verdicts on a scripted writer's text are not what any other check is about.

Each brief is fresh: none is a brief of tests/test_cli.py or of an earlier derivation run."""

import io
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

import ladder_fakes
from uroboros import cli, detective_adapter, detective_banks, gse_reader, model_client, run, writer
from uroboros.checker import Entry
from uroboros.reader import ReaderResult
from uroboros.review import ReviewResult

REPLY = model_client.Reply(code="replied", text="", done_reason="stop", prompt_tokens=None, reply_tokens=None, request={}, error=None)


@dataclass(frozen=True)
class Built:
    code: int
    out: Path
    stdout: str
    requests: tuple[str, ...]

    @property
    def entries(self) -> list[dict]:
        lines = (self.out / "record" / "run.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]

    def of(self, kind: str) -> list[dict]:
        return [entry["payload"] for entry in self.entries if entry["kind"] == kind]

    @property
    def moves(self) -> list[str]:
        return [p["kind"] for p in self.of("move") if "mechanism" not in p and "remeasured" not in p]

    @property
    def report(self) -> dict:
        return json.loads((self.out / "report.json").read_text(encoding="utf-8"))

    @property
    def report_text(self) -> str:
        return (self.out / "report.txt").read_text(encoding="utf-8")

    def delivered(self, module: str) -> str:
        return (self.out / f"{module}.py").read_text(encoding="utf-8")


def reading(sign: str, scope: str, form: str, body: str, when: str | None = None) -> tuple:
    return (sign, scope, form, body, when)


def silent_banks() -> dict[str, Any]:
    return dict(
        votes=lambda *args, **kwargs: (),
        lint_fixable=lambda source, module: frozenset(),
        lint_fix=lambda source, module: None,
        decompose=lambda *args, **kwargs: None,
        measure=lambda bound, source, module, *, timeout: ("within_bound", "supplied"),
    )


def build(tmp_path: Path, *, module: str, brief: str, declarations: str, readings: dict[str, list[tuple]], writes: list[str],
          stdin: str = "", authority: str = "operator", detective: bool = False, **instruments: Any) -> Built:
    """One run of cli.main with only the reader, the reviewer, GSE and the writer supplied. writes is the writer's scripted
    sequence of code blocks, the last repeating; readings maps a sentence to its entries (sign, scope, form, body, when)."""
    (tmp_path / "brief.txt").write_text(brief, encoding="utf-8")
    (tmp_path / "decls.py").write_text(declarations, encoding="utf-8")
    out = tmp_path / "out"
    replies = list(writes)
    requests: list[str] = []

    def propose(brief_, span, *, num_predict, timeout, previous=()):
        found = tuple(Entry(span.id, sign, scope, None, form, body, when) for sign, scope, form, body, when in readings.get(span.text, ()))
        return ReaderResult("reader", "proposed" if found else "abstained", found, REPLY)

    def confirm(brief_, span, obligation, *, num_predict, timeout, gse=None):
        return ReviewResult("reviewer", "confirmed", "supplied", REPLY)

    def dissent(brief_, span, *, num_predict, timeout):
        return ReviewResult("reviewer", "dissent", "supplied", REPLY)  # an abstention is not believed, as before it was checked

    def write(request, slots, *, num_predict, timeout):
        requests.append(request)
        text = replies.pop(0) if len(replies) > 1 else replies[0]
        return writer._extract(model_client.Reply("replied", f"```python\n{text}```", "stop", None, None, {}, None), slots)

    base = cli.real_instruments()
    tools = run.Instruments(**{**base.__dict__, "propose": propose, "review": confirm, "review_abstention": dissent,
                               "write": write,
                               "read_gse": lambda text, *, timeout: gse_reader.GseResult("unread", (), "supplied"),
                               **ladder_fakes.defaults(),
                               **silent_banks(), **instruments})
    argv = ["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module", module,
            "--out", str(out), "--ceiling", "20000", "--authority", authority, "--test-timeout", "5"]
    stdout = io.StringIO()
    code = cli.main(argv if detective else [*argv, "--no-detective"], stdin=io.StringIO(stdin), stdout=stdout, instruments=tools)
    return Built(code, out, stdout.getvalue(), tuple(requests))


def held_by(built: Built, request_index: int = 0) -> dict:
    """The enforcement of the request_index-th sent request: its pytest source and the ids of the tests it holds."""
    return [p for p in built.of("request") if not p.get("repeated")][request_index]["enforcement"]


# 1. A stated site produces a test.

GAP = "def gap(lo: int, hi: int) -> int:\n    return hi - lo\n"


def test_a_stated_site_produces_a_test_that_separates_the_rival_the_brief_refuted(tmp_path):
    brief = "gap returns hi minus lo."
    built = build(tmp_path, module="span", brief=brief, declarations="def gap(lo: int, hi: int) -> int: ...\n",
                  readings={brief: [reading("required", "span.gap", "expr", "result == hi - lo")]}, writes=[GAP])
    assert built.code == 0
    held = held_by(built)
    assert held["tests"] and "span.gap(" in held["pytest_source"]
    seen = {o["test_id"]: o["code"] for o in built.of("observation")}
    assert set(held["tests"]) <= set(seen) and all(seen[t] == "passed" for t in held["tests"])
    call = re.search(r"span\.gap\((-?\d+), (-?\d+)\)", held["pytest_source"])
    assert call is not None
    lo, hi = call.groups()
    assert lo != hi, "the test is at an input where hi - lo and lo - hi differ"
    assert built.report["h0"] > 0 and built.report["l"] == built.report["h0"] and built.report["h_star"] == []
    assert built.report["i_ext"] == [] and "question" not in [e["kind"] for e in built.entries]


# 2. An open site produces a question.

SPREAD_DECLARATIONS = "def spread(n: int) -> int: ...\n"
SPREAD_BRIEF = "Whether spread's result exceeds n is left open."
SPREAD_READINGS = {SPREAD_BRIEF: [reading("open", "arc.spread", "expr", "result > n")]}
SPREAD = "def spread(n: int) -> int:\n    return n + 1\n"


def test_an_open_site_produces_a_question_and_no_request_is_sent_before_it_is_answered(tmp_path):
    built = build(tmp_path, module="arc", brief=SPREAD_BRIEF, declarations=SPREAD_DECLARATIONS, readings=SPREAD_READINGS,
                  writes=[SPREAD], stdin="")
    asked = built.of("question")
    assert len(asked) == 1 and asked[0]["kappa"] > 0 and asked[0]["rival_ids"] and asked[0]["letters"]
    assert "arc.spread(" in asked[0]["text"] and "Which do you want" in asked[0]["text"]
    assert "ask" in built.moves and built.requests == () and built.of("answer") == []
    assert built.code == 1 and built.report["outcome"] == "handed_back" and built.report["i_ext"]
    assert built.report["h_star"]


# 3. A worked example settles only its own history.

LEDGER_DECLARATIONS = ("class Ledger:\n    def post(self, name: str, amount: int) -> None: ...\n"
                       "    def balance(self, name: str) -> int: ...\n")
LEDGER_BRIEF = "After posting 5 to ann on a new Ledger, balance of ann returns 5."
LEDGER_HISTORY = "l = Ledger()\nl.post('ann', 5)\nassert l.balance('ann') == 5"
# right on the example's history and wrong on every other name and amount: the example constrains nothing else
LEDGER_LAST = ("class Ledger:\n    def __init__(self):\n        self.last = 0\n"
               "    def post(self, name: str, amount: int) -> None:\n        self.last = amount\n"
               "    def balance(self, name: str) -> int:\n        return self.last\n")


def test_a_worked_example_settles_only_its_own_history(tmp_path):
    built = build(tmp_path, module="books", brief=LEDGER_BRIEF, declarations=LEDGER_DECLARATIONS,
                  readings={LEDGER_BRIEF: [reading("required", "books.Ledger", "history", LEDGER_HISTORY)]}, writes=[LEDGER_LAST])
    assert built.code == 0
    held = held_by(built)
    assert len(held["tests"]) == 1 and held["pytest_source"].count("def test_") == 1
    assert "'ann', 5" in held["pytest_source"] and "balance('ann')" in held["pytest_source"]
    own = [o for o in built.of("observation") if o["test_id"] in held["tests"]]
    assert {o["test_id"] for o in built.of("observation")} == set(held["tests"]) and all(o["code"] == "passed" for o in own)
    assert built.of("question") == [] and built.report["h_star"] == [] and built.report["l"] == built.report["h0"] > 0
    assert "self.last = amount" in built.delivered("books")


# 4. An unlifted history.

UNLIFTED_DECLARATIONS = ("class Tally:\n    def post(self, name, amount: int) -> None: ...\n"
                         "    def balance(self, name) -> int: ...\n")
UNLIFTED_BRIEF = "After posting 5 to ann on a new Tally, balance of ann returns 5."
UNLIFTED_HISTORY = "t = Tally()\nt.post('ann', 5)\nassert t.balance('ann') == 5"


def test_an_unlifted_history_is_refused_by_name_read_again_and_never_reaches_the_writer(tmp_path):
    built = build(tmp_path, module="tally", brief=UNLIFTED_BRIEF, declarations=UNLIFTED_DECLARATIONS,
                  readings={UNLIFTED_BRIEF: [reading("required", "tally.Tally", "history", UNLIFTED_HISTORY)]}, writes=["x = 1\n"])
    replies = [p for p in built.of("reply") if p["source"] == "reader"]
    assert len(replies) == 2 and all(p["checked"][0][0] == "unlifted" for p in replies)
    assert "the parameter is unannotated, so the literal has no declared role" in replies[0]["checked"][0][1]
    assert [p["warrant"] for p in built.of("move")][1] == [["checker", "unlifted"]]
    assert built.moves == ["read", "read", "ask"] and built.requests == ()
    assert built.code == 1 and "not confirmed within the reading budget" in built.report["reason"]
    assert not any(e["kind"] == "admission" for e in built.entries)


# 5. out_of_scope.

BUMP_DECLARATIONS = "def bump(x: int) -> int: ...\ndef drop(x: int) -> int: ...\n"
BUMP_BRIEF = "bump returns x plus one. Whether drop's result is below x is left open."
BUMP_READINGS = {
    "bump returns x plus one.": [reading("required", "mv.bump", "expr", "result == x + 1")],
    "Whether drop's result is below x is left open.": [reading("open", "mv.drop", "expr", "result < x")],
}
BUMP_BOTH = "def bump(x: int) -> int:\n    return x + 1\n\n\ndef drop(x: int) -> int:\n    return x - 1\n"


@pytest.mark.xfail(strict=True, reason=(
    "not shown: no rival reaches the state out_of_scope through cli.main. run._rival_states asks every rival in the scope unit of "
    "its own target (rival_state.state_of(..., target.scope.unit, ...)), and scope.applies(unit, unit) is always true, so the "
    "report's out_of_scope section is always empty; the state is reachable only by calling rival_state.state_of with another "
    "context (L8, the multi-unit phase)"))
def test_a_rival_whose_target_scope_does_not_apply_is_out_of_scope_and_reported_apart(tmp_path):
    built = build(tmp_path, module="mv", brief=BUMP_BRIEF, declarations=BUMP_DECLARATIONS, readings=BUMP_READINGS,
                  writes=[BUMP_BOTH], stdin="")
    assert built.report["out_of_scope"], "a rival out of its target's scope is reported apart from H*"


# 6. A lost protected obligation rejects a candidate whose raw count rose.

STAGE_DECLARATIONS = "def stage(n: int) -> int: ...\n"
STAGE_BRIEF = ("stage returns 10 when n is 0. stage returns 11 when n is 1. stage returns 12 when n is 2. "
               "stage returns 13 when n is 3.")
STAGE_READINGS = {f"stage returns {10 + k} when n is {k}.": [reading("required", "pts.stage", "expr", f"result == {10 + k}", f"n == {k}")]
                  for k in range(4)}
STAGE_FIRST_TWO = "def stage(n: int) -> int:\n    return {0: 10, 1: 11}.get(n, 0)\n"
STAGE_LAST_THREE = "def stage(n: int) -> int:\n    return {1: 11, 2: 12, 3: 13}.get(n, 0)\n"
STAGE_RIGHT = "def stage(n: int) -> int:\n    return n + 10\n"


def passed_ids(observations: list[dict]) -> set[str]:
    return {o["obligation_id"] for o in observations if o["code"] == "passed"}


def test_a_lost_protected_obligation_rejects_a_candidate_whose_raw_count_rose(tmp_path):
    built = build(tmp_path, module="pts", brief=STAGE_BRIEF, declarations=STAGE_DECLARATIONS, readings=STAGE_READINGS,
                  writes=[STAGE_FIRST_TWO, STAGE_LAST_THREE, STAGE_RIGHT])
    assert built.code == 0
    observed = built.of("observation")
    first, second = observed[0:4], observed[4:8]
    assert passed_ids(first) == {"s1.1", "s2.1"} and passed_ids(second) == {"s2.1", "s3.1", "s4.1"}
    assert len(passed_ids(second)) > len(passed_ids(first)) and "s1.1" not in passed_ids(second)
    kinds = [e["kind"] for e in built.entries]
    between = kinds[kinds.index("admission") + 1:]
    assert between.count("admission") == 1, "only the first and the last candidates were admitted: the one that lost s1.1 was not"
    isolate = [p for p in built.of("move") if p["kind"] == "isolate"][0]
    assert ["comparator", "gained"] in isolate["warrant"] and ["comparator", "lost"] in isolate["warrant"]
    assert built.moves == ["read", "construct", "repair", "isolate", "repair", "deliver"]
    assert "return n + 10" in built.delivered("pts") and "{1: 11, 2: 12, 3: 13}" not in built.delivered("pts")


# 7. A repeated request is detected.

PAIR_DECLARATIONS = "def twice(n: int) -> int: ...\ndef thrice(n: int) -> int: ...\ndef quadruple(n: int) -> int: ...\n"
PAIR_BRIEF = "twice returns n times two. thrice returns n times three. quadruple returns n times four."
PAIR_READINGS = {"twice returns n times two.": [reading("required", "pair.twice", "expr", "result == n * 2")],
                 "thrice returns n times three.": [reading("required", "pair.thrice", "expr", "result == n * 3")],
                 "quadruple returns n times four.": [reading("required", "pair.quadruple", "expr", "result == n * 4")]}


def test_a_request_identical_to_an_earlier_one_with_the_state_unchanged_is_detected_and_not_sent(tmp_path):
    built = build(tmp_path, module="pair", brief=PAIR_BRIEF, declarations=PAIR_DECLARATIONS, readings=PAIR_READINGS,
                  writes=["def twice(:\n"])
    requests = built.of("request")
    repeated = [r for r in requests if r.get("repeated")]
    sent = [r for r in requests if not r.get("repeated")]
    assert repeated and sent and len(built.requests) == len(sent)
    assert repeated[0]["request_digest"] in {r["request_digest"] for r in sent}
    assert repeated[0]["state_digest"] in {r["state_digest"] for r in sent}
    assert built.code == 1 and built.moves[-1] == "hand_back"
    assert "repeated request with nothing new to exclude" in built.report["reason"]


# 8. The consequence of each form verdict.

DOUBLE_DECLARATIONS = "def widen(n: int) -> int: ...\n"
DOUBLE_BRIEF = "widen returns n times four."
DOUBLE_READINGS = {DOUBLE_BRIEF: [reading("required", "form.widen", "expr", "result == n * 4")]}
WIDEN = "def widen(n: int) -> int:\n    return n * 4\n"
WIDEN_RENAMED = "def widen(n: int) -> int:\n    # renamed\n    return n * 4\n"
REGION = ("form", "widen")


def smell(bank: str, family: str):
    return detective_banks.Vote(bank, REGION, "-1", family, "raw", "a smell")


def smelling_until(mark: str, *found):
    def votes(incumbent, candidate, module, *, behaviour_preserved, timeout):
        return () if mark in candidate else tuple(found)

    return votes


def form_build(tmp_path: Path, writes: list[str], **instruments: Any) -> Built:
    return build(tmp_path, module="form", brief=DOUBLE_BRIEF, declarations=DOUBLE_DECLARATIONS, readings=DOUBLE_READINGS,
                 writes=writes, **instruments)


def test_a_constructive_verdict_is_carried_out_as_a_gated_move_within_the_form_budget(tmp_path):
    built = form_build(tmp_path, [WIDEN, WIDEN_RENAMED], votes=smelling_until("# renamed", smell("naming", "rename")))
    assert built.code == 0 and built.moves == ["read", "construct", "form_move", "deliver"]
    move = [p for p in built.of("move") if p["kind"] == "form_move" and "mechanism" not in p][0]
    assert move["warrant"] == [["form_controller", "constructive"]] and move["slots"] == ["form.widen"]
    assert "Move:" in built.requests[1] and "rename" in built.requests[1]
    gated = built.of("observation")[-1]
    assert gated["code"] == "passed" and built.of("admission")[-1]["code"] == "admitted"
    assert "# renamed" in built.delivered("form")
    assert not any(row.startswith("unfinished form move") for row in built.report["residuals"])


def test_a_destructive_verdict_blocks_its_move_family_for_the_region(tmp_path):
    fenced = "# fence: rename\n" + DOUBLE_DECLARATIONS
    built = build(tmp_path, module="form", brief=DOUBLE_BRIEF, declarations=fenced, readings=DOUBLE_READINGS,
                  writes=[WIDEN, WIDEN_RENAMED], votes=smelling_until("# renamed", smell("naming", "rename")))
    # the same smell that was carried out above, under an authored fence against rename: no move, a destructive verdict
    assert built.code == 0 and built.moves == ["read", "construct", "deliver"] and len(built.requests) == 1
    assert "# renamed" not in built.delivered("form")
    assert any(row == "form: rename at form.widen is destructive: declarations line 1: # fence: rename"
               for row in built.report["residuals"])


METHOD_DECLARATIONS = "class Counter:\n    def __init__(self) -> None: ...\n    # fence: rename\n    def step(self, n: int) -> int: ...\n"
METHOD_BRIEF = "step returns n plus one."
METHOD_READINGS = {METHOD_BRIEF: [reading("required", "form.Counter.step", "expr", "result == n + 1")]}
COUNTER = "class Counter:\n    def __init__(self) -> None:\n        pass\n\n    def step(self, n: int) -> int:\n        return n + 1\n"
COUNTER_RENAMED = COUNTER.replace("        return n + 1", "        # renamed\n        return n + 1")
METHOD_REGION = ("form", "Counter", "step")


def test_a_fence_on_a_method_blocks_its_family_for_the_methods_region(tmp_path):
    (tmp_path / "open").mkdir()
    (tmp_path / "fenced").mkdir()
    smell_here = detective_banks.Vote("naming", METHOD_REGION, "-1", "rename", "raw", "a smell")
    smelly = lambda *args, **kwargs: (smell_here,)  # noqa: E731
    open_ = build(tmp_path / "open", module="form", brief=METHOD_BRIEF, readings=METHOD_READINGS,
                  votes=smelling_until("# renamed", smell_here),
                  declarations=METHOD_DECLARATIONS.replace("    # fence: rename\n", ""), writes=[COUNTER, COUNTER_RENAMED])
    assert open_.code == 0 and "form_move" in open_.moves  # without the fence the method's smell is a move, so the regions match
    fenced = build(tmp_path / "fenced", module="form", brief=METHOD_BRIEF, readings=METHOD_READINGS, declarations=METHOD_DECLARATIONS,
                   writes=[COUNTER, COUNTER_RENAMED], votes=smelly)
    assert fenced.code == 0 and fenced.moves == ["read", "construct", "deliver"] and "# renamed" not in fenced.delivered("form")
    assert "form: rename at form.Counter.step is destructive: declarations line 3: # fence: rename" in fenced.report["residuals"]


def test_a_fenced_family_stays_blocked_when_the_region_has_other_verdicts(tmp_path):
    """One region, three verdicts: a constructive extract_function, and rename both smelling and fenced (destructive)."""
    declarations = "# fence: rename\n" + DOUBLE_DECLARATIONS
    votes = lambda *args, **kwargs: (smell("complexity", "extract_function"), smell("cohesion", "extract_function"),  # noqa: E731
                                     smell("naming", "rename"))
    built = build(tmp_path, module="form", brief=DOUBLE_BRIEF, declarations=declarations, readings=DOUBLE_READINGS,
                  writes=[WIDEN, WIDEN_RENAMED], votes=votes)
    assert built.code == 0 and built.moves == ["read", "construct", "form_move", "deliver"]  # unfenced there are two form moves
    assert "# renamed" not in built.delivered("form")
    assert "unfinished form move: form.widen extract_function" in built.report["residuals"]  # the other verdict is still constructive
    assert any(row == "form: rename at form.widen is destructive: declarations line 1: # fence: rename" for row in built.report["residuals"])


def test_an_ambiguous_verdict_does_not_block_delivery_and_is_a_named_residual(tmp_path):
    built = form_build(tmp_path, [WIDEN], votes=smelling_until("never", smell("complexity", "extract_function")))
    assert built.code == 0 and built.moves == ["read", "construct", "deliver"] and len(built.requests) == 1
    assert "form: extract_function at form.widen is ambiguous" in " ".join(built.report["residuals"])
    assert built.delivered("form") == WIDEN


def test_a_silent_verdict_does_nothing(tmp_path):
    built = form_build(tmp_path, [WIDEN])
    assert built.code == 0 and built.moves == ["read", "construct", "deliver"] and len(built.requests) == 1
    assert not any(row.startswith(("form:", "unfinished form move")) for row in built.report["residuals"])
    assert built.delivered("form") == WIDEN


# 9. A teacher answer carries its attribution into the run record.

def test_a_teacher_answer_carries_the_operator_as_its_authority_into_the_record(tmp_path):
    built = build(tmp_path, module="arc", brief=SPREAD_BRIEF, declarations=SPREAD_DECLARATIONS, readings=SPREAD_READINGS,
                  writes=[SPREAD], stdin="A\n" * 8, authority="operator")
    answer = built.of("answer")
    asked = {rival for q in built.of("question") for rival in q["rival_ids"]}
    assert built.code == 0 and answer
    assert all(a["authority"] == "operator" and a["letter"] == "A" and a["rival_ids"] for a in answer)
    assert {rival for a in answer for rival in a["rival_ids"]} <= asked
    assert [e["kind"] for e in built.entries].index("question") < [e["kind"] for e in built.entries].index("answer")


def test_a_teacher_answer_carries_the_person_as_its_authority_when_the_run_was_started_so(tmp_path):
    built = build(tmp_path, module="arc", brief=SPREAD_BRIEF, declarations=SPREAD_DECLARATIONS, readings=SPREAD_READINGS,
                  writes=[SPREAD], stdin="A\n" * 8, authority="person")
    answer = built.of("answer")
    assert built.code == 0 and answer and {a["authority"] for a in answer} == {"person"}


# 10. A surviving mutant with a witness input, resolved as a test, a question or out.

TRIPLE_DECLARATIONS = "def triple(n: int) -> int: ...\n"
TRIPLE_BRIEF = "triple takes only n of zero or more. triple returns n times three when n is above ten."
TRIPLE_READINGS = {
    "triple takes only n of zero or more.": [reading("required", "mult.triple", "expr", "n >= 0")],
    "triple returns n times three when n is above ten.": [reading("required", "mult.triple", "expr", "result == n * 3", "n > 10")],
}
TRIPLE = "def triple(n: int) -> int:\n    return n * 3\n"


def survivors_once(function: tuple[str, ...]):
    """Detective's standing, scripted: three surviving mutants of triple at the first accepted candidate, none after."""
    given: list[int] = []

    def standing(source, module, test_source, functions, *, deadline):
        found = () if given else (
            detective_adapter.Survivor("m_test", "BOUNDARY", "", (20,), "60", "61"),
            detective_adapter.Survivor("m_question", "BOUNDARY", "", (5,), "15", "16"),
            detective_adapter.Survivor("m_out", "BOUNDARY", "", (-4,), "-12", "-11"),
        )
        given.append(1)
        return tuple(detective_adapter.Standing(path, 1 if found and path == function else 0, "gap_or_refusal", (),
                                                found if path == function else (), "") for path in functions)

    return standing


def test_a_surviving_mutant_with_a_witness_is_resolved_as_a_test_a_question_or_out(tmp_path):
    built = build(tmp_path, module="mult", brief=TRIPLE_BRIEF, declarations=TRIPLE_DECLARATIONS, readings=TRIPLE_READINGS,
                  writes=[TRIPLE], stdin="A\n" * 8, detective=True, standing=survivors_once(("mult", "triple")),
                  grounded=detective_adapter.grounded)
    assert built.code == 0
    fates = {p["mutant_id"]: (p["fate"], p["witness"]) for p in built.of("survivor")}
    assert fates["m_test"] == ("grounded_probe", {"n": "20"})
    assert fates["m_question"] == ("question", {"n": "5"})
    assert fates["m_out"] == ("outside_inputs", {"n": "-4"})
    # as a test: an obligation speaks at n = 20, so the witness is enrolled and the incumbent is observed on it
    on_witness = [o for o in built.of("observation") if o["events"] and o["events"][0].get("value") == 60]
    assert on_witness and all(o["code"] == "passed" for o in on_witness)
    # as a question: no obligation speaks at n = 5, so the person is asked, and the answer is attributed
    asked = [q for q in built.of("question") if "mult.triple(n=5)" in q["text"]]
    assert asked and "A: 15" in asked[0]["text"] and "B: 16" in asked[0]["text"]
    chosen = [a for a in built.of("answer") if a["rival_ids"][0].startswith("residual:")]
    assert len(chosen) == 1 and chosen[0]["authority"] == "operator" and chosen[0]["choice"] == "15"
    # out: the precondition n >= 0 is false at n = -4, so the witness is neither a test nor a question
    assert not any("n=-4" in q["text"] for q in built.of("question"))
    assert not any(o["events"] and o["events"][0].get("value") in (-12, -11) for o in built.of("observation"))
    rows = {row[1]: row[4] for row in built.report["survivors"]}
    assert rows == {"m_test": "grounded_probe", "m_question": "question", "m_out": "outside_inputs"}
    assert "mult.triple m_out (BOUNDARY) at n=-4: outside_inputs" in built.report_text
