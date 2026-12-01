"""Freeze and run the 51-case serial supplied-interface sanity check."""

import argparse
from datetime import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from variation import (REPO, ROOT, check_capture_basis, check_source, live_preflight,
                       load, resolve_selected, run_live, sha, study, verify, write,
                       augment_grade, serialized_model, work_receipts)

EXPERIMENTS = REPO / "experiments"
CORPUS = EXPERIMENTS / "corpus-20261128-full-v3-d0973f5"
SOURCE_MANIFEST_SHA256 = "50561e1851820badd72c585fcfb6b3ee72cdd921fe56a036c823d986602ff70a"
COHORT = ROOT / "sanity_cohort.json"
SUPPLEMENT_SEAL = "b99eb904b8f87fa246fc89455e3cb12f7a2ab5a62d623ab390af45bb9917c234"

WAVE1_KEYS = {
    2: "lease-locker", 3: "lease-locker", 4: "ledger-box",
    5: "ledger-box", 6: "coupled-ledger", 12: "type-guard",
}
OTHER_WAVES = {
    "wave5": "wave5.py", "wave6-freaky": "wave6.py", "wave7-archetypes": "wave7.py",
    "wave8-logic-sets": "wave8.py",
}

# Run the original driver with its original import context, while placing
# the installed build's exact selected bytes in an independent grading workspace.
MAP_DRIVER = """
import importlib.util, json, pathlib, sys
driver, key, candidate = sys.argv[1:]
spec = importlib.util.spec_from_file_location("original_grader", driver)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print(json.dumps(mod.GRADERS[key](pathlib.Path(candidate))))
"""


def module(path):
    spec = importlib.util.spec_from_file_location("original_grader", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    return target


def args_value(args, flag):
    return args[args.index(flag) + 1]


def grader_descriptor(case):
    wave = case["prior_wave"]
    name = Path(case["prior_bundle"]).name
    folder = EXPERIMENTS / f"corpus-20261128-{wave}"
    if wave == "wave1":
        path = EXPERIMENTS / "corpus-20261127" / "heldout" / "graders.py"
        kind, key = "mapping", WAVE1_KEYS[case["index"]]
    elif wave in ("wave2", "wave3"):
        path = folder / "heldout" / "graders.py"
        kind, key = "mapping", name
    elif wave == "wave4":
        path = folder / "grade_wave4.py"
        kind, key = "wave4", name
    else:
        path = folder / OTHER_WAVES[wave]
        kind, key = "script", name
    return {"path": str(path.relative_to(REPO)), "sha256": sha(path), "kind": kind, "key": key}


def tree(folder):
    return {str(path.relative_to(folder)): sha(path)
            for path in sorted(folder.rglob("*")) if path.is_file()}


def freeze():
    source = CORPUS / "manifest.json"
    assert sha(source) == SOURCE_MANIFEST_SHA256
    first_70 = load(source)["cases"][:70]
    assert [c["index"] for c in first_70] == list(range(1, 71))
    cases = []
    for case in first_70:
        if "--interface" not in case["cli_args"]:
            continue
        descriptor = grader_descriptor(case)
        input_dir = REPO / case["inputs_dir"]
        baseline = CORPUS / "runs" / case["slug"]
        baseline_record = load(baseline / "record.json")
        prior_args = load(baseline / "raw" / "invocation.json")["argv"]
        original_files = tree(input_dir)
        assert prior_args[1:-2] == case["cli_args"]
        assert tree(baseline / "raw" / "inputs") == original_files
        cases.append({"index": case["index"], "slug": case["slug"], "family": case["family_id"],
                      "split": case["split"], "cli_args": case["cli_args"], "inputs": case["inputs_dir"],
                      "input_sha256": original_files, "grader": descriptor,
                      "archived_run_id": baseline_record["case"]["run_id"],
                      "archived_record_sha256": sha(baseline / "record.json")})
    assert len(cases) == 51
    return {"source_manifest_sha256": SOURCE_MANIFEST_SHA256, "cases": cases}


def verify_grader_mapping(cases):
    import ast

    modules = {}
    for case in cases:
        descriptor = case["grader"]
        path, key = REPO / descriptor["path"], descriptor["key"]
        if descriptor["kind"] == "wave4":
            if path not in modules:
                # The original wave 4 module calls mkdir at import time.
                # Load just the two literal script tables for read-only inspection.
                tables = ast.parse(path.read_text()).body
                modules[path] = {stmt.targets[0].id: ast.literal_eval(stmt.value)
                                 for stmt in tables if isinstance(stmt, ast.Assign)
                                 and isinstance(stmt.targets[0], ast.Name)
                                 and stmt.targets[0].id in {"DOC_SCRIPTS", "JOB_SCRIPTS"}}
            family, level = key.split("-")
            table = modules[path]["DOC_SCRIPTS" if family == "doc_store" else "JOB_SCRIPTS"]
            if level not in table:
                assert key == "doc_store-L4"
                case["grader"]["standing"] = "original_grader_unavailable"
            else:
                case["grader"]["script_sha256"] = hashlib.sha256(table[level].encode()).hexdigest()
        else:
            if path not in modules:
                modules[path] = module(path)
            original = modules[path]
            if descriptor["kind"] == "mapping":
                assert callable(original.GRADERS[key])
            else:
                spec, = (value for value in original.SPECS if value["slug"] == key)
                assert spec["base_file"] == args_value(case["cli_args"], "--interface")
                assert spec["impl_file"] == args_value(case["cli_args"], "--path")
                case["grader"]["script_sha256"] = hashlib.sha256(spec["grader"].encode()).hexdigest()


def grader_supplement(case, selected, inputs):
    seal = ROOT / "supplement_41.json"
    checker = ROOT / "supplement_41.py"
    assert sha(seal) == SUPPLEMENT_SEAL
    stamp = load(seal)
    assert case["index"] == stamp["index"] == 41
    assert sha(COHORT) == stamp["original_cohort_sha256"]
    assert sha(inputs / "brief.txt") == stamp["public_brief_sha256"]
    assert sha(checker) == stamp["grader_sha256"]
    with TemporaryDirectory(prefix="supplemental-docstore-grade-") as stage:
        folder = Path(stage)
        interface = args_value(case["cli_args"], "--interface")
        (folder / interface).write_bytes((inputs / interface).read_bytes())
        (folder / selected.name).write_bytes(selected.read_bytes())
        try:
            checked = subprocess.run([sys.executable, "-I", "-B", str(checker)], cwd=folder,
                                     capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            return {"standing": "supplemental_grader_timeout"}
    if checked.returncode:
        return {"standing": "supplemental_grader_execution_failure", "stderr": checked.stderr}
    grade = json.loads(checked.stdout)
    assert grade["subjects"][selected.name] == sha(selected)
    return {"standing": "graded_supplemental", "checker_sha256": sha(checker), "verdict": grade}


def evaluate(case, selected, inputs):
    descriptor = case["grader"]
    path, key = REPO / descriptor["path"], descriptor["key"]
    assert sha(path) == descriptor["sha256"]
    if descriptor.get("standing"):
        return {"standing": descriptor["standing"]}
    with TemporaryDirectory(prefix="matched-sanity-grade-") as folder:
        work = Path(folder)
        selected_copy = work / selected.name
        selected_copy.write_bytes(selected.read_bytes())
        if descriptor["kind"] == "mapping":
            command = [sys.executable, "-I", "-B", "-c", MAP_DRIVER, str(path), key, str(selected_copy)]
        else:
            original = module(path)
            interface = args_value(case["cli_args"], "--interface")
            public = case["grader"]["key"]
            if descriptor["kind"] == "wave4":
                family, level = public.split("-")
                script = (original.DOC_SCRIPTS if family == "doc_store" else original.JOB_SCRIPTS)[level]
            else:
                spec, = (value for value in original.SPECS if value["slug"] == key)
                script = spec["grader"]
            assert descriptor["script_sha256"] == hashlib.sha256(script.encode()).hexdigest()
            (work / interface).write_bytes((inputs / interface).read_bytes())
            prefix = f"import sys\nsys.path.insert(0, {str(work)!r})\n"
            command = [sys.executable, "-I", "-B", "-c", prefix + script]
        try:
            checked = subprocess.run(command, cwd=work, env={"PATH": "", "PYTHONDONTWRITEBYTECODE": "1"},
                                     capture_output=True, text=True, timeout=30)
            assert sha(selected_copy) == sha(selected)
        except subprocess.TimeoutExpired:
            return {"standing": "grader_timeout"}
        if checked.returncode:
            return {"standing": "grader_execution_failure", "exit": checked.returncode,
                    "stderr": checked.stderr, "stdout": checked.stdout}
        grade = json.loads(checked.stdout)
        subject = sha(selected)
        assert grade.get("subjects", {selected.name: subject})[selected.name] == subject
    return {"standing": "graded", "selected_sha256": subject, "verdict": grade}


def capture_tree_sha256(raw):
    return hashlib.sha256(json.dumps(tree(raw), sort_keys=True).encode()).hexdigest()


def completed_capture(output, slug, study_path):
    for workspace in sorted(output.glob(f"{slug}-*"), reverse=True):
        for raw in (workspace / "bundle/raw", workspace / "bundle.capture"):
            invocation_path = raw / "invocation.json"
            if not invocation_path.is_file():
                continue
            invocation = load(invocation_path)
            if invocation["status"] == "exited" and sha(raw / "study.json") == sha(study_path):
                duration = datetime.fromisoformat(invocation["end_utc"]) - datetime.fromisoformat(invocation["start_utc"])
                return workspace / "bundle", round(duration.total_seconds(), 3)
    return None


def measure_unpackable(case, bundle, elapsed, revision, verify_failure):
    raw = bundle.with_name("bundle.capture")
    inv = load(raw / "invocation.json")
    assert inv["status"] == "exited"
    check_capture_basis(inv, revision)
    assert tree(raw / "inputs") == case["input_sha256"]
    log_path = bundle.parent / "capture.log"
    log = log_path.read_text()
    build = load(raw / "run/build.json") if (raw / "run/build.json").is_file() else {}
    fault = {
        "standing": "native_captured_v3_refused",
        "recorder_output": log,
        "verifier_output": verify_failure.stderr,
        "raw_tree_sha256": capture_tree_sha256(raw),
        "capture_log_sha256": sha(log_path),
        "invocation_sha256": sha(raw / "invocation.json"),
        "native_build_sha256": sha(raw / "run/build.json") if build else None,
    }
    row = {
        "index": case["index"], "family": case["family"], "bundle": str(raw),
        "elapsed_s": elapsed, "exit_code": inv["exit_code"], "outcome": build.get("outcome"),
        "record_sha256": None, "residuals": build.get("residuals"), "original_grader": case["grader"],
        "attempts": len(build.get("attempts", [])), "capture_fault": fault,
        "grade": {"standing": "no_checked_delivery"}, "costs": work_receipts(raw / "run", build),
    }
    if inv["exit_code"] == 0 and build.get("outcome") == "checked_histories":
        source = raw / "run" / Path(build["selected"]).relative_to(Path(inv["argv"][-1]))
        assert sha(source) == build["selected_sha256"]
        row.update(selected=str(source), selected_sha256=sha(source), grade=evaluate(case, source, raw / "inputs"))
        if case["index"] == 41:
            row["supplemental_grade"] = grader_supplement(case, source, raw / "inputs")
    assert capture_tree_sha256(raw) == fault["raw_tree_sha256"]
    return row


def first_result(case, output, revision, study_path):
    check_source(revision)
    slug = case["slug"]
    receipt = output / f"{slug}.json"
    if receipt.exists():
        row = load(receipt)
        if fault := row.get("capture_fault"):
            assert capture_tree_sha256(Path(row["bundle"])) == fault["raw_tree_sha256"]
        else:
            verify(Path(row["bundle"]))
        return row
    inputs = REPO / case["inputs"]
    assert tree(inputs) == case["input_sha256"]
    prior = completed_capture(output, slug, study_path)
    if prior is not None:
        bundle, elapsed = prior
    else:
        workspace = output / f"{slug}-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
        workspace.mkdir()
        bundle = workspace / "bundle"
        start = time.monotonic()
        capture = run_live(bundle, case, inputs, study_path, f"sanity51-{revision[:12]}-{workspace.name}")
        (workspace / "capture.log").write_text(capture.stdout + capture.stderr)
        elapsed = round(time.monotonic() - start, 3)
    try:
        before = verify(bundle)
    except subprocess.CalledProcessError as refusal:
        row = measure_unpackable(case, bundle, elapsed, revision, refusal)
        write(receipt, row)
        print(f"{case['index']:02}: retained native capture with original v3 recorder refusal", flush=True)
        return row
    raw = bundle / "raw"
    invocation = load(raw / "invocation.json")
    check_capture_basis(invocation, revision)
    assert tree(raw / "inputs") == case["input_sha256"]
    build_path = raw / "run" / "build.json"
    build = load(build_path) if build_path.is_file() else {}
    row = {"index": case["index"], "family": case["family"], "bundle": str(bundle),
           "elapsed_s": elapsed, "exit_code": invocation["exit_code"], "outcome": build.get("outcome"),
           "record_sha256": sha(bundle / "record.json"), "residuals": build.get("residuals"),
           "original_grader": case["grader"], "attempts": len(build.get("attempts", [])),
           "grade": {"standing": "no_checked_delivery"}, "costs": work_receipts(raw / "run", build)}
    if row["exit_code"] == 0 and row["outcome"] == "checked_histories":
        selected = resolve_selected(bundle, build, invocation)
        row.update(selected=str(selected), selected_sha256=sha(selected))
        row["grade"] = evaluate(case, selected, raw / "inputs")
        if case["index"] == 41:
            row["supplemental_grade"] = grader_supplement(case, selected, raw / "inputs")
            if row["supplemental_grade"]["standing"] == "graded_supplemental":
                row["graded_bundle"] = augment_grade(bundle, selected, ROOT / "supplement_41.py",
                                                     row["supplemental_grade"])
        elif row["grade"]["standing"] == "graded":
            row["graded_bundle"] = augment_grade(bundle, selected, REPO / case["grader"]["path"], row["grade"])
    assert before == verify(bundle)
    write(receipt, row)
    return row


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("mode", choices=("freeze", "archived-grader-check", "live"))
    args.add_argument("--revision")
    args.add_argument("--pause-file", type=Path, help="exit after a verified whole case while this file exists")
    options = args.parse_args()
    computed = freeze()
    verify_grader_mapping(computed["cases"])
    if options.mode == "freeze":
        if COHORT.exists():
            assert load(COHORT) == computed
        else:
            write(COHORT, computed)
        print(f"{sha(COHORT)} {len(computed['cases'])} cases and "
              f"{sum(not c['grader'].get('standing') for c in computed['cases'])} original graders")
        return
    assert load(COHORT) == computed
    if options.mode == "archived-grader-check":
        count, passed = 0, 0
        for case in computed["cases"]:
            bundle = CORPUS / "runs" / case["slug"]
            invocation = load(bundle / "raw" / "invocation.json")
            build_path = bundle / "raw" / "run" / "build.json"
            build = load(build_path) if build_path.is_file() else {}
            if invocation["exit_code"] == 0 and build.get("outcome") == "checked_histories":
                candidate = resolve_selected(bundle, build, invocation)
                result = evaluate(case, candidate, bundle / "raw" / "inputs")
                count += 1
                passed += result.get("verdict", {}).get("passed", False)
        print(f"Historical exact-source grader smoke check {passed}/{count}")
        return
    live_preflight(options.revision)
    output = ROOT / "measurements" / options.revision[:12] / "sanity51"
    output.mkdir(parents=True, exist_ok=True)
    study_path = output / "study.json"
    study(study_path, options.revision, "matched-receiver-sanity51", matched_cohort_sha256=sha(COHORT))
    with serialized_model():
        for case in computed["cases"]:
            fresh = not (output / f"{case['slug']}.json").is_file()
            row = first_result(case, output, options.revision, study_path)
            print(f"{row['index']:02}: {row['outcome']} {row['grade']['standing']} "
                  f"{row['grade'].get('verdict', {}).get('passed')} {row['elapsed_s']}s", flush=True)
            if fresh and options.pause_file is not None and options.pause_file.is_file():
                print(f"Paused after complete verified case {row['index']:02}.", flush=True)
                return


if __name__ == "__main__":
    main()
