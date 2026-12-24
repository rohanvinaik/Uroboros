"""Run with python3 -B check.py PATH_TO_MEDIAN_PY to test the public callable."""

import importlib.util
import sys
from itertools import permutations
from pathlib import Path
from statistics import median_low


def cases():
    huge = 2**2048
    edges = (
        (),
        (0,),
        (-1,),
        (huge,),
        (1, 9),
        (9, 1),
        (5, 5, 5, 5),
        (0, -1, -2),
        (2**53 + 1, 2**53),
        (huge + 2, huge + 1, huge),
        (huge + 1, -huge, huge, -huge - 1),
        (-huge, -huge - 1),
    )
    permuted = ((-7, 0, 4, 9), (-4, -1, -1, 3, 8))
    orders = (order for group in permuted for order in permutations(group))
    return tuple(dict.fromkeys((*edges, *orders)))


def check(lower_median):
    inputs = cases()
    for case in inputs:
        values = list(case)
        try:
            result = lower_median(values)
        except ValueError as error:
            if case:
                raise AssertionError(f"{case!r} raised ValueError for a nonempty list") from error
        except Exception as error:
            raise AssertionError(f"{case!r} raised {type(error).__name__}") from error
        else:
            if not case:
                raise AssertionError("empty list must raise ValueError")
            expected = median_low(case)
            if type(result) is not int or result != expected:
                raise AssertionError(
                    f"{case!r} returned {result!r} ({type(result).__name__}), "
                    f"expected {expected!r} (int)"
                )
        finally:
            if len(values) != len(case) or any(
                type(actual) is not int or actual != original
                for actual, original in zip(values, case, strict=True)
            ):
                raise AssertionError(f"{case!r} changed its input to {values!r}")
    return len(inputs)


def main(path):
    spec = importlib.util.spec_from_file_location("median", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load candidate module from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    print(f"{check(module.lower_median)} median cases passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 -B check.py PATH_TO_MEDIAN_PY")
    main(Path(sys.argv[1]))
