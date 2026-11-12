"""The line's verified fills as the learner's curriculum (uroboros.harness.harvest; docs/ARCHITECTURE.md, The build,
item 4): each correct row paired with the exact request its play sent."""

from __future__ import annotations

import json
from pathlib import Path

from uroboros.harness import harvest

MODEL = "qwen3.5-4b"
FORMAT = {"type": "object", "properties": {"holes": {"type": "object"}}}


def row(qualname: str, correct: bool, form: str = "holes:expr") -> dict:
    return {
        "model": MODEL, "form": form, "qualname": qualname, "score": 150, "prompt_chars": 2700, "thinking": False,
        "output_tokens": 240, "prompt_tokens": 990, "done_reason": "stop", "fill": "filled", "route": "done" if correct else "handback",
        "ending": "done" if correct else "intent:not_entailed", "sigma": {"total_mutants": 9, "killed": 9, "minimal_test_count": 2}, "correct": correct,
    }


def call(qualname: str, reply: str, fill: str = "filled", request: bool = True) -> dict:
    """A calls.jsonl entry as play logs it, with the request it sent when ``request``."""
    entry = {"qualname": qualname, "weight": 120, "ignored": [], "write_budget": {}, "telemetry": {"done_reason": "stop"}, "fill": fill, "reply": reply}
    if request:
        entry["request"] = {"model": "qwen3.5:4b", "messages": [{"role": "user", "content": f"fill {qualname}"}], "format": FORMAT, "stream": False}
    return entry


def play(folder: Path, rows: list, calls: list) -> Path:
    folder.mkdir(parents=True)
    (folder / "calibration.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (folder / "calls.jsonl").write_text("".join(json.dumps(c) + "\n" for c in calls))
    return folder


def test_a_correct_fill_is_paired_with_the_exact_request_it_answered(tmp_path):
    """The example is the request as sent (its messages and reply format), the raw reply, and the row's σ, from the
    round it was played in; an incorrect fill is not a training pair."""
    round0 = play(tmp_path / "run" / "round_00", [row("f.g", True), row("f", False)], [call("f.g", '{"holes": 1}'), call("f", '{"holes": 2}')])
    [example] = harvest.collect([tmp_path / "run"])
    assert example == {
        "model": MODEL, "form": "holes:expr", "qualname": "f.g", "messages": [{"role": "user", "content": "fill f.g"}],
        "format": FORMAT, "reply": '{"holes": 1}', "sigma": {"total_mutants": 9, "killed": 9, "minimal_test_count": 2}, "run": str(round0),
    }


def test_the_reply_schema_is_read_on_either_wire(tmp_path):
    """An OpenAI-wire request holds its schema in ``response_format.json_schema.schema``; the example carries it as its
    ``format`` all the same."""
    openai = call("f", "{}")
    openai["request"] = {"model": "m", "messages": [{"role": "user", "content": "x"}], "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": FORMAT}}}
    code, example = harvest.pair(tmp_path, row("f", True), openai)
    assert code == "paired" and example["format"] == FORMAT
    del openai["request"]["response_format"]
    assert harvest.pair(tmp_path, row("f", True), openai) == ("no_request", None)


def test_a_call_that_did_not_record_its_request_yields_nothing(tmp_path):
    """A pair is the request the model answered: one rebuilt afterwards from the contract is not that, so a call
    without its request is unpaired, and says why."""
    folder = play(tmp_path / "round_00", [row("f", True)], [call("f", "{}", request=False)])
    assert harvest.collect([folder]) == []
    assert harvest.pair(folder, row("f", True), call("f", "{}", request=False)) == ("no_request", None)


def test_each_row_pairs_with_the_call_at_its_own_index(tmp_path):
    """A play writes its rows and calls one-to-one, in order. A truncated call and its retry share a qualname, so the
    pairing is by position: the retry's correct row gets the retry's request and reply, never the truncated one's."""
    truncated = {**row("f", False), "fill": "truncated", "done_reason": "length"}
    folder = play(tmp_path / "round_00", [truncated, row("f", True)], [call("f", '{"cut', fill="truncated"), call("f", '{"holes": 2}')])
    [example] = harvest.collect([folder])
    assert example["reply"] == '{"holes": 2}'


def test_a_row_and_a_call_that_do_not_correspond_are_not_paired(tmp_path, capsys):
    """The call at a row's index must be its function's and must have filled it; a play whose two files differ in
    length is not one-to-one, so none of its rows is paired, and the command counts them ``misaligned``."""
    folder = tmp_path / "round_00"
    assert harvest.pair(folder, row("f", True), call("g", "{}")) == ("no_call", None)
    assert harvest.pair(folder, row("f", True), call("f", "{bad", fill="bad_reply:unparseable")) == ("no_call", None)
    assert harvest.pair(folder, row("f", True), None) == ("no_call", None)
    assert harvest.pair(folder, row("f", False), call("f", "{}")) == ("not_correct", None)
    short = play(folder, [row("f", True), row("g", True)], [call("f", "{}")])
    assert harvest.collect([short]) == []
    assert harvest.harvest_command([short], tmp_path / "x.jsonl") == 1
    assert capsys.readouterr().out.splitlines() == ["unpaired misaligned\t2", "no_examples"]


def test_every_round_of_every_run_is_read_and_each_pair_kept_once(tmp_path):
    """A run's plays are its round folders, in order; a play folder can be given itself; the same pair reached twice
    (a run and its own round) is one example."""
    run = tmp_path / "run"
    play(run / "round_00", [row("a", True)], [call("a", "1")])
    play(run / "round_01", [row("b", True)], [call("b", "2")])
    other = play(tmp_path / "solo", [row("c", True)], [call("c", "3")])
    examples = harvest.collect([run, run / "round_01", other])
    assert [e["qualname"] for e in examples] == ["a", "b", "c"]
    assert harvest.plays([run, run / "round_00"]) == [run / "round_00", run / "round_01"]


def test_read_rows_names_what_it_cannot_read(tmp_path):
    """Rows come back with their play folder, in order; a missing run or a file that is not JSON lines is named."""
    run = tmp_path / "run"
    play(run / "round_00", [row("a", True), row("b", False)], [])
    assert harvest.read_rows([run]) == [(run / "round_00", row("a", True)), (run / "round_00", row("b", False))]
    assert harvest.read_rows([tmp_path / "missing"]) == f"unreadable:{tmp_path / 'missing'}"
    (run / "round_00" / "calibration.jsonl").write_text("{")
    assert harvest.read_rows([run]) == f"unreadable:{run / 'round_00' / 'calibration.jsonl'}"


def test_the_harvest_command_writes_one_example_per_line(tmp_path, capsys):
    """Exit 0 with the examples as JSON lines and their counts; unpaired correct rows are counted by reason; 1 when
    there is no verified pair (nothing written); 2 for what cannot be read."""
    run = tmp_path / "run"
    play(run / "round_00", [row("a", True), row("b", True)], [call("a", "1"), call("b", "2", request=False)])
    out = tmp_path / "out" / "curriculum.jsonl"
    assert harvest.harvest_command([run], out) == 0
    assert capsys.readouterr().out.splitlines() == ["unpaired no_request\t1", f"{MODEL}\tholes:expr\t1", f"harvested 1 into {out}"]
    assert [json.loads(line)["qualname"] for line in out.read_text().splitlines()] == ["a"]
    bare = play(tmp_path / "bare", [row("a", False)], [call("a", "1")])
    assert harvest.harvest_command([bare], tmp_path / "none.jsonl") == 1 and not (tmp_path / "none.jsonl").exists()
    (bare / "calls.jsonl").write_text("not json\n")
    assert harvest.harvest_command([bare], tmp_path / "x.jsonl") == 2
    assert harvest.harvest_command([tmp_path / "missing"], tmp_path / "x.jsonl") == 2
