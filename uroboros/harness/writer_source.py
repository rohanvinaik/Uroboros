"""One fixed-definition source attempt for an eligible witnessed writer repair.

plan returns an Ollama request or a named unavailability. attempt validates
its native envelope, bridges the sole definition body into the ordinary typed
reply, excludes typed repeats and freshly checks the selected witnesses. A
refusal leaves the caller's ordinary AST writer request available. Nothing here
can admit an implementation or expand the observer policy.
"""

from __future__ import annotations

import ast
import copy
import json

from . import (
    contract,
    detective,
    inquiry,
    inquiry_schema,
    inquiry_slots,
    learning,
    local_calls,
    model,
    premises,
    repair,
)

MAX_WITNESSES = 8
_CODE = "writer_source:"


def _witnesses(unit, qualname, brief):
    records = []
    for index, witness in enumerate(brief.get("witnesses", [])[:MAX_WITNESSES]):
        try:
            records.append(learning._record({**witness, "id": f"source:{index}"}))
        except (TypeError, ValueError, RecursionError):
            continue
    check, judged = premises.decide_records(unit, qualname, records)
    if check != "checked":
        return []
    return [row["call"] for row in records if judged.get(row["id"], {}).get("verdict", "").startswith("contradicts:")]


def plan(unit, qualname, profile, api, brief, ordinary):
    """Choose only compact, witnessed, fixed whole-function repairs."""
    if api != "ollama" or not brief or brief.get("judgment") != "code_wrong":
        return {"code": _CODE + "ineligible"}
    frame = inquiry_slots.frame(unit, qualname)
    if frame["status"] != "ready" or list(frame["holes"].values()) != ["body"]:
        return {"code": _CODE + "shape"}
    if detective.sandbox_state() != "sandboxed":
        return {"code": _CODE + "sandbox_unavailable"}
    calls = list(dict.fromkeys(_witnesses(unit, qualname, brief)))
    if not calls:
        return {"code": _CODE + "no_checked_witness"}
    header = frame["preview"].splitlines()[0] + "\n    "
    form = {
        "type": "object",
        "properties": {"definition": inquiry_schema.string_form(prefix=header, excluded=(header,), maximum=inquiry.MAX_SOURCE)},
        "required": ["definition"], "additionalProperties": False,
    }
    request = copy.deepcopy(ordinary)
    payload = request["payload"]
    context = json.loads(payload["messages"][0]["content"])
    context.pop("constructors", None)
    context["repair"]["instruction"] = (
        "Write a different implementation that satisfies the confirmed contract and the checked witnesses. "
        "Return one complete Python function in definition. Copy the exact header and indent its body. "
        "Use no surrounding code or markdown. Use only observer-supported syntax. Avoid f-strings."
    )
    context["reply"] = {"definition": "A single complete definition beginning with the literal prefix", "prefix": header}
    payload["messages"][0]["content"] = json.dumps(context, ensure_ascii=False, indent=1)
    payload["format"] = form
    payload["options"], window = model.context_budget(api, payload["messages"], payload["options"], profile.get("context_limit"))
    if window and isinstance(window["num_ctx"], str):
        return {"code": _CODE + "context"}
    request["weight"] = contract.call_weight(context)
    request["write_budget"] = {**request["write_budget"], "form": "source_definition",
                               "prompt_chars": len(payload["messages"][0]["content"])}
    if window is not None:
        request["context"] = window
    return {"code": _CODE + "ready", "request": request, "form": form, "calls": calls,
            "header": header, "hole": next(iter(frame["holes"]))}


def _convert(unit, qualname, plan_, raw):
    if (isinstance(raw, dict) and isinstance(raw.get("definition"), str)
            and not raw["definition"].startswith(plan_["header"])):
        return {"code": _CODE + "signature_envelope", "expected_header": plan_["header"]}
    if not local_calls.matches(raw, plan_["form"]):
        return {"code": _CODE + "envelope"}
    source = raw["definition"]
    try:
        parsed = ast.parse(source, type_comments=True)
    except (SyntaxError, ValueError, RecursionError):
        return {"code": _CODE + "syntax"}
    if len(parsed.body) != 1 or not isinstance(parsed.body[0], ast.FunctionDef):
        return {"code": _CODE + "definition_shape"}
    fn = parsed.body[0]
    if fn.type_comment or parsed.type_ignores:
        return {"code": _CODE + "definition_shape"}
    scope = inquiry.execution_policy(source)
    if scope != "admitted":
        return {"code": _CODE + "execution_policy:" + scope}
    converted = inquiry_slots.render(unit, qualname, {plan_["hole"]: ast.unparse(ast.Module(body=fn.body, type_ignores=[]))})
    return {"code": _CODE + "typed" if converted["status"] == "rendered" else converted["code"],
            "typed_reply": converted["reply"], "local_names": converted["local_names"],
            "representation": converted["representation"]}


def _check(unit, qualname, reply, calls):
    records, checks = [], []
    for index, call in enumerate(calls):
        observed = learning.observe(unit, qualname, reply, call)
        if observed["status"] == "observed":
            records.append({**observed["record"], "id": f"source:{index}"})
        else:
            checks.append({"call": call, "code": observed["code"]})
    code, judgments = premises.decide_records(unit, qualname, records)
    checks.extend({"call": row["call"], "observed": row["observed"], **judgments.get(row["id"], {})} for row in records)
    if code == "checked" and any(j["verdict"].startswith("contradicts:") for j in judgments.values()):
        return _CODE + "contradicts", checks
    if code != "checked" or len(judgments) != len(calls) or any(j["verdict"] != "entailed" for j in judgments.values()):
        return _CODE + "unresolved", checks
    return _CODE + "checked", checks


def attempt(send, endpoint, api, timeout_s, unit, qualname, planned, rejected):
    """Send one source request and retain raw and bridge evidence in its call row."""
    entry, raw = contract._sent(send, endpoint, api, timeout_s, qualname, planned["request"])
    if raw is None:
        converted = {"code": _CODE + ("transport" if "transport" in entry else entry.get("fill", "unparseable"))}
    else:
        converted = _convert(unit, qualname, planned, raw)
    reply = converted.get("typed_reply")
    if reply is not None:
        if repair.candidate_key(reply) in rejected:
            converted["code"] = _CODE + "repeated"
        else:
            converted["code"], converted["witnesses"] = _check(unit, qualname, reply, planned["calls"])
    entry.update(fill=converted["code"], source_repair=converted)
    return entry, reply if converted["code"] == _CODE + "checked" else None


def feedback(entry):
    """Project the concrete source failure into an ordinary bounded AST follow-up."""
    evidence = entry["source_repair"]
    result = {"code": evidence["code"]}
    witnesses = evidence.get("witnesses", [])
    if witnesses and len(json.dumps(witnesses, ensure_ascii=False)) <= 3072:
        result["witnesses"] = witnesses
    return result
