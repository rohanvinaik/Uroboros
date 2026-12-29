"""σ of the intended program, before any code (``uroboros/harness/sigma.py``, ``premises.reference_source``, the σ
route in ``budget.route`` and the rows ``contract.play`` writes; docs/ARCHITECTURE.md, The build, item 4). σ is the
teaching dimension: Detective converges the reference alone, its samples the teaching set's calls, so it counts
examples. Every rendered reference runs under pytest in the sandbox; Detective runs only in a temporary project. No
model is called."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import pytest

from uroboros.harness import budget, contract, detective, premises, sigma, teaching
from uroboros.harness.model import TransportError

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
MODEL = contract.LINE_MODEL
RENDERED = [
    ("age-bands.form.json", "age_band"),
    ("duration.form.json", "parse_duration"),
    ("isbn.form.json", "is_valid_isbn10.isbn_checksum.isbn_digit"),
    ("isbn.form.json", "is_valid_isbn10.isbn_checksum"),
    ("isbn.form.json", "is_valid_isbn10"),
    ("money.form.json", "percent_of"),
    ("pairs.form.json", "read_settings.read_pair"),
    ("usage-bill.form.json", "total_cents.excess_units"),
    ("usage-bill.form.json", "total_cents"),
]
UNRENDERED = [
    ("pairs.form.json", "read_settings", "reference:silent"),
    ("ranges.form.json", "merge_ranges", "reference:properties"),
    ("slug.form.json", "slugify", "reference:properties"),
]
ENGINE = detective.engine()["state"] == "ok"


def seated(name: str) -> dict:
    code, built = contract.seat_contract(json.loads((EXAMPLES / name).read_text()))
    assert code == "ok"
    return built


def expr(source: str) -> dict:
    return contract.json_from_ast(ast.parse(source, mode="eval").body)[1]


@pytest.fixture
def confirmed(monkeypatch):
    """Every compiled set of premises read as confirmed. The teacher's confirmation is teaching's gate, and it is not
    what these tests are about: a reference is the same program confirmed or not."""
    monkeypatch.setattr(premises, "_state", lambda compiled: compiled if isinstance(compiled, str) else "known")


@pytest.fixture
def shipped(tmp_path, monkeypatch):
    """A temporary calibration.json in place of the package's; write it with ``shipped(obj)``."""
    path = tmp_path / "calibration.json"
    path.write_text("{}")
    monkeypatch.setattr(budget, "SHIPPED", path)

    def write(obj: object) -> Path:
        path.write_text(json.dumps(obj))
        return path

    return write


def run_pytest(folder: Path, path: str, module: str, tests: str) -> dict:
    """The tests run against a module under pytest, in the sandbox: each test's name to whether it passed."""
    (folder / path).write_text(module)
    (folder / "tests").mkdir()
    (folder / "tests" / "test_module.py").write_text(tests)
    (folder / "pytest.ini").write_text("[pytest]\npythonpath = .\n")
    (folder / "conftest.py").write_text(premises._RECORDER)
    command = detective.sandboxed([sys.executable, "-I", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", str(folder / "pytest.ini"), "tests"], folder)
    subprocess.run(command, cwd=folder, capture_output=True, text=True, check=False, timeout=600)
    return {o["test"]: o["passed"] for o in json.loads((folder / "outcomes.json").read_text())}


# ── premises.reference_source ────────────────────────────────────────────────────────────────────────────────────


def test_every_example_function_renders_or_names_why_not():
    """The nine functions whose premises define a result everywhere render; the others name why not, and their σ is
    unmeasured."""
    for name, qualname in RENDERED:
        code, source = premises.reference_source(seated(name), qualname)
        assert code == "ok" and source, (qualname, code)
        ast.parse(source)
    for name, qualname, why in UNRENDERED:
        assert premises.reference_source(seated(name), qualname) == (why, "")


def test_rules_render_as_a_guarded_if_chain_in_rule_order():
    code, source = premises.reference_source(seated("age-bands.form.json"), "age_band")
    assert code == "ok"
    function = ast.parse(source).body[0]
    assert isinstance(function, ast.FunctionDef) and function.name == "age_band"
    assert [argument.arg for argument in function.args.args] == ["age"]
    # Snapshot assignments isolate observations; the ordered decisions remain
    # the same guarded chain. Isolation itself is exercised through execution.
    guards = [node for node in function.body if not isinstance(node, (ast.Assign, ast.ImportFrom))]
    assert ast.unparse(ast.Module(body=guards, type_ignores=[])) == (
        "if age >= 0 and age <= 12:\n    return 'child'\n"
        "if age >= 13 and age <= 19:\n    return 'teen'\n"
        "if age >= 20 and age <= 64:\n    return 'adult'\n"
        "if age >= 65:\n    return 'senior'\n"
        "if age < 0:\n    raise ValueError"
    )


def test_a_refusal_is_the_raise_first_and_a_definition_reads_its_functions_through_their_own_references():
    """``isbn_checksum``'s refusal raises before its definition, which reads ``isbn_digit`` by its own reference;
    ``refuses(isbn_checksum, ...)`` reads only the refusal, through a predicate, never computing the checksum."""
    code, source = premises.reference_source(seated("isbn.form.json"), "is_valid_isbn10")
    assert code == "ok"
    tree = ast.parse(source)
    functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    assert list(functions) == ["isbn_digit", "isbn_checksum", "_refuses_isbn_checksum", "is_valid_isbn10"]
    checksum = [node for node in functions["isbn_checksum"].body if not isinstance(node, (ast.Assign, ast.ImportFrom))]
    assert len(checksum) == 2
    assert isinstance(checksum[0], ast.If) and isinstance(checksum[0].body[0], ast.Raise) and isinstance(checksum[1], ast.Return)
    returned = [n.value for n in ast.walk(functions["_refuses_isbn_checksum"]) if isinstance(n, ast.Return)]
    assert sorted(ast.literal_eval(value) for value in returned) == [False, True]
    called = {n.func.id for n in ast.walk(functions["_refuses_isbn_checksum"]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert called == {"len", "all", "_premise_snapshot"}  # snapshot plus refusal condition; no checksum or digit computation
    assert "_refuses_isbn_checksum(text.replace('-', ''))" in ast.unparse(functions["is_valid_isbn10"])
    assert "refuses(" not in source.replace("_refuses_", "")


def test_a_function_read_that_cannot_render_is_named():
    """A defining relation that reads a function whose premises define no result cannot render: the code names the
    function read."""
    built = seated("usage-bill.form.json")
    node = contract._find(built, "total_cents.excess_units")[0]
    node["premises"]["relations"] = [{**node["premises"]["relations"][0], "holds": "result >= 0"}]
    assert premises.reference_source(built, "total_cents") == ("reference:properties@total_cents.excess_units", "")


def test_rules_that_leave_a_region_open_or_overlap_do_not_render():
    built = seated("age-bands.form.json")
    rules = contract._find(built, "age_band")[0]["premises"]["rules"]
    rules[:] = [rule for rule in rules if rule["id"] != "senior"]
    assert premises.reference_source(built, "age_band") == ("reference:uncovered", "")
    built = seated("age-bands.form.json")
    rules = contract._find(built, "age_band")[0]["premises"]["rules"]
    rules[0]["when"] = [["age", ">=", 0], ["age", "<=", 13]]
    assert premises.reference_source(built, "age_band") == ("reference:overlap", "")


def test_an_exception_that_is_not_a_builtin_is_declared():
    built = seated("age-bands.form.json")
    held = contract._find(built, "age_band")[0]["premises"]
    held["results"] = [r if r != "raises:ValueError" else "raises:NegativeAge" for r in held["results"]]
    held["rules"][-1]["then"] = "raises:NegativeAge"
    code, source = premises.reference_source(built, "age_band")
    assert code == "ok"
    assert source.startswith("class NegativeAge(Exception):\n    pass\n") and "raise NegativeAge" in source


@pytest.mark.parametrize(("name", "qualname"), RENDERED)
def test_the_rendered_reference_passes_its_intent_tests_and_equals_the_reference_on_the_derived_sample(name, qualname, tmp_path, confirmed):
    """Run in the sandbox against the rendered source: the function's authored intent tests, and the tests teaching
    derives from its premises, whose every expected value is the evaluator's reference at a sampled point."""
    built = seated(name)
    code, source = premises.reference_source(built, qualname)
    assert code == "ok"
    taught, derived = teaching.intent_tests(built, qualname)
    assert taught == "ok", taught
    authored = "\n".join(built["test_imports"]) + "\n\n\n" + contract._find(built, qualname)[0]["intent_test"]["source"]
    tests = authored + "\n\n" + derived
    outcomes = run_pytest(tmp_path, built["path"], sigma._module(built, source), tests)
    function = contract._find(built, qualname)[0]["function"]
    assert any(test.startswith(f"test_{function}_premise_") for test in outcomes)
    assert outcomes and all(outcomes.values()), {test: passed for test, passed in outcomes.items() if not passed}


# ── sigma.measure ────────────────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.skipif(not ENGINE, reason="Detective's checkout is not on this machine")
def test_sigma_of_age_bands_reference_is_measured_on_the_teaching_examples_and_kept_by_its_digest(tmp_path, monkeypatch, confirmed):
    """Detective converges the reference alone, with the teaching set's calls as its samples: σ counts examples."""
    monkeypatch.setattr(sigma, "_MEASURED", {})
    built = seated("age-bands.form.json")
    cache = tmp_path / "run" / "sigma.json"
    measured = sigma.measure(built, "age_band", cache=cache)
    digest = premises.digest(premises.compile_premises(built, "age_band"))
    assert (measured["digest"], measured["why"], measured["regime"]) == (digest, "converge:settled", sigma.TEACHING)
    assert isinstance(measured["sigma"], int) and measured["sigma"] > len(seated("age-bands.form.json")["body"][0]["premises"]["rules"])
    kept = json.loads(cache.read_text())[digest]
    assert (kept["sigma"], kept["regime"]) == (measured["sigma"], sigma.TEACHING)

    def unexpected(*_args):
        raise AssertionError("measured again")

    monkeypatch.setattr(sigma, "_MEASURED", {})
    monkeypatch.setattr(sigma, "_converged", unexpected)
    assert sigma.measure(built, "age_band", cache=cache) == measured  # the run's cache: no second converge


def counting(monkeypatch) -> list:
    """``sigma._converged`` replaced: each measurement's samples kept, σ the count of measurements so far."""
    monkeypatch.setattr(sigma, "_MEASURED", {})
    runs: list = []
    monkeypatch.setattr(sigma, "_converged", lambda *args: runs.append(args[3]) or (len(runs), "converge:settled", True))
    return runs


def test_the_samples_are_the_teaching_sets_calls_and_the_authored_tests_change_nothing(tmp_path, monkeypatch, confirmed):
    runs = counting(monkeypatch)
    built = seated("age-bands.form.json")
    cache = tmp_path / "sigma.json"
    first = sigma.measure(built, "age_band", {"state": "ok"}, cache=cache)
    assert first["regime"] == sigma.TEACHING
    taught = teaching.derive(built, "age_band")
    calls = {sigma._tuple(case["call"]["args"]) for test in taught["tests"] for case in test["cases"]}
    assert set(runs[0]) == calls and len(runs[0]) == len(calls) and {"(12,)", "(13,)", "(-1,)"} <= calls
    contract._find(built, "age_band")[0]["intent_test"]["source"] += "\n\ndef test_age_band_at_zero():\n    assert age_band(0) == 'child'\n"
    assert sigma.measure(built, "age_band", {"state": "ok"}, cache=cache) == first and len(runs) == 1


def test_where_teaching_refuses_the_intent_tests_literal_calls_are_the_samples_and_their_change_remeasures(tmp_path, monkeypatch):
    """Unconfirmed premises teach nothing; the authored tests' literal calls, bound to the parameters, stand in, under
    their own regime. A loop's variable is no literal, and a call's keyword binds by name."""
    runs = counting(monkeypatch)
    built = seated("usage-bill.form.json")
    node = contract._find(built, "total_cents.excess_units")[0]
    node["premises"]["status"] = "proposed"
    node["premises"].pop("confirmation")
    node["intent_test"]["source"] = "def test_a():\n    for u in range(3):\n        excess_units(u, 1)\n    assert excess_units(5, included=2) == 3\n    assert excess_units(1, 2) == 0\n"
    cache = tmp_path / "sigma.json"
    first = sigma.measure(built, "total_cents.excess_units", {"state": "ok"}, cache=cache)
    assert first["regime"] == sigma.INTENT_CALLS and runs == [["(5, 2)", "(1, 2)"]]
    node["intent_test"]["source"] += "\n\ndef test_b():\n    assert excess_units(9, 9) == 0\n"
    again = sigma.measure(built, "total_cents.excess_units", {"state": "ok"}, cache=cache)
    assert again["digest"] == first["digest"] and (first["sigma"], again["sigma"]) == (1, 2) and runs[1][-1] == "(9, 9)"


def test_unmeasured_sigma_names_why(monkeypatch):
    monkeypatch.setattr(sigma, "_MEASURED", {})
    assert sigma.measure(seated("pairs.form.json"), "read_settings")["why"] == "reference:silent"
    assert sigma.measure(seated("ranges.form.json"), "merge_ranges")["sigma"] is None
    built = seated("age-bands.form.json")
    digest = premises.digest(premises.compile_premises(built, "age_band"))
    assert sigma.measure(built, "age_band", {"state": "detective_unset"}) == {"sigma": None, "why": "detective_unset", "digest": digest, "regime": sigma.TEACHING}
    node = contract._find(built, "age_band")[0]
    node["premises"]["status"] = "proposed"  # teaching refuses premises not confirmed, so only intent calls could sample
    node["premises"].pop("confirmation")
    node["intent_test"]["source"] = "def test_a():\n    for age in range(3):\n        age_band(age)\n"
    assert sigma.measure(built, "age_band", {"state": "ok"}) == {"sigma": None, "why": sigma.NO_SAMPLES, "digest": digest, "regime": None}


DONE = {"minimal_test_count": 4, "decision": {"verb": "converge", "code": "settled", "route": "", "step": {"kind": "done"}}}


def scripted(monkeypatch, *payloads) -> list:
    """``detective.run`` replaced by its payloads in order: each command kept with the workspace's files then."""
    monkeypatch.setattr(sigma, "_MEASURED", {})
    seen: list = []
    left = list(payloads)

    def run(argv, workspace, eng, timeout_s):
        seen.append((argv, sorted(str(p.relative_to(workspace)) for p in workspace.rglob("*") if p.is_file())))
        return {"payload": left.pop(0), "ledger": {}}

    monkeypatch.setattr(detective, "run", run)
    return seen


@pytest.mark.parametrize(
    ("payload", "why", "kept"),
    [
        (None, "detective:unparsed", False),
        ({"decision": {"verb": "converge", "code": "stuck", "route": "", "step": {"kind": "stop"}}}, "converge:stuck", True),
        ({"decision": {"verb": "converge", "code": "settled", "route": "", "step": {"kind": "done"}}}, sigma.NO_COUNT, True),
        (DONE, "converge:settled", True),
    ],
)
def test_only_detectives_done_measures_and_only_an_answer_is_kept(tmp_path, monkeypatch, payload, why, kept):
    seen = scripted(monkeypatch, payload)
    cache = tmp_path / "sigma.json"
    measured = sigma.measure(seated("money.form.json"), "percent_of", {"state": "ok"}, cache=cache)
    assert measured["why"] == why and measured["sigma"] == (4 if why == "converge:settled" else None)
    assert cache.exists() is kept
    [(argv, files)] = seen
    assert argv[:2] == ["converge", "money.py::percent_of"] and "--two-sign" in argv and "--project-root" in argv
    assert argv.count("--input") > 1 and files == ["money.py", "pytest.ini"]  # the reference alone: no authored test


@pytest.mark.parametrize(("cover_exactness", "why"), [("exact", "converge:settled"), ("bounded", "converge:settled:bounded_cover")])
def test_a_done_cover_is_named_bounded_only_when_it_is_a_bound_and_the_count_passes_through(tmp_path, monkeypatch, cover_exactness, why):
    scripted(monkeypatch, {**DONE, "cover_exactness": cover_exactness})
    measured = sigma.measure(seated("money.form.json"), "percent_of", {"state": "ok"}, cache=tmp_path / "sigma.json")
    assert (measured["sigma"], measured["why"]) == (4, why)


def test_the_count_and_its_ending_name_a_bounded_cover_and_pass_the_count_through():
    assert sigma._count({"minimal_test_count": 3, "cover_exactness": "bounded"}, "converge:settled") == (3, "converge:settled:bounded_cover", True)
    assert sigma._count({"minimal_test_count": 3, "cover_exactness": "exact"}, "converge:settled") == (3, "converge:settled", True)
    assert sigma._count({"minimal_test_count": 3, "cover_exactness": "bounded"}, "converge:close_the_gap:message_only") == (
        3,
        "converge:close_the_gap:message_only:bounded_cover",
        True,
    )
    assert sigma._count({"cover_exactness": "bounded"}, "converge:settled") == (None, sigma.NO_COUNT, True)


def plan(*items: dict, killable: list | None = None) -> dict:
    """A converge stopped on a test plan, its line axis complete; ``killable`` Detective's killable mutants (its
    plan's, unless given)."""
    state = {"killable": [i["mutant_id"] for i in items] if killable is None else killable}
    step = {"kind": "write_test", "argv": None, "then": ["converge", "money.py::percent_of", "--two-sign"], "remedy": ""}
    decision = {"verb": "converge", "code": "close_the_gap", "route": "", "step": step, "plan": {"kind": "hand_pin", "items": list(items)}, "state": state}
    return {"decision": decision, "minimal_test_count": 5, "line_complete": True}


def item(original: str, mutant: str, test: str = "def test_pinned():\n    assert percent_of(1, 2) == 0\n") -> dict:
    return {"input": "(1, 2)", "original": original, "mutant": mutant, "mutant_id": f"VALUE_{len(original)}{len(mutant)}", "test": test, "test_status": "rendered"}


def test_mutants_told_apart_only_by_an_exceptions_message_are_outside_sigma(monkeypatch):
    """The premises read a refusal by its class: when Detective's record says such mutants are all it has left, σ is
    read there."""
    scripted(monkeypatch, plan(item("<raised ValueError>", "<raised ValueError: empty separator>")))
    measured = sigma.measure(seated("money.form.json"), "percent_of", {"state": "ok"})
    assert (measured["sigma"], measured["why"]) == (5, "converge:close_the_gap:message_only")


def test_message_only_mutants_with_others_behind_them_end_as_the_lines_hand_back(monkeypatch):
    """A plan shows the next step only: other killable mutants, or an incomplete line axis, keep σ unmeasured."""
    message = item("<raised ValueError>", "<raised ValueError: empty separator>")
    behind = plan(message, killable=[message["mutant_id"], "SWAP_1"])
    scripted(monkeypatch, behind)
    assert sigma.measure(seated("money.form.json"), "percent_of", {"state": "ok"})["why"] == "converge:close_the_gap:same_type_mutant_message:0"
    scripted(monkeypatch, {**plan(message), "line_complete": False})
    assert sigma.measure(seated("money.form.json"), "percent_of", {"state": "ok"})["sigma"] is None


def test_detectives_own_tests_are_written_and_the_converge_resumed_with_no_model(monkeypatch):
    seen = scripted(monkeypatch, plan(item("0", "1"), item("<raised ValueError>", "<raised ValueError: x>")), DONE)
    measured = sigma.measure(seated("money.form.json"), "percent_of", {"state": "ok"})
    assert (measured["sigma"], measured["why"]) == (4, "converge:settled")
    (_first, _), (then, files) = seen
    assert then[:2] == ["converge", "money.py::percent_of"] and "tests/test_money_asked.py" in files


def test_a_move_that_needs_a_judgement_ends_the_measurement(monkeypatch):
    scripted(monkeypatch, plan(item("<raised ValueError>", "<raised TypeError>"), item("1", "<raised ValueError>")))
    assert sigma.measure(seated("money.form.json"), "percent_of", {"state": "ok"})["why"] == "converge:close_the_gap:only_mutant_raises:1"


def test_the_cache_is_the_runs_beside_its_round_folders(tmp_path):
    assert sigma.cache_path(tmp_path / "run" / "round_03") == tmp_path / "run" / "sigma.json"
    assert sigma.cache_path(tmp_path / "play") == tmp_path / "play" / "sigma.json"


# ── budget.route by σ ────────────────────────────────────────────────────────────────────────────────────────────


def row(correct: bool, reference: int | None, form: str = "holes:body", **changes) -> dict:
    """A calibration row as the line writes it, with σ of its function's reference."""
    base = {
        "model": MODEL, "form": form, "qualname": "f", "score": 200, "prompt_chars": 3000, "thinking": False,
        "output_tokens": 400, "prompt_tokens": 1000, "done_reason": "stop", "fill": "filled",
        "route": "done" if correct else "handback", "ending": "done" if correct else "audit:fix_failing_test",
        "sigma": {"total_mutants": 12, "killed": 12, "minimal_test_count": 3}, "sigma_reference": reference,
        "sigma_regime": None if reference is None else sigma.TEACHING, "route_by": "form" if reference is None else "sigma", "correct": correct,
    }
    return {**base, **changes}


def routed(shipped, rows: list, sigma_f: object, record: dict | None = None, regime: str = sigma.TEACHING) -> str:
    """The route for a function of σ ``sigma_f`` (under ``regime``) in a form the profile has not measured, given the
    shipped rows."""
    shipped({MODEL: {"holes:body": {"margin": 2.0, "rows": rows}}})
    return budget.route(MODEL, record or contract.MODELS[MODEL], "holes:body", sigma=sigma_f, regime=regime)


def test_three_failures_at_least_as_hard_and_none_correct_decompose(shipped):
    assert routed(shipped, [row(False, s, qualname=q) for s, q in ((5, "a"), (6, "b"), (8, "c"))], 5) == "decompose"


def test_one_success_at_least_as_hard_keeps_it_a_call(shipped):
    failures = [row(False, s, qualname=q) for s, q in ((5, "a"), (6, "b"), (8, "c"))]
    assert routed(shipped, [*failures, row(True, 9)], 5) == "call"
    assert routed(shipped, [*failures, row(True, 4)], 5) == "decompose"  # a success on an easier function says nothing


def test_failures_only_on_easier_functions_keep_it_a_call(shipped):
    failures = [row(False, s, qualname=q) for s, q in ((2, "a"), (3, "b"), (4, "c"))]
    assert routed(shipped, failures, 5) == "call"
    assert routed(shipped, failures, 3) == "call"  # two at least as hard: not yet a measurement
    assert routed(shipped, failures, 2) == "decompose"


def test_unmeasured_sigma_falls_back_to_the_form_and_rows_without_sigma_never_count_by_sigma(shipped):
    unmeasured = [row(False, None, qualname=q) for q in "abc"]
    assert routed(shipped, unmeasured, None) == "decompose"
    assert routed(shipped, unmeasured, 1) == "call"
    assert routed(shipped, [row(False, s, qualname=q) for s, q in ((2, "a"), (3, "b"), (4, "c"))], "7") == "decompose"  # not a count: by form


def test_sigma_of_another_regime_is_never_compared(shipped):
    """σ on the intent tests' calls and σ on the teaching set are different measurements: neither decides for the
    other."""
    failures = [row(False, s, qualname=q, sigma_regime=sigma.INTENT_CALLS) for s, q in ((5, "a"), (6, "b"), (8, "c"))]
    assert routed(shipped, failures, 5) == "call"
    assert routed(shipped, failures, 5, regime=sigma.INTENT_CALLS) == "decompose"


def test_by_sigma_a_truncated_reply_is_still_not_an_attempt_and_thinking_is_its_own_setup(shipped):
    truncated = [row(False, 9, qualname=q, fill="truncated", done_reason="length") for q in "abcd"]
    assert routed(shipped, truncated, 5) == "call"
    thinking = [row(False, 9, qualname=q, thinking=True) for q in "abc"]
    assert routed(shipped, thinking, 5) == "call"
    assert routed(shipped, thinking, 5, {**contract.MODELS[MODEL], "think": True}) == "decompose"


# ── The rows and the route in play ───────────────────────────────────────────────────────────────────────────────


class Wire:
    """A scripted write wire: each call takes the next reply, or raises it."""

    def __init__(self, *replies):
        self.replies = list(replies)

    def __call__(self, endpoint, payload, timeout_s, api="ollama"):
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply, {"done_reason": "stop", "output_tokens": 7, "prompt_tokens": 70}


EXCESS = json.dumps({"holes": {"result": expr("0 if used <= included else used - included")}})
MEASURED = {
    "total_cents.excess_units": {"sigma": 2, "why": "converge:settled", "digest": "d1", "regime": sigma.TEACHING},
    "total_cents": {"sigma": None, "why": "reference:silent", "digest": "d2", "regime": None},
}


def jsonl(path: Path) -> list:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_rows_carry_sigma_of_the_reference_measured_before_the_call(tmp_path, monkeypatch, shipped):
    asked = []
    monkeypatch.setattr(sigma, "measure", lambda built, qualname, eng=None, *, cache=None: asked.append((qualname, cache)) or MEASURED[qualname])
    path = tmp_path / "contract.json"
    path.write_text(json.dumps(seated("usage-bill.form.json")))
    out = tmp_path / "run" / "round_00"
    record = contract.play(path, out, MODEL, chat=Wire(EXCESS, TransportError("down")))
    assert record["skipped"] == ["transport@total_cents"]
    assert asked == [("total_cents.excess_units", tmp_path / "run" / "sigma.json"), ("total_cents", tmp_path / "run" / "sigma.json")]
    rows = jsonl(out / "calibration.jsonl")
    assert [(r["qualname"], r["sigma_reference"], r["sigma_regime"], r["route_by"]) for r in rows] == [
        ("total_cents.excess_units", 2, sigma.TEACHING, "sigma"),
        ("total_cents", None, None, "form"),
    ]
    assert rows[0]["sigma"] == {"total_mutants": None, "killed": None, "minimal_test_count": None}  # σ of the written code: a different quantity


def test_play_decomposes_by_sigma_and_falls_back_to_the_form_when_sigma_is_unmeasured(tmp_path, monkeypatch, shipped):
    """Three failed expression fills on functions at least as hard as ``excess_units`` (σ 2) hand it back before any
    call. ``total_cents``' σ is unmeasured, so its form decides, and the profile's own expression rows hold two
    correct fills: it is called."""
    shipped({MODEL: {"holes:expr": {"margin": 2.0, "rows": [row(False, s, form="holes:expr", qualname=q) for s, q in ((2, "a"), (3, "b"), (5, "c"))]}}})
    monkeypatch.setattr(sigma, "measure", lambda built, qualname, eng=None, *, cache=None: MEASURED[qualname])
    path = tmp_path / "contract.json"
    path.write_text(json.dumps(seated("usage-bill.form.json")))
    out = tmp_path / "play"
    record = contract.play(path, out, MODEL, chat=Wire(TransportError("down")))
    assert record["skipped"] == ["decompose@total_cents.excess_units", "transport@total_cents"]
    [handback] = [h for h in jsonl(out / "handbacks.jsonl") if h["function"] == "total_cents.excess_units"]
    assert handback["evidence"] == {"form": "holes:expr", "sigma_reference": 2, "sigma_regime": sigma.TEACHING, "route_by": "sigma", "why": "converge:settled"}


def test_a_runner_standing_in_for_detective_measures_no_sigma(tmp_path, monkeypatch, shipped):
    monkeypatch.setattr(sigma, "measure", lambda *_args, **_kw: pytest.fail("σ measured through a stand-in"))
    path = tmp_path / "contract.json"
    path.write_text(json.dumps(seated("usage-bill.form.json")))
    out = tmp_path / "play"
    contract.play(path, out, MODEL, chat=Wire(*[TransportError("down")] * 4), runner=lambda argv: pytest.fail("Detective ran"))
    assert {(r["sigma_reference"], r["sigma_regime"], r["route_by"]) for r in jsonl(out / "calibration.jsonl")} == {(None, None, "form")}
