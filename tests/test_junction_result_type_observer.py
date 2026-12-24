"""Check exact runtime type receipts through the bounded Detective observer."""

import hashlib
import sys
import types

import pytest

from uroboros.harness import junction_observer as observer

MODULE = "typed_subject"
OWNER = f"{MODULE}.py::report"
SOURCE = """\
class Number(int):
    def __deepcopy__(self, memo):
        return int(self)

def report(value, /, *, fallback=None):
    if value == "raise":
        raise ValueError("fixture")
    if value == "subclass":
        return Number(1)
    return fallback if value is None else value
"""


@pytest.fixture
def source(tmp_path, monkeypatch):
    path = tmp_path / f"{MODULE}.py"
    path.write_text(SOURCE)
    (tmp_path / "pyproject.toml").write_text('[tool.pytest.ini_options]\npythonpath = ["."]\n')
    monkeypatch.setattr(sys, "pycache_prefix", str(tmp_path / "empty-cache"))
    monkeypatch.delitem(sys.modules, MODULE, raising=False)
    yield path, hashlib.sha256(SOURCE.encode()).hexdigest()
    sys.modules.pop(MODULE, None)


def test_typed_returns_observes_builtins_and_preserves_original_call_text(source):
    path, digest = source
    calls = ["report(1)", "report(True)", "report(1.0)", "report(None, fallback = 'yes')", "report(None)"]
    result = observer.typed_returns(str(path.parent), OWNER, calls, digest)
    assert result == {
        "status": "observed",
        "source_sha256": digest,
        "records": {
            call: {"call": call, "observed": {"returns": rendered}, "result_type": kind}
            for call, rendered, kind in zip(calls, ["1", "True", "1.0", "'yes'", "None"], ["int", "bool", "float", "str", "NoneType"], strict=True)
        },
    }


def test_typed_returns_refuses_nonliteral_calls_and_keeps_other_receipts(source):
    path, digest = source
    refused = {
        "report(": "syntax",
        "module.report(1)": "target",
        "other(1)": "target",
        "report(*[1])": "literal_arguments",
        "report(**{'value': 1})": "arguments",
        "report(None, fallback=1, fallback=2)": "arguments",
        "report(int('1'))": "literal_arguments",
        "report([1] * 4)": "literal_arguments",
        "report(value=1)": "signature",
        "report('raise')": "raised_unsupported",
    }
    result = observer.typed_returns(str(path.parent), OWNER, [*refused, "report(-1)"], digest)
    assert result["status"] == "observed"
    assert result["records"] == {
        **{call: {"status": "unread", "code": f"result_type:{reason}"} for call, reason in refused.items()},
        "report(-1)": {"call": "report(-1)", "observed": {"returns": "-1"}, "result_type": "int"},
    }


def test_typed_returns_refuses_a_subclass_with_a_builtin_deepcopy(source):
    path, digest = source
    result = observer.typed_returns(str(path.parent), OWNER, ["report('subclass')"], digest)
    assert result["records"]["report('subclass')"] == {
        "status": "unread",
        "code": "result_type:observation_type_mismatch",
    }


def test_typed_returns_rejects_changed_source_and_preloaded_owner(source, monkeypatch):
    path, digest = source
    args = (str(path.parent), OWNER, ["report(1)"])
    assert observer.typed_returns(*args, "0" * 64)["code"] == "result_type:source_changed"
    monkeypatch.setitem(sys.modules, MODULE, types.ModuleType(MODULE))
    assert observer.typed_returns(*args, digest)["code"] == "result_type:owner_preloaded"


def test_typed_returns_rejects_symlink_escape_and_call_limit(source):
    path, digest = source
    inner = path.parent / "inner"
    inner.mkdir()
    (inner / path.name).symlink_to(path)
    assert observer.typed_returns(str(inner), OWNER, ["report(1)"], digest)["code"] == "result_type:path"
    calls = [f"report({index})" for index in range(observer.MAX_TYPE_CALLS + 1)]
    assert observer.typed_returns(str(path.parent), OWNER, calls, digest)["code"] == "result_type:call_limit"


def test_typed_returns_discards_receipts_if_source_changes_during_replay(source, monkeypatch):
    path, digest = source
    point = observer._point

    def changed(*args, **kwargs):
        result = point(*args, **kwargs)
        path.write_text(SOURCE + "\n# changed\n")
        return result

    monkeypatch.setattr(observer, "_point", changed)
    assert observer.typed_returns(str(path.parent), OWNER, ["report(1)"], digest) == {
        "status": "unread",
        "code": "result_type:source_changed",
    }
