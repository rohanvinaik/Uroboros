"""Render one source-bound body proposal for the ordinary interface patch checker.

prepare reads the measured class without importing it. Its schema is passed to
model.request_payload. render returns a Python definition or a typed refusal.
The caller still applies that definition to the same baseline via
interface_shape.apply_patch and measures the candidate before selecting it.
"""

import ast
import hashlib
import json
import textwrap

from . import contract, interface_shape


def _plan(class_name, method, digest, signature):
    return {
        "class_name": class_name,
        "method": method,
        "source_sha256": digest,
        "signature": signature,
        "schema": {
            "type": "object",
            "properties": {"body": {"type": "string", "minLength": 1}},
            "required": ["body"],
            "additionalProperties": False,
        },
        "instruction": (
            f"Write the replacement Python body of {class_name}.{method}. Its fixed declaration is {signature}\n"
            "Return a JSON object with a single string field named body. Include the statements of this one method, "
            "with indentation for nested blocks. Other methods stay available to call."
        ),
    }


def prepare_declared(source, class_name, method, digest, signature):
    """Plan a method absent from the starter from a trusted exact declaration."""
    try:
        if (
            not isinstance(source, str)
            or not isinstance(signature, str)
            or not isinstance(method, str)
            or hashlib.sha256(source.encode()).hexdigest() != digest
        ):
            return None
        _tree, cls = interface_shape._module(source)
        if cls.name != class_name or method in interface_shape._members(cls, interface=False):
            return None
        parsed = ast.parse(signature + "\n    pass")
        if len(parsed.body) != 1 or not isinstance(parsed.body[0], ast.FunctionDef):
            return None
        node = parsed.body[0]
        if (
            node.name != method
            or node.decorator_list
            or node.type_params
            or node.type_comment
            or interface_shape._signature(node) != signature
        ):
            return None
    except (
        interface_shape._Refusal,
        SyntaxError,
        TypeError,
        ValueError,
        RecursionError,
    ):
        return None
    return _plan(class_name, method, digest, signature)


def prepare(source, class_name, method, source_sha256):
    try:
        if (
            not isinstance(source, str)
            or hashlib.sha256(source.encode()).hexdigest() != source_sha256
        ):
            return None
        tree, cls = interface_shape._module(source)
        if cls.name != class_name:
            return None
        member = interface_shape._members(cls, interface=False).get(method)
        if member is None:
            return None
        interface_shape._header_symbols(member, interface_shape._bindings(tree))
        signature = interface_shape._signature(member)
    except (
        interface_shape._Refusal,
        SyntaxError,
        TypeError,
        ValueError,
        RecursionError,
    ):
        return None
    return _plan(class_name, method, source_sha256, signature)


def _unfence(text, languages):
    if not text.startswith("```"):
        return text
    opening, newline, block = text.partition("\n")
    if newline and opening[3:].strip() in languages and block.endswith("\n```"):
        return block.removesuffix("\n```")
    raise ValueError("Supply a single fenced block.")


def _fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate fields in method proposal.")
    return result


def _refusal(code, detail):
    return {"outcome": "refused", "code": "construction:" + code, "detail": detail}


def render(reply, plan):
    try:
        data = json.loads(
            _unfence(reply.strip(), {"", "json"}), object_pairs_hook=_fields
        )
        if (
            not isinstance(data, dict)
            or set(data) != {"body"}
            or not isinstance(data["body"], str)
        ):
            return _refusal("reply", "Supply one string field named body.")
        body = textwrap.dedent(data["body"].strip("\r\n"))
        body = textwrap.dedent(_unfence(body, {"", "py", "python"}))
        tree = ast.parse(body, type_comments=True)
    except (
        AttributeError,
        TypeError,
        ValueError,
        SyntaxError,
        RecursionError,
    ) as error:
        return _refusal("reply", str(error))
    if not tree.body or tree.type_ignores:
        return _refusal("body", "The body needs executable Python statements.")
    if len(tree.body) == 1 and isinstance(tree.body[0], ast.FunctionDef):
        offered = tree.body[0]
        if (
            offered.decorator_list
            or offered.type_params
            or offered.type_comment
            or interface_shape._signature(offered) != plan["signature"]
        ):
            return _refusal("signature", plan["signature"])
        statements = offered.body
    else:
        statements = tree.body
    if any(
        isinstance(
            n,
            (
                ast.ClassDef,
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.Import,
                ast.ImportFrom,
            ),
        )
        for stmt in statements
        for n in ast.walk(stmt)
    ):
        return _refusal(
            "declaration",
            "Supply statements for the named method without declarations or imports.",
        )
    if breaches := contract._policy_breaches(statements):
        return _refusal("body_policy", breaches[0])
    try:
        fixed = ast.parse(plan["signature"] + "\n    pass").body[0]
        fixed.body = statements
        source = ast.unparse(fixed) + "\n"
        compile(source, "<method-proposal>", "exec", dont_inherit=True)
    except (SyntaxError, ValueError, RecursionError) as error:
        return _refusal("body", str(error))
    return source
