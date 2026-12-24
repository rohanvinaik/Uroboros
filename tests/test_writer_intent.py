"""Confirmed obligations survive the writer projection at function scope."""

import json

from uroboros.harness import premises, writer_intent

AUTHOR = {"kind": "person", "model": None, "call": "author"}
CONFIRMER = {"kind": "person", "model": None, "call": "confirmer"}


def _confirm(unit, name):
    status, confirmed = premises.confirm(unit, name, "teacher", CONFIRMER)
    assert status == "confirmed"
    return confirmed


def test_projects_confirmed_relations_in_declared_domain():
    relations = [
        {"id": "cover", "when": [], "holds": "17 * result >= postcards", "clause": "Fit the whole order."},
        {"id": "minimal", "when": [], "holds": "17 * (result - 1) < postcards", "clause": "Pull only the sheets needed."},
    ]
    unit = {"body": [{
        "function": "sheets",
        "domain": "postcards >= 0",
        "ast_template": {"signature": {"args": {"args": [{"arg": "postcards"}]}}},
        "premises": {"status": "proposed", "authored": AUTHOR, "inputs": {"postcards": "int"}, "relations": relations},
    }]}
    assert writer_intent.project(unit, "sheets") is None
    confirmed = _confirm(unit, "sheets")
    intent = writer_intent.project(confirmed, "sheets")
    assert intent == {
        "parameters": [{"name": "postcards", "type": "int"}],
        "domain": "postcards >= 0",
        "rules": [],
        "relations": relations,
        "restatement": confirmed["body"][0]["premises"]["confirmation"]["restatement"],
    }
    assert json.loads(json.dumps(intent)) == intent
    assert premises.outside_domain(confirmed["body"][0], {"call": "sheets(-1)"})
    assert not premises.outside_domain(confirmed["body"][0], {"call": "sheets(0)"})
    assert writer_intent.project(confirmed, "unknown") is None
    confirmed["body"][0]["domain"] = "postcards > 0"
    assert writer_intent.project(confirmed, "sheets") is None
    del confirmed["body"][0]["premises"]
    assert writer_intent.project(confirmed, "sheets") is None


def test_projects_finite_outcomes_in_signature_order():
    rules = [
        {"id": "empty", "when": [["order", "==", 0]], "then": "returns:0", "clause": "An empty order uses no sheets."},
        {"id": "refusal", "when": [["capacity", "<", 1]], "then": "raises:ValueError", "clause": "Reject nonpositive capacity."},
    ]
    unit = _confirm({"body": [{
        "function": "sheets",
        "signature": {
            "args": {"posonlyargs": [{"arg": "order"}], "kwonlyargs": [{"arg": "capacity"}], "kw_defaults": [None]},
            "returns": {"_type": "Name", "id": "int", "ctx": "Load"},
        },
        "premises": {
            "status": "proposed",
            "authored": AUTHOR,
            "inputs": {"capacity": "int", "order": "int"},
            "rules": rules,
            "results": ["returns:0", "raises:ValueError"],
        },
    }]}, "sheets")
    intent = writer_intent.project(unit, "sheets")
    assert intent is not None
    assert intent["parameters"] == [{"name": "order", "type": "int"}, {"name": "capacity", "type": "int"}]
    assert intent["return_type"] == "int"
    assert intent["rules"] == rules
    assert intent["results"] == ["returns:0", "raises:ValueError"]
    unit["body"][0]["signature"]["args"]["posonlyargs"][0]["arg"] = "number"
    assert writer_intent.project(unit, "sheets") is None
