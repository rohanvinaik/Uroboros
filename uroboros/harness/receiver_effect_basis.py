"""Bind a prospective continuation to its exact public prefix and source roles.

A diagnostic predicts a result under paired state effects. The resulting
review warrants an outcome, with its own citations. The attached check
carries both and compares their scopes before admitting the exact row.
"""

from . import semantic_contract, semantic_epoch, state_contract

PROTOCOL = "receiver_source_revision/5"
_wire = semantic_contract._wire


def public(steps):
    fields = ("method", "args", "kwargs", "expect", *state_contract.PUBLIC_CALL_FIELDS)
    return [{field: step[field] for field in fields if field in step} for step in steps]


def _authority(step):
    source = step.get("source")
    if isinstance(source, dict) and source.get("kind") == "keyed_relation":
        law = source["source"]
        authority = law.get("authority")
        if isinstance(authority, dict):
            authority = {key: value for key, value in authority.items() if key not in {"reason", "source_sha256"}}
        return {"kind": law.get("kind"), "clauses": law.get("clauses"), "authority": authority}
    return source


def prefix_basis(history, count=None):
    steps = history["steps"][:count]
    return {"construct": history.get("construct", {"args": [], "kwargs": {}}),
            "steps": public(steps), "grounds": [_authority(step) for step in steps if "expect" in step]}


def _scoped(roles):
    return {role: {"step": site["step"], "method": site["method"],
                   "sources": site["source"]} for role, site in roles.items()}


def _support(context, groups):
    facts = {}
    support_sets = []
    for group in groups:
        keys = []
        for fact in group:
            key = semantic_contract._digest(fact)
            facts[key] = fact
            keys.append(key)
        if keys and keys not in support_sets:
            support_sets.append(keys)
    claim = {"kind": "diagnostic_receiver_effect", "subject": context, "context": context,
             "proposition": "public_separator", "id": semantic_contract._digest(context),
             "support_sets": support_sets}
    return semantic_epoch.propagate_supports(None, context, [claim], facts)


def freeze(signatures, history, question, scopes):
    prefix = prefix_basis(history)
    steps = [*question["prefix"], question["call"]]
    declarations = {name: signatures[name] for name in dict.fromkeys(["__init__", *(step["method"] for step in steps)])
                    if name in signatures}
    context = {"construct": prefix["construct"], "steps": public(steps), "declarations": declarations}
    groups = [[{"kind": "checked_prefix", **prefix}, *[
        {"kind": role, **site} for role, site in _scoped(pair).items()
    ]] for pair in scopes]
    return {"format": PROTOCOL, "context": context, "prefix": prefix,
            "scopes": [_scoped(pair) for pair in scopes], "support": _support(context, groups)}


def _current_clause(clause, catalog, method):
    candidates = [row for row in catalog["clauses"] if row["text"] == clause["text"]
                  and (row["method"] in {None, method} or method in row.get("references", {}))]
    exact = next((row for row in candidates if row["line"] == clause["line"]), None)
    return exact or (candidates[0] if len(candidates) == 1 else None)


def current(record, signatures, catalog, history, question):
    """Rebind each sufficient pair independently to the current public source."""
    current_prefix = prefix_basis(history)
    if _wire(current_prefix) != _wire(record.get("prefix")):
        return None
    roles = []
    for pair in record["scopes"]:
        rebound = {}
        for role, site in pair.items():
            found = [_current_clause(clause, catalog, site["method"]) for clause in site["sources"]]
            if not found or any(clause is None for clause in found):
                break
            rebound[role] = {**site, "source": [
                {"line": clause["line"], "text": clause["text"]} for clause in found
            ]}
        else:
            if rebound not in roles:
                roles.append(rebound)
    if not roles:
        return None
    new = freeze(signatures, history, question, roles)
    return new if _wire(new["context"]) == _wire(record["context"]) else None


def reader_roles(record):
    return [{name: {"step": site["step"] + 1, "method": site["method"],
                    "clauses": list(dict.fromkeys(clause["line"] for clause in site["sources"]))}
             for name, site in pair.items()} for pair in record["scopes"]]


def outcome_sources(clauses, catalog, steps):
    methods = {"__init__", *(step["method"] for step in steps)}
    return bool(clauses) and all(any(_current_clause(clause, catalog, method) for method in methods)
                                 for clause in clauses)


def outcome_members(source, outcome):
    if "cited_outcomes" not in source:
        return True
    cited = source["cited_outcomes"]
    expected = outcome.get("any_of", [outcome])
    return (_wire([row["outcome"] for row in cited]) == _wire(expected)
            and _wire(list({clause["line"]: clause for row in cited for clause in row["clauses"]}.values()))
            == _wire(source["clauses"]))


def attached(record, signatures, histories, trace, index, *, catalog):
    scope = record["context"]
    prior = record["prefix"]
    steps = trace["steps"][:index + 1]
    count = len(prior["steps"])
    if (catalog is None or record.get("format") != PROTOCOL
            or any(signatures.get(name) != signature for name, signature in scope["declarations"].items())
            or _wire(scope["construct"]) != _wire(trace.get("construct", {"args": [], "kwargs": {}}))
            or _wire(scope["steps"]) != _wire([{key: value for key, value in step.items() if key != "expect"}
                                              for step in public(steps)])):
        return None
    for history in histories:
        if len(history["steps"]) < count or _wire(prefix_basis(history, count)) != _wire(prior):
            continue
        question = {"prefix": scope["steps"][:-1], "call": scope["steps"][-1]}
        return current(record, signatures, catalog, {**history, "steps": history["steps"][:count]}, question)
    return None
