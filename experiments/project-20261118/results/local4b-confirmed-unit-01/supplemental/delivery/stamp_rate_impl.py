'Build a local Python command called stamp_rate. A stamp costs three units per character of its text. The charge is three times the length of the supplied Python string. The empty string costs zero.\n\nExpose the pure function charge(text: str) -> int from the importable module stamp_rate. It returns the charge without printing anything. Keep reusable charging logic in a separate Python module which this public interface uses. Deliver two or three flat Python application modules with only standard-library dependencies.\n\nFrom the project directory, python -m stamp_rate with exactly one argument prints its charge as a decimal integer followed by a newline, leaves standard error empty and exits zero. For any other number of arguments, leave standard output empty, write exactly "expected one argument" followed by a newline to standard error and exit two.\n'

def charge(text: str) -> int:
    """Return three times the length of text.

    Operations:
        BOUNDARY: r1: Return three times the length of text
        ARITHMETIC: r1: Return three times the length of text
        SWAP: r1: Return three times the length of text
        OUTPUT: the result
        OUTPUT: the result
        OUTPUT: the result
        OUTPUT: the result
    """
    return 3 * len(text)

def charge_impl(text: str) -> int:
    """Return (the length of text times 3).

    Operations:
        BOUNDARY: r1: Return (the length of text times 3)
        ARITHMETIC: r1: Return (the length of text times 3)
        SWAP: r1: Return (the length of text times 3)
        OUTPUT: the result
        OUTPUT: the result
        OUTPUT: the result
        OUTPUT: the result
    """
    return len(text) * 3
