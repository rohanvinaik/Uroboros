"""The episode record's encoder and decoder (uroboros/episode.py): every value reachable from state.State becomes JSON data with a
"type" tag on each object, and decodes to an equal value. The States are real ones, read by the controller in end-to-end runs
(tests/test_cli.py's fakes and real checker, planner, controller, compiler, observer and admission)."""

import dataclasses
import io
import json
import math
from collections import Counter
from typing import Any

import pytest

from uroboros import episode, evaluate, next_move, run, separators
from uroboros.state import State

import test_cli as scenario


def states_read_in(monkeypatch, tmp_path, tools, **build_arguments) -> list[State]:
    """Every State the controller read in one end-to-end run."""
    seen: list[State] = []
    original = next_move.next_move

    def watching(current):
        seen.append(current)
        return original(current)

    monkeypatch.setattr(run.next_move, "next_move", watching)
    tmp_path.mkdir(parents=True, exist_ok=True)
    scenario.build(tmp_path, tools, **build_arguments)
    return seen


def all_states(monkeypatch, tmp_path) -> list[State]:
    scripted = scenario.Script(scenario.DOUBLE + "\n" + scenario.INC)
    found = states_read_in(monkeypatch, tmp_path / "plain", scenario.instruments(scripted, scenario.REQUIRED))
    entries = {**scenario.REQUIRED, **scenario.OPEN}
    asked = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), entries)
    found += states_read_in(monkeypatch, tmp_path / "asked", asked, stdin="A\n",
                            brief=scenario.BRIEF + " The sign of inc's result is left open.")
    smelling = scenario.instruments(
        scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED,
        votes=scenario.smelling_until("# linted", scenario.smell("lint surface", "lint_fix")),
        lint_fix=lambda source, module: source + "\n# linted\n",
        lint_fixable=lambda source, module: frozenset({("calc", "double")}))
    found += states_read_in(monkeypatch, tmp_path / "smelling", smelling)
    wrong = scenario.instruments(scenario.Script("def double(n: int) -> int:\n    return n * 3\n\n" + scenario.INC,
                                                 scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED)
    found += states_read_in(monkeypatch, tmp_path / "wrong", wrong)
    first = "def double(n: int) -> int:\n    return n * 2 + 1\n"
    second = "def double(n: int) -> int:\n    return n * 2 + 2\n"
    rejected = scenario.instruments(scenario.Script(first + "\n" + scenario.INC, second, scenario.DOUBLE), scenario.REQUIRED)
    found += states_read_in(monkeypatch, tmp_path / "rejected", rejected)
    return found


def test_a_real_state_encodes_to_json_with_a_type_tag_and_decodes_to_an_equal_state(monkeypatch, tmp_path):
    states = all_states(monkeypatch, tmp_path)
    assert len(states) >= 12
    for current in states:
        data = episode.encode(current)
        assert data["type"] == "uroboros.state.State"
        text = episode.dumps(data)
        assert json.loads(text) == data
        again = episode.decode(json.loads(text))
        assert again == current
        assert episode.encode(again) == data


def test_every_field_of_every_real_state_round_trips_by_itself(monkeypatch, tmp_path):
    for current in all_states(monkeypatch, tmp_path):
        data = episode.encode(current)
        for name in State.__dataclass_fields__:
            field = episode.decode(data["fields"][name])
            assert field == getattr(current, name), name


def test_the_real_states_hold_the_rich_parts_the_record_must_keep(monkeypatch, tmp_path):
    states = all_states(monkeypatch, tmp_path)
    final = states[-1]
    kinds = set()

    def walk(data):
        if isinstance(data, dict):
            if "type" in data:
                kinds.add(data["type"])
            for item in data.values():
                walk(item)
        elif isinstance(data, list):
            for item in data:
                walk(item)

    for current in states:
        walk(episode.encode(current))
    assert {"uroboros.state.Candidate", "uroboros.obligations.Obligation", "uroboros.transition.Transition",
            "uroboros.terms.Op", "uroboros.separators.Probe", "uroboros.separators.Plan", "uroboros.questions.Question",
            "uroboros.form_plan.FormPlan", "uroboros.admission.Admission", "tuple", "frozenset"} <= kinds
    assert "opaque" not in kinds
    assert final.incumbent is not None


def test_none_is_null_and_never_an_empty_value():
    data = episode.encode(None)
    assert data is None
    assert episode.encode(()) == {"type": "tuple", "items": []}
    assert episode.encode("") == ""
    assert episode.decode(None) is None


@pytest.mark.parametrize("value", [
    0, 1, -7, 2 ** 80, True, False, "", "text", "snow ☃ and a lone \ud800", 1.5, -0.0, 0.0, 1e300,
    (), (1, "a", None), [1, [2, (3,)]], frozenset(), frozenset({1, "b", (2, 3)}), {1, 2}, {}, {"a": 1},
    {(1, 2): "pair", 3: [4]}, b"\x00\xffbytes", complex(1, -2),
])
def test_plain_values_round_trip_exactly_in_type_and_value(value):
    data = episode.encode(value)
    again = episode.decode(json.loads(episode.dumps(data)))
    assert type(again) is type(value) and again == value
    if isinstance(value, float):
        assert math.copysign(1.0, again) == math.copysign(1.0, value)


def test_a_bool_is_not_an_int_and_a_float_is_not_an_int_after_decoding():
    assert episode.decode(json.loads(episode.dumps(episode.encode([True, 1, 1.0])))) == [True, 1, 1.0]
    again = episode.decode(json.loads(episode.dumps(episode.encode([True, 1, 1.0]))))
    assert [type(item) for item in again] == [bool, int, float]


def test_non_finite_floats_are_tagged_and_the_text_holds_no_bare_nan():
    for value in (math.inf, -math.inf):
        data = episode.encode(value)
        assert data["type"] == "float"
        assert episode.decode(json.loads(episode.dumps(data))) == value
    nan = episode.decode(json.loads(episode.dumps(episode.encode(math.nan))))
    assert math.isnan(nan)
    assert "NaN" not in episode.dumps(episode.encode([math.nan, math.inf]))


def test_sets_encode_in_one_order_whatever_their_iteration_order():
    left = episode.dumps(episode.encode(frozenset({"b", "a", "c"})))
    right = episode.dumps(episode.encode(frozenset({"c", "a", "b"})))
    assert left == right


def test_a_singleton_and_a_named_tuple_round_trip():
    assert episode.decode(json.loads(episode.dumps(episode.encode(evaluate.UNLISTED)))) is evaluate.UNLISTED
    answer = separators.Answer("holds", (("n", 1),))
    again = episode.decode(json.loads(episode.dumps(episode.encode(answer))))
    assert type(again) is separators.Answer and again == answer


def test_a_value_the_encoder_has_no_form_for_is_tagged_opaque_with_its_class_and_repr_never_dropped():
    class Odd:
        def __repr__(self):
            return "<odd>"

    data = episode.encode([Odd()])
    assert data[0]["type"] == "opaque"
    assert data[0]["repr"] == "<odd>" and data[0]["class"].endswith("Odd")
    again = episode.decode(data)
    assert isinstance(again[0], episode.Opaque) and again[0].repr == "<odd>"


def test_a_type_tag_outside_the_package_is_refused_by_the_decoder():
    with pytest.raises(ValueError):
        episode.decode({"type": "os.system", "fields": {}})
    with pytest.raises(ValueError):
        episode.decode({"type": "uroboros.state.NoSuchClass", "fields": {}})


def test_the_digest_is_the_sha256_of_the_canonical_text_and_equal_values_share_it():
    first = episode.digest_of(episode.encode((1, "a")))
    assert first == episode.digest_of(episode.encode((1, "a")))
    assert first != episode.digest_of(episode.encode([1, "a"]))
    assert len(first) == 64


# The episode on disk, written by a real run (cli.main with the fakes of tests/test_cli.py).

import hashlib
from pathlib import Path

from uroboros import cli


def entries_of(out: Path) -> list[dict]:
    lines = (out / "episode" / "episode.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def object_bytes(out: Path, digest: str) -> bytes:
    data = episode.get(out / "episode", digest)
    assert hashlib.sha256(data).hexdigest() == digest
    return data


def resolved(out: Path, data) -> Any:
    """An inline value, or the JSON an {"object": digest} reference names."""
    if isinstance(data, dict) and set(data) == {"object", "kind"}:
        raw = object_bytes(out, data["object"])
        return raw.decode("utf-8") if data["kind"] == "text" else json.loads(raw)
    return data


def state_at(out: Path, digest: str) -> State:
    return episode.decode(episode.load_state(out / "episode", digest))


def references(data) -> list[str]:
    """Every object digest an entry names: a {"object": digest} reference, and the plain digest fields."""
    found: list[str] = []
    if isinstance(data, dict):
        if set(data) == {"object", "kind"}:
            found.append(data["object"])
        for key, item in data.items():
            if key in ("state", "state_after", "brief", "declarations") and isinstance(item, str):
                found.append(item)
            else:
                found.extend(references(item))
    elif isinstance(data, list):
        for item in data:
            found.extend(references(item))
    return found


def steps_of(entries: list[dict]) -> list[list[dict]]:
    """The entries of each step, from its "step" entry to its "consequence" entry."""
    grouped: list[list[dict]] = []
    for entry in entries:
        if entry["kind"] == "step":
            grouped.append([entry])
        elif entry["kind"] in ("call", "consequence"):
            grouped[-1].append(entry)
    return grouped


def delivered(tmp_path):
    scripted = scenario.Script(scenario.DOUBLE + "\n" + scenario.INC)
    code, out, _ = scenario.build(tmp_path, scenario.instruments(scripted, scenario.REQUIRED))
    assert code == 0
    return out


def test_a_run_writes_an_episode_beside_the_record_with_the_header_first_and_the_outcome_last(tmp_path):
    out = delivered(tmp_path)
    assert (out / "record" / "run.jsonl").stat().st_size > 0
    entries = entries_of(out)
    assert [entry["seq"] for entry in entries] == list(range(len(entries)))
    assert entries[0]["kind"] == "header" and entries[-1]["kind"] == "outcome"
    assert [entry["kind"] for entry in entries].count("header") == 1 == [entry["kind"] for entry in entries].count("outcome")
    assert {entry["kind"] for entry in entries} == {"header", "step", "call", "consequence", "outcome"}


def test_the_header_names_what_the_run_was_given_and_leaves_what_it_could_not_read_null(tmp_path):
    out = delivered(tmp_path)
    head = entries_of(out)[0]
    assert head["format"] == "uroboros-episode/1" and head["module"] == "calc" and head["authority"] == "operator"
    assert object_bytes(out, head["brief"]).decode() == scenario.BRIEF
    assert object_bytes(out, head["declarations"]).decode() == scenario.DECLARATIONS
    assert head["ceiling"] == {"value": 1000, "source": "flag"}
    assert head["timeouts"] == {"model": 5.0, "test": 5.0, "detective": 120.0} and head["detective"] is False
    assert head["model"] == "qwen3.5:4b" and head["temperature"] == 0.0
    assert all(head[name] is None for name in episode.unavailable())
    assert head["started"].endswith("+00:00")


def test_the_environment_a_run_is_given_is_what_the_header_records(tmp_path):
    scripted = scenario.Script(scenario.DOUBLE + "\n" + scenario.INC)
    found = {"model_digest": "abc", "repos": {"uroboros": {"rev": "u1", "dirty": False}, "detective": None, "wesker": None},
             "ruff": "ruff 0.17.5", "python": "3.14.7", "pytest": "9.1.1", "hypothesis": None}
    (tmp_path / "brief.txt").write_text(scenario.BRIEF, encoding="utf-8")
    (tmp_path / "decls.py").write_text(scenario.DECLARATIONS, encoding="utf-8")
    code = cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module",
                     "calc", "--out", str(tmp_path / "out"), "--ceiling", "1000", "--authority", "person", "--no-detective"],
                    stdin=io.StringIO(), stdout=io.StringIO(), instruments=scenario.instruments(scripted, scenario.REQUIRED),
                    environment=lambda: found)
    head = entries_of(tmp_path / "out")[0]
    assert code == 0 and head["authority"] == "person"
    assert {key: head[key] for key in found} == found


def test_every_step_holds_the_state_read_the_decision_the_eligibility_the_calls_and_the_consequence(monkeypatch, tmp_path):
    seen: list[State] = []
    original = next_move.next_move
    monkeypatch.setattr(run.next_move, "next_move", lambda current: (seen.append(current), original(current))[1])
    out = delivered(tmp_path)
    entries = entries_of(out)
    grouped = steps_of(entries)
    assert [group[0]["step"] for group in grouped] == list(range(1, len(grouped) + 1)) and len(grouped) == len(seen)
    chosen = [json.loads(line)["payload"]["kind"] for line in (out / "record" / "run.jsonl").read_text().splitlines()
              if json.loads(line)["kind"] == "move"]
    for group, read in zip(grouped, seen):
        first, last = group[0], group[-1]
        assert first["kind"] == "step" and last["kind"] == "consequence" and last["step"] == first["step"]
        assert state_at(out, first["state"]) == read
        assert first["decision"] == episode.encode(original(read))
        assert [rule["rule"] for rule in first["eligibility"]] == list(next_move.eligibility(read)[i].rule for i in range(14))
        assert all(set(rule) == {"rule", "eligible", "reason"} for rule in first["eligibility"])
        assert [call["call"] for call in group[1:-1]] == list(range(1, len(group) - 1))
    assert [group[0]["decision"]["fields"]["kind"] for group in grouped] == chosen == ["read", "construct", "deliver"]


def test_each_consequence_state_is_the_state_the_next_step_reads(tmp_path):
    out = delivered(tmp_path)
    grouped = steps_of(entries_of(out))
    for earlier, later in zip(grouped, grouped[1:]):
        assert earlier[-1]["state_after"] == later[0]["state"]


def test_every_call_holds_its_instrument_inputs_outputs_the_state_after_it_and_the_delta(tmp_path):
    out = delivered(tmp_path)
    calls = [entry for entry in entries_of(out) if entry["kind"] == "call"]
    names = [call["instrument"] for call in calls]
    assert names == ["gse_code", "clauses", "reader", "gse", "reviewer", "gse_code", "clauses", "reader", "gse", "reviewer",
                     "confirmer", "confirmer", "writer", "compiler", "observer", "votes", "lint", "admission"]
    state_fields = set(State.__dataclass_fields__)
    for call in calls:
        assert isinstance(call["inputs"], dict) and isinstance(call["outputs"], dict)
        state_at(out, call["state_after"])
        assert set(call["delta"]) <= state_fields
    by_name = {call["instrument"]: call for call in calls}
    assert "readings" in by_name["reader"]["delta"] and "writer_reply" in by_name["writer"]["delta"]
    assert "incumbent" in by_name["observer"]["delta"]
    assert by_name["admission"]["delta"] == {} and by_name["compiler"]["delta"] == {}
    assert by_name["writer"]["inputs"]["slots"] == ["calc.double", "calc.inc"]
    assert resolved(out, by_name["writer"]["outputs"]["result"])["type"] == "uroboros.writer.WriterReply"


def test_a_delta_names_the_items_added_and_removed_of_a_tuple_field_and_the_two_values_of_any_other(tmp_path):
    out = delivered(tmp_path)
    calls = {call["instrument"]: call for call in entries_of(out) if call["kind"] == "call"}
    added = calls["gse_code"]["delta"]["readings"]
    assert len(added["added"]) == 1 and added["removed"] == []
    changed = calls["writer"]["delta"]["writer_reply"]
    assert changed["before"] is None and changed["after"] is not None
    assert "removed" not in changed


def test_the_consequence_holds_the_transition_the_counter_that_moved_and_the_delta_of_the_step(tmp_path):
    first = "def double(n: int) -> int:\n    return n * 2 + 1\n"
    second = "def double(n: int) -> int:\n    return n * 2 + 2\n"
    scripted = scenario.Script(first + "\n" + scenario.INC, second, scenario.DOUBLE)
    code, out, _ = scenario.build(tmp_path, scenario.instruments(scripted, scenario.REQUIRED))
    assert code == 0
    consequences = [entry for entry in entries_of(out) if entry["kind"] == "consequence"]
    assert len(consequences) == 5
    settled = [c for c in consequences if c["transition"] is not None]
    rejected = [c for c in settled if c["transition"]["accepted"] is False]
    assert rejected and rejected[0]["transition"]["step"] == "same_rung"
    assert set(rejected[0]["transition"]) == {"rung_before", "rung_after", "step", "gained", "lost", "protected", "changes",
                                              "reasons", "accepted"}
    counted = [c["counters"] for c in consequences if c["counters"]]
    assert counted and all(set(item) == {"counter", "before", "after", "progress"} for items in counted for item in items)
    assert {item["counter"] for items in counted for item in items} == {"construction"}
    assert any(item["progress"] is False for items in counted for item in items)
    assert consequences[-1]["transition"] is None and consequences[-1]["counters"] is None
    assert "candidate" in rejected[0]["delta"] and "transition" in rejected[0]["delta"]


def test_every_object_an_entry_names_exists_and_holds_the_bytes_its_name_is_the_digest_of(tmp_path):
    out = delivered(tmp_path)
    named = {digest for entry in entries_of(out) for digest in references(entry)}
    assert named
    assert all(path.name.endswith(".gz") for path in (out / "episode" / "objects").iterdir())
    stored = {path.name.removesuffix(".gz") for path in (out / "episode" / "objects").iterdir()}
    assert named <= stored
    for digest in stored:
        object_bytes(out, digest)


def test_a_question_asked_of_the_person_is_a_call_with_the_letter_and_the_authority(tmp_path):
    entries = {**scenario.REQUIRED, **scenario.OPEN}
    tools = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), entries)
    code, out, _ = scenario.build(tmp_path, tools, stdin="A\n", brief=scenario.BRIEF + " The sign of inc's result is left open.")
    assert code == 0
    people = [e for e in entries_of(out) if e["kind"] == "call" and e["instrument"] == "person"]
    assert len(people) == 1
    assert people[0]["outputs"] == {"letter": "A"} and people[0]["inputs"]["authority"] == "operator"
    assert "Which do you want" in people[0]["inputs"]["question"] and "answer_log" in people[0]["delta"]


def test_detective_s_standing_and_its_grounded_probes_are_calls_with_their_results_in_the_state(tmp_path):
    from uroboros import detective_adapter

    def standing(source, module, test_source, functions, *, deadline):
        return tuple(detective_adapter.Standing(path, 0, "converged", (), (), "") for path in functions)

    tools = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED, standing=standing)
    (tmp_path / "brief.txt").write_text(scenario.BRIEF, encoding="utf-8")
    (tmp_path / "decls.py").write_text(scenario.DECLARATIONS, encoding="utf-8")
    code = cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module",
                     "calc", "--out", str(tmp_path / "out"), "--ceiling", "1000", "--authority", "operator", "--test-timeout", "5"],
                    stdin=io.StringIO(), stdout=io.StringIO(), instruments=tools)
    assert code == 0
    names = [e["instrument"] for e in entries_of(tmp_path / "out") if e["kind"] == "call"]
    assert names.index("standing") < names.index("grounded") and names.index("votes") < names.index("standing")
    stood = next(e for e in entries_of(tmp_path / "out") if e["kind"] == "call" and e["instrument"] == "standing")
    assert "incumbent" in stood["delta"] and stood["inputs"]["deadline"] == 120.0


def test_a_form_move_s_lint_fix_and_the_observation_of_what_it_made_are_calls(tmp_path):
    tools = scenario.instruments(
        scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED,
        lint_fix=lambda source, module: source + "\n# linted\n",
        votes=scenario.smelling_until("# linted", scenario.smell("lint surface", "lint_fix")),
        lint_fixable=lambda source, module: frozenset({("calc", "double")}))
    code, out, _ = scenario.build(tmp_path, tools)
    assert code == 0
    grouped = steps_of(entries_of(out))
    form = next(group for group in grouped if group[0]["decision"]["fields"]["kind"] == "form_move")
    names = [e["instrument"] for e in form[1:-1]]
    assert names[:2] == ["lint_fix", "observer"] and form[1]["delta"] == {}
    assert form[1]["outputs"]["source"].endswith("# linted\n")


def test_the_outcome_holds_the_report_as_report_json_has_it_and_the_files_that_exist(tmp_path):
    out = delivered(tmp_path)
    outcome = entries_of(out)[-1]
    assert outcome["outcome"] == "delivered" and outcome["reason"] is None
    assert outcome["report"] == json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert outcome["files"] == [str(out / "calc.py"), str(out / "report.txt"), str(out / "report.json")]


def test_a_hand_back_is_an_outcome_with_its_reason_and_the_handed_back_file(tmp_path):
    texts = [f"def double(n: int) -> int:\n    return n * 2 + {k}\n\n{scenario.INC}" for k in (3, 4, 5, 6, 7, 8, 9)]
    code, out, _ = scenario.build(tmp_path, scenario.instruments(scenario.Script(*texts), scenario.REQUIRED))
    assert code == 1
    outcome = entries_of(out)[-1]
    assert outcome["outcome"] == "handed_back" and outcome["reason"] and outcome["report"]["outcome"] == "handed_back"
    assert str(out / "calc.handed_back.py") in outcome["files"] and str(out / "calc.py") not in outcome["files"]


def test_a_fault_still_writes_its_outcome_with_the_last_line_of_the_traceback_and_no_report(tmp_path):
    def broken(*args, **kwargs):
        raise RuntimeError("the writer broke")

    tools = scenario.instruments(scenario.Script(scenario.DOUBLE), scenario.REQUIRED, write=broken)
    code, out, _ = scenario.build(tmp_path, tools)
    assert code == 3
    entries = entries_of(out)
    outcome = entries[-1]
    assert outcome["kind"] == "outcome" and outcome["outcome"] == "fault"
    assert outcome["reason"] == "RuntimeError: the writer broke" and outcome["report"] is None
    assert outcome["files"] is None
    assert entries[-2]["kind"] in ("call", "step")  # the open step has no consequence: it faulted


def test_an_episode_is_never_written_over(tmp_path):
    first = episode.open_episode(tmp_path / "e")
    episode.put_text(first, "x")
    (tmp_path / "e" / "episode.jsonl").write_text("{}\n")
    with pytest.raises(FileExistsError):
        episode.open_episode(tmp_path / "e")


def test_putting_an_object_twice_is_a_no_op_and_a_call_outside_a_step_is_refused(tmp_path):
    kept = episode.open_episode(tmp_path / "e")
    first = episode.put_text(kept, "same bytes")
    path = tmp_path / "e" / "objects" / f"{first}.gz"
    stamp = path.stat().st_mtime_ns
    assert episode.put_text(kept, "same bytes") == first and path.stat().st_mtime_ns == stamp
    assert first == hashlib.sha256(b"same bytes").hexdigest()
    with pytest.raises(RuntimeError):
        episode.call(kept, "writer", {}, {}, None)  # type: ignore[arg-type]


def test_a_short_text_stands_for_itself_and_a_long_one_or_a_large_value_is_a_reference(tmp_path):
    kept = episode.open_episode(tmp_path / "e")
    assert episode.ref(kept, "short") == "short" and episode.ref(kept, None) is None
    long = "x" * 500
    pointer = episode.ref(kept, long)
    assert set(pointer) == {"object", "kind"} and pointer["kind"] == "text"
    assert episode.get(kept.directory, pointer["object"]).decode() == long
    big = episode.ref(kept, tuple(range(300)))
    assert set(big) == {"object", "kind"} and big["kind"] == "json" and episode.decode(json.loads(episode.get(kept.directory, big["object"]))) == tuple(range(300))
    assert episode.ref(kept, (1, 2)) == {"type": "tuple", "items": [1, 2]}


def test_the_messages_of_a_reply_are_the_ones_in_its_request_payload_and_none_when_it_has_none():
    class Reply:
        request = {"messages": [{"role": "user", "content": "hi"}]}

    class Bare:
        request = {}

    assert run._messages(Reply()) == [{"role": "user", "content": "hi"}] and run._messages(Bare()) is None


def test_no_top_level_field_of_any_entry_is_an_empty_string_or_list_standing_for_absence(tmp_path):
    from test_episode_schema import episodes_to_check

    for out in episodes_to_check(tmp_path):
        for entry in entries_of(out):
            for name, item in entry.items():
                assert item != "" and item != [], (entry["kind"], name)


def test_a_model_call_records_the_temperature_and_messages_of_its_actual_request_payload(tmp_path):
    import dataclasses as dc

    payload = {"model": "m", "messages": [{"role": "user", "content": "hello"}], "options": {"temperature": 0.0, "num_predict": 5}}
    real_shaped = dc.replace(scenario.REPLY, request=payload)

    def propose(brief, span, *, num_predict, timeout, previous=()):
        found = tuple(scenario.Entry(span.id, sign, scope, None, "expr", body, None)
                      for sign, scope, body in scenario.REQUIRED.get(span.text, ()))
        return scenario.ReaderResult("reader", "proposed", found, real_shaped)

    tools = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED, propose=propose)
    code, out, _ = scenario.build(tmp_path, tools)
    assert code == 0
    reader = next(e for e in entries_of(out) if e["kind"] == "call" and e["instrument"] == "reader")
    assert reader["inputs"]["temperature"] == 0.0
    assert episode.decode(resolved(out, reader["inputs"]["messages"])) == [{"role": "user", "content": "hello"}]
    assert run._temperature(scenario.REPLY) is None


def isolating_run(tmp_path):
    """A run mid-way: an incumbent with double right and inc wrong, a candidate with double wrong and inc right, an open step."""
    r, _edit = scenario.after_an_edit_that_gained_and_lost(tmp_path, scenario.instruments(scenario.Script(scenario.DOUBLE),
                                                                                         scenario.REQUIRED))
    r.episode = episode.open_episode(tmp_path / "episode")
    current = run.assemble(r)
    move = next_move.next_move(current)
    assert move.kind == "isolate"
    episode.header(r.episode, brief="b", declarations="d", module="calc", authority="operator", ceiling={}, timeouts={},
                   detective=False, found=episode.unavailable())
    episode.begin_step(r.episode, current, move, next_move.eligibility(current))
    return r, current, move


def test_each_isolate_experiment_records_what_it_grafted_its_transition_and_whether_it_was_dropped_and_why(tmp_path):
    r, current, move = isolating_run(tmp_path)
    assert run._EXECUTORS[move.kind](r, current, move) is None
    entries = [json.loads(line) for line in (tmp_path / "episode" / "episode.jsonl").read_text().splitlines()]
    calls = [e for e in entries if e["kind"] == "call"]
    assert [c["instrument"] for c in calls][:2] == ["observer", "observer"]
    dropped, kept = calls[0], calls[1]
    assert dropped["outputs"]["dropped"] is True and kept["outputs"]["dropped"] is False
    assert dropped["inputs"]["grafted"] == ["calc.double"] and kept["inputs"]["grafted"] == ["calc.inc"]
    assert dropped["inputs"]["changed"] == ["calc.double", "calc.inc"]
    lost, won = (episode.decode(resolved(tmp_path, call["outputs"]["transition"])) for call in (dropped, kept))
    assert lost["lost"] and not lost["gained"] and won["gained"] and not won["lost"]
    assert dropped["outputs"]["reason"].startswith("it lost ")
    assert kept["outputs"]["reason"] is None
    assert dropped["delta"] == {} and "incumbent" in kept["delta"]


# Facts the first record left out.

def test_the_writer_call_holds_the_enforcement_its_request_was_rendered_with(tmp_path):
    out = delivered(tmp_path)
    call = next(e for e in entries_of(out) if e["kind"] == "call" and e["instrument"] == "writer")
    enforcement = episode.decode(resolved(out, call["inputs"]["enforcement"]))
    assert type(enforcement).__name__ == "Enforcement" and "def test_0" in enforcement.pytest_source
    assert enforcement.refusals == () and enforcement.step is None and len(enforcement.slots) == 2


def test_the_person_call_holds_every_raw_line_typed_the_invalid_ones_too(tmp_path):
    entries = {**scenario.REQUIRED, **scenario.OPEN}
    tools = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), entries)
    code, out, _ = scenario.build(tmp_path, tools, stdin="what\nA\n", brief=scenario.BRIEF + " The sign of inc's result is left open.")
    person = next(e for e in entries_of(out) if e["kind"] == "call" and e["instrument"] == "person")
    assert code == 0 and person["inputs"]["typed"] == {"type": "tuple", "items": ["what\n", "A\n"]} and person["outputs"] == {"letter": "A"}


def test_an_answerless_end_of_input_records_the_lines_read_before_it(tmp_path):
    entries = {**scenario.REQUIRED, **scenario.OPEN}
    tools = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), entries)
    code, out, _ = scenario.build(tmp_path, tools, stdin="nope\n", brief=scenario.BRIEF + " The sign of inc's result is left open.")
    person = next(e for e in entries_of(out) if e["kind"] == "call" and e["instrument"] == "person")
    assert code == 1 and person["inputs"]["typed"] == {"type": "tuple", "items": ["nope\n"]} and person["outputs"] == {"letter": None}


def repeated_run(tmp_path):
    script = scenario.Script("def broken(:\n")
    entries = {**scenario.REQUIRED, "triple returns three times n.": [("required", "calc.triple", "result == n * 3")]}
    declarations = scenario.DECLARATIONS + "def triple(n: int) -> int: ...\n"
    code, out, _ = scenario.build(tmp_path, scenario.instruments(script, entries),
                                  brief=scenario.BRIEF + " triple returns three times n.", declarations=declarations)
    return code, out, script


def test_a_request_that_was_not_sent_because_it_repeated_is_on_its_step(tmp_path):
    code, out, script = repeated_run(tmp_path)
    assert code == 1
    unsent = [e for e in entries_of(out) if e["kind"] == "consequence" and e["unsent_request"] is not None]
    assert len(unsent) == 1
    held = unsent[0]["unsent_request"]
    assert set(held) == {"request", "request_digest", "state_digest", "kind"}
    assert held["request"]["kind"] == "text" and resolved(out, held["request"]) in script.requests
    others = [e for e in entries_of(out) if e["kind"] == "consequence" and e["unsent_request"] is None]
    assert others


def test_every_step_call_and_consequence_holds_the_run_facts_outside_the_state_that_steer_the_run(tmp_path):
    out = delivered(tmp_path)
    names = {"remeasured", "asked", "kept", "pending", "resolved", "resolved_fates"}
    for entry in entries_of(out):
        if entry["kind"] in ("step", "call", "consequence"):
            facts = episode.decode(resolved(out, entry["run_facts"]))
            assert names <= set(facts), entry["kind"]
    calls = [e for e in entries_of(out) if e["kind"] == "call" and e["instrument"] == "compiler"]
    after = episode.decode(resolved(out, calls[0]["run_facts"]))
    assert after["pending"] == {} and after["kept"] == {}


def test_a_model_call_records_the_reply_as_it_came_back_thinking_timings_and_content(tmp_path):
    import dataclasses as dc

    seen = dc.replace(scenario.REPLY, content="raw", thinking="ponder", timings={"eval_duration": 3})

    def propose(brief, span, *, num_predict, timeout, previous=()):
        found = tuple(scenario.Entry(span.id, sign, scope, None, "expr", body, None)
                      for sign, scope, body in scenario.REQUIRED.get(span.text, ()))
        return scenario.ReaderResult("reader", "proposed", found, seen)

    tools = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED, propose=propose)
    code, out, _ = scenario.build(tmp_path, tools)
    reader = next(e for e in entries_of(out) if e["kind"] == "call" and e["instrument"] == "reader")
    reply = episode.decode(resolved(out, reader["outputs"]["reply"]))
    assert code == 0 and reply["content"] == "raw" and reply["thinking"] == "ponder" and reply["timings"] == {"eval_duration": 3}
    assert reply["done_reason"] == "stop" and reply["code"] == "replied"


def test_read_gives_back_what_a_reference_points_at_by_its_kind_and_decodes_what_is_inline(tmp_path):
    kept = episode.open_episode(tmp_path / "e")
    long, big = "y" * 500, tuple(range(300))
    assert episode.read(kept.directory, episode.ref(kept, long)) == long
    assert episode.read(kept.directory, episode.ref(kept, big)) == big
    assert episode.read(kept.directory, episode.ref(kept, "short")) == "short"
    assert episode.read(kept.directory, episode.ref(kept, (1, None))) == (1, None)
    assert episode.read(kept.directory, None) is None
    with pytest.raises(ValueError):
        episode.read(kept.directory, {"object": "0" * 64, "kind": "other"})


def test_one_value_has_one_route_to_its_bytes_so_one_digest(tmp_path):
    out = delivered(tmp_path)
    entries = entries_of(out)
    first = next(e for e in entries if e["kind"] == "step")
    data = episode.encode(state_at(out, first["state"]))
    assert episode.state_digest(data) == first["state"]
    kept = episode.open_episode(tmp_path / "again")
    assert episode.put_state(kept, state_at(out, first["state"])) == first["state"]
    mapping = json.loads(object_bytes(out, first["state"]))
    assert episode.put_text(kept, episode.dumps(mapping)) == first["state"]


# Total over huge integers, and the outcome exactly once.

@pytest.mark.parametrize("value", [2 ** 53 - 1, -(2 ** 53 - 1), 2 ** 53, -(2 ** 53), 2 ** 80, -(10 ** 30), 10 ** 5000, -(7 ** 6000)],
                         ids=lambda value: f"{value.bit_length()}bits")
def test_an_integer_too_large_for_a_double_is_a_tagged_string_and_encode_is_total_over_any_size(value):
    data = episode.encode(value)
    if abs(value) < 2 ** 53:
        assert data == value
    else:
        assert data["type"] == "int" and isinstance(data.get("value", data.get("hex")), str)
    again = episode.decode(json.loads(episode.dumps(data)))
    assert type(again) is int and again == value


def test_a_huge_integer_inside_a_state_value_survives_the_round_trip():
    value = (1, [2 ** 70, {10 ** 400: frozenset({-(2 ** 99)})}])
    assert episode.decode(json.loads(episode.dumps(episode.encode(value)))) == value


def test_an_outcome_is_written_once_and_a_second_is_refused(tmp_path):
    kept = episode.open_episode(tmp_path / "e")
    episode.outcome(kept, result="delivered", reason=None, report=None, files=None)
    assert kept.closed is True
    with pytest.raises(RuntimeError):
        episode.outcome(kept, result="fault", reason="x", report=None, files=None)
    assert [json.loads(line)["kind"] for line in (tmp_path / "e" / "episode.jsonl").read_text().splitlines()] == ["outcome"]


def interrupted(tmp_path, where):
    def stop(*args, **kwargs):
        raise KeyboardInterrupt

    tools = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED, **{where: stop})
    with pytest.raises(KeyboardInterrupt):
        scenario.build(tmp_path, tools)
    return tmp_path / "out"


def test_an_interrupt_writes_a_fault_outcome_and_is_raised_again(tmp_path):
    out = interrupted(tmp_path, "write")
    entries = entries_of(out)
    assert [e["kind"] for e in entries].count("outcome") == 1 and entries[-1]["kind"] == "outcome"
    assert entries[-1]["outcome"] == "fault" and entries[-1]["reason"] == "KeyboardInterrupt" and entries[-1]["report"] is None


def test_an_exception_after_the_outcome_is_written_does_not_write_a_second_one(tmp_path, monkeypatch):
    def broken_print(*args, **kwargs):
        raise RuntimeError("stdout is gone")

    scripted = scenario.Script(scenario.DOUBLE + "\n" + scenario.INC)
    tools = scenario.instruments(scripted, scenario.REQUIRED)
    (tmp_path / "brief.txt").write_text(scenario.BRIEF, encoding="utf-8")
    (tmp_path / "decls.py").write_text(scenario.DECLARATIONS, encoding="utf-8")

    class Broken(io.StringIO):
        def write(self, text):
            if "delivered" in text:
                raise RuntimeError("stdout is gone")
            return super().write(text)

    code = cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module",
                     "calc", "--out", str(tmp_path / "out"), "--ceiling", "1000", "--authority", "operator", "--no-detective"],
                    stdin=io.StringIO(), stdout=Broken(), instruments=tools)
    entries = entries_of(tmp_path / "out")
    assert code == 3 and [e["kind"] for e in entries].count("outcome") == 1 and entries[-1]["outcome"] == "delivered"


def test_a_state_is_stored_as_a_map_from_each_field_to_the_digest_of_its_encoded_value(tmp_path):
    out = delivered(tmp_path)
    first = next(e for e in entries_of(out) if e["kind"] == "step")
    mapping = json.loads(object_bytes(out, first["state"]))
    assert mapping["type"] == "fielded" and mapping["class"] == "uroboros.state.State"
    assert set(mapping["fields"]) == set(State.__dataclass_fields__)
    full = episode.encode(state_at(out, first["state"]))
    for name, digest in mapping["fields"].items():
        assert object_bytes(out, digest).decode() == episode.dumps(full["fields"][name])
    assert episode.load_state(out / "episode", first["state"]) == full


def test_an_unchanged_field_is_stored_once_across_the_whole_episode_and_the_objects_shrink(tmp_path):
    out = delivered(tmp_path)
    digests = {digest for e in entries_of(out) for key in ("state", "state_after") if (digest := e.get(key))}
    assert len(digests) >= 8
    whole = sum(len(episode.dumps(episode.encode(state_at(out, digest)))) for digest in digests)
    stored = sum(path.stat().st_size for path in (out / "episode" / "objects").iterdir())
    assert stored < whole / 2, (stored, whole)
    shared = Counter(digest for d in digests for digest in json.loads(object_bytes(out, d))["fields"].values())
    assert max(shared.values()) > 1
    for digest in digests:  # every state still round-trips through its stored fields
        again = state_at(out, digest)
        assert episode.state_digest(episode.encode(again)) == digest


# Structural sharing all the way down, and compressed objects.

import gzip


def objects_of(directory: Path) -> set[str]:
    return {path.name for path in (directory / "objects").iterdir()}


def test_an_object_is_stored_gzip_compressed_under_the_digest_of_its_uncompressed_bytes(tmp_path):
    kept = episode.open_episode(tmp_path / "e")
    data = b"the same line\n" * 500
    digest = episode.put(kept, data)
    assert digest == hashlib.sha256(data).hexdigest()
    path = tmp_path / "e" / "objects" / f"{digest}.gz"
    assert path.stat().st_size < len(data) / 5 and gzip.decompress(path.read_bytes()) == data
    assert episode.get(kept.directory, digest) == data
    assert episode.put(kept, data) == digest and objects_of(kept.directory) == {f"{digest}.gz"}


def test_a_stored_object_is_the_same_bytes_whenever_it_is_written(tmp_path):
    first, second = episode.open_episode(tmp_path / "a"), episode.open_episode(tmp_path / "b")
    digest = episode.put(first, b"bytes")
    import time

    time.sleep(1.1)
    episode.put(second, b"bytes")
    assert (tmp_path / "a" / "objects" / f"{digest}.gz").read_bytes() == (tmp_path / "b" / "objects" / f"{digest}.gz").read_bytes()


def a_state_with_a_wide_plan(tmp_path, count=30, width=6000):
    """A real State whose plan holds many separations, each larger than the sharing limit."""
    from uroboros import separators

    states = [s for s in all_states_cached(tmp_path) if s.plan is not None and s.plan.separations]
    base = states[-1]
    template = base.plan.separations[0]
    wide = tuple(dataclasses.replace(template, rival_id=f"r{i}", detail="x" * width + str(i)) for i in range(count))
    return dataclasses.replace(base, plan=dataclasses.replace(base.plan, separations=wide))


_STATES: list = []


def all_states_cached(tmp_path):
    if not _STATES:
        import pytest as _p

        mp = _p.MonkeyPatch()
        try:
            _STATES.extend(all_states(mp, tmp_path / "cache"))
        finally:
            mp.undo()
    return _STATES


def test_two_states_whose_plans_differ_in_one_separation_store_the_shared_separations_once(tmp_path):
    first = a_state_with_a_wide_plan(tmp_path)
    plan = first.plan
    changed = dataclasses.replace(plan.separations[7], detail="a different detail")
    second = dataclasses.replace(first, plan=dataclasses.replace(plan, separations=plan.separations[:7] + (changed,) + plan.separations[8:]))
    kept = episode.open_episode(tmp_path / "e")
    one = episode.put_state(kept, first)
    after_first = objects_of(kept.directory)
    two = episode.put_state(kept, second)
    fresh = objects_of(kept.directory) - after_first
    assert one != two and len(after_first) > 30
    assert len(fresh) <= 6, len(fresh)  # the changed separation, its list, the plan's chain and the state map
    for digest in (one, two):
        again = episode.decode(episode.load_state(kept.directory, digest))
        assert again == (first if digest == one else second)
    total = sum(path.stat().st_size for path in (kept.directory / "objects").iterdir())
    whole = 2 * len(episode.dumps(episode.encode(first)))
    assert total < whole / 10


def test_a_sub_value_larger_than_the_limit_is_its_own_object_and_a_smaller_one_stays_inline(tmp_path):
    kept = episode.open_episode(tmp_path / "e")
    big, small = "b" * (episode.LINK_LIMIT + 10), "s" * 20
    data = {"type": "tuple", "items": [{"type": "tuple", "items": [big]}, {"type": "tuple", "items": [small]}]}
    shattered = episode.shatter(data, lambda text: episode.put_text(kept, text))
    inner = shattered["items"][0]
    assert inner["type"] == "tuple" and set(inner["items"]) == {"link"} and shattered["items"][1] == {"type": "tuple", "items": [small]}
    assert episode.expand(kept.directory, shattered) == data


def test_a_state_stored_per_field_with_nested_links_loads_back_exactly(tmp_path):
    kept = episode.open_episode(tmp_path / "e")
    state = a_state_with_a_wide_plan(tmp_path, count=5)
    digest = episode.put_state(kept, state)
    assert episode.load_state(kept.directory, digest) == episode.encode(state)
    assert episode.state_digest(episode.encode(state)) == digest


def test_a_state_with_a_collision_partition_encodes_and_decodes_equal_with_unlisted_kept(monkeypatch, tmp_path):
    entries = {**scenario.REQUIRED, **scenario.OPEN}
    tools = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), entries)
    found = states_read_in(monkeypatch, tmp_path, tools, stdin="B\n", brief=scenario.BRIEF + " The sign of inc's result is left open.")
    collided = [current for current in found if current.partition.collisions]
    assert collided
    for current in collided:
        again = episode.decode(json.loads(episode.dumps(episode.encode(current))))
        assert again == current and again.partition == current.partition
        assert episode.encode(again) == episode.encode(current)
    with_unlisted = [r for current in found for r in current.partition.regions if evaluate.UNLISTED in r.domain]
    assert with_unlisted
    again = episode.decode(json.loads(episode.dumps(episode.encode(with_unlisted[0]))))
    assert again == with_unlisted[0] and any(item is evaluate.UNLISTED for item in again.domain)


def test_a_raised_outcome_round_trips_in_a_probe_outcome_and_a_region_and_keeps_its_exception():
    from uroboros.partition import Region
    from uroboros.separators import Probe, ProbeOutcome
    from uroboros.values import Raised

    probe = Probe(("m", "f"), (("n", -1),), "expression", ())
    domain = (0, Raised("E"), evaluate.UNLISTED)
    outcome = ProbeOutcome(probe, domain, (Raised("E"),), (("o1", "positive"),), ("o1",), "")
    region = Region(probe, "dof_plus", (Raised("E"),), domain, (("o1", "positive"),), ("o1",), (), "1 of 3 outcomes allowed")
    for value in (Raised("E"), outcome, region):
        again = episode.decode(json.loads(episode.dumps(episode.encode(value))))
        assert again == value and type(again) is type(value)
    assert episode.decode(json.loads(episode.dumps(episode.encode(region)))).allowed[0] == Raised("E")
    assert episode.encode(Raised("E"))["type"].endswith("Raised")


def test_the_ladder_s_values_encode_and_decode_as_every_value_reachable_from_state_does():
    from uroboros import gse_code
    from uroboros.clauses import ClausesResult, Restated
    from uroboros.confirm import Attested, ConfirmResult, Dissent
    from uroboros.restatement import Line
    from uroboros.state import Confirmation, SpanReading

    reading = gse_code.Reading("read", (), (), (), (), {"lexicon": "root", "tokens": 3})
    clauses = ClausesResult("clauses", "proposed", (Restated("a b", "a is b"),), None)
    result = ConfirmResult("confirmer", "addition", "why", Dissent("addition", None, "q", "why"),
                           Attested(("s1",), (), (Line("L1", ("s1.1",), 0, 5),), ("L1",)), None)
    value = (SpanReading("s1", None, (), (), None, rung="clauses", code_reading=reading, clauses=clauses, reread=True),
             Confirmation("m.f", "d", result, ("s1",)))
    assert episode.decode(json.loads(episode.dumps(episode.encode(value)))) == value
