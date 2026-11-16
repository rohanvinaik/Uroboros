"""Authored scaffolds and pre-play controller revisions share the same warrant."""

import copy
import importlib.metadata
import json

import pytest

from tests.test_scaffold_applicability import scan, unit
from uroboros.harness import contract, design, line, model, project


def incompatible():
    supplied = unit()
    supplied['body'][0]['ast_template'] = scan(supplied)
    assert contract.contract_verdict(supplied) == 'ok'
    return supplied


def test_authored_template_is_checked_before_generation_and_can_be_redesigned(tmp_path, monkeypatch):
    supplied = incompatible()
    [slip] = contract._authoring_slips(supplied)
    assert slip['code'] == 'scaffold:fixed_unpack_contradiction'
    assert json.loads(slip['detail'])['warrant']['standing'] == 'structural_derivation'
    assert contract._authoring_slips(supplied, check_scaffolds=False) == []
    source = tmp_path / 'contract.json'
    source.write_text(json.dumps(supplied))
    monkeypatch.setattr(model, 'chat', lambda *args, **kwargs: pytest.fail('No writer before applicability'))
    result = line.execute_line(source, tmp_path / 'line', contract.LINE_MODEL, 'local', 1)
    assert result['played'] is None and result['rounds'] == []
    assert project.next_action(result)['action'] == 'propose'
    proposed = design.apply(supplied, 'f', {'shape': 'guard_then_compute', 'params': {'subject': 'text'}})
    assert proposed['outcome'] == 'proposed'
    assert contract._authoring_slips(proposed['contract']) == []


def test_installed_project_revisits_preflight_input_without_fabricating_a_round(tmp_path, monkeypatch):
    source, out = tmp_path / 'contract.json', tmp_path / 'project'
    source.write_text(json.dumps(incompatible()))
    before = source.read_bytes()
    calls = []

    def chat(endpoint, payload, timeout_s, api='openai'):
        calls.append(copy.deepcopy(payload))
        context = json.loads(payload['messages'][0]['content'])
        assert context['evidence']['why'] == 'scaffold:fixed_unpack_contradiction'
        assert all(choice['shape'] != 'scan_merge' for choice in payload['format']['properties']['answer']['enum'])
        return json.dumps({'answer': design.ABSTAIN}), {}

    monkeypatch.setattr(model, 'chat', chat)
    entry = importlib.metadata.entry_points(group='console_scripts')['uroboros'].load()
    argv = ['--model', contract.LINE_MODEL, 'project', str(source), '--out', str(out), '--design-budget', '1']
    assert entry(argv) == 1
    state = json.loads((out / 'project.json').read_text())
    assert state['design_calls'] == 1 and len(calls) == 1
    assert state['code'] == 'design:proposal_refused'
    assert state['attempts'][0]['result']['played'] is None
    assert not list((out / 'attempt_00').glob('round_*'))
    assert project._played_contract(out, state) == incompatible()
    assert entry([*argv, '--resume']) == 1
    assert len(calls) == 1 and source.read_bytes() == before


@pytest.mark.parametrize('damage', ['missing_warrant', 'changed_warrant', 'foreign_source', 'invented_round'])
def test_preflight_does_not_authorize_missing_or_changed_evidence(tmp_path, monkeypatch, damage):
    source, out = tmp_path / 'contract.json', tmp_path / 'project'
    source.write_text(json.dumps(incompatible()))
    result = project.run(source, out, contract.LINE_MODEL, design_budget=0)
    assert result['outcome'] == 'unresolved'
    state = json.loads((out / 'project.json').read_text())
    entry = copy.deepcopy(state['attempts'][0])
    monkeypatch.setattr(project, '_completed', lambda *args: None)  # isolate the fresh-warrant check beyond digest checks
    if damage == 'missing_warrant':
        monkeypatch.setattr(line, 'premises_unready', lambda _: [])
    elif damage == 'changed_warrant':
        entry['result']['escalated'][0]['detail'] = '{}'
    elif damage == 'foreign_source':
        entry['result']['contract'] = str(source)
    else:
        entry['result']['rounds'] = [{'invented': True}]
    with pytest.raises(ValueError, match='design:preflight_'):
        project._played_contract(out, state, entry)
