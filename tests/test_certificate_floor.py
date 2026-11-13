"""Certificate placement preserves the engine's recorded qualification and legacy absence."""

import copy
import json

import pytest

from uroboros.harness import detective


@pytest.fixture
def engine():
    resolved = detective.engine()
    assert resolved['state'] == 'ok'
    return resolved


def label():
    return {'function_digest': 'fixture-source-digest', 'standing': 'complete',
            'refusal': '', 'cut_reasons': []}


@pytest.mark.parametrize('recorded_floor', [None, [], ['OUTPUT_return_stale_1', 'STMT_refused_2']])
def test_actual_engine_placement_preserves_recorded_floor_or_legacy_absence(tmp_path, engine, recorded_floor):
    supplied = label()
    if recorded_floor is not None:
        supplied['floor'] = recorded_floor
    labels = {'unit.py::f': supplied}
    before = copy.deepcopy(labels)
    assert detective.place_certificates(tmp_path, 'unit.py', labels, engine) == 'placed'
    saved = json.loads((tmp_path / 'tests/detective/certificates.json').read_text())
    assert saved == labels
    assert labels == before


def test_legacy_cleanup_and_stale_removal_preserve_other_modules_qualification(tmp_path, engine):
    path = tmp_path / 'tests/detective/certificates.json'
    path.parent.mkdir(parents=True)
    other = {**label(), 'floor': ['unrelated_floor']}
    path.write_text(json.dumps({'other.py::g': other, 'unit.py::stale': label()}))
    assert detective.place_certificates(tmp_path, 'unit.py', {'unit.py::f': label()}, engine) == 'placed'
    assert json.loads(path.read_text()) == {'unit.py::f': label(), 'other.py::g': other}


@pytest.mark.parametrize('bad_floor', [None, 'mutant', {}, [1], ['']])
def test_malformed_floor_refuses_before_any_label_is_written(tmp_path, engine, bad_floor):
    path = tmp_path / 'tests/detective/certificates.json'
    path.parent.mkdir(parents=True)
    original = json.dumps({'other.py::g': {**label(), 'floor': ['retained']}})
    path.write_text(original)
    labels = {'unit.py::first': {**label(), 'floor': []}, 'unit.py::bad': {**label(), 'floor': bad_floor}}
    before = copy.deepcopy(labels)
    assert detective.place_certificates(tmp_path, 'unit.py', labels, engine) == 'label_unwritten:floor:unit.py::bad'
    assert path.read_text() == original
    assert labels == before
