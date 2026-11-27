"""Compare two recorded unseeded postcard AST runs without issuing a model or witness call."""

import argparse
import ast
import hashlib
import json
from pathlib import Path

from uroboros.harness import contract, repair

UNMEASURED = "unmeasured"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def stored(path):
    return json.loads(path.read_bytes()) if path.is_file() else {}


def changes(before, after, path=""):
    """Compare decoded message fields and every other field of the recorded Ollama request."""
    if encoded(before) == encoded(after):
        return []
    if isinstance(before, dict) and isinstance(after, dict):
        paths = []
        for key in sorted(before.keys() | after.keys()):
            child = f"{path}/{key}"
            if key not in before or key not in after:
                paths.append(child)
            else:
                paths.extend(changes(before[key], after[key], child))
        return paths
    if isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        return [p for n, (left, right) in enumerate(zip(before, after, strict=True))
                for p in changes(left, right, f"{path}/{n}")]
    return [path]


def proposed(raw):
    try:
        candidate = json.loads(raw)
        status, expr = contract.ast_from_json(candidate["holes"]["result"], "expr")
        expression = ast.unparse(expr) if status == "ok" else UNMEASURED
        return repair.candidate_key(candidate), expression
    except (ValueError, KeyError, TypeError):
        return None, UNMEASURED


def automatic_expression(folder, call, shown, history):
    marker = call.get("automatic_expression_retry")
    previous = history[-1] if history else {}
    if not (isinstance(marker, dict) and set(marker) == {"basis", "candidate_key", "round"}
            and isinstance(marker["round"], str) and isinstance(marker["basis"], str)
            and previous.get("native_repeat") == marker
            and previous["fill"] == "bad_reply:repeated" and marker.get("candidate_key") == previous["candidate_key"]
            and any(r.get("fill") == "filled" and r.get("candidate_key") == previous["candidate_key"]
                    for r in history[:-1])
            and Path(marker["round"]).name == previous["round"]
            and marker.get("basis") == shown.get("basis")
            and shown.get("repeated_assignment") == {"round": marker["round"], "standing": "refused_before_execution"}):
        raise ValueError(f"{folder}: expression request lacks the preceding native repeat")
    bridge = call["source_expression"]
    expression = UNMEASURED
    try:
        envelope = json.loads(call.get("reply"))
        expression = envelope["expression"]
        if set(envelope) != {"expression"} or not isinstance(expression, str):
            return None, UNMEASURED
        raw_ast = ast.parse(expression.strip(), mode="eval").body
        reply = bridge.get("typed_reply")
        status, typed_ast = contract.ast_from_json(reply["holes"]["result"], "expr")
        if status == "ok" and ast.dump(typed_ast) == ast.dump(raw_ast):
            return repair.candidate_key(reply), expression
    except (AttributeError, KeyError, SyntaxError, TypeError, ValueError):
        pass
    return None, expression if isinstance(expression, str) else UNMEASURED


def call_evidence(folder, line, history, after_repeat=False):
    calls_path = folder / "calls.jsonl"
    if not calls_path.is_file():
        return {"round": folder.name, "wire": UNMEASURED}, None
    rows = [json.loads(row) for row in calls_path.read_bytes().splitlines()]
    if not rows:
        return {"round": folder.name, "wire": UNMEASURED}, None
    if len(rows) != 1:
        raise ValueError(f"{calls_path}: expected one postcard writer call")
    call = rows[0]
    request = call["request"]
    automatic = after_repeat and "automatic_expression_retry" in call and "source_expression" in call
    transport = "transport" in call
    if (call["qualname"] != "sheets" or request["model"] != "qwen3.5:4b"
            or (not (automatic and transport) and call.get("telemetry", {}).get("api") != "ollama")
            or request["format"].get("required") != (["expression"] if automatic else ["holes"])
            or (not automatic and ("source_expression" in call or "automatic_expression_retry" in call))):
        raise ValueError(f"{calls_path}: unexpected writer model or reply channel")
    [message] = request["messages"]
    context = json.loads(message["content"])
    payload = {**request, "messages": [{**message, "content": context}]}
    repair_sent = context.get("repair", {})
    if folder.name == "round_00" and (repair_sent or context.get("learning", {}).get("constraints")):
        raise ValueError(f"{calls_path}: first writer request already contains repair or retained constraints")
    raw = call.get("reply")
    key, expression = automatic_expression(folder, call, repair_sent, history) if automatic else proposed(raw)
    play = stored(folder / "play.json")
    checked = play.get("learning", {}).get("checks", {}).get("sheets", {})
    observations = []
    if call["fill"] in {"filled", "learning:contradicts"} and key is not None and checked.get("candidate_key") == key:
        observations.extend({"source": "play.learning", "record": check["record"], "judgment": check["judgment"]}
                            for check in checked["checks"] if check.get("record"))
    for event in line.get("learning_events", []):
        origin = event.get("origin") or {}
        if (call["fill"] == "filled" and origin.get("kind") == "reissue" and Path(origin["round"]).name == folder.name
                and key is not None and repair.candidate_key(origin["candidate"]) == key and event.get("record")):
            observations.append({"source": "line.reissue", "record": event["record"], "judgment": event["judgment"]})
    junction = (play.get("junction") or {}).get("sheets", {})
    if call["fill"] == "filled" and key is not None:
        observations.extend({"source": "play.junction", "record": record,
                             "judgment": junction.get("judged", {}).get(record["id"], UNMEASURED)}
                            for record in junction.get("records", []))
    raw_sha = digest(raw.encode()) if isinstance(raw, str) else None
    row = {
        "round": folder.name, "calls_file_sha256": digest(calls_path.read_bytes()),
        "request_sha256": digest(encoded(request)), "schema_sha256": digest(encoded(request["format"])),
        "ollama_options": request["options"], "learning_budget": play.get("learning", {}).get("budget", UNMEASURED),
        "learning_constraints_sent": context.get("learning", {}).get("constraints", []),
        "repair_witnesses_sent": repair_sent.get("witnesses", []),
        "revision_evidence_sent": repair_sent.get("revision_evidence", "absent"),
        "raw_reply": raw, "raw_reply_sha256": raw_sha, "proposed_expression": expression,
        "candidate_key": key, "fill": call["fill"], "observations": observations or UNMEASURED,
        "raw_repeats_rounds": [r["round"] for r in history if raw_sha and r.get("raw_reply_sha256") == raw_sha],
        "ast_repeats_rounds": [r["round"] for r in history if key and r.get("candidate_key") == key],
    }
    if after_repeat:
        row["channel"] = "automatic_expression" if automatic else "native_ast"
        row["native_repeat"] = call.get("native_repeat")
    if automatic:
        bridge = call["source_expression"]
        row.update(repeat_origin=call["automatic_expression_retry"],
                   repeated_assignment_sent=repair_sent["repeated_assignment"],
                   previous_revision_sent=repair_sent.get("previous_revision", "absent"),
                   typed_reply=bridge.get("typed_reply", UNMEASURED), bridge_code=bridge["code"],
                   bridge_standing=bridge["standing"], transport=call.get("transport"),
                   expression_witnesses=bridge.get("witnesses", UNMEASURED)
                   if key and not transport and bridge["standing"] in {"fresh_contradiction", "witnesses_checked",
                                                                      "no_behavioral_judgment"} else UNMEASURED)
    return row, payload


def link_test_rerun(previous, wire):
    if previous.get("fill") != "filled" or not wire or not previous.get("candidate_key"):
        return
    repair_sent = wire["messages"][0]["content"].get("repair", {})
    rejected = repair_sent.get("rejected", [])
    if not rejected or repair.candidate_key(rejected[-1]) != previous["candidate_key"]:
        return
    rerun = repair_sent.get("test_rerun", {})
    if rerun.get("check") == "checked":
        rows = [{"source": "next_request.repair.test_rerun", "witness": row}
                for row in rerun.get("calls", []) if row.get("observed")]
        if rows:
            earlier = previous["observations"]
            previous["observations"] = rows if earlier == UNMEASURED else earlier + rows


def selected_source(line):
    if line.get("outcome") != "done" or line.get("admission", {}).get("outcome") != "checked":
        return UNMEASURED
    unit = line.get("selected") or line["admission"].get("unit")
    if unit and (source := Path(unit) / "press.py").is_file():
        data = source.read_bytes()
        return {"path": str(source), "sha256": digest(data), "source": data.decode()}
    return UNMEASURED


def run_evidence(folder, argv_path, after_repeat=False):
    if not folder.is_dir():
        raise ValueError(f"missing run directory: {folder}")
    line = stored(folder / "line.json")
    rounds, wires = [], {}
    for directory in sorted(folder.glob("round_[0-9][0-9]")):
        row, wires[directory.name] = call_evidence(directory, line, rounds, after_repeat)
        if rounds and int(directory.name.removeprefix("round_")) == int(rounds[-1]["round"].removeprefix("round_")) + 1:
            link_test_rerun(rounds[-1], wires[directory.name])
        rounds.append(row)
    play = stored(folder / "round_00/play.json")
    source = Path(play["contract"]) if play.get("contract") else None
    initial_sha = digest(source.read_bytes()) if source and source.is_file() else UNMEASURED
    initial_ledger = stored(folder / "round_00/learning-memory.json")
    args = json.loads(argv_path.read_bytes()) if argv_path else None
    settings = UNMEASURED
    if args is not None:
        if not isinstance(args, list) or not all(isinstance(item, str) for item in args) or "line" not in args:
            raise ValueError(f"{argv_path}: expected a line command argument array")
        flags = args[args.index("line") + 1:]
        settings = {k: flags[flags.index(k) + 1] if k in flags else "default"
                    for k in ("--ceiling", "--inquiry-budget", "--learning-budget", "--mode", "--repair-render")}
        if any(flag in flags for flag in ("--source-expressions", "--repair-memory", "--learning-memory")):
            raise ValueError(f"{argv_path}: requires an unseeded default AST line")
    if after_repeat and (args is None or settings["--ceiling"] != "3"):
        raise ValueError("automatic comparison requires a recorded --ceiling 3 launch for each arm")
    return {
        "folder": str(folder), "launch_argv": args if args is not None else UNMEASURED,
        "launch_settings": settings, "original_contract": str(source) if source else UNMEASURED,
        "original_contract_file_sha256": initial_sha,
        "first_round_ledger_rules": len(initial_ledger["rules"]) if "rules" in initial_ledger else UNMEASURED,
        "rounds": rounds, "outcome": line.get("outcome", UNMEASURED),
        "decisions": [{k: row.get(k) for k in ("step", "function", "ending")} for row in line.get("rounds", [])],
        "escalations": [{"why": row["why"], "ending": row["handback"]["ending"]} for row in line.get("escalated", [])],
        "admission": line.get("admission", UNMEASURED),
        **({"selected_source": selected_source(line)} if after_repeat else {}),
    }, wires


def compare(before, after):
    arms = [arm for arm, _ in (before, after)]
    for field in ("original_contract_file_sha256", "launch_settings"):
        left, right = (arm[field] for arm in arms)
        if UNMEASURED not in (left, right) and left != right:
            raise ValueError(f"unmatched {field}: {left} versus {right}")
    indexed = [{row["round"]: row for row in arm["rounds"]} for arm in arms]
    pairs = []
    first = None
    earlier_unknown = False
    expected = 0
    for name in sorted(before[1].keys() | after[1].keys()):
        number = int(name.removeprefix("round_"))
        if number != expected and first is None:
            earlier_unknown = True
        expected = number + 1
        wire = [run[1].get(name) for run in (before, after)]
        pair = {"round": name, "same_request": UNMEASURED}
        if None not in wire:
            left, right = (rows[name] for rows in indexed)
            same = left["request_sha256"] == right["request_sha256"]
            pair.update(same_request=same, same_schema=left["schema_sha256"] == right["schema_sha256"],
                        changed_wire_fields=changes(*wire), same_raw_reply=(left["raw_reply"] == right["raw_reply"]
                        if None not in (left["raw_reply"], right["raw_reply"]) else UNMEASURED),
                        same_ast=(left["candidate_key"] == right["candidate_key"]
                                  if None not in (left["candidate_key"], right["candidate_key"]) else UNMEASURED))
            if "channel" in left and "channel" in right:
                pair["channels"] = [left["channel"], right["channel"]]
            if first is None and not same:
                first = name
        elif first is None:
            earlier_unknown = True
        pairs.append(pair)
    channel_change = next((p["round"] for p in pairs if "channels" in p and len(set(p["channels"])) > 1), None)
    return {"baseline": arms[0], "revised": arms[1], "paired_rounds": pairs,
            "first_observed_wire_difference": first if first else ("none" if pairs and not earlier_unknown else UNMEASURED),
            **({"first_observed_channel_difference": channel_change or (
                "none" if pairs and all("channels" in p for p in pairs) else UNMEASURED)}
               if "selected_source" in arms[0] else {}),
            "earlier_wire_unmeasured": earlier_unknown}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline", "revised"):
        parser.add_argument("--" + name, required=True, type=Path)
        parser.add_argument("--" + name + "-argv", type=Path, help="JSON argument array from the launch record")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--after-native-repeat", action="store_true",
                        help="Allow the marked automatic expression request after a measured native repeat at ceiling 3.")
    args = parser.parse_args()
    try:
        result = compare(run_evidence(args.baseline, args.baseline_argv, args.after_native_repeat),
                         run_evidence(args.revised, args.revised_argv, args.after_native_repeat))
    except (KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    with args.out.open("x") as output:
        output.write(json.dumps(result, indent=2) + "\n")
    print(args.out)


if __name__ == "__main__":
    main()
