"""The independent grader accepts the held-out reference and rejects each named fault, with its own falsifier.

Each mutant breaks exactly one thing the brief requires. A grader that passed any of them would be unable to
disagree with a writer that made that mistake.
"""

import json
import shutil
from pathlib import Path

import accept_convoy_toll as grader
import pytest

from uroboros.harness import detective, project_organization

HERE = Path(__file__).resolve().parent
REFERENCE = HERE / "heldout" / "reference"
pytestmark = pytest.mark.skipif(
    detective.sandbox_state() != "sandboxed",
    reason="independent grading requires Detective's sandbox",
)

# (name, file, old, new, what the grader must report). A third field that merely fails unpacking is an
# equivalent mutant in this reference (still ValueError), so it is deliberately absent.
MUTANTS = [
    ("non_ascii_digits", "toll_record", "vehicles.isascii() and ", "", ("api", "a,٣")),
    (
        "four_digits",
        "toll_record",
        "1 <= len(vehicles) <= 3",
        "1 <= len(vehicles) <= 4",
        ("api", "a,1000"),
    ),
    ("empty_route", "toll_record", "not route or not (", "not (", ("api", ",5")),
    (
        "strict_digits_dropped",
        "toll_record",
        "vehicles.isdecimal()",
        "vehicles.strip().isdecimal()",
        ("api", "a, 5"),
    ),
    (
        "sum_not_product",
        "toll_record",
        "return vehicles * len(route)",
        "return vehicles + len(route)",
        ("api", None),
    ),
    (
        "bytes_not_characters",
        "toll_record",
        "len(route)\n",
        "len(route.encode())\n",
        ("api", None),
    ),
    (
        "route_stripped",
        "toll_record",
        "vehicles * len(route)",
        "vehicles * len(route.strip())",
        ("api", None),
    ),
    (
        "returns_text",
        "convoy_toll",
        "return toll_record.toll_for(text)",
        "return str(toll_record.toll_for(text))",
        ("api", None),
    ),
    (
        "exit_one",
        "convoy_toll",
        "        return 2\n    try",
        "        return 1\n    try",
        ("arity", ()),
    ),
    (
        "usage_on_stdout",
        "convoy_toll",
        'print("invalid convoy", file=sys.stderr)\n        return 2\n    print(value)',
        'print("invalid convoy")\n        return 2\n    print(value)',
        ("cli", ""),
    ),
    (
        "no_newline",
        "convoy_toll",
        "    print(value)\n",
        "    sys.stdout.write(str(value))\n",
        ("cli", None),
    ),
    (
        "api_prints",
        "convoy_toll",
        "    return toll_record.toll_for(text)",
        "    print('x')\n    return toll_record.toll_for(text)",
        ("api", None),
    ),
    (
        "import_prints",
        "toll_record",
        '"""Reusable record handling for the convoy toll."""\n',
        'print("loaded")\n',
        ("api", None),
    ),
]


def delivery(tmp_path, **changes):
    folder = tmp_path / "delivery"
    shutil.copytree(REFERENCE, folder, ignore=shutil.ignore_patterns("__pycache__"))
    for name, (old, new) in changes.items():
        path = folder / f"{name}.py"
        text = path.read_text()
        assert old in text, f"fixture drifted: {old!r} is not in {name}"
        path.write_text(text.replace(old, new, 1))
    return folder


def failed_rows(result):
    return [
        (row["interface"], row["args"])
        for row in result["checks"]
        if row["outcome"] == "failed"
    ]


def test_workload_is_frozen_and_the_organization_is_valid():
    description = grader.description()
    assert description["observations"] == {"api": 55, "cli": 55, "arity": 4}
    assert (
        grader.digest((HERE / "convoy_toll.txt").read_bytes())
        == description["brief_sha256"]
    )
    organization = project_organization.decode(
        (HERE / "convoy_toll.organization.json").read_bytes()
    )
    assert organization["module_count"] == 2 and organization["requires_edges"] == [
        ["convoy_toll", "toll_record"]
    ]
    assert {text for text, _ in grader.oracle()[0]}.isdisjoint(grader.oracle()[1])


def test_oracle_is_independent_of_python_repr_and_of_the_reference():
    valid, _ = grader.oracle()
    assert (
        dict(valid)["\U0001f9d1\u200d\U0001f680,999"] == 3 * 999
        and dict(valid)["a,000"] == 0
    )  # a ZWJ sequence is three code points
    assert dict(valid)["e\u0301,007"] == 14  # a combining mark counts as a character
    assert dict(valid)["x" * 1000 + ",999"] == 999_000
    sys_path = str(REFERENCE)
    import sys

    sys.path.insert(0, sys_path)
    try:
        import convoy_toll as reference

        for text, expected in valid:
            assert reference.toll(text) == expected
        for text in grader.oracle()[1]:
            with pytest.raises(ValueError, match="record"):
                reference.toll(text)
    finally:
        sys.path.remove(sys_path)
        sys.modules.pop("convoy_toll", None)
        sys.modules.pop("toll_record", None)


def test_reference_passes_and_resume_matches(tmp_path):
    folder, first, again = (
        delivery(tmp_path),
        tmp_path / "first.json",
        tmp_path / "again.json",
    )
    assert grader.main(["check", str(folder), "--receipt", str(first)]) == 0
    result = json.loads(first.read_text())
    assert (
        result["outcome"] == "passed"
        and len(result["checks"]) == 114
        and all(r["ok"] for r in result["structure"])
    )
    assert (
        grader.main(
            ["check", str(folder), "--receipt", str(again), "--resume-of", str(first)]
        )
        == 0
    )
    assert json.loads(again.read_text())["resume"] == "resume:matched"
    (folder / "toll_record.py").write_text(
        (folder / "toll_record.py").read_text() + "\n# changed\n"
    )
    changed = tmp_path / "changed.json"
    assert (
        grader.main(
            ["check", str(folder), "--receipt", str(changed), "--resume-of", str(first)]
        )
        == 1
    )
    assert json.loads(changed.read_text())["resume"] == "resume:mismatch"


@pytest.mark.parametrize(
    ("name", "module", "old", "new", "witness"), MUTANTS, ids=[m[0] for m in MUTANTS]
)
def test_each_fault_is_rejected_by_its_own_observation(
    tmp_path, name, module, old, new, witness
):
    result = grader.check(delivery(tmp_path, **{module: (old, new)}))
    assert result["outcome"] == "failed", name
    interface, text = witness
    rows = failed_rows(result)
    assert any(
        i == interface
        and (text is None or not text or a[:1] == [text] or a == list(text))
        for i, a in rows
    ), (name, rows[:5])


STRUCTURAL = {
    "helper_unused": (
        "convoy_toll",
        "return toll_record.toll_for(text)",
        "return len(text.split(',')[0]) * int(text.split(',')[1])",
        "command_imports_helper",
    ),
    "helper_imports_command": (
        "toll_record",
        '"""Reusable record handling for the convoy toll."""\n',
        "import convoy_toll\n",
        "helper_imports_no_project_module",
    ),
}


@pytest.mark.parametrize("name", list(STRUCTURAL))
def test_module_ownership_and_import_edges_are_enforced(tmp_path, name):
    module, old, new, rule = STRUCTURAL[name]
    result = grader.check(delivery(tmp_path, **{module: (old, new)}))
    broken = [row["check"] for row in result["structure"] if not row["ok"]]
    if name == "helper_unused":
        assert (
            "command_imports_helper" not in broken
        )  # the import stays; the helper never runs
        assert result["outcome"] == "failed" and any(
            i == "api" for i, _ in failed_rows(result)
        )
    else:
        assert rule in broken and result["outcome"] == "failed"


def test_a_third_module_a_missing_module_and_a_missing_delivery(tmp_path):
    folder = delivery(tmp_path)
    (folder / "extra.py").write_text("X = 1\n")
    result = grader.check(folder)
    assert result["outcome"] == "failed" and not result["structure"][0]["ok"]
    (folder / "extra.py").unlink()
    (folder / "toll_record.py").unlink()
    one = grader.check(folder)
    assert (
        one["outcome"] == "failed"
        and one["code"] == "acceptance:required_module_missing"
        and one["checks"] == []
    )
    missing = grader.check(tmp_path / "nowhere")
    assert (
        missing["outcome"] == "unresolved"
        and missing["code"] == "acceptance:delivery_missing"
    )


def test_argparse_style_command_fails_on_hyphen_arguments(tmp_path):
    folder = delivery(tmp_path)
    (folder / "convoy_toll.py").write_text(
        "import argparse\nimport sys\nimport toll_record\n\n\ndef toll(text: str) -> int:\n    return toll_record.toll_for(text)\n\n\n"
        "if __name__ == '__main__':\n    p = argparse.ArgumentParser()\n    p.add_argument('text')\n    a = p.parse_args()\n"
        "    try:\n        print(toll(a.text))\n    except ValueError:\n        print('invalid convoy', file=sys.stderr)\n        raise SystemExit(2)\n"
    )
    result = grader.check(folder)
    assert result["outcome"] == "failed"
    texts = [a[0] for i, a in failed_rows(result) if i == "cli"]
    assert (
        "-x,2" in texts and "--help" in texts
    )  # option-like arguments are the documented trap
