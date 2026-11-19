"""Source-bound project declarations reach ordinary authoring over their typed frame."""

import hashlib
import json
import tarfile
from pathlib import Path

import pytest

from uroboros.harness import authoring
from uroboros.semantics.claims import claim_key
from uroboros.semantics.read import read


def _control_translation():
    archive = Path(__file__).resolve().parents[1] / "experiments/project-20261118/results/local4b-control-14/evidence.tar.gz"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == "20ffb4bfcc7b856066a31cc09d49782b0c089ea6d38b26c5366eab90052b2091"
    with tarfile.open(archive) as held:
        member = held.extractfile("campaign/project/design_00/report.json")
        assert member is not None
        return json.load(member)["translation"]


def test_recorded_multiplication_uses_the_existing_predicate_with_original_provenance():
    tr = _control_translation()
    spec = tr["spec"]
    decl = next(row for row in spec["functions"] if row["name"] == "multiply")
    assert decl["prose"] == "Return left multiplied by right."
    frame = {"inputs": decl["inputs"], "functions": [row["name"] for row in spec["functions"]]}
    reading = read(decl["prose"], frame)
    canonical = read("Return left times right.", frame)
    assert not reading.refused and not canonical.refused
    assert claim_key(reading.claims[0]) == claim_key(canonical.claims[0])
    [relation] = reading.premises["relations"]
    assert relation["holds"] == "result == left * right"
    assert relation["clause"] == "Return left multiplied by right"
    [sentence] = reading.trace["trees"]
    product = sentence["clauses"][0]["parts"][0]["operands"][0]
    assert product["label"] == "TIMES"
    begin, end = product["span"]
    assert decl["prose"][begin:end] == "left multiplied by right"
    draft = authoring.draft({**spec, "functions": [decl]}, tr["calls"][0]["identity"])
    assert draft["outcome"] == "drafted"
    [node] = draft["contract"]["body"]
    assert node["premises"]["status"] == "proposed" and node["code"] is None
    assert node["premises"]["relations"] == [relation]


@pytest.mark.parametrize(("prose", "expected"), [
    ("Return right multiplied by left.", "result == right * left"),
    ("Return two multiplied by left plus right.", "result == (2 * left) + right"),
    ("Return left multiplied by three.", "result == left * 3"),
    ("Return left multiplied.", "result == left"),
])
def test_infix_product_preserves_order_precedence_and_a_standalone_alias(prose, expected):
    result = read(prose, {"inputs": {"left": "int", "right": "int"}})
    assert not result.refused and result.premises["relations"][0]["holds"] == expected


def test_bound_names_and_nonnumeric_inputs_do_not_become_an_infix_product():
    phrase = "Return left multiplied by right."
    for frame in ({"inputs": {"left": "str", "right": "int"}},
                  {"inputs": {"left": "int", "right": "int", "multiplied": "int"}},
                  {"inputs": {"left": "int", "right": "int", "by": "int"}},
                  {"inputs": {"left": "int", "right": "int"}, "functions": ["multiplied"]},
                  {"inputs": {"left": "int", "right": "int"}, "registers": ()}):
        reading = read(phrase, frame)
        assert reading.premises is None and reading.refused
    named = read("Return multiplied multiplied by right.", {"inputs": {"multiplied": "int", "right": "int"}})
    assert named.premises is None
    called = read("Return multiplied(left) times right.", {"inputs": {"left": "int", "right": "int"}, "functions": ["multiplied"]})
    assert called.premises["relations"][0]["holds"] == "result == multiplied(left) * right"
