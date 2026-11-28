"""Matched single-decision writer probe on construction-03 field_lengths call 0004.

replay --out DIR builds both production requests, verifies the entire record
payload against the archive, and reobserves its two contradictions, offline.
run --out FRESH_DIR --expected-head SHA repeats that preflight and sends exactly
one request per arm, record first. Both use the archived model digest, temperature
zero, a 131072-token window and a 2048-token reply limit. No retry or feedback
crosses arms. The order is fixed, so timings can include residency/cache effects.
Each arm retains the actual transport request, response, wall time and reported
counters. A valid fresh fill is judged with the archived ledger and current
production observer. Admission and independent delivery are outside this probe.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

from uroboros.harness import budget, contract, learning, model, repair, writer_repair

PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parents[1]
ARCHIVE = PACKAGE / "results/local4b-construction-03/evidence.tar.gz"
ARCHIVE_SHA256 = "a85f188374cb60207fbdc887211c979b1fdf5b8aa721a3c69dcfecf1dd8b28db"
RECIPIENT = "campaign/recipients/17-field_lengths-relevant/"
ROUND = RECIPIENT + "project/attempt_00/round_01/"
KEY = "qwen3.5-4b"
TARGET = "field_lengths"
OPTIONS = {"num_ctx": 131072, "num_predict": 2048, "temperature": 0}
ARMS = ("record", "compact")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def same(left, right):
    return repair.candidate_key(left) == repair.candidate_key(right)


def instruments():
    # The historical helper inserts the current sibling checkouts in sys.path.
    # Restore this run's pinned import order after loading its transport recorder.
    from importlib.util import module_from_spec, spec_from_file_location

    spec = spec_from_file_location("writer_transfer", PACKAGE / "run_transfer.py")
    module = module_from_spec(spec)
    previous = sys.path.copy()
    try:
        spec.loader.exec_module(module)
        helper = module.instruments()[0]
    finally:
        sys.path[:] = previous
    return module, helper


def inputs():
    data = ARCHIVE.read_bytes()
    if digest(data) != ARCHIVE_SHA256:
        raise ValueError("writer_probe:archive_changed")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        def read(name):
            return json.load(archive.extractfile(name))

        wire = read(RECIPIENT + "process/wire/call_0004.json")
        unit = read(ROUND + "contract.json")
        memory = learning.validate(read(ROUND + "learning-memory.json"))
        condition = read("campaign/environment/recipient-17.before.json")
    context = json.loads(wire["request"]["messages"][0]["content"])
    if context["target"] != TARGET or not same(wire["request"]["options"], OPTIONS):
        raise ValueError("writer_probe:archived_decision_changed")
    full = {**context["repair"], "learning": context["learning"]}
    return {"wire": wire, "unit": unit, "memory": memory, "repair": full, "model": condition["model"],
            "archived_server": condition["server"]}


def projected(request, original):
    """The rebuilt request at the archived revision's own field set (the frozen request this probe pins).

    Current production adds ``function.writer_intent`` to a call's context; the archived call 0004 has none. Only that
    one field, and only when the archived context lacks it, is projected out; every other byte is still compared exactly
    by ``requests``. This is the historical request, not the current production one: the field is recorded here."""
    message = request["payload"]["messages"][0]
    context = json.loads(message["content"])
    archived = json.loads(original["messages"][0]["content"])
    if "writer_intent" not in context["function"] or "writer_intent" in archived["function"]:
        return request
    context["function"].pop("writer_intent")
    content = json.dumps(context, ensure_ascii=False, indent=1)
    payload = {**request["payload"], "messages": [{**message, "content": content}, *request["payload"]["messages"][1:]]}
    window = {**request["context"], "prompt_bytes": len(content.encode("utf-8"))}
    return {**request, "payload": payload, "context": window, "projected_absent_fields": ["function.writer_intent"]}


def requests(frozen, out):
    """Build from the unchanged canonical repair; only the displayed repair may differ."""
    unit, full, original = frozen["unit"], frozen["repair"], frozen["wire"]["request"]
    # The probe pins its reply allowance (OPTIONS: 2048 in a 131072 window): a profile's output-headroom policy would
    # scale that explicit budget, so the frozen record is the profile without it.
    profile = {key: value for key, value in contract.MODELS[KEY].items() if key != "output_headroom"}
    fixed = {**profile, "options": {**profile["options"], **OPTIONS}, "context_limit": OPTIONS["num_ctx"],
             "write_calibration": budget.profile_calibration(KEY, profile)}
    brief = writer_repair.capture(out, full, contract._find(unit, TARGET)[0]["ast_template"]["holes"])
    with model.temperature_policy(0):
        prepared = {arm: contract.call_payload(unit, TARGET, fixed, "ollama", full, writer_brief=brief if arm == "compact" else None)
                    for arm in ARMS}
    prepared = {arm: projected(request, original) for arm, request in prepared.items()}
    record, compact = (prepared[arm]["payload"] for arm in ARMS)
    context = json.loads(original["messages"][0]["content"])
    shown = json.loads(compact["messages"][0]["content"])
    if (not same(record, original) or not same(compact, {**original, "messages": compact["messages"]})
            or not same(shown, {**context, "repair": brief}) or not same(brief["witnesses"], full["witnesses"])
            or len(compact["messages"]) != 1 or compact["messages"][0]["role"] != original["messages"][0]["role"]):
        raise ValueError("writer_probe:unmatched_requests")
    return prepared


def baseline(frozen):
    """Reproduce the exact two original observation/expected/clause comparisons."""
    full = frozen["repair"]
    [candidate] = full["rejected"]
    checked = learning.check(frozen["memory"], frozen["unit"], TARGET, candidate)
    # The ledger at the writer includes the newly harvested empty-input point.
    # Project the original two witness comparisons here and retain all fresh checks.
    originally_shown = {witness["call"] for witness in full["witnesses"]}
    witnesses = [{"call": row["call"], "observed": row["record"]["observed"],
                  "expected": row["judgment"]["expected"], "clause": row["judgment"]["clause"]}
                 for row in checked["checks"] if row["status"] == "contradicts" and row["call"] in originally_shown]
    if len(witnesses) != 2 or not same(witnesses, full["witnesses"]):
        raise ValueError("writer_probe:archived_contradictions_unreproduced")
    return checked


def evaluate(frozen, reply, code):
    """Use the ordinary repeat, fill and learning deciders; preserve unavailable judgments."""
    full = frozen["repair"]
    result = {"parsed_reply": reply is not None, "fill": "not_attempted", "route": code,
              "witnesses": [{"call": row["call"], "status": "not_observed"} for row in full["witnesses"]],
              "admission": "unmeasured", "independent_delivery": "unmeasured"}
    if reply is None:
        return result
    if any(same(reply, old) for old in full["rejected"]):
        return {**result, "route": "bad_reply:repeated"}
    status, _ = contract.fill(frozen["unit"], TARGET, reply)
    result.update(fill=status, route=status)
    if status != "filled":
        return result
    checked = learning.check(frozen["memory"], frozen["unit"], TARGET, reply)
    current = {row["call"]: row for row in checked["checks"]}
    for row in result["witnesses"]:
        if row["call"] in current:
            fresh = current[row["call"]]
            row.update(status=fresh["status"], observed=fresh["record"], judgment=fresh["judgment"])
    result.update(learning=checked, route="learning:contradicts" if checked["status"] == "contradicts" else "filled")
    return result


def _head():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def _environment(transfer, helper):
    served = helper.model_snapshot()
    with urllib.request.urlopen(served["endpoint"] + "/api/version", timeout=10) as response:
        server = json.load(response)
    if not isinstance(server, dict) or not server.get("version"):
        raise ValueError("writer_probe:server_version_missing")
    if not isinstance(server["version"], str):
        raise TypeError("writer_probe:server_version_invalid")
    package = Path(contract.__file__).resolve().parents[1]
    files = {str(p.relative_to(package)): digest(p.read_bytes()) for p in sorted(package.rglob("*"))
             if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}
    return {"head": _head(), "model": served, "server": server, "runtime": helper.runtime_snapshot(),
            "engines": transfer._current_engines(), "implementation": files,
            "instruments": {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in
                            (Path(__file__).resolve(), PACKAGE / "run_transfer.py", helper.SCRIPT)}}


def execute(out, *, expected_head=None):
    """A missing expected_head selects the offline replay; only run accepts a live HEAD."""
    if expected_head is not None and expected_head != _head():
        raise ValueError("writer_probe:head_changed")
    frozen = inputs()
    out.mkdir(parents=True, exist_ok=False)
    transfer, helper = instruments()
    state = {"format": "uroboros.writer-probe/1", "status": "preflight", "scope": __doc__,
             "archive_sha256": ARCHIVE_SHA256, "historical_model_digest": frozen["model"]["digest"],
             "historical_server": frozen["archived_server"], "head": _head(), "arms": {}, "model_calls_started": 0}
    try:
        pair = requests(frozen, out)
        helper.save(out / "historical-check.json", baseline(frozen))
        for arm, request in pair.items():
            helper.save(out / arm / "planned-request.json", request["payload"])
            state["arms"][arm] = {"request_sha256": digest(repair.candidate_key(request["payload"]).encode()),
                                  "prompt_bytes": request["context"]["prompt_bytes"], "status": "planned",
                                  "projected_absent_fields": request.get("projected_absent_fields", [])}
        if expected_head is None:
            state["status"] = "replayed"
            return state
        before = _environment(transfer, helper)
        historical = frozen["model"]
        if (before["head"] != expected_head or any(not same(before["model"][k], historical[k])
                for k in ("profile_key", "api", "endpoint", "digest"))):
            raise ValueError("writer_probe:live_condition_changed")
        helper.save(out / "environment.json", before)
        for arm in ARMS:
            current = _environment(transfer, helper)
            if not same(before, current):
                helper.save(out / arm / "environment-drift.json", current)
                raise ValueError("writer_probe:environment_drift")
            row = state["arms"][arm]
            row["status"] = "running"
            helper.save(out / "probe.json", state)
            with model.temperature_policy(0), helper.capture_wire(out / arm / "wire"):
                entry, reply = contract._sent(model.chat, before["model"]["endpoint"], "ollama",
                    frozen["wire"]["timeout_seconds"], TARGET, pair[arm])
            helper.save(out / arm / "writer-call.json", entry)
            code = "transport" if "transport" in entry else entry.get("fill", "")
            if reply is None and not code:
                code = "bad_reply:null"
            scoring = evaluate(frozen, reply, code)
            helper.save(out / arm / "evaluation.json", scoring)
            event = helper.read(out / arm / "wire/call_0000.json")
            state["model_calls_started"] += 1
            row.update(status="evaluated", parsed_reply=scoring["parsed_reply"], fill=scoring["fill"],
                       route=scoring["route"], done_reason=(entry.get("telemetry") or {}).get("done_reason"),
                       witnesses=scoring["witnesses"], wall_seconds=event["wall_seconds"],
                       cost=transfer.wire_metrics(out / arm / "wire")["writer_counters"])
            helper.save(out / "probe.json", state)
        final = _environment(transfer, helper)
        if not same(before, final):
            helper.save(out / "final-environment-drift.json", final)
            raise ValueError("writer_probe:environment_drift")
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
