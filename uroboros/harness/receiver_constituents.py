"""Lower v5 receiver cells without splitting a Python statement or header clause.

The controller owns suites and declarations. A clause may include its fixed
keyword and terminal colon if all valid spellings produce one canonical AST.
"""

import ast

from . import receiver_cells as cells

INSTRUCTION = (
    'Use {"line":"<one full Python simple statement>"} for an assignment, call, return, raise or keyword. '
    'Write it exactly as one unindented Python line, without a semicolon or a comment. '
    'For a compound statement, put the complete Python header with its colon in the named cell and '
    'place its statements in the compiler-owned body array. Optional branch alternatives use the else array. '
    'A complete method-body example with a guard, state update and normal return is '
    '[{"if":"if amount <= 0:","body":[{"line":"raise ValueError()"}]},'
    '{"line":"self.total += amount"},{"line":"return self.total"}]. '
    'A loop example is {"for":"for key, value in items.items():","body":[{"line":"total += value"}]}. '
    'For functions and helpers, use {"def":"def normalize(value):","body":[{"line":"return value.strip()"}]}. '
    'Only the named suite fields contain nested statements. Try, exception handlers and match cases retain '
    'their structural suite fields. If open, put single module import statements in imports.'
)

_LINE = cells._object({"line": cells._LEAF}, ("line",))
_HANDLER = cells._object({"except": cells._MAYBE_LEAF, "body": cells._SUITE}, ("except", "body"))
_CASE = cells._object({"case": cells._LEAF, "body": cells._SUITE}, ("case", "body"))
_HEADERS = {**cells._TESTS, **cells._FOR, **cells._WITH, **cells._DEF, "match": ast.Match}
_BODY_EXAMPLES = {
    "if": ("condition", "action()"),
    "while": ("condition", "action()"),
    "for": ("item in items", "action(item)"),
    "with": ("manager() as resource", "action(resource)"),
    "def": ("_helper(value)", "return value"),
}


def _remedy(selector):
    key = selector.removeprefix("async ")
    if key in _BODY_EXAMPLES:
        clause, line = _BODY_EXAMPLES[key]
        return {selector: f"{selector} {clause}:", "body": [{"line": line}]}
    handler = {"except": "except ValueError:", "body": [{"line": "raise"}]}
    case = {"case": "case item:", "body": [{"line": "action(item)"}]}
    return {
        "elif": {"else": [_remedy("if")]},
        "else": {"else": [{"line": "action()"}]},
        "try": {"try": [{"line": "action()"}], "handlers": [handler]},
        "except": {"handlers": [handler]},
        "finally": {"finally": [{"line": "cleanup()"}]},
        "match": {"match": "match subject:", "cases": [case]},
        "case": {"cases": [case]},
    }[key]


def expression(value, path):
    """Lower an expression without suggesting an archived suite shape on refusal."""
    cells._wrong_role(value, path, remedy_for=_remedy)
    return cells.expression(value, path)


def _form(selector, *, finally_only=False):
    shape = cells._form(selector, finally_only=finally_only)
    if selector in cells._FOR:
        del shape["properties"]["in"]
        shape["required"].remove("in")
    return shape


def schema(base, *, helpers, site, binding):
    """Use the closed receiver envelope and a recursive suite of whole constituents."""
    wire = cells.schema(base, helpers=helpers, site=site, binding=binding)
    if not site:
        wire["$defs"].update(
            statement={"anyOf": [_LINE, *map(_form, cells._FORMS), _form("try", finally_only=True)]},
            handler=_HANDLER,
            case=_CASE,
        )
    return wire


def _sentinel(body, line):
    return len(body) == 1 and isinstance(body[0], ast.Pass) and body[0].lineno == line


def _header_node(text, keyword, kind):
    match_header = kind is ast.Match
    wrapped = text + ("\n    case _:\n        pass" if match_header else "\n    pass")
    statement, = ast.parse(wrapped, type_comments=True).body
    if not isinstance(statement, kind):
        return None
    if match_header:
        case, = statement.cases
        body, line = case.body, 3
    else:
        body, line = statement.body, 2
    return statement if _sentinel(body, line) else None


def _clause(value, path, keyword, parse):
    text = cells._leaf(value, path, f"{keyword} clause")
    headed = text if text.endswith(":") else text + ":"
    options = {}
    for spelling in (headed, f"{keyword} {headed}"):
        try:
            node = parse(spelling)
        except (SyntaxError, ValueError, UnicodeError):
            continue
        if node is not None:
            options[ast.dump(node)] = node
    if len(options) > 1:
        raise cells.Refusal("header_ambiguity", f"Write an unambiguous {keyword} clause, with operands in parentheses if needed.", path)
    if not options:
        raise cells.Refusal("header_role", f"Write one {keyword} header or clause and fill its separate suite.", path)
    return next(iter(options.values()))


def _handler_node(text, kind):
    statement, = ast.parse(f"try:\n    pass\n{text}\n    pass", type_comments=True).body
    if not isinstance(statement, kind):
        return None
    handler, = statement.handlers
    return handler if _sentinel(handler.body, 4) else None


def _handler(value, path, starred):
    cells._closed(value, _HANDLER, path)
    keyword = "except*" if starred else "except"
    kind = ast.TryStar if starred else ast.Try
    subject = keyword if value["except"] is None else value["except"]
    node = _clause(subject, path + ".except", keyword, lambda text: _handler_node(text, kind))
    node.body = suite(value["body"], path + ".body")
    return node


def _case_node(text):
    statement, = ast.parse(f"match None:\n    {text}\n        pass", type_comments=True).body
    if not isinstance(statement, ast.Match):
        return None
    case, = statement.cases
    return case if _sentinel(case.body, 3) else None


def _case(value, path):
    cells._closed(value, _CASE, path)
    node = _clause(value["case"], path + ".case", "case", _case_node)
    node.body = suite(value["body"], path + ".body")
    return node


def _body(value, field, path):
    return suite(value[field], f"{path}.{field}") if field in value else []


def _compound(value, path, selector):
    cells._closed(value, _form(selector, finally_only=selector == "try" and "handlers" not in value), path)
    field = f"{path}.{selector}"
    if selector in {"try", "try*"}:
        starred = selector == "try*"
        handlers = (cells._children(value, "handlers", path, lambda child, here: _handler(child, here, starred))
                    if "handlers" in value else [])
        final, alternate = _body(value, "finally", path), _body(value, "else", path)
        if not (handlers or final) or (alternate and not handlers):
            raise cells.Refusal("syntax", "A try requires handlers or finally; else requires handlers.", path)
        kind = ast.TryStar if starred else ast.Try
        return kind(body=suite(value[selector], field), handlers=handlers, orelse=alternate, finalbody=final)
    kind = _HEADERS[selector]
    node = _clause(value[selector], field, selector, lambda text: _header_node(text, selector, kind))
    if isinstance(node, ast.Match):
        node.cases = cells._children(value, "cases", path, _case)
        return node
    node.body = _body(value, "body", path)
    if hasattr(node, "orelse"):
        node.orelse = _body(value, "else", path)
    if "type_comment" in value:
        node.type_comment = cells._leaf(value["type_comment"], path + ".type_comment", "type comment")
    if "decorators" in value:
        decorators = value["decorators"]
        if not isinstance(decorators, list):
            raise cells.Refusal("payload", "Decorators must be a list of expressions.", path + ".decorators")
        node.decorator_list = [expression(expr, f"{path}.decorators[{i}]")
                               for i, expr in enumerate(decorators)]
    return node


def suite(values, path, *, top=False):
    """Lower a nonempty list of statement objects with role-bound source leaves."""
    if not isinstance(values, list):
        raise cells.Refusal("payload", "Supply an array of statement objects.", path)
    if not values:
        raise cells.Refusal("missing_body", "A suite is a nonempty array of statements.", path)
    statements = []
    for index, value in enumerate(values):
        here = f"{path}[{index}]"
        if not isinstance(value, dict):
            cells._wrong_role(value, here, remedy_for=_remedy)
            raise cells.Refusal("payload", 'Use a statement object such as {"line":"return value"}.', here)
        selectors = value.keys() & (cells._FORMS.keys() | {"line"})
        if len(selectors) != 1:
            raise cells.Refusal("payload", "Choose exactly one statement selector.", here)
        selector = next(iter(selectors))
        if selector == "line":
            cells._closed(value, _LINE, here)
            cell = here + ".line"
            try:
                node = cells._simple(value["line"], cell, direct=top, index=index)
            except cells.Refusal:
                cells._wrong_role(value["line"], cell, remedy_for=_remedy)
                raise
        else:
            node = _compound(value, here, selector)
        statements.append(node)
    return statements


def helpers(values, path):
    """Lower only named helper definitions at the class boundary."""
    if not isinstance(values, list) or not values:
        raise cells.Refusal("missing_body", "Helpers must be a nonempty array of named function cells.", path)
    return [_compound(value, f"{path}[{i}]", "def") for i, value in enumerate(values)]


def encode_statement(node):
    """Encode a trusted AST for deterministic construction and round-trip checks."""
    if not isinstance(node, cells._COMPOUND):
        return {"line": ast.unparse(node)}
    value = cells.encode_statement(node)
    selector = next(iter(value))
    if selector in cells._FOR:
        value[selector] = f"{value[selector]} in {value.pop('in')}"
    if selector in {"try", "try*"}:
        value[selector] = list(map(encode_statement, node.body))
        for handler, original in zip(value.get("handlers", ()), node.handlers, strict=True):
            handler["body"] = list(map(encode_statement, original.body))
        if node.finalbody:
            value["finally"] = list(map(encode_statement, node.finalbody))
    elif selector == "match":
        value["match"] = f"({value['match']})"
        for case, original in zip(value["cases"], node.cases, strict=True):
            guard = case.pop("guard", None)
            case["case"] = f"({case['case']})" + (f" if {guard}" if guard is not None else "")
            case["body"] = list(map(encode_statement, original.body))
    else:
        value["body"] = list(map(encode_statement, node.body))
    if getattr(node, "orelse", None):
        value["else"] = list(map(encode_statement, node.orelse))
    return value


def inline_statement(text, path):
    """Recover one physical-line if, while, for or with from a refused line cell."""
    try:
        text = cells._leaf(text, path, "inline compound")
        tree = ast.parse(text, type_comments=True)
        if len(tree.body) != 1 or tree.type_ignores:
            return None
        node = tree.body[0]
        if type(node) not in {ast.If, ast.While, ast.For, ast.With} or len(node.body) != 1:
            return None
        if node.body[0].lineno != node.lineno or getattr(node, "orelse", None):
            return None
        encoded = encode_statement(node)
        restored, = suite([encoded], path)
        exact = ast.dump(node)
        return (encoded, exact) if ast.dump(restored) == exact else None
    except (cells.Refusal, SyntaxError, TypeError, ValueError, RecursionError):
        return None
