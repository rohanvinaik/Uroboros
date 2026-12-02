"""Run the optional taste pass after a certified delivery (ARCHITECTURE item 15b).

Interface freeze, 2026-11-12:

``run_taste(played: Path, out: Path, model_key: str, *, chat=None, runner=None,
target=None) -> dict`` returns ``outcome`` (``improved``, ``unchanged`` or
``unavailable``), ``selected`` (a valid play-folder path), per-region records,
and an admission record when a candidate was checked or placed. The initial
``played`` folder has already been certified and admitted/checked by the line.
The original source, tests and records are never changed. Trials and all outputs
live inside a new ``out`` folder; each rejected trial keeps the selected baseline.

Each function receives at most one independent local leave/proceed question and
one rewrite. Detective's plan, judgment ledger, receipt and verify-rewrite are
consumed through the CLI. A receipt is taken on a copy before any change; its
frozen proof files are kept unchanged while the rewritten source is verified.
The candidate is separately played through the complete intent/junction path,
replanned at its new digest, compared by ``taste.improvement``, and only then
admitted. New functions, dependencies, imports or changed signatures are reported
as contract changes. A fixed template that cannot yield a different candidate
is reported, never silently widened.

``runner(argv, cwd)`` substitutes for Detective's CLI here. The adapter passed to
``contract.play`` closes over that play's folder because its runner accepts only
``argv``. ``chat`` retains the model wire's existing signature. A taste question
uses ``local_calls.ask(..., operation='taste-choice', chat=chat)`` and records its
fresh identity separately from the writer. The exact stdout, stderr and typed
payload of every CLI invocation are retained, along with model records.

Only a PRESERVED rewrite, new certification, unchanged contract interface and
measured taste improvement may replace the baseline. Named-template gates that
require paired opcode budget retain that obligation. ``--learn`` is confined to
the isolated verification trial, so its counterexamples never mutate the prior
delivery. Malformed or unavailable optional evidence returns the retained valid
baseline with a named reason; it cannot turn a successful delivery into failure.
"""

from __future__ import annotations

import ast
import hashlib
import json
import shutil
from copy import deepcopy
from pathlib import Path

from . import admission, contract, detective, local_calls, premises, taste

_CHOICE_FORM = {
    "type": "object",
    "properties": {
        "disposition": {"type": "string", "enum": ["leave", "proceed"]},
        "reason": {"type": "string", "minLength": 1},
    },
    "required": ["disposition", "reason"],
    "additionalProperties": False,
}


def _save(path: Path, value: object) -> None:
    """Retain a complete record, including malformed optional evidence."""
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str) + "\n")


def _load(path: Path) -> object:
    """Read one complete JSON record; unreadable and malformed both remain absent."""
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


class _CLI:
    """One pass's CLI boundary: isolated cwd, full output, monotonically named calls."""

    def __init__(self, out: Path, runner):
        self.out = out
        self.runner = runner
        self.engine = detective.engine() if runner is None else {}
        self.count = 0

    def call(self, argv: list, cwd: Path) -> dict:
        """Capture every command and output, including failures, before consuming it."""
        stem = self.out / f"cli_{self.count:04d}_{argv[0]}"
        self.count += 1
        try:
            raw = self.runner(argv, cwd) if self.runner is not None else detective.run(argv, cwd, self.engine)
        except Exception as exc:  # noqa: BLE001 — optional CLI faults retain the certified baseline
            raw = {"exit": None, "payload": None, "error": type(exc).__name__, "stderr": str(exc)}
        _save(stem.with_suffix(".json"), {"cwd": str(cwd), "argv": argv, "result": raw})
        record = raw if isinstance(raw, dict) else {"error": "malformed_cli_result"}
        stem.with_suffix(".stdout").write_text(str(record.get("stdout", "")))
        stem.with_suffix(".stderr").write_text(str(record.get("stderr", "")))
        return record

    def plan(self, cwd: Path, target: str) -> dict | str:
        """Read the entire plan; no exclusion is filtered out by the adapter."""
        result = self.call(["plan", target, "--json", "--project-root", str(cwd)], cwd)
        read = taste.regions(result.get("payload"))
        if isinstance(read, str):
            return read
        return read if type(result.get("exit")) is int and result["exit"] == 0 else "plan_failed"


def _baseline(played: Path) -> dict | str:
    """Check the declared precondition without writing to the retained delivery."""
    source = _load(played / "contract.json")
    recorded = _load(played / "play.json")
    checked = _load(played / "admission.json")
    if not isinstance(source, dict) or contract.contract_verdict(source) != "ok":
        return "baseline_contract_invalid"
    if contract.PUBLIC_AUTHORITY_PENDING in source:
        return contract.PUBLIC_AUTHORITY_PENDING
    if not isinstance(recorded, dict) or recorded.get("done") is not True:
        return "baseline_not_certified"
    if not isinstance(checked, dict) or checked.get("outcome") not in {"checked", "admitted"}:
        return "baseline_not_admitted"
    for path, rendered in (
        (played / source["path"], contract.render_module(source)),
        (played / "tests" / f"test_{Path(source['path']).stem}.py", contract.render_tests(source)),
    ):
        if rendered[0] != "ok" or path.read_text() != rendered[1]:
            return "baseline_changed"
    return source


def _writer_identities(folder: Path) -> dict:
    """Keep known writer identities and explicitly count historical unknown calls."""
    try:
        lines = (folder / "calls.jsonl").read_text().splitlines()
    except OSError:
        return {"known": [], "unknown": None}
    known, unknown = [], 0
    for line in lines:
        try:
            record = json.loads(line)
        except ValueError:
            unknown += 1
            continue
        identity = record.get("identity") if isinstance(record, dict) else None
        if premises.independence(identity, identity) == "premises:not_independent":
            known.append(identity)
        else:
            unknown += 1
    return {"known": known, "unknown": unknown}


def _choice_identity(choice: dict, writers: dict, seen: set) -> str:
    """A fresh separate invocation is required, never an asserted model self-review."""
    identity = choice.get("identity")
    if not isinstance(identity, dict) or identity.get("kind") != "model":
        return "choice_identity_missing"
    if premises.independence(identity, identity) != "premises:not_independent":
        return "choice_identity_invalid"
    call = identity["call"]
    if not call.startswith("taste-choice:") or call in seen:
        return "choice_identity_reused"
    if any(premises.independence(writer, identity) != "known" for writer in writers["known"]):
        return "choice_not_independent"
    seen.add(call)
    return "independent"


def _question(cli: _CLI, cwd: Path, before: dict, model_key: str, chat, writers: dict, seen: set, record: dict) -> dict | str:
    """One independent choice, ledger write, and current re-read; never a writer call."""
    prompt = (
        "Decide whether to leave this function or proceed with a bounded design rewrite. "
        "Return only disposition and reason, not code. This is a separate design judgment, not a behavior verdict. "
        "Consider the supplied lens evidence. Any rewrite must retain behavior, signatures, imports and declared functions.\n"
        + json.dumps(before, ensure_ascii=False, indent=2)
    )
    choice = local_calls.ask(model_key, prompt, _CHOICE_FORM, operation="taste-choice", chat=chat)
    record["choice"], record["writer_identities"] = choice, writers
    _save(cwd.parent / "choice.json", {"choice": choice, "writer_identities": writers})
    if not isinstance(choice, dict) or choice.get("outcome") != "admitted":
        return "choice_unavailable"
    independence = _choice_identity(choice, writers, seen)
    record["independence"] = independence
    if independence != "independent":
        return independence
    value = choice.get("value")
    if not isinstance(value, dict) or not local_calls.matches(value, _CHOICE_FORM):
        return "choice_invalid"
    result = cli.call([
        "flag", before["region"], "--style", "--" + value["disposition"],
        "--note", value["reason"], "--json", "--project-root", str(cwd),
    ], cwd)
    payload = result.get("payload")
    record["judgment"] = payload
    if type(result.get("exit")) is not int or result["exit"] != 0 or not isinstance(payload, dict) or any(
        payload.get(key) != expected for key, expected in {
            "verdict": "RECORDED", "kind": "style_judgment", "region": before["region"], "disposition": value["disposition"],
        }.items()
    ):
        return "judgment_unrecorded"
    rows = cli.plan(cwd, before["region"])
    if isinstance(rows, str):
        return rows
    after = rows.get(before["region"].partition("::")[2])
    if after is None or after.get("judgment") != value["disposition"]:
        return "judgment_not_current"
    return after


def _revision(source: dict, qualname: str) -> tuple:
    """Reopen the target's existing cells while retaining objects and all declarations."""
    code, revised, detail = contract.reissue(source, qualname)
    if code != "reissued":
        return code, revised, detail
    revised["objects"] = deepcopy(source["objects"])
    revised["revises"] = contract.contract_digest(source)
    node = contract._find(revised, qualname)[0]
    node["objects"] = deepcopy(contract._find(source, qualname)[0]["objects"])
    return code, revised, detail


def _interface(source: dict, candidate: object, qualname: str) -> str:
    """Only the target's body may change; hidden helpers/imports are contract revisions."""
    if not isinstance(candidate, dict) or contract.contract_verdict(candidate) != "ok":
        return "candidate_contract_invalid"
    old, new = deepcopy(source), deepcopy(candidate)
    if new.get("revises") != contract.contract_digest(source):
        return "contract_change"
    # This mechanical ancestry link permits admission to revise the existing
    # target. It grants no new function, import, object or behavioral obligation.
    new.pop("revises", None)
    old.pop("revises", None)
    original, revised = contract._find(old, qualname)[0], contract._find(new, qualname)[0]
    if original is None or revised is None:
        return "contract_change"
    unchanged = original["code"] == revised["code"]
    original["code"] = revised["code"] = None
    old.setdefault("added_imports", [])
    new.setdefault("added_imports", [])
    if old != new:
        return "contract_change"
    # A declaration smuggled inside the body is still a declaration. Comparing
    # whole rendered trees also catches imports that did not use added_imports.
    shapes = []
    for held in (source, candidate):
        code, rendered = contract.render_module(held)
        if code != "ok":
            return "candidate_unrenderable"
        shapes.append([
            ast.dump(node, include_attributes=False) if isinstance(node, (ast.Import, ast.ImportFrom)) else
            (type(node).__name__, getattr(node, "name", None))
            for node in ast.walk(ast.parse(rendered))
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda, ast.Import, ast.ImportFrom))
        ])
    if shapes[0] != shapes[1]:
        return "contract_change"
    return "unchanged_reply" if unchanged else "same_interface"


_TREE_SCOPE = "module bytes + tests/test_<module>.py bytes; other Python files compared as an inventory"


def _tree(folder: Path, source: dict) -> dict | None:
    """Exact-byte digests of the module and its intent tests: the pair a verdict is about (``_TREE_SCOPE``).

    The supported single-unit path renders one module that imports only the standard library (contract imports
    and ``added_imports``), so no sibling module can be imported by it. Another Python file could still be
    collected beside the tests; ``siblings`` therefore inventories every other ``*.py`` (excluding caches and
    Detective's ``tests/detective`` store, which the verification tool itself writes) as a separate check.
    An imported project owner or a multi-module layout is outside this path and is not covered by this check."""
    try:
        paths = {"module": folder / source["path"], "tests": folder / "tests" / f"test_{Path(source['path']).stem}.py"}
        pair = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in paths.items()}
        known = {path.resolve() for path in paths.values()}
        siblings = {
            path.relative_to(folder).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(folder.rglob("*.py"))
            if path.resolve() not in known and "__pycache__" not in path.parts
            and path.relative_to(folder).parts[:2] != ("tests", "detective")
        }
        return {**pair, "siblings": siblings}
    except OSError:
        return None


def _pair(tree: dict | None) -> tuple | None:
    return None if tree is None else (tree["module"], tree["tests"])


def _rewrite(cli: _CLI, cwd: Path, source: dict, qualname: str, before: dict, model_key: str, chat, record: dict) -> Path | str:
    """One play in a separate folder; the receipt copy's proof files stay frozen."""
    receipt = cwd.parent / "receipt.json"
    taken = cli.call(["receipt", before["region"], "-o", str(receipt), "--project-root", str(cwd)], cwd)
    evidence = _load(receipt)
    record["receipt"] = evidence
    if type(taken.get("exit")) is not int or taken["exit"] != 0 or not isinstance(evidence, dict) or evidence.get("proof_status") != "passed" or evidence.get("functionally_complete") is not True:
        return "receipt_unavailable"
    code, revised, detail = _revision(source, qualname)
    record["reissue"] = {"outcome": code, "detail": detail}
    if code != "reissued":
        return "reissue:" + code
    contract_path = cwd.parent / "rewrite.contract.json"
    _save(contract_path, revised)
    candidate = cwd.parent / "candidate"
    # Preserve the actual model transport behavior and its bounded truncation
    # retry; one rewrite is one play, not an unconstrained repair loop.
    played = contract.play(
        contract_path, candidate, model_key, chat=chat,
        runner=(lambda argv: cli.call(argv, candidate)) if cli.runner is not None else None,
        contract_writer="retained contract", admission="taste preservation gate",
        repairs={qualname: {"prompt": taste.guidance(before)}},
    )
    record["play"] = played
    if not isinstance(played, dict) or played.get("outcome") != "written":
        return "rewrite:" + str(played.get("outcome", "unavailable")) if isinstance(played, dict) else "rewrite_unavailable"
    interface = _interface(source, _load(candidate / "contract.json"), qualname)
    record["interface"] = interface
    if interface == "unchanged_reply":
        return "template_no_change" if contract._find(source, qualname)[0].get("ast_template") is not None else interface
    if interface != "same_interface":
        return interface
    shutil.copyfile(candidate / source["path"], cwd / source["path"])
    proved = _tree(cwd, source)
    argv = ["verify-rewrite", str(receipt), before["region"], "--json", "--learn", "--project-root", str(cwd)]
    if "paired budget" in (before.get("gate") or ""):
        argv.append("--budget")
    verified = cli.call(argv, cwd)
    record["verification"] = verified.get("payload")
    rows = cli.plan(candidate, before["region"])
    record["after_plan"] = rows
    after = rows.get(before["region"].partition("::")[2]) if isinstance(rows, dict) else None
    record["after"] = after
    # Preservation was measured on the copy; the after-read, certification and admission concern the play folder.
    # They agree only when both hold the same module and tests, before and after both tools ran.
    after_tree, candidate_tree = _tree(cwd, source), _tree(candidate, source)
    record["trees"] = {"scope": _TREE_SCOPE, "verified_before": proved, "verified_after": after_tree, "candidate": candidate_tree}
    # The pair must be unchanged by the tool. Siblings are compared before it ran (the tool may add files).
    same_tree = (proved is not None and candidate_tree is not None and _pair(proved) == _pair(after_tree) == _pair(candidate_tree)
                 and proved["siblings"] == candidate_tree["siblings"])
    accepted = taste.improvement(before, after, record["verification"], played.get("done") is True, True)
    # A reported PRESERVED payload with a failed CLI invocation is not success.
    if accepted == "improved" and (type(verified.get("exit")) is not int or verified["exit"] != 0):
        accepted = "verification_failed"
    if accepted == "improved" and not same_tree:
        accepted = "verified_tree_differs"
    record["improvement"] = accepted
    return candidate if accepted == "improved" else accepted


def _attempt(cli: _CLI, selected: Path, folder: Path, qualname: str, region: str, model_key: str, chat, target, seen: set, record: dict) -> Path:
    """A single function's optional attempt; only admission can replace selected."""
    cwd = folder / "preservation"
    shutil.copytree(selected, cwd)
    rows = cli.plan(cwd, region)
    record["plan"] = rows
    if isinstance(rows, str):
        record["outcome"] = rows
        return selected
    before = rows.get(region.partition("::")[2])
    record["before"] = before
    if not isinstance(before, dict):
        record["outcome"] = "region_missing"
        return selected
    move = taste.next_move(before)
    record["move"] = move
    if move == "ask":
        before = _question(cli, cwd, before, model_key, chat, _writer_identities(selected), seen, record)
        record["after_choice"] = before
        if isinstance(before, str):
            record["outcome"] = before
            return selected
        move = taste.next_move(before)
        record["move"] = move
    if move != "rewrite":
        record["outcome"] = "left" if move == "leave" else "reported"
        return selected
    source = _load(selected / "contract.json")
    if not isinstance(source, dict):
        record["outcome"] = "baseline_contract_unreadable"
        return selected
    template = contract._find(source, qualname)[0].get("ast_template")
    if isinstance(template, dict) and not template.get("holes") and template.get("choices") and all(len(options) == 1 for options in template["choices"].values()):
        record["outcome"] = "template_fixed"
        return selected
    candidate = _rewrite(cli, cwd, source, qualname, before, model_key, chat, record)
    if isinstance(candidate, str):
        record["outcome"] = candidate
        return selected
    admitted = admission.admit(candidate, target=target, model_key=model_key)
    record["admission"] = admitted
    if admitted.get("outcome") not in {"checked", "admitted"}:
        record["outcome"] = "admission:" + str(admitted.get("outcome", "unavailable"))
        return selected
    record["outcome"] = "improved"
    return candidate


def run_taste(played: Path, out: Path, model_key: str, *, chat=None, runner=None, target=None) -> dict:
    """Run one bounded optional pass and retain the last valid delivery on every refusal."""
    selected, out = Path(played).resolve(), Path(out).resolve()
    record = {"outcome": "unavailable", "selected": str(selected), "regions": []}
    # A recursive output tree cannot be copied safely, and an existing attempt
    # cannot serve as a fresh receipt or fresh model-choice provenance.
    if out.exists() or out.is_relative_to(selected) or selected.is_relative_to(out):
        return {**record, "reason": "output_not_fresh"}
    try:
        source = _baseline(selected)
        if isinstance(source, str):
            return {**record, "reason": source}
        out.mkdir(parents=True)
        cli = _CLI(out, runner)
        initial = out / "baseline"
        shutil.copytree(selected, initial)
        rows = cli.plan(initial, source["path"])
        record["plan"] = rows
        if isinstance(rows, str):
            record["reason"] = rows
        else:
            record["outcome"] = "unchanged"
            record["reason"] = "plan_empty" if not rows else "read_complete"
            targets = {region: name for name, region in contract.detective_targets(source)}
            seen: set = set()
            for index, row in enumerate(rows.values()):
                region = row["region"]
                item = {"region": region, "initial": row}
                record["regions"].append(item)
                if region not in targets:
                    item["outcome"] = "contract_target_missing"
                    continue
                try:
                    candidate = _attempt(cli, selected, out / f"region_{index:03d}", targets[region], region, model_key, chat, target, seen, item)
                    if candidate != selected:
                        selected = candidate
                        record.update(outcome="improved", selected=str(selected), admission=item["admission"])
                except Exception as exc:  # noqa: BLE001 — one optional trial cannot discard delivery
                    item.update(outcome="attempt_unavailable", error=type(exc).__name__, detail=str(exc))
                _save(out / f"region_{index:03d}.json", item)
    except Exception as exc:  # noqa: BLE001 — the pass records its failure and retains its baseline
        record.update(reason="taste_unavailable", error=type(exc).__name__, detail=str(exc))
    if out.is_dir():
        try:
            _save(out / "taste.json", record)
        except OSError:
            record["record_error"] = "taste_record_unwritable"
    return record
