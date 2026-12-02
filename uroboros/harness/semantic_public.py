"""Plan authored public obligations and retain the separate question decisions.

``prepare(frame, declarations, *, mode)`` is pure. It returns the seated
authority, declaration-bound checks, exact planner decisions and scoped
residuals. Each check carries its executable descriptor, typed allowed
returns and supporting probe bindings. The consumer owns execution and
grading on a particular source.
"""

import ast
from inspect import Parameter, Signature

from ..semantics import semantic_operators
from . import semantic_contract, semantic_epoch, semantic_questions

PENDING_CODES = (
    "semantic_public:conflict", "semantic_public:unsupported_call", "project:semantic_probe_unsupported",
    "semantic_public:seat", "semantic_public:scope", "semantic_public:infeasible_target",
    "semantic_public:unknown_target", "semantic_public:intent", "semantic_questions:probe_bound",
)


def _bound(declaration, execution):
    arguments = ast.parse(f"def {declaration}: pass").body[0].args
    if arguments.posonlyargs or arguments.kwonlyargs or arguments.defaults or arguments.vararg or arguments.kwarg:
        raise ValueError("Unsupported framed function signature")
    signature = Signature(Parameter(arg.arg, Parameter.POSITIONAL_OR_KEYWORD) for arg in arguments.args)
    return signature.bind(*execution["args"], **execution["kwargs"]).arguments


def _legal_call(probe, declarations, mode):
    execution = probe["execution"]
    arguments = _bound(declarations[execution["name"]], execution)
    if mode == "project" and (len(arguments) != 1 or any(type(value) is not str for value in arguments.values())):
        raise ValueError("Expected the project's single string argument")
    for role, value in probe["bind"].items():
        if role in arguments and semantic_contract._wire(value) != semantic_contract._wire(arguments[role]):
            raise ValueError(f"Binding for {role!r} disagrees with the declared call argument")
    return arguments


def _catalog(probes, seated, mode, residuals):
    """Partition descriptor-local refusals before any point enters the planner."""
    eligible, bound = [], {}
    for index, probe in enumerate(probes):
        finding = {"probe": probe, "index": index}
        try:
            semantic_contract._probe(probe, seated["validated"]["contract"]["roles"], seated["declarations"])
        except semantic_contract._Refusal as exc:
            residuals.append({"code": "semantic_public:seat", "finding": {**finding, "code": exc.code, "detail": str(exc)}})
            continue
        if probe["mode"] not in (mode, "intent"):
            residuals.append({"code": "semantic_public:scope", **finding, "observer": mode})
            continue
        if probe["mode"] == mode:
            try:
                bound[probe["id"]] = _legal_call(probe, seated["declarations"], mode)
            except (SyntaxError, TypeError, ValueError) as exc:
                code = "project:semantic_probe_unsupported" if mode == "project" else "semantic_public:unsupported_call"
                residuals.append({"code": code, **finding, "detail": str(exc), "standing": "unavailable"})
                continue
        eligible.append(probe)
    return eligible, bound


def _obligations(seated, plan, bound, residuals):
    """Conjoin separately warranted returns on the same declaration-bound call."""
    probes = {probe["id"]: probe for probe in seated["probes"] if probe["id"] in bound}
    groups = {}
    for reading in plan["comparisons"]:
        probe = probes.get(reading["probe"])
        if probe is None:
            continue
        support = {"probe": probe["id"], "basis": seated["basis"], "bindings": probe["bind"],
                   "execution": probe["execution"], "output": probe["output"],
                   "allowed": reading["target"], "evidence": reading["target_evidence"]}
        arguments = bound[probe["id"]]
        support["grounding"] = {
            role: {"argument": role} if role in arguments else {"context": "authored_for_this_call"}
            for role in probe["bind"]
        }
        key = semantic_contract._digest(["semantic.public-call/1", probe["execution"]["name"], arguments])
        allowed = reading["target"]
        if not allowed:
            code = "unknown_target" if allowed is None else "infeasible_target"
            residuals.append({"code": f"semantic_public:{code}", "key": key, "support": support})
            continue
        group = groups.setdefault(key, {
            **probe, "key": key, "arguments": arguments, "basis": seated["basis"], "supports": [],
            "allowed": allowed, "separates": [],
        })
        group["supports"].append(support)
        group["separates"].extend(variant for variant in reading["separates"] if variant not in group["separates"])
        keys = {semantic_contract._wire(value) for value in allowed}
        group["allowed"] = [value for value in group["allowed"] if semantic_contract._wire(value) in keys]
    checks = []
    for group in groups.values():
        allowed = group["allowed"]
        if not allowed:
            residuals.append({"code": "semantic_public:conflict", "key": group["key"],
                              "arguments": group["arguments"], "supports": group["supports"]})
            continue
        if len(allowed) == 1:
            group["expected"] = allowed[0]
        checks.append(group)
    return checks


def prepare(frame, declarations, *, mode):
    """Seat the target checks before consuming any question selection."""
    residuals: list[dict[str, object]] = []
    record = {"code": "semantic_public:ready", "seated": None, "checks": [], "plans": [],
              "question_decisions": [], "pending": None, "residuals": residuals}

    def refuse(reason, **evidence):
        record["code"] = f"semantic_public:{reason}"
        residuals.append({"code": record["code"], **evidence})
        return record

    if mode not in ("call", "project"):
        return refuse("mode", mode=mode)
    if type(frame) is not dict or frame.keys() != {"contract", "authority", "probes", "policy"}:
        return refuse("frame", detail="Expected contract, authority, probes and policy")
    probes = frame["probes"]
    if type(probes) is not list:
        return refuse("seat", finding={"code": "semantic_seat:probe", "detail": "Expected an ordered list of explicit probes"})
    try:
        record["authority_basis"] = semantic_contract._digest(["semantic.public-authority/1", frame, declarations])
    except (TypeError, ValueError, RecursionError, OverflowError) as exc:
        return refuse("seat", finding={"code": "semantic_seat:invalid", "detail": str(exc)})
    identities = [probe["id"] for probe in probes if type(probe) is dict and semantic_contract._label(probe.get("id"))]
    if len(identities) != len(set(identities)):
        return refuse("seat", finding={"code": "semantic_seat:duplicate_probe", "detail": "Public probe identities must be unique"})
    envelope = {"contract": frame["contract"], "authority": frame["authority"], "probes": []}
    seated = semantic_contract.seat(envelope, declarations, frame["policy"])
    if seated["code"] != "semantic_seat:ready":
        return refuse("seat", finding=seated)
    family = semantic_operators.generate(seated["validated"], seated["policy"])
    if family["code"] not in ("semantic_variants:ready", "semantic_variants:bounded"):
        record["family"] = family
        return refuse("variants", finding=family)
    eligible, bound = _catalog(probes, seated, mode, residuals)
    if residuals and not eligible:
        record["code"] = residuals[0]["code"]
        return record
    seated = semantic_contract.seat({**envelope, "probes": eligible}, declarations, frame["policy"])
    if seated["code"] != "semantic_seat:ready":
        return refuse("seat", finding=seated)
    record["seated"] = seated
    record["family"] = family

    epoch = None
    covered = set()
    while True:
        plan = semantic_questions.plan(seated, family, epoch, public=True)
        record["plans"].append(plan)
        if plan["code"] == "semantic_questions:invalid":
            return refuse("plan", findings=plan["residuals"])
        if epoch is None:
            residuals.extend(r for r in plan["residuals"] if r["code"] != "semantic_questions:unseparated")
            record["checks"] = _obligations(seated, plan, bound, residuals)
        decision = semantic_epoch.advance(epoch, {"kind": "question", "basis": seated["basis"], "plan": plan}, seated)
        if decision["code"] != "semantic_epoch:ready":
            return refuse("epoch", finding=decision)
        record["question_decisions"].append(decision)
        selected = plan["selected"]
        if selected is not None:
            if decision["action"] == "ask_intent":
                residuals.append({"code": "semantic_public:intent", **decision["evidence"]})
            elif decision["action"] == "observe" and selected["mode"] == mode:
                covered.update(selected["separates"])
            else:
                return refuse("scope", finding=decision["evidence"])
        # A bounded plan has already examined its finite window. Restarting the
        # count after consuming a question would extend the declared bound.
        if selected is None or plan["code"] == "semantic_questions:bounded":
            residuals.extend(r for r in plan["residuals"]
                             if r["code"] == "semantic_questions:unseparated" and r["variant"] not in covered)
            break
        epoch = decision["epoch"]

    codes = {r["code"] for r in residuals}
    pending = next((code for code in PENDING_CODES if code in codes), None)
    record["pending"] = pending
    if not record["checks"]:
        if pending is not None:
            record["code"] = pending
            return record
        return refuse("open", finding=decision["evidence"])
    return record
