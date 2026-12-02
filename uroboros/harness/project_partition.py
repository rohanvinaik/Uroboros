"""Reapply a checked layout constraint at the next project proposal.

A one-module design fails the public controller's two/three-module contract.
Recheck the old binding at this boundary before changing the wire form. The
repair can move already declared functions as a nonempty subset, with the
original draft and its call identity retained as hypothesis evidence. A new
design can also give one function a distinguished owner outside the command
module. A separated helper is the first existing entry in the helper list.
Historical separate_helper replies retain their original declaration order.
Scoped selection history is tied to the checked warrant and the original
author. A fresh request carries earlier measured decisions and refusals.
An independently rechecked two/three-module binding discharges that ownership
question. Later redraws keep the guarded form and see the resolved layout.

The distinguished owner's field is a suggested module name. If it matches the
command name (including case), allocate a fresh flat Python module for that
role. Independent review sees the resolved ownership and the original choice.
The wire form therefore cannot denote an all-in-one partition, even for an
open command name. Existing checks still own reserved names, graph reachability,
cycles and the upper module bound. No behavioral equivalence is inferred.
"""

from __future__ import annotations

import copy
import hashlib
import json

from . import build, contract, local_calls, module_layout, premises, repair


def _digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def basis(translation):
    """Read the unchanged proposal and its actual author from a failed attempt."""
    if translation.get("code") != "layout:module_count" or translation.get("stage") != "layout":
        return None
    calls = translation.get("calls")
    original = translation.get("original", {}).get("prose")
    if not isinstance(calls, list) or len(calls) != 1 or not isinstance(original, str):
        return None
    call = calls[0]
    choice, author = call.get("value"), call.get("identity")
    if (call.get("operation") != "project_translation" or call.get("outcome") != "admitted"
            or not isinstance(choice, dict) or choice.get("outcome") not in ("proposed", "composed")
            or not contract._identity_ok(author) or author["kind"] != "model"):
        return None
    if "proposal" in translation and repair.candidate_key(translation["proposal"]) != repair.candidate_key(choice):
        return None
    return {"brief": _digest(original), "choice": choice, "author": author}


def _validated_basis(item, brief, form, declarations):
    saved = item.get("partition_basis")
    if not isinstance(brief, str) or not isinstance(form, dict) or declarations is None or not isinstance(saved, dict):
        return None
    choice, author = saved.get("choice"), saved.get("author")
    if (saved.get("brief") != _digest(brief) or not contract._identity_ok(author) or author["kind"] != "model"
            or not isinstance(choice, dict) or choice.get("outcome") not in ("proposed", "composed")
            or not local_calls.matches(choice, form)
            or item.get("identity") != _digest(repair.candidate_key(choice))):
        return None
    verdict, _, layout, cli = declarations(choice)
    if (verdict.get("code") != "layout:module_count" or verdict.get("detail") != "1"
            or layout != item["layout"] or cli != item["cli"]):
        return None
    return saved


def constraint(previous: list, *, brief=None, form=None, declarations=None) -> dict | None:
    """Recover a concrete warrant using the actual bindings of a saved design."""
    for index, item in enumerate(previous):
        if item.get("code") != "layout:module_count":
            continue
        checked = module_layout.check_bindings(item.get("layout"), item.get("cli"))
        if checked["code"] == "layout:module_count" and checked["detail"] == "1":
            warrant = {"code": "layout:requires_separate_owner", "design": index,
                       "proposal": item.get("identity"), "layout": item["layout"], "cli": item["cli"]}
            saved = _validated_basis(item, brief, form, declarations)
            resolved = _resolved_since(previous, warrant)
            if resolved is not None:
                return {**warrant, "resolved_layout": resolved}
            if saved is None:
                return warrant
            measured = _previous_selections(previous[index + 1:], warrant, saved)
            return {**warrant, "basis": saved, **({"previous_selections": measured} if measured else {})}
    return None


def _resolved_since(previous, warrant):
    """Use the newest checked bindings from a sealed attempt on this warrant."""
    for index in range(len(previous) - 1, warrant["design"], -1):
        item = previous[index]
        evidence = item.get("partition_resolution")
        if (isinstance(evidence, dict) and evidence.get("warrant") == warrant
                and evidence.get("identity") == item.get("identity")
                and evidence.get("layout") == item.get("layout") and evidence.get("cli") == item.get("cli")
                and module_layout.check_bindings(evidence["layout"], evidence["cli"])["outcome"] == "ready"):
            return {"design": index, **{key: evidence[key] for key in ("identity", "layout", "cli")}}
    return None


def measured_layout(translation, declarations):
    """Recheck the recorded raw choice, its call, and its resulting bindings."""
    raw, saved = translation.get("proposal"), translation.get("partition_constraint")
    if not isinstance(raw, dict) or not isinstance(saved, dict):
        return None
    outcome = raw.get("outcome")
    if outcome not in ("proposed", "composed", "move_owners"):
        return None
    operation = "project_partition_selection" if outcome == "move_owners" else "project_translation"
    calls = [call for call in translation.get("calls", ()) if call.get("operation") == operation]
    if len(calls) != 1:
        return None
    [call] = calls
    identity = call.get("identity")
    if (call.get("outcome") != "admitted" or not contract._identity_ok(identity) or identity["kind"] != "model"
            or repair.candidate_key(call.get("value")) != repair.candidate_key(raw)):
        return None
    try:
        choice = resolve(raw, saved)
        verdict, _, layout, cli = declarations(choice)
        warrant = {key: saved[key] for key in ("code", "design", "proposal", "layout", "cli")}
    except (ValueError, KeyError, TypeError):
        return None
    proposal = _digest(repair.candidate_key(choice))
    if (verdict["outcome"] != "ready" or layout != translation.get("layout") or cli != translation.get("cli")
            or proposal != translation.get("identity")):
        return None
    return {"warrant": warrant, "identity": proposal, "layout": layout, "cli": cli}


def measured_selection(translation, ending):
    """Read one actual scoped response and its following attempt outcome."""
    revision = translation.get("partition_revision")
    if not isinstance(revision, dict) or set(revision) != {"choice", "check", "prior_author", "author"}:
        return None
    calls = [call for call in translation.get("calls", ()) if call.get("operation") == "project_partition_selection"]
    if len(calls) != 1:
        return None
    [call] = calls
    if (call.get("outcome") != "admitted"
            or repair.candidate_key(call.get("value")) != repair.candidate_key(revision["choice"])
            or call.get("identity") != revision["author"] or not isinstance(ending, str) or not ending):
        return None
    try:
        [message] = call["request"]["payload"]["messages"]
        request = json.loads(message["content"])
    except (KeyError, TypeError, ValueError):
        return None
    if not isinstance(request, dict) or request.get("checked_layout") != revision["check"]:
        return None
    return {**revision, "ending": ending, "translation": translation.get("identity")}


def _previous_selections(previous, warrant, saved):
    form = _selection_form({**warrant, "basis": saved})
    records = []
    for item in previous:
        decision = item.get("partition_memory")
        if (not isinstance(decision, dict) or decision.get("check") != warrant
                or decision.get("prior_author") != saved["author"]
                or decision.get("ending") != item.get("code") or decision.get("translation") != item.get("identity")
                or not contract._identity_ok(decision.get("author")) or decision["author"]["kind"] != "model"
                or premises.independence(saved["author"], decision.get("author")) != "known"
                or not local_calls.matches(decision.get("choice"), form)):
            continue
        records.append({key: decision[key] for key in ("choice", "author", "ending", "translation")})
    return records


def _object(fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def _separate(row):
    fields = dict(row["properties"])
    fields["separate_module"] = fields.pop("implementation_module")
    return _object(fields)


def _moves(warrant):
    if not warrant or "basis" not in warrant:
        return []
    names = sorted(warrant["layout"])
    # Qualify each branch by its first selected name so the native form admits
    # exactly one representation of every nonempty subset.
    return [_object({
        "outcome": {"enum": ["move_owners"]},
        "module": {"type": "string", "pattern": "^[A-Za-z][A-Za-z0-9_]{0,63}$"},
        "owners": _object({
            name: {"type": "boolean"} if index > pivot else {"enum": [index == pivot]}
            for index, name in enumerate(names)
        }),
    }) for pivot in range(len(names))]


def wire_form(form: dict) -> dict:
    """Project each proposal branch onto both possible out-of-command roles."""
    branches = []
    for branch in form["anyOf"]:
        fields = branch["properties"]
        if "public" not in fields:
            branches.append(branch)
            continue
        helpers = fields["helpers"]
        branches.append(_object({**fields, "public": _separate(fields["public"])}))
        branches.append(_object({**fields, "separate_first_helper": {"enum": [True]},
                                 "helpers": {**helpers, "minItems": 1}}))
    return {"anyOf": branches}


def _fresh_name(suggested, command, owners):
    if suggested.casefold() != command.casefold():
        return suggested
    used = {owner.casefold() for owner in owners} | {command.casefold()}
    stem = suggested[:54] + "_logic"
    name, suffix = stem, 2
    while name.casefold() in used:
        name = f"{stem}_{suffix}"
        suffix += 1
    return name


def _move(choice, warrant):
    if not warrant or "basis" not in warrant:
        raise ValueError("layout:partition_basis")
    if not local_calls.matches(choice, {"anyOf": _moves(warrant)}):
        raise ValueError("layout:partition_choice")
    command = warrant["cli"]["module"]
    name = _fresh_name(choice["module"], command, warrant["layout"].values())
    if not module_layout._module(name):
        raise ValueError("layout:partition_module")
    resolved = copy.deepcopy(warrant["basis"]["choice"])
    for row in [resolved["public"], *resolved["helpers"]]:
        if choice["owners"][row["name"]]:
            row["implementation_module"] = name
    return resolved


def _selection_form(warrant):
    return {"anyOf": [
        *_moves(warrant),
        _object({"outcome": {"enum": ["redesign", "abstain"]},
                 "reason": {"type": "string", "minLength": 1, "maxLength": 600}}),
    ]}


def select(folder, result, model_key, brief, warrant, chat, *, learning_feedback=None, organization=None):
    """Ask one checked ownership question, with explicit redesign and abstention."""
    original = warrant["basis"]
    check = {key: value for key, value in warrant.items() if key not in {"basis", "previous_selections"}}
    form = _selection_form(warrant)
    prompt = {
        "task": "Choose which declared functions move into a distinct module. Mark an owner true to move it; "
                "false keeps it in the command module. At least one function must move. The command adapter "
                "stays in its module. You may move every function. Choose redesign only if changing ownership "
                "cannot address the brief, or abstain when the layout is unresolved.",
        "checked_layout": check,
        "brief": brief,
        "draft": original["choice"],
    }
    if "previous_selections" in warrant:
        prompt["previous_selections"] = {
            "decisions": warrant["previous_selections"],
            "task": "These are measured choices on this same layout and the outcomes that followed. "
                    "Consider what each refusal established. A redesign can still choose a different design.",
        }
    if learning_feedback:
        prompt["retained_project_distinctions"] = learning_feedback
    if organization is not None:
        prompt["organization"] = organization
        prompt["organization_note"] = "Module count, owners, and dependency edges are binding. Only the guidance field is advisory."
    if "public_authority" in result:
        prompt["public_authority"] = result["public_authority"]
    operation = "project_partition_selection"
    call = build._ask(folder, result, model_key, operation, prompt, form, chat)
    if call is None:
        return {"outcome": "refused", "code": result["residuals"][-1]["code"]}
    identity = call["identity"]
    status = premises.independence(original["author"], identity)
    if status != "known":
        code = "project:partition_selection_reused_identity"
        result["residuals"].append(build._residual(code, status))
        return {"outcome": "refused", "code": code}
    raw = call["value"]
    result["partition_revision"] = {"choice": raw, "check": check, "prior_author": original["author"], "author": identity}
    return {"outcome": raw["outcome"], "identity": identity, "raw": raw}


def resolve(choice: dict, warrant: dict | None = None) -> dict:
    """Render the distinguished role without changing the raw model evidence."""
    if choice.get("outcome") == "move_owners":
        return _move(choice, warrant)
    if "separate_first_helper" in choice:
        public, helpers, command = (choice.get(key) for key in ("public", "helpers", "command"))
        if (choice["separate_first_helper"] is not True or "separate_helper" in choice
                or choice.get("outcome") not in ("proposed", "composed")
                or not isinstance(public, dict)
                or not isinstance(command, dict) or not isinstance(command.get("module"), str)
                or not isinstance(helpers, list) or not helpers
                or any(not isinstance(row, dict) or "separate_module" in row
                       or not isinstance(row.get("implementation_module"), str)
                       for row in [public, *helpers])):
            raise ValueError("layout:partition_choice")
        first, *other = helpers
        name = _fresh_name(first["implementation_module"], command["module"],
                           (row["implementation_module"] for row in [public, *other]))
        fields = {key: value for key, value in choice.items() if key != "separate_first_helper"}
        return {**fields, "helpers": [{**first, "implementation_module": name}, *other]}
    # Old guarded wire replies had a separate declaration. Replay it exactly,
    # including duplicates that the ordinary declaration checker refused.
    public = choice["public"]
    helpers = choice["helpers"]
    separate = choice.get("separate_helper", public)
    if "separate_module" not in separate:
        return choice
    suggested = separate["separate_module"]
    name = _fresh_name(suggested, choice["command"]["module"],
                       (row["implementation_module"] for row in [public, *helpers] if "implementation_module" in row))
    resolved = {k: v for k, v in separate.items() if k != "separate_module"}
    resolved["implementation_module"] = name
    fields = {k: v for k, v in choice.items() if k != "separate_helper"}
    if "separate_helper" in choice:
        return {**fields, "helpers": [resolved, *helpers]}
    return {**fields, "public": resolved}
