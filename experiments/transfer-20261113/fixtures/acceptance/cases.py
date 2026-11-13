"""Independent finite acceptance: no premises, generated tests or model context read.

Runs use itertools.groupby; interval answers use a twelve-cell occupancy set;
valid escaped text is generated from known fields, so decoding cannot supply its
own expected answer. Invalid strings are constructed at token boundaries.
Declared training arguments are excluded by exact typed literal identity.
"""

from __future__ import annotations

import ast
import itertools
import json
import random
from pathlib import Path

TASKS = ('run_length_encode', 'run_lengths', 'consecutive_run_count', 'merge_intervals',
         'uncovered_intervals', 'covered_length', 'split_escaped', 'field_count', 'field_lengths',
         'decode_runs', 'join_escaped', 'list_length', 'character_count')
FAMILIES = {'runs': TASKS[:3], 'intervals': TASKS[3:6], 'escapes': TASKS[6:9]}


def typed(value):
    """Python literal identity keeps bool/int/float and tuple/list distinct."""
    if isinstance(value, (list, tuple)):
        return (type(value).__name__, tuple(typed(item) for item in value))
    if isinstance(value, dict):
        return ('dict', tuple(sorted((typed(key), typed(item)) for key, item in value.items())))
    return (type(value).__name__, repr(value))


def excluded():
    training = json.loads(Path(__file__).parents[1].joinpath('training_points.json').read_text())
    return {typed(ast.literal_eval(literal)) for family in training['families'].values()
            for group in family.values() for literal in group}


def encode(fields):
    return ','.join(''.join('\\' + char if char in ',\\' else char for char in field) for field in fields)


def runs(values):
    return [(value, len(list(group))) for value, group in itertools.groupby(values)]


def intervals(occupied):
    answer = []
    for _, grouped in itertools.groupby(enumerate(sorted(occupied)), key=lambda item: item[1] - item[0]):
        cells = [item[1] for item in grouped]
        answer.append((cells[0], cells[-1] + 1))
    return answer


def run_cases():
    for size in range(6):
        for values in itertools.product((-1, 0, 2), repeat=size):
            yield 'bounded_exhaustive_lists', list(values)
    rng = random.Random(2026111301)
    for _ in range(300):
        yield 'seeded_integer_lists', [rng.randrange(-5, 6) for _ in range(rng.randrange(41))]
    for values in ([], [17], [9] * 128, [-4, 7] * 64, [2**70, 2**70, -(2**70), 2**70], list(range(80))):
        yield 'run_boundaries', values


def interval_cases():
    atoms = [(0, 0), (0, 1), (1, 3), (3, 3), (3, 7), (7, 12), (0, 12)]
    for size in range(4):
        for pairs in itertools.product(atoms, repeat=size):
            yield 'bounded_exhaustive_interval_lists', list(pairs)
    rng = random.Random(2026111302)
    for _ in range(350):
        yield 'seeded_interval_lists', [tuple(sorted((rng.randrange(13), rng.randrange(13)))) for _ in range(rng.randrange(17))]
    for pairs in ([], [(0, 12)], [(i, i) for i in range(13)], [(i, i + 1) for i in reversed(range(12))],
                  [(1, 11)] * 40, [(0, 2), (4, 6), (8, 10)], [(0, 12), (2, 3), (4, 8)]):
        yield 'interval_boundaries', pairs


def field_cases():
    atoms = ['', 'a', ',', '\\', ' ']
    for size in range(1, 4):
        for fields in itertools.product(atoms, repeat=size):
            yield 'bounded_exhaustive_field_products', list(fields)
    rng = random.Random(2026111303)
    alphabet = ['a', 'Z', ',', '\\', ' ', '\n', '\t', '\x00', 'λ', '🙂', '\u0301', '\ud800']
    for _ in range(350):
        yield 'seeded_unicode_fields', [''.join(rng.choice(alphabet) for _ in range(rng.randrange(13))) for _ in range(rng.randrange(1, 9))]
    for fields in ([''], ['', '', '', ''], [',' * 256], ['\\' * 256], ['a' * 2048, '', 'b'], ['λ🙂', '\x00', '\ud800']):
        yield 'field_boundaries', fields


def invalid_texts():
    for prefix in ('', 'alpha', ',', 'tail\\', 'λ'):
        for char in ('q', 'n', ' ', '\n', '🙂'):
            for suffix in ('', ',', 'suffix'):
                yield 'invalid_escape', encode([prefix]) + '\\' + char + suffix
        yield 'trailing_escape', encode([prefix]) + '\\'
    for count in range(1, 20, 2):
        yield 'odd_trailing_escape_run', 'head,' + '\\' * count


def decode_cases():
    atoms = [(0, 1), (0, 2), (-1, 3), (2, 1)]
    for size in range(5):
        for pairs in itertools.product(atoms, repeat=size):
            yield 'bounded_exhaustive_encoded_runs', list(pairs)
    rng = random.Random(2026111304)
    for _ in range(250):
        yield 'seeded_encoded_runs', [(rng.randrange(-5, 6), rng.randrange(1, 13)) for _ in range(rng.randrange(13))]
    yield 'encoded_boundaries', [(2**70, 128), (-1, 1)]


def raw_cases(task):
    if task in FAMILIES['runs']:
        for group, values in run_cases():
            encoded = runs(values)
            expected = encoded if task == 'run_length_encode' else [count for _, count in encoded] if task == 'run_lengths' else len(encoded)
            yield {'class': group, 'args': (values,), 'expected': expected}
    elif task in FAMILIES['intervals']:
        for group, pairs in interval_cases():
            cells = {cell for lo, hi in pairs for cell in range(lo, hi)}
            expected = intervals(cells) if task == 'merge_intervals' else intervals(set(range(12)) - cells) if task == 'uncovered_intervals' else len(cells)
            yield {'class': group, 'args': (pairs,), 'expected': expected}
    elif task in FAMILIES['escapes']:
        for group, fields in field_cases():
            expected = fields if task == 'split_escaped' else len(fields) if task == 'field_count' else [len(field) for field in fields]
            yield {'class': group, 'args': (encode(fields),), 'expected': expected}
        for group, text in invalid_texts():
            yield {'class': group, 'args': (text,), 'raises': 'ValueError'}
    elif task == 'decode_runs':
        for group, pairs in decode_cases():
            yield {'class': group, 'args': (pairs,), 'expected': list(itertools.chain.from_iterable(itertools.repeat(value, count) for value, count in pairs))}
    elif task == 'join_escaped':
        yield {'class': 'empty_field_list', 'args': ([],), 'expected': ''}
        for group, fields in field_cases():
            yield {'class': group, 'args': (fields,), 'expected': encode(fields)}
    elif task == 'list_length':
        for group, items in itertools.chain(run_cases(), interval_cases()):
            yield {'class': group, 'args': (items,), 'expected': len(items)}
        for items in ([None, True, {}, 'x'], [[], (), False]):
            yield {'class': 'heterogeneous_lists', 'args': (items,), 'expected': len(items)}
    elif task == 'character_count':
        texts = itertools.chain(((group, encode(fields)) for group, fields in field_cases()), invalid_texts())
        for group, text in texts:
            yield {'class': group, 'args': (text,), 'expected': len(text)}
    else:
        raise ValueError('acceptance:unknown_task')


def cases(task):
    held = excluded()
    for case in raw_cases(task):
        if typed(case['args'][0]) not in held:
            yield case


def shape(task, value):
    if task in ('consecutive_run_count', 'covered_length', 'field_count', 'list_length', 'character_count'):
        return type(value) is int
    if task == 'join_escaped':
        return type(value) is str
    if type(value) is not list:
        return False
    if task == 'split_escaped':
        return all(type(item) is str for item in value)
    if task in ('run_lengths', 'field_lengths', 'decode_runs'):
        return all(type(item) is int for item in value)
    return all(type(pair) is tuple and len(pair) == 2 and all(type(item) is int for item in pair) for pair in value)
