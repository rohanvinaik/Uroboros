"""Compare two source-bound observer receipts and test a bounded repair question.

compare records measured gains and losses on one frozen observer basis.
investigate asks whether a proper subset of verified method replacements can
preserve the incumbent passes and add a witnessed pass. It delegates observation
to the build and retains exact probe receipts for this run only. A probe verdict
applies to its full source in that experiment.
"""

from __future__ import annotations

import ast
import hashlib
import json
from dataclasses import dataclass, field
from itertools import combinations

from . import interface_shape, state_contract


def source_sha256(source):
    return hashlib.sha256(source.encode()).hexdigest()


def _receipt_sha256(receipt):
    return source_sha256(json.dumps(receipt, sort_keys=True, ensure_ascii=False))


def _index(receipt):
    rows = receipt.get("rows", [])
    indexed = {row["id"]: row for row in rows}
    return indexed if len(indexed) == len(rows) else None


def _verdict(row):
    verdict = state_contract.observed_verdict(row)
    return "unobserved" if state_contract.unencoded_return(row) and verdict != "contradicted" else verdict


def compare(before, after, *, baseline, candidate, basis, candidate_basis, scope):
    """Return source-aware evidence, using only opposed observed verdicts as changes."""
    result = {
        "baseline": baseline,
        "candidate": candidate,
        "basis": basis,
        "candidate_basis": candidate_basis,
        "baseline_observation": _receipt_sha256(before),
        "candidate_observation": _receipt_sha256(after),
        "scope": list(scope),
        "gained": [],
        "lost": [],
        "changes": [],
        "unavailable": [],
    }
    if basis != candidate_basis:
        return dict(
            result, code="interface:probe_basis_changed", next_action="preserve_basis"
        )
    if any(item["code"] != "interface:observed" for item in (before, after)):
        return dict(
            result,
            code="interface:probe_unobserved",
            next_action="inspect_measurement",
            observation_codes=[before["code"], after["code"]],
        )
    old_inventory = sorted(before["test_inventory"])
    new_inventory = sorted(after["test_inventory"])
    result["test_inventory"] = {"before": old_inventory, "after": new_inventory}
    old, new = _index(before), _index(after)
    if (
        old_inventory != new_inventory
        or len(set(old_inventory)) != len(old_inventory)
        or old is None
        or new is None
    ):
        return dict(
            result, code="interface:probe_basis_changed", next_action="preserve_basis"
        )
    expected_tests = set(old_inventory)
    if any(
        {name for name in rows if name.startswith("test:")} - expected_tests
        for rows in (old, new)
    ):
        return dict(
            result, code="interface:probe_basis_changed", next_action="preserve_basis"
        )
    expected_rows = old.keys() | new.keys() | expected_tests
    if missing := {
        label: sorted(expected_rows - rows.keys())
        for label, rows in (("before", old), ("after", new))
        if expected_rows - rows.keys()
    }:
        return dict(
            result,
            code="interface:probe_unobserved",
            next_action="inspect_measurement",
            missing=missing,
        )
    for key in sorted(old):
        first, second = _verdict(old[key]), _verdict(new[key])
        if (first, second) == ("contradicted", "passed"):
            result["gained"].append(key)
        elif (first, second) == ("passed", "contradicted"):
            result["lost"].append(key)
        elif first not in {"passed", "contradicted"} or second not in {
            "passed",
            "contradicted",
        }:
            result["unavailable"].append(
                {
                    "id": key,
                    "before": first,
                    "after": second,
                    "original_before": old[key]["status"],
                    "original_after": new[key]["status"],
                }
            )
            continue
        else:
            continue
        result["changes"].append({"id": key, "before": old[key], "after": new[key]})
    if result["gained"] and result["lost"]:
        return dict(
            result, code="interface:probe_mixed", next_action="test_proper_subpatch"
        )
    if result["lost"]:
        return dict(
            result, code="interface:probe_loss", next_action="restore_prior_behavior"
        )
    if result["gained"]:
        return dict(
            result, code="interface:probe_gain", next_action="check_preservation"
        )
    return dict(
        result, code="interface:probe_no_change", next_action="reconsider_transition"
    )


def _methods(tree, class_name):
    matches = [
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == class_name
    ]
    if len(matches) != 1:
        return None
    methods = {}
    for node in matches[0].body:
        if isinstance(node, ast.FunctionDef):
            if node.name in methods:
                return None
            methods[node.name] = (node, node.body)
            node.body = []
    return methods


def _replacements(incumbent, candidate, class_name):
    before, after = (
        ast.parse(source, type_comments=True) for source in (incumbent, candidate)
    )
    proposal = ast.dump(after)
    old, new = (_methods(tree, class_name) for tree in (before, after))
    if old is None or new is None or ast.dump(before) != ast.dump(after):
        return None, proposal
    definitions = {}
    for name in sorted(new):
        definition, body = new[name]
        if [ast.dump(node) for node in body] != [
            ast.dump(node) for node in old[name][1]
        ]:
            definition.body = body
            definitions[name] = ast.unparse(definition)
    return definitions, proposal


@dataclass
class Learning:
    """Retain measurements on the exact incumbent and basis for the current build."""

    receipts: list = field(default_factory=list)
    remaining: int = 6

    def find(self, proof):
        keys = ("baseline", "basis", "candidate", "baseline_observation")
        return next(
            (
                item
                for item in self.receipts
                if all(item["transition"][key] == proof[key] for key in keys)
            ),
            None,
        )

    def constraints(self, incumbent):
        """Render only scoped consequences that an observation established."""
        constraints = []
        for item in self.receipts:
            proof = item["transition"]
            if incumbent not in {proof["baseline"], proof["candidate"]}:
                continue
            if item["code"] == "interface:probe_unresolved" and not proof["gained"]:
                continue
            constraints.append(
                {
                    "probe": proof["candidate"],
                    "incumbent_at_probe": proof["baseline"],
                    "basis": proof["basis"],
                    "methods": item["methods"],
                    "outcome": item["code"],
                    "gained": proof["gained"],
                    "lost": proof["lost"],
                }
            )
        return constraints


def investigate(
    incumbent,
    candidate,
    transition,
    *,
    frame,
    class_name,
    before,
    learning,
    measure,
    eligible,
    progress=None,
    mixed_progress=False,
):
    """Measure bounded proper subpatches; return the receipt and any selected source."""
    report = {
        "baseline": transition["baseline"],
        "candidate": transition["candidate"],
        "probes": [],
    }
    if transition["code"] != "interface:probe_mixed" and not mixed_progress:
        return dict(
            report, code="interface:probe_not_applicable", next_action="continue_repair"
        ), None
    if (
        source_sha256(incumbent) != transition["baseline"]
        or source_sha256(candidate) != transition["candidate"]
    ):
        return dict(
            report, code="interface:probe_source_changed", next_action="preserve_basis"
        ), None
    try:
        definitions, proposal = _replacements(incumbent, candidate, class_name)
    except (SyntaxError, ValueError, RecursionError):
        definitions = None
    if definitions is None or not 2 <= len(definitions) <= 6:
        return dict(
            report,
            code="interface:probe_unsupported_scope",
            next_action="continue_repair",
        ), None

    replacements: dict[str, str] = definitions

    def patch(methods):
        raw = "\n\n".join(replacements[name] for name in methods)
        return interface_shape.apply_patch(
            frame["source"], incumbent, frame["module"], raw, frame.get("methods")
        )

    replay = patch(definitions)
    if (
        replay["outcome"] != "written"
        or ast.dump(ast.parse(replay["source"], type_comments=True)) != proposal
    ):
        return dict(
            report,
            code="interface:probe_reconstruction_refused",
            next_action="continue_repair",
        ), None

    unresolved = False
    for size in range(1, len(definitions)):
        for methods in combinations(definitions, size):
            trial = patch(methods)
            if trial["outcome"] != "written":
                report["probes"].append(
                    {
                        "methods": list(methods),
                        "code": "interface:probe_patch_refused",
                        "patch": trial,
                    }
                )
                unresolved = True
                continue
            source = trial["source"]
            reconstructed, _ = _replacements(incumbent, source, class_name)
            if reconstructed != {name: definitions[name] for name in methods}:
                report["probes"].append(
                    {
                        "methods": list(methods),
                        "code": "interface:probe_reconstruction_refused",
                    }
                )
                unresolved = True
                continue
            provenance = {
                "baseline": transition["baseline"],
                "candidate": source_sha256(source),
                "basis": transition["basis"],
            }
            previous = learning.find(
                {
                    **provenance,
                    "baseline_observation": transition["baseline_observation"],
                }
            )
            if previous is not None:
                report["probes"].append(dict(previous, reused=True))
                unresolved |= previous["code"] == "interface:probe_unresolved"
                continue
            if not learning.remaining:
                return dict(
                    report, code="interface:probe_budget", next_action="continue_repair"
                ), None
            learning.remaining -= 1
            receipt, location = measure(source, len(report["probes"]) + 1)
            proof = compare(
                before,
                receipt,
                candidate_basis=transition["basis"],
                scope=methods,
                **provenance,
            )
            checked_progress = progress(receipt, proof) if progress is not None else None
            accepted = eligible(receipt) and (
                proof["code"] == "interface:probe_gain" if checked_progress is None
                else checked_progress["progress"] and checked_progress["preserved"]
            )
            unavailable = any(
                item["before"] != "unjudged" or item["after"] != "unjudged"
                for item in proof["unavailable"]
            )
            witnessed_loss = bool(proof["lost"])
            if checked_progress is not None and "checked_losses" in checked_progress:
                witnessed_loss = any(checked_progress["checked_losses"].values())
                unavailable |= any(checked_progress["unavailable"].values())
            decided = (
                accepted
                or witnessed_loss
                or (proof["code"] == "interface:probe_no_change" and not unavailable)
            )
            code = (
                "interface:probe_selected"
                if accepted
                else "interface:probe_rejected"
                if decided
                else "interface:probe_unresolved"
            )
            item = {
                "methods": list(methods),
                "candidate": provenance["candidate"],
                "code": code,
                "path": str(location),
                "transition": proof,
            }
            if checked_progress is not None:
                item["receiver_progress"] = checked_progress
            report["probes"].append(item)
            learning.receipts.append(item)
            unresolved |= not decided
            if accepted:
                return dict(
                    report,
                    code=code,
                    next_action="retain_probe",
                    selected=provenance["candidate"],
                    selected_path=str(location),
                ), (source, receipt, location)
    code = "interface:probe_no_answer" if unresolved else "interface:probe_unseparable"
    return dict(report, code=code, next_action="continue_repair"), None
