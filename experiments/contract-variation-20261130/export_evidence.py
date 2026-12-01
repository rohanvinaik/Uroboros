"""Extract the decisive receipts without copying complete run trees."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from variation import REPO, ROOT, load, sha, write
from sanity import COHORT

PUBLICATION = REPO / "experiments" / "contract-variation-20261130"
NATIVE_LEAVES = {
    "invocation.json", "replay_transport.json", "run/build.json",
    "run/receiver_norms.json", "run/receiver_roles.json", "run/receiver_construction.json",
    "run/receiver_contract.json", "run/receiver_semantic.json", "run/receiver_coverage.json",
    "run/receiver_semantic_authoring.json", "run/receiver_coverage_checked.json",
    "run/receiver_inquiry.json", "run/semantic_baseline.json", "run/semantic_remaining.json",
    "run/semantic_synthesis.json", "run/coverage/observations.json", "run/baseline/observations.json",
}
ATTEMPT = re.compile(r"^run/attempt_(\d+)/")
NATIVE_CHECK = re.compile(r"^run/(?:semantic_question_\d+\.json|compiled_(?:opening|repair[^/]*)/(?:decision|observations)\.json)$")


def evidence_members(record, raw, summary):
    files = record["artifacts"]
    keep = set(files).intersection(NATIVE_LEAVES)
    keep.update(name for name in files if NATIVE_CHECK.fullmatch(name))
    native = raw / "run"
    build_file = native / "build.json"
    if build_file.is_file():
        build = load(build_file)
        for repair in [*(build.get("compiled_repairs") or ()), *(build.get("compiled_phases") or ())]:
            if directory := repair.get("directory"):
                prefix = "run/" + Path(directory).name + "/"
                keep.update(name for name in files if name.startswith(prefix))
        if selection := build.get("selected"):
            native_base = Path(load(raw / "invocation.json")["argv"][-1])
            source = Path(selection)
            if source.is_relative_to(native_base):
                subject = f"run/{source.relative_to(native_base)}"
                assert files[subject]["sha256"] == build["selected_sha256"]
                keep.add(subject)
    wires = summary.get("wire", ())
    present = {int(found[1]) for wire in wires if (found := ATTEMPT.match("run/" + wire["path"]))}
    chosen_attempts = {1, 2}.union({max(present)} if present else ())
    for file in files:
        if (found := ATTEMPT.match(file)) and int(found[1]) in chosen_attempts:
            if Path(file).name in {"request.json", "decision.json", "budget.json", "observations.json"}:
                keep.add(file)
            if "/candidate/" in file and file.endswith(".py"):
                keep.add(file)
    return sorted(keep)


def locate(path):
    return str(Path(path).relative_to(REPO))


def summary_bindings(receipt, dest=None):
    summary = load(receipt)
    bundle = Path(summary["bundle"])
    record_file, raw = bundle / "record.json", bundle / "raw"
    record = load(record_file)
    assert record["format"] == "uroboros-run-record-v3"
    record_digest = sha(record_file)
    assert record_digest == summary["record_sha256"]
    copied = {}
    if dest is not None:
        dest.mkdir(parents=True)
        shutil.copyfile(record_file, dest / "record.json")
    for member in evidence_members(record, raw, summary):
        content = (raw / member).read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        assert digest == record["artifacts"][member]["sha256"]
        name = member + ".txt" if member.endswith(".py") else member
        if dest is not None:
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        copied[name] = {"native_member": member, "bytes": len(content), "sha256": digest}
    summary["raw_bundle_local_locator"] = locate(summary.pop("bundle"))
    if summary.get("selected"):
        summary["native_selected_member"] = str(Path(summary.pop("selected")).relative_to(raw))
    if summary.get("graded_bundle"):
        grouped = summary["graded_bundle"]
        grouped["local_locator"] = locate(grouped.pop("path"))
    posthoc = receipt.with_name(f"{receipt.stem}-independent.json")
    if posthoc.is_file():
        supplemental = load(posthoc)
        assert supplemental["record_sha256"] == record_digest
        if grouped := supplemental.get("graded_bundle"):
            grouped["local_locator"] = locate(grouped.pop("path"))
        summary["independent_prefix_grade"] = supplemental
    summary["evidence_members"] = copied
    summary["native_artifact_count"] = len(record["artifacts"])
    if dest is not None:
        write(dest / "result.json", summary)
    return {"mode": summary["mode"], "cell": summary["cell"], "outcome": summary["outcome"],
            "record_sha256": record_digest, "member_count": len(copied),
            "relative_receipt": str(dest.relative_to(PUBLICATION) / "result.json") if dest else None}


def role_questions(receipt):
    summary = load(receipt)
    bundle = Path(summary["bundle"])
    role_receipt = bundle / "raw" / "run" / "receiver_roles.json"
    if not role_receipt.is_file():
        return {"cell": summary["cell"], "standing": "no_pre_code_role_request", "calls": []}
    record = load(role_receipt)
    calls = []
    for call in record.get("calls", ()):
        payload = (call.get("request") or {}).get("payload") or {}
        replies = (call.get("records") or {}).get("records") or []
        calls.append({"operation": call.get("operation"), "messages": payload.get("messages"),
                      "reply": [entry.get("content") for entry in replies],
                      "reported_value": call.get("value")})
    return {
        "cell": summary["cell"], "standing": record.get("code"), "calls": calls,
        "role_receipt_sha256": sha(role_receipt), "record_sha256": summary["record_sha256"],
    }


def cohort_receipts(revision):
    source = ROOT / "measurements" / revision[:12] / "sanity51"
    result = []
    for case in load(COHORT)["cases"]:
        receipt = source / f"{case['slug']}.json"
        row = {"index": case["index"], "slug": case["slug"], "family": case["family"],
               "original_grader_standing": case["grader"].get("standing", "available")}
        if not receipt.is_file():
            result.append({**row, "standing": "pending"})
            continue
        measured = load(receipt)
        bundle = Path(measured["bundle"])
        fault = measured.get("capture_fault")
        raw = bundle if fault else bundle / "raw"
        build = raw / "run" / "build.json"
        invocation = load(raw / "invocation.json")
        native = {key: measured[key] for key in
                  ("outcome", "exit_code", "elapsed_s", "residuals", "record_sha256", "costs")}
        if fault:
            row["capture_fault"] = fault
            relative = Path("reports") / revision[:12] / f"case{case['index']}-recorder-versioned" / "manifest.json"
            retrospective = source.parent / relative.parent.name / relative.name
            if retrospective.is_file():
                proof = load(retrospective)
                row["retrospective_v3"] = {"manifest": relative.as_posix(), "manifest_sha256": sha(retrospective),
                    **{key: proof[key] for key in ("retrospective_record_sha256", "corrected_recorder_commit",
                                                 "recorder_projection_policy", "raw_file_count")}}
        else:
            assert sha(bundle / "record.json") == native["record_sha256"]
        grade = measured["grade"]
        row.update(standing=("interrupted" if invocation["status"] == "interrupted" else "measured"),
                   native=native, native_process_status=invocation["status"],
                   raw_bundle_local_locator=locate(bundle), independent_standing=grade["standing"],
                   checked_delivery=native["exit_code"] == 0 and native["outcome"] == "checked_histories")
        if build.is_file():
            row["native_build_sha256"] = sha(build)
            measured_build = load(build)
            row["compiled_opening"] = bool(measured_build.get("compiled_opening"))
            row["compiled_repairs_count"] = len(measured_build.get("compiled_repairs") or [])
        if roles := (raw / "run" / "receiver_roles.json"):
            if roles.is_file():
                roles_record = load(roles)
                row["role_standing"] = roles_record.get("code")
                row["role_operations"] = [item.get("operation") for item in roles_record.get("calls", ())]
        if grade_bundle := measured.get("graded_bundle"):
            row["graded_record_sha256"] = grade_bundle["record_sha256"]
            row["graded_bundle_local_locator"] = locate(grade_bundle["path"])
        if "selected_sha256" in measured:
            row["selected_sha256"] = measured["selected_sha256"]
        if grade["standing"] == "graded":
            verdict = grade["verdict"]
            row["independent_passed"] = verdict["passed"]
            row["independent_check_count"] = verdict.get("cases_checked")
        if supplement := measured.get("supplemental_grade"):
            row["supplemental_standing"] = supplement["standing"]
            row["supplemental_passed"] = supplement.get("verdict", {}).get("passed")
        result.append(row)
    return result


def package_input(dest):
    for name in ("public", "private", "second", "final", "interleave", "mechanism", "mechanism-format-corrected"):
        shutil.copytree(ROOT / name, dest / name)
    for name in ("seal.json", "variation.py", "sanity.py", "sanity_cohort.json",
                 "supplement_41.py", "supplement_41.json", "grade_replays.py",
                 "communication_control.py", "mechanism_control.py", "export_evidence.py"):
        shutil.copyfile(ROOT / name, dest / name)


def main():
    global PUBLICATION
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--sanity-revision")
    parser.add_argument("--comparison-sanity-revision")
    parser.add_argument("--final-pack", action="append", choices=("first", "second", "final", "interleave"), default=[],
                        help="variation packs required at the exact final revision; default all")
    parser.add_argument("--prior", action="append", default=[])
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--destination", type=Path, default=PUBLICATION)
    args = parser.parse_args()
    PUBLICATION = args.destination.resolve()
    count_by_pack = {"first": 5, "second": 2, "final": 2, "interleave": 2}
    final_packs = args.final_pack or list(count_by_pack)
    expected = {(pack, mode): count for pack, count in count_by_pack.items() for mode in ("live", "prefix")}
    runs = []
    for revision in [args.revision, *args.prior]:
        source = ROOT / "measurements" / revision[:12]
        modes = expected if revision == args.revision else {
            **expected, **{(pack, "replay"): 0 for pack in count_by_pack},
        }
        for (pack, mode), count in modes.items():
            directory = source / mode if pack == "first" else source / pack / mode
            pattern = {"first": "[abcde].json", "second": "[fg].json", "final": "[hi].json",
                       "interleave": "[jk].json"}[pack]
            receipts = sorted(directory.glob(pattern))
            if args.publish and revision == args.revision and pack in final_packs:
                assert len(receipts) == count, f"incomplete {pack} {mode} runs"
            for receipt in receipts:
                assert load(receipt)["revision"] == revision
                runs.append((revision, pack, mode, receipt))
    if args.publish:
        assert args.sanity_revision, "publishing requires an identified sanity revision"
    cohort = cohort_receipts(args.sanity_revision) if args.sanity_revision else []
    comparison = (cohort_receipts(args.comparison_sanity_revision)
                  if args.comparison_sanity_revision else [])
    if args.publish:
        assert all(row["standing"] == "measured" for row in cohort)
        PUBLICATION.mkdir()
        package_input(PUBLICATION)
    rows = []
    for revision, pack, mode, receipt in runs:
        dest = PUBLICATION / "native" / revision[:12] / pack / mode / receipt.stem if args.publish else None
        rows.append({"revision": revision, **summary_bindings(receipt, dest)})
    manifest = {
        "format": "uroboros-contract-variation-evidence/1",
        "native_record_format": "uroboros-run-record-v3",
        "revision": args.revision,
        "sanity_revision": args.sanity_revision,
        "comparison_sanity_revision": args.comparison_sanity_revision,
        "prior_revisions": args.prior,
        "final_variation_packs": final_packs,
        "variation_seals": {
            str(pack): sha(ROOT / pack / "seal.json") for pack in (Path("."), Path("second"), Path("final"), Path("interleave"))
        },
        "variation": rows,
        "sanity": {
            "cohort_sha256": sha(COHORT),
            "cases": len(cohort),
            "measured": sum(row["standing"] == "measured" for row in cohort),
            "verified_v3": sum(bool(row.get("native", {}).get("record_sha256")) for row in cohort),
            "capture_faults": sum(bool(row.get("capture_fault")) for row in cohort),
            "checked_delivery": sum(bool(row.get("checked_delivery")) for row in cohort),
            "original_independent_passes": sum(row.get("independent_passed") is True for row in cohort),
            "original_independent_failures": sum(row.get("independent_passed") is False for row in cohort),
            "supplemental_independent_passes": sum(row.get("supplemental_passed") is True for row in cohort),
        },
    }
    if args.publish:
        for revision in [args.revision, *args.prior]:
            measurement = ROOT / "measurements" / revision[:12]
            for report in measurement.glob("*.md"):
                local_report = PUBLICATION / "reports" / revision[:12] / report.name
                local_report.parent.mkdir(parents=True, exist_ok=True)
                markdown = report.read_text()
                for path in ("live", "prefix", "replay", "second", "final", "interleave",
                             "mechanism", "mechanism-format-corrected"):
                    prefix = f"../../native/{revision[:12]}"
                    if path in ("live", "prefix", "replay"):
                        prefix += "/first"
                    markdown = re.sub(
                        r"(?<=\()"+path+r"(?=[/)])", f"{prefix}/{path}", markdown,
                    )
                local_report.write_text(markdown)
            for receipt_name in ("archived-d0973f5.json",):
                source = measurement / receipt_name
                if source.is_file():
                    target = PUBLICATION / "reports" / revision[:12] / receipt_name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
                    manifest.setdefault("historical_receipts", {})[target.relative_to(PUBLICATION).as_posix()] = sha(target)
            for captured in [*(measurement / name for name in ("communication", "assisted-dial", "case59-recorder")),
                             *sorted(measurement.glob("case*-recorder-versioned"))]:
                if captured.is_dir():
                    shutil.copytree(captured, PUBLICATION / "reports" / revision[:12] / captured.name)
            for control in ("mechanism", "mechanism-format-corrected"):
                for receipt in sorted((measurement / control).glob("*/*.json")):
                    if receipt.stem == "study":
                        continue
                    mode = receipt.parent.name
                    destination = PUBLICATION / "native" / revision[:12] / control / mode / receipt.stem
                    manifest.setdefault("assisted_phase_control", []).append(
                        {"revision": revision, **summary_bindings(receipt, destination)}
                    )
        questions = [{"revision": revision, "pack": pack, **role_questions(receipt)}
                     for revision, pack, mode, receipt in runs if mode == "live"]
        write(PUBLICATION / "requirement-questions.json", questions)
        manifest["requirement_questions_sha256"] = sha(PUBLICATION / "requirement-questions.json")
        write(PUBLICATION / "cohort-outcomes.json", cohort)
        manifest["cohort_outcomes_sha256"] = sha(PUBLICATION / "cohort-outcomes.json")
        if comparison:
            write(PUBLICATION / "comparison-cohort-outcomes.json", comparison)
            manifest["comparison_cohort_outcomes_sha256"] = sha(PUBLICATION / "comparison-cohort-outcomes.json")
            manifest["comparison_cohort_standing"] = {
                kind: sum(row["standing"] == kind for row in comparison)
                for kind in ("measured", "interrupted", "pending")
            }
        write(PUBLICATION / "manifest.json", manifest)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
