"""Acceptance of the two-sign phase (docs/BUILD_SPEC.md, Acceptance of the phase): checks 1 and 2 are written here by unit 8.
Deterministic, in the manner of tests/test_acceptance.py: readings supplied, the reviewer confirming, GSE unread, the writer
scripted, --no-detective except in check 2, everything else real. Each check asserts on <out>/record/run.jsonl, the episode
and the report."""

import gzip
import io
import json
import re
from pathlib import Path
from unittest import mock

import ladder_fakes
from uroboros import cli, detective_adapter, gse_reader, model_client, report, run, writer
from uroboros.state import pending_questions
from uroboros.checker import Entry
from uroboros.reader import ReaderResult
from uroboros.review import ReviewResult
from test_acceptance import REPLY, Built, reading, silent_banks, TRIPLE, TRIPLE_BRIEF, TRIPLE_DECLARATIONS, TRIPLE_READINGS

# The brief and declarations as they were before the corpus carried its examples (2C unit 23): the checks below describe that brief.
# Other tests reach the scripted discount_price run through this name (tests/test_solver_memo.py, tests/test_memo_identity.py).
TASK = Path(__file__).resolve().parent / "fixtures" / "discount_price"

DISCOUNT_READINGS = {
    "The percent off is a whole number from 0 to 100.": [
        reading("required", "discount_price.price_after", "expr", "percent_off >= 0 and percent_off <= 100")],
    "The percentage is taken off the price first, and then the coupon is taken off what is left.": [
        reading("required", "discount_price.price_after", "expr", "result == price - price * percent_off // 100 - coupon")],
    "The result is never below zero.": [reading("required", "discount_price.price_after", "expr", "result >= 0")],
}
DISCOUNT_WRITE = ("def price_after(price: int, percent_off: int, coupon: int) -> int:\n"
                  "    return price - price * percent_off // 100 - coupon\n")


def build(tmp_path: Path, *, module: str, brief: str, declarations: str, readings: dict, writes: list[str], stdin: str = "",
          ceiling: int = 20000, detective: bool = False, extra: tuple[str, ...] = (),
          **instruments) -> Built:
    """test_acceptance.build with the ceiling given (check 1 needs 40: the brief takes over twenty minutes at 20000)."""
    (tmp_path / "brief.txt").write_text(brief, encoding="utf-8")
    (tmp_path / "decls.py").write_text(declarations, encoding="utf-8")
    out = tmp_path / "out"
    replies = list(writes)
    requests: list[str] = []

    def propose(brief_, span, *, num_predict, timeout, previous=()):
        found = tuple(Entry(span.id, sign, scope, None, form, body, when) for sign, scope, form, body, when in readings.get(span.text, ()))
        return ReaderResult("reader", "proposed" if found else "abstained", found, REPLY)

    def dissent(brief_, span, *, num_predict, timeout):
        return ReviewResult("reviewer", "dissent", "supplied", REPLY)

    def confirm(brief_, span, obligation, *, num_predict, timeout, gse=None):
        return ReviewResult("reviewer", "confirmed", "supplied", REPLY)

    def write(request, slots, *, num_predict, timeout):
        requests.append(request)
        text = replies.pop(0) if len(replies) > 1 else replies[0]
        return writer._extract(model_client.Reply("replied", f"```python\n{text}```", "stop", None, None, {}, None), slots)

    base = cli.real_instruments()
    tools = run.Instruments(**{**base.__dict__, "propose": propose, "review": confirm, "review_abstention": dissent,
                               "write": write, "read_gse": lambda text, *, timeout: gse_reader.GseResult("unread", (), "supplied"),
                               **ladder_fakes.defaults(), **silent_banks(), **instruments})
    argv = ["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module", module,
            "--out", str(out), "--ceiling", str(ceiling), "--authority", "operator", "--test-timeout", "5", *extra]
    stdout = io.StringIO()
    finished_states: list = []
    with mock.patch.object(run, "drive", recorded_drive(finished_states)):
        code = cli.main(argv if detective else [*argv, "--no-detective"], stdin=io.StringIO(stdin), stdout=stdout, instruments=tools)
    for final in finished_states:
        assert_consistent(final)  # check 5, on every run of the checks
    return Built(code, out, stdout.getvalue(), tuple(requests))


def episode_text(built: Built) -> str:
    """The episode as text: episode.jsonl and every object, gunzipped (the objects are stored compressed)."""
    episode = built.out / "episode"
    parts = [(episode / "episode.jsonl").read_text(encoding="utf-8")]
    for path in (episode / "objects").iterdir():
        data = path.read_bytes()
        parts.append((gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data).decode("utf-8", errors="replace"))
    return "\n".join(parts)


# Check 1. A collision reaches a repair question instead of a hand-back.

def test_check_1_a_collision_reaches_a_repair_question_and_e_makes_r_never_occur(tmp_path):
    brief = (TASK / "brief.txt").read_text(encoding="utf-8")
    declarations = (TASK / "decl.py").read_text(encoding="utf-8")
    built = build(tmp_path, module="discount_price", brief=brief, declarations=declarations, readings=DISCOUNT_READINGS,
                  writes=[DISCOUNT_WRITE], stdin="E\n", ceiling=40,
                  review_abstention=abstentions((SPAN_1, SPAN_4), ()))  # sentences 1 and 4 abstain, and a unit is due only when each span attributed to it is read or its abstention confirmed (2026-12-06, after the 2C acceptance)
    questions = [q["text"] for q in built.of("question") if "allows no outcome for these calls" in q["text"]]
    assert questions, [q["text"] for q in built.of("question")]
    assert all(f"{letter}:" in questions[0] for letter in ("B", "C", "D", "E"))
    assert "brief conflicts" not in built.stdout
    assert "p1.1" in episode_text(built)


def abstentions(confirmed: tuple[str, ...], dissented_once: tuple[str, ...]):
    """The reviewer's verdicts on abstentions, scripted: the sentences confirmed at once, and those dissented from the first time and
    confirmed after (the reader having been shown that the sentence does state a requirement)."""
    seen: list[str] = []

    def verdict(brief_, span, *, num_predict, timeout):
        first = span.text not in seen
        seen.append(span.text)
        if span.text in confirmed or (span.text in dissented_once and not first):
            return ReviewResult("reviewer", "confirmed", "supplied", REPLY)
        return ReviewResult("reviewer", "dissent", "supplied", REPLY)

    return verdict


SPAN_1 = "Prices and coupons are whole cents."
SPAN_4 = "The amount taken off by the percentage is rounded down to a whole cent."


def test_check_1_after_e_the_run_constructs_and_delivers(tmp_path):
    """E for the collision; then A for each of the five call questions that follow (A is the answer that keeps percent_off within 0 to
    100, the brief's second sentence; the questions were behind the abstentions' hand-back, which hid them). The two abstaining
    sentences: span 1's abstention is confirmed, span 4's is dissented from and then confirmed on the re-read."""
    brief = (TASK / "brief.txt").read_text(encoding="utf-8")
    declarations = (TASK / "decl.py").read_text(encoding="utf-8")
    built = build(tmp_path, module="discount_price", brief=brief, declarations=declarations, readings=DISCOUNT_READINGS,
                  writes=[DISCOUNT_WRITE], stdin="E\n" + "A\n" * 5, ceiling=40, review_abstention=abstentions((SPAN_1,), (SPAN_4,)))
    assert built.code == 0, built.stdout
    assert "price - price * percent_off // 100 - coupon" in built.delivered("discount_price")


def test_check_1_a_keeps_the_brief_and_hands_back(tmp_path):
    brief = (TASK / "brief.txt").read_text(encoding="utf-8")
    declarations = (TASK / "decl.py").read_text(encoding="utf-8")
    built = build(tmp_path, module="discount_price", brief=brief, declarations=declarations, readings=DISCOUNT_READINGS,
                  writes=[DISCOUNT_WRITE], stdin="A\n", ceiling=40,
                  review_abstention=abstentions((SPAN_1, SPAN_4), ()))  # as in the test above: the abstentions are confirmed, so the unit is due and the collision is asked
    assert built.code == 1
    assert "the person kept the brief as written" in built.stdout


# Check 2. A negative survivor gives a triage question whose B leaves no pin.

def negative_survivor_at_five():
    given: list[int] = []

    def standing(source, module, test_source, functions, *, deadline):
        found = () if given else (detective_adapter.Survivor("m_none", "OUTPUT", "", (5,), "15", "None"),)
        given.append(1)
        return tuple(detective_adapter.Standing(path, 1 if found and path == ("mult", "triple") else 0, "gap_or_refusal", (),
                                                found if path == ("mult", "triple") else (), "") for path in functions)

    return standing


RIVALS_FIRST = "A\nA\n"  # the brief's two rival questions come before the triage question


def mult_build(tmp_path: Path, stdin: str) -> Built:
    return build(tmp_path, module="mult", brief=TRIPLE_BRIEF, declarations=TRIPLE_DECLARATIONS, readings=TRIPLE_READINGS,
                 writes=[TRIPLE], stdin=stdin, detective=True, standing=negative_survivor_at_five(),
                 grounded=detective_adapter.grounded)


def test_check_2_the_triage_question_names_both_outputs(tmp_path):
    built = mult_build(tmp_path, RIVALS_FIRST + "B\n")
    asked = [q["text"] for q in built.of("question") if "mult.triple(n=5)" in q["text"]]
    assert asked and "A: only 15" in asked[0] and "None is also acceptable" in asked[0]


def test_check_2_b_is_acknowledged_free_with_no_obligation_and_no_test_at_five(tmp_path):
    built = mult_build(tmp_path, RIVALS_FIRST + "B\n")
    assert built.code == 0
    assert {row[1]: row[4] for row in built.report["survivors"]}["m_none"] == "acknowledged_free"
    assert "q1.1" not in episode_text(built)
    assert not [o for o in built.of("observation") if re.search(r"\(5\)|n=5", json.dumps(o))]


def test_check_2_a_adds_the_original_as_q1_1_and_tests_at_five(tmp_path):
    built = mult_build(tmp_path, RIVALS_FIRST + "A\n")
    assert built.code == 0
    assert "q1.1" in episode_text(built)
    assert re.search(r'"q1\.1".{0,400}?\["n",5\]', episode_text(built), re.S) is not None


# Check 3. A later level keeps the earlier level's obligations protected (--from; unit 10).

RATE_DECLARATIONS = "def rate(n: int) -> int: ...\n"
RATE_LEVEL_ONE = "rate returns 5 when n is 0. rate returns 6 when n is 1."
RATE_LEVEL_TWO = RATE_LEVEL_ONE + " rate returns 7 when n is 2. rate returns 8 when n is 3."
RATE_SEED = "def rate(n: int) -> int:\n    return {0: 5, 1: 6}.get(n, 0)\n"
RATE_READINGS = {
    f"rate returns {value} when n is {n}.": [reading("required", "rate.rate", "expr", f"result == {value}", f"n == {n}")]
    for n, value in ((0, 5), (1, 6), (2, 7), (3, 8))
}


def test_check_3_a_later_level_keeps_the_earlier_levels_obligations_protected(tmp_path, monkeypatch):
    seed = tmp_path / "level1.py"
    seed.write_text(RATE_SEED, encoding="utf-8")
    built = build(tmp_path, module="rate", brief=RATE_LEVEL_TWO, declarations=RATE_DECLARATIONS, readings=RATE_READINGS,
                  writes=["def rate(n: int) -> int:\n    return {0: 5, 2: 7, 3: 8}.get(n, 0)\n", "def rate(n: int) -> int:\n    return n + 5\n"],
                  extra=("--from", str(seed)))
    assert built.code == 0
    assert "construct" not in built.moves
    moves = iter(built.moves)
    assert all(step in moves for step in ("repair", "isolate", "deliver")), built.moves  # in this order, others may come between
    isolate = [p for p in built.of("move") if p["kind"] == "isolate"][0]
    assert ["comparator", "gained"] in isolate["warrant"] and ["comparator", "lost"] in isolate["warrant"]
    protected = [hit for entry in episode_entries(built) for hit in values_of("protected", entry)]
    assert protected and {"s1.1", "s2.1"} <= set(protected[0]), protected
    assert "n + 5" in built.delivered("rate") and "{0: 5, 2: 7, 3: 8}" not in built.delivered("rate")


def episode_entries(built: Built) -> list[dict]:
    return [json.loads(line) for line in (built.out / "episode" / "episode.jsonl").read_text(encoding="utf-8").splitlines()]


def values_of(key: str, value) -> list:
    """Every value under key, at any depth of a decoded JSON value."""
    if isinstance(value, dict):
        found = [value[key]] if key in value else []
        return found + [hit for item in value.values() for hit in values_of(key, item)]
    if isinstance(value, list):
        return [hit for item in value for hit in values_of(key, item)]
    return []


# Check 5. Consistency, on every run of the checks above.

def recorded_drive(finished_states: list):
    """run.drive, wrapped to keep the final State of the run it finishes."""
    drive = run.drive

    def recording(started):
        finished = drive(started)
        finished_states.append(finished.state)
        return finished

    return recording


def assert_consistent(final) -> None:
    def region_of(probe):
        return next((r for r in final.partition.regions if r.probe == probe), None)

    for question in pending_questions(final):
        region = region_of(question.probe)
        assert region is not None, f"no region at a pending question's probe: {question.probe}"
        assert set(question.rival_ids) <= set(region.rival_ids), question.rival_ids
    for probe, _ids in final.plan.empty_target:
        region = region_of(probe)
        assert region is not None and region.code == "collision", f"an empty target without a collision region: {probe}"
    if final.readings:
        made = report.report(final, report.DELIVERED, "")
        assert isinstance(made.regions, tuple), made.regions  # "not read" only before any reading
        for unit in {".".join(r.probe.unit) for r in final.partition.regions}:
            counted = sum(n for name, _code, n in made.regions if name == unit)
            assert counted == sum(1 for r in final.partition.regions if ".".join(r.probe.unit) == unit), unit
