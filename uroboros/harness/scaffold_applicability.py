"""Bounded structural witnesses against an unchanged confirmed contract.

``assess(unit, qualname, template) -> {status, code, basis, warrant}`` never
executes a candidate or changes its inputs. The first supported witness requires
a fixed first statement that unpacks each element of a direct string parameter
into two or three names, before any open hole can run. Its supported frame is one
ordinary positional-or-keyword parameter, declared ``str`` by current confirmed
premises, with no defaults, decorators, owned object initializers or nested
functions. Its exact builtin
string witness is ``'a'``. The existing domain interpreter must return exactly
True for that witness; unknown, false and missing domains do not authorize an
exclusion. The effective signature must agree with the supplied template.
The function's eager entry must also be fixed: Yield/YieldFrom in fixed code or
any finite choice prevents the warrant, including unreachable later statements.
Statement/body holes and fixed Global/Nonlocal declarations are unsupported in
this initial reader. Expression holes require the ordinary contract grammar to
exclude both Yield and YieldFrom recursively. Restricting only a hole's result
kind is insufficient: a nested yield can change the enclosing function into a
generator. These checks precede any domain or premise judgment and return named
unresolved states, never a derived exception for a generator call. Catalogue
expression grammars that exclude both constructors remain supported.

The second supported frame is one ordinary list parameter and the exact builtin
empty-list witness. A bounded fixed-path reader follows only assignments of
known literals/names, empty direct or builtin-sorted parameter loops without an
else suite, and a known return. It never executes, substitutes or reasons about
the contents of a skipped hole. A reached hole, unknown name, unsupported call or
statement leaves the path unresolved. Sorted requires an unshadowed builtin;
possible expression-hole bindings and fixed scope declarations cannot supply
that warrant. The trace records each fixed step, not a runtime observation.

Python string iteration yields one-character strings: the fixed tuple binding
therefore raises builtin ValueError before any hole for this witness. The warrant
labels this as a structural derivation, NOT a runtime observation. Only a fresh
``premises.decide_records`` contradiction against that derived outcome rules out
the template. Permitted exceptions, undecided premises and evaluator failures
never rule it out. The premise evaluator may run its existing bounded worker;
this module supplies no candidate code to that worker and retains its judgment.

``not_ruled_out`` means this reader found no contradictory warrant, not that the
scaffold is applicable or correct. ``unresolved`` names unsupported structure,
metadata, domain or unavailable judgment. Every valid-input basis binds the whole
unit, target, template and this reader's policy. The warrant is evidence for the
specific fixed prefix and witness, never a generalized failed-fill observation,
learning rule, correctness certificate or permission to change parent intent.
Historical catalogue expansion and compiler-binding reconstruction stay separate.
"""

from __future__ import annotations

import ast
import hashlib

from . import contract, premises, repair

POLICY: dict = {"format": "uroboros.scaffold-applicability/3", "witness": "a", "widths": [2, 3],
                "prefix": "first_direct_for", "frame": "single_ordinary_str", "domain": "exact_true",
                "holes": "expr_only", "entry_excludes": ["Yield", "YieldFrom", "Global", "Nonlocal"],
                "empty_path": {"witness": [], "frame": "single_ordinary_list",
                               "statements": ["Assign", "For", "Return"],
                               "expressions": ["empty_list", "literal", "known_name"],
                               "loops": ["parameter", "unshadowed_sorted_parameter"],
                               "binding_excludes": ["NamedExpr", "Import", "ImportFrom", "FunctionDef",
                                                    "AsyncFunctionDef", "ClassDef", "Lambda", "Match"]}}


def _result(status, code, basis=None, warrant=None):
    return {"status": status, "code": "scaffold:" + code, "basis": basis, "warrant": warrant}


def _constructors(value):
    """Read fixed syntax and all choice alternatives, without substituting a stub."""
    if isinstance(value, dict):
        own = {value["_type"]} if isinstance(value.get("_type"), str) else set()
        return own | set().union(*(_constructors(child) for child in value.values()))
    if isinstance(value, list):
        return set().union(*(_constructors(child) for child in value))
    return set()


def _entry_scope(template, rules):
    """Prove that open grammar cannot defer the fixed first statement to iteration."""
    fixed = _constructors([template.get("code"), template.get("choices", {})])
    generators = {"Yield", "YieldFrom"}
    if fixed & generators:
        return "generator_possible"
    if fixed & {"Global", "Nonlocal"}:
        return "binding_scope_unsupported"
    _status, holes, excluded, _results = rules
    if any(kind != "expr" for kind in holes.values()):
        return "hole_scope_unsupported"
    if holes and generators - set(excluded):
        return "generator_possible"
    return "eager"


def _prefix(template):
    """Read only a complete fixed iterable and target, never a hole's stub."""
    code = template.get("code")
    if not isinstance(code, list) or not code or not isinstance(code[0], dict) or code[0].get("_type") != "For":
        return None
    loop = code[0]
    iter_status, iterable = contract.ast_from_json(loop.get("iter"), "expr")
    target_status, target = contract.ast_from_json(loop.get("target"), "expr")
    if (iter_status != "ok" or target_status != "ok" or not isinstance(iterable, ast.Name)
            or not isinstance(iterable.ctx, ast.Load) or not isinstance(target, ast.Tuple)
            or not isinstance(target.ctx, ast.Store) or len(target.elts) not in POLICY["widths"]
            or any(not isinstance(item, ast.Name) or not isinstance(item.ctx, ast.Store) for item in target.elts)):
        return None
    return {"parameter": iterable.id, "width": len(target.elts), "path": ["code", 0, "target"]}


def _frame(node, template, prefix, input_kind="str"):
    """The small declaration shape whose argument is exactly the supplied literal."""
    signature = node.get("signature") or (node.get("ast_template") or {}).get("signature")
    if repair.candidate_key(signature) != repair.candidate_key(template.get("signature")):
        return None
    if not isinstance(signature, dict) or contract._signature_verdict(signature) != "ok":
        return None
    args = premises.parameters(node)
    if (args is None or len(args.args) != 1 or args.posonlyargs or args.kwonlyargs
            or args.vararg is not None or args.kwarg is not None or args.defaults
            or signature.get("decorator_list") or node.get("objects") or node.get("functions")):
        return None
    argument = args.args[0]
    if prefix is not None and argument.arg != prefix["parameter"]:
        return None
    if argument.annotation is not None and not (isinstance(argument.annotation, ast.Name) and argument.annotation.id == input_kind):
        return None
    return argument.arg


def _empty_scope(template, rules):
    """A skipped suite cannot introduce an unaccounted function-wide binding."""
    fixed = _constructors([template.get("code"), template.get("choices", {})])
    if fixed & set(POLICY["empty_path"]["binding_excludes"]):
        return "binding_scope_unsupported"
    _status, holes, excluded, _results = rules
    if holes and "NamedExpr" not in excluded:
        return "binding_scope_unsupported"
    return "fixed"


def _stores_name(value, name):
    """Find lexical Name bindings even in a fixed suite the witness skips."""
    if isinstance(value, list):
        return any(_stores_name(child, name) for child in value)
    if not isinstance(value, dict):
        return False
    if value.get("_type") == "Name" and value.get("id") == name and value.get("ctx") in ("Store", "Del"):
        return True
    if value.get("_type") == "ExceptHandler" and value.get("name") == name:
        return True
    return any(_stores_name(child, name) for child in value.values())


def _builtin_sorted(unit, template, parameter):
    """Prove the only supported call names the builtin, without resolving code."""
    if unit.get("imports") or unit.get("added_imports") or unit.get("objects") or parameter == "sorted":
        return False
    if any(node.get("function", node.get("class")) == "sorted" for node in unit["body"]):
        return False
    return not _stores_name([template["code"], template.get("choices", {})], "sorted")


def _known_value(encoded, env):
    """Read exact builtin values only; no evaluation of code or open syntax."""
    status, expression = contract.ast_from_json(encoded, "expr")
    if status != "ok":
        return "expression_unknown", None
    if isinstance(expression, ast.Name) and isinstance(expression.ctx, ast.Load) and expression.id in env:
        return "known", env[expression.id]
    if isinstance(expression, ast.List) and not expression.elts and isinstance(expression.ctx, ast.Load):
        return "known", []
    if isinstance(expression, ast.Constant) and type(expression.value) in (type(None), bool, int, str):
        return "known", expression.value
    return "expression_unknown", None


def _empty_iterable(encoded, parameter, env, sorted_is_builtin):
    """Recognize precisely a still-empty parameter or builtin sorted(parameter)."""
    status, expression = contract.ast_from_json(encoded, "expr")
    if status != "ok":
        return None
    route = "parameter"
    if isinstance(expression, ast.Call):
        if (not sorted_is_builtin or not isinstance(expression.func, ast.Name)
                or not isinstance(expression.func.ctx, ast.Load) or expression.func.id != "sorted"
                or len(expression.args) != 1 or expression.keywords):
            return None
        expression = expression.args[0]
        route = "builtin_sorted_parameter"
    if (not isinstance(expression, ast.Name) or not isinstance(expression.ctx, ast.Load)
            or expression.id != parameter or type(env[parameter]) is not list or env[parameter]):
        return None
    return route


def _loop_target(encoded):
    """Only fixed ordinary name bindings, never a target that could call code."""
    status, target = contract.ast_from_json(encoded, "expr")
    if status != "ok":
        return False
    if not isinstance(target, (ast.Name, ast.Tuple)):
        return False
    names = target.elts if isinstance(target, ast.Tuple) else [target]
    return (isinstance(target.ctx, ast.Store) and bool(names)
            and all(isinstance(name, ast.Name) and isinstance(name.ctx, ast.Store) for name in names))


def _empty_step(statement, path, parameter, env, sorted_is_builtin):
    """One fixed step; an empty loop's suite is never interpreted or filled."""
    if not isinstance(statement, dict):
        return "fixed_empty_path_unsupported", None
    kind = statement.get("_type")
    if kind == "For" and not statement.get("orelse"):
        if set(statement) - {"_type", "target", "iter", "body", "orelse", "type_comment"}:
            return "fixed_empty_path_unsupported", None
        route = _empty_iterable(statement.get("iter"), parameter, env, sorted_is_builtin)
        if _loop_target(statement.get("target")) and route is not None and statement.get("body"):
            return "next", {"path": path, "step": "empty_loop", "iterable": route, "iterations": 0}
    if kind == "Assign":
        if set(statement) - {"_type", "targets", "value", "type_comment"}:
            return "fixed_empty_path_unsupported", None
        status, targets = contract.ast_from_json(statement.get("targets"), "expr", "*")
        known, value = _known_value(statement.get("value"), env)
        if (status == "ok" and targets and known == "known"
                and all(isinstance(target, ast.Name) and isinstance(target.ctx, ast.Store) for target in targets)):
            names = [target.id for target in targets]
            env.update(dict.fromkeys(names, value))
            return "next", {"path": path, "step": "assign", "targets": names, "value": repr(value)}
    if kind == "Return" and not set(statement) - {"_type", "value"}:
        known, value = _known_value(statement.get("value"), env)
        if known == "known":
            return "returned", {"path": path, "step": "return", "value": repr(value)}
    return "fixed_empty_path_unsupported", None


def _empty_path(unit, template, parameter):
    """Derive a returned literal on [], or abstain at the first unknown step."""
    code = template.get("code")
    if not isinstance(code, list) or not code:
        return "fixed_empty_path_unsupported", None
    env, trace = {parameter: []}, []
    sorted_is_builtin = _builtin_sorted(unit, template, parameter)
    for index, statement in enumerate(code):
        state, step = _empty_step(statement, ["code", index], parameter, env, sorted_is_builtin)
        if step is None:
            return state, None
        trace.append(step)
        if state == "returned":
            return "derived", {"trace": trace, "observed": {"returns": step["value"]}}
    return "fixed_empty_path_unsupported", None


def _public_warrant(node, parameter, witness, record):
    """Read exact declaration-bound return obligations at the fixed input."""
    from .semantic_contract import _wire

    outcomes = [item for item in node["intent_test"].get("derived", ())
                if item["provenance"] == "premise"
                and item["witness"].get("semantic_probe")
                and item["witness"].get("allowed")
                and _wire(item["witness"].get("arguments")) == _wire({parameter: witness})]
    if "raises" in record["observed"]:
        return outcomes
    returned = ast.literal_eval(record["observed"]["returns"])
    return [item for item in outcomes if _wire(returned) not in map(_wire, item["witness"]["allowed"])]


def assess(unit, qualname, template):
    """Return a fresh, scoped warrant or an explicit reason no exclusion follows."""
    basis = None
    try:
        encoded = repair.candidate_key({"policy": POLICY, "contract": unit, "target": qualname, "template": template})
        basis = hashlib.sha256(encoded.encode()).hexdigest()
        if contract.contract_verdict(unit) != "ok" or not isinstance(qualname, str) or not qualname:
            return _result("unresolved", "contract_invalid", basis)
        node, kind, _ = contract._find(unit, qualname)
        if kind != "function":
            return _result("unresolved", "target_unknown", basis)
        rules = contract._template_rules(template)
        if not isinstance(template, dict) or rules[0] != "ok":
            return _result("unresolved", "template_invalid", basis)
        stated = node.get("premises")
        list_parameter = _frame(node, template, None, "list")
        empty_path = (list_parameter is not None and isinstance(stated, dict)
                      and stated.get("inputs") == {list_parameter: "list"})
        prefix = _prefix(template)
        if not empty_path and prefix is None:
            return _result("unresolved", "fixed_prefix_unsupported", basis)
        entry_scope = _entry_scope(template, rules)
        if entry_scope != "eager":
            return _result("unresolved", entry_scope, basis)
        parameter = list_parameter if empty_path else _frame(node, template, prefix)
        if parameter is None:
            return _result("unresolved", "frame_unsupported", basis)
        input_kind = "list" if empty_path else "str"
        if not isinstance(stated, dict) or stated.get("inputs") != {parameter: input_kind}:
            return _result("unresolved", "input_shape_unknown", basis)
        if empty_path and _empty_scope(template, rules) != "fixed":
            return _result("unresolved", "binding_scope_unsupported", basis)
        if premises.state(unit, qualname) != "known":
            return _result("unresolved", "premises_unconfirmed", basis)
        witness = [] if empty_path else POLICY["witness"]
        domain = node.get("domain")
        try:
            admitted = (premises._value(ast.parse(domain, mode="eval").body, {parameter: witness})
                        if contract._domain_ok(domain) else None)
        except premises._UNEVALUABLE:
            admitted = None
        if admitted is False:
            return _result("not_ruled_out", "witness_outside_domain", basis)
        call = f"{node['function']}({parameter}={witness!r})"
        record = {"id": "scaffold_witness", "call": call, "observed": {"raises": "ValueError"}}
        warrant = {"standing": "structural_derivation", "prefix": prefix, "input_type": "str",
                   "domain": domain, "domain_result": True, "record": record,
                   "reason": "The exact builtin string 'a' yields a one-character string; fixed tuple unpacking fails before any hole.",
                   "check": None, "judgment": None}
        contradiction = "fixed_unpack_contradiction"
        if empty_path:
            path_status, derived = _empty_path(unit, template, parameter)
            if path_status != "derived":
                return _result("unresolved", path_status, basis)
            record["observed"] = derived["observed"]
            warrant.update(prefix=None, input_type="list", trace=derived["trace"],
                           reason="The exact builtin empty list follows only fixed steps; every loop body is skipped and the fixed return is known.")
            contradiction = "fixed_empty_path_contradiction"
        public = _public_warrant(node, parameter, witness, record)
        if public:
            warrant.update(domain_result=admitted, public=public, check="checked",
                           judgment={"verdict": "contradicts:public_return"})
            return _result("ruled_out", contradiction, basis, warrant)
        if admitted is not True:
            return _result("unresolved", "domain_unknown", basis)
        check, judged = premises.decide_records(unit, qualname, [record])
        judgment = judged.get(record["id"]) if isinstance(judged, dict) else None
        warrant.update(check=check, judgment=judgment)
        if check != "checked" or not isinstance(judgment, dict) or not isinstance(judgment.get("verdict"), str):
            return _result("unresolved", "judgment_unavailable", basis, warrant)
        if judgment["verdict"].startswith("contradicts:"):
            return _result("ruled_out", contradiction, basis, warrant)
        if judgment["verdict"] == "entailed":
            return _result("not_ruled_out", "witness_not_contradicted", basis, warrant)
        return _result("unresolved", "judgment_undecided", basis, warrant)
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
        return _result("unresolved", "input_invalid", basis)
    except OSError:
        return _result("unresolved", "judgment_unavailable", basis)
