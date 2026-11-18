"""Public declaration binding, independent review and replay of the original local proposals."""

import copy
import json
import tarfile
from pathlib import Path

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_module_project import BRIEF, proposal
from uroboros.harness import local_calls, project_translation


def review_only(tmp_path, choice, reason="The brief does not give this operation."):
    return project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(choice, {"decision": "dissent", "reason": reason}))


def test_historical_proposals_are_outside_the_actual_new_wire_form(tmp_path):
    captured = review_only(tmp_path, proposal())
    new_schema = captured["calls"][0]["request"]["payload"]["format"]
    path = Path(__file__).parents[1] / "experiments/project-20261118/results/local4b-01/evidence.tar.gz"
    with tarfile.open(path) as archive:
        for i in range(3):
            [draft, review] = json.load(archive.extractfile(f"campaign/project/design_{i:02d}/calls.json"))
            assert draft["operation"] == "project_translation" and review["value"]["decision"] == "dissent"
            raw = json.loads(draft["records"]["records"][-1]["content"])
            assert raw["answer"] == draft["value"]
            assert raw["answer"]["cli"]["function"] == "main"
            assert [row["name"] for row in raw["answer"]["functions"]] == ["measure"]
            assert local_calls.matches(raw, draft["request"]["payload"]["format"])
            assert not local_calls.matches(raw, new_schema)


def test_distinguished_public_has_one_string_parameter_and_no_second_identity(tmp_path):
    choice = proposal()
    choice.update(helpers=[])
    choice["public"].update(name="length", parameter="word", prose="Return the length of word.")
    record = project_translation.translate("Provide a command that measures text.", tmp_path, MODEL, [], _chat(choice, AGREE, AGREE))
    assert record["code"] == "project:ready", record["residuals"]
    assert record["cli"] == {**choice["command"], "function": "length"}
    assert record["spec"]["functions"] == [{"name": "length", "inputs": {"word": "str"}, "prose": choice["public"]["prose"]}]
    assert record["layout_check"]["edges"] == {"measure_cmd": ["measure_logic"], "measure_logic": []}
    schema = record["calls"][0]["request"]["payload"]["format"]["properties"]["answer"]
    assert local_calls.matches(choice, schema)
    # The native converter silently drops unanchored string patterns.
    identifier = schema["anyOf"][0]["properties"]["public"]["properties"]["name"]["pattern"]
    assert identifier.startswith("^") and identifier.endswith("$")
    for key, addition in (("command", {"function": "main"}), ("public", {"inputs": []}),
                          ("public", {"parameter": None}), ("public", {"name": "not/a/name"})):
        altered = copy.deepcopy(choice)
        altered[key].update(addition)
        assert not local_calls.matches(altered, schema)
    assert not local_calls.matches(None, schema)


def test_actual_review_exposes_call_import_arity_and_exact_streams(tmp_path):
    reason = "The input 'abc' requires 4 but the proposed expression permits 3."
    sent = proposal()
    result = review_only(tmp_path, sent, reason)
    assert result["code"] == "build:project_translation_review:dissent"
    assert result["residuals"][-1]["detail"] == reason
    first, second = result["calls"]
    assert first["identity"]["call"] != second["identity"]["call"]
    prompt = json.loads(second["request"]["payload"]["messages"][0]["content"])
    assert prompt["original"] == BRIEF and prompt["proposal"] == sent
    assert "what the proposal permits" in prompt["task"] and "missing case" in prompt["task"]
    api = prompt["public_interface"]
    assert api["import"] == "from measure_cmd import measure" and api["implementation"] == "measure_logic.measure"
    assert api["python_call"] == "measure(text)" and api["parameter_type"] == "str"
    assert api["command"] == ["python", "-m", "measure_cmd", "<text>"] and api["positional_arguments"] == 1
    assert api["on_return"]["stdout_suffix"] == "\n" and api["on_return"]["stderr"] == "" and api["on_return"]["exit"] == 0
    assert api["on_invalid_arity_or_ValueError"] == {"stdout": "", "stderr": "bad argument\n", "exit": 9}
    assert "ValueError" in api["direct_python_exception"]
    assert not (tmp_path / "draft.json").exists()


@pytest.mark.parametrize(("case", "code"), [
    ("same_function", "project:duplicate_binding"), ("same_parameter", "project:duplicate_binding"),
    ("keyword_parameter", "layout:parameter_name"), ("helper_shadow", "layout:shadowed_function"),
    ("builtin_function", "layout:shadowed_builtin"), ("reserved_module", "layout:mapping"),
    ("case_collision", "layout:module_collision"), ("extra_module", "layout:module_count"),
    ("error_newline", "layout:cli_error"),
])
def test_incompatible_bindings_stop_before_review_or_confirmation(tmp_path, case, code):
    choice = proposal()
    if case == "same_function":
        choice["helpers"][0]["name"] = choice["public"]["name"]
    elif case == "same_parameter":
        choice["helpers"][0]["inputs"] *= 2
    elif case == "keyword_parameter":
        choice["public"]["parameter"] = "if"
    elif case == "helper_shadow":
        choice["public"]["parameter"] = "width"
    elif case == "builtin_function":
        choice["public"]["name"] = "len"
    elif case == "reserved_module":
        choice["public"]["implementation_module"] = "sys"
    elif case == "case_collision":
        choice["helpers"][0]["implementation_module"] = "Measure_logic"
    elif case == "extra_module":
        choice["helpers"].append({**choice["helpers"][0], "name": "extra", "implementation_module": "another"})
    else:
        choice["command"]["error_text"] += "\n"
    result = project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(choice))
    assert result["code"] == code and result["stage"] == "layout"
    assert [call["operation"] for call in result["calls"]] == ["project_translation"]
    assert result["calls"][0]["value"] == choice
