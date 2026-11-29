"""Replay two recorded receiver-repair situations to the first new model request.

Each case reads only an exact allowlist of recorded inputs (raw/run/brief.json and
raw/run/attempt_NN/{request,decision,reply} up to the cutoff), rebuilds with
uroboros.harness.build under a callback that replays recorded replies inside the
cutoff, captures the first NEW request and raises TimeoutError("STOP") after it.
No model is called. Old KV attempt_05/request.json is opened only AFTER the replay.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

CASES = [
    {"id": "kv", "run": "corpus-20261128-wave3/runs/05-kv-transactions", "cutoff": 4},
    {"id": "job", "run": "corpus-20261128-wave4/runs/job_scheduler-L3", "cutoff": 2},
]
STOP = "STOP"
TRANSPORT_CODE = "interface:transport_unavailable"


def attempt_dir(n):
    return f"raw/run/attempt_{n:02d}"


def allowed(case):
    names = ["raw/run/brief.json"]
    for n in range(1, case["cutoff"] + 1):
        names += [f"{attempt_dir(n)}/{f}" for f in ("request.json", "decision.json", "reply.txt")]
    return names


class Exposed:
    """Opens only exact allowlisted relative paths and records digests."""

    def __init__(self, root, names):
        self.root = root
        self.names = set(names)
        self.digests = {}

    def read(self, name, record=True):
        if name not in self.names:
            raise PermissionError("not allowlisted: " + name)
        data = (self.root / name).read_bytes()
        if record:
            self.digests[name] = hashlib.sha256(data).hexdigest()
        return data

    def json(self, name, record=True):
        return json.loads(self.read(name, record).decode("utf-8"))


def sha(path):
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def load_json(path):
    path = Path(path)
    return json.loads(path.read_bytes().decode("utf-8")) if path.is_file() else None


def props(payload):
    fmt = payload.get("format") if isinstance(payload, dict) else None
    p = fmt.get("properties") if isinstance(fmt, dict) else None
    return set(p) if isinstance(p, dict) else set()


def user_text(payload):
    parts = []
    for m in (payload or {}).get("messages") or []:
        if isinstance(m, dict) and m.get("role") == "user":
            c = m.get("content")
            if isinstance(c, str):
                parts.append(c)
            elif isinstance(c, list):
                parts += [x["text"] for x in c if isinstance(x, dict) and isinstance(x.get("text"), str)]
    return "\n".join(parts)


def in_message(text, value):
    """True when the value appears as raw text or as its JSON encoding."""
    forms = {json.dumps(value, ensure_ascii=False), json.dumps(value, ensure_ascii=False, sort_keys=True)}
    if isinstance(value, str):
        forms.add(value)
    return any(f and f in text for f in forms)


def _relocate_request(payload, run):
    paths = sorted({str(run), str(run.resolve())}, key=len, reverse=True)
    messages = []
    for message in payload["messages"]:
        content = message["content"]
        for path in paths:
            content = content.replace(path + "/", "<run>/")
        messages.append({**message, "content": content})
    return {**payload, "messages": messages}


def replay_case(case, corpus, out):
    from unittest.mock import patch

    from uroboros.harness import build, interface_build

    root = Path(corpus) / case["run"]
    cutoff = case["cutoff"]
    ex = Exposed(root, allowed(case))
    spec = ex.json("raw/run/brief.json")
    recorded = {}
    for n in range(1, cutoff + 1):
        d = attempt_dir(n)
        recorded[n] = {
            "request": ex.json(d + "/request.json"),
            "decision": ex.json(d + "/decision.json"),
            "reply": ex.read(d + "/reply.txt").decode("utf-8"),
        }
    sent = []
    captured = {}

    def chat(endpoint, payload, timeout, api):
        k = len(sent)
        sent.append(payload)
        if k < cutoff:
            dec = recorded[k + 1]["decision"]
            return recorded[k + 1]["reply"], (dec.get("telemetry") or {})
        captured.setdefault("payload", payload)
        raise TimeoutError(STOP)

    dest = Path(out) / case["id"]
    # These archived text replies are bound to the historical protocol.
    with patch.object(interface_build, "run", interface_build.run_archived):
        returned = build.build(spec, str(dest), "qwen3.5-4b", chat=chat, interface_attempts=cutoff + 1)
    new_req = captured.get("payload")
    receipt = returned if isinstance(returned, dict) else {}
    residuals = [r for r in receipt.get("residuals") or [] if isinstance(r, dict)]
    last = residuals[-1] if residuals else {}
    attempts = receipt.get("attempts") or []
    runtime = attempts[cutoff - 1] if len(attempts) >= cutoff and isinstance(attempts[cutoff - 1], dict) else {}
    archived_next = recorded[cutoff]["decision"].get("next_action")
    runtime_next = runtime.get("next_action")

    prefix = {}
    for n in range(1, cutoff + 1):
        prior_run = Path(recorded[n]["decision"]["directory"]).parent
        archived = recorded[n]["request"]
        current = sent[n - 1] if n <= len(sent) else None
        prefix[str(n)] = {
            "exact": current == archived,
            "equal_after_run_path_relocation": current is not None
            and _relocate_request(current, dest) == _relocate_request(archived, prior_run),
        }
    checks = {
        "returned_dict": isinstance(returned, dict),
        "total_calls_cutoff_plus_one": len(sent) == cutoff + 1,
        "new_request_captured": new_req is not None,
        "stop_code_and_detail": last.get("code") == TRANSPORT_CODE and last.get("detail") == STOP,
        "runtime_cutoff_attempt_present": bool(runtime),
        "prefix_requests_match_after_relocation": all(
            match["equal_after_run_path_relocation"] for match in prefix.values()
        ),
        "at_most_one_new_writer": len(attempts) <= cutoff + 1,
    }

    next_rel = f"attempt_{cutoff + 1:02d}/request.json"
    next_digest = sha(dest / next_rel)
    checks["raw_next_request_present"] = next_digest is not None
    cap = (new_req or {}).get("options", {}).get("num_predict")
    report = {
        "case": case["id"],
        "raw_request_path": next_rel,
        "raw_request_sha256": next_digest,
        "stop": "intentional stop: " + STOP,
        "next_action": {"archived": archived_next, "runtime": runtime_next},
        "next_cap": cap,
    }
    summary = {
        "source_id": case["id"],
        "cutoff": cutoff,
        "exposed_sha256": ex.digests,
        "prefix_requests": prefix,
        "calls": len(sent),
        "residual_codes": [r.get("code") for r in residuals],
    }

    if case["id"] == "kv":
        move = runtime.get("repair_move") if isinstance(runtime.get("repair_move"), dict) else {}
        scope = move.get("scope")
        fields = props(new_req)
        checks["archived_next_revise_repeated_source"] = archived_next == "revise_repeated_source"
        checks["runtime_next_construct_scoped_repair"] = runtime_next == "construct_scoped_repair"
        checks["scope_exact_properties"] = isinstance(scope, list) and bool(scope) and fields == set(scope)
        next_baseline = attempts[cutoff].get("baseline") if len(attempts) > cutoff else None
        checks["next_scope_uses_selected_incumbent"] = (
            next_baseline is not None
            and next_baseline == runtime.get("candidate") == move.get("source_sha256")
        )
        report.update(next_scope=scope, source_sha256=next_baseline, warrant=move.get("warrant"))
        # only after the replay: compare with the old attempt_05 request
        old_name = attempt_dir(5) + "/request.json"
        ex.names.add(old_name)
        old_bytes = ex.read(old_name, record=False)
        old = json.loads(old_bytes.decode("utf-8"))
        report["old_attempt_05"] = {
            "sha256": hashlib.sha256(old_bytes).hexdigest(),
            "request_equal_to_new": old == new_req,
            "old_max_tokens": old.get("options", {}).get("num_predict"),
            "old_properties": sorted(props(old)),
        }
    else:
        inquiry = load_json(dest / "receiver_inquiry.json")
        inquiry = inquiry if isinstance(inquiry, dict) else {}
        obs = load_json(dest / "coverage" / "observations.json") or {}
        observer_passed = sorted(r.get("id") for r in obs.get("rows") or []
                                 if isinstance(r, dict) and r.get("status") == "passed")
        contradicted = inquiry.get("contradicted") or []
        inq_checks = inquiry.get("checks")
        text = user_text(new_req)
        pairs = []
        for c in contradicted:
            c = c if isinstance(c, dict) else {}
            step = c.get("step") or {}
            pair = {"id": c.get("id"), "expect": step.get("expect"), "observed": c.get("observed"),
                    "status": c.get("status")}
            pair["in_message"] = (pair["id"] is not None and in_message(text, pair["id"])
                                  and in_message(text, pair["expect"])
                                  and in_message(text, pair["observed"]))
            pairs.append(pair)
        passed_ids = (inquiry.get("passed_ids") or {}).get("after")
        checks.update({
            "archived_next_deliver": archived_next == "deliver",
            "runtime_next_check_open_coverage": runtime_next == "check_open_coverage",
            "inquiry_status_contradicted": inquiry.get("status") == "contradicted",
            "inquiry_next_repair_contradicted_coverage":
                inquiry.get("next_action") == "repair_contradicted_coverage",
            "inquiry_checks_is_list": isinstance(inq_checks, list) and bool(inq_checks),
            "inquiry_passed_ids_match_observer": passed_ids == observer_passed,
            "contradiction_in_user_message": bool(pairs) and all(p["in_message"] for p in pairs),
        })
        report.update(
            inquiry={
                "status": inquiry.get("status"),
                "next_action": inquiry.get("next_action"),
                "source_sha256": inquiry.get("source_sha256"),
                "check_count": len(inq_checks) if isinstance(inq_checks, list) else None,
                "warrants": [check["warrant"] for check in inq_checks] if inq_checks else [],
                "standings": inquiry.get("standings"),
            },
            contradictions=pairs,
        )
    summary["checks"] = checks
    summary["report"] = report
    return summary


def main(argv=None):
    p = argparse.ArgumentParser(description="Replay receiver repair situations to first new request")
    p.add_argument("--corpus", required=True, help="experiments directory")
    p.add_argument("--out", required=True, help="new output directory")
    args = p.parse_args(argv)
    out = Path(args.out)
    if out.exists():
        print("--out must not exist", file=sys.stderr)
        return 2
    out.mkdir(parents=True)
    cases = [replay_case(c, args.corpus, out) for c in CASES]
    dump = {"separators": (",", ":"), "sort_keys": True}
    (out / "replay_summary.json").write_text(json.dumps({"cases": cases}, **dump) + "\n", encoding="utf-8")
    (out / "replay_report.json").write_text(
        json.dumps({"cases": [c["report"] for c in cases]}, **dump) + "\n", encoding="utf-8")
    print(json.dumps({"checks": {c["source_id"]: c["checks"] for c in cases}}, sort_keys=True))
    failed = [k for c in cases for k, v in c["checks"].items() if not v]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
