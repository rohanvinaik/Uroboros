"""Run the installed CLI with one archived reply substituted only at transport."""
from hashlib import sha256
from pathlib import Path
import json
import os
import runpy
import sys

sys.path.insert(0, str(Path.cwd()))
from scripts.capture_run import _basis, _utc
from uroboros.harness import model

raw = Path(sys.argv[1]).resolve(strict=True)
executable = Path(sys.executable).with_name("uroboros")
reply = raw / "archived-model-reply.txt"
record = raw / "invocation.json"
args = [str(executable), "--model", "qwen3.5-4b", "build", "brief.json", "--interface-attempts", "2", "--out", str(raw / "run")]
case = {
    "run_id": "wire-projection-complete-replay-receiver-plural-repair", "project_id": "Uroboros",
    "family_id": "receiver-plural-return", "split": "development", "mode": "replay", "entrypoint": "build",
    "inputs": ["inputs/brief.json"], "execution_roots": ["run"], "provenance": "invocation.json",
}
(raw / "case.json").write_text(json.dumps(case, indent=2) + "\n")
provenance = {
    "format": "uroboros-frozen-reply-replay/1", "argv": args, "start_utc": _utc(),
    "basis_before": _basis(executable), "archived_reply_sha256": sha256(reply.read_bytes()).hexdigest(),
    "model_network": "no delegating transport; only prerecorded response", "scripted_transport_calls": [],
}

def replay(_endpoint, payload, _timeout, _api):
    calls = provenance["scripted_transport_calls"]
    calls.append({"model": payload["model"], "payload_sha256": sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()})
    if len(calls) != 1:
        raise model.TransportError("Blinded replay exposes only the first archived reply.")
    assert payload["model"] == "qwen3.5:4b"
    return reply.read_text(), {"done_reason": "stop", "replayed": True}

model.chat = replay
os.chdir(raw / "inputs")
sys.argv = args
try:
    runpy.run_path(str(executable), run_name="__main__")
except SystemExit as exc:
    code = exc.code
else:
    code = 0
provenance.update(exit_code=code, end_utc=_utc(), basis_after=_basis(executable))
record.write_text(json.dumps(provenance, indent=2) + "\n")
raise SystemExit(code)
