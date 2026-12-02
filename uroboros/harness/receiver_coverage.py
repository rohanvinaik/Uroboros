"""Seat bounded ordinary receiver authority, without observing code or asking a model.

``prepare(prose, signatures, semantics, *, derived=None)`` returns ``code``
(``receiver_coverage:ready/open/bounded``), ``obligations`` and named ``limits``.
``ready`` means a relational slice is seated, not that the brief is covered.
Each obligation has a scoped standing, source, and (where applicable) exact
history/step witnesses. Histories are specifications, never observations of a
candidate. ``derived`` is a legacy inquiry plan and can only give planned standing.

A ``prepared`` result is the normal ``receiver_semantic.prepare`` receipt for a
Session. Alternatively, ``review_needed`` with code
``receiver_coverage:source_linked_review`` names missing, source-linked public
observations. Pass the *whole result* as ``coverage=``. ``call_planning`` names
immutable addressed trials for ordered selection (``receiver_coverage_plan``)
or the explicit legacy literal-case recipe. A ``plan_unavailable`` catalog stays
in the receipt with its exact reasons; ``review_needed.fallback`` names the
closed witness route for that batch, without selecting any call sheet.
The request is not authority to seat a proposal. No review is requested for
general unread prose, conflicts, or a case already represented (or planned).
Explicit frames and state bindings take precedence at the caller.

Partition grammar (not an unrestricted English reader): public method headings
scope indented ``If/When PARAM is/== LITERAL, CLAUSE`` cases, or parallel
``Incoming LITERAL matches/selects/chooses/picks ...`` on an explicitly declared
``Validate PARAM in (LITERAL, ...)`` domain. At least two distinct cases with
stated consequences are required. A separate ``Observe the following state with
METHOD.`` can name the continuation, as can declared projection clauses when the
action explicitly says that a remainder is kept and a result returned. Review
must check the projection's semantic role; its mere name does not establish it.
For an ordered selection, an empty collection does not witness the selection.
This reader never derives fill contents, tie outcomes, or other policy from words
it does not compile. A branch witness is one bounded example, not branch-wide
entailment. A compound witness must assert both outcomes on one public prefix.
``If PARAM is currently LITERAL, ...`` under a declared action names receiver
state, not a partition of PARAM's argument domain. Exact adjacent public read
and action specifications can represent the two return channels under a stated
state projection. Otherwise this state reading stays language-bound and never
requests a new argument-case witness.
Repeated-key guards record exact two-call outcome specifications for the same
bound key. A count or the action outcomes alone cannot establish per-key state.
"""

from __future__ import annotations

import ast
import re
from copy import deepcopy
from itertools import pairwise

from ..semantics import relational_contract
from . import receiver_semantic, semantic_contract, state_contract

_NS = "receiver_coverage:"
READY, OPEN, BOUNDED = (_NS + suffix for suffix in ("ready", "open", "bounded"))
REVIEW = _NS + "source_linked_review"
WITNESS_FALLBACK = "independently_reviewed_source_linked_witness"
_MAX_SOURCE = 48_000
_MAX_LINES = 400
_MAX_STEPS = 512
_MAX_POINTS = 32  # shared planner's default catalog bound
_MAX_REVIEW_CASES = 4  # one bounded probe and variant per case

_IDENT = r"[^\W\d]\w*"
# Lexically complete quoted literal (including escaped quotes), or simple scalar.
_SCALAR = r'''(?:"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|True|False|None|[+-]?\d+)'''
_GUARD = re.compile(rf"(?:If|When)\s+`?(?P<role>{_IDENT})`?\s+(?:is|==)\s+`?(?P<value>{_SCALAR})`?,\s+(?P<law>.+)")
_GUARD_HEAD = re.compile(rf"(?:If|When)\s+`?({_IDENT})`?\s+(?:is\b|==)")
_STATE_GUARD = re.compile(rf"(?:If|When)\s+`?(?P<role>{_IDENT})`?\s+is currently\s+`?(?P<value>{_SCALAR})`?,\s+(?P<law>.+)")
_STATE_RETURNS = re.compile(rf"(?:.+\s+and\s+)?[Rr]eturn\s+`?({_SCALAR})`?;\s+else return\s+`?({_SCALAR})`?\.")
_REPEATED_REFUSAL = re.compile(
    rf"(?:If|When)\s+`?(?P<role>{_IDENT})`?\s+is already\s+(?P<state>[\w -]+),\s+"
    rf"raise\s+`?(?P<exception>{_IDENT})`?\."
    r"(?:\s+(?P<effect>(?:Store|Record|Add|Keep|Insert|Register|Archive) [^.]+)\.)?"
)
_REPEATED_REMOVAL = re.compile(
    rf"(?:If|When)\s+`?(?P<role>{_IDENT})`?\s+is currently\s+(?P<state>[\w -]+),\s+"
    r"remove it and return `?True`?;\s+(?:else|otherwise) return `?False`?\."
)
_STATE_PROJECTION = re.compile(
    r"Returns?\s+(?:the\s+)?(?:[\w]+(?:'s|’s)\s+)?(?:current\s+(?:[\w]+\s+)?)?(?:state|status)\b.*\."
)
_STATE_VALUES = re.compile(
    rf"Returns?\s+(?:one of\s+)?(?P<states>`?{_SCALAR}`?(?:,\s*`?{_SCALAR}`?)*,?\s+or\s+`?{_SCALAR}`?)(?=\s|\.)"
)
_INCOMING = re.compile(rf"Incoming\s+`?(?P<value>{_SCALAR})`?\s+(?P<law>(?:matches|selects|chooses|picks)\s+.+)")
_DOMAIN = re.compile(rf"Validate\s+`?(?P<role>{_IDENT})`?\s+in\s+(?P<values>\(\s*{_SCALAR}(?:\s*,\s*{_SCALAR})+\s*,?\s*\))(?=\s|[.;]|$)")
_OBSERVER = re.compile(rf"Observe the following state with\s+`?({_IDENT})`?(?:\(\))?\.")
_PROJECTION = re.compile(r"Return (?:the )?(?:highest|lowest|first|last|current|remaining)\s+.+\.")
_RETAIN = re.compile(r"(?:^|\.\s+)(?:Any|The)\s+(?:un\w+\s+)?remainder\s+(?:rests|remains|is (?:kept|retained|stored))\b")
_RETURN = re.compile(r"\breturns?\s+", re.IGNORECASE)
_EFFECT_RETURN = re.compile(r"(?:Remove|Consume|Update|Replace|Store)\b.*\band return\s+")
_SELECT = re.compile(r"(?:matches|selects|chooses|picks)\s+")
_ORDER = re.compile(r"\b(?:first|last|FIFO|LIFO|tie[- ]break)\b")
_LITERAL_RETURN = re.compile(rf"[Rr]eturns?\s+`?({_SCALAR})`?\.?")
_SCALAR_SORTS = {type(None): "null", bool: "bool", int: "int", str: "str"}
_KEY_SORTS = {**_SCALAR_SORTS, float: "float"}


def _limit(code, **detail):
    return {"code": _NS + code, **detail}


def pending(coverage):
    """Return source-bound obligations eligible to withhold ordinary delivery."""
    review = coverage.get("review_needed")
    blocked = [item for item in coverage["obligations"]
               if item.get("kind") != "repeated_key_guard" and
               (item.get("standing") in {"language_gap", "conflict"}
                or item.get("standing") == "observation_gap" and review is None)]
    return [*blocked, *(item for item in coverage.get("limits", ()) if item.get("source")
                        and item["code"].rsplit(":", 1)[-1] in {
                            "unsupported_guard", "unsupported_observer", "unbound_partition_role", "competing_partition",
                        })]


def missing_reviewed_channels(review, cases):
    """Keep the unbound channels of a partially reviewed case on their source authority."""
    by_case = {item["obligation"]: item["witnesses"] for item in cases}
    pending = []
    for case in review["obligations"]:
        represented = {channel for witness in by_case[case["id"]] for channel in witness["channels"]}
        missing = [channel for channel in case["channels"] if channel not in represented]
        if missing:
            pending.append({**case, "channels": missing})
    return pending


def _source_rows(prose, signatures):
    offset, method = 0, None
    for number, raw in enumerate(prose.splitlines(keepends=True), 1):
        line = raw.splitlines()[0] if raw.splitlines() else ""
        text = line.strip().removeprefix("- ").removeprefix("* ").strip()
        source = {"line": number, "text": line, "span": [offset, offset + len(line)]}
        offset += len(raw)
        if state_contract._declaration(text, signatures):
            method = re.match(rf"`?({_IDENT})", text)[1]
        elif text:
            if not line[0].isspace():
                method = None
            yield method, text, source


def _literal(text):
    return ast.literal_eval(text.strip().strip("`"))


def signed_branches(prose, signatures):
    """Read exact argument predicates with one complete literal outcome."""
    methods = {name: state_contract._signature(name, header) for name, header in signatures.items()}
    for method, text, source in _source_rows(prose, signatures):
        guard = _GUARD.fullmatch(text)
        if method is None or method.startswith("_") or not guard or not _formal(methods, method, guard["role"]):
            continue
        consequence = guard["law"]
        result = re.fullmatch(r"returns? (.+)\.", consequence, re.IGNORECASE)
        exception = re.fullmatch(r"raises? `?([^\W\d]\w*)`?\.", consequence, re.IGNORECASE)
        try:
            argument = _literal(guard["value"])
            if result:
                expected = {"return": _literal(result[1])}
                state_contract._value(expected["return"])
            elif exception:
                expected = {"raises": exception[1]}
            else:
                continue
        except (SyntaxError, ValueError, state_contract._Refused):
            continue
        yield method, guard["role"], argument, expected, source


def _formal(methods, method, role):
    found = list(methods[method].parameters.values())[1:]
    return any(p.name == role and p.kind.name not in {"VAR_POSITIONAL", "VAR_KEYWORD"} for p in found)


def _state_guard(method, guard, source, scoped, methods):
    role, value = guard["role"], _literal(guard["value"])
    encoded = semantic_contract._wire(value)
    observers = {}
    for name, clauses in scoped.items():
        params = list(methods[name].parameters.values())[1:]
        if name == method or len(params) != 1 or not _formal(methods, name, role):
            continue
        for text, projection in clauses:
            states = _STATE_VALUES.match(text)
            if (_STATE_PROJECTION.fullmatch(text)
                    or states and any(semantic_contract._wire(_literal(member)) == encoded
                                      for member in re.findall(_SCALAR, states["states"]))):
                observers.setdefault(name, []).append(projection)
    guard_entry = {
        "id": "state_guard:" + semantic_contract._digest([method, role, value, source]),
        "kind": "current_state_guard", "method": method, "parameter": role, "state": value,
        "source": source, "commitment": guard["law"], "observer_sources": observers,
        "authority": "supplied_prose", "scope": "finite_projection_and_action_returns_only",
    }
    if returns := _STATE_RETURNS.fullmatch(guard["law"]):
        yes, no = map(_literal, returns.groups())
        if semantic_contract._wire(yes) != semantic_contract._wire(no):
            guard_entry["branch_returns"] = {"positive": yes, "negative": no}
    return guard_entry


def _state_points(guard, histories, methods):
    """Use original exact adjacent projections only; never plan a state transition."""
    observers = guard["observer_sources"]
    if len(observers) != 1 or "branch_returns" not in guard:
        return [], []
    observer = next(iter(observers))
    method, role, value = guard["method"], guard["parameter"], guard["state"]
    state_key = semantic_contract._wire(value)
    paired, conflicts = {}, []
    for number, history in enumerate(histories):
        steps = history["steps"]
        for point, (read, act) in enumerate(pairwise(steps)):
            if read["method"] != observer or act["method"] != method:
                continue
            before, after = read.get("expect", {}), act.get("expect", {})
            if "return" not in before or type(before["return"]) is not type(value) or "return" not in after:
                continue
            key, target = (methods[s["method"]].bind(object(), *s["args"], **s["kwargs"]).arguments.get(role, ...)
                           for s in (read, act))
            if type(key) not in _SCALAR_SORTS or type(target) not in _SCALAR_SORTS:
                continue
            key_wire = semantic_contract._wire(key)
            if key_wire != semantic_contract._wire(target):
                continue
            branch = "positive" if semantic_contract._wire(before["return"]) == state_key else "negative"
            witness = {"history": number, "projection": point, "action": point + 1, "branch": branch,
                       "prefix": semantic_contract._digest(_prefix(history, point + 1))}
            if semantic_contract._wire(after["return"]) != semantic_contract._wire(guard["branch_returns"][branch]):
                conflicts.append(witness)
            else:
                paired.setdefault((number, key_wire), []).append(witness)
    return [point for points in paired.values() if {p["branch"] for p in points} == {"positive", "negative"}
            for point in points], conflicts


def _repeat_authority(method, matched):
    """Recognize clauses whose actions explicitly put the named guard in play."""
    state = matched["state"]
    if "exception" not in matched.groupdict():
        return "explicit_removal"
    role = re.escape(matched["role"])
    effect = matched["effect"] or ""
    if state == "registered" and (method == "register" or re.fullmatch(rf"Register `?{role}`?", effect)):
        return "registration_action"
    if method == "define" and state == "defined" and re.fullmatch(rf"Store `?{role}`? default", effect):
        return "definition_action"
    if method == "enqueue" and state == "pending in the queue":
        return "queue_entry_action"
    return None


def _repeat_key_type(method, role, header):
    """Read the exact key annotation without loading the supplied module."""
    args = state_contract._function(method, header).args
    param = next(arg for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs) if arg.arg == role)
    annotation = param.annotation
    if annotation is None:
        return None
    if isinstance(annotation, ast.Constant) and type(annotation.value) is str:
        return annotation.value
    return ast.unparse(annotation)


def _repeat_guard(method, clause, source, matched, signatures, scoped, methods):
    expectation = {"raises": matched["exception"]} if "exception" in matched.groupdict() else {"return": False}
    role, state = matched["role"], matched["state"]
    key_type = _repeat_key_type(method, role, signatures[method])
    observers = {
        name: [origin for text, origin in rows if _STATE_PROJECTION.fullmatch(text)]
        for name, rows in scoped.items() if name != method and len(methods[name].parameters) == 2
        and _formal(methods, name, role) and _repeat_key_type(name, role, signatures[name]) == key_type
    }
    return {
        "id": "repeated_guard:" + semantic_contract._digest([method, role, state, expectation, source]),
        "kind": "repeated_key_guard", "method": method, "parameter": role, "state": state,
        "source": source, "commitment": clause, "second_outcome": expectation,
        "authority": "supplied_prose", "scope": "exact_repeated_key_outcomes",
        "effect_standing": "unestablished", "guard_standing": "unseparated",
        "guard_basis": _repeat_authority(method, matched), "key_type": key_type,
        "observer_sources": {name: origins for name, origins in observers.items() if origins},
    }


def _same_key(guard, first, second, first_signature, second_signature):
    role = guard["parameter"]
    left, right = (signature.bind(object(), *step["args"], **step["kwargs"]).arguments.get(role, ...)
                   for signature, step in ((first_signature, first), (second_signature, second)))
    sort = _KEY_SORTS.get(type(left))
    if sort is None or type(left) is not type(right) or semantic_contract._wire(left) != semantic_contract._wire(right):
        return None
    if guard["key_type"] not in {None, sort if sort != "null" else "None"}:
        return None
    return {"key": left, "key_sort": sort}


def _repeat_points(guard, histories, signature):
    """Join consecutive public calls with a typed key and both stated outcomes."""
    procedure, wanted = guard["method"], guard["second_outcome"]
    for number, history in enumerate(histories):
        steps = history["steps"]
        for index, (first, second) in enumerate(pairwise(steps)):
            if any(step["method"] != procedure or "expect" not in step for step in (first, second)):
                continue
            if semantic_contract._wire(second["expect"]) != semantic_contract._wire(wanted):
                continue
            start = first["expect"]
            if "return" not in start or "return" in wanted and start["return"] is not True:
                continue
            key = _same_key(guard, first, second, signature, signature)
            if key is None:
                continue
            yield {"history": number, "first": index, "point": index + 1, **key,
                   "prefix": semantic_contract._digest(_prefix(history, index + 1)),
                   "source": [first["source"], second["source"]]}


def _separating_points(guard, histories, methods):
    """Require exact positive and negative outcomes following a named per-key state read."""
    observers, procedure, wanted = guard["observer_sources"], guard["method"], guard["second_outcome"]
    if len(observers) != 1 or "raises" not in wanted:
        return []
    observer = next(iter(observers))
    paired = {}
    for number, history in enumerate(histories):
        for index, (read, act) in enumerate(pairwise(history["steps"])):
            if (read["method"], act["method"]) != (observer, procedure):
                continue
            state = read.get("expect", {}).get("return")
            actual = act.get("expect", {})
            if type(state) is not str:
                continue
            present = state == guard["state"]
            if (present and actual != wanted) or (not present and "return" not in actual):
                continue
            key = _same_key(guard, read, act, methods[observer], methods[procedure])
            if key is None:
                continue
            item = {"history": number, "first": index, "point": index + 1, **key,
                    "state": state, "branch": "positive" if present else "negative",
                    "prefix": semantic_contract._digest(_prefix(history, index + 1)),
                    "source": [read["source"], act["source"], *observers[observer]]}
            paired.setdefault(semantic_contract._wire(key), []).append(item)
    return [item for points in paired.values() if {p["branch"] for p in points} == {"positive", "negative"}
            for item in points]


def _repeated_standing(guard, witnesses, checked, separating, separated):
    if guard["key_type"] not in {None, "str", "int", "bool", "float", "None"}:
        return "key_type_open", "resolve_declared_key_type"
    if separated:
        return "checked", "retain_separating_witness"
    if separating:
        return "unavailable", "inspect_selected_measurement"
    if guard["guard_basis"] is None:
        return "guard_open", "supply_guard_relation_or_separating_history"
    if checked:
        return "checked", "retain_finite_witness"
    if witnesses:
        return "unavailable", "inspect_selected_measurement"
    return "observation_gap", "supply_authorized_same_receiver_outcomes"


def checked_repeated_guards(coverage, histories, signatures, completed):
    """Relate authorized finite witnesses to their checked current-source checkpoints."""
    output = []
    for guard in coverage["obligations"]:
        if guard["kind"] != "repeated_key_guard":
            continue
        methods = {name: state_contract._signature(name, signatures[name])
                   for name in (guard["method"], *guard["observer_sources"])}
        signature = methods[guard["method"]]
        witnesses = list(_repeat_points(guard, histories, signature))
        separating = _separating_points(guard, histories, methods)
        checked = [w for w in witnesses
                   if {f"history:{w['history']}:{w[point]}" for point in ("first", "point")} <= completed]
        contrast = [w for w in separating
                    if {f"history:{w['history']}:{w[point]}" for point in ("first", "point")} <= completed]
        separated = any({w["branch"] for w in contrast if _same_key_witness(w, point)} == {"positive", "negative"}
                        for point in contrast)
        standing, action = _repeated_standing(guard, witnesses, checked, separating, separated)
        output.append({
            "obligation": guard["id"], "source": guard["source"], "scope": guard["scope"],
            "effect_standing": guard["effect_standing"], "guard_standing": "separated" if separated else "unseparated",
            "guard_basis": guard["guard_basis"], "key_type": guard["key_type"],
            "separating_witnesses": separating, "checked_separating_witnesses": contrast,
            "witnesses": witnesses, "checked": checked, "standing": standing, "next_action": action,
        })
    return output


def _same_key_witness(first, second):
    return (first["key_sort"] == second["key_sort"]
            and semantic_contract._wire(first["key"]) == semantic_contract._wire(second["key"]))


def _partitions(prose, signatures, methods, *, repeated_guards):
    scoped, projections = {}, {}
    for method, text, source in _source_rows(prose, signatures):
        if method is None or method.startswith("_"):
            continue
        scoped.setdefault(method, []).append((text, source))
        if _PROJECTION.fullmatch(text):
            projections.setdefault(method, []).append(source)
    obligations, limits = [], []
    for method, rows in scoped.items():
        domains, branches, incoming, effects, observers = {}, {}, [], [], []
        explicit_effects = []
        unread_guards = set()
        for text, source in rows:
            if found := _DOMAIN.match(text):
                domains.setdefault(found["role"], []).append((_literal(found["values"]), source))
            if (repeated_guards and (repeated := _REPEATED_REFUSAL.fullmatch(text) or _REPEATED_REMOVAL.fullmatch(text))
                    and _formal(methods, method, repeated["role"])):
                obligations.append(_repeat_guard(method, text, source, repeated, signatures, scoped, methods))
            elif (state := _STATE_GUARD.fullmatch(text)) and _formal(methods, method, state["role"]):
                obligations.append(_state_guard(method, state, source, scoped, methods))
            elif found := _GUARD.fullmatch(text):
                try:
                    value = _literal(found["value"])
                except (SyntaxError, ValueError):
                    value = ...
                if type(value) in _SCALAR_SORTS and _formal(methods, method, found["role"]):
                    branches.setdefault(found["role"], []).append((value, found["law"], source))
                else:
                    unread_guards.add(found["role"])
                    limits.append(_limit("unsupported_guard", method=method, source=source))
            elif found := _GUARD_HEAD.match(text):
                unread_guards.add(found[1])
                limits.append(_limit("unsupported_guard", method=method, source=source))
            elif found := _INCOMING.fullmatch(text):
                incoming.append((_literal(found["value"]), found["law"], source))
            if _RETAIN.search(text) and _RETURN.search(text):
                effects.append(source)
            elif _EFFECT_RETURN.match(text):
                explicit_effects.append(source)
            if found := _OBSERVER.fullmatch(text):
                observers.append((found[1], source))

        if incoming:
            candidates = [(role, values, source) for role, entries in domains.items()
                          for values, source in entries if _formal(methods, method, role)
                          and all(any(semantic_contract._wire(value) == semantic_contract._wire(member)
                                      for member in values) for value, _, _ in incoming)]
            if len(candidates) == 1:
                role, _, _ = candidates[0]
                branches.setdefault(role, []).extend(incoming)
            else:
                limits.append(_limit("unbound_partition_role", method=method,
                                     source=[source for _, _, source in incoming]))

        for role, cases in branches.items():
            keys = {semantic_contract._wire(value) for value, _, _ in cases}
            domain = domains.get(role, [])
            members = [semantic_contract._wire(member) for member in domain[0][0]] if domain else []
            if (len(keys) != len(cases) or len(domain) > 1 or len(members) != len(set(members))
                    or domain and not keys <= set(members)):
                limits.append(_limit("competing_partition", method=method, parameter=role,
                                     source=[s for _, _, s in cases] + [s for _, s in domain]))
                continue
            if domain and set(members) - keys:
                limits.append(_limit("uncompiled_domain_members", method=method, parameter=role,
                                     source=domain[0][1],
                                     values=[member for key, member in zip(members, domain[0][0], strict=True)
                                             if key not in keys]))
            if len(keys) < 2:
                limits.append(_limit("unpaired_case", method=method, parameter=role, source=cases[0][2]))
                continue
            if observers:
                continuation = {name: [s] for name, s in observers if name in methods
                                and not name.startswith("_") and name != method}
                if len(observers) != 1 or not continuation:
                    limits.append(_limit("unsupported_observer", method=method,
                                         source=[s for _, s in observers]))
                    continue
            elif effects:
                continuation = {name: sources for name, sources in projections.items() if name != method}
            else:
                continuation = {}
            for value, law, source in cases:
                order = bool(_SELECT.match(law) and _ORDER.search(law))
                literal = _LITERAL_RETURN.fullmatch(law)
                obligation = {
                    "id": "case:" + semantic_contract._digest([method, role, value]),
                    "kind": "partition_case", "method": method, "parameter": role,
                    "case": value, "commitment": law, "source": source,
                    "authority": "supplied_prose", "domain_source": [s for _, s in domain],
                    "ordered_selection": order, "observer_methods": list(continuation),
                    "observer_sources": continuation, "effect_sources": [*effects, *(explicit_effects if observers else [])],
                    # Planner admission for an implicit domain covers the known pair only.
                    "complete_partition": set(members) == keys if domain else len(keys) == 2,
                    **({} if domain else {"partition_scope": "known_cases_only"}),
                    "channels": ["action_return", "following_state"] if continuation else ["action_return"],
                    "scope": "one_bounded_branch_witness",
                }
                if literal:
                    obligation["literal_return"] = _literal(literal[1])
                if order:
                    obligation["remaining"] = ["general_order_and_tie_policy_not_compiled"]
                if role in unread_guards:
                    obligation["language_gap"] = "additional_guard_unread"
                elif effects and not continuation:
                    obligation["language_gap"] = "following_state_projection_unread"
                elif not (literal or order):
                    obligation["language_gap"] = "consequence_outside_register"
                obligations.append(obligation)
    return obligations, limits


def _recheck(histories, methods, signatures, *, allow_unjudged=False):
    entries = []
    for history in histories:
        if (type(history) is not dict or not {"steps"} <= history.keys() <= {"steps", "construct", "construct_source"}
                or type(history["steps"]) is not list or not history["steps"]
                or ("construct_source" in history) != ("construct" in history)):
            raise state_contract._Refused("history", "Expected a checked, nonempty public prefix")
        steps = []
        for step in history["steps"]:
            if type(step) is not dict or type(step.get("source")) is not dict:
                raise state_contract._Refused("step", "Expected a checked public step with source")
            origin = step["source"]
            # Recheck the wire without silently filtering unknown fields.
            steps.append(({key: value for key, value in step.items() if key != "source"}, origin))
        entries.append({**history, "steps": steps})
    return state_contract._evidence(entries, methods, signatures, allow_single=allow_unjudged,
                                    allow_unjudged=allow_unjudged)["histories"]


def _constructor(history):
    return history.get("construct", {"args": [], "kwargs": {}})


def _prefix(history, index):
    # The same typed/order-sensitive public call identity as the receiver
    # observer. Origins and expectations are not calls.
    return [_constructor(history), [state_contract.step_identity(s) for s in history["steps"][:index + 1]]]


def _plain(history, point=None):
    steps = history["steps"] if point is None else history["steps"][:point + 1]
    out = {"steps": [{key: value for key, value in s.items() if key != "source"} for s in steps]}
    if "construct" in history:
        out["construct"] = history["construct"]
    return out


def _case_points(case, histories, methods):
    """Join case arguments and required channels on one physical history."""
    found, conflict = {}, []
    method, parameter = case["method"], case["parameter"]
    for number, history in enumerate(histories):
        steps = history["steps"]
        for index, step in enumerate(steps):
            if step["method"] != method or "return" not in step.get("expect", {}):
                continue
            arguments = methods[method].bind(object(), *step["args"], **step["kwargs"]).arguments
            if parameter not in arguments or semantic_contract._wire(arguments[parameter]) != semantic_contract._wire(case["case"]):
                continue
            outcome = step["expect"]["return"]
            if "literal_return" in case and semantic_contract._wire(outcome) != semantic_contract._wire(case["literal_return"]):
                conflict.append({"history": number, "step": index, "source": step.get("source"), "expect": step["expect"]})
                continue
            if case["ordered_selection"] and (index == 0 or outcome is None or type(outcome) is list and not outcome):
                continue
            end = index
            if "following_state" in case["channels"]:
                end += 1
                if (end >= len(steps) or steps[end]["method"] not in case["observer_methods"]
                        or "return" not in steps[end].get("expect", {})):
                    continue
            key = semantic_contract._digest(_prefix(history, end))
            found.setdefault(key, {"history": number, "action": index, "point": end, "prefix": key})
    return list(found.values()), conflict


def _literal_points(histories):
    points = {}
    for number, history in enumerate(histories):
        for index, step in enumerate(history["steps"]):
            if "expect" not in step:
                continue
            execution = _prefix(history, index)
            key = semantic_contract._digest(execution)
            found = points.setdefault(key, {
                "id": "literal:" + key, "kind": "literal_history", "authority": "checked_history_specification",
                "method": step["method"], "expect": step["expect"], "source": [],
                "witnesses": [], "standing": "represented", "prefix": key,
            })
            found["witnesses"].append({"history": number, "step": index})
            if step["source"] not in found["source"]:
                found["source"].append(step["source"])
    return list(points.values())


def _eq(name, value):
    return {"op": "eq", "args": [{"ref": name}, {"literal": value}]}


def _frame(points, histories, signatures, basis, *, typed_outcomes=False):
    """Compile exact public points, with event-reference contrasts only where witnessed.

    The guard names an exact prefix. The alternative changes one consequent to
    the value of the same public call on a different specified prefix with the
    same constructor and scalar sort. This tests that event identity matters;
    it is not a hypothesis about private fields or a domain-wide operator.
    """
    def observed(item):
        if typed_outcomes:
            return relational_contract.OUTCOME_SORT, item["expect"]
        value = next(iter(item["expect"].values()))
        return _SCALAR_SORTS[type(value)], value

    def same(left, right):
        return relational_contract.same_outcome(left, right) if typed_outcomes else left == right

    roles = {"event": {"sort": "public_prefix", "domain": [p["prefix"] for p in points]}}
    for item in points:
        sort, value = observed(item)
        role = roles.setdefault("result_" + sort, {"sort": sort, "domain": []})
        if not any(same(value, member) for member in role["domain"]):
            role["domain"].append(value)
    obligations, probes, sites, groups = [], [], [], {}
    for item in points:
        anchor = item["witnesses"][0]
        history, index = histories[anchor["history"]], anchor["step"]
        sort, value = observed(item)
        output = "result_" + sort
        scope = item["prefix"]
        name = "outcome:" + scope
        obligations.append({"id": name,
                            "predicate": {"op": "implies", "args": [_eq("event", scope), _eq(output, value)]},
                            "source": semantic_contract._wire(item["source"])})
        bindings = {role: info["domain"][0] for role, info in roles.items() if role != output}
        bindings["event"] = scope
        probes.append({"id": item["id"], "mode": "receiver", "bind": bindings, "output": output,
                       "execution": {"history": _plain(history, index), "point": index}})
        call = semantic_contract._wire([_constructor(history), state_contract.step_identity(history["steps"][index]), output])
        groups.setdefault(call, []).append((name, output, value))
    for group in groups.values():
        for name, output, value in group:
            rival = next((entry for entry in group if not same(entry[2], value)), None)
            if rival is not None:
                sites.append({"id": "other_event:" + name, "operator": "replace_relation", "owner": "obligation",
                              "name": name, "path": ["args", 1], "alternatives": [_eq(output, rival[2])]})
    return receiver_semantic.prepare({
        "contract": {"format": "semantic.contract/1", "id": "ordinary_public_histories", "roles": roles,
                     "definitions": {}, "obligations": obligations},
        "authority": {"kind": "authored", "source": "checked_receiver_histories:" + basis},
        "probes": probes, "policy": {"format": "semantic.policy/1", "sites": sites},
    }, signatures)


def _planned(derived, semantics, histories, methods, signatures):
    if not isinstance(derived, dict) or derived.get("code") != "receiver_inquiry:ready":
        return []
    checks, extended = derived.get("checks"), derived.get("semantics")
    if (type(checks) is not list or not checks or type(extended) is not dict
            or type(extended.get("histories")) is not list):
        raise state_contract._Refused("history", "Malformed derived plan")
    proposed = [row["history"] for row in checks]
    if semantic_contract._wire(extended["histories"]) != semantic_contract._wire([*semantics["histories"], *proposed]):
        raise state_contract._Refused("history", "Derived plan does not exactly extend the active histories")
    if len(histories) + len(proposed) > _MAX_STEPS or sum(len(h["steps"]) for h in [*histories, *proposed]) > _MAX_STEPS:
        raise _Bound("derived_step_bound")
    return _recheck([*histories, *proposed], methods, signatures)[len(histories):]


class _Bound(ValueError):
    pass


def prepare(prose, signatures, semantics, *, derived=None, repeated_guards=True, typed_outcomes=False):
    """Return a detached finite coverage receipt. Never take implementation/test results."""
    out = {"code": OPEN, "scope": "finite_public_receiver_specifications", "obligations": [],
           "limits": [_limit("unrepresented_behavior", standing="open") ]}
    try:
        if type(prose) is not str or type(signatures) is not dict or not signatures or type(semantics) is not dict:
            out["limits"].append(_limit("invalid_input"))
            return out
        if semantics.get("code") != "state_contract:ready":
            out["limits"].append(_limit("state_contract_unavailable", reason=semantics.get("code"),
                                        detail=semantics.get("detail"), source=semantics.get("source")))
            return deepcopy(out)
        if len(prose) > _MAX_SOURCE or len(prose.splitlines()) > _MAX_LINES:
            raise _Bound("source_bound")
        raw = semantics["histories"]
        if type(raw) is not list or not raw:
            raise state_contract._Refused("histories", "Expected the checked public histories")
        if len(raw) > _MAX_STEPS or sum(len(h["steps"]) for h in raw) > _MAX_STEPS:
            raise _Bound("public_step_bound")
        methods = {name: state_contract._signature(name, sig) for name, sig in signatures.items()}
        if any(semantics["methods"][name]["signature"] != sig for name, sig in signatures.items()):
            raise state_contract._Refused("signature", "History specifications use different declarations")
        histories = _recheck(raw, methods, signatures, allow_unjudged=bool(semantics.get("native_test_basis")))
        planned = _planned(derived, semantics, histories, methods, signatures)
        basis = semantic_contract._digest([prose, signatures, histories, planned])
        out["basis"] = basis
        commitments, limits = _partitions(prose, signatures, methods, repeated_guards=repeated_guards)
        out["limits"].extend(limits)
        points = _literal_points(histories)
        out["obligations"] = [*commitments, *points]
        for guard in (c for c in commitments if c["kind"] == "repeated_key_guard"):
            witnesses = list(_repeat_points(guard, histories, methods[guard["method"]]))
            separating = _separating_points(guard, histories, methods)
            standing, action = _repeated_standing(guard, witnesses, [], separating, False)
            guard.update(standing="represented" if standing == "unavailable" else standing,
                         witnesses=witnesses, separating_witnesses=separating)
            if standing != "unavailable":
                out["limits"].append(_limit(
                    "repeated_key_history_missing" if standing == "observation_gap" else "repeated_key_" + standing,
                    standing="open", source=guard["source"], remedy=action,
                ))
        cases = [case for case in commitments if case["kind"] == "partition_case"]
        state_conflict = False
        for guard in (c for c in commitments if c["kind"] == "current_state_guard"):
            witnesses, problem = _state_points(guard, histories, methods)
            if problem:
                state_conflict = True
                guard.update(standing="conflict", conflicts=problem)
                out["limits"].append(_limit("conflicting_state_guard_expectation", source=guard["source"]))
            elif witnesses:
                guard.update(standing="represented", witnesses=witnesses)
            else:
                guard.update(standing="state_guard_language_bound", witnesses=[])
                out["limits"].append(_limit("unrepresented_current_state_guard", standing="open", source=guard["source"]))
        scalar = []
        for point in points:
            channel, value = next(iter(point["expect"].items()))
            if typed_outcomes or channel in {"return", "projected"} and type(value) in _SCALAR_SORTS:
                scalar.append(point)
            else:
                point["language_gap"] = "non_scalar_or_exception_terminal"
        missing, conflicts = [], False
        for case in cases:
            witnesses, problem = _case_points(case, histories, methods)
            plan_witnesses, plan_problem = _case_points(case, planned, methods)
            if problem or plan_problem:
                case.update(standing="conflict", conflicts=[*problem, *plan_problem])
                conflicts = True
            elif "language_gap" in case:
                case.update(standing="language_gap", witnesses=witnesses)
            elif witnesses:
                case.update(standing="represented", witnesses=witnesses)
            elif plan_witnesses:
                case.update(standing="planned", planned_witnesses=plan_witnesses)
            else:
                case.update(standing="observation_gap", witnesses=[])
                missing.append(case)
        if conflicts:
            out["limits"].append(_limit("conflicting_case_expectation"))
        if len(scalar) > _MAX_POINTS:
            raise _Bound("relational_point_bound")
        if conflicts or state_conflict or any(limit["code"] == _NS + "competing_partition" for limit in limits):
            return deepcopy(out)
        if len(missing) > _MAX_REVIEW_CASES:
            raise _Bound("review_case_bound")
        if missing:
            from . import receiver_coverage_plan

            catalog = receiver_coverage_plan.prepare(cases, missing, histories, methods, signatures, basis)
            out["call_planning"] = catalog
            fallback = catalog["code"] == "plan_unavailable"
            if fallback:
                out["limits"].append(_limit("call_plan_unavailable", cases=catalog["cases"]))
            out["review_needed"] = {
                **({"fallback": WITNESS_FALLBACK} if fallback else {}),
                "code": REVIEW, "basis": basis,
                "source_sha256": state_contract._digest(prose),
                "declarations_sha256": semantic_contract._digest(signatures),
                "obligations": missing,
                "missing_observations": [{"obligation": case["id"], "method": case["method"],
                                          "parameter": case["parameter"], "case": case["case"],
                                          "channels": case["channels"], "observer_methods": case["observer_methods"],
                                          "source": case["source"]} for case in missing],
                "public_histories": histories, "planned_histories": planned, "call_planning": catalog,
            }
            return deepcopy(out)
        if scalar:
            prepared = _frame(scalar, histories, signatures, basis, typed_outcomes=typed_outcomes)
            if prepared["code"] == receiver_semantic.READY:
                out.update(code=READY, prepared=prepared)
            else:
                out["limits"].append(_limit("relational_refusal", reason=prepared))
    except _Bound as error:
        out["code"] = BOUNDED
        out["limits"].append(_limit(str(error)))
    except state_contract._Refused as error:
        out["limits"].append(_limit("state_contract_refused", reason=error.code,
                                    detail=str(error), source=error.origin))
    except (KeyError, ValueError, TypeError, SyntaxError, RecursionError, OverflowError) as error:
        out["limits"].append(_limit("invalid_input", detail=str(error)))
    return deepcopy(out)
