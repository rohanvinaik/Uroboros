"""Brief spans and declared interfaces (docs/RULINGS, 2026-12-04 approval of the L2 choices; docs/BUILD_SPEC.md, L2).

Frozen interface (L2, part 1):
    Span(id, start, end, text): frozen dataclass. id is "s1", "s2", ... in order; start and end are character
        offsets into Brief.text, half-open; text == brief.text[start:end].
    Param(name, sort, has_default, kind, annotation): annotation is the declared annotation text as ast.unparse gives it ("" when
        none), kept so a header shows `list[int]` where the sort is `list`; it is not compared. Callable.returns_annotation is the same
        for the return. kind is "positional_only", "positional_or_keyword" or "keyword_only", from the
        declaration (the lead's decision: the observer calls each parameter the way its kind takes it). sort from the annotation: int bool float str map to themselves; None maps to
        "none"; list and List to "list"; tuple to "tuple"; dict to "dict"; set to "set"; frozenset to "frozenset";
        any other bare class name to that name (a nominal sort); a missing annotation is "".
    Callable(path, kind, params, returns, header): header is the exact source text of the def line(s), from def (or async
        def) through the colon that ends the signature (decorators excluded), with " ..." appended; for a class, its
        __init__ header, None when it has none (the lead's decision: a slot shows the person's own declared interface).
        path is (module, name) for a function, (module, class, method) for a
        method, (module, class) for a class (its constructor). kind is "function", "method" or "class". params
        exclude self. returns is the sort of the return annotation, "" if none; for a class, the class name.
    AuthoredBound(region, max_growth): an authored performance bound (the lead's decision; FORM.md: "The declaration form is
        fixed in the unit brief, for its exact syntax only"). GROWTH_CLASSES are Detective's growth classes.
    Declarations(module, callables, bounds, fences): fences are (region path, family, warrant) from `# fence: <family>` comments
        (the lead's decision; FORM.md: a fence is an authored form obligation against a move family, an authored must-not),
        each in a run of comment lines directly above a declared def or method (decorators between allowed; it may stack with a
        `# bound:` line); family is one of FENCE_FAMILIES (a test pins them to form_controller.FAMILY_BANKS) and the warrant is
        "declarations line N: # fence: <family>". An unknown family, a misplaced comment or a repeated fence is a ValueError
        naming the line. bounds are the `# bound: <class>` comment lines of the declarations source,
        each directly above a declared def (a function; decorators may sit between), read with tokenize because
        ast drops comments; the comment stays in the source. An unknown class or a comment not directly above a declared def
        (two stacked comments included), or a bound on a method (the budget instrument needs a constructed receiver, so
        it could only ever be unmeasured: the lead's decision) is a ValueError naming the line (the run refuses to start, exit 2).
    (callables:) the top-level functions and classes with their methods. Names starting with
        "_" are skipped, except "__init__", which supplies the class's constructor params.
    read_declarations(module, source) -> Declarations: parses the header with ast; bodies ignored. ValueError on a
        syntax error.
    roles_for(decl, path) -> dict[str, str]: role name -> sort for one callable: its params, plus the return role with
        the return sort (omitted if returns is "" or kind is "class"). The return role is named "result"; when a
        parameter already has that name it is "result_", and "result__" when "result_" is taken too, and so on.
        KeyError when path is not declared.
    cut_spans(text) -> tuple[Span, ...]: deterministic. Split at line breaks. Within a line, a leading bullet
        marker ("-", "*", "•" or "<digits>." followed by a space or tab) is not part of any span. Split after
        ".", "?" or "!" when followed by whitespace or the end of the line. Strip whitespace from both ends of each
        piece, adjusting the offsets; drop empty pieces.
    Brief(text, spans, declarations, examples=()): frozen dataclass. examples: the example blocks (2C unit 1, below).
    read_brief(text, module, declarations_source) -> Brief.

Standard library only.
"""

import ast
import io
import re
import tokenize
import types
from dataclasses import dataclass, field

from uroboros.abstract_value import AbstractValue, StateRole
from uroboros.obligations import Provenance


@dataclass(frozen=True)
class Span:
    id: str
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class Param:
    name: str
    sort: str
    has_default: bool
    kind: str = "positional_or_keyword"  # "positional_only", "positional_or_keyword" or "keyword_only" (varargs skipped)
    annotation: str = field(default="", compare=False)  # the declared annotation text, as ast.unparse gives it; "" when none


@dataclass(frozen=True)
class Callable:
    path: tuple[str, ...]
    kind: str
    params: tuple[Param, ...]
    returns: str
    header: str | None
    returns_annotation: str = field(default="", compare=False)  # the declared return annotation text; "" when none


GROWTH_CLASSES: tuple[str, ...] = ("constant", "sublinear", "linear", "superlinear", "quadratic_plus")
# The move families a fence may name: the keys of form_controller.FAMILY_BANKS, repeated here because brief stays stdlib-only;
# a test pins them equal.
FENCE_FAMILIES: tuple[str, ...] = (
    "extract_function", "deduplicate", "relocate", "lint_fix", "rename",
    "memoize", "set_membership", "hoist_invariant", "closed_form", "direct_iteration",
)


@dataclass(frozen=True)
class AuthoredBound:
    """An authored performance bound: the region it constrains, and the largest growth class it may take."""

    region: tuple[str, ...]
    max_growth: str


@dataclass(frozen=True)
class Declarations:
    module: str
    callables: tuple[Callable, ...]
    bounds: tuple[AuthoredBound, ...] = ()
    fences: tuple[tuple[tuple[str, ...], str, str], ...] = ()


@dataclass(frozen=True)
class ExampleLine:
    """One line of an example block (2C unit 1). kind is "prompt", "continuation" or "expected"; text is the line without its
    indentation and its ">>> " or "... " prefix; start and end are half-open offsets into Brief.text of that text."""

    kind: str
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class ExampleBlock:
    """A worked example: a run of lines that begins with a prompt. id is "x1", "x2", ... in text order; start is the offset of
    the first line's ">>>", end the end of the last line's text."""

    id: str
    start: int
    end: int
    lines: tuple[ExampleLine, ...]


@dataclass(frozen=True)
class Brief:
    text: str
    spans: tuple[Span, ...]
    declarations: Declarations
    examples: tuple[ExampleBlock, ...] = ()
    abstract: tuple[AbstractValue, ...] = ()  # the classes' abstract values (Phase 2M, unit 5); read_brief leaves them empty


_SCALAR_SORTS = frozenset({"int", "bool", "float", "str"})
_CONTAINER_SORTS = {
    "list": "list",
    "List": "list",
    "tuple": "tuple",
    "Tuple": "tuple",
    "dict": "dict",
    "Dict": "dict",
    "set": "set",
    "Set": "set",
    "frozenset": "frozenset",
    "FrozenSet": "frozenset",
}
_BULLET = re.compile(r"[ \t]*(?:[-*•]|\d+\.)[ \t]+")
_SENTENCE_END = re.compile(r"[.?!](?=\s|$)")


# Declarations.

def read_declarations(module: str, source: str) -> Declarations:
    tree = _parse(source)
    callables: list[Callable] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and _is_public(node.name):
            callables.append(_function(module, node, source))
        elif isinstance(node, ast.ClassDef) and _is_public(node.name):
            callables.extend(_class(module, node, source))
    bounds, fences = _directives(module, tree, source)
    return Declarations(module, tuple(callables), bounds, fences)


def roles_for(decl: Declarations, path: tuple[str, ...]) -> dict[str, str]:
    target = _find(decl, path)
    roles = {param.name: param.sort for param in target.params}
    if target.kind != "class" and target.returns != "":
        roles[_result_role(roles)] = target.returns
    return roles


def _result_role(params: dict[str, str]) -> str:
    name = "result"
    while name in params:
        name += "_"
    return name


def read_brief(text: str, module: str, declarations_source: str) -> Brief:
    examples = cut_example_blocks(text)
    return Brief(text, cut_prose_spans(text, examples), read_declarations(module, declarations_source), examples,
                 declared_abstract(module, declarations_source))


# A class-level annotation declares a known abstract role (Phase 2M, unit 14; the lead's decision, 2026-12-08: a name in the declarations
# wins, as the person's authority). `values: dict[str, int]` is a map, `set[str]` a set, `list[int]` a sequence, a bare `int` a counter, any
# other sort of the language a scalar; an annotation outside them declares nothing.
_GENERIC_SORTS = {"dict": "map", "set": "set", "list": "sequence"}


def declared_abstract(module: str, source: str) -> tuple[AbstractValue, ...]:
    tree = ast.parse(source)
    found = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and _is_public(node.name):
            roles = tuple(role for item in node.body if isinstance(item, ast.AnnAssign) for role in [_declared_role(item)] if role is not None)
            if roles:
                found.append(AbstractValue(f"{module}.{node.name}.state", (module, node.name), roles, "known", Provenance("person", None)))
    return tuple(found)


def _declared_role(item: ast.AnnAssign) -> StateRole | None:
    if not isinstance(item.target, ast.Name) or not item.target.id.isidentifier():
        return None
    note = item.annotation
    try:
        if isinstance(note, ast.Subscript) and isinstance(note.value, ast.Name) and note.value.id in _GENERIC_SORTS:
            inner = note.slice.elts if isinstance(note.slice, ast.Tuple) else [note.slice]
            return StateRole(item.target.id, _GENERIC_SORTS[note.value.id], tuple(n.id for n in inner if isinstance(n, ast.Name)))
        if isinstance(note, ast.Name):
            return StateRole(item.target.id, "counter", ()) if note.id == "int" else StateRole(item.target.id, "scalar", (note.id,))
    except ValueError:
        return None
    return None


# Example blocks (2C unit 1). A block is a maximal run of non-blank lines that begins with a prompt line; it is masked, not removed.

_PROMPT = ">>>"
_CONTINUATION = "..."


def cut_example_blocks(text: str) -> tuple[ExampleBlock, ...]:
    blocks: list[ExampleBlock] = []
    open_lines: list[ExampleLine] = []
    open_start = 0
    for base, line in _lines(text):
        stripped = line.strip()
        if not stripped:
            if open_lines:
                blocks.append(_block(len(blocks) + 1, open_start, open_lines))
                open_lines = []
            continue
        kind = _example_kind(stripped, open_lines[-1].kind if open_lines else None)
        if kind is None:
            continue
        if not open_lines:
            open_start = base + _lead(line)
        open_lines.append(_example_line(kind, base, line))
    if open_lines:
        blocks.append(_block(len(blocks) + 1, open_start, open_lines))
    return tuple(blocks)


def cut_prose_spans(text: str, blocks: tuple[ExampleBlock, ...]) -> tuple[Span, ...]:
    if not blocks:
        return cut_spans(text)
    pieces: list[tuple[int, int]] = []
    cursor = 0
    for block in blocks:
        pieces.extend(_stretch_pieces(text, cursor, block.start))
        cursor = block.end
    pieces.extend(_stretch_pieces(text, cursor, len(text)))
    return tuple(Span(f"s{index}", start, end, text[start:end]) for index, (start, end) in enumerate(pieces, start=1))


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _block(number: int, start: int, lines: list[ExampleLine]) -> ExampleBlock:
    return ExampleBlock(f"x{number}", start, lines[-1].end, tuple(lines))


def _example_kind(stripped: str, previous: str | None) -> str | None:
    """The kind of a non-blank line; None is prose (no block is open and the line is not a prompt)."""
    if _marks(stripped, _PROMPT):
        return "prompt"
    if previous is None:
        return None
    if _marks(stripped, _CONTINUATION) and previous in ("prompt", "continuation"):
        return "continuation"
    return "expected"


def _marks(stripped: str, marker: str) -> bool:
    return stripped.startswith(marker) and (len(stripped) == len(marker) or stripped[len(marker)] == " ")


def _example_line(kind: str, base: int, line: str) -> ExampleLine:
    content = line.strip()
    start = base + _lead(line)
    if kind == "expected":
        return ExampleLine(kind, content, start, start + len(content))
    prefix = len(_PROMPT)  # ">>>" and "..." are both three characters
    body = content[prefix + 1:] if len(content) > prefix else ""
    text_start = start + prefix + 1 if len(content) > prefix else start + prefix
    return ExampleLine(kind, body, text_start, text_start + len(body))


def _lead(line: str) -> int:
    return len(line) - len(line.lstrip())


def _stretch_pieces(text: str, start: int, end: int) -> list[tuple[int, int]]:
    """The spans cut from text[start:end], as offsets into text."""
    return [(span.start + start, span.end + start) for span in cut_spans(text[start:end])]


_DIRECTIVE = re.compile(r"#\s*(bound|fence):\s*(\S*)\s*$")
Fence = tuple[tuple[str, ...], str, str]


def _directives(module: str, tree: ast.Module, source: str) -> tuple[tuple[AuthoredBound, ...], tuple[Fence, ...]]:
    """The `# bound: <class>` and `# fence: <family>` comments, each in a run of such comment lines directly above a declared
    def (decorators between the run and the def allowed; a bound and fences may stack). tokenize reads them, since ast drops
    comments. An unknown class or family, a comment not directly above a declared def, a second bound for one def, a
    bound on a method, or a repeated fence is a ValueError naming the line."""
    starts = _def_starts(module, tree)
    comments = _directive_comments(source)
    lines = {line for line, _kind, _value in comments}
    bounds: dict[tuple[str, ...], AuthoredBound] = {}
    fences: dict[tuple[tuple[str, ...], str], Fence] = {}
    for line, kind, value in comments:
        below = line + 1
        while below in lines:
            below += 1
        region = starts.get(below)
        if region is None:
            raise ValueError(f"declarations line {line}: a {kind} comment must be directly above a def")
        if kind == "bound":
            _add_bound(bounds, line, region, value)
        else:
            _add_fence(fences, line, region, value)
    return tuple(bounds.values()), tuple(fences.values())


def _add_bound(found: dict[tuple[str, ...], AuthoredBound], line: int, region: tuple[str, ...], growth: str) -> None:
    if growth not in GROWTH_CLASSES:
        raise ValueError(f"declarations line {line}: unknown growth class {growth!r}; one of {', '.join(GROWTH_CLASSES)}")
    if len(region) == 3:
        raise ValueError(f"declarations line {line}: a bound on a method cannot be measured yet: "
                         "the budget instrument needs a constructed receiver")
    if region in found:
        raise ValueError(f"declarations line {line}: a second bound for {'.'.join(region)}")
    found[region] = AuthoredBound(region, growth)


def _add_fence(found: dict[tuple[tuple[str, ...], str], Fence], line: int, region: tuple[str, ...], family: str) -> None:
    if family not in FENCE_FAMILIES:
        raise ValueError(f"declarations line {line}: unknown move family {family!r}; one of {', '.join(FENCE_FAMILIES)}")
    if (region, family) in found:
        raise ValueError(f"declarations line {line}: a second fence against {family} for {'.'.join(region)}")
    found[(region, family)] = (region, family, f"declarations line {line}: # fence: {family}")


def _directive_comments(source: str) -> list[tuple[int, str, str]]:
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError) as exc:
        raise ValueError(f"declarations do not tokenize: {exc}") from exc
    matches = [(token.start[0], _DIRECTIVE.fullmatch(token.string.strip())) for token in tokens if token.type == tokenize.COMMENT]
    return [(line, match.group(1), match.group(2)) for line, match in matches if match is not None]


def _def_starts(module: str, tree: ast.Module) -> dict[int, tuple[str, ...]]:
    """The line a declared def starts at (its first decorator, else the def) -> its region path."""
    found: dict[int, tuple[str, ...]] = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and _is_public(node.name):
            found[_start(node)] = (module, node.name)
        elif isinstance(node, ast.ClassDef) and _is_public(node.name):
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and _is_public(item.name):
                    found[_start(item)] = (module, node.name, item.name)
    return found


def _start(node: ast.FunctionDef) -> int:
    return min([node.lineno] + [decorator.lineno for decorator in node.decorator_list])


def _parse(source: str) -> ast.Module:
    try:
        return ast.parse(source)
    except SyntaxError as exc:
        raise ValueError(f"declarations do not parse: {exc.msg}") from exc


def _is_public(name: str) -> bool:
    return not name.startswith("_")


def _find(decl: Declarations, path: tuple[str, ...]) -> Callable:
    for candidate in decl.callables:
        if candidate.path == path:
            return candidate
    raise KeyError(path)


def _function(module: str, node: ast.FunctionDef, source: str) -> Callable:
    return Callable((module, node.name), "function", _params(node.args, drop_first=False),
                    _annotation_sort(node.returns), _header(source, node), _annotation_text(node.returns))


def _class(module: str, node: ast.ClassDef, source: str) -> list[Callable]:
    out = [_constructor(module, node, source)]
    for item in node.body:
        if isinstance(item, ast.FunctionDef) and _is_public(item.name):
            out.append(Callable((module, node.name, item.name), "method",
                                _params(item.args, drop_first=True), _annotation_sort(item.returns),
                                _header(source, item), _annotation_text(item.returns)))
    return out


def _constructor(module: str, node: ast.ClassDef, source: str) -> Callable:
    init = next((item for item in node.body if isinstance(item, ast.FunctionDef) and item.name == "__init__"), None)
    params = _params(init.args, drop_first=True) if init is not None else ()
    header = _header(source, init) if init is not None else None
    return Callable((module, node.name), "class", params, node.name, header)


def _header(source: str, node: ast.FunctionDef) -> str:
    """The def line(s) as written, from `def` (or `async def`) through the colon that ends the signature, then " ..."."""
    start = types.SimpleNamespace(lineno=node.lineno, col_offset=node.col_offset,
                                  end_lineno=node.body[0].lineno, end_col_offset=node.body[0].col_offset)
    segment = ast.get_source_segment(source, start) or ""  # type: ignore[arg-type]
    return segment[:_signature_end(segment)] + " ..."


def _signature_end(segment: str) -> int:
    """The offset just past the first colon outside brackets."""
    starts = [0]
    for line in segment.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    depth = 0
    for token in tokenize.generate_tokens(io.StringIO(segment).readline):
        if token.type != tokenize.OP:
            continue
        depth += token.string in "([{" and 1 or token.string in ")]}" and -1 or 0
        if token.string == ":" and depth == 0:
            return starts[token.end[0] - 1] + token.end[1]
    raise ValueError("no signature colon")


def _params(args: ast.arguments, drop_first: bool) -> tuple[Param, ...]:
    positional = list(args.posonlyargs) + list(args.args)
    defaulted = [False] * (len(positional) - len(args.defaults)) + [True] * len(args.defaults)
    kinds = [_positional_kind(index, len(args.posonlyargs)) for index in range(len(positional))]
    if drop_first:
        positional, defaulted, kinds = positional[1:], defaulted[1:], kinds[1:]
    params = [Param(arg.arg, _annotation_sort(arg.annotation), has, kind, _annotation_text(arg.annotation))
              for arg, has, kind in zip(positional, defaulted, kinds)]
    params += [Param(arg.arg, _annotation_sort(arg.annotation), default is not None, "keyword_only", _annotation_text(arg.annotation))
               for arg, default in zip(args.kwonlyargs, args.kw_defaults)]
    return tuple(params)


def _positional_kind(index: int, posonly_count: int) -> str:
    return "positional_only" if index < posonly_count else "positional_or_keyword"


def _annotation_text(node: ast.expr | None) -> str:
    return "" if node is None else ast.unparse(node)


def _annotation_sort(node: ast.expr | None) -> str:
    if node is None:
        return ""
    if isinstance(node, ast.Constant) and node.value is None:
        return "none"
    if isinstance(node, ast.Subscript):
        return _CONTAINER_SORTS.get(_name_of(node.value) or "", "")
    name = _name_of(node)
    if name is None:
        return ""
    if name in _SCALAR_SORTS:
        return name
    return _CONTAINER_SORTS.get(name, name)


def _name_of(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


# Spans.

def cut_spans(text: str) -> tuple[Span, ...]:
    raw: list[tuple[int, int]] = []
    for base, line in _lines(text):
        raw.extend(_line_pieces(line, base))
    kept: list[tuple[int, int]] = []
    for start, end in raw:
        stripped_start, stripped_end = _stripped(text, start, end)
        if stripped_start < stripped_end:
            kept.append((stripped_start, stripped_end))
    return tuple(Span(f"s{index}", start, end, text[start:end]) for index, (start, end) in enumerate(kept, start=1))


def _lines(text: str):
    offset = 0
    for line in text.split("\n"):
        yield offset, line
        offset += len(line) + 1


def _line_pieces(line: str, base: int) -> list[tuple[int, int]]:
    body_start = _bullet_end(line)
    pieces: list[tuple[int, int]] = []
    cut = body_start
    for match in _SENTENCE_END.finditer(line, body_start):
        pieces.append((base + cut, base + match.end()))
        cut = match.end()
    pieces.append((base + cut, base + len(line)))
    return pieces


def _bullet_end(line: str) -> int:
    match = _BULLET.match(line)
    return match.end() if match else 0


def _stripped(text: str, start: int, end: int) -> tuple[int, int]:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return start, end
