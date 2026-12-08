"""Single-obligation proposals as restricted Python expressions (docs/RULINGS, 2026-12-04 approval of the L2 proposal
forms and the expression subset; docs/BUILD_SPEC.md, L2).

Frozen interface (L2, part 1):
    Parsed(code, term, detail): frozen dataclass. code is a checker code (codes.codes_of("checker")). term is a
        terms.Term when code is "admitted", else None. detail is "" when admitted; otherwise it says what was refused,
        naming the node type or the name.
    parse_expr(text, roles) -> Parsed: roles maps each declared role name to its sort. The text is parsed with
        ast in eval mode. A SyntaxError is "syntax".
    render_term(term) -> str: the inverse of parse_expr for the approved subset. Binary, compare and boolean
        sub-expressions are fully parenthesized; AtEvent renders as "role@event" (display only, not Python); an Apply
        has no Python form in the subset and raises ValueError.

Node mapping (anything not listed is "unsupported_form", naming the node type):
    Name: a binder of an enclosing all/any is Var(binder); a name in roles is Role(name, sort); otherwise
        "undeclared_call" naming the name. A binder shadows a role of the same name, as in Python.
    Constant of type int, float, str, bool or None is Lit. List, Tuple, Set and Dict displays whose elements are all
        constants (a unary minus on an int or float constant counts as one, as ast.literal_eval reads it) are Lit of that Python value.
    BinOp Add, Sub, Mult, Div, FloorDiv, Mod -> add, sub, mul, truediv, floordiv, mod. UnaryOp USub -> neg, Not -> not.
    Compare: each pair is eq, ne, lt, le, gt, ge, in, not_in; a chain is an "and" of the pairs.
    BoolOp And, Or -> "and", "or" over all operands. IfExp -> ifelse(test, body, orelse).
    Subscript with a non-slice index -> getitem(value, index); a Slice is unsupported_form.
    Call to len, min, max, abs, sorted, sum or round with positional arguments only -> Op of that name. set(t), one positional
    argument -> distinct(t); render_term shows distinct(t) as set(t) only as the argument of len, min, max or sorted. Keywords are
        unsupported_form. all or any with exactly one generator argument (one generator, a Name target, a Name iter,
        no ifs, not async) -> Quant(kind, binder, domain, body); a Name iter that is not a role is "undeclared_call"
        naming it, and any other shape of all or any is unsupported_form. Any other call is "undeclared_call" naming
        the function.
    Operator arity errors from terms.Op are unsupported_form.
    type_mismatch: a comparison (eq, ne, lt, le, gt, ge) or arithmetic operator whose two operands are each a Role or
        a Lit, with both sorts in values.SORTS and different. int with float is allowed in arithmetic and ordering.
        bool never mixes with int. in and not_in are not checked. The detail names the operator and the pair.

Standard library only.
"""

import ast
from collections.abc import Callable
from dataclasses import dataclass

from uroboros import terms, values

_BINOPS: dict[type, str] = {
    ast.Add: "add",
    ast.Sub: "sub",
    ast.Mult: "mul",
    ast.Div: "truediv",
    ast.FloorDiv: "floordiv",
    ast.Mod: "mod",
}
_UNARYOPS: dict[type, str] = {ast.USub: "neg", ast.Not: "not"}
_CMPOPS: dict[type, str] = {
    ast.Eq: "eq",
    ast.NotEq: "ne",
    ast.Lt: "lt",
    ast.LtE: "le",
    ast.Gt: "gt",
    ast.GtE: "ge",
    ast.In: "in",
    ast.NotIn: "not_in",
}
_BOOLOPS: dict[type, str] = {ast.And: "and", ast.Or: "or"}
_BUILTINS = frozenset({"len", "min", "max", "abs", "sorted", "sum", "round"})
_SET_CALL = "set"  # set(t) is the intent language's distinct(t)
_ORDER_FREE = ("len", "min", "max", "sorted")  # where set(t) in place of distinct(t) reads back as the same term
_QUANTS = frozenset({"all", "any"})
_ARITHMETIC = frozenset({"add", "sub", "mul", "truediv", "floordiv", "mod"})
_ORDERING = frozenset({"lt", "le", "gt", "ge"})
_TYPED = _ARITHMETIC | _ORDERING | {"eq", "ne"}
_NUMERIC = _ARITHMETIC | _ORDERING
_LITERAL_TYPES = (int, float, str, bool)


@dataclass(frozen=True)
class Parsed:
    code: str
    term: terms.Term | None
    detail: str


class _Refusal(Exception):
    """A refused node: the checker code and what was refused."""

    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code
        self.detail = detail


def parse_expr(text: str, roles: dict[str, str]) -> Parsed:
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        return Parsed("syntax", None, exc.msg)
    try:
        term = _Builder(roles).build(tree.body)
    except _Refusal as refusal:
        return Parsed(refusal.code, None, refusal.detail)
    return Parsed("admitted", term, "")


def _unsupported(node: ast.AST) -> _Refusal:
    return _Refusal("unsupported_form", f"{type(node).__name__} is outside the expression subset")


def _op(name: str, *args: terms.Term) -> terms.Term:
    try:
        return terms.Op(name, tuple(args))
    except ValueError as exc:
        raise _Refusal("unsupported_form", str(exc)) from exc


def _literal(node: ast.expr) -> object:
    if _negative_number(node):
        return -node.operand.value  # type: ignore[attr-defined]
    if not isinstance(node, ast.Constant):
        raise _unsupported(node)
    value = node.value
    if value is None or type(value) in _LITERAL_TYPES:
        return value
    raise _Refusal("unsupported_form", f"constant of type {type(value).__name__} is outside the expression subset")


def _negative_number(node: ast.expr) -> bool:
    """A unary minus on an int or float constant, as ast.literal_eval reads it inside a display (2C, the lead's ruling of
    2026-12-06). Only a display element or key or value takes it here; a top-level unary minus is an Op (neg)."""
    return (isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            and type(node.operand.value) in (int, float))


def _static_sort(term: terms.Term) -> str | None:
    """The sort of a Role or a Lit when it is one of values.SORTS, else None (the check is skipped)."""
    if isinstance(term, terms.Role):
        return term.sort if term.sort in values.SORTS else None
    if isinstance(term, terms.Lit):
        try:
            sort = values.sort_of(term.value)
        except ValueError:
            return None
        return sort if sort in values.SORTS else None
    return None


def _check_types(name: str, left: terms.Term, right: terms.Term) -> None:
    if name not in _TYPED:
        return
    sort_left, sort_right = _static_sort(left), _static_sort(right)
    if sort_left is None or sort_right is None or sort_left == sort_right:
        return
    if {sort_left, sort_right} == {"int", "float"} and name in _NUMERIC:
        return
    raise _Refusal("type_mismatch", f"{name} between {sort_left} and {sort_right}")


class _Builder:
    def __init__(self, roles: dict[str, str], binders: frozenset[str] = frozenset()):
        self.roles = roles
        self.binders = binders

    def build(self, node: ast.expr) -> terms.Term:
        if isinstance(node, ast.Name):
            return self._name(node)
        if isinstance(node, ast.Constant):
            return terms.Lit(_literal(node))
        if isinstance(node, (ast.List, ast.Tuple, ast.Set, ast.Dict)):
            return terms.Lit(self._display(node))
        if isinstance(node, ast.BinOp):
            return self._binop(node)
        if isinstance(node, ast.UnaryOp):
            return self._unaryop(node)
        if isinstance(node, ast.Compare):
            return self._compare(node)
        if isinstance(node, ast.BoolOp):
            return self._boolop(node)
        if isinstance(node, ast.IfExp):
            return _op("ifelse", self.build(node.test), self.build(node.body), self.build(node.orelse))
        if isinstance(node, ast.Subscript):
            return self._subscript(node)
        if isinstance(node, ast.Call):
            return self._call(node)
        raise _unsupported(node)

    def _name(self, node: ast.Name) -> terms.Term:
        if node.id in self.binders:
            return terms.Var(node.id)
        if node.id in self.roles:
            return terms.Role(node.id, self.roles[node.id])
        raise _Refusal("undeclared_call", node.id)

    def _display(self, node: ast.List | ast.Tuple | ast.Set | ast.Dict) -> object:
        if isinstance(node, ast.Dict):
            return self._dict_display(node)
        elements = [_literal(element) for element in node.elts]
        if isinstance(node, ast.List):
            return elements
        if isinstance(node, ast.Tuple):
            return tuple(elements)
        return set(elements)

    def _dict_display(self, node: ast.Dict) -> dict[object, object]:
        if any(key is None for key in node.keys):
            raise _Refusal("unsupported_form", "dict unpacking is outside the expression subset")
        keys = [_literal(key) for key in node.keys if key is not None]
        return dict(zip(keys, [_literal(value) for value in node.values]))

    def _binop(self, node: ast.BinOp) -> terms.Term:
        name = _BINOPS.get(type(node.op))
        if name is None:
            raise _Refusal("unsupported_form", f"operator {type(node.op).__name__} is outside the expression subset")
        left, right = self.build(node.left), self.build(node.right)
        _check_types(name, left, right)
        return _op(name, left, right)

    def _unaryop(self, node: ast.UnaryOp) -> terms.Term:
        name = _UNARYOPS.get(type(node.op))
        if name is None:
            raise _Refusal("unsupported_form", f"operator {type(node.op).__name__} is outside the expression subset")
        return _op(name, self.build(node.operand))

    def _compare(self, node: ast.Compare) -> terms.Term:
        operands = [self.build(node.left)] + [self.build(comparator) for comparator in node.comparators]
        pairs: list[terms.Term] = []
        for op, left, right in zip(node.ops, operands, operands[1:]):
            name = _CMPOPS.get(type(op))
            if name is None:
                raise _Refusal("unsupported_form", f"operator {type(op).__name__} is outside the expression subset")
            _check_types(name, left, right)
            pairs.append(_op(name, left, right))
        return pairs[0] if len(pairs) == 1 else _op("and", *pairs)

    def _boolop(self, node: ast.BoolOp) -> terms.Term:
        name = _BOOLOPS[type(node.op)]
        return _op(name, *(self.build(value) for value in node.values))

    def _subscript(self, node: ast.Subscript) -> terms.Term:
        if isinstance(node.slice, ast.Slice):
            raise _unsupported(node.slice)
        return _op("getitem", self.build(node.value), self.build(node.slice))

    def _call(self, node: ast.Call) -> terms.Term:
        func = node.func
        if isinstance(func, ast.Name) and func.id in _QUANTS:
            return self._quant(node, func.id)
        if isinstance(func, ast.Name) and func.id in _BUILTINS:
            return self._builtin(node, func.id)
        if isinstance(func, ast.Name) and func.id == _SET_CALL:
            return self._set(node)
        raise _Refusal("undeclared_call", ast.unparse(func))

    def _builtin(self, node: ast.Call, name: str) -> terms.Term:
        if node.keywords:
            raise _Refusal("unsupported_form", f"keyword arguments to {name} are outside the expression subset")
        return _op(name, *(self.build(arg) for arg in node.args))

    def _set(self, node: ast.Call) -> terms.Term:
        if node.keywords or len(node.args) != 1:
            raise _Refusal("unsupported_form", "set takes one positional argument")
        return _op("distinct", self.build(node.args[0]))

    def _quant(self, node: ast.Call, kind: str) -> terms.Term:
        parts = _quant_parts(node)
        if parts is None:
            raise _Refusal("unsupported_form", f"{kind} takes one generator with a Name target over a Name iter, no ifs")
        binder, domain, element = parts
        if domain not in self.roles:
            raise _Refusal("undeclared_call", domain)
        body = _Builder(self.roles, self.binders | {binder}).build(element)
        return terms.Quant(kind, binder, domain, body)


def _quant_parts(node: ast.Call) -> tuple[str, str, ast.expr] | None:
    """(binder, domain name, element) of an all/any argument in the admitted shape, else None."""
    if len(node.args) != 1 or node.keywords:
        return None
    argument = node.args[0]
    if not isinstance(argument, ast.GeneratorExp) or len(argument.generators) != 1:
        return None
    generator = argument.generators[0]
    target, iterable = generator.target, generator.iter
    if not (isinstance(target, ast.Name) and isinstance(iterable, ast.Name)):
        return None
    if generator.ifs or generator.is_async:
        return None
    return target.id, iterable.id, argument.elt


_INFIX: dict[str, str] = {
    "add": "+",
    "sub": "-",
    "mul": "*",
    "truediv": "/",
    "floordiv": "//",
    "mod": "%",
    "eq": "==",
    "ne": "!=",
    "lt": "<",
    "le": "<=",
    "gt": ">",
    "ge": ">=",
    "in": "in",
    "not_in": "not in",
}


def _raise_text(exception: str) -> str:
    return f"raises({exception})"


def _holds_raise(value: object) -> bool:
    if values.is_raised(value):
        return True
    if isinstance(value, (list, tuple, set, frozenset)):
        return any(_holds_raise(element) for element in value)
    if isinstance(value, dict):
        return any(_holds_raise(key) or _holds_raise(item) for key, item in value.items())
    return False


def _literal_text(value: object, raised: Callable[[str], str]) -> str:
    """repr of the value, a Raised in it (or in a container it holds) shown by `raised`."""
    if values.is_raised(value):
        return raised(value.exception)
    if not _holds_raise(value):
        return repr(value)
    if isinstance(value, (list, tuple, set, frozenset)):
        items = sorted(value, key=repr) if isinstance(value, (set, frozenset)) else list(value)
        inner = ", ".join(_literal_text(item, raised) for item in items)
        if isinstance(value, list):
            return f"[{inner}]"
        if isinstance(value, tuple):
            return f"({inner},)" if len(items) == 1 else f"({inner})"
        return "{" + inner + "}"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{_literal_text(k, raised)}: {_literal_text(v, raised)}" for k, v in value.items()) + "}"
    return repr(value)


def render_term(term: terms.Term, raised: Callable[[str], str] = _raise_text) -> str:
    """The Python text of a term in the approved subset; parse_expr of it gives the term back. A Raised literal is shown by
    `raised` (default `raises(E)`, display only, not Python); a renderer for the person passes its own, so the walk is one."""
    if isinstance(term, terms.Lit):
        return _literal_text(term.value, raised)
    if isinstance(term, (terms.Role, terms.Var)):
        return term.name
    if isinstance(term, terms.AtEvent):
        return f"{term.role}@{term.event}"
    if isinstance(term, terms.Quant):
        return f"{term.kind}({render_term(term.body, raised)} for {term.binder} in {term.domain})"
    if isinstance(term, terms.Op):
        return _render_op(term, raised)
    if isinstance(term, terms.Comp):
        return _render_comp(term, raised)
    raise ValueError(f"{type(term).__name__} has no Python form in the expression subset")


def _render_comp(comp: terms.Comp, raised: Callable[[str], str]) -> str:
    """A comprehension (Phase 2M, unit 3): `[x for x in S if B]` for a filter, `[B for x in S]` for a map, and a map over a
    filter on the same binder as one comprehension. A comprehension source is parenthesized. Display and restatement only:
    parse_expr refuses a comprehension, as it does today (the formula rung is not widened)."""
    source = comp.source
    if comp.kind == "filter":
        return f"[{comp.binder} for {comp.binder} in {_source_text(source, raised)} if {render_term(comp.body, raised)}]"
    if isinstance(source, terms.Comp) and source.kind == "filter" and source.binder == comp.binder:
        return (f"[{render_term(comp.body, raised)} for {comp.binder} in {_source_text(source.source, raised)}"
                f" if {render_term(source.body, raised)}]")
    return f"[{render_term(comp.body, raised)} for {comp.binder} in {_source_text(source, raised)}]"


def _source_text(source: terms.Term, raised: Callable[[str], str]) -> str:
    text = render_term(source, raised)
    return f"({text})" if isinstance(source, terms.Comp) else text


def _render_op(op: terms.Op, raised: Callable[[str], str]) -> str:
    args = [render_term(arg, raised) for arg in op.args]
    if op.name in _INFIX:
        return f"({args[0]} {_INFIX[op.name]} {args[1]})"
    if op.name == "neg":
        return f"(-{args[0]})"
    if op.name == "not":
        return f"(not {args[0]})"
    if op.name in ("and", "or"):
        return "(" + f" {op.name} ".join(args) + ")"
    if op.name == "ifelse":
        test, body, orelse = args
        return f"({body} if {test} else {orelse})"
    if op.name == "getitem":
        return f"{args[0]}[{args[1]}]"
    if op.name in _ORDER_FREE:
        args = [_as_set(arg_term, text, raised) for arg_term, text in zip(op.args, args)]
    return f"{op.name}({', '.join(args)})"


def _as_set(term: terms.Term, text: str, raised: Callable[[str], str]) -> str:
    """distinct(t) as set(t), only as the argument of an order-free call, where set(t) parses back to distinct(t)."""
    if isinstance(term, terms.Op) and term.name == "distinct" and len(term.args) == 1:
        return f"set({render_term(term.args[0], raised)})"
    return text
