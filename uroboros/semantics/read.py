"""uroboros.semantics.read — the platform's entry (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator):

Reading     ``Reading(premises, domain, frame, claims, refused, non_bearing, trace)``: ``emit``'s parts, the claims, and
            ``trace`` ``{"basis": FINGERPRINT, "lexicon": root, "tokens": n, "trees": [...]}`` so a reading is
            reproducible and its hash is stable.
read(prose, frame, lexicon=None) -> Reading   tokenize → parse → claims → emit; ``lexicon`` defaults to ``seed()``. A
                                             reading is never partial: ``refused`` non-empty means ``premises`` None.
                                             ``frame`` may name the registers it reads (``"registers"``, of
                                             ``lexicon.REGISTERS``): every one built when it names none, the first
                                             register alone, exactly the brief reader, for ``()``.

A malformed frame is the caller's fault, not the prose's: ValueError, exactly where ``brief.read`` raises it (a
non-empty ``{name: type}`` of identifiers, each a premises type or ``{"enum": [...]}``), and for ``functions`` that
are not a list of identifiers. ``trace["trees"]`` holds each tree in ``predicates.canonical`` form; ``trace_hash``
is the sha256 of the trace's canonical JSON.

An explicit typed-result source marker selects the bounded formal register
when the caller uses the default registers. Its trace records the same canonical
claim predicates and exact source spans under ``typed``.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import re

from uroboros.semantics import basis, claims, emit, formal, parse, tokens
from uroboros.semantics import lexicon as lexicon_module
from uroboros.semantics.predicates import canonical


@dataclasses.dataclass(frozen=True)
class Reading:
    premises: dict | None
    domain: str | None
    frame: dict
    claims: tuple
    refused: tuple
    non_bearing: tuple
    trace: dict


_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_INPUT_TYPES = ("int", "float", "str", "bool", "list", "tuple", "dict", "any")  # contract.PREMISE_TYPES


def _check_frame(frame: object) -> None:
    """A malformed frame is the caller's fault: ValueError."""
    inputs = frame.get("inputs") if isinstance(frame, dict) else None
    if not isinstance(inputs, dict) or not inputs:
        raise ValueError("inputs: a non-empty {name: type}")
    for name, spec in inputs.items():
        enum = isinstance(spec, dict) and set(spec) == {"enum"} and isinstance(spec["enum"], list) and spec["enum"]
        if not (isinstance(name, str) and _IDENT.fullmatch(name)) or not (spec in _INPUT_TYPES or enum):
            raise ValueError(f"inputs: {name!r}: {spec!r}")
    functions = frame.get("functions", [])
    if not isinstance(functions, list) or not all(isinstance(f, str) and _IDENT.fullmatch(f) for f in functions):
        raise ValueError(f"functions: {functions!r}")
    named = frame.get("registers")
    if named is not None and (isinstance(named, str) or not all(r in lexicon_module.REGISTERS for r in named)):
        raise ValueError(f"registers: {named!r}")


def _tree(tree: object) -> object:
    """A parse tree in canonical form, an Atom's entry named by its form (the lexicon root pins the entries)."""
    if isinstance(tree, parse.Atom):
        return {"_": "Atom", "token": canonical(tree.token), "form": None if tree.entry is None else list(tree.entry.form)}
    if isinstance(tree, parse.Op):
        return {"_": "Op", "label": tree.label, "operands": [_tree(o) for o in tree.operands], "sign": tree.sign, "span": list(tree.span)}
    if isinstance(tree, parse.Clause):
        return {"_": "Clause", "kind": tree.kind, "parts": [_tree(p) for p in tree.parts], "span": list(tree.span)}
    if isinstance(tree, parse.Linked):
        return {"_": "Linked", "linker": tree.linker, "clauses": [_tree(c) for c in tree.clauses], "span": list(tree.span)}
    return {"_": "Unread", "span": list(tree.span), "why": tree.why}


def trace_hash(reading: Reading) -> str:
    """The sha256 of a reading's trace in canonical JSON."""
    return hashlib.sha256(json.dumps(reading.trace, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def read(prose: str, frame: dict, lexicon: object = None) -> Reading:
    """The prose read over ``frame`` into contract parts, or refused by span."""
    _check_frame(frame)
    lexicon = lexicon if lexicon is not None else lexicon_module.seed()
    use_typed = "registers" not in frame
    frame = {"inputs": dict(frame["inputs"]), "functions": list(frame.get("functions", [])), "registers": tuple(sorted(lexicon_module.registers(frame)))}
    typed = formal.read(prose, frame["inputs"], frame["functions"]) if use_typed else None
    if typed is not None:
        parts = emit.emit(typed, {**frame, "prose": prose})
        trace = {"basis": basis.FINGERPRINT, "lexicon": lexicon.root(), "registers": [*frame["registers"], "typed-result/1"],
                 "typed": [canonical(claim) for claim in typed]}
        return Reading(parts["premises"], parts["domain"], parts["frame"], tuple(typed), tuple(parts["refused"]), tuple(parts["non_bearing"]), trace)
    toks = tokens.tokenize(prose, frame)
    trees = parse.parse(toks, lexicon, lexicon_module.registers(frame), bound_names=frozenset((*frame["inputs"], *frame["functions"])))
    found = claims.claims(trees, frame)
    parts = emit.emit(found, {**frame, "prose": prose})
    trace = {"basis": basis.FINGERPRINT, "lexicon": lexicon.root(), "registers": list(frame["registers"]), "tokens": len(toks), "trees": [_tree(t) for t in trees]}
    return Reading(parts["premises"], parts["domain"], parts["frame"], tuple(found), tuple(parts["refused"]), tuple(parts["non_bearing"]), trace)
