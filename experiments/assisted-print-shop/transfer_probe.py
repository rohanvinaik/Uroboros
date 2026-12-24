"""Replay archived Ollama AST fills with and without a donor's reissue rules."""

import argparse
import ast
import hashlib
import json
import sys
from pathlib import Path

from uroboros.harness import contract, learning, learning_questions, premises, repair


def paired_checks(unit, function, candidate, ledgers):
    status, _ = contract.fill(unit, function, candidate)
    if status != "filled":
        raise ValueError(f"candidate cannot fill {function}: {status}")
    return {arm: learning.check(memory, unit, function, candidate) for arm, memory in ledgers.items()}


def writer_replays(calls, unit, function, ledgers):
    rows = []
    for number, line in enumerate(calls.splitlines(), 1):
        call = json.loads(line)
        if call["qualname"] != function:
            continue
        if call.get("telemetry", {}).get("api") != "ollama" or call.get("source_expression"):
            raise ValueError(f"row {number} has no native Ollama AST provenance")
        raw = call["reply"]
        candidate = json.loads(raw)
        rows.append({
            "row": number, "reply_sha256": hashlib.sha256(raw.encode()).hexdigest(),
            "original_fill": call["fill"], "candidate": candidate,
            "arms": paired_checks(unit, function, candidate, ledgers),
        })
    if not rows:
        raise ValueError(f"no archived writer replies for {function}")
    return rows


def packing_family(unit, function, ledgers):
    if function != "packed_total.bottles":
        raise ValueError("--packing-family requires packed_total.bottles")
    candidates = []
    labels = {}
    for expression in ("cartons * 6", "cartons", "cartons + 6"):
        status, value = contract.json_from_ast(ast.parse(expression, mode="eval").body)
        if status != "ok":
            raise ValueError(status)
        candidate = {"holes": {"result": value}}
        fill_status, _ = contract.fill(unit, function, candidate)
        if fill_status != "filled":
            raise ValueError(f"authored alternative {expression} cannot fill {function}: {fill_status}")
        candidates.append(candidate)
        labels[repair.candidate_key(candidate)] = expression
    arms = {}
    for arm, memory in ledgers.items():
        plan = learning_questions.plan(unit, function, memory, budget=0, candidates=candidates)
        arms[arm] = {key: plan[key] for key in ("status", "family", "question_count", "constraints", "residuals")}
        for key in ("live", "rejected"):
            arms[arm][key] = [labels[repair.candidate_key(reply)] for reply in plan[key]]
    return {"provenance": "authored alternatives", "question_budget": 0, "candidate_labels": labels, "arms": arms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ledger", "contract", "calls", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--function", required=True)
    parser.add_argument("--packing-family", action="store_true", help="Compare three authored carton expressions.")
    args = parser.parse_args()
    inputs = {name: getattr(args, name).read_bytes() for name in ("ledger", "contract", "calls")}
    try:
        unit = json.loads(inputs["contract"])
        if premises.state(unit, args.function) != "known":
            raise ValueError(f"recipient premises are unconfirmed for {args.function}")
        donor = learning.validate(json.loads(inputs["ledger"]))
        without = learning.empty()
        reissues = []
        for rule in donor["rules"]:
            if isinstance(rule["origin"], dict) and rule["origin"].get("kind") == "reissue":
                reissues.append({"id": rule["id"], "source_digest": rule["source"]["digest"],
                                 "source_function": rule["source"]["function"], "record": rule["record"],
                                 "origin": rule["origin"]})
            else:
                without["rules"].append(rule)
        ledgers = {"without_reissues": without, "with_reissues": donor}
        receipt = {
            "format": "uroboros.postcard-transfer-probe/1", "function": args.function,
            "contract_digest": contract.contract_digest(unit), "python": sys.version,
            "python_executable": str(Path(sys.executable).resolve()),
            "inputs": {name: {"path": str(getattr(args, name)), "sha256": hashlib.sha256(data).hexdigest()}
                       for name, data in inputs.items()},
            "shared_rule_ids": [rule["id"] for rule in without["rules"]], "reissue_rules": reissues,
            "archived_writer_replays": writer_replays(inputs["calls"], unit, args.function, ledgers),
        }
        if args.packing_family:
            receipt["authored_packing_family"] = packing_family(unit, args.function, ledgers)
    except (KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    with args.out.open("x") as output:
        output.write(json.dumps(receipt, indent=2) + "\n")
    print(args.out)


if __name__ == "__main__":
    main()
