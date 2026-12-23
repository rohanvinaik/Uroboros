"""Acceptance of Phase 2L (docs/BUILD_SPEC.md, Acceptance of Phase 2L), written by 2L unit 17: checks 1 to 9, each through cli.main as
tests/test_contract_acceptance.py drives it. The spec's item 10 (the held-out evaluation and the corpus re-run) is the lead's procedure and
is not here.

Real: the planner, solver, closure, operators, separators, partition, observer, compiler, admission, record, report, and the deterministic
reader with the shipped seed lexicon and the third register (`cli.real_instruments().read_code`). Scripted: the writer (a sequence), the
confirmer (as each check says), the 4B's `clauses` and `propose` (failing the test if called where they should not be) and GSE (unread).
--no-detective. Rohan, 2026-12-05: "anything that the small agent does should be checked. LLMs are agents of hallucination and fluid
proposal/generation, not statements of truth".

A claim the built system does not satisfy as the spec words it is a strict xfail naming what differs; no module is changed and the spec's
acceptance text is not edited to match what is built."""

import io
import itertools
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest import mock

import pytest
import test_run
from test_acceptance import Built, silent_banks
from test_two_sign_acceptance import assert_consistent, recorded_drive

from uroboros import (
    clauses,
    cli,
    codes,
    confirm,
    gse_code_lexicon,
    gse_reader,
    model_client,
    reading_closure,
    reading_types,
    run,
    state,
    writer,
)
from uroboros.checker import Entry
from uroboros.reader import ReaderResult
from uroboros.terms import AtEvent, Lit, Op, Role

REPLY = model_client.Reply(code="replied", text="", done_reason="stop", prompt_tokens=None, reply_tokens=None, request={}, error=None)

# The frames of the Phase 2L tables (a class declares no __init__ where a delivery is asserted: the synthetic constructor is then a slot).

PANTRY = "class Pantry:\n    quantities: dict[str, int]\n\n    def add(self, name: str, amount: int) -> None:\n        ...\n\n    def count(self, name: str) -> int:\n        ...\n"
LEDGER = "class Ledger:\n    entries: dict[str, int]\n\n    def add(self, name: str, label: str, amount: int) -> None:\n        ...\n\n    def count(self, name: str) -> int:\n        ...\n"
BAND = "def band(n: int, cap: int) -> int:\n    ...\n"
S1P, P1, P2, C1 = ("Pantry starts empty.", "add stores the amount under the item name.", "add stores the amount under the item key.",
                   "count returns the amount stored under the name.")
S1L, L1, L2 = "Ledger starts empty.", "add stores the amount under the item key.", "add stores the amount under the item label."
T1 = "Pantry starts totally empty."
B1, B2, B3, B4 = ("band returns 0 when n is nearly at least cap.", "band returns 0 when n is nearly large.",
                  "band returns the mystery when n is at least cap.", "band quietly returns 0 when n is at least cap.")
CROSSING = "\n>>> l = Ledger()\n>>> l.add('a', 'b', 3)\n>>> l.add('b', 'a', 1)\n>>> l.count('a')\n3\n"

PANTRY_WRITE = ("class Pantry:\n    def __init__(self) -> None:\n        self.quantities = {}\n\n"
                "    def add(self, name: str, amount: int) -> None:\n        self.quantities[name] = amount\n\n"
                "    def count(self, name: str) -> int:\n        return self.quantities[name]\n")
LEDGER_WRITE = ("class Ledger:\n    def __init__(self) -> None:\n        self.entries = {}\n\n"
                "    def add(self, name: str, label: str, amount: int) -> None:\n        self.entries[name] = amount\n\n"
                "    def count(self, name: str) -> int:\n        return self.entries[name]\n")
BAND_WRITE = "def band(n: int, cap: int) -> int:\n    return 0 if n >= cap else n\n"


# The harness.

@dataclass(frozen=True)
class Ran(Built):
    """A run of cli.main: what Built holds, the State the run finished on and the calls each scripted instrument received."""
    last: Any = None
    calls: Any = None
    lexicon_root: str = ""

    def closure(self, site: str) -> dict:
        """The last closure entry the record holds for the site."""
        return [p for p in self.of("closure") if p["site"] == site][-1]

    def reading(self, site: str):
        return next(r for r in self.last.sites if r.site.id == site)

    def obligation(self, oid: str):
        return next(ob for ob in self.last.obligations if ob.id == oid)

    def removals(self, site: str, *, source: str | None = None) -> list[list]:
        return [row for row in self.closure(site)["removals"] if source is None or row[2] == source]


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


def abstaining(brief, unit, restatement, *, num_predict, timeout):
    return confirm.ConfirmResult(confirm.SOURCE, "abstained", "supplied", None, None, REPLY)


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


def unattested(brief, span, *, num_predict, timeout, previous=()):
    return clauses.ClausesResult(clauses.SOURCE, "unattested", (), REPLY)


def build(tmp_path: Path, *, brief: str, declarations: str, module: str = "m", writes: tuple[str, ...] = (PANTRY_WRITE,), stdin: str = "",
          ceiling: int = 1000, **instruments: Any) -> Ran:
    """One run of cli.main. `clauses` and `propose` fail the test if called unless the check hands its own; the confirmer confirms unless the
    check says otherwise; everything else is real. The consistency of every final State is held on every run."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "brief.txt").write_text(brief, encoding="utf-8")
    (tmp_path / "decls.py").write_text(declarations, encoding="utf-8")
    out = tmp_path / "out"
    replies = list(writes)
    requests: list[str] = []

    def write(request, slots, *, num_predict, timeout):
        requests.append(request)
        text = replies.pop(0) if len(replies) > 1 else replies[0]
        return writer._extract(model_client.Reply("replied", f"```python\n{text}```", "stop", None, None, {}, None), slots)

    given = {"propose": never("propose"), "clauses": never("clauses"), "confirm": confirming, **instruments}
    wrapped = {name: fn if isinstance(fn, Calls) else Calls(fn) for name, fn in given.items()}
    base = cli.real_instruments()
    tools = run.Instruments(**{**base.__dict__, "write": write, "read_gse": lambda text, *, timeout: gse_reader.GseResult("unread", (), "supplied"),
                               **silent_banks(), **wrapped})
    argv = ["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module", module, "--out", str(out),
            "--ceiling", str(ceiling), "--authority", "operator", "--test-timeout", "5", "--no-detective"]
    stdout = io.StringIO()
    finished: list = []
    with mock.patch.object(run, "drive", recorded_drive(finished)):
        code = cli.main(argv, stdin=io.StringIO(stdin), stdout=stdout, instruments=tools)
    assert finished, stdout.getvalue()
    assert_consistent(finished[-1])
    assert tools.lexicon is not None and tools.lexicon.root() == gse_code_lexicon.seed().root()
    return Ran(code, out, stdout.getvalue(), tuple(requests), finished[-1], wrapped, tools.lexicon.root())


def brief_of(*sentences: str, extra: str = "") -> str:
    return " ".join(sentences) + extra


def generated_survivors(reading) -> list:
    """The survivors of the closure that the generator seeded (the ring's own candidates, which the unread clause cannot rule out, are beside them)."""
    by_id = {c.id: c for c in reading.closed.candidates}
    return [by_id[sid] for sid in reading.closed.survivors if "generated" in by_id[sid].origins]


def removed_by(ran: Ran, site: str, candidate: str, source: str) -> list[list]:
    return [row for row in ran.removals(site, source=source) if row[1] == candidate]


def no_4b(ran: Ran) -> None:
    assert not ran.calls["clauses"].calls and not ran.calls["propose"].calls


# 1. The Pantry resolves with no 4B and no new lexicon entry.

@pytest.fixture(scope="module")
def pantry(tmp_path_factory):
    return build(tmp_path_factory.mktemp("pantry"), brief=brief_of(S1P, P1, C1), declarations=PANTRY)


def test_check_1_the_pantry_resolves_with_no_4b_call_and_the_lexicon_unchanged(pantry):
    no_4b(pantry)
    assert pantry.lexicon_root == gse_code_lexicon.seed().root()
    reading = pantry.reading("s2.k1")
    assert (reading.ending.code, reading.ending.status) == ("resolved", "known")
    before, after = AtEvent("quantities", "before"), AtEvent("quantities", "after")
    found = pantry.obligation("s2.1")
    assert found.status == "known" and found.body == Op("eq", (after, Op("put", (before, Role("name", "str"), Role("amount", "int")))))


def test_check_1_the_closure_entry_holds_the_removals_with_causes_naming_the_declared_sorts_and_the_channel(pantry):
    closure = pantry.closure("s2.k1")
    assert closure["ending"] == "resolved" and closure["statuses"] and all(row[4] for row in closure["removals"])
    sorts = pantry.removals("s2.k1", source="sorts")
    assert sorts and any("expects str, found int" in row[4] for row in sorts) and any("expects int, found str" in row[4] for row in sorts)
    none_id = next(c.id for c in pantry.reading("s2.k1").closed.candidates if c.obligation is None)
    assert "channel in state: the word 'stores' states it" in [row[4] for row in removed_by(pantry, "s2.k1", none_id, "reader")]
    assert not [row for row in closure["removals"] if row[2] not in ("reader", "sorts")]  # no 4B source anywhere in the removals


def test_check_1_the_other_sites_are_as_the_reader_reads_them_and_the_delivery_is_as_for_any_known_contract(pantry):
    assert pantry.code == 0, pantry.stdout
    for site, text in (("s1.k1", "(quantities@after == {})"), ("s3.k1", "(result == quantities@before[name])")):
        assert pantry.reading(site).ending.status == "known"
        assert [row[4] for row in pantry.removals(site)] == [f"the deterministic reader read this sentence as {text}"]
    assert {ob.id: ob.status for ob in pantry.last.obligations} == {"s1.1": "known", "s2.1": "known", "s3.1": "known"}
    assert any(p["code"] == "admitted" for p in pantry.of("admission")) and "self.quantities[name] = amount" in pantry.delivered("m")
    assert pantry.report["outcome"].startswith("delivered")


# 2. A sentence with an unread word still narrows.

@pytest.fixture(scope="module")
def pantry_p2(tmp_path_factory):
    return build(tmp_path_factory.mktemp("p2"), brief=brief_of(S1P, P2, C1), declarations=PANTRY)


def test_check_2_a_sentence_with_two_unread_words_resolves_on_the_declarations_and_the_token_rulings_alone(pantry_p2, pantry):
    no_4b(pantry_p2)
    reading = pantry_p2.reading("s2.k1")
    assert (reading.ending.code, reading.ending.status) == ("resolved", "known")
    assert pantry_p2.obligation("s2.1").body == pantry.obligation("s2.1").body and pantry_p2.obligation("s2.1").status == "known"
    sources = {row[2] for row in pantry_p2.removals("s2.k1")}
    assert sources == {"reader", "sorts"}  # the declarations and the token rulings; no 4B, no example, no answer
    causes = " ".join(row[4] for row in pantry_p2.removals("s2.k1"))
    assert "'item'" not in causes and "'key'" not in causes  # an unread word removes nothing
    assert pantry_p2.lexicon_root == gse_code_lexicon.seed().root()


@pytest.mark.xfail(strict=True, reason=(
    "not shown: the report (report.txt, report.json) lists each site's removals by source and cause but names no unread word. Unit 14's rule 8 "
    "does not give the report a line for the words that ruled nothing, and no built module produces one; the unread words are only in the "
    "deterministic reader's refusal (the `refused` field of the code_reader reply in the record), not in the report. The module is not changed."))
def test_check_2_the_report_names_the_unread_words_as_ruling_nothing(pantry_p2):
    text = pantry_p2.report_text
    assert "item" in text and "key" in text and "ruling nothing" in text


# 2b. A conditional sentence: an unread word outside the condition resolves; one inside asks.

def one_per_separating_probe(ran: Ran) -> list:
    """The closure questions are one per separating probe, in kappa order: each has peers and two or more readings, and no probe is asked twice."""
    asked = [q for q in ran.last.questions if q.peers]
    assert asked and len(asked) == len(ran.last.questions)
    assert all(len(q.readings) >= 2 for q in asked) and len({repr(q.probe) for q in asked}) == len(asked)
    assert [q.kappa for q in asked] == sorted((q.kappa for q in asked), reverse=True)
    return asked


def band_run(tmp_path: Path, sentence: str, *, stdin: str = "") -> Ran:
    return build(tmp_path, brief=sentence, declarations=BAND, writes=(BAND_WRITE,), stdin=stdin)


@pytest.fixture(scope="module")
def band_b4(tmp_path_factory):
    return band_run(tmp_path_factory.mktemp("b4"), B4)


def test_check_2b_an_unread_word_outside_the_condition_resolves_by_closure(band_b4):
    no_4b(band_b4)
    reading = band_b4.reading("s1.k1")
    assert (reading.ending.code, reading.ending.status) == ("resolved", "known")
    found = band_b4.obligation("s1.1")
    assert found.status == "known" and found.applicability == Op("ge", (Role("n", "int"), Role("cap", "int")))
    assert found.body == Op("eq", (Role("result", "int"), Lit(0)))
    causes = " ".join(row[4] for row in band_b4.removals("s1.k1"))
    assert {c.obligation.applicability for c in reading.closed.candidates if c.obligation is not None and "generated" in c.origins} == {found.applicability}
    assert "sign in required" in causes and "channel in return" in causes and "'quietly'" not in causes
    assert any("binding in" in row[4] and "'at least'" in row[4] for row in band_b4.removals("s1.k1"))  # the bindings of `at least`
    assert band_b4.lexicon_root == gse_code_lexicon.seed().root()


@pytest.mark.xfail(strict=True, reason=(
    "not as written: the spec (unit 14 rule 4(a), check 2b) makes `reading_rulings.condition_ruling(C, site id)` a premise of the site and "
    "records removals by it; the built loop (run._site_premises) builds no `<site>.cond` premise, so the applicability is removed only by the "
    "bindings of `at least`. The module is not changed."))
def test_check_2b_the_condition_clause_read_is_a_condition_ruling_premise_of_the_site_that_removes_by_condition_ruling(band_b4):
    reading = band_b4.reading("s1.k1")
    assert "s1.k1.cond" in [p.id for p in reading.closed.premises]
    assert band_b4.removals("s1.k1", source="reader") and any(row[0] == "s1.k1.cond" for row in band_b4.removals("s1.k1"))


@pytest.fixture(scope="module")
def band_b1(tmp_path_factory):
    return band_run(tmp_path_factory.mktemp("b1"), B1)


def test_check_2b_an_unread_word_inside_the_condition_makes_the_clause_a_default_and_the_site_asks(band_b1):
    no_4b(band_b1)
    reading = band_b1.reading("s1.k1")
    assert reading.ending.code == "ask" and len(reading.closed.strict_survivors) == 12
    assert "default" in reading.ending.detail
    assert len(reading.closed.survivors) == 1 and dict(reading.closed.statuses).popitem()[1] == "interpolated"
    survivor = next(c for c in reading.closed.candidates if c.id == reading.closed.survivors[0])
    assert survivor.obligation.applicability == Op("ge", (Role("n", "int"), Role("cap", "int")))
    one_per_separating_probe(band_b1)
    assert len(band_b1.of("question")) == 1  # the first is put
    assert band_b1.of("question")[0]["text"].startswith(f'The sentence "{B1}" can mean:')


def test_check_2b_with_an_answer_scripted_the_conditional_site_closes_resolved_known_with_the_runs_authority(tmp_path):
    ran = band_run(tmp_path, B1, stdin="A\n")
    reading = ran.reading("s1.k1")
    assert (reading.ending.code, reading.ending.status) == ("resolved", "known")
    assert ran.of("answer")[0]["authority"] == "operator" and ran.of("answer")[0]["site"] == "s1.k1"


# 2c. A conditional sentence that cannot be resolved asks.

def test_check_2c_b2_ends_ask_with_every_comparison_that_names_n_and_an_answer_closes_it(tmp_path):
    ran = band_run(tmp_path / "ask", B2)
    no_4b(ran)
    reading = ran.reading("s1.k1")
    assert reading.ending.code == "ask" and len(generated_survivors(reading)) == 18  # every comparison that names n; the ring adds more
    assert len(ran.of("question")) == 1 and ran.moves.count("ask") == 1
    one_per_separating_probe(ran)
    answered = band_run(tmp_path / "answered", B2, stdin="A\n")
    assert (answered.reading("s1.k1").ending.code, answered.reading("s1.k1").ending.status) == ("resolved", "known")
    assert answered.of("answer")[0]["site"] == "s1.k1" and not answered.calls["clauses"].calls


def test_check_2c_b3_the_applicability_is_ruled_by_the_condition_and_the_site_asks_between_the_two_outcomes(tmp_path):
    ran = band_run(tmp_path, B3)
    no_4b(ran)
    reading = ran.reading("s1.k1")
    assert reading.ending.code == "ask" and len(generated_survivors(reading)) == 2  # the ring adds one over `result == result`
    survivors = [c.obligation for c in generated_survivors(reading)]
    assert {ob.applicability for ob in survivors} == {Op("ge", (Role("n", "int"), Role("cap", "int")))}
    assert {ob.body for ob in survivors} == {Op("eq", (Role("result", "int"), Role("n", "int"))), Op("eq", (Role("result", "int"), Role("cap", "int")))}


@pytest.mark.xfail(strict=True, reason=(
    "not as written: check 2c's frozen text says B2 ends ask with 18 survivors and B3 with the two outcomes; the built closure holds the "
    "generator's survivors beside the ring's own candidates (B2: 40 in all, B3: 3, with `result == result`), which the unread clause cannot "
    "rule out (unit 7). The module is not changed."))
def test_check_2c_the_survivors_are_exactly_eighteen_for_b2_and_the_two_outcomes_for_b3(tmp_path):
    b2, b3 = band_run(tmp_path / "b2", B2), band_run(tmp_path / "b3", B3)
    assert len(b2.reading("s1.k1").closed.survivors) == 18 and len(b3.reading("s1.k1").closed.survivors) == 2


@pytest.mark.xfail(strict=True, reason=(
    "not as written: check 2c says B3's applicability is ruled by `condition_ruling`; the built loop builds no `<site>.cond` premise (see check "
    "2b). The module is not changed."))
def test_check_2c_b3_the_applicability_is_ruled_by_a_condition_ruling_premise(tmp_path):
    reading = band_run(tmp_path, B3).reading("s1.k1")
    assert "s1.k1.cond" in [p.id for p in reading.closed.premises]


# 2d. START and KEEP seeds.

def test_check_2d_a_start_sentence_with_an_unread_word_resolves_on_the_constructor_with_the_removals_recorded(tmp_path):
    ran = build(tmp_path, brief=brief_of(T1), declarations=PANTRY)
    no_4b(ran)
    reading = ran.reading("s1.k1")
    assert (reading.ending.code, reading.ending.status) == ("resolved", "known")
    found = ran.obligation("s1.1")
    assert found.body == Op("eq", (AtEvent("quantities", "after"), Lit({}))) and found.scope.unit.path == ("m", "Pantry", "__init__")
    causes = [row[4] for row in ran.removals("s1.k1")]
    assert any(c.startswith("channel in state") for c in causes) and any(c.startswith("sign in required") for c in causes)


# 3. The two-str-parameter variant asks one question.

def ledger_run(tmp_path: Path, sentence: str = L1, *, extra: str = "", stdin: str = "", with_count: bool = True, ceiling: int = 1000,
               **instruments: Any) -> Ran:
    sentences = (S1L, sentence, C1) if with_count else (S1L, sentence)
    return build(tmp_path, brief=brief_of(*sentences, extra=extra), declarations=LEDGER, writes=(LEDGER_WRITE,), stdin=stdin, ceiling=ceiling,
                 **instruments)


@pytest.fixture(scope="module")
def ledger_l1(tmp_path_factory):
    return ledger_run(tmp_path_factory.mktemp("l1"))


def test_check_3_the_site_ends_ask_with_two_survivors_and_the_move_is_ask(ledger_l1):
    no_4b(ledger_l1)
    reading = ledger_l1.reading("s2.k1")
    by_id = {c.id: c for c in reading.closed.candidates}
    assert reading.ending.code == "ask" and len(reading.ending.survivors) == 2
    keys = sorted(by_id[sid].key for sid in reading.ending.survivors)
    assert keys == ["required|True|(entries@after == put(entries@before, label, amount))",
                    "required|True|(entries@after == put(entries@before, name, amount))"]
    assert ledger_l1.moves[:2] == ["read", "ask"]


def test_check_3_the_questions_are_one_per_separating_probe_the_first_is_put_and_no_text_says_the_briefs(ledger_l1):
    asked = [q for q in ledger_l1.last.questions if q.peers]
    assert len(asked) == 6 and all(q.kappa == 1 for q in asked)
    put = ledger_l1.of("question")
    assert len(put) == 1 and put[0]["kappa"] == 1 and put[0]["text"].startswith(f'The sentence "{L1}" can mean:')
    assert not any("the brief's" in json.dumps(q.readings, default=repr) + q.calls + q.observed for q in asked) and "the brief's" not in put[0]["text"]
    assert ledger_l1.code == 1 and ledger_l1.report["outcome"] == "handed_back"


def test_check_3_the_answer_b_closes_the_site_on_the_chosen_candidate_known_with_the_runs_authority_and_no_second_question(tmp_path):
    ran = ledger_run(tmp_path, stdin="B\n")
    no_4b(ran)
    reading = ran.reading("s2.k1")
    assert (reading.ending.code, reading.ending.status) == ("resolved", "known")
    chosen = next(c for c in reading.closed.candidates if c.id == reading.ending.survivors[0])
    assert chosen.key == "required|True|(entries@after == put(entries@before, name, amount))"
    answer = ran.of("answer")
    assert len(answer) == 1 and answer[0]["authority"] == "operator" and answer[0]["letter"] == "B" and answer[0]["site"] == "s2.k1"
    assert answer[0]["text"] == ran.of("question")[0]["text"] and answer[0]["candidate"] == chosen.key
    assert len(ran.of("question")) == 1 and ran.obligation("s2.1").status == "known"


def test_check_3_without_the_count_sentence_the_site_still_asks_and_the_effect_is_named_unobserved(tmp_path):
    ran = ledger_run(tmp_path / "ask", with_count=False)
    assert ran.reading("s2.k1").ending.code == "ask" and ran.moves == ["read", "ask"] and len(ran.of("question")) == 1
    answered = ledger_run(tmp_path / "answered", with_count=False, stdin="B\n")  # the answer lets the run reach the observer
    assert answered.reading("s2.k1").ending.code == "resolved"
    assert "unobserved: add changes entries; no observer method reads it" in answered.report_text


# 4. An example resolves it instead.

def test_check_4_the_crossing_example_removes_the_label_key_with_its_lines_as_the_cause_and_no_question_is_put(tmp_path):
    ran = ledger_run(tmp_path, extra="\n" + CROSSING)
    no_4b(ran)
    reading = ran.reading("s2.k1")
    assert (reading.ending.code, reading.ending.status) == ("resolved", "known")
    chosen = next(c for c in reading.closed.candidates if c.id == reading.ending.survivors[0])
    assert chosen.key == "required|True|(entries@after == put(entries@before, name, amount))"
    label = next(c for c in reading.closed.candidates if c.key == "required|True|(entries@after == put(entries@before, label, amount))")
    rows = removed_by(ran, "s2.k1", label.id, "example")
    assert rows and all("contradicts the example at brief line" in row[4] for row in rows)
    assert not ran.of("question") and not ran.of("answer") and ran.code == 0


# 5. A contradicting example removes candidates with a recorded cause, and a conflict is a collision.

COLLISION_CEILING = 300  # the collision's repair is searched over the neighborhoods; a smaller ceiling keeps the run to seconds


@pytest.fixture(scope="module")
def ledger_l2(tmp_path_factory):
    return ledger_run(tmp_path_factory.mktemp("l2"), L2, extra="\n" + CROSSING, ceiling=COLLISION_CEILING)


def test_check_5_the_rulings_leave_the_label_key_the_example_removes_it_and_the_site_is_a_certified_nothing_with_the_causes(ledger_l2):
    no_4b(ledger_l2)
    reading = ledger_l2.reading("s2.k1")
    assert reading.ending.code == "certified_none" and reading.conflict is not None and reading.conflict.route == "collision"
    closure = ledger_l2.closure("s2.k1")
    assert closure["ending"] == "certified_none" and not closure["survivors"]
    assert {"reader", "sorts", "example"} <= {row[2] for row in closure["removals"]} and all(row[4] for row in closure["removals"])
    label = next(c for c in reading.closed.candidates if c.key == "required|True|(entries@after == put(entries@before, label, amount))")
    assert [row[4] for row in removed_by(ledger_l2, "s2.k1", label.id, "example")]
    assert any("contradicts the example at brief line" in row[4] for row in removed_by(ledger_l2, "s2.k1", label.id, "example"))
    # the rulings leave only K(label): every other candidate has a removal from a source that is not the example, and the label key has none
    ruled = {row[1] for row in closure["removals"] if row[2] != "example"}
    assert {c.id for c in reading.closed.candidates} - ruled == {label.id}


def test_check_5_the_route_is_collision_and_the_repair_question_is_asked(ledger_l2):
    assert any(ob.id.endswith(".e4") for ob in ledger_l2.last.obligations) and ledger_l2.last.partition.collisions
    asked = ledger_l2.of("question")
    assert len(asked) == 1 and "allows no outcome for these calls" in asked[0]["text"]
    letters = {letter for letter, _ids in asked[0]["letters"]}
    assert {rival.split(":")[0] for rival in asked[0]["rival_ids"]} == {"yield_on_region", "exclude_region"}  # the sentence yields, the example yields
    assert any(rival.startswith("yield_on_region:s3.1") for rival in asked[0]["rival_ids"])
    assert any(rival.startswith("yield_on_region:x1.e4") for rival in asked[0]["rival_ids"]) and letters


def test_check_5_the_answer_is_a_known_obligation_with_its_authority(tmp_path):
    ran = ledger_run(tmp_path, L2, extra="\n" + CROSSING, stdin="C\n", ceiling=COLLISION_CEILING)
    answer = ran.of("answer")
    assert len(answer) == 1 and answer[0]["authority"] == "operator" and answer[0]["letter"] == "C"
    assert len(ran.of("question")) == 1  # one repair question, no second
    assert {ob.id: ob.status for ob in ran.last.obligations} == {"s1.1": "known", "s2.1": "known", "s3.1": "known", "x1": "known", "x1.e4": "known"}


# 6. A 4B proposal never becomes known by itself.

SILENT = "The pantry matters."
COUNT = "def count(name: str) -> int: ...\n"


def proposing(body: str, scope: str = "m.Pantry.add", sign: str = "required"):
    def propose(brief, span, *, num_predict, timeout, previous=()):
        return ReaderResult("reader", "proposed", (Entry(span.id, sign, scope, None, "expr", body, None),), REPLY)

    return propose


def test_check_6_a_proposal_no_strict_premise_removes_beside_a_generated_candidate_is_never_resolved_known_or_a_premise(tmp_path):
    ran = build(tmp_path, brief=brief_of(S1P, SILENT), declarations=PANTRY, clauses=unattested, propose=proposing("amount == amount"))
    reading = ran.reading("s2.k1")
    assert reading.ending.code == "silent" and reading.ending.status is None  # a generated candidate (NONE) represents the class, beside the proposal
    proposed = [c for c in reading.closed.candidates if "formula" in c.origins]
    assert len(proposed) == 1 and proposed[0].obligation.status == "proposed" and proposed[0].origins == {"formula"}
    beside = [c for c in reading.closed.candidates if "generated" in c.origins and c.id in reading.closed.survivors]
    assert beside and proposed[0].id in reading.closed.survivors  # no strict premise removes the proposal; a generated candidate sits beside it
    assert not any(proposed[0].id in p.affirms for p in reading.closed.premises)  # the entry's obligation is never a premise
    assert [ob.id for ob in ran.last.obligations] == ["s1.1"]  # only the declared start is known
    assert all(proposed[0].obligation.body != ob.body for ob in state.confirmed(ran.last))


def test_check_6_the_same_with_the_confirmer_confirming_nothing_the_4b_proposed_is_known(tmp_path):
    ran = build(tmp_path, brief=brief_of(S1P, SILENT), declarations=PANTRY, clauses=unattested, propose=proposing("amount == amount"),
                confirm=confirming)
    assert [ob.id for ob in ran.last.obligations] == ["s1.1"] and ran.reading("s2.k1").ending.code == "silent"
    assert len(ran.calls["propose"].calls) == 1 and len(ran.calls["clauses"].calls) == 1


def only_the_4b(tmp_path: Path, stdin: str, **instruments: Any) -> Ran:
    return build(tmp_path, brief="count returns something.", declarations=COUNT, writes=("def count(name: str) -> int:\n    return len(name)\n",),
                 stdin=stdin, clauses=unattested, propose=proposing("result == len(name)", "m.count"), **instruments)


def test_check_6_a_lone_proposal_the_strict_premises_leave_is_proposed_only_and_known_only_when_the_person_answers_yes(tmp_path):
    ran = only_the_4b(tmp_path / "unanswered", "", confirm=confirming)
    reading = ran.reading("s1.k1")
    assert reading.ending.code == "proposed_only" and ran.last.obligations == () and ran.code == 1
    assert [p["ending"] for p in ran.of("closure")] == ["proposed_only"]
    assert len(ran.of("question")) == 1 and "read by the 4B only" in ran.of("question")[0]["text"]
    yes = only_the_4b(tmp_path / "yes", "A\n", confirm=confirming)
    assert [p["ending"] for p in yes.of("closure")] == ["proposed_only", "resolved"]  # proposed_only first, resolved only on the person's yes
    assert (yes.reading("s1.k1").ending.code, yes.reading("s1.k1").ending.status) == ("resolved", "known")
    assert yes.of("answer")[0]["authority"] == "operator" and yes.of("answer")[0]["yes"] is True
    no = only_the_4b(tmp_path / "no", "B\n")
    assert [p["ending"] for p in no.of("closure")][0] == "proposed_only" and no.reading("s1.k1").ending.code != "resolved"
    assert no.of("answer")[0]["yes"] is False and no.last.obligations == ()


def test_check_6_a_proposal_the_sentences_tokens_contradict_is_removed_with_the_cause_of_the_ruling(tmp_path):
    """The sentence names `amount` and states no outcome, so its site is silent and the 4B is asked; its candidate mentions no `amount`."""
    ran = build(tmp_path, brief=brief_of(S1P, "add takes the amount."), declarations=PANTRY, clauses=unattested, propose=proposing("name == name"))
    reading = ran.reading("s2.k1")
    proposed = [c for c in reading.closed.candidates if "formula" in c.origins]
    assert len(proposed) == 1 and len(ran.calls["propose"].calls) == 1 and len(ran.calls["clauses"].calls) == 1
    rows = removed_by(ran, "s2.k1", proposed[0].id, "reader")
    assert [(row[3], row[4]) for row in rows] == [("strict", "mentions has role:amount: the word 'amount' states it")]
    assert reading.ending.code == "silent" and proposed[0].id not in reading.closed.survivors and [ob.id for ob in ran.last.obligations] == ["s1.1"]


# 7. The confirmer no longer decides status.

def pantry_with(tmp_path: Path, confirmer) -> Ran:
    return build(tmp_path, brief=brief_of(S1P, P1, C1), declarations=PANTRY, confirm=confirmer)


def statuses(ran: Ran) -> list[tuple]:
    return [(ob.id, ob.status, ob.body) for ob in ran.last.obligations]


@pytest.fixture(scope="module")
def confirmer_runs(tmp_path_factory):
    root = tmp_path_factory.mktemp("confirmers")
    return {"confirmed": pantry_with(root / "a", confirming), "abstained": pantry_with(root / "b", abstaining),
            "addition": pantry_with(root / "c", dissenting_on("[s2.1]"))}


def test_check_7_the_obligations_and_statuses_are_the_same_whatever_the_confirmer_says(confirmer_runs):
    reference = statuses(confirmer_runs["confirmed"])
    assert reference and all(status == "known" for _id, status, _body in reference)
    assert statuses(confirmer_runs["abstained"]) == reference and statuses(confirmer_runs["addition"]) == reference
    for ran in confirmer_runs.values():
        no_4b(ran)
        assert len(ran.calls["confirm"].calls) == 1  # one per unit


def test_check_7_an_attested_addition_is_a_doubt_and_the_site_stays_resolved_the_tokens_decide(confirmer_runs):
    dissent, plain = confirmer_runs["addition"], confirmer_runs["confirmed"]
    assert plain.of("doubt") == [] and [(d["site"], d["kind"]) for d in dissent.of("doubt")] == [("s2.k1", "addition")]
    reading = dissent.reading("s2.k1")
    assert reading.ending.code == "resolved" and reading.ending.status == "known" and len(reading.doubts) == 1
    assert "s2.k1.read" not in [p.id for p in reading.closed.premises]  # the reader's whole reading is withdrawn: the tokens decide
    assert dissent.obligation("s2.1").body == plain.obligation("s2.1").body


# 8. Closure is independent of order.

def test_check_8_every_ordering_of_six_premises_of_one_site_and_of_the_candidates_gives_one_closed(tmp_path):
    started = test_run.made(tmp_path, brief_of(S1L, L1, C1, extra="\n" + CROSSING), LEDGER)
    assert test_run.drive(started) is None
    site = next(s for found in started.sites.values() for s in found if s.id == "s2.k1")
    brief, lexicon, ceiling = run._closure_brief(started), run._lexicon_of(started), started.options.ceiling.value
    hood = run._hood(started, site, brief, lexicon, ceiling)
    examples = tuple(ob for item in started.examples for ob in item.obligations)
    key = "required|True|(entries@after == put(entries@before, name, amount))"
    started.site_answers.append((site.id, key, True, "operator", None))  # the person's answer, beside the example's premise
    premises = run._site_premises(started, site, brief, lexicon, hood, examples, True)
    by_source: dict[str, list] = {}
    for premise in premises:
        by_source.setdefault(premise.source, []).append(premise)
    six = [by_source["sorts"][0], *by_source["reader"][:3], by_source["example"][0], by_source["answer"][0]]
    assert len(six) == 6 and len({p.id for p in six}) == 6
    snapshot = reading_types.Snapshot(brief, examples, (), ceiling)
    baseline = reading_closure.close(site.id, hood.candidates, tuple(six), snapshot)
    assert baseline.survivors and len(baseline.removals) > 10
    for candidates in (hood.candidates, tuple(reversed(hood.candidates)), tuple(sorted(hood.candidates, key=lambda c: c.key))):
        for order in itertools.permutations(six):
            assert reading_closure.close(site.id, candidates, order, snapshot) == baseline


@pytest.mark.xfail(strict=True, reason=(
    "not as written: check 8's frozen text names six premises of one site with two sorts-type premises; the run's premise builder gives a site "
    "one `sorts` premise (and the reader's token rulings), so the six are the sorts premise, three token rulings, an example and an answer. "
    "The module is not changed."))
def test_check_8_the_six_premises_hold_two_sorts_type_premises(tmp_path):
    started = test_run.made(tmp_path, brief_of(S1L, L1, C1, extra="\n" + CROSSING), LEDGER)
    assert test_run.drive(started) is None
    site = next(s for found in started.sites.values() for s in found if s.id == "s2.k1")
    brief, lexicon, ceiling = run._closure_brief(started), run._lexicon_of(started), started.options.ceiling.value
    hood = run._hood(started, site, brief, lexicon, ceiling)
    examples = tuple(ob for item in started.examples for ob in item.obligations)
    premises = run._site_premises(started, site, brief, lexicon, hood, examples, True)
    assert len([p for p in premises if p.source == "sorts"]) == 2


def test_check_8_two_runs_of_the_same_brief_give_a_byte_identical_record_of_the_closures(tmp_path):
    first = build(tmp_path / "a", brief=brief_of(S1P, P1, C1), declarations=PANTRY)
    second = build(tmp_path / "b", brief=brief_of(S1P, P1, C1), declarations=PANTRY)
    dump = lambda ran: json.dumps(ran.of("closure"), sort_keys=True)
    assert first.of("closure") and dump(first) == dump(second)
    assert [e["payload"] for e in first.entries if e["kind"] == "closure"] == [e["payload"] for e in second.entries if e["kind"] == "closure"]


# 9. The earlier phases' acceptance still passes, or each change is listed.

ACCEPTANCE_FILES = ("test_acceptance.py", "test_contract_acceptance.py", "test_two_sign_acceptance.py", "test_reader_register_acceptance.py",
                    "test_state_acceptance.py")


def test_check_9_the_code_table_counts_137_and_the_five_acceptance_files_build_no_reviewer():
    assert len(codes.TABLE) == 137
    import dataclasses

    assert not {"review", "review_abstention"} & {f.name for f in dataclasses.fields(run.Instruments)}
    for name in ACCEPTANCE_FILES:
        source = (Path(__file__).parent / name).read_text(encoding="utf-8")
        assert "review=" not in source and "ReviewResult" not in source, name
