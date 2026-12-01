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
_AXIS = re.compile(r"\b([\w]+)-to-([\w]+)\s+order\b", re.IGNORECASE)
_ABSENCE = re.compile(r"\b(?:missing|absent|not present|not found)\b", re.IGNORECASE)
_CONDITION = re.compile(r"\b(?:when|if|whenever)\b", re.IGNORECASE)
_MOVEMENT = re.compile(r"\b(?:move|shift|place|promote|demote|keep|leave)\b", re.IGNORECASE)
_NO_RESULT = re.compile(r"\breturns?\s+`?None\b", re.IGNORECASE)
_NO_CHANGE = re.compile(r"\b(?:keep|leave)\b.*\b(?:as (?:it|they) (?:was|were)|unchanged|alone)\b", re.IGNORECASE)
_LOOKUP = re.compile(
    r"^\s*(?:use|call)\s+`?[\w]+\([^()]*\)`?\s+to\s+(?:look up|read|retrieve)\s+(?P<object>[^.;]+)[.]?\s*$",
    re.IGNORECASE,
)


def _words(value):
    return set(_WORD.findall(value.casefold()))


def _mentions(text, method):
    return _words(method) <= _words(text)


def context_phrase(text):
    """Recognize a plain request to complete the supplied interface."""
    return bool(re.fullmatch(r"\s*please (?:finish|implement) (?:the )?supplied \w+\.?\s*", text, re.IGNORECASE))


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
        if context_phrase(text):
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
    return next(_ordered_offers(prose, question, ask), None)


def _ordered_offers(prose, question, ask, *, staged=False):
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
    for name, anchor in question.get("anchors", {}).items():
        if anchor["reader"] != reader:
            continue
        order, key = anchor["hit_read"]["expect"]["return"], anchor["key"]
        if (effect == "move_first" and order[0] == key) or (effect == "move_last" and order[-1] == key):
            continue
        yield {"decision": "bind", "reader": reader, "observer_clause": observer_clause, "guard_clause": first,
               "hit_clause": first, "miss_clause": last, "anchor": name,
               "effect": {"operation": effect, "clause": first} if effect else {"operation": "open"}}
    if staged:
        yield None  # Hypothesized setup requires another source reading.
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
    yield {"decision": "bind", "reader": reader, "observer_clause": observer_clause, "guard_clause": first,
           "hit_clause": first, "miss_clause": last, "before_hit": hit, "before_miss": [],
           "effect": {"operation": effect, "clause": first} if effect else {"operation": "open"}}


def branch_sites(sites, formal):
    """Split candidate conditional clauses without assigning their authority."""
    guarded = [row for row in sites if _CONDITION.search(row["text"]) and _mentions(row["text"], formal)]
    absent = [row for row in guarded if _ABSENCE.search(row["text"])]
    return [row for row in guarded if row not in absent], absent


def _axis(text):
    match = _ENDPOINTS.search(text) or _AXIS.search(text)
    return match.groups() if match else ("first", "last")


def producer_position(clauses, reader, text):
    endpoints = {_axis(row["text"]) for row in clauses if _mentions(row["text"], reader)
                 and (_ENDPOINTS.search(row["text"]) or _AXIS.search(row["text"]))}
    if not endpoints and _mentions(text, "append"):
        return "last"
    first, last = next(iter(endpoints)) if len(endpoints) == 1 else ("first", "last")
    matches = [bool(re.search(rf"\b(?:at|to|in) (?:the )?{re.escape(endpoint)}\b", text, re.IGNORECASE))
               for endpoint in (first, last)]
    return ("first", "last")[matches.index(True)] if matches.count(True) == 1 else None


def _lookup_scope(sites, action, hit, miss):
    if hit is None or miss is None or not _NO_RESULT.search(miss["text"]):
        return None
    aliases = []
    for row in sites:
        match = _LOOKUP.fullmatch(row["text"])
        if not match or not _mentions(row["text"], action) or re.search(r"\b(?:and|or|also)\b", match["object"], re.IGNORECASE):
            continue
        # A shared object proposes subsumption. The independent reading
        # still has to confirm that the named call and outcome agree.
        value = _words(match["object"]) - {"its", "the", "stored", "recorded"}
        if value and value <= _words(hit["text"]):
            aliases.append(row["id"])
    return aliases[0] if len(aliases) == 1 else None


def _branch_offers(prose, question, ask):
    """Read proposed outcome and effect separately over an exact projected prefix."""
    anchors = question["anchors"]
    readers = {anchor["reader"] for anchor in anchors.values()}
    method = question["action"]["method"]
    sites = [row for row in _clauses(question, method) if row["id"] in question["source_sites"]]
    present, absent = branch_sites(sites, question["formal"])
    effects = [row for row in present if _MOVEMENT.search(row["text"])]
    if not present:
        return
    reader = _select(prose, question, ask, "order_observer",
                     "Which call reads the current keys in their order without changing them?",
                     {name: (_call(call), name) for name, call in question["readers"].items() if name in readers})
    if reader is None:
        return
    observer = _source(prose, question, ask, reader, "order_premise",
                       f"Which clause describes the order returned by {reader}?", contains=(reader,))
    if observer is None:
        return
    fragment = next(row["text"] for row in question["clauses"] if row["id"] == observer)
    endpoints = _axis(fragment)
    possible_effects = {}
    for row in effects:
        mentions = [_mentions(row["text"], name) for name in endpoints]
        if mentions.count(True) == 1:
            operation = ("move_first", "move_last")[mentions.index(True)]
            possible_effects[row["id"]] = (row["text"], (row, operation))
        elif _NO_CHANGE.search(row["text"]):
            possible_effects[row["id"]] = (row["text"], (row, "preserve"))
    chosen = _select(prose, question, ask, "position_effect",
                     f"Which description states the effect of a successful {method} call?", possible_effects)
    result_sites = [row for row in present if re.search(r"\breturns?\b", row["text"], re.IGNORECASE)]
    result = next(iter(result_sites), None) if len(result_sites) == 1 else None
    if chosen is None and result is None:
        return
    positive = chosen[0] if chosen else result
    negative = absent[0] if len(absent) == 1 else None
    lookup = _lookup_scope(sites, method, result, negative)
    for name, anchor in anchors.items():
        if anchor["reader"] != reader:
            continue
        order, key = anchor["hit_read"]["expect"]["return"], anchor["key"]
        effect = chosen[1] if chosen else "open"
        if (effect == "move_first" and order[0] == key) or (effect == "move_last" and order[-1] == key):
            continue
        yield {"decision": "bind", "reader": reader, "observer_clause": observer, "guard_clause": positive["id"],
               "hit_clause": (result or positive)["id"], "miss_clause": (negative or positive)["id"], "anchor": name,
               "hit_result_open": result is None,
               "miss_call_authorized": bool(negative or anchor["negative_outcome"] is not None),
               "miss_returns_none": bool(negative and _NO_RESULT.search(negative["text"])),
               "miss_effect_clause": negative["id"] if negative and _NO_CHANGE.search(negative["text"]) else None,
               "lookup_clause": lookup,
               "relative_clause": question["relative_clause"] if chosen and len(order) >= 3 else None,
               "effect": {"operation": effect, **({"clause": positive["id"]} if chosen else {})}}


def offers(prose, question, ask, *, staged=False):
    if question.get("prospective_branch"):
        yield from _branch_offers(prose, question, ask)
    elif question["kind"] == "ordered_membership":
        yield from _ordered_offers(prose, question, ask, staged=staged)
    else:
        offer = binding(prose, question, ask)
        if offer is not None:
            yield offer


def binding(prose, question, ask):
    if question["kind"] == "prior_read_effect":
        return _reference(prose, question, ask)
    return _ordered(prose, question, ask)


def review_sheet(signatures, question, plan):
    """Ask about source roles and setup permission before evaluating their consequences."""
    relation = plan["relation"]
    chosen = relation["binding"]
    action = question["action"]["method"]
    scopes = {action}
    setup = {}
    if question["kind"] == "prior_read_effect":
        readers = question["readers"]
        source = readers[chosen["result_from"]]["call"]
        scopes.add(source["method"])
        roles = {"returns_prior_reading_from": _call(source), "effect": chosen["effect"]}
        if "target" in chosen:
            target = readers[chosen["target"]]["call"]
            scopes.add(target["method"])
            roles["affected_reading"] = _call(target)
        for preserved in chosen.get("preserved", ()):
            reader = readers[preserved["slot"]]["call"]
            scopes.add(reader["method"])
            roles.setdefault("preserves", []).append(_call(reader))
        setup = {name: item for name, item in relation["setup"].items()}
    else:
        reader = chosen["reader"]
        scopes.add(reader)
        roles = {"argument": question["formal"], "order_observer": reader,
                 "present_effect": chosen["effect"]["operation"]}
        if chosen.get("relative_clause"):
            roles["preserve_other_members_order"] = True
        if chosen.get("miss_effect_clause"):
            roles["preserve_on_absence"] = True
        hit = plan["laws"].get("hit_result", {}).get("source", {})
        if "producing_formal" in hit:
            producer = hit["stored_value_from"]["method"]
            scopes.add(producer)
            roles["present_result_from"] = {"producer": producer, "formal": hit["producing_formal"]}
        anchor = question.get("anchors", {}).get(chosen.get("anchor"), {})
        if augmentation := anchor.get("augmentation"):
            scopes.add(augmentation["call"]["method"])
            setup["added_operation"] = {"call": _call(augmentation["call"]), "citation": augmentation["source"]["id"],
                                        "insertion_position": augmentation["position"]}
        if "before_hit" in chosen:
            given = question["given"]
            order = next((name for name, members in question["order_hypotheses"].items()
                          if state_contract._json(members) == state_contract._json(chosen["before_hit"])), None)
            setup["hypothesized_order"] = {"constructor": given["construct"], "calls": [_call(step) for step in given["steps"]],
                                           "order_role": order, "fresh_receiver_starts_empty": not chosen["before_miss"]}
            scopes.update(step["method"] for step in given["steps"])
    citations = {name: entry["source"]["id"] for name, entry in plan["laws"].items()}
    relevant = [row for row in question["clauses"] if row["id"] in citations.values() or row["method"] in scopes]
    return {
        "protocol": "receiver_public_source_review/1",
        "instructions": (
            "Review only the proposed source roles and any hypothesized setup against the quoted instructions. "
            "Original worked outcomes are fixed; the compiler computes all predictions from them. "
            "Confirm when the clauses authorize the roles and any stated setup assumption, dissent on a source "
            "conflict, and abstain if a required role or permission is open. Cite the clause in your reason."
        ),
        "action": action, "declarations": [signatures[name] for name in sorted(scopes)],
        "roles": roles, "citations": citations, "source": relevant,
        **({"setup_assumptions": setup} if setup else {}),
    }



def review_bindings(question, plan, sheet):
    """Require the independent reader to identify who does what at the cited source."""
    proposed = plan["relation"]["binding"]
    action = question["action"]["method"]
    laws = {name: law["source"] for name, law in plan["laws"].items()}
    selected = {}
    details = {}

    def identify(slot, actor, meaning, citation, options, description):
        selected[slot] = {"actor": actor, "meaning": meaning, "citation": citation}
        details[slot] = {"question": description, "meanings": options}

    if question["kind"] == "prior_read_effect":
        readers = question["readers"]
        source = proposed["result_from"]
        meanings = {_call(readers[name]["call"]): "returns the prior value of this read" for name in question["result_roles"]}
        identify("return_source", action, _call(readers[source]["call"]), laws["return_prior"]["id"], meanings,
                 "Which action returns a prior reading, which public read supplies it, and what instruction says so?")
        if "target_effect" in laws:
            target = _call(readers[proposed["target"]]["call"])
            meanings = {f"{kind}: {target}": f"{kind} the reading at this observer" for kind in ("copy", "preserve")}
            identify("effect", action, f"{proposed['effect']}: {target}", laws["target_effect"]["id"], meanings,
                     "Which action copies to or preserves the named read, and what instruction says so?")
        for index, row in enumerate(proposed.get("preserved", ()), 1):
            target = _call(readers[row["slot"]]["call"])
            identify(f"preservation_{index}", action, target, row["action_clause"], {target: "preserves this additional reading"},
                     "Which action preserves the additional read, and what instruction says so?")
    else:
        effect = proposed["effect"]["operation"]
        if "hit_effect" in laws:
            identify("present_effect", action, effect, laws["hit_effect"]["id"],
                     {"move_first": "move a present member first", "move_last": "move a present member last",
                      "preserve": "leave a present member in position"},
                     f"Which action has this effect on already-present membership during {action}, and what instruction says so?")
        if "miss_effect" in laws:
            identify("absent_effect", action, "preserve", laws["miss_effect"]["id"], {"preserve": "preserve public order"},
                     f"Which action preserves order on an absence during {action}, and what instruction says so?")
        if "hit_result" in laws:
            identify("present_result", action, "read_member", laws["hit_result"]["id"], {"read_member": "return the present member's value"},
                     "Which action returns the present member's stored value, and what instruction says so?")
        if "miss_result" in laws:
            identify("absent_result", action, "absent_result", laws["miss_result"]["id"], {"absent_result": "the absence return"},
                     "Which action has the absent-member return, and what instruction says so?")
        if "producer_premise" in laws.get("hit_result", {}):
            hit = laws["hit_result"]
            producer = hit["stored_value_from"]["method"]
            formal = hit["producing_formal"]
            identify("value_producer", producer, formal, hit["producer_premise"]["id"], {formal: "the stored value parameter"},
                     "Which producing call receives the value in this parameter, and what instruction says so?")
    methods = [name for declaration in sheet["declarations"] if (match := re.search(r"\bdef\s+(\w+)", declaration))
               for name in (match[1],)]
    citations = list(dict.fromkeys(row["id"] for row in sheet["source"]))
    forms = {slot: state_proposal._object({"actor": {"enum": methods}, "meaning": {"enum": list(values["meanings"])},
                                         "citation": {"enum": citations}}) for slot, values in details.items()}
    return {**sheet, "identifications": details}, selected, {"anyOf": [
        state_proposal._object({"decision": {"enum": ["confirm"]}, "reason": state_proposal._TEXT,
                                "bindings": state_proposal._object(forms)}),
        state_proposal._object({"decision": {"enum": ["abstain", "dissent"]}, "reason": state_proposal._TEXT}),
    ]}
