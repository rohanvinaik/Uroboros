"""Readiness tests use synthetic integer-rule frames, never live transfer evidence.

``ready_inputs(confirmed_recipients=False)`` is available to controller tests.
It uses the real experiment's names but deliberately simple integer frames so
production learning.retain can build validated test ledgers without execution.
These contracts are not the actual list/string transfer fixture contracts.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

# Explicit experiment collection through the pytest console entry point does not
# prepend the repository root as collection of the tests package does.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tests.test_junction import bands
from tests.test_premises import confirmed
from uroboros.harness import contract, learning, local_calls, model, premises

_spec = importlib.util.spec_from_file_location('transfer_donor_readiness', Path(__file__).with_name('donor_readiness.py'))
assert _spec is not None and _spec.loader is not None
READINESS = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(READINESS)


def synthetic_contract(name, *, confirm=False):
    unit = json.loads(json.dumps(bands(confirm=False)).replace('age_band', name))
    assert contract.contract_verdict(unit) == 'ok'
    return confirmed(unit) if confirm else unit


def synthetic_memory(donor, values, *, arm='relevant'):
    """Retain explicit test records using the actual pure rule decider, with no candidate execution."""
    unit = synthetic_contract(donor, confirm=True)
    memory = learning.empty()
    for index, value in enumerate(values):
        result = learning.retain(memory, unit, donor,
                                 {'id': f'test-{index}', 'call': f'{donor}(age={value!r})', 'observed': {'returns': 'None'}},
                                 origin={'kind': 'synthetic_readiness_test_only', 'arm': arm, 'donor_admission': 'failed'})
        assert result['status'] == 'retained'
        memory = result['memory']
    return memory


def ready_inputs(*, confirmed_recipients=False):
    """Synthetic rule-only ledgers and six frames; no model, observer or relation worker is needed."""
    families = {
        'runs': {'donor': 'run_length_encode', 'sham_donor': 'list_length', 'recipients': ['run_lengths', 'consecutive_run_count']},
        'intervals': {'donor': 'merge_intervals', 'sham_donor': 'list_length', 'recipients': ['uncovered_intervals', 'covered_length']},
        'escapes': {'donor': 'split_escaped', 'sham_donor': 'character_count', 'recipients': ['field_count', 'field_lengths']},
    }
    memories = {family: {'relevant': synthetic_memory(row['donor'], (1, 13, 20)),
                         'sham': synthetic_memory(row['sham_donor'], (2, 14, 21), arm='sham')}
                for family, row in families.items()}
    recipients = {name: synthetic_contract(name, confirm=confirmed_recipients)
                  for row in families.values() for name in row['recipients']}
    return families, memories, recipients


@pytest.fixture(autouse=True)
def no_execution(monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError('readiness must not execute or call a model')
    monkeypatch.setattr(model, 'chat', forbidden)
    monkeypatch.setattr(local_calls, 'ask', forbidden)
    monkeypatch.setattr(learning, 'observe', forbidden)
    monkeypatch.setattr(learning, 'check', forbidden)
    monkeypatch.setattr(premises, '_evaluate', forbidden)


@pytest.fixture
def inputs():
    return ready_inputs()


def codes(result):
    return {row['code'] for row in result['residuals']}


@pytest.mark.parametrize('confirmed_recipients', [False, True])
def test_all_declared_frames_require_three_actual_mappings_per_arm(confirmed_recipients):
    families, memories, recipients = ready_inputs(confirmed_recipients=confirmed_recipients)
    result = READINESS.assess(families, memories, recipients)
    assert result['status'] == 'ready' and result['code'] == 'donor_readiness:ready'
    assert result['residuals'] == []
    assert len(result['families']) == 3
    mapped = []
    for family, row in result['families'].items():
        for arm in READINESS.ARMS:
            assert row['arms'][arm]['rule_count'] == row['arms'][arm]['distinct_points'] == 3
            assert row['arms'][arm]['rule_ids'] == [rule['id'] for rule in memories[family][arm]['rules']]
        for name, arms in row['recipients'].items():
            for arm, evidence in arms.items():
                expected = learning.points(memories[family][arm], recipients[name], name)
                assert evidence == {'calls': expected, 'distinct_calls': 3}
                mapped.append((name, arm))
    assert len(mapped) == len(set(mapped)) == 12


def test_failed_unwritten_donor_can_supply_valid_rules(inputs):
    families, memories, recipients = inputs
    for arms in memories.values():
        for memory in arms.values():
            for rule in memory['rules']:
                assert rule['origin']['donor_admission'] == 'failed'
                assert rule['source']['contract']['body'][0]['code'] is None
    assert READINESS.assess(families, memories, recipients)['status'] == 'ready'


@pytest.mark.parametrize('count,code', [(0, 'seed_empty'), (1, 'seed_partial'), (2, 'seed_partial'), (4, 'seed_excess')])
def test_empty_partial_and_excess_ledgers_have_distinct_measured_residuals(inputs, count, code):
    families, memories, recipients = inputs
    memories['runs']['relevant'] = synthetic_memory('run_length_encode', (1, 13, 20, 30)[:count])
    result = READINESS.assess(families, memories, recipients)
    assert result['status'] == 'unready' and 'donor_readiness:' + code in codes(result)
    assert result['families']['runs']['arms']['relevant']['rule_count'] == count
    assert result['families']['runs']['recipients']['run_lengths']['relevant']['distinct_calls'] == count
    assert result['families']['runs']['arms']['sham']['rule_count'] == 3


@pytest.mark.parametrize('bad', [None, {}, [], {'format': 'unknown', 'rules': []}, {'format': learning.FORMAT, 'rules': None}])
def test_malformed_ledger_is_not_measured_as_empty(inputs, bad):
    families, memories, recipients = inputs
    memories['runs']['relevant'] = bad
    result = READINESS.assess(families, memories, recipients)
    assert 'donor_readiness:seed_invalid' in codes(result)
    assert result['families']['runs']['arms']['relevant'] == {'rule_count': None, 'distinct_points': None, 'rule_ids': None}
    assert result['families']['runs']['recipients']['run_lengths']['relevant'] == {'calls': None, 'distinct_calls': None}


def test_missing_family_and_arm_are_not_empty_ledgers(inputs):
    families, memories, recipients = inputs
    del memories['runs']
    del memories['intervals']['sham']
    result = READINESS.assess(families, memories, recipients)
    assert {'donor_readiness:seed_family_missing', 'donor_readiness:seed_missing'} <= codes(result)
    assert result['families']['runs']['arms']['relevant']['rule_count'] is None
    assert result['families']['intervals']['arms']['sham']['rule_count'] is None


def test_three_distinct_rule_ids_do_not_hide_duplicate_input_points(inputs):
    families, memories, recipients = inputs
    duplicate_points = synthetic_memory('run_length_encode', (1, 1, 1))
    assert len({rule['id'] for rule in duplicate_points['rules']}) == 3
    memories['runs']['relevant'] = duplicate_points
    result = READINESS.assess(families, memories, recipients)
    assert 'donor_readiness:seed_points_duplicate' in codes(result)
    assert result['families']['runs']['arms']['relevant']['distinct_points'] == 1
    assert result['families']['runs']['recipients']['run_lengths']['relevant']['distinct_calls'] == 1


@pytest.mark.parametrize('defect', ['duplicate_id', 'tampered_point', 'unconfirmed_source'])
def test_production_validation_rejects_corrupt_rule_provenance(inputs, defect):
    families, memories, recipients = inputs
    rules = memories['runs']['relevant']['rules']
    if defect == 'duplicate_id':
        rules[1] = copy.deepcopy(rules[0])
    elif defect == 'tampered_point':
        rules[0]['point'] = ['999']
    else:
        rules[0]['source']['contract']['body'][0]['premises']['status'] = 'proposed'
    result = READINESS.assess(families, memories, recipients)
    assert 'donor_readiness:seed_invalid' in codes(result)


def test_valid_ledgers_from_wrong_declared_donor_cannot_swap_arms(inputs):
    families, memories, recipients = inputs
    memories['runs']['relevant'], memories['runs']['sham'] = memories['runs']['sham'], memories['runs']['relevant']
    result = READINESS.assess(families, memories, recipients)
    mismatches = [row for row in result['residuals'] if row['code'] == 'donor_readiness:seed_donor_mismatch']
    assert {row['arm'] for row in mismatches} == {'relevant', 'sham'}
    assert all(len(row['rules']) == 3 for row in mismatches)
    assert result['status'] == 'unready'


@pytest.mark.parametrize('defect,code', [('missing', 'recipient_missing'), ('null', 'recipient_invalid'), ('different_frame', 'recipient_unmapped')])
def test_recipient_missing_malformed_and_unmapped_are_distinct(inputs, defect, code):
    families, memories, recipients = inputs
    name = 'run_lengths'
    if defect == 'missing':
        del recipients[name]
    elif defect == 'null':
        recipients[name] = None
    else:
        recipients[name]['body'][0]['premises']['inputs']['age'] = 'str'
        assert contract.contract_verdict(recipients[name]) == 'ok'
    result = READINESS.assess(families, memories, recipients)
    assert 'donor_readiness:' + code in codes(result)
    expected = 0 if defect == 'different_frame' else None
    assert result['families']['runs']['recipients'][name]['relevant']['distinct_calls'] == expected


@pytest.mark.parametrize('bad', [None, [], {}, {'only': {}}])
def test_invalid_family_inventory_does_not_run_mappings(inputs, monkeypatch, bad):
    _, memories, recipients = inputs
    monkeypatch.setattr(learning, 'points', lambda *_args: pytest.fail('invalid declarations must stop before mapping'))
    result = READINESS.assess(bad, memories, recipients)
    assert result['status'] == 'unready' and result['families'] == {}


def test_duplicate_recipient_is_not_counted_as_six_frames(inputs):
    families, memories, recipients = inputs
    families['intervals']['recipients'][0] = families['runs']['recipients'][0]
    assert 'donor_readiness:recipients_duplicate' in codes(READINESS.assess(families, memories, recipients))


@pytest.mark.parametrize('field', ['memories', 'recipients'])
def test_malformed_top_level_objects_are_named(inputs, field):
    families, memories, recipients = inputs
    result = READINESS.assess(families, None if field == 'memories' else memories, None if field == 'recipients' else recipients)
    assert 'donor_readiness:' + field + '_invalid' in codes(result)


def test_undeclared_inventory_cannot_be_silently_ignored(inputs):
    families, memories, recipients = inputs
    memories['unexpected'] = {'relevant': learning.empty(), 'sham': learning.empty()}
    memories['runs']['padding'] = learning.empty()
    recipients['unexpected'] = synthetic_contract('unexpected')
    result = READINESS.assess(families, memories, recipients)
    assert {'donor_readiness:memory_family_undeclared', 'donor_readiness:seed_arm_undeclared', 'donor_readiness:recipient_undeclared'} <= codes(result)


def test_calls_are_distinct_by_ast_not_whitespace(inputs, monkeypatch):
    families, memories, recipients = inputs
    monkeypatch.setattr(learning, 'points', lambda _memory, _unit, name: [f'{name}(age=1)', f'{name}( age = 1 )', f'{name}(age=2)'])
    result = READINESS.assess(families, memories, recipients)
    assert {'donor_readiness:mapped_calls_duplicate', 'donor_readiness:recipient_partial'} <= codes(result)
    assert all(arm['distinct_calls'] == 2 for row in result['families'].values() for arms in row['recipients'].values() for arm in arms.values())


@pytest.mark.parametrize('bad', [None, [None], ['1', '2', '3'], ['wrong(age=1)', 'wrong(age=2)', 'wrong(age=3)']])
def test_malformed_mapping_output_cannot_report_ready(inputs, monkeypatch, bad):
    monkeypatch.setattr(learning, 'points', lambda *_args: bad)
    result = READINESS.assess(*inputs)
    assert result['status'] == 'unready' and 'donor_readiness:mapping_invalid' in codes(result)


def test_inputs_and_returned_measurements_do_not_share_mutable_state(inputs):
    before = copy.deepcopy(inputs)
    result = READINESS.assess(*inputs)
    assert result['status'] == 'ready' and inputs == before
    result['families']['runs']['arms']['relevant']['rule_ids'].clear()
    result['families']['runs']['recipients']['run_lengths']['relevant']['calls'].clear()
    assert inputs == before


def test_mapping_success_does_not_claim_recipient_domain_or_behavior(inputs):
    families, memories, recipients = inputs
    recipients['run_lengths']['body'][0]['domain'] = 'age >= 1000'
    result = READINESS.assess(families, memories, recipients)
    assert result['status'] == 'ready'
    assert result['scope'] == 'validated_source_ledgers_and_coarse_recipient_frame_mapping'
    assert all('age=' in call for call in result['families']['runs']['recipients']['run_lengths']['relevant']['calls'])
