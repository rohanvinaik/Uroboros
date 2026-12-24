"""Seed one archived failed fill, then let the ordinary line repair it live."""

import argparse
import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from uroboros.harness import contract, line, model


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--target", type=Path, help="Optional clean Git delivery target")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        parser.error("--out must be a fresh path")

    exhibit = Path(__file__).resolve().parent
    metadata = json.loads((exhibit / "run.json").read_bytes())["files"]
    source = exhibit / "confirmed.json"
    history = exhibit / "writer-calls.json"
    fixture_hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (source, history)}
    if any(metadata[name] != sha for name, sha in fixture_hashes.items()):
        raise SystemExit("postcard fixture hash mismatch")

    [archived] = json.loads(history.read_bytes())["round_01"]
    if archived["qualname"] != "sheets" or archived["fill"] != "filled":
        raise SystemExit("recorded writer did not fill sheets")
    slot = json.loads(archived["reply"])["holes"]["result"]
    status, node = contract.ast_from_json(slot, "expr")
    if status != "ok" or not isinstance(node, ast.expr):
        raise SystemExit("recorded result expression could not be read")
    seeded_expression = ast.unparse(node)

    seed_used = False
    forwarded_calls = 0

    def chat(endpoint, payload, timeout_s, api):
        nonlocal seed_used, forwarded_calls
        if seed_used:
            forwarded_calls += 1
            return model.chat(endpoint, payload, timeout_s, api)
        context = json.loads(payload["messages"][0]["content"])
        if (api != "ollama" or context.get("target") != "sheets" or context.get("reply", {}).get("hole") != "result"
                or payload.get("format", {}).get("required") != ["expression"]):
            raise RuntimeError("first request did not offer the archived function's expression")
        seed_used = True
        return json.dumps({"expression": seeded_expression}), {"done_reason": "stop", "api": "archive_seed"}

    result = line.execute_line(source, out, "qwen3.5-4b", "local", 2, contract_writer="Codex",
                               target=args.target.resolve() if args.target else None, chat=chat, source_expressions=True)
    checker_exit = None
    accepted_expression_repair = False
    if result["outcome"] == "done":
        unit = Path(result["admission"]["unit"])
        checked_source = (args.target.resolve() if args.target else unit) / "press.py"
        checker_exit = subprocess.run([sys.executable, "-B", str(exhibit / "check.py"), str(checked_source), "sheets"],
                                      check=False).returncode
        if unit.name != "round_00":
            calls = [json.loads(row) for row in (unit / "calls.jsonl").read_text().splitlines()]
            accepted_expression_repair = any(
                call["fill"] == "filled" and call.get("telemetry", {}).get("api") == "ollama"
                and call.get("source_expression", {}).get("standing") == "witnesses_checked"
                for call in calls
            )
    receipt = {
        "fixture_sha256": fixture_hashes,
        "recorded_round": "round_01",
        "seeded_expression": seeded_expression,
        "seed_used": seed_used,
        "live_forwarded_calls": forwarded_calls,
        "line_outcome": result["outcome"],
        "line_receipt": "line.json",
        "accepted_expression_repair": accepted_expression_repair,
        "checker_exit_code": checker_exit,
    }
    (out / "probe_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt))
    return 0 if seed_used and accepted_expression_repair and checker_exit == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
