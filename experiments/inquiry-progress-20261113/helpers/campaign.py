#!/usr/bin/env python3
"""Prepared, sequential local-4B campaign; `plan` never invokes a model.

`run` is the explicit execution entry, to be used only after the parent authorizes
this campaign. Public build probes precede separately confirmed controlled forms.
Each task's confirmed contract is frozen before four phase-major arm batches.
Baseline uses a fresh ledger but retains ordinary automatic local learning. The
memory contrast is prior same-brief resolved constraints, not disabling learning.
Seeds use only baseline's actual valid writer replies and its persisted ledger.
Held-out acceptance runs after each attempt and is never an input to confirmation,
writing, inquiry, or seed preparation. This is same-brief cross-run reuse only.
All arms explicitly use repair_render=record. Controlled forms are available only
after an actual semantic-reader refusal. Campaign-only wire observation executes
the installed CLI unchanged and preserves generation requests, response envelopes,
returns and exceptions. Operational observations are predefined, never combined
into a progress score; novelty/exposure does not establish causal improvement.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import importlib.metadata
import importlib.util
import inspect
import json
import os
import platform
import runpy
import signal
import subprocess
import sys
import time
import urllib.request
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT.parent / 'Detective'), str(ROOT.parent / 'Wesker')]
from uroboros.harness import cassette, confirmation, contract, learning, learning_questions, line, local_calls, premises, repair  # noqa: E402
from uroboros.harness import model as wire  # noqa: E402
from uroboros.harness.build import REVIEW_FORM  # noqa: E402

MODEL = 'qwen3.5-4b'
REPAIR_RENDER = 'record'
TASKS = ('run_length_encode', 'split_escaped', 'uncovered_spans')
ARMS = (('baseline', False, 0), ('inquiry_only', False, 2), ('retained_learning', True, 0), ('both', True, 2))
OWNED = Path('/Users/rohanvinaik/Projects/SquishOS/ops/agents/bin/owned-run')
PYTHON = ROOT / '.venv/bin/python'
CLI = ROOT / '.venv/bin/uroboros'
SCRIPT = Path(__file__).resolve()
LIMIT = 15 * 60
DEFAULT_MANIFEST = SCRIPT.parent / 'preparation/manifest.json'
MEASURES = {
    'writer': 'Actual generation calls, fill codes, exact typed whole-reply identities and duplicates; schema validity is separate from correctness.',
    'repair': 'Chronological line rounds: ending, receiver/typed decision, reissue/replay/escalation and final admission. An ending change alone is not improvement.',
    'inquiry': 'Selections, exact operation+source novelty, repeated/reused experiments, fresh observed facts, hypotheses and explicit revisions, each separate.',
    'learning': 'Actual candidate partitions, selected questions, retained rules, mapped points, and fresh destination checks with exact contradiction witnesses.',
    'productive_distinction': 'A fresh valid observed contrast that eliminates an actual candidate or is explicitly referenced in a later decision/request. Fact existence, request exposure, and causal improvement remain separate; exposure alone does not establish a contrast or improvement.',
    'acceptance': 'Frozen independent post-run acceptance by class: passed, failed, unresolved or no_code; never repair evidence.',
    'resources': 'Complete captured model-generation requests/responses, returned/fault/interrupted calls, actually reported token/server timing counters and process wall seconds; absent fields remain missing.',
    'limits': 'One run per condition at temperature 0 is diagnostic evidence, not a reliability estimate, absolute determinism guarantee, or fixed-compute comparison.',
}


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
    temporary.replace(path)  # interruption retains the last complete observation


def optional(path):
    path = Path(path)
    if not path.exists():
        return None
    return read(path)


@contextmanager
def capture_wire(folder):
    """Observe the existing wire without changing any request, result or exception.

    The installed CLI is executed verbatim under this context. Every generation
    writes its request before sending, then its full parsed response envelope and
    normalized return. Interrupted calls retain started/response_received state.
    Transport faults may have no response envelope; no missing reply is invented.
    """
    folder = Path(folder)
    folder.mkdir(parents=True)
    original_chat, original_post = wire.chat, wire._post
    active: dict[str, Any] | None = None
    count = 0
    receipt = {'status': 'active', 'started': now(), 'calls_started': 0,
               'scope': 'Every model.chat generation in this CLI/confirmation process, including daemon judgments; no model metadata or unload requests.'}
    save(folder / 'capture.json', receipt)

    def observed_post(url: str, payload: dict, timeout_s: float) -> dict:
        response = original_post(url, payload, timeout_s)
        if active is not None:
            active['record'].update(raw_response=copy.deepcopy(response), status='response_received')
            save(active['path'], active['record'])
        return response

    def observed_chat(endpoint: str, payload: dict, timeout_s: float, api: str = 'openai') -> tuple[str, dict]:
        nonlocal count, active
        callers = []
        frame = inspect.currentframe()
        frame = frame.f_back if frame is not None else None
        while frame is not None:
            module = frame.f_globals.get('__name__', '')
            if module.startswith('uroboros.'):
                callers.append({'module': module, 'function': frame.f_code.co_name})
            frame = frame.f_back
        path = folder / f'call_{count:04d}.json'
        count += 1
        record = {'status': 'started', 'started': now(), 'endpoint': endpoint, 'api': api,
                  'timeout_seconds': timeout_s, 'request': copy.deepcopy(payload), 'callers': callers}
        save(path, record)
        active = {'path': path, 'record': record}
        started = time.monotonic()
        try:
            result = original_chat(endpoint, payload, timeout_s, api)
            record.update(status='returned', content=result[0], telemetry=copy.deepcopy(result[1]))
            return result
        except BaseException as exc:
            record.update(status='fault', error=type(exc).__name__, detail=str(exc))
            raise
        finally:
            record.update(finished=now(), wall_seconds=time.monotonic() - started)
            save(path, record)
            active = None

    # Deliberate process-local instrumentation of these two module callables;
    # their public signatures and original return/exception behavior are retained.
    setattr(wire, 'chat', observed_chat)
    setattr(wire, '_post', observed_post)
    try:
        yield
    finally:
        wire.chat, wire._post = original_chat, original_post
        receipt.update(status='closed', finished=now(), calls_started=count)
        save(folder / 'capture.json', receipt)


def wire_metrics(folder):
    folder = Path(folder)
    receipt = optional(folder / 'capture.json')
    if receipt is None:
        return {'status': 'unavailable', 'folder': str(folder)}
    calls = [read(path) for path in sorted(folder.glob('call_*.json'))]
    measured = []
    for call in calls:
        raw = call.get('raw_response', {})
        reported = {'prompt_tokens': 'prompt_eval_count', 'output_tokens': 'eval_count',
                    'eval_ms': 'eval_duration', 'total_ms': 'total_duration', 'load_ms': 'load_duration'}
        # This campaign admits only local Ollama. Do not turn normalized default
        # zeros into measured counters when its actual response omitted them.
        values = {key: call.get('telemetry', {})[key] for key, source in reported.items()
                  if source in raw and key in call.get('telemetry', {})}
        measured.append({'telemetry': values})
    return {'status': receipt['status'], 'folder': str(folder), 'calls': len(calls),
            'by_status': dict(Counter(call['status'] for call in calls)), 'telemetry': telemetry(measured),
            'scope': receipt['scope']}


def fallback_code(build):
    """Only a measured semantic-reader refusal permits the controlled form."""
    if not isinstance(build, dict) or not build:
        return 'build_unobserved'
    draft = build.get('draft')
    residuals = draft.get('residuals', []) if isinstance(draft, dict) else []
    top_residuals = build.get('residuals', [])
    if (build.get('outcome') == 'refused' and build.get('stage') == 'draft'
            and isinstance(draft, dict) and draft.get('outcome') == 'refused'
            and residuals and all(isinstance(item, dict) and str(item.get('code', '')).startswith('semantics:') for item in residuals)
            and top_residuals and all(isinstance(item, dict) and str(item.get('code', '')).startswith('semantics:') for item in top_residuals)
            and not build.get('calls') and not build.get('confirmations') and build.get('line') is None):
        return 'semantic_refusal'
    return 'public_' + str(build.get('stage', 'missing')) + ':' + str(build.get('outcome', 'missing'))


def manifest_at(path):
    manifest = read(path)
    if set(manifest['model_inputs']) != set(TASKS) or set(manifest['controlled_model_inputs']) != set(TASKS):
        raise ValueError('campaign:task_manifest')
    for task in TASKS:
        supplied = manifest['model_inputs'][task]
        controlled = manifest['controlled_model_inputs'][task]
        for key in ('original', 'framed'):
            if digest(supplied[key]) != supplied[key + '_sha256']:
                raise ValueError('campaign:input_drift:' + task + ':' + key)
        if digest(controlled['form']) != controlled['form_sha256']:
            raise ValueError('campaign:input_drift:' + task + ':form')
        if digest(manifest['held_out'][task]) != manifest['held_out_sha256'][task]:
            raise ValueError('campaign:held_out_drift:' + task)
    drivers = {Path(manifest['held_out'][task]).parent / 'acceptance_common.py' for task in TASKS}
    if len(drivers) != 1 or digest(next(iter(drivers))) != manifest['held_out_driver_sha256']:
        raise ValueError('campaign:held_out_driver_drift')
    return manifest


def source_snapshot():
    files = {}
    for repository, package in ((ROOT, 'uroboros'), (ROOT.parent / 'Detective', 'Detective'), (ROOT.parent / 'Wesker', 'Wesker')):
        paths = [path for path in (repository / package).rglob('*')
                 if path.is_file() and '__pycache__' not in path.parts and path.suffix != '.pyc']
        paths.extend(repository / name for name in ('pyproject.toml', 'uv.lock'))
        for path in sorted(paths):
            files[repository.name + '/' + str(path.relative_to(repository))] = digest(path)
    for library in cassette.library_dirs():
        for path in sorted(library.rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts and path.suffix != '.pyc':
                files[str(path.resolve())] = digest(path)
    files['owned-run'] = digest(OWNED.resolve())
    files[str(SCRIPT.relative_to(ROOT))] = digest(SCRIPT)
    return {'files': files, 'sha256': hashlib.sha256(repair.candidate_key(files).encode()).hexdigest()}


def runtime_snapshot():
    packages = sorted([distribution.metadata['Name'], distribution.version]
                      for distribution in importlib.metadata.distributions())
    origins = {}
    for name in ('uroboros', 'Detective', 'Wesker'):
        spec = importlib.util.find_spec(name)
        origins[name] = spec.origin if spec else None
    return {'python': sys.version, 'executable': str(Path(sys.executable).resolve()),
            'executable_sha256': digest(sys.executable), 'platform': platform.platform(),
            'packages': packages, 'import_origins': origins,
            'cassette_libraries': [str(path.resolve()) for path in cassette.library_dirs()]}


def model_snapshot():
    """Read local server metadata only; this never generates or loads model output."""
    profile = copy.deepcopy(contract.MODELS[MODEL])
    api = wire.resolve_api(profile['api'])
    endpoint = wire.resolve_endpoint(api, profile.get('endpoint', ''))
    if api != 'ollama' or urlparse(endpoint).hostname not in {'localhost', '127.0.0.1', '::1'}:
        raise ValueError('campaign:local_ollama_required')
    with urllib.request.urlopen(endpoint + '/api/tags', timeout=10) as response:
        tags = json.load(response)
    matches = [item for item in tags.get('models', []) if item.get('name') == profile['name'] or item.get('model') == profile['name']]
    if len(matches) != 1 or not matches[0].get('digest'):
        raise ValueError('campaign:model_digest_unavailable')
    return {'profile_key': MODEL, 'profile': profile, 'api': api, 'endpoint': endpoint, 'model': matches[0], 'digest': matches[0]['digest']}


def environment():
    env = os.environ.copy()
    paths = [str(ROOT), str(ROOT.parent / 'Detective'), str(ROOT.parent / 'Wesker')]
    if env.get('PYTHONPATH'):
        paths.append(env['PYTHONPATH'])
    env['PYTHONPATH'] = os.pathsep.join(paths)
    return env


def run_owned(label, argv, logs, timeout=LIMIT):
    """One synchronous owned process, bounded wall, full stdout/stderr and command."""
    logs = Path(logs)
    logs.mkdir(parents=True)
    original = list(map(str, argv))
    executed = original
    if original[0] == str(CLI):
        executed = [str(PYTHON), '-B', str(SCRIPT), '_cli', '--wire-dir', str(logs / 'wire'), '--', *original[1:]]
    command = [str(OWNED), '--label', label, '--', *executed]
    record = {'label': label, 'command': command, 'started': now(), 'timeout_seconds': timeout,
              'requested_command': original,
              'stdout': str(logs / 'stdout.txt'), 'stderr': str(logs / 'stderr.txt')}
    save(logs / 'process.json', record)
    print(json.dumps({'event': 'started', 'label': label, 'logs': str(logs)}), flush=True)
    started = time.monotonic()
    with (logs / 'stdout.txt').open('w') as stdout, (logs / 'stderr.txt').open('w') as stderr:
        process = subprocess.Popen(command, cwd=ROOT, env=environment(), stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            code = process.wait(timeout=timeout)
            record['status'] = 'exited'
        except subprocess.TimeoutExpired:
            record['status'] = 'timeout'
            # Give owned-run its cleanup signal before the final group kill.
            process.terminate()
            try:
                code = process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                code = process.wait(timeout=15)
    record.update(exit_code=code, finished=now(), wall_seconds=round(time.monotonic() - started, 3))
    if (logs / 'wire').exists():
        record['wire'] = wire_metrics(logs / 'wire')
    save(logs / 'process.json', record)
    print(json.dumps({'event': 'finished', 'label': label, 'status': record['status'], 'exit': code, 'seconds': record['wall_seconds']}), flush=True)
    return record


def writer_records(folder):
    """Actual generation logs only; omit taste's copied baseline/preservation logs."""
    folder = Path(folder)
    paths = sorted(folder.glob('round_*/calls.jsonl')) + sorted(folder.glob('taste/region_*/candidate/calls.jsonl'))
    rows = []
    for path in paths:
        for index, record in enumerate(path.read_text().splitlines()):
            rows.append({'file': str(path), 'index': index, 'record': json.loads(record),
                         'kind': 'taste_rewrite' if 'taste' in path.relative_to(folder).parts else 'writer'})
    return rows


def telemetry(records):
    rows = [item.get('telemetry', {}) for item in records if isinstance(item, dict)]
    keys = ('prompt_tokens', 'output_tokens', 'eval_ms', 'total_ms', 'load_ms')
    return {'recorded_calls': len(records), 'with_telemetry': sum(bool(row) for row in rows),
            **{key: sum(row[key] for row in rows if type(row.get(key)) in (int, float)) for key in keys},
            'missing': {key: sum(key not in row for row in rows) for key in keys}}


def call_records(selection):
    outcome = selection.get('records', {}) if isinstance(selection, dict) else {}
    return outcome.get('records', []) if isinstance(outcome, dict) else []


def candidate_metrics(writers):
    """Recheck syntax against that attempt's snapshot; never call a model or oracle."""
    seen, valid, attempts = set(), set(), []
    for entry in writers:
        row = entry['record']
        attempt = dict(file=entry['file'], index=entry['index'], kind=entry['kind'],
                       function=row.get('qualname'), fill=row.get('fill'), syntax='unavailable')
        if not isinstance(row.get('reply'), str):
            attempt['syntax'] = 'reply_unavailable'
            attempts.append(attempt)
            continue
        try:
            candidate = json.loads(row['reply'])
            key = repair.candidate_key(candidate)
            identity = (row.get('qualname'), key)
            attempt.update(identity=hashlib.sha256(key.encode()).hexdigest(), repeated=identity in seen)
            seen.add(identity)
            unit = optional(Path(entry['file']).parent / 'contract.json')
            if unit is not None:
                code, reopened, _ = contract.reissue(unit, row.get('qualname'))
                if code in ('reissued', 'unwritten'):
                    code, _ = contract.fill(reopened, row.get('qualname'), candidate)
                    attempt['syntax'] = code
                    if code == 'filled':
                        valid.add(identity)
                else:
                    attempt['syntax'] = code
        except (ValueError, TypeError, KeyError) as exc:
            attempt['syntax'] = 'unparseable:' + type(exc).__name__
        attempts.append(attempt)
    return {'attempts': attempts, 'distinct_json_replies': len(seen), 'distinct_valid_replies': len(valid),
            'repeated_json_replies': sum(item.get('repeated', False) for item in attempts),
            'by_syntax': dict(Counter(item['syntax'] for item in attempts)),
            'by_fill': dict(Counter(item.get('fill') or 'missing' for item in attempts))}


def fact_exposures(writers, facts):
    """Exact structured references in actual later requests; never claimed as causality."""
    exposed = []
    for entry in writers:
        request = entry['record'].get('request', {})
        for message in request.get('messages', []):
            try:
                context = json.loads(message.get('content', ''))
            except (ValueError, TypeError):
                continue
            if not isinstance(context, dict):
                continue
            inquiry = context.get('repair', {}).get('inquiry', context.get('inquiry', {}))
            for fact in inquiry.get('knowledge', {}).get('facts', []):
                original = facts.get(fact.get('experiment'))
                if original is not None and repair.candidate_key(fact) == repair.candidate_key(original):
                    exposed.append({'experiment': fact['experiment'], 'file': entry['file'], 'index': entry['index']})
    return exposed


def line_metrics(folder):
    folder = Path(folder)
    writers = writer_records(folder)
    result = {'writer': telemetry([r['record'] for r in writers if r['kind'] == 'writer']),
              'taste_rewrite': telemetry([r['record'] for r in writers if r['kind'] == 'taste_rewrite']),
              'candidates': candidate_metrics(writers)}
    receivers = []
    if (folder / 'receiver.jsonl').exists():
        for row in (folder / 'receiver.jsonl').read_text().splitlines():
            receivers.extend(json.loads(row).get('result', {}).get('records', []))
    result['receiver'] = telemetry(receivers)
    episodes, hypotheses, facts = [], {}, {}
    for path in sorted(folder.glob('inquiry_*/inquiry.json')):
        inquiry = read(path)
        episodes.extend(inquiry.get('episodes', []))
        for hypothesis in inquiry.get('knowledge', {}).get('hypotheses', []):
            hypotheses[hypothesis['id']] = hypothesis
        for fact in inquiry.get('knowledge', {}).get('facts', []):
            facts[fact['experiment']] = fact
    experiments = [e['experiment'] for e in episodes if 'experiment' in e]
    sources = []
    for episode in episodes:
        selection = episode.get('selection', {}).get('value')
        if isinstance(selection, dict) and selection.get('operation') in ('compile', 'evaluate', 'execute'):
            sources.append(repair.candidate_key({key: selection[key] for key in ('operation', 'source')}))
    result['inquiry'] = {'selections': len(episodes), 'episodes_by_status': dict(Counter(e.get('status', 'missing') for e in episodes)),
                         'operations': dict(Counter((e.get('selection', {}).get('value') or {}).get('operation', 'missing') for e in episodes)),
                         'unique_facts': len(facts), 'fact_observations': dict(Counter(f['observation']['status'] for f in facts.values())),
                         'unique_operation_source': len(set(sources)), 'repeated_operation_source': len(sources) - len(set(sources)),
                         'unique_scoped_experiments': len(set(experiments)),
                         'later_writer_exposures': fact_exposures(writers, facts),
                         'hypotheses': len(hypotheses), 'revisions': sum(h.get('revision_of') is not None for h in hypotheses.values()),
                         'wire': telemetry([r for e in episodes for r in call_records(e.get('selection', {}))])}
    taste = optional(folder / 'taste/taste.json') or {}
    result['taste'] = {'outcome': taste.get('outcome', 'not_run'), 'reason': taste.get('reason'),
                       'regions': [{key: item.get(key) for key in ('region', 'move', 'outcome', 'improvement')} for item in taste.get('regions', [])],
                       'wire': telemetry([r for item in taste.get('regions', []) for r in call_records(item.get('choice', {}))])}
    mapped, applied, statuses = set(), set(), Counter()
    plans = 0
    contradictions = []
    for path in sorted(folder.glob('round_*/learning.json')):
        saved = read(path)
        for plan in saved.get('plans', {}).values():
            plans += 1
            mapped.update(repair.candidate_key(item) for item in plan.get('constraints', []))
        for function, checked in saved.get('checks', {}).items():
            statuses[checked.get('status', 'missing')] += 1
            applied.update(repair.candidate_key(item) for item in checked.get('applicable_rules', []))
            for point in checked.get('checks', []):
                if point.get('status') == 'contradicts' and point.get('check') == 'checked':
                    contradictions.append({'file': str(path), 'function': function,
                                           'candidate_key': checked.get('candidate_key'), 'check': point})
    ledger = optional(folder / 'learning-memory.json')
    result['learning'] = {'ledger_status': 'missing' if ledger is None else 'valid', 'retained_rules': None,
                          'plans': plans, 'mapped_constraints': len(mapped), 'applied_rule_points': len(applied), 'checks': dict(statuses),
                          'productive_candidate_eliminations': contradictions}
    if ledger is not None:
        try:
            result['learning']['retained_rules'] = len(learning.validate(ledger)['rules'])
        except ValueError:
            result['learning']['ledger_status'] = 'invalid'
    state = optional(folder / 'line.json') or {}
    result['repair'] = {'rounds': state.get('rounds', []), 'steps': dict(Counter(row.get('step', 'missing') for row in state.get('rounds', [])))}
    result['measured_scope'] = 'Product artifacts partition operations; process.wire is the authoritative generation-call census. Neither novelty nor exposure alone establishes useful contrast or causal improvement.'
    return result


def selected_module(folder, module):
    folder = Path(folder)
    line = optional(folder / 'line.json')
    if isinstance(line, dict):
        selected = line.get('selected') or line.get('played')
        if selected and selected != 'None' and (Path(selected) / module).is_file():
            return Path(selected) / module, 'selected_or_final_play'
        return None, 'no_final_code'
    candidates = [path / module for path in sorted(folder.glob('round_*'), reverse=True) if (path / module).is_file()]
    return (candidates[0], 'latest_rendered_after_incomplete_run') if candidates else (None, 'no_code')


def acceptance(manifest, task, line_folder, record_folder):
    module, selection = selected_module(line_folder, manifest['model_inputs'][task]['module'])
    if module is None:
        receipt = {'outcome': 'no_code', 'selection': selection, 'line_folder': str(line_folder)}
        save(Path(record_folder) / 'acceptance.json', receipt)
        return receipt
    receipt_path = Path(record_folder) / 'acceptance.json'
    process = run_owned('campaign-acceptance-' + task,
                        [PYTHON, '-B', manifest['held_out'][task], module, '--receipt', receipt_path],
                        Path(record_folder) / 'acceptance-process')
    receipt = optional(receipt_path)
    return {'outcome': receipt.get('outcome', 'unresolved') if isinstance(receipt, dict) else 'unresolved',
            'selection': selection, 'module': str(module), 'module_sha256': digest(module),
            'receipt': str(receipt_path), 'result': receipt, 'process': process}


def summarize_line(folder, process):
    state = optional(Path(folder) / 'line.json')
    state = state if isinstance(state, dict) else {}
    admission = state.get('admission') or {}
    taste = state.get('taste') or {}
    selected_admission = taste.get('admission', admission) if taste.get('outcome') == 'improved' else admission
    return {'typed_outcome': state.get('outcome', 'campaign:' + process['status'] + ':no_line_record'),
            'admission': admission.get('outcome'), 'selected_admission': selected_admission.get('outcome'),
            'checked_admission': selected_admission.get('outcome') in ('checked', 'admitted'),
            'selected': state.get('selected') or state.get('played'), 'rounds': len(state.get('rounds', [])),
            'escalated': state.get('escalated', []), 'process': process, 'metrics': line_metrics(folder)}


def confirmation_worker(manifest_path, task, seated, out):
    """One actual separate local confirmation; no authority inferred from a file."""
    manifest = manifest_at(manifest_path)
    original = read(manifest['model_inputs'][task]['framed'])
    unit = read(seated)
    out = Path(out)
    out.mkdir(parents=True)
    result = {'status': 'refused', 'calls': [], 'confirmations': [], 'residuals': [], 'seated_sha256': digest(seated)}
    for name in contract.call_order(unit):
        compiled = premises.compile_premises(unit, name)
        if isinstance(compiled, str):
            result['residuals'].append({'code': compiled, 'function': name})
            break
        sheet = confirmation.request(original, original, name, premises.restatement(compiled))
        save(out / (name.replace('.', '_') + '.sheet.json'), sheet)
        try:
            call = local_calls.ask(MODEL, json.dumps(sheet, ensure_ascii=False), REVIEW_FORM, 'campaign-confirm-' + task)
        except Exception as exc:
            call = {'outcome': 'fault', 'error': type(exc).__name__, 'reason': str(exc), 'value': None}
        result['calls'].append({'function': name, **call})
        save(out / 'calls.json', result['calls'])
        if call.get('outcome') != 'admitted':
            result['residuals'].append({'code': 'confirmation:' + str(call.get('outcome', 'missing')), 'function': name})
            break
        identity, choice = call.get('identity'), call.get('value')
        if not isinstance(identity, dict) or identity.get('kind') != 'model' or not contract._identity_ok(identity):
            result['residuals'].append({'code': 'confirmation:identity_missing', 'function': name})
            break
        if not isinstance(choice, dict) or choice.get('decision') != 'confirm':
            decision = choice.get('decision', 'missing') if isinstance(choice, dict) else 'malformed'
            result['residuals'].append({'code': 'confirmation:' + str(decision), 'function': name})
            break
        code, revised = premises.confirm(unit, name, 'independent local comparison with supplied campaign intent', identity)
        result['confirmations'].append({'function': name, 'status': code, 'identity': identity, 'decision': choice})
        if code != 'confirmed':
            result['residuals'].append({'code': code, 'function': name})
            break
        unit = revised
        save(out / 'current.contract.json', unit)
    else:
        result['status'] = 'confirmed'
        save(out / 'confirmed.contract.json', unit)
        result['contract'] = str(out / 'confirmed.contract.json')
        result['contract_sha256'] = digest(out / 'confirmed.contract.json')
    save(out / 'confirmation.json', result)
    return 0 if result['status'] == 'confirmed' else 1


def seed_worker(frozen, baseline, out):
    """No acceptance data is available to this worker or selected by its inputs."""
    unit = read(frozen)
    out = Path(out)
    out.mkdir(parents=True)
    persisted = Path(baseline) / 'learning-memory.json'
    ledger = learning.validate(read(persisted)) if persisted.exists() else learning.empty()
    actual, rejected = {}, []
    for entry in writer_records(baseline):
        row = entry['record']
        name = row.get('qualname')
        try:
            candidate = json.loads(row['reply'])
            key = repair.candidate_key(candidate)
            code, _ = contract.fill(unit, name, candidate)
        except (ValueError, TypeError, KeyError) as exc:
            rejected.append({'file': entry['file'], 'index': entry['index'], 'code': type(exc).__name__})
            continue
        if code != 'filled':
            rejected.append({'file': entry['file'], 'index': entry['index'], 'code': code})
            continue
        actual.setdefault(name, {}).setdefault(key, {'reply': candidate, 'provenance': {'file': entry['file'], 'index': entry['index'], 'kind': entry['kind']}})
    plans = {}
    for name in contract.call_order(unit):
        candidates = [value['reply'] for value in actual.get(name, {}).values()]
        planned = learning_questions.plan(unit, name, ledger, candidates=candidates, budget=2)
        if planned.get('memory') is None:
            raise ValueError('campaign:seed_memory_unavailable')
        ledger = learning.validate(planned['memory'])
        plans[name] = {key: value for key, value in planned.items() if key != 'memory'}
    save(out / 'memory.json', ledger)
    summary = {'status': 'ready' if ledger['rules'] else 'not_exposed', 'scope': 'same-brief cross-run reuse',
               'rules': len(ledger['rules']), 'baseline_ledger': str(persisted) if persisted.exists() else None,
               'actual_valid_candidates': {name: list(values.values()) for name, values in actual.items()},
               'invalid_actual_replies': rejected, 'plans': plans,
               'memory': str(out / 'memory.json'), 'memory_sha256': digest(out / 'memory.json'), 'frozen_sha256': digest(frozen)}
    save(out / 'seed.json', summary)
    return 0


def campaign_plan(manifest_path):
    manifest = manifest_at(manifest_path)
    if inspect.signature(line.execute_line).parameters['repair_render'].default != REPAIR_RENDER:
        raise ValueError('campaign:public_build_repair_render_changed')
    return {'format': 'uroboros.fresh-campaign/1', 'created': now(), 'manifest': str(Path(manifest_path).resolve()),
            'manifest_sha256': digest(manifest_path), 'tasks': list(TASKS), 'model': MODEL,
            'profile': contract.MODELS[MODEL], 'source': source_snapshot(), 'runtime': runtime_snapshot(), 'per_process_timeout_seconds': LIMIT,
            'order': ['public_build_all', 'seat_and_confirm_all', 'baseline_all', 'derive_seeds_from_baseline', 'inquiry_only_all', 'retained_learning_all', 'both_all'],
            'conditions': [{'name': name, 'prior_resolved_memory': memory, 'inquiry_budget': inquiry, 'ceiling': 2, 'learning_budget': 0, 'taste': True, 'repair_render': REPAIR_RENDER}
                           for name, memory, inquiry in ARMS],
            'repair_render': {'value': REPAIR_RENDER, 'line': 'explicit CLI flag', 'public_build': 'source-pinned execute_line default; build exposes no flag'},
            'operational_measures': MEASURES,
            'controlled_fallback': 'Only an observed draft-stage exclusively semantics:* refusal with no model/confirmation/line work. Public confirmation dissent, abstention, faults, and success never trigger fallback.',
            'baseline_qualification': 'Fresh starting ledger; ordinary automatic within-run learning remains enabled.',
            'seed_policy': 'Only distinct actual baseline writer replies passing fill against the frozen task and its persisted ledger; plan candidates=actual_replies, budget=2.',
            'acceptance_policy': 'Only after each run; receipts never enter model inputs or seed selection.',
            'transfer_scope': 'Cross-run same-brief reuse; no unrelated-task transfer claim.',
            'inputs': manifest}


def verify_frozen(plan, manifest_path, model):
    manifest_at(manifest_path)
    if digest(manifest_path) != plan['manifest_sha256'] or source_snapshot()['sha256'] != plan['source']['sha256']:
        raise ValueError('campaign:frozen_inputs_or_source_changed')
    if repair.candidate_key(runtime_snapshot()) != repair.candidate_key(plan['runtime']):
        raise ValueError('campaign:runtime_changed')
    measured = model_snapshot()
    if measured['digest'] != model['digest'] or measured['profile'] != model['profile'] or measured['endpoint'] != model['endpoint']:
        raise ValueError('campaign:model_changed')


def campaign_run(manifest_path, out):
    out = Path(out).resolve()
    out.mkdir(parents=True)
    plan = campaign_plan(manifest_path)
    save(out / 'plan.json', plan)
    manifest = plan['inputs']
    save(out / 'fresh-memory.json', learning.empty())
    report = {'status': 'running', 'started': now(), 'plan': str(out / 'plan.json'), 'model': None,
              'public_build': {}, 'controlled': {}, 'seeds': {}, 'arms': {name: {} for name, _, _ in ARMS}}
    report_path = out / 'campaign.json'
    save(report_path, report)
    try:
        model = model_snapshot()
        save(out / 'model.json', model)
        report['model'] = model
        for task in TASKS:
            verify_frozen(plan, manifest_path, model)
            base = out / 'public_build' / task
            command = [CLI, '--model', MODEL, 'build', manifest['model_inputs'][task]['framed'], '--out', base / 'build',
                       '--ceiling', '2', '--inquiry-budget', '0', '--learning-budget', '0', '--taste']
            process = run_owned('campaign-public-build-' + task, command, base / 'process')
            built = optional(base / 'build/build.json') or {}
            item = {'typed_outcome': built.get('outcome', 'campaign:no_build_record'), 'stage': built.get('stage'),
                    'controlled_fallback': fallback_code(built) if process['status'] == 'exited' else 'public_process:' + process['status'],
                    'residuals': built.get('residuals', []), 'process': process,
                    'wire': telemetry([r for call in built.get('calls', []) for r in call_records(call)])}
            item['line'] = summarize_line(base / 'build/line', process)
            item['acceptance'] = acceptance(manifest, task, base / 'build/line', base)
            report['public_build'][task] = item
            save(report_path, report)
        for task in TASKS:
            fallback = report['public_build'][task]['controlled_fallback']
            if fallback != 'semantic_refusal':
                report['controlled'][task] = {'status': 'not_eligible', 'reason': fallback}
                save(report_path, report)
                continue
            verify_frozen(plan, manifest_path, model)
            base = out / 'controlled' / task
            seat = run_owned('campaign-seat-' + task, [CLI, 'seat', manifest['controlled_model_inputs'][task]['form'], '--out', base / 'seated.contract.json'], base / 'seat-process')
            item = {'seat': seat}
            report['controlled'][task] = item
            if seat['exit_code'] == 0 and (base / 'seated.contract.json').exists():
                confirm = run_owned('campaign-confirm-' + task, [PYTHON, '-B', SCRIPT, '_confirm', '--manifest', manifest_path,
                                     '--task', task, '--seated', base / 'seated.contract.json', '--out', base / 'confirmation',
                                     '--wire-dir', base / 'confirmation-process/wire'], base / 'confirmation-process')
                item['process'] = confirm
                item['confirmation'] = optional(base / 'confirmation/confirmation.json')
                if isinstance(item['confirmation'], dict) and item['confirmation'].get('status') == 'confirmed':
                    confirmed = base / 'confirmation/confirmed.contract.json'
                    frozen = base / 'frozen.contract.json'
                    frozen.write_bytes(confirmed.read_bytes())
                    item.update(status='ready', frozen=str(frozen), frozen_sha256=digest(frozen))
                else:
                    item['status'] = 'confirmation_unresolved'
            else:
                item['status'] = 'seat_refused'
            save(report_path, report)
        for condition, prior_memory, inquiry_budget in ARMS:
            if condition == 'inquiry_only':
                for task in TASKS:
                    controlled = report['controlled'][task]
                    if controlled.get('status') != 'ready':
                        report['seeds'][task] = {'status': 'not_exposed', 'reason': 'no_confirmed_contract'}
                        continue
                    verify_frozen(plan, manifest_path, model)
                    if digest(controlled['frozen']) != controlled['frozen_sha256']:
                        raise ValueError('campaign:contract_changed:' + task)
                    base = out / 'seeds' / task
                    process = run_owned('campaign-seed-' + task, [PYTHON, '-B', SCRIPT, '_seed', '--frozen', controlled['frozen'],
                                         '--baseline', out / 'arms/baseline' / task / 'line', '--out', base / 'seed'], base / 'process')
                    seed = optional(base / 'seed/seed.json')
                    report['seeds'][task] = {'process': process, **(seed if isinstance(seed, dict) else {'status': 'seed_unavailable'})}
                    save(report_path, report)
            for task in TASKS:
                controlled = report['controlled'][task]
                seed = report['seeds'].get(task, {})
                if controlled.get('status') != 'ready':
                    report['arms'][condition][task] = {'typed_outcome': 'not_run', 'reason': controlled['status'], 'acceptance': {'outcome': 'no_code'}}
                    save(report_path, report)
                    continue
                if prior_memory and seed.get('status') != 'ready':
                    report['arms'][condition][task] = {'typed_outcome': 'not_exposed', 'reason': seed.get('status', 'seed_missing'), 'acceptance': {'outcome': 'no_code'}}
                    save(report_path, report)
                    continue
                verify_frozen(plan, manifest_path, model)
                frozen = Path(controlled['frozen'])
                if digest(frozen) != controlled['frozen_sha256']:
                    raise ValueError('campaign:contract_changed:' + task)
                memory = Path(seed['memory']) if prior_memory else out / 'fresh-memory.json'
                if prior_memory and digest(memory) != seed['memory_sha256']:
                    raise ValueError('campaign:seed_changed:' + task)
                base = out / 'arms' / condition / task
                command = [CLI, '--model', MODEL, 'line', frozen, '--out', base / 'line', '--ceiling', '2', '--inquiry-budget', str(inquiry_budget),
                           '--learning-memory', memory, '--learning-budget', '0', '--repair-render', REPAIR_RENDER, '--taste']
                process = run_owned('campaign-' + condition + '-' + task, command, base / 'process')
                item = summarize_line(base / 'line', process)
                item.update(starting_rules=seed['rules'] if prior_memory else 0, frozen_sha256=controlled['frozen_sha256'],
                            inquiry_budget=inquiry_budget, learning_budget=0, ceiling=2, taste=True, repair_render=REPAIR_RENDER)
                item['acceptance'] = acceptance(manifest, task, base / 'line', base)
                report['arms'][condition][task] = item
                save(report_path, report)
        verify_frozen(plan, manifest_path, model)
        report.update(status='complete', finished=now())
    except Exception as exc:
        report.update(status='campaign_fault', finished=now(), error=type(exc).__name__, detail=str(exc))
        save(report_path, report)
        raise
    save(report_path, report)
    print(json.dumps({'status': report['status'], 'record': str(report_path)}), flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    for name in ('plan', 'run'):
        command = sub.add_parser(name)
        command.add_argument('--manifest', type=Path, default=DEFAULT_MANIFEST)
        command.add_argument('--out', type=Path, required=True)
    confirm = sub.add_parser('_confirm')
    confirm.add_argument('--manifest', type=Path, required=True)
    confirm.add_argument('--task', choices=TASKS, required=True)
    confirm.add_argument('--seated', type=Path, required=True)
    confirm.add_argument('--out', type=Path, required=True)
    confirm.add_argument('--wire-dir', type=Path, required=True)
    cli = sub.add_parser('_cli')
    cli.add_argument('--wire-dir', type=Path, required=True)
    cli.add_argument('arguments', nargs=argparse.REMAINDER)
    seed = sub.add_parser('_seed')
    seed.add_argument('--frozen', type=Path, required=True)
    seed.add_argument('--baseline', type=Path, required=True)
    seed.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.action == 'plan':
        if args.out.exists():
            raise ValueError('campaign:plan_exists')
        save(args.out, campaign_plan(args.manifest))
        print(json.dumps({'status': 'prepared_no_models_called', 'plan': str(args.out.resolve())}))
        return 0
    if args.action == '_confirm':
        with capture_wire(args.wire_dir):
            return confirmation_worker(args.manifest, args.task, args.seated, args.out)
    if args.action == '_cli':
        arguments = args.arguments[1:] if args.arguments[:1] == ['--'] else args.arguments
        sys.argv = [str(CLI), *arguments]
        with capture_wire(args.wire_dir):
            runpy.run_path(str(CLI), run_name='__main__')
        return 0
    if args.action == '_seed':
        return seed_worker(args.frozen, args.baseline, args.out)
    return campaign_run(args.manifest, args.out)


if __name__ == '__main__':
    raise SystemExit(main())
