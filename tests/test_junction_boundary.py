"""Obligations for fresh observations of Detective's verified two-call boundary pins.

No mutation search or model is run: the real pin renderer, sandboxed reader,
bounded Detective observer and existing premise decider exercise this seam.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import py_compile
import sys
from pathlib import Path

import pytest

from tests.test_junction import BANDS, DIGEST, KEY, PIN, STORE, bands
from uroboros.harness import detective, junction, learning
from uroboros.harness import junction_observer as observer

RELATION = (
    "result_at = age_band(12)\n"
    "result_before = age_band(11)\n"
    'assert result_at != result_before, "BOUNDARY at age=12: < should discriminate"'
)
PROPERTY = {
    "category": "BOUNDARY", "setup_code": "from bands import age_band", "assertion_code": RELATION,
    "preconditions": ["boundary at age=12 (<)"], "needs_oracle": False,
    "function_key": KEY, "mutant_id": "BOUNDARY_db67ab82", "golden_case": None,
}


def fixture(tmp_path: Path, source: str = BANDS, prop: dict | None = None) -> tuple[Path, dict, dict]:
    """Render the recorded property through Detective's own pin format without executing it."""
    from Detective.certify import _stamp_content_digest
    from Detective.synthesis.oracle_light import ExecutableProperty
    from Detective.synthesis.writer import render_module

    unit = tmp_path / "unit"
    (unit / ".detective").mkdir(parents=True)
    (unit / PIN).parent.mkdir(parents=True)
    (unit / "bands.py").write_text(source)
    (unit / "pyproject.toml").write_text('[tool.pytest.ini_options]\npythonpath = ["."]\n')
    prop = copy.deepcopy(PROPERTY if prop is None else prop)
    stored = {"confidence": 1.0, **prop}
    (unit / ".detective" / "pins.json").write_text(json.dumps({f"{KEY}::{DIGEST}": [stored]}))
    ephemeral = ExecutableProperty(inputs={}, **stored)
    rendered = render_module(KEY, [ephemeral], function_digest=DIGEST)
    (unit / PIN).write_text(_stamp_content_digest(rendered))
    pin = {"path": PIN, "sha256": hashlib.sha256((unit / PIN).read_bytes()).hexdigest(), "source_sha256": hashlib.sha256((unit / "bands.py").read_bytes()).hexdigest()}
    return unit, pin, prop


@pytest.mark.parametrize("code,reason", [
    (None, "syntax"), ("", "form"), ("(", "syntax"),
    (RELATION + "\nextra = 1", "form"),
    (RELATION.replace("result_at =", "other ="), "form"),
    (RELATION.replace(" != ", " == "), "form"),
    (RELATION.replace("age_band(11)", "other(11)"), "target"),
    (RELATION.replace("age_band(12)", "module.age_band(12)"), "target"),
    (RELATION.replace("age_band(12)", "age_band(value)"), "literal_arguments"),
    (RELATION.replace("age_band(12)", "age_band(int('12'))"), "literal_arguments"),
    (RELATION.replace("age_band(12)", "age_band(*[12])"), "literal_arguments"),
    (RELATION.replace("age_band(12)", "age_band(**{'age': 12})"), "arguments"),
    (RELATION.replace("age_band(12)", "age_band(age=12, age=11)"), "arguments"),
    (RELATION.replace('"BOUNDARY at age=12: < should discriminate"', "side_effect()"), "literal_arguments"),
    (RELATION.replace("age_band(12)", "age_band(...)"), "literal_arguments"),
])
def test_only_exact_direct_literal_boundary_shape_is_recognized(code, reason):
    assert observer.boundary_calls(code, KEY) == {"status": "unread", "code": f"boundary:{reason}"}


@pytest.mark.parametrize("owner", [None, "", "age_band", "bands.py::Thing.age_band"])
def test_owner_must_name_one_simple_function(owner):
    assert observer.boundary_calls(RELATION, owner)["code"] == "boundary:owner"


def test_pure_readers_do_not_turn_a_relation_into_return_values():
    assert observer.boundary_calls(RELATION, KEY)["calls"] == [
        {"source_call": "age_band(12)", "args": (12,), "kwargs": {}},
        {"source_call": "age_band(11)", "args": (11,), "kwargs": {}},
    ]
    assert junction.store_records([PROPERTY]) == [{"id": "r0", "unread": "form", "source": "detective_store"}]
    assert junction.file_records("def test_boundary():\n" + "\n".join("    " + line for line in RELATION.splitlines())) == [{"id": "r0", "unread": "form", "source": "test_file"}]


def test_recorded_boundary_is_observed_then_refuted_by_the_existing_premises(tmp_path):
    unit, pin, prop = fixture(tmp_path)
    contract = bands()
    found = junction.run(unit, contract, "age_band", PIN, "fixture-writer", eng=detective.engine())
    rows = found["records"]
    assert [(row["id"], row["call"], row["observed"], row["source"]) for row in rows] == [
        ("r0.0", "age_band(age=12)", {"returns": "'teen'"}, "detective_observation"),
        ("r0.1", "age_band(age=11)", {"returns": "'child'"}, "detective_observation"),
    ]
    for index, row in enumerate(rows):
        provenance = row["provenance"]
        assert provenance["kind"] == "fresh_engine_observation"
        assert provenance["property"] == prop
        assert provenance["pin"] == pin
        assert provenance["source"] == BANDS
        assert provenance["source_sha256"] == pin["source_sha256"]
        assert provenance["call_index"] == index
        assert provenance["source_call"] == ("age_band(12)", "age_band(11)")[index]
        assert provenance["engine_outcome"] == row["observed"]["returns"]
    assert found["check"] == "checked"
    assert found["judged"]["r0.0"]["verdict"] == "contradicts:rule:child"
    assert found["judged"]["r0.1"]["verdict"] == "entailed"
    assert [(item["call"], item["expected"]) for item in found["derived"]] == [("age_band(age=12)", "'child'")]
    assert [item["ending"] for item in found["handbacks"]] == ["intent:contradicts"]
    memory = learning.empty()
    origin = {"kind": "junction", "round": 0, "pin_digest": found["pin_digest"]}
    for row in rows:
        retained = learning.retain(memory, contract, "age_band", row, origin=origin)
        assert retained["status"] == "retained"
        assert retained["judgment"] == found["judged"][row["id"]]
        memory = retained["memory"]
    assert len(memory["rules"]) == 2
    assert all(rule["origin"] == origin for rule in memory["rules"])
    assert memory["rules"][0]["record"] == {"id": "r0.0", "call": "age_band(age=12)", "observed": {"returns": "'teen'"}}


def test_historical_metadata_does_not_block_observations_or_rewrite_the_old_store(tmp_path):
    unit, _pin, prop = fixture(tmp_path)
    store = unit / ".detective" / "pins.json"
    historical = {**prop, "confidence": 0.85, "source_lenses": ["mutation", "diff_analysis"]}
    store.write_text(json.dumps({f"{KEY}::{DIGEST}": [historical]}, indent=2))
    stored_bytes, pin_bytes = store.read_bytes(), (unit / PIN).read_bytes()
    rows = junction.read_records(unit, "age_band", PIN, detective.engine())
    assert [(row["source"], row["call"], row["observed"]) for row in rows] == [
        ("detective_observation", "age_band(age=12)", {"returns": "'teen'"}),
        ("detective_observation", "age_band(age=11)", {"returns": "'child'"}),
    ]
    for row in rows:
        projected = row["provenance"]["property"]
        assert projected == prop
        assert set(projected) == {"category", "setup_code", "assertion_code", "preconditions", "needs_oracle", "function_key", "mutant_id", "golden_case"}
    assert store.read_bytes() == stored_bytes
    assert (unit / PIN).read_bytes() == pin_bytes


@pytest.mark.parametrize("change", ["body", "stamp", "store"])
def test_no_fresh_observation_without_exact_pin_correspondence(tmp_path, change):
    unit, _pin, _prop = fixture(tmp_path)
    path = unit / PIN
    if change == "body":
        path.write_text(path.read_text() + "\n# changed\n")
    elif change == "stamp":
        source = path.read_text()
        header, separator, body = source.partition("\n")
        path.write_text(header[:-1] + ("0" if header[-1] != "0" else "1") + separator + body)
    else:
        (unit / ".detective" / "pins.json").write_text(json.dumps({f"{KEY}::{DIGEST}": STORE}))
    assert junction.read_records(unit, "age_band", PIN, detective.engine()) == [{"id": "r0", "unread": "form", "source": "test_file"}]


def test_worker_loads_exact_helper_without_importing_uroboros(tmp_path, monkeypatch):
    unit, _pin, _prop = fixture(tmp_path)
    no_package = '''
import sys
class NoUroboros:
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "uroboros" or fullname.startswith("uroboros."):
            raise ImportError("engine has no Uroboros package")
sys.meta_path.insert(0, NoUroboros())
'''
    monkeypatch.setattr(junction, "_STORE_READER", no_package + junction._STORE_READER)
    rows = junction.read_records(unit, "age_band", PIN, detective.engine())
    assert [row["observed"]["returns"] for row in rows] == ["'teen'", "'child'"]


def test_worker_compiles_current_source_without_deleting_valid_looking_stale_bytecode(tmp_path):
    unit, _pin, _prop = fixture(tmp_path)
    source = unit / "bands.py"
    before = source.stat()
    compiled = py_compile.compile(str(source), doraise=True)
    assert isinstance(compiled, str)
    cache = Path(compiled)
    cache_bytes = cache.read_bytes()
    updated = BANDS.replace("'teen'", "'TEEN'")
    source.write_text(updated)
    os.utime(source, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert source.stat().st_size == before.st_size
    rows = junction.read_records(unit, "age_band", PIN, detective.engine())
    assert [row["observed"]["returns"] for row in rows] == ["'TEEN'", "'child'"]
    assert rows[0]["provenance"]["source"] == updated
    assert cache.read_bytes() == cache_bytes
    assert not list(unit.glob(".uroboros-junction-*"))


def test_unexpected_preloaded_owner_is_not_given_fresh_import_authority(tmp_path, monkeypatch):
    unit, _pin, _prop = fixture(tmp_path)
    monkeypatch.setattr(junction, "_STORE_READER", "import bands\n" + junction._STORE_READER)
    rows = junction.read_records(unit, "age_band", PIN, detective.engine())
    assert rows[0]["unread"] == "boundary:owner_preloaded"
    assert "observed" not in rows[0]


def test_canonical_calls_respect_positional_only_and_keyword_only_interfaces():
    def target(age, /, *, flag=False):
        return age, flag

    assert observer._canonical_call(target, "target", {"args": (12,), "kwargs": {"flag": True}}) == "target(12, flag=True)"
    assert observer._canonical_call(target, "target", {"args": (12,), "kwargs": {}}) == "target(12)"


def test_observer_budget_targets_original_code_and_snapshots_do_not_alias():
    from Detective.equivalence import _extract_code

    state = []

    def target(age):
        state.append(age)
        return state

    assert _extract_code(observer._Invocation(target)) is target.__code__
    first = observer._point(target, {"args": (12,), "kwargs": {}}, {"canonical_call": "target(age=12)"})
    second = observer._point(target, {"args": (11,), "kwargs": {}}, {"canonical_call": "target(age=11)"})
    assert first["observed"] == {"returns": "[12]"}
    assert second["observed"] == {"returns": "[12, 11]"}
    assert state == [12, 11]  # exactly two target invocations, not a golden replay


@pytest.mark.parametrize("value,expected", [(True, "True"), (1, "1"), (1.0, "1.0"), (None, "None"), ([1, (False,)], "[1, (False,)]")])
def test_point_observations_keep_literal_type_distinctions(value, expected):
    def target():
        return value

    row = observer._point(target, {"args": (), "kwargs": {}}, {"canonical_call": "target()"})
    assert row["observed"] == {"returns": expected}


@pytest.mark.parametrize("value,reason", [(object(), "literal_unsupported"), (float("inf"), "literal_unsupported"), (float("nan"), "literal_unsupported"), ([0] * 257, "literal_limit"), ("x" * 4097, "literal_limit")])
def test_unsupported_actual_returns_are_named_unread(value, reason):
    def target():
        return value

    assert observer._point(target, {"args": (), "kwargs": {}}, {"canonical_call": "target()"})["code"] == f"boundary:{reason}"


def test_return_subclass_is_not_silently_lowered_to_a_builtin():
    class Number(int):
        pass

    def target():
        return Number(1)

    assert observer._point(target, {"args": (), "kwargs": {}}, {"canonical_call": "target()"})["code"] == "boundary:literal_unsupported"


def test_a_raise_and_a_bounded_divergence_never_become_point_returns():
    def raises():
        raise ValueError("fixture")

    def diverges():
        while True:
            pass

    for target, code in [(raises, "raised_unsupported"), (diverges, "observation_unavailable")]:
        row = observer._point(target, {"args": (), "kwargs": {}}, {"canonical_call": "target()"})
        assert row["code"] == f"boundary:{code}"
        assert "observed" not in row


@pytest.mark.parametrize("mode", ["fault", "null", "missing_snapshot"])
def test_engine_faults_are_not_inferred_returns(monkeypatch, mode):
    from Detective import equivalence
    from Detective.capture import ObservationIncomplete

    def outcome(*_args, **_kwargs):
        if mode == "fault":
            raise ObservationIncomplete("fixture_fault", "fixture")
        return None if mode == "null" else "7"

    monkeypatch.setattr(equivalence, "_outcome", outcome)
    result = observer._point(lambda: 7, {"args": (), "kwargs": {}}, {"canonical_call": "target()"})
    assert result["status"] == "unread"
    assert result["code"] == {"fault": "boundary:observation:fixture_fault", "null": "boundary:observation_invalid", "missing_snapshot": "boundary:observation_unavailable"}[mode]


@pytest.mark.parametrize("change", ["source", "pin"])
def test_changes_since_verification_are_refused_before_any_observation(tmp_path, monkeypatch, change):
    unit, pin, prop = fixture(tmp_path)
    path = unit / ("bands.py" if change == "source" else PIN)
    path.write_text(path.read_text() + "\n# changed\n")
    monkeypatch.setattr(observer, "_point", lambda *_args: pytest.fail("changed basis must not execute"))
    assert observer.observe(str(unit), KEY, prop, pin)["code"] == f"boundary:{change}_changed"


@pytest.mark.parametrize("change", ["source", "pin"])
def test_changes_during_observation_cannot_borrow_old_provenance(tmp_path, monkeypatch, change):
    unit, pin, prop = fixture(tmp_path)
    monkeypatch.delitem(sys.modules, "bands", raising=False)
    monkeypatch.setattr(sys, "pycache_prefix", str(tmp_path / "empty-helper-cache"))
    path = unit / ("bands.py" if change == "source" else PIN)
    point = observer._point

    def changing(target, call, provenance):
        found = point(target, call, provenance)
        path.write_text(path.read_text() + "\n# changed\n")
        return found

    monkeypatch.setattr(observer, "_point", changing)
    result = observer.observe(str(unit), KEY, prop, pin)
    assert result["status"] == "unread"
    assert result["code"] == f"boundary:{change}_changed"
    assert "records" not in result


@pytest.mark.parametrize("setup", ["from other import age_band", "from bands import age_band\nextra = 1", None])
def test_setup_must_import_the_exact_owner_without_extra_statements(tmp_path, monkeypatch, setup):
    unit, pin, prop = fixture(tmp_path)
    prop["setup_code"] = setup
    monkeypatch.setattr(observer, "_point", lambda *_args: pytest.fail("unsupported setup must not execute"))
    assert observer.observe(str(unit), KEY, prop, pin)["status"] == "unread"


@pytest.mark.parametrize("evidence", [{}, {"status": "observed", "records": None}, {"status": "observed", "records": [{}, {}]}, {"status": "unread", "code": None}])
def test_malformed_optional_observations_stay_unread(evidence):
    rows = junction.store_records([PROPERTY], [evidence])
    assert rows[0]["unread"] == "boundary:observation_invalid"
    assert "observed" not in rows[0]


def test_fresh_rows_do_not_override_needs_oracle_or_ordinary_value_pins():
    unusable = {"status": "observed", "records": [{}, {}]}
    rows = junction.store_records([{**PROPERTY, "needs_oracle": True}, STORE[0]], [unusable, unusable])
    assert rows[0] == {"id": "r0", "unread": "needs_oracle", "source": "detective_store"}
    assert rows[1]["observed"] == {"returns": "'teen'"}
    assert rows[1]["source"] == "detective_store"
