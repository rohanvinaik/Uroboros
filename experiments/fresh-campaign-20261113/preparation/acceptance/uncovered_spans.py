"""Held-out gap checks use a finite integer-cell oracle and exact affine images."""

import itertools
import random

from acceptance_common import main


SEED = 2026111203


def expected(start, stop, spans):
    if start > stop or any(lo > hi for lo, hi in spans):
        return None
    cells = sorted(set(range(start, stop)) - {x for lo, hi in spans for x in range(lo, hi)})
    gaps = []
    for _, group in itertools.groupby(enumerate(cells), key=lambda pair: pair[1] - pair[0]):
        values = [value for _, value in group]
        gaps.append((values[0], values[-1] + 1))
    return gaps


def case(label, start, stop, spans):
    result = expected(start, stop, spans)
    return {"class": label, "args": (start, stop, spans),
            **({"raises": "ValueError"} if result is None else {"expected": result})}


def cases():
    intervals = [(lo, hi) for lo in range(-2, 4) for hi in range(lo, 4)]
    for start, stop in [(-1, 2), (0, 0), (0, 1), (0, 3)]:
        for count in range(3):
            for spans in itertools.product(intervals, repeat=count):
                yield case("small_exhaustive", start, stop, list(spans))
    explicit = [(0, 10, [(2, 4), (4, 6)]), (0, 10, [(3, 7), (1, 5), (8, 10)]),
                (0, 10, [(-9, 2), (8, 99)]), (0, 10, [(-9, -2), (12, 99)]),
                (0, 10, [(2, 2), (4, 4)]), (0, 0, [(2, 1)]), (0, 10, [(99, 98)]),
                (1, 0, []), (0, 10, [(3, 7), (3, 7), (4, 5)]), (0, 0, [])]
    for args in explicit:
        yield case("targeted_boundaries_and_refusals", *args)
    rng = random.Random(SEED)
    seeds = []
    for _ in range(750):
        start, stop = rng.randrange(-10, 11), rng.randrange(-10, 11)
        spans = [(rng.randrange(-15, 16), rng.randrange(-15, 16)) for _ in range(rng.randrange(8))]
        seeds.append(case("seeded_intervals", start, stop, spans))
    yield from seeds
    for original in seeds[:300]:
        for scale, offset in [(10**50, -(10**80)), (2**1024, 2**2048)]:
            start, stop, spans = original["args"]
            mapped = {"class": "large_exact_affine_images", "args": (offset + start * scale, offset + stop * scale,
                      [(offset + lo * scale, offset + hi * scale) for lo, hi in spans])}
            if "raises" in original:
                mapped["raises"] = original["raises"]
            else:
                mapped["expected"] = [(offset + lo * scale, offset + hi * scale) for lo, hi in original["expected"]]
            yield mapped


def shape(value):
    return type(value) is list and all(type(pair) is tuple and len(pair) == 2
                                      and all(type(end) is int for end in pair) and pair[0] < pair[1] for pair in value)


if __name__ == "__main__":
    raise SystemExit(main("uncovered_spans", cases, shape, unchanged=(2,),
                         oracle="Finite integer-cell set difference, grouped into consecutive cells; exact positive-scale affine images establish corresponding large-integer expectations. Supplied brief only."))
