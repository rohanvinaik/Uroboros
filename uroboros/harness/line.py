"""uroboros.harness.line — the coding line's driver: one unit played until every function is done, escalated, or
waiting on the teacher.

Uroboros repeats the local AST fill and Detective verification where a typed hand-back warrants another pass.
``run_line`` consumes the checked results of its play, receiver and repair operations. Where the ending itself decides
the remedy (``route_handback``), the line follows it without asking a model: a contradiction the junction found, a
repeated fill, or model code that recursed without bound is reissued; a question for the teacher, a hole beyond the
model's reach or a spent reply budget goes up. The receiver decides only where the evidence is ambiguous. Code faults
reissue the affected function under the same contract, never while a function it calls is still handed back; when that
callee goes up, its dependents go up with it (``blocked_by:``). Contract faults return to the contract author. Machine
faults have a replay route. Abstention, repeated evidence and the configured bound preserve the remaining question.

Before any write call, a function whose premises are not confirmed independently of their author (missing,
unconfirmed, unattested, confirmed in the author's own call, or uncompilable) goes up to the contract author, and no model is called for the unit (``premises_unready``). When the final state
leaves a question for the teacher, the line writes ``questions.json`` and stops before admission. ``line.json`` carries
each function's completeness map, and ``do_this`` names the next command and who runs it. The terminal record is the
input to optional Git admission. See ``docs/ARCHITECTURE.md``.
"""

from __future__ import annotations

import re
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


def route_handback(ending: object, decision: object) -> str:
    """The step a hand-back's own ending decides, without a model (pure). ``ending`` is the hand-back's ending,
    ``decision`` Detective's last record for its function (the hand-back's ``decision``).

    Returns, in this order: ``ROUTES[ending]`` (``code_wrong``: ``intent:contradicts``, ``bad_reply:repeated``;
    ``machine_wrong``: ``intent:unchecked``; ``escalate:question``: ``intent:not_entailed``; ``escalate:<the
    ending>``: ``intent:cannot_tell``, ``intent:unread``, ``intent:spec_conflict``, ``premises:missing``,
    ``premises:unconfirmed``, ``reply_budget``, ``decompose``) · ``code_wrong`` for a fill refused for naming what its
    hole's scope does not hold (``SCOPE_REFUSED``) or not of its hole's declared result kind (``RESULT_REFUSED``) ·
    ``code_wrong`` for an observer failure in the model's code
    (``observer_fault`` names one of ``MODEL_OBSERVER_FAULTS``) · ``""``: the evidence is ambiguous, and the receiver
    decides."""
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
    """Who receives an escalation (pure): ``writer`` (the contract writer) for a contract fault, a request the window
    cannot hold, a question, a hole to split, or premises missing, unconfirmed, uncompilable or in conflict
    (``_WRITER_WHYS``, and every ``premises:`` why); the founder for a second machine fault; for
    ``blocked_by:<callee>``, whoever receives that callee's escalation (``earlier``, by function); else the receivers
    its hand-back was routed to (``handed_to``), the founder when it names none."""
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
          "escalate:<why>". Default: always "".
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
         - A function with an open hand-back, one of whose callees (or of the functions its hand-back waits on) is
           escalated, is escalated, why "blocked_by:<the first such callee, else the first such owner>", with no
           round; again until none is left (its own dependents follow it).
         - None open: stop.
         - mode "escalate": escalate the function of every open hand-back that waits on no open one, in order, why
           "mode"; the rest follow their owners as "blocked_by:<owner>" (any left after that, "mode"); stop.
      4. mode "local": h is the first open hand-back that waits on no open hand-back (the first open one when every
         one does). A hand-back that waits is never received, routed, reissued or escalated on its own account: the
         next play remeasures it once its owner is repaired, and it goes up behind its owner. The order is the
         caller's repair priority: the line's play puts each function after the functions it calls
         (``repair_order``), so a function is not reissued while a callee is still handed back.
         - r = route(h). "escalate:<why>": escalate the function, why <why>, with no round; go to 3. Anything other
           than "" or a decision of DECISIONS: escalate it, why "invalid_route"; go to 3.
         - When h's function already has `ceiling` recorded rounds, escalate it, why ceiling_why(function); go to 3.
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
            blocked = [(h["function"], blocked_by(h["function"], gone, callees) or next((o for o in waits_on(h) if o in gone), "")) for h in found]
            blocked = [(function, callee) for function, callee in blocked if callee]
            if not blocked:
                return found
            for function, callee in blocked:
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
        if routed and routed not in DECISIONS:
            escalate(function, "invalid_route")
            continue
        earlier = [r for r in rounds if r["function"] == function]
        if len(earlier) >= ceiling:
            escalate(function, ceiling_why(function))
            continue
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
    return {"call": record.get("call"), "observed": record.get("observed"), "expected": judged.get("expected"), "clause": judged.get("clause")}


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


def execute_line(source, out, model_key, mode, ceiling, *, contract_writer=None, target=None, chat=None, runner=None):
    """Run the production adapters and write the rounds, escalations, completeness map, and the questions or the
    optional placement result, to ``out/line.json``.

    Routing: ``route_handback`` over each hand-back's ending and Detective's record for its function; dependencies from
    the contract's nesting (``contract.callees``); ``ceiling_why`` over each function's template. A function with several
    hand-backs (its junction's) is routed by the first (``contract._first_handback``). A reissue merges each derived
    intent test its contradictions propose into the function's node (``with_derived``), and its repair record carries
    each witness (``witness``) and every reply rejected for the function, so the play refuses a repeat.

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

    from . import admission, contract, daemon, decisions, detective
    from .cassette import find_cassette
    from .run import invoke

    try:
        out.mkdir(parents=True)
    except FileExistsError:
        return {"outcome": "out_exists"}
    model = contract.MODELS[model_key]
    seat = daemon._seat(find_cassette("receiver"), model)
    try:
        seated = json.loads(Path(source).read_text())
    except (OSError, ValueError):
        seated = {}
    seated = seated if isinstance(seated, dict) else {}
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
    repairs = {}
    replies = {}  # each function's last reply that parsed: rejected when the function is reissued
    measured = {}  # each function's last play folder that measured it; None when its last fill went unmeasured
    junctions = {}  # each play folder's junction records
    waits = {}  # the last play's waiting hand-backs: {function: [the owners of the tests it reports]}

    def play(path, excluded, replay_of=None):
        nonlocal folder, count
        folder = out / f"round_{count:02d}"
        count += 1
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
        )
        if replay_of:
            result["replay_of"] = replay_of
            (folder / "play.json").write_text(json.dumps(result, indent=1))
        touched = {skipped.partition("@")[2] for skipped in result.get("skipped") or []}
        calls = folder / "calls.jsonl"
        if calls.exists():
            for row in calls.read_text().splitlines():
                entry = json.loads(row)
                touched.add(entry["qualname"])
                try:
                    replies[entry["qualname"]] = json.loads(entry.get("reply") or "")
                except ValueError:
                    continue
        ran = set((result.get("detective") or {}).get("functions") or {})
        junctions[folder] = result.get("junction") or {}
        measured.update({name: folder for name in ran} | {name: None for name in touched - ran})
        snapshot = folder / "contract.json"
        unit = json.loads(snapshot.read_text()) if snapshot.exists() else {}
        backs = {name: evidence[name] for name in excluded if name in evidence}
        grouped = {}
        for row in (folder / "handbacks.jsonl").read_text().splitlines():
            handback = json.loads(row)
            if handback["function"] not in excluded:
                grouped.setdefault(handback["function"], []).append(handback)
        for name, found in grouped.items():
            handback = contract._first_handback(found)
            node = contract._find(unit, name)[0] if unit else None
            driven = result.get("detective", {})
            runs = driven.get("functions", {}).get(name, {}).get("runs", [])
            terminal = runs[-1] if runs else {}
            observations = {key: terminal[key] for key in ("failing_tests", "errored_tests", "load_failed") if key in terminal}
            backs[name] = {"handback": handback, "contract_entry": node, "round": str(folder), "observations": observations}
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
        return route_handback(handback["ending"], held.get("decision"))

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
        contradictions = [h for h in entry.get("handbacks", [handback]) if h.get("ending") == decisions.INTENT_CONTRADICTS]
        current = with_derived(json.loads(Path(path).read_text()), name, [(h.get("evidence") or {}).get("derived") for h in contradictions])
        code, updated, _detail = contract.reissue(current, name)
        if code not in ("reissued", "unwritten"):
            return f"refused:{code}"
        node = entry["contract_entry"] or {}
        call = handback.get("evidence") or {}
        failed = isinstance(call, dict) and any(key in call for key in ("fill", "transport", "reply"))
        repair = {
            "judgment": "code_wrong",
            "ending": handback["ending"],
            "decision": handback.get("decision"),
            "observations": entry["observations"],
            "prior_code": candidate_source(node, name),
            "instruction": "Correct the rejected implementation in the open AST cells. Use the authored intent tests "
                           "to check your replacement. Return a different implementation that satisfies the contract.",
            # The call's own record, without the request it sent: a reissue never carries the previous prompt.
            **({"fill_failure": {key: value for key, value in call.items() if key != "request"}} if failed else {}),
            **({"witnesses": [witness(h) for h in contradictions]} if contradictions else {}),
            "rejected": repairs.get(name, {}).get("rejected", []),
        }
        repairs[name] = repair
        template = node.get("ast_template", {})
        prior = replies.pop(name, None)
        options = template.get("choices", {})
        if prior is None and len(options) == 1 and not template.get("holes"):
            slot, labels = next(iter(options.items()))
            for label in labels:
                candidate = {slot: label}
                status, cells = decisions.expand_ast_template(node["ast_template"], candidate)
                if status == "expanded" and all(value == node.get(key) for key, value in cells.items()):
                    prior = {"choices": candidate}
                    break
        if prior is not None and prior not in repair["rejected"]:
            repair["rejected"].append(prior)
        revised = out / f"reissue_{count:02d}.json"
        revised.write_text(json.dumps(updated, indent=1, ensure_ascii=False))
        return str(revised)

    def replay(played, excluded):
        snapshot = Path(played) / "contract.json"
        return play(str(snapshot if snapshot.exists() else source), excluded, replay_of=played)

    result = run_line(
        str(source), mode, ceiling, play, receive, next_step, None, reissue, replay,
        route=route, callees=nesting, ceiling_why=at_ceiling, waits_on=lambda handback: waits.get(handback["function"], ()),
    )
    result["played"] = str(folder)
    result["contract_writer"] = contract_writer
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
    latest = {name: junctions[place][name] for name, place in measured.items() if place is not None and name in junctions.get(place, {})}
    result["completeness"] = completeness_map(final, measured, latest)
    if any(entry["open_questions"] for entry in result["completeness"].values()):
        from . import answer

        asked = answer.questions(final, str(snapshot), latest)
        path = out / "questions.json"
        path.write_text(json.dumps(asked, indent=1, ensure_ascii=False))
        result.update({"outcome": "questions", "questions": str(path), "contract": str(snapshot)})
    elif result["outcome"] == "done":
        checked = admission.admit(folder, target, model_key)
        result["admission"] = checked
        if checked["outcome"] != ("checked" if target is None else "admitted"):
            result["outcome"] = "admission_failed"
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
    if why == DECOMPOSE:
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
        return f"DO THIS: place the checked unit\n  who: admission\n  do:  uv run uroboros-admission admit {played} --target REPO"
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
