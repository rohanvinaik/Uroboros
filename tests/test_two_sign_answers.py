"""Phase 2S, unit 8 (docs/BUILD_SPEC.md, Unit 8: run.py, the answers): the answer to a collision's repair question and the answer
to a negative survivor's triage question, driven through cli.main with the readings supplied and the writer scripted, as
tests/test_acceptance.py does. Rohan (2026-12-05): "Agreed, both as rivals to test against the encoded spec, agreed on the
triage point": B of the triage is acknowledged free, never a pin of the mutant's value."""

import gzip
import re
from types import SimpleNamespace
from typing import cast

from uroboros import detective_adapter, run
from test_acceptance import TRIPLE, TRIPLE_BRIEF, TRIPLE_DECLARATIONS, TRIPLE_READINGS, build, held_by, reading

# A collision: "f returns n minus five" (a1) and "f never returns a negative value" (a2) allow no outcome for n below five.

FIVES_BRIEF = "f returns n minus five. f never returns a negative value."
FIVES_DECLARATIONS = "def f(n: int) -> int: ...\n"
FIVES_READINGS = {
    "f returns n minus five.": [reading("required", "fives.f", "expr", "result == n - 5")],
    "f never returns a negative value.": [reading("required", "fives.f", "expr", "result >= 0")],
}
FIVES_MAX = "def f(n: int) -> int:\n    return max(n - 5, 0)\n"
FIVES_MINUS = "def f(n: int) -> int:\n    return n - 5\n"


def episode_text(built) -> str:
    """The episode as text: episode.jsonl and every object, gunzipped (the objects are stored compressed)."""
    episode = built.out / "episode"
    parts = [(episode / "episode.jsonl").read_text(encoding="utf-8")]
    for path in (episode / "objects").iterdir():
        data = path.read_bytes()
        parts.append((gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data).decode("utf-8", errors="replace"))
    return "\n".join(parts)


def collision(tmp_path, stdin: str, writes: list[str]):
    return build(tmp_path, module="fives", brief=FIVES_BRIEF, declarations=FIVES_DECLARATIONS, readings=FIVES_READINGS,
                 writes=writes, stdin=stdin)


def test_the_collision_is_asked_its_repair_question_with_letters_b_to_e(tmp_path):
    built = collision(tmp_path, "B\n", [FIVES_MAX])
    questions = [q["text"] for q in built.of("question")]
    repair = [t for t in questions if "allows no outcome for these calls" in t]
    assert repair, questions
    for label in ("A:", "B:", "C:", "D:", "E:"):
        assert any(line.startswith(label) for line in repair[0].splitlines()), label
    assert "no conflict" not in built.stdout.lower()
    assert "brief conflicts" not in built.stdout


def test_b_answers_the_full_yield_as_a_chosen_known_obligation_with_the_run_authority(tmp_path):
    built = collision(tmp_path, "B\n", [FIVES_MAX])
    assert built.code == 0
    answers = built.of("answer")
    assert answers and answers[0]["choice"] == "chosen" and answers[0]["letter"] == "B"
    assert answers[0]["authority"] == "operator"
    log = [row for row in built.of("question")]
    assert log and log[0]["letters"][0][0] == "B"


def test_e_adds_r_never_occurs_as_the_obligation_p1_1_with_the_run_authority(tmp_path):
    built = collision(tmp_path, "E\n", [FIVES_MINUS])
    answers = built.of("answer")
    assert answers and answers[0]["choice"] == "chosen" and answers[0]["letter"] == "E"
    assert "p1.1" in episode_text(built)


def test_a_keeps_the_brief_as_written_and_hands_back(tmp_path):
    built = collision(tmp_path, "A\n", [FIVES_MAX])
    assert built.code == 1
    assert "the person kept the brief as written" in built.stdout
    assert not built.requests[1:], "no request is sent after the hand-back"


# A negative survivor: Detective's OUTPUT category (the mu-minus operator), scripted at n = 5, original 15, mutant None.

def negative_survivor(function):
    given: list[int] = []

    def standing(source, module, test_source, functions, *, deadline):
        found = (detective_adapter.Survivor("m_none", "OUTPUT", "", (5,), "15", "None"),) if not given else ()
        given.append(1)
        return tuple(detective_adapter.Standing(path, 1 if found and path == function else 0, "gap_or_refusal", (),
                                                found if path == function else (), "") for path in functions)
    return standing


# The two rival questions of the brief come first (n = -1 and n = 0 on the n >= 0 bound); the triage question is the third.
RIVALS_FIRST = "A\nA\n"


def triage(tmp_path, stdin: str):
    return build(tmp_path, module="mult", brief=TRIPLE_BRIEF, declarations=TRIPLE_DECLARATIONS, readings=TRIPLE_READINGS,
                 writes=[TRIPLE], stdin=stdin, detective=True, standing=negative_survivor(("mult", "triple")),
                 grounded=detective_adapter.grounded)


def test_a_negative_survivor_is_asked_the_triage_question(tmp_path):
    built = triage(tmp_path, RIVALS_FIRST + "B\n")
    texts = [q["text"] for q in built.of("question") if "mult.triple(n=5)" in q["text"]]
    assert texts, [q["text"] for q in built.of("question")]
    assert "A: only 15" in texts[0] and "B: None is also acceptable" in texts[0]


def test_b_on_a_negative_survivor_is_acknowledged_free_with_no_obligation_and_no_test(tmp_path):
    built = triage(tmp_path, RIVALS_FIRST + "B\n")
    assert built.code == 0
    assert {row[1]: row[4] for row in built.report["survivors"]}["m_none"] == "acknowledged_free"
    assert "q1.1" not in episode_text(built)
    assert not [o for o in built.of("observation") if re.search(r"\(5\)|n=5", str(o))]


def test_a_on_a_negative_survivor_adds_the_original_as_a_known_obligation_and_tests_the_witness(tmp_path):
    built = triage(tmp_path, RIVALS_FIRST + "A\n")
    assert built.code == 0
    chosen = [a for a in built.of("answer") if a["rival_ids"][0].startswith("residual:")]
    assert len(chosen) == 1 and chosen[0]["choice"] == "15" and chosen[0]["authority"] == "operator"
    assert "q1.1" in episode_text(built)
    # the answered probe (the witness at n = 5) is in the State the episode records; the run delivers with no later request
    assert re.search(r'"q1\.1".{0,400}?\["n",5\]', episode_text(built), re.S) is not None


def test_b_on_a_positive_survivor_still_pins_the_mutants_value(tmp_path):
    built = build(tmp_path, module="mult", brief=TRIPLE_BRIEF, declarations=TRIPLE_DECLARATIONS, readings=TRIPLE_READINGS,
                  writes=[TRIPLE], stdin=RIVALS_FIRST + "B\n", detective=True, standing=_positive_survivor(),
                  grounded=detective_adapter.grounded)
    assert [a for a in built.of("answer") if a["choice"] == "16"]


def _positive_survivor():
    given: list[int] = []

    def standing(source, module, test_source, functions, *, deadline):
        found = (detective_adapter.Survivor("m_question", "VALUE", "", (5,), "15", "16"),) if not given else ()
        given.append(1)
        return tuple(detective_adapter.Standing(path, 1 if found and path == ("mult", "triple") else 0, "gap_or_refusal", (),
                                                found if path == ("mult", "triple") else (), "") for path in functions)
    return standing


def test_resolved_by_person_is_still_reported_as_resolved_by_person_and_acknowledged_free_as_itself():
    fate = detective_adapter.Fate(("mult", "triple"), "m_question", "VALUE", (("n", 5),), "resolved_by_person", None)
    other = detective_adapter.Fate(("mult", "triple"), "m_question", "VALUE", (("n", 5),), "acknowledged_free", None)
    shell = cast(run.Run, SimpleNamespace(survivors=[fate], resolved_fates=[fate]))
    run._mark_resolved(shell)
    assert shell.survivors[0].fate == "resolved_by_person"
    shell = cast(run.Run, SimpleNamespace(survivors=[fate], resolved_fates=[other]))
    run._mark_resolved(shell)
    assert shell.survivors[0].fate == "acknowledged_free"


def test_after_e_no_question_about_calls_at_zero_is_asked(tmp_path):
    # The lead's decision (2026-12-05): an input condition whose provenance is an answer (the p<n>.1 that "R never occurs" adds)
    # is not varied by operators; its region is exact by construction and the person has just chosen it.
    built = collision(tmp_path, "E\n", [FIVES_MINUS])
    assert [a for a in built.of("answer") if a["letter"] == "E" and a["choice"] == "chosen"]
    assert "p1.1" in episode_text(built)
    assert not [q for q in built.of("question") if "called with n=0?" in q["text"]], [q["text"] for q in built.of("question")]
