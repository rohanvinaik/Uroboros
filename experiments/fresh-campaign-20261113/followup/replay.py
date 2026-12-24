"""Relocate the frozen follow-up without rewriting its inputs or provenance.

verify uses only the standard library and never calls a model, product checker,
or external engine. run creates a new execution basis, then delegates the exact
four-arm instrument. Original confirmation paths are validated as provenance,
not replaced in the original receipts. Only filesystem bindings and receipt
path comparison differ; current premise checks remain the frozen runner's checks.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
TRACKED = Path('experiments/fresh-campaign-20261113/followup')


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def local(root, relative):
    if not isinstance(relative, str) or not relative:
        raise ValueError('followup_replay:invalid_path')
    part = Path(relative)
    if part.is_absolute() or part.as_posix() != relative or any(piece in ('.', '..') for piece in part.parts):
        raise ValueError('followup_replay:invalid_path')
    path = root / part
    if path == root or not path.resolve().is_relative_to(root):
        raise ValueError('followup_replay:foreign_path')
    if any(item.is_symlink() for item in [path, *path.parents] if item.is_relative_to(root)):
        raise ValueError('followup_replay:symlink')
    if not path.is_file():
        raise ValueError('followup_replay:missing_file:' + relative)
    return path


def verify(repository):
    """Validate all packaged bytes and original provenance, without imports."""
    manifest = read(PACKAGE / 'manifest.json')
    if manifest.get('format') != 'uroboros.followup-package/1':
        raise ValueError('followup_replay:manifest_format')
    actual = {p.relative_to(PACKAGE).as_posix() for p in PACKAGE.rglob('*')
              if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
    if actual != set(manifest['files']) | {'manifest.json'}:
        raise ValueError('followup_replay:file_set_changed')
    for relative, record in manifest['files'].items():
        if sha(local(PACKAGE, relative)) != record['sha256']:
            raise ValueError('followup_replay:package_changed:' + relative)
    parent = repository / 'experiments/fresh-campaign-20261113'
    for relative, expected in manifest['parent_dependencies'].items():
        if sha(local(parent, relative)) != expected:
            raise ValueError('followup_replay:parent_changed:' + relative)
    for task, entry in manifest['tasks'].items():
        frozen = local(PACKAGE, entry['packaged']['source'])
        confirmed = local(PACKAGE, entry['packaged']['confirmed'])
        receipt = read(local(PACKAGE, entry['packaged']['confirmation']))
        if frozen.read_bytes() != confirmed.read_bytes() or sha(frozen) != entry['sha256']:
            raise ValueError('followup_replay:contract_bytes_changed:' + task)
        if receipt.get('status') != 'confirmed' or receipt.get('contract_sha256') != entry['sha256']:
            raise ValueError('followup_replay:original_receipt_changed:' + task)
        if receipt.get('contract') != entry['original']['confirmed']:
            raise ValueError('followup_replay:original_path_changed:' + task)
    return manifest


def relocated_inputs(runner, manifest, helper, out):
    """Original fixed-input checks, with explicit old-path/new-file separation.

    The original receipt's contract path must equal its recorded original path.
    The files loaded here live at the packaged paths and must have the same bytes.
    No receipt field, contract, premise, confirmation identity or request changes.
    """
    from uroboros.harness import premises

    result = {}
    for task in runner.TASKS:
        entry = manifest['tasks'][task]
        frozen = local(PACKAGE, entry['packaged']['source'])
        confirmed = local(PACKAGE, entry['packaged']['confirmed'])
        receipt_path = local(PACKAGE, entry['packaged']['confirmation'])
        receipt = read(receipt_path)
        if (sha(frozen) != runner.FIXED[task] or frozen.read_bytes() != confirmed.read_bytes()
                or receipt['status'] != 'confirmed' or receipt['contract_sha256'] != runner.FIXED[task]
                or receipt['contract'] != entry['original']['confirmed']):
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
            rows = [row for row in receipt['confirmations'] if row['function'] == name]
            if standing != 'known' or len(rows) != 1 or rows[0]['identity'] != identity or rows[0]['decision']['decision'] != 'confirm':
                raise ValueError('followup:fixed_premises_unready:' + name)
            functions[name] = {'state': standing, 'identity': identity}
        destination = out / 'inputs' / (task + '.json')
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(frozen.read_bytes())
        result[task] = {'source': str(frozen), 'confirmed': str(confirmed), 'copy': str(destination),
                        'sha256': runner.FIXED[task], 'functions': functions,
                        'confirmation': str(receipt_path), 'confirmation_sha256': sha(receipt_path),
                        'original_paths': entry['original'],
                        'basis': 'relocated_byte_identical_input; original confirmation retained'}
    return result


def instrument(repository, manifest):
    """Bind the frozen runner to this installed package; no execution occurs."""
    if PACKAGE != (repository / TRACKED).resolve():
        raise ValueError('followup_replay:install_at_manifest_location')
    if Path(sys.prefix).resolve() != (repository / '.venv').resolve():
        raise ValueError('followup_replay:use_repository_interpreter')
    spec = importlib.util.spec_from_file_location('_frozen_followup', PACKAGE / 'run_followup.py')
    if spec is None or spec.loader is None:
        raise ValueError('followup_replay:instrument_unavailable')
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    runner.ROOT = repository
    runner.PACKAGE = repository / 'experiments/fresh-campaign-20261113'
    runner.PILOT = PACKAGE / 'inputs'
    runner.fixed_inputs = lambda helper, out: relocated_inputs(runner, manifest, helper, out)
    original_snapshot = runner.snapshot

    def snapshot(helper, inputs):
        measured = original_snapshot(helper, inputs)
        for relative in [*manifest['files'], 'manifest.json']:
            path = local(PACKAGE, relative)
            measured['files'][str(path)] = sha(path)
        return measured

    runner.snapshot = snapshot
    return runner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('verify', 'run'))
    parser.add_argument('--repository', type=Path, default=PACKAGE.parents[2])
    parser.add_argument('--workspace', type=Path, help='new owned directory; execution goes in its run/ child')
    args = parser.parse_args()
    repository = args.repository.resolve()
    manifest = verify(repository)
    if args.action == 'verify':
        print(json.dumps({'status': 'verified', 'files': len(manifest['files']), 'model_calls': 0,
                          'original_paths_preserved': True, 'tasks': manifest['tasks']}))
        return 0
    if args.workspace is None:
        parser.error('run requires --workspace NEW_DIRECTORY')
    runner = instrument(repository, manifest)
    workspace = args.workspace.resolve()
    if not workspace.is_relative_to(repository / '.detective'):
        raise ValueError('followup_replay:workspace_must_be_under_detective')
    workspace.mkdir(parents=True, exist_ok=False)
    runner.save(workspace / 'replay-basis.json', {
        'format': 'uroboros.followup-replay/1', 'status': 'new_execution_basis',
        'repository': str(repository), 'package': str(PACKAGE),
        'launcher_sha256': sha(__file__), 'manifest_sha256': sha(PACKAGE / 'manifest.json'),
        'frozen_runner_sha256': sha(PACKAGE / 'run_followup.py'), 'frozen_plan_sha256': sha(PACKAGE / 'PLAN.md'),
        'original_basis': manifest['original_basis'], 'task_path_bindings': manifest['tasks'],
        'changes': ['packaged byte-identical input and historical model paths',
                    'original receipt paths checked against recorded original paths instead of relocated paths',
                    'adapter and package bytes added to source drift fingerprint',
                    'fresh runtime, source, model metadata and call identities recorded by the unchanged runner'],
        'unchanged': ['contract bytes and confirmation identities', 'intent and request contents',
                      'four-run order and options', 'acceptance instrument and delivery gate', 'wire observation'],
        'outcomes': 'This is a new execution; original confirmation and model receipts remain historical provenance.'})
    return runner.run(workspace / 'run')


if __name__ == '__main__':
    raise SystemExit(main())
