"""Reusable, premise-resolved input distinctions; never a second correctness judge.

Frozen stage-17 interfaces (docs/LEARNING_LAYER.md):
``empty() -> dict`` returns {format: 'uroboros.learning/1', rules: []}.
``validate(memory) -> dict`` validates every rule and returns an independent copy;
malformed memory raises ValueError('learning_memory_invalid'), never an empty ledger.
``retain(memory, unit, qualname, record, *, origin=None) -> dict`` recomputes the exact
current confirmed premise judgment of {id, call, observed}. Only entailed/contradicts
judgments create a content-addressed immutable rule. It returns status retained or
unresolved, memory, judgment (exact dict or None), check, residuals, and rule id when
retained. Caller-supplied judgments have no authority. Source provenance includes
contract identity, function, premises, domain and the resolved observation. Every public
residual is a record {code: str}; unavailable evidence is never a negative answer.
``points(memory, unit, qualname) -> list[str]`` proposes unique literal calls, mapping
argument positions and identical declared type frames onto destination parameter names.
This is a similarity proposal, not transfer of a source expected value.
``observation_record(observation, call) -> dict | str`` converts an actual inquiry
returned/raised observation into {id, call, observed:{returns:Python repr OR raises:name}}
or a named unsupported/unobserved code. Its literal codec preserves bool/int/float and
tuple/list distinctions. Nonfinite, callable, range and frozenset outputs are unsupported.
``observe(unit, qualname, reply, call) -> dict`` fills through contract.fill, renders
through _function_def and executes freshly through inquiry._execute. An observed result
contains status='observed' and record; otherwise status='unresolved' and code. Only
inert declarations precede the final target call, so a raised observation belongs to
that call. Unsupported dependencies/initializers are refused rather than substituted.
The ``representation`` records original and executed source with recomputed compiler
binding provenance from observer_bindings.prepare; only attested historical compiler
locals are capture-free rendered. Both observation and representation accompany checks.
``check(memory, unit, qualname, reply, *, cache=None) -> dict`` returns status
contradicts/compatible/unresolved/no_constraints, candidate_key, applicable_rules
[{rule, call}], checks [{rules, call, status, record, judgment, check}], and residuals.
Every candidate is freshly observed and judged by the destination's own confirmed
premises/domain. cache is reserved and never supplies an old elimination or observation.

Rules constrain candidate behavior at their mapped point, not all inputs. Unknown,
conflicting, outside-domain and unavailable evidence eliminates nothing. No input is
mutated; no file is read automatically; no model interprets a witness. Persistence and
production routing belong to the line, and question selection belongs to learning_questions.
"""

from __future__ import annotations

import ast
import builtins
import copy
import hashlib
import math

from . import contract as contracts
from . import inquiry, observer_bindings, premises
from .repair import candidate_key

FORMAT = "uroboros.learning/1"
LIMIT = 4096
_BAD_LITERAL = (ValueError, TypeError, SyntaxError, RecursionError, MemoryError, OverflowError)


def _digest(value: object) -> str:
    return hashlib.sha256(candidate_key(value).encode()).hexdigest()


def empty() -> dict:
    """A new ledger; no facts or eliminations are presumed."""
    return {"format": FORMAT, "rules": []}


def _literal_value(value: object, depth: int = 0) -> None:
    """Admit only finite bounded Python literal values, without coercing their types."""
    if depth > 16:
        raise ValueError("learning:literal_limit")
    kind = type(value)
    if value is None or kind is bool:
        return
    if isinstance(value, int) and kind is int:
        if value.bit_length() > LIMIT:
            raise ValueError("learning:literal_limit")
        return
    if isinstance(value, float) and kind is float:
        if not math.isfinite(value):
            raise ValueError("learning:nonfinite")
        return
    if isinstance(value, str) and kind is str:
        if len(value) > LIMIT:
            raise ValueError("learning:literal_limit")
        return
    if not isinstance(value, (list, tuple, set, dict)) or kind not in (list, tuple, set, dict) or len(value) > 128:
        raise ValueError("learning:literal_unsupported")
    values = [item for pair in value.items() for item in pair] if isinstance(value, dict) else value
    for item in values:
        _literal_value(item, depth + 1)


def _literal(text: object) -> object:
    if not isinstance(text, str) or len(text) > LIMIT:
        raise ValueError("learning:literal_invalid")
    tree = ast.parse(text, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 512:
        raise ValueError("learning:literal_limit")
    value = ast.literal_eval(tree)
    _literal_value(value)
    return value


def _render_literal(value: object) -> str:
    """Stable literal spelling, including nested sets across interpreter hash seeds."""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{_render_literal(k)}: {_render_literal(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(_render_literal(v) for v in value) + "]"
    if isinstance(value, tuple):
        items = ", ".join(_render_literal(v) for v in value)
        return "(" + items + ("," if len(value) == 1 else "") + ")"
    if isinstance(value, set):
        return "{" + ", ".join(sorted(_render_literal(v) for v in value)) + "}" if value else "set()"
    return repr(value)


def _literal_repr(value: object) -> str:
    _literal_value(value)
    result = _render_literal(value)
    if len(result) > LIMIT:
        raise ValueError("learning:literal_limit")
    return result


def _call(text: object) -> ast.Call:
    if not isinstance(text, str) or len(text) > LIMIT:
        raise ValueError("learning:call_invalid")
    node = ast.parse(text, mode="eval").body
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
        raise ValueError("learning:call_invalid")  # noqa: TRY004 — invalid serialized call; validation API uses ValueError
    if len(node.args) + len(node.keywords) > 128:
        raise ValueError("learning:call_invalid")
    if any(k.arg is None for k in node.keywords) or len({k.arg for k in node.keywords}) != len(node.keywords):
        raise ValueError("learning:call_invalid")
    for item in [*node.args, *(k.value for k in node.keywords)]:
        _literal(ast.unparse(item))
    return node


def _exception(name: object) -> str:
    if not isinstance(name, str) or not name.isidentifier():
        raise ValueError("learning:exception_unsupported")
    kind = getattr(builtins, name, None)
    if not isinstance(kind, type) or not issubclass(kind, BaseException):
        raise ValueError("learning:exception_unsupported")  # noqa: TRY004 — unsupported serialized exception name
    return name


def _decode(value: object, depth: int = 0) -> object:
    """Decode the inquiry wire without projecting distinct Python literal types together."""
    if depth > 16 or not isinstance(value, dict):
        raise ValueError("learning:observation_invalid")
    kind = value.get("type")
    scalar = {"NoneType", "bool", "int", "float", "str"}
    if kind in scalar and set(value) == {"type", "value"}:
        raw = value["value"]
        if kind == "NoneType" and raw is None or kind == "bool" and type(raw) is bool or kind == "str" and type(raw) is str:
            return raw
        if kind == "int" and isinstance(raw, str) and len(raw) <= LIMIT:
            number = int(raw)
            if str(number) == raw:
                return number
        if kind == "float" and isinstance(raw, str) and len(raw) <= 128:
            number = float.fromhex(raw)
            if number.hex() == raw:
                return number
        raise ValueError("learning:observation_invalid")
    if kind not in {"list", "tuple", "set", "dict"}:
        raise ValueError("learning:observation_unsupported")
    items = value.get("items")
    if set(value) != {"type", "items"} or not isinstance(items, list) or len(items) > 128:
        raise ValueError("learning:observation_invalid")
    if kind == "dict":
        if any(not isinstance(pair, list) or len(pair) != 2 for pair in items):
            raise ValueError("learning:observation_invalid")
        result = {_decode(pair[0], depth + 1): _decode(pair[1], depth + 1) for pair in items}
    else:
        decoded = [_decode(item, depth + 1) for item in items]
        result = {"list": list, "tuple": tuple, "set": set}[kind](decoded)
    if len(result) != len(items):
        raise ValueError("learning:observation_invalid")
    return result


def _record(record: object) -> dict:
    if not isinstance(record, dict) or not isinstance(record.get("id"), str) or not record["id"]:
        raise ValueError("learning:record_invalid")
    if "unread" in record:
        raise ValueError("learning:observation_unread")
    call = ast.unparse(_call(record.get("call")))
    observed = record.get("observed")
    if not isinstance(observed, dict):
        raise ValueError("learning:observation_missing")  # noqa: TRY004 — malformed record; validation API uses ValueError
    if set(observed) == {"returns"}:
        value = _literal(observed["returns"])
        outcome = {"returns": _literal_repr(value)}
        result_type = record.get("result_type")
        if "result_type" in record and result_type != type(value).__name__:
            raise ValueError("learning:observation_type_mismatch")
    elif set(observed) == {"raises"}:
        outcome = {"raises": _exception(observed["raises"])}
        result_type = None
    else:
        raise ValueError("learning:observation_invalid")
    return {"id": record["id"], "call": call, "observed": outcome, **({"result_type": result_type} if result_type is not None else {})}


def observation_record(observation: object, call: str) -> dict | str:
    """Adapt an actual runtime outcome; absence and failures remain named residuals."""
    try:
        canonical = ast.unparse(_call(call))
        if not isinstance(observation, dict):
            return "learning:observation_invalid"
        if observation.get("status") == "returned":
            observed = {"returns": _literal_repr(_decode(observation.get("value")))}
        elif observation.get("status") == "raised":
            exception = observation.get("exception")
            observed = {"raises": _exception(exception.get("type") if isinstance(exception, dict) else None)}
        else:
            return "learning:unobserved:" + str(observation.get("code") or observation.get("status") or "missing")
        payload = {"call": canonical, "observed": observed}
        return {"id": "observation:" + _digest(payload), **payload}
    except _BAD_LITERAL as exc:
        return str(exc) if str(exc).startswith("learning:") else "learning:observation_invalid"


def _frame(unit: dict, qualname: str) -> tuple[dict, ast.arguments, list]:
    if contracts.contract_verdict(unit) != "ok":
        raise ValueError("learning:contract_invalid")
    node, kind, _ = contracts._find(unit, qualname)
    inputs = (node.get("premises") or {}).get("inputs") if isinstance(node, dict) else None
    if kind != "function" or not isinstance(inputs, dict):
        raise ValueError("learning:frame_unavailable")
    args = premises.parameters(node)
    if args is None:
        fallback = ast.parse(f"def f({', '.join(inputs)}): pass").body[0]
        assert isinstance(fallback, ast.FunctionDef)
        args = fallback.args
    if args.vararg is not None or args.kwarg is not None:
        raise ValueError("learning:variadic_frame_unsupported")
    roles = []
    groups = ((args.posonlyargs, "positional_only"), (args.args, "positional"), (args.kwonlyargs, "keyword_only"))
    for parameters, parameter_kind in groups:
        for parameter in parameters:
            if parameter.arg not in inputs:
                raise ValueError("learning:frame_unavailable")
            roles.append({"position": len(roles), "name": parameter.arg, "kind": parameter_kind, "type": copy.deepcopy(inputs[parameter.arg])})
    if {r["name"] for r in roles} != set(inputs):
        raise ValueError("learning:frame_unavailable")
    return node, args, roles


def _point(record: dict, node: dict, args: ast.arguments, roles: list) -> list[str]:
    call = _call(record["call"])
    if not isinstance(call.func, ast.Name) or call.func.id != node["function"]:
        raise ValueError("learning:call_target")
    try:
        env = premises.bound(record["call"], args)
    except premises._UNEVALUABLE as exc:
        raise ValueError("learning:call_binding") from exc
    return [_literal_repr(env[r["name"]]) for r in roles]


def _resolved(judgment: object) -> bool:
    required = {"verdict", "expected", "clause", "by"}
    if not isinstance(judgment, dict) or not required <= set(judgment) <= required | {"grounds"}:
        return False
    verdict = judgment["verdict"]
    return (isinstance(verdict, str) and (verdict == "entailed" or verdict.startswith("contradicts:"))
            and _ground({key: judgment[key] for key in ("expected", "clause", "by")})
            and ("grounds" not in judgment or isinstance(judgment["grounds"], list)
                 and len(judgment["grounds"]) > 1 and all(_ground(row) for row in judgment["grounds"])))


def _ground(row: object) -> bool:
    return (isinstance(row, dict) and set(row) == {"by", "clause", "expected"}
            and all(row[key] is None or isinstance(row[key], str) for key in ("expected", "clause"))
            and isinstance(row["by"], list) and all(isinstance(value, str) for value in row["by"]))


def _validate_origin(origin: object, unit: dict, qualname: str) -> None:
    """A supplied binding attestation must reproduce under its own source contract."""
    if not isinstance(origin, dict) or 'representation' not in origin:
        return
    try:
        prepared = observer_bindings.validate(unit, qualname, origin['representation'])
        if origin.get('source') != prepared['rendered_source']:
            raise ValueError
    except ValueError as exc:
        raise ValueError('learning:origin_invalid') from exc


def _validate_rule(rule: object) -> None:
    keys = {"id", "frame", "point", "source", "record", "judgment", "origin"}
    if not isinstance(rule, dict) or set(rule) != keys:
        raise ValueError
    payload = {key: value for key, value in rule.items() if key != "id"}
    if rule["id"] != "rule:" + _digest(payload) or not _resolved(rule["judgment"]):
        raise ValueError
    source = rule["source"]
    if not isinstance(source, dict) or set(source) != {"contract", "digest", "function"} or not isinstance(source["function"], str):
        raise ValueError
    if source["digest"] != contracts.contract_digest(source["contract"]):
        raise ValueError
    node, args, roles = _frame(source["contract"], source["function"])
    record = _record(rule["record"])
    if candidate_key(record) != candidate_key(rule["record"]) or candidate_key(roles) != candidate_key(rule["frame"]):
        raise ValueError
    if candidate_key(_point(record, node, args, roles)) != candidate_key(rule["point"]):
        raise ValueError
    if premises.state(source["contract"], source["function"]) != "known":
        raise ValueError
    _validate_origin(rule['origin'], source['contract'], source['function'])


def validate(memory: object) -> dict:
    """Validate the whole ledger, including provenance, before returning a private copy."""
    try:
        candidate_key(memory)
        if not isinstance(memory, dict) or set(memory) != {"format", "rules"} or memory["format"] != FORMAT or not isinstance(memory["rules"], list):
            raise ValueError
        ids = set()
        for rule in memory["rules"]:
            _validate_rule(rule)
            if rule["id"] in ids:
                raise ValueError
            ids.add(rule["id"])
        return copy.deepcopy(memory)
    except (*_BAD_LITERAL, KeyError, AttributeError) as exc:
        raise ValueError("learning_memory_invalid") from exc


def retain(memory: object, unit: dict, qualname: str, record: object, *, origin: object = None) -> dict:
    """Retain one point only after the current confirmed source premises resolve it."""
    ledger = validate(memory)
    result = {"status": "unresolved", "memory": ledger, "judgment": None, "check": "not_checked", "residuals": []}
    try:
        candidate_key(origin)
        cleaned = _record(record)
        node, args, roles = _frame(unit, qualname)
        point = _point(cleaned, node, args, roles)
        _validate_origin(origin, unit, qualname)
    except (*_BAD_LITERAL, KeyError) as exc:
        result["residuals"] = [{"code": str(exc) if str(exc).startswith("learning:") else "learning:record_invalid"}]
        return result
    code, judgments = premises.decide_records(unit, qualname, [cleaned])
    judgment = judgments.get(cleaned["id"])
    result.update(check=code, judgment=copy.deepcopy(judgment))
    if code != "checked" or not _resolved(judgment):
        reason = code if code != "checked" else judgment.get("verdict", "learning:judgment_missing") if isinstance(judgment, dict) else "learning:judgment_missing"
        result["residuals"] = [{"code": reason}]
        return result
    payload = {"frame": roles, "point": point,
               "source": {"contract": copy.deepcopy(unit), "digest": contracts.contract_digest(unit), "function": qualname},
               "record": cleaned, "judgment": copy.deepcopy(judgment), "origin": copy.deepcopy(origin)}
    identity = "rule:" + _digest(payload)
    if all(rule["id"] != identity for rule in ledger["rules"]):
        ledger["rules"].append({"id": identity, **payload})
    result.update(status="retained", rule=identity)
    return result


def _mapped(ledger: dict, unit: dict, qualname: str) -> list[dict]:
    try:
        node, _, roles = _frame(unit, qualname)
    except (*_BAD_LITERAL, KeyError):
        return []
    shape = [{"kind": role["kind"], "type": role["type"]} for role in roles]
    mapped = []
    for rule in ledger["rules"]:
        other = [{"kind": role["kind"], "type": role["type"]} for role in rule["frame"]]
        if candidate_key(shape) != candidate_key(other):
            continue
        arguments = [value if role["kind"] == "positional_only" else f"{role['name']}={value}"
                     for role, value in zip(roles, rule["point"], strict=True)]
        mapped.append({"rule": rule["id"], "call": f"{node['function']}({', '.join(arguments)})"})
    return mapped


def points(memory: object, unit: dict, qualname: str) -> list[str]:
    """Map retained input points; the destination's decider supplies their meaning."""
    return list(dict.fromkeys(row["call"] for row in _mapped(validate(memory), unit, qualname)))


def _inert_definition(fn: ast.FunctionDef) -> bool:
    if fn.decorator_list or fn.type_params or not inquiry._inert_annotation(fn.returns):
        return False
    parameters = [*fn.args.posonlyargs, *fn.args.args, *fn.args.kwonlyargs]
    parameters += [p for p in (fn.args.vararg, fn.args.kwarg) if p is not None]
    if any(not inquiry._inert_annotation(p.annotation) for p in parameters):
        return False
    try:
        for default in [*fn.args.defaults, *(d for d in fn.args.kw_defaults if d is not None)]:
            _literal(ast.unparse(default))
    except _BAD_LITERAL:
        return False
    return True


def _experiment(unit: dict, qualname: str, reply: object, call: str) -> dict:
    """Render only checked declarations and the final literal call into inquiry's grammar."""
    candidate_key(reply)
    node, args, roles = _frame(unit, qualname)
    _point({"call": call}, node, args, roles)
    current = unit
    if node.get("code") is not None:
        status, current, _ = contracts.reissue(unit, qualname)
        if status != "reissued":
            raise ValueError("learning:reissue:" + status)
    status, filled = contracts.fill(current, qualname, reply)
    if status != "filled":
        raise ValueError("learning:fill:" + status)
    if filled.get("imports") or filled.get("added_imports") or filled.get("objects"):
        raise ValueError("learning:module_initialization_unsupported")
    functions = []
    names = set()
    for name in contracts.call_order(filled):
        if name != qualname and not name.startswith(qualname + "."):
            continue
        target, _, lineage = contracts._find(filled, name)
        if any(contracts._find(filled, ancestor)[1] == "class" for ancestor in lineage):
            raise ValueError("learning:class_unsupported")
        status, definition = contracts._function_def(target, name)
        if status != "ok":
            raise ValueError("learning:render:" + status)
        if definition.name in names or not _inert_definition(definition):
            raise ValueError("learning:declaration_unsupported")
        names.add(definition.name)
        # _function_def always inserts its generated contract docstring first. It is
        # metadata, not a statement from the candidate; reflection is outside inquiry.
        definition.body = definition.body[1:]
        functions.append(definition)
    loaded = {n.id for fn in functions for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    omitted = {node[kind] for name, kind, node, _ in contracts.elements(filled)
               if kind in ("class", "function") and name != qualname and not name.startswith(qualname + ".")}
    if loaded & omitted:
        raise ValueError("learning:dependency_outside_target")
    final = ast.Assign(targets=[ast.Name(id="result", ctx=ast.Store())], value=_call(call))
    source = ast.unparse(ast.fix_missing_locations(ast.Module(body=[*functions, final], type_ignores=[])))
    return observer_bindings.prepare(unit, qualname, source)


def observe(unit: dict, qualname: str, reply: object, call: str) -> dict:
    """Observe the actual fresh fill, without executing imports or module initialization."""
    try:
        representation = _experiment(unit, qualname, reply, call)
    except (*_BAD_LITERAL, KeyError, AttributeError) as exc:
        return {"status": "unresolved", "code": str(exc) if str(exc).startswith("learning:") else "learning:experiment_invalid"}
    if representation['status'] != 'prepared':
        return {'status': 'unresolved', 'code': representation['code'], 'representation': representation}
    observation = inquiry._execute(representation['rendered_source'])
    record = observation_record(observation, call)
    if isinstance(record, str):
        return {"status": "unresolved", "code": record, "observation": observation, 'representation': representation}
    if "returns" in record["observed"]:
        record["result_type"] = observation["value"]["type"]
    return {"status": "observed", "record": record, "observation": observation, 'representation': representation}


def _check_point(unit: dict, qualname: str, reply: object, call: str, rules: list[str]) -> dict:
    row = {"rules": rules, "call": call, "status": "unresolved", "record": None, "judgment": None, "check": "not_checked"}
    observed = observe(unit, qualname, reply, call)
    row.update({key: copy.deepcopy(observed[key]) for key in ('observation', 'representation') if key in observed})
    if observed["status"] != "observed":
        row["check"] = observed["code"]
        return row
    record = observed["record"]
    code, judgments = premises.decide_records(unit, qualname, [record])
    judgment = judgments.get(record["id"])
    row.update(record=record, judgment=judgment, check=code)
    if code == "checked" and _resolved(judgment):
        row["status"] = "compatible" if judgment["verdict"] == "entailed" else "contradicts"
    return row


def check(memory: object, unit: dict, qualname: str, reply: object, *, cache: object = None) -> dict:
    """Apply points with fresh execution and fresh destination judgments; never replay cache."""
    ledger = validate(memory)
    result = {"status": "no_constraints", "candidate_key": None, "applicable_rules": [], "checks": [], "residuals": []}
    try:
        result["candidate_key"] = candidate_key(reply)
    except ValueError:
        result.update(status="unresolved", residuals=[{"code": "learning:candidate_invalid"}])
        return result
    if ledger["rules"]:
        try:
            _frame(unit, qualname)
        except (*_BAD_LITERAL, KeyError) as exc:
            result.update(status="unresolved", residuals=[{"code": str(exc)}])
            return result
    applicable = _mapped(ledger, unit, qualname)
    result["applicable_rules"] = applicable
    if not applicable:
        return result
    grouped: dict[str, list[str]] = {}
    for item in applicable:
        grouped.setdefault(item["call"], []).append(item["rule"])
    checks = [_check_point(unit, qualname, reply, call, ids) for call, ids in grouped.items()]
    result["checks"] = checks
    result["residuals"] = [{"code": row["check"] if row["check"] != "checked" else row["judgment"]["verdict"] if row["judgment"] else "learning:judgment_missing"}
                           for row in checks if row["status"] == "unresolved"]
    result["status"] = ("contradicts" if any(row["status"] == "contradicts" for row in checks)
                        else "unresolved" if result["residuals"] else "compatible")
    return result


def proposal_points(unit: dict, qualname: str, reply: dict, checked: dict) -> dict | None:
    """Project a live rejected fill's compatible and contradictory point observations."""
    if checked.get("status") != "contradicts" or checked.get("candidate_key") != candidate_key(reply):
        return None
    points = []
    for row in checked["checks"]:
        record, judgment = row["record"], row["judgment"]
        if row["check"] != "checked" or not _resolved(judgment):
            continue
        call = row["call"]
        standing = "compatible" if judgment["verdict"] == "entailed" else "contradicts"
        if row["status"] != standing or record["call"] != call:
            continue
        try:
            expected = _experiment(unit, qualname, reply, call)
            if expected["status"] != "prepared" or candidate_key(expected) != candidate_key(row["representation"]):
                continue
            measured = observation_record(row["observation"], call)
            if not isinstance(measured, dict) or candidate_key(measured) != candidate_key(
                {key: record[key] for key in ("id", "call", "observed")},
            ):
                continue
        except (*_BAD_LITERAL, KeyError, AttributeError):
            continue
        result_type = (row["observation"].get("value") or {}).get("type")
        points.append({"call": call, "record_id": record["id"], "standing": standing, "observed": record["observed"],
                       **({"result_type": result_type} if result_type else {}), "judgment": judgment})
    if {point["standing"] for point in points} != {"compatible", "contradicts"}:
        return None
    return {"basis": contracts.contract_digest(unit), "target": qualname, "candidate_sha256": _digest(reply),
            "standing": "rejected_proposal", "points": points}


def recheck_proposal(
    memory: dict, source: dict, unit: dict, qualname: str, reply: dict, checked: dict,
) -> dict | None:
    """Reobserve a live rejected proposal if its exact target and bindings reproduce."""
    if checked.get("candidate_key") != candidate_key(reply):
        return None
    if contracts.contract_digest(source) == contracts.contract_digest(unit):
        return checked
    try:
        if candidate_key(_frame(source, qualname)[2]) != candidate_key(_frame(unit, qualname)[2]):
            return None
        measured = [row for row in checked["checks"] if row["check"] == "checked" and _resolved(row["judgment"])]
        if not measured:
            return None
        for row in measured:
            old = _experiment(source, qualname, reply, row["call"])
            current = _experiment(unit, qualname, reply, row["call"])
            if (candidate_key(old) != candidate_key(row["representation"])
                    or not _same_experiment(old, current)):
                return None
    except (*_BAD_LITERAL, KeyError, AttributeError):
        return None
    return check(memory, unit, qualname, reply)


def _same_experiment(old: dict, current: dict) -> bool:
    return (
        old["status"] == current["status"] == "prepared"
        and old["rendered_source"] == current["rendered_source"]
        and candidate_key(old["attestation"]["bindings"]) == candidate_key(current["attestation"]["bindings"])
    )


def display_proposal(proposal: dict) -> dict:
    """Bound the wire independently of the recorded checked proposal and comparison."""
    points = proposal["points"]
    shown = _display_points(points)
    return {**proposal, "points": shown, "omitted_points": len(points) - sum("call" in row for row in shown)}


def _display_points(points: list[dict]) -> list[dict]:
    """Reserve both channels before adding bounded summaries from the full check."""
    def size(value):
        return len(candidate_key(value).encode())

    representatives = [
        min((point for point in points if point["standing"] == standing), key=size)
        for standing in ("compatible", "contradicts")
    ]
    shown = list(representatives)
    for i in sorted(range(len(shown)), key=lambda i: size(shown[i]), reverse=True):
        if size(shown) <= 3072:
            break
        point = shown[i]
        shown[i] = {"standing": point["standing"], "record_id": point["record_id"],
                    "summary": "see_full_checked_record"}
    for standing in ("compatible", "contradicts"):
        for point in points:
            if point["standing"] != standing or any(point is selected for selected in representatives):
                continue
            if sum(item["standing"] == standing for item in shown) >= 4:
                break
            if size([*shown, point]) <= 3072:
                shown.append(point)
    return shown


def proposal_context(repair: dict, basis: str, target: str) -> dict | None:
    """Select the live projection for the exact contract making the request."""
    evidence = repair.get("proposal_points")
    if (not isinstance(evidence, dict) or repair.get("restored") or repair.get("basis") != basis
            or evidence.get("basis") != basis or evidence.get("target") != target):
        return None
    rejected = repair.get("rejected", ())
    if isinstance(rejected, (list, tuple)) and any(
        isinstance(reply, dict) and _digest(reply) == evidence.get("candidate_sha256") for reply in rejected
    ):
        return evidence
    return None


def compare_proposal(
    unit: dict, qualname: str, proposal: dict, earlier: dict, reply: dict, round_path: str,
) -> dict | None:
    """Remeasure earlier executable code on the current proposal's exact displayed points."""
    changes = []
    omitted = 0
    points = [point for standing in ("compatible", "contradicts")
              for point in [row for row in proposal["points"] if row["standing"] == standing][:4]]
    for point in points:
        call = point["call"]
        try:
            old = _experiment(earlier, qualname, reply, call)
            fresh = _experiment(unit, qualname, reply, call)
            if not _same_experiment(old, fresh):
                continue
            checked = _check_point(unit, qualname, reply, call, [])
        except (*_BAD_LITERAL, KeyError, AttributeError):
            continue
        if checked["check"] != "checked" or checked["status"] not in {"compatible", "contradicts"}:
            continue
        if checked["status"] != point["standing"]:
            result_type = (checked["observation"].get("value") or {}).get("type")
            change = {
                "call": call,
                "change": "gain" if point["standing"] == "compatible" else "loss",
                "earlier": {"standing": checked["status"], "observed": checked["record"]["observed"],
                            **({"result_type": result_type} if result_type else {}),
                            "judgment": checked["judgment"]},
            }
            if len(candidate_key([*changes, change]).encode()) <= 3072:
                changes.append(change)
            else:
                omitted += 1
    if not changes:
        return None
    return {"earlier_round": round_path, "earlier_candidate_sha256": _digest(reply),
            "earlier_source_basis": contracts.contract_digest(earlier), "changes": changes, "omitted_changes": omitted,
            "uncompared_points": len(proposal["points"]) - len(points)}
