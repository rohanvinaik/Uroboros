"""Orchestration of the stress campaign with the model transport replaced by scripted file writers.

Every test names what is scripted: the installed CLI and capture command are replaced by a writer that lays down the same
file shapes (checkpoint, delivery, streams, case) and the real packer, grader and restore comparison run on them. Nothing
here is a model or controller result.
"""

import json
import shutil
from pathlib import Path

import campaign
import pytest

from uroboros.harness import detective

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REFERENCE = HERE / "heldout" / "reference"
pytestmark = pytest.mark.skipif(
    detective.sandbox_state() != "sandboxed",
    reason="independent grading requires Detective's sandbox",
)


def test_assignment_matches_the_files_it_froze():
    assert campaign.verify_assignment() == []
    assignment = json.loads(campaign.ASSIGNMENT.read_text())
    assert assignment["project"]["split"] == "evaluation" and {
        s["split"] for s in assignment["sittings"]
    } == {"development"}
    assert {s["task"] for s in assignment["sittings"]} == {
        "integer_container",
        "in_memory_database",
    }


def test_a_changed_instrument_or_brief_is_detected(tmp_path, monkeypatch):
    frozen = tmp_path / "assignment.json"
    frozen.write_text(
        json.dumps(
            {
                **campaign.frozen(),
                "project": {**campaign.frozen()["project"], "brief_sha256": "0" * 64},
            }
        )
    )
    monkeypatch.setattr(campaign, "ASSIGNMENT", frozen)
    assert campaign.verify_assignment() == ["project"]
    monkeypatch.setattr(campaign, "ASSIGNMENT", tmp_path / "missing.json")
    assert campaign.verify_assignment() == ["assignment missing"]


def test_public_inputs_hold_only_the_brief_and_organization(tmp_path):
    assert campaign.public_inputs(tmp_path / "public") == [
        "brief.txt",
        "organization.json",
    ]
    assert (tmp_path / "public" / "brief.txt").read_bytes() == (
        HERE / "convoy_toll.txt"
    ).read_bytes()
    text = (tmp_path / "public" / "brief.txt").read_text() + (
        tmp_path / "public" / "organization.json"
    ).read_text()
    assert "heldout" not in text and "accept_" not in text


def test_target_is_a_clean_repository_on_main(tmp_path):
    seed = campaign.make_target(tmp_path / "target")
    assert (
        campaign.head(tmp_path / "target") == seed
        and campaign.dirty(tmp_path / "target") == []
    )
    branch = (
        shutil.which("git")
        and __import__("subprocess")
        .run(
            ["git", "-C", str(tmp_path / "target"), "branch", "--show-current"],
            capture_output=True,
            text=True,
            check=True,
        )
        .stdout.strip()
    )
    assert branch == "main"


def test_go_signal_must_exist_parse_and_name_this_tree(tmp_path):
    go = tmp_path / "go.json"
    with pytest.raises(ValueError, match="no_acceptance_go"):
        campaign.read_signal(go)
    go.write_text("[1]")
    with pytest.raises(ValueError, match="unreadable"):
        campaign.read_signal(go)
    go.write_text(json.dumps({"head": "0" * 40}))
    with pytest.raises(ValueError, match="go_head_mismatch"):
        campaign.read_signal(go)
    go.write_text(json.dumps({"export": str(tmp_path)}))
    with pytest.raises(ValueError, match="another_export"):
        campaign.read_signal(go)
    go.write_text(
        json.dumps({"head": campaign.head(campaign.ROOT)[:12], "note": "released"})
    )
    assert campaign.read_signal(go)["note"] == "released"


def test_outcome_names():
    done = {"outcome": "done", "delivery": "/x"}
    ok, bad = {"outcome": "passed", "resume": "resume:matched"}, {"outcome": "failed"}
    held = {"historical_result": True, "checkpoint_unchanged": True}
    assert (
        campaign.classify_project(done, held, ok, ok) == "delivered_restored_accepted"
    )
    assert (
        campaign.classify_project(done, held, bad, ok) == "delivered_acceptance_failed"
    )
    assert (
        campaign.classify_project(done, {**held, "checkpoint_unchanged": False}, ok, ok)
        == "restore_mismatch"
    )
    assert (
        campaign.classify_project(
            done, held, ok, {"outcome": "passed", "resume": "resume:mismatch"}
        )
        == "restored_acceptance_failed"
    )
    assert (
        campaign.classify_project(
            {"outcome": "unresolved", "code": "project:x"}, {}, {}, {}
        )
        == "unresolved:project:x"
    )
    refused_placement = {
        "outcome": "refused",
        "code": "7",
        "delivery": "/x",
    }  # checked assembly survives a refused target gate
    assert (
        campaign.classify_project(refused_placement, held, ok, ok)
        == "delivered_restored_accepted"
    )
    assert campaign.classify_project(None, {}, {}, {}) == "instrument_error"
    rows = [{"level": n, "outcome": "passed"} for n in range(1, 5)]
    assert (
        campaign.classify_sitting(
            {
                "passed_levels": 4,
                "levels": rows,
                "replay": {"holdout": {"mismatches": 0}},
            }
        )
        == "delivered_all_levels"
    )
    assert (
        campaign.classify_sitting(
            {
                "passed_levels": 4,
                "levels": rows,
                "replay": {"holdout": {"mismatches": 3}},
            }
        )
        == "holdout_mismatch"
    )
    assert (
        campaign.classify_sitting(
            {
                "passed_levels": 3,
                "levels": [*rows[:3], {"level": 4, "outcome": "build_stopped"}],
            }
        )
        == "stopped_at_L4:build_stopped"
    )
    assert campaign.classify_sitting({"levels": []}) == "no_level_started"


# ---- scripted launch ---------------------------------------------------------------------------------------------


class World:
    """What the scripted capture and resume leave behind."""

    def __init__(self, tmp_path, monkeypatch, *, kind):
        self.out, self.kind = tmp_path / "run", kind
        frozen = tmp_path / "assignment.json"
        frozen.write_text(json.dumps(campaign.frozen()))
        monkeypatch.setattr(campaign, "ASSIGNMENT", frozen)
        monkeypatch.setattr(campaign, "owned", self.owned)
        fake = {
            "model_snapshot": lambda: {"digest": "m"},
            "source_snapshot": lambda: {"sha256": "s"},
            "runtime_snapshot": lambda: {"r": 1},
            "call_records": lambda call: [],
            "line_metrics": lambda path: {},
        }
        monkeypatch.setattr(campaign, "tools", lambda: fake)
        self.go = tmp_path / "go.json"
        self.go.write_text("{}")

    def owned(self, label, argv, cwd, stem, timeout):
        bundle = Path(argv[argv.index("--out") + 1])
        if label == "campaign-owner-project":
            self.capture(bundle)
        else:
            self.resume(bundle, Path(argv[argv.index("--resume-from") + 1]))
        stem.with_suffix(".process.json").write_text("{}")
        return {"exit": 0, "process": "scripted"}

    def resume(self, bundle, predecessor):
        """A scripted paired capture: the predecessor's exact bytes plus the native 'restored' answer."""
        from record_run import pack

        raw = bundle.with_name(bundle.name + ".capture")
        shutil.copytree(predecessor / "raw", raw)
        first = json.loads((raw / "stdout.log").read_text())
        (raw / "stdout.log").write_text(json.dumps({**first, "restored": True}) + "\n")
        case = json.loads((raw / "case.json").read_text())
        (raw / "case.json").write_text(
            json.dumps({**case, "run_id": case["run_id"] + ":restore"})
        )
        pack(raw, raw / "case.json", bundle)

    def capture(self, bundle):
        from record_run import pack

        raw = bundle.with_name(bundle.name + ".capture")
        (raw / "inputs").mkdir(parents=True)
        for name in ("brief.txt", "organization.json"):
            shutil.copyfile(self.out / "public-inputs" / name, raw / "inputs" / name)
        design = raw / "run" / "design_00"
        design.mkdir(parents=True)
        (design / "report.json").write_text(
            json.dumps(
                {"outcome": "done" if self.kind != "unresolved" else "unresolved"}
            )
        )
        (raw / "run" / "project.json").write_text(
            json.dumps(
                {
                    "format": "uroboros.module-project/1",
                    "sealed": [{"directory": "design_00"}],
                    "running": None,
                }
            )
        )
        if self.kind == "unresolved":
            result = {
                "outcome": "unresolved",
                "code": "project:design_exhausted",
                "restored": False,
            }
        else:
            delivery = design / "delivery"
            shutil.copytree(
                REFERENCE, delivery, ignore=shutil.ignore_patterns("__pycache__")
            )
            if self.kind == "faulty":
                path = delivery / "toll_record.py"
                path.write_text(path.read_text().replace("isascii() and ", ""))
            result = {
                "outcome": "done",
                "code": "project:admitted",
                "restored": False,
                "delivery": str(delivery),
                "placement": "p",
                "commit": "c" * 40,
            }
        (raw / "stdout.log").write_text(json.dumps(result) + "\n")
        (raw / "stderr.log").write_text("")
        (raw / "invocation.json").write_text(
            json.dumps(
                {
                    "format": "uroboros-run-provenance-v1",
                    "status": "exited",
                    "exit_code": 0,
                }
            )
        )
        case = {
            "run_id": "r",
            "project_id": "p",
            "family_id": "convoy-toll-records",
            "split": "evaluation",
            "mode": "scripted",
            "entrypoint": "project",
            "inputs": ["inputs/brief.txt", "inputs/organization.json"],
            "execution_roots": ["run"],
            "provenance": "invocation.json",
        }
        (raw / "case.json").write_text(json.dumps(case))
        pack(raw, raw / "case.json", bundle)


def launched(tmp_path, monkeypatch, kind):
    world = World(tmp_path, monkeypatch, kind=kind)
    code = campaign.launch(
        world.out, world.go, tmp_path / "no-practice", True, "project"
    )
    return world, code, json.loads((world.out / "campaign.json").read_text())


def test_scripted_delivery_is_graded_restored_and_bundled(tmp_path, monkeypatch):
    world, code, report = launched(tmp_path, monkeypatch, "delivered")
    assert (
        code == 0
        and report["outcome"] == "complete"
        and report["project"]["outcome"] == "delivered_restored_accepted"
    )
    assert (
        report["project"]["acceptance_first"]["checks"] == 114
        and report["project"]["acceptance_restored"]["resume"] == "resume:matched"
    )
    assert (
        report["project"]["restoration"]["checkpoint_unchanged"]
        and report["project"]["placement"]["code"] == "project:admitted"
    )
    graded = json.loads(
        (world.out / "project-bundle-graded" / "record.json").read_text()
    )
    assert sorted(graded["case"]["evaluation"]["subjects"]) == [
        "run/design_00/delivery/convoy_toll.py",
        "run/design_00/delivery/toll_record.py",
    ]
    assert not (
        world.out / "project-bundle" / "raw" / "evaluation"
    ).exists()  # the original capture stays as captured
    assert (
        world.out
        / "project-bundle-graded"
        / "raw"
        / "evaluation"
        / "accept_convoy_toll.py"
    ).is_file()
    assert report["project"]["bundle"]["verified"] and all(
        report["basis_stable"].values()
    )


def test_scripted_unresolved_run_is_a_named_boundary_not_a_delivery(
    tmp_path, monkeypatch
):
    world, code, report = launched(tmp_path, monkeypatch, "unresolved")
    assert (
        code == 0
        and report["project"]["outcome"] == "unresolved:project:design_exhausted"
    )
    assert (
        report["project"]["placement"] == {"code": "not_reached"}
        and "graded_bundle" not in report["project"]
    )
    assert (
        report["project"]["bundle"]["verified"]
        and not (world.out / "project-bundle-graded").exists()
    )
    assert not list((world.out / "evaluation").iterdir())
    restoration = report["project"][
        "restoration"
    ]  # a terminal unresolved checkpoint is restored too
    assert restoration["historical_result"] and restoration["bundle_verified"]


def test_scripted_wrong_delivery_is_graded_failed_and_kept(tmp_path, monkeypatch):
    world, _, report = launched(tmp_path, monkeypatch, "faulty")
    assert report["project"]["outcome"] == "delivered_acceptance_failed"
    assert (world.out / "project-bundle-graded" / "record.json").is_file()
    receipt = json.loads(
        (world.out / "evaluation" / "first.acceptance.json").read_text()
    )
    assert receipt["outcome"] == "failed" and any(
        r["outcome"] == "failed" for r in receipt["checks"]
    )


def test_launch_refuses_without_a_signal_and_never_calls_a_model(tmp_path, monkeypatch):
    world = World(tmp_path, monkeypatch, kind="delivered")
    world.go.unlink()
    called = []
    monkeypatch.setattr(campaign, "owned", lambda *a, **k: called.append(a))
    assert campaign.launch(world.out, world.go, tmp_path, True, "all") == 1
    report = json.loads((world.out / "campaign.json").read_text())
    assert (
        report["outcome"] == "instrument_error"
        and "no_acceptance_go" in report["detail"]
        and called == []
    )


def test_launch_refuses_a_dirty_tree_unless_allowed_and_a_second_launch_in_the_same_folder(
    tmp_path, monkeypatch
):
    world = World(tmp_path, monkeypatch, kind="delivered")
    monkeypatch.setattr(campaign, "dirty", lambda root: [" M something.py"])
    monkeypatch.setattr(
        campaign,
        "owned",
        lambda *a, **k: pytest.fail("a model path ran on a dirty tree"),
    )
    assert campaign.launch(world.out, world.go, tmp_path, False, "all") == 1
    assert (
        "tree_not_clean"
        in json.loads((world.out / "campaign.json").read_text())["detail"]
    )
    with pytest.raises(FileExistsError):
        campaign.launch(world.out, world.go, tmp_path, True, "all")


def test_publish_packs_only_verified_bundles(tmp_path, monkeypatch):
    world, _, _ = launched(tmp_path, monkeypatch, "delivered")
    manifest = campaign.publish(world.out, tmp_path / "results")
    assert {
        "project-bundle-corpus-v2.tar.gz",
        "project-bundle-graded-corpus-v2.tar.gz",
        "campaign.json",
        "first.acceptance.json",
    } <= set(manifest["files"])
    assert (tmp_path / "results" / "manifest.json").is_file()


def test_one_stage_fault_does_not_cancel_the_other(tmp_path, monkeypatch):
    world = World(tmp_path, monkeypatch, kind="delivered")

    def sittings_fault(out, report, practice):
        raise ValueError("campaign:sittings_unavailable")

    monkeypatch.setattr(campaign, "run_sittings", sittings_fault)
    assert campaign.launch(world.out, world.go, tmp_path, True, "all") == 1
    report = json.loads((world.out / "campaign.json").read_text())
    assert report["outcome"] == "stage_error" and report["stage_errors"] == {
        "sittings": "campaign:sittings_unavailable"
    }
    assert report["project"]["outcome"] == "delivered_restored_accepted"


def test_sittings_stage_on_the_real_frozen_sittings(tmp_path, monkeypatch):
    """The practice driver is replaced by the archived frozen sittings (real model output, relocated); everything after is real."""
    import tarfile

    frozen = ROOT / "experiments/stateful-build-20261127/results/frozen"
    world = World(tmp_path, monkeypatch, kind="delivered")

    def archived(label, argv, cwd, stem, timeout):
        folder = Path(argv[argv.index("--out") + 1])
        folder.mkdir(parents=True)
        for name in ("live-evidence", "raw-run-files"):
            with tarfile.open(frozen / f"{name}.tar.gz") as saved:
                saved.extractall(folder, filter="data")
        stem.with_suffix(".process.json").write_text("{}")
        return {"exit": 1, "process": "archived frozen sittings"}

    monkeypatch.setattr(campaign, "owned", archived)
    world.out.mkdir()
    report: dict = {}
    campaign.run_sittings(world.out, report, tmp_path)
    assert report["sittings"]["tasks"] == {
        "integer_container": "delivered_all_levels",
        "in_memory_database": "stopped_at_L4:build_stopped",
    }
    assert report["sittings"]["handoff_exit"] == 0
    manifest = campaign.publish(world.out, tmp_path / "results")
    assert {
        "practice-bundles-integer_container-corpus-v2.tar.gz",
        "practice-bundles-in_memory_database-corpus-v2.tar.gz",
    } <= set(manifest["files"])


@pytest.mark.skipif(
    not campaign.PRACTICE.is_dir(), reason="needs the practice replica checkout"
)
def test_prepare_replays_the_frozen_sitting_with_inference_disabled(tmp_path):
    """Real replay of recorded replies on this tree: no model is reachable from it, and an extra request would be reported."""
    checks = campaign.prepare(
        tmp_path / "prepare", campaign.PRACTICE, sittings=False, replay=True
    )
    replay = checks["frozen_replay"]
    assert checks["ready"], checks
    assert (
        replay["exit"] == 0
        and replay["levels"] == 4
        and replay["external_scores"] == [100, 200, 300, 400]
    )
    assert (
        replay["additional_requests"] == [[], [], [], []]
        and replay["implementation_drift"] is False
    )
    assert replay["holdout"]["checks"] == 7680 and replay["holdout"]["mismatches"] == 0
