"""Seat a module's intent contract, fill typed AST cells, and render the checked Python.

The founder's design, 2026-10-06. A module is one JSON contract, complete and machine-readable:
- the imports at the top, and the global objects declared beside them; anything below refers back to those;
- then each class and each function, serially. A class is a grouping: its docstring guides a reader and builds
  nothing. An object sits at the level of a function, and records which functions use it.

The optional ``public_authority_pending`` receipt binds an unresolved authored public attachment to
the contract digest and survives fills, reissues and replay. It permits checking the obligations
already in the contract. Admission, taste and placement require resolved authority.

The contract author fixes the module's interfaces, dependencies, and observable obligations. Intent tests
encode both signs, including the required behavior and forbidden output changes, and coverage records name
the relevant Wesker operators. Docstrings carry intent that remains outside the tests. The author can fix
AST structure that follows from the design and leave named implementation slots for the local model.

``call_schema`` constrains the reply at decode time. An optional ``ast_template`` fixes a scaffold and declares
finite ``choices`` and typed ``holes`` for expressions, statements, or bodies. An untemplated function opens
its signature and body under the full AST grammar. The contract's ``syntax`` limits apply to the generated
subtrees. ``fill`` checks the same grammar before admitting a reply and the harness renders source itself.
References read the same filled cells throughout the module.

The local writer answers one bounded request. ``call_payload`` records the contract score, reply form,
measured budget or profile fallback, the profile's output headroom (``reply_allowance``: the original allowance, the
room its context limit leaves, the effective amount and what limited it), the transport deadline and the
context reservation. Detective over Wesker drives each verification
step after rendering. The resulting certificate or typed hand-back carries the evidence forward.

Stage 17 interface freeze: ``play(..., learning_memory=None, learning_budget=0)``
borrows a validated mutable learning ledger (or owns a fresh one), updates it only
from the learner's validated returned records, and persists it with questions and
checks. Before each open function it applies retained constraints and spends at
most the supplied 0..8 question budget. The resulting whole-reply exclusions join
repair exclusions; learned guidance stays visible in ``call_payload`` even beside
a rendered repair prompt and its truncation retry. After schema admission, each
candidate is observed against applicable retained points before accepting its
fill or running Detective. Only a checked contradiction yields
``learning:contradicts``; unresolved learning never substitutes for certification.

A model call is one function. It sees that function's subtree, everything below it and already written, and its
lineage, everything directly above it up to the file's imports and globals; never its siblings (``call_context``).
Calls run bottom-up, the SICP order: the atomic functions first, then the functions that combine them
(``call_order``). A call may add an import or a new global object to the file, write out the full definition of an
object below its function, and define helper functions inside the body it writes.

The file builds itself from the filled contract (``render_module``: the tree, then ``ast.unparse``). Writing is raw
generation: the intent tests run in Detective's process (``render_tests`` lays them out), never here. The moment the
file is written, Detective runs on it in the contract's typed order and the harness follows Detective's own record
(``daemon.drive``), always over both signs, since every contract carries both. Where Detective asks for a test, it
renders the test itself and the harness writes it (``write_asked_test``); where it stops for values, the judgment seat
answers (``daemon-judge``).

Three parts, in this one module:
- the translation format: everything up to the measures (pure: plain data in and out; every verdict a named code);
- the model and what is known about it (``MODELS``: data);
- the player (``play``), the only part that touches a model or a file: it takes inference and turns it into typing,
  then hands the written module to Detective.
  ``python -m uroboros.harness.contract check CONTRACT`` · ``request CONTRACT FUNCTION`` · ``play CONTRACT --out DIR``.

The contract, field by field (``FORMAT``)::

    {"format": "uroboros.contract/1", "path": "<the module's path>", "doc": "<the module docstring>",
     "imports": ["import math", ...],              # written by the contract's writer
     "added_imports": [<Import or ImportFrom>, ...], # cells: written by the model
     "objects": [<object>, ...],                    # the global objects
     "body": [<class or function>, ...],
     "test_imports": ["from x import f", ...],      # the intent tests' own imports
     "detective": ["regime", "audit"]}              # the typed order Detective runs in (the standard form): regime
                                                    # once for the folder, then audit on each function, and on from
                                                    # there by Detective's own flow

    class:    {"class": "<name>", "doc": "...", "bases": ["<expression>", ...], "members": [<function or object>, ...]}
    object:   {"object": "<name>", "doc": "...", "intent": "<the value as a Python expression>",
               "used_by": ["<function qualname>", ...], "value": null | <expr>,         # value: a cell, never a global's
               "added_by": "<function qualname>"}                                        # a global a call added
    function: {"function": "<name>",
               "doc": {"prose": "...", "operations": [{"category": "BOUNDARY", "what": "..."}, ...]},
               "intent_test": {"source": "<pytest source: its intent tests, both signs>",
                               "covers": [{"category": "...", "subject": "...", "operator": "...", "range": "..."},
                                          {"category": "OUTPUT", "subject": "...", "operator": "<an OUTPUT_OPERATORS key>",
                                           "range": "..."}]},                            # OUTPUT: what it must never do
               "objects": [<object>, ...], "functions": [<function>, ...],             # below it
               "signature": null | {"args": <arguments>, "returns": <expr> | null, "decorator_list": [<expr>, ...]},
               "code": null | [<stmt>, ...],                                             # signature, code: cells
               "ast_template": {"signature": <scaffold>, "code": <scaffold>,
                                "choices": {<slot>: {<label>: <value>}},
                                "holes": {<slot>: "expr" | "stmt" | "body"},
                                "syntax": {<family>: [<constructor or operator>, ...]}}}

A syntax-tree node is JSON: ``{"_type": "If", "test": {...}, "body": [...], "orelse": [...]}``; a product (``arguments``,
``arg``, ``keyword``, ``alias``, ``withitem``, ``comprehension``, ``match_case``) has no ``_type``; an operator or a
context is its name (``"Add"``, ``"Load"``); a constant is a JSON value, or ``{"ellipsis": true}``, ``{"bytes": "…"}``,
``{"complex": [re, im]}``.
"""

from __future__ import annotations

import argparse
import ast
import builtins
import copy
import hashlib
import importlib
import json
import keyword
import math
import re
import symtable
import time
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from . import budget, daemon, decisions, detective
from . import model as wire
from . import repair as repair_memory
from .cassette import find_cassette
from .run import invoke

FORMAT = "uroboros.contract/1"
PUBLIC_AUTHORITY_PENDING = "public_authority_pending"
# The typed order Detective runs in, written in this one place (the founder, 2026-10-06: «a standard form that gets
# written, with a typed order to run»): ``regime`` once for the folder, then ``audit`` on each function, whose clean
# record names ``converge`` in Detective's own record (FOUNDING_PROMPTS [21], [22]). ``seat_contract`` sets a contract's
# ``detective`` to it, and ``contract_verdict`` refuses any other value.
DETECTIVE_ORDER = ("regime", "audit")

# ── Python's abstract grammar (3.12, Parser/Python.asdl): every node, each field's kind and quantifier ─────────────────
#
# A field is (name, kind, quantifier). The quantifier is "" (one), "?" (optional), "*" (a list), "+" (a list of one or
# more: a suite Python's own syntax requires to hold a statement, which the abstract grammar writes as ``stmt*``) or
# "*?" (a list whose items may be None: a dict key for ``**`` unpacking, a keyword-only default that is absent). A kind
# is a sum, a product, an enumeration, or a builtin: "identifier", "dotted" (a module path, or "*"), "int", "string",
# "constant".

_FUNCTION = (
    ("name", "identifier", ""),
    ("args", "arguments", ""),
    ("body", "stmt", "+"),
    ("decorator_list", "expr", "*"),
    ("returns", "expr", "?"),
    ("type_comment", "string", "?"),
    ("type_params", "type_param", "*"),
)
_FOR = (("target", "expr", ""), ("iter", "expr", ""), ("body", "stmt", "+"), ("orelse", "stmt", "*"), ("type_comment", "string", "?"))
_WITH = (("items", "withitem", "*"), ("body", "stmt", "+"), ("type_comment", "string", "?"))
_TRY = (("body", "stmt", "+"), ("handlers", "excepthandler", "*"), ("orelse", "stmt", "*"), ("finalbody", "stmt", "*"))
_COMP = (("elt", "expr", ""), ("generators", "comprehension", "*"))

SUMS: dict = {
    "stmt": {
        "FunctionDef": _FUNCTION,
        "AsyncFunctionDef": _FUNCTION,
        "ClassDef": (
            ("name", "identifier", ""),
            ("bases", "expr", "*"),
            ("keywords", "keyword", "*"),
            ("body", "stmt", "+"),
            ("decorator_list", "expr", "*"),
            ("type_params", "type_param", "*"),
        ),
        "Return": (("value", "expr", "?"),),
        "Delete": (("targets", "expr", "*"),),
        "Assign": (("targets", "expr", "*"), ("value", "expr", ""), ("type_comment", "string", "?")),
        "TypeAlias": (("name", "expr", ""), ("type_params", "type_param", "*"), ("value", "expr", "")),
        "AugAssign": (("target", "expr", ""), ("op", "operator", ""), ("value", "expr", "")),
        "AnnAssign": (("target", "expr", ""), ("annotation", "expr", ""), ("value", "expr", "?"), ("simple", "int", "")),
        "For": _FOR,
        "AsyncFor": _FOR,
        "While": (("test", "expr", ""), ("body", "stmt", "+"), ("orelse", "stmt", "*")),
        "If": (("test", "expr", ""), ("body", "stmt", "+"), ("orelse", "stmt", "*")),
        "With": _WITH,
        "AsyncWith": _WITH,
        "Match": (("subject", "expr", ""), ("cases", "match_case", "*")),
        "Raise": (("exc", "expr", "?"), ("cause", "expr", "?")),
        "Try": _TRY,
        "TryStar": _TRY,
        "Assert": (("test", "expr", ""), ("msg", "expr", "?")),
        "Import": (("names", "alias", "*"),),
        "ImportFrom": (("module", "dotted", "?"), ("names", "alias", "*"), ("level", "int", "?")),
        "Global": (("names", "identifier", "*"),),
        "Nonlocal": (("names", "identifier", "*"),),
        "Expr": (("value", "expr", ""),),
        "Pass": (),
        "Break": (),
        "Continue": (),
    },
    "expr": {
        "BoolOp": (("op", "boolop", ""), ("values", "expr", "*")),
        "NamedExpr": (("target", "expr", ""), ("value", "expr", "")),
        "BinOp": (("left", "expr", ""), ("op", "operator", ""), ("right", "expr", "")),
        "UnaryOp": (("op", "unaryop", ""), ("operand", "expr", "")),
        "Lambda": (("args", "arguments", ""), ("body", "expr", "")),
        "IfExp": (("test", "expr", ""), ("body", "expr", ""), ("orelse", "expr", "")),
        "Dict": (("keys", "expr", "*?"), ("values", "expr", "*")),
        "Set": (("elts", "expr", "*"),),
        "ListComp": _COMP,
        "SetComp": _COMP,
        "DictComp": (("key", "expr", ""), ("value", "expr", ""), ("generators", "comprehension", "*")),
        "GeneratorExp": _COMP,
        "Await": (("value", "expr", ""),),
        "Yield": (("value", "expr", "?"),),
        "YieldFrom": (("value", "expr", ""),),
        "Compare": (("left", "expr", ""), ("ops", "cmpop", "*"), ("comparators", "expr", "*")),
        "Call": (("func", "expr", ""), ("args", "expr", "*"), ("keywords", "keyword", "*")),
        "FormattedValue": (("value", "expr", ""), ("conversion", "int", ""), ("format_spec", "expr", "?")),
        "JoinedStr": (("values", "expr", "*"),),
        "Constant": (("value", "constant", ""), ("kind", "string", "?")),
        "Attribute": (("value", "expr", ""), ("attr", "identifier", ""), ("ctx", "expr_context", "")),
        "Subscript": (("value", "expr", ""), ("slice", "expr", ""), ("ctx", "expr_context", "")),
        "Starred": (("value", "expr", ""), ("ctx", "expr_context", "")),
        "Name": (("id", "identifier", ""), ("ctx", "expr_context", "")),
        "List": (("elts", "expr", "*"), ("ctx", "expr_context", "")),
        "Tuple": (("elts", "expr", "*"), ("ctx", "expr_context", "")),
        "Slice": (("lower", "expr", "?"), ("upper", "expr", "?"), ("step", "expr", "?")),
    },
    "pattern": {
        "MatchValue": (("value", "expr", ""),),
        "MatchSingleton": (("value", "constant", ""),),
        "MatchSequence": (("patterns", "pattern", "*"),),
        "MatchMapping": (("keys", "expr", "*"), ("patterns", "pattern", "*"), ("rest", "identifier", "?")),
        "MatchClass": (("cls", "expr", ""), ("patterns", "pattern", "*"), ("kwd_attrs", "identifier", "*"), ("kwd_patterns", "pattern", "*")),
        "MatchStar": (("name", "identifier", "?"),),
        "MatchAs": (("pattern", "pattern", "?"), ("name", "identifier", "?")),
        "MatchOr": (("patterns", "pattern", "*"),),
    },
    "type_param": {
        "TypeVar": (("name", "identifier", ""), ("bound", "expr", "?")),
        "ParamSpec": (("name", "identifier", ""),),
        "TypeVarTuple": (("name", "identifier", ""),),
    },
    "excepthandler": {
        "ExceptHandler": (("type", "expr", "?"), ("name", "identifier", "?"), ("body", "stmt", "+")),
    },
}

PRODUCTS: dict = {
    "arguments": (
        ("posonlyargs", "arg", "*"),
        ("args", "arg", "*"),
        ("vararg", "arg", "?"),
        ("kwonlyargs", "arg", "*"),
        ("kw_defaults", "expr", "*?"),
        ("kwarg", "arg", "?"),
        ("defaults", "expr", "*"),
    ),
    "arg": (("arg", "identifier", ""), ("annotation", "expr", "?"), ("type_comment", "string", "?")),
    "keyword": (("arg", "identifier", "?"), ("value", "expr", "")),
    "alias": (("name", "dotted", ""), ("asname", "identifier", "?")),
    "withitem": (("context_expr", "expr", ""), ("optional_vars", "expr", "?")),
    "comprehension": (("target", "expr", ""), ("iter", "expr", ""), ("ifs", "expr", "*"), ("is_async", "int", "")),
    "match_case": (("pattern", "pattern", ""), ("guard", "expr", "?"), ("body", "stmt", "+")),
}

ENUMS: dict = {
    "expr_context": ("Load", "Store", "Del"),
    "boolop": ("And", "Or"),
    "operator": ("Add", "Sub", "Mult", "MatMult", "Div", "Mod", "Pow", "LShift", "RShift", "BitOr", "BitXor", "BitAnd", "FloorDiv"),
    "unaryop": ("Invert", "Not", "UAdd", "USub"),
    "cmpop": ("Eq", "NotEq", "Lt", "LtE", "Gt", "GtE", "Is", "IsNot", "In", "NotIn"),
}

# Wesker's mutation categories, and the nodes each category's mutator visits (Wesker/engine.py, MutationCategory and
# the _*Mutator classes, at 9e5023c). The docstring's operation categories and the coverage lines use these names; a
# category from elsewhere is allowed, and is not counted by ``operations``.
WESKER: dict = {
    "VALUE": ("Constant",),
    "BOUNDARY": ("Compare",),
    "SWAP": ("Call",),
    "STATE": ("Assign", "AnnAssign", "AugAssign", "Return", "Break", "Continue"),
    "TYPE": ("Call",),
    "EXCEPTION": ("Raise", "ExceptHandler"),
    "OUTPUT": ("FunctionDef", "Return"),
    "ARITHMETIC": ("BinOp", "UnaryOp", "AugAssign"),
    "LOGICAL": ("BoolOp", "UnaryOp"),
    "STMT": ("Expr", "Assign", "AugAssign", "AnnAssign"),
    "DATAFLOW": ("Name",),
}

# The negative specification's vocabulary: Wesker's OUTPUT category, the output operators μ⁻ of Detective's
# negative-specification paper (Detective's NEGATIVE_SPECIFICATION.md, Def. 11.8), each with the MUST-NOT it rules out,
# in the paper's words. A coverage line's OUTPUT entry names one: the negative half of the intent tests, «a positive
# and negative intent contract for what it should and should not do» (the founder, 2026-10-06). The paper's family is
# the design; Wesker builds, and Detective's two-sign run measures, nine of these keys as twelve sub-modes (traced
# 2026-10-06): none, const and id always (``return_none``, ``return_const``, ``return_identity``); neg, abs, NaN, empty
# and perm (``return_reorder``) where every observed return type admits them; yield as four sub-modes on a generator.
# A negative test naming any other key is checked by its own run alone. All 38 are allowed (the founder, 2026-10-06),
# and the 29 Detective does not yet measure are registered as improvements to it, by family (Detective #116–#123).
OUTPUT_OPERATORS: dict = {
    "none": "the output must exist",
    "const": "the output must depend on the input",
    "id": "the output must be a non-trivial transform of its input, not a passthrough",
    "zero-of": "the output is not trivially the type's zero",
    "type": "the output type is load-bearing",
    "stale": "the output is a pure function of this call, carrying no leaked state or accidental memoization",
    "not": "the boolean is load-bearing",
    "true": "the predicate must not be constantly true",
    "false": "the predicate must not be constantly false",
    "neg": "the sign is load-bearing",
    "abs": "the output may legitimately be negative",
    "±1": "the exact integer or boundary value",
    "±ε": "the exact real value",
    "scale": "the magnitude and units are load-bearing",
    "round": "the precision is load-bearing",
    "NaN": "the output must be a finite number",
    "inf": "the output must be a finite number",
    "0": "the output must be non-zero where that is an invariant",
    "empty": "the output is non-empty on non-empty input",
    "trunc": "the full content is load-bearing",
    "case": "the case is load-bearing",
    "ws": "the whitespace is load-bearing",
    "rev": "the character order is load-bearing",
    "perm": "the order is load-bearing",
    "drop": "the cardinality and every element are load-bearing",
    "dup": "the multiplicity is load-bearing",
    "singleton": "the cardinality is load-bearing",
    "ctype": "the container's mutability, order and uniqueness contract is load-bearing",
    "dict": "the key/value binding and each field's presence are load-bearing",
    "field": "each field is load-bearing",
    "class": "the exact class is load-bearing",
    "adj": "the exact position in the order is load-bearing",
    "clamp": "a range invariant",
    "sortbreak": "sortedness is load-bearing",
    "yield": "the yielded sequence is the output",
    "raise": "the raise-versus-return contract",
    "state-noop": "the side effect is the output",
    "state-extra": "no unintended side effects",
}

# The statements a body may not hold: an import belongs to the file's imports, written once at the top.
BODY_EXCLUDES = ("Import", "ImportFrom")

# The modules a call may add an import of (the founder, 2026-11-12: names and an import allowlist): the standard
# library's pure computation, none of which reaches the file system, the network, a process, or an object's attributes
# by name. Mixed-purpose modules expose named members below: operator.attrgetter, string.Formatter and
# typing.get_type_hints are outside that surface. The contract's own ``imports`` are its author's, and this list never judges
# them. It is a guard against direct reach and not a sandbox: Python code in Detective's process can still be written
# to escape it, so that process runs inside the operating system's sandbox (``detective.sandboxed``).
FILL_IMPORTS = frozenset({
    "array", "binascii", "bisect", "cmath", "collections", "colorsys", "copy",
    "decimal", "difflib", "fnmatch", "fractions", "functools", "graphlib", "heapq", "ipaddress",
    "itertools", "math", "numbers", "re", "statistics", "struct", "textwrap", "unicodedata",
})

# The writer may bind these names directly without opening the entire module's API.
FILL_IMPORT_MEMBERS = {
    "base64": frozenset({"b64encode", "b64decode", "urlsafe_b64encode", "urlsafe_b64decode"}),
    "csv": frozenset({"reader", "writer", "DictReader", "DictWriter"}),
    "datetime": frozenset({"timedelta"}),
    "enum": frozenset({"Enum", "IntEnum", "StrEnum", "auto", "unique"}),
    "hashlib": frozenset({"sha256", "blake2b"}),
    "io": frozenset({"StringIO", "BytesIO"}),
    "json": frozenset({"dumps", "loads", "JSONDecodeError"}),
    "operator": frozenset({"add", "and_", "eq", "floordiv", "ge", "gt", "index", "itemgetter", "le", "lt", "mod", "mul", "ne", "neg", "or_", "sub", "truediv", "xor"}),
    "string": frozenset({"ascii_letters", "ascii_lowercase", "ascii_uppercase", "digits", "hexdigits", "octdigits", "printable", "punctuation", "whitespace"}),
    "typing": frozenset({
        "Annotated", "Any", "Callable", "ClassVar", "Collection", "Dict", "Final", "FrozenSet",
        "Hashable", "Iterable", "Iterator", "List", "Literal", "Mapping", "MutableMapping", "Never",
        "NoReturn", "Optional", "Self", "Sequence", "Set", "Tuple", "Type", "Union", "cast",
    }),
    "urllib.parse": frozenset({"urlsplit", "parse_qs", "quote", "urlencode"}),
}

_IDENT = r"[A-Za-z_][A-Za-z0-9_]*"
_DOTTED = rf"\*|{_IDENT}(?:\.{_IDENT})*"
_FILL_MODULE = rf"(?:{'|'.join(sorted(FILL_IMPORTS))})(?:\.{_IDENT})*"
_DUNDER_TEXT = re.compile(r"__\w+__")


def grammar_verdict() -> str:
    """Does the grammar above match the running interpreter's syntax tree (pure)? ``ok`` or ``mismatch:<node>``."""
    tables = [ctors for ctors in SUMS.values()] + [PRODUCTS]
    for table in tables:
        for name, fields in table.items():
            if tuple(getattr(getattr(ast, name, None), "_fields", ("?",))) != tuple(f for f, _k, _q in fields):
                return f"mismatch:{name}"
    for name in (n for names in ENUMS.values() for n in names):
        if not isinstance(getattr(ast, name, None), type):
            return f"mismatch:{name}"
    return "ok"


# ── The grammar as a JSON schema: what the engine holds the model to while it generates ──────────────────────────────

_CONSTANT_SCHEMA = {
    "anyOf": [
        {"type": "string"},
        {"type": "integer"},
        {"type": "number"},
        {"type": "boolean"},
        {"type": "null"},
        {"type": "object", "properties": {"ellipsis": {"const": True}}, "required": ["ellipsis"], "additionalProperties": False},
        {"type": "object", "properties": {"bytes": {"type": "string"}}, "required": ["bytes"], "additionalProperties": False},
        {"type": "object", "properties": {"complex": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2}}, "required": ["complex"], "additionalProperties": False},
    ]
}


def _kind_schema(kind: str, exclude: tuple = (), prefix: str = "") -> dict:
    if kind in SUMS or kind in PRODUCTS or kind == "constant":
        return {"$ref": f"#/$defs/{prefix}{kind}"}
    if kind in ENUMS:
        return {"enum": [name for name in ENUMS[kind] if name not in exclude]}
    if kind == "identifier":
        return {"type": "string", "pattern": f"^{_IDENT}$"}
    if kind == "dotted":
        return {"type": "string", "pattern": f"^(?:{_DOTTED})$"}
    if kind == "int":
        return {"type": "integer"}
    return {"type": "string"}


def _quantified(one: dict, quantifier: str) -> dict:
    if quantifier == "*":
        return {"type": "array", "items": one}
    if quantifier == "+":
        return {"type": "array", "items": one, "minItems": 1}
    if quantifier == "*?":
        return {"type": "array", "items": {"anyOf": [one, {"type": "null"}]}}
    if quantifier == "?":
        return {"anyOf": [one, {"type": "null"}]}
    return one


def _field_schema(kind: str, quantifier: str, exclude: tuple = (), prefix: str = "") -> dict:
    return _quantified(_kind_schema(kind, exclude, prefix), quantifier)


def _node_schema(name: str, fields: tuple, tagged: bool, exclude: tuple = (), prefix: str = "") -> dict:
    properties: dict = {"_type": {"const": name}} if tagged else {}
    properties.update({f: _field_schema(k, q, exclude, prefix) for f, k, q in fields})
    required = (["_type"] if tagged else []) + [f for f, _k, q in fields if q in ("", "+")]
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


def grammar_defs(exclude: tuple = (), prefix: str = "") -> dict:
    """The full grammar as JSON-schema ``$defs`` (pure). Every constructor has a definition; a sum offers every
    constructor except those in ``exclude`` (``BODY_EXCLUDES`` keeps imports out of bodies). ``prefix`` names a copy of
    the grammar apart from another in one schema (``_scoped_defs``: one copy for each scope a template's holes stand in)."""
    defs: dict = {f"{prefix}constant": _CONSTANT_SCHEMA}
    for sum_name, ctors in SUMS.items():
        defs[prefix + sum_name] = {"anyOf": [{"$ref": f"#/$defs/{prefix}{n}"} for n in ctors if n not in exclude]}
        for name, fields in ctors.items():
            defs[prefix + name] = _node_schema(name, fields, tagged=True, exclude=exclude, prefix=prefix)
    for name, fields in PRODUCTS.items():
        defs[prefix + name] = _node_schema(name, fields, tagged=False, exclude=exclude, prefix=prefix)
    return defs


# ── Scope: the names a template's hole may write (docs/ARCHITECTURE.md, The build, item 9) ───────────────────────────
#
# The campaign's evidence (docs/CODING.md, 2026-11-12): the 4B called a module as a function (``re(...)``), read names
# nothing bound, and called the function it was writing. A templated hole is held to what is in scope where it stands,
# while the reply is generated (``call_schema``) and again at fill (``fill``), from the one table ``_hole_scopes``
# builds: the function's parameters; the locals its scaffold binds before the hole (assignments, loop targets,
# comprehension variables, an except clause's name); its own objects; the functions it combines; the module's objects
# and imports; and ``SCOPE_BUILTINS``. A call names a callable among them, so a module is never called; an attribute is
# one of ``SCOPE_ATTRIBUTES`` or a public name of an imported ``FILL_IMPORTS`` module or of one of its classes
# (``re.Match.group``); a name the hole binds itself (a comprehension's variable, a body's local) is one of
# ``FRESH_NAMES`` and is read only after it is bound; and a function never names itself. This replaces, for templated
# holes, the first stage's rule that names inside a body are left to Detective's first run. An untemplated call keeps
# that rule: it writes its own signature, so no scope exists before its reply does.

SCOPE_BUILTINS = frozenset({
    "abs", "all", "any", "bin", "bool", "chr", "dict", "divmod", "enumerate", "filter", "float", "frozenset", "hex", "int",
    "isinstance", "iter", "len", "list", "map", "max", "min", "next", "oct", "ord", "pow", "range", "repr", "reversed",
    "round", "set", "sorted", "str", "sum", "tuple", "zip",
    "ArithmeticError", "Exception", "IndexError", "KeyError", "LookupError", "OverflowError", "TypeError", "ValueError",
    "ZeroDivisionError",
})
# A text formatter reads an object's attributes by name from text (``'{0.__class__}'.format(x)``), so it is never one.
_TEXT_FORMATTERS = frozenset({"format", "format_map"})
SCOPE_ATTRIBUTES = frozenset(a for kind in (str, list, dict, set, tuple) for a in dir(kind) if not a.startswith("_")) - _TEXT_FORMATTERS
# The names a hole may bind for itself: a comprehension's variable, a lambda's parameter, a body hole's local.
FRESH_NAMES = frozenset({
    *"abcdefghijkmnpqrstuvwxyz",
    "acc", "ch", "char", "count", "current", "digit", "entry", "first", "found", "high", "index", "item", "key", "last",
    "left", "line", "low", "number", "pair", "part", "piece", "prev", "rest", "right", "seen", "token", "unit", "value",
    "word",
})
# The constructors through which a hole binds a name of its own (a body hole's statements, or an expression's scopes).
_BINDING_EXPRS = ("ListComp", "SetComp", "DictComp", "GeneratorExp", "NamedExpr", "Lambda")
_BINDING_STMTS = ("Assign", "AugAssign", "AnnAssign", "For", "AsyncFor", "With", "AsyncWith", "Try", "TryStar", "FunctionDef", "AsyncFunctionDef", "ClassDef", "Match")
# The identifier fields that bind a name rather than read one.
_BINDING_FIELDS = (
    ("arg", "arg"), ("ExceptHandler", "name"), ("MatchAs", "name"), ("MatchStar", "name"), ("MatchMapping", "rest"),
    ("FunctionDef", "name"), ("AsyncFunctionDef", "name"), ("ClassDef", "name"), ("Global", "names"), ("Nonlocal", "names"),
    ("TypeVar", "name"), ("ParamSpec", "name"), ("TypeVarTuple", "name"),
)


def _module_names(module: object) -> frozenset:
    """The public names of an imported ``FILL_IMPORTS`` module and the public attributes of its public classes, its
    text formatters left out; ``frozenset()`` for any other module (pure: the allowlist's modules compute and touch
    nothing outside the process, so importing one here is safe)."""
    if not isinstance(module, str) or module.split(".")[0] not in FILL_IMPORTS:
        return frozenset()
    try:
        found = importlib.import_module(module)
    except ImportError:
        return frozenset()
    names = {n for n in dir(found) if not n.startswith("_")}
    for name in sorted(names):
        value = getattr(found, name, None)
        if isinstance(value, type):
            names |= {a for a in dir(value) if not a.startswith("_")}
    return frozenset(names - _TEXT_FORMATTERS)


def _targets(node: object) -> list:
    """The names an assignment target binds: a name, or the names inside a tuple, list or starred target."""
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, ast.Tuple | ast.List):
        return [n for elt in node.elts for n in _targets(elt)]
    if isinstance(node, ast.Starred):
        return _targets(node.value)
    return []


def _arg_names(args: ast.arguments) -> set:
    return {a.arg for a in [*args.posonlyargs, *args.args, args.vararg, *args.kwonlyargs, args.kwarg] if a is not None}


def _pattern_names(pattern: ast.AST) -> set:
    return {n for p in ast.walk(pattern) for n in ((getattr(p, "name", None),) if isinstance(p, ast.MatchAs | ast.MatchStar) else (p.rest,) if isinstance(p, ast.MatchMapping) else ()) if n}


def _scope_walk(node: object, bound: set, visit: Callable) -> None:
    """Walk a syntax tree in the order Python runs it, calling ``visit(n, frozenset(bound))`` at each node ``n`` before
    its children, ``bound`` being the names bound before ``n`` runs. Names are bound as Python binds them: an
    assignment's targets after its value, a loop's target before its body, an except clause's name in its body, a
    comprehension's variables, a lambda's or a nested function's parameters in their own scope. ``bound`` grows with
    what the statements walked bind (textually earlier is bound: a name bound on an earlier branch counts)."""
    if isinstance(node, list):
        for item in node:
            _scope_walk(item, bound, visit)
        return
    if not isinstance(node, ast.AST):
        return
    visit(node, frozenset(bound))
    if isinstance(node, ast.Assign | ast.AnnAssign | ast.AugAssign):
        _scope_walk(node.value, bound, visit)
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        _scope_walk(targets, bound, visit)
        bound.update(n for t in targets for n in _targets(t))
    elif isinstance(node, ast.For | ast.AsyncFor):
        _scope_walk(node.iter, bound, visit)
        _scope_walk(node.target, bound, visit)
        bound.update(_targets(node.target))
        _scope_walk([*node.body, *node.orelse], bound, visit)
    elif isinstance(node, ast.With | ast.AsyncWith):
        for item in node.items:
            _scope_walk(item.context_expr, bound, visit)
            _scope_walk(item.optional_vars, bound, visit)
            bound.update(_targets(item.optional_vars))
        _scope_walk(node.body, bound, visit)
    elif isinstance(node, ast.ExceptHandler):
        _scope_walk(node.type, bound, visit)
        bound.update([node.name] if node.name else [])
        _scope_walk(node.body, bound, visit)
    elif isinstance(node, ast.NamedExpr):
        _scope_walk(node.value, bound, visit)
        _scope_walk(node.target, bound, visit)
        bound.update(_targets(node.target))
    elif isinstance(node, ast.ListComp | ast.SetComp | ast.GeneratorExp | ast.DictComp):
        inner = set(bound)
        for i, generator in enumerate(node.generators):
            _scope_walk(generator.iter, bound if i == 0 else inner, visit)
            _scope_walk(generator.target, inner, visit)
            inner.update(_targets(generator.target))
            _scope_walk(generator.ifs, inner, visit)
        _scope_walk([node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt], inner, visit)
    elif isinstance(node, ast.Lambda | ast.FunctionDef | ast.AsyncFunctionDef):
        _scope_walk(node.args, bound, visit)
        if not isinstance(node, ast.Lambda):
            _scope_walk([*node.decorator_list, node.returns], bound, visit)
            bound.add(node.name)
        _scope_walk(node.body, set(bound) | _arg_names(node.args), visit)
    elif isinstance(node, ast.ClassDef):
        _scope_walk([*node.bases, *node.keywords, *node.decorator_list], bound, visit)
        bound.add(node.name)
        _scope_walk(node.body, set(bound), visit)
    elif isinstance(node, ast.match_case):
        _scope_walk(node.pattern, bound, visit)
        bound.update(_pattern_names(node.pattern))
        _scope_walk([node.guard, *node.body], bound, visit)
    else:
        for child in ast.iter_child_nodes(node):
            _scope_walk(child, bound, visit)


def _scope_breach(scope: dict, tree: object) -> str:
    """The first name a hole's subtree writes outside its scope (``_hole_scopes``), in the order Python runs it, or
    ``""`` (pure): a name read before anything binds it; a name bound that the hole may not bind; a call of what is not
    a callable in scope (a call of anything but a name or an attribute is named by its constructor); an attribute
    outside the allowlist."""
    found: list = []

    def visit(node: ast.AST, bound: frozenset) -> None:
        if found:
            return
        if isinstance(node, ast.Name):
            allowed = bound if isinstance(node.ctx, ast.Load) else scope["write"]
            found.extend([] if node.id in allowed else [node.id])
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id not in scope["call"]:
                found.append(func.id)
            elif not isinstance(func, ast.Name | ast.Attribute):
                found.append(type(func).__name__)
        elif isinstance(node, ast.Attribute) and node.attr not in scope["attr"]:
            found.append(node.attr)
        for ctor, field in _BINDING_FIELDS:
            if type(node).__name__ == ctor:
                value = getattr(node, field, None)
                found.extend(n for n in (value if isinstance(value, list) else [value]) if isinstance(n, str) and n not in scope["write"])

    _scope_walk(tree, set(scope["read"]), visit)
    return found[0] if found else ""


def _reachable(defs: dict, root: str) -> dict:
    """The definitions ``root`` reaches through ``$ref``, the rest left out (pure)."""
    seen, stack = set(), [root]
    while stack:
        name = stack.pop()
        if name in seen or name not in defs:
            continue
        seen.add(name)
        stack.extend(re.findall(r'"#/\$defs/([^"]+)"', json.dumps(defs[name])))
    return {name: value for name, value in defs.items() if name in seen}


def _scoped_defs(scope: dict, exclude: tuple, root: str, prefix: str) -> dict:
    """The grammar a hole of one scope is generated under (pure): ``grammar_defs`` under ``prefix``, a name read held to
    ``scope["read"]`` (with ``FRESH_NAMES`` where the hole can bind one) and a name bound to ``scope["write"]``, a call's
    function to a callable name or an attribute, an attribute to ``scope["attr"]``, and only what ``root`` reaches."""
    defs = grammar_defs(exclude, prefix)
    contexts = [c for c in ENUMS["expr_context"] if c not in exclude]

    def name(ids: frozenset, ctx: list) -> dict:
        properties = {"_type": {"const": "Name"}, "id": {"enum": sorted(ids)}, "ctx": {"enum": ctx}}
        return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}

    read = scope["read"] | (FRESH_NAMES if scope["binds"] else frozenset())
    stores = [c for c in contexts if c != "Load"]
    branches = ([name(read, ["Load"])] if "Load" in contexts else []) + ([name(scope["write"], stores)] if stores else [])
    defs[f"{prefix}Name"] = branches[0] if len(branches) == 1 else {"anyOf": branches}
    defs[f"{prefix}Attribute"]["properties"]["attr"] = {"enum": sorted(scope["attr"])}
    callee = [name(scope["call"], ["Load"])] + ([{"$ref": f"#/$defs/{prefix}Attribute"}] if "Attribute" not in exclude else [])
    defs[f"{prefix}Call"]["properties"]["func"] = {"anyOf": callee}
    fields = {**{n: f for ctors in SUMS.values() for n, f in ctors.items()}, **PRODUCTS}
    for ctor, field in _BINDING_FIELDS:
        quantifier = next(q for f, _k, q in fields[ctor] if f == field)
        defs[prefix + ctor]["properties"][field] = _quantified({"enum": sorted(scope["write"])}, quantifier)
    if scope.get("sequences") and "Subscript" not in exclude and "Tuple" not in exclude:
        defs.update(_indexed(defs, sorted(scope["sequences"]), prefix))
    return _reachable(defs, prefix + root)


# ── Result kinds: what a hole's root may be (docs/ARCHITECTURE.md, The build, item 9) ──────────────────────────────────
#
# The second stage's live runs (2026-11-12): the 4B filled scan_merge's ``joins`` with ``merged[-1,] + start``, an
# addition where a condition belongs, and ``extended`` with ``(merged[-1,], end)``, a tuple as a list's index; and
# isbn_digit's ``is_digit`` with ``str('0123456789X')``. A template's ``results`` give an expression hole its result
# kind (an archetype's come from its catalogue entry), and the hole is held to that kind while the reply is generated
# (``call_schema``) and again at fill (``bad_reply:result_type:<hole>``), from the one table ``_hole_scopes`` builds.
# ``value`` holds nothing, and is the kind of a hole ``results`` does not name. For each other kind, ``RESULT_KINDS``
# names the constructors its root may be, each mapped to None (any of it), to the operators it may use, or to the JSON
# type of its constant. A condition's operands are conditions too (``_TYPED_OPERANDS``: each value of an ``and`` or an
# ``or``, the operand of a ``not``), so a truthiness idiom is written out (``len(x) > 0``) and arithmetic cannot hide
# under an ``and``. A call is held by what its callee is known to return (``_RETURNS``): a builtin, or a method of str,
# list, dict, set or tuple, known to return another kind is refused, and a callee whose result is unknown (a function
# the hole may call, a module's member) is admitted. Apart from any kind, a list or tuple local of the scaffold is never
# indexed by a tuple: a hole can write ``merged[-1]``, never ``merged[-1,]``.

RESULT_KINDS: dict = {
    "value": None,
    "condition": {"Compare": None, "BoolOp": None, "UnaryOp": ("Not",), "Name": None, "Constant": "boolean", "Call": None},
    "int": {
        "BinOp": ("Add", "Sub", "Mult", "FloorDiv", "Mod", "Pow", "LShift", "RShift", "BitOr", "BitXor", "BitAnd"),
        "UnaryOp": ("USub", "UAdd", "Invert"),
        "Name": None,
        "Constant": "integer",
        "Subscript": None,
        "IfExp": None,
        "Call": None,
    },
    "str": {"BinOp": ("Add", "Mod", "Mult"), "Name": None, "Constant": "string", "Subscript": None, "IfExp": None, "JoinedStr": None, "Call": None},
}
# The kinds a template's ``results`` may give a hole: every kind that holds something.
TYPED_RESULTS = tuple(kind for kind, roots in RESULT_KINDS.items() if roots is not None)
# The fields whose values are themselves of the kind: a condition's operands.
_TYPED_OPERANDS = {"condition": {"BoolOp": "values", "UnaryOp": "operand"}}
# The least each list field of a typed root holds, as Python's compiler requires (``Compare with no comparators``):
# measured live (2026-11-12), the 4B wrote isbn's ``divisible`` as a comparison with none, its arithmetic left alone.
_LEAST = {"Compare": {"ops": 1, "comparators": 1}, "BoolOp": {"values": 2}}
# What a builtin (``SCOPE_BUILTINS``, called by name) or a container method (``SCOPE_ATTRIBUTES``, called as an
# attribute) returns, by name; a method name shared by several containers returns the same kind on each.
_RETURNS: dict = {
    "truth": frozenset({
        "all", "any", "bool", "isinstance",
        "endswith", "isalnum", "isalpha", "isascii", "isdecimal", "isdigit", "isdisjoint", "isidentifier", "islower",
        "isnumeric", "isprintable", "isspace", "issubset", "issuperset", "istitle", "isupper", "startswith",
    }),
    "int": frozenset({"int", "len", "ord", "count", "find", "index", "rfind", "rindex"}),
    "number": frozenset({"abs", "pow", "round", "sum"}),
    "str": frozenset({
        "bin", "chr", "hex", "oct", "repr", "str",
        "capitalize", "casefold", "center", "expandtabs", "join", "ljust", "lower", "lstrip", "removeprefix",
        "removesuffix", "replace", "rjust", "rstrip", "strip", "swapcase", "title", "translate", "upper", "zfill",
    }),
    "any": frozenset({"max", "min", "next", "copy", "get", "pop", "setdefault"}),
    "other": frozenset({
        "dict", "divmod", "enumerate", "filter", "float", "frozenset", "iter", "list", "map", "range", "reversed", "set",
        "sorted", "tuple", "zip", "ArithmeticError", "Exception", "IndexError", "KeyError", "LookupError", "OverflowError",
        "TypeError", "ValueError", "ZeroDivisionError",
        "encode", "maketrans", "partition", "rpartition", "rsplit", "split", "splitlines", "append", "clear", "extend",
        "insert", "remove", "reverse", "sort", "fromkeys", "items", "keys", "popitem", "update", "values", "add",
        "difference", "difference_update", "discard", "intersection", "intersection_update", "symmetric_difference",
        "symmetric_difference_update", "union",
    }),
}
# The returns each kind's root admits from a known callee.
_ADMITS = {"condition": ("truth",), "int": ("int", "number", "any"), "str": ("str", "any")}
_CONSTANT_TYPES = {"boolean": bool, "integer": int, "string": str}
# What binds a scaffold's local as a list or a tuple: a display, a comprehension, or a call of one of these.
_SEQUENCE_CALLS = frozenset({"list", "sorted", "tuple"})
_SEQUENCE_METHODS = frozenset({"groups", "partition", "rpartition", "rsplit", "split", "splitlines"})


def _callee_admits(kind: str, name: object, method: bool) -> bool:
    """Whether a call of ``name`` can give a result of ``kind`` (pure): a builtin (``method`` False) or a container
    method (``method`` True) is admitted only where ``_RETURNS`` says it returns what the kind admits (``_ADMITS``); any
    other callee's result is unknown, and admitted."""
    known = SCOPE_ATTRIBUTES if method else SCOPE_BUILTINS
    if name not in known:
        return True
    returns = next((what for what, names in _RETURNS.items() if name in names), None)
    return returns is None or returns in _ADMITS.get(kind, tuple(_RETURNS))


def _rootable(kind: str, syntax: dict) -> bool:
    """Whether some root of ``kind`` can be written under a template's ``syntax`` (pure): one of its constructors is
    allowed, and for an operation one of its operators. ``value`` always can."""
    roots = RESULT_KINDS.get(kind)
    if roots is None:
        return True
    ops = {"UnaryOp": syntax.get("unaryop", ENUMS["unaryop"]), "BinOp": syntax.get("operator", ENUMS["operator"])}
    return any(ctor in syntax.get("expr", SUMS["expr"]) and (ctor not in ops or set(held) & set(ops[ctor])) for ctor, held in roots.items())


def _root_admits(kind: str, node: object) -> bool:
    """Whether a hole's root, as the reply's JSON gives it, can be a result of ``kind`` (pure; ``RESULT_KINDS``): its
    constructor is one the kind admits; a unary or binary operation uses one of the kind's operators; a constant's value
    is of the kind's JSON type (a boolean is not an integer); a call's callee is admitted (``_callee_admits``); a
    comparison compares and a boolean operation joins at least two (``_LEAST``); and each operand the kind types
    (``_TYPED_OPERANDS``) is itself admitted. A ``value``, or a kind the table does not name, admits any root; a callee
    neither a name nor an attribute is the scope check's to refuse."""
    roots = RESULT_KINDS.get(kind)
    if roots is None:
        return True
    ctor = node.get("_type") if isinstance(node, dict) else None
    if ctor not in roots:
        return False
    held = roots[ctor]
    if any(not isinstance(node.get(f), list) or len(node[f]) < least for f, least in _LEAST.get(ctor, {}).items()):
        return False
    field = _TYPED_OPERANDS.get(kind, {}).get(ctor)
    if field is not None:
        operands = node.get(field)
        if not all(_root_admits(kind, operand) for operand in (operands if isinstance(operands, list) else [operands])):
            return False
    if ctor in ("UnaryOp", "BinOp"):
        return node.get("op") in held
    if ctor == "Constant":
        value = node.get("value")
        return isinstance(value, _CONSTANT_TYPES[held]) and (held == "boolean" or not isinstance(value, bool))
    if ctor == "Call":
        func = node.get("func") if isinstance(node.get("func"), dict) else {}
        if func.get("_type") == "Name":
            return _callee_admits(kind, func.get("id"), method=False)
        if func.get("_type") == "Attribute":
            return _callee_admits(kind, func.get("attr"), method=True)
    return True


def _tuple_index(node: object, sequences: frozenset) -> bool:
    """Whether a reply's JSON indexes one of ``sequences`` (the list and tuple locals its scaffold binds) by a tuple
    anywhere inside it: ``merged[-1,]``, which a list or a tuple refuses with TypeError (pure)."""
    if isinstance(node, list):
        return any(_tuple_index(item, sequences) for item in node)
    if not isinstance(node, dict):
        return False
    value, index = node.get("value"), node.get("slice")
    if (
        node.get("_type") == "Subscript"
        and isinstance(value, dict) and value.get("_type") == "Name" and value.get("id") in sequences
        and isinstance(index, dict) and index.get("_type") == "Tuple"
    ):
        return True
    return any(_tuple_index(child, sequences) for child in node.values())


def _result_breach(kind: str, sequences: frozenset, reply: object) -> bool:
    """Whether one hole's reply, as JSON, breaks its result type (pure; ``fill``'s check of the table ``call_schema``
    holds while generating): its root is not one ``kind`` admits (``_root_admits``), or it indexes a list or tuple local
    of its scaffold by a tuple (``_tuple_index``). A statement or body hole is a ``value``: only the index is held."""
    return not _root_admits(kind, reply) or _tuple_index(reply, sequences)


def _sequence_value(value: ast.AST) -> bool:
    """Whether an assigned value is a list or a tuple: a display, a list comprehension, or a call of ``list``,
    ``sorted``, ``tuple`` or a method that returns one (``match.groups()``, ``text.split()``)."""
    if isinstance(value, ast.List | ast.Tuple | ast.ListComp):
        return True
    func = value.func if isinstance(value, ast.Call) else None
    return (isinstance(func, ast.Name) and func.id in _SEQUENCE_CALLS) or (isinstance(func, ast.Attribute) and func.attr in _SEQUENCE_METHODS)


def _sequence_locals(code: list, args: object) -> frozenset:
    """The locals a scaffold binds only as a list or a tuple (pure): every binding of the name is an assignment of it
    alone (``_sequence_value``). A parameter, or a name bound any other way anywhere in the scaffold (a loop's target,
    an unpacking, an augmented assignment, an except clause), is not one."""
    tree = ast.Module(body=list(code or []), type_ignores=[])
    sequenced = {id(target) for node in ast.walk(tree) if isinstance(node, ast.Assign) and _sequence_value(node.value) for target in node.targets if isinstance(target, ast.Name)}
    found, other = set(), set(_arg_names(args)) if isinstance(args, ast.arguments) else set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            (found if id(node) in sequenced else other).add(node.id)
        for ctor, field in _BINDING_FIELDS:
            value = getattr(node, field, None) if type(node).__name__ == ctor else None
            other.update(n for n in (value if isinstance(value, list) else [value]) if isinstance(n, str))
    return frozenset(found - other)


def _indexed(defs: dict, sequences: list, prefix: str) -> dict:
    """The scoped grammar's ``Subscript`` remade so a list or tuple local of the scaffold (``sequences``) is never
    indexed by a tuple (pure; ``_tuple_index`` at fill): one branch for a subscript of such a name, its index any
    expression but a ``Tuple``, and one for a subscript of any other expression. ``{}`` when the grammar reads no name."""
    ctors = [option["$ref"] for option in defs[f"{prefix}expr"]["anyOf"]]
    subscript, name = defs[f"{prefix}Subscript"], defs[f"{prefix}Name"]
    names = name.get("anyOf", [name])
    load = next((n for n in names if "Load" in n["properties"]["ctx"]["enum"]), None)
    if load is None:
        return {}
    sequence = {**load, "properties": {**load["properties"], "id": {"enum": sequences}, "ctx": {"enum": ["Load"]}}}
    others = [{**n, "properties": {**n["properties"], "id": {"enum": [i for i in n["properties"]["id"]["enum"] if i not in sequences]}}} for n in names]
    return {
        f"{prefix}Subscript": {"anyOf": [
            {**subscript, "properties": {**subscript["properties"], "value": sequence, "slice": {"$ref": f"#/$defs/{prefix}_index"}}},
            {**subscript, "properties": {**subscript["properties"], "value": {"$ref": f"#/$defs/{prefix}_indexed"}}},
        ]},
        f"{prefix}_index": {"anyOf": [{"$ref": ref} for ref in ctors if ref != f"#/$defs/{prefix}Tuple"]},
        f"{prefix}_indexed": {"anyOf": [{"$ref": ref} for ref in ctors if ref != f"#/$defs/{prefix}Name"] + [n for n in others if n["properties"]["id"]["enum"]]},
    }


def _callee_schema(kind: str, func: dict, defs: dict) -> dict | None:
    """A scoped call's function (``_scoped_defs``) narrowed to the callees whose result ``kind`` admits
    (``_callee_admits``), or None when none is left (pure)."""
    options = []
    for option in func["anyOf"]:
        if "$ref" in option:
            attribute = defs[option["$ref"].removeprefix("#/$defs/")]
            attrs = [a for a in attribute["properties"]["attr"]["enum"] if _callee_admits(kind, a, method=True)]
            options += [{**attribute, "properties": {**attribute["properties"], "attr": {"enum": attrs}}}] if attrs else []
        else:
            ids = [n for n in option["properties"]["id"]["enum"] if _callee_admits(kind, n, method=False)]
            options += [{**option, "properties": {**option["properties"], "id": {"enum": ids}}}] if ids else []
    return {"anyOf": options} if options else None


def _result_def(kind: str, prefix: str) -> str:
    """The name of the schema definition a typed hole's root is generated under, in the grammar copy ``prefix``."""
    return f"{prefix}result_{kind}"


def _result_root(kind: str, defs: dict, prefix: str) -> dict:
    """The schema of a typed hole's root (pure; ``_root_admits`` while generating), to stand as ``_result_def(kind,
    prefix)``: each ``RESULT_KINDS`` constructor of the kind that the scoped grammar ``defs`` holds under ``prefix``,
    narrowed as ``_root_admits`` narrows it, each list ``_LEAST`` names held to its least length, and each operand the
    kind types (``_TYPED_OPERANDS``) referring back to that definition. A ``value`` is any expression."""
    roots = RESULT_KINDS.get(kind)
    if roots is None:
        return {"$ref": f"#/$defs/{prefix}expr"}
    branches: list = []
    for ctor, held in roots.items():
        base = defs.get(prefix + ctor)
        if base is None:
            continue
        properties = base.get("properties", {})
        field = _TYPED_OPERANDS.get(kind, {}).get(ctor)
        if field is not None:
            typed = {"$ref": f"#/$defs/{_result_def(kind, prefix)}"}
            properties = {**properties, field: _quantified(typed, next(q for f, _k, q in SUMS["expr"][ctor] if f == field))}
        properties = {**properties, **{f: {**properties[f], "minItems": least} for f, least in _LEAST.get(ctor, {}).items()}}
        required = [*base.get("required", []), *(f for f in _LEAST.get(ctor, {}) if f not in base.get("required", []))]
        base = {**base, "properties": properties, "required": required} if "properties" in base else base
        if ctor in ("UnaryOp", "BinOp"):
            ops = [op for op in properties["op"]["enum"] if op in held]
            branches += [{**base, "properties": {**properties, "op": {"enum": ops}}}] if ops else []
        elif ctor == "Constant":
            branches.append({**base, "properties": {**properties, "value": {"type": held}}})
        elif ctor == "Call":
            func = _callee_schema(kind, properties["func"], defs)
            branches += [{**base, "properties": {**properties, "func": func}}] if func else []
        elif field is not None or ctor in _LEAST:
            branches.append(base)
        else:
            branches.append({"$ref": f"#/$defs/{prefix}{ctor}"})
    return {"anyOf": branches}


# ── JSON to syntax tree ──────────────────────────────────────────────────────────────────────────────────────────────


class _Bad(Exception):
    """A JSON value that is not the grammar's, at a path."""


def _constant(value: object, path: str) -> object:
    if value is None or isinstance(value, str | bool | int | float):
        return value
    if isinstance(value, dict):
        if set(value) == {"ellipsis"} and value["ellipsis"] is True:
            return ...
        if set(value) == {"bytes"} and isinstance(value["bytes"], str):
            try:
                return value["bytes"].encode("latin-1")
            except UnicodeEncodeError:
                raise _Bad(path) from None
        pair = value.get("complex") if set(value) == {"complex"} else None
        if isinstance(pair, list) and len(pair) == 2 and all(isinstance(x, int | float) and not isinstance(x, bool) for x in pair):
            return complex(pair[0], pair[1])
    raise _Bad(path)


def _make(name: str, fields: tuple, value: dict, path: str, exclude: tuple) -> ast.AST:
    unknown = sorted(set(value) - {f for f, _k, _q in fields} - {"_type"})
    if unknown:
        raise _Bad(f"{path}.{unknown[0]}")
    kwargs: dict = {}
    for field, kind, quantifier in fields:
        if field in value:
            kwargs[field] = _build(value[field], kind, quantifier, f"{path}.{field}", exclude)
        elif quantifier in ("", "+"):
            raise _Bad(f"{path}.{field}")
        else:
            kwargs[field] = [] if quantifier in ("*", "*?") else None
    return getattr(ast, name)(**kwargs)


def _build(value: object, kind: str, quantifier: str, path: str, exclude: tuple) -> object:
    if quantifier in ("*", "*?", "+"):
        if not isinstance(value, list) or (quantifier == "+" and not value):
            raise _Bad(path)
        return [None if (quantifier == "*?" and v is None) else _build(v, kind, "", f"{path}[{i}]", exclude) for i, v in enumerate(value)]
    if quantifier == "?" and value is None:
        return None
    if kind in SUMS:
        if not isinstance(value, dict):
            raise _Bad(path)
        name = value.get("_type")
        if not isinstance(name, str) or name not in SUMS[kind] or name in exclude:
            raise _Bad(path)
        return _make(name, SUMS[kind][name], value, path, exclude)
    if kind in PRODUCTS:
        if not isinstance(value, dict) or "_type" in value:
            raise _Bad(path)
        return _make(kind, PRODUCTS[kind], value, path, exclude)
    if kind in ENUMS:
        if value not in ENUMS[kind] or value in exclude:
            raise _Bad(path)
        return getattr(ast, str(value))()
    if kind in ("identifier", "dotted"):
        if not isinstance(value, str) or not re.fullmatch(_IDENT if kind == "identifier" else _DOTTED, value):
            raise _Bad(path)
        if any(keyword.iskeyword(part) for part in value.split(".")):
            raise _Bad(path)
        return value
    if kind == "int":
        if not isinstance(value, int) or isinstance(value, bool):
            raise _Bad(path)
        return value
    if kind == "string":
        if not isinstance(value, str):
            raise _Bad(path)
        return value
    if kind == "constant":
        return _constant(value, path)
    raise _Bad(path)


def ast_from_json(value: object, kind: str, quantifier: str = "", exclude: tuple = ()) -> tuple:
    """A JSON value as a syntax-tree node (or a list of them) of ``kind`` (pure). Returns ``("ok", node)`` or
    ``("bad:<path>", None)``, the path naming the first field that is not the grammar's. ``exclude`` names statements
    that may not appear (``BODY_EXCLUDES``)."""
    try:
        return "ok", _build(value, kind, quantifier, "$", exclude)
    except _Bad as exc:
        return f"bad:{exc}", None


def _constant_json(value: object, path: str) -> object:
    """A constant as the format writes it, the inverse of ``_constant``."""
    if value is None or isinstance(value, str | bool | int | float):
        return value
    if value is ...:
        return {"ellipsis": True}
    if isinstance(value, bytes):
        return {"bytes": value.decode("latin-1")}
    if isinstance(value, complex):
        return {"complex": [value.real, value.imag]}
    raise _Bad(path)


def _json(node: object, path: str) -> object:
    if isinstance(node, list):
        return [_json(n, f"{path}[{i}]") for i, n in enumerate(node)]
    if isinstance(node, tuple(getattr(ast, name) for name in ENUMS)):
        return type(node).__name__
    if not isinstance(node, ast.AST):
        return node
    name = type(node).__name__
    fields = PRODUCTS.get(name) or next((nodes[name] for nodes in SUMS.values() if name in nodes), None)
    if fields is None:
        raise _Bad(path)
    out: dict = {} if name in PRODUCTS else {"_type": name}
    for field, kind, quantifier in fields:
        value = getattr(node, field, None)
        if kind == "constant":
            out[field] = _constant_json(value, f"{path}.{field}")
        elif not ((quantifier == "?" and value is None) or (quantifier in ("*", "*?") and value == [])):
            out[field] = _json(value, f"{path}.{field}")
    return out


def json_from_ast(node: object) -> tuple:
    """A syntax-tree node (or a list of them) as the contract's JSON (pure): the inverse of ``ast_from_json``, so a
    node the grammar holds comes back as it went. Each field is the grammar's own, left out where its value is the one
    an absent field takes; an operator or a context is its name; a constant is a JSON value, or ``{"ellipsis": true}``,
    ``{"bytes": "…"}``, ``{"complex": [re, im]}``. Returns ``("ok", value)`` or ``("bad:<path>", None)``, the path
    naming the first node or constant the grammar does not hold."""
    try:
        return "ok", _json(node, "$")
    except _Bad as exc:
        return f"bad:{exc}", None


# ── The contract as a tree of elements ───────────────────────────────────────────────────────────────────────────────


def _kind(node: object) -> str:
    if isinstance(node, dict):
        for kind in ("class", "function", "object"):
            if isinstance(node.get(kind), str):
                return kind
    return ""


def _members(node: dict, kind: str) -> list:
    """An element's own elements, in order: a module's objects then body, a class's members, a function's objects
    then functions."""
    if kind == "module":
        return list(node.get("objects") or []) + list(node.get("body") or [])
    if kind == "class":
        return list(node.get("members") or [])
    if kind == "function":
        return list(node.get("objects") or []) + list(node.get("functions") or [])
    return []


def elements(contract: dict) -> list:
    """Every element of the contract as ``(qualname, kind, node, lineage)``, parents before children, in the
    contract's serial order (pure). ``lineage`` is the tuple of the ancestors' qualnames, outermost first."""
    out: list = []

    def visit(node: dict, kind: str, prefix: str, lineage: tuple) -> None:
        for child in _members(node, kind):
            child_kind = _kind(child)
            if not child_kind:
                continue
            qualname = prefix + child[child_kind]
            out.append((qualname, child_kind, child, lineage))
            visit(child, child_kind, qualname + ".", lineage + (qualname,))

    if isinstance(contract, dict):
        visit(contract, "module", "", ())
    return out


def _find(contract: dict, qualname: str) -> tuple:
    for found, kind, node, lineage in elements(contract):
        if found == qualname:
            return node, kind, lineage
    return None, "", ()


def call_order(contract: dict) -> list:
    """The qualnames of the model calls, bottom-up (pure): every function after the functions below it, and in the
    contract's serial order otherwise."""
    order: list = []

    def visit(node: dict, kind: str, prefix: str) -> None:
        for child in _members(node, kind):
            child_kind = _kind(child)
            if child_kind == "class":
                visit(child, "class", prefix + child["class"] + ".")
            elif child_kind == "function":
                qualname = prefix + child["function"]
                visit(child, "function", qualname + ".")
                order.append(qualname)

    if isinstance(contract, dict):
        visit(contract, "module", "")
    return order


def callees(contract: dict) -> dict:
    """Each function that combines others, by qualname, with the names of the functions below it, in the contract's
    serial order (pure): what the contract's nesting states."""
    found: dict = {}
    for qualname, kind, node, _lineage in elements(contract):
        below = [child["function"] for child in _members(node, kind) if _kind(child) == "function"] if kind == "function" else []
        if below:
            found[qualname] = below
    return found


def detective_targets(contract: dict) -> list:
    """Each function in the call order, bottom-up, with the name Detective knows it by in the written file (pure):
    ``[[qualname, "<path>::<name>"], ...]``. The file is written flat (``_flattened``): a function below another sits
    beside it, and one below a class's member is a method of that class."""
    found = {q: (kind, node, lineage) for q, kind, node, lineage in elements(contract)}
    out: list = []
    for qualname in call_order(contract):
        _kind, node, lineage = found[qualname]
        owner = next((found[q][1]["class"] + "." for q in lineage if found[q][0] == "class"), "")
        out.append([qualname, f"{contract['path']}::{owner}{node['function']}"])
    return out


def _open_objects(contract: dict, qualname: str) -> list:
    """The object cells a call on ``qualname`` may still fill: the objects in the function's subtree, each while its
    value is empty. A global object is never open: the contract's writer defines it, an iron contract (the founder,
    2026-10-06); a call may add a new global it needs (``new_objects``), and never redefines one."""
    return [q for q, kind, node, _lineage in elements(contract) if kind == "object" and node.get("value") is None and q.startswith(qualname + ".")]


# ── Verdicts on the contract ─────────────────────────────────────────────────────────────────────────────────────────


def _parse_import(line: object) -> ast.stmt | None:
    if not isinstance(line, str):
        return None
    try:
        body = ast.parse(line).body
    except SyntaxError:
        return None
    return body[0] if len(body) == 1 and isinstance(body[0], ast.Import | ast.ImportFrom) else None


def _parses_as_expression(text: object) -> bool:
    if not isinstance(text, str):
        return False
    try:
        ast.parse(text, mode="eval")
    except SyntaxError:
        return False
    return True


def _signature_verdict(signature: object) -> str:
    """A filled signature cell: ``ok``, ``bad:<field>``, or ``bad:args:repeated`` when two parameters share a name,
    which Python refuses («duplicate argument»)."""
    if not isinstance(signature, dict) or set(signature) - {"args", "returns", "decorator_list"} or "args" not in signature:
        return "bad:signature"
    args = ast_from_json(signature["args"], "arguments")[1]
    if not isinstance(args, ast.arguments):
        return "bad:args"
    for field, kind, quantifier in (("returns", "expr", "?"), ("decorator_list", "expr", "*")):
        if field in signature and ast_from_json(signature[field], kind, quantifier)[0] != "ok":
            return f"bad:{field}"
    names = [a.arg for a in [*args.posonlyargs, *args.args, args.vararg, *args.kwonlyargs, args.kwarg] if a is not None]
    return "bad:args:repeated" if len(names) != len(set(names)) else "ok"


_CONTAINERS = {"module": ("object", "class", "function"), "class": ("function", "object"), "function": ("object", "function")}


def _containment_verdict(node: dict, kind: str, prefix: str) -> str:
    """Every element sits where the format allows it: ``ok`` or ``bad_element:<where>``."""
    containers = ("objects", "body") if kind == "module" else ("members",) if kind == "class" else ("objects", "functions")
    for container in containers:
        items = node.get(container, [])
        if not isinstance(items, list):
            return f"bad_element:{prefix}{container}"
        allowed = ("object",) if container == "objects" else ("function",) if container == "functions" else _CONTAINERS[kind]
        for i, item in enumerate(items):
            item_kind = _kind(item)
            if item_kind not in allowed or (kind == "module" and container == "body" and item_kind == "object"):
                return f"bad_element:{prefix}{container}[{i}]"
            status = _containment_verdict(item, item_kind, f"{prefix}{item[item_kind]}.") if item_kind != "object" else "ok"
            if status != "ok":
                return status
    return "ok"


def _object_verdict(node: dict, qualname: str) -> str:
    used_by = node.get("used_by", [])
    if not isinstance(node.get("doc", ""), str) or not isinstance(used_by, list) or not all(isinstance(u, str) for u in used_by):
        return f"bad_element:{qualname}"
    if not _parses_as_expression(node.get("intent")):
        return f"bad_intent:{qualname}"
    if node.get("value") is not None and ast_from_json(node["value"], "expr")[0] != "ok":
        return f"bad_cell:{qualname}"
    return "ok"


def _class_verdict(node: dict, qualname: str) -> str:
    bases = node.get("bases", [])
    if not isinstance(node.get("doc", ""), str) or not isinstance(bases, list) or not all(_parses_as_expression(b) for b in bases):
        return f"bad_element:{qualname}"
    return "ok"


_AST_HOLE_KINDS = {
    "expr": ("expr", "", {"_type": "Constant", "value": None}),
    "stmt": ("stmt", "", {"_type": "Pass"}),
    "body": ("stmt", "+", [{"_type": "Pass"}]),
}


def _template_rules(template: object) -> tuple:
    """Read slot kinds, authored constructor limits and result kinds, shared by decode and admission:
    ``("ok", holes, excluded, results)`` or ``("invalid_template", {}, (), {})``. ``results``, optional, gives an
    expression hole its result kind (``TYPED_RESULTS``); every kind must be one some root can be under the template's
    syntax (``_rootable``). A hole it does not name is an untyped expression."""
    if not isinstance(template, dict):
        return "invalid_template", {}, (), {}
    holes, syntax, results = template.get("holes", {}), template.get("syntax", {}), template.get("results", {})
    if not isinstance(holes, dict) or not isinstance(syntax, dict) or (syntax and not holes):
        return "invalid_template", {}, (), {}
    for name, kind in holes.items():
        if not isinstance(name, str) or not re.fullmatch(_IDENT, name) or not isinstance(kind, str) or kind not in _AST_HOLE_KINDS:
            return "invalid_template", {}, (), {}
    excluded = list(BODY_EXCLUDES)
    for kind, names in syntax.items():
        available = SUMS.get(kind) or ENUMS.get(kind)
        if (
            not available or not isinstance(names, list) or not names
            or any(not isinstance(name, str) or name not in available or name in BODY_EXCLUDES for name in names)
            or len(names) != len(set(names))
        ):
            return "invalid_template", {}, (), {}
        excluded.extend(name for name in available if name not in names)
    if not isinstance(results, dict) or any(holes.get(n) != "expr" or k not in TYPED_RESULTS or not _rootable(k, syntax) for n, k in results.items()):
        return "invalid_template", {}, (), {}
    return "ok", holes, tuple(excluded), dict(results)


def _expand_template(template: dict, reply: dict | None) -> tuple:
    status, holes, excluded, _results = _template_rules(template)
    if status != "ok":
        return status, {}
    if reply is None:
        stubs = {name: _AST_HOLE_KINDS[kind][2] for name, kind in holes.items()}
        return decisions.expand_ast_template(template, None, stubs)
    required = ({"choices"} if template.get("choices") else set()) | ({"holes"} if holes else set())
    if set(reply) != required:
        return "invalid_template_reply", {}
    selections, subtrees = reply.get("choices", {}), reply.get("holes", {})
    if not isinstance(selections, dict) or not isinstance(subtrees, dict) or set(subtrees) != set(holes):
        return "invalid_template_reply", {}
    for name, kind in holes.items():
        category, quantifier, _stub = _AST_HOLE_KINDS[kind]
        status, _ast = ast_from_json(subtrees[name], category, quantifier, excluded)
        if status != "ok":
            return f"hole:{name}:{status}", {}
    return decisions.expand_ast_template(template, selections, subtrees)


def _domain_generator(call: ast.Call) -> bool:
    """``all(<test> for <target> in <name>)`` or ``any(...)`` (pure): one generator over a name, its target a name or a
    tuple of names (nested tuples unpack too), with no condition and no generator inside it."""
    if not (isinstance(call.func, ast.Name) and call.func.id in ("all", "any") and not call.keywords and len(call.args) == 1 and isinstance(call.args[0], ast.GeneratorExp)):
        return False
    generator = call.args[0]
    if len(generator.generators) != 1:
        return False
    loop = generator.generators[0]
    targets = [n for n in ast.walk(loop.target) if not isinstance(n, ast.Tuple | ast.expr_context)]
    if loop.ifs or loop.is_async or not isinstance(loop.iter, ast.Name) or not all(isinstance(t, ast.Name) for t in targets):
        return False
    return not any(isinstance(inner, ast.GeneratorExp) for inner in ast.walk(generator.elt))


def _domain_ok(domain: object) -> bool:
    """A function's declared input domain (docs/ARCHITECTURE.md, The build, items 2 and 5): one Python boolean
    expression over its parameters, written by the contract author, built only from names, constants, comparisons,
    boolean operators, ``not``, arithmetic, calls of ``isinstance``/``len``, and ``all``/``any`` over one generator whose
    iterable is a name (a parameter) and whose target is a name or a tuple of names (``_domain_generator``), so a
    collection's elements can be typed: ``all(isinstance(s, int) and isinstance(e, int) for s, e in ranges)``. A witness
    whose call lies outside it is ``intent:outside_domain``: recorded, never asked."""
    if not isinstance(domain, str) or not domain.strip():
        return False
    try:
        tree = ast.parse(domain, mode="eval")
    except SyntaxError:
        return False
    allowed = (ast.Expression, ast.BoolOp, ast.UnaryOp, ast.Compare, ast.BinOp, ast.Name, ast.Constant, ast.Load, ast.boolop, ast.unaryop, ast.cmpop, ast.operator, ast.Call, ast.Tuple)
    generators: set = set()  # the generators an ``all``/``any`` call admits; any other is refused
    for node in ast.walk(tree):
        if isinstance(node, ast.GeneratorExp | ast.comprehension | ast.Store):
            if isinstance(node, ast.GeneratorExp) and id(node) not in generators:
                return False
            continue
        if not isinstance(node, allowed):
            return False
        if isinstance(node, ast.Call):
            if _domain_generator(node):
                generators.add(id(node.args[0]))
            elif not (isinstance(node.func, ast.Name) and node.func.id in ("isinstance", "len") and not node.keywords):
                return False
    return True


PREMISE_TYPES = ("int", "float", "str", "bool", "list", "tuple", "dict", "any")  # rules read only the scalar ones
PREMISE_OPS = ("<", "<=", ">", ">=", "==", "!=")
PREMISE_KEYS = ("status", "inputs", "results", "rules", "relations", "confirmation", "authored", "unexpressed")
# Who writes or confirms premises (docs/ARCHITECTURE.md, The build, item 6, "Who may confirm"): a person, or a model.
IDENTITY_KINDS = ("person", "model")
RELATION_BUILTINS = frozenset({"abs", "all", "any", "bool", "dict", "enumerate", "float", "frozenset", "int", "isinstance", "len", "list", "max", "min", "range", "reversed", "round", "set", "sorted", "str", "sum", "tuple", "zip", "ValueError", "TypeError", "KeyError", "IndexError"})
# Names a relation may read besides builtins, each given by the relation decider (``premises``): ``SILENT``, what a
# relation evaluates to where the brief says nothing (the witness is then the teacher's question, never refuted);
# ``refuses(f, *args)``, whether another function's premises refuse that call, read from its refusal relation.
RELATION_NAMES = frozenset({"SILENT", "refuses"})
# ``after.<input>``, the argument object itself after the call (docs/ARCHITECTURE.md, item 16): the one way a relation
# reads an effect. Never among ``RELATION_NAMES``, which the evaluator binds; a relation that reads it is an effect,
# checked only by the derived tests, never on a record (``premises``' docstring, "Effects").
RELATION_AFTER = "after"


def _outcome_ok(outcome: object) -> bool:
    """``returns:<Python literal>`` or ``raises:<ExceptionName>`` (pure)."""
    if not isinstance(outcome, str):
        return False
    kind, _, rest = outcome.partition(":")
    if kind == "raises":
        return _derived_raises(outcome) is not None
    if kind != "returns" or not rest:
        return False
    try:
        ast.literal_eval(rest)
    except (SyntaxError, ValueError):
        return False
    return True


def _conditions_ok(conditions: object, params: set) -> bool:
    """A conjunction of ``[parameter, comparison, constant]`` conditions over declared inputs (pure)."""
    if not isinstance(conditions, list):
        return False
    for cond in conditions:
        if not (isinstance(cond, list) and len(cond) == 3 and cond[0] in params and cond[1] in PREMISE_OPS):
            return False
        if not isinstance(cond[2], int | float | str | bool) or isinstance(cond[2], float) and not math.isfinite(cond[2]):
            return False
    return True


EXACT_RESULT_TYPES = frozenset({"int", "str"})


def _relation_result_type(expression: ast.expr) -> str | None:
    """Recognize the closed result-type predicate, without admitting general reflection."""
    match expression:
        case ast.Compare(left=ast.Call(func=ast.Name(id="type"), args=[ast.Name(id="result")], keywords=[]),
                         ops=[ast.Is()], comparators=[ast.Name(id=kind)]) if kind in EXACT_RESULT_TYPES:
            return kind
    return None


def _relation_ok(holds: object, names: set, inputs: set | frozenset = frozenset()) -> bool:
    """A relation's expression (pure): it parses as one expression and reads only the given names, ``result``,
    ``raised``, allowlisted builtins, ``RELATION_NAMES``, its own comprehension variables and ``after.<input>`` for a
    declared input (``inputs``); no dunder, no forbidden name, no lambda.
    Calling another function's defining relation is by that function's name, which ``names`` includes.
    ``after`` (``RELATION_AFTER``) is read only as ``after.<input>``, the argument object itself after the call: read
    any other way, or in a function with a parameter named ``after``, the relation is refused."""
    if not isinstance(holds, str) or not holds.strip() or RELATION_AFTER in inputs:
        return False
    try:
        tree = ast.parse(holds, mode="eval")
    except SyntaxError:
        return False
    if _relation_result_type(tree.body) is not None:
        return True
    after = {
        id(node.value) for node in ast.walk(tree)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == RELATION_AFTER and node.attr in inputs and isinstance(node.ctx, ast.Load)
    }
    bound = {target.id for node in ast.walk(tree) if isinstance(node, ast.comprehension) for target in ast.walk(node.target) if isinstance(target, ast.Name)}
    allowed = (names | {"result", "raised"} | RELATION_BUILTINS | RELATION_NAMES | bound) - {RELATION_AFTER}
    for node in ast.walk(tree):
        if isinstance(node, ast.Lambda | ast.NamedExpr | ast.Await | ast.Yield | ast.YieldFrom):
            return False
        if isinstance(node, ast.Name) and node.id == RELATION_AFTER and id(node) in after:
            continue
        if isinstance(node, ast.Name) and (node.id not in allowed or node.id in decisions.FORBIDDEN_NAMES or decisions.is_dunder(node.id)):
            return False
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            return False
    return True


def _identity_ok(given: object) -> bool:
    """Who wrote or confirmed a function's premises, typed (pure): ``{"kind": "person" | "model", "model": <model id> |
    None, "call": <call or session id>}``, its call non-empty, its model an id exactly when its kind is ``model``
    (a person has no model). Whether a confirmer is independent of the author is ``premises``'s to decide."""
    if not (isinstance(given, dict) and set(given) == {"kind", "model", "call"} and given["kind"] in IDENTITY_KINDS):
        return False
    call, model = given["call"], given["model"]
    if not (isinstance(call, str) and call.strip()):
        return False
    return isinstance(model, str) and bool(model.strip()) if given["kind"] == "model" else model is None


def _confirmation_ok(given: object) -> bool:
    """Who confirmed a function's premises, the sha256 of the restatement they confirmed, and the confirmer's identity
    (``_identity_ok``) (pure). A confirmation without ``confirmer`` is still read, so an older contract parses, but
    ``premises.state`` never counts it (``premises:unattested``). Whether that digest is still the premises' own
    restatement is ``premises``'s to decide: an edit after confirming unconfirms."""
    if not (isinstance(given, dict) and set(given) in ({"by", "restatement"}, {"by", "restatement", "confirmer"})):
        return False
    if "confirmer" in given and not _identity_ok(given["confirmer"]):
        return False
    by, digest = given["by"], given["restatement"]
    return isinstance(by, str) and bool(by.strip()) and isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest) is not None


def _premises_ok(premises: object, function_names: set) -> bool:
    """A function's premises (docs/ARCHITECTURE.md, The build, item 6), checked for structure only (pure): what each
    field must hold, never whether the premises are true, complete or consistent (``premises.authoring_gate``).
    ``known`` premises carry their ``confirmation`` and ``proposed`` ones carry none: a status cannot claim a
    confirmation it does not record. ``authored``, who wrote them, is optional here and an identity when given
    (``_identity_ok``); premises without it are never confirmed independently (``premises.state``)."""
    if not isinstance(premises, dict) or not set(premises) <= set(PREMISE_KEYS) or premises.get("status") not in ("proposed", "known"):
        return False
    confirmation = premises.get("confirmation")
    if (premises["status"] == "known") != (confirmation is not None) or confirmation is not None and not _confirmation_ok(confirmation):
        return False
    if "authored" in premises and not _identity_ok(premises["authored"]):
        return False
    unexpressed = premises.get("unexpressed", [])
    if not isinstance(unexpressed, list) or not all(
        isinstance(u, dict) and {"clause", "held_by"} <= set(u) <= {"clause", "held_by", "test"} and all(isinstance(u[k], str) and u[k].strip() for k in u)
        and ("test" not in u or re.fullmatch(_IDENT, u["test"]) is not None)
        for u in unexpressed
    ):
        return False  # an obligation premises cannot decide (an effect), where it is held, and the intent test holding it if one does
    inputs = premises.get("inputs")
    if not isinstance(inputs, dict) or not inputs:
        return False
    for name, kind in inputs.items():
        if not (isinstance(name, str) and re.fullmatch(_IDENT, name)):
            return False
        if kind not in PREMISE_TYPES and not (isinstance(kind, dict) and set(kind) == {"enum"} and isinstance(kind["enum"], list) and kind["enum"]):
            return False
    params = set(inputs)
    results = premises.get("results", [])
    if not isinstance(results, list) or not all(_outcome_ok(r) for r in results) or len(set(results)) != len(results):
        return False
    ids: set = set()
    for rule in premises.get("rules", []) if isinstance(premises.get("rules", []), list) else [None]:
        if not (isinstance(rule, dict) and set(rule) == {"id", "when", "then", "clause"} and isinstance(rule["id"], str) and rule["id"] and rule["id"] not in ids):
            return False
        if not (_conditions_ok(rule["when"], params) and _outcome_ok(rule["then"]) and isinstance(rule["clause"], str) and rule["clause"]):
            return False
        if results and rule["then"] not in results:
            return False
        ids.add(rule["id"])
    for relation in premises.get("relations", []) if isinstance(premises.get("relations", []), list) else [None]:
        if not (isinstance(relation, dict) and set(relation) == {"id", "when", "holds", "clause"} and isinstance(relation["id"], str) and relation["id"] and relation["id"] not in ids):
            return False
        if not (_conditions_ok(relation["when"], params) and _relation_ok(relation["holds"], params | function_names, params) and isinstance(relation["clause"], str) and relation["clause"]):
            return False
        ids.add(relation["id"])
    return bool(ids)


DERIVED_KEYS = ("call", "expected", "clause", "provenance", "witness")
# "premise": computed from teacher-confirmed premises, so it needs no confirmation (second stage). "judge": read by the
# first stage's model judge, a proposal the teacher must confirm.
DERIVED_PROVENANCE = ("premise", "judge")


def _derived_type(expected: str) -> str | None:
    """An exact return-type obligation rather than a comparison with a literal."""
    prefix, _, kind = expected.partition(":")
    return kind if prefix == "type" and kind in EXACT_RESULT_TYPES else None


def _derived_members(expected: str) -> tuple | None:
    """Parse the exact scalar return set emitted by public obligation lowering."""
    prefix, _, source = expected.partition(":")
    if prefix != "one_of":
        return None
    values = ast.literal_eval(source)
    if (type(values) is not tuple or not values
            or any(type(value) not in (bool, float, int, str, type(None))
                   or type(value) is float and not -float("inf") < value < float("inf") for value in values)):
        raise ValueError("Expected a nonempty tuple of finite Python scalars")
    return values


def _derived_ok(derived: object) -> bool:
    """A function's derived intent tests (docs/ARCHITECTURE.md, The build, items 1, 2 and 8): obligations decided at
    one of Detective's witnesses, each ``{"call": "<f(...)>", "expected": "<Python literal>", "clause": "<the premise
    or intent line cited>", "provenance": "premise" | "judge", "witness": {...}}``. Each renders as an intent test.
    ``premise`` items were computed from confirmed premises and need no confirmation; ``judge`` items, read by the
    first stage's model judge, are ``confirm`` questions until the teacher ratifies them. ``expected`` is a Python
    literal or ``raises:<ExceptionName>``, either one negated by a ``!=`` prefix where the premises refute the
    observed outcome but entail none. A ``type:<name>`` obligation requires an exact built-in return type.
    A ``one_of:<tuple>`` obligation requires exact typed membership in a finite set of allowed returns."""
    if not isinstance(derived, list):
        return False
    for item in derived:
        if not isinstance(item, dict) or set(item) != set(DERIVED_KEYS) or item["provenance"] not in DERIVED_PROVENANCE:
            return False
        if not all(isinstance(item[k], str) and item[k] for k in ("call", "expected", "clause")) or not isinstance(item["witness"], dict):
            return False
        try:
            call = ast.parse(item["call"], mode="eval").body
            expected = item["expected"].removeprefix("!=")
            if (_derived_type(item["expected"]) is None and _derived_members(item["expected"]) is None
                    and _derived_raises(expected) is None):
                ast.literal_eval(expected)
        except (SyntaxError, ValueError):
            return False
        if not isinstance(call, ast.Call):
            return False
        try:
            ast.parse(_derived_test("f", 0, item))
        except (SyntaxError, ValueError):
            return False
    return True


def _derived_raises(expected: str) -> str | None:
    """The exception a derived test expects, when ``expected`` is ``raises:<ExceptionName>`` (one identifier), else
    None: the intent can decide a refusal as well as a value."""
    match = re.fullmatch(rf"raises:({_IDENT})", expected) if isinstance(expected, str) else None
    return match.group(1) if match else None


def _derived_test(function: str, i: int, item: dict) -> str:
    """One derived intent test as pytest source. The clause is free text, so it becomes the docstring by its ``repr``,
    always a valid literal, never by interpolation into quotes. A value is asserted by equality, or by inequality when
    negated (``!=``); an expected exception (``raises:<Name>``) by catching exactly that class and failing on a
    return; a refuted one (``!=raises:<Name>``) by failing when exactly that class is raised. A premise refutation of
    an exactly observed scalar excludes only the observed type and value in the return channel."""
    doc = ("Computed from the confirmed premise: " if item["provenance"] == "premise" else "Derived by the judge from: ") + item["clause"]
    head = f"def test_{function}_derived_{i}():\n    {doc!r}\n"
    required_type = _derived_type(item["expected"])
    if required_type is not None:
        return head + f"    import builtins\n    assert builtins.type({item['call']}) is builtins.{required_type}\n"
    members = _derived_members(item["expected"])
    if members is not None:
        return (head + "    import builtins\n" + f"    observed = {item['call']}\n"
                "    assert builtins.any(\n"
                "        builtins.type(observed) is builtins.type(value)\n"
                "        and (observed.hex() == value.hex() if builtins.type(value) is builtins.float else observed == value)\n"
                f"        for value in {members!r}\n"
                "    )\n")
    negated = item["expected"].startswith("!=")
    expected = item["expected"].removeprefix("!=")
    raised = _derived_raises(expected)
    if raised is None:
        kind = item["witness"].get("result_type")
        if negated and item["provenance"] == "premise" and kind in {"NoneType", "bool", "int", "float", "str"}:
            value = ast.literal_eval(expected)
            if kind == type(value).__name__:
                different = "observed.hex() != forbidden.hex()" if kind == "float" else "observed != forbidden"
                return (head + "    import builtins\n"
                        + f"    try:\n        observed = {item['call']}\n    except builtins.BaseException:\n        return\n"
                        + f"    forbidden = {expected}\n"
                        + f"    if builtins.type(observed) is builtins.type(forbidden):\n        assert {different}\n")
        return head + f"    assert {item['call']} {'!=' if negated else '=='} {expected}\n"
    if negated:
        return head + f"    try:\n        {item['call']}\n    except {raised}:\n        raise AssertionError({('did not expect ' + raised)!r}) from None\n"
    return head + f"    try:\n        {item['call']}\n    except {raised}:\n        return\n    raise AssertionError({('expected ' + raised)!r})\n"


def _derived_tests(node: dict) -> str:
    """The derived intent tests of one function as pytest source, named ``test_<function>_derived_<i>``."""
    out = []
    for i, item in enumerate((node.get("intent_test") or {}).get("derived") or []):
        out.append(_derived_test(node["function"], i, item))
    return "\n\n".join(out)


def _function_names_of(node: dict) -> set:
    """The functions a relation of this function may name: itself and those it combines (pure)."""
    names = {node.get("function")}
    stack = list(node.get("functions") or [])
    while stack:
        child = stack.pop()
        if isinstance(child, dict) and isinstance(child.get("function"), str):
            names.add(child["function"])
            stack.extend(child.get("functions") or [])
    names.update(n for n in node.get("combines") or [] if isinstance(n, str))
    return {n for n in names if isinstance(n, str)}


def _function_verdict(node: dict, qualname: str) -> str:
    doc = node.get("doc")
    operations = doc.get("operations") if isinstance(doc, dict) else None
    if not isinstance(doc, dict) or not isinstance(doc.get("prose"), str) or not doc["prose"].strip():
        return f"missing_doc:{qualname}"
    if (
        not isinstance(operations, list)
        or not operations
        or not all(isinstance(o, dict) and isinstance(o.get("category"), str) and o["category"] and isinstance(o.get("what", ""), str) for o in operations)
    ):
        return f"missing_doc:{qualname}"
    test = node.get("intent_test")
    if not isinstance(test, dict) or not isinstance(test.get("source"), str) or not test["source"].strip():
        return f"missing_intent_test:{qualname}"
    try:
        tests = ast.parse(test["source"])
    except SyntaxError:
        return f"bad_test:{qualname}"
    if not any(isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef) and n.name.startswith("test_") for n in tests.body):
        return f"no_test_function:{qualname}"  # a source that tests nothing is no intent test (measured: a 4B seat, 2026-11-12)
    if "derived" in test and not _derived_ok(test["derived"]):
        return f"bad_derived:{qualname}"
    covers = test.get("covers")
    if not isinstance(covers, list) or not all(isinstance(c, dict) and isinstance(c.get("category"), str) and c["category"] for c in covers):
        return f"missing_coverage:{qualname}"
    if not any(c["category"] != "OUTPUT" for c in covers):
        return f"missing_coverage:{qualname}"
    negative = [c for c in covers if c["category"] == "OUTPUT"]
    if not negative:
        return f"missing_negative:{qualname}"
    if not all(c.get("operator") in OUTPUT_OPERATORS for c in negative):
        return f"unknown_output_operator:{qualname}"
    if node.get("signature") is not None and _signature_verdict(node["signature"]) != "ok":
        return f"bad_cell:{qualname}"
    if "domain" in node and not _domain_ok(node["domain"]):
        return f"bad_domain:{qualname}"
    if "premises" in node and not _premises_ok(node["premises"], _function_names_of(node)):
        return f"bad_premises:{qualname}"
    if node.get("code") is not None and ast_from_json(node["code"], "stmt", "*", BODY_EXCLUDES)[0] != "ok":
        return f"bad_cell:{qualname}"
    if "ast_template" in node:
        status, cells = _expand_template(node["ast_template"], None)
        if status != "expanded" or _signature_verdict(cells["signature"]) != "ok":
            return f"bad_template:{qualname}"
        status, stmts = ast_from_json(cells["code"], "stmt", "*", BODY_EXCLUDES)
        if status != "ok" or not stmts or (node.get("signature") is None) != (node.get("code") is None):
            return f"bad_template:{qualname}"
    return "ok"


def _emitted_names(members: list) -> list:
    """The names a class's members, or a module's body, put in one scope: objects, classes, and every function with
    the functions below it (they are written flat, beside the function that combines them)."""
    names: list = []
    for member in members:
        kind = _kind(member)
        if kind == "function":
            names += [member["function"]] + _emitted_names(member.get("functions") or [])
        elif kind:
            names.append(member[kind])
    return names


def contract_digest(source: dict) -> str:
    """The admission and repair identity, omitting the separately recorded writer test view."""
    if any(kind == "function" and "writer_test_view" in node for _, kind, node, _ in elements(source)):
        source = copy.deepcopy(source)
        for _, kind, node, _ in elements(source):
            if kind == "function":
                node.pop("writer_test_view", None)
    return hashlib.sha256(json.dumps(source, sort_keys=True).encode()).hexdigest()


def _public_authority_ok(receipt):
    if type(receipt) is not dict or receipt.keys() != {"basis", "code", "findings"}:
        return False
    basis, code, findings = receipt["basis"], receipt["code"], receipt["findings"]
    return (type(basis) is str and re.fullmatch(r"[a-f0-9]{64}", basis) is not None
            and type(code) is str and bool(code) and type(findings) is list and bool(findings)
            and all(type(finding) is dict and type(finding.get("code")) is str for finding in findings)
            and any(finding["code"] == code for finding in findings))


def contract_verdict(contract: object) -> str:
    """Is this a contract the harness can play (pure)? ``ok``, or the first defect:
    ``invalid:<field>`` · ``bad_import:<index>`` · ``bad_element:<where>`` · ``bad_name:<qualname>`` ·
    ``duplicate:<qualname>`` · ``name_clash:<name>`` · ``missing_doc:<qualname>`` · ``missing_intent_test:<qualname>`` ·
    ``bad_test:<qualname>`` · ``no_test_function:<qualname>`` (an intent test source with no ``test_`` function tests
    nothing) · ``bad_test_import:<index>`` (a test import line that is not an import) · ``missing_coverage:<qualname>``
    (no coverage of what it must do) ·
    ``missing_negative:<qualname>`` (no OUTPUT coverage: nothing of what it must never do) ·
    ``unknown_output_operator:<qualname>`` · ``bad_intent:<qualname>`` · ``bad_cell:<qualname>`` ·
    ``unknown_user:<qualname>``."""
    if not isinstance(contract, dict) or contract.get("format") not in (FORMAT, "squishos.contract/1"):
        return "invalid:format"
    if PUBLIC_AUTHORITY_PENDING in contract and not _public_authority_ok(contract[PUBLIC_AUTHORITY_PENDING]):
        return f"invalid:{PUBLIC_AUTHORITY_PENDING}"
    for key, kind in (("path", str), ("doc", str), ("imports", list), ("objects", list), ("body", list)):
        if not isinstance(contract.get(key), kind):
            return f"invalid:{key}"
    path = PurePosixPath(contract["path"])
    if path.is_absolute() or ".." in path.parts or path.suffix != ".py":
        return "invalid:path"
    if "revises" in contract and (not isinstance(contract["revises"], str) or not re.fullmatch(r"[a-f0-9]{64}", contract["revises"])):
        return "invalid:revises"
    if contract.get("detective") != list(DETECTIVE_ORDER):
        return "invalid:detective"
    for key in ("test_imports", "added_imports"):
        if not isinstance(contract.get(key, []), list):
            return f"invalid:{key}"
    for i, line in enumerate(contract["imports"]):
        if _parse_import(line) is None:
            return f"bad_import:{i}"
    for i, line in enumerate(contract.get("test_imports", [])):
        if not isinstance(line, str) or _parse_import(line) is None:
            return f"bad_test_import:{i}"
    for i, node in enumerate(contract.get("added_imports", [])):
        status, imp = ast_from_json(node, "stmt")
        if status != "ok" or not isinstance(imp, ast.Import | ast.ImportFrom):
            return f"invalid:added_imports[{i}]"
    status = _containment_verdict(contract, "module", "")
    if status != "ok":
        return status
    found = elements(contract)
    seen: set = set()
    functions = {q for q, kind, _n, _l in found if kind == "function"}
    for qualname, kind, node, _lineage in found:
        if not re.fullmatch(_IDENT, node[kind]):
            return f"bad_name:{qualname}"
        if qualname in seen:
            return f"duplicate:{qualname}"
        seen.add(qualname)
        verdict = {"object": _object_verdict, "class": _class_verdict, "function": _function_verdict}[kind](node, qualname)
        if verdict != "ok":
            return verdict
        if kind == "object" and any(u not in functions for u in node.get("used_by", [])):
            return f"unknown_user:{qualname}"
    scopes = [list(contract["objects"]) + list(contract["body"])] + [n.get("members") or [] for _q, kind, n, _l in found if kind == "class"]
    for scope in scopes:
        names = _emitted_names(scope)
        clash = next((n for n in names if names.count(n) > 1), None)
        if clash is not None:
            return f"name_clash:{clash}"
    return "ok"


def contract_schema() -> dict:
    """The JSON schema of the contract writer's reply, the seat's form (pure; docs/CODING.md, Author the form): the
    obligations it writes (the module's docstring; each function's docstring at two levels, its prose and each
    operation's category; each function's intent tests of both signs; each object's value as intent; the globals) and
    the empty structure, every signature and body ``null`` for the code writer. Two parts are asked as the writer knows
    them and built by the harness (the founder, 2026-10-07, ``FOUNDING_PROMPTS.md`` separation [7]): each function sits
    at its scope's top and names in ``combines`` the functions it combines, and its coverage is two lists, ``covers``
    for what it must do and ``never`` for what it must never do (OUTPUT, by output operator), each at least one line.
    ``seat_contract`` builds the stored contract from a reply; ``contract_verdict`` reads what neither can: an intent
    test that parses, a name defined twice, a user that is no function."""
    ident = {"type": "string", "pattern": f"^{_IDENT}$"}
    text = {"type": "string", "minLength": 1}
    lines = {"type": "array", "items": {"type": "string", "pattern": "^(import|from) "}}
    operation = {"type": "object", "properties": {"category": {"enum": sorted(WESKER)}, "what": text}, "required": ["category", "what"], "additionalProperties": False}
    must = {
        "type": "object",
        "properties": {"category": {"enum": sorted(c for c in WESKER if c != "OUTPUT")}, "subject": text, "operator": {"type": "string"}, "range": text},
        "required": ["category", "subject", "range"],
        "additionalProperties": False,
    }
    never = {
        "type": "object",
        "properties": {"category": {"const": "OUTPUT"}, "subject": text, "operator": {"enum": sorted(OUTPUT_OPERATORS)}, "range": text},
        "required": ["category", "subject", "operator", "range"],
        "additionalProperties": False,
    }
    function = {
        "type": "object",
        "properties": {
            "function": ident,
            "doc": {
                "type": "object",
                "properties": {"prose": text, "operations": {"type": "array", "items": operation, "minItems": 1}},
                "required": ["prose", "operations"],
                "additionalProperties": False,
            },
            "intent_test": {
                "type": "object",
                "properties": {"source": text, "covers": {"type": "array", "items": must, "minItems": 1}, "never": {"type": "array", "items": never, "minItems": 1}},
                "required": ["source", "covers", "never"],
                "additionalProperties": False,
            },
            "objects": {"type": "array", "items": {"$ref": "#/$defs/object"}},
            "combines": {"type": "array", "items": ident},
            "domain": {"type": "string", "description": "optional: the input domain, one boolean expression over the parameters (names, constants, comparisons, and/or/not, arithmetic, isinstance, len)"},
            "premises": {"type": "object", "description": "the function's typed specification (docs/ARCHITECTURE.md, The build, item 6): status, inputs, results, rules, relations, and authored: who wrote them, {kind: person|model, model: <model id>|null, call: <call or session id>}"},
            "archetype": {"type": "object", "description": "optional: a catalogued control-flow archetype and its parameters, expanded into the template at seating (item 9)"},
            "signature": {"type": "null"},
            "code": {"type": "null"},
            "ast_template": {
                "type": "object",
                "properties": {
                    "signature": {"type": "object"},
                    "code": {"anyOf": [{"type": "array", "items": {"type": "object"}}, {"type": "object"}]},
                    "choices": {"type": "object"},
                    "holes": {"type": "object", "additionalProperties": {"enum": list(_AST_HOLE_KINDS)}},
                    "results": {"type": "object", "additionalProperties": {"enum": list(TYPED_RESULTS)}, "description": "optional: an expr hole's result kind"},
                    "syntax": {"type": "object", "additionalProperties": {"type": "array", "items": text}},
                },
                "required": ["signature", "code", "choices"],
                "additionalProperties": False,
            },
        },
        "required": ["function", "doc", "intent_test", "objects", "combines", "signature", "code"],
        "additionalProperties": False,
    }
    obj = {
        "type": "object",
        "properties": {"object": ident, "doc": text, "intent": text, "used_by": {"type": "array", "items": {"type": "string", "pattern": f"^{_IDENT}(\\.{_IDENT})?$"}}, "value": {"type": "null"}},
        "required": ["object", "doc", "intent", "used_by", "value"],
        "additionalProperties": False,
    }
    klass = {
        "type": "object",
        "properties": {
            "class": ident,
            "doc": text,
            "bases": {"type": "array", "items": text},
            "members": {"type": "array", "items": {"anyOf": [{"$ref": "#/$defs/function"}, {"$ref": "#/$defs/object"}]}},
        },
        "required": ["class", "doc", "bases", "members"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {
            "format": {"const": FORMAT},
            "path": {"type": "string", "pattern": f"^{_IDENT}(/{_IDENT})*\\.py$"},
            "doc": text,
            "imports": lines,
            "objects": {"type": "array", "items": {"$ref": "#/$defs/object"}},
            "body": {"type": "array", "items": {"anyOf": [{"$ref": "#/$defs/function"}, {"$ref": "#/$defs/class"}]}, "minItems": 1},
            "test_imports": {**lines, "minItems": 1},
        },
        "required": ["format", "path", "doc", "imports", "objects", "body", "test_imports"],
        "additionalProperties": False,
        "$defs": {"function": function, "object": obj, "class": klass},
    }


def _seat_scope(members: list, scope: str) -> tuple:
    """One scope of a reply in the seat's form (a module's body, a class's members) as the contract nests it:
    ``("ok", members)`` or the first defect with ``[]``."""
    named: dict = {}
    for member in members:
        if _kind(member) == "function":
            if member["function"] in named:
                return f"name_clash:{member['function']}", []
            named[member["function"]] = member
    combined_by: dict = {}
    for name, node in named.items():
        combines = node.get("combines", [])
        if not isinstance(combines, list) or not all(isinstance(child, str) for child in combines):
            return f"bad_element:{scope}{name}.combines", []
        test = node.get("intent_test")
        if isinstance(test, dict) and any(not isinstance(test.get(key, []), list) for key in ("covers", "never")):
            return f"missing_coverage:{scope}{name}", []
        for child in combines:
            if child not in named:
                return f"combines_unknown:{scope}{name}:{child}", []
            if child in combined_by:
                return f"combined_twice:{scope}{child}", []
            combined_by[child] = name
    for name in named:
        seen, current = set(), name
        while current in combined_by:
            if current in seen:
                return f"loop:{scope}{name}", []
            seen.add(current)
            current = combined_by[current]

    def built(name: str) -> dict:
        node = named[name]
        given = node.get("intent_test")
        test: dict = given if isinstance(given, dict) else {}
        covers = list(test.get("covers") or []) + list(test.get("never") or [])
        out = {key: value for key, value in node.items() if key != "combines"}
        intent = {"source": test.get("source"), "covers": covers, **({"derived": test["derived"]} if "derived" in test else {})}
        return {**out, "intent_test": intent, "functions": [built(child) for child in node.get("combines") or []]}

    out: list = []
    for member in members:
        kind = _kind(member)
        if kind == "function" and member["function"] not in combined_by:
            out.append(built(member["function"]))
        elif kind == "class":
            children = member.get("members", [])
            if not isinstance(children, list):
                return f"bad_element:{scope}{member['class']}.members", []
            status, nested = _seat_scope(children, f"{scope}{member['class']}.")
            if status != "ok":
                return status, []
            out.append({**member, "members": nested})
        elif kind != "function":
            out.append(member)
    return "ok", out


def _expand_archetypes(members: list) -> str:
    """Each function entry naming an ``archetype`` gets the template its archetype expands to (``archetypes.expand``;
    docs/ARCHITECTURE.md, item 9), in place; the archetype entry stays beside it. The archetype stands in place of a
    template, so the form carries no ``ast_template`` of its own beside it (``seat_form`` writes none): a template
    given beside an archetype is refused unless it is exactly the expansion, so a revision that changes the
    archetype's parameters can never keep a stale template. ``ok`` · ``archetype:<code>:<function>`` ·
    ``archetype:template_differs:<function>``."""
    for member in members:
        if not isinstance(member, dict):
            continue
        if isinstance(member.get("function"), str) and "archetype" in member:
            from . import archetypes

            status, template = archetypes.expand(member["archetype"], member)
            if status != "expanded":
                return f"archetype:{status}:{member['function']}"
            if "ast_template" in member and member["ast_template"] != template:
                return f"archetype:template_differs:{member['function']}"
            member["ast_template"] = template
        for key in ("members", "functions"):
            if isinstance(member.get(key), list):
                status = _expand_archetypes(member[key])
                if status != "ok":
                    return status
    return "ok"


def seat_contract(reply: object) -> tuple:
    """The stored contract built from a reply in the seat's form (pure; the founder, 2026-10-07, separation [7]): each
    function placed below the one that names it in ``combines``, its two coverage lists, what it must do and what
    it must never do, merged into one, and the contract's ``detective`` set to the typed order (``DETECTIVE_ORDER``),
    which the seat's form does not carry. ``("ok", contract)``, or the first defect with ``None``:
    ``combines_unknown:<qualname>:<name>`` (a name its own scope does not define) · ``combined_twice:<qualname>`` (a
    function two others combine) · ``loop:<qualname>`` (a function that combines itself, directly or through others) ·
    ``name_clash:<name>`` (two functions of one name in one scope). A function named in an object's ``used_by`` as its
    scope knows it (``passes``, ``Class.method``) is named there by the qualname its place gives it
    (``pass_rate.passes``). What it does not read it leaves to ``contract_verdict``."""
    if not isinstance(reply, dict) or not isinstance(reply.get("body"), list):
        return "ok", reply
    body = copy.deepcopy(reply["body"])
    status = _expand_archetypes(body)
    if status != "ok":
        return status, None
    status, body = _seat_scope(body, "")
    if status != "ok":
        return status, None
    built = {**copy.deepcopy(reply), "body": body, "detective": list(DETECTIVE_ORDER)}
    status = _containment_verdict(built, "module", "")
    if status != "ok":
        return status, None
    where = {seat: qualname for qualname, seat in _seat_names(built).items()}
    for qualname, kind, node, _lineage in elements(built):
        if kind == "object" and "used_by" in node:
            users = node["used_by"]
            if not isinstance(users, list) or not all(isinstance(user, str) for user in users):
                return f"bad_element:{qualname}", None
            node["used_by"] = [where.get(user, user) for user in users]
    return "ok", built


def _seat_names(contract: dict) -> dict:
    """Each function of a stored contract, by qualname, with the name the seat's form gives it: its own name within
    its scope, a class's members or the module, whatever functions it sits below."""
    kinds = {qualname: kind for qualname, kind, _node, _lineage in elements(contract)}
    names: dict = {}
    for qualname, kind, node, lineage in elements(contract):
        if kind == "function":
            classes = [q for q in lineage if kinds.get(q) == "class"]
            names[qualname] = f"{classes[-1]}.{node['function']}" if classes else node["function"]
    return names


def _seat_object(node: dict, names: dict) -> dict:
    used_by = node.get("used_by")
    users = [names.get(user, user) for user in used_by] if isinstance(used_by, list) else []
    return {"object": node["object"], "doc": node.get("doc", ""), "intent": node.get("intent"), "used_by": users, "value": None}


def _flat_scope(members: list, names: dict) -> list:
    """One scope of a stored contract in the seat's form: every function at the scope's top, bottom-up."""
    out: list = []

    def visit(node: dict) -> None:
        below = [child for child in node.get("functions") or [] if _kind(child) == "function"]
        for child in below:
            visit(child)
        given = node.get("intent_test")
        test: dict = given if isinstance(given, dict) else {}
        covers = [c for c in test.get("covers") or [] if isinstance(c, dict)]
        intent = {"source": test.get("source"), "covers": [c for c in covers if c.get("category") != "OUTPUT"], "never": [c for c in covers if c.get("category") == "OUTPUT"]}
        if "derived" in test:
            intent["derived"] = copy.deepcopy(test["derived"])
        objects = [_seat_object(o, names) for o in node.get("objects") or [] if _kind(o) == "object"]
        flat = {"function": node["function"], "doc": node.get("doc"), "intent_test": intent, "objects": objects, "combines": [child["function"] for child in below], "signature": None, "code": None}
        if "ast_template" in node and "archetype" not in node:  # an archetype's template is re-expanded at seating
            flat["ast_template"] = copy.deepcopy(node["ast_template"])
        for key in ("domain", "premises", "archetype", "writer_test_view"):
            if key in node:
                flat[key] = copy.deepcopy(node[key])
        out.append(flat)

    for member in members:
        kind = _kind(member)
        if kind == "function":
            visit(member)
        elif kind == "class":
            out.append({"class": member["class"], "doc": member.get("doc", ""), "bases": list(member.get("bases") or []), "members": _flat_scope(list(member.get("members") or []), names)})
        elif kind == "object":
            out.append(_seat_object(member, names))
    return out


def seat_form(contract: dict) -> dict:
    """A stored contract as the contract writer writes it (pure), the inverse of ``seat_contract``: every function at
    its scope's top, bottom-up, naming the functions below it in ``combines``; its coverage split into ``covers`` and
    ``never``; each object's users named as their scopes know them; every cell empty; and only the contract writer's
    own parts, without the imports and globals a code writer's call added (``added_imports``, ``added_by``) and without
    the typed order (``detective``), which ``seat_contract`` sets."""
    names = _seat_names(contract)
    globals_ = [_seat_object(o, names) for o in contract.get("objects") or [] if _kind(o) == "object" and not o.get("added_by")]
    keys = ("format", "path", "doc", "imports", "test_imports")
    return {**{key: contract.get(key) for key in keys}, "objects": globals_, "body": _flat_scope(list(contract.get("body") or []), names)}


def _entries(contract: dict) -> dict:
    """Each function of a stored contract by the name the seat's form gives it, with its qualname and its entry as the
    contract writer writes it, every cell empty (pure): what a revision compares, function by function."""
    where = {seat: qualname for qualname, seat in _seat_names(contract).items()}
    out: dict = {}

    def scope(members: list, prefix: str) -> None:
        for member in members:
            kind = _kind(member)
            if kind == "function":
                out[prefix + member["function"]] = (where.get(prefix + member["function"]), member)
            elif kind == "class":
                scope(member["members"], f"{prefix}{member['class']}.")

    scope(seat_form(contract)["body"], "")
    return out


# ── Rendering: the filled contract as Python ─────────────────────────────────────────────────────────────────────────


def _docstring(text: str) -> ast.Expr:
    return ast.Expr(value=ast.Constant(value=text, kind=None))


def _indented(text: str, indent: str) -> str:
    """A docstring's text with its continuation lines at the indentation of the body it opens."""
    return "\n".join(indent + line if i and line.strip() else line for i, line in enumerate(text.strip().splitlines()))


def _function_doc(doc: dict, indent: str) -> str:
    """A function's docstring at its indentation: the prose, then each operation's category and what it is."""
    lines = [f"{indent}    {o['category']}: {o.get('what', '')}".rstrip() for o in doc.get("operations") or []]
    prose = _indented(doc.get("prose", ""), indent)
    return prose + (f"\n\n{indent}Operations:\n" + "\n".join(lines) + f"\n{indent}" if lines else "")


def _object_doc(node: dict) -> str:
    users = ", ".join(node.get("used_by") or [])
    return (node.get("doc") or "").strip() + (f"\n\nUsed by: {users}" if users else "")


def _object_stmts(node: dict, qualname: str) -> tuple:
    """An object as its assignment and its docstring: ``("ok", [stmt, …])`` or ``(code, [])``. The value is the
    model's full definition when its cell is filled, else the contract's intent."""
    if node.get("value") is not None:
        status, value = ast_from_json(node["value"], "expr")
        if status != "ok":
            return f"bad_cell:{qualname}", []
    else:
        try:
            value = ast.parse(node.get("intent", ""), mode="eval").body
        except SyntaxError:
            return f"bad_intent:{qualname}", []
    stmts: list = [ast.Assign(targets=[ast.Name(id=node["object"], ctx=ast.Store())], value=value, type_comment=None)]
    doc = _object_doc(node)
    if doc:
        stmts.append(_docstring(doc))
    return "ok", stmts


def _function_def(node: dict, qualname: str, indent: str = "    ") -> tuple:
    """One filled function as a ``FunctionDef``: its docstring, then its own objects, then the model's code.
    ``("ok", node)`` or ``("unfilled:<qualname>" | "bad_cell:<qualname>" | …, None)``. ``indent`` is its body's."""
    signature, code = node.get("signature"), node.get("code")
    if signature is None or code is None:
        return f"unfilled:{qualname}", None
    if _signature_verdict(signature) != "ok":
        return f"bad_cell:{qualname}", None
    args = ast_from_json(signature["args"], "arguments")[1]
    returns = ast_from_json(signature.get("returns"), "expr", "?")[1]
    decorators = ast_from_json(signature.get("decorator_list", []), "expr", "*")[1]
    status, body = ast_from_json(code, "stmt", "*", BODY_EXCLUDES)
    if status != "ok":
        return f"bad_cell:{qualname}", None
    statements: list[ast.stmt] = [_docstring(_function_doc(node["doc"], indent))]
    for obj in node.get("objects") or []:
        status, stmts = _object_stmts(obj, f"{qualname}.{obj['object']}")
        if status != "ok":
            return status, None
        statements += stmts
    statements += list(body or [])
    fn = ast.FunctionDef(
        name=node["function"],
        args=args,
        body=statements,
        decorator_list=decorators,
        returns=returns,
        type_comment=None,
        type_params=[],
    )
    return "ok", fn


def _flattened(node: dict, qualname: str, indent: str = "    ") -> tuple:
    """A function and every function below it, written flat, atomics first: ``("ok", [FunctionDef, …])``."""
    out: list = []
    for child in node.get("functions") or []:
        status, defs = _flattened(child, f"{qualname}.{child['function']}", indent)
        if status != "ok":
            return status, []
        out += defs
    status, fn = _function_def(node, qualname, indent)
    if status != "ok":
        return status, []
    return "ok", out + [fn]


def _class_def(node: dict) -> tuple:
    body: list = [_docstring(_indented(node["doc"], "    "))] if node.get("doc") else []
    for member in node.get("members") or []:
        kind = _kind(member)
        qualname = f"{node['class']}.{member[kind]}"
        status, stmts = _object_stmts(member, qualname) if kind == "object" else _flattened(member, qualname, "        ")
        if status != "ok":
            return status, None
        body += stmts
    bases = [ast.parse(b, mode="eval").body for b in node.get("bases") or []]
    return "ok", ast.ClassDef(name=node["class"], bases=bases, keywords=[], body=body or [ast.Pass()], decorator_list=[], type_params=[])


def _imports(contract: dict) -> list:
    """The file's imports, the contract's then the model's, each once, in order."""
    nodes = [n for n in (_parse_import(line) for line in contract.get("imports") or []) if n is not None]
    nodes += [n for n in (ast_from_json(j, "stmt")[1] for j in contract.get("added_imports") or []) if isinstance(n, ast.Import | ast.ImportFrom)]
    seen: set = set()
    out: list = []
    for node in nodes:
        text = ast.unparse(node)
        if text not in seen:
            seen.add(text)
            out.append(node)
    return out


def _source(node: ast.AST) -> str:
    return ast.unparse(ast.fix_missing_locations(node))


def render_module(contract: dict) -> tuple:
    """The filled contract as one Python module, built from its syntax tree (pure). ``("ok", source)``, or a
    contract verdict, ``unfilled:<qualname>``, ``bad_cell:<qualname>`` or ``syntax:<message>`` with ``""``. The file
    is compiled before it is returned: it builds itself, or it is refused. The tree itself is compiled first, so
    Python's own validator reads the tree that was checked: ``ast.unparse`` writes some trees Python refuses as
    different code (a ``Compare`` with no comparator renders as its left side), and the source must be that tree."""
    verdict = contract_verdict(contract)
    if verdict != "ok":
        return verdict, ""
    body: list = ([_docstring(contract["doc"])] if contract["doc"] else []) + _imports(contract)
    for obj in contract["objects"]:
        status, stmts = _object_stmts(obj, obj["object"])
        if status != "ok":
            return status, ""
        body += stmts
    for item in contract["body"]:
        kind = _kind(item)
        status, made = _class_def(item) if kind == "class" else _flattened(item, item["function"])
        if status != "ok":
            return status, ""
        body += [made] if kind == "class" else made
    try:
        tree = ast.fix_missing_locations(ast.Module(body=body, type_ignores=[]))
        compile(tree, contract["path"] or "<contract>", "exec")
        source = _source(tree) + "\n"
        compile(source, contract["path"] or "<contract>", "exec")
    except (SyntaxError, ValueError, TypeError, AttributeError, RecursionError) as exc:
        return f"syntax:{type(exc).__name__}: {exc}", ""
    return "ok", source


def render_tests(contract: dict) -> tuple:
    """Every function's intent tests, both signs, in call order, under the tests' own imports (pure): ``("ok",
    source)`` or a contract verdict, or ``syntax:<message>``, with ``""``. They run in Detective's process, never
    here."""
    verdict = contract_verdict(contract)
    if verdict != "ok":
        return verdict, ""
    tests = []
    for q in call_order(contract):
        node = _find(contract, q)[0]
        tests.append(node["intent_test"]["source"].strip())
        derived = _derived_tests(node)
        if derived:
            tests.append(derived.strip())
    head = "\n".join(contract.get("test_imports") or [])
    source = (head + "\n\n\n" if head else "") + "\n\n\n".join(tests) + "\n"
    try:
        ast.parse(source)
    except SyntaxError as exc:
        return f"syntax:{exc}", ""
    return "ok", source


# ── The docking protocol: what one call reads, what it may write, and how its answer fills the contract ──────────────


def _object_view(node: dict, qualname: str) -> dict:
    value = node.get("value")
    status, expr = ast_from_json(value, "expr") if value is not None else ("empty", None)
    return {
        "qualname": qualname,
        "name": node["object"],
        "doc": node.get("doc", ""),
        "intent": node.get("intent", ""),
        "used_by": list(node.get("used_by") or []),
        "definition": _source(expr) if status == "ok" and isinstance(expr, ast.AST) else None,
    }


def _ancestor_view(contract: dict, qualname: str) -> dict:
    node, kind, _lineage = _find(contract, qualname)
    if kind == "class":
        return {"class": node["class"], "qualname": qualname, "doc": node.get("doc", ""), "bases": list(node.get("bases") or [])}
    return {"function": node["function"], "qualname": qualname, "doc": node.get("doc")}


def call_context(contract: dict, qualname: str) -> dict | str:
    """What the call on one function reads (pure): the file (its path, docstring, imports and global objects), the
    function's lineage above it (each ancestor's own declaration, never its other members), the function's own
    contract (docstring, intent tests of both signs and their coverage line, its objects, its template, and for a
    function seated from an archetype what each hole computes, ``hole_notes``: ``archetypes.notes``), and everything
    below it, already written, as source. Confirmed rules and relations are projected as intent for the open
    implementation. Codes: a contract verdict · ``unknown_target``."""
    verdict = contract_verdict(contract)
    if verdict != "ok":
        return verdict
    node, kind, lineage = _find(contract, qualname)
    if kind != "function":
        return "unknown_target"
    from . import writer_intent

    intent = writer_intent.project(contract, qualname)
    intent_test = node["intent_test"]
    view = node.get("writer_test_view")
    if intent and intent.get("operations") and isinstance(view, dict) and view.get("restatement") == intent["restatement"]:
        from .teaching import WRITER_SAMPLE_BYTES

        digest = hashlib.sha256(intent_test["source"].encode()).hexdigest()
        sample, omitted = view.get("source"), view.get("omitted_cases")
        if (digest == view.get("full_source_sha256") and isinstance(sample, str)
                and 0 < len(sample.encode()) <= WRITER_SAMPLE_BYTES and type(omitted) is int and omitted > 0):
            intent_test = {**intent_test, "source": sample, "source_view": {"full_source_sha256": digest, "omitted_cases": omitted}}
    notes: dict = {}
    if "archetype" in node:
        from . import archetypes

        notes = archetypes.notes(node["archetype"])
    found = elements(contract)
    below = []
    for q in call_order(contract):
        if q.startswith(qualname + "."):
            status, fn = _function_def(_find(contract, q)[0], q)
            below.append({"qualname": q, "source": _source(fn)} if status == "ok" and fn is not None else {"qualname": q, "unwritten": status})
    return {
        "format": FORMAT,
        "target": qualname,
        "file": {
            "path": contract["path"],
            "doc": contract["doc"],
            "imports": [ast.unparse(n) for n in _imports(contract)],
            "objects": [_object_view(n, q) for q, k, n, line in found if k == "object" and not line],
        },
        "above": [_ancestor_view(contract, a) for a in lineage],
        "function": {
            "qualname": qualname,
            "name": node["function"],
            "doc": node["doc"],
            "intent_test": intent_test,
            "objects": [_object_view(n, q) for q, k, n, line in found if k == "object" and line and line[-1] == qualname],
            **({"ast_template": node["ast_template"]} if "ast_template" in node else {}),
            **({"hole_notes": notes} if notes else {}),
            **({"writer_intent": intent} if intent is not None else {}),
        },
        "below": below,
    }


def _required_object(properties: dict) -> dict:
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def _fill_import_schema() -> dict:
    """An import a call may add, as it is held while generated (pure): an ``Import`` or an absolute ``ImportFrom`` of a
    computation module, or a named member from a mixed-purpose module. Fill checks the same tables again."""
    module = {"type": "string", "pattern": f"^{_FILL_MODULE}$"}
    asname = {"anyOf": [{"type": "string", "pattern": f"^{_IDENT}$"}, {"type": "null"}]}
    imported = {"type": "object", "properties": {"name": module, "asname": asname}, "required": ["name"], "additionalProperties": False}
    named = {"type": "object", "properties": {"name": {"type": "string", "pattern": f"^{_IDENT}$"}, "asname": asname}, "required": ["name"], "additionalProperties": False}
    def from_module(origin, alias):
        return {
            "type": "object",
            "properties": {"_type": {"const": "ImportFrom"}, "module": origin, "names": {"type": "array", "items": alias, "minItems": 1}, "level": {"enum": [0, None]}},
            "required": ["_type", "module", "names"],
            "additionalProperties": False,
        }

    choices = [
        {"type": "object", "properties": {"_type": {"const": "Import"}, "names": {"type": "array", "items": imported, "minItems": 1}}, "required": ["_type", "names"], "additionalProperties": False},
        from_module(module, named),
    ]
    for origin, members in FILL_IMPORT_MEMBERS.items():
        alias = {**named, "properties": {"name": {"enum": sorted(members)}, "asname": asname}}
        choices.append(from_module({"const": origin}, alias))
    return {"anyOf": choices}


def _hole_mark(kind: str, name: str) -> object:
    """What stands in a hole while its scaffold is read for scope: a name no program writes, as the hole's kind."""
    mark = {"_type": "Name", "id": f"__hole_{name}__", "ctx": "Load"}
    return mark if kind == "expr" else {"_type": "Expr", "value": mark} if kind == "stmt" else [{"_type": "Expr", "value": mark}]


def _imported_scope(contract: dict) -> tuple:
    """What the module's imports bring into scope (pure): ``(names, callables, attributes)``. An ``import m`` binds a
    module, never a callable; a ``from m import n`` binds a callable unless ``m`` is an allowlisted module whose ``n``
    is not one (another module's member cannot be read without importing it, and its author imported it to be used)."""
    names, callables, attributes = set(), set(), set()
    for imp in _imports(contract):
        if isinstance(imp, ast.Import):
            for alias in imp.names:
                names.add(alias.asname or alias.name.split(".")[0])
                parts = alias.name.split(".")
                attributes.update(*(_module_names(".".join(parts[: i + 1])) for i in range(len(parts))))
            continue
        if imp.level:
            continue
        module_attributes = _module_names(imp.module)
        members = FILL_IMPORT_MEMBERS.get(imp.module, ())
        loaded = importlib.import_module(imp.module) if module_attributes or members else None
        for alias in imp.names:
            if alias.name == "*":
                continue
            names.add(alias.asname or alias.name)
            known = loaded is not None and (bool(module_attributes) or alias.name in members)
            value = getattr(loaded, alias.name, None) if known else None
            if not known or callable(value):
                callables.add(alias.asname or alias.name)
            if alias.name in members and isinstance(value, type):
                attributes.update(a for a in dir(value) if not a.startswith("_") and a not in _TEXT_FORMATTERS)
        attributes.update(module_attributes)
    return names, callables, attributes


def _object_callable(node: dict) -> bool:
    """An object whose value is a lambda, by its filled cell or its author's intent."""
    value = node.get("value")
    if isinstance(value, dict):
        return value.get("_type") == "Lambda"
    try:
        return isinstance(ast.parse(node.get("intent") or "", mode="eval").body, ast.Lambda)
    except SyntaxError:
        return False


def _hole_scopes(contract: dict, qualname: str) -> dict:
    """What each hole of a templated function may name and be, by hole (pure; the one table ``call_schema`` and
    ``fill`` both read): ``{hole: {"read", "write", "call", "attr": frozenset, "binds": bool, "result": str,
    "sequences": frozenset}}``. ``read``: the parameters and the
    locals the scaffold binds before the hole (``_scope_walk``; where a hole stands twice, what both places have), the
    function's own objects, the functions it combines, the module's objects and imports, and ``SCOPE_BUILTINS``.
    ``write``: those parameters and locals, and ``FRESH_NAMES`` apart from the module's names. ``call``: the callables
    among ``read`` that no local shadows. ``attr``: ``SCOPE_ATTRIBUTES`` and the imported allowlisted modules' names;
    a method's class members are attributes (read through ``self``), never names. ``binds``: whether the hole's
    allowed constructors can bind a name of its own. The function's own name is in none of them. ``result``: the
    expression hole's result kind, from its template's ``results`` (``_template_rules``), else ``value``. ``sequences``: the list and tuple locals of the
    scaffold (``_sequence_locals``) bound before the hole, which it never indexes by a tuple. ``{}`` for a function
    without template holes."""
    node, _element, lineage = _find(contract, qualname)
    template = node.get("ast_template") if isinstance(node, dict) else None
    status, holes, excluded, results = _template_rules(template)
    if status != "ok" or not holes:
        return {}
    status, cells = decisions.expand_ast_template(template, None, {name: _hole_mark(kind, name) for name, kind in holes.items()})
    args = ast_from_json(cells.get("signature", {}).get("args"), "arguments")[1] if status == "expanded" else None
    code = ast_from_json(cells.get("code"), "stmt", "*")[1] if status == "expanded" else None
    marks = {f"__hole_{name}__": name for name in holes}
    at: dict = {}

    def visit(found: ast.AST, bound: frozenset) -> None:
        if isinstance(found, ast.Name) and found.id in marks:
            hole = marks[found.id]
            at[hole] = at[hole] & bound if hole in at else bound

    _scope_walk(code or [], set(_arg_names(args)) if isinstance(args, ast.arguments) else set(), visit)
    kinds = {q: k for q, k, _n, _l in elements(contract)}
    owner = next((q for q in reversed(lineage) if kinds.get(q) == "class"), None)
    below = {c["function"] for c in node.get("functions") or [] if _kind(c) == "function"}
    imported, imported_calls, attributes = _imported_scope(contract)
    objects = [o for o in list(contract.get("objects") or []) + list(node.get("objects") or []) if _kind(o) == "object"]
    module = imported | {o["object"] for o in objects} | (set() if owner else below)
    callables = SCOPE_BUILTINS | imported_calls | {o["object"] for o in objects if _object_callable(o)} | (set() if owner else below)
    attributes |= SCOPE_ATTRIBUTES | (set(_emitted_names(_find(contract, owner)[0].get("members") or [])) if owner else set())
    own = {node["function"]}
    sequences = _sequence_locals(code or [], args)
    out = {}
    for name, kind in holes.items():
        bound = at.get(name, frozenset())
        allowed = _BINDING_EXPRS + (_BINDING_STMTS if kind != "expr" else ())
        out[name] = {
            "read": frozenset(bound | module | SCOPE_BUILTINS) - own,
            "write": frozenset(bound | (FRESH_NAMES - module - callables)) - own,
            "call": frozenset(callables - bound) - own,
            "attr": frozenset(attributes),
            "binds": any(c not in excluded for c in allowed),
            "result": results.get(name, "value") if kind == "expr" else "value",
            "sequences": frozenset(sequences & bound),
        }
    return out


def _scope_offender(contract: dict, qualname: str, given: dict) -> str:
    """The first name a templated reply's holes write outside their scope, in the template's hole order, or ``""``
    (pure). A hole the grammar cannot read, or a reply's malformed shape, is left to the grammar's check."""
    node = _find(contract, qualname)[0]
    subtrees = given.get("holes")
    if not isinstance(subtrees, dict):
        return ""
    scopes = _hole_scopes(contract, qualname)
    for name, kind in (node["ast_template"].get("holes") or {}).items():
        status, tree = ast_from_json(subtrees.get(name), *_AST_HOLE_KINDS[kind][:2])
        offender = _scope_breach(scopes[name], tree) if status == "ok" and name in scopes else ""
        if offender:
            return offender
    return ""


def _result_offender(contract: dict, qualname: str, given: dict) -> str:
    """The first hole, in the template's order, whose reply breaks its result type (``_result_breach``, from the
    table ``_hole_scopes`` builds), or ``""`` (pure). A hole the grammar cannot read, or a reply's malformed shape, is
    left to the grammar's check."""
    node = _find(contract, qualname)[0]
    subtrees = given.get("holes")
    if not isinstance(subtrees, dict):
        return ""
    scopes = _hole_scopes(contract, qualname)
    for name, kind in (node["ast_template"].get("holes") or {}).items():
        readable = ast_from_json(subtrees.get(name), *_AST_HOLE_KINDS[kind][:2])[0] == "ok"
        if readable and name in scopes and _result_breach(scopes[name]["result"], scopes[name]["sequences"], subtrees[name]):
            return name
    return ""


def call_schema(contract: dict, qualname: str) -> dict | str:
    """Derive the decode-time schema for the function's open cells.

    A template supplies finite choices and typed subtrees over its allowed constructors, each hole held to its scope
    (``_hole_scopes``): the names it may read, bind and call and the attributes it may name are enumerations, so a
    name nothing binds, a module called as a function or the function itself cannot be generated. A hole with a
    result kind has its root held to it (``_result_root``: a condition cannot be arithmetic, a tuple or a text), and
    no hole indexes a list or tuple local of the scaffold by a tuple. Holes standing in different scopes are generated
    under copies of the grammar named apart (``scope<i>_``). An untemplated call opens the signature, body, imports
    and available object cells over the supported AST grammar.
    Codes: a contract verdict · ``unknown_target``.
    """
    verdict = contract_verdict(contract)
    if verdict != "ok":
        return verdict
    node, kind, _lineage = _find(contract, qualname)
    if kind != "function":
        return "unknown_target"
    if "ast_template" in node:
        template = node["ast_template"]
        _status, holes, excluded, _results = _template_rules(template)
        properties = {}
        choices = template["choices"]
        if choices:
            properties["choices"] = _required_object({name: {"enum": list(values)} for name, values in choices.items()})
        defs: dict = {}
        if holes:
            scopes = _hole_scopes(contract, qualname)
            groups: dict = {}
            for name, hole_kind in holes.items():
                scope = scopes[name]
                key = (_AST_HOLE_KINDS[hole_kind][0], scope["read"], scope["write"], scope["call"], scope["binds"], scope["sequences"])
                groups.setdefault(key, []).append(name)
            prefix = {}
            for i, (key, names) in enumerate(groups.items()):
                group_prefix = "" if len(groups) == 1 else f"scope{i}_"
                defs.update(_scoped_defs(scopes[names[0]], excluded, key[0], group_prefix))
                prefix.update(dict.fromkeys(names, group_prefix))
            shapes = {}
            for name, hole_kind in holes.items():
                result = scopes[name]["result"]
                if result == "value":
                    shapes[name] = _field_schema(*_AST_HOLE_KINDS[hole_kind][:2], prefix=prefix[name])
                    continue
                root = _result_def(result, prefix[name])
                defs.setdefault(root, _result_root(result, defs, prefix[name]))
                shapes[name] = {"$ref": f"#/$defs/{root}"}
            properties["holes"] = _required_object(shapes)
        reply = _required_object(properties)
        if holes:
            reply["$defs"] = defs
        return reply
    expr_or_null = {"anyOf": [{"$ref": "#/$defs/expr"}, {"type": "null"}]}
    properties: dict = {}
    if node.get("signature") is None:
        properties["signature"] = {
            "type": "object",
            "properties": {"args": {"$ref": "#/$defs/arguments"}, "returns": expr_or_null, "decorator_list": {"type": "array", "items": {"$ref": "#/$defs/expr"}}},
            "required": ["args"],
            "additionalProperties": False,
        }
    if node.get("code") is None:
        properties["code"] = {"type": "array", "items": {"$ref": "#/$defs/stmt"}, "minItems": 1}
    properties["imports"] = {"type": "array", "items": _fill_import_schema()}
    properties["new_objects"] = {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {"name": {"type": "string", "pattern": f"^{_IDENT}$"}, "doc": {"type": "string"}, "value": {"$ref": "#/$defs/expr"}},
            "required": ["name", "doc", "value"],
            "additionalProperties": False,
        },
    }
    open_objects = _open_objects(contract, qualname)
    if open_objects:
        properties["objects"] = {"type": "object", "properties": {q: expr_or_null for q in open_objects}, "required": open_objects, "additionalProperties": False}
    return {"type": "object", "properties": properties, "required": [name for name in properties if name not in ("imports", "new_objects")], "additionalProperties": False, "$defs": grammar_defs(BODY_EXCLUDES)}


def fill(contract: dict, qualname: str, reply: object) -> tuple:
    """One call's answer written into the contract (pure; the contract given is never changed). Returns
    ``("filled", new_contract)`` or ``(code, contract)`` with nothing applied: a contract verdict ·
    ``unknown_target`` · ``bad_reply:<what>``. A filled cell is final: an answer to a cell that is not empty is refused
    as ``bad_reply:final:<cell>``, apart from an answer that is malformed (``bad_reply:<cell>``), since the two need
    different remedies. A templated reply's holes are read first for what they reach (``bad_reply:policy:<breach>``),
    then for what they name (``bad_reply:scope:<name>``, the first name outside the hole's scope: the same table
    ``call_schema`` held the reply to), then for what they are (``bad_reply:result_type:<hole>``, the first hole whose
    root its result kind does not admit, or that indexes a list or tuple local by a tuple), then for the grammar.
    An absent ``added_imports`` stays absent unless this reply adds an import; an explicit field stays present.
    Filling only open cells therefore does not change the reopened contract's import identity."""
    verdict = contract_verdict(contract)
    if verdict != "ok":
        return verdict, contract
    node, kind, _lineage = _find(contract, qualname)
    if kind != "function":
        return "unknown_target", contract
    if not isinstance(reply, dict):
        return "bad_reply:not_an_object", contract
    given = reply
    if "ast_template" in node:
        if node.get("code") is not None:
            return "bad_reply:final:code", contract
        breaches = _reply_breaches(node, given)
        if breaches:
            return f"bad_reply:policy:{breaches[0]}", contract
        offender = _scope_offender(contract, qualname, given)
        if offender:
            return f"bad_reply:scope:{offender}", contract
        mistyped = _result_offender(contract, qualname, given)
        if mistyped:
            return f"bad_reply:result_type:{mistyped}", contract
        status, reply = _expand_template(node["ast_template"], reply)
        if status == "invalid_template_reply" and not node["ast_template"].get("holes"):
            return "bad_reply:choices", contract
        if status != "expanded":
            return f"bad_reply:{status}", contract
    open_objects = _open_objects(contract, qualname)
    allowed = {"imports", "new_objects", "objects"} | ({"signature"} if node.get("signature") is None else set()) | ({"code"} if node.get("code") is None else set())
    extra = sorted(set(reply) - allowed)
    if extra:
        return (f"bad_reply:final:{extra[0]}" if extra[0] in ("signature", "code") else f"bad_reply:{extra[0]}"), contract
    new = copy.deepcopy(contract)
    target = _find(new, qualname)[0]
    if node.get("signature") is None:
        if _signature_verdict(reply.get("signature")) != "ok":
            return "bad_reply:signature", contract
        target["signature"] = copy.deepcopy(reply["signature"])
    if node.get("code") is None:
        status, stmts = ast_from_json(reply.get("code"), "stmt", "*", BODY_EXCLUDES)
        if status != "ok" or not stmts:
            return f"bad_reply:code:{status if status != 'ok' else 'empty'}", contract
        target["code"] = copy.deepcopy(reply["code"])
    have = {ast.unparse(n) for n in _imports(new)}
    bound = set(_emitted_names(list(new["objects"]) + list(new["body"])))
    bound |= {a.asname or a.name.split(".")[0] for n in _imports(new) for a in n.names}
    stem = PurePosixPath(new.get("path") or "").stem
    added = list(new.get("added_imports") or [])
    imports = reply.get("imports", [])
    if not isinstance(imports, list):
        return "bad_reply:imports", contract
    for i, value in enumerate(imports):
        status, imp = ast_from_json(value, "stmt")
        if status != "ok" or not isinstance(imp, ast.Import | ast.ImportFrom):
            return f"bad_reply:imports[{i}]", contract
        text = ast.unparse(imp)
        if text in have:
            continue
        verdict = _import_verdict(imp, stem, bound)
        if verdict != "ok":
            return f"bad_reply:imports[{i}]:{verdict}", contract
        have.add(text)
        bound |= {a.asname or a.name.split(".")[0] for a in imp.names}
        added.append(copy.deepcopy(value))
    if added or "added_imports" in new:
        new["added_imports"] = added
    new_objects = reply.get("new_objects", [])
    if not isinstance(new_objects, list):
        return "bad_reply:new_objects", contract
    taken = set(_emitted_names(list(new["objects"]) + list(new["body"])))
    taken |= {a.asname or a.name.split(".")[0] for n in _imports(new) for a in n.names}
    for i, item in enumerate(new_objects):
        status, value = ast_from_json(item.get("value") if isinstance(item, dict) else None, "expr")
        name = item.get("name") if isinstance(item, dict) else None
        if not isinstance(item, dict) or set(item) != {"name", "doc", "value"} or not isinstance(item["doc"], str) or status != "ok":
            return f"bad_reply:new_objects[{i}]", contract
        if not isinstance(name, str) or not re.fullmatch(_IDENT, name) or keyword.iskeyword(name) or name in taken:
            return f"bad_reply:new_objects[{i}]:{name}", contract
        taken.add(name)
        new["objects"].append({"object": name, "doc": item["doc"], "intent": ast.unparse(value), "used_by": [qualname], "value": None, "added_by": qualname})
    objects = reply.get("objects", {})
    if not isinstance(objects, dict):
        return "bad_reply:objects", contract
    for q, value in objects.items():
        if value is None:
            continue
        if q not in open_objects or ast_from_json(value, "expr")[0] != "ok":
            return f"bad_reply:objects:{q}", contract
        _find(new, q)[0]["value"] = copy.deepcopy(value)
    breaches = _reply_breaches(node, given) if "ast_template" not in node else []
    if breaches:
        return f"bad_reply:policy:{breaches[0]}", contract
    return _admitted(contract, new)


# ── Admission of a whole change, before any cell becomes final (docs/ARCHITECTURE.md, Execution) ───────────────────────
#
# A reply is checked as the change it makes to the whole contract, statically: nothing is imported or run (the
# founder, 2026-10-07: Detective's first run is the load check). Construction: the module, with a stub in every cell
# still open, compiles as Python reads it. Reference: no import names the module itself or binds a name the module
# already defines, and every name the reply brings into the module's own scope is defined, imported or a builtin.
# Validation: the new contract passes its own verdict, so no reply can leave it unplayable.

_STUB_SIGNATURE: dict = {"args": {"vararg": {"arg": "args"}, "kwarg": {"arg": "kwargs"}}, "returns": None, "decorator_list": []}
_STUB_CODE: list = [{"_type": "Raise", "exc": {"_type": "Call", "func": {"_type": "Name", "id": "NotImplementedError", "ctx": "Load"}, "args": [], "keywords": []}, "cause": None}]
_MODULE_NAMES = frozenset({"__name__", "__doc__", "__file__", "__spec__", "__loader__", "__package__", "__builtins__", "__annotations__"})


def _import_verdict(imp: ast.Import | ast.ImportFrom, stem: str, bound: set) -> str:
    """An import a call adds, against the module it is written into (pure). ``ok``; ``self`` when it names the module
    itself; ``bound:<name>`` when it binds a name the module already defines or imports, an element defined twice (the
    founder, 2026-10-06: «avoiding drift from multiple model calls/elements defined more than once/import nesting»);
    ``unlisted:<module>`` when its module is outside ``FILL_IMPORTS`` (a relative import is ``unlisted:.``)."""
    modules = [a.name for a in imp.names] if isinstance(imp, ast.Import) else [imp.module or ""]
    if any(m.split(".")[0] == stem for m in modules):
        return "self"
    for alias in imp.names:
        name = alias.asname or alias.name.split(".")[0]
        if name in bound:
            return f"bound:{name}"
    level = getattr(imp, "level", 0) or 0
    if isinstance(imp, ast.ImportFrom) and not level and imp.module in FILL_IMPORT_MEMBERS:
        for alias in imp.names:
            if alias.name not in FILL_IMPORT_MEMBERS[imp.module]:
                return f"unlisted:{imp.module}.{alias.name}"
        return "ok"
    for module in modules:
        if level or module.split(".")[0] not in FILL_IMPORTS:
            return f"unlisted:{module if module and not level else '.'}"
    return "ok"


def _policy_breaches(nodes: list) -> list:
    """What model-written syntax reaches that model-written code may not (pure; the legacy shape check's rule, carried
    to every scope of an AST fill), sorted: ``name:<n>`` for a name of ``decisions.FORBIDDEN_NAMES`` or a dunder, read
    or bound; ``attribute:<a>`` for a dunder attribute; ``text:<s>`` for a string constant that spells a dunder, an
    attribute named by text (``str.format`` reads ``{0.__class__}``). A string standing alone as a statement is prose (a
    docstring) and is not read. ``nodes`` holds syntax trees, lists of them, or ``None``."""
    trees = [n for node in nodes for n in (node if isinstance(node, list) else [node]) if isinstance(n, ast.AST)]
    walked = [n for tree in trees for n in ast.walk(tree)]
    prose = {id(n.value) for n in walked if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
    found = set()
    for node in walked:
        if isinstance(node, ast.Name) and (node.id in decisions.FORBIDDEN_NAMES or decisions.is_dunder(node.id)):
            found.add(f"name:{node.id}")
        elif isinstance(node, ast.Attribute) and decisions.is_dunder(node.attr):
            found.add(f"attribute:{node.attr}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in prose:
            spelled = _DUNDER_TEXT.search(node.value)
            if spelled:
                found.add(f"text:{spelled.group()}")
    return sorted(found)


def _reply_breaches(node: dict, given: dict) -> list:
    """``_policy_breaches`` of what the model itself wrote in one reply (pure), and never of a scaffold, a choice's
    value or a cell its contract's author fixed (R1). A template's reply is its holes' subtrees; an untemplated reply is
    its open signature and code, its new globals' values and the open objects' values. A part the grammar cannot read is
    left to the grammar's check."""
    template = node.get("ast_template")
    if isinstance(template, dict):
        holes = template.get("holes") or {}
        subtrees = given.get("holes") if isinstance(given.get("holes"), dict) else {}
        return _policy_breaches([ast_from_json(subtrees.get(name), *_AST_HOLE_KINDS[kind][:2])[1] for name, kind in holes.items()])
    signature = given.get("signature") if node.get("signature") is None else None
    signature = signature if isinstance(signature, dict) else {}
    pieces = [
        ast_from_json(signature.get("args"), "arguments")[1] if "args" in signature else None,
        ast_from_json(signature.get("returns"), "expr", "?")[1],
        ast_from_json(signature.get("decorator_list") or [], "expr", "*")[1],
        ast_from_json(given.get("code"), "stmt", "*", BODY_EXCLUDES)[1] if node.get("code") is None else None,
    ]
    pieces += [ast_from_json(item.get("value"), "expr")[1] for item in given.get("new_objects") or [] if isinstance(item, dict)]
    pieces += [ast_from_json(value, "expr")[1] for value in (given.get("objects") or {}).values() if value is not None]
    return _policy_breaches(pieces)


def _stubbed(contract: dict) -> dict:
    """The contract with a stub in every open function cell, ``(*args, **kwargs)`` raising NotImplementedError, so the
    module renders and compiles as it stands (pure; the contract given is never changed)."""
    stubbed = copy.deepcopy(contract)
    for qualname in call_order(stubbed):
        node = _find(stubbed, qualname)[0]
        if node.get("signature") is None:
            node["signature"] = copy.deepcopy(_STUB_SIGNATURE)
        if node.get("code") is None:
            node["code"] = copy.deepcopy(_STUB_CODE)
    return stubbed


def _unresolved_names(source: str, path: str) -> list:
    """The names the module's own scope reads that nothing defines (pure): read there, and neither assigned nor imported
    there, and neither a builtin nor a module attribute. At load such a name stops the module. Names read inside a
    function body are its own scope's, and are not this check's."""
    try:
        table = symtable.symtable(source, path or "<contract>", "exec")
    except SyntaxError:
        return []
    known = set(dir(builtins)) | _MODULE_NAMES
    return sorted(s.get_name() for s in table.get_symbols() if s.is_referenced() and not (s.is_assigned() or s.is_imported() or s.get_name() in known))


def _admitted(contract: dict, new: dict) -> tuple:
    """The whole change a reply makes, admitted or refused (pure): ``("filled", new)``, or ``(code, contract)`` with
    nothing applied. Codes: ``bad_reply:verdict:<contract verdict>`` · ``bad_reply:module:<render code>`` (a module that
    does not compile, ``syntax:…``) · ``bad_reply:module_names:<name,…>``, the names the reply brings into the module's
    own scope that nothing defines. A name the module read undefined before the reply is the contract's, never the
    reply's (R1): the reply is judged on its own change, and Detective's first run finds the contract's."""
    verdict = contract_verdict(new)
    if verdict != "ok":
        return f"bad_reply:verdict:{verdict}", contract
    status, source = render_module(_stubbed(new))
    if status != "ok":
        return f"bad_reply:module:{status}", contract
    path = new.get("path") or ""
    before = set(_unresolved_names(render_module(_stubbed(contract))[1], path))
    unresolved = [name for name in _unresolved_names(source, path) if name not in before]
    if unresolved:
        return f"bad_reply:module_names:{','.join(unresolved)}", contract
    return "filled", new


# ── Measures over the contract ───────────────────────────────────────────────────────────────────────────────────────


def operations(code: object) -> dict:
    """How many nodes of each of Wesker's categories a written body holds (pure): the nodes each category's mutator
    visits, so a node can count in more than one. ``{}`` when the code is not the grammar's."""
    status, stmts = ast_from_json(code, "stmt", "*", BODY_EXCLUDES)
    if status != "ok":
        return {}
    counts = dict.fromkeys(WESKER, 0)
    for stmt in stmts or []:
        for node in ast.walk(stmt):
            name = type(node).__name__
            for category, names in WESKER.items():
                if name in names:
                    counts[category] += 1
    return counts


def coverage_gaps(contract: dict, qualname: str) -> list | str:
    """The coverage lines of one written function whose Wesker category its body holds no node of (pure): the
    minimum contract read against the code, a record and never a gate. Codes: ``unknown_target`` · ``unwritten``."""
    node, kind, _lineage = _find(contract, qualname)
    if kind != "function":
        return "unknown_target"
    if node.get("code") is None:
        return "unwritten"
    counts = operations(node["code"])
    return [c for c in node["intent_test"]["covers"] if c.get("category") in WESKER and counts.get(c["category"], 0) == 0]


def judge_contract(contract: dict, qualname: str) -> dict | str:
    """The function's authored and derived obligations, and current stated/compiled premise context (pure).

    Preserve doc, intent_tests and must_never; add complete derived_intent_tests records, raw premises (None when
    absent), premises_state, and premises_restatement. An unavailable compilation is retained as its exact named
    code in premises_restatement, never replaced by an empty or clean account. This is context, not an equivalence
    judgment. Code: unknown_target.
    """
    from . import premises

    node, kind, _lineage = _find(contract, qualname)
    if kind != "function":
        return "unknown_target"
    test = node["intent_test"]
    compiled = premises.compile_premises(contract, qualname)
    return {
        "doc": node["doc"], "intent_tests": test["source"],
        "must_never": [c for c in test["covers"] if c.get("category") == "OUTPUT"],
        "derived_intent_tests": copy.deepcopy(test.get("derived", [])),
        "premises": copy.deepcopy(node.get("premises")),
        "premises_state": premises.state(contract, qualname),
        "premises_restatement": premises.restatement(compiled) if isinstance(compiled, dict) else compiled,
    }


def call_weight(value: object) -> int:
    """The size of a call, counted in the nodes of its JSON (pure): every object, list and value is one. Computed from
    the call's context, before anything is generated."""
    if isinstance(value, dict):
        return 1 + sum(call_weight(v) for v in value.values())
    if isinstance(value, list):
        return 1 + sum(call_weight(v) for v in value)
    return 1


# ── The model, and what is known about it ────────────────────────────────────────────────────────────────────────────
#
# Ported from the function-body cassette's [model] section and from the night shift's lanes.json and local_model.json,
# which lived in a session's scratchpad; they live here now. A speed or a capacity is a measurement, never an
# estimate: each stays None until it is measured. ``max_weight`` takes the place of the count of prompt tokens: the
# largest call, in ``call_weight``'s units, that the model is given. An empty endpoint is $UROBOROS_LLM_ENDPOINT, else
# the wire's default; a ``think`` of None is not sent.

MODELS: dict = {
    "qwen3.5-4b": {
        "name": "qwen3.5:4b",
        "api": "ollama",
        "endpoint": "",
        "think": False,
        "keep_alive": "5m",
        "timeout_s": 180,
        "options": {"temperature": 0, "num_ctx": 16384, "num_predict": 2048},
        "context_limit": 262144,
        # Receiver patches use the reply capacity of the completed calibration calls before applying headroom.
        "receiver_reply_floor": 8192,
        # The one production reply-headroom policy (budget.reply_allowance): every first-attempt allowance this
        # profile is sized to, measured or the uncalibrated profile fallback, is doubled once, within the window.
        "output_headroom": {"policy": budget.OUTPUT_HEADROOM_QWEN35_4B, "factor": budget.OUTPUT_HEADROOM_FACTOR, "deadline_tokens": 2048},
        "max_weight": None,
        "write_calibration": {
            # Measured on the checked and admitted usage-billing expression example.
            "holes:expr": {
                "margin": 2.0,
                "rows": [
                    {"score": 148, "prompt_chars": 2729, "thinking": False, "output_tokens": 248, "prompt_tokens": 995, "correct": True},
                    {"score": 188, "prompt_chars": 2795, "thinking": False, "output_tokens": 196, "prompt_tokens": 1033, "correct": True},
                ],
            },
        },
        "why": "local small-model profile for constrained AST fills",
    },
    "qwen3-coder-next": {
        "name": "qwen3-coder-next:latest",
        "api": "ollama",
        "endpoint": "",
        "think": None,
        "keep_alive": "30m",
        "timeout_s": 900,
        "options": {"temperature": 0.1, "num_ctx": 32768, "num_predict": 16384},
        "max_weight": None,
        "prompt_tok_s": None,
        "gen_tok_s": None,
        "load_s": None,
        "why": (
            "the newest MoE coder (the founder: «the newest MoE one would be best»): qwen3next, 79.7B, Q4_K_M; its capabilities are "
            "completion and tools, so think is not sent. num_ctx as in Set 1's run (2026-10-05: 31 calls, prompts to 2,399 tokens, "
            "outputs to 1,001, every one 'stop'). num_predict raised from that run's 3,072: its 27 bodies, written as JSON syntax "
            "trees, measured 6.2-7.0 times their Python text, so its largest output is about 6,200-7,000 tokens"
        ),
    },
    "qwen3.8-27b": {
        "name": "qwen3.8:27b-q4_K_M",
        "api": "ollama",
        "endpoint": "http://127.0.0.1:11434",
        "think": True,
        "keep_alive": "12h",
        "timeout_s": None,
        "options": {"num_ctx": 262144},
        "max_weight": None,
        "prompt_tok_s": 103,
        "gen_tok_s": 5,
        "load_s": 10,
        "why": "this laptop's 27B (the night shift's gpu lane); num_ctx and keep_alive from local_model.json, measured 2026-10-05: 262,144 -> 25.01 GiB, 9.7 s load",
    },
    "gemma4-12b": {
        "name": "gemma4:12b-it-qat",
        "api": "ollama",
        "endpoint": "http://localhost:11435",
        "think": False,
        "keep_alive": "12h",
        "timeout_s": None,
        "options": {"num_ctx": 65536},
        "max_weight": None,
        "prompt_tok_s": 111,
        "gen_tok_s": 18.6,
        "load_s": 5,
        "why": (
            "the family MacBook Pro through this laptop's tunnel (the founder, 2026-10-05: «Yes, Gemma 4 12B (Recommended)»); "
            "measured at num_ctx 65,536: 7.18 GiB, 5.3 s load; 18% memory free, so the window stays at 65,536"
        ),
    },
    "qwen3.5-35b": {
        "name": "qwen3.5:35b",
        "api": "ollama",
        "endpoint": "http://127.0.0.1:11434",
        "think": True,
        "keep_alive": "15m",
        "timeout_s": None,
        "options": {"num_ctx": 65536},
        "max_weight": None,
        "prompt_tok_s": 850,
        "gen_tok_s": 34.3,
        "load_s": 10,
        "why": (
            "a calibration trial of the 36B MoE on this laptop's GPU (the founder, 2026-10-05: «a MoE model should be better»); "
            "measured at num_ctx 65,536 beside the resident 27B: 22.32 GiB, 9.7 s load"
        ),
    },
    "laguna-xs-2.1": {
        "name": "laguna-xs-2.1:q3_K_M",
        "api": "ollama",
        "endpoint": "http://127.0.0.1:11434",
        "think": True,
        "keep_alive": "30m",
        "timeout_s": 900,
        "options": {"temperature": 1.0, "top_k": 20, "top_p": 1.0, "num_ctx": 32768, "num_predict": 16384, "num_batch": 31},
        "max_weight": None,
        "prompt_tok_s": 125,
        "gen_tok_s": 42.1,
        "load_s": 2,
        "why": (
            "a sanity check of a small new MoE coder (the founder, 2026-10-07: «a good new MoE model that would activate ~8-16GB, good "
            "for coding»): Poolside's Laguna XS 2.1, 33.4B with 3B active (256 experts, 8 used), as bartowski's imatrix Q3_K_M (15.58 GB) "
            "with its YaRN attention factor set to Poolside's own GGUF's 1.0, under Ollama's poolside-v1 renderer and parser; sampling as "
            "its card. Measured 2026-10-07 at num_ctx 32,768: 14.69 GiB, 1.9 s load (warm), 42.1 tok/s thinking. It thinks: over five draws "
            "of that day's orders contract it wrote both functions correctly in three thinking, and order_total in none without; on the "
            "durations contract, in none either way (~/.cache/squishos-e2e/2026-10-07-laguna/tally.txt). num_batch 31: from 32 tokens a "
            "batch, ggml's Metal backend runs the batched expert kernel (ggml-metal-common.cpp, ne21 >= 32, at llama.cpp b10809 and "
            "Ollama's b11232), and on this file that turns the reply to special tokens until the repeat limit; below 32, and on the CPU, "
            "it answers correctly. The cap costs prompt speed: 125 tok/s at 31, 85 at 16 (a 4,091-token prompt)"
        ),
    },
}
DEFAULT_MODEL = "qwen3-coder-next"
LINE_MODEL = "qwen3.5-4b"
_DEFAULT_TIMEOUT_S = 900

# ── The player: a contract through the model, one function at a time ────────────────────────────────────────────────


def _reply_form(template: object) -> str:
    """The form of a write call's reply, the key its calibration and its σ-routing are kept under (pure):
    ``holes:<kinds joined by +>`` for a template with holes, ``choices`` for one without, ``ast`` with no template."""
    holes = template.get("holes") if isinstance(template, dict) else None
    if isinstance(holes, dict) and holes:
        return "holes:" + "+".join(sorted(set(holes.values())))
    return "choices" if template else "ast"


def _write_budget(context: dict, prompt: str, record: dict, *, form: str | None = None) -> tuple:
    """Pick the first-attempt reply allowance: the form's measured or profile basis, then the profile's headroom.

    The sizing (``_sized_budget``) is the original allowance and its basis. A profile that names an
    ``output_headroom`` policy (``budget.reply_allowance``) has that allowance multiplied once, within the room its
    context limit leaves. ``num_predict`` of the options and of the report is then the effective allowance, and
    ``reply_allowance`` keeps the original, the room (``available``), the effective amount and what limited it, beside
    the unchanged ``source`` (measured or profile), ``reason`` and ``form``. A profile with no policy gets exactly
    ``_sized_budget``'s answer."""
    options, report = _sized_budget(context, prompt, record, form=form)
    if isinstance(options, str):
        return options, report
    allowance = budget.reply_allowance(
        record, options.get("num_predict"),
        prompt_bytes=len(prompt.encode("utf-8", errors="surrogatepass")),
        maximum=record.get("context_limit") or options.get("num_ctx"),
    )
    if allowance is None:
        return options, report
    if not isinstance(allowance["effective"], int) or isinstance(allowance["effective"], bool):
        # No usable allowance to scale: the receipt says why, and the options stay as the profile gave them (a missing
        # reply budget is left for the context check to name; it is never filled with None).
        return options, {**report, "reply_allowance": allowance}
    return {**options, "num_predict": allowance["effective"]}, {**report, "num_predict": allowance["effective"], "reply_allowance": allowance}


def _length_retry(allowance: int, replaced: object, telemetry: dict | None) -> dict:
    """The receipt of a length retry's cause (pure). ``done_reason`` ``length`` is the backend's reason alone. It is
    ``output_allowance_spent`` only with the wire's own count of output tokens reaching the allowance this retry
    replaces (``replaced``); a positive count below it, or a reply that gave no usable count, is
    ``backend_length_stop`` and does not say the allowance was used up (``previous_output_tokens`` keeps a positive count
    that was reported). No ``telemetry`` (a caller that did not carry the reply's) keeps the original receipt."""
    cause, tokens = budget.length_retry_cause(replaced, telemetry)
    spent = {"cause": cause, "done_reason": "length", "allowance": allowance}
    return spent if cause == "output_allowance_spent" or tokens is None else {**spent, "previous_output_tokens": tokens}


def _deadline_for(report: dict, record: dict, allowance: int | None, telemetry: dict | None = None) -> dict | None:
    """The transport deadline for a write call whose allowance carries a headroom receipt (``budget.transport_deadline``),
    or None for one that does not: those keep the caller's own wall."""
    receipt = report.get("reply_allowance")
    if not isinstance(receipt, dict):
        return None
    return budget.transport_deadline(record.get("timeout_s") or _DEFAULT_TIMEOUT_S, receipt["deadline_reference"], allowance, telemetry)


def _sized_budget(context: dict, prompt: str, record: dict, *, form: str | None = None) -> tuple:
    """Pick the reply reservation and record its measured or profile basis."""
    form = form or _reply_form(context["function"].get("ast_template"))
    scored = budget.contract_score(context)
    if isinstance(scored, str):
        return f"budget_score:{scored}", {}
    options = dict(record.get("options") or {})
    report = {**scored, "form": form, "prompt_chars": len(prompt), "thinking": record.get("think") is True}
    calibrations = record.get("write_calibration", {})
    if not isinstance(calibrations, dict):
        return "budget_calibration:invalid", {}
    if form not in calibrations:
        return options, {**report, "source": "profile", "reason": "uncalibrated", "num_predict": options.get("num_predict")}
    calibration = calibrations[form]
    if not isinstance(calibration, dict):
        return "budget_calibration:invalid", {}
    stats = budget.calibrate(calibration.get("rows"), calibration.get("margin"))
    if isinstance(stats, str):
        return f"budget_calibration:{stats}", {}
    ratio = stats["thinking" if report["thinking"] else "plain"]
    cap = budget.write_cap(scored["score"], len(prompt), {
        "tokens_per_point": ratio,
        "chars_per_token": stats["chars_per_token"],
        "window": record.get("context_limit") or options.get("num_ctx"),
        "overhead_tokens": 1024,
    })
    if isinstance(cap, str):
        if cap.startswith("uncalibrated:"):
            return options, {**report, "source": "profile", "reason": cap, "num_predict": options.get("num_predict")}
        if cap.startswith("over_capacity:"):
            return "context_over_capacity", {}
        return f"budget_cap:{cap}", {}
    return {**options, "num_predict": cap["num_predict"]}, {**report, **cap, "source": "measured", "rows": stats["rows"]}


def _without_source_history(repair: dict) -> dict:
    """Keep decode history and full revision records out of unprojected diagnostics."""
    hidden = {"source_history", "revision_evidence", "proposal_points", "public_checks"}
    visible = {key: value for key, value in repair.items() if key not in hidden}
    diagnosis = visible.get("diagnosis")
    if isinstance(diagnosis, dict):
        visible["diagnosis"] = {key: value for key, value in diagnosis.items() if key not in hidden}
    return visible


def call_payload(
    contract: dict,
    qualname: str,
    record: dict,
    api: str,
    repair: dict | None = None,
    reply_tokens: int | None = None,
    *,
    writer_brief: dict | None = None,
    program_sigma: dict | None = None,
    previous_telemetry: dict | None = None,
) -> dict | str:
    """The exact request one call sends and its weight, with a context budget for adaptive profiles (pure). The payload is
    built by the harness's wire (``model.request_payload``) with the call's schema as the format. A ``repair`` (the
    line's repair record) is shown to the call under the request's ``repair`` key, with ``learning`` projected once
    at the top level and all other fields preserved, or, when it carries a str
    ``prompt`` (the line's opt-in render, ``line.repair_prompt``), that text alone, after the request's JSON, in the
    record's place. Either way its ``rejected`` replies (each a whole reply, ``{"choices": ...}`` and/or
    ``{"holes": ...}``) constrain finite complete assignments while preserving correlations between cells. Open
    AST spaces retain their exact repeat guard. Inquiry evidence and bounded learning guidance remain visible
    beside a rendered repair prompt, as does the point-level revision projection. The record and compact forms
    carry that projection inside repair. A supplied compact writer brief replaces only the displayed repair evidence.
    The full repair still supplies schema exclusions and top-level learning guidance.
    ``reply_tokens`` replaces the reply
    allowance (a truncated call's one larger retry); its budget then records ``truncated_at``, the allowance it
    replaces, and ``retry`` (``_length_retry``: ``output_allowance_spent`` only where the reply's own ``output_tokens`` reached that
    allowance, else ``backend_length_stop``, the backend's ``length`` alone). The profile's output headroom applies to the
    first-attempt allowance only: ``reply_tokens`` is explicit and is never scaled again. A profile with a headroom
    policy also gets ``timeout_seconds`` and its ``transport_deadline`` receipt (``_deadline_for``;
    ``previous_telemetry``, the truncated reply's, gives the retry its measured throughput). ``program_sigma``, the
    caller's standing for σ of the function's reference, is recorded beside the budget, never derived from its
    score. Codes: a contract verdict · ``unknown_target`` · ``written`` (its cells are filled; a filled cell is never
    asked again) · ``over_capacity`` (heavier than the model's ``max_weight``) · ``context_over_capacity`` (the window
    cannot fit the request) · ``context_options_invalid`` (the model lacks a finite positive window or reply budget) ·
    ``no_remaining_choices`` (every complete assignment of the bounded finite family was rejected)."""
    context = call_context(contract, qualname)
    if isinstance(context, str):
        return context
    node = _find(contract, qualname)[0]
    if node.get("signature") is not None and node.get("code") is not None:
        return "written"
    schema = call_schema(contract, qualname)
    if isinstance(schema, str):
        return schema
    shown = repair.get("prompt") if isinstance(repair, dict) and isinstance(repair.get("prompt"), str) else ""
    if repair:
        from . import learning, revision_evidence

        revision = None
        if "revision_evidence" in repair and repair.get("basis") == contract_digest(contract):
            revision = revision_evidence.display(repair, qualname)
        proposal = learning.proposal_context(repair, contract_digest(contract), qualname)
        if writer_brief is not None:
            context["repair"] = {
                key: value for key, value in writer_brief.items()
                if key != "revision_evidence" or revision is not None and value == revision
            }
            shown = ""
        elif not shown:
            context["repair"] = {
                key: value for key, value in _without_source_history(repair).items() if key != "learning"
            }
            if revision is not None:
                context["repair"]["revision_evidence"] = revision
        else:
            if "inquiry" in repair:
                context["inquiry"] = repair["inquiry"]
            if revision is not None:
                context["revision_evidence"] = revision
        if proposal is not None:
            context.get("repair", context)["proposal_points"] = learning.display_proposal(proposal)
        if "learning" in repair:
            context["learning"] = repair["learning"]
        if repair.get("public_checks") and repair.get("basis") == contract_digest(contract):
            context["public_observations"] = repair["public_checks"]
            if writer_brief is not None or shown:
                context["excluded_assignments"] = repair["rejected"]
        from .constraints import narrow

        constrained, schema, remaining = narrow(schema, repair.get("rejected", []))
        if constrained == "no_remaining_choices":
            return constrained
        if constrained == "narrowed" and remaining.get("declared", 0) > 2:
            context["remaining_choices"] = remaining
    template = node.get("ast_template", {})
    if template.get("holes"):
        context["reply"] = {"holes": template["holes"], **({"choices": {name: list(values) for name, values in template["choices"].items()}} if template["choices"] else {})}
        if template.get("syntax"):
            context["constructors"] = {
                name: {field: kind + quantifier for field, kind, quantifier in SUMS[category][name]}
                for category, names in template["syntax"].items() if category in SUMS for name in names
            }
    weight = call_weight(context)
    cap = record.get("max_weight")
    if isinstance(cap, int) and not isinstance(cap, bool) and weight > cap:
        return "over_capacity"
    prompt = json.dumps(context, ensure_ascii=False, indent=1) + (f"\n\n{shown}" if shown else "")
    options, write_budget = _write_budget(context, prompt, record)
    if isinstance(options, str):
        return options
    if reply_tokens is not None:
        write_budget = {
            **write_budget, "num_predict": reply_tokens, "truncated_at": write_budget.get("num_predict"),
            "retry": _length_retry(reply_tokens, write_budget.get("num_predict"), previous_telemetry),
        }
        options = {**options, "num_predict": reply_tokens}
    if program_sigma is not None:
        write_budget = {**write_budget, "program_sigma": program_sigma}
    deadline = _deadline_for(write_budget, record, options.get("num_predict"), previous_telemetry if reply_tokens is not None else None)
    messages = [{"role": "user", "content": prompt}]
    options, window = wire.context_budget(api, messages, options, record.get("context_limit"))
    if window and isinstance(window["num_ctx"], str):
        return window["num_ctx"]
    payload, ignored = wire.request_payload(api, record["name"], messages, schema, options, record.get("think"), record.get("keep_alive") or "")
    return {
        "weight": weight, "payload": payload, "ignored": ignored, "write_budget": write_budget,
        **({"context": window} if window else {}),
        **({"timeout_seconds": deadline["seconds"], "transport_deadline": deadline} if deadline else {}),
    }


def _log(out_dir: Path, entry: dict) -> None:
    with (out_dir / "calls.jsonl").open("a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


_FRAMING_TOKENS = budget.FRAMING_TOKENS  # the chat template's share of a window (decisions.context_window)


def _larger_reply(request: dict, record: dict) -> int | None:
    """The one larger reply allowance a truncated write call is retried with (pure): twice the allowance it had, held to
    what its window leaves after the prompt (a byte a token, as ``decisions.context_window`` counts) and the chat
    framing. The window is the request's adaptive one (``context``: up to the model's declared capacity), else the
    profile's fixed ``num_ctx``; with neither, the doubled allowance stands. ``None`` when the call had no allowance or
    no larger one fits."""
    old = (request.get("write_budget") or {}).get("num_predict")
    if not isinstance(old, int) or isinstance(old, bool) or old <= 0:
        return None
    window = request.get("context")
    if isinstance(window, dict):
        maximum, prompt_bytes = window.get("maximum"), window.get("prompt_bytes")
    else:
        maximum = (record.get("options") or {}).get("num_ctx")
        prompt_bytes = sum(len(str(m.get("content", "")).encode("utf-8", errors="surrogatepass")) for m in request["payload"].get("messages", []))
    larger = 2 * old
    if isinstance(maximum, int) and isinstance(prompt_bytes, int):
        larger = min(larger, maximum - prompt_bytes - _FRAMING_TOKENS)
    return larger if larger > old else None


def _sent(send: Callable, endpoint: str, api: str, timeout_s: float, qualname: str, request: dict) -> tuple:
    """One write call sent and read: ``(entry, reply)``. ``entry`` is its ``calls.jsonl`` record: the call's weight,
    budget and window, ``request`` (the payload exactly as sent: messages, format, options), and the raw ``reply`` with
    its ``telemetry``, or ``transport`` (the failure). ``reply`` is the reply read as JSON, or ``None`` with
    ``entry["fill"]`` naming why it is not: ``truncated`` or ``unparseable`` (``decisions.reply_failure``).

    A request that carries a transport deadline (``timeout_seconds``: a profile with an output-headroom policy) is sent
    under at least that wall, and its receipt is kept in the entry. A transport failure then records how long the call
    ran and ``transport_cause``: ``deadline`` when it ran out the wall, ``other`` otherwise. An output allowance spent
    is never that: it is a reply with ``done_reason`` ``length`` and ``fill`` ``truncated``."""
    entry = {"qualname": qualname, "weight": request["weight"], "ignored": request["ignored"], "write_budget": request["write_budget"]}
    if "context" in request:
        entry["context"] = request["context"]
    deadline = request.get("transport_deadline")
    wall = max(timeout_s, request["timeout_seconds"]) if deadline else timeout_s
    if deadline:
        entry["transport_deadline"] = {**deadline, "wall_seconds": wall}
    entry["request"] = request["payload"]
    started = time.monotonic()
    try:
        content, telemetry = send(endpoint, request["payload"], wall, api)
    except wire.TransportError as exc:
        elapsed = time.monotonic() - started
        cause = {"transport_elapsed_s": round(elapsed, 3), "transport_cause": "deadline" if elapsed >= wall - 1 else "other"} if deadline else {}
        return {**entry, "transport": str(exc), **cause}, None
    entry = {**entry, "telemetry": telemetry, "reply": content}
    try:
        reply = json.loads(content)
        repair_memory.candidate_key(reply)  # JSON types, finite numbers, no coercion
        return entry, reply
    except ValueError:
        return {**entry, "fill": decisions.reply_failure(telemetry.get("done_reason"))}, None


def _ask(send: Callable, endpoint: str, api: str, timeout_s: float, contract: dict, qualname: str, record: dict, repair: dict | None, request: dict, *, writer_brief: dict | None = None) -> tuple:
    """The write call for one function, with its one larger retry (docs/ARCHITECTURE.md, The build, item 3): a reply
    truncated at its allowance is asked once more, the same call with ``_larger_reply``'s allowance. Returns
    ``(entries, reply, code)``: ``entries`` the calls' ``calls.jsonl`` records, in order (one, or the truncated call and
    its retry); ``reply`` the last reply read as JSON, or ``None`` with ``code`` naming why: ``transport`` ·
    ``unparseable`` · ``decisions.REPLY_BUDGET`` (truncated again on the retry, or no larger allowance fits: the
    truncated record then names it under ``retry``). ``code`` is ``""`` with a reply."""
    entry, reply = _sent(send, endpoint, api, timeout_s, qualname, request)
    if entry.get("fill") != "truncated":
        return [entry], reply, "transport" if "transport" in entry else entry.get("fill", "")
    larger = _larger_reply(request, record)
    retry = (
        call_payload(
            contract, qualname, record, api, repair, reply_tokens=larger, writer_brief=writer_brief,
            program_sigma=request["write_budget"].get("program_sigma"), previous_telemetry=entry.get("telemetry"),
        )
        if larger else "no_larger_reply"
    )
    if isinstance(retry, str):
        return [{**entry, "retry": retry}], None, decisions.REPLY_BUDGET
    again, reply = _sent(send, endpoint, api, timeout_s, qualname, retry)
    code = "transport" if "transport" in again else again.get("fill", "")
    return [entry, again], reply, decisions.REPLY_BUDGET if code == "truncated" else code


def write_asked_test(contract: dict, tests: list, out_dir: Path) -> str:
    """Detective's own asked tests, written (the founder, 2026-10-08, FOUNDING_PROMPTS [17]: the harness renders it, and no
    model is called): each source in ``tests`` is the test Detective rendered for an ask of its own (its record's
    ``test``, built from its observations), appended in order to ``tests/test_<stem>_asked.py`` under the play folder,
    the file created with the test file's imports when new. The whole file must compile; nothing is written otherwise.

    Returns ``""``, or ``write_refused:syntax`` (the file would not compile)."""
    path = out_dir / "tests" / f"test_{PurePosixPath(contract['path']).stem}_asked.py"
    existing = path.read_text() if path.exists() else "\n".join(contract.get("test_imports") or [])
    whole = (existing.rstrip("\n") + "\n\n\n" if existing.strip() else "") + "\n\n\n".join(source.strip("\n") for source in tests) + "\n"
    try:
        compile(whole, str(path), "exec")
    except (SyntaxError, ValueError):
        return "write_refused:syntax"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(whole)
    return ""


# ── Hand-backs and the receiver's decision (docs/CODING.md, Read the result and admit it) ─────────────────────────────────────────────
#
# Each ending the Detective phase hands back is written as a typed record routed to its receivers, with its evidence
# and the values the receiver's decision takes; the harness routes and decides nothing. A receiver that finds the code
# wrong re-issues that one function: the contract's next version, its cells cleared, so a fresh call writes it alone.


def handbacks(driven: object) -> list:
    """The Detective phase's hand-backs, each a typed record routed to its receivers (pure): ``{"function", "ending",
    "decision", "doctor", "receivers", "decisions"}``, the folder's setup first (``function`` ``""``), then each
    function, in order, for every one whose route is not ``done`` (``daemon.drive``: a function routes ``done`` only on
    converge's done, the folder only on its clean setup). ``decision`` and ``doctor`` are the evidence the receiver
    reads (the founder, 2026-10-07: «Detective's refusal and doctor's read as its evidence»): ``decision`` is its last
    Detective record, the ``decision`` of the last entry of its runs (Detective's decision, or what its run printed
    where none could be read), ``None`` when it ran nothing or the entry holds none; ``doctor`` is doctor's payload,
    read once after the function ended (FOUNDING_PROMPTS [21]), ``None`` for the setup and wherever it was not read.
    ``decisions`` are the values the receiver's decision takes (``decisions.RECEIVER_DECISIONS``)."""
    out: list = []
    if not isinstance(driven, dict):
        return out
    setup, functions = driven.get("setup"), driven.get("functions")
    items = ([("", setup)] if isinstance(setup, dict) else []) + (list(functions.items()) if isinstance(functions, dict) else [])
    for qualname, outcome in items:
        if not isinstance(outcome, dict) or outcome.get("route") == "done":
            continue
        runs = outcome.get("runs")
        last = runs[-1] if isinstance(runs, list) and runs else None
        ending = outcome.get("ending")
        out.append(
            {
                "function": qualname,
                "ending": ending,
                "decision": last.get("decision") if isinstance(last, dict) else None,
                "doctor": outcome.get("doctor"),
                "receivers": decisions.handback_receivers(ending),
                "decisions": list(decisions.RECEIVER_DECISIONS),
            }
        )
    return out


def _names_read(contract: dict, qualname: str, skip: set) -> set:
    """The names the contract's written code reads (pure), outside one function's own cells and objects and outside the
    globals in ``skip``: every other function's signature and code, and every other object's value and intent."""
    names: set = set()

    def walk(value: object) -> None:
        if isinstance(value, dict):
            if value.get("_type") == "Name" and isinstance(value.get("id"), str):
                names.add(value["id"])
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    own, _kind, _lineage = _find(contract, qualname)
    mine = {f"{qualname}.{o.get('object')}" for o in (own or {}).get("objects") or [] if isinstance(o, dict)}
    for q, kind, node, _lineage in elements(contract):
        if kind == "function" and q != qualname:
            walk(node.get("signature"))
            walk(node.get("code"))
        elif kind == "object" and q not in mine and q not in skip:
            walk(node.get("value"))
            try:
                names |= {n.id for n in ast.walk(ast.parse(node.get("intent") or "", mode="eval")) if isinstance(n, ast.Name)}
            except SyntaxError:
                continue
    return names


def reissue(contract: dict, qualname: str) -> tuple:
    """The receiver's ``code_wrong`` (R7): the contract's next version, with one function's cells cleared so that a
    fresh call writes that function alone (pure; the contract given is never changed). Cleared: its signature, its code
    and the values of its own objects. Removed: the globals its earlier call added (``added_by``), except those other
    written code reads, which are kept. Its imports stay, since the contract does not record who added an import (the
    founder, 2026-10-07: «Remove its globals»). Cells stay final within a version: the clearing is the next version.

    Returns ``("reissued", new, done)``, ``done`` naming what was ``cleared``, ``removed`` and ``kept``; or ``(code,
    contract, {})``: a contract verdict · ``unknown_target`` · ``unwritten`` (no cell of it is filled: a play asks for
    it as the contract stands)."""
    verdict = contract_verdict(contract)
    if verdict != "ok":
        return verdict, contract, {}
    if _find(contract, qualname)[1] != "function":
        return "unknown_target", contract, {}
    new = copy.deepcopy(contract)
    target = _find(new, qualname)[0]
    cleared = [f"{qualname}.{cell}" for cell in ("signature", "code") if target.get(cell) is not None]
    target["signature"] = target["code"] = None
    for obj in target.get("objects") or []:
        if obj.get("value") is not None:
            obj["value"] = None
            cleared.append(f"{qualname}.{obj['object']}")
    if not cleared:
        return "unwritten", contract, {}
    added = [o["object"] for o in new["objects"] if o.get("added_by") == qualname]
    removed = set(added)
    while True:
        read = removed & _names_read(new, qualname, removed)
        if not read:
            break
        removed -= read
    new["objects"] = [o for o in new["objects"] if o["object"] not in removed]
    return "reissued", new, {"cleared": cleared, "removed": [n for n in added if n in removed], "kept": [n for n in added if n not in removed]}


def revision(current: dict, written: dict) -> tuple:
    """The receiver's ``contract_wrong`` (R7): the contract's next version, assembled from the contract as it stands and
    the one the contract writer wrote in revising it (pure; neither is changed; the founder, 2026-10-07, separation
    [7]). Each function whose contract the revision changes (its entry as the contract writer writes it, ``seat_form``:
    its docstring, its intent tests and their coverage, its objects, the functions it combines) starts with every cell
    empty, as a reissue clears one; every other function keeps its cells, the values of its own objects among them,
    wherever the revision places it. A global a call added stays with a function that keeps its cells and goes with
    one that does not, unless written code that stays reads it, as in a reissue; the imports the calls added stay,
    since the contract does not record who added an import.

    Returns ``("revised", new, done)``, ``done`` naming the functions ``kept`` and ``changed`` (by the new version's
    qualnames) and ``dropped`` (by the current one's), and the globals the calls added that were ``removed`` or
    ``carried``; ``("unchanged", new, done)`` when the contract writer changed nothing it writes; or ``(code, written,
    {})``: ``current:<verdict>`` (the contract as it stands is not one the harness can play) · the written contract's
    own verdict · ``moved`` (another module's path) · ``version:<verdict>``, the next version as assembled, its cells
    and the calls' globals carried in, refused by its verdict (a global the revision declares under the name of one a
    call added: ``version:duplicate:<name>``)."""
    verdict = contract_verdict(current)
    if verdict != "ok":
        return f"current:{verdict}", written, {}
    verdict = contract_verdict(written)
    if verdict != "ok":
        return verdict, written, {}
    if written["path"] != current["path"]:
        return "moved", written, {}
    before, after = _entries(current), _entries(written)
    renamed = {before[seat][0]: after[seat][0] for seat in before if seat in after}
    new = copy.deepcopy(written)
    kept: list = []
    changed: list = []
    kept_from: set = set()
    for seat, (qualname, entry) in after.items():
        if seat not in before or before[seat][1] != entry:
            changed.append(qualname)
            continue
        source, target = _find(current, before[seat][0])[0], _find(new, qualname)[0]
        target["signature"], target["code"] = copy.deepcopy(source.get("signature")), copy.deepcopy(source.get("code"))
        values = {o["object"]: o.get("value") for o in source.get("objects") or []}
        for obj in target.get("objects") or []:
            obj["value"] = copy.deepcopy(values.get(obj["object"]))
        kept.append(qualname)
        kept_from.add(before[seat][0])
    added = [o for o in current["objects"] if o.get("added_by")]
    carried = [{**copy.deepcopy(o), "added_by": renamed.get(o["added_by"], o["added_by"]), "used_by": [renamed[u] for u in o.get("used_by") or [] if u in renamed]} for o in added]
    own = list(new["objects"])
    new["objects"] = own + carried
    removed = {o["object"] for o in added if o["added_by"] not in kept_from}
    while True:
        read = removed & _names_read(new, "", removed)
        if not read:
            break
        removed -= read
    new["objects"] = own + [o for o in carried if o["object"] not in removed]
    if "added_imports" in current:
        new["added_imports"] = copy.deepcopy(current["added_imports"])
    if seat_form(current) != seat_form(written):
        new["revises"] = contract_digest(current)
    else:
        new = current
    verdict = contract_verdict(new)
    if verdict != "ok":
        return f"version:{verdict}", written, {}
    done = {
        "kept": kept,
        "changed": changed,
        "dropped": [qualname for seat, (qualname, _entry) in before.items() if seat not in after],
        "removed": [o["object"] for o in added if o["object"] in removed],
        "carried": [o["object"] for o in added if o["object"] not in removed],
    }
    return ("unchanged" if new is current else "revised"), new, done


# ── The contract writer's seat (docs/CODING.md, Author the form) ─────────────────────────────────────────────────────────
#
# One call reads the founder's instructions for a module, with its imports and globals as they stand, and writes the
# module's contract, held at decode time to its form (``contract_schema``, the ``contract-write`` cassette's one slot).
# One call per module, apart from every other authority's call (the founder, 2026-10-07: «Separate calls»). The seat is
# held by whoever is granted it (R1); when the lead holds it in session, the lead writes the JSON and ``check`` gates it.


def _given_verdict(imports: list, objects: list) -> str:
    """Are the imports and globals the seat is given to keep the module's own (pure)? ``ok``, or the first that is not:
    ``bad_given:imports[<i>]`` (not one import line) · ``bad_given:objects[<i>]`` (not a global object in the
    contract's form). Either is its caller's to fix, never the contract writer's."""
    for i, line in enumerate(imports):
        if _parse_import(line) is None:
            return f"bad_given:imports[{i}]"
    for i, given in enumerate(objects):
        if _kind(given) != "object" or not re.fullmatch(_IDENT, given["object"]) or _object_verdict(given, given["object"]) != "ok":
            return f"bad_given:objects[{i}]"
    return "ok"


def seat_verdict(written: object, path: str, imports: list, objects: list) -> str:
    """Is a contract the seat wrote one this module can take (pure)? ``ok``, or the first defect: an import or global it
    was given to keep that is not the module's own (``_given_verdict``: its caller's to fix) · the contract's own
    verdict (``contract_verdict``) · ``moved`` (another module's path) · ``dropped_import:<i>`` (an import the module
    holds is gone) · ``dropped_object:<name>`` (a global the module holds is gone, or its intent changed) ·
    ``filled:<qualname>`` (an outer implementation cell is already filled). A template can fix the AST scaffold
    and declare the remaining local implementation slots."""
    given = _given_verdict(imports, objects)
    if given != "ok":
        return given
    verdict = contract_verdict(written)
    if verdict != "ok" or not isinstance(written, dict):
        return verdict
    if written["path"] != path:
        return "moved"
    for i, line in enumerate(imports):
        if line not in written["imports"]:
            return f"dropped_import:{i}"
    held = {o["object"]: o.get("intent") for o in written["objects"]}
    for kept in objects:
        if held.get(kept["object"]) != kept["intent"]:
            return f"dropped_object:{kept['object']}"
    for qualname, kind, node, _lineage in elements(written):
        if (kind == "function" and (node.get("signature") is not None or node.get("code") is not None)) or (kind == "object" and node.get("value") is not None):
            return f"filled:{qualname}"
    return "ok"


def _seat_evidence(instructions: str, path: str, imports: list, objects: list, categories: dict, current: dict | None = None, handback: dict | None = None) -> dict:
    """What the contract writer reads (pure): one field, ``record``, the JSON text of one object, every value as data
    and no sentence of the harness's (FOUNDING_PROMPTS [13], [16]): his ``instructions``, the module's ``path`` and
    ``stem``, its ``imports`` and ``globals`` as they stand, and the two vocabularies its form is written in:
    ``categories`` (Wesker's operation categories, each with the syntax nodes it visits, as its caller read them from
    Wesker) and ``output_operators`` (each with what it rules out). A revision reads besides ``current``, the module's
    contract as it stands in the seat's form, and ``handback``, the hand-back record that found it wrong (the founder,
    2026-10-07, separation [7] and [10]); a first write reads ``null`` for each."""
    record = {
        "instructions": instructions,
        "path": path,
        "stem": PurePosixPath(path).stem,
        "imports": list(imports),
        "globals": list(objects),
        "current": seat_form(current) if current is not None else None,
        "handback": handback,
        "categories": categories,
        "output_operators": OUTPUT_OPERATORS,
    }
    return {"record": json.dumps(record, ensure_ascii=False, indent=1, default=str)}


def write_contract(
    instructions: str,
    path: str,
    model_key: str = DEFAULT_MODEL,
    imports: list | None = None,
    objects: list | None = None,
    chat: Callable | None = None,
    current: dict | None = None,
    handback: dict | None = None,
    categories: dict | None = None,
) -> tuple:
    """The contract writer's seat: one call, held to the seat's form (``contract_schema``) at decode time, the stored
    contract built from it (``seat_contract``) and judged by ``seat_verdict``. A revision gives it besides the
    module's contract as it stands and the hand-back record that found it wrong (``revise_contract``). What it reads is
    one record (``_seat_evidence``); ``categories`` is Wesker's categories for it, read from Wesker's own source when
    not given (``detective.wesker_categories``, resolved at call time). Returns ``(code, contract, outcome)``:
    ``written`` with the contract; ``unknown_model``, ``bad_given:…`` (what it is given to keep is not the module's
    own), or ``categories_unavailable:<code>`` (Wesker's categories could not be read), each before any call; the
    call's own ``call_<status>:<reason>`` (an
    abstention among them: the instructions do not determine a module); the build's own refusal
    (``combines_unknown:…``, ``combined_twice:…``, ``loop:…``, ``name_clash:…``) with the reply it refused; or the
    seat's verdict, with the contract it refused. ``chat`` stands in for the wire in tests."""
    model = MODELS.get(model_key)
    if model is None:
        return "unknown_model", None, None
    given = _given_verdict(imports or [], objects or [])
    if given != "ok":
        return given, None, None
    if categories is None:
        read = detective.wesker_categories(detective.engine())
        if isinstance(read, str):
            return f"categories_unavailable:{read}", None, None
        categories = read
    held = {**model, "timeout_s": model.get("timeout_s") or _DEFAULT_TIMEOUT_S}
    cassette = daemon._held(find_cassette("contract-write"), held, system="")
    evidence = _seat_evidence(instructions, path, imports or [], objects or [], categories, current, handback)
    out = invoke(cassette, evidence, {"contract": contract_schema()}, None, chat=chat)
    if out.status != "admitted" or "contract" not in out.values:
        return f"call_{out.status}:{out.reason}", None, out
    reply = out.values["contract"]
    status, written = seat_contract(reply)
    if status != "ok":
        return status, reply, out
    verdict = seat_verdict(written, path, imports or [], objects or [])
    return ("written" if verdict == "ok" else verdict), written, out


def revise_contract(
    instructions: str,
    current: dict,
    handback: dict,
    model_key: str = DEFAULT_MODEL,
    imports: list | None = None,
    objects: list | None = None,
    chat: Callable | None = None,
    categories: dict | None = None,
) -> tuple:
    """The receiver's ``contract_wrong`` through the contract writer's seat (R7; the founder, 2026-10-07, separation [7]
    and [10]): one call reads his instructions, the module's contract as it stands and the hand-back record that found
    it wrong, and writes the contract's next version, which ``revision`` assembles. Returns ``(code, contract, done,
    outcome)``: ``revised`` or ``unchanged`` with the next version and what each function became;
    ``bad_given:current:<verdict>`` (the contract as it stands is not one the harness can play) or
    ``bad_given:handback`` (no hand-back record naming its function), each before any call; the seat's own codes
    (``write_contract``), with what it refused; or ``revision``'s refusal, with the contract the seat wrote."""
    verdict = contract_verdict(current)
    if verdict != "ok":
        return f"bad_given:current:{verdict}", None, {}, None
    if not isinstance(handback, dict) or not isinstance(handback.get("function"), str):
        return "bad_given:handback", None, {}, None
    code, written, outcome = write_contract(instructions, current["path"], model_key, imports, objects, chat, current=current, handback=handback, categories=categories)
    if code != "written":
        return code, written, {}, outcome
    status, new, done = revision(current, written)
    return status, new, done, outcome


# ── What a play leaves for the line: its junction and its calibration rows (docs/ARCHITECTURE.md, The build) ─────────

_SIGMA_KEYS = ("total_mutants", "killed", "minimal_test_count")
# The order a function's junction hand-backs route in when it has several: premises missing, unconfirmed or in
# conflict go to the contract author first, since no reissue can repair them; a contradiction is reissued at once; an
# unreadable pin is the harness's; a record left unchecked, the founder's; a question waits for the teacher; a record
# the deciders could not tell, for the founder.
_JUNCTION_ORDER = (
    decisions.PREMISES_MISSING,
    decisions.PREMISES_UNCONFIRMED,
    decisions.INTENT_SPEC_CONFLICT,
    decisions.INTENT_CONTRADICTS,
    decisions.INTENT_UNREAD,
    decisions.INTENT_UNCHECKED,
    decisions.INTENT_NOT_ENTAILED,
    decisions.INTENT_CANNOT_TELL,
)
_CLEAR_VERDICTS = ("entailed", "outside_domain")
_CHECKED = ("checked", "nothing_to_check")  # junction.CHECKED: a judge call that left verdicts


def _step_payloads(unit: Path, verb: str) -> dict:
    """Every ``--json`` payload Detective printed for ``verb`` in a play folder, read back from the output the Detective
    phase keeps whole (``step_NN_<verb>.txt``, ``daemon.drive``), by the function's key in Detective
    (``<path>::<name>``), in the order they ran: ``{<key>: [payload, ...]}``. A step whose output does not begin with
    one JSON object naming its function is passed over."""
    steps = sorted((int(file.name.split("_")[1]), file) for file in unit.glob(f"step_*_{verb}.txt") if file.name.split("_")[1].isdigit())
    found: dict = {}
    for _number, file in steps:
        try:
            payload, _end = json.JSONDecoder().raw_decode(file.read_text().lstrip())
        except (OSError, ValueError):
            continue
        if isinstance(payload, dict) and isinstance(payload.get("function"), str):
            found.setdefault(payload["function"], []).append(payload)
    return found


def _sigma(payload: object) -> dict:
    """A function's measured σ from its final converge payload (pure): ``total_mutants``, ``killed`` and
    ``minimal_test_count``, each an int or ``None`` where the payload holds none."""
    held = payload if isinstance(payload, dict) else {}
    return {key: held[key] if isinstance(held.get(key), int) and not isinstance(held.get(key), bool) else None for key in _SIGMA_KEYS}


def _pin_file(outcome: object, out_dir: Path) -> str | None:
    """The test file Detective last wrote one function's pins into in this play, the last non-null ``written_path`` of
    its converge runs, relative to the play folder (both sides resolved); ``None`` when it wrote none (a converge can
    settle on the intent tests alone)."""
    run = _pin_write(outcome)
    if run is None:
        return None
    path = run["written_path"]
    try:
        return str(Path(path).resolve().relative_to(out_dir.resolve()))
    except ValueError:
        return path


def _pin_write(outcome: object) -> dict | None:
    """Find the last correctness run that actually wrote a pin in this play."""
    runs = outcome.get("runs") if isinstance(outcome, dict) else None
    return next((run for run in reversed(runs) if (
        isinstance(run, dict) and not run.get("taste")
        and isinstance(run.get("written_path"), str) and run["written_path"]
    )), None) if isinstance(runs, list) else None


def _first_handback(found: list) -> dict | None:
    """The hand-back a function is routed by when it has several (pure): the first in ``_JUNCTION_ORDER``, any other
    ending before them all (Detective's or the call's: a function that has one has no junction), the earlier of two
    with one ending; ``None`` for none."""
    def rank(handback: dict) -> int:
        ending = handback.get("ending")
        return _JUNCTION_ORDER.index(ending) + 1 if ending in _JUNCTION_ORDER else 0

    return min(found, key=rank) if found else None


def _junction_clear(junction: object) -> bool:
    """Whether a function's junction found nothing against its fill (pure): its check left verdicts (``checked`` or
    ``nothing_to_check``), it handed nothing back, and every record it read was judged ``entailed`` or
    ``outside_domain``. A function with no junction (no pins) is clear."""
    if not isinstance(junction, dict):
        return True
    if junction.get("check") not in _CHECKED:
        return False
    judged = junction.get("judged") if isinstance(junction.get("judged"), dict) else {}
    records = junction.get("records") if isinstance(junction.get("records"), list) else []
    verdicts = [(judged.get(r.get("id")) or {}).get("verdict") if isinstance(r, dict) else None for r in records]
    return not junction.get("handbacks") and all(verdict in _CLEAR_VERDICTS for verdict in verdicts)


def _fates(outcome: str, skipped: list, driven: object, junctions: dict, sigmas: dict) -> dict:
    """What became of each function a play reached, for its calibration rows (pure): ``{qualname: {"route", "ending",
    "sigma", "clear"}}``. A skipped function (``skipped``: ``<code>@<qualname>``): ``skipped`` under its own code. When
    the play wrote its module, each function Detective ran: its route and ending, or ``handback`` under the first of its
    junction hand-backs (``_first_handback``); ``sigma`` from its final converge (``sigmas``); ``clear`` from its
    junction (``_junction_clear``). A function in neither is left out: its row reads ``skipped`` under the play's
    outcome."""
    blank = {key: None for key in _SIGMA_KEYS}
    fates = {name: {"route": "skipped", "ending": code, "sigma": blank, "clear": False} for code, _, name in (s.partition("@") for s in skipped)}
    functions = driven.get("functions") if outcome == "written" and isinstance(driven, dict) else None
    for qualname, result in (functions or {}).items():
        junction = junctions.get(qualname)
        handed = _first_handback((junction or {}).get("handbacks") or [])
        route, ending = ("handback", handed["ending"]) if handed else (result.get("route"), result.get("ending"))
        fates[qualname] = {"route": route, "ending": ending, "sigma": sigmas.get(qualname, blank), "clear": _junction_clear(junction)}
    return fates


def _calibration_rows(model_key: str, calls: list, fates: dict, outcome: str, references: dict | None = None) -> list:
    """One calibration row per write call, in the order the calls were made and logged (``harvest.py``, ``row``; pure):
    the call's own fields from its ``calls.jsonl`` record (its form, score and prompt size from its budget, its tokens and
    done reason from its telemetry, its fill code: ``transport`` for a call that never answered), and what became of its
    function (``_fates``; ``skipped`` under ``outcome`` for a function Detective never ran). ``correct``: this call's
    own reply was filled, its function routed ``done``, and its junction is clear.

    Two σ, two quantities. ``sigma`` is Detective's measure of the code the model wrote, under the suite the line built
    for it, from the function's final converge. ``sigma_reference`` is σ of P, the program the premises define,
    measured before the call (``sigma.measure``, from ``references``: ``{qualname: measured}``), an int or None when
    unmeasured, with ``sigma_regime``, the samples it was measured on (None when unmeasured): σ of two regimes is never
    compared. The route reads only these two. ``route_by`` says what decided the call's route: ``sigma``, or ``form``
    when σ of P was unmeasured. Source bridges route by their own shape and checked-point eligibility."""
    rows = []
    for entry in calls:
        report, telemetry = entry.get("write_budget") or {}, entry.get("telemetry") or {}
        fate = fates.get(entry["qualname"]) or {"route": "skipped", "ending": outcome, "sigma": {key: None for key in _SIGMA_KEYS}, "clear": False}
        reference = (references or {}).get(entry["qualname"]) or {}
        source_seat = "source_repair" in entry or "source_expression" in entry
        if source_seat:
            # The outer AST route measured the intended program. The source
            # bridge selected its own seat by shape and checked points.
            reference = {}
        measured = reference.get("sigma") if isinstance(reference.get("sigma"), int) and not isinstance(reference.get("sigma"), bool) else None
        regime = reference.get("regime") if measured is not None else None
        code = "transport" if "transport" in entry else entry.get("fill", "")
        rows.append(
            {
                "model": model_key,
                "form": report.get("form"),
                "qualname": entry["qualname"],
                "score": report.get("score"),
                "prompt_chars": report.get("prompt_chars"),
                "thinking": report.get("thinking"),
                "output_tokens": telemetry.get("output_tokens"),
                "prompt_tokens": telemetry.get("prompt_tokens"),
                "done_reason": telemetry.get("done_reason"),
                "fill": code,
                "route": fate["route"],
                "ending": fate["ending"],
                "sigma": fate["sigma"],
                "sigma_reference": measured,
                "sigma_regime": regime,
                "route_by": "source_eligibility" if source_seat else "form" if measured is None else "sigma",
                "correct": code == "filled" and fate["route"] == "done" and fate["clear"],
            }
        )
    return rows


def _learning_context(plan: dict) -> dict:
    """Bound writer display, never the full ledger's applicability or saved evidence.

    Keep at most 32 complete call mappings within 4096 characters and 32 distinct
    residual codes. Oversized mappings remain in learning.json, not truncated into
    a different call. Guidance above 4096 characters is omitted whole, with its
    size recorded; the bounded mappings remain visible beside that notice.
    """
    mappings, size = [], 0
    constraints = plan.get("constraints", [])
    for mapping in constraints:
        encoded = json.dumps(mapping, ensure_ascii=False)
        if len(mappings) < 32 and size + len(encoded) <= 4096:
            mappings.append(mapping)
            size += len(encoded)
    residuals = list(dict.fromkeys(item["code"] for item in plan.get("residuals", []) if isinstance(item, dict) and isinstance(item.get("code"), str)))
    guidance = plan.get("guidance", "")
    omitted_guidance = len(guidance) if len(guidance) > 4096 else 0
    return {
        "guidance": "Detailed guidance is retained in learning.json; complete mapped points follow." if omitted_guidance else guidance,
        "constraints": mappings,
        "residuals": residuals[:32], "family": plan.get("family"),
        "omitted_constraints": len(constraints) - len(mappings),
        "omitted_residuals": max(0, len(residuals) - 32),
        "omitted_guidance_characters": omitted_guidance,
    }


def play(
    contract_path: Path,
    out_dir: Path,
    model_key: str = DEFAULT_MODEL,
    chat: Callable | None = None,
    runner: Callable | None = None,
    contract_writer: str | None = None,
    admission: str | None = None,
    *,
    excluded: tuple = (),
    repairs: dict | None = None,
    learning_memory: dict | None = None,
    learning_budget: int = 0,
    compact_writer: bool = False,
    source_expressions: bool = False,
    expression_retries: dict | None = None,
) -> dict:
    """Play a contract through the model: one call per unwritten function, bottom-up, each answer filled into the
    contract, and the contract saved after every call (``out_dir/contract.json``: a run started from it asks only for
    what is still unwritten; a written cell is never asked again). A call that fails skips that function alone and the
    run goes on (the founder, 2026-10-06: «Skip just the failed function»). When every function is written, the module
    and its intent tests are written under ``out_dir``, and Detective runs on them there in the contract's typed order,
    the harness following Detective's own record (``daemon.drive``; its records and endings are the record's
    ``detective``), and every test Detective asks for written as Detective rendered it (``write_asked_test``). Each
    function Detective brings to done is read at its junction (``junction.run``, its pin file the one its converge
    wrote): its record is ``junction[<qualname>]`` and its hand-backs join the routed ones.

    The write calibration is the profile's merged with the shipped measurements (``budget.profile_calibration``; one
    that cannot be read refuses the run as ``budget_calibration:<code>``). Before a function's first call, σ of its
    reference is measured (``sigma.measure``, kept in ``RUN/sigma.json`` by the restatement digest; not measured when a
    ``runner`` stands in for Detective). A function is not asked when the model has measurably never completed one at
    least as hard in its form (``budget.route`` with that σ, or by its form alone when σ is unmeasured: ``decompose``). A
    reply truncated at its allowance is asked once more with a larger one (``_ask``), and a second truncation is
    ``reply_budget``. A reply identical to one the line already rejected for the function (its repair's ``rejected``)
    is refused as ``bad_reply:repeated`` before it is filled. Every write call is logged whole in
    ``out_dir/calls.jsonl``: its weight, the request exactly as sent, the raw reply, the telemetry, the fill's code; and
    each has its calibration row, in the same order, in ``out_dir/calibration.jsonl`` (``harvest.py``), completed once
    Detective and the junction have read its function. Each ending the phase hands back is written to
    ``out_dir/handbacks.jsonl``, routed to its receivers (``handbacks``). A stop before Detective carries the skipped
    function and its call evidence, or the folder's refusal when no function was reached. A checked contract is saved
    even if it was already filled, so a receiver can replay from the run folder.

    ``learning_memory`` is an optional shared mutable ledger: validate it before creating output, then update that
    same dict in place so later functions and line rounds receive newly resolved points. None creates a fresh ledger.
    ``learning_budget`` is an integer from 0 to 8, default 0, for new finite-family questions per open function;
    retained constraints always apply. ``learning.json`` saves full plans and actual reply checks, and
    ``learning-memory.json`` saves the resulting ledger. Only a freshly rejudged contradiction refuses a valid fill
    as ``learning:contradicts``. Unresolved checks preserve their residuals and leave certification to Detective.
    A line-authorized expression retry can spend this play's ordinary writer seat after a native repeat of a checked candidate.

    Returns the run's record, written to ``out_dir/play.json``. Its ``grant`` names who holds each authority for the
    unit (R1): the code writer is the model; the contract writer and admission are recorded as the caller gives them,
    ``None`` when not given. Its ``outcome`` is ``written``; ``incomplete``, with ``skipped`` naming each skipped
    function as ``<code>@<qualname>`` (``transport``, ``unparseable``, ``reply_budget``, ``decompose``,
    ``over_capacity``, ``bad_reply:…``); or the code that refused the run before any call. Its ``done`` is ``True`` only
    when the module was written, the folder's setup routes ``done``, every function of the contract routes ``done``
    (``decisions.admission_bar`` gives ``pass`` over the play's own routes), and every junction's check left verdicts
    and handed nothing back (a failed check with nothing handed back is handed back ``intent:unchecked``); any other
    ending records ``False``. Its ``sandbox`` is ``detective.sandbox_state()``, whether Detective's runs are contained. ``chat`` stands in for the wire in tests, and ``runner`` for Detective's CLI.
    """
    from . import (
        learning,
        learning_questions,
        premises,
        writer_expression,
        writer_repair,
        writer_source,
    )

    if type(learning_budget) is not int or not 0 <= learning_budget <= 8:
        return {"outcome": "learning_budget_invalid", "done": False, "skipped": [], "exit_code": 2}
    try:
        learned = learning.validate(learning.empty() if learning_memory is None else learning_memory)
    except ValueError:
        return {"outcome": "learning_memory_invalid", "done": False, "skipped": [], "exit_code": 2}
    if learning_memory is not None:
        learning_memory.clear()
        learning_memory.update(learned)
        learned = learning_memory
    out_dir.mkdir(parents=True, exist_ok=True)
    grant = {"contract_writer": contract_writer, "code_writer": model_key, "admission": admission}
    record: dict = {"contract": str(contract_path), "model": model_key, "grant": grant, "out": str(out_dir), "sandbox": detective.sandbox_state(), "calls": 0, "skipped": [], "outcome": "", "done": False}
    record["learning"] = {"budget": learning_budget, "plans": {}, "checks": {}, "memory": str(out_dir / "learning-memory.json")}
    routed: list = []
    calls: list = []  # every write call's calls.jsonl record, in order: the calibration rows' source
    references: dict = {}  # each called function's σ of its reference (sigma.measure), measured before its call
    targets: dict = {}  # each function's key in Detective, once the contract is read

    def hand_back(qualname: str, ending: str, evidence: dict | None = None) -> None:
        routed.append(
            {
                "function": qualname,
                "ending": ending,
                "decision": None,
                "doctor": None,
                "receivers": decisions.handback_receivers(ending),
                "decisions": list(decisions.RECEIVER_DECISIONS),
                "evidence": evidence,
            }
        )

    def skip(qualname: str, ending: str, evidence: dict | None = None) -> None:
        record["skipped"].append(f"{ending}@{qualname}")
        hand_back(qualname, ending, evidence)

    def finish(outcome: str) -> dict:
        if outcome != "written" and not routed:
            hand_back("", outcome)
        (out_dir / "handbacks.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in routed))
        record["outcome"] = outcome
        if outcome == "written":
            driven = record["detective"]
            classes = [driven["setup"]["class"], *(item["class"] for item in driven["functions"].values())]
            exit_code = decisions.possession_exit(classes)
            record["exit_code"] = 3 if exit_code == 0 and not record["done"] else exit_code
        else:
            record["exit_code"] = 1 if outcome == "incomplete" else 2
        if calls:
            converged = _step_payloads(out_dir, "converge") if outcome == "written" else {}
            sigmas = {q: _sigma(converged[key][-1]) for q, key in targets.items() if key in converged}
            fates = _fates(outcome, record["skipped"], record.get("detective"), record.get("junction") or {}, sigmas)
            rows = _calibration_rows(model_key, calls, fates, outcome, references)
            (out_dir / "calibration.jsonl").write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))
        (out_dir / "learning-memory.json").write_text(json.dumps(learned, indent=1, ensure_ascii=False))
        (out_dir / "learning.json").write_text(json.dumps(record["learning"], indent=1, ensure_ascii=False))
        (out_dir / "play.json").write_text(json.dumps(record, indent=1, ensure_ascii=False))
        return record

    try:
        contract = json.loads(contract_path.read_text())
    except (OSError, ValueError):
        return finish("unreadable")
    verdict = contract_verdict(contract)
    if verdict != "ok":
        return finish(verdict)
    if PUBLIC_AUTHORITY_PENDING in contract:
        record[PUBLIC_AUTHORITY_PENDING] = contract[PUBLIC_AUTHORITY_PENDING]
    profile = MODELS.get(model_key)
    if profile is None:
        return finish("unknown_model")
    # The write calibration is the profile's merged with the shipped measurements; σ-routing reads the profile itself.
    calibration = budget.profile_calibration(model_key, profile)
    if isinstance(calibration, str):
        return finish(f"budget_calibration:{calibration}")
    model = {**profile, "write_calibration": calibration}
    snapshot = out_dir / "contract.json"
    snapshot.write_text(json.dumps(contract, indent=1, ensure_ascii=False))
    targets.update((qualname, key) for qualname, key in detective_targets(contract))
    api = wire.resolve_api(model["api"])
    endpoint = wire.resolve_endpoint(api, model.get("endpoint") or "")
    send = chat or wire.chat
    timeout_s = model.get("timeout_s") or _DEFAULT_TIMEOUT_S
    for qualname in call_order(contract):
        node = _find(contract, qualname)[0]
        if qualname in excluded:
            if node["code"] is None or node["signature"] is None:
                skip(qualname, "excluded_unfilled")
            continue
        if learned["rules"]:
            conflicts = premises.conflicts_at_calls(contract, qualname, learning.points(learned, contract, qualname))
            if conflicts:
                skip(qualname, decisions.INTENT_SPEC_CONFLICT, {"conflicts": conflicts})
                continue
        if node.get("signature") is not None and node.get("code") is not None:
            continue  # written: a filled cell is never asked again
        form = _reply_form(node.get("ast_template"))
        # σ of the function's reference (P), measured before its first call and kept in RUN/sigma.json; a runner standing
        # in for Detective cannot measure it, so the form decides then. Imported here, as sigma reads premises.
        from . import sigma

        references[qualname] = sigma.measure(contract, qualname, cache=sigma.cache_path(out_dir)) if runner is None else {"sigma": None, "why": sigma.STAND_IN, "digest": None, "regime": None}
        measured, regime = references[qualname]["sigma"], references[qualname].get("regime")
        # What the budget receipt may say about σ of this function's reference: a measured count, or unavailable. The
        # structural score that sizes the call is never reported as σ.
        standing = {
            "standing": "measured" if isinstance(measured, int) and not isinstance(measured, bool) else "unavailable",
            "sigma": measured, "regime": regime, "why": references[qualname].get("why"),
        }
        if budget.route(model_key, profile, form, sigma=measured, regime=regime) == "decompose":  # measured never to complete: no call is made
            evidence = {"form": form, "sigma_reference": measured, "sigma_regime": regime, "route_by": "form" if measured is None else "sigma", "why": references[qualname]["why"]}
            skip(qualname, decisions.DECOMPOSE, evidence)
            continue
        repair = (repairs or {}).get(qualname)
        if repair and repair.get("basis") and repair["basis"] != contract_digest(contract):
            repair = None  # a changed dependency or premise reopens old exclusions
        previously_rejected = {repair_memory.candidate_key(item) for item in (repair or {}).get("rejected", ())}
        planned = learning_questions.plan(contract, qualname, learned, budget=learning_budget, rejected=(repair or {}).get("rejected", ()))
        record["learning"]["plans"][qualname] = {key: value for key, value in planned.items() if key != "memory"}
        if planned.get("memory") is None:
            skip(qualname, "learning:unavailable", {"learning": record["learning"]["plans"][qualname]})
            continue
        updated_memory = learning.validate(planned["memory"])
        learned.clear()
        learned.update(updated_memory)
        rejected = list((repair or {}).get("rejected", ()))
        keys = {repair_memory.candidate_key(item) for item in rejected}
        for item in planned.get("rejected", []):
            key = repair_memory.candidate_key(item)
            if key not in keys:
                rejected.append(item)
                keys.add(key)
        if rejected or planned.get("constraints") or planned.get("question_count"):
            repair = {**(repair or {}), "rejected": rejected}
            if planned.get("constraints") or planned.get("question_count"):
                repair["learning"] = _learning_context(planned)
        brief = None
        if compact_writer and repair and repair.get("ending"):
            template = node.get("ast_template") or {}
            brief = writer_repair.capture(out_dir, repair, template.get("holes") or {})
        request = call_payload(contract, qualname, model, api, repair, writer_brief=brief, program_sigma=standing)
        if request == "written":
            continue
        if isinstance(request, str):
            skip(qualname, request)
            continue
        entries, reply, code = [], None, ""
        source_plan = writer_source.plan(contract, qualname, model, api, brief, request,
                                         source_history=(repair or {}).get("source_history", ()))
        if source_plan["code"] == "writer_source:ready":
            source_entry, reply = writer_source.attempt(send, endpoint, api, timeout_s, contract, qualname, source_plan,
                                                        previously_rejected)
            entries.append(source_entry)
            if reply is None:
                source_basis = contract_digest(contract)
                if writer_source.history_row(source_entry, source_basis, qualname) is not None:
                    source_entry["source_basis"] = source_basis
                source_result = source_entry["source_repair"]
                if source_result["code"] == "writer_source:contradicts":
                    rejected_reply = source_result["typed_reply"]
                    previously_rejected.add(repair_memory.candidate_key(rejected_reply))
                    repair = {**(repair or {}), "rejected": [*rejected, rejected_reply]}
                brief = {**brief, "source_repair": writer_source.feedback(source_entry, source_basis, out_dir.name)}
                request = call_payload(contract, qualname, model, api, repair, writer_brief=brief, program_sigma=standing)
        automatic = None if source_expressions else (expression_retries or {}).get(qualname)
        automatic_refused = False
        if reply is None and (source_expressions or automatic) and isinstance(request, dict):
            expression_repair = repair if (repair or {}).get("ending") else None
            expression = writer_expression.plan(
                contract, qualname, model, api, request, repair=expression_repair, retry=automatic,
            )
            if expression["code"] == writer_expression.READY:
                expression_entry, reply = writer_expression.attempt(
                    send, endpoint, api, timeout_s, contract, qualname, expression, previously_rejected,
                )
                entries.append(expression_entry)
                if automatic:
                    expression_entry["automatic_expression_retry"] = automatic["repeat"]
                    automatic_refused = reply is None
                if reply is None and expression_repair is not None:
                    feedback = writer_expression.feedback(expression_entry, contract_digest(contract), out_dir.name)
                    repair = {**expression_repair, "expression_attempt": feedback}
                    if feedback["standing"] == "fresh_contradiction":
                        expression_entry["expression_basis"] = feedback["basis"]
                        rejected_reply = expression_entry["source_expression"]["typed_reply"]
                        previously_rejected.add(repair_memory.candidate_key(rejected_reply))
                        repair["rejected"] = [*rejected, rejected_reply]
                    if automatic_refused:
                        code = expression_entry["fill"]
                    else:
                        if brief is not None:
                            brief = writer_repair.capture(out_dir, repair, (node.get("ast_template") or {}).get("holes") or {})
                        request = call_payload(contract, qualname, model, api, repair, writer_brief=brief, program_sigma=standing)
        if reply is None and not automatic_refused:
            if isinstance(request, str):
                code = request
            else:
                ast_entries, reply, code = _ask(send, endpoint, api, timeout_s, contract, qualname, model, repair, request,
                                               writer_brief=brief)
                entries.extend(ast_entries)
            if brief and brief.get("source_repair") and entries:
                entries[-1]["prior_source_repair"] = brief["source_repair"]
        record["calls"] += sum(1 for entry in entries if "transport" not in entry)
        if reply is not None:
            identity = repair_memory.candidate_key(reply)
            if identity in previously_rejected:
                code = decisions.REPEATED  # refused before fill, so before Detective
                if "source_expression" not in entries[-1] and "source_repair" not in entries[-1]:
                    repeated = {"basis": contract_digest(contract), "candidate_key": identity, "round": str(out_dir)}
                    entries[-1]["native_repeat"] = repeated
                    record.setdefault("native_repeats", {})[qualname] = repeated
            else:
                code, proposed = fill(contract, qualname, reply)
                if code == "filled":
                    checked = learning.check(learned, contract, qualname, reply)
                    record["learning"]["checks"][qualname] = checked
                    entries[-1]["learning"] = checked
                    if checked["status"] == "contradicts":
                        record["learning"].setdefault("check_bases", {})[qualname] = copy.deepcopy(contract)
                        code = "learning:contradicts"
                    else:
                        contract = proposed
            entries[-1]["fill"] = code
        for entry in entries:
            _log(out_dir, entry)
        calls.extend(entries)
        if code != "filled":
            skip(qualname, code, entries[-1] if entries else None)
            continue
        snapshot.write_text(json.dumps(contract, indent=1, ensure_ascii=False))
    if record["skipped"]:
        return finish("incomplete")
    status, source = render_module(contract)
    if status != "ok":
        return finish(status)
    module_path = out_dir / contract["path"]
    module_path.parent.mkdir(parents=True, exist_ok=True)
    module_path.write_text(source)
    status, tests = render_tests(contract)
    if status != "ok":
        return finish(status)
    test_path = out_dir / "tests" / f"test_{module_path.stem}.py"
    test_path.parent.mkdir(parents=True, exist_ok=True)
    test_path.write_text(tests)
    # The contract's minimum read against the code it got: each coverage line whose Wesker category the written body
    # holds no node of, per function — information for the audit, never a gate.
    record["coverage"] = {q: coverage_gaps(contract, q) for q in call_order(contract)}
    held = {**model, "timeout_s": model.get("timeout_s") or _DEFAULT_TIMEOUT_S}

    def write_test(_qualname: str, tests: list) -> str:
        return write_asked_test(contract, tests, out_dir)

    judged = {q: judge_contract(contract, q) for q in call_order(contract)}
    record["detective"] = daemon.drive(
        out_dir,
        contract["path"],
        contract["detective"],
        [target for target in detective_targets(contract) if target[0] not in excluded],
        held,
        chat=chat,
        runner=runner,
        write_test=write_test,
        coverage=record["coverage"],
        contracts=judged,
    )
    routed.extend(handbacks(record["detective"]))
    # Each function Detective brought to done is read at its junction: its pins against its intent. Imported here, as
    # the junction reads this module's own readings.
    from . import junction

    record["junction"] = {}
    for qualname, outcome in record["detective"]["functions"].items():
        pin_file = _pin_file(outcome, out_dir) if outcome.get("route") == "done" else None
        if pin_file is None:
            continue
        read = junction.run(out_dir, contract, qualname, pin_file, model_key)
        record["junction"][qualname] = read
        for found in read.get("handbacks") or []:
            hand_back(found["function"], found["ending"], found.get("evidence"))
        if read.get("check") not in junction.CHECKED and not read.get("handbacks"):
            hand_back(qualname, decisions.INTENT_UNCHECKED, {"check": read.get("check")})  # no verdict passes nothing
    setup = {key: record["detective"]["setup"].get(key) for key in ("route", "ending")}
    routes = {q: {key: f.get(key) for key in ("route", "ending")} for q, f in record["detective"]["functions"].items()}
    passed = decisions.admission_bar("written", setup, routes, call_order(contract)) == "pass"
    record["done"] = passed and all(read.get("check") in junction.CHECKED and not read.get("handbacks") for read in record["junction"].values())
    return finish("written")


def _seat_mode(path: object, current: object, handback: object, function: object) -> str:
    """Which operation a ``contract-write`` command line asks for (pure): ``write``, a first write (``--path`` alone) ·
    ``revise``, a revision (``--current`` with ``--handback`` and ``--function``) · ``mixed``, anything else."""
    if path is None and current is not None and handback is not None and function is not None:
        return "revise"
    if path is not None and current is None and handback is None and function is None:
        return "write"
    return "mixed"


def _revise_command(instructions: str, current_path: Path, handbacks_path: Path, function: str, out: Path, model_key: str) -> int:
    """``contract-write INSTRUCTIONS --current CONTRACT --handback HANDBACKS --function QUALNAME --out NEXT``: the
    receiver's ``contract_wrong`` through the seat (``revise_contract``). The next version lands at ``NEXT``, recorded in
    ``NEXT.revision.json`` with the decision, the contract it came from, the hand-back and what each function became; a
    refusal lands beside it, named refused. Exit codes: 0 revised · 1 unchanged (the receiver's again), or a refusal
    with what it refused · 2 unreadable, no hand-back for the function, refused before any call, or a failed call."""
    try:
        current = json.loads(current_path.read_text())
        records = [json.loads(line) for line in handbacks_path.read_text().splitlines() if line.strip()]
    except (OSError, ValueError):
        print("unreadable")
        return 2
    record = next((r for r in records if isinstance(r, dict) and r.get("function") == function), None)
    if record is None:
        print("unknown_handback")
        return 2
    code, new, done, _outcome = revise_contract(instructions, current, record, model_key)
    print(code)
    if code in ("revised", "unchanged"):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(new, indent=1, ensure_ascii=False))
        sidecar = {"decision": "contract_wrong", "function": function, "from": str(current_path.resolve()), "handback": record, **done}
        Path(f"{out}.revision.json").write_text(json.dumps(sidecar, indent=1, ensure_ascii=False, default=str))
        for key in ("kept", "changed", "dropped", "removed", "carried"):
            for name in done[key]:
                print(f"  {key} {name}")
        return 0 if code == "revised" else 1
    if new is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        Path(f"{out}.refused.json").write_text(json.dumps(new, indent=1, ensure_ascii=False))
        return 1
    return 2


def _authoring_slips(built: dict, *, check_scaffolds: bool = True) -> list:
    """The authoring gate's findings that are the contract author's to correct before any code
    (``premises.authoring_gate``, docs/ARCHITECTURE.md, The build, item 8): premises that do not compile, fail an
    intent test, leave a region of the domain undecided or overlap. A function's premises missing or awaiting the
    teacher's confirmation are states, not slips: ``premises`` shows them and the line escalates them.
    When check_scaffolds is True, a freshly derived fixed-prefix contradiction also
    refuses the construction before generation. Unknown applicability adds no slip.
    Design reads parent authority with this check disabled so an incompatible old
    construction can be replaced; the proposed replacement is checked normally."""
    from . import premises

    findings = [f for f in premises.authoring_gate(built) if f["code"] not in (premises.MISSING, premises.UNCONFIRMED)]
    if check_scaffolds:
        from . import scaffold_applicability

        for name, kind, node, _lineage in elements(built):
            if kind != "function" or not isinstance(node.get("ast_template"), dict):
                continue
            reading = scaffold_applicability.assess(built, name, node["ast_template"])
            if reading["status"] == "ruled_out":
                findings.append({"function": name, "code": reading["code"],
                                 "detail": json.dumps(reading, ensure_ascii=False, sort_keys=True)})
    return findings


def _slip_line(slip: dict) -> str:
    """One authoring slip as the commands print it: its code, its function and the first line of its detail."""
    first = (slip.get("detail") or "").splitlines()[:1]
    return f"{slip['code']}\t{slip['function']}\t{''.join(first)}"


def _seat_command(form_path: Path, out: Path, revises: Path | None = None) -> int:
    """``seat FORM --out CONTRACT``: a contract its driver writes (the founder, 2026-10-08: an outline to clean, pinned
    code). ``FORM`` is the contract writer's form (``contract_schema``, the shape the ``contract-write`` seat holds a
    model to), written by whoever holds the contract authority: a person, or the model driving the line. No model,
    Detective or Wesker is touched: ``seat_contract`` builds the stored contract and ``seat_verdict`` judges it. On
    ``ok`` the contract lands at ``CONTRACT`` and ``seated`` is printed, then each function in call order with its
    weight, as ``check`` prints them. A refusal prints its code and keeps what it refused in ``CONTRACT.refused.json``
    (the form, when the build refused it; the built contract, when the verdict did), and ``CONTRACT`` is not written.
    A contract whose premises the authoring gate finds slips in (``_authoring_slips``: they fail an intent test, leave
    a region undecided, overlap or do not compile) is refused as ``authoring``, each slip printed beneath it; the gate
    runs the intent tests against the premises' own reference inside the sandbox, never written code.
    Exit codes: 0 seated · 1 refused · 2 ``unreadable`` (``FORM`` cannot be read as JSON; nothing is written)."""
    try:
        form = json.loads(form_path.read_text())
    except (OSError, ValueError):
        print("unreadable")
        return 2
    code, written = seat_contract(form)
    refused, slips = form, []
    if code == "ok":
        path = written["path"] if isinstance(written, dict) and isinstance(written.get("path"), str) else ""
        code, refused = seat_verdict(written, path, [], []), written
    if code == "ok" and revises is not None:
        try:
            current = json.loads(revises.read_text())
        except (OSError, ValueError):
            print("unreadable_revision_base")
            return 2
        code, written, _details = revision(current, written)
        if code == "unchanged":
            print(code)
            return 1
        refused = written
        if code == "revised":
            code = "ok"
    if code == "ok":
        slips = _authoring_slips(written)
        code, refused = ("authoring", written) if slips else (code, refused)
    out.parent.mkdir(parents=True, exist_ok=True)
    if code != "ok":
        print(code)
        for slip in slips:
            print(f"  {_slip_line(slip)}")
        Path(f"{out}.refused.json").write_text(json.dumps(refused, indent=1, ensure_ascii=False))
        return 1
    out.write_text(json.dumps(written, indent=1, ensure_ascii=False))
    print("seated")
    for qualname in call_order(written):
        print(f"{qualname}\tweight={call_weight(call_context(written, qualname))}")
    return 0


def _confirmer_args(args: argparse.Namespace) -> tuple:
    """The confirmer ``premises --confirm`` names, read from its flags (pure): ``("", identity)``, ``("", None)``
    without ``--confirm``, or ``(<usage error>, None)``. ``--confirm`` takes ``--by``, ``--kind`` and ``--call``, and
    ``--model`` exactly when the kind is ``model``; none of them is given without ``--confirm``."""
    given = {"--by": args.by, "--kind": args.kind, "--model": args.confirmer_model, "--call": args.call}
    if not args.confirm:
        named = [flag for flag, value in given.items() if value is not None]
        return (f"{', '.join(named)}: only with --confirm", None) if named else ("", None)
    missing = [flag for flag in ("--by", "--kind", "--call") if given[flag] is None]
    if missing:
        return f"--confirm takes --by WHO --kind person|model [--model M] --call ID: {', '.join(missing)} missing", None
    if (args.kind == "model") != (args.confirmer_model is not None):
        return "--model M names the confirming model: given exactly when --kind is model", None
    return "", {"kind": args.kind, "model": args.confirmer_model, "call": args.call}


def main(argv: list | None = None) -> int:
    """``check CONTRACT`` (the verdict, then each call in order with its weight as the contract stands) ·
    ``seat FORM --out CONTRACT`` (a contract its driver writes, built from the contract writer's form and judged with
    no model call: the contract seated, or its refusal with what it refused in ``CONTRACT.refused.json``;
    ``_seat_command``) ·
    ``request CONTRACT FUNCTION`` (the exact request one call would send; nothing is sent) ·
    ``play CONTRACT --out DIR [--contract-writer WHO] [--admission WHO]`` · ``reissue CONTRACT FUNCTION --out DIR``
    (the receiver's ``code_wrong``: the next version in ``DIR/contract.json``, recorded in ``DIR/reissue.json``) ·
    ``contract-write INSTRUCTIONS --path MODULE.py --out CONTRACT`` (the contract writer's seat, one call: the
    contract written, or the seat's refusal with what it refused in ``CONTRACT.refused.json``) ·
    ``contract-write INSTRUCTIONS --current CONTRACT --handback HANDBACKS --function QUALNAME --out NEXT`` (the
    receiver's ``contract_wrong``: the next version, recorded in ``NEXT.revision.json``; ``_revise_command``) ·
    ``line CONTRACT --out RUN [--target REPO]`` (the whole cycle; prints its DO THIS block, ``line.do_this``) ·
    ``answer CONTRACT QUESTIONS ANSWERS --out NEXT`` (the teacher's answers written into the next revision) ·
    ``calibrate RUN... [--write]`` (the measured calibration rows; ``--write`` merges them into the shipped data) ·
    ``harvest RUN... --out FILE`` (the verified request and fill pairs, as the learner's curriculum) ·
    ``premises CONTRACT [--confirm --by WHO --kind person|model [--model M] --call ID] [--out NEXT]`` (each function's
    premises restated, their state and the authoring gate's findings; confirmed with ``--confirm`` by a confirmer
    independent of their recorded author, never the author's own call: ``premises.premises_command``). ``seat``
    refuses, and ``check`` exits 1 on, a contract whose premises hold an authoring slip (``_authoring_slips``). Exit
    codes: 0 written, and every function's ending is clean, or reissued, or a contract written, revised or seated · 1
    incomplete (each skipped function is printed), a function handed back, a contract the seat refused (a form
    ``seat`` refused among them), or a revision that changed nothing · 2 refused before any call (an unreadable file
    among them), a failed call, or the world is wrong for Detective · 3 an ending
    that could not be trusted (``decisions.possession_exit``). Each
    function's ending is printed with its class: Detective's own code (``audit:fix_failing_test``), or the harness code
    that ended its run."""
    parser = argparse.ArgumentParser(prog="uroboros", description="Write a module from its contract, one function per model call.")
    parser.add_argument("--model", choices=sorted(MODELS))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("schema", help="print the JSON schema for the contract author")
    commands.add_parser("check").add_argument("contract")
    request = commands.add_parser("request")
    request.add_argument("contract")
    request.add_argument("function")
    request.add_argument("--source-expressions", action="store_true", help="preview the eligible first Python expression request")
    run = commands.add_parser("play")
    run.add_argument("contract")
    run.add_argument("--out", required=True)
    run.add_argument("--contract-writer", default=None, help="who holds the contract authority for this unit (recorded only)")
    run.add_argument("--admission", default=None, help="who holds admission for this unit (recorded only)")
    run.add_argument("--learning-memory", help="apply retained exact distinctions from this learning ledger")
    run.add_argument("--learning-budget", type=int, default=0, choices=range(9))
    again = commands.add_parser("reissue")
    again.add_argument("contract")
    again.add_argument("function")
    again.add_argument("--out", required=True)
    seat = commands.add_parser("contract-write")
    seat.add_argument("instructions", help="a text file: the instructions for the module")
    target = seat.add_mutually_exclusive_group(required=True)
    target.add_argument("--path", help="a first write: the module's path, as the contract names it")
    target.add_argument("--current", help="a revision: the module's contract as it stands")
    seat.add_argument("--handback", help="a revision: the hand-back records its play wrote (handbacks.jsonl)")
    seat.add_argument("--function", help="a revision: the function whose hand-back was decided contract_wrong")
    seat.add_argument("--out", required=True, help="where the contract is written")
    line = commands.add_parser("line")
    line.add_argument("contract")
    line.add_argument("--mode", choices=("local", "escalate"), default="local")
    line.add_argument("--ceiling", type=int, default=2)
    line.add_argument("--out", required=True)
    line.add_argument("--contract-writer", default=None)
    line.add_argument("--target", help="admit the completed unit into this repository")
    from .line import REPAIR_RENDERS

    line.add_argument("--repair-render", choices=REPAIR_RENDERS, default="record")
    line.add_argument("--source-expressions", action="store_true", help="offer eligible first fills and witnessed repairs as Python expressions")
    line.add_argument("--inquiry-budget", type=int, default=0, choices=range(9), help="bounded compiler/runtime inquiry calls per repair")
    line.add_argument("--taste", action="store_true", help="investigate optional form improvements after behavioral admission")
    line.add_argument("--repair-memory", help="reuse matching evidence from an earlier run's repair-memory.json")
    line.add_argument("--learning-memory", help="apply retained exact distinctions from this learning ledger")
    line.add_argument("--learning-budget", type=int, default=0, choices=range(9), help="new finite-family learning questions per open function; applicable retained constraints still apply at zero")
    from . import project

    project.configure_parser(commands.add_parser("project", help="run or resume bounded construction revisions under a fixed module contract"))
    build_parser = commands.add_parser("build", help="derive and confirm a contract from a brief, then run the local coding line")
    build_parser.add_argument("input", help="a framed JSON brief, or a text brief with --path")
    build_parser.add_argument("--path", help="module path for a text brief")
    build_parser.add_argument("--out", required=True)
    from . import interface_build

    interface_build.options(build_parser)
    build_parser.add_argument(
        "--derive-receiver-semantics",
        dest="derive_receiver_semantics",
        action="store_true",
        help="propose and independently review a source-linked receiver semantic frame (requires --interface and --path; excludes state binding options)",
    )
    build_parser.add_argument("--target")
    build_parser.add_argument("--ceiling", type=int, default=2)
    build_parser.add_argument("--inquiry-budget", type=int, default=2, choices=range(9))
    build_parser.add_argument("--operation-frames", action="store_true",
                              help="let the raw-prose framing model propose supported semantic operations")
    build_parser.add_argument("--source-expressions", action="store_true",
                              help="offer eligible first fills and witnessed repairs as Python expressions")
    build_parser.add_argument("--taste", action="store_true")
    build_parser.add_argument("--learning-memory")
    build_parser.add_argument("--learning-budget", type=int, default=2, choices=range(9))
    build_parser.add_argument("--design-budget", type=int, choices=range(9), help="bounded construction changes after decomposition handbacks (default: 2 for a brief, 0 with an authored form)")
    learned = commands.add_parser("learn", help="propagate retained distinctions and select bounded questions across a declared project")
    learned.add_argument("manifest")
    learned.add_argument("--out", required=True)
    learned.add_argument("--learning-memory")
    learned.add_argument("--question-budget", type=int, default=2, choices=range(9))
    driver = commands.add_parser("seat")
    driver.add_argument("form", help="a JSON file: the module in the contract writer's form")
    driver.add_argument("--out", required=True, help="where the seated contract is written")
    driver.add_argument("--revises", type=Path, help="the exact contract snapshot of the version being revised")
    answering = commands.add_parser("answer", help="write the teacher's answers into the next contract revision")
    answering.add_argument("contract", help="the filled contract snapshot the questions were asked of")
    answering.add_argument("questions", help="the run's questions.json")
    answering.add_argument("answers", help="a JSON file in the uroboros.answers/1 form")
    answering.add_argument("--out", required=True, help="where the revised contract is written")
    measured = commands.add_parser("calibrate", help="summarise the calibration rows of runs; --write merges them into the shipped profile data")
    measured.add_argument("runs", nargs="+")
    measured.add_argument("--write", action="store_true")
    harvested = commands.add_parser("harvest", help="collect the verified (request, fill) pairs of runs as training examples")
    harvested.add_argument("runs", nargs="+")
    harvested.add_argument("--out", required=True)
    held = commands.add_parser("premises", help="restate each function's premises with its state and the authoring gate's findings; --confirm confirms them, by a confirmer independent of their author")
    held.add_argument("contract")
    held.add_argument("--confirm", action="store_true", help="confirm every function's premises from the restatement shown")
    held.add_argument("--by", help="who confirms, by name: the teacher, or who confirms on the teacher's behalf")
    held.add_argument("--kind", choices=IDENTITY_KINDS, help="the confirmer is a person or a model")
    held.add_argument("--model", dest="confirmer_model", metavar="M", help="the confirming model's id (only with --kind model)")
    held.add_argument("--call", help="the confirmer's call or session id: never the call that wrote the premises")
    held.add_argument("--out", help="where the confirmed contract is written (CONTRACT itself when absent)")
    args = parser.parse_args(argv)
    if args.command == "build" and args.derive_receiver_semantics:
        if not args.interface or not args.path:
            build_parser.error("--derive-receiver-semantics requires --interface and --path")
        if args.state_bindings is not None or args.derive_state_bindings:
            build_parser.error("--derive-receiver-semantics is not allowed with --state-bindings or --derive-state-bindings")
    from . import run_origin

    return run_origin.invoke(args, lambda parsed: _dispatch(parsed, held, build_parser, line, seat))


def _dispatch(args, held, build_parser, line, seat):
    from . import interface_build, project

    if args.command == "schema":
        print(json.dumps(contract_schema(), ensure_ascii=False, indent=2))
        return 0
    if args.command == "learn":
        from .learning_project import main as learn_main

        command = [args.manifest, "--out", args.out, "--budget", str(args.question_budget)]
        if args.learning_memory:
            command += ["--memory", args.learning_memory]
        return learn_main(command)
    if args.command == "answer":
        from .answer import answer_command

        return answer_command(Path(args.contract), Path(args.questions), Path(args.answers), Path(args.out))
    if args.command == "calibrate":
        from .budget import calibrate_command

        return calibrate_command([Path(run) for run in args.runs], args.write)
    if args.command == "harvest":
        from .harvest import harvest_command

        return harvest_command([Path(run) for run in args.runs], Path(args.out))
    if args.command == "premises":
        usage, confirmer = _confirmer_args(args)
        if usage:
            held.error(usage)
        from .premises import premises_command

        return premises_command(Path(args.contract), args.by if args.confirm else None, Path(args.out) if args.out else None, confirmer)
    args.model = args.model or (LINE_MODEL if args.command in ("line", "request", "build", "project") else DEFAULT_MODEL)
    if args.command == "project":
        return project.command(args, args.model)
    if args.command == "build":
        from .build import build

        if args.ceiling < 1:
            build_parser.error("--ceiling must be positive")
        try:
            source = Path(args.input).read_text()
            spec = {"path": args.path, "prose": source} if args.path else json.loads(source)
            repair_memory.candidate_key(spec)
        except (OSError, ValueError):
            print("brief:unreadable")
            return 2
        try:
            if (
                args.interface
                or args.starter
                or args.method
                or args.behavior_test
                or args.state_bindings is not None
                or args.derive_state_bindings
                or args.derive_receiver_semantics
            ):
                interface_build.attach(spec, args)
            if (args.behavior_python or args.interface_attempts) and not (isinstance(spec, dict) and "interface" in spec):
                raise ValueError("behavior interpreter and interface attempts require a supplied interface")
        except (OSError, ValueError) as exc:
            print("interface:input", str(exc))
            return 2
        design_budget = args.design_budget
        if design_budget is None:
            design_budget = 0 if isinstance(spec, dict) and "form" in spec else 2
        result = build(spec, Path(args.out), args.model, target=Path(args.target) if args.target else None,
                       ceiling=args.ceiling, inquiry_budget=args.inquiry_budget, taste=args.taste,
                       learning_memory_file=Path(args.learning_memory) if args.learning_memory else None, learning_budget=args.learning_budget,
                       design_budget=design_budget, source_expressions=args.source_expressions,
                       operation_frames=args.operation_frames, interface_attempts=args.interface_attempts or 8, behavior_python=args.behavior_python)
        print(f"build: {result['outcome']} ({result['stage']})")
        if result.get("artifacts", {}).get("build"):
            print(f"record: {result['artifacts']['build']}")
        if isinstance(result.get("line"), dict) and "rounds" in result["line"]:
            from .line import do_this

            print(do_this(result["line"]))
        else:
            for residual in result.get("residuals", []):
                print(json.dumps(residual, ensure_ascii=False))
        if result.get("receiver_unmeasured"):
            print("unmeasured receiver requirements: see receiver_unmeasured in the build record")
        return 0 if result["outcome"] in {"done", "checked_histories"} else 1
    if args.command == "line":
        from .line import execute_line

        if args.ceiling < 1:
            line.error("--ceiling must be positive")
        result = execute_line(
            Path(args.contract),
            Path(args.out),
            args.model,
            args.mode,
            args.ceiling,
            contract_writer=args.contract_writer,
            target=Path(args.target) if args.target else None,
            repair_render=args.repair_render,
            inquiry_budget=args.inquiry_budget,
            taste=args.taste,
            repair_memory_file=Path(args.repair_memory) if args.repair_memory else None,
            learning_memory_file=Path(args.learning_memory) if args.learning_memory else None,
            learning_budget=args.learning_budget,
            source_expressions=args.source_expressions,
        )
        from .line import do_this

        print(do_this(result) if result["outcome"] not in ("out_exists", "repair_memory_invalid", "learning_memory_invalid", "learning_budget_invalid") else result["outcome"])
        return 0 if result["outcome"] == "done" else 2 if result["outcome"] == "out_exists" else 1
    if args.command == "seat":
        return _seat_command(Path(args.form), Path(args.out), args.revises)
    if args.command == "contract-write":
        mode = _seat_mode(args.path, args.current, args.handback, args.function)
        if mode == "mixed":
            seat.error("a revision takes --current with --handback and --function; a first write takes --path alone")
        try:
            instructions = Path(args.instructions).read_text()
        except OSError:
            print("unreadable")
            return 2
        if mode == "revise":
            return _revise_command(instructions, Path(args.current), Path(args.handback), args.function, Path(args.out), args.model)
        code, written, _outcome = write_contract(instructions, args.path, args.model)
        print(code)
        if written is not None:
            target = Path(args.out) if code == "written" else Path(f"{args.out}.refused.json")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(written, indent=1, ensure_ascii=False))
        return 0 if code == "written" else 1 if written is not None else 2
    if args.command == "play":
        from . import learning

        learning_options: dict = {}
        try:
            if args.learning_memory:
                learning_options["learning_memory"] = learning.validate(json.loads(Path(args.learning_memory).read_text()))
        except (OSError, ValueError, TypeError):
            print("learning_memory_invalid")
            return 2
        if args.learning_budget:
            learning_options["learning_budget"] = args.learning_budget
        result = play(Path(args.contract), Path(args.out), args.model, contract_writer=args.contract_writer, admission=args.admission,
                      **learning_options)
        print(result["outcome"])
        for skipped in result["skipped"]:
            print(f"  skipped {skipped}")
        if result["outcome"] != "written":
            return result.get("exit_code", 2)
        driven = result["detective"]
        print(f"  detective {driven['setup']['ending']} ({driven['setup']['class']}): the folder")
        for qualname, outcome in driven["functions"].items():
            print(f"  detective {outcome['ending']} ({outcome['class']}): {qualname}")
        return result["exit_code"]
    try:
        contract = json.loads(Path(args.contract).read_text())
    except (OSError, ValueError):
        print("unreadable")
        return 2
    verdict = contract_verdict(contract)
    if verdict != "ok":
        print(verdict)
        return 2
    if args.command == "check":
        print("ok")
        for qualname in call_order(contract):
            print(f"{qualname}\tweight={call_weight(call_context(contract, qualname))}")
        slips = _authoring_slips(contract)
        for slip in slips:
            print(_slip_line(slip))
        return 1 if slips else 0
    if args.command == "reissue":
        code, new, done = reissue(contract, args.function)
        print(code)
        if code != "reissued":
            return 2
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "contract.json").write_text(json.dumps(new, indent=1, ensure_ascii=False))
        sidecar = {"decision": "code_wrong", "function": args.function, "from": str(Path(args.contract).resolve()), **done}
        (out / "reissue.json").write_text(json.dumps(sidecar, indent=1, ensure_ascii=False))
        for key in ("cleared", "removed", "kept"):
            for name in done[key]:
                print(f"  {key} {name}")
        return 0
    record = MODELS[args.model]
    api = wire.resolve_api(record["api"])
    result = call_payload(contract, args.function, record, api)
    if isinstance(result, str):
        print(result)
        return 2
    if args.source_expressions:
        from . import writer_expression

        expression = writer_expression.plan(contract, args.function, record, api, result)
        result = expression.get("request", result)
        result["source_expression"] = expression["code"]
    print(json.dumps(result, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
