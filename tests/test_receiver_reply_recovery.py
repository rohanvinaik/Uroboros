"""Public build.build tests for incomplete-reply recovery and duplicate-method repair.

A fake chat callback stands in for the model; no production code is changed.
"""

import ast
import json

import pytest

from uroboros.harness import build, detective

BOARD = """class DispatchBoard:
    def __init__(self):
        self.display = \"\"

    def post(self, label: str) -> int:
        self.display = label.upper()
        return len(label)

    def read(self) -> str:
        return self.display
"""

STARTER = ast.unparse(ast.parse(BOARD)) + "\n"

BOARD_PROSE = 'read() returns ""\n\npost("lime") returns 4\nread() returns "lime"'

VALID_PARTIAL = (
    "def post(self, label: str) -> int:\n"
    "    self.display = label\n"
    "    return len(label)\n"
)

DUP_REPLY = (
    "def post(self, label: str) -> int:\n"
    "    self.display = label\n"
    "    return len(label)\n\n"
    "def post(self, label: str) -> int:\n"
    "    self.display = label.lower()\n"
    "    return len(label)\n"
)


def _need_sandbox():
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")


def _spec():
    return {
        "path": "board.py",
        "prose": BOARD_PROSE,
        "interface": {"source": BOARD, "starter": STARTER, "module": None},
    }


def _budget(payload):
    opts = payload.get("options", {})
    return opts.get("num_predict", payload.get("num_predict"))


def test_length_reply_is_never_decoded_and_retries_once(tmp_path):
    _need_sandbox()
    payloads = []

    def chat(endpoint, payload, timeout, api):
        payloads.append(payload)
        if len(payloads) == 1:
            return VALID_PARTIAL, {"done_reason": "length", "output_tokens": _budget(payload)}
        return VALID_PARTIAL, {"done_reason": "stop"}

    out = tmp_path / "run"
    result = build.build(_spec(), out, "qwen3.5-4b", chat=chat, interface_attempts=1)

    assert len(payloads) == 2, result
    first = result["attempts"][0]
    assert first["code"] == "interface:reply_incomplete"
    assert first["disposition"]["retry_cause"] == "output_allowance_spent"
    assert first["counters"]["completed_replies"] == 0
    assert not (out / "attempt_01" / "candidate").exists()
    assert result["attempts"][1]["counters"]["completed_replies"] == 1
    assert result["outcome"] == "checked_histories"

    # Same scope and thinking; no schema introduced by the length retry.
    assert ("format" in payloads[0]) == ("format" in payloads[1])
    assert payloads[0]["think"] is payloads[1]["think"] is False
    b0, b1 = _budget(payloads[0]), _budget(payloads[1])
    assert b1 == 2 * b0 == 32768


def test_repeated_length_is_bounded_with_typed_refusal(tmp_path):
    _need_sandbox()
    payloads = []

    def chat(endpoint, payload, timeout, api):
        payloads.append(payload)
        return VALID_PARTIAL, {"done_reason": "length"}

    result = build.build(_spec(), tmp_path / "run", "qwen3.5-4b", chat=chat, interface_attempts=1)

    assert len(payloads) == 2, result
    assert len(result["attempts"]) == 2
    assert all(a["code"] == "interface:reply_incomplete" for a in result["attempts"])
    assert result.get("selected") is None
    assert result["outcome"] == "refused"
    assert result["residuals"][0]["code"] == "interface:reply_incomplete_exhausted"
    assert result["attempts"][0]["disposition"]["retry_cause"] == "backend_length_stop"


@pytest.mark.parametrize("missing_read", [False, True])
def test_duplicate_method_stays_recorded_and_forces_group_schema(tmp_path, missing_read):
    _need_sandbox()
    payloads = []

    def chat(endpoint, payload, timeout, api):
        payloads.append(payload)
        if "format" not in payload:
            return DUP_REPLY, {"done_reason": "stop"}
        return json.dumps({"post": "self.display = label\nreturn len(label)", "read": "return self.display"}), {"done_reason": "stop"}

    out = tmp_path / "run"
    spec = _spec()
    if missing_read:
        cls = ast.parse(STARTER).body[0]
        assert isinstance(cls, ast.ClassDef)
        cls.body = [node for node in cls.body if getattr(node, "name", None) != "read"]
        cls.bases = [ast.Name(id="DispatchBoardBase", ctx=ast.Load())]
        spec["interface"] = {
            "module": "board_base",
            "source": BOARD.replace("class DispatchBoard:", "class DispatchBoardBase:"),
            "starter": "from board_base import DispatchBoardBase\n\n" + ast.unparse(cls) + "\n",
        }
    result = build.build(spec, out, "qwen3.5-4b", chat=chat, interface_attempts=2)

    assert len(payloads) == 2, result
    first = result["attempts"][0]
    assert first["code"] == "interface:duplicate_method"
    assert first["next_action"] == "construct_patch_reissue"
    assert not (out / "attempt_01" / "candidate").exists()

    wire = payloads[1]["format"]
    assert set(wire["properties"]) == {"__init__", "post", "read"}
    assert wire["additionalProperties"] is False

    second = result["attempts"][1]
    assert second["code"] == "interface:observed"
    assert second["selected"] is True
    assert result["outcome"] == "checked_histories"


@pytest.mark.parametrize("bad", ["def post(self, label:\n    return 1\n", "this is not python at all ("])
def test_syntax_error_reported_independent_of_length(tmp_path, bad):
    _need_sandbox()
    payloads = []

    def chat(endpoint, payload, timeout, api):
        payloads.append(payload)
        return bad, {"done_reason": "stop"}

    result = build.build(_spec(), tmp_path / "run", "qwen3.5-4b", chat=chat, interface_attempts=1)

    assert result["attempts"], result
    assert result["attempts"][0]["code"] == "interface:syntax"
    assert result["attempts"][0]["counters"]["completed_replies"] == 1
    assert result.get("selected") is None
