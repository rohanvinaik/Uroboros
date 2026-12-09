"""Tests for uroboros/report.py: the five quantities, the lists, and the rendering (L7, report.py). Each case is a small
hand-built State; the fields the report does not read are left empty."""

import dataclasses
import json
from typing import Any, cast

import pytest

from uroboros import report
from uroboros.brief import Brief, Declarations, Span
from uroboros.bank_budget import AuthoredBound
from uroboros.budget import Ceiling, Counters
from uroboros.detective_adapter import Fate, Residual, Standing
from uroboros.form_controller import Verdict
from uroboros.operators import Generated
from uroboros.partition import Partition, Region
from uroboros.questions import Question, Reading
from uroboros.resolvers import Answer, Resolution
from uroboros.rival_state import RivalState
from uroboros.separators import Probe
import state_fixtures as sf
from uroboros.state import Candidate, State
from uroboros.transition import Attempt


def state(**overrides) -> State:
    fields: dict[str, Any] = dict(
        brief=None, sites=(sf.site_reading("s1"),), facts_digest="", obligations=(), generated=(), plan=None, rival_states=(), resolutions=(),
        kappas=(), questions=(), answers=(), answered=(), answer_log=(), form_plan=None, incumbent=None, candidate=None, writer_reply=None,
        transition=None, excluded=(), residuals=(), unsupported=(), authored=(), measurements=(), counters=Counters(),
        ceiling=Ceiling(100, "flag"), repeated=False, admission=None, last_move=None, survivors=(),
        partition=Partition((), ()),
        repairs=(),
        confirmations=(),
        attributed=(),
    )
    fields.update(overrides)
    return State(**fields)


def generated(code, operator="op", obligation="o1", detail=""):
    return Generated(code, operator, obligation, None, detail)


def delivered(**overrides) -> report.Report:
    return report.report(state(**overrides), report.DELIVERED, "")


def resolution(rival_id, code, answer=None):
    corpus = "corpus_unmeasured" if code in ("settled_by_teacher", "pending_teacher") else ""
    return Resolution(rival_id, code, corpus, answer)


def test_h0_counts_only_generated_rivals():
    got = delivered(generated=(generated("generated"), generated("generated", obligation="o2"),
                               generated("inapplicable", obligation="o3")))
    assert got.h0 == 2


def test_l_counts_only_structural_resolutions_and_not_teacher_answers():
    got = delivered(resolutions=(resolution("r1", "settled_by_structure"), resolution("r2", "settled_by_structure"),
                                 resolution("r3", "settled_by_teacher", Answer("r3", "chosen", "person"))))
    assert got.l == 2


def test_l_ind_is_unmeasured_and_never_a_number():
    got = delivered()
    assert got.l_ind == "unmeasured"
    assert "L_ind: unmeasured" in report.render(got)


def test_h_star_holds_the_open_rivals_and_not_the_settled_or_admissible_ones():
    got = delivered(
        rival_states=(RivalState("r1", "admissible", False, ""), RivalState("r2", "open_question", True, ""),
                      RivalState("r3", "bounded", False, ""), RivalState("r4", "no_separator", False, ""),
                      RivalState("r5", "out_of_scope", False, ""), RivalState("r6", "refuted_by_authority", False, "")),
        resolutions=(resolution("r2", "pending_teacher"), resolution("r6", "settled_by_structure")),
    )
    assert got.h_star == ("r2", "r3", "r4")
    assert got.out_of_scope == ("r5",)


def test_admissible_is_reported_apart_and_never_folded_into_l_or_h_star():
    got = delivered(rival_states=(RivalState("r1", "admissible", False, ""),))
    assert got.admissible == ("r1",)
    assert got.l == 0
    assert got.h_star == ()


def test_equivalent_rivals_are_listed_out():
    got = delivered(rival_states=(RivalState("r1", "equivalent", False, ""),))
    assert got.equivalent == ("r1",)


def test_i_ext_is_the_pending_questions_rendered_in_kappa_order():
    low, high = Probe(("docs", "f"), (("x", 1),), "expression", ()), Probe(("docs", "f"), (("x", 2),), "expression", ())
    questions = (
        Question(low, 1, "f(x=1)", "", (Reading("A", "returns 1"), Reading("B", "returns 2")), ("r1",), (("A", ("r1",)),)),
        Question(high, 3, "f(x=2)", "", (Reading("A", "returns 2"),), ("r2",), (("A", ("r2",)),)),
    )
    got = delivered(kappas=((low, 1), (high, 3)), questions=questions)
    assert [kappa for _text, kappa in got.i_ext] == [3, 1]
    assert got.i_ext[0][0].startswith("f(x=2)")


def test_settled_by_teacher_keeps_the_answers_authority():
    got = delivered(resolutions=(resolution("r1", "settled_by_teacher", Answer("r1", "target", "operator")),))
    assert got.settled_by_teacher == (("r1", "operator"),)


def test_coverage_keeps_operator_obligation_code_and_detail_whole():
    got = delivered(generated=(generated("unsupported", "tail", "o9", "a reason"),
                               generated("inapplicable", "head", "o8", "")))
    assert got.coverage == (("tail", "o9", "unsupported", "a reason"), ("head", "o8", "inapplicable", ""))


def test_unsupported_and_bounded_operators_are_named_residuals_but_inapplicable_is_not():
    got = delivered(generated=(generated("unsupported", "tail", "o9", "a reason"),
                               generated("inapplicable", "head", "o8", "")))
    assert got.residuals == ("tail at o9: unsupported: a reason",)


def test_an_unmeasured_or_exceeded_bound_is_a_residual_and_a_missing_measurement_is_unmeasured():
    bounds = (AuthoredBound(("docs", "size"), "linear"), AuthoredBound(("docs", "pick"), "constant"))
    got = delivered(authored=bounds, measurements=(("exceeds_bound", "grew"),))
    assert any("exceeds_bound" in text and "docs.size" in text for text in got.residuals)
    assert any("unmeasured" in text and "docs.pick" in text for text in got.residuals)


def test_an_ambiguous_form_verdict_is_a_residual():
    verdict = Verdict(("docs", "size"), "extract_function", "ambiguous", (), (), "two banks disagree")
    incumbent = Candidate("incumbent", "d", (), cast(Attempt, None), (), (), (verdict,), ())
    got = delivered(incumbent=incumbent)
    assert got.residuals == ("form: extract_function at docs.size is ambiguous: two banks disagree",)


def test_a_detective_intent_residual_is_named():
    residual = Residual(("docs", "size"), Probe(("docs", "size"), (), "expression", ()), "1", "2")
    got = delivered(residuals=(residual,))
    assert got.residuals == ("intent: no obligation speaks at docs.size: the original gives 1, a mutant gives 2",)


def test_an_empty_list_renders_none():
    text = report.render(delivered())
    for title in ("H* (still open)", "out_of_scope (kept for L8)", "teacher's queue (I_ext), by kappa", "settled by teacher", "admissible (apart from H*)",
                  "equivalent (out)", "coverage", "residuals"):
        assert f"{title}: none" in text


def test_the_quantities_come_first_and_each_names_itself():
    lines = report.render(delivered(generated=(generated("generated"),))).splitlines()
    assert lines[:5] == ["H0: 1", "L: 0", "L_ind: unmeasured", "H*: 0", "I_ext: 0"]


def test_a_handed_back_report_carries_its_reason():
    got = report.report(state(), report.HANDED_BACK, "construction is exhausted")
    assert got.outcome == "handed_back"
    assert got.reason == "construction is exhausted"
    assert "reason: construction is exhausted" in report.render(got)


@pytest.mark.parametrize("outcome, reason", [("handed_back", ""), ("delivered", "why"), ("stopped", "")])
def test_an_outcome_and_reason_that_disagree_are_refused(outcome, reason):
    with pytest.raises(ValueError):
        report.report(state(), outcome, reason)


def test_as_json_holds_every_field_and_the_unmeasured_string():
    got = json.loads(report.as_json(delivered(generated=(generated("generated"),))))
    assert got["h0"] == 1
    assert got["l_ind"] == "unmeasured"
    assert got["outcome"] == "delivered"
    assert set(got) == set(report.Report.__dataclass_fields__)


def test_an_out_of_scope_rival_is_reported_apart_from_h_star():
    got = delivered(rival_states=(RivalState("r5", "out_of_scope", False, ""),))
    assert got.out_of_scope == ("r5",)
    assert got.h_star == ()
    assert got.residuals == ()


def test_a_no_separator_rival_is_in_h_star_and_a_named_residual():
    got = delivered(rival_states=(RivalState("r4", "no_separator", False, ""),))
    assert got.h_star == ("r4",)
    assert got.residuals == ("no separating history: r4",)


def test_an_unfinished_form_move_is_a_residual_for_each_constructive_verdict_on_the_incumbent():
    verdicts = (Verdict(("docs", "size"), "deduplicate", "constructive", (), (), "x"),
                Verdict(("docs", "pick"), "rename", "silent", (), (), "y"))
    incumbent = Candidate("incumbent", "d", (), cast(Attempt, None), (), (), verdicts, ())
    got = delivered(incumbent=incumbent)
    assert got.residuals == ("unfinished form move: docs.size deduplicate",)


def test_an_unfinished_form_move_is_named_on_a_handed_back_report_too():
    verdict = Verdict(("docs", "size"), "relocate", "constructive", (), (), "x")
    incumbent = Candidate("incumbent", "d", (), cast(Attempt, None), (), (), (verdict,), ())
    got = report.report(state(incumbent=incumbent), report.HANDED_BACK, "stopped")
    assert "unfinished form move: docs.size relocate" in got.residuals


def test_before_any_reading_h0_l_and_h_star_are_not_read_never_zero():
    got = delivered(sites=())
    assert (got.h0, got.l, got.h_star) == ("not read", "not read", "not read")
    text = report.render(got)
    assert "H0: not read" in text and "L: not read" in text and "H*: not read" in text
    assert json.loads(report.as_json(got))["h0"] == "not read"


def test_after_a_reading_an_empty_universe_is_zero_and_an_empty_h_star_is_empty():
    got = delivered()
    assert (got.h0, got.l, got.h_star) == (0, 0, ())
    assert "H0: 0" in report.render(got) and "H*: 0" in report.render(got)


def test_an_unsupported_query_obligation_is_a_named_residual():
    assert "unsupported_query: o1" in delivered(unsupported=("o1",)).residuals


def test_every_answer_in_the_log_is_listed_under_settled_by_teacher_and_a_resolution_it_does_not_name_follows():
    log = (("calc.inc(n=1)", ("r1", "r2"), "A", "target", "operator"),)
    got = delivered(answer_log=log, resolutions=(resolution("r1", "settled_by_teacher", Answer("r1", "target", "operator")),
                                                 resolution("r9", "settled_by_teacher", Answer("r9", "target", "person"))))
    section = report.render(got).split("settled by teacher:")[1]
    assert "calc.inc(n=1) | rivals r1, r2 | letter A | choice target | operator" in section
    assert "r9: person" in section and "r1: operator" not in section
    assert json.loads(report.as_json(got))["answers"] == [["calc.inc(n=1)", ["r1", "r2"], "A", "target", "operator"]]


# The two-sign counts (Phase 2S, unit 9): regions per unit and code, survivors by sign and fate, and the two-sign residuals.


def region(unit, code, n=0):
    probe = Probe(unit, (("n", 0),), "expression", ())
    return [Region(probe, code, (), (), (), (), (), "d") for _ in range(n)]


def partitioned(*blocks):
    regions = tuple(r for block in blocks for r in block)
    return Partition(regions, ())


def fate(category, fate_name, mutant="m1"):
    return Fate(("m", "f"), mutant, category, None, fate_name, None)


def test_regions_are_not_read_before_any_reading():
    assert delivered(sites=()).regions == "not read"


def test_regions_count_each_partition_code_per_unit_and_keep_zero_rows():
    got = report.report(state(partition=partitioned(region(("m", "f"), "dof_plus", 3), region(("m", "f"), "collision", 1))),
                        report.DELIVERED, "")
    assert got.regions == (
        ("m.f", "dof_plus", 3), ("m.f", "dof_minus", 0), ("m.f", "open", 0),
        ("m.f", "dof_zero", 0), ("m.f", "collision", 1), ("m.f", "bounded", 0),
    )


def test_two_units_give_two_blocks_in_order_of_first_appearance():
    got = report.report(state(partition=partitioned(region(("m", "g"), "open", 1), region(("m", "f"), "dof_plus", 1))),
                        report.DELIVERED, "")
    assert not isinstance(got.regions, str)
    units = [row[0] for row in got.regions]
    assert units == ["m.g"] * 6 + ["m.f"] * 6
    assert ("m.g", "open", 1) in got.regions and ("m.f", "dof_plus", 1) in got.regions


def test_survivors_by_sign_and_fate_count_negative_for_output_and_order_by_sign_then_fate():
    got = delivered(survivors=(fate("VALUE", "grounded_probe"), fate("OUTPUT", "question", "m2"),
                               fate("OUTPUT", "acknowledged_free", "m3")))
    assert got.survivor_signs == (("positive", "grounded_probe", 1), ("negative", "question", 1),
                                  ("negative", "acknowledged_free", 1))


def test_no_survivors_give_no_survivor_signs():
    assert delivered().survivor_signs == ()


def test_a_bounded_region_is_a_residual_and_an_unbuilt_row_repeated_by_two_standings_is_named_once():
    bounded = region(("m", "f"), "bounded", 1)
    bounded = [Region(r.probe, "bounded", (), (), (), (), (), "two premises name outcomes") for r in bounded]
    standing = Standing(("m", "f"), 0, "ok", (), (), "", (("stale", "partial: x"),))
    incumbent = Candidate("incumbent", "d", (), cast(Attempt, None), (), (standing, standing), (), ())
    got = delivered(partition=partitioned(bounded), incumbent=incumbent)
    assert "partition: bounded at m.f(n=0) (two premises name outcomes)" in got.residuals
    assert got.residuals.count("two-sign: mu-minus operator stale is partial: x") == 1


def test_the_render_has_the_two_sign_lines_after_reason_and_the_survivors_by_sign_section():
    got = delivered(partition=partitioned(region(("m", "f"), "dof_plus", 3), region(("m", "f"), "collision", 1)),
                    survivors=(fate("OUTPUT", "question"),))
    lines = report.render(got).split("\n")
    at = lines.index("reason: none")
    assert lines[at + 1] == ("two-sign regions of m.f: dof_plus 3, dof_minus 0, open 0, dof_zero 0, collision 1, "
                             "bounded 0")
    assert "survivors by sign and fate:" in lines
    assert lines[lines.index("survivors by sign and fate:") + 1] == "  negative question: 1"


def test_the_render_says_not_read_for_the_two_sign_regions_before_any_reading():
    lines = report.render(report.report(state(sites=()), report.HANDED_BACK, "stopped")).split("\n")
    assert lines[lines.index("reason: stopped") + 1] == "two-sign regions: not read"


def test_a_span_the_reader_found_to_state_no_requirement_is_reported_settled_with_its_sentence_and_the_reason():
    brief = Brief("One. Two.", (Span("s1", 0, 4, "One."), Span("s2", 5, 9, "Two.")), Declarations("m", ()))
    got = delivered(brief=brief, sites=(sf.site_reading("s1", none=True, detail="non_bearing: It states nothing the code must do."),
                                        sf.site_reading("s2", "silent")))
    assert got.settled_spans == (("s1", "One.", "non_bearing: It states nothing the code must do."),)
    lines = report.render(got).split("\n")
    assert "settled: states no requirement:" in lines
    assert lines[lines.index("settled: states no requirement:") + 1] == '  s1: "One." | non_bearing: It states nothing the code must do.'


def test_the_report_lists_each_site_with_its_ending_and_the_causes_and_names_the_residual_endings():
    brief = Brief("One. Two.", (Span("s1", 0, 4, "One."), Span("s2", 5, 9, "Two.")), Declarations("m", ()))
    got = delivered(brief=brief, sites=(sf.site_reading("s1"), sf.site_reading("s2", "abstain"), ))
    assert [(site, ending) for site, _text, ending, _causes in got.closures] == [("s1.k1", "resolved"), ("s2.k1", "abstain")]
    assert any(text.startswith("site s2.k1: abstain") for text in got.residuals)
    text = report.render(got)
    assert "reading (sites, by span):" in text and 's1.k1: "One.": resolved' in text and "doubts" in text


def test_no_settled_span_renders_none():
    assert delivered().settled_spans == ()
    assert "settled: states no requirement: none" in report.render(delivered()).split("\n")


# 2C unit 21: what the example check could not establish is named, with its unit and detail.

def _checked_state(*findings):
    from uroboros import restatement
    from uroboros.brief import read_brief
    from uroboros.confirm import ConfirmResult
    from uroboros.obligations import Obligation, Provenance
    from uroboros.scope import Scope, Unit
    from uroboros.state import Confirmation
    from uroboros.terms import Op, Role

    brief = read_brief("f returns n.", "m", "def f(n: int) -> int: ...\n")
    ob = Obligation("s1.1", "required", Op("eq", (Role("result", "int"), Role("n", "int"))), Scope(Unit("function", ("m", "f"))),
                    "proposed", Provenance("brief", (0, 12)))
    digest = restatement.restate("m.f", (ob,), brief).digest
    held = tuple(Confirmation("m.f", digest, ConfirmResult(source, code, detail, None, None, None), ()) for source, code, detail in findings)
    return state(brief=brief, obligations=(ob,), confirmations=held)


def test_a_standing_example_check_finding_is_a_named_residual_with_its_unit_and_detail():
    for code in ("bounded", "unsupported_query", "contradicts_example"):
        found = report.report(_checked_state(("example_check", code, "the example at brief line 3")), "handed_back", "r").residuals
        assert f"example check {code}: unit m.f: the example at brief line 3" in found


def test_a_not_decidable_finding_is_a_residual_that_did_not_block_and_a_confirmed_unit_keeps_no_blocking_one():
    held = _checked_state(("example_check", "not_decidable", "not decidable from the example's calls"), ("confirmer", "confirmed", ""))
    found = report.report(held, "delivered", "").residuals
    assert found == ("example check not decidable (did not block): unit m.f: not decidable from the example's calls",)


def test_a_finding_at_a_digest_the_unit_no_longer_has_is_not_reported():
    held = _checked_state(("example_check", "bounded", "x"))
    stale = dataclasses.replace(held, confirmations=tuple(dataclasses.replace(c, digest="old") for c in held.confirmations))
    assert report.report(stale, "handed_back", "r").residuals == ()
