"""Build the neutral sheet an independent confirmer reads (docs/CONFIRMING.md).

For each example form given (all of examples/*.form.json by default): the brief's own prose for each function, and the
plain-words restatement generated from its premises, with every earlier confirmation stripped so that nothing on the
sheet says whether anyone judged the premises before. A glossary defines the restatement's own terms; it says nothing
about how to read any brief. The seated contracts the confirmer confirms are written beside the sheet.

    uv run python scripts/confirmation_sheet.py --out DIR [FORM.json ...]

Whoever wrote or revised the premises must not add to the sheet or to the confirmer's instructions: the sheet is this
script's output and the instructions are docs/CONFIRMING.md's template, both fixed.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from uroboros.harness import contract

GLOSSARY = [
    "Glossary of the restatement's own terms (what the harness means by them; not guidance on reading any brief):",
    '- "These premises speak only where D": the premises decide calls satisfying D; a call outside D is recorded, never decided.',
    "- SILENT: a case the premises leave open on purpose; such a call becomes a question for the teacher, never refuted.",
    '- "Not decided by these premises ... It is held by H": an obligation the premise language cannot state (it decides only what a call returns or raises), with where the author says it is held instead.',
    '- "Outside its refusals, it returns": a call no refusal condition covers must return rather than raise.',
    "- refuses(f, ...): whether function f's own premises refuse that call.",
    "- Where a 'Not decided' line is held by an intent test, the restatement shows that test's code beneath it (and any definition of the intent tests it uses), so whether it genuinely holds the obligation can be judged.",
]


def _members(members: list):
    for node in members:
        if isinstance(node, dict) and "function" in node:
            yield node
        for key in ("members", "functions"):
            if isinstance(node, dict) and isinstance(node.get(key), list):
                yield from _members(node[key])


def unconfirmed(form: dict) -> dict:
    """The form with every function's premises proposed and their confirmation removed."""
    for node in _members(form["body"]):
        if isinstance(node.get("premises"), dict):
            node["premises"]["status"] = "proposed"
            node["premises"].pop("confirmation", None)
    return form


def restated(contract_path: Path) -> str:
    """``uroboros premises`` on a contract, keeping only the restatements: no state, no findings."""
    shown = subprocess.run(["uv", "run", "uroboros", "premises", str(contract_path)], capture_output=True, text=True, cwd=ROOT, check=False).stdout
    keep = [line for line in shown.splitlines() if not line.startswith(("premises:", "  state:")) and line not in ("findings", "ready")]
    return "\n".join(keep).rstrip()


def sheet(forms: list, out: Path) -> Path:
    """Write the seated contracts and SHEET.md into ``out``; return the sheet's path."""
    out.mkdir(parents=True, exist_ok=True)
    lines = ["# Briefs and restatements, for an independent confirmer", "",
             "Each section gives one module: the brief's own prose for each function, then the plain-words restatement the harness generated from the premises.", "", *GLOSSARY, ""]
    for form_path in forms:
        name = Path(form_path).name.removesuffix(".form.json")
        form = unconfirmed(json.loads(Path(form_path).read_text()))
        code, built = contract.seat_contract(form)
        if code != "ok":
            raise SystemExit(f"{form_path}: does not seat ({code})")
        contract_path = out / f"{name}.contract.json"
        contract_path.write_text(json.dumps(built, indent=1, ensure_ascii=False))
        lines += [f"## {name}  (contract: {contract_path})", ""]
        for node in _members(form["body"]):
            lines += [f"### Brief for `{node['function']}`", "", node["doc"]["prose"], ""]
        lines += ["### Restatements (generated)", "", "```", restated(contract_path), "```", ""]
    path = out / "SHEET.md"
    path.write_text("\n".join(lines))
    return path


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("forms", nargs="*")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    forms = args.forms or sorted(str(p) for p in (ROOT / "examples").glob("*.form.json"))
    print(sheet(forms, Path(args.out)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
