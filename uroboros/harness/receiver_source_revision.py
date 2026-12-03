"""Compare receiver source hypotheses on legal public calls before independent review.

The diagnostic forecasts and dependency checks only pose a source question.
They do not create public observations, intended outcomes or extra histories.
A changed earlier operation can anchor a dispute when restoring its old
transition changes the revised prediction at the reached point.
"""

from itertools import chain, islice

from . import (
    receiver_coverage_recipe,
    receiver_intake,
    receiver_program,
    semantic_contract,
    state_contract,
    state_proposal,
)


def native_trial_histories(trace, lines):
    if set(trace) != {"steps"}:
        raise ValueError("Expected only steps on the verified nullary constructor")
    steps = []
    for raw in trace["steps"]:
        receiver_coverage_recipe._refs(raw["source_lines"], lines)
        steps.append({key: value for key, value in raw.items() if key != "source_lines"})
    return [{"steps": steps}]


def _history(signatures, histories):
    methods = {name: state_contract._signature(name, header) for name, header in signatures.items()}
    [history] = state_contract._evidence(state_contract._structured(histories), methods, signatures,
                                         allow_single=True, allow_unjudged=True)["histories"]
    return history


def _trial_history(prose, signatures, trial):
    if trial.get("protocol"):
        histories = native_trial_histories(trial["proposal"], prose.splitlines())
    else:
        histories, _ = state_proposal._translate([trial["proposal"]], prose.splitlines())
    return _history(signatures, histories)


def _predict(program, signatures, history, *, prior_operations=None):
    return receiver_intake.replay(program, signatures, [history], literal_defaults=True, hypothetical=True,
                                  prior_operations=prior_operations)


def _citations(laws, law):
    return {clause["line"] for clause in laws[law]["source"]["clauses"]}


def _storage_layout(program):
    state = program["state"]
    return state["kind"], state["sort"], state.get("key_sort")


def _relevance(signatures, finding, history, readings, predictions, index, *, legacy=False):
    (rejected, old_laws), (revised, new_laws) = readings
    before, after = predictions
    target = semantic_contract._wire(after[index]["prediction"])
    findings = {clause["line"]: clause for clause in finding["source"]}

    def source(old, new):
        return [clause for line, clause in findings.items()
                if line in _citations(old_laws, old) | _citations(new_laws, new)]

    point = history["steps"][index]["method"]
    if legacy:
        if direct := source(before[index]["law"], after[index]["law"]):
            return direct, {"kind": "public_outcome", "method": point}
    elif _storage_layout(rejected) != _storage_layout(revised):
        # These direct readings run independently. Substitution would mix
        # laws expressed over different state domains.
        return [], {"standing": "unavailable", "reason": "incompatible_storage_layout", "row": after[index]["row"]}
    else:
        replacement = _predict(revised, signatures, history, prior_operations={index: rejected["methods"][point]})
        if (len(replacement) > index and replacement[index]["standing"] == "predicted"
                and semantic_contract._wire(replacement[index]["prediction"]) != target
                and (direct := source(replacement[index]["law"], after[index]["law"]))):
            return direct, {"kind": "public_outcome", "method": point,
                            "restored_prediction": replacement[index]["prediction"]}
    dependencies = [(None, "__init__", source("initial", "initial"))]
    dependencies.extend((prior, step["method"], source(before[prior]["law"], after[prior]["law"]))
                        for prior, step in enumerate(history["steps"][:index]))
    for prior, method, clauses in dependencies:
        if not clauses and (prior is None or legacy):
            continue
        # A preceding call's citation only matters if its changed law can
        # actually affect the prediction on this same ordered prefix.
        if prior is None:
            comparison = _predict({**revised, "state": rejected["state"]}, signatures, history)
        else:
            comparison = _predict(revised, signatures, history,
                                  prior_operations={prior: rejected["methods"][method]})
        if (len(comparison) > index and comparison[index]["standing"] == "predicted"
                and semantic_contract._wire(comparison[index]["prediction"]) != target):
            if not legacy and prior is not None:
                clauses = source(comparison[prior]["law"], after[prior]["law"])
            if not clauses:
                continue
            return clauses, {"kind": "prior_transition", "method": method, "step": prior,
                             "restored_prediction": comparison[index]["prediction"]}
    return [], {}


def _compare_prefix(signatures, finding, history, readings, *, legacy=False):
    before, after = [_predict(program, signatures, history) for program, _ in readings]
    result = {"rejected_predictions": before, "revised_predictions": after}
    unrelated, unavailable = False, []
    for index, (old, new) in enumerate(zip(before, after, strict=False)):
        if (old["standing"] != "predicted" or new["standing"] != "predicted"
                or semantic_contract._wire(old["prediction"]) == semantic_contract._wire(new["prediction"])):
            continue
        clauses, dependency = _relevance(signatures, finding, history, readings, (before, after), index, legacy=legacy)
        if clauses:
            return {**result, "standing": "distinguishes", "row": old["row"], "source": clauses,
                    "construct": history.get("construct", {"args": [], "kwargs": {}}),
                    "prefix": [{key: value for key, value in step.items() if key != "source"}
                               for step in history["steps"][:index + 1]],
                    "revised_outcome": new["prediction"], "dependency": dependency}
        unrelated = True
        if dependency.get("standing") == "unavailable":
            unavailable.append(dependency)
    if unavailable:
        return {**result, "standing": "unavailable", "dependency_checks": unavailable}
    if any(row["standing"] == "unavailable" for row in [*before, *after]):
        return {**result, "standing": "unavailable"}
    return {**result, "standing": "source_scope_open" if unrelated else "no_separator"}


def _bounded_question(signatures, finding, history, readings, *, legacy=False):
    seeds = ([{"steps": [{key: value for key, value in step.items() if key != "expect"}
                         for step in history["steps"]]}]
             if history is not None and not any(history.get("construct", {}).values()) else [])

    def compare(steps):
        return _compare_prefix(signatures, finding, _history(signatures, [{"steps": steps}]), readings, legacy=legacy)

    question, work, bounded = receiver_intake._question(
        {"rejected": readings[0][0], "revised": readings[1][0]}, signatures, seeds,
        accepts=lambda steps: compare(steps)["standing"] == "distinguishes",
    )
    return (compare([*question["prefix"], question["call"]]) if question else None), {"work": work, "bounded": bounded}


def _reading_for_clause(reading, line):
    program, laws = reading
    scopes = {}
    if line in _citations(laws, "initial"):
        scopes["__init__"] = {key: value for key, value in program["state"].items() if key != "lines"}
    for method, operation in program["methods"].items():
        scoped = [{key: value for key, value in branch.items() if key != "id"}
                  for branch in operation["branches"] if line in _citations(laws, branch["id"])]
        if scoped:
            scopes[method] = scoped
    return scopes


def _changed_source_readings(readings, source):
    changes = []
    for clause in source:
        before, after = [_reading_for_clause(reading, clause["line"]) for reading in readings]
        if after and semantic_contract._wire(before) != semantic_contract._wire(after):
            changes.append({"clause": clause, "rejected": before, "revised": after})
    return changes


def compare(prose, signatures, catalog, finding, original, revised, *, legacy=False):
    """Find a reached distinction tied to the cited source or preserve the open question."""
    readings = [receiver_program._normalize(proposal, catalog, signatures) for proposal in (original, revised)]
    subjects = {"rejected_sha256": finding["rejected_proposal"], "revised_sha256": semantic_contract._digest(revised)}
    trial = finding.get("trial")
    history = None
    comparison = {"standing": "unavailable", "reason": "no_trial"}
    if trial:
        try:
            history = _trial_history(prose, signatures, trial)
        except (KeyError, TypeError, ValueError, state_contract._Refused) as error:
            comparison["reason"] = str(error)
        if history is not None:
            comparison = _compare_prefix(signatures, finding, history, readings, legacy=legacy)
            if comparison["standing"] == "distinguishes":
                return {**subjects, **comparison, "basis": "reviewer_trial"}
    searched, search = _bounded_question(signatures, finding, history, readings, legacy=legacy)
    if searched is None:
        return {**subjects, **comparison, "search": search,
                "direct_source": _changed_source_readings(readings, finding["source"])}
    return {**subjects, **searched, "basis": "bounded_public_search", "search": search,
            "suggested_trial": comparison}


def prospective(signatures, catalog, histories, finding, original):
    """Keep scoped hypothetical alternatives and seek one discriminating public history."""
    before = receiver_program._normalize(original, catalog, signatures)
    original_id = semantic_contract._digest(before[0])
    programs = {original_id: before[0]}
    candidates = {original_id: {"site": [], "source": finding["source"]}}
    unresolved = {}
    shapes = list(receiver_intake._convert_shape(original, signatures))
    neighborhood = chain(shapes, receiver_intake._alternatives(original, signatures, composed=True),
                         (item for shape, _ in shapes for item in receiver_intake._alternatives(
                             shape, signatures, composed=True,
                         )))
    limit = receiver_intake._LIMIT
    work, capped = 0, False
    for index, (proposal, site) in enumerate(islice(neighborhood, limit + 1)):
        if index == limit:
            capped = True
            break
        work += 1
        try:
            reading = receiver_program._normalize(proposal, catalog, signatures)
            token = semantic_contract._digest(reading[0])
            if token in candidates or token in unresolved:
                continue
            changed = _changed_source_readings((before, reading), finding["source"])
            if not changed:
                continue
            audit = receiver_intake.replay(reading[0], signatures, histories)
        except (KeyError, StopIteration, TypeError, ValueError):
            continue
        if any(item["standing"] == "contradicted" for item in audit):
            continue
        citations = {item["clause"]["line"] for item in changed}
        impacted_laws = [law for law in reading[1] if _citations(reading[1], law) & citations]
        candidate = {"proposal": proposal, "site": site, "source": [item["clause"] for item in changed],
                     "laws": impacted_laws, "given_checks": audit}
        if any(item["standing"] == "unavailable" for item in audit):
            unresolved[token] = candidate
            continue
        programs[token] = reading[0]
        candidates[token] = candidate

    question, search = None, {"edges": 0, "states": 0, "bounded": False}
    if len(programs) > 1:
        try:
            question, search = receiver_intake.reachable_question(
                programs, signatures, histories, original_id, {key: value.get("laws", ()) for key, value in candidates.items()},
            )
        except (KeyError, StopIteration, TypeError, ValueError) as error:
            search["unavailable"] = str(error)
    return {"standing": "question" if question else "no_separator", "original": original_id,
            "candidates": candidates, "unresolved": unresolved, "variant_work": work,
            "variant_bounded": capped, "search": search, "question": question}
