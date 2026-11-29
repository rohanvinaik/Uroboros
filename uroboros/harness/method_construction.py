"""Render source-bound proposals for the ordinary interface patch checker.

prepare/render implement the legacy single-method wire. fixed_plan/fixed_cells
use a declaration-free wire: only statement cells and explicit module imports.
A checked binding plan also restricts the statement edit to the witnessed load or
its binding. The caller still compiles and freshly checks the whole candidate.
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


def fixed_plan(source, class_name, headers, warrant, *, binding=None):
    """Use only compiler-owned declarations, with a separate module-import cell."""
    if not headers:
        return None
    instruction = (
        "The editor owns all method declarations. Return a JSON object with a bodies object keyed by "
        "the named methods you change. Each value contains Python statements only, not a wrapper or "
        "header. A subset is allowed. Local helper functions remain lexical. Put any proposed module "
        "imports in the optional imports string, never in a body; ordinary import policy applies."
    )
    if binding:
        instruction += " The editor supplies this binding at module scope: " + binding["statement"] + "."
    if warrant.get("type") == "checked_binding_prerequisite":
        instruction += (
            " Repair only the witnessed undefined name: replace that load with the intended expression, "
            "add a concrete assignment to that name, or propose a permitted import binding that name. "
            "Leave the remaining statements and public checks unchanged."
        )
    return {
        "fixed_headers": headers, "scope": list(headers), "class_name": class_name,
        "source_sha256": hashlib.sha256(source.encode()).hexdigest(), "warrant": warrant,
        "instruction": instruction + "\nFixed declarations:\n" + "\n".join(headers.values()),
        "schema": {
            "type": "object", "required": ["bodies"], "additionalProperties": False,
            "properties": {
                "bodies": {"type": "object", "minProperties": 1, "additionalProperties": False,
                           "properties": {n: {"type": "string", "minLength": 1} for n in headers}},
                "imports": {"type": "string"},
            },
        },
        **({"fixed_module_import": binding} if binding else {}),
    }


def fixed_cells(reply, plan):
    """Decode statement cells without accepting any writer-provided method header."""
    try:
        data = json.loads(_unfence(reply.strip(), {"", "json"}), object_pairs_hook=_fields)
        if not isinstance(data, dict) or set(data) - {"bodies", "imports"}:
            return _refusal("reply", "Supply bodies and optionally an imports string.")
        values = data.get("bodies")
        if not isinstance(values, dict) or not values:
            return _refusal("reply", "Supply a nonempty bodies object.")
        if unknown := values.keys() - plan["fixed_headers"].keys():
            return _refusal("scope", "Unscoped method names: " + ", ".join(sorted(unknown)))
        imports = ast.parse(data.get("imports", ""), type_comments=True)
        if imports.type_ignores or any(not isinstance(node, (ast.Import, ast.ImportFrom)) for node in imports.body):
            return _refusal("imports", "The imports cell accepts only module import statements.")
        fixed = plan.get("fixed_module_import")
        nodes = [*ast.parse(fixed["statement"]).body, *imports.body] if fixed else imports.body
        bodies = {}
        for name, value in values.items():
            body = textwrap.dedent(value.strip("\r\n"))
            tree = ast.parse(textwrap.dedent(_unfence(body, {"", "py", "python"})), type_comments=True)
            if not tree.body or tree.type_ignores:
                return _refusal("body", "The body needs executable Python statements.", method=name)
            if any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name for n in tree.body):
                return _refusal("wrapper", "Do not submit a method declaration in a body cell.", method=name)
            bodies[name] = tree.body
        return bodies, nodes
    except (AttributeError, TypeError, ValueError, SyntaxError, RecursionError) as error:
        return _refusal("reply", str(error))


def _site(node):
    return (node.lineno, node.col_offset, node.end_lineno, node.end_col_offset)


def binding_edit_allowed(source, plan, bodies, imports):
    """Hold the method fixed except for the witnessed load or a producer of its binding."""
    warrant = plan["warrant"]
    method, name = warrant["method"], warrant["site"]["name"]
    if set(bodies) != {method}:
        return False
    _, cls = interface_shape._module(source)
    before = interface_shape._members(cls, interface=False)[method].body
    after = bodies[method]

    def fingerprint(body):
        return ast.dump(ast.Module(body=body, type_ignores=[]))

    if imports:
        return (len(imports) == 1 and len(imports[0].names) == 1
                and (alias := imports[0].names[0]).name != "*"
                and (alias.asname or alias.name.split(".")[0]) == name
                and fingerprint(before) == fingerprint(after))

    site = warrant["site"]
    position = (site["line"], site["column"], site["end_line"], site["end_column"])
    replaced = False

    def same_except_load(left, right):
        nonlocal replaced
        if isinstance(left, ast.Name) and left.id == name and isinstance(left.ctx, ast.Load) and _site(left) == position:
            replaced = isinstance(right, ast.expr) and ast.dump(left) != ast.dump(right)
            return replaced
        if type(left) is not type(right):
            return False
        if isinstance(left, list):
            return len(left) == len(right) and all(same_except_load(a, b) for a, b in zip(left, right))
        if isinstance(left, ast.AST):
            return all(same_except_load(v, getattr(right, k)) for k, v in ast.iter_fields(left))
        return left == right

    if same_except_load(before, after) and replaced:
        return True

    class StripBinding(ast.NodeTransformer):
        def visit_Assign(self, node):
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name:
                return None
            return self.generic_visit(node)

    proposed = ast.Module(body=after, type_ignores=[])
    original = fingerprint(before)
    # Transform a copy: the statements still pass the ordinary patch policy below.
    from copy import deepcopy

    return original != fingerprint(after) and original == ast.dump(StripBinding().visit(deepcopy(proposed)))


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
