"""Tests for the abstract value, the defaults and the floor carried through the run, the report and the episode (docs/BUILD_SPEC.md, Phase 2M,
unit 16, design items 6 to 9)."""

import dataclasses
import types
from typing import Any

import state_fixtures as f
from gse_code_fixtures import fixture_lexicon_third
from uroboros import cli, episode, gse_code, report, restatement, run, state
from uroboros.abstract_value import AbstractValue, StateRole
from uroboros.brief import Span, read_brief
from uroboros.budget import Ceiling, Counters
from uroboros.confirm import ConfirmResult
from uroboros.example_check import Finding
from uroboros.gse_code_tokens import frame_for
from uroboros.partition import Partition, Region
from uroboros.separators import Probe
from uroboros.state import Confirmation, State
from uroboros.terms import AtEvent, Lit, Op, Role

SIZE_DEFAULT = "frame:m.Store.size:values"
TEXT = "A store keeps values. It puts, gets and drops."


def _brief(base=None):
    base = base or f.store_brief()
    return dataclasses.replace(base, text=TEXT, spans=(Span("s1", 0, 5, TEXT[:5]),))


def _state(brief=None, known=(f.P, f.G, f.D), **overrides) -> State:
    fields: dict[str, Any] = dict(
        brief=brief or _brief(), sites=(), facts_digest="", obligations=tuple(known), generated=(), plan=None,
        rival_states=(), resolutions=(), kappas=(), questions=(), answers=(), answered=(), answer_log=(), form_plan=None, incumbent=None,
        candidate=None, writer_reply=None, transition=None, excluded=(), residuals=(), unsupported=(), authored=(), measurements=(),
        counters=Counters(), ceiling=Ceiling(200, "flag"), repeated=False, admission=None, last_move=None, survivors=(),
        partition=Partition((), ()), repairs=(), confirmations=(), attributed=(),
    )
    fields.update(overrides)
    return State(**fields)


def test_the_restatement_has_no_line_of_a_frame_default_and_the_report_names_the_default_standing():
    current = _state()
    text = state.restated(current, "m.Store").text
    assert "frame:" not in text and "frame_default" not in text
    made = report.report(current, report.DELIVERED, "")
    assert (SIZE_DEFAULT, 0) in made.defaults
    assert f"frame default {SIZE_DEFAULT}: standing, checked by 0 tests" in report.render(made)
    assert "known" not in [line for line in report.render(made).splitlines() if SIZE_DEFAULT in line][0]


def test_a_default_an_example_defeats_is_suspended_with_the_example_and_is_not_in_force():
    current = _state()
    finding = Finding("x1", "defeats_default", (SIZE_DEFAULT,), "the example at brief line 3 contradicts the readings only through the frame default")
    digest = state.restated(current, "m.Store").digest
    held = Confirmation("m.Store", digest, ConfirmResult("example_check", "defeats_default", "", None, None, (finding,)), ())
    current = dataclasses.replace(current, confirmations=(held,))
    assert state.suspensions(current) == ((SIZE_DEFAULT, finding.detail),)
    assert SIZE_DEFAULT not in [ob.id for ob in state.defaults_in_force(current)]
    text = report.render(report.report(current, report.DELIVERED, ""))
    assert f"frame default {SIZE_DEFAULT}: suspended by {finding.detail}" in text
    assert f"frame default {SIZE_DEFAULT}: standing" not in text


def test_a_class_with_no_abstract_value_says_so_and_has_no_floor_line():
    bare = dataclasses.replace(f.store_brief(), abstract=())
    text = report.render(report.report(_state(brief=_brief(bare), known=()), report.DELIVERED, ""))
    assert "state: m.Store: no abstract value" in text and "floor:" not in text


def test_a_region_over_a_state_probe_is_encoded_with_what_it_rests_on_and_suspended():
    probe = Probe(f.STORE + ("size",), (("values@before", {}),), "state", ("e1",))
    region = Region(probe, "dof_plus", (), (), (), (), (), "", (SIZE_DEFAULT,), (SIZE_DEFAULT,))
    fields = episode.encode(region)["fields"]
    assert episode.encode((SIZE_DEFAULT,)) == fields["rests_on"] and episode.encode((SIZE_DEFAULT,)) == fields["suspended"]


def test_the_report_counts_the_floor_and_the_regions_resting_on_defaults():
    probe = Probe(f.STORE + ("size",), (("values@before", {}),), "state", ("e1",))
    other = Probe(f.STORE + ("get",), (("key", "a"), ("values@before", {})), "state", ("e1",))
    regions = (Region(probe, "dof_plus", (), (), (), (), (), "", (SIZE_DEFAULT,)), Region(other, "dof_plus", (), (), (), (), (), ""))
    made = report.report(_state(partition=Partition(regions, ())), report.DELIVERED, "")
    assert made.floor == (1, 1)
    assert "floor: 1 regions warranted by known premises; 1 rest on frame defaults" in report.render(made)


def test_a_delivery_resting_on_a_default_ends_delivered_on_defaults_and_names_each_default():
    current = _state()
    assert state.ending_of(current) == "delivered_on_defaults"
    made = report.report(current, report.DELIVERED_ON_DEFAULTS, "")
    assert made.outcome == "delivered_on_defaults" and "outcome: delivered_on_defaults" in report.render(made)
    assert [ident for ident, _k in made.defaults] == [ob.id for ob in state.defaults_in_force(current)]
    assert "delivered on defaults" in cli.EXIT_CODES and run.DELIVERED_ON_DEFAULTS == "delivered_on_defaults"


def test_a_delivery_with_every_role_constrained_by_a_sentence_ends_delivered():
    keep_get = f.store_ob("KG", "get", f.eq(f.AFTER, f.BEFORE))
    keep_size = f.store_ob("KS", "size", f.eq(f.AFTER, f.BEFORE))
    current = _state(known=(f.P, f.G, f.D, f.S, keep_get, keep_size))
    assert state.defaults_in_force(current) == () and state.ending_of(current) == "delivered"
    assert report.render(report.report(current, report.DELIVERED, "")).count("frame default") == 0


def test_an_effect_no_observer_method_reads_is_named_and_a_default_covered_role_is_not():
    declarations = "class Stash:\n    def add(self, x: int) -> None: ...\n    def count(self) -> int: ...\n"
    stash = ("m", "Stash")
    value = AbstractValue("av", stash, (StateRole("items", "sequence", ("int",)), StateRole("log", "sequence", ("int",))), "known", f.SPAN)
    brief = _brief(dataclasses.replace(read_brief("A.", "m", declarations), abstract=(value,)))
    items_b, items_a, log_b, log_a = AtEvent("items", "before"), AtEvent("items", "after"), AtEvent("log", "before"), AtEvent("log", "after")
    x = Role("x", "int")
    known = (f.ob("A1", stash, "add", f.eq(items_a, Op("append", (items_b, x)))), f.ob("L", stash, "add", f.eq(log_a, Op("append", (log_b, x)))),
             f.ob("K", stash, "count", f.eq(Role("result", "int"), Op("len", (items_b,)))))
    current = _state(brief=brief, known=known)
    assert state.unobserved(current) == (("add", "log"),)
    assert "unobserved: add changes log; no observer method reads it" in report.render(report.report(current, report.DELIVERED, ""))


def _floor_run(text: str, spans: tuple[Span, ...]):
    """A real Run over a bare Store brief read in the third register with the fixture lexicon: the deterministic step is the one the loop takes."""
    import io

    from uroboros import budget, record

    bare = dataclasses.replace(f.store_brief(), abstract=())
    brief = dataclasses.replace(bare, text=text, spans=spans)
    lexicon = fixture_lexicon_third()
    read_code = lambda b, span, *, number_from: gse_code.read_span(b, span, lexicon, registers=("first", "third"), number_from=number_from)  # noqa: E731
    base = cli.real_instruments()
    tools = run.Instruments(**{**base.__dict__, "read_code": read_code, "lexicon": lexicon, "registers": ("first", "third")})
    options = run.Options("m", "operator", budget.Ceiling(200, "flag"), 5.0, 5.0, 5.0, False)
    return run.Run(brief, "", options, tools, record.open_record(__import__("pathlib").Path(__import__("tempfile").mkdtemp())), io.StringIO(), io.StringIO())


def test_a_holding_sentence_proposes_a_value_that_is_known_when_the_span_is_read_and_the_digest_stays():
    text = "A Store holds values under keys."
    made = _floor_run(text, (Span("s1", 0, len(text), text),))
    run._take_reading(made, made.brief.spans[0])
    (proposed,) = made.read_codes["s1"].values
    assert proposed.status == "proposed" and made.brief.abstract == ()
    before = restatement.restate("m.Store", (), made.brief, (proposed,))
    run._settle_values(made)  # every site of the span is resolved (there is none): the reader read the holding sentence whole
    (known,) = made.brief.abstract
    assert (known.status, known.roles) == ("known", proposed.roles)
    after = restatement.restate("m.Store", (), made.brief, state.values_of_unit(made.brief, "m.Store"))
    assert after.digest == before.digest and "holds values, a map from str keys to int values" in before.text


def test_a_span_that_holds_and_starts_reads_the_roles_its_own_holding_sentence_proposes():
    bare = dataclasses.replace(f.store_brief(), abstract=())
    text = "A Store holds values under keys. A Store starts empty."
    read = gse_code.read(text, frame_for(bare, f.STORE, ("first", "third")), fixture_lexicon_third(), span=(0, len(text)), id_prefix="s1")
    assert read.code == "read" and [ob.body for ob in read.obligations] == [f.eq(f.AFTER, Lit({}))]
    assert [role.name for value in read.values for role in value.roles] == ["values"]


# A holding sentence and a method sentence in separate spans of one unit (the lead's decision, 2026-12-08: a span's Frame is the known values
# plus every proposed value of the same unit's spans).

SEPARATE = "A Store holds values under keys. put stores the value under the key."
HOLD_SPAN, PUT_SPAN = Span("s1", 0, 32, SEPARATE[:32]), Span("s2", 33, len(SEPARATE), SEPARATE[33:])


def _separate():
    bare = dataclasses.replace(f.store_brief(), abstract=())
    brief = dataclasses.replace(bare, text=SEPARATE, spans=(HOLD_SPAN, PUT_SPAN))
    lexicon = fixture_lexicon_third()
    held = gse_code.read_span(brief, HOLD_SPAN, lexicon, registers=("first", "third"))
    return brief, lexicon, held


def test_a_method_span_reads_with_the_proposed_values_of_the_other_spans_of_its_unit():
    brief, lexicon, held = _separate()
    assert held.values and gse_code.read_span(brief, PUT_SPAN, lexicon, registers=("first", "third")).code == "refused"
    fake = types.SimpleNamespace(brief=brief, read_codes={"s1": held})
    view = run._with_proposals(fake, PUT_SPAN)  # type: ignore[arg-type]
    read = gse_code.read_span(view, PUT_SPAN, lexicon, registers=("first", "third"))
    assert read.code == "read" and [ob.body for ob in read.obligations] == [f.eq(f.AFTER, Op("put", (f.BEFORE, f.KEY, f.VALUE)))]
    assert fake.brief.abstract == ()  # the brief itself keeps only the known values


def test_a_unit_whose_holding_sentence_is_a_span_of_its_own_is_due_for_its_audit_once_both_spans_are_decided():
    made = _floor_run(SEPARATE, (HOLD_SPAN, PUT_SPAN))
    for span in (HOLD_SPAN, PUT_SPAN):
        run._take_reading(made, span)
    run._settle_values(made)
    current = run.assemble(made)
    assert [reading.ending.code for reading in current.sites] == ["resolved"] and state.undecided_spans(current) == ()
    assert state.decided(current, "s1") and state.decided(current, "s2")
    assert state.units_due(current) == ("m.Store",)
    audited = dataclasses.replace(current, confirmations=(Confirmation("m.Store", state.restated(current, "m.Store").digest,
                                                                       ConfirmResult("confirmer", "addition", "", None, None, None), ()),))
    assert state.units_due(audited) == (), "a Confirmation of any code at the digest holds: a dissent is one call and never a loop"


def test_a_unit_that_only_holds_is_due_once_its_span_is_read():
    text = "A Store holds values under keys."
    made = _floor_run(text, (Span("s1", 0, len(text), text),))
    assert state.undecided_spans(run.assemble(made)) == ("s1",)
    run._take_reading(made, made.brief.spans[0])
    run._settle_values(made)
    current = run.assemble(made)
    assert state.undecided_spans(current) == () and state.units_due(current) == ("m.Store",)


# The proposals of the unit's spans go alongside any known value (the lead's decision, 2026-12-08), and a proposer is read first.

def test_a_class_with_a_known_value_still_gains_the_role_another_span_proposes():
    declarations = "class Store:\n    values: dict[str, int]\n    def put(self, key: str, value: int) -> None: ...\n    def size(self) -> int: ...\n"
    brief = read_brief("A.", "m", declarations)
    proposed = AbstractValue("s1.state", f.STORE, (StateRole("counts", "map", ("str", "int")),), "proposed", f.SPAN)
    held = gse_code.Reading("read", (), (), (), (), {}, (proposed,))
    fake = types.SimpleNamespace(brief=brief, read_codes={"s1": held})
    view = run._with_proposals(fake, Span("s2", 33, 60, "x"))  # type: ignore[arg-type]
    assert [value.id for value in view.abstract] == ["m.Store.state", "s1.state"]
    frame = frame_for(view, ("m", "Store", "size"), ("first", "third"))
    assert [role.name for role in frame.state] == ["values", "counts"]


def test_the_span_that_proposes_a_role_is_read_before_the_spans_that_need_it():
    brief, lexicon, _held = _separate()
    reversed_brief = dataclasses.replace(brief, spans=(PUT_SPAN, HOLD_SPAN))
    fake = types.SimpleNamespace(
        brief=reversed_brief, read_codes={}, instruments=types.SimpleNamespace(
            registers=("first", "third"), read_code=lambda b, span, **_k: gse_code.read_span(b, span, lexicon, registers=("first", "third"))))
    assert run._proposers_first(fake, ("s2", "s1")) == ["s1", "s2"]  # type: ignore[arg-type]
    assert run._proposers_first(fake, ("s1", "s2")) == ["s1", "s2"]  # type: ignore[arg-type]


def test_a_run_with_no_third_register_keeps_the_order_of_its_spans():
    fake = types.SimpleNamespace(brief=f.store_brief(), read_codes={}, instruments=types.SimpleNamespace(registers=("first", "second"), read_code=None))
    assert run._proposers_first(fake, ("s2", "s1")) == ["s2", "s1"]  # type: ignore[arg-type]


def test_the_sites_are_closed_in_a_brief_with_the_values_every_reading_gave_taken_as_known():
    brief, _lexicon, held = _separate()
    fake = types.SimpleNamespace(brief=brief, read_codes={"s1": held})
    view = run._closure_brief(fake)  # type: ignore[arg-type]
    assert [value.status for value in view.abstract] == ["known"] and fake.brief.abstract == ()


def test_a_suspended_default_gets_a_point_rival_for_each_candidate_outcome_at_each_state_probe_of_its_method():
    from uroboros import frame_default, op_point
    brief = _brief()
    known = (f.C, f.P, f.G, f.D, f.S)
    suspended = dataclasses.replace(next(ob for ob in frame_default.defaults(brief, known) if ob.id == SIZE_DEFAULT), sign="open")
    made = op_point.point_rivals(known + (suspended,), (), brief, 200)
    rivals = [entry for entry in made if entry.obligation_id == SIZE_DEFAULT]
    assert rivals and all(entry.code == "generated" for entry in rivals)
    assert all(entry.rival.rival.sign == "open" for entry in rivals if entry.rival is not None)  # type: ignore[union-attr]
    assert not op_point.point_rivals(known + (suspended,), (), brief)[-1].code == "generated"  # with no ceiling there are no probes to ground them
