"""Run the sealed matched variation via the installed build and its replay seam."""

import argparse
import ast
import contextlib
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
PACK_NAME = os.environ.get("UROBOROS_VARIATION_SET", "first")
PACK, SEAL = {
    "first": (ROOT, "2c06fe3a0fffcf4a96a1e036ec325c49b38d58bafcfd2cab07e98799979357d3"),
    "second": (ROOT / "second", "ac6cd6e9762e4670f31367cb7b089ea5444ec942b5163dc5af7a529d578c160a"),
    "final": (ROOT / "final", "696dd36961eb0044555f73fe92567c57127b559bf0a33b5e38b73d0d6f67c286"),
    "interleave": (ROOT / "interleave", "87be9208ce5b8ccbd95fee7578ca6a322be0bc11bb940bea20716d196cd2c34c"),
}[PACK_NAME]
MODEL = "qwen3.5:4b"
MODEL_DIGEST = "d8b0f5e9760c"
CODE = Path(os.environ.get("UROBOROS_EVALUATION_CODE_ROOT", REPO)).resolve()
SCRIPTS = CODE / "scripts"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def run(script, *args, **kwargs):
    return subprocess.run([sys.executable, "-B", str(SCRIPTS / script), *map(str, args)],
                          cwd=CODE, check=True, capture_output=True, text=True, **kwargs)


def git(*args):
    return subprocess.check_output(["git", "-C", str(CODE), *args], text=True).strip()


def verify(bundle):
    out = run("record_run.py", "verify", bundle)
    assert load(bundle / "record.json")["format"] == "uroboros-run-record-v3"
    return out.stdout


def check_source(revision):
    assert git("rev-parse", "HEAD") == revision
    assert not git("status", "--porcelain", "--untracked-files=no")
    assert not git("ls-files", "--others", "--exclude-standard", "--", "uroboros", "scripts")
    assert Path(sys.executable).parent.resolve() == CODE / ".venv" / "bin"
    import importlib.util
    spec = importlib.util.find_spec("uroboros")
    assert Path(spec.origin).resolve().is_relative_to(CODE / "uroboros")


def model_digest(output):
    for line in output.splitlines():
        fields = line.split()
        if fields and fields[0] == MODEL:
            return fields[1]
    return None


def live_preflight(revision):
    check_source(revision)
    listing = subprocess.check_output(["ollama", "list"], text=True, timeout=10)
    assert model_digest(listing) == MODEL_DIGEST


@contextlib.contextmanager
def serialized_model():
    with (ROOT / "local4b-lane.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def case_doc(cell, metadata, inputs, mode, runid):
    return {
        "run_id": runid, "project_id": "Uroboros", "family_id": metadata["family"],
        "split": metadata["split"], "mode": mode, "entrypoint": "build",
        "inputs": [f"inputs/{name}" for name in sorted(p.name for p in inputs.iterdir())],
        "execution_roots": ["run"], "provenance": "invocation.json",
    }


def attested_role_prefix(cell, live):
    summary = load(live / f"{cell}.json")
    bundle = Path(summary["bundle"])
    verify(bundle)
    assert sha(bundle / "record.json") == summary["record_sha256"]
    native = bundle / "raw" / "run"
    roles = native / "receiver_roles.json"
    if not roles.is_file():
        return [], {"live_record_sha256": summary["record_sha256"]}
    receipt = load(roles)
    prefix = []
    for call in receipt["calls"]:
        request = call.get("request") or {}
        records = (call.get("records") or {}).get("records") or []
        payload = request.get("payload")
        for record in records:
            content = record.get("content")
            telemetry = record.get("telemetry") or {}
            fault = record.get("error") if record.get("admission") == "transport_error" else None
            if not isinstance(payload, dict) or not (isinstance(content, str) or isinstance(fault, str)):
                raise ValueError("A pre-code response has no attestable payload and content or transport error.")
            prefix.append({"operation": call["operation"], "request": payload,
                           "content": content, "telemetry": telemetry, "transport_error": fault})
    return prefix, {"live_record_sha256": summary["record_sha256"],
                    "role_receipt_sha256": sha(roles)}


def replay(cell, metadata, workspace, revision, basis, attestation=None):
    sys.path.insert(0, str(CODE))
    from scripts.replay_corpus_decisions import _run_cli
    from uroboros.harness import model, receiver_constituents

    raw = workspace / "raw"
    raw.mkdir(parents=True)
    inputs = raw / "inputs"
    shutil.copytree(PACK / "public" / cell, inputs)
    trial = PACK / "private" / "trials" / f"{cell}.txt"
    receiver, = ast.parse(trial.read_text()).body
    methods = {node.name: node for node in receiver.body}
    requests = []
    prefix, origin = attestation or ([], None)
    prefix_index = 0
    writer_replied = False
    argv = metadata["cli_args"] + ["--out", str(raw / "run")]
    provenance = {
        "mode": "replay", "revision": revision, "trial_sha256": sha(trial),
        "basis_before": basis, "argv": argv, "policy": "one allowed bodies reply",
        "attested_precode_basis": origin,
    }

    def answer(_endpoint, request, _timeout, _api):
        nonlocal prefix_index, writer_replied
        shape = request.get("format")
        properties = shape.get("properties", {}) if isinstance(shape, dict) else {}
        slots = properties.get("bodies", {}).get("properties", {})
        if prefix_index < len(prefix) and not writer_replied:
            matched = prefix[prefix_index]
            if not slots and request == matched["request"]:
                prefix_index += 1
                content = matched["content"]
                if fault := matched["transport_error"]:
                    requests.append({"request": request, "reply": None, "standing": "attested_precode_transport_error",
                                     "operation": matched["operation"], "error": fault})
                    raise model.TransportError(fault)
                requests.append({"request": request, "reply": content, "standing": "attested_precode_reply",
                                 "operation": matched["operation"]})
                return content, matched["telemetry"]
            requests.append({"request": request, "reply": None, "standing": "precode_wire_mismatch"})
            raise model.TransportError("replay pre-code wire diverged from the attested live payload")
        if not slots or writer_replied:
            requests.append({"request": request, "reply": None, "standing": "withheld"})
            raise model.TransportError("sealed replay cut withholds further propositions")
        writer_replied = True
        payload = {"bodies": {
            name: [receiver_constituents.encode_statement(stmt) for stmt in methods[name].body]
            for name in slots if name in methods
        }}
        reply = json.dumps(payload)
        requests.append({"request": request, "reply": reply, "standing": "prepared_first_reply"})
        return reply, {"done_reason": "stop"}

    with (contextlib.chdir(inputs), (raw / "cli.log").open("w") as log,
          contextlib.redirect_stdout(log), contextlib.redirect_stderr(log)):
        provenance["exit_code"] = _run_cli(argv, answer, PACK / "private")
    provenance["attested_responses_consumed"] = prefix_index
    provenance["attested_responses_available"] = len(prefix)
    provenance["prepared_writer_reply_consumed"] = writer_replied
    write(raw / "invocation.json", provenance)
    write(raw / "replay_transport.json", requests)
    write(raw / "case.json", case_doc(cell, metadata, inputs, "replay", f"{SEAL[:12]}-{revision[:12]}-{'prefix' if origin else 'replay'}-{workspace.name}"))
    bundle = workspace / "bundle"
    run("record_run.py", "pack", raw, "--case", raw / "case.json", "--out", bundle)
    return bundle


def check_capture_basis(invocation, revision):
    required_engines = {
        "Detective": ("1944857628be409f9b33373bb9066827948a831d",
                      "0cf1e619b8c399b3cb882b3723d9d04954b806ef96ffdc9ac70d58d86c19b360"),
        "Wesker": ("c9dcca95c539f8e37ba02e3d2e24288e2092cbe6",
                   "13845c0d6364b7bd3e41dc6e170db5d364c45d8a70e5d34c4c35581df1fb345e"),
    }
    before, after = invocation["basis_before"], invocation["basis_after"]
    assert before["packages"] == after["packages"]
    uroboros = before["packages"]["uroboros"]
    assert uroboros["git_head"] == revision
    assert Path(uroboros["origin"]).resolve() == CODE / "uroboros"
    for engine, (head, python_sha) in required_engines.items():
        observed = before["packages"][engine]
        assert observed["git_head"] == head and observed["python_source_sha256"] == python_sha
    assert before["installed"] == after["installed"]
    assert before["executable_sha256"] == after["executable_sha256"]
    for observed in before, after:
        assert model_digest(observed["ollama_cli_inventory"]["output"]) == MODEL_DIGEST


def run_live(bundle, case, inputs, study, runid):
    command = [
        sys.executable, "-B", str(SCRIPTS / "capture_run.py"), "--study", str(study),
        "--inputs", str(inputs), "--out", str(bundle), "--run-id", runid, "--project-id",
        "Uroboros", "--family-id", case["family"], "--split", case["split"], "--", *case["cli_args"],
    ]
    return subprocess.run(command, cwd=CODE, capture_output=True, text=True)


def resolve_selected(bundle, build, invocation):
    native = Path(invocation["argv"][-1])
    selected = bundle / "raw" / "run" / Path(build["selected"]).relative_to(native)
    assert sha(selected) == build["selected_sha256"]
    return selected


def grade(cell, selected):
    with tempfile.TemporaryDirectory(prefix="sealed-grade-") as stage:
        candidate = Path(stage) / selected.name
        candidate.write_bytes(selected.read_bytes())
        try:
            checked = subprocess.run(
                [sys.executable, "-I", "-B", str(PACK / "private" / "grade.py"), cell, str(candidate)],
                cwd=stage, env={"PATH": "", "PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True,
                text=True, timeout=15,
            )
        except subprocess.TimeoutExpired:
            return {"standing": "grader_timeout", "selected_sha256": sha(selected)}
        assert sha(candidate) == sha(selected)
    if checked.returncode:
        return {"standing": "grader_execution_failure", "stderr": checked.stderr, "exit": checked.returncode}
    try:
        verdict = json.loads(checked.stdout)
    except json.JSONDecodeError:
        return {"standing": "grader_receipt_invalid", "stdout": checked.stdout}
    assert verdict["selected_sha256"] == sha(selected)
    return verdict


def candidate_identity(native, module, trial):
    expected = ast.dump(ast.parse(trial.read_text()))
    result = []
    for path in sorted(native.glob(f"attempt_*/candidate/{module}")):
        actual = ast.dump(ast.parse(path.read_text()))
        result.append({"file": str(path.relative_to(native)), "sha256": sha(path),
                       "matches_prepared_ast": actual == expected})
    return result


def wire_summary(native):
    result = []
    for path in sorted(native.glob("attempt_*/request.json")):
        request = load(path)
        shape = request.get("format") or {}
        props = shape.get("properties", {}) if isinstance(shape, dict) else {}
        result.append({
            "path": str(path.relative_to(native)), "sha256": sha(path),
            "schema_properties": list(props),
            "bodies": list((props.get("bodies") or {}).get("properties", {})),
        })
    return result


def work_receipts(native, build):
    writers = [load(path) for path in sorted(native.glob("attempt_*/decision.json"))]
    rows = [item.get("telemetry") or {} for item in writers]
    return {
        "writer_request_count": len(list(native.glob("attempt_*/request.json"))),
        "writer_observed_reply_count": len(writers),
        "writer_calls_measured": sum("prompt_tokens" in row or "output_tokens" in row for row in rows),
        "writer_prompt_tokens_observed": sum(row.get("prompt_tokens") or 0 for row in rows),
        "writer_output_tokens_observed": sum(row.get("output_tokens") or 0 for row in rows),
        "build_call_records": len(build.get("calls", [])),
    }


def augment_grade(bundle, selected, checker, verdict):
    augmented = bundle.with_name("graded-bundle")
    if augmented.exists():
        verify(augmented)
        held = augmented / "raw" / "independent"
        assert sha(held / checker.name) == sha(checker)
        assert load(held / "grade.json") == verdict
        return {"path": str(augmented), "record_sha256": sha(augmented / "record.json")}
    with tempfile.TemporaryDirectory(prefix="grade-archive-", dir=bundle.parent) as stage:
        raw = Path(stage) / "raw"
        shutil.copytree(bundle / "raw", raw)
        case = load(raw / "case.json")
        (raw / "independent").mkdir()
        checker_name = f"independent/{checker.name}"
        shutil.copyfile(checker, raw / checker_name)
        receipt = "independent/grade.json"
        write(raw / receipt, verdict)
        case["evaluation"] = {
            "checker": checker_name, "receipt": receipt,
            "subjects": {str(selected.relative_to(bundle / "raw")): sha(selected)},
        }
        write(raw / "case.json", case)
        run("record_run.py", "pack", raw, "--case", raw / "case.json", "--out", augmented)
    verify(augmented)
    return {"path": str(augmented), "record_sha256": sha(augmented / "record.json")}


def summarize(mode, cell, bundle, revision, elapsed):
    before = verify(bundle)
    raw = bundle / "raw"
    native = raw / "run"
    invocation = load(raw / "invocation.json")
    build_path = native / "build.json"
    build = load(build_path) if build_path.is_file() else {}
    result = {
        "mode": mode, "cell": cell, "revision": revision, "bundle": str(bundle),
        "record_sha256": sha(bundle / "record.json"), "elapsed_s": round(elapsed, 3),
        "exit_code": invocation.get("exit_code"), "outcome": build.get("outcome"),
        "residuals": build.get("residuals"), "attempts": len(build.get("attempts", [])),
        "compiled_opening": build.get("compiled_opening"),
        "compiled_repairs": build.get("compiled_repairs"),
        "costs": work_receipts(native, build),
        "wire": wire_summary(native),
    }
    if mode in ("replay", "prefix"):
        result["attested_precode_basis"] = invocation["attested_precode_basis"]
        result["attested_responses_consumed"] = invocation["attested_responses_consumed"]
        result["attested_responses_available"] = invocation["attested_responses_available"]
        result["prepared_writer_reply_consumed"] = invocation["prepared_writer_reply_consumed"]
        metadata = load(PACK / "private" / "cells.json")[cell]
        trial = PACK / "private" / "trials" / f"{cell}.txt"
        result["candidates"] = candidate_identity(native, metadata["module"], trial)
    if mode == "live":
        check_capture_basis(invocation, revision)
        if build.get("outcome") == "checked_histories" and invocation.get("exit_code") == 0:
            selected = resolve_selected(bundle, build, invocation)
            opposite = {"a": "b", "b": "a", "d": "e", "e": "d", "f": "g", "g": "f", "h": "i", "i": "h", "j": "k", "k": "j"}.get(cell)
            result.update(selected_sha256=sha(selected), selected=str(selected), grade=grade(cell, selected))
            if opposite:
                result["cross_grade"] = grade(opposite, selected)
            if "passed" in result["grade"]:
                result["graded_bundle"] = augment_grade(bundle, selected, PACK / "private" / "grade.py",
                                                         {"grade": result["grade"], "cross_grade": result.get("cross_grade")})
        else:
            result["grade"] = {"standing": "no_checked_delivery"}
    assert before == verify(bundle)
    return result


def study(path, revision, experiment, **conditions):
    if not path.exists():
        write(path, {
            "format": "uroboros-study/1",
            "operation_types": [experiment], "comparison_axes": ["uroboros_revision"],
            "comparison_group": experiment,
            "conditions": {"uroboros_revision": revision, "ollama_model": MODEL,
                           "ollama_digest": MODEL_DIGEST, "execution_mode": "serial", **conditions},
        })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check-seal", "replay", "live", "prefix"))
    parser.add_argument("--revision")
    args = parser.parse_args()
    assert sha(PACK / "seal.json") == SEAL
    entries = load(PACK / "seal.json")
    assert all(sha(PACK / name) == expected for name, expected in entries.items())
    cells = load(PACK / "private" / "cells.json")
    if args.mode == "check-seal":
        expected = {"a": 12, "b": 9, "c": 12, "d": 10, "e": 7}
        if PACK_NAME != "first":
            expected = {cell: metadata["prepared_passing_count"] for cell, metadata in cells.items()}
        for cell, count in expected.items():
            result = grade(cell, PACK / "private" / "trials" / f"{cell}.txt")
            assert sum(check["passed"] for check in result["checks"]) == count
        print(f"{SEAL} verified; {len(expected)} prepared-source grades matched design")
        return
    check_source(args.revision)
    if args.mode == "live":
        live_preflight(args.revision)
    from importlib.util import spec_from_file_location, module_from_spec
    loader = spec_from_file_location("native_capture", SCRIPTS / "capture_run.py")
    capture = module_from_spec(loader)
    loader.loader.exec_module(capture)
    basis = capture._basis(Path(sys.executable).with_name("uroboros"))
    output = ROOT / "measurements" / args.revision[:12]
    if PACK_NAME != "first":
        output /= PACK_NAME
    output /= args.mode
    output.mkdir(parents=True, exist_ok=True)
    study_path = output / "study.json"
    study(study_path, args.revision, "sealed-receiver-variation", seal_sha256=SEAL)
    lane = serialized_model() if args.mode == "live" else contextlib.nullcontext()
    with lane:
        run_cells(args, cells, basis, output, study_path)


def run_cells(args, cells, basis, output, study_path):
    for cell, metadata in cells.items():
        check_source(args.revision)
        receipt = output / f"{cell}.json"
        if receipt.exists():
            verify(Path(load(receipt)["bundle"]))
            continue
        t0 = time.monotonic()
        workspace = output / f"{cell}-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
        if args.mode in ("replay", "prefix"):
            attestation = attested_role_prefix(cell, output.with_name("live")) if args.mode == "prefix" else None
            bundle = replay(cell, metadata, workspace, args.revision, basis, attestation)
        else:
            workspace.mkdir()
            bundle = workspace / "bundle"
            launch = run_live(bundle, metadata, PACK / "public" / cell, study_path,
                              f"{SEAL[:12]}-{args.revision[:12]}-{workspace.name}")
            (workspace / "capture.log").write_text(launch.stdout + launch.stderr)
        result = summarize(args.mode, cell, bundle, args.revision, time.monotonic() - t0)
        write(receipt, result)
        print(cell, result["outcome"], result["elapsed_s"], flush=True)


if __name__ == "__main__":
    main()
