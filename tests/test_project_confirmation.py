"""Review one approved project callable through the production request adapter."""

import copy
import hashlib
import json
import tarfile
from pathlib import Path

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_module_project import (  # noqa: F401 — public command fixture
    BRIEF,
    proposal,
    read_report,
    scripted_selection,
    world,
)
from uroboros.harness import (
    authoring,
    build,
    confirmation,
    contract,
    detective,
    line,
    local_calls,
    module_project,
    premises,
    premises_review,
    project_translation,
)

EXPERIMENT = Path(__file__).parents[1] / "experiments/project-20261118"
BRIEF_FILE = EXPERIMENT / "stamp_rate.txt"
# Exact control-09 design_00 reply and design_01 scoped repair.
CONTROL_PROPOSAL = {
    "outcome": "composed",
    "public": {"name": "charge", "parameter": "text", "return_type": "int", "implementation_module": "stamp_rate_impl",
               "behavior": {"kind": "prose", "text": "Return three times the length of text."}},
    "command": {"module": "stamp_rate", "error_text": "expected one argument", "error_exit": 2},
    "helpers": [{"name": "charge_impl", "implementation_module": "stamp_rate_impl",
                 "inputs": [{"name": "text", "type": "str"}], "return_type": "int",
                 "behavior": {"kind": "expression", "steps": [{"kind": "length"}, {"kind": "multiply"}]}}],
}
CONTROL_REPAIR = {"outcome": "replace", "behavior": {"kind": "tree", "root": {
    "kind": "multiply", "left": {"kind": "length", "parameter": "text"}, "right": {"kind": "integer", "value": 3},
}}}
AUTHOR = {"kind": "model", "model": "writer", "call": "design"}
REVIEWER = {"kind": "model", "model": "writer", "call": "whole-review"}


def wire_request(call):
    return json.loads(call["request"]["payload"]["messages"][0]["content"])


def test_control_09_replays_exact_draft_into_role_correct_confirmation(tmp_path):
    brief = BRIEF_FILE.read_text()
    old, new = (tmp_path / name for name in ("old", "new"))
    old.mkdir()
    new.mkdir()
    first = project_translation.translate(brief, old, MODEL, [], _chat(CONTROL_PROPOSAL))
    assert first["code"] == "project:semantic_residual"
    prior = module_project._summary({"code": first["code"], "translation": first})
    record = project_translation.translate(brief, new, MODEL, [prior], _chat(CONTROL_REPAIR, AGREE, AGREE, AGREE))
    assert record["code"] == "project:ready", record["residuals"]
    revision, whole, public, helper = record["calls"]
    assert [call["operation"] for call in record["calls"]] == [
        "project_behavior_revision", "project_translation_review", "build_confirm", "build_confirm",
    ]
    source_identity = hashlib.sha256(brief.encode()).hexdigest()
    assert record["confirmation_basis"] == {
        "whole_review": whole["identity"], "translation": record["identity"], "source": source_identity,
    }
    whole_prompt = wire_request(whole)
    assert whole_prompt["original"] == brief and whole_prompt["public_interface"]["on_invalid_arity_or_ValueError"]["exit"] == 2
    assert whole_prompt["source_reading"]["source_sha256"] == record["source_reading"]["source_sha256"] == source_identity
    assert len({call["identity"]["call"] for call in (revision, whole, public, helper)}) == 4
    assert [f["prose"] for f in record["spec"]["functions"]] == [
        "Return three times the length of text.", "Return (the length of text times 3).",
    ]
    digests = set()
    for call, kind, function in zip((public, helper), ("public_callable", "helper"), record["spec"]["functions"], strict=True):
        request = wire_request(call)
        sheet = request["sheet"]
        assert request["instructions"] == confirmation.PROJECT_INSTRUCTIONS
        assert sheet["supplied_intent"] == function
        assert sheet["callable_role"] == {"kind": kind}
        assert "project_context" not in sheet and not sheet["declared_dependencies"]
        assert "stamp_rate_impl" not in json.dumps(request) and "expected one argument" not in json.dumps(request)
        digests.add(sheet["authority_sha256"])
        assert "len(text)" in sheet["restatement"]
    [authority] = digests
    assert len(authority) == 64 and int(authority, 16) >= 0
    assert json.loads((new / "calls.json").read_text()) == record["calls"]


@pytest.mark.parametrize("change", ["formula", "refusal", "direct_stream"])
def test_callable_formula_and_refusal_dissent_remain_binding(tmp_path, change):
    prose = "If the length of text is 0, raise ValueError. Return 3 times the length of text."
    chosen = proposal(measure=prose)
    _, functions, layout, cli = project_translation._declarations(chosen)
    spec: dict = {"path": "project_unit.py", "doc": BRIEF, "functions": functions}
    altered = copy.deepcopy(spec)
    if change == "formula":
        altered["functions"][0]["prose"] = prose.replace("3 times", "4 times")
    elif change == "refusal":
        altered["functions"][0]["prose"] = prose.split(". ", 1)[1]
    else:
        prose += " A direct call writes nothing to stdout or stderr."
        spec["functions"][0]["prose"] = prose
    draft = authoring.draft(altered, AUTHOR)
    assert draft["outcome"] == "drafted", draft["residuals"]
    context = {"reviewer": REVIEWER, "authors": [AUTHOR], "layout": layout, "cli": cli, "graph": {},
               "public_interface": project_translation._public_interface(chosen["public"], cli)}
    result = {"original": {"prose": BRIEF}, "spec": spec, "residuals": [], "artifacts": {}, "confirmations": [],
              "calls": [{"operation": "project_translation_review", "identity": REVIEWER, "outcome": "admitted", "value": AGREE}]}

    def answer(_endpoint, payload, _timeout, _api):
        sheet = json.loads(payload["messages"][0]["content"])["sheet"]
        if sheet["function"] == "width":
            return json.dumps({"answer": AGREE}), {}
        assert sheet["supplied_intent"]["prose"] == prose
        if change == "formula":
            assert "4 * len(text)" in sheet["restatement"]
            reason = "The callable promises triple length, but the relation computes four times length."
            source, quote = "restatement", "4 * len(text)"
        elif change == "refusal":
            assert "ValueError" not in sheet["restatement"]
            reason = "The callable promises ValueError for empty text but the restatement returns on that input."
            source, quote = "declaration", "raise ValueError"
        else:
            assert "stdout" not in sheet["restatement"] and "stderr" not in sheet["restatement"]
            assert "writes nothing to stdout or stderr" in sheet["supplied_intent"]["prose"]
            reason = "The restatement omits the callable's own requirement to leave both streams empty."
            source, quote = "declaration", "writes nothing to stdout or stderr"
        return json.dumps({"answer": {"decision": "dissent", "reason": reason, "source": source, "quote": quote}}), {}

    assert build._confirm(tmp_path, result, draft["contract"], MODEL, answer, project=context) is None
    assert result["residuals"][-1]["code"] == "build:build_confirm:dissent"
    assert result["residuals"][-1]["function"] == "measure"
    assert "unsupported_callable_objections" not in result


@pytest.mark.parametrize("second,expected", [
    (AGREE, "project:ready"),
    ({"decision": "abstain", "reason": "The obligation remains unclear."}, "build:build_confirm:abstain"),
    ({"decision": "dissent", "source": "declaration", "quote": "ValueError", "reason": "An exception is listed."},
     "project:callable_review_unsupported_objection"),
])
def test_sealed_control_11_unsupported_objection_gets_one_fresh_comparison(tmp_path, second, expected):
    directory = EXPERIMENT / "results/local4b-control-11"
    manifest = json.loads((directory / "manifest.json").read_bytes())
    with tarfile.open(directory / "evidence.tar.gz") as archive:
        member = "project/design_01/calls.json"
        stream = archive.extractfile("campaign/" + member)
        assert stream is not None
        data = stream.read()
        assert hashlib.sha256(data).hexdigest() == manifest["files"][member]
    revision, whole, dissent = json.loads(data)
    assert revision["value"] == CONTROL_REPAIR
    assert "ValueError" not in json.dumps(dissent["request"]["payload"], ensure_ascii=False)
    assert "explicitly lists `ValueError`" in dissent["value"]["reason"]
    unsupported = {**dissent["value"], "source": "declaration", "quote": "ValueError"}
    brief = BRIEF_FILE.read_text()
    first, current = (tmp_path / name for name in ("first", "current"))
    first.mkdir()
    current.mkdir()
    prior = project_translation.translate(brief, first, MODEL, [], _chat(CONTROL_PROPOSAL))
    history = module_project._summary({"code": prior["code"], "translation": prior})
    record = project_translation.translate(brief, current, MODEL, [history],
                                          _chat(revision["value"], whole["value"], unsupported, second, AGREE))
    assert record["code"] == expected, record["residuals"]
    old_sheet = wire_request(dissent)["sheet"]
    questioned, repeated = record["calls"][2:4]
    a, b = wire_request(questioned), wire_request(repeated)
    assert a["sheet"] == b["sheet"]
    assert old_sheet["supplied_intent"] == a["sheet"]["supplied_intent"]
    # The archived confirmer read the legacy restatement; the same compiled premises now reach the reviewer as the
    # review view, while the legacy text stays the canonical one confirmations are recorded against.
    compiled = premises.compile_premises(json.loads((current / "draft.json").read_text())["contract"], "charge")
    assert old_sheet["restatement"] == premises.restatement(compiled)
    assert a["sheet"]["restatement"] == premises_review.view(compiled) and a["sheet"]["review_mode"] == premises_review.MODE
    assert "review_question" not in a and b["review_question"]
    assert questioned["identity"] != repeated["identity"] and questioned["value"] == unsupported
    finding = record["unsupported_callable_objections"][0]
    assert finding == {"function": "charge", "identity": questioned["identity"], "source": "declaration",
                       "quote": "ValueError", "code": "project:callable_quote_absent"}
    if expected == "project:ready":
        assert record["confirmations"][0]["identity"] == repeated["identity"]
        assert record["confirmations"][0]["restatement"] == old_sheet["restatement"]
        assert len(record["confirmations"]) == 2
    else:
        assert not record["confirmations"] and len(record["calls"]) == 4


@pytest.mark.parametrize("run", ["09", "10"])
def test_sealed_callable_dissent_replay_projects_away_the_adapter(run):
    directory = EXPERIMENT / f"results/local4b-control-{run}"
    archive_path = directory / "evidence.tar.gz"
    if not archive_path.is_file():
        pytest.skip(f"sealed control-{run} receipt unavailable in this checkout")
    manifest = json.loads((directory / "manifest.json").read_bytes())
    assert hashlib.sha256(archive_path.read_bytes()).hexdigest() == manifest["evidence_sha256"]
    saved = {}
    with tarfile.open(archive_path) as archive:
        for name in ("report.json", "draft.json"):
            path = f"project/design_01/{name}"
            item = archive.extractfile(f"campaign/{path}")
            assert item is not None
            data = item.read()
            assert hashlib.sha256(data).hexdigest() == manifest["files"][path]
            saved[name] = json.loads(data)
    record = saved["report.json"]["translation"]
    [whole] = [row for row in record["calls"] if row["operation"] == "project_translation_review"]
    [old] = [row for row in record["calls"] if row["operation"] == "build_confirm"]
    previous = wire_request(old)
    assert old["value"]["decision"] == "dissent" and "argument" in old["value"]["reason"]
    assert "python -m stamp_rate" in json.dumps(previous) and "expected one argument" in json.dumps(previous)
    spec, draft = record["spec"], saved["draft.json"]["contract"]
    compiled = premises.compile_premises(draft, "charge")
    assert isinstance(compiled, dict)
    basis = {"reviewer": whole["identity"], "authors": [compiled["authored"]], "layout": record["layout"],
             "cli": record["cli"], "graph": contract.callees(draft), "public_interface": wire_request(whole)["public_interface"]}
    restatement = premises.restatement(compiled)
    shaped = confirmation.project_request(spec, "charge", restatement, basis)
    assert shaped["sheet"]["supplied_intent"] == spec["functions"][0] and shaped["sheet"]["restatement"] == previous["sheet"]["restatement"]
    assert "project_context" not in shaped["sheet"] and not shaped["sheet"]["declared_dependencies"]
    for absent in ("python -m stamp_rate", "expected one argument", "command_adapter", "positional_arguments", "exit two", "charge_impl"):
        assert absent not in json.dumps(shaped)
    changed = confirmation.project_request(spec, "charge", restatement, {**basis, "reviewer": REVIEWER})
    assert changed["sheet"].pop("authority_sha256") != shaped["sheet"].pop("authority_sha256")
    assert changed == shaped


def test_whole_project_dissent_never_opens_callable_confirmation(tmp_path):
    chosen = proposal()
    dissent = {"decision": "dissent", "reason": "The proposal changes the error status.", "objection": {
        "surface": "structural", "brief_quote": "exit 9",
        "witness": {"field": "error_exit", "actual": "8"}, "expected": "9", "discrepancy": "The adapter exits eight.",
    }}
    chosen["command"]["error_exit"] = 8
    record = project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(chosen, dissent))
    assert record["code"] == "build:project_translation_review:dissent"
    assert [call["operation"] for call in record["calls"]] == ["project_translation", "project_translation_review"]
    assert not record["confirmations"] and "confirmation_basis" not in record


def test_callable_confirmation_cannot_reuse_whole_review_identity(tmp_path, monkeypatch):
    actual = local_calls.ask
    whole = None

    def reused(model_key, prompt, form, operation, *, chat=None):
        nonlocal whole
        call = actual(model_key, prompt, form, operation, chat=chat)
        if operation == "project_translation_review":
            whole = call["identity"]
        if operation == "build_confirm":
            return {**call, "identity": whole}
        return call

    monkeypatch.setattr(local_calls, "ask", reused)
    record = project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(proposal(), AGREE, AGREE))
    assert record["code"] == "premises:not_independent" and not record["confirmations"]
    assert record["calls"][-1]["identity"] == whole


def test_callable_retry_cannot_confirm_its_own_disputed_quote(tmp_path, monkeypatch):
    original = local_calls.ask
    callable_calls = []

    def same_reviewer(*args, **kwargs):
        call = original(*args, **kwargs)
        if args[3] == "build_confirm":
            callable_calls.append(call["identity"])
            return {**call, "identity": callable_calls[0]}
        return call

    monkeypatch.setattr(local_calls, "ask", same_reviewer)
    # This phrase occurs in the compiled restatement. Citing it as part of the
    # approved declaration cannot ground a dissent about what the author said.
    unsupported = {"decision": "dissent", "source": "declaration", "quote": "Outside its refusals",
                   "reason": "The declaration explicitly allows another refusal."}
    record = project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(proposal(), AGREE, unsupported, AGREE))
    assert record["code"] == "premises:not_independent" and not record["confirmations"]
    assert len(callable_calls) == 2 and len(record["unsupported_callable_objections"]) == 1


def test_standalone_build_keeps_original_confirmation_sheet(tmp_path, monkeypatch):
    original = {"path": "count.py", "doc": "Count text.", "functions": [
        {"name": "count", "inputs": {"text": "str"}, "prose": "Return the length of text."},
    ]}
    monkeypatch.setattr(line, "execute_line", lambda *_args, **_kwargs: {"outcome": "done"})
    result = build.build(original, tmp_path / "build", MODEL, chat=_chat(AGREE))
    assert result["outcome"] == "done"
    [call] = result["calls"]
    sheet = wire_request(call)
    assert sheet["instructions"] == confirmation.INSTRUCTIONS + "\n\n" + confirmation.ORDINARY_INSTRUCTIONS
    assert sheet["protocol"] == confirmation.ORDINARY_POLICY
    assert sheet["sheet"]["supplied_intent"] == {"doc": original["doc"], "functions": original["functions"]}
    assert "callable_role" not in sheet["sheet"] and "project_context" not in sheet["sheet"]


def test_public_project_controller_delivers_checked_callable_scopes(request, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Module integration requires Detective containment")
    _, root, responses, _, invoke = request.getfixturevalue("world")
    calls = scripted_selection(monkeypatch)
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    status, result = invoke()
    assert status == 0 and result["code"] == "project:checked" and len(calls) == 1
    report = read_report(root, 0)
    helper, public = report["translation"]["calls"][2:]
    assert wire_request(helper)["sheet"]["supplied_intent"]["name"] == "width"
    public_sheet = wire_request(public)["sheet"]
    assert public_sheet["supplied_intent"]["name"] == "measure"
    assert [row["name"] for row in public_sheet["declared_dependencies"]] == ["width"]
    assert report["integration"]["code"] == "project:integration_checked"
