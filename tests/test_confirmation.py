"""The independent comparison cannot see the author's identity or an earlier verdict."""

import json

from uroboros.harness.confirmation import request


def test_framed_confirmation_uses_only_intent_and_fixed_neutral_glossary():
    original = {"path": "offset.py", "doc": "Offset an integer.", "functions": [
        {"name": "offset", "inputs": {"x": "int"}, "prose": "Return x plus 7.",
         "confirmation": "earlier-verdict", "code": "hidden-code"}],
        "authored": {"call": "secret-author"}}
    result = request(original, original, "offset", "The result is x + 7.")
    text = json.dumps(result)
    assert all(secret not in text for secret in ("earlier-verdict", "hidden-code", "secret-author"))
    assert result["sheet"]["supplied_intent"] == {"doc": "Offset an integer.", "functions": [
        {"name": "offset", "inputs": {"x": "int"}, "prose": "Return x plus 7."}]}
    assert result["sheet"]["restatement"] == "The result is x + 7."
    assert "outside D" in text
    assert "after.<input>" in text
