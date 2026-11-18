"""Positive, source-located declarations for the unary Python public interface."""

import pytest

from uroboros.semantics.interface import read_interface

DECL = "Expose the pure function tint(sample: str) -> str from the importable module spectral."
ALT = "The module spectral exports tint(sample: str) -> str."


def test_independent_forms_and_exact_unicode_offsets():
    brief = f"Measure a café. {DECL}\n\n{ALT}"
    read = read_interface(brief)
    assert {k: v for k, v in read.items() if k != "provenance"} == {
        "status": "identified", "name": "tint", "parameter": "sample", "return_type": "str", "module": "spectral",
    }
    assert [p["text"] for p in read["provenance"]] == [DECL, ALT]
    assert all(brief[p["start"]:p["end"]] == p["text"] for p in read["provenance"])


def test_integer_form_and_different_function_module_names():
    read = read_interface("Export tally(item: str) -> int from module counters.")
    assert (read["name"], read["module"], read["return_type"]) == ("tally", "counters", "int")


@pytest.mark.parametrize("prose", [
    f'"{DECL}"', f'“{DECL}”', f'`{DECL}`', f'The old sheet said "Earlier. {DECL}"',
    f"For example: {DECL}", f"Examples:\n\n{DECL}", f"# Examples\n\n{DECL}",
    f"Examples of incorrect exports. {DECL}", f"If necessary, {DECL}", f"Never {DECL}",
    f"> {DECL}", f"> Quoted paragraph.\n{DECL}", f"    {DECL}", f"```text\n{DECL}\n```",
    f'"Old document.\n\n{DECL}\n\nEnd of document."', f"Here is an example.\n\n{DECL}",
    f"The following is prohibited:\n\n{DECL}", "Use tint(sample: str) -> str.",
    "Execute python -m spectral and emit str.", "", None,
])
def test_mentions_and_nonassertive_contexts_supply_no_names(prose):
    read = read_interface(prose)
    assert read["status"] == "unresolved" and "name" not in read


def test_example_heading_cannot_hide_a_subsequent_public_interface():
    obsolete = DECL.replace("tint", "obsolete")
    read = read_interface(f"Examples:\n{obsolete}\n\nPublic interface:\n{DECL}")
    assert read["name"] == "tint" and len(read["provenance"]) == 1


@pytest.mark.parametrize("altered,reason", [
    ("tint(sample: str) -> float", "unsupported_signature"),
    ("tint(sample: int) -> str", "unsupported_signature"),
    ("tint(sample) -> str", "unsupported_signature"),
    ("tint(sample: str, other: str) -> str", "unsupported_signature"),
    ("tint(sample: str) -> STR", "unsupported_signature"),
    ("tint(class: str) -> str", "unsupported_signature"),
])
def test_explicit_but_unsupported_never_returns_an_inferred_surface(altered, reason):
    text = f"Expose {altered} from module spectral."
    read = read_interface(text)
    assert (read["status"], read["reason"]) == ("unresolved", reason)
    assert read["provenance"] == [{"text": text, "start": 0, "end": len(text)}]
    assert read_interface(DECL + " " + text)["status"] == "unresolved"


def test_conflicts_and_nonflat_modules_fail_closed():
    assert read_interface(DECL + " " + ALT.replace("tint", "shade"))["status"] == "conflict"
    assert read_interface(DECL + " Do not " + DECL)["status"] == "conflict"
    assert read_interface(DECL.replace("spectral", "app.spectral"))["reason"] == "unsupported_module"


def test_inline_code_delimits_operands_only_in_a_positive_directive():
    signature = "label(word: str) -> str"
    for sig, mod in [(signature, "`labels`"), ("`" + signature + "`", "labels"), ("`" + signature + "`", "`labels`")]:
        directive = f"Expose {sig} from the importable module {mod}."
        forbidden = "Never expose spare(text: str) -> float from the importable module spares."
        brief = f"{forbidden} {directive}"
        read = read_interface(brief)
        assert read["name"] == "label" and read["module"] == "labels"
        assert [p["text"] for p in read["provenance"]] == [directive]
        assert read_interface(forbidden)["reason"] == "no_positive_declaration"
        assert read_interface(f"For example: {directive}")["status"] == "unresolved"
        assert read_interface(f'"{directive}"')["status"] == "unresolved"
