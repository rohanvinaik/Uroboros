"""Target placement for `project --from-brief --target`: verified placement, and rollback on a failed gate."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.test_build import AGREE
from tests.test_module_project import (
    proposal,
    read_report,
    scripted_selection,
    world,  # noqa: F401 -- shared CLI fixture
)
from tests.test_semantic_public import _frame
from uroboros.harness import detective

REFUSING_GATE = "#!/bin/sh\nexit 7\n"
APP_FILES = {"measure_cmd.py", "measure_logic.py", "width_logic.py"}


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.mark.parametrize(
    "gate, exit_status, attached",
    [(None, 0, False), (REFUSING_GATE, 2, False), (None, 0, True)],
    ids=["placed", "gate-refused", "placed-with-public-check"],
)
def test_project_target_placement(tmp_path, monkeypatch, world, gate, exit_status, attached):  # noqa: F811
    if detective.sandbox_state() != "sandboxed" or detective.engine()["state"] != "ok":
        pytest.skip("requires sandboxed Detective")
    if shutil.which("git") is None:
        pytest.skip("git unavailable")
    _source, root, responses, requests, invoke = world

    target = tmp_path / "target"
    target.mkdir()
    git(target, "init", "-b", "main")
    git(target, "config", "user.name", "Target Tester")
    git(target, "config", "user.email", "target@example.invalid")
    git(target, "config", "commit.gpgsign", "false")
    (target / "README.md").write_text("seed\n")
    if gate:
        script = target / "scripts" / "ci_local.sh"
        script.parent.mkdir()
        script.write_text(gate)
        script.chmod(0o755)
    git(target, "add", "-A")
    git(target, "commit", "-m", "seed")
    head = git(target, "rev-parse", "HEAD")

    organization = {
        "module_count": 3,
        "owners": {"measure": "measure_logic", "width": "width_logic"},
        "requires_edges": [
            ["measure_cmd", "measure_logic"],
            ["measure_logic", "width_logic"],
        ],
        "forbids_edges": [
            ["measure_logic", "measure_cmd"],
            ["width_logic", "measure_logic"],
        ],
        "guidance": ["keep measuring separate from width computation"],
    }
    organization_path = tmp_path / "organization.json"
    organization_path.write_text(json.dumps(organization))

    responses.extend([proposal(), AGREE, AGREE, AGREE])
    scripted_selection(monkeypatch)
    semantic_options = ()
    if attached:
        argument = "placement example"
        frame_path = tmp_path / "semantic-input.json"
        frame_path.write_text(json.dumps(_frame([argument], len(argument) + 1, name="measure", mode="project")))
        semantic_options = ("--semantic-contract", str(frame_path))
    status, payload = invoke(
        "--organization", str(organization_path), "--target", str(target), *semantic_options,
    )
    assert status == exit_status
    assert not responses
    placement = json.loads(Path(payload["placement"]).read_text())
    report = read_report(root, 0)
    assert report["code"] == "project:checked" and Path(payload["delivery"]).is_dir()
    assert json.loads((root / "organization.json").read_text()) == organization
    assert report["translation"]["organization"] == organization

    if gate is None:
        assert payload["code"] == "project:admitted"
        commit = payload["commit"]
        assert placement["commit"] == commit == git(target, "rev-parse", "HEAD")
        tracked = set(git(target, "ls-tree", "-r", "--name-only", commit).splitlines())
        assert (
            APP_FILES
            | {"tests/test_project_contract.py", "tests/detective/certificates.json"}
            <= tracked
        )
        certs = json.loads(
            git(target, "show", f"{commit}:tests/detective/certificates.json")
        )
        if attached:
            tests = git(target, "show", f"{commit}:tests/test_project_contract.py")
            assert "measure('placement example')" in tests
        assert set(certs) == {"measure_logic.py::measure", "width_logic.py::width"}
        assert all(label["standing"] == "complete" for label in certs.values())
        stage = root / placement["attempt"] / "stage"
        records = sorted((stage / "measurement").glob("*-setup.json"))
        assert len(records) == 2
        for record in records:
            setup = json.loads(record.read_text())
            assert setup["doctor"]["payload"]["green"]["code"] == "clean"
            assert setup["regime"]["payload"]["decision"]["state"]["blocked"] == []
        calls = len(requests)
        organization_path.unlink()
        status, restored = invoke("--target", str(target), "--resume")
        assert status == 0 and restored == {**payload, "restored": True}
        assert len(requests) == calls
    else:
        assert placement["code"] == payload["code"] == "gate:7"
        assert placement["outcome"] == "refused"
        assert git(target, "rev-parse", "HEAD") == head
        assert git(target, "status", "--porcelain") == ""
