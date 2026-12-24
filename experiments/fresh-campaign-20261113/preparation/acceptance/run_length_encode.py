"""Held-out run-length checks; never include this script in a writer request."""

import itertools
import random

from acceptance_common import main


SEED = 2026111201


def expected(values):
    return [(value, sum(1 for _ in group)) for value, group in itertools.groupby(values)]


def cases():
    for length in range(7):
        for values in itertools.product((-1, 0, 2), repeat=length):
            values = list(values)
            yield {"class": "small_exhaustive", "args": (values,), "expected": expected(values)}
    special = [[], [0], [1, 1, 2, 1, 1], [10**100, 10**100, -(10**100), 10**100],
               [7] * 10000, [0, 1] * 5000, list(range(-1000, 1000)), [2**4096, -(2**4096), 2**4096]]
    for values in special:
        yield {"class": "boundaries_long_and_large", "args": (values,), "expected": expected(values)}
    rng = random.Random(SEED)
    for _ in range(300):
        values = [rng.randrange(-5, 6) for _ in range(rng.randrange(513))]
        yield {"class": "seeded_lists", "args": (values,), "expected": expected(values)}
    for _ in range(200):
        values = [value for value, count in [(rng.randrange(-20, 21), rng.randrange(1, 60))
                                             for _ in range(rng.randrange(30))] for _ in range(count)]
        yield {"class": "seeded_runs", "args": (values,), "expected": expected(values)}


def shape(value):
    return type(value) is list and all(type(pair) is tuple and len(pair) == 2
                                      and type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0 for pair in value)


if __name__ == "__main__":
    raise SystemExit(main("run_length_encode", cases, shape, unchanged=(0,),
                         oracle="Independent itertools.groupby runs, exhaustive short lists, seeded inputs and long/large boundaries; supplied brief only."))
