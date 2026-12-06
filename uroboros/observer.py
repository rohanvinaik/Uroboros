"""The runtime observer (docs/SEMANTIC_COMPUTER.md, The source table, "Runtime observer"; docs/BUILD_SPEC.md, L5).

The observer reports what one source did on one history: passed, contradicted, unreached, prerequisite_failed or
unavailable. It cannot establish intent, nor which rival a contradiction matches (the controller does that, from the
planner's predictions). Its codes are the rows of codes.py under the source "observer".

Frozen interface (L5, part 2, unit 1):
    Test(id, obligation, probe): frozen dataclass. obligation is the obligations.Obligation (an expression probe) or the
        obligations.HistoryObligation (a history probe) whose claim the test checks. probe is the separators.Probe
        grounded on the candidate's inputs.
    Event(event, channel, value, literal): frozen dataclass. event is "call" for an expression test, else the history
        event name. channel is "return", "raise" or "timeout". value is the returned value (when literal), the repr of
        the returned value (when not literal), the exception class name (raise), or None (timeout). literal is True when
        value is the exact returned value: its repr round-trips through ast.literal_eval and every part of it is a
        plain sort (values.SORTS). A raise or timeout is never literal.
    Observation(test_id, obligation_id, code, events, detail, memory_capped, violated): frozen dataclass. code is one of
        codes.codes_of("observer"). events is () when no call ran (an import failure, a constructor failure, or a runner
        failure). memory_capped is "limit_set" when the child's address-space soft limit was set (setrlimit
        accepted; enforcement is NOT verified: on macOS RLIMIT_AS is accepted but not enforced, observed 2026-12-05,
        an 8 GB allocation still succeeds), "refused" when the platform refused the limit, and "unknown" when the child
        reported nothing (absence is never read as a state). No state here says a cap is enforced.
        violated (lead's decision, 2026-12-05): for a history test, the indices into the history's expectations, in order, of
        those whose check was contradicted or undetermined; () for an expression test, for a test with no verdict on
        an expectation (prerequisite, timeout, unavailable), and for a forbidden history realized (every expectation held).
    observe(source, module, tests, brief, *, timeout) -> tuple[Observation, ...]: one Observation per test, in order.
        ValueError for a test whose obligation's sign is open or permitted: no test checks those (the lead's decision).

Sandbox (the lead's design for L5). The source is written as <module>.py into a fresh temporary directory, with the
runner (RUNNER_NAME). Each test runs in its own child, `python -I runner plan`, with the directory as its working
directory and first on sys.path, stdin closed and the limits of _limits. The whole child is limited to timeout times
(the number of calls + 2) seconds: one per call, one for import and startup, one as margin (the lead's decision). Its CPU
time is limited to that total, and its address space to min(1 GiB, the hard limit), where the platform accepts it.
Values cross the process boundary exactly. A plan's inputs are repr text, evaluated in the child under a fixed namespace:
the builtins module, nan, inf, and the module under test as __uro_module__. Each return is sent as tagged JSON (every
values.SORTS value, floats by repr, nan and inf included) and read back to its exact value; a value outside the sorts is
sent as opaque text and is not literal. Each call runs under its own interval timer
(signal.setitimer, a float of seconds: the per-call timeout); a call that exceeds it records channel "timeout" and the
run stops.

Judgement. An expression test takes the claim of its obligation, as
separators.claim derives it: required is or(not applicability, body); forbidden is or(not applicability, not body). Open
and permitted obligations are refused (see observe). The claim is evaluated with evaluate.evaluate over the probe's
inputs plus the return role bound to the returned value, when that value is literal. True is passed; False, Undefined
(with its reason in the detail) and a raise or timeout are contradicted. An import failure, or a constructor (method
targets) that raises or does not return, is prerequisite_failed.

A history test is judged by its expectations. The calls are rendered with the probe's inputs substituted, and run in
order. After a raise at an event with a raise expectation, the run continues; after any other raise, or a timeout, it
stops. An expectation whose event was not reached is unreached. A raise expectation holds when that event raised the
named class. A return expectation holds when the event returned a literal value that values.same to the expected value.
An assert expectation is evaluated over the inputs and the literal results of the events up to its own. Precedence:
prerequisite_failed (the first call raised without a raise expectation, or the import failed), then contradicted, then
unreached, then passed. A timeout at any event is contradicted, whatever the sign (my reading: a hang is not evidence that
a forbidden history is realized). A forbidden history (the lead's decision, from INTENT_LANGUAGE.md): its body is the
conjunction of the expectations, and the obligation forbids it. Contradicted when every expectation holds; passed when at
least one is violated; prerequisite_failed and unreached as for required.

Any failure of the runner itself (no JSON line from the child, a child that did not start, or the whole-child time limit
reached before any output) is unavailable, with the last line of the child's stderr in the detail.

Standard library only.
"""

import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from typing import Any

from uroboros import histories, obligations, operators, proposal_expr, separators, terms, values
from uroboros.brief import Brief, Callable, roles_for
from uroboros.evaluate import Undefined, evaluate

SOURCE = "observer"
PASSED = "passed"
CONTRADICTED = "contradicted"
UNREACHED = "unreached"
PREREQUISITE_FAILED = "prerequisite_failed"
UNAVAILABLE = "unavailable"
UNKNOWN_MEMORY = "unknown"  # the memory state when the child reported nothing: absence is never read as a state
UNDETERMINED = "undetermined"  # an internal check verdict: a check that cannot be decided, never a violation

RUNNER_NAME = "uroboros_runner.py"
MODULE_REF = "__uro_module__"


@dataclass(frozen=True)
class Test:
    id: str
    obligation: obligations.Obligation | obligations.HistoryObligation
    probe: separators.Probe


def _meaning(obligation: obligations.Obligation | obligations.HistoryObligation) -> str:
    """What the obligation claims: the claim of an expression obligation, the sign and history of a history obligation."""
    if isinstance(obligation, obligations.HistoryObligation):
        return repr((obligation.sign, obligation.history))
    return repr(separators.claim(obligation))


def test_id(obligation: obligations.Obligation | obligations.HistoryObligation, probe: separators.Probe) -> str:
    """The one derivation of a test's id (lead's decision, 2026-12-05): the obligation id, then "@" and the first 12 hex
    characters of the sha256 of the obligation's claim and the probe's identity. A test's identity includes its meaning (lead's
    decision), so a reading replaced under the same id is a new test. Every producer of a Test uses it, so a Test and its
    Observation can be matched to a rival's probe."""
    identity = repr((_meaning(obligation), separators.probe_key(probe)))
    return f"{obligation.id}@" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:12]


@dataclass(frozen=True)
class Event:
    event: str
    channel: str
    value: object
    literal: bool


@dataclass(frozen=True)
class Observation:
    test_id: str
    obligation_id: str
    code: str
    events: tuple[Event, ...]
    detail: str
    memory_capped: str
    violated: tuple[int, ...]


@dataclass(frozen=True)
class _Run:
    import_error: str | None
    import_timed_out: bool
    prerequisite_error: str | None
    events: tuple[Event, ...]
    memory_capped: str


class _RunnerFault(Exception):
    """The runner itself failed; the observation is unavailable, with this detail."""


def observe(source: str, module: str, tests: tuple[Test, ...], brief: Brief, *, timeout: float) -> tuple[Observation, ...]:
    for test in tests:
        if test.obligation.sign not in ("required", "forbidden"):
            raise ValueError(f"no test checks an obligation with the sign {test.obligation.sign!r}; open and permitted are not tests")
    return tuple(_observe_in_fresh_directory(source, module, test, brief, timeout) for test in tests)


def _observe_in_fresh_directory(source: str, module: str, test: Test, brief: Brief, timeout: float) -> Observation:
    """Each test runs in its own temporary directory, so one test's file writes are never seen by the next (the lead's
    decision)."""
    with tempfile.TemporaryDirectory() as directory:
        _write_files(directory, module, source)
        return _observe_one(directory, module, test, brief, timeout)


def _write_files(directory: str, module: str, source: str) -> None:
    _write(os.path.join(directory, f"{module}.py"), source)
    _write(os.path.join(directory, RUNNER_NAME), RUNNER)


def _write(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _observe_one(directory: str, module: str, test: Test, brief: Brief, timeout: float) -> Observation:
    obligation_id = test.obligation.id
    try:
        if test.probe.kind == "expression":
            return _expression_test(directory, module, test, brief, timeout)
        if test.probe.kind == "history":
            return _history_test(directory, module, test, timeout)
    except _RunnerFault as fault:
        return Observation(test.id, obligation_id, UNAVAILABLE, (), str(fault), UNKNOWN_MEMORY, ())
    raise ValueError(f"no observer for probe kind {test.probe.kind!r}")


# Expression tests.

def _expression_test(directory: str, module: str, test: Test, brief: Brief, timeout: float) -> Observation:
    if not isinstance(test.obligation, obligations.Obligation):
        raise ValueError("an expression probe needs an expression obligation")
    target = _callable(brief, test.probe.unit)
    if target.kind == "class":
        raise ValueError("a class is not an expression target; a constructor has no claim")
    returns = _return_role(brief, target)
    kinds = {param.name: param.kind for param in target.params}
    plan = {
        "directory": directory,
        "module": module,
        "kind": "expression",
        "timeout": timeout,
        "target": list(target.path[1:]),
        "positional": [repr(value) for role, value in test.probe.assignment if kinds[role] != "keyword_only"],
        "keywords": {role: repr(value) for role, value in test.probe.assignment if kinds[role] == "keyword_only"},
    }
    run = _execute(directory, plan, timeout)
    obligation = test.obligation
    code, detail = _judge_expression(run, separators.claim(obligation), obligation.sign, returns, test.probe.assignment)
    return Observation(test.id, obligation.id, code, run.events, detail, run.memory_capped, ())


def _callable(brief: Brief, path: tuple[str, ...]) -> Callable:
    for candidate in brief.declarations.callables:
        if candidate.path == path:
            return candidate
    raise ValueError(f"the probe's unit is not a declared callable: {path}")


def _return_role(brief: Brief, target: Callable) -> str | None:
    params = {param.name for param in target.params}
    returns = [role for role in roles_for(brief.declarations, target.path) if role not in params]
    return returns[0] if returns else None


def _judge_expression(run: _Run, claim: terms.Term, sign: str, returns: str | None, assignment) -> tuple[str, str]:
    prerequisite = _prerequisite(run)
    if prerequisite is not None:
        return prerequisite
    if not run.events:
        raise _RunnerFault("the child reported no event for the call")
    event = run.events[0]
    if event.channel == "timeout":
        return CONTRADICTED, "the call timed out"
    if event.channel == "raise":
        return _judge_raise(claim, sign, event.value, assignment, returns)
    env = dict(assignment)
    if event.literal and returns is not None:
        env[returns] = event.value
    verdict = evaluate(claim, env)
    if verdict is True:
        return PASSED, "the claim holds at this input"
    if isinstance(verdict, Undefined):
        return CONTRADICTED, f"undetermined: {verdict.reason}"
    if _names_raise(claim):
        return CONTRADICTED, f"the call returned {event.value!r}"
    return CONTRADICTED, "the claim is false at this input"


def _names_raise(claim: terms.Term) -> bool:
    """Whether a claim holds a raise literal: a return that contradicts it names the value returned (S16)."""
    return any(isinstance(sub, terms.Lit) and isinstance(sub.value, values.Raised)
               for _path, sub in operators.term_sites(claim))


def _judge_raise(claim: terms.Term, sign: str, exception: object, assignment, returns: str | None) -> tuple[str, str]:
    """A raise is an outcome (S16): the claim is judged with the result role bound to the raise of that class. True
    passes (a forbidden body the call does not realize passes too, since the claim is then True); Undefined for the
    raise itself, which a value claim is, says nothing of a raise and passes; every other verdict contradicts, and
    the detail names the raise."""
    env = dict(assignment)
    if returns is not None:
        env[returns] = values.Raised(str(exception))
    verdict = evaluate(claim, env)
    if verdict is True:
        if sign == "forbidden":
            return PASSED, f"the call raised {exception}; the forbidden body is not realized"
        return PASSED, f"the claim holds with the call raising {exception}"
    if isinstance(verdict, Undefined) and verdict.reason == "raised":
        return PASSED, f"the claim says nothing of a raise (the call raised {exception})"
    return CONTRADICTED, f"the call raised {exception}"


def _prerequisite(run: _Run) -> tuple[str, str] | None:
    if run.import_timed_out:
        return PREREQUISITE_FAILED, "the module did not import in time"
    if run.import_error is not None:
        return PREREQUISITE_FAILED, f"the module did not import: {run.import_error}"
    if run.prerequisite_error is not None:
        return PREREQUISITE_FAILED, f"the callable could not be prepared: {run.prerequisite_error}"
    return None


# History tests.

def _history_test(directory: str, module: str, test: Test, timeout: float) -> Observation:
    obligation = test.obligation
    if not isinstance(obligation, obligations.HistoryObligation):
        raise ValueError("a history probe needs a history obligation")
    plan = {
        "directory": directory,
        "module": module,
        "kind": "history",
        "timeout": timeout,
        "steps": _steps(obligation, test.probe.assignment),
    }
    run = _execute(directory, plan, timeout)
    code, detail, violated = _judge_history(obligation, run, test.probe.assignment)
    return Observation(test.id, obligation.id, code, run.events, detail, run.memory_capped, violated)


def _steps(obligation: obligations.HistoryObligation, assignment) -> list[dict]:
    mapping = {role: terms.Lit(value) for role, value in assignment}
    raising = {expect.event for expect in obligation.history.expects if expect.kind == "raise"}
    return [
        {
            "event": call.event,
            "call": _call_text(call, mapping),
            "result": call.result,
            "raises": call.event in raising,
        }
        for call in obligation.history.calls
    ]


def _call_text(call: histories.Call, mapping: dict) -> str:
    owner = call.receiver if call.receiver is not None else MODULE_REF
    args = [_render(arg, mapping) for arg in call.args]
    args += [f"{name}={_render(value, mapping)}" for name, value in call.kwargs]
    return f"{owner}.{call.name}({', '.join(args)})"


def _render(term: terms.Term, mapping: dict) -> str:
    if terms.at_events(term):
        raise ValueError("an argument reads a state at an event: no Python form for the observer")
    return proposal_expr.render_term(terms.substitute(term, mapping))


def _judge_history(obligation: obligations.HistoryObligation, run: _Run, assignment) -> tuple[str, str, tuple[int, ...]]:
    prerequisite = _prerequisite(run)
    if prerequisite is not None:
        return prerequisite + ((),)
    if not run.events:
        raise _RunnerFault("the child reported no event for the history")
    expected_raises = {expect.event for expect in obligation.history.expects if expect.kind == "raise"}
    first = run.events[0]
    if first.channel == "raise" and first.event not in expected_raises:
        return PREREQUISITE_FAILED, f"the first call ({first.event}) raised {first.value}", ()
    timeouts = [f"the call at {event.event} timed out" for event in run.events if event.channel == "timeout"]
    if timeouts:
        return CONTRADICTED, "; ".join(timeouts), ()
    by_event = {event.event: event for event in run.events}
    checks = [_check(expect, obligation.history, run.events, by_event, assignment) for expect in obligation.history.expects]
    violated = tuple(index for index, (verdict, _detail) in enumerate(checks) if verdict in (CONTRADICTED, UNDETERMINED))
    combine = _combine_forbidden if obligation.sign == "forbidden" else _combine
    code, detail = combine(checks)
    return code, detail, violated


def _check(expect, history: histories.History, events, by_event: dict, assignment) -> tuple[str, str]:
    event = by_event.get(expect.event)
    if event is None:
        return UNREACHED, f"{expect.event} was not reached"
    if expect.kind == "raise":
        return _check_raise(expect, event)
    env = _env_at(history, events, expect.event, assignment)
    if expect.kind == "return":
        return _check_return(expect, event, env)
    return _check_assert(expect, event, env)


def _check_raise(expect: histories.Expect, event: Event) -> tuple[str, str]:
    if event.channel == "raise" and event.value == expect.exception:
        return PASSED, f"{expect.event} raised {expect.exception}"
    return CONTRADICTED, f"expected {expect.exception} at {expect.event}; the event was a {event.channel} ({event.value!r})"


def _check_return(expect: histories.Expect, event: Event, env: dict) -> tuple[str, str]:
    if event.channel != "return":
        return CONTRADICTED, f"expected a value at {expect.event}; the event was a {event.channel}"
    if not event.literal:
        return UNDETERMINED, f"undetermined: {expect.event} returned a value that is not a literal: {event.value}"
    expected = evaluate(expect.term, env)
    if isinstance(expected, Undefined):
        return UNDETERMINED, f"undetermined: the expected value at {expect.event} is undefined: {expected.reason}"
    if values.same(event.value, expected):
        return PASSED, f"{expect.event} returned the expected value"
    return CONTRADICTED, f"{expect.event} returned {event.value!r}, expected {expected!r}"


def _check_assert(expect: histories.Expect, event: Event, env: dict) -> tuple[str, str]:
    verdict = evaluate(expect.term, env)
    if verdict is True:
        return PASSED, f"the assertion at {expect.event} holds"
    if isinstance(verdict, Undefined):
        return UNDETERMINED, f"undetermined: the assertion at {expect.event} is undefined: {verdict.reason}"
    return CONTRADICTED, f"the assertion at {expect.event} is false"


def _env_at(history: histories.History, events, event_name: str, assignment) -> dict:
    """The inputs, and the literal results of the returns up to and including the named event."""
    role_of = {event: role for role, event in histories.bound_at(history).items()}
    env = dict(assignment)
    for event in events:
        if event.channel == "return" and event.literal and event.event in role_of:
            env[role_of[event.event]] = event.value
        if event.event == event_name:
            break
    return env


def _combine(checks: list[tuple[str, str]]) -> tuple[str, str]:
    """A required history (the lead's decision): any violated expectation contradicts; else any undetermined one
    contradicts, with the detail "undetermined: ..."; else an unreached one is unreached; else passed."""
    violated = [detail for verdict, detail in checks if verdict == CONTRADICTED]
    if violated:
        return CONTRADICTED, "; ".join(violated)
    undetermined = [detail for verdict, detail in checks if verdict == UNDETERMINED]
    if undetermined:
        return CONTRADICTED, "; ".join(undetermined)
    unreached = [detail for verdict, detail in checks if verdict == UNREACHED]
    if unreached:
        return UNREACHED, "; ".join(unreached)
    return PASSED, "every expectation held"


def _combine_forbidden(checks: list[tuple[str, str]]) -> tuple[str, str]:
    """A forbidden history (the lead's decision): its body is the conjunction of the expectations, and the obligation
    forbids it. Any violated expectation is a definite failure of the body, so the forbidden history is not realized:
    passed. Else any undetermined one contradicts, with the detail "undetermined: ...". Else an unreached one is
    unreached. Else every expectation holds, and the forbidden history is realized: contradicted."""
    violated = [detail for verdict, detail in checks if verdict == CONTRADICTED]
    if violated:
        return PASSED, "the forbidden history is not realized: " + "; ".join(violated)
    undetermined = [detail for verdict, detail in checks if verdict == UNDETERMINED]
    if undetermined:
        return CONTRADICTED, "; ".join(undetermined)
    unreached = [detail for verdict, detail in checks if verdict == UNREACHED]
    if unreached:
        return UNREACHED, "; ".join(unreached)
    return CONTRADICTED, "every expectation of the forbidden history holds"


# The child process.

MEMORY_CAP = 1 << 30


def _execute(directory: str, plan: dict, timeout: float) -> _Run:
    calls = len(plan["steps"]) if plan["kind"] == "history" else 1
    limit = timeout * (calls + 2)
    report = _child_report(directory, plan, limit)
    events = tuple(_event(record) for record in report.get("events", []))
    return _Run(report.get("import_error"), report.get("import_timed_out") is True, report.get("prerequisite_error"),
                events, report.get("memory_capped", UNKNOWN_MEMORY))


def _child_report(directory: str, plan: dict, limit: float) -> dict:
    runner = os.path.join(directory, RUNNER_NAME)
    try:
        done = subprocess.run(
            [sys.executable, "-I", runner, json.dumps(plan)],
            cwd=directory,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=limit,
            preexec_fn=lambda: _limits(limit),
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise _RunnerFault(f"the child did not finish within {limit} s") from None
    except (OSError, subprocess.SubprocessError) as exc:
        raise _RunnerFault(f"the child did not start: {exc}") from None
    last = _last_line(done.stderr)
    lines = done.stdout.strip().splitlines()
    if not lines:
        raise _RunnerFault(last or "the child printed no report")
    try:
        report = json.loads(lines[-1])
    except ValueError:
        raise _RunnerFault(last or "the child's report is not JSON") from None
    if not isinstance(report, dict):
        raise _RunnerFault(last or "the child's report is not an object")
    return report


def _limits(limit: float) -> None:
    """CPU time for the whole child; an address-space soft limit of min(MEMORY_CAP, hard), where the platform accepts
    it. Where it refuses, the child's report says "refused" (memory_capped). Where it accepts, the report says
    "limit_set": acceptance is not enforcement (on macOS, observed 2026-12-05, RLIMIT_AS is accepted and an 8 GB
    allocation still succeeds)."""
    import resource

    seconds = math.ceil(limit) + 1
    resource.setrlimit(resource.RLIMIT_CPU, (seconds, seconds))
    try:
        _soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        cap = MEMORY_CAP if hard == resource.RLIM_INFINITY else min(MEMORY_CAP, hard)
        resource.setrlimit(resource.RLIMIT_AS, (cap, hard))
    except (ValueError, OSError):
        pass


def _last_line(text: str) -> str:
    lines = text.strip().splitlines()
    return lines[-1] if lines else ""


def _event(record: dict) -> Event:
    name, channel, value = record["event"], record["channel"], record["value"]
    if channel != "return":
        return Event(name, channel, value, False)
    if record["literal"]:
        return Event(name, channel, _decode(value), True)
    return Event(name, channel, value["opaque"], False)


def _decode(node: Any) -> object:
    """The exact value of a tagged node from the child (see _encode in RUNNER). _RunnerFault for a malformed node."""
    try:
        tag = node["t"]
        if tag == "none":
            return None
        if tag in ("bool", "int", "str"):
            return node["v"]
        if tag == "float":
            return float(node["v"])
        if tag == "dict":
            return {_decode(pair[0]): _decode(pair[1]) for pair in node["v"]}
        if tag not in ("list", "tuple", "set", "frozenset"):
            raise _RunnerFault(f"the child sent an unknown tag: {tag}")
        items = [_decode(item) for item in node["v"]]
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        raise _RunnerFault(f"the child sent a value that does not decode: {exc}") from None
    return {"list": list, "tuple": tuple, "set": set, "frozenset": frozenset}[tag](items)


RUNNER = r'''
"""The observer's child: runs one test's calls and prints one JSON report line (uroboros/observer.py)."""

import ast
import builtins
import importlib
import json
import math
import os
import resource
import signal
import sys
from functools import partial


class _Timeout(BaseException):
    pass


class _Opaque(Exception):
    pass


def _encode(value):
    """A values.SORTS value as tagged JSON: exact types, floats by repr (nan, inf and -inf included). Anything else
    raises _Opaque."""
    kind = type(value)
    if value is None:
        return {"t": "none"}
    if kind is bool:
        return {"t": "bool", "v": value}
    if kind is int:
        return {"t": "int", "v": value}
    if kind is float:
        return {"t": "float", "v": repr(value)}
    if kind is str:
        return {"t": "str", "v": value}
    if kind in (list, tuple, set, frozenset):
        tags = {list: "list", tuple: "tuple", set: "set", frozenset: "frozenset"}
        return {"t": tags[kind], "v": [_encode(item) for item in value]}
    if kind is dict:
        return {"t": "dict", "v": [[_encode(key), _encode(item)] for key, item in value.items()]}
    raise _Opaque()


def _alarm(signum, frame):
    raise _Timeout()


def _guarded(timeout, action):
    """(channel, payload): ("return", value), ("raise", class name) or ("timeout", None)."""
    signal.signal(signal.SIGALRM, _alarm)
    signal.setitimer(signal.ITIMER_REAL, timeout)
    try:
        return "return", action()
    except _Timeout:
        return "timeout", None
    except BaseException as exc:
        return "raise", type(exc).__name__
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def _record(name, outcome):
    channel, payload = outcome
    if channel != "return":
        return {"event": name, "channel": channel, "value": payload, "literal": False}
    try:
        return {"event": name, "channel": "return", "value": _encode(payload), "literal": True}
    except _Opaque:
        pass
    try:
        text = repr(payload)
    except Exception as exc:
        text = "<repr failed: %s>" % type(exc).__name__
    return {"event": name, "channel": "return", "value": {"opaque": text}, "literal": False}


def _namespace(module):
    return {"__builtins__": builtins, "__uro_module__": module, "nan": math.nan, "inf": math.inf}


def _expression(plan, module):
    scope = _namespace(module)
    args = [eval(text, scope) for text in plan["positional"]]
    kwargs = {name: eval(text, scope) for name, text in plan["keywords"].items()}
    target = plan["target"]
    try:
        owner = getattr(module, target[0])
    except AttributeError as exc:
        return [], "AttributeError: %s" % exc
    if len(target) == 2:
        built = _guarded(plan["timeout"], owner)
        if built[0] != "return":
            return [], "constructor %s: %s" % (built[0], built[1] or "no value")
        try:
            callee = getattr(built[1], target[1])
        except AttributeError as exc:
            return [], "AttributeError: %s" % exc
    else:
        callee = owner
    return [_record("call", _guarded(plan["timeout"], lambda: callee(*args, **kwargs)))], None


def _history(plan, module):
    scope = _namespace(module)
    events = []
    for step in plan["steps"]:
        outcome = _guarded(plan["timeout"], partial(eval, step["call"], scope))
        events.append(_record(step["event"], outcome))
        channel = outcome[0]
        if channel == "return" and step["result"] is not None:
            scope[step["result"]] = outcome[1]
        if channel == "timeout" or (channel == "raise" and not step["raises"]):
            break
    return events


def _main():
    plan = json.loads(sys.argv[1])
    sys.path.insert(0, plan["directory"])
    real_stdout = sys.stdout
    sys.stdout = open(os.devnull, "w")
    report = {"import_error": None, "import_timed_out": False, "prerequisite_error": None, "events": []}
    soft, _hard = resource.getrlimit(resource.RLIMIT_AS)
    report["memory_capped"] = "limit_set" if 0 < soft <= 1 << 30 else "refused"
    signal.signal(signal.SIGALRM, _alarm)
    signal.setitimer(signal.ITIMER_REAL, plan["timeout"])
    try:
        module = importlib.import_module(plan["module"])
    except _Timeout:
        report["import_timed_out"] = True
    except BaseException as exc:
        report["import_error"] = "%s: %s" % (type(exc).__name__, exc)
    else:
        signal.setitimer(signal.ITIMER_REAL, 0)
        if plan["kind"] == "expression":
            report["events"], report["prerequisite_error"] = _expression(plan, module)
        else:
            report["events"] = _history(plan, module)
    signal.setitimer(signal.ITIMER_REAL, 0)
    real_stdout.write(json.dumps(report) + "\n")
    real_stdout.flush()


_main()
'''
