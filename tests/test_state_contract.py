"""Finite state obligations belong to the entire call prefix and preserve Python signs."""

import pytest

from uroboros.harness.state_contract import derive

INTERFACE = {
    "put": "def put(self, item: str, /, *, urgent: bool = False) -> None:",
    "peek": "def peek(self) -> object:",
    "clear": "def clear(self) -> None:",
}


def test_histories_preserve_exact_evidence_and_observe_post_state():
    prose = """Two examples start from an empty receiver.

| Call | Outcome |
|---|---|
| `s.peek()` | returns None |
| `s.put("A(b)|c;d")` | records the item |
| `s.peek()` | returns "A(b)|c;d"; the front |

`peek()` → None
`put("b", urgent=True)` → None
`peek()` → "b".
"""
    result = derive(prose, INTERFACE)
    assert result["outcome"] == "ready"
    first, second = result["histories"]
    after_insert = first["steps"][2]
    assert first["steps"][1]["args"] == ["A(b)|c;d"]
    assert "expect" not in first["steps"][1]
    assert first["steps"][0]["expect"] == {"return": None}
    assert after_insert["expect"] == {"return": "A(b)|c;d"}
    assert after_insert["source"]["text"] == prose.splitlines()[after_insert["source"]["line"] - 1]
    assert second["steps"][1]["kwargs"] == {"urgent": True}
    assert result["methods"]["put"]["later_observations"] == [{"history": 0, "step": 2}, {"history": 1, "step": 2}]
    assert result["methods"]["clear"]["outcomes"] == []
    assert len(result["distinguishable_histories"]) == 2
    assert result["basis"] != derive(prose + "\n", INTERFACE)["basis"]


def test_structured_exception_and_unwarranted_change():
    histories = [
        {
            "steps": [
                {"method": "put", "args": ["x"]},
                {"method": "peek", "args": [], "expect": {"raises": "LookupError"}},
            ]
        }
    ]
    contract = derive("Worked example supplied separately.", INTERFACE, histories)
    assert contract["outcome"] == "ready"
    assert contract["histories"][0]["steps"][1]["expect"] == {"raises": "LookupError"}
    assert contract["histories"][0]["steps"][0]["source"] == {"path": "histories[0].steps[0]"}
    assert contract["distinguishable_histories"] == []
    assert derive("peek() -> True\nclear() raises LookupError", INTERFACE)["histories"][0]["steps"][1]["expect"] == {
        "raises": "LookupError"
    }


def test_typed_contradiction_at_identical_prefix():
    prose = "put('x') | no specified return\npeek() -> [True]\n\nput('x') | no specified return\npeek() -> [1]"
    assert derive(prose, INTERFACE)["code"] == "state_contract:conflicting_history"
    assert (
        derive("put('x') -> None\npeek() -> 2.", INTERFACE)["histories"][0]["steps"][1]["expect"]["return"].__class__
        is float
    )


def test_argument_mapping_order_is_observable():
    signatures = {"store": "(self, **items)", "peek": "(self)"}
    result = derive('store(a=1, b=2) -> None\npeek() -> "a"\n\nstore(b=2, a=1) -> None\npeek() -> "b"', signatures)
    assert result["outcome"] == "ready"
    assert len(result["distinguishable_histories"]) == 1


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("An ordinary paragraph.", "no_evidence"),
        ("peek() -> None", "no_cross_call_observation"),
        ("Queries | Explanations\nmalformed | returns 1", "example_row"),
        ("put(item='x') -> None\npeek() -> 'x'", "arguments"),
        ("first.put('x') -> None\nsecond.peek() -> 'x'", "multiple_receivers"),
        ("put('x') -> None\nundefined() -> False", "method"),
        ("put('x') -> None\npeek() -> unbound", "syntax"),
    ],
)
def test_refused_prose_has_no_runnable_partial_histories(text, code):
    result = derive(text, INTERFACE)
    assert (result["outcome"], result["code"], result["histories"]) == ("refused", "state_contract:" + code, [])


LOCKER = {
    "put": "def put(self, key: str, value: int, now: int, ttl: int) -> None:",
    "take_oldest": "def take_oldest(self, key: str, now: int) -> int | None:",
    "snapshot": "def snapshot(self, now: int) -> dict[str, list[int]]:",
    "ping": "def ping(self, a: int, b: int = 3, *, c: int = 1) -> None:",
}
WORKED = 'put("a", 7, 0, 5) -> None\ntake_oldest("a", 1) -> 7\n'


def test_annotated_declarations_are_interface_display_not_calls():
    headings = (
        "Requirements:\n"
        "- put(key: str, value: int, now: int, ttl: int) -> None:\n"
        "  Validate that ttl is positive.\n"
        "- take_oldest(key: str, now: int) -> int | None:\n"
        "- `snapshot(now: int) -> dict[str, list[int]]:`\n"
        "- put(self, key: str, value: int, now: int, ttl: int) -> None:\n"
    )
    bare = derive(WORKED, LOCKER)
    result = derive(headings + "\n" + WORKED, LOCKER)
    assert (result["outcome"], bare["outcome"]) == ("ready", "ready")
    # The declarations add no step and fabricate no behavior.
    assert [s["method"] for s in result["histories"][0]["steps"]] == ["put", "take_oldest"]
    assert [s.get("expect") for s in result["histories"][0]["steps"]] == [{"return": None}, {"return": 7}]
    assert result["methods"] == bare["methods"] and len(result["histories"]) == 1
    assert result["histories"][0]["steps"][0]["source"]["line"] == 8
    only = derive(headings, LOCKER)
    assert (only["code"], only["histories"]) == ("state_contract:no_evidence", [])


def test_declaration_with_the_same_defaults_is_accepted():
    prose = "- ping(a: int, b: int = 3, *, c: int = 1) -> None:\n" + WORKED
    assert derive(prose, LOCKER)["outcome"] == "ready"


def test_backticked_description_form_still_declares_without_a_call():
    prose = "- `put(key, value, now, ttl)` – stores a value\n" + WORKED
    assert derive(prose, LOCKER)["outcome"] == "ready"
    assert derive("- `put(key, value, now, ttl)` – stores a value", LOCKER)["code"] == "state_contract:no_evidence"


@pytest.mark.parametrize(
    ("line", "needle"),
    [
        ("- put(key: str, value: int, now: int) -> None:", "parameters disagree"),
        ("- put(k: str, value: int, now: int, ttl: int) -> None:", "parameters disagree"),
        ("- put(key: str, value: int, now: int, ttl: int = 1) -> None:", "parameters disagree"),
        ("- put(key: str, value: int, now: int, ttl: str) -> None:", "parameters disagree"),
        ("- put(key: str, value: int, now: int, ttl: int) -> int:", "return annotation disagrees"),
        ("- take_oldest(key: str, now: int) -> int:", "return annotation disagrees"),
        ("- evict(key: str) -> None:", "not among the supplied"),
        ("- ping(a: int, b: int = 5, *, c: int = 1) -> None:", "parameters disagree"),
        ("- ping(a: int, b: int = 3, *, c: int = 2) -> None:", "parameters disagree"),
        ("- ping(a: int, b: int = None, *, c: int = 1) -> None:", "parameters disagree"),
    ],
)
def test_declaration_that_disagrees_with_the_supplied_interface_refuses_with_its_line(line, needle):
    prose = "Requirements:\n" + line + "\n" + WORKED
    result = derive(prose, LOCKER)
    assert (result["outcome"], result["code"], result["histories"]) == ("refused", "state_contract:declaration", [])
    assert result["source"] == {"line": 2, "text": line}
    assert needle in result["detail"] and "line 2" in result["detail"]
    assert derive(prose, LOCKER) == result


@pytest.mark.parametrize(
    ("prose", "code", "line"),
    [
        ('Intro.\nput("a", 7, 0, 5) -> None:\n', "syntax", 2),  # a call, not a signature
        ("Intro.\nput(a, 7, 0, 5) -> None\n", "syntax", 2),  # unbound name
        ("Intro.\nQueries | Explanations\nbogus | returns 1", "example_row", 3),
        ("Intro.\nCall | Outcome\n|---|---|\n| put(key: str) -> None: | returns None |", "syntax", 4),
        ("Intro.\n| put(key: str) -> None: | returns None |", "syntax", 2),
        ("Intro.\nfirst.put('x') -> None\nsecond.snapshot(0) -> {}", "multiple_receivers", 3),
    ],
)
def test_prose_line_refusals_keep_their_code_and_name_the_original_line(prose, code, line):
    result = derive(prose, LOCKER)
    assert (result["outcome"], result["code"]) == ("refused", "state_contract:" + code)
    assert result["source"] == {"line": line, "text": prose.splitlines()[line - 1]}
    assert f"ine {line}" in result["detail"]


def test_arrow_or_colon_alone_is_not_a_declaration():
    prose = "Note: values flow a -> b:\nput('x') -> None\npeek() -> 'x'\n"
    assert len(derive(prose, INTERFACE)["histories"][0]["steps"]) == 2
    assert derive("take(item):\nput('x') -> None\npeek() -> 'x'", INTERFACE)["outcome"] == "ready"


@pytest.mark.parametrize(
    "histories", [False, {}, [{}], [{"steps": []}], [{"steps": [{"method": "clear", "args": [], "expect": None}]}]]
)
def test_malformed_histories_refuse(histories):
    assert derive("put('x') -> None\npeek() -> 'x'", INTERFACE, histories)["outcome"] == "refused"


def test_distinct_initial_states_are_checked_without_execution():
    signatures = {"__init__": "def __init__(self, initial, /, *, step=1):", "peek": "(self)"}
    histories = [
        {
            "construct": {"args": [value], "kwargs": {"step": 2}},
            "steps": [{"method": "peek", "args": [], "expect": {"return": value}}],
        }
        for value in (False, 0)
    ]
    result = derive("", signatures, histories)
    assert result["code"] == "state_contract:ready"
    assert result["histories"][0]["construct"] == {"args": [False], "kwargs": {"step": 2}}
    assert result["methods"]["__init__"]["later_observations"] == [{"history": 0, "step": 0}, {"history": 1, "step": 0}]
    assert len(result["distinguishable_histories"]) == 1
    assert derive("peek() -> None\npeek() -> None", signatures)["code"] == "state_contract:constructor_arguments"
    assert derive("", {"peek": "(self)"}, histories)["code"] == "state_contract:constructor_undeclared"
    histories[0]["construct"] = None
    assert derive("", signatures, histories)["code"] == "state_contract:construct"


def test_inserted_action_has_a_matched_control_and_unchanged_continuation():
    sig = {"label": "(self, text)", "flip": "(self)", "rotate": "(self)", "sample": "(self)"}
    prose = """label("active") | unspecified
rotate() | unspecified
sample() -> "left"

label("active") | unspecified
flip() | unspecified
rotate() | unspecified
sample() -> "right"
"""
    result = derive(prose, sig)
    assert result["observable_effects"] == [
        {
            "method": "flip",
            "observer": "sample",
            "action": {"history": 1, "step": 1},
            "control": {"history": 0, "step": 2},
            "with_action": {"history": 1, "step": 3},
        },
    ]
    assert result["effect_search"]["standing"] == "examined"


def test_sequential_read_write_read_does_not_prove_which_action_changed_state():
    result = derive('peek() -> None\nput("a") -> None\npeek() -> "a"', INTERFACE)
    assert result["distinguishable_histories"]
    assert result["observable_effects"] == []


def test_changed_constructor_cannot_warrant_an_inserted_method_effect():
    sig = {"__init__": "(self, initial)", **INTERFACE}
    a = {"construct": {"args": ["a"]}, "steps": [{"method": "peek", "args": [], "expect": {"return": "a"}}]}
    b = {
        "construct": {"args": ["b"]},
        "steps": [{"method": "put", "args": ["c"]}, {"method": "peek", "args": [], "expect": {"return": "b"}}],
    }
    result = derive("", sig, [a, b])
    assert result["distinguishable_histories"]
    assert result["observable_effects"] == []
