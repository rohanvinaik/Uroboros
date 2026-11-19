"""Compare typed AST and Python source fragments at one archived writer decision.

Replay verifies the earlier compact request identity and reobserves the archived
contradictions without generation. Run sends one request per representation, AST
first, with the archived model, temperature, context and reply allowance. Only
the output encoding and its instructions differ. Source strings cross the existing
slot renderer, then the same exact repeat guard, ordinary fill and retained-point
checks as AST replies. Source reply completion checks the bounded JSON envelope.
Python syntax and the unchanged inquiry observer policy are checked at conversion.
Neither arm invokes line admission or independent acceptance.
"""

from __future__ import annotations

import argparse
import copy
import json
import subprocess
from pathlib import Path

import probe_writer as writer

from uroboros.harness import (
    contract,
    inquiry,
    inquiry_schema,
    inquiry_slots,
    model,
    repair,
)

ARMS = ("ast", "source")
COMPACT_SHA256 = "4f6219c6ad2a283cbddc5c9c968a1caafcea593eac7768898f0760663c56effc"
AST_INSTRUCTION = (
    "The executable inquiry candidate contradicts the checked witnesses. Use those witnesses to write a different "
    "implementation in the open AST cells under the unchanged contract. The earlier truncated AST reply was "
    "incomplete representation, not rejected code."
)
SOURCE_INSTRUCTION = AST_INSTRUCTION.replace("in the open AST cells", "as Python source in the open cells")


def request_digest(payload):
    return writer.digest(repair.candidate_key(payload).encode())


def requests(frozen, out):
    typed = writer.requests(frozen, out)["compact"]
    if request_digest(typed["payload"]) != COMPACT_SHA256:
        raise ValueError("writer_source:compact_identity_changed")
    source = copy.deepcopy(typed)
    context = json.loads(source["payload"]["messages"][0]["content"])
    holes = context["reply"]["holes"]
    if holes != {"body": "body"} or context["repair"]["instruction"] != AST_INSTRUCTION:
        raise ValueError("writer_source:archived_frame_changed")
    context["repair"]["instruction"] = SOURCE_INSTRUCTION
    context["reply"]["holes"] = {"body": "Python function body as a string, without the def line or common indentation"}
    prompt = json.dumps(context, ensure_ascii=False, indent=1)
    payload = source["payload"]
    payload["messages"][0]["content"] = prompt
    format_holes = payload["format"]["properties"]["holes"]["properties"]
    if set(format_holes) != set(holes):
        raise ValueError("writer_source:response_schema_changed")
    format_holes["body"] = inquiry_schema.string_form(excluded=("",), maximum=inquiry.MAX_SOURCE)
    options, window = model.context_budget("ollama", payload["messages"], payload["options"], writer.OPTIONS["num_ctx"])
    if window is None or not writer.same(options, writer.OPTIONS) or window["num_ctx"] != writer.OPTIONS["num_ctx"]:
        raise ValueError("writer_source:window_changed")
    source["context"] = window
    source["weight"] = contract.call_weight(context)
    return {"ast": typed, "source": source}


def evaluate(frozen, arm, reply, code):
    """Classify a complete envelope, then use the existing deciders at each boundary."""
    if arm not in ARMS:
        raise ValueError("writer_source:unknown_arm")
    if arm == "ast":
        result = writer.evaluate(frozen, reply, code)
        return {**result, "complete_source_reply": None, "conversion": "not_applicable",
                "typed_reply": reply if result["fill"] == "filled" else None}
    result = {**writer.evaluate(frozen, None, code), "parsed_reply": reply is not None,
              "complete_source_reply": False, "conversion": "not_attempted", "typed_reply": None}
    if reply is None:
        return result
    if (not isinstance(reply, dict) or set(reply) != {"holes"} or not isinstance(reply["holes"], dict)
            or set(reply["holes"]) != {"body"} or type(reply["holes"]["body"]) is not str):
        return {**result, "route": "writer_source:reply_shape"}
    body = reply["holes"]["body"]
    if not body.strip() or len(body) > inquiry.MAX_SOURCE:
        return {**result, "route": "writer_source:reply_bounds"}
    converted = inquiry_slots.render(frozen["unit"], writer.TARGET, reply["holes"])
    if converted["status"] != "rendered":
        return {**result, "complete_source_reply": True, "route": converted["code"], "conversion": converted["code"]}
    if converted["local_names"]:
        return {**result, "complete_source_reply": True, "route": "writer_source:local_name_out_of_scope",
                "conversion": "writer_source:local_name_out_of_scope"}
    typed = converted["reply"]
    return {**writer.evaluate(frozen, typed, code), "complete_source_reply": True, "conversion": "typed",
            "typed_reply": typed}


def environment(transfer, helper):
    observed = writer._environment(transfer, helper)
    observed["instruments"][str(Path(__file__).resolve().relative_to(writer.ROOT))] = writer.digest(Path(__file__).read_bytes())
    return observed


def _arm(frozen, out, arm, request, before, transfer, helper):
    with model.temperature_policy(0), helper.capture_wire(out / "wire"):
        entry, reply = contract._sent(model.chat, before["model"]["endpoint"], "ollama",
                                      frozen["wire"]["timeout_seconds"], writer.TARGET, request)
    helper.save(out / "writer-call.json", entry)
    code = "transport" if "transport" in entry else entry.get("fill", "bad_reply:null")
    result = evaluate(frozen, arm, reply, code)
    helper.save(out / "evaluation.json", result)
    event = helper.read(out / "wire/call_0000.json")
    if not writer.same(event["request"], request["payload"]):
        raise ValueError("writer_source:wire_changed")
    checks = result.get("learning", {}).get("checks", [])
    summary = {key: result[key] for key in ("parsed_reply", "complete_source_reply", "conversion", "fill", "route",
                                            "witnesses", "admission", "independent_delivery")}
    return {**summary, "status": "evaluated", "retained_points": [{"call": item["call"], "status": item["status"]}
                                                                  for item in checks],
            "done_reason": (entry.get("telemetry") or {}).get("done_reason"), "wall_seconds": event["wall_seconds"],
            "cost": transfer.wire_metrics(out / "wire")["writer_counters"]}


def _run(frozen, out, pair, state, expected_head, transfer, helper):
    before = environment(transfer, helper)
    historical = frozen["model"]
    if (before["head"] != expected_head or any(not writer.same(before["model"][key], historical[key])
            for key in ("profile_key", "api", "endpoint", "digest"))):
        raise ValueError("writer_source:live_condition_changed")
    helper.save(out / "environment.json", before)
    for arm in ARMS:
        _check_environment(out / arm, before, transfer, helper)
        state["arms"][arm]["status"] = "running"
        helper.save(out / "probe.json", state)
        state["arms"][arm].update(_arm(frozen, out / arm, arm, pair[arm], before, transfer, helper))
        helper.save(out / "probe.json", state)
    _check_environment(out, before, transfer, helper)


def _check_environment(out, before, transfer, helper):
    current = environment(transfer, helper)
    if not writer.same(before, current):
        helper.save(out / "environment-drift.json", current)
        raise ValueError("writer_source:environment_drift")


def execute(out, *, expected_head=None):
    head = writer._head()
    if expected_head is not None and head != expected_head:
        raise ValueError("writer_source:head_changed")
    frozen = writer.inputs()
    out.mkdir(parents=True, exist_ok=False)
    transfer, helper = writer.instruments()
    state = {"format": "uroboros.writer-source-probe/1", "status": "preflight", "scope": __doc__,
             "archive_sha256": writer.ARCHIVE_SHA256, "historical_model_digest": frozen["model"]["digest"],
             "historical_server": frozen["archived_server"], "head": head, "arms": {}, "model_calls_started": 0}
    try:
        pair = requests(frozen, out)
        helper.save(out / "historical-check.json", writer.baseline(frozen))
        for arm, request in pair.items():
            helper.save(out / arm / "planned-request.json", request["payload"])
            state["arms"][arm] = {"request_sha256": request_digest(request["payload"]),
                                  "prompt_bytes": request["context"]["prompt_bytes"], "status": "planned"}
        if expected_head is None:
            state["status"] = "replayed"
        else:
            _run(frozen, out, pair, state, expected_head, transfer, helper)
            state["status"] = "completed"
        return state
    except BaseException as error:
        state.update(status="interrupted", error=type(error).__name__, detail=str(error))
        raise
    finally:
        state["model_calls_started"] = sum(1 for arm in ARMS for _ in (out / arm / "wire").glob("call_*.json"))
        helper.save(out / "probe.json", state)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("replay", "run"):
        action = actions.add_parser(name)
        action.add_argument("--out", type=Path, required=True)
        if name == "run":
            action.add_argument("--expected-head", required=True)
    args = parser.parse_args(argv)
    try:
        result = execute(args.out.resolve(), expected_head=getattr(args, "expected_head", None))
        print(json.dumps({"status": result["status"], "out": str(args.out.resolve())}))
        return 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "refused", "error": type(error).__name__, "detail": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
