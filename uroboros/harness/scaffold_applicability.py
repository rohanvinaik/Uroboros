"""Bounded structural witnesses against an unchanged confirmed contract.

``assess(unit, qualname, template) -> {status, code, basis, warrant}`` never
executes a candidate or changes its inputs. ``ruled_out`` requires a fixed first
statement that unpacks each element of a direct string parameter into two or
three names, before any open hole can run. The initial supported frame is one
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

POLICY: dict = {"format": "uroboros.scaffold-applicability/2", "witness": "a", "widths": [2, 3],
                "prefix": "first_direct_for", "frame": "single_ordinary_str", "domain": "exact_true",
                "holes": "expr_only", "entry_excludes": ["Yield", "YieldFrom", "Global", "Nonlocal"]}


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


def _frame(node, template, prefix):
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
    if argument.arg != prefix["parameter"]:
        return None
    if argument.annotation is not None and not (isinstance(argument.annotation, ast.Name) and argument.annotation.id == "str"):
        return None
    return argument.arg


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
        prefix = _prefix(template)
        if prefix is None:
            return _result("unresolved", "fixed_prefix_unsupported", basis)
        entry_scope = _entry_scope(template, rules)
        if entry_scope != "eager":
            return _result("unresolved", entry_scope, basis)
        parameter = _frame(node, template, prefix)
        if parameter is None:
            return _result("unresolved", "frame_unsupported", basis)
        stated = node.get("premises")
        if not isinstance(stated, dict) or stated.get("inputs") != {parameter: "str"}:
            return _result("unresolved", "input_shape_unknown", basis)
        if premises.state(unit, qualname) != "known":
            return _result("unresolved", "premises_unconfirmed", basis)
        domain = node.get("domain")
        if not contract._domain_ok(domain):
            return _result("unresolved", "domain_unknown", basis)
        try:
            admitted = premises._value(ast.parse(domain, mode="eval").body, {parameter: POLICY["witness"]})
        except premises._UNEVALUABLE:
            return _result("unresolved", "domain_unknown", basis)
        if admitted is False:
            return _result("not_ruled_out", "witness_outside_domain", basis)
        if admitted is not True:
            return _result("unresolved", "domain_unknown", basis)
        call = f"{node['function']}({parameter}={POLICY['witness']!r})"
        record = {"id": "scaffold_witness", "call": call, "observed": {"raises": "ValueError"}}
        warrant = {"standing": "structural_derivation", "prefix": prefix, "input_type": "str",
                   "domain": domain, "domain_result": True, "record": record,
                   "reason": "The exact builtin string 'a' yields a one-character string; fixed tuple unpacking fails before any hole.",
                   "check": None, "judgment": None}
        check, judged = premises.decide_records(unit, qualname, [record])
        judgment = judged.get(record["id"]) if isinstance(judged, dict) else None
        warrant.update(check=check, judgment=judgment)
        if check != "checked" or not isinstance(judgment, dict) or not isinstance(judgment.get("verdict"), str):
            return _result("unresolved", "judgment_unavailable", basis, warrant)
        if judgment["verdict"].startswith("contradicts:"):
            return _result("ruled_out", "fixed_unpack_contradiction", basis, warrant)
        if judgment["verdict"] == "entailed":
            return _result("not_ruled_out", "witness_not_contradicted", basis, warrant)
        return _result("unresolved", "judgment_undecided", basis, warrant)
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
        return _result("unresolved", "input_invalid", basis)
    except OSError:
        return _result("unresolved", "judgment_unavailable", basis)
