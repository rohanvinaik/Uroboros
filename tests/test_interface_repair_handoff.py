"""Verify the evidence, budget and construction the stock build actually sends."""

import json

import pytest

from uroboros.harness import build, detective

STARTER = """class DispatchBoard:
    def __init__(self):
        self.outbox = []
        self.display = ""
    def post(self, label: str) -> int:
        return len(label)
    def refresh(self):
        self.display = self.outbox[-1] if self.outbox else ""
    def read(self) -> str:
        return self.display
"""


def run_spec(tmp_path, chat, *, starter=STARTER, prose=None, attempts=3):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")
    spec = {
        "path": "board.py",
        "prose": prose
        or (
            'read() returns ""\n\npost("lime") returns 4\nrefresh() returns None\nread() returns "lime"'
        ),
        "interface": {"source": STARTER, "starter": starter, "module": None},
    }
    return build.build(
        spec, tmp_path, "qwen3.5-4b", chat=chat, interface_attempts=attempts
    )


def test_repeat_can_reopen_a_single_construction_with_its_own_budget(tmp_path):
    payloads = []

    def writer(endpoint, payload, timeout, api):
        payloads.append(payload)
        if "format" in payload:
            return json.dumps(
                {"body": "self.outbox.append(label)\nreturn len(label)"}
            ), {}
        return "def post(self, label: str) -> int:\n    return len(label)", {}

    dest = tmp_path / "run"
    result = run_spec(dest, writer)
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert "format" not in payloads[0] and "format" in payloads[-1]
    assert "DispatchBoard.post" in payloads[-1]["messages"][0]["content"]
    assert "outbox" in payloads[-1]["messages"][-1]["content"]
    for row, payload in zip(result["attempts"], payloads, strict=True):
        saved = json.loads(
            (dest / f"attempt_{row['number']:02}" / "budget.json").read_text()
        )
        assert saved["write_budget"]["num_predict"] == payload["options"]["num_predict"]
        assert saved["sigma"]["sigma"] is not None


def test_source_findings_reach_subsequent_writer_and_never_replace_behavior(tmp_path):
    prompts = []

    def writer(endpoint, payload, timeout, api):
        prompts.append(payload["messages"][-1]["content"])
        return "def read(self): return self.display", {}

    dest = tmp_path / "findings"
    result = run_spec(
        dest,
        writer,
        starter=STARTER.replace("return self.display", "return missing_value"),
        prose='read() returns ""\nread() returns ""',
        attempts=1,
    )
    assert result["outcome"] == "checked_histories", result["residuals"]
    record = json.loads((dest / "baseline" / "repair_guidance.json").read_text())
    lint = record["static"]["tools"]["ruff"]
    if lint["standing"] == "findings":
        assert "F821" in prompts[0] and "missing_value" in prompts[0]
    else:
        assert lint["standing"] in {"unavailable", "incomplete"}


@pytest.mark.parametrize(
    ("statement", "correction"),
    [
        ("import pathlib", "Remove the new import of pathlib."),
        ("import re as len", "Keep the existing binding of len."),
    ],
)
def test_import_refusal_gives_the_next_writer_the_applicable_correction(tmp_path, statement, correction):
    payloads = []

    def writer(endpoint, payload, timeout, api):
        payloads.append(payload)
        edit = "def post(self, label):\n    self.outbox.append(label)\n    return len(label)"
        return (statement + "\n" + edit if len(payloads) == 1 else edit), {}

    result = run_spec(tmp_path / "run", writer, attempts=2)
    assert result["outcome"] == "checked_histories", result
    assert result["attempts"][0]["code"] == "interface:import"
    assert correction in payloads[1]["messages"][-1]["content"]
