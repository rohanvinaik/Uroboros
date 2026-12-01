"""Deterministic, bounded receiver-coverage compiler (no interpreter or model calls).

plan(prose, signatures, semantics) reads authored declarations and clauses plus an existing
checked state_contract semantics record. It matches one narrow typed rule:

  * NAME picks the queued job with lowest integer priority, breaking ties by FIFO insertion order.
  * Each job starts with 1 retry remaining. If retries_left > 0, decrement retries_left, set status
    back to "queued" and re-enqueue it (at the back for its priority), and return True.

Both clauses are required, each whole line affirmative, the retry under a declared method header or
named. When a checked history

  enqueue(idB, priority=pB); enqueue(idA, priority=pA<pB); chooser() -> idA; retry(idA) -> True;
  [status(idA) -> "queued"]; chooser() -> idA

starts a fresh receiver, a derived history is built: the same literal calls, the retried id first and
both at pB, so the chooser returns the retried id by FIFO and, after the retry, the other id (the
status read is omitted). Anything unsupported, ambiguous or already represented abstains.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import json
import re

from uroboros.harness import state_contract

READY = "receiver_inquiry:ready"
_MAX_CLAUSES = 400
_MAX_HISTORIES = 64
_MAX_STEPS = 64

_NEG = re.compile(r"\b(?:not|never|no|unless|except|instead|ignores?|without|n't)\b", re.IGNORECASE)
_CHOOSE = re.compile(
    r"^`?([A-Za-z_]\w*)`? picks the queued job with lowest integer priority, "
    r"breaking ties by FIFO insertion order\.$"
)
_RETRY_BODY = (
    'Each job starts with 1 retry remaining. If retries_left > 0, decrement retries_left, set status back to '
    '"queued" and re-enqueue it (at the back for its priority), and return True.'
)
_RETRY_NAMED = re.compile(r"^`?([A-Za-z_]\w*)`?:?\s+" + re.escape(_RETRY_BODY) + r"$")
_RETRY_PHRASE = re.compile(r"re-?enqueue|requeue", re.IGNORECASE)
_PRIORITY_PHRASE = re.compile(
    r"\bpriority\b.*\b(?:tie|ties|back)\b|\b(?:tie|ties|back)\b.*\bpriority\b", re.IGNORECASE
)


def _digest(value):
    text = json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _abstain(code, semantics, detail=""):
    return {"code": "receiver_inquiry:" + code, "detail": detail, "checks": [], "semantics": semantics}


# ------------------------------------------------------------- authored clauses


def _function_header(line, signatures):
    row = line.strip().removeprefix("- ").strip()
    try:
        if not state_contract._declaration(row, signatures):
            return None
    except state_contract._Refused:
        return None
    match = re.match(r"`?([^\W\d]\w*)", row)
    return match.group(1) if match else None


def _clauses(prose, signatures):
    """Yield each whole nonempty line; None when over the line limit (caller abstains).

    Scope is the active method heading: an indented line belongs to it; an unindented
    non-heading line resets it."""
    lines = [(n, l) for n, l in enumerate(prose.splitlines(), 1) if l.strip()]
    if len(lines) > _MAX_CLAUSES:
        return None
    out, scope = [], None
    for lineno, line in lines:
        header = _function_header(line, signatures)
        if header:
            scope = header
            continue
        if not line[0].isspace():
            scope = None
        text = line.strip().lstrip("-*").strip()
        out.append({"line": lineno, "text": text, "scope": scope})
    return out


def _retry_name(clause):
    text = clause["text"]
    named = _RETRY_NAMED.match(text)
    if named:
        return named.group(1)
    if text == _RETRY_BODY and clause["scope"]:
        return clause["scope"]
    return None


def _premises(prose, signatures):
    """Return ((chooser, retry), sources, code)."""
    clauses = _clauses(prose, signatures)
    if clauses is None:
        return None, [], "too_many_clauses"
    found = {"chooser": [], "retry": []}
    for c in clauses:
        text = c["text"]
        match = _CHOOSE.match(text)
        retry = _retry_name(c)
        if match:
            kind, name = "chooser", match.group(1)
        elif retry:
            kind, name = "retry", retry
        elif _PRIORITY_PHRASE.search(text) or _RETRY_PHRASE.search(text):
            return None, [], "ambiguous"
        else:
            continue
        if name not in signatures:
            return None, [], "unknown_method"
        found[kind].append((name, {"line": c["line"], "text": text}))
    if not found["chooser"] or not found["retry"]:
        return None, [], "missing_premise"
    if len(found["chooser"]) > 1 or len(found["retry"]) > 1:
        return None, [], "competing_authority"
    (cm, cs), (rm, rs) = found["chooser"][0], found["retry"][0]
    if cm == rm:
        return None, [], "competing_authority"
    return (cm, rm), [cs, rs], None


def ranked_premises(prose, signatures):
    """Read the same source-linked rank and reentry clauses as plan(), or abstain.

    No history, implementation name, or observed outcome grants this authority.
    """
    if not isinstance(prose, str) or len(prose) > 48_000 or not isinstance(signatures, dict):
        return None
    try:
        roles, clauses, code = _premises(prose, signatures)
        if code is None:
            return {"chooser": roles[0], "reentry": roles[1], "clauses": clauses,
                    "rule": "priority_fifo_retry_requeue"}
    except (ValueError, TypeError, KeyError, SyntaxError, RecursionError):
        pass
    return None


# ---------------------------------------------------------------- typed binding


def _params(name, header):
    fn = state_contract._function(name, header)
    positional = fn.args.posonlyargs + fn.args.args
    return [(p.arg, ast.unparse(p.annotation) if p.annotation else None) for p in positional[1:]]


def _bind(signatures, method, step):
    names = [n for n, _ in _params(method, signatures[method])]
    args, kwargs = step["args"], step["kwargs"]
    if len(args) > len(names):
        return None
    bound = dict(zip(names, args))
    for k, v in kwargs.items():
        if k in bound or k not in names:
            return None
        bound[k] = v
    return bound


def _typed(signatures, method, bound):
    ann = dict(_params(method, signatures[method]))
    ids = [n for n, t in ann.items() if t == "str"]
    if len(ids) != 1 or ann.get("priority") != "int":
        return None
    idn = ids[0]
    if type(bound.get(idn)) is not str or type(bound.get("priority")) is not int:
        return None
    return idn, "priority"


def _returns(step, value):
    exp = step.get("expect")
    return exp == {"return": value} and type(exp["return"]) is type(value)


def _is_status_read(step, ida, signatures):
    if step["method"] != "status" or "status" not in signatures:
        return False
    b = _bind(signatures, "status", step)
    return b is not None and list(b.values()) == [ida] and _returns(step, "queued")


def _match(history, signatures, chooser, retry):
    """Fresh history starting enqueue(B,pB) enqueue(A,pA<pB) chooser->A retry(A)->True [status read] chooser->A."""
    steps = history["steps"]
    if len(steps) > _MAX_STEPS or len(steps) < 5:
        return None
    s1, s2, s3, s4 = steps[:4]
    enqueue = s1["method"]
    if s2["method"] != enqueue or enqueue in (chooser, retry):
        return None
    if s3["method"] != chooser or s4["method"] != retry:
        return None
    b1, b2 = _bind(signatures, enqueue, s1), _bind(signatures, enqueue, s2)
    if b1 is None or b2 is None:
        return None
    roles = _typed(signatures, enqueue, b1)
    if roles is None or _typed(signatures, enqueue, b2) != roles:
        return None
    idn, prio = roles
    ida, idb = b2[idn], b1[idn]
    if ida == idb or b2[prio] >= b1[prio]:
        return None
    rb = _bind(signatures, retry, s4)
    if rb is None or list(rb.values()).count(ida) != 1 or idb in rb.values():
        return None
    if not (_returns(s3, ida) and _returns(s4, True)):
        return None
    j = 4
    if _is_status_read(steps[j], ida, signatures):
        j += 1
    if j >= len(steps) or steps[j]["method"] != chooser or not _returns(steps[j], ida):
        return None
    return {"i": 0, "j": j, "enqueue": enqueue, "idn": idn, "prio": prio, "ida": ida, "idb": idb}


def _plain(step):
    if step.get("method") == state_contract.HANDLE_ACTION:
        handle, path, value = step["args"]
        return {"action": "set_item", "handle": handle, "path": path, "value": value}
    fields = ("action", "handle", "path", "value") if "action" in step else (
        "method", "args", "kwargs", *state_contract.PUBLIC_CALL_FIELDS, "expect",
    )
    return {key: step[key] for key in fields if key in step}


def _represented(histories, derived):
    """True when an existing history exactly equals the derived one (same constructor)."""
    want = [_plain(s) for s in derived["steps"]]
    for h in histories:
        if [_plain(s) for s in h["steps"]] == want and h.get("construct") == derived.get("construct"):
            return True
    return False


# ------------------------------------------------------------------ derivation


def _with_priority(signatures, hit, step, value):
    names = [n for n, _ in _params(hit["enqueue"], signatures[hit["enqueue"]])]
    args, kwargs = list(step["args"]), dict(step["kwargs"])
    index = names.index(hit["prio"])
    if index < len(args):
        args[index] = value
    else:
        kwargs[hit["prio"]] = value
    return args, kwargs


def _fresh(base, hit, signatures):
    """Plain derived steps (no source): retried id first, both at the shared priority."""
    steps = [_plain(s) for s in base["steps"]]
    shared = _bind(signatures, hit["enqueue"], steps[0])[hit["prio"]]
    first, second = copy.deepcopy(steps[1]), copy.deepcopy(steps[0])
    for s in (first, second):
        s["args"], s["kwargs"] = _with_priority(signatures, hit, s, shared)
    chosen = copy.deepcopy(steps[hit["j"]])
    chosen["expect"] = {"return": hit["idb"]}
    return [first, second, copy.deepcopy(steps[2]), copy.deepcopy(steps[3]), chosen]


def _supported(semantics, signatures):
    return (
        isinstance(semantics, dict)
        and semantics.get("code") == "state_contract:ready"
        and isinstance(semantics.get("histories"), list)
        and 0 < len(semantics["histories"]) <= _MAX_HISTORIES
        and all(isinstance(h, dict) and isinstance(h.get("steps"), list) for h in semantics["histories"])
        and isinstance(semantics.get("methods"), dict)
        and set(signatures) <= set(semantics["methods"])
    )


def _find(semantics, signatures, chooser, retry):
    for index, history in enumerate(semantics["histories"]):
        hit = _match(history, signatures, chooser, retry)
        if hit:
            return index, hit
    return None


def _extend(semantics, derived, methods, signatures, *, allow_single=False):
    """Re-run state_contract._evidence over originals plus the derived history."""
    entries = []
    for h in semantics["histories"]:
        e = {"steps": [(_plain(s), s.get("source")) for s in h["steps"]]}
        if "construct" in h:
            e["construct"] = h["construct"]
            e["construct_source"] = h.get("construct_source")
        entries.append(e)
    entries.append(derived)
    evidence = state_contract._evidence(entries, methods, signatures, allow_single=allow_single,
                                        allow_unjudged=bool(semantics.get("native_test_basis")))
    out = copy.deepcopy(semantics)
    out.update(evidence)
    out["basis"] = _digest([semantics.get("basis"), "receiver_inquiry", derived["steps"]])
    return out


def plan(prose, signatures, semantics):
    if not isinstance(prose, str) or not isinstance(signatures, dict) or not _supported(semantics, signatures):
        return _abstain("unsupported_input", semantics)
    try:
        roles, sources, code = _premises(prose, signatures)
        if code:
            return _abstain(code, semantics)
        chooser, retry = roles
        found = _find(semantics, signatures, chooser, retry)
        if not found:
            return _abstain("no_example", semantics)
        index, hit = found
        base = semantics["histories"][index]
        anchor = [{"clause": s, "history": index} for s in sources]
        plain = _fresh(base, hit, signatures)
        origins = [1, 0, 2, 3, hit["j"]]
        derived = {
            "steps": [
                (s, {"derived_from": {"history": index, "step": k}, "clauses": sources})
                for s, k in zip(plain, origins, strict=True)
            ]
        }
        if "construct" in base:
            derived["construct"] = copy.deepcopy(base["construct"])
            derived["construct_source"] = copy.deepcopy(base.get("construct_source"))
        probe = {"steps": [{**s} for s in plain]}
        if "construct" in base:
            probe["construct"] = base["construct"]
        if _represented(semantics["histories"], probe):
            return _abstain("already_represented", semantics)
        methods = {n: state_contract._signature(n, s) for n, s in signatures.items()}
        new = _extend(semantics, derived, methods, signatures)
    except state_contract._Refused as error:
        return _abstain("conflicting_history" if "conflicting" in error.code else "unsupported_input", semantics, str(error))
    except (ValueError, TypeError, KeyError, SyntaxError, IndexError):
        return _abstain("unsupported_input", semantics)
    history = new["histories"][-1]
    warrant = {
        "rule": "priority_fifo_retry_requeue",
        "clauses": sources,
        "anchors": anchor,
        "example": {"history": index, "steps": copy.deepcopy([_plain(s) for s in base["steps"]])},
    }
    return {"code": READY, "detail": "", "checks": [{"history": history, "warrant": warrant}], "semantics": new}
