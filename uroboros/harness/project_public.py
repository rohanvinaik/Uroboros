"""Bind authored project returns to the translator, public child and assembly.

`declared` binds from the original export directive when one is available.
`construction` derives the child contract from its independently confirmed
declaration. The caller retains the unaugmented contract as design authority.
`projection` is the same public-only constraint sent to translators and
reviewers. It licenses a public check and supplies no helper judgment.
"""

from copy import deepcopy

from ..semantics.predicates import Apply, Outcome, Var
from ..semantics.read import read
from . import authoring, build, contract, line, semantic_public

CONTRADICTED = "project:semantic_probe_contradicted"


def _prepare(frame, name, parameter, returns):
    declaration = f"{name}({parameter}: str) -> {returns}"
    return semantic_public.prepare(frame, {name: declaration}, mode="project")


def declared(frame, reading):
    if reading["status"] == "identified":
        return _prepare(frame, reading["name"], reading["parameter"], reading["return_type"])
    return None


def proposed(frame, public):
    return _prepare(frame, public["name"], public["parameter"], public["return_type"])


def prepare(frame, unit, cli):
    name = cli["function"]
    return semantic_public.prepare(frame, {name: line.public_declarations(unit)[name]}, mode="project")


def projection(frame, prepared):
    scope = "These authored obligations apply to the exported Python callable. They do not define any helper in isolation."
    if prepared is None:
        return {"scope": scope, "standing": "awaiting_public_declaration", "authority": frame.get("authority"),
                "contract": frame.get("contract"), "probes": frame.get("probes")}
    return {
        "scope": scope, "standing": prepared["pending"] or prepared["code"],
        "authority": frame.get("authority"), "basis": prepared.get("authority_basis"),
        "checks": [{key: check[key] for key in ("id", "execution", "allowed", "supports")}
                   for check in prepared["checks"]],
        "residuals": prepared["residuals"],
    }


def construction(frame, unit, cli):
    prepared = prepare(frame, unit, cli)
    if prepared["code"] != "semantic_public:ready":
        return None, prepared
    augmented, tests, residuals = line.with_public_checks(unit, build._construction_checks(prepared))
    if prepared["pending"] is not None:
        augmented = {**augmented, contract.PUBLIC_AUTHORITY_PENDING: {
            "basis": prepared["authority_basis"], "code": prepared["pending"],
            "findings": [row for row in prepared["residuals"] if row["code"] in semantic_public.PENDING_CODES],
        }}
    verdict = contract.contract_verdict(augmented)
    if verdict != "ok":
        residuals.append({"code": "semantic_public:derived_contract", "detail": verdict})
    receipt = {**prepared, "lowered": tests, "original_contract": contract.contract_digest(unit)}
    if residuals:
        return None, {**receipt, "code": "semantic_public:unavailable", "residuals": [*receipt["residuals"], *residuals]}
    return augmented, {**receipt, "construction_contract": contract.contract_digest(augmented)}


def integration_unit(unit, prepared):
    """The independent public observer executes the projected tests at their export."""
    public = prepared["seated"]["declarations"]
    assertions = [item for check in prepared["lowered"] for item in check["tests"].values()]
    unit = deepcopy(unit)
    for name, kind, node, _ in contract.elements(unit):
        if kind == "function" and name in public and "derived" in node["intent_test"]:
            tests = node["intent_test"]["derived"]
            node["intent_test"]["derived"] = [
                test for test in tests if test not in assertions
            ]
    return unit


def revision(previous):
    """Project the latest reached contradiction while keeping its causal scope."""
    if not previous or previous[-1]["code"] != CONTRADICTED:
        return None
    last = previous[-1]
    if "public_observation" in last:
        surface, observed = "assembled_public_callable", last["public_observation"]
    elif "public_child_observation" in last:
        surface, observed = "child_public_callable", last["public_child_observation"]
    else:
        return None
    return {
        "design": last["identity"], "surface": surface, "observation": observed,
        "scope": "Revise the design to meet the public obligation. The observation does not locate any helper fault.",
    }


def scoped(authority, target, basis=None):
    """Keep the export obligation at its boundary unless its reviewed call transfers it."""
    public = basis["choice"]["public"]["name"] if basis is not None else None
    if target == public:
        return authority
    scope = {
        "scope": "The public obligation remains at the exported Python callable.",
        "standing": "outside_helper_scope", "export_authority": authority["standing"],
        "basis": authority.get("basis"), "target": target,
    }
    if basis is None or basis["standing"] != "reviewed":
        return scope
    functions = {row["name"]: row for row in basis["functions"]}
    export, helper = functions[public], functions[target]
    prose = export["prose"]
    reading = read(prose, {"inputs": export["inputs"], "functions": list(functions)})
    if reading.premises is None:
        return scope
    clauses = [claim for claim in reading.claims if claim.commitment == "obligation"
               and target in authoring._applied(claim.predicate)]
    if not clauses:
        return scope
    scope.update(standing="reviewed_public_dependency", clauses=[prose[slice(*claim.span)] for claim in clauses])
    # Only an unconditional return of the exact unary call transfers the
    # public return directly. A transform supplies context without a helper label.
    if len(reading.claims) != 1 or len(clauses) != 1 or reading.premises["rules"]:
        return scope
    predicate = clauses[0].predicate
    name, = export["inputs"]
    if (isinstance(predicate, Outcome) and predicate.value == Apply(target, (Var(name, "str"),))
            and list(helper["inputs"].values()) == ["str"] and helper.get("returns") == export["returns"]
            and "checks" in authority):
        parameter, = helper["inputs"]
        scope.update(standing="reviewed_identity_dependency", argument={name: parameter},
                     export_checks=authority["checks"])
    return scope
