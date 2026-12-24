"""Resolved inquiry calls into reusable diagnostic constraints.

``harvest(memory, unit, qualname, transcript) -> {memory, events}`` is the bridge
consumed by line.execute_line after investigate. It reads inquiry's validated
knowledge, never a model claim. Only a completed execute experiment ending in
``result = target(<literal arguments>)`` identifies a target call. Its observed
return is rejudged by learning.retain against the current confirmed premises.
The retained rule covers candidate behavior at that input, not arbitrary inputs
and not the experiment's surrounding prose. Other inquiry evidence stays in its
original transcript with a named non-transfer reason.

A raised experiment is deliberately not localized: an earlier assertion or
initializer could have raised before the final call. Facts from another inquiry
basis are not imported here, even though inquiry can reuse exact language facts.
Ledger application always re-observes the destination candidate and rejudges it.
Neither this bridge nor a persisted source observation grants an exclusion.
An attested experiment retains its original and executed text in ``representation``.
The bridge recomputes that representation under the current contract and requires
the fact's source to be exactly its rendered source. A raw private-name fact cannot
borrow a compiler label or gain an observation by being rendered after the fact.
"""

from __future__ import annotations

import ast

from . import inquiry, learning, observer_bindings
from .repair import candidate_key


def _target_call(source: str, target: str) -> str | None:
    """Identify the final literal target invocation, without interpreting its prose."""
    try:
        tree = ast.parse(source)
        last = tree.body[-1] if tree.body else None
        if not isinstance(last, ast.Assign) or len(last.targets) != 1:
            return None
        if not isinstance(last.targets[0], ast.Name) or last.targets[0].id != "result":
            return None
        call = last.value
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != target:
            return None
        if any(keyword.arg is None for keyword in call.keywords):
            return None
        for value in [*call.args, *(keyword.value for keyword in call.keywords)]:
            ast.literal_eval(value)
        return ast.unparse(call)
    except (SyntaxError, ValueError, TypeError, RecursionError):
        return None


def _representation(unit: dict, qualname: str, fact: dict) -> dict | str:
    """Verify source provenance before interpreting an actual return as a target call."""
    supplied = fact.get('representation')
    try:
        if supplied is not None:
            prepared = observer_bindings.validate(unit, qualname, supplied)
        else:
            prepared = observer_bindings.prepare(unit, qualname, fact['source'])
        if prepared['status'] != 'prepared' or prepared['rendered_source'] != fact['source']:
            return 'learning:inquiry_representation_invalid'
        return prepared
    except (KeyError, TypeError, ValueError, RecursionError):
        return 'learning:inquiry_representation_invalid'


def harvest(memory: dict, unit: dict, qualname: str, transcript: object) -> dict:
    """Retain rejudged points; preserve all unresolved experiment meanings explicitly."""
    held = learning.validate(memory)
    events: list[dict] = []
    try:
        candidate_key(transcript)
    except ValueError:
        return {"memory": held, "events": [{"status": "unresolved", "code": "learning:inquiry_invalid"}]}
    if not isinstance(transcript, dict) or not isinstance(transcript.get("runtime"), dict):
        return {"memory": held, "events": [{"status": "unresolved", "code": "learning:inquiry_invalid"}]}
    basis = transcript.get("basis")
    runtime = transcript["runtime"]
    expected_basis = inquiry._digest({"contract": unit, "function": qualname, "runtime": runtime})
    if basis != expected_basis:
        return {"memory": held, "events": [{"status": "unresolved", "code": "learning:inquiry_basis_changed"}]}
    knowledge = inquiry._knowledge(transcript, basis, runtime)
    if isinstance(knowledge, str):
        return {"memory": held, "events": [{"status": "unresolved", "code": knowledge}]}
    for fact in knowledge["facts"]:
        event = {"experiment": fact["experiment"], "status": "unresolved"}
        if fact["basis"] != basis:
            events.append({**event, "code": "learning:inquiry_basis_changed"})
            continue
        if fact["operation"] != "execute":
            events.append({**event, "code": "learning:inquiry_not_target_call"})
            continue
        if fact["observation"]["status"] != "returned":
            events.append({**event, "code": "learning:inquiry_unlocated_failure"})
            continue
        representation = _representation(unit, qualname, fact)
        if isinstance(representation, str):
            events.append({**event, 'code': representation})
            continue
        call = _target_call(fact["source"], qualname.rsplit(".", 1)[-1])
        if call is None:
            events.append({**event, "code": "learning:inquiry_not_target_call"})
            continue
        record = learning.observation_record(fact["observation"], call)
        if isinstance(record, str):
            events.append({**event, "code": record})
            continue
        retained = learning.retain(held, unit, qualname, record, origin={
            "kind": "inquiry", "experiment": fact["experiment"], "runtime": runtime,
            "source": fact["source"], "provenance": fact["provenance"],
            "assumption_refs": fact["assumption_refs"],
            'representation': representation,
        })
        held = retained["memory"]
        events.append({**event, **{key: value for key, value in retained.items() if key != "memory"}})
    return {"memory": held, "events": events}
