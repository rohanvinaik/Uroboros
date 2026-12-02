"""uroboros.harness.line — the coding line's driver: one unit played until every function is done, escalated, or
waiting on the teacher.

Uroboros repeats the local AST fill and Detective verification where a typed hand-back warrants another pass.
``run_line`` consumes the checked results of its play, receiver and repair operations. Where the ending itself decides
the remedy (``route_handback``), the line follows it without asking a model: a contradiction the junction found, a
repeated fill, or model code that recursed without bound is reissued; a question for the teacher, a hole beyond the
model's reach or a spent reply budget without inquiry goes up. With inquiry enabled, reply-budget exhaustion may
investigate a whole-body proposal without judging the incomplete representation wrong. The receiver decides only where the evidence is ambiguous. Code faults
reissue the affected function under the same contract, never while a function it calls is still handed back; when that
callee goes up, its dependents go up with it (``blocked_by:``). Contract faults return to the contract author. Machine
faults have a replay route. Abstention, repeated evidence and the configured bound preserve the remaining question.

Before any write call, a function whose premises are not confirmed independently of their author (missing,
unconfirmed, unattested, confirmed in the author's own call, or uncompilable) goes up to the contract author, and no model is called for the unit (``premises_unready``). When the final state
leaves a question for the teacher, the line writes ``questions.json`` and stops before admission. ``line.json`` carries
each function's completeness map, and ``do_this`` names the next command and who runs it. The terminal record is the
input to optional Git admission. See ``docs/ARCHITECTURE.md``.

Stage 17 interface freeze: ``execute_line(..., learning_memory_file=None,
learning_budget=0)`` validates a restored learning ledger before output creation.
The line owns one mutable ledger shared by all play calls, retains independently
resolved junction, reissue and inquiry observations, and writes learning-memory.json.
The budget (0..8) governs new finite-family questions; retained constraints always
apply. Only ``learning:contradicts`` routes directly to code repair. Unknown
observations never certify or reject code. Exact checks remain beside repair evidence.
Inquiry receives the current ledger. Fresh invocation-local inquiry rejections are
remembered with source provenance and exact witnesses before final source selection;
saved inquiry learning fields never supply authority. A surviving proposal still
passes the ordinary final learning check and admission. No inquiry budget is added.

Round entry: before each play the line saves ``round_NN/entry.json`` (``round_entry``): the contract it will play,
the grant, the action that led here, the open hand-backs, the learning ledger and the repair records it starts with.
It is the only record of the entering state apart from the round's own after-state, and claims nothing about what any
model request contained.

Stage 23r: ``audit`` / ``converge`` measurement refusals belong to Detective.
Their exact ending and decision remain in the hand-back; they preserve the filled
candidate and stop before the receiver or code-repair ceiling. Missing or mismatched
measurement records remain named instrument residuals, never evidence of wrong code.
Command-bearing instrument remedies are already followed by the daemon; a terminal
measurement stop supplies no authorization to rewrite code or raise an allowance.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path, PurePosixPath

from .decisions import (
    BLOCKED_BY,
    DECISIONS,
    DECOMPOSE,
    INTENT_CANNOT_TELL,
    INTENT_CONTRADICTS,
    INTENT_NOT_ENTAILED,
    INTENT_SPEC_CONFLICT,
    INTENT_UNCHECKED,
    INTENT_UNREAD,
    PREMISES_MISSING,
    PREMISES_UNCONFIRMED,
    REPEATED,
    REPLY_BUDGET,
)

# ── Deterministic routing (docs/ARCHITECTURE.md, The build, item 3) ─────────────────────────────────────────────────
#
# Each ending the line can type names exactly one remedy (Communicating Determinism: two states whose remedies differ
# never share a sign), so it is routed without a model. A decision ("code_wrong": a reissue; "machine_wrong": the unit
# replayed once) goes through the rules a receiver's decision goes through (decisions.receiver_next: unchanged
# evidence, the ceiling and the one replay still stop it), and it is a round; "escalate:<why>" goes up at once and
# takes no round.

ROUTES = {
    INTENT_CONTRADICTS: "code_wrong",  # the confirmed premises decide another value: reissued with the witness
    REPEATED: "code_wrong",  # a fill identical to a rejected one, refused before Detective: asked again, as a round
    INTENT_NOT_ENTAILED: "escalate:question",  # the intent does not decide the record: the teacher's to answer
    INTENT_CANNOT_TELL: f"escalate:{INTENT_CANNOT_TELL}",  # a relation could not be evaluated at the record
    INTENT_UNREAD: f"escalate:{INTENT_UNREAD}",  # a pin the harness cannot read: the harness's to repair
    INTENT_UNCHECKED: "machine_wrong",  # the deciders' evaluation left no verdict: replayed once, then up as "intent_unchecked"
    INTENT_SPEC_CONFLICT: f"escalate:{INTENT_SPEC_CONFLICT}",  # two confirmed premises disagree at a witness: the author's
    PREMISES_MISSING: f"escalate:{PREMISES_MISSING}",  # nothing can decide the function's witnesses: the author's
    PREMISES_UNCONFIRMED: f"escalate:{PREMISES_UNCONFIRMED}",  # premises the teacher has not confirmed decide nothing
    REPLY_BUDGET: f"escalate:{REPLY_BUDGET}",  # truncated after its one larger retry
    DECOMPOSE: f"escalate:{DECOMPOSE}",  # a form the model has measurably never completed
}
# A fill that names what is not in its hole's scope (``contract.fill``: ``bad_reply:scope:<name>``, item 9), refused
# before Detective: only the model wrote that name, so it is reissued as code_wrong.
SCOPE_REFUSED = "bad_reply:scope:"
# A fill whose hole result is not of the kind the template declares (``bad_reply:result_type:<hole>``, item 9: a
# condition hole that computes a sum), refused before Detective for the same reason.
RESULT_REFUSED = "bad_reply:result_type:"
# Observer failures only the model's code can cause: it recursed without bound while Detective observed it. Any other
# observer failure may be the machine's, and the receiver reads it.
MODEL_OBSERVER_FAULTS = ("RecursionError",)
_OBSERVER_FAILED = re.compile(r"observer_failed:([A-Za-z_][A-Za-z0-9_]*)")
# Escalations the contract writer receives: the contract is wrong or cannot be asked, a question for the teacher, a
# hole to split, or premises that are missing, unconfirmed or in conflict with each other.
_WRITER_WHYS = ("contract_wrong", "context_over_capacity", "question", DECOMPOSE, INTENT_SPEC_CONFLICT, PREMISES_MISSING, PREMISES_UNCONFIRMED)
_PREMISES = "premises:"  # every premises state but "known" (premises.state) is the contract writer's


def observer_fault(decision: object) -> str:
    """The exception a Detective record of a failed observation names (pure): for ``{"verdict": "INVALID_MEASUREMENT",
    "reason": "observer_failed", "detail": "observer_failed:RecursionError (subscription=11)"}``, ``"RecursionError"``
    (measured 2026-11-12: model code that calls itself forever reaches the line as ending ``audit:no_decision`` with this
    record as its decision); ``""`` for any other record."""
    if not isinstance(decision, dict) or decision.get("verdict") != "INVALID_MEASUREMENT" or decision.get("reason") != "observer_failed":
        return ""
    detail = decision.get("detail")
    found = _OBSERVER_FAILED.match(detail) if isinstance(detail, str) else None
    return found.group(1) if found else ""


def measurement_route(ending: object, decision: object) -> str:
    """Keep a named measurement refusal with its instrument (pure).

    A matching audit/converge stop retains its exact ending. An ending without a
    record is ``unavailable_record``; inconsistent or malformed evidence is
    ``invalid_record``. Either signal suffices to prevent a code judgment, including
    when the other signal is absent. Unknown nonmeasurement evidence returns ``""``.
    The caller preserves the complete hand-back alongside this routing code.
    """
    parts = ending.split(":") if isinstance(ending, str) else []
    named_ending = len(parts) >= 2 and parts[0] in ("audit", "converge") and parts[1] == "repair_measurement"
    named_decision = isinstance(decision, dict) and decision.get("code") == "repair_measurement"
    if not named_ending and not named_decision:
        return ""
    prefix = "escalate:measurement:"
    if named_ending and decision is None:
        return f"{prefix}unavailable_record:{ending}"
    if named_decision and isinstance(ending, str):
        verb, route, step = decision.get("verb"), decision.get("route"), decision.get("step")
        if (verb in ("audit", "converge") and isinstance(route, str) and route
                and ending == f"{verb}:repair_measurement:{route}"
                and isinstance(step, dict) and {"kind", "argv", "then", "remedy"} <= step.keys()
                and step["kind"] == "stop" and step["argv"] is None
                and isinstance(step["remedy"], str) and step["remedy"]
                and (step["then"] is None or (isinstance(step["then"], list) and step["then"]
                     and all(isinstance(part, str) and part for part in step["then"])))):
            return prefix + ending
    return prefix + "invalid_record:" + str(ending)


def route_handback(ending: object, decision: object) -> str:
    """The step a hand-back's own ending decides, without a model (pure). ``ending`` is the hand-back's ending,
    ``decision`` Detective's last record for its function (the hand-back's ``decision``).

    Returns, in this order: a named measurement residual (``measurement_route``), preserving the candidate before
    any code-repair ceiling; ``ROUTES[ending]`` (``code_wrong``: ``intent:contradicts``, ``bad_reply:repeated``;
    ``machine_wrong``: ``intent:unchecked``; ``escalate:question``: ``intent:not_entailed``; ``escalate:<the
    ending>``: ``intent:cannot_tell``, ``intent:unread``, ``intent:spec_conflict``, ``premises:missing``,
    ``premises:unconfirmed``, ``reply_budget``, ``decompose``) · ``code_wrong`` for a fill refused for naming what its
    hole's scope does not hold (``SCOPE_REFUSED``) or not of its hole's declared result kind (``RESULT_REFUSED``) ·
    ``code_wrong`` for an observer failure in the model's code
    (``observer_fault`` names one of ``MODEL_OBSERVER_FAULTS``) · ``""``: the evidence is ambiguous, and the receiver
    decides."""
    measurement = measurement_route(ending, decision)
    if measurement:
        return measurement
    if ending == "learning:contradicts":
        return "code_wrong"
    if ending == "learning:unavailable":
        return "machine_wrong"
    if isinstance(ending, str) and ending in ROUTES:
        return ROUTES[ending]
    if isinstance(ending, str) and ending.startswith((SCOPE_REFUSED, RESULT_REFUSED)):
        return "code_wrong"
    if observer_fault(decision) in MODEL_OBSERVER_FAULTS:
        return "code_wrong"
    return ""


def ceiling_why(template: object) -> str:
    """Why a function at its round ceiling goes up (pure): ``decompose`` when its template opens a statement or a body
    hole (the composition gap: split it, do not drill it), ``ceiling`` otherwise (expression holes, finite choices, no
    template)."""
    holes = template.get("holes") if isinstance(template, dict) else None
    kinds = set(holes.values()) if isinstance(holes, dict) else set()
    return DECOMPOSE if kinds & {"stmt", "body"} else "ceiling"


def blocked_by(function: str, escalated: tuple, callees: dict) -> str:
    """The escalated function another waits on (pure): the first of its callees (``callees[function]``, by qualname)
    that is among ``escalated``; ``""`` when none is."""
    return next((callee for callee in callees.get(function, ()) if callee in escalated), "")


def derived_names(node: object) -> list:
    """The derived intent tests one function's contract node holds, by the names they render under
    (``contract._derived_tests``: ``test_<function>_derived_<i>``; pure); ``[]`` for none or a malformed list."""
    from . import contract
    from .admission import intent_names

    tests = node.get("intent_test") if isinstance(node, dict) else None
    derived = tests.get("derived") if isinstance(tests, dict) else None
    if not derived or not contract._derived_ok(derived) or not isinstance(node.get("function"), str):
        return []
    return intent_names(contract._derived_tests(node))


def test_names(node: object) -> list:
    """The intent tests one function owns, by name (pure): its authored tests (its ``intent_test.source``), then its
    derived ones (``derived_names``)."""
    from .admission import intent_names

    tests = node.get("intent_test") if isinstance(node, dict) else None
    return intent_names(tests.get("source") if isinstance(tests, dict) else None) + derived_names(node)


def test_id(raw: object) -> str:
    """A Detective test id as ``<path>::<name>`` (pure): a ``legacy:`` prefix and a parameter suffix read through."""
    path, _, name = str(raw).removeprefix("legacy:").partition("::")
    return f"{path}::{name.partition('[')[0]}"


def waiting_on(reported: dict, owned: dict) -> dict:
    """Who each handed-back function waits on (pure). ``reported``: each function's failing and errored tests;
    ``owned``: each function's own intent tests, authored and derived (both as ``<path>::<name>``). Detective audits a
    function over the whole test file, so a function can report only tests another one owns. Such a function is not at
    fault: it waits on those owners (``{function: [owners, sorted]}``). A function that reports none, or one test no
    other handed-back function owns, waits on no one and is absent."""
    found = {}
    for name, tests in reported.items():
        owners = {other: held & tests for other, held in owned.items() if other != name}
        if tests and tests <= set().union(*owners.values(), set()):
            found[name] = sorted(other for other, held in owners.items() if held)
    return found


def repair_order(records: list, order: list, deferred: set) -> list:
    """The order the line repairs a play's hand-backs in (pure): each function after the functions it calls (``order``,
    the contract's call order, bottom-up; the unit ``""`` and any name it does not hold first), so a function is never
    reissued against a callee still handed back. The exception is a hand-back in ``deferred``, one that reports only
    tests another handed-back function owns (``waiting_on``). It goes last: the owner of the test is repaired first and
    Detective remeasures."""
    position = {name: i for i, name in enumerate(order)}
    return sorted(records, key=lambda row: (row["function"] in deferred, position.get(row["function"], -1)))


def escalation_receivers(why: str, handed_to: object, writer: list, earlier: dict) -> list:
    """Who receives an escalation (pure): Detective for a measurement residual; ``writer`` (the contract writer) for a contract fault, a request the window
    cannot hold, a question, a hole to split, or premises missing, unconfirmed, uncompilable or in conflict
    (``_WRITER_WHYS``, and every ``premises:`` why); the founder for a second machine fault; for
    ``blocked_by:<callee>``, whoever receives that callee's escalation (``earlier``, by function); else the receivers
    its hand-back was routed to (``handed_to``), the founder when it names none."""
    if why.startswith("measurement:"):
        return ["Detective"]
    if why in _WRITER_WHYS or why.startswith(_PREMISES):
        return list(writer)
    if why == "second_machine_fault":
        return ["founder"]
    if why.startswith(BLOCKED_BY):
        return list(earlier.get(why[len(BLOCKED_BY) :], ["founder"]))
    return list(handed_to) if isinstance(handed_to, list) and handed_to else ["founder"]


# ── The driver ───────────────────────────────────────────────────────────────────────────────────────────────────────


def run_line(contract, mode, ceiling, play, receive, next_step, revise, reissue, replay, *, route=None, callees=None, ceiling_why=None, waits_on=None):
    """Drive one unit through the line until every function is done or escalated.

    contract: the contract's path (a str). mode: "local" or "escalate". ceiling: an int >= 1 (not a bool).
    The callables, all supplied by the caller:
      play(contract, excluded) and replay(played, excluded) each return a RESULT:
          {"played": str (the play's folder), "contract": str (the filled contract it played), "done": bool (the play's
           own record says every function it played is done), "handbacks": [{"function": str, "ending": str,
           "evidence": str}]}
        excluded is a tuple of the functions escalated so far, in the order they were escalated (() before any).
      receive(handback) -> one of DECISIONS
      next_step(decision, current, history, unit_replays, ceiling) -> "revise" | "reissue" | "replay" |
          "escalate:<why>" | anything else. current is {"ending", "evidence"} of the hand-back; history is that
          function's own earlier rounds, oldest first, each {"decision", "ending", "evidence"}; unit_replays is how
          many replays this run has made so far.
      revise(filled_contract, handback) and reissue(filled_contract, function) each return a new contract path, or a
          str starting "refused:". filled_contract is ALWAYS the latest RESULT's "contract".
    And, optional:
      route(handback) -> "" (the receiver decides) | a decision of DECISIONS the ending makes itself |
          "investigate" | "escalate:<why>". Default: always "". ``investigate`` uses the ordinary function ceiling,
          records ``representation_incomplete`` / ``ending`` / ``reissue``, and calls reissue without receive or next_step.
      callees: {function: [the functions it calls, by qualname]}. Default: none.
      ceiling_why(function) -> the why a function at its ceiling escalates with. Default: "ceiling".
      waits_on(handback) -> the functions whose failure this hand-back only reports (``waiting_on``): it is not at
          fault while one of them has an open hand-back. Default: none.

    The loop:
      1. result = play(contract, <the escalated functions so far>).
      2. Check the RESULT. When it is not a dict of exactly that shape, escalate the unit (function "") with why
         "invalid_play", and stop. When "done" is True but hand-backs remain, or "done" is False and none remain,
         escalate the unit with why "inconsistent_play", and stop.
      3. The open hand-backs are those whose function is not escalated, in order.
         - A function with an escalated callee is escalated, even if the current play stopped before measuring
           the caller. An open hand-back also follows an escalated test owner. Both name
           "blocked_by:<the first such callee, else the first such owner>" and take no round; repeat for dependents.
         - None open: stop.
         - mode "escalate": escalate the function of every open hand-back that waits on no open one, in order, why
           "mode"; the rest follow their owners as "blocked_by:<owner>" (any left after that, "mode"); stop.
      4. mode "local": h is the first open hand-back that waits on no open hand-back (the first open one when every
         one does). A hand-back that waits is never received, routed, reissued or escalated on its own account: the
         next play remeasures it once its owner is repaired, and it goes up behind its owner. The order is the
         caller's repair priority: the line's play puts each function after the functions it calls
         (``repair_order``), so a function is not reissued while a callee is still handed back.
         - r = route(h). "escalate:<why>": escalate the function, why <why>, with no round; go to 3. Anything other
           than "", "investigate" or a decision of DECISIONS: escalate it, why "invalid_route"; go to 3.
         - When h's function already has `ceiling` recorded rounds, escalate it, why ceiling_why(function); go to 3.
         - "investigate": record decision "representation_incomplete", by "ending", step "reissue", and use the
           existing reissue branch below without receiving a judgment or calling next_step.
         - decision = r when r is a decision, else receive(h). A decision not in DECISIONS escalates the function,
           why "invalid_decision"; go to 3.
         - step = next_step(decision, {"ending": h["ending"], "evidence": h["evidence"]}, that function's earlier
           rounds, unit_replays, ceiling). Record the round {"function", "ending", "evidence", "decision", "step",
           "by"}, "by" being "ending" when r made the decision and "receiver" when receive did. Then:
           - "revise": new = revise(result["contract"], h). "reissue": new = reissue(result["contract"],
             h["function"]). A str not starting "refused:" becomes the contract, and the loop goes to 1. A
             "refused:..." str escalates the function, why that str. Anything that is not a str escalates it, why
             "invalid_repair". After either, go to 3.
           - "replay": unit_replays += 1; result = replay(result["played"], <the escalated functions so far>); go to 2.
           - "escalate:<why>": escalate the function, why <why> (ceiling_why(function) for "ceiling"); go to 3.
           - anything else: escalate the function, why "invalid_step"; go to 3.
    A function is escalated at most once. Once it is escalated, its hand-backs are no longer open, and every later play
    and replay receives it in excluded.

    Returns {"outcome": "done" when nothing was escalated, else "escalated",
             "contract": the path last passed to play,
             "rounds": [every recorded round, in order],
             "escalated": [{"function", "why"}, in the order escalated]}.
    Returns "invalid", before calling anything, when contract is not a str, mode is neither "local" nor "escalate",
    or ceiling is not an int >= 1.
    """
    if not isinstance(contract, str):
        return "invalid"
    if not isinstance(mode, str) or mode not in ("local", "escalate"):
        return "invalid"
    if isinstance(ceiling, bool) or not isinstance(ceiling, int) or ceiling < 1:
        return "invalid"
    route = route or (lambda handback: "")
    callees = callees or {}
    ceiling_why = ceiling_why or (lambda function: "ceiling")
    waits_on = waits_on or (lambda handback: ())

    rounds = []
    escalated = []
    unit_replays = 0
    played_contract = contract

    def excluded():
        return tuple(entry["function"] for entry in escalated)

    def escalate(function, why):
        if function not in excluded():  # a function is escalated at most once
            escalated.append({"function": function, "why": why})

    def judge(result):
        """Step 2 as a named code: "ok", "invalid_play" or "inconsistent_play"."""
        if not isinstance(result, dict) or set(result) != {"played", "contract", "done", "handbacks"}:
            return "invalid_play"
        if not isinstance(result["played"], str) or not isinstance(result["contract"], str):
            return "invalid_play"
        if not isinstance(result["done"], bool) or not isinstance(result["handbacks"], list):
            return "invalid_play"
        for handback in result["handbacks"]:
            if not isinstance(handback, dict) or set(handback) != {"function", "ending", "evidence"}:
                return "invalid_play"
            if not all(isinstance(value, str) for value in handback.values()):
                return "invalid_play"
        if result["done"] and result["handbacks"]:
            return "inconsistent_play"
        if not result["done"] and not result["handbacks"]:
            return "inconsistent_play"
        return "ok"

    def open_handbacks():
        """Step 3's open hand-backs, after every blocked function has gone up behind its callee or its owner."""
        while True:
            gone = excluded()
            found = [handback for handback in result["handbacks"] if handback["function"] not in gone]
            # A fill can stop the play before Detective gets to any of its callers.
            candidates = dict.fromkeys([*(h["function"] for h in found), *(name for name in callees if name not in gone)])
            blocked = {name: callee for name in candidates if (callee := blocked_by(name, gone, callees))}
            for handback in found:
                name = handback["function"]
                if name not in blocked and (owner := next((o for o in waits_on(handback) if o in gone), "")):
                    blocked[name] = owner
            if not blocked:
                return found
            for function, callee in blocked.items():
                escalate(function, BLOCKED_BY + callee)

    result = play(played_contract, excluded())  # 1
    while True:
        verdict = judge(result)  # 2
        if verdict != "ok":
            escalate("", verdict)
            break

        found = open_handbacks()  # 3
        if not found:
            break
        pending = {handback["function"] for handback in found}
        free = [handback for handback in found if not pending.intersection(waits_on(handback))]
        if mode == "escalate":
            for handback in free:
                escalate(handback["function"], "mode")
            for handback in open_handbacks():  # a waiting one has followed its owner; none should be left
                escalate(handback["function"], "mode")
            break

        h = (free or found)[0]  # 4, mode "local"
        function = h["function"]
        routed = route(h)
        if isinstance(routed, str) and routed.startswith("escalate:"):
            escalate(function, routed[len("escalate:") :])
            continue
        investigating = routed == "investigate"
        if routed and not investigating and routed not in DECISIONS:
            escalate(function, "invalid_route")
            continue
        earlier = [r for r in rounds if r["function"] == function]
        if len(earlier) >= ceiling:
            escalate(function, ceiling_why(function))
            continue
        if investigating:
            decision, by, step = "representation_incomplete", "ending", "reissue"
        else:
            decision, by = (routed, "ending") if routed else (receive(h), "receiver")
            if decision not in DECISIONS:
                escalate(function, "invalid_decision")
                continue
            history = [{"decision": r["decision"], "ending": r["ending"], "evidence": r["evidence"]} for r in earlier]
            step = next_step(decision, {"ending": h["ending"], "evidence": h["evidence"]}, history, unit_replays, ceiling)
        rounds.append({"function": function, "ending": h["ending"], "evidence": h["evidence"], "decision": decision, "step": step, "by": by})

        if step == "revise" or step == "reissue":
            new = revise(result["contract"], h) if step == "revise" else reissue(result["contract"], function)
            if not isinstance(new, str):
                escalate(function, "invalid_repair")
            elif new == f"refused:{INTENT_SPEC_CONFLICT}":
                escalate(function, INTENT_SPEC_CONFLICT)
            elif new.startswith("refused:"):
                escalate(function, new)
            else:
                played_contract = new
                result = play(played_contract, excluded())  # the loop goes to 1
        elif step == "replay":
            unit_replays += 1
            result = replay(result["played"], excluded())  # go to 2
        elif isinstance(step, str) and step.startswith("escalate:"):
            why = step[len("escalate:") :]
            escalate(function, ceiling_why(function) if why == "ceiling" else why)
        else:
            escalate(function, "invalid_step")

    return {
        "outcome": "escalated" if escalated else "done",
        "contract": played_contract,
        "rounds": rounds,
        "escalated": escalated,
    }


# ── What a reissue carries ───────────────────────────────────────────────────────────────────────────────────────────


def witness(handback: dict) -> dict:
    """What a contradiction's reissue shows the code writer (pure): the witness call, the value it observed, the value
    the judge read the intent as deciding, and the clause it cited (the junction's record and judged entry)."""
    found = handback.get("evidence") if isinstance(handback.get("evidence"), dict) else {}
    record = found.get("record") if isinstance(found.get("record"), dict) else {}
    judged = found.get("judged") if isinstance(found.get("judged"), dict) else {}
    return {"call": record.get("call"), "observed": record.get("observed"), "expected": judged.get("expected"),
            "clause": judged.get("clause"), **({"by": judged["by"]} if "by" in judged else {}),
            **({"result_type": record["result_type"]} if "result_type" in record else {}),
            **({"grounds": judged["grounds"]} if "grounds" in judged else {})}


# ── The repair as a prompt (docs/ARCHITECTURE.md, the third stage, item 15a) ──────────────────────────────────────────
#
# A reissue shows the code writer its repair record (arm A, ``record``, the default): whole, as JSON in the request.
# Opted into, the record stays exactly as it is and the code writer is shown only a prompt rendered from it, in one of
# three forms (``repair_prompt``):
#   - ``plain`` (B0, the control): exactly the record's information, in words;
#   - ``prompt`` (B, the channel): the rejection's reason made actionable, from the cell's scope table and from a rerun
#     of only the failing intent tests in the sandbox (``rerun_failures``);
#   - ``prohibition`` (C): the imperative and the prohibition alone.
# None of them names an ending code or Detective's decision record, or tells the code writer to run tests it cannot run.

REPAIR_RENDERS = ("record", "plain", "prompt", "prohibition", "compact")
_CELL_WORDS = {"expr": "expression", "stmt": "statement", "body": "body"}
_RESULT_WORDS = {"condition": "a condition (True or False)", "int": "an int", "str": "a str"}
_FAILURES_FILE = "failures.json"
# Records each failing test of a rerun, from pytest's own report: the test's failing line (its frame's ``>`` line), the
# arguments of the call it made into the module (the next frame's), and the exception's message.
_FAILURE_RECORDER = '''
import json
import math
import pytest
from pathlib import Path

_REPORTS = []
_PLAN = Path("public-calls.json")
_OWNERS = json.loads(_PLAN.read_text()) if _PLAN.is_file() else {}
_OUTCOMES = {}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    name = _OWNERS.get(item.nodeid)
    if name is None:
        yield
        return
    scope = item.obj.__globals__
    original = scope.get(name)
    if not callable(original):
        yield
        return

    def observe(*args, **kwargs):
        try:
            value = original(*args, **kwargs)
        except Exception as error:
            _OUTCOMES.setdefault(item.nodeid, []).append({"kind": "raises", "type": type(error).__name__})
            raise
        kind = type(value)
        scalar = (kind in (bool, type(None)) or kind is int and value.bit_length() <= 4096
                  or kind is str and len(value) <= 4096 or kind is float and math.isfinite(value))
        if scalar:
            row = {"kind": "returns", "type": kind.__name__, "value": value}
        else:
            row = {"kind": "unsupported_value", "type": kind.__name__}
        _OUTCOMES.setdefault(item.nodeid, []).append(row)
        return value

    scope[name] = observe
    try:
        yield
    finally:
        scope[name] = original

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    if item.nodeid in _OWNERS and call.excinfo is not None:
        outcome.get_result().uroboros_exception = call.excinfo.typename


def pytest_runtest_logreport(report):
    extra = {"public_outcomes": _OUTCOMES.get(report.nodeid, [])} if report.when == "call" and report.nodeid in _OWNERS else {}
    if not report.failed:
        _REPORTS.append({"test": report.nodeid, "phase": report.when, "status": report.outcome, **extra})
        return
    crash = getattr(report.longrepr, "reprcrash", None)
    traceback = getattr(report.longrepr, "reprtraceback", None)
    entries = list(getattr(traceback, "reprentries", None) or [])
    line = next((row[1:].strip() for entry in entries[:1] for row in getattr(entry, "lines", None) or [] if row.startswith(">")), "")
    args = [[str(a), str(v)] for entry in entries[1:2] for a, v in getattr(getattr(entry, "reprfuncargs", None), "args", None) or []]
    message = getattr(crash, "message", None) or str(report.longrepr)
    if report.nodeid in _OWNERS:
        extra["exception"] = getattr(report, "uroboros_exception", None)
    _REPORTS.append({"test": report.nodeid, "phase": report.when, "status": "failed", "line": line, "args": args,
                     "message": message[:600], **extra})


def pytest_collectreport(report):
    if report.failed:
        _REPORTS.append({"test": report.nodeid, "phase": "collect", "status": "failed", "message": str(report.longrepr)[:600]})


def pytest_sessionfinish(session, exitstatus):
    with open("failures.json", "w", encoding="utf-8") as fh:
        json.dump({"exit": int(exitstatus), "reports": _REPORTS}, fh)
'''


def _did(observed: object) -> str:
    """What a witness call did, in words (pure): ``returned <repr>`` or ``raised <Name>``; ``""`` for neither."""
    if isinstance(observed, dict) and isinstance(observed.get("returns"), str):
        return f"returned {observed['returns']}"
    if isinstance(observed, dict) and isinstance(observed.get("raises"), str):
        return f"raised {observed['raises']}"
    return ""


def _decided(expected: object) -> str:
    """What the premises decide at a witness, in words (pure; the junction's ``expected``): ``it should return <v>`` ·
    ``it should raise <Name>`` · ``it should not return <v>`` · ``it should not raise <Name>``; ``""`` for none."""
    if not isinstance(expected, str) or not expected:
        return ""
    negated, value = expected.startswith("!="), expected.removeprefix("!=")
    verb, value = ("raise", value.removeprefix("raises:")) if value.startswith("raises:") else ("return", value)
    return f"it should {'not ' if negated else ''}{verb} {value}"


def _cell_source(value: object, kind: str) -> str:
    """One cell of a reply as Python source (pure): a hole's subtree read as its kind (``contract._AST_HOLE_KINDS``),
    or a whole function's ``code`` as statements (``kind`` ``"code"``); compact JSON when it does not read as Python."""
    import ast
    import json

    tree = _cell_tree(value, kind)
    if tree is None:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    tree = ast.Module(body=tree, type_ignores=[]) if isinstance(tree, list) else tree
    try:
        return ast.unparse(ast.fix_missing_locations(tree))
    except (AttributeError, TypeError, ValueError):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _cell_tree(value: object, kind: str) -> object:
    """One cell of a reply as a syntax tree (or a list of statements), or ``None`` when it does not read as its kind."""
    from . import contract

    category, quantifier = ("stmt", "*") if kind == "code" else contract._AST_HOLE_KINDS.get(kind, ("", ""))[:2]
    status, tree = contract.ast_from_json(value, category, quantifier) if category else ("bad", None)
    return tree if status == "ok" else None


def _rejected_cells(reply: object, holes: dict) -> list:
    """A rejected reply as ``[(cell, source)]`` (pure): each hole it filled (``holes``: the template's, name to kind),
    each finite choice it made as ``<slot> = <label>``, and a whole-function reply's code under ``code``."""
    if not isinstance(reply, dict):
        return []
    cells = []
    filled = reply.get("holes") if isinstance(reply.get("holes"), dict) else {}
    cells += [(name, _cell_source(value, holes.get(name, ""))) for name, value in filled.items()]
    chosen = reply.get("choices") if isinstance(reply.get("choices"), dict) else {}
    cells += [(name, f"{name} = {label!r}") for name, label in chosen.items()]
    if "code" in reply:
        cells.append(("code", _cell_source(reply["code"], "code")))
    return cells


def _refused_reply(repair: dict) -> object:
    """The reply the record's ending refused (pure): its call's own reply, read as JSON, else the last rejected one."""
    call = repair.get("fill_failure") if isinstance(repair.get("fill_failure"), dict) else {}
    try:
        return _writer_reply(call)
    except (KeyError, TypeError, ValueError):
        rejected = repair.get("rejected") or []
        return rejected[-1] if rejected else None


def _writer_reply(call: dict) -> object:
    """The typed assignment a writer call supplied, separate from its raw transport text."""
    import json

    source = call.get("source_repair")
    if isinstance(source, dict):
        if source.get("code") == "writer_source:checked":
            return source["typed_reply"]
        raise ValueError("writer_source:unfilled")
    expression = call.get("source_expression")
    if isinstance(expression, dict):
        if call.get("fill") == "filled" and expression.get("code") == "writer_expression:typed":
            return expression["typed_reply"]
        raise ValueError("writer_expression:unfilled")
    return json.loads(call["reply"])


def _checked_proposal_reply(call: dict, checked: dict) -> dict | None:
    """Read a rejected proposal only from the call and its matching play check."""
    from .repair import candidate_key

    if call.get("fill") != "learning:contradicts" or checked.get("status") != "contradicts":
        return None
    try:
        if candidate_key(call.get("learning")) != candidate_key(checked):
            return None
        expression = call.get("source_expression")
        if isinstance(expression, dict):
            if expression.get("code") != "writer_expression:typed":
                return None
            reply = expression["typed_reply"]
        else:
            reply = _writer_reply(call)
        if isinstance(reply, dict) and candidate_key(reply) == checked.get("candidate_key"):
            return reply
    except (KeyError, TypeError, ValueError):
        pass
    return None


def _expression_rejection(call: dict, folder) -> tuple | None:
    """Read a freshly contradicted expression from its own durable call row."""
    basis = call.get("expression_basis")
    evidence = call.get("source_expression")
    if not isinstance(basis, str) or not basis or not isinstance(evidence, dict):
        return None
    code = "writer_expression:contradicts"
    if call.get("fill") != code or evidence.get("code") != code or evidence.get("standing") != "fresh_contradiction":
        return None
    reply = evidence.get("typed_reply")
    checks = evidence.get("witnesses")
    if not isinstance(reply, dict) or not isinstance(checks, list):
        return None
    witnesses = [row for row in checks if isinstance(row, dict) and isinstance(row.get("verdict"), str)
                 and row["verdict"].startswith("contradicts:")]
    if not witnesses:
        return None
    return basis, reply, {
        "judgment": "code_wrong", "ending": code, "witnesses": witnesses, "evidence_round": str(folder),
        "provenance": {"round": folder.name, "file": "calls.jsonl", "function": call["qualname"]},
    }


def _test_name(test: object) -> str:
    """A test id's function name (pure): ``tests/test_m.py::test_f[1]`` is ``test_f``."""
    return str(test).rpartition("::")[2].partition("[")[0]


def _test_sources(node: object) -> dict:
    """Each intent test of a function's contract node, authored and derived, by name: its source (pure)."""
    import ast

    from . import contract

    tests = node.get("intent_test") if isinstance(node, dict) else None
    if not isinstance(tests, dict):
        return {}
    found = {}
    for text in (tests.get("source") or "", contract._derived_tests(node) if tests.get("derived") and contract._derived_ok(tests["derived"]) else ""):
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        found.update({n.name: ast.get_source_segment(text, n) or "" for n in tree.body if isinstance(n, ast.FunctionDef)})
    return found


def _breach(name: str, tree: object, scope: dict) -> str:
    """How a cell's tree names ``name`` outside its scope (pure; the cases ``contract._scope_breach`` refuses):
    ``attribute`` · ``call`` · ``write`` (bound where the cell may not bind it) · ``read`` (read where nothing binds it);
    ``""`` when the tree does not name it."""
    import ast

    from . import contract

    nodes = [n for t in (tree if isinstance(tree, list) else [tree]) if isinstance(t, ast.AST) for n in ast.walk(t)]
    if any(isinstance(n, ast.Attribute) and n.attr == name for n in nodes) and name not in scope["attr"]:
        return "attribute"
    if any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name for n in nodes) and name not in scope["call"]:
        return "call"
    bound = [n.id for n in nodes if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load)]
    bound += [v for n in nodes for ctor, field in contract._BINDING_FIELDS if type(n).__name__ == ctor for v in _as_list(getattr(n, field, None))]
    if name in bound and name not in scope["write"]:
        return "write"
    return "read" if any(isinstance(n, ast.Name) and n.id == name for n in nodes) else ""


def _as_list(value: object) -> list:
    return [v for v in (value if isinstance(value, list) else [value]) if isinstance(v, str)]


def _join(names: list) -> str:
    """``a``, ``a and b``, ``a, b and c``, each in backticks (pure)."""
    quoted = [f"`{n}`" for n in names]
    return quoted[0] if len(quoted) == 1 else ", ".join(quoted[:-1]) + " and " + quoted[-1] if quoted else ""


def _cell_shape(hole: str, kind: str, scope: dict) -> str:
    """A cell's declared shape and result, in words (pure)."""
    if kind == "expr":
        result = _RESULT_WORDS.get(scope.get("result", "value"))
        return f"The cell `{hole}` is one expression" + (f" that must give {result}." if result else ".")
    return f"The cell `{hole}` is " + ("a block of statements." if kind == "body" else "one statement.")


def _scope_reason(name: str, repair: dict, holes: dict, scopes: dict) -> list:
    """B's reason for a reply refused for a name outside its cell's scope (pure): what the rejected code did with the
    name, the rejected lines that hold it, the names the cell can use, and the cell's declared shape and result."""
    import re

    from . import contract

    reply = _refused_reply(repair)
    filled = reply.get("holes") if isinstance(reply, dict) and isinstance(reply.get("holes"), dict) else {}
    found = next(((hole, kind) for hole, value in filled.items() if hole in scopes for kind in [_breach(name, _cell_tree(value, holes.get(hole, "")), scopes[hole])] if kind), None)
    if found is None:
        return [f"The rejected code names `{name}`, which this cell cannot use."]
    hole, kind = found
    scope = scopes[hole]
    said = {
        "attribute": f"The rejected code uses the attribute `.{name}`, which this cell cannot use.",
        "call": f"The rejected code calls `{name}`, which is not a function this cell can call.",
        "write": f"The rejected code assigns `{name}`, which this cell may not assign.",
        "read": f"The rejected code reads `{name}` before anything in the cell assigns it, so `{name}` is not defined there."
        if name in scope["write"] else f"The rejected code reads `{name}`, which is not defined in this cell.",
    }[kind]
    pattern = re.compile(rf"\.{re.escape(name)}\b" if kind == "attribute" else rf"(?<![\w.]){re.escape(name)}\b")
    rows = [row.strip() for row in _cell_source(filled[hole], holes.get(hole, "")).splitlines() if pattern.search(row)]
    lines = [said] + ([f"`{name}` appears in:"] + [f"- `{row}`" for row in rows] if rows else [])
    defined = sorted(scope["read"] - contract.SCOPE_BUILTINS)
    lines.append(f"The names defined in the cell `{hole}` are {_join(defined)}, besides Python's builtins." if defined else f"The cell `{hole}` defines no names of its own, besides Python's builtins.")
    if kind == "call":
        callable_ = sorted(scope["call"] - contract.SCOPE_BUILTINS)
        lines.append(f"The functions it can call are {_join(callable_)}, besides Python's builtins." if callable_ else "The functions it can call are Python's builtins.")
    lines.append(_cell_shape(hole, holes.get(hole, ""), scope))
    return lines


def _failure_line(test: str, failure: dict) -> str:
    """One failing intent test, from its rerun (pure): its name, its failing line, the call's arguments, and what was
    raised or asserted (the message's first line, and a ``where`` line when pytest gives one)."""
    parts = [f"- {_test_name(test)}"]
    if failure.get("line"):
        parts.append(f" fails at `{failure['line']}`")
    args = ", ".join(f"{a} = {v}" for a, v in failure.get("args") or [])
    if args:
        parts.append(f", called with {args}")
    rows = [row.strip() for row in str(failure.get("message") or "").splitlines() if row.strip()]
    said = "; ".join(rows[:1] + [row.lstrip("+ ") for row in rows[1:] if row.lstrip("+ ").startswith("where")][:1])
    return "".join(parts) + (f": {said}" if said else "")


def _audit_reason(observations: dict, failures: tuple | None, sources: dict) -> list:
    """B's reason for a failed audit (pure): each failing intent test with what its rerun reports (``rerun_failures``),
    or, when the rerun could not be read, the test's name and source from the contract, saying so."""
    tests = [test_id(t) for key in ("failing_tests", "errored_tests") for t in observations.get(key) or []]
    if not tests:
        return []
    why, found = failures if isinstance(failures, tuple) and len(failures) == 2 else ("not_run", {})
    if why == "ran":
        lines = ["The rejected code fails these intent tests:"]
        for test in tests:
            failure = found.get(test) or found.get(_test_name(test))
            status = failure.get("status", "failed") if isinstance(failure, dict) else "not_observed"
            if status == "failed":
                lines.append(_failure_line(test, failure))
            elif status == "passed":
                lines.append(f"- {_test_name(test)} (it passed when run again alone)")
            else:
                detail = failure.get("message", "") if isinstance(failure, dict) else ""
                lines.append(f"- {_test_name(test)} (rerun {status}" + (f": {detail}" if detail else "") + ")")
        return lines
    lines = [f"The rejected code fails these intent tests (what each one saw could not be read again: {why}):"]
    for test in tests:
        source = sources.get(_test_name(test))
        lines.append(f"- {_test_name(test)}" + (":" if source else ""))
        lines += [f"    {row}" for row in (source or "").splitlines()]
    return lines


def _witness_lines(repair: dict) -> list:
    """Each witness of the record in words (pure): the call, what it did, what the premises decide there, and the
    clause of the premise it broke."""
    witnesses = [w for w in repair.get("witnesses") or [] if isinstance(w, dict) and w.get("call")]
    if not witnesses:
        return []
    lines = ["The rejected code broke these premises:"]
    for found in witnesses:
        for ground in found.get("grounds") or [found]:
            observation = f"{found['call']} {_did(found.get('observed'))}".strip()
            if found.get("result_type"):
                observation += f" (type {found['result_type']})"
            said = ", ".join(part for part in (observation, _decided(ground.get("expected"))) if part)
            clause = ground.get("clause")
            ids = ", ".join(ground.get("by") or ())
            citation = f' "{clause}"' if isinstance(clause, str) and clause else ""
            premises = f"the premise{citation}" if citation else "a premise"
            lines.append(f"- {said}, which breaks {premises}" + (f" ({ids})." if ids else "."))
    return lines


def _reason(repair: dict, render: str, holes: dict, scopes: dict, failures: tuple | None, sources: dict) -> list:
    """Why the rejected code was rejected, in words (pure): ``plain`` restates the record's own information (the name a
    scope refusal names, the failing tests by name, a load failure, a recursion, a repeat, the witnesses); ``prompt``
    makes each actionable (``_scope_reason``, ``_audit_reason``)."""
    ending = str(repair.get("ending") or "")
    observations = repair.get("observations") if isinstance(repair.get("observations"), dict) else {}
    lines: list = []
    if ending.startswith(SCOPE_REFUSED):
        name = ending[len(SCOPE_REFUSED) :]
        lines += _scope_reason(name, repair, holes, scopes) if render == "prompt" else [f"The rejected code names `{name}`, which is outside this cell's scope."]
    elif ending.startswith(RESULT_REFUSED):
        hole = ending[len(RESULT_REFUSED) :]
        result = _RESULT_WORDS.get((scopes.get(hole) or {}).get("result", ""))
        lines.append(f"The rejected `{hole}` does not give {result}, the result its cell must give." if render == "prompt" and result else f"The rejected `{hole}` is not of the result its cell declares.")
    elif ending == REPEATED:
        lines.append("The last reply was rejected code again, unchanged.")
        diagnosis = repair.get("diagnosis")
        if isinstance(diagnosis, dict) and diagnosis.get("ending") != REPEATED:
            lines += _reason(diagnosis, render, holes, scopes, failures, sources)
    elif observer_fault(repair.get("decision")) in MODEL_OBSERVER_FAULTS:
        lines.append(f"The rejected code raised {observer_fault(repair.get('decision'))}: it called itself without end.")
    if observations.get("load_failed"):
        lines.append("The module with the rejected code in it could not be loaded.")
    if render == "prompt":
        lines += _audit_reason(observations, failures, sources)
    else:
        for key, said in (("failing_tests", "These intent tests failed:"), ("errored_tests", "These intent tests raised an error:")):
            if observations.get(key):
                lines += [said] + [f"- {_test_name(test)}" for test in observations[key]]
    return lines + _witness_lines(repair)


def repair_prompt(repair: dict, holes: dict, render: str = "prompt", *, scopes: dict | None = None, failures: tuple | None = None, sources: dict | None = None) -> str:
    """The repair record rendered as a prompt for the code writer (pure; item 15a). ``repair`` is the line's repair
    record (``execute_line``'s reissue), unchanged; ``holes`` the function's template holes, name to kind (``{}`` for
    none); ``render`` one of ``plain``, ``prompt``, ``prohibition``. Only ``prompt`` reads the rest: ``scopes``, the
    function's hole scopes (``contract._hole_scopes``); ``failures``, its failing tests' rerun (``rerun_failures``:
    ``("ran", {test name: failure})`` or ``(why, {})``); ``sources``, its intent tests' source by name, the fallback when
    the rerun could not be read. The prompt, in order:
      - one imperative: write new code for the open cells, different from the rejected code when any is rejected;
      - the reason (not for ``prohibition``; ``_reason``): ``plain`` restates the record's information, ``prompt`` makes
        it actionable (a scope refusal's name, where it appears, the names in scope and the cell's result; each failing
        intent test's failing line, the call's arguments and what it raised or asserted); both give each witness as its
        call, what it did, what the premises decide there and the premise's clause;
      - the rejected implementation as the record gives it (``prior_code``; ``plain`` only);
      - a flat prohibition, one per rejected reply, naming each cell's rejected body as Python.
    It names no ending code and no decision record, and gives no instruction the code writer cannot carry out."""
    rejected = [cells for cells in (_rejected_cells(reply, holes) for reply in repair.get("rejected") or []) if cells]
    names = ", ".join(f"`{name}`" for name in holes)
    if len(holes) == 1:
        target = f"a new {_CELL_WORDS.get(next(iter(holes.values())), 'fill')} for the open cell {names}"
    elif holes:
        target = f"new code for the open cells {names}"
    else:
        target = "a new implementation"
    lines = [f"Write {target}" + (", different from the rejected code below." if rejected else ".")]
    if render != "prohibition":
        reason = _reason(repair, render, holes, scopes or {}, failures, sources or {})
        lines += [""] + reason if reason else []
    if render == "plain" and isinstance(repair.get("prior_code"), str) and repair["prior_code"]:
        lines += ["", "The rejected implementation:"] + [f"    {row}" for row in repair["prior_code"].splitlines()]
    for cells in rejected:
        lines += ["", "Do not write this again:"]
        for name, source in cells:
            lines.append(f"  {name}:")
            lines += [f"    {row}" for row in source.splitlines()]
    return "\n".join(lines)


def rerun_failures(played: object, unit: object, tests: list, timeout_s: float = 120, *, public=None) -> tuple:
    """What each failing intent test saw, read again (item 15a's B). The audit keeps test ids only (Wesker's baseline
    drops the assertion's text), so only ``tests`` (Detective's ids, ``<path>::<name>``) are run again, under pytest in
    the sandbox (``detective.sandboxed``), against copies of the play's module and intent test file in a scratch folder
    of their own; the play folder is never written. Returns ``("ran", {test id: outcome})`` with explicit passed,
    failed, skipped, setup_failed, teardown_failed, collection_failed or not_observed statuses. A missing call report
    never means a pass. Other outcomes are ``(why, {})``: ``no_tests`` · ``unreadable`` (a file is missing) ·
    ``timeout`` · ``os:<error>`` · ``exit_<code>`` (no report)."""
    import json
    import shutil
    import subprocess
    import sys
    import tempfile

    from . import detective

    ids = list(dict.fromkeys(str(t).removeprefix("legacy:") for t in tests))
    module = str(unit.get("path") or "") if isinstance(unit, dict) else ""
    if not ids:
        return "no_tests", {}
    files = {module, *(i.partition("::")[0] for i in ids)}
    if not module or any(Path(f).is_absolute() or ".." in Path(f).parts or not (Path(played) / f).is_file() for f in files):
        return "unreadable", {}
    with tempfile.TemporaryDirectory(prefix="uroboros-rerun-") as folder:
        root = Path(folder).resolve()  # the temporary directory's real path, so pytest's node ids are relative to it
        for f in files:
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(played) / f, root / f)
        (root / "pytest.ini").write_text("[pytest]\npythonpath = .\n")
        (root / "conftest.py").write_text(_FAILURE_RECORDER)
        if public:
            (root / "public-calls.json").write_text(json.dumps(public, ensure_ascii=False))
        python = detective.engine().get("python") or sys.executable
        command = detective.sandboxed([python, "-I", "-B", "-m", "pytest", "--tb=long", "-p", "no:cacheprovider", "-c", str(root / "pytest.ini"), "--rootdir", str(root), *ids], root)
        try:
            done = subprocess.run(command, cwd=root, text=True, capture_output=True, check=False, timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return "timeout", {}
        except OSError as exc:
            return f"os:{type(exc).__name__}", {}
        try:
            seen = json.loads((root / _FAILURES_FILE).read_text())
        except (OSError, ValueError):
            return f"exit_{done.returncode}", {}
    from .observations import rerun_outcomes

    outcomes = rerun_outcomes(seen, ids)
    return (outcomes, {}) if isinstance(outcomes, str) else ("ran", outcomes)


def _observe_repair_failure(played, unit, qualname, reply, observations):
    """Rerun named failures and separately judge any freshly observed direct calls."""
    from . import learning, premises
    from .observations import asserted_call

    tests = [
        test for key in ("failing_tests", "errored_tests")
        for test in _as_list(observations.get(key)) if isinstance(test, str)
    ]
    if not tests:
        return {}, [], []
    status, outcomes = rerun_failures(played, unit, tests)
    evidence = {"status": status, "tests": outcomes}
    if status != "ran" or reply is None:
        return evidence, [], []
    calls = {}
    for test, failure in outcomes.items():
        call = asserted_call(failure, qualname.rsplit(".", 1)[-1])
        if call is not None:
            calls.setdefault(call, test)
    records, checks, representations = [], [], {}
    for call, test in calls.items():
        observed = learning.observe(unit, qualname, reply, call)
        if observed["status"] == "observed":
            record = {**observed["record"], "id": test}
            records.append(record)
            representations[test] = observed.get("representation")
        else:
            checks.append({"test": test, "call": call, "code": observed["code"]})
    code, judgments = premises.decide_records(unit, qualname, records)
    evidence.update(check=code, calls=checks)
    witnesses, resolved = [], []
    for record in records:
        test = record["id"]
        judged = judgments.get(test, {})
        row = {"test": test, "call": record["call"], "observed": record["observed"], **judged}
        if "result_type" in record:
            row["result_type"] = record["result_type"]
        checks.append(row)
        if code == "checked" and learning._resolved(judged):
            resolved.append((record, representations[test], judged))
            if judged["verdict"].startswith("contradicts:"):
                witnesses.append(row)
    return evidence, witnesses, resolved


def _retain_reissue_calls(
    memory: dict, unit: dict, qualname: str, origin: dict, rerun: dict,
    resolved: list[tuple[dict, dict | None, dict]],
) -> list[dict]:
    """Update learning from resolved call records under the measured source basis."""
    from . import learning

    event_origin = {"function": qualname, "origin": origin}
    if "basis" not in origin:
        return [{**event_origin, "status": "unresolved",
                 "residuals": [{"code": "learning:reissue_basis_unavailable"}]}]
    check = rerun.get("check")
    resolved_tests = {record["id"] for record, _, _ in resolved}
    residuals = [
        {"test": row["test"], "call": row["call"],
         "code": row.get("verdict") or row.get("code") or "learning:reissue_judgment_missing"}
        for row in rerun.get("calls", []) if row["test"] not in resolved_tests
    ]
    if check not in (None, "checked", "nothing_to_check"):
        residuals = [{"code": check}]
    events = []
    if residuals or not resolved:
        events.append({**event_origin, "status": "unresolved",
                       "residuals": residuals or [{"code": "learning:reissue_observation_missing"}]})
    for record, representation, judgment in resolved:
        point_origin = {**origin, "test": record["id"]}
        if representation is not None:
            point_origin.update(representation=representation, source=representation["rendered_source"])
        retained = learning.retain(memory, unit, qualname, record, origin=point_origin)
        event = {key: value for key, value in retained.items() if key != "memory"}
        if retained["status"] == "retained" and retained["judgment"] != judgment:
            event = {"status": "unresolved", "residuals": [{"code": "learning:reissue_judgment_changed"}],
                     "judgment": retained["judgment"], "rerun_judgment": judgment}
        else:
            memory.update(retained["memory"])
        events.append({"function": qualname, "record": record, "origin": point_origin, **event})
    return events


def with_derived(unit: dict, qualname: str, derived: list) -> dict:
    """The contract with each derived intent test added to one function's node (``intent_test.derived``), each once and
    in order (pure; the contract given is unchanged). What is not a dict is passed over; the contract's verdict judges
    the rest when it is played."""
    import copy

    from . import contract

    new = copy.deepcopy(unit)
    node = contract._find(new, qualname)[0]
    tests = node.get("intent_test") if isinstance(node, dict) else None
    if not isinstance(tests, dict):
        return new
    held = list(tests.get("derived") or [])
    for item in derived:
        if isinstance(item, dict) and item not in held:
            held.append(item)
    if held:
        tests["derived"] = held
    return new


def _public_signature(node):
    return node.get("signature") or node["ast_template"]["signature"]


def public_declarations(unit):
    """Signature text from the finalized top-level functions, not the brief's proposal."""
    import ast

    from . import contract

    declarations = {}
    for name, kind, node, lineage in contract.elements(unit):
        if kind != "function" or lineage or name.startswith("_"):
            continue
        signature = _public_signature(node)
        args = contract.ast_from_json(signature["args"], "arguments")[1]
        returns = contract.ast_from_json(signature.get("returns"), "expr", "?")[1]
        annotation = f" -> {ast.unparse(returns)}" if returns is not None else ""
        declarations[name] = f"{name}({ast.unparse(args)}){annotation}"
    return declarations


def _public_call(execution):
    """Render the original arguments of the already bound public call."""
    name = execution["name"]
    args, kwargs = execution["args"], execution["kwargs"]
    terms = [repr(value) for value in args] + [f"{key}={value!r}" for key, value in kwargs.items()]
    return f"{name}({', '.join(terms)})"


def with_public_checks(unit, prepared):
    """Lower seated call probes through the ordinary intent-test contract.

    Returns the augmented unit, test-ID mappings, and any lowering residuals.
    The caller must hand back residuals rather than run a partial contract.
    """
    from . import contract

    lowered, residuals = [], []
    for selected in prepared["checks"]:
        name = selected["execution"]["name"]
        probe = selected["id"]
        allowed = selected["allowed"]
        expected = allowed[0]
        exact_type = f"type:{type(expected).__name__}"
        expectations = ((exact_type, repr(expected)) if len(allowed) == 1 and "native_authority" not in selected and contract._derived_type(exact_type)
                        else (f"one_of:{tuple(allowed)!r}",))
        call = _public_call(selected["execution"])
        witness = {
            "semantic_probe": probe, "basis": selected["basis"], "key": selected["key"],
            "arguments": selected["arguments"], "allowed": allowed,
            "supports": [{key: support[key] for key in ("probe", "bindings", "grounding", "output", "allowed")}
                         | {"premises": list(dict.fromkeys(ground for row in support["evidence"] for ground in row["support"])),
                            "evidence": support["evidence"]}
                         for support in selected["supports"]],
        }
        if "native_authority" in selected:
            witness["authority"] = selected["native_authority"]
        if "experiment" in selected:
            witness["experiment"] = selected["experiment"]
        derived = [
            {"call": call, "expected": expectation, "provenance": "premise",
             "clause": prepared["seated"]["authority"]["source"],
             "witness": witness}
            for expectation in expectations
        ]
        if not contract._derived_ok(derived):
            residuals.append({"code": "semantic_public:unsupported_check", "probe": probe})
            continue
        unit = with_derived(unit, name, derived)
        held = contract._find(unit, name)[0]["intent_test"]["derived"]
        lowered.append({"probe": selected, "tests": {f"test_{name}_derived_{held.index(item)}": item for item in derived}})
    return unit, lowered, residuals


def public_checks_from_contract(unit):
    """Recover exact test identities from the executable contract on each attempt."""
    from . import contract

    checks = {}
    if contract.contract_verdict(unit) != "ok":
        return []
    for name, kind, node, _ in contract.elements(unit):
        if kind != "function":
            continue
        for index, item in enumerate(node["intent_test"].get("derived", ())):
            witness = item["witness"]
            probe, basis = witness.get("semantic_probe"), witness.get("basis")
            if item["provenance"] != "premise" or not isinstance(probe, str) or not isinstance(basis, str):
                continue
            check = checks.setdefault((name, probe, basis), {
                "probe": {"execution": {"name": name}, "id": probe, "basis": basis}, "tests": {},
            })
            check["tests"][f"test_{node['function']}_derived_{index}"] = item
    return list(checks.values())


def _public_check_run(folder, unit, snapshot_digest, played, checks):
    """Link lowered tests to their actual source and ordinary play evidence."""
    import hashlib

    from . import contract, detective

    path = unit.get("path")
    module = folder / path if path else None
    test_path = f"tests/test_{Path(path).stem}.py" if path else None
    test_file = folder / test_path if test_path else None
    source_sha256 = hashlib.sha256(module.read_bytes()).hexdigest() if module is not None and module.is_file() else None
    test_bytes = test_file.read_bytes() if test_file is not None and test_file.is_file() else None
    test_sha256 = hashlib.sha256(test_bytes).hexdigest() if test_bytes is not None else None
    observations, enrolled, owners = [], {}, {}
    for check in checks:
        selected = check["probe"]
        name = selected["execution"]["name"]
        node = contract._find(unit, name)[0] if unit else None
        held = ((node or {}).get("intent_test") or {}).get("derived") or []
        tests = {}
        for test, item in check["tests"].items():
            index = int(test.rsplit("_", 1)[-1])
            test_id_ = f"{test_path}::{test}"
            if (source_sha256 and test_bytes is not None and index < len(held) and held[index] == item
                    and contract._derived_test(name, index, item).strip().encode() in test_bytes):
                enrolled[test_id_] = tests, test, item
                owners[test_id_] = name
            tests[test] = "unavailable"
        observations.append({"probe": selected["id"], "basis": selected["basis"], "tests": tests})
    status, outcomes = rerun_failures(folder, unit, list(enrolled), public=owners)
    for test_id_, (tests, name, item) in enrolled.items():
        outcome = outcomes.get(test_id_, {})
        tests[name] = public_test_standing(item, outcome)
    return {"round": str(folder), "contract_digest": snapshot_digest, "sandbox": played.get("sandbox"),
            "source": path, "source_sha256": source_sha256, "test_file": test_path, "test_sha256": test_sha256,
            "checks": observations, "observer": {
                "status": status, "outcomes": outcomes, "mode": "pytest.public-call/1",
                "recorder_sha256": hashlib.sha256(_FAILURE_RECORDER.encode()).hexdigest(),
                "sandbox": detective.sandbox_state(),
            }}


def public_checks_complete(receipt):
    """Only a reached pass for every enrolled assertion closes this check boundary."""
    return bool(receipt["checks"]) and all(
        check["tests"] and all(standing == "passed" for standing in check["tests"].values())
        for check in receipt["checks"]
    )


def _public_comparison(raw, allowed):
    from .semantic_contract import _wire

    if allowed is None or raw["kind"] == "unsupported_value":
        return "unavailable"
    if raw["kind"] == "returns" and _wire(raw["value"]) in map(_wire, allowed):
        return "permitted"
    return "refuted"


def public_test_standing(item, outcome):
    """Grade one native assertion independently of the observer's phase label."""
    import ast

    from . import contract

    standing = outcome.get("status", "unavailable")
    if standing not in ("passed", "failed"):
        return standing
    raw = outcome.get("public_outcomes", ())
    if len(raw) != 1 or raw[0].get("kind") == "unsupported_value":
        return "unavailable"
    raw = raw[0]
    if raw.get("kind") == "raises":
        correct = False
    elif raw.get("kind") == "returns" and "value" in raw and type(raw["value"]).__name__ == raw.get("type"):
        expression = item["expected"]
        required_type = contract._derived_type(expression)
        members = contract._derived_members(expression)
        if required_type is not None:
            correct = raw["type"] == required_type
        elif members is not None:
            correct = _public_comparison(raw, members) == "permitted"
        else:
            correct = raw["value"] == ast.literal_eval(expression)
    else:
        return "inconsistent"
    return standing if correct == (standing == "passed") else "inconsistent"


def _public_findings(checks, receipt):
    """Project a checked assertion and its warrant to its owning action."""
    findings = {}
    for check in checks:
        for test, item in check["tests"].items():
            test_id_ = f"{receipt['test_file']}::{test}"
            observed = receipt["observer"]["outcomes"].get(test_id_, {})
            raw = observed.get("public_outcomes", ())
            if public_test_standing(item, observed) != "failed" or len(raw) != 1:
                continue
            witness = item["witness"]
            if _public_comparison(raw[0], witness["allowed"]) != "refuted":
                continue
            experiment = witness.get("experiment", {})
            name = check["probe"]["execution"]["name"]
            findings.setdefault(name, []).append({
                "test": test_id_, "status": "contradicts", "round": receipt["round"],
                "source_sha256": receipt["source_sha256"], "contract_digest": receipt["contract_digest"],
                "assertion": item, "observation": raw[0],
                "observer": {key: receipt["observer"][key] for key in ("mode", "recorder_sha256", "sandbox")},
                "rival_standing": {rival: _public_comparison(raw[0], allowed)
                                   for rival, allowed in experiment.get("rivals", {}).items()},
            })
    return findings


def without_request(entry: dict) -> dict:
    """A function's evidence as line.json keeps it (pure): its hand-backs' call records without the request each call
    sent (the prompt and its schema, kept whole in calls.jsonl)."""
    def bare(handback: object) -> object:
        found = handback.get("evidence") if isinstance(handback, dict) else None
        if not isinstance(found, dict) or "request" not in found:
            return handback
        return {**handback, "evidence": {key: value for key, value in found.items() if key != "request"}}

    kept = {**entry, "handback": bare(entry.get("handback"))}
    if "handbacks" in entry:
        kept["handbacks"] = [bare(handback) for handback in entry["handbacks"]]
    return kept


def round_entry(index, path, *, excluded, replay_of, action, learned, repairs, findings, model_key, contract_writer):
    """The line's state at the instant it decides to play a round (pure; JSON-safe copies, strict JSON).

    Everything here existed before ``contract.play`` was called: the contract file the round will play, who holds
    each authority, the functions already escalated, the action that led here, the hand-backs still open from the
    previous round, the learning ledger and the repair records the round starts with. Nothing the round produces is
    in it (``round_NN/contract.json``, ``learning-memory.json`` and ``play.json`` are written after the play), so it is
    the only record that tells entering constraints from the round's own after-state. It states what the line held;
    it makes no claim about the content of any model request, which ``calls.jsonl`` records on its own."""
    import hashlib
    import json

    from . import contract

    try:
        data = Path(path).read_bytes()
    except OSError:
        data = None
    try:
        unit = None if data is None else json.loads(data)
    except ValueError:
        unit = None
    entry = {
        "format": "uroboros-round-entry/1",
        "standing": "line state before the play call; not a record of any model request",
        "round": index,
        "folder": f"round_{index:02d}",
        "prior_rounds": [f"round_{n:02d}" for n in range(index)],
        "contract": {
            "path": str(path),
            "sha256": None if data is None else hashlib.sha256(data).hexdigest(),
            "digest": contract.contract_digest(unit) if isinstance(unit, dict) else None,
            "value": unit,
        },
        "grant": {"model": model_key, "contract_writer": contract_writer, "admission": "local-harness"},
        "excluded": list(excluded),
        "replay_of": replay_of,
        "action": action,
        "open_findings": findings,
        "learning": learned,
        "repairs": repairs,
    }
    return json.loads(json.dumps(entry, default=str, allow_nan=False))


# ── The completeness map (docs/ARCHITECTURE.md, The build, item 3) ──────────────────────────────────────────────────

COMPLETENESS_KEYS = ("behaviours", "pinned_by_intent", "pinned_by_derived", "pinned_by_detective", "residual", "open_questions")


def _test_kind(test_id: object, test_file: str, derived_names: set) -> str:
    """Whose test a Detective test id names (pure): ``derived`` or ``authored`` for a test in the module's own intent
    test file (``derived_names``: the derived tests' function names), ``detective`` for any other (its pins, its asked
    tests). A ``legacy:`` prefix and a parameter suffix are read through."""
    path, _, name = str(test_id).removeprefix("legacy:").partition("::")
    if path != test_file:
        return "detective"
    return "derived" if name.partition("[")[0] in derived_names else "authored"


def _credits(payload: object, test_file: str, derived_names: set) -> dict | None:
    """The mutants a Detective payload credits to each kind of test (pure): ``{"authored", "derived", "detective"}``, each
    a set of mutation dims, from its ``function_basis.admitted`` (Detective credits each kill to one test); ``None`` when
    the payload holds no basis."""
    basis = payload.get("function_basis") if isinstance(payload, dict) else None
    admitted = basis.get("admitted") if isinstance(basis, dict) else None
    if not isinstance(admitted, list):
        return None
    credits: dict = {"authored": set(), "derived": set(), "detective": set()}
    for entry in admitted:
        discharged = entry.get("discharged") if isinstance(entry, dict) else None
        dims = discharged.get("mutation_dims") if isinstance(discharged, dict) else None
        if isinstance(dims, list):
            credits[_test_kind(entry.get("test"), test_file, derived_names)].update(d for d in dims if isinstance(d, str))
    return credits


def completeness(audit: object, converge: object, test_file: str, derived_names: set, open_questions: int) -> dict:
    """One function's completeness map (pure), read from Detective's own payloads for it:
      behaviours           H₀, the mutants of its universe: ``total_mutants`` of its final converge, else of its audit;
      pinned_by_intent     the mutants its first audit (the intent suite alone, before any test of Detective's) credits
                           to an authored intent test;
      pinned_by_derived    the same, credited to a derived intent test (``derived_names``);
      pinned_by_detective  the mutants its final converge kills that the intent suite did not;
      residual             the classes its final converge leaves, each with its count (``decision.state``);
      open_questions       the teacher's questions it holds, as given.
    Without an audit, the intent and derived counts are read from the converge's own credits. A count the payloads do
    not hold is ``None``: no converge leaves Detective's count and the residual unknown, neither leaves every count."""
    suite, final = _credits(audit, test_file, derived_names), _credits(converge, test_file, derived_names)
    suite = suite if suite is not None else final
    if suite is not None and final is not None:
        killed = set().union(*final.values())
        detective = len(killed - suite["authored"] - suite["derived"])
    else:
        detective = None
    state = ((converge.get("decision") or {}).get("state") if isinstance(converge, dict) else None) or None
    totals = [p.get("total_mutants") for p in (converge, audit) if isinstance(p, dict)]
    return {
        "behaviours": next((t for t in totals if isinstance(t, int) and not isinstance(t, bool)), None),
        "pinned_by_intent": len(suite["authored"]) if suite is not None else None,
        "pinned_by_derived": len(suite["derived"]) if suite is not None else None,
        "pinned_by_detective": detective,
        "residual": {name: len(ids) for name, ids in state.items() if isinstance(ids, list)} if isinstance(state, dict) else None,
        "open_questions": open_questions,
    }


def open_questions(node: object, junction: object) -> int:
    """The teacher's questions one function holds (pure): an ask for each ``intent:not_entailed`` hand-back its junction
    left, and a confirm for each derived intent test a model judge proposed (provenance ``judge``) that its contract
    node holds (I_solve). A derived test computed from confirmed premises (``premise``) asks nothing."""
    tests = node.get("intent_test") if isinstance(node, dict) else None
    derived = (tests.get("derived") or []) if isinstance(tests, dict) else []
    handbacks = (junction.get("handbacks") or []) if isinstance(junction, dict) else []
    proposed = sum(1 for item in derived if isinstance(item, dict) and item.get("provenance") == "judge")
    return proposed + sum(1 for h in handbacks if isinstance(h, dict) and h.get("ending") == INTENT_NOT_ENTAILED)


def completeness_map(final: object, measured: dict, junctions: dict) -> dict:
    """Each function's completeness map, by qualname (``completeness``), over the final contract: its payloads read from
    the play folder that last measured it (``measured[qualname]``; ``None`` when its last fill was never measured, which
    leaves every count unknown), its questions from its node and its junction. ``{}`` for a contract the harness cannot
    play."""
    from . import contract

    if contract.contract_verdict(final) != "ok":
        return {}
    test_file = f"tests/test_{PurePosixPath(final['path']).stem}.py"
    derived: set = set()
    for qualname in contract.call_order(final):
        derived.update(derived_names(contract._find(final, qualname)[0]))
    read: dict = {}
    found = {}
    for qualname, key in contract.detective_targets(final):
        folder = measured.get(qualname)
        if folder is not None and folder not in read:
            read[folder] = (contract._step_payloads(folder, "audit"), contract._step_payloads(folder, "converge"))
        audits, converges = read[folder] if folder is not None else ({}, {})
        audit, converge = (audits.get(key) or [None])[0], (converges.get(key) or [None])[-1]
        asked = open_questions(contract._find(final, qualname)[0], junctions.get(qualname))
        found[qualname] = completeness(audit, converge, test_file, derived, asked)
    return found


# ── The production line ──────────────────────────────────────────────────────────────────────────────────────────────


def premises_unready(unit: object) -> list:
    """Each function whose premises cannot decide its witnesses yet, in the call order: ``[{"function", "why",
    "detail"}]``. First its premises state (``premises.state``: ``premises:missing``, ``premises:unconfirmed``,
    ``premises:unattested`` (no author or no confirmer recorded), ``premises:not_independent`` (confirmed in the call
    that wrote them) or ``premises:uncompilable:<why>``), ``detail`` saying why in a sentence (``premises.explain``: a
    stale confirmation says so, and so does one that is not independent or names no one). When every function's
    premises are confirmed, independently of their author, the authoring gate's slips (``contract._authoring_slips``,
    run in the sandbox): a contract edited after ``seat`` can carry premises that fail an intent test, leave a region
    undecided, overlap or disagree with the brief as read, and no reissue can repair those. Strict, by the owner's
    decision (2026-11-12): there is no fallback, so the line calls no model for a unit that holds one. ``[]`` for a
    contract the harness cannot play, which the play refuses on its own verdict."""
    from . import contract, premises

    if contract.contract_verdict(unit) != "ok":
        return []
    found = ((qualname, premises.state(unit, qualname)) for qualname in contract.call_order(unit))
    unready = [{"function": qualname, "why": state, "detail": premises.explain(unit, qualname)} for qualname, state in found if state != "known"]
    if unready:
        return unready
    return [{"function": slip["function"], "why": slip["code"], "detail": slip["detail"]} for slip in contract._authoring_slips(unit)]


def execute_line(source, out, model_key, mode, ceiling, *, contract_writer=None, target=None, chat=None, runner=None, repair_render="record", inquiry_budget=0, taste=False, repair_memory_file=None, learning_memory_file=None, learning_budget=0, source_expressions=False, public_checks=None):
    """Run the production adapters and write the rounds, escalations, completeness map, and the questions or the
    optional placement result, to ``out/line.json``.

    Routing: ``route_handback`` over each hand-back's ending and Detective's record for its function; dependencies from
    the contract's nesting (``contract.callees``); ``ceiling_why`` over each function's template. A function with several
    hand-backs (its junction's) is routed by the first (``contract._first_handback``). A reissue merges each derived
    intent test its contradictions propose into the function's node (``with_derived``), and its repair record carries
    each witness (``witness``) and every reply rejected for the function, so the play refuses a repeat.

    ``repair_render`` (one of ``REPAIR_RENDERS``; ``ValueError`` otherwise) is what a reissue shows the code writer
    (item 15a): ``record`` (the default, arm A) the repair record whole. Any other is opt-in: the record, unchanged, is
    handed to the play with one more key, ``prompt``, the text ``repair_prompt`` renders from it in that form
    (``plain``, ``prompt`` or ``prohibition``), which the call shows in the record's place (``contract.call_payload``).
    For ``prompt`` the reissue also reads the function's hole scopes (``contract._hole_scopes``) and its intent tests'
    source, and runs only its failing intent tests again in the sandbox (``rerun_failures``) to read what each saw.

    ``repair_memory_file`` restores matching substantive diagnoses and warranted whole-reply exclusions. An invalid
    memory returns ``repair_memory_invalid`` before model calls or output creation. ``inquiry_budget`` (0..8) enables
    bounded compiler/runtime investigation between rejection and generation. Its per-function memory persists across
    repairs in this run, with complete transcripts in ``inquiry_NN/inquiry.json``; proposed frames never become intent.
    A successful compile or returned execute experiment may supply an unverified whole-body fill through
    ``inquiry_candidate.select``. The exact source, operation, observation status and capture-free local renaming
    are retained in ``inquiry_NN/candidate.json``. Compilation supplies syntax evidence only. This construction
    skips re-encoding by the writer, but receives fresh retained-rule checks and the ordinary play, Detective,
    junction and admission checks on the next round.
    Final bridge diagnostics remain construction-only at ``repair.inquiry.construction_feedback``;
    the existing writer payload preserves that inquiry field in every repair render.
    A ``reply_budget`` hand-back with positive inquiry budget routes directly to investigation as
    ``representation_incomplete``. Its raw truncated evidence remains in the repair, but no parsed partial reply is
    rejected or remembered as wrong. An inquiry candidate marked ``proposed_for_play`` resumes play directly. Fresh
    actual candidates rejected by learning instead continue the ordinary AST writer with their checked witnesses,
    under the existing round ceiling. That repair is ``code_wrong`` / ``learning:contradicts``; its ``origin`` and the
    recorded round preserve ``reply_budget`` / ``representation_incomplete``. Inquiry with no candidate still returns
    ``refused:inquiry:no_candidate``. Zero inquiry keeps the ordinary ``reply_budget`` escalation.
    ``learning_memory_file`` restores a validated learning ledger before output creation; malformed memory returns
    ``learning_memory_invalid``. The line owns one mutable ledger across all plays, exact junction observations and
    checked reissue observations and completed inquiry experiments. ``learning_budget`` (integer 0..8, default 0) bounds new finite-family questions
    per open function; restored constraints remain active at zero. Full plans and actual reply checks are saved in
    each round's ``learning.json``; ``learning-memory.json`` and ``learning-events.json`` preserve the line's ledger
    and retention decisions. A fresh ``learning:contradicts`` routes directly to code repair with its checked witness.
    ``taste`` enables the optional pass only after baseline admission. ``selected`` then names the retained checked
    delivery, which may be the improved candidate; the printed placement command consumes that selection.

    Before any play, each function whose premises are not confirmed, or hold an authoring slip (``premises_unready``),
    goes up to the contract writer with its premises state or slip as its why, the outcome is ``escalated``, and no
    model is called.

    When the final state leaves an ``intent:not_entailed`` hand-back or a derived intent test a model judge proposed
    (``open_questions``), the questions (``answer.questions``) are written to ``out/questions.json``, the outcome is
    ``questions``, ``contract`` is the filled snapshot they were asked of, and no admission is attempted. Otherwise a
    ``done`` line is admitted (``admission.admit``), and ``admission_failed`` names an admission that did not pass."""
    import ast
    import hashlib
    import json

    from . import admission, contract, daemon, decisions, detective, learning
    from . import repair as repair_memory
    from .cassette import find_cassette
    from .run import invoke

    if repair_render not in REPAIR_RENDERS:
        raise ValueError(f"repair_render must be one of {REPAIR_RENDERS}, not {repair_render!r}")
    if type(inquiry_budget) is not int or not 0 <= inquiry_budget <= 8:
        raise ValueError("inquiry_budget must be an integer from 0 to 8")
    if type(learning_budget) is not int or not 0 <= learning_budget <= 8:
        return {"outcome": "learning_budget_invalid"}
    try:
        learned = learning.validate(json.loads(Path(learning_memory_file).read_text())) if learning_memory_file is not None else learning.empty()
    except (OSError, ValueError, TypeError):
        return {"outcome": "learning_memory_invalid"}
    restored = {}
    if repair_memory_file is not None:
        try:
            restored = json.loads(Path(repair_memory_file).read_text())
            if not isinstance(restored, dict):
                return {"outcome": "repair_memory_invalid"}
            for saved in restored.values():
                if not isinstance(saved, dict):
                    return {"outcome": "repair_memory_invalid"}
                repair_memory.rejected_candidates(saved, saved.get("basis"))
        except (OSError, ValueError):
            return {"outcome": "repair_memory_invalid"}
    try:
        out.mkdir(parents=True)
    except FileExistsError:
        return {"outcome": "out_exists"}
    learning_path = out / "learning-memory.json"
    learning_path.write_text(json.dumps(learned, indent=1, ensure_ascii=False))
    learning_events = []
    semantic_decisions = []
    construction_decisions = []
    public_observations = []
    model = contract.MODELS[model_key]
    seat = daemon._seat(find_cassette("receiver"), model)
    try:
        seated = json.loads(Path(source).read_text())
    except (OSError, ValueError):
        seated = {}
    seated = seated if isinstance(seated, dict) else {}
    if public_checks is None:
        public_checks = public_checks_from_contract(seated)
    unready = premises_unready(seated)
    if unready:
        writer = [contract_writer or "contract_author"]
        escalated = [{**entry, "receivers": escalation_receivers(entry["why"], None, writer, {})} for entry in unready]
        result = {"outcome": "escalated", "contract": str(source), "rounds": [], "escalated": escalated, "played": None}
        result.update({"contract_writer": contract_writer, "sandbox": detective.sandbox_state(), "completeness": {}})
        (out / "line.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
        return result
    nesting = {q: [f"{q}.{name}" for name in names] for q, names in contract.callees(seated).items()}
    folder = None
    count = 0
    evidence = {}
    repairs: dict = {}
    memories = restored  # substantive diagnoses by exact candidate and contract/dependency basis
    inquiries = {}  # scoped experiment facts and defeasible hypotheses, never correctness verdicts
    replies = {}  # each function's last reply that parsed: rejected when the function is reissued
    observed_proposals = {}  # earlier executable snapshots, available for fresh comparison within this line
    reply_rounds = {}  # a terminal observation can attach only to its own attempt
    measured = {}  # each function's last play folder that measured it; None when its last fill went unmeasured
    junctions = {}  # each play folder's junction records
    waits = {}  # the last play's waiting hand-backs: {function: [the owners of the tests it reports]}
    for name in contract.call_order(seated):
        code, reopened, _ = contract.reissue(seated, name)
        if code not in ("reissued", "unwritten"):
            continue
        basis = contract.contract_digest(reopened)
        rejected = repair_memory.rejected_candidates(memories.get(name), basis)
        if rejected:
            diagnosis = repair_memory.recall(memories[name], basis, rejected[-1])
            if diagnosis is not None:
                repairs[name] = {**diagnosis, "basis": basis, "rejected": rejected, "restored": True}

    def save_learning():
        learning_path.write_text(json.dumps(learned, indent=1, ensure_ascii=False))
        (out / "learning-events.json").write_text(json.dumps(learning_events, indent=1, ensure_ascii=False))

    expression_retries = {}
    spent_expression_retries = set()

    cause = {"step": "initial"}  # why the next play is being made, set by the branch that chose it

    def hold_entry(index, path, excluded, replay_of, previous):
        """Capture the state the line holds before this round. Returns the receipt, or None when it cannot be made."""
        open_findings = {
            name: {
                "ending": held["handback"]["ending"],
                "decision": held["handback"].get("decision"),
                "observations": held["observations"],
                "round": Path(held["round"]).name,
                "snapshot_digest": held["snapshot_digest"],
            }
            for name, held in evidence.items()
            if previous is not None and held["round"] == str(previous) and name not in excluded
        }
        action = dict(cause)
        cause.clear()
        cause["step"] = "unrecorded"
        try:
            return round_entry(
                index, path, excluded=excluded, replay_of=replay_of, action=action, learned=learned, repairs=repairs,
                findings=open_findings, model_key=model_key, contract_writer=contract_writer,
            )
        except (ValueError, TypeError) as exc:
            print(f"line: round entry not recorded: {type(exc).__name__}: {exc}", file=sys.stderr)
            return None

    def save_entry(index, receipt):
        """Write the held receipt beside the round, after the play has created its folder, even if the play was
        interrupted. A receipt that cannot be written leaves the round without one: its entry is then unrecorded."""
        if receipt is None:
            return
        try:
            (out / f"round_{index:02d}").mkdir(parents=True, exist_ok=True)
            (out / f"round_{index:02d}" / "entry.json").write_text(json.dumps(receipt, indent=1, ensure_ascii=False, allow_nan=False))
        except (OSError, ValueError) as exc:
            print(f"line: round entry not recorded: {type(exc).__name__}: {exc}", file=sys.stderr)

    def play(path, excluded, replay_of=None):
        nonlocal folder, count
        held_entry = hold_entry(count, path, excluded, replay_of, folder)
        folder = out / f"round_{count:02d}"
        count += 1
        try:
            result = contract.play(
                Path(path),
                folder,
                model_key,
                chat=chat,
                runner=runner,
                contract_writer=contract_writer,
                admission="local-harness",
                excluded=excluded,
                repairs=repairs,
                learning_memory=learned,
                learning_budget=learning_budget,
                compact_writer=repair_render == "compact",
                source_expressions=source_expressions,
                **({"expression_retries": dict(expression_retries)} if expression_retries else {}),
            )
        finally:
            save_entry(count - 1, held_entry)
        expression_retries.clear()
        if replay_of:
            result["replay_of"] = replay_of
            (folder / "play.json").write_text(json.dumps(result, indent=1))
        touched = {skipped.partition("@")[2] for skipped in result.get("skipped") or []}
        source_failures, source_histories, source_calls = {}, {}, {}
        calls = folder / "calls.jsonl"
        expression_rejected = False
        if calls.exists():
            for row in calls.read_text().splitlines():
                entry = json.loads(row)
                name = entry["qualname"]
                touched.add(name)
                expression = _expression_rejection(entry, folder)
                if expression is not None:
                    basis, candidate, diagnosis = expression
                    memories[name] = repair_memory.remember(memories.get(name), basis, candidate, diagnosis)
                    expression_rejected = True
                if isinstance(entry.get("source_repair"), dict):
                    source_calls[name] = entry
                if isinstance(entry.get("prior_source_repair"), dict):
                    source_failures[name] = entry["prior_source_repair"]
                    if name not in source_histories and name in source_calls:
                        from . import writer_source

                        prior = writer_source.prior_history_row(source_calls[name], source_failures[name], folder.name, name)
                        if prior is not None:
                            source_histories[name] = [prior]
                if isinstance(entry.get("source_basis"), str):
                    from . import writer_source

                    current = writer_source.history_row(entry, entry["source_basis"], name)
                    if current is not None:
                        source_histories.setdefault(name, []).append(current)
                try:
                    parsed = _writer_reply(entry)
                    repair_memory.candidate_key(parsed)
                    replies[entry["qualname"]] = parsed
                    reply_rounds[entry["qualname"]] = str(folder)
                except (KeyError, TypeError, ValueError):
                    continue
        if expression_rejected:
            (out / "repair-memory.json").write_text(json.dumps(memories, indent=1, ensure_ascii=False))
        ran = set((result.get("detective") or {}).get("functions") or {})
        junctions[folder] = result.get("junction") or {}
        measured.update({name: folder for name in ran} | {name: None for name in touched - ran})
        snapshot = folder / "contract.json"
        unit = json.loads(snapshot.read_text()) if snapshot.exists() else {}
        snapshot_digest = contract.contract_digest(unit)
        public_findings = {}
        if public_checks:
            receipt = _public_check_run(folder, unit, snapshot_digest, result, public_checks)
            (folder / "semantic-checks.json").write_text(json.dumps(receipt, indent=1, ensure_ascii=False))
            public_observations.append(receipt)
            public_findings = _public_findings(public_checks, receipt)
        for name, read in junctions[folder].items():
            for observed in read.get("records", []):
                if not isinstance(observed, dict):
                    continue
                judged = read.get("judged", {}).get(observed.get("id"), {})
                verdict = judged.get("verdict", "") if isinstance(judged, dict) else ""
                if not isinstance(verdict, str) or verdict != "entailed" and not verdict.startswith("contradicts:"):
                    continue
                retained = learning.retain(learned, unit, name, observed, origin={"kind": "junction", "round": str(folder), "pin_digest": read.get("pin_digest")})
                updated = learning.validate(retained["memory"])
                learned.clear()
                learned.update(updated)
                learning_events.append({"function": name, "record": observed, **{key: value for key, value in retained.items() if key != "memory"}})
        save_learning()
        backs = {name: evidence[name] for name in excluded if name in evidence}
        learning_checks = (result.get("learning") or {}).get("checks", {})
        learning_bases = (result.get("learning") or {}).get("check_bases", {})
        grouped = {}
        for row in (folder / "handbacks.jsonl").read_text().splitlines():
            handback = json.loads(row)
            if handback["function"] not in excluded:
                grouped.setdefault(handback["function"], []).append(handback)
        for name, findings in public_findings.items():
            if name not in excluded and name not in grouped:
                grouped[name] = [{"function": name, "ending": INTENT_CONTRADICTS,
                                  "evidence": {"public": findings},
                                  "receivers": decisions.handback_receivers(INTENT_CONTRADICTS)}]
        for name, found in grouped.items():
            handback = contract._first_handback(found)
            node = contract._find(unit, name)[0] if unit else None
            driven = result.get("detective", {})
            runs = driven.get("functions", {}).get(name, {}).get("runs", [])
            terminal = runs[-1] if runs else {}
            observations = {key: terminal[key] for key in ("failing_tests", "errored_tests", "load_failed") if key in terminal}
            backs[name] = {"handback": handback, "contract_entry": node, "round": str(folder), "observations": observations,
                           "snapshot_digest": snapshot_digest}
            if name in public_findings:
                backs[name]["public_findings"] = public_findings[name]
            if name in learning_checks:
                backs[name]["fresh_learning_check"] = learning_checks[name]
            if name in learning_bases:
                backs[name]["learning_check_basis"] = learning_bases[name]
            native_repeat = result.get("native_repeats", {}).get(name)
            if native_repeat is not None:
                backs[name]["native_repeat"] = native_repeat
            if name in source_failures:
                backs[name]["source_repair"] = source_failures[name]
            if name in source_histories:
                backs[name]["source_history"] = source_histories[name]
            if len(found) > 1:
                backs[name]["handbacks"] = found
        evidence.update(backs)
        records = []
        for name, entry in backs.items():
            handback = entry["handback"]
            # Keep the decision and observations, omitting run-specific doctor timestamps and durations.
            doctor = handback.get("doctor") or {}
            stable = {
                "decision": handback.get("decision"),
                "doctor": {color: doctor[color].get("code") for color in ("green", "red", "yellow") if isinstance(doctor.get(color), dict)},
                "observations": entry["observations"],
                "contract_entry": entry["contract_entry"],
            }
            call = handback.get("evidence") or {}
            stable["call"] = {key: call[key] for key in ("reply", "fill", "transport") if key in call}
            if "learning" in call:
                stable["learning"] = call["learning"]
            if "public_findings" in entry:
                stable["public_findings"] = entry["public_findings"]
            read = [h.get("evidence") for h in entry.get("handbacks", [handback]) if str(h.get("ending", "")).startswith("intent:")]
            if read:
                stable["junction"] = read  # the witnesses the junction read: the same ones again are no new evidence
            basis = json.dumps(stable, ensure_ascii=False, sort_keys=True).replace(str(folder.resolve()), "<round>").replace(str(folder), "<round>")
            records.append({"function": name, "ending": handback["ending"], "evidence": hashlib.sha256(basis.encode()).hexdigest()})
        # Detective audits each function over the whole test file. A function that reports only tests another
        # handed-back function owns (authored or derived) waits on that owner, which is repaired first.
        # This orders repairs and preserves every Detective hand-back and its target.
        test_file = f"tests/test_{Path(unit.get('path', '')).stem}.py"
        reported = {
            name: {test_id(test) for key in ("failing_tests", "errored_tests") for test in entry["observations"].get(key, ())}
            for name, entry in backs.items()
        }
        owned = {name: {f"{test_file}::{test}" for test in test_names(entry["contract_entry"])} for name, entry in backs.items()}
        waits.clear()
        waits.update(waiting_on(reported, owned))
        records = repair_order(records, contract.call_order(unit) if unit else [], set(waits))
        return {"played": str(folder), "contract": str(snapshot if snapshot.exists() else path), "done": result["done"] and not records, "handbacks": records}

    def candidate_source(node, name):
        if not node or node.get("code") is None:
            return None
        status, definition = contract._function_def(node, name)
        if status != "ok":
            return None
        # The contract's prose is already in both requests. Show the code under it.
        if len(definition.body) > 1:
            definition.body = definition.body[1:]
        return ast.unparse(ast.fix_missing_locations(definition))

    def receive(handback):
        if handback["ending"] == "transport":
            return "machine_wrong"
        if handback["ending"] in ("judge:cannot_tell", "no_remaining_choices", "context_over_capacity", "call_refused:context_over_capacity"):
            return "cannot_tell"
        entry = evidence[handback["function"]]
        node = entry["contract_entry"] or {}
        authored = node.get("doc") or {}
        tests = node.get("intent_test") or {}
        shown = {
            "question": "Classify the cause of this hand-back using the stated intent, failing tests, and current code.",
            "ending": handback["ending"],
            "observations": entry["observations"],
            "intent": authored.get("prose"),
            "intent_tests": tests.get("source"),
            "current_code": candidate_source(node, handback["function"]),
            "detective_decision": entry["handback"].get("decision"),
            "doctor": entry["handback"].get("doctor"),
            "decision_meanings": {
                "code_wrong": "The current code violates the stated intent or its matching tests, and a different implementation can satisfy them.",
                "contract_wrong": "The tests or contract contradict stated intent, or the contract provides no way to express it. A failing test alone does not imply this.",
                "machine_wrong": "The evidence identifies a runtime or tool fault independent of the code and contract.",
                "cannot_tell": "The evidence does not distinguish the causes.",
            },
        }
        result = invoke(seat, {"record": json.dumps(shown, ensure_ascii=False)}, {"decision": DECISIONS}, chat=chat)
        with (out / "receiver.jsonl").open("a") as log:
            log.write(json.dumps({"function": handback["function"], "result": result.to_dict()}, ensure_ascii=False) + "\n")
        return result.values.get("decision", "cannot_tell") if result.status == "admitted" else "cannot_tell"

    def route(handback):
        held = (evidence.get(handback["function"]) or {}).get("handback") or {}
        call = held.get("evidence") or {}
        if isinstance(call, dict) and call.get("automatic_expression_retry"):
            ending = handback["ending"]
            if ending == "writer_expression:contradicts":
                return "code_wrong"
            if ending != "learning:contradicts":
                return f"escalate:{ending}"
        routed = route_handback(handback["ending"], held.get("decision"))
        if routed.startswith("escalate:measurement:"):
            return routed
        if handback["ending"] == REPLY_BUDGET and inquiry_budget:
            return "investigate"
        return routed

    def at_ceiling(name):
        node = contract._find(seated, name)[0]
        return ceiling_why((node or {}).get("ast_template"))

    def next_step(decision, current, history, replays, limit):
        if current["ending"] in ("context_over_capacity", "call_refused:context_over_capacity"):
            return "escalate:context_over_capacity"
        step = decisions.receiver_next(decision, current, history, replays, limit)
        if current["ending"] == INTENT_UNCHECKED and step == "escalate:second_machine_fault":
            return "escalate:intent_unchecked"  # the judge left no verdict again, after the unit's one replay
        return "escalate:contract_wrong" if step == "revise" else step

    def reissue(path, name):
        if not name:
            return "refused:unit_scope"
        entry = evidence[name]
        handback = entry["handback"]
        incomplete = handback["ending"] == REPLY_BUDGET
        contradictions = [h for h in entry.get("handbacks", [handback]) if h.get("ending") == decisions.INTENT_CONTRADICTS]
        played_unit = json.loads(Path(path).read_text())
        current = with_derived(played_unit, name, [(h.get("evidence") or {}).get("derived") for h in contradictions])
        code, updated, _detail = contract.reissue(current, name)
        if code not in ("reissued", "unwritten"):
            return f"refused:{code}"
        basis = contract.contract_digest(updated)
        previous = repairs.get(name, {})
        previous_rejected = previous.get("rejected", []) if previous.get("basis") == basis else []
        retained = repair_memory.rejected_candidates(memories.get(name), basis)
        rejected = list({repair_memory.candidate_key(item): item for item in [*previous_rejected, *retained]}.values())
        node = entry["contract_entry"] or {}
        call = handback.get("evidence") or {}
        failed = isinstance(call, dict) and any(key in call for key in ("fill", "transport", "reply"))
        repair = {
            "judgment": "representation_incomplete" if incomplete else "code_wrong",
            "ending": handback["ending"],
            "decision": handback.get("decision"),
            "observations": entry["observations"],
            "prior_code": candidate_source(node, name),
            "instruction": "Correct the rejected implementation in the open AST cells. Use the authored intent tests "
                           "to check your replacement. Return a different implementation that satisfies the contract.",
            # The call's own record, without the request it sent: a reissue never carries the previous prompt.
            **({"fill_failure": {key: value for key, value in call.items() if key not in ("request", "prior_source_repair")}} if failed else {}),
            **({"witnesses": [witness(h) for h in contradictions if "record" in (h.get("evidence") or {})]} if contradictions else {}),
            "basis": basis,
            "rejected": rejected,
        }
        semantic_action = None
        if entry.get("public_findings"):
            repair["public_checks"] = entry["public_findings"]
            semantic_action = "repair"
            primary = repair["public_checks"][0]
            repair["instruction"] = (
                f"Repair the checked contradiction at {primary['assertion']['call']}. "
                "Preserve the other applicable checks in the contract."
            )
            semantic_decisions.append({"function": name, "round": entry["round"], "decision": {
                "code": "semantic_public:contradicts", "action": semantic_action, "basis": basis,
                "first_check": primary["test"], "findings": repair["public_checks"],
            }})
        source_repair = entry.get("source_repair")
        if isinstance(source_repair, dict) and source_repair.get("basis") == basis:
            repair["source_repair"] = source_repair
        if previous.get("source_history") or entry.get("source_history"):
            from . import writer_source

            history = writer_source.merge_history(previous.get("source_history", ()), entry.get("source_history", ()), basis, name)
            if history:
                repair["source_history"] = history
        if incomplete:
            repair["instruction"] = "The AST reply exhausted its representation budget. Investigate a compact executable candidate under the unchanged contract; the partial representation is not a rejected implementation."
        prior = replies.pop(name, None)
        exact_basis = contract.contract_digest(played_unit) == entry["snapshot_digest"]
        learned_check = call.get("learning") if isinstance(call, dict) else None
        prefill_rejection = handback["ending"] == "learning:contradicts"
        if prefill_rejection:
            source_basis = entry.get("learning_check_basis")
            checked = entry.get("fresh_learning_check")
            prior = _checked_proposal_reply(call, checked) if isinstance(checked, dict) else None
            learned_check = (
                learning.recheck_proposal(learned, source_basis, updated, name, prior, checked)
                if exact_basis and isinstance(source_basis, dict) and isinstance(prior, dict)
                else None
            )
            if "fill_failure" in repair:
                repair["fill_failure"].pop("learning", None)
            if learned_check is not None and learned_check["status"] == "contradicts":
                proposal = learning.proposal_points(updated, name, prior, learned_check)
                if proposal is not None:
                    earlier = observed_proposals.get(name)
                    if earlier is not None:
                        comparison = learning.compare_proposal(updated, name, proposal, *earlier)
                        if comparison is not None:
                            proposal["comparison"] = comparison
                    repair["proposal_points"] = proposal
            else:
                repair["origin"] = {"ending": handback["ending"], "evidence_round": entry["round"]}
                repair["ending"] = "learning:scope_unchecked"
                repair["judgment"] = "unchecked_on_current_basis"
                repair["instruction"] = "Propose an implementation for the current contract. Its current evidence determines which points need repair."
                prior = None
        if isinstance(learned_check, dict):
            repair["learning_check"] = learned_check
            learned_witnesses = [
                witness({"evidence": {"record": checked.get("record"), "judged": checked.get("judgment")}})
                for checked in learned_check.get("checks", []) if checked.get("status") == "contradicts"
            ]
            if learned_witnesses:
                repair["witnesses"] = repair.get("witnesses", []) + learned_witnesses
        repairs[name] = repair
        template = node.get("ast_template", {})
        if incomplete:
            prior = None  # discard a cached partial representation without assigning a behavior judgment
        options = template.get("choices", {})
        if not incomplete and not prefill_rejection and prior is None and len(options) == 1 and not template.get("holes"):
            slot, labels = next(iter(options.items()))
            for label in labels:
                candidate = {slot: label}
                status, cells = decisions.expand_ast_template(node["ast_template"], candidate)
                if status == "expanded" and all(repair_memory.candidate_key(value) == repair_memory.candidate_key(node.get(key)) for key, value in cells.items()):
                    prior = {"choices": candidate}
                    break
        if exact_basis and prior is not None and repair_memory.candidate_key(prior) not in {repair_memory.candidate_key(old) for old in repair["rejected"]}:
            repair["rejected"].append(prior)
        observations = repair["observations"]
        if repair["judgment"] == "code_wrong" and handback["ending"] != REPEATED and isinstance(observations, dict):
            origin = {"kind": "reissue", "round": entry["round"], "ending": handback["ending"], "candidate": prior}
            if exact_basis and prior is not None and node.get("code") is not None:
                # A deferred or replayed function may be measured after its write.
                _, played_basis, _ = contract.reissue(played_unit, name)
                filled, refilled = contract.fill(played_basis, name, prior)
                if filled == "filled" and contract.contract_digest(refilled) == entry["snapshot_digest"]:
                    origin["basis"] = contract.contract_digest(played_basis)
                    observed_proposals[name] = played_unit, prior, entry["round"]
            test_rerun, observed_witnesses, resolved_calls = _observe_repair_failure(
                entry["round"], played_unit, name, prior if "basis" in origin else None, observations,
            )
            if test_rerun:
                repair["test_rerun"] = test_rerun
                conflicts = [row for row in test_rerun.get("calls", ()) if row.get("verdict") == "spec_conflict"]
                if conflicts:
                    entry["handback"] = {"function": name, "ending": INTENT_SPEC_CONFLICT,
                                         "evidence": {"conflicts": conflicts},
                                         "receivers": decisions.handback_receivers(INTENT_SPEC_CONFLICT)}
                    return f"refused:{INTENT_SPEC_CONFLICT}"
            if observed_witnesses:
                repair["witnesses"] = repair.get("witnesses", []) + observed_witnesses
            if test_rerun:
                learning_events.extend(_retain_reissue_calls(learned, played_unit, name, origin, test_rerun, resolved_calls))
                save_learning()
                checked = entry.get("fresh_learning_check")
                if checked is not None and origin.get("basis") == basis:
                    from . import revision_evidence

                    revision = revision_evidence.compare(learned, played_unit, name, basis, prior, entry["round"],
                                                         checked, learning_events)
                    if revision is not None:
                        from . import semantic_continuation

                        semantic = semantic_continuation.module_repair(revision)
                        semantic_decisions.append({
                            "function": name, "round": entry["round"], "decision": semantic,
                        })
                        if semantic["action"] == "repair":
                            semantic_action = "repair"
                            repair["instruction"] = (
                                "Preserve the checked behavior at the corrected call. Repair the remaining "
                                "contradiction in the open cells under the confirmed contract."
                            )
                        repair["revision_evidence"] = revision
        # Repetition is a new event, not a replacement for why that candidate failed.
        # Clearing this target leaves dependencies, premises and template in the identity.
        diagnosis = None
        if exact_basis and prior is not None:
            diagnosis = repair_memory.recall(memories.get(name), basis, prior)
            substantive = {**repair, "evidence_round": entry["round"]}
            memories[name] = repair_memory.remember(memories.get(name), basis, prior, substantive)
        if repair["ending"] == REPEATED and diagnosis is not None:
            repair["diagnosis"] = diagnosis
            if diagnosis.get("public_checks"):
                repair["public_checks"] = diagnosis["public_checks"]
            repeat = entry.get("native_repeat")
            if (not source_expressions and repeat is not None and repeat["round"] == entry["round"]
                    and repeat["candidate_key"] == repair_memory.candidate_key(prior)):
                from . import (
                    revision_evidence,
                    semantic_continuation,
                    writer_expression,
                )

                previous_revision = revision_evidence.display(previous, name) if previous.get("basis") == basis else None
                retry = writer_expression.retry_after_repeat(repeat, repair, diagnosis, learning_events, name, previous_revision)
                decision = semantic_continuation.module_construction(repeat, basis, retry, spent_expression_retries)
                construction_decisions.append({"function": name, "round": entry["round"], "decision": decision})
                if decision["action"] == "construct":
                    assert retry is not None
                    spent_expression_retries.add(decision["wire"])
                    expression_retries[name] = retry
        (out / "repair-memory.json").write_text(json.dumps(memories, indent=1, ensure_ascii=False))
        if inquiry_budget and semantic_action is None:
            from .inquiry import investigate

            def remember_rejection(candidate_reply, checked, provenance=None):
                key = repair_memory.candidate_key(candidate_reply)
                if key not in {repair_memory.candidate_key(old) for old in repair["rejected"]}:
                    repair["rejected"].append(candidate_reply)
                witnesses = [witness({"evidence": {"record": row.get("record"), "judged": row.get("judgment")}})
                             for row in checked.get("checks", []) if row.get("status") == "contradicts"]
                candidate_diagnosis = {"judgment": "code_wrong", "ending": "learning:contradicts", "learning_check": checked,
                                       "witnesses": witnesses, "evidence_round": str(out / f"inquiry_{count:02d}"),
                                       **({"provenance": provenance} if provenance is not None else {})}
                memories[name] = repair_memory.remember(memories.get(name), basis, candidate_reply, candidate_diagnosis)
                repair["learning_check"] = checked
                proposal = learning.proposal_points(updated, name, candidate_reply, checked)
                if proposal is not None:
                    repair["proposal_points"] = proposal
                repair["witnesses"] = repair.get("witnesses", []) + witnesses
                (out / "repair-memory.json").write_text(json.dumps(memories, indent=1, ensure_ascii=False))

            inquiry_repair = contract._without_source_history(repair)
            inquiry_points = learning.proposal_context(repair, contract.contract_digest(updated), name)
            if inquiry_points is not None:
                inquiry_repair["proposal_points"] = inquiry_points
            inquiry = investigate(
                updated, name, inquiry_repair, out / f"inquiry_{count:02d}", model_key,
                chat=chat, budget=inquiry_budget, memory=inquiries.get(name), learning_memory=learned,
            )
            inquiries[name] = inquiry
            repair["inquiry"] = {key: inquiry[key] for key in ("status", "basis", "knowledge", "residuals", "learning_feedback") if key in inquiry}
            # This is the just-completed invocation, never restored learning authority.
            fresh_rejections = inquiry.get("learning", {}).get("rejected", [])
            for rejected in fresh_rejections:
                remember_rejection(rejected["reply"], rejected["result"], rejected["provenance"])
            from .learning_inquiry import harvest

            harvested = harvest(learned, updated, name, inquiry)
            updated_learning = learning.validate(harvested["memory"])
            learned.clear()
            learned.update(updated_learning)
            learning_events.extend(harvested["events"])
            save_learning()
            from .inquiry_candidate import feedback, select

            candidate = select(updated, name, inquiry, rejected=repair["rejected"])
            candidate["learning_rejections"] = fresh_rejections
            repair["inquiry"]["construction_feedback"] = feedback(candidate)
            if candidate["status"] == "proposed":
                checked = learning.check(learned, updated, name, candidate["reply"])
                candidate["learning"] = checked
                candidate["disposition"] = "rejected_by_learning" if checked["status"] == "contradicts" else "proposed_for_play"
                if checked["status"] == "contradicts":
                    remember_rejection(candidate["reply"], checked, candidate["provenance"])
                else:
                    updated = candidate["contract"]
                    replies[name] = candidate["reply"]
                    reply_rounds[name] = str(out / f"round_{count:02d}")
            elif fresh_rejections:
                candidate["disposition"] = "rejected_by_learning"
            if incomplete and candidate.get("disposition") == "rejected_by_learning":
                # Only a fresh check of actual code licenses this repair; truncated text remains origin evidence.
                repair["origin"] = {"ending": repair["ending"], "judgment": repair["judgment"], "evidence_round": entry["round"]}
                repair["judgment"] = "code_wrong"
                repair["ending"] = "learning:contradicts"
                repair["instruction"] = (
                    "The executable inquiry candidate contradicts the checked witnesses. Use those witnesses to write "
                    "a different implementation in the open AST cells under the unchanged contract. The earlier "
                    "truncated AST reply was incomplete representation, not rejected code."
                )
                candidate["continuation"] = "writer:learning:contradicts"
            (out / f"inquiry_{count:02d}" / "candidate.json").write_text(json.dumps(candidate, indent=1, ensure_ascii=False))
            if incomplete and candidate.get("disposition") not in ("proposed_for_play", "rejected_by_learning"):
                return "refused:inquiry:no_candidate"
        if repair_render not in ("record", "compact"):  # plain-text renderers attach their prompt to the full record
            holes = template.get("holes") or {}
            extra: dict = {}
            if repair_render == "prompt":
                explained = diagnosis if repair["ending"] == REPEATED and diagnosis is not None else repair
                observations = explained.get("observations") or {}
                observations = observations if isinstance(observations, dict) else {}
                failing = []
                for key in ("failing_tests", "errored_tests"):
                    observed_tests = observations.get(key)
                    if isinstance(observed_tests, list):
                        failing.extend(test for test in observed_tests if isinstance(test, str))
                test_rerun = explained.get("test_rerun")
                extra = {
                    "scopes": contract._hole_scopes(current, name),
                    "failures": (
                        (test_rerun["status"], test_rerun["tests"]) if isinstance(test_rerun, dict)
                        else rerun_failures(explained.get("evidence_round", entry["round"]), current, failing) if failing else None
                    ),
                    "sources": _test_sources(contract._find(current, name)[0]),
                }
            repairs[name] = {**repair, "prompt": repair_prompt(repair, holes, repair_render, **extra)}
        revised = out / f"reissue_{count:02d}.json"
        revised.write_text(json.dumps(updated, indent=1, ensure_ascii=False))
        cause.clear()
        cause.update({"step": "reissue", "function": name, "ending": handback["ending"], "judgment": repair["judgment"], "basis": basis})
        if semantic_action is not None:
            cause["semantic_action"] = semantic_action
        return str(revised)

    def replay(played, excluded):
        cause.clear()
        cause.update({"step": "replay", "of": played})
        snapshot = Path(played) / "contract.json"
        return play(str(snapshot if snapshot.exists() else source), excluded, replay_of=played)

    result = run_line(
        str(source), mode, ceiling, play, receive, next_step, None, reissue, replay,
        route=route, callees=nesting, ceiling_why=at_ceiling, waits_on=lambda handback: waits.get(handback["function"], ()),
    )
    result["played"] = str(folder)
    result["contract_writer"] = contract_writer
    result["learning_memory"] = str(learning_path)
    result["learning_events"] = learning_events
    if semantic_decisions:
        result["semantic_decisions"] = semantic_decisions
    if construction_decisions:
        result["construction_decisions"] = construction_decisions
    if public_checks:
        result["semantic_checks"] = public_observations
    result["sandbox"] = detective.sandbox_state()
    writer = [contract_writer or "contract_author"]
    receivers = {}
    for escalation in result["escalated"]:
        entry = evidence.get(escalation["function"])
        if entry:
            escalation.update(without_request(entry))
        escalation["receivers"] = escalation_receivers(escalation["why"], (entry or {}).get("handback", {}).get("receivers"), writer, receivers)
        receivers[escalation["function"]] = escalation["receivers"]

    snapshot = folder / "contract.json" if folder is not None else None
    final = json.loads(snapshot.read_text()) if snapshot is not None and snapshot.exists() else {}
    public_pending = seated.get(contract.PUBLIC_AUTHORITY_PENDING, final.get(contract.PUBLIC_AUTHORITY_PENDING))
    if public_pending is not None:
        result[contract.PUBLIC_AUTHORITY_PENDING] = public_pending
    latest = {name: junctions[place][name] for name, place in measured.items() if place is not None and name in junctions.get(place, {})}
    result["completeness"] = completeness_map(final, measured, latest)
    # Retain terminal observations too. Without a code_wrong judgment they remain
    # evidence for a future investigation and never exclude a candidate.
    for name, candidate in replies.items():
        entry = evidence.get(name)
        if not entry or entry["round"] != reply_rounds.get(name):
            continue
        code, reopened, _ = contract.reissue(final, name)
        if code not in ("reissued", "unwritten"):
            continue
        held = entry["handback"]
        record = {"ending": held["ending"], "observations": entry["observations"],
                  "handback": held, "evidence_round": entry["round"]}
        basis = contract.contract_digest(reopened)
        if repair_memory.recall(memories.get(name), basis, candidate) is None:
            memories[name] = repair_memory.remember(memories.get(name), basis, candidate, record)
    (out / "repair-memory.json").write_text(json.dumps(memories, indent=1, ensure_ascii=False))
    if any(entry["open_questions"] for entry in result["completeness"].values()):
        from . import answer

        asked = answer.questions(final, str(snapshot), latest)
        path = out / "questions.json"
        path.write_text(json.dumps(asked, indent=1, ensure_ascii=False))
        result.update({"outcome": "questions", "questions": str(path), "contract": str(snapshot)})
    elif result["outcome"] == "done" and public_pending is not None:
        result.update(outcome="unresolved", contract=str(snapshot))
    elif result["outcome"] == "done" and public_checks and (
        not public_observations or not public_checks_complete(public_observations[-1])
    ):
        result.update(outcome="unresolved", contract=str(snapshot), semantic_pending="semantic_public:observation_incomplete")
    elif result["outcome"] == "done" and folder is not None:
        checked = admission.admit(folder, target, model_key)
        result["admission"] = checked
        if checked["outcome"] != ("checked" if target is None else "admitted"):
            result["outcome"] = "admission_failed"
        elif taste:
            from .taste_run import run_taste

            result["taste"] = run_taste(folder, out / "taste", model_key, chat=chat, runner=runner, target=target)
            result["selected"] = result["taste"].get("selected", str(folder))
    (out / "line.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
    return result


# ── DO THIS ──────────────────────────────────────────────────────────────────────────────────────────────────────────


def _escalation_steps(escalation: dict, run: str, snapshot: str) -> list:
    """The lines one escalated function adds to DO THIS (pure): its why, who runs the next step, and the step. A revision
    or a rerun starts from ``snapshot``, the last play's filled contract, so every function that stays keeps its cells."""
    function, why = escalation.get("function") or "(the unit)", str(escalation.get("why"))
    who = ", ".join(escalation.get("receivers") or ["founder"])
    from .premises import NOT_INDEPENDENT, UNATTESTED

    line = "uv run uroboros line NEXT.json --out NEW_RUN"
    # Never the means for the author to confirm itself (docs/ARCHITECTURE.md, item 6, "Who may confirm").
    independent = "a confirmer independent of the premises' author (a person, or a model call other than the one that wrote them)"
    flags = "--confirm --by WHO --kind person|model [--model M] --call ID"
    confirm = f"{independent} runs uv run uroboros premises NEXT.json {flags}"
    if why.startswith("measurement:"):
        who = "Detective"
        preserved = f"keep the candidate in {snapshot}; read the exact instrument hand-back in {run}/line.json"
        if why.startswith(("measurement:invalid_record:", "measurement:unavailable_record:")):
            step = f"repair the missing or inconsistent measurement record at the Detective adapter boundary; {preserved}"
        elif why.endswith(":execution_budget"):
            step = f"inspect the execution and its allowance before re-measuring; Detective supplied no automatic remedy command for execution_budget; {preserved}"
        else:
            step = f"resolve Detective's named measurement cause before re-measuring the same candidate; {preserved}"
    elif why == DECOMPOSE:
        step = f"split its hole into smaller functions in the form; uv run uroboros seat FORM.json --out NEXT.json --revises {snapshot}; {line}"
    elif why in (PREMISES_UNCONFIRMED, NOT_INDEPENDENT):
        before = "its premises were confirmed in the call that wrote them, which cannot confirm what it wrote; " if why == NOT_INDEPENDENT else ""
        step = f"{before}{independent} reads its premises in plain words, uv run uroboros premises {snapshot}, and confirms them: uv run uroboros premises {snapshot} {flags} --out NEXT.json; {line}"
    elif why == UNATTESTED:
        step = f"its premises do not record their author, or their confirmation its confirmer ({run}/line.json says which): record the author in the form (authored); uv run uroboros seat FORM.json --out NEXT.json --revises {snapshot}; {confirm}; {line}"
    elif why == PREMISES_MISSING or why.startswith(_PREMISES):
        step = f"write its premises in the form, with their author (authored); uv run uroboros seat FORM.json --out NEXT.json --revises {snapshot}; {confirm}; {line}"
    elif why == INTENT_SPEC_CONFLICT:
        step = f"two of its premises decide different outcomes at one witness (its hand-back in {run}/line.json names them): correct them in the form; uv run uroboros seat FORM.json --out NEXT.json --revises {snapshot}; {confirm}; {line}"
    elif why in ("contract_wrong", "context_over_capacity"):
        step = f"revise its contract in the form; uv run uroboros seat FORM.json --out NEXT.json --revises {snapshot}; {line}"
    elif why == REPLY_BUDGET:
        step = f"give it a larger reply allowance: uv run uroboros --model PROFILE line {snapshot} --out NEW_RUN"
    elif why.startswith(BLOCKED_BY):
        who, step = "nobody yet", f"waits on {why[len(BLOCKED_BY):]}"
    else:
        step = f"read its hand-back in {run}/line.json (escalated: {function})"
    return [f"  - {function}: {why}", f"    who: {who}", f"    do:  {step}"]


def do_this(result: object) -> str:
    """The DO THIS block a line prints (pure): the outcome, who runs the next step, and the command.

    By outcome:
      questions         the teacher answers ``questions.json`` through the contract writer: an answers file
                        (``uroboros.answers/1``), then ``uroboros answer`` writes the next revision, and the line runs it;
                        any function escalated besides is listed after, as under ``escalated``;
      done              admitted: nothing to do; checked (no target): whoever holds admission places it;
      admission_failed  admission's own outcome, for whoever holds admission: ``admission.json`` names why;
      escalated         each escalated function: a hole to split or a contract fault goes to the contract writer
                        (re-seated with ``--revises`` the last play's filled snapshot), and so do premises: unconfirmed
                        ones, or ones confirmed in the call that wrote them, are read in plain words and confirmed
                        (``uroboros premises``) by a confirmer independent of their author, never the writer's own
                        call; ones with no author recorded have it recorded in the form; missing or uncompilable ones
                        are written in the form, and conflicting ones corrected, each then confirmed so; a spent reply
                        budget goes to a larger allowance from that snapshot, a blocked function waits on its callee,
                        and every other why goes to its receivers with its hand-back in ``line.json``;
      out_exists        a new ``--out``.
    Anything else, including a result that is not a dict: the outcome as given, for the founder. A ``sandbox`` state
    other than ``sandboxed`` is named on a line of its own: model code ran uncontained."""
    if not isinstance(result, dict):
        return "DO THIS: invalid\n  who: founder\n  do:  the line returned no record"
    block = _do_this(result)
    sandbox = result.get("sandbox")
    if sandbox is not None and sandbox != "sandboxed":
        block += f"\n  sandbox: {sandbox}: Detective ran the model's code without the operating-system sandbox"
    return block


def _do_this(result: dict) -> str:
    """``do_this`` for a result that is a dict, without its sandbox line."""
    outcome = str(result.get("outcome"))
    played = result.get("played")
    run = str(PurePosixPath(played).parent) if isinstance(played, str) and played != "None" else "RUN"
    contract = str(result.get("contract") or "CONTRACT")
    snapshot = f"{played}/contract.json" if isinstance(played, str) and played != "None" else contract
    writer = str(result.get("contract_writer") or "the contract author")
    escalated = [e for e in result.get("escalated") or [] if isinstance(e, dict)]
    if outcome == "unresolved" and result.get("public_authority_pending") is not None:
        return f"DO THIS: resolve the authored public attachment\n  who: {writer}\n  do:  read {run}/line.json"
    if outcome == "questions":
        questions = str(result.get("questions"))
        lines = [
            "DO THIS: answer the teacher's questions",
            f"  who: {writer}, for the person",
            f"  1. answer each question in {questions} in an answers file (uroboros.answers/1)",
            f"  2. uv run uroboros answer {contract} {questions} ANSWERS.json --out NEXT.json",
            "  3. uv run uroboros line NEXT.json --out NEW_RUN",
        ]
        others = [e for e in escalated if e.get("why") != "question"]
        if others:
            lines.append(f"  and {len(others)} function(s) escalated besides:")
            for escalation in others:
                lines += _escalation_steps(escalation, run, snapshot)
        return "\n".join(lines)
    if outcome == "done":
        placed = str((result.get("admission") or {}).get("outcome"))
        if placed == "admitted":
            return "DO THIS: nothing; admitted\n  who: nobody\n  do:  the target holds the admitted commit"
        selected = result.get("selected") or played
        return f"DO THIS: place the checked unit\n  who: admission\n  do:  uv run uroboros-admission admit {selected} --target REPO"
    if outcome == "admission_failed":
        placed = str((result.get("admission") or {}).get("outcome"))
        return f"DO THIS: admission refused the unit ({placed})\n  who: admission\n  do:  read {played}/admission.json"
    if outcome == "escalated":
        lines = [f"DO THIS: {len(escalated)} function(s) escalated"]
        for escalation in escalated:
            lines += _escalation_steps(escalation, run, snapshot)
        return "\n".join(lines)
    if outcome == "out_exists":
        return "DO THIS: choose a new run folder\n  who: you\n  do:  run the line again with a new --out"
    return f"DO THIS: {outcome}\n  who: founder\n  do:  read {run}/line.json"
