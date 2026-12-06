"""The writer call (docs/BUILD_SPEC.md, L7, the writer.py row; docs/SEMANTIC_COMPUTER.md, What the writer sees, and the
source table, Writer; rulings, 2026-12-01 prompts 270 and 258: the writer writes native Python).

Frozen interface (L7, unit 1):
    WriterReply(code, text, defs, missing, reply): code is one of codes.codes_of("writer"): replied, reply_incomplete or
        unavailable. text is the raw reply text. defs holds (slot path, the def's source text) for each slot found, dedented.
        missing holds the slot paths with no def in the reply. reply is the model_client.Reply that carried the call.
    write(request, slots, *, num_predict, timeout, chat=model_client.chat) -> WriterReply. One request, one reply: the
        request is the whole rendering of the move (the renderer owns every word), sent as one user message with no
        system message and think=False, after the one worked example (EXAMPLE: a user turn and an
        assistant turn). A reply whose code is not replied has defs () and every slot missing.

Lead's decisions (not rulings of Rohan's):
    - The Python is the contents of the ``` fenced blocks, joined by newlines, when the reply has any fence; else the
      whole reply. The info string after the opening fence (e.g. python) is dropped.
    - A reply that does not parse is replied with defs () and every slot missing, and keeps its raw text: the compiler
      judges syntax, not the writer.
    - A slot is found by a top-level def whose name is the slot's last path element. For a method slot (module, Class,
      method) a def of that name inside the top-level class Class is preferred over a top-level def of that name.
    - A reply cut by the allowance (reply_incomplete) whose closed fenced blocks parse and hold a def for some slot is taken for
      those slots, the rest missing, with code replied; it stays reply_incomplete only when no slot has a complete def.
    - A def's source includes its body and its signature and excludes its decorators (ast.get_source_segment).
    - Everything at top level outside the slot defs is kept in view, never dropped silently (Rohan, 2026-12-05: "anything that the
      small agent does should be checked"): WriterReply.outside holds each such statement as a python_compiler.Outside, in source
      order (an `import X` or `from X import Y` of a standard library module as kind "import", anything else as kind "code"), and
      the members of the class that holds a method slot that are not slot defs, with that class as owner. The compiler judges
      them (python_compiler.compile_slots). A slot with two defs in the reply takes the first, and WriterReply.duplicates names it.
"""

import ast
import dataclasses
import re
import textwrap
from dataclasses import dataclass
from typing import Callable

from uroboros import codes, model_client, python_compiler

SOURCE = "writer"
_FENCE = re.compile(r"```[^\n]*\n(.*?)```", re.DOTALL)
_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)
_Def = ast.FunctionDef | ast.AsyncFunctionDef


# One generic worked example, a prior user and assistant turn (the lead's decision, 2026-12-05): the user turn is in the real
# request format; the assistant turn is exactly one fenced def and nothing else. It is a function of no brief that is tested.
EXAMPLE: tuple[dict[str, str], dict[str, str]] = (
    {"role": "user", "content": (
        'Write the body of each function below so that every check under "Checks" holds.\n\n'
        "Functions to write:\n\n```python\ndef fee(weight: int) -> int: ...\n```\n\n"
        "Checks:\n\n```python\nresult = shipmod.fee(3)\nassert (result == 5)\n```\n\n"
        "```python\nresult = shipmod.fee(20)\nassert (result == 8)\n```")},
    {"role": "assistant", "content": "```python\ndef fee(weight: int) -> int:\n    if weight <= 10:\n        return 5\n    return 8\n```"},
)


@dataclass(frozen=True)
class WriterReply:
    code: str
    text: str
    defs: tuple[tuple[tuple[str, ...], str], ...]
    missing: tuple[tuple[str, ...], ...]
    reply: model_client.Reply
    duplicates: tuple[tuple[str, ...], ...] = ()
    outside: tuple[python_compiler.Outside, ...] = ()

    def __post_init__(self):
        if not codes.is_code(SOURCE, self.code):
            raise ValueError(f"unknown writer code: {self.code}")


def write(
    request: str,
    slots: tuple[python_compiler.Slot, ...],
    *,
    num_predict: int,
    timeout: float,
    chat: Callable[..., model_client.Reply] = model_client.chat,
) -> WriterReply:
    reply = chat(
        [*EXAMPLE, {"role": "user", "content": request}],
        num_predict=num_predict,
        timeout=timeout,
        think=False,
    )
    paths = tuple(slot.path for slot in slots)
    if reply.code == "reply_incomplete":
        return _cut(reply, slots)
    if reply.code != "replied":
        return WriterReply(reply.code, reply.text, (), paths, reply)
    return _extract(reply, slots)


def _cut(reply: model_client.Reply, slots: tuple[python_compiler.Slot, ...]) -> WriterReply:
    """A reply cut by the allowance: the closed fenced blocks that parse are taken for the slots they hold defs for, and the
    compiler judges them (the lead's decision, 2026-12-05). It stays reply_incomplete only when no slot has a complete def."""
    blocks = _FENCE.findall(reply.text)
    paths = tuple(slot.path for slot in slots)
    if blocks:
        taken = _extract(dataclasses.replace(reply, text="```python\n" + "\n".join(blocks) + "\n```"), slots)
        if taken.defs:
            return WriterReply("replied", reply.text, taken.defs, taken.missing, reply, taken.duplicates, taken.outside)
    return WriterReply(reply.code, reply.text, (), paths, reply)


def _extract(reply: model_client.Reply, slots: tuple[python_compiler.Slot, ...]) -> WriterReply:
    source = _python(reply.text)
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return WriterReply("replied", reply.text, (), tuple(slot.path for slot in slots), reply)
    found: list[tuple[tuple[str, ...], str]] = []
    missing: list[tuple[str, ...]] = []
    duplicates: list[tuple[str, ...]] = []
    taken: list[ast.AST] = []
    for slot in slots:
        nodes = _nodes(tree, slot.path)
        if not nodes:
            missing.append(slot.path)
            continue
        found.append((slot.path, _segment(source, nodes[0])))
        taken.extend(nodes)
        if len(nodes) > 1:
            duplicates.append(slot.path)
    return WriterReply("replied", reply.text, tuple(found), tuple(missing), reply, tuple(duplicates),
                       _outside(source, tree, {id(node) for node in taken}))


def _python(text: str) -> str:
    """The contents of the fenced blocks joined by newlines, or the whole text when there is no fence."""
    blocks = _FENCE.findall(text)
    return "\n".join(blocks) if blocks else text


def _nodes(tree: ast.Module, path: tuple[str, ...]) -> list[_Def]:
    """The defs of the slot: for a method slot the defs of that name in the top-level classes of its class, else (and for a function
    slot) the top-level defs of that name. More than one is a duplicate."""
    name = path[-1]
    if len(path) == 3:
        methods = [item for node in tree.body if isinstance(node, ast.ClassDef) and node.name == path[1]
                   for item in node.body if isinstance(item, _DEFS) and item.name == name]
        if methods:
            return methods
    return [node for node in tree.body if isinstance(node, _DEFS) and node.name == name]


def _outside(source: str, tree: ast.Module, taken: set[int]) -> tuple[python_compiler.Outside, ...]:
    """Each top-level statement that is not a slot def, in source order; the members of a class that holds a slot def, other than
    the slot defs, with the class as owner."""
    found: list[python_compiler.Outside] = []
    for stmt in tree.body:
        if id(stmt) in taken:
            continue
        holds = isinstance(stmt, ast.ClassDef) and any(id(member) in taken for member in stmt.body)
        if holds:
            assert isinstance(stmt, ast.ClassDef)
            found.extend(_outside_one(source, member, stmt.name) for member in stmt.body if id(member) not in taken)
        else:
            found.append(_outside_one(source, stmt, None))
    return tuple(found)


def _outside_one(source: str, stmt: ast.stmt, owner: str | None) -> python_compiler.Outside:
    text = _segment(source, stmt)
    if owner is None and python_compiler.stdlib_import(stmt):
        return python_compiler.Outside("import", ast.unparse(stmt), _bound(stmt), text, None)
    return python_compiler.Outside("code", _label(stmt), _bound(stmt), text, owner)


def _label(stmt: ast.stmt) -> str:
    if isinstance(stmt, (ast.Import, ast.ImportFrom)):
        return ast.unparse(stmt)
    if isinstance(stmt, ast.AsyncFunctionDef):
        return f"async def {stmt.name}"
    if isinstance(stmt, ast.FunctionDef):
        return f"def {stmt.name}"
    if isinstance(stmt, ast.ClassDef):
        return f"class {stmt.name}"
    if isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        return "assignment " + ", ".join(_bound(stmt))
    return "expression" if isinstance(stmt, ast.Expr) else type(stmt).__name__


def _bound(stmt: ast.stmt) -> tuple[str, ...]:
    """The names the statement binds at its own level."""
    if isinstance(stmt, (ast.Import, ast.ImportFrom)):
        return tuple((alias.asname or alias.name).split(".")[0] for alias in stmt.names if alias.name != "*")
    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return (stmt.name,)
    if isinstance(stmt, ast.Assign):
        targets = stmt.targets
    elif isinstance(stmt, (ast.AnnAssign, ast.AugAssign)):
        targets = [stmt.target]
    else:
        return ()
    return tuple(node.id for target in targets for node in ast.walk(target) if isinstance(node, ast.Name))


def _segment(source: str, node: ast.AST) -> str:
    """The def's source, padded so that a nested def dedents evenly (padded=True keeps the first line's indent)."""
    text = ast.get_source_segment(source, node, padded=True)
    if text is None:
        raise ValueError("a parsed def has no source segment")
    return textwrap.dedent(text)
