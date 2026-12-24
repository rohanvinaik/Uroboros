"""Generate the fresh proposed forms with the archive-compatible authoring path."""

from __future__ import annotations

import hashlib
import json

import prepare_fixtures as base
from fresh_controlled_inputs import FIXTURES

from uroboros.harness import contract

AUTHOR = "transfer-20261113:Codex:fresh-benchmark-intent"
INTEGER = "isinstance(result, int) and not isinstance(result, bool)"
RUN = "Input is a list of exact integers, excluding bool. Do not modify the input. "
INTERVAL = ("Input is a list of half-open interval endpoint tuples (lo, hi), with exact integers excluding bool, "
            "0 <= lo <= hi <= 12. Ignore zero-width intervals. Do not modify the input. ")
FIELD = ("Input may be any Python string. Split conceptually at unescaped commas. A backslash escapes only a comma "
         "or another backslash; discard the escape backslash and keep the escaped character. Preserve empty fields, "
         "spaces, Unicode and all other characters. Empty text has one empty field. Raise ValueError for any other "
         "escape or a trailing backslash. ")
CELL = "any(lo <= i < hi for lo, hi in intervals)"


def declarations():
    return [
        base.task("first_run_width", "runs", "recipient", "values", "list", "int",
                  RUN + "Return the exact integer length of the first maximal consecutive equal-value run, or zero for an empty list.",
                  base.INTEGER_LIST, base.exact(f"(({base.RUN_LENGTHS})[0] if values else 0)", INTEGER),
                  [([11, 11, 13, 11], 2), ([15, 15, 15], 3), ([13, 4], 1)]),
        base.task("singleton_run_count", "runs", "recipient", "values", "list", "int",
                  RUN + "Return the exact integer count of maximal consecutive equal-value runs of length one. Empty input returns zero.",
                  base.INTEGER_LIST, base.exact(f"sum(width == 1 for width in {base.RUN_LENGTHS})", INTEGER),
                  [([11, 11, 13, 11], 2), ([15, 15, 15], 0), ([13, 4], 2)]),
        base.task("overlap_pair_count", "intervals", "recipient", "intervals", "list", "int",
                  INTERVAL + "Count unordered pairs of distinct list positions whose intervals share positive width. "
                  "Touching endpoints alone do not overlap, and duplicate positive-width intervals at separate positions form pairs. Return an exact int.",
                  base.INTERVAL_LIST, base.exact(
                      "sum(1 for i in range(len(intervals)) for j in range(i + 1, len(intervals)) if "
                      "max(intervals[i][0], intervals[j][0]) < min(intervals[i][1], intervals[j][1]))", INTEGER),
                  [([(0, 5), (3, 7), (7, 9)], 1), ([(5, 11), (2, 3), (1, 12)], 2)]),
        base.task("covered_component_count", "intervals", "recipient", "intervals", "list", "int",
                  INTERVAL + "Count maximal consecutive covered segments in the union as an exact int. "
                  "Touching intervals lie in the same segment. No covered cells means zero.",
                  base.INTERVAL_LIST, base.exact(
                      f"sum(1 for i in range(12) if {CELL} and not any(lo <= i - 1 < hi for lo, hi in intervals))", INTEGER),
                  [([(0, 5), (3, 7), (7, 9)], 1), ([(5, 11), (2, 3), (1, 12)], 1)]),
        base.task("longest_field", "escapes", "recipient", "text", "str", "int",
                  FIELD + "Return the length of the longest decoded field, measured in Python string characters as an exact int.",
                  "isinstance(text, str)", base.escapes() + base.exact(f"max({base.FIELD_LENGTHS})", INTEGER),
                  [("", 0), ("xxx,yyy,alphabet", 8), (",z", 1)], ["\\f", "z\\"]),
        base.task("leading_empty_fields", "escapes", "recipient", "text", "str", "int",
                  FIELD + "Count empty decoded fields before the first nonempty decoded field. "
                  "Count every field when all are empty. Return an exact int.",
                  "isinstance(text, str)", base.escapes() + base.exact(
                      f"sum(1 for i in range(len({base.FIELD_LENGTHS})) if not any(({base.FIELD_LENGTHS})[:i + 1]))", INTEGER),
                  [("", 1), (",,", 3), (",,z,,", 2)], ["\\f", "z\\"]),
    ]


def _write(root, relative, value):
    body = value.encode() if isinstance(value, str) else (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    base.write_exact(root / relative, body)
    return {"path": relative, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def prepare(root):
    prior = json.loads((FIXTURES.parents[1] / "fixtures/manifest.json").read_bytes())
    families = {name: {**group, "recipients": []} for name, group in prior["families"].items()}
    value = {"format": base.FORMAT, "cohort": "fresh-compatible-recipients", "families": families, "tasks": {},
             "acceptance": {}, "inverse_probes": {}, "authoring": {"model": "Codex", "call": AUTHOR}}
    training = (FIXTURES.parents[1] / "fixtures/training_points.json").read_text()
    value["training_points"] = _write(root, "training_points.json", training)
    for spec in declarations():
        name, family = spec["name"], spec["family"]
        families[family]["recipients"].append(name)
        proposed = base.form(spec)
        proposed["body"][0]["premises"]["authored"]["call"] = AUTHOR + ":" + name
        status, seated = contract.seat_contract(proposed)
        if status != "ok" or contract.contract_verdict(seated) != "ok":
            raise ValueError("fresh:seat:" + name + ":" + status)
        brief = f'Implement {name}({spec["parameter"]}: {spec["input_type"]}) -> int.\n\n{spec["prose"]}\n'
        files = {"brief": _write(root, f"briefs/{name}.txt", brief),
                 "form": _write(root, f"forms/{name}.json", proposed),
                 "contract": _write(root, f"contracts/{name}.json", seated)}
        value["tasks"][name] = {"family": family, "role": "recipient", "files": files}
    for path in sorted((root / "acceptance").glob("*.py")):
        value["acceptance"][path.name] = {"path": str(path.relative_to(root)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    exposure = ("first-writer-exposure.json", "matched-escape-sham.json")
    if all((root / name).is_file() for name in exposure):
        value["first_writer_exposure"] = {name: {"path": name, "sha256": hashlib.sha256((root / name).read_bytes()).hexdigest()}
                                          for name in exposure}
    _write(root, "manifest.json", value)


if __name__ == "__main__":
    prepare(FIXTURES.parent)
