'Count the characters in text with width. Return that count plus one with measure. Export measure in the measure_cmd command. Print the result for one argument. For any other arity write bad argument to stderr and exit 9. Expose measure(text: str) -> int from the importable module measure_cmd.'

from width_logic import width

def measure(text: str) -> int:
    """Return width(text) plus 1.

    Operations:
        BOUNDARY: r1: Return width(text) plus 1
        ARITHMETIC: r1: Return width(text) plus 1
        SWAP: r1: Return width(text) plus 1
        OUTPUT: the result
        OUTPUT: the result
        OUTPUT: the result
        OUTPUT: the result
    """
    return width(text) + 1
