"""Preserve the supplied Python receiver and its declaration while editing method bodies.

inspect_interface reads one base-class module and its one-class implementation without
importing either. With interface_module=None the supplied class is implemented in place.
Its signatures are bound instance-method declarations, including
the receiver in each displayed header. Unsupported binding forms yield a refusal.
apply_patch accepts ordinary definitions or one implementation-class wrapper.
fixed_headers and apply_bodies expose compiler-owned declarations and accept only
AST statement cells, module imports and optional new typed class helpers. Both patch paths preserve the module,
check additions against the stock import and body policies, and compile the result.
Neither executes code or establishes a behavioral or mutation judgment.
"""

from __future__ import annotations

import ast
import builtins
import copy
import keyword
import re
import textwrap
from dataclasses import dataclass

from . import contract


class _Refusal(Exception):
    def __init__(self, code: str, detail: str, **evidence):
        self.result = {"outcome": "refused", "code": f"interface:{code}", "detail": detail, **evidence}


@dataclass
class _Shape:
    tree: ast.Module
    target: ast.ClassDef
    base: ast.ClassDef
    interface_module: str | None
    interface_bindings: dict[str, str]
    declared: set[str]
    public: dict[str, ast.FunctionDef]
    current: dict[str, ast.FunctionDef]
    active: set[str]


def _parse(source: str) -> ast.Module:
    if not isinstance(source, str) or not source.strip():
        raise _Refusal("source", "Expected nonempty Python source.")
    tree = ast.parse(source, type_comments=True)
    compile(tree, "<supplied-interface>", "exec", dont_inherit=True)
    return tree


def _doc(node: ast.AST) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)


def _module(source: str) -> tuple[ast.Module, ast.ClassDef]:
    tree = _parse(source)
    declarations = [node for node in tree.body if not isinstance(node, (ast.Import, ast.ImportFrom)) and not _doc(node)]
    if len(declarations) != 1 or not isinstance(declarations[0], ast.ClassDef):
        raise _Refusal("module_shape", "Supply a module containing imports and one class declaration.")
    cls = declarations[0]
    if cls.decorator_list or cls.keywords or cls.type_params:
        raise _Refusal("class_declaration", cls.name)
    if any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in tree.body[tree.body.index(cls) + 1 :]):
        raise _Refusal("late_import", cls.name)
    if any(alias.name == "*" for node in tree.body if isinstance(node, ast.ImportFrom) for alias in node.names):
        raise _Refusal("star_import", cls.name)
    return tree, cls


def _bindings(tree: ast.Module) -> dict[str, str]:
    """The bound module name and its origin, including ordinary import aliases."""
    result = {}
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            pairs = [(node.name, "<declared>")]
        elif isinstance(node, ast.Import):
            pairs = [(a.asname or a.name.split(".")[0], a.name if a.asname else a.name.split(".")[0]) for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module != "__future__":
            prefix = "." * node.level + (node.module or "")
            pairs = [(a.asname or a.name, f"{prefix}.{a.name}") for a in node.names]
        else:
            continue
        for name, meaning in pairs:
            if name in result and result[name] != meaning:
                raise _Refusal("ambiguous_binding", name)
            result[name] = meaning
    return result


def _origin(expr, bindings):
    path = ast.unparse(expr)
    root, sep, rest = path.partition(".")
    return bindings.get(root, root if root in vars(builtins) else "<unbound>") + sep + rest


def _members(cls: ast.ClassDef, *, interface: bool) -> dict[str, ast.FunctionDef]:
    result = {}
    for member in cls.body:
        if _doc(member) or isinstance(member, ast.Pass):
            continue
        if not isinstance(member, ast.FunctionDef):
            raise _Refusal("member_declaration", f"{cls.name} contains {type(member).__name__}.")
        if member.name in result:
            raise _Refusal("duplicate_method", member.name)
        _instance_method(member, interface=interface)
        result[member.name] = member
    return result


def _instance_method(method: ast.FunctionDef, *, interface: bool):
    if not (method.args.posonlyargs or method.args.args) or method.type_params or method.type_comment:
        raise _Refusal("method_declaration", method.name)
    if method.name.startswith("__") and method.name != "__init__":
        raise _Refusal("special_method", method.name)
    for decorator in method.decorator_list:
        if not interface or ast.unparse(decorator) not in {"abstractmethod", "abc.abstractmethod"}:
            raise _Refusal("descriptor", method.name)


def _signature(fn: ast.FunctionDef) -> str:
    returns = " -> " + ast.unparse(fn.returns) if fn.returns else ""
    return f"def {fn.name}({ast.unparse(fn.args)}){returns}:"


def _union_operands(node, bindings):
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return [node.left, node.right]
    if isinstance(node, ast.Subscript):
        origin = _origin(node.value, bindings)
        if origin == "typing.Optional" and not isinstance(node.slice, ast.Tuple):
            return [node.slice, ast.Constant(value=None)]
        if origin == "typing.Union":
            return node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]
    return None


def _type_key(node, bindings):
    """A finite union or a builtin type expression. Other annotations remain exact-AST only."""
    if isinstance(node, ast.Constant) and node.value is None:
        return ("none",)
    if (operands := _union_operands(node, bindings)) is not None:
        members = set()
        for operand in operands:
            key = _type_key(operand, bindings)
            if key is None:
                return None
            members.update(key[1] if key[0] == "union" else [key])
        if not members or members == {("none",)}:
            return None
        return ("union", frozenset(members)) if len(members) > 1 else members.pop()
    if isinstance(node, (ast.Name, ast.Attribute)):
        origin = _origin(node, bindings).removeprefix("builtins.")
        if type(vars(builtins).get(origin)) is type:
            return ("builtin", origin)
    if isinstance(node, ast.Subscript):
        base = _type_key(node.value, bindings)
        if base and base[0] == "builtin" and base[1] in {"list", "dict", "tuple", "set", "frozenset", "type"}:
            args = node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]
            keys = tuple(_type_key(arg, bindings) for arg in args)
            if None not in keys:
                return ("generic", base, keys)
    return None


def _patch_annotation(offered, given, namespaces):
    if offered is None or _dump(offered) == _dump(given):
        return given
    if namespaces and given is not None:
        proposed, declared = namespaces
        if any(
            _union_operands(node, bindings) is not None
            for root, bindings in ((offered, proposed), (given, declared))
            for node in ast.walk(root)
        ):
            offered_key = _type_key(offered, proposed)
            if offered_key is not None and offered_key == _type_key(given, declared):
                return given
    return offered


def _check_signature(offered: ast.FunctionDef, given: ast.FunctionDef, *, patch: bool, namespaces=None):
    """Use the supplied header verbatim in structure; a patch can leave annotations implicit."""
    args = copy.deepcopy(offered.args)
    left = [n for n in ast.walk(args) if isinstance(n, ast.arg)]
    right = [n for n in ast.walk(given.args) if isinstance(n, ast.arg)]
    if patch:
        for a, b in zip(left, right):
            a.annotation = _patch_annotation(a.annotation, b.annotation, namespaces)
    returns = _patch_annotation(offered.returns, given.returns, namespaces) if patch else offered.returns
    if ast.dump(args) != ast.dump(given.args) or _dump(returns) != _dump(given.returns):
        raise _Refusal("signature_change", _signature(given), method=given.name, offered=_signature(offered))


def _dump(node):
    return None if node is None else ast.dump(node)


def _same_class(interface, tree, base, target):
    if target.name != base.name or [_dump(n) for n in target.bases] != [_dump(n) for n in base.bases]:
        raise _Refusal("class_change", base.name)
    # An existing import must still execute with the same binding and order.
    actual = iter(ast.dump(n) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)))
    for node in interface.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)) and ast.dump(node) not in actual:
            raise _Refusal("supplied_import", ast.unparse(node))


def _shape(interface_source, starter_source, interface_module, active):
    inplace = interface_module is None
    if not inplace and (
        not isinstance(interface_module, str)
        or not all(n.isidentifier() and not keyword.iskeyword(n) for n in interface_module.split("."))
    ):
        raise _Refusal("module_name", "Supply an importable interface module name.")
    interface, base = _module(interface_source)
    origins = _bindings(interface)
    allowed_bases = {"abc.ABC", "object"} if inplace else {"abc.ABC", "typing.Protocol", "object"}
    if any(_origin(n, origins) not in allowed_bases for n in base.bases):
        raise _Refusal("inherited_interface", base.name)
    tree, target = _module(starter_source)
    bindings = _bindings(tree)
    if inplace:
        _same_class(interface, tree, base, target)
    elif len(target.bases) != 1 or _origin(target.bases[0], bindings) != f"{interface_module}.{base.name}":
        raise _Refusal("receiver_base", f"{target.name} must inherit the supplied {base.name}.")
    public = _members(base, interface=not inplace)
    declared = set(public)
    current = _members(target, interface=False)
    if inplace and (missing := public.keys() - current.keys()):
        raise _Refusal("missing_method", ", ".join(sorted(missing)))
    if "__init__" not in public:
        implicit = ast.parse("def __init__(self): pass").body[0]
        assert isinstance(implicit, ast.FunctionDef)
        public["__init__"] = implicit if inplace else current.get("__init__", implicit)
    for name in current.keys() & public.keys():
        _check_signature(current[name], public[name], patch=False)
    if active is None:
        enabled = set(public)
    else:
        if not isinstance(active, (tuple, list, set, frozenset, dict)) or not all(isinstance(name, str) for name in active):
            raise _Refusal("active_methods", "Supply a collection of public method names.")
        enabled = set(active) | {"__init__"}
        if unknown := enabled - public.keys():
            raise _Refusal("unknown_method", ", ".join(sorted(unknown)))
    shape = _Shape(tree, target, base, interface_module, origins, declared, public, current, enabled)
    _signature_imports(shape, enabled, [])
    return shape


def inspect_interface(interface_source, starter_source, interface_module, *, active=None) -> dict:
    """Return classes and exact active headers, or a named declaration refusal."""
    try:
        shape = _shape(interface_source, starter_source, interface_module, active)
        headers = {name: _signature(fn) for name, fn in shape.public.items()}
        return {
            "outcome": "ready",
            "code": "interface:ready",
            "class_name": shape.target.name,
            "base_name": shape.base.name,
            "all_signatures": headers,
            "signatures": {name: value for name, value in headers.items() if name in shape.active},
        }
    except _Refusal as failure:
        return failure.result
    except (SyntaxError, ValueError, RecursionError, UnicodeError) as error:
        return {"outcome": "refused", "code": "interface:syntax", "detail": str(error)}


def _patch_text(raw, *, strict_layout=False):
    if not isinstance(raw, str):
        raise _Refusal("patch_source", "Supply Python method definitions.")
    source = raw.strip("\n")
    if (source.lstrip().startswith("```") if strict_layout else "```" in source):
        match = re.fullmatch(r"\s*```(?:python|py)?[ \t]*\n(.*?)\n```\s*", source, re.DOTALL)
        if match is None:
            raise _Refusal("patch_envelope", "Supply exactly one Python block or ordinary definitions.")
        source = match.group(1)
    return textwrap.dedent(source)


def _patch_nodes(raw, shape, *, strict_layout=False, ignore_docstrings=False):
    tree = ast.parse(_patch_text(raw, strict_layout=strict_layout), type_comments=True)
    if tree.type_ignores:
        raise _Refusal("type_comment", "Type-ignore declarations cannot be relocated.")
    wrapped = False
    for node in tree.body:
        if ignore_docstrings and _doc(node):
            continue
        if isinstance(node, ast.ClassDef):
            wrong_base = node.bases and [_dump(n) for n in node.bases] != [_dump(n) for n in shape.target.bases]
            if (
                wrapped
                or node.name != shape.target.name
                or wrong_base
                or node.keywords
                or node.decorator_list
                or node.type_params
            ):
                raise _Refusal("class_change", shape.target.name)
            wrapped = True
            for member in node.body:
                if ignore_docstrings and _doc(member):
                    continue
                if not isinstance(member, ast.FunctionDef) and (strict_layout or not _doc(member)):
                    raise _Refusal("patch_member", type(member).__name__)
                yield member
        else:
            yield node


def body_declaration_site(statements, method):
    """A structural diagnostic, not permission to relocate a statement."""
    import_types = (ast.Import, ast.ImportFrom)
    for index, statement in enumerate(statements):
        for node in ast.walk(statement):
            if isinstance(node, (*import_types, ast.ClassDef)):
                site = {"method": method, "statement": index, "category": type(node).__name__,
                        "line": node.lineno, "column": node.col_offset,
                        "direct": node is statement}
                if isinstance(node, import_types):
                    site["import"] = ast.unparse(node)
                return site
    return None


def _render_method(node, shape, proposal_bindings):
    _instance_method(node, interface=False)
    name = node.name
    if name in shape.public and name not in shape.active:
        raise _Refusal("inactive_method", name)
    fixed = shape.public.get(name) or shape.current.get(name)
    if fixed:
        declared_bindings = {**shape.interface_bindings, **dict.fromkeys(shape.declared, "<class-member>")}
        namespaces = (proposal_bindings, declared_bindings) if name in shape.declared else None
        _check_signature(node, fixed, patch=True, namespaces=namespaces)
    else:
        if name in dir(object):
            raise _Refusal("helper_name", name)
        signature = [node.args, node.returns] if node.returns else [node.args]
        if any(isinstance(n, (ast.Call, ast.NamedExpr, ast.Lambda)) for root in signature for n in ast.walk(root)):
            raise _Refusal("helper_signature", name)
    verdict, encoded = contract.json_from_ast(node.body)
    if verdict == "ok":
        verdict, body = contract.ast_from_json(encoded, "stmt", "*", contract.BODY_EXCLUDES)
    if verdict != "ok":
        site = body_declaration_site(node.body, name)
        failure = re.match(r"bad:\$\[(\d+)\]", verdict)
        if site and failure and int(failure[1]) == site["statement"]:
            site["path"] = verdict.removeprefix("bad:")
            raise _Refusal("body_ast", f"{name}: {verdict}", site=site)
        raise _Refusal("body_ast", f"{name}: {verdict}")
    if breaches := contract._policy_breaches([body] if fixed else [body, node.args, node.returns]):
        raise _Refusal("body_policy", f"{name}: {breaches[0]}")
    receiver = (node.args.posonlyargs or node.args.args)[0].arg
    dispatch_owners = {receiver, shape.target.name, *(ast.unparse(base) for base in shape.target.bases)}
    for statement in body:
        for part in ast.walk(statement):
            if isinstance(part, ast.Global):
                raise _Refusal("global_binding", ", ".join(part.names))
            if (
                isinstance(part, ast.Attribute)
                and isinstance(part.ctx, (ast.Store, ast.Del))
                and part.attr in shape.public
                and ast.unparse(part.value) in dispatch_owners
            ):
                raise _Refusal("dispatch_change", part.attr)
    method = copy.copy(fixed or node)
    method.decorator_list = []
    method.body = body
    return method


def _annotation_symbols(node, origins):
    """Read lexical names, descending into forward types while preserving Literal payloads."""
    if isinstance(node, ast.Constant):
        if isinstance(node.value, str):
            try:
                expression = ast.parse(node.value, mode="eval").body
            except SyntaxError:
                raise _Refusal("forward_reference", node.value) from None
            yield from _annotation_symbols(expression, origins)
        return
    if isinstance(node, ast.Name):
        yield node.id
        return
    if isinstance(node, ast.Subscript):
        yield from _annotation_symbols(node.value, origins)
        generic = _origin(node.value, origins)
        if generic in {"typing.Literal", "typing_extensions.Literal"}:
            # A Literal member may be an imported enum value. A literal string is data.
            yield from (n.id for n in ast.walk(node.slice) if isinstance(n, ast.Name))
            return
        if generic in {"typing.Annotated", "typing_extensions.Annotated"} and isinstance(node.slice, ast.Tuple):
            first, *metadata = node.slice.elts
            yield from _annotation_symbols(first, origins)
            yield from (n.id for expr in metadata for n in ast.walk(expr) if isinstance(n, ast.Name))
            return
        yield from _annotation_symbols(node.slice, origins)
        return
    if isinstance(node, (ast.Call, ast.NamedExpr, ast.Lambda)):
        raise _Refusal("executable_annotation", ast.unparse(node))
    for child in ast.iter_child_nodes(node):
        yield from _annotation_symbols(child, origins)


def _header_symbols(header, origins):
    result = set()
    for arg in [*header.args.posonlyargs, *header.args.args, header.args.vararg, *header.args.kwonlyargs, header.args.kwarg]:
        if arg is not None and arg.annotation is not None:
            result.update(_annotation_symbols(arg.annotation, origins))
    if header.returns is not None:
        result.update(_annotation_symbols(header.returns, origins))
    for default in [*header.args.defaults, *header.args.kw_defaults]:
        if default is not None:
            if any(isinstance(n, (ast.Call, ast.NamedExpr, ast.Lambda)) for n in ast.walk(default)):
                raise _Refusal("executable_default", _signature(header))
            result.update(n.id for n in ast.walk(default) if isinstance(n, ast.Name))
    return result


def _signature_imports(shape, edited, additions):
    """Bind names a copied public header refers to in its original module."""
    bindings = _bindings(ast.Module(body=[*shape.tree.body, *additions], type_ignores=[]))
    for name in sorted(set(edited) & shape.public.keys()):
        from_interface = shape.interface_module is not None and name in shape.declared
        origins = shape.interface_bindings if from_interface else bindings
        for symbol in sorted(_header_symbols(shape.public[name], origins)):
            if symbol not in origins:
                if symbol not in vars(builtins) or symbol in bindings:
                    raise _Refusal("signature_binding", symbol)
                continue
            if not from_interface:
                continue
            address = f"{shape.interface_module}.{symbol}"
            expected = address if origins[symbol] == "<declared>" else origins[symbol]
            if bindings.get(symbol) in {expected, address}:
                continue
            if symbol in bindings:
                raise _Refusal("signature_binding", symbol)
            additions.append(ast.ImportFrom(module=shape.interface_module, names=[ast.alias(name=symbol)], level=0))
            bindings[symbol] = address
    return bindings


def _import_key(node, alias):
    """Identify one import independently of its grouping with other names."""
    if isinstance(node, ast.ImportFrom):
        return node.level, node.module, alias.name, alias.asname
    return None, None, alias.name, alias.asname


def _compile_with_sites(tree, methods, cells):
    """Compile before rendering; temporary locations identify syntax faults in fresh body nodes."""
    first = 1 + max((getattr(node, "end_lineno", 0) or 0 for node in ast.walk(tree)), default=0)
    sites = {}

    def visit(value, path, method, cell):
        if isinstance(value, list):
            for index, child in enumerate(value):
                visit(child, f"{path}[{index}]", method, cell)
        elif isinstance(value, ast.AST):
            if "lineno" in value._attributes and not hasattr(value, "lineno"):
                line = first + len(sites)
                value.lineno = value.end_lineno = line
                value.col_offset, value.end_col_offset = 0, 1
                sites[line] = {"method": method, "cell": cell, "path": path, "category": type(value).__name__}
            for field, child in ast.iter_fields(value):
                visit(child, f"{path}.{field}", method, cell)

    for method, cell in cells.items():
        visit(methods[method].body, cell, method, cell)
    try:
        compile(ast.fix_missing_locations(tree), "<candidate>", "exec", dont_inherit=True)
    except SyntaxError as error:
        if site := sites.get(error.lineno):
            raise _Refusal("syntax", error.msg, site=site) from None
        raise


def _write_patch(nodes, shape, *, cells=None):
    existing_imports = [n for n in shape.tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    known = {_import_key(n, a) for n in existing_imports for a in n.names}
    bound = {a.asname or a.name.split(".")[0] for n in existing_imports for a in n.names}
    bound.update({shape.target.name, *vars(builtins)})
    additions = []
    methods = {}
    for node in nodes:
        if _doc(node):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            spelling = ast.unparse(node)
            aliases = [a.asname or a.name.split(".")[0] for a in node.names]
            if "*" in aliases:
                raise _Refusal("import", spelling, reason="wildcard")
            if len(set(aliases)) != len(aliases):
                duplicate = next(alias for alias in aliases if aliases.count(alias) > 1)
                raise _Refusal("import", spelling, reason=f"duplicate_alias:{duplicate}")
            node.names = [a for a in node.names if _import_key(node, a) not in known]
            if not node.names:
                continue
            verdict = contract._import_verdict(node, "", bound)
            if verdict != "ok":
                raise _Refusal("import", spelling, reason=verdict)
            additions.append(node)
            known.update(_import_key(node, a) for a in node.names)
            bound.update(a.asname or a.name.split(".")[0] for a in node.names)
            continue
        if not isinstance(node, ast.FunctionDef):
            raise _Refusal("patch_member", type(node).__name__)
        if node.name in methods:
            raise _Refusal("duplicate_method", node.name)
        methods[node.name] = node
    if not methods:
        raise _Refusal("empty_patch", "Supply at least one method definition.")
    bindings = _signature_imports(shape, methods, additions)
    if shape.interface_module:
        exports = {f"{shape.interface_module}.{name}": origin for name, origin in shape.interface_bindings.items()}
        bindings = {name: exports.get(origin, origin) for name, origin in bindings.items()}
    # Class-local functions can shadow module imports in annotation scopes.
    bindings.update(dict.fromkeys(shape.current.keys() | methods.keys(), "<class-member>"))
    try:
        methods = {name: _render_method(fn, shape, bindings) for name, fn in methods.items()}
    except _Refusal as exc:
        if "site" in exc.result:
            exc.result["proposal_methods"] = list(methods)
        raise
    index = shape.tree.body.index(shape.target)
    shape.tree.body[index:index] = additions
    for name, fn in methods.items():
        if name in shape.current:
            shape.target.body[shape.target.body.index(shape.current[name])] = fn
        else:
            shape.target.body.append(fn)
    tree = shape.tree
    if cells:
        _compile_with_sites(tree, methods, cells)
    else:
        compile(ast.fix_missing_locations(tree), "<candidate>", "exec", dont_inherit=True)
    source = ast.unparse(tree) + "\n"
    compile(source, "<candidate>", "exec", dont_inherit=True)
    return {"outcome": "written", "code": "interface:written", "methods": list(methods), "source": source}


def fixed_headers(interface_source, selected_source, interface_module, active=None):
    """Enumerate compiler-owned cells, including helpers already in the implementation."""
    shape = _shape(interface_source, selected_source, interface_module, active)
    return {name: _signature(node) for name, node in _fixed_methods(shape).items()}


def _fixed_methods(shape):
    return {**{n: f for n, f in shape.public.items() if n in shape.active},
            **{n: f for n, f in shape.current.items() if n not in shape.public}}


def apply_bodies(interface_source, selected_source, interface_module, bodies, imports, active=None, *, helpers=(),
                 diagnostic_cells=False, offered_headers=None):
    """Fill trusted headers from ASTs and check any offered spelling before discarding it."""
    try:
        shape = _shape(interface_source, selected_source, interface_module, active)
        fixed = _fixed_methods(shape)
        methods = []
        for name, statements in bodies.items():
            if name not in fixed:
                raise _Refusal("inactive_method", name)
            offered = (offered_headers or {}).get(name)
            method = copy.copy(fixed[name] if offered is None else offered)
            if offered is None:
                method.decorator_list = []
            method.body = statements
            methods.append(method)
        for helper in helpers:
            if not isinstance(helper, ast.FunctionDef) or helper.name in shape.public or helper.name in shape.current:
                raise _Refusal("helper_name", getattr(helper, "name", type(helper).__name__))
        cells = ({**{name: f"$.bodies.{name}" for name in bodies},
                  **{fn.name: f"$.helpers[{i}].body" for i, fn in enumerate(helpers)}} if diagnostic_cells else None)
        return _write_patch([*imports, *methods, *helpers], shape, cells=cells)
    except _Refusal as failure:
        return failure.result
    except (SyntaxError, TypeError, ValueError, RecursionError, UnicodeError) as error:
        return {"outcome": "refused", "code": "interface:syntax", "detail": str(error)}


def apply_patch(interface_source, selected_source, interface_module, raw, active=None) -> dict:
    """Compile a complete candidate atomically from code proposals and fixed public declarations."""
    try:
        shape = _shape(interface_source, selected_source, interface_module, active)
        return _write_patch(_patch_nodes(raw, shape), shape)
    except _Refusal as failure:
        return failure.result
    except (SyntaxError, ValueError, RecursionError, UnicodeError) as error:
        return {"outcome": "refused", "code": "interface:syntax", "detail": str(error)}
