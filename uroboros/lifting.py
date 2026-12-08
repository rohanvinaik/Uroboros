"""Witness lifting (docs/RULINGS, 2026-12-04 approval of witness lifting; docs/INTENT_LANGUAGE.md, Witness lifting).

Frozen interface (L2, part 1):
    Lifted(code, history, params, grounding, detail): frozen dataclass. code is a checker code: "admitted",
        "unlifted" or "type_mismatch". history is the history with lifted literals replaced by Role terms, None when
        not admitted. params are the lifted roles (name, sort), in order of first occurrence; grounding is each
        role's witness literal, in params order. detail is "" when admitted, else names the call, argument and reason.
    lift(history, decl) -> Lifted: decl is a brief.Declarations.
    check_literals(history, decl) -> tuple[str, str]: (code, detail), code one of "admitted", "type_mismatch",
        "undeclared_call"; detail is "" when admitted (2C unit 2). The types of a history's literals with no lifting: the
        callable and its arguments are checked against the declarations; nothing is replaced and no role is made.

A proposed history is a witness, not the obligation. The checker lifts it into its relation, and never guesses.

The lifting rules:
    1. Argument literals. Each positional and keyword argument of a call (constructor, method or function, the
       implicit e0 included) that is a Lit fills a declared parameter, by position or by keyword. A parameter whose
       sort is "" (unannotated) gives "unlifted", naming the call and the parameter. When the parameter's sort is in
       values.SORTS and differs from the literal's sort, "type_mismatch" (an int literal is accepted for a float
       parameter; a bool is never an int). A nominal sort accepts any literal. Otherwise the literal becomes a role of
       the parameter's sort. An argument that is not a Lit is left as it is.
    2. Role names and co-reference. A lifted role is named <param>_<event> at its first occurrence (key_e1). A later
       argument literal that is values.same as an earlier lifted literal, for a role of the same sort, is that same
       role and is not renamed: equal values in the witness are read as the same thing. This is a reading, not a
       fact; the reviewer sees the grounding and confirms it or dissents.
    3. Expectation literals. In an assert or return term, a Lit that is values.same as a lifted literal is replaced
       by that role; any other literal stays a constant of the relation. A literal that matches the lifted literals
       of two different roles is "unlifted" (ambiguous co-reference), naming both roles.
    4. A container literal argument is one role of the parameter's sort; its elements are not lifted.
    5. Order is not changed: the events and their order stay as in the witness, and each Expect keeps its event.
    6. A role name that would collide with a result role of the history, or with a role already lifted, takes a
       trailing "_" until it is free.
    7. The lifted history is built as a histories.History; its ValueError is "unlifted" with its message.

The distinct-values convention (rulings, 2026-12-04, witness lifting): equal values in a witness mean the same thing,
and distinct things get distinct values. The reader is told so when it proposes a history. Where a witness reuses a
value for two things, lifting reads them as one role, so the approved example as written reads `n - 1` as
`n - value_e1`; a witness that means a count by 1 and a stored value by another number (`s.put("k", 7)`) keeps `1` a
constant. An expectation literal that matches two different roles is "unlifted", never guessed. The reviewer sees the
grounding and confirms the reading or dissents.

Standard library only.
"""

from dataclasses import dataclass, replace

from uroboros import brief, histories, terms, values


@dataclass(frozen=True)
class Lifted:
    code: str
    history: histories.History | None
    params: tuple[tuple[str, str], ...]
    grounding: tuple[tuple[str, object], ...]
    detail: str


@dataclass
class _Refusal(Exception):
    code: str
    detail: str


def lift(history: histories.History, decl: brief.Declarations) -> Lifted:
    lifter = _Lifter(decl, {call.result for call in history.calls if call.result is not None})
    try:
        calls = tuple(lifter.call(call) for call in history.calls)
        expects = tuple(lifter.expect(expect) for expect in history.expects)
        lifted = histories.History(calls, expects)
    except _Refusal as refusal:
        return Lifted(refusal.code, None, (), (), refusal.detail)
    except ValueError as exc:
        return Lifted("unlifted", None, (), (), str(exc))
    return Lifted("admitted", lifted, tuple(lifter.params), tuple(lifter.grounding), "")


def _unlifted(detail: str) -> _Refusal:
    return _Refusal("unlifted", detail)


class _Lifter:
    """The roles lifted so far, in order, with their witness literals and the class of each constructed result."""

    def __init__(self, decl: brief.Declarations, results: set[str]):
        self.decl = decl
        self.results = results
        self.paths = {callable_.path: callable_ for callable_ in decl.callables}
        self.params: list[tuple[str, str]] = []
        self.grounding: list[tuple[str, object]] = []
        self.classes: dict[str, str] = {}

    def call(self, call: histories.Call) -> histories.Call:
        callable_ = self._callable(call)
        if callable_.kind == "class" and call.result is not None:
            self.classes[call.result] = callable_.path[1]
        names = [param.name for param in callable_.params]
        if len(call.args) > len(names):
            raise _unlifted(f"{call.event} ({call.name}): more positional arguments than declared parameters")
        args = tuple(self._argument(call, callable_, names[index], arg) for index, arg in enumerate(call.args))
        kwargs = tuple((name, self._argument(call, callable_, name, value)) for name, value in call.kwargs)
        return replace(call, args=args, kwargs=kwargs)

    def _callable(self, call: histories.Call) -> brief.Callable:
        if call.receiver is None:
            path = (self.decl.module, call.name)
        elif call.receiver in self.classes:
            path = (self.decl.module, self.classes[call.receiver], call.name)
        else:
            raise _unlifted(f"{call.event} ({call.name}): receiver {call.receiver} is not a constructed instance")
        if path not in self.paths:
            raise _unlifted(f"{call.event} ({call.name}): not a declared callable")
        return self.paths[path]

    def _argument(self, call: histories.Call, callable_: brief.Callable, name: str, arg: terms.Term) -> terms.Term:
        if not isinstance(arg, terms.Lit):
            return arg
        declared = {param.name: param.sort for param in callable_.params}
        if name not in declared:
            raise _unlifted(f"{call.event} ({call.name}): {name} is not a declared parameter")
        sort = declared[name]
        _check_sort(call, name, sort, arg.value)
        return terms.Role(self._role(call, name, sort, arg.value), sort)

    def _role(self, call: histories.Call, param: str, sort: str, value: object) -> str:
        """The existing role for an equal literal of the same sort, else a new role named <param>_<event>."""
        for (name, role_sort), (_name, seen) in zip(self.params, self.grounding):
            if role_sort == sort and values.same(seen, value):
                return name
        name = f"{param}_{call.event}"
        while name in self.results or any(name == taken for taken, _sort in self.params):
            name += "_"
        self.params.append((name, sort))
        self.grounding.append((name, value))
        return name

    def expect(self, expect: histories.Expect) -> histories.Expect:
        if expect.term is None:
            return expect
        return replace(expect, term=self._expectation(expect.term))

    def _expectation(self, term: terms.Term) -> terms.Term:
        if isinstance(term, terms.Lit):
            return self._literal(term)
        if isinstance(term, (terms.Op, terms.Apply)):
            return replace(term, args=tuple(self._expectation(arg) for arg in term.args))
        if isinstance(term, terms.Quant):
            return replace(term, body=self._expectation(term.body))
        if isinstance(term, terms.Comp):
            return replace(term, source=self._expectation(term.source), body=self._expectation(term.body))
        return term

    def _literal(self, lit: terms.Lit) -> terms.Term:
        """The role whose witness literal is the same as this one; a constant when none; a refusal when two."""
        matches = [(name, sort) for (name, sort), (_name, seen) in zip(self.params, self.grounding)
                   if _same(seen, lit.value)]
        if not matches:
            return lit
        if len(matches) > 1:
            names = " and ".join(name for name, _sort in matches)
            raise _unlifted(f"ambiguous co-reference: the literal {lit.value!r} matches {names}")
        return terms.Role(*matches[0])


def _same(a: object, b: object) -> bool:
    try:
        return values.same(a, b)
    except ValueError:
        return False


def check_literals(history: histories.History, decl: brief.Declarations) -> tuple[str, str]:
    """The first refusal in call order, or admitted. Each call: its callable is declared and its receiver constructed; its
    arguments fill its declared parameters (not too many positionally, not a keyword that names no parameter or is given
    twice, not a positional-only parameter given by keyword, not a keyword-only parameter given positionally); every
    parameter without a default is filled; each literal argument has the sort its parameter declares."""
    lifter = _Lifter(decl, set())
    try:
        for call in history.calls:
            _check_call(lifter, call)
    except _Refusal as refusal:
        return refusal.code, refusal.detail
    return "admitted", ""


def _check_call(lifter: _Lifter, call: histories.Call) -> None:
    try:
        callable_ = lifter._callable(call)
    except _Refusal as refusal:
        raise _Refusal("undeclared_call", refusal.detail) from None
    if callable_.kind == "class" and call.result is not None:
        lifter.classes[call.result] = callable_.path[1]
    for param, arg in _bindings(call, callable_):
        if isinstance(arg, terms.Lit) and param.sort != "":
            try:
                _check_sort(call, param.name, param.sort, arg.value)
            except _Refusal as refusal:
                raise _Refusal("type_mismatch", refusal.detail) from None


def _bindings(call: histories.Call, callable_: brief.Callable) -> list[tuple[brief.Param, terms.Term]]:
    """Each argument of the call with the parameter it fills, in call order; a refusal when the signature cannot take the call."""
    positional = [param for param in callable_.params if param.kind != "keyword_only"]
    if len(call.args) > len(positional):
        raise _undeclared(call, "more positional arguments than declared parameters")
    pairs = list(zip(positional, call.args))
    by_name = {param.name: param for param in callable_.params}
    for name, value in call.kwargs:
        if name not in by_name:
            raise _undeclared(call, f"argument {name} is not a declared parameter")
        if by_name[name].kind == "positional_only":
            raise _undeclared(call, f"argument {name} is positional only")
        pairs.append((by_name[name], value))
    given = [param.name for param, _arg in pairs]
    for name in given:
        if given.count(name) > 1:
            raise _undeclared(call, f"argument {name} is given twice")
    for param in callable_.params:
        if not param.has_default and param.name not in given:
            raise _undeclared(call, f"argument {param.name} is missing")
    return pairs


def _undeclared(call: histories.Call, reason: str) -> _Refusal:
    return _Refusal("undeclared_call", f"{call.event} ({call.name}): {reason}")


def _check_sort(call: histories.Call, param: str, sort: str, value: object) -> None:
    where = f"{call.event} ({call.name}) argument {param}"
    if sort == "":
        raise _unlifted(f"{where}: the parameter is unannotated, so the literal has no declared role")
    try:
        literal_sort = values.sort_of(value)
    except ValueError as exc:
        raise _unlifted(f"{where}: {exc}") from exc
    if sort not in values.SORTS or sort == literal_sort or (sort == "float" and literal_sort == "int"):
        return
    raise _Refusal("type_mismatch", f"{where}: a {literal_sort} literal for a parameter declared {sort}")
