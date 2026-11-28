"""Stock build construction for a supplied class interface and observable call histories.

run owns the pre-code contract, baseline, bounded writer requests, fresh checks
and selection. A checked_histories receipt covers the exact recorded histories
and supplied tests. It carries neither mutation standing nor Git placement.
"""

from __future__ import annotations

import hashlib
import json
import keyword
import subprocess
import sys
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

from . import (
    contract,
    detective,
    interface_calls,
    interface_repair,
    interface_shape,
    interface_transition,
    model,
    receiver_specification,
    state_contract,
)


def options(parser):
    parser.add_argument(
        "--interface", help="Python file declaring the public class or the base of the editable subclass"
    )
    parser.add_argument("--starter", help="editable subclass source, optionally a previous selected implementation")
    parser.add_argument("--method", action="append", help="public method in scope (repeatable, defaults to all)")
    parser.add_argument("--behavior-test", action="append", help="supplied unittest file (repeatable)")
    parser.add_argument("--behavior-python", help="interpreter with the supplied tests' dependencies")
    parser.add_argument("--interface-attempts", type=int, choices=range(1, 17))


def attach(spec, args):
    if not isinstance(spec, dict) or set(spec) != {"path", "prose"} or not args.interface:
        raise ValueError("supply --interface with a prose brief")
    path = Path(args.interface)
    tests = {}
    for name in args.behavior_test or ():
        test = Path(name)
        if test.name in tests:
            raise ValueError("duplicate test module " + test.name)
        tests[test.name] = test.read_text()
    in_place = not args.starter or Path(spec["path"]).stem == path.stem
    spec["interface"] = {
        "module": None if in_place else path.stem,
        "source": path.read_text(),
        "starter": Path(args.starter or path).read_text(),
        "tests": tests,
        "methods": args.method,
    }


def _save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=1) + "\n")


def _hash(source):
    return hashlib.sha256(source.encode()).hexdigest()


def _valid_module(name):
    return (
        isinstance(name, str)
        and name.isidentifier()
        and not keyword.iskeyword(name)
        and name not in sys.stdlib_module_names
    )


def _validate(spec, attempts):
    frame = spec["interface"]
    fields = {"module", "source", "starter", "methods", "tests", "histories"}
    if not isinstance(frame, dict) or not {"module", "source", "starter"} <= frame.keys() <= fields:
        return "interface:fields"
    if not all(isinstance(frame[k], str) and frame[k].strip() for k in ("source", "starter")):
        return "interface:source"
    path = Path(spec["path"])
    if (
        (frame["module"] is not None and not _valid_module(frame["module"]))
        or path.name != spec["path"]
        or not _valid_module(path.stem)
        or path.stem == frame["module"]
    ):
        return "interface:module"
    tests = frame.get("tests", {})
    if not isinstance(tests, dict) or any(
        not isinstance(k, str) or not k.endswith(".py") or not k[:-3].isidentifier() or not isinstance(v, str)
        for k, v in tests.items()
    ):
        return "interface:tests"
    if type(attempts) is not int or not 1 <= attempts <= 16:
        return "interface:attempts"
    return None


def _freeze_observer(folder):
    """All comparisons in this build must use identical worker source and obligation names."""
    directory = folder / "observer"
    directory.mkdir()
    hashes = {}
    for name in ("interface_observer.py", "receiver_changes.py"):
        source = Path(__file__).with_name(name).read_bytes()
        (directory / name).write_bytes(source)
        hashes[name] = hashlib.sha256(source).hexdigest()
    return directory, hashes


def _observe(directory, spec, cls, histories, python, observer):
    """Execute a read-only snapshot in the selected interpreter under the existing OS sandbox."""
    frame = spec["interface"]
    plan = {
        "workspace": str(directory.resolve()),
        "module": Path(spec["path"]).stem,
        "class_name": cls,
        "histories": histories,
        "tests": list(frame.get("tests", {})),
    }
    cmd = [str(python or sys.executable), "-I", "-B", str((observer / "interface_observer.py").resolve())]
    try:
        with TemporaryDirectory() as scratch:
            observed = subprocess.run(
                detective.sandboxed(cmd, Path(scratch)),
                cwd=scratch,
                input=json.dumps(plan),
                capture_output=True,
                text=True,
                timeout=15,
                check=True,
            )
        result = json.loads(observed.stdout)
        if (
            isinstance(result, dict)
            and isinstance(result.get("code"), str)
            and isinstance(result.get("rows"), list)
            and (result["code"] != "interface:observed" or isinstance(result.get("test_inventory"), list))
        ):
            return result
        return {"code": "interface:observer_unavailable", "detail": "Malformed observer receipt.", "rows": []}
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        return {"code": "interface:observer_unavailable", "detail": str(exc), "rows": []}


def _measure(directory, spec, shape, semantics, source, python, observer):
    frame = spec["interface"]
    directory.mkdir()
    (directory / spec["path"]).write_text(source)
    if frame["module"] is not None:
        (directory / (frame["module"] + ".py")).write_text(frame["source"])
    tests = directory / "tests"
    tests.mkdir()
    for name, body in frame.get("tests", {}).items():
        (tests / name).write_text(body)
    result = _observe(directory, spec, shape["class_name"], semantics["histories"], python, observer)
    _save(directory / "observations.json", result)
    return result


def _transition_basis(spec, shape, histories, python, observer_hashes):
    frame = spec["interface"]
    frozen = {
        "path": spec["path"],
        "module": frame["module"],
        "interface": _hash(frame["source"]),
        "tests": {name: _hash(body) for name, body in frame.get("tests", {}).items()},
        "test_order": list(frame.get("tests", {})),
        "class": shape["class_name"],
        "scope": shape["signatures"],
        "histories": histories,
        "interpreter": str(python or sys.executable),
        "observer": observer_hashes,
    }
    return _hash(json.dumps(frozen, ensure_ascii=False, sort_keys=True))


def _keeps_obligations(receipt, inventory, passed):
    return (
        receipt["code"] == "interface:observed"
        and set(receipt["test_inventory"]) == inventory
        and passed <= _disposition(receipt)[0]
    )


def _measure_probe(directory, spec, shape, semantics, python, observer, source, number):
    probe = directory / f"probe_{number:02d}"
    receipt = _measure(probe, spec, shape, semantics, source, python, observer)
    return receipt, (probe / spec["path"]).resolve()


def _feedback(observations, histories, *, basis=None, source_sha256=None):
    """Render a contradiction in execution order, on the receiver that produced it.

    A coverage receipt may choose which contradicted occurrence to show only when it measured these exact
    histories and this exact source. A matrix of another identity authorizes nothing. When coverage cannot
    decide (no measurable matrix, a foreign matrix, or no checked cover) the observer's own first
    contradiction stays visible, labeled ``selection``, and carries no claim about which edit is responsible."""
    witnesses = {}
    attested = basis is not None and receiver_specification.attests(basis, histories, source_sha256)
    preferred = receiver_specification.checked_witness(basis) if attested else None
    undecided = None if basis is None or preferred else (
        "coverage_undecided" if attested else "basis_identity_mismatch"
    )
    prefixes = {}
    for row in observations["rows"]:
        if "step" in row:
            number = int(row["id"].split(":")[1])
            step = row["step"]
            call = {k: step[k] for k in ("method", "args", "kwargs", "expect") if k in step}
            call.update(observed=row["observed"], status=row["status"])
            if "text" in step["source"]:
                call["brief"] = step["source"]["text"].strip()
            if "receiver_change" in row:
                call["attributes"] = row["receiver_change"]
            prefixes.setdefault(number, []).append(call)
        if row["status"] in {"passed", "unjudged"}:
            continue
        channel = "test" if row["id"].startswith("test:") else "history"
        if (channel == "history" and row["status"] == "contradicted"
                and preferred and row["id"] != preferred["id"]):
            continue
        if channel in witnesses:
            continue
        item = dict(row)
        if "step" in item:
            item = {
                "id": row["id"],
                "status": row["status"],
                "source": step["source"],
                "construct": histories[number].get("construct", {"args": [], "kwargs": {}}),
                "executed_prefix": list(prefixes[number]),
            }
        if channel == "history" and row["status"] == "contradicted" and undecided:
            item["selection"] = undecided
        witnesses[channel] = item
    if observations["code"] != "interface:observed":
        witnesses["measurement"] = {"code": observations["code"], "detail": observations.get("detail")}
    return witnesses


def _disposition(observations):
    passed = {r["id"] for r in observations["rows"] if r["status"] == "passed"}
    ready = (
        observations["code"] == "interface:observed"
        and bool(passed)
        and all(r["status"] in {"passed", "unjudged"} for r in observations["rows"])
    )
    return passed, ready


def _message(spec, shape, semantics, source, feedback):
    sig = "\n".join(shape["signatures"].values())
    obligations = []
    for history in semantics["histories"]:
        steps = [{k: v for k, v in step.items() if k != "source"} for step in history["steps"]]
        obligations.append({"construct": history["construct"], "steps": steps} if "construct" in history else steps)
    effects = semantics["observable_effects"]
    comparisons = ""
    if effects:
        comparisons = (
            "\nMatched examples where inserting one call changes a later result "
            "(zero-based history and step indices):\n" + json.dumps(effects, ensure_ascii=False)
        )
    return [
        {
            "role": "system",
            "content": (
                "Implement Python instance methods for a supplied class. The editor keeps every method you omit. "
                "Return one Python code block containing the complete definitions of the new or changed methods, "
                "including __init__ if needed. You may define helper methods. Keep the declared parameter names and signatures. "
                "Choose the representation yourself. Implement the general requirements for arbitrary valid inputs. "
                "Preserve earlier behavior. Do not repeat the interface, its docstrings, or tests."
            ),
        },
        {
            "role": "user",
            "content": f"{spec['prose']}\n\nPublic declarations in scope:\n{sig}\n\n"
            f"Checked contract to implement (each sequence starts with a fresh receiver):\n{json.dumps(obligations, ensure_ascii=False)}{comparisons}"
            f"\n\nCurrent editable module:\n{source}\n\n{feedback}\nSubmit methods for {shape['class_name']}.",
        },
    ]


def _failure(result, code, detail=None):
    result["residuals"].append({"code": code, "detail": detail})


def _repair_action(entry, ready):
    if ready:
        return "deliver"
    if entry["code"] == "interface:test_inventory_changed":
        return "preserve_inventory"
    if entry["code"] != "interface:observed":
        return "inspect_measurement"
    transition = entry.get("transition")
    evidence = entry if transition is None else transition
    if evidence.get("code") == "interface:probe_basis_changed":
        return "inspect_measurement"
    if evidence["lost"]:
        return "restore_prior_behavior"
    if transition is not None and (
        transition["code"] == "interface:probe_unobserved"
        or any(row["before"] == "passed" for row in transition["unavailable"])
    ):
        return "inspect_missing_observation"
    if entry["repeated"]:
        return "revise_repeated_source"
    if evidence["gained"]:
        return "retain_progress"
    return "reconsider_transition"


_DIRECTION = {
    "deliver": "The selected source satisfies the recorded obligations.",
    "preserve_inventory": "The supplied suite discovered different obligations. Preserve the original test inventory.",
    "inspect_measurement": "The candidate could not be observed under the supplied setup. Inspect the reported error.",
    "inspect_missing_observation": (
        "Inspect why the observer could not check the recorded behavior. "
        "If a previously passing obligation was not observed, re-establish that check."
    ),
    "restore_prior_behavior": "Restore the previously passing obligations lost by this edit.",
    "revise_repeated_source": "This exact source was already tried. Trace the disagreement and change the responsible method.",
    "retain_progress": "Keep the gains and trace the remaining disagreement back through earlier calls.",
    "reconsider_transition": "The edit resolved no new obligation. Trace the first disagreement back through earlier calls.",
}


def run(folder, result, model_key, chat, attempts, python):
    from .build import _write

    spec = result["original"]
    code = _validate(spec, attempts)
    if code:
        return _failure(result, code)
    if detective.sandbox_state() != "sandboxed":
        return _failure(result, "interface:sandbox_unavailable")
    frame = spec["interface"]
    shape = interface_shape.inspect_interface(
        frame["source"], frame["starter"], frame["module"], active=frame.get("methods")
    )
    if shape["outcome"] != "ready":
        return _failure(result, shape["code"], shape.get("detail"))
    semantics = state_contract.derive(spec["prose"], shape["signatures"], frame.get("histories"))
    if semantics["code"] == "state_contract:no_evidence" and "histories" not in frame:
        from .state_proposal import derive_from_prose

        semantics = derive_from_prose(spec["prose"], shape["signatures"], model_key, chat=chat)
    _write(folder, "receiver_contract", {"interface": shape, "semantics": semantics}, result)
    if semantics["outcome"] != "ready":
        return _failure(result, semantics["code"], semantics.get("detail"))
    histories = semantics["histories"]
    _write(folder, "specification_complexity", receiver_specification.measure(histories), result)
    result.update(stage="interface_check", standing="finite_receiver_histories", attempts=[])
    observer, result["observer_sha256"] = _freeze_observer(folder)
    learning = interface_transition.Learning()
    result["transition_learning"] = learning.receipts
    frozen = _transition_basis(spec, shape, histories, python, result["observer_sha256"])
    start = frame["starter"]
    baseline = _measure(folder / "baseline", spec, shape, semantics, start, python, observer)
    passed, ready = _disposition(baseline)
    if baseline["code"] != "interface:observed":
        return _failure(result, baseline["code"], baseline.get("detail"))
    inventory = set(baseline["test_inventory"])
    selected = folder / "baseline" / spec["path"]
    current_measurement = baseline
    whole = receiver_specification.measure(histories, baseline, source_sha256=_hash(start))
    _save(selected.parent / "specification_complexity.json", whole)
    construction = None
    tried_methods = set()
    previous_limit = previous_telemetry = None
    behavioral_feedback = ""
    if not ready:
        evidence = interface_repair.assess(selected, spec, shape, semantics, baseline, _hash(start), focus=True, basis=whole)
        _save(selected.parent / "repair_guidance.json", evidence)
        behavioral_feedback = (
            "Python ran the starter. Trace the observed disagreement through this receiver's calls. "
            "A correct return may still leave a later call without the state it needs.\n"
            + json.dumps(_feedback(baseline, histories, basis=whole, source_sha256=_hash(start)), ensure_ascii=False)
            + interface_repair.render(evidence)
        )
    feedback = behavioral_feedback
    seen = {_hash(start)}
    profile = contract.MODELS[model_key]
    thinking = True
    for i in range(1, attempts + 1):
        if ready:
            break
        directory = folder / f"attempt_{i:02d}"
        directory.mkdir()
        digest = _hash(start)
        constraints = learning.constraints(digest)
        additional = (
            "\nChecked consequences from exact probe sources: "
            + json.dumps(constraints, ensure_ascii=False)
        ) if constraints else ""
        messages = _message(spec, shape, semantics, start, feedback + additional)
        prepare = partial(
            interface_calls.prepare, model_key, profile, spec, shape, semantics, messages,
            current_measurement, digest, thinking, previous_limit, previous_telemetry, whole=whole,
        )
        sizing, wire = prepare(construction)
        if sizing["outcome"] == "decompose" and construction is None:
            _save(directory / "decomposition.json", sizing)
            construction = interface_repair.next_construction(evidence, start, shape, tried_methods)
            if construction is not None:
                sizing, wire = prepare(construction)
        _save(directory / "budget.json", sizing)
        if wire is None:
            return _failure(result, sizing["code"], {"budget": str(directory / "budget.json")})
        api, endpoint, payload = wire
        _save(directory / "request.json", payload)
        entry = {"number": i, "baseline": digest, "directory": str(directory), "model": payload["model"]}
        if construction:
            entry["construction"] = {"method": construction["method"], "source_sha256": digest}
            tried_methods.add((digest, construction["method"]))
        result["attempts"].append(entry)
        try:
            raw, telemetry = (chat or model.chat)(endpoint, payload, sizing["timeout_seconds"], api)
        except (model.TransportError, TimeoutError, OSError) as exc:
            entry.update(code="interface:transport_unavailable", detail=str(exc))
            _save(directory / "decision.json", entry)
            return _failure(result, entry["code"], entry["detail"])
        (directory / "reply.txt").write_text(raw)
        entry["telemetry"] = telemetry
        patch = interface_calls.decode(frame, start, raw, construction)
        previous_limit = previous_telemetry = None
        if patch["outcome"] != "written":
            entry.update(code=patch["code"], detail=patch.get("detail"))
            if "reason" in patch:
                entry["reason"] = patch["reason"]
            feedback = (
                behavioral_feedback + f"\nThe latest reply could not fill the methods: {patch}. "
                "That reply produced no new behavioral observation. Edit the supplied baseline."
            )
            if telemetry.get("done_reason") == "length":
                previous_limit = sizing["write_budget"]["num_predict"]
                previous_telemetry = telemetry
                thinking = False
            else:
                construction = None
        else:
            source = patch["source"]
            digest = _hash(source)
            entry.update(candidate=digest, methods=patch["methods"], repeated=digest in seen)
            seen.add(digest)
            measured = _measure(directory / "candidate", spec, shape, semantics, source, python, observer)
            new, candidate_ready = _disposition(measured)
            decision = measured["code"]
            candidate_basis = receiver_specification.measure(histories, measured, source_sha256=digest)
            witness = _feedback(measured, histories, basis=candidate_basis, source_sha256=digest)
            if decision == "interface:observed":
                candidate_inventory = set(measured["test_inventory"])
                if candidate_inventory != inventory:
                    decision = "interface:test_inventory_changed"
                    witness = {
                        "missing": sorted(inventory - candidate_inventory),
                        "added": sorted(candidate_inventory - inventory),
                    }
                    entry["inventory_change"] = witness
            prior_source = start
            keep = _keeps_obligations(measured, inventory, passed)
            entry.update(code=decision, selected=keep, gained=sorted(new - passed), lost=sorted(passed - new))
            transition = interface_transition.compare(
                current_measurement, measured, baseline=entry["baseline"], candidate=digest,
                basis=frozen, candidate_basis=frozen, scope=patch["methods"],
            )
            entry["transition"] = transition
            probe_selection = None
            if not keep and transition["code"] == "interface:probe_mixed":
                measure_probe = partial(_measure_probe, directory, spec, shape, semantics, python, observer)
                experiment, probe_selection = interface_transition.investigate(
                    start, source, transition, frame=frame, class_name=shape["class_name"],
                    before=current_measurement, learning=learning, measure=measure_probe,
                    eligible=partial(_keeps_obligations, inventory=inventory, passed=passed),
                )
                entry["experiment"] = experiment
            if keep:
                passed, ready, start, selected = new, candidate_ready, source, directory / "candidate" / spec["path"]
                current_measurement = measured
                whole = candidate_basis
                _save(selected.parent / "specification_complexity.json", whole)
            entry["next_action"] = _repair_action(entry, ready)
            if probe_selection is not None:
                start, current_measurement, selected = probe_selection
                passed, ready = _disposition(current_measurement)
                entry["next_action"] = "deliver" if ready else "retain_progress"
                probe_digest = _hash(start)
                seen.add(probe_digest)
                whole = receiver_specification.measure(histories, current_measurement, source_sha256=probe_digest)
                _save(selected.parent / "specification_complexity.json", whole)
                evidence = interface_repair.assess(
                    selected, spec, shape, semantics, current_measurement, probe_digest, focus=not ready,
                    prior_source=prior_source, basis=whole,
                )
                _save(selected.parent / "repair_guidance.json", evidence)
                behavioral_feedback = (
                    "A measured proper subpatch is the current baseline. "
                    "It preserved previous passes and resolved a witnessed contradiction.\n"
                    + json.dumps(_feedback(current_measurement, histories, basis=whole, source_sha256=probe_digest), ensure_ascii=False)
                    + interface_repair.render(evidence)
                )
                feedback, construction = behavioral_feedback, None
                _save(directory / "decision.json", entry)
                continue
            if decision in {"interface:observer_unavailable", "interface:observation_error"}:
                _save(directory / "decision.json", entry)
                return _failure(result, decision, measured.get("detail"))
            behavioral_feedback = (
                (
                    "Changes retained."
                    if keep
                    else "Rolled back. Observations below concern this attempted edit:\n" + raw
                )
                + "\n"
                + _DIRECTION[entry["next_action"]]
                + "\nAn earlier call can return the expected value yet fail to preserve information a later call needs. "
                "Attribute observations describe this implementation only. Choose the method edits yourself."
                + "\n"
                + json.dumps(witness, ensure_ascii=False)
            )
            feedback = behavioral_feedback
            construction = None
            if not ready:
                candidate_path = directory / "candidate" / spec["path"]
                candidate_evidence = interface_repair.assess(
                    candidate_path, spec, shape, semantics, measured, digest, focus=decision == "interface:observed",
                    prior_source=prior_source, basis=candidate_basis,
                )
                _save(candidate_path.parent / "repair_guidance.json", candidate_evidence)
                behavioral_feedback += interface_repair.render(candidate_evidence)
                feedback = behavioral_feedback
                if keep:
                    evidence = candidate_evidence
                    if not entry["gained"]:
                        construction = interface_repair.next_construction(evidence, start, shape, tried_methods)
        _save(directory / "decision.json", entry)
    if not ready:
        return _failure(
            result, "interface:repair_ceiling", {"last_baseline": str(selected), "observations_passed": len(passed)}
        )
    # The receipt names the exact bytes on disk that the observer ran, not the string the loop believes it selected.
    # Text decoding would fold CRLF into LF, so the file is hashed as bytes and compared with the encoded source.
    try:
        recorded = hashlib.sha256(selected.read_bytes()).hexdigest()
    except OSError as exc:
        return _failure(result, "interface:selected_source_unreadable", {"selected": str(selected), "error": type(exc).__name__})
    if recorded != _hash(start):
        return _failure(result, "interface:selected_source_changed", {"selected": str(selected), "found_sha256": recorded})
    # Steps with no declared expectation are observed, never judged. They stay visible beside the judged passes.
    unjudged = sum(row["status"] == "unjudged" for row in current_measurement["rows"])
    result.update(
        outcome="checked_histories",
        selected=str(selected.resolve()),
        selected_sha256=_hash(start),
        observations_passed=len(passed),
        observations_unjudged=unjudged,
    )
