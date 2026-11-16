"""Finite design proposals preserve authority; no live model or engine calls."""
from __future__ import annotations

import ast
import copy
import json

import pytest

from uroboros.harness import archetypes, contract, design, local_calls, model, premises


def encoded(node):
    code, value = contract.json_from_ast(node)
    assert code == 'ok'
    return value


def function(name='f', arguments=('items',), rich=False):
    declaration = f'def {name}(' + ', '.join(arguments) + '):\n    pass'
    if rich:
        declaration = f'def {name}(items: list, /, limit: int = 1, *, strict: bool = True) -> list:\n    pass'
        arguments = ('items', 'limit', 'strict')
    parsed = ast.parse(declaration).body[0]
    assert isinstance(parsed, ast.FunctionDef)
    signature = {'args': encoded(parsed.args), 'returns': encoded(parsed.returns) if parsed.returns else None,
                 'decorator_list': []}
    return {
        'function': name, 'doc': {'prose': 'Return a list without modifying the inputs.',
                                 'operations': [{'category': 'STATE', 'what': 'preserve inputs'}]},
        'intent_test': {'source': f'def test_{name}():\n    assert {name} is not None\n',
                        'covers': [{'category': 'STATE'}], 'never': [{'category': 'OUTPUT', 'operator': 'none'}]},
        'objects': [], 'combines': [], 'signature': None, 'code': None,
        'ast_template': {'signature': signature, 'code': {'$slot': 'body'}, 'choices': {}, 'holes': {'body': 'body'}},
        'domain': 'True',
        'premises': {'status': 'proposed', 'inputs': {argument: 'bool' if argument == 'strict' else 'int' if argument == 'limit' else 'list' for argument in arguments},
                     'authored': {'kind': 'model', 'model': 'test-author', 'call': 'authored-fixture'},
                     'relations': [{'id': 'shape', 'when': [], 'holds': 'raised is not None or isinstance(result, list)',
                                    'clause': 'The returned value is a list.'}]},
    }


def unit(arguments=('items',), rich=False, nested=False):
    primary = function(arguments=arguments, rich=rich)
    body = [primary]
    if nested:
        primary['combines'] = ['helper']
        body.append(function('helper'))
    form = {'format': contract.FORMAT, 'path': 'm.py', 'doc': 'Lists.', 'imports': ['import math'], 'objects': [],
            'test_imports': ['from m import f'], 'body': body}
    code, seated = contract.seat_contract(form)
    assert code == 'ok' and contract.contract_verdict(seated) == 'ok'
    for name in contract.call_order(seated):
        code, seated = premises.confirm(seated, name, 'independent test fixture',
                                        {'kind': 'model', 'model': 'test-reviewer', 'call': 'reviewed-fixture:' + name})
        assert code == 'confirmed'
    return seated


def fold(items='items', initial='empty_list', arity=1):
    return {'shape': 'fold', 'params': {'items': items, 'item': arity, 'initial': initial}}


def code(result):
    return result['residuals'][0]['code']


@pytest.fixture(autouse=True)
def no_live_calls(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('unrequested live model or reference worker')
    monkeypatch.setattr(model, 'chat', forbidden)
    monkeypatch.setattr(premises, '_run_intent_tests', forbidden)


def test_form_contains_only_finite_catalogue_choices_and_explicit_abstention():
    supplied = unit(rich=True)
    schema = design.choice_form(supplied, 'f')
    assert isinstance(schema, dict) and set(schema) == {'enum'}
    assert design.ABSTAIN in schema['enum'] and len(schema['enum']) <= design.MAX_CHOICES
    assert {value['shape'] for value in schema['enum']} == set(design.SUPPORTED) | {'abstain'}
    assert all(value['params'].get('items', value['params'].get('subject', 'items')) in {'items', 'limit', 'strict'} for value in schema['enum'])
    assert {value['params']['fields'] for value in schema['enum'] if value['shape'] == 'scan_merge'} == {2}
    assert all('acc' not in value['params'] and 'key' not in value['params'] and 'value' not in value['params'] for value in schema['enum'])
    assert {value['params']['initial'] for value in schema['enum'] if value['shape'] == 'fold'} == set(design.LITERALS)


def test_apply_preserves_every_nonconstruction_value_and_exact_signature():
    supplied = unit(rich=True, nested=True)
    target = contract._find(supplied, 'f')[0]
    target['intent_test']['derived'] = [{'call': 'f([])', 'expected': '!=None', 'clause': 'Return a list.',
                                        'provenance': 'premise', 'witness': {'id': 'observed-fixture'}}]
    before = copy.deepcopy(supplied)
    result = design.apply(supplied, 'f', fold())
    assert result['outcome'] == 'proposed' and result['residuals'] == []
    revised = result['contract']
    node = contract._find(revised, 'f')[0]
    assert node['signature'] is None and node['code'] is None
    assert node['ast_template']['signature'] == target['ast_template']['signature']
    assert node['premises'] == target['premises'] and premises.state(revised, 'f') == 'known'
    assert contract._find(revised, 'f.helper')[0] == contract._find(supplied, 'f.helper')[0]
    restored = copy.deepcopy(revised)
    restore_node = contract._find(restored, 'f')[0]
    for field in design.CHANGED_FIELDS:
        restore_node.pop(field, None)
        if field in target:
            restore_node[field] = copy.deepcopy(target[field])
    assert restored == before and supplied == before
    assert result['revision']['from'] == design.construction_key(supplied)
    assert result['revision']['to'] == design.construction_key(revised)
    node['premises']['confirmation']['by'] = 'mutated independent result'
    assert supplied == before


def test_target_may_be_a_nested_function_without_changing_parent():
    supplied = unit(nested=True)
    result = design.apply(supplied, 'f.helper', fold())
    assert result['outcome'] == 'proposed'
    assert result['contract']['body'][0]['ast_template'] == supplied['body'][0]['ast_template']
    assert premises.state(result['contract'], 'f.helper') == 'known'


def test_construction_identity_ignores_fills_and_catches_cycles():
    supplied = unit()
    a = design.apply(supplied, 'f', fold())['contract']
    node = a['body'][0]
    accumulator = node['archetype']['params']['acc']
    code_, filled = contract.fill(a, 'f', {'holes': {'step': encoded(ast.Name(id=accumulator, ctx=ast.Load())),
                                                   'result': encoded(ast.Name(id=accumulator, ctx=ast.Load()))}})
    assert code_ == 'filled'
    assert design.construction_key(a) == design.construction_key(filled)
    assert code(design.apply(filled, 'f', fold())) == 'design:no_change'
    b = design.apply(filled, 'f', {'shape': 'guard_then_compute', 'params': {'subject': 'items'}})['contract']
    again = design.apply(b, 'f', fold())
    assert again['outcome'] == 'proposed' and design.construction_key(again['contract']) == design.construction_key(a)
    assert again['revision']['id'] != design.apply(supplied, 'f', fold())['revision']['id']


def test_same_scaffold_without_archetype_metadata_is_not_a_new_construction():
    revised = design.apply(unit(), 'f', fold())['contract']
    before = design.construction_key(revised)
    revised['body'][0].pop('archetype')
    assert design.construction_key(revised) == before
    assert code(design.apply(revised, 'f', fold())) == 'design:no_change'


@pytest.mark.parametrize(('label', 'expected'), list(design.LITERALS.items()))
def test_literal_codec_preserves_the_declared_json_type(label, expected):
    result = design.apply(unit(), 'f', fold(initial=label))
    assert result['outcome'] == 'proposed'
    actual = result['contract']['body'][0]['archetype']['params']['initial']
    assert type(actual) is type(expected) and actual == expected


def test_bool_int_literals_and_arity_have_distinct_typed_identities():
    supplied = unit()
    false = design.apply(supplied, 'f', fold(initial='false'))
    zero = design.apply(supplied, 'f', fold(initial='zero'))
    assert false['revision']['to'] != zero['revision']['to']
    assert code(design.apply(supplied, 'f', fold(arity=True))) == 'design:selection_invalid'
    assert not local_calls.matches(fold(arity=True), design.choice_form(supplied, 'f'))


def test_harness_allocates_locals_and_refuses_fixed_catalogue_collisions():
    supplied = unit(arguments=('design_item_0', 'design_acc_0'))
    result = design.apply(supplied, 'f', fold(items='design_item_0'))
    assert result['outcome'] == 'proposed'
    params = result['contract']['body'][0]['archetype']['params']
    assert params['item'] == ['design_item_1'] and params['acc'] == 'design_acc_1'
    clash = unit(arguments=('kept',))
    assert all(value['shape'] != 'filter_map' for value in design.choice_form(clash, 'f')['enum'])
    assert code(design.apply(clash, 'f', {'shape': 'filter_map', 'params': {'items': 'kept', 'item': 1}})) == 'design:local_collision'


def test_allocations_skip_import_aliases_as_well_as_parameters():
    supplied = unit(arguments=('design_item_0', 'design_acc_0'))
    supplied['imports'] = ['import math as design_item_1', 'import math as design_acc_1']
    before = copy.deepcopy(supplied)
    result = design.apply(supplied, 'f', fold(items='design_item_0'))
    assert result['outcome'] == 'proposed'
    params = result['contract']['body'][0]['archetype']['params']
    assert params['item'] == ['design_item_2'] and params['acc'] == 'design_acc_2'
    assert result['contract']['imports'] == supplied['imports'] and supplied == before


@pytest.mark.parametrize('shape', design.SUPPORTED)
def test_all_supported_shapes_allocate_public_unique_locals(shape):
    supplied = unit()
    selections = [choice for choice in design.choice_form(supplied, 'f')['enum'] if choice['shape'] == shape]
    selected = selections[-1]  # includes maximal supported unpacking arity where the shape allocates it
    result = design.apply(supplied, 'f', selected)
    assert result['outcome'] == 'proposed'
    node = result['contract']['body'][0]
    params = node['archetype']['params']
    allocated = []
    for parameter, kind in archetypes.CATALOG[shape]['params'].items():
        if kind == 'name':
            allocated.append(params[parameter])
        elif kind == 'names':
            allocated.extend(params[parameter])
            assert len(params[parameter]) == selected['params'][parameter]
    assert all(name.startswith('design_') and '__' not in name for name in allocated)
    assert len(allocated) == len(set(allocated)) and not set(allocated).intersection(params['args'])
    assert node['ast_template']['signature'] == supplied['body'][0]['ast_template']['signature']
    assert node['premises'] == supplied['body'][0]['premises']


def test_allocation_policy_identity_changes_basis_without_claiming_new_construction(monkeypatch):
    supplied = unit()
    original = design.apply(supplied, 'f', fold())
    monkeypatch.setitem(design.ALLOCATION_POLICY, 'format', 'uroboros.design-local-allocation/next-test-policy')
    changed = design.apply(supplied, 'f', fold())
    assert original['outcome'] == changed['outcome'] == 'proposed'
    assert original['basis'] != changed['basis']
    assert original['revision']['id'] != changed['revision']['id']
    assert original['revision']['to'] == changed['revision']['to']
    assert original['contract'] == changed['contract']


@pytest.mark.parametrize('selection', [None, {}, [], '', {'shape': 'fold'}, {'shape': 'fold', 'params': None},
                                      {'shape': 'fold', 'params': {'items': 'items', 'item': 0, 'initial': 'zero'}},
                                      {'shape': 'fold', 'params': {'items': 'missing', 'item': 1, 'initial': 'zero'}},
                                      {'shape': 'fold', 'params': {'items': 'items', 'item': 1, 'initial': 0}},
                                      {'shape': 'fold', 'params': {'items': 'items', 'item': 1, 'initial': 'zero', 'acc': 'chosen_by_model'}},
                                      {'shape': 'abstain', 'params': {}, 'premises': {}}, {'shape': 'invented', 'params': {}}])
def test_malformed_or_out_of_space_selections_never_change_contract(selection):
    supplied = unit()
    before = copy.deepcopy(supplied)
    result = design.apply(supplied, 'f', selection)
    assert result['outcome'] == 'refused' and result['contract'] is None
    assert code(result) == 'design:selection_invalid' and supplied == before


@pytest.mark.parametrize('shape', ['regex_parse', 'decision_table'])
def test_authored_regex_and_table_content_is_never_fabricated(shape):
    result = design.apply(unit(), 'f', {'shape': shape, 'params': {}})
    assert code(result) == 'design:unsupported_catalogue'
    assert result['residuals'][0]['exclusions'][0]['parameter_kinds'] in (['pattern'], ['rows'])


@pytest.mark.parametrize('supplied', [None, {}, [], '', {'format': contract.FORMAT}])
def test_invalid_units_refuse_before_any_call(supplied):
    assert isinstance(design.choice_form(supplied, 'f'), str)
    result = design.propose(supplied, 'f', {}, 'qwen3.5-4b')
    assert result['outcome'] == 'refused' and result['call'] is None and result['contract'] is None


@pytest.mark.parametrize('target', [None, '', 'missing', 'f.missing'])
def test_unknown_targets_are_named(target):
    assert design.choice_form(unit(), target) == 'design:unknown_target'
    assert code(design.apply(unit(), target, fold())) == 'design:unknown_target'


def test_confirmation_must_remain_independent_and_current():
    supplied = unit()
    supplied['body'][0]['premises']['confirmation']['confirmer']['call'] = 'authored-fixture'
    supplied['body'][0]['premises']['confirmation']['confirmer']['model'] = 'test-author'
    refused = design.propose(supplied, 'f', {}, 'qwen3.5-4b')
    assert code(refused) == 'design:unready' and refused['call'] is None
    assert refused['residuals'][0]['findings'][0]['code'] == 'premises:not_independent'
    supplied = unit()
    supplied['body'][0]['premises']['relations'][0]['clause'] = 'Changed intent.'
    assert code(design.apply(supplied, 'f', fold())) == 'design:unready'


def test_existing_authoring_gate_runs_on_both_sides(monkeypatch):
    supplied = unit()
    seen = []
    def gate(value, **_options):
        seen.append(copy.deepcopy(value))
        return [] if len(seen) == 1 else [{'function': 'f', 'code': 'premises:fixture_slip', 'detail': 'postcondition fixture'}]
    monkeypatch.setattr(contract, '_authoring_slips', gate)
    result = design.apply(supplied, 'f', fold())
    assert len(seen) == 2 and code(result) == 'design:unready' and result['contract'] is None
    assert result['residuals'][0]['findings'][0]['code'] == 'premises:fixture_slip'


def test_unavailable_readiness_is_never_a_pass(monkeypatch):
    def unavailable(_, **_options):raise OSError('fixture unavailable')
    monkeypatch.setattr(contract, '_authoring_slips', unavailable)
    assert code(design.apply(unit(), 'f', fold())) == 'design:readiness_unavailable'


def test_choice_bound_is_named_not_a_truncated_family():
    supplied = unit(arguments=tuple('arg' + str(index) for index in range(8)))
    assert design.choice_form(supplied, 'f') == 'design:choice_bound'
    assert code(design.apply(supplied, 'f', fold(items='arg0'))) == 'design:choice_bound'


def test_signature_conflict_and_unfixed_signature_refuse():
    supplied = unit()
    node = supplied['body'][0]
    node['signature'] = copy.deepcopy(node['ast_template']['signature'])
    node['signature']['returns'] = encoded(ast.Name(id='int', ctx=ast.Load()))
    node['code'] = encoded(ast.parse('return []').body)
    assert code(design.apply(supplied, 'f', fold())) == 'design:signature_conflict'
    supplied = unit()
    supplied['body'][0].pop('ast_template')
    assert code(design.apply(supplied, 'f', fold())) == 'design:signature_unfixed'


def test_real_local_call_schema_and_record_are_consumed():
    supplied = unit()
    selected = fold()
    requests = []
    def chat(endpoint, payload, timeout_s, api):
        requests.append(copy.deepcopy(payload))
        assert selected in payload['format']['properties']['answer']['enum']
        return json.dumps({'answer': selected}), {'prompt_tokens': 7, 'output_tokens': 3, 'done_reason': 'stop'}
    result = design.propose(supplied, 'f', {'ending': 'decompose'}, 'qwen3.5-4b', chat=chat)
    assert result['outcome'] == 'proposed' and result['contract'] is not None
    assert len(requests) == 1 and result['selection'] == selected
    assert result['call']['identity']['kind'] == 'model' and result['call']['identity']['call'].startswith('design:')
    assert result['call']['request']['payload'] == requests[0]
    assert result['call']['records']['records'][0]['content'] == json.dumps({'answer': selected})
    assert result['call']['records']['records'][0]['telemetry']['prompt_tokens'] == 7
    assert supplied['body'][0]['code'] is None


def test_actual_abstention_and_transport_remain_named_with_evidence():
    def abstain(*args):return json.dumps({'answer': design.ABSTAIN}), {}
    result = design.propose(unit(), 'f', {}, 'qwen3.5-4b', chat=abstain)
    assert code(result) == 'design:abstained' and result['call']['outcome'] == 'admitted'
    def failed(*args):raise model.TransportError('offline fixture')
    result = design.propose(unit(), 'f', {}, 'qwen3.5-4b', chat=failed)
    assert result['outcome'] == 'refused' and code(result).startswith('design:selection:')
    assert result['call']['records']['records'][0]['error'] == 'offline fixture'


def test_evidence_and_model_validation_do_not_invent_calls():
    assert code(design.propose(unit(), 'f', None, 'qwen3.5-4b')) == 'design:evidence_invalid'
    result = design.propose(unit(), 'f', {}, 'absent-model')
    assert code(result) == 'design:unknown_model' and result['call'] is None
