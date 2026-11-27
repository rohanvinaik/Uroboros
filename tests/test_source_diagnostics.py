"""Static findings retain their source and instrument basis on ordinary Python."""

import hashlib
import json
import shutil

import pytest

from uroboros.harness import source_diagnostics as diagnostics


def require_tools():
    if not all(shutil.which(name) for name in ("ty", "ruff")):
        pytest.skip("requires installed ty and Ruff")


def test_real_rules_locations_source_digest_and_no_execution(tmp_path):
    require_tools()
    marker = tmp_path / "executed"
    source = tmp_path / "reading.py"
    source.write_text(
        f"from pathlib import Path\nfrom math import sqrt\nPath({str(marker)!r}).touch()\n"
        "def degrees(reading: float) -> float:\n    return 'hot'\n"
    )
    original = source.read_bytes()
    receipt = diagnostics.observe(source)
    assert receipt["source_sha256"] == hashlib.sha256(original).hexdigest()
    for name, expected_code, line in (
        ("ty", "invalid-explicit-return", 5),
        ("ruff", "F401", 2),
    ):
        tool = receipt["tools"][name]
        assert tool["standing"] == "findings" and tool["version"]
        finding = next(
            item for item in tool["findings"] if item["code"] == expected_code
        )
        assert finding["path"] == source.name and finding["message"]
        assert finding["start"]["line"] == finding["end"]["line"] == line
        assert 0 < finding["start"]["column"] < finding["end"]["column"]
    assert not marker.exists() and source.read_bytes() == original


def test_external_declaration_is_resolved_without_loading_it(tmp_path, monkeypatch):
    require_tools()
    marker = tmp_path / "executed"
    base = tmp_path / "levels.py"
    base.write_text(
        f"from pathlib import Path\nPath({str(marker)!r}).touch()\nclass Level:\n    value: int = 3\n"
    )
    source = tmp_path / "scale.py"
    source.write_text(
        "from levels import Level\ndef scale(level: Level) -> int:\n    return level.value * 2\n"
    )
    (tmp_path / "ruff.toml").write_text("deliberately invalid TOML")
    (tmp_path / "ty.toml").write_text("deliberately invalid TOML")
    monkeypatch.setenv("TY_CONFIG_FILE", str(tmp_path / "ty.toml"))
    monkeypatch.setenv("RUFF_OUTPUT_FORMAT", "concise")
    measured = diagnostics.observe(source, support_paths=(base,))
    assert measured["support_sha256"] == {
        base.name: hashlib.sha256(base.read_bytes()).hexdigest()
    }
    assert all(t["standing"] == "clean" for t in measured["tools"].values())
    isolated = diagnostics.observe(source)
    assert any(
        f["code"] == "import-not-found" for f in isolated["tools"]["ty"]["findings"]
    )
    assert not marker.exists()


def test_unavailable_tools_and_unreadable_input_are_named(tmp_path, monkeypatch):
    source = tmp_path / "ordinary.py"
    source.write_text("x = 2\n")
    monkeypatch.setattr(diagnostics.shutil, "which", lambda name: None)
    receipt = diagnostics.observe(source)
    assert {t["standing"] for t in receipt["tools"].values()} == {"unavailable"}
    missing = diagnostics.observe(tmp_path / "absent.py")
    assert missing["source_sha256"] is None
    assert {t["standing"] for t in missing["tools"].values()} == {"incomplete"}


def test_findings_truncate_with_explicit_omissions(tmp_path):
    require_tools()
    source = tmp_path / "unused.py"
    source.write_text(
        "".join(f"from math import sqrt as unused_{i}\n" for i in range(60))
    )
    report = diagnostics.observe(source)["tools"]["ruff"]
    assert report["standing"] == "findings"
    assert report["omitted"] > 0
    assert len(report["findings"]) + report["omitted"] == 60


def test_zero_observations_from_broken_analyzer_output_are_incomplete(
    tmp_path, monkeypatch
):
    require_tools()
    source = tmp_path / "sample.py"
    source.write_text("known = True\n")
    monkeypatch.setattr(diagnostics.shutil, "which", lambda name: "/usr/bin/true")
    receipt = diagnostics.observe(source)
    assert all(t["standing"] == "incomplete" for t in receipt["tools"].values())


@pytest.mark.parametrize(
    "fault",
    ["other_file", "wrong_tool", "reversed_span", "nonzero_clean", "bad_version"],
)
def test_invalid_report_cannot_speak_for_this_source(tmp_path, fault):
    source = (tmp_path / "observed.py").resolve()
    region = {
        "startLine": 1,
        "startColumn": 5,
        "endLine": 1,
        "endColumn": 4 if fault == "reversed_span" else 6,
    }
    location = {
        "artifactLocation": {
            "uri": (
                source.with_name("other.py") if fault == "other_file" else source
            ).as_uri()
        },
        "region": region,
    }
    finding = {
        "ruleId": "F401",
        "level": "error",
        "message": {"text": "bound finding"},
        "locations": [{"physicalLocation": location}],
    }
    report = {
        "version": "1.0" if fault == "bad_version" else "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "ty" if fault == "wrong_tool" else "ruff",
                        "version": "test",
                    }
                },
                "results": [] if fault == "nonzero_clean" else [finding],
            }
        ],
    }
    assert (
        diagnostics._report(json.dumps(report), "ruff", source, 1)["standing"]
        == "incomplete"
    )
