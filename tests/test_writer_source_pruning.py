"""Exact fixed-definition exclusions follow production repair scope and evidence."""

from __future__ import annotations

import ast
import hashlib
import importlib
import json
import tarfile
from copy import deepcopy
from pathlib import Path

import pytest

from uroboros.harness import (
    contract,
    detective,
    inquiry_render,
    inquiry_schema,
    line,
    local_calls,
    model,
    writer_repair,
    writer_source,
)

_RESULTS = Path(__file__).resolve().parents[1] / "experiments" / "transfer-20261113" / "results"
_ARCHIVES = ("local4b-writer-definition-01", "local4b-writer-second-definition-01", "local4b-writer-behavioral-definition-01")
# These replay archived requests, which were recorded under the 4B profile without the output-headroom policy.
pytestmark = pytest.mark.usefixtures("historic_4b_profile")


@pytest.fixture
def archived(monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Fixed definition requires the bounded observer")
    monkeypatch.syspath_prepend(str(_RESULTS.parent))
    probe = importlib.import_module("probe_writer_definition")
    rows = []
    for name in _ARCHIVES:
        folder = _RESULTS / name
        path = folder / "evidence.tar.gz"
        manifest = json.loads((folder / "manifest.json").read_text())
        assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest["evidence_sha256"]
        with tarfile.open(path) as archive:
            member = archive.extractfile("campaign/live.json")
            assert member is not None
            rows.append(json.load(member)["row"])
    frozen = probe.writer.inputs()
    basis = contract.contract_digest(frozen["unit"])
    name = probe.writer.TARGET
    history = [writer_source.history_row(row, basis, name) for row in rows]
    assert all(history)
    return probe, frozen, rows, history


def _profile(probe):
    writer = probe.writer
    profile = contract.MODELS[writer.KEY]
    return {**profile, "options": {**profile["options"], **writer.OPTIONS}, "context_limit": writer.OPTIONS["num_ctx"]}


def test_archived_a_b_a_prunes_both_exact_strings_at_the_real_writer_request(tmp_path, monkeypatch, archived):
    probe, frozen, rows, history = archived
    writer = probe.writer
    name = writer.TARGET
    unit = frozen["unit"]
    basis = contract.contract_digest(unit)
    accepted = ()
    for row in history:
        accepted = writer_source.merge_history(accepted, [row], basis, name)
    assert [row["standing"] for row in accepted] == ["fresh_contradiction", "representation_refusal"]
    assert [row["source"] for row in accepted] == [history[1]["source"], history[0]["source"]]
    assert history[2]["source"] == history[0]["source"]
    path = tmp_path / "contract.json"
    path.write_text(json.dumps(unit))
    monkeypatch.setitem(contract.MODELS, writer.KEY, _profile(probe))
    outbound = []

    def chat(_endpoint, payload, *_):
        outbound.append(payload)
        return (rows[2]["reply"] if len(outbound) == 1 else "{"), {"done_reason": "stop"}

    folder = tmp_path / "play"
    repair = {**frozen["repair"], "source_history": accepted}
    with model.temperature_policy(0):
        record = contract.play(path, folder, writer.KEY, chat=chat, runner=lambda *_: None, repairs={name: repair},
                               learning_memory=frozen["memory"], compact_writer=True)
    assert record["calls"] == 2
    payload = outbound[0]
    original = probe._plan(frozen)["request"]["payload"]
    assert payload["options"] == original["options"]
    assert payload["format"]["properties"]["definition"]["maxLength"] == original["format"]["properties"]["definition"]["maxLength"]
    form = payload["format"]
    for row in history:
        assert not local_calls.matches({"definition": row["source"]}, form)
    for neighbor in (history[1]["source"] + "\n    pass", history[1]["source"].replace("invalid escape", "invalid Escape", 1)):
        assert local_calls.matches({"definition": neighbor}, form)
    variant = _RESULTS / "local4b-writer-pruned-history-01" / "evidence.tar.gz"
    assert hashlib.sha256(variant.read_bytes()).hexdigest() == "7e89dc1ebaff761d371809c62974d759c9fa1ba955e826917a95f4b04725dc8d"
    with tarfile.open(variant) as archive:
        saved = json.load(archive.extractfile("campaign/wire/call_0000.json"))
    decoded = json.loads(saved["content"])
    assert decoded["definition"] == history[0]["source"] + "\n"
    assert ast.dump(ast.parse(decoded["definition"])) == ast.dump(ast.parse(history[0]["source"]))
    assert local_calls.matches(decoded, saved["request"]["format"])
    assert not local_calls.matches(decoded, form)
    assert not local_calls.matches({"definition": history[1]["source"] + "\t\r\n " * 8}, form)
    plan = probe._plan(frozen)
    assert not local_calls.matches({"definition": plan["header"][:-1]}, form)
    assert not local_calls.matches({"definition": plan["header"]}, form)
    first, second = [json.loads(row) for row in (folder / "calls.jsonl").read_text().splitlines()]
    assert first["fill"] == "writer_source:envelope" and "witnesses" not in first["source_repair"]
    assert {row["standing"] for row in first["source_exclusions"]} == {"representation_refusal", "fresh_contradiction"}
    assert all(row["terminal_trivia"] == "ascii_space_tab_cr_lf" for row in first["source_exclusions"])
    assert list(second["request"]["format"]["properties"]) == ["holes"]


def test_forged_stale_or_oversized_history_leaves_the_exact_control(archived):
    probe, frozen, _, history = archived
    name = probe.writer.TARGET
    base = probe._plan(frozen)
    candidates = [
        {**history[0], "basis": "stale"},
        {**history[1], "function": "foreign"},
        {**history[0], "code": "writer_source:syntax"},
        {**history[0], "sha256": "wrong"},
        {**history[0], "code": {"unknown": "route"}},
        {**history[0], "source": False},
        {**history[0], "source": history[0]["source"] + " " * 1024},
    ]
    forged = deepcopy(history[1])
    forged["witnesses"][0]["expected"] = "[0]"
    candidates.append(forged)
    mismatched_type = deepcopy(history[1])
    mismatched_type["witnesses"][0]["result_type"] = "tuple"
    candidates.append(mismatched_type)
    for row in candidates:
        form, accepted = writer_source._pruned_form(frozen["unit"], name, base, [row])
        assert form == base["form"] and accepted == []


def test_source_witness_recheck_preserves_observed_literal_type_and_recorded_grounds():
    stored = {"call": "f(4)", "observed": {"returns": "0"}, "verdict": "contradicts:relation:positive",
              "expected": "!=0", "clause": "The output exceeds zero.", "by": ["positive"]}
    fresh = {**stored, "result_type": "int",
             "grounds": [{"by": ["positive"], "clause": stored["clause"], "expected": "!=0"}]}
    assert writer_source._same_witnesses([stored], [fresh])
    assert writer_source._same_witnesses([fresh], [fresh])
    boolean = {**fresh, "result_type": "bool", "observed": {"returns": "False"}}
    assert not writer_source._same_witnesses([stored], [boolean])
    assert not writer_source._same_witnesses([fresh], [{**fresh, "result_type": "bool"}])
    assert not writer_source._same_witnesses([fresh], [{**fresh, "grounds": []}])


def test_legacy_handoff_requires_complete_body_hash_and_call_record(archived):
    probe, frozen, rows, history = archived
    basis, name = contract.contract_digest(frozen["unit"]), probe.writer.TARGET
    handoff = writer_source.feedback(rows[0], basis, "round_00")
    assert writer_source.prior_history_row(rows[0], handoff, "round_00", name) == history[0]
    assert writer_source.prior_history_row(rows[0], handoff, "round_01", name) is None
    invalid = deepcopy(handoff)
    invalid["source"]["prefix"] = invalid["source"].pop("definition")
    assert writer_source.prior_history_row(rows[0], invalid, "round_00", name) is None
    assert writer_source.prior_history_row(rows[1], handoff, "round_00", name) is None


def test_terminal_evidence_ends_after_a_complete_python_token():
    literal = 'def f():\n    return """inside \t\n """'
    assert writer_source._terminal_stem(literal + " \t\r\n") == literal
    assert writer_source._terminal_stem("def f():\n    return 'unterminated") is None
    assert writer_source._terminal_stem("def f():\n    pass  # type: ignore ") is None
    assert writer_source._terminal_stem(" \t\r\n") is None


def test_malformed_rechecked_source_keeps_only_its_exact_exclusion(archived):
    probe, frozen, _, _ = archived
    unit, name = frozen["unit"], probe.writer.TARGET
    base = probe._plan(frozen)
    source = base["header"] + "return ("
    refusal = writer_source._convert(unit, name, base, {"definition": source})
    assert refusal["code"] == "writer_source:syntax"
    entry = {"qualname": name, "reply": json.dumps({"definition": source}), "source_repair": refusal}
    history = [writer_source.history_row(entry, contract.contract_digest(unit), name)]
    form, [evidence] = writer_source._pruned_form(unit, name, base, history)
    assert "terminal_trivia" not in evidence
    assert not local_calls.matches({"definition": source}, form)
    assert local_calls.matches({"definition": source + "\n"}, form)


def test_terminal_exclusions_preserve_the_bound_and_meaningful_changes():
    form = inquiry_schema.string_form(prefix="P", excluded=("P", "Pbc"), terminal_trivia=("Pa",), maximum=9)
    for value in ("P", "Pbc", "Pa", "Pa  \t\n", "Pa" + "\r" * 7, "Pax" + " " * 7):
        assert not local_calls.matches(value, form)
    for value in ("Pbc\n", "Px", "Pax" + " " * 6, "Pa" + "\n" * 6 + "x", "Pa  x\t"):
        assert local_calls.matches(value, form)


@pytest.mark.parametrize("space", [8, 9, 17, 31, 32, 255, 256, 257, 513])
def test_first_nonblank_can_occur_in_any_complete_or_partial_block(space):
    form = inquiry_schema.string_form(prefix="P", excluded=("P",), terminal_trivia=("Pa",), maximum=2 + space)
    for length in (space - 1, space):
        assert not local_calls.matches("Pa" + "\t" * length, form)
        for index in (0, 3, 4, 7, 8, 15, 16, 31, 32, 255, 256, length - 1):
            if index < length:
                candidate = "Pa" + "\t" * index + "x" + " " * (length - index - 1)
                assert local_calls.matches(candidate, form)
    assert not local_calls.matches("Pax" + " " * space, form)


def test_budget_keeps_newest_eligible_standing(archived, monkeypatch):
    probe, frozen, _, history = archived
    base = probe._plan(frozen)
    original = writer_source.inquiry_schema.string_form

    def one_word(**arguments):
        if len(arguments["excluded"]) > 2:
            raise ValueError("inquiry_schema:pruning_budget")
        return original(**arguments)

    monkeypatch.setattr(writer_source.inquiry_schema, "string_form", one_word)
    form, accepted = writer_source._pruned_form(frozen["unit"], probe.writer.TARGET, base, history[:2])
    assert [row["standing"] for row in accepted] == ["fresh_contradiction"]
    assert not local_calls.matches({"definition": history[1]["source"]}, form)
    assert local_calls.matches({"definition": history[0]["source"]}, form)


def test_terminal_budget_preserves_all_available_exact_exclusions(archived, monkeypatch):
    probe, frozen, _, history = archived
    base = probe._plan(frozen)
    sources = [row["source"] for row in history[:2]]
    exact = inquiry_schema.string_form(prefix=base["header"], excluded=(base["header"], *sources))
    monkeypatch.setattr(inquiry_schema, "MAX_SCHEMA_BYTES", len(exact["pattern"].encode()) + 128)
    form, accepted = writer_source._pruned_form(frozen["unit"], probe.writer.TARGET, base, history[:2])
    assert form["properties"]["definition"] == exact
    assert len(accepted) == 2 and all("terminal_trivia" not in row for row in accepted)
    assert all(not local_calls.matches({"definition": source}, form) for source in sources)
    assert all(local_calls.matches({"definition": source + "\n"}, form) for source in sources)


def test_three_maximum_byte_histories_preserve_exact_coverage(archived):
    probe, frozen, _, _ = archived
    unit, name = frozen["unit"], probe.writer.TARGET
    base = probe._plan(frozen)
    basis = contract.contract_digest(unit)
    history = []
    for letter, pad in (("x", "\\"), ("y", '"'), ("z", "\t")):
        prefix, end = base["header"] + "#" + letter, "\n    return f'{text}'"
        source = prefix + pad * (1024 - len(prefix) - len(end)) + end
        refused = writer_source._convert(unit, name, base, {"definition": source})
        assert refused["code"].endswith("syntax_not_allowed:JoinedStr")
        row = {"qualname": name, "reply": json.dumps({"definition": source}), "source_repair": refused}
        history.append(writer_source.history_row(row, basis, name))
    form, accepted = writer_source._pruned_form(unit, name, base, history)
    assert len(json.dumps(form, separators=(",", ":")).encode()) <= inquiry_schema.MAX_SCHEMA_BYTES
    assert len(accepted) == 3 and all("terminal_trivia" in row for row in accepted)
    for row in history:
        for suffix in ("", "  \t\r\n"):
            assert not local_calls.matches({"definition": row["source"] + suffix}, form)
        assert local_calls.matches({"definition": row["source"].replace("{text}", "{text!r}")}, form)


def test_deduplication_keeps_three_distinct_recent_definitions(archived):
    probe, frozen, _, history = archived
    basis, name = contract.contract_digest(frozen["unit"]), probe.writer.TARGET
    kept = ()
    a, b, _ = history
    c, d = ({**a, "source": a["source"] + "\n" * count} for count in (1, 2))
    for row in (a, b, c, a, d):
        kept = writer_source.merge_history(kept, [row], basis, name)
    assert kept == [c, a, d]


def test_history_changes_only_source_decoding_and_the_compact_record_digest(archived):
    probe, frozen, _, history = archived
    writer = probe.writer
    unit, repair, name = frozen["unit"], frozen["repair"], writer.TARGET
    profile = _profile(probe)
    augmented = {**repair, "source_history": history[:2]}
    original = contract.call_payload(unit, name, profile, "ollama", repair)
    assert contract.call_payload(unit, name, profile, "ollama", augmented) == original
    assert inquiry_render.repair_context(augmented) == inquiry_render.repair_context(repair)
    assert inquiry_render.repair_context(augmented, "compact") == inquiry_render.repair_context(repair, "compact")
    diagnosed = {**repair, "diagnosis": {"ending": "learning:contradicts"}}
    private = {**diagnosed, "diagnosis": {**diagnosed["diagnosis"], "source_history": history[:2]}}
    assert contract.call_payload(unit, name, profile, "ollama", private) == contract.call_payload(unit, name, profile, "ollama", diagnosed)
    holes = contract._find(unit, name)[0]["ast_template"]["holes"]
    brief = writer_repair.project(repair, holes)
    traced = writer_repair.project(augmented, holes)
    assert brief.pop("record") != traced.pop("record")
    assert brief == traced
    first = writer_source.plan(unit, name, profile, "ollama", brief, original)
    filtered = writer_source.plan(unit, name, profile, "ollama", brief, original, source_history=history[:2])
    source, pruned = first["request"]["payload"], filtered["request"]["payload"]
    assert {k: v for k, v in source.items() if k != "format"} == {k: v for k, v in pruned.items() if k != "format"}
    assert source["format"] != pruned["format"] and len(filtered["source_exclusions"]) == 2


def test_source_call_record_reaches_the_ordinary_reissue_history(tmp_path, monkeypatch, archived):
    probe, frozen, rows, history = archived
    writer = probe.writer
    name = writer.TARGET
    source, seed = tmp_path / "contract.json", tmp_path / "seed.json"
    source.write_text(json.dumps(frozen["unit"]))
    seed.write_text(json.dumps(frozen["memory"]))
    monkeypatch.setitem(contract.MODELS, writer.KEY, _profile(probe))
    actual_play = contract.play

    def seed_repair(path, folder, *args, **options):
        if folder.name == "round_00":
            options["repairs"] = {name: {**frozen["repair"], "source_history": history[:1]}}
        return actual_play(path, folder, *args, **options)

    monkeypatch.setattr(contract, "play", seed_repair)
    replies = [(rows[1]["reply"], "stop"), ("{", "length"), ("{", "length"),
               (json.dumps({"answer": {"operation": "stop", "source": "", "claim": "", "revision_of": None}}), "stop")]

    def chat(*_args):
        content, reason = replies.pop(0)
        return content, {"done_reason": reason}

    folder = tmp_path / "line"
    with model.temperature_policy(0):
        record = line.execute_line(source, folder, writer.KEY, "local", 1, chat=chat, runner=lambda *_: None,
                                   repair_render="compact", inquiry_budget=1, learning_memory_file=seed)
    assert record["rounds"][0]["ending"] == "reply_budget" and not replies
    transcript = json.loads((folder / "inquiry_01" / "inquiry.json").read_text())
    assert "source_history" not in transcript["repair"]
    assert transcript["repair"]["source_repair"]["source"]["sha256"] == history[1]["sha256"]


@pytest.mark.parametrize("legacy", [False, True])
def test_production_rounds_accumulate_a_and_b_before_the_third_archived_reply(tmp_path, monkeypatch, archived, legacy):
    probe, frozen, rows, history = archived
    writer = probe.writer
    name = writer.TARGET
    source, seed = tmp_path / "contract.json", tmp_path / "seed.json"
    source.write_text(json.dumps(frozen["unit"]))
    seed.write_text(json.dumps(frozen["memory"]))
    monkeypatch.setitem(contract.MODELS, writer.KEY, _profile(probe))
    actual_play = contract.play

    def seed_repair(path, folder, *args, **options):
        if folder.name == "round_00":
            options["repairs"] = {name: frozen["repair"]}
        result = actual_play(path, folder, *args, **options)
        if legacy:
            log = folder / "calls.jsonl"
            entries = [json.loads(row) for row in log.read_text().splitlines()]
            for entry in entries:
                entry.pop("source_basis", None)
            log.write_text("".join(json.dumps(entry) + "\n" for entry in entries))
        return result

    monkeypatch.setattr(contract, "play", seed_repair)
    initial = probe._plan(frozen)
    path = _RESULTS / "local4b-writer-definition-literal-diagnostic-01" / "evidence.tar.gz"
    with tarfile.open(path) as archive:
        member = archive.extractfile("campaign/replay.json")
        assert member is not None
        literal = json.load(member)["altered"]
    diagnostic = writer_source._convert(frozen["unit"], name, initial, {"definition": literal})["typed_reply"]
    assert diagnostic != rows[1]["source_repair"]["typed_reply"]
    ordinary = json.dumps(diagnostic)
    answers = iter([rows[0]["reply"], ordinary, rows[1]["reply"], ordinary, rows[2]["reply"], "{"])
    requests = []

    def chat(_endpoint, payload, *_):
        requests.append(payload)
        return next(answers), {"done_reason": "stop"}

    folder = tmp_path / "line"
    with model.temperature_policy(0):
        result = line.execute_line(source, folder, writer.KEY, "local", 2, chat=chat, runner=lambda *_: None,
                                   repair_render="compact", learning_memory_file=seed)
    assert [row["ending"] for row in result["rounds"]] == ["learning:contradicts", "bad_reply:repeated"]
    assert len(requests) == 6
    first, second, third = requests[0]["format"], requests[2]["format"], requests[4]["format"]
    assert local_calls.matches({"definition": history[0]["source"]}, first)
    assert not local_calls.matches({"definition": history[0]["source"]}, second)
    assert local_calls.matches({"definition": history[1]["source"]}, second)
    assert not local_calls.matches({"definition": history[0]["source"]}, third)
    assert not local_calls.matches({"definition": history[1]["source"]}, third)
    handoff, fallback = [json.loads(row) for row in (folder / "round_02" / "calls.jsonl").read_text().splitlines()]
    assert handoff["reply"] == rows[2]["reply"]
    assert handoff["fill"] == "writer_source:envelope"
    assert fallback["fill"] == "unparseable"
