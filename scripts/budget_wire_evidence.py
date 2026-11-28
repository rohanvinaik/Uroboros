"""Offline wire evidence for the production reply-budget policy: no model, no network, no file written.

``budget_wire_evidence.py --contract CONTRACT.json --function QUALNAME [--manifest MANIFEST.json]`` builds the
production write request for one unwritten function of an archived contract, twice: under the 4B profile as a
caller-frozen experiment would hold it (the profile's own record without its output-headroom policy, the old
behaviour) and under the production profile. Each is then sent through the real length-retry path with a scripted
wire that reports one length stop, so the printed JSON is the exact options, reply allowance receipt, transport
deadline and retry request the production line would send. The local seats (the shared ``ask`` seat and the
judgment seat) are planned under the production profile. The input's identity is its SHA-256 and, when given, the
manifest's own attribution block, copied unchanged. A scripted length stop is a wire fixture, not a model result.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from uroboros.harness import contract, daemon, local_calls, run
from uroboros.harness.cassette import find_cassette

KEY = contract.LINE_MODEL
FORM = {"type": "object", "properties": {"decision": {"enum": ["yes", "no"]}}, "required": ["decision"], "additionalProperties": False}
# The length stop the scripted wire reports: a fixture standing for "the first reply used its whole allowance".
LENGTH_STOP_MS = 100_000


def _decision(unit: dict, qualname: str, record: dict) -> dict:
    request = contract.call_payload(unit, qualname, record, "ollama")
    if isinstance(request, str):
        return {"refused": request}
    sent: list = []

    def send(_endpoint, payload, timeout_s, _api):
        sent.append({"num_predict": payload["options"]["num_predict"], "timeout_s": timeout_s})
        if len(sent) == 1:
            return '{"holes":{"body":[', {"done_reason": "length", "output_tokens": payload["options"]["num_predict"], "total_ms": LENGTH_STOP_MS}
        return "{}", {"done_reason": "stop", "output_tokens": 1}

    timeout = record.get("timeout_s") or contract._DEFAULT_TIMEOUT_S
    entries, _reply, code = contract._ask(send, "scripted", "ollama", timeout, unit, qualname, record, None, request)
    return {
        "initial": {
            "options": request["payload"]["options"],
            "write_budget": request["write_budget"],
            "timeout_seconds": request.get("timeout_seconds"),
            "transport_deadline": request.get("transport_deadline"),
            "context": request.get("context"),
        },
        "ordinary_retry_after_reported_length_stop": {
            "calls": sent,
            "retry_write_budget": entries[1]["write_budget"] if len(entries) > 1 else None,
            "retry_transport_deadline": entries[1].get("transport_deadline") if len(entries) > 1 else None,
            "code": code,
        },
    }


def _judge(record: dict) -> dict:
    seat = daemon._seat(find_cassette("daemon-judge"), record)
    planned = run.plan(seat, {"record": "x"}, {"answers": FORM})
    return {"num_predict": planned["payload"]["options"]["num_predict"], "reply_allowance": planned.get("reply_allowance"),
            "timeout_s": planned.get("timeout_s", seat.timeout_s)}


def _ask(model_key: str) -> dict:
    """The shared local seat (inquiry, framing, review, confirmation, taste, project), through its public entry."""
    sent: list = []

    def chat(_endpoint, payload, timeout_s, _api):
        sent.append({"num_predict": payload["options"]["num_predict"], "timeout_s": timeout_s})
        return json.dumps({"answer": {"decision": "yes"}}), {"done_reason": "stop", "output_tokens": 1}

    result = local_calls.ask(model_key, "Compare the supplied intent.", FORM, "budget-wire-evidence", chat=chat)
    return {**sent[0], "outcome": result["outcome"], "reply_allowance": result["request"].get("reply_allowance")}


def evidence(contract_path: Path, function: str, manifest: Path | None) -> dict:
    raw = contract_path.read_bytes()
    unit = json.loads(raw)
    production = contract.MODELS[KEY]
    frozen = {key: value for key, value in production.items() if key != "output_headroom"}
    out: dict = {
        "format": "uroboros.budget-wire-evidence/1",
        "standing": "offline wire plan under a scripted length stop; no model was reached",
        "input": {"contract": str(contract_path), "contract_sha256": hashlib.sha256(raw).hexdigest(), "function": function},
        "profile": {"model": KEY, "output_headroom": production.get("output_headroom"), "options": production["options"],
                    "timeout_s": production["timeout_s"], "context_limit": production["context_limit"]},
        "historic_profile": _decision(unit, function, frozen),
        "production_profile": _decision(unit, function, production),
        "seats": {"ask": _ask(KEY), "judge": {"historic": _judge(frozen), "production": _judge(production)}},
    }
    if manifest is not None:
        held = json.loads(manifest.read_text())
        out["input"]["attribution"] = {key: held.get(key) for key in ("format", "authoring", "preparation_sha256", "confirmation")}
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--function", required=True)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args(argv)
    json.dump(evidence(args.contract, args.function, args.manifest), sys.stdout, indent=1, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
