"""Graph operators for the source-authorized receiver opening.

Roles bind exact clauses to public declarations. Finite observation uses
quantified paths in the relational evaluator. Lowering uses an iterative
worklist on the actual input graph, with no observer bound in the program.
Distance is observable but has no lowering rule in this opening.
"""

import ast
import re
from functools import reduce

from ..semantics import relational_contract, relational_eval

_NAME = r"([^\W\d]\w*)"
_PAIR = re.compile(r"Register both " + _NAME + r" and " + _NAME + r" as nodes and add directed edge \1 -> \2\.")
_REACHABLE = re.compile(
    r"Return True if " + _NAME + r" and " + _NAME +
    r" are registered nodes and there is a directed path of 0 or more edges from \1 to \2; else False\."
)
_COMPONENTS = {
    (
        "Return all strongly connected components of the graph. Each SCC is a sorted "
        "list of node names, and the outer list is sorted by each SCC's first (smallest) element."
    ),
    (
        "Return components of mutual directed reachability, with vertices in each component "
        "sorted and components sorted by their first vertex."
    ),
}
_DISTANCE = re.compile(
    r"Return the minimum number of directed edges from " + _NAME + r" to " + _NAME +
    r" if both are registered and a path exists; else -1\."
)
OPERATORS = {
    "directed_pair": (),
    "reachable": ("directed_pair",),
    "components": ("directed_pair", "reachable"),
    "distance": ("directed_pair",),
}
FIELD = "_uroboros_edges"
HELPER = "_uroboros_reachable"
BINDINGS = {FIELD, HELPER, "set", "sorted", "min"}


def law(line, parameters, returns):
    for role, pattern, result in (
        ("directed_pair", _PAIR, "None"),
        ("reachable", _REACHABLE, "bool"),
        ("distance", _DISTANCE, "int"),
    ):
        if returns == result and (match := pattern.fullmatch(line)):
            left, right = match.groups()
            if left != right and parameters == {left: "str", right: "str"}:
                return role, [left, right], "vertex"
    if not parameters and returns == "list[list[str]]" and line in _COMPONENTS:
        return "components", [], "vertex"
    return None


def _op(name, *terms):
    return {"op": name, "args": list(terms)}


def _call(name, *terms):
    return {"call": name, "args": list(terms)}


def _relation(edges, roles):
    vertices = sorted({point for pair in edges for point in pair})
    left, right, middle = ({"ref": name} for name in ("start", "end", "middle"))
    edge_tests = [
        _op("and", _op("eq", left, {"literal": a}), _op("eq", right, {"literal": b}))
        for a, b in sorted(edges)
    ]
    endpoints = ["start", "end"]
    edge = reduce(lambda a, b: _op("or", a, b), edge_tests)
    definitions = {
        "edge": {"parameters": endpoints, "body": edge},
        "path0": {"parameters": endpoints, "body": _op("eq", left, right)},
    }
    for length in range(1, len(vertices)):
        previous = f"path{length - 1}"
        extension = _op("and", _call("edge", left, middle), _call(previous, middle, right))
        definitions[f"path{length}"] = {"parameters": endpoints, "body": _op(
            "or", _call(previous, left, right),
            {"quantifier": "any", "domain": "start", "binder": "middle", "body": extension},
        )}
    return {
        "format": "semantic.contract/1", "id": "directed_relation",
        "roles": {name: {"sort": "str", "domain": vertices} for name in endpoints},
        "definitions": definitions,
        "obligations": [
            {"id": f"edge:{index}", "source": str(roles["directed_pair"]["source"]["line"]),
             "predicate": _call("edge", {"literal": a}, {"literal": b})}
            for index, (a, b) in enumerate(sorted(edges))
        ],
    }


def _distance(receipt, vertices, left, right, *, shortest):
    if receipt is None or left not in vertices or right not in vertices:
        return -1
    values = [{"literal": value} for value in (left, right)]
    lengths = range(len(vertices)) if shortest else (len(vertices) - 1,)
    for length in lengths:
        decision = relational_eval.evaluate(receipt, [], _call(f"path{length}", *values))
        if decision["code"] == "semantic_eval:entailed":
            return length
        if decision["code"] != "semantic_eval:refuted":
            raise ValueError(decision["code"])
    return -1


def _components(receipt, vertices):
    remaining, groups = set(vertices), []
    while remaining:
        first = min(remaining)
        group = sorted(
            name for name in remaining
            if _distance(receipt, vertices, first, name, shortest=False) >= 0
            and _distance(receipt, vertices, name, first, shortest=False) >= 0
        )
        remaining.difference_update(group)
        groups.append(group)
    return groups


def checks(roles, step):
    """Derive finite graph outcomes and preservation checks from nominated histories."""
    cases = []
    for inputs in (
        (),
        (("south", "north"), ("north", "east"), ("east", "south"), ("east", "west")),
        (("north", "north"), ("west", "south"), ("west", "south")),
        (("south", "north"), ("north", "east"), ("east", "west")),
    ):
        edges = set(inputs)
        relation = _relation(edges, roles) if edges else None
        receipt = relational_contract.validate(relation) if relation else None
        vertices = {point for pair in edges for point in pair}
        rows: list[tuple[str, tuple[str, ...], object]] = [("directed_pair", edge, None) for edge in inputs]
        if "components" in roles:
            groups = _components(receipt, vertices)
            rows.extend([("components", (), groups), ("components", (), groups)])
        for endpoints in (("south", "south"), ("south", "west"), ("west", "south"), ("absent", "absent")):
            connected = _distance(receipt, vertices, *endpoints, shortest=False) >= 0
            rows.append(("reachable", endpoints, connected))
        cases.append({
            "history": {"steps": [step(roles, op, *args, expected=value) for op, args, value in rows]},
            "relation": relation,
            "laws": [roles[op]["source"] for op, _, _ in rows],
        })
        if "distance" in roles:
            control = inputs[0] if inputs else ("absent", "absent")
            connected = _distance(receipt, vertices, *control, shortest=False) >= 0
            for endpoints in (("south", "south"), ("south", "west"), ("west", "south")):
                expected = _distance(receipt, vertices, *endpoints, shortest=True)
                continuation: list[tuple[str, tuple[str, ...], object]] = [("distance", endpoints, expected)] * 2
                continuation.append(("reachable", control, connected))
                if "components" in roles:
                    continuation.append(("components", (), groups))
                timed = [("directed_pair", edge, None) for edge in inputs] + continuation
                cases.append({
                    "history": {"steps": [step(roles, op, *args, expected=value) for op, args, value in timed]},
                    "relation": relation,
                    "laws": [roles[op]["source"] for op, _, _ in timed],
                })
    return cases


def bodies(roles, init_receiver):
    """Return compiler-owned blocks, leaving each observation-only role absent."""
    blocks = {"__init__": ast.parse(f"{init_receiver}.{FIELD} = {{}}").body}
    for op, site in roles.items():
        receiver = site["receiver"]
        if op == "directed_pair":
            left, right = site["operands"]
            block = f"{receiver}.{FIELD}.setdefault({left}, set()).add({right})\n{receiver}.{FIELD}.setdefault({right}, set())"
        elif op == "reachable":
            left, right = site["operands"]
            block = f"return {right} in {receiver}.{HELPER}({left})"
        elif op == "components":
            locals_ = [f"_item{i}" for i in range(7)]
            if receiver in locals_:
                locals_.remove(receiver)
            remaining, groups, start, forward, group, node = locals_[:6]
            block = f"""\
{groups} = []
{remaining} = set({receiver}.{FIELD})
while {remaining}:
    {start} = min({remaining})
    {forward} = {receiver}.{HELPER}({start})
    {group} = sorted({node} for {node} in {forward} if {start} in {receiver}.{HELPER}({node}))
    {groups}.append({group})
    {remaining}.difference_update({group})
return {groups}
"""
        else:
            continue
        blocks[site["method"]] = ast.parse(block).body
    helpers = ast.parse(f"""\
def {HELPER}(self, start):
    if start not in self.{FIELD}:
        return set()
    seen = {{start}}
    pending = [start]
    while pending:
        for node in self.{FIELD}[pending.pop()]:
            if node not in seen:
                seen.add(node)
                pending.append(node)
    return seen
""").body
    return blocks, helpers
