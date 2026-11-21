"""Item 15a: a reissue's repair record rendered for the code writer (``line.repair_prompt``) in three opt-in forms,
``plain`` (B0), ``prompt`` (B) and ``prohibition`` (C), shown in the record's place only when the line opts in
(``execute_line(repair_render=...)``, ``contract.call_payload``); ``record`` (arm A) stays the default."""

import ast
import json
from pathlib import Path

import pytest

from uroboros.harness import contract, line

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
STEP = "if current <= merged:\n    merged = (merged, current)\nelse:\n    merged = (current, merged)"
CODES = ("bad_reply", "audit", "fix_failing_test", "intent:", "code_wrong", "remedy", "verb", "incomplete", "intent tests to check")


def stmts(source: str) -> list:
    return [contract.json_from_ast(node)[1] for node in ast.parse(source).body]


def expr(source: str) -> dict:
    return contract.json_from_ast(ast.parse(source, mode="eval").body)[1]


def seated(name: str) -> dict:
    """An example seated without its premises, which neither a request nor a render reads."""
    form = json.loads((EXAMPLES / name).read_text())
    for node in form["body"]:
        node.pop("premises", None)
    code, built = contract.seat_contract(form)
    assert code == "ok" and contract.contract_verdict(built) == "ok", code
    return built


def scope_record() -> dict:
    """merge_ranges' first fill as step 0 saw it: refused before Detective for a name its cell's scope does not hold."""
    reply = {"holes": {"step": stmts(STEP)}}
    return {
        "judgment": "code_wrong", "ending": "bad_reply:scope:current", "decision": None, "observations": {}, "prior_code": None,
        "instruction": "Correct the rejected implementation in the open AST cells. Use the authored intent tests to check your replacement.",
        "fill_failure": {"qualname": "merge_ranges", "reply": json.dumps(reply), "fill": "bad_reply:scope:current"},
        "rejected": [reply],
    }


def audit_record() -> dict:
    """slugify's first fill as step 0 saw it: written, then two authored intent tests failed in Detective's audit."""
    return {
        "judgment": "code_wrong", "ending": "audit:fix_failing_test",
        "decision": {"verb": "audit", "code": "fix_failing_test", "step": {"remedy": "fix_failing_test"}, "state": {"headline": "incomplete"}},
        "observations": {"failing_tests": ["tests/test_slug.py::test_slugify_lowercases_ascii_letters_and_keeps_digits", "tests/test_slug.py::test_slugify_returns_only_a_slug"]},
        "prior_code": "def slugify(title):\n    slug = repr(title)\n    if not slug:\n        raise ValueError(title)\n    return slug",
        "instruction": "Correct the rejected implementation in the open AST cells. Use the authored intent tests to check your replacement.",
        "rejected": [{"holes": {"slug": expr("repr(title)")}}],
    }


def witness_record() -> dict:
    """A contradiction the junction found: a witness whose observed value a confirmed premise refutes."""
    return {
        "judgment": "code_wrong", "ending": "intent:contradicts", "decision": {"verb": "converge", "code": "done"}, "observations": {},
        "prior_code": "def slugify(title):\n    slug = title.lower()\n    if not slug:\n        raise ValueError(title)\n    return slug",
        "instruction": "Correct the rejected implementation in the open AST cells. Use the authored intent tests to check your replacement.",
        "witnesses": [{"call": "slugify(title='A b')", "observed": {"returns": "'a b'"}, "expected": "!='a b'", "clause": "every run of one or more other characters becomes a single hyphen"}],
        "rejected": [{"holes": {"slug": expr("title.lower()")}}],
    }


RAN = ("ran", {
    "test_slugify_lowercases_ascii_letters_and_keeps_digits": {"line": "assert slugify('Hello World') == 'hello-world'", "args": [["title", "'Hello World'"]], "message": "assert \"'Hello World'\" == 'hello-world'\n  \n  - hello-world\n  + 'Hello World'"},
})
IMPERATIVE = {"step": "Write a new body for the open cell `step`, different from the rejected code below.", "slug": "Write a new expression for the open cell `slug`, different from the rejected code below."}


def render(record: dict, mode: str, hole: str, **extra) -> str:
    kind = {"step": "body", "slug": "expr"}[hole]
    return line.repair_prompt(record, {hole: kind}, mode, **extra)


# ── C, prohibition: the imperative and the prohibition alone ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(("record", "hole", "body"), [(scope_record, "step", STEP), (audit_record, "slug", "repr(title)"), (witness_record, "slug", "title.lower()")])
def test_the_prohibition_is_the_imperative_and_the_rejected_body_whatever_the_reason(record, hole, body):
    shown = render(record(), "prohibition", hole)
    assert shown == IMPERATIVE[hole] + "\n\nDo not write this again:\n  " + hole + ":\n" + "\n".join(f"    {row}" for row in body.splitlines())


# ── B0, plain: exactly the record's information, in words ────────────────────────────────────────────────────────────


def test_plain_restates_a_scope_refusal_by_the_name_it_names():
    shown = render(scope_record(), "plain", "step")
    assert shown.split("\n\n")[:2] == [IMPERATIVE["step"], "The rejected code names `current`, which is outside this cell's scope."]
    assert "The rejected implementation:" not in shown  # the record holds no prior code: the fill was never written


def test_plain_restates_a_failed_audit_by_its_failing_tests_and_the_prior_code():
    shown = render(audit_record(), "plain", "slug")
    assert shown.split("\n\n") == [
        IMPERATIVE["slug"],
        "These intent tests failed:\n- test_slugify_lowercases_ascii_letters_and_keeps_digits\n- test_slugify_returns_only_a_slug",
        "The rejected implementation:\n" + "\n".join(f"    {row}" for row in audit_record()["prior_code"].splitlines()),
        "Do not write this again:\n  slug:\n    repr(title)",
    ]


def test_plain_and_prompt_give_a_witness_as_its_call_what_it_did_what_is_decided_and_its_clause():
    said = "- slugify(title='A b') returned 'a b', it should not return 'a b', which breaks the premise \"every run of one or more other characters becomes a single hyphen\"."
    for mode in ("plain", "prompt"):
        assert said in render(witness_record(), mode, "slug").splitlines()


@pytest.mark.parametrize("mode", ["plain", "prompt", "prohibition"])
@pytest.mark.parametrize("record", [scope_record, audit_record, witness_record])
def test_no_render_names_an_ending_code_a_decision_record_or_an_instruction_it_cannot_follow(mode, record):
    unit = seated("ranges.form.json") if record is scope_record else None
    hole = "step" if record is scope_record else "slug"
    extra = {"scopes": contract._hole_scopes(unit, "merge_ranges"), "failures": None} if unit else {"failures": RAN}
    shown = render(record(), mode, hole, **(extra if mode == "prompt" else {}))
    assert not [code for code in CODES if code in shown]


# ── B, prompt: the reason made actionable ────────────────────────────────────────────────────────────────────────────


def test_prompt_makes_a_scope_refusal_actionable_from_the_cells_scope_table():
    unit = seated("ranges.form.json")
    shown = render(scope_record(), "prompt", "step", scopes=contract._hole_scopes(unit, "merge_ranges"))
    assert shown.split("\n\n")[1].splitlines() == [
        "The rejected code reads `current` before anything in the cell assigns it, so `current` is not defined there.",
        "`current` appears in:",
        "- `if current <= merged:`",
        "- `merged = (merged, current)`",
        "- `merged = (current, merged)`",
        "The names defined in the cell `step` are `end`, `merged`, `ranges` and `start`, besides Python's builtins.",
        "The cell `step` is a block of statements.",
    ]


def test_prompt_names_a_call_outside_the_scope_and_an_expression_cells_result():
    unit = seated("slug.form.json")
    reply = {"holes": {"slug": expr("slugger(title)")}}
    refused = {"ending": "bad_reply:scope:slugger", "fill_failure": {"reply": json.dumps(reply)}, "rejected": [reply]}
    reason = render(refused, "prompt", "slug", scopes=contract._hole_scopes(unit, "slugify")).split("\n\n")[1].splitlines()
    assert reason[0] == "The rejected code calls `slugger`, which is not a function this cell can call."
    assert reason[1:3] == ["`slugger` appears in:", "- `slugger(title)`"]
    assert reason[-1] == "The cell `slug` is one expression."


def test_prompt_gives_each_failing_intent_test_its_failing_line_the_call_and_what_it_saw():
    shown = render(audit_record(), "prompt", "slug", failures=RAN)
    assert shown.split("\n\n")[1].splitlines() == [
        "The rejected code fails these intent tests:",
        "- test_slugify_lowercases_ascii_letters_and_keeps_digits fails at `assert slugify('Hello World') == 'hello-world'`, called with title = 'Hello World': assert \"'Hello World'\" == 'hello-world'",
        "- test_slugify_returns_only_a_slug (rerun not_observed)",
    ]
    assert "The rejected implementation:" not in shown  # B names the rejected body once, in the prohibition


def test_prompt_falls_back_to_each_failing_tests_name_and_source_and_says_why():
    sources = {"test_slugify_returns_only_a_slug": "def test_slugify_returns_only_a_slug():\n    assert slugify('x') == 'x'"}
    reason = render(audit_record(), "prompt", "slug", failures=("timeout", {}), sources=sources).split("\n\n")[1].splitlines()
    assert reason == [
        "The rejected code fails these intent tests (what each one saw could not be read again: timeout):",
        "- test_slugify_lowercases_ascii_letters_and_keeps_digits",
        "- test_slugify_returns_only_a_slug:",
        "    def test_slugify_returns_only_a_slug():",
        "        assert slugify('x') == 'x'",
    ]


def test_a_repeat_is_said_once_so_a_second_reissue_differs_from_the_first():
    again = {**scope_record(), "ending": "bad_reply:repeated", "fill_failure": {"reply": json.dumps(scope_record()["rejected"][0]), "fill": "bad_reply:repeated"}}
    for mode in ("plain", "prompt"):
        assert render(again, mode, "step", scopes={}).split("\n\n")[1] == "The last reply was rejected code again, unchanged."
    assert render(again, "prohibition", "step") == render(scope_record(), "prohibition", "step")


def test_each_rejected_reply_is_its_own_prohibition_and_a_choice_is_named_by_its_label():
    rejected = [{"holes": {"a": expr("x + 1")}, "choices": {"split_at": "first"}}, {"holes": {"a": expr("x - 1")}, "choices": {"split_at": "last"}}]
    shown = line.repair_prompt({"rejected": rejected}, {"a": "expr", "b": "stmt"}, "prohibition")
    assert shown.splitlines()[0] == "Write new code for the open cells `a`, `b`, different from the rejected code below."
    assert shown.count("Do not write this again:") == 2
    assert "    x + 1\n  split_at:\n    split_at = 'first'" in shown
    assert "    x - 1\n  split_at:\n    split_at = 'last'" in shown


def test_a_rejected_cell_that_does_not_read_as_python_is_named_as_written():
    shown = line.repair_prompt({"rejected": [{"holes": {"slug": {"_type": "Nope"}}}]}, {"slug": "expr"}, "prohibition")
    assert shown.endswith('  slug:\n    {"_type":"Nope"}')


def test_with_nothing_rejected_the_imperative_points_at_nothing_below():
    assert line.repair_prompt({"rejected": []}, {"slug": "expr"}, "prohibition") == "Write a new expression for the open cell `slug`."
    assert line.repair_prompt({}, {}, "prohibition") == "Write a new implementation."


# ── B's rerun: only the failing intent tests, in the sandbox, in a scratch folder of their own ───────────────────────


def test_the_rerun_reads_each_failing_tests_line_call_and_message_and_writes_nothing_in_the_play(tmp_path):
    played = tmp_path / "round_00"
    (played / "tests").mkdir(parents=True)
    (played / "m.py").write_text("def f(x):\n    return x + 1\n\n\ndef g(x):\n    return h(x)\n")
    (played / "tests" / "test_m.py").write_text(
        "from m import f, g\n\n\ndef test_f():\n    assert f(1) == 2\n    assert f(2) == 4\n\n\n"
        "def test_g():\n    assert g(1) == 1\n\n\ndef test_ok():\n    assert f(0) == 1\n"
    )
    before = sorted(str(p.relative_to(played)) for p in played.rglob("*"))
    ids = ["tests/test_m.py::test_f", "tests/test_m.py::test_g", "tests/test_m.py::test_ok"]
    why, found = line.rerun_failures(played, {"path": "m.py"}, ids)
    assert why == "ran"
    assert found == {
        ids[0]: {"status": "failed", "test": ids[0], "phase": "call", "line": "assert f(2) == 4", "args": [], "message": "assert 3 == 4\n +  where 3 = f(2)"},
        ids[1]: {"status": "failed", "test": ids[1], "phase": "call", "line": "assert g(1) == 1", "args": [["x", "1"]], "message": "NameError: name 'h' is not defined"},
        ids[2]: {"status": "passed"},
    }
    assert line._failure_line(ids[0], found[ids[0]]) == "- test_f fails at `assert f(2) == 4`: assert 3 == 4; where 3 = f(2)"
    assert sorted(str(p.relative_to(played)) for p in played.rglob("*")) == before


def test_the_rerun_names_why_it_could_not_run():
    assert line.rerun_failures("/nonexistent", {"path": "m.py"}, ["tests/test_m.py::test_f"]) == ("unreadable", {})
    assert line.rerun_failures("/nonexistent", {"path": "m.py"}, []) == ("no_tests", {})


# ── The request: the record by default, the prompt in its place when given ────────────────────────────────────────────


def test_the_default_request_is_the_record_whole_as_json_and_nothing_else():
    unit = seated("slug.form.json")
    record = audit_record()
    text = contract.call_payload(unit, "slugify", contract.MODELS[contract.LINE_MODEL], "ollama", record)["payload"]["messages"][0]["content"]
    sent = json.loads(text)
    assert sent["repair"] == record
    assert text == json.dumps(sent, ensure_ascii=False, indent=1)  # exactly today's request: the context, as JSON alone


def test_the_request_shows_the_prompt_in_the_records_place_when_given():
    unit = seated("slug.form.json")
    profile = contract.MODELS[contract.LINE_MODEL]
    record = audit_record()
    shown = render(record, "plain", "slug")
    as_record = contract.call_payload(unit, "slugify", profile, "ollama", record)["payload"]
    as_prompt = contract.call_payload(unit, "slugify", profile, "ollama", {**record, "prompt": shown})["payload"]
    text = as_prompt["messages"][0]["content"]
    assert text.endswith("\n\n" + shown)
    context = json.loads(text[: -len(shown) - 2])
    assert "repair" not in context
    assert context == {key: value for key, value in json.loads(as_record["messages"][0]["content"]).items() if key != "repair"}
    assert as_prompt["format"] == as_record["format"]


def test_a_prompt_repair_still_takes_rejected_labels_out_of_a_single_choice():
    unit = seated("pairs.form.json")
    name = next(q for q in contract.call_order(unit) if q.endswith("read_pair"))
    profile = contract.MODELS[contract.LINE_MODEL]
    rejected = {"rejected": [{"choices": {"split_at": "first"}}]}
    for repair in (rejected, {**rejected, "prompt": line.repair_prompt(rejected, {}, "prohibition")}):
        request = contract.call_payload(unit, name, profile, "ollama", repair)
        assert request["payload"]["format"]["properties"]["choices"]["properties"]["split_at"]["enum"] == ["last"]


# ── The line's switch ────────────────────────────────────────────────────────────────────────────────────────────────


def _line_world(tmp_path, monkeypatch, render_as):
    """execute_line over a stub play that fails ``total`` once in its audit, returning what the reissue handed the
    second play. The stub play writes no module, so a ``prompt`` reissue's rerun reads ``unreadable`` and falls back."""
    from types import SimpleNamespace

    from uroboros.harness import admission, run

    node = {
        "function": "total", "doc": {"prose": "Return a value.", "operations": []}, "signature": {"args": {}},
        "code": [{"_type": "Return", "value": {"_type": "Constant", "value": 0}}], "intent_test": {"source": "def test_total():\n    assert total() == 1"},
        "ast_template": {"holes": {"result": "expr"}, "choices": {}},
    }
    tmp_path.mkdir()
    source = tmp_path / "input.json"
    source.write_text(json.dumps({"path": "unit.py", "body": [node]}))
    handed = []

    def play(path, folder, model, **options):
        folder.mkdir()
        (folder / "contract.json").write_text(path.read_text())
        if options["repairs"]:
            handed.append(options["repairs"]["total"])
            (folder / "handbacks.jsonl").write_text("")
            return {"done": True}
        (folder / "calls.jsonl").write_text(json.dumps({"qualname": "total", "reply": json.dumps({"holes": {"result": {"_type": "Constant", "value": 0}}})}) + "\n")
        handback = {"function": "total", "ending": "audit:fix_failing_test", "decision": {"code": "fix_failing_test"}, "doctor": None}
        (folder / "handbacks.jsonl").write_text(json.dumps(handback) + "\n")
        return {"done": False, "detective": {"functions": {"total": {"runs": [{"failing_tests": ["tests/test_unit.py::test_total"]}]}}}}

    monkeypatch.setattr(contract, "play", play)
    monkeypatch.setattr(contract, "reissue", lambda unit, _target: ("unwritten", unit, {}))
    monkeypatch.setattr(admission, "admit", lambda *_args, **_kwargs: {"outcome": "checked"})
    monkeypatch.setattr(run, "invoke", lambda *_args, **_kwargs: SimpleNamespace(status="admitted", values={"decision": "code_wrong"}, to_dict=dict))
    result = line.execute_line(source, tmp_path / "line", "qwen3.5-4b", "local", 2, **({"repair_render": render_as} if render_as else {}))
    assert result["outcome"] == "done"
    [repair] = handed
    return repair


@pytest.mark.parametrize("mode", ["plain", "prompt", "prohibition"])
def test_the_line_hands_the_play_its_record_by_default_and_the_record_with_its_prompt_when_opted_in(tmp_path, monkeypatch, mode):
    default = _line_world(tmp_path / "a", monkeypatch, None)
    opted = _line_world(tmp_path / "b", monkeypatch, mode)
    assert "prompt" not in default
    assert {key: value for key, value in opted.items() if key != "prompt"} == default  # the record stays as it is
    assert default["rejected"] == [{"holes": {"result": {"_type": "Constant", "value": 0}}}]
    extra = {"scopes": {}, "failures": ("unreadable", {}), "sources": {"test_total": "def test_total():\n    assert total() == 1"}} if mode == "prompt" else {}
    assert opted["prompt"] == line.repair_prompt(default, {"result": "expr"}, mode, **extra)
    assert opted["prompt"].endswith("Do not write this again:\n  result:\n    0")


def test_the_line_refuses_a_render_it_does_not_know(tmp_path):
    with pytest.raises(ValueError):
        line.execute_line(tmp_path / "input.json", tmp_path / "line", "qwen3.5-4b", "local", 2, repair_render="theorem")
    assert not (tmp_path / "line").exists()
