"""Score the structured contract and size local AST replies from measured calls."""

import ast
import copy
import json
import math
import warnings
from pathlib import Path


def _json_nodes(value):
    """The JSON nodes of a value: a dict is 1 plus its values, a list 1 plus its items, anything else 1."""
    total, pending = 0, [value]
    while pending:
        node = pending.pop()
        total += 1
        if isinstance(node, dict):
            pending.extend(node.values())
        elif isinstance(node, list):
            pending.extend(node)
    return total


def _tree_nodes(source, mode):
    """The syntax-tree nodes of one source string, or None when it does not parse."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # a warning about the measured text is not a parse failure
            return len(list(ast.walk(ast.parse(source, mode=mode))))
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        return None


def _list_of_dicts(value):
    return isinstance(value, list) and all(isinstance(item, dict) for item in value)


def contract_score(context):
    """The complexity of one write call, computed from its context (pure).

    The parts:
      "json":    the JSON nodes of the whole context. A dict counts 1 plus its values, a list 1 plus its items, and any
                 other value 1, so a string counts 1 here however long it is;
      "tests":   the syntax-tree nodes of context["function"]["intent_test"]["source"]:
                 len(list(ast.walk(ast.parse(s))));
      "below":   the same count, summed over the "source" of each entry of context.get("below", []) that has one (a
                 str);
      "intents": the syntax-tree nodes of each object's "intent", where it is a str (ast.parse(s, mode="eval")), summed
                 over context["file"]["objects"] and context["function"]["objects"] where present.

    Returns {"score": the sum of the parts, "parts": {"json", "tests", "below", "intents"}}.
    Codes:
      "invalid": context is not a dict, or context["function"]["intent_test"]["source"] is not a str, or any of these
                 is present and malformed: context["below"] (it must be a list of dicts), context["file"] (a dict),
                 context["file"]["objects"] or context["function"]["objects"] (each a list of dicts). An entry with no
                 "source", or an object with no str "intent", is not malformed: it adds nothing;
      "unparsed:<path>": the first string that does not parse, checked in this order: "function.intent_test.source",
                         "below[<i>].source", "file.objects[<i>].intent", "function.objects[<i>].intent".
    """
    if not isinstance(context, dict):
        return "invalid"
    function = context.get("function")
    if not isinstance(function, dict):
        return "invalid"
    intent_test = function.get("intent_test")
    test = intent_test.get("source") if isinstance(intent_test, dict) else None
    if not isinstance(test, str):
        return "invalid"

    # A part that is absent is empty; a part that is present, even as null, must be well formed. Every shape check
    # runs before any string is parsed, so a malformed context is "invalid" whatever its strings say.
    below = context.get("below", [])
    file = context.get("file", {})
    if not _list_of_dicts(below) or not isinstance(file, dict):
        return "invalid"
    file_objects, function_objects = file.get("objects", []), function.get("objects", [])
    if not (_list_of_dicts(file_objects) and _list_of_dicts(function_objects)):
        return "invalid"

    # The strings to measure, in the order "unparsed" names them: (part, path, text, parse mode). An entry or object
    # without a str there adds nothing, and the index <i> is the position in its list.
    work = [("tests", "function.intent_test.source", test, "exec")]
    for i, entry in enumerate(below):
        if isinstance(entry.get("source"), str):
            work.append(("below", f"below[{i}].source", entry["source"], "exec"))
    for where, objects in (("file", file_objects), ("function", function_objects)):
        for i, obj in enumerate(objects):
            if isinstance(obj.get("intent"), str):
                work.append(("intents", f"{where}.objects[{i}].intent", obj["intent"], "eval"))

    parts = {"json": 0, "tests": 0, "below": 0, "intents": 0}
    for part, path, text, mode in work:
        nodes = _tree_nodes(text, mode)
        if nodes is None:
            return f"unparsed:{path}"
        parts[part] += nodes
    parts["json"] = _json_nodes(context)
    return {"score": sum(parts.values()), "parts": parts}


def _is_int(value):
    # A bool is never an int here.
    return isinstance(value, int) and not isinstance(value, bool)


def _is_count(value):
    return _is_int(value) and value >= 0


def _is_finite(value):
    # An int is finite by nature (math.isfinite would itself raise OverflowError on a huge one);
    # only a float can be infinite or NaN. A bool is never a number here.
    return _is_int(value) or (isinstance(value, float) and math.isfinite(value))


def _is_positive_number(value):
    return _is_finite(value) and value > 0


def write_cap(score, prompt_chars, calibration):
    """The output cap for one write call, from its complexity, with the window check (pure).

    calibration: {"tokens_per_point": a number > 0, "chars_per_token": a number > 0, "window": an int > 0,
                  "overhead_tokens": an int >= 0 (optional, default 0)}. tokens_per_point is already the ratio for this
                  setup (thinking or not), margin included. A bool is never a number or an int here, and neither is
                  an infinite or NaN float (math.isfinite).

    num_predict            = ceil(score * tokens_per_point)
    prompt_tokens_estimate = ceil(prompt_chars / chars_per_token) + overhead_tokens
    needed                 = prompt_tokens_estimate + num_predict
    Returns {"num_predict": ..., "prompt_tokens_estimate": ..., "needed": ...}.

    Codes, checked in this order:
      "invalid": score or prompt_chars is not an int >= 0; calibration is not a dict; overhead_tokens is present and
                 not an int >= 0;
      "uncalibrated:tokens_per_point", "uncalibrated:chars_per_token", "uncalibrated:window": that key is missing,
                 None, not a number (for window: not an int), or not > 0;
      "over_capacity:<needed>/<window>": needed > window.
    The function never raises. A computation that overflows (OverflowError), or gives a value that is not finite, is
    "invalid".
    """
    if not (_is_count(score) and _is_count(prompt_chars) and isinstance(calibration, dict)):
        return "invalid"
    # "Present" means the key exists: a present None is not an int >= 0, so it is "invalid".
    overhead_tokens = calibration.get("overhead_tokens", 0)
    if not _is_count(overhead_tokens):
        return "invalid"

    tokens_per_point = calibration.get("tokens_per_point")
    if not _is_positive_number(tokens_per_point):
        return "uncalibrated:tokens_per_point"
    chars_per_token = calibration.get("chars_per_token")
    if not _is_positive_number(chars_per_token):
        return "uncalibrated:chars_per_token"
    window = calibration.get("window")
    if not (_is_int(window) and window > 0):
        return "uncalibrated:window"

    try:
        predicted = score * tokens_per_point
        prompt_estimate = prompt_chars / chars_per_token
        if not (_is_finite(predicted) and _is_finite(prompt_estimate)):
            return "invalid"
        num_predict = math.ceil(predicted)
        prompt_tokens_estimate = math.ceil(prompt_estimate) + overhead_tokens
        needed = prompt_tokens_estimate + num_predict
        if needed > window:
            return f"over_capacity:{needed}/{window}"
    except (ArithmeticError, ValueError):
        # OverflowError (a number too large to convert or to ceil) and ValueError (an int too long to print).
        return "invalid"
    return {"num_predict": num_predict, "prompt_tokens_estimate": prompt_tokens_estimate, "needed": needed}


# ── The production output-headroom policy (docs/ARCHITECTURE.md, The build, item 3) ─────────────────────────────────
#
# A profile opts in with ``"output_headroom": {"policy": OUTPUT_HEADROOM_QWEN35_4B, "factor": 2, "deadline_tokens":
# 2048}``; ``deadline_tokens`` is the allowance the profile's own ``timeout_s`` was set for. Nothing else
# does, so another profile, an experiment's own record and a replay under its recorded profile keep the allowance
# they name. The policy multiplies the FIRST-attempt reply allowance once, whatever sized it (a measured cap, the
# profile's own ``num_predict`` or a seat's cassette). It is a headroom over an allowance already sized by the form
# (measured or an explicitly uncalibrated profile fallback); it is not a measure of the call's difficulty and
# carries no σ. A length retry doubles the allowance it replaces (``contract._larger_reply``), so it never applies
# the factor again.

FRAMING_TOKENS = 1024  # the chat template's share of a window (decisions.context_window)
OUTPUT_HEADROOM_QWEN35_4B = "qwen3.5-4b-output-headroom/v1"
OUTPUT_HEADROOM_FACTOR = 2


def reply_allowance(record, original, *, prompt_bytes, maximum):
    """The first-attempt reply allowance a profile's headroom policy gives one request, with its receipt (pure).

    ``record`` is the profile; ``original`` the allowance the form or seat sized (an int > 0); ``prompt_bytes`` the
    request's bytes (a byte a token, as ``decisions.context_window`` counts); ``maximum`` the exact context limit the
    profile declares (an int > 0), or None when it declares none. ``None`` when the profile names no policy: the
    caller changes nothing and records nothing. Otherwise a dict::

        {"policy", "factor", "original", "wanted": original * factor, "available", "effective", "limited_by",
         "applied", "deadline_reference"}

    ``available`` is the reply room the limit leaves after the prompt and the chat framing (None: no known limit; it
    may be negative). ``effective`` is ``wanted`` when it fits, else the room that is left, never less than
    ``original``: a request only the original allowance fits keeps it, and the caller's own context check, not this
    one, decides whether even that fits. ``limited_by`` is ``"context"`` when the room cut the headroom. A policy
    that cannot be read, or an allowance that is not an int > 0, is ``applied`` False with ``effective`` the
    original and a ``why``. ``deadline_reference`` is the allowance the profile's wall was set for
    (``deadline_tokens``, else ``original``): ``transport_deadline`` scales the wall only above it."""
    policy = record.get("output_headroom") if isinstance(record, dict) else None
    if policy is None:
        return None
    named = policy.get("policy") if isinstance(policy, dict) else None
    factor = policy.get("factor") if isinstance(policy, dict) else None
    reference = policy.get("deadline_tokens") if isinstance(policy, dict) else None
    reference = reference if _is_int(reference) and reference > 0 else original
    receipt = {"policy": named, "factor": factor, "original": original, "effective": original, "applied": False,
               "deadline_reference": reference}
    if not (isinstance(named, str) and _is_int(factor) and factor >= 1):
        return {**receipt, "why": "output_headroom:invalid"}
    if not (_is_int(original) and original > 0 and _is_count(prompt_bytes)):
        return {**receipt, "why": "output_headroom:allowance_invalid"}
    wanted = original * factor
    available = maximum - prompt_bytes - FRAMING_TOKENS if _is_int(maximum) and maximum > 0 else None
    effective, limited = wanted, None
    if available is not None and wanted > available:
        effective, limited = max(original, available), "context"
    return {**receipt, "wanted": wanted, "available": available, "effective": effective, "limited_by": limited,
            "applied": effective > original}


def transport_deadline(base_seconds, reference, allowance, telemetry=None):
    """The seconds one request may take to produce ``allowance`` reply tokens, with its basis (pure).

    ``base_seconds`` is the deadline the setup was validated with, for ``reference`` tokens (None: the allowance is
    not scaled). A prior reply that stopped at its allowance (``telemetry`` with ``done_reason`` ``length``, a
    positive ``output_tokens`` and ``total_ms``) gives an observed throughput: the deadline is that rate over
    ``allowance`` plus the slack the prior call left in the base, never under the base
    (``prior_length_total_ms_and_output_tokens``). Without one, an allowance above ``reference`` scales the base in
    proportion (``profile_timeout_scaled_to_allowance``: an assumed, not measured, rate). Otherwise the base
    stands (``profile_timeout``). A deadline is a bound on the wire call; running out of it leaves no
    ``done_reason``, which is how it differs from an output allowance spent (``length``)."""
    base = {"seconds": base_seconds, "basis": "profile_timeout", "base_seconds": base_seconds}
    if not (_is_positive_number(base_seconds) and _is_int(allowance) and allowance > 0):
        return base
    tokens = telemetry.get("output_tokens") if isinstance(telemetry, dict) else None
    ms = telemetry.get("total_ms") if isinstance(telemetry, dict) else None
    if (
        isinstance(telemetry, dict)
        and telemetry.get("done_reason") == "length"
        and _is_int(tokens)
        and tokens > 0
        and _is_positive_number(ms)
    ):
        elapsed = ms / 1000
        slack = max(0.0, base_seconds - elapsed)
        return {**base, "seconds": max(base_seconds, math.ceil(elapsed * allowance / tokens + slack)),
                "basis": "prior_length_total_ms_and_output_tokens", "previous_total_ms": ms, "previous_output_tokens": tokens}
    if _is_int(reference) and reference > 0 and allowance > reference:
        return {**base, "seconds": math.ceil(base_seconds * allowance / reference),
                "basis": "profile_timeout_scaled_to_allowance", "reference_allowance": reference, "allowance": allowance}
    return base


def length_retry_cause(replaced, telemetry):
    """The cause a length retry may name, and the positive count the wire reported (pure): ``(cause, tokens)``.

    ``done_reason`` ``length`` is the backend's reason alone. ``output_allowance_spent`` needs the reply's own positive
    ``output_tokens`` reaching ``replaced``, the allowance the retry replaces; a positive count below it, or no usable
    count, is ``backend_length_stop`` and does not say the allowance was used up. ``telemetry`` None (the caller carried
    no reply) keeps the original ``output_allowance_spent`` receipt. ``tokens`` is the positive count or None."""
    if telemetry is None:
        return "output_allowance_spent", None
    tokens = telemetry.get("output_tokens") if isinstance(telemetry, dict) else None
    counted = tokens if _is_int(tokens) and tokens > 0 else None
    if counted is not None and _is_int(replaced) and counted >= replaced:
        return "output_allowance_spent", counted
    return "backend_length_stop", counted


_INT_KEYS = ("score", "output_tokens", "prompt_chars", "prompt_tokens")
_BOOL_KEYS = ("correct", "thinking")


def _margin_ok(margin):
    """True for a finite int or float >= 1 that is not a bool."""
    if isinstance(margin, bool) or not isinstance(margin, (int, float)):
        return False
    try:
        return math.isfinite(margin) and margin >= 1
    except OverflowError:  # an int too large to be a float is no usable finite margin
        return False


def _measure(row):
    """(tokens per point, chars per token, correct, thinking) of a valid row; None when the row is skipped."""
    if not isinstance(row, dict):  # no keys at all: a row missing every key
        return None
    score, out, chars, toks = (row.get(key) for key in _INT_KEYS)  # .get: a missing key is None, nothing is inserted
    correct, thinking = (row.get(key) for key in _BOOL_KEYS)
    if not all(_is_int(v) and v > 0 for v in (score, out, chars, toks)):
        return None
    if not isinstance(correct, bool) or not isinstance(thinking, bool):
        return None
    try:
        return out / score, chars / toks, correct, thinking
    except OverflowError:  # a ratio too large for a float cannot be measured: out of range
        return None


def calibrate(rows, margin):
    """The measured ratios write_cap needs, from recorded calls (pure).

    rows: a list of dicts holding "score", "output_tokens", "prompt_chars" and "prompt_tokens" (each an int > 0),
          "correct" and "thinking" (each a bool). Other keys are ignored. A bool is never an int here. A row missing a
          key, or with a value of the wrong type or out of range, is skipped and counted. The caller passes rows of one
          model, one operation and one cell form only. This function does not separate them.
    margin: a finite number >= 1 (not a bool; math.isfinite).

    tokens_per_point, per setup: the largest output_tokens / score over the CORRECT valid rows of that setup, times
      margin. "plain" comes from rows with thinking False, "thinking" from rows with thinking True. A setup with no
      correct row gets None, and is named in "missing".
    chars_per_token: the smallest prompt_chars / prompt_tokens over all valid rows. This is the cautious end, since it
      estimates more tokens.

    Returns {"plain": ..., "thinking": ..., "chars_per_token": ..., "rows": <the number of valid rows>,
             "skipped": <the number of invalid rows>, "missing": [names, in the order "plain", "thinking"]}.
    Codes: "invalid" (rows is not a list, or margin is not a number >= 1); "no_rows" (there is no valid row).
    """
    if not isinstance(rows, list) or not _margin_ok(margin):
        return "invalid"
    measured = [m for m in map(_measure, rows) if m is not None]
    if not measured:
        return "no_rows"
    tokens_per_point = {}
    missing = []
    for name, wants_thinking in (("plain", False), ("thinking", True)):
        ratios = [tpp for tpp, _, correct, thinking in measured if correct and thinking == wants_thinking]
        tokens_per_point[name] = max(ratios) * margin if ratios else None
        if not ratios:
            missing.append(name)
    return {
        "plain": tokens_per_point["plain"],
        "thinking": tokens_per_point["thinking"],
        "chars_per_token": min(cpt for _, cpt, _, _ in measured),
        "rows": len(measured),
        "skipped": len(rows) - len(measured),
        "missing": missing,
    }


# ── σ-routing and the shipped calibration (docs/ARCHITECTURE.md, The build, item 4) ─────────────────────────────────
#
# The shipped measurements live in calibration.json beside this module: {<model key>: {<form>: {"margin": <number>,
# "rows": [<harvest row>, ...]}}}. A model's profile in contract.MODELS may also carry its own "write_calibration";
# the two are merged per form. The routing threshold is data, not a guess: a function is handed back for
# decomposition only when the model has at least DECOMPOSE_AFTER measured attempts at its form on functions at least as
# hard, by the σ of their references (``sigma_reference``, under the same ``sigma_regime``), and none was correct. A
# function whose σ is unmeasured is routed by its form alone, on the same threshold.


DECOMPOSE_AFTER = 3
SHIPPED = Path(__file__).with_name("calibration.json")
# A form new to the shipped file takes the margin of the one form the shipped profile has measured (qwen3.5-4b,
# holes:expr, 2.0); calibrate's own reviewed margin replaces it by hand.
DEFAULT_MARGIN = 2.0


def _row_key(row):
    """A row's identity: its JSON with keys sorted. The same measurement given twice is one row."""
    return json.dumps(row, sort_keys=True, ensure_ascii=False, default=str)


def _forms_ok(forms):
    """One model's calibration: ``{<form>: {"rows": [...], "margin"?: ...}}``, each form a str, each entry a dict
    whose rows are a list. The rows themselves are calibrate's to judge."""
    return isinstance(forms, dict) and all(
        isinstance(form, str) and isinstance(entry, dict) and isinstance(entry.get("rows"), list) for form, entry in forms.items()
    )


def _shipped_ok(shipped):
    """calibration.json's shape: ``{<model key>: <one model's calibration>}``."""
    return isinstance(shipped, dict) and all(isinstance(key, str) and _forms_ok(forms) for key, forms in shipped.items())


def load_shipped(path=None):
    """The shipped calibration (calibration.json beside this module, or ``path``), or ``"invalid"`` when it cannot be
    read in its shape."""
    try:
        shipped = json.loads(Path(path or SHIPPED).read_text())
    except (OSError, ValueError):
        return "invalid"
    return shipped if _shipped_ok(shipped) else "invalid"


def _cautious_margin(margins):
    """The largest usable margin of those given (the cautious end: a larger margin reserves a longer reply); when none
    is usable, the first one given, so calibrate names it ``invalid``; None when none is given."""
    usable = [m for m in margins if _margin_ok(m)]
    if usable:
        return max(usable)
    return next((m for m in margins if m is not None), None)


def _merged(own, theirs):
    """Two calibrations of one model, merged per form (pure; neither is changed, and the rows are copies): each form's
    rows, the profile's first, each row once, and the cautious end of the two margins."""
    out = {}
    for form in [*own, *(f for f in theirs if f not in own)]:
        entries = [entry for entry in (own.get(form), theirs.get(form)) if entry is not None]
        rows, seen = [], set()
        for entry in entries:
            for row in entry["rows"]:
                key = _row_key(row)
                if key not in seen:
                    seen.add(key)
                    rows.append(copy.deepcopy(row))
        out[form] = {"margin": _cautious_margin([entry.get("margin") for entry in entries]), "rows": rows}
    return out


def _model_calibration(model_key, record):
    """The profile's and the shipped file's calibration of one model, merged; ``"invalid"`` when the profile's own
    calibration is not in its shape, ``"invalid:shipped"`` when the shipped file is not."""
    own = record.get("write_calibration", {}) if isinstance(record, dict) else None
    if not _forms_ok(own):
        return "invalid"
    shipped = load_shipped()
    if shipped == "invalid":
        return "invalid:shipped"
    return _merged(own, shipped.get(model_key, {}))


def _measured(row):
    """A stored reply observation: integer output tokens, boolean correctness and boolean thinking.

    This validates the historical row shape, not behavioral measurement. A filled reply may have no final function
    fate; keep its token evidence here and let _attempt_status decide whether it is a routing vote.
    """
    return isinstance(row, dict) and _is_count(row.get("output_tokens")) and isinstance(row.get("correct"), bool) and isinstance(row.get("thinking"), bool)


def _attempt_status(row):
    """The row's routing standing: correct, wrong, unmeasured, truncated, or invalid (pure).

    Invalid token/correctness/setup types are invalid. Truncation has its own reply-budget remedy. A filled reply
    whose function never reached a final done/handback fate is unmeasured: a skipped or absent fate is not a failure.
    Legacy profile rows without fill/fate fields keep their explicitly recorded boolean correctness meaning.
    Other typed refusals and final fates retain the existing correctness interpretation; this function does not
    infer behavioral wrongdoing from the prose of a Detective ending.
    """
    if not _measured(row):
        return "invalid"
    if row.get("fill") == "truncated":
        return "truncated"
    if row.get("fill") == "filled" and row.get("route") not in ("done", "handback"):
        return "unmeasured"
    return "correct" if row["correct"] else "wrong"


def _decision(rows, thinking):
    """Decompose after DECOMPOSE_AFTER wrong votes with no correct vote in this setup; otherwise call (pure).

    _attempt_status keeps filled-but-unmeasured replies, malformed rows and truncations out of the vote. Their
    original rows remain available to storage and token calibration; a truncation still has the reply-budget remedy.
    """
    outcomes = [_attempt_status(row) for row in rows if isinstance(row, dict) and row.get("thinking") is thinking]
    return "decompose" if outcomes.count("wrong") >= DECOMPOSE_AFTER and "correct" not in outcomes else "call"


def profile_calibration(model_key, record):
    """The write calibration for one model (pure over the shipped file): ``record["write_calibration"]`` merged per
    form with the rows calibration.json holds for ``model_key``, as ``{<form>: {"margin", "rows"}}``.

    Per form the rows are the profile's then the shipped file's, each row once (the same JSON is one row), and the
    margin is the larger usable one of the two. A form none of whose rows ``calibrate`` can measure is left out: a
    harvest row may lack ``prompt_tokens`` or ``output_tokens``, and such a form is uncalibrated, so the write call
    uses the profile's reservation rather than failing ``no_rows``. The profile's rows, which carry only calibrate's
    keys, merge unchanged. Codes: ``invalid`` (the profile's ``write_calibration`` is not ``{<form>: {"rows": list,
    ...}}``) · ``invalid:shipped`` (calibration.json cannot be read in its shape)."""
    merged = _model_calibration(model_key, record)
    if isinstance(merged, str):
        return merged
    return {form: entry for form, entry in merged.items() if any(_measure(row) is not None for row in entry["rows"])}


def _as_hard(rows, sigma, regime):
    """The rows whose function was measured at least as hard as ``sigma`` under the same regime: an int
    ``sigma_reference`` (σ of the function's reference, ``sigma.measure``) ``>= sigma`` and a ``sigma_regime`` equal to
    ``regime``. A row without them says nothing about σ, and σ of another regime is never compared."""
    return [
        row for row in rows
        if isinstance(row, dict) and _is_count(row.get("sigma_reference")) and row["sigma_reference"] >= sigma and row.get("sigma_regime") == regime
    ]


def route(model_key, record, form, *, sigma=None, regime=None):
    """``"call"`` or ``"decompose"`` for one function, before its call.

    With ``sigma``, the function's measured σ (an int >= 0, ``sigma.measure``) under ``regime`` (its sample source,
    ``sigma.TEACHING`` or ``sigma.INTENT_CALLS``), the route reads σ: decompose only when this model's measured
    attempts at this form, at ``sigma_reference >= sigma`` under the same ``sigma_regime``, number at least
    ``DECOMPOSE_AFTER`` and none is correct. The model has measurably never completed a function this hard. One correct
    attempt at least this hard keeps it a call, and failures only on easier functions never decompose it. A row without
    ``sigma_reference`` (rows recorded before σ was measured), or of another regime, does not count. With ``sigma``
    None, or anything else not a count, σ is unmeasured and the form decides: decompose only when the measured rows for
    (model, form) number at least ``DECOMPOSE_AFTER`` and none is correct. The caller records which one decided.

    The rows are the merged ones (``profile_calibration``'s, before it leaves out forms calibrate cannot measure). A
    routing vote requires integer ``output_tokens``, boolean ``correct``, and boolean ``thinking`` equal to this
    profile's setting (``record["think"] is True``), since thinking changes what the model completes. A filled reply
    without a final ``done``/``handback`` fate is unmeasured and does not vote. Profile-only legacy rows retain their
    recorded correctness; other typed refusals and final fates retain the existing interpretation. A truncated reply
    (``fill`` ``truncated``) is not counted, since its remedy is a larger reply allowance
    (``reply_budget``), not a split hole. A calibration that cannot be read decides nothing: ``"call"``, and the write
    call reports it."""
    merged = _model_calibration(model_key, record)
    if isinstance(merged, str):
        return "call"
    rows = (merged.get(form) or {}).get("rows", [])
    return _decision(_as_hard(rows, sigma, regime) if _is_count(sigma) else rows, record.get("think") is True)


def merge_rows(shipped, model_key, rows):
    """``shipped`` (calibration.json's object) with ``rows`` (harvest rows of ``model_key``) added per form, each row
    once (pure).

    A row is added under its own ``form``, to a form new to the file with ``DEFAULT_MARGIN``. A row of another model,
    without a str ``form``, or that is not a measured attempt (``_measured``: no reply was measured, or its fill was
    never typed) is not shipped: it carries no measurement. ``shipped`` is not changed. Code: ``invalid`` (``shipped``
    is not in calibration.json's shape, or ``rows`` is not a list)."""
    if not _shipped_ok(shipped) or not isinstance(rows, list):
        return "invalid"
    out = copy.deepcopy(shipped)
    for row in rows:
        if not (_measured(row) and row.get("model") == model_key and isinstance(row.get("form"), str)):
            continue
        entry = out.setdefault(model_key, {}).setdefault(row["form"], {"margin": DEFAULT_MARGIN, "rows": []})
        if _row_key(row) not in {_row_key(kept) for kept in entry["rows"]}:
            entry["rows"].append(copy.deepcopy(row))
    return out


def _shown(value):
    return f"{value:.3f}" if isinstance(value, float) else str(value)


def _setup_line(model_key, form, thinking, rows):
    """One calibration summary, with stored reply counts and the independently decided route.

    Nonzero unmeasured/truncated counts are appended explicitly. Those observations remain in rows and token
    calibration but never become failed-attempt votes. Ordinary summaries retain their existing format.
    """
    measured = [row for row in rows if _measured(row) and row["thinking"] is thinking]
    stats = calibrate(rows, DEFAULT_MARGIN)
    ratio = stats["thinking" if thinking else "plain"] if isinstance(stats, dict) else stats
    chars = stats["chars_per_token"] if isinstance(stats, dict) else stats
    outcomes = [_attempt_status(row) for row in measured]
    residual = "".join(f"\t{code}={outcomes.count(code)}" for code in ("unmeasured", "truncated") if code in outcomes)
    return (
        f"{model_key}\t{form}\t{'thinking' if thinking else 'plain'}\trows={len(measured)}"
        f"\tcorrect={sum(row['correct'] for row in measured)}\troute={_decision(rows, thinking)}"
        f"\ttokens_per_point={_shown(ratio)}\tchars_per_token={_shown(chars)}{residual}"
    )


def calibrate_command(runs, write):
    """``calibrate RUN... [--write]``: the calibration rows the runs recorded (each play's ``calibration.jsonl``),
    summarised per model, form and setup: the measured attempts, how many were correct, the route they give, and the
    ratios ``calibrate`` measures from them at ``DEFAULT_MARGIN``. With ``write`` the measured rows are merged into
    calibration.json (``merge_rows``) for review in the diff. Exit codes: 0 summarised (and merged) · 1 no measured
    row · 2 unreadable (a run or its rows, or the shipped file)."""
    from .harvest import read_rows

    found = read_rows(runs)
    if isinstance(found, str):
        print(found)
        return 2
    rows = [row for _folder, row in found if _measured(row) and isinstance(row.get("model"), str) and isinstance(row.get("form"), str)]
    if not rows:
        print("no_rows")
        return 1
    groups: dict = {}
    for row in rows:
        groups.setdefault((row["model"], row["form"]), []).append(row)
    for (model_key, form), group in sorted(groups.items()):
        for thinking in sorted({row["thinking"] for row in group}):
            print(_setup_line(model_key, form, thinking, group))
    if not write:
        return 0
    shipped = load_shipped()
    if shipped == "invalid":
        print("unreadable:shipped")
        return 2
    before = sum(len(entry["rows"]) for forms in shipped.values() for entry in forms.values())
    for model_key in sorted({row["model"] for row in rows}):
        shipped = merge_rows(shipped, model_key, rows)
    after = sum(len(entry["rows"]) for forms in shipped.values() for entry in forms.values())
    SHIPPED.write_text(json.dumps(shipped, indent=1, ensure_ascii=False) + "\n")
    print(f"merged {after - before} rows into {SHIPPED}")
    return 0
