"""Verifier regressions with a deliberately limited two-input application fixture."""

import json

import accept_span as instrument
import pytest


@pytest.fixture
def small_delivery(tmp_path, monkeypatch):
    examples = (
        instrument.Case("valid", ("9:9",), 0),
        instrument.Case("invalid", ("?",), None),
        instrument.Case("arity", (), None),
    )
    monkeypatch.setattr(instrument, "cases", lambda: iter(examples))
    root = tmp_path / "delivery"
    root.mkdir()
    (root / "engine.py").write_text(
        "def measure(text):\n"
        "    if text == '9:9':\n"
        "        return 0\n"
        "    raise ValueError('invalid')\n"
    )
    (root / "span_width.py").write_text(
        "from engine import measure\n"
        "if __name__ == '__main__':\n"
        "    import sys\n"
        "    try:\n"
        "        if len(sys.argv) != 2: raise ValueError()\n"
        "        print(measure(sys.argv[1]))\n"
        "    except ValueError:\n"
        "        print('invalid span', file=sys.stderr)\n"
        "        sys.exit(2)\n"
    )
    return root


def test_frozen_census():
    described = instrument.description()
    assert sum(described["classes"]["api"].values()) == 40
    assert sum(described["classes"]["cli"].values()) == 43
    assert described["cases_sha256"] == "489fe3dcd517d785699816ff1ba5146882848714005c05f2842cd63619fbf3ba"
    assert described["brief_sha256"] == "68dbf6a8bf43ebd50dfb29530a0bd5396eaa0ca7d6128e1bf5ddcf9331878ae6"


@pytest.fixture
def os_sandbox():
    if instrument.detective.sandbox_state() != "sandboxed":
        pytest.skip("real child-process check requires the Uroboros sandbox")


def test_check_and_resume_report(small_delivery, tmp_path, os_sandbox):
    original = tmp_path / "original.json"
    resumed = tmp_path / "resumed.json"
    cmd = ["check", str(small_delivery), "--receipt"]
    assert instrument.main([*cmd, str(original)]) == 0
    assert instrument.main([*cmd, str(resumed), "--resume-of", str(original)]) == 0
    original_result = json.loads(original.read_text())
    assert len(original_result["checks"]) == 5
    assert json.loads(resumed.read_text())["resume"] == "resume:matched"
    with (small_delivery / "engine.py").open("a") as stream:
        stream.write("# changed bytes\n")
    changed = tmp_path / "changed.json"
    assert instrument.main([*cmd, str(changed), "--resume-of", str(original)]) == 1
    result = json.loads(changed.read_text())
    assert (result["outcome"], result["resume"]) == ("passed", "resume:changed_sources")


def test_wrong_type_and_exception_are_distinguished(small_delivery, os_sandbox):
    (small_delivery / "engine.py").write_text(
        "class ValueError(Exception): pass\n"
        "def measure(text):\n"
        "    if text == '9:9': return False\n"
        "    raise ValueError()\n"
    )
    result = instrument.check(small_delivery)
    assert result["outcome"] == "failed"
    assert [row["outcome"] for row in result["checks"] if row["interface"] == "api"] == ["failed", "failed"]


def test_guard_against_sandbox_unavailability(small_delivery, monkeypatch):
    monkeypatch.setattr(instrument.detective, "sandbox_state", lambda: "disabled")
    result = instrument.check(small_delivery)
    assert (result["outcome"], result["code"], result["checks"]) == (
        "unresolved", "acceptance:sandbox_unavailable", [],
    )


def test_freeze_rejects_missing_helper_and_link(small_delivery, tmp_path):
    helper = small_delivery / "engine.py"
    helper.unlink()
    with pytest.raises(ValueError, match="application_module_count"):
        instrument.sources(small_delivery)
    target = tmp_path / "outside.py"
    target.write_text("answer = 15\n")
    helper.symlink_to(target)
    with pytest.raises(ValueError, match="source_not_regular"):
        instrument.sources(small_delivery)
