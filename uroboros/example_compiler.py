"""The example compiler (docs/BUILD_SPEC.md, 2C unit 3; docs/INTENT_LANGUAGE.md, Examples). Each example block of a brief becomes a
known obligation, with no model call, or a refusal that names its line.

Frozen interface (2C unit 3):
    SOURCE = "example_compiler": the code source of these refusals (codes.TABLE).
    Group(line, source, expected, expected_line): frozen. line is the 1-based line of the group's first prompt; source is the
        prompt line and its continuation lines, joined by "\\n"; expected is the group's expected lines, in order;
        expected_line is the 1-based line of the first expected line, 0 when there is none.
    Compiled(block_id, code, obligation, history, detail, line, obligations): frozen. code is "compiled", "syntax", "undeclared_call" or
        "type_mismatch". obligation is the point Obligation or the HistoryObligation when compiled, else None; history is
        the parsed history (literal arguments kept), else None. detail is "" when compiled; line is 0 when compiled. obligations
        is every obligation of the block, in order: (obligation,) for a block that compiles to one, the points of a block
        of calls of declared top-level functions (below) with obligation the first of them, () when refused.
    groups(block, text) -> tuple[Group, ...]
    lower(grouped) -> str: the straight-line Python of the groups. A lowering refusal is ValueError(line, detail).
    compile_block(block, brief) -> Compiled
    compile_all(brief) -> tuple[Compiled, ...]: one per block, in block order.

The lowering (decision S4): a group with no expected line is its source as it stands; a group whose first expected line starts
with "Traceback" is `with raises(Name):` over its source, which must be one call; any other group is `assert (source) == expected`,
the source parenthesised unless it is an atom, the expected value parenthesised only when it is a tuple. The lowered text is read
by proposal_history.parse_history, and the literals are checked by lifting.check_literals.

A unary minus on a numeric constant in a call's argument or an expectation is folded into the literal (the lead's decision,
2026-12-06; nothing else is folded), and so is one inside a list, tuple, set or dict literal, which the expression parser reads as
`ast.literal_eval` does (the lead's ruling, 2026-12-06). A compiled block is a point Obligation when it is one group, a call statement of a declared function with a declared return, its
every parameter given a literal, and it states a value or a raise (decision 9, S19). A block of several groups, each of which is such
a call (no receiver, no assignment), is one point Obligation per call, ids `x1.1`, `x1.2`, ... (the lead's decision, 2026-12-06: a
function has no receiver state for the calls to share). Every other compiled block is a HistoryObligation, scoped to the one class
its calls name, else the module.

A history whose event is named `before` or `after` is refused as `syntax`, naming the group's line (Phase 2M, unit 5, rule 4: they
are the call's own events). This module imports no model module: a compiled example makes no model call.
"""

import ast
import keyword
from dataclasses import dataclass, replace

from uroboros import histories, lifting, proposal_history, terms
from uroboros.abstract_value import RESERVED_EVENTS
from uroboros.brief import Brief, Callable, Declarations, ExampleBlock, line_of, roles_for
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised

SOURCE = "example_compiler"

# A source or expected expression that binds tighter than "==" needs no parentheses.
_ATOMS = (ast.Call, ast.Name, ast.Attribute, ast.Constant, ast.Subscript, ast.List, ast.Dict, ast.Set)


@dataclass(frozen=True)
class Group:
    line: int
    source: str
    expected: tuple[str, ...]
    expected_line: int


@dataclass(frozen=True)
class Compiled:
    block_id: str
    code: str
    obligation: Obligation | HistoryObligation | None
    history: histories.History | None
    detail: str
    line: int
    obligations: tuple[Obligation | HistoryObligation, ...] = ()

    def __post_init__(self):
        if not self.obligations and self.obligation is not None:
            object.__setattr__(self, "obligations", (self.obligation,))


@dataclass
class _Open:
    line: int
    source: list[str]
    expected: list[str]
    expected_line: int


def groups(block: ExampleBlock, text: str) -> tuple[Group, ...]:
    """A group is a prompt line, its continuation lines, and the expected lines that follow up to the next prompt."""
    found: list[_Open] = []
    for line in block.lines:
        if line.kind == "prompt":
            found.append(_Open(line_of(text, line.start), [line.text], [], 0))
        elif line.kind == "continuation":
            found[-1].source.append(line.text)
        else:
            current = found[-1]
            if not current.expected:
                current.expected_line = line_of(text, line.start)
            current.expected.append(line.text)
    return tuple(Group(g.line, "\n".join(g.source), tuple(g.expected), g.expected_line) for g in found)


def lower(grouped: tuple[Group, ...]) -> str:
    return "\n".join(_lower_group(group) for group in grouped)


def _lower_group(group: Group) -> str:
    if not group.expected:
        return group.source
    if group.expected[0].startswith("Traceback"):
        return _lower_raise(group)
    return _lower_value(group)


def _lower_raise(group: Group) -> str:
    node = _expression(group, "a raise is stated by one call, with no assignment")
    if not isinstance(node, ast.Call):
        raise ValueError(group.line, "a raise is stated by one call, with no assignment")
    name = _exception_name(group)
    body = "\n".join("    " + line for line in group.source.split("\n"))
    return f"with raises({name}):\n{body}"


def _exception_name(group: Group) -> str:
    """The class named on the last expected line, `Name` or `Name: message` (a dotted name gives its last part)."""
    last_line = group.expected_line + len(group.expected) - 1
    head = group.expected[-1].split(":", 1)[0].strip()
    name = head.rsplit(".", 1)[-1]
    if not name.isidentifier() or keyword.iskeyword(name):
        raise ValueError(last_line, f"the exception {head!r} is not a class name")
    return name


def _lower_value(group: Group) -> str:
    text = "\n".join(group.expected)
    try:
        expected = ast.parse(text, mode="eval").body
        ast.literal_eval(expected)
    except (SyntaxError, ValueError, TypeError):
        raise ValueError(group.expected_line, "an expected value is a Python literal") from None
    node = _expression(group, "an expected value follows a statement that has no value")
    source = group.source if isinstance(node, _ATOMS) else f"({group.source})"
    value = f"({text})" if isinstance(expected, ast.Tuple) else text
    return f"assert {source} == {value}"


def _expression(group: Group, refusal: str) -> ast.expr:
    """The one expression a group's source is; a refusal of the group's line otherwise."""
    try:
        tree = ast.parse(group.source, mode="exec")
    except SyntaxError as exc:
        raise ValueError(group.line, exc.msg) from None
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.Expr):
        raise ValueError(group.line, refusal)
    return tree.body[0].value


def compile_block(block: ExampleBlock, brief: Brief) -> Compiled:
    decl = brief.declarations
    grouped = groups(block, brief.text)
    if not any(group.expected for group in grouped):
        detail = "an example states nothing: no expected value and no Traceback"
        return _refused(block, "syntax", detail, line_of(brief.text, block.start))
    history: histories.History | None = None
    for count in range(1, len(grouped) + 1):
        code, detail, line, history = _judge(grouped[:count], decl)
        if code != "compiled":
            return _refused(block, code, detail, line)
    if history is None:
        raise AssertionError("an example with a group compiles to a history")
    history = _folded(history)
    found = _points(block, grouped, decl) or (_obligation(block, grouped, history, decl),)
    return Compiled(block.id, "compiled", found[0], history, "", 0, found)


def _folded(history: histories.History) -> histories.History:
    """The history with each unary minus on a numeric constant folded into the literal, as ast.literal_eval reads `-1` and `-1.5`
    (the lead's decision, 2026-12-06). Nothing else is folded."""
    calls = tuple(replace(call, args=tuple(_fold(arg) for arg in call.args),
                          kwargs=tuple((name, _fold(value)) for name, value in call.kwargs)) for call in history.calls)
    expects = tuple(replace(expect, term=None if expect.term is None else _fold(expect.term)) for expect in history.expects)
    return histories.History(calls, expects)


def _fold(term: terms.Term) -> terms.Term:
    if not isinstance(term, Op):
        return term
    if term.name == "neg" and len(term.args) == 1 and _is_number(term.args[0]):
        return Lit(-term.args[0].value)  # type: ignore[union-attr]
    return Op(term.name, tuple(_fold(arg) for arg in term.args))


def _is_number(term: terms.Term) -> bool:
    return isinstance(term, Lit) and type(term.value) in (int, float)


def compile_all(brief: Brief) -> tuple[Compiled, ...]:
    return tuple(compile_block(block, brief) for block in brief.examples)


def _refused(block: ExampleBlock, code: str, detail: str, line: int) -> Compiled:
    return Compiled(block.id, code, None, None, detail, line)


def _judge(grouped: tuple[Group, ...], decl: Declarations) -> tuple[str, str, int, histories.History | None]:
    """(code, detail, line, history) of the groups read alone: "compiled" with the history, or the refusal and its line.
    A refusal of the lowering names its own group; every other refusal names the last group of the tuple."""
    try:
        text = lower(grouped)
    except ValueError as exc:
        line, detail = exc.args
        return "syntax", detail, line, None
    code, history, detail = proposal_history.parse_history(text, decl)
    if code == "unsupported_form":
        code = "syntax"
    if code != "admitted" or history is None:
        return code, detail, grouped[-1].line, None
    reserved = _reserved_event(history)
    if reserved is not None:
        return "syntax", f"the event {reserved} is reserved for the call under obligation", grouped[-1].line, None
    code, detail = lifting.check_literals(history, decl)
    if code != "admitted":
        return code, detail, grouped[-1].line, None
    return "compiled", "", 0, history


def _reserved_event(history: histories.History) -> str | None:
    """The first event of the history named `before` or `after`, which are the call's own events (Phase 2M, unit 5, rule 4)."""
    events = [call.event for call in history.calls] + [expect.event for expect in history.expects]
    return next((event for event in events if event in RESERVED_EVENTS), None)


def _points(block: ExampleBlock, grouped: tuple[Group, ...], decl: Declarations) -> tuple[Obligation, ...]:
    """One point obligation per group, ids `x1.1`, `x1.2`, ..., when the block has several groups and each is a point example read
    alone (a call of a declared top-level function that states a value or a raise); () otherwise (the lead's decision, 2026-12-06)."""
    if len(grouped) < 2:
        return ()
    found: list[Obligation] = []
    for number, group in enumerate(grouped, 1):
        code, _detail, _line, alone = _judge((group,), decl)
        if code != "compiled" or alone is None:
            return ()
        point = _point(block, (group,), _folded(alone), decl, f"{block.id}.{number}")
        if point is None:
            return ()
        found.append(point)
    return tuple(found)


def _obligation(block: ExampleBlock, grouped: tuple[Group, ...], history: histories.History,
                decl: Declarations) -> Obligation | HistoryObligation:
    point = _point(block, grouped, history, decl)
    if point is not None:
        return point
    return HistoryObligation(block.id, "required", history, (), (), _scope_of(history, decl), "known",
                             _provenance(block))


def _point(block: ExampleBlock, grouped: tuple[Group, ...], history: histories.History,
           decl: Declarations, ob_id: str = "") -> Obligation | None:
    """The point obligation of a single call of a declared function with a declared return (decision 9); None otherwise."""
    if len(grouped) != 1 or len(history.calls) != 1 or not grouped[0].expected or not _is_call(grouped[0].source):
        return None
    call = history.calls[0]
    if call.receiver is not None:
        return None
    declared = _callable_at(decl, (decl.module, call.name))
    if declared is None or declared.kind != "function" or declared.returns == "":
        return None
    args = _literal_arguments(call, declared)
    if args is None:
        return None
    if grouped[0].expected[0].startswith("Traceback"):
        exception = history.expects[0].exception
        if exception is None:
            return None
        expected: object = Raised(exception)
    else:
        expected = ast.literal_eval("\n".join(grouped[0].expected))
    names = {param.name for param in declared.params}
    result = next(name for name in roles_for(decl, declared.path) if name not in names)
    body = Op("eq", (Role(result, declared.returns), Lit(expected)))
    conjuncts = tuple(Op("eq", (Role(param.name, param.sort), args[param.name])) for param in declared.params)
    applicability = _conjunction(conjuncts)
    return Obligation(ob_id or block.id, "required", body, Scope(Unit("function", declared.path)), "known",
                      _provenance(block), applicability=applicability)


def _conjunction(conjuncts: tuple[terms.Term, ...]) -> terms.Term:
    if not conjuncts:
        return Lit(True)
    if len(conjuncts) == 1:
        return conjuncts[0]
    return Op("and", conjuncts)


def _literal_arguments(call: histories.Call, declared: Callable) -> dict[str, Lit] | None:
    """Each declared parameter's argument, when every parameter is given a literal; None otherwise."""
    positional = [param.name for param in declared.params if param.kind != "keyword_only"]
    given: dict[str, terms.Term] = dict(zip(positional, call.args))
    for name, value in call.kwargs:
        given[name] = value
    if set(given) != {param.name for param in declared.params}:
        return None
    if not all(isinstance(arg, Lit) for arg in given.values()):
        return None
    return {name: arg for name, arg in given.items() if isinstance(arg, Lit)}


def _is_call(source: str) -> bool:
    """Whether the source is one expression statement that is a call."""
    try:
        tree = ast.parse(source, mode="exec")
    except SyntaxError:
        return False
    return len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Call)


def _callable_at(decl: Declarations, path: tuple[str, ...]) -> Callable | None:
    for candidate in decl.callables:
        if candidate.path == path:
            return candidate
    return None


def _scope_of(history: histories.History, decl: Declarations) -> Scope:
    """The class the calls name (a constructor, or a call on a receiver a constructor made), else the module."""
    kinds = {candidate.path: candidate.kind for candidate in decl.callables}
    constructed: dict[str, str] = {}
    named: set[str] = set()
    for call in history.calls:
        if call.receiver is None:
            if kinds.get((decl.module, call.name)) == "class":
                named.add(call.name)
                if call.result is not None:
                    constructed[call.result] = call.name
        else:
            named.add(constructed[call.receiver])
    if len(named) == 1:
        return Scope(Unit("class", (decl.module, next(iter(named)))))
    return Scope(Unit("module", (decl.module,)))


def _provenance(block: ExampleBlock) -> Provenance:
    return Provenance("brief", (block.start, block.end))
