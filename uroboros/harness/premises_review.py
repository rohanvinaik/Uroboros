"""The review view: compiled premises presented for an independent comparison, each part with one role.

``view(compiled)`` is derived only from the compiled form (``premises.compile_premises``). It is a presentation and
never replaces ``premises.restatement(compiled)``, whose bytes ``premises.digest`` hashes and ``premises._state``
compares with a recorded confirmation, so every earlier confirmation keeps its digest and standing.

* **Input scope**: the typed inputs and the declared domain, which say which calls the premises judge. Nothing about
  what a harness does with other calls is stated.
* **Clauses**: each rule, relation and refusal with the condition under which it applies, apart from what it
  requires. A definition with a ``SILENT if <open> else ...`` form is shown with its actual applicability, its guard
  and ``not (<open>)``, as what it requires there. The view makes no claim about gaps, overlaps or totality; it adds
  only the outcome set and the closure (``premises.CLOSURE``) when the compiled premises themselves carry them.
* **Unexpressed obligations**: exactly the legacy lines, with the code of any cited intent test.
"""

from __future__ import annotations

import json

from . import premises

MODE = "premises-review/1"


def _scope(compiled: dict) -> list:
    lines = ["Input scope (the calls these premises judge; not a rule about behavior):"]
    lines += [f"  {name} is {premises._kind_words(kind)}." for name, kind in compiled["inputs"].items()]
    lines.append(f"  Declared domain: {compiled['domain']}." if compiled.get("domain") else "  No narrower domain is declared.")
    return lines


def _applies(when: list, silent: str | None = None) -> str:
    """The condition under which a clause applies: its guard, and for a SILENT form the complement of its silent predicate."""
    parts = [premises._conditions_words(when)] if when else []
    if silent is not None:
        parts.append(f"not ({silent})")
    return " and ".join(parts)


def _where(text: str) -> str:
    return f"where {text}: " if text else ""


def _relation(relation: dict) -> str:
    rid, quoted = relation["id"], f"The brief: {json.dumps(relation['clause'], ensure_ascii=False)}"
    if relation["refusal"] is not None:
        refused = relation["refusal"]
        return f"  Refusal {rid}: it raises {refused['exception']} exactly when {refused['cond']}, and then no definition applies. {quoted}"
    if relation["defines"] is not None:
        return f"  Relation {rid}: {_where(_applies(relation['when'], relation['open']))}the result is {relation['defines']}. {quoted}"
    if relation.get("effect"):
        return f"  Relation {rid}: {_where(_applies(relation['when']))}this effect holds: {relation['holds']}. {quoted}"
    if "result_type" in relation:
        return f"  Relation {rid}: {_where(_applies(relation['when']))}if it returns, its exact built-in Python return type is {relation['result_type']}. {quoted}"
    return f"  Relation {rid}: {_where(_applies(relation['when']))}this holds: {relation['holds']}. {quoted}"


def view(compiled: dict) -> str:
    """The review presentation of one function's compiled premises (pure, deterministic)."""
    lines = [f"{compiled['qualname']}({', '.join(compiled['inputs'])})", *_scope(compiled), "Clauses (each says something only where its stated condition holds):"]
    if compiled["results"]:
        lines.append("  Its outcome is exactly one of these, and nothing else: " + "; ".join(premises._outcome_words(o) for o in compiled["results"]) + ".")
    for rule in compiled["rules"]:
        lines.append(f"  Rule {rule['id']}: {_where(_applies(rule['when']))}{premises._outcome_words(rule['then'])}. The brief: {json.dumps(rule['clause'], ensure_ascii=False)}")
    lines += [_relation(relation) for relation in compiled["relations"]]
    if premises._closes(compiled):
        lines.append(f"  {premises.CLOSURE}")
    if compiled["relations"]:
        lines.append("  In a relation, result is the value returned (None when it raises) and raised is the name of the exception raised (None when it returns).")
    after = list(dict.fromkeys(name for r in compiled["relations"] if r.get("effect") for name in premises._after(r["holds"])))
    if after:
        lines.append("  " + premises.EFFECTS.format(named="; ".join(f"after.{name} is the object passed as {name}" for name in after)))
    lines += premises.unexpressed_lines(compiled)
    return "\n".join(lines) + "\n"
