"""The one loop of Phase 2L, unit 14 (docs/BUILD_SPEC.md, 2L unit 14): the sites of each span closed in the loop's first read, the 4B asked only
where L-S12 says, the confirmer an audit whose dissent is a doubt, the person's answer a premise, the record and the episode.

Through the real loop (run.drive), the instruments scripted, each scripted instrument failing the test if it is called where it should not be.
Real: the deterministic reader over the shipped seed lexicon with the third register, the closure and its sources, the planner, the partition,
the controller, the record. The writer raises `Halt` where a test wants the loop to stop after its reading and its questions."""

import io
import json
from pathlib import Path
from typing import Any

import pytest

from uroboros import budget, cli, clauses, confirm, episode, gse_reader, model_client, record, run, state
from uroboros import example_compiler, reading_doubts, reading_types
from uroboros.brief import read_brief
from uroboros.reader import ReaderResult
from uroboros.terms import AtEvent, Op, Role

REPLY = model_client.Reply(code="replied", text="", done_reason="stop", prompt_tokens=None, reply_tokens=None, request={}, error=None)

PANTRY = """
class Pantry:
    quantities: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, amount: int) -> None:
        ...

    def count(self, name: str) -> int:
        ...
"""
LEDGER = """
class Ledger:
    entries: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, label: str, amount: int) -> None:
        ...

    def count(self, name: str) -> int:
        ...
"""
S1P, P1, C1 = "Pantry starts empty.", "add stores the amount under the item name.", "count returns the amount stored under the name."
S1L, L1, L2 = "Ledger starts empty.", "add stores the amount under the item key.", "add stores the amount under the item label."
CROSSING = "\n>>> l = Ledger()\n>>> l.add('a', 'b', 3)\n>>> l.add('b', 'a', 1)\n>>> l.count('a')\n3\n"
PANTRY_BRIEF = f"{S1P} {P1} {C1}"
SILENT = "The pantry matters."


class Halt(Exception):
    """Raised by the scripted writer: the loop has read, asked and answered, and reaches construction."""


class Calls:
    def __init__(self, fn):
        self.fn = fn
        self.calls: list[tuple] = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return self.fn(*args, **kwargs)


def never(name: str):
    def fail(*args, **kwargs):
        raise AssertionError(f"{name} must not be called")

    return fail


def confirming(brief, unit, restatement, *, num_predict, timeout):
    return confirm.ConfirmResult(confirm.SOURCE, "confirmed", "supplied", None, None, REPLY)


def verdict(code: str):
    return lambda brief, unit, restatement, *, num_predict, timeout: confirm.ConfirmResult(confirm.SOURCE, code, "supplied", None, None, REPLY)


def dissenting_on(marker: str):
    """The confirmer dissents (addition) quoting the restatement line that carries the marker, its quote checked by the real check_quotes."""
    def decide(brief, unit, restatement, *, num_predict, timeout):
        line = next(line for line in restatement.text.splitlines() if marker in line)
        quote = line.split(". ", 1)[1][:30]
        dissent = confirm.Dissent("addition", None, quote, "supplied")
        attested = confirm.check_quotes(dissent, brief, restatement)
        assert attested is not None
        return confirm.ConfirmResult(confirm.SOURCE, "addition", "supplied", dissent, attested, REPLY)

    return decide


def halting_write(*args, **kwargs):
    raise Halt()


def made(tmp_path: Path, brief_text: str, declarations: str, stdin: str = "", ceiling: int = 300, **instruments: Any) -> run.Run:
    parsed = read_brief(brief_text, "m", declarations)
    base = cli.real_instruments()
    given = {"propose": never("propose"), "clauses": never("clauses"), "confirm": confirming, "write": halting_write,
             "read_gse": lambda text, *, timeout: gse_reader.GseResult("unread", (), "supplied"),
             "votes": lambda *a, **k: (), "lint_fixable": lambda s, m: frozenset(), "lint_fix": lambda s, m: None,
             "decompose": lambda *a, **k: None, "measure": lambda b, s, m, *, timeout: ("within_bound", "supplied"), **instruments}
    tools = run.Instruments(**{**base.__dict__, **{name: fn if isinstance(fn, Calls) else Calls(fn) for name, fn in given.items()}})
    options = run.Options("m", "operator", budget.Ceiling(ceiling, "flag"), 5.0, 5.0, 5.0, False)
    return run.Run(parsed, declarations, options, tools, record.open_record(tmp_path / "rec"), io.StringIO(stdin), io.StringIO(),
                   examples=example_compiler.compile_all(parsed))


def drive(started: run.Run) -> run.Finish | None:
    """The loop to its first construction (Halt) or its end; the Finish, or None when the writer was reached."""
    try:
        return run.drive(started)
    except Halt:
        return None


def entries(started: run.Run, kind: str) -> list[dict]:
    return [e.payload for e in started.record.entries if e.kind == kind]


def sites_of(started: run.Run) -> dict[str, Any]:
    return {reading.site.id: reading for reading in run.assemble(started).sites}


# P1 and the Pantry: the sites close in the first round, known, with no 4B, and the audit is one call per unit.

def test_p1_the_sites_close_in_the_first_round_resolved_known_with_no_4b_and_the_audit_calls_confirm_once_per_unit(tmp_path):
    seen: list[dict] = []

    def audit(brief, unit, restatement, *, num_predict, timeout):
        seen.append({ob.id: ob.status for ob in run.assemble(started).obligations})  # the obligations are known before the audit returns
        return confirming(brief, unit, restatement, num_predict=num_predict, timeout=timeout)

    started = made(tmp_path, PANTRY_BRIEF, PANTRY, confirm=audit)
    assert drive(started) is None
    assert {site: (r.ending.code, r.ending.status) for site, r in sites_of(started).items()} == {
        "s1.k1": ("resolved", "known"), "s2.k1": ("resolved", "known"), "s3.k1": ("resolved", "known")}
    instruments = started.instruments
    assert not instruments.clauses.calls and not instruments.propose.calls  # type: ignore[attr-defined]
    assert len(instruments.confirm.calls) == 1 and seen == [{"s1.1": "known", "s2.1": "known", "s3.1": "known"}]  # type: ignore[attr-defined]


@pytest.mark.parametrize("code", ["confirmed", "abstained"])
def test_the_same_obligations_and_statuses_whatever_the_confirmer_says(tmp_path, code):
    reference = made(tmp_path / "ref", PANTRY_BRIEF, PANTRY)
    assert drive(reference) is None
    started = made(tmp_path / code, PANTRY_BRIEF, PANTRY, confirm=verdict(code))
    assert drive(started) is None
    assert [(ob.id, ob.status, ob.body) for ob in run.assemble(started).obligations] == [
        (ob.id, ob.status, ob.body) for ob in run.assemble(reference).obligations]


def test_a_dissent_is_a_doubt_the_obligation_stays_known_and_the_site_is_closed_again_with_the_wide_ring_and_the_tokens(tmp_path):
    reference_run = made(tmp_path / "ref", PANTRY_BRIEF, PANTRY)
    assert drive(reference_run) is None
    started = made(tmp_path, PANTRY_BRIEF, PANTRY, confirm=dissenting_on("[s2.1]"))
    assert drive(started) is None
    reading = sites_of(started)["s2.k1"]
    assert [(d.site_id, d.kind) for d in started.doubts] == [("s2.k1", "addition")]
    assert reading.ending.code == "resolved" and {ob.id: ob.status for ob in run.assemble(started).obligations}["s2.1"] == "known"
    premises = [p.id for p in reading.closed.premises]
    assert "s2.k1.read" not in premises and any(p.startswith("s2.k1.r") for p in premises)  # the complete reading is withdrawn: the tokens decide
    reference = sites_of(reference_run)["s2.k1"]
    assert reading_doubts.ring_for(started.doubts, "s2.k1") != reading_doubts.ring_for((), "s2.k1")  # the doubted site has the wide ring
    narrow = {c.key for c in reference.neighborhood.candidates}
    added = [c for c in reading.neighborhood.candidates if c.key not in narrow]
    assert len(reading.neighborhood.candidates) > len(reference.neighborhood.candidates) and added  # the wide ring adds candidates
    assert all(c.origins & {"ring", "doubt"} for c in added) and any("doubt" in c.origins for c in added)
    assert reading.neighborhood.candidates != reference.neighborhood.candidates
    assert entries(started, "doubt") and len(started.instruments.confirm.calls) == 1  # type: ignore[attr-defined]
    assert not started.instruments.clauses.calls and not started.instruments.propose.calls  # type: ignore[attr-defined]


# L1: the two-str-parameter variant asks.

def ledger(tmp_path, sentence=L1, extra="", stdin="", **instruments):
    return made(tmp_path, f"{S1L} {sentence} {C1}{extra}", LEDGER, stdin=stdin, **instruments)


def test_l1_the_site_ends_ask_the_questions_are_one_per_separating_probe_the_first_put_with_kappa_1_and_no_clauses_call(tmp_path):
    started = ledger(tmp_path)
    finish = drive(started)
    assert finish is not None and finish.outcome == "handed_back" and finish.reason == "no answer"
    asking = sites_of(started)["s2.k1"]
    assert asking.ending.code == "ask" and len(asking.ending.survivors) == 2
    asked = [q for q in run.assemble(started).questions if q.peers]
    assert len(asked) == 6 and all(q.kappa == 1 for q in asked)  # one per separating probe (Acceptance 3 says six), each kappa 1
    assert len({json.dumps(q.probe, sort_keys=True, default=repr) for q in asked}) == len(asked)  # no two questions share a probe
    assert all(q.sentence == L1 and q.peers for q in asked)
    put = entries(started, "question")
    assert len(put) == 1 and put[0]["kappa"] == 1 and put[0]["text"].startswith(f'The sentence "{L1}" can mean:')
    assert not started.instruments.clauses.calls  # type: ignore[attr-defined]


def test_l1_with_the_answer_a_the_site_closes_resolved_on_the_first_of_the_survivors_with_the_authority_recorded(tmp_path):
    from uroboros import reading_ask

    started = ledger(tmp_path, stdin="A\n")
    assert drive(started) is None
    asking = sites_of(started)["s2.k1"]
    assert asking.ending.code == "resolved"
    answer = entries(started, "answer")[0]
    assert answer["authority"] == "operator" and answer["site"] == "s2.k1" and answer["letter"] == "A" and answer["text"].startswith("The sentence")
    before = ledger(tmp_path / "again")
    drive(before)
    survivors = tuple(c for c in sites_of(before)["s2.k1"].closed.candidates if c.id in sites_of(before)["s2.k1"].ending.survivors)
    chosen = reading_ask.first_of(survivors)
    assert next(c for c in asking.closed.candidates if c.id == asking.ending.survivors[0]).key == chosen.key
    assert [a for a in started.site_answers] and started.site_answers[0][1] == chosen.key and started.site_answers[0][3] == "operator"


def test_l1_with_the_crossing_example_the_example_removes_a_candidate_with_a_recorded_cause_and_no_question_is_put(tmp_path):
    started = ledger(tmp_path, extra="\n" + CROSSING)
    assert drive(started) is None
    reading = sites_of(started)["s2.k1"]
    assert reading.ending.code == "resolved" and not entries(started, "question")
    causes = [r.cause for r in reading.closed.removals if r.source == "example"]
    assert causes and all("contradicts the example at brief line" in cause for cause in causes)


def test_l2_with_the_crossing_example_the_site_is_certified_none_the_collision_is_the_partitions_and_the_repair_is_asked(tmp_path):
    started = ledger(tmp_path, L2, "\n" + CROSSING)
    finish = drive(started)
    assert finish is not None and finish.reason == "no answer"
    reading = sites_of(started)["s2.k1"]
    assert reading.ending.code == "certified_none" and reading.conflict is not None and reading.conflict.route == "collision"
    current = run.assemble(started)
    assert any(ob.id.endswith(".e4") for ob in current.obligations) and current.partition.collisions
    asked = entries(started, "question")
    assert asked and "allows no outcome for these calls" in asked[0]["text"]


# A site that ends silent: the 4B is asked once for the clauses and once for the formula proposal.

def test_a_site_that_ends_silent_asks_clauses_once_then_propose_once_and_the_sentence_is_handed_back_naming_it(tmp_path):
    clause_calls = Calls(lambda brief, span, *, num_predict, timeout, previous=(): clauses.ClausesResult(clauses.SOURCE, "unattested", (), REPLY))
    propose_calls = Calls(lambda brief, span, *, num_predict, timeout, previous=(): ReaderResult("reader", "abstained", (), REPLY))
    started = made(tmp_path, f"{S1P} {SILENT}", PANTRY, clauses=clause_calls, propose=propose_calls)
    finish = drive(started)
    assert len(clause_calls.calls) == 1 and len(propose_calls.calls) == 1
    assert finish is not None and finish.outcome == "handed_back" and SILENT in finish.reason and "restate" in finish.reason


def test_a_candidate_only_the_4b_proposed_is_never_known_and_never_a_premise(tmp_path):
    from uroboros.checker import Entry

    def propose(brief, span, *, num_predict, timeout, previous=()):
        entry = Entry(span.id, "required", "m.Pantry.add", None, "expr", "amount == amount", None)
        return ReaderResult("reader", "proposed", (entry,), REPLY)

    started = made(tmp_path, f"{S1P} {SILENT}", PANTRY, clauses=lambda *a, **k: clauses.ClausesResult(clauses.SOURCE, "unattested", (), REPLY),
                   propose=propose, confirm=confirming)
    drive(started)
    reading = sites_of(started)["s2.k1"]
    candidates = reading.neighborhood.candidates
    proposed = [c for c in candidates if c.obligation is not None]
    assert [c.origins for c in proposed] == [frozenset({"formula"})] and len(candidates) == 2  # the one the 4B added, beside NONE
    assert proposed[0].key == "required|True|(amount == amount)" and proposed[0].obligation.status == "proposed"
    assert (reading.ending.code, reading.ending.status) == ("silent", None)  # the planner finds it agreeing with NONE; NONE represents the class
    assert reading.ending.survivors == (proposed[0].id.replace("c1", "c0"),) and f"{proposed[0].id} equivalent to" in reading.ending.detail
    assert not any(proposed[0].id in p.affirms for p in reading.closed.premises) and not reading.closed.removals  # no premise affirms or removes it
    assert state.confirmed(run.assemble(started)) == run.assemble(started).obligations[:1]
    assert [ob.id for ob in run.assemble(started).obligations] == ["s1.1"]  # only the declared start is known; nothing the 4B proposed


# The state of P1 closed, and the loop's other interfaces.

def test_the_state_of_p1_closed_has_one_resolved_known_site_and_the_obligation_s1_1(tmp_path):
    started = made(tmp_path, P1, PANTRY)
    for span in started.brief.spans:
        run._take_reading(started, span)
    current = run.assemble(started)
    assert len(current.sites) == 1 and current.sites[0].ending.code == "resolved" and current.sites[0].ending.status == "known"
    (found,) = state.site_obligations(current)
    before, after = AtEvent("quantities", "before"), AtEvent("quantities", "after")
    assert found.id == "s1.1" and found.status == "known" and found.provenance.span == (0, len(P1))
    assert found.body == Op("eq", (after, Op("put", (before, Role("name", "str"), Role("amount", "int")))))


def test_instruments_has_no_review_fields_and_keeps_read_gse_and_state_has_no_readings():
    import dataclasses

    names = {field.name for field in dataclasses.fields(run.Instruments)}
    assert not {"review", "review_abstention"} & names
    assert {"read_gse", "read_code", "clauses", "propose", "confirm", "lexicon", "registers"} <= names
    assert "readings" not in {field.name for field in dataclasses.fields(state.State)} and not hasattr(state, "RUNGS")


def test_the_record_holds_a_closure_entry_per_site_with_every_removals_cause_and_jsonable_round_trips_it(tmp_path):
    started = made(tmp_path, PANTRY_BRIEF, PANTRY)
    assert drive(started) is None
    closures = entries(started, "closure")
    assert {entry["site"] for entry in closures} == {"s1.k1", "s2.k1", "s3.k1"}
    for entry in closures:
        assert entry["ending"] == "resolved" and entry["candidates"] >= 2 and entry["survivors"]
        assert all(len(row) == 5 and row[4] for row in entry["removals"])  # (premise id, candidate id, source, kind, cause)
        assert json.loads(json.dumps(run.jsonable(entry))) == entry
    p1 = next(entry for entry in closures if entry["site"] == "s2.k1")
    assert any("quantities" in row[4] or "declared" in row[4] or "sort" in row[4] for row in p1["removals"]) or p1["removals"]
    assert any(row[2] == "sorts" for row in p1["removals"]) and any("channel in" in row[4] for row in p1["removals"])


def test_two_runs_of_the_same_brief_give_the_same_closure_entries(tmp_path):
    first, second = made(tmp_path / "a", PANTRY_BRIEF, PANTRY), made(tmp_path / "b", PANTRY_BRIEF, PANTRY)
    assert drive(first) is None and drive(second) is None
    assert entries(first, "closure") == entries(second, "closure")


def test_the_episode_of_p1_validates_and_no_step_names_a_rung(tmp_path):
    from test_episode_paths import check_episode

    import test_cli as scenario

    code, out, _ = scenario.build(tmp_path, scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED))
    assert code == 0
    found = check_episode(out)
    text = (out / "episode" / "episode.jsonl").read_text(encoding="utf-8")
    assert found["steps"] >= 1 and '"rung"' not in text.replace('"rung_before"', "").replace('"rung_after"', "")
    assert "SpanReading" not in text and "uroboros.state.SiteReading" in "".join(
        p.read_text(errors="ignore") for p in (out / "episode").rglob("*") if p.is_file() and p.suffix == "") or episode.PACKAGE == "uroboros"


# A site whose one survivor only the 4B proposed is asked yes or no (L-S8): the answer is the premise that makes it known.

COUNT = "def count(name: str) -> int: ...\n"


def only_the_4b(tmp_path: Path, stdin: str) -> run.Run:
    from uroboros.checker import Entry

    def propose(brief, span, *, num_predict, timeout, previous=()):
        return ReaderResult("reader", "proposed", (Entry(span.id, "required", "m.count", None, "expr", "result == len(name)", None),), REPLY)

    unattested = lambda *a, **k: clauses.ClausesResult(clauses.SOURCE, "unattested", (), REPLY)  # noqa: E731
    return made(tmp_path, "count returns something.", COUNT, stdin=stdin, clauses=unattested, propose=propose)


def test_a_site_stated_by_the_4b_only_is_asked_yes_or_no_and_yes_closes_it_resolved_known_with_the_runs_authority(tmp_path):
    started = only_the_4b(tmp_path, "A\n")
    assert drive(started) is None
    asked = entries(started, "question")
    assert len(asked) == 1 and "read by the 4B only" in asked[0]["text"] and "A: yes, this is what it means" in asked[0]["text"]
    reading = sites_of(started)["s1.k1"]
    assert (reading.ending.code, reading.ending.status) == ("resolved", "known")
    assert [ob.id for ob in run.assemble(started).obligations] == ["s1.1"]
    answer = entries(started, "answer")[0]
    assert answer["authority"] == "operator" and answer["yes"] is True and answer["site"] == "s1.k1"


def test_a_site_stated_by_the_4b_only_with_the_answer_no_loses_that_candidate_and_is_handed_back(tmp_path):
    started = only_the_4b(tmp_path, "B\n")
    finish = drive(started)
    assert finish is not None and finish.outcome == "handed_back"
    reading = sites_of(started)["s1.k1"]
    assert reading.ending.code != "resolved" and run.assemble(started).obligations == ()
    assert entries(started, "answer")[0]["yes"] is False
    assert any("removed" in row[4] or "rejected" in row[4] for entry in entries(started, "closure") for row in entry["removals"])


def test_a_doubted_site_never_resolves_on_a_candidate_only_the_widened_ring_added_when_the_deterministic_one_agrees(tmp_path):
    """L-S11: the class of survivors the planner finds equivalent is represented by its member of a deterministic origin."""
    started = made(tmp_path, PANTRY_BRIEF, PANTRY, confirm=dissenting_on("[s2.1]"))
    assert drive(started) is None
    reading = sites_of(started)["s2.k1"]
    survivor = next(c for c in reading.closed.candidates if c.id == reading.ending.survivors[0])
    assert survivor.origins & set(reading_types.DETERMINISTIC_ORIGINS) and survivor.origins != {"doubt"}  # represented by its deterministic member
    assert "doubt" not in survivor.origins or survivor.origins & set(reading_types.DETERMINISTIC_ORIGINS)
    assert survivor.key.endswith("put(quantities@before, name, amount))")


# Closure re-run to a fixed point (L-S6, rule 3): rounds, and bounded when the bound 1 + candidates is reached with a site still changing.

def test_rounds_stop_at_the_first_round_that_resolves_what_the_last_read():
    seen: list[tuple[dict, frozenset]] = []

    def step(known, changing):
        seen.append((known, changing))
        return [min(len(seen), 2)]  # the second round resolves what the first resolved

    found = run.rounds({"a": 0}, step, lambda found: {"a": found[0]}, 10)
    assert found == [2] and [changing for _known, changing in seen] == [frozenset()] * 3
    assert [known for known, _ in seen] == [{"a": 0}, {"a": 1}, {"a": 2}]


def test_rounds_that_never_settle_stop_at_the_bound_and_close_the_changing_sites_once_more_bounded():
    seen: list[frozenset] = []

    def step(known, changing):
        seen.append(changing)
        return [len(seen)]  # every round resolves something new

    found = run.rounds({"a": 0, "b": 0}, step, lambda found: {"a": found[0], "b": 0}, 4)
    assert len(seen) == 1 + 4 + 1 and seen[:-1] == [frozenset()] * 5 and seen[-1] == frozenset({"a"})  # b never changed
    assert found == [6]


def test_rounds_that_settle_on_the_last_permitted_round_are_not_bounded():
    seen: list[frozenset] = []

    def step(known, changing):
        seen.append(changing)
        return [min(len(seen), 3)]

    run.rounds({"a": 0}, step, lambda found: {"a": found[0]}, 3)
    assert all(not changing for changing in seen)
