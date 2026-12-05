"""The naming bank (docs/FORM.md, The naming bank; docs/BUILD_SPEC.md, L6; prompt 092; rulings 2026-12-05).

Rohan's naming hygiene has three tiers, and this bank reads them from each region's data flow (stdlib ast):

1. Contract roles: the region's parameters. A parameter copied to another local name that is read afterwards is a
   violation: a contract role under a second name.
2. Persistent objects: a local name bound in one statement and read in a later one; a for-loop target on which the loop
   calls a method, assigns to an attribute, or stores the value (passes it to a call, assigns it into a container);
   every self.<attr>. Violations: (a) one name bound to values of two different static sorts, both bindings read ("two
   objects, one name"); (b) a pure alias y = x of a persistent object, both names read afterwards ("one object, two
   names"); (c) a persistent object named with one character ("a persistent object named as a placeholder").
3. Placeholders: names bound and used inside one expression (lambda parameters, comprehension targets), and a for-loop
   target that is neither persistent (above) is a placeholder. Any name is allowed; the one violation is a placeholder that
   shadows a parameter or a persistent object in scope.

The read is linear in source order with no control flow: a read counts as later when its line is greater than the
binding's. The vote: any violation is −1 (family "rename"); persistent objects present and none violating is +1; none
present is 0 ("nothing persistent to read").

Frozen interface (L6, unit 7):
    votes(source, module) -> tuple[Vote, ...]: one Vote per region, in source order (detective_banks.regions).

Standard library and uroboros.detective_banks only.
"""

import ast
import math
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from uroboros import detective_banks
from uroboros.detective_banks import Vote

BANK = "naming"
FAMILY = "rename"
_NONE_SORT = "NoneType"  # a binding to None is the absence of the object, not a second object (rulings, 2026-12-05)
_SORT_CALLS = frozenset({"list", "dict", "set", "tuple", "str", "int", "float", "bool"})
_SINGLE_LETTER = "a persistent object named as a placeholder: its name is one character"
# Methods that store their argument into the receiver (a container): passing a loop target to one stores it.
_STORING_METHODS = frozenset({"append", "appendleft", "add", "insert", "extend", "update", "setdefault"})

Violation = tuple[str, str, str]  # (name, tier, rule)
Binding = tuple[int, str | None]  # (line, static sort or None)


@dataclass(frozen=True)
class _Flow:
    """One region's data flow, as the tiers read it."""

    params: frozenset[str]
    bindings: dict[str, list[Binding]]
    loads: dict[str, list[int]]
    aliases: list[tuple[int, str, str]]
    expression_names: frozenset[str]
    loop_persistent: frozenset[str]
    loop_placeholder: frozenset[str]
    attrs: frozenset[str]
    persistent_locals: frozenset[str]


def votes(source: str, module: str) -> tuple[Vote, ...]:
    """One Vote per region of the source."""
    return tuple(region_vote(path, node) for path, node in detective_banks.regions(source, module))


def region_vote(path: tuple[str, ...], node: ast.FunctionDef | ast.AsyncFunctionDef) -> Vote:
    """The naming read of one region: a violation is −1, persistent objects with none violating are +1, none is 0."""
    flow = _flow(node)
    violations = _violations(flow)
    persistent = sorted(_persistent_names(flow))
    if violations:
        names = ", ".join(sorted({name for name, _tier, _rule in violations}))
        detail = "; ".join(f"{name} (tier {tier}): {rule}" for name, tier, rule in violations)
        return Vote(BANK, path, "-1", FAMILY, names, detail)
    if persistent:
        listed = ", ".join(persistent)
        return Vote(BANK, path, "+1", None, f"{len(persistent)} persistent", f"persistent objects read clean: {listed}")
    return Vote(BANK, path, "0", None, "none persistent", "nothing persistent to read")


def _flow(node: ast.FunctionDef | ast.AsyncFunctionDef) -> _Flow:
    expression = _expression_names(node)
    loop_persistent, loop_placeholder = _loop_targets(node)
    bindings = _bindings(node)
    loads = _loads(node)
    params = frozenset(_params(node))
    persistent_locals = _persistent_locals(bindings, loads, params, loop_persistent | loop_placeholder)
    return _Flow(
        params=params,
        bindings=bindings,
        loads=loads,
        aliases=_aliases(node),
        expression_names=expression,
        loop_persistent=loop_persistent,
        loop_placeholder=loop_placeholder - loop_persistent,
        attrs=_self_attrs(node),
        persistent_locals=persistent_locals,
    )


def _persistent_names(flow: _Flow) -> frozenset[str]:
    """Every persistent object's name: local names, persistent loop targets, and self.<attr>."""
    return flow.persistent_locals | flow.loop_persistent | frozenset(f"self.{attr}" for attr in flow.attrs)


def _violations(flow: _Flow) -> list[Violation]:
    return [
        *_tier1_copies(flow),
        *_tier2_two_objects(flow),
        *_tier2_aliases(flow),
        *_tier2_single_letter(flow),
        *_tier3_shadowing(flow),
    ]


def _tier1_copies(flow: _Flow) -> list[Violation]:
    return [
        (
            target,
            "1",
            f"a contract role under a second name: {target} = {value}, a copy of the parameter {value}, "
            "read afterwards",
        )
        for line, target, value in flow.aliases
        if value in flow.params
        and target != value
        and target not in flow.params
        and _copy_read_unrebound(flow, target, value, line)
    ]


def _tier2_two_objects(flow: _Flow) -> list[Violation]:
    return [
        (
            name,
            "2",
            f"two objects, one name: {name} is bound to values of two static sorts, and both bindings are read",
        )
        for name in sorted(flow.persistent_locals)
        if _two_sorts_read(flow, name)
    ]


def _tier2_aliases(flow: _Flow) -> list[Violation]:
    persistent = flow.persistent_locals | flow.loop_persistent
    return [
        (
            target,
            "2",
            f"one object, two names: {target} = {value} is a pure alias of a persistent object, "
            "and both names are read afterwards",
        )
        for line, target, value in flow.aliases
        if value in persistent
        and target not in flow.params
        and target != value
        and _both_read_unrebound(flow, target, value, line)
    ]


def _tier2_single_letter(flow: _Flow) -> list[Violation]:
    local = sorted(flow.persistent_locals | flow.loop_persistent)
    violations = [(name, "2", _SINGLE_LETTER) for name in local if len(name) == 1]
    violations += [(f"self.{attr}", "2", _SINGLE_LETTER) for attr in sorted(flow.attrs) if len(attr) == 1]
    return violations


def _tier3_shadowing(flow: _Flow) -> list[Violation]:
    persistent = flow.persistent_locals | flow.loop_persistent
    placeholders = flow.expression_names | flow.loop_placeholder
    return [
        (name, "3", "a placeholder shadowing a parameter or a persistent object in scope")
        for name in sorted(placeholders)
        if name in flow.params or name in persistent
    ]


def _rebound_between(flow: _Flow, names: tuple[str, ...], after: int, through: int) -> bool:
    """Whether any of the names is bound on a line after `after` and up to `through`. A binding in a branch counts, and a
    binding on the read's own line counts: `x = x + 1` rebinds x before the statement's later reads."""
    return any(after < bound <= through for name in names for bound, _sort in flow.bindings.get(name, []))


def _copy_read_unrebound(flow: _Flow, target: str, value: str, line: int) -> bool:
    """Whether the copy's name is read after the alias with neither name rebound between the alias and that read."""
    return any(
        read > line and not _rebound_between(flow, (target, value), line, read)
        for read in flow.loads.get(target, [])
    )


def _both_read_unrebound(flow: _Flow, target: str, value: str, line: int) -> bool:
    """Whether both names are read after the alias, with neither name rebound between the alias and those reads. Only
    then is y = x one object under two names; a snapshot taken before a rebinding is two objects."""
    return any(
        read_target > line
        and read_value > line
        and not _rebound_between(flow, (target, value), line, max(read_target, read_value))
        for read_target in flow.loads.get(target, [])
        for read_value in flow.loads.get(value, [])
    )


def _two_sorts_read(flow: _Flow, name: str) -> bool:
    """Whether two of the name's bindings with different known sorts each have a read inside their live range."""
    bindings = sorted(flow.bindings.get(name, []), key=lambda binding: binding[0])
    ends = [line for line, _sort in bindings[1:]] + [math.inf]
    read_sorts = {
        sort
        for (line, sort), end in zip(bindings, ends)
        if sort not in (None, _NONE_SORT) and any(line < read < end for read in flow.loads.get(name, []))
    }
    return len(read_sorts) > 1


def _persistent_locals(
    bindings: dict[str, list[Binding]],
    loads: dict[str, list[int]],
    params: frozenset[str],
    loop_targets: frozenset[str],
) -> frozenset[str]:
    """Local names bound in one statement and read in a later one, that are neither parameters nor loop targets. Classified
    by binding site: a comprehension or lambda name is never a statement binding, so it does not leave the local's reads
    out; a same-named comprehension target is then a placeholder shadowing this persistent local (tier 3)."""
    excluded = params | loop_targets
    return frozenset(
        name
        for name, binds in bindings.items()
        if name not in excluded and loads.get(name) and min(line for line, _ in binds) < max(loads[name])
    )


def _params(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    args = node.args
    arguments = [*args.posonlyargs, *args.args, *args.kwonlyargs]
    arguments += [arg for arg in (args.vararg, args.kwarg) if arg is not None]
    return [arg.arg for arg in arguments]


def _expression_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> frozenset[str]:
    """Names bound inside one expression: lambda parameters and comprehension targets."""
    names: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Lambda):
            names |= {arg.arg for arg in ast.walk(child.args) if isinstance(arg, ast.arg)}
        elif isinstance(child, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            for generator in child.generators:
                names |= _target_names(generator.target)
    return frozenset(names)


def _loop_targets(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[frozenset[str], frozenset[str]]:
    """The for-loop targets that are persistent, and those that are placeholders."""
    persistent: set[str] = set()
    placeholder: set[str] = set()
    for loop in (child for child in ast.walk(node) if isinstance(child, ast.For)):
        for name in _target_names(loop.target):
            (persistent if _used_persistently(name, loop.body) else placeholder).add(name)
    return frozenset(persistent), frozenset(placeholder)


def _used_persistently(name: str, body: list[ast.stmt]) -> bool:
    """The loop makes its target persistent: it calls a method on it, assigns to its attributes, stores it into an
    attribute or container, or passes it to a storing method (append, add, insert, ...). Passing it to an ordinary call
    stores nothing."""
    return any(_persistent_use(child, name) for statement in body for child in ast.walk(statement))


def _persistent_use(child: ast.AST, name: str) -> bool:
    return (
        _method_call_on(child, name)
        or _stored_by_method(child, name)
        or _attribute_store_on(child, name)
        or _stored_into(child, name)
    )


def _method_call_on(child: ast.AST, name: str) -> bool:
    """A method is called on the name, or on an attribute chain rooted at it: d.m(), d.meta.update(...)."""
    return (
        isinstance(child, ast.Call)
        and isinstance(child.func, ast.Attribute)
        and _root_name(child.func.value) == name
    )


def _root_name(node: ast.AST) -> str | None:
    """The name at the root of an attribute chain (d for d.meta.tags), or None when the chain is not rooted at a name."""
    while isinstance(node, ast.Attribute):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _stored_by_method(child: ast.AST, name: str) -> bool:
    """The name is an argument of a storing method call: container.append(name) stores it; f(name) does not."""
    if not isinstance(child, ast.Call) or not isinstance(child.func, ast.Attribute):
        return False
    if child.func.attr not in _STORING_METHODS:
        return False
    values = [*child.args, *(keyword.value for keyword in child.keywords)]
    return any(_is_name(value, name) for value in values)


def _attribute_store_on(child: ast.AST, name: str) -> bool:
    if not isinstance(child, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        return False
    targets = child.targets if isinstance(child, ast.Assign) else [child.target]
    return any(
        isinstance(target, ast.Attribute) and _root_name(target.value) == name for target in _flat_targets(targets)
    )


def _flat_targets(targets: Sequence[ast.expr]) -> list[ast.expr]:
    """The assignment targets with tuple and list targets opened: d.a, d.b = ... gives d.a and d.b."""
    flat: list[ast.expr] = []
    for target in targets:
        if isinstance(target, (ast.Tuple, ast.List)):
            flat.extend(_flat_targets(list(target.elts)))
        else:
            flat.append(target)
    return flat


def _stored_into(child: ast.AST, name: str) -> bool:
    """The name is the value assigned into a container item or an attribute: store[k] = name, obj.x = name."""
    return (
        isinstance(child, ast.Assign)
        and _is_name(child.value, name)
        and any(isinstance(target, (ast.Subscript, ast.Attribute)) for target in _flat_targets(child.targets))
    )


def _is_name(node: ast.AST, name: str) -> bool:
    return isinstance(node, ast.Name) and node.id == name


def _target_names(target: ast.AST) -> set[str]:
    if isinstance(target, ast.Name):
        return {target.id}
    if isinstance(target, (ast.Tuple, ast.List)):
        return set().union(*(_target_names(element) for element in target.elts))
    return set()


def _bindings(node: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, list[Binding]]:
    found: dict[str, list[Binding]] = defaultdict(list)
    for child in ast.walk(node):
        for name, line, sort in _bindings_of(child):
            found[name].append((line, sort))
    return dict(found)


def _bindings_of(child: ast.AST) -> list[tuple[str, int, str | None]]:
    """The (name, line, sort) of each name the statement binds. A tuple unpacking has no single sort."""
    if isinstance(child, ast.Assign):
        return [
            (name, child.lineno, _sort(child.value) if isinstance(target, ast.Name) else None)
            for target in child.targets
            for name in _target_names(target)
        ]
    if isinstance(child, ast.AnnAssign) and isinstance(child.target, ast.Name):
        return [(child.target.id, child.lineno, _sort(child.value) if child.value is not None else None)]
    if isinstance(child, ast.AugAssign) and isinstance(child.target, ast.Name):
        return [(child.target.id, child.lineno, None)]
    if isinstance(child, ast.NamedExpr) and isinstance(child.target, ast.Name):
        return [(child.target.id, child.lineno, _sort(child.value))]
    if isinstance(child, ast.With):
        return [
            (name, child.lineno, None)
            for item in child.items
            if item.optional_vars is not None
            for name in _target_names(item.optional_vars)
        ]
    return []


def _sort(value: ast.AST) -> str | None:
    """The static sort of an expression, when its form fixes one; None when it does not."""
    if isinstance(value, ast.Constant):
        return _NONE_SORT if value.value is None else type(value.value).__name__
    if isinstance(value, (ast.List, ast.ListComp)):
        return "list"
    if isinstance(value, (ast.Dict, ast.DictComp)):
        return "dict"
    if isinstance(value, (ast.Set, ast.SetComp)):
        return "set"
    if isinstance(value, ast.Tuple):
        return "tuple"
    if isinstance(value, ast.JoinedStr):
        return "str"
    if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id in _SORT_CALLS:
        return value.func.id
    return None


def _loads(node: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, list[int]]:
    """Each name's read lines, wherever the read is. A read inside an expression is still a read of the name it names."""
    found: dict[str, list[int]] = defaultdict(list)
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load):
            found[child.id].append(child.lineno)
    return dict(found)


def _aliases(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[tuple[int, str, str]]:
    """Each pure name-to-name assignment y = x, as (line, y, x)."""
    return [
        (child.lineno, child.targets[0].id, child.value.id)
        for child in ast.walk(node)
        if isinstance(child, ast.Assign)
        and len(child.targets) == 1
        and isinstance(child.targets[0], ast.Name)
        and isinstance(child.value, ast.Name)
    ]


def _self_attrs(node: ast.FunctionDef | ast.AsyncFunctionDef) -> frozenset[str]:
    return frozenset(
        child.attr
        for child in ast.walk(node)
        if isinstance(child, ast.Attribute) and _is_name(child.value, "self")
    )
