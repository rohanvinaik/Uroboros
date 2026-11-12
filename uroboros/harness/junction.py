"""uroboros.harness.junction — where Detective's pins meet the intent (docs/ARCHITECTURE.md, The build, item 1).

Detective's distinguishing witnesses are the near misses of the written code: each separates it from one first-order
neighbour. The junction reads each one against the function's intent with a judge that is not the writer, and types
what it finds. The shapes below are frozen for the build; change them only with the integrator.

record    One pinned behaviour, read through Detective's own pinned-property store where it can be (one owner of the
          format), else from the pin file:
          {"id": "r<i>", "call": "<f(a=1, b=2)>", "observed": {"returns": "<repr>"} | {"raises": "<Type>", "message":
          str | None}, "mutant_id": str, "category": str, "source": "detective_store" | "test_file"}
          A pin the harness cannot read: {"id": "r<i>", "unread": "<why>", "source": ...}.
judged    The judge's answer for one record, held at decode time:
          {"verdict": "entailed" | "contradicts:<intent test name>" | "contradicts:covers[<j>]" | "not_entailed" |
          "cannot_tell", "expected": "<Python literal the intent decides>" | None, "clause": "<what was cited>" | None}.
          ``expected`` and ``clause`` are required for a contradiction and null otherwise. The harness adds two
          verdicts of its own that are never asked: "unread" and "outside_domain".
reply     The judge's reply: {"verdicts": {"r<i>": judged, ...}}, one entry per readable, in-domain record.
prompt    Each record the judge reads is one line, "- r<i>: <call> -> <observed as JSON>".
junction  What one function's junction leaves, at play.json["junction"][<qualname>]:
          {"judge": <model key>, "writer": <model key>, "self_judged": bool, "pin_file": <path relative to the unit>,
          "pin_digest": <sha256 hex of the pin file>, "records": [record], "judged": {"r<i>": judged},
          "derived": [<derived intent test, contract.DERIVED_KEYS>], "handbacks": [handback]}
          Two keys added with the integrator (2026-11-12): "check", the judge call's code ("checked" |
          "nothing_to_check" | "unknown_model" | "call_<status>:<reason>"), and "sandbox", detective.sandbox_state()
          for the subprocess that read Detective's store (it re-executes model-written code).
handback  {"function": <qualname>, "ending": decisions.INTENT_*, "evidence": {"record": record, "judged": judged},
          "receivers": decisions.handback_receivers(ending), "decisions": list(decisions.RECEIVER_DECISIONS)}.
          A contradiction's handback also names its derived test: evidence["derived"]. A check that left no verdicts
          (any "check" but "checked" and "nothing_to_check") is one handback for the function, ending
          decisions.INTENT_UNCHECKED, evidence {"check": <the code>}, beside any intent:unread ones.
"""

from __future__ import annotations

import ast
import hashlib
import json
import operator
import os
import subprocess
from collections.abc import Callable
from pathlib import Path

from . import contract as contracts
from . import daemon, decisions, detective
from .cassette import find_cassette
from .run import invoke

# The two verdicts the harness gives a record itself, never asking the judge.
HARNESS_VERDICTS = ("unread", "outside_domain")

# What each verdict that does not pass routes to. A contradiction (``contradicts:<cited>``) routes to
# ``decisions.INTENT_CONTRADICTS``; ``entailed`` and ``outside_domain`` pass and route nowhere.
_ENDINGS = {"not_entailed": decisions.INTENT_NOT_ENTAILED, "cannot_tell": decisions.INTENT_CANNOT_TELL, "unread": decisions.INTENT_UNREAD}

# The judge call's codes that leave verdicts to act on; any other is one ``decisions.INTENT_UNCHECKED`` for the
# function.
CHECKED = ("checked", "nothing_to_check")

# ── The forms Detective writes its pins in (pure) ────────────────────────────────────────────────────────────────


def _is_name(node: object, name: str) -> bool:
    return isinstance(node, ast.Name) and node.id == name


def _equals(node: object) -> tuple:
    """``assert <left> == <right>``: ``(left, right)``, or ``(None, None)``."""
    if isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare) and len(node.test.ops) == 1 and isinstance(node.test.ops[0], ast.Eq):
        return node.test.left, node.test.comparators[0]
    return None, None


def _raised(node: ast.Try) -> dict | None:
    """Detective's raise pin (``_raises_witness_property``): the call in a ``try``, its error caught by type, its
    message asserted or passed, any other error and a return each failing. ``{"call", "raises", "message"}`` or
    ``None``."""
    if len(node.body) != 1 or len(node.handlers) != 2 or not node.orelse or node.finalbody:
        return None
    assign, caught, other = node.body[0], node.handlers[0], node.handlers[1]
    if not (isinstance(assign, ast.Assign) and len(assign.targets) == 1 and _is_name(assign.targets[0], "_result") and isinstance(assign.value, ast.Call)):
        return None
    if not (isinstance(caught.type, ast.Name) and caught.name == "_exc" and _is_name(other.type, "BaseException")):
        return None
    if len(caught.body) == 1 and isinstance(caught.body[0], ast.Pass):
        return {"call": ast.unparse(assign.value), "raises": caught.type.id, "message": None}
    left, right = _equals(caught.body[0]) if len(caught.body) == 1 else (None, None)
    said = isinstance(left, ast.Call) and _is_name(left.func, "str") and len(left.args) == 1 and _is_name(left.args[0], "_exc")
    if said and isinstance(right, ast.Constant) and isinstance(right.value, str):
        return {"call": ast.unparse(assign.value), "raises": caught.type.id, "message": right.value}
    return None


def _typed(node: object) -> str | None:
    """Detective's type pin after a value pin (``assert type(result) is int``, where ``==`` alone cannot tell the
    outcome from its mutant's): the type's name, or ``None``."""
    if not (isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare) and len(node.test.ops) == 1 and isinstance(node.test.ops[0], ast.Is)):
        return None
    left, right = node.test.left, node.test.comparators[0]
    pinned = isinstance(left, ast.Call) and _is_name(left.func, "type") and len(left.args) == 1 and _is_name(left.args[0], "result")
    return ast.unparse(right) if pinned and isinstance(right, ast.Name | ast.Attribute) else None


def _pinned(fn: ast.FunctionDef) -> list:
    """One of Detective's tests as its records: a value pin, a raise pin, or a golden table of calls."""
    body = fn.body[1:] if fn.body and isinstance(fn.body[0], ast.Expr) and isinstance(fn.body[0].value, ast.Constant) else fn.body
    table = next((d for d in fn.decorator_list if isinstance(d, ast.Call) and ast.unparse(d.func) == "pytest.mark.parametrize"), None)
    if table is not None:
        left, right = _equals(body[0]) if len(body) == 1 else (None, None)
        rows = table.args[1] if len(table.args) == 2 and isinstance(table.args[1], ast.List | ast.Tuple) else None
        star = isinstance(left, ast.Call) and len(left.args) == 1 and isinstance(left.args[0], ast.Starred) and not left.keywords
        if not (star and isinstance(left, ast.Call) and _is_name(right, "expected") and rows is not None and ast.literal_eval(table.args[0]) == "args, expected"):
            return [{"test": fn.name, "unread": "form"}]
        out = []
        for i, row in enumerate(rows.elts):
            if not (isinstance(row, ast.Tuple) and len(row.elts) == 2 and isinstance(row.elts[0], ast.Tuple)):
                return [{"test": fn.name, "unread": "form"}]
            call = ast.Call(func=left.func, args=list(row.elts[0].elts), keywords=[])
            out.append({"test": f"{fn.name}[{i}]", "call": ast.unparse(call), "outcome": {"returns": ast.unparse(row.elts[1])}})
        return out
    typed = _typed(body[2]) if len(body) == 3 else None
    if (len(body) == 2 or typed) and isinstance(body[0], ast.Assign) and len(body[0].targets) == 1 and _is_name(body[0].targets[0], "result") and isinstance(body[0].value, ast.Call):
        left, right = _equals(body[1])
        if _is_name(left, "result") and right is not None:
            outcome = {"returns": ast.unparse(right), **({"type": typed} if typed else {})}
            return [{"test": fn.name, "call": ast.unparse(body[0].value), "outcome": outcome}]
    if len(body) == 1 and isinstance(body[0], ast.Try):
        raised = _raised(body[0])
        if raised is not None:
            return [{"test": fn.name, "call": raised["call"], "outcome": {"raises": raised["raises"], "message": raised["message"]}}]
    return [{"test": fn.name, "unread": "form"}]


def pins(source: str) -> list:
    """The records Detective pinned in one of its test files (pure), each ``{"test", "call", "outcome"}``: the call as
    written (``clamp(value=1, low=2, high=3)``) and its outcome, ``{"returns": <the literal>}`` or ``{"raises": <type>,
    "message": <the text, or None>}``; a golden table gives one record per row (``<test>[<i>]``). A test in any other
    form is ``{"test", "unread": "form"}``, never guessed; a file that does not parse is ``[{"test": "", "unread":
    "syntax"}]``."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return [{"test": "", "unread": "syntax"}]
    out: list = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            out.extend(_pinned(node))
    return out


def intent_names(source: object) -> list:
    """The intent tests a function's contract states, by name, in order (pure); ``[]`` when its source does not
    parse."""
    try:
        tree = ast.parse(source if isinstance(source, str) else "")
    except SyntaxError:
        return []
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]


# ── Records, from Detective's store or its pin file ──────────────────────────────────────────────────────────────


def _observed(outcome: dict) -> dict:
    """A pin's outcome in the record's form: the value returned, as its literal, or the error raised and its message."""
    if "raises" in outcome:
        return {"raises": outcome["raises"], "message": outcome.get("message")}
    return {"returns": outcome["returns"]}


def _assertion(code: str) -> dict:
    """One stored property's assertion read as the test it renders (pure): ``{"call", "outcome"}`` by the same reader
    as a pin file (``pins``), or ``{"unread": "syntax" | "form"}``."""
    try:
        body = ast.parse(code).body
    except (SyntaxError, ValueError):
        return {"unread": "syntax"}
    test = ast.FunctionDef(name="test_property", args=ast.arguments(posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[]), body=body, decorator_list=[], returns=None, type_params=[])
    read = _pinned(test)
    return read[0] if len(read) == 1 else {"unread": "form"}


def store_records(properties: list) -> list:
    """Detective's stored properties as records (pure), in the store's order. Each is read from Detective's own fields:
    the call from the property's assertion, as the test it renders states it, and the value from its golden case where
    it carries one, else from that assertion. A property that does not read, or that needs an oracle (Detective
    renders it skipped: it pins nothing), is ``unread``."""
    out: list = []
    for i, prop in enumerate(properties):
        read = _assertion(str(prop.get("assertion_code") or ""))
        why = "needs_oracle" if prop.get("needs_oracle") else read.get("unread")
        if why:
            out.append({"id": f"r{i}", "unread": why, "source": "detective_store"})
            continue
        observed = _observed(read["outcome"])
        golden = prop.get("golden_case")
        if isinstance(golden, list) and len(golden) == 2 and "returns" in observed:
            observed = {"returns": str(golden[1])}
        mutant, category = str(prop.get("mutant_id") or ""), str(prop.get("category") or "")
        out.append({"id": f"r{i}", "call": read["call"], "observed": observed, "mutant_id": mutant, "category": category, "source": "detective_store"})
    return out


def _category(test: str) -> str:
    """The category a generated test's name carries (``test_<f>_<category>_<i>``; a golden table's rows are VALUE)."""
    name = test.partition("[")[0]
    if name.endswith("_golden"):
        return "VALUE"
    parts = name.rsplit("_", 2)
    return parts[1].upper() if len(parts) == 3 and parts[2].isdigit() else ""


def file_records(source: str) -> list:
    """A pin file's records (pure), in the file's order, read by Detective's test forms (``pins``)."""
    out: list = []
    for i, read in enumerate(pins(source)):
        if "unread" in read:
            out.append({"id": f"r{i}", "unread": read["unread"], "source": "test_file"})
            continue
        out.append({"id": f"r{i}", "call": read["call"], "observed": _observed(read["outcome"]), "mutant_id": "", "category": _category(read["test"]), "source": "test_file"})
    return out


# Run in the engine's interpreter: it loads Detective's store through its own reader, which re-executes each property
# against the module (``property_holds``), so model-written code runs here and never in the harness. The certificate
# rests on the minimized pin file, and the store is an accumulator, so the store is used only when its properties
# render, through Detective's own renderer, to exactly the file's bytes. Measured 2026-11-12 on the bands line: the
# store's properties carry no mutant_id (""), so the correspondence cannot be matched by mutant; it is checked whole.
_STORE_READER = r"""
import json
import os
import sys

from Detective import pins
from Detective.certify import _CONTENT_DIGEST_PREFIX, generated_function_digest, generated_owner
from Detective.converge import property_holds
from Detective.synthesis.writer import numeric_backend_for, render_module

root, pin_path = sys.argv[1:]
owner, digest = generated_owner(pin_path), generated_function_digest(pin_path)
held = pins.load(root, owner, digest, verify=lambda setup, check, at: property_holds(setup, check, at, timeout_s=5.0)) if owner and digest else []
with open(pin_path, encoding="utf-8") as fh:
    text = fh.read()
body = text.partition("\n")[2] if text.startswith(_CONTENT_DIGEST_PREFIX) else text
backend = ""
if held:
    with open(os.path.join(root, owner.partition("::")[0]), encoding="utf-8") as fh:
        backend = numeric_backend_for(fh.read())
rendered = render_module(owner, held, function_digest=digest, numeric_backend=backend) if held else ""
fields = ("category", "assertion_code", "golden_case", "mutant_id", "needs_oracle")
print(json.dumps({"owner": owner, "corresponds": bool(held) and rendered == body, "properties": [{f: getattr(p, f) for f in fields} for p in held]}))
"""


def _stored(unit: Path, pin_path: Path, eng: dict) -> dict | None:
    """What Detective's store holds for the function a pin file belongs to, read in the engine's interpreter under the
    sandbox: ``{"owner", "corresponds", "properties"}``, or ``None`` when the engine could not answer."""
    if eng.get("state") != "ok":
        return None
    command = detective.sandboxed([eng["python"], "-c", _STORE_READER, str(unit.resolve()), str(pin_path.resolve())], unit)
    env = {**os.environ, "PYTHONPATH": eng["pythonpath"], "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        done = subprocess.run(command, cwd=unit, env=env, text=True, capture_output=True, check=False, timeout=300)
        read = json.loads(done.stdout) if done.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None
    return read if isinstance(read, dict) and isinstance(read.get("properties"), list) and isinstance(read.get("owner"), str) else None


def read_records(unit: Path, qualname: str, pin_file: str, eng: dict) -> list:
    """The records Detective pinned for one function, exactly the set its certified pin file holds, read through
    Detective's pinned-property store in the engine's interpreter (it re-executes properties, so never in this
    process); a record that cannot be read is ``unread``.

    The store is used when its verified properties render to the pin file byte for byte (``source``
    ``detective_store``); otherwise, or when the engine cannot answer, the records are read from the file itself
    (``test_file``). A pin file that cannot be read is one record, ``unread: "pin_file:<error>"``; one whose header
    names another function is ``unread: "owner:<func_key>"``.

    Why a byte-for-byte render and not a match by mutant: measured 2026-11-12 on the bands line, every property in
    Detective's store has an empty ``mutant_id`` and an empty ``function_key``, so nothing in a stored property names
    the mutant or the test it became. The store's properties rendered exactly to the certified pin file there (5 of
    5). Detective's subprocess runs under ``detective.sandboxed``, with no network, writing only in the unit."""
    path = unit / pin_file
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [{"id": "r0", "unread": f"pin_file:{type(exc).__name__}", "source": "test_file"}]
    stored = _stored(unit, path, eng)
    owner = stored["owner"] if stored else ""
    if owner and owner.rpartition("::")[2].rpartition(".")[2] != qualname.rpartition(".")[2]:
        return [{"id": "r0", "unread": f"owner:{owner}", "source": "detective_store"}]
    if stored and stored.get("corresponds") is True:
        return store_records(stored["properties"])
    return file_records(source)


# ── The declared domain: a tiny interpreter over what contract._domain_ok admits (pure) ──────────────────────────


class _Undecided(Exception):
    """The domain cannot be evaluated at this call, so the record counts as inside it and the judge reads it."""


_TYPES = {"int": int, "float": float, "str": str, "bool": bool, "bytes": bytes, "list": list, "tuple": tuple, "dict": dict, "set": set, "frozenset": frozenset}
_UNARY = {ast.Not: operator.not_, ast.USub: operator.neg, ast.UAdd: operator.pos, ast.Invert: operator.invert}
_ARITHMETIC = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow, ast.LShift: operator.lshift, ast.RShift: operator.rshift,
    ast.BitAnd: operator.and_, ast.BitOr: operator.or_, ast.BitXor: operator.xor,
}
_COMPARE = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
    ast.Is: operator.is_, ast.IsNot: operator.is_not, ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b,
}
_LARGEST = 4096  # bits, or items: the largest value a power, a shift or a repetition may build from a witness


def _bounded(op: type, left: object, right: object) -> None:
    """Refuse an operation whose result a witness could make enormous (a power, a shift, a repetition)."""
    if op is ast.Pow and isinstance(left, int) and isinstance(right, int) and right > 0 and abs(left) > 1 and abs(left).bit_length() * right > _LARGEST:
        raise _Undecided
    if op is ast.LShift and isinstance(right, int) and right > _LARGEST:
        raise _Undecided
    if op is ast.Mult:
        for seq, count in ((left, right), (right, left)):
            if isinstance(seq, str | bytes | list | tuple) and isinstance(count, int) and len(seq) * count > _LARGEST:
                raise _Undecided


def _value(node: ast.AST, env: dict) -> object:
    """A domain expression's value with the parameters bound in ``env``: names, constants, tuples, boolean operators,
    ``not`` and unary signs, arithmetic, comparisons, and ``isinstance``/``len`` (``contract._domain_ok``)."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        if node.id in _TYPES:
            return _TYPES[node.id]
        raise _Undecided
    if isinstance(node, ast.Tuple):
        return tuple(_value(e, env) for e in node.elts)
    if isinstance(node, ast.BoolOp):
        result: object = None
        for operand in node.values:
            result = _value(operand, env)
            if bool(result) == isinstance(node.op, ast.Or):
                return result
        return result
    if isinstance(node, ast.UnaryOp):
        return _UNARY[type(node.op)](_value(node.operand, env))
    if isinstance(node, ast.BinOp):
        left, right = _value(node.left, env), _value(node.right, env)
        _bounded(type(node.op), left, right)
        return _ARITHMETIC[type(node.op)](left, right)
    if isinstance(node, ast.Compare):
        left = _value(node.left, env)
        for op, comparator in zip(node.ops, node.comparators, strict=True):
            right = _value(comparator, env)
            if not _COMPARE[type(op)](left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        args = [_value(a, env) for a in node.args]
        if node.func.id == "len" and len(args) == 1:
            return len(args[0])
        if node.func.id == "isinstance" and len(args) == 2:
            return isinstance(args[0], args[1])
    raise _Undecided


def _parameters(node: dict) -> ast.arguments | None:
    """The function's parameters, from its filled signature or else its template's."""
    signature = node.get("signature") or (node.get("ast_template") or {}).get("signature")
    if not isinstance(signature, dict):
        return None
    status, args = contracts.ast_from_json(signature.get("args"), "arguments")
    return args if status == "ok" else None


def _bound(call: str, args: ast.arguments) -> dict:
    """A record's call bound to the parameters as Python would bind it, each argument read as a literal: ``{name:
    value}``. A call whose arguments are not literals, or that does not bind, is ``_Undecided``."""
    tree = ast.parse(call, mode="eval").body
    if not isinstance(tree, ast.Call):
        raise _Undecided
    positional = [*args.posonlyargs, *args.args]
    given = [ast.literal_eval(a) for a in tree.args]
    if len(given) > len(positional) and args.vararg is None:
        raise _Undecided
    env = {p.arg: v for p, v in zip(positional, given, strict=False)}
    if args.vararg is not None:
        env[args.vararg.arg] = tuple(given[len(positional):])
    by_name = {p.arg for p in [*args.args, *args.kwonlyargs]}
    extra = {}
    for keyword in tree.keywords:
        if keyword.arg is None or keyword.arg in env:
            raise _Undecided
        if keyword.arg in by_name:
            env[keyword.arg] = ast.literal_eval(keyword.value)
        elif args.kwarg is not None:
            extra[keyword.arg] = ast.literal_eval(keyword.value)
        else:
            raise _Undecided
    if args.kwarg is not None:
        env[args.kwarg.arg] = extra
    names = [p.arg for p in positional]
    defaults = dict(zip(names[len(names) - len(args.defaults):], args.defaults, strict=True))
    defaults.update({p.arg: d for p, d in zip(args.kwonlyargs, args.kw_defaults, strict=True) if d is not None})
    for name in [*names, *(p.arg for p in args.kwonlyargs)]:
        if name not in env:
            if name not in defaults:
                raise _Undecided
            env[name] = ast.literal_eval(defaults[name])
    return env


def outside_domain(node: dict, record: dict) -> bool:
    """Whether a record's call lies outside the function's declared ``domain`` (False when none is declared).

    The domain is evaluated by a small interpreter, never ``eval``, over the call's arguments bound to the function's
    parameters. Only a domain that evaluates, and is false, puts a record outside: one that cannot be evaluated at
    this call (an argument that is not a literal, a call that does not bind, an operation that fails or would build an
    enormous value) leaves the record inside, so the judge reads it."""
    domain = node.get("domain") if isinstance(node, dict) else None
    call = record.get("call") if isinstance(record, dict) else None
    if not isinstance(call, str) or not contracts._domain_ok(domain):
        return False
    args = _parameters(node)
    if args is None:
        return False
    try:
        return not _value(ast.parse(domain, mode="eval").body, _bound(call, args))
    except (_Undecided, SyntaxError, TypeError, ValueError, ArithmeticError, KeyError, RecursionError, MemoryError):
        return False


# ── The judge ────────────────────────────────────────────────────────────────────────────────────────────────────


def judge_key(writer_key: str) -> str:
    """The model that judges a unit written by ``writer_key``: a configured profile that is not the writer
    (falsifiability: a judge that cannot disagree with the writer certifies nothing). The writer itself only when no
    other is configured, and then the junction records ``self_judged``.

    Configured as ``contract.MODELS[writer_key]["judge"]``, the key of another profile in ``contract.MODELS``."""
    named = (contracts.MODELS.get(writer_key) or {}).get("judge")
    return named if isinstance(named, str) and named != writer_key and named in contracts.MODELS else writer_key


def _covers(node: dict) -> list:
    test = node.get("intent_test") if isinstance(node.get("intent_test"), dict) else {}
    return [c for c in test.get("covers") or [] if isinstance(c, dict)]


def cited(node: dict) -> list:
    """What a contradiction may cite for one function (pure): ``contradicts:<intent test>`` for each test its contract
    states, then ``contradicts:covers[<j>]`` for each coverage line."""
    test = node.get("intent_test") if isinstance(node.get("intent_test"), dict) else {}
    return [*(f"contradicts:{name}" for name in intent_names(test.get("source"))), *(f"contradicts:covers[{j}]" for j in range(len(_covers(node))))]


def judge_form(ids: list, citations: list) -> dict:
    """The form the judge's reply is held to at decode time (pure): one entry for each record id sent, every one
    answered and nothing else. An entry is a verdict that cites nothing (``decisions.JUNCTION_VERDICTS``) with
    ``expected`` and ``clause`` null, or a contradiction naming one of ``citations`` with both given: ``expected`` is
    a Python literal, or ``raises:<ExceptionName>`` where the intent decides a refusal (``expected_ok``).

    ``expected`` is not held to that shape at decode time, on purpose: measured 2026-11-12
    (scripts/judge_benchmark.py, 70 calls a run), a Python-literal pattern made judges that named a value as ``child`` or
    a raise as ``ValueError`` invent a literal instead (``None``), so a call that had failed closed (``bad_verdict``,
    then ``intent:unchecked``) became wrong derived tests: false holds rose from 1/17 to 13/31 for one candidate and
    1/15 to 8/39 for another, and no right-value catch was gained. ``verdicts`` checks the shape after decoding."""
    uncited = {
        "type": "object",
        "properties": {"verdict": {"enum": list(decisions.JUNCTION_VERDICTS)}, "expected": {"type": "null"}, "clause": {"type": "null"}},
        "required": ["verdict", "expected", "clause"],
        "additionalProperties": False,
    }
    contradicting = {
        "type": "object",
        "properties": {"verdict": {"enum": list(citations)}, "expected": {"type": "string", "minLength": 1}, "clause": {"type": "string", "minLength": 1}},
        "required": ["verdict", "expected", "clause"],
        "additionalProperties": False,
    }
    entry = {"anyOf": [uncited, contradicting]} if citations else uncited
    return {"type": "object", "properties": {rid: entry for rid in ids}, "required": list(ids), "additionalProperties": False}


_UNREADABLE = (ValueError, TypeError, SyntaxError, MemoryError, RecursionError)


def outcome_named(expected: object) -> object:
    """A contradiction's ``expected`` read as the outcome it names (pure). A judge may echo a record's own shape instead
    of a value: measured 2026-11-12 on the live billing line, Qwen3.5 4B answered ``{"returns": "11"}`` for a call that
    returned 11, and the derived test ``assert total_cents(...) == {"returns": "11"}`` reissued correct code. So
    ``{"returns": X}`` is the value X (a string holding a literal, as records store values, is that literal; any
    other string is itself), written as its ``repr``; ``{"raises": <Name>}``, with or without its message, is
    ``raises:<Name>``. Anything else is returned as given."""
    try:
        value = ast.literal_eval(expected) if isinstance(expected, str) else None
    except _UNREADABLE:
        return expected
    if not isinstance(value, dict):
        return expected
    if set(value) == {"returns"}:
        named = value["returns"]
        if isinstance(named, str):
            try:
                named = ast.literal_eval(named)
            except _UNREADABLE:
                pass
        return repr(named)
    raised = value.get("raises")
    if set(value) in ({"raises"}, {"raises", "message"}) and isinstance(raised, str) and contracts._derived_raises(f"raises:{raised}"):
        return f"raises:{raised}"
    return expected


def expected_ok(text: object) -> bool:
    """Whether a contradiction's ``expected`` is one a derived intent test can state (pure): a Python literal, or
    ``raises:<ExceptionName>``, one identifier, read by the contract's own reader (``contract._derived_raises``). A
    literal shaped like a record's outcome (a dict naming ``returns`` or ``raises``), left after ``outcome_named``,
    is not: it is the record's form, never a value the intent decides."""
    if not isinstance(text, str) or not text.strip():
        return False
    if contracts._derived_raises(text) is not None:
        return True
    try:
        value = ast.literal_eval(text)
    except _UNREADABLE:
        return False
    return not (isinstance(value, dict) and {"returns", "raises"} & set(value))


def verdicts(given: object, ids: list, citations: list) -> tuple:
    """A decoded reply as verdicts the junction can act on (pure): ``("ok", {"r<i>": judged})``, every id sent answered
    and nothing else, a verdict that cites nothing carried with ``expected`` and ``clause`` null, a contradiction only
    with one of ``citations``, a non-empty clause and an ``expected`` a derived test can state (``expected_ok``),
    read first as the outcome it names (``outcome_named``); or ``("bad_verdict:<r<i>>", {})`` naming the first entry
    that is not one (an id, absent or extra)."""
    if not isinstance(given, dict):
        return "bad_verdict:", {}
    extra = sorted(set(given) - set(ids))
    if extra:
        return f"bad_verdict:{extra[0]}", {}
    out: dict = {}
    for rid in ids:
        entry = given.get(rid)
        verdict = entry.get("verdict") if isinstance(entry, dict) else None
        expected = outcome_named(entry.get("expected")) if isinstance(entry, dict) else None
        if verdict in decisions.JUNCTION_VERDICTS:
            out[rid] = {"verdict": verdict, "expected": None, "clause": None}
        elif verdict in citations and isinstance(entry.get("clause"), str) and entry["clause"].strip() and expected_ok(expected):
            out[rid] = {"verdict": verdict, "expected": expected, "clause": entry["clause"]}
        else:
            return f"bad_verdict:{rid}", {}
    return "ok", out


def _same_value(expected: str, observed: dict) -> bool:
    """Whether what the judge reads the intent as deciding is what the call gave. ``raises:<Name>``: the call raised
    exactly that class, by name; a returned value, or another exception, differs. A value: the call returned an equal
    literal of one type (``1``, ``True`` and ``1.0`` differ); a raise, or a returned value that is not a literal,
    differs."""
    raised = contracts._derived_raises(expected)
    if raised is not None:
        return observed.get("raises") == raised
    try:
        decided, returned = ast.literal_eval(expected), ast.literal_eval(observed["returns"])
    except (KeyError, ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
        return False
    return type(decided) is type(returned) and decided == returned


def compared(judged: dict, records: list) -> dict:
    """The judge's verdicts with the comparison made by the harness (pure). The judge reads what the intent decides;
    whether that differs from what the call gave is mechanical. A contradiction whose expected value is the very value
    the call returned, or whose ``raises:<Name>`` is the very exception it raised, contradicts nothing, by the judge's
    own reading: it is ``entailed``."""
    observed = {r["id"]: r.get("observed") or {} for r in records if "id" in r}
    out = dict(judged)
    for rid, given in judged.items():
        if str(given.get("verdict")).startswith("contradicts:") and _same_value(given["expected"], observed.get(rid, {})):
            out[rid] = {"verdict": "entailed", "expected": None, "clause": None}
    return out


def asked(node: dict, records: list) -> list:
    """The records the judge reads (pure): each readable one inside the function's declared domain."""
    return [r for r in records if "unread" not in r and not outside_domain(node, r)]


def _evidence(node: dict, qualname: str, records: list) -> dict:
    """What the judge reads for one function (pure): its prose and operations, its declared domain, its intent tests
    and their coverage lines, and each record it is asked about, one line each, by the record's id."""
    doc = node.get("doc") if isinstance(node.get("doc"), dict) else {}
    test = node.get("intent_test") if isinstance(node.get("intent_test"), dict) else {}
    operations = [o for o in doc.get("operations") or [] if isinstance(o, dict)]
    return {
        "qualname": qualname,
        "prose": str(doc.get("prose") or ""),
        "operations": "\n".join(f"- {o.get('category')}: {o.get('what', '')}" for o in operations) or "none",
        "domain": str(node.get("domain") or "none declared"),
        "tests": str(test.get("source") or "").strip(),
        "covers": "\n".join(f"- covers[{j}]: {json.dumps(c, ensure_ascii=False)}" for j, c in enumerate(_covers(node))) or "none",
        "records": "\n".join(f"- {r['id']}: {r['call']} -> {json.dumps(r['observed'], ensure_ascii=False)}" for r in records),
    }


def judge(node: dict, qualname: str, records: list, judge_key: str, chat: Callable | None = None) -> tuple:
    """One call: each readable, in-domain record read against the function's prose, intent tests and coverage lines.
    ``("checked", {"r<i>": judged})``, ``("nothing_to_check", {})``, or the call's ``call_<status>:<reason>``.

    The ``intent-check`` cassette under the judge's own model record (``contract.MODELS[judge_key]``), its reply held
    at decode time to ``judge_form`` and compared with what each call gave by the harness (``compared``); besides the
    call's own codes, ``unknown_model`` (no such profile) and ``call_admitted:bad_verdict:<r<i>>`` (a decoded entry
    ``verdicts`` cannot act on)."""
    sent = asked(node, records)
    if not sent:
        return "nothing_to_check", {}
    model = contracts.MODELS.get(judge_key)
    if model is None:
        return "unknown_model", {}
    ids, citations = [r["id"] for r in sent], cited(node)
    held = {**model, "timeout_s": model.get("timeout_s") or contracts._DEFAULT_TIMEOUT_S}
    cassette = daemon._held(find_cassette("intent-check"), held, system="")
    out = invoke(cassette, _evidence(node, qualname, sent), {"verdicts": judge_form(ids, citations)}, None, chat=chat)
    if out.status != "admitted" or not isinstance(out.values.get("verdicts"), dict):
        return f"call_{out.status}:{out.reason}", {}
    code, judged = verdicts(out.values["verdicts"], ids, citations)
    return ("checked", compared(judged, sent)) if code == "ok" else (f"call_admitted:{code}", {})


# ── The junction ─────────────────────────────────────────────────────────────────────────────────────────────────


def derived(records: list, judged: dict) -> list:
    """The derived intent tests a function's contradictions propose (pure), one per distinct call and value, in record
    order: the call, the value the judge reads the intent as deciding, the clause it cited, provenance ``judge``, and
    the record itself as the witness (``contract.DERIVED_KEYS``)."""
    out: list = []
    for record in records:
        given = judged.get(record.get("id"))
        if not (isinstance(given, dict) and str(given.get("verdict")).startswith("contradicts:")):
            continue
        item = {"call": record["call"], "expected": given["expected"], "clause": given["clause"], "provenance": "judge", "witness": record}
        if all((d["call"], d["expected"]) != (item["call"], item["expected"]) for d in out):
            out.append(item)
    return out


def _handback(qualname: str, ending: str, evidence: dict) -> dict:
    return {"function": qualname, "ending": ending, "evidence": evidence, "receivers": decisions.handback_receivers(ending), "decisions": list(decisions.RECEIVER_DECISIONS)}


def handbacks(qualname: str, records: list, judged: dict, proposed: list, check: str = "checked") -> list:
    """The hand-backs one function's junction leaves (pure), in record order, each routed as every hand-back is
    (``decisions.handback_receivers``). ``intent:contradicts`` with the derived test it proposes; ``intent:not_entailed``,
    ``intent:cannot_tell`` and ``intent:unread`` with the record and its verdict. ``entailed`` and ``outside_domain``
    pass. A ``check`` that left no verdicts (not in ``CHECKED``) adds one ``intent:unchecked`` for the function, with
    the check's code as its evidence: no verdict exists, so nothing is passed."""
    out: list = []
    for record in records:
        given = judged.get(record.get("id"))
        verdict = given.get("verdict") if isinstance(given, dict) else None
        if verdict in (None, "entailed", "outside_domain"):
            continue
        evidence: dict = {"record": record, "judged": given}
        if str(verdict).startswith("contradicts:"):
            ending = decisions.INTENT_CONTRADICTS
            evidence["derived"] = next(d for d in proposed if (d["call"], d["expected"]) == (record["call"], given["expected"]))
        else:
            ending = _ENDINGS.get(verdict, decisions.INTENT_CANNOT_TELL)
        out.append(_handback(qualname, ending, evidence))
    if check not in CHECKED:
        out.append(_handback(qualname, decisions.INTENT_UNCHECKED, {"check": check}))
    return out


def _digest(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return ""


def _relative(unit: Path, pin_file: str) -> str:
    """The pin file's path relative to the unit, as the junction records it (Detective may name it absolutely)."""
    path = Path(pin_file)
    if path.is_absolute() and path.resolve().is_relative_to(unit.resolve()):
        return str(path.resolve().relative_to(unit.resolve()))
    return str(pin_file)


def run(unit: Path, contract: dict, qualname: str, pin_file: str, writer_key: str, chat: Callable | None = None, eng: dict | None = None) -> dict:
    """The junction for one function whose Detective run reached done: its records, the judge's verdicts, the derived
    intent tests its contradictions propose, and its hand-backs, as the ``junction`` shape above.

    Besides that shape it records ``sandbox``, the containment Detective's store was read under
    (``detective.sandbox_state``: its reader re-executes model-written code), and ``check``, the judge call's code
    (``judge``). Under ``checked`` or
    ``nothing_to_check`` every record has a verdict; under any other code only the harness's own (``unread``,
    ``outside_domain``), and the function is handed back once, ``intent:unchecked``, with the code."""
    unit = Path(unit)
    relative = _relative(unit, pin_file)
    node, _kind, _lineage = contracts._find(contract, qualname)
    node = node if isinstance(node, dict) else {}
    key = judge_key(writer_key)
    records = read_records(unit, qualname, relative, eng if eng is not None else detective.engine())
    code, answered = judge(node, qualname, records, key, chat)
    judged: dict = {}
    for record in records:
        if "unread" in record:
            judged[record["id"]] = {"verdict": "unread", "expected": None, "clause": None}
        elif record["id"] in answered:
            judged[record["id"]] = answered[record["id"]]
        elif outside_domain(node, record):
            judged[record["id"]] = {"verdict": "outside_domain", "expected": None, "clause": None}
    proposed = derived(records, judged)
    return {
        "judge": key,
        "writer": writer_key,
        "self_judged": key == writer_key,
        "pin_file": relative,
        "pin_digest": _digest(unit / relative),
        "check": code,
        "sandbox": detective.sandbox_state(),
        "records": records,
        "judged": judged,
        "derived": proposed,
        "handbacks": handbacks(qualname, records, judged, proposed, code),
    }


def reusable(junction: dict, unit: Path) -> bool:
    """Whether admission may reuse a recorded junction: its pin file is unchanged (same digest) and it was judged by a
    model that is not the writer, or is recorded as self-judged.

    Also only when its judge call left verdicts (``check`` ``checked`` or ``nothing_to_check``): a failed check is
    made again, never reused."""
    if not isinstance(junction, dict) or junction.get("check") not in CHECKED:
        return False
    pin, digest, judged_by, writer = junction.get("pin_file"), junction.get("pin_digest"), junction.get("judge"), junction.get("writer")
    if not (isinstance(pin, str) and pin and isinstance(digest, str) and digest and isinstance(judged_by, str) and isinstance(writer, str)):
        return False
    if _digest(Path(unit) / pin) != digest:
        return False
    return junction.get("self_judged") is (judged_by == writer)
