"""docs/EPISODE.schema.json against real episodes. jsonschema is not a dependency of this project, so the test carries a small
validator of the subset the schema uses ($ref, type, enum, const, pattern, minimum, properties, required, additionalProperties false,
items, minItems, maxItems, anyOf, oneOf); a second test shows it rejects what it should, so a pass is not vacuous."""

import copy
import json
import re
from pathlib import Path
from typing import Any

from test_episode import delivered, entries_of
import test_cli as scenario

SCHEMA = json.loads((Path(__file__).resolve().parent.parent / "docs" / "EPISODE.schema.json").read_text(encoding="utf-8"))
TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None), "number": (int, float), "integer": int}


def is_type(value: Any, name: str) -> bool:
    if isinstance(value, bool) and name in ("number", "integer"):
        return False
    return isinstance(value, TYPES[name])


def check(value: Any, schema: dict, path: str = "$") -> list[str]:
    if "$ref" in schema:
        target = SCHEMA
        for part in schema["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        return check(value, target, path)
    return [problem for rule in RULES for problem in rule(value, schema, path)]


def kind_rule(value, schema, path):
    names = schema["type"] if isinstance(schema.get("type"), list) else [schema["type"]] if "type" in schema else []
    if names and not any(is_type(value, name) for name in names):
        yield f"{path}: {value!r} is not of type {names}"


def value_rule(value, schema, path):
    if "const" in schema and (value != schema["const"] or type(value) is not type(schema["const"])):
        yield f"{path}: {value!r} is not {schema['const']!r}"
    if "enum" in schema and value not in schema["enum"]:
        yield f"{path}: {value!r} is not one of {schema['enum']}"
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        yield f"{path}: {value!r} does not match {schema['pattern']}"
    if isinstance(value, (int, float)) and not isinstance(value, bool) and "minimum" in schema and value < schema["minimum"]:
        yield f"{path}: {value} is below {schema['minimum']}"


def object_rule(value, schema, path):
    if not isinstance(value, dict):
        return
    for name in schema.get("required", ()):
        if name not in value:
            yield f"{path}: no {name}"
    properties = schema.get("properties", {})
    for name, item in value.items():
        if name in properties:
            yield from check(item, properties[name], f"{path}.{name}")
        elif schema.get("additionalProperties") is False:
            yield f"{path}: {name} is not allowed"
        elif isinstance(schema.get("additionalProperties"), dict):
            yield from check(item, schema["additionalProperties"], f"{path}.{name}")


def array_rule(value, schema, path):
    if not isinstance(value, list):
        return
    if "minItems" in schema and len(value) < schema["minItems"]:
        yield f"{path}: fewer than {schema['minItems']} items"
    if "maxItems" in schema and len(value) > schema["maxItems"]:
        yield f"{path}: more than {schema['maxItems']} items"
    for index, item in enumerate(value):
        if "items" in schema:
            yield from check(item, schema["items"], f"{path}[{index}]")


def choice_rule(value, schema, path):
    if "anyOf" in schema and not any(not check(value, option, path) for option in schema["anyOf"]):
        yield f"{path}: matches none of the alternatives"
    if "oneOf" in schema:
        matching = sum(1 for option in schema["oneOf"] if not check(value, option, path))
        if matching != 1:
            yield f"{path}: matches {matching} of the alternatives, not one"


RULES = (kind_rule, value_rule, object_rule, array_rule, choice_rule)


def episodes_to_check(tmp_path: Path) -> list[Path]:
    for name in ("delivered", "handed", "asked"):
        (tmp_path / name).mkdir()
    first = delivered(tmp_path / "delivered")
    texts = [f"def double(n: int) -> int:\n    return n * 2 + {k}\n\n{scenario.INC}" for k in (3, 4, 5, 6, 7, 8, 9)]
    handed = scenario.build(tmp_path / "handed", scenario.instruments(scenario.Script(*texts), scenario.REQUIRED))[1]
    asked = scenario.build(tmp_path / "asked", scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC),
                                                                  {**scenario.REQUIRED, **scenario.OPEN}), stdin="A\n",
                           brief=scenario.BRIEF + " The sign of inc's result is left open.")[1]
    return [first, handed, asked]


def test_every_entry_of_real_episodes_is_valid_against_the_schema(tmp_path):
    for out in episodes_to_check(tmp_path):
        entries = entries_of(out)
        assert len(entries) > 5
        for entry in entries:
            assert check(entry, SCHEMA) == [], entry["kind"]


def test_a_fault_s_outcome_is_valid_against_the_schema(tmp_path):
    def broken(*args, **kwargs):
        raise RuntimeError("the writer broke")

    tools = scenario.instruments(scenario.Script(scenario.DOUBLE), scenario.REQUIRED, write=broken)
    code, out, _ = scenario.build(tmp_path, tools)
    assert code == 3
    assert all(check(entry, SCHEMA) == [] for entry in entries_of(out))


def test_the_validator_rejects_an_entry_that_lacks_a_field_names_an_unknown_one_or_has_the_wrong_kind(tmp_path):
    entries = entries_of(delivered(tmp_path))
    call = next(entry for entry in entries if entry["kind"] == "call")
    lacking = {name: item for name, item in call.items() if name != "state_after"}
    assert check(lacking, SCHEMA)
    assert check({**call, "extra": 1}, SCHEMA)
    assert check({**call, "kind": "move"}, SCHEMA)
    assert check({**call, "state_after": "not a digest"}, SCHEMA)
    assert check({**call, "delta": {"readings": {"added": []}}}, SCHEMA)
    outcome = copy.deepcopy(entries[-1])
    outcome["outcome"] = "won"
    assert check(outcome, SCHEMA)
    header = copy.deepcopy(entries[0])
    header["model_digest"] = 7
    assert check(header, SCHEMA)


def test_the_schema_is_json_that_names_its_five_kinds():
    assert {option["$ref"].rsplit("/", 1)[1] for option in SCHEMA["oneOf"]} == {"header", "step", "call", "consequence", "outcome"}


def test_every_reference_in_real_episodes_is_a_digest_with_its_kind_and_names_an_existing_object(tmp_path):
    def references(data):
        if isinstance(data, dict):
            if "object" in data and "type" not in data:
                yield data
            else:
                for item in data.values():
                    yield from references(item)
        elif isinstance(data, list):
            for item in data:
                yield from references(item)

    found = 0
    for out in episodes_to_check(tmp_path):
        for entry in entries_of(out):
            for reference in references({name: item for name, item in entry.items() if name != "report"}):
                assert check(reference, {"$ref": "#/$defs/reference"}) == []
                assert (out / "episode" / "objects" / f"{reference['object']}.gz").is_file()
                found += 1
    assert found > 10


def test_the_header_of_a_run_from_a_file_validates_and_names_its_digest(tmp_path):
    text = scenario.DOUBLE + "\n" + scenario.INC
    (tmp_path / "seed.py").write_text(text, encoding="utf-8")
    code, out, _ = scenario.build(tmp_path, scenario.instruments(scenario.Script(scenario.DOUBLE), scenario.REQUIRED),
                                  extra=scenario.from_flag(tmp_path / "seed.py"))
    assert code == 0
    entries = entries_of(out)
    assert entries[0]["start_from"] == __import__("hashlib").sha256(text.encode("utf-8")).hexdigest()
    for entry in entries:
        assert check(entry, SCHEMA) == [], entry["kind"]
