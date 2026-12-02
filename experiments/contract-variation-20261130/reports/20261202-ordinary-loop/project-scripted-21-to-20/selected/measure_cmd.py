'Count the characters in text with width. Return that count plus one with measure. Export measure in the measure_cmd command. Print the result for one argument. For any other arity write bad argument to stderr and exit 9. Expose measure(text: str) -> int from the importable module measure_cmd.'

from measure_logic import measure

if __name__ == "__main__":
    import sys as _cli_sys
    try:
        if len(_cli_sys.argv) != 2:
            raise ValueError()
        _cli_value = measure(_cli_sys.argv[1])
    except ValueError:
        print('bad argument', file=_cli_sys.stderr)
        raise SystemExit(9)
    if type(_cli_value) is not int:
        raise TypeError("the command result must have exact type int")
    print(_cli_value)
