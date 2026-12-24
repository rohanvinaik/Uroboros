import ast
import hashlib
import json

import pytest

from uroboros.harness import interface_shape, method_construction, model

SOURCE = """class ReadingRoom:
    def __init__(self):
        self.notes = {}

    def mark(self, title: str, /, *, page: int = 1) -> int:
        return 0

    def lookup(self, title: str):
        return self.notes.get(title)
"""
SIGNATURE = "def mark(self, title: str, /, *, page: int=1) -> int:"


def prepare(source=SOURCE, method="mark", cls="ReadingRoom", digest=None):
    return method_construction.prepare(
        source, cls, method, digest or hashlib.sha256(source.encode()).hexdigest()
    )


def test_fixed_header_and_bounded_body_pass_the_normal_shape_and_runtime():
    plan = prepare()
    assert plan["method"] == "mark"
    assert plan["signature"] == SIGNATURE
    assert plan["schema"]["required"] == ["body"]
    assert plan["schema"]["additionalProperties"] is False
    messages = [{"role": "user", "content": plan["instruction"]}]
    payload, _ = model.request_payload(
        "ollama", "qwen3.5:4b", messages, plan["schema"], {}, False, ""
    )
    assert payload["format"] == plan["schema"]
    for body in (
        "self.notes[title] = page\nreturn page",
        SIGNATURE + "\n    self.notes[title] = page\n    return page",
        "def page_value():\n    return page\nself.notes[title] = page_value()\nreturn page_value()",
        "```python\nself.notes[title] = page\nreturn page\n```",
    ):
        reply = json.dumps({"body": body})
        raw = method_construction.render(reply, plan)
        patched = interface_shape.apply_patch(SOURCE, SOURCE, None, raw, ["mark"])
        assert patched["methods"] == ["mark"]
        cls = ast.parse(patched["source"]).body[0]
        assert interface_shape._signature(cls.body[1]) == SIGNATURE
        namespace = {}
        exec(patched["source"], namespace)  # noqa: S102 - Constant test fixture after the normal patch checks.
        room = namespace["ReadingRoom"]()
        assert room.mark("Tides", page=7) == room.lookup("Tides") == 7
    assert method_construction.render("```json\n" + reply + "\n```", plan) == raw


@pytest.mark.parametrize(
    "body,code",
    [
        ("", "body"),
        ("# a comment", "body"),
        ("if:", "reply"),
        ("break", "body"),
        ("def lookup(self, title):\n    return title", "signature"),
        (
            "def mark(self, title: str, /, *, page: int = 2) -> int:\n    return page",
            "signature",
        ),
        ("def mark(self, title, *, page=1):\n    return page", "signature"),
        ("@staticmethod\n" + SIGNATURE + "\n    return 1", "signature"),
        ("class Other:\n    pass", "declaration"),
        ("if page:\n    import math\nreturn page", "declaration"),
        ("return __import__('math')", "body_policy"),
        (SIGNATURE + "\n    return page\n\ndef extra():\n    pass", "wrapper"),
        ("```python\nreturn page\n```\nmore", "reply"),
    ],
)
def test_body_refusals(body, code):
    result = method_construction.render(json.dumps({"body": body}), prepare())
    assert result["outcome"] == "refused"
    assert result["code"] == "construction:" + code


@pytest.mark.parametrize(
    "reply",
    [
        None,
        "",
        "[]",
        "{}",
        '{"body":42}',
        '{"body":"return page","other":0}',
        '{"body":"return 0","body":"return page"}',
    ],
)
def test_schema_holds_at_decode_boundary(reply):
    assert method_construction.render(reply, prepare())["code"] == "construction:reply"


def test_prepare_abstains_for_missing_stale_or_executable_declarations():
    assert prepare(digest="stale") is None
    assert prepare(method="absent") is None
    assert prepare(cls="AnotherRoom") is None
    assert prepare(source="class") is None
    assert prepare(source=SOURCE.replace("int = 1", "int = compute()")) is None
    assert (
        prepare(
            source=SOURCE.replace("    def mark", "    @staticmethod\n    def mark")
        )
        is None
    )


def test_preserved_declaration_does_not_bypass_the_final_shape_gate():
    raw = method_construction.render(
        json.dumps({"body": "self.lookup = title\nreturn page"}), prepare()
    )
    assert isinstance(raw, str)
    decision = interface_shape.apply_patch(SOURCE, SOURCE, None, raw, ["mark"])
    assert decision["code"] == "interface:dispatch_change"
