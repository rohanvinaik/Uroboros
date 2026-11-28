"""Enumerate one-site semantic rivals under ``semantic.policy/1``.

``generate(contract, policy, sites=None, limits=None)`` consumes a validated
``semantic.contract/1`` result. It preserves policy/alternative order and
returns a contract-basis-bound family with named refusals. Only a declared
site with ``alternatives: "derive"`` can request the registered operator's
finite alternatives. A definition site changes its body for all uses; an
obligation site changes only the indicated occurrence in its predicate. No
execution, intent inference, or equivalence testing is performed here. The
variant ID identifies a normalized scoped rewrite, not a proof about its
predictions.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
from types import MappingProxyType

from .relational_contract import validate

_FORMAT = "semantic.policy/1"
_READY = "semantic_contract:ready"
_SITE_KEYS = {"id", "operator", "owner", "name", "path", "alternatives"}
_DEFAULT_VARIANTS = 128
_BOUNDARIES = {"lt": "le", "le": "lt"}
_QUANTIFIERS = {"all": "any", "any": "all"}


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _same(left, right):
    # Python structural equality would accept a literal True in place of 1.
    return _wire(left) == _wire(right)


@dataclass(frozen=True)
class _Scope:
    document: dict
    binders: dict[str, str]

    def bind(self, quantifier):
        binder = quantifier["binder"]
        return _Scope(
            self.document, {**self.binders, binder: quantifier.get("domain", binder)}
        )

    def sort(self, ref):
        declaration = self.document["roles"].get(self.binders.get(ref, ref))
        return declaration["sort"] if declaration is not None else None

    def is_boolean(self, term: dict):
        """Check the Boolean sort of an already validated term, not mere truthiness."""
        pending: list[tuple[_Scope, dict]] = [(self, term)]
        seen = set()
        while pending:
            scope, term = pending.pop()
            if "literal" in term:
                if type(term["literal"]) is not bool:
                    return False
            elif "ref" in term:
                return scope.sort(term["ref"]) == "bool"
            elif "call" in term:
                name = term["call"]
                if name not in seen:
                    seen.add(name)
                    # A callee sees its own formals, whose sorts match the
                    # corresponding roles, not the caller's lexical binders.
                    body = self.document["definitions"][name]["body"]
                    pending.append((_Scope(self.document, {}), body))
            elif term.get("op") == "if":
                # A Boolean literal has no nominal sort. Look through both
                # compatible branches for a declared sort before accepting it.
                pending.extend((scope, branch) for branch in term["args"][1:])
            else:
                return "quantifier" in term or term["op"] in {
                    "eq",
                    "lt",
                    "le",
                    "not",
                    "and",
                    "or",
                    "implies",
                }
        return True


def _reference(before, after, scope):
    if before.keys() != {"ref"} or after.keys() != {"ref"}:
        return "inapplicable"
    if scope.sort(before["ref"]) != scope.sort(after["ref"]):
        return "sort_mismatch"
    return None


def _derive_reference(before, scope: _Scope):
    if before.keys() != {"ref"}:
        return None
    current = before["ref"]
    sort = scope.sort(current)
    roles: dict[str, dict] = scope.document["roles"]
    # Binders add visible names and shadow any role with the same spelling.
    return [
        {"ref": name}
        for name in sorted(roles.keys() | scope.binders.keys())
        if name != current and scope.sort(name) == sort
    ]


def _boundary(before, after, scope):
    if (
        before.get("op") not in _BOUNDARIES
        or after.get("op") != _BOUNDARIES[before["op"]]
        or not _same(before["args"], after["args"])
    ):
        return "inapplicable"
    return None


def _derive_boundary(before, scope):
    counterpart = _BOUNDARIES.get(before.get("op"))
    return None if counterpart is None else [{**before, "op": counterpart}]


def _polarity(before, after, scope):
    for wrapped, operand in ((before, after), (after, before)):
        if wrapped.get("op") == "not" and _same(wrapped["args"][0], operand):
            return None
    return "inapplicable"


def _derive_polarity(before, scope):
    if before.get("op") == "not":
        return [before["args"][0]]
    if scope.is_boolean(before):
        return [{"op": "not", "args": [before]}]
    return None


def _quantifier(before, after, scope):
    if (
        before.get("quantifier") not in _QUANTIFIERS
        or after.get("quantifier") != _QUANTIFIERS[before["quantifier"]]
    ):
        return "inapplicable"
    binder = before["binder"]
    if (
        after["binder"] != binder
        or before.get("domain", binder) != after.get("domain", binder)
        or not _same(before["body"], after["body"])
    ):
        return "inapplicable"
    return None


def _derive_quantifier(before, scope):
    counterpart = _QUANTIFIERS.get(before.get("quantifier"))
    return None if counterpart is None else [{**before, "quantifier": counterpart}]


def _relation(before, after, scope):
    return (
        None if scope.is_boolean(before) and scope.is_boolean(after) else "inapplicable"
    )


@dataclass(frozen=True)
class _Operator:
    version: int
    check: Callable[[dict, dict, _Scope], str | None]
    derive: Callable[[dict, _Scope], list[dict] | None] | None = None


_REGISTRY = MappingProxyType(
    {
        "substitute_reference": _Operator(1, _reference, _derive_reference),
        "vary_boundary": _Operator(1, _boundary, _derive_boundary),
        "vary_polarity": _Operator(1, _polarity, _derive_polarity),
        "vary_quantifier": _Operator(1, _quantifier, _derive_quantifier),
        "replace_relation": _Operator(1, _relation),
    }
)


def _label(value):
    return type(value) is str and bool(value.strip())


def _site_shape(site):
    return (
        type(site) is dict
        and site.keys() == _SITE_KEYS
        and all(_label(site[key]) for key in ("id", "operator", "name"))
        and site["owner"] in ("definition", "obligation")
        and type(site["path"]) is list
        and all(type(key) in (int, str) for key in site["path"])
        and (
            (type(site["alternatives"]) is str and site["alternatives"] == "derive")
            or (type(site["alternatives"]) is list and bool(site["alternatives"]))
        )
    )


def _locate(root, path, scope):
    """Follow term edges only, collecting lexical binders along the path."""
    term, i = root, 0
    while i < len(path):
        edge = path[i]
        if edge == "body" and "quantifier" in term:
            scope = scope.bind(term)
            term = term["body"]
            i += 1
        elif edge == "args" and "args" in term and i + 1 < len(path):
            index = path[i + 1]
            if type(index) is not int or not 0 <= index < len(term["args"]):
                return None
            term = term["args"][index]
            i += 2
        else:
            return None
    return term, scope


def _replace(node, path, replacement):
    """Copy the spine rather than mutating a possibly shared subtree."""
    if not path:
        return replacement
    edge, *rest = path
    if type(node) is list:
        copied = list(node)
        copied[edge] = _replace(node[edge], rest, replacement)
        return copied
    return {**node, edge: _replace(node[edge], rest, replacement)}


def _owner_path(document, site):
    name = site["name"]
    if site["owner"] == "definition":
        return (
            ["definitions", name, "body"] if name in document["definitions"] else None
        )
    return next(
        (
            ["obligations", i, "predicate"]
            for i, obligation in enumerate(document["obligations"])
            if obligation["id"] == name
        ),
        None,
    )


def _at(document, path):
    for key in path:
        document = document[key]
    return document


def _finding(code, **details):
    return {"code": f"semantic_variants:{code}", **details}


def _family(code, basis=None, residuals=()):
    return {
        "code": f"semantic_variants:{code}",
        "basis": basis,
        "variants": [],
        "residuals": list(residuals),
    }


def _validated(contract):
    if type(contract) is not dict or contract.get("code") != _READY:
        return None
    checked = validate(contract.get("contract"))
    if (
        checked["code"] == _READY
        and checked["basis"] == contract.get("basis")
        and checked["meaning"] == contract.get("meaning")
    ):
        return checked
    return None


def _variant(target, rival, site, operator, before, after):
    coordinate = [site[key] for key in ("owner", "name", "path")]
    # An alternate spelling or policy alias for this same normalized rewrite
    # is not a new variant. Neither this ID nor a matching prediction is proof
    # of equivalence. Distinct occurrence coordinates are kept distinct.
    identity = ["semantic.variant/1", target["meaning"], coordinate, rival["meaning"]]
    return {
        "id": hashlib.sha256(_wire(identity).encode()).hexdigest(),
        "site": site["id"],
        "operator": site["operator"],
        "operator_version": operator.version,
        "change": {
            "owner": coordinate[0],
            "name": coordinate[1],
            "path": list(coordinate[2]),
            "before": deepcopy(before),
            "after": deepcopy(after),
        },
        "separator": {"kind": "output_membership", "binding": "same_probe"},
        "contract": rival,
    }


def _site_variants(target, site, residuals):
    label = site["id"]
    operator = _REGISTRY.get(site["operator"])
    if operator is None:
        residuals.append(
            _finding("unsupported_operator", site=label, operator=site["operator"])
        )
        return
    document = target["contract"]
    owner = _owner_path(document, site)
    located = (
        None
        if owner is None
        else _locate(_at(document, owner), site["path"], _Scope(document, {}))
    )
    if located is None:
        residuals.append(
            _finding(
                "invalid_site",
                site=label,
                detail="Path does not select a term in its owner.",
            )
        )
        return
    before, scope = located
    alternatives = site["alternatives"]
    if type(alternatives) is str:
        derive = operator.derive
        if derive is None:
            residuals.append(_finding("explicit_alternatives_required", site=label))
            return
        alternatives = derive(before, scope)
        if alternatives is None:
            residuals.append(_finding("inapplicable", site=label))
            return
        if not alternatives:
            residuals.append(_finding("no_alternatives", site=label))
            return
    path = owner + site["path"]
    for i, after in enumerate(alternatives):
        context = {"site": label, "alternative": i}
        rival = validate(_replace(document, path, after))
        if rival["code"] != _READY:
            residuals.append(
                _finding(
                    "invalid_variant",
                    **context,
                    reason=rival["code"],
                    detail=rival.get("detail"),
                )
            )
            continue
        after = _at(rival["contract"], path)
        problem = (
            "inapplicable"
            if _same(before, after)
            else operator.check(before, after, scope)
        )
        if problem:
            residuals.append(_finding(problem, **context))
            continue
        yield _variant(target, rival, site, operator, before, after), context


def generate(contract, policy, sites=None, limits=None):
    """Generate detached alternatives, one typed rewrite per variant."""
    target = _validated(contract)
    if target is None:
        return _family("invalid", residuals=[_finding("invalid_contract")])
    basis = target["basis"]
    limits = {} if limits is None else limits
    if (
        type(limits) is not dict
        or limits.keys() - {"variants"}
        or type(limits.get("variants", _DEFAULT_VARIANTS)) is not int
        or limits.get("variants", _DEFAULT_VARIANTS) < 0
    ):
        return _family("invalid", basis, [_finding("invalid_limits")])
    cap = limits.get("variants", _DEFAULT_VARIANTS)
    if (
        type(policy) is not dict
        or policy.keys() != {"format", "sites"}
        or policy["format"] != _FORMAT
        or type(policy["sites"]) is not list
    ):
        return _family("invalid", basis, [_finding("invalid_policy")])
    entries = policy["sites"]
    malformed = [
        _finding("invalid_site", index=i)
        for i, site in enumerate(entries)
        if not _site_shape(site)
    ]
    if malformed:
        return _family("invalid", basis, malformed)
    names = {site["id"] for site in entries}
    if len(names) != len(entries):
        return _family("invalid", basis, [_finding("duplicate_site")])
    if sites is not None:
        if not isinstance(sites, (list, tuple, set, frozenset)) or not all(
            _label(site) for site in sites
        ):
            return _family("invalid", basis, [_finding("invalid_sites")])
        missing = set(sites) - names
        if missing:
            return _family(
                "invalid",
                basis,
                [_finding("unknown_site", site=site) for site in sorted(missing)],
            )
        names = set(sites)

    result = _family("ready", basis)
    seen = set()
    for site in entries:
        if site["id"] not in names:
            continue
        for variant, context in _site_variants(target, site, result["residuals"]):
            identity = variant["id"]
            if identity in seen:
                continue
            if len(seen) == cap:
                result["code"] = "semantic_variants:bounded"
                result["residuals"].append(_finding("bounded", **context, limit=cap))
                return result
            seen.add(identity)
            result["variants"].append(variant)
    return result
