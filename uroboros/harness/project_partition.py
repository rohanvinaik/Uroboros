"""Reapply a checked layout constraint at the next project proposal.

A one-module design fails the public controller's two/three-module contract.
Recheck the old binding at this boundary before changing the wire form. The
repair gives one function a distinguished owner outside the command module.
The proposer can put the public function there, or nominate one helper and
leave the public function anywhere. The other function owners remain open.

The distinguished owner's field is a suggested module name. If it matches the
command name (including case), allocate a fresh flat Python module for that
role. Independent review sees the resolved ownership and the original choice.
The wire form therefore cannot denote an all-in-one partition, even for an
open command name. Existing checks still own reserved names, graph reachability,
cycles and the upper module bound. No behavioral equivalence is inferred.
"""

from __future__ import annotations

from . import module_layout


def constraint(previous: list) -> dict | None:
    """Recover a concrete warrant using the actual bindings of a saved design."""
    for index, item in enumerate(previous):
        if item.get("code") != "layout:module_count":
            continue
        checked = module_layout.check_bindings(item.get("layout"), item.get("cli"))
        if checked["code"] == "layout:module_count" and checked["detail"] == "1":
            return {"code": "layout:requires_separate_owner", "design": index,
                    "proposal": item.get("identity"), "layout": item["layout"], "cli": item["cli"]}
    return None


def _object(fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def _separate(row):
    fields = dict(row["properties"])
    fields["separate_module"] = fields.pop("implementation_module")
    return _object(fields)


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
        branches.append(_object({**fields, "separate_helper": _separate(helpers["items"]),
                                 "helpers": {**helpers, "maxItems": helpers["maxItems"] - 1}}))
    return {"anyOf": branches}


def resolve(choice: dict) -> dict:
    """Render the distinguished role without changing the raw model evidence."""
    public = choice["public"]
    helpers = choice["helpers"]
    separate = choice.get("separate_helper", public)
    if "separate_module" not in separate:
        return choice
    suggested = separate["separate_module"]
    name = suggested
    if name.casefold() == choice["command"]["module"].casefold():
        used = {row["implementation_module"].casefold() for row in [public, *helpers] if "implementation_module" in row}
        used.add(name.casefold())
        stem = suggested[:54] + "_logic"
        name = stem
        suffix = 2
        while name.casefold() in used:
            name = f"{stem}_{suffix}"
            suffix += 1
    resolved = {k: v for k, v in separate.items() if k != "separate_module"}
    resolved["implementation_module"] = name
    fields = {k: v for k, v in choice.items() if k != "separate_helper"}
    if "separate_helper" in choice:
        return {**fields, "helpers": [resolved, *helpers]}
    return {**fields, "public": resolved}
