"""Replay one immutable recorded candidate through current attested observation; no models."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from uroboros.harness import (
    contract,
    design,
    inquiry,
    learning,
    learning_inquiry,
    local_calls,
    model,
    observer_bindings,
    premises,
)
from uroboros.harness.repair import candidate_key


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(destination: Path):
    paths = {
        "contract": ROOT / ".detective/fresh-campaign/local4b-retained-02/00-run_length_encode-inquiry-0/project/attempt_01/round_00/contract.json",
        "calls": ROOT / ".detective/fresh-campaign/local4b-retained-02/00-run_length_encode-inquiry-0/project/attempt_01/round_00/calls.jsonl",
        "seed": ROOT / ".detective/fresh-campaign/local4b-followup-01/01-run_length_encode-inquiry-2/project/attempt_00/learning-memory.json",
    }
    originals = {key: path.read_bytes() for key, path in paths.items()}
    unit = json.loads(originals["contract"])
    rows = [json.loads(row) for row in originals["calls"].decode().splitlines() if row.strip()]
    reply_text = rows[0]["reply"]
    reply = json.loads(reply_text)
    ledger = learning.validate(json.loads(originals["seed"]))
    assert len(ledger["rules"]) == 3
    before = candidate_key([unit, reply, ledger])
    modules = (contract, design, inquiry, learning, learning_inquiry, observer_bindings, premises)
    modules_before = {str(Path(module.__file__).resolve().relative_to(ROOT)): sha(Path(module.__file__).read_bytes()) for module in modules}
    attempts, observations = [], []
    actual_observe = learning.observe

    def forbid(*args, **kwargs):
        attempts.append({"args": repr(args), "kwargs": repr(kwargs)})
        raise AssertionError("live model or intent-test call forbidden during deterministic replay")

    def observed(owner, target, candidate, call):
        result = actual_observe(owner, target, candidate, call)
        observations.append({"call": call, "result": copy.deepcopy(result)})
        return result

    with patch.object(model, "chat", forbid), patch.object(local_calls, "ask", forbid), patch.object(premises, "_run_intent_tests", forbid), patch.object(learning, "observe", observed):
        points = learning.points(ledger, unit, "run_length_encode")
        checked = learning.check(ledger, unit, "run_length_encode", reply)
    assert not attempts
    assert len(points) == len(observations) == len(checked["checks"]) == 3
    assert checked["status"] == "contradicts", checked
    for row in checked["checks"]:
        assert row["check"] == "checked"
        assert row["status"] == "contradicts"
        assert row["record"]["observed"] == {"raises": "TypeError"}
        assert row["judgment"]["verdict"] == "contradicts:relation:returns"
        representation = observer_bindings.validate(unit, "run_length_encode", row["representation"])
        assert representation["attestation"]["bindings"][0]["renames"] == {
            "_design_fields_0": "observer_local_0", "_design_fields_1": "observer_local_1"}
    assert candidate_key([unit, reply, ledger]) == before
    assert all(path.read_bytes() == originals[key] for key, path in paths.items())
    modules_after = {str(Path(module.__file__).resolve().relative_to(ROOT)): sha(Path(module.__file__).read_bytes()) for module in modules}
    assert modules_before == modules_after, "source changed during bounded replay"
    receipt = {
        "format": "uroboros.stage23.provenance-replay/1",
        "status": "completed",
        "scope": "Exact historical same-brief candidate and original three-rule seed; current working observer and current destination premises. No contract/reply alpha edit, no algorithm edit, no model generation, no Detective verdict, no timing or live-benefit claim.",
        "script": {"path": str(Path(__file__).resolve()), "sha256": sha(Path(__file__).read_bytes())},
        "source": {"head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, capture_output=True, check=True).stdout.strip(),
                   "working_module_sha256": modules_before, "stable_during_replay": True,
                   "head_is_not_working_tree_identity": True},
        "inputs": {key: {"path": str(path), "sha256": sha(originals[key]), "bytes": len(originals[key])} for key, path in paths.items()},
        "writer_reply": {"row": 0, "field": "reply", "raw_sha256": sha(reply_text.encode()), "candidate_key": candidate_key(reply)},
        "seed_rules": [rule["id"] for rule in ledger["rules"]],
        "points": points,
        "observations": observations,
        "check": checked,
        "assertions": {"input_bytes_unchanged": True, "parsed_inputs_unchanged": True,
                       "manual_alpha_edits": 0, "live_model_call_attempts": attempts,
                       "actual_observations": len(observations), "destination_contradictions": len(checked["checks"]),
                       "unknown_or_unobserved": 0},
    }
    with destination.open("x") as stream:
        stream.write(json.dumps(receipt, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    print(json.dumps({"receipt": str(destination), "sha256": sha(destination.read_bytes()), "status": checked["status"],
                      "points": points, "judgments": [row["judgment"]["verdict"] for row in checked["checks"]]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
