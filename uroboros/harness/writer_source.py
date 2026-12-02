"""One fixed-definition source attempt for an eligible witnessed writer repair.

plan returns an Ollama request or a named unavailability. It can revalidate
exact same-contract source history for bounded exclusions by reproducing every
stored witness field. A fresh check may add its measured type or independent
grounds to a legacy receipt. attempt validates
its native envelope, bridges the sole definition body into the ordinary typed
reply, excludes typed repeats and freshly checks the selected witnesses. A
refusal leaves the caller's ordinary AST writer request available. Nothing here
can admit an implementation or expand the observer policy.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import io
import json
import tokenize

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
MAX_DISPLAY_BYTES = 2048
MAX_SOURCE_EXCLUSIONS = 3
_MAX_EXCLUSION_BYTES = 1024
_MAX_CALL_BYTES = 512
_CODE = "writer_source:"


def _repair_points(unit, qualname, witnesses, revision):
    """Rejudge displayed records; preserve a newly established point alongside the residual."""
    records, roles = [], {}
    revision = revision if isinstance(revision, dict) else {}
    pending = [("witness", row) for row in witnesses[:MAX_WITNESSES]] if isinstance(witnesses, list) else []
    residual = revision.get("remaining")
    if isinstance(residual, list):
        pending.extend(("remaining", row) for row in residual[:MAX_WITNESSES])
    changes = revision.get("changes")
    for change in changes[:MAX_WITNESSES] if isinstance(changes, list) else []:
        if isinstance(change, dict) and isinstance(change.get("current"), dict):
            pending.append(("preserve", {**change["current"], "call": change.get("call")}))
    for index, (role, witness) in enumerate(pending):
        key = f"source:{index}"
        try:
            records.append(learning._record({**witness, "id": key}))
            roles[key] = role
        except (TypeError, ValueError, RecursionError):
            continue
    check, judged = premises.decide_records(unit, qualname, records)
    groups = {"remaining": [], "preserve": [], "witness": []}
    if check == "checked":
        for record in records:
            role = roles[record["id"]]
            verdict = judged.get(record["id"], {}).get("verdict", "")
            if (verdict == "entailed" if role == "preserve" else verdict.startswith("contradicts:")):
                groups[role].append(record["call"])
    remaining, preserve, ordinary = (list(dict.fromkeys(groups[k])) for k in ("remaining", "preserve", "witness"))
    priority = [*remaining[:1], *preserve[:1], *remaining, *preserve, *ordinary] if remaining or ordinary else []
    keep = set(list(dict.fromkeys(priority))[:MAX_WITNESSES])
    calls = [call for call in dict.fromkeys([*ordinary, *remaining, *preserve]) if call in keep]
    return {
        "calls": calls, "remaining": [c for c in remaining if c in keep],
        "contradicted_witnesses": [c for c in ordinary if c in keep],
        "preserve": [c for c in preserve if c in keep],
        "standing": "selected_checked_points", "repair_space_sigma": None,
    }


def _source_budget(request, profile, api, context, form, points):
    """Measure the actual source-form request; the AST reservation belongs to its own wire."""
    payload = request["payload"]
    prompt = payload["messages"][0]["content"]
    options, report = contract._write_budget(context, prompt, profile, form=form)
    if isinstance(options, str):
        return options
    sizing = {key: options[key] for key in ("num_predict", "num_ctx") if key in options}
    payload["options"], window = model.context_budget(api, payload["messages"], {**payload["options"], **sizing}, profile.get("context_limit"))
    if window and isinstance(window["num_ctx"], str):
        return window["num_ctx"]
    if window is not None:
        request["context"] = window
    # A source seat is chosen by its shape and checked points, so the outer program σ is not carried over: its
    # standing here is explicitly unavailable, and the reply allowance keeps its original, room and effective amounts.
    request["write_budget"] = {
        **report, "repair_space_sigma": None,
        "program_sigma": {"standing": "unavailable", "sigma": None, "regime": None, "why": "source_seat_not_routed_by_program_sigma"},
        **({"checked_repair_points": points} if points else {}),
    }
    request.pop("timeout_seconds", None)
    request.pop("transport_deadline", None)
    deadline = contract._deadline_for(report, profile, options["num_predict"]) if isinstance(options.get("num_predict"), int) else None
    if deadline:
        request.update(timeout_seconds=deadline["seconds"], transport_deadline=deadline)
    request["weight"] = contract.call_weight(context)
    return None


def plan(unit, qualname, profile, api, brief, ordinary, *, source_history=()):
    """Choose only compact, witnessed, fixed whole-function repairs."""
    if api != "ollama" or not brief or brief.get("judgment") != "code_wrong":
        return {"code": _CODE + "ineligible"}
    frame = inquiry_slots.frame(unit, qualname)
    if frame["status"] != "ready" or list(frame["holes"].values()) != ["body"]:
        return {"code": _CODE + "shape"}
    if detective.sandbox_state() != "sandboxed":
        return {"code": _CODE + "sandbox_unavailable"}
    if brief.get("basis") is not None and brief["basis"] != contract.contract_digest(unit):
        return {"code": _CODE + "basis"}
    request = copy.deepcopy(ordinary)
    payload = request["payload"]
    context = json.loads(payload["messages"][0]["content"])
    shown = context.get("repair")
    if context.get("target") != qualname or not isinstance(shown, dict):
        return {"code": _CODE + "request_invalid"}
    points = _repair_points(unit, qualname, shown.get("witnesses"), shown.get("revision_evidence"))
    calls = points["calls"]
    if not calls:
        return {"code": _CODE + "no_checked_witness"}
    header = frame["preview"].splitlines()[0] + "\n    "
    form = {
        "type": "object",
        "properties": {"definition": inquiry_schema.string_form(prefix=header, excluded=(header,), maximum=inquiry.MAX_SOURCE)},
        "required": ["definition"], "additionalProperties": False,
    }
    hole = next(iter(frame["holes"]))
    token = {"form": form, "header": header, "hole": hole}
    form, exclusions = _pruned_form(unit, qualname, token, source_history)
    context.pop("constructors", None)
    if points["remaining"] or points["preserve"]:
        context["repair"]["checked_repair_points"] = points
    context["repair"]["instruction"] = (
        "Write a different implementation that satisfies the confirmed contract and the checked witnesses. "
        "Return one complete Python function in definition. Copy the exact header and indent its body. "
        "Use no surrounding code or markdown. Use only observer-supported syntax. Avoid f-strings."
    )
    context["reply"] = {"definition": "A single complete definition beginning with the literal prefix", "prefix": header}
    payload["messages"][0]["content"] = json.dumps(context, ensure_ascii=False, indent=1)
    payload["format"] = form
    if refused := _source_budget(request, profile, api, context, "source_definition:v2", points):
        return {"code": _CODE + "context", "detail": refused}
    return {"code": _CODE + "ready", "request": request, "form": form, "calls": calls,
            "header": header, "hole": hole, **({"source_exclusions": exclusions} if exclusions else {})}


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
    checks.extend({"call": row["call"], "observed": row["observed"], **judgments.get(row["id"], {}),
                   **({"result_type": row["result_type"]} if "result_type" in row else {})} for row in records)
    if code == "checked" and any(j["verdict"].startswith("contradicts:") for j in judgments.values()):
        return _CODE + "contradicts", checks
    if code != "checked" or len(judgments) != len(calls) or any(j["verdict"] != "entailed" for j in judgments.values()):
        return _CODE + "unresolved", checks
    return _CODE + "checked", checks


def attempt(send, endpoint, api, timeout_s, unit, qualname, planned, rejected):
    """Send one source request and retain raw and bridge evidence in its call row."""
    entry, raw = contract._sent(send, endpoint, api, timeout_s, qualname, planned["request"])
    if planned.get("source_exclusions"):
        entry["source_exclusions"] = planned["source_exclusions"]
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


def _definition(entry):
    """Extract only an actual source-form reply, keeping its original bytes."""
    try:
        raw = json.loads(entry.get("reply"))
    except (TypeError, ValueError):
        return None
    return raw.get("definition") if isinstance(raw, dict) and isinstance(raw.get("definition"), str) else None


def _exclusion_kind(code):
    if not isinstance(code, str):
        return None
    if code == _CODE + "contradicts":
        return "fresh_contradiction"
    if code == _CODE + "syntax" or code.startswith(_CODE + "execution_policy:inquiry:syntax_not_allowed:"):
        return "representation_refusal"
    return None


def history_row(entry, basis, qualname):
    """Capture an exact failed definition from its durable source call."""
    if not isinstance(entry, dict) or not isinstance(basis, str) or not isinstance(qualname, str):
        return None
    evidence = entry.get("source_repair")
    if not isinstance(evidence, dict):
        return None
    code = evidence.get("code")
    standing = _exclusion_kind(code)
    source = _definition(entry)
    if standing is None or source is None or entry.get("qualname") != qualname:
        return None
    try:
        encoded = source.encode("utf-8")
    except UnicodeEncodeError:
        return None
    if len(encoded) > _MAX_EXCLUSION_BYTES:
        return None
    checks = evidence.get("witnesses", [])
    if standing == "fresh_contradiction" and not _known_checks(checks):
        return None
    return {"basis": basis, "function": qualname, "code": code, "standing": standing, "source": source,
            "sha256": hashlib.sha256(encoded).hexdigest(),
            **({"witnesses": checks} if standing == "fresh_contradiction" else {})}


def prior_history_row(entry, handoff, round_name, qualname):
    """Bind a legacy AST handoff to its complete source in the same call log."""
    if not isinstance(handoff, dict):
        return None
    expected = {"round": round_name, "file": "calls.jsonl", "function": qualname}
    if handoff.get("record") != expected:
        return None
    source = handoff.get("source")
    if not isinstance(source, dict) or not isinstance(source.get("definition"), str):
        return None
    row = history_row(entry, handoff.get("basis"), qualname)
    if (row is None or row["code"] != handoff.get("code") or row["source"] != source["definition"]
            or row["sha256"] != source.get("sha256")):
        return None
    if "witnesses" in handoff and row.get("witnesses") != handoff["witnesses"]:
        return None
    return row


def _known_checks(checks):
    return (isinstance(checks, list) and 1 <= len(checks) <= MAX_WITNESSES
            and all(isinstance(row, dict) and isinstance(row.get("call"), str)
                    and 0 < len(row["call"]) <= _MAX_CALL_BYTES
                    and len(row["call"].encode("utf-8", errors="surrogatepass")) <= _MAX_CALL_BYTES
                    and "observed" in row for row in checks)
            and any(isinstance(row.get("verdict"), str) and row["verdict"].startswith("contradicts:") for row in checks))


def merge_history(prior, fresh, basis, qualname):
    """Keep at most three distinct recent same-basis definitions."""
    rows, seen = [], set()
    for items in (fresh, prior):
        if not isinstance(items, tuple | list):
            continue
        for row in reversed(items[-MAX_SOURCE_EXCLUSIONS:]):
            if not isinstance(row, dict) or row.get("basis") != basis or row.get("function") != qualname:
                continue
            source = row.get("source")
            if not isinstance(source, str) or len(source) > _MAX_EXCLUSION_BYTES or source in seen:
                continue
            rows.append(row)
            seen.add(source)
            if len(rows) == MAX_SOURCE_EXCLUSIONS:
                return list(reversed(rows))
    return list(reversed(rows))


def _same_witnesses(stored, fresh):
    """Compare all recorded evidence without imposing new fields on an earlier receipt."""
    if len(stored) != len(fresh):
        return False
    try:
        return all(
            repair.candidate_key(old) == repair.candidate_key({
                key: value for key, value in current.items()
                if key in old or key not in {"result_type", "grounds"}
            })
            for old, current in zip(stored, fresh, strict=True)
        )
    except ValueError:
        return False


def _recheck(unit, qualname, base, row):
    code = row.get("code")
    kind = _exclusion_kind(code)
    if kind is None or kind != row.get("standing"):
        return False
    source = row.get("source")
    if not isinstance(source, str) or len(source) > _MAX_EXCLUSION_BYTES:
        return False
    try:
        encoded = source.encode("utf-8")
    except UnicodeEncodeError:
        return False
    if len(encoded) > _MAX_EXCLUSION_BYTES or hashlib.sha256(encoded).hexdigest() != row.get("sha256"):
        return False
    converted = _convert(unit, qualname, base, {"definition": source})
    if kind == "representation_refusal":
        return converted["code"] == code
    checks = row.get("witnesses")
    if converted["code"] != _CODE + "typed" or not _known_checks(checks):
        return False
    fresh_code, fresh = _check(unit, qualname, converted["typed_reply"], [item["call"] for item in checks])
    return fresh_code == code and _same_witnesses(checks, fresh)


def _terminal_stem(source):
    """Remove only ASCII terminal trivia after the final complete Python token."""
    stem = source.rstrip(" \t\r\n")
    if not stem:
        return None
    try:
        original = ast.parse(source, type_comments=True)
        trimmed = ast.parse(stem, type_comments=True)
        if len(original.body) != 1 or not isinstance(original.body[0], ast.FunctionDef) or ast.dump(trimmed) != ast.dump(original):
            return None
        tokens = tokenize.generate_tokens(io.StringIO(stem).readline)
        ignored = {tokenize.INDENT, tokenize.DEDENT, tokenize.NEWLINE, tokenize.NL, tokenize.ENDMARKER}
        final = [token for token in tokens if token.type not in ignored][-1]
        if final.type in {tokenize.COMMENT, tokenize.ERRORTOKEN} or final.end != (stem.count("\n") + 1, len(stem.rsplit("\n", 1)[-1])):
            return None
    except (SyntaxError, ValueError, tokenize.TokenError, RecursionError):
        return None
    return stem


def _pruned_form(unit, qualname, base, history):
    exclusions, sources = [], []
    form = base["form"]
    rows = merge_history((), history, contract.contract_digest(unit), qualname)
    for row in reversed(rows):
        if not _recheck(unit, qualname, base, row):
            continue
        candidate = {"definition": row["source"]}
        if not local_calls.matches(candidate, base["form"]):
            continue
        header = base["header"]
        try:
            pattern = inquiry_schema.string_form(prefix=header, excluded=(header, *sources, row["source"]), maximum=inquiry.MAX_SOURCE)
        except ValueError:
            continue
        proposed = {**form, "properties": {"definition": pattern}}
        if local_calls.matches(candidate, proposed):
            continue
        sources.append(row["source"])
        exclusions.append({key: row[key] for key in ("sha256", "standing", "code")})
        form = proposed
    terminals = []
    for source, evidence in zip(sources, exclusions, strict=True):
        stem = _terminal_stem(source)
        if stem is None:
            continue
        if stem not in terminals:
            try:
                pattern = inquiry_schema.string_form(prefix=base["header"], excluded=(base["header"], *sources),
                                                     terminal_trivia=(*terminals, stem), maximum=inquiry.MAX_SOURCE)
            except ValueError:
                continue
            proposed = {**form, "properties": {"definition": pattern}}
            if len(json.dumps(proposed, ensure_ascii=False, separators=(",", ":")).encode()) > inquiry_schema.MAX_SCHEMA_BYTES:
                continue
            terminals.append(stem)
            form = proposed
        evidence["terminal_trivia"] = "ascii_space_tab_cr_lf"
    return form, exclusions


def _source_display(source, code):
    """Bound displayed source and name a unique denied syntax occurrence when available."""
    encoded = source.encode("utf-8", errors="surrogatepass")
    display = {"sha256": hashlib.sha256(encoded).hexdigest(), "bytes": len(encoded)}
    if len(json.dumps(source, ensure_ascii=True).encode()) <= MAX_DISPLAY_BYTES and not any(0xD800 <= ord(char) <= 0xDFFF for char in source):
        display["definition"] = source
    else:
        prefix = encoded[:MAX_DISPLAY_BYTES].decode("utf-8", errors="ignore")
        while len(json.dumps(prefix, ensure_ascii=True).encode()) > MAX_DISPLAY_BYTES:
            prefix = prefix[:len(prefix) // 2]
        display["prefix"] = prefix
    syntax = code.partition(":syntax_not_allowed:")[2]
    if syntax or code == _CODE + "syntax":
        try:
            tree = ast.parse(source)
        except SyntaxError as error:
            display["denied_syntax"] = {"type": "SyntaxError", "line": error.lineno, "column": error.offset,
                                        "detail": error.msg[:256]}
            return display
        except (ValueError, UnicodeError, RecursionError):
            return display
        matches = [node for node in ast.walk(tree) if isinstance(node, ast.stmt | ast.expr) and type(node).__name__ == syntax]
        if len(matches) == 1:
            node = matches[0]
            segment = ast.get_source_segment(source, node)
            if segment is not None and len(segment.encode("utf-8")) <= 256:
                display["denied_syntax"] = {"type": syntax, "line": node.lineno,
                                            "column": node.col_offset, "source": segment}
    return display


def feedback(entry, basis, round_name):
    """Project the concrete source failure into an ordinary bounded AST follow-up."""
    evidence = entry["source_repair"]
    code = evidence["code"]
    contradiction = code == _CODE + "contradicts"
    result = {"code": code, "basis": basis, "standing": "fresh_contradiction" if contradiction else "no_behavioral_judgment"}
    source = _definition(entry)
    if source is not None:
        result["source"] = _source_display(source, code)
        result["record"] = {"round": round_name, "file": "calls.jsonl", "function": entry["qualname"]}
    witnesses = evidence.get("witnesses", [])
    if contradiction and witnesses and len(json.dumps(witnesses, ensure_ascii=False).encode("utf-8")) <= 3072:
        result["witnesses"] = witnesses
    return result
