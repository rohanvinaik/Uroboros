"""Independent acceptance CLI: TASK MODULE.py --receipt NEW.json; TASK --describe.

This controller never imports candidate code. A bounded worker loads the exact
module inside the existing OS sandbox. Missing sandbox, timeout, load failure or
malformed worker output is unresolved. Acceptance is finite observational evidence,
not mutation admission, and is never sent to a model or used to create seed rules.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import cases as independent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def description(task, cases):
    serialized = [{'class': case['class'], 'args': repr(case['args']), 'expected': repr(case.get('expected')),
                   'raises': case.get('raises')} for case in cases]
    return {'task': task, 'case_count': len(cases), 'classes': dict(Counter(case['class'] for case in cases)),
            'cases_sha256': hashlib.sha256(json.dumps(serialized, sort_keys=True).encode()).hexdigest(),
            'scope': 'Finite bounded exhaustive, seeded and boundary cases. Declared training arguments excluded. No universal-correctness claim.'}


def check(task, function, cases):
    groups, failures = {}, []
    for index, case in enumerate(cases):
        group = groups.setdefault(case['class'], {'checked': 0, 'passed': 0, 'failed': 0})
        group['checked'] += 1
        arguments = copy.deepcopy(case['args'])
        before = copy.deepcopy(arguments)
        actual, error = None, None
        try:
            actual = function(*arguments)
        except Exception as caught:  # noqa: BLE001 -- arbitrary candidate exceptions are measured outcomes
            error = caught
        issues = []
        if independent.typed(arguments) != independent.typed(before):
            issues.append('input_modified')
        if case.get('raises'):
            if type(error).__name__ != case['raises']:
                issues.append('expected_' + case['raises'])
        elif error is not None:
            issues.append('unexpected_exception')
        elif not independent.shape(task, actual):
            issues.append('result_type')
        elif independent.typed(actual) != independent.typed(case['expected']):
            issues.append('result_value')
        group['failed' if issues else 'passed'] += 1
        if issues and len(failures) < 20:
            failures.append({'index': index, 'class': case['class'], 'issues': issues, 'args': repr(before),
                             'expected': repr(case.get('expected')), 'expected_exception': case.get('raises'),
                             'actual': repr(actual), 'exception': type(error).__name__ if error else None,
                             'detail': str(error) if error else None})
    failed = sum(group['failed'] for group in groups.values())
    return {'outcome': 'passed' if not failed else 'failed', 'classes': groups,
            'total': {'checked': len(cases), 'passed': len(cases) - failed, 'failed': failed},
            'failures': failures, 'omitted_failure_details': max(0, failed - len(failures))}


def worker(task, source, cases):
    try:
        with contextlib.redirect_stdout(sys.stderr):
            spec = importlib.util.spec_from_file_location('transfer_acceptance_candidate', source)
            if spec is None or spec.loader is None:
                raise ValueError('candidate_unloadable')
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return check(task, getattr(module, task), cases)
    except Exception as error:  # noqa: BLE001 -- the isolated candidate loader returns a named unresolved state
        return {'outcome': 'unresolved', 'code': 'candidate_load_failed', 'exception': type(error).__name__, 'detail': str(error)}


def isolated(task, source, script):
    from uroboros.harness import detective

    if detective.sandbox_state() != 'sandboxed':
        return {'outcome': 'unresolved', 'code': 'sandbox_unavailable'}
    with tempfile.TemporaryDirectory(prefix='uroboros-transfer-acceptance-') as temporary:
        command = detective.sandboxed([sys.executable, '-B', str(script), task, str(source), '--worker'], Path(temporary))
        try:
            done = subprocess.run(command, cwd=temporary, text=True, capture_output=True, timeout=60, check=False)
            result = json.loads(done.stdout)
            if done.returncode or not isinstance(result, dict) or result.get('outcome') not in ('passed', 'failed', 'unresolved'):
                raise ValueError('worker_result_invalid')
            return {**result, 'worker': {'returncode': done.returncode, 'stderr': done.stderr}}
        except subprocess.TimeoutExpired:
            return {'outcome': 'unresolved', 'code': 'acceptance_timeout'}
        except (OSError, ValueError) as error:
            return {'outcome': 'unresolved', 'code': 'acceptance_worker_failed', 'detail': str(error)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task', choices=independent.TASKS)
    parser.add_argument('source', nargs='?', type=Path)
    parser.add_argument('--receipt', type=Path)
    parser.add_argument('--describe', action='store_true')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    cases = list(independent.cases(args.task))
    described = description(args.task, cases)
    if args.describe:
        print(json.dumps(described, indent=2))
        return 0
    if args.source is None:
        parser.error('MODULE.py is required unless --describe is used')
    source = args.source.resolve()
    if args.worker:
        print(json.dumps(worker(args.task, source, cases)))
        return 0
    if args.receipt is None or args.receipt.exists():
        parser.error('--receipt must name a new file')
    from uroboros.harness import detective

    script = Path(__file__).resolve()
    receipt = {**described, 'timestamp_utc': datetime.now(UTC).isoformat(),
               'source': str(source), 'source_sha256': sha(source), 'script_sha256': sha(script),
               'cases_source_sha256': sha(independent.__file__), 'training_points_sha256': sha(script.parents[1] / 'training_points.json'),
               'runtime': {'executable': sys.executable, 'version': sys.version}, 'sandbox': detective.sandbox_state(),
               'invocation': {'argv': sys.orig_argv, 'cwd': str(Path.cwd())}}
    receipt.update(isolated(args.task, source, script))
    if sha(source) != receipt['source_sha256']:
        receipt.update(outcome='unresolved', code='source_changed_during_acceptance')
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'outcome': receipt['outcome'], 'total': receipt.get('total'), 'code': receipt.get('code'), 'receipt': str(args.receipt)}))
    return 0 if receipt['outcome'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
