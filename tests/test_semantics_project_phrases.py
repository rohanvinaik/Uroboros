"""Source-bound project declarations reach ordinary authoring over their typed frame."""

import hashlib
import json
import tarfile
from pathlib import Path

import pytest

from uroboros.harness import authoring, contract, detective, module_layout, premises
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


def test_recorded_character_count_completes_the_original_proposed_draft_and_layout():
    tr = _control_translation()
    spec = tr["spec"]
    decl = next(row for row in spec["functions"] if row["name"] == "length")
    assert decl["prose"] == "Return the number of characters in text."
    frame = {"inputs": decl["inputs"], "functions": [row["name"] for row in spec["functions"]]}
    reading = read(decl["prose"], frame)
    canonical = read("Return the length of text.", frame)
    assert not reading.refused and not canonical.refused
    assert claim_key(reading.claims[0]) == claim_key(canonical.claims[0])
    [relation] = reading.premises["relations"]
    assert relation == {"id": "r1", "when": [], "holds": "result == len(text)", "clause": decl["prose"].removesuffix(".")}
    measure = reading.trace["trees"][0]["clauses"][0]["parts"][0]["operands"][0]
    begin, end = measure["span"]
    assert measure["label"] == "CHARACTER_COUNT" and decl["prose"][begin:end] == "the number of characters in text"
    draft = authoring.draft(spec, tr["calls"][0]["identity"])
    assert draft["outcome"] == "drafted" and not draft["residuals"]
    unit = draft["contract"]
    assert [n["function"] for n in unit["body"]] == ["charge", "charge_impl", "length", "multiply"]
    assert all(n["premises"]["status"] == "proposed" and n["code"] is None for n in unit["body"])
    assert contract.callees(unit) == {}
    edges = module_layout.check_edges(unit, tr["layout"], tr["cli"])
    assert edges == {"outcome": "ready", "code": "layout:ready", "edges": {"stamp_rate": ["stamp_rate_impl"], "stamp_rate_impl": []}}


@pytest.mark.parametrize("spec", ["int", "float", "bool", "list", "dict", "tuple", "any", {"enum": ["x", 1]}])
def test_character_count_requires_a_string(spec):
    result = read("Return the number of characters in text.", {"inputs": {"text": spec}})
    assert result.premises is None
    assert result.refused == ({"span": "the number of characters in text", "why": "constant_type"},)


@pytest.mark.parametrize("phrase", [
    "the number of bytes in text", "the number of graphemes in text", "the number of grapheme clusters in text",
    "the number of characters in missing", "the number of characters in decode(text)", "the number of characters in text or other",
])
def test_character_count_preserves_unresolved_units_names_and_compound_operands(phrase):
    r = read(f"Return {phrase}.", {"inputs": {"text": "str", "other": "str"}, "functions": ["decode"]})
    assert r.premises is None and r.refused


def test_character_count_honors_the_register_declared_words_and_intrinsic_shadowing():
    prose = "Return the number of characters in text."
    inputs = {"text": "str"}
    for name in ("characters", "number", "len"):
        for frame in ({"inputs": {**inputs, name: "str"}}, {"inputs": inputs, "functions": [name]}):
            result = read(prose, frame)
            assert result.premises is None and result.refused
            if name == "len":
                assert result.refused == ({"span": "the number of characters in text", "why": "reference_mismatch"},)
    assert read(prose, {"inputs": inputs, "registers": ("arithmetic",)}).premises is None
    for name in ("text", "_line"):
        frame = {"inputs": {name: {"enum": ["", "é", "😀"]}}, "registers": ("arithmetic", "transforms")}
        enum = read(prose.replace("text", name), frame)
        canonical = read(f"Return the length of {name}.", frame)
        assert enum.premises["relations"][0]["holds"] == f"result == len({name})"
        assert claim_key(enum.claims[0]) == claim_key(canonical.claims[0])
    called = read("Return characters(text).", {"inputs": inputs, "functions": ["characters"]})
    assert called.premises["relations"][0]["holds"] == "result == characters(text)"


def test_character_count_cannot_invent_a_dependency_on_a_declared_len():
    tr = _control_translation()
    spec = tr["spec"]
    author = tr["calls"][0]["identity"]
    measure = next(row for row in spec["functions"] if row["name"] == "length")
    helper = {"name": "len", "inputs": {"x": "str"}, "returns": "int", "prose": "If x is 'a', return 1. Otherwise return 0."}
    r = authoring.draft({**spec, "functions": [measure, helper]}, author)
    assert r["contract"] is None and [f["code"] for f in r["residuals"]] == ["semantics:reference_mismatch"]
    explicit = authoring.draft({**spec, "functions": [{**measure, "prose": "Return len(text)."}, helper]}, author)
    assert explicit["outcome"] == "drafted" and contract.callees(explicit["contract"]) == {"length": ["len"]}


def test_confirmed_character_count_decides_empty_non_ascii_and_compound_sequences():
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Independent reference check requires Detective containment")
    tr = _control_translation()
    spec = tr["spec"]
    decl = next(row for row in spec["functions"] if row["name"] == "length")
    draft = authoring.draft({**spec, "functions": [decl]}, tr["calls"][0]["identity"])
    reviewer = {"kind": "person", "model": None, "call": "test-character-count"}
    status, confirmed = premises.confirm(draft["contract"], "length", "Characters are Python string code points.", reviewer)
    assert status == "confirmed"
    reference = premises.reference(confirmed, "length")
    assert reference is not None
    # Values distinguish UTF-8 bytes, Unicode code points, and grapheme clusters without sharing the predicate.
    samples = [("", 0), (" ", 1), ("é", 1), ("e\u0301", 2), ("🧑‍🚀", 3)]
    assert [reference(s) for s, _ in samples] == [n for _, n in samples]
    probes = [(s, n, "right") for s, n in samples] + [("é", 2, "wrong"), ("e\u0301", 1, "wrong"), ("🧑‍🚀", 1, "wrong")]
    records = [{"id": str(i), "call": f"length({s!r})", "observed": {"returns": str(n)}} for i, (s, n, _) in enumerate(probes)]
    status, verdicts = premises.decide_records(confirmed, "length", records)
    assert status == "checked"
    for i, (_, _, expectation) in enumerate(probes):
        verdict = verdicts[str(i)]["verdict"]
        assert verdict == "entailed" if expectation == "right" else verdict.startswith("contradicts:relation:")
