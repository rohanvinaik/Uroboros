"""Seat authored semantic authority and a catalog of explicit probes.

``seat(confirmed_input, declarations, supplied_policy)`` returns a detached
``semantic_seat:ready`` record or a ``semantic_seat:*`` refusal with detail.
The relational validator owns the laws and their basis; the seat basis also
identifies the authority, declarations, ordered probes and supplied policy.
Probe validation is structural only. The observer adapters own actual call
binding, applicability, execution and judgment.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from keyword import iskeyword

from ..semantics import relational_contract
from . import state_contract


class _Refusal(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code


def _require(condition, code, detail):
    if not condition:
        raise _Refusal(code, detail)


def _object(value, required, optional=()):
    return type(value) is dict and required <= value.keys() <= required | set(optional)


def _label(value):
    return type(value) is str and bool(value.strip())


def _identifier(value):
    return type(value) is str and value.isidentifier() and not iskeyword(value)


def _callable_name(value):
    return type(value) is str and all(_identifier(part) for part in value.split("."))


def _public_name(value):
    return _callable_name(value) and all(
        not part.startswith("_") for part in value.split(".")
    )


def _json_shape(value):
    """Reject Python-only shapes and implicit JSON conversions before hashing."""
    kind = type(value)
    if kind is list:
        for item in value:
            _json_shape(item)
    elif kind is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise ValueError("JSON object keys must be strings")
            key.encode("utf-8")
            _json_shape(item)
    elif kind is str:
        value.encode("utf-8")
    elif value is not None and kind not in (int, float, bool):
        raise ValueError("Expected literal JSON values")


def _wire(value):
    _json_shape(value)
    # Keyword and literal mapping order can be visible to Python observers.
    return json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":"))


def _digest(value):
    return hashlib.sha256(_wire(value).encode("ascii")).hexdigest()


def _in_domain(value, role):
    if role["sort"] == relational_contract.OUTCOME_SORT:
        return relational_contract.is_outcome(value) and any(
            relational_contract.same_outcome(value, member) for member in role["domain"]
        )
    # Like the relational value identity, distinguish the signs of float zero.
    return any(
        type(value) is type(member)
        and (value.hex() == member.hex() if type(value) is float else value == member)
        for member in role["domain"]
    )


def _arguments(value, code, where):
    _require(
        type(value.get("args", [])) is list and type(value.get("kwargs", {})) is dict,
        code,
        f"Expected literal args and kwargs at {where}",
    )


def _receiver(execution, declarations, where, *, typed_outcome=False):
    code = "execution"
    _require(
        _object(execution, {"history", "point"}),
        code,
        f"Invalid receiver probe {where}",
    )
    history, point = execution["history"], execution["point"]
    _require(
        _object(history, {"steps"}, {"construct", "construct_source"}),
        code,
        f"Invalid history at {where}",
    )
    steps = history["steps"]
    _require(
        type(steps) is list and type(point) is int and 0 <= point < len(steps),
        code,
        f"Point must index a receiver step at {where}",
    )
    if "construct" in history:
        construct = history["construct"]
        _require(
            _object(construct, set(), {"args", "kwargs"}),
            code,
            f"Invalid constructor at {where}",
        )
        _arguments(construct, code, where)
    if "construct_source" in history:
        _require(
            type(history["construct_source"]) is dict,
            code,
            f"Invalid constructor source at {where}",
        )
    captures, events = set(), set()
    for index, step in enumerate(steps):
        location = f"{where} step {index}"
        if type(step) is dict and "source" in step:
            _require(
                type(step["source"]) is dict, code, f"Invalid source at {location}"
            )
        try:
            action = state_contract.check_handle_step(step, captures, normalized=True)
        except state_contract._Refused as error:
            raise _Refusal(code, f"{error} at {location}") from error
        if action is not None:
            _require(index != point, code, f"Expected a public call at the probe point {location}")
            continue
        _require(
            _object(step, {"method"}, {"args", "kwargs", "expect", "source", *state_contract.PUBLIC_CALL_FIELDS}),
            code,
            f"Invalid call at {location}",
        )
        method = step["method"]
        _require(
            _identifier(method)
            and not method.startswith("_")
            and method in declarations,
            code,
            f"Expected a declared public method at {location}",
        )
        _arguments(step, code, location)
        if "event" in step:
            _require(step["event"] not in events, code, f"Repeated event at {location}")
            events.add(step["event"])
        if "expect" in step:
            expect = step["expect"]
            channel = state_contract.outcome_channel(step)
            _require(
                _object(expect, {channel})
                or (index != point or typed_outcome)
                and _object(expect, {"raises"})
                and _identifier(expect["raises"]),
                code,
                f"Expected a literal outcome (return at the probe point) at {location}",
            )
            if channel == "projected" and channel in expect:
                try:
                    state_contract.check_projection_outcome(expect[channel], step["projection"])
                except state_contract._Refused as error:
                    raise _Refusal(code, f"{error} at {location}") from error


def _probe(probe, roles, declarations):
    _require(
        _object(probe, {"id", "mode", "bind", "output"}, {"execution"})
        and _label(probe["id"]),
        "probe",
        "Expected an identified probe with a mode, bindings and output",
    )
    where = probe["id"]
    mode, bind, output = probe["mode"], probe["bind"], probe["output"]
    _require(
        type(mode) is str and mode in ("intent", "receiver", "call", "project"),
        "probe",
        f"Unsupported mode at {where}",
    )
    _require(
        type(bind) is dict
        and all(
            name in roles and _in_domain(value, roles[name])
            for name, value in bind.items()
        ),
        "binding",
        f"Expected exact typed, in-domain bindings at {where}",
    )
    _require(
        type(output) is str and output in roles and output not in bind,
        "output",
        f"Expected a declared, unbound output role at {where}",
    )
    _require(
        ("execution" in probe) == (mode != "intent"),
        "execution",
        f"Only executable probes require an execution descriptor at {where}",
    )
    typed_outcome = roles[output]["sort"] == relational_contract.OUTCOME_SORT
    _require(not typed_outcome or mode in {"intent", "receiver"}, "output", "Use a native receiver outcome probe")
    if mode == "receiver":
        _receiver(probe["execution"], declarations, where, typed_outcome=typed_outcome)
        execution = probe["execution"]
        point = execution["history"]["steps"][execution["point"]]
        if "projection" in point:
            try:
                domain = roles[output]["domain"]
                if typed_outcome:
                    domain = [item["projected"] for item in domain if "projected" in item]
                for value in domain:
                    state_contract.check_projection_outcome(value, point["projection"])
            except state_contract._Refused as error:
                raise _Refusal("execution", f"{error} in the probe output domain at {where}") from error
    elif mode in ("call", "project"):
        execution = probe["execution"]
        _require(
            _object(execution, {"name", "args", "kwargs"})
            and _public_name(execution["name"])
            and execution["name"] in declarations,
            "execution",
            f"Expected a declared public callable at {where}",
        )
        _arguments(execution, "execution", where)


def _seat(confirmed_input, declarations, supplied_policy):
    _require(
        _object(confirmed_input, {"contract", "authority", "probes"}),
        "input",
        "Expected the closed authored contract input",
    )
    authority, probes = confirmed_input["authority"], confirmed_input["probes"]
    _require(
        _object(authority, {"kind", "source"})
        and type(authority["kind"]) is str
        and authority["kind"] == "authored"
        and _label(authority["source"]),
        "authority",
        "Expected attributed authored authority",
    )
    _require(
        type(declarations) is dict
        and all(
            _callable_name(name) and _label(text) for name, text in declarations.items()
        ),
        "declarations",
        "Expected a map of callable names to signature text",
    )
    _require(
        _object(supplied_policy, {"format", "sites"})
        and supplied_policy["format"] == "semantic.policy/1"
        and type(supplied_policy["sites"]) is list,
        "policy",
        "Expected a semantic.policy/1 envelope; operator applicability is checked by generate",
    )
    validated = relational_contract.validate(confirmed_input["contract"])
    if validated["code"] != "semantic_contract:ready":
        raise _Refusal("contract", f"{validated['code']}: {validated['detail']}")
    _require(
        type(probes) is list, "probe", "Expected an ordered list of explicit probes"
    )
    # Check JSON before interpreting fields or copying a caller's objects.
    basis = _digest(
        [
            "semantic.seat/1",
            validated["basis"],
            authority,
            declarations,
            probes,
            supplied_policy,
        ]
    )
    seen = set()
    for probe in probes:
        _probe(probe, validated["contract"]["roles"], declarations)
        _require(
            probe["id"] not in seen,
            "duplicate_probe",
            f"Duplicate probe ID {probe['id']!r}",
        )
        seen.add(probe["id"])
    return deepcopy(
        {
            "code": "semantic_seat:ready",
            "validated": validated,
            "basis": basis,
            "authority": authority,
            "declarations": declarations,
            "probes": probes,
            "policy": supplied_policy,
        }
    )


def seat(confirmed_input, declarations, supplied_policy):
    """Validate an authored seat without parsing or executing Python declarations."""
    try:
        return _seat(confirmed_input, declarations, supplied_policy)
    except _Refusal as error:
        return {"code": f"semantic_seat:{error.code}", "detail": str(error)}
    except (ValueError, TypeError, RecursionError, OverflowError) as error:
        return {"code": "semantic_seat:invalid", "detail": str(error)}


def _attested(seated):
    """Revalidate a seat receipt instead of trusting its stored digest."""
    if not _object(
        seated,
        {"code", "validated", "basis", "authority", "declarations", "probes", "policy"},
    ):
        return False
    validated = seated["validated"]
    if (
        seated["code"] != "semantic_seat:ready"
        or type(validated) is not dict
        or "contract" not in validated
    ):
        return False
    checked = seat(
        {
            "contract": validated["contract"],
            "authority": seated["authority"],
            "probes": seated["probes"],
        },
        seated["declarations"],
        seated["policy"],
    )
    return (
        checked.get("basis") == seated["basis"]
        and checked.get("validated") == validated
    )
