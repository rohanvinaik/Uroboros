"""Plan explicitly authorized semantic probes on the ordinary public paths.

``prepare(frame, declarations, *, mode)`` is pure. For ``call`` and ``project``
it returns a ready seat, planner-ordered executable checks, exact question
plans and residuals, or a named hand-back. It does not execute a probe or
certify a return; the consuming public observer owns applicability and grading.
"""

from ..semantics import semantic_operators
from . import semantic_contract, semantic_epoch, semantic_questions


def _pending(plan, seated, mode, residuals):
    """An authored executable point without a known exact label is not graded."""
    comparison = {row["probe"]: row["target"] for row in plan["comparisons"]}
    plural = [probe["id"] for probe in seated["probes"] if probe["mode"] == mode
              and comparison[probe["id"]] is not None and len(comparison[probe["id"]]) != 1]
    residuals.extend({"code": "semantic_public:non_singleton", "probe": probe} for probe in plural)
    codes = {row["code"] for row in plan["residuals"]}
    if "semantic_questions:insufficient_evidence" in codes:
        return "unavailable"
    if plural or "semantic_questions:intent_probe_required" in codes:
        return "open"
    return None


def prepare(frame, declarations, *, mode):
    """Seat exactly this frame and consume question actions within the existing bounds."""
    residuals: list[dict[str, object]] = []
    record = {"code": "semantic_public:ready", "seated": None, "checks": [], "plans": [],
              "question_decisions": [], "residuals": residuals}

    def refuse(reason, **evidence):
        record["code"] = f"semantic_public:{reason}"
        residuals.append({"code": record["code"], **evidence})
        return record

    if mode not in ("call", "project"):
        return refuse("mode", mode=mode)
    if type(frame) is not dict or frame.keys() != {"contract", "authority", "probes", "policy"}:
        return refuse("frame", detail="Expected contract, authority, probes and policy")
    seated = semantic_contract.seat({k: frame[k] for k in ("contract", "authority", "probes")}, declarations, frame["policy"])
    if seated["code"] != "semantic_seat:ready":
        return refuse("seat", finding=seated)
    record["seated"] = seated
    for probe in seated["probes"]:
        if probe["mode"] not in (mode, "intent"):
            return refuse("scope", probe=probe["id"], mode=probe["mode"], observer=mode)
    family = semantic_operators.generate(seated["validated"], seated["policy"])
    record["family"] = family
    if family["code"] != "semantic_variants:ready":
        return refuse("variants", finding=family)

    epoch = None
    covered = set()
    pending = None
    while True:
        plan = semantic_questions.plan(seated, family, epoch)
        record["plans"].append(plan)
        if plan["code"] == "semantic_questions:invalid":
            return refuse("plan", findings=plan["residuals"])
        # The planner caps the *remaining* probes. Do not restart its window
        # after a bounded plan and thereby examine probes beyond the cap.
        if plan["code"] == "semantic_questions:bounded":
            return refuse("bounded", findings=plan["residuals"])
        if epoch is None:
            # The first plan covers the whole measured catalog, including
            # limitations that may disappear once a question is consumed.
            residuals.extend(r for r in plan["residuals"] if r["code"] != "semantic_questions:unseparated")
            pending = _pending(plan, seated, mode, residuals)
        decision = semantic_epoch.advance(epoch, {"kind": "question", "basis": seated["basis"], "plan": plan}, seated)
        if decision["code"] != "semantic_epoch:ready":
            return refuse("epoch", finding=decision)
        record["question_decisions"].append(decision)
        selected = plan["selected"]
        if selected is None:
            residuals.extend(r for r in plan["residuals"]
                             if r["code"] == "semantic_questions:unseparated" and r["variant"] not in covered)
            if pending or not record["checks"]:
                return refuse(pending or "open", finding=decision["evidence"])
            return record
        epoch = decision["epoch"]
        if decision["action"] == "ask_intent":
            # Preserve the plan as a hand-back, not as permission to run Python.
            pending = "intent"
            residuals.append({"code": "semantic_public:intent", **decision["evidence"]})
        elif decision["action"] == "observe" and selected["mode"] == mode:
            record["checks"].append(selected)
            covered.update(selected["separates"])
        else:
            return refuse("scope", finding=decision["evidence"])
