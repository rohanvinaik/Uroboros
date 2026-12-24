"""Replay launcher: verify frozen bytes, then rebind paths in a new campaign basis.

verify imports no product and calls no model. plan only prepares local metadata.
run executes the frozen campaign. No algorithm, prompt, budget, model profile,
confirmation rule, evidence rule or held-out case is changed by this adapter.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
BINDINGS = 'UROBOROS_CAMPAIGN_REPLAY_BINDINGS'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def verify():
    manifest = read(PACKAGE / 'manifest.json')
    for relative, item in manifest['files'].items():
        path = (PACKAGE / relative).resolve()
        if not path.is_relative_to(PACKAGE) or sha(path) != item['sha256']:
            raise ValueError('replay:package_changed:' + relative)
    plan = read(PACKAGE / 'receipts/plan.original.json')
    original = read(PACKAGE / 'receipts/inputs.original.json')
    if plan['inputs'] != original or sha(PACKAGE / 'receipts/inputs.original.json') != plan['manifest_sha256']:
        raise ValueError('replay:original_receipt_mismatch')
    frozen = PACKAGE / 'run_campaign.py'
    if sha(frozen) != manifest['original_basis']['runner_sha256']:
        raise ValueError('replay:runner_changed')
    return manifest


def absolute_inputs():
    inputs = read(PACKAGE / 'inputs.relative.json')
    for task in inputs['model_inputs']:
        for key in ('original', 'framed'):
            inputs['model_inputs'][task][key] = str((PACKAGE / inputs['model_inputs'][task][key]).resolve())
        controlled = inputs['controlled_model_inputs'][task]
        controlled['form'] = str((PACKAGE / controlled['form']).resolve())
        inputs['held_out'][task] = str((PACKAGE / inputs['held_out'][task]).resolve())
    return inputs


def instrument(bindings):
    """Load the unchanged runner; rebinding is limited to filesystem locations."""
    repository = Path(bindings['repository']).resolve()
    owned = Path(bindings['owned_run']).resolve()
    if not PACKAGE.is_relative_to(repository):
        raise ValueError('replay:package_must_be_inside_repository')
    if Path(sys.prefix).resolve() != (repository / '.venv').resolve():
        raise ValueError('replay:use_repository_interpreter')
    if not owned.is_file():
        raise ValueError('replay:owned_run_missing')
    sys.path[:0] = [str(repository), str(repository.parent / 'Detective'), str(repository.parent / 'Wesker')]
    frozen = PACKAGE / 'run_campaign.py'
    spec = importlib.util.spec_from_file_location('_frozen_campaign', frozen)
    if spec is None or spec.loader is None:
        raise ValueError('replay:runner_unloadable')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT, module.OWNED = repository, owned
    module.PYTHON, module.CLI = repository / '.venv/bin/python', repository / '.venv/bin/uroboros'
    module.SCRIPT = Path(__file__).resolve()  # child workers re-enter these same path bindings
    original_snapshot = module.source_snapshot

    def source_snapshot():
        measured = original_snapshot()
        measured['files'][str(frozen.relative_to(repository))] = sha(frozen)
        measured['files'][str((PACKAGE / 'manifest.json').relative_to(repository))] = sha(PACKAGE / 'manifest.json')
        measured['sha256'] = hashlib.sha256(module.repair.candidate_key(measured['files']).encode()).hexdigest()
        return measured

    module.source_snapshot = source_snapshot
    return module


def main():
    package = verify()
    if sys.argv[1:2] and sys.argv[1] in ('_cli', '_confirm', '_seed'):
        module = instrument(json.loads(os.environ[BINDINGS]))
        return module.main()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('verify', 'plan', 'run'))
    parser.add_argument('--repository', type=Path)
    parser.add_argument('--owned-run', type=Path)
    parser.add_argument('--workspace', type=Path, help='new directory for relocated inputs, basis and plan/run outputs')
    args = parser.parse_args()
    if args.action == 'verify':
        print(json.dumps({'status': 'verified', 'files': len(package['files']), 'original_basis': package['original_basis']}))
        return 0
    if args.repository is None or args.owned_run is None or args.workspace is None:
        parser.error('plan/run require --repository, --owned-run and --workspace')
    bindings = {'repository': str(args.repository.resolve()), 'owned_run': str(args.owned_run.resolve())}
    module = instrument(bindings)
    workspace = args.workspace.resolve()
    workspace.mkdir(parents=True)
    inputs = workspace / 'inputs.resolved.json'
    module.save(inputs, absolute_inputs())
    module.manifest_at(inputs)  # verifies all copied model inputs and held-out hashes
    module.save(workspace / 'replay-basis.json', {
        'format': 'uroboros.campaign-replay/1', 'status': 'new_execution_basis',
        'original_basis': package['original_basis'], 'bindings': bindings,
        'launcher_sha256': sha(__file__), 'frozen_runner_sha256': sha(PACKAGE / 'run_campaign.py'),
        'package_manifest_sha256': sha(PACKAGE / 'manifest.json'),
        'resolved_inputs_sha256': sha(inputs),
        'differences': ['absolute filesystem paths', 'launcher and its source fingerprint',
                        'fresh run identities, local runtime/engine state and model metadata recorded by the runner'],
        'results': 'Not included; the original receipt is provenance, not a replay outcome.',
    })
    os.environ[BINDINGS] = json.dumps(bindings)
    output = workspace / ('plan.json' if args.action == 'plan' else 'run')
    sys.argv = [str(__file__), args.action, '--manifest', str(inputs), '--out', str(output)]
    return module.main()


if __name__ == '__main__':
    raise SystemExit(main())
