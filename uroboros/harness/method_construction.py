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
            "with indentation for nested blocks. Other methods stay available to call. "
            "Local helper functions may be defined lexically inside the body; nested imports and classes are refused. "
            "To use a module import, supply exactly one wrapper def with the fixed declaration, preceded only by "
            "top-level import statements; the ordinary import policy still decides whether they are admitted."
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


def _refusal(code, detail, **evidence):
    return {"outcome": "refused", "code": "construction:" + code, "detail": detail, **evidence}


def _fixed_wrapper(node, plan):
    return (
        isinstance(node, ast.FunctionDef)
        and not node.decorator_list
        and not node.type_params
        and not node.type_comment
        and interface_shape._signature(node) == plan["signature"]
    )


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
        expected = ast.parse(plan["signature"] + "\n    pass").body[0]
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
    top = tree.body
    import_types = (ast.Import, ast.ImportFrom)
    definitions = (ast.FunctionDef, ast.AsyncFunctionDef)
    if not isinstance(expected, ast.FunctionDef):
        return _refusal("signature", plan["signature"])
    imports = []
    statements = top
    standalone = [node for node in top if not isinstance(node, import_types)]
    if (
        any(isinstance(node, definitions) and node.name == expected.name for node in top)
        or (len(standalone) == 1 and isinstance(standalone[0], definitions))
    ):
        wrapper = standalone[0]
        if len(standalone) != 1 or wrapper is not top[-1]:
            return _refusal(
                "wrapper",
                "Supply imports followed by exactly one wrapper " + plan["signature"],
            )
        if not isinstance(wrapper, ast.FunctionDef) or not _fixed_wrapper(wrapper, plan):
            return _refusal("signature", plan["signature"])
        imports, statements = top[:-1], wrapper.body
    # Local functions keep their lexical bindings. The ordinary patch checker
    # checks the rendered method and any proposed module import together.
    if site := interface_shape.body_declaration_site(statements, plan["method"]):
        return _refusal(
            "declaration",
            "Supply statements for the named method without nested classes or imports.",
            site=site,
        )
    if plan.get("fixed_module_import") and imports:
        return _refusal("wrapper", "The module binding is fixed by the plan. Do not supply imports.")
    if breaches := contract._policy_breaches(statements):
        return _refusal("body_policy", breaches[0])
    try:
        expected.body = statements
        module = ast.Module(body=[*imports, expected], type_ignores=[])
        ast.fix_missing_locations(module)
        source = ast.unparse(module) + "\n"
        compile(source, "<method-proposal>", "exec", dont_inherit=True)
    except (SyntaxError, ValueError, RecursionError) as error:
        return _refusal("body", str(error))
    return source
