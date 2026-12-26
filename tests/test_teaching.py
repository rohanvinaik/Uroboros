"""Intent-authored tests for the intent tests derived from confirmed premises (``uroboros/harness/teaching.py``;
docs/ARCHITECTURE.md, The third stage, item 12). Every expected value is computed by the premises' evaluator in the real
sandbox; every implementation a derived test is run against runs under pytest in the sandbox. No model is called."""

from __future__ import annotations

import ast
import copy
import functools
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from uroboros.harness import contract, detective, premises, teaching

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
FORMS = sorted(p.name for p in EXAMPLES.glob("*.form.json"))
CONFIRMER = "the test author, for the teacher"
# Who wrote the fixtures' premises, and who confirms them: never the same call (docs/ARCHITECTURE.md, item 6).
AUTHOR = {"kind": "person", "model": None, "call": "test-author"}
TEACHER = {"kind": "person", "model": None, "call": "test-teacher"}


@functools.cache
def _seated(name: str) -> str:
    code, built = contract.seat_contract(json.loads((EXAMPLES / name).read_text()))
    assert code == "ok"
    return json.dumps(built)


def seated(name: str) -> dict:
    return json.loads(_seated(name))


@functools.cache
def _derived(name: str, qualname: str) -> str:
    return json.dumps(teaching.derive(seated(name), qualname))


def derived(name: str, qualname: str) -> dict | str:
    return json.loads(_derived(name, qualname))


@functools.cache
def source(name: str, qualname: str) -> str:
    code, text = teaching.intent_tests(seated(name), qualname)
    assert code == "ok", code
    return text


def with_premises(name: str, qualname: str, given: dict) -> dict:
    """An example with one function's premises replaced and confirmed (every other function's stay as shipped)."""
    built = seated(name)
    contract._find(built, qualname)[0]["premises"] = {"authored": AUTHOR, **copy.deepcopy(given)}
    code, built = premises.confirm(built, qualname, CONFIRMER, TEACHER)
    assert code == "confirmed", code
    return built


def cases(test: dict) -> dict:
    """A test's points as ``{call text: expected}``, the expected a literal or ``raises:<Name>``."""
    return {teaching._text("f", c["call"]): c.get("value", f"raises:{c.get('raises')}") for c in test["cases"]}


def run_pytest(tmp_path: Path, path: str, module: str, tests: str) -> dict:
    """The tests run against a module under pytest, in the sandbox: each test's name to whether it passed."""
    (tmp_path / path).write_text(module)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_module.py").write_text(tests)
    (tmp_path / "pytest.ini").write_text("[pytest]\npythonpath = .\n")
    (tmp_path / "conftest.py").write_text(premises._RECORDER)
    command = detective.sandboxed([sys.executable, "-I", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", str(tmp_path / "pytest.ini"), "tests"], tmp_path)
    subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, check=False, timeout=600)
    return {o["test"]: o["passed"] for o in json.loads((tmp_path / "outcomes.json").read_text())}


def suite(name: str, *qualnames: str) -> str:
    built = seated(name)
    return "\n".join(built["test_imports"]) + "\n\n\n" + "\n\n\n".join(source(name, q) for q in qualnames)


# ── Refusals before anything is derived ──────────────────────────────────────────────────────────────────────────


def test_only_confirmed_premises_teach():
    """Premises missing, never confirmed, or edited since confirming derive nothing: the code is their state."""
    built = seated("age-bands.form.json")
    node = contract._find(built, "age_band")[0]
    node["premises"]["rules"][0]["clause"] += " (edited)"
    assert teaching.intent_tests(built, "age_band") == ("premises:unconfirmed", "")
    del node["premises"]
    assert teaching.intent_tests(built, "age_band") == ("premises:missing", "")
    assert teaching.operations(built, "age_band") == ("premises:missing", {})


def test_an_input_no_premise_shows_how_to_generate_is_refused_by_name():
    """A collection neither a relation nor the domain iterates over has no elements the premises show: refused, never
    invented. (The shipped ranges form's domain names its elements' shape, so it is removed here.)"""
    given = {"status": "proposed", "inputs": {"ranges": "list"}, "relations": [{"id": "never", "when": [], "holds": "raised is None", "clause": "it never raises"}]}
    built = seated("ranges.form.json")
    contract._find(built, "merge_ranges")[0].pop("domain", None)
    contract._find(built, "merge_ranges")[0]["premises"] = {"authored": AUTHOR, **copy.deepcopy(given)}
    code, built = premises.confirm(built, "merge_ranges", CONFIRMER, TEACHER)
    assert code == "confirmed", code
    assert teaching.intent_tests(built, "merge_ranges") == ("teaching:ungenerable:ranges", "")


def test_an_evaluation_that_leaves_no_answer_is_named(monkeypatch):
    def failed(*_args, **_kwargs):
        return subprocess.CompletedProcess([], 1, "", "boom")

    monkeypatch.setattr(teaching.subprocess, "run", failed)
    assert teaching.intent_tests(seated("age-bands.form.json"), "age_band") == ("teaching:evaluation:exit_1", "")


# ── What is derived ──────────────────────────────────────────────────────────────────────────────────────────────


def test_each_rule_is_tested_at_the_covers_sample_with_the_premises_outcome():
    """Every point of ``entail.cover``'s sample (each threshold k as k-1, k, k+1) is asserted by the rule deciding it,
    with the value the premises give there."""
    taught = derived("age-bands.form.json", "age_band")
    by_rule = {t["premise"]: cases(t) for t in taught["tests"]}
    assert set(by_rule) == {"child", "teen", "adult", "senior", "negative"} and all(t["kind"] == "rule" for t in taught["tests"])
    expected = {-1: "raises:ValueError", 0: "'child'", 1: "'child'", 12: "'child'", 13: "'teen'", 14: "'teen'", 19: "'teen'", 20: "'adult'", 21: "'adult'", 64: "'adult'", 65: "'senior'", 66: "'senior'"}
    found = {call: value for table in by_rule.values() for call, value in table.items()}
    assert {f"f({age})": value for age, value in expected.items()}.items() <= found.items()
    assert by_rule["negative"] and all(v == "raises:ValueError" for v in by_rule["negative"].values())


def test_the_isbn_digit_rules_read_a_str_and_a_bool_key():
    taught = derived("isbn.form.json", "is_valid_isbn10.isbn_checksum.isbn_digit")
    found = {call: value for t in taught["tests"] for call, value in cases(t).items()}
    assert found["f('X', True)"] == "10" and found["f('X', False)"] == "raises:ValueError" and found["f('7', False)"] == "7"
    assert found["f('', True)"] == "raises:ValueError"


def test_a_refusal_is_tested_on_both_signs_and_its_beside_points_are_one_edit_away():
    """Where the refusal's condition holds the call raises exactly its exception; at a point one edit away where no
    condition holds it does not. Each beside point is one character from some refused point it pairs with."""
    taught = derived("duration.form.json", "parse_duration")
    tests = {t["kind"]: t for t in taught["tests"] if t["premise"] == "refused"}
    refused = [ast.literal_eval(c["call"]["args"][0]) for c in tests["refuses"]["cases"]]
    beside = [ast.literal_eval(c["call"]["args"][0]) for c in tests["beside"]["cases"]]
    assert "" in refused and len(beside) >= 8
    assert all(tests["refuses"]["exception"] == "ValueError" for _ in refused)

    def one_edit(a: str, b: str) -> bool:
        if len(a) == len(b):
            return sum(x != y for x, y in zip(a, b, strict=True)) == 1
        short, long = sorted((a, b), key=len)
        return len(long) == len(short) + 1 and any(long[:i] + long[i + 1:] == short for i in range(len(long)))

    assert all(any(one_edit(b, r) for r in refused) for b in beside)
    defined = {ast.literal_eval(c["call"]["args"][0]): ast.literal_eval(c["value"]) for t in taught["tests"] if t["kind"] == "defines" for c in t["cases"]}
    assert defined["1h"] == 3600 and defined["0s"] == 0 and any("h" in k and "m" in k for k in defined)
    assert set(beside) <= set(defined)  # where the premises define the value beside a refusal, it is asserted there too


def test_a_definition_reading_another_functions_definition_is_computed_from_its_premises():
    taught = derived("usage-bill.form.json", "total_cents")
    [invoice] = taught["tests"]
    assert invoice["premise"] == "invoice" and invoice["kind"] == "defines" and len(invoice["cases"]) > 50
    for case in invoice["cases"]:
        used, included, rate, base = (ast.literal_eval(a) for a in case["call"]["args"])
        assert ast.literal_eval(case["value"]) == base + max(0, used - included) * rate


def test_a_property_is_the_relation_itself_checked_at_each_point():
    text = source("ranges.form.json", "merge_ranges")
    for rid in ("tuples", "same_cover", "apart", "nonempty"):
        assert f"def test_merge_ranges_premise_{rid}_holds():" in text
    holds = json.loads((EXAMPLES / "ranges.form.json").read_text())["body"][0]["premises"]["relations"][3]["holds"]
    assert f"held = {holds}\n" in text


def test_silent_regions_are_listed_and_never_tested():
    """read_settings leaves open only what its brief does: a line of whitespace other than spaces and tabs, and line
    endings other than \\n (the independent confirmations settled a line of only spaces or tabs as blank, so it is
    decided and may be tested). No derived test asserts a point in the open region."""
    taught = derived("pairs.form.json", "read_settings")
    open_region = set("\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029")
    tested = 0
    for test in taught["tests"]:
        for case in test["cases"]:
            [text_arg] = [ast.literal_eval(a) for a in case["call"]["args"]]
            assert not open_region & set(text_arg), text_arg
            tested += 1
    assert tested > 0
    text = source("pairs.form.json", "read_settings")
    assert ("# Skipped, SILENT, left open on purpose (teacher questions):" in text) == bool(taught["skipped"]["silent"])


def test_a_property_that_names_another_function_is_skipped_and_listed():
    """A test would bind the name to the written function, so such a property is never rendered."""
    given = json.loads((EXAMPLES / "usage-bill.form.json").read_text())["body"][1]["premises"]
    given = {**given, "status": "proposed", "relations": [*given["relations"], {"id": "at_least_base", "when": [], "holds": "raised is not None or result >= excess_units(used, included)", "clause": "at least the excess"}]}
    given.pop("confirmation")
    built = with_premises("usage-bill.form.json", "total_cents", given)
    taught = teaching.derive(built, "total_cents")
    assert taught["skipped"]["properties"] == [{"premise": "at_least_base", "why": "names excess_units: a test would read written code"}]
    assert all(t["premise"] != "at_least_base" for t in taught["tests"])
    assert "# Skipped, the property at_least_base: names excess_units" in teaching.render(taught)


@pytest.mark.parametrize("name", FORMS)
def test_every_test_names_its_premise_and_quotes_its_clause(name):
    built = seated(name)
    for qualname in contract.call_order(built):
        compiled = premises.compile_premises(built, qualname)
        clauses = {item["id"]: item["clause"] for item in [*compiled["rules"], *compiled["relations"]]}
        tree = ast.parse(source(name, qualname))
        functions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
        assert functions and all(f.name.startswith(f"test_{compiled['function']}_premise_") for f in functions)
        for function in functions:
            doc = ast.get_docstring(function)
            premise = doc.removeprefix("From the confirmed premise ").partition(" ")[0]
            assert premise in clauses and doc.endswith("The brief: " + clauses[premise])


def test_the_source_is_the_same_in_another_process_under_another_hash_seed():
    """Every choice is seeded by the premises' digest and no set's order is read: another process, with another hash
    seed, derives byte for byte the same tests."""
    program = "import json, sys; from uroboros.harness import contract, teaching; c = contract.seat_contract(json.load(open(sys.argv[1])))[1]; print(teaching.intent_tests(c, sys.argv[2])[1], end='')"
    for name, qualname in (("pairs.form.json", "read_settings"), ("slug.form.json", "slugify")):
        env = {**os.environ, "PYTHONHASHSEED": "12345"}
        other = subprocess.run([sys.executable, "-c", program, str(EXAMPLES / name), qualname], capture_output=True, text=True, check=True, env=env, timeout=600)
        assert other.stdout == source(name, qualname)


def test_written_code_never_reaches_a_derived_test():
    """A function's filled cells change nothing derived: the tests come from its premises alone."""
    built = seated("age-bands.form.json")
    node = contract._find(built, "age_band")[0]
    status, body = contract.json_from_ast(ast.parse("return 'adult'").body)
    assert status == "ok"
    node["code"] = body
    assert teaching.intent_tests(built, "age_band") == ("ok", source("age-bands.form.json", "age_band"))


# ── Run against implementations, in the sandbox ──────────────────────────────────────────────────────────────────

BANDS = """
def age_band(age):
    if age < 0:
        raise ValueError
    if age <= 12:
        return 'child'
    if age <= 19:
        return 'teen'
    if age <= 64:
        return 'adult'
    return 'senior'
"""

RANGES = """
def merge_ranges(ranges):
    for start, end in ranges:
        if start > end:
            raise ValueError
    merged = []
    for start, end in sorted((s, e) for s, e in ranges if s < e):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged
"""


def test_derived_rule_tests_pass_a_correct_implementation_and_name_the_rule_a_bug_breaks(tmp_path):
    (tmp_path / "right").mkdir()
    outcomes = run_pytest(tmp_path / "right", "bands.py", BANDS, suite("age-bands.form.json", "age_band"))
    assert outcomes and all(outcomes.values())
    broken = BANDS.replace("age <= 12", "age <= 13")
    (tmp_path / "wrong").mkdir()
    outcomes = run_pytest(tmp_path / "wrong", "bands.py", broken, suite("age-bands.form.json", "age_band"))
    assert {t for t, passed in outcomes.items() if not passed} == {"test_age_band_premise_teen_rule"}


def test_derived_property_tests_pass_a_correct_merge_and_catch_one_that_leaves_touching_ranges_apart(tmp_path):
    (tmp_path / "right").mkdir()
    outcomes = run_pytest(tmp_path / "right", "ranges.py", RANGES, suite("ranges.form.json", "merge_ranges"))
    assert outcomes and all(outcomes.values())
    (tmp_path / "wrong").mkdir()
    outcomes = run_pytest(tmp_path / "wrong", "ranges.py", RANGES.replace("start <= merged[-1][1]", "start < merged[-1][1]"), suite("ranges.form.json", "merge_ranges"))
    assert {t for t, passed in outcomes.items() if not passed} == {"test_merge_ranges_premise_apart_holds"}


@pytest.mark.parametrize("name", FORMS)
def test_the_authoring_gate_finds_nothing_with_the_derived_tests_in_place(name):
    """With every function's authored tests replaced by the derived ones, the premises' own reference passes them all.
    A test an ``unexpressed`` obligation cites is kept as written: premises cannot derive what they cannot state, and
    its confirmed code is part of the restatement (without it the premises are unconfirmed)."""
    built = seated(name)
    for qualname in contract.call_order(built):
        node = contract._find(built, qualname)[0]
        kept = [premises.cited(node, item["test"]) for item in node["premises"].get("unexpressed") or [] if item.get("test")]
        node["intent_test"]["source"] = "\n\n".join([source(name, qualname), *kept])
    assert contract.contract_verdict(built) == "ok"
    assert premises.authoring_gate(built) == []


# ── The coverage lines ───────────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", FORMS)
def test_the_coverage_lines_fit_the_contract_and_are_backed_by_derived_points(name):
    built = seated(name)
    swapped = copy.deepcopy(built)
    for qualname in contract.call_order(built):
        code, lines = teaching.operations(built, qualname, derived(name, qualname))
        assert code == "ok", (qualname, code)
        assert all(c["category"] in contract.WESKER and c["category"] != "OUTPUT" and c["range"] for c in lines["covers"])
        assert all(n["category"] == "OUTPUT" and n["operator"] in contract.OUTPUT_OPERATORS and n["range"] for n in lines["never"])
        contract._find(swapped, qualname)[0]["intent_test"]["covers"] = lines["covers"] + lines["never"]
    assert contract.contract_verdict(swapped) == "ok"


def test_never_lines_follow_the_values_the_premises_decide():
    def operators(name: str, qualname: str) -> set:
        return {n["operator"] for n in teaching.operations(seated(name), qualname, derived(name, qualname))[1]["never"]}

    assert {"true", "false", "not", "none", "const"} <= operators("isbn.form.json", "is_valid_isbn10")
    assert {"neg", "abs", "±1", "type", "const"} <= operators("money.form.json", "percent_of")
    assert {"raise", "const", "none"} <= operators("age-bands.form.json", "age_band")
    assert "neg" not in operators("age-bands.form.json", "age_band")


# A type claim on an input argument says nothing of the result's type; the same claim on ``result`` does.
INPUT_TYPED = {"status": "proposed", "inputs": {"age": "int"}, "relations": [{"id": "age_is_int", "when": [], "holds": "raised is not None or isinstance(age, int)", "clause": "the age is an int"}]}
RESULT_TYPED = {"status": "proposed", "inputs": {"age": "int"}, "relations": [{"id": "band_is_str", "when": [], "holds": "raised is not None or isinstance(result, str)", "clause": "the band is a str"}]}
ALWAYS = {"status": "proposed", "inputs": {"age": "int"}, "relations": [{"id": "always", "when": [], "holds": "True", "clause": "always"}]}


def test_an_isinstance_on_an_input_emits_no_result_type_fence():
    """The claim is tested at its points, but it is a claim about the input, so no ``type`` line states the result's type."""
    built = with_premises("age-bands.form.json", "age_band", INPUT_TYPED)
    assert [t for t in teaching.derive(built, "age_band")["tests"] if t["premise"] == "age_is_int" and t["cases"]]
    code, lines = teaching.operations(built, "age_band")
    assert code == teaching.OK and [n for n in lines["never"] if n["operator"] == "type"] == []


def test_an_isinstance_on_the_result_still_emits_its_result_type_fence():
    code, lines = teaching.operations(with_premises("age-bands.form.json", "age_band", RESULT_TYPED), "age_band")
    assert code == teaching.OK and [n["subject"] for n in lines["never"] if n["operator"] == "type"] == ["band_is_str: the band is a str"]


def test_covers_with_an_empty_never_is_ok_abstention_not_the_nothing_code():
    """Coverage with no premise-entailed fence is principled abstention on the negative: ``operations`` returns it as ok."""
    code, lines = teaching.operations(with_premises("ranges.form.json", "merge_ranges", CLOSED_RANGES), "merge_ranges")
    assert code == teaching.OK and lines["covers"] and lines["never"] == [] and set(lines) == {"covers", "never"}


def test_no_cover_is_the_nothing_code_with_no_lines():
    assert teaching.operations(with_premises("age-bands.form.json", "age_band", ALWAYS), "age_band") == (teaching.NOTHING, {})


# ── The closure: outside its refusals, a function stated by relations returns ────────────────────────────────────

CLOSED_RANGES = {
    "status": "proposed",
    "inputs": {"ranges": "list"},
    "relations": [
        {"id": "refuses_reversed", "when": [], "holds": "(raised == 'ValueError') == any(s > e for s, e in ranges)", "clause": "a reversed pair is refused with ValueError"},
        {"id": "apart", "when": [], "holds": "raised is not None or all(a[1] < b[0] for a, b in zip(result, result[1:]))", "clause": "no two output ranges overlap or touch"},
    ],
}


def test_beside_a_refusal_a_function_stated_by_relations_raises_nothing_at_all(tmp_path):
    """The deciders refute any raise where every refusal condition is False in a function stated by relations alone
    (``premises._closes``), so its derived tests assert it too: beside a refusal nothing at all is raised, and its
    properties are checked with no raise at every point no refusal refuses. An implementation that raises TypeError
    outside the refusal passes the refusal's own sign and fails both."""
    built = with_premises("ranges.form.json", "merge_ranges", CLOSED_RANGES)
    taught = teaching.derive(built, "merge_ranges")
    beside = [t for t in taught["tests"] if t["kind"] == "beside"]
    assert beside and all(t["closed"] for t in beside) and all(t["closed"] for t in taught["tests"] if t["kind"] == "holds")
    text = teaching.render(taught)
    assert "raises nothing just beside each point where its condition holds: outside its refusals it returns" in text
    assert "outside its refusals it returns; it raised" in text and "assert raised is None or not returns" in text
    suite_text = "\n".join(built["test_imports"]) + "\n\n\n" + text
    (tmp_path / "right").mkdir()
    outcomes = run_pytest(tmp_path / "right", "ranges.py", RANGES, suite_text)
    assert outcomes and all(outcomes.values())
    raising = RANGES.replace("    merged = []", "    if ranges:\n        raise TypeError\n    merged = []")
    (tmp_path / "wrong").mkdir()
    outcomes = run_pytest(tmp_path / "wrong", "ranges.py", raising, suite_text)
    failed = {t for t, passed in outcomes.items() if not passed}
    assert {"test_merge_ranges_premise_refuses_reversed_beside", "test_merge_ranges_premise_apart_holds"} <= failed
    assert "test_merge_ranges_premise_refuses_reversed_refuses" not in failed


def test_a_function_with_rules_is_left_to_its_rules_beside_a_refusal():
    """Rules close their own outcomes, so beside a refusal only the refused exception is asserted absent."""
    given = json.loads((EXAMPLES / "age-bands.form.json").read_text())["body"][0]["premises"]
    given = {key: copy.deepcopy(value) for key, value in given.items() if key not in ("confirmation", "authored")}
    given["status"] = "proposed"
    given["rules"] = [r for r in given["rules"] if r["then"] != "raises:ValueError"]
    given["relations"] = [{"id": "refused", "when": [], "holds": "(raised == 'ValueError') == (age < 0)", "clause": "a negative age is refused"}]
    built = with_premises("age-bands.form.json", "age_band", given)
    assert not premises._closes(premises.compile_premises(built, "age_band"))
    beside = [t for t in teaching.derive(built, "age_band")["tests"] if t["kind"] == "beside"]
    assert beside and not any(t["closed"] for t in beside)
    assert "does not raise ValueError just beside" in teaching.render(teaching.derive(built, "age_band"))


def test_a_derived_value_is_asserted_by_type_and_value(tmp_path):
    """The deciders hold a definition's result by type and value, so its derived tests do too: an implementation that
    returns 3.0, or True, where the premises define 3 or 1 fails them; the int passes."""
    given = {"status": "proposed", "inputs": {"used": "int", "included": "int"}, "relations": [{"id": "excess", "when": [], "holds": "result == (used - included if used > included else 0)", "clause": "the units used above the allowance"}]}
    built = with_premises("usage-bill.form.json", "total_cents.excess_units", given)
    code, text = teaching.intent_tests(built, "total_cents.excess_units")
    assert code == "ok" and "assert exact(excess_units(" in text
    suite_text = "\n".join(built["test_imports"]) + "\n\n\n" + text
    total = "\n\ndef total_cents(used, included, rate_cents, base_cents):\n    return base_cents + excess_units(used, included) * rate_cents\n"
    implementations = {
        "right": "def excess_units(used, included):\n    return used - included if used > included else 0\n",
        "float": "def excess_units(used, included):\n    return float(used - included) if used > included else 0\n",
        "bool": "def excess_units(used, included):\n    return True if used - included == 1 else used - included if used > included else 0\n",
    }
    for label, module in implementations.items():
        (tmp_path / label).mkdir()
        outcomes = run_pytest(tmp_path / label, "usage_bill.py", module + total, suite_text)
        assert outcomes and all(outcomes.values()) == (label == "right"), (label, outcomes)


# ── Effects: what a call does to its arguments (docs/ARCHITECTURE.md, item 16) ──────────────────────────────────────

UNMODIFIED = {"id": "unmodified", "when": [], "holds": "after.ranges == ranges", "clause": "The input list is not modified."}
NEW_LIST = {"id": "new_list", "when": [], "holds": "raised is not None or result is not after.ranges", "clause": "Return a new list"}


def effected_ranges() -> dict:
    """Confirm the shipped behavioral clauses with this fixture's two effect relations."""
    given = json.loads((EXAMPLES / "ranges.form.json").read_text())["body"][0]["premises"]
    given = {key: copy.deepcopy(value) for key, value in given.items() if key not in ("confirmation", "authored", "unexpressed")}
    baseline = [row for row in given["relations"] if row["id"] not in ("unmodified", "new_list")]
    return with_premises("ranges.form.json", "merge_ranges", {**given, "status": "proposed", "relations": [*baseline, UNMODIFIED, NEW_LIST]})


@functools.cache
def _effected() -> str:
    return json.dumps(teaching.derive(effected_ranges(), "merge_ranges"))


def test_an_effect_is_its_own_test_on_a_named_argument_beside_the_literal_calls():
    """Each effect is one test over the points the properties are checked at, refused ones among them: the argument
    bound to a name, the call made with it, the input bound to its own literal and ``after.ranges`` to the object.
    The literal-call tests stay as they were, for Detective's call sites."""
    taught = json.loads(_effected())
    tests = {t["premise"]: t for t in taught["tests"]}
    assert tests["unmodified"]["kind"] == tests["new_list"]["kind"] == "effect"
    assert tests["unmodified"]["cases"] == tests["new_list"]["cases"] == tests["apart"]["cases"]
    assert any("raises" in c for c in tests["unmodified"]["cases"]) and any("raises" not in c for c in tests["unmodified"]["cases"])
    shipped = derived("ranges.form.json", "merge_ranges")
    assert {t["name"] for t in taught["tests"] if t["kind"] != "effect"} == {t["name"] for t in shipped["tests"] if t["kind"] != "effect"}
    text = teaching.render(taught)
    tree = ast.parse(text)
    effect = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "test_merge_ranges_premise_unmodified_effect")
    calls = [ast.unparse(n) for n in ast.walk(effect) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "merge_ranges"]
    assert calls and set(calls) == {"merge_ranges(x_ranges)"}
    assert "        held = after.ranges == ranges\n" in text and "    x_ranges = [(" in text
    literal = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "test_merge_ranges_premise_apart_holds")
    assert all(isinstance(a, ast.List) for n in ast.walk(literal) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "merge_ranges" for a in n.args)


def test_derived_effect_tests_catch_sorting_in_place_returning_the_input_and_mutating_before_refusing(tmp_path):
    """Each mutant fails exactly the effect it breaks, and a correct merge passes everything. Without the effects the
    derived tests pass all three: the literal-call tests bind the relation's inputs to their own literals, so no
    property sees what a call did to its argument."""
    built = effected_ranges()
    effected = "\n".join(built["test_imports"]) + "\n\n\n" + teaching.render(json.loads(_effected()))
    mutants = {
        "right": (RANGES, set()),
        "sorts_in_place": (RANGES.replace("    merged = []\n", "    ranges.sort()\n    merged = []\n"), {"test_merge_ranges_premise_unmodified_effect"}),
        "returns_its_input": (RANGES.replace("    return merged\n", "    if merged == ranges:\n        return ranges\n    return merged\n"), {"test_merge_ranges_premise_new_list_effect"}),
        "mutates_before_refusing": (RANGES.replace("            raise ValueError", "            ranges.clear()\n            raise ValueError"), {"test_merge_ranges_premise_unmodified_effect"}),
    }
    for label, (module, failing) in mutants.items():
        assert label == "right" or module != RANGES, label
        (tmp_path / label).mkdir()
        outcomes = run_pytest(tmp_path / label, "ranges.py", module, effected)
        assert outcomes and {t for t, passed in outcomes.items() if not passed} == failing, (label, outcomes)
        (tmp_path / f"{label}_shipped").mkdir()
        outcomes = run_pytest(tmp_path / f"{label}_shipped", "ranges.py", module, suite("ranges.form.json", "merge_ranges"))
        assert {"test_merge_ranges_premise_unmodified_effect", "test_merge_ranges_premise_new_list_effect"} <= set(outcomes), (label, outcomes)
        behavior = {t: passed for t, passed in outcomes.items() if not t.endswith("_effect")}
        assert behavior and all(behavior.values()), (label, outcomes)
