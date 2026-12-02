"""Closed ground-witness wire for the ordinary coverage route (not the opt-in frame).

``receiver_semantic_propose`` uses the local cassette's outer {"answer": ...}.
The answer form is sent in the decoder schema, not only described by the prompt.
The author request keys are instructions, supplied_lines ([{line,text}]),
declared_methods, protocol and coverage (the rebuilt review-needed receipt).
The answer is {"decision":"abstain","reason":TEXT} or
{"decision":"propose","witnesses":[WITNESS,...]}, one per requested case ID (up
to four cases). Every record has closed fields.
WITNESS = {"case":ID,"steps":[CALL,...],"required_point":INDEX,
"observed_point":INDEX, optional "contrast_point":INDEX, "construct":INVOCATION}.
CALL = {"method":PUBLIC_NAME,"args":[VALUE,...],"source_lines":[LINE,...],
optional "kwargs":[{"name":NAME,"value":VALUE},...], "expect_return":VALUE}.
INVOCATION is CALL without method or expect_return. Keyword order is significant;
repeated keyword names, case IDs and source references are refused. Indices are
zero-based; source lines are one-based references to the exact supplied prose.
There are at most 12 steps, 12 args and 12 kwargs per invocation and 1–8 source
references. VALUE is null, Boolean, a signed 32-bit integer, a string of at most
120 characters, or an array of depth at most 2 and at most 8 elements per level.
Keyword names are at most 80 characters. Only scalar terminals can enter the
relational language. No maps, handles, exceptions, or model-defined relations
are supported on this author wire.
The required case formal is bound by the actual public signature and compared at
its exact JSON type; the recipe does not coerce True to 1, parse strings as numbers
or obtain values from an implementation. A literal return already read from the
case may be omitted. A compound case's observed point is immediately after its
required point and terminates that same history. An explicit contrast is an
asserted earlier occurrence of the same call with a distinct same-sort result.
Without one the compiler looks only in the original checked public specifications.

``receiver_semantic_review`` still takes {"answer":{"decision":"confirm"|
"dissent"|"abstain","reason":TEXT}}. Its neutral request has instructions,
supplied_intent (original prose), declared_methods, frame (without authority),
citations (obligations/definitions/probes/experiments), grounded_probes,
counterfactuals, grounding, coverage, coverage_witnesses and witness_recipe.
``coverage_witnesses`` is [{obligation,source,witnesses:[{probe,separates,
action_point,terminal_point}]}]. ``witness_recipe`` is {protocol,basis,probes},
keyed by compiler probe ID; each origin has case, required_point, observed_point,
prefix (digest), expected, step_sources (one citation list per step),
construct_sources, roles ({observation,contrast}), and contrast
({origin,history,point,prefix,expected}). Contrast origin is public_histories
(history is its zero-based receipt index) or proposed_prefix (history is null).
Both predicted values, all required outcomes and their scopes are for independent
review against the original. Never replay a prior verdict as if it reviewed this
newly assembled sheet.
"""

from __future__ import annotations

from . import receiver_coverage as coverage, semantic_contract, state_contract, state_proposal

PROTOCOL = "receiver.coverage.witness/1"
INDEPENDENT = "receiver.coverage.witness/2"
_MAX_STEPS = 12
_SCALAR = {"anyOf": [
    {"type": "null"}, {"type": "boolean"},
    {"type": "integer", "minimum": -2147483648, "maximum": 2147483647},
    {"type": "string", "maxLength": 120},
]}


def _array(items, maximum, minimum=0):
    return {"type": "array", "items": items, "minItems": minimum, "maxItems": maximum}


def _record(required, **optional):
    return {**state_proposal._object(required), "properties": {**required, **optional}}


_VALUE = {"anyOf": [*_SCALAR["anyOf"], _array({"anyOf": [*_SCALAR["anyOf"], _array(_SCALAR, 8)]}, 8)]}
_POINT = {"type": "integer", "minimum": 0, "maximum": _MAX_STEPS - 1}
_KEYWORDS = _array(_record({"name": {"type": "string", "minLength": 1, "maxLength": 80}, "value": _VALUE}), 12)


def form(context, signatures, line_count, *, independent=False):
    invoke = {"args": _array(_VALUE, 12),
              "source_lines": _array({"type": "integer", "minimum": 1, "maximum": line_count}, 8, 1)}
    call = _record({"method": {"enum": [n for n in signatures if not n.startswith("_")]}, **invoke},
                   kwargs=_KEYWORDS, expect_return=_VALUE)
    cases = [case["id"] for case in context["obligations"]]
    witness = _record({"case": {"enum": cases}, "steps": _array(call, _MAX_STEPS, 1),
                       "required_point": _POINT, "observed_point": _POINT},
                      contrast_point=_POINT, construct=_record(invoke, kwargs=_KEYWORDS))
    return {"anyOf": [
        _record({"decision": {"enum": ["propose"]},
                 "witnesses": _array(witness, len(cases), 1 if independent else len(cases))}),
        _record({"decision": {"enum": ["abstain"]}, "reason": state_proposal._TEXT}),
    ]}


INSTRUCTIONS = (
    "Supply only missing finite public witnesses, one per requested case ID, or abstain. "
    "Start each ordered steps list on a fresh receiver; use only declared public calls and small legal values. "
    "Pass the exact typed case value to its declared parameter at required_point. Give expect_return for "
    "the required and observed points; omit the required return if the request already gives literal_return. "
    "For following_state, observed_point immediately follows required_point; otherwise they coincide. "
    "End the history at observed_point, with a scalar return there. Optional kwargs is a list of name/value "
    "pairs in call order. Optional construct supplies the constructor args and its source_lines. "
    "Cite each action and any asserted return with one-based source_lines. Cite the case on its specific call "
    "and the stated projection on its observation. Give only returns determined by the original prose. "
    "Use an existing public specification for a contrast if it asserts the identical final call "
    "(same constructor and arguments) on a different prefix with a distinct scalar return of the same type. "
    "Otherwise include an earlier such call in your history, with its independently reviewable expect_return, "
    "cite the same projection for it, and give its zero-based contrast_point. Do not supply symbolic terms, inferred private state, "
    "an arbitrary rival value or authority. Abstain if no such grounded witness is supported."
)

INDEPENDENT_INSTRUCTIONS = (
    "Supply one finite public witness for each case you can establish from the quoted requirements. "
    "Leave an unsupported case out. Start each history on a fresh instance. Pass the exact case value "
    "to its declared parameter at required_point. At observed_point assert the action's return or the "
    "immediately following stated public read. Use the following read when supported, even if the "
    "action's return is unsettled. If the effect cannot be observed, retain the supported action return "
    "on its own. Omit unjudged returns. Cite the exact source lines for each call and outcome. "
    "If available, contrast_point may name an earlier grounded return of the same call and sort. "
    "A contrast is optional. Invent neither outcomes nor operation semantics."
)


class Refusal(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code


def _require(ok, code, detail):
    if not ok:
        raise Refusal(code, detail)


def _refs(numbers, lines):
    _require(len(set(numbers)) == len(numbers) and all(lines[n - 1].strip() for n in numbers),
             "source", "Expected unique nonblank source lines")
    return [{"line": n, "text": lines[n - 1]} for n in numbers]


def _invocation(row):
    kwargs = {}
    for entry in row.get("kwargs", ()):
        name = entry["name"]
        _require(name.isidentifier(), "public_operation", f"Invalid keyword: {name!r}")
        _require(name not in kwargs, "duplicate_keyword", f"Repeated keyword: {name}")
        kwargs[name] = entry["value"]
    return {"args": row["args"], "kwargs": kwargs}


def _match_key(history, point):
    return semantic_contract._wire([coverage._constructor(history), state_contract.step_identity(history["steps"][point])])


def _contrast(row, history, index, originals):
    """A rival role is a checked public point, not a free counterfactual value."""
    value = history["steps"][index]["expect"]["return"]
    key = _match_key(history, index)
    prefix = semantic_contract._wire(coverage._prefix(history, index))
    if "contrast_point" in row:
        point = row["contrast_point"]
        _require(point < row["required_point"], "no_grounded_alternative", "Contrast must precede the case action")
        choices = [("proposed_prefix", None, history, point)]
    else:
        choices = (("public_histories", number, prior, point) for number, prior in enumerate(originals)
                   for point in range(len(prior["steps"])))
    for origin, number, prior, point in choices:
        expect = prior["steps"][point].get("expect", {})
        if ("return" in expect and type(expect["return"]) is type(value) and expect["return"] != value
                and _match_key(prior, point) == key and semantic_contract._wire(coverage._prefix(prior, point)) != prefix):
            return expect["return"], {"origin": origin, "history": number, "point": point,
                                      "prefix": semantic_contract._digest(coverage._prefix(prior, point)),
                                      "expected": expect["return"]}
    raise Refusal("no_grounded_alternative", "No same-call, distinct-prefix return of the same exact scalar type")


def _ground(row, case, lines, methods, context, *, independent=False):
    required, observed = row["required_point"], row["observed_point"]
    compound = "following_state" in case["channels"]
    allowed_points = {required, required + 1} if compound and independent else {required + int(compound)}
    _require(observed == len(row["steps"]) - 1 and observed in allowed_points,
             "coverage_gap", "The required and observed channels must terminate the same ordered history")
    citations = [_refs(step["source_lines"], lines) for step in row["steps"]]
    history = {"steps": []}
    constructor_refs = []
    if "construct" in row:
        history["construct"] = _invocation(row["construct"])
        constructor_refs = _refs(row["construct"]["source_lines"], lines)
    if "construct" in row or "__init__" in methods:
        state_contract._construct(history, methods)
    for point, item in enumerate(row["steps"]):
        step = {"method": item["method"], **_invocation(item)}
        if "expect_return" in item:
            step["expect"] = {"return": item["expect_return"]}
        if point == required and "literal_return" in case and "expect" not in step:
            step["expect"] = {"return": case["literal_return"]}
        checked = state_contract._checked(step, {"case": case["id"], "point": point}, methods)
        history["steps"].append(checked)
    terminal = history["steps"][observed]
    if independent:
        action = history["steps"][required]
        _require(action["method"] == case["method"], "coverage_gap", "Required point must call the covered method")
        bound = methods[action["method"]].bind(None, *action["args"], **action["kwargs"]).arguments
        _require(case["parameter"] in bound and
                 state_contract._json(bound[case["parameter"]]) == state_contract._json(case["case"]),
                 "coverage_gap", "The action must bind the exact typed case argument")
        if "literal_return" in case:
            _require(state_contract.outcome_verdict(action["expect"], {"return": case["literal_return"]}) == "passed",
                     "history_conflict", "The action return contradicts the literal source case")
        channels = ["action_return"] if "expect" in action else []
        if observed != required:
            _require(terminal["method"] in case["observer_methods"], "coverage_gap", "Use a declared source-linked read")
            channels.append("following_state")
    else:
        points, conflicts = coverage._case_points(case, [history], methods)
        _require(not conflicts, "history_conflict", "The action return contradicts the literal source case")
        _require(any(p["action"] == required and p["point"] == observed for p in points),
                 "coverage_gap", "No joined return and observation on the requested exact typed case argument")
        channels = case["channels"]
    _require(case["source"]["line"] in row["steps"][required]["source_lines"], "coverage_gap",
             "The required point must cite the case line")
    _require("return" in terminal.get("expect", {}), "coverage_gap", "The observed point needs a returned value")
    expected = terminal["expect"]["return"]
    _require(type(expected) in coverage._SCALAR_SORTS, "unsupported_terminal", "Expected an exact scalar observation")
    if observed != required:
        projection_lines = {s["line"] for s in case["observer_sources"][terminal["method"]]}
        _require(projection_lines.intersection(row["steps"][observed]["source_lines"]), "coverage_gap",
                 "The observation must cite an authorized projection source")
    try:
        rival, contrast = _contrast(row, history, observed, context["public_histories"])
    except Refusal:
        if not independent or "contrast_point" in row:
            raise
        rival, contrast = None, None
    if observed != required and contrast is not None and contrast["origin"] == "proposed_prefix":
        _require(projection_lines.intersection(row["steps"][contrast["point"]]["source_lines"]), "source",
                 "The contrast point must also cite the authorized projection")
    prefix = semantic_contract._digest(coverage._prefix(history, observed))
    execution = coverage._plain(history)
    del execution["steps"][observed]["expect"]  # the finite relation predicts the terminal
    authorities = {}
    if independent:
        for channel in channels:
            point = required if channel == "action_return" else observed
            authorities[channel] = {
                "kind": ("exact_literal_source" if channel == "action_return" and "literal_return" in case else
                         "independently_reviewed_finite_assertion"),
                "scope": "exact_public_prefix",
                "point": point,
                "source": citations[point],
                "prefix": semantic_contract._digest(coverage._prefix(history, point)),
            }
    return (expected, rival, execution, {"case": case["id"], "required_point": required,
                                         "observed_point": observed, "prefix": prefix, "expected": expected,
                                         "contrast": contrast,
                                         **({"channels": channels, "channel_authorities": authorities} if independent else {}),
                                         "step_sources": citations, "construct_sources": constructor_refs})


def assemble(rows, context, lines, methods, *, independent=False):
    """Produce unconfirmed compiler-owned terms, policy and public probe origins."""
    indexed = {}
    for row in rows:
        _require(row["case"] not in indexed, "duplicate_case", f"Repeated case: {row['case']}")
        indexed[row["case"]] = row
    cases = context["obligations"]
    requested = {case["id"] for case in cases}
    _require(indexed.keys() <= requested if independent else indexed.keys() == requested,
             "coverage_gap", "Expected one witness per claimed case")
    role = {"sort": "public_prefix", "domain": []}
    roles = {"event": role}
    obligations, probes, sites, origins = [], [], [], {}
    citations = {"obligations": {}, "definitions": {}, "probes": {}, "experiments": {}}
    for case in cases:
        if case["id"] not in indexed:
            continue
        expected, rival, history, origin = _ground(
            indexed[case["id"]], case, lines, methods, context, independent=independent,
        )
        prefix = origin["prefix"]
        _require(prefix not in role["domain"], "duplicate_witness", "Two cases claim the same terminal prefix")
        role["domain"].append(prefix)
        sort = coverage._SCALAR_SORTS[type(expected)]
        output, intended, alternate = (label + "_" + sort for label in ("result", "at_observation", "at_other_event"))
        contrasted = origin["contrast"] is not None
        declarations = [(output, [expected, rival] if contrasted else [expected]), (intended, [expected])]
        if contrasted:
            declarations.append((alternate, [rival]))
        for name, values in declarations:
            domain = roles.setdefault(name, {"sort": sort, "domain": []})["domain"]
            for value in values:
                if value not in domain:  # homogeneous exact scalar type
                    domain.append(value)
        name = "outcome:" + prefix
        pid = "coverage:" + prefix
        predicate = {"op": "implies", "args": [coverage._eq("event", prefix),
                     {"op": "eq", "args": [{"ref": output}, {"ref": intended}]}]}
        obligations.append({"id": name, "predicate": predicate})
        if contrasted:
            sites.append({"id": "other_event:" + prefix, "operator": "substitute_reference", "owner": "obligation",
                          "name": name, "path": ["args", 1, "args", 1], "alternatives": [{"ref": alternate}]})
        probes.append({"id": pid, "mode": "receiver", "output": output,
                       "bind": {"event": prefix, intended: expected, **({alternate: rival} if contrasted else {})},
                       "execution": {"history": history, "point": origin["observed_point"]}})
        origins[pid] = {**origin, "roles": {"observation": intended, **({"contrast": alternate} if contrasted else {})}}
        # Aggregate citations by source line only after verifying all per-point refs.
        # Per-point origin remains separate so an unrelated occurrence cannot cite for it.
        observed_refs = origin["step_sources"][origin["observed_point"]]
        required_refs = origin["step_sources"][origin["required_point"]]
        citations["obligations"][name] = list({r["line"]: r for r in [*required_refs, *observed_refs]}.values())
        citations["probes"][pid] = list({r["line"]: r for r in [*origin["construct_sources"],
                                             *(r for refs in origin["step_sources"] for r in refs)]}.values())
    for probe in probes:
        for name, declaration in roles.items():
            if name != probe["output"]:
                probe["bind"].setdefault(name, declaration["domain"][0])
    return {
        "contract": {"format": "semantic.contract/1", "id": "coverage:" + context["basis"],
                     "roles": roles, "definitions": {}, "obligations": obligations},
        "policy": {"format": "semantic.policy/1", "sites": sites},
        "probes": probes, "citations": citations,
    }, {"protocol": INDEPENDENT if independent else PROTOCOL, "basis": context["basis"], "probes": origins}
