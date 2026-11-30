"""Compact receiver AST cells.

V4 suites accept closed statement opcodes and the exact nullary keywords.
V3 suites also accepted single-statement strings. Python fragments parse only
in their assigned roles. This module constructs AST nodes for the canonical
codec and ordinary receiver admission.
"""

import ast
import copy
import io
import json
import re
import tokenize


_LEAF_LENGTH = 4096
_LEAF = {"type": "string", "minLength": 1, "maxLength": _LEAF_LENGTH}
_SUITE = {"$ref": "#/$defs/suite"}
_LOOP = {"in": _LEAF, "body": _SUITE, "else": _SUITE, "type_comment": _LEAF}
_FUNCTION = {"body": _SUITE, "decorators": {"type": "array", "items": _LEAF}, "type_comment": _LEAF}
_CONTEXT = {"body": _SUITE, "type_comment": _LEAF}
_TRY = {"handlers": {"type": "array", "items": {"$ref": "#/$defs/handler"}, "minItems": 1},
        "else": _SUITE, "finally": _SUITE}
_FORMS = {
    "if": ({"body": _SUITE, "else": _SUITE}, ("body",)),
    "while": ({"body": _SUITE, "else": _SUITE}, ("body",)),
    "for": (_LOOP, ("in", "body")),
    "async for": (_LOOP, ("in", "body")),
    "with": (_CONTEXT, ("body",)),
    "async with": (_CONTEXT, ("body",)),
    "def": (_FUNCTION, ("body",)),
    "async def": (_FUNCTION, ("body",)),
    "try": (_TRY, ()),
    "try*": (_TRY, ("handlers",)),
    "match": ({"cases": {"type": "array", "items": {"$ref": "#/$defs/case"}, "minItems": 1}}, ("cases",)),
}
_TESTS = {"if": ast.If, "while": ast.While}
_FOR = {"for": ast.For, "async for": ast.AsyncFor}
_WITH = {"with": ast.With, "async with": ast.AsyncWith}
_DEF = {"def": ast.FunctionDef, "async def": ast.AsyncFunctionDef}
_COMPOUND = (*_TESTS.values(), *_FOR.values(), *_WITH.values(), *_DEF.values(),
             ast.Try, ast.TryStar, ast.Match, ast.ClassDef)
_NULLARY = {"pass": ast.Pass, "break": ast.Break, "continue": ast.Continue}
_OPERATORS = dict(zip(("+", "-", "*", "@", "/", "%", "**", "<<", ">>", "|", "^", "&", "//"),
                      (ast.Add, ast.Sub, ast.Mult, ast.MatMult, ast.Div, ast.Mod, ast.Pow, ast.LShift,
                       ast.RShift, ast.BitOr, ast.BitXor, ast.BitAnd, ast.FloorDiv), strict=True))
_MAYBE_LEAF = {"anyOf": [_LEAF, {"const": None}]}
_SIMPLE = {
    "return": (_MAYBE_LEAF, {}, ()),
    "assign": ({"anyOf": [_LEAF, {"type": "array", "items": _LEAF, "minItems": 2}]},
               {"value": _LEAF, "type_comment": _LEAF}, ("value",)),
    "annassign": (_LEAF, {"type": _LEAF, "value": _LEAF}, ("type",)),
    "augassign": (_LEAF, {"op": {"enum": list(_OPERATORS)}, "value": _LEAF}, ("op", "value")),
    "del": (_LEAF, {}, ()),
    "raise": (_MAYBE_LEAF, {"from": _LEAF}, ()),
    "assert": (_LEAF, {"message": _LEAF}, ()),
    "nonlocal": ({"type": "array", "items": _LEAF, "minItems": 1}, {}, ()),
    "type": (_LEAF, {"value": _LEAF}, ("value",)),
    "expr": (_LEAF, {}, ()),
}


def _object(properties, required):
    return {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}


def _form(selector, *, finally_only=False):
    fields, required = _FORMS[selector]
    if selector == "try":
        fields, required = ({"finally": _SUITE}, ("finally",)) if finally_only else (_TRY, ("handlers",))
    return _object({selector: _SUITE if selector in {"try", "try*"} else _LEAF, **fields}, (selector, *required))


def _simple_form(selector):
    selected, fields, required = _SIMPLE[selector]
    return _object({selector: selected, **fields}, (selector, *required))


def schema(base, *, helpers, site, binding, closed=True):
    """Project the named scope into a compact closed schema, preserving body order."""
    required = "replacement" if site else "bodies"
    if site:
        replacement = _LEAF
        if binding:
            replacement = {"anyOf": [_LEAF, _object({"local": _LEAF}, ("local",)),
                                    _object({"import": _LEAF}, ("import",))]}
        return _object({required: replacement}, (required,))
    bodies = {**base["properties"]["bodies"], "properties": dict.fromkeys(base["properties"]["bodies"]["properties"], _SUITE)}
    properties = {required: bodies}
    if "imports" in base["properties"]:
        properties["imports"] = {"type": "array", "items": _LEAF}
    if helpers:
        properties["helpers"] = {"type": "array", "items": _form("def"), "minItems": 1}
    simple = [{"enum": list(_NULLARY)}, *map(_simple_form, _SIMPLE)] if closed else [_LEAF]
    return {**_object(properties, (required,)), "$defs": {
        "suite": {"type": "array", "items": {"$ref": "#/$defs/statement"}, "minItems": 1},
        "statement": {"anyOf": [*simple, *(_form(selector) for selector in _FORMS), _form("try", finally_only=True)]},
        "handler": _object({"except": {"anyOf": [_LEAF, {"const": None}]}, "body": _SUITE}, ("except", "body")),
        "case": _object({"case": _LEAF, "guard": _LEAF, "body": _SUITE}, ("case", "body")),
    }}


ARCHIVED_BODY_INSTRUCTION = (
    'Use one single-line Python simple statement per string. Examples: "return total", "a, b = pair", '
    '"del self.items[key]". Each compound statement is an object: '
    '{"if":"x > 0","body":["return x"],"else":["return 0"]}, '
    '{"for":"k, v","in":"self.items.items()","body":["total += v"]}, '
    '{"while":"queue","body":["queue.pop()"]}, '
    '{"try":["return items[key]"],"handlers":[{"except":"KeyError","body":["return None"]}]}, '
    '{"def":"normalize(value)","body":["return value.strip()"]}. '
    'Use "with" for a context header and "match" with "cases" for pattern suites. '
    'Only the named suites take statements. Module imports, when open, are single import statements in imports. '
    'No whole bodies, leading indentation or semicolon chains in strings.'
)
BODY_INSTRUCTION = (
    'Each suite contains statement objects. Exact keywords "pass", "break", and "continue" also fit. '
    'Use {"return":"value"} for a return, {"return":null} for a bare return, '
    '{"assign":"self.items[key]","value":"value"} for assignment, '
    '{"augassign":"total","op":"+","value":"item"} for an update, and {"expr":"items.append(value)"} for a call. '
    'Use {"if":"x > 0","body":[{"return":"x"}],"else":[{"return":"0"}]} for a branch, '
    '{"for":"k, v","in":"items.items()","body":[{"expr":"out.append(k)"}]} for a loop, and '
    '{"def":"normalize(value)","body":[{"return":"value.strip()"}]} for a lexical helper. '
    'A Python string fills a named expression, target or header fragment. Put each statement in its own cell. '
    'If open, put single module import statements in imports.'
)
_REMEDIES = {
    "if": {"if": "condition", "body": [{"expr": "action()"}]},
    "elif": {"else": [{"if": "condition", "body": [{"expr": "action()"}]}]},
    "else": {"else": [{"expr": "action()"}]},
    "while": {"while": "condition", "body": [{"expr": "action()"}]},
    "for": {"for": "item", "in": "items", "body": [{"expr": "action(item)"}]},
    "with": {"with": "manager() as resource", "body": [{"expr": "action(resource)"}]},
    "def": {"def": "_helper(value)", "body": [{"return": "value"}]},
    "try": {"try": [{"expr": "action()"}], "handlers": [{"except": "ValueError", "body": [{"raise": None}]}]},
    "except": {"handlers": [{"except": "ValueError", "body": [{"raise": None}]}]},
    "finally": {"finally": [{"expr": "cleanup()"}]},
    "match": {"match": "subject", "cases": [{"case": "item", "body": [{"expr": "action(item)"}]}]},
    "case": {"cases": [{"case": "item", "body": [{"expr": "action(item)"}]}]},
}
_BLOCK = re.compile(r"^\s*(async\s+(?:for|with|def)|if|elif|else|while|for|with|def|try|except|finally|match|case)\b[^\r\n]*:")


class Refusal(ValueError):
    def __init__(self, code, detail, path, **site):
        super().__init__(detail)
        self.code = code
        self.site = {"path": path, **site}


def _wrong_role(value, path, *, remedy_for=None):
    """Recognize a displaced block header before asking Python to parse a leaf."""
    if not isinstance(value, str) or not (match := _BLOCK.match(value)):
        return
    selector = " ".join(match[1].split())
    if selector in {"match", "case"}:
        try:
            ast.parse(value, mode="eval")
        except (SyntaxError, ValueError, UnicodeError):
            pass
        else:
            return
    key = selector.removeprefix("async ")
    if remedy_for is None:
        remedy = _REMEDIES[key]
        if selector != key:
            remedy = {selector if name == key else name: cell for name, cell in remedy.items()}
    else:
        remedy = remedy_for(selector)
    placement = {
        "elif": "Put the nested if in the previous if's else field",
        "else": "Put the statements in the enclosing else field",
        "except": "Add a handler to the enclosing try or try*",
        "finally": "Put cleanup in the enclosing try's finally field",
        "case": "Add a case to the enclosing match",
    }.get(key, "Put the block in a statement array")
    raise Refusal("statement_role", placement + ". Form: "
                  + json.dumps(remedy, ensure_ascii=False) + ". Fill its child suite with statement cells.",
                  path, selector=selector, remedy=remedy)


def _leaf(value, path, role, *, type_comments=False):
    if not isinstance(value, str) or not value or len(value) > _LEAF_LENGTH or value != value.strip() or "\n" in value or "\r" in value:
        raise Refusal("payload", f"Supply one unindented, nonempty {role} on a single line.", path)
    try:
        for token in tokenize.generate_tokens(io.StringIO(value).readline):
            if token.type == tokenize.OP and token.string == ";":
                raise Refusal("payload", f"Separate statements belong in separate cells, outside the {role}.", path)
            if token.type == tokenize.COMMENT and not (type_comments and token.string.startswith("# type:")):
                raise Refusal("payload", f"Comments are outside the {role}.", path)
    except tokenize.TokenError as error:
        raise Refusal("syntax", f"Invalid {role}: {error}", path) from None
    return value


def _parse(text, path, role, *, mode="exec"):
    try:
        return ast.parse(text, mode=mode, type_comments=True)
    except (SyntaxError, ValueError, UnicodeError) as error:
        raise Refusal("syntax", f"Invalid {role}: {getattr(error, 'msg', error)}", path) from None


def expression(value, path, *, closed=False):
    """Parse a Load-position expression. Python assigns internal target contexts."""
    if closed:
        _wrong_role(value, path)
    text = _leaf(value, path, "expression")
    parsed = _parse(text, path, "expression", mode="eval")
    return parsed.body


def _same_pass(body):
    return len(body) == 1 and isinstance(body[0], ast.Pass) and body[0].lineno > 1


def _header(value, path, prefix, kind, *, closed):
    if closed:
        _wrong_role(value, path)
    text = _leaf(value, path, "header")
    tree = _parse(f"{prefix} {text}:\n    pass", path, "header")
    if len(tree.body) != 1 or not isinstance(tree.body[0], kind) or not _same_pass(tree.body[0].body):
        raise Refusal("declaration", "The header must leave its suite in the explicit body cell.", path)
    return tree.body[0]


def _target(value, path, *, closed=False):
    if closed:
        _wrong_role(value, path)
    text = _leaf(value, path, "assignment target")
    parsed = _parse(f"for {text} in ():\n    pass", path, "assignment target")
    node = parsed.body[0]
    if (len(parsed.body) != 1 or not isinstance(node, ast.For) or not _same_pass(node.body)
            or not isinstance(node.iter, ast.Tuple) or node.iter.elts or node.iter.col_offset != len(f"for {text} in ".encode())):
        raise Refusal("syntax", "Supply only an assignable target, separate from the iterable.", path)
    return node.target


def _closed(value, shape, path):
    if not isinstance(value, dict) or not set(shape["required"]) <= value.keys() <= shape["properties"].keys():
        raise Refusal("payload", "Fill the required fields of one structural statement.", path)


def _simple(value, path, *, imports=False, direct=False, index=None):
    role = "module import" if imports else "simple statement"
    text = _leaf(value, path, role, type_comments=not imports)
    tree = _parse(text, path, role)
    if len(tree.body) != 1 or tree.type_ignores:
        raise Refusal("payload", f"Supply exactly one {role}.", path)
    statement = tree.body[0]
    is_import = isinstance(statement, (ast.Import, ast.ImportFrom))
    if imports:
        if not is_import:
            raise Refusal("payload", "This slot accepts one module import only.", path)
        return statement
    if is_import or isinstance(statement, (ast.Global, ast.ClassDef)):
        evidence = {"category": type(statement).__name__, "direct": direct, "statement": index}
        if is_import:
            evidence["import"] = ast.unparse(statement)
        raise Refusal("declaration", "Remove the forbidden declaration. Module imports have their own slot.", path, **evidence)
    if isinstance(statement, _COMPOUND):
        raise Refusal("declaration", "Express compound statements with a structural suite cell.", path,
                      category=type(statement).__name__)
    return statement


def _target_statement(value, path, *, prefix="", suffix="", kind):
    _wrong_role(value, path)
    text = _leaf(value, path, "target")
    parsed = _parse(prefix + text + suffix, path, "target")
    if len(parsed.body) != 1 or not isinstance(parsed.body[0], kind):
        raise Refusal("syntax", "Supply only the target operands for this statement.", path)
    return parsed.body[0]


def _simple_cell(value, path, selector):
    _closed(value, _simple_form(selector), path)
    field = f"{path}.{selector}"
    item = value[selector]

    def expr(name):
        return expression(value[name], f"{path}.{name}", closed=True)

    if selector == "return":
        return ast.Return(value=expr(selector) if item is not None else None)
    if selector == "expr":
        return ast.Expr(value=expr(selector))
    if selector == "assign":
        if isinstance(item, list):
            if len(item) < 2:
                raise Refusal("payload", "A chained assignment has at least two targets.", field)
            targets = [_target(target, f"{field}[{i}]", closed=True) for i, target in enumerate(item)]
        else:
            targets = [_target(item, field, closed=True)]
        comment = _leaf(value["type_comment"], path + ".type_comment", "type comment") if "type_comment" in value else None
        return ast.Assign(targets=targets, value=expr("value"), type_comment=comment)
    if selector == "annassign":
        target = _target_statement(item, field, suffix=": object", kind=ast.AnnAssign)
        target.annotation = expr("type")
        target.value = expr("value") if "value" in value else None
        return target
    if selector == "augassign":
        op = value["op"]
        if not isinstance(op, str) or op not in _OPERATORS:
            raise Refusal("payload", "Choose a Python augmented assignment operator without '='.", path + ".op")
        target = _target_statement(item, field, suffix=" += None", kind=ast.AugAssign)
        target.op = _OPERATORS[op]()
        target.value = expr("value")
        return target
    if selector == "del":
        return _target_statement(item, field, prefix="del ", kind=ast.Delete)
    if selector == "raise":
        if item is None and "from" in value:
            raise Refusal("payload", "A bare raise has no cause.", path + ".from")
        return ast.Raise(exc=expr(selector) if item is not None else None,
                         cause=expr("from") if "from" in value else None)
    if selector == "assert":
        return ast.Assert(test=expr(selector), msg=expr("message") if "message" in value else None)
    if selector == "nonlocal":
        if not isinstance(item, list) or not item or any(not isinstance(name, str) or not name.isidentifier() for name in item):
            raise Refusal("payload", "A nonlocal cell needs a nonempty list of identifiers.", field)
        return ast.Nonlocal(names=item)
    if selector == "type":
        alias = _target_statement(item, field, prefix="type ", suffix=" = None", kind=ast.TypeAlias)
        alias.value = expr("value")
        return alias
    raise AssertionError(selector)


def _handler(value, path, starred, *, closed):
    _closed(value, _object({"except": {}, "body": {}}, ("except", "body")), path)
    subject = value["except"]
    if closed:
        _wrong_role(subject, path + ".except")
    text = "" if subject is None else " " + _leaf(subject, path + ".except", "exception header")
    keyword = "except*" if starred else "except"
    parsed = _parse(f"try:\n    pass\n{keyword}{text}:\n    pass", path, "exception header")
    statement, = parsed.body
    handler, = statement.handlers
    if len(handler.body) != 1 or not isinstance(handler.body[0], ast.Pass) or handler.body[0].lineno != 4:
        raise Refusal("declaration", "An exception header cannot contain a suite.", path)
    handler.body = suite(value["body"], path + ".body", closed=closed)
    return handler


def _case(value, path, *, closed):
    _closed(value, _object({"case": {}, "guard": {}, "body": {}}, ("case", "body")), path)
    subject = value["case"]
    if closed:
        _wrong_role(subject, path + ".case")
    pattern = _leaf(subject, path + ".case", "pattern")
    parsed = _parse(f"match None:\n    case {pattern}:\n        pass", path, "pattern")
    statement, = parsed.body
    case, = statement.cases
    if case.guard is not None or len(case.body) != 1 or not isinstance(case.body[0], ast.Pass) or case.body[0].lineno != 3:
        raise Refusal("declaration", "Place the guard and suite in their own case fields.", path)
    if "guard" in value:
        case.guard = expression(value["guard"], path + ".guard", closed=closed)
    case.body = suite(value["body"], path + ".body", closed=closed)
    return case


def _children(value, field, path, lower):
    children = value.get(field)
    if not isinstance(children, list) or not children:
        raise Refusal("payload", "Fill the requested cell with a nonempty list.", f"{path}.{field}")
    return [lower(child, f"{path}.{field}[{index}]") for index, child in enumerate(children)]


def _statement(value, path, *, helper, closed):
    forms = _FORMS.keys() | _SIMPLE.keys() if closed else _FORMS.keys()
    # 'type' is an operand of an annotated assignment and a selector
    # everywhere else. The selected shape still validates every field.
    operators = value.keys() & ({"def"} if helper else forms)
    if "annassign" in operators:
        operators.discard("type")
    if len(operators) != 1:
        category = "statement" if closed else "compound statement"
        raise Refusal("payload", f"Choose exactly one {category} selector.", path)
    selector = next(iter(operators))
    if selector in _SIMPLE:
        return _simple_cell(value, path, selector)
    _closed(value, _form(selector, finally_only=selector == "try" and "handlers" not in value), path)
    field = f"{path}.{selector}"
    item = value[selector]
    body = suite(value["body"], path + ".body", closed=closed) if "body" in value else []
    alternate = suite(value["else"], path + ".else", closed=closed) if "else" in value else []
    annotation = _leaf(value["type_comment"], path + ".type_comment", "type comment") if "type_comment" in value else None
    if selector in _TESTS:
        return _TESTS[selector](test=expression(item, field, closed=closed), body=body, orelse=alternate)
    if selector in _FOR:
        return _FOR[selector](target=_target(item, field, closed=closed),
                              iter=expression(value["in"], path + ".in", closed=closed),
                              body=body, orelse=alternate, type_comment=annotation)
    if selector in _WITH or selector in _DEF:
        node = _header(item, field, selector, {**_WITH, **_DEF}[selector], closed=closed)
        node.body = body
        node.type_comment = annotation
        if "decorators" in value:
            decorators = value["decorators"]
            if not isinstance(decorators, list):
                raise Refusal("payload", "Decorators must be a list of expressions.", path + ".decorators")
            node.decorator_list = [expression(expr, f"{path}.decorators[{i}]", closed=closed)
                                   for i, expr in enumerate(decorators)]
        return node
    if selector in {"try", "try*"}:
        starred = selector == "try*"
        handlers = (_children(value, "handlers", path, lambda child, here: _handler(child, here, starred, closed=closed))
                    if "handlers" in value else [])
        final = suite(value["finally"], path + ".finally", closed=closed) if "finally" in value else []
        if not (handlers or final) or (alternate and not handlers):
            raise Refusal("syntax", "A try requires handlers or finally; else requires handlers.", path)
        return (ast.TryStar if starred else ast.Try)(body=suite(item, field, closed=closed), handlers=handlers,
                                                      orelse=alternate, finalbody=final)
    return ast.Match(subject=expression(item, field, closed=closed),
                     cases=_children(value, "cases", path, lambda child, here: _case(child, here, closed=closed)))


def _untyped(value, path, *, top, index):
    _wrong_role(value, path)
    if isinstance(value, str):
        if value in _NULLARY:
            return _NULLARY[value]()
        if re.match(r"^\s*(?:import|from|global|class)\b", value):
            _simple(value, path, direct=top, index=index)
    raise Refusal("payload", 'Supply a statement object such as {"return":"value"} or an exact statement keyword.',
                  path)


def suite(values, path, *, top=False, closed=True):
    """Lower a nonempty suite, never a Python body blob."""
    if not isinstance(values, list):
        raise Refusal("payload", "Supply an array of statement cells.", path)
    if not values:
        raise Refusal("missing_body", "A suite is a nonempty array of statements.", path)
    statements = []
    for index, value in enumerate(values):
        here = f"{path}[{index}]"
        if isinstance(value, dict):
            node = _statement(value, here, helper=False, closed=closed)
        elif closed:
            node = _untyped(value, here, top=top, index=index)
        else:
            node = _simple(value, here, direct=top, index=index)
        statements.append(node)
    return statements


def helpers(values, path, *, closed=True):
    if not isinstance(values, list) or not values:
        raise Refusal("missing_body", "Helpers must be a nonempty array of named function cells.", path)
    return [_statement(value, f"{path}[{i}]", helper=True, closed=closed) if isinstance(value, dict)
            else _invalid_helper(f"{path}[{i}]")
            for i, value in enumerate(values)]


def _invalid_helper(path):
    raise Refusal("declaration", 'A class helper needs a "def" header and a separate body array.', path)


def imports(values, path):
    if not isinstance(values, list):
        raise Refusal("payload", "Module imports must be an array of single import statements.", path)
    return [_simple(value, f"{path}[{i}]", imports=True) for i, value in enumerate(values)]


def _optional(value, field):
    return {field: ast.unparse(value)} if value is not None else {}


def _encode_simple(node):
    if isinstance(node, ast.Return):
        return {"return": ast.unparse(node.value) if node.value is not None else None}
    if isinstance(node, ast.Expr):
        return {"expr": ast.unparse(node.value)}
    if isinstance(node, ast.Assign):
        targets = list(map(ast.unparse, node.targets))
        value = {"assign": targets[0] if len(targets) == 1 else targets, "value": ast.unparse(node.value)}
        if node.type_comment:
            value["type_comment"] = node.type_comment
        return value
    if isinstance(node, ast.AnnAssign):
        target = ast.unparse(node.target)
        if isinstance(node.target, ast.Name) and not node.simple:
            target = f"({target})"
        return {"annassign": target, "type": ast.unparse(node.annotation), **_optional(node.value, "value")}
    if isinstance(node, ast.AugAssign):
        operator = next(symbol for symbol, kind in _OPERATORS.items() if isinstance(node.op, kind))
        return {"augassign": ast.unparse(node.target), "op": operator, "value": ast.unparse(node.value)}
    if isinstance(node, ast.Delete):
        return {"del": ", ".join(map(ast.unparse, node.targets))}
    if isinstance(node, ast.Raise):
        return {"raise": ast.unparse(node.exc) if node.exc is not None else None, **_optional(node.cause, "from")}
    if isinstance(node, ast.Assert):
        return {"assert": ast.unparse(node.test), **_optional(node.msg, "message")}
    if isinstance(node, ast.Nonlocal):
        return {"nonlocal": node.names}
    if isinstance(node, ast.TypeAlias):
        shell = copy.copy(node)
        shell.value = ast.Constant(value=None)
        return {"type": ast.unparse(shell).removeprefix("type ").removesuffix(" = None"), "value": ast.unparse(node.value)}
    for keyword, kind in _NULLARY.items():
        if isinstance(node, kind):
            return keyword
    raise ValueError(f"No receiver statement cell for {type(node).__name__}.")


def encode_statement(node):
    """Encode an already parsed statement for a deterministic offline transfer."""
    if not isinstance(node, _COMPOUND):
        return _encode_simple(node)
    if isinstance(node, (ast.If, ast.While)):
        selector = "if" if isinstance(node, ast.If) else "while"
        value = {selector: ast.unparse(node.test), "body": _encode_suite(node.body)}
    elif isinstance(node, (ast.For, ast.AsyncFor)):
        selector = "for" if isinstance(node, ast.For) else "async for"
        value = {selector: ast.unparse(node.target), "in": ast.unparse(node.iter), "body": _encode_suite(node.body)}
    elif isinstance(node, (ast.With, ast.AsyncWith)):
        selector = "with" if isinstance(node, ast.With) else "async with"
        value = {selector: ", ".join(map(ast.unparse, node.items)), "body": _encode_suite(node.body)}
    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        selector = "def" if isinstance(node, ast.FunctionDef) else "async def"
        header = copy.copy(node)
        header.body = [ast.Pass()]
        header.decorator_list = []
        header.type_comment = None
        value = {selector: ast.unparse(header).splitlines()[0].removeprefix(selector + " ").removesuffix(":"),
                 "body": _encode_suite(node.body)}
        if node.decorator_list:
            value["decorators"] = list(map(ast.unparse, node.decorator_list))
    elif isinstance(node, (ast.Try, ast.TryStar)):
        selector = "try" if isinstance(node, ast.Try) else "try*"
        value = {selector: _encode_suite(node.body)}
        if node.handlers:
            value["handlers"] = [
                {"except": ast.unparse(handler.type) + (" as " + handler.name if handler.name else "")
                 if handler.type is not None else None, "body": _encode_suite(handler.body)}
                for handler in node.handlers
            ]
        if node.finalbody:
            value["finally"] = _encode_suite(node.finalbody)
    elif isinstance(node, ast.Match):
        return {"match": ast.unparse(node.subject), "cases": [
            {"case": ast.unparse(case.pattern), **({"guard": ast.unparse(case.guard)} if case.guard else {}),
             "body": _encode_suite(case.body)} for case in node.cases
        ]}
    else:
        raise ValueError(f"No receiver statement cell for {type(node).__name__}.")
    if getattr(node, "orelse", None):
        value["else"] = _encode_suite(node.orelse)
    if getattr(node, "type_comment", None):
        value["type_comment"] = node.type_comment
    return value


def _encode_suite(nodes):
    return list(map(encode_statement, nodes))
