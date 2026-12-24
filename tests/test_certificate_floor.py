"""Certificate placement preserves the engine's recorded qualification and legacy absence."""

import copy
import json
from inspect import signature
from pathlib import Path

import pytest
from Detective.certificates import record_certificate

from tests.test_harness_undo_placement import git, make_repo
from uroboros.harness import admission, detective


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


def test_empty_modulo_and_unrecorded_cut_reasons_replay_exactly(tmp_path, engine):
    labels = {
        'unit.py::f': {**label(), 'modulo': {'candidate_equivalent': [], 'crash_class': []}},
        'unit.py::g': {key: value for key, value in label().items() if key != 'cut_reasons'},
    }
    outcome = detective.place_certificates(tmp_path, 'unit.py', labels, engine)
    path = tmp_path / 'tests/detective/certificates.json'
    if 'modulo' in signature(record_certificate).parameters:
        assert outcome == 'placed'
        assert json.loads(path.read_text()) == labels
    else:
        assert outcome == 'label_unwritten:modulo_unsupported:unit.py::f'
        assert not path.exists()


@pytest.mark.parametrize('bad_modulo', [None, [], {'crash_class': 'mutant'}, {'crash_class': [1]}, {'': []}])
def test_malformed_modulo_refuses_before_any_label_is_written(tmp_path, engine, bad_modulo):
    labels = {'unit.py::first': label(), 'unit.py::bad': {**label(), 'modulo': bad_modulo}}
    assert detective.place_certificates(tmp_path, 'unit.py', labels, engine) == 'label_unwritten:modulo:unit.py::bad'
    assert not (tmp_path / 'tests/detective/certificates.json').exists()


def test_postcard_placement_rolls_back_partial_ledger_and_retries(tmp_path):
    if 'modulo' not in signature(record_certificate).parameters:
        pytest.skip('the archived postcard qualification requires a modulo-capable Detective')
    postcard = Path(__file__).resolve().parents[1] / 'experiments/assisted-print-shop'
    labels = json.loads((postcard / 'certificate.json').read_text())

    target = make_repo(tmp_path)
    ledger = 'tests/detective/certificates.json'
    (target / ledger).parent.mkdir(parents=True)
    unrelated = {'other.py::f': {**label(), 'floor': []}}
    journal = json.dumps(unrelated)
    (target / ledger).write_text(journal)
    (target / 'scripts').mkdir()
    (target / 'scripts/ci_local.sh').write_text('test -f press.py && test -f tests/test_press.py\n')
    git(target, 'add', ledger, 'scripts/ci_local.sh')
    git(target, 'commit', '-m', 'target gate and unrelated certificate')
    before = git(target, 'rev-parse', 'HEAD').stdout.strip()

    unit = tmp_path / 'unit'
    (unit / 'tests').mkdir(parents=True)
    (unit / 'press.py').write_bytes((postcard / 'press.py').read_bytes())
    (unit / 'tests/test_press.py').write_bytes((postcard / 'check.py').read_bytes())
    source = {'path': 'press.py'}
    bad = {**labels, 'press.py::missing_digest': {**label(), 'function_digest': ''}}
    assert admission.place(unit, source, [], target, 'postcard', labels=bad) == (
        'label_unwritten:press.py::missing_digest', {'undo': 'undone', 'detail': ''},
    )
    assert git(target, 'rev-parse', 'HEAD').stdout.strip() == before
    assert git(target, 'status', '--porcelain').stdout == ''
    assert (target / ledger).read_text() == journal
    assert not (target / 'press.py').exists()

    code, commit = admission.place(unit, source, [], target, 'postcard', labels=labels)
    assert code == 'placed'
    assert commit != before
    assert git(target, 'rev-parse', 'HEAD').stdout.strip() == commit
    assert git(target, 'status', '--porcelain').stdout == ''
    assert json.loads(git(target, 'show', f'{commit}:{ledger}').stdout) == {**unrelated, **labels}
