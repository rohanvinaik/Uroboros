"""Project independently confirmed function premises into the ordinary writer context.

``project(unit, qualname)`` returns a JSON object or None. The object carries
ordered ``parameters`` (name and confirmed type), ``rules``, ``relations``, and
the confirmation's ``restatement`` digest. It includes ``domain`` and closed
``results`` when declared, and ``return_type`` when explicitly annotated in the
signature. The premise compiler owns the meaning of the projected obligations.
The writer can use this projection to implement required and forbidden
behavior in the stated domain. Observation and candidate judgment belong
to the downstream checks.
"""

from __future__ import annotations

import ast
import json

from . import contract, operation_roles, premises


def project(unit: dict, qualname: str) -> dict | None:
    """Return the selected function's writer intent, or None without usable confirmed premises."""
    node, kind, _ = contract._find(unit, qualname)
    if kind != "function":
        return None
    compiled = premises.compile_premises(unit, qualname)
    if isinstance(compiled, str) or premises._state(compiled) != "known":
        return None
    domain = compiled["domain"]
    if "domain" in node and not contract._domain_ok(domain):
        return None
    template = node.get("ast_template") or {}
    signature = node.get("signature") or template.get("signature") or {}
    args = premises.parameters(node)
    if signature and (args is None or args.vararg is not None or args.kwarg is not None):
        return None  # the premise compiler's bindings do not represent variadic arguments
    binding = compiled["signature"]
    intent: dict = {
        "parameters": [
            {"name": name, "type": compiled["inputs"][name]}
            for name in [*binding["positional"], *binding["keyword"]]
        ],
        "rules": [{k: rule[k] for k in ("id", "when", "then", "clause")} for rule in compiled["rules"]],
        "relations": [{k: relation[k] for k in ("id", "when", "holds", "clause", "result_type") if k in relation} for relation in compiled["relations"]],
        "restatement": compiled["confirmation"]["restatement"],
    }
    if domain is not None:
        intent["domain"] = domain
    if "source_links" in compiled:
        intent["source_links"] = compiled["source_links"]
    if compiled["results"]:
        intent["results"] = compiled["results"]
    body = template.get("code")
    if (template.get("holes") == {"result": "expr"} and isinstance(body, list)
            and body[-1:] == [{"_type": "Return", "value": {"$slot": "result"}}]):
        operation = operation_roles.least_sufficient_count(compiled) or operation_roles.lower_median(compiled)
        if operation is not None:
            from .authoring import _refusal_guards

            status, guards = contract.json_from_ast(_refusal_guards(compiled["relations"], instantiate=True))
            if status == "ok" and guards == body[:-1]:
                intent["operations"] = [{"cell": "result", **operation}]
    status, returns = contract.ast_from_json(signature.get("returns"), "expr", "?")
    if status == "ok" and returns is not None:
        intent["return_type"] = ast.unparse(returns)
    try:
        return json.loads(json.dumps(intent, allow_nan=False))
    except (TypeError, ValueError):
        return None
