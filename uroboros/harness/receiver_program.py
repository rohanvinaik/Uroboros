"""Compile reviewed, finite receiver branches into ordinary public histories.

The input binds an explicit initial state and ordered branches. Predicates,
state effects, and public outcomes are separate terms. No implementation is
consulted. Unsupported sorts or operations leave a scoped residual.
"""

from __future__ import annotations

import ast
import itertools
import keyword
import re
from collections import deque

from . import receiver_keyed, receiver_specification, semantic_contract, state_contract

FORMAT = "receiver_program/1"
_TYPES = {"int": int, "str": str, "bool": bool, "null": type(None)}
_TYPE_NAMES = {**{name: kind for name, kind in _TYPES.items()}, "None": type(None)}
_GUARDS = {"always": (), "present": ("arg",), "missing": ("arg",), "invalid_int": ("arg", "limit"),
           "invalid_exact_int": ("arg", "limit"), "equal": ("arg", "value")}
_EFFECTS = {"identity": (), "assign": ("value",), "store": ("key", "value"), "erase": ("key",)}
_TERMS = {"literal": ("value",), "arg": ("arg",), "previous": (), "current": (), "item": ("arg",),
          "new_item": ("arg",), "member": ("arg",), "size": (), "add": ("arg",), "subtract": ("arg",)}
_OUTCOMES = {"return": ("value",), "raise": ("exception",), "open": ()}
_SCALAR = {"anyOf": [{"type": kind} for kind in ("integer", "string", "boolean", "null")]}
_WIRE_TYPES = {"int": "integer", "str": "string", "bool": "boolean", "null": "null"}
_MAX_ACTIONS = 64
_MAX_EDGES = 5000
_MAX_STEPS = 4


class _Open(ValueError):
    """A source role or a proposed transition falls outside finite grounding."""


class _Inapplicable(_Open):
    """This call is licensed only when its own out-of-sort guard applies."""


def _return_types(annotation):
    """Read the supported exact scalar members of a Python return annotation."""
    def members(term):
        if isinstance(term, ast.BinOp) and isinstance(term.op, ast.BitOr):
            left, right = members(term.left), members(term.right)
            return left | right if left and right else set()
        if isinstance(term, ast.Constant) and term.value is None:
            return {type(None)}
        if isinstance(term, ast.Name) and term.id in _TYPE_NAMES:
            return {_TYPE_NAMES[term.id]}
        return set()

    return members(ast.parse(annotation, mode="eval").body) if annotation else set()


def _object(properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def _choice(operations, fields):
    return {"anyOf": [_object({"op": {"enum": [name]}, **{role: fields[role] for role in args}})
                     for name, args in operations.items()]}


_STRING_TOKEN = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"")


def _quoted_literals(rows, method):
    literals = []
    for row in rows:
        if row["method"] != method:
            continue
        for token in _STRING_TOKEN.findall(row["text"]):
            try:
                literals.append(ast.literal_eval(token))
            except (SyntaxError, ValueError):
                continue
    return list(dict.fromkeys(literals))


def form(catalog, signatures, intake=None, *, sourced_guards=False, typed_references=False, scoped_citations=False):
    lines = {"type": "integer", "enum": [row["line"] for row in catalog["clauses"]]}
    citations = {"type": "array", "minItems": 1, "maxItems": 8, "items": lines}
    methods = [method for method in signatures if not method.startswith("_")]
    sorts = {"enum": list(_TYPES)}

    distinct = {row["method"] for row in (intake or {}).get("different_arguments", ())}

    def citations_for(method):
        if not scoped_citations:
            return citations
        return {**citations, "items": {
            **lines, "enum": [row["line"] for row in catalog["clauses"] if _citation_applies(row, method)],
        }}

    def branch_form(method, kind, state):
        parameters, returned = receiver_keyed._signature(signatures, method)
        arg = {"enum": list(parameters)}
        terms = {name: roles for name, roles in _TERMS.items() if not (roles == ("arg",) and not parameters)}
        if kind == "scalar":
            terms = {name: roles for name, roles in terms.items() if name not in {"item", "new_item", "member", "size"}}
        else:
            terms = {name: roles for name, roles in terms.items() if name not in {"previous", "current", "add", "subtract"}}
        term = _choice(terms, {"arg": arg, "value": _SCALAR})
        if kind == "scalar" and sourced_guards:
            term["anyOf"].extend(_object({"op": {"enum": [op]}, "value": {"type": "integer"}})
                                 for op in ("add", "subtract"))
        legal = set(_GUARDS) if parameters else {"always"}
        if kind == "scalar":
            legal -= {"present", "missing"}
        if "int" not in parameters.values():
            legal -= {"invalid_int", "invalid_exact_int"}
        guards = {name: roles for name, roles in _GUARDS.items() if name in legal}
        if not sourced_guards:
            when = _choice(guards, {"arg": arg, "value": _SCALAR, "limit": {"type": "integer"}})
        else:
            guards.pop("equal", None)
            when = _choice(guards, {"arg": arg, "limit": {"type": "integer"}})
            literals = _quoted_literals(catalog["clauses"], method)
            for name, sort in parameters.items():
                if sort == "str" and not literals:
                    continue
                value = {"enum": literals} if sort == "str" else {"type": {"bool": "boolean", "int": "integer"}.get(sort, sort)}
                when["anyOf"].append(_object({"op": {"enum": ["equal"]}, "arg": {"enum": [name]}, "value": value}))
        allowed_effects = {"identity", "assign"} if kind == "scalar" else ({"identity", "store", "erase"} if parameters else {"identity"})
        effects = _choice({name: roles for name, roles in _EFFECTS.items() if name in allowed_effects}, {"key": arg, "value": term})
        if typed_references:
            when, effects = _typed_controls(state, parameters, catalog["clauses"], method, sourced_guards)

        def branches(low, high, admissible_terms):
            output_terms = _choice(admissible_terms, {"arg": arg, "value": _SCALAR})
            if kind == "scalar" and sourced_guards:
                output_terms["anyOf"].extend(_object({"op": {"enum": [op]}, "value": {"type": "integer"}})
                                             for op in ("add", "subtract"))
            outcome = _choice(_OUTCOMES, {
                "value": output_terms,
                "exception": {"type": "string", "maxLength": 80},
            })
            if typed_references:
                allowed = {name for name, kind in _TYPES.items() if kind in _return_types(returned)}
                output_terms = _typed_terms(state, parameters, allowed, sourced_guards=sourced_guards,
                                            operations=admissible_terms.keys())
                outcome = _choice(_OUTCOMES if output_terms["anyOf"] else {"raise": ("exception",), "open": ()}, {
                    "value": output_terms, "exception": {"type": "string", "maxLength": 80},
                })
            return {"type": "array", "minItems": low, "maxItems": high, "items": _object({
                "when": when, "effect": effects, "outcome": outcome, "lines": citations_for(method),
            })}

        if method in distinct:
            varying = {name: roles for name, roles in terms.items() if name != "literal"}
            return {"anyOf": [branches(1, 1, varying), branches(2, 6, terms)]}
        return branches(1, 6, terms)

    shapes = []
    if typed_references:
        states = [
            (kind, {"kind": kind, "sort": sort, **({"key_sort": key} if key is not None else {})})
            for sort in _TYPES for kind, key in (("scalar", None), ("keyed", "int"), ("keyed", "str"))
        ]
    else:
        states = [("scalar", None), ("keyed", None)]
    for kind, state in states:
        fields = ({"initial": _SCALAR} if kind == "scalar" else {"key_sort": {"enum": ["int", "str"]}})
        state_sort = sorts
        if state is not None:
            state_sort = {"enum": [state["sort"]]}
            fields = ({"initial": {"type": _WIRE_TYPES[state["sort"]]}} if kind == "scalar"
                      else {"key_sort": {"enum": [state["key_sort"]]}})
        shapes.append(_object({
            "decision": {"enum": ["program"]},
            "state": _object({"kind": {"enum": [kind]}, "sort": state_sort, "lines": citations_for("__init__"), **fields}),
            "operations": _object({method: branch_form(method, kind, state) for method in methods}),
            "non_normative": {"type": "array", "items": lines, "maxItems": 400},
            "open": {"type": "array", "maxItems": 400, "items": _object({"line": lines, "reason": {"type": "string"}})},
        }))
    return {"anyOf": shapes}


def _require(test, detail):
    if not test:
        raise _Open(detail)


def _sort(value):
    return next((name for name, kind in _TYPES.items() if type(value) is kind), None)


def _term_sort(term, state, parameters, *, effect=False):
    op, arg = term["op"], term.get("arg")
    typed = parameters.get(arg)
    value = state["sort"]
    if op == "literal":
        return _sort(term["value"])
    if op == "arg":
        return typed
    if op in {"previous", "current", "add", "subtract"} and state["kind"] == "scalar":
        if op == "current" and effect:
            return None
        if op in {"add", "subtract"} and (value != "int" or (typed if "arg" in term else _sort(term.get("value"))) != "int"):
            return None
        return value
    if state["kind"] != "keyed" or (op != "size" and typed != state["key_sort"]):
        return None
    if op == "size" and not effect:
        return "int"
    if op == "member":
        return "bool"
    if op == "item" or op == "new_item" and not effect:
        return value
    return None


def _roles_of_sort(parameters, sort):
    return [name for name, declared in parameters.items() if declared == sort]


def _typed_terms(state, parameters, wanted, *, effect=False, sourced_guards=False, operations=None):
    """List the references admitted by the same sort function used for compilation."""
    forms = []
    for op, slots in _TERMS.items():
        if operations is not None and op not in operations:
            continue
        operator = {"op": {"enum": [op]}}
        if op == "literal":
            values = [{"type": _WIRE_TYPES[sort]} for sort in _TYPES if sort in wanted]
            if values:
                forms.append(_object({**operator, "value": {"anyOf": values}}))
        elif "arg" in slots:
            names = [name for name in parameters if _term_sort(
                {"op": op, "arg": name}, state, parameters, effect=effect,
            ) in wanted]
            if names:
                forms.append(_object({**operator, "arg": {"enum": names}}))
            if sourced_guards and op in {"add", "subtract"} and _term_sort(
                {"op": op, "value": 0}, state, parameters, effect=effect,
            ) in wanted:
                forms.append(_object({**operator, "value": {"type": "integer"}}))
        elif _term_sort({"op": op}, state, parameters, effect=effect) in wanted:
            forms.append(_object(operator))
    return {"anyOf": forms}


def _typed_controls(state, parameters, clauses, method, sourced_guards):
    guards = [_object({"op": {"enum": ["always"]}})]
    effects = [_object({"op": {"enum": ["identity"]}})]
    value = _typed_terms(state, parameters, {state["sort"]}, effect=True, sourced_guards=sourced_guards)
    if state["kind"] == "scalar":
        effects.append(_object({"op": {"enum": ["assign"]}, "value": value}))
    elif keys := _roles_of_sort(parameters, state["key_sort"]):
        key = {"enum": keys}
        guards.append(_object({"op": {"enum": ["present", "missing"]}, "arg": key}))
        effects.extend([_object({"op": {"enum": ["store"]}, "key": key, "value": value}),
                        _object({"op": {"enum": ["erase"]}, "key": key})])
    if integers := _roles_of_sort(parameters, "int"):
        guards.append(_object({"op": {"enum": ["invalid_int", "invalid_exact_int"]}, "arg": {"enum": integers},
                               "limit": {"type": "integer"}}))
    strings = _quoted_literals(clauses, method)
    for name, sort in parameters.items():
        if sort not in _WIRE_TYPES or sourced_guards and sort == "str" and not strings:
            continue
        literal = {"enum": strings} if sourced_guards and sort == "str" else {"type": _WIRE_TYPES[sort]}
        guards.append(_object({"op": {"enum": ["equal"]}, "arg": {"enum": [name]}, "value": literal}))
    return {"anyOf": guards}, {"anyOf": effects}


def _citation_applies(row, method):
    return row["method"] in (None, method) or method in row.get("references", {})


def _citations(lines, rows, method):
    cited = [rows[line] for line in lines]
    _require(len(set(lines)) == len(lines) and all(
        _citation_applies(row, method) for row in cited
    ),
             "A branch crossed the declared method scope or repeated a citation.")
    return {"scope": method, "clauses": cited}


def shadowed(prior, later):
    """Recognize deletion candidates only when the earlier guard entails priority."""
    if state_contract._json(prior) == state_contract._json(later):
        return True
    if prior.get("arg") != later.get("arg") or "limit" not in prior:
        return False
    if later["op"] == "equal" and type(later["value"]) is int:
        return later["value"] < prior["limit"]
    return ("limit" in later and prior["limit"] >= later["limit"]
            and (prior["op"] == later["op"] or prior["op"] == "invalid_exact_int"))


def _normalize(proposal, catalog, signatures):
    rows = {row["line"]: row for row in catalog["clauses"]}
    state = proposal["state"]
    constructor = state_contract._signature("__init__", signatures["__init__"])
    constructor.bind(None)
    _require(len(constructor.parameters) == 1, "The finite initial state needs a nullary constructor.")
    _require(state["kind"] == "keyed" or _sort(state["initial"]) == state["sort"], "Initial state sort disagrees.")
    laws = {"initial": {"source": _citations(state["lines"], rows, "__init__")}}
    cited = set(state["lines"])
    methods = {}
    branches = ([{"method": method, **branch} for method in signatures if method in proposal["operations"]
                 for branch in proposal["operations"][method]] if "operations" in proposal else proposal["branches"])
    _require(len(branches) <= 32, "The program exceeds the finite branch bound.")
    for number, branch in enumerate(branches):
        method = branch["method"]
        params, returned = receiver_keyed._signature(signatures, method)
        signature = state_contract._signature(method, signatures[method])
        _require(len(signature.parameters) == len(params) + 1 and set(params.values()) <= _TYPES.keys(),
                 "Expected fixed scalar parameter roles.")
        guard, effect, outcome = (branch[key] for key in ("when", "effect", "outcome"))
        role, op = guard.get("arg"), guard["op"]
        if op in {"present", "missing"}:
            _require(state["kind"] == "keyed" and role in _roles_of_sort(params, state["key_sort"]), "Unbound key guard.")
        if op in {"invalid_int", "invalid_exact_int"}:
            _require(role in _roles_of_sort(params, "int") and abs(guard["limit"]) <= 1_000_000, "Unbound bounded integer guard.")
        if op == "equal":
            _require(params.get(role) == _sort(guard["value"]), "Equality changes the formal sort.")
        if effect["op"] in {"store", "erase"}:
            _require(state["kind"] == "keyed" and effect["key"] in _roles_of_sort(params, state["key_sort"]),
                     "Unbound keyed effect.")
        if effect["op"] == "assign":
            _require(state["kind"] == "scalar", "Assignment needs a scalar register.")
        if "value" in effect:
            _require(_term_sort(effect["value"], state, params, effect=True) == state["sort"], "Effect crosses the state sort.")
        if outcome["op"] == "return":
            _require(_TYPES.get(_term_sort(outcome["value"], state, params)) in _return_types(returned),
                     "Return crosses the public sort.")
        if outcome["op"] == "raise":
            name = outcome["exception"]
            _require(name.isidentifier() and not keyword.iskeyword(name), "Unbound named exception.")
        label = f"branch:{number}"
        laws[label] = {"source": _citations(branch["lines"], rows, method)}
        cited.update(branch["lines"])
        operations = methods.setdefault(method, {"parameters": params, "return_sort": returned, "branches": []})["branches"]
        _require(not operations or operations[-1]["when"]["op"] != "always", "A clause follows an unconditional branch.")
        _require(not any(shadowed(item["when"], guard) for item in operations),
                 "A proposed branch can never execute after an earlier guard.")
        operations.append({"id": label, "when": guard, "effect": effect, "outcome": outcome})
    non_normative = set(proposal["non_normative"])
    _require(not proposal["open"] and not cited & non_normative and cited | non_normative == rows.keys()
             and not non_normative & {line for line, row in rows.items() if row["required"]},
             "The program leaves a source requirement open.")
    _require(all(m["branches"][-1]["when"]["op"] == "always" for m in methods.values()), "A public branch remains open.")
    return {"format": FORMAT, "state": state, "methods": methods}, laws


def _matches(guard, arguments, state):
    op = guard["op"]
    if op == "always":
        return True
    value = arguments[guard["arg"]]
    if op in {"present", "missing"}:
        return (value in state) == (op == "present")
    if op == "equal":
        return type(value) is type(guard["value"]) and value == guard["value"]
    integer = type(value) is int if op == "invalid_exact_int" else isinstance(value, int)
    return not integer or value < guard["limit"]


def _value(term, arguments, prior, after):
    op = term["op"]
    arg = arguments.get(term.get("arg"))
    if op == "literal":
        return term["value"]
    if op == "arg":
        return arg
    if op == "previous":
        return prior
    if op == "current":
        return after
    if op == "item":
        return prior[arg]
    if op == "new_item":
        return after[arg]
    if op == "member":
        return arg in prior
    if op == "size":
        return len(after)
    operand = term.get("value", arg)
    return prior + operand if op == "add" else prior - operand


def _step(operation, arguments, before, variant=None):
    branch = next(item for item in operation["branches"] if _matches(
        variant.get("when", item["when"]) if variant and variant["site"] == item["id"] else item["when"], arguments, before,
    ))
    effect, outcome = branch["effect"], branch["outcome"]
    if variant and variant["site"] == branch["id"]:
        effect, outcome = variant.get("effect", effect), variant.get("outcome", outcome)
    op = effect["op"]
    after = before
    if op == "assign":
        after = _value(effect["value"], arguments, before, before)
    if op in {"store", "erase"}:
        after = dict(before)
        key = arguments[effect["key"]]
        if op == "store":
            after[key] = _value(effect["value"], arguments, before, before)
        else:
            after.pop(key, None)
    if variant and variant["site"] == branch["id"] and "erase_other" in variant:
        key = arguments[variant["erase_other"]]
        after = {name: value for name, value in after.items() if name == key}
    result = None
    if outcome["op"] == "return":
        result = {"return": _value(outcome["value"], arguments, before, after)}
    if outcome["op"] == "raise":
        result = {"raises": outcome["exception"]}
    return branch["id"], after, result


def _domain(name, sort, branches):
    values = {"int": [0, 1, 2, -1], "str": ["a", "b"], "bool": [True, False], "null": [None]}[sort]
    for branch in branches:
        guard = branch["when"]
        if guard.get("arg") != name:
            continue
        if "limit" in guard:
            n = guard["limit"]
            values += [n - 1, n, n + 1, str(n)]
            if guard["op"] == "invalid_exact_int":
                values.append(True)
        if "value" in guard:
            values.append(guard["value"])
    return list({(type(value).__name__, value): value for value in values}.values())


def _actions(program):
    actions = []
    for method, operation in program["methods"].items():
        domains = [_domain(name, sort, operation["branches"]) for name, sort in operation["parameters"].items()]
        for values in itertools.product(*domains):
            args = dict(zip(operation["parameters"], values, strict=True))
            # Out-of-sort operands are probes only when their own explicit
            # invalid-input guard is the branch that owns the invocation.
            outside = [name for name, sort in operation["parameters"].items() if _sort(args[name]) != sort]
            if outside and not (len(outside) == 1 and any(
                b["when"]["op"] in {"invalid_int", "invalid_exact_int"}
                and b["when"]["arg"] == outside[0] for b in operation["branches"]
            )):
                continue
            actions.append((method, args, outside))
    _require(len(actions) <= _MAX_ACTIONS, "Typed call domain exceeds the finite action bound.")
    return actions


def _variants(program):
    out = {}
    storage = program["state"]
    for op in program["methods"].values():
        for branch in op["branches"]:
            name, effect, result = (branch[key] for key in ("id", "effect", "outcome"))
            guard = branch["when"]
            if guard["op"] in {"invalid_int", "invalid_exact_int"}:
                out[name + ":boundary"] = {"site": name, "when": {**guard, "limit": guard["limit"] + 1}}
                if guard["op"] == "invalid_exact_int":
                    out[name + ":integer_type"] = {"site": name, "when": {**guard, "op": "invalid_int"}}
            if effect["op"] != "identity":
                out[name + ":preserve"] = {"site": name, "effect": {"op": "identity"}}
                if effect["op"] in {"store", "erase"}:
                    out[name + ":erase_other"] = {"site": name, "erase_other": effect["key"]}
            elif storage["kind"] == "scalar":
                out[name + ":reset"] = {"site": name, "effect": {"op": "assign", "value": {
                    "op": "literal", "value": storage["initial"],
                }}}
            elif storage["kind"] == "keyed" and guard["op"] == "present":
                key = guard["arg"]
                out[name + ":erase"] = {"site": name, "effect": {"op": "erase", "key": key}}
                out[name + ":erase_other"] = {"site": name, "erase_other": key}
                for parameter, sort in op["parameters"].items():
                    if parameter != key and sort == storage["sort"]:
                        out[f"{name}:store:{parameter}"] = {"site": name, "effect": {
                            "op": "store", "key": key, "value": {"op": "arg", "arg": parameter},
                        }}
            if result["op"] == "return":
                term = result["value"]
                if term["op"] == "literal" and type(term["value"]) is bool:
                    out[name + ":invert_result"] = {"site": name, "outcome": {"op": "return", "value": {
                        "op": "literal", "value": not term["value"],
                    }}}
                if term["op"] in {"previous", "current", "item", "new_item"}:
                    other = {"previous": "current", "current": "previous", "item": "new_item", "new_item": "item"}[term["op"]]
                    out[name + ":exchange_event"] = {"site": name, "outcome": {"op": "return", "value": {**term, "op": other}}}
    return out


def _history(program, initial, calls, variant=None, *, prior_operations=None):
    state = initial
    steps, obligations = [], []
    for method, arguments, outside in calls:
        operation = (prior_operations or {}).get(len(steps), program["methods"][method])
        before = state
        label, state, verdict = _step(operation, arguments, state, variant)
        branch = next(item for item in operation["branches"] if item["id"] == label)
        if outside and variant is None and not (branch["when"]["op"] in {"invalid_exact_int", "invalid_int"}
                                                and branch["when"].get("arg") in outside):
            raise _Inapplicable("An out-of-sort witness is controlled by an unrelated branch.")
        storage = program["state"]
        if storage["kind"] == "scalar":
            _require(_sort(state) == storage["sort"], "An executed effect crosses the scalar state sort.")
        else:
            _require(isinstance(state, dict) and all(
                _sort(key) == storage["key_sort"] and _sort(value) == storage["sort"] for key, value in state.items()
            ),
                     "An executed effect crosses a keyed state sort.")
        if verdict is not None and "return" in verdict:
            _require(type(verdict["return"]) in _return_types(operation["return_sort"]),
                     "A reached public return crosses its declared exact sort.")
        step = {"method": method, "args": list(arguments.values())}
        if verdict is not None:
            step["expect"] = verdict
        cone = list(dict.fromkeys([*(s["method"] for s in steps), method]))
        steps.append(step)
        key = branch["effect"].get("key")
        if key is None and branch["when"]["op"] in {"present", "missing"}:
            key = branch["when"]["arg"]
        term = branch["outcome"].get("value", {})
        if key is None and term.get("op") in {"item", "new_item", "member"}:
            key = term["arg"]
        link = {"operation": "transition", "law": label, "cone": cone, "effect": branch["effect"]["op"],
                "reads_state": term.get("op") not in {None, "literal", "arg"} or branch["when"]["op"] in {"present", "missing"}}
        if branch["effect"]["op"] == "identity":
            point = len(steps) - 1
            link["frame"] = {"relation": "equal", "before": {"event": point, "phase": "before"},
                             "after": {"event": point, "phase": "after"}}
            link["noninitial_state"] = state_contract._json(before) != state_contract._json(initial)
        if key is not None and program["state"]["kind"] == "keyed":
            value = arguments[key]
            link["key_role"] = {"value": value, "present_before": value in before}
        if "limit" in branch["when"]:
            operand = arguments[branch["when"]["arg"]]
            link["guard_case"] = type(operand).__name__
        obligations.append(link)
        if verdict is None:
            break
    return state, steps, obligations


def _observation_goals(program, obligations, calls, after):
    current, (method, arguments, _) = obligations[-1], calls[-1]
    point = current["law"]
    goals = {"branch:" + point}
    for branch in program["methods"][method]["branches"]:
        guard = branch["when"]
        if "limit" in guard:
            value = arguments[guard["arg"]]
            edge = ("below" if value < guard["limit"] else "at" if value == guard["limit"] else "above") if type(value) is int else type(value).__name__
            goals.add(f"boundary:{branch['id']}:{edge}")
    if len(obligations) < 2:
        return goals
    prior = obligations[-2]
    old, new = prior.get("key_role"), current.get("key_role")
    same = old is not None and new is not None and state_contract._json(old["value"]) == state_contract._json(new["value"])
    if current["reads_state"] and prior["effect"] != "identity":
        channel = "scalar" if not isinstance(after, dict) else "size" if new is None else "same" if same else "other"
        goals.add(f"effect:{prior['law']}:{method}:{channel}")
        if prior.get("guard_case"):
            goals.add(f"guard_effect:{prior['law']}:{method}:{prior['guard_case']}")
        if channel == "other" and new["present_before"]:
            goals.add(f"preserve_other:{prior['law']}:{method}")
    if current["reads_state"] and prior.get("noninitial_state") and prior.get("guard_case"):
        goals.add(f"guard_frame:{prior['law']}:{method}:{prior['guard_case']}")
    if calls[-2][0] == method and (same or (old is None and new is None)):
        goals.add(f"repeat:{point}")
    return goals


def _experiments(program, laws):
    initial = {} if program["state"]["kind"] == "keyed" else program["state"]["initial"]
    actions, variants = _actions(program), _variants(program)
    frontier = deque([()])
    states = set()
    chosen, distinctions, goals_by_history, missing = {}, {}, {}, set()
    witnessed, covered, signatures = set(), set(), set()
    edges = 0
    while frontier and edges < _MAX_EDGES:
        prefix = frontier.popleft()
        for call in actions:
            edges += 1
            if edges > _MAX_EDGES:
                break
            history = (*prefix, call)
            try:
                state, steps, obligations = _history(program, initial, history)
            except _Inapplicable:
                continue
            except (_Open, KeyError) as error:
                missing.add(str(error))
                continue
            if len(steps) != len(history) or "expect" not in steps[-1]:
                missing.add("unsettled_public_outcome")
                continue
            point = obligations[-1]["law"]
            goals = _observation_goals(program, obligations, history, state)
            separated = set()
            for key, variant in variants.items():
                if "when" not in variant and variant["site"] not in {o["law"] for o in obligations}:
                    continue
                try:
                    _, rival, _ = _history(program, initial, history, variant)
                except (_Open, KeyError):
                    continue
                if state_contract._json(steps) != state_contract._json(rival):
                    separated.add(key)
            signature = frozenset(goals | separated)
            if signature not in signatures:
                signatures.add(signature)
                name = f"trace:{len(chosen)}"
                chosen[name] = {"steps": steps, "obligations": obligations, "construct": {"args": []},
                                "construct_source": laws["initial"]["source"]}
                distinctions[name] = separated
                goals_by_history[name] = goals
                witnessed.update(goals)
                covered.update(separated)
            if len(history) < _MAX_STEPS:
                key = semantic_contract._digest([len(history), state, point, call[1]])
                if key not in states:
                    states.add(key)
                    frontier.append(history)
    cover = receiver_specification._cover(distinctions, covered, distinctions, 2000)
    witnesses = {name: goals | distinctions[name] for name, goals in goals_by_history.items()}
    combined = receiver_specification._cover(witnesses, witnessed | covered, witnesses, 4000)
    selected = [name for name in chosen if name in combined["chosen_histories"]]
    _require(len(selected) <= 64, "Derived public coverage exceeds the receiver history bound.")
    witnessed_branches = {item["law"] for trace in chosen.values() for item in trace["obligations"]}
    required_branches = {branch["id"] for op in program["methods"].values() for branch in op["branches"]}
    missing.update("unreached:" + scope for scope in required_branches - witnessed_branches)
    return {"traces": {name: chosen[name] for name in selected}, "selected": selected, "cover": cover, "observation_cover": combined,
            "coverage_signatures": {name: sorted(groups) for name, groups in witnesses.items()},
            "comparisons": {name: sorted(keys) for name, keys in distinctions.items()},
            "variants": variants, "residuals": sorted(missing), "unseparated": sorted(variants.keys() - covered),
            "exploration": {"edges": min(edges, _MAX_EDGES), "bounded": bool(frontier), "depth": _MAX_STEPS}}


def prepare(prose, signatures, catalog, proposal, authority):
    """Return a normal enrolled history plan with its reviewed operation graph."""
    try:
        program, laws = _normalize(proposal, catalog, signatures)
        experiments = _experiments(program, laws)
        _require(experiments["selected"] and not experiments["residuals"],
                 "A reachable branch has an unsupported effect, operand, or outcome: " + str(experiments["residuals"]))
        relation = {"factored_program": program}
        return {"code": "receiver_keyed:ready", "authority": authority, "basis": semantic_contract._digest([
            prose, signatures, program, laws, authority,
        ]), "laws": laws, "relation": relation, **experiments}
    except (_Open, KeyError, TypeError, ValueError, state_contract._Refused) as exc:
        return {"code": "receiver_program:open", "detail": str(exc)}
