"""Exercise state-relative witnesses through a real sandboxed receiver build."""

import hashlib
import json
from pathlib import Path
from textwrap import dedent

import pytest

from uroboros.harness import build, contract, detective, model


def _literal(value):
    return {"literal": value}


def _case(name):
    return {"case": name}


def _ref(name, *alternatives):
    term = {"ref": name}
    if alternatives:
        term["alternatives"] = list(alternatives)
    return term


def _op(name, *args):
    return {"op": name, "args": list(args)}


def _binding(identifier, subject, value, line):
    return {
        "id": identifier,
        "subject": subject,
        "phase": "after",
        "value": value,
        "source_lines": [line],
    }


def _step(identifier, method, args, result, line, *bindings):
    step = {
        "id": identifier,
        "method": method,
        "args": args,
        "kwargs": {},
        "expect": {"return": result},
        "source_lines": [line],
    }
    if bindings:
        step["bindings"] = list(bindings)
    return step


def _docstore():
    prose = (
        "put_at stores the value until now plus ttl and returns the value.\n"
        "capture saves the value and its remaining lifetime at now, returning None.\n"
        "restore installs the saved value with expiry now plus its saved remaining lifetime, returning True.\n"
        "get_at returns the value before its expiry, or None at or after expiry.\n\n"
        "put_at(7, 0, 10) returns 7\n"
        "capture(2) returns None\n"
        "restore(20) returns True\n"
        "get_at(20) returns 7\n"
        "get_at(30) returns None\n"
    )
    initial_expiry = _binding(
        "initial_expiry",
        "expiry established by the write",
        _op("add", _case("written_at"), _case("ttl")),
        1,
    )
    saved_lifetime = _binding(
        "saved_lifetime",
        "lifetime remaining at capture",
        _op("sub", _ref("initial_expiry"), _case("captured_at")),
        2,
    )
    restored_expiry = _binding(
        "restored_expiry",
        "expiry relative to restore",
        _op("add", _case("restored_at"), _ref("saved_lifetime")),
        3,
    )
    renewed_expiry = _binding(
        "renewed_expiry",
        "expiry under a restart of the full original lifetime",
        _op("add", _case("restored_at"), _case("ttl")),
        3,
    )
    read = _op(
        "if",
        _op(
            "lt",
            _case("observed_at"),
            _ref("restored_expiry", "initial_expiry", "renewed_expiry"),
        ),
        _case("document_value"),
        _literal(None),
    )
    bindings = {
        "format": "uroboros.state-bindings/1",
        "histories": [
            {
                "id": "expiry_after_restore",
                "cases": [
                    {
                        "document_value": 7,
                        "written_at": 0,
                        "ttl": 10,
                        "captured_at": capture,
                        "restored_at": 20,
                        "observed_at": 25,
                    }
                    for capture in (2, 7)
                ],
                "steps": [
                    _step(
                        "write",
                        "put_at",
                        [_case("document_value"), _case("written_at"), _case("ttl")],
                        _case("document_value"),
                        1,
                        initial_expiry,
                    ),
                    _step(
                        "save",
                        "capture",
                        [_case("captured_at")],
                        _literal(None),
                        2,
                        saved_lifetime,
                    ),
                    _step(
                        "reload",
                        "restore",
                        [_case("restored_at")],
                        _literal(True),
                        3,
                        restored_expiry,
                        renewed_expiry,
                    ),
                    _step("observe", "get_at", [_case("observed_at")], read, 4),
                ],
            }
        ],
    }
    interface = dedent("""\
        class DocumentStore:
            def put_at(self, value: int, now: int, ttl: int) -> int: ...
            def capture(self, now: int) -> None: ...
            def restore(self, now: int) -> bool: ...
            def get_at(self, now: int) -> int | None: ...
        """)
    starter = dedent("""\
        from base import DocumentStore

        class Documents(DocumentStore):
            def __init__(self):
                self.value = None
                self.expiry = 0
                self.lifetime = 0
                self.saved = None

            def put_at(self, value: int, now: int, ttl: int) -> int:
                self.value = value
                self.expiry = now + ttl
                self.lifetime = ttl
                return 0

            def capture(self, now: int) -> None:
                self.saved = (self.value, self.expiry - now)

            def restore(self, now: int) -> bool:
                if self.saved is None:
                    return False
                self.value, _ = self.saved
                self.expiry = now + self.lifetime
                return True

            def get_at(self, now: int) -> int | None:
                return self.value if now < self.expiry else None
        """)
    first = dedent("""\
        def put_at(self, value: int, now: int, ttl: int) -> int:
            self.value = value
            self.expiry = now + ttl
            self.lifetime = ttl
            return value
        """)
    second = dedent("""\
        def restore(self, now: int) -> bool:
            if self.saved is None:
                return False
            self.value, remaining = self.saved
            self.expiry = now + remaining
            return True
        """)
    return {
        "path": "documents.py",
        "prose": prose,
        "binding": "restored_expiry",
        "subject": "expiry relative to restore",
        "observer": "get_at",
        "expected": None,
        "incorrect": 7,
        "teaching_size": 2,
        "replies": (first, second),
        "interface": {
            "module": "base",
            "source": interface,
            "starter": starter,
            "state_bindings": bindings,
        },
    }


def _transactions():
    prose = (
        "put sets the visible value in the active scope and returns None.\n"
        "begin opens a nested scope with the previously visible value and returns None.\n"
        "rollback discards only the innermost scope, exposing its parent again, and returns True.\n"
        "get returns the visible value for the resulting scope.\n\n"
        "put(10) returns None\n"
        "begin() returns None\n"
        "put(20) returns None\n"
        "rollback() returns True\n"
        "get() returns 10\n"
    )
    base = _binding(
        "committed_value", "value in the committed scope", _case("committed"), 1
    )
    outer = _binding(
        "parent_value", "visible value in the parent transaction", _case("outer"), 1
    )
    inner = _binding(
        "inner_value", "visible value in the inner transaction", _case("inner"), 1
    )
    bindings = {
        "format": "uroboros.state-bindings/1",
        "histories": [
            {
                "id": "outer_value_after_inner_rollback",
                "cases": [{"committed": 10, "outer": 20, "inner": 30}],
                "steps": [
                    _step(
                        "write_committed",
                        "put",
                        [_case("committed")],
                        _literal(None),
                        1,
                        base,
                    ),
                    _step("open_outer", "begin", [], _literal(None), 2),
                    _step(
                        "write_outer", "put", [_case("outer")], _literal(None), 1, outer
                    ),
                    _step("open_inner", "begin", [], _literal(None), 2),
                    _step(
                        "write_inner", "put", [_case("inner")], _literal(None), 1, inner
                    ),
                    _step("discard_inner", "rollback", [], _literal(True), 3),
                    _step(
                        "observe",
                        "get",
                        [],
                        _ref("parent_value", "committed_value", "inner_value"),
                        4,
                    ),
                ],
            }
        ],
    }
    interface = dedent("""\
        class TransactionalValue:
            def put(self, value: int) -> None: ...
            def begin(self) -> None: ...
            def rollback(self) -> bool: ...
            def get(self) -> int | None: ...
        """)
    starter = dedent("""\
        from base import TransactionalValue

        class Transactions(TransactionalValue):
            def __init__(self):
                self.values = [None]

            def put(self, value: int) -> None:
                self.values[-1] = value
                return False

            def begin(self) -> None:
                self.values.append(self.values[-1])

            def rollback(self) -> bool:
                if len(self.values) == 1:
                    return False
                while len(self.values) > 1:
                    self.values.pop()
                return True

            def get(self) -> int | None:
                return self.values[-1]
        """)
    first = dedent("""\
        def put(self, value: int) -> None:
            self.values[-1] = value
        """)
    second = dedent("""\
        def rollback(self) -> bool:
            if len(self.values) == 1:
                return False
            self.values.pop()
            return True
        """)
    return {
        "path": "transactions.py",
        "prose": prose,
        "binding": "parent_value",
        "subject": "visible value in the parent transaction",
        "observer": "get",
        "expected": 20,
        "incorrect": 10,
        "teaching_size": 1,
        "replies": (first, second),
        "interface": {
            "module": "base",
            "source": interface,
            "starter": starter,
            "state_bindings": bindings,
        },
    }


def _load(path):
    return json.loads(path.read_text())


def _run(case, path, writer, *, monkeypatch, use_cli):
    if not use_cli:
        spec = {key: case[key] for key in ("path", "prose", "interface")}
        return build.build(spec, path, "qwen3.5-4b", chat=writer, interface_attempts=2)
    brief = path.parent / "brief.txt"
    base = path.parent / "base.py"
    starter = path.parent / case["path"]
    bindings = path.parent / "bindings.json"
    brief.write_text(case["prose"])
    base.write_text(case["interface"]["source"])
    starter.write_text(case["interface"]["starter"])
    bindings.write_text(json.dumps(case["interface"]["state_bindings"]))
    monkeypatch.setattr(model, "chat", writer)
    code = contract.main(
        [
            "--model",
            "qwen3.5-4b",
            "build",
            str(brief),
            "--path",
            case["path"],
            "--interface",
            str(base),
            "--starter",
            str(starter),
            "--state-bindings",
            str(bindings),
            "--interface-attempts",
            "2",
            "--out",
            str(path),
        ]
    )
    result = _load(path / "build.json")
    assert code == 0, result
    return result


@pytest.mark.parametrize(
    ("make_case", "use_cli"), [(_docstore, True), (_transactions, False)]
)
def test_checked_state_binding_reaches_the_next_writer(
    make_case, use_cli, tmp_path, monkeypatch, python_receiver_reply
):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    case = make_case()
    out = tmp_path / "run"
    requests = []

    def writer(endpoint, payload, timeout, api):
        content = payload["messages"][-1]["content"]
        requests.append(payload)
        assert case["binding"] in content
        if len(requests) == 1:
            assert case["subject"] in content
            return python_receiver_reply(case["replies"][0])
        assert len(requests) == 2, "unexpected writer call"
        attempt = out / "attempt_01"
        decision = _load(attempt / "decision.json")
        receipt = _load(attempt / "candidate" / "observations.json")
        passed = {row["id"] for row in receipt["rows"] if row["status"] == "passed"}
        assert {f"history:0:{i}" for i in range(5)} <= passed
        contradicted = [
            row for row in receipt["rows"] if row["status"] == "contradicted"
        ]
        assert len(contradicted) == 1
        row = contradicted[0]
        assert row["step"]["method"] == case["observer"]
        assert row["step"]["expect"] == {"return": case["expected"]}
        assert row["observed"] == {"return": case["incorrect"]}
        assert decision["selected"] and decision["gained"] and not decision["lost"]
        assert decision["next_action"] == "retain_progress"
        assert row["id"] in content and '"contradicted"' in content
        bound = _load(out / "receiver_contract.json")["semantics"]["state_bindings"]
        (point,) = _load(attempt / "candidate" / "binding_contradictions.json")
        assert point["source_sha256"] == decision["candidate"]
        assert point["behavior_basis"] == decision["transition"]["basis"]
        assert point["binding_basis"] == bound["basis"]
        assert point["id"] == row["id"]
        assert point["witness"]["references"] == [case["binding"]]
        assert point["witness"]["source_lines"] == [4]
        assert point["source_sha256"] in content and point["binding_basis"] in content
        return python_receiver_reply(case["replies"][1])

    result = _run(case, out, writer, monkeypatch=monkeypatch, use_cli=use_cli)
    assert result["outcome"] == "checked_histories", result
    assert len(requests) == 2
    assert all(
        _load(out / f"attempt_{i:02d}" / "request.json") == p
        for i, p in enumerate(requests, 1)
    )
    bound = _load(out / "receiver_contract.json")["semantics"]["state_bindings"]
    assert case["binding"] in json.dumps(bound["contract"])
    assert bound["authority"]["standing"] == "authored_input"
    assert bound["policy"]["operator"] == "substitute_state_reference"
    assert bound["policy"]["size"] == case["teaching_size"]
    selected = Path(result["selected"])
    assert (
        hashlib.sha256(selected.read_bytes()).hexdigest() == result["selected_sha256"]
    )
    before = _load(out / "attempt_01" / "candidate" / "observations.json")
    after = _load(selected.parent / "observations.json")
    assert before["test_inventory"] == after["test_inventory"]
    assert {row["id"] for row in before["rows"]} == {row["id"] for row in after["rows"]}
    assert all(row["status"] == "passed" for row in after["rows"])
    assert result["attempts"][1]["candidate"] == result["selected_sha256"]
