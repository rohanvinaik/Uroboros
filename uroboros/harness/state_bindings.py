"""Compile source-linked state references without running candidate code.

compile_bindings(prose, signatures, specification) accepts the
uroboros.state-bindings/1 wire and returns literal receiver histories, case
provenance and a bounded whole-history cover receipt, or a named refusal.
A rival changes one syntactic reference in one expected return, not the
arguments, environment, other expected outcomes, or any candidate program.
An expected projected value is grounded by the same rules. The named step
supplies the public event and the relation declares its observable endpoints.
"""

from __future__ import annotations

import math
import operator
from copy import deepcopy
from dataclasses import dataclass, field

from . import state_contract
from .interface_observer import _same
from .receiver_specification import _cover, _wire

FORMAT = "uroboros.state-bindings/1"
POLICY = "substitute_state_reference"
_MAX_HISTORIES = 64  # expanded histories across all templates
_MAX_STEPS = 256  # per template
_MAX_EXPANDED_STEPS = 2048
_MAX_VARIANTS = 256
_MAX_TERM_DEPTH = 32
_MAX_TERM_NODES = 4096
_MAX_SOURCE_LINES = 64
_MAX_WIRE_NODES = 32768
_MAX_WIRE_TEXT = 2_000_000
_MAX_GROUND_NODES = 1_000_000
_COVER_BUDGET = 20_000
_INTEGER_OPS = {
    "add": (operator.add, int),
    "sub": (operator.sub, int),
    "lt": (operator.lt, bool),
}


class _Refused(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = f"state_bindings:{code}"


def _require(condition, code, detail):
    if not condition:
        raise _Refused(code, detail)


def _digest(value):
    return state_contract._digest(_wire(value))


@dataclass
class _WireBudget:
    code: str
    nodes: int = _MAX_WIRE_NODES
    text: int = _MAX_WIRE_TEXT

    def _text(self, value):
        self.text -= len(value)
        _require(
            len(value) <= 8192 and self.text >= 0,
            self.code,
            "JSON text exceeds the wire bound",
        )

    def visit(self, value, depth=0):
        self.nodes -= 1
        _require(
            self.nodes >= 0 and depth <= 80,
            self.code,
            "JSON size or nesting exceeds the wire bound",
        )
        kind = type(value)
        if kind is dict:
            for key, item in value.items():
                _require(type(key) is str, "value", "JSON object keys must be strings")
                self._text(key)
                self.visit(item, depth + 1)
        elif kind is list:
            for item in value:
                self.visit(item, depth + 1)
        elif kind is str:
            self._text(value)
        elif kind is int:
            _require(
                value.bit_length() <= 4096,
                self.code,
                "JSON integer exceeds the wire bound",
            )
        else:
            _require(
                value is None or kind is bool or kind is float and math.isfinite(value),
                "value",
                "Expected a finite JSON value",
            )


def _object(value, required, optional, code, location):
    _require(
        type(value) is dict and required <= value.keys() <= required | optional,
        code,
        f"Invalid {code} object at {location}",
    )


def _label(value):
    return type(value) is str and bool(value.strip())


def _identifier(value):
    return type(value) is str and value.isidentifier()


def _lines(lines, line_count, location):
    _require(
        type(lines) is list
        and 0 < len(lines) <= _MAX_SOURCE_LINES
        and all(type(line) is int and 1 <= line <= line_count for line in lines),
        "source_lines",
        f"Expected source line numbers in 1..{line_count} at {location}",
    )
    return lines


def _arguments(raw, location):
    args, kwargs = raw.get("args", []), raw.get("kwargs", {})
    _require(
        type(args) is list and type(kwargs) is dict,
        "arguments",
        f"Invalid args or kwargs at {location}",
    )
    return args, kwargs


@dataclass
class _Sites:
    history: str
    step: str
    variants: list
    substitutions: list = field(default_factory=list)
    references: dict = field(default_factory=dict)

    def mark(self, node, path, rival):
        _require(
            len(self.variants) < _MAX_VARIANTS,
            "variant_budget",
            "Too many reference substitutions",
        )
        primary = node["ref"]
        identity = _digest([POLICY, self.history, self.step, path, primary, rival])
        variant = {
            "id": identity,
            "history": self.history,
            "step": self.step,
            "from": primary,
            "to": rival,
        }
        self.variants.append(variant)
        self.substitutions.append((path, variant))


@dataclass
class _Terms:
    names: set
    scope: set
    sites: _Sites

    def parse(self, node, *, allow_alternatives=False):
        return self._parse(node, allow_alternatives, (), [_MAX_TERM_NODES])

    def _check_ref(self, name):
        _require(
            _identifier(name) and name in self.scope,
            "scope",
            f"Binding {name!r} is not in scope at {self.sites.history}/{self.sites.step}",
        )

    def _parse(self, node, allow_alternatives, path, remaining):
        remaining[0] -= 1
        _require(
            remaining[0] >= 0 and len(path) <= _MAX_TERM_DEPTH,
            "term_budget",
            "Term exceeds size or depth bound",
        )
        _require(type(node) is dict, "term", "Expected a closed term object")
        if node.keys() == {"literal"}:
            return node
        if node.keys() == {"case"}:
            name = node["case"]
            _require(
                _identifier(name) and name in self.names,
                "scope",
                f"Case variable {name!r} is not supplied on every case",
            )
            return node
        if node.keys() in ({"ref"}, {"ref", "alternatives"}):
            self._check_ref(node["ref"])
            self.sites.references[node["ref"]] = None
            result = {"ref": node["ref"]}
            if "alternatives" in node:
                _require(
                    allow_alternatives,
                    "alternative_site",
                    "Alternatives are only supported in expected returns",
                )
                rivals = node["alternatives"]
                _require(
                    type(rivals) is list
                    and rivals
                    and all(_identifier(rival) for rival in rivals)
                    and len(rivals) == len(set(rivals)),
                    "alternatives",
                    "Expected a nonempty list of distinct alternative binding IDs",
                )
                result["alternatives"] = rivals
                for rival in rivals:
                    self._check_ref(rival)
                    _require(
                        rival != node["ref"],
                        "inapplicable_alternative",
                        "A substitution must change the binding reference",
                    )
                    self.sites.mark(result, path, rival)
            return result
        if node.keys() == {"op", "args"}:
            op, args = node["op"], node["args"]
            _require(
                type(op) is str and (op == "if" or op in _INTEGER_OPS),
                "unsupported_operation",
                f"Unsupported operation {op!r}",
            )
            arity = 3 if op == "if" else 2
            _require(
                type(args) is list and len(args) == arity,
                "term_arity",
                f"{op} needs {arity} operands",
            )
            return {
                "op": op,
                "args": [
                    self._parse(arg, allow_alternatives, (*path, i), remaining)
                    for i, arg in enumerate(args)
                ],
            }
        raise _Refused("term", "Unrecognized closed term shape")


def _bindings(raw, phase, terms, line_count):
    for binding in raw:
        if binding["phase"] != phase:
            continue
        name = binding["id"]
        _require(
            name not in terms.scope,
            "duplicate_binding",
            f"Repeated binding ID {name!r}",
        )
        out = {
            "id": name,
            "subject": binding["subject"],
            "phase": phase,
            "value": terms.parse(binding["value"]),
            "source_lines": _lines(binding["source_lines"], line_count, name),
        }
        terms.scope.add(name)
        yield out


@dataclass
class _Step:
    wire: dict
    before: list
    after: list
    sites: _Sites


def _step(raw, history, scope, names, signatures, line_count, variants, captures):
    _object(
        raw,
        {"id", "method", "source_lines"},
        {"args", "kwargs", "bindings", "expect", "capture", "projection"},
        "step",
        history,
    )
    label, method = raw["id"], raw["method"]
    _require(_label(label), "step", f"Invalid step label in {history}")
    _require(
        _identifier(method) and not method.startswith("_") and method in signatures,
        "method",
        f"Undeclared public method {method!r} at {history}/{label}",
    )
    lines = _lines(raw["source_lines"], line_count, f"{history}/{label}")
    sites = _Sites(history, label, variants)
    terms = _Terms(names, scope, sites)
    bindings = raw.get("bindings", [])
    _require(
        type(bindings) is list,
        "binding",
        f"Expected a bindings list at {history}/{label}",
    )
    for binding in bindings:
        _object(
            binding,
            {"id", "subject", "phase", "value", "source_lines"},
            set(),
            "binding",
            f"{history}/{label}",
        )
        _require(
            _identifier(binding["id"]) and _label(binding["subject"]),
            "binding",
            "Expected a binding ID and subject",
        )
        _require(
            binding["phase"] in ("before", "after"),
            "binding",
            "Binding phase must be before or after",
        )
    before = list(_bindings(bindings, "before", terms, line_count))
    args, kwargs = _arguments(raw, f"{history}/{label}")
    wire = {
        "id": label,
        "method": method,
        "args": [terms.parse(arg) for arg in args],
        "kwargs": {key: terms.parse(value) for key, value in kwargs.items()},
        "source_lines": lines,
    }
    try:
        projection = state_contract.check_projection(raw, captures)
        state_contract.check_handle_step(raw, captures)
    except state_contract._Refused as error:
        raise _Refused("projection", str(error)) from error
    if "capture" in raw:
        wire["capture"] = raw["capture"]
    if projection is not None:
        wire["projection"] = projection
    if "expect" in raw:
        expected = raw["expect"]
        channel = state_contract.outcome_channel(wire)
        _require(
            type(expected) is dict and expected.keys() in ({channel}, {"raises"}),
            "expectation",
            f"Invalid expectation at {history}/{label}",
        )
        if channel in expected:
            wire["expect"] = {
                channel: terms.parse(expected[channel], allow_alternatives=True)
            }
        else:
            _require(
                _identifier(expected["raises"]),
                "expectation",
                "Expected a named exception",
            )
            wire["expect"] = expected
    after = list(_bindings(bindings, "after", terms, line_count))
    if "bindings" in raw:
        normalized = {binding["id"]: binding for binding in (*before, *after)}
        wire["bindings"] = [normalized[binding["id"]] for binding in bindings]
    return _Step(wire, before, after, sites)


def _history(raw, signatures, line_count, variants):
    _object(raw, {"id", "cases", "steps"}, {"construct"}, "history", "histories")
    label, cases, steps = raw["id"], raw["cases"], raw["steps"]
    _require(_label(label), "history", "Expected a history label")
    _require(
        type(cases) is list and cases, "case", f"Expected nonempty cases at {label}"
    )
    _require(
        type(steps) is list and 0 < len(steps) <= _MAX_STEPS,
        "step_budget",
        f"Expected 1..{_MAX_STEPS} steps at {label}",
    )
    _require(
        all(
            type(case) is dict and all(_identifier(key) for key in case)
            for case in cases
        ),
        "case",
        f"Expected maps from variable identifiers at {label}",
    )
    names = set.intersection(*(set(case) for case in cases))
    scope, captures = set(), set()
    plan = [
        _step(step, label, scope, names, signatures, line_count, variants, captures)
        for step in steps
    ]
    _require(
        len({step.wire["id"] for step in plan}) == len(plan),
        "duplicate_step",
        f"Repeated step label at {label}",
    )
    wire = {"id": label, "cases": cases, "steps": [step.wire for step in plan]}
    if "construct" in raw:
        constructor = raw["construct"]
        _object(constructor, set(), {"args", "kwargs"}, "construct", label)
        args, kwargs = _arguments(constructor, f"{label}/construct")
        wire["construct"] = {"args": args, "kwargs": kwargs}
    return wire, plan


@dataclass
class _Ground:
    case: dict
    location: str
    remaining: list
    bindings: dict = field(default_factory=dict)

    def _visit(self):
        self.remaining[0] -= 1
        _require(
            self.remaining[0] >= 0,
            "ground_budget",
            "Grounding exceeds the interpretation bound",
        )

    def _types(self, term):
        """Check the whole closed term, even branches not evaluated at runtime."""
        self._visit()
        if "literal" in term:
            return {type(term["literal"])}
        if "case" in term:
            return {type(self.case[term["case"]])}
        if "ref" in term:
            kind = type(self.bindings[term["ref"]])
            for rival in term.get("alternatives", ()):
                _require(
                    type(self.bindings[rival]) is kind,
                    "alternative_type",
                    f"{rival!r} and {term['ref']!r} must have the same exact type at {self.location}",
                )
            return {kind}
        op = term["op"]
        types = [self._types(arg) for arg in term["args"]]
        if op == "if":
            _require(
                types[0] == {bool},
                "operand_type",
                f"if requires a Boolean condition at {self.location}",
            )
            return types[1] | types[2]
        _require(
            all(kind == {int} for kind in types),
            "operand_type",
            f"{op} requires exact integer operands at {self.location}",
        )
        return {_INTEGER_OPS[op][1]}

    def value(self, term, cache=None, path=None, rival=None):
        """Evaluate lazily; reuse untouched subterms of this return and case."""
        key = id(term)
        if path is None and cache is not None and key in cache:
            return cache[key]
        self._visit()
        if "literal" in term:
            result = term["literal"]
        elif "case" in term:
            result = self.case[term["case"]]
        elif "ref" in term:
            result = self.bindings[rival if path == () else term["ref"]]
        else:
            op, args = term["op"], term["args"]

            def operand(index):
                subpath = path[1:] if path and path[0] == index else None
                return self.value(args[index], cache, subpath, rival)

            left = operand(0)
            result = (
                operand(1 if left else 2)
                if op == "if"
                else _INTEGER_OPS[op][0](left, operand(1))
            )
        if path is None and cache is not None:
            cache[key] = result
        return result

    def checked(self, term, cache=None):
        self._types(term)
        return self.value(term, cache)

    def bind(self, bindings):
        for binding in bindings:
            self.bindings[binding["id"]] = self.checked(binding["value"])


def _instantiate(history, plan, index, case_index, budget):
    literal, steps, separates = {"steps": []}, [], []
    if "construct" in history:
        literal["construct"] = history["construct"]
    ground = _Ground(history["cases"][case_index], "", budget)
    for position, step in enumerate(plan):
        wire = step.wire
        ground.location = f"{history['id']}/{wire['id']}, case {case_index}"
        ground.bind(step.before)
        call = {
            "method": wire["method"],
            "args": [ground.checked(arg) for arg in wire["args"]],
            "kwargs": {
                key: ground.checked(value) for key, value in wire["kwargs"].items()
            },
        }
        call.update({key: wire[key] for key in ("capture", "projection") if key in wire})
        if "projection" in call or "capture" in call:
            call["event"] = wire["id"]
        if "expect" in wire:
            expected = wire["expect"]
            channel = state_contract.outcome_channel(call)
            if channel in expected:
                term = expected[channel]
                cache = {} if step.sites.substitutions else None
                target = ground.checked(term, cache)
                if channel == "projected":
                    try:
                        state_contract.check_projection_outcome(target, call["projection"])
                    except state_contract._Refused as error:
                        raise _Refused("projection", str(error)) from error
                call["expect"] = {channel: target}
                for path, variant in step.sites.substitutions:
                    rival = ground.value(term, cache, path, variant["to"])
                    if rival is not target and not _same(rival, target):
                        separates.append(variant["id"])
            else:
                call["expect"] = expected
        ground.bind(step.after)
        literal["steps"].append(call)
        steps.append(
            {
                "step": position,
                "id": wire["id"],
                "method": wire["method"],
                "source_lines": wire["source_lines"],
                "references": list(step.sites.references),
            }
        )
    return literal, {
        "history": index,
        "id": _digest([FORMAT, history["id"], case_index]),
        "case": case_index,
        "steps": steps,
        "separates": separates,
    }


def _compile(prose, signatures, specification):
    _require(
        type(prose) is str and type(signatures) is dict and signatures,
        "inputs",
        "Expected prose and declared signatures",
    )
    _require(
        len(prose) <= _MAX_WIRE_TEXT, "input_budget", "Prose exceeds the source bound"
    )
    budget = _WireBudget("input_budget")
    budget.visit(signatures)
    _require(
        all(
            _identifier(name) and _label(header) for name, header in signatures.items()
        ),
        "signature",
        "Expected named method signature text",
    )
    budget.visit(specification)
    specification = deepcopy(specification)
    _object(specification, {"format", "histories"}, set(), "specification", "root")
    _require(
        specification["format"] == FORMAT, "format", "Unsupported state bindings format"
    )
    raw = specification["histories"]
    _require(
        type(raw) is list and 0 < len(raw) <= _MAX_HISTORIES,
        "history_budget",
        "Expected a bounded nonempty histories list",
    )
    variants, plans = [], []
    line_count = len(prose.splitlines())
    case_count = step_count = 0
    for entry in raw:
        history, plan = _history(entry, signatures, line_count, variants)
        case_count += len(history["cases"])
        step_count += len(history["cases"]) * len(plan)
        _require(
            case_count <= _MAX_HISTORIES,
            "case_budget",
            "Too many instantiated histories",
        )
        _require(
            step_count <= _MAX_EXPANDED_STEPS,
            "step_budget",
            "Too many instantiated calls",
        )
        plans.append((history, plan))
    _require(
        len({history["id"] for history, _ in plans}) == len(plans),
        "duplicate_history",
        "Repeated history label",
    )
    contract = {"format": FORMAT, "histories": [history for history, _ in plans]}
    basis = _digest([POLICY, prose, dict(sorted(signatures.items())), contract])
    histories, witnesses = [], []
    expansion = _WireBudget("expansion_budget")
    remaining = [_MAX_GROUND_NODES]
    for history, plan in plans:
        for case_index in range(len(history["cases"])):
            literal, witness = _instantiate(
                history, plan, len(histories), case_index, remaining
            )
            expansion.visit(literal)
            histories.append(literal)
            witnesses.append(witness)
    # Delegate call binding, literal evidence consistency, and prose-example
    # agreement to the receiver compiler. Its origin-enriched histories are not
    # part of this wire; the controller appends the plain inputs as usual.
    receiver = state_contract.derive(prose, signatures, histories)
    if receiver["outcome"] != "ready":
        raise _Refused(
            receiver["code"].removeprefix("state_contract:"), receiver["detail"]
        )
    return {
        "outcome": "ready",
        "code": "state_bindings:ready",
        "basis": basis,
        "contract": contract,
        "histories": histories,
        "witnesses": witnesses,
        "policy": _policy(witnesses, variants),
    }


def _policy(witnesses, variants):
    rows = {witness["history"]: set(witness["separates"]) for witness in witnesses}
    separated = set().union(*rows.values())
    cover = _cover(rows, separated, rows, _COVER_BUDGET)
    return {
        "operator": POLICY,
        "variants": [
            {
                **variant,
                "standing": "separated"
                if variant["id"] in separated
                else "same_on_declared_cases",
            }
            for variant in variants
        ],
        "selected_histories": sorted(cover["chosen_histories"]),
        "standing": cover["standing"],
        "size": cover["sigma"],
    }


def compile_bindings(prose, signatures, specification):
    """Return a deterministic ready or refused receipt for a finite proposal."""
    try:
        return _compile(prose, signatures, specification)
    except _Refused as error:
        return {"outcome": "refused", "code": error.code, "detail": str(error)}
