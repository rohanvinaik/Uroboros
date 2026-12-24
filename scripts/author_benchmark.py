"""The local 4B in the contract writer's seat, measured on the eight example briefs (docs/ARCHITECTURE.md, The third
stage, item 14, unknown (f)).

Each example form is the authored reference. Its brief is what the seat is given as ``instructions``, built from the
form and nothing else: the module path and the module's ``doc``, then one line per function, in the form's order,
``name(param, ...): <the function's prose>``. The seat's record also carries what it always does: ``imports`` and
``globals`` (both empty: a new module), Wesker's categories and the output operators (``contract._seat_evidence``).
The call is ``contract.write_contract`` itself, under the 4B's profile with two changes, both in this process only:

- ``num_predict`` is the contract-write cassette's own reservation (8,192), not the profile's 2,048, which a
  whole contract outgrows; temperature stays 0 and thinking off;
- the wall is 1,800 s, not 180 s, for a machine under load.

One live call per brief. The cassette's own budget would retry an unparseable reply with a second call; the wire here
answers that retry with the same reply, so it ends ``stop_no_progress`` with no second call. A second call is made only
after a transport error.

Scored against the authored form, part by part:

- seat: ``write_contract``'s code (``written``, or the build's or the seat's refusal);
- names and parameters: the given function names written, and each function's parameters as its template's signature
  (or, without one, its premises' inputs) states them, against the authored ones;
- combines: the (function, combined) pairs against the authored ones;
- intent tests, run in the sandbox against a correct reference under the reply's own test imports: the acceptance
  oracles (``examples/acceptance.py``) for six briefs, and a hand reference for the usage bill and the settings
  parser, each first checked against the authored tests. Then the ground checks: each ``assert`` (or call under
  ``pytest.raises``) reduced, after unrolling loops and ``parametrize`` over literals, to ``(call with literal
  arguments, relation, expected literal)``; ``assert f(x)`` and ``== True`` read alike, as do ``not f(x)`` and
  ``== False``. ``checks right``: the reply's ground checks the reference satisfies. ``authored asserts``: authored
  assertion statements all of whose ground instances the reply checks exactly (``full``), some of them (``part``),
  of those that reduce to ground checks at all; and the unique authored ground checks matched;
- premises: written; compiled in a copy of the authored contract, under the authored qualname (as the authoring
  gate's reading cross-check does); rules compared with the authored rules by mutual entailment; the authored intent
  tests run against the module the reply's premises define;
- the authoring gate on the seated contract (``premises.authoring_gate``);
- template and holes: template or archetype, hole kinds and choices against the authored, and whether the line could
  ask for the cells (``contract.call_schema``).

Beside them, what needs no model, from the same forms: the brief reader on each function's prose (``brief.reading``,
its rules compared with the authored ones), the combines read from the prose (a function whose prose names another
of the module's functions combines it), and the scaffold the premises' shape names (item 13) beside the authored one.

    uv run python scripts/author_benchmark.py --dry-run --out FILE   # no calls: each authored form as the reply,
                                                                      # and one broken form; every part must score full
    uv run python scripts/author_benchmark.py --out FILE              # the live baseline, one call per brief
    uv run python scripts/author_benchmark.py --replies FILE --out FILE2   # rescore saved replies, no calls
"""

from __future__ import annotations

import argparse
import ast
import copy
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from uroboros.harness import brief, contract, detective, entail, model, premises

ROOT = Path(__file__).resolve().parent.parent

BASE_PROFILE = "qwen3.5-4b"
PROFILE = "qwen3.5-4b@author-seat"
REPLY_TOKENS = 8192  # the contract-write cassette's own num_predict
WALL_S = 1800

# ── The briefs and their references ─────────────────────────────────────────────────────────────────────────────

_GIVEN = (
    "from uroboros_oracles import {names}\n\n\n"
    "def _given(outcome):\n    if outcome[0] == 'ok':\n        return outcome[1]\n    raise ValueError(outcome[0])\n\n\n"
)
_HAND_BILL = (
    "def excess_units(used, included):\n    return used - included if used > included else 0\n\n\n"
    "def total_cents(used, included, rate_cents, base_cents):\n    return base_cents + excess_units(used, included) * rate_cents\n"
)
_HAND_PAIRS = (
    "def read_pair(line):\n    key, sign, value = line.partition('=')\n    key = key.strip(' ')\n"
    "    if not sign or not key:\n        raise ValueError(line)\n    return (key, value.strip(' '))\n\n\n"
    "def read_settings(text):\n    settings = {}\n    for line in text.split('\\n'):\n"
    "        if line.strip() == '' or line.lstrip(' ')[:1] == '#':\n            continue\n"
    "        key, value = read_pair(line)\n        if key in settings:\n            raise ValueError(line)\n"
    "        settings[key] = value\n    return settings\n"
)
BRIEFS = [
    {"name": "bands", "form": "age-bands.form.json", "reference": "acceptance",
     "source": _GIVEN.format(names="ref_band") + "def age_band(age):\n    return _given(ref_band(age))\n"},
    {"name": "money", "form": "money.form.json", "reference": "acceptance",
     "source": "import decimal\n\ndecimal.getcontext().prec = 1000  # the oracle's own Decimal, wide enough to stay exact\n"
     + _GIVEN.format(names="ref_percent") + "def percent_of(amount_cents, basis_points):\n    return _given(ref_percent(amount_cents, basis_points))\n"},
    {"name": "slug", "form": "slug.form.json", "reference": "acceptance",
     "source": _GIVEN.format(names="ref_slug") + "def slugify(title):\n    return _given(ref_slug(title))\n"},
    {"name": "duration", "form": "duration.form.json", "reference": "acceptance",
     "source": _GIVEN.format(names="ref_dur") + "def parse_duration(text):\n    return _given(ref_dur(text))\n"},
    {"name": "isbn", "form": "isbn.form.json", "reference": "acceptance",
     "source": _GIVEN.format(names="ref_digit, ref_checksum, ref_valid")
     + "def isbn_digit(ch, last):\n    return _given(ref_digit(ch, last))\n\n\n"
     + "def isbn_checksum(digits):\n    return _given(ref_checksum(digits))\n\n\n"
     + "def is_valid_isbn10(text):\n    return _given(ref_valid(text))\n"},
    {"name": "ranges", "form": "ranges.form.json", "reference": "acceptance",
     "source": _GIVEN.format(names="ref_merge") + "def merge_ranges(ranges):\n    return _given(ref_merge(ranges))\n"},
    {"name": "usage-bill", "form": "usage-bill.form.json", "reference": "hand", "source": _HAND_BILL},
    {"name": "pairs", "form": "pairs.form.json", "reference": "hand", "source": _HAND_PAIRS},
]


def load_form(item: dict) -> dict:
    return json.loads((ROOT / "examples" / item["form"]).read_text())


def form_functions(form: dict) -> list:
    """The form's function entries in its own order (its body, then any class's members)."""
    out = []
    for member in form.get("body") or []:
        if isinstance(member, dict) and isinstance(member.get("function"), str):
            out.append(member)
        elif isinstance(member, dict) and isinstance(member.get("members"), list):
            out.extend(m for m in member["members"] if isinstance(m, dict) and isinstance(m.get("function"), str))
    return out


def _arg_names(args: object) -> list | None:
    if not isinstance(args, ast.arguments):
        return None
    return [a.arg for a in [*args.posonlyargs, *args.args, *args.kwonlyargs]]


def authored(item: dict) -> dict:
    """The authored reference: its form, seated contract, and each function by name with its qualname, node, params
    and combines."""
    form = load_form(item)
    code, seated = contract.seat_contract(copy.deepcopy(form))
    assert code == "ok", f"{item['name']}: the authored form does not seat: {code}"
    names = {}
    for qualname in contract.call_order(seated):
        node = contract._find(seated, qualname)[0]
        names[node["function"]] = {"qualname": qualname, "node": node, "params": _arg_names(premises.parameters(node))}
    for entry in form_functions(form):
        names[entry["function"]]["combines"] = list(entry.get("combines") or [])
        names[entry["function"]]["entry"] = entry
    return {"form": form, "seated": seated, "functions": names, "order": [e["function"] for e in form_functions(form)]}


def instructions(ref: dict) -> str:
    """The brief the seat is given: the module, then each function's name, parameters and prose, in the form's order."""
    form = ref["form"]
    lines = [f"Module {form['path']}: {form['doc']}", ""]
    for name in ref["order"]:
        fn = ref["functions"][name]
        lines.append(f"{name}({', '.join(fn['params'] or [])}): {fn['entry']['doc']['prose']}")
    return "\n".join(lines)


# ── The wire: one live call per brief ───────────────────────────────────────────────────────────────────────────


def _ollama_ps() -> list:
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=5) as resp:
            return [{"name": m.get("name"), "size_vram": m.get("size_vram")} for m in json.load(resp).get("models", [])]
    except Exception as exc:  # noqa: BLE001 — a reading of the machine, never a decision
        return [f"unreadable: {type(exc).__name__}"]


class Wire:
    """``chat`` for ``write_contract``: one live call; a second only after a transport error. The cassette's own retry
    of a reply that did not admit gets the same reply back, so no second call is made. ``replay`` stands in for the
    model entirely (a dry run, or rescoring saved replies)."""

    def __init__(self, replay: str | None = None):
        self.replay = replay
        self.calls: list = []
        self.answer: tuple | None = None
        self.spent = False
        self.payload: dict = {}

    def __call__(self, endpoint: str, payload: dict, timeout_s: float, api: str) -> tuple:
        self.payload = payload
        if self.answer is not None:
            return self.answer
        if self.replay is not None:
            self.answer = (self.replay, {"replayed": True})
            return self.answer
        if self.spent:
            raise model.TransportError("author_benchmark: the call budget is spent")
        for attempt in (0, 1):
            started, load = time.time(), os.getloadavg()
            call = {"attempt": attempt, "load": [round(x, 2) for x in load], "resident": _ollama_ps(), "timeout_s": timeout_s}
            try:
                content, telemetry = model.chat(endpoint, payload, timeout_s, api)
            except model.TransportError as exc:
                self.calls.append({**call, "seconds": round(time.time() - started, 1), "error": str(exc)})
                if attempt == 0:
                    continue
                self.spent = True
                raise
            self.calls.append({**call, "seconds": round(time.time() - started, 1), "telemetry": telemetry})
            self.answer = (content, telemetry)
            return self.answer
        raise AssertionError("unreachable")


def register_profile() -> None:
    base = copy.deepcopy(contract.MODELS[BASE_PROFILE])
    contract.MODELS[PROFILE] = {
        **base,
        "options": {**base["options"], "num_predict": REPLY_TOKENS},
        "timeout_s": WALL_S,
        "why": "author_benchmark: the 4B profile with the contract-write cassette's reply reservation and a long wall",
    }


def write(ref: dict, wire: Wire, categories: dict) -> dict:
    """One brief through the seat: ``write_contract``'s code, what it returned, the reply as the model gave it, and the
    call's record."""
    text = instructions(ref)
    started = time.time()
    code, written, outcome = contract.write_contract(text, ref["form"]["path"], PROFILE, [], [], chat=wire, categories=categories)
    seconds = round(time.time() - started, 1)
    raw = outcome.records[0].content if outcome is not None and outcome.records else None
    reply = None
    if outcome is not None and isinstance(outcome.values.get("contract"), dict):
        reply = outcome.values["contract"]
    elif isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            reply = parsed.get("contract") if isinstance(parsed, dict) else None
        except ValueError:
            reply = None
    messages = wire.payload.get("messages") or []
    return {
        "instructions": text,
        "prompt": [m.get("content") for m in messages],
        "options": wire.payload.get("options"),
        "think": wire.payload.get("think"),
        "model": wire.payload.get("model"),
        "code": code,
        "outcome": {"status": outcome.status, "reason": outcome.reason, "records": [{"admission": r.admission, "move": r.move, "error": r.error} for r in outcome.records]} if outcome is not None else None,
        "raw": raw,
        "reply": reply,
        "seated": written if code == "written" or (isinstance(written, dict) and "detective" in written) else None,
        "calls": wire.calls,
        "seconds": seconds,
    }


# ── Running tests against a reference, in the sandbox ───────────────────────────────────────────────────────────

_CHECKER = r'''
import ast, builtins, importlib, json, signal, sys
sys.path.insert(0, sys.argv[1])
module = importlib.import_module(sys.argv[2])
checks = json.load(open(sys.argv[3]))


class Late(Exception):
    pass


def late(*_):
    raise Late()


def kinds(text):
    tree = ast.parse(text, mode="eval").body
    names = tree.elts if isinstance(tree, ast.Tuple) else [tree]
    out = []
    for n in names:
        name = n.attr if isinstance(n, ast.Attribute) else n.id
        out.append(getattr(builtins, name))
    return tuple(out)


signal.signal(signal.SIGALRM, late)
verdicts = []
for call, relation, expected in checks:
    try:
        tree = ast.parse(call, mode="eval").body
        fn = getattr(module, tree.func.id)
        args = [ast.literal_eval(a) for a in tree.args]
        want = ast.literal_eval(expected) if relation not in ("raises", "isinstance", "truthy", "falsy") else expected
    except Exception as exc:
        verdicts.append("unreadable")
        continue
    signal.alarm(2)
    try:
        try:
            value, raised = fn(*args), None
        except Late:
            raise
        except Exception as exc:
            value, raised = None, exc
        signal.alarm(0)
    except Late:
        verdicts.append("timeout")
        continue
    try:
        if relation == "raises":
            ok = raised is not None and isinstance(raised, kinds(expected))
        elif raised is not None:
            ok = False
        elif relation == "==":
            ok = value == want
        elif relation == "!=":
            ok = value != want
        elif relation == "truthy":
            ok = bool(value)
        elif relation == "falsy":
            ok = not value
        elif relation == "isinstance":
            ok = isinstance(value, kinds(expected))
        elif relation == "in":
            ok = value in want
        elif relation == "not in":
            ok = value not in want
        else:
            ok = {"<": value < want, "<=": value <= want, ">": value > want, ">=": value >= want}[relation]
    except Exception:
        ok = False
    verdicts.append("right" if ok else "wrong")
print(json.dumps(verdicts))
'''


def _python() -> str:
    return detective.engine().get("python") or sys.executable


def against_reference(item: dict, path: str, tests: str, checks: list) -> dict:
    """``tests`` run under pytest, and ``checks`` evaluated, against the brief's reference written at ``path``, in the
    sandbox: ``{"run", "tests": [{"test", "passed", "detail"}], "checks": [verdict]}``."""
    with tempfile.TemporaryDirectory(prefix="uroboros-author-bench-") as folder:
        root = Path(folder)
        module = Path(path)
        (root / module).parent.mkdir(parents=True, exist_ok=True)
        (root / module).write_text(item["source"])
        shutil.copy(ROOT / "examples" / "acceptance.py", root / "uroboros_oracles.py")
        (root / "tests").mkdir()
        test_path = root / "tests" / f"test_{module.stem}.py"
        test_path.write_text(tests)
        (root / "pytest.ini").write_text("[pytest]\npythonpath = .\n")
        (root / "conftest.py").write_text(premises._RECORDER)
        python = _python()
        command = detective.sandboxed([python, "-I", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", str(root / "pytest.ini"), str(test_path)], root)
        run = "ran"
        try:
            done = subprocess.run(command, cwd=root, text=True, capture_output=True, check=False, timeout=300)
        except subprocess.TimeoutExpired:
            run, done = "timeout", None
        try:
            seen = json.loads((root / "outcomes.json").read_text())
        except (OSError, ValueError):
            seen = []
            if run == "ran":
                run = f"exit_{done.returncode}:{(done.stdout + done.stderr).strip()[-300:]}"
        verdicts: list = []
        if checks:
            (root / "_checks.json").write_text(json.dumps(checks))
            (root / "_checker.py").write_text(_CHECKER)
            dotted = ".".join(module.with_suffix("").parts)
            command = detective.sandboxed([python, "-I", "-B", str(root / "_checker.py"), str(root), dotted, str(root / "_checks.json")], root)
            try:
                done = subprocess.run(command, cwd=root, text=True, capture_output=True, check=False, timeout=300)
                verdicts = json.loads(done.stdout.strip().splitlines()[-1]) if done.stdout.strip() else ["checker_failed"] * len(checks)
            except (subprocess.TimeoutExpired, ValueError, IndexError):
                verdicts = ["checker_failed"] * len(checks)
    return {"run": run, "tests": seen, "checks": verdicts}


# ── Ground checks: assertions reduced to (call, relation, expected) ─────────────────────────────────────────────


class _Opaque(Exception):
    pass


_BIN = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.FloorDiv: lambda a, b: a // b, ast.Mod: lambda a, b: a % b, ast.Pow: lambda a, b: a**b}
_REL = {ast.Eq: "==", ast.NotEq: "!=", ast.Is: "==", ast.IsNot: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.In: "in", ast.NotIn: "not in"}
_FLIP = {"==": "==", "!=": "!=", "<": ">", "<=": ">=", ">": "<", ">=": "<="}


def _literal(node: ast.AST, env: dict) -> object:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        raise _Opaque
    if isinstance(node, ast.Tuple):
        return tuple(_literal(e, env) for e in node.elts)
    if isinstance(node, ast.List):
        return [_literal(e, env) for e in node.elts]
    if isinstance(node, ast.Set):
        try:
            return {_literal(e, env) for e in node.elts}
        except TypeError as exc:
            raise _Opaque from exc
    if isinstance(node, ast.Dict):
        if any(k is None for k in node.keys):
            raise _Opaque
        try:
            return {_literal(k, env): _literal(v, env) for k, v in zip(node.keys, node.values, strict=True)}
        except TypeError as exc:
            raise _Opaque from exc
    if isinstance(node, ast.UnaryOp):
        value = _literal(node.operand, env)
        try:
            return {ast.USub: lambda v: -v, ast.UAdd: lambda v: +v, ast.Not: lambda v: not v}[type(node.op)](value)
        except (KeyError, TypeError) as exc:
            raise _Opaque from exc
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
        left, right = _literal(node.left, env), _literal(node.right, env)
        if isinstance(node.op, ast.Pow) and not (isinstance(left, int) and isinstance(right, int) and abs(left) <= 10**6 and 0 <= right <= 128):
            raise _Opaque
        if isinstance(node.op, ast.Mult) and any(isinstance(v, str | list | tuple) for v in (left, right)) and any(isinstance(v, int) and v > 10000 for v in (left, right)):
            raise _Opaque
        try:
            return _BIN[type(node.op)](left, right)
        except Exception as exc:  # not a literal after all
            raise _Opaque from exc
    raise _Opaque


def _iterate(node: ast.AST, env: dict) -> list:
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "range" and not node.keywords:
        bounds = [_literal(a, env) for a in node.args]
        if not bounds or not all(isinstance(b, int) for b in bounds) or len(bounds) > 3:
            raise _Opaque
        span = range(*bounds)
        if len(span) > 1000:
            raise _Opaque
        return list(span)
    value = _literal(node, env)
    if isinstance(value, str | list | tuple | set | dict) and len(value) <= 1000:
        return list(value)
    raise _Opaque


def _bind(target: ast.AST, value: object, env: dict) -> None:
    if isinstance(target, ast.Name):
        env[target.id] = value
        return
    if isinstance(target, ast.Tuple | ast.List) and isinstance(value, tuple | list | str) and len(value) == len(target.elts):
        for t, v in zip(target.elts, value, strict=True):
            _bind(t, v, env)
        return
    raise _Opaque


def _call(node: ast.AST, env: dict, functions: dict) -> str | None:
    """A call to one of the module's functions with literal arguments, written positionally in the authored order;
    None when the node calls none of them."""
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in functions):
        return None
    params = functions[node.func.id] or []
    if any(isinstance(a, ast.Starred) for a in node.args):
        raise _Opaque
    args = [_literal(a, env) for a in node.args]
    named = {}
    for kw in node.keywords:
        if kw.arg is None or kw.arg not in params:
            raise _Opaque
        named[kw.arg] = _literal(kw.value, env)
    for name in params[len(args):]:
        if name not in named:
            break
        args.append(named.pop(name))
    if named:
        raise _Opaque
    return f"{node.func.id}({', '.join(repr(a) for a in args)})"


def _assertion(test: ast.AST, env: dict, functions: dict) -> tuple:
    if isinstance(test, ast.Compare) and len(test.ops) == 1:
        left, right, relation = test.left, test.comparators[0], _REL.get(type(test.ops[0]))
        call = _call(left, env, functions)
        if call is None:
            call = _call(right, env, functions)
            if call is None or relation not in _FLIP:
                raise _Opaque
            left, right, relation = right, left, _FLIP[relation]
        if relation is None:
            raise _Opaque
        expected = _literal(right, env)
        if isinstance(test.ops[0], ast.Is | ast.IsNot) and not any(expected is v for v in (None, True, False)):
            raise _Opaque  # identity with a value that is not a singleton: not a value check
        if relation in ("==", "!=") and isinstance(expected, bool):
            return (call, "truthy" if expected == (relation == "==") else "falsy", "")
        return (call, relation, repr(expected))
    if isinstance(test, ast.Call) and isinstance(test.func, ast.Name) and test.func.id == "isinstance" and len(test.args) == 2:
        call = _call(test.args[0], env, functions)
        if call is None:
            raise _Opaque
        return (call, "isinstance", ast.unparse(test.args[1]))
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        call = _call(test.operand, env, functions)
        if call is not None:
            return (call, "falsy", "")
    call = _call(test, env, functions)
    if call is not None:
        return (call, "truthy", "")
    raise _Opaque


def _raises(node: ast.AST) -> bool:
    func = node.func if isinstance(node, ast.Call) else None
    return (isinstance(func, ast.Attribute) and func.attr == "raises" and isinstance(func.value, ast.Name) and func.value.id == "pytest") or (isinstance(func, ast.Name) and func.id == "raises")


def _note(statements: dict, stmt: ast.AST, instance: tuple | None) -> None:
    entry = statements.setdefault((stmt.lineno, stmt.col_offset), {"text": ast.unparse(stmt)[:160], "instances": [], "opaque": False})
    if instance is None:
        entry["opaque"] = True
    elif instance not in entry["instances"]:
        entry["instances"].append(instance)


def _opaque_all(stmt: ast.AST, statements: dict) -> None:
    for node in ast.walk(stmt):
        if isinstance(node, ast.Assert):
            _note(statements, node, None)


def _walk(body: list, env: dict, functions: dict, statements: dict) -> None:
    env = dict(env)
    for stmt in body:
        if isinstance(stmt, ast.Assert):
            try:
                _note(statements, stmt, _assertion(stmt.test, env, functions))
            except _Opaque:
                _note(statements, stmt, None)
        elif isinstance(stmt, ast.With) and len(stmt.items) == 1 and _raises(stmt.items[0].context_expr):
            given = stmt.items[0].context_expr.args
            kind = ast.unparse(given[0]) if given else "Exception"
            for inner in stmt.body:
                value = inner.value if isinstance(inner, ast.Expr | ast.Assign) else None
                try:
                    call = _call(value, env, functions) if value is not None else None
                except _Opaque:
                    call = None
                _note(statements, inner, (call, "raises", kind) if call else None)
        elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) and _raises(stmt.value) and len(stmt.value.args) >= 2:
            raised = stmt.value
            twin = ast.Call(func=raised.args[1], args=raised.args[2:], keywords=raised.keywords)
            try:
                call = _call(twin, env, functions)
            except _Opaque:
                call = None
            _note(statements, stmt, (call, "raises", ast.unparse(raised.args[0])) if call else None)
        elif isinstance(stmt, ast.For) and not stmt.orelse:
            try:
                values = _iterate(stmt.iter, env)
                for value in values:
                    inner = dict(env)
                    _bind(stmt.target, value, inner)
                    _walk(stmt.body, inner, functions, statements)
            except _Opaque:
                _opaque_all(stmt, statements)
        elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            try:
                _bind(stmt.targets[0], _literal(stmt.value, env), env)
            except _Opaque:
                for node in ast.walk(stmt.targets[0]):
                    if isinstance(node, ast.Name):
                        env.pop(node.id, None)
        else:
            _opaque_all(stmt, statements)


def _parametrized(fn: ast.FunctionDef) -> list:
    """The environments a test function runs under: one per ``parametrize`` row (their product), else one empty."""
    envs = [{}]
    for decorator in fn.decorator_list:
        if not (isinstance(decorator, ast.Call) and ast.unparse(decorator.func).endswith("parametrize") and len(decorator.args) >= 2):
            continue
        names = _literal(decorator.args[0], {})
        names = [n.strip() for n in names.split(",")] if isinstance(names, str) else list(names)
        rows = _literal(decorator.args[1], {})
        new = []
        for env, row in itertools.product(envs, rows):
            bound = dict(env)
            if len(names) == 1:
                bound[names[0]] = row
            elif isinstance(row, tuple | list) and len(row) == len(names):
                bound.update(zip(names, row, strict=True))
            else:
                raise _Opaque
            new.append(bound)
        envs = new
    return envs


def ground_checks(source: str, functions: dict) -> dict:
    """The assertion statements of one test source, each with its ground instances or opaque."""
    statements: dict = {}
    tree = ast.parse(source)
    base: dict = {}
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            try:
                _bind(stmt.targets[0], _literal(stmt.value, base), base)
            except _Opaque:
                pass
    tests = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test")]
    tests += [m for c in tree.body if isinstance(c, ast.ClassDef) for m in c.body if isinstance(m, ast.FunctionDef) and m.name.startswith("test")]
    for fn in tests:
        try:
            envs = _parametrized(fn)
        except _Opaque:
            _opaque_all(fn, statements)
            continue
        for env in envs:
            _walk(fn.body, {**base, **env}, functions, statements)
    return {"statements": list(statements.values())}


def _unique(found: dict) -> list:
    return list(dict.fromkeys(tuple(i) for s in found["statements"] for i in s["instances"]))


def match(authored_found: dict, mine: list) -> dict:
    """Authored assertion statements all of whose ground instances the reply checks exactly, some of them, or none;
    and the unique authored ground checks matched."""
    have = set(mine)
    out = {"statements": len(authored_found["statements"]), "ground": 0, "full": 0, "part": 0, "opaque": 0, "checks": 0, "checks_matched": 0, "calls_checked": 0}
    for statement in authored_found["statements"]:
        if not statement["instances"]:
            out["opaque"] += 1
            continue
        out["ground"] += 1
        hit = sum(tuple(i) in have for i in statement["instances"])
        out["full"] += hit == len(statement["instances"])
        out["part"] += 0 < hit < len(statement["instances"])
    unique = _unique(authored_found)
    calls = {c for c, _r, _e in mine}
    out["checks"] = len(unique)
    out["checks_matched"] = sum(i in have for i in unique)
    out["calls_checked"] = sum(c in calls for c, _r, _e in unique)
    return out


# ── The parts ───────────────────────────────────────────────────────────────────────────────────────────────────


def _reply_functions(reply: dict | None) -> dict:
    return {f["function"]: f for f in form_functions(reply)} if isinstance(reply, dict) else {}


def _params_of(entry: dict) -> tuple:
    """A reply entry's parameters and where they come from: its template's signature, else its premises' inputs."""
    template = entry.get("ast_template")
    if isinstance(template, dict) and isinstance(template.get("signature"), dict):
        status, args = contract.ast_from_json(template["signature"].get("args"), "arguments")
        if status == "ok":
            return _arg_names(args), "template"
    if isinstance(entry.get("archetype"), dict):
        given = (entry["archetype"].get("params") or {}).get("args")
        if isinstance(given, list):
            return given, "archetype"
    inputs = (entry.get("premises") or {}).get("inputs") if isinstance(entry.get("premises"), dict) else None
    if isinstance(inputs, dict) and inputs:
        return list(inputs), "premises"
    return None, "none"


def names_part(ref: dict, mine: dict) -> dict:
    given = ref["order"]
    out = {"given": given, "written": list(mine), "found": sum(n in mine for n in given), "params": {}}
    for name in given:
        if name not in mine:
            out["params"][name] = {"right": False, "source": "missing"}
            continue
        params, source = _params_of(mine[name])
        out["params"][name] = {"written": params, "authored": ref["functions"][name]["params"], "source": source, "right": params == ref["functions"][name]["params"]}
    out["params_right"] = sum(p["right"] for p in out["params"].values())
    out["params_stated"] = sum(p["source"] not in ("none", "missing") for p in out["params"].values())
    return out


def _edges(entries: dict) -> list:
    return sorted({(name, child) for name, e in entries.items() for child in (e.get("combines") or []) if isinstance(child, str)})


def combines_part(ref: dict, mine: dict) -> dict:
    authored_edges = _edges({n: f["entry"] for n, f in ref["functions"].items()})
    written = _edges(mine)
    return {"authored": authored_edges, "written": written, "right": authored_edges == written}


def _test_source(reply: dict) -> tuple:
    """The reply's intent tests as one module under its own test imports, each function's source that parses; and the
    functions whose source does not."""
    sources, broken = [], []
    for name, entry in _reply_functions(reply).items():
        source = ((entry.get("intent_test") or {}).get("source") or "") if isinstance(entry.get("intent_test"), dict) else ""
        try:
            ast.parse(source)
        except SyntaxError as exc:
            broken.append(f"{name}: {exc}")
            continue
        sources.append(source.strip())
    head = "\n".join(line for line in reply.get("test_imports") or [] if isinstance(line, str))
    return (head + "\n\n\n" if head else "") + "\n\n\n".join(sources) + "\n", broken


def tests_part(item: dict, ref: dict, reply: dict) -> dict:
    functions = {n: f["params"] for n, f in ref["functions"].items()}
    source, broken = _test_source(reply)
    try:
        mine = ground_checks(source, functions)
    except SyntaxError as exc:
        mine = {"statements": [], "error": str(exc)}
    authored_source = "\n\n\n".join(f["node"]["intent_test"]["source"] for f in ref["functions"].values())
    theirs = ground_checks(authored_source, functions)
    checks = _unique(mine)
    ran = against_reference(item, ref["form"]["path"], source, [list(c) for c in checks])
    named = [t for t in ran["tests"] if t.get("test")]
    collection = [t["detail"] for t in ran["tests"] if not t.get("test")]
    return {
        "broken": broken,
        "run": ran["run"],
        "collection": collection,
        "total": len(named),
        "passed": sum(t["passed"] for t in named),
        "failed": [{"test": t["test"], "detail": t["detail"][-300:]} for t in named if not t["passed"]],
        "checks": len(checks),
        "checks_right": sum(v == "right" for v in ran["checks"]),
        "wrong_checks": [{"check": list(c), "verdict": v} for c, v in zip(checks, ran["checks"], strict=False) if v != "right"][:20],
        "statements": len(mine["statements"]),
        "opaque_statements": sum(not s["instances"] for s in mine["statements"]),
        "matched": match(theirs, checks),
    }


def reference_check(item: dict, ref: dict) -> dict:
    """The reference against the authored intent tests and the authored ground checks: all must pass."""
    status, source = contract.render_tests(ref["seated"])
    assert status == "ok", status
    functions = {n: f["params"] for n, f in ref["functions"].items()}
    checks = _unique(ground_checks(source, functions))
    ran = against_reference(item, ref["form"]["path"], source, [list(c) for c in checks])
    named = [t for t in ran["tests"] if t.get("test")]
    return {
        "run": ran["run"],
        "tests": f"{sum(t['passed'] for t in named)}/{len(named)}",
        "failed": [t for t in ran["tests"] if not t["passed"]],
        "checks": f"{sum(v == 'right' for v in ran['checks'])}/{len(checks)}",
        "wrong": [list(c) for c, v in zip(checks, ran["checks"], strict=False) if v != "right"][:10],
    }


def _compiled_in_authored(ref: dict, name: str, given: object) -> tuple:
    """The reply's premises for one function compiled in a copy of the authored contract, under the authored qualname."""
    twin = copy.deepcopy(ref["seated"])
    qualname = ref["functions"][name]["qualname"]
    contract._find(twin, qualname)[0]["premises"] = copy.deepcopy(given)
    return twin, premises.compile_premises(twin, qualname)


def _rules_agree(theirs: dict, mine: dict) -> dict:
    outcomes = tuple(dict.fromkeys([*theirs["results"], *mine["results"], *(r["then"] for r in [*theirs["rules"], *mine["rules"]])]))
    types = {**theirs["types"], theirs["result_key"]: ("enum", outcomes)}
    their_given = [r["premise"] for r in theirs["rules"]]
    my_given = [r["premise"] for r in mine["rules"]]
    mine_from_theirs = [r["id"] for r in mine["rules"] if entail.decide(their_given, premises._implication(r), types).result == entail.ENTAILED]
    theirs_from_mine = [r["id"] for r in theirs["rules"] if entail.decide(my_given, premises._implication(r), types).result == entail.ENTAILED]
    return {
        "authored_entailed": f"{len(theirs_from_mine)}/{len(theirs['rules'])}",
        "written_entailed": f"{len(mine_from_theirs)}/{len(mine['rules'])}",
        "equivalent": len(theirs_from_mine) == len(theirs["rules"]) and len(mine_from_theirs) == len(mine["rules"]),
    }


def _shape(compiled: dict | str) -> str:
    if not isinstance(compiled, dict):
        return "-"
    defining = [r for r in compiled["relations"] if r["defines"] is not None]
    refusing = [r for r in compiled["relations"] if r["refusal"] is not None]
    return f"{len(compiled['rules'])}r/{len(defining)}d/{len(refusing)}x/{len(compiled['relations']) - len(defining) - len(refusing)}p"


def premises_part(ref: dict, mine: dict) -> dict:
    out: dict = {"functions": {}, "authored_tests": None}
    hybrid = copy.deepcopy(ref["seated"])
    checked = {}
    for name in ref["order"]:
        entry = mine.get(name)
        given = entry.get("premises") if isinstance(entry, dict) else None
        theirs = premises.compile_premises(ref["seated"], ref["functions"][name]["qualname"])
        row: dict = {"written": given is not None, "authored_shape": _shape(theirs)}
        if given is not None:
            _twin, compiled = _compiled_in_authored(ref, name, given)
            row["compiled"] = "ok" if isinstance(compiled, dict) else compiled
            row["shape"] = _shape(compiled)
            row["status"] = given.get("status") if isinstance(given, dict) else None
            if isinstance(compiled, dict):
                if theirs["rules"] and compiled["rules"]:
                    row["rules"] = _rules_agree(theirs, compiled)
                qualname = ref["functions"][name]["qualname"]
                contract._find(hybrid, qualname)[0]["premises"] = copy.deepcopy(given)
                if premises._defines_result(compiled):
                    checked[qualname] = compiled
        out["functions"][name] = row
    out["written"] = sum(r["written"] for r in out["functions"].values())
    out["compiled"] = sum(r.get("compiled") == "ok" for r in out["functions"].values())
    if checked:
        owners = {t: q for t, q in premises._owned(hybrid).items() if q in checked}
        found = premises._intent_findings(hybrid, checked, None)
        failing = {f["code"].removeprefix(premises.INTENT_UNSATISFIED) for f in found if f["code"].startswith(premises.INTENT_UNSATISFIED)}
        uncovered = [f for f in found if f["code"] == premises.UNCOVERED]
        out["authored_tests"] = {"total": len(owners), "passed": len(owners) - len(failing) - len(uncovered), "failing": sorted(failing), "silent": len(uncovered),
                                 "details": [f["detail"][:300] for f in found][:8]}
    return out


def gate_part(seated: dict | None) -> dict:
    if not isinstance(seated, dict):
        return {"ran": False, "why": "not seated"}
    verdict = contract.contract_verdict(seated)
    if verdict != "ok":
        return {"ran": False, "why": verdict}
    found = premises.authoring_gate(seated)
    codes: dict = {}
    for f in found:
        key = f["code"].split(":")[0] + ":" + f["code"].split(":")[1] if ":" in f["code"] else f["code"]
        codes[key] = codes.get(key, 0) + 1
    return {"ran": True, "findings": len(found), "codes": codes, "detail": [{"code": f["code"], "function": f["function"], "detail": f["detail"][:240]} for f in found][:20]}


def _template_facts(entry: dict) -> dict:
    template = entry.get("ast_template") if isinstance(entry, dict) else None
    archetype = entry.get("archetype") if isinstance(entry, dict) else None
    if isinstance(archetype, dict):
        kind = f"archetype:{archetype.get('name')}"
    elif isinstance(template, dict):
        kind = "template"
    else:
        kind = "none"
    holes = template.get("holes") if isinstance(template, dict) and isinstance(template.get("holes"), dict) else {}
    choices = template.get("choices") if isinstance(template, dict) and isinstance(template.get("choices"), dict) else {}
    return {"kind": kind, "holes": sorted(str(v) for v in holes.values()), "choices": sorted(choices)}


def template_part(ref: dict, mine: dict, seated: dict | None) -> dict:
    out: dict = {"functions": {}}
    where = {}
    if isinstance(seated, dict) and contract.contract_verdict(seated) == "ok":
        where = {contract._find(seated, q)[0]["function"]: q for q in contract.call_order(seated)}
    for name in ref["order"]:
        theirs = _template_facts(ref["functions"][name]["entry"])
        row = {"authored": theirs}
        if name in mine:
            row["written"] = _template_facts(mine[name])
            if name in where:
                schema = contract.call_schema(seated, where[name])
                row["call_schema"] = "ok" if isinstance(schema, dict) else schema
        out["functions"][name] = row
    out["templated"] = sum(r.get("written", {}).get("kind", "none") != "none" for r in out["functions"].values())
    out["same_holes"] = sum(r.get("written", {}).get("holes") == r["authored"]["holes"] and r.get("written", {}).get("choices") == r["authored"]["choices"] for r in out["functions"].values())
    out["callable"] = sum(r.get("call_schema") == "ok" for r in out["functions"].values())
    return out


def score(item: dict, ref: dict, written: dict) -> dict:
    reply = written["reply"]
    mine = _reply_functions(reply)
    if not isinstance(reply, dict):
        return {"scored": False}
    return {
        "scored": True,
        "names": names_part(ref, mine),
        "combines": combines_part(ref, mine),
        "tests": tests_part(item, ref, reply),
        "premises": premises_part(ref, mine),
        "gate": gate_part(written["seated"]),
        "template": template_part(ref, mine, written["seated"]),
        "domain": {n: {"authored": ref["functions"][n]["entry"].get("domain"), "written": (mine.get(n) or {}).get("domain")} for n in ref["order"]},
        "coverage_lines": {n: {"covers": len(((mine.get(n) or {}).get("intent_test") or {}).get("covers") or []), "never": len(((mine.get(n) or {}).get("intent_test") or {}).get("never") or [])} for n in ref["order"]},
    }


# ── What needs no model ─────────────────────────────────────────────────────────────────────────────────────────

_PREDICTED = {"rules": "decision_table", "refusal+definition": "guard_then_compute", "definition": "one expression hole"}


def _premises_kind(compiled: dict) -> str:
    defining = [r for r in compiled["relations"] if r["defines"] is not None]
    refusing = [r for r in compiled["relations"] if r["refusal"] is not None]
    if compiled["rules"] and not compiled["relations"]:
        return "rules"
    if defining and refusing:
        return "refusal+definition"
    if defining:
        return "definition"
    return "properties" + ("+refusal" if refusing else "")


def _scaffold(entry: dict) -> str:
    """The authored scaffold's shape: an archetype by name; a template's top-level statements read as guard, loop,
    computation; no template."""
    if isinstance(entry.get("archetype"), dict):
        return f"archetype:{entry['archetype'].get('name')}"
    template = entry.get("ast_template")
    if not isinstance(template, dict):
        return "none"
    code = template.get("code")
    statements = code if isinstance(code, list) else [code]
    parts = []
    for stmt in statements:
        kind = stmt.get("_type") if isinstance(stmt, dict) else None
        text = json.dumps(stmt)
        if kind == "If" and '"Raise"' in text:
            parts.append("guard")
        elif kind in ("For", "While"):
            parts.append("loop")
        elif kind == "Return":
            parts.append("return" + ("(hole)" if '"$slot"' in text else ""))
        elif isinstance(stmt, dict) and set(stmt) == {"$slot"}:
            parts.append("hole")
        else:
            parts.append((kind or "?").lower())
    holes = template.get("holes") or {}
    kinds = sorted(set(holes.values())) if isinstance(holes, dict) else []
    return "+".join(parts) + (f" [{','.join(kinds)}]" if kinds else "") + (f" choices:{len(template.get('choices') or {})}" if template.get("choices") else "")


def deterministic(ref: dict) -> dict:
    out: dict = {"functions": {}}
    names = ref["order"]
    for name in names:
        fn = ref["functions"][name]
        theirs = premises.compile_premises(ref["seated"], fn["qualname"])
        inputs = fn["node"]["premises"]["inputs"]
        try:
            reading = brief.reading(fn["entry"]["doc"]["prose"], inputs)
        except ValueError as exc:  # inputs the reader does not take (a list, a tuple): the caller's, not the prose's
            reading = {"outcome": "refused", "refused": [{"why": f"inputs:{exc}"}], "premises": None}
        row: dict = {"reader": reading["outcome"], "refused": [r["why"] for r in reading["refused"]]}
        if reading["outcome"] == "read":
            _twin, compiled = _compiled_in_authored(ref, name, reading["premises"])
            row["compiled"] = "ok" if isinstance(compiled, dict) else compiled
            if isinstance(compiled, dict) and theirs["rules"]:
                row["rules"] = _rules_agree(theirs, compiled)
            elif isinstance(compiled, dict):
                row["rules"] = {"equivalent": None, "note": "the authored premises state relations; the reading gives rules"}
        prose = fn["entry"]["doc"]["prose"]
        row["mentions"] = [other for other in names if other != name and re.search(rf"\b{re.escape(other)}\b", prose)]
        kind = _premises_kind(theirs)
        row["premises_kind"] = kind
        row["predicted_scaffold"] = _PREDICTED.get(kind, "archetype (a finite choice)")
        row["authored_scaffold"] = _scaffold(fn["entry"])
        out["functions"][name] = row
    prose_edges = sorted({(n, m) for n in names for m in out["functions"][n]["mentions"]})
    authored_edges = _edges({n: f["entry"] for n, f in ref["functions"].items()})
    out["combines_from_prose"] = {"edges": prose_edges, "right": prose_edges == authored_edges}
    return out


# ── The table ───────────────────────────────────────────────────────────────────────────────────────────────────


def _row(name: str, written: dict, scored: dict) -> str:
    calls = written.get("calls") or []
    telemetry = next((c.get("telemetry") for c in calls if c.get("telemetry")), {}) or {}
    tok = f"{telemetry.get('prompt_tokens', '-')}/{telemetry.get('output_tokens', '-')} {telemetry.get('done_reason', '')}".strip()
    wall = sum(c.get("seconds", 0) for c in calls)
    if not scored.get("scored"):
        return f"| {name} | {written['code']} | - | - | - | - | - | - | - | - | - | - | - | {tok} | {wall:.0f} |"
    n, c, t, p, g, tp = scored["names"], scored["combines"], scored["tests"], scored["premises"], scored["gate"], scored["template"]
    m = t["matched"]
    rules = [r["rules"] for r in p["functions"].values() if "rules" in r]
    rules_text = ", ".join("⇔" if r["equivalent"] else f"{r['authored_entailed']}|{r['written_entailed']}" for r in rules) or "-"
    at = p["authored_tests"]
    at_text = f"{at['passed']}/{at['total']}" if at else "-"
    gate = (str(g["findings"]) + (": " + ", ".join(f"{k}×{v}" for k, v in g["codes"].items()) if g["codes"] else "")) if g.get("ran") else f"not run ({g['why']})"
    tests = f"{t['passed']}/{t['total']}" + (f" (+{len(t['broken'])} unparsed)" if t["broken"] else "") + ("" if t["run"] == "ran" else f" [{t['run'][:40]}]")
    if t["collection"]:
        tests += " (collection failed: " + (re.findall(r"(\w+Error)", t["collection"][0]) or ["error"])[0] + ")"
    return (
        f"| {name} | {written['code']} | {n['found']}/{len(n['given'])} | {n['params_right']}/{len(n['given'])} ({n['params_stated']} stated) | "
        f"{'right' if c['right'] else 'wrong'} {len(c['written'])}/{len(c['authored'])} | {tests} | {t['checks_right']}/{t['checks']} | "
        f"{m['full']}+{m['part']}p/{m['ground']} ({m['checks_matched']}/{m['checks']}) | {p['written']}w/{p['compiled']}c of {len(n['given'])} | {rules_text} | {at_text} | {gate} | "
        f"{tp['templated']}t/{tp['same_holes']}=/{tp['callable']}cs | {tok} | {wall:.0f} |"
    )


HEADER = (
    "| brief | seat | names | params | combines | tests vs ref | checks right | authored asserts full+part/ground (checks) | premises | rules ⇔ (auth\\|written) | authored tests on its premises | gate findings | template (t/same/call_schema) | prompt/output tok | wall s |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"
)


def _reader_text(row: dict) -> str:
    if row["reader"] != "read":
        return f"refused ({', '.join(sorted(set(row['refused'])))})"
    if row.get("compiled") != "ok":
        return f"read, does not compile ({row.get('compiled')})"
    rules = row.get("rules") or {}
    if rules.get("equivalent") is True:
        return "read ⇔ authored"
    if rules.get("equivalent") is None:
        return "read (rules; the authored premises state relations)"
    return f"read, differs ({rules['authored_entailed']} | {rules['written_entailed']})"


def print_tables(results: list) -> None:
    print("\n" + HEADER)
    for done in results:
        print(_row(done["name"], done["written"], done["score"]))
    print("\n| brief | brief reader (per function) | combines from prose | premises → predicted scaffold | authored scaffold |\n|---|---|---|---|---|")
    for done in results:
        d = done["deterministic"]
        reader = "; ".join(f"{n}: {_reader_text(r)}" for n, r in d["functions"].items())
        predicted = "; ".join(f"{n}: {r['premises_kind']} → {r['predicted_scaffold']}" for n, r in d["functions"].items())
        scaffold = "; ".join(f"{n}: {r['authored_scaffold']}" for n, r in d["functions"].items())
        print(f"| {done['name']} | {reader} | {'right' if d['combines_from_prose']['right'] else 'wrong'} {d['combines_from_prose']['edges']} | {predicted} | {scaffold} |")


# ── Main ────────────────────────────────────────────────────────────────────────────────────────────────────────


def _broken(form: dict) -> dict:
    """The age bands, broken on purpose: a combines naming nothing, and one wrong expected value."""
    twin = copy.deepcopy(form)
    entry = twin["body"][0]
    entry["combines"] = ["band_of"]
    entry["intent_test"]["source"] = entry["intent_test"]["source"].replace("assert age_band(12) == 'child'", "assert age_band(12) == 'teen'", 1)
    return twin


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="no calls: score each authored form as the reply, and one broken form")
    parser.add_argument("--replies", default=None, help="rescore the replies saved in this --out file, no calls")
    parser.add_argument("--only", default=None, help="comma-separated brief names")
    parser.add_argument("--out", required=True, help="write every brief's record here as JSON")
    args = parser.parse_args(argv)
    register_profile()
    categories = detective.wesker_categories(detective.engine())
    if isinstance(categories, str):
        print(f"Wesker's categories could not be read: {categories}")
        return 2
    saved = {}
    if args.replies:
        saved = {r["name"]: r["written"]["raw"] for r in json.loads(Path(args.replies).read_text())["results"]}
    chosen = [b for b in BRIEFS if not args.only or b["name"] in args.only.split(",")]
    plan = [(b, None) for b in chosen]
    if args.dry_run:
        plan += [(b, "broken") for b in chosen if b["name"] == "bands"]
    results: list = []
    log = {"profile": contract.MODELS[PROFILE], "mode": "dry-run" if args.dry_run else ("replies" if args.replies else "live"), "results": results}
    for item, variant in plan:
        ref = authored(item)
        name = item["name"] + (f" ({variant})" if variant else "")
        if args.dry_run:
            form = _broken(ref["form"]) if variant else ref["form"]
            wire = Wire(replay=json.dumps({"contract": form}))
        elif args.replies:
            if item["name"] not in saved or saved[item["name"]] is None:
                print(f"{name}: no saved reply")
                continue
            wire = Wire(replay=saved[item["name"]])
        else:
            wire = Wire()
        print(f"\n== {name}\n{instructions(ref)}", flush=True)
        written = write(ref, wire, categories)
        print(f"   seat: {written['code']}; calls: {json.dumps(written['calls'], default=str)[:400]}", flush=True)
        done = {"name": name, "written": written, "reference": reference_check(item, ref), "deterministic": deterministic(ref)}
        results.append(done)
        Path(args.out).write_text(json.dumps(log, indent=1, default=str, ensure_ascii=False))
        done["score"] = score(item, ref, written)
        Path(args.out).write_text(json.dumps(log, indent=1, default=str, ensure_ascii=False))
        print(f"   reference: tests {done['reference']['tests']}, checks {done['reference']['checks']}", flush=True)
    print_tables(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
