"""Attested compiler locals cross the observer seam without granting private names."""

from __future__ import annotations

import ast
import copy
import hashlib
from pathlib import Path

import pytest

from tests.test_design import encoded, unit
from uroboros.harness import (
    archetypes,
    contract,
    design,
    inquiry,
    learning,
    learning_inquiry,
    observer_bindings,
)


def legacy_scan():
    supplied = unit()
    supplied['imports'] = []
    revised = design.apply(supplied, 'f', {'shape': 'scan_merge', 'params': {'items': 'items', 'fields': 2}})['contract']
    node = revised['body'][0]
    signature = copy.deepcopy(node['ast_template']['signature'])
    node['archetype']['params']['fields'] = ['_design_fields_0', '_design_fields_1']
    status, template = archetypes.expand(node['archetype'], node)
    assert status == 'expanded'
    template['signature'] = signature
    node['ast_template'] = template
    assert contract.contract_verdict(revised) == 'ok'
    return revised


def scan_reply(lower='_design_fields_0', upper='_design_fields_1'):
    expressions = {'invalid': f'{lower} > {upper}', 'empty': f'{lower} == {upper}',
                   'joins': f'{lower} <= merged[-1][1]',
                   'extended': f'(merged[-1][0], max(merged[-1][1], {upper}))',
                   'fresh': f'({lower}, {upper})'}
    return {'holes': {name: encoded(ast.parse(source, mode='eval').body) for name, source in expressions.items()}}


def experiment(supplied, candidate=None, call='f([(1, 3), (2, 4)])'):
    status, filled = contract.fill(supplied, 'f', candidate or scan_reply())
    assert status == 'filled', status
    status, definition = contract._function_def(filled['body'][0], 'f')
    assert status == 'ok'
    definition.body = definition.body[1:]
    return ast.unparse(ast.fix_missing_locations(definition)) + '\nresult = ' + call


def test_legacy_bindings_reconstruct_and_execute_without_mutating_source_or_contract():
    supplied = legacy_scan()
    source = experiment(supplied)
    before = copy.deepcopy(supplied)
    assert inquiry._execute(source) == {'status': 'refused', 'code': 'inquiry:private_name'}
    prepared = observer_bindings.prepare(supplied, 'f', source)
    assert prepared['status'] == 'prepared'
    assert prepared['source'] == source and supplied == before
    proof = prepared['attestation']['bindings'][0]
    assert proof['allocator'] == design.HISTORICAL_ALLOCATION
    assert proof['renames'] == {'_design_fields_0': 'observer_local_0', '_design_fields_1': 'observer_local_1'}
    actual = inquiry._execute(prepared['rendered_source'])
    assert actual['status'] == 'returned'
    observed = learning.observation_record(actual, 'f([])')
    assert isinstance(observed, dict) and observed['observed'] == {'returns': '[(1, 4)]'}
    assert observer_bindings.validate(supplied, 'f', prepared) == prepared


def test_real_learning_path_observes_legacy_algorithm_and_rechecks_current_premises():
    supplied = legacy_scan()
    witness = {'id': 'point', 'call': 'f([(1, 3), (2, 4)])', 'observed': {'returns': 'None'}}
    retained = learning.retain(learning.empty(), supplied, 'f', witness)
    assert retained['status'] == 'retained'
    checked = learning.check(retained['memory'], supplied, 'f', scan_reply())
    assert checked['status'] == 'compatible'
    row = checked['checks'][0]
    assert row['check'] == 'checked' and row['judgment']['verdict'] == 'entailed'
    assert row['record']['observed'] == {'returns': '[(1, 4)]'}
    assert row['representation']['attestation']['bindings'][0]['function'] == 'f'
    assert row['observation']['status'] == 'returned'
    invalid = learning.observe(supplied, 'f', scan_reply(), 'f([(3, 1)])')
    assert invalid['record']['observed'] == {'raises': 'ValueError'}


def test_mapping_avoids_all_experiment_names_and_does_not_capture_free_names():
    supplied = legacy_scan()
    source = 'observer_local_0 = 99\n' + experiment(supplied) + '\nassert observer_local_0 == 99'
    prepared = observer_bindings.prepare(supplied, 'f', source)
    assert prepared['attestation']['bindings'][0]['renames'] == {
        '_design_fields_0': 'observer_local_1', '_design_fields_1': 'observer_local_2'}
    assert inquiry._execute(prepared['rendered_source'])['status'] == 'returned'


@pytest.mark.parametrize('source', ['result = 1', 'def f(:', '', 'result = "_private is only text"'])
def test_identity_rendering_keeps_exact_bytes_and_compiler_diagnostics(source):
    prepared = observer_bindings.prepare({}, 'language_probe', source)
    assert prepared['status'] == 'prepared' and prepared['source'] == prepared['rendered_source'] == source
    assert prepared['attestation']['bindings'] == []
    assert observer_bindings.validate({}, 'language_probe', prepared) == prepared


@pytest.mark.parametrize('source,code', [
    ('_design_fields_0 = 1\nresult = _design_fields_0', 'observer_bindings:private_unattested'),
    ('def other(items):\n    _design_fields_0 = 1\n    return _design_fields_0\nresult = other([])', 'observer_bindings:private_unattested'),
    ('result = [].__class__', 'observer_bindings:private_attribute'),
    ('def f(_design_fields_0):\n    return _design_fields_0\nresult = f(1)', 'observer_bindings:source_scaffold_mismatch'),
])
def test_private_prefix_function_parameter_and_attribute_do_not_grant_authority(source, code):
    assert observer_bindings.prepare(legacy_scan(), 'f', source) == {'status': 'refused', 'code': code}


def test_wrong_allocation_and_forged_scaffold_metadata_are_refused():
    supplied = legacy_scan()
    node = supplied['body'][0]
    node['archetype']['params']['fields'][0] = '_design_fields_7'
    assert design.binding_scaffold(supplied, 'f') == 'observer_bindings:allocation_unattested'
    supplied = legacy_scan()
    supplied['body'][0]['ast_template']['code'][-1] = encoded(ast.parse('return None').body[0])
    assert contract.contract_verdict(supplied) == 'ok'
    assert design.binding_scaffold(supplied, 'f') == 'observer_bindings:scaffold_unattested'


def test_changed_fixed_body_cannot_borrow_an_attested_label():
    supplied = legacy_scan()
    tree = ast.parse(experiment(supplied))
    definition = tree.body[0]
    assert isinstance(definition, ast.FunctionDef)
    definition.body[-1] = ast.Return(value=ast.Constant(value=None))
    source = ast.unparse(ast.fix_missing_locations(tree))
    assert observer_bindings.prepare(supplied, 'f', source)['code'] == 'observer_bindings:source_scaffold_mismatch'


def test_recovered_holes_pass_actual_scope_admission_not_just_scaffold_match():
    supplied = legacy_scan()
    tree = ast.parse(experiment(supplied))
    definition = tree.body[0]
    assert isinstance(definition, ast.FunctionDef)
    first_loop = definition.body[0]
    assert isinstance(first_loop, ast.For) and isinstance(first_loop.body[0], ast.If)
    first_loop.body[0].test = ast.Compare(left=ast.Name(id='not_in_scope', ctx=ast.Load()), ops=[ast.Gt()], comparators=[ast.Constant(value=0)])
    result = observer_bindings.prepare(supplied, 'f', ast.unparse(ast.fix_missing_locations(tree)))
    assert result['code'] == 'observer_bindings:fill:bad_reply:scope:not_in_scope'


@pytest.mark.parametrize('field', ['source', 'rendered_source', 'attestation'])
def test_modified_provenance_is_not_an_allowlist(field):
    supplied = legacy_scan()
    prepared = observer_bindings.prepare(supplied, 'f', experiment(supplied))
    prepared[field] = 'forged' if field != 'attestation' else {'bindings': ['_anything']}
    with pytest.raises(ValueError, match='^observer_bindings:attestation_invalid$'):
        observer_bindings.validate(supplied, 'f', prepared)


def test_contract_revision_target_and_source_hash_are_part_of_attestation():
    supplied = legacy_scan()
    prepared = observer_bindings.prepare(supplied, 'f', experiment(supplied))
    changed = copy.deepcopy(supplied)
    changed['doc'] += ' Different contract.'
    for owner, target in ((changed, 'f'), (supplied, 'missing')):
        with pytest.raises(ValueError, match='^observer_bindings:attestation_invalid$'):
            observer_bindings.validate(owner, target, prepared)
    copied = observer_bindings.validate(supplied, 'f', prepared)
    copied['attestation']['bindings'][0]['renames'].clear()
    assert prepared['attestation']['bindings'][0]['renames']


@pytest.mark.parametrize('source', [None, [], {}, 0])
def test_nontext_sources_never_become_programs(source):
    assert observer_bindings.prepare(legacy_scan(), 'f', source) == {'status': 'refused', 'code': 'observer_bindings:source_invalid'}


def test_current_public_allocator_and_observation_are_unchanged():
    supplied = unit()
    supplied['imports'] = []
    revised = design.apply(supplied, 'f', {'shape': 'scan_merge', 'params': {'items': 'items', 'fields': 2}})['contract']
    candidate = scan_reply('design_fields_0', 'design_fields_1')
    observed = learning.observe(revised, 'f', candidate, 'f([(1, 3)])')
    assert observed['record']['observed'] == {'returns': '[(1, 3)]'}
    assert observed['representation']['source'] == observed['representation']['rendered_source']
    assert observed['representation']['attestation']['bindings'] == []
    assert design.binding_scaffold(revised, 'f')['allocator'] == design.ALLOCATION_POLICY


def test_historical_allocator_reconstructs_collision_skips_without_admitting_private_arguments():
    supplied = unit(arguments=('_design_fields_0',))
    supplied['imports'] = []
    selected = {'shape': 'scan_merge', 'params': {'items': '_design_fields_0', 'fields': 2}}
    revised = design.apply(supplied, 'f', selected)['contract']
    node = revised['body'][0]
    node['archetype']['params']['fields'] = ['_design_fields_1', '_design_fields_2']
    status, template = archetypes.expand(node['archetype'], node)
    assert status == 'expanded'
    template['signature'] = copy.deepcopy(node['ast_template']['signature'])
    node['ast_template'] = template
    proof = design.binding_scaffold(revised, 'f')
    assert isinstance(proof, dict) and proof['bindings'] == ['_design_fields_1', '_design_fields_2']
    source = experiment(revised, scan_reply('_design_fields_1', '_design_fields_2'))
    assert observer_bindings.prepare(revised, 'f', source)['code'] == 'observer_bindings:private_unattested'


def test_nested_scope_and_additional_private_local_cannot_borrow_scaffold_names():
    supplied = legacy_scan()
    tree = ast.parse(experiment(supplied))
    definition = tree.body[0]
    assert isinstance(definition, ast.FunctionDef)
    definition.body.insert(0, ast.parse('def inner():\n    return _design_fields_0').body[0])
    source = ast.unparse(ast.fix_missing_locations(tree))
    assert observer_bindings.prepare(supplied, 'f', source)['code'] == 'observer_bindings:source_scaffold_mismatch'
    tree = ast.parse(experiment(supplied))
    definition = tree.body[0]
    assert isinstance(definition, ast.FunctionDef)
    definition.body.insert(0, ast.parse('_design_fields_99 = 1').body[0])
    assert observer_bindings.prepare(supplied, 'f', ast.unparse(ast.fix_missing_locations(tree)))['code'] == 'observer_bindings:private_unattested'


def observed_transcript(tmp_path):
    supplied = legacy_scan()
    prepared = observer_bindings.prepare(supplied, 'f', experiment(supplied))
    transcript = inquiry.investigate(supplied, 'f', {}, tmp_path, 'qwen3.5-4b', budget=0)
    source = prepared['rendered_source']
    fact = {'standing': 'observed', 'experiment': inquiry._experiment_key(transcript['scope'], 'execute', source),
            'basis': transcript['basis'], 'scope': transcript['scope'], 'runtime': transcript['runtime'],
            'operation': 'execute', 'source': source, 'observation': inquiry._execute(source),
            'provenance': {'transcript': str(tmp_path / 'inquiry.json'), 'episode': 0},
            'assumption_refs': [], 'representation': prepared}
    assert fact['observation']['status'] == 'returned'
    transcript['knowledge']['facts'].append(fact)
    return supplied, transcript


def test_actual_return_harvest_preserves_attestation_and_ledger_restoration(tmp_path):
    supplied, transcript = observed_transcript(tmp_path)
    harvested = learning_inquiry.harvest(learning.empty(), supplied, 'f', transcript)
    assert harvested['events'][0]['status'] == 'retained'
    rule = harvested['memory']['rules'][0]
    assert rule['origin']['representation'] == transcript['knowledge']['facts'][0]['representation']
    assert rule['origin']['source'] == rule['origin']['representation']['rendered_source']
    assert rule['judgment']['verdict'] == 'entailed'
    assert learning.validate(harvested['memory']) == harvested['memory']
    forged = copy.deepcopy(harvested['memory'])
    altered = forged['rules'][0]
    altered['origin']['representation']['attestation']['bindings'][0]['renames']['_design_fields_0'] = 'invented'
    altered['id'] = 'rule:' + learning._digest({key: value for key, value in altered.items() if key != 'id'})
    with pytest.raises(ValueError, match='^learning_memory_invalid$'):
        learning.validate(forged)


@pytest.mark.parametrize('damage', ['binding', 'unrendered_fact', 'missing_attestation'])
def test_harvest_refuses_forged_or_unobserved_rendering(tmp_path, damage):
    supplied, transcript = observed_transcript(tmp_path)
    fact = transcript['knowledge']['facts'][0]
    if damage == 'binding':
        fact['representation']['attestation']['bindings'][0]['renames']['_design_fields_0'] = 'invented'
    else:
        fact['source'] = fact['representation']['source']
        fact['experiment'] = inquiry._experiment_key(transcript['scope'], 'execute', fact['source'])
        if damage == 'missing_attestation':
            del fact['representation']
    result = learning_inquiry.harvest(learning.empty(), supplied, 'f', transcript)
    assert result['memory'] == learning.empty()
    assert result['events'][0]['code'] in {'learning:inquiry_representation_invalid', 'inquiry:memory_invalid'}


def test_retain_does_not_persist_a_forged_binding_attestation():
    supplied = legacy_scan()
    record = {'id': 'point', 'call': 'f([])', 'observed': {'returns': '[]'}}
    result = learning.retain(learning.empty(), supplied, 'f', record,
                             origin={'source': 'result = 1', 'representation': {'status': 'prepared'}})
    assert result['status'] == 'unresolved' and result['memory'] == learning.empty()
    assert result['residuals'] == [{'code': 'learning:origin_invalid'}]


def test_policy_identity_binds_compiler_sources_and_live_constants(monkeypatch):
    identity = observer_bindings.policy_identity()
    assert set(identity['module_sha256']) == {'observer_bindings.py', 'design.py', 'archetypes.py', 'contract.py'}
    for name, digest in identity['module_sha256'].items():
        assert digest == hashlib.sha256(Path(observer_bindings.__file__).with_name(name).read_bytes()).hexdigest()
    monkeypatch.setitem(design.HISTORICAL_ALLOCATION, 'format', 'changed-test-policy')
    assert observer_bindings.policy_identity() != identity
    assert identity['historical_allocation']['format'] == 'uroboros.design-local-allocation/legacy-private'
