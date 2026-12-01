"""Render one finite public distinction at a time, without a candidate program.

Each read is a proposal. Source-spelled candidates and replies have the
same independent review gate, which checks the exact claims and histories.
The scripted reader and capsule replay use the same sequence of choices.
"""

from __future__ import annotations

import re

from . import receiver_history, state_contract, state_proposal

_WORD = re.compile(r"[^\W\d_]+|\d+", re.UNICODE)
_PRESERVE = re.compile(r"\s*(?:leave|keep) (?P<target>.+?) (?:alone|unchanged)(?P<scope>.*?)[.!;]?\s*$", re.IGNORECASE)
_COPY = re.compile(r"\s*(?:put|copy) (?P<value>.+?) (?:in|into|to) (?P<target>.+?)(?P<scope>\s+(?:when|after|on)\b.*?)?[.!;]?\s*$", re.IGNORECASE)
_ENDPOINTS = re.compile(r"\bordered from (.+?) to ([\w-]+(?: [\w-]+)*)[.;]", re.IGNORECASE)


def _words(value):
    return set(_WORD.findall(value.casefold()))


def _mentions(text, method):
    return _words(method) <= _words(text)


def _call(call):
    arguments = [*(repr(value) for value in call["args"]),
                 *(f"{key}={value!r}" for key, value in call["kwargs"].items())]
    return f'{call["method"]}({", ".join(arguments)})'


def _histories(question):
    return [{**{key: row[key] for key in ("method", "args", "kwargs")}, "expected": row["expect"]}
            for row in question["given"]["steps"]]


def _select(prose, question, ask, purpose, text, candidates):
    if not candidates:
        return None
    if len(candidates) == 1:
        return next(iter(candidates.values()))[1]
    indexed = {str(index): pair for index, pair in enumerate(candidates.values(), 1)}
    labels = {index: label for index, (label, _) in indexed.items()}
    labels.update(other="The request gives a different outcome.", open="The request leaves this unsettled.")
    sheet = {"protocol": "receiver_public_distinction/1", "purpose": purpose, "question": text,
             "customer_request": prose, "given_calls": _histories(question), "choices": labels}
    form = state_proposal._object({"choice": {"enum": list(labels)}})
    value = ask(sheet, form)["choice"]
    return indexed[value][1] if value in indexed else None


def _clauses(question, method):
    return [row for row in question["clauses"] if row["method"] in {None, method}]


def _source(prose, question, ask, method, purpose, text, *, contains=(), only=()):
    rows = _clauses(question, method)
    if only:
        rows = [row for row in rows if row["id"] in only]
    named = [row for row in rows if all(_mentions(row["text"], name) for name in contains)]
    candidates = named or [row for row in rows if row["method"] == method] or rows
    return _select(prose, question, ask, purpose, text, {
        row["id"]: (row["text"], row["id"]) for row in candidates
    })


def _result_hypotheses(question):
    method = question["action"]["method"]
    return [(name, row["id"]) for row in _clauses(question, method) if _mentions(row["text"], method)
            and re.search(r"\breturn(?:s)?\b", row["text"], re.IGNORECASE)
            for name in question["result_roles"] if _mentions(row["text"], question["readers"][name]["call"]["method"])]


def _signed_effects(question, source, result_clause):
    method = question["action"]["method"]
    for row in _clauses(question, method):
        for effect, grammar in (("preserve", _PRESERVE), ("copy", _COPY)):
            match = grammar.fullmatch(row["text"])
            if not match:
                continue
            # A free-floating instruction may follow an explicitly named action,
            # but it cannot be assigned to another known operation.
            scope = match.group("scope")
            if scope and not _mentions(scope, method):
                continue
            if not scope and row["method"] is None and row["line"] != result_clause["line"] + 1:
                continue
            candidates = [key for key, reader in question["readers"].items() if key != source
                          and _mentions(match["target"], reader["call"]["method"])]
            if len(candidates) != 1:
                continue
            if effect == "copy":
                selected = question["readers"][source]["call"]["method"]
                if not (_mentions(match["value"], selected) or _words(match["value"]) in (
                    {"that", "reading"}, {"that", "value"}, {"the", "result"},
                )):
                    continue
            yield candidates[0], effect, row["id"]


def _support(question, chosen):
    """Offer precise setup claims independently of the action's main binding."""
    readers = question["readers"]
    steps = question["given"]["steps"]
    consumed = {chosen[key] for key in ("result_clause", "effect_clause", "target_observer_clause") if key in chosen}
    support = []
    for row in question["clauses"]:
        clause, text = row["id"], row["text"]
        if clause in consumed:
            continue
        candidates = []
        initial = bool(re.search(r"\b(?:initial|new|first)\b", text, re.IGNORECASE))
        mentioned = [name for name, reader in readers.items() if initial or _mentions(text, reader["call"]["method"])]
        if re.fullmatch(r"\s*please (?:finish|implement) (?:the )?supplied \w+\.?\s*", text, re.IGNORECASE):
            support.append({"kind": "context", "clause": clause})
            continue
        if re.fullmatch(r"\s*i am keeping two \w+ for each \w+\.?\s*", text, re.IGNORECASE):
            slots = [chosen["result_from"], chosen["target"]]
            if readers[slots[0]]["value"] != readers[slots[1]]["value"]:
                support.append({"kind": "distinct", "clause": clause, "slots": slots})
            continue
        for name in mentioned:
            reader = readers[name]
            call_key = receiver_history._identity(reader["call"])
            for point, step in enumerate(steps):
                if receiver_history._identity(step) != call_key:
                    continue
                observed = step.get("expect", {}).get("return")
                value_words = _words(str(observed))
                if initial and value_words <= _words(text):
                    support.append({"kind": "initial", "clause": clause, "slot": name, "point": point})
                    break
                if not initial and value_words and value_words <= _words(text):
                    candidates.append({"kind": "literal", "clause": clause, "point": point})
                if point and _mentions(text, steps[point - 1]["method"]):
                    for formal, value in question.get("formals", {}).get(str(point - 1), {}).items():
                        if type(value) is type(observed) and value == observed and any(
                            receiver_history._identity(earlier) == call_key
                            and state_contract._json(earlier["expect"].get("return")) != state_contract._json(observed)
                            for earlier in steps[:point - 1]
                        ):
                            candidates.append({"kind": "argument", "clause": clause, "point": point, "formal": formal})
        if len(candidates) == 1:
            candidate = candidates[0]
            point = candidate["point"] - (candidate["kind"] == "argument")
            if row["method"] in {None, steps[point]["method"]}:
                support.append(candidate)
    return support


def _reference(prose, question, ask):
    action = _call(question["action"])
    readers = question["readers"]
    result_candidates = _result_hypotheses(question)
    if len(result_candidates) == 1:
        source, result_clause = result_candidates[0]
    else:
        source = _select(prose, question, ask, "source_read",
                         f"After the worked calls, which prior reading must {action} return?", {
                             name: (f'{_call(readers[name]["call"])} returned {readers[name]["value"]!r}', name)
                             for name in question["result_roles"]
                         })
        if source is None:
            return None
        result_clause = _source(prose, question, ask, question["action"]["method"], "source_premise",
                                f"Which statement makes {_call(readers[source]['call'])} the source of {action}'s return?",
                                contains=(question["action"]["method"], readers[source]["call"]["method"]))
        if result_clause is None:
            return None
    result_origin = next(row for row in question["clauses"] if row["id"] == result_clause)
    effects = list(_signed_effects(question, source, result_origin))
    if len(effects) == 1:
        target, effect, effect_clause = effects[0]
    else:
        value = readers[source]["value"]
        choices = {}
        for name, row in readers.items():
            if name == source:
                continue
            observer = _call(row["call"])
            choices[(name, "preserve")] = (
                f"Leave the value read by {observer} at {row['value']!r}.", (name, "preserve"),
            )
            if type(value) is type(row["value"]) and value != row["value"]:
                choices[(name, "copy")] = (f"Change the value read by {observer} to {value!r}.", (name, "copy"))
        selected = _select(prose, question, ask, "target_effect", f"What effect does {action} have on a different reading?", choices)
        if selected is None:
            return {"decision": "bind", "result_from": source, "result_clause": result_clause, "effect": "open"}
        target, effect = selected
        effect_clause = _source(prose, question, ask, question["action"]["method"], "effect_premise",
                                f"Which clause requires that {action} effect?",
                                contains=(question["action"]["method"], readers[target]["call"]["method"]))
        if effect_clause is None:
            return {"decision": "bind", "result_from": source, "result_clause": result_clause, "effect": "open"}
    target_method, source_method = (readers[name]["call"]["method"] for name in (target, source))
    observer = _source(prose, question, ask, target_method, "target_observer",
                       f"Which statement says {_call(readers[target]['call'])} reads the target without changing it?",
                       contains=(target_method, source_method))
    if observer is None:
        return {"decision": "bind", "result_from": source, "result_clause": result_clause, "effect": "open"}
    binding = {"decision": "bind", "result_from": source, "result_clause": result_clause, "target": target,
               "target_observer_clause": observer, "effect": effect, "effect_clause": effect_clause, "preserved": []}
    binding["support"] = _support(question, binding)
    return binding


def _ordered(prose, question, ask):
    action = question["action"]
    reader = _select(prose, question, ask, "order_observer",
                     "Which public call reads the current keys in their required order without changing them?",
                     {name: (_call(call), name) for name, call in question["readers"].items()})
    if reader is None:
        return None
    observer_clause = _source(prose, question, ask, reader, "order_premise",
                              f"Which clause states that {_call(question['readers'][reader])} reads the current order?",
                              contains=(reader,))
    if observer_clause is None:
        return None
    atoms = [row for row in question["clauses"] if row["line"] == question["gap"]["source"]["line"]]
    if len(atoms) not in {1, 2}:
        return None
    first, last = atoms[0]["id"], atoms[-1]["id"]
    effect_options = {"move_first": ("Move this key to the first position.", "move_first"),
                      "move_last": ("Move this key to the last position.", "move_last"),
                      "preserve": ("Keep the order unchanged.", "preserve")}
    fragment = next(row for row in question["clauses"] if row["id"] == observer_clause)
    endpoints = _ENDPOINTS.search(fragment["text"])
    effect = None
    if endpoints:
        mentions = [_mentions(atoms[0]["text"], item) for item in endpoints.groups()]
        if mentions.count(True) == 1:
            effect = ("move_first", "move_last")[mentions.index(True)]
    if effect is None:
        effect = _select(prose, question, ask, "position_effect",
                         f"When {_call(action)} finds its key, what does the request say to do to that key's position?",
                         effect_options)
    for name, anchor in question["anchors"].items():
        if anchor["reader"] != reader:
            continue
        order, key = anchor["hit_read"]["expect"]["return"], anchor["key"]
        if (effect == "move_first" and order[0] == key) or (effect == "move_last" and order[-1] == key):
            continue
        return {"decision": "bind", "reader": reader, "observer_clause": observer_clause, "guard_clause": first,
                "hit_clause": first, "miss_clause": last, "anchor": name,
                "effect": {"operation": effect, "clause": first} if effect else {"operation": "open"}}
    orders = {}
    for key, order in question["order_hypotheses"].items():
        if ((effect == "move_first" and order[0] == question["key"])
                or (effect == "move_last" and order[-1] == question["key"])):
            continue
        orders[key] = (repr(order), order)
    hit = _select(prose, question, ask, "order_before_action",
                  f"What exact list does {_call(question['readers'][reader])} return after just the worked setup shown?",
                  orders)
    if hit is None:
        return None
    return {"decision": "bind", "reader": reader, "observer_clause": observer_clause, "guard_clause": first,
            "hit_clause": first, "miss_clause": last, "before_hit": hit, "before_miss": [],
            "effect": {"operation": effect, "clause": first} if effect else {"operation": "open"}}


def binding(prose, question, ask):
    if question["kind"] == "prior_read_effect":
        return _reference(prose, question, ask)
    return _ordered(prose, question, ask)
