"""Replay one archived candidate with only its compiler-owned bindings renamed.

No model generation, Detective measurement, mutation gate, or intent editing.
The current learning.check performs fresh bounded execution at the donor ledger's
three input points and rejudges each observation against destination premises.
"""

import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from uroboros.harness import archetypes, contract, design, inquiry, learning, model, premises, repair


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).resolve().parent
CANDIDATE = "83ed6c98789d4ba3e4e0c377fa4d6b955773706e"
TARGET = "run_length_encode"
PROJECT = ROOT / ".detective/fresh-campaign/local4b-retained-02/00-run_length_encode-inquiry-0/project"
INPUTS = {
    "parent": PROJECT / "original.json",
    "saved": PROJECT / "attempt_01/round_00/contract.json",
    "journal": PROJECT / "attempt_01/round_00/calls.jsonl",
    "proposal": PROJECT / "proposal_00.json",
    "seed": ROOT / ".detective/fresh-campaign/local4b-followup-01/01-run_length_encode-inquiry-2/project/attempt_00/learning-memory.json",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return repair.candidate_key(value)


def rename(value, mapping, changes=None, path=()):
    """Rename only JSON AST Name.id nodes; no raw string substitution."""
    if isinstance(value, list):
        return [rename(item, mapping, changes, (*path, index)) for index, item in enumerate(value)]
    if not isinstance(value, dict):
        return value
    result = {key: rename(item, mapping, changes, (*path, key)) for key, item in value.items()}
    if value.get("_type") == "Name" and value.get("id") in mapping:
        result["id"] = mapping[value["id"]]
        if changes is not None:
            changes.append({"path": [*path, "id"], "from": value["id"], "to": result["id"]})
    return result


def names(value):
    if isinstance(value, list):
        return set().union(*(names(item) for item in value))
    if not isinstance(value, dict):
        return set()
    own = {value["id"]} if value.get("_type") == "Name" else set()
    return own | set().union(*(names(item) for item in value.values()))


def module_hashes():
    files = {}
    for name, module in tuple(sys.modules.items()):
        filename = getattr(module, "__file__", None)
        if name.startswith("uroboros") and filename is not None:
            path = Path(filename).resolve()
            if path.suffix == ".py" and path.is_relative_to(ROOT):
                relative = path.relative_to(ROOT).as_posix()
                blob = subprocess.run(["git", "show", f"{CANDIDATE}:{relative}"], cwd=ROOT,
                                      capture_output=True, check=True, timeout=5).stdout
                actual = path.read_bytes()
                assert actual == blob, ("source differs from designated candidate", relative)
                files[relative] = {"sha256": digest(actual), "matches_candidate_blob": True}
    return dict(sorted(files.items()))


def checked_with_observations(seed, unit, reply):
    observations = []
    actual_observe = learning.observe

    def observe(*args, **kwargs):
        result = actual_observe(*args, **kwargs)
        observations.append({"call": args[3], "result": copy.deepcopy(result)})
        return result

    with patch.object(learning, "observe", observe):
        checked = learning.check(seed, unit, TARGET, reply)
    assert len(observations) == 3
    return {"check": checked, "actual_observations": observations}


def main():
    destination = OUTPUT / (sys.argv[1] if len(sys.argv) > 1 else "receipt.json")
    assert destination.resolve().parent == OUTPUT and not destination.exists()
    data = {name: path.read_bytes() for name, path in INPUTS.items()}
    parent, saved, proposal, seed = (json.loads(data[name]) for name in ("parent", "saved", "proposal", "seed"))
    journal = [json.loads(line) for line in data["journal"].decode().splitlines()]
    assert len(journal) == 1 and journal[0]["qualname"] == TARGET and journal[0]["fill"] == "filled"
    writer = journal[0]
    old_reply = json.loads(writer["reply"])
    selection = proposal["selection"]
    assert selection == {"shape": "scan_merge", "params": {"items": "values", "fields": 2}}
    assert premises.state(parent, TARGET) == "known"
    validated = learning.validate(seed)
    assert len(validated["rules"]) == 3 and canonical(validated) == canonical(seed)
    source_before = module_hashes()

    with patch.object(model, "chat", side_effect=AssertionError("no model calls authorized")), \
            patch.object(premises, "_run_intent_tests", side_effect=AssertionError("no reference worker authorized")):
        regenerated = design.apply(parent, TARGET, selection)
        assert regenerated["outcome"] == "proposed", regenerated
        revised = regenerated["contract"]
        old_node = contract._find(saved, TARGET)[0]
        new_node = contract._find(revised, TARGET)[0]
        old_params, new_params = old_node["archetype"]["params"], new_node["archetype"]["params"]
        assert archetypes.CATALOG[selection["shape"]]["params"]["fields"] == "names"
        mapping = dict(zip(old_params["fields"], new_params["fields"], strict=True))
        assert len(mapping) == len(set(mapping.values())) == 2
        assert {key: value for key, value in old_params.items() if key != "fields"} == {
            key: value for key, value in new_params.items() if key != "fields"}
        other_names = names([old_node["ast_template"], old_reply]) - set(mapping)
        assert not set(mapping.values()).intersection(other_names)
        assert canonical(rename(old_node["ast_template"], mapping)) == canonical(new_node["ast_template"])
        assert design._authority(parent, TARGET) == design._authority(revised, TARGET)
        assert premises.state(revised, TARGET) == "known"
        assert new_node["premises"] == old_node["premises"] == contract._find(parent, TARGET)[0]["premises"]

        status, reopened, _detail = contract.reissue(saved, TARGET)
        assert status == "reissued"
        status, old_refilled = contract.fill(reopened, TARGET, old_reply)
        assert status == "filled"
        assert canonical(contract._find(old_refilled, TARGET)[0]["code"]) == canonical(old_node["code"])
        changes = []
        new_reply = rename(old_reply, mapping, changes)
        inverse = {value: key for key, value in mapping.items()}
        assert canonical(rename(new_reply, inverse)) == canonical(old_reply)
        status, filled = contract.fill(revised, TARGET, new_reply)
        assert status == "filled"
        assert canonical(contract._find(filled, TARGET)[0]["code"]) == canonical(rename(old_node["code"], mapping))
        assert contract._find(filled, TARGET)[0]["signature"] == old_node["signature"]

        calls = learning.points(seed, revised, TARGET)
        assert len(calls) == 3 and calls == [row["call"] for row in writer["learning"]["checks"]]
        unchanged = checked_with_observations(seed, saved, old_reply)
        renamed = checked_with_observations(seed, revised, new_reply)
        experiments = [{"call": call, "source": learning._experiment(revised, TARGET, new_reply, call)} for call in calls]
        for experiment in experiments:
            experiment["sha256"] = digest(experiment["source"].encode())
            experiment["execution_policy"] = inquiry.execution_policy(experiment["source"])

    source_after = module_hashes()
    assert all(source_after[name] == evidence for name, evidence in source_before.items())
    assert all(path.read_bytes() == data[name] for name, path in INPUTS.items())
    status, definition = contract._function_def(contract._find(filled, TARGET)[0], TARGET)
    assert status == "ok"
    definition.body = definition.body[1:]
    source = ast.unparse(ast.fix_missing_locations(definition))
    receipt = {
        "scope": "Deterministic functional replay of one archived failed candidate at exactly three retained input points. No new generation, live-model benefit, performance result, or general capability claim.",
        "candidate_identity": CANDIDATE, "source_modules": source_after,
        "script_sha256": digest(Path(__file__).read_bytes()),
        "inputs": {name: {"path": str(path), "sha256": digest(data[name]), "bytes": len(data[name])} for name, path in INPUTS.items()},
        "original_bytes_unchanged": True,
        "runtime": {"python": sys.version, "executable": sys.executable, "platform": sys.platform,
                    "inquiry_policy": inquiry.POLICY, "inquiry_worker_sha256": digest(inquiry._WORKER.encode())},
        "selection": selection, "revision": regenerated["revision"],
        "transformation": {"kind": "injective_compiler_owned_ast_name_mapping", "mapping": mapping,
                           "changed_reply_nodes": changes, "inverse_restores_exact_reply": True,
                           "template_diff_is_only_mapping": True, "filled_body_diff_is_only_mapping": True,
                           "signature_and_confirmed_parent_authority_unchanged": True},
        "captured_reply_utf8_sha256": digest(writer["reply"].encode()),
        "old_reply": old_reply, "renamed_reply": new_reply,
        "renamed_function_source": source, "renamed_function_sha256": digest(source.encode()),
        "seed_rule_ids": [rule["id"] for rule in validated["rules"]], "calls": calls,
        "saved_original_check": writer["learning"], "current_check_without_renaming": unchanged,
        "current_check_after_renaming": renamed, "experiments": experiments,
    }
    with destination.open("x") as output:
        output.write(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"receipt": str(destination), "candidate_identity": CANDIDATE,
                      "mapping": mapping, "unchanged_status": unchanged["check"]["status"],
                      "renamed_status": renamed["check"]["status"],
                      "checks": renamed["check"]["checks"], "original_bytes_unchanged": True}, indent=2))


if __name__ == "__main__":
    main()
