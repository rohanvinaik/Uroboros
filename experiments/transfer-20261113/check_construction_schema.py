"""Zero-model check of actual construction forms through the installed converter.

The supplied native probe owns schema conversion and character-level grammar
acceptance. This checks a finite adversarial census, not tokenizer sampling,
Python validity, model capability, or correctness. All inputs and raw outputs
are retained. A new output directory is mandatory.
"""

import argparse
import copy
import hashlib
import json
import subprocess
from pathlib import Path

from uroboros.harness import inquiry_schema, local_calls

ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=1, ensure_ascii=False) + '\n')


def forms():
    unit = json.loads((Path(__file__).parent / 'fixtures/contracts/covered_length.json').read_text())
    name = unit['body'][0]['function']
    hole = next(iter(unit['body'][0]['ast_template']['holes']))
    yield 'body', inquiry_schema.request(unit, name)['form'], [hole], []
    excluded = [{hole: 'return 0'}, {hole: 'return "雪\\\\"'}]
    yield 'body-pruned', inquiry_schema.request(unit, name, construction_exclusions=excluded)['form'], [hole], excluded
    unit = copy.deepcopy(unit)
    template = unit['body'][0]['ast_template']
    template['code'] = [{'_type': 'Return', 'value': {'_type': 'BinOp', 'left': {'$slot': 'left'},
                                                  'op': 'Add', 'right': {'$slot': 'right'}}}]
    template['holes'] = {'left': 'expr', 'right': 'expr'}
    excluded = [{'left': '0', 'right': '1'}, {'left': '1', 'right': '0'}]
    yield 'correlated', inquiry_schema.request(unit, name, construction_exclusions=excluded)['form'], ['left', 'right'], excluded


def cases(form, holes, excluded):
    values = ['0', '1', 'return 0', 'return "雪\\\\"', 'return "quoted"\n', 'x' * 4096, 'x' * 4097]
    rows = []

    def add(label, fragments):
        value = {'operation': 'construct', 'holes': fragments, 'claim': '', 'revision_of': None}
        rows.append({'id': label, 'json': json.dumps(value, ensure_ascii=False, separators=(',', ':')),
                     'expected': local_calls.matches(value, form)})

    for index, value in enumerate(values):
        add('value-' + str(index), {hole: value for hole in holes})
    for index, fragments in enumerate(excluded):
        add('excluded-' + str(index), fragments)
        for hole in holes:
            add('changed-' + str(index) + '-' + hole, {**fragments, hole: fragments[hole] + ' '})
    add('missing', {})
    add('extra', {**{hole: '0' for hole in holes}, 'unknown': '0'})
    add('null', {hole: None for hole in holes})
    if len(holes) == 2:
        for left in ('0', '1', '2'):
            for right in ('0', '1', '2'):
                add('tuple-' + left + right, {'left': left, 'right': right})
    return rows


def run(out, probe):
    out, probe = Path(out).resolve(), Path(probe).resolve()
    out.mkdir(parents=True, exist_ok=False)
    libraries = [Path('/opt/homebrew/opt/llama.cpp/lib/libllama-common.dylib'),
                 Path('/opt/homebrew/opt/llama.cpp/lib/libllama.dylib')]
    native = {'probe': str(probe), 'probe_sha256': digest(probe), 'libs': {str(path): digest(path) for path in libraries}}
    production = {str(path): digest(path) for path in sorted((ROOT / 'uroboros/harness').glob('*.py'))}
    records: list[dict] = []
    for name, form, holes, excluded in forms():
        samples = cases(form, holes, excluded)
        request = {'schema': form, 'samples': samples}
        save(out / (name + '.request.json'), request)
        completed = subprocess.run([str(probe)], input=json.dumps(request), capture_output=True, text=True, timeout=60, check=False)
        (out / (name + '.stdout.json')).write_text(completed.stdout)
        (out / (name + '.stderr.txt')).write_text(completed.stderr)
        actual = json.loads(completed.stdout)['samples'] if completed.returncode == 0 else []
        expected = {row['id']: row['expected'] for row in samples}
        census = [row.get('id') for row in actual] == [row['id'] for row in samples]
        mismatches = [row for row in actual if row.get('accepted') is not expected.get(row.get('id'))]
        records.append({'name': name, 'cases': len(samples), 'exit': completed.returncode, 'census': census,
                        'warnings': bool(completed.stderr), 'mismatches': mismatches})
    stable = production == {path: digest(path) for path in production}
    stable = stable and native['libs'] == {path: digest(path) for path in native['libs']} and native['probe_sha256'] == digest(probe)
    passed = stable and all(row['exit'] == 0 and row['census'] and not row['warnings'] and not row['mismatches'] for row in records)
    receipt = {'status': 'passed' if passed else 'failed', 'model_calls': 0, 'native': native,
               'production_files': production, 'stable': stable, 'results': records,
               'cases': sum(row['cases'] for row in records), 'mismatches': sum(len(row['mismatches']) for row in records),
               'scope': 'Finite character-grammar checks; no server, tokenizer or candidate execution.',
               'artifacts': {str(path): digest(path) for path in sorted(out.iterdir()) if path.is_file()}}
    save(out / 'receipt.json', receipt)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--probe', required=True)
    args = parser.parse_args()
    result = run(args.out, args.probe)
    print(json.dumps({key: result[key] for key in ('status', 'cases', 'mismatches', 'model_calls')}))
    raise SystemExit(0 if result['status'] == 'passed' else 1)
