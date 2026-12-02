"""Derive a contract from framed prose, then teach it after independent confirmation.

Frozen interfaces (the autonomous-project pass in docs/ARCHITECTURE.md):

``draft(spec, author)`` reads ``spec = {path, doc, functions: [{name, prose, inputs, returns?}]}``.
An explicit return type (int or str) becomes a Python annotation on the draft and finalized function.
Names and parameter types are declared; the semantic platform reads every function's
whole prose. ``author`` is the existing typed person/model identity. The result is
``{outcome: drafted|refused, contract: dict|None, residuals: list, readings: list}``.
Each reading retains the semantic trace, refused spans and non-bearing spans. A draft
has proposed premises, no invented tests and no confirmation. It is NOT runnable.
Applied declared functions determine dependencies; the existing contract tree decides
whether those dependencies can be represented.

``finalize(confirmed_draft)`` takes the contract itself, after an independent caller
has confirmed each function through ``premises.confirm``. It returns
``{outcome: written|refused, contract: dict|None, residuals: list, derivations: list, readings: dict}``.
The readings map records each comparison performed at the final prose gate, keyed by qualified name.
Real intent tests and both signs of coverage are derived from those confirmed premises.
Finite rules fix their predicates and outcomes and emit filled code. A confirmed
definition or an independently typed returned value leaves an expression hole,
preceded by fixed refusal guards where stated. An applicable effect can require
opening the body so the writer can realize both the return and the effect.
Unexpressed obligations and unsupported or partial scaffolds retain a named
residual. No model is called here and no file is written.

A successful finalization checks fixed syntax against the AST grammar, policy and
declared scope, then passes the existing seat, contract verdict and authoring gate.
Confirmation, semantic refusals, teaching failures and gate findings retain
their own codes. No sample, fixture, reference implementation or authored form is
looked up. A new body remains subject to the ordinary line and Detective verification.
"""

from __future__ import annotations

import ast
import copy
import keyword
import re
from pathlib import PurePosixPath
from typing import cast

from uroboros.semantics import read
from uroboros.semantics.predicates import OPERAND_FIELDS, Apply

from . import contract as contracts
from . import operation_roles, premises, teaching


def _residual(code: str, detail: object, function: str | None = None) -> dict:
    return {"code": code, "detail": detail, **({"function": function} if function else {})}


def _name(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(contracts._IDENT, value) is not None and not keyword.iskeyword(value)


def _path(value: object) -> bool:
    pattern = contracts.contract_schema()["properties"]["path"]["pattern"]
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None and all(_name(p) for p in PurePosixPath(value).with_suffix("").parts)


def _spec_findings(spec: object, author: object) -> list:
    """Check the public frame, using the contract writer's path/name/type policy."""
    if not contracts._identity_ok(author):
        return [_residual("authoring:identity", "author must be a typed person/model identity")]
    if not isinstance(spec, dict) or set(spec) != {"path", "doc", "functions"}:
        return [_residual("authoring:spec", "expected path, doc and functions")]
    if not _path(spec["path"]):
        return [_residual("authoring:path", "path must name a relative Python module")]
    if not isinstance(spec["doc"], str) or not spec["doc"].strip():
        return [_residual("authoring:doc", "module prose is required")]
    if not isinstance(spec["functions"], list) or not spec["functions"]:
        return [_residual("authoring:functions", "at least one framed function is required")]
    names: set = set()
    for function in spec["functions"]:
        if not isinstance(function, dict) or set(function) - {"returns", "operation"} != {"name", "prose", "inputs"}:
            return [_residual("authoring:function", "expected name, prose and inputs, with optional returns and operation")]
        name = function["name"]
        if not _name(name):
            return [_residual("authoring:name", "function name must be a Python identifier")]
        if name in names:
            return [_residual("name_clash:" + name, "function names must be unique", name)]
        names.add(name)
        if "returns" in function and function["returns"] not in ("int", "str"):
            return [_residual("authoring:returns", "a declared return type must be int or str", name)]
        if not isinstance(function["prose"], str) or not function["prose"].strip():
            return [_residual("authoring:prose", "complete function prose is required", name)]
        inputs = function["inputs"]
        if not isinstance(inputs, dict) or not inputs or any(not _name(k) or not isinstance(v, str) or v not in contracts.PREMISE_TYPES for k, v in inputs.items()):
            return [_residual("authoring:inputs", "inputs must map identifiers to premise types", name)]
    return []


def _signature(inputs: dict, returns: str | None = None) -> dict:
    args = [{"arg": name, **({"annotation": {"_type": "Name", "id": kind, "ctx": "Load"}} if kind != "any" else {})} for name, kind in inputs.items()]
    annotation = {"_type": "Name", "id": returns, "ctx": "Load"} if returns is not None else None
    return {"args": {"args": args}, "returns": annotation, "decorator_list": []}


def _template(signature: dict, guards: list | None = None, *, body: bool = False) -> dict:
    if body:
        return {"signature": signature, "code": {"$slot": "body"}, "choices": {}, "holes": {"body": "body"}}
    return {"signature": signature, "code": [*(guards or []), {"_type": "Return", "value": {"$slot": "result"}}], "choices": {}, "holes": {"result": "expr"}}


def _applied(predicate: object) -> set:
    """Declared dependency applications in a typed semantic predicate, never words."""
    names = {predicate.callee} if isinstance(predicate, Apply) else set()
    for field in OPERAND_FIELDS.get(type(predicate).__name__, ()):
        value = getattr(predicate, field)
        for child in value if isinstance(value, tuple | list) else (value,):
            names.update(_applied(child))
    return names


def draft(spec: object, author: object, *, reading_prose: dict[str, str] | None = None,
          source_links: dict[str, list] | None = None) -> dict:
    """Read complete framed prose into proposed premises and a non-runnable contract."""
    findings = _spec_findings(spec, author)
    readings: list = []
    if findings:
        return {"outcome": "refused", "contract": None, "residuals": findings, "readings": readings}
    spec = cast(dict, spec)  # _spec_findings admits only the complete frame mapping.
    names = [function["name"] for function in spec["functions"]]
    body = []
    for function in spec["functions"]:
        name = function["name"]
        text = (reading_prose or {}).get(name, function["prose"])
        reading = read(text, {"inputs": function["inputs"], "functions": names}, source_links=(source_links or {}).get(name, ()))
        lowered = operation_roles.lower_from_frame(function) if "operation" in function else None
        report = {"function": name, "trace": reading.trace, "refused": list(reading.refused), "non_bearing": list(reading.non_bearing)}
        if lowered is not None:
            report["operation"] = {"status": "refused", "code": lowered} if isinstance(lowered, str) else {"status": "lowered", "kind": function["operation"]["kind"]}
        readings.append(report)
        if isinstance(lowered, str):
            findings.append(_residual(lowered, "the declared operation could not be lowered", name))
            continue
        selected = lowered["premises"] if lowered is not None else reading.premises
        if selected is None:
            findings.extend(_residual("semantics:" + span["why"], span, name) for span in reading.refused)
            if not reading.refused:
                findings.append(_residual("semantics:no_premises", "the reading states no executable obligation", name))
            continue
        applied = set().union(*(_applied(claim.predicate) for claim in reading.claims))
        if lowered is not None and any(other in applied for other in names):
            findings.append(_residual("authoring:operation:dependencies", "the declared operation does not authorize the named applications", name))
            continue
        selected = copy.deepcopy(selected)
        node = {
            "function": name, "doc": {"prose": function["prose"], "operations": []},
            "intent_test": {"source": None, "covers": [], "never": []},
            "objects": [], "combines": [other for other in names if other in applied],
            "premises": {**selected, "authored": copy.deepcopy(author)},
            "signature": None, "code": None, "ast_template": _template(_signature(function["inputs"], function.get("returns"))),
        }
        if reading.source_links:
            node["doc"]["premise_source_links"] = reading.source_links
        domain = lowered["domain"] if lowered is not None else reading.domain
        if domain is not None:
            node["domain"] = domain
        body.append(node)
    contract = None
    if not findings:
        module = ".".join(PurePosixPath(spec["path"]).with_suffix("").parts)
        status, contract = contracts.seat_contract({
            "format": contracts.FORMAT, "path": spec["path"], "doc": spec["doc"],
            "imports": [], "objects": [], "body": body,
            "test_imports": [f"from {module} import {', '.join(names)}"],
        })
        if status != "ok":
            findings.append(_residual(status, "declared applications do not fit the contract dependency tree"))
        else:
            for qualname in contracts.call_order(contract):
                compiled = premises.compile_premises(contract, qualname)
                if isinstance(compiled, str):
                    findings.append(_residual(compiled, "the derived premises do not compile", qualname))
    return {"outcome": "refused" if findings else "drafted", "contract": None if findings else contract, "residuals": findings, "readings": readings}


def _guard(conditions: list, statement: ast.stmt) -> ast.stmt:
    """The conjunction stated in a finite rule; no unstated fallback is added."""
    if not conditions:
        return statement
    expression = " and ".join(f"{name} {op} {value!r}" for name, op, value in conditions)
    return ast.If(test=ast.parse(expression, mode="eval").body, body=[statement], orelse=[])


def _refusal_guards(relations: list, *, instantiate: bool = False) -> list[ast.If]:
    """Lower independently established exception conditions into fixed statements."""
    guards = []
    for relation in relations:
        refusal = relation["refusal"]
        if refusal is None:
            continue
        exception: ast.expr = ast.Name(id=refusal["exception"], ctx=ast.Load())
        if instantiate:
            exception = ast.Call(func=exception, args=[], keywords=[])
        guard = ast.parse(refusal["cond"], mode="eval").body
        guards.append(ast.If(test=guard, body=[ast.Raise(exc=exception, cause=None)], orelse=[]))
    return guards


def _scaffold(compiled: dict) -> tuple:
    """Lower the confirmed return, refusal and effect roles into Python cells."""
    relations, rules = compiled["relations"], compiled["rules"]
    operation = operation_roles.least_sufficient_count(compiled) or operation_roles.lower_median(compiled)
    if operation is not None:
        status, guards = contracts.json_from_ast(_refusal_guards(relations, instantiate=True))
        return status, {"kind": operation["operation"], "guards": guards}
    guards = _refusal_guards(relations)
    definitions = [r for r in relations if r["defines"] is not None]
    properties = [r for r in relations if r["defines"] is None and r["refusal"] is None]
    typed_return = any(r.get("result_type") and not r["when"] for r in properties)
    if definitions:
        if rules:
            return "authoring:mixed_scaffold", {"detail": "finite rules combined with defining relations are not scaffolded"}
        if not any(not r["when"] and r["open"] is None for r in definitions):
            return "authoring:partial_definition", {"premises": [r["id"] for r in definitions]}
    if any(r["effect"] for r in properties) and (definitions or typed_return or rules):
        return "ok", {"kind": "relational_body", "guards": []}
    if definitions or (typed_return and not rules):
        status, code = contracts.json_from_ast(guards)
        kind = "refusal_definition" if guards else "definition"
        return status, {"kind": kind if definitions else "typed_properties", "guards": code}
    unsupported = [r["id"] for r in properties if "result_type" not in r]
    if unsupported:
        return "authoring:unsupported_property", {"premises": unsupported}
    if not rules:
        return "authoring:missing_definition", {"detail": "refusal alone leaves the returned result open"}
    statements: list[ast.stmt] = list(guards)
    for rule in rules:
        kind, _, value = rule["then"].partition(":")
        statement = ast.Return(value=ast.parse(value, mode="eval").body) if kind == "returns" else ast.Raise(exc=ast.Name(id=value, ctx=ast.Load()), cause=None)
        statements.append(_guard(rule["when"], statement))
    status, code = contracts.json_from_ast(statements)
    return status, {"kind": "finite_rules", "code": code}


def _delegated_call(compiled: dict) -> ast.Call | None:
    """Find a refusal relation and result definition over the very same direct call."""
    if compiled["rules"] or len(compiled["relations"]) != 2:
        return None
    refusal = next((relation["refusal"] for relation in compiled["relations"] if relation["refusal"]), None)
    definition = next((relation for relation in compiled["relations"] if relation["defines"] is not None), None)
    if refusal is None or definition is None or definition["when"] or definition["open"] is not None:
        return None
    if refusal["exception"] != "ValueError":
        return None
    condition = ast.parse(refusal["cond"], mode="eval").body
    result = ast.parse(definition["defines"], mode="eval").body
    if not isinstance(condition, ast.Call) or not isinstance(condition.func, ast.Name) or condition.func.id != "refuses":
        return None
    if not isinstance(result, ast.Call) or not isinstance(result.func, ast.Name):
        return None
    if condition.keywords or result.keywords or not all(isinstance(arg, ast.Name) and arg.id in compiled["inputs"] for arg in result.args):
        return None
    if [ast.dump(arg) for arg in condition.args] != [ast.dump(arg) for arg in [result.func, *result.args]]:
        return None
    return result


def _delegation(contract: dict, qualname: str, compiled: dict) -> tuple | None:
    """Fix a direct delegation only when the confirmed child owns the named exception."""
    call = _delegated_call(compiled)
    if call is None or not isinstance(call.func, ast.Name):
        return None
    name = call.func.id
    issue = ("authoring:delegate_unwarranted", {"helper": name, "exception": "ValueError"})
    if name not in contracts.callees(contract).get(qualname, ()):
        return issue
    target = qualname + "." + name
    callee = premises.compile_premises(contract, target)
    node = contracts._find(contract, target)[0]
    if isinstance(callee, str) or premises.state(contract, target) != "known" or node.get("domain") is not None:
        return issue
    arguments = [compiled["inputs"][arg.id] for arg in call.args if isinstance(arg, ast.Name)]
    if arguments != list(callee["inputs"].values()):
        return issue
    exceptions = {r["refusal"]["exception"] for r in callee["relations"] if r["refusal"]}
    exceptions |= {r["then"].removeprefix("raises:") for r in callee["rules"] if r["then"].startswith("raises:")}
    if exceptions != {"ValueError"}:
        return issue
    status, code = contracts.json_from_ast([ast.Return(value=call)])
    return status, {"kind": "delegated_refusal", "code": code}


def _confirmed_nodes(contract: object) -> tuple:
    """Read the deliberately incomplete draft without treating absent tests as tests."""
    if not isinstance(contract, dict) or not isinstance(contract.get("body"), list) or not contract["body"]:
        return [], [_residual("authoring:draft", "expected a seated contract with functions")]
    if contract.get("format") != contracts.FORMAT:
        return [], [_residual("authoring:draft", "unknown contract format")]
    if not _path(contract.get("path")):
        return [], [_residual("authoring:path", "path must name a relative Python module")]
    pending, names = list(contract["body"]), set()
    while pending:
        node = pending.pop()
        if not isinstance(node, dict) or not _name(node.get("function")) or not isinstance(node.get("functions"), list):
            return [], [_residual("authoring:draft", "only the framed function tree is supported")]
        name = node["function"]
        if name in names:
            return [], [_residual("name_clash:" + name, "function names must be unique", name)]
        names.add(name)
        if not isinstance(node.get("doc"), dict) or not isinstance(node["doc"].get("prose"), str):
            return [], [_residual("authoring:draft", "function prose is required", name)]
        pending.extend(node["functions"])
    try:
        order = contracts.call_order(contract)
    except (KeyError, TypeError, AttributeError):
        return [], [_residual("authoring:draft", "malformed function tree")]
    if not order:
        return [], [_residual("authoring:draft", "at least one function is required")]
    compiled_nodes, findings = [], []
    for qualname in order:
        try:
            compiled = premises.compile_premises(contract, qualname)
        except (KeyError, TypeError, AttributeError, ValueError):
            findings.append(_residual("authoring:draft", "malformed premises", qualname))
            continue
        if isinstance(compiled, str):
            findings.append(_residual(compiled, "premises do not compile", qualname))
            continue
        state = premises.state(contract, qualname)
        if state != "known":
            findings.append(_residual(premises.UNCONFIRMED, state, qualname))
        elif compiled["unexpressed"]:
            findings.append(_residual("authoring:unexpressed", compiled["unexpressed"], qualname))
        else:
            compiled_nodes.append((qualname, compiled))
    return compiled_nodes, findings


def _reseat(contract: dict) -> tuple:
    """Seat again without discarding the finite bodies already settled by premises."""
    filled = {contracts._find(contract, q)[0]["function"]: contracts._find(contract, q)[0] for q in contracts.call_order(contract)}
    form = contracts.seat_form(contract)
    for node in form["body"]:
        original = filled[node["function"]]
        node["signature"] = copy.deepcopy(original.get("signature"))
        node["code"] = copy.deepcopy(original.get("code"))
    return contracts.seat_contract(form)


def _scaffold_finding(contract: dict, qualname: str, scaffold: dict) -> list:
    """Fixed syntax must obey the same executable scope and policy as an open reply."""
    scopes = contracts._hole_scopes(contract, qualname)
    if "result" not in scopes:
        return [_residual("authoring:draft", "expected the draft's result expression cell", qualname)]
    code = scaffold.get("code", scaffold.get("guards"))
    status, tree = contracts.ast_from_json(code, "stmt", "*", contracts.BODY_EXCLUDES)
    if status != "ok":
        return [_residual(status, "derived scaffold is outside the AST grammar", qualname)]
    breaches = contracts._policy_breaches([tree])
    if breaches:
        return [_residual("authoring:scaffold_policy", breaches, qualname)]
    offender = contracts._scope_breach(scopes["result"], tree)
    return [_residual("authoring:scaffold_scope", offender, qualname)] if offender else []


def finalize(confirmed_draft: object, *, derive_public: bool = False) -> dict:
    """Derive executable obligations only after each function is independently confirmed."""
    compiled_nodes, findings = _confirmed_nodes(confirmed_draft)
    derivations: list = []
    result = {"outcome": "refused", "contract": None, "residuals": findings, "derivations": derivations, "readings": {}}
    if findings:
        return result
    contract = copy.deepcopy(cast(dict, confirmed_draft))  # _confirmed_nodes checked the seated mapping.
    if derive_public:
        result["public_frames"] = []
    for qualname, compiled in compiled_nodes:
        node = contracts._find(contract, qualname)[0]
        status, scaffold = _delegation(contract, qualname, compiled) or _scaffold(compiled)
        if status != "ok":
            findings.append(_residual(status, scaffold, qualname))
            continue
        scoped = _scaffold_finding(contract, qualname, scaffold)
        if scoped:
            findings.extend(scoped)
            continue
        annotation = node["ast_template"]["signature"].get("returns")
        returns = annotation.get("id") if isinstance(annotation, dict) else None
        signature = _signature(compiled["inputs"], returns)
        if annotation != signature["returns"] or returns not in (None, "int", "str"):
            findings.append(_residual("authoring:returns", "unsupported draft return annotation", qualname))
            continue
        if scaffold["kind"] in ("finite_rules", "delegated_refusal"):
            node["signature"], node["code"] = signature, scaffold["code"]
            node.pop("ast_template", None)
        else:
            node["signature"], node["code"] = None, None
            node["ast_template"] = _template(signature, scaffold["guards"], body=scaffold["kind"] == "relational_body")
        taught = teaching.derive(contract, qualname)
        if isinstance(taught, str):
            findings.append(_residual(taught, "teaching did not produce executable obligations", qualname))
            continue
        derivations.append({"function": qualname, "kind": scaffold["kind"], "premise_digest": taught["digest"], "premises": [p["id"] for p in [*compiled["rules"], *compiled["relations"]]], "skipped": taught["skipped"]})
        if derive_public:
            from . import module_semantics

            result["public_frames"].extend(module_semantics.frames(contract, compiled, taught))
        if any(taught["skipped"].values()):
            findings.append(_residual("authoring:teaching_residual", taught["skipped"], qualname))
            continue
        if returns is not None:
            type_finding = teaching.return_type_finding(taught, returns)
            if type_finding is not None and type_finding["code"] == "teaching:return_type_unobserved":
                unconditional = {r["id"] for r in compiled["relations"] if r.get("result_type") == returns and not r["when"]}
                if any(t["premise"] in unconditional and t.get("result_type") == returns and t["cases"] for t in taught["tests"]):
                    type_finding = None
            if type_finding is not None:
                findings.append({"function": qualname, **type_finding})
                continue
        status, coverage = teaching.operations(contract, qualname, taught)
        if status != "ok":
            findings.append(_residual(status, "teaching did not cover both signs of intent", qualname))
            continue
        covers = coverage["covers"] + coverage["never"]
        source = teaching.render(taught)
        node["intent_test"] = {"source": source, "covers": covers}
        node.pop("writer_test_view", None)
        if scaffold["kind"] in ("least_sufficient_count", "lower_median"):
            sample = teaching.writer_sample(taught, source)
            if sample is not None:
                node["writer_test_view"] = sample
        node["doc"]["operations"] = [{"category": c["category"], "what": c["subject"]} for c in covers]
    if findings:
        return result
    status, contract = _reseat(contract)
    if status == "ok":
        status = contracts.contract_verdict(contract)
    if status != "ok":
        findings.append(_residual(status, "derived contract failed structural admission"))
        return result
    findings.extend(premises.authoring_gate(contract, readings=result["readings"]))
    if findings:
        return result
    return {**result, "outcome": "written", "contract": contract}

