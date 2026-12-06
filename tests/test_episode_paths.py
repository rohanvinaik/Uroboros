"""Real episodes through the paths of a run: isolate, remeasure, a repeated request, a Detective standing with survivors, a
residual question, an answered question. Each is checked whole (check_episode): its entries are in order, each State object decodes and
re-encodes to its own digest, each call's delta replays from the State before it, each step's recorded eligibility and decision are what
the controller derives from the State the step recorded, and every entry is valid against the schema."""

import dataclasses
import functools
import io
import json
from collections import Counter
from pathlib import Path
from typing import Any

import test_cli as scenario
from test_episode import entries_of, isolating_run, object_bytes, steps_of
from test_episode_schema import SCHEMA, check
from uroboros import detective_adapter, episode, next_move, observer, run, writer


def encoded_state(out: Path, digest: str) -> Any:
    return episode.load_state(out / "episode", digest)


def raw(out: Path, value: Any) -> Any:
    """A ref's own encoding, not decoded: the inline value, or the JSON a json reference names."""
    if isinstance(value, dict) and set(value) == {"object", "kind"}:
        return json.loads(object_bytes(out, value["object"]))
    return value


def replay(out: Path, before: Any, changed: dict) -> Any:
    """The encoded State after, from the encoded State before and a delta. A tuple field is compared as a multiset (a delta of added
    and removed items does not keep order); any other field by its two encodings."""
    after = {"type": before["type"], "fields": dict(before["fields"])}
    for name, change in changed.items():
        if "before" in change:
            assert raw(out, change["before"]) == before["fields"][name], name
            after["fields"][name] = raw(out, change["after"])
        elif "added" in change:
            items = [episode.dumps(item) for item in before["fields"][name]["items"]]
            for item in change["removed"]:
                items.remove(episode.dumps(raw(out, item)))
            items.extend(episode.dumps(raw(out, item)) for item in change["added"])
            after["fields"][name] = {"type": "tuple", "items": [json.loads(item) for item in items]}
        else:
            after["fields"][name] = before["fields"][name]
    return after


def same_state(left: Any, right: Any) -> bool:
    """Equal as encodings, tuple fields as multisets of items."""
    for name in left["fields"]:
        one, two = left["fields"][name], right["fields"][name]
        if one == two:
            continue
        if not (isinstance(one, dict) and isinstance(two, dict) and one.get("type") == two.get("type") == "tuple"):
            return False
        if Counter(episode.dumps(item) for item in one["items"]) != Counter(episode.dumps(item) for item in two["items"]):
            return False
    return True


def canonical(state: Any) -> Any:
    """A State encoding with each tuple field's items sorted, so replayed and recorded encodings compare."""
    fields = {name: ({"type": "tuple", "items": sorted(episode.dumps(item) for item in value["items"])}
                     if isinstance(value, dict) and value.get("type") == "tuple" else value)
              for name, value in state["fields"].items()}
    return {"type": state["type"], "fields": fields}


def check_episode(out: Path) -> dict:
    entries = entries_of(out)
    assert [entry["seq"] for entry in entries] == list(range(len(entries)))
    assert entries[0]["kind"] == "header" and entries[-1]["kind"] == "outcome"
    for entry in entries:
        assert check(entry, SCHEMA) == [], (entry["kind"], check(entry, SCHEMA))
    grouped = steps_of(entries)
    for earlier, later in zip(grouped, grouped[1:]):
        assert earlier[-1]["state_after"] == later[0]["state"]
    replayed = 0
    for group in grouped:
        step, *calls, consequence = group
        assert consequence["kind"] == "consequence"
        state = encoded_state(out, step["state"])
        decoded = episode.decode(state)
        assert episode.state_digest(episode.encode(decoded)) == step["state"]
        assert [e["rule"] for e in step["eligibility"]] == [e.rule for e in next_move.eligibility(decoded)]
        assert step["eligibility"] == [{"rule": e.rule, "eligible": e.eligible, "reason": e.reason} for e in next_move.eligibility(decoded)]
        assert step["decision"] == episode.encode(next_move.next_move(decoded))
        previous = state
        for call in calls:
            now = encoded_state(out, call["state_after"])
            assert canonical(replay(out, previous, call["delta"])) == canonical(now), (step["step"], call["call"], call["instrument"])
            previous, replayed = now, replayed + 1
        final = encoded_state(out, consequence["state_after"])
        assert canonical(replay(out, state, consequence["delta"])) == canonical(final)
    return {"steps": len(grouped), "replayed": replayed, "entries": entries}


def build_with(tmp_path: Path, tools: run.Instruments, **arguments):
    tmp_path.mkdir(parents=True, exist_ok=True)
    return scenario.build(tmp_path, tools, **arguments)


def test_a_plain_delivered_run_replays_whole(tmp_path):
    code, out, _ = build_with(tmp_path, scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED))
    assert code == 0
    found = check_episode(out)
    assert found["steps"] == 3 and found["replayed"] == 18


def test_a_repair_that_is_rejected_and_repaired_again_replays_whole(tmp_path):
    first = "def double(n: int) -> int:\n    return n * 2 + 1\n"
    second = "def double(n: int) -> int:\n    return n * 2 + 2\n"
    scripted = scenario.Script(first + "\n" + scenario.INC, second, scenario.DOUBLE)
    code, out, _ = build_with(tmp_path, scenario.instruments(scripted, scenario.REQUIRED))
    assert code == 0 and check_episode(out)["steps"] == 5


def test_an_unavailable_observer_and_writer_remeasured_replay_whole(tmp_path):
    script = scenario.Script(scenario.DOUBLE + "\n" + scenario.INC)
    down = {"writer": 1, "observer": 1}

    def chat(messages, **kwargs):
        if down["writer"]:
            down["writer"] -= 1
            return dataclasses.replace(scenario.REPLY, code="unavailable", done_reason=None, error="HTTP 500")
        return script.chat(messages, **kwargs)

    def flaky(source, module, tests, brief, *, timeout):
        found = observer.observe(source, module, tests, brief, timeout=timeout)
        if down["observer"]:
            down["observer"] -= 1
            return tuple(dataclasses.replace(o, code=observer.UNAVAILABLE, events=()) for o in found)
        return found

    tools = scenario.instruments(script, scenario.REQUIRED, write=functools.partial(writer.write, chat=chat), observe=flaky)
    code, out, _ = build_with(tmp_path, tools)
    assert code == 0
    found = check_episode(out)
    kinds = [step["decision"]["fields"]["kind"] for step, *_ in steps_of(found["entries"])]
    assert kinds == ["read", "construct", "remeasure", "remeasure", "deliver"]
    remeasured = [e for e in found["entries"] if e["kind"] == "call" and e["instrument"] == "writer"]
    assert len(remeasured) == 2


def test_a_repeated_request_that_is_not_sent_replays_whole(tmp_path):
    from test_episode import repeated_run

    tmp_path.mkdir(exist_ok=True)
    code, out, _ = repeated_run(tmp_path)
    assert code == 1
    found = check_episode(out)
    assert any(e["kind"] == "consequence" and e["unsent_request"] for e in found["entries"])


def test_an_isolate_replays_whole_with_each_experiment_a_call(tmp_path):
    r, current, move = isolating_run(tmp_path)
    assert run._EXECUTORS[move.kind](r, current, move) is None
    entries = [json.loads(line) for line in (tmp_path / "episode" / "episode.jsonl").read_text().splitlines()]
    calls = [e for e in entries if e["kind"] == "call"]
    previous = encoded_state(tmp_path, entries[1]["state"])
    for call in calls:
        now = encoded_state(tmp_path, call["state_after"])
        assert canonical(replay(tmp_path, previous, call["delta"])) == canonical(now)
        previous = now
    assert len(calls) >= 2


def test_an_answered_question_replays_whole(tmp_path):
    entries = {**scenario.REQUIRED, **scenario.OPEN}
    tools = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), entries)
    code, out, _ = build_with(tmp_path, tools, stdin="A\n", brief=scenario.BRIEF + " The sign of inc's result is left open.")
    assert code == 0 and check_episode(out)["steps"] >= 4


def test_a_detective_standing_with_survivors_round_trips_and_replays_whole(tmp_path):
    def standing(source, module, test_source, functions, *, deadline):
        survivors = (detective_adapter.Survivor("m1", "BOUNDARY", "", (3,), "4", "5"),
                     detective_adapter.Survivor("m2", "BOUNDARY", "", None, None, None),
                     detective_adapter.Survivor("m3", "BOUNDARY", "", (3, 4), "4", "5"))
        return tuple(detective_adapter.Standing(path, 1 if path[-1] == "inc" else 0, "gap_or_refusal", (),
                                                survivors if path[-1] == "inc" else (), "") for path in functions)

    tools = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED, standing=standing,
                                 grounded=detective_adapter.grounded)
    tmp_path.mkdir(exist_ok=True)
    (tmp_path / "brief.txt").write_text(scenario.BRIEF, encoding="utf-8")
    (tmp_path / "decls.py").write_text(scenario.DECLARATIONS, encoding="utf-8")
    from uroboros import cli

    code = cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module",
                     "calc", "--out", str(tmp_path / "out"), "--ceiling", "1000", "--authority", "operator", "--detective-deadline",
                     "7", "--test-timeout", "5"], stdin=io.StringIO(), stdout=io.StringIO(), instruments=tools)
    out = tmp_path / "out"
    found = check_episode(out)
    assert code in (0, 1)
    seen: set[str] = set()

    def walk(data):
        if isinstance(data, dict):
            seen.add(data.get("type", ""))
            for item in data.values():
                walk(item)
        elif isinstance(data, list):
            for item in data:
                walk(item)

    for step, *_ in steps_of(found["entries"]):
        walk(encoded_state(out, step["state"]))
    assert {"uroboros.detective_adapter.Standing", "uroboros.detective_adapter.Survivor", "uroboros.detective_adapter.Fate"} <= seen
    assert "opaque" not in seen


def test_a_residual_question_asked_of_the_person_round_trips_and_replays_whole(tmp_path):
    code, out, _ = scenario.residual_run(tmp_path, "8", "9", "A\n")
    assert code == 0
    found = check_episode(out)
    seen: set[str] = set()
    for step, *_ in steps_of(found["entries"]):
        text = episode.dumps(encoded_state(out, step["state"]))
        seen |= {tag for tag in ("uroboros.detective_adapter.Residual", "opaque") if f'"{tag}"' in text}
    assert seen == {"uroboros.detective_adapter.Residual"}
    people = [e for e in found["entries"] if e["kind"] == "call" and e["instrument"] == "person"]
    assert len(people) == 1 and people[0]["outputs"] == {"letter": "A"}
    assert {"answer_log", "answered"} <= set(people[0]["delta"])
