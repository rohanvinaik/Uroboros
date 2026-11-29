"""Pure compact-source construction in an existing contract's typed holes.

Frozen stage-23q interface:
``frame(unit, qualname)`` returns ``{status: ready, holes, signature, preview,
scopes}`` or ``{status: unavailable, code}``. The preview labels holes with
display-only marker names; scopes are the ordinary writer's JSON-safe scopes.
Only all-expression templates or one top-level whole-body hole, with a fixed
signature and no choices, target objects or child functions, are supported.
Unsupported statement/body mixtures retain a named residual.

``render(unit, qualname, holes)`` parses the exact declared source strings into
their AST kinds and calls ordinary ``contract.fill``. Success is
``{status: rendered, source, reply, contract, representation, local_names}``.
For a single whole-body hole only, the existing inquiry_candidate sole-binding-
scope check and injective local-name mapping run before fill. The mapping changes
only candidate locals into available ordinary writer names; parameters, free
names and fixed scaffold stay unchanged. Expression slots are never renamed.
``local_names`` records that transformation on success and on later refusal;
the caller retains the original fragment strings as construction provenance.
``source`` is
the sole fixed function, excluding only the harness-generated metadata docstring;
the prepared observer representation retains that original source and any
attested compiler-local rendering. The unchanged execution policy must admit
``representation['rendered_source']``. Refusal has status ``refused``, a named
``code``, and null reply/contract; source and representation are retained only
when constructed, and ``local_names`` is empty before any transformation.
No source, model reply, contract or evidence is mutated.

``extract(unit, qualname, source)`` recovers expression holes from exactly one
synchronous definition by typed AST matching against the fixed template. It
returns ``{status: proposed, reply, contract, local_names: {}}`` or
``{status: unavailable, code}``. All fixed fields, annotations, parameter kinds,
defaults, bindings and scaffold statements must match; only declared expression
markers capture source. Repeated slots must agree. Ordinary fill, exact emitted
AST comparison, binding attestation and execution policy remain mandatory.
Extraction uses the original, standalone definition, never the execute observation
program. For a compact execute fact the bridge validates the envelope and observer
representation before passing that definition here. Whole-body extraction belongs to inquiry_candidate, including
its existing bounded local renaming, and is not duplicated here.

These functions parse, compose and check representation only. They execute no
candidate and decide no behavioral claim. Compilation, fresh retained-rule
checks and ordinary admission remain separate downstream obligations.
"""

from __future__ import annotations

import ast
import copy

from . import contract as contracts
from . import inquiry, observer_bindings
from .repair import candidate_key

FORMAT = "uroboros.inquiry-slots/1"
_INVALID = (KeyError, TypeError, ValueError, AttributeError, SyntaxError, RecursionError)


def _unavailable(code: str, **details: object) -> dict:
    return {"status": "unavailable", "code": "inquiry_slots:" + code, **details}


def _refused(code: str, *, source: str | None = None, representation: dict | None = None) -> dict:
    return {"status": "refused", "code": code, "source": source,
            "reply": None, "contract": None, "representation": representation, "local_names": {}}


def _shape(unit: object, qualname: object) -> dict:
    candidate_key(unit)
    if type(qualname) is not str or not qualname:
        return _unavailable("input_invalid")
    if not isinstance(unit, dict):
        return _unavailable("contract_invalid", detail="invalid:format")
    verdict = contracts.contract_verdict(unit)
    if verdict != "ok":
        return _unavailable("contract_invalid", detail=verdict)
    node, kind, _ = contracts._find(unit, qualname)
    if kind != "function":
        return _unavailable("unknown_target")
    if node.get("code") is not None:
        return _unavailable("already_filled")
    if node.get("objects"):
        return _unavailable("objects_unsupported")
    if node.get("functions"):
        return _unavailable("dependencies_unsupported")
    template = node.get("ast_template")
    if not isinstance(template, dict):
        return _unavailable("template_missing")
    holes = template.get("holes")
    if template.get("choices"):
        return _unavailable("choices_unsupported")
    if not isinstance(holes, dict) or not holes:
        return _unavailable("holes_missing")
    whole_body = (len(holes) == 1 and next(iter(holes.values())) == "body"
                  and candidate_key(template.get("code")) == candidate_key({"$slot": next(iter(holes))}))
    if not whole_body and any(kind != "expr" for kind in holes.values()):
        return _unavailable("hole_shape_unsupported")
    signature = template.get("signature")
    if contracts._signature_verdict(signature) != "ok":
        return _unavailable("signature_unfixed")
    scopes = contracts._hole_scopes(unit, qualname)
    if set(scopes) != set(holes):
        return _unavailable("scope_unavailable")
    return {"status": "ready", "node": node, "template": template, "holes": holes,
            "signature": signature, "scopes": scopes, "whole_body": whole_body}


def _strings(value: object) -> set[str]:
    if isinstance(value, dict):
        return set(value) | set().union(*(_strings(child) for child in value.values()))
    if isinstance(value, list):
        return set().union(*(_strings(child) for child in value))
    return {value} if isinstance(value, str) else set()


def _marked(template: dict) -> tuple[dict, dict[str, str]]:
    occupied = _strings(template)
    marks, encoded = {}, {}
    for hole, kind in template["holes"].items():
        index = 0
        while f"__inquiry_slot_{index}__" in occupied:
            index += 1
        marker = f"__inquiry_slot_{index}__"
        occupied.add(marker)
        marks[marker] = hole
        expression = {"_type": "Name", "id": marker, "ctx": "Load"}
        encoded[hole] = expression if kind == "expr" else [{"_type": "Expr", "value": expression}]
    code, cells = contracts._expand_template(template, {"holes": encoded})
    if code != "expanded":
        raise ValueError("inquiry_slots:template_unrepresentable")
    return cells, marks


def _source(node: dict, qualname: str) -> str:
    definition = observer_bindings._plain_definition(node, qualname)
    return ast.unparse(ast.fix_missing_locations(definition))


def frame(unit: object, qualname: object) -> dict:
    """Expose only the existing template and writer scopes, without proposing code."""
    try:
        held = _shape(unit, qualname)
        if held["status"] != "ready":
            return held
        assert isinstance(qualname, str)
        cells, marks = _marked(held["template"])
        preview = _source({**held["node"], **cells}, qualname)
        if len(preview) > inquiry.MAX_SOURCE:
            return _unavailable("source_limit")
        scopes = {hole: {key: sorted(value) if isinstance(value, (set, frozenset)) else copy.deepcopy(value)
                         for key, value in scope.items()} for hole, scope in held["scopes"].items()}
        return {"status": "ready", "holes": copy.deepcopy(held["holes"]),
                "signature": copy.deepcopy(held["signature"]), "preview": preview,
                "scopes": scopes, "markers": marks}
    except _INVALID:
        return _unavailable("input_invalid")


def _fragment(source: str, kind: str) -> object:
    if not source.strip():
        raise ValueError("inquiry_slots:fragment_empty")
    value: object
    if kind == "expr":
        value = ast.parse(source, mode="eval").body
    else:
        value = ast.parse(source, mode="exec", type_comments=True).body
    if kind == "body" and not value:
        raise ValueError("inquiry_slots:fragment_empty")
    status, encoded = contracts.json_from_ast(value)
    if status != "ok":
        raise ValueError("inquiry_slots:fragment_encoding:" + status)
    return encoded


def _whole_body(unit: dict, qualname: str, held: dict, encoded: dict) -> tuple[dict, dict]:
    """Reuse the bridge's single-scope guard and capture-free local mapping."""
    from . import inquiry_candidate

    code, framed = inquiry_candidate._frame(unit, qualname)
    if code != "ready":
        raise ValueError("inquiry_slots:" + code)
    hole = framed["hole"]
    source = _source({**held["node"], "signature": held["signature"], "code": encoded[hole]}, qualname)
    code, body = inquiry_candidate._body(source, qualname.rsplit(".", 1)[-1], framed)
    if code != "ready":
        raise ValueError("inquiry_slots:" + code)
    code, body, mapping = inquiry_candidate._rename(body, framed)
    if code != "ready":
        raise ValueError("inquiry_slots:" + code)
    code, renamed = contracts.json_from_ast(body)
    if code != "ok":
        raise ValueError("inquiry_slots:fragment_encoding:" + code)
    return {hole: renamed}, mapping


def _finish(unit: dict, qualname: str, reply: dict) -> dict:
    status, filled = contracts.fill(unit, qualname, reply)
    if status != "filled":
        return _refused("inquiry_slots:fill:" + status)
    source = _source(contracts._find(filled, qualname)[0], qualname)
    if len(source) > inquiry.MAX_SOURCE:
        return _refused("inquiry_slots:source_limit", source=source)
    representation = observer_bindings.prepare(unit, qualname, source)
    if representation["status"] != "prepared":
        return _refused("inquiry_slots:representation:" + representation["code"], source=source)
    policy = inquiry.execution_policy(representation["rendered_source"])
    if policy != "admitted":
        return _refused("inquiry_slots:execution_policy:" + policy, source=source, representation=representation)
    return {"status": "rendered", "source": source, "reply": copy.deepcopy(reply),
            "contract": filled, "representation": representation, "local_names": {}}


def render(unit: object, qualname: object, holes: object) -> dict:
    """Parse compact fragments, fill the fixed construction, and apply existing policy."""
    mapping: dict = {}
    try:
        held = _shape(unit, qualname)
        if held["status"] != "ready":
            return _refused(held["code"])
        assert isinstance(unit, dict) and isinstance(qualname, str)
        if not isinstance(holes, dict) or set(holes) != set(held["holes"]):
            return _refused("inquiry_slots:holes_mismatch")
        if any(type(source) is not str for source in holes.values()):
            return _refused("inquiry_slots:fragment_type")
        if sum(len(source) for source in holes.values()) > inquiry.MAX_SOURCE:
            return _refused("inquiry_slots:source_limit")
        encoded = {name: _fragment(source, held["holes"][name]) for name, source in holes.items()}
        if held["whole_body"]:
            encoded, mapping = _whole_body(unit, qualname, held, encoded)
        return {**_finish(unit, qualname, {"holes": encoded}), "local_names": mapping}
    except SyntaxError:
        return _refused("inquiry_slots:fragment_syntax")
    except _INVALID as error:
        code = str(error) if str(error).startswith("inquiry_slots:") else "inquiry_slots:input_invalid"
        return {**_refused(code), "local_names": mapping}


def _match(pattern: object, actual: object, marks: dict[str, str], holes: dict) -> bool:
    if isinstance(pattern, ast.Name) and pattern.id in marks:
        if not isinstance(actual, ast.expr):
            return False
        status, encoded = contracts.json_from_ast(actual)
        slot = marks[pattern.id]
        if status != "ok" or slot in holes and candidate_key(holes[slot]) != candidate_key(encoded):
            return False
        holes[slot] = encoded
        return True
    if type(pattern) is not type(actual):
        return False
    if isinstance(pattern, ast.AST) and isinstance(actual, ast.AST):
        return all(_match(getattr(pattern, name), getattr(actual, name), marks, holes) for name in pattern._fields)
    if isinstance(pattern, list) and isinstance(actual, list):
        return len(pattern) == len(actual) and all(_match(left, right, marks, holes) for left, right in zip(pattern, actual, strict=True))
    return pattern == actual


def extract(unit: object, qualname: object, source: object) -> dict:
    """Recover expression slots only; fixed AST fields and binding names stay exact."""
    try:
        held = _shape(unit, qualname)
        if held["status"] != "ready":
            return held
        assert isinstance(unit, dict) and isinstance(qualname, str)
        if held["whole_body"]:
            return _unavailable("whole_body_bridge_required")
        if type(source) is not str:
            return _unavailable("source_type")
        if len(source) > inquiry.MAX_SOURCE:
            return _unavailable("source_limit")
        tree = ast.parse(source, type_comments=True)
        if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
            return _unavailable("definition_shape")
        cells, marks = _marked(held["template"])
        # Match the compiler's emitted Python representation, including its
        # spelling of negative constants, rather than normalize submitted code.
        pattern = ast.parse(_source({**held["node"], **cells}, qualname), type_comments=True).body[0]
        holes: dict = {}
        if not _match(pattern, tree.body[0], marks, holes) or set(holes) != set(held["holes"]):
            return _unavailable("scaffold_mismatch")
        result = _finish(unit, qualname, {"holes": holes})
        if result["status"] != "rendered":
            return {"status": "unavailable", "code": result["code"]}
        emitted = ast.parse(result["source"], type_comments=True).body[0]
        if not _match(emitted, tree.body[0], {}, {}):
            return _unavailable("fill_mismatch")
        return {"status": "proposed", "reply": result["reply"], "contract": result["contract"], "local_names": {}}
    except SyntaxError:
        return _unavailable("source_syntax")
    except _INVALID:
        return _unavailable("input_invalid")
