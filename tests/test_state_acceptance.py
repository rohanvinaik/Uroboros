"""Acceptance of Phase 2M (docs/BUILD_SPEC.md, Acceptance of Phase 2M), written by 2M unit 18: checks 1 to 8 and 10, and the determinism of 9 (c),
through cli.main in the manner of tests/test_contract_acceptance.py. The held-out evaluation and the corpus re-measure (9 a and b) are the lead's
procedure and are not here.

Scripted: the writer, and the confirmer's chat (so the real confirmer parses its reply and checks its quotes); the 4B's readings, its clauses, the
per-span reviewer and the abstention check are scripted to fail the test if called where they should not be. Real: the deterministic reader over
the seed lexicon with the third register, the example compiler, the example check, the restatement, the solver, the partition, the planner, the
state model, the observer, the record and the report. --no-detective.

A check the built system does not satisfy as the spec words it is a strict xfail naming what differs; no module is changed for it."""

import dataclasses
import functools
import io
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest import mock

import pytest

import ladder_fakes
import state_fixtures as f
from test_acceptance import REPLY, Built, silent_banks
from test_contract_acceptance import Calls, Confirmer, confirms, never
from test_two_sign_acceptance import recorded_drive
from uroboros import cli, codes, gse_code, gse_code_lexicon, gse_reader, model_client, report, restatement, run, state, writer
from uroboros import example_check, example_compiler, state_model, state_tests, terms
from uroboros.brief import read_brief
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.review import ReviewResult

THIRD = ("first", "second", "third")
SEED = gse_code_lexicon.seed()
ITEMS_B, ITEMS_A = terms.AtEvent("items", "before"), terms.AtEvent("items", "after")
SLOT, ITEM, RESULT = terms.Role("slot", "str"), terms.Role("item", "int"), terms.Role("result", "int")

DECLARATIONS = """class Cabinet:
    def __init__(self) -> None: ...
    def file(self, slot: str, item: int) -> None: ...
    def discard(self, slot: str) -> None: ...
    def fetch(self, slot: str) -> int: ...
    def tally(self) -> int: ...
    def peek(self, slot: str) -> int: ...
"""
SENTENCES = """A Cabinet holds items under slots.

A Cabinet starts empty.

file stores the item under the slot.

discard removes the slot.

fetch returns the item stored under the slot.

tally does not change anything.
"""
EXAMPLE = """>>> c = Cabinet()
>>> c.file("a", 1)
>>> c.fetch("a")
{}
"""
WRITE = '''class Cabinet:
    def __init__(self) -> None:
        self._items = {}

    def file(self, slot: str, item: int) -> None:
        self.__dict__.setdefault("_items", {})[slot] = item

    def discard(self, slot: str) -> None:
        del self.__dict__.setdefault("_items", {})[slot]

    def fetch(self, slot: str) -> int:
        return self.__dict__.setdefault("_items", {})[slot]

    def tally(self) -> int:
        return len(self.__dict__.setdefault("_items", {}))

    def peek(self, slot: str) -> int:
        return self.__dict__.setdefault("_items", {})[slot]
'''


@dataclass(frozen=True)
class Ran(Built):
    last: Any = None
    calls: Any = None

    @property
    def sources(self) -> set[str]:
        return {entry["payload"].get("source") for entry in self.entries if entry["kind"] == "reply"}


def _walk(tmp_path: Path, *, brief: str, declarations: str, write: str, stdin: str = "", ceiling: int = 300, models: bool = False) -> Ran:
    """One run of cli.main over the seed lexicon with the third register. models=False: no model but the confirmer may be called."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "brief.txt").write_text(brief, encoding="utf-8")
    (tmp_path / "decls.py").write_text(declarations, encoding="utf-8")
    out = tmp_path / "out"
    requests: list[str] = []

    def write_(request, slots, *, num_predict, timeout):
        requests.append(request)
        return writer._extract(model_client.Reply("replied", f"```python\n{write}```", "stop", None, None, {}, None), slots)

    def dissenting(brief_, span, *, num_predict, timeout):
        return ReviewResult("reviewer", "dissent", "supplied", REPLY)

    def abstaining(brief_, span, *, num_predict, timeout, previous=()):
        from uroboros.reader import ReaderResult
        return ReaderResult("reader", "abstained", (), REPLY)

    given: dict[str, Any] = ({"propose": abstaining, "review": never("review"), "review_abstention": dissenting,
                              "clauses": ladder_fakes.unattested_clauses, "confirm": Confirmer(confirms)} if models else
                             {"propose": never("propose"), "review": never("review"), "review_abstention": never("review_abstention"),
                              "clauses": never("clauses"), "confirm": Confirmer(confirms)})
    wrapped = {name: fn if isinstance(fn, Calls) else Calls(fn) for name, fn in given.items()}
    base = cli.real_instruments()
    tools = run.Instruments(**{**base.__dict__, "write": write_, "read_gse": lambda text, *, timeout: gse_reader.GseResult("unread", (), "supplied"),
                               **ladder_fakes.defaults(), "read_code": functools.partial(gse_code.read_span, lexicon=SEED, registers=THIRD),
                               "lexicon": SEED, "registers": THIRD, **silent_banks(), **wrapped})
    argv = ["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module", "cab", "--out", str(out),
            "--ceiling", str(ceiling), "--authority", "operator", "--test-timeout", "5", "--no-detective"]
    stdout = io.StringIO()
    finished: list = []
    with mock.patch.object(run, "drive", recorded_drive(finished)):
        code = cli.main(argv, stdin=io.StringIO(stdin), stdout=stdout, instruments=tools)
    return Ran(code, out, stdout.getvalue(), tuple(requests), finished[-1] if finished else None, wrapped)


def _example(expected: str) -> str:
    return SENTENCES + "\n" + EXAMPLE.format(expected)


@pytest.fixture(scope="module")
def main(tmp_path_factory) -> Ran:
    return _walk(tmp_path_factory.mktemp("main"), brief=_example("1"), declarations=DECLARATIONS, write=WRITE)


def _body(ran: Ran, path: tuple[str, ...]) -> list:
    return [ob.body for ob in ran.last.obligations if ob.scope.unit.path == path and not isinstance(ob, HistoryObligation)]


# 1. A fresh class brief is read with no model.

def test_1_a_fresh_class_brief_is_read_by_the_first_rung_alone_into_an_abstract_value_and_its_effects(main):
    assert main.code == 0
    assert main.sources <= {"code_reader", "writer"}, main.sources  # the confirmer is recorded as a confirmation
    for name in ("propose", "review", "review_abstention", "clauses"):
        assert main.calls[name].calls == []
    (value,) = main.last.brief.abstract
    assert (value.unit, value.status) == (("cab", "Cabinet"), "known")
    assert [(r.name, r.abstract, r.element_sorts) for r in value.roles] == [("items", "map", ("str", "int"))]
    path = ("cab", "Cabinet")
    assert _body(main, path + ("__init__",)) == [f.eq(ITEMS_A, terms.Lit({}))]
    assert _body(main, path + ("file",)) == [f.eq(ITEMS_A, terms.Op("put", (ITEMS_B, SLOT, ITEM)))]
    assert _body(main, path + ("discard",)) == [f.eq(ITEMS_A, terms.Op("delete", (ITEMS_B, SLOT)))]
    assert _body(main, path + ("fetch",)) == [f.eq(RESULT, terms.Op("getitem", (ITEMS_B, SLOT)))]
    assert _body(main, path + ("tally",)) == [f.eq(ITEMS_A, ITEMS_B)]
    text = state.restated(main.last, "cab.Cabinet").text
    assert "holds items, a map from str keys to int values" in text and "the items after the call" in text
    assert "frame:" not in text and "frame_default" not in text


# 2. The frame default is interpolated and named.

def test_2_a_method_with_no_sentence_has_a_default_in_force_and_the_run_ends_on_defaults(main):
    default = "frame:cab.Cabinet.peek:items"
    assert [ob.id for ob in state.defaults_in_force(main.last)].count(default) == 1
    default_ob = next(ob for ob in state.default_obligations(main.last) if ob.id == default)
    assert (default_ob.status, default_ob.provenance.authority, default_ob.provenance.span) == ("interpolated", "frame_default", None)
    text = main.report_text
    assert f"frame default {default}: standing, checked by 0 tests" in text
    assert "floor: " in text and "rest on frame defaults" in text
    assert main.code == 0 and "delivered on defaults" in main.stdout and main.report["outcome"] == "delivered_on_defaults"
    last = json.loads((main.out / "episode" / "episode.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert last["kind"] == "outcome" and "delivered_on_defaults" in json.dumps(last)
    delivered = main.delivered("cab")
    assert all(f"def {name}(" in delivered for name in ("file", "discard", "fetch", "tally", "peek"))
    assert all(ob.provenance.authority != "frame_default" for ob in main.last.obligations)
    assert all(not (e["kind"] == "confirmation" and "frame:" in json.dumps(e["payload"])) for e in main.entries)


# 3. A contradicting example defeats the default.

CLEAR_DECLARATIONS = DECLARATIONS + "    def clear(self) -> None: ...\n"
CLEAR_WRITE = WRITE + '''
    def clear(self) -> None:
        self.__dict__.setdefault("_items", {}).clear()
'''
CLEAR_EXAMPLE = '''>>> c = Cabinet()
>>> c.file("a", 1)
>>> c.clear()
>>> c.fetch("a")
Traceback (most recent call last):
KeyError
'''


@pytest.fixture(scope="module")
def defeated(tmp_path_factory) -> Ran:
    return _walk(tmp_path_factory.mktemp("defeated"), brief=SENTENCES + "\n" + CLEAR_EXAMPLE, declarations=CLEAR_DECLARATIONS, write=CLEAR_WRITE)


def test_3_an_example_that_contradicts_a_default_defeats_it_and_the_unit_is_confirmed(defeated):
    default = "frame:cab.Cabinet.clear:items"
    finding = [c for c in defeated.last.confirmations if c.result.code == "defeats_default"]
    assert finding and default in [d for c in finding for f_ in c.result.reply for d in f_.deciding]
    assert any(c.result.source == "confirmer" and c.result.code == "confirmed" for c in defeated.last.confirmations)
    assert state.suspensions(defeated.last)[0][0] == default and default not in [ob.id for ob in state.defaults_in_force(defeated.last)]
    line = next(line for line in defeated.report_text.splitlines() if f"frame default {default}: suspended by" in line)
    assert "brief line" in line


@pytest.mark.xfail(strict=True, reason="the rivals the operators generate are of obligations; a suspended default is none, so no rival differs at the "
                   "suspended role and no question is asked for it (the run delivers on the other defaults)")
def test_3_the_suspended_role_is_open_and_the_run_asks_the_question_with_the_derived_history(defeated):
    asked = defeated.of("question")
    assert asked and "obj.clear(" in asked[0]["text"]


# 4. A history example is decided by the model.

def test_4_the_example_is_consistent_with_no_not_decidable(main):
    assert "not decidable" not in main.report_text
    assert not [c for c in main.last.confirmations if c.result.code in ("not_decidable", "contradicts_example")]


@pytest.fixture(scope="module")
def altered(tmp_path_factory) -> Ran:
    return _walk(tmp_path_factory.mktemp("altered"), brief=_example("2"), declarations=DECLARATIONS, write=WRITE, models=True)


def test_4_the_example_altered_to_expect_another_result_contradicts_the_readings_and_names_its_lines(altered):
    held = [c for c in altered.last.confirmations if c.result.code == "contradicts_example"]
    assert held and held[0].spans
    detail = held[0].result.reason
    assert "contradicts the example at brief line" in detail
    assert any(e["kind"] == "reply" and e["payload"].get("source") in ("clauses", "reader") for e in altered.entries)  # one rung down


# 5. The partition reports per-state regions.

def test_5_the_record_holds_a_region_per_reachable_state_and_arguments_with_what_it_rests_on(main):
    regions = [r for r in main.last.partition.regions if r.probe.kind == "state" and r.probe.unit[:2] == ("cab", "Cabinet")]
    assert regions and {r.probe.unit[-1] for r in regions} >= {"__init__", "file", "discard", "fetch", "tally"}
    states = {json.dumps(dict(r.probe.assignment).get("items@before"), sort_keys=True, default=repr) for r in regions}
    assert len(states) > 1 and any(r.rests_on for r in regions)
    assert "two-sign regions of cab.Cabinet.file:" in main.report_text and "floor: " in main.report_text


def test_5_the_bounded_count_includes_the_states_the_ceiling_cut(main):
    from uroboros.budget import Ceiling
    cut = dataclasses.replace(main.last, ceiling=Ceiling(40, "flag"))
    made = report.report(cut, report.DELIVERED_ON_DEFAULTS, "")
    assert made.bounded_states and made.bounded_states[0][0] == "cab.Cabinet"
    assert "bounded: cab.Cabinet:" in report.render(made) and "cut by the ceiling" in report.render(made)
    assert not report.report(main.last, report.DELIVERED_ON_DEFAULTS, "").bounded_states  # the run's own ceiling cut nothing


# 6. A teacher's answer against a lifted example is a repair question.

def test_6_an_answer_that_contradicts_a_lifted_step_is_a_collision_asked_as_a_repair_question(main):
    from uroboros import op_repair, partition, questions, resolvers, rival_state, rivals, separators
    brief = main.last.brief
    examples = tuple(ob for item in example_compiler.compile_all(brief) for ob in item.obligations)
    known = tuple(ob for ob in main.last.obligations if ob.status == "known" and isinstance(ob, Obligation))
    (lifted,) = example_check.lift(examples, brief, known, 300)
    answer = dataclasses.replace(lifted, id="answer.1", body=f.eq(RESULT, terms.Lit(2)), provenance=Provenance("operator", None), status="known")
    held = known + (lifted, answer)
    generated = rivals.generate(held, brief)
    plan = separators.plan(held, generated, brief, 300)
    states = rival_state.states(plan, generated, held, separators.Unit("method", lifted.scope.unit.path))
    outcomes = separators.outcomes_at(held, generated, brief, 300)
    split = partition.partition(outcomes, plan, resolvers.resolve(states))
    assert split.collisions and {lifted.id, "answer.1"} <= set(split.collisions[0].ids)
    assert lifted.provenance.span is not None and lifted.id.startswith("x1.")


@pytest.mark.xfail(strict=True, reason="op_repair.collision_region builds a repair only where the other premises' claims read the inputs alone; a "
                   "lifted step's applicability reads before.<role>, so the collision at a state has no repair rival and no repair question")
def test_6_the_collision_is_asked_as_the_repair_question_naming_the_example(main):
    from uroboros import op_repair, partition, questions, resolvers, rival_state, rivals, separators
    brief = main.last.brief
    examples = tuple(ob for item in example_compiler.compile_all(brief) for ob in item.obligations)
    known = tuple(ob for ob in main.last.obligations if ob.status == "known" and isinstance(ob, Obligation))
    (lifted,) = example_check.lift(examples, brief, known, 300)
    answer = dataclasses.replace(lifted, id="answer.1", body=f.eq(RESULT, terms.Lit(2)), provenance=Provenance("operator", None), status="known")
    held = known + (lifted, answer)
    generated = rivals.generate(held, brief)
    plan = separators.plan(held, generated, brief, 300)
    states = rival_state.states(plan, generated, held, separators.Unit("method", lifted.scope.unit.path))
    split = partition.partition(separators.outcomes_at(held, generated, brief, 300), plan, resolvers.resolve(states))
    repairs = op_repair.repair_rivals(held, split.collisions, brief, 300)
    assert repairs and lifted.id in questions.render(questions.repair_question(repairs[0], brief, held))


# 7. Changing the contract changes what is derived, tested and repaired.

SET_DECLARATIONS = """class Bag:
    members: set[int]
    def include(self, item: int) -> None: ...
    def remove(self, item: int) -> None: ...
    def size(self) -> int: ...
"""
BAG = "include adds the item.\n\nremove {verb} the item.\n\nsize returns the number of members.\n\nA Bag starts empty.\n"


def _bag(verb: str):
    brief = read_brief(BAG.format(verb=verb), "cab", SET_DECLARATIONS)
    readings = {span.id: gse_code.read_span(brief, span, SEED, registers=THIRD) for span in brief.spans}
    return brief, readings


def test_7_one_verb_changes_the_obligation_the_restatement_and_the_derived_history_in_that_clause_only():
    from uroboros.operators import Generated, Rival
    one, ones = _bag("removes")
    two, twos = _bag("adds")
    assert ones["s1"].obligations[0].body == twos["s1"].obligations[0].body and ones["s3"].obligations[0].body == twos["s3"].obligations[0].body
    before = terms.AtEvent("members", "before")
    item = terms.Role("item", "int")
    assert ones["s2"].obligations[0].body == f.eq(terms.AtEvent("members", "after"), terms.Op("delete", (before, item)))
    assert twos["s2"].obligations[0].body == f.eq(terms.AtEvent("members", "after"), terms.Op("adjoin", (before, item)))

    def settle(brief, readings):
        obs = tuple(dataclasses.replace(ob, status="known") for r in readings.values() for ob in r.obligations)
        text = restatement.restate("cab.Bag", obs, brief, brief.abstract).text
        return text, obs

    text_one, obs_one = settle(one, ones)
    text_two, obs_two = settle(two, twos)
    differing = [(a, b) for a, b in zip(text_one.splitlines(), text_two.splitlines()) if a != b]
    assert len(differing) == 1 and "remove" in differing[0][0] + differing[0][1]
    path = ("cab", "Bag")
    stays = f.ob("S0", path, "remove", f.eq(terms.AtEvent("members", "after"), before))

    def derived(brief, obs):
        rival = dataclasses.replace(obs[1], id="r~1", body=f.eq(terms.AtEvent("members", "after"), before))
        entry = Generated("generated", "hand", obs[1].id, Rival("r1", "hand", "t", obs[1].id, "body", rival, (), "stores nothing"), "by hand")
        probe = state_model.reachable(brief, obs, path, 200)
        node = next(n for n in probe.nodes if dict(n.state)["members"] == {0})
        from uroboros.separators import Probe
        call = Probe(path + ("remove",), (("item", 0), ("members@before", {0})), "state", ("e1", "e2"))
        return state_tests.derive(brief, obs, path, call, (entry,), 200), node

    del stays
    brief_one = dataclasses.replace(one, abstract=tuple(dataclasses.replace(v, status="known") for v in one.abstract))
    d_one, _ = derived(brief_one, obs_one)
    d_two, _ = derived(dataclasses.replace(two, abstract=brief_one.abstract), obs_two)
    assert d_one.history_obligation.history != d_two.history_obligation.history


# 8. An effect no observer reads is named.

LOG_DECLARATIONS = """class Ledger:
    entries: list[int]
    trail: list[int]
    def add(self, x: int) -> None: ...
    def count(self) -> int: ...
"""
LOG_BRIEF = """A Ledger starts empty.

add appends the x to the entries.

add appends the x to the trail.

count returns the number of entries.
"""
LOG_WRITE = '''class Ledger:
    def __init__(self) -> None:
        self._entries = []
        self._trail = []

    def add(self, x: int) -> None:
        self.__dict__.setdefault("_entries", []).append(x)
        self.__dict__.setdefault("_trail", []).append(x)

    def count(self) -> int:
        return len(self.__dict__.setdefault("_entries", []))
'''


@pytest.fixture(scope="module")
def unobserved(tmp_path_factory) -> Ran:
    return _walk(tmp_path_factory.mktemp("unobserved"), brief=LOG_BRIEF, declarations=LOG_DECLARATIONS, write=LOG_WRITE)


def test_8_an_effect_no_method_reads_is_named_unobserved_and_blocks_a_delivery_that_would_rest_on_it(unobserved):
    assert state.unobserved(unobserved.last) == (("add", "trail"),)
    assert "unobserved: add changes trail; no observer method reads it" in unobserved.report_text
    assert unobserved.code == 1 and "unobserved: add changes trail" in unobserved.report["reason"]


def test_8_no_derived_test_separates_a_rival_of_that_effect(unobserved):
    brief = dataclasses.replace(unobserved.last.brief)
    known = tuple(ob for ob in unobserved.last.obligations if ob.status == "known")
    trail = next(ob for ob in known if ob.scope.unit.path[-1] == "add" and ("trail", "after") in terms.at_events(ob.body))
    rival = dataclasses.replace(trail, id="t~1", body=f.eq(terms.AtEvent("trail", "after"), terms.AtEvent("trail", "before")))
    from uroboros.operators import Generated, Rival
    from uroboros.separators import Probe
    entry = Generated("generated", "hand", trail.id, Rival("r1", "hand", "t", trail.id, "body", rival, (), "stores nothing"), "by hand")
    probe = Probe(("cab", "Ledger", "add"), (("x", 0), ("entries@before", []), ("trail@before", [])), "state", ("e1",))
    derived = state_tests.derive(brief, known, ("cab", "Ledger"), probe, (entry,), 300)
    assert derived.unobserved == ("r1",)


# 9 (c). Determinism of the defaults, the model and the derived tests.

def test_9c_the_defaults_the_model_and_the_derived_tests_are_deterministic():
    brief = f.store_brief()
    one = state_tests.derive(brief, f.NAMED, f.STORE, __import__("uroboros.separators", fromlist=["Probe"]).Probe(
        f.STORE + ("put",), (("key", "a"), ("value", 1), ("values@before", {})), "state", ("e1",)), (), 150)
    two = state_tests.derive(brief, f.NAMED, f.STORE, one.probe.__class__(f.STORE + ("put",), (("key", "a"), ("value", 1), ("values@before", {})),
                                                                      "state", ("e1",)), (), 150)
    assert one == two
    premises = f.premises(brief, *f.NAMED)
    assert state_model.reachable(brief, premises, f.STORE, 100) == state_model.reachable(brief, premises, f.STORE, 100)
    assert f.premises(brief, *f.NAMED) == f.premises(brief, *reversed(f.NAMED))[: len(f.NAMED)][::-1] + f.premises(brief, *f.NAMED)[len(f.NAMED):]


# 10. Nothing downstream changes.

def test_10_the_code_table_count_is_133():
    assert len(codes.TABLE) == 133
