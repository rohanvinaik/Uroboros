"""Plan finite semantic questions without running an observer or a writer.

``plan(seated, family, epoch, limits=None)`` compares exact output membership
under the same authored probe bindings. The epoch's ``asked`` list prevents
reissuing a probe; it is not an answer and cannot exclude a rival. Limits are
``probes`` (default 32) and the evaluator's ``assignments`` and ``steps``.
Comparisons record known membership differences in ``differs`` and the
subset actionable in the authored mode in ``separates``. The minimum cover
over the remaining measured plans counts only the latter.
"""

from __future__ import annotations

from copy import deepcopy

from ..semantics import relational_eval
from .receiver_specification import _cover
from .semantic_contract import _attested

_DEFAULT_PROBES = 32
_COVER_BUDGET = 20_000
_FAMILY_CODES = ("semantic_variants:ready", "semantic_variants:bounded")
_EVAL_KEYS = {"assignments", "steps"}


def _finding(code, **details):
    return {"code": f"semantic_questions:{code}", **details}


def _result(basis=None):
    return {
        "code": "semantic_questions:invalid",
        "basis": basis,
        "comparisons": [],
        "selected": None,
        "coverage": {"standing": "unknown", "size": None, "chosen": []},
        "residuals": [],
    }


def _invalid(result, reason):
    result["residuals"].append(_finding(reason))
    return result


def _epoch_problem(epoch, seated):
    if epoch is None:
        return None
    if type(epoch) is not dict:
        return "invalid_epoch"
    if "basis" in epoch and epoch["basis"] != seated["basis"]:
        return "incompatible_basis"
    asked = epoch.get("asked")
    if (
        type(asked) is not list
        or not all(type(probe) is str for probe in asked)
        or len(set(asked)) != len(asked)
    ):
        return "invalid_epoch"
    if set(asked) - {probe["id"] for probe in seated["probes"]}:
        return "invalid_epoch"
    return None


def _family_problem(family, target):
    if type(family) is not dict:
        return "invalid_family"
    if family.get("basis") != target["basis"]:
        return "incompatible_basis"
    if (
        family.get("code") not in _FAMILY_CODES
        or type(family.get("variants")) is not list
        or type(family.get("residuals")) is not list
        or any(
            type(item) is not dict or type(item.get("code")) is not str
            for item in family["residuals"]
        )
    ):
        return "invalid_family"
    seen = set()
    for variant in family["variants"]:
        if (
            type(variant) is not dict
            or type(variant.get("id")) is not str
            or not variant["id"]
        ):
            return "invalid_family"
        contract = variant.get("contract")
        if (
            type(contract) is not dict
            or contract.get("code") != "semantic_contract:ready"
            or type(contract.get("basis")) is not str
            or variant["id"] in seen
        ):
            return "invalid_family"
        seen.add(variant["id"])
    return None


def _probe_fact_id(contract):
    document = contract.get("contract")
    obligations = document.get("obligations") if type(document) is dict else None
    # Leave malformed contract receipts for the evaluator to reject.
    used = set()
    if type(obligations) is list:
        used = {
            item["id"]
            for item in obligations
            if type(item) is dict and type(item.get("id")) is str
        }
    index = 0
    while (name := f"semantic_questions:probe:{index}") in used:
        index += 1
    return name


def _membership(contract, probe, domain, limits, residuals, **reading):
    """Use both signs of exact equality, not the forced bindings of one witness."""
    facts = [
        {
            "id": _probe_fact_id(contract),
            "basis": contract["basis"],
            "bindings": probe["bind"],
        }
    ]
    signs = []
    bounded = False
    for literal in domain:
        query = {"op": "eq", "args": [{"ref": probe["output"]}, {"literal": literal}]}
        code = relational_eval.evaluate(contract, facts, query, limits)["code"]
        if code in ("semantic_eval:entailed", "semantic_eval:open"):
            # Entailed has a feasible positive side and open has both sides.
            signs.append(True)
        elif code == "semantic_eval:refuted":
            signs.append(False)
        else:
            signs.append(None)
            bounded |= code == "semantic_eval:bounded"
            residuals.append(
                _finding(
                    "insufficient_evidence",
                    probe=probe["id"],
                    value=literal,
                    reason=code,
                    **reading,
                )
            )
    return signs, bounded


def _allowed(domain, signs):
    return (
        None
        if None in signs
        else [value for value, sign in zip(domain, signs, strict=True) if sign]
    )


def _separator(domain, target, rival):
    for value, left, right in zip(domain, target, rival, strict=True):
        if left is not None and right is not None and left != right:
            return {"value": value, "target_allows": left, "rival_allows": right}
    return None


def _singleton(values):
    return values is not None and len(values) == 1


def _compare(target, variants, probe, limits, residuals):
    domain = target["contract"]["roles"][probe["output"]]["domain"]
    target_signs, bounded = _membership(
        target, probe, domain, limits, residuals, reading="target"
    )
    allowed_target = _allowed(domain, target_signs)
    # Use membership at the same domain index, not Python literal equality.
    expected_index = target_signs.index(True) if _singleton(allowed_target) else None
    row = {
        "probe": probe["id"],
        "target": allowed_target,
        "rivals": {},
        "differs": [],
        "separates": [],
        "witnesses": {},
    }
    for variant in variants:
        identity = variant["id"]
        signs, capped = _membership(
            variant["contract"], probe, domain, limits, residuals, variant=identity
        )
        bounded |= capped
        allowed_rival = _allowed(domain, signs)
        row["rivals"][identity] = allowed_rival
        witness = _separator(domain, target_signs, signs)
        if witness is None:
            continue
        row["differs"].append(identity)
        row["witnesses"][identity] = witness
        # An executable return only distinguishes readings if the rival rules
        # out the required return. Other contrasts need an authored intent probe.
        if probe["mode"] == "intent" or (
            expected_index is not None
            and allowed_rival is not None
            and signs[expected_index] is False
        ):
            row["separates"].append(identity)
        else:
            residuals.append(
                _finding("intent_probe_required", probe=probe["id"], variant=identity)
            )
    return row, bounded


def _coverage(comparisons):
    rows = {row["probe"]: set(row["separates"]) for row in comparisons}
    known = set().union(*rows.values())
    cover = _cover(rows, known, rows, _COVER_BUDGET)
    return known, {
        "standing": cover["standing"],
        "size": cover["sigma"],
        "chosen": cover["chosen_histories"],
        "scope": "known_separations",
        "unit": "probe",
        "lower": cover["lower"],
        "upper": cover["upper"],
    }


def _selected(probe, comparison, basis):
    selected = deepcopy(probe)
    if _singleton(comparison["target"]):
        selected["expected"] = comparison["target"][0]
    selected["separates"] = list(comparison["separates"])
    selected["basis"] = basis
    return selected


def plan(seated, family, epoch, limits=None):
    """Choose the remaining probe with greatest known coverage, in authored tie order."""
    if not _attested(seated):
        return _invalid(_result(), "invalid_seat")
    result = _result(seated["basis"])
    target = seated["validated"]
    problem = _family_problem(family, target) or _epoch_problem(epoch, seated)
    if problem:
        return _invalid(result, problem)
    limits = {} if limits is None else limits
    if (
        type(limits) is not dict
        or limits.keys() - (_EVAL_KEYS | {"probes"})
        or any(type(count) is not int or count < 0 for count in limits.values())
    ):
        return _invalid(result, "invalid_limits")

    residuals = result["residuals"]
    residuals.extend(deepcopy(family["residuals"]))
    bounded = family["code"] == "semantic_variants:bounded"
    asked = set(epoch["asked"]) if epoch is not None else set()
    available = [probe for probe in seated["probes"] if probe["id"] not in asked]
    cap = limits.get("probes", _DEFAULT_PROBES)
    if len(available) > cap:
        bounded = True
        residuals.append(_finding("probe_bound", available=len(available), limit=cap))
    evaluator_limits = {key: limits[key] for key in _EVAL_KEYS if key in limits}
    variants = family["variants"]
    comparisons = result["comparisons"]
    evidence_start = len(residuals)
    for probe in available[:cap]:
        row, capped = _compare(target, variants, probe, evaluator_limits, residuals)
        comparisons.append(row)
        bounded |= capped
    insufficient = len(residuals) > evidence_start

    known, coverage = _coverage(comparisons)
    result["coverage"] = coverage
    if coverage["standing"] == "bounded":
        bounded = True
        residuals.append(
            _finding("cover_bound", lower=coverage["lower"], upper=coverage["upper"])
        )
    for variant in variants:
        if variant["id"] not in known:
            residuals.append(
                _finding(
                    "unseparated",
                    variant=variant["id"],
                    scope="remaining_measured_probes",
                )
            )
    if known:
        best = max(
            range(len(comparisons)), key=lambda i: len(comparisons[i]["separates"])
        )
        result["selected"] = _selected(
            available[best], comparisons[best], result["basis"]
        )
    elif not available or not (bounded or insufficient):
        residuals.append(_finding("exhausted"))
    result["code"] = "semantic_questions:" + (
        "bounded" if bounded else "ready" if known else "open"
    )
    return result
