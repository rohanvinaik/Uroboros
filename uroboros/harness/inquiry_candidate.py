"""Convert an observed source's exact function body to an unverified code proposal.

``select(unit, qualname, report, *, rejected=())`` is pure and returns
``{status: proposed|unavailable, reply, contract, provenance, residuals}``.
Only an open template with one whole-body hole and no choices is supported.
The report must match the current unit/function basis and pass inquiry._knowledge.
Successful compile facts and returned execute facts in that basis and runtime
scope are candidates. Compilation establishes syntax only: it supplies neither a
runtime observation nor a behavioral rule. Provenance records ``operation`` and
``observation_status``. The observed fact is unchanged; the construction remains
proposed until the ordinary line and admission checks pass.

The newest suitable fact wins. Its exact source is parsed, never executed here.
It must contain one top-level target definition with identical parameter names,
kinds and defaults. The original exact signature supplies annotations and returns.
Nested definitions, classes, lambdas, decorators, imports and global/nonlocal are
unsupported. Current inquiry execution policy and ordinary fill remain mandatory.

Only local Name bindings outside the body's existing write scope are renamed,
bijectively into unused names already in that scope. Parameters, free/global
reads, attributes, constants and alias relationships remain unchanged. Experiment
assertions outside the definition and observed values are never made into tests.
Exact typed rejected replies are skipped. Every returned contract is an ordinary
unverified proposal; the caller must run the existing line and admission path.
No authority, premise, test, declaration or scope is widened by this bridge.
"""

from __future__ import annotations

import ast
import copy

from uroboros.harness import contract as contracts
from uroboros.harness import inquiry, repair


def _unavailable(code, residuals=(), **details):
    return {"status": "unavailable", "reply": None, "contract": None, "provenance": None,
            "residuals": [*residuals, {"code": code, **details}]}


def _frame(unit, qualname):
    verdict = contracts.contract_verdict(unit)
    if verdict != "ok":
        return "inquiry_candidate:contract_invalid", {"detail": verdict}
    node, kind, _ = contracts._find(unit, qualname)
    if kind != "function":
        return "inquiry_candidate:unknown_target", {}
    template = node.get("ast_template")
    if not isinstance(template, dict):
        return "inquiry_candidate:body_shape", {}
    holes = template.get("holes")
    if not isinstance(holes, dict) or len(holes) != 1 or template.get("choices"):
        return "inquiry_candidate:body_shape", {}
    hole, kind = next(iter(holes.items()))
    if kind != "body" or repair.candidate_key(template.get("code")) != repair.candidate_key({"$slot": hole}):
        return "inquiry_candidate:body_shape", {}
    if node.get("code") is not None:
        return "inquiry_candidate:already_filled", {}
    signature = template.get("signature")
    if contracts._signature_verdict(signature) != "ok":
        return "inquiry_candidate:signature_unfixed", {}
    scope = contracts._hole_scopes(unit, qualname).get(hole)
    if not isinstance(scope, dict):
        return "inquiry_candidate:scope_unavailable", {}
    args = contracts.ast_from_json(signature["args"], "arguments")[1]
    return "ready", {"node": node, "hole": hole, "signature": signature, "args": args, "scope": scope}


def _argument_key(arguments):
    copied = copy.deepcopy(arguments)
    for node in ast.walk(copied):
        if isinstance(node, ast.arg):
            node.annotation = None
            node.type_comment = None
    return ast.dump(copied, include_attributes=False)


def _body(source, target, frame):
    if len(source) > inquiry.MAX_SOURCE:
        return "inquiry_candidate:source_limit", None
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return "inquiry_candidate:source_syntax", None
    definitions = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if len(definitions) != 1 or not isinstance(definitions[0], ast.FunctionDef):
        return "inquiry_candidate:definition_shape", None
    definition = definitions[0]
    if definition.name != target:
        return "inquiry_candidate:target_mismatch", None
    if definition.decorator_list or getattr(definition, "type_params", ()):
        return "inquiry_candidate:definition_shape", None
    banned = (ast.ClassDef, ast.Lambda, ast.Global, ast.Nonlocal, ast.Import, ast.ImportFrom)
    for node in ast.walk(tree):
        if isinstance(node, banned) or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node is not definition:
            return "inquiry_candidate:binding_scope", None
    if _argument_key(definition.args) != _argument_key(frame["args"]):
        return "inquiry_candidate:signature_mismatch", None
    policy = inquiry.execution_policy(source)
    if policy != "admitted":
        return "inquiry_candidate:execution_policy:" + policy, None
    return "ready", definition.body


def _rename(body, frame):
    """One injective renaming within the function's sole supported binding scope."""
    nodes = [node for statement in body for node in ast.walk(statement)]
    names = {node.id for node in nodes if isinstance(node, ast.Name)}
    parameters = contracts._arg_names(frame["args"])
    scope = frame["scope"]
    local = list(dict.fromkeys(node.id for node in nodes
                               if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del))
                               and node.id not in parameters and node.id not in scope["write"]))
    available = sorted(set(scope["write"]) - names - parameters - set(scope["read"]) - set(scope["call"]))
    if len(available) < len(local):
        return "inquiry_candidate:local_capacity", None, {}
    mapping = dict(zip(local, available))

    class Rename(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in mapping:
                return ast.copy_location(ast.Name(id=mapping[node.id], ctx=node.ctx), node)
            return node

    return "ready", [Rename().visit(copy.deepcopy(statement)) for statement in body], mapping


def _candidate(unit, qualname, fact, frame):
    code, body = _body(fact["source"], qualname.rsplit(".", 1)[-1], frame)
    if code != "ready":
        return code, None
    code, body, mapping = _rename(body, frame)
    if code != "ready":
        return code, None
    code, encoded = contracts.json_from_ast(body)
    if code != "ok":
        return "inquiry_candidate:body_encoding:" + code, None
    reply = {"holes": {frame["hole"]: encoded}}
    code, filled = contracts.fill(unit, qualname, reply)
    if code != "filled":
        return "inquiry_candidate:fill:" + code, None
    return "proposed", {"reply": reply, "contract": filled, "local_names": mapping}


def select(unit, qualname, report, *, rejected=()):
    """Return an exact source-derived fill proposal, or named unavailable evidence."""
    try:
        repair.candidate_key(unit)
        repair.candidate_key(report)
        if type(qualname) is not str or not qualname or not isinstance(rejected, (list, tuple)):
            return _unavailable("inquiry_candidate:input_invalid")
        exclusions = {repair.candidate_key(reply) for reply in rejected}
        code, frame = _frame(unit, qualname)
        if code != "ready":
            return _unavailable(code, **frame)
        if not isinstance(report, dict) or not isinstance(report.get("runtime"), dict):
            return _unavailable("inquiry_candidate:report_invalid")
        runtime = report["runtime"]
        basis = inquiry._digest({"contract": unit, "function": qualname, "runtime": runtime})
        if report.get("basis") != basis:
            return _unavailable("inquiry_candidate:basis_changed")
        knowledge = inquiry._knowledge(report, basis, runtime)
        if isinstance(knowledge, str):
            return _unavailable(knowledge)
        residuals = []
        for fact in reversed(knowledge["facts"]):
            evidence = {"experiment": fact["experiment"]}
            if fact["basis"] != basis:
                residuals.append({"code": "inquiry_candidate:fact_basis_changed", **evidence})
                continue
            operation, status = fact["operation"], fact["observation"]["status"]
            if (operation, status) not in (("compile", "compiled"), ("execute", "returned")):
                code = "not_compiled" if operation == "compile" else "not_returned_execute"
                residuals.append({"code": "inquiry_candidate:" + code, **evidence})
                continue
            code, candidate = _candidate(unit, qualname, fact, frame)
            if code != "proposed":
                residuals.append({"code": code, **evidence})
                continue
            if repair.candidate_key(candidate["reply"]) in exclusions:
                residuals.append({"code": "inquiry_candidate:rejected", **evidence})
                continue
            return {"status": "proposed", "reply": candidate["reply"], "contract": candidate["contract"],
                    "provenance": {"kind": "inquiry_body", "standing": "proposed", "function": qualname,
                                   "operation": operation, "observation_status": status,
                                   "basis": basis, "scope": report["scope"], "runtime": copy.deepcopy(runtime),
                                   **evidence, "source": fact["source"], "origin": copy.deepcopy(fact.get("provenance")),
                                   "assumption_refs": copy.deepcopy(fact["assumption_refs"]),
                                   "local_names": candidate["local_names"]}, "residuals": residuals}
        return _unavailable("inquiry_candidate:no_candidate", residuals)
    except (KeyError, TypeError, ValueError, RecursionError, AttributeError) as exc:
        return _unavailable("inquiry_candidate:input_invalid", error=type(exc).__name__)
