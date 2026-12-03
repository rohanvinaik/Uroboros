"""Compare receiver source hypotheses on legal public calls before independent review.

The diagnostic forecasts and dependency checks only pose a source question.
They do not create public observations, intended outcomes or extra histories.
A changed earlier operation can anchor a dispute when restoring its old
transition changes the revised prediction at the reached point.
Once a finite outcome is confirmed, change only the reached transition on
that prefix to test whether its otherwise unseen effect can be observed.
"""

from copy import deepcopy
from itertools import chain, islice

from . import (
    receiver_coverage_recipe,
    receiver_effect_basis,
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
            search = {**search, "unavailable": str(error)}
    return {"standing": "question" if question else "no_separator", "original": original_id,
            "candidates": candidates, "unresolved": unresolved, "variant_work": work,
            "variant_bounded": capped, "search": search, "question": question}


def effect_basis(signatures, catalog, original, search):
    """Keep the first-stage readings as executable hypotheses, including the rejected draft."""
    return {identity: (receiver_program._normalize(candidate.get("proposal", original), catalog, signatures), {})
            for identity, candidate in search["candidates"].items()}


def _advance(program, signatures, prefix, replacements):
    calls = [receiver_intake._call(program, signatures, step, literal_defaults=True) for step in prefix]
    state, steps, links = receiver_program._history(
        program, receiver_intake._start(program), calls, prior_operations=replacements,
    )
    if len(steps) != len(prefix) or any("return" not in step.get("expect", {}) for step in steps):
        raise ValueError("The diagnostic cannot legally continue this prefix.")
    return state, [step["expect"] for step in steps], links[-1]["law"]


def _observer_readings(program):
    for method, operation in program["methods"].items():
        return_types = receiver_program._return_types(operation["return_sort"])
        for index, branch in enumerate(operation["branches"]):
            if branch["effect"]["op"] != "identity" or branch["outcome"]["op"] != "return":
                continue
            for sort, value_type in receiver_program._TYPES.items():
                if value_type not in return_types:
                    continue
                terms = receiver_intake._terms(program["state"], operation["parameters"], sort)
                for term in terms:
                    if term["op"] in {"literal", "arg"} or term == branch["outcome"]["value"]:
                        continue
                    observed = deepcopy(operation)
                    observed["branches"][index]["outcome"] = {"op": "return", "value": term}
                    yield method, observed, {"method": method, "law": branch["id"], "value": term}


def _observer_audit(program, signatures, histories, prefix, replacements, *, typed_expectations=False):
    """Recheck unchanged explicit evidence with diagnostic effects limited to their prefix."""
    def identity(step):
        return state_contract._json(state_contract.step_identity(step, include_event=False))

    expected = list(map(identity, prefix))
    for history in histories:
        actual = list(map(identity, history["steps"]))
        applicable = {} if any(history.get("construct", {}).values()) else {
            point: operation for point, operation in replacements.items()
            if expected[:point + 1] == actual[:point + 1]
        }
        yield from receiver_intake.replay(program, signatures, [history], literal_defaults=True,
                                         prior_operations=applicable, typed_expectations=typed_expectations)


def _add_observer_pairs(signatures, histories, prefix, programs, viable, pairs, sites, limit, *,
                        typed_expectations=False):
    """Keep the same typed observer on both sides of one effect contrast."""
    work, rejected = 0, []
    for left, right in list(pairs):
        (program, laws), base_replacements = viable[left]
        _, altered_replacements = viable[right]
        for method, operation, observer in _observer_readings(program):
            if work >= limit:
                return work, rejected
            work += 1
            observed = {**program, "methods": {**program["methods"], method: operation}}
            for replacements in (base_replacements, altered_replacements):
                audit = list(_observer_audit(observed, signatures, histories, prefix, replacements,
                                             typed_expectations=typed_expectations))
                if any(row["standing"] != "consistent" for row in audit):
                    rejected.append({"pair": [left, right], "observer": observer, "checks": audit})
                    break
            else:
                _add_observer_pair(signatures, prefix, programs, viable, pairs, sites, left, right, observed, observer)
    return work, rejected


def _add_observer_pair(signatures, prefix, programs, viable, pairs, sites, left, right, observed, observer):
    (program, laws), base_replacements = viable[left]
    _, altered_replacements = viable[right]
    try:
        base_state, original, _ = _advance(program, signatures, prefix, base_replacements)
        _, alternative, _ = _advance(observed, signatures, prefix, base_replacements)
        after, altered, _ = _advance(observed, signatures, prefix, altered_replacements)
    except (KeyError, StopIteration, TypeError, ValueError):
        return
    if (semantic_contract._wire(original) != semantic_contract._wire(alternative)
            or semantic_contract._wire(alternative) != semantic_contract._wire(altered)):
        return
    first = semantic_contract._digest([left, observer])
    second = semantic_contract._digest([right, observer])
    programs[first], programs[second] = (observed, base_state), (observed, after)
    viable[first], viable[second] = ((observed, laws), base_replacements), ((observed, laws), altered_replacements)
    sites[second] = {**sites[right], "base": first, "retained_base": left,
                     "observer": {**observer, "source": laws[observer["law"]]["source"]["clauses"]}}
    if [first, second] not in pairs:
        pairs.append([first, second])


def _effect_dependencies(signatures, catalog, history, question, variants, viable, clauses):
    groups = []
    authored = {clause["line"]: clause for clause in catalog["clauses"]}
    for left, right in question["separates_effects"]:
        variant = variants[right]
        effect_sources = [clause for clause in clauses if clause["line"] in variant["source"]]
        method = question["call"]["method"]
        observer_lines = {line for identity in (left, right)
                          for line in _citations(viable[identity][0][1], question["observer_laws"][identity])
                          if receiver_program._citation_applies(authored[line], method)}
        observers = [{"line": line, "text": authored[line]["text"]} for line in sorted(observer_lines)]
        if not effect_sources or not observers:
            continue
        group = {"effect": {"step": variant["step"], "method": variant["method"], "source": effect_sources},
                 "observer": {"step": len(question["prefix"]), "method": method, "source": observers}}
        if group not in groups:
            groups.append(group)
    return receiver_effect_basis.freeze(signatures, history, question, groups) if groups else None


def effect(signatures, catalog, histories, previous, basis, *, scoped=False, typed_expectations=False):
    """Seek a separator attributable to the observed event's state effect."""
    trace = previous["traces"][previous["selected"][-1]]
    index = len(trace["steps"]) - 1
    method = trace["steps"][index]["method"]
    prefix = [{key: value for key, value in step.items() if key in {"method", "args", "kwargs"}}
              for step in trace["steps"]]
    sites = {clause["line"] for clause in catalog["clauses"] if receiver_program._citation_applies(clause, method)}
    clauses = previous["laws"][previous["selected"][-1]]["source"]["clauses"]
    cited = sites & {clause["line"] for clause in clauses}
    checked = {i: step["expect"] for i, step in enumerate(trace["steps"]) if "expect" in step}
    programs, viable, sites_by_variant, pairs = {}, {}, {}, []
    contradicted, unavailable, effect_rejections, work = [], [], [], 0
    for identity, (reading, replacements) in basis.items():
        program, laws = reading
        try:
            state, predictions, law = _advance(program, signatures, prefix, replacements)
        except (KeyError, StopIteration, TypeError, ValueError):
            unavailable.append(identity)
            continue
        judgments = [state_contract.outcome_verdict(predictions[i], outcome) if typed_expectations else
                     "passed" if semantic_contract._wire(predictions[i]) == semantic_contract._wire(outcome) else "contradicted"
                     for i, outcome in checked.items()]
        if "contradicted" in judgments:
            contradicted.append(identity)
            continue
        if "unavailable" in judgments:
            unavailable.append(identity)
            continue
        programs[identity], viable[identity] = (program, state), (reading, replacements)
        if not (cited & _citations(laws, law)):
            continue
        operation = replacements.get(index, program["methods"][method])
        branch_index = next(i for i, branch in enumerate(operation["branches"]) if branch["id"] == law)
        for replacement in receiver_intake._effects(program["state"], operation["parameters"]):
            if work >= receiver_intake._LIMIT:
                break
            work += 1
            changed = deepcopy(operation)
            changed["branches"][branch_index]["effect"] = replacement
            variants = {**replacements, index: changed}
            try:
                after, results, _ = _advance(program, signatures, prefix, variants)
            except (KeyError, StopIteration, TypeError, ValueError):
                continue
            if (semantic_contract._wire(results) != semantic_contract._wire(predictions)
                    or state_contract._json(after) == state_contract._json(state)):
                continue
            variant = semantic_contract._digest([program, [[point, variants[point]] for point in sorted(variants)]])
            audit = list(_observer_audit(program, signatures, histories, prefix, variants,
                                         typed_expectations=typed_expectations))
            if any(row["standing"] != "consistent" for row in audit):
                effect_rejections.append({"base": identity, "variant": variant, "effect": replacement, "checks": audit})
                continue
            programs[variant], viable[variant] = (program, after), (reading, variants)
            pair = [identity, variant]
            if pair not in pairs:
                pairs.append(pair)
            sites_by_variant[variant] = {"base": identity, "step": index, "method": method, "law": law,
                                         "effect": replacement, "source": sorted(cited & _citations(laws, law))}

    retained = [identity for identity in basis if identity in viable]
    observer_work, observer_rejections = _add_observer_pairs(
        signatures, histories, prefix, programs, viable, pairs, sites_by_variant, receiver_intake._LIMIT - work,
        typed_expectations=typed_expectations,
    )
    question, search = None, {"edges": 0, "bounded": False}
    if len(prefix) >= receiver_program._MAX_STEPS:
        search = {**search, "bounded": True, "depth_limit": receiver_program._MAX_STEPS}
    elif pairs:
        try:
            question, search = receiver_intake.effect_question(
                programs, signatures, histories, prefix, pairs, distinct=scoped,
            )
            if scoped:
                alternatives = search["alternatives"]
                supported = []
                for candidate in alternatives:
                    dependency = _effect_dependencies(signatures, catalog, histories[-1], candidate,
                                                      sites_by_variant, viable, clauses)
                    if dependency is not None:
                        supported.append({**candidate, "dependency": dependency})
                search["alternatives"] = supported
                question = supported[0] if supported else None
        except (KeyError, StopIteration, TypeError, ValueError) as error:
            search = {**search, "unavailable": str(error)}
    standing = "question" if question else (
        "search_unavailable" if "unavailable" in search else
        "search_budget_reached" if search["bounded"] or work + observer_work >= receiver_intake._LIMIT else "no_separator"
    )
    record = {"standing": standing, "question": question,
              "anchor": {"step": index, "method": method, "history_sha256": semantic_contract._digest(trace["steps"])},
              "before": list(basis), "retained": retained,
              "contradicted": contradicted, "unavailable": unavailable, "effect_variants": sites_by_variant,
              "effect_rejections": effect_rejections,
              "variant_work": work, "observer_work": observer_work, "observer_rejections": observer_rejections,
              "variant_limit": receiver_intake._LIMIT, "search": search,
              "unresolved": {}}
    return record, viable
