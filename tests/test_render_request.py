"""Tests for uroboros/render_request.py: the move as the writer's request (L7), and the content test of Communicating
Determinism §9 item 8: the request and the enforcement of one move say the same things."""

import re
from typing import Any

import pytest

from uroboros import observer, separators
from uroboros.brief import read_brief
from uroboros.form_moves import Move as FormMove
from uroboros.next_move import Move, Step
from uroboros.obligations import Obligation, Provenance
from uroboros.python_compiler import Slot
from uroboros.render_enforcement import enforce, histories_as_python
from uroboros.render_request import request
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised

DECLARATIONS = "def f(n: int) -> int: ...\ndef g(n: int) -> int: ...\n"
F_SLOT = Slot(("docs", "f"), "def f(n: int) -> int: ...")
G_SLOT = Slot(("docs", "g"), "def g(n: int) -> int: ...")
F_CURRENT = "def f(n: int) -> int:\n    return n + 1"
G_CURRENT = "def g(n: int) -> int:\n    return n * 2"
EXCLUDED = "def f(n: int) -> int:\n    return n"
STEP = Step("point", "point/e1/0", "r1", "sign: required\nscope: docs.f\nbody: (result == n)",
            "sign: required\nscope: docs.f\nbody: (result == (n + 1))", "f returns n, not n + 1")
BOUND = Step("authored_bound", "docs.f", "bound:docs.f", "growth no larger than linear", "measured: quadratic",
             "the authored performance bound at docs.f (growth no larger than linear) is exceeded")
FORM = FormMove(("docs", "f"), "deduplicate", "writer_request", "Detective receipt + verify-rewrite", "f repeats a block of g")


def brief():
    return read_brief("f returns n. g doubles.", "docs", DECLARATIONS)


def make_test(path, n, oid):
    ob = Obligation(oid, "required", Op("eq", (Role("result", "int"), Op("add", (Role("n", "int"), Lit(1))))),
                    Scope(Unit("function", path)), "known", Provenance("brief", (0, 5)))
    probe = separators.Probe(path, (("n", n),), "expression", ())
    return observer.Test(observer.test_id(ob, probe), ob, probe)


TESTS = (make_test(("docs", "f"), 0, "o1"), make_test(("docs", "f"), 5, "o1"))


def make(kind, **fields):
    base: dict[str, Any] = dict(warrant=(), step=None, slots=(F_SLOT,), tests=TESTS, exclusions=(), context=(), residuals=(), spans=(),
                question=None, form_move=None, refusals=())
    base.update(fields)
    return Move(kind, **base)


def blocks(text):
    return re.findall(r"```python\n(.*?)\n```", text, re.S)


def section(text, title):
    """The text of one titled section: from its title to the next blank-line-separated title, or the end."""
    start = text.index(title)
    rest = text[start + len(title):]
    ends = [rest.index(t) for t in ("\n\nFunctions to write:", "\n\nRead-only context", "\n\nChecks:", "\n\nWhat is wrong:",
                                    "\n\nRefused:", "\n\nDo not write these again:", "\n\nMove:") if t in rest]
    return rest[: min(ends)] if ends else rest


# Instructions and refusals.

@pytest.mark.parametrize("kind,text", [
    ("construct", 'Write the body of each function below so that every check under "Checks" holds.'),
    ("reconstruct", 'Your last reply was refused. Write these functions again so that the reasons under "Refused" no longer apply and every check holds.'),
    ("repair", "Change the function below so that it computes what the contract says, not what it computes now."),
    ("repair_prerequisite", "Change the function below so that every check can run to its end."),
    ("form_move", "Rewrite the function below as described, keeping its behaviour exactly the same."),
])
def test_one_instruction_by_kind_and_it_comes_first(kind, text):
    extra = {"form_move": FORM} if kind == "form_move" else {}
    out = request(make(kind, **extra), "docs", brief())
    assert out.startswith(text + "\n\n")
    assert out.count(text) == 1


@pytest.mark.parametrize("kind", ["read", "ask", "isolate", "remeasure", "deliver", "hand_back"])
def test_a_move_with_no_writer_is_refused(kind):
    with pytest.raises(ValueError, match="no writer request"):
        request(make(kind), "docs", brief())


# Sections.

def test_construct_shows_headers_checks_and_nothing_else():
    out = request(make("construct", slots=(F_SLOT, G_SLOT)), "docs", brief())
    assert out.index("Functions to write:") < out.index("Checks:")
    assert blocks(section(out, "Functions to write:")) == [F_SLOT.header, G_SLOT.header]
    for title in ("Read-only context", "What is wrong:", "Refused:", "Do not write these again:", "Move:"):
        assert title not in out


def test_sections_come_in_the_stated_order():
    move = make("repair", step=STEP, slots=(F_SLOT,), context=(G_CURRENT,), exclusions=(EXCLUDED,))
    out = request(move, "docs", brief())
    titles = ["Functions to write:", "Read-only context (do not change):", "Checks:", "What is wrong:", "Do not write these again:"]
    assert [out.index(t) for t in titles] == sorted(out.index(t) for t in titles)


def test_a_repair_names_the_one_step_with_its_three_texts():
    out = request(make("repair", step=STEP), "docs", brief())
    wrong = out[out.index("What is wrong:"):]
    assert f"The code behaves as if:\n{STEP.rival}\n\nThe contract says:\n{STEP.target}\n\nThe difference:\n{STEP.description}" in wrong
    assert wrong.index(STEP.rival) < wrong.index(STEP.target) < wrong.index(STEP.description)


def test_an_authored_bound_step_names_the_bound():
    out = request(make("repair", step=BOUND), "docs", brief())
    assert BOUND.description in out
    assert "The code behaves as if:" not in out


def test_a_repair_shows_the_current_def_when_the_move_carries_it():
    out = request(make("repair", step=STEP, context=(G_CURRENT,), current=((("docs", "f"), F_CURRENT),)), "docs", brief())
    assert blocks(section(out, "Functions to write:")) == [F_CURRENT]
    assert blocks(section(out, "Read-only context (do not change):")) == [G_CURRENT]


def test_a_repair_shows_the_header_when_the_move_carries_no_def():
    out = request(make("repair", step=STEP, context=(G_CURRENT,)), "docs", brief())
    assert blocks(section(out, "Functions to write:")) == [F_SLOT.header]


def test_a_construct_writes_anew_even_when_the_move_carries_a_def():
    out = request(make("construct", current=((("docs", "f"), F_CURRENT),)), "docs", brief())
    assert blocks(section(out, "Functions to write:")) == [F_SLOT.header]


def test_a_reconstruct_names_each_refusal_by_slot_and_detail():
    refusals = ((("docs", "f"), "declaration", "the argument n differs"), (("docs", "g"), "syntax", "invalid syntax"))
    out = request(make("reconstruct", slots=(F_SLOT, G_SLOT), refusals=refusals), "docs", brief())
    assert section(out, "Refused:").strip().splitlines() == ["docs.f: the argument n differs", "docs.g: invalid syntax"]


def test_excluded_realizations_are_fenced_and_named():
    out = request(make("repair", step=STEP, exclusions=(EXCLUDED, "def f(n: int) -> int:\n    return n - 1")), "docs", brief())
    assert blocks(section(out, "Do not write these again:")) == [EXCLUDED, "def f(n: int) -> int:\n    return n - 1"]


def test_a_form_move_names_family_region_and_gate_as_the_reason():
    out = request(make("form_move", form_move=FORM), "docs", brief())
    tail = out[out.index("Move:"):]
    assert "family: deduplicate" in tail and "region: docs.f" in tail and FORM.detail in tail
    assert f"Behaviour must not change; the gate is: {FORM.gate}." in tail


def test_no_score_no_count_and_no_menu():
    out = request(make("repair", step=STEP, exclusions=(EXCLUDED,)), "docs", brief())
    lowered = out.lower()
    for word in ("passing", "failing", "passed", "failed", "score", "alternatively", "option", "or you could"):
        assert word not in lowered


# The content test: one derivation, two renderings (Communicating Determinism §9 item 8).

CASES = {
    "construct": dict(slots=(F_SLOT, G_SLOT), exclusions=(EXCLUDED,)),
    "reconstruct": dict(slots=(F_SLOT,), exclusions=(EXCLUDED,), refusals=((("docs", "f"), "declaration", "arg differs"),)),
    "repair": dict(step=STEP, slots=(F_SLOT,), context=(G_CURRENT,), exclusions=(EXCLUDED,), current=((("docs", "f"), F_CURRENT),)),
    "repair_prerequisite": dict(slots=(F_SLOT,), context=(G_CURRENT,)),
    "form_move": dict(slots=(F_SLOT,), context=(G_CURRENT,), form_move=FORM),
}


def shown(move, slot):
    """What the request shows for a slot: the kept def when the move carries it for an editing kind, else the header."""
    kept = dict(move.current) if move.kind in ("repair", "repair_prerequisite", "form_move") else {}
    return kept.get(slot.path, slot.header)


@pytest.mark.parametrize("kind", sorted(CASES))
def test_everything_the_enforcement_holds_is_in_the_request(kind):
    move = make(kind, **CASES[kind])
    enforcement, out = enforce(move, "docs", brief()), request(move, "docs", brief())
    for _test_id, source in histories_as_python(move, "docs", brief()):
        assert source in out
    for slot in enforcement.slots:
        assert shown(move, slot) in out
    for text in move.exclusions:
        assert text in out
    if enforcement.step is not None:
        for text in (enforcement.step.rival, enforcement.step.target, enforcement.step.description):
            assert text in out
    for path, _code, detail in enforcement.refusals:
        assert f"{'.'.join(path)}: {detail}" in out


@pytest.mark.parametrize("kind", sorted(CASES))
def test_nothing_is_in_the_request_that_the_enforcement_lacks(kind):
    move = make(kind, **CASES[kind])
    enforcement, out = enforce(move, "docs", brief()), request(move, "docs", brief())
    assert len(blocks(section(out, "Checks:"))) == len(enforcement.tests)
    assert blocks(section(out, "Functions to write:")) == [shown(move, slot) for slot in enforcement.slots]
    if "Do not write these again:" in out:
        assert len(blocks(section(out, "Do not write these again:"))) == len(enforcement.excluded)
    else:
        assert not enforcement.excluded
    assert ("What is wrong:" in out) == (enforcement.step is not None)
    assert section(out, "Refused:").strip().splitlines() == [f"{'.'.join(p)}: {d}" for p, _c, d in enforcement.refusals] if enforcement.refusals else "Refused:" not in out
    for source in blocks(section(out, "Checks:")):
        assert source in enforcement.pytest_source.replace("\n    ", "\n")


@pytest.mark.parametrize("kind", ["repair_prerequisite", "form_move"])
def test_the_other_edited_kinds_show_the_carried_def_too(kind):
    extra = {"form_move": FORM} if kind == "form_move" else {}
    out = request(make(kind, current=((("docs", "f"), F_CURRENT),), **extra), "docs", brief())
    assert blocks(section(out, "Functions to write:")) == [F_CURRENT]


def test_the_request_and_the_enforcement_agree_when_the_move_has_nothing_to_say():
    move = make("construct", slots=(), tests=())
    out = request(move, "docs", brief())
    assert out == ('Write the body of each function below so that every check under "Checks" holds.\n\n'
                   + WORDS_HEADER + "\n```text\nf returns n. g doubles.\n```")
    assert enforce(move, "docs", brief()).slots == ()


def test_the_request_shows_a_non_finite_check_value_as_python():
    out = request(make("construct", tests=(make_test(("docs", "f"), float("inf"), "o1"),)), "docs", brief())
    assert "result = docs.f(float('inf'))" in out


def test_a_raise_test_is_shown_in_the_request_as_the_enforcement_renders_it():
    ob = Obligation("o2", "required", Op("eq", (Role("result", "int"), Lit(Raised("ValueError")))),
                    Scope(Unit("function", ("docs", "f"))), "known", Provenance("brief", (0, 5)),
                    Op("lt", (Role("n", "int"), Lit(0))))
    probe = separators.Probe(("docs", "f"), (("n", -1),), "expression", ())
    test = observer.Test(observer.test_id(ob, probe), ob, probe)
    move = make("construct", tests=(test,))
    [(_id, source)] = histories_as_python(move, "docs", brief())
    assert "with pytest.raises(ValueError):" in source
    assert source in request(move, "docs", brief())


# The brief's words (2C unit 22): the person's words, verbatim, beside the checks, read-only.

WORDS_HEADER = "The brief, in the person's own words (read-only; the checks below come from it):"


@pytest.mark.parametrize("kind", sorted(CASES))
def test_the_brief_words_are_the_second_section_verbatim(kind):
    move = make(kind, **CASES[kind])
    enforcement = enforce(move, "docs", brief())
    out = request(move, "docs", brief())
    assert out.split("\n\n")[1].startswith(WORDS_HEADER)
    assert f"{WORDS_HEADER}\n```text\n{enforcement.words}\n```" in out
    assert out.index(WORDS_HEADER) < out.index("Functions to write:")


@pytest.mark.parametrize("kind", sorted(CASES))
def test_the_sections_after_the_words_are_as_before(kind):
    move = make(kind, **CASES[kind])
    out = request(move, "docs", brief())
    without_words = out.replace(f"{WORDS_HEADER}\n```text\nf returns n. g doubles.\n```\n\n", "")
    order = ("Functions to write:", "Read-only context (do not change):", "Checks:", "What is wrong:", "Refused:",
             "Do not write these again:", "Move:")
    present = [title for title in order if title in without_words]
    assert present == [title for title in order if title in out and title != WORDS_HEADER]
    assert [without_words.index(title) for title in present] == sorted(without_words.index(title) for title in present)


def test_a_brief_with_examples_only_renders_its_example_lines_in_the_request():
    text = "Prices are whole cents.\n\n>>> price_after(1000, 10, 50)\n850\n>>> price_after(100, 100, 0)\n0"
    out = request(make("construct", slots=(F_SLOT,)), "docs", read_brief(text, "docs", DECLARATIONS))
    assert f"```text\n{text}\n```" in out
    examples_only = request(make("construct", slots=()), "docs", read_brief(">>> f(1)\n2", "docs", DECLARATIONS))
    assert f"```text\n>>> f(1)\n2\n```" in examples_only


def test_the_request_digest_changes_with_the_brief_text_and_nothing_else_does():
    before = request(make("construct", slots=(F_SLOT,)), "docs", read_brief("f returns n. g doubles.", "docs", DECLARATIONS))
    after = request(make("construct", slots=(F_SLOT,)), "docs", read_brief("f returns n. g doubles!", "docs", DECLARATIONS))
    assert before != after
    assert before.replace("f returns n. g doubles.", "W") == after.replace("f returns n. g doubles!", "W")


def test_no_section_carries_a_count_of_passing_tests():
    for kind in CASES:
        out = request(make(kind, **CASES[kind]), "docs", brief())
        assert not re.search(r"\b\d+\s+(of\s+\d+\s+)?(tests?|checks?|passing|failing|passed|failed|pass|fail)\b", out, re.I)
