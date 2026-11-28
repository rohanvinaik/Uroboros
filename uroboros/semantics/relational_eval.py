"""Evaluate finite ``semantic.contract/1`` obligations and a Boolean query.

``evaluate(contract, facts, query, limits=None)`` returns ``code``, ``forced``,
``support``, ``witnesses`` and ``work``. The exact contract receipt is rechecked;
all facts must be admitted by the caller on that contract's basis, and their IDs
must not match obligation IDs. For an output role, query equality with each
value in its declared domain: a positive model warrants permission, refutation
rules that value out, and an unresolved bound is not a negative label.
Inconsistency is separate from refutation.

Support on decided results is the full current fact/obligation ID list, in input
order within each group. It is sufficient relative to the exact contract (which
supplies domains and definitions) and query, not a minimal or independent proof
core. No support is imported from prior receipts. On a bound, witnesses may
survive, but no forced facts or complete-search support are emitted.

Work counts tried full assignments and interpreted term steps, including local
narrowing (domain intersections charge one step per input value). Hard ceilings
are 65,536 assignments, 1,000,000 steps, 192 nested interpreter frames and 4096
bits per computed integer. Hitting a ceiling stops the search, never returns
semantic false on its own.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from itertools import product

from .relational_contract import _fields, _Invalid, _prepare, _text, _value_key, _wire


class _Bounded(Exception):
    pass


_DEFAULTS = {"assignments": 4096, "steps": 100000}
_CEILINGS = {"assignments": 65536, "steps": 1000000}
_MAX_DEPTH = 192
_MAX_INTEGER = 4096


@dataclass
class _Work:
    limits: dict
    assignments: int = 0
    steps: int = 0

    def step(self, count=1):
        if self.steps + count > self.limits["steps"]:
            raise _Bounded
        self.steps += count

    def assignment(self):
        if self.assignments == self.limits["assignments"]:
            raise _Bounded
        self.assignments += 1

    def receipt(self):
        return {"assignments": self.assignments, "steps": self.steps}


def _limits(value):
    if value is None:
        return _DEFAULTS.copy()
    value = _wire(value)
    if (
        type(value) is not dict
        or value.keys() - _DEFAULTS.keys()
        or any(type(n) is not int or n < 0 for n in value.values())
    ):
        raise _Invalid("limits must contain nonnegative integer assignments or steps")
    return {
        name: min(value.get(name, default), _CEILINGS[name])
        for name, default in _DEFAULTS.items()
    }


def _language(contract):
    if not _fields(contract, "code", "contract", "basis", "meaning"):
        raise _Invalid("expected a validated contract receipt")
    for key in ("code", "basis", "meaning"):
        if type(contract[key]) is not str or len(contract[key]) > 64:
            raise _Invalid("malformed contract identity")
    if contract["code"] != "semantic_contract:ready":
        raise _Invalid("expected a ready contract receipt")
    ready, language = _prepare(contract["contract"])
    if contract["basis"] != ready["basis"] or contract["meaning"] != ready["meaning"]:
        raise _Invalid("contract receipt does not match its document")
    return ready["basis"], language


def _facts(facts, basis, language):
    facts = _wire(facts)
    if type(facts) is not list:
        raise _Invalid("expected a list of admitted facts")
    allowed = tuple(
        {_value_key(value) for value in domain} for domain in language.domains
    )
    obligation_ids = {name for name, _ in language.obligations}
    admitted, bound, conflict = {}, {}, False
    for fact in facts:
        if not _fields(fact, "id", "basis", "bindings"):
            raise _Invalid("malformed admitted fact")
        name = _text(fact["id"])
        if name in obligation_ids:
            raise _Invalid(f"fact ID collides with obligation ID: {name}")
        if fact["basis"] != basis or type(fact["bindings"]) is not dict:
            raise _Invalid(f"foreign basis or malformed fact bindings: {name}")
        keys = {}
        for role, value in fact["bindings"].items():
            if role not in language.names or type(value) in (list, dict):
                raise _Invalid(f"unknown role or malformed fact binding: {role}")
            index = language.names[role]
            key = _value_key(value)
            if key not in allowed[index]:
                raise _Invalid(f"fact value outside declared domain: {role}")
            keys[index] = key
            if index in bound and _value_key(bound[index]) != key:
                conflict = True
            bound[index] = value
        if name in admitted and admitted[name] != keys:
            raise _Invalid(f"fact ID reused for different bindings: {name}")
        admitted[name] = keys
    return list(admitted), bound, conflict


@dataclass
class _CallFrame:
    args: tuple
    caller: _CallFrame | None
    caller_bound: tuple
    memo: dict = field(default_factory=dict)


class _Interpreter:
    def __init__(self, language, work):
        self.language = language
        self.work = work

    def run(self, term, values, frame: _CallFrame | None = None, bound=(), depth=0):
        if depth >= _MAX_DEPTH:
            raise _Bounded
        self.work.step()
        depth += 1
        tag, value, children = term.tag, term.value, term.children
        if tag == "literal":
            return value
        if tag == "global":
            return values[value]
        if tag == "local":
            if frame is None:
                return bound[value]
            arity = len(frame.args)
            if value >= arity:
                return bound[value - arity]
            if value not in frame.memo:
                frame.memo[value] = self.run(
                    frame.args[value],
                    values,
                    frame.caller,
                    frame.caller_bound,
                    depth,
                )
            return frame.memo[value]
        if tag == "call":
            # Call-by-need implements simultaneous substitution without expanding
            # the syntax. Arguments see the caller's lexical scope; a definition
            # body sees only its own formals and the global assignment.
            _, body = self.language.definitions[value]
            return self.run(body, values, _CallFrame(children, frame, bound), (), depth)
        if tag == "quantifier":
            mode, index = value
            stop = mode == "any"
            for item in self.language.domains[index]:
                if self.run(children[0], values, frame, (*bound, item), depth) is stop:
                    return stop
            return not stop

        left = self.run(children[0], values, frame, bound, depth)
        if value == "not":
            return not left
        if value == "if":
            return self.run(children[1 if left else 2], values, frame, bound, depth)
        if value == "and" and not left:
            return False
        if (value == "or" and left) or (value == "implies" and not left):
            return True
        right = self.run(children[1], values, frame, bound, depth)
        if value in ("and", "or", "implies"):
            return right
        if value == "eq":
            return _value_key(left) == _value_key(right)
        if value == "lt":
            return left < right
        if value == "le":
            return left <= right
        if value == "add":
            result = left + right
        elif value == "sub":
            result = left - right
        else:  # mul
            result = left * right
        if result.bit_length() > _MAX_INTEGER:
            raise _Bounded
        return result


def _intersection(term, domains, work):
    """Local exact narrowing for equality between two ordinary roles."""
    if (
        term.tag != "op"
        or term.value != "eq"
        or any(arg.tag != "global" for arg in term.children)
    ):
        return ()
    left, right = (arg.value for arg in term.children)
    first, second = domains[left], domains[right]
    work.step(len(first) + len(second))
    shared = {_value_key(value) for value in first} & {
        _value_key(value) for value in second
    }
    return (
        (left, tuple(value for value in first if _value_key(value) in shared)),
        (right, tuple(value for value in second if _value_key(value) in shared)),
    )


def _narrow(domains, obligations, interpreter):
    """Remove only impossible values; certify constraints that need no recheck."""
    active = set(range(len(obligations)))
    queue = deque(range(len(obligations)))
    queued = active.copy()
    watchers = [[] for _ in domains]
    for index, (_, term) in enumerate(obligations):
        for role in term.free:
            watchers[role].append(index)
    values = [domain[0] for domain in domains]
    equalities = set()
    while queue:
        index = queue.popleft()
        queued.remove(index)
        _, term = obligations[index]
        unbound = [role for role in term.free if len(domains[role]) > 1]
        if not unbound:
            if not interpreter.run(term, values):
                return None
            active.remove(index)
            continue
        if len(unbound) == 1:
            role = unbound[0]
            kept = []
            for value in domains[role]:
                values[role] = value
                if interpreter.run(term, values):
                    kept.append(value)
            active.remove(index)  # true on every surviving assignment
            changes = ((role, tuple(kept)),)
        else:
            changes = _intersection(term, domains, interpreter.work)
            if changes:
                equalities.add(index)
        for role, domain in changes:
            if not domain:
                return None
            values[role] = domain[0]
            if len(domain) != len(domains[role]):
                domains[role] = domain
                for dependent in watchers[role]:
                    # A general constraint only becomes eligible on a new singleton;
                    # direct equality can also use a narrowing to a plural set.
                    if (
                        dependent in active
                        and dependent not in queued
                        and (len(domain) == 1 or dependent in equalities)
                        and dependent != index
                    ):
                        queue.append(dependent)
                        queued.add(dependent)
    return [term for index, (_, term) in enumerate(obligations) if index in active]


def _receipt(code, work, forced=None, support=None, witnesses=None, detail=None):
    result = {
        "code": f"semantic_eval:{code}",
        "forced": {} if forced is None else forced,
        "support": [] if support is None else support,
        "witnesses": {} if witnesses is None else witnesses,
        "work": work.receipt(),
    }
    if detail is not None:
        result["detail"] = detail
    return result


def _search(domains, obligations, term, interpreter, witnesses):
    names = interpreter.language.names
    forced = None
    for values in product(*domains):
        interpreter.work.assignment()
        if not all(interpreter.run(obligation, values) for obligation in obligations):
            continue
        sign = "positive" if interpreter.run(term, values) else "negative"
        if sign not in witnesses:
            witnesses[sign] = {name: values[index] for name, index in names.items()}
        if forced is None:
            forced = witnesses[sign].copy()
        elif forced:
            forced = {
                name: value
                for name, value in forced.items()
                if _value_key(value) == _value_key(values[names[name]])
            }
    return forced


def evaluate(contract, facts, query, limits=None) -> dict:
    work = _Work(_DEFAULTS)
    try:
        work.limits = _limits(limits)
        basis, language = _language(contract)
        query = language.predicate(_wire(query))
        fact_ids, bound, conflict = _facts(facts, basis, language)
    except _Invalid as exc:
        return _receipt("invalid", work, detail=str(exc))

    support = [*fact_ids, *(name for name, _ in language.obligations)]
    if conflict:
        return _receipt("inconsistent", work, support=support)
    domains = [
        (bound[index],) if index in bound else domain
        for index, domain in enumerate(language.domains)
    ]
    interpreter = _Interpreter(language, work)
    witnesses = {}
    try:
        obligations = _narrow(domains, language.obligations, interpreter)
        if obligations is None:
            return _receipt("inconsistent", work, support=support)
        forced = _search(domains, obligations, query, interpreter, witnesses)
    except _Bounded:
        return _receipt("bounded", work, witnesses=witnesses)

    if forced is None:
        code = "inconsistent"
    elif len(witnesses) == 2:
        code = "open"
    elif "positive" in witnesses:
        code = "entailed"
    else:
        code = "refuted"
    return _receipt(code, work, forced=forced, support=support, witnesses=witnesses)
