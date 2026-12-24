"""No-model tests of the transfer entry points and evidence boundaries."""

import ast
import copy
import importlib.util
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def runner():
    path = Path(__file__).with_name('run_transfer.py')
    spec = importlib.util.spec_from_file_location('transfer_runner_test', path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def unit(runner, task='list_length'):
    proposed = runner.read(runner.PACKAGE / 'fixtures/contracts' / (task + '.json'))
    status, confirmed = runner.premises.confirm(proposed, task, 'test-only confirmation',
                                              {'kind': 'model', 'model': 'scripted-test', 'call': 'unit-test:' + task})
    assert status == 'confirmed'
    return confirmed


def reply(runner, expression='0'):
    node = ast.parse('return ' + expression).body[0]
    status, encoded = runner.contract.json_from_ast(node)
    assert status == 'ok'
    return {'holes': {'body': [encoded]}}


def writer(runner, project, frozen, candidate, round_index=0):
    path = project / 'attempt_00' / f'round_{round_index:02d}'
    path.mkdir(parents=True)
    status, filled = runner.contract.fill(frozen, 'list_length', candidate)
    assert status == 'filled'
    runner.save(path / 'contract.json', filled)
    (path / 'calls.jsonl').write_text(json.dumps({'qualname': 'list_length', 'reply': json.dumps(candidate)}) + '\n')
    return path


def baseline(runner):
    return {'implementation': {}, 'runtime': {}, 'engines': {'Detective': {'head': 'a'}}, 'server': {}, 'files': {},
            'model': {'profile_key': 'test', 'profile': {}, 'api': 'ollama', 'endpoint': 'local', 'digest': 'a'},
            'environment': runner.instruments()[2].fingerprint({'PATH': 'test'})}


def synthetic_engines(runner, tmp_path, monkeypatch):
    basis, origins, heads, probes = {}, {}, {}, []
    for index, name in enumerate(('Detective', 'Wesker')):
        repository = tmp_path / 'engines' / name
        package = repository / name
        package.mkdir(parents=True)
        for filename, contents in ((name + '/__init__.py', ''), (name + '/core.py', 'value = 1\n'),
                                   ('pyproject.toml', '[project]\n'), ('uv.lock', 'version = 1\n')):
            (repository / filename).write_text(contents)
        origin = str(package / '__init__.py')
        head = ('b' if index else 'a') * 40
        origins[name], heads[str(repository)] = origin, head
        basis[name] = {'origin': origin, 'head': head,
                       'files': {str(path.relative_to(repository)): runner.digest(path)
                                 for path in repository.rglob('*') if path.is_file()}}
    configured = {'state': 'ok', 'python': 'configured-engine-python', 'pythonpath': 'configured-engine-path'}
    monkeypatch.setattr(runner.detective, 'engine', lambda: dict(configured))

    def command(argv, **kwargs):
        if argv[0] == configured['python']:
            probes.append((list(argv), kwargs))
            assert kwargs['env']['PYTHONPATH'] == configured['pythonpath']
            return SimpleNamespace(returncode=0, stdout=json.dumps(origins))
        assert argv[0] == 'git'
        output = heads.get(str(kwargs['cwd']), 'a' * 40) + '\n' if argv[:2] == ['git', 'rev-parse'] else ''
        return SimpleNamespace(returncode=0, stdout=output)

    monkeypatch.setattr(runner.subprocess, 'run', command)
    return {'basis': basis, 'origins': origins, 'heads': heads, 'probes': probes}


def clearance_fixture(runner, tmp_path, monkeypatch):
    monkeypatch.setattr(runner, 'ROOT', tmp_path)
    engines = synthetic_engines(runner, tmp_path, monkeypatch)
    production = tmp_path / 'source.py'
    production.write_text('value = 1\n')
    artifacts = {}
    for name in ('corpus', 'baseline', 'revised', 'native'):
        path = tmp_path / (name + '.json')
        path.write_text('{}\n')
        artifacts[name] = {'path': str(path), 'sha256': runner.digest(path)}
    runtime_files = {}
    for index in range(3):
        path = tmp_path / f'backend-{index}.bin'
        path.write_bytes(b'native')
        runtime_files[str(path)] = runner.digest(path)
    path = tmp_path / 'clearance.json'
    runner.save(path, {'status': 'passed', 'model_calls': 0, 'artifacts': artifacts,
                       'production_files': {'source.py': runner.digest(production)}, 'runtime_files': runtime_files,
                       'engine_basis': engines['basis']})
    return path, runtime_files, engines


def test_plan_real_fixture_order_has_no_model_or_server_calls(runner, tmp_path, monkeypatch):
    monkeypatch.setattr(runner, 'snapshot', lambda _: pytest.fail('plan queried live metadata'))
    monkeypatch.setattr(runner.local_calls, 'ask', lambda *a, **k: pytest.fail('plan called a model'))
    path = tmp_path / 'plan.json'
    assert runner.main(['plan', '--expected-head', 'a' * 40, '--out', str(path)]) == 0
    result = runner.read(path)
    assert len(result['confirmations']) == 13
    assert len(result['donors']) == 5
    assert len(result['cells']) == 18
    assert [cell['arm'] for cell in result['cells']] == [arm for order in runner.ORDER * 2 for arm in order]
    assert result['options'] == runner.OPTIONS
    assert result['model_calls'] == 0


def test_installed_cli_help_through_actual_capture_has_zero_generations(runner, tmp_path):
    helper = runner.instruments()[0]
    completed = subprocess.run([helper.PYTHON, '-B', runner.SCRIPT, '_cli', '--wire-dir', tmp_path / 'wire',
                                '--', '--model', runner.MODEL, 'project', '--help'], cwd=runner.ROOT,
                               text=True, capture_output=True, timeout=30, check=False)
    assert completed.returncode == 0, completed.stderr
    assert '--learning-memory' in completed.stdout
    assert runner.read(tmp_path / 'wire/capture.json')['calls_started'] == 0
    assert runner.read(tmp_path / 'learning-checks/capture.json')['checks_started'] == 0


@pytest.mark.parametrize('value', [None, {}, {'decision': 'abstain'}, {'decision': 'revise'}])
def test_confirmation_never_invents_agreement(runner, tmp_path, monkeypatch, value):
    source = tmp_path / 'input.json'
    runner.save(source, {'task': 'list_length', 'brief': 'Return the number of input elements.',
                         'contract': runner.read(runner.PACKAGE / 'fixtures/contracts/list_length.json')})
    calls = []
    def ask(model, prompt, form, operation):
        calls.append(json.loads(prompt))
        return {'outcome': 'admitted', 'value': value, 'identity': {'kind': 'model', 'model': 'fake', 'call': operation}}
    monkeypatch.setattr(runner.local_calls, 'ask', ask)
    out = tmp_path / 'confirm'
    (out / 'process').mkdir(parents=True)
    assert runner._confirm(source, out) == 1
    assert len(calls) == 1
    assert runner.read(out / 'confirmation.json')['status'] == 'refused'
    assert not (out / 'confirmed.contract.json').exists()
    assert calls[0]['sheet']['supplied_intent'] == 'Return the number of input elements.'


def test_actual_wrong_donor_reply_yields_resolved_seed_without_reference(runner, tmp_path, monkeypatch):
    monkeypatch.setenv('UROBOROS_SANDBOX', '0')
    frozen = unit(runner)
    project = tmp_path / 'donor'
    writer(runner, project, frozen, reply(runner, '0'))
    result = runner.seed(frozen, project, 'list_length', ['[4, 5]', '[1]'], tmp_path / 'seed')
    assert result['status'] == 'ready'
    assert len(result['memory']['rules']) == 2
    assert all(row['judgment']['verdict'].startswith('contradicts:') for row in result['memory']['rules'])
    assert all(row['origin']['kind'] == 'declared_transfer_training' for row in result['memory']['rules'])
    assert [row['origin']['input_literal'] for row in result['memory']['rules']] == ['[4, 5]', '[1]']


def test_compiler_bridge_precedes_next_round_and_malformed_writer_is_retained(runner, tmp_path):
    frozen = unit(runner)
    project = tmp_path / 'donor'
    row = writer(runner, project, frozen, reply(runner, '2'), round_index=1)
    (row / 'calls.jsonl').write_text((row / 'calls.jsonl').read_text() + 'malformed\nnull\n')
    candidate = reply(runner, '1')
    status, filled = runner.contract.fill(frozen, 'list_length', candidate)
    assert status == 'filled'
    runner.save(project / 'attempt_00/inquiry_01/candidate.json',
                {'status': 'proposed', 'reply': candidate, 'contract': filled,
                 'provenance': {'function': 'list_length'}, 'disposition': 'rejected_by_learning'})
    result = runner.candidates(project, 'list_length', frozen)
    assert [row['origin']['kind'] for row in result['candidates']] == ['compiler_bridge', 'writer']
    assert len(result['refusals']) == 2


def test_empty_donor_does_not_acquire_synthetic_rules(runner, tmp_path):
    result = runner.seed(unit(runner), tmp_path / 'missing', 'list_length', ['[1]'], tmp_path / 'seed')
    assert result['status'] == 'not_exposed'
    assert result['memory'] == runner.learning.empty()
    assert result['candidate_count'] == 0


def test_capture_records_original_fresh_checks_and_preserves_results(runner, tmp_path, monkeypatch):
    expected = {'status': 'contradicts', 'candidate_key': 'candidate',
                'checks': [{'status': 'contradicts', 'check': 'checked', 'record': {'id': 'actual'}}]}
    calls = []
    def checked(*args, **kwargs):
        calls.append((args, kwargs))
        return expected
    monkeypatch.setattr(runner.learning, 'check', checked)
    with runner.capture_learning(tmp_path / 'checks'):
        assert runner.learning.check(runner.learning.empty(), unit(runner), 'list_length', reply(runner)) is expected
    assert runner.learning.check is checked
    assert len(calls) == 1
    measured = runner.observations(tmp_path / 'no-project', tmp_path / 'checks')
    assert measured['distinct_rule_eliminated_candidates'] == 1
    assert measured['rule_eliminations'][0]['witnesses'] == expected['checks']


def test_capture_restores_original_on_fault(runner, tmp_path, monkeypatch):
    def fail(*_args, **_kwargs):
        raise RuntimeError('recorded fault')
    monkeypatch.setattr(runner.learning, 'check', fail)
    with pytest.raises(RuntimeError, match='recorded fault'), runner.capture_learning(tmp_path / 'checks'):
        runner.learning.check(runner.learning.empty(), unit(runner), 'list_length', reply(runner))
    assert runner.learning.check is fail
    assert runner.read(tmp_path / 'checks/check_0000.json')['status'] == 'fault'


def test_wire_counts_missing_boolean_counters_and_explicit_visible_context(runner, tmp_path):
    context = {'learning': {'constraints': [{'call': 'f([1])'}], 'guidance': 'Observe f([1]).'}}
    runner.save(tmp_path / 'call_0000.json', {'status': 'returned', 'request': {'messages': [{'content': json.dumps(context)}], 'options': {'temperature': 0}},
                'raw_response': {'prompt_eval_count': 11, 'eval_count': True},
                'callers': [{'module': 'uroboros.harness.contract', 'function': '_sent'}]})
    runner.save(tmp_path / 'call_0001.json', {'status': 'fault', 'request': {'options': {'temperature': 0}}, 'callers': []})
    result = runner.wire_metrics(tmp_path, ['f([1])'])
    assert result['calls'] == 2 and result['writer_calls'] == 1
    assert result['all_call_counters']['prompt_tokens'] == {'status': 'partial', 'sum': 11, 'measured_calls': 1, 'missing_calls': 1}
    assert result['writer_counters']['output_tokens']['status'] == 'unmeasured'
    assert result['records'][0]['mapped_seed_calls_explicitly_present'] == ['f([1])']
    assert result['records'][0]['learning_context_canonical_json_bytes'] > 0
    assert runner.wire_metrics(tmp_path / 'missing')['all_call_counters']['prompt_tokens']['status'] == 'no_calls'


def test_engine_upgrade_stops_before_next_cell(runner, tmp_path, monkeypatch):
    before = baseline(runner)
    after = copy.deepcopy(before)
    after['engines']['Detective']['head'] = 'upgrade'
    monkeypatch.setattr(runner, 'snapshot', lambda _: after)
    state = {'status': 'running', 'steps': []}
    result = runner._stage({}, before, state, tmp_path, 'probe', lambda: pytest.fail('ran after drift'))
    assert result is None
    assert state['status'] == 'drifted'
    assert state['steps'][0]['comparison']['changed'] == ['engines']


def test_stage_fault_is_checkpointed_without_retry(runner, tmp_path, monkeypatch):
    before = baseline(runner)
    monkeypatch.setattr(runner, 'snapshot', lambda _: before)
    state = {'status': 'running', 'steps': []}
    count = []
    def fail():
        count.append(1)
        raise RuntimeError('no retry')
    assert runner._stage({}, before, state, tmp_path, 'fault', fail) is None
    assert count == [1]
    assert state['steps'][0]['status'] == 'fault'
    assert state['status'] == 'running'


def test_unchecked_delivery_never_executes_acceptance(runner, tmp_path, monkeypatch):
    monkeypatch.setattr(runner, 'process', lambda *a, **k: pytest.fail('accepted unchecked code'))
    result = runner.acceptance(tmp_path / 'manifest.json', 'list_length', {'status': 'unavailable'}, tmp_path)
    assert result['outcome'] == 'no_code'


@pytest.mark.parametrize("exposed", [False, True])
def test_run_entry_consumes_readiness_before_recipient_calls(runner, tmp_path, monkeypatch, exposed):
    plan_path = tmp_path / 'plan.json'
    runner.save(plan_path, runner.plan(runner.PACKAGE / 'fixtures/manifest.json', 'a' * 40))
    clearance = tmp_path / 'clearance.json'
    runner.save(clearance, {})
    engines = synthetic_engines(runner, tmp_path, monkeypatch)
    monkeypatch.setattr(runner, '_clearance', lambda *_: {'path': str(clearance), 'sha256': runner.digest(clearance),
                                                        'engine_basis': engines['basis']})
    before = baseline(runner)
    monkeypatch.setattr(runner, 'snapshot', lambda _: before)
    helper = runner._module('_readiness_test_fixtures', runner.PACKAGE / 'test_donor_readiness.py')
    _, memories, recipients = helper.ready_inputs(confirmed_recipients=True)
    def confirm(_planned, task, out):
        path = out / 'test-confirmed' / (task + '.json')
        runner.save(path, recipients.get(task, unit(runner, task)))
        return {'confirmation': {'status': 'confirmed', 'contract': str(path)}}
    monkeypatch.setattr(runner, '_confirmation_cell', confirm)
    calls = []
    def project(task, confirmed, memory, out):
        calls.append((task, str(memory), Path(memory).read_bytes()))
        return {'project': str(out / 'project'), 'selection': {'status': 'unavailable'}}
    monkeypatch.setattr(runner, '_project', project)
    def acquire(*args):
        folder = args[-1]
        memory = memories[folder.parent.name][folder.name] if exposed else runner.learning.empty()
        return {'memory': memory, 'status': 'ready' if exposed else 'not_exposed'}
    monkeypatch.setattr(runner, '_seed_cell', acquire)
    code = runner.main(['run', '--plan', str(plan_path), '--out', str(tmp_path / 'run'), '--clearance', str(clearance)])
    result = runner.read(tmp_path / 'run/campaign.json')
    assert code == (0 if exposed else 1)
    assert result['status'] == ('completed' if exposed else 'refused')
    assert result['readiness']['status'] == ('ready' if exposed else 'unready')
    assert len(result['cells']) == (18 if exposed else 0)
    assert len(calls) == (23 if exposed else 5)
    assert len({path for _, path, _ in calls}) == len(calls)
    if exposed:
        assert [row['cell'] for row in result['cells']] == runner.read(plan_path)['cells']
        assert all(row['result']['acceptance']['outcome'] == 'no_code' for row in result['cells'])
        assert all(value['matched_rules'] == 3 for value in result['seeds'].values())
        for row in result['cells']:
            cell, observed = row['cell'], row['result']
            seed = result['seeds'][cell['family']]
            assert observed['initial_memory_sha256'] == seed['hashes'][cell['arm']]
            assert Path(observed['initial_memory']).read_bytes() == Path(seed['files'][cell['arm']]).read_bytes()
            assert observed['initial_contract_sha256'] == result['readiness']['recipient_contracts'][cell['task']]['sha256']
    else:
        assert result['code'] == 'transfer:seeds_unready'
        assert 'inverse_probes' not in result
        assert all(value['status'] == 'not_exposed' for value in result['seeds'].values())


@pytest.mark.parametrize('raises', [False, True])
def test_capture_malformed_arguments_do_not_replace_original_behavior(runner, tmp_path, monkeypatch, raises):
    class Opaque:
        def __deepcopy__(self, _memo):
            raise RuntimeError('cannot capture this request')
    opaque = Opaque()
    returned = object()
    calls = []
    def original(memory, candidate_unit, name, candidate, *, cache=None):
        calls.append((memory, candidate_unit, name, candidate, cache))
        if raises:
            raise LookupError('original exception')
        return returned
    monkeypatch.setattr(runner.learning, 'check', original)
    with runner.capture_learning(tmp_path / 'checks'):
        if raises:
            with pytest.raises(LookupError, match='original exception'):
                runner.learning.check(None, None, None, opaque)
        else:
            assert runner.learning.check(None, None, None, opaque) is returned
    assert runner.learning.check is original
    assert calls == [(None, None, None, opaque, None)]
    captured = runner.read(tmp_path / 'checks/check_0000.json')
    assert captured['request_capture'] == 'unavailable'
    assert captured['status'] == ('fault' if raises else 'returned')


@pytest.mark.parametrize('after', [False, True])
def test_snapshot_fault_is_named_saved_and_stops(runner, tmp_path, monkeypatch, after):
    before = baseline(runner)
    calls = []
    def snapshot(_):
        calls.append(1)
        if len(calls) == (2 if after else 1):
            raise OSError('snapshot unavailable')
        return before
    monkeypatch.setattr(runner, 'snapshot', snapshot)
    state = {'status': 'running', 'steps': []}
    actions = []
    def act():
        actions.append(1)
        return {'preserved': True}
    assert runner._stage({}, before, state, tmp_path, 'probe', act) is None
    saved = runner.read(tmp_path / 'campaign.json')
    assert saved['status'] == 'unavailable'
    assert saved['steps'][0]['phase'] == ('after_snapshot' if after else 'before_snapshot')
    assert actions == ([1] if after else [])
    if after:
        assert saved['steps'][0]['result'] == {'preserved': True}


def test_project_temperature_violation_is_explicit_invalid_measurement(runner, tmp_path, monkeypatch):
    confirmed, memory = tmp_path / 'confirmed.json', tmp_path / 'memory.json'
    runner.save(confirmed, unit(runner))
    runner.save(memory, runner.learning.empty())
    def execute(_label, _argv, logs):
        runner.save(logs / 'wire/call_0000.json', {'status': 'returned', 'request': {'options': {'temperature': False}}})
        return {'status': 'exited', 'exit_code': 1}
    monkeypatch.setattr(runner, 'process', execute)
    monkeypatch.setattr(runner.instruments()[1], 'selected_delivery', lambda *_: {'status': 'unavailable'})
    result = runner._project('list_length', confirmed, memory, tmp_path / 'cell')
    assert result['measurement']['status'] == 'invalid'
    assert result['measurement']['code'] == 'transfer:temperature_changed'
    assert len(result['measurement']['violations']) == 1


def test_clearance_checks_all_native_backend_files(runner, tmp_path, monkeypatch):
    clearance, runtime_files, engines = clearance_fixture(runner, tmp_path, monkeypatch)
    result = runner._clearance({'expected_head': 'a' * 40}, clearance)
    assert result['runtime_files'] == runtime_files
    assert result['engine_basis'] == engines['basis']
    assert len(engines['probes']) == 1
    Path(next(iter(runtime_files))).write_bytes(b'upgraded')
    with pytest.raises(ValueError, match='transfer:runtime_file_changed'):
        runner._clearance({'expected_head': 'a' * 40}, clearance)


def test_matched_seeds_truncate_real_rules_and_keep_unexposed_status(runner, tmp_path, monkeypatch):
    monkeypatch.setenv('UROBOROS_SANDBOX', '0')
    frozen = unit(runner)
    project = tmp_path / 'donor'
    writer(runner, project, frozen, reply(runner))
    relevant = runner.seed(frozen, project, 'list_length', ['[1]', '[2, 3]'], tmp_path / 'relevant')['memory']
    sham = runner.seed(frozen, project, 'list_length', ['[7]'], tmp_path / 'sham')['memory']
    matched = runner.matched_memories(relevant, sham)
    assert matched['matched_rules'] == 1
    assert matched['available'] == {'relevant': 2, 'sham': 1}
    assert len(matched['memories']['relevant']['rules']) == 1
    assert len(relevant['rules']) == 2
    assert runner.matched_memories(relevant, runner.learning.empty())['status'] == 'not_exposed'


def test_readiness_rejects_changed_seed_before_mapping(runner, tmp_path):
    path = tmp_path / 'seed.json'
    runner.save(path, runner.learning.empty())
    row = {'files': {'relevant': str(path)}, 'hashes': {'relevant': runner.digest(path)}}
    path.write_text('{}')
    result = runner._seed_readiness({}, {'runs': row}, {})
    assert result['status'] == 'unready'
    assert result['code'] == 'transfer:frozen_seed_changed'


def test_recipient_rechecks_frozen_seed_hash_before_generation(runner, tmp_path, monkeypatch):
    source = tmp_path / 'seed.json'
    runner.save(source, runner.learning.empty())
    seeds = {'runs': {'files': {'relevant': str(source)}, 'hashes': {'relevant': runner.digest(source)}}}
    source.write_text('{}')
    monkeypatch.setattr(runner, '_project', lambda *_: pytest.fail('generated after seed changed'))
    with pytest.raises(ValueError, match='transfer:frozen_seed_changed'):
        runner._recipient_cell({}, {'index': 0, 'task': 'run_lengths', 'family': 'runs', 'arm': 'relevant'},
                               'unused', seeds, tmp_path / 'run', {})


def test_changed_recipient_frame_refuses_before_generation(runner, tmp_path, monkeypatch):
    source, confirmed = tmp_path / 'seed.json', tmp_path / 'confirmed.json'
    runner.save(source, runner.learning.empty())
    runner.save(confirmed, unit(runner, 'run_lengths'))
    binding = {'recipient_contracts': {'run_lengths': {'sha256': runner.digest(confirmed)}}}
    seeds = {'runs': {'status': 'matched', 'files': {'relevant': str(source)},
                       'hashes': {'relevant': runner.digest(source)}}}
    helper = runner._module('_readiness_test_fixtures', runner.PACKAGE / 'test_donor_readiness.py')
    runner.save(confirmed, helper.synthetic_contract('run_lengths', confirm=True))
    monkeypatch.setattr(runner, '_project', lambda *_: pytest.fail('generated from an unchecked frame'))
    with pytest.raises(ValueError, match='transfer:recipient_contract_changed'):
        runner._recipient_cell({}, {'index': 0, 'task': 'run_lengths', 'family': 'runs', 'arm': 'relevant'},
                               confirmed, seeds, tmp_path / 'run', binding)


def test_whole_run_stops_when_first_cell_snapshot_fails(runner, tmp_path, monkeypatch):
    plan_path, clearance = tmp_path / 'plan.json', tmp_path / 'clearance.json'
    runner.save(plan_path, runner.plan(runner.PACKAGE / 'fixtures/manifest.json', 'a' * 40))
    runner.save(clearance, {})
    engines = synthetic_engines(runner, tmp_path, monkeypatch)
    monkeypatch.setattr(runner, '_clearance', lambda *_: {'path': str(clearance), 'sha256': runner.digest(clearance),
                                                        'engine_basis': engines['basis']})
    before = baseline(runner)
    count = []
    def snapshot(_):
        count.append(1)
        if len(count) > 1:
            raise OSError('engine disappeared')
        return before
    monkeypatch.setattr(runner, 'snapshot', snapshot)
    monkeypatch.setattr(runner, '_confirmation_cell', lambda *_: pytest.fail('continued after unavailable basis'))
    result = runner.run(plan_path, tmp_path / 'run', clearance=clearance)
    assert result['status'] == 'unavailable'
    assert len(result['steps']) == 1 and result['cells'] == []


def test_actual_budget_zero_inquiry_status_reaches_observations(runner, tmp_path, monkeypatch):
    from uroboros.harness import inquiry

    monkeypatch.setattr(runner.local_calls, 'ask', lambda *a, **k: pytest.fail('budget zero called a model'))
    project = tmp_path / 'project'
    folder = project / 'attempt_00/inquiry_01'
    transcript = inquiry.investigate(unit(runner), 'list_length', {}, folder, runner.MODEL, budget=0)
    assert transcript['status'] == 'budget_exhausted'
    measured = runner.observations(project, tmp_path / 'checks')['inquiry']
    assert len(measured) == 1
    assert measured[0]['status'] == runner.read(folder / 'inquiry.json')['status'] == 'budget_exhausted'
    assert measured[0]['residuals'] == transcript['residuals']
    assert 'outcome' not in measured[0]


@pytest.mark.parametrize('change,code', [
    ('source', 'sources'), ('added', 'sources'), ('removed', 'sources'),
    ('configuration', 'sources'), ('head', 'head'), ('origin', 'origin'),
])
def test_engine_changes_refuse_before_snapshot_or_generation(runner, tmp_path, monkeypatch, change, code):
    clearance, _, engines = clearance_fixture(runner, tmp_path, monkeypatch)
    repository = Path(engines['origins']['Detective']).parent.parent
    if change == 'source':
        (repository / 'Detective/core.py').write_text('value = 2\n')
    elif change == 'added':
        (repository / 'Detective/new.py').write_text('new = True\n')
    elif change == 'removed':
        (repository / 'Detective/core.py').unlink()
    elif change == 'configuration':
        (repository / 'uv.lock').write_text('version = 2\n')
    elif change == 'head':
        engines['heads'][str(repository)] = 'c' * 40
    else:
        origin = tmp_path / 'alternate/Detective/__init__.py'
        origin.parent.mkdir(parents=True)
        origin.write_text('')
        engines['origins']['Detective'] = str(origin)
    planned = tmp_path / 'plan.json'
    runner.save(planned, {'expected_head': 'a' * 40})
    monkeypatch.setattr(runner, '_verify_plan', lambda _: None)
    monkeypatch.setattr(runner, 'snapshot', lambda _: pytest.fail('snapshot preceded engine comparison'))
    monkeypatch.setattr(runner.local_calls, 'ask', lambda *a, **k: pytest.fail('model preceded engine comparison'))
    out = tmp_path / 'run'
    with pytest.raises(ValueError, match='transfer:engine_' + code + '_changed'):
        runner.run(planned, out, clearance=clearance)
    assert not out.exists()


@pytest.mark.parametrize('corruption', ['missing', 'null', 'empty', 'unknown_engine', 'head', 'origin', 'files', 'hash'])
def test_missing_or_malformed_engine_basis_is_named_before_resolution(runner, tmp_path, monkeypatch, corruption):
    clearance, _, engines = clearance_fixture(runner, tmp_path, monkeypatch)
    receipt = runner.read(clearance)
    if corruption == 'missing':
        del receipt['engine_basis']
    elif corruption == 'null':
        receipt['engine_basis'] = None
    elif corruption == 'empty':
        receipt['engine_basis'] = {}
    elif corruption == 'unknown_engine':
        receipt['engine_basis']['Another'] = receipt['engine_basis'].pop('Wesker')
    elif corruption == 'head':
        receipt['engine_basis']['Detective']['head'] = True
    elif corruption == 'origin':
        receipt['engine_basis']['Detective']['origin'] = 'Detective/__init__.py'
    elif corruption == 'files':
        receipt['engine_basis']['Detective']['files'] = []
    else:
        receipt['engine_basis']['Detective']['files']['Detective/core.py'] = 'not-a-hash'
    runner.save(clearance, receipt)
    code = 'missing' if corruption in ('missing', 'null') else 'invalid'
    with pytest.raises(ValueError, match='transfer:clearance_engine_basis_' + code):
        runner._clearance({'expected_head': 'a' * 40}, clearance)
    assert not engines['probes']


def test_unavailable_actual_engine_origin_is_named(runner, tmp_path, monkeypatch):
    clearance, _, engines = clearance_fixture(runner, tmp_path, monkeypatch)
    engines['origins']['Wesker'] = None
    with pytest.raises(ValueError, match='transfer:engine_basis_unavailable'):
        runner._clearance({'expected_head': 'a' * 40}, clearance)


def test_stage_engine_comparison_precedes_model_metadata_and_action(runner, tmp_path, monkeypatch):
    before = baseline(runner)
    clearance, _, engines = clearance_fixture(runner, tmp_path, monkeypatch)
    authorized = runner._clearance({'expected_head': 'a' * 40}, clearance)
    repository = Path(engines['origins']['Wesker']).parent.parent
    (repository / 'Wesker/added.py').write_text('changed = True\n')
    monkeypatch.setattr(runner, 'instruments', lambda: pytest.fail('metadata preceded engine comparison'))
    state = {'status': 'running', 'steps': []}
    assert runner._stage({'engine_basis': authorized['engine_basis']}, before, state, tmp_path / 'run',
                         'probe', lambda: pytest.fail('cell ran after engine change')) is None
    assert state['status'] == 'unavailable'
    assert state['steps'][0]['detail'] == 'transfer:engine_sources_changed'
    assert state['steps'][0]['phase'] == 'before_snapshot'


def test_elimination_identity_includes_contract_and_keeps_missing_components_unmeasured(runner, tmp_path):
    checks = tmp_path / 'checks'
    checked = {'status': 'contradicts', 'candidate_key': 'same reply',
               'checks': [{'status': 'contradicts', 'check': 'checked', 'record': {'id': 'witness'}}]}
    for index, basis in enumerate(('basis-a', 'basis-a', 'basis-b')):
        runner.save(checks / f'check_{index:04d}.json',
                    {'function': 'f', 'contract_digest': basis, 'result': checked})
    measured = runner.observations(tmp_path / 'project', checks)
    assert measured['distinct_rule_eliminated_candidates'] == 2
    assert measured['distinct_rule_eliminated_candidates_status'] == 'measured'
    assert measured['unmeasured_rule_elimination_identities'] == 0
    assert [row['contract_digest'] for row in measured['rule_eliminations']] == ['basis-a', 'basis-a', 'basis-b']
    missing = [
        {'function': 'f', 'result': checked},
        {'contract_digest': 'basis-a', 'result': checked},
        {'function': 'f', 'contract_digest': 'basis-a', 'result': {**checked, 'candidate_key': None}},
    ]
    for index, row in enumerate(missing, 3):
        runner.save(checks / f'check_{index:04d}.json', row)
    partial = runner.observations(tmp_path / 'project', checks)
    assert partial['distinct_rule_eliminated_candidates'] == 2
    assert partial['unmeasured_rule_elimination_identities'] == 3
    assert partial['distinct_rule_eliminated_candidates_status'] == 'partial'
    unknown = tmp_path / 'unknown'
    runner.save(unknown / 'check_0000.json', missing[0])
    unmeasured = runner.observations(tmp_path / 'project', unknown)
    assert unmeasured['distinct_rule_eliminated_candidates'] == 0
    assert unmeasured['unmeasured_rule_elimination_identities'] == 1
    assert unmeasured['distinct_rule_eliminated_candidates_status'] == 'unmeasured'
