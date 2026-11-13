"""Compiler allocations reach real bounded observation without widening its grammar."""
import ast
import copy

import pytest

from tests.test_design import encoded, fold, unit
from uroboros.harness import (
    archetypes,
    contract,
    design,
    inquiry,
    learning,
    model,
    premises,
)


@pytest.fixture(autouse=True)
def no_live_calls(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('unrequested model call or reference worker')
    monkeypatch.setattr(model, 'chat', forbidden)
    monkeypatch.setattr(premises, '_run_intent_tests', forbidden)


def input_unit(argument='items'):
    supplied = unit(arguments=(argument,))
    supplied['imports'] = []  # the bounded observer intentionally refuses module initialization
    assert premises.state(supplied, 'f') == 'known'
    return supplied


def scan(argument='items'):
    return {'shape': 'scan_merge', 'params': {'items': argument, 'fields': 2}}


def merge_reply(revised):
    low, high = revised['body'][0]['archetype']['params']['fields']
    expressions = {
        'invalid': f'{low} > {high}',
        'empty': f'{low} == {high}',
        'joins': f'{low} <= merged[-1][1]',
        'extended': f'(merged[-1][0], max(merged[-1][1], {high}))',
        'fresh': f'({low}, {high})',
    }
    return {'holes': {name: encoded(ast.parse(source, mode='eval').body) for name, source in expressions.items()}}


def test_fold_public_allocations_reach_actual_runtime_observation():
    proposed = design.apply(input_unit(), 'f', fold())
    assert proposed['outcome'] == 'proposed'
    revised = proposed['contract']
    params = revised['body'][0]['archetype']['params']
    accumulator, item = params['acc'], params['item'][0]
    reply = {'holes': {'step': encoded(ast.parse(f'{accumulator} + list(({item},))', mode='eval').body),
                        'result': encoded(ast.Name(id=accumulator, ctx=ast.Load()))}}
    status, filled = contract.fill(revised, 'f', reply)
    assert status == 'filled'
    observed = learning.observe(filled, 'f', reply, 'f([2, 1, 2])')
    assert observed['status'] == 'observed'
    assert observed['record']['observed'] == {'returns': '[2, 1, 2]'}


def test_scan_merge_public_allocations_reach_actual_runtime_observation():
    supplied = input_unit()
    before = copy.deepcopy(supplied)
    proposed = design.apply(supplied, 'f', scan())
    assert proposed['outcome'] == 'proposed'
    revised = proposed['contract']
    reply = merge_reply(revised)
    status, filled = contract.fill(revised, 'f', reply)
    assert status == 'filled'
    status, source = contract.render_module(filled)
    assert status == 'ok'
    names = {node.id for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Name)}
    assert {'design_fields_0', 'design_fields_1'} <= names
    assert not any(name.startswith('_') or '__' in name for name in names)
    observed = learning.observe(filled, 'f', reply, 'f([(0, 2), (1, 4), (6, 6), (7, 9)])')
    assert observed['status'] == 'observed'
    assert observed['record']['observed'] == {'returns': '[(0, 4), (7, 9)]'}
    assert supplied == before
    assert filled['body'][0]['signature'] == before['body'][0]['ast_template']['signature']
    assert filled['body'][0]['premises'] == before['body'][0]['premises']
    assert filled['body'][0]['intent_test'] == before['body'][0]['intent_test']


def test_regenerated_scan_merge_observes_without_migrating_historical_artifact():
    historical = input_unit()
    node = historical['body'][0]
    held_signature = copy.deepcopy(node['ast_template']['signature'])
    old = {'name': 'scan_merge', 'params': {'args': ['items'], 'items': 'items',
                                          'fields': ['_design_fields_0', '_design_fields_1']}}
    status, template = archetypes.expand(old, node)
    assert status == 'expanded'
    template['signature'] = held_signature
    node.update(ast_template=template, archetype=old)
    before = copy.deepcopy(historical)
    old_reply = merge_reply(historical)
    historical_observation = learning.observe(historical, 'f', old_reply, 'f([(0, 2), (1, 4)])')
    assert historical_observation['status'] == 'observed'
    assert historical_observation['record']['observed'] == {'returns': '[(0, 4)]'}
    representation = historical_observation['representation']
    assert representation['source'] != representation['rendered_source']
    assert representation['attestation']['bindings'][0]['allocator'] == design.HISTORICAL_ALLOCATION
    assert inquiry._execute(representation['source']) == {'status': 'refused', 'code': 'inquiry:private_name'}
    proposed = design.apply(historical, 'f', scan())
    assert proposed['outcome'] == 'proposed'
    assert proposed['revision']['from'] != proposed['revision']['to']
    revised = proposed['contract']
    observed = learning.observe(revised, 'f', merge_reply(revised), 'f([(0, 2), (1, 4)])')
    assert observed['status'] == 'observed'
    assert observed['record']['observed'] == {'returns': '[(0, 4)]'}
    assert historical == before
    assert revised['body'][0]['premises'] == before['body'][0]['premises']
    assert revised['body'][0]['ast_template']['signature'] == held_signature


@pytest.mark.parametrize('argument', ['_items', 'items__private'])
def test_private_user_parameters_remain_exact_and_observation_remains_refused(argument):
    supplied = input_unit(argument)
    before = copy.deepcopy(supplied)
    proposed = design.apply(supplied, 'f', scan(argument))
    assert proposed['outcome'] == 'proposed'
    revised = proposed['contract']
    assert revised['body'][0]['archetype']['params']['fields'] == ['design_fields_0', 'design_fields_1']
    assert revised['body'][0]['ast_template']['signature'] == before['body'][0]['ast_template']['signature']
    observed = learning.observe(revised, 'f', merge_reply(revised), 'f([(0, 2)])')
    assert observed['status'] == 'unresolved'
    assert observed['code'] == 'observer_bindings:private_unattested'
    assert observed['representation']['status'] == 'refused'
    assert supplied == before
