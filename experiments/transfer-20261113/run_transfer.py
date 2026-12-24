"""Sequential, preparation-only-until-run transfer comparison with fixed intent.

Frozen interfaces: ``plan(manifest: Path, expected_head: str) -> dict`` records
fixture hashes, exact options and counterbalanced cell order without model calls.
``run(plan_file: Path, out: Path, *, clearance: Path) -> dict`` requires a fresh
output, the expected landed HEAD, unchanged production and a root-authored passed
zero-model replay receipt. Clearance contains ``production_files``, three pinned
native backend ``runtime_files`` (absolute paths), and four
``artifacts`` (corpus, baseline, revised, native), each with path and sha256.
Required ``engine_basis`` is the final gate's mapping with exactly Detective and
Wesker records: ``{origin: absolute package __init__.py, head: 40hex,
files: {repository-relative package Python/configuration path: sha256}}``.
Preflight and every stage snapshot resolve the actual imports in the configured
engine interpreter/PYTHONPATH, then compare origin, HEAD and the complete package
``*.py`` plus existing ``pyproject.toml``/``uv.lock`` inventory. Missing, malformed,
unavailable and changed engine bases refuse by name before model metadata or cell
work; additions and removals are changes. These full engine records also remain
in the ordinary before/after drift evidence alongside the original runtime data.

All thirteen proposed forms receive separate actual local confirmation. Five
donor runs precede six recipients in task-major counterbalanced empty/relevant/sham
order. Confirmation refusal or donor failure is retained; independent cells can
continue. Every model call is serialized and observed by the original campaign's
capture_wire context while the installed CLI runs unchanged. Source, runtime,
model/server and environment identities are compared before and after every cell.

Seeds use only actual parseable writer replies or compiler-bridge proposals from
donor artifacts, including failed donors. Fixed declared training inputs are
freshly observed and retained only after exact current-premise judgments. Relevant
and unrelated ledgers are deterministically matched to the smaller available rule
count, with shortage and mapped input exposure reported. Before any recipient
generation, all three families must have three distinct rules in both nonempty
arms and three mapped calls per confirmed recipient. The pure donor_readiness
instrument decides applicability, never behavior; missing exposure refuses the
comparison. Frozen seed hashes are verified before this decision and each copy.
Each cell receives its own frozen seed bytes; no recipient or prior arm result
changes another seed.

Independent acceptance is inaccessible to confirmation, writing and seed workers.
It runs only after a hash-checked, attempt-owned project selection with checked or
admitted standing. Outcomes and missing counters remain named. Wire/context byte
exposure, writer/all-call tokens, actual candidate eliminations and inquiry facts
are separate measurements; this runner makes no causal or capability claim.
Elimination identity is ``(contract_digest, function, candidate_key)``; records
missing any component remain explicitly unmeasured and never share a null identity.

``TEMPERATURE`` declares this experiment's fixed decode temperature. Only the
``_cli`` and ``_confirm`` worker entries activate ``model.temperature_policy``;
the common request builder applies it after profile/cassette option precedence
and before serialization. Wire capture records that final payload and the existing
temperature-violation checks remain active. Planning, seed workers and ordinary
Uroboros invocations do not acquire an implicit temperature override.
"""

from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import importlib.util
import json
import os
import runpy
import signal
import subprocess
import sys
import time
import urllib.request
import uuid
from collections import Counter
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = Path(__file__).resolve().parent
SCRIPT = Path(__file__).resolve()
MODEL = 'qwen3.5-4b'
TEMPERATURE = 0
OPTIONS = {'ceiling': 2, 'inquiry_budget': 2, 'learning_budget': 0,
           'taste': True, 'repair_render': 'record'}
ORDER = (('empty', 'relevant', 'sham'), ('relevant', 'sham', 'empty'),
         ('sham', 'empty', 'relevant'))
LIMIT = 15 * 60
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from uroboros.harness import (
    confirmation,
    contract,
    detective,
    learning,
    local_calls,
    premises,
    repair,
)
from uroboros.harness import model as model_wire
from uroboros.harness.build import REVIEW_FORM


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.writing')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    temporary.replace(path)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def key(value):
    return repair.candidate_key(value)


def _module(name, path):
    original = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ValueError('transfer:instrument_unavailable')
        result = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(result)
        return result
    finally:
        sys.path[:] = original


@lru_cache(maxsize=1)
def instruments():
    original = ROOT / 'experiments/fresh-campaign-20261113'
    return (_module('_transfer_original', original / 'run_campaign.py'),
            _module('_transfer_delivery', original / 'followup/run_followup.py'),
            _module('_transfer_environment', PACKAGE / 'environment_policy.py'))


def local(folder, relative):
    path = Path(relative)
    root = Path(folder).resolve()
    if path.is_absolute() or any(part in ('.', '..') for part in path.parts):
        raise ValueError('transfer:path_invalid')
    candidate = root / path
    if not candidate.is_file() or not candidate.resolve().is_relative_to(root):
        raise ValueError('transfer:path_missing_or_foreign')
    if any(part.is_symlink() for part in [candidate, *candidate.parents] if part.is_relative_to(root)):
        raise ValueError('transfer:path_symlink')
    return candidate


def fixtures(manifest):
    manifest = Path(manifest).resolve()
    data = read(manifest)
    if data.get('format') != 'uroboros.transfer-fixtures/1':
        raise ValueError('transfer:manifest_invalid')
    files = {str(manifest): digest(manifest)}
    records = [record for task in data['tasks'].values() for record in task['files'].values()]
    records += [data['training_points'], *data['acceptance'].values()]
    for record in records:
        path = local(manifest.parent, record['path'])
        if digest(path) != record['sha256']:
            raise ValueError('transfer:fixture_changed')
        files[str(path)] = record['sha256']
    return data, files


def plan(manifest: Path, expected_head: str) -> dict:
    """Freeze declarations and order only; do not query a server or invoke a model."""
    if not isinstance(expected_head, str) or len(expected_head) != 40 or any(char not in '0123456789abcdef' for char in expected_head):
        raise ValueError('transfer:head_invalid')
    manifest = Path(manifest).resolve()
    data, files = fixtures(manifest)
    recipients = [(family, task) for family, group in data['families'].items() for task in group['recipients']]
    if len(recipients) != 6 or len(data['tasks']) != 13:
        raise ValueError('transfer:task_count_changed')
    donors = list(dict.fromkeys([group['donor'] for group in data['families'].values()] +
                                [group['sham_donor'] for group in data['families'].values()]))
    cells = [{'index': index * 3 + offset, 'family': family, 'task': task, 'arm': arm}
             for index, (family, task) in enumerate(recipients) for offset, arm in enumerate(ORDER[index % 3])]
    for path in [*PACKAGE.glob('*.py'), ROOT / 'experiments/fresh-campaign-20261113/run_campaign.py',
                 ROOT / 'experiments/fresh-campaign-20261113/followup/run_followup.py']:
        files[str(path.resolve())] = digest(path)
    return {'format': 'uroboros.transfer-plan/1', 'status': 'prepared', 'model_calls': 0,
            'manifest': str(manifest), 'expected_head': expected_head, 'files': files,
            'model': MODEL, 'temperature': TEMPERATURE,
            'temperature_policy': {'scope': ['_cli', '_confirm'], 'boundary': 'model.request_payload',
                                   'precedence': 'after cassette/profile merge'},
            'design_budget': 2, 'options': dict(OPTIONS),
            'confirmations': list(data['tasks']), 'donors': donors, 'cells': cells,
            'inverse_probes': list(data['inverse_probes']),
            'seed_policy': 'first resolved actual candidate per declared point; three distinct applicable rules per nonempty arm required; no inter-arm learning',
            'environment_policy': instruments()[2].POLICY}


def _verify_plan(planned):
    if planned.get('format') != 'uroboros.transfer-plan/1':
        raise ValueError('transfer:plan_invalid')
    current = plan(Path(planned['manifest']), planned['expected_head'])
    if key(current) != key(planned):
        raise ValueError('transfer:plan_changed')


def _hex(value, length):
    return type(value) is str and len(value) == length and all(char in '0123456789abcdef' for char in value)


def _declared_engines(value):
    """Validate the gate's complete engine record before reading any supplied paths."""
    if value is None:
        raise ValueError('transfer:clearance_engine_basis_missing')
    if not isinstance(value, dict) or set(value) != {'Detective', 'Wesker'}:
        raise ValueError('transfer:clearance_engine_basis_invalid')
    for name, record in value.items():
        if not isinstance(record, dict) or set(record) != {'origin', 'head', 'files'}:
            raise ValueError('transfer:clearance_engine_basis_invalid')
        origin, files = record['origin'], record['files']
        if (type(origin) is not str or not Path(origin).is_absolute() or Path(origin).name != '__init__.py'
                or Path(origin).parent.name != name or not _hex(record['head'], 40)
                or not isinstance(files, dict) or not files or name + '/__init__.py' not in files):
            raise ValueError('transfer:clearance_engine_basis_invalid')
        for filename, expected in files.items():
            if type(filename) is not str or not _hex(expected, 64):
                raise ValueError('transfer:clearance_engine_basis_invalid')
            path = Path(filename)
            if (path.is_absolute() or '..' in path.parts or str(path) != filename
                    or not (filename in {'pyproject.toml', 'uv.lock'} or
                            len(path.parts) > 1 and path.parts[0] == name and path.suffix == '.py')):
                raise ValueError('transfer:clearance_engine_basis_invalid')
    return copy.deepcopy(value)


def _engine_origins():
    """Resolve imports with the same interpreter and PYTHONPATH as Detective commands."""
    try:
        resolved = detective.engine()
        if (resolved.get('state') != 'ok' or not isinstance(resolved.get('python'), str)
                or not isinstance(resolved.get('pythonpath'), str)):
            raise ValueError('transfer:engine_basis_unavailable')
        program = ('import importlib.util, json\n'
                   'print(json.dumps({name: importlib.util.find_spec(name).origin '
                   'for name in ("Detective", "Wesker")}))')
        result = subprocess.run([resolved['python'], '-B', '-c', program], cwd=ROOT,
                                env={**os.environ, 'PYTHONPATH': resolved['pythonpath'], 'PYTHONDONTWRITEBYTECODE': '1'},
                                text=True, capture_output=True, check=False, timeout=10)
        origins = json.loads(result.stdout) if result.returncode == 0 else None
        if not isinstance(origins, dict) or set(origins) != {'Detective', 'Wesker'}:
            raise ValueError('transfer:engine_basis_unavailable')
        for name, origin in origins.items():
            if (type(origin) is not str or not Path(origin).is_absolute() or not Path(origin).is_file()
                    or Path(origin).name != '__init__.py' or Path(origin).parent.name != name):
                raise ValueError('transfer:engine_basis_unavailable')
        return {name: Path(origin).resolve() for name, origin in origins.items()}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError) as error:
        raise ValueError('transfer:engine_basis_unavailable') from error


def _current_engines():
    """Hash the complete resolved package inventory, including additions and removals."""
    records = {}
    try:
        for name, origin in _engine_origins().items():
            repository = origin.parent.parent
            result = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=repository,
                                    text=True, capture_output=True, check=False, timeout=10)
            head = result.stdout.strip()
            if result.returncode or not _hex(head, 40):
                raise ValueError('transfer:engine_basis_unavailable')
            paths = [path for path in origin.parent.rglob('*.py') if path.is_file()]
            paths += [repository / filename for filename in ('pyproject.toml', 'uv.lock')
                      if (repository / filename).is_file()]
            records[name] = {'origin': str(origin), 'head': head,
                             'files': {path.relative_to(repository).as_posix(): digest(path) for path in sorted(paths)}}
        return records
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError) as error:
        raise ValueError('transfer:engine_basis_unavailable') from error


def _verify_engines(expected):
    """Require the current configured engines to equal the gate/replay engine basis."""
    expected = _declared_engines(expected)
    current = _current_engines()
    for name in ('Detective', 'Wesker'):
        for field, code in (('origin', 'origin'), ('head', 'head'), ('files', 'sources')):
            if current[name][field] != expected[name][field]:
                raise ValueError('transfer:engine_' + code + '_changed')
    return current


def _clearance(planned, clearance):
    """Check the parent's concrete replay receipt, never infer clearance from age."""
    path = Path(clearance).resolve()
    receipt = read(path)
    if not isinstance(receipt, dict) or receipt.get('status') != 'passed' or type(receipt.get('model_calls')) is not int or receipt['model_calls'] != 0:
        raise ValueError('transfer:clearance_unpassed')
    engine_basis = _verify_engines(receipt.get('engine_basis'))
    if set(receipt.get('artifacts', {})) != {'corpus', 'baseline', 'revised', 'native'}:
        raise ValueError('transfer:clearance_artifacts_invalid')
    for record in receipt['artifacts'].values():
        artifact = Path(record['path'])
        artifact = artifact if artifact.is_absolute() else path.parent / artifact
        if digest(artifact) != record['sha256']:
            raise ValueError('transfer:clearance_artifact_changed')
    files = receipt.get('production_files')
    if not isinstance(files, dict) or not files:
        raise ValueError('transfer:clearance_production_missing')
    for relative, expected in files.items():
        if digest(local(ROOT, relative)) != expected:
            raise ValueError('transfer:production_changed')
    runtime_files = receipt.get('runtime_files')
    if not isinstance(runtime_files, dict) or len(runtime_files) != 3:
        raise ValueError('transfer:runtime_files_missing')
    for filename, expected in runtime_files.items():
        if not Path(filename).is_absolute() or digest(filename) != expected:
            raise ValueError('transfer:runtime_file_changed')
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True, capture_output=True, check=True).stdout.strip()
    if head != planned['expected_head']:
        raise ValueError('transfer:head_changed')
    for command in (['git', 'diff', '--name-only', 'HEAD', '--', *files],
                    ['git', 'ls-files', '--others', '--exclude-standard', '--', *files]):
        if subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=True).stdout:
            raise ValueError('transfer:production_not_clean')
    return {'path': str(path), 'sha256': digest(path), 'receipt': receipt, 'runtime_files': dict(runtime_files),
            'engine_basis': engine_basis}


def snapshot(planned):
    current_engines = _verify_engines(planned.get('engine_basis'))
    helper, _, environment_policy = instruments()
    model = helper.model_snapshot()
    temperature = model['profile'].get('options', {}).get('temperature')
    if type(temperature) not in (int, float) or temperature != TEMPERATURE:
        raise ValueError('transfer:temperature_not_zero')
    with urllib.request.urlopen(model['endpoint'] + '/api/version', timeout=10) as response:
        server = json.load(response)
    if not isinstance(server.get('version'), str):
        raise ValueError('transfer:server_version_missing')  # noqa: TRY004 -- named instrument refusal
    runtime = helper.runtime_snapshot()
    engines = {name: {**record, 'repository': str(Path(record['origin']).parent.parent)}
               for name, record in current_engines.items()}
    files = {**planned['files'], **planned.get('runtime_files', {})}
    return {'implementation': helper.source_snapshot(), 'runtime': runtime, 'engines': engines,
            'model': model, 'server': server, 'files': {path: digest(path) for path in files},
            'environment': environment_policy.fingerprint(dict(os.environ))}


def drift(before, after):
    result = instruments()[2].compare(before['environment'], after['environment'])
    changed = [name for name in ('implementation', 'runtime', 'engines', 'server', 'files') if key(before[name]) != key(after[name])]
    changed += ['model.' + name for name in ('profile_key', 'profile', 'api', 'endpoint', 'digest')
                if key(before['model'][name]) != key(after['model'][name])]
    if result['status'] == 'drifted':
        changed.append('environment')
    return {'status': 'drifted' if changed else 'matched', 'changed': changed, 'environment': result}


def process(label, argv, logs, *, timeout=LIMIT):
    """Serialize one owned child; record raw streams and cleanup on every ending."""
    helper, _, _ = instruments()
    logs = Path(logs)
    logs.mkdir(parents=True)
    requested = list(map(str, argv))
    executed = requested
    if requested[0] == str(helper.CLI):
        executed = [str(helper.PYTHON), '-B', str(SCRIPT), '_cli', '--wire-dir', str(logs / 'wire'), '--', *requested[1:]]
    command = [str(helper.OWNED), '--label', label, '--', *executed]
    record = {'status': 'starting', 'identity': uuid.uuid4().hex, 'requested_command': requested,
              'command': command, 'started': helper.now(), 'timeout_seconds': timeout,
              'stdout': str(logs / 'stdout.txt'), 'stderr': str(logs / 'stderr.txt'), 'cleanup': []}
    save(logs / 'process.json', record)
    child = None
    start = time.monotonic()
    try:
        with (logs / 'stdout.txt').open('w') as stdout, (logs / 'stderr.txt').open('w') as stderr:
            child = subprocess.Popen(command, cwd=ROOT, env=helper.environment(), stdout=stdout, stderr=stderr, start_new_session=True)
            try:
                record.update(status='exited', exit_code=child.wait(timeout=timeout))
            except subprocess.TimeoutExpired:
                record['status'] = 'timeout'
    except BaseException as error:
        record.update(status='interrupted', error=type(error).__name__, detail=str(error))
        raise
    finally:
        if child is not None and child.poll() is None:
            child.terminate()
            record['cleanup'].append('owned_run_terminate')
            try:
                child.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                record['cleanup'].append('process_group_kill')
                child.wait(timeout=15)
        record.update(exit_code=child.returncode if child else None, finished=helper.now(), wall_seconds=time.monotonic() - start)
        save(logs / 'process.json', record)
    return record


def _confirm(input_file, out):
    """One real independent call; the worker's only intent input is this frozen file."""
    supplied = read(input_file)
    unit = supplied['contract']
    task = supplied['task']
    compiled = premises.compile_premises(unit, task)
    out = Path(out)
    if (out / 'confirmation.json').exists():
        raise ValueError('transfer:confirmation_exists')
    out.mkdir(parents=True, exist_ok=True)
    if isinstance(compiled, str):
        save(out / 'confirmation.json', {'status': 'refused', 'code': compiled})
        return 1
    node = contract._find(unit, task)[0]
    frame = {'functions': [{'name': task, 'inputs': node['premises']['inputs']}]}
    sheet = confirmation.request({'prose': supplied['brief']}, frame, task, premises.restatement(compiled))
    pending = {'status': 'started', 'attempt_identity': uuid.uuid4().hex, 'task': task,
               'request': sheet, 'form': REVIEW_FORM, 'input_sha256': digest(input_file)}
    save(out / 'confirmation.json', pending)
    try:
        call = local_calls.ask(MODEL, json.dumps(sheet, ensure_ascii=False), REVIEW_FORM, 'transfer-confirm-' + task)
    except Exception as error:  # noqa: BLE001 -- retain transport/provider faults without retry
        call = {'outcome': 'fault', 'error': type(error).__name__, 'detail': str(error)}
        if isinstance(error, ValueError) and str(error) in ('model:temperature_policy_invalid', 'model:temperature_policy_mismatch'):
            call.update(outcome='refused', code=str(error))
    pending.update(status='refused', call=call)
    if call.get('code') in ('model:temperature_policy_invalid', 'model:temperature_policy_mismatch'):
        pending['code'] = call['code']
    choice = call.get('value')
    if call.get('outcome') == 'admitted' and isinstance(choice, dict) and choice.get('decision') == 'confirm':
        identity = call.get('identity')
        if isinstance(identity, dict) and identity.get('kind') == 'model' and contract._identity_ok(identity):
            status, revised = premises.confirm(unit, task, 'independent local comparison with fixed transfer brief', identity)
            pending['confirmation_status'] = status
            if status == 'confirmed':
                save(out / 'confirmed.contract.json', revised)
                pending.update(status='confirmed', contract=str(out / 'confirmed.contract.json'), contract_sha256=digest(out / 'confirmed.contract.json'))
    save(out / 'confirmation.json', pending)
    return 0 if pending['status'] == 'confirmed' else 1


def candidates(project, task, frozen):
    """Read actual donor replies only, rechecking their own source contracts."""
    found, refusals, seen = [], [], set()
    paths = sorted(Path(project).glob('attempt_*/round_*/calls.jsonl'))
    rows = []
    for path in paths:
        for index, text in enumerate(path.read_text().splitlines()):
            try:
                row = json.loads(text)
                if row.get('qualname') == task:
                    rows.append((path, index, 'writer', read(path.parent / 'contract.json'), row.get('reply')))
            except (OSError, ValueError, TypeError, AttributeError) as error:
                refusals.append({'file': str(path), 'index': index, 'code': 'transfer:writer_record_unavailable', 'error': type(error).__name__})
    for path in sorted(Path(project).glob('attempt_*/inquiry_*/candidate.json')):
        try:
            candidate = read(path)
            if candidate.get('status') == 'proposed' and candidate.get('provenance', {}).get('function') == task:
                rows.append((path, 0, 'compiler_bridge', candidate.get('contract'), candidate.get('reply')))
        except (OSError, ValueError, TypeError, AttributeError) as error:
            refusals.append({'file': str(path), 'code': 'transfer:bridge_record_unavailable', 'error': type(error).__name__})
    # execute_line increments count after round_N, then writes inquiry_(N+1)
    # before round_(N+1). Keep that recorded order across construction attempts.
    rows.sort(key=lambda row: (int(row[0].parent.parent.name.split('_')[-1]),
                               int(row[0].parent.name.split('_')[-1]), row[2] == 'writer', row[1]))
    original = contract._find(frozen, task)[0]
    for path, index, kind, unit, raw in rows:
        origin = {'file': str(path), 'sha256': digest(path), 'index': index, 'kind': kind}
        try:
            reply = json.loads(raw) if isinstance(raw, str) else raw
            identity = key(reply)
            current = contract._find(unit, task)[0]
            if key(current['premises']) != key(original['premises']) or key(current.get('domain')) != key(original.get('domain')):
                raise ValueError('transfer:donor_authority_changed')
            status, reopened, _ = contract.reissue(unit, task)
            if status not in ('reissued', 'unwritten'):
                raise ValueError(status)
            status, _ = contract.fill(reopened, task, reply)
            if status != 'filled':
                raise ValueError(status)
            combined = key({'contract': reopened, 'reply': reply})
            if combined not in seen:
                found.append({'reply': reply, 'candidate_key': identity, 'contract': reopened, 'origin': origin})
                seen.add(combined)
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
            refusals.append({**origin, 'code': str(error), 'error': type(error).__name__})
    return {'candidates': found, 'refusals': refusals}


def seed(frozen, donor_project, task, points, out):
    """Observe declared points with actual donor code; no reference or acceptance input."""
    collected = candidates(donor_project, task, frozen)
    memory, events = learning.empty(), []
    for literal in points:
        ast.literal_eval(literal)
        call = task + '(' + literal + ')'
        for candidate in collected['candidates']:
            observed = learning.observe(candidate['contract'], task, candidate['reply'], call)
            event = {'call': call, 'candidate_key': candidate['candidate_key'], 'origin': candidate['origin'], 'observation': observed}
            if observed.get('status') == 'observed':
                origin = {'kind': 'declared_transfer_training', 'candidate': candidate['origin'],
                          'input_literal': literal, 'source': observed['representation']['rendered_source'],
                          'representation': observed['representation']}
                retained = learning.retain(memory, candidate['contract'], task, observed['record'], origin=origin)
                event['retention'] = {k: v for k, v in retained.items() if k != 'memory'}
                if retained['status'] == 'retained':
                    memory = retained['memory']
                    events.append(event)
                    break
            events.append(event)
    result = {'status': 'ready' if memory['rules'] else 'not_exposed', 'memory': memory,
              'events': events, 'candidate_count': len(collected['candidates']), 'candidate_refusals': collected['refusals'],
              'declared_points': list(points)}
    save(Path(out) / 'seed.json', result)
    save(Path(out) / 'memory.json', memory)
    return result


@contextmanager
def capture_learning(folder):
    """Observe existing checks without executing the observer or decider again."""
    folder = Path(folder)
    folder.mkdir(parents=True)
    original = learning.check
    count = 0

    def observed(memory: object, unit: dict, qualname: str, reply: object, *, cache: object = None) -> dict:
        nonlocal count
        path = folder / f'check_{count:04d}.json'
        count += 1
        record: dict
        try:
            record = {'status': 'started', 'function': qualname, 'candidate': copy.deepcopy(reply),
                      'contract_digest': contract.contract_digest(unit),
                      'rules': [row.get('id') for row in memory.get('rules', [])] if isinstance(memory, dict) else None}
            key(record)
        except Exception as error:  # noqa: BLE001 -- observational capture cannot replace the original decision
            record = {'status': 'started', 'request_capture': 'unavailable', 'capture_error': type(error).__name__}
        save(path, record)
        try:
            result = original(memory, unit, qualname, reply, cache=cache)
            try:
                copied = copy.deepcopy(result)
                key(copied)
                record['result'] = copied
            except Exception as error:  # noqa: BLE001 -- preserve the original return object
                record.update(result_capture='unavailable', capture_error=type(error).__name__)
            record['status'] = 'returned'
            return result
        except BaseException as error:
            record.update(status='fault', error=type(error).__name__, detail=str(error))
            raise
        finally:
            save(path, record)

    with patch.object(learning, 'check', observed):
        try:
            yield
        finally:
            save(folder / 'capture.json', {'status': 'closed', 'checks_started': count,
                                         'scope': 'Original learning.check invocations and unchanged results; no extra observation.'})


def _counter(rows, source):
    values = [row.get('raw_response', {}).get(source) for row in rows]
    measured = [value for value in values if type(value) is int and value >= 0]
    return {'status': 'no_calls' if not rows else 'measured' if len(measured) == len(rows) else 'partial' if measured else 'unmeasured',
            'sum': sum(measured) if measured else None, 'measured_calls': len(measured), 'missing_calls': len(rows) - len(measured)}


def _counters(rows):
    return {name: _counter(rows, raw) for name, raw in
            [('prompt_tokens', 'prompt_eval_count'), ('output_tokens', 'eval_count'),
             ('eval_ns', 'eval_duration'), ('total_ns', 'total_duration'), ('load_ns', 'load_duration')]}


def wire_metrics(folder, mapped_calls=()):
    """Count actual captured generations; absent raw counters never become zeros."""
    records = []
    for path in sorted(Path(folder).glob('call_*.json')):
        row = read(path)
        request = row.get('request', {})
        contexts = []
        for message in request.get('messages', []):
            content = message.get('content')
            if isinstance(content, str):
                try:
                    parsed = json.loads(content)
                    if isinstance(parsed, dict) and isinstance(parsed.get('learning'), dict):
                        contexts.append(parsed['learning'])
                except ValueError:
                    pass
        calls = [item['call'] for context in contexts for item in context.get('constraints', [])
                 if isinstance(item, dict) and isinstance(item.get('call'), str)]
        record = {'file': str(path), 'wire_event_id': str(path.resolve()), 'status': row.get('status', 'missing'),
                  'writer': any(c.get('module') == 'uroboros.harness.contract' and c.get('function') == '_sent' for c in row.get('callers', [])),
                  'request_canonical_json_bytes': len(key(request).encode()),
                  'message_content_utf8_bytes': sum(len(m['content'].encode()) for m in request.get('messages', []) if isinstance(m.get('content'), str)),
                  'learning_contexts': contexts, 'learning_context_canonical_json_bytes': sum(len(key(c).encode()) for c in contexts),
                  'explicit_constraint_calls': calls, 'mapped_seed_calls_explicitly_present': sorted(set(calls) & set(mapped_calls)),
                  'temperature': request.get('temperature') if row.get('api') == 'openai' else request.get('options', {}).get('temperature'),
                  'raw_response': row.get('raw_response', {})}
        records.append(record)
    writers = [row for row in records if row['writer']]
    return {'calls': len(records), 'writer_calls': len(writers), 'by_status': dict(Counter(row['status'] for row in records)),
            'all_call_counters': _counters(records), 'writer_counters': _counters(writers),
            'temperature_violations': [row['file'] for row in records if type(row['temperature']) not in (int, float) or row['temperature'] != TEMPERATURE],
            'records': [{k: v for k, v in row.items() if k != 'raw_response'} for row in records],
            'scope': 'Captured requests and explicit learning constraints. Canonical JSON bytes are not HTTP wire-byte counts. Missing structured context is not evidence of no model exposure.'}


def observations(project, check_folder):
    """Preserve inquiry, bridge and fresh-check evidence as separate records."""
    result = {'inquiry': [], 'bridge': [], 'learning_checks': [], 'rule_eliminations': [], 'ledgers': [], 'unreadable': []}
    for path in sorted(Path(project).rglob('inquiry.json')):
        report = read(path)
        episodes = [{name: episode.get(name) for name in ('status', 'selection', 'source_rendering', 'representation', 'experiment', 'observation')}
                    for episode in report.get('episodes', [])]
        result['inquiry'].append({'file': str(path), 'episodes': episodes, 'knowledge': report.get('knowledge'),
                                  'status': report.get('status'), 'residuals': report.get('residuals')})
    for path in sorted(Path(project).rglob('candidate.json')):
        candidate = read(path)
        result['bridge'].append({'file': str(path), **{name: candidate.get(name) for name in ('status', 'disposition', 'learning', 'provenance')}})
    for path in sorted(Path(check_folder).glob('check_*.json')):
        row = read(path)
        result['learning_checks'].append({'file': str(path), **row})
        checked = row.get('result', {})
        witnesses = [point for point in checked.get('checks', []) if point.get('status') == 'contradicts' and point.get('check') == 'checked']
        if checked.get('status') == 'contradicts' and witnesses:
            result['rule_eliminations'].append({'file': str(path), 'function': row.get('function'),
                                                 'contract_digest': row.get('contract_digest'),
                                                 'candidate_key': checked.get('candidate_key'), 'witnesses': witnesses})
    for path in sorted(Path(project).rglob('learning-memory.json')):
        try:
            memory = learning.validate(read(path))
            result['ledgers'].append({'file': str(path), 'status': 'valid', 'rules': len(memory['rules']),
                                      'distinct_points': len({key(rule['point']) for rule in memory['rules']})})
        except (OSError, ValueError, TypeError) as error:
            result['ledgers'].append({'file': str(path), 'status': 'unavailable', 'error': type(error).__name__})
    identities = [(row['contract_digest'], row['function'], row['candidate_key']) for row in result['rule_eliminations']]
    measured = [identity for identity in identities if all(type(part) is str and part for part in identity)]
    missing = len(identities) - len(measured)
    result['distinct_rule_eliminated_candidates'] = len(set(measured))
    result['unmeasured_rule_elimination_identities'] = missing
    result['distinct_rule_eliminated_candidates_status'] = ('partial' if measured else 'unmeasured') if missing else ('measured' if measured else 'no_eliminations')
    result['scope'] = 'Actual learning.check contradictions; identities include the exact contract, function and whole reply. Missing identities are unmeasured.'
    return result


def acceptance(manifest, task, selected, out):
    if selected['status'] != 'selected':
        return {'outcome': 'no_code', 'selection': selected}
    root = Path(manifest).parent
    script = root / 'acceptance/acceptance.py'
    out = Path(out)
    receipt = out / 'receipt.json'
    execution = process('transfer-accept-' + task,
                        [instruments()[0].PYTHON, '-B', script, task, selected['module'], '--receipt', receipt], out / 'process', timeout=90)
    try:
        result = read(receipt)
        if (execution['status'] != 'exited' or execution['exit_code'] not in (0, 1)
                or result.get('sandbox') != 'sandboxed' or result.get('task') != task
                or result.get('source') != selected['module'] or result.get('source_sha256') != selected['module_sha256']
                or digest(selected['module']) != selected['module_sha256']
                or result.get('script_sha256') != digest(script)
                or result.get('cases_source_sha256') != digest(script.with_name('cases.py'))
                or result.get('training_points_sha256') != digest(root / 'training_points.json')):
            raise ValueError('transfer:acceptance_receipt_mismatch')
        if result.get('outcome') not in ('passed', 'failed', 'unresolved'):
            raise ValueError('transfer:acceptance_outcome_invalid')
        if result['outcome'] in ('passed', 'failed') and (result.get('worker', {}).get('returncode') != 0
                                                        or execution['exit_code'] != (0 if result['outcome'] == 'passed' else 1)):
            raise ValueError('transfer:acceptance_worker_unchecked')
        return {'outcome': result['outcome'], 'receipt': result, 'process': execution, 'file': str(receipt)}
    except (OSError, ValueError, TypeError, KeyError) as error:
        return {'outcome': 'unresolved', 'code': 'transfer:acceptance_unavailable', 'detail': str(error), 'process': execution}


def _project(task, confirmed, memory_file, out):
    helper, delivery, _ = instruments()
    out = Path(out)
    project = out / 'project'
    options = {**OPTIONS, 'target': None, 'learning_memory_file': str(Path(memory_file).resolve())}
    command = [helper.CLI, '--model', MODEL, 'project', confirmed, '--out', project,
               '--design-budget', '2', '--ceiling', '2', '--inquiry-budget', '2', '--learning-budget', '0',
               '--learning-memory', memory_file, '--repair-render', 'record', '--taste']
    execution = process('transfer-project-' + task, command, out / 'process')
    selected = delivery.selected_delivery(project.resolve(), digest(confirmed), options, contract.contract_verdict)
    mapped = learning.points(learning.validate(read(memory_file)), read(confirmed), task)
    wire = wire_metrics(out / 'process/wire', mapped)
    measurement = ({'status': 'invalid', 'code': 'transfer:temperature_changed'} if wire['temperature_violations'] else
                   {'status': 'condition_matched', 'code': 'transfer:recorded_condition'} if wire['calls'] else
                   {'status': 'no_calls', 'code': 'transfer:no_generation_observed'})
    return {'process': execution, 'selection': selected, 'project': str(project), 'mapped_seed_calls': mapped,
            'measurement': {**measurement, 'violations': wire['temperature_violations']}, 'wire': wire,
            'observations': observations(project, out / 'process/learning-checks')}


def _stage(planned, baseline, state, out, name, action):
    """Checkpoint each cell; preserve faults without retrying any model calls."""
    entry = {'name': name, 'status': 'started', 'identity': uuid.uuid4().hex}
    state['steps'].append(entry)
    save(out / 'campaign.json', state)
    try:
        before = snapshot(planned)
        save(out / 'environment' / (name + '.before.json'), before)
    except Exception as error:  # noqa: BLE001 -- snapshot failure stops before any cell work
        entry.update(status='fault', phase='before_snapshot', error=type(error).__name__, detail=str(error))
        state.update(status='unavailable', code='transfer:pre_cell_snapshot_unavailable')
        save(out / 'campaign.json', state)
        return None
    compared = drift(baseline, before)
    if compared['status'] != 'matched':
        entry.update(status='drifted', comparison=compared)
        state.update(status='drifted', code='transfer:pre_cell_drift')
        save(out / 'campaign.json', state)
        return None
    try:
        entry.update(status='completed', result=action())
    except Exception as error:  # noqa: BLE001 -- checkpoint any cell fault, then continue independent cells
        entry.update(status='fault', error=type(error).__name__, detail=str(error))
    save(out / 'campaign.json', state)
    try:
        after = snapshot(planned)
        save(out / 'environment' / (name + '.after.json'), after)
    except Exception as error:  # noqa: BLE001 -- retain the result but stop on an unavailable post-cell basis
        entry.update(status='fault', phase='after_snapshot', error=type(error).__name__, detail=str(error))
        state.update(status='unavailable', code='transfer:post_cell_snapshot_unavailable')
        save(out / 'campaign.json', state)
        return None
    compared = drift(baseline, after)
    entry['comparison'] = compared
    if compared['status'] != 'matched':
        state.update(status='drifted', code='transfer:post_cell_drift')
    save(out / 'campaign.json', state)
    return entry.get('result')


def _confirmation_cell(planned, task, out):
    data = read(planned['manifest'])
    root = Path(planned['manifest']).parent
    entry = data['tasks'][task]
    folder = out / 'confirmations' / task
    source = out / 'inputs' / (task + '.json')
    save(source, {'task': task, 'brief': local(root, entry['files']['brief']['path']).read_text(),
                  'contract': read(local(root, entry['files']['contract']['path']))})
    helper = instruments()[0]
    execution = process('transfer-confirm-' + task, [helper.PYTHON, '-B', SCRIPT, '_confirm',
                        '--input', source, '--out', folder, '--wire-dir', folder / 'wire'], folder / 'process')
    receipt = read(folder / 'confirmation.json') if (folder / 'confirmation.json').exists() else {'status': 'unavailable'}
    measured = wire_metrics(folder / 'wire')
    if measured['temperature_violations']:
        receipt = {**receipt, 'status': 'unavailable', 'code': 'transfer:temperature_changed'}
    if receipt.get('status') == 'confirmed':
        confirmed = folder / 'confirmed.contract.json'
        if (execution['status'] != 'exited' or execution['exit_code'] != 0 or receipt['contract'] != str(confirmed)
                or digest(confirmed) != receipt['contract_sha256'] or contract.contract_verdict(read(confirmed)) != 'ok'):
            receipt = {**receipt, 'status': 'unavailable', 'code': 'transfer:confirmation_receipt_invalid'}
    return {'process': execution, 'confirmation': receipt, 'wire': measured}


def _seed_cell(task, confirmed, project, points, folder):
    if confirmed is None or project is None:
        result = {'status': 'not_exposed', 'code': 'transfer:donor_unavailable', 'memory': learning.empty(),
                  'declared_points': points, 'candidate_count': 0, 'events': []}
        save(folder / 'seed.json', result)
        save(folder / 'memory.json', result['memory'])
        return result
    source = folder / 'input.json'
    save(source, {'task': task, 'frozen': read(confirmed), 'donor_project': str(project), 'points': points})
    helper = instruments()[0]
    execution = process('transfer-seed-' + task, [helper.PYTHON, '-B', SCRIPT, '_seed', '--input', source,
                        '--out', folder, '--wire-dir', folder / 'wire'], folder / 'process', timeout=300)
    result = read(folder / 'seed.json') if (folder / 'seed.json').exists() else {'status': 'unavailable', 'memory': learning.empty()}
    result = {**result, 'process': execution, 'wire': wire_metrics(folder / 'wire')}
    if result['wire']['calls']:
        raise ValueError('transfer:seed_model_call')
    return result


def matched_memories(relevant, sham):
    """Match counts of real rules; an empty acquisition stays explicitly unexposed."""
    relevant = learning.validate(relevant)
    sham = learning.validate(sham)
    for memory in (relevant, sham):
        if len(memory['rules']) > 3 or len({key(rule['point']) for rule in memory['rules']}) != len(memory['rules']):
            raise ValueError('transfer:seed_point_count_invalid')
    count = min(len(relevant['rules']), len(sham['rules']))
    return {'status': 'matched' if count else 'not_exposed', 'matched_rules': count,
            'available': {'relevant': len(relevant['rules']), 'sham': len(sham['rules'])},
            'shortage_from_declared_three': {'relevant': 3 - len(relevant['rules']), 'sham': 3 - len(sham['rules'])},
            'memories': {'empty': learning.empty(), 'relevant': {**relevant, 'rules': relevant['rules'][:count]},
                         'sham': {**sham, 'rules': sham['rules'][:count]}}}


def _recipient_cell(planned, cell, confirmed, seeds, out, readiness):
    folder = out / 'recipients' / f"{cell['index']:02d}-{cell['task']}-{cell['arm']}"
    folder.mkdir(parents=True)
    source = seeds[cell['family']]['files'][cell['arm']]
    payload = Path(source).read_bytes()
    if hashlib.sha256(payload).hexdigest() != seeds[cell['family']]['hashes'][cell['arm']]:
        raise ValueError('transfer:frozen_seed_changed')
    memory = folder / 'seed.json'
    memory.write_bytes(payload)
    record = {'cell': cell, 'initial_memory': str(memory), 'initial_memory_sha256': digest(memory),
              'matched_seed_status': seeds[cell['family']]['status']}
    if confirmed is None:
        return {**record, 'status': 'not_run', 'code': 'transfer:recipient_unconfirmed'}
    contract_bytes = Path(confirmed).read_bytes()
    contract_hash = hashlib.sha256(contract_bytes).hexdigest()
    if contract_hash != readiness['recipient_contracts'][cell['task']]['sha256']:
        raise ValueError('transfer:recipient_contract_changed')
    contract_file = folder / 'confirmed.contract.json'
    contract_file.write_bytes(contract_bytes)
    record.update(initial_contract=str(contract_file), initial_contract_sha256=contract_hash)
    result = _project(cell['task'], contract_file, memory, folder)
    result['acceptance'] = acceptance(planned['manifest'], cell['task'], result['selection'], folder / 'acceptance')
    if digest(memory) != record['initial_memory_sha256']:
        raise ValueError('transfer:initial_seed_changed')
    if digest(contract_file) != contract_hash:
        raise ValueError('transfer:recipient_contract_changed')
    return {**record, 'status': 'completed', **result}


def _seed_readiness(families, seeds, confirmed):
    """Read frozen, hash-checked seeds and confirmed recipient frames; do not run code."""
    memories = {}
    for family, row in seeds.items():
        checked = {}
        for arm, path in row['files'].items():
            payload = Path(path).read_bytes()
            if hashlib.sha256(payload).hexdigest() != row['hashes'][arm]:
                return {'status': 'unready', 'code': 'transfer:frozen_seed_changed',
                        'residuals': [{'family': family, 'arm': arm, 'code': 'transfer:frozen_seed_changed'}]}
            checked[arm] = json.loads(payload)
        memories[family] = {arm: checked[arm] for arm in ('relevant', 'sham')}
    recipients, bindings = {}, {}
    for group in families.values():
        for task in group['recipients']:
            if task in confirmed:
                payload = Path(confirmed[task]).read_bytes()
                recipients[task] = json.loads(payload)
                bindings[task] = {'path': str(confirmed[task]), 'sha256': hashlib.sha256(payload).hexdigest()}
    result = _module('_transfer_donor_readiness', PACKAGE / 'donor_readiness.py').assess(families, memories, recipients)
    return {**result, 'recipient_contracts': bindings}


def run(plan_file: Path, out: Path, *, clearance: Path) -> dict:
    """Execute the frozen comparison once; no automatic resume or retry exists."""
    plan_file, out = Path(plan_file).resolve(), Path(out).resolve()
    planned = read(plan_file)
    _verify_plan(planned)
    authorized = _clearance(planned, clearance)
    if out.exists():
        raise ValueError('transfer:out_exists')
    runtime = {**planned, 'engine_basis': authorized['engine_basis'],
               'runtime_files': {**authorized.get('runtime_files', {}), str(plan_file): digest(plan_file),
                                         authorized['path']: authorized['sha256']}}
    baseline = snapshot(runtime)
    out.mkdir(parents=True)
    save(out / 'plan.json', planned)
    save(out / 'clearance.json', authorized)
    save(out / 'environment/baseline.json', baseline)
    state: dict = {'format': 'uroboros.transfer-run/1', 'status': 'running', 'root': str(out),
             'plan_sha256': digest(plan_file), 'steps': [], 'confirmations': {}, 'donors': {}, 'seeds': {}, 'cells': []}
    save(out / 'campaign.json', state)
    confirmed, donor_projects = {}, {}
    data = read(planned['manifest'])
    training = read(local(Path(planned['manifest']).parent, data['training_points']['path']))
    try:
        for task in planned['confirmations']:
            result = _stage(runtime, baseline, state, out, 'confirm-' + task,
                            lambda task=task: _confirmation_cell(planned, task, out))
            if state['status'] != 'running':
                return state
            state['confirmations'][task] = result
            receipt = (result or {}).get('confirmation', {})
            if receipt.get('status') == 'confirmed':
                confirmed[task] = receipt['contract']
        for task in planned['donors']:
            if task not in confirmed:
                state['donors'][task] = {'status': 'not_run', 'code': 'transfer:donor_unconfirmed'}
                continue
            folder = out / 'donors' / task
            memory = folder / 'seed.json'
            save(memory, learning.empty())
            result = _stage(runtime, baseline, state, out, 'donor-' + task,
                            lambda task=task, memory=memory, folder=folder: _project(task, confirmed[task], memory, folder))
            state['donors'][task] = result
            if state['status'] != 'running':
                return state
            if result is not None:
                donor_projects[task] = result['project']
        for family, group in data['families'].items():
            acquired = {}
            for arm, donor, point_kind in [('relevant', group['donor'], 'relevant'), ('sham', group['sham_donor'], 'unrelated')]:
                folder = out / 'acquisition' / family / arm
                result = _stage(runtime, baseline, state, out, 'seed-' + family + '-' + arm,
                                lambda donor=donor, point_kind=point_kind, folder=folder, family=family:
                                _seed_cell(donor, confirmed.get(donor), donor_projects.get(donor), training['families'][family][point_kind], folder))
                if state['status'] != 'running':
                    return state
                acquired[arm] = (result or {}).get('memory', learning.empty())
            matched = matched_memories(acquired['relevant'], acquired['sham'])
            files = {}
            for arm, memory in matched['memories'].items():
                path = out / 'frozen-seeds' / family / (arm + '.json')
                save(path, memory)
                files[arm] = str(path)
            state['seeds'][family] = {k: v for k, v in matched.items() if k != 'memories'}
            state['seeds'][family].update(files=files, hashes={arm: digest(path) for arm, path in files.items()})
        state['readiness'] = _stage(runtime, baseline, state, out, 'seed-readiness',
                                    lambda: _seed_readiness(data['families'], state['seeds'], confirmed))
        if state['status'] != 'running':
            return state
        if (state['readiness'] or {}).get('status') != 'ready':
            state.update(status='refused', code='transfer:seeds_unready')
            return state
        for task in planned['inverse_probes']:
            family = data['tasks'][task]['family']
            memory = read(state['seeds'][family]['files']['relevant'])
            unit = read(confirmed[task]) if task in confirmed else None
            state.setdefault('inverse_probes', {})[task] = {
                'mapped_calls': learning.points(memory, unit, task) if unit else None,
                'standing': 'coarse-frame mapping only; recipient-domain execution not measured',
                'declared_limitation': data['inverse_probes'][task]}
        for cell in planned['cells']:
            result = _stage(runtime, baseline, state, out, f"recipient-{cell['index']:02d}",
                            lambda cell=cell: _recipient_cell(planned, cell, confirmed.get(cell['task']), state['seeds'], out, state['readiness']))
            state['cells'].append({'cell': cell, 'result': result})
            if state['status'] != 'running':
                return state
        state.update(status='completed', code='transfer:scheduled_cells_finished')
    except BaseException as error:
        state.update(status='interrupted', code='transfer:execution_interrupted', error=type(error).__name__, detail=str(error))
        raise
    finally:
        save(out / 'campaign.json', state)
    return state


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    prepare = sub.add_parser('plan')
    prepare.add_argument('--manifest', type=Path, default=PACKAGE / 'fixtures/manifest.json')
    prepare.add_argument('--expected-head', required=True)
    prepare.add_argument('--out', type=Path, required=True)
    execute = sub.add_parser('run')
    execute.add_argument('--plan', type=Path, required=True)
    execute.add_argument('--out', type=Path, required=True)
    execute.add_argument('--clearance', type=Path, required=True)
    cli = sub.add_parser('_cli')
    cli.add_argument('--wire-dir', type=Path, required=True)
    cli.add_argument('arguments', nargs=argparse.REMAINDER)
    for name in ('_confirm', '_seed'):
        worker = sub.add_parser(name)
        worker.add_argument('--input', type=Path, required=True)
        worker.add_argument('--out', type=Path, required=True)
        worker.add_argument('--wire-dir', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == 'plan':
            if args.out.exists():
                raise ValueError('transfer:plan_exists')
            save(args.out, plan(args.manifest, args.expected_head))
            print(json.dumps({'status': 'prepared', 'model_calls': 0, 'plan': str(args.out.resolve())}))
            return 0
        if args.action == 'run':
            result = run(args.plan, args.out, clearance=args.clearance)
            print(json.dumps({'status': result['status'], 'root': result['root']}))
            return 0 if result['status'] == 'completed' else 1
        helper = instruments()[0]
        with helper.capture_wire(args.wire_dir):
            if args.action == '_confirm':
                with model_wire.temperature_policy(TEMPERATURE):
                    return _confirm(args.input, args.out)
            if args.action == '_seed':
                value = read(args.input)
                result = seed(value['frozen'], value['donor_project'], value['task'], value['points'], args.out)
                print(json.dumps({'status': result['status'], 'rules': len(result['memory']['rules'])}))
                return 0
            arguments = args.arguments[1:] if args.arguments[:1] == ['--'] else args.arguments
            sys.argv = [str(helper.CLI), *arguments]
            with model_wire.temperature_policy(TEMPERATURE), capture_learning(args.wire_dir.parent / 'learning-checks'):
                runpy.run_path(str(helper.CLI), run_name='__main__')
        return 0
    except (OSError, ValueError, TypeError, KeyError) as error:
        named = str(error).startswith('transfer:') or str(error) in ('model:temperature_policy_invalid', 'model:temperature_policy_mismatch')
        print(json.dumps({'status': 'refused', 'code': str(error) if named else 'transfer:invalid_or_unavailable',
                          'error': type(error).__name__, 'detail': str(error)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
