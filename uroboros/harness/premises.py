"""uroboros.harness.premises — a function's typed specification, and the two exact deciders over it
(docs/ARCHITECTURE.md, The build, items 6 to 8).

The contract author translates the brief into premises; the teacher confirms them from a restatement generated here
from the compiled premises, never from the author's wording. Rules are decided by ``entail``; relations are evaluated
at the witness's call inside the sandbox (``detective.sandboxed``), reading only parameters, ``result``, ``raised``,
allowlisted builtins (``contract.RELATION_BUILTINS``) and other functions' defining relations — never written code.

Frozen shapes (change only with the integrator):

judged    What ``decide_witness`` returns for one junction record: the junction's ``judged`` shape,
          ``{"verdict": "entailed" | "contradicts:rule:<id>" | "contradicts:relation:<id>" | "not_entailed" |
          "cannot_tell" | "outside_domain" | "spec_conflict", "expected": "<Python literal>" | "raises:<Name>" |
          "!=<Python literal>" | None, "clause": "<the deciding premise's clause>" | None, "by": [premise ids]}``.
          A contradiction's expected is the outcome the premises entail; when they refute the observed outcome but
          entail none, expected is ``!=<observed literal>``, a derived negative test. ``spec_conflict``: two confirmed
          premises decide different outcomes at this call, or supported premises jointly exclude all authorized
          outcomes. Optional ``grounds`` lists each deciding support as ``{"by": [...], "clause", "expected"}`` while the
          primary fields retain their existing projection.
finding   One authoring-gate result: ``{"function": <qualname>, "code": <code>, "detail": str}``, codes:
          ``premises:missing`` · ``premises:unconfirmed`` · ``premises:uncompilable:<why>`` ·
          ``premises:intent_unsatisfied:<test name>`` (the reference the premises define fails an intent test) ·
          ``premises:uncovered`` (detail names the region; a teacher question before any code) ·
          ``premises:overlap:<id>,<id>`` (two rules decide differently; the author's) ·
          ``premises:reading_differs`` (a supported shared semantic reading disagrees with the authored premises).
readings  Optional output of ``authoring_gate(contract, readings=...)``, keyed by qualified name. Each report
          gives matched, differs or unresolved, with its provenance, blocking findings and residuals.

Besides the frozen shapes:

state     ``state(contract, qualname)``: ``known`` when the function's premises compile, their confirmation is of
          the restatement they compile to now (an edit after confirming unconfirms), and their confirmer is independent
          of their author (``independence``), else ``premises:missing`` · ``premises:unconfirmed`` ·
          ``premises:unattested`` · ``premises:not_independent`` · ``premises:uncompilable:<why>``. Only ``known``
          premises decide a witness.
identity  Who wrote premises (their ``authored``) or confirmed them (their confirmation's ``confirmer``):
          ``{"kind": "person" | "model", "model": <model id> | None, "call": <call or session id>}``
          (``contract._identity_ok``).
check     ``decide_records``'s code for one function's records: ``checked`` · ``nothing_to_check`` (no readable
          record) · a ``state`` other than ``known`` · ``relations_failed:<why>`` (the sandboxed evaluation left no
          answer for pending records: a machine fault, never a verdict. Independent judgments are preserved).

Effects (docs/ARCHITECTURE.md, item 16; frozen, change only with the integrator). In a relation an input's name is
its value before the call: the deciders bind a relation's inputs to literals read from the record's call, and a derived
test to their own literals, apart from the argument the call receives. Each relation evaluates in its own deep
snapshot of that before-state, preserving aliases inside that relation while preventing its mutations from changing
another relation's inputs or observed result. A premise reference similarly snapshots its bound argument graph, so a
dependency cannot mutate its caller's relation. Refusal and defining relations each restart from that reference's
before-state. Teaching's evaluator uses the same snapshot boundary; plain ``reference_source`` functions copy their
argument frames likewise. ``SILENT`` retains its singleton identity across snapshots. No additional after-state is
inferred or observed by this isolation. ``after.<input>`` is the argument object itself after the call, so "the input is not modified" is
``after.ranges == ranges`` and "a new list" is ``raised is not None or result is not after.ranges``.

- ``contract._relation_ok(holds, names, inputs)`` admits ``after.<input>`` (an attribute of the name ``after``) for a
  declared input only. It refuses ``after`` read any other way (bare, subscripted, called, an attribute that is not a
  declared input, bound by a comprehension), and refuses every relation of a function with a parameter named
  ``after``. The name is ``contract.RELATION_AFTER``; it is never among ``contract.RELATION_NAMES``.
- ``compile_premises`` marks a relation that reads ``after`` as an effect: its compiled ``effect`` is True (False for
  every other relation), and an effect is always a property, its ``defines``, ``open`` and ``refusal`` None whatever
  its form. ``effects(compiled)`` names a function's effect relations by id, in order.
- The restatement gains its line explaining before and after (``EFFECTS``) only when some relation is an effect, and
  states an effect relation as ``this effect holds: <holds>``. Nothing else it says changes, so no other function's
  restatement or digest moves.
- The deciders never evaluate an effect relation on a record, which carries no after-state. ``decide_records`` sends
  none to the evaluator and answers each, at every record, ``{"applies": False, "unobserved": True}``: unobserved, it
  neither refutes nor confirms the record. Nor does it bring in the closure: ``_closes`` counts only relations that
  are not effects.
- ``teaching`` derives each effect relation as its own test (kind ``effect``): at each point, the argument bound to a
  name (``x = <literal>``), the call made with it (``f(x)``), and the relation checked with each input bound to its own
  literal and ``after.<input>`` to the argument object. These go beside the literal-call tests, never in their place,
  since Detective's ``call_sites`` reads inputs only from literal calls.
"""

from __future__ import annotations

import ast
import builtins
import copy
import hashlib
import json
import operator
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from . import contract as contracts
from . import detective, entail

MISSING = "premises:missing"
UNCONFIRMED = "premises:unconfirmed"
UNCOMPILABLE = "premises:uncompilable:"
UNCOVERED = "premises:uncovered"
INTENT_UNSATISFIED = "premises:intent_unsatisfied:"
OVERLAP = "premises:overlap:"
READING_DIFFERS = "premises:reading_differs"
# Who may confirm (docs/ARCHITECTURE.md, item 6; the owner, 2026-11-12): never the call that wrote the premises.
UNATTESTED = "premises:unattested"  # a confirmation that records no confirmer, or premises that record no author
NOT_INDEPENDENT = "premises:not_independent"  # confirmed by the same call of the same model that wrote them

CALL_ID = "@call"  # the record's call, pinned as one known premise (entail's frozen form); never a rule's verdict
RESULTS_ID = "results"  # the declared ``results`` closing the outcomes, when they alone refute an observed outcome
OPEN = "open:unstated"  # the outcome no rule names, when ``results`` is not declared: the set stays open
ANSWER_PREFIX = "answer_"  # the premise a teacher's answer to an ask states (``with_answer``): one call, nothing else
# The closure (the integrator, 2026-11-12): a function stated by relations alone returns wherever none of its refusals
# applies. A raise there is refuted by it, cited as ``contradicts:relation:returns``, its expected ``!=raises:<Name>``.
CLOSURE_ID = "returns"
CLOSURE = "Outside its refusals, it returns."
# Effects (item 16): the restatement's line explaining before and after, only where some relation is an effect.
EFFECTS = (
    "In a relation, an input's name is its value before the call, and after.<input> is the object passed as that input, itself, as it is after "
    "the call returns or raises (here: {named}). A relation that reads after states an effect: the intent tests derived from these premises check "
    "it on calls they make; a witness records no after-state, so an effect decides no witness."
)
UNOBSERVED = {"applies": False, "unobserved": True}  # an effect relation's answer at every record (``decide_records``)

_SCALAR = ("int", "float", "str", "bool")
_PYTHON = {"int": int, "float": (int, float), "str": str, "bool": bool, "list": list, "tuple": tuple, "dict": dict}
_WORDS = {"<": "is less than", "<=": "is at most", ">": "is greater than", ">=": "is at least", "==": "is", "!=": "is not"}
_KINDS = {"int": "an integer", "float": "a number", "str": "a string", "bool": "True or False", "list": "a list", "tuple": "a tuple", "dict": "a dict", "any": "any value"}


# ── The call and the declared domain: a tiny interpreter over what contract._domain_ok admits (pure) ──────────────


class _Undecided(Exception):
    """The domain cannot be evaluated at this call, so the record counts as inside it and the deciders read it."""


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


_COLLECTIONS = (list, tuple, set, frozenset, dict, str, bytes)
# What an element's test may raise when the element is malformed (it does not unpack, or its parts are of another type):
# that element does not satisfy the test. ``_Undecided`` is not among them: a domain that cannot be read stays inside.
_MALFORMED = (TypeError, ValueError, ArithmeticError, KeyError, IndexError, AttributeError)


def _unpack(target: ast.AST, item: object) -> dict:
    """One element bound to a generator's target: a name takes it whole, a tuple unpacks it (recursively); an element
    of another shape or length is ``ValueError``, a malformed element."""
    if isinstance(target, ast.Name):
        return {target.id: item}
    if not (isinstance(target, ast.Tuple) and isinstance(item, tuple | list) and len(item) == len(target.elts)):
        raise ValueError("an element that does not unpack")
    out: dict = {}
    for part, value in zip(target.elts, item, strict=True):
        out.update(_unpack(part, value))
    return out


def _quantified(kind: str, generator: ast.GeneratorExp, env: dict) -> bool:
    """``all``/``any`` over one parameter (``contract._domain_generator``): each element bound to the target and the
    test evaluated with it. A malformed element (one that does not unpack, or whose test fails on its parts) does not
    satisfy the test, so ``all`` is False there, never a crash; a parameter that is not a collection satisfies neither.
    One with more than ``_LARGEST`` elements is not evaluated (``_Undecided``)."""
    loop = generator.generators[0]
    if len(generator.generators) != 1 or loop.ifs or not isinstance(loop.iter, ast.Name) or loop.iter.id not in env:
        raise _Undecided
    items = env[loop.iter.id]
    if not isinstance(items, _COLLECTIONS):
        return False
    if len(items) > _LARGEST:
        raise _Undecided
    for item in items:
        try:
            held = bool(_value(generator.elt, {**env, **_unpack(loop.target, item)}))
        except _MALFORMED:
            held = False
        if held is (kind == "any"):
            return held
    return kind == "all"


def _value(node: ast.AST, env: dict) -> object:
    """A domain expression's value with the parameters bound in ``env``: names, constants, tuples, boolean operators,
    ``not`` and unary signs, arithmetic, comparisons, ``isinstance``/``len``, and ``all``/``any`` over one parameter's
    elements (``_quantified``) (``contract._domain_ok``)."""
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
        if node.func.id in ("all", "any") and len(node.args) == 1 and isinstance(node.args[0], ast.GeneratorExp):
            return _quantified(node.func.id, node.args[0], env)
        args = [_value(a, env) for a in node.args]
        if node.func.id == "len" and len(args) == 1:
            return len(args[0])
        if node.func.id == "isinstance" and len(args) == 2:
            return isinstance(args[0], args[1])
    raise _Undecided


def parameters(node: dict) -> ast.arguments | None:
    """The function's parameters, from its filled signature or else its template's."""
    signature = node.get("signature") or (node.get("ast_template") or {}).get("signature") if isinstance(node, dict) else None
    if not isinstance(signature, dict):
        return None
    status, args = contracts.ast_from_json(signature.get("args"), "arguments")
    return args if status == "ok" else None


def bound(call: str, args: ast.arguments) -> dict:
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


_UNEVALUABLE = (_Undecided, SyntaxError, TypeError, ValueError, ArithmeticError, KeyError, RecursionError, MemoryError)


def _outside(node: dict, env: dict) -> bool:
    """Whether bound values lie outside the function's declared ``domain``: False when none is declared, or when it
    cannot be evaluated at these values."""
    domain = node.get("domain") if isinstance(node, dict) else None
    if not contracts._domain_ok(domain):
        return False
    try:
        return not _value(ast.parse(domain, mode="eval").body, env)
    except _UNEVALUABLE:
        return False


def outside_domain(node: dict, record: dict) -> bool:
    """Whether a record's call lies outside the function's declared ``domain`` (False when none is declared).

    The domain is evaluated by a small interpreter, never ``eval``, over the call's arguments bound to the function's
    parameters. Only a domain that evaluates, and is false, puts a record outside: one that cannot be evaluated at
    this call (an argument that is not a literal, a call that does not bind, an operation that fails or would build an
    enormous value) leaves the record inside, so the deciders read it."""
    call = record.get("call") if isinstance(record, dict) else None
    args = parameters(node) if isinstance(node, dict) else None
    if not isinstance(call, str) or args is None:
        return False
    try:
        env = bound(call, args)
    except _UNEVALUABLE:
        return False
    return _outside(node, env)


# ── Compiling a function's premises (pure) ───────────────────────────────────────────────────────────────────────


def _canonical(outcome: str) -> str:
    """An outcome in one spelling: ``returns:<repr of the literal>`` or ``raises:<Name>`` (``returns:"a"`` is
    ``returns:'a'``)."""
    kind, _, rest = outcome.partition(":")
    return f"returns:{ast.literal_eval(rest)!r}" if kind == "returns" else outcome


def _observed(observed: object) -> str:
    """A record's observed outcome as an outcome: ``returns:<repr>``, its text kept when it is no literal, or
    ``raises:<Name>``."""
    observed = observed if isinstance(observed, dict) else {}
    if "raises" in observed:
        return f"raises:{observed['raises']}"
    text = str(observed.get("returns"))
    try:
        return f"returns:{ast.literal_eval(text)!r}"
    except _UNEVALUABLE:
        return f"returns:{text}"


def _expected(outcome: str) -> str:
    """An outcome as a derived test's ``expected``: the literal, or ``raises:<Name>``."""
    kind, _, rest = outcome.partition(":")
    return rest if kind == "returns" else outcome


def _statable(expected: str) -> bool:
    """Whether a derived test can state ``expected`` (``contract._derived_ok``'s reading)."""
    plain = expected.removeprefix("!=")
    if contracts._derived_raises(plain) is not None or contracts._derived_type(expected) is not None:
        return True
    try:
        ast.literal_eval(plain)
    except _UNEVALUABLE:
        return False
    return True


def _entail_type(kind: object) -> object:
    """A declared input's type as ``entail`` reads it, or None for one rules cannot read (a collection, ``any``)."""
    if kind in _SCALAR:
        return kind
    if isinstance(kind, dict) and isinstance(kind.get("enum"), list):
        return ("enum", tuple(kind["enum"]))
    return None


def _reads(tree: ast.AST) -> set:
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}


def _after(holds: str) -> list:
    """The inputs a relation reads after the call, ``after.<input>``, in the order first read (pure); ``[]`` for a
    relation that is not an effect."""
    found = [
        n.attr for n in ast.walk(ast.parse(holds, mode="eval"))
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == contracts.RELATION_AFTER
    ]
    return list(dict.fromkeys(found))


def effects(compiled: dict) -> list:
    """A function's effect relations by id, in order (pure): those that read ``after``, which the deciders never
    evaluate on a record (``UNOBSERVED``) and ``teaching`` checks on calls it makes."""
    return [r["id"] for r in compiled["relations"] if r.get("effect")]


def _equality(tree: ast.AST) -> tuple | None:
    """``<left> == <right>`` as ``(left, right)``, or None."""
    if isinstance(tree, ast.Compare) and len(tree.ops) == 1 and isinstance(tree.ops[0], ast.Eq):
        return tree.left, tree.comparators[0]
    return None


def _defines(holds: str) -> tuple:
    """What a defining relation gives the result: ``(expression, open)``, or ``(None, None)`` for a property.

    Two forms define, and only these (the integrator, 2026-11-12: one form, the guarded ``raised is not None or
    result == <e>`` stays a property): ``result == <e>`` (either way round), defining it everywhere its ``when``
    holds; and ``SILENT if <open> else result == <e>``, defining it except where ``<open>`` holds, a region the premises
    leave open on purpose. Neither ``<e>`` nor ``<open>`` reads ``result`` or ``raised``. Where a refusal relation's
    condition holds, no definition applies."""
    tree = ast.parse(holds, mode="eval").body
    opened = None
    if isinstance(tree, ast.IfExp) and isinstance(tree.body, ast.Name) and tree.body.id == "SILENT" and not _reads(tree.test) & {"result", "raised"}:
        opened, tree = ast.unparse(tree.test), tree.orelse
    pair = _equality(tree)
    for named, other in (pair, pair[::-1]) if pair else ():
        if isinstance(named, ast.Name) and named.id == "result" and not _reads(other) & {"result", "raised"}:
            return ast.unparse(other), opened
    return None, None


def _refusal(holds: str, conditions: list) -> dict | None:
    """A refusal relation, ``(raised == '<Exception>') == <condition>`` (either way round) with no ``when``: the call is
    refused with that exception exactly where the condition holds. ``{"exception", "cond"}``, or None. The exception is
    a name in a string: ``raised == None`` (or ``True``, ``False``) names none, so that relation is a property."""
    pair = _equality(ast.parse(holds, mode="eval").body)
    if conditions or pair is None:
        return None
    for named, other in (pair, pair[::-1]):
        inner = _equality(named)
        if inner is None or _reads(other) & {"result", "raised"}:
            continue
        for raised, exception in (inner, inner[::-1]):
            if isinstance(raised, ast.Name) and raised.id == "raised" and isinstance(exception, ast.Constant) and isinstance(exception.value, str) and contracts._derived_raises(f"raises:{exception.value}"):
                return {"exception": exception.value, "cond": ast.unparse(other)}
    return None


def _when(qualname: str, conditions: list, types: dict) -> object:
    """A conjunction of ``[parameter, comparison, constant]`` as an entail formula, None for always; ``""`` when a
    condition reads an input rules cannot read."""
    literals = [entail.Literal(f"{qualname}.{name}", op, value) for name, op, value in conditions]
    if any(literal.key not in types for literal in literals):
        return ""
    return entail.AllOf(tuple(literals)) if literals else None


def _signature(node: dict, inputs: dict) -> dict:
    """How the function binds its arguments, for the references: its parameters by position and by keyword only,
    and each default as its source; from its signature, or the premises' inputs in their order when it has none."""
    args = parameters(node)
    if args is None:
        return {"positional": list(inputs), "keyword": [], "defaults": {}}
    positional = [a.arg for a in [*args.posonlyargs, *args.args]]
    defaults = {name: ast.unparse(d) for name, d in zip(positional[len(positional) - len(args.defaults):], args.defaults, strict=True)}
    defaults.update({a.arg: ast.unparse(d) for a, d in zip(args.kwonlyargs, args.kw_defaults, strict=True) if d is not None})
    return {"positional": positional, "keyword": [a.arg for a in args.kwonlyargs], "defaults": defaults}


def compile_premises(contract: dict, qualname: str) -> dict | str:
    """A function's premises compiled for both deciders: its ``entail.Premise`` rules with integer-normalised
    comparisons and one joint result enumeration, its relations as checked expressions, its types; or a refusal code
    (``premises:missing`` · ``premises:uncompilable:<why>``).

    The compiled form: ``qualname``, ``function``; ``inputs`` as declared and ``signature`` (how a call binds);
    ``types``, each input rules can read under its key ``<qualname>.<parameter>``; ``result_key``
    (``<qualname>.result``); ``results``, the declared outcomes in one spelling, ``[]`` when the set is open; ``rules``,
    each ``{"id", "when", "then", "clause", "premise"}`` (the condition triples, the outcome, and the entail premise
    ``when -> result == then``; entail normalises integer comparisons, ``x <= 12`` being ``x < 13``); ``relations``,
    each ``{"id", "when", "holds", "defines", "open", "refusal", "clause", "formula", "effect"}`` (``defines`` the
    expression a defining relation gives the result and ``open`` where it leaves the result open, ``_defines``;
    ``refusal`` the exception a refusal relation raises and its condition, ``_refusal``; ``formula`` its ``when`` for
    entail, ``""`` when it reads a collection; ``effect`` whether it reads ``after.<input>``, and then ``defines``,
    ``open`` and ``refusal`` are None: an effect is a property); ``status``,
    ``confirmation`` and ``authored`` as written. The declared domain stays the function's own (``domain``), read where it is needed by
    the one interpreter that evaluates it (``outside_domain``), in any form ``contract._domain_ok`` admits.

    Why a structurally valid set of premises can still be refused (``<why>``): ``structure`` (the contract's own check
    fails), ``inputs`` (the inputs are not the function's parameters), ``rule:<id>:not_scalar`` (a condition reads a
    collection), ``rule:<id>:<entail's formula problem>`` (``op_not_for_type`` for an ordering on a str, bool or
    enumerated input; ``value_not_of_type`` for a constant of another type), the same for ``relation:<id>`` conditions.
    """
    node = contracts._find(contract, qualname)[0] if isinstance(contract, dict) else None
    if not isinstance(node, dict) or "premises" not in node:
        return MISSING
    premises = node["premises"]
    if not contracts._premises_ok(premises, contracts._function_names_of(node)):
        return f"{UNCOMPILABLE}structure"
    inputs = dict(premises["inputs"])
    signature = _signature(node, inputs)
    if parameters(node) is not None and set(signature["positional"] + signature["keyword"]) != set(inputs):
        return f"{UNCOMPILABLE}inputs"
    types = {f"{qualname}.{name}": _entail_type(kind) for name, kind in inputs.items() if _entail_type(kind) is not None}
    result_key = f"{qualname}.result"
    rules = []
    for rule in premises.get("rules") or []:
        when = _when(qualname, rule["when"], types)
        if when == "":
            return f"{UNCOMPILABLE}rule:{rule['id']}:not_scalar"
        problem = entail.formula_problem(when, types) if when is not None else "ok"
        if problem != "ok":
            return f"{UNCOMPILABLE}rule:{rule['id']}:{problem.partition(':')[0]}"
        then = _canonical(rule["then"])
        premise = entail.Premise(rule["id"], when, entail.Literal(result_key, "==", then), "known")
        rules.append({"id": rule["id"], "when": [list(c) for c in rule["when"]], "then": then, "clause": rule["clause"], "premise": premise})
    relations = []
    for relation in premises.get("relations") or []:
        formula = _when(qualname, relation["when"], types)
        problem = entail.formula_problem(formula, types) if formula not in (None, "") else "ok"
        if problem != "ok":
            return f"{UNCOMPILABLE}relation:{relation['id']}:{problem.partition(':')[0]}"
        effect = bool(_after(relation["holds"]))  # an effect is always a property, whatever its form
        defines, opened = (None, None) if effect else _defines(relation["holds"])
        result_type = contracts._relation_result_type(ast.parse(relation["holds"], mode="eval").body)
        relations.append({
            "id": relation["id"], "when": [list(c) for c in relation["when"]], "holds": relation["holds"], "defines": defines, "open": opened,
            "refusal": None if effect else _refusal(relation["holds"], relation["when"]), "clause": relation["clause"], "formula": formula, "effect": effect,
            **({"result_type": result_type} if result_type is not None else {}),
        })
    doc = node.get("doc")
    source_links = doc.get("premise_source_links") if isinstance(doc, dict) else None
    if source_links is not None and not _source_links_ok(source_links, doc.get("prose"), {row["id"] for row in [*rules, *relations]}):
        return f"{UNCOMPILABLE}source_links"
    return {
        "qualname": qualname,
        "function": node["function"],
        "inputs": inputs,
        "signature": signature,
        "types": types,
        "result_key": result_key,
        "results": [_canonical(r) for r in premises.get("results") or []],
        "rules": rules,
        "relations": relations,
        "status": premises["status"],
        "confirmation": premises.get("confirmation"),
        "authored": premises.get("authored"),
        "domain": node.get("domain"),
        **({"source_links": source_links} if source_links is not None else {}),
        "unexpressed": [{**item, "code": cited(node, item["test"])} if item.get("test") else dict(item) for item in premises.get("unexpressed") or []],
    }


def _source_links_ok(links, prose, known):
    if not isinstance(prose, str) or not isinstance(links, dict) or set(links) != {"clauses", "domain"} or not isinstance(links["clauses"], dict):
        return False
    if not set(links["clauses"]) <= known:
        return False
    identities = {}
    for rows in [*links["clauses"].values(), links["domain"]]:
        if not isinstance(rows, list):
            return False
        for row in rows:
            if (not isinstance(row, dict) or set(row) != {"id", "start", "end", "text"}
                    or not isinstance(row["id"], str)
                    or type(row["start"]) is not int or type(row["end"]) is not int
                    or not 0 <= row["start"] < row["end"] <= len(prose)
                    or prose[row["start"]:row["end"]] != row["text"]):
                return False
            if identities.setdefault(row["id"], row) != row:
                return False
    return True


def cited(node: dict, name: str) -> str | None:
    """The code of the intent test ``name`` as a confirmation binds it (pure): the test and every top-level definition
    of the function's intent tests it reaches by name or by a parameter (a helper, a constant, a fixture),
    transitively, each canonical (``ast.unparse``: what runs, not how it is laid out), in the source's order; ``None``
    when the intent tests define no test of that name. The restatement shows it, so the digest a confirmation records
    covers it: a cited test edited after the confirmation leaves the premises unconfirmed."""
    try:
        body = ast.parse(((node.get("intent_test") or {}).get("source")) or "").body
    except SyntaxError:
        return None
    defined: dict = {}
    for item in body:
        if isinstance(item, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            defined.setdefault(item.name, item)
        elif isinstance(item, ast.Assign | ast.AnnAssign):
            for target in item.targets if isinstance(item, ast.Assign) else [item.target]:
                for leaf in ast.walk(target):
                    if isinstance(leaf, ast.Name):
                        defined.setdefault(leaf.id, item)
    test = defined.get(name)
    if not isinstance(test, ast.FunctionDef | ast.AsyncFunctionDef):
        return None
    reached, todo = [test], [test]
    while todo:
        for leaf in ast.walk(todo.pop()):
            names = [leaf.id] if isinstance(leaf, ast.Name) else [leaf.arg] if isinstance(leaf, ast.arg) else []
            for found in names:
                if found in defined and all(defined[found] is not r for r in reached):
                    reached.append(defined[found])
                    todo.append(defined[found])
    return "\n".join(ast.unparse(item) for item in body if any(item is r for r in reached))


# ── The restatement and its confirmation ─────────────────────────────────────────────────────────────────────────


def _kind_words(kind: object) -> str:
    if isinstance(kind, dict):
        return "one of " + ", ".join(repr(v) for v in kind["enum"])
    return _KINDS.get(str(kind), str(kind))


def _outcome_words(outcome: str) -> str:
    kind, _, rest = outcome.partition(":")
    return f"it returns {rest}" if kind == "returns" else f"it raises {rest}"


def _conditions_words(conditions: list) -> str:
    return " and ".join(f"{name} {_WORDS[op]} {value!r}" for name, op, value in conditions) if conditions else ""


def _closes(compiled: dict) -> bool:
    """Whether the closure applies to a function: it is stated by relations alone. Rules close their outcomes by the
    declared ``results`` instead, so a function with rules is left to them. An effect relation does not count: it
    says what the call does to its arguments, never decides a record, and so never brings the closure in."""
    return any(not r.get("effect") for r in compiled["relations"]) and not compiled["rules"]


def restatement(compiled: dict) -> str:
    """The premises in plain words, generated from the compiled form, for the teacher to confirm or correct.

    Every line is built from the compiled premises: the inputs and their types, whether the outcomes are closed and
    which they are, each rule as its conditions and outcome, each relation as its condition and its expression (an
    effect as such, with one line saying what before and after mean, only where some relation is an effect, so no
    other restatement changes); the declared domain the premises speak within; and each obligation of the brief they cannot decide, with where it is
    held instead (``unexpressed``), and the code of the intent test it cites as holding it (``cited``), so a
    confirmation binds that code too and a confirmer judges whether it holds the obligation. The author's wording appears only quoted, as each premise's clause. The status
    and the confirmation are not part of it, so confirming changes nothing it says. The domain is: a confirmer must
    see where the premises apply (an independent confirmation, 2026-11-12, rejected premises whose restatement hid
    it), so an answer that declares a domain is re-confirmed by the teacher who gave it (``answer.apply_answers``)."""
    lines = [f"{compiled['qualname']}({', '.join(compiled['inputs'])})"]
    lines += [f"  {name} is {_kind_words(kind)}." for name, kind in compiled["inputs"].items()]
    if compiled.get("domain"):
        lines.append(f"  These premises speak only where {compiled['domain']}. Outside it nothing is decided: a call there is recorded, never asked.")
    if compiled["results"]:
        lines.append("  Its outcome is exactly one of these, and nothing else: " + "; ".join(_outcome_words(o) for o in compiled["results"]) + ".")
    elif compiled["rules"]:
        lines.append("  Its outcomes are open: where no rule applies, nothing is decided.")
    for rule in compiled["rules"]:
        when = _conditions_words(rule["when"])
        lines.append(f"  Rule {rule['id']}: {'when ' + when if when else 'always'}, {_outcome_words(rule['then'])}. The brief: {json.dumps(rule['clause'], ensure_ascii=False)}")
    for relation in compiled["relations"]:
        when = _conditions_words(relation["when"])
        lines.append(f"  Relation {relation['id']}: {'when ' + when if when else 'always'}, {_relation_words(relation)}. The brief: {json.dumps(relation['clause'], ensure_ascii=False)}")
    if _closes(compiled):
        lines.append(f"  {CLOSURE}")
    if compiled["relations"]:
        lines.append("  In a relation, result is the value returned (None when it raises) and raised is the name of the exception raised (None when it returns).")
    after = list(dict.fromkeys(name for r in compiled["relations"] if r.get("effect") for name in _after(r["holds"])))
    if after:
        lines.append("  " + EFFECTS.format(named="; ".join(f"after.{name} is the object passed as {name}" for name in after)))
    if any(_reads(ast.parse(r["holds"], mode="eval")) & set(contracts.RELATION_NAMES) for r in compiled["relations"]):
        lines.append("  SILENT marks a case the premises leave open, a question for the teacher; refuses(f, ...) is whether f's premises refuse that call.")
    lines += unexpressed_lines(compiled)
    if "source_links" in compiled:
        lines.append("  Original source positions: " + json.dumps(compiled["source_links"], ensure_ascii=False, sort_keys=True))
    return "\n".join(lines) + "\n"


def unexpressed_lines(compiled: dict) -> list:
    """Each obligation the premises cannot decide, with where it is held and the code of the intent test it cites: the
    lines shared by the legacy ``restatement`` (whose bytes ``digest`` hashes) and the review view (``premises_review``)."""
    lines: list = []
    for item in compiled.get("unexpressed") or []:
        lines.append(f"  Not decided by these premises, which can decide only what a call returns or raises: {json.dumps(item['clause'], ensure_ascii=False)}. It is held by {item['held_by']}.")
        if item.get("test") and item.get("code") is None:
            lines.append(f"    The intent tests define no test named {item['test']}.")
        elif item.get("test"):
            lines.append(f"    The intent test {item['test']}, as it runs (and what of the intent tests it reaches):")
            lines += [f"      {line}" if line else "" for line in item["code"].splitlines()]
    return lines


def _relation_words(relation: dict) -> str:
    """What one relation says, in the restatement: a refusal, a definition (with the region it leaves open), or a
    property as its expression."""
    if relation["refusal"] is not None:
        refused = relation["refusal"]
        return f"it raises {refused['exception']} exactly when {refused['cond']}, and then no definition applies"
    if relation["defines"] is not None and relation["open"] is not None:
        return f"the result is {relation['defines']}, except where {relation['open']}, which the premises leave open"
    if relation["defines"] is not None:
        return f"the result is {relation['defines']}"
    if relation.get("effect"):
        return f"this effect holds: {relation['holds']}"
    if "result_type" in relation:
        return f"if it returns, its exact built-in Python return type is {relation['result_type']}"
    return f"this holds: {relation['holds']}"


def digest(compiled: dict) -> str:
    """The sha256 of the restatement, as a confirmation records it."""
    return hashlib.sha256(restatement(compiled).encode("utf-8")).hexdigest()


def named(identity: object) -> str:
    """An identity as the records name it (pure): ``<kind>:<call>`` (``person:teacher-1``, ``model:call-7``); ``unrecorded``
    for anything that is not an identity (``contract._identity_ok``)."""
    return f"{identity['kind']}:{identity['call'].strip()}" if contracts._identity_ok(identity) else "unrecorded"


def independence(authored: object, confirmer: object) -> str:
    """Whether a confirmer may confirm premises that author wrote (pure): the falsifiability law applied to the premises
    (``self_confirming_cannot_certify``), as the owner decided it (2026-11-12): «An LLM CAN provide that confirmation,
    just not the SAME call with the SAME model that is also doing the writing».

    ``known`` · ``premises:unattested`` (either is not a recorded identity, ``contract._identity_ok``: independence
    cannot be shown, so it fails closed) · ``premises:not_independent`` (the same model in the same call; a person has
    no model, so for a person the same call)."""
    if not (contracts._identity_ok(authored) and contracts._identity_ok(confirmer)):
        return UNATTESTED
    same = all((authored[key] or "").strip() == (confirmer[key] or "").strip() for key in ("model", "call"))
    # The rule as the owner wrote it. A stricter policy (a different model altogether) would compare the models alone.
    return NOT_INDEPENDENT if same else "known"


def _state(compiled: dict | str) -> str:
    if isinstance(compiled, str):
        return compiled
    confirmation = compiled["confirmation"]
    if not (compiled["status"] == "known" and isinstance(confirmation, dict) and confirmation.get("restatement") == digest(compiled)):
        return UNCONFIRMED
    return independence(compiled.get("authored"), confirmation.get("confirmer"))


def _unattested(authored: object, confirmation: dict) -> str:
    """Why a confirmation that matches its restatement still cannot count: which identity is not recorded."""
    if not contracts._identity_ok(authored):
        return f"the premises do not record who wrote them (authored), so the confirmation by {confirmation.get('by')} cannot be shown independent of their author"
    return f"the confirmation by {confirmation.get('by')} does not record who confirmed (confirmer), so it cannot be shown independent of the author, {named(authored)}"


def _explained(compiled: dict | str) -> str:
    if isinstance(compiled, str):
        return {MISSING: "the function states no premises: nothing can decide its witnesses"}.get(compiled, "the premises do not compile")
    now = digest(compiled)
    held, confirmation, authored = _state(compiled), compiled["confirmation"], compiled.get("authored")
    if held == "known":
        confirmer = confirmation["confirmer"]
        same = f", the author's model {authored['model']} in another call" if confirmer["kind"] == "model" and confirmer["model"] == authored["model"] else ""
        return f"confirmed by {confirmation['by']} ({named(confirmer)}), independent of the author ({named(authored)}){same} (sha256 {now})"
    if held == UNATTESTED:
        return f"{_unattested(authored, confirmation)} (sha256 {now})"
    if held == NOT_INDEPENDENT:
        return f"the confirmation by {confirmation['by']} was made in the call that wrote the premises ({named(authored)}), and a call cannot confirm what it wrote (sha256 {now})"
    if isinstance(confirmation, dict):
        return f"the confirmation by {confirmation.get('by')} is stale: it confirmed the restatement with sha256 {confirmation.get('restatement')}, and the premises now restate as sha256 {now}"
    return f"the teacher has not confirmed this restatement (sha256 {now})"


def explain(contract: dict, qualname: str) -> str:
    """Why a function's premises are in the ``state`` they are, in a sentence: who confirmed them, independent of whom
    (and that the confirmer is the author's model in another call, when it is); that the teacher has not; that the
    confirmation is stale (it names a restatement the premises no longer compile to); that the premises record no
    author, or the confirmation no confirmer (``premises:unattested``); or that the confirmation was made in the
    author's own call (``premises:not_independent``)."""
    return _explained(compile_premises(contract, qualname))


def state(contract: dict, qualname: str) -> str:
    """Whether a function's premises can decide its witnesses: ``known`` when they compile, their confirmation is of
    the restatement they compile to now, and their confirmer is independent of their author (``independence``), else
    ``premises:missing`` · ``premises:unconfirmed`` (never confirmed, or edited since: the digest no longer matches) ·
    ``premises:unattested`` (the confirmation records no confirmer, or the premises no author) ·
    ``premises:not_independent`` (confirmed in the call that wrote them) · ``premises:uncompilable:<why>``."""
    return _state(compile_premises(contract, qualname))


def refusal(code: str, authored: object, confirmer: object) -> str:
    """Why ``confirm`` refused a confirmer, in a sentence, for the one confirming (pure): ``""`` for any other code."""
    if code == UNATTESTED:
        return "the premises do not record who wrote them (authored): the contract writer records their author in the form and re-seats it, then a confirmer independent of that author confirms them"
    if code == NOT_INDEPENDENT:
        return f"the confirmer ({named(confirmer)}) is the call that wrote these premises ({named(authored)}): a person, or a model call other than the one that wrote them, confirms them"
    return ""


def confirm(contract: dict, qualname: str, by: str, confirmer: dict) -> tuple:
    """``("confirmed", contract)`` with the function's premises' status ``known`` and the confirmation recorded (who by
    name, the digest of the restatement confirmed, and the confirmer's identity), or ``(code, contract)``.

    The codes: ``bad_confirmer`` (no one named, or a confirmer that is not an identity, ``contract._identity_ok``) ·
    ``compile_premises``'s · ``premises:unattested`` (the premises record no author, so no confirmer can be shown
    independent of it) · ``premises:not_independent`` (the confirmer is the author's own call: ``independence``).
    ``refusal`` says why in words. The contract given is never changed."""
    if not isinstance(by, str) or not by.strip() or not contracts._identity_ok(confirmer):
        return "bad_confirmer", contract
    compiled = compile_premises(contract, qualname)
    if isinstance(compiled, str):
        return compiled, contract
    independent = independence(compiled["authored"], confirmer)
    if independent != "known":
        return independent, contract
    new = copy.deepcopy(contract)
    premises = contracts._find(new, qualname)[0]["premises"]
    premises["status"] = "known"
    recorded = {"kind": confirmer["kind"], "model": confirmer["model"].strip() if confirmer["model"] else None, "call": confirmer["call"].strip()}
    premises["confirmation"] = {"by": by.strip(), "restatement": digest(compiled), "confirmer": recorded}
    return "confirmed", new


# ── The evaluator: references and relations, in a sandboxed interpreter ─────────────────────────────────────────
#
# Run as ``python -I -B -c _EVALUATOR`` with a JSON spec on stdin, under ``detective.sandboxed``; or written as the
# module an intent-test file imports, for the authoring gate. Every function is a reference computed from its premises
# (its refusals, its rules, then its defining relations), so a relation that names another function reads that
# function's definition, recursively, and never written code; ``refuses(f, ...)`` reads only f's refusals. Its own names start with ``_premise`` so that no contract's
# function shadows one.

_EVALUATOR = r'''
import ast as _premise_ast
import builtins as _premise_builtins
from copy import deepcopy as _premise_snapshot
import json as _premise_json
import sys as _premise_sys


class PremisesUndecided(Exception):
    """No premise decides the result at this call: a region the premises leave undecided."""


class PremisesSilent(Exception):
    """The premises leave the result open here on purpose (``SILENT``): a question for the teacher."""


class PremisesConflict(Exception):
    """Two premises decide different outcomes at this call."""


class PremisesDefineNoResult(Exception):
    """The function's premises state properties only, or it has none: they define no result to compute."""


class PremisesNotBoolean(Exception):
    """A relation or a refusal's condition evaluated to something other than True, False or SILENT."""


class _PremiseSilent:
    """``SILENT``: what a relation evaluates to where the premises leave the case open."""

    def __repr__(self):
        return "SILENT"

    def __deepcopy__(self, memo):
        return self


_PREMISE_SILENT = _PremiseSilent()
_PREMISE_OPS = {
    "<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b, "==": lambda a, b: a == b, "!=": lambda a, b: a != b,
}


def _premise_when(conditions, env):
    return all(_PREMISE_OPS[op](env[name], value) for name, op, value in conditions)


def _premise_truth(value, what):
    if value is not True and value is not False:
        raise PremisesNotBoolean(f"{what} gave {type(value).__name__}")
    return value


def _premise_bind(params, args, kwargs):
    names, keywords, defaults = params["positional"], params["keyword"], params["defaults"]
    if len(args) > len(names):
        raise TypeError(f"{len(args)} arguments for {len(names)} parameters")
    env = dict(zip(names, args))
    for key, value in kwargs.items():
        if key in env or key not in names + keywords:
            raise TypeError(f"unexpected argument {key}")
        env[key] = value
    for name in names + keywords:
        if name not in env:
            if name not in defaults:
                raise TypeError(f"missing argument {name}")
            env[name] = _premise_ast.literal_eval(defaults[name])
    return _premise_snapshot(env)


def _premise_fired(name, function, env):
    fired = sorted({outcome for when, outcome in function["rules"] if _premise_when(when, env)})
    if len(fired) > 1:
        raise PremisesConflict(f"{name}: {', '.join(fired)}")
    return fired[0] if fired else None


def _premise_refusal(name, function, env, space):
    """The exception the function's premises refuse this call with, or None: a refusal relation whose condition holds,
    else a rule that fires with a raise."""
    for exception, cond in function["refusals"]:
        names = {**space, **_premise_snapshot(env)}
        value = eval(cond, names)
        if value is _PREMISE_SILENT:
            raise PremisesSilent(f"{name}: the premises leave {env} open")
        if _premise_truth(value, f"{name}: the refusal condition {cond}"):
            return exception
    fired = _premise_fired(name, function, env)
    return fired.partition(":")[2] if fired and fired.startswith("raises:") else None


def _premise_reference(name, function, space):
    def reference(*args, **kwargs):
        env = _premise_bind(function["params"], args, kwargs)
        refused = _premise_refusal(name, function, env, space)
        if refused is not None:
            raise space[refused]()
        fired = _premise_fired(name, function, env)
        if fired:
            return _premise_ast.literal_eval(fired.partition(":")[2])
        silent = False
        for when, expression, opened in function["defines"]:
            names = {**space, **_premise_snapshot(env)}
            if not _premise_when(when, env):
                continue
            if opened is not None and _premise_truth(eval(opened, names), f"{name}: where {opened}"):
                silent = True
                continue
            return eval(expression, names)
        if silent:
            raise PremisesSilent(f"{name}: the premises leave {env} open")
        if not function["rules"] and not function["defines"]:
            raise PremisesDefineNoResult(name)
        raise PremisesUndecided(f"{name}: no premise decides {env}")

    def refusal(*args, **kwargs):
        return _premise_refusal(name, function, _premise_bind(function["params"], args, kwargs), space)

    reference.__name__ = name
    reference._premise_refusal = refusal
    return reference


def _premise_refuses(function, *args, **kwargs):
    """``refuses(f, *args)``: whether f's premises refuse that call, by its refusal relations and its raising rules,
    never by computing its result."""
    return function._premise_refusal(*args, **kwargs) is not None


def _premise_scope(spec):
    allowed = {name: getattr(_premise_builtins, name) for name in spec["builtins"] if hasattr(_premise_builtins, name)}
    space = {"__builtins__": allowed}
    given = {"SILENT": _PREMISE_SILENT, "refuses": _premise_refuses}
    space.update({name: given[name] for name in spec["names"]})
    for name in spec["exceptions"]:
        found = getattr(_premise_builtins, name, None)
        space[name] = found if isinstance(found, type) and issubclass(found, BaseException) else type(name, (Exception,), {})
    for name, function in spec["functions"].items():
        space[name] = _premise_reference(name, function, space)
    return space


def _premise_same(got, expected):
    """A definition's comparison: type and value, recursively, as the rules compare outcomes (``1``, ``1.0`` and
    ``True`` are three results). A list, tuple or dict compares its items so; a set or frozenset its members by
    (type, value)."""
    if type(got) is not type(expected):
        return False
    if isinstance(got, (list, tuple)):
        return len(got) == len(expected) and all(_premise_same(a, b) for a, b in zip(got, expected))
    if isinstance(got, dict):
        return got.keys() == expected.keys() and all(_premise_same(got[k], expected[k]) for k in got)
    if isinstance(got, (set, frozenset)):
        return {(type(x), x) for x in got} == {(type(y), y) for y in expected}
    return got == expected


def _premise_failed(error):
    kind = "not_boolean" if isinstance(error, PremisesNotBoolean) else type(error).__name__
    return {"applies": True, "holds": None, "error": f"relations_failed:{kind}", "detail": f"{type(error).__name__}: {error}"[:300]}


def _premise_case(relations, names, observed_type=None):
    """Every relation at one call. A definition compares the result with the value it defines by type and value
    (``_premise_same``); a property keeps Python's own semantics. A refusal relation first gives its condition; where one holds, no definition
    applies, and where one is SILENT neither it nor any definition applies (whether the call is refused is open, so
    its value is too), nor any property to a call that raised (a guarded property would agree with any raise). A refusal decides only whether the call raises: where its condition fails and the call did not raise its
    exception, it says nothing of the value, so it does not apply. A relation that evaluates to SILENT does not apply;
    True holds, False refutes, anything else fails."""
    before = names
    refusing, silenced, broken, conds = False, False, None, {}
    for relation in relations:
        if relation["refusal"] is not None:
            try:
                value = eval(relation["refusal"]["cond"], _premise_snapshot(before))
                conds[relation["id"]] = value if value is _PREMISE_SILENT else _premise_truth(value, "the refusal condition")
                silenced = silenced or value is _PREMISE_SILENT
                refusing = refusing or conds[relation["id"]] is True
            except Exception as error:
                conds[relation["id"]], broken = error, broken or error
    verdicts = {}
    for relation in relations:
        try:
            names = _premise_snapshot(before)
            if not _premise_when(relation["when"], names):
                verdicts[relation["id"]] = {"applies": False}
                continue
            if relation["refusal"] is not None:
                cond = conds[relation["id"]]
                if isinstance(cond, Exception):
                    raise cond
                if cond is _PREMISE_SILENT:
                    verdicts[relation["id"]] = {"applies": False, "silent": True, "cond": "silent"}
                    continue
                exception = relation["refusal"]["exception"]
                holds = (names["raised"] == exception) == cond
                if holds and not cond:
                    verdicts[relation["id"]] = {"applies": False, "cond": False}  # not refused, not raised: nothing of the value
                    continue
                expected = None if holds else f"raises:{exception}" if cond else f"!=raises:{exception}"
                verdicts[relation["id"]] = {"applies": True, "holds": holds, "forces": cond, "expected": expected, "cond": cond}
                continue
            if relation["defines"] is not None:
                if broken is not None:
                    raise broken
                if refusing:
                    verdicts[relation["id"]] = {"applies": False}
                    continue
                if silenced:
                    verdicts[relation["id"]] = {"applies": False, "silent": True}
                    continue
                if relation["open"] is not None and eval(relation["open"], dict(names)):
                    verdicts[relation["id"]] = {"applies": False, "silent": True}
                    continue
                defined = eval(relation["defines"], dict(names))
                if "result" not in names:
                    raise NameError("result: the call returned no literal")
                holds = _premise_same(names["result"], defined)
                verdicts[relation["id"]] = {"applies": True, "holds": holds, "forces": True, "expected": None if holds else repr(defined)}
                continue
            if relation["defines"] is None and silenced and names["raised"] is not None:
                # Whether this call is refused is open, so a raise here is open too: no property may agree with it.
                verdicts[relation["id"]] = {"applies": False, "silent": True}
                continue
            if "result_type" in relation:
                if names["raised"] is not None:
                    verdicts[relation["id"]] = {"applies": False}
                    continue
                if observed_type is None:
                    verdicts[relation["id"]] = {"applies": True, "holds": None, "error": "relations_failed:result_type_unobserved"}
                    continue
                verdicts[relation["id"]] = {"applies": True, "holds": observed_type == relation["result_type"]}
                continue
            value = eval(relation["holds"], dict(names))
            if value is _PREMISE_SILENT:
                verdicts[relation["id"]] = {"applies": False, "silent": True}
                continue
            holds = _premise_truth(value, "the relation")
            expected = repr(eval(relation["defines"], dict(names))) if not holds and relation["defines"] is not None else None
            verdicts[relation["id"]] = {"applies": True, "holds": holds, "forces": relation["defines"] is not None, "expected": expected}
        except Exception as error:  # a relation that cannot be evaluated at this call
            verdicts[relation["id"]] = _premise_failed(error)
    return verdicts


def _premise_relations(spec, space):
    out = []
    for case in spec["cases"]:
        names = dict(space)
        names.update({key: _premise_ast.literal_eval(value) for key, value in case["env"].items()})
        names["raised"] = case["raised"]
        if case["raised"] is not None:
            names["result"] = None
        else:
            try:
                names["result"] = _premise_ast.literal_eval(case["result"])
            except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                pass  # no literal returned: a relation that reads the result cannot be evaluated
        observed_type = case.get("result_type")
        actual_type = observed_type if observed_type is not None and "result" in names and type(names["result"]).__name__ == observed_type else None
        out.append(_premise_case(spec["relations"], names, actual_type))
    return out


def _premise_call(spec, space):
    args = [_premise_ast.literal_eval(a) for a in spec["args"]]
    kwargs = {key: _premise_ast.literal_eval(value) for key, value in spec["kwargs"].items()}
    try:
        value = space[spec["function"]](*args, **kwargs)
    except Exception as error:
        return {"raises": type(error).__name__, "message": str(error)[:300]}
    return {"returns": repr(value)}


if __name__ == "__main__":
    _premise_spec = _premise_json.loads(_premise_sys.stdin.read())
    _premise_task = {"relations": _premise_relations, "call": _premise_call}[_premise_spec["task"]]
    print(_premise_json.dumps(_premise_task(_premise_spec, _premise_scope(_premise_spec))))
'''


def _definition(compiled: dict | str, node: dict) -> dict:
    """One function as the evaluator builds its reference: how it binds, its refusal relations, its rules, and its
    defining relations (each with the region it leaves open); none of any for a function whose premises cannot be used,
    so that calling it is ``PremisesDefineNoResult``."""
    if isinstance(compiled, str):
        inputs = (node.get("premises") or {}).get("inputs") if isinstance(node.get("premises"), dict) else None
        return {"params": _signature(node, inputs if isinstance(inputs, dict) else {}), "refusals": [], "rules": [], "defines": []}
    relations = compiled["relations"]
    return {
        "params": compiled["signature"],
        "refusals": [[r["refusal"]["exception"], r["refusal"]["cond"]] for r in relations if r["refusal"] is not None],
        "rules": [[rule["when"], rule["then"]] for rule in compiled["rules"]],
        "defines": [[r["when"], r["defines"], r["open"]] for r in relations if r["defines"] is not None],
    }


def _spec(contract: dict, confirmed: bool) -> dict:
    """What the evaluator reads for a contract: the allowlisted builtins and the relation names
    (``contract.RELATION_NAMES``), every exception a premise raises, and every module-level function's definition by
    its name. ``confirmed``: only premises the teacher confirmed define a result (the deciders); otherwise every set
    that compiles does (the authoring gate, before confirmation)."""
    functions: dict = {}
    exceptions: set = set()
    for qualname in contracts.call_order(contract):
        node, _kind, lineage = contracts._find(contract, qualname)
        if any(contracts._find(contract, parent)[1] == "class" for parent in lineage):
            continue  # a method has no module-level reference
        compiled = compile_premises(contract, qualname)
        usable = compiled if isinstance(compiled, dict) and (not confirmed or _state(compiled) == "known") else MISSING
        functions.setdefault(node["function"], _definition(usable, node))
        if isinstance(compiled, dict):
            exceptions |= {r["then"].partition(":")[2] for r in compiled["rules"] if r["then"].startswith("raises:")}
            exceptions |= {r["refusal"]["exception"] for r in compiled["relations"] if r["refusal"] is not None}
    return {"builtins": sorted(contracts.RELATION_BUILTINS), "names": sorted(contracts.RELATION_NAMES), "exceptions": sorted(exceptions), "functions": functions}


def _python(eng: dict | None) -> str:
    return (eng or {}).get("python") or sys.executable


def _evaluate(spec: dict, eng: dict | None = None, timeout_s: float = 120) -> tuple:
    """One run of the evaluator under the sandbox, in a scratch folder it alone may write: ``("ok", its answer)`` or
    ``(why, None)``: ``timeout`` · ``os:<error>`` · ``exit_<code>`` · ``unreadable``."""
    with tempfile.TemporaryDirectory(prefix="uroboros-premises-") as folder:
        command = detective.sandboxed([_python(eng), "-I", "-B", "-c", _EVALUATOR], Path(folder))
        try:
            done = subprocess.run(command, input=json.dumps(spec), cwd=folder, text=True, capture_output=True, check=False, timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return "timeout", None
        except OSError as exc:
            return f"os:{type(exc).__name__}", None
    if done.returncode != 0:
        return f"exit_{done.returncode}", None
    try:
        return "ok", json.loads(done.stdout)
    except ValueError:
        return "unreadable", None


# ── Deciding a witness ───────────────────────────────────────────────────────────────────────────────────────────


def _judged(verdict: str, expected: str | None = None, clause: str | None = None, by: list | tuple = ()) -> dict:
    return {"verdict": verdict, "expected": expected, "clause": clause, "by": list(by)}


def _typed(compiled: dict, env: dict) -> bool:
    """Whether each argument is of its declared input type (an int is not a bool; an enumerated input one of its
    values, by type and value): a call outside the declared types is outside the domain."""
    for name, kind in compiled["inputs"].items():
        if name not in env:
            return False
        value = env[name]
        if isinstance(kind, dict):
            if not any(type(value) is type(member) and value == member for member in kind["enum"]):
                return False
        elif kind != "any" and (isinstance(value, bool) and kind != "bool" or not isinstance(value, _PYTHON[kind])):
            return False
    return True


def _results_clause(compiled: dict) -> str:
    return "the declared outcomes: " + "; ".join(_outcome_words(outcome) for outcome in compiled["results"])


def _rules_say(compiled: dict, env: dict, observed: str) -> dict | None:
    """What the rules decide at the call, by ``entail.decide`` with the call pinned: ``{"say": "force" | "refute" |
    "conflict" | "cannot", "by", "expected", "clause"}``; None when no rule decides it."""
    if not compiled["rules"]:
        if compiled["results"] and observed not in compiled["results"]:
            return {"say": "refute", "by": [RESULTS_ID], "expected": None, "clause": _results_clause(compiled)}
        return None
    result_key = compiled["result_key"]
    pins = tuple(entail.Literal(key, "==", env[key.rpartition(".")[2]]) for key in compiled["types"])
    premises = [entail.Premise(CALL_ID, None, entail.AllOf(pins), "known"), *(rule["premise"] for rule in compiled["rules"])]
    outcomes = compiled["results"] or list(dict.fromkeys([*(rule["then"] for rule in compiled["rules"]), observed, OPEN]))
    types = {**compiled["types"], result_key: ("enum", tuple(outcomes))}
    clauses = {rule["id"]: rule["clause"] for rule in compiled["rules"]}

    def ids(decision: entail.Decision) -> list:
        return [i for i in decision.proof if i != CALL_ID]

    asked = entail.decide(premises, entail.Literal(result_key, "==", observed), types)
    if asked.result == entail.INCONSISTENT:
        return {"say": "conflict", "by": ids(asked), "expected": None, "clause": None}
    if asked.result == entail.ENTAILED:
        found = ids(asked)
        return {"say": "force", "by": found, "expected": None, "clause": clauses.get(found[0]) if found else None}
    if asked.result == entail.UNSUPPORTED:
        return {"say": "cannot", "by": [], "expected": None, "clause": None}
    if asked.result != entail.REFUTED:
        return None
    for outcome in (o for o in outcomes if o not in (observed, OPEN)):
        decided = entail.decide(premises, entail.Literal(result_key, "==", outcome), types)
        if decided.result == entail.ENTAILED:
            found = ids(decided)
            return {"say": "refute", "by": found, "expected": _expected(outcome), "clause": clauses.get(found[0]) if found else None}
    found = ids(asked) or [RESULTS_ID]
    clause = clauses.get(found[0]) or _results_clause(compiled)
    return {"say": "refute", "by": found, "expected": None, "clause": clause}


def _rule_grounds(compiled: dict, env: dict, observed: str, said: dict) -> list:
    """Recover independent fired rules even though entail.decide returns one proof."""
    if said["say"] != "refute":
        return []
    grounds = []
    for rule in compiled["rules"]:
        if rule["id"] in said["by"]:
            continue
        single = _rules_say({**compiled, "rules": [rule], "results": []}, env, observed)
        if single is not None and single["say"] == "refute":
            grounds.append(single)
    if compiled["results"] and observed not in compiled["results"] and RESULTS_ID not in said["by"]:
        grounds.append({"say": "refute", "by": [RESULTS_ID], "expected": None, "clause": _results_clause(compiled)})
    return grounds


def _relations_say(compiled: dict, evaluated: dict) -> list:
    """What each relation decides at the call, from the evaluator's answer. One that does not apply there (its
    ``when`` fails, it evaluates to ``SILENT``, or it is a definition where a refusal's condition holds) decides
    nothing. A definition that holds, or a refusal whose condition holds and was obeyed, forces the observed outcome;
    any other relation that holds only agrees with it. One that fails refutes it, with the value a definition computes
    there, or ``raises:<Exception>`` for a refusal whose condition holds. One that cannot be evaluated, or evaluates to
    anything but True, False or SILENT, cannot tell, its why ``relations_failed:<why>``."""
    out = []
    for relation in compiled["relations"]:
        said = evaluated.get(relation["id"]) or {"applies": True, "holds": None, "error": "relations_failed:unanswered"}
        if not said.get("applies"):
            continue
        rid, clause = relation["id"], relation["clause"]
        if said.get("holds") is None:
            out.append({"say": "cannot", "by": [rid], "expected": None, "clause": clause, "why": said.get("error") or "relations_failed:unanswered"})
        elif said["holds"]:
            out.append({"say": "force" if said.get("forces") else "agree", "by": [rid], "expected": None, "clause": clause})
        else:
            expected = said.get("expected")
            out.append({"say": "refute", "by": [rid], "expected": expected if isinstance(expected, str) and _statable(expected) else None, "clause": clause})
    return out


def _closure_say(compiled: dict, evaluated: dict, observed: str) -> dict | None:
    """The closure at one call (``CLOSURE``): where a function stated by relations alone (``_closes``) has every refusal
    condition decided and False (none, when it states no refusal), the call must return, so a raise is refuted with
    expected ``!=raises:<Name>``. Where any refusal condition holds, is ``SILENT`` or could not be evaluated, the closure
    does not apply; nor to a call that returned (the closure decides whether it raises, never its value)."""
    if not _closes(compiled) or not observed.startswith("raises:"):
        return None
    for relation in (r for r in compiled["relations"] if r["refusal"] is not None):
        if (evaluated.get(relation["id"]) or {}).get("cond") is not False:
            return None
    return {"say": "refute", "by": [CLOSURE_ID], "expected": f"!={observed}", "clause": CLOSURE}


def _verdict(says: list, observed: str, result_types: dict | None = None) -> dict:
    """The record's verdict from what each premise decides at its call (pure).

    Two premises that cannot both hold there are ``spec_conflict``: rules inconsistent at the call, an outcome one
    premise forces and another refutes, two refutations naming different outcomes, or one naming the outcome another
    forbids (``x`` and ``!=x``). Otherwise any refutation is a contradiction, cited by the first that names the outcome
    the premises give (rules before relations, the closure last), its expected that outcome; else by the first that
    names what the outcome must not be (``!=<outcome>``); else ``!=<observed>``. Then a premise that cannot be evaluated is ``cannot_tell``,
    its ``clause`` naming why (``relations_failed:<why>``); a premise that forces or agrees with the outcome makes it
    ``entailed``; and with none deciding it is ``not_entailed``."""
    by_say = {kind: [s for s in says if s["say"] == kind] for kind in ("conflict", "refute", "force", "agree", "cannot")}
    if by_say["conflict"]:
        return _judged("spec_conflict", by=[i for s in by_say["conflict"] for i in s["by"]])
    refutes = by_say["refute"]
    if refutes:
        values = {s["expected"] for s in refutes if s["expected"] is not None and not s["expected"].startswith("!=")}
        forbidden = {s["expected"][2:] for s in refutes if s["expected"] is not None and s["expected"].startswith("!=")}
        if by_say["force"] or len(values) > 1 or values & forbidden:
            return _judged("spec_conflict", by=[i for s in [*by_say["force"], *refutes] for i in s["by"]])
        named = [s for s in refutes if s["expected"] is not None]
        chosen = next((s for s in named if not s["expected"].startswith("!=")), named[0] if named else refutes[0])
        expected = chosen["expected"] if chosen["expected"] is not None else "!=" + _expected(observed)
        if not _statable(expected):
            return _judged("cannot_tell", by=chosen["by"])
        verdict = f"contradicts:{chosen.get('kind', 'relation')}:{chosen['by'][0]}"
        result_types = result_types or {}
        result_type = result_types.get(chosen["by"][0])
        judgment = _judged(verdict, f"type:{result_type}" if result_type else expected, chosen["clause"], chosen["by"])
        if len(refutes) > 1:
            grounds = []
            for ground in refutes:
                kind = result_types.get(ground["by"][0])
                ground_expected = f"type:{kind}" if kind else ground["expected"] or "!=" + _expected(observed)
                grounds.append({"by": ground["by"], "clause": ground["clause"],
                                "expected": ground_expected if _statable(ground_expected) else None})
            judgment["grounds"] = grounds
        return judgment
    if by_say["cannot"]:
        return _judged("cannot_tell", None, by_say["cannot"][0].get("why"), [i for s in by_say["cannot"] for i in s["by"]])
    agreeing = [*by_say["force"], *by_say["agree"]]
    if agreeing:
        return _judged("entailed", None, agreeing[0]["clause"], [i for s in agreeing for i in s["by"]])
    return _judged("not_entailed")


def _witness_parameters(node: dict, compiled: dict) -> ast.arguments:
    supplied = parameters(node)
    if supplied is not None:
        return supplied
    fallback = ast.parse(f"def f({', '.join(compiled['inputs'])}): pass").body[0]
    assert isinstance(fallback, ast.FunctionDef)
    return fallback.args


def conflicts_at_calls(contract: dict, qualname: str, calls: list[str]) -> list[dict]:
    """Check confirmed authority at existing concrete calls without sampling a candidate."""
    from . import premise_conflict

    compiled = compile_premises(contract, qualname)
    if not calls or isinstance(compiled, str) or _state(compiled) != "known":
        return []
    node = contracts._find(contract, qualname)[0]
    args = _witness_parameters(node, compiled)
    conflicts = []
    for call in calls:
        try:
            env = bound(call, args)
        except _UNEVALUABLE:
            continue
        if _typed(compiled, env) and (judged := premise_conflict.at_bound_call(compiled, env, call)) is not None:
            conflicts.append({"call": call, "judged": judged})
    return conflicts


def decide_records(contract: dict, qualname: str, records: list, eng: dict | None = None) -> tuple:
    """Each readable record of one function decided by its confirmed premises: ``(check, {"r<i>": judged})``.

    The check is ``nothing_to_check`` when no record is readable; else the premises' ``state`` when it is not
    ``known`` (nothing is decided by unconfirmed premises); else ``relations_failed:<why>`` when the sandboxed
    evaluation of the relations left no answer; else ``checked``, with every readable record judged: ``outside_domain``
    for a call whose arguments are not of the declared input types or that lies outside the declared domain,
    ``cannot_tell`` for one that does not bind to the parameters, and otherwise ``_verdict`` over the rules (through
    ``entail``) and the relations (all of one function's records in one sandboxed run). An effect relation is never
    evaluated: it is unobserved at every record (``UNOBSERVED``), and neither refutes nor confirms one."""
    from . import premise_conflict

    readable = [r for r in records if isinstance(r, dict) and "unread" not in r and isinstance(r.get("call"), str) and isinstance(r.get("id"), str)]
    if not readable:
        return "nothing_to_check", {}
    node = contracts._find(contract, qualname)[0]
    compiled = compile_premises(contract, qualname)
    state_code = _state(compiled)
    if isinstance(compiled, str) or state_code != "known":
        return state_code, {}
    args = _witness_parameters(node, compiled)
    judged: dict = {}
    pending: list = []
    for record in readable:
        try:
            env = bound(record["call"], args)
        except _UNEVALUABLE:
            judged[record["id"]] = _judged("cannot_tell")
            continue
        if not _typed(compiled, env) or _outside(node, env):
            judged[record["id"]] = _judged("outside_domain")
            continue
        conflict = premise_conflict.at_bound_call(compiled, env, record["call"])
        if conflict is not None:
            judged[record["id"]] = conflict
            continue
        pending.append((record, env))
    # An effect relation is never evaluated on a record, which carries no after-state: it is unobserved at each one.
    unobserved = {rid: dict(UNOBSERVED) for rid in effects(compiled)}
    observable = [r for r in compiled["relations"] if not r.get("effect")]
    result_types = {r["id"]: r["result_type"] for r in observable if "result_type" in r}
    evaluated: list = [dict(unobserved) for _ in pending]
    if observable and pending:
        cases = []
        for record, env in pending:
            observed = record.get("observed") if isinstance(record.get("observed"), dict) else {}
            cases.append({"env": {k: repr(v) for k, v in env.items()}, "raised": observed.get("raises"), "result": observed.get("returns"),
                          **({"result_type": record.get("result_type")} if result_types else {})})
        relation_keys = {"id", "when", "holds", "defines", "open", "refusal", "result_type"}
        relations = [{key: value for key, value in r.items() if key in relation_keys} for r in observable]
        code, answer = _evaluate({**_spec(contract, confirmed=True), "task": "relations", "relations": relations, "cases": cases}, eng)
        if code != "ok" or not isinstance(answer, list) or len(answer) != len(pending):
            return f"relations_failed:{code if code != 'ok' else 'shape'}", judged
        evaluated = [{**unobserved, **said} if isinstance(said, dict) else said for said in answer]
    for (record, env), relation_answer in zip(pending, evaluated, strict=True):
        observed = _observed(record.get("observed"))
        said = _rules_say(compiled, env, observed)
        says = [{**said, "kind": "rule"}] if said is not None else []
        if said is not None:
            says += [{**support, "kind": "rule"} for support in _rule_grounds(compiled, env, observed, said)]
        says += [{**s, "kind": "relation"} for s in _relations_say(compiled, relation_answer)]
        closure = _closure_say(compiled, relation_answer, observed)
        says += [{**closure, "kind": "relation"}] if closure is not None else []
        judged[record["id"]] = _verdict(says, observed, result_types)
    return "checked", judged


def decide_witness(contract: dict, qualname: str, record: dict, eng: dict | None = None) -> dict:
    """One junction record (``junction`` record shape) decided by the function's confirmed premises: its rules through
    ``entail``, its relations evaluated in the sandbox at the record's call. Returns a ``judged`` shape.

    ``decide_records`` for this one record. A record its premises cannot decide at all (they are not ``known``, or
    the sandboxed evaluation failed) is ``cannot_tell``, its ``by`` empty: the junction names why, by its check."""
    _code, judged = decide_records(contract, qualname, [record], eng)
    return judged.get(record.get("id") if isinstance(record, dict) else None) or _judged("cannot_tell")


# ── The reference the premises define ────────────────────────────────────────────────────────────────────────────


class ReferenceRaised(Exception):
    """The reference raised an exception that is not a builtin one: its name and message, as the evaluator gave
    them."""


def _defines_result(compiled: dict) -> bool:
    """Rules over a closed outcome set, or a defining relation: the premises compute a result. A teacher's answer
    defines one call only (``with_answer``), so it alone does not make the premises define the function."""
    defining = [r for r in compiled["relations"] if r["defines"] is not None and not r["id"].startswith(ANSWER_PREFIX)]
    return bool(compiled["results"] and compiled["rules"]) or bool(defining)


def reference(contract: dict, qualname: str) -> Callable | None:
    """The function the premises define, where they define one (rules over a closed outcome set, or a defining
    relation ``result == <expression>``), for running the intent tests against the premises; None when they only
    state properties.

    Each call runs the evaluator under the sandbox, with every function of the contract defined by its premises,
    confirmed or not (the reference is the author's check, before the teacher's). Its arguments must be literals. It
    returns the value the premises give, or raises: the builtin exception they name, ``ReferenceRaised`` for another
    (``PremisesUndecided`` where no premise decides the call, ``PremisesConflict`` where two do differently), or
    ``RuntimeError`` when the evaluation itself failed."""
    compiled = compile_premises(contract, qualname)
    if isinstance(compiled, str) or not _defines_result(compiled):
        return None
    spec = _spec(contract, confirmed=False)
    name = compiled["function"]

    def defined(*args: object, **kwargs: object) -> object:
        code, out = _evaluate({**spec, "task": "call", "function": name, "args": [repr(a) for a in args], "kwargs": {k: repr(v) for k, v in kwargs.items()}})
        if code != "ok" or not isinstance(out, dict):
            raise RuntimeError(f"premises reference {qualname}: {code}")
        if "raises" in out:
            builtin = getattr(builtins, out["raises"], None)
            if isinstance(builtin, type) and issubclass(builtin, Exception):
                raise builtin(out.get("message") or "")
            raise ReferenceRaised(out["raises"], out.get("message"))
        return ast.literal_eval(out["returns"])

    defined.__name__ = name
    return defined


def _reference_names(contract: dict) -> dict:
    """Each module-level function's name to its qualname, in call order; a method has no module-level reference."""
    names: dict = {}
    for qualname in contracts.call_order(contract):
        node, _kind, lineage = contracts._find(contract, qualname)
        if not any(contracts._find(contract, parent)[1] == "class" for parent in lineage):
            names.setdefault(node["function"], qualname)
    return names


def _reference_expression(text: str, names: dict, reads: set) -> str | None:
    """One premise expression as source, ``refuses(f, *args)`` read as ``_refuses_f(*args)``, each function it reads
    added to ``reads`` as ``(name, "reference" | "refusal")``; None when it reads ``SILENT``."""
    tree = ast.parse(text, mode="eval")
    for call in [n for n in ast.walk(tree) if isinstance(n, ast.Call)]:
        first = call.args[0] if call.args else None
        if isinstance(call.func, ast.Name) and call.func.id == "refuses" and isinstance(first, ast.Name) and first.id in names:
            call.func, call.args = ast.Name(f"_refuses_{first.id}", ast.Load()), call.args[1:]
    for name in (n.id for n in ast.walk(tree) if isinstance(n, ast.Name)):
        if name == "SILENT":
            return None
        if name in names:
            reads.add((name, "reference"))
        elif name.startswith("_refuses_") and name.removeprefix("_refuses_") in names:
            reads.add((name.removeprefix("_refuses_"), "refusal"))
    return ast.unparse(ast.fix_missing_locations(tree).body)


def _reference_guarded(conditions: list, then: str) -> str:
    """One statement of a function body, under its conjunction of ``[parameter, comparison, constant]`` conditions."""
    if not conditions:
        return f"    {then}"
    return "    if " + " and ".join(f"{name} {op} {value!r}" for name, op, value in conditions) + f":\n        {then}"


def _reference_premises(contract: dict, qualname: str, kind: str) -> dict | str:
    """One function's compiled premises, or the code they cannot render as ``kind`` under: a reference must define the
    result everywhere; a refusal predicate reads only refusals."""
    compiled = compile_premises(contract, qualname)
    if isinstance(compiled, str) or kind == "refusal":
        return compiled
    defining = [r for r in compiled["relations"] if r["defines"] is not None]
    if not _defines_result(compiled):
        return "reference:properties"
    if any(r["open"] is not None for r in defining):
        return "reference:silent"
    if not compiled["rules"] and all(r["when"] for r in defining):
        return "reference:partial"
    for finding in _coverage(compiled, contracts._find(contract, qualname)[0]):
        return "reference:overlap" if finding["code"].startswith(OVERLAP) else "reference:uncovered"
    return compiled


def _reference_parameters(signature: dict) -> str:
    """A compiled signature as a ``def``'s parameter list, defaults and keyword-only parameters included."""
    def one(name: str) -> str:
        return name + (f"={signature['defaults'][name]}" if name in signature["defaults"] else "")

    params = [one(p) for p in signature["positional"]]
    if signature["keyword"]:
        params += ["*", *(one(p) for p in signature["keyword"])]
    return ", ".join(params)


def _reference_frame(signature: dict, functions: dict) -> tuple:
    """Plain reference setup and reset: copy one argument graph per relation, retaining its aliases."""
    params = signature["positional"] + signature["keyword"]
    taken = set(params) | set(functions)

    def fresh(stem: str) -> str:
        name = stem
        while name in taken:
            name += "_"
        taken.add(name)
        return name

    snapshot, before = fresh("_premise_snapshot"), fresh("_premise_before")
    frame = "(" + ", ".join(params) + ("," if params else "") + ")"
    setup = [f"    from copy import deepcopy as {snapshot}", f"    {before} = {snapshot}({frame})"]
    reset = f"    {', '.join(params)}, = {snapshot}({before})" if params else "    pass"
    return setup, reset


def _reference_function(contract: dict, names: dict, name: str, kind: str, reads: set, raised: set) -> tuple:
    """One function's reference (``kind`` ``reference``), or the predicate of its refusals (``refusal``), as source:
    ``("ok", source)`` or ``(code, "")``. Each function its expressions read is added to ``reads``, each exception it
    raises to ``raised``."""
    compiled = _reference_premises(contract, names[name], kind)
    if isinstance(compiled, str):
        return compiled, ""
    refusing = kind == "refusal"
    body, reset = _reference_frame(compiled["signature"], names)
    for refusal in (r["refusal"] for r in compiled["relations"] if r["refusal"] is not None):
        raised.add(refusal["exception"])
        cond = _reference_expression(refusal["cond"], names, reads)
        if cond is None:
            return "reference:silent", ""
        statement = "return True" if refusing else f"raise {refusal['exception']}"
        body.extend([reset, f"    if {cond}:\n        {statement}"])
    for rule in compiled["rules"]:
        outcome, _, value = rule["then"].partition(":")
        if outcome == "raises":
            raised.add(value)
            body.extend([reset, _reference_guarded(rule["when"], "return True" if refusing else f"raise {value}")])
        elif not refusing:
            body.extend([reset, _reference_guarded(rule["when"], f"return {value}")])
    if refusing:
        body.append("    return False")
    for relation in (r for r in compiled["relations"] if r["defines"] is not None and not refusing):
        value = _reference_expression(relation["defines"], names, reads)
        if value is None:
            return "reference:silent", ""
        body.extend([reset, _reference_guarded(relation["when"], f"return {value}")])
    head = f"def {'_refuses_' if refusing else ''}{name}({_reference_parameters(compiled['signature'])}):\n"
    return "ok", head + "\n".join(body) + "\n"


def reference_source(contract: dict, qualname: str) -> tuple:
    """The reference the premises define, as plain Python (pure): ``("ok", source)`` or ``(code, "")``.

    The source is one module defining the function, and every function its premises read, each as the evaluator
    computes it (``_premise_reference``): its refusal relations first, each ``if <condition>: raise <Exception>``; then
    its rules in rule order, a guarded if-chain, each ``if <conditions>: return <literal>`` or ``raise <Exception>``;
    then its defining relations in order, each ``return <expression>``, guarded by its ``when``. The parameters bind as
    the function's signature does. A copied argument frame starts each relation; aliases within the frame remain, and
    mutation cannot reach another relation or the caller's objects. A function the premises read is defined by its own reference source, and
    ``refuses(f, ...)`` reads f's refusals (its refusal conditions and raising rules) through a predicate
    ``_refuses_<f>``, never by computing f. An exception that is not a builtin one is declared as a class. The
    functions follow the contract's call order.

    Only premises that define the result everywhere render: rules that cover their region with no overlap (the
    authoring gate's ``_coverage``), or an unconditional definition, and nothing left ``SILENT``. Codes, with
    ``@<qualname>`` appended when the code is about a function the premises read: ``compile_premises``'s
    (``premises:missing`` · ``premises:uncompilable:<why>``) · ``reference:method`` (a method has no module-level
    reference) · ``reference:properties`` (the premises state properties only, so they define no result) ·
    ``reference:silent`` (a region is left open on purpose) · ``reference:uncovered`` (a region no premise decides) ·
    ``reference:overlap`` (two rules decide one point differently) · ``reference:partial`` (only conditional
    definitions, and no rules to cover the rest)."""
    node, _kind, lineage = contracts._find(contract, qualname) if isinstance(contract, dict) else (None, "", ())
    if not isinstance(node, dict) or any(contracts._find(contract, parent)[1] == "class" for parent in lineage):
        return "reference:method", ""
    names, target = _reference_names(contract), node["function"]
    pending, done, raised = [(target, "reference")], {}, set()
    while pending:
        item = pending.pop()
        if item in done:
            continue
        reads: set = set()
        code, done[item] = _reference_function(contract, names, *item, reads, raised)
        if code != "ok":
            return code + ("" if item[0] == target else f"@{names[item[0]]}"), ""
        pending.extend(reads - set(done))
    parts = [f"class {e}(Exception):\n    pass\n" for e in sorted(raised) if not isinstance(getattr(builtins, e, None), type)]
    parts += [done[(name, kind)] for name in names for kind in ("reference", "refusal") if (name, kind) in done]
    return "ok", "\n\n".join(parts)


# ── A teacher's answer, as a premise ─────────────────────────────────────────────────────────────────────────────


def with_answer(contract: dict, qualname: str, name: str, call: str, outcome: str, clause: str) -> tuple:
    """The premise a teacher's answer to an ask states, added to the function's premises (pure): ``("added",
    contract)``, or ``(code, contract)`` unchanged: ``premises:missing`` · ``premises:uncompilable:<why>`` ·
    ``unbound`` (the call does not bind to the parameters as literals of their declared types).

    The answer decides one call and nothing else, so the premise pins every argument. Over inputs a rule can read,
    it is a point rule: ``when`` each argument ``==`` its value, ``then`` the outcome (added to a closed ``results``
    when they do not name it). Otherwise it is a relation that leaves every other call open, ``SILENT if not
    (<p> == <v> and ...) else result == <value>`` (or ``raised == '<Name>'``), never one that holds vacuously
    elsewhere and so would entail what nothing decides. Its id is ``answer_<name>``, made unique. ``outcome`` is
    ``returns:<literal>`` or ``raises:<Name>``. Confirming the premises again is the caller's (``answer``), since the
    answer is the teacher's own word."""
    compiled = compile_premises(contract, qualname)
    if isinstance(compiled, str):
        return compiled, contract
    node = contracts._find(contract, qualname)[0]
    args = parameters(node) or ast.parse(f"def f({', '.join(compiled['inputs'])}): pass").body[0].args
    try:
        env = bound(call, args)
    except _UNEVALUABLE:
        return "unbound", contract
    if not _typed(compiled, env):
        return "unbound", contract
    new = copy.deepcopy(contract)
    held = contracts._find(new, qualname)[0]["premises"]
    taken = {item["id"] for key in ("rules", "relations") for item in held.get(key) or []}
    pid, k = f"{ANSWER_PREFIX}{name}", 2
    while pid in taken:
        pid, k = f"{ANSWER_PREFIX}{name}_{k}", k + 1
    inputs = held["inputs"]
    if all(_entail_type(kind) is not None for kind in inputs.values()):
        if held.get("results") and outcome not in [_canonical(r) for r in held["results"]]:
            held["results"].append(outcome)
        held.setdefault("rules", []).append({"id": pid, "when": [[p, "==", env[p]] for p in inputs], "then": outcome, "clause": clause})
    else:
        pins = " and ".join(f"{p} == {env[p]!r}" for p in inputs)
        kind, _, rest = outcome.partition(":")
        said = f"result == {rest}" if kind == "returns" else f"raised == {rest!r}"
        held.setdefault("relations", []).append({"id": pid, "when": [], "holds": f"SILENT if not ({pins}) else {said}", "clause": clause})
    return "added", new


# ── The authoring gate ───────────────────────────────────────────────────────────────────────────────────────────


def _finding(qualname: str, code: str, detail: str) -> dict:
    return {"function": qualname, "code": code, "detail": detail}


HELD_BY_MISSING = "premises:held_by_missing:"


def _held_by(qualname: str, node: dict, compiled: dict) -> list:
    """Each ``unexpressed`` obligation that names the intent test holding it (``test``) must name a test the function's
    intent tests define (``cited``): a claim premises cannot decide must at least point at something real. Whether the
    test truly holds the obligation is the confirmer's to judge, from its code in the restatement."""
    return [
        _finding(qualname, HELD_BY_MISSING + item["test"], f"the obligation {item['clause']!r} names the intent test {item['test']}, which the intent tests do not define")
        for item in compiled.get("unexpressed") or []
        if item.get("test") and cited(node, item["test"]) is None
    ]


def _implication(rule: dict) -> object:
    """A compiled rule as one formula, ``not when or then``, for asking whether other premises entail it."""
    then = rule["premise"].then
    return then if rule["premise"].when is None else entail.AnyOf((entail.Not(rule["premise"].when), then))


def _reading(contract: dict, qualname: str, node: dict, compiled: dict, eng: dict | None = None) -> dict:
    """Compare the complete GSE reading with the author's premises without confirming either."""
    from . import semantic_gate

    return semantic_gate.compare(contract, qualname, node, compiled, eng=eng)


def _point(assignment: dict, qualname: str) -> str:
    return ", ".join(f"{key.removeprefix(qualname + '.')}={value!r}" for key, value in assignment.items())


def _coverage(compiled: dict, node: dict) -> list:
    """The coverage findings for one function's rules (``entail.cover`` over a sample from their thresholds), inside
    its declared domain: each region no premise decides (one ``premises:uncovered`` naming the points) and each set
    of premises deciding differently at one point (``premises:overlap:<ids>``). A conditional defining relation
    decides where its condition holds; an unconditional one decides everywhere, and then there is nothing to cover."""
    rules = compiled["rules"]
    defining = [r for r in compiled["relations"] if r["defines"] is not None]
    if not rules or any(not r["when"] for r in defining):
        return []
    qualname, result_key = compiled["qualname"], compiled["result_key"]
    pseudo = [r for r in defining if r["formula"] not in ("", None)]
    premises = [rule["premise"] for rule in rules] + [entail.Premise(r["id"], r["formula"], entail.Literal(result_key, "==", f"relation:{r['id']}"), "known") for r in pseudo]
    outcomes = compiled["results"] or [*(rule["then"] for rule in rules), OPEN]
    types = {**compiled["types"], result_key: ("enum", tuple(dict.fromkeys([*outcomes, *(f"relation:{r['id']}" for r in pseudo)])))}
    keys = tuple(dict.fromkeys(f"{qualname}.{name}" for p in [*rules, *pseudo] for name, _op, _value in p["when"]))
    try:
        found = entail.cover(premises, keys, types, result_key)
    except ValueError as problem:
        return [_finding(qualname, f"{UNCOMPILABLE}cover:{problem}", "the rules could not be checked for coverage")]

    def inside(assignment: dict) -> bool:
        return not _outside(node, {key.removeprefix(qualname + "."): value for key, value in assignment.items()})

    out = []
    seen: set = set()
    for *ids, assignment in found["overlaps"]:
        if inside(assignment) and tuple(ids) not in seen:
            seen.add(tuple(ids))
            out.append(_finding(qualname, OVERLAP + ",".join(ids), f"{' and '.join(ids)} decide different outcomes at {_point(assignment, qualname)}"))
    uncovered = [a for a in found["uncovered"] if inside(a)]
    if uncovered:
        shown = "; ".join(_point(a, qualname) for a in uncovered[:8])
        more = f" (and {len(uncovered) - 8} more)" if len(uncovered) > 8 else ""
        out.append(_finding(qualname, UNCOVERED, f"no premise decides the outcome at {shown}{more}"))
    if found["blockers"]:
        out.append(_finding(qualname, UNCOVERED, "the coverage sample passed the resource bound: " + ", ".join(found["blockers"])))
    return out


# Records each intent test's outcome where the gate runs them, in the scratch folder: a conftest pytest loads there.
_RECORDER = '''
import json

_SEEN = []


def _said(report):
    crash = getattr(getattr(report, "longrepr", None), "reprcrash", None)
    return (getattr(crash, "message", None) or str(report.longrepr))[-600:]


def pytest_runtest_logreport(report):
    if report.when == "call" or report.failed:
        _SEEN.append({"test": report.nodeid.rpartition("::")[2].partition("[")[0], "passed": report.passed, "detail": "" if report.passed else _said(report)})


def pytest_collectreport(report):
    if report.failed:
        _SEEN.append({"test": "", "passed": False, "detail": _said(report)})


def pytest_sessionfinish(session, exitstatus):
    with open("outcomes.json", "w", encoding="utf-8") as fh:
        json.dump(_SEEN, fh)
'''


def _owned(contract: dict) -> dict:
    """Each intent test of the contract, authored or derived, by name: the function whose contract states it."""
    owners: dict = {}
    for qualname in contracts.call_order(contract):
        node = contracts._find(contract, qualname)[0]
        test = node.get("intent_test") if isinstance(node.get("intent_test"), dict) else {}
        try:
            tree = ast.parse(test.get("source") or "")
        except SyntaxError:
            continue
        names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
        names += [f"test_{node['function']}_derived_{i}" for i in range(len(test.get("derived") or []))]
        owners.update(dict.fromkeys(names, qualname))
    return owners


def _run_intent_tests(contract: dict, eng: dict | None) -> tuple:
    """The contract's intent tests run under pytest, in the sandbox, against a module that defines every function by
    its premises: ``("ran", [{"test", "passed", "detail"}])`` or ``(why, [])``."""
    status, tests = contracts.render_tests(contract)
    if status != "ok":
        return f"tests:{status}", []
    module = PurePosixPath(contract["path"])
    spec = json.dumps(_spec(contract, confirmed=False))
    source = _EVALUATOR + f"\n\nglobals().update({{_n: _v for _n, _v in _premise_scope(_premise_json.loads({spec!r})).items() if _n != '__builtins__'}})\n"
    with tempfile.TemporaryDirectory(prefix="uroboros-premises-gate-") as folder:
        root = Path(folder)
        (root / module).parent.mkdir(parents=True, exist_ok=True)
        (root / module).write_text(source)
        (root / "tests").mkdir(exist_ok=True)
        test_path = root / "tests" / f"test_{module.stem}.py"
        test_path.write_text(tests)
        (root / "pytest.ini").write_text("[pytest]\npythonpath = .\n")
        (root / "conftest.py").write_text(_RECORDER)
        command = detective.sandboxed([_python(eng), "-I", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", str(root / "pytest.ini"), str(test_path)], root)
        try:
            done = subprocess.run(command, cwd=root, text=True, capture_output=True, check=False, timeout=600)
        except subprocess.TimeoutExpired:
            return "timeout", []
        except OSError as exc:
            return f"os:{type(exc).__name__}", []
        try:
            seen = json.loads((root / "outcomes.json").read_text())
        except (OSError, ValueError):
            return f"exit_{done.returncode}:{done.stderr.strip()[-300:]}", []
    return ("ran", seen) if isinstance(seen, list) else ("unreadable", [])


def _intent_findings(contract: dict, checked: dict, eng: dict | None) -> list:
    """One ``premises:intent_unsatisfied:<test>`` for each intent test the premises' reference fails, among the tests
    of the functions in ``checked`` whose premises define a result; a test that fails only because it reaches a case
    the premises leave open on purpose (``SILENT``) is ``premises:uncovered`` instead, a teacher question. A run that
    could not be made, or a module the tests could not be collected against, fails every one of those tests, the
    detail naming why."""
    owners = {test: q for test, q in _owned(contract).items() if q in checked and _defines_result(checked[q])}
    if not owners:
        return []
    why, seen = _run_intent_tests(contract, eng)
    unrun = why if why != "ran" else next((f"collection: {s['detail']}" for s in seen if not s["test"] and not s["passed"]), "")
    failed: dict = {}
    if unrun:
        failed = {test: f"the intent tests could not be run against the reference: {unrun}" for test in owners}
    else:
        for outcome in seen:
            if outcome["test"] in owners and not outcome["passed"]:
                failed.setdefault(outcome["test"], outcome["detail"])
    return [
        _finding(owners[test], UNCOVERED, f"{test} reaches a case the premises leave open: {detail}") if "PremisesSilent" in detail else _finding(owners[test], INTENT_UNSATISFIED + test, detail)
        for test, detail in failed.items()
    ]


def authoring_gate(contract: dict, eng: dict | None = None, *, readings: dict | None = None) -> list:
    """Every finding for the contract, before any code: missing or unconfirmed premises, premises that do not
    compile, intent tests the premises' reference fails, regions of the declared domain the premises leave
    undecided, and rules that overlap with different outcomes.

    Function by function in the call order: ``premises:missing`` or ``premises:uncompilable:<why>`` (and nothing more
    for it); ``premises:unconfirmed`` for premises never confirmed or edited since, which are then checked as the
    teacher would confirm them; its overlaps and its uncovered region (``entail.cover``, inside the declared domain).
    Then the intent tests of every function whose premises compile and define a result, run in the sandbox against
    the module those premises define (``premises:intent_unsatisfied:<test>``). ``[]`` is a contract whose premises are
    ready for the teacher's confirmation, or confirmed. Optional ``readings`` receives one comparison per
    compilable function, including refused spans and unsupported comparisons. Only a demonstrated
    discrepancy contributes a reading finding. Other checks retain their own authority."""
    findings: list = []
    checked: dict = {}
    for qualname in contracts.call_order(contract):
        node = contracts._find(contract, qualname)[0]
        compiled = compile_premises(contract, qualname)
        if compiled == MISSING:
            findings.append(_finding(qualname, MISSING, "the function states no premises: nothing can decide its witnesses"))
            continue
        if isinstance(compiled, str):
            findings.append(_finding(qualname, compiled, "the premises do not compile"))
            continue
        if _state(compiled) != "known":
            findings.append(_finding(qualname, UNCONFIRMED, f"{_explained(compiled)}:\n{restatement(compiled)}"))
        findings += _coverage(compiled, node)
        reading = _reading(contract, qualname, node, compiled, eng)
        if readings is not None:
            readings[qualname] = reading
        findings.extend(reading["findings"])
        findings += _held_by(qualname, node, compiled)
        checked[qualname] = compiled
    return findings + _intent_findings(contract, checked, eng)


# ── The command ──────────────────────────────────────────────────────────────────────────────────────────────────


def premises_command(contract_path: Path, confirm_by: str | None = None, out_path: Path | None = None, confirmer: dict | None = None) -> int:
    """``premises CONTRACT [--confirm --by WHO --kind person|model [--model M] --call ID] [--out NEXT]``: each
    function's premises restated in plain words, its state, and the authoring gate's findings. With ``--confirm``,
    every function's premises not yet ``known`` are confirmed as WHO, with ``confirmer`` (the identity the flags name)
    recorded, and the contract is written to NEXT (CONTRACT itself when no ``--out`` is given), but only when the gate
    finds nothing but premises awaiting confirmation (premises that fail an intent test, leave a region undecided or
    overlap are corrected first), and only when the confirmer is independent of every such function's recorded author
    (``confirm``): premises that record no author, or whose author is the confirmer's own call, are refused with why,
    and nothing is written. Exit codes: 0 shown, or confirmed and written · 1 findings or a refused confirmer (and,
    with ``--confirm``, nothing written) · 2 unreadable (not JSON, or not a contract the harness can play)."""
    try:
        current = json.loads(Path(contract_path).read_text())
    except (OSError, ValueError):
        print("unreadable")
        return 2
    verdict = contracts.contract_verdict(current)
    if verdict != "ok":
        print(f"unreadable: {verdict}")
        return 2
    for qualname in contracts.call_order(current):
        compiled = compile_premises(current, qualname)
        if isinstance(compiled, dict):
            print(restatement(compiled), end="")
        print(f"  state: {_state(compiled)}\n")
    readings: dict = {}
    findings = authoring_gate(current, readings=readings)
    for name, reading in readings.items():
        if reading["residuals"]:
            print(f"premises:reading_unresolved\t{name}\t{json.dumps(reading['residuals'], ensure_ascii=False)}")
    for finding in findings:
        print(f"{finding['code']}\t{finding['function']}\t{finding['detail'].splitlines()[0]}")
    blocking = [f for f in findings if f["code"] != UNCONFIRMED]
    if confirm_by is None:
        status = "ready_with_reading_residuals" if any(r["residuals"] for r in readings.values()) else "ready"
        print("findings" if findings else status)
        return 1 if findings else 0
    if blocking:
        print("not confirmed: the findings above come first")
        return 1
    if not contracts._identity_ok(confirmer):
        print("not confirmed: bad_confirmer: a confirmer is recorded as its kind, its model (for a model) and its call")
        return 1
    confirmed = current
    for qualname in contracts.call_order(current):
        if state(confirmed, qualname) != "known":
            code, confirmed = confirm(confirmed, qualname, confirm_by, confirmer)
            if code != "confirmed":
                why = refusal(code, (contracts._find(current, qualname)[0].get("premises") or {}).get("authored"), confirmer)
                print(f"not confirmed: {code}: {qualname}" + (f": {why}" if why else ""))
                return 1
    target = Path(out_path) if out_path is not None else Path(contract_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(confirmed, indent=1, ensure_ascii=False))
    print(f"confirmed by {confirm_by.strip()} ({named(confirmer)}): {target}")
    return 0
