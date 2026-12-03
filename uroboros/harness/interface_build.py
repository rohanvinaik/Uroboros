"""Stock build construction for a supplied class interface and observable call histories.

run owns the pre-code contract, baseline, bounded writer requests, fresh checks
and selection. A checked_histories receipt covers the exact recorded histories
and supplied tests. It carries neither mutation standing nor Git placement.
Current ordinary receiver builds seat bounded keyed relations or independently
reviewed relational openings before observing the first writer source. Their
checks and scoped successors use the same frozen public-history observer.
An unimplemented shell with no checked foothold opens ordinary suite
construction before it can license repair of a particular implementation.
Routing plans may be absent; production requests use canonical AST construction
plans with Python suite proposals or structured exact-site replies.
run_archived and run_archived_ast reproduce historical text and v2–v5 traces
through explicit offline entries.
After a checked production edit, receiver_reasoning can constrain the next
typed construction on the source selected by the ordinary observer and epoch
rules. Receipts link only to a request issued on the same source and basis.
A rejected return can furnish a separate compiler phase trial. Selection
requires a fresh gain on its triggering prefix and preservation of the
retained source's checked behavior.
"""

from __future__ import annotations

import hashlib
import json
import keyword
import subprocess
import sys
from copy import deepcopy
from dataclasses import replace
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

from . import (
    budget,
    contract,
    detective,
    interface_calls,
    interface_repair,
    interface_shape,
    interface_transition,
    model,
    receiver_ast,
    receiver_basis,
    receiver_communication,
    receiver_construction,
    receiver_inquiry,
    receiver_keyed,
    receiver_norms,
    receiver_operation_repair,
    receiver_output,
    receiver_phase_repair,
    receiver_program_python,
    receiver_progress,
    receiver_public_relation,
    receiver_public_trial,
    receiver_python,
    receiver_reasoning,
    receiver_repair_move,
    receiver_roles,
    receiver_semantic,
    receiver_specification,
    receiver_test_intake,
    state_binding_authoring,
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
    bindings = parser.add_mutually_exclusive_group()
    bindings.add_argument(
        "--state-bindings",
        metavar="FILE",
        help="authored state bindings for a prose receiver brief",
    )
    bindings.add_argument(
        "--derive-state-bindings",
        action="store_true",
        help="propose and independently review state bindings",
    )


def attach(spec, args):
    if not isinstance(spec, dict) or set(spec) != {"path", "prose"} or not args.interface:
        raise ValueError("supply --interface with a prose brief")
    bindings = getattr(args, "state_bindings", None)
    derive = getattr(args, "derive_state_bindings", False)
    derive_semantic = getattr(args, "derive_receiver_semantics", False)
    if derive_semantic and (bindings is not None or derive):
        raise ValueError("choose receiver semantic or state binding authoring, not both")
    if derive_semantic and not getattr(args, "path", None):
        raise ValueError("--derive-receiver-semantics requires --interface and --path with a prose brief")
    if (bindings is not None or derive) and not getattr(args, "path", None):
        raise ValueError(
            "state binding flags require --interface and --path with a prose brief"
        )
    if bindings is not None and derive:
        raise ValueError("choose either --state-bindings or --derive-state-bindings")
    path = Path(args.interface)
    tests = {}
    for name in args.behavior_test or ():
        test = Path(name)
        if test.name in tests:
            raise ValueError("duplicate test module " + test.name)
        tests[test.name] = test.read_text()
    in_place = not args.starter or Path(spec["path"]).stem == path.stem
    frame = {
        "module": None if in_place else path.stem,
        "source": path.read_text(),
        "starter": Path(args.starter or path).read_text(),
        "tests": tests,
        "methods": args.method,
    }
    if bindings is not None:
        frame["state_bindings"] = state_binding_authoring.load_json(
            Path(bindings).read_text()
        )
    if derive:
        frame["derive_state_bindings"] = True
    if derive_semantic:
        frame["derive_receiver_semantics"] = True
    spec["interface"] = frame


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
    fields = {
        "module",
        "source",
        "starter",
        "methods",
        "tests",
        "histories",
        "state_bindings",
        "derive_state_bindings",
        "semantic",
        "derive_receiver_semantics",
    }
    if not isinstance(frame, dict) or not {"module", "source", "starter"} <= frame.keys() <= fields:
        return "interface:fields"
    if error := state_binding_authoring.option_error(frame):
        return error
    if "derive_receiver_semantics" in frame:
        if frame["derive_receiver_semantics"] is not True:
            return "interface:derive_receiver_semantics_flag"
        if "semantic" in frame:
            return "interface:semantic_with_receiver_authoring"
    if ("semantic" in frame or "derive_receiver_semantics" in frame) and (
        "state_bindings" in frame or "derive_state_bindings" in frame
    ):
        return "interface:semantic_with_state_bindings"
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


def _derive_bound(prose, signatures, authored, bindings):
    """Append literal cases in cover order without changing the receiver compiler's checks."""
    if authored is not None and not isinstance(authored, list):
        return state_contract.derive(prose, signatures, authored)
    literal = bindings["histories"]
    cases = [
        (h["id"], i)
        for h in bindings["contract"]["histories"]
        for i in range(len(h["cases"]))
    ]
    witnesses = bindings["witnesses"]
    chosen = bindings["policy"]["selected_histories"]
    if (
        not len(cases) == len(literal) == len(witnesses)
        or any(
            w["history"] != i or w["case"] != cases[i][1]
            for i, w in enumerate(witnesses)
        )
        or any(i not in range(len(literal)) for i in chosen)
    ):
        return {
            "outcome": "refused",
            "code": "interface:binding_witness_mismatch",
            "histories": [],
            "detail": "Compiled witnesses do not correspond to the declared history cases.",
        }
    order = list(dict.fromkeys([*chosen, *range(len(literal))]))
    semantics = state_contract.derive(
        prose, signatures, [*(authored or []), *(literal[i] for i in order)]
    )
    if semantics["outcome"] != "ready":
        return semantics
    first = len(semantics["histories"]) - len(order)
    mapped = []
    lines = prose.splitlines()
    for history, index in enumerate(order, first):
        warrant = witnesses[index]
        history_id, case = cases[index]
        mapped.append(
            {
                **warrant,
                "compiled_history": index,
                "history": history,
                "history_id": history_id,
            }
        )
        for point in warrant["steps"]:
            source = semantics["histories"][history]["steps"][point["step"]]["source"]
            source.update(
                kind="state_binding",
                binding_history=history_id,
                binding_witness=warrant["id"],
                case=case,
                step=point["id"],
                clauses=[
                    {"line": n, "text": lines[n - 1]} for n in point["source_lines"]
                ],
            )
    semantics["state_bindings"] = {
        **{
            key: bindings[key]
            for key in ("code", "basis", "contract", "policy", "authority")
        },
        "witnesses": mapped,
    }
    return semantics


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


def _measure(directory, spec, shape, semantics, source, python, observer, *, semantic_context=None):
    frame = spec["interface"]
    directory.mkdir()
    (directory / spec["path"]).write_text(source)
    if frame["module"] is not None:
        (directory / (frame["module"] + ".py")).write_text(frame["source"])
    tests = directory / "tests"
    tests.mkdir()
    for name, body in frame.get("tests", {}).items():
        (tests / name).write_text(body)
    histories = semantics["histories"]
    def identities():
        return (
            hashlib.sha256((directory / spec["path"]).read_bytes()).hexdigest(),
            {name: hashlib.sha256((observer / name).read_bytes()).hexdigest()
             for name in ("interface_observer.py", "receiver_changes.py")},
        )

    source_digest, observer_hashes = identities()
    result = _observe(directory, spec, shape["class_name"], histories, python, observer)
    if identities() != (source_digest, observer_hashes):
        result = {"code": "interface:observation_error", "rows": [],
                  "detail": "Source or frozen observer changed during measurement."}
    else:
        if result["code"] == "interface:observed":
            result["receiver_execution"] = {
                "source_sha256": source_digest, "observer_sha256": observer_hashes,
                "histories_sha256": interface_repair.histories_sha256(histories),
                "histories_format": interface_repair.HISTORIES_FORMAT,
            }
            if spec.get("_receiver_admission") == ORDINARY_FINITE:
                result["receiver_admission"] = admission_stamp(spec, histories, source_digest, observer_hashes)
        if semantic_context is not None:
            result["semantic_execution"] = receiver_semantic.execution_receipt(
                source_digest, semantic_context([], observer_hashes=observer_hashes),
                semantic_context(histories, observer_hashes=observer_hashes), histories,
            )
    _save(directory / "observations.json", result)
    return result


def _measure_with_context(*args, semantic_context):
    """Keep ordinary measurements positional; bind context only for semantic runs."""
    if semantic_context is None:
        return _measure(*args)
    return _measure(*args, semantic_context=semantic_context)


def _transition_basis(
    spec, shape, histories, python, observer_hashes, *, binding_basis=None, semantic_basis=None,
    legacy=False,
):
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
    if binding_basis is not None:
        frozen["state_bindings"] = binding_basis
    if semantic_basis is not None:
        frozen["semantic"] = semantic_basis
    if spec.get("_receiver_admission") == ORDINARY_FINITE:
        frozen["receiver_admission"] = ORDINARY_FINITE
    if not legacy:
        frozen["ordered_histories"] = interface_repair.histories_sha256(histories)
    return _hash(json.dumps(frozen, ensure_ascii=False, sort_keys=True))


def _keeps_obligations(receipt, inventory, passed):
    return (
        receipt["code"] == "interface:observed"
        and set(receipt["test_inventory"]) == inventory
        and passed <= _disposition(receipt)[0]
    )


def _binding_contradictions(directory, observations, semantics, digest, behavior_basis):
    """Join observed rows to checked warrants, never to the authored case indices alone."""
    found = _binding_witnesses(observations, semantics, digest, behavior_basis)
    if found:
        _save(directory / "binding_contradictions.json", found)
    return found


def _binding_witnesses(observations, semantics, digest, behavior_basis):
    binding = semantics.get("state_bindings")
    if binding is None or observations["code"] != "interface:observed":
        return []
    contract = {h["id"]: h for h in binding["contract"]["histories"]}
    points = {
        f"history:{w['history']}:{p['step']}": (w, p)
        for w in binding["witnesses"]
        for p in w["steps"]
    }
    rows = observations["rows"]
    if any(not isinstance(r, dict) or not isinstance(r.get("id"), str) for r in rows):
        return []
    if len({r["id"] for r in rows}) != len(rows):
        return []
    found = []
    for row in rows:
        point = points.get(row["id"])
        if point is None or state_contract.observed_verdict(row) != "contradicted":
            continue
        witness, step = point
        position = step["step"]
        checked = semantics["histories"][witness["history"]]["steps"][position]
        observed = row.get("observed")
        if (
            row.get("prefix_length") != position + 1
            or json.dumps(row.get("step")) != json.dumps(checked)
            or "expect" not in checked
            or not isinstance(observed, dict)
            or set(observed) not in ({state_contract.outcome_channel(checked)}, {"raises"}, {"unsupported_type"})
            or json.dumps(observed, sort_keys=True)
            == json.dumps(checked["expect"], sort_keys=True)
        ):
            continue
        relation = contract[witness["history_id"]]["steps"][position]
        found.append(
            {
                "id": row["id"],
                "status": "contradicted",
                "source_sha256": digest,
                "behavior_basis": behavior_basis,
                "binding_basis": binding["basis"],
                "observation_standing": "type_contradiction"
                if state_contract.unencoded_return(row)
                else "observed",
                **({"return_kind": row["return_kind"]} if state_contract.unencoded_return(row) else {}),
                "expected": checked["expect"],
                "observed": observed,
                "source": checked["source"],
                "witness": {
                    **step,
                    "history": witness["history"],
                    "compiled_history": witness["compiled_history"],
                    "history_id": witness["history_id"],
                    "witness_id": witness["id"],
                    "case": witness["case"],
                },
                "relation": relation.get("expect"),
            }
        )
    return found


def _binding_feedback(witnesses, *, current=True):
    if not witnesses:
        return ""
    origin = (
        "current editable source"
        if current
        else "rolled-back candidate, not the editable source"
    )
    return (
        f"\nState binding contradictions ({origin}; observations, not proved causes):\n"
        + json.dumps(witnesses, ensure_ascii=False, separators=(", ", ":"))
    )


def _measure_probe(
    directory,
    spec,
    shape,
    semantics,
    python,
    observer,
    source,
    number,
    *,
    behavior_basis=None,
    binding_contradictions=None,
    semantic_context=None,
):
    probe = directory / f"probe_{number:02d}"
    receipt = _measure_with_context(
        probe, spec, shape, semantics, source, python, observer,
        semantic_context=semantic_context,
    )
    if binding_contradictions is not None:
        binding_contradictions.extend(
            _binding_contradictions(
                probe, receipt, semantics, _hash(source), behavior_basis
            )
        )
    return receipt, (probe / spec["path"]).resolve()


def _feedback(observations, histories, *, basis=None, source_sha256=None, run_root=None):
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
        status = state_contract.observed_verdict(row)
        if "step" in row:
            number = int(row["id"].split(":")[1])
            step = row["step"]
            call = {k: step[k] for k in ("method", "args", "kwargs", *state_contract.PUBLIC_CALL_FIELDS, "expect") if k in step}
            call.update(observed=row["observed"], status=status)
            if "return_kind" in row:
                call["return_kind"] = row["return_kind"]
            if "text" in step["source"]:
                call["brief"] = step["source"]["text"].strip()
            if "receiver_change" in row:
                call["attributes"] = row["receiver_change"]
            prefixes.setdefault(number, []).append(call)
        if status in {"passed", "unjudged"}:
            continue
        if _public_observation_interruption(row):
            channel = "unavailable"
        else:
            channel = "test" if row["id"].startswith("test:") else "history"
        if (channel == "history" and status == "contradicted"
                and preferred and row["id"] != preferred["id"]):
            continue
        if channel in witnesses:
            continue
        item = dict(row)
        if "step" in item:
            item = {
                "id": row["id"],
                "status": status,
                "source": step["source"],
                "construct": histories[number].get("construct", {"args": [], "kwargs": {}}),
                "executed_prefix": list(prefixes[number]),
            }
        if channel == "history" and status == "contradicted" and undecided:
            item["selection"] = undecided
        witnesses[channel] = item
    if observations["code"] != "interface:observed":
        witnesses["measurement"] = {"code": observations["code"], "detail": observations.get("detail")}
    return receiver_communication.relative_traceback(witnesses, run_root)


def _disposition(observations):
    passed = {r["id"] for r in observations["rows"] if r["status"] == "passed"}
    ready = (
        observations["code"] == "interface:observed"
        and bool(passed)
        and all(r["status"] in {"passed", "unjudged"} for r in observations["rows"])
    )
    return passed, ready


def _public_observation_interruption(row):
    return (
        state_contract.observed_verdict(row) == "unavailable"
        or row["status"] == "interrupted"
        and "unavailable" in row.get("observed", {})
    )


def _unavailable_public_observation(observations):
    """Return a recorded interruption of an explicit public observer operation."""
    return next((row for row in observations["rows"] if _public_observation_interruption(row)), None)


def _unresolved_synthesis(synthesis):
    if synthesis is None:
        return None
    if (
        synthesis["code"] == "semantic_synthesis:bounded"
        or not synthesis["probes"]
        or any(
            finding.get("reason") not in {"semantic_eval:refuted", "semantic_eval:inconsistent"}
            for finding in synthesis["residuals"]
        )
    ):
        return {"code": synthesis["code"], "residuals": synthesis["residuals"]}
    return None


def _binding_projection(binding):
    if binding is None:
        return ""
    referenced = {
        (w["history_id"], p["step"])
        for w in binding["witnesses"]
        for p in w["steps"]
        if p["references"]
    }
    groups = []
    for history in binding["contract"]["histories"]:
        hid = history["id"]
        events = []
        for i, step in enumerate(history["steps"]):
            if step.get("bindings") or (hid, i) in referenced:
                events.append(
                    {k: v for k, v in step.items() if v or k in {"id", "method"}}
                )
        groups.append({"id": hid, "cases": history["cases"], "events": events})
    return (
        "\nChecked state binding relations. Case keys give the typed values of input roles; each binding "
        "names a value at a specific event boundary. References select those values, not the candidate's "
        "private fields. Alternatives are hypotheses, not additional requirements.\n"
        + json.dumps(groups, ensure_ascii=False, separators=(", ", ":"))
    )


def _message(spec, shape, semantics, source, feedback, *, archival=False, focused=False, plan=None):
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
    relations = _binding_projection(semantics.get("state_bindings"))
    handle_actions = ""
    if any(step["method"] == "@set_item" for h in semantics["histories"] for step in h["steps"]):
        handle_actions = (
            "\nThe harness's @set_item action changes the returned value named by an earlier capture. "
            "Its arguments are the capture name, path, and replacement value."
        )
    if any("projection" in step for h in semantics["histories"] for step in h["steps"]):
        handle_actions += (
            "\nA projection is a harness reading of the named call's result or a previously captured result. "
            "The projected expectation applies to that relation at this event."
        )
    declaration_label = "Public declarations" if focused else "Public declarations in scope"
    declarations = f"{declaration_label}:\n{sig}"
    if plan is not None:
        readonly = plan["site"] is not None
        editable = set(plan["schema"].get("methods", plan["scope"])) if not readonly else set()
        writable = "\n".join(value for name, value in shape["signatures"].items() if name in editable)
        fixed = "\n".join(value for name, value in shape["signatures"].items() if name not in editable)
        declarations = ("Editable method declarations (keep these headers):\n" + writable) if writable else ""
        if fixed:
            declarations += ("\n\n" if declarations else "") + "Read-only declarations:\n" + fixed
    source_label = "Checked repair on the retained source" if focused else "Current editable module"
    return [
        {
            "role": "system",
            "content": interface_calls.OPEN_CLASS_INSTRUCTION if archival else "Fill the compiler's typed AST slots.",
        },
        {
            "role": "user",
            "content": f"{spec['prose']}\n\n{declarations}\n\n"
            f"Checked contract to implement (each sequence starts with a fresh receiver):\n{json.dumps(obligations, ensure_ascii=False)}{comparisons}{relations}{handle_actions}"
            f"\n\n{source_label}:\n{source}\n\n{feedback}\nSubmit methods for {shape['class_name']}.",
        },
    ]


def writer_additional(warrant, constraints, prior_refusals, opening_view, reviewed_view, native_guidance, reasoning_policy):
    """Render the checked construction action and other source-scoped commitments."""
    additional = (
        "\nChecked consequences from exact probe sources: "
        + json.dumps(constraints, ensure_ascii=False)
    ) if constraints else ""
    if warrant.get("type") == "checked_receiver_relation":
        additional += "\nRepair this checked relation and preserve the protected obligations:\n" + json.dumps(warrant, ensure_ascii=False)
    elif warrant.get("type") == "checked_opening_relation":
        additional += "\nResolve this checked public obligation within the opened scope:\n" + json.dumps(warrant, ensure_ascii=False)
    elif warrant.get("type") == "checked_binding_prerequisite":
        additional += (
            "\nFirst repair this checked lookup prerequisite. Later observations remain recorded; "
            "they do not select the scope of this binding edit. A fresh public check decides what changed.\n"
            + json.dumps(warrant, ensure_ascii=False)
        )
    elif warrant.get("type") == receiver_operation_repair.TYPE:
        additional += (
            "\nThe recorded constructor binding could not accept this positional call. Fill the owning "
            "method on the retained source, preserving the protected obligations. The checked trial supplies "
            "the binding obstruction; the contract supplies the required behavior.\n"
            + json.dumps(warrant, ensure_ascii=False)
        )
    elif warrant.get("type") == receiver_reasoning.TYPE:
        if reasoning_policy in receiver_reasoning.TYPED_POLICIES:
            additional += "\n" + receiver_communication.reasoning_instruction(warrant)
        else:
            additional += (
                "\nUse the required method bodies to resolve these checked findings on the retained source. "
                "Preserve all protected outcomes. The contract determines the public behavior.\n"
                + json.dumps(warrant["issued_findings"], ensure_ascii=False)
            )
    elif warrant.get("type") == receiver_test_intake.TRIAL:
        additional += "\n" + receiver_test_intake.TRIAL_MESSAGE + json.dumps(warrant, ensure_ascii=False)
    if prior_refusals:
        latest = prior_refusals[-1]
        if latest["code"] == "construction:statement_role":
            additional += f"\nCell {latest['site']['path']}: {latest['detail']}"
        additional += ("\nChecked construction refusals (no behavioral observation); do not repeat these fills:\n"
                       + json.dumps(prior_refusals[-3:], ensure_ascii=False))
    if opening_view is not None:
        additional += "\n" + receiver_semantic.PRIMARY_REQUEST + json.dumps(opening_view, ensure_ascii=False)
        if reviewed_view is not None and reviewed_view != opening_view:
            additional += "\n" + receiver_semantic.COMPANION_REQUEST + json.dumps(reviewed_view, ensure_ascii=False)
    if native_guidance is not None:
        additional += (
            "\n" + receiver_test_intake.MESSAGE
            + json.dumps(native_guidance, ensure_ascii=False)
        )
    return additional


def writer_observed_trial(attempts, source, basis):
    """Find the latest comparable rejected trial on the exact retained source."""
    return next((item for item in reversed(attempts)
                 if item.get("selected") is False and item.get("baseline") == source
                 and item.get("transition", {}).get("basis") == basis
                 and item.get("candidate") != source), None)


def writer_import_feedback(refusal):
    """Give the correction warranted by the exact denied module binding."""
    if refusal.get("code") not in {"interface:import", "construction:imports"}:
        return ""
    cause, _, name = (refusal.get("reason") or "").partition(":")
    if cause == "unlisted":
        return f"Remove the new import of {name}. Use an available import or Python built-ins."
    if cause == "bound":
        return f"Keep the existing binding of {name}. For a different import, choose a fresh alias."
    return ""


def writer_observation_feedback(semantics, measured, source, basis, whole, *, run_root, guidance, rejected, warrant,
                                preceding=None, repair_feedback=False):
    """Keep source-specific observations and measurement limits with their own trial."""
    histories = semantics["histories"]
    evidence = _feedback(measured, histories, basis=whole, source_sha256=source, run_root=run_root)
    binding_trial = warrant.get("trial") if repair_feedback else None
    binding_trial = binding_trial if binding_trial and binding_trial.get("after") == source else None
    source_role = "lookup trial" if binding_trial else "retained source"
    parts = [
        f"Checked public observations on the {source_role} {source}:\n"
        f"Python ran the {source_role}. Trace the observed disagreement through this receiver's calls. "
        "A correct return may still leave a later call without the state it needs.\n"
        + json.dumps(evidence, ensure_ascii=False),
    ]
    if guidance is not None:
        parts.append(interface_repair.render(guidance))
    if rejected is not None:
        prior, trial, trial_guidance = rejected
        digest = prior["candidate"]
        transition = prior["transition"]
        action = (_repair_action(prior, False, completed_policy=True)
                  if repair_feedback else transition.get("next_action"))
        direction = _DIRECTION.get(action, "")
        evidence = _feedback(trial, histories, source_sha256=digest, run_root=run_root)
        parts.append(f"Rolled back. Observations below concern rejected source {digest}:\n"
                     + json.dumps(evidence, ensure_ascii=False) + ("\n" + direction if direction else ""))
        if unavailable := transition.get("unavailable"):
            parts.append("Comparison points still unavailable:\n" + json.dumps(unavailable, ensure_ascii=False))
        if repair_feedback:
            protected = [point["id"] for point in transition.get("unavailable", ()) if point["before"] == "passed"]
            if protected:
                if action != "inspect_missing_observation":
                    parts.append(_DIRECTION["inspect_missing_observation"])
                parts.append("Recheck these previously passing obligations on the next candidate: " + ", ".join(protected))
            if inventory := prior.get("inventory_change"):
                parts.append("Changed test inventory: " + json.dumps(inventory, ensure_ascii=False))
            if controls := prior.get("compiled_controls_unmet"):
                parts.append(
                    "The candidate did not preserve the compiler-enrolled controls.\n"
                    + json.dumps([row for row in trial["rows"] if row["id"] in controls], ensure_ascii=False)
                )
        if trial_guidance is not None:
            parts.append(interface_repair.render(trial_guidance))
        parts.append(_binding_feedback(_binding_witnesses(trial, semantics, digest, basis), current=False))
        parts.append(_semantic_feedback(prior.get("semantic_decision")))
        if followup := prior.get("binding_followup"):
            parts.append("Fresh check of the same lookup prerequisite and its public effect:\n"
                         + json.dumps(followup, ensure_ascii=False))
    if contrast := warrant.get("state_contrast"):
        parts.append(_contrast_feedback(contrast))
    if preceding and preceding.get("baseline") == source:
        action = preceding.get("next_action")
        if action == "reissue_scoped_after_repetition":
            parts.append("The previous output repeated before completion. Fill only the scoped cells.")
        elif action == "reissue_narrower_after_length":
            parts.append("The previous reply ended before a complete typed fill. Use only the scoped cells.")
            site = warrant.get("site") or {}
            if site.get("kind") == "open_body":
                parts.append(f"Both replies stopped inside the {site['method']} body. Fill that body from the retained source.")
        if repair_feedback and preceding.get("wire_construction", {}).get("behavior_basis") == basis:
            refusal = preceding.get("construction_refusal") or preceding
            if correction := writer_import_feedback(refusal):
                parts.append(correction)
            if action == "correct_statement_placement":
                parts.append("The statement is not admitted inside a method. Use a legal body without it, "
                             "or, if admitted by the module import policy, declare it at module scope, outside the def.")
    if binding_trial:
        parts.append(f"The behavioral incumbent is {binding_trial['behavioral_incumbent']}.")
        if preceding and preceding.get("candidate") == source and (followup := preceding.get("binding_followup")):
            parts.append("Fresh check of the lookup and its public effect:\n" + json.dumps(followup, ensure_ascii=False))
    return "\n".join(part for part in parts if part)


def writer_entering_directory(folder, selected, spec, source, measured, attempts):
    """Identify the directory whose source and observation actually reached the writer."""
    choices = [selected.parent, *(Path(item["directory"]) / "candidate" for item in reversed(attempts)
                                 if item.get("candidate") == source), folder / "coverage"]
    for path in dict.fromkeys(choices):
        if ((path / spec["path"]).is_file() and (path / "observations.json").is_file()
                and _hash((path / spec["path"]).read_text()) == source
                and interface_transition._receipt_sha256(json.loads((path / "observations.json").read_text()))
                == interface_transition._receipt_sha256(measured)):
            return path
    raise ValueError("No native observation for the receiver writer's entering source.")


def natural_opening_messages(spec, shape, semantics, source, measured, whole, evidence, *, run_root=None):
    observed = _feedback(measured, semantics["histories"], basis=whole, source_sha256=_hash(source), run_root=run_root)
    feedback = (
        "Python ran the starter. Trace the observed disagreement through this receiver's calls. "
        "A correct return may still leave a later call without the state it needs.\n"
        + json.dumps(observed, ensure_ascii=False)
        + interface_repair.render(evidence)
    )
    return _message(spec, shape, semantics, source, feedback, archival=True)


def focused_repair_messages(spec, shape, semantics, source, focus, *, plan=None):
    return _message(spec, shape, semantics, receiver_communication.render(source, focus), "", focused=True, plan=plan)


def _communication_origin(attempts):
    return next((attempt for attempt in reversed(attempts)
                 if attempt.get("code") != "interface:reply_incomplete"), None)


def _communication_trial(folder, spec, origin):
    if origin.get("selected") is not False or not origin.get("candidate"):
        return None
    candidate = folder / f"attempt_{origin['number']:02d}" / "candidate"
    try:
        return (candidate.joinpath(spec["path"]).read_text(), json.loads((candidate / "observations.json").read_text()))
    except (OSError, ValueError):
        return None


def _contrast_reissue(folder, spec, shape, source, histories, measured, observer, basis, attempts):
    """Once, restate an already warranted scope after a trial changed its observed outcome."""
    origin = _communication_origin(attempts)
    if (origin is None or origin.get("selected") is not False
            or origin.get("transition", {}).get("code") != "interface:probe_no_change"):
        return None
    previous = origin.get("construction", {})
    warrant = previous.get("warrant", {})
    scope = previous.get("scope")
    if (not scope or warrant.get("type") != "checked_receiver_relation"
            or any((receipt := row.get("wire_construction", {}).get("rendering", {})).get("focus", {}).get(
                "rejected_source_sha256",
            ) and receipt["focus"]["source_sha256"] == warrant["source_sha256"]
            and receipt["focus"]["behavior_basis"] == basis and receipt["focus"]["scope"] == scope
            and receipt["focus"]["test"] == warrant["row"] for row in attempts)):
        return None
    construction = receiver_repair_move.prepare_scope(source, shape, scope, warrant=warrant, use_declaration=True)
    if construction is None:
        return None
    construction = {**construction, "behavior_basis": basis}
    check = receiver_communication.project(
        source, histories, measured, observer, basis, construction, origin,
        rejected=_communication_trial(folder, spec, origin),
    )
    if check is None or not receiver_communication.outcome_changed(check):
        return None
    return construction, origin


def _failure(result, code, detail=None):
    result["residuals"].append({"code": code, "detail": detail})


def _repair_action(entry, ready, pending=False, *, completed_policy=False):
    if ready:
        return "check_open_coverage" if pending else "deliver"
    if entry["code"] == "interface:test_inventory_changed":
        return "preserve_inventory"
    if entry["code"] != "interface:observed":
        return "inspect_measurement"
    transition = entry.get("transition")
    evidence = entry if transition is None else transition
    if evidence.get("code") == "interface:probe_basis_changed":
        return "inspect_measurement"
    progress = entry.get("receiver_progress") if completed_policy else None
    if progress is None:
        losses = evidence["lost"]
    elif progress["policy"] == receiver_progress.CURRENT:
        losses = receiver_progress.checked_loss(progress)
        if not losses and any(progress.get("unavailable", {}).values()):
            return "inspect_missing_observation"
    else:
        losses = (progress.get("completed_prefix_losses") or progress.get("runnable_boundary_losses")
                  or progress.get("standalone_test_losses"))
    if losses:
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


def _repeated_rejection(entry, prior_attempts):
    """Identify a checked rejection repeated on the same retained measurement."""
    transition = entry["transition"]
    checked = {"interface:probe_no_change", "interface:probe_loss", "interface:probe_mixed"}
    if (
        entry["code"] != "interface:observed"
        or entry["selected"]
        or transition["code"] not in checked
        or entry["next_action"] == "inspect_missing_observation"
    ):
        return None
    for previous in reversed(prior_attempts):
        prior = previous.get("transition", {})
        if (
            previous.get("code") == "interface:observed"
            and previous.get("selected") is False
            and previous.get("next_action") != "inspect_missing_observation"
            and prior.get("code") == transition["code"]
            and all(prior.get(key) == transition[key] for key in (
                "baseline", "candidate", "basis", "baseline_observation", "gained", "lost",
            ))
        ):
            return previous["number"]
    return None


def _scoped_repair(entry, construction, basis, witness_basis, *, rejected_attempt=None, rejected_source=None):
    """Record the source and evidence used for the next scoped wire request."""
    scope = construction.get("scope") or [construction["method"]]
    warrant = construction.get("warrant")
    entry["next_action"] = "construct_scoped_repair"
    entry["repair_move"] = {
        "scope": list(scope),
        "warrant": warrant,
        "source_sha256": construction["source_sha256"],
        "basis": basis,
        "witness_basis": witness_basis,
    }
    if rejected_attempt is not None:
        entry["repair_move"]["repeated_rejection"] = {
            "prior_attempt": rejected_attempt,
            "candidate_sha256": rejected_source or entry["candidate"],
        }
    return "\n" + json.dumps({"scoped_repair": scope, "warrant": warrant}, ensure_ascii=False)


def _measured_mixed_rejection(attempts, exclusions, refusal, path):
    """Find the original observations for an equivalent AST refused before execution."""
    checked = {(item["rejected_source_sha256"], item["candidate_observation"])
               for item in exclusions if item["id"] in refusal["exclusion_ids"]}
    for earlier in reversed(attempts):
        proof = earlier.get("transition", {})
        if (earlier.get("selected") is not False or proof.get("code") != "interface:probe_mixed"
                or (proof.get("candidate"), proof.get("candidate_observation")) not in checked):
            continue
        candidate = Path(earlier["directory"]) / "candidate"
        try:
            source = (candidate / path).read_bytes().decode()
            observed = json.loads((candidate / "observations.json").read_bytes())
        except (OSError, ValueError):
            continue
        if (_hash(source) == proof["candidate"]
                and interface_transition._receipt_sha256(observed) == proof["candidate_observation"]):
            return earlier, source, observed
    return None


def _proper_subpatch_reasoning(prior_source, rejected, checked, *, shape, histories, basis, observer,
                               issued, previous, experiment, incoming, policy):
    source, measurement, path = checked
    trial = next((item for item in experiment["probes"] if item.get("code") == "interface:probe_selected"
                  and item.get("path") == str(path) and item.get("candidate") == _hash(source)), None)
    if trial is None:
        return None, None, None
    incumbent, before, incumbent_path = prior_source
    candidate, after, candidate_path, transition = rejected
    context = {
        "shape": shape, "histories": histories, "basis": basis, "observer": observer,
        "incumbent_path": incumbent_path, "issued": issued, "policy": policy,
    }
    historical, _ = receiver_reasoning.plan(
        incumbent, candidate, before, after, transition, candidate_path=candidate_path,
        previous=previous, incoming=incoming, **context,
    )
    if "propagation" not in historical:
        return None, None, None
    reasoning, route = receiver_reasoning.plan(
        incumbent, source, before, measurement, trial["transition"], candidate_path=path,
        previous=historical["propagation"], adopted=True, **context,
    )
    return historical, reasoning, route


def _contrast_feedback(contrast):
    """Render the checked distinction relative to the source the writer edits."""
    histories = {item["history"]: item["steps"] for item in contrast["histories"]}

    def call(step):
        arguments = [repr(arg) for arg in step["args"]]
        arguments.extend(f"{name}={value!r}" for name, value in step["kwargs"].items())
        return f"{step['method']}({', '.join(arguments)})"

    lines = ["Edit the retained source shown above. The previous edit was rejected.",
             "These are the measured results of the same history on the two versions."]
    for number, steps in histories.items():
        lines.append(f"History {number}, in order: " + " then ".join(map(call, steps)))
    for row in (*contrast["gained"], *contrast["lost"]):
        step = histories[row["history"]][row["step"]]
        lines.append(
            f"{row['id']} {call(step)} requires {step['expect']!r}. "
            f"Retained source gave {row['before']['observed']!r}. "
            f"Rejected edit gave {row['after']['observed']!r}."
        )
    lines.append("Find a representation and behavior that satisfy both outcomes together.")
    return "\n".join(lines)


_DIRECTION = {
    "deliver": "The selected source satisfies the recorded obligations.",
    "check_open_coverage": "The selected source satisfies the recorded obligations. An authorized coverage check is still open.",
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
    "construct_scoped_repair": "A bounded set of methods is linked to the observed disagreement. Repair only those methods.",
}


def _history_number(row_id):
    parts = row_id.split(":")
    if len(parts) < 2 or parts[0] != "history":
        return None
    try:
        return int(parts[1])
    except ValueError:
        return None


def _coverage(
    folder, plan, spec, shape, semantics, source, python, observer, passed, inventory,
    *, path=None, ready_code=receiver_inquiry.READY, semantic_context=None, prior_projection=None,
):
    """Check the planned receiver histories against the selected source once.

    Returns (record, measured, code, detail). A code means a named refusal; the record is always receipt-ready."""
    old = semantics["histories"]
    digest = _hash(source)
    record = {
        "plan_code": plan["code"],
        "checks": plan["checks"],
        "source_sha256": digest,
        "history_count": {"before": len(old), "after": len(old)},
        "passed_ids": {"before": sorted(passed), "after": sorted(passed)},
        "semantics_basis": {"prior": semantics.get("basis"), "new": semantics.get("basis")},
        "standings": [],
        "contradicted": [],
        "status": "abstained",
        "next_action": "deliver",
    }
    checks = plan["checks"]
    if not checks:
        return record, None, None, None
    record["status"] = "refused"
    extended = plan.get("semantics")
    added = [c["history"] for c in checks]
    if plan["code"] != ready_code:
        return record, None, "interface:coverage_plan_invalid", plan["code"]
    if (
        not isinstance(extended, dict)
        or not isinstance(extended.get("histories"), list)
        or json.dumps(extended["histories"][: len(old)]) != json.dumps(old)
        or json.dumps(extended["histories"][len(old) :]) != json.dumps(added)
        or json.dumps(extended.get("state_bindings"))
        != json.dumps(semantics.get("state_bindings"))
    ):
        return record, None, "interface:coverage_basis_mismatch", "Planned histories do not extend the active histories exactly."
    record["history_count"]["after"] = len(extended["histories"])
    record["semantics_basis"]["new"] = extended.get("basis")
    measured = _measure_with_context(
        path if path is not None else folder / "coverage",
        spec, shape, extended, source, python, observer,
        semantic_context=semantic_context,
    )
    if measured["code"] != "interface:observed":
        return record, measured, "interface:coverage_unavailable", {"code": measured["code"], "detail": measured.get("detail")}
    after, _ = _disposition(measured)
    record["passed_ids"]["after"] = sorted(after)
    if set(measured["test_inventory"]) != inventory:
        return record, measured, "interface:coverage_inventory_changed", {
            "missing": sorted(inventory - set(measured["test_inventory"])),
            "added": sorted(set(measured["test_inventory"]) - inventory),
        }
    unavailable = _unavailable_public_observation(measured)
    if unavailable is not None:
        record["unavailable"] = unavailable
        return record, measured, "interface:coverage_unavailable", unavailable
    if not passed <= after:
        return record, measured, "interface:coverage_regressed", {"lost": sorted(passed - after)}
    if prior_projection is not None:
        execution = measured.get("receiver_execution", {})
        projection = receiver_progress.project(measured, digest, extended["histories"], execution.get("observer_sha256"))
        if projection is None:
            return record, measured, "interface:coverage_unavailable", "Unbound receiver projection."
        lost = receiver_progress.losses(prior_projection, projection)
        if any(lost.values()):
            return record, measured, "interface:coverage_regressed", lost
    base = len(old)
    new_rows = {}
    for row in measured["rows"]:
        number = _history_number(row["id"])
        if number is not None and number >= base:
            new_rows.setdefault(number, []).append(row)
    for offset, history in enumerate(added):
        number = base + offset
        rows = new_rows.get(number, [])
        steps = history["steps"]
        if len(rows) != len(steps):
            return record, measured, "interface:coverage_unavailable", {
                "history": number, "expected_rows": len(steps), "observed_rows": len(rows),
            }
        for position, (row, step) in enumerate(zip(rows, steps, strict=True)):
            record["standings"].append({"id": row.get("id"), "status": row.get("status")})
            observed = row.get("observed")
            setup = "expect" not in step and (
                row.get("status") == "unjudged" and state_contract.capture_attested(row, step)
                or prior_projection is not None and receiver_progress.setup_completed(row, step)
            )
            exact = (
                row.get("id") == f"history:{number}:{position}"
                and "step" in row
                and json.dumps(row["step"]) == json.dumps(step)
                and isinstance(observed, dict)
                and (setup or set(observed) in ({state_contract.outcome_channel(step)}, {"raises"})
                     or state_contract.return_kind_mismatch(row, step.get("expect")))
            )
            if not exact:
                return record, measured, "interface:coverage_unavailable", {"id": row.get("id"), "status": row.get("status")}
            if "expect" in step:
                if row["status"] not in {"passed", "contradicted"}:
                    return record, measured, "interface:coverage_unavailable", {"id": row["id"], "status": row["status"]}
            elif not setup and (row["status"] != "unjudged" or state_contract.outcome_channel(step) not in observed):
                return record, measured, "interface:coverage_unavailable", {"id": row["id"], "status": row["status"]}
            if row["status"] == "contradicted":
                record["contradicted"].append(row)
    record["status"] = "contradicted" if record["contradicted"] else "passed"
    record["next_action"] = "repair_contradicted_coverage" if record["contradicted"] else "deliver"
    return record, measured, None, None


def _semantic_question(folder, session, spec, shape, semantics, source,
                       python, observer, passed, inventory, behavior_basis, observer_basis, *, plan, prior_projection=None):
    index = len((session.epoch or {}).get("asked", ())) + 1
    record_path = folder / f"semantic_question_{index:02d}.json"
    record = {"plan": plan, "source_sha256": _hash(source), "behavior_basis": behavior_basis(semantics["histories"])}
    if plan["selected"] is not None and index > receiver_semantic.QUESTION_LIMIT:
        _save(record_path, record)
        return {"code": "interface:semantic_query_limit", "detail": str(record_path)}
    decision = session.advance("question", plan=plan)
    record["question"] = decision
    if plan["selected"] is None:
        _save(record_path, record)
        if plan["code"] == "semantic_questions:open" and any(
            item.get("code") == "semantic_questions:exhausted" for item in plan["residuals"]
        ):
            return {"code": "interface:semantic_questions_done", "decision": decision}
        return {"code": "interface:semantic_question_open", "detail": str(record_path)}
    if decision["action"] != "observe":
        _save(record_path, record)
        code = "interface:semantic_intent_open" if decision["action"] == "ask_intent" else "interface:semantic_question_open"
        return {"code": code, "detail": str(record_path)}
    lowered, enrolled = session.lower_question(plan, semantics, shape["signatures"])
    if enrolled is not None:
        record["enrolled_probe"] = enrolled
    if lowered["code"] != receiver_semantic.HISTORY:
        record["refusal"] = lowered
        _save(record_path, record)
        return {"code": lowered["code"], "detail": lowered.get("detail")}
    path = folder / f"semantic_observations_{index:02d}"
    coverage, measured, refusal, detail = _coverage(
        folder, lowered, spec, shape, semantics, source, python, observer, passed,
        inventory, path=path, ready_code=receiver_semantic.HISTORY, semantic_context=behavior_basis,
        prior_projection=prior_projection,
    )
    record["coverage"] = coverage
    extended = lowered["semantics"]
    if measured is not None and refusal not in {
        "interface:coverage_inventory_changed", "interface:coverage_regressed",
    }:
        expanded_basis = behavior_basis(extended["histories"])
        record["checked"] = session.checked(
            measured, extended, _hash(source), observer_basis, expanded_basis
        )
        if record["checked"]["code"] != "semantic_epoch:ready" and refusal is None:
            refusal, detail = record["checked"]["code"], record["checked"]["evidence"]
        if refusal is None:
            point = plan["selected"]["execution"]["point"]
            row_id = f"history:{len(semantics['histories'])}:{point}"
            requirement = session.construction_requirement(plan, record["checked"], row_id, question=decision)
            if requirement is not None:
                record["checked"]["construction_requirement"] = requirement
    _save(record_path, record)
    if refusal and not (
        refusal == "interface:coverage_unavailable"
        and record.get("checked", {}).get("action") == "repair_prerequisite"
    ):
        return {"code": refusal, "detail": detail}
    return {
        "code": "interface:semantic_question_checked",
        "path": path,
        "semantics": extended,
        "measurement": measured,
        "decision": record["checked"],
    }


def _semantic_request(decision):
    return {key: decision[key] for key in ("code", "action", "evidence", "construction_requirement", "enrolled_checks")
            if key in decision}


def _semantic_feedback(decision):
    if decision is None:
        return ""
    evidence = decision["evidence"]
    view = _semantic_request(decision)
    view["evidence"] = {
        key: evidence[key] for key in ("source", "basis", "observer", "reason", "obligations", "gained", "lost", "adopted")
        if key in evidence
    }
    return "\nSemantic receiver decision from checked evidence:\n" + json.dumps(view, ensure_ascii=False)


def _repetition_evidence(raw, telemetry):
    """Return (evidence, basis) of exact output repetition, or (None, None).

    A local stream observation comes first. A returned backend length reply
    also supplies exact content bytes for a suffix comparison."""
    trusted = telemetry.get("receiver_output") if isinstance(telemetry, dict) else None
    if (
        isinstance(trusted, dict)
        and trusted.get("code") == "receiver:exact_output_repetition"
        and telemetry.get("done_reason") is None
    ):
        return trusted, "stream"
    if isinstance(telemetry, dict) and telemetry.get("done_reason") == "length":
        measured = receiver_output.repetition(raw)
        if isinstance(measured, dict) and measured.get("code") == "receiver:exact_output_repetition":
            return {**measured, "channel": "content"}, "raw_suffix"
    return None, None


def _after_repetition(start, shape, measured, construction, tried_scopes, digest):
    proposed = receiver_repair_move.prepare(start, shape, measured, tried_scopes)
    if proposed is None and construction is None:
        proposed = receiver_repair_move.prepare_patch_reissue(start, shape, "interface:reply_repetition")
    if proposed is None:
        return None
    names = set(proposed["scope"])
    if any(source == digest and set(scope) == names for source, scope in tried_scopes):
        return None
    return proposed


def _construction_wire(plan):
    return _hash(json.dumps({
        "schema": receiver_ast.schema_sha256(plan["schema"]), "site": plan["site"],
        "scope": plan["scope"], "headers": plan["headers"],
        **({"fixed_module_import": plan["fixed_module_import"]} if "fixed_module_import" in plan else {}),
    }, sort_keys=True))


def _pre_candidate_recovery(frame, start, shape, measured, construction, wire, refusal,
                            context, issued, tried_scopes, exclusions, prerequisite, *, preflight=None, observed_wires=()):
    from . import semantic_continuation

    basis, digest = context["history"], context["source"]
    candidates = [prerequisite, _after_repetition(start, shape, measured, construction, tried_scopes, digest)]
    site = refusal.get("method") or (refusal.get("site") or {}).get("method")
    if site in wire["scope"] and len(wire["scope"]) > 1:
        candidates.append(receiver_repair_move.prepare_scope(
            start, shape, [site], use_declaration=True, warrant={
                "type": "construction_refusal_scope", "behavior_authority": False,
                "source_sha256": digest, "behavior_basis": basis, "site": refusal.get("site"),
            },
        ))
    choices = []
    for candidate in candidates:
        if candidate is None or not set(candidate["scope"]) <= set(wire["scope"]):
            continue
        move = {**candidate, "behavior_basis": basis}
        try:
            plan = receiver_ast.plan(frame, start, move, basis, exclusions=exclusions, version=wire["version"])
        except receiver_ast._Refused:
            continue
        if preflight is not None and (
            not (set(plan["scope"]) < set(wire["scope"]) or (plan["site"] is not None and wire["site"] is None))
            or not set(wire["required_bodies"]) <= set(plan["required_bodies"])
            or not preflight(move, plan)
        ):
            continue
        choices.append((_construction_wire(plan), move))
    decision, move = semantic_continuation.construction_recovery(
        context, refusal, _construction_wire(wire), choices, issued, observed_wires=observed_wires,
    )
    if "basis" in decision:
        issued.add((decision["basis"], decision["current_wire"]))
        if move is not None:
            issued.add((decision["basis"], decision["issued_wire"]))
    return decision, move


def _allowance_key(context, construction, wire_plan=None):
    if wire_plan is not None:
        return (tuple(sorted(context.items())), _construction_wire(wire_plan))
    scope = tuple(construction.get("scope") or [construction["method"]]) if construction else ()
    binding = construction.get("fixed_module_import", {}).get("statement") if construction else None
    return (context["history"], context["source"], scope, binding)


def _prepare_route(args, frame, start, move, context, whole, retry, archive_floors, retired, *, archival, exclusions=(),
                   wire_version=receiver_ast.CURRENT_VERSION, python_repair=None, scope_body_retry=None, rendering=None):
    try:
        typed = None if archival else receiver_ast.plan(
            frame, start, move, context["history"], exclusions=exclusions, version=wire_version,
            body_text=rendering != receiver_communication.CHECKED_REPAIR and scope_body_retry is None,
        )
        if python_repair is not None:
            typed = receiver_ast.continue_python(typed, python_repair)
        if scope_body_retry is not None:
            typed = receiver_ast.scoped_body_plan(start, args[3]["class_name"], typed, scope_body_retry)
            if typed is None:
                raise receiver_ast._Refused("scope", "The receiver body retry is unavailable.")
    except receiver_ast._Refused as error:
        return None, error.receipt, None
    key = _allowance_key(context, move, typed)
    if key in retired:
        return typed, {"outcome": "refused", "code": "interface:reply_incomplete_exhausted",
                       "detail": retired[key]}, None
    prepare = partial(
        interface_calls.prepare_archive if archival else interface_calls.prepare,
        *args, whole=whole, **({"wire_plan": typed} if not archival else {}),
    )
    prior_key, limit, telemetry = retry
    return typed, *prepare(
        previous_limit=limit if prior_key == key else None,
        previous_telemetry=telemetry if prior_key == key else None,
        construction=move,
        minimum_reply=archive_floors.get(key) if archival else None,
        rendering=rendering,
    )


ORDINARY_FINITE = "receiver_ordinary_finite/1"


def admission_stamp(spec, histories, source, observer):
    return _hash(json.dumps([ORDINARY_FINITE, spec["path"], _hash(spec["prose"]), source,
                             interface_repair.histories_sha256(histories), observer], ensure_ascii=False))


def unmeasured_source(residual, coverage=None):
    """Recognize source questions that are separate from the enrolled checks."""
    code = residual["code"]
    if code in {"interface:receiver_coverage_open", "interface:receiver_source_coverage_open",
                "interface:receiver_guard_coverage_open", "receiver_coverage:call_plan_unavailable",
                "interface:receiver_coverage_reading_open"}:
        detail = residual.get("detail")
        visible = [item for item in detail if isinstance(item, dict)] if isinstance(detail, list) else []
        return not any(item.get("standing") == "conflict" or item.get("conflicts")
                       for item in [*(coverage or {}).get("obligations", ()), *visible])
    return code in {
        "interface:receiver_method_open", "interface:receiver_semantic_opening_open",
        "receiver_roles:author_abstained", "receiver_roles:example_open", "receiver_roles:grounding_open",
        "receiver_roles:intake_open", "receiver_roles:refused", "receiver_roles:review_open",
        "receiver_roles:unbound_argument", "receiver_roles:unrepresented",
        "receiver_semantic_authoring:author_abstained", "receiver_semantic_authoring:review_abstain",
        "receiver_semantic_authoring:review_dissent",
    }


def supplied_test_contract(semantics, signatures):
    """Use verified test verdicts when no literal public calls were supplied."""
    evidence = state_contract._evidence([], {}, signatures, allow_single=True, allow_unjudged=True)
    return {"outcome": "ready", "code": "state_contract:ready", "scope": "supplied_unittest",
            "basis": state_contract._digest(state_contract._json([semantics, signatures, "supplied_unittest"])), **evidence}


def _ordinary_coverage(prose, signatures, semantics, inquiry, model_key, chat, *,
                       repeated_guards=True, finite=False, completed_policy=False, norm_lines=()):
    """Seat a bounded reading without handing the reviewer implementation evidence."""
    from . import receiver_coverage, receiver_semantic_authoring

    coverage = receiver_coverage.prepare(prose, signatures, semantics, derived=inquiry,
                                         repeated_guards=repeated_guards, typed_outcomes=completed_policy)
    prepared = coverage.get("prepared")
    review = coverage.get("review_needed")
    authored = block = None
    if review is not None:
        authored = receiver_semantic_authoring.seat(
            prose, signatures, model_key, chat=chat, coverage=coverage,
            independent=completed_policy, norm_lines=norm_lines,
        )
        if authored["code"] == "receiver_semantic_authoring:ready":
            if (authored.get("authority", {}).get("independence") == "known"
                    and authored.get("coverage", {}).get("basis") == review.get("basis")):
                revised = receiver_semantic.prepare(authored["document"], signatures)
                if revised["code"] == receiver_semantic.READY:
                    prepared = revised
                    if completed_policy:
                        pending = receiver_coverage.missing_reviewed_channels(review, authored["coverage"]["witnesses"])
                        if pending:
                            block = {"code": "interface:receiver_coverage_open", "detail": pending}
                else:
                    block = {"code": revised["code"], "detail": revised.get("detail")}
            else:
                block = {"code": "interface:coverage_review_basis", "detail": "Review does not attest this coverage basis."}
        else:
            block = {"code": authored["code"], "detail": authored.get("detail")}
        if block is not None and finite and authored["code"] != "receiver_semantic_authoring:ready":
            block = {"code": "interface:receiver_coverage_reading_open",
                     "detail": {"reader": authored["code"], "refusal": block}}
    unsupported = receiver_coverage.pending(coverage)
    # A search limit stays in the coverage receipt. Only a recognized open
    # obligation can withhold delivery after the public histories pass.
    planning = coverage.get("call_planning", {})
    if block is None and prepared is None and planning.get("code") == "plan_unavailable":
        block = {"code": "receiver_coverage:call_plan_unavailable", "detail": planning["cases"]}
    elif block is None and unsupported:
        block = {"code": "interface:receiver_coverage_open", "detail": unsupported}
    return coverage, prepared, authored, block


def _reviewed_checks(authored, session, semantics, passed):
    """Join the reviewed obligation to a complete checked public witness."""
    if authored is None or authored["code"] != "receiver_semantic_authoring:ready" or session is None:
        return []
    if session.seated["authority"] != authored["document"]["authority"]:
        return []
    reused = set(session.plan().get("reused_checked_probes", ()))
    checked, checked_channels = {}, {}
    for number, history in enumerate(semantics["histories"]):
        if not receiver_semantic._is_probe(history):
            continue
        steps = history["steps"]
        ids = [f"history:{number}:{i}" for i, step in enumerate(steps) if "expect" in step]
        if set(ids) <= passed:
            checked[steps[-1]["source"]["probe"]] = ids
        checked_channels[steps[-1]["source"]["probe"]] = number
    findings = []
    for case in authored.get("coverage", {}).get("witnesses", ()):
        if authored.get("witness_recipe", {}).get("protocol") == "receiver.coverage.witness/2":
            for witness in case["witnesses"]:
                index = checked_channels.get(witness["probe"])
                for channel in witness["channels"]:
                    point = witness["action_point" if channel == "action_return" else "terminal_point"]
                    row = f"history:{index}:{point}" if index is not None else None
                    findings.append({"obligation": case["obligation"], "source": case["source"], "channel": channel,
                                     "authority": witness["channel_authorities"][channel], "probe": witness["probe"], "row": row,
                                     "standing": "checked" if row in passed else "unobserved"})
            continue
        witnesses = [{**w, "passed_ids": checked.get(w["probe"], []), "reused": w["probe"] in reused}
                     for w in case["witnesses"] if w["probe"] in checked or w["probe"] in reused]
        findings.append({"obligation": case["obligation"], "source": case["source"], "witnesses": witnesses,
                         "standing": "checked" if witnesses else "unobserved"})
    return findings


def run(folder, result, model_key, chat, attempts, python):
    return _run(folder, result, model_key, chat, attempts, python, archival=False, completed_policy=True)


def run_archived(folder, result, model_key, chat, attempts, python, *, current_policy=False):
    """Reproduce the historical text protocol only with an injected offline transport."""
    if not callable(chat):
        raise TypeError("archived receiver replay requires an offline transport")
    return _run(folder, result, model_key, chat, attempts, python, archival=True, current_policy=current_policy)


def run_archived_ast(folder, result, model_key, chat, attempts, python, *,
                     wire_version=receiver_ast.ARCHIVED_VERSION, current_policy=False):
    """Replay a historical typed protocol with an injected offline transport."""
    if not callable(chat):
        raise TypeError("archived receiver replay requires an offline transport")
    if wire_version not in receiver_ast.RECORDED_VERSIONS:
        raise ValueError("archived AST replay requires a recorded wire version")
    return _run(folder, result, model_key, chat, attempts, python, archival=False,
                wire_version=wire_version, current_policy=current_policy)


def _compare_progress(before, histories, observer, candidate, transition, *, policy):
    return receiver_progress.compare(before, candidate, transition, histories, observer, policy=policy)


def _compiled_controls(measured, histories, opening):
    """Find unsettled compiler-enrolled controls independently of open public cells."""
    checks = opening["checks"]
    first = len(histories) - len(checks)
    open_cells = opening["open_cells"]
    required = {
        f"history:{index}:{point}": (point, step)
        for index in range(first, len(histories))
        for point, step in enumerate(histories[index]["steps"])
        if step["method"] not in open_cells
    }
    rows = interface_transition._index(measured) or {}
    observed = {
        key for key, (point, step) in required.items()
        if receiver_public_trial.row_matches(rows.get(key), step, point) and rows[key]["status"] == "passed"
    }
    return required.keys(), required.keys() - observed


def _compiled_checks_pass(measured, histories, opening):
    required, missing = _compiled_controls(measured, histories, opening)
    return bool(required) and not missing


def _reviewed_opening(prose, signatures, model_key, chat, semantics):
    """Try a reviewed relational reading on a frozen, implementation-free basis."""
    from . import receiver_semantic_authoring

    authored = receiver_semantic_authoring.seat(prose, signatures, model_key, chat=chat)
    if authored["code"] != "receiver_semantic_authoring:ready":
        return authored, None, None
    prepared = receiver_semantic.prepare(authored["document"], signatures)
    if prepared["code"] != receiver_semantic.READY:
        return authored, prepared, None
    session = receiver_semantic.Session(prepared["seated"], prepared["family"])
    return authored, prepared, receiver_semantic.opening(session, semantics, signatures)


def _run(folder, result, model_key, chat, attempts, python, *, archival, wire_version=receiver_ast.CURRENT_VERSION,
         current_policy=True, completed_policy=False):
    from .build import _write

    public_feedback = partial(_feedback, run_root=folder.resolve() if not archival and wire_version >= receiver_ast.PYTHON_VERSION else None)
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
    prose, signatures = spec["prose"], shape["signatures"]
    opening = None
    if not archival and not (frame.keys() & {
        "semantic", "derive_receiver_semantics", "state_bindings", "derive_state_bindings"
    }):
        reading = receiver_construction.prepare(prose, frame, shape, spec["path"])
        if reading is not None:
            _write(folder, "receiver_construction", reading, result)
            if reading["code"] == "receiver_construction:grounded":
                opening = reading
    semantic = None
    synthesis_block = None
    seeded_question = None
    keyed = None
    keyed_links = None
    norms = None
    reviewed_opening = None
    public_reading = None
    source_finding = None
    test_intake = None
    opening_block = None
    original_method_evidence = None
    observer = None
    enabled = current_policy and not archival and wire_version >= receiver_ast.COMPACT_VERSION
    if completed_policy:
        result["receiver_obligation_policy"] = receiver_semantic.TARGET_POLICY
    ordinary_opening = enabled and opening is None and not (frame.keys() & {
        "semantic", "derive_receiver_semantics", "state_bindings", "derive_state_bindings"
    })
    empty_shell = completed_policy and receiver_construction.empty_shell(frame)
    finite_admission = ordinary_opening and wire_version == receiver_ast.CURRENT_VERSION
    if finite_admission:
        result["receiver_admission_policy"] = ORDINARY_FINITE
        spec = {**spec, "_receiver_admission": ORDINARY_FINITE}
    unmeasured = []

    def retain_unmeasured(record, coverage=None):
        if finite_admission and unmeasured_source(record, coverage):
            unmeasured.append(record)
            return True
        return False
    semantic_document = frame.get("semantic")
    if frame.get("derive_receiver_semantics"):
        from . import receiver_semantic_authoring

        authored = receiver_semantic_authoring.seat(prose, signatures, model_key, chat=chat)
        _write(folder, "receiver_semantic_authoring", authored, result)
        if authored["code"] != "receiver_semantic_authoring:ready":
            return _failure(result, authored["code"], authored.get("detail"))
        semantic_document = authored["document"]
    if "semantic" in frame or frame.get("derive_receiver_semantics"):
        prepared = receiver_semantic.prepare(semantic_document, signatures)
        _write(folder, "receiver_semantic", prepared, result)
        synthesis = prepared.get("synthesis")
        if synthesis is None and prepared["code"].startswith("semantic_synthesis:"):
            synthesis = prepared
        if synthesis is not None:
            _write(folder, "semantic_synthesis", synthesis, result)
            synthesis_block = _unresolved_synthesis(synthesis)
        if prepared["code"] != receiver_semantic.READY:
            return _failure(result, prepared["code"], prepared.get("detail"))
        semantic = receiver_semantic.Session(prepared["seated"], prepared["family"])
    seated = state_binding_authoring.seat(
        frame, prose, signatures, model_key, chat=chat
    )
    if seated is not None:
        _write(folder, "state_binding_authoring", seated, result)
        semantics = (
            _derive_bound(prose, signatures, frame.get("histories"), seated)
            if seated["outcome"] == "ready"
            else {"histories": [], **seated}
        )
    else:
        authored_histories = frame.get("histories")
        if opening is not None and (authored_histories is None or isinstance(authored_histories, list)):
            authored_histories = [*(authored_histories or []), *(item["history"] for item in opening["checks"])]
        norms = receiver_norms.catalog(prose, signatures, whole_clauses=True) if ordinary_opening else None
        if norms is not None:
            _write(folder, "receiver_norms", norms, result)
            if norms["code"] != "receiver_norms:ready":
                return _failure(result, norms["code"])
        semantics = state_contract.derive(
            prose, signatures, authored_histories, norm_lines=norms["excluded"] if norms else (),
            allow_single=norms is not None,
        )
        if ordinary_opening and norms is None and "histories" not in frame and (
            receiver_basis.eligible(signatures, semantics.get("histories", [])) or
            semantics["code"] == "state_contract:no_cross_call_observation"
        ):
            context = receiver_norms.catalog(prose, signatures, whole_clauses=True, include_context=True)
            if context is not None:
                contextual = state_contract.derive(prose, signatures, authored_histories, allow_single=True)
                if (receiver_basis.eligible(signatures, contextual.get("histories", []))
                        and receiver_norms.needs_context(prose, signatures, contextual, context,
                                                         inherited=frame["module"] is not None)):
                    norms, semantics = context, contextual
            if norms is not None:
                _write(folder, "receiver_norms", norms, result)
                if norms["code"] != "receiver_norms:ready":
                    return _failure(result, norms["code"])
        if ordinary_opening and wire_version >= receiver_ast.PYTHON_VERSION and authored_histories is None:
            test_intake = receiver_test_intake.prepare(spec, shape, semantics, norms=norms)
            if test_intake is not None:
                if norms is None:
                    context = receiver_norms.catalog(prose, signatures, whole_clauses=True, include_context=True)
                    if (context is not None and context["code"] == "receiver_norms:ready" and not context["excluded"]
                            and any(clause["method"] is not None for clause in context["clauses"])
                            and state_contract.derive(prose, signatures, allow_single=True) == semantics):
                        norms = context
                        _write(folder, "receiver_norms", norms, result)
                _write(folder, "receiver_test_intake", test_intake, result)
                semantics = test_intake["semantics"]
        if finite_admission and frame.get("tests") and semantics["code"] in {
            "state_contract:no_evidence", "state_contract:no_cross_call_observation",
        }:
            literal = state_contract.derive(prose, signatures, authored_histories,
                                            norm_lines=norms["excluded"] if norms else (), allow_single=True)
            semantics = supplied_test_contract(literal, signatures) if literal["code"] == "state_contract:no_evidence" else literal
        # A parse/refusal from the ordinary evidence owner retains precedence.
        if ordinary_opening and semantics["code"] in {"state_contract:ready", "state_contract:no_evidence"}:
            given = test_intake["original"] if test_intake is not None else semantics
            original_method_evidence = receiver_basis.unexamined(signatures, given["histories"])
            exact_norms = receiver_norms.catalog(prose, signatures) if norms and norms["excluded"] else norms
            keyed = receiver_keyed.prepare(prose, signatures) if not exact_norms or not exact_norms["excluded"] else None
            unresolved_opening = keyed is None or keyed["code"] != "receiver_keyed:ready"
            relation_format = receiver_public_relation.CURRENT if completed_policy else receiver_public_relation.RANKED
            question = (receiver_public_relation.make(prose, signatures, semantics, norms, version=relation_format)
                        if unresolved_opening and wire_version >= receiver_ast.PYTHON_VERSION else None)
            if frame.get("tests") and unresolved_opening and (question is not None or norms is not None or test_intake is not None):
                observer, result["observer_sha256"] = _freeze_observer(folder)
                preflight = _measure(folder / "test_preflight", spec, shape, {"histories": []}, frame["starter"], python, observer)
                if preflight["code"] in {"interface:test_load", "interface:observer_unavailable"}:
                    _write(folder, "receiver_contract", {"interface": shape, "semantics": semantics}, result)
                    result.update(stage="interface_check", attempts=[])
                    return _failure(result, preflight["code"], preflight.get("detail"))
            if question is not None:
                public_reading = receiver_public_relation.seat(prose, signatures, semantics, question, model_key, chat)
                _write(folder, "receiver_public_relation", public_reading, result)
                if public_reading["code"] == "receiver_public_relation:ready":
                    keyed = public_reading["plan"]
                    if conflicts := keyed["relation"].get("conflicts"):
                        result["receiver_source_conflicts"] = conflicts
                elif (public_reading["format"] in receiver_public_relation.RANKED_FORMATS
                      and public_reading["code"] == "receiver_public_relation:conflict"):
                    result["receiver_source_conflicts"] = public_reading["detail"]
            if (norms is not None and (test_intake is None or given["code"] == "state_contract:ready") and unresolved_opening
                    and "receiver_source_conflicts" not in result
                    and (keyed is None or keyed["code"] != "receiver_keyed:ready")):
                receipt = receiver_roles.seat(prose, signatures, norms, semantics, model_key, chat=chat,
                                              scoped_only=finite_admission and semantics["outcome"] == "ready",
                                              revise_draft=completed_policy,
                                              continuation_budget=result.get("receiver_inquiry_budget", 2))
                _write(folder, "receiver_roles", receipt, result)
                if receipt["code"] != "receiver_roles:ready":
                    source_finding = receiver_roles.outstanding_source_finding(receipt)
                    if semantics["outcome"] != "ready" and not finite_admission:
                        _write(folder, "receiver_contract", {"interface": shape, "semantics": semantics}, result)
                        return _failure(result, receipt["code"], receipt.get("detail"))
                    opening_block = {"code": receipt["code"], "detail": receipt.get("detail")}
                    keyed = None
                else:
                    keyed = receipt["plan"]
                    opening_block = receipt.get("coverage_residual")
            if public_reading is not None and public_reading["code"] == "receiver_public_relation:conflict":
                opening_block = {"code": public_reading["code"], "detail": public_reading["detail"]}
            if keyed is not None:
                _write(folder, "receiver_keyed", keyed, result)
            if keyed and keyed["code"] == "receiver_keyed:ready":
                attached = receiver_keyed.attach(keyed, semantics, signatures, catalog=norms)
                if attached["code"] != "receiver_keyed:attached":
                    return _failure(result, attached["code"], attached.get("detail"))
                if "rebound_plan" in attached:
                    keyed = attached["rebound_plan"]
                    _write(folder, "receiver_keyed", keyed, result)
                semantics, keyed_links = attached["semantics"], attached["links"]
                _write(folder, "receiver_keyed_obligations", keyed_links, result)
            elif test_intake is not None and opening_block is None and norms is not None:
                open_clauses = [clause for clause in norms["clauses"] if clause["method"] is not None]
                if open_clauses:
                    opening_block = {"code": "interface:receiver_source_coverage_open", "detail": open_clauses}
            elif (test_intake is None and opening_block is None
                  and (keyed is not None or semantics["code"] == "state_contract:no_evidence")
                  and not finite_admission
                  and "histories" not in frame):
                authored, prepared, reviewed = _reviewed_opening(prose, signatures, model_key, chat, semantics)
                _write(folder, "receiver_semantic_authoring", authored, result)
                if reviewed is not None:
                    _write(folder, "receiver_semantic_opening", {k: v for k, v in reviewed.items() if k != "semantics"}, result)
                if reviewed and reviewed["code"] == "receiver_semantic:opening_ready":
                    assert prepared is not None
                    reviewed_opening = reviewed
                    semantic = receiver_semantic.Session(prepared["seated"], prepared["family"])
                    semantics = dict(reviewed["semantics"], outcome="ready", code="state_contract:ready")
                    synthesis_block = _unresolved_synthesis(prepared.get("synthesis"))
                    _write(folder, "receiver_semantic", prepared, result)
                elif keyed is not None or authored["code"] in {
                    "receiver_semantic_authoring:review_dissent", "receiver_semantic_authoring:review_abstain",
                    "receiver_semantic_authoring:independence",
                }:
                    opening_block = {"code": "interface:receiver_semantic_opening_open",
                                     "detail": {"keyed": keyed, "authoring": authored["code"],
                                                "opening": reviewed["code"] if reviewed else None}}
                    if semantics["code"] == "state_contract:no_evidence":
                        return _failure(result, opening_block["code"], opening_block["detail"])
        if enabled and semantic is not None and ("semantic" in frame or completed_policy):
            initial_only = receiver_semantic.authored_single_needed(semantic, semantics)
            if semantics["code"] == "state_contract:no_cross_call_observation":
                semantics = state_contract.derive(prose, signatures, authored_histories, allow_single=True)
            if semantics["code"] in {"state_contract:ready", "state_contract:no_evidence"}:
                reviewed_opening = (
                    receiver_semantic.target_opening(semantic, semantics, signatures) if completed_policy
                    else receiver_semantic.authored_opening(semantic, semantics, signatures, initial_only=initial_only)
                )
                if completed_policy and reviewed_opening is not None and receiver_semantic.sole_separating_target(
                    reviewed_opening, semantic,
                ):
                    semantic.enrolled_target = reviewed_opening["checks"][0]["probe"]
                    _write(folder, "receiver_public_target_question", {
                        key: value for key, value in reviewed_opening.items() if key != "semantics"
                    }, result)
                    reviewed_opening = None
                if reviewed_opening is not None:
                    _write(folder, "receiver_semantic_opening", {k: v for k, v in reviewed_opening.items() if k != "semantics"}, result)
                    if reviewed_opening["code"] != "receiver_semantic:opening_ready":
                        if not completed_policy or semantics["code"] != "state_contract:ready":
                            return _failure(result, reviewed_opening["code"], reviewed_opening.get("unresolved"))
                        opening_block = {"code": "interface:semantic_intent_open", "detail": reviewed_opening["unresolved"]}
                        reviewed_opening = None
                    else:
                        semantics = dict(reviewed_opening["semantics"], outcome="ready", code="state_contract:ready")
                elif initial_only and not any(row["mode"] == "receiver" for row in semantic.seated["probes"]):
                    return _failure(result, "receiver_semantic:authored_observation_open", "No executable receiver observation.")
        if (
            semantics["code"] == "state_contract:no_evidence"
            and (semantic is not None or "histories" not in frame)
        ):
            if semantic is None:
                from .state_proposal import derive_from_prose

                semantics = derive_from_prose(
                    prose, signatures, model_key, chat=chat,
                    norm_lines=norms["excluded"] if completed_policy and norms is not None else (),
                    prior_source=source_finding,
                )
            else:
                plan = semantic.plan()
                question = semantic.advance("question", plan=plan)
                seeded_question = {"plan": plan, "question": question}
                if question["action"] != "observe":
                    _write(folder, "semantic_question_01", seeded_question, result)
                    code = "interface:semantic_intent_open" if question["action"] == "ask_intent" else "interface:semantic_question_open"
                    if synthesis_block is not None and code == "interface:semantic_question_open":
                        return _failure(result, "interface:semantic_synthesis_open", synthesis_block)
                    return _failure(result, code, "semantic_question_01.json")
                lowered, enrolled = semantic.lower_question(
                    plan, {"histories": [], "basis": semantic.seated["basis"]}, signatures,
                )
                if enrolled is not None:
                    seeded_question["enrolled_probe"] = enrolled
                if lowered["code"] != receiver_semantic.HISTORY:
                    seeded_question["refusal"] = lowered
                    _write(folder, "semantic_question_01", seeded_question, result)
                    return _failure(result, lowered["code"], lowered.get("detail"))
                semantics = dict(lowered["semantics"], outcome="ready", code="state_contract:ready")
    method_disposition = None
    if original_method_evidence is not None and semantics["outcome"] == "ready":
        method_disposition = receiver_basis.disposition(signatures, original_method_evidence, semantics["histories"],
                                                       source_enabled=norms is not None)
    contract_record = {"interface": shape, "semantics": semantics}
    if finite_admission:
        contract_record["admission_policy"] = ORDINARY_FINITE
    if method_disposition is not None:
        contract_record["method_disposition"] = method_disposition
    _write(folder, "receiver_contract", contract_record, result)
    if semantics["outcome"] != "ready":
        return _failure(result, semantics["code"], semantics.get("detail"))
    histories = semantics["histories"]
    _write(folder, "specification_complexity", receiver_specification.measure(histories), result)
    inquiry = receiver_inquiry.plan(prose, signatures, semantics)
    coverage_block: dict | None = None
    coverage_review = None
    admitted = None
    ordinary_session = False
    ordinary_instrument = False
    if opening is not None:
        # The complete clause reading supplied checked histories for every law.
        # Ordinary inquiry still runs on those histories in the main loop.
        prepared = opening["seat"]
        semantic = receiver_semantic.Session(prepared["seated"], prepared["family"])
        _write(folder, "receiver_semantic", prepared, result)
    elif (semantic is None and seated is None and (keyed_links is None or completed_policy)
          and "receiver_source_conflicts" not in result):
        admitted, prepared, coverage_review, coverage_block = _ordinary_coverage(
            prose, signatures, semantics, inquiry, model_key, chat, repeated_guards=current_policy,
            finite=finite_admission, completed_policy=completed_policy,
            norm_lines=norms["excluded"] if completed_policy and norms is not None else (),
        )
        _write(folder, "receiver_coverage", admitted, result)
        result["receiver_coverage_status"] = {
            "code": admitted["code"], "basis": admitted.get("basis"),
            "legacy_plan": {key: inquiry[key] for key in ("code", "checks")},
            "residual": coverage_block,
        }
        if coverage_review is not None:
            _write(folder, "receiver_semantic_authoring", coverage_review, result)
        if prepared is not None and prepared["code"] == receiver_semantic.READY:
            _write(folder, "receiver_semantic", prepared, result)
            synthesis_block = _unresolved_synthesis(prepared.get("synthesis"))
            semantic = receiver_semantic.Session(prepared["seated"], prepared["family"])
            ordinary_session = True
            ordinary_instrument = (coverage_review is None or coverage_review["code"] != "receiver_semantic_authoring:ready"
                                   or semantic.seated["authority"] != coverage_review["document"]["authority"])
            if enabled and not ordinary_instrument:
                required = [witness["probe"] for case in coverage_review["coverage"]["witnesses"]
                            for witness in case["witnesses"]]
                reviewed = (
                    receiver_semantic.target_opening(
                        semantic, semantics, signatures, reviewed_cases=coverage_review["coverage"]["witnesses"],
                    ) if completed_policy else receiver_semantic.opening(semantic, semantics, signatures, required=required)
                )
                _write(folder, "receiver_semantic_opening", {k: v for k, v in reviewed.items() if k != "semantics"}, result)
                if reviewed["code"] != "receiver_semantic:opening_ready":
                    return _failure(result, reviewed["code"], reviewed.get("detail"))
                reviewed_opening = reviewed
                semantics = reviewed["semantics"]
                histories = semantics["histories"]
                _write(folder, "receiver_contract", {**contract_record, "semantics": semantics}, result)
                _write(folder, "specification_complexity", receiver_specification.measure(histories), result)
    if semantic is not None:
        semantic.coverage_start = sum(not receiver_semantic._is_probe(h) for h in histories)
        semantic.coverage_histories = tuple(check["history"] for check in inquiry["checks"])
    reviewed_links = None
    reviewed_view = None
    opening_links = keyed_links
    opening_view = None
    if keyed_links is not None:
        assert keyed is not None
        opening_view = {k: keyed[k] for k in ("authority", "basis", "relation", "laws", "selected", "comparisons")}
        opening_view["observation_links"] = keyed_links
    if reviewed_opening is not None:
        assert semantic is not None
        reviewed_links = receiver_semantic.opening_links(reviewed_opening, histories)
        reviewed_view = receiver_semantic.opening_view(semantic.seated, reviewed_opening)
        if opening_links is None:
            opening_links, opening_view = reviewed_links, reviewed_view
        if reviewed_opening["unresolved"]:
            opening_block = {"code": "interface:semantic_intent_open", "detail": reviewed_opening["unresolved"]}
    public_trial_plan = (keyed if keyed_links is not None and public_reading is not None
                         and public_reading["format"] == receiver_public_relation.CURRENT
                         and public_reading.get("plan") is keyed else None)
    coverage_checked = False
    result.update(stage="interface_check", standing="finite_receiver_histories", attempts=[])
    reasoning_policy = receiver_reasoning.POLICY if not archival and wire_version == receiver_ast.CURRENT_VERSION else (
        receiver_reasoning.ARCHIVED_POLICY
    )
    if not archival:
        result["receiver_reasoning_policy"] = reasoning_policy
    if reasoning_policy == receiver_reasoning.POLICY:
        result["receiver_scope_projection"] = receiver_ast.SCOPE_PROJECTION
    if observer is None:
        observer, result["observer_sha256"] = _freeze_observer(folder)
    evidence_policy = current_policy and (
        admitted is not None or keyed_links is not None or reviewed_opening is not None or completed_policy and semantic is not None
    )
    if completed_policy:
        result["receiver_prefix_policy"] = receiver_semantic.PREFIX_POLICY
    if completed_policy and semantic is not None:
        semantic.normative_prefix = True
    progress_policy = receiver_progress.CURRENT if completed_policy else receiver_progress.POLICY
    if evidence_policy:
        result["receiver_progress_policy"] = {
            "id": progress_policy, "interpreter": str(python or sys.executable), "legacy_basis": archival,
        }

    def project(measured, source, active_histories):
        if not evidence_policy:
            return None
        return receiver_progress.project(measured, source, active_histories, result["observer_sha256"])

    def checked_disposition(measured, source, active_histories):
        passed_ids, checked = _disposition(measured)
        if evidence_policy and (checked or completed_policy):
            projection = project(measured, source, active_histories)
            checked = checked and receiver_progress.ready(projection, active_histories)
            if completed_policy:
                passed_ids = projection["completed"] | projection["tests"] if projection is not None else set()
        return passed_ids, checked

    def record_opening_checked(measured, source):
        if opening_links is None:
            return None
        assert opening_view is not None
        projection = project(measured, source, histories)
        if projection is None:
            return {"code": "interface:semantic_opening_execution_unavailable", "detail": None}
        _write(folder, "receiver_opening_checked", {
            "authority": opening_view["basis"], "source_sha256": source, "behavior_basis": frozen,
            "obligations": sorted(opening_links.keys() & projection["completed_steps"]),
            "protected": sorted(projection["completed"] | projection["tests"]),
            "observer_sha256": result["observer_sha256"],
        }, result)
        if reviewed_links is not None and reviewed_opening.get("policy") == receiver_semantic.TARGET_POLICY:
            _write(folder, "receiver_public_targets_checked", receiver_semantic.checked_targets(
                reviewed_links, projection, measured, histories, reviewed_view["basis"], source, frozen,
                result["observer_sha256"],
            ), result)
        if public_reading is None or public_reading.get("plan") is not keyed:
            return None
        public_checks = receiver_public_relation.checks(keyed, opening_links, projection["completed"])
        public_checks.update(source_sha256=source, behavior_basis=frozen)
        if public_trial_plan is not None:
            public_checks["checked_trials"] = receiver_public_trial.checked(
                public_trial_plan, opening_links, measured, histories, projection,
            )
        public_checks["residual"] = receiver_public_relation.residual(
            prose, signatures, semantics, inquiry, public_checks, keyed, histories, projection["completed"],
        )
        _write(folder, "receiver_public_relation_checked", public_checks, result)
        return public_checks["residual"]

    learning = interface_transition.Learning()
    result["transition_learning"] = learning.receipts
    binding = semantics.get("state_bindings")
    binding_basis = binding.get("basis") if isinstance(binding, dict) else None
    behavior_basis = partial(
        _transition_basis,
        spec,
        shape,
        python=python,
        observer_hashes=result["observer_sha256"],
        binding_basis=binding_basis,
        semantic_basis=(keyed["basis"] if keyed_links is not None and keyed is not None else
                        semantic.seated["basis"] if semantic is not None else None),
        legacy=archival,
    )
    frozen = behavior_basis(histories)
    if opening_view is not None:
        _write(folder, "receiver_opening_request", {
            "source_sha256": _hash(frame["starter"]), "behavior_basis": frozen, "authority": opening_view["basis"],
        }, result)
    semantic_context = behavior_basis if semantic is not None or keyed_links is not None else None
    semantic_observer = behavior_basis([]) if semantic_context is not None else None
    start = frame["starter"]
    baseline_path = folder / "baseline"
    baseline = _measure_with_context(
        baseline_path, spec, shape, semantics, start, python, observer,
        semantic_context=semantic_context,
    )
    active_bindings = _binding_contradictions(
        baseline_path, baseline, semantics, _hash(start), frozen
    )
    semantic_decision = None
    semantic_done = semantic is None or reviewed_opening is not None
    if semantic is not None:
        semantic_decision = semantic.checked(baseline, semantics, _hash(start), semantic_observer, frozen)
        _write(folder, "semantic_baseline", semantic_decision, result)
        if semantic_decision["code"] != "semantic_epoch:ready" and baseline["code"] == "interface:observed":
            return _failure(result, semantic_decision["code"], semantic_decision["evidence"])
        if seeded_question is not None:
            seeded_question.update(
                checked=semantic_decision,
                source_sha256=_hash(start),
                behavior_basis=frozen,
                observations=str(baseline_path / "observations.json"),
            )
            _write(folder, "semantic_question_01", seeded_question, result)
    passed, ready = checked_disposition(baseline, _hash(start), histories)
    if conflicts := result.get("receiver_source_conflicts"):
        recorded_opening = record_opening_checked(baseline, _hash(start))
        if recorded_opening is not None and recorded_opening["code"] == "receiver_public_relation:conflict":
            result["receiver_partial_source"] = {
                "path": str((baseline_path / spec["path"]).resolve()), "source_sha256": _hash(start),
                "observations_passed": len(passed),
            }
        return _failure(result, "receiver_public_relation:conflict", conflicts)
    if baseline["code"] != "interface:observed":
        return _failure(result, baseline["code"], baseline.get("detail"))
    inventory = set(baseline["test_inventory"])
    selected = folder / "baseline" / spec["path"]
    current_measurement = baseline
    candidate_observed = False
    opening_cells = ()
    if opening is not None and not ready:
        assert semantic is not None and semantic_observer is not None
        expected_execution = receiver_semantic.execution_receipt(_hash(start), semantic_observer, frozen, histories)
        patch = receiver_construction.lower(
            opening, prose, frame, shape, spec["path"], start, frozen, baseline["semantic_execution"], expected_execution
        )
        if patch["outcome"] != "written":
            return _failure(result, patch["code"], patch.get("detail"))
        source, warrant = patch["source"], patch["warrant"]
        candidate = _hash(source)
        directory = folder / "compiled_opening"
        measured = _measure_with_context(
            directory, spec, shape, semantics, source, python, observer, semantic_context=semantic_context,
        )
        transition = interface_transition.compare(
            baseline, measured, baseline=_hash(start), candidate=candidate, basis=frozen,
            candidate_basis=frozen, scope=patch["methods"],
        )
        checked_passes, checked_ready = checked_disposition(measured, candidate, histories)
        opening_epoch = replace(semantic)
        candidate_decision = opening_epoch.checked(measured, semantics, candidate, semantic_observer, frozen)
        shared = (candidate_decision["epoch"] or {}).get("incumbent")
        keep = (
            bool(transition["gained"])
            and (checked_ready or (
                opening["open_cells"] and _compiled_checks_pass(measured, histories, opening)
            ))
            and _keeps_obligations(measured, inventory, passed)
            and candidate_decision["code"] == "semantic_epoch:ready"
            and shared is not None and shared["source"] == candidate
        )
        decision = {"action": "observe_compiled_receiver_opening", "warrant": warrant, "transition": transition,
                    "selected": keep, "observed": measured["code"], "directory": str(directory),
                    "semantic_decision": candidate_decision}
        result["compiled_opening"] = decision
        _save(directory / "decision.json", decision)
        if not keep:
            return _failure(result, "interface:receiver_construction_open", {
                "incumbent": _hash(start), "candidate": candidate, "decision": str(directory / "decision.json"),
            })
        start, current_measurement, selected = source, measured, directory / spec["path"]
        passed, ready = checked_passes, checked_ready
        semantic, semantic_decision = opening_epoch, candidate_decision
        active_bindings = _binding_contradictions(directory, measured, semantics, candidate, frozen)
        candidate_observed = True
        opening_cells = tuple(opening["open_cells"])
    whole = receiver_specification.measure(histories, current_measurement, source_sha256=_hash(start))
    _save(selected.parent / "specification_complexity.json", whole)
    construction = None
    stalled = None
    tried_methods = set()
    tried_scopes = set()
    tried_public = set()
    tried_bindings = set()
    tried_operations = set()
    issued_reasoning = set()
    propagated = {}
    reasoning_open = None
    evidence = {}

    def route(plan):
        if plan is None or archival or "behavior_basis" in plan:
            return plan
        return {**plan, "behavior_basis": frozen}

    def native_trial():
        if test_intake is None:
            return None
        return next((route(trial) for trial in receiver_test_intake.contradicted(
            test_intake, current_measurement, start, selected.resolve(), shape, frozen,
        ) if (_hash(start), trial["method"]) not in tried_methods), None)

    def checked_binding():
        return route(interface_repair.binding_prerequisite(
            evidence, start, evidence.get("source_path", selected), spec, shape, current_measurement,
            histories, frozen, result["observer_sha256"], tried_bindings, archival=archival,
        ))
    previous_limit = previous_telemetry = None
    pending_key = None
    archive_floors = {}
    length_relaxations = {}
    retired = {}
    issued_typed = set()
    pending_recovery = False
    pending_python = None
    pending_scope_body = None
    refused_fills = {}
    recovery_wires = set()
    binding_transport_retries = set()
    binding_trial = None
    behavioral_feedback = ""
    if not ready:
        evidence = interface_repair.assess(
            selected, spec, shape, semantics, current_measurement, _hash(start), focus=True, basis=whole,
        )
        _save(selected.parent / "repair_guidance.json", evidence)
        observed_source = "starter" if archival else "retained source"
        behavioral_feedback = (
            f"Python ran the {observed_source}. Trace the observed disagreement through this receiver's calls. "
            "A correct return may still leave a later call without the state it needs.\n"
            + json.dumps(public_feedback(current_measurement, histories, basis=whole, source_sha256=_hash(start)), ensure_ascii=False)
            + interface_repair.render(evidence)
        )
    feedback = behavioral_feedback
    seen = {_hash(start)}
    profile = contract.MODELS[model_key]
    thinking = profile.get("think") is True
    incomplete = completed = 0
    wire_limit = attempts * 2
    program_trials = 0
    phase_trials = 0

    def phase_trial(ordinal, proposal, observed, proposal_path, *, after_attempt=False):
        nonlocal phase_trials
        if not enabled or semantic_context is None or binding_basis is not None or phase_trials >= receiver_phase_repair.LIMIT:
            return None
        inspected = {item["candidate"] for item in result["attempts"] if "candidate" in item}
        inspected.update(item["warrant"]["candidate"] for item in result.get("compiled_phases", ()))
        plan = receiver_phase_repair.prepare(
            frame, shape, start, proposal, current_measurement, observed, histories,
            result["observer_sha256"], frozen, semantic_observer, inspected,
        )
        if plan is None:
            return None
        phase_trials += 1
        warrant, changed = plan["warrant"], plan["patch"]["source"]
        digest = warrant["candidate"]
        seen.add(digest)
        trial = folder / f"phase_trial_{phase_trials:02d}"
        receipt = _measure_with_context(trial, spec, shape, semantics, changed, python, observer,
                                        semantic_context=semantic_context)
        transition, progress, keep = receiver_phase_repair.compare(current_measurement, receipt, warrant, histories)
        epoch, checked = semantic, semantic_decision
        if keep and semantic is not None:
            epoch = deepcopy(semantic)
            checked = epoch.checked(receipt, semantics, digest, semantic_observer, frozen)
            shared = (checked["epoch"] or {}).get("incumbent")
            keep = checked["code"] == "semantic_epoch:ready" and shared is not None and shared["source"] == digest
        decision = {"action": receiver_phase_repair.ACTION, "warrant": warrant, "selected": keep,
                    "transition": transition, "receiver_progress": progress, "directory": str(trial),
                    "incumbent_path": str(selected), "proposal_path": str(proposal_path), "attempt": ordinal,
                    "after_attempt": after_attempt, "interpreter": str(python or sys.executable)}
        if checked is not semantic_decision:
            decision["semantic_decision"] = checked
        _save(trial / "decision.json", decision)
        result.setdefault("compiled_phases", []).append(decision)
        if keep:
            return changed, receipt, trial / spec["path"], epoch, checked
        return None

    def adopt_phase(next_state):
        nonlocal start, current_measurement, selected, semantic, semantic_decision
        nonlocal passed, ready, active_bindings, candidate_observed, whole, evidence, feedback, behavioral_feedback
        prior_source = start
        start, current_measurement, selected, semantic, semantic_decision = next_state
        digest = _hash(start)
        passed, ready = checked_disposition(current_measurement, digest, histories)
        ready = ready and receiver_progress.ready(
            receiver_progress.project(current_measurement, digest, histories, result["observer_sha256"]), histories,
        )
        active_bindings = _binding_contradictions(selected.parent, current_measurement, semantics, digest, frozen)
        candidate_observed = True
        whole = receiver_specification.measure(histories, current_measurement, source_sha256=digest)
        _save(selected.parent / "specification_complexity.json", whole)
        if not ready:
            evidence = interface_repair.assess(
                selected, spec, shape, semantics, current_measurement, digest,
                focus=True, prior_source=prior_source, basis=whole,
            )
            feedback = behavioral_feedback = (
                json.dumps(public_feedback(current_measurement, histories, basis=whole, source_sha256=digest), ensure_ascii=False)
                + interface_repair.render(evidence)
            )

    for i in range(1, wire_limit + 2):
        while (not ready and program_trials < 3 and keyed is not None and keyed_links is not None
               and construction is None and pending_python is None):
            plan = receiver_program_python.prepare(
                keyed, keyed_links, frame, start, current_measurement, histories, result["observer_sha256"],
                semantic_observer, frozen, seen,
            )
            if plan is None:
                break
            if plan is not None:
                program_trials += 1
                patch, warrant = plan["patch"], plan["warrant"]
                candidate, source = warrant["candidate_sha256"], patch["source"]
                seen.add(candidate)
                trial = folder / f"program_trial_{program_trials:02d}"
                measured = _measure_with_context(trial, spec, shape, semantics, source, python, observer,
                                                 semantic_context=semantic_context)
                transition = interface_transition.compare(
                    current_measurement, measured, baseline=_hash(start), candidate=candidate,
                    basis=frozen, candidate_basis=frozen, scope=patch["methods"],
                )
                progress = receiver_progress.compare(
                    current_measurement, measured, transition, histories, result["observer_sha256"], policy=progress_policy,
                )
                keep = bool(keyed_links.keys() & set(progress.get("completed_prefix_gains", ()))) and (
                    progress["preserved"] and _keeps_obligations(measured, inventory, passed))
                decision = {"action": "observe_compiled_receiver_program", "warrant": warrant, "selected": keep,
                            "transition": transition, "receiver_progress": progress, "directory": str(trial),
                            "baseline_path": str(selected), "before_attempt": i}
                _save(trial / "decision.json", decision)
                result.setdefault("compiled_programs", []).append(decision)
                if keep:
                    prior_source = start
                    start, current_measurement, selected = source, measured, trial / spec["path"]
                    passed, ready = checked_disposition(measured, candidate, histories)
                    active_bindings = _binding_contradictions(trial, measured, semantics, candidate, frozen)
                    candidate_observed = True
                    whole = receiver_specification.measure(histories, measured, source_sha256=candidate)
                    _save(trial / "specification_complexity.json", whole)
                    if not ready:
                        evidence = interface_repair.assess(
                            selected, spec, shape, semantics, measured, candidate, focus=True,
                            prior_source=prior_source, basis=whole,
                        )
                        feedback = behavioral_feedback = (
                            json.dumps(public_feedback(measured, histories, basis=whole, source_sha256=candidate), ensure_ascii=False)
                            + interface_repair.render(evidence)
                        )
        if not ready and construction is None and pending_python is None:
            phase = phase_trial(i, start, current_measurement, selected)
            if phase is not None:
                adopt_phase(phase)
        if ready and not coverage_checked:
            coverage_checked = True
            digest = _hash(start)
            if semantic is not None:
                try:
                    inquiry = receiver_semantic.rebase_coverage(inquiry, semantics, signatures)
                except state_contract._Refused as exc:
                    return _failure(result, exc.code, str(exc))
            record, covered, refusal, refusal_detail = _coverage(
                folder, inquiry, spec, shape, semantics, start, python, observer, passed, inventory,
                semantic_context=semantic_context, prior_projection=project(current_measurement, digest, histories),
            )
            expanded_basis = frozen
            covered_bindings = []
            if covered is not None:
                extended = inquiry["semantics"]
                measured_basis = behavior_basis(extended["histories"])
                covered_bindings = _binding_contradictions(
                    folder / "coverage",
                    covered,
                    extended,
                    digest,
                    measured_basis,
                )
                if covered_bindings:
                    record["binding_contradictions"] = covered_bindings
                if not refusal:
                    expanded_basis = measured_basis
            record["behavior_basis"] = {"prior": frozen, "active": expanded_basis}
            if refusal:
                record["status"] = "refused"
                record["next_action"] = "inspect_coverage_measurement"
                record["refusal"] = {"code": refusal, "detail": refusal_detail}
            _write(folder, "receiver_inquiry", record, result)
            if refusal:
                return _failure(result, refusal, refusal_detail)
            if covered is not None:
                semantics = inquiry["semantics"]
                histories = semantics["histories"]
                frozen = expanded_basis
                tried_scopes.clear()
                current_measurement = covered
                active_bindings = covered_bindings
                passed, ready = checked_disposition(covered, digest, histories)
                if semantic is not None:
                    semantic_decision = semantic.checked(covered, semantics, digest, semantic_observer, frozen)
                    _write(folder, "semantic_coverage", semantic_decision, result)
                    if semantic_decision["code"] != "semantic_epoch:ready":
                        return _failure(result, semantic_decision["code"], semantic_decision["evidence"])
                whole = receiver_specification.measure(histories, covered, source_sha256=digest)
                coverage_path = folder / "coverage"
                if evidence_policy:
                    selected = coverage_path / spec["path"]
                _save(coverage_path / "specification_complexity.json", whole)
                construction = None
                if not ready:
                    evidence = interface_repair.assess(
                        coverage_path / spec["path"], spec, shape, semantics, covered, digest, focus=True, basis=whole
                    )
                    _save(coverage_path / "repair_guidance.json", evidence)
                    behavioral_feedback = (
                        "Coverage of the specification's stated rules found a disagreement in the current source.\n"
                        + json.dumps(
                            public_feedback(covered, histories, basis=whole, source_sha256=digest), ensure_ascii=False
                        )
                        + interface_repair.render(evidence)
                    )
                    feedback = behavioral_feedback
        prerequisite = deferred_prerequisite_row = None
        remaining = None
        transport_pending = not archival and (pending_key is not None or pending_recovery or pending_python is not None)
        construction_pending = transport_pending or construction and (
            "fixed_headers" in construction or construction.get("warrant", {}).get("type") in {
                receiver_operation_repair.TYPE, receiver_reasoning.TYPE,
            }
        )
        binding_move = None if ready or construction_pending or reasoning_open else checked_binding()
        while (not binding_move and not construction_pending and not semantic_done
               and semantic is not None and semantic_decision is not None) and (
            ready and not ordinary_instrument
            or not ready and semantic_decision["action"] in {"repair", "repair_prerequisite"}
        ):
            plan = semantic.plan(repair=not ready)
            if plan["selected"] is None and (not ready or "receiver_prerequisite" in plan):
                remaining = {"plan": plan, "question": semantic.advance("question", plan=plan),
                             "source_sha256": _hash(start), "behavior_basis": frozen}
                _save(selected.parent / "semantic_remaining.json", remaining)
                witness = remaining["question"]["evidence"].get("witness")
                if witness and "expected" in witness:
                    authored_prefix = (
                        wire_version == receiver_ast.CURRENT_VERSION and "semantic" in frame and not ready
                        and receiver_semantic.unobserved_prerequisite_terminal(plan)
                        and receiver_repair_move.prepare_checked(
                            start, shape, current_measurement, tried_scopes, histories=histories, basis=frozen,
                            measurement=whole, prerequisite=witness,
                        )
                    )
                    if authored_prefix:
                        construction = route(authored_prefix)
                    elif receiver_semantic.prerequisite_eligible(semantic_decision, candidate_observed=candidate_observed):
                        prerequisite = witness
                    else:
                        deferred_prerequisite_row = witness["row"]
                if ready:
                    return _failure(result, "interface:semantic_prerequisite_open", remaining["question"]["evidence"])
                break
            if stalled:
                stalled["semantic_next_move"] = {"plan": plan, "source_sha256": _hash(start), "behavior_basis": frozen}
                _save(Path(stalled["directory"]) / "decision.json", stalled)
            if reasoning_open is not None:
                reasoning_open["semantic_next_move"] = {
                    "plan": plan, "source_sha256": _hash(start), "behavior_basis": frozen,
                }
                _save(Path(reasoning_open["directory"]) / "decision.json", reasoning_open)
            checked = _semantic_question(
                folder, semantic, spec, shape, semantics, start, python, observer,
                passed, inventory, behavior_basis, semantic_observer, plan=plan,
                prior_projection=project(current_measurement, _hash(start), histories),
            )
            if checked["code"] == "interface:semantic_questions_done":
                semantic_done = True
                break
            if checked["code"] != "interface:semantic_question_checked":
                if synthesis_block is not None and checked["code"] == "interface:semantic_question_open":
                    return _failure(result, "interface:semantic_synthesis_open", synthesis_block)
                return _failure(result, checked["code"], checked.get("detail"))
            stalled = None  # New checked evidence changes the construction basis.
            reasoning_open = None
            semantics = checked["semantics"]
            histories = semantics["histories"]
            frozen = behavior_basis(histories)
            current_measurement = checked["measurement"]
            semantic_decision = checked["decision"]
            selected = checked["path"] / spec["path"]
            passed, ready = checked_disposition(current_measurement, _hash(start), histories)
            tried_scopes.clear()
            digest = _hash(start)
            whole = receiver_specification.measure(histories, current_measurement, source_sha256=digest)
            _save(selected.parent / "specification_complexity.json", whole)
            construction = None
            if not ready:
                evidence = interface_repair.assess(
                    selected, spec, shape, semantics, current_measurement, digest, focus=True, basis=whole
                )
                _save(selected.parent / "repair_guidance.json", evidence)
                behavioral_feedback = (
                    "The selected source must address the following checked semantic probe result.\n"
                    + json.dumps(public_feedback(current_measurement, histories, basis=whole, source_sha256=digest))
                    + interface_repair.render(evidence)
                )
                feedback = behavioral_feedback
        unavailable = _unavailable_public_observation(current_measurement)
        if unavailable is not None and not any(
            state_contract.observed_verdict(row) == "contradicted" for row in current_measurement["rows"]
        ):
            if completed_policy and opening_links is not None:
                digest = _hash(start)
                record_opening_checked(current_measurement, digest)
                result["receiver_partial_source"] = {"path": str(selected.resolve()), "source_sha256": digest,
                                                     "observations_passed": len(passed)}
            return _failure(result, "interface:coverage_unavailable", unavailable)
        if ready:
            break
        digest = _hash(start)
        if reasoning_open is not None:
            if remaining is not None:
                reasoning_open["semantic_remaining"] = remaining
            decision = reasoning_open["receiver_reasoning"]
            reasoning_open["next_action"] = "stop_for_reasoning_residual"
            _save(Path(reasoning_open["directory"]) / "decision.json", reasoning_open)
            return _failure(result, "interface:receiver_reasoning_open", {
                "last_baseline": str(selected), "source_sha256": digest, "behavior_basis": frozen,
                "remaining": decision["residuals"], "open_distinction": decision["open_distinction"],
            })
        if not construction_pending:
            binding_move = binding_move or checked_binding()
            if binding_move is not None:
                construction = binding_move
                if stalled:
                    _scoped_repair(stalled, construction, frozen, whole["basis_sha256"])
                    _save(Path(stalled["directory"]) / "decision.json", stalled)
                    stalled = None
                feedback = (
                    "Checked public observations on the retained source:\n"
                    + json.dumps(public_feedback(current_measurement, histories, basis=whole, source_sha256=digest),
                                 ensure_ascii=False)
                )
        shell_opening = empty_shell and not candidate_observed and selected.parent.name == "baseline" and not passed
        if (not transport_pending and construction is None and opening_links is not None and not shell_opening
                and opening_view is not None and (
                    completed_policy or candidate_observed or stalled or reviewed_opening is not None
                    or norms is not None and passed
                )):
            warrant = receiver_progress.reached(
                opening_links, current_measurement, digest, histories, result["observer_sha256"], frozen,
                opening_view["basis"], observer_basis=semantic_observer, tried=tried_scopes,
                public_plan=public_trial_plan, tried_public=tried_public,
            )
            if warrant is None and reviewed_links is not None and reviewed_links is not opening_links:
                warrant = receiver_progress.reached(
                    reviewed_links, current_measurement, digest, histories, result["observer_sha256"], frozen,
                    reviewed_view["basis"], observer_basis=semantic_observer, tried=tried_scopes,
                )
            if warrant and set(warrant["scope"]) <= signatures.keys():
                construction = route(receiver_repair_move.prepare_scope(
                    start, shape, warrant["scope"], use_declaration=True, warrant=warrant,
                ))
                if construction and stalled:
                    _scoped_repair(stalled, construction, frozen, whole["basis_sha256"])
                    _save(Path(stalled["directory"]) / "decision.json", stalled)
                    stalled = None
        if not transport_pending and construction is None and (stalled or prerequisite or coverage_checked and inquiry["checks"]):
            ranked = None
            if (prerequisite is None and seated is None and (semantic is None or ordinary_session)
                    and (coverage_checked or i <= wire_limit)):
                ranked = receiver_repair_move.prepare_ranked(
                    start, shape, current_measurement, prose=prose, histories=histories,
                    basis=frozen, measurement=whole, frame=frame, seen=seen,
                )
            if ranked is not None:
                patch, warrant = ranked["compiled_patch"], ranked["warrant"]
                source = patch["source"]
                candidate = _hash(source)
                seen.add(candidate)
                directory = folder / f"ranked_repair_{i:02d}"
                measured = _measure_with_context(
                    directory, spec, shape, semantics, source, python, observer,
                    semantic_context=semantic_context,
                )
                transition = interface_transition.compare(
                    current_measurement, measured, baseline=digest, candidate=candidate,
                    basis=frozen, candidate_basis=frozen, scope=patch["methods"],
                )
                keep = warrant["row"] in transition["gained"] and _keeps_obligations(measured, inventory, passed)
                progress = None
                if evidence_policy:
                    progress = receiver_progress.compare(
                        current_measurement, measured, transition, histories, result["observer_sha256"], policy=progress_policy,
                    )
                    keep = keep and progress["progress"] and progress["preserved"]
                candidate_decision = None
                if keep and semantic is not None:
                    candidate_decision = semantic.checked(measured, semantics, candidate, semantic_observer, frozen)
                    shared = (candidate_decision["epoch"] or {}).get("incumbent")
                    keep = (candidate_decision["code"] == "semantic_epoch:ready"
                            and shared is not None and shared["source"] == candidate)
                decision = {"action": "observe_compiled_rank_operand", "warrant": warrant,
                            "transition": transition, "selected": keep, "observed": measured["code"],
                            "directory": str(directory)}
                if candidate_decision is not None:
                    decision["semantic_decision"] = candidate_decision
                if progress is not None:
                    decision["receiver_progress"] = progress
                result.setdefault("compiled_repairs", []).append(decision)
                _save(directory / "decision.json", decision)
                if keep:
                    candidate_observed = True
                    prior_source = start
                    start, current_measurement, selected = source, measured, directory / spec["path"]
                    passed, ready = checked_disposition(measured, candidate, histories)
                    if candidate_decision is not None:
                        semantic_decision = candidate_decision
                    if stalled:
                        stalled.update(next_action="observe_compiled_rank_operand", compiled_repair=str(directory))
                        _save(Path(stalled["directory"]) / "decision.json", stalled)
                        stalled = None
                    whole = receiver_specification.measure(histories, measured, source_sha256=candidate)
                    _save(directory / "specification_complexity.json", whole)
                    if not ready:
                        evidence = interface_repair.assess(
                            selected, spec, shape, semantics, measured, candidate, focus=True,
                            prior_source=prior_source, basis=whole,
                        )
                        _save(directory / "repair_guidance.json", evidence)
                        behavioral_feedback = (
                            "The measured tie-operand candidate was retained.\n"
                            + json.dumps(public_feedback(measured, histories, basis=whole, source_sha256=candidate), ensure_ascii=False)
                            + interface_repair.render(evidence)
                        )
                        feedback = behavioral_feedback
                    continue
            construction = route(receiver_repair_move.prepare_checked(
                start, shape, current_measurement, tried_scopes, histories=histories, basis=frozen,
                measurement=whole, checks=inquiry["checks"] if coverage_checked else (),
                prerequisite=prerequisite,
                prior_scope=stalled.get("construction", {}).get("scope", ()) if stalled else (),
            ))
            if construction and stalled:
                _scoped_repair(stalled, construction, frozen, whole["basis_sha256"])
                feedback = behavioral_feedback
            if stalled:
                if remaining is not None:
                    stalled["semantic_remaining"] = remaining
                stalled["exhausted_construction"] = stalled.get("construction")
                if construction is None:
                    stalled["next_action"] = "stop_for_repair_stall"
                elif completed >= attempts or i > wire_limit:
                    stalled["next_action"] = "stop_for_repair_budget"
                    stalled["unissued_repair"] = stalled.pop("repair_move")
                _save(Path(stalled["directory"]) / "decision.json", stalled)
                if construction is None:
                    return _failure(result, "interface:repair_stalled", {
                        "last_baseline": str(selected), "source_sha256": digest, "behavior_basis": frozen,
                        "remaining": remaining["plan"]["residuals"] if remaining else [],
                    })
                stalled = None
        if completed >= attempts or i > wire_limit:
            break
        directory = folder / f"attempt_{i:02d}"
        directory.mkdir()
        if not transport_pending and construction is None and semantic_decision is not None:
            scope = receiver_semantic.repair_scope(
                semantic_decision, current_measurement, histories, shape["signatures"],
                candidate_observed=candidate_observed, deferred_prerequisite_row=deferred_prerequisite_row,
            )
            if scope and (digest, tuple(scope)) not in tried_scopes:
                construction = route(receiver_repair_move.prepare_scope(
                    start, shape, scope, use_declaration=True,
                    warrant={"type": "semantic_epoch", "behavior_basis": frozen,
                             "decision": semantic_decision["action"], "source_sha256": digest},
                ))
        if opening_cells and (
            construction is None or not set(construction.get("scope") or [construction.get("method")]) <= set(opening_cells)
        ):
            assert opening is not None
            construction = route(receiver_repair_move.prepare_scope(
                start, shape, opening_cells, use_declaration=True, warrant={
                    "type": "compiled_open_cells", "authority_sha256": opening["authority_sha256"],
                    "behavior_basis": frozen, "source_sha256": digest,
                },
            ))
            if construction is None:
                return _failure(result, "interface:compiled_scope_open", list(opening_cells))
        if (construction is None and wire_version >= receiver_ast.PYTHON_VERSION and evidence_policy
                and ordinary_opening and seated is None and opening_view is None and not active_bindings
                and not binding_trial and not (semantic_decision or {}).get("construction_requirement")
                and (reissue := _contrast_reissue(
                    folder, spec, shape, start, histories, current_measurement, result["observer_sha256"],
                    frozen, result["attempts"],
                )) is not None):
            construction, origin = reissue
            _scoped_repair(origin, construction, frozen, whole["basis_sha256"])
            _save(Path(origin["directory"]) / "decision.json", origin)
        if construction is None and pending_python is None and result["attempts"]:
            construction = native_trial()
        constraints = [item for item in learning.constraints(digest) if item.get("basis") == frozen]
        warrant = construction.get("warrant", {}) if construction else {}
        prior_refusals = [receipt for key, receipt in refused_fills.items() if key[:2] == (frozen, digest)]
        native_guidance = receiver_test_intake.guidance(test_intake, current_measurement) if test_intake is not None else None
        additional = writer_additional(
            warrant, constraints, prior_refusals, opening_view, reviewed_view, native_guidance, reasoning_policy,
        )
        entering = None
        writer_feedback = feedback
        preserve_measurement_gap = False
        if reasoning_policy == receiver_reasoning.POLICY:
            entering = writer_entering_directory(folder, selected, spec, digest, current_measurement, result["attempts"])
            guide = entering / "repair_guidance.json"
            previous_trial = writer_observed_trial(result["attempts"], digest, frozen)
            if previous_trial is not None:
                preserve_measurement_gap = (
                    _repair_action(previous_trial, False, completed_policy=True) == "inspect_missing_observation"
                    or any(point["before"] == "passed"
                           for point in previous_trial["transition"].get("unavailable", ()))
                )
                trial_dir = Path(previous_trial["directory"]) / "candidate"
                trial_guide = trial_dir / "repair_guidance.json"
                previous_trial = (
                    previous_trial, json.loads((trial_dir / "observations.json").read_text()),
                    json.loads(trial_guide.read_text()) if trial_guide.is_file() else None,
                )
            writer_feedback = writer_observation_feedback(
                semantics, current_measurement, digest, frozen, whole, run_root=folder.resolve(),
                guidance=json.loads(guide.read_text()) if guide.is_file() else None,
                rejected=previous_trial, warrant=warrant, preceding=(result["attempts"] or [None])[-1],
                repair_feedback=True,
            )
        base_messages = partial(
            _message,
            spec,
            shape,
            semantics,
            start,
            writer_feedback + _binding_feedback(active_bindings) + additional + _semantic_feedback(semantic_decision),
            archival=archival,
        )
        messages = base_messages if reasoning_policy == receiver_reasoning.POLICY else base_messages()
        retry = (pending_key, previous_limit, previous_telemetry)
        exclusions = receiver_reasoning.exclusions(
            propagated, digest, frozen, result["observer_sha256"], histories, shape, current_measurement,
        )
        recovery_context = {
            "source": digest,
            "authority": opening_view["basis"] if opening_view is not None else semantic.seated["basis"] if semantic else _hash(prose),
            "observer": _hash(json.dumps(result["observer_sha256"], sort_keys=True)),
            "history": frozen,
        }
        args = (model_key, profile, spec, shape, semantics, messages, current_measurement, digest, thinking)
        natural = (wire_version >= receiver_ast.PYTHON_VERSION and ordinary_opening and seated is None
                   and construction is None and pending_python is None and not completed
                   and len(result["attempts"]) == incomplete and not pending_recovery
                   and selected.parent.name == "baseline" and start == frame["starter"]
                   and not additional and not active_bindings and not exclusions
                   and interface_calls.ordinary_opening_epoch(semantic_decision, current_measurement, digest))
        focus = None
        if (wire_version >= receiver_ast.PYTHON_VERSION and evidence_policy and ordinary_opening and seated is None
                and pending_scope_body is None
                and not preserve_measurement_gap
                and construction is not None and pending_python is None and opening_view is None
                and test_intake is None and not constraints and not active_bindings and not binding_trial
                and all(row["code"] in {"construction:no_op", "construction:checked_rejected_ast"}
                        for row in prior_refusals)
                and not (semantic_decision or {}).get("construction_requirement")
                and (origin := _communication_origin(result["attempts"])) is not None):
            focus = receiver_communication.project(
                start, histories, current_measurement, result["observer_sha256"], frozen, construction, origin,
                rejected=_communication_trial(folder, spec, origin),
            )
        initial_args = args
        rendering = None
        if natural:
            natural_messages = natural_opening_messages(
                spec, shape, semantics, start, current_measurement, whole, evidence, run_root=folder.resolve(),
            )
            initial_args = (*args[:5], natural_messages, *args[6:])
            rendering = interface_calls.NATURAL_OPENING
        elif focus is not None:
            focus_base = partial(focused_repair_messages, spec, shape, semantics, start, focus)
            focus_messages = focus_base if reasoning_policy == receiver_reasoning.POLICY else focus_base()
            initial_args = (*args[:5], focus_messages, *args[6:])
            rendering = receiver_communication.CHECKED_REPAIR
        elif not archival and wire_version == receiver_ast.CURRENT_VERSION and construction is None and pending_python is None:
            rendering = interface_calls.PUBLIC_OPENING
        wire_plan, sizing, wire = _prepare_route(
            initial_args, frame, start, construction, recovery_context, whole, retry, archive_floors, retired, archival=archival,
            exclusions=exclusions, wire_version=wire_version, python_repair=pending_python, scope_body_retry=pending_scope_body,
            rendering=rendering,
        )
        if sizing["outcome"] == "decompose" and construction is None and pending_python is None:
            _save(directory / "decomposition.json", sizing)
            construction = route(interface_repair.next_construction(evidence, start, shape, tried_methods))
            if construction is not None:
                rendering = None
                if reasoning_policy == receiver_reasoning.POLICY:
                    warrant = construction.get("warrant", {})
                    additional = writer_additional(
                        warrant, constraints, prior_refusals, opening_view, reviewed_view, native_guidance, reasoning_policy,
                    )
                    base_messages = partial(
                        _message, spec, shape, semantics, start,
                        writer_feedback + _binding_feedback(active_bindings) + additional + _semantic_feedback(semantic_decision),
                    )
                    messages = base_messages
                    args = (*args[:5], messages, *args[6:])
                wire_plan, sizing, wire = _prepare_route(
                    args, frame, start, construction, recovery_context, whole, retry, archive_floors, retired, archival=archival,
                    exclusions=exclusions, wire_version=wire_version,
                )
        _save(directory / "budget.json", sizing)
        if wire is None:
            return _failure(result, sizing["code"], {"budget": str(directory / "budget.json"),
                                                    **(sizing.get("detail", {}) if isinstance(sizing.get("detail"), dict) else {})})
        if rendering is None and wire_version == receiver_ast.CURRENT_VERSION and wire_plan is not None:
            rendering = interface_calls.PUBLIC_WRITER
        warrant = construction.get("warrant", {}) if construction else {}
        api, endpoint, payload = wire
        _save(directory / "request.json", payload)
        entry: dict = {"number": i, "baseline": digest, "directory": str(directory.resolve()), "model": payload["model"]}
        used_key = _allowance_key(recovery_context, construction, wire_plan)
        if wire_plan is not None:
            issued_typed.add(used_key)
            entry["wire_construction"] = {
                k: wire_plan[k] for k in ("scope", "source_sha256", "behavior_basis", "headers", "site")
            }
            entry["wire_construction"]["form"] = sizing["write_budget"]["form"]
            entry["wire_construction"]["schema_sha256"] = receiver_ast.schema_sha256(wire_plan["schema"])
            if "layout_policy" in wire_plan:
                entry["wire_construction"]["layout_policy"] = wire_plan["layout_policy"]
            if rendering is not None:
                rendering_details = ({"diagnostics": receiver_communication.RUN_RELATIVE}
                                     if rendering == interface_calls.NATURAL_OPENING else
                                     {"focus": focus} if rendering == receiver_communication.CHECKED_REPAIR else {})
                if reasoning_policy == receiver_reasoning.POLICY:
                    assert entering is not None
                    rendering_details.update(
                        checked_realization=receiver_communication.CHECKED_REALIZATION,
                        complete_request=receiver_communication.COMPLETE_REQUEST,
                        repair_feedback=receiver_communication.REPAIR_FEEDBACK,
                        entering_source=entering.relative_to(folder).as_posix(),
                    )
                entry["wire_construction"]["rendering"] = {
                    "policy": rendering, **rendering_details,
                    "request_sha256": interface_calls.request_sha256(payload),
                }
            if pending_python is not None:
                entry["wire_construction"]["python_repair"] = pending_python
            if pending_scope_body is not None:
                entry["wire_construction"]["scope_body_retry"] = pending_scope_body
            if "fixed_module_import" in wire_plan:
                entry["wire_construction"]["fixed_module_import"] = wire_plan["fixed_module_import"]
            if wire_plan.get("required_bodies"):
                entry["wire_construction"]["required_bodies"] = wire_plan["required_bodies"]
            if exclusions:
                entry["wire_construction"]["exclusions"] = exclusions
            if native_guidance is not None:
                entry["wire_construction"]["test_intake_basis"] = test_intake["basis"]
            if warrant.get("type") == receiver_reasoning.TYPE:
                entry["wire_construction"]["reasoning_decision_sha256"] = warrant["decision_sha256"]
            if prior_refusals:
                entry["checked_refusals"] = prior_refusals[-3:]
            if binding_trial is not None:
                entry["behavioral_incumbent"] = _hash(binding_trial[0])
        if semantic_decision is not None:
            entry["semantic_request"] = _semantic_request(semantic_decision)
        if opening_view is not None:
            entry["opening_authority"] = (
                warrant["basis"] if warrant.get("type") == "checked_opening_relation" else opening_view["basis"]
            )
        if construction:
            scope = construction.get("scope") or [construction["method"]]
            entry["construction"] = {"scope": list(scope), "source_sha256": digest}
            if "method" in construction:
                entry["construction"]["method"] = construction["method"]
                tried_methods.add((digest, construction["method"]))
            if warrant.get("type") == "checked_binding_prerequisite":
                tried_bindings.add(interface_repair.binding_key(warrant))
            elif warrant.get("type") == receiver_operation_repair.TYPE:
                tried_operations.add(receiver_operation_repair.key(warrant))
            elif warrant.get("type") == receiver_reasoning.TYPE:
                issued_reasoning.add(receiver_reasoning.issued_key(warrant))
            elif "public_site" in warrant:
                tried_public.add(receiver_public_trial.issued_key(warrant))
            elif "fixed_headers" not in construction:
                tried_scopes.add((digest, tuple(scope)))
            if (wire_plan is not None and warrant) or warrant.get("type") in {"checked_receiver_relation", "checked_construction_form",
                                        "fixed_signature_cells", "checked_binding_prerequisite"}:
                entry["construction"]["warrant"] = warrant
        pending_recovery = False
        result["attempts"].append(entry)
        try:
            transport = chat if chat is not None else model.chat
            raw, telemetry = transport(endpoint, payload, sizing["timeout_seconds"], api)
        except (model.TransportError, TimeoutError, OSError) as exc:
            entry.update(
                code="interface:transport_unavailable",
                detail=str(exc),
                counters={"wire_attempts": i, "incomplete_replies": incomplete, "completed_replies": completed},
            )
            _save(directory / "decision.json", entry)
            return _failure(result, entry["code"], entry["detail"])
        (directory / "reply.txt").write_text(raw)
        entry["telemetry"] = telemetry
        used_limit = sizing["write_budget"]["num_predict"]
        repetition, repetition_basis = _repetition_evidence(raw, telemetry)
        length_stop = telemetry.get("done_reason") == "length"
        if repetition is not None and not (length_stop and used_key in length_relaxations):
            incomplete += 1
            disposition = {"previous_allowance": used_limit, "source": "receiver_output", "basis": repetition_basis}
            counters = {"wire_attempts": i, "incomplete_replies": incomplete, "completed_replies": completed}
            entry.update(
                code="interface:reply_repetition",
                detail=None,
                behavioral_observation=None,
                evidence=repetition,
                disposition=disposition,
                counters=counters,
            )
            previous_limit = previous_telemetry = None
            pending_key = None
            room = incomplete <= attempts and i < wire_limit
            fixed_retry = construction and (
                "fixed_headers" in construction or warrant.get("type") == receiver_reasoning.TYPE
            )
            if pending_python is not None:
                moved = None
            elif room and not candidate_observed and wire_plan is not None:
                identity = (_construction_wire(wire_plan), digest, frozen)
                if fixed_retry and wire_plan["site"] is not None and identity not in binding_transport_retries:
                    # A checked exact prerequisite keeps one transport recovery on its own wire.
                    binding_transport_retries.add(identity)
                    moved = construction
                else:
                    refusal = {"code": entry["code"], "source_sha256": digest, "behavior_basis": frozen,
                               "schema_sha256": entry["wire_construction"]["schema_sha256"], "evidence": repetition}
                    entry["construction_recovery"], moved = _pre_candidate_recovery(
                        frame, start, shape, current_measurement, construction, wire_plan, refusal,
                        recovery_context, recovery_wires, tried_scopes, exclusions, checked_binding(),
                    )
            else:
                moved = (
                    (construction if fixed_retry else
                     _after_repetition(start, shape, current_measurement, construction, tried_scopes, digest))
                    if room else None
                )
            if moved is None:
                entry["next_action"] = "stop_for_reply_repetition"
                why = "no_alternative_form" if room else "wire_budget"
                disposition["why"] = why
                _save(directory / "decision.json", entry)
                return _failure(
                    result, "interface:reply_repetition_exhausted",
                    {"incumbent": digest, "observations_passed": len(passed), **counters, "why": why},
                )
            construction = route(moved)
            entry["next_action"] = "reissue_scoped_after_repetition"
            entry["repetition_reissue"] = {
                "scope": list(moved["scope"]),
                "cause": "interface:reply_repetition",
                "source_sha256": digest,
                "behavior_basis": frozen,
                "warrant": moved["warrant"],
            }
            feedback = behavioral_feedback + "\nThe previous output repeated before completion. Fill only the scoped cells."
            _save(directory / "decision.json", entry)
            continue
        previous_limit = previous_telemetry = None
        pending_key = None
        if archival and (length_stop or used_key in archive_floors):
            archive_floors[used_key] = max(archive_floors.get(used_key, 0), used_limit)
        if length_stop:
            incomplete += 1
            cause, tokens = budget.length_retry_cause(used_limit, telemetry)
            entry.update(
                code="interface:reply_incomplete",
                detail=None,
                behavioral_observation=None,
                disposition={"previous_allowance": used_limit, "retry_cause": cause, "output_tokens": tokens},
                counters={
                    "wire_attempts": i,
                    "incomplete_replies": incomplete,
                    "completed_replies": completed,
                },
            )
            room = incomplete <= attempts and i < wire_limit
            if wire_plan is not None:
                bound = sizing["write_budget"]["length_relaxation"]
                input_digest = _hash(json.dumps([payload["messages"], wire_plan["schema"]], ensure_ascii=True))
                prior = length_relaxations.get(used_key)
                length_evidence: dict = {**bound, "wire_sha256": used_key[1], "basis": recovery_context,
                                         "input_sha256": input_digest, "attempt": i, "used_allowance": used_limit}
                entry["disposition"]["length_relaxation"] = length_evidence
                if prior is None and room and bound["maximum"] > used_limit:
                    length_evidence["decision"] = "authorize_once"
                    length_relaxations[used_key] = length_evidence
                else:
                    decision = "relaxation_spent" if prior is not None else "wire_budget" if not room else "context_room"
                    length_evidence["decision"] = decision
                    progress = None
                    if prior is not None:
                        length_evidence["prior"] = prior
                        if prior["input_sha256"] == input_digest:
                            prior_reply = folder / f"attempt_{prior['attempt']:02d}" / "reply.txt"
                            locate = receiver_python.body_prefix if receiver_ast.python_surface(wire_plan) else receiver_output.body_prefix
                            prefix = receiver_output.compare_prefix(
                                prior_reply.read_bytes(), raw.encode(), wire_plan["scope"], locate=locate,
                            )
                            if prefix is not None:
                                length_evidence["prefix"] = prefix
                                progress = prefix.get("body_progress")
                    if repetition is not None:
                        length_evidence["repetition"] = repetition
                    refusal = {"code": "interface:reply_incomplete_exhausted", "source_sha256": digest,
                               "behavior_basis": frozen, "scope": wire_plan["scope"],
                               "schema_sha256": entry["wire_construction"]["schema_sha256"],
                               "standing": "checked_construction_only", "attempt": i, "evidence": length_evidence}
                    if progress is not None:
                        refusal["site"] = {"kind": "open_body", "method": progress["open_body"],
                                            "prefix_sha256": prefix["prefix_sha256"]}
                    entry["construction_refusal"] = refusal
                    retired[used_key] = {"wire_sha256": used_key[1], "attempt": i, "why": decision}
                    if room and pending_python is None:
                        def preflight(move, plan, args=args, whole=whole):
                            check, _ = interface_calls.prepare(
                                *args, whole=whole, wire_plan=plan, construction=move,
                                previous_limit=None, previous_telemetry=None,
                            )
                            return check["outcome"] == "ready"

                        entry["construction_recovery"], narrower = _pre_candidate_recovery(
                            frame, start, shape, current_measurement, construction, wire_plan, refusal,
                            recovery_context, recovery_wires, tried_scopes, exclusions, checked_binding(),
                            preflight=preflight, observed_wires=(identity for basis, identity in issued_typed if basis == used_key[0]),
                        )
                        if narrower is not None:
                            construction = route(narrower)
                            pending_recovery = True
                            feedback = behavioral_feedback + (
                                "\nThe previous reply ended before a complete typed fill. Use only the scoped cells."
                            )
                            site = narrower["warrant"].get("site") or {}
                            if site.get("kind") == "open_body":
                                feedback += f" Both replies stopped inside the {site['method']} body. Fill that body from the retained source."
                            entry["next_action"] = "reissue_narrower_after_length"
                            _save(directory / "decision.json", entry)
                            continue
                        retired[used_key]["blocker"] = entry["construction_recovery"].get("blocker")
                    if pending_python is not None:
                        retired[used_key]["blocker"] = "no_distinct_admissible_wire"
                    room = False
            if not room:
                entry["next_action"] = "stop_for_reply_incomplete"
                _save(directory / "decision.json", entry)
                return _failure(
                    result, "interface:reply_incomplete_exhausted",
                    {"wire_attempts": i, "incomplete_replies": incomplete, "completed_replies": completed,
                     "retry_cause": cause, "previous_allowance": used_limit, **retired.get(used_key, {})},
                )
            previous_limit = used_limit
            previous_telemetry = telemetry
            pending_key = used_key
            entry["next_action"] = "reissue_incomplete_reply"
            _save(directory / "decision.json", entry)
            continue
        completed += 1
        pending_python = None
        pending_scope_body = None
        entry["counters"] = {
            "wire_attempts": i,
            "incomplete_replies": incomplete,
            "completed_replies": completed,
        }
        patch = (interface_calls.decode_archive(frame, start, raw, construction, basis=frozen) if archival else
                 interface_calls.decode(frame, start, raw, wire_plan, basis=frozen))
        if enabled and wire_plan is not None and patch["code"] == "construction:statement_role":
            recovered = receiver_ast.recover_inline(frame, start, raw, wire_plan, basis=frozen, refusal=patch)
            if recovered is not None:
                patch, normalized, entry["inline_normalization"] = recovered
                (directory / "normalized_reply.json").write_text(normalized)
        if (result.get("receiver_scope_projection") == receiver_ast.SCOPE_PROJECTION and wire_plan is not None
                and patch["code"] == "construction:scope"
                and (isolated := receiver_ast.project_scope(frame, start, raw, wire_plan, patch)) is not None):
            patch, projected, entry["scope_projection"] = isolated
            (directory / "scope_projection.py").write_text(projected)
        if wire_plan is not None and patch["outcome"] != "written":
            schema_digest = receiver_ast.schema_sha256(wire_plan["schema"])
            refusal = {k: v for k, v in patch.items() if k not in {"outcome", "source"}}
            refusal.update(behavior_basis=frozen, source_sha256=digest, scope=wire_plan["scope"],
                           slot=wire_plan["site"], schema_sha256=schema_digest,
                           standing="checked_construction_only", attempt=i)
            key = (frozen, digest, tuple(wire_plan["scope"]), bool(construction),
                   json.dumps(wire_plan["site"], sort_keys=True), schema_digest,
                   patch.get("proposal_sha256"), patch["code"])
            exact_repeat = patch["code"] == "construction:checked_rejected_ast"
            if exact_repeat:
                key = (frozen, digest, patch["code"], patch["proposal_sha256"])
            previous = refused_fills.get(key)
            if previous is not None:
                refusal["prior_attempt"] = previous["attempt"]
            refused_fills[key] = refusal
            entry.update(code=patch["code"], detail=patch.get("detail"), construction_refusal=refusal,
                         behavioral_observation=None, next_action="revise_typed_fill")
            room = completed < attempts and i < wire_limit
            module_refusal = (
                receiver_repair_move.construction_refusal(
                    {**patch, "proposal_methods": wire_plan["scope"]}, start, frozen, construction,
                )
                if room and wire_version >= receiver_ast.LEAF_VERSION and wire_plan["site"] is None
                and not wire_plan["required_bodies"] and patch["code"] in {"construction:declaration", "interface:body_ast"}
                else None
            )
            module_move = None
            if module_refusal is not None:
                module_move = (
                    interface_repair.fixed_import_construction(frame, start, construction, module_refusal)
                    if wire_plan.get("fixed_module_import") else
                    receiver_repair_move.prepare_module_import(start, shape, frame, module_refusal, basis=frozen)
                )
            if room and module_move is None:
                pending_python = receiver_ast.python_repair(frame, start, raw, wire_plan, patch, i)
                if (pending_python is None and result.get("receiver_scope_projection") == receiver_ast.SCOPE_PROJECTION
                        and (retry_body := receiver_ast.scope_body_retry(wire_plan, patch, i)) is not None
                        and receiver_ast.scoped_body_plan(start, shape["class_name"], wire_plan, retry_body) is not None):
                    pending_scope_body = retry_body
            if module_move is not None:
                construction = route(module_move)
                entry.update(next_action="construct_module_binding", construction_move=construction["warrant"],
                             binding_refusal=module_refusal)
            elif pending_python is not None:
                entry.update(next_action="revise_unresolved_python_methods", python_repair=pending_python)
            elif pending_scope_body is not None:
                entry["next_action"] = "construct_scoped_body_after_refusal"
                pending_recovery = True
            elif room and exact_repeat and warrant.get("type") == receiver_reasoning.TYPE:
                alternative, construction = receiver_reasoning.next_move(warrant, start, shape, issued_reasoning)
                entry["reasoning_retry"] = alternative
                if construction is not None:
                    _scoped_repair(entry, construction, frozen, whole["basis_sha256"])
                elif any(proof["kind"] == "state_collision" for proof in warrant["issued_findings"]):
                    entry["receiver_reasoning"] = alternative
                    reasoning_open = entry
                    entry["next_action"] = "check_remaining_reasoning"
                else:
                    entry["next_action"] = "reissue_broad_with_checked_exclusions"
            elif room and exact_repeat and previous is None:
                rejected = _measured_mixed_rejection(result["attempts"][:-1], exclusions, refusal, spec["path"])
                move = None
                if rejected is not None:
                    origin, rejected_source, rejected_measurement = rejected
                    move = route(receiver_repair_move.prepare_rejected(
                        start, shape, current_measurement, tried_scopes, histories=histories, basis=frozen,
                        transition=origin["transition"], candidate_source=rejected_source,
                        candidate_measurement=rejected_measurement,
                    ))
                if move is not None:
                    construction = move
                    scope_feedback = _scoped_repair(
                        entry, construction, frozen, whole["basis_sha256"], rejected_attempt=origin["number"],
                        rejected_source=origin["candidate"],
                    )
                    contrast = construction["warrant"].get("state_contrast")
                    feedback = _contrast_feedback(contrast) if contrast else behavioral_feedback + scope_feedback
                else:
                    entry["next_action"] = "revise_without_checked_rejected_ast"
            elif (room and not previous and warrant.get("type") == receiver_reasoning.TYPE):
                entry["next_action"] = "reissue_checked_required_bodies"
            elif room and previous and not candidate_observed:
                entry["construction_recovery"], construction = _pre_candidate_recovery(
                    frame, start, shape, current_measurement, construction, wire_plan, refusal,
                    recovery_context, recovery_wires, tried_scopes, exclusions, checked_binding(),
                )
                if construction is None:
                    entry["next_action"] = "stop_for_construction_refusal"
                    _save(directory / "decision.json", entry)
                    return _failure(result, "interface:construction_refusal_exhausted", {
                        "refusal": refusal, "reason": entry["construction_recovery"].get("blocker", "no_admitted_alternative"),
                    })
                _scoped_repair(entry, construction, frozen, whole["basis_sha256"])
            elif (room and warrant.get("type") != receiver_reasoning.TYPE
                  and (previous or patch["code"] == "construction:no_op") and wire_plan["site"] is None):
                # A no-op does not earn a measurement. Reuse the already checked
                # incumbent to choose another experiment (including compiled rank).
                if construction is None:
                    construction = route(receiver_repair_move.prepare(
                        start, shape, current_measurement, tried_scopes,
                    )) or native_trial()
                    if construction:
                        _scoped_repair(entry, construction, frozen, whole["basis_sha256"])
                else:
                    construction = None
                if construction is None:
                    entry["next_action"] = "check_remaining_repair"
                    stalled = entry
            elif previous or not room:
                entry["next_action"] = "stop_for_construction_refusal"
                _save(directory / "decision.json", entry)
                return _failure(result, "interface:construction_refusal_exhausted", {
                    "refusal": refusal, "reason": "repeated_fill" if previous else "reply_budget",
                })
            _save(directory / "decision.json", entry)
            continue
        if patch["outcome"] != "written":
            entry.update(code=patch["code"], detail=patch.get("detail"))
            if "reason" in patch:
                entry["reason"] = patch["reason"]
            feedback = (
                behavioral_feedback + f"\nThe latest reply could not fill the methods: {patch}. "
                "That reply produced no new behavioral observation. Edit the supplied baseline."
            )
            if correction := writer_import_feedback(patch):
                feedback += "\n" + correction
            room = completed < attempts and i < wire_limit
            if patch["code"] == "interface:signature_change":
                moved = interface_repair.signature_construction(frame, start, shape, patch, frozen) if room else None
                entry.update(behavioral_observation=None, signature_refusal={
                    "source_sha256": digest, "basis": frozen, "method": patch.get("method"),
                    "expected": patch.get("detail"), "offered": patch.get("offered"),
                })
                if moved is None:
                    entry["next_action"] = "stop_for_construction_refusal"
                    _save(directory / "decision.json", entry)
                    return _failure(result, "interface:construction_refusal_exhausted", {
                        "refusal": entry["signature_refusal"], "reason": "no_admitted_alternative" if room else "reply_budget",
                    })
                construction = moved
                entry.update(next_action="construct_fixed_signatures", construction_move=moved["warrant"])
                _save(directory / "decision.json", entry)
                continue
            refused = receiver_repair_move.construction_refusal(patch, start, frozen, construction)
            if construction and "fixed_headers" in construction:
                entry.update(behavioral_observation=None, next_action="reissue_fixed_cells")
                if refused is not None:
                    entry["construction_refusal"] = refused
                    moved = (interface_repair.fixed_import_construction(frame, start, construction, refused)
                             if room and warrant["type"] != "checked_binding_prerequisite" else None)
                    if moved is not None:
                        construction = moved
                        entry.update(next_action="construct_module_binding", construction_move=moved["warrant"])
                    else:
                        feedback += "\nUse a legal body without that declaration. Module imports belong in the imports cell."
                if not room:
                    entry["next_action"] = "stop_for_construction_refusal"
                _save(directory / "decision.json", entry)
                if not room:
                    return _failure(result, "interface:construction_refusal_exhausted", {
                        "refusal": refused or patch, "reason": "reply_budget",
                    })
                continue
            if refused is not None:
                entry.update(construction_refusal=refused, behavioral_observation=None)
                previous = next((item["number"] for item in reversed(result["attempts"][:-1])
                                 if receiver_repair_move.same_construction_refusal(item.get("construction_refusal"), refused)), None)
                room = completed < attempts and i < wire_limit
                if previous is not None or refused["form"] == "fixed_module_import":
                    construction = (receiver_repair_move.prepare_module_import(start, shape, frame, refused, basis=frozen)
                                    if room else None)
                    entry["construction_refusal"]["prior_attempt"] = previous
                    if construction is None:
                        entry["next_action"] = "stop_for_construction_refusal"
                        _save(directory / "decision.json", entry)
                        return _failure(result, "interface:construction_refusal_exhausted", {
                            "refusal": refused, "reason": "no_admitted_alternative" if room else "reply_budget",
                        })
                    entry["next_action"] = "construct_module_binding"
                    entry["construction_move"] = construction["warrant"]
                else:
                    feedback += (
                        "\nThe statement is not admitted inside a method. Use a legal body without it, "
                        "or, if admitted by the module import policy, declare it at module scope, outside the def."
                    )
                    if construction is not None and patch["code"] == "construction:declaration":
                        entry["reissue_scoped_cell"] = patch
                        entry["next_action"] = "reissue_scoped_cell"
                    else:
                        entry["next_action"] = "correct_statement_placement"
                _save(directory / "decision.json", entry)
                continue
            if construction is None:
                construction = receiver_repair_move.prepare_patch_reissue(start, shape, patch["code"])
                if construction:
                    entry["next_action"] = "construct_patch_reissue"
                    entry["patch_reissue"] = {
                        "scope": construction["scope"],
                        "warrant": construction["warrant"],
                        "source_sha256": digest,
                        "basis": frozen,
                    }
            elif patch["code"] in {"construction:declaration", "construction:signature", "construction:wrapper"}:
                entry["reissue_scoped_cell"] = patch
                entry["next_action"] = "reissue_scoped_cell"
            elif construction.get("warrant", {}).get("basis", {}).get("type") != "patch_form_only":
                construction = None
        else:
            source = patch["source"]
            digest = _hash(source)
            entry.update(candidate=digest, methods=patch["methods"], repeated=digest in seen)
            seen.add(digest)
            candidate_dir = directory / "candidate"
            measured = _measure_with_context(
                candidate_dir, spec, shape, semantics, source, python, observer,
                semantic_context=semantic_context,
            )
            candidate_bindings = _binding_contradictions(
                candidate_dir, measured, semantics, digest, frozen
            )
            if candidate_bindings:
                entry["binding_contradictions"] = candidate_bindings
            new, candidate_ready = checked_disposition(measured, digest, histories)
            decision = measured["code"]
            candidate_basis = receiver_specification.measure(histories, measured, source_sha256=digest)
            witness = public_feedback(measured, histories, basis=candidate_basis, source_sha256=digest)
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
            prior_measurement, prior_path = current_measurement, selected
            keep = _keeps_obligations(measured, inventory, passed)
            typed_binding = not archival and warrant.get("type") == "checked_binding_prerequisite"
            if typed_binding and not new - passed:
                keep = False
            transition = interface_transition.compare(
                current_measurement, measured, baseline=entry["baseline"], candidate=digest,
                basis=frozen, candidate_basis=frozen, scope=patch["methods"],
            )
            entry["transition"] = transition
            progress = None
            held_for_progress = False
            unmet_controls = set()
            if evidence_policy:
                progress = receiver_progress.compare(
                    current_measurement, measured, transition, histories, result["observer_sha256"], policy=progress_policy,
                )
                entry["receiver_progress"] = progress
                if completed_policy and opening_cells:
                    _, unmet_controls = _compiled_controls(measured, histories, opening)
                    entry["compiled_controls_unmet"] = sorted(unmet_controls)
                held_for_progress = keep and (bool(unmet_controls) or not (
                    progress["progress"] and progress["preserved"]
                ))
                keep = keep and not held_for_progress
            semantic_candidate = None
            if semantic is not None and decision == "interface:observed" and (not typed_binding or keep):
                session = deepcopy(semantic) if held_for_progress else semantic
                semantic_candidate = session.checked(
                    measured, semantics, digest, semantic_observer, frozen
                )
                entry["semantic_trial" if held_for_progress else "semantic_decision"] = semantic_candidate
                shared = (semantic_candidate["epoch"] or {}).get("incumbent")
                if semantic_candidate["code"] != "semantic_epoch:ready" or shared is None or shared["source"] != digest:
                    keep = False
                elif not keep and not held_for_progress and digest != entry["baseline"]:
                    _save(directory / "decision.json", entry)
                    return _failure(
                        result, "interface:semantic_selection_disagreement",
                        "The shared candidate did not preserve the checked receiver obligations.",
                    )
            entry.update(code=decision, selected=keep, gained=sorted(new - passed), lost=sorted(passed - new))
            followup = None
            if warrant.get("type") == "checked_binding_prerequisite" and decision == "interface:observed":
                followup = interface_repair.binding_check(
                    warrant, measured, digest, histories, frozen, result["observer_sha256"],
                )
                if followup is not None:
                    entry["binding_followup"] = followup
            if typed_binding and not keep:
                candidate_path = candidate_dir / spec["path"]
                if (followup and followup.get("undefined_load") and new == passed
                        and (progress is None or progress["preserved"])
                        and _keeps_obligations(measured, inventory, passed) and completed < attempts and i < wire_limit):
                    next_evidence = interface_repair.assess(
                        candidate_path, spec, shape, semantics, measured, digest, focus=True, basis=candidate_basis,
                    )
                    _save(candidate_dir / "repair_guidance.json", next_evidence)
                    move = interface_repair.binding_prerequisite(
                        next_evidence, source, candidate_path, spec, shape, measured, histories, frozen,
                        result["observer_sha256"], tried_bindings, row_id=warrant["row"],
                    )
                    binding_edit = patch.get("binding_edit")
                    if interface_repair.binding_progress(warrant, followup, move, start, source, edit=binding_edit):
                        if binding_trial is None:
                            binding_trial = (start, current_measurement, whole, evidence)
                        proof = {"standing": "checked_trial_only", "behavioral_incumbent": _hash(binding_trial[0]),
                                 "before": entry["baseline"], "after": digest, "behavior_basis": frozen,
                                 "old_slot": warrant["slot"], "next_slot": move["warrant"]["slot"],
                                 "protected": sorted(passed), "observation_sha256": move["warrant"]["observation_sha256"]}
                        if binding_edit is not None:
                            proof["binding_edit"] = binding_edit
                        entry.update(next_action="continue_binding_trial", prerequisite_trial=proof)
                        move["warrant"]["trial"] = proof
                        construction = route(move)
                        start, current_measurement, whole, evidence = source, measured, candidate_basis, next_evidence
                        feedback = ("Trial source, not behavioral incumbent. Fresh check of the lookup and its public effect:\n"
                                    + json.dumps(followup, ensure_ascii=False))
                        _save(directory / "decision.json", entry)
                        continue
                trial_base = start
                if binding_trial is not None:
                    start, current_measurement, whole, evidence = binding_trial
                    entry["discarded_binding_trial"] = {"behavioral_incumbent": _hash(start), "last_trial": entry["baseline"]}
                    binding_trial = None
                if (followup and followup["execution"] == "different_exception"
                        and _keeps_obligations(measured, inventory, passed) and completed < attempts and i < wire_limit):
                    move = receiver_operation_repair.prepare(
                        frame, shape, start, trial_base, source, measured, warrant, histories, frozen,
                        result["observer_sha256"], candidate_path, tried_operations,
                    )
                    if move is not None:
                        construction = route(move)
                        _scoped_repair(entry, construction, frozen, whole["basis_sha256"])
                        feedback = behavioral_feedback
                        _save(directory / "decision.json", entry)
                        continue
            elif typed_binding and keep:
                binding_trial = None
            if not keep and not typed_binding and decision == "interface:observed":
                phase = phase_trial(i, source, measured, candidate_dir / spec["path"], after_attempt=True)
                if phase is not None:
                    adopt_phase(phase)
                    entry["next_action"] = "checked_return_phase_successor"
                    _save(directory / "decision.json", entry)
                    construction = None
                    continue
            probe_selection = None
            probe_bindings = []
            if progress is not None and progress["policy"] == receiver_progress.CURRENT:
                mixed_progress = progress["progress"] and receiver_progress.checked_loss(progress)
                investigate_mixed = mixed_progress
            else:
                mixed_progress = bool(progress and progress["progress"] and progress.get("runnable_boundary_losses"))
                investigate_mixed = transition["code"] == "interface:probe_mixed" or mixed_progress
            if not keep and not typed_binding and investigate_mixed:
                measure_probe = partial(
                    _measure_probe,
                    directory,
                    spec,
                    shape,
                    semantics,
                    python,
                    observer,
                    behavior_basis=frozen,
                    semantic_context=semantic_context,
                    binding_contradictions=probe_bindings
                    if binding_basis is not None
                    else None,
                )
                experiment, probe_selection = interface_transition.investigate(
                    start, source, transition, frame=frame, class_name=shape["class_name"],
                    before=current_measurement, learning=learning, measure=measure_probe,
                    eligible=partial(_keeps_obligations, inventory=inventory, passed=passed),
                    progress=partial(
                        _compare_progress, current_measurement, histories, result["observer_sha256"], policy=progress_policy,
                    ) if progress is not None else None,
                    mixed_progress=mixed_progress,
                )
                if probe_bindings:
                    experiment["binding_contradictions"] = probe_bindings
                entry["experiment"] = experiment
            if keep:
                candidate_observed = True
                passed, ready, start, selected = (
                    new,
                    candidate_ready,
                    source,
                    candidate_dir / spec["path"],
                )
                current_measurement = measured
                if semantic_candidate is not None:
                    semantic_decision = semantic_candidate
                active_bindings = candidate_bindings
                whole = candidate_basis
                _save(selected.parent / "specification_complexity.json", whole)
            pending = (bool(inquiry["checks"]) and not coverage_checked) or (
                not ordinary_instrument and not semantic_done
            ) or coverage_block is not None
            entry["next_action"] = _repair_action(entry, ready, pending, completed_policy=completed_policy)
            if keep and progress is not None and progress.get("constructor_progress") and not ready:
                entry["next_action"] = "retain_progress"
            elif held_for_progress and progress is not None:
                entry["next_action"] = (
                    "inspect_missing_observation" if not progress["preserved"] else "reconsider_transition"
                )
            if probe_selection is not None and semantic is not None:
                probed_source, probed_measurement, _ = probe_selection
                probed_digest = _hash(probed_source)
                probe_decision = semantic.checked(
                    probed_measurement, semantics, probed_digest, semantic_observer, frozen
                )
                entry["semantic_selected_subpatch"] = probe_decision
                shared = (probe_decision["epoch"] or {}).get("incumbent")
                if shared is None or shared["source"] != probed_digest:
                    if evidence_policy:
                        experiment["probes"][-1]["code"] = "interface:probe_unresolved"
                        for key in ("selected", "selected_path"):
                            del experiment[key]
                        experiment.update(code="interface:probe_no_answer", next_action="continue_repair")
                    probe_selection = None
                else:
                    semantic_decision = probe_decision
            if probe_selection is not None:
                candidate_observed = True
                start, current_measurement, selected = probe_selection
                passed, ready = checked_disposition(current_measurement, _hash(start), histories)
                if ready:
                    entry["next_action"] = "check_open_coverage" if pending else "deliver"
                else:
                    entry["next_action"] = "retain_progress"
                probe_digest = _hash(start)
                active_bindings = [
                    point
                    for point in probe_bindings
                    if point["source_sha256"] == probe_digest
                ]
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
                    + json.dumps(public_feedback(current_measurement, histories, basis=whole, source_sha256=probe_digest), ensure_ascii=False)
                    + interface_repair.render(evidence)
                )
                feedback, construction = behavioral_feedback, None
                if not archival:
                    historical, reasoning, move = _proper_subpatch_reasoning(
                        (prior_source, prior_measurement, prior_path),
                        (source, measured, candidate_dir / spec["path"], transition), probe_selection,
                        shape=shape, histories=histories, basis=frozen, observer=result["observer_sha256"],
                        issued=issued_reasoning, previous=propagated, experiment=entry["experiment"],
                        incoming=warrant, policy=reasoning_policy,
                    )
                    if historical is not None and "propagation" in reasoning:
                        entry["rejected_candidate_reasoning"] = historical
                        entry["receiver_reasoning"] = reasoning
                        propagated = reasoning["propagation"]
                        if not ready and move is not None and completed < attempts and i < wire_limit:
                            construction = move
                            _scoped_repair(entry, construction, frozen, whole["basis_sha256"])
                        elif not ready and move is None and reasoning["findings"]:
                            reasoning_open = entry
                            entry["next_action"] = "check_remaining_reasoning"
                _save(directory / "decision.json", entry)
                continue
            if decision in {"interface:observer_unavailable", "interface:observation_error"}:
                _save(directory / "decision.json", entry)
                return _failure(result, decision, measured.get("detail"))
            if not archival and not ready and not typed_binding and decision == "interface:observed":
                reasoning, move = receiver_reasoning.plan(
                    prior_source, source, prior_measurement, measured, transition,
                    shape=shape, histories=histories, basis=frozen, observer=result["observer_sha256"],
                    incumbent_path=prior_path, candidate_path=candidate_dir / spec["path"], issued=issued_reasoning,
                    adopted=keep, previous=propagated, incoming=warrant, policy=reasoning_policy,
                )
                entry["receiver_reasoning"] = reasoning
                propagated = reasoning.get("propagation", propagated)
                reopen_frame = (
                    wire_version == receiver_ast.CURRENT_VERSION and "semantic" in frame
                    and warrant.get("blocked_question_prerequisite") is not None
                    and not keep and transition["code"] == "interface:probe_no_change"
                    and bool(reasoning.get("findings"))
                    and all(finding["kind"] == "missing_receiver_member" for finding in reasoning["findings"])
                )
                if move is None and reasoning.get("findings") and not reopen_frame:
                    entry["next_action"] = "check_remaining_reasoning"
                    construction = None
                    reasoning_open = entry
                    if reasoning["propagation"]["intent_conflicts"]:
                        entry["next_action"] = "stop_for_reasoning_residual"
                        _save(directory / "decision.json", entry)
                        return _failure(result, "interface:receiver_reasoning_open", {
                            "last_baseline": str(selected), "source_sha256": _hash(start),
                            "behavior_basis": frozen, "remaining": reasoning["residuals"],
                            "open_distinction": reasoning["open_distinction"],
                        })
                    _save(directory / "decision.json", entry)
                    continue
                if move is not None and not reopen_frame and completed < attempts and i < wire_limit:
                    construction = move
                    _scoped_repair(entry, construction, frozen, whole["basis_sha256"])
                    behavioral_feedback = (
                        "Checked results on the selected source:\n"
                        + json.dumps(public_feedback(current_measurement, histories, basis=whole,
                                               source_sha256=_hash(start)), ensure_ascii=False)
                    )
                    feedback = behavioral_feedback
                    _save(directory / "decision.json", entry)
                    continue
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
                + ("" if keep else _binding_feedback(candidate_bindings, current=False))
                + ("" if keep else _semantic_feedback(semantic_candidate))
            )
            if held_for_progress:
                reason = (
                    "The candidate did not preserve the compiler-enrolled controls.\n"
                    + json.dumps([row for row in measured["rows"] if row["id"] in unmet_controls], ensure_ascii=False)
                    + "\n" if unmet_controls else "The candidate did not establish selection progress.\n"
                )
                behavioral_feedback = (
                    "The retained source is still the subject of the next repair. "
                    + reason
                    + json.dumps(public_feedback(current_measurement, histories, basis=whole,
                                           source_sha256=_hash(start)), ensure_ascii=False)
                    + interface_repair.render(evidence)
                )
            if followup is not None:
                behavioral_feedback += "\nFresh check of the same lookup prerequisite and its public effect:\n" + json.dumps(
                    followup, ensure_ascii=False
                )
            feedback = behavioral_feedback
            was_construction = bool(entry.get("construction"))
            construction = None
            if not ready:
                candidate_path = directory / "candidate" / spec["path"]
                candidate_evidence = interface_repair.assess(
                    candidate_path, spec, shape, semantics, measured, digest, focus=decision == "interface:observed",
                    prior_source=prior_source, basis=candidate_basis,
                )
                _save(candidate_path.parent / "repair_guidance.json", candidate_evidence)
                if not held_for_progress:
                    behavioral_feedback += interface_repair.render(candidate_evidence)
                feedback = behavioral_feedback
                if keep:
                    evidence = candidate_evidence
                    repeated_contradiction = (
                        digest == entry["baseline"]
                        and transition["code"] == "interface:probe_no_change"
                        and any(r.get("status") == "contradicted" for r in current_measurement["rows"])
                    )
                    if repeated_contradiction:
                        construction = route(receiver_repair_move.prepare(start, shape, measured, tried_scopes))
                        if construction:
                            behavioral_feedback += _scoped_repair(entry, construction, frozen, whole["basis_sha256"])
                            feedback = behavioral_feedback
                        elif was_construction:
                            # Only this source/form is exhausted. Revisit remaining
                            # semantic actions before deciding whether to hand back.
                            entry["next_action"] = "check_remaining_repair"
                            stalled = entry
                        else:
                            construction = route(interface_repair.next_construction(evidence, start, shape, tried_methods))
                    elif not entry["gained"]:
                        construction = route(interface_repair.next_construction(evidence, start, shape, tried_methods))
                else:
                    if held_for_progress:
                        construction = route(receiver_repair_move.prepare(start, shape, current_measurement, tried_scopes))
                        if construction:
                            behavioral_feedback += _scoped_repair(entry, construction, frozen, whole["basis_sha256"])
                            feedback = behavioral_feedback
                        else:
                            construction = route(interface_repair.next_construction(evidence, start, shape, tried_methods))
                    elif (ordinary_session and transition["code"] == "interface:probe_no_change"
                            and _keeps_obligations(measured, inventory, passed)):
                        # The epoch kept the original source. Keep legacy
                        # construction guidance on that source, not on the draft.
                        construction = route(interface_repair.next_construction(evidence, start, shape, tried_methods))
                    rejected_attempt = _repeated_rejection(entry, result["attempts"][:-1])
                    if construction is None and rejected_attempt is not None:
                        construction = route(receiver_repair_move.prepare_rejected(
                            start, shape, current_measurement, tried_scopes,
                            histories=histories, basis=frozen, transition=transition,
                            candidate_source=source, candidate_measurement=measured,
                        ))
                        if construction:
                            scope_feedback = _scoped_repair(
                                entry, construction, frozen, whole["basis_sha256"],
                                rejected_attempt=rejected_attempt,
                            )
                            contrast = construction["warrant"].get("state_contrast")
                            feedback = _contrast_feedback(contrast) if contrast else behavioral_feedback + scope_feedback
                        else:
                            entry["next_action"] = "check_remaining_repair"
                            entry["repeated_rejection"] = {"prior_attempt": rejected_attempt, "candidate_sha256": digest}
                            stalled = entry
        _save(directory / "decision.json", entry)
    if not ready:
        return _failure(
            result, "interface:repair_ceiling", {"last_baseline": str(selected), "observations_passed": len(passed)}
        )
    if synthesis_block is not None:
        return _failure(result, "interface:semantic_synthesis_open", synthesis_block)
    # The receipt names the exact bytes on disk that the observer ran, not the string the loop believes it selected.
    # Text decoding would fold CRLF into LF, so the file is hashed as bytes and compared with the encoded source.
    try:
        recorded = hashlib.sha256(selected.read_bytes()).hexdigest()
    except OSError as exc:
        return _failure(result, "interface:selected_source_unreadable", {"selected": str(selected), "error": type(exc).__name__})
    if recorded != _hash(start):
        return _failure(result, "interface:selected_source_changed", {"selected": str(selected), "found_sha256": recorded})
    if test_intake is not None:
        native = receiver_test_intake.guidance(test_intake, current_measurement)
        _write(folder, "receiver_test_intake_checked", {**native, "source_sha256": recorded, "behavior_basis": frozen}, result)
        result["receiver_partial_source"] = {"path": str(selected.resolve()), "source_sha256": recorded,
                                             "observations_passed": len(passed)}
    opening_residual = record_opening_checked(current_measurement, recorded)
    if opening_residual is not None:
        if opening_residual["code"] == "interface:semantic_opening_execution_unavailable":
            return _failure(result, opening_residual["code"])
        opening_block = opening_residual
    if "receiver_coverage_status" in result:
        reviewed = _reviewed_checks(coverage_review, semantic, semantics, passed)
        if coverage_block is None and any(item["standing"] != "checked" for item in reviewed):
            coverage_block = {"code": "interface:coverage_review_unobserved", "detail": reviewed}
        coverage_status = result["receiver_coverage_status"]
        coverage_status.update(reviewed_checks=reviewed, residual=coverage_block,
                               checked_scope={"source_sha256": recorded, "behavior_basis": frozen,
                                              "path": str(selected.resolve()), "passed_ids": sorted(passed)})
        if current_policy and admitted is not None:
            from . import receiver_coverage

            projection = project(current_measurement, recorded, histories)
            completed = projection["completed"] if projection is not None else set()
            guards = receiver_coverage.checked_repeated_guards(admitted, histories, signatures, completed)
            coverage_status["repeated_key_guards"] = guards
            unresolved_guards = [item for item in guards if item["standing"] != "checked"]
            if coverage_block is None and unresolved_guards:
                coverage_block = {"code": "interface:receiver_guard_coverage_open", "detail": unresolved_guards}
                coverage_status["residual"] = coverage_block
        _write(folder, "receiver_coverage_checked", coverage_status, result)
        residual = coverage_status["residual"]
        if isinstance(residual, dict) and not retain_unmeasured(residual, admitted):
            return _failure(result, residual["code"], residual["detail"])
    if opening_block is not None and not retain_unmeasured(opening_block, admitted):
        if reviewed_links is not None and completed_policy or keyed is not None and keyed.get("relation", {}).get("public_experiment"):
            result["receiver_partial_source"] = {"path": str(selected.resolve()), "source_sha256": recorded,
                                                 "observations_passed": len(passed)}
        return _failure(result, opening_block["code"], opening_block["detail"])
    if original_method_evidence is not None and norms is not None:
        unexamined = receiver_basis.unexamined(signatures, histories)
        if unexamined and not retain_unmeasured({"code": "interface:receiver_method_open", "detail": unexamined}):
            return _failure(result, "interface:receiver_method_open", unexamined)
    if unmeasured:
        result["receiver_unmeasured"] = unmeasured
    # Steps with no declared expectation are observed, never judged. They stay visible beside the judged passes.
    if test_intake is not None:
        result.pop("receiver_partial_source", None)
    unjudged = sum(row["status"] == "unjudged" for row in current_measurement["rows"])
    result.update(
        outcome="checked_histories",
        selected=str(selected.resolve()),
        selected_sha256=_hash(start),
        observations_passed=len(passed),
        observations_unjudged=unjudged,
    )
