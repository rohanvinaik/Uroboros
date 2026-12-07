"""Acceptance of Phase 2C (docs/BUILD_SPEC.md, Acceptance of Phase 2C), written by 2C unit 25: checks 1, 2, 3, 3b, 3c and 4, and the
consistency check (the spec's 5), on every run here. The spec's last item, the procedure on a live 4B (its 6), is the lead's and is not here.

Deterministic, in the manner of tests/test_acceptance.py and tests/test_two_sign_acceptance.py. Scripted: the 4B's readings and its
clauses, the per-span reviewer and the abstention check, the confirmer's chat (so the real confirmer parses its reply and checks its
quotes) and the writer. Real: the deterministic reader, over the fixture lexicon (tests/gse_code_fixtures.py: no check depends on the
seed's entries, which unit 15a tests on their own; the clauses read is given the fixture lexicon too), the example compiler, the example
check, the restatement, the confirmer's parse and quote check, the solver, the partition, the planner, the renderers, the observer, the
record and the report. --no-detective. Each check asserts on <out>/record/run.jsonl, the episode and the report.

A check that the built system does not satisfy as the spec words it is a strict xfail naming what differs; the module is not changed."""

import functools
import io
import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any
from unittest import mock

import pytest

import ladder_fakes
from gse_code_fixtures import fixture_lexicon
from test_acceptance import REPLY, Built, reading, silent_banks
from test_two_sign_acceptance import assert_consistent, recorded_drive
from uroboros import clauses as clauses_module
from uroboros import cli, gse_code, gse_reader, model_client, proposal_expr, restatement, run, state, writer
from uroboros import confirm as confirm_module
from uroboros.checker import Entry
from uroboros.obligations import Obligation, Provenance
from uroboros.reader import ReaderResult
from uroboros.review import ReviewResult
from uroboros.scope import Scope, Unit

# The harness.

REASON = "CONFIRMER-REASON-SENTINEL: the reader must never be shown this"  # a dissent's reason is kept in the record only


@dataclass(frozen=True)
class Ran(Built):
    """A run of cli.main: what test_acceptance.Built holds, with the State the controller first assembled, the State it finished on, and
    the calls the instruments received (by instrument name)."""
    first: Any = None
    last: Any = None
    calls: Any = None


class Calls:
    """Wraps an instrument: keeps its calls, in order."""

    def __init__(self, fn):
        self.fn = fn
        self.calls: list[tuple] = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return self.fn(*args, **kwargs)


def confirming_review(brief, span, obligation, *, num_predict, timeout, gse=None):
    return ReviewResult("reviewer", "confirmed", "supplied", REPLY)


def confirming_abstention(brief, span, *, num_predict, timeout):
    return ReviewResult("reviewer", "confirmed", "supplied", REPLY)


def never(name: str):
    def fail(*args, **kwargs):
        raise AssertionError(f"{name} must not be called")

    return fail


class Confirmer(Calls):
    """The real confirmer (its reply parsed, its quotes checked) over a scripted chat. decide(restatement_text) is the reply's JSON, as a
    dict of the schema's fields; the messages the chat was sent are kept."""

    def __init__(self, decide):
        self.messages: list[str] = []

        def chat(messages, *, num_predict, timeout, format=None, think=None):
            user = messages[-1]["content"]
            self.messages.append(json.dumps(messages))
            text = user.split("\n\nRestatement of ", 1)[1].split(":\n", 1)[1]
            return model_client.Reply("replied", json.dumps(decide(text)), "stop", None, None, {}, None)

        super().__init__(functools.partial(confirm_module.confirm, chat=chat))


def verdict(decision: str = "confirm", kind: str | None = None, brief_quote: str | None = None, restatement_quote: str | None = None) -> dict:
    return {"decision": decision, "kind": kind, "brief_quote": brief_quote, "restatement_quote": restatement_quote, "reason": REASON}


def confirms(text: str) -> dict:
    return verdict()


def line_with(text: str, marker: str) -> str | None:
    """The numbered line of a restatement that carries the marker (an obligation id such as [s1.3]), or None."""
    return next((line for line in text.splitlines() if marker in line), None)


def dissents_once(kind: str, **quotes: Any):
    """A reply that dissents with the given quotes the first time it is asked and confirms after."""
    asked: list[int] = []

    def decide(text: str) -> dict:
        if asked:
            return verdict()
        asked.append(1)
        chosen: dict[str, Any] = {name: (value(text) if callable(value) else value) for name, value in quotes.items()}
        return verdict("dissent", kind, **chosen)

    return decide


def addition_on(marker: str):
    """Dissent `addition` the first time the restatement has a line with the marker (an obligation id in brackets, or the start of a
    span's, "[s1."), quoting that line; confirm every other restatement."""
    done: list[int] = []

    def decide(text: str) -> dict:
        quote = line_with(text, marker)
        if quote is None or done:
            return verdict()
        done.append(1)
        return verdict("dissent", "addition", restatement_quote=quote)

    return decide


def build(tmp_path: Path, *, module: str, brief: str, declarations: str, writes: list[str], readings: dict | None = None,
          stdin: str = "", ceiling: int = 150, **instruments: Any) -> Ran:
    """One run of cli.main with the real deterministic reader over the fixture lexicon, and everything a model would say scripted: the
    4B's readings (`readings`, a sentence to its entries; none for any other), its clauses (unattested), the per-span reviewer
    (confirms), the abstention check (dissents) and the confirmer (confirms), each replaceable by an instrument; --no-detective. The
    consistency check is held on every run."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "brief.txt").write_text(brief, encoding="utf-8")
    (tmp_path / "decls.py").write_text(declarations, encoding="utf-8")
    out = tmp_path / "out"
    replies = list(writes)
    requests: list[str] = []
    readings = readings or {}

    def propose(brief_, span, *, num_predict, timeout, previous=()):
        found = tuple(Entry(span.id, sign, scope, None, form, body, when) for sign, scope, form, body, when in readings.get(span.text, ()))
        return ReaderResult("reader", "proposed" if found else "abstained", found, REPLY)

    def write(request, slots, *, num_predict, timeout):
        requests.append(request)
        text = replies.pop(0) if len(replies) > 1 else replies[0]
        return writer._extract(model_client.Reply("replied", f"```python\n{text}```", "stop", None, None, {}, None), slots)

    def dissenting(brief_, span, *, num_predict, timeout):
        return ReviewResult("reviewer", "dissent", "supplied", REPLY)

    given = {"propose": propose, "review": confirming_review, "review_abstention": dissenting, "clauses": ladder_fakes.unattested_clauses,
             "confirm": Confirmer(confirms), **instruments}
    wrapped = {name: fn if isinstance(fn, Calls) else Calls(fn) for name, fn in given.items()}
    base = cli.real_instruments()
    tools = run.Instruments(**{**base.__dict__, "write": write, "read_gse": lambda text, *, timeout: gse_reader.GseResult("unread", (), "supplied"),
                               **ladder_fakes.defaults(), "read_code": functools.partial(gse_code.read_span, lexicon=fixture_lexicon()),
                               **silent_banks(), **wrapped})
    argv = ["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module", module,
            "--out", str(out), "--ceiling", str(ceiling), "--authority", "operator", "--test-timeout", "5", "--no-detective"]
    stdout = io.StringIO()
    finished: list = []
    firsts: list = []
    assemble = run.assemble

    def first_assembled(r):
        found = assemble(r)
        if not firsts:
            firsts.append(found)
        return found

    fixture_clauses = functools.partial(clauses_module.read_clauses, lexicon=fixture_lexicon())
    with mock.patch.object(run, "drive", recorded_drive(finished)), mock.patch.object(run, "assemble", first_assembled), \
            mock.patch.object(clauses_module, "read_clauses", fixture_clauses):
        code = cli.main(argv, stdin=io.StringIO(stdin), stdout=stdout, instruments=tools)
    ran = Ran(code, out, stdout.getvalue(), tuple(requests), firsts[0] if firsts else None, finished[-1] if finished else None, wrapped)
    for final in finished:
        assert_consistent(final)
    if out.exists() and (out / "record" / "run.jsonl").exists():
        assert_contract_consistent(ran, brief, wrapped)
    return ran


# The consistency check (the spec's 5), on every run of the checks.

def assert_contract_consistent(ran: Ran, brief: str, calls: dict) -> None:
    entries = ran.entries
    replies = [(i, e["payload"]) for i, e in enumerate(entries) if e["kind"] == "reply"]
    confirmations = [(i, e["payload"]) for i, e in enumerate(entries) if e["kind"] == "confirmation"]
    # No reader.propose call and no review.review call for a span the first two rungs read (a confirmer's dissent that names the
    # span sends it down, and then the formula rung reads it).
    formula = [(i, p) for i, p in replies if p.get("source") == "reader"]
    assert len(calls["propose"].calls) == len(formula), "a propose call with no formula-rung reply, or the reverse"
    assert len(calls["review"].calls) == sum(len(p.get("reviews") or ()) for _i, p in formula)
    for i, p in formula:
        before = [q for j, q in replies if j < i and q.get("span") == p["span"] and q.get("source") in ("code_reader", "clauses")]
        stood = bool(before) and before[-1]["code"] in ("read", "proposed")
        sent_down = any(j < i and p["span"] in q["spans"] and q["code"] not in ("confirmed", "carried") for j, q in confirmations)
        assert not stood or sent_down, f"the formula rung read {p['span']}, which the first two rungs had read"
    # Every confirmation entry's digest is the digest of the restatement text of its unit at that time.
    asked = [(args[1], args[2]) for args, _kw in calls["confirm"].calls]
    held = [p for _i, p in confirmations if p["source"] == "confirmer"]
    assert [(p["unit"], p["digest"]) for p in held] == [(unit, text.digest) for unit, text in asked]
    assert all(text.digest == restatement.digest_of(text.text) for _unit, text in asked)
    # The brief's words are the second section of every writer request.
    heading = "The brief, in the person's own words (read-only; the checks below come from it):\n```text\n" + brief.rstrip() + "\n```\n\n"
    for request in ran.requests:
        assert request.split("\n\n", 1)[1].startswith(heading), request[:300]
    # The reason of a dissent is in no message to a model; no Raised object is in a text sent to a model or shown to the person.
    sent = [json.dumps(calls[name].calls, default=repr) for name in ("propose", "review", "review_abstention", "clauses")]
    sent += [*ran.requests, *getattr(calls["confirm"], "messages", [])]
    assert not [text for text in sent if REASON in text]
    assert "Raised(" not in "\n".join(sent) and "Raised(" not in ran.stdout
    # The record has no answer that no question preceded.
    kinds = [e["kind"] for e in entries]
    assert kinds.count("answer") <= kinds.count("question")
    for i, kind in enumerate(kinds):
        if kind == "answer":
            assert "question" in kinds[:i]


# Helpers for what the records hold.

def replies_of(ran: Ran, source: str, span: str | None = None) -> list[dict]:
    return [p for p in ran.of("reply") if p.get("source") == source and (span is None or p.get("span") == span)]


def confirmations_of(ran: Ran, source: str | None = None) -> list[dict]:
    return [p for p in ran.of("confirmation") if source is None or p["source"] == source]


def final_obligations(ran: Ran) -> dict[str, str]:
    return {ob.id: ob.status for ob in ran.last.obligations}


def region_at(ran: Ran, **assignment):
    return [r for r in ran.last.partition.regions if dict(r.probe.assignment) == assignment]


def question_texts(ran: Ran) -> list[str]:
    return [q["text"] for q in ran.of("question")]


NO_MODEL: dict[str, Any] = {name: never(name) for name in ("propose", "review", "review_abstention", "clauses", "confirm")}

# Check 1 (c). Every example in a brief becomes a known obligation with no model call.

PRICE_DECLARATIONS = "def price_after(price: int, percent_off: int, coupon: int) -> int: ...\n"
PRICE_EXAMPLES = ">>> price_after(1000, 10, 50)\n850\n\n>>> price_after(999, 15, 0)\n850\n"
PRICE_WRITE = ("def price_after(price: int, percent_off: int, coupon: int) -> int:\n"
               "    return max(0, price - price * percent_off // 100 - coupon)\n")
STACK_DECLARATIONS = "class MinStack:\n    def push(self, x: int) -> None: ...\n    def size(self) -> int: ...\n"
STACK_EXAMPLES = ">>> s.push(5)\n>>> s.size()\n1\n"
STACK_WRITE = ("class MinStack:\n    def __init__(self) -> None:\n        self.items = []\n\n"
               "    def push(self, x: int) -> None:\n        self.items.append(x)\n\n"
               "    def size(self) -> int:\n        return len(self.items)\n")


@pytest.fixture(scope="module")
def price_ran(tmp_path_factory):
    return build(tmp_path_factory.mktemp("price"), module="shop", brief=PRICE_EXAMPLES, declarations=PRICE_DECLARATIONS, writes=[PRICE_WRITE], **NO_MODEL)


def test_check_1_a_brief_of_examples_only_is_known_from_the_first_state_with_no_model_call(price_ran):
    ran = price_ran
    assert ran.code == 0, ran.stdout
    assert [e["kind"] for e in ran.entries[:2]] == ["ceiling", "examples"]
    assert ran.of("examples")[0]["blocks"] == [
        {"id": "x1", "line": 1, "code": "compiled", "obligation": "x1"}, {"id": "x2", "line": 4, "code": "compiled", "obligation": "x2"}]
    assert [(ob.id, ob.status) for ob in ran.first.obligations] == [("x1", "known"), ("x2", "known")]
    assert [ob.id for ob in state.confirmed(ran.first)] == ["x1", "x2"] and ran.first.readings == ()
    assert not [e for e in ran.entries if e["kind"] in ("confirmation", "question", "answer")]
    assert all(not c.calls for name, c in ran.calls.items()), "no instrument that a model stands behind was called"


def test_check_1_the_enrolled_tests_are_the_examples_and_the_point_examples_are_in_the_solvers_premises(price_ran):
    ran = price_ran
    held = ran.of("request")[0]["enforcement"]
    seen = {o["test_id"]: o["obligation_id"] for o in ran.of("observation")}
    assert held["tests"] and set(held["tests"]) == set(seen) and set(seen.values()) <= {"x1", "x2"}
    assert "shop.price_after(1000, 10, 50)" in held["pytest_source"] and "assert (result == 850)" in held["pytest_source"]
    assert all(o["code"] == "passed" for o in ran.of("observation"))
    pinned = [r for r in ran.last.partition.regions if "x1" in r.deciding]
    assert pinned and {r.code for r in pinned} == {"dof_plus"} and pinned[0].allowed == (850,)
    assert dict(pinned[0].signs)["x1"] == "positive" and dict(pinned[0].probe.assignment) == {"price": 1000, "percent_off": 10, "coupon": 50}
    assert "max(0, price" in ran.delivered("shop")


@pytest.mark.xfail(strict=True, reason="at the ceiling this file runs at (150) the plan enrols the test of the first example only: a point example is a "
                   "test of its own only where it separates a rival, so the second example (999, 15, 0) -> 850 is a known obligation with "
                   "no enrolled test; with the examples (1000, 10, 50) and (100, 0, 500) and a ceiling of 20000 both were enrolled")
def test_check_1_every_example_has_an_enrolled_test_at_its_own_inputs(price_ran):
    seen = {o["obligation_id"] for o in price_ran.of("observation")}
    assert seen == {"x1", "x2"}


def test_check_1_a_method_example_with_the_receiver_implicit_is_a_known_history_with_no_model_call(tmp_path):
    ran = build(tmp_path, module="min_stack", brief=STACK_EXAMPLES, declarations=STACK_DECLARATIONS, writes=[STACK_WRITE], **NO_MODEL)
    assert ran.code == 0, ran.stdout
    assert ran.of("examples")[0]["blocks"] == [{"id": "x1", "line": 1, "code": "compiled", "obligation": "x1"}]
    assert [(ob.id, ob.status, type(ob).__name__) for ob in ran.first.obligations] == [("x1", "known", "HistoryObligation")]
    held = ran.of("request")[0]["enforcement"]
    assert "s = min_stack.MinStack()" in held["pytest_source"] and "s.push(5)" in held["pytest_source"]
    assert held["tests"] == [o["test_id"] for o in ran.of("observation")] and held["tests"]
    assert [r.code for r in ran.last.partition.regions if "x1" in r.deciding] == ["dof_plus"]
    assert all(not c.calls for c in ran.calls.values())


def test_check_1_a_refused_example_exits_2_and_writes_no_record(tmp_path, capsys):
    (tmp_path / "brief.txt").write_text(PRICE_EXAMPLES + '\n>>> price_after("1000", 10, 50)\n850\n', encoding="utf-8")
    (tmp_path / "decls.py").write_text(PRICE_DECLARATIONS, encoding="utf-8")
    out = tmp_path / "out"
    tools = run.Instruments(**{**cli.real_instruments().__dict__, **NO_MODEL})
    code = cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module", "shop",
                     "--out", str(out), "--ceiling", "150", "--authority", "operator", "--no-detective"],
                    stdin=io.StringIO(""), stdout=io.StringIO(), instruments=tools)
    assert code == 2 and not out.exists()
    assert "brief line 7: type_mismatch:" in capsys.readouterr().err


# Check 2 (a). Prices and coupons.

CORPUS = Path(__file__).resolve().parents[1] / "experiments" / "stress-20261205" / "tasks" / "discount_price"
S1 = "Prices and coupons are whole cents."
S2 = "The percent off is a whole number from 0 to 100."
S3 = "The percentage is taken off the price first, and then the coupon is taken off what is left."
S4 = "The amount taken off by the percentage is rounded down to a whole cent."
S5 = "The result is never below zero."
PRICE_SCOPE = "discount_price.price_after"
PILOT_MISS = "result == price - price * percent_off // 100 - coupon"
DISCOUNT_READINGS = {
    S2: [reading("required", PRICE_SCOPE, "expr", "percent_off >= 0 and percent_off <= 100")],
    S3: [reading("required", PRICE_SCOPE, "expr", PILOT_MISS)],
    S5: [reading("required", PRICE_SCOPE, "expr", "result >= 0")],
}
DISCOUNT_WRITE = "def price_after(price: int, percent_off: int, coupon: int) -> int:\n    return max(0, price - price * percent_off // 100 - coupon)\n"


def abstaining_clauses_for(text: str):
    def clauses(brief, span, *, num_predict, timeout, previous=()):
        code = "abstained" if span.text == text else "unattested"
        return clauses_module.ClausesResult(clauses_module.SOURCE, code, (), REPLY)

    return clauses


def proposing_the_miss_once_for_sentence_1(readings: dict):
    """The formula rung's reader: sentence 1 the pilot's own miss the first time and an abstention after; the others as `readings`."""
    asked: list[str] = []

    def propose(brief, span, *, num_predict, timeout, previous=()):
        entries = readings.get(span.text, ())
        if span.text == S1:
            asked.append(span.id)
            entries = [reading("required", PRICE_SCOPE, "expr", PILOT_MISS)] if len(asked) == 1 else ()
        found = tuple(Entry(span.id, sign, scope, None, form, body, when) for sign, scope, form, body, when in entries)
        return ReaderResult("reader", "proposed" if found else "abstained", found, REPLY)

    return propose


def abstention_check_dissenting_once():
    """The abstention check: dissent the first time a span's abstention is judged, confirm after."""
    seen: list[str] = []

    def judge(brief, span, *, num_predict, timeout):
        first = span.id not in seen
        seen.append(span.id)
        return ReviewResult("reviewer", "dissent" if first else "confirmed", "supplied", REPLY)

    return judge


def discount_run(tmp_path: Path, decide) -> Ran:
    brief = (CORPUS / "brief.txt").read_text(encoding="utf-8")
    declarations = (CORPUS / "decl.py").read_text(encoding="utf-8")
    return build(tmp_path, module="discount_price", brief=brief, declarations=declarations, writes=[DISCOUNT_WRITE], ceiling=40,
                 clauses=abstaining_clauses_for(S1), propose=proposing_the_miss_once_for_sentence_1(DISCOUNT_READINGS),
                 review_abstention=abstention_check_dissenting_once(), confirm=Confirmer(decide))


@pytest.fixture(scope="module")
def discount_dissented(tmp_path_factory):
    return discount_run(tmp_path_factory.mktemp("discount_dissented"), addition_on("[s1."))


@pytest.fixture(scope="module")
def discount_confirmed(tmp_path_factory):
    return discount_run(tmp_path_factory.mktemp("discount_confirmed"), confirms)


def test_check_2_no_span_of_the_brief_is_read_by_the_first_two_rungs_so_the_formula_rung_reads_them_all(discount_dissented):
    """The fixture lexicon refuses every one of the five sentences (the code reader, rung 1); the clauses (rung 2) abstain for sentence 1
    and are unattested for the others; the formula rung (the 4B's proposal, then the checker and the per-span reviewer) reads sentences
    2, 3 and 5, abstains for 4, and reads sentence 1 as the pilot's miss on its second read."""
    ran = discount_dissented
    spans = ("s1", "s2", "s3", "s4", "s5")
    assert [(p["span"], p["code"]) for p in replies_of(ran, "code_reader")] == [(span, "refused") for span in spans]
    assert [(p["span"], p["code"]) for p in replies_of(ran, "clauses")] == [("s1", "abstained")] + [(span, "unattested") for span in spans[1:]]
    assert [(p["span"], p["code"]) for p in replies_of(ran, "reader")] == [
        ("s2", "proposed"), ("s3", "proposed"), ("s4", "abstained"), ("s5", "proposed"), ("s1", "proposed"), ("s4", "abstained"), ("s1", "abstained")]
    assert {r.span_id: r.rung for r in ran.last.readings} == {span: "formula" for span in spans}


def test_check_2_the_confirmer_removes_sentence_1_with_an_attested_quote_and_the_run_asks_the_collision_question(discount_dissented):
    ran = discount_dissented
    assert [(p["source"], p["code"]) for p in confirmations_of(ran)] == [("confirmer", "confirmed"), ("confirmer", "addition")]
    dissent = confirmations_of(ran)[1]
    assert dissent["spans"] == ["s1"] and dissent["restatement_quote"].startswith("1. [s1.1] For discount_price.price_after")
    assert dissent["acts"]["obligations"] == ["s1.1"] and dissent["acts"]["spans"] == ["s1"] and dissent["broad"] == []
    assert not [i for i in final_obligations(ran) if i.startswith("s1.")], "the run holds no obligation from sentence 1"
    assert final_obligations(ran) == {"x1": "known", "s2.1": "known", "s3.1": "known", "s5.1": "known"}
    final_digest = confirmations_of(ran)[0]["digest"]
    assert [c.digest for c in ran.last.confirmations if c.result.code == "confirmed"] == [final_digest], \
        "the first confirmation stands at the digest the unit has again: no second call is needed"
    assert not ran.of("answer") and ran.of("question"), "no answer, and the run asks"
    asked = ran.of("question")[0]["text"]
    assert "allows no outcome for these calls" in asked and "returns 0" in asked
    assert "Raised(" not in asked


def test_check_2_with_the_confirmer_confirming_at_once_the_obligation_from_sentence_1_is_known(discount_confirmed):
    """The pilot's miss, which the confirmer's dissent removes above, is known when the confirmer confirms: the confirmer is what removes it."""
    ran = discount_confirmed
    assert [(p["source"], p["code"]) for p in confirmations_of(ran)] == [("confirmer", "confirmed"), ("confirmer", "confirmed")]
    obligations = {ob.id: ob for ob in ran.last.obligations}
    assert obligations["s1.1"].status == "known" and obligations["s1.1"].body == obligations["s3.1"].body
    assert len(ran.calls["confirm"].calls) == 2


def test_check_2_with_the_confirmer_confirming_at_once_the_first_question_is_at_100_100_100_and_no_reading_of_it_returns_0(discount_confirmed):
    """The pilot's miss still holds as a third premise, so every rival to the collision still allows no outcome there; with it removed
    (above) the question has the reading that returns 0, at the probe (0, 0, 100). The probe the first ask is at depends on the path."""
    asked = discount_confirmed.of("question")[0]["text"]
    assert asked.startswith("discount_price.price_after(price=100, percent_off=100, coupon=100)\n") and "returns 0" not in asked
    assert asked.count("allows no outcome for these calls") == 3


def prose_and_examples(ran: Ran) -> tuple[tuple, tuple]:
    return (tuple(ob for ob in ran.last.obligations if not ob.id.startswith("x")), tuple(ob for ob in ran.last.obligations if ob.id.startswith("x")))


@pytest.mark.xfail(strict=True, reason="the corpus brief of discount_price puts its six `>>>` lines in one block (no blank line between them), "
                   "which the example compiler makes one history example, x1; the example check finds nothing to say of a function-scoped "
                   "reading against a history example, so there is no `consistent` finding at (1000, 50, 600) as the spec's parenthesis "
                   "says: the examples are tests, and not point premises of the solver")
def test_check_2_the_example_check_passes_the_readings_of_sentences_1_3_and_5_as_consistent(discount_confirmed):
    from uroboros import example_check

    ran = discount_confirmed
    prose, examples = prose_and_examples(ran)
    found = example_check.check(prose, examples, ran.last.brief, 40)
    assert [(f.example_id, f.code) for f in found] == [("x1", "consistent")]


@pytest.mark.xfail(strict=True, reason="the first ask of the run, once sentence 1 is removed, is at (price=0, percent_off=0, coupon=100) and has the "
                   "reading that returns 0 (C) there; the partition has no region at (100, 100, 100). (100, 100, 100) is the first ask only "
                   "on the path where the confirmer confirms at once, and there no reading of the question returns 0")
def test_check_2_the_first_question_is_at_the_witness_100_100_100(discount_dissented):
    ran = discount_dissented
    assert ran.of("question")[0]["text"].startswith("discount_price.price_after(price=100, percent_off=100, coupon=100)\n")


# Check 3 (b). Changing the contract changes what is derived, tested and repaired, on a variation the system has not seen.

BAND_DECLARATIONS = "def band(n: int) -> int: ...\n"
BAND_A = "If n is under 10, the result is 5; otherwise, the result is 7.\n\n>>> band(11)\n7\n"
BAND_B = "If n is under 12, the result is 5; otherwise, the result is 7.\n\n>>> band(11)\n5\n"
BAND_WRITE_A = "def band(n: int) -> int:\n    return 5 if n < 10 else 7\n"
BAND_WRITE_B = "def band(n: int) -> int:\n    return 5 if n < 12 else 7\n"


def band_run(tmp_path: Path, brief: str, *writes: str, **instruments: Any) -> Ran:
    return build(tmp_path, module="band", brief=brief, declarations=BAND_DECLARATIONS, writes=list(writes), **{**NO_PROPOSAL, **instruments})


NO_PROPOSAL: dict[str, Any] = {name: never(name) for name in ("propose", "review", "review_abstention", "clauses")}


@pytest.fixture(scope="module")
def band_a(tmp_path_factory):
    return band_run(tmp_path_factory.mktemp("band_a"), BAND_A, BAND_WRITE_A)


@pytest.fixture(scope="module")
def band_b(tmp_path_factory):
    return band_run(tmp_path_factory.mktemp("band_b"), BAND_B, BAND_WRITE_B)


def test_check_3_the_restatements_differ_in_the_changed_clause_only(band_a, band_b):
    first, second = (ran.calls["confirm"].calls[0][0][2].text for ran in (band_a, band_b))
    assert first != second and first.replace("10", "12") == second
    assert "10" in first and "12" in second and "12" not in first and "10" not in second


def test_check_3_the_obligations_applicability_the_tests_and_the_writer_request_differ(band_a, band_b):
    applicability_a, applicability_b = (next(ob for ob in ran.last.obligations if ob.id == "s1.1").applicability for ran in (band_a, band_b))
    assert applicability_a != applicability_b
    assert "Lit(value=10)" in repr(applicability_a) and "Lit(value=12)" in repr(applicability_b)
    held_a, held_b = (ran.of("request")[0]["enforcement"]["pytest_source"] for ran in (band_a, band_b))
    assert "band.band(10)" in held_a and "band.band(10)" not in held_b and "band.band(12)" in held_b and "band.band(12)" not in held_a
    request_a, request_b = band_a.requests[0], band_b.requests[0]
    assert BAND_A.rstrip() in request_a and BAND_B.rstrip() in request_b
    assert BAND_B.rstrip() not in request_a and BAND_A.rstrip() not in request_b
    assert request_a != request_b
    assert "result = band.band(10)\nassert (result == 7)" in request_a and "result = band.band(12)\nassert (result == 7)" in request_b
    assert band_a.code == band_b.code == 0


@pytest.mark.xfail(strict=True, reason="the tests the plan enrols for the second brief are at n = 5, 12 and 13: none at n = 11, the changed "
                   "example's own input (a point example is a known obligation but not a test of its own unless it separates a rival), so "
                   "the writer right for the first brief is delivered by the second, unrefused and unrepaired")
def test_check_3_a_writer_right_for_the_first_brief_is_refused_by_the_second_and_repaired_by_a_request_naming_the_step(tmp_path):
    ran = band_run(tmp_path, BAND_B, BAND_WRITE_A, BAND_WRITE_B)
    assert ran.code == 0 and len(ran.requests) == 2
    assert [o["code"] for o in ran.of("observation") if o["code"] != "passed"] == ["contradicted"]
    assert ran.of("request")[1]["enforcement"]["step"] is not None


# Check 3b. A reading that contradicts an example is refused, by the solver, with no model.

CONTRADICTED = "If n is under 12, the result is 5.\n\n>>> band(11)\n7\n"
SENTENCE = "If n is under 12, the result is 5."
READ_AS_THE_EXAMPLE_ALLOWS = [reading("required", "band.band", "expr", "result == 5", "n < 10"), reading("required", "band.band", "expr", "result == 7", "n >= 10")]


def refused_then_read_as_the_example_allows(tmp_path: Path) -> Ran:
    """The sentence is read by the deterministic reader as n < 12 -> 5, which the example band(11) -> 7 contradicts; the clauses rung is
    unattested, and the formula rung reads the sentence as n < 10 -> 5 and n >= 10 -> 7, which the example allows."""
    def propose(brief, span, *, num_predict, timeout, previous=()):
        found = tuple(Entry(span.id, sign, scope, None, form, body, when) for sign, scope, form, body, when in READ_AS_THE_EXAMPLE_ALLOWS)
        return ReaderResult("reader", "proposed", found, REPLY)

    return band_run(tmp_path, CONTRADICTED, BAND_WRITE_A, propose=propose, clauses=ladder_fakes.unattested_clauses, review=confirming_review)


@pytest.fixture(scope="module")
def contradicted(tmp_path_factory):
    return refused_then_read_as_the_example_allows(tmp_path_factory.mktemp("contradicted"))


def test_check_3b_a_reading_that_contradicts_an_example_is_refused_naming_its_lines_and_the_confirmer_is_not_called_on_that_pass(contradicted):
    ran = contradicted
    assert replies_of(ran, "code_reader")[0]["code"] == "read" and replies_of(ran, "code_reader")[0]["obligations"] == ["s1.1"]
    refusal = confirmations_of(ran)[0]
    assert (refusal["source"], refusal["code"], refusal["spans"], refusal["unit"]) == ("example_check", "contradicts_example", ["s1"], "band.band")
    assert "contradicts the example at brief line 3" in refusal["reason"]
    assert [p["source"] for p in confirmations_of(ran)] == ["example_check", "confirmer"], "the confirmer is called after the pass, not on it"
    assert len(ran.calls["confirm"].calls) == 1
    assert "under 12" not in ran.calls["confirm"].calls[0][0][2].text.split("The brief:")[0]


def test_check_3b_the_span_moves_to_the_clauses_rung_which_is_shown_the_refusal_in_full(contradicted):
    ran = contradicted
    assert [p["source"] for p in ran.of("reply") if p.get("span") == "s1"][:2] == ["code_reader", "clauses"]
    previous = ran.calls["clauses"].calls[0][1]["previous"]
    assert len(previous) == 1 and "refused: contradicts_example: contradicts the example at brief line 3" in previous[0] and ">>> band(11)" in previous[0]
    assert replies_of(ran, "clauses", "s1")[0]["code"] == "unattested" and ran.last.readings[0].rung == "formula"


def test_check_3b_with_the_sentence_read_as_n_under_10_and_n_at_least_10_it_is_consistent_and_goes_on(contradicted):
    ran = contradicted
    assert ran.code == 0 and final_obligations(ran) == {"x1": "known", "s1.1": "known", "s1.2": "known"}
    assert [(p["source"], p["code"]) for p in confirmations_of(ran)][-1] == ("confirmer", "confirmed")
    assert "result == 5" not in ran.delivered("band") and "5 if n < 10 else 7" in ran.delivered("band")


def test_check_3b_a_point_example_pins_its_input_and_its_partition_class_is_dof_plus(band_a):
    at_eleven = region_at(band_a, n=11)
    assert len(at_eleven) == 1 and at_eleven[0].code == "dof_plus" and at_eleven[0].allowed == (7,)
    assert "x1" in at_eleven[0].deciding and dict(at_eleven[0].signs)["x1"] == "positive"


COLLIDING = "If n is under 12, the result is 5.\nIf n is over 10, the result is 7.\n\n>>> band(11)\n7\n"


def test_check_3b_an_example_against_a_prose_collision_reaches_the_repair_question_and_the_example_yields_is_among_the_rivals(tmp_path):
    ran = band_run(tmp_path, COLLIDING, BAND_WRITE_A, stdin="")
    assert [r.code for r in region_at(ran, n=11)] == ["collision"]
    assert [p["code"] for p in confirmations_of(ran, "example_check")] == [] and confirmations_of(ran, "confirmer")
    asked = ran.of("question")
    assert asked and "allows no outcome for these calls" in asked[0]["text"], ran.stdout
    rivals = [rival for _letter, ids in asked[0]["letters"] for rival in ids]
    assert any(rival.startswith("yield_on_region:x1:") for rival in rivals), "the example yields is a rival"
    assert any(rival.startswith("yield_on_region:s1.1:") for rival in rivals)
    assert "C: ((not (n == 11)) or (result == 7)) [x1]" in asked[0]["text"]


# Check 3c. A conditional raise is stated, partitioned, tested and repaired like a returned value.

RAISING = "If n is negative, the function raises ValueError."
UNDER_TEN = "If n is under 10, the result is 5; otherwise, the result is 7."
RESULT_ZERO = "If n is negative, the result is 0."
TRACEBACK_EXAMPLE = "\n>>> band(-1)\nTraceback (most recent call last):\nValueError\n"
SPEC_3C = RAISING + "\n" + UNDER_TEN + "\n" + TRACEBACK_EXAMPLE
BAND_WRITE_RAISING = "def band(n: int) -> int:\n    if n < 0:\n        raise ValueError(n)\n    return 5 if n < 10 else 7\n"
BAND_WRITE_FIVE = "def band(n: int) -> int:\n    return 5 if n < 10 else 7\n"


@pytest.fixture(scope="module")
def spec_3c(tmp_path_factory):
    """The spec's own brief. Its second sentence says 5 at every n under 10, n = -1 included: the run collides there and asks."""
    return band_run(tmp_path_factory.mktemp("spec_3c"), SPEC_3C, BAND_WRITE_RAISING)


def test_check_3c_i_the_example_is_a_known_point_obligation_of_a_raise_and_the_sentence_is_read_by_the_first_rung(spec_3c):
    from uroboros.values import Raised

    ran = spec_3c
    x1 = next(ob for ob in ran.first.obligations if ob.id == "x1")
    assert type(x1) is Obligation and x1.status == "known" and ran.first.readings == ()
    assert repr(x1.body) == "Op(name='eq', args=(Role(name='result', sort='int'), Lit(value=Raised(exception='ValueError'))))"
    assert repr(x1.applicability) == "Op(name='eq', args=(Role(name='n', sort='int'), Lit(value=-1)))"
    assert [(p["span"], p["code"]) for p in replies_of(ran, "code_reader")] == [("s1", "read"), ("s2", "read")]
    s1 = next(ob for ob in ran.last.obligations if ob.id == "s1.1")
    assert (s1.sign, s1.body, s1.status) == (x1.sign, x1.body, "known") and "Lit(value=0)" in repr(s1.applicability) and "'lt'" in repr(s1.applicability)
    assert not ran.calls["propose"].calls and not ran.calls["review"].calls and not ran.calls["clauses"].calls
    assert not any(isinstance(ob.body, Raised) for ob in ran.last.obligations)


@pytest.mark.xfail(strict=True, reason="the spec's own second sentence (`If n is under 10, the result is 5; otherwise, ...`) says 5 at n = -1 "
                   "too, so at n = -1 the partition class is `collision` of s2.1 and the example (and of s1.1 with s2.1 at every probe with n < 0), "
                   "never `dof_plus` with the raise as the one allowed outcome; the run asks and hands back")
def test_check_3c_ii_a_probe_with_n_negative_is_dof_plus_with_the_raise_as_the_one_allowed_outcome(spec_3c):
    from uroboros.values import Raised

    below = [r for r in spec_3c.last.partition.regions if dict(r.probe.assignment)["n"] < 0]
    assert below and {(r.code, r.allowed) for r in below} == {("dof_plus", (Raised("ValueError"),))}


def test_check_3c_ii_a_probe_with_0_at_most_n_under_10_allows_5_in_the_spec_s_own_brief(spec_3c):
    inside = [r for r in spec_3c.last.partition.regions if 0 <= dict(r.probe.assignment)["n"] < 10]
    assert inside and {(r.code, r.allowed) for r in inside} == {("dof_plus", (5,))}


def test_check_3c_iii_a_reading_that_returns_0_for_a_negative_n_contradicts_the_raising_example(tmp_path):
    """The deterministic reader reads the sentence as n < 0 -> 0; the example says band(-1) raises: refused by the solver, with no model,
    and the span goes down to the clauses rung (unattested), then to the formula rung, which abstains, and the abstention is confirmed."""
    ran = band_run(tmp_path, RESULT_ZERO + "\n" + TRACEBACK_EXAMPLE, BAND_WRITE_RAISING, clauses=ladder_fakes.unattested_clauses,
                   review_abstention=confirming_abstention, propose=lambda brief, span, *, num_predict, timeout, previous=():
                   ReaderResult("reader", "abstained", (), REPLY))
    refusal = confirmations_of(ran)[0]
    assert (refusal["source"], refusal["code"], refusal["spans"], refusal["unit"]) == ("example_check", "contradicts_example", ["s1"], "band.band")
    assert "contradicts the example at brief line 3" in refusal["reason"]
    assert replies_of(ran, "code_reader")[0]["obligations"] == ["s1.1"] and not ran.calls["confirm"].calls
    assert [p["source"] for p in ran.of("reply") if p.get("span") == "s1"][:2] == ["code_reader", "clauses"]
    shown = ran.calls["clauses"].calls[0][1]["previous"]
    assert len(shown) == 1 and ">>> band(-1)" in shown[0] and "Traceback (most recent call last):; ValueError" in shown[0] and "Raised(" not in shown[0]


@pytest.fixture(scope="module")
def raise_against_zero(tmp_path_factory):
    return band_run(tmp_path_factory.mktemp("raise_against_zero"), RAISING + "\n" + RESULT_ZERO + "\n", BAND_WRITE_RAISING)


def test_check_3c_iii_with_both_sentences_every_probe_with_n_negative_is_a_collision_and_reaches_the_repair_question(raise_against_zero):
    ran = raise_against_zero
    below = [r for r in ran.last.partition.regions if dict(r.probe.assignment)["n"] < 0]
    assert below and {r.code for r in below} == {"collision"}
    asked = ran.of("question")
    assert asked and "allows no outcome for these calls" in asked[0]["text"]
    text = asked[0]["text"]
    assert "raises ValueError" in text and "returns 0" in text and "Raised(" not in text


@pytest.mark.xfail(strict=True, reason="the spec's brief collides at n < 0 (see 3c ii), so the run asks and hands back before any request: no "
                   "`pytest.raises` test is rendered, no writer is called, and the writer's 5 at n = -1 is neither contradicted nor repaired")
def test_check_3c_iv_the_raise_test_is_rendered_with_pytest_raises_and_a_return_of_5_is_contradicted_and_repaired(tmp_path):
    ran = band_run(tmp_path, SPEC_3C, BAND_WRITE_FIVE, BAND_WRITE_RAISING)
    assert "with pytest.raises(ValueError):\n    band.band(-1)" in ran.requests[0]
    assert [o["code"] for o in ran.of("observation") if o["code"] != "passed"] == ["contradicted"]
    assert "What is wrong:" in ran.requests[1] and ran.code == 0


@pytest.fixture(scope="module")
def bound_beside_the_raise(tmp_path_factory):
    """The spec's brief with its second sentence read by the formula rung (the code reader refuses it) as `result >= 0`."""
    def propose(brief, span, *, num_predict, timeout, previous=()):
        found = (Entry(span.id, "required", "band.band", None, "expr", "result >= 0", None),)
        return ReaderResult("reader", "proposed", found, REPLY)

    def refusing_the_second_sentence(brief, span, *, number_from):
        if span.text == UNDER_TEN:
            return gse_code.Reading("refused", (), (), (gse_code.Refusal(0, len(span.text), span.text, "unread_token"),), (), {})
        return gse_code.read_span(brief, span, lexicon=fixture_lexicon(), number_from=number_from)

    return band_run(tmp_path_factory.mktemp("bound"), SPEC_3C, BAND_WRITE_RAISING, propose=propose, review=confirming_review,
                    clauses=ladder_fakes.unattested_clauses, read_code=refusing_the_second_sentence)


def test_check_3c_v_a_bound_on_the_result_beside_the_raising_sentence_leaves_every_probe_with_n_negative_dof_plus(bound_beside_the_raise):
    from uroboros.values import Raised

    ran = bound_beside_the_raise
    assert [(p["span"], p["code"]) for p in replies_of(ran, "reader")] == [("s2", "proposed")]
    below = [r for r in ran.last.partition.regions if dict(r.probe.assignment)["n"] < 0]
    assert below and {(r.code, r.allowed) for r in below} == {("dof_plus", (Raised("ValueError"),))}, ran.stdout


def test_check_3c_vi_no_raised_object_is_in_a_text_sent_to_a_model_or_shown_to_the_person(spec_3c, raise_against_zero, bound_beside_the_raise):
    for each in (spec_3c, raise_against_zero, bound_beside_the_raise):
        texts = [each.stdout, each.report_text, *each.requests, *question_texts(each), *each.calls["confirm"].messages]
        texts += [args[2].text for args, _kw in each.calls["confirm"].calls]
        assert texts and not [t for t in texts if "Raised(" in t]
    assert "raises ValueError" in question_texts(spec_3c)[0] and "raises ValueError" in question_texts(raise_against_zero)[0]


# Check 4 (d). A planted addition in a restatement is dissented with a checked quote.

PLANTED_ID = "s1.3"


def planting_reader(brief, span, *, number_from):
    """The deterministic reader's reading of the sentence, with one obligation the brief does not state (result >= 0) added to it."""
    real = gse_code.read_span(brief, span, lexicon=fixture_lexicon(), number_from=number_from)
    term = proposal_expr.parse_expr("result >= 0", {"result": "int", "n": "int"}).term
    assert term is not None
    planted = Obligation(PLANTED_ID, "required", term, Scope(Unit("function", ("band", "band"))), "proposed", Provenance("brief", (span.start, span.end)))
    return replace(real, obligations=(*real.obligations, planted))


def clauses_restating_the_sentence(brief, span, *, num_predict, timeout, previous=()):
    return clauses_module.ClausesResult(clauses_module.SOURCE, "proposed", (clauses_module.Restated(span.text, span.text),), REPLY)


def planted_run(tmp_path: Path, decide, **instruments) -> Ran:
    return band_run(tmp_path, BAND_A, BAND_WRITE_A, read_code=Calls(planting_reader), confirm=Confirmer(decide),
                    clauses=clauses_restating_the_sentence, **instruments)


def test_check_4_a_planted_addition_is_dissented_with_an_attested_quote_the_span_is_read_again_and_the_obligation_is_not_known(tmp_path):
    ran = planted_run(tmp_path, addition_on(f"[{PLANTED_ID}]"))
    assert replies_of(ran, "code_reader")[0]["obligations"] == ["s1.1", "s1.2", PLANTED_ID]
    dissent = confirmations_of(ran)[0]
    assert (dissent["source"], dissent["code"], dissent["spans"], dissent["broad"]) == ("confirmer", "addition", ["s1"], [])
    assert dissent["restatement_quote"].startswith(f"3. [{PLANTED_ID}] For band.band, it must hold that result is at least 0")
    assert dissent["brief_quote"] is None and dissent["acts"]["obligations"] == [PLANTED_ID] and dissent["acts"]["spans"] == ["s1"]
    assert [p["source"] for p in ran.of("reply") if p.get("span") == "s1"][:3] == ["code_reader", "clauses", "code_reader"]
    assert ran.moves[:2] == ["read", "read"], "nothing was built on the planted reading"
    assert PLANTED_ID not in final_obligations(ran) and final_obligations(ran) == {"x1": "known", "s1.1": "known", "s1.2": "known"}
    assert len(ran.calls["read_code"].calls) == 1 and ran.last.readings[0].rung == "clauses"
    assert [(p["source"], p["code"]) for p in confirmations_of(ran)] == [("confirmer", "addition"), ("confirmer", "confirmed")]
    assert ran.code == 0


def test_check_4_a_quote_in_neither_the_brief_nor_the_restatement_is_unattested_no_span_is_marked_and_the_unit_is_confirmed_again(tmp_path):
    ran = planted_run(tmp_path, dissents_once("addition", restatement_quote="the result is at least ninety"))
    assert [(p["source"], p["code"], p["spans"]) for p in confirmations_of(ran)] == [("confirmer", "unattested", []), ("confirmer", "confirmed", [])]
    unattested = confirmations_of(ran)[0]
    assert unattested["acts"] is None and unattested["restatement_quote"] == "the result is at least ninety"
    assert not ran.calls["clauses"].calls and len(ran.calls["read_code"].calls) == 1 and len(ran.calls["confirm"].calls) == 2
    assert ran.last.readings[0].rung == "reader" and not ran.last.readings[0].reread
    assert confirmations_of(ran)[0]["digest"] == confirmations_of(ran)[1]["digest"]
    assert final_obligations(ran)[PLANTED_ID] == "known", "the planted reading was confirmed on the second call: nothing in the checks removed it"


def test_check_4_a_contradiction_with_only_one_quote_is_unattested(tmp_path):
    ran = planted_run(tmp_path, dissents_once("contradiction", restatement_quote=lambda text: text.splitlines()[-3]))
    assert [(p["source"], p["code"], p["spans"]) for p in confirmations_of(ran)][:2] == [("confirmer", "unattested", []), ("confirmer", "confirmed", [])]
    assert confirmations_of(ran)[0]["brief_quote"] is None and confirmations_of(ran)[0]["acts"] is None
    assert not ran.calls["clauses"].calls


def test_check_4_an_omission_quoting_an_example_line_only_sends_every_span_of_the_unit_down_and_leaves_the_example_alone(tmp_path):
    ran = planted_run(tmp_path, dissents_once("omission", brief_quote=">>> band(11)"))
    omission = confirmations_of(ran)[0]
    assert (omission["source"], omission["code"], omission["spans"], omission["brief_quote"]) == ("confirmer", "omission", ["s1"], ">>> band(11)")
    assert omission["restatement_quote"] is None and omission["acts"]["spans"] == ["s1"]
    assert [p["source"] for p in ran.of("reply") if p.get("span") == "s1"][:2] == ["code_reader", "clauses"]
    assert {r.span_id for r in ran.last.readings} == {"s1"} and "x1" in final_obligations(ran) and final_obligations(ran)["x1"] == "known"
    assert next(o for o in ran.last.obligations if o.id == "x1") == next(o for o in ran.first.obligations if o.id == "x1")
