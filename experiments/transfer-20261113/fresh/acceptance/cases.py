"""Hand-checked cases declared independently of the fresh contracts."""

VALUES = {
    "first_run_width": [
        ("singleton", [17], 1), ("periodic", [4, 9, 4, 9], 1), ("tail", [2, 2, 2, 9], 3),
        ("reappearance", [-7, -7, 4, -7], 2), ("long_first", [0, 0, 0, 0, 0, 1], 5),
        ("integer_precision", [9007199254740992, 9007199254740993], 1), ("empty", [], 0),
    ],
    "singleton_run_count": [
        ("singleton", [-9], 1), ("alternation", [3, 5, 3, 5], 4), ("mixed", [8, 8, 7, 9, 9, 7], 2),
        ("ends", [6, 7, 7, 6], 2), ("paired", [8, 8, 2, 2], 0), ("empty", [], 0),
        ("integer_precision", [9007199254740992, 9007199254740993], 2),
    ],
    "overlap_pair_count": [
        ("equal", [(2, 6), (2, 6), (2, 6)], 3), ("zero_width", [(1, 9), (4, 4)], 0),
        ("shared_edge", [(1, 6), (6, 11)], 0), ("bridge", [(0, 12), (3, 4), (7, 8)], 2),
        ("unsorted", [(7, 12), (0, 5), (4, 9)], 2), ("singleton", [(2, 9)], 0), ("empty", [], 0),
    ],
    "covered_component_count": [
        ("contact", [(6, 9), (2, 6)], 1), ("unit_gap", [(1, 6), (7, 12)], 2),
        ("zero_width", [(1, 3), (3, 3), (4, 9)], 2), ("nested", [(1, 9), (2, 3), (4, 5)], 1),
        ("triple", [(0, 1), (4, 5), (11, 12)], 3), ("points_only", [(0, 0), (12, 12)], 0), ("empty", [], 0),
    ],
    "longest_field": [
        ("all_empty", ",,,", 0), ("leading", ",truck", 5), ("trailing", "food,,", 4),
        ("escape_and_comma", "xy\\,z,b", 4), ("two_backslashes", "a\\\\b,cat", 3),
        ("unicode", "👩‍🚀,x", 3), ("space", "a,   ", 3), ("bad_escape", "a\\k,ok", "ValueError"),
        ("dangling", "abc,def\\", "ValueError"),
    ],
    "leading_empty_fields": [
        ("all_empty", ",,,", 4), ("started", "abc,", 0), ("leading_trailing", ",,abc,", 2),
        ("escape_and_comma", ",\\,,abc", 1), ("two_backslashes", ",,\\\\,xy", 2),
        ("unicode", ",é,", 1), ("space", ", ,", 1), ("bad_escape", ",,,a\\z", "ValueError"),
        ("dangling", ",abc\\", "ValueError"),
    ],
}
TASKS = tuple(VALUES)


def typed(value):
    if type(value) in (list, tuple):
        return type(value).__name__, tuple(typed(item) for item in value)
    return type(value).__name__, value


def cases(task):
    for label, value, expected in VALUES[task]:
        outcome = {"raises": expected} if isinstance(expected, str) else {"expected": expected}
        yield {"class": label, "args": (value,), **outcome}


def shape(_task, value):
    return type(value) is int
