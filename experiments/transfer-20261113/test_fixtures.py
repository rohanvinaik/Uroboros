"""Fixture feasibility, input-only transfer, and independent acceptance boundaries.

Synthetic confirmations exist only in these tests; no test ledger or confirmation
is installed in model-visible fixture contracts or used as live campaign evidence.
"""

from __future__ import annotations

import ast
import copy
import importlib.util
import itertools
import json
import subprocess
import sys
from pathlib import Path

import pytest

from uroboros.harness import contract, learning, local_calls, model, premises

HERE = Path(__file__).parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PREP = load('transfer_fixture_preparation', HERE / 'prepare_fixtures.py')
CASES = load('transfer_independent_cases', HERE / 'fixtures/acceptance/cases.py')
SPECS = PREP.specifications()


@pytest.fixture(autouse=True)
def no_live_calls(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('No live model calls in fixture preparation or tests')
    monkeypatch.setattr(model, 'chat', forbidden)
    monkeypatch.setattr(local_calls, 'ask', forbidden)


def confirmed(name):
    status, seated = contract.seat_contract(PREP.form(SPECS[name]))
    assert status == 'ok' and contract.contract_verdict(seated) == 'ok'
    status, confirmed_unit = premises.confirm(seated, name, 'synthetic fixture feasibility, not campaign confirmation',
                                             {'kind': 'model', 'model': 'synthetic-test-confirmer', 'call': 'fixture-tests:' + name})
    assert status == 'confirmed' and premises.state(confirmed_unit, name) == 'known'
    return confirmed_unit


def records(name):
    spec = SPECS[name]
    correct = [{'id': f'correct-{index}', 'call': f'{name}({value!r})', 'observed': {'returns': repr(expected)}}
               for index, (value, expected) in enumerate(spec['examples'])]
    correct += [{'id': f'invalid-{index}', 'call': f'{name}({value!r})', 'observed': {'raises': 'ValueError'}}
                for index, value in enumerate(spec['invalid'])]
    wrong = [{'id': f'wrong-{index}', 'call': f'{name}({value!r})', 'observed': {'returns': 'None'}}
             for index, (value, _) in enumerate(spec['examples'])]
    wrong += [{'id': f'missed-refusal-{index}', 'call': f'{name}({value!r})', 'observed': {'returns': 'None'}}
              for index, value in enumerate(spec['invalid'])]
    return correct, wrong


@pytest.mark.parametrize('name', list(SPECS))
def test_every_task_seats_and_current_decider_distinguishes_correct_wrong_and_refusal(name):
    unit = confirmed(name)
    correct, wrong = records(name)
    status, judgments = premises.decide_records(unit, name, [*correct, *wrong])
    assert status == 'checked'
    assert all(judgments[row['id']]['verdict'] == 'entailed' for row in correct), judgments
    assert all(judgments[row['id']]['verdict'].startswith('contradicts:') for row in wrong), judgments


def test_live_fixture_contracts_stay_proposed_and_reproduce_byte_exactly(tmp_path):
    manifest = PREP.prepare(tmp_path)
    expected = json.loads((HERE / 'fixtures/manifest.json').read_text())
    assert len(manifest['tasks']) == 13
    assert sum(row['role'] == 'recipient' for row in manifest['tasks'].values()) == 6
    for name, row in manifest['tasks'].items():
        assert row == expected['tasks'][name]
        data = json.loads((tmp_path / row['files']['contract']['path']).read_text())
        premise = data['body'][0]['premises']
        assert premise['status'] == 'proposed' and 'confirmation' not in premise
        assert premise['authored'] == {'kind': 'model', 'model': 'Codex', 'call': PREP.AUTHOR_CALL + ':' + name}
    assert PREP.prepare(tmp_path) == manifest
    path = tmp_path / manifest['tasks']['field_lengths']['files']['brief']['path']
    path.write_text('changed')
    with pytest.raises(ValueError, match='fixtures:existing_bytes_differ'):
        PREP.prepare(tmp_path)


def retained_points(donor, family, group):
    unit = confirmed(donor)
    memory = learning.empty()
    for index, literal in enumerate(PREP.TRAINING_POINTS[family][group]):
        record = {'id': 'synthetic-' + str(index), 'call': f'{donor}({literal})', 'observed': {'returns': 'None'}}
        result = learning.retain(memory, unit, donor, record, origin={'kind': 'synthetic_fixture_only'})
        assert result['status'] == 'retained', result
        memory = result['memory']
    return memory


@pytest.mark.parametrize('family', ['runs', 'intervals', 'escapes'])
def test_relevant_and_unrelated_training_inputs_map_into_both_recipient_domains(family):
    manifest = json.loads((HERE / 'fixtures/manifest.json').read_text())['families'][family]
    relevant = retained_points(manifest['donor'], family, 'relevant')
    unrelated = retained_points(manifest['sham_donor'], family, 'unrelated')
    assert len(relevant['rules']) == len(unrelated['rules']) == 3
    assert set(PREP.TRAINING_POINTS[family]['relevant']).isdisjoint(PREP.TRAINING_POINTS[family]['unrelated'])
    for recipient in manifest['recipients']:
        destination = confirmed(recipient)
        for memory in (relevant, unrelated):
            calls = learning.points(memory, destination, recipient)
            assert len(calls) == 3
            status, judgments = premises.decide_records(destination, recipient,
                                                       [{'id': str(i), 'call': call, 'observed': {'returns': 'None'}} for i, call in enumerate(calls)])
            assert status == 'checked'
            assert all(row['verdict'].startswith('contradicts:') for row in judgments.values()), judgments


def test_inverse_probes_are_named_inapplicability_not_exposed_recipients():
    runs = retained_points('run_length_encode', 'runs', 'relevant')
    decoder = confirmed('decode_runs')
    calls = learning.points(runs, decoder, 'decode_runs')
    assert len(calls) == 3
    status, judgments = premises.decide_records(decoder, 'decode_runs',
                                               [{'id': str(i), 'call': call, 'observed': {'returns': '[]'}} for i, call in enumerate(calls)])
    assert status == 'checked' and all(row['verdict'] == 'outside_domain' for row in judgments.values())
    status, judgments = premises.decide_records(decoder, 'decode_runs', [{'id': 'empty', 'call': 'decode_runs([])', 'observed': {'returns': '[]'}}])
    assert status == 'checked' and judgments['empty']['verdict'] == 'entailed'
    split = retained_points('split_escaped', 'escapes', 'relevant')
    assert learning.points(split, confirmed('join_escaped'), 'join_escaped') == []


@pytest.mark.parametrize('name,value', [('run_lengths', [True]), ('consecutive_run_count', [False]),
                                       ('merge_intervals', [(False, 2)]), ('covered_length', [(1, True)]),
                                       ('uncovered_intervals', [(0, 13)]), ('decode_runs', [(1, True)])])
def test_exact_integer_domains_reject_bool_and_out_of_horizon(name, value):
    unit = confirmed(name)
    status, judged = premises.decide_records(unit, name, [{'id': 'outside', 'call': f'{name}({value!r})', 'observed': {'returns': 'None'}}])
    assert status == 'checked' and judged['outside']['verdict'] == 'outside_domain'


@pytest.mark.parametrize('name', list(SPECS))
def test_acceptance_has_frozen_classes_exact_types_and_no_training_inputs(name):
    cases = list(CASES.cases(name))
    assert cases and any('exhaustive' in row['class'] for row in cases)
    assert any('seeded' in row['class'] for row in cases)
    excluded = CASES.excluded()
    for row in cases:
        assert CASES.typed(row['args'][0]) not in excluded
        if 'expected' in row:
            assert CASES.shape(name, row['expected'])
    if SPECS[name]['output_type'] == 'int':
        assert not CASES.shape(name, True)
    assert not CASES.shape('run_lengths', [True])
    assert not CASES.shape('run_length_encode', [(1, True)])


def test_field_lengths_parity_and_unicode_have_decidable_examples():
    unit = confirmed('field_lengths')
    examples = [('\\\\\\,x,y', [3, 1]), ('a\\\\,b', [2, 1]), ('λ🙂,\x00', [2, 1]), ('a,,b', [1, 0, 1])]
    records_ = [{'id': str(i), 'call': f'field_lengths({text!r})', 'observed': {'returns': repr(lengths)}} for i, (text, lengths) in enumerate(examples)]
    status, judgments = premises.decide_records(unit, 'field_lengths', records_)
    assert status == 'checked' and all(row['verdict'] == 'entailed' for row in judgments.values()), judgments


def test_acceptance_cli_runs_in_sandbox_and_rejects_bool_result(tmp_path):
    source = tmp_path / 'character_count.py'
    source.write_text('def character_count(text):\n    return len(text)\n')
    script = HERE / 'fixtures/acceptance/acceptance.py'
    receipt = tmp_path / 'passed.json'
    completed = subprocess.run([sys.executable, '-B', str(script), 'character_count', str(source), '--receipt', str(receipt)], text=True, capture_output=True, check=False)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    accepted = json.loads(receipt.read_text())
    assert accepted['sandbox'] == 'sandboxed' and accepted['outcome'] == 'passed'
    source.write_text('def character_count(text):\n    return True\n')
    receipt = tmp_path / 'failed.json'
    completed = subprocess.run([sys.executable, '-B', str(script), 'character_count', str(source), '--receipt', str(receipt)], text=True, capture_output=True, check=False)
    assert completed.returncode == 1
    failed = json.loads(receipt.read_text())
    assert failed['outcome'] == 'failed' and failed['total']['failed'] == failed['total']['checked']
    assert all('result_type' in row['issues'] for row in failed['failures'])


def test_declared_training_points_have_no_expected_values():
    supplied = json.loads((HERE / 'fixtures/training_points.json').read_text())
    assert set(supplied['families']) == {'runs', 'intervals', 'escapes'}
    for family in supplied['families'].values():
        assert set(family) == {'relevant', 'unrelated'}
        for values in family.values():
            assert len(values) == 3 and all(isinstance(value, str) for value in values)
            assert all(isinstance(ast.literal_eval(value), (str, list)) for value in values)
    before = copy.deepcopy(supplied)
    assert PREP.TRAINING_POINTS == supplied['families'] and supplied == before


def test_unrelated_points_are_routine_inputs_with_matched_visible_literal_bytes():
    for family in PREP.TRAINING_POINTS.values():
        assert [len(value.encode()) for value in family['relevant']] == [len(value.encode()) for value in family['unrelated']]
    for literal in PREP.TRAINING_POINTS['runs']['unrelated']:
        values = ast.literal_eval(literal)
        assert len(set(values)) == len(values)
    for literal in PREP.TRAINING_POINTS['intervals']['unrelated']:
        intervals = ast.literal_eval(literal)
        assert all(lo < hi for lo, hi in intervals)
        assert all(left[1] < right[0] for left, right in itertools.pairwise(intervals))
    for literal in PREP.TRAINING_POINTS['escapes']['unrelated']:
        assert ast.literal_eval(literal).isalpha()
