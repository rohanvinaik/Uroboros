"""Prospective operation branches over already authored public prefixes.

A cited formal is a search site. A projected value proves only its exact
history. Operations, argument assignments and later observations remain
prospective until their scoped source claim is independently reviewed.
The /2 question contains finite present and absent anchors, and optional
source-linked augmentations only where a relation needs two distinct controls.
The original /1 question generator remains available for recorded replay.
"""

from __future__ import annotations

import ast
import re

from . import (
    receiver_history,
    receiver_public_reading,
    receiver_source,
    semantic_contract,
    state_contract,
)

FORMAT = "receiver_public_relation/2"
_SORTS = {"str": str, "int": int, "bool": bool}
_MAX_ANCHORS = 8
_SIZE_RESTRICTION = re.compile(r"\b(?:capacity|bounded|at most|maximum|max size|limit|evict|full|overflow)\b", re.IGNORECASE)
_INSERT = re.compile(r"\b(?:add|append|insert|put)\b.*\bnew\b", re.IGNORECASE)
_RELATIVE = re.compile(r"\b(?:keep|preserve|retain)\b.*\brelative order\b", re.IGNORECASE)


def declaration(signatures, method):
    """Bind plain, positional-only and keyword-only roles from a declaration."""
    function = state_contract._function(method, signatures[method])
    args = function.args
    if args.vararg or args.kwarg:
        return {}, ""
    signature = (*args.posonlyargs, *args.args, *args.kwonlyargs)[1:]
    return (
        {parameter.arg: ast.unparse(parameter.annotation) if parameter.annotation else "" for parameter in signature},
        ast.unparse(function.returns) if function.returns else "",
    )


def scoped_clauses(catalog, fragments, signatures):
    """Associate fragments under an unambiguous explicit formal-call reference."""
    rows = {row["line"]: row for row in catalog["clauses"]}
    result = []
    for fragment in fragments:
        row = rows[fragment["line"]]
        refs = receiver_source.references(row["text"], signatures)
        scope = fragment["method"] or (next(iter(refs)) if len(refs) == 1 else None)
        result.append({**fragment, "method": scope})
    return result


def _witnessed(semantics, readers, item_type, prefix):
    for history in semantics["histories"]:
        for index, step in enumerate(history["steps"]):
            expected = step.get("expect", {}).get("return")
            if (step["method"] in readers and type(expected) is list
                    and all(type(value) is item_type for value in expected)):
                given = prefix(history, index)
                if receiver_history._eligible(given):
                    yield given, step, history["steps"][index + 1:index + 2]


def _bound_calls(signature, role, argument, method, semantics):
    parameters = tuple(signature.parameters.values())[1:]
    for history in semantics["histories"]:
        for step in history["steps"]:
            if step["method"] != method:
                continue
            bound = signature.bind(None, *step["args"], **step["kwargs"])
            bound.arguments[role] = argument
            yield {"method": method, "args": list(bound.args[1:]), "kwargs": bound.kwargs}
    if len(parameters) == 1:
        parameter, = parameters
        if parameter.kind == parameter.KEYWORD_ONLY:
            yield {"method": method, "args": [], "kwargs": {role: argument}}
        elif parameter.kind in (parameter.POSITIONAL_ONLY, parameter.POSITIONAL_OR_KEYWORD):
            yield {"method": method, "args": [argument], "kwargs": {}}


def _known(call, following):
    if following and receiver_history._identity(call) == receiver_history._identity(following[0]):
        return following[0].get("expect")
    return None


def _anchors(signatures, semantics, sites, readers, method, role, sort, outcome, prefix, producer):
    signature = state_contract._signature(method, signatures[method])
    witnessed = list(_witnessed(semantics, readers, _SORTS[sort], prefix))
    proposed = {}
    seen = set()
    for positive, hit, hit_next in witnessed:
        order = hit["expect"]["return"]
        if len(order) < 2 or len({_digest(value) for value in order}) != len(order):
            continue
        for key in order:
            for action in _bound_calls(signature, role, key, method, semantics):
                for negative, miss, miss_next in witnessed:
                    if key in miss["expect"]["return"] or miss["method"] != hit["method"] or (
                        _digest(positive["construct"]) != _digest(negative["construct"])
                    ):
                        continue
                    digest = _digest([positive, hit, negative, miss, action])
                    if digest in seen:
                        continue
                    seen.add(digest)
                    result, bound = _known(action, hit_next), None
                    candidates = set(outcome.split(" | ")) - {"None"}
                    if result is None and len(candidates) == 1:
                        kind = next(iter(candidates))
                        if kind in _SORTS:
                            bound = producer(positive["steps"], key, sort, kind, signatures, sites,
                                             allow_cited_group=True)
                            if bound:
                                result = {"return": bound["value"]}
                    ordinal = f"anchor{len(proposed) + 1}"
                    proposed[ordinal] = {
                        "reader": hit["method"], "key": key, "action": action,
                        "positive": positive, "negative": negative, "hit_read": hit, "miss_read": miss,
                        "positive_outcome": result, "negative_outcome": _known(action, miss_next),
                        "producer": bound, "anchor_sha256": digest,
                    }
    # One occupied branch is useful evidence; an unoccupied branch does not
    # prevent the same declared action from having a valid proposed call.
    return dict(sorted(proposed.items(), key=lambda pair: (
        pair[1]["negative_outcome"] is None, pair[1]["positive_outcome"] is None, pair[0],
    ))[:_MAX_ANCHORS])


def _digest(value):
    return semantic_contract._digest(value)


def _filler_calls(signatures, semantics, clauses, readers, sort, prefix):
    """Reuse a complete, already authored producer call whose effect was observed."""
    candidates = [row for row in clauses if row["method"] and _INSERT.search(row["text"])]
    for given, observed, _ in _witnessed(semantics, readers, _SORTS[sort], prefix):
        keys = observed["expect"]["return"]
        if len(keys) != 1 or not given["steps"]:
            continue
        producer = given["steps"][-1]
        method = producer["method"]
        params, outcome = declaration(signatures, method)
        if outcome != "None" or producer["expect"] != {"return": None}:
            continue
        signature = state_contract._signature(method, signatures[method])
        bound = signature.bind(None, *producer["args"], **producer["kwargs"]).arguments
        roles = [name for name, annotation in params.items() if annotation == sort
                 and _digest(bound.get(name)) == _digest(keys[0])]
        if len(roles) != 1:
            continue
        for clause in candidates:
            if clause["method"] == method and receiver_source.references(clause["text"], signatures).get(method):
                yield {"key": keys[0], "call": producer, "source": clause, "worked_projection": observed,
                       "construct": given["construct"]}


def _expand(anchors, fillers, clauses, relative, *, blocked):
    """Offer a third member only when the public relation needs two controls."""
    expanded = {}
    if relative and not blocked:
        for anchor in anchors.values():
            base = anchor["hit_read"]["expect"]["return"]
            if len(base) != 2:
                continue
            for filler in fillers:
                if (_digest(filler["construct"]) != _digest(anchor["positive"]["construct"])
                        or _digest(filler["key"]) in {_digest(value) for value in base}
                        or filler["worked_projection"]["method"] != anchor["reader"]
                        or filler["call"]["method"] == anchor["action"]["method"]):
                    continue
                position = receiver_public_reading.producer_position(clauses, anchor["reader"], filler["source"]["text"])
                if position is None:
                    continue
                key = filler["key"]
                order = [key, *base] if position == "first" else [*base, key]
                read = {**anchor["hit_read"], "expect": {"return": order}}
                identity = _digest([anchor["anchor_sha256"], filler["call"], relative["span"], order])
                expanded[identity] = {**anchor, "hit_read": read, "anchor_sha256": identity,
                                      "augmentation": {**filler, "position": position}}
                if len(expanded) == _MAX_ANCHORS:
                    break
            if len(expanded) == _MAX_ANCHORS:
                break
    return {**{name: anchor for name, anchor in anchors.items()
               if len(anchor["hit_read"]["expect"]["return"]) >= 3},
            **{f"expanded{index}": anchor for index, anchor in enumerate(expanded.values(), 1)},
            **anchors}


def questions(prose, signatures, semantics, catalog, fragments, prefix, producer, *, covered):
    clauses = scoped_clauses(catalog, fragments, signatures)
    site_methods = {row["method"] for row in clauses if row["method"]} - set(covered)
    for method in sorted(site_methods):
        if method.startswith("_"):
            continue
        parameters, outcome = declaration(signatures, method)
        sites = [row for row in clauses if row["method"] == method]
        for role, sort in parameters.items():
            present, _ = receiver_public_reading.branch_sites(sites, role)
            if sort not in _SORTS or not present:
                continue
            readers = {name: {"method": name, "args": [], "kwargs": {}} for name in signatures
                       if name != method and not name.startswith("_") and declaration(
                           signatures, name,
                       ) == ({}, f"list[{sort}]")}
            if not readers:
                continue
            anchors = _anchors(signatures, semantics, clauses, readers, method, role, sort, outcome, prefix, producer)
            if not anchors:
                continue
            relatives = [row for row in sites if _RELATIVE.search(row["text"])]
            relative = relatives[0] if len(relatives) == 1 else None
            fillers = list(_filler_calls(signatures, semantics, clauses, readers, sort, prefix)) if relative else []
            anchors = _expand(anchors, fillers, clauses, relative, blocked=bool(_SIZE_RESTRICTION.search(prose)))
            first = next(iter(anchors.values()))
            yield {"kind": "ordered_membership", "prospective_branch": True,
                   "action": first["action"], "given": first["positive"],
                   "key": first["key"], "formal": role, "key_sort": sort, "return_annotation": outcome,
                   "readers": readers, "anchors": anchors, "clauses": clauses, "source_sites": [r["id"] for r in sites],
                   "relative_clause": relative["id"] if relative else None,
                   "search": {"maximum_anchors_each": _MAX_ANCHORS, "scope": "typed worked projections"}}
