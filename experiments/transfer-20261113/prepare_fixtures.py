"""Frozen task declarations for a six-recipient matched transfer comparison.

``specifications() -> dict`` contains three related donors, six distinct recipients,
two inverse inapplicability probes and two unrelated same-frame control donors.
``prepare(destination) -> manifest`` seats each open-body form using the real
contract API and writes deterministic briefs/forms/proposed contracts. No live
model or confirmation is invoked; no synthetic confirmation enters these files.
The author identity records this Codex benchmark-authoring call. The campaign
must obtain separate actual local-model confirmation before freezing contracts.

Model inputs contain interface, prose, intent examples and executable premises.
Independent acceptance code/cases live under fixtures/acceptance and are never
read to construct those obligations. Original data is not overwritten unless the
replacement bytes are identical. Manifest paths are relative to fixtures.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path

from uroboros.harness import contract

FORMAT = 'uroboros.transfer-fixtures/1'
AUTHOR_CALL = 'transfer-20261113:Codex:benchmark-intent-authoring'
BOUND = 12
INTEGER_LIST = 'isinstance(values, list) and all(isinstance(value, int) and not isinstance(value, bool) for value in values)'
INTERVAL_LIST = ('isinstance(intervals, list) and all(isinstance(pair, tuple) for pair in intervals) and '
                 'all(isinstance(lo, int) and not isinstance(lo, bool) and isinstance(hi, int) and not isinstance(hi, bool) '
                 'and 0 <= lo <= hi <= 12 for lo, hi in intervals)')
PAIR_LIST = ('isinstance(pairs, list) and all(isinstance(pair, tuple) for pair in pairs) and '
             'all(isinstance(value, int) and not isinstance(value, bool) and isinstance(count, int) and '
             'not isinstance(count, bool) and count > 0 for value, count in pairs)')
SLASH = repr('\\')
ACTIVE = f'(i - len(text[:i].rstrip({SLASH}))) % 2 == 0'
SEPARATOR = f"text[i] == ',' and {ACTIVE}"
INVALID_ESCAPE = f'any(text[i] == {SLASH} and {ACTIVE} and (i + 1 == len(text) or text[i + 1] not in {chr(44) + chr(92)!r}) for i in range(len(text)))'
FIELD_STARTS = f'[0] + [i + 1 for i in range(len(text)) if {SEPARATOR}]'
FIELD_ENDS = f'[i for i in range(len(text)) if {SEPARATOR}] + [len(text)]'
FIELD_LENGTHS = (f'[stop - start - sum(1 for i in range(start, stop) if text[i] == {SLASH} and {ACTIVE}) '
                 f'for start, stop in zip({FIELD_STARTS}, {FIELD_ENDS})]')
RUN_EDGES = '[i for i in range(1, len(values)) if values[i] != values[i - 1]]'
RUN_LENGTHS = f'([stop - start for start, stop in zip([0] + {RUN_EDGES}, {RUN_EDGES} + [len(values)])] if values else [])'
PAIR_SHAPE = ('isinstance(result, list) and all(isinstance(pair, tuple) and len(pair) == 2 and '
              'isinstance(pair[0], int) and not isinstance(pair[0], bool) and isinstance(pair[1], int) and '
              'not isinstance(pair[1], bool) and 0 <= pair[0] < pair[1] <= 12 for pair in result)')
TRAINING_POINTS = {
    'runs': {'relevant': ['[4, 4, 7, 4]', '[5, 6, 5, 6]', '[1]'],
             'unrelated': ['[2, 3, 8, 9]', '[0, 2, 4, 8]', '[0]']},
    'intervals': {'relevant': ['[(1, 4), (3, 7), (7, 9)]', '[(0, 0), (4, 4)]', '[(0, 2), (5, 12)]'],
                  'unrelated': ['[(1, 2), (4, 5), (8, 9)]', '[(1, 2), (6, 7)]', '[(1, 3), (6, 10)]']},
    'escapes': {'relevant': [repr('a\\,b,c'), repr('x\\\\y,'), repr('\\q')],
                'unrelated': [repr('abcdefg'), repr('hijklmn'), repr('xyz')]},
}


def relation(identity, holds, clause):
    return {'id': identity, 'when': [], 'holds': holds, 'clause': clause}


def exact(expression, shape):
    return [relation('definition', 'result == ' + expression, 'The result is exactly the stated mathematical value.'),
            relation('shape', 'raised is not None or (' + shape + ')', 'Return the exact stated Python result types.')]


def escapes():
    return [relation('refused', "(raised == 'ValueError') == (" + INVALID_ESCAPE + ')',
                     'A backslash may escape only comma or backslash, and cannot trail the input.'),
            relation('exception_closed', "raised is None or raised == 'ValueError'",
                     'Valid text returns; only the specified malformed escapes raise ValueError.')]


def interval_relations(uncovered=False):
    predicate = 'not any(lo <= i < hi for lo, hi in intervals)' if uncovered else 'any(lo <= i < hi for lo, hi in intervals)'
    return [relation('returns', 'raised is None', 'Every input in the domain returns.'),
            relation('shape', 'raised is not None or (' + PAIR_SHAPE + ')', 'Return positive-width integer endpoint tuples in [0,12].'),
            relation('ordered_maximal', 'raised is not None or (' + PAIR_SHAPE + ' and all(a[1] < b[0] for a, b in zip(result, result[1:])))',
                     'Intervals are ascending, disjoint, and maximal; touching segments are merged.'),
            relation('coverage', 'raised is not None or (' + PAIR_SHAPE + ' and [i for i in range(12) if any(lo <= i < hi for lo, hi in result)] == '
                     '[i for i in range(12) if ' + predicate + '])', 'The represented half-open integer cells are exactly the stated union or complement.')]


def task(name, family, role, parameter, input_type, output_type, prose, domain, relations, examples, invalid=()):
    return {'name': name, 'family': family, 'role': role, 'parameter': parameter, 'input_type': input_type,
            'output_type': output_type, 'prose': prose, 'domain': domain, 'relations': relations,
            'examples': examples, 'invalid': list(invalid)}


def specifications():
    """Task semantics are authored here; acceptance references do not supply them."""
    rle_prose = ('The input is a list of exact integers, excluding bool. Return one (value, count) tuple for every maximal '
                 'consecutive run, in input order. Counts are positive exact integers. Separated equal values remain '
                 'separate. Empty input returns []. Do not modify the input.')
    rle_shape = ('isinstance(result, list) and all(isinstance(pair, tuple) and len(pair) == 2 and isinstance(pair[0], int) '
                 'and not isinstance(pair[0], bool) and isinstance(pair[1], int) and not isinstance(pair[1], bool) '
                 'and pair[1] > 0 for pair in result)')
    rle_relations = [relation('returns', 'raised is None', 'Every input in the domain returns.'),
                     relation('shape', 'raised is not None or (' + rle_shape + ')', 'Return exact integer value/count tuples.'),
                     relation('expansion', 'raised is not None or (' + rle_shape + ' and [value for value, count in result for i in range(count)] == values)', 'Expanding runs reproduces every input in order.'),
                     relation('maximal', 'raised is not None or (' + rle_shape + ' and all(a[0] != b[0] for a, b in zip(result, result[1:])))', 'Adjacent runs have different values.')]
    interval_prose = ('Input is a list of integer endpoint tuples (lo, hi), with exact integers excluding bool and '
                      '0 <= lo <= hi <= 12. Intervals are half-open [lo, hi); ignore zero-width intervals. '
                      'The fixed universe is [0,12). Do not modify the input. ')
    escape_prose = ('Input may be any Python string. Split conceptually at unescaped commas. A backslash escapes only '
                    'a comma or another backslash; remove the escape backslash and keep the escaped character. '
                    'Preserve empty fields, spaces, Unicode and all other characters. Empty text has one empty field. '
                    'Raise ValueError for an escape of any other character or a trailing backslash. ')
    integer_shape = 'isinstance(result, int) and not isinstance(result, bool)'
    lengths_shape = 'isinstance(result, list) and all(isinstance(value, int) and not isinstance(value, bool) and value >= 0 for value in result)'
    split_shape = 'isinstance(result, list) and len(result) > 0 and all(isinstance(field, str) for field in result)'
    reconstruct = "','.join(field.replace('\\\\', '\\\\\\\\').replace(',', '\\\\,') for field in result) == text"
    rows = [
        task('run_length_encode', 'runs', 'donor', 'values', 'list', 'list', rle_prose, INTEGER_LIST, rle_relations,
             [([], []), ([4, 4, 7, 4], [(4, 2), (7, 1), (4, 1)]), ([5, 6, 5], [(5, 1), (6, 1), (5, 1)]), ([-2, -2, 0], [(-2, 2), (0, 1)])]),
        task('run_lengths', 'runs', 'recipient', 'values', 'list', 'list',
             'Input is a list of exact integers, excluding bool. Return the positive lengths of its maximal consecutive equal-value runs, in their original order. Empty input returns []. Do not modify the input.',
             INTEGER_LIST, exact(RUN_LENGTHS, lengths_shape), [([], []), ([4, 4, 7, 4], [2, 1, 1]), ([5, 6, 5], [1, 1, 1]), ([9, 9, 9], [3])]),
        task('consecutive_run_count', 'runs', 'recipient', 'values', 'list', 'int',
             'Input is a list of exact integers, excluding bool. Return the number of maximal consecutive equal-value runs as an exact int, not bool. Empty input returns 0. Separated equal values form separate runs. Do not modify the input.',
             INTEGER_LIST, exact('(0 if not values else 1 + sum(values[i] != values[i - 1] for i in range(1, len(values))))', integer_shape),
             [([], 0), ([4, 4, 7, 4], 3), ([5, 6, 5], 3), ([9, 9, 9], 1)]),
        task('merge_intervals', 'intervals', 'donor', 'intervals', 'list', 'list', interval_prose + 'Return the union as ascending maximal nonempty endpoint tuples, merging overlapping or touching intervals.',
             INTERVAL_LIST, interval_relations(), [([], []), ([(3, 7), (1, 4), (7, 9)], [(1, 9)]), ([(0, 0), (4, 4)], []), ([(0, 2), (5, 12)], [(0, 2), (5, 12)])]),
        task('uncovered_intervals', 'intervals', 'recipient', 'intervals', 'list', 'list', interval_prose + 'Return exactly the uncovered part of [0,12) as ascending maximal nonempty endpoint tuples. Empty input returns [(0,12)]; full coverage returns [].',
             INTERVAL_LIST, interval_relations(True), [([], [(0, 12)]), ([(3, 7), (1, 4), (7, 9)], [(0, 1), (9, 12)]), ([(0, 0), (4, 4)], [(0, 12)]), ([(0, 2), (5, 12)], [(2, 5)]), ([(0, 12)], [])]),
        task('covered_length', 'intervals', 'recipient', 'intervals', 'list', 'int', interval_prose + 'Return the length of the covered union as an exact int, not bool. Do not double-count overlaps. Empty input returns 0.',
             INTERVAL_LIST, exact('sum(any(lo <= i < hi for lo, hi in intervals) for i in range(12))', integer_shape),
             [([], 0), ([(3, 7), (1, 4), (7, 9)], 8), ([(0, 0), (4, 4)], 0), ([(0, 2), (5, 12)], 9), ([(0, 12)], 12)]),
        task('split_escaped', 'escapes', 'donor', 'text', 'str', 'list', escape_prose + 'Return the decoded fields as a nonempty list of strings.',
             'isinstance(text, str)', escapes() + [relation('shape', 'raised is not None or (' + split_shape + ')', 'Return a nonempty list of strings.'),
             relation('reconstruction', 'raised is not None or (' + split_shape + ' and ' + reconstruct + ')', 'Escaping the decoded fields and joining with commas reconstructs exactly the input.')],
             [('', ['']), (',,', ['', '', '']), ('a\\,b,c', ['a,b', 'c']), ('x\\\\y,', ['x\\y', ''])], ['\\q', 'tail\\', '\\\\\\']),
        task('field_count', 'escapes', 'recipient', 'text', 'str', 'int', escape_prose + 'Return the number of decoded fields as an exact int, not bool.',
             'isinstance(text, str)', escapes() + exact(f'1 + sum(1 for i in range(len(text)) if {SEPARATOR})', integer_shape),
             [('', 1), (',,', 3), ('a\\,b,c', 2), ('x\\\\y,', 2)], ['\\q', 'tail\\', '\\\\\\']),
        task('field_lengths', 'escapes', 'recipient', 'text', 'str', 'list', escape_prose + 'Return a list of the lengths of decoded fields, in order, counting Python string characters. Each length is an exact int, not bool.',
             'isinstance(text, str)', escapes() + exact(FIELD_LENGTHS, lengths_shape),
             [('', [0]), (',,', [0, 0, 0]), ('a\\,b,c', [3, 1]), ('x\\\\y,', [3, 0]), ('λ,🙂', [1, 1])], ['\\q', 'tail\\', '\\\\\\']),
        task('decode_runs', 'runs', 'inverse_probe', 'pairs', 'list', 'list',
             'Input is a list of (value, count) tuples, with exact integer values and positive exact integer counts, excluding bool. Expand each tuple into count copies of value, concatenating in input order. Empty input returns []. Do not modify the input.',
             PAIR_LIST, exact('[value for value, count in pairs for i in range(count)]', 'isinstance(result, list) and all(isinstance(value, int) and not isinstance(value, bool) for value in result)'),
             [([], []), ([(4, 2), (7, 1), (4, 1)], [4, 4, 7, 4]), ([(-2, 3)], [-2, -2, -2])]),
        task('join_escaped', 'escapes', 'inverse_probe', 'fields', 'list', 'str',
             'Input is a list of strings. Escape every comma and backslash within each field by prefixing one backslash, then join encoded fields with unescaped commas. Preserve every other character exactly. Empty list returns empty text. Do not modify the input.',
             'isinstance(fields, list) and all(isinstance(field, str) for field in fields)',
             exact("','.join(field.replace('\\\\', '\\\\\\\\').replace(',', '\\\\,') for field in fields)", 'isinstance(result, str)'),
             [([], ''), ([''], ''), (['a,b', 'c'], 'a\\,b,c'), (['x\\y', ''], 'x\\\\y,')]),
        task('list_length', 'unrelated', 'sham_donor', 'items', 'list', 'int',
             'Input is any list. Return its number of elements as an exact int, not bool. Do not inspect element values or modify the input.',
             'isinstance(items, list)', exact('len(items)', integer_shape), [([], 0), ([2, 8, 8], 3), ([(1, 2), (7, 10)], 2)]),
        task('character_count', 'unrelated', 'sham_donor', 'text', 'str', 'int',
             'Input is any Python string. Return its length in Python string characters as an exact int, not bool. Commas and backslashes are ordinary characters and have no escape meaning.',
             'isinstance(text, str)', exact('len(text)', integer_shape), [('', 0), ('a\\,b', 4), ('λ🙂', 2), ('\\q', 2)]),
    ]
    return {row['name']: row for row in rows}


def intent_source(spec):
    name = spec['name']
    lines = [f'def test_{name}_required_examples():']
    for value, expected in spec['examples']:
        lines.append(f'    assert {name}({value!r}) == {expected!r}')
    lines += ['', f'def test_{name}_types_and_preservation():']
    value, _ = spec['examples'][-1]
    lines += [f'    value = {value!r}', f'    before = {value!r}', f'    result = {name}(value)',
              '    assert value == before', f'    assert type(result) is {spec["output_type"]}']
    if spec['output_type'] == 'list':
        element_type = 'tuple' if name in ('run_length_encode', 'merge_intervals', 'uncovered_intervals') else 'str' if name == 'split_escaped' else 'int'
        lines.append(f'    assert all(type(element) is {element_type} for element in result)')
    if spec['invalid']:
        lines += ['', f'def test_{name}_refuses_malformed_escapes():']
        for value in spec['invalid']:
            lines += ['    with pytest.raises(ValueError):', f'        {name}({value!r})']
    return '\n'.join(lines) + '\n'


def form(spec):
    name, parameter = spec['name'], spec['parameter']
    declaration = ast.parse(f'def {name}({parameter}: {spec["input_type"]}) -> {spec["output_type"]}: pass').body[0]
    assert isinstance(declaration, ast.FunctionDef)
    signature = {'args': contract.json_from_ast(declaration.args)[1], 'returns': contract.json_from_ast(declaration.returns)[1], 'decorator_list': []}
    operations = [{'category': 'BOUNDARY', 'what': 'Empty, adjacent, repeated and delimiter boundaries follow the stated task.'},
                  {'category': 'OUTPUT', 'what': 'Return the exact specified value, order and Python types.'}]
    if spec['input_type'] == 'list':
        operations.append({'category': 'STATE', 'what': 'Do not modify the input list.'})
    if spec['invalid']:
        operations.append({'category': 'EXCEPTION', 'what': 'Only the specified malformed escapes raise ValueError.'})
    relations = list(spec['relations'])
    if spec['input_type'] == 'list':
        relations.append(relation('unchanged', f'after.{parameter} == {parameter}', 'Do not modify the input list.'))
    return {'format': contract.FORMAT, 'path': name + '.py', 'doc': spec['prose'], 'imports': [], 'objects': [],
            'test_imports': ['import pytest', f'from {name} import {name}'], 'body': [{
                'function': name, 'doc': {'prose': spec['prose'], 'operations': operations},
                'intent_test': {'source': intent_source(spec),
                                'covers': [{'category': item['category']} for item in operations if item['category'] != 'OUTPUT'] +
                                          [{'category': 'OUTPUT', 'operator': kind} for kind in ('const', 'empty', 'drop', 'dup', 'perm', '±1', 'raise')]},
                'objects': [], 'combines': [], 'signature': None, 'code': None, 'domain': spec['domain'],
                'ast_template': {'signature': signature, 'code': {'$slot': 'body'}, 'choices': {}, 'holes': {'body': 'body'}},
                'premises': {'status': 'proposed', 'inputs': {parameter: spec['input_type']}, 'relations': relations,
                             'authored': {'kind': 'model', 'model': 'Codex', 'call': AUTHOR_CALL + ':' + name}},
            }], 'detective': ['regime', 'audit']}


def write_exact(path, data):
    if path.exists() and path.read_bytes() != data:
        raise ValueError('fixtures:existing_bytes_differ:' + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def prepare(destination):
    root = Path(destination)
    manifest = {'format': FORMAT, 'authoring': {'model': 'Codex', 'call': AUTHOR_CALL, 'standing': 'proposed benchmark intent'},
                'preparation_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'confirmation': 'No frozen fixture contains confirmation. The campaign must record an actual separate local-model confirmation.',
                'separation': 'Only briefs, forms and proposed contracts are model inputs. Acceptance source, generated cases, feasibility tests and receipts are held out.',
                'families': {'runs': {'donor': 'run_length_encode', 'recipients': ['run_lengths', 'consecutive_run_count'], 'sham_donor': 'list_length'},
                             'intervals': {'donor': 'merge_intervals', 'recipients': ['uncovered_intervals', 'covered_length'], 'sham_donor': 'list_length'},
                             'escapes': {'donor': 'split_escaped', 'recipients': ['field_count', 'field_lengths'], 'sham_donor': 'character_count'}},
                'inverse_probes': {'decode_runs': 'Nonempty integer-list donor points are outside tuple/count domain; [] is the explicit intersection.',
                                   'join_escaped': 'One str versus one list is a different coarse frame; no points map.'},
                'sham_boundary': 'Unrelated same-frame donor points remain visible and may help. No zero-utility or hidden-padding claim.',
                'tasks': {}, 'acceptance': {}}
    training = {'standing': 'predeclared experiment training inputs, not autonomous selections or expected answers',
                'families': TRAINING_POINTS,
                'separation': 'Every acceptance task excludes these exact input values. Freeze before any model calls; observe actual donor candidates and retain only resolved current-premise judgments.'}
    training_data = (json.dumps(training, indent=2, ensure_ascii=False) + '\n').encode()
    write_exact(root / 'training_points.json', training_data)
    manifest['training_points'] = {'path': 'training_points.json', 'sha256': hashlib.sha256(training_data).hexdigest()}
    for name, spec in specifications().items():
        proposed = form(spec)
        status, seated = contract.seat_contract(proposed)
        verdict = contract.contract_verdict(seated)
        if status != 'ok' or verdict != 'ok':
            raise ValueError('fixtures:seat:' + name + ':' + status + ':' + verdict)
        files = {'brief': ('briefs/' + name + '.txt', f'Implement {name}({spec["parameter"]}: {spec["input_type"]}) -> {spec["output_type"]}.\n\n{spec["prose"]}\n'),
                 'form': ('forms/' + name + '.json', json.dumps(proposed, indent=2, ensure_ascii=False) + '\n'),
                 'contract': ('contracts/' + name + '.json', json.dumps(seated, indent=2, ensure_ascii=False) + '\n')}
        records = {}
        for kind, (relative, text) in files.items():
            data = text.encode()
            write_exact(root / relative, data)
            records[kind] = {'path': relative, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
        manifest['tasks'][name] = {'family': spec['family'], 'role': spec['role'], 'input_type': spec['input_type'], 'files': records}
    for path in sorted((root / 'acceptance').glob('*.py')):
        manifest['acceptance'][path.name] = {'path': str(path.relative_to(root)), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    write_exact(root / 'manifest.json', (json.dumps(manifest, indent=2, ensure_ascii=False) + '\n').encode())
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(__file__).with_name('fixtures'))
    args = parser.parse_args()
    manifest = prepare(args.out)
    print(json.dumps({'out': str(args.out), 'tasks': len(manifest['tasks']), 'recipients': sum(row['role'] == 'recipient' for row in manifest['tasks'].values())}))


if __name__ == '__main__':
    main()
