"""Build receiver obligations before asking a writer and repair from an independent observation."""

import hashlib
import json
from pathlib import Path

import pytest

from uroboros.harness import build, detective


def _spec():
    return {
        "path": "lamp_impl.py",
        "prose": "A lamp starts dark. Press toggles it. Read reports whether it is lit.\n\n"
        "read() returns False\npress() returns None\nread() returns True\npress() returns None\nread() returns False",
        "interface": {
            "module": "lamp",
            "source": "class Lamp:\n    def press(self) -> None: pass\n    def read(self) -> bool: pass",
            "starter": "from lamp import Lamp\nclass DeskLamp(Lamp):\n    pass\n",
        },
    }


def test_stateful_repair_uses_receiver_history(tmp_path, typed_receiver_reply):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    replies = iter(
        (
            "def read(self): return False\ndef press(self): pass",
            "def __init__(self): self.on = False\ndef press(self): self.on = not self.on\ndef read(self): return self.on",
        )
    )
    requests = []

    def writer(endpoint, payload, timeout, api):
        requests.append(payload)
        schema = payload["format"]
        assert schema["properties"]["bodies"]["properties"]["press"] == {"$ref": "#/$defs/suite"}
        assert schema["$defs"]["suite"]["type"] == "array"
        return typed_receiver_reply(next(replies))

    out = tmp_path / "run"
    r = build.build(_spec(), out, "qwen3.5-4b", chat=writer, interface_attempts=2)
    assert r["outcome"] == "checked_histories", r
    assert Path(r["selected"]).read_text().startswith("from lamp import Lamp")
    steps = json.loads((out / "receiver_contract.json").read_text())["semantics"]["histories"][0]["steps"]
    assert [s["expect"]["return"] for s in steps] == [False, None, True, None, False]
    assert "contradicted" in requests[1]["messages"][-1]["content"]
    for name, digest in r["observer_sha256"].items():
        assert hashlib.sha256((out / "observer" / name).read_bytes()).hexdigest() == digest
    handoff = requests[1]["messages"][-1]["content"]
    assert '"executed_prefix"' in handoff and '"attributes"' in handoff
    first = json.loads((out / "attempt_01/candidate/observations.json").read_text())
    assert [row["status"] for row in first["rows"][:3]] == ["passed", "passed", "contradicted"]
    assert first["rows"][1]["receiver_change"]["code"] == "receiver:compared"
    assert r["observations_passed"] == 5 and r["attempts"][0]["selected"]
    assert r["line"] is None


def test_conflicting_example_stops_before_writer(tmp_path):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    spec = _spec()
    spec["prose"] += "\n\nread() returns True"
    result = build.build(spec, tmp_path / "r", "qwen3.5-4b", chat=lambda *args: pytest.fail("writer before contract"))
    assert result["outcome"] == "refused"
    assert result["residuals"][0]["code"] == "state_contract:conflicting_history"


def test_constructor_and_in_place_early_success(tmp_path):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    spec = {
        "path": "store.py",
        "prose": "Remember the initial value until it is changed.",
        "interface": {
            "module": None,
            "source": "class Store:\n def __init__(self, seed): self.v = seed\n def read(self): return self.v\n def change(self, v): self.v = v",
            "histories": [
                {
                    "construct": {"args": ["start"]},
                    "steps": [
                        {"method": "read", "args": [], "expect": {"return": "start"}},
                        {"method": "change", "args": [True]},
                        {"method": "read", "args": [], "expect": {"return": True}},
                    ],
                }
            ],
        },
    }
    spec["interface"]["starter"] = spec["interface"]["source"]
    result = build.build(
        spec, tmp_path / "ok", "qwen3.5-4b", chat=lambda *args: pytest.fail("baseline already meets contract")
    )
    assert result["outcome"] == "checked_histories", result
    spec["interface"]["histories"][0]["steps"][-1]["expect"]["return"] = 1
    result = build.build(spec, tmp_path / "wrong", "qwen3.5-4b", interface_attempts=1, chat=lambda *args: ("", {}))
    assert result["outcome"] == "refused"


def test_skipped_test_cannot_complete_the_build(tmp_path):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    spec = _spec()
    spec["interface"]["starter"] = (
        "from lamp import Lamp\nclass DeskLamp(Lamp):\n def __init__(self): self.on = False\n def press(self) -> None: self.on = not self.on\n def read(self) -> bool: return self.on"
    )
    spec["interface"]["tests"] = {
        "checks.py": "import unittest\nclass Tests(unittest.TestCase):\n @unittest.skip('unknown')\n def test_optional(self): pass"
    }
    result = build.build(spec, tmp_path / "skipped", "qwen3.5-4b", interface_attempts=1, chat=lambda *args: ("", {}))
    assert result["outcome"] == "refused"
    obs = json.loads((tmp_path / "skipped" / "baseline" / "observations.json").read_text())
    assert obs["rows"][-1]["status"] == "unobserved"
