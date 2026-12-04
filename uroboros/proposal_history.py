"""Proposals as restricted straight-line Python histories (docs/RULINGS, 2026-12-04 approval of the L2 proposal forms;
docs/BUILD_SPEC.md, L2).

Frozen interface (L2, part 1):
    parse_history(text, decl) -> tuple[str, histories.History | None, str]: (checker code, history, detail). The code
        is "admitted" with a histories.History and an empty detail, or a refusal with None. A SyntaxError is "syntax".
        decl is a brief.Declarations.

Statements allowed, in order; anything else is "unsupported_form", naming the statement type:
    name = Call: a call event whose result role is name.
    Call as an expression statement: a call event with no result role.
    with raises(ExcName): one call statement: that call's event plus Expect(event, "raise", exception="ExcName").
    assert expr: expr is parsed with proposal_expr rules over the result roles bound so far, their sorts from the
        declared return. A declared method call inside the assert is first extracted as its own call event with a
        fresh result role _r<n>, and replaced by that role. The assert becomes Expect(event of the latest call,
        "assert", term).
Calls: ClassName(args) for a declared class (a constructor, receiver None); obj.method(args) where obj is a result
    role bound by an earlier constructor of a declared class and method is declared on that class; func(args) for a
    declared top-level function. Anything else is "undeclared_call", naming the callee. Arguments are parsed with
    proposal_expr rules over the result roles bound so far. A keyword argument must name a declared parameter, else
    "undeclared_call" naming the keyword. Events are "e1", "e2", ... in order. A ValueError from histories.History is
    "unsupported_form" with its message.

Standard library only.
"""

import ast
from dataclasses import dataclass

from uroboros import brief, histories, proposal_expr, terms


@dataclass
class _Refusal(Exception):
    code: str
    detail: str


def parse_history(text: str, decl: brief.Declarations) -> tuple[str, histories.History | None, str]:
    try:
        tree = ast.parse(text, mode="exec")
    except SyntaxError as exc:
        return "syntax", None, exc.msg
    story = _Story(decl)
    try:
        for statement in tree.body:
            story.statement(statement)
        history = histories.History(tuple(story.calls), tuple(story.expects))
    except _Refusal as refusal:
        return refusal.code, None, refusal.detail
    except ValueError as exc:
        return "unsupported_form", None, str(exc)
    return "admitted", history, ""


def _unsupported(what: str) -> _Refusal:
    return _Refusal("unsupported_form", f"{what} is outside the history subset")


def _call_statement(statement: ast.stmt) -> tuple[ast.Call, str | None] | None:
    """(call, result role) for `name = call` or a bare call statement, else None."""
    if isinstance(statement, ast.Assign):
        target = statement.targets[0] if len(statement.targets) == 1 else None
        if isinstance(target, ast.Name) and isinstance(statement.value, ast.Call):
            return statement.value, target.id
        return None
    if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
        return statement.value, None
    return None


def _raises_exception(statement: ast.With) -> str:
    """The exception name of a `with raises(ExcName):` block, else a refusal."""
    if len(statement.items) != 1:
        raise _unsupported("a with block with several items")
    item = statement.items[0]
    context = item.context_expr
    if item.optional_vars is not None:
        raise _unsupported("a with block with an 'as' target")
    if not (isinstance(context, ast.Call) and isinstance(context.func, ast.Name) and context.func.id == "raises"):
        raise _unsupported("a with block other than raises(ExcName)")
    if len(context.args) != 1 or context.keywords or not isinstance(context.args[0], ast.Name):
        raise _unsupported("raises() other than raises(ExcName)")
    return context.args[0].id


class _Story:
    """The history being built: calls and expectations in order, and the roles bound so far."""

    def __init__(self, decl: brief.Declarations):
        self.decl = decl
        self.paths = {callable_.path: callable_ for callable_ in decl.callables}
        self.calls: list[histories.Call] = []
        self.expects: list[histories.Expect] = []
        self.sorts: dict[str, str] = {}
        self.classes: dict[str, str] = {}
        self.extracted = 0

    def statement(self, statement: ast.stmt) -> None:
        if isinstance(statement, ast.Assert):
            self._assert(statement)
            return
        if isinstance(statement, ast.With):
            self._with(statement)
            return
        call = _call_statement(statement)
        if call is None:
            raise _unsupported(type(statement).__name__)
        self.call(*call)

    def _with(self, statement: ast.With) -> None:
        exception = _raises_exception(statement)
        if len(statement.body) != 1:
            raise _unsupported("a raises block with more than one statement")
        call = _call_statement(statement.body[0])
        if call is None:
            raise _unsupported(f"a raises block holding {type(statement.body[0]).__name__}")
        event = self.call(*call)
        self.expects.append(histories.Expect(event, "raise", exception=exception))

    def _assert(self, statement: ast.Assert) -> None:
        if statement.msg is not None:
            raise _unsupported("an assert with a message")
        test = _Extractor(self).visit(statement.test)
        parsed = proposal_expr.parse_expr(ast.unparse(test), dict(self.sorts))
        if parsed.code != "admitted" or parsed.term is None:
            raise _Refusal(parsed.code, parsed.detail)
        if not self.calls:
            raise _unsupported("an assert before any call")
        self.expects.append(histories.Expect(self.calls[-1].event, "assert", term=parsed.term))

    def fresh_role(self) -> str:
        self.extracted += 1
        return f"_r{self.extracted}"

    def is_declared(self, call: ast.Call) -> bool:
        return self._lookup(call.func) is not None

    def call(self, node: ast.Call, result: str | None = None) -> str:
        found = self._lookup(node.func)
        if found is None:
            raise _Refusal("undeclared_call", ast.unparse(node.func))
        receiver, name, path = found
        callable_ = self.paths[path]
        args = tuple(self._term(arg) for arg in node.args)
        kwargs = tuple(self._keyword(keyword, callable_) for keyword in node.keywords)
        event = f"e{len(self.calls) + 1}"
        self.calls.append(histories.Call(event, receiver, name, args, kwargs, result))
        if result is not None:
            self._bind(result, callable_)
        return event

    def _lookup(self, func: ast.expr) -> tuple[str | None, str, tuple[str, ...]] | None:
        """(receiver, name, path) of a declared callee, else None."""
        if isinstance(func, ast.Name):
            path = (self.decl.module, func.id)
            return (None, func.id, path) if path in self.paths else None
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id in self.classes:
            path = (self.decl.module, self.classes[func.value.id], func.attr)
            return (func.value.id, func.attr, path) if path in self.paths else None
        return None

    def _bind(self, result: str, callable_: brief.Callable) -> None:
        if callable_.kind == "class":
            self.classes[result] = callable_.path[1]
            self.sorts[result] = callable_.returns
            return
        self.sorts[result] = brief.roles_for(self.decl, callable_.path).get("result", "")

    def _term(self, node: ast.expr) -> terms.Term:
        if isinstance(node, ast.Starred):
            raise _unsupported("a starred argument")
        parsed = proposal_expr.parse_expr(ast.unparse(node), dict(self.sorts))
        if parsed.code != "admitted" or parsed.term is None:
            raise _Refusal(parsed.code, parsed.detail)
        return parsed.term

    def _keyword(self, keyword: ast.keyword, callable_: brief.Callable) -> tuple[str, terms.Term]:
        if keyword.arg is None:
            raise _unsupported("a ** argument")
        if keyword.arg not in {param.name for param in callable_.params}:
            raise _Refusal("undeclared_call", keyword.arg)
        return keyword.arg, self._term(keyword.value)


class _Extractor(ast.NodeTransformer):
    """Replaces each declared method or function call in an assert by a fresh result role, as its own event.

    Arguments are transformed first, so an inner call is extracted before the call that uses it.
    """

    def __init__(self, story: _Story):
        self.story = story

    def visit_Call(self, node: ast.Call) -> ast.expr:
        self.generic_visit(node)
        if not self.story.is_declared(node):
            return node
        role = self.story.fresh_role()
        self.story.call(node, role)
        return ast.Name(id=role, ctx=ast.Load())
