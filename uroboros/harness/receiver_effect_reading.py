"""Interpret a source reading of one bound public observation.

Forecasts name diagnostic alternatives. Only the typed answer and its
independent review can turn a result into a checked public expectation.
"""

from . import receiver_keyed, receiver_program, semantic_contract, state_proposal

PROTOCOL = "receiver_source_revision/6"
CHOICE = "receiver_history_effect_choice"
ADJUDICATION = "receiver_history_effect_adjudication"
ADJUDICATION_REVIEW = "receiver_history_effect_adjudication_review"

OPEN = {"reader_abstained", "source_insufficiency_reported", "setup_judgment_open", "review_abstain"}


def form(signatures, question, sources, checked):
    _, annotation = receiver_keyed._signature(signatures, question["call"]["method"])
    returned = receiver_program._return_types(annotation)
    outcomes = [state_proposal._object({"raises": {"type": "string", "minLength": 1, "maxLength": 80}})]
    outcomes.extend(state_proposal._object({"return": {"type": kind}}) for kind, cls in (
        ("integer", int), ("boolean", bool), ("string", str), ("null", type(None)),
    ) if cls in returned)
    lines = {"type": "array", "minItems": 1, "maxItems": 8, "items": {"enum": list(sources)}}
    cited = {"outcome": {"anyOf": outcomes}, "lines": lines}
    cases = [
        state_proposal._object({"decision": {"enum": ["required"]}, **cited}),
        state_proposal._object({"decision": {"enum": ["permitted"]}, "exhaustive": {"type": "boolean"},
                                "options": {"type": "array", "minItems": 2, "maxItems": 8,
                                            "items": state_proposal._object(cited)}}),
        state_proposal._object({"decision": {"enum": ["insufficient_source", "abstain"]},
                                "reason": state_proposal._TEXT}),
    ]
    if len(question["prefix"]) > checked:
        cases.append(state_proposal._object({"decision": {"enum": ["setup_open"]},
                     "step": {"enum": list(range(checked + 1, len(question["prefix"]) + 1))},
                     "reason": state_proposal._TEXT}))
    return {"anyOf": cases}


def _named_outcome(outcome):
    return "raises" not in outcome or outcome["raises"].isidentifier()


def same_expectation(left, right):
    def normal(expectation):
        return semantic_contract._wire({key: sorted(map(semantic_contract._wire, values))
                                        for key, values in sorted(expectation.items())}
                                       if "any_of" in expectation else expectation)

    return normal(left) == normal(right)


def judgment(answer, question, sources):
    """Compile only typed claims. Each permitted member must name a live rival."""
    decision = answer["decision"]
    if decision == "setup_open":
        step = answer["step"]
        return {"standing": "setup_judgment_open", "step": step, "call": question["prefix"][step - 1]}
    if decision == "insufficient_source":
        return {"standing": "source_insufficiency_reported"}
    if decision == "abstain":
        return {"standing": "reader_abstained"}
    forecasts = {semantic_contract._wire(group["expected"]): group["members"] for group in question["choices"].values()}
    options = answer["options"] if decision == "permitted" else [answer]
    cited = [{"outcome": option["outcome"], "clauses": [
        {"line": line, "text": sources[line]} for line in dict.fromkeys(option["lines"])
    ]} for option in options]
    names = [semantic_contract._wire(option["outcome"]) for option in options]
    if not all(_named_outcome(option["outcome"]) for option in options):
        return {"standing": "invalid_source_judgment"}
    if decision == "permitted" and (len(set(names)) != len(names) or any(name not in forecasts for name in names)):
        return {"standing": "invalid_source_judgment"}
    expectation = options[0]["outcome"]
    if decision == "permitted":
        outcomes = [option["outcome"] for option in options]
        expectation = {"any_of": outcomes}
        if not answer["exhaustive"]:
            expectation["domain"] = outcomes
    return {"standing": "source_judgment_proposed", "expect": expectation, "cited_outcomes": cited,
            "compatible_hypotheses": list(dict.fromkeys(member for name in names for member in forecasts.get(name, ()))),
            "outside_scope": [member for name, members in forecasts.items() if name not in names
                              for member in members] if "domain" in expectation else [],
            "forecast": "compatible" if all(name in forecasts for name in names) else "outside_forecasts"}
