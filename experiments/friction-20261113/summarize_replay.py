"""Compute replay transitions from two source-bound zero-model receipts.

CLI: --corpus FILE --baseline FILE --revised FILE --out NEW_JSON.
The receipts must cover exactly the corpus in order and share one stable engine
basis. Returned observations, excluded requests and residuals stay separate.
"""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def identity(record):
    return tuple(record.get(name) for name in ('kind', 'path', 'index', 'check_index', 'experiment'))


def summarize(corpus_path, baseline_path, revised_path):
    paths = [Path(path) for path in (corpus_path, baseline_path, revised_path)]
    corpus, baseline, revised = [json.loads(path.read_bytes()) for path in paths]
    for receipt in (baseline, revised):
        if (type(receipt.get('model_calls')) is not int or receipt['model_calls'] != 0
                or receipt.get('implementation_stable') is not True or receipt.get('engines_stable') is not True
                or receipt.get('corpus_sha256') != sha(paths[0])):
            raise ValueError('replay_summary:unbound_receipt')
        if [identity(row) for row in receipt['records']] != [identity(row) for row in corpus['records']]:
            raise ValueError('replay_summary:corpus_mismatch')
    if baseline['engines'] != revised['engines']:
        raise ValueError('replay_summary:engine_basis_mismatch')
    rows = []
    for original, before, after in zip(corpus['records'], baseline['records'], revised['records'], strict=True):
        rows.append({**dict(zip(('kind', 'path', 'index', 'check_index', 'experiment'), identity(original), strict=True)),
                     'historical': original['original']['status'], 'baseline': before['result']['status'],
                     'revised': after['result']['status'], 'code': after['result'].get('code')})
    return {'format': 'uroboros.friction-replay-summary/1', 'model_calls': 0,
            'corpus_counts': dict(Counter(row['kind'] for row in rows)),
            'historically_unobserved_inquiry': dict(Counter(row['revised'] for row in rows if row['kind'] == 'inquiry' and row['historical'] != 'returned')),
            'baseline_to_revised': dict(Counter(f"{row['kind']}:{row['baseline']}->{row['revised']}" for row in rows)),
            'new_inquiry_observations_after_baseline': sum(row['kind'] == 'inquiry' and row['baseline'] != 'returned' and row['revised'] == 'returned' for row in rows),
            'new_learning_observations_after_baseline': sum(row['kind'] == 'learning' and row['baseline'] != 'observed' and row['revised'] == 'observed' for row in rows),
            'transitions': rows, 'inputs': {str(path): sha(path) for path in paths},
            'instrument_sha256': sha(__file__)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('corpus', 'baseline', 'revised', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    value = summarize(args.corpus, args.baseline, args.revised)
    with args.out.open('x') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')
    print(json.dumps({key: value[key] for key in ('corpus_counts', 'baseline_to_revised')}))


if __name__ == '__main__':
    main()
