"""Freeze the positive control's independent outputs and reject partial projects."""

import json

import accept_stamp as instrument
import pytest
import run_project
from run_project import WORKLOADS


@pytest.fixture
def delivery(tmp_path):
    if instrument.detective.sandbox_state() != "sandboxed":
        pytest.skip("independent control requires Detective's sandbox")
    folder = tmp_path / "delivery"
    folder.mkdir()
    (folder / "prices.py").write_text("def charge(text):\n    return 3 * len(text)\n")
    (folder / "stamp_rate.py").write_text(
        "from prices import charge\n"
        "if __name__ == '__main__':\n"
        "    import sys\n"
        "    if len(sys.argv) != 2:\n"
        "        print('expected one argument', file=sys.stderr)\n"
        "        raise SystemExit(2)\n"
        "    print(charge(sys.argv[1]))\n"
    )
    return folder


def test_control_freeze_and_distinct_runner_routes():
    assert WORKLOADS == {"span": ("brief.txt", "accept_span.py"), "control": ("stamp_rate.txt", "accept_stamp.py")}
    rows = list(instrument.observations())
    assert [(k, a) for k, a, _ in rows].count(("api", ("",))) == 1
    assert sum(k == "api" for k, _, _ in rows) == 11
    assert sum(k in ("cli", "arity") for k, _, _ in rows) == 14
    assert instrument.digest((instrument.HERE / "stamp_rate.txt").read_bytes()) == "af5f61be666c14a2964fd352eb7c5c032565647bfd5f853c2785a42dd7e015d8"


@pytest.mark.parametrize(("options", "brief", "label"), [
    ([], "brief.txt", None), (["--workload", "control"], "stamp_rate.txt", "stamp_rate_supported_semantics_control"),
])
def test_runner_sends_only_the_selected_brief(tmp_path, monkeypatch, options, brief, label):
    monkeypatch.setattr(run_project.detective, "sandbox_state", lambda: "sandboxed")
    monkeypatch.setattr(run_project, "basis", lambda workload: {"model": {"digest": "fixture"}, "source": {"sha256": "fixture"}})
    commands = []

    def refuse(_root, stage, argv):
        commands.append(argv)
        return {"outcome": "refused", "code": "fixture:stop"}

    monkeypatch.setattr(run_project, "controller_result", refuse)
    root = tmp_path / "campaign"
    assert run_project.main(["--out", str(root), *options]) == 1
    assert len(commands) == 1 and commands[0][commands[0].index("--from-brief") + 1] == str(instrument.HERE / brief)
    assert not any("accept_" in item for item in commands[0])
    assert json.loads((root / "campaign.json").read_text()).get("workload") == label


def test_correct_delivery_and_restored_sources(delivery, tmp_path):
    first, second = tmp_path / "first.json", tmp_path / "resumed.json"
    base = ["check", str(delivery), "--receipt"]
    assert instrument.main([*base, str(first)]) == 0
    assert instrument.main([*base, str(second), "--resume-of", str(first)]) == 0
    assert json.loads(second.read_bytes())["resume"] == "resume:matched"
    (delivery / "prices.py").write_text("def charge(text):\n    return len(text) * 3\n")
    different = tmp_path / "different.json"
    assert instrument.main([*base, str(different), "--resume-of", str(first)]) == 1
    result = json.loads(different.read_bytes())
    assert result["outcome"] == "passed" and result["resume"] == "resume:mismatch"


@pytest.mark.parametrize(("fault", "interface", "text"), [
    ("return len(text.encode('utf-8')) * 3", "cli", "é"),
    ("return False if not text else len(text) * 3", "api", ""),
    ("return len(text) * 3 + 1", "cli", "POST"),
])
def test_independent_unicode_types_and_arithmetic(delivery, fault, interface, text):
    (delivery / "prices.py").write_text(f"def charge(text):\n    {fault}\n")
    result = instrument.check(delivery)
    assert result["outcome"] == "failed"
    assert any(row["outcome"] == "failed" and (row["interface"], row["args"]) == (interface, [text]) for row in result["checks"])


def test_isolated_entry_cannot_get_credit_for_unused_helper(delivery):
    entry = delivery / "stamp_rate.py"
    entry.write_text(entry.read_text().replace("from prices import charge", "def charge(text): return len(text) * 3"))
    result = instrument.check(delivery)
    assert result["outcome"] == "failed"
    assert all(row["outcome"] == "failed" for row in result["checks"] if row["interface"] == "api")
    assert all(row["outcome"] == "passed" for row in result["checks"] if row["interface"] != "api")
    (delivery / "prices.py").unlink()
    assert instrument.check(delivery)["detail"] == "acceptance:application_modules"
