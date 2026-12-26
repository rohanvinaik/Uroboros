"""uroboros.harness.teaching — intent tests derived, never written, from a function's confirmed premises
(docs/ARCHITECTURE.md, The third stage, item 12).

The teaching set made executable from what the teacher confirmed. Every expected value is the premises' own, computed
by the evaluator ``premises`` defines (``premises._EVALUATOR``) inside the sandbox (``detective.sandboxed``), from
confirmed premises only (``premises._spec(..., confirmed=True)``), never from written code. Every generated test
names the premise it came from, by id, with the clause it translates as its docstring.

The points, deterministically, from the premises alone (their restatement's digest seeds every choice):

- **Rules**: ``entail.cover``'s sample (each normalised threshold k gives k-1, k and k+1; a str key its named values
  and one unlisted; a closed key its values), restricted to the declared domain, with every outcome the reference
  gives there. A test per rule.
- **Refusals** (``(raised == '<Exc>') == <cond>``): points where the condition holds raise exactly ``<Exc>``, and
  points just beside them do not. The pairs lie at distance one (an int ±1, a bool flipped, a one-character edit, an
  element dropped or moved by one) either side of the condition, searched from both sides: the nearest accepted
  neighbour of each chosen refused point, and every refused neighbour of each chosen accepted point that an edit the
  premises name reaches. Two tests per refusal, one per sign.
- **Definitions** (``result == <e>``): the reference's value at points generated from the premises' own constants
  (each integer constant k as k-2..k+2, the lengths ``len`` is compared with, the characters and character classes
  the string constants name, one or more characters no constant names), selected across distinct values at each
  size of the sized inputs, then varied by the premise's own short string constants and joined two and three at a
  time (by nothing or by each one-character string the premise names). A test per definition.
- **Properties**: the relation itself, its ``result`` and ``raised`` bound from the call, checked over the same
  points where its ``when`` holds. A property that names another function, or ``refuses``, would read written code
  in a test, so it is skipped and listed.
- **Effects** (a relation reading ``after.<input>``; ``premises``' docstring, "Effects"): the relation checked over
  the same points, refused ones among them, each argument first bound to a name (``x_<input> = <literal>``), the call
  made with it (``f(x_<input>)``), each input bound to its own literal (its value before the call) and
  ``after.<input>`` to the argument object itself. A test per effect, beside the literal-call tests, never in their
  place: Detective's ``call_sites`` reads inputs only from literal calls.
- **SILENT**: a point where the premises leave the case open on purpose is never tested; it is listed in the source's
  header, beside the points no premise decides and those the evaluator could not evaluate.

A derived test asserts what the premises entail there and nothing stronger, so it fails exactly where the deciders
(``premises.decide_records``) would contradict the record: a rule's or a definition's value by type and value, as
the deciders compare them (``1``, ``1.0`` and ``True`` are three results; a container's items likewise), an exception by its exact class name (as ``raised == '<Exc>'`` reads it), and beside a
refusal that ``<Exc>`` is not raised; where a definition or a rule decides the value there, its own test asserts that
value too, so no raise passes. A function stated by relations alone returns outside its refusals (the closure,
``premises._closes``): there the deciders refute any raise, so beside a refusal its test asserts that nothing at all is
raised, and its properties are checked with that too at every point no refusal refuses. Where rules state the
function, another exception beside a refusal is the rules' to decide, and only ``<Exc>`` is asserted absent. Each case is one literal call of the function, so the tests are also the
call sites Detective reads real inputs from (``Detective/call_sites.py``); a table of arguments behind ``f(*args)``
leaves Detective no sample, and its survivors unclassified. An effect's case calls the function on named arguments,
so it is no call site; the same points stay literal calls in the function's other tests.

Frozen shapes (change only with the integrator):

intent_tests  ``intent_tests(contract, qualname) -> (code, source)``: ``("ok", pytest source)``, the source naming the
              function as the contract's ``test_imports`` bind it and needing no other import; or ``(code, "")``.
operations    ``operations(contract, qualname) -> (code, {"covers": [...], "never": [...]})``: the coverage lines, in
              the contract writer's reply form (``contract.contract_schema``): ``covers`` each ``{"category",
              "subject", "operator", "range"}`` with a Wesker category other than OUTPUT, ``never`` each with category
              ``OUTPUT`` and an ``OUTPUT_OPERATORS`` operator; each line backed by the derived points it names.
codes         ``ok`` · a ``premises.state`` other than ``known`` (``premises:missing`` · ``premises:unconfirmed`` ·
              ``premises:uncompilable:<why>``) · ``teaching:method`` (a method has no module-level reference) ·
              ``teaching:ungenerable:<parameter>`` (no values of its declared type can be generated from the
              premises: ``dict``, ``any``, or a collection whose elements no relation shows) ·
              ``teaching:evaluation:<why>`` (the sandboxed evaluation left no answer: ``timeout`` · ``os:<error>`` ·
              ``exit_<code>`` · ``unreadable`` · ``shape``) · ``teaching:nothing`` (no point decided anything).

Besides the frozen shapes, ``derive(contract, qualname)`` returns the teaching set the two render (``taught``):
``{"qualname", "function", "digest", "tests": [{"name", "premise", "kind", "clause", "cases", ...}], "skipped":
{"silent", "undecided", "unevaluable", "conflict": [call text], "properties": [{"premise", "why"}]}}``, ``kind`` one
of ``rule`` · ``refuses`` · ``beside`` · ``defines`` · ``holds`` · ``effect`` (an effect's test also carries the
function's ``signature``, how its call on named arguments is written; ``properties`` lists a skipped effect too).
"""

from __future__ import annotations

import ast
import hashlib
import itertools
import json
import math
import random
import re
import string
import subprocess
import tempfile
from pathlib import Path

from . import contract as contracts
from . import detective, entail, premises

OK = "ok"
METHOD = "teaching:method"
UNGENERABLE = "teaching:ungenerable:"
EVALUATION = "teaching:evaluation:"
NOTHING = "teaching:nothing"

# The budgets, per function: points a definition's or a rule's test asserts beyond the rules' own sample; refused
# points chosen from the candidates for each refusal, and the accepted points whose neighbours are searched for the
# boundary; the refused points each refusal's test asserts at most; points a property is checked over when nothing
# defines a value; the candidates one evaluation may read; the neighbours searched around one point.
VALUES = 160
REFUSED = 16
BOUNDARY = 96
FREE = 160
POOL = 4000
NEIGHBOURS = 400
_LISTED = 12  # the skipped calls the header shows, of each kind

_EVALUATOR_STATES = ("PremisesUndecided", "PremisesSilent", "PremisesConflict", "PremisesDefineNoResult", "PremisesNotBoolean")
_SMALL = tuple(range(-2, 4))
_FRESH = ((string.ascii_lowercase, 2), (" !_.", 1), ("éß中", 1))  # characters no constant names: (where from, how many)


def return_type_finding(taught: dict, returns: str | None) -> dict | None:
    """Check a declared int/str against all exact returns in a confirmed derivation.

    A rule or definition decides an exact value. Refusals and properties supply
    no return type. A contradiction names the witnessing call and premise. An
    unwitnessed annotation stays unresolved. Untyped contracts need no finding.
    """
    if returns is None:
        return None
    if returns not in ("int", "str"):
        return {"code": "teaching:return_type_invalid"}
    required = int if returns == "int" else str
    observed = False
    for test in taught["tests"]:
        if test["kind"] not in ("rule", "defines"):
            continue
        for row in test["cases"]:
            if test["kind"] == "rule" and "raises" in row and "value" not in row:
                continue
            if "raises" in row or "value" not in row:
                return {"code": "teaching:return_case_invalid", "premise": test["premise"]}
            try:
                value = ast.literal_eval(row["value"])
            except (TypeError, ValueError, SyntaxError, RecursionError):
                return {"code": "teaching:return_case_invalid", "premise": test["premise"]}
            if type(value) is not required:
                call = row["call"]
                encoded = json.dumps(call, ensure_ascii=True, sort_keys=True).encode("ascii")
                witness = {"premise": test["premise"], "expected_type": returns, "decided_type": type(value).__name__,
                           "call_sha256": hashlib.sha256(encoded).hexdigest()}
                if len(encoded) <= 1024:
                    witness["call"] = call
                return {"code": "teaching:return_type_mismatch", "counterexample": witness}
            observed = True
    return None if observed else {"code": "teaching:return_type_unobserved", "expected_type": returns}


# ── The premises' own constants (pure) ──────────────────────────────────────────────────────────────────────────


def _module_functions(contract: dict) -> dict:
    """Each module-level function's name to its qualname (a method has no module-level reference)."""
    out: dict = {}
    for qualname in contracts.call_order(contract):
        node, _kind, lineage = contracts._find(contract, qualname)
        if not any(contracts._find(contract, parent)[1] == "class" for parent in lineage):
            out.setdefault(node["function"], qualname)
    return out


def _trees(compiled: dict, node: dict) -> list:
    """The parsed expressions a function's premises and declared domain state."""
    trees = [ast.parse(r["holds"], mode="eval") for r in compiled["relations"]]
    domain = node.get("domain")
    if contracts._domain_ok(domain):
        trees.append(ast.parse(domain, mode="eval"))
    return trees


def _number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _len_call(node: ast.AST) -> bool:
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "len"


def _split_profile(node: ast.AST, inputs: dict) -> tuple[str, int] | None:
    """Recognize a bounded exact-arity comparison in an emitted premise."""
    if not isinstance(node, ast.Compare) or len(node.ops) != 1 or not isinstance(node.ops[0], ast.Eq | ast.NotEq):
        return None
    measured, literal = node.left, node.comparators[0]
    if not _len_call(measured) or not isinstance(measured, ast.Call) or len(measured.args) != 1:
        return None
    if not isinstance(literal, ast.Constant) or type(literal.value) is not int or not 1 <= literal.value <= 16:
        return None
    split = measured.args[0]
    if not isinstance(split, ast.Call) or len(split.args) != 2 or split.keywords or not isinstance(split.func, ast.Attribute) or split.func.attr != "split":
        return None
    receiver, (delimiter, limit) = split.func.value, split.args
    if not isinstance(receiver, ast.Name) or inputs.get(receiver.id) != "str":
        return None
    if not isinstance(delimiter, ast.Constant) or type(delimiter.value) is not str or not 1 <= len(delimiter.value) <= 8:
        return None
    if not isinstance(limit, ast.Constant) or type(limit.value) is not int or limit.value != literal.value:
        return None
    return delimiter.value, literal.value


def _split_seeds(delimiter: str, arity: int) -> list[str]:
    """Candidate points on and beside an exact split arity; no outcome is assigned."""
    digits = [digit for digit in "0123456789" if digit not in delimiter]
    low, high = digits[0], digits[-1]
    uniform = [delimiter.join([digit] * arity) for digit in (low, high)]
    varied = [delimiter.join(high if i == change else low for i in range(arity)) for change in range(arity)]
    empty = [delimiter.join("" if i == change else low for i in range(arity)) for change in range(arity)]
    return [*uniform, *varied, *empty, delimiter.join([low] * (arity - 1)), delimiter.join([low] * (arity + 1))]


def _own_constants(compiled: dict, node: dict) -> dict:
    """The constants one function's premises name: ``{"numbers", "strings", "lengths"}``, each sorted. Numbers from the
    rules' and relations' conditions and every numeric literal (a negated one negative); strings likewise; lengths,
    the integers a ``len(...)`` is compared with."""
    numbers: list = []
    strings: list = []
    lengths: list = []
    split_profiles: set[tuple[str, int]] = set()
    conditions = [c for item in [*compiled["rules"], *compiled["relations"]] for c in item["when"]]
    for _name, _op, value in conditions:
        (numbers if _number(value) else strings if isinstance(value, str) else []).append(value)
    for tree in _trees(compiled, node):
        # An exception's name compared with ``raised`` names an outcome, never a value of an input.
        outcomes = {id(side) for c in ast.walk(tree) if isinstance(c, ast.Compare) for side in [c.left, *c.comparators] if any(isinstance(s, ast.Name) and s.id == "raised" for s in [c.left, *c.comparators])}
        for sub in ast.walk(tree):
            if isinstance(sub, ast.Constant) and id(sub) in outcomes:
                continue
            if isinstance(sub, ast.Constant):
                (numbers if _number(sub.value) else strings if isinstance(sub.value, str) else []).append(sub.value)
            elif isinstance(sub, ast.UnaryOp) and isinstance(sub.op, ast.USub) and isinstance(sub.operand, ast.Constant) and _number(sub.operand.value):
                numbers.append(-sub.operand.value)
            elif isinstance(sub, ast.Compare):
                profile = _split_profile(sub, compiled["inputs"])
                if profile is not None:
                    split_profiles.add(profile)
                sides = [sub.left, *sub.comparators]
                if any(_len_call(side) for side in sides):
                    lengths += [side.value for side in sides if isinstance(side, ast.Constant) and isinstance(side.value, int) and not isinstance(side.value, bool)]
    return {"numbers": sorted(set(numbers)), "strings": sorted(set(strings)), "lengths": sorted(set(lengths)),
            "split_profiles": sorted(split_profiles)[:8]}


def _constants(contract: dict, compiled: dict, node: dict) -> dict:
    """A function's constants with those of every function its relations name, transitively: a definition that reads
    another function's reads its premises too. ``own_strings`` keeps the function's own string constants apart."""
    functions = _module_functions(contract)
    own = _own_constants(compiled, node)
    merged = {key: set(values) for key, values in own.items()}
    seen = {compiled["function"]}
    queue = sorted(_named_functions(compiled, functions))
    while queue:
        name = queue.pop(0)
        if name in seen:
            continue
        seen.add(name)
        other = premises.compile_premises(contract, functions[name])
        if isinstance(other, str):
            continue
        found = _own_constants(other, contracts._find(contract, functions[name])[0])
        for key, values in found.items():
            merged[key] |= set(values)
        queue += sorted(_named_functions(other, functions) - seen)
    return {**{key: sorted(values) for key, values in merged.items()}, "own_strings": own["strings"]}


def _named_functions(compiled: dict, functions: dict) -> set:
    """The contract's functions a function's relations name."""
    names = {n.id for r in compiled["relations"] for n in ast.walk(ast.parse(r["holds"], mode="eval")) if isinstance(n, ast.Name)}
    return {n for n in names if n in functions and n != compiled["function"]}


# ── Values of each declared type (pure; every choice from a seeded generator, never a set's order) ─────────────────


def _ints(constants: dict) -> list:
    """Integers: -2..3, each integer constant k as k-2..k+2, and one larger than all of them, either sign."""
    whole = [int(k) for k in constants["numbers"] if float(k).is_integer()]
    scale = 10 * max([abs(k) for k in whole] + [0]) + 7
    return sorted({*_SMALL, *(k + d for k in whole for d in range(-2, 3)), scale, -scale})


def _floats(constants: dict) -> list:
    """Numbers for a float input: each constant and its neighbours at 0.5 and 1, and the midpoints between them."""
    cuts = sorted({float(k) for k in constants["numbers"]} | {0.0})
    near = {c + d for c in cuts for d in (-1.0, -0.5, 0.0, 0.5, 1.0)}
    near |= {(a + b) / 2 for a, b in itertools.pairwise(cuts)}
    return sorted(near)


def _fresh(named: set) -> list:
    """Characters no constant names, the open domain's unlisted members: two letters, one space or punctuation mark,
    one character outside ASCII."""
    return [c for pool, take in _FRESH for c in [c for c in pool if c not in named][:take]]


def _alphabet(constants: dict) -> tuple:
    """The characters the string constants name and the fresh ones, and the character classes: each constant of two or
    more distinct characters, and the fresh characters as one."""
    named = {c for s in constants["strings"] for c in s}
    fresh = _fresh(named)
    alphabet = sorted(named | set(fresh))
    classes = sorted({s for s in constants["strings"] if len(set(s)) >= 2}) + ["".join(fresh)]
    return alphabet, classes, fresh


def _lengths(constants: dict) -> list:
    return sorted({*range(7), *(k + d for k in constants["lengths"] for d in (-1, 0, 1) if 0 <= k + d <= 64)})


def _strings(constants: dict, rng: random.Random) -> list:
    """Strings from the premises' constants, in a fixed order: the empty string, each constant, each character; at each
    length, strings drawn from each character class and their variants at the first, middle and last position; strings
    of one to four runs; and strings drawn from the whole alphabet."""
    alphabet, classes, fresh = _alphabet(constants)
    swaps = alphabet if len(alphabet) <= 16 else sorted(set(fresh) | set(rng.sample(alphabet, 12)))
    out = ["", *constants["strings"], *alphabet]
    for length in (n for n in _lengths(constants) if n >= 2):
        for chars in classes:
            drawn = ["".join(rng.choice(chars) for _ in range(length)) for _ in range(3)]
            out += drawn
            for base in drawn[:2]:
                out += [base[:i] + c + base[i + 1:] for i in sorted({0, length // 2, length - 1}) for c in swaps]
    for _ in range(400):
        text = ""
        for _ in range(rng.randint(1, 4)):
            text += "".join(rng.choice(rng.choice(classes)) for _ in range(rng.randint(1, 3))) if rng.random() < 0.5 else rng.choice(alphabet)
        out.append(text)
    lengths = _lengths(constants)
    out += ["".join(rng.choice(alphabet) for _ in range(rng.choice(lengths))) for _ in range(200)]
    return list(dict.fromkeys(out))


def _arity(param: str, trees: list) -> int | None:
    """How a relation unpacks a collection's elements: the width of the tuple its comprehension binds from each, 0 for
    a plain name, None when no relation iterates over the parameter."""
    for tree in trees:
        for sub in ast.walk(tree):
            if isinstance(sub, ast.comprehension) and isinstance(sub.iter, ast.Name) and sub.iter.id == param:
                return len(sub.target.elts) if isinstance(sub.target, ast.Tuple) else 0
    return None


def _collections(param: str, kind: str, trees: list, constants: dict, rng: random.Random) -> list | None:
    """Lists or tuples of the elements a relation unpacks (integers, or tuples of them, near the premises' small
    constants): empty, each one-element collection, then collections of up to four drawn elements."""
    arity = _arity(param, trees)
    if arity is None:
        return None
    small = sorted({*_SMALL, 4, *(int(k) for k in constants["numbers"] if float(k).is_integer() and -10 <= k <= 10)})
    elements = list(itertools.product(small, repeat=arity)) if arity else list(small)
    build = list if kind == "list" else tuple
    out = [build(), *(build([e]) for e in _spread(elements, 12))]
    out += [build(rng.choice(elements) for _ in range(rng.randint(1, 4))) for _ in range(300)]
    return _unique(out)


def _values(param: str, kind: object, trees: list, constants: dict, rng: random.Random) -> list | None:
    """The candidate values of one input, by its declared type; None when none can be generated."""
    if isinstance(kind, dict):
        return list(kind["enum"])
    if kind == "bool":
        return [False, True]
    if kind == "int":
        return _ints(constants)
    if kind == "float":
        return _floats(constants)
    if kind == "str":
        return _strings(constants, rng)
    if kind in ("list", "tuple"):
        return _collections(param, kind, trees, constants, rng)
    return None


def _unique(values: list) -> list:
    """Values without repeats, first occurrence kept, compared by their rendering (``1`` and ``True`` stay apart)."""
    return list({_render(v): v for v in reversed(values)}.values())[::-1]


def _spread(items: list, k: int) -> list:
    """At most ``k`` items spread evenly over the list, in order."""
    if len(items) <= k:
        return list(items)
    return [items[round(i * (len(items) - 1) / (k - 1))] for i in range(k)] if k > 1 else items[:1]


# ── Rendering values as literals (pure, deterministic: a set's members in sorted order) ─────────────────────────────


def _render(value: object) -> str:
    """A value as a Python literal that reads back to it, whatever the hash seed: a set's members sorted by their
    rendering. ``ValueError`` for a value with no literal (a frozenset, a float that is not finite, an object)."""
    if value is None or isinstance(value, bool | int | str | bytes):
        return repr(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("not_finite")
        return repr(value)
    if isinstance(value, tuple):
        inner = ", ".join(_render(v) for v in value)
        return f"({inner},)" if len(value) == 1 else f"({inner})"
    if isinstance(value, list):
        return "[" + ", ".join(_render(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{_render(k)}: {_render(v)}" for k, v in value.items()) + "}"
    if isinstance(value, set):
        return "{" + ", ".join(sorted(_render(v) for v in value)) + "}" if value else "set()"
    raise ValueError("not_a_literal")


def _literal(text: object) -> tuple:
    """A repr the evaluator gave, read and rendered again: ``(True, literal)`` or ``(False, why)``."""
    try:
        return True, _render(ast.literal_eval(text))
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError) as problem:
        return False, str(problem) or type(problem).__name__


# ── The points: the rules' sample, and candidates from the premises' constants ──────────────────────────────────────


def _rule_sample(compiled: dict) -> dict:
    """``entail.cover``'s sample for each input a rule can read: from the thresholds entail normalises the rules to
    (``x <= 12`` is ``x < 13``), each k as k-1, k and k+1; a str key's named values and one unlisted; a closed key's
    values. ``{}`` without rules."""
    rules = compiled["rules"]
    if not rules:
        return {}
    result_key = compiled["result_key"]
    outcomes = compiled["results"] or [*(rule["then"] for rule in rules), premises.OPEN]
    types = {**compiled["types"], result_key: ("enum", tuple(dict.fromkeys(outcomes)))}
    formulas, _ = entail._known([rule["premise"] for rule in rules], types)
    named = [atom for formula in formulas.values() for atom in entail._atoms(formula)]
    out = {}
    for key, declared in compiled["types"].items():
        kind = entail._kind(declared)
        out[key.rpartition(".")[2]] = [entail._plain(kind, v) for v in entail._sample(declared, [p for k, p in named if k == key])]
    return out


def _inside(compiled: dict, node: dict, env: dict) -> bool:
    """Whether a point is of the declared input types and inside the declared domain (``premises``' own reading)."""
    return premises._typed(compiled, env) and not premises._outside(node, env)


def _product(names: list, columns: list, cap: int, rng: random.Random, keep) -> list:
    """The points of a product of columns that ``keep`` admits, at most ``cap``, spread over the product in order."""
    found = []
    for chosen in itertools.product(*columns):
        env = dict(zip(names, chosen, strict=True))
        if keep(env):
            found.append(env)
            if len(found) >= 8 * cap:
                break
    return _spread(found, cap)


def _call(compiled: dict, env: dict) -> dict:
    """A point as the call the evaluator makes: the positional arguments in order and the keyword-only ones by name,
    every one given, each rendered as a literal."""
    signature = compiled["signature"]
    return {"args": [_render(env[p]) for p in signature["positional"]], "kwargs": {p: _render(env[p]) for p in signature["keyword"]}}


def _text(function: str, call: dict) -> str:
    """A call as source: ``f(1, 'a', key=2)``."""
    return f"{function}({', '.join([*call['args'], *(f'{k}={v}' for k, v in call['kwargs'].items())])})"


# ── The evaluator, batched, in the sandbox ─────────────────────────────────────────────────────────────────────────

# Runs as ``python -I -B -c`` under ``detective.sandboxed``, with ``premises``' evaluator source bound first, so every
# function is defined by its confirmed premises exactly as the deciders and the authoring gate define it. For each
# point it reports what each premise of the function says there and the reference's outcome, in one process.
_DRIVER = r'''
import ast as _teach_ast
import json as _teach_json
import sys as _teach_sys

_teach_ns = {"__name__": "uroboros_premises_evaluator"}
exec(_TEACH_EVALUATOR, _teach_ns)


def _teach_said(value, silent):
    if value is silent:
        return "SILENT"
    return value if value is True or value is False else "error:not_boolean"


def _teach_point(ns, space, task, point):
    function = task["definition"]
    try:
        args = [_teach_ast.literal_eval(a) for a in point["args"]]
        kwargs = {k: _teach_ast.literal_eval(v) for k, v in point["kwargs"].items()}
        env = ns["_premise_bind"](function["params"], args, kwargs)
    except Exception as error:
        return {"unbound": type(error).__name__}
    names, silent = {**space, **env}, ns["_PREMISE_SILENT"]
    refusals = []
    for _rid, _exception, cond in task["refusals"]:
        try:
            refusals.append(_teach_said(eval(cond, ns["_premise_snapshot"](names)), silent))
        except Exception as error:
            refusals.append("error:" + type(error).__name__)
    rules = [rid for rid, when, _then in task["rules"] if ns["_premise_when"](when, env)]
    defines = []
    for _rid, when, _expression, opened in task["defines"]:
        if not ns["_premise_when"](when, env):
            defines.append("no")
            continue
        if opened is None:
            defines.append("applies")
            continue
        try:
            said = _teach_said(eval(opened, ns["_premise_snapshot"](names)), silent)
        except Exception as error:
            said = "error:" + type(error).__name__
        defines.append("open" if said is True else "applies" if said is False else said if isinstance(said, str) and said.startswith("error") else "error:not_boolean")
    holds = [ns["_premise_when"](when, env) for when in task["properties"]]
    outcome = ns["_premise_call"]({"function": task["function"], "args": point["args"], "kwargs": point["kwargs"]}, space)
    return {"refusals": refusals, "rules": rules, "defines": defines, "holds": holds, "outcome": outcome}


if __name__ == "__main__":
    _teach_task = _teach_json.loads(_teach_sys.stdin.read())
    _teach_space = _teach_ns["_premise_scope"](_teach_task["spec"])
    print(_teach_json.dumps([_teach_point(_teach_ns, _teach_space, _teach_task, p) for p in _teach_task["points"]]))
'''


def _task(contract: dict, compiled: dict) -> dict:
    """What the driver reads for one function: the contract's confirmed definitions, and this function's refusals,
    rules, definitions and properties' conditions, each in the order the reference reads them."""
    spec = premises._spec(contract, confirmed=True)
    relations = compiled["relations"]
    return {
        "spec": spec,
        "function": compiled["function"],
        "definition": spec["functions"][compiled["function"]],
        "refusals": [[r["id"], r["refusal"]["exception"], r["refusal"]["cond"]] for r in relations if r["refusal"] is not None],
        "rules": [[rule["id"], rule["when"], rule["then"]] for rule in compiled["rules"]],
        "defines": [[r["id"], r["when"], r["defines"], r["open"]] for r in relations if r["defines"] is not None],
        "properties": [r["when"] for r in _properties(compiled)],
    }


def _properties(compiled: dict) -> list:
    """The relations that state a property: neither a refusal nor a definition, nor an effect (``_effects``)."""
    return [r for r in compiled["relations"] if r["refusal"] is None and r["defines"] is None and not r.get("effect")]


def _effects(compiled: dict) -> list:
    """The relations that state an effect, reading ``after.<input>`` (``premises.effects``)."""
    return [r for r in compiled["relations"] if r.get("effect")]


def _evaluate(task: dict, points: list, eng: dict | None = None, timeout_s: float = 300) -> tuple:
    """Every point read by the driver in one sandboxed run, in a scratch folder only it may write: ``("ok",
    answers)`` in the points' order, or ``(why, None)``: ``timeout`` · ``os:<error>`` · ``exit_<code>`` ·
    ``unreadable`` · ``shape``."""
    if not points:
        return "ok", []
    script = f"_TEACH_EVALUATOR = {premises._EVALUATOR!r}\n" + _DRIVER
    with tempfile.TemporaryDirectory(prefix="uroboros-teaching-") as folder:
        command = detective.sandboxed([premises._python(eng), "-I", "-B", "-c", script], Path(folder))
        try:
            done = subprocess.run(command, input=json.dumps({**task, "points": points}), cwd=folder, text=True, capture_output=True, check=False, timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return "timeout", None
        except OSError as exc:
            return f"os:{type(exc).__name__}", None
    if done.returncode != 0:
        return f"exit_{done.returncode}", None
    try:
        answers = json.loads(done.stdout)
    except ValueError:
        return "unreadable", None
    return ("ok", answers) if isinstance(answers, list) and len(answers) == len(points) else ("shape", None)


# ── What the premises say at a point (pure) ────────────────────────────────────────────────────────────────────────


def _agree(outcome: dict, expected: str | None, kind: str, by: str) -> dict:
    """A point the premises decide, checked against the reference's outcome there: the decided outcome, or ``conflict``
    when the reference did otherwise, or ``unevaluable`` when it could not compute a value the premises define."""
    if expected is not None and expected.startswith("raises:"):
        if outcome.get("raises") == expected.partition(":")[2]:
            return {"kind": kind, "by": by, "raises": outcome["raises"]}
        return {"kind": "conflict", "by": by, "why": f"the premises refuse with {expected}, the reference gave {outcome}"}
    if "raises" in outcome:
        state = "conflict" if outcome["raises"] in _EVALUATOR_STATES else "unevaluable"
        return {"kind": state, "by": by, "why": f"{outcome['raises']}: {outcome.get('message')}"}
    ok, value = _literal(outcome.get("returns"))
    if not ok:
        return {"kind": "unevaluable", "by": by, "why": f"the value has no literal ({value})"}
    if expected is not None and _literal(expected.partition(":")[2]) != (True, value):
        return {"kind": "conflict", "by": by, "why": f"the rule gives {expected}, the reference {value}"}
    return {"kind": kind, "by": by, "value": value}


def _classify(task: dict, answer: dict) -> dict:
    """What the premises decide at one point, in the order the reference reads them: a refusal whose condition holds
    (or is ``SILENT``, leaving the call open), then the rules that fire, then the first definition that applies (one
    whose open region holds is passed over). ``kind`` is ``refuses`` · ``rule`` · ``defines`` · ``free`` (the premises
    define no value and refuse nothing here: properties alone speak) · ``silent`` · ``undecided`` · ``unevaluable`` ·
    ``conflict`` · ``unbound``."""
    if "unbound" in answer:
        return {"kind": "unbound", "why": answer["unbound"]}
    outcome = answer["outcome"]
    for (rid, exception, _cond), said in zip(task["refusals"], answer["refusals"], strict=True):
        if said == "SILENT":
            return {"kind": "silent", "by": rid}
        if isinstance(said, str):
            return {"kind": "unevaluable", "by": rid, "why": said}
        if said:
            return _agree(outcome, f"raises:{exception}", "refuses", rid)
    fired = [rule for rule in task["rules"] if rule[0] in answer["rules"]]
    if len({then for _rid, _when, then in fired}) > 1:
        return {"kind": "conflict", "by": ",".join(rid for rid, _w, _t in fired), "why": "two rules decide differently"}
    if fired:
        rid, _when, then = fired[0]
        return _agree(outcome, then, "rule", rid)
    opened = False
    for (rid, _when, _expression, _open), said in zip(task["defines"], answer["defines"], strict=True):
        if said == "no":
            continue
        if said == "open":
            opened = True
            continue
        if said != "applies":
            return {"kind": "unevaluable", "by": rid, "why": said}
        return _agree(outcome, None, "defines", rid)
    if opened:
        return {"kind": "silent", "by": None}
    if task["rules"] or task["defines"]:
        return {"kind": "undecided", "by": None}
    return {"kind": "free", "by": None}


# ── Choosing the points (pure) ─────────────────────────────────────────────────────────────────────────────────────


def _by_value(read: list, k: int) -> list:
    """At most ``k`` decided points chosen across distinct values, each value apart at each size of the sized inputs
    (a False of ten characters is not a False of two): when there are more such buckets than ``k``, the first point of
    each of ``k`` buckets spread over them; otherwise round-robin over the buckets, in the order each first appears."""
    buckets: dict = {}
    for item in read:
        said = item["said"]
        sizes = tuple(len(v) for v in item["env"].values() if isinstance(v, str | list | tuple))
        buckets.setdefault((said.get("value", said.get("raises")) or said.get("by"), sizes), []).append(item)
    groups = list(buckets.values())
    if len(groups) >= k:
        return [group[0] for group in _spread(groups, k)]
    out: list = []
    for row in itertools.zip_longest(*groups):
        out += [item for item in row if item is not None]
    return out[:k]


def _neighbours(compiled: dict, env: dict, named: list, fresh: list) -> list:
    """The points at distance one from ``env``, nearest first, one input changed at a time, each ``(point, named)``:
    an int ±1, a number ±1 and ±0.5, a bool flipped, an enumeration's other values, a string with one character
    deleted, replaced or inserted (the characters the premises name before the fresh ones), a collection with one
    element dropped or one element's integer moved by one. ``named`` is whether the edit uses only what the premises
    name, never a fresh character."""
    out = []
    for name, kind in compiled["inputs"].items():
        value = env[name]
        changed: list = []
        if isinstance(kind, dict):
            changed = [(v, True) for v in kind["enum"] if _render(v) != _render(value)]
        elif kind == "bool":
            changed = [(not value, True)]
        elif kind == "int":
            changed = [(value - 1, True), (value + 1, True)]
        elif kind == "float":
            changed = [(value + step, True) for step in (-0.5, 0.5, -1.0, 1.0)]
        elif kind == "str":
            changed = [(value[:i] + value[i + 1:], True) for i in range(len(value))]
            for chars, plain in ((named, True), (fresh, False)):
                changed += [(value[:i] + c + value[i + 1:], plain) for i in range(len(value)) for c in chars if c != value[i]]
            for chars, plain in ((named, True), (fresh, False)):
                changed += [(value[:i] + c + value[i:], plain) for i in range(len(value) + 1) for c in chars]
        elif kind in ("list", "tuple"):
            build = list if kind == "list" else tuple
            changed = [(build(value[:i] + value[i + 1:]), True) for i in range(len(value))]
            for i, element in enumerate(value):
                parts = list(element) if isinstance(element, tuple) else [element]
                for j, part in enumerate(parts):
                    if isinstance(part, int) and not isinstance(part, bool):
                        for step in (-1, 1):
                            moved = [*parts[:j], part + step, *parts[j + 1:]]
                            new = tuple(moved) if isinstance(element, tuple) else moved[0]
                            changed.append((build([*value[:i], new, *value[i + 1:]]), True))
        out += [({**env, name: v}, plain) for v, plain in changed]
    return out[:NEIGHBOURS]


def _variants(env: dict, compiled: dict, inserts: list) -> list:
    """A point varied by the premise's own short string constants, each inserted at the start, middle and end of each
    string input."""
    out = []
    for name, kind in compiled["inputs"].items():
        if kind != "str":
            continue
        text = env[name]
        out += [{**env, name: text[:i] + s + text[i:]} for s in inserts for i in sorted({0, len(text) // 2, len(text)})]
    return out


def _compositions(compiled: dict, items: list, joins: list) -> list:
    """Accepted points joined into longer ones, for each string or collection input (the other inputs as the first
    point has them): two, and three, of them end to end, a string's parts joined by nothing or by each one-character
    string the premise names. What one part shows, a joined input shows again in sequence: ``1h`` and ``2m`` give
    ``1h2m``, and ``a=`` and ``b=`` give ``a=\\nb=``."""
    out = []
    for name, kind in compiled["inputs"].items():
        if kind not in ("str", "list", "tuple"):
            continue
        parts = _spread(items, 10)
        seams = joins if kind == "str" else [None]
        for seam in seams:
            for a, b in itertools.product(parts, repeat=2):
                out.append({**a["env"], name: _joined(kind, [a["env"][name], b["env"][name]], seam)})
            for a, b, c in _spread(list(itertools.product(parts[:6], repeat=3)), 60):
                out.append({**a["env"], name: _joined(kind, [a["env"][name], b["env"][name], c["env"][name]], seam)})
    return out


def _joined(kind: str, values: list, seam: str | None) -> object:
    if kind == "str":
        return seam.join(values)
    return (list if kind == "list" else tuple)(itertools.chain.from_iterable(values))


# ── Deriving the teaching set ──────────────────────────────────────────────────────────────────────────────────────


def _ready(contract: dict, qualname: str) -> tuple:
    """``(compiled, node)`` for a function whose premises are confirmed and module-level, or ``(code, None)``."""
    state = premises.state(contract, qualname)
    if state != "known":
        return state, None
    node, _kind, lineage = contracts._find(contract, qualname)
    if any(contracts._find(contract, parent)[1] == "class" for parent in lineage):
        return METHOD, None
    return premises.compile_premises(contract, qualname), node


def _candidates(contract: dict, compiled: dict, node: dict, rng: random.Random, constants: dict) -> tuple:
    """``(rule points, pool points)`` inside the declared types and domain, or ``(code, None)`` for an input none of
    whose values can be generated."""
    trees = _trees(compiled, node)
    names = list(compiled["inputs"])
    columns = []
    for name, kind in compiled["inputs"].items():
        values = _values(name, kind, trees, constants, rng)
        if not values:
            return f"{UNGENERABLE}{name}", None
        columns.append(values)

    def keep(env: dict) -> bool:
        return _inside(compiled, node, env)

    sample = _rule_sample(compiled)
    rule_points = []
    if sample:
        rule_columns = [sample.get(name) or columns[i][:3] for i, name in enumerate(names)]
        rule_points = _product(names, rule_columns, POOL, rng, keep)
    pool = _product(names, columns, POOL, rng, keep)
    profiles = constants["split_profiles"][:8]
    if profiles:
        seeds = list(dict.fromkeys(seed for delimiter, arity in profiles for seed in _split_seeds(delimiter, arity)))
        baseline = {name: column[0] for name, column in zip(names, columns, strict=True)}
        string_names = [name for name in names if compiled["inputs"][name] == "str"]
        structured = [{**baseline, name: seed} for seed in seeds for name in string_names]
        pool = _spread([point for point in structured if keep(point)], POOL) + pool
    return rule_points, pool


def _read(task: dict, points: list, answers: list, compiled: dict) -> list:
    """Each point with its call and what the premises say there."""
    return [{"env": env, "call": _call(compiled, env), "said": _classify(task, answer)} for env, answer in zip(points, answers, strict=True)]


def derive(contract: dict, qualname: str, eng: dict | None = None) -> dict | str:
    """The teaching set for one function from its confirmed premises (the module docstring's ``taught``), or a code."""
    compiled, node = _ready(contract, qualname)
    if isinstance(compiled, str):
        return compiled
    digest = premises.digest(compiled)
    rng = random.Random(int(digest[:16], 16))
    constants = _constants(contract, compiled, node)
    rule_points, pool = _candidates(contract, compiled, node, rng, constants)
    if pool is None:
        return rule_points
    task = _task(contract, compiled)
    code, answers = _evaluate(task, [_call(compiled, e) for e in rule_points + pool], eng)
    if code != "ok":
        return f"{EVALUATION}{code}"
    read = _read(task, rule_points + pool, answers, compiled)
    rule_read, pool_read = read[: len(rule_points)], read[len(rule_points):]
    alphabet, _classes, fresh = _alphabet(constants)
    named = [c for c in alphabet if c not in fresh]

    refused = {rid: _spread([i for i in [*rule_read, *pool_read] if i["said"]["kind"] == "refuses" and i["said"]["by"] == rid], REFUSED) for rid, _e, _c in task["refusals"]}
    values = _by_value([item for item in pool_read if item["said"]["kind"] in ("rule", "defines")], VALUES)
    free = _spread([item for item in pool_read if item["said"]["kind"] == "free"], FREE)

    # The second read: each chosen point varied by the premise's own short strings, and the chosen points that return
    # joined.
    inserts = [s for s in constants["own_strings"] if 1 <= len(s) <= 3]
    joins = ["", *(s for s in constants["own_strings"] if len(s) == 1)]
    varied = [e for item in [*values, *free] for e in _variants(item["env"], compiled, inserts) if _inside(compiled, node, e)]
    returned = [item for item in [*values, *free] if "raises" not in item["said"]]
    joined = [e for e in _compositions(compiled, returned, joins) if _inside(compiled, node, e)]
    code, answers = _evaluate(task, [_call(compiled, e) for e in varied + joined], eng)
    if code != "ok":
        return f"{EVALUATION}{code}"
    second_read = _read(task, varied + joined, answers, compiled)
    joined_read = second_read[len(varied):]
    longer = sorted((r for r in joined_read if r["said"]["kind"] in _ACCEPTED), key=lambda r: -sum(len(v) for v in r["env"].values() if isinstance(v, str | list | tuple)))
    refused = {rid: _unique_points(chosen + _spread([r for r in joined_read if r["said"]["kind"] == "refuses" and r["said"]["by"] == rid], REFUSED)) for rid, chosen in refused.items()}
    values = _unique_points(values + _by_value([r for r in second_read if r["said"]["kind"] in ("rule", "defines")], VALUES // 2))
    free = _unique_points(free + _spread([r for r in second_read if r["said"]["kind"] == "free"], FREE // 2))

    # The third read: the neighbours of each chosen refused point, of a spread of the accepted ones and of the longest
    # joined ones, for the pairs either side of a refusal's boundary.
    def near(item: dict) -> list:
        return [(e, plain) for e, plain in _neighbours(compiled, item["env"], named, fresh) if _inside(compiled, node, e)]

    origins = _unique_points(_spread([*values, *free], REFUSED) + longer[:REFUSED]) if task["refusals"] else []
    groups = [(item, near(item)) for rid in refused for item in refused[rid]] + [(item, near(item)) for item in origins]
    third = [e for _item, group in groups for e, _plain in group]
    code, answers = _evaluate(task, [_call(compiled, e) for e in third], eng)
    if code != "ok":
        return f"{EVALUATION}{code}"
    third_read = _read(task, third, answers, compiled)
    refused, beside = _boundary(task, refused, groups, third_read)
    # Where the premises decide the value beside a refusal, its test asserts that value, so no raise of any kind passes.
    values = _unique_points(values + [b for rid in beside for b in beside[rid] if b["said"]["kind"] in ("rule", "defines")])
    rule_cases = _unique_points([item for item in rule_read if item["said"]["kind"] in ("rule", "refuses")] + [v for v in values if v["said"]["kind"] == "rule"])

    tests = _tests(compiled, task, rule_cases, refused, beside, [v for v in values if v["said"]["kind"] == "defines"], free)
    skipped = _skipped(compiled, [*rule_read, *pool_read, *second_read, *third_read])
    if not any(test["cases"] for test in tests):
        return NOTHING
    return {"qualname": qualname, "function": compiled["function"], "digest": digest, "tests": [t for t in tests if t["cases"]], "skipped": skipped}


_ACCEPTED = ("rule", "defines", "free")


def _boundary(task: dict, refused: dict, groups: list, read: list) -> tuple:
    """Each refusal's points and the points just beside them, from the second read: for a chosen refused point, its
    nearest neighbour that no refusal refuses and the premises do not leave open; for a chosen accepted point, every
    neighbour the refusal refuses by an edit the premises name (and the nearest one by any edit), the accepted point
    then beside it: the boundary crossed in every direction the premises name. ``(refused, beside)``, each by refusal
    id: the chosen refused points and the refused side of at most ``BOUNDARY`` pairs spread over all of them, and
    the accepted side of the same pairs, so every beside point's refused partner is tested too."""
    pairs: dict = {rid: [] for rid in refused}
    offset = 0
    for item, group in groups:
        found = list(zip(read[offset:offset + len(group)], (plain for _e, plain in group), strict=True))
        offset += len(group)
        if item["said"]["kind"] == "refuses":
            accepted = next((r for r, _plain in found if r["said"]["kind"] in _ACCEPTED), None)
            if accepted is not None:
                pairs[item["said"]["by"]].append((item, accepted))
            continue
        for rid, paired in pairs.items():
            crossing = [(r, plain) for r, plain in found if r["said"]["kind"] == "refuses" and r["said"]["by"] == rid]
            paired += [(r, item) for k, (r, plain) in enumerate(crossing) if plain or k == 0]
    chosen = {rid: _spread(list({_key(a) + _key(b): (a, b) for a, b in pairs[rid]}.values()), BOUNDARY) for rid in refused}
    points = {rid: _unique_points([*refused[rid], *(a for a, _b in chosen[rid])]) for rid in refused}
    return points, {rid: _unique_points([b for _a, b in chosen[rid]]) for rid in refused}


def _key(item: dict) -> str:
    return json.dumps(item["call"], sort_keys=True)


def _unique_points(items: list) -> list:
    """Points without repeats, by their call, first kept."""
    return list({_key(item): item for item in reversed(items)}.values())[::-1]


def _case(item: dict) -> dict:
    said = item["said"]
    return {"call": item["call"], "env": {k: _render(v) for k, v in item["env"].items()}, **({"value": said["value"]} if "value" in said else {}), **({"raises": said["raises"]} if "raises" in said else {})}


def _tests(compiled: dict, task: dict, rule_cases: list, refused: dict, beside: dict, defined: list, free: list) -> list:
    """The tests, each from one premise and of one sign: per rule, its outcome at its points; per refusal, the raise at
    its points and, beside them, no raise of its exception (no raise at all where the closure holds, ``closed``); per
    definition, its value at its points; per property, the property at every point where its ``when`` holds that is
    decided, refused, beside a refusal or free (and, where the closure holds, no raise at a point no refusal refuses)."""
    name = compiled["function"]
    out = []
    by_id = {r["id"]: r for r in [*compiled["rules"], *compiled["relations"]]}
    for rule in compiled["rules"]:
        cases = [_case(item) for item in rule_cases if item["said"]["by"] == rule["id"]]
        out.append({"name": _test_name(name, rule["id"], "rule"), "premise": rule["id"], "kind": "rule", "clause": rule["clause"], "cases": cases})
    closed = premises._closes(compiled)  # outside its refusals it returns: an accepted point raises nothing at all
    for rid, exception, _cond in task["refusals"]:
        clause = by_id[rid]["clause"]
        out.append({"name": _test_name(name, rid, "refuses"), "premise": rid, "kind": "refuses", "clause": clause, "exception": exception, "cases": [_case(item) for item in refused[rid]]})
        out.append({"name": _test_name(name, rid, "beside"), "premise": rid, "kind": "beside", "clause": clause, "exception": exception, "closed": closed, "cases": [_case(item) for item in beside[rid]]})
    for rid, _when, _expression, _open in task["defines"]:
        cases = [_case(item) for item in defined if item["said"]["by"] == rid]
        out.append({"name": _test_name(name, rid, "defines"), "premise": rid, "kind": "defines", "clause": by_id[rid]["clause"], "cases": cases})
    checked = _unique_points([*rule_cases, *defined, *free, *(i for rid in refused for i in refused[rid]), *(i for rid in beside for i in beside[rid])])
    for relation in _properties(compiled):
        if _reads_functions(compiled, relation):
            continue  # listed by ``_skipped``
        cases = [_case(item) for item in checked if _when_holds(relation["when"], item["env"])]
        test = {"name": _test_name(name, relation["id"], "holds"), "premise": relation["id"], "kind": "holds", "clause": relation["clause"],
                "holds": relation["holds"], "closed": closed, "cases": cases}
        if "result_type" in relation:
            test["result_type"] = relation["result_type"]
            if closed:
                test["cases"] = [case for case in cases if "raises" not in case]
        out.append(test)
    # An effect at the same points, refused ones among them (an argument changed before a refusal is changed), each
    # call made on a named argument object; beside the literal-call tests above, never in their place.
    for relation in _effects(compiled):
        if _reads_functions(compiled, relation):
            continue  # listed by ``_skipped``
        cases = [_case(item) for item in checked if _when_holds(relation["when"], item["env"])]
        out.append({"name": _test_name(name, relation["id"], "effect"), "premise": relation["id"], "kind": "effect", "clause": relation["clause"], "holds": relation["holds"], "signature": compiled["signature"], "cases": cases})
    return out


def _when_holds(conditions: list, env: dict) -> bool:
    """A conjunction of ``[parameter, comparison, constant]`` at a point (the evaluator's ``_premise_when``; pure)."""
    compare = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b, "==": lambda a, b: a == b, "!=": lambda a, b: a != b}
    return all(compare[op](env[name], value) for name, op, value in conditions)


def _reads_functions(compiled: dict, relation: dict) -> list:
    """The names a relation reads that are not its own: not a parameter, ``result``, ``raised``, an allowlisted builtin,
    ``SILENT``, ``after`` (an effect's) or a comprehension's variable, so another function or ``refuses``. In a test
    such a name would be the written function, so a property or an effect that reads one is never rendered."""
    if "result_type" in relation:
        return []
    tree = ast.parse(relation["holds"], mode="eval")
    bound = {t.id for c in ast.walk(tree) if isinstance(c, ast.comprehension) for t in ast.walk(c.target) if isinstance(t, ast.Name)}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    return sorted(names - set(compiled["inputs"]) - {"result", "raised", "SILENT", contracts.RELATION_AFTER} - contracts.RELATION_BUILTINS - bound)


def _skipped(compiled: dict, everything: list) -> dict:
    """What no test asserts, listed: the calls the premises leave open (``SILENT``), those no premise decides, those
    the evaluator could not evaluate, those where premises and reference disagree, and each property that names a
    function (it would read written code in a test)."""
    out: dict = {"silent": [], "undecided": [], "unevaluable": [], "conflict": []}
    for item in _unique_points(everything):
        kind = item["said"]["kind"]
        if kind in out:
            out[kind].append(_text(compiled["function"], item["call"]))
        elif kind == "unbound":
            out["unevaluable"].append(_text(compiled["function"], item["call"]))
    out["properties"] = [
        {"premise": relation["id"], "why": f"names {', '.join(named)}: a test would read written code"}
        for relation in [*_properties(compiled), *_effects(compiled)]
        if (named := _reads_functions(compiled, relation))
    ]
    return out


def _test_name(function: str, premise: str, sign: str) -> str:
    return f"test_{function}_premise_{re.sub(r'[^0-9A-Za-z_]', '_', premise)}_{sign}"


# ── The pytest source (pure) ───────────────────────────────────────────────────────────────────────────────────────


def _doc(test: dict) -> str:
    sign = {
        "rule": "its outcome at the rules' thresholds and their neighbours",
        "refuses": f"raises {test.get('exception')} where its condition holds",
        "beside": "raises nothing just beside each point where its condition holds: outside its refusals it returns" if test.get("closed") else f"does not raise {test.get('exception')} just beside each point where its condition holds",
        "defines": "the value it defines at points from the premises' constants",
        "holds": "it holds at every point here",
        "effect": "it holds of each argument object after a call made with it, here",
    }[test["kind"]]
    return f"From the confirmed premise {test['premise']} ({test['kind']}: {sign}). The brief: {test['clause']}"


# Each case is one literal call of the function, so the test is also a call site Detective reads its inputs from
# (``Detective/call_sites.py``: literal positional arguments). A raise is checked by exact class name, as ``raised ==
# '<Exc>'`` reads it.
_REFUSED = """
    def refused(call):
        try:
            got = call()
        except Exception as error:
            assert type(error).__name__ == {exception!r}, error
        else:
            raise AssertionError(f'the premises refuse this call with {exception}; it returned {{got!r}}')

"""
_BESIDE = """
    def beside(call):
        try:
            call()
        except Exception as error:
            assert type(error).__name__ != {exception!r}, error

"""
# Beside a refusal of a function the closure holds for (``premises._closes``): outside its refusals it returns.
_BESIDE_CLOSED = """
    def beside(call):
        try:
            call()
        except Exception as error:
            raise AssertionError(f'outside its refusals it returns; it raised {{type(error).__name__}}') from error

"""


# A value is checked by type and value, as the deciders compare a rule's outcome and a definition's result
# (``premises._EVALUATOR``'s ``_premise_same``): ``1``, ``1.0`` and ``True`` are three results.
_EXACT = """
    def exact(got, expected):
        if type(got) is not type(expected):
            return False
        if isinstance(got, (list, tuple)):
            return len(got) == len(expected) and all(exact(a, b) for a, b in zip(got, expected))
        if isinstance(got, dict):
            return got.keys() == expected.keys() and all(exact(got[k], expected[k]) for k in got)
        if isinstance(got, (set, frozenset)):
            return {(type(x), x) for x in got} == {(type(y), y) for y in expected}
        return got == expected

"""


def _render_test(function: str, test: dict) -> str:
    head = f"def {test['name']}():\n    {_doc(test)!r}\n"
    kind = test["kind"]
    if kind == "holds":
        return head + _render_property(function, test)
    if kind == "effect":
        return head + _render_effect(function, test)
    raises = {c.get("raises") for c in test["cases"]}
    if kind in ("refuses", "beside") or raises != {None}:
        if len(raises) != 1:  # a rule decides one outcome: its points cannot both return and raise
            raise ValueError("mixed_rule")
        exception = test.get("exception") or next(iter(raises))
        helper = "beside" if kind == "beside" else "refused"
        body = ((_BESIDE_CLOSED if test.get("closed") else _BESIDE) if kind == "beside" else _REFUSED).format(exception=exception)
        return head + body + "".join(f"    {helper}(lambda: {_text(function, c['call'])})\n" for c in test["cases"])
    return head + _EXACT + "".join(f"    assert exact({_text(function, c['call'])}, {c['value']})\n" for c in test["cases"])


def _render_property(function: str, test: dict) -> str:
    """A property as itself, at each point: the call made, ``result`` and ``raised`` read from it, the parameters bound
    to the call's own literals (so an implementation that mutates its argument cannot change what the property reads),
    the relation evaluated, and only True passing (``SILENT``, where the relation names it, says nothing). Where the
    closure holds (``closed``), a point no refusal refuses must also raise nothing: ``returns`` is passed True there."""
    names = list(test["cases"][0]["env"]) if test["cases"] else []
    silent = "SILENT" in {n.id for n in ast.walk(ast.parse(test["holds"], mode="eval")) if isinstance(n, ast.Name)}
    closed = bool(test.get("closed"))
    lines = ["", f"    def check({''.join(n + ', ' for n in names)}call{', returns' if closed else ''}):"]
    result_type = test.get("result_type")
    holds = test["holds"]
    if result_type in contracts.EXACT_RESULT_TYPES:
        if closed:
            return "    import builtins\n" + "".join(
                f"    assert builtins.type({_text(function, case['call'])}) is builtins.{result_type}\n" for case in test["cases"]
            )
        lines.append("        import builtins")
        holds = f"raised is not None or builtins.type(result) is builtins.{result_type}"
    lines += ["        SILENT = object()"] if silent else []
    lines += [
        "        result = raised = None",
        "        try:",
        "            result = call()",
        "        except Exception as error:",
        "            raised = type(error).__name__",
        *(["        assert raised is None or not returns, ('outside its refusals it returns', raised)"] if closed else []),
        f"        held = {holds}",
        f"        assert held is True{' or held is SILENT' if silent else ''}, ({''.join(n + ', ' for n in names)}result, raised)",
        "",
    ]
    lines += [f"    check({''.join(c['env'][n] + ', ' for n in names)}lambda: {_text(function, c['call'])}{', ' + str('raises' not in c) if closed else ''})" for c in test["cases"]]
    return "\n".join(lines) + "\n"


# An effect's ``after``: each argument object, read after the call (``premises``' docstring, "Effects").
_AFTER = """
    class After:
        'after.<input>: the object passed as that input, itself, as it is after the call.'

        def __init__(self, **given):
            self.__dict__.update(given)

        def __repr__(self):
            return 'after' + repr(self.__dict__)
"""


def _render_effect(function: str, test: dict) -> str:
    """An effect at each point (premises' docstring, "Effects"): each argument bound to a name, ``x_<input> =
    <literal>``; the call made with those objects, ``f(x_<input>, ...)``; ``result`` and ``raised`` read from it; each
    input bound to its own literal, the value before the call; ``after.<input>`` the argument object itself; and the
    relation evaluated, only True passing (``SILENT``, where the relation names it, says nothing). A raise is read, not
    refused: an effect holds whether the call returns or raises."""
    names = list(test["cases"][0]["env"]) if test["cases"] else []
    signature = test["signature"]
    made = _text(function, {"args": [f"x_{p}" for p in signature["positional"]], "kwargs": {p: f"x_{p}" for p in signature["keyword"]}})
    silent = "SILENT" in {n.id for n in ast.walk(ast.parse(test["holds"], mode="eval")) if isinstance(n, ast.Name)}
    lines = [_AFTER, f"    def check({''.join(n + ', ' for n in names)}after, call):"]
    lines += ["        SILENT = object()"] if silent else []
    lines += [
        "        result = raised = None",
        "        try:",
        "            result = call()",
        "        except Exception as error:",
        "            raised = type(error).__name__",
        f"        held = {test['holds']}",
        f"        assert held is True{' or held is SILENT' if silent else ''}, ({''.join(n + ', ' for n in names)}after, result, raised)",
        "",
    ]
    for case in test["cases"]:
        lines += [f"    x_{n} = {case['env'][n]}" for n in names]
        given = ", ".join(f"{n}=x_{n}" for n in names)
        lines.append(f"    check({''.join(case['env'][n] + ', ' for n in names)}After({given}), lambda: {made})")
    return "\n".join(lines) + "\n"


def _header(taught: dict) -> str:
    lines = [f"# Intent tests derived by uroboros.harness.teaching from the confirmed premises of {taught['qualname']} (restatement sha256 {taught['digest']})."]
    lines.append("# Never written: they are regenerated from the premises, and every expected value is the premises' own, computed in the sandbox.")
    for kind, words in (("silent", "SILENT, left open on purpose (teacher questions)"), ("undecided", "decided by no premise"), ("unevaluable", "not evaluable by the premises"), ("conflict", "premises and their reference disagree")):
        calls = taught["skipped"][kind]
        if calls:
            more = f" (and {len(calls) - _LISTED} more)" if len(calls) > _LISTED else ""
            lines.append(f"# Skipped, {words}: {len(calls)} calls: " + "; ".join(c.replace("\n", "\\n") for c in calls[:_LISTED]) + more)
    for item in taught["skipped"]["properties"]:
        lines.append(f"# Skipped, the property {item['premise']}: {item['why']}")
    return "\n".join(lines) + "\n"


def render(taught: dict) -> str:
    """The teaching set as pytest source (pure): a header naming the premises' digest and listing what was skipped,
    then one test per premise and sign."""
    return _header(taught) + "\n\n" + "\n\n".join(_render_test(taught["function"], test) for test in taught["tests"])


WRITER_SAMPLE_BYTES = 6144


def _writer_cases(cases: list[dict]) -> list[dict]:
    shortest: dict[bool, tuple[int, int]] = {}
    for index, case in enumerate(cases):
        signed = "raises" in case
        size = len(json.dumps(case["call"], ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        choice = shortest.get(signed)
        if choice is None or size < choice[0]:
            shortest[signed] = (size, index)
    return [cases[index] for index in sorted(index for _size, index in shortest.values())]


def writer_sample(taught: dict, source: str) -> dict | None:
    """Project a bounded representative per test and outcome sign for the writer."""
    try:
        digest = taught["digest"]
        if (
            not isinstance(digest, str)
            or re.fullmatch(r"[0-9a-f]{64}", digest) is None
            or not isinstance(source, str)
            or source != render(taught)
        ):
            return None
        tests = [{**test, "cases": _writer_cases(test["cases"])} for test in taught["tests"]]
        omitted = sum(len(test["cases"]) - len(sample["cases"]) for test, sample in zip(taught["tests"], tests, strict=True))
        if not omitted:
            return None
        sampled = render({**taught, "tests": tests})
        full = source.encode("utf-8")
        size = len(sampled.encode("utf-8"))
        if size >= len(full) or size > WRITER_SAMPLE_BYTES:
            return None
        ast.parse(sampled)
    except (AttributeError, KeyError, TypeError, ValueError, SyntaxError, RecursionError):
        return None
    return {
        "source": sampled,
        "full_source_sha256": hashlib.sha256(full).hexdigest(),
        "restatement": digest,
        "omitted_cases": omitted,
    }


def intent_tests(contract: dict, qualname: str, eng: dict | None = None) -> tuple:
    """A function's intent tests, both signs, derived from its confirmed premises: ``("ok", source)`` or ``(code,
    "")`` (the module docstring's codes)."""
    taught = derive(contract, qualname, eng)
    if isinstance(taught, str):
        return taught, ""
    return OK, render(taught)


# ── The coverage lines (pure over a teaching set) ─────────────────────────────────────────────────────────────────

_NODE_CATEGORY = (
    (ast.BinOp, "ARITHMETIC", lambda n: type(n.op).__name__),
    (ast.UnaryOp, "LOGICAL", lambda n: type(n.op).__name__),
    (ast.BoolOp, "LOGICAL", lambda n: type(n.op).__name__),
    (ast.Compare, "BOUNDARY", lambda n: type(n.ops[0]).__name__),
    (ast.Call, "SWAP", lambda n: "Call"),
)


def _shown(cases: list, function: str, k: int = 6) -> str:
    calls = [_text(function, c["call"]) for c in cases]
    more = f", and {len(calls) - k} more" if len(calls) > k else ""
    return "; ".join(calls[:k]) + more


def _expression_lines(relation: dict, cases: list, function: str) -> list:
    """A relation's operations as coverage lines: each kind of arithmetic, comparison, connective and call it uses,
    over the points its test checks."""
    out, seen = [], set()
    for sub in ast.walk(ast.parse(relation["holds"], mode="eval")):
        for node_type, category, operator in _NODE_CATEGORY:
            if isinstance(sub, node_type) and (category, operator(sub)) not in seen:
                if category == "LOGICAL" and isinstance(sub, ast.UnaryOp) and not isinstance(sub.op, ast.Not):
                    category = "ARITHMETIC"
                seen.add((category, operator(sub)))
                out.append({"category": category, "subject": f"{relation['id']}: {relation['clause']}"[:200], "operator": operator(sub), "range": _shown(cases, function)})
    return out


def _never(taught: dict, compiled: dict) -> list:
    """What the function must never do, from the values the premises decide at the points: each line only where the
    points show it."""
    function = taught["function"]
    valued = [c for t in taught["tests"] if t["kind"] in ("rule", "defines") for c in t["cases"] if "value" in c]
    refused = [c for t in taught["tests"] if t["kind"] in ("rule", "refuses") for c in t["cases"] if "raises" in c]
    values = [ast.literal_eval(c["value"]) for c in valued]
    out = []

    def line(operator: str, cases: list, subject: str = "the result") -> None:
        out.append({"category": "OUTPUT", "subject": subject, "operator": operator, "range": _shown(cases, function)})

    if valued and all(v is not None for v in values):
        line("none", valued)
    distinct = {}
    for case in valued:
        distinct.setdefault(case["value"], case)
    if len(distinct) >= 2:
        line("const", list(distinct.values()))
    if valued and refused:
        line("raise", [*refused[:3], *valued[:3]], "the raise-versus-return contract")
    if len(compiled["inputs"]) == 1:
        moved = [c for c in valued if next(iter(c["env"].values())) != c["value"]]
        if moved:
            line("id", moved)
    bools = [c for c, v in zip(valued, values, strict=True) if isinstance(v, bool)]
    if bools and len(bools) == len(valued):
        trues = [c for c in bools if c["value"] == "True"]
        falses = [c for c in bools if c["value"] == "False"]
        if trues and falses:
            line("true", falses, "the verdict")
            line("false", trues, "the verdict")
            line("not", [trues[0], falses[0]], "the verdict")
    numbers = [(c, v) for c, v in zip(valued, values, strict=True) if _number(v)]
    if numbers:
        if any(v < 0 for _c, v in numbers):
            line("abs", [c for c, v in numbers if v < 0])
        if any(v < 0 for _c, v in numbers) and any(v > 0 for _c, v in numbers):
            line("neg", [c for c, v in numbers if v != 0])
        if all(isinstance(v, int) for _c, v in numbers):
            line("±1", [c for c, _v in numbers])
    filled = [c for c, v in zip(valued, values, strict=True) if isinstance(v, str | list | tuple | dict) and v]
    if filled:
        line("empty", filled)
    for relation in _properties(compiled):
        subjects = [n.args[0] for n in ast.walk(ast.parse(relation["holds"], mode="eval")) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "isinstance" and n.args]
        if "result_type" in relation or any(isinstance(s, ast.Name) and s.id == "result" for s in subjects):
            cases = next((t["cases"] for t in taught["tests"] if t["premise"] == relation["id"]), [])
            if cases:
                line("type", cases, f"{relation['id']}: {relation['clause']}"[:200])
    return out


def _covers(taught: dict, compiled: dict) -> list:
    """What the function must do, by Wesker category: the rules' thresholds (BOUNDARY) and outcomes (VALUE), each
    refusal (EXCEPTION), and each relation's operations."""
    function = taught["function"]
    tests = {t["premise"] + ":" + t["kind"]: t for t in taught["tests"]}
    out = []
    rule_cases = [c for t in taught["tests"] if t["kind"] == "rule" for c in t["cases"]]
    if compiled["rules"]:
        for name in compiled["inputs"]:
            conds = sorted({repr(v) for rule in compiled["rules"] for p, _op, v in rule["when"] if p == name})
            if conds:
                out.append({"category": "BOUNDARY", "subject": f"{name} at the rules' thresholds {', '.join(conds)}", "operator": "Compare", "range": _shown(rule_cases, function, 12)})
        outcomes = sorted({rule["then"] for rule in compiled["rules"]})
        out.append({"category": "VALUE", "subject": "the outcomes the rules name", "operator": "Constant", "range": "; ".join(outcomes)})
    for rule in compiled["rules"]:
        if rule["then"].startswith("raises:"):
            cases = tests.get(rule["id"] + ":rule", {}).get("cases", [])
            out.append({"category": "EXCEPTION", "subject": f"{rule['id']}: {rule['clause']}"[:200], "operator": "Raise", "range": _shown(cases, function) or "no point sampled"})
    for relation in compiled["relations"]:
        if relation["refusal"] is not None:
            refused = tests.get(relation["id"] + ":refuses", {}).get("cases", [])
            beside = tests.get(relation["id"] + ":beside", {}).get("cases", [])
            out.append({"category": "EXCEPTION", "subject": f"{relation['id']}: {relation['clause']}"[:200], "operator": "Raise", "range": f"raised at {_shown(refused, function)}; not raised beside, at {_shown(beside, function)}"})
            continue
        kind = "defines" if relation["defines"] is not None else "effect" if relation.get("effect") else "holds"
        cases = tests.get(relation["id"] + ":" + kind, {}).get("cases", [])
        if cases:
            out += _expression_lines(relation, cases, function)
    return out


def operations(contract: dict, qualname: str, taught: dict | None = None, eng: dict | None = None) -> tuple:
    """The ``covers`` and ``never`` lines derived from the same premises and points as the intent tests: ``("ok",
    {"covers": [...], "never": [...]})`` or ``(code, {})``. ``taught`` reuses a teaching set already derived."""
    taught = taught if taught is not None else derive(contract, qualname, eng)
    if isinstance(taught, str):
        return taught, {}
    compiled = premises.compile_premises(contract, qualname)
    covers = _covers(taught, compiled)
    never = _never(taught, compiled)
    if not covers:
        return NOTHING, {}
    return OK, {"covers": covers, "never": never}
