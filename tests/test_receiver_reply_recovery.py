"""Public build.build tests for incomplete-reply recovery and duplicate-method repair.

A fake chat callback stands in for the model; no production code is changed.
"""

import ast
import json

import pytest

from uroboros.harness import build, detective

pytestmark = pytest.mark.usefixtures("archived_receiver_wire")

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


# ---------------------------------------------------------------------------
# Added tests: repetition recovery, transport timeout, import gate.
# ---------------------------------------------------------------------------

_PERIOD = bytes((i * 37 + 11) % 251 for i in range(256))
_REPEATED_SUFFIX = (
    "".join(chr(97 + b % 26) for b in _PERIOD) + "\n"
) * 5


def test_repeated_suffix_at_length_grant_is_classified_before_decode(tmp_path):
    _need_sandbox()
    assert len(_REPEATED_SUFFIX.encode()) >= 1024
    payloads = []

    def chat(endpoint, payload, timeout, api):
        payloads.append(payload)
        if len(payloads) == 1:
            reply = VALID_PARTIAL + "# " + _REPEATED_SUFFIX
            return reply, {"done_reason": "length", "output_tokens": _budget(payload)}
        assert "post" in payload["format"]["properties"]
        return json.dumps({"post": "self.display = label\nreturn len(label)"}), {"done_reason": "stop"}

    out = tmp_path / "run"
    result = build.build(_spec(), out, "qwen3.5-4b", chat=chat, interface_attempts=1)

    first = result["attempts"][0]
    assert first["code"] == "interface:reply_repetition", result
    assert first["next_action"] == "reissue_scoped_after_repetition"
    assert first["counters"]["completed_replies"] == 0
    assert not (out / "attempt_01" / "candidate").exists()

    # No larger grant: the allowance is not doubled for a repetition.
    assert len(payloads) == 2, result
    assert _budget(payloads[1]) == _budget(payloads[0])
    assert payloads[1].get("stream") == payloads[0].get("stream")

    second = result["attempts"][1]
    assert second["counters"]["completed_replies"] == 1
    assert second["baseline"] == first["baseline"]
    assert result["outcome"] == "checked_histories"


def test_repeated_scoped_output_has_no_equivalent_reissue(tmp_path):
    _need_sandbox()
    payloads = []

    def chat(endpoint, payload, timeout, api):
        payloads.append(payload)
        return _REPEATED_SUFFIX, {"done_reason": "length", "output_tokens": _budget(payload)}

    out = tmp_path / "run"
    result = build.build(_spec(), out, "qwen3.5-4b", chat=chat, interface_attempts=2)
    assert len(payloads) == 2
    first, second = result["attempts"]
    assert first["next_action"] == "reissue_scoped_after_repetition"
    assert second["next_action"] == "stop_for_reply_repetition"
    assert second["baseline"] == first["baseline"]
    assert result["residuals"][0]["code"] == "interface:reply_repetition_exhausted"
    assert result["residuals"][0]["detail"]["why"] == "no_alternative_form"


def test_scoped_declaration_refusal_preserves_the_next_wire_scope(tmp_path):
    _need_sandbox()
    payloads = []

    def chat(endpoint, payload, timeout, api):
        payloads.append(payload)
        if len(payloads) == 1:
            return DUP_REPLY, {"done_reason": "stop"}
        body = "self.display = label\nreturn len(label)"
        if len(payloads) == 2:
            body = "from collections import deque\n" + body
        return json.dumps({"post": body}), {"done_reason": "stop"}

    out = tmp_path / "run"
    result = build.build(_spec(), out, "qwen3.5-4b", chat=chat, interface_attempts=3)
    assert len(payloads) == 3
    assert payloads[1]["format"] == payloads[2]["format"]
    rejected, selected = result["attempts"][1:]
    assert rejected["code"] == "construction:declaration"
    assert rejected["reissue_scoped_cell"]["method"] == "post"
    assert rejected["next_action"] == "reissue_scoped_cell"
    assert not (out / "attempt_02" / "candidate").exists()
    assert rejected["baseline"] == selected["baseline"]
    assert result["outcome"] == "checked_histories"


def test_timeout_with_no_reply_is_transport_unavailable(tmp_path):
    _need_sandbox()
    calls = []

    def chat(endpoint, payload, timeout, api):
        calls.append(payload)
        raise TimeoutError("no reply")

    out = tmp_path / "run"
    result = build.build(_spec(), out, "qwen3.5-4b", chat=chat, interface_attempts=1)

    assert calls, result
    assert result.get("selected") is None
    codes = [a["code"] for a in result["attempts"]]
    assert codes, result
    assert all(c == "interface:transport_unavailable" for c in codes), codes
    assert all(a["counters"]["completed_replies"] == 0 for a in result["attempts"])
    assert not (out / "attempt_01" / "candidate").exists()


def _group_reply(post_body):
    return json.dumps({"post": post_body, "read": "return self.display"}), {"done_reason": "stop"}


def test_allowed_toplevel_import_before_wrapper_with_local_helper(tmp_path):
    _need_sandbox()
    payloads = []
    body = (
        "def _norm(value):\n"
        "    return value\n"
        "self.display = _norm(label)\n"
        "return len(label)"
    )
    wrapped = (
        "from collections import deque\n\n"
        "def post(self, label: str) -> int:\n"
        "    def _norm(value):\n"
        "        return value\n"
        "    self.display = _norm(label)\n"
        "    return len(label)\n"
    )
    plain = (
        "def post(self, label: str) -> int:\n"
        "    def _norm(value):\n"
        "        return value\n"
        "    self.display = _norm(label)\n"
        "    return len(label)\n"
    )

    def chat(endpoint, payload, timeout, api):
        payloads.append(payload)
        if "format" not in payload:
            # Completed patch carrying a duplicate: import + exact wrapper first,
            # then another allowed plain exact wrapper.
            return wrapped + "\n" + plain, {"done_reason": "stop"}
        return _group_reply(body)

    out = tmp_path / "run"
    result = build.build(_spec(), out, "qwen3.5-4b", chat=chat, interface_attempts=2)

    first = result["attempts"][0]
    assert first["code"] == "interface:duplicate_method", result
    assert first["next_action"] == "construct_patch_reissue"
    assert first["counters"]["completed_replies"] == 1
    assert len(payloads) == 2
    assert "format" in payloads[1]
    assert payloads[1]["format"]["additionalProperties"] is False

    second = result["attempts"][1]
    assert second["code"] == "interface:observed"
    assert second["selected"] is True
    assert result["outcome"] == "checked_histories"


def test_unlisted_module_import_is_refused_by_patch_gate(tmp_path):
    _need_sandbox()
    payloads = []
    evil = (
        "import socket\n\n"
        "def post(self, label: str) -> int:\n"
        "    self.display = label\n"
        "    return len(label)\n"
    )

    def chat(endpoint, payload, timeout, api):
        payloads.append(payload)
        return evil, {"done_reason": "stop"}

    out = tmp_path / "run"
    result = build.build(_spec(), out, "qwen3.5-4b", chat=chat, interface_attempts=1)

    assert result["attempts"], result
    first = result["attempts"][0]
    assert first["code"].startswith("interface:"), first
    assert first["code"] not in ("interface:observed", "interface:reply_incomplete")
    # A completed reply was spent (budget signal), but nothing was measured.
    assert first["counters"]["completed_replies"] == 1
    assert not (out / "attempt_01" / "candidate").exists()
    assert result.get("selected") is None
    assert result["outcome"] != "checked_histories"


def test_first_signature_refusal_opens_exact_headers_and_composes_with_typed_import(tmp_path):
    _need_sandbox()
    base = (
        "class Base:\n"
        "    def post(self, label: str, /, *, enabled=True) -> list[str]: ...\n"
        "    def read(self) -> dict[str, str] | None: ...\n"
        "    def inactive(self): ...\n"
    )
    starter = (
        "from board_api import Base\nfrom typing import List as Names\n"
        "class Board(Base):\n"
        "    def __init__(self): self.value = None\n"
        "    def _pack(self, label: str) -> Names[str]: return [label]\n"
    )
    spec = {
        "path": "board.py", "prose": 'post("lime") returns ["lime"]\nread() returns {"value": "lime"}',
        "interface": {"module": "board_api", "source": base, "starter": starter, "methods": ["post", "read"]},
    }
    payloads = []
    bodies = {"post": "self.value = label\nreturn list(chain(self._pack(label)))",
              "read": 'return {"value": self.value}', "_pack": "return [label]"}

    def writer(endpoint, payload, timeout, api):
        payloads.append(payload)
        if len(payloads) == 1:
            assert "format" not in payload
            return ("from typing import Optional, Dict\n"
                    "def post(self, label: str, /, *, enabled=True) -> Names[str]:\n"
                    "    from itertools import chain\n"
                    "    self.value = label\n    return list(chain(self._pack(label)))\n"
                    "def read(self) -> Optional[Dict[str, str]]: return {'value': self.value}"), {}
        wire = payload["format"]["properties"]
        assert set(wire) == {"bodies", "imports"}
        assert set(wire["bodies"]["properties"]) == {"__init__", "post", "read", "_pack"}
        if len(payloads) == 2:
            return json.dumps({"bodies": {**bodies, "post": "from itertools import chain\n" + bodies["post"]}}), {}
        assert "editor supplies this binding at module scope: from itertools import chain" in payload["messages"][0]["content"]
        return json.dumps({"bodies": bodies, "imports": "from typing import List as Names"}), {}

    dest = tmp_path / "fixed"
    result = build.build(spec, dest, "qwen3.5-4b", chat=writer, interface_attempts=3)
    assert result["outcome"] == "checked_histories", result["residuals"]
    first, second, last = result["attempts"]
    assert first["code"] == "interface:signature_change"
    assert first["next_action"] == "construct_fixed_signatures"
    assert first["signature_refusal"]["offered"].endswith("-> Names[str]:")
    assert second["code"] == "interface:body_ast"
    assert second["next_action"] == "construct_module_binding"
    assert second["construction_refusal"]["site"]["category"] == "ImportFrom"
    for attempt in (first, second):
        assert attempt["behavioral_observation"] is None and "candidate" not in attempt
    assert first["baseline"] == second["baseline"] == last["baseline"]
    source = (dest / "attempt_03" / "candidate" / "board.py").read_text()
    assert "def post(self, label: str, /, *, enabled=True) -> list[str]:" in source
    assert "def read(self) -> dict[str, str] | None:" in source
    assert source.count("from typing import List as Names") == 1
    assert "from itertools import chain" in source


def test_local_import_inside_method_still_fails_construction(tmp_path):
    _need_sandbox()
    local_import = (
        "def post(self, label: str) -> int:\n"
        "    from collections import deque\n"
        "    self.display = label\n"
        "    return len(label)\n"
    )

    def chat(endpoint, payload, timeout, api):
        return local_import, {"done_reason": "stop"}

    out = tmp_path / "run"
    result = build.build(_spec(), out, "qwen3.5-4b", chat=chat, interface_attempts=1)

    assert result["attempts"], result
    first = result["attempts"][0]
    assert first["code"].startswith("interface:"), first
    assert first["code"] != "interface:observed"
    assert first["counters"]["completed_replies"] == 1
    assert not (out / "attempt_01" / "candidate").exists()
    assert result.get("selected") is None
    assert result["outcome"] != "checked_histories"
