"""Four fixed-contract local-4B runs; see the adjacent frozen PLAN.md.

Only main executes commands. Import and --help perform no model/server calls.
The original campaign supplies unchanged wire observation and metric helpers;
selection is deliberately stricter than that campaign's diagnostic fallback.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import time
import urllib.request
from collections import Counter

ROOT = Path(__file__).resolve().parents[3]
PACKAGE = ROOT / 'experiments/fresh-campaign-20261113'
PILOT = ROOT / '.detective/fresh-campaign/live-20261113-pilot-01'
MODEL = 'qwen3.5-4b'
TASKS = ('run_length_encode', 'split_escaped')
ORDER = [(task, budget) for task in TASKS for budget in (0, 2)]
LIMIT = 900
OPTIONS = {'ceiling': 2, 'inquiry_budget': 0, 'taste': True, 'target': None,
           'learning_memory_file': None, 'learning_budget': 0, 'repair_render': 'record'}
FIXED = {'run_length_encode': '0343c0a87d02984f683621708b4a246ea3d4b907cbee682883e11696efcff4b4',
         'split_escaped': '68593fcf4379bae7aea804df9d81dd065b6bbc811c3560bea3b291062318bc08'}


def read(path):
    return json.loads(Path(path).read_text())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=True, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def key(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError('followup:instrument_unavailable')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def instrument():
    replay = load_module('_followup_replay', PACKAGE / 'replay.py')
    replay.verify()
    return load_module('_followup_original', PACKAGE / 'run_campaign.py')


def process(helper, label, argv, logs, *, timeout=LIMIT):
    """Owned synchronous execution, with a receipt even on timeout/cancellation."""
    logs.mkdir(parents=True, exist_ok=False)
    requested = list(map(str, argv))
    executed = requested
    if requested[0] == str(helper.CLI):
        executed = [str(helper.PYTHON), '-B', str(helper.SCRIPT), '_cli',
                    '--wire-dir', str(logs / 'wire'), '--', *requested[1:]]
    command = [str(helper.OWNED), '--label', label, '--', *executed]
    record = {'requested_command': requested, 'command': command, 'started': helper.now(),
              'timeout_seconds': timeout, 'stdout': str(logs / 'stdout.txt'),
              'stderr': str(logs / 'stderr.txt'), 'status': 'starting', 'cleanup': []}
    save(logs / 'process.json', record)
    child = None
    started = time.monotonic()
    try:
        with (logs / 'stdout.txt').open('w') as stdout, (logs / 'stderr.txt').open('w') as stderr:
            child = subprocess.Popen(command, cwd=ROOT, env=helper.environment(), stdout=stdout,
                                     stderr=stderr, start_new_session=True)
            try:
                record.update(exit_code=child.wait(timeout=timeout), status='exited')
            except subprocess.TimeoutExpired:
                record['status'] = 'timeout'
    except BaseException as error:
        record.update(status='interrupted', error=type(error).__name__, detail=str(error))
        raise
    finally:
        if child is not None and child.poll() is None:
            child.terminate()
            record['cleanup'].append('sent_owned_run_terminate')
            try:
                child.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                record['cleanup'].append('sent_process_group_kill')
                child.wait(timeout=15)
        if child is not None:
            record['exit_code'] = child.returncode
        record.update(finished=helper.now(), wall_seconds=time.monotonic() - started)
        if (logs / 'wire').is_dir():
            record['wire'] = helper.wire_metrics(logs / 'wire')
        save(logs / 'process.json', record)
    return record


def local_path(folder, relative, *, directory=False):
    if not isinstance(relative, str) or not relative:
        raise ValueError('followup:path_invalid')
    part = Path(relative)
    if part.is_absolute() or part.as_posix() != relative or any(p in ('.', '..') for p in part.parts):
        raise ValueError('followup:path_invalid')
    path = folder / part
    if path == folder or not path.resolve().is_relative_to(folder):
        raise ValueError('followup:path_foreign')
    if any(p.is_symlink() for p in [path, *path.parents] if p.is_relative_to(folder)):
        raise ValueError('followup:path_symlink')
    if not (path.is_dir() if directory else path.is_file()):
        raise ValueError('followup:path_missing')
    return path


def absolute_owned(folder, value):
    if not isinstance(value, str) or not Path(value).is_absolute() or not Path(value).is_relative_to(folder):
        raise ValueError('followup:path_foreign')
    return local_path(folder, Path(value).relative_to(folder).as_posix(), directory=True)


def selected_delivery(folder, source_sha, options, contract_verdict):
    """Return a named refusal or a hash-checked, attempt-owned delivered module."""
    try:
        state = read(folder / 'project.json')
        if (state.get('format'), state.get('root'), state.get('phase'), state.get('outcome'), state.get('code')) != (
                'uroboros.construction/1', str(folder), 'finished', 'done', 'done'):
            return {'status': 'unavailable', 'code': 'followup:no_delivered_project',
                    'outcome': state.get('outcome'), 'project_code': state.get('code')}
        basis = state['basis']
        if basis['source'] != source_sha or basis['model'] != MODEL or basis['design_budget'] != 2 or key(basis['options']) != key(options):
            raise ValueError('followup:project_basis_changed')
        artifacts = state['artifacts']
        if not isinstance(artifacts, dict) or not artifacts:
            raise ValueError('followup:artifact_manifest_missing')
        for relative, expected in artifacts.items():
            if digest(local_path(folder, relative)) != expected:
                raise ValueError('followup:artifact_changed')
        if artifacts.get('original.json') != source_sha:
            raise ValueError('followup:source_changed')
        entries = state['attempts']
        entry = entries[-1]
        if entry['index'] != len(entries)-1 or type(entry['index']) is not int or entry['status'] != 'completed' or entry['directory'] != f"attempt_{entry['index']:02d}":
            raise ValueError('followup:attempt_invalid')
        attempt = local_path(folder, entry['directory'], directory=True)
        files = {p.relative_to(folder).as_posix() for p in attempt.rglob('*')
                 if p.is_file() and '__pycache__' not in p.parts and '.git' not in p.parts}
        if files != {name for name in artifacts if name.startswith(entry['directory'] + '/')}:
            raise ValueError('followup:attempt_files_changed')
        line = state['line']
        if line['outcome'] != 'done' or line.get('admission', {}).get('outcome') not in ('checked', 'admitted'):
            raise ValueError('followup:admission_unchecked')
        expected_result = entry['directory'] + '/controller-result.json'
        if entry['result_file'] != expected_result or key(entry['result']) != key(line):
            raise ValueError('followup:line_mismatch')
        for relative in (expected_result, entry['directory'] + '/line.json'):
            if relative not in artifacts or key(read(local_path(folder, relative))) != key(line):
                raise ValueError('followup:line_mismatch')
        played = absolute_owned(attempt, line['played'])
        selected = absolute_owned(attempt, line.get('selected', str(played)))
        taste = line.get('taste')
        if taste is not None and (not isinstance(taste, dict) or taste.get('selected') != str(selected)):
            raise ValueError('followup:taste_selection_mismatch')
        if selected != played and (not isinstance(taste, dict) or taste.get('admission', {}).get('outcome') not in ('checked', 'admitted')):
            raise ValueError('followup:taste_unchecked')
        for delivery in {played, selected}:
            path = local_path(delivery, 'contract.json')
            unit = read(path)
            if path.relative_to(folder).as_posix() not in artifacts or contract_verdict(unit) != 'ok':
                raise ValueError('followup:contract_unchecked')
            module = local_path(delivery, unit['path'])
            if module.relative_to(folder).as_posix() not in artifacts:
                raise ValueError('followup:module_unchecked')
        unit = read(selected / 'contract.json')
        module = local_path(selected, unit['path'])
        return {'status': 'selected', 'code': 'followup:delivery_checked', 'module': str(module),
                'module_sha256': digest(module), 'selected': str(selected), 'attempt': str(attempt),
                'contract_sha256': digest(selected / 'contract.json'), 'artifact_count': len(artifacts),
                'admission': line['admission'], 'taste': taste}
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as error:
        code = str(error) if str(error).startswith('followup:') else 'followup:delivery_evidence_unavailable'
        return {'status': 'unavailable', 'code': code, 'error': type(error).__name__, 'detail': str(error)}


def fixed_inputs(helper, out):
    """Check existing independent confirmation; never invoke a confirmer."""
    from uroboros.harness import premises

    result = {}
    for task in TASKS:
        base = PILOT / 'controlled' / task
        frozen, confirmed = base / 'frozen.contract.json', base / 'confirmation/confirmed.contract.json'
        receipt = read(base / 'confirmation/confirmation.json')
        if digest(frozen) != FIXED[task] or frozen.read_bytes() != confirmed.read_bytes() or receipt['status'] != 'confirmed' or receipt['contract_sha256'] != FIXED[task] or receipt['contract'] != str(confirmed):
            raise ValueError('followup:fixed_confirmation_changed:' + task)
        unit = read(frozen)
        if helper.contract.contract_verdict(unit) != 'ok':
            raise ValueError('followup:fixed_contract_invalid:' + task)
        functions = {}
        for name, kind, node, _ in helper.contract.elements(unit):
            if kind != 'function':
                continue
            standing = premises.state(unit, name)
            identity = node['premises']['confirmation']['confirmer']
            rows = [r for r in receipt['confirmations'] if r['function'] == name]
            if standing != 'known' or len(rows) != 1 or rows[0]['identity'] != identity or rows[0]['decision']['decision'] != 'confirm':
                raise ValueError('followup:fixed_premises_unready:' + name)
            functions[name] = {'state': standing, 'identity': identity}
        destination = out / 'inputs' / (task + '.json')
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(frozen.read_bytes())
        result[task] = {'source': str(frozen), 'confirmed': str(confirmed), 'copy': str(destination),
                        'sha256': FIXED[task], 'functions': functions,
                        'confirmation': str(base / 'confirmation/confirmation.json'),
                        'confirmation_sha256': digest(base / 'confirmation/confirmation.json')}
    return result


def snapshot(helper, inputs):
    model = helper.model_snapshot()
    with urllib.request.urlopen(model['endpoint'] + '/api/version', timeout=10) as response:
        server = json.load(response)
    if not isinstance(server.get('version'), str) or not server['version']:
        raise ValueError('followup:server_version_unavailable')
    files = {str(path): digest(path) for path in (Path(__file__), Path(__file__).with_name('PLAN.md'),
             PACKAGE / 'manifest.json', helper.CLI)}
    for task, record in inputs.items():
        for field in ('source', 'confirmed', 'copy', 'confirmation'):
            files[record[field]] = digest(record[field])
        for name in (task + '.py', 'acceptance_common.py'):
            path = PACKAGE / 'preparation/acceptance' / name
            files[str(path)] = digest(path)
    env = {name: hashlib.sha256(value.encode()).hexdigest() for name, value in sorted(helper.environment().items())}
    return {'implementation': helper.source_snapshot(), 'runtime': helper.runtime_snapshot(),
            'model': model, 'server': server, 'files': files, 'environment_value_sha256': env}


def drift(before, after):
    fields = ('implementation', 'runtime', 'files', 'environment_value_sha256', 'server')
    changed = [name for name in fields if key(before[name]) != key(after[name])]
    model_fields = ('profile_key', 'profile', 'api', 'endpoint', 'digest')
    changed.extend('model.' + name for name in model_fields if key(before['model'][name]) != key(after['model'][name]))
    return changed


def observations(helper, project):
    """Preserve measured per-attempt learning and candidate evidence, not proxies."""
    result = {'attempts': [], 'identities': {}, 'unreadable': []}
    for attempt in sorted(project.glob('attempt_*')):
        try:
            metrics = helper.line_metrics(attempt)
            metrics['bridge_candidates'] = []
            for path in sorted(attempt.rglob('candidate.json')):
                candidate = read(path)
                metrics['bridge_candidates'].append({'file': str(path), 'status': candidate.get('status'),
                    'disposition': candidate.get('disposition'), 'learning': candidate.get('learning'),
                    'residuals': candidate.get('residuals')})
            result['attempts'].append({'directory': str(attempt), 'metrics': metrics})
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
            result['unreadable'].append({'file': str(attempt), 'error': type(error).__name__, 'detail': str(error)})
    def visit(value, filename):
        if isinstance(value, dict):
            if value.get('kind') == 'model' and isinstance(value.get('call'), str) and isinstance(value.get('model'), str):
                item = result['identities'].setdefault(value['call'], {'identity': value, 'files': []})
                if filename not in item['files']:
                    item['files'].append(filename)
            for child in value.values():
                visit(child, filename)
        elif isinstance(value, list):
            for child in value:
                visit(child, filename)
    for path in sorted(project.rglob('*')):
        if not path.is_file() or path.suffix not in ('.json', '.jsonl'):
            continue
        try:
            values = [read(path)] if path.suffix == '.json' else [json.loads(row) for row in path.read_text().splitlines() if row]
            for value in values:
                visit(value, str(path))
        except (OSError, ValueError, RecursionError) as error:
            result['unreadable'].append({'file': str(path), 'error': type(error).__name__})
    result['identity_scope'] = 'Product identities and occurrence locations; duplicated saved evidence is not another model call. Wire is the generation census.'
    return result


def wire_summary(logs):
    paths = sorted((logs / 'wire').glob('call_*.json'))
    calls = [read(path) for path in paths]
    fields = {'prompt_tokens': 'prompt_eval_count', 'output_tokens': 'eval_count',
              'eval_ns': 'eval_duration', 'total_ns': 'total_duration', 'load_ns': 'load_duration'}
    counters = {}
    for name, raw_key in fields.items():
        valid = [c.get('raw_response', {}).get(raw_key) for c in calls
                 if type(c.get('raw_response', {}).get(raw_key)) in (int, float)]
        counters[name] = {'status': 'no_calls' if not calls else 'measured' if len(valid) == len(calls) else 'partial' if valid else 'unmeasured',
                          'sum': sum(valid) if valid else None, 'measured_calls': len(valid), 'missing_calls': len(calls)-len(valid)}
    return {'calls': len(calls), 'by_status': dict(Counter(c.get('status', 'missing') for c in calls)),
            'counters': counters, 'files': [str(p) for p in paths]}


def accept(helper, task, selected, folder):
    if selected['status'] != 'selected':
        return {'status': 'unavailable', 'code': selected['code']}
    script = PACKAGE / 'preparation/acceptance' / (task + '.py')
    receipt_path = folder / 'receipt.json'
    run = process(helper, 'followup-accept-' + task, [helper.PYTHON, '-B', script, selected['module'], '--receipt', receipt_path], folder / 'process', timeout=120)
    try:
        receipt = read(receipt_path)
        if run['status'] != 'exited' or run['exit_code'] not in (0, 1):
            raise ValueError('followup:acceptance_execution_unavailable')
        if receipt.get('sandbox') != 'sandboxed' or receipt.get('outcome') not in ('passed', 'failed'):
            raise ValueError('followup:acceptance_unmeasured')
        if (receipt.get('source') != selected['module'] or receipt.get('source_sha256') != selected['module_sha256']
                or digest(selected['module']) != selected['module_sha256']):
            raise ValueError('followup:acceptance_source_changed')
        if (receipt.get('script') != str(script) or receipt.get('script_sha256') != digest(script)
                or receipt.get('driver_sha256') != digest(script.with_name('acceptance_common.py'))
                or receipt.get('worker', {}).get('returncode') != 0
                or run['exit_code'] != (0 if receipt['outcome'] == 'passed' else 1)):
            raise ValueError('followup:acceptance_receipt_mismatch')
        return {'status': receipt['outcome'], 'process': run, 'receipt': receipt, 'file': str(receipt_path)}
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        return {'status': 'unavailable', 'code': str(error) if str(error).startswith('followup:') else 'followup:acceptance_receipt_unavailable', 'process': run, 'detail': str(error)}


def preflight(helper, out):
    for name, argv in [('root', [helper.CLI, '--help']), ('project', [helper.CLI, '--model', MODEL, 'project', '--help'])]:
        run = process(helper, 'followup-help-' + name, argv, out / 'preflight' / name, timeout=30)
        if run['status'] != 'exited' or run['exit_code'] != 0 or wire_summary(out / 'preflight' / name)['calls']:
            raise ValueError('followup:cli_unavailable:' + name)
    help_text = (out / 'preflight/project/stdout.txt').read_text()
    required = ('--design-budget', '--ceiling', '--inquiry-budget', '--learning-budget', '--repair-render', '--taste', '--out')
    if any(option not in help_text for option in required):
        raise ValueError('followup:cli_options_unavailable')
    if helper.MODEL != MODEL or MODEL not in helper.contract.MODELS:
        raise ValueError('followup:profile_unavailable')
    from uroboros.harness import detective

    sandbox = detective.sandbox_state()
    save(out / 'preflight/sandbox.json', {'status': sandbox})
    if sandbox != 'sandboxed':
        raise ValueError('followup:acceptance_sandbox_unavailable')


def run(out):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    report = {'format': 'uroboros.local4b-followup/1', 'status': 'preflight', 'runs': [],
              'order': ORDER, 'model': MODEL, 'plan_sha256': digest(Path(__file__).with_name('PLAN.md'))}
    try:
        helper = instrument()
        preflight(helper, out)
        inputs = fixed_inputs(helper, out)
        save(out / 'inputs.json', inputs)
        initial = snapshot(helper, inputs)
        save(out / 'basis.json', initial)
        historical = read(PILOT / 'model.json')
        save(out / 'model-comparison.json', {'historical': historical, 'current': initial['model'],
             'same_digest': historical['digest'] == initial['model']['digest'],
             'same_profile': key(historical['profile']) == key(initial['model']['profile'])})
        for repository in (ROOT, ROOT.parent / 'Detective', ROOT.parent / 'Wesker'):
            for action, args in [('head', ['rev-parse', 'HEAD']), ('status', ['status', '--short'])]:
                process(helper, 'followup-git-' + repository.name + '-' + action,
                        ['git', '-C', repository, *args], out / 'preflight/git' / repository.name / action, timeout=30)
        report['status'] = 'running'
        save(out / 'followup.json', report)
        for index, (task, budget) in enumerate(ORDER):
            arm = out / f'{index:02d}-{task}-inquiry-{budget}'
            before = snapshot(helper, inputs)
            save(arm / 'basis.before.json', before)
            changed = drift(initial, before)
            if changed:
                raise ValueError('followup:basis_drift:' + ','.join(changed))
            project = arm / 'project'
            options = {**OPTIONS, 'inquiry_budget': budget}
            argv = [helper.CLI, '--model', MODEL, 'project', inputs[task]['copy'], '--out', project,
                    '--design-budget', '2', '--ceiling', '2', '--inquiry-budget', str(budget),
                    '--learning-budget', '0', '--repair-render', 'record', '--taste']
            execution = process(helper, f'followup-{task}-{budget}', argv, arm / 'process')
            selection = selected_delivery(project, inputs[task]['sha256'], options, helper.contract.contract_verdict) if execution['status'] == 'exited' and execution['exit_code'] == 0 else {'status': 'unavailable', 'code': 'followup:project_not_successful'}
            entry = {'task': task, 'inquiry_budget': budget, 'options': options, 'process': execution,
                     'selection': selection, 'wire': wire_summary(arm / 'process'), 'observations': observations(helper, project)}
            entry['acceptance'] = accept(helper, task, selection, arm / 'acceptance')
            after = snapshot(helper, inputs)
            save(arm / 'basis.after.json', after)
            entry['drift'] = drift(initial, after)
            save(arm / 'result.json', entry)
            report['runs'].append(entry)
            save(out / 'followup.json', report)
            if entry['drift']:
                raise ValueError('followup:basis_drift:' + ','.join(entry['drift']))
        report['status'] = 'completed'
    except BaseException as error:
        status = ('interrupted' if isinstance(error, (KeyboardInterrupt, SystemExit)) else
                  'drifted' if str(error).startswith('followup:basis_drift:') else 'refused')
        report.update(status=status,
                      code=str(error) if str(error).startswith('followup:') else 'followup:unavailable',
                      error=type(error).__name__, detail=str(error))
    save(out / 'followup.json', report)
    print(json.dumps({'status': report['status'], 'code': report.get('code'), 'runs': len(report['runs']), 'receipt': str(out / 'followup.json')}))
    return 0 if report['status'] == 'completed' else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    return run(args.out)


if __name__ == '__main__':
    raise SystemExit(main())
