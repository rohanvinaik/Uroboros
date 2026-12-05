"""Tests for uroboros/detective_adapter.py: Detective as a source (L5, part 2, unit 2). The parsing and the mapping run
against canned Detective JSON through a fake runner; one live test runs the real Detective and is skipped unless
UROBOROS_LIVE_DETECTIVE is set."""

import json
import os
import subprocess
from typing import cast

import pytest

from uroboros import detective_adapter, separators
from uroboros.brief import read_brief
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit, Op, Role

MODULE = "store"
DECLARATIONS = '''
class Store:
    def __init__(self) -> None: ...
    def put(self, key: str, value: int) -> None: ...
def double(n: int) -> int: ...
def pick(xs: list) -> int: ...
'''
DOUBLE = (MODULE, "double")
PUT = (MODULE, "Store", "put")
PICK = (MODULE, "pick")


def brief():
    return read_brief("Numbers and a store.", MODULE, DECLARATIONS)


class Fake:
    """A runner that returns canned output and records the argv and keywords it was called with."""

    def __init__(self, stdout="", returncode=0, stderr="", timeout=False):
        self.stdout, self.returncode, self.stderr, self.timeout = stdout, returncode, stderr, timeout
        self.calls = []

    def __call__(self, argv, **kwargs):
        self.calls.append((argv, kwargs))
        if self.timeout:
            raise subprocess.TimeoutExpired(argv, cast(float, kwargs.get("timeout")))
        return subprocess.CompletedProcess(argv, self.returncode, self.stdout, self.stderr)


def report(verdicts=(), exit_code=1, exit_causes=("a_cause",), unclassified=(), error=None):
    return json.dumps({
        "exit_code": exit_code,
        "exit_meaning": "gap_or_refusal",
        "exit_causes": list(exit_causes),
        "error": error,
        "survivor_report": None if error else {"verdicts": list(verdicts), "unclassified": list(unclassified)},
    })


def verdict(mutant_id, killable, args=None, original="1", mutant="2"):
    witness = None if not killable else {"args": repr(tuple(cast(list[object], args))), "original": original, "mutant": mutant}
    return {"mutant_id": mutant_id, "category": "arithmetic", "diff_summary": f"change {mutant_id}",
            "killable": killable, "witness": witness, "searched": 3}


def stand(fake, function=DOUBLE, deadline=30.0):
    return detective_adapter.standing("def double(n):\n    return n\n", MODULE, "def test(): pass\n", (function,),
                                      deadline=deadline, run=fake)[0]


def test_the_exit_code_and_causes_are_carried_unchanged():
    fake = Fake(stdout=report(exit_code=2, exit_causes=("needs_two_sign", "some_other")))
    result = stand(fake)
    assert result.function == DOUBLE
    assert result.exit_code == 2
    assert result.exit_meaning == "gap_or_refusal"
    assert result.causes == ("needs_two_sign", "some_other")


def test_a_method_is_run_through_the_script_with_nothing_written_by_detective():
    fake = Fake(stdout=report())
    stand(fake, function=PUT, deadline=12.5)
    argv, kwargs = fake.calls[0]
    assert argv[1] == "-I" and argv[2].endswith(detective_adapter.SCRIPT_NAME)
    plan = json.loads(argv[3])
    assert plan["function"] == "Store.put" and plan["file"] == "store.py"
    assert plan["deadline"] == 12.5 and plan["root"]
    assert kwargs["timeout"] == 25.0 and kwargs["cwd"] == plan["root"]
    assert "write_dir=None" in detective_adapter.CONVERGE_SCRIPT


def test_a_script_that_could_not_call_detective_gives_no_exit_code_and_says_why():
    result = stand(Fake(stdout=report(error="ImportError: no module named Detective")))
    assert result.exit_code is None
    assert result.survivors == ()
    assert "ImportError" in result.detail


def test_unparseable_output_keeps_the_process_code_and_names_the_output():
    result = stand(Fake(stdout="not json at all", returncode=3))
    assert result.exit_code == 3
    assert result.survivors == ()
    assert "not a JSON object" in result.detail


def test_a_run_that_exceeds_its_limit_has_no_exit_code():
    result = stand(Fake(timeout=True), deadline=5.0)
    assert result.exit_code is None
    assert result.survivors == ()
    assert "did not finish within 10.0 s" in result.detail


def test_a_killable_survivor_carries_its_witness_and_an_unkillable_one_does_not():
    fake = Fake(stdout=report(verdicts=[verdict("m1", True, args=(3,), original="6", mutant="9"), verdict("m2", False)]))
    survivors = stand(fake).survivors
    assert survivors[0].mutant_id == "m1"
    assert survivors[0].witness_args == (3,)
    assert (survivors[0].original, survivors[0].mutant) == ("6", "9")
    assert survivors[1].witness_args is None and survivors[1].original is None


def test_unclassified_survivors_are_named_in_the_detail():
    result = stand(Fake(stdout=report(unclassified=["m9 (write refused)"])))
    assert result.detail == "1 survivor(s) with no verdict"


def test_grounding_puts_a_survivor_under_a_speaking_obligation_as_a_probe():
    obligation = Obligation("o1", "required", Op("eq", (Role("result", "int"), Lit(2))),
                            Scope(Unit("function", DOUBLE)), "known", Provenance("brief", (0, 5)))
    standing_value = _standing_with(DOUBLE, [(3,)])
    probes, residuals, _fates = detective_adapter.grounded((standing_value,), brief(), (obligation,))
    assert residuals == ()
    assert probes == (separators.Probe(DOUBLE, (("n", 3),), "expression", ()),)


def test_grounding_with_no_speaking_obligation_is_a_residual():
    standing_value = _standing_with(DOUBLE, [(3,)], original="6", mutant="9")
    probes, residuals, _fates = detective_adapter.grounded((standing_value,), brief(), ())
    assert probes == ()
    assert residuals == (detective_adapter.Residual(DOUBLE, separators.Probe(DOUBLE, (("n", 3),), "expression", ()), "6", "9"),)


def test_a_history_obligation_speaks_for_nothing_here():
    history = HistoryObligation("h1", "required", _empty_history(), (), (), Scope(Unit("function", DOUBLE)), "known",
                                Provenance("brief", (0, 5)))
    _probes, residuals, _fates = detective_adapter.grounded((_standing_with(DOUBLE, [(3,)]),), brief(), (history,))
    assert len(residuals) == 1


def test_an_arity_mismatch_is_not_grounded_and_stays_in_the_standing():
    arity = _standing_with(DOUBLE, [(3, 4)])
    assert detective_adapter.grounded((arity,), brief(), ())[:2] == ((), ())


def test_a_list_argument_grounds_a_list_parameter():
    standing_value = _standing_with(PICK, [([1, 2],)])
    probes, residuals, _fates = detective_adapter.grounded((standing_value,), brief(), ())
    assert probes == ()
    assert residuals == (detective_adapter.Residual(PICK, separators.Probe(PICK, (("xs", [1, 2]),), "expression", ()), "6", "9"),)


def test_a_list_argument_for_an_int_parameter_is_not_grounded():
    standing_value = _standing_with(DOUBLE, [([1, 2],)])
    assert detective_adapter.grounded((standing_value,), brief(), ())[:2] == ((), ())


def test_a_parameter_with_no_declared_sort_takes_any_sort_in_values():
    from uroboros.brief import Callable, Declarations, Brief, Param
    undeclared = Callable(DOUBLE, "function", (Param("n", "", False),), "", "def double(n): ...")
    brief_value = Brief("", (), Declarations(MODULE, (undeclared,)))
    standing_value = _standing_with(DOUBLE, [((1, 2),)])
    probes, residuals, _fates = detective_adapter.grounded((standing_value,), brief_value, ())
    assert residuals == (detective_adapter.Residual(DOUBLE, separators.Probe(DOUBLE, (("n", (1, 2)),), "expression", ()), "6", "9"),)


def test_a_float_argument_does_not_ground_an_int_parameter():
    standing_value = _standing_with(DOUBLE, [(3.0,)])
    assert detective_adapter.grounded((standing_value,), brief(), ())[:2] == ((), ())


def test_a_callable_outside_the_module_is_refused():
    with pytest.raises(ValueError):
        detective_adapter.standing("", MODULE, "", (("other", "f"),), deadline=1, run=Fake())


@pytest.mark.skipif(not os.environ.get("UROBOROS_LIVE_DETECTIVE"), reason="runs the real Detective; set UROBOROS_LIVE_DETECTIVE")
def test_the_real_detective_gives_a_killable_survivor_with_a_witness_on_a_weak_test():
    source = "def double(n):\n    return 2 * n\n"
    test_source = "from store import double\n\n\ndef test_double():\n    assert double(0) == 0\n"
    (result,) = detective_adapter.standing(source, MODULE, test_source, (DOUBLE,), deadline=60)
    assert result.exit_code is not None and result.exit_meaning
    killable = [survivor for survivor in result.survivors if survivor.witness_args is not None]
    assert killable, result
    assert all(survivor.original is not None and survivor.mutant is not None for survivor in killable)


def _standing_with(path, witnesses, original="6", mutant="9"):
    survivors = tuple(
        detective_adapter.Survivor(f"m{i}", "arithmetic", "", tuple(args), original, mutant)
        for i, args in enumerate(witnesses)
    )
    return detective_adapter.Standing(path, 1, "gap_or_refusal", ("a_cause",), survivors, "")


def _empty_history():
    from uroboros.histories import History
    return History(())


def test_a_result_with_no_survivor_report_says_so_in_the_detail():
    payload = json.loads(report())
    payload["survivor_report"] = None
    result = stand(Fake(stdout=json.dumps(payload)))
    assert result.detail == "Detective produced no survivor report"


def test_a_result_missing_its_exit_fields_names_each_of_them():
    payload = {"error": None, "survivor_report": {"verdicts": [], "unclassified": []}}
    result = stand(Fake(stdout=json.dumps(payload)))
    assert result.exit_code is None
    assert result.detail == "Detective's result lacks exit_code, exit_meaning, exit_causes"


def test_the_subprocess_timeout_is_twice_the_deadline_so_detectives_own_cut_comes_back_with_its_exit_code():
    fake = Fake(stdout=report())
    stand(fake, deadline=7.0)
    _argv, kwargs = fake.calls[0]
    assert kwargs["timeout"] == 14.0


# The fate of each survivor.

def clamp_brief():
    return read_brief("clamp", MODULE, "def clamp(value: int, low: int, high: int) -> int: ...\n")


def clamp_obligations():
    from uroboros.terms import Role as R
    scope = Scope(Unit("function", (MODULE, "clamp")))
    provenance = Provenance("brief", (0, 5))
    value, low, high = R("value", "int"), R("low", "int"), R("high", "int")
    ordered = Obligation("ordered", "required", Op("le", (low, high)), scope, "known", provenance)
    inside = Obligation("inside", "required", Op("eq", (R("result", "int"), value)), scope, "known", provenance,
                        Op("and", (Op("le", (low, value)), Op("le", (value, high)))))
    return ordered, inside


def test_each_survivor_has_a_fate_a_probe_a_question_outside_the_inputs_or_no_witness():
    clamp = (MODULE, "clamp")
    survivors = (
        detective_adapter.Survivor("m0", "BOUNDARY", "", (0, 0, 1), "0", "1"),    # inside: the obligation speaks
        detective_adapter.Survivor("m1", "BOUNDARY", "", (0, 0, -1), "0", "1"),   # low > high: outside the inputs
        detective_adapter.Survivor("m2", "BOUNDARY", "", (5, 0, 1), "5", "6"),    # value above high: no applicability holds
        detective_adapter.Survivor("m3", "BOUNDARY", "", None, None, None),        # equivalent as far as Detective found
    )
    standing_value = detective_adapter.Standing(clamp, 1, "gap_or_refusal", (), survivors, "")
    ordered, inside = clamp_obligations()
    probes, residuals, fates = detective_adapter.grounded((standing_value,), clamp_brief(), (ordered, inside))
    assert [(f.mutant_id, f.fate) for f in fates] == [("m0", "grounded_probe"), ("m1", "outside_inputs"),
                                                      ("m2", "question"), ("m3", "no_witness")]
    assert fates[1].witness == (("value", 0), ("low", 0), ("high", -1)) and fates[3].witness is None
    assert [p.assignment for p in probes] == [(("value", 0), ("low", 0), ("high", 1))]
    assert [r.probe.assignment for r in residuals] == [(("value", 5), ("low", 0), ("high", 1))]


def test_a_witness_the_declarations_cannot_express_is_its_own_fate_not_no_witness():
    wrong_sort = detective_adapter.Survivor("m0", "BOUNDARY", "", ([1, 2],), "6", "9")  # a list for an int parameter
    wrong_arity = detective_adapter.Survivor("m1", "BOUNDARY", "", (3, 4), "6", "9")
    none_given = detective_adapter.Survivor("m2", "BOUNDARY", "", None, None, None)
    standing_value = detective_adapter.Standing(DOUBLE, 1, "gap_or_refusal", (), (wrong_sort, wrong_arity, none_given), "")
    probes, residuals, fates = detective_adapter.grounded((standing_value,), brief(), ())
    assert (probes, residuals) == ((), ())
    assert [(f.mutant_id, f.fate) for f in fates] == [("m0", "witness_inexpressible"), ("m1", "witness_inexpressible"),
                                                      ("m2", "no_witness")]
    assert [f.witness_text for f in fates] == ["([1, 2],)", "(3, 4)", None]  # what could not be expressed stays visible


def test_a_residual_is_positive_unless_its_sign_says_otherwise():
    probe = separators.Probe(("m", "f"), (("n", 1),), "expression", ())
    assert detective_adapter.Residual(("m", "f"), probe, "1", "2").sign == "positive"
    assert detective_adapter.Residual(("m", "f"), probe, "1", "2", "negative").sign == "negative"

