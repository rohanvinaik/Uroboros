'Build a local Python command called stamp_rate. A stamp costs three units per character of its text. The charge is three times the length of the supplied Python string. The empty string costs zero.\n\nExpose the pure function charge(text: str) -> int from the importable module stamp_rate. It returns the charge without printing anything. Keep reusable charging logic in a separate Python module which this public interface uses. Deliver two or three flat Python application modules with only standard-library dependencies.\n\nFrom the project directory, python -m stamp_rate with exactly one argument prints its charge as a decimal integer followed by a newline, leaves standard error empty and exits zero. For any other number of arguments, leave standard output empty, write exactly "expected one argument" followed by a newline to standard error and exit two.\n'

from stamp_rate_impl import charge

if __name__ == "__main__":
    import sys as _cli_sys
    try:
        if len(_cli_sys.argv) != 2:
            raise ValueError()
        _cli_value = charge(_cli_sys.argv[1])
    except ValueError:
        print('expected one argument', file=_cli_sys.stderr)
        raise SystemExit(2)
    if type(_cli_value) is not int:
        raise TypeError("the command result must have exact type int")
    print(_cli_value)
