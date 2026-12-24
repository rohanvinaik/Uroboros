"""Command and public function for the convoy toll."""

import sys

import toll_record


def toll(text: str) -> int:
    return toll_record.toll_for(text)


def main(argv):
    if len(argv) != 1:
        print("invalid convoy", file=sys.stderr)
        return 2
    try:
        value = toll(argv[0])
    except ValueError:
        print("invalid convoy", file=sys.stderr)
        return 2
    print(value)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
