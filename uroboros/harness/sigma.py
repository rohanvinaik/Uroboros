"""uroboros.harness.sigma — σ of the intended program, measured before any code (docs/ARCHITECTURE.md, The build,
item 4).

σ(P, μ) is the teaching dimension: the least number of examples that identify P among its first-order alternatives,
Wesker's mutants. P is the program the premises define (``premises.reference_source``), so σ is measured before the
model writes anything, and with no authored test: a test function that loops over a range is one test and many
examples, so a count of authored tests would measure how their author grouped them (the owner, 2026-11-12).

The regime. The reference is written alone into a scratch project (``tempfile``, deleted after), with no test.
Detective converges it there, contained to that folder (``detective.run``, sandboxed), with the samples supplied as
``--input`` literal calls, so each piece of evidence it writes is one example and no stop for values needs a model:

- ``examples:teaching``: the premises' own derived points, every literal call of the teaching set
  (``teaching.derive``, from confirmed premises);
- ``examples:intent_calls``: where teaching refuses, the literal call sites of the function in its authored intent
  tests, bound to its parameters (``premises.bound``).

The harness follows Detective's own moves there, as the line does (``daemon.drive``) but with no model: it runs a
command Detective names, writes the tests Detective rendered for an ask of its own (``contract.write_asked_test``),
and resumes the converge. One judgement is the premises' own and is made here: a mutant Detective can tell from P only
by the message of the exception both raise (``decisions.pin_case``: ``same_type_mutant_message``) is one the premises
cannot tell from P, since they read a refusal by its class alone. When Detective's own record says such mutants are
all that is left (its line axis complete, nothing unclassified, every killable mutant one of them), the suite is
complete for everything the premises observe, and σ is read there (``converge:<code>:message_only``). The minimal
cover may then hold tests that kill those mutants by their message alone; how much that adds is not measured. When
other killable mutants remain behind them, the measurement ends with Detective's hand-back, as the line's would. Any other move that needs a judgement (values, a hand-back) ends the
measurement. σ is the converged suite's ``minimal_test_count``, on Detective's done or that one stop. σ values of
different regimes are never compared: the rows record the regime, and the route reads only rows of its own
(``budget.route``).

This is not the ``sigma`` a calibration row already carries. That one is Detective's measure of the code the model
wrote, under the suite the line built for it. This one is P's, and the route reads it.

Frozen shapes (change only with the integrator):

measured  ``measure(contract, qualname, eng=None, *, cache=None) -> {"sigma": int | None, "why": str, "digest": str |
          None, "regime": str | None}``. ``digest`` is the function's restatement digest (``premises.digest``), None
          when its premises do not compile. ``regime`` is the sample source above, None when nothing was sampled.
          ``why`` is Detective's ending when it reached done (``converge:settled``), or ``converge:<code>:message_only``
          when only message-only mutants were left (above), or the code that kept σ
          unmeasured: a ``premises.reference_source`` code (``premises:missing`` · ``premises:uncompilable:<why>`` ·
          ``reference:<why>[@<qualname>]``) · ``sigma:no_samples`` (neither source gives a literal call) · the engine's
          state when Detective cannot be run (``detective_unset``) · the move that stopped short of done
          (``converge:<code>:<move>``, ``converge:<ending>``) · ``detective:unparsed`` · ``contract_breach:<code>`` (a
          command Detective named that the harness does not admit) · ``write_refused:syntax`` · ``sigma:steps`` (no
          done within ``STEPS`` commands) · ``converge:no_count`` (done, but no ``minimal_test_count``). A done, or a
          message-only stop, whose cover is a budget-bounded upper bound (``cover_exactness == "bounded"``) carries the
          suffix ``:bounded_cover`` on its ending (``converge:settled:bounded_cover``); the count passes through
          unchanged. ``stand_in`` is ``play``'s, for a run whose Detective is a stand-in.
cache     ``RUN/sigma.json``: ``{<digest>: {"qualname", "sigma", "why", "regime", "basis"}}``. ``basis`` is the sha256
          of what was measured: the regime, the reference module and its samples. A digest whose basis is unchanged is
          not measured again, so a rerun, or a revision with unchanged premises, reads it. The basis also covers the
          functions the reference reads, which the restatement does not. Only a run Detective answered is kept; a
          machine fault (no payload) is measured again next time. Within one process a basis is measured once.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import shlex
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

from uroboros.harness.residual import TwoSignResidual

from . import contract as contracts
from . import decisions, detective, premises, teaching

CACHE = "sigma.json"
TEACHING = "examples:teaching"
INTENT_CALLS = "examples:intent_calls"
STAND_IN = "stand_in"  # a runner stands in for Detective (tests): σ of P is not measured through it
NO_SAMPLES = "sigma:no_samples"
NO_COUNT = "converge:no_count"
STEPS = 8  # Detective commands one measurement follows at most
TIMEOUT_S = 900
# Each measurement Detective answered, by its basis, for this process: the same reference with the same samples is
# measured once however many runs a process plays (a test session plays the same examples many times).
_MEASURED: dict = {}


def cache_path(out_dir: Path) -> Path:
    """Where a play folder's run keeps its σ: ``RUN/sigma.json``, the parent of a ``round_NN`` play folder (as
    ``harvest.plays`` reads a run), else the folder itself."""
    folder = Path(out_dir)
    return (folder.parent if folder.name.startswith("round_") else folder) / CACHE


def _module(contract: dict, source: str) -> str:
    """The reference source, with a stub for each other module-level function, so the imports of the tests Detective
    writes bind. Detective mutates only the measured function, and the reference calls only what it reads."""
    defined = {line.partition("(")[0].removeprefix("def ") for line in source.splitlines() if line.startswith("def ")}
    stubs = []
    for qualname in contracts.call_order(contract):
        name = contracts._find(contract, qualname)[0]["function"]
        if name not in defined:
            defined.add(name)
            stubs.append(f"def {name}(*args, **kwargs):\n    raise NotImplementedError({name!r})\n")
    return "\n\n".join([source, *stubs])


def _tuple(args: list) -> str:
    """Positional arguments, each a literal's source, as the one tuple literal ``--input`` reads."""
    return "(" + ", ".join(args) + ("," if len(args) == 1 else "") + ")"


def _taught(contract: dict, qualname: str, eng: dict | None) -> list | None:
    """Every literal call of the teaching set, once each in its order, as ``--input`` tuples; None where teaching
    refuses (a ``teaching.derive`` code) or leaves no call that ``--input`` can carry (positional arguments only)."""
    taught = teaching.derive(contract, qualname, eng)
    if isinstance(taught, str):
        return None
    calls = [case["call"] for test in taught["tests"] for case in test["cases"]]
    found = [_tuple(call["args"]) for call in calls if not call["kwargs"]]
    return list(dict.fromkeys(found)) or None


def _intent_calls(contract: dict, qualname: str, compiled: dict) -> list:
    """The function's literal call sites in its authored intent tests, bound to its parameters as Python binds them
    (``premises.bound``), as ``--input`` tuples, once each in their order. A call whose arguments are not literals (a
    loop's variable), or that does not bind, is left out; so is everything for a function with keyword-only
    parameters, which ``--input`` cannot carry."""
    node = contracts._find(contract, qualname)[0]
    args = premises.parameters(node)
    signature = compiled["signature"]
    if args is None or signature["keyword"]:
        return []
    try:
        tree = ast.parse(node["intent_test"]["source"])
    except SyntaxError:
        return []
    found = []
    for call in (n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == node["function"]):
        try:
            env = premises.bound(ast.unparse(call), args)
            found.append(_tuple([teaching._render(env[name]) for name in signature["positional"]]))
        except (*premises._UNEVALUABLE, ValueError):
            continue
    return list(dict.fromkeys(found))


def _read(cache: Path | None) -> dict:
    try:
        held = json.loads(cache.read_text()) if cache is not None else {}
    except (OSError, ValueError):
        return {}
    return held if isinstance(held, dict) else {}


def _keep(cache: Path | None, digest: str, entry: dict) -> None:
    """One measurement added to the cache, written whole through a sibling file and a rename."""
    if cache is None:
        return
    held = _read(cache)
    held[digest] = entry
    cache.parent.mkdir(parents=True, exist_ok=True)
    sibling = cache.with_name(cache.name + ".tmp")
    sibling.write_text(json.dumps(held, indent=1, ensure_ascii=False) + "\n")
    os.replace(sibling, cache)


def _message_only(read: dict) -> list:
    """The items of a test plan whose mutant differs from the reference only by the message of the exception both raise
    (``decisions.pin_case``: ``same_type_mutant_message``); ``[]`` unless every other item is pinnable. The premises read
    a refusal by its exception's class (``raised == '<Exc>'``), never its message, so such a mutant is one they cannot
    tell from P: it is outside what σ counts."""
    plan = read.get("plan") if (read.get("step") or {}).get("kind") == "write_test" else None
    items = plan.get("items") if isinstance(plan, dict) else None
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        return []
    cases = [decisions.pin_case(item.get("original"), item.get("mutant")) for item in items]
    if not set(cases) <= {"pinnable", "same_type_mutant_message"}:
        return []
    return [item for item, case in zip(items, cases, strict=True) if case == "same_type_mutant_message"]


def _only_these_left(payload: dict, read: dict, aside: list) -> bool:
    """Whether Detective's own record says the message-only mutants are all that is left: its line axis complete,
    nothing unclassified, and every killable mutant it names (``state["killable"]``) one of them. A plan shows only
    the next step, never by itself everything that remains."""
    killable = (read.get("state") or {}).get("killable")
    ids = {item.get("mutant_id") for item in aside}
    return payload.get("line_complete") is True and not payload.get("unclassified") and isinstance(killable, list) and set(killable) <= ids


def _count(payload: dict, why: str) -> tuple:
    """The count and its ending. A cover that is a budget-bounded upper bound (``cover_exactness == "bounded"``) names
    the ending with the suffix ``:bounded_cover``; the count passes through unchanged either way."""
    count = payload.get("minimal_test_count")
    if not (isinstance(count, int) and not isinstance(count, bool)):
        return (None, NO_COUNT, True)
    if payload.get("cover_exactness") == "bounded":
        why = f"{why}:bounded_cover"
    return (count, why, True)


def _followed(contract: dict, target: str, root: str, tokens: list, eng: dict, has_params: bool) -> tuple:
    """Detective's moves from one converge, followed with no model: ``(sigma, why, answered)``, ``answered`` whether
    Detective printed a payload at the last command. Each command is admitted as the line admits it
    (``decisions.daemon_argv``, then the two-sign policy) and run contained to ``root``. A test plan's message-only
    items are set aside (``_message_only``): its other tests are written, and when Detective's record leaves nothing
    else (``_only_these_left``) σ is read."""
    stage, answered = "run", False
    for _step in range(STEPS):
        argv = decisions.daemon_argv(shlex.join(["detective", *tokens]), target, contract["path"], root)
        if isinstance(argv, str):
            return None, f"contract_breach:{argv}", answered
        argv = decisions.two_sign_argv(argv)
        res = detective.run(argv, Path(root), eng, TIMEOUT_S)
        payload = res.get("payload")
        answered = isinstance(payload, dict)
        read = decisions.payload_decision(argv[0], payload, (res.get("ledger") or {}).get("refusal"))
        if isinstance(read, str):
            return None, read, answered
        aside = _message_only(read)
        if aside and len(aside) == len(read["plan"]["items"]) and _only_these_left(payload, read, aside):
            return _count(payload, f"converge:{read['code']}:message_only")
        if aside and len(aside) < len(read["plan"]["items"]):
            read["plan"]["items"] = [item for item in read["plan"]["items"] if item not in aside]
        move = decisions.detective_move(read, stage, has_params, [])
        kind = move.get("move")
        if kind == "done":
            return _count(payload, move["code"])
        if kind == "write_tests":
            refused = contracts.write_asked_test(contract, move["tests"], Path(root))
            if refused:
                return None, refused, True
            tokens, stage = move["then"], move["stage"]
        elif kind == "run":
            tokens, stage = move["argv"], move["stage"]
        elif kind == "resume":
            tokens, stage = ["converge", target], "run"
        else:
            return None, move.get("code") or f"converge:{read.get('code')}:{kind}", True
    return None, "sigma:steps", answered


def _converged(contract: dict, qualname: str, module: str, inputs: list, eng: dict, has_params: bool) -> tuple:
    """The reference converged by Detective in a scratch project with no test, the samples supplied as ``--input``:
    ``(sigma, why, answered)``."""
    path = PurePosixPath(contract["path"])
    target = f"{path}::{contracts._find(contract, qualname)[0]['function']}"
    with TemporaryDirectory(prefix="uroboros-sigma-") as scratch:
        root = os.path.realpath(scratch)
        (Path(root) / path).parent.mkdir(parents=True, exist_ok=True)
        (Path(root) / path).write_text(module)
        (Path(root) / "tests").mkdir(exist_ok=True)
        (Path(root) / "pytest.ini").write_text("[pytest]\npythonpath = .\n")
        tokens = ["converge", target, *(token for literal in inputs for token in ("--input", literal))]
        return _followed(contract, target, root, tokens, eng, has_params)


def measure(contract: dict, qualname: str, eng: dict | None = None, *, cache: Path | None = None) -> dict:
    """σ of the function's reference, the program its premises define: ``{"sigma", "why", "digest", "regime"}`` (the
    module docstring's ``measured``), read from ``cache`` (``RUN/sigma.json``) when the same reference was measured on
    the same samples under the same digest, else measured through Detective (once per basis in a process) and kept
    there."""
    compiled = premises.compile_premises(contract, qualname)
    if isinstance(compiled, str):
        return {"sigma": None, "why": compiled, "digest": None, "regime": None}
    digest = premises.digest(compiled)
    code, source = premises.reference_source(contract, qualname)
    if code != "ok":
        return {"sigma": None, "why": code, "digest": digest, "regime": None}
    inputs = _taught(contract, qualname, eng)
    regime = TEACHING if inputs else INTENT_CALLS
    inputs = inputs or _intent_calls(contract, qualname, compiled)
    if not inputs:
        return {"sigma": None, "why": NO_SAMPLES, "digest": digest, "regime": None}
    module = _module(contract, source)
    basis = hashlib.sha256(json.dumps([regime, module, inputs]).encode("utf-8")).hexdigest()
    held = _read(cache).get(digest)
    if isinstance(held, dict) and held.get("basis") == basis and "sigma" in held and isinstance(held.get("why"), str):
        return {"sigma": held["sigma"], "why": held["why"], "digest": digest, "regime": regime}
    if basis not in _MEASURED:
        eng = eng or detective.engine()
        if eng.get("state") != "ok":
            return {"sigma": None, "why": str(eng.get("state")), "digest": digest, "regime": regime}
        has_params = bool(compiled["signature"]["positional"] or compiled["signature"]["keyword"])
        count, why, answered = _converged(contract, qualname, module, inputs, eng, has_params)
        if not answered:
            return {"sigma": None, "why": why, "digest": digest, "regime": regime}
        _MEASURED[basis] = (count, why)
    count, why = _MEASURED[basis]
    _keep(cache, digest, {"qualname": qualname, "sigma": count, "why": why, "regime": regime, "basis": basis})
    return {"sigma": count, "why": why, "digest": digest, "regime": regime}


@dataclass(frozen=True)
class SigmaReading:
    """The σ̂ reading of one two-sign converge, returned by ``reading`` (docs/BUILD.md §A2). ``sigma_hat`` is the exact
    minimum-cover size when ``cover_standing == "full_matrix"`` AND ``cover_exactness == "exact"``; None otherwise, with
    ``why`` naming the reason (``bounded_cover`` / ``no_count`` / ``unparsed`` / ``partial_cover:<standing>``).
    ``unproven`` is the candidate-equivalent count, kept beside it."""

    sigma_hat: int | None
    unproven: int
    why: str


def _sigma_gate(cover_standing: str | None, has_count: bool, cover_exactness: str | None) -> str:
    """The gate code of a converge's cover, read by ``reading``. ``full_matrix`` when the cover standing is
    ``full_matrix``, a count is present and the cover is confirmed ``exact``; ``bounded_cover`` when it is
    ``full_matrix`` with a count and any other ``cover_exactness`` (``bounded``, or absent or ``""``: not confirmed
    exact); ``no_count`` when it is ``full_matrix`` and no count is present; ``unparsed`` when the cover standing is
    None or empty; ``partial_cover`` for any other standing."""
    if cover_standing == "full_matrix":
        if not has_count:
            return "no_count"
        return "full_matrix" if cover_exactness == "exact" else "bounded_cover"
    if cover_standing is None or cover_standing == "":
        return "unparsed"
    return "partial_cover"


def reading(payload: dict, residual: TwoSignResidual) -> SigmaReading:
    """The σ̂ reading of one two-sign converge (docs/BUILD.md §A2): the exact minimum-cover size, gated on the cover
    standing and its exactness, with the UNPROVEN candidate count reported beside it and never folded into it (ARCHITECTURE §2).

    Frozen interface (change only with the integrator):

    @dataclass(frozen=True) class SigmaReading: sigma_hat: int | None; unproven: int; why: str
    def reading(payload: dict, residual: TwoSignResidual) -> SigmaReading

    ``payload`` is the converge's ``--json`` record; ``residual`` is its A1 residual. An unparsed residual reads as
    ``SigmaReading(None, 0, "unparsed")``. Otherwise ``sigma_hat`` is ``minimal_test_count`` only where ``_sigma_gate``
    gives ``full_matrix`` (an int, not a bool, on a cover with ``cover_exactness == "exact"``), else None; ``unproven``
    counts the residual's candidate_equivalent survivors; ``why`` is the gate's code (``bounded_cover`` for a
    full-matrix cover not confirmed exact), and ``partial_cover:<cover_standing>`` for a partial cover. There is no range
    field, and sigma_hat is never added to unproven.
    """
    if residual.standing == "unparsed":
        return SigmaReading(None, 0, "unparsed")
    cover_standing = payload.get("cover_standing")
    raw = payload.get("minimal_test_count")
    has_count = isinstance(raw, int) and not isinstance(raw, bool)
    code = _sigma_gate(cover_standing, has_count, payload.get("cover_exactness"))
    sigma_hat = raw if code == "full_matrix" else None
    unproven = sum(1 for s in residual.survivors if s.verdict_class == "candidate_equivalent")
    why = f"partial_cover:{cover_standing}" if code == "partial_cover" else code
    return SigmaReading(sigma_hat, unproven, why)
