"""The command line and the run loop (uroboros/cli.py, uroboros/run.py), driven end to end through main.

The reader, the reviewer, the writer's model, Detective and the banks are fakes, injected through run.Instruments; the checker,
the planner, the controller, the renderers, the compiler, the observer (a real sandbox over the written module), the transition
comparator, admission and the report are the real ones. No test calls a real Ollama."""

import dataclasses
import functools
import hashlib
import io
import json
from pathlib import Path
from typing import Any, cast

import pytest

import ladder_fakes
from uroboros import budget, checker, codes, cli, detective_adapter, detective_banks, gse_code, gse_reader, model_client, observer, record, run, writer
from uroboros.brief import read_brief
from uroboros.checker import Entry
from uroboros.reader import ReaderResult
from uroboros.review import ReviewResult
from uroboros.state import SpanReading

MODULE = "calc"
DECLARATIONS = "def double(n: int) -> int: ...\ndef inc(n: int) -> int: ...\n"
BRIEF = "double returns twice n. inc returns n plus one."
DOUBLE = "def double(n: int) -> int:\n    return n * 2\n"
INC = "def inc(n: int) -> int:\n    return n + 1\n"
REPLY = model_client.Reply(code="replied", text="", done_reason="stop", prompt_tokens=None, reply_tokens=None, request={},
                           error=None)
REQUIRED = {
    "double returns twice n.": [("required", "calc.double", "result == n * 2")],
    "inc returns n plus one.": [("required", "calc.inc", "result == n + 1")],
}
OPEN = {"The sign of inc's result is left open.": [("open", "calc.inc", "result > n")]}


class Script:
    """The writer's model: each call returns the next text; the last text repeats when the script runs out."""

    def __init__(self, *texts: str):
        self.texts = list(texts)
        self.requests: list[str] = []

    def chat(self, messages, **kwargs):
        self.requests.append(messages[-1]["content"])
        text = self.texts.pop(0) if len(self.texts) > 1 else self.texts[0]
        return dataclasses.replace(REPLY, text=text)


def fake_propose(entries: dict):
    def propose(brief, span, *, num_predict, timeout, previous=()):
        found = tuple(Entry(span.id, sign, scope, None, "expr", body, None) for sign, scope, body in entries.get(span.text, ()))
        return ReaderResult("reader", "proposed" if found else "abstained", found, REPLY)

    return propose


def fake_propose_forms(entries: dict):
    """Like fake_propose, each entry (sign, scope, form, body)."""

    def propose(brief, span, *, num_predict, timeout, previous=()):
        found = tuple(Entry(span.id, sign, scope, None, form, body, None) for sign, scope, form, body in entries.get(span.text, ()))
        return ReaderResult("reader", "proposed" if found else "abstained", found, REPLY)

    return propose


def confirming(brief, span, obligation, *, num_predict, timeout, gse=None):
    return ReviewResult("reviewer", "confirmed", "it says so", REPLY)


def unchecked_abstention(brief, span, *, num_predict, timeout):
    """A reviewer that dissents from every abstention: a reader that abstains is not believed, as before the abstention was
    checked (the re-read, then the hand-back, are unchanged for the tests that do not mean to settle a span)."""
    return ReviewResult("reviewer", "dissent", "it states something", REPLY)


def instruments(script: Script, entries: dict, **overrides) -> run.Instruments:
    base: dict[str, Any] = dict(
        propose=fake_propose(entries),
        review=confirming,
        review_abstention=unchecked_abstention,
        read_gse=lambda text, *, timeout: gse_reader.GseResult("unread", (), "no GSE here"),
        **ladder_fakes.defaults(),
        write=functools.partial(writer.write, chat=script.chat),
        observe=observer.observe,
        standing=lambda *args, **kwargs: (),
        grounded=lambda *args, **kwargs: ((), (), ()),
        votes=lambda *args, **kwargs: (),
        measure=lambda bound, source, module, *, timeout: ("within_bound", "a fake measure"),
        lint_fixable=lambda source, module: frozenset(),
        lint_fix=lambda source, module: None,
        decompose=lambda *args, **kwargs: None,
    )
    base.update(overrides)
    return run.Instruments(**base)


def build(tmp_path: Path, tools: run.Instruments, *, stdin: str = "", brief: str = BRIEF, extra=("--authority", "operator"),
          ceiling=("--ceiling", "1000"), declarations: str = DECLARATIONS):
    (tmp_path / "brief.txt").write_text(brief, encoding="utf-8")
    (tmp_path / "decls.py").write_text(declarations, encoding="utf-8")
    out = tmp_path / "out"
    stdout = io.StringIO()
    argv = ["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module", MODULE,
            "--out", str(out), "--model-timeout", "5", "--test-timeout", "5", "--no-detective", *ceiling, *extra]
    code = cli.main(argv, stdin=io.StringIO(stdin), stdout=stdout, instruments=tools)
    return code, out, stdout.getvalue()


def entries_of(out: Path) -> list[dict]:
    lines = (out / "record" / "run.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def kinds(out: Path) -> list[str]:
    return [entry["kind"] for entry in entries_of(out)]


def moves(out: Path) -> list[str]:
    return [entry["payload"]["kind"] for entry in entries_of(out) if entry["kind"] == "move"
            and "mechanism" not in entry["payload"] and "remeasured" not in entry["payload"]]


# Deliver.

def test_a_two_function_brief_is_delivered_with_the_exact_bytes_and_the_report(tmp_path):
    script = Script(DOUBLE + "\n" + INC)
    code, out, stdout = build(tmp_path, instruments(script, REQUIRED))
    assert code == 0 and "delivered" in stdout
    delivered = (out / "calc.py").read_bytes()
    assert b"return n * 2" in delivered and b"return n + 1" in delivered
    assert moves(out) == ["read", "construct", "deliver"]
    saved = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert saved["outcome"] == "delivered" and saved["reason"] == ""
    assert "delivered" in (out / "report.txt").read_text(encoding="utf-8")
    assert not (out / "calc.handed_back.py").exists()
    assert len(script.requests) == 1


def test_the_record_holds_the_ceiling_the_moves_the_request_the_reply_the_compiles_the_observations_and_the_admission(tmp_path):
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED))
    assert code == 0
    found = entries_of(out)
    assert found[0]["kind"] == "ceiling" and found[0]["payload"] == {
        "source": "flag", "value": 1000, "model_timeout": 5.0, "test_timeout": 5.0, "detective_deadline": 120.0}
    held = set(kinds(out))
    assert {"ceiling", "move", "request", "reply", "compile", "observation", "admission"} <= held
    request = next(e for e in found if e["kind"] == "request")["payload"]
    assert request["enforcement"]["slots"] == ["calc.double", "calc.inc"] and request["enforcement"]["tests"]
    assert [e["seq"] for e in found] == list(range(len(found)))


def test_the_delivered_file_has_the_digest_of_the_incumbent_the_record_admitted(tmp_path):
    from uroboros import admission

    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED))
    admitted = [e["payload"] for e in entries_of(out) if e["kind"] == "admission"][-1]
    assert code == 0 and admitted["code"] == "admitted"
    assert admission.digest((out / "calc.py").read_bytes()) == admitted["digest"]


# Repair after a contradicted test.

def test_a_contradicted_test_is_repaired_by_naming_the_step_and_the_wrong_def_is_not_asked_for_again(tmp_path):
    wrong = "def double(n: int) -> int:\n    return n * 2 + 1\n"
    script = Script(wrong + "\n" + INC, DOUBLE)
    code, out, _ = build(tmp_path, instruments(script, REQUIRED))
    assert code == 0
    assert moves(out) == ["read", "construct", "repair", "deliver"]
    repair = script.requests[1]
    assert "What is wrong:" in repair and "n * 2 + 1" in repair and "The difference:" in repair
    assert "Do not write these again:" not in repair
    assert "return n * 2" in (out / "calc.py").read_text(encoding="utf-8")
    assert len(script.requests) == 2


def test_a_repair_that_stays_on_the_same_rung_is_rejected_and_its_realization_is_excluded_from_the_next_request(tmp_path):
    first = "def double(n: int) -> int:\n    return n * 2 + 1\n"
    second = "def double(n: int) -> int:\n    return n * 2 + 2\n"
    script = Script(first + "\n" + INC, second, DOUBLE)
    code, out, _ = build(tmp_path, instruments(script, REQUIRED))
    assert code == 0 and moves(out) == ["read", "construct", "repair", "repair", "deliver"]
    third = script.requests[2]
    assert "Do not write these again:" in third and "n * 2 + 2" in third
    assert "return n * 2 + 1" in third.split("Read-only context")[0]


def test_the_repair_opens_only_the_slot_that_owns_the_step(tmp_path):
    wrong = "def double(n: int) -> int:\n    return n * 2 + 1\n"
    script = Script(wrong + "\n" + INC, DOUBLE)
    build(tmp_path, instruments(script, REQUIRED))
    assert "def double(n: int) -> int" in script.requests[1]
    assert "def inc(n: int) -> int: ..." not in script.requests[1]


# Hand back.

def test_a_writer_that_never_gets_it_right_exhausts_construction_and_hands_back_with_the_incumbent(tmp_path):
    texts = [f"def double(n: int) -> int:\n    return n * 2 + {k}\n\n{INC}" for k in (3, 4, 5, 6, 7, 8, 9)]
    code, out, stdout = build(tmp_path, instruments(Script(*texts), REQUIRED))
    assert code == 1 and "handed back" in stdout
    assert moves(out)[-1] == "hand_back"
    assert (out / "calc.handed_back.py").exists() and not (out / "calc.py").exists()
    saved = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert saved["outcome"] == "handed_back" and saved["reason"]


def test_a_hand_back_without_any_incumbent_writes_no_module(tmp_path):
    code, out, _ = build(tmp_path, instruments(Script("def broken(:\n"), REQUIRED))
    assert code == 1
    assert not (out / "calc.py").exists() and not (out / "calc.handed_back.py").exists()
    assert json.loads((out / "report.json").read_text(encoding="utf-8"))["outcome"] == "handed_back"


# A repeated request.

def test_a_request_repeated_with_nothing_changed_is_recorded_and_the_writer_is_not_called_for_it(tmp_path):
    script = Script("def broken(:\n")
    entries = {**REQUIRED, "triple returns three times n.": [("required", "calc.triple", "result == n * 3")]}
    declarations = DECLARATIONS + "def triple(n: int) -> int: ...\n"
    code, out, _ = build(tmp_path, instruments(script, entries), brief=BRIEF + " triple returns three times n.",
                         declarations=declarations)
    assert code == 1
    requests = [e["payload"] for e in entries_of(out) if e["kind"] == "request"]
    repeated = [r for r in requests if r.get("repeated")]
    assert repeated, "an identical request must be detected"
    sent = [r for r in requests if not r.get("repeated")]
    assert len(script.requests) == len(sent)
    assert repeated[0]["request_digest"] in {r["request_digest"] for r in sent}
    assert moves(out)[-1] == "hand_back"


def test_a_permitted_entry_constrains_nothing_so_no_test_checks_it_and_the_run_reaches_its_end(tmp_path):
    entries = {**REQUIRED, "inc may return anything above ten.": [("permitted", "calc.inc", "result > 10")]}
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), entries), brief=BRIEF + " inc may return anything above ten.")
    assert code == 0 and moves(out) == ["read", "construct", "deliver"]
    assert all(e["payload"]["obligation_id"] != "s3.1" for e in entries_of(out) if e["kind"] == "observation")


def test_an_uncaught_exception_is_a_fault_exit_3_recorded_with_its_last_line_and_printed(tmp_path, capsys):
    def boom(source, module, tests, brief, *, timeout):
        raise RuntimeError("the sandbox is gone")

    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED, observe=boom))
    assert code == 3
    fault = [e["payload"] for e in entries_of(out) if e["kind"] == "fault"]
    assert fault == [{"line": "RuntimeError: the sandbox is gone"}]
    assert "RuntimeError: the sandbox is gone" in capsys.readouterr().err
    assert not (out / "calc.py").exists()


def test_the_help_documents_the_exit_codes(capsys):
    cli.main(["build", "--help"])
    text = capsys.readouterr().out
    assert all(word in text for word in ("0 delivered", "1 handed back", "2 refused", "3 fault"))


# Questions: an open site asked of the person.

def test_an_open_site_is_asked_and_letter_a_keeps_the_brief_s_reading_with_the_answer_attributed(tmp_path):
    entries = {**REQUIRED, **OPEN}
    brief = BRIEF + " The sign of inc's result is left open."
    code, out, stdout = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), entries), stdin="A\n", brief=brief)
    assert code == 0
    assert "Which do you want" in stdout
    answers = [e["payload"] for e in entries_of(out) if e["kind"] == "answer"]
    assert answers and all(a["authority"] == "operator" and a["rival_ids"] and a["letter"] == "A" for a in answers)
    assert "question" in kinds(out) and "ask" in moves(out)


def test_the_report_names_every_answer_given_with_its_authority_though_its_rivals_were_regenerated(tmp_path):
    entries = {**REQUIRED, **OPEN}
    brief = BRIEF + " The sign of inc's result is left open."
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), entries), stdin="A\n", brief=brief)
    assert code == 0
    saved = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert len(saved["answers"]) == 1
    first_line, rivals, letter, choice, authority = saved["answers"][0]
    assert first_line.startswith("calc.inc(n=") and letter == "A" and choice == "target" and authority == "operator"
    assert rivals and all(isinstance(r, str) for r in rivals)
    text = (out / "report.txt").read_text(encoding="utf-8")
    section = text.split("settled by teacher:")[1]
    assert "operator" in section.split("\n", 3)[1] and "letter A" in section


def test_the_authority_flag_is_what_an_answer_is_recorded_with(tmp_path):
    entries = {**REQUIRED, **OPEN}
    brief = BRIEF + " The sign of inc's result is left open."
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), entries), stdin="A\n", brief=brief,
                         extra=("--authority", "person"))
    assert code == 0
    assert {e["payload"]["authority"] for e in entries_of(out) if e["kind"] == "answer"} == {"person"}


def test_an_invalid_letter_asks_again(tmp_path):
    entries = {**REQUIRED, **OPEN}
    brief = BRIEF + " The sign of inc's result is left open."
    code, _, stdout = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), entries), stdin="Z\n\nA\n", brief=brief)
    assert code == 0 and "'Z' is not one of" in stdout


def test_a_rival_s_letter_settles_the_reading_and_a_collision_with_a_repair_asks_the_repair_question(tmp_path):
    """Letter B makes the first rival's reading required; here it contradicts the brief's own sentence about inc, a collision
    with a repair (Phase 2S, unit 6, the lead's decision, 2026-12-05). The run asks the repair question; at end of input it
    hands back "no answer"."""
    entries = {**REQUIRED, **OPEN}
    brief = BRIEF + " The sign of inc's result is left open."
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), entries), stdin="B\n", brief=brief)
    answers = [e["payload"] for e in entries_of(out) if e["kind"] == "answer"]
    assert code == 1 and moves(out) == ["read", "ask", "ask"]
    # four rivals ask: shift_boundary of the open `result > n` agrees with it given the required `result == n + 1`
    # (each entails the other), which compared against its own obligation, not the callable's first, is no question
    assert len(answers) == 4 and {a["letter"] for a in answers} == {"B"} and {a["authority"] for a in answers} == {"operator"}
    questions_asked = [e["payload"]["text"] for e in entries_of(out) if e["kind"] == "question"]
    repair_text = questions_asked[-1]
    assert repair_text.startswith('calc.inc(n=1)\nA: the brief as written, "inc returns n plus one." [s2.1], ')
    assert '"The sign of inc\'s result is left open." [s3.1], allows no outcome for these calls' in repair_text
    assert repair_text.endswith("Which do you want: A, B, C, D or E?")
    assert json.loads((out / "report.json").read_text(encoding="utf-8"))["reason"] == "no answer"


def test_the_end_of_input_is_a_hand_back_with_no_answer(tmp_path):
    entries = {**REQUIRED, **OPEN}
    brief = BRIEF + " The sign of inc's result is left open."
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), entries), stdin="", brief=brief)
    assert code == 1
    assert json.loads((out / "report.json").read_text(encoding="utf-8"))["reason"] == "no answer"


# The refusals to start, and the exit codes.

def test_without_a_ceiling_the_run_is_refused_with_exit_2(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("UROBOROS_CEILING", raising=False)
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + INC), REQUIRED), ceiling=())
    assert code == 2 and not out.exists()
    assert "UROBOROS_CEILING" in capsys.readouterr().err


def test_the_ceiling_may_come_from_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("UROBOROS_CEILING", "500")
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED), ceiling=())
    assert code == 0
    assert entries_of(out)[0]["payload"]["source"] == "env" and entries_of(out)[0]["payload"]["value"] == 500


def test_a_missing_brief_file_is_exit_2(tmp_path):
    out = tmp_path / "out"
    code = cli.main(["build", "--brief", str(tmp_path / "none.txt"), "--declarations", str(tmp_path / "none.py"), "--module",
                     MODULE, "--out", str(out), "--ceiling", "10", "--authority", "person"],
                    stdin=io.StringIO(), stdout=io.StringIO(), instruments=instruments(Script(DOUBLE), REQUIRED))
    assert code == 2 and not out.exists()


def test_declarations_that_do_not_parse_are_exit_2(tmp_path):
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE), REQUIRED), declarations="def (:\n")
    assert code == 2 and not out.exists()


def test_a_non_empty_out_directory_is_exit_2_and_left_alone(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "keep.txt").write_text("mine", encoding="utf-8")
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE), REQUIRED))
    assert code == 2 and (out / "keep.txt").read_text(encoding="utf-8") == "mine" and not (out / "record").exists()


def test_an_empty_out_directory_is_used(tmp_path):
    (tmp_path / "out").mkdir()
    code, _, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED))
    assert code == 0


def test_a_missing_required_argument_is_exit_2(capsys):
    assert cli.main(["build", "--module", "calc"]) == 2
    assert "required" in capsys.readouterr().err


def test_an_authority_other_than_person_or_operator_is_exit_2(tmp_path):
    code, _, _ = build(tmp_path, instruments(Script(DOUBLE), REQUIRED), extra=("--authority", "brief"))
    assert code == 2


def test_help_is_exit_0(capsys):
    assert cli.main(["--help"]) == 0
    assert "build" in capsys.readouterr().out


def test_the_package_declares_the_console_script():
    import tomllib

    root = Path(__file__).resolve().parent.parent
    scripts = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]
    assert scripts == {"uroboros": "uroboros.cli:main"}


# The instruments' faults.

def test_an_unavailable_observer_is_remeasured_once_and_then_the_run_goes_on(tmp_path):
    calls = {"n": 0}

    def flaky(source, module, tests, brief, *, timeout):
        calls["n"] += 1
        found = observer.observe(source, module, tests, brief, timeout=timeout)
        if calls["n"] == 1:
            return tuple(dataclasses.replace(o, code=observer.UNAVAILABLE, events=()) for o in found)
        return found

    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED, observe=flaky))
    assert code == 0 and "remeasure" in moves(out)


def test_an_instrument_still_unavailable_after_a_remeasure_is_a_hand_back_that_names_it(tmp_path):
    def down(source, module, tests, brief, *, timeout):
        found = observer.observe(source, module, tests, brief, timeout=timeout)
        return tuple(dataclasses.replace(o, code=observer.UNAVAILABLE, events=()) for o in found)

    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED, observe=down))
    assert code == 1
    assert "still unavailable after a remeasure" in json.loads((out / "report.json").read_text(encoding="utf-8"))["reason"]


def test_an_unavailable_writer_is_asked_again_once(tmp_path):
    script = Script(DOUBLE + "\n" + INC)
    down = {"left": 1}

    def chat(messages, **kwargs):
        if down["left"]:
            down["left"] -= 1
            return dataclasses.replace(REPLY, code="unavailable", done_reason=None, error="HTTP 500")
        return script.chat(messages, **kwargs)

    tools = instruments(script, REQUIRED, write=functools.partial(writer.write, chat=chat))
    code, out, _ = build(tmp_path, tools)
    assert code == 0 and moves(out) == ["read", "construct", "remeasure", "deliver"]


def test_a_writer_fault_and_then_an_observer_fault_are_two_instruments_each_remeasured_once(tmp_path):
    script = Script(DOUBLE + "\n" + INC)
    down = {"writer": 1, "observer": 1}

    def chat(messages, **kwargs):
        if down["writer"]:
            down["writer"] -= 1
            return dataclasses.replace(REPLY, code="unavailable", done_reason=None, error="HTTP 500")
        return script.chat(messages, **kwargs)

    def flaky(source, module, tests, brief, *, timeout):
        found = observer.observe(source, module, tests, brief, timeout=timeout)
        if down["observer"]:
            down["observer"] -= 1
            return tuple(dataclasses.replace(o, code=observer.UNAVAILABLE, events=()) for o in found)
        return found

    tools = instruments(script, REQUIRED, write=functools.partial(writer.write, chat=chat), observe=flaky)
    code, out, _ = build(tmp_path, tools)
    assert code == 0 and moves(out) == ["read", "construct", "remeasure", "remeasure", "deliver"]
    named = [e["payload"]["remeasured"] for e in entries_of(out) if e["kind"] == "move" and "remeasured" in e["payload"]]
    assert named == [["writer"], ["observer"]]


def test_a_reader_that_abstains_everywhere_cannot_deliver(tmp_path):
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), {}))
    assert code == 1
    assert (out / "report.json").exists()


def test_no_detective_means_standing_is_never_called(tmp_path):
    def forbidden(*args, **kwargs):
        raise AssertionError("standing was called")

    code, _, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED, standing=forbidden))
    assert code == 0


def test_with_detective_standing_runs_on_the_accepted_candidate_and_its_grounded_probes_are_read(tmp_path):
    seen = {}

    def standing(source, module, test_source, functions, *, deadline):
        seen.update(source=source, functions=functions, deadline=deadline, tests=test_source)
        return tuple(detective_adapter.Standing(path, 0, "converged", (), (), "") for path in functions)

    tools = instruments(Script(DOUBLE + "\n" + INC), REQUIRED, standing=standing)
    (tmp_path / "brief.txt").write_text(BRIEF, encoding="utf-8")
    (tmp_path / "decls.py").write_text(DECLARATIONS, encoding="utf-8")
    code = cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module",
                     MODULE, "--out", str(tmp_path / "out"), "--ceiling", "1000", "--authority", "operator",
                     "--detective-deadline", "7", "--test-timeout", "5"], stdin=io.StringIO(), stdout=io.StringIO(),
                    instruments=tools)
    assert code == 0
    assert seen["deadline"] == 7.0 and seen["functions"] == (("calc", "double"), ("calc", "inc"))
    assert "def test_0" in seen["tests"]
    standings = [e["payload"] for e in entries_of(tmp_path / "out") if e["kind"] == "standing"]
    assert [s["function"] for s in standings] == ["calc.double", "calc.inc"] and standings[0]["exit_meaning"] == "converged"


def test_each_detective_survivor_is_logged_with_its_fate_and_listed_in_the_report(tmp_path):
    def standing(source, module, test_source, functions, *, deadline):
        survivors = (detective_adapter.Survivor("m1", "BOUNDARY", "", (3,), "4", "5"),
                     detective_adapter.Survivor("m2", "BOUNDARY", "", None, None, None),
                     detective_adapter.Survivor("m3", "BOUNDARY", "", (3, 4), "4", "5"))
        return tuple(detective_adapter.Standing(path, 1 if path[-1] == "inc" else 0, "gap_or_refusal", (),
                                                survivors if path[-1] == "inc" else (), "") for path in functions)

    tools = instruments(Script(DOUBLE + "\n" + INC), REQUIRED, standing=standing, grounded=detective_adapter.grounded)
    (tmp_path / "brief.txt").write_text(BRIEF, encoding="utf-8")
    (tmp_path / "decls.py").write_text(DECLARATIONS, encoding="utf-8")
    out = tmp_path / "out"
    stdout = io.StringIO()
    cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module",
              MODULE, "--out", str(out), "--ceiling", "1000", "--authority", "operator", "--detective-deadline", "7",
              "--test-timeout", "5"], stdin=io.StringIO(), stdout=stdout, instruments=tools)
    logged = [e["payload"] for e in entries_of(out) if e["kind"] == "survivor"]
    assert [(p["function"], p["mutant_id"], p["category"], p["fate"]) for p in logged[:2]] == [
        ("calc.inc", "m1", "BOUNDARY", "grounded_probe"), ("calc.inc", "m2", "BOUNDARY", "no_witness")]
    assert logged[0]["witness"] == {"n": "3"} and logged[1]["witness"] is None
    assert (logged[2]["fate"], logged[2]["witness"], logged[2]["witness_text"]) == ("witness_inexpressible", None, "(3, 4)")
    assert logged[1]["witness_text"] is None  # no witness given: not the same as one that could not be expressed
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert ["calc.inc", "m1", "BOUNDARY", "n=3", "grounded_probe"] in report["survivors"]
    text = (out / "report.txt").read_text(encoding="utf-8")
    assert "calc.inc m2 (BOUNDARY) at none: no_witness" in text
    assert "calc.inc m3 (BOUNDARY) at arguments (3, 4): witness_inexpressible" in text


def test_the_span_s_gse_result_is_passed_to_the_reviewer(tmp_path):
    seen = []

    def reviewing(brief, span, obligation, *, num_predict, timeout, gse=None):
        seen.append(gse)
        return ReviewResult("reviewer", "confirmed", "it says so", REPLY)

    structured = gse_reader.GseResult("structured", ({"kind": "Conditional", "commitment": "committed"},), "1 proposition")
    tools = instruments(Script(DOUBLE + "\n" + INC), REQUIRED, review=reviewing, read_gse=lambda text, *, timeout: structured)
    (tmp_path / "brief.txt").write_text(BRIEF, encoding="utf-8")
    (tmp_path / "decls.py").write_text(DECLARATIONS, encoding="utf-8")
    cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module",
              MODULE, "--out", str(tmp_path / "out"), "--ceiling", "1000", "--authority", "operator", "--test-timeout", "5"],
             stdin=io.StringIO(), stdout=io.StringIO(), instruments=tools)
    assert seen and all(gse is structured for gse in seen)


def test_a_bad_bound_comment_refuses_to_start_naming_the_line(tmp_path, capsys):
    (tmp_path / "brief.txt").write_text(BRIEF, encoding="utf-8")
    (tmp_path / "decls.py").write_text("# bound: fast\n" + DECLARATIONS, encoding="utf-8")
    code = cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module",
                     MODULE, "--out", str(tmp_path / "out"), "--ceiling", "1000", "--authority", "operator"],
                    stdin=io.StringIO(), stdout=io.StringIO(), instruments=instruments(Script(DOUBLE + "\n" + INC), REQUIRED))
    assert code == 2 and "declarations line 1: unknown growth class 'fast'" in capsys.readouterr().err


# Authored performance bounds: the declarations' `# bound:` comments, measured on each accepted incumbent.

def bounded_run(tmp_path, measure):
    (tmp_path / "brief.txt").write_text(BRIEF, encoding="utf-8")
    (tmp_path / "decls.py").write_text(DECLARATIONS.replace("def inc(", "# bound: constant\ndef inc("), encoding="utf-8")
    out = tmp_path / "out"
    code = cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module",
                     MODULE, "--out", str(out), "--ceiling", "1000", "--authority", "operator", "--test-timeout", "5"],
                    stdin=io.StringIO(), stdout=io.StringIO(),
                    instruments=instruments(Script(DOUBLE + "\n" + INC), REQUIRED, measure=measure))
    return code, out


def measurements(out):
    return [e["payload"] for e in entries_of(out) if e["kind"] == "measurement"]


def test_a_bound_within_its_class_is_measured_on_the_incumbent_and_the_run_delivers(tmp_path):
    code, out = bounded_run(tmp_path, lambda bound, source, module, *, timeout: ("within_bound", "growth constant"))
    assert code == 0
    assert measurements(out)[0] == {"region": "calc.inc", "max_growth": "constant", "code": "within_bound", "detail": "growth constant"}
    assert "no input form" not in (out / "report.txt").read_text(encoding="utf-8")


def test_a_bound_that_is_exceeded_is_never_delivered(tmp_path):
    code, out = bounded_run(tmp_path, lambda bound, source, module, *, timeout: ("exceeds_bound", "growth linear"))
    assert code == 1 and (out / "calc.handed_back.py").exists() and not (out / "calc.py").exists()
    assert {m["code"] for m in measurements(out)} == {"exceeds_bound"}
    assert moves(out) == ["read", "construct", "repair", "repair", "hand_back"]  # the bound's step is repaired, never delivered


def test_an_unmeasured_bound_is_remeasured_once_and_then_a_named_residual_hands_back(tmp_path):
    code, out = bounded_run(tmp_path, lambda bound, source, module, *, timeout: ("unmeasured", "no ladder"))
    assert code == 1 and moves(out) == ["read", "construct", "remeasure", "hand_back"]
    assert [m["code"] for m in measurements(out)] == ["unmeasured", "unmeasured"]  # once on the incumbent, once by the remeasure
    reason = json.loads((out / "report.json").read_text(encoding="utf-8"))["reason"]
    assert "the authored bound at calc.inc (growth no larger than constant) is unmeasured after a remeasure" in reason


def test_a_brief_whose_function_takes_a_list_is_delivered(tmp_path):
    """A probe holding a list is unhashable: the run once faulted on it (exit 3)."""
    entries = {"total returns the sum of the numbers in items.": [("required", "calc.total", "result == sum(items)")]}
    code, out, _ = build(tmp_path, instruments(Script("def total(items: list[int]) -> int:\n    return sum(items)\n"), entries),
                         brief="total returns the sum of the numbers in items.",
                         declarations="def total(items: list[int]) -> int: ...\n")
    assert code == 0 and "fault" not in kinds(out)


# Form moves: each mechanism, carried out and gated on the observer's tests.

def smell(bank: str, family: str, region=("calc", "double")):
    return detective_banks.Vote(bank, region, "-1", family, "raw", "a smell")


def smelling_until(mark: str, *found):
    def votes(incumbent, candidate, module, *, behaviour_preserved, timeout):
        return () if mark in candidate else tuple(found)

    return votes


def test_a_lint_finding_the_linter_can_fix_is_fixed_by_the_linter_and_gated_on_the_tests(tmp_path):
    fixed = []

    def lint_fix(source, module):
        fixed.append(source)
        return source + "\n# linted\n"

    tools = instruments(Script(DOUBLE + "\n" + INC), REQUIRED, lint_fix=lint_fix,
                        votes=smelling_until("# linted", smell("lint surface", "lint_fix")),
                        lint_fixable=lambda source, module: frozenset({("calc", "double")}))
    code, out, _ = build(tmp_path, tools)
    assert code == 0 and moves(out) == ["read", "construct", "form_move", "deliver"]
    assert len(fixed) == 1 and "return n * 2" in fixed[0]
    assert (out / "calc.py").read_text(encoding="utf-8").endswith("# linted\n")


def test_a_lint_fix_that_breaks_a_test_is_rejected_repaired_and_the_unfinished_move_is_a_named_residual(tmp_path):
    tools = instruments(Script(DOUBLE + "\n" + INC), REQUIRED, lint_fix=lambda source, module: source.replace("n * 2", "n * 2 + 5"),
                        votes=smelling_until("never", smell("lint surface", "lint_fix")),
                        lint_fixable=lambda source, module: frozenset({("calc", "double")}))
    code, out, _ = build(tmp_path, tools)
    assert code == 0 and moves(out) == ["read", "construct", "form_move", "repair", "deliver"]
    delivered = (out / "calc.py").read_text(encoding="utf-8")
    assert "return n * 2" in delivered and "n * 2 + 5" not in delivered
    assert "unfinished form move: calc.double lint_fix" in json.loads((out / "report.json").read_text(encoding="utf-8"))["residuals"]


def test_a_form_move_that_changes_nothing_is_a_non_progress_move_and_the_form_budget_ends_it(tmp_path):
    tools = instruments(Script(DOUBLE + "\n" + INC), REQUIRED, lint_fix=lambda source, module: None,
                        votes=smelling_until("never", smell("lint surface", "lint_fix")),
                        lint_fixable=lambda source, module: frozenset({("calc", "double")}))
    code, out, _ = build(tmp_path, tools)
    assert code == 0 and moves(out).count("form_move") == 1
    assert "unfinished form move: calc.double lint_fix" in json.loads((out / "report.json").read_text(encoding="utf-8"))["residuals"]


def test_a_two_bank_extract_function_verdict_is_carried_out_by_detectives_transform_with_the_tests_as_pytest(tmp_path):
    seen = {}

    def decompose(source, module, region, test_source, *, deadline):
        seen.update(region=region, tests=test_source, deadline=deadline)
        return source + "\n# decomposed\n"

    tools = instruments(Script(DOUBLE + "\n" + INC), REQUIRED, decompose=decompose,
                        votes=smelling_until("# decomposed", smell("complexity", "extract_function"),
                                             smell("cohesion", "extract_function")))
    code, out, _ = build(tmp_path, tools, extra=("--authority", "operator", "--detective-deadline", "9"))
    assert code == 0 and moves(out) == ["read", "construct", "form_move", "deliver"]
    assert seen["region"] == ("calc", "double") and seen["deadline"] == 9.0 and "def test_0" in seen["tests"]


def test_a_rename_is_a_writer_request_that_shows_the_move_and_is_gated_on_the_tests(tmp_path):
    renamed = "def double(n: int) -> int:\n    # renamed\n    return n * 2\n"
    script = Script(DOUBLE + "\n" + INC, renamed)
    tools = instruments(script, REQUIRED, votes=smelling_until("# renamed", smell("naming", "rename")))
    code, out, _ = build(tmp_path, tools)
    assert code == 0 and moves(out) == ["read", "construct", "form_move", "deliver"]
    assert "Move:" in script.requests[1] and "rename" in script.requests[1]
    assert "# renamed" in (out / "calc.py").read_text(encoding="utf-8")


# The loop's own steps, called directly.

def started(tmp_path: Path, tools: run.Instruments, *, brief: str = BRIEF, stdin: str = "") -> run.Run:
    from uroboros import brief as brief_module

    options = run.Options(MODULE, "operator", budget.Ceiling(1000, "flag"), 5.0, 5.0, 5.0, False)
    intake = brief_module.read_brief(brief, MODULE, DECLARATIONS)
    return run.Run(intake, DECLARATIONS, options, tools, record.open_record(tmp_path / "rec"), io.StringIO(stdin), io.StringIO())


def written(source_double: str, source_inc: str) -> str:
    return source_double + "\n\n" + source_inc


def settle_incumbent(r: run.Run, source: str, kind: str = "construct"):
    """The source as the first candidate, observed on the enrolled tests and accepted."""
    from uroboros import next_move
    from uroboros.state import Candidate

    current = run.assemble(r)
    tests = next_move.tests_for(current)
    seen = observer.observe(source, MODULE, tests, r.brief, timeout=5.0)
    candidate = Candidate(source, run._digest_of(source), (), run._attempt("admitted", seen), tuple(seen), (), (), ())
    r.attempt = dataclasses.replace(next_move.next_move(current), kind=kind)
    r.enforcement = None
    run._settle(r, candidate)
    return tests


def after_an_edit_that_gained_and_lost(tmp_path: Path, tools: run.Instruments):
    """A run whose incumbent has double right and inc wrong, and whose candidate has double wrong and inc right."""
    from uroboros import next_move
    from uroboros.state import Candidate

    r = started(tmp_path, tools)
    run._read(r, run.assemble(r), dataclasses.replace(next_move.next_move(run.assemble(r)), spans=("s1", "s2")))
    tests = settle_incumbent(r, written(DOUBLE, "def inc(n: int) -> int:\n    return n + 2\n"))
    edit = written("def double(n: int) -> int:\n    return n * 2 + 9\n", INC)
    seen = tuple(tools.observe(edit, MODULE, tests, r.brief, timeout=5.0))
    candidate = Candidate(edit, run._digest_of(edit), (), run._attempt("admitted", seen), seen, (), (), ())
    r.attempt = next_move.Move("repair", (), None, (), (), (), (), (), (), None, None, ())
    run._settle(r, candidate)
    return r, edit


def test_isolate_keeps_the_part_of_an_edit_that_gained_and_drops_the_part_that_lost(tmp_path):
    from uroboros import next_move

    r, _ = after_an_edit_that_gained_and_lost(tmp_path, instruments(Script(DOUBLE), REQUIRED))
    current = run.assemble(r)
    move = next_move.next_move(current)
    assert move.kind == "isolate"
    assert run._EXECUTORS[move.kind](r, current, move) is None
    assert r.incumbent is not None and "return n + 1" in r.incumbent.source and "return n * 2" in r.incumbent.source
    assert r.candidate is None and r.transition is None


def test_isolate_with_no_experiment_that_gains_without_losing_drops_the_transition_and_excludes_what_the_edit_changed(tmp_path):
    from uroboros import next_move

    def joint(source, module, tests, brief, *, timeout):
        found = observer.observe(source, module, tests, brief, timeout=timeout)
        both = "n * 2 + 9" in source and "n + 1" in source
        code = observer.PASSED if both else observer.CONTRADICTED
        return tuple(dataclasses.replace(o, code=code) if o.obligation_id == "s2.1" else o for o in found)

    r, edit = after_an_edit_that_gained_and_lost(tmp_path, instruments(Script(DOUBLE), REQUIRED, observe=joint))
    current = run.assemble(r)
    move = next_move.next_move(current)
    assert move.kind == "isolate"
    assert run._EXECUTORS[move.kind](r, current, move) is None
    assert r.transition is None and r.candidate is not None and r.candidate.source == edit
    held = " ".join(text for _key, text in r.excluded)
    assert "n * 2 + 9" in held and "n + 1" in held
    assert next_move.next_move(run.assemble(r)).kind == "repair"


# The answers' replacement.

def test_a_rival_s_letter_replaces_the_target_obligation_with_the_rival_known_and_attributed(tmp_path):
    from uroboros import next_move

    entries = {**REQUIRED, **OPEN}
    brief = BRIEF + " The sign of inc's result is left open."
    r = started(tmp_path, instruments(Script(DOUBLE), entries), brief=brief, stdin="B\n")
    run._read(r, run.assemble(r), dataclasses.replace(next_move.next_move(run.assemble(r)), spans=("s1", "s2", "s3")))
    before = {ob.id: ob for ob in run.assemble(r).obligations}
    current = run.assemble(r)
    move = next_move.next_move(current)
    assert move.kind == "ask" and move.question is not None
    assert run._ask(r, current, move) is None
    after = {ob.id: ob for ob in run.assemble(r).obligations}
    assert after["s3.1"].body != before["s3.1"].body
    assert after["s3.1"].status == "known" and after["s3.1"].provenance.authority == "operator"
    assert after["s3.1"].provenance.span == before["s3.1"].provenance.span
    assert after["s1.1"] == before["s1.1"] and after["s2.1"] == before["s2.1"]


def test_letter_a_settles_an_open_target_as_required_known_with_the_run_s_authority(tmp_path):
    from uroboros import next_move

    entries = {**REQUIRED, **OPEN}
    brief = BRIEF + " The sign of inc's result is left open."
    r = started(tmp_path, instruments(Script(DOUBLE), entries), brief=brief, stdin="A\n")
    run._read(r, run.assemble(r), dataclasses.replace(next_move.next_move(run.assemble(r)), spans=("s1", "s2", "s3")))
    before = {ob.id: ob for ob in run.assemble(r).obligations}
    current = run.assemble(r)
    assert run._ask(r, current, next_move.next_move(current)) is None
    after = {ob.id: ob for ob in run.assemble(r).obligations}
    assert before["s3.1"].sign == "open" and after["s3.1"].sign == "required" and after["s3.1"].body == before["s3.1"].body
    assert after["s3.1"].status == "known" and after["s3.1"].provenance.authority == "operator"
    assert after["s2.1"] == before["s2.1"]


def test_a_question_answered_and_asked_again_with_the_same_words_hands_back_naming_it(tmp_path):
    from uroboros import next_move

    entries = {**REQUIRED, **OPEN}
    brief = BRIEF + " The sign of inc's result is left open."
    r = started(tmp_path, instruments(Script(DOUBLE), entries), brief=brief, stdin="A\n")
    run._read(r, run.assemble(r), dataclasses.replace(next_move.next_move(run.assemble(r)), spans=("s1", "s2", "s3")))
    current = run.assemble(r)
    move = next_move.next_move(current)
    assert run._ask(r, current, move) is None
    again = run._ask(r, current, move)
    assert again is not None and again.outcome == "handed_back" and "already answered" in again.reason


def test_an_ask_with_no_question_prints_its_text_and_hands_back_with_it(tmp_path):
    from uroboros import next_move

    r = started(tmp_path, instruments(Script(DOUBLE), REQUIRED))
    move = next_move.Move("ask", (), None, (), (), (), (), ("the brief conflicts at f(n=1)",), ("s1",), None, None, ())
    done = run._ask(r, run.assemble(r), move)
    assert done is not None and done.reason == "the brief conflicts at f(n=1)"
    assert "the brief conflicts at f(n=1)" in cast(io.StringIO, r.stdout).getvalue()


def test_the_reply_allowance_follows_the_opened_slots_and_their_checks_not_the_context_or_the_exclusions(tmp_path):
    from uroboros import next_move

    r = started(tmp_path, instruments(Script(DOUBLE), REQUIRED))
    run._read(r, run.assemble(r), dataclasses.replace(next_move.next_move(run.assemble(r)), spans=("s1", "s2")))
    move = next_move.next_move(run.assemble(r))
    plain = run._slots_allowance(move, r.options.module, r.brief)
    excluded = dataclasses.replace(move, exclusions=("def double(n: int) -> int:\n    return n * 2 + 1",) * 5,
                                   context=("def other(n: int) -> int:\n    return n\n" * 20,))
    assert plain == run._slots_allowance(excluded, r.options.module, r.brief)
    one = dataclasses.replace(move, slots=move.slots[:1])
    assert run._slots_allowance(one, r.options.module, r.brief) < plain


# Tests the incumbent has not run.

def test_the_incumbent_is_observed_on_a_test_enrolled_after_it_was_accepted(tmp_path):
    from uroboros import next_move

    r = started(tmp_path, instruments(Script(DOUBLE), REQUIRED))
    # s2 ("inc returns n plus one") is attributed to the unit of `double` by gse_code.chosen_callable (no callable reads it), and a unit
    # is due only when each span attributed to it is read or its abstention confirmed (2026-12-06, after the 2C acceptance): s2 starts
    # as a confirmed abstention, so s1's unit is confirmed first; the read of s2 below replaces it.
    r.readings["s2"] = SpanReading("s2", None, (), (), None, rung="reader", abstention=ReviewResult("reviewer", "confirmed", "", REPLY),
                                   code_reading=gse_code.Reading("non_bearing", (), (), (), (), {}))
    run._read(r, run.assemble(r), dataclasses.replace(next_move.next_move(run.assemble(r)), spans=("s1",)))
    settle_incumbent(r, written(DOUBLE, "def inc(n: int) -> int:\n    return n\n"))
    assert r.incumbent is not None and r.incumbent.observations
    run._read(r, run.assemble(r), dataclasses.replace(next_move.next_move(run.assemble(r)), spans=("s2",)))
    current = run._ready(r)
    seen = {o.test_id for o in r.incumbent.observations}
    assert {t.id for t in next_move.tests_for(current)} <= seen
    assert any(o.code == observer.CONTRADICTED and o.obligation_id == "s2.1" for o in r.incumbent.observations)


# A reply that is incomplete or only partly admitted.

def test_an_incomplete_reply_narrows_the_slot_and_the_slots_still_unwritten_are_asked_for_next(tmp_path):
    triple = "def triple(n: int) -> int:\n    return n * 3\n"
    script = Script(DOUBLE, INC + "\n" + triple)
    calls = []

    def chat(messages, **kwargs):
        calls.append(messages[-1]["content"])
        if len(calls) == 1:
            return dataclasses.replace(REPLY, code="reply_incomplete", done_reason="length", text="def dou")
        return script.chat(messages, **kwargs)

    entries = {**REQUIRED, "triple returns three times n.": [("required", "calc.triple", "result == n * 3")]}
    declarations = DECLARATIONS + "def triple(n: int) -> int: ...\n"
    tools = instruments(script, entries, write=functools.partial(writer.write, chat=chat))
    code, out, _ = build(tmp_path, tools, brief=BRIEF + " triple returns three times n.", declarations=declarations)
    assert code == 0 and moves(out) == ["read", "construct", "reconstruct", "reconstruct", "deliver"]
    narrowed = calls[1].split("Checks:")[0]
    assert "def double(n: int) -> int: ..." in narrowed and "def inc(n: int) -> int: ..." not in narrowed
    rest = calls[2].split("Checks:")[0]
    assert "def inc(n: int) -> int: ..." in rest and "def triple(n: int) -> int: ..." in rest
    assert (out / "calc.py").read_text(encoding="utf-8").count("def ") == 3


def test_a_first_compiled_attempt_after_a_refusal_is_a_step_up_the_ladder_and_so_progress(tmp_path):
    wrong = "def double(n: int) -> int:\n    return n * 2 + 1\n\ndef inc(n: int) -> int:\n    return n + 5\n"
    script = Script("def broken(:\n", wrong, DOUBLE + "\n" + INC)
    code, out, _ = build(tmp_path, instruments(script, REQUIRED))
    assert moves(out)[:4] == ["read", "construct", "reconstruct", "repair"]


def incomplete_first(script: Script, times: int = 1):
    calls = []

    def chat(messages, **kwargs):
        calls.append(1)
        if len(calls) <= times:
            return dataclasses.replace(REPLY, code="reply_incomplete", done_reason="length", text="def dou")
        return script.chat(messages, **kwargs)

    return functools.partial(writer.write, chat=chat)


def test_an_incomplete_reply_is_narrowing_not_an_attempt_so_two_functions_still_reach_delivery(tmp_path):
    script = Script(DOUBLE, INC)
    code, out, _ = build(tmp_path, instruments(script, REQUIRED, write=incomplete_first(script)))
    assert code == 0 and moves(out) == ["read", "construct", "reconstruct", "reconstruct", "deliver"]


def test_an_incomplete_reply_for_a_single_slot_has_nothing_left_to_narrow_and_counts_as_non_progress(tmp_path):
    script = Script(DOUBLE, INC)
    code, out, _ = build(tmp_path, instruments(script, REQUIRED, write=incomplete_first(script, times=9)))
    assert code == 1
    assert "repeated request with nothing new to exclude" in json.loads((out / "report.json").read_text(encoding="utf-8"))["reason"]


def test_an_attempt_that_admits_a_slot_not_admitted_before_is_progress_even_though_nothing_is_observed_yet(tmp_path):
    script = Script("def broken(:\n", DOUBLE, INC)
    code, out, _ = build(tmp_path, instruments(script, REQUIRED))
    assert code == 0 and moves(out) == ["read", "construct", "reconstruct", "reconstruct", "deliver"]
    assert len([e for e in entries_of(out) if e["kind"] == "observation" and e["payload"]["obligation_id"] == "s1.1"]) == 1


def test_a_slot_the_compiler_admitted_is_kept_while_the_refused_one_is_asked_for_again(tmp_path):
    script = Script(DOUBLE, INC)
    code, out, _ = build(tmp_path, instruments(script, REQUIRED))
    assert code == 0 and moves(out) == ["read", "construct", "reconstruct", "deliver"]
    again = script.requests[1]
    assert "Refused:" in again and "calc.inc" in again
    assert "def inc(n: int) -> int: ..." in again.split("Checks:")[0]
    assert "return n * 2" in again and "Do not write" not in again
    assert (out / "calc.py").read_text(encoding="utf-8").count("def ") == 2


# Detective's grounded probes and residuals.

def test_a_grounded_probe_enrols_a_test_the_accepted_incumbent_is_then_observed_on(tmp_path):
    from uroboros import separators

    probe = separators.Probe(("calc", "inc"), (("n", 7),), "expression", ())
    tools = instruments(Script(DOUBLE + "\n" + INC), REQUIRED, grounded=lambda *args, **kwargs: ((probe,), (), ()))
    (tmp_path / "brief.txt").write_text(BRIEF, encoding="utf-8")
    (tmp_path / "decls.py").write_text(DECLARATIONS, encoding="utf-8")
    out = tmp_path / "out"
    code = cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module",
                     MODULE, "--out", str(out), "--ceiling", "1000", "--authority", "operator", "--test-timeout", "5"],
                    stdin=io.StringIO(), stdout=io.StringIO(), instruments=tools)
    assert code == 0
    seen = [e["payload"] for e in entries_of(out) if e["kind"] == "observation"]
    on_inc = [o for o in seen if o["obligation_id"] == "s2.1"]
    assert len(on_inc) == 2 and any(o["events"][0]["value"] == 8 and o["code"] == "passed" for o in on_inc)


def residual_run(tmp_path, original: str, mutant: str, stdin: str, entries=REQUIRED, brief=BRIEF, texts=None):
    from uroboros import separators

    probe = separators.Probe(("calc", "inc"), (("n", 7),), "expression", ())
    residual = detective_adapter.Residual(("calc", "inc"), probe, original, mutant)
    given = []

    def grounded(*args, **kwargs):
        if given:
            return (), (), ()
        given.append(1)
        return (), (residual,), ()

    tools = instruments(Script(*(texts or (DOUBLE + "\n" + INC,))), entries, grounded=grounded)
    (tmp_path / "brief.txt").write_text(brief, encoding="utf-8")
    (tmp_path / "decls.py").write_text(DECLARATIONS, encoding="utf-8")
    out = tmp_path / "out"
    stdout = io.StringIO()
    code = cli.main(["build", "--brief", str(tmp_path / "brief.txt"), "--declarations", str(tmp_path / "decls.py"), "--module",
                     MODULE, "--out", str(out), "--ceiling", "1000", "--authority", "operator", "--test-timeout", "5"],
                    stdin=io.StringIO(stdin), stdout=stdout, instruments=tools)
    return code, out, stdout.getvalue()


def test_a_survivor_where_no_obligation_speaks_is_a_question_and_the_answer_adds_a_known_obligation(tmp_path):
    code, out, stdout = residual_run(tmp_path, "8", "9", "A\n")
    assert code == 0 and "calc.inc(n=7)" in stdout and "A: 8" in stdout and "B: 9" in stdout
    answer = [e["payload"] for e in entries_of(out) if e["kind"] == "answer"][0]
    assert answer["authority"] == "operator" and answer["letter"] == "A" and answer["choice"] == "8"
    seen = [e["payload"] for e in entries_of(out) if e["kind"] == "observation" and e["payload"]["obligation_id"] == "q1.1"]
    assert seen and all(o["code"] == "passed" for o in seen)


def test_the_mutant_s_outcome_chosen_is_tested_at_the_witness_input_and_the_incumbent_that_differs_is_repaired(tmp_path):
    only_double = {"double returns twice n.": REQUIRED["double returns twice n."]}
    fixed = "def inc(n: int) -> int:\n    return 9 if n == 7 else n + 1\n"
    code, out, _ = residual_run(tmp_path, "8", "9", "B\n", entries=only_double, brief="double returns twice n.",
                                texts=(DOUBLE + "\n" + INC, fixed))
    seen = [e["payload"] for e in entries_of(out) if e["kind"] == "observation" and e["payload"]["obligation_id"] == "q1.1"]
    assert any(o["code"] == "contradicted" and o["events"][0]["value"] == 8 for o in seen)
    assert code == 0 and "repair" in moves(out)
    assert "9 if n == 7" in (out / "calc.py").read_text(encoding="utf-8")


def test_the_candidate_s_outcome_chosen_is_tested_at_the_witness_input_and_passes(tmp_path):
    code, out, _ = residual_run(tmp_path, "8", "9", "A\n")
    seen = [e["payload"] for e in entries_of(out) if e["kind"] == "observation" and e["payload"]["obligation_id"] == "q1.1"]
    assert code == 0 and any(o["code"] == "passed" and o["events"][0]["value"] == 8 for o in seen)


def test_a_mutant_outcome_chosen_that_is_not_a_literal_is_a_hand_back_naming_it(tmp_path):
    code, out, _ = residual_run(tmp_path, "8", "<object object at 0x1>", "B\n")
    assert code == 1
    assert "<object object at 0x1> does not round-trip as a literal" in json.loads(
        (out / "report.json").read_text(encoding="utf-8"))["reason"]


def test_a_candidate_outcome_chosen_that_is_not_a_literal_is_recorded_resolved_by_the_person_a_named_residual_and_the_run_goes_on(tmp_path):
    code, out, _ = residual_run(tmp_path, "<object object at 0x1>", "9", "A\n")
    saved = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert code == 0
    assert [e["payload"]["letter"] for e in entries_of(out) if e["kind"] == "answer"] == ["A"]
    assert "calc.inc at n=7: the chosen behaviour (the candidate's) is not expressible as an obligation" in saved["residuals"]
    assert any(row[-1] == "resolved_by_person" and row[0] == "calc.inc" for row in saved["survivors"])


# jsonable.

def test_jsonable_turns_sets_dataclasses_non_finite_floats_and_unknown_objects_into_json():
    probe = run.separators.Probe(("calc", "f"), (("xs", frozenset({2, 1})),), "expression", ())
    text = json.dumps(run.jsonable({"p": probe, "f": float("nan"), "o": object, "s": {3, 1}}), sort_keys=True)
    loaded = json.loads(text)
    assert loaded["p"]["assignment"] == [["xs", [1, 2]]]
    assert loaded["f"] == "nan" and loaded["s"] == [1, 3] and loaded["o"].startswith("<class")


def test_a_record_refuses_nothing_the_loop_writes(tmp_path):
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED))
    assert code == 0
    for entry in entries_of(out):
        assert entry["kind"] in record.KINDS


REASON = "REVIEWER-REASON-SENTINEL: the body reads the wrong way round"


def _reading(brief, entries: tuple[Entry, ...], verdicts: tuple) -> SpanReading:
    checked = tuple(checker.check(entry, brief, number) for number, entry in enumerate(entries, start=1))
    reader_result = ReaderResult("reader", "proposed", entries, REPLY)
    return SpanReading(brief.spans[0].id, reader_result, checked, verdicts, None)


def test_a_re_read_is_shown_each_refusal_with_its_detail_and_each_dissent_without_its_reason():
    brief = read_brief(BRIEF, MODULE, DECLARATIONS)
    good = Entry(brief.spans[0].id, "required", "calc.double", None, "expr", "result == n * 2", None)
    bad = Entry(brief.spans[0].id, "required", "calc.double", None, "expr", "result == n +", None)
    reading = _reading(brief, (good, bad), (ReviewResult("reviewer", "dissent", REASON, REPLY),))
    lines = run._previous_lines(reading)
    assert len(lines) == 2
    refused = checker.check(bad, brief, 2)
    assert lines[0] == f"result == n + — refused: {refused.code}: {refused.detail}"
    assert lines[1].startswith("sign: required; scope: calc.double; body:")
    assert lines[1].endswith("— an independent check found that this does not say what the sentence says")
    assert REASON not in "\n".join(lines)


def test_a_reviewer_who_abstained_or_confirmed_adds_no_line_to_a_re_read():
    brief = read_brief(BRIEF, MODULE, DECLARATIONS)
    good = Entry(brief.spans[0].id, "required", "calc.double", None, "expr", "result == n * 2", None)
    for code in ("confirmed", "abstained"):
        reading = _reading(brief, (good,), (ReviewResult("reviewer", code, REASON, REPLY),))
        assert run._previous_lines(reading) == ()


def test_a_first_read_passes_no_previous_and_a_second_read_passes_the_refusals(monkeypatch):
    monkeypatch.setattr(run, "_log", lambda *args, **kwargs: None)
    brief = read_brief(BRIEF, MODULE, DECLARATIONS)
    span = brief.spans[0]
    passed: list[tuple[str, ...]] = []

    def propose(brief, span, *, num_predict, timeout, previous=()):
        passed.append(previous)
        entries = (Entry(span.id, "required", "calc.double", None, "expr", "result == n +", None),) if len(passed) == 1 else ()
        return ReaderResult("reader", "proposed" if entries else "abstained", entries, REPLY)

    tools = instruments(Script(DOUBLE), {}, propose=propose)
    state = run.Run(brief=brief, declarations_source=DECLARATIONS,
                    options=run.Options(module=MODULE, authority="operator", ceiling=cast(budget.Ceiling, None), model_timeout=5.0,
                                        test_timeout=5.0, detective_deadline=5.0, detective=False),
                    instruments=tools, record=cast(record.Record, None), stdin=io.StringIO(), stdout=io.StringIO())
    run._read_span(state, span)
    run._read_span(state, span)
    assert passed[0] == ()
    assert len(passed[1]) == 1 and "— refused: syntax:" in passed[1][0]


# A class that declares no __init__.

STACK_DECLARATIONS = "class Stack:\n    def push(self, item: int) -> None: ...\n    def pop(self) -> int: ...\n"
STACK_BRIEF = "After push(1) a pop returns 1. A pop on an empty stack raises IndexError."
STACK_ENTRIES = {
    "After push(1) a pop returns 1.": [("required", "calc.Stack", "history", "s = Stack()\ns.push(1)\nassert s.pop() == 1")],
    "A pop on an empty stack raises IndexError.": [("required", "calc.Stack", "history",
                                                    "s = Stack()\nwith raises(IndexError):\n    s.pop()")],
}
STACK = ("class Stack:\n    def __init__(self) -> None:\n        self.items = []\n\n"
         "    def push(self, item: int) -> None:\n        self.items.append(item)\n\n"
         "    def pop(self) -> int:\n        return self.items.pop()\n")


def test_a_class_with_no_init_gets_an_init_slot_when_a_method_is_opened_and_its_writer_def_delivers(tmp_path):
    script = Script(STACK)
    tools = instruments(script, {}, propose=fake_propose_forms(STACK_ENTRIES))
    code, out, _ = build(tmp_path, tools, brief=STACK_BRIEF, declarations=STACK_DECLARATIONS)
    assert code == 0
    first = script.requests[0]
    assert "def __init__(self) -> None: ..." in first
    assert "self.items = []" in (out / "calc.py").read_text(encoding="utf-8")


def test_a_writer_init_with_no_return_annotation_is_admitted_for_the_synthetic_slot_and_delivers(tmp_path):
    script = Script(STACK.replace("def __init__(self) -> None:", "def __init__(self):"))
    tools = instruments(script, {}, propose=fake_propose_forms(STACK_ENTRIES))
    code, out, _ = build(tmp_path, tools, brief=STACK_BRIEF, declarations=STACK_DECLARATIONS)
    assert code == 0 and len(script.requests) == 1
    assert "def __init__(self):" in (out / "calc.py").read_text(encoding="utf-8")


def test_a_repair_of_one_method_opens_the_init_of_its_class_too(tmp_path):
    broken = STACK.replace("return self.items.pop()", "return 0")
    script = Script(broken, STACK)
    tools = instruments(script, {}, propose=fake_propose_forms(STACK_ENTRIES))
    code, out, _ = build(tmp_path, tools, brief=STACK_BRIEF, declarations=STACK_DECLARATIONS)
    assert code == 0 and len(script.requests) == 2
    assert "def __init__(self) -> None:" in script.requests[1].split("Checks:")[0]


# The reading budget counts re-reads.

def test_a_one_span_brief_whose_first_reading_is_refused_gets_one_re_read_before_the_span_goes_to_ask(tmp_path):
    first = {"double returns twice n.": [("required", "calc.nowhere", "result == n * 2")]}
    second = {"double returns twice n.": [("required", "calc.double", "result == n * 2")]}
    calls: list[int] = []

    def propose(brief, span, *, num_predict, timeout, previous=()):
        calls.append(1)
        return fake_propose(first if len(calls) == 1 else second)(brief, span, num_predict=num_predict, timeout=timeout)

    tools = instruments(Script(DOUBLE + "\n" + INC), {}, propose=propose)
    code, out, _ = build(tmp_path, tools, brief="double returns twice n.")
    assert code == 0 and len(calls) == 2
    assert moves(out) == ["read", "read", "construct", "deliver"]


def test_a_span_that_stays_refused_after_its_one_re_read_goes_to_ask(tmp_path):
    bad = {"double returns twice n.": [("required", "calc.nowhere", "result == n * 2")]}
    calls: list[int] = []

    def propose(brief, span, *, num_predict, timeout, previous=()):
        calls.append(1)
        return fake_propose(bad)(brief, span, num_predict=num_predict, timeout=timeout)

    code, out, _ = build(tmp_path, instruments(Script(DOUBLE), {}, propose=propose), brief="double returns twice n.")
    assert code == 1 and len(calls) == 2 and moves(out) == ["read", "read", "ask"]


# The question reaches the reader of the output before the run waits for the answer.

class Watching(io.StringIO):
    """A stream that records, in order, what was flushed and what was read from the paired input."""

    def __init__(self, events: list):
        super().__init__()
        self.events = events

    def flush(self):
        self.events.append(("flush", self.getvalue()))
        super().flush()


class Reading(io.StringIO):
    def __init__(self, text: str, events: list):
        super().__init__(text)
        self.events = events

    def readline(self, *args):
        self.events.append(("read", None))
        return super().readline(*args)


def test_the_question_and_the_invalid_letter_line_are_flushed_before_stdin_is_read(tmp_path):
    from uroboros import questions

    events: list = []
    r = started(tmp_path, instruments(Script(DOUBLE), REQUIRED))
    r.stdout, r.stdin = Watching(events), Reading("x\nA\n", events)
    question = cast(questions.Question, type("Q", (), {"letters": ()})())
    assert run._letter(r, "Which do you want: A?", question) == "A"
    kinds_in_order = [kind for kind, _ in events]
    assert kinds_in_order == ["flush", "read", "flush", "flush", "read"]
    assert "Which do you want" in events[0][1] and "is not one of" in events[3][1]


def test_an_ask_with_no_question_is_flushed_too(tmp_path):
    events: list = []
    r = started(tmp_path, instruments(Script(DOUBLE), REQUIRED))
    r.stdout = Watching(events)
    move = dataclasses.replace(next_move_move(), residuals=("a conflict",))
    run._ask(r, run.assemble(r), move)
    assert events and events[0][0] == "flush" and "a conflict" in events[0][1]


def next_move_move():
    from uroboros import next_move

    return next_move.Move("ask", (), None, (), (), (), (), (), (), None, None, ())


# Starting from existing code (--from): the file is admitted against the declarations and becomes the incumbent before the
# first move (Phase 2S, unit 10). Its obligations are protected by the per-history comparator, as any incumbent's are.

def seeded(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "seed.py"
    path.write_text(text, encoding="utf-8")
    return path


def from_flag(path: Path) -> tuple[str, ...]:
    return ("--authority", "operator", "--from", str(path))


def test_the_help_lists_from(capsys):
    cli.main(["build", "--help"])
    assert "--from" in capsys.readouterr().out


def test_from_a_file_that_does_not_parse_is_exit_2_and_names_the_path(tmp_path, capsys):
    seed = seeded(tmp_path, "def double(n:\n")
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE), REQUIRED), extra=from_flag(seed))
    assert code == 2 and not out.exists()
    err = capsys.readouterr().err
    assert str(seed) in err and "--from" in err


def test_from_a_missing_file_is_exit_2_and_names_the_path(tmp_path, capsys):
    missing = tmp_path / "none.py"
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE), REQUIRED), extra=from_flag(missing))
    assert code == 2 and not out.exists()
    assert str(missing) in capsys.readouterr().err


def test_from_a_source_that_passes_every_obligation_is_delivered_as_its_own_bytes_and_the_writer_is_never_called(tmp_path):
    text = DOUBLE + "\n" + INC
    script = Script(DOUBLE)
    code, out, _ = build(tmp_path, instruments(script, REQUIRED), extra=from_flag(seeded(tmp_path, text)))
    assert code == 0
    assert (out / "calc.py").read_bytes() == text.encode("utf-8")
    assert script.requests == []
    assert moves(out)[-1] == "deliver" and "construct" not in moves(out)


def test_from_a_source_that_violates_an_obligation_is_repaired_and_the_request_holds_the_violated_test(tmp_path):
    wrong = "def double(n: int) -> int:\n    return n * 2 + 1\n"
    script = Script(DOUBLE)
    code, out, _ = build(tmp_path, instruments(script, REQUIRED), extra=from_flag(seeded(tmp_path, wrong + "\n" + INC)))
    assert code == 0
    assert moves(out) == ["read", "repair", "deliver"]
    assert "n * 2 + 1" in script.requests[0]
    assert "return n * 2" in (out / "calc.py").read_text(encoding="utf-8")


def test_the_header_records_the_digest_of_the_start_file_and_null_without_from(tmp_path):
    text = DOUBLE + "\n" + INC
    seed = seeded(tmp_path, text)
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE), REQUIRED), extra=from_flag(seed))
    assert code == 0
    header = json.loads((out / "episode" / "episode.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert header["start_from"] == hashlib.sha256(text.encode("utf-8")).hexdigest()
    assert [e["payload"] for e in entries_of(out) if e["kind"] == "start_from"] == [
        {"digest": hashlib.sha256(text.encode("utf-8")).hexdigest(), "bytes": len(text.encode("utf-8"))}]


def test_the_header_start_from_is_null_without_from(tmp_path):
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED))
    assert code == 0
    header = json.loads((out / "episode" / "episode.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert header["start_from"] is None
    assert not [e for e in entries_of(out) if e["kind"] == "start_from"]


# A reader's abstention is a proposal the reviewer checks (the lead's decision; Rohan, 2026-12-05: "anything that the small agent
# does should be checked").

DESCRIPTIVE = BRIEF + " Both are plain functions."
DESCRIPTIVE_SENTENCE = "Both are plain functions."
SENTINEL = "ABSTENTION-REASON-SENTINEL: this sentence says the functions must be pure"
FACT = "an independent check found that this sentence does state a requirement"


def test_a_confirmed_abstention_settles_its_span_and_a_descriptive_sentence_does_not_stop_the_build(tmp_path):
    asked: list[str] = []

    def confirm(brief, span, *, num_predict, timeout):
        asked.append(span.text)
        return ReviewResult("reviewer", "confirmed", "It states nothing the code must do.", REPLY)

    code, out, stdout = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED, review_abstention=confirm),
                              brief=DESCRIPTIVE)
    assert code == 0 and "delivered" in stdout
    assert asked == [DESCRIPTIVE_SENTENCE]
    report = (out / "report.txt").read_text(encoding="utf-8")
    assert "settled: states no requirement" in report
    assert DESCRIPTIVE_SENTENCE in report and "It states nothing the code must do." in report
    saved = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert saved["settled_spans"] == [["s3", DESCRIPTIVE_SENTENCE, "It states nothing the code must do."]]
    reply = next(e for e in entries_of(out) if e["kind"] == "reply" and e["payload"]["span"] == "s3" and e["payload"]["source"] == "reader")
    assert reply["payload"]["abstention"] == ["reviewer", "confirmed", "It states nothing the code must do."]


def test_a_dissent_from_an_abstention_reads_the_span_again_shown_the_fact_and_never_the_reason(tmp_path):
    passed: list[tuple[str, ...]] = []
    verdicts = iter([ReviewResult("reviewer", "dissent", SENTINEL, REPLY), ReviewResult("reviewer", "confirmed", "", REPLY)])

    def propose(brief, span, *, num_predict, timeout, previous=()):
        if span.text == DESCRIPTIVE_SENTENCE:
            passed.append(previous)
        found = tuple(Entry(span.id, sign, scope, None, "expr", body, None) for sign, scope, body in REQUIRED.get(span.text, ()))
        return ReaderResult("reader", "proposed" if found else "abstained", found, REPLY)

    code, out, stdout = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), {}, propose=propose,
                                                    review_abstention=lambda brief, span, *, num_predict, timeout: next(verdicts)),
                              brief=DESCRIPTIVE)
    assert code == 0, stdout
    assert passed == [(), (FACT,)]
    assert SENTINEL not in "\n".join(line for previous in passed for line in previous)


def test_the_re_read_of_a_dissented_abstention_is_shown_the_fact_alone():
    brief = read_brief(BRIEF, MODULE, DECLARATIONS)
    abstained = SpanReading(brief.spans[0].id, ReaderResult("reader", "abstained", (), REPLY), (), (), None,
                            ReviewResult("reviewer", "dissent", SENTINEL, REPLY))
    assert run._previous_lines(abstained) == (FACT,)
    for code in ("confirmed", "abstained"):
        quiet = dataclasses.replace(abstained, abstention=ReviewResult("reviewer", code, SENTINEL, REPLY))
        assert run._previous_lines(quiet) == ()


# The reply outside its slot defs is checked, never dropped silently (the lead's decision; Rohan, 2026-12-05: "anything that the
# small agent does should be checked").

HELPER_FIRST = "def _twice(n: int) -> int:\n    return n * 2\n\ndef double(n: int) -> int:\n    return _twice(n)\n\n" + INC
HELPER_UNUSED = "def _unused(n: int) -> int:\n    return n\n\n" + DOUBLE + "\n" + INC
USES_MATH = "import math\n\ndef double(n: int) -> int:\n    return math.floor(n * 2)\n\n" + INC
TWO_DEFS = "def double(n: int) -> int:\n    return n + n\n\ndef double(n: int) -> int:\n    return n * 2\n\n" + INC


def test_a_def_that_calls_a_helper_defined_outside_its_slot_is_refused_and_the_next_request_says_why(tmp_path):
    script = Script(HELPER_FIRST, DOUBLE + "\n" + INC)
    code, out, stdout = build(tmp_path, instruments(script, REQUIRED))
    assert code == 0, stdout
    assert len(script.requests) == 2
    assert "Refused:\ncalc.double: `_twice` is defined outside the slot" in script.requests[1]
    assert "_twice" not in (out / "calc.py").read_text(encoding="utf-8")


def test_a_standard_library_import_outside_the_def_is_grafted_at_the_top_and_the_build_passes(tmp_path):
    script = Script(USES_MATH)
    code, out, stdout = build(tmp_path, instruments(script, REQUIRED))
    assert code == 0, stdout
    delivered = (out / "calc.py").read_text(encoding="utf-8")
    assert delivered.startswith("import math\n") and "math.floor(n * 2)" in delivered and delivered.count("import math") == 1
    outside = [e["payload"] for e in entries_of(out) if e["kind"] == "outside"]
    assert outside and outside[0]["imports"] == ["import math"] and outside[0]["dropped"] == []


def test_two_defs_for_one_slot_are_refused_and_the_next_request_says_so(tmp_path):
    script = Script(TWO_DEFS, DOUBLE + "\n" + INC)
    code, out, stdout = build(tmp_path, instruments(script, REQUIRED))
    assert code == 0, stdout
    assert "calc.double: two definitions of calc.double" in script.requests[1]


def test_a_helper_no_def_uses_is_dropped_and_recorded_and_the_build_goes_on(tmp_path):
    script = Script(HELPER_UNUSED)
    code, out, stdout = build(tmp_path, instruments(script, REQUIRED))
    assert code == 0, stdout
    assert "_unused" not in (out / "calc.py").read_text(encoding="utf-8")
    outside = [e["payload"] for e in entries_of(out) if e["kind"] == "outside"]
    assert outside[0]["dropped"] == [["def _unused", "def _unused(n: int) -> int:\n    return n"]]


def test_the_episode_shows_the_kept_imports_and_the_dropped_top_level_code_on_the_compile_call(tmp_path):
    reply = HELPER_UNUSED.replace("def _unused", "import math\n\ndef _unused")
    code, out, stdout = build(tmp_path, instruments(Script(reply), REQUIRED))
    assert code == 0, stdout
    lines = (out / "episode" / "episode.jsonl").read_text(encoding="utf-8").splitlines()
    compiler = [json.loads(line) for line in lines if json.loads(line).get("instrument") == "compiler"]
    assert len(compiler) == 1
    judged = compiler[0]["outputs"]["judged"]["fields"]
    assert judged["imports"]["items"] == ["import math"]
    assert judged["dropped"]["items"][0]["items"] == ["def _unused", "def _unused(n: int) -> int:\n    return n"]


# 2C unit 5: the examples are compiled before any model call; a refused one or a conflict stops the run before it starts.

EXAMPLE_BRIEF = BRIEF + "\n\n>>> double(3)\n6\n"


def refuse_reading(*args, **kwargs):
    raise AssertionError("a reading instrument was called")


def test_a_refused_example_stops_the_run_before_it_starts_and_names_its_line(tmp_path, capsys):
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE), REQUIRED), brief=BRIEF + '\n\n>>> double("3")\n6\n')
    assert code == 2 and not out.exists()
    assert "brief line 3: type_mismatch:" in capsys.readouterr().err


def test_two_contradicting_examples_stop_the_run_and_name_both_lines(tmp_path, capsys):
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE), REQUIRED),
                         brief=BRIEF + "\n\n>>> double(3)\n6\n\n>>> double(3)\n7\n")
    assert code == 2 and not out.exists()
    assert "brief lines 3 and 6: contradiction:" in capsys.readouterr().err


def test_the_examples_entry_follows_the_ceiling_and_names_each_block_and_its_obligation(tmp_path):
    code, out, _ = build(tmp_path, instruments(Script(DOUBLE + "\n" + INC), REQUIRED), brief=EXAMPLE_BRIEF)
    assert code == 0
    found = entries_of(out)
    assert [entry["kind"] for entry in found[:2]] == ["ceiling", "examples"]
    assert found[1]["payload"] == {"blocks": [{"id": "x1", "line": 3, "code": "compiled", "obligation": "x1"}]}


def test_a_brief_of_examples_only_reads_no_span_and_is_built_from_its_examples(tmp_path):
    tools = instruments(Script(DOUBLE + "\n" + INC), {}, propose=refuse_reading, review=refuse_reading,
                        review_abstention=refuse_reading, read_gse=refuse_reading)
    code, out, _ = build(tmp_path, tools, brief=">>> double(3)\n6\n\n>>> inc(3)\n4\n")
    assert code == 0
    assert [entry["kind"] for entry in entries_of(out)[:2]] == ["ceiling", "examples"]
    delivered = (out / f"{MODULE}.py").read_text(encoding="utf-8")
    assert "return n * 2" in delivered and "return n + 1" in delivered


def test_the_examples_are_known_obligations_before_the_added_ones_and_no_answer_replaces_one(tmp_path):
    from uroboros import brief as brief_module, example_compiler
    from uroboros.obligations import Obligation, Provenance
    from uroboros.scope import Scope, Unit
    from uroboros.terms import Lit

    intake = brief_module.read_brief(EXAMPLE_BRIEF, MODULE, DECLARATIONS)
    options = run.Options(MODULE, "operator", budget.Ceiling(1000, "flag"), 5.0, 5.0, 5.0, False)
    tools = instruments(Script(DOUBLE), {})
    examples = example_compiler.compile_all(intake)
    made = run.Run(intake, DECLARATIONS, options, tools, record.open_record(tmp_path / "rec"), io.StringIO(), io.StringIO(),
                   examples=examples)
    later = Obligation("a1", "required", Lit(True), Scope(Unit("function", (MODULE, "inc"))), "known", Provenance("person", None))
    made.added.append(later)
    made.replaced["x1"] = Obligation("x1", "required", Lit(False), Scope(Unit("function", (MODULE, "double"))), "known",
                                     Provenance("person", None))
    obligations = run.assemble(made).obligations
    assert [ob.id for ob in obligations] == ["x1", "a1"]
    assert obligations[0] == examples[0].obligation
    from uroboros import state as state_module
    assert [ob.id for ob in state_module.confirmed(run.assemble(made))] == ["x1", "a1"]


# 2C unit 21: the ladder, the confirmation and the statuses (BUILD_SPEC, The reading of a span; Status). Scripted instruments, driven
# one move at a time through run._EXECUTORS (the same executors cli.main drives), so that each rung's calls can be counted.

import functools as _functools  # noqa: E402

from gse_code_fixtures import fixture_lexicon  # noqa: E402
from uroboros import clauses as clauses_module  # noqa: E402
from uroboros import confirm as confirm_module  # noqa: E402
from uroboros import confirm_acts, example_check, example_compiler, gse_code, state as state_module  # noqa: E402
from uroboros import next_move as next_move_module  # noqa: E402
from uroboros.obligations import Obligation, Provenance  # noqa: E402
from uroboros.scope import Scope, Unit  # noqa: E402
from uroboros.terms import Lit, Op, Role  # noqa: E402

AGE_DECLARATIONS = "def age_group(age: int) -> str: ...\n"
AGE_SENTENCE = "If age is under 13, the result is 'child'."
AGE_WRITE = "def age_group(age: int) -> str:\n    return 'child' if age < 13 else 'adult'\n"
TWO_SENTENCES = "double returns twice n. double is never negative for a positive n."
REASON_SENTINEL = "CONFIRMER-REASON-SENTINEL: the second statement is invented"


class Calls:
    """Wraps an instrument: counts and keeps its calls."""

    def __init__(self, fn):
        self.fn = fn
        self.calls: list[tuple] = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return self.fn(*args, **kwargs)


def never(name: str):
    def fail(*args, **kwargs):
        raise AssertionError(f"{name} must not be called")

    return fail


def started_for(tmp_path: Path, tools: run.Instruments, brief: str, declarations: str, *, examples=()) -> run.Run:
    options = run.Options(MODULE, "operator", budget.Ceiling(1000, "flag"), 5.0, 5.0, 5.0, False)
    intake = read_brief(brief, MODULE, declarations)
    return run.Run(intake, declarations, options, tools, record.open_record(tmp_path / "rec"), io.StringIO(""), io.StringIO(),
                   examples=examples)


def step(r: run.Run):
    """One move, as run.drive carries it out; the move and what the executor returned."""
    current = run._ready(r)
    move = next_move_module.next_move(current)
    return move, run._EXECUTORS[move.kind](r, current, move)


def read_move(r: run.Run):
    move, done = step(r)
    assert move.kind == "read" and done is None, move
    return move


def statuses(r: run.Run) -> dict[str, str]:
    return {ob.id: ob.status for ob in run.assemble(r).obligations}


def kinds_of(r: run.Run) -> list[str]:
    return [e.kind for e in r.record.entries]


def verdict(code: str, **fields):
    return confirm_module.ConfirmResult(confirm_module.SOURCE, code, fields.get("reason", "supplied"), fields.get("dissent"),
                                        fields.get("attested"), REPLY)


def dissenting(kind: str, *, restatement_quote=None, brief_quote=None, reason=REASON_SENTINEL):
    """A confirmer that dissents with the checked quotes: the real check_quotes decides what the quotes select."""
    def confirm(brief, unit, restatement, *, num_predict, timeout):
        quote = restatement_quote if restatement_quote is not None else None
        dissent = confirm_module.Dissent(kind, brief_quote, quote, reason)
        attested = confirm_module.check_quotes(dissent, brief, restatement)
        assert attested is not None, "the test's quotes must be found"
        return confirm_module.ConfirmResult(confirm_module.SOURCE, kind, reason, dissent, attested, REPLY)

    return confirm


def reading_of(brief, span, *bodies: str, unit: str = "double") -> gse_code.Reading:
    """A deterministic reading of the span with the given bodies (expression sources over result and n), proposed."""
    from uroboros import proposal_expr

    found = []
    for number, body in enumerate(bodies, start=1):
        parsed = proposal_expr.parse_expr(body, {"result": "int", "n": "int"})
        assert parsed.term is not None, parsed.detail
        term = parsed.term
        found.append(Obligation(f"{span.id}.{number}", "required", term, Scope(Unit("function", (MODULE, unit))), "proposed",
                                Provenance("brief", (span.start, span.end))))
    return gse_code.Reading("read", tuple(found), (), (), (), {})


def test_a_span_the_lexicon_reads_is_read_once_by_the_code_reader_and_known_after_its_confirmation(tmp_path):
    read = Calls(_functools.partial(gse_code.read_span, lexicon=fixture_lexicon()))
    confirming_calls = Calls(ladder_fakes.confirming)
    tools = instruments(Script(AGE_WRITE), {}, read_code=read, confirm=confirming_calls, propose=never("reader.propose"),
                        clauses=never("clauses"), review=never("review.review"))
    r = started_for(tmp_path, tools, AGE_SENTENCE, AGE_DECLARATIONS)
    move = read_move(r)
    assert move.spans == ("s1",) and len(read.calls) == 1 and len(confirming_calls.calls) == 1
    assert statuses(r) == {"s1.1": "known"}
    assert "confirmation" in kinds_of(r)
    confirmation = next(e.payload for e in r.record.entries if e.kind == "confirmation")
    assert confirmation["unit"] == "calc.age_group" and confirmation["code"] == "confirmed" and confirmation["broad"] == []
    assert confirmation["digest"] == run.assemble(r).confirmations[0].digest


def test_a_proposed_reading_stays_proposed_while_its_unit_has_no_confirmation(tmp_path):
    read = _functools.partial(gse_code.read_span, lexicon=fixture_lexicon())
    tools = instruments(Script(AGE_WRITE), {}, read_code=read, confirm=lambda *a, **k: verdict("abstained"))
    r = started_for(tmp_path, tools, AGE_SENTENCE, AGE_DECLARATIONS)
    read_move(r)
    assert statuses(r) == {"s1.1": "proposed"}


def test_a_span_the_lexicon_refuses_has_its_clauses_read_and_the_clauses_obligations_known_after_the_confirmation(tmp_path):
    def clauses(brief, span, *, num_predict, timeout, previous=()):
        return clauses_module.ClausesResult(clauses_module.SOURCE, "proposed", (clauses_module.Restated(span.text, AGE_SENTENCE),), REPLY)

    asked = Calls(clauses)
    tools = instruments(Script(AGE_WRITE), {}, clauses=asked, propose=never("reader.propose"), review=never("review.review"))
    r = started_for(tmp_path, tools, AGE_SENTENCE, AGE_DECLARATIONS)
    read_move(r)
    assert len(asked.calls) == 1 and statuses(r) == {"s1.1": "known"}
    reading = run.assemble(r).readings[0]
    assert reading.rung == "clauses" and reading.clauses is not None and reading.code_reading is not None


def test_the_clauses_read_uses_the_lexicon_the_instruments_carry(tmp_path):
    """The seam of the acceptance (the lead's decision, 2026-12-06): the lexicon is an Instruments field, rung 1's and the clauses
    rung's alike, so a test hands one lexicon to both and patches nothing."""
    from unittest import mock

    from uroboros import gse_code_lexicon

    seen: list = []
    real = clauses_module.read_clauses

    def spy(result, brief, span, lexicon=None):
        seen.append(lexicon)
        return real(result, brief, span, lexicon)

    def clauses(brief, span, *, num_predict, timeout, previous=()):
        return clauses_module.ClausesResult(clauses_module.SOURCE, "proposed", (clauses_module.Restated(span.text, AGE_SENTENCE),), REPLY)

    carried = gse_code_lexicon.seed()
    tools = instruments(Script(AGE_WRITE), {}, clauses=Calls(clauses), propose=never("reader.propose"), review=never("review.review"),
                        lexicon=carried)
    r = started_for(tmp_path, tools, AGE_SENTENCE, AGE_DECLARATIONS)
    with mock.patch.object(clauses_module, "read_clauses", spy):
        read_move(r)
    assert seen == [carried] and statuses(r) == {"s1.1": "known"}
    assert cli.real_instruments().lexicon is not None


def test_a_span_refused_at_both_reaches_the_formula_rung_where_the_gse_and_the_per_span_reviewer_are_called(tmp_path):
    gse_calls: list[str] = []
    reviewed: list[str] = []

    def gse(text, *, timeout):
        gse_calls.append(text)
        return gse_reader.GseResult("unread", (), "no GSE here")

    def review_one(brief, span, obligation, *, num_predict, timeout, gse=None):
        reviewed.append(obligation.id)
        return ReviewResult("reviewer", "confirmed", "it says so", REPLY)

    seen: list[str] = []

    def confirm(brief, unit, restatement, *, num_predict, timeout):
        seen.append(statuses_now())
        return ladder_fakes.confirming(brief, unit, restatement, num_predict=num_predict, timeout=timeout)

    entries = {"double returns twice n.": [("required", "calc.double", "result == n * 2")]}
    tools = instruments(Script(DOUBLE), entries, read_gse=gse, review=review_one, confirm=confirm)
    r = started_for(tmp_path, tools, "double returns twice n.", "def double(n: int) -> int: ...\n")
    statuses_now = lambda: ",".join(f"{k}={v}" for k, v in statuses(r).items())  # noqa: E731
    read_move(r)
    assert gse_calls == ["double returns twice n."] and reviewed == ["s1.1"]
    assert seen == ["s1.1=proposed"] and statuses(r) == {"s1.1": "known"}


def test_a_formula_entry_the_per_span_reviewer_dissented_from_is_not_known_though_its_unit_is_confirmed(tmp_path):
    entries = {"double returns twice n.": [("required", "calc.double", "result == n * 2")]}
    dissent = lambda brief, span, obligation, *, num_predict, timeout, gse=None: ReviewResult("reviewer", "dissent", "no", REPLY)  # noqa: E731
    tools = instruments(Script(DOUBLE), entries, review=dissent)
    r = started_for(tmp_path, tools, "double returns twice n.", "def double(n: int) -> int: ...\n")
    read_move(r)
    assert statuses(r) == {"s1.1": "proposed"} and run.assemble(r).readings[0].reread


def test_a_confirmer_addition_marks_the_span_reread_at_the_next_rung_and_the_next_read_calls_clauses_not_the_reader_or_its_reason(tmp_path):
    lexicon = _functools.partial(gse_code.read_span, lexicon=fixture_lexicon())
    read = Calls(lexicon)
    messages: list[tuple] = []

    def clauses(brief, span, *, num_predict, timeout, previous=()):
        messages.append(previous)
        return clauses_module.ClausesResult(clauses_module.SOURCE, "unattested", (), REPLY)

    quote = "must hold that"
    confirms = Calls(dissenting("addition", restatement_quote=quote))
    clauses_calls = Calls(clauses)
    tools = instruments(Script(AGE_WRITE), {}, read_code=read, clauses=clauses_calls, confirm=confirms)
    r = started_for(tmp_path, tools, AGE_SENTENCE, AGE_DECLARATIONS)
    read_move(r)
    reading = run.assemble(r).readings[0]
    assert reading.reread and reading.rung == "clauses"
    assert statuses(r) == {"s1.1": "proposed"}
    reread = read_move(r)
    assert reread.spans == ("s1",) and reread.warrant == (("confirmer", "addition"),)
    assert len(read.calls) == 1, "the reader is not called again: the span is read from the rung below"
    assert messages == [(confirm_acts.FACT,)] and all(REASON_SENTINEL not in line for line in messages[0])
    assert REASON_SENTINEL not in json.dumps([c[1].get("previous", ()) for c in clauses_calls.calls], default=str)


def test_a_dissent_at_the_formula_rung_reproposes_the_span_with_the_fact_line(tmp_path):
    previous_seen: list[tuple] = []
    entries = {"double returns twice n.": [("required", "calc.double", "result == n * 2")]}

    def propose(brief, span, *, num_predict, timeout, previous=()):
        previous_seen.append(previous)
        return fake_propose(entries)(brief, span, num_predict=num_predict, timeout=timeout, previous=previous)

    first = [dissenting("addition", restatement_quote="must hold that")]

    def confirm(brief, unit, restatement, *, num_predict, timeout):
        fn = first.pop() if first else ladder_fakes.confirming
        return fn(brief, unit, restatement, num_predict=num_predict, timeout=timeout)

    tools = instruments(Script(DOUBLE), entries, propose=propose, confirm=confirm)
    r = started_for(tmp_path, tools, "double returns twice n.", "def double(n: int) -> int: ...\n")
    read_move(r)
    assert run.assemble(r).readings[0].reread and run.assemble(r).readings[0].rung == "formula"
    read_move(r)
    assert previous_seen[0] == () and previous_seen[1] == (confirm_acts.FACT,)
    assert statuses(r) == {"s1.1": "known"}


def test_the_record_names_the_confirmation_with_the_quotes_broad_and_the_acts(tmp_path):
    entries = {"double returns twice n.": [("required", "calc.double", "result == n * 2")],
               "double is never negative for a positive n.": [("required", "calc.double", "result >= 0")]}
    tools = instruments(Script(DOUBLE), entries, confirm=dissenting("addition", restatement_quote="must hold that"))
    r = started_for(tmp_path, tools, TWO_SENTENCES, "def double(n: int) -> int: ...\n")
    read_move(r)
    payload = next(e.payload for e in r.record.entries if e.kind == "confirmation")
    assert payload["code"] == "addition" and payload["restatement_quote"] == "must hold that" and payload["brief_quote"] is None
    assert payload["broad"] == ["L1", "L2"], "a quote that selects every numbered line of a restatement of two or more is named broad"
    assert payload["acts"]["fact"] == confirm_acts.FACT and payload["acts"]["spans"] == ["s1", "s2"]
    assert payload["reason"] == REASON_SENTINEL, "the reason is kept in the record"


def test_an_example_check_bounded_or_unsupported_keeps_the_readings_proposed_and_hands_back_naming_the_residual(tmp_path, monkeypatch):
    detail = "the solver's bounded: the example at brief line 3 is not checked"
    monkeypatch.setattr(run.example_check, "check", lambda *a, **k: (example_check.Finding("x1", "bounded", (), detail),))
    confirms = Calls(ladder_fakes.confirming)
    entries = {"double returns twice n.": [("required", "calc.double", "result == n * 2")]}
    tools = instruments(Script(DOUBLE), entries, confirm=confirms)
    r = started_for(tmp_path, tools, "double returns twice n.", "def double(n: int) -> int: ...\n")
    done = None
    for _ in range(12):
        move, done = step(r)
        if done is not None:
            break
    assert done is not None and done.outcome == "handed_back" and detail in done.reason
    assert confirms.calls == [] and statuses(r) == {"s1.1": "proposed"}
    assert r.counters.reading >= 1
    assert any(e.kind == "reply" and e.payload["source"] == "example_check" for e in r.record.entries)
    unsupported = example_check.Finding("x1", "unsupported_query", (), "the solver's unsupported_query: not checked")
    assert next_move_module.READ == "read" and unsupported.code == "unsupported_query"


def test_a_confirmer_unattested_marks_no_span_calls_the_confirmer_again_and_hands_back_after_the_budget(tmp_path):
    confirms = Calls(lambda brief, unit, restatement, *, num_predict, timeout: verdict("unattested"))
    entries = {"double returns twice n.": [("required", "calc.double", "result == n * 2")]}
    tools = instruments(Script(DOUBLE), entries, confirm=confirms)
    r = started_for(tmp_path, tools, "double returns twice n.", "def double(n: int) -> int: ...\n")
    done = None
    for _ in range(12):
        move, done = step(r)
        if done is not None:
            break
    assert done is not None and done.outcome == "handed_back" and "not confirmed within the reading budget" in done.reason
    assert len(confirms.calls) >= 2 and not run.assemble(r).readings[0].reread


def test_a_confirmer_that_abstained_is_ask_with_no_question_and_the_hand_back_text(tmp_path):
    entries = {"double returns twice n.": [("required", "calc.double", "result == n * 2")]}
    tools = instruments(Script(DOUBLE), entries, confirm=lambda brief, unit, restatement, *, num_predict, timeout: verdict("abstained"))
    r = started_for(tmp_path, tools, "double returns twice n.", "def double(n: int) -> int: ...\n")
    read_move(r)
    move, done = step(r)
    assert move.kind == "ask" and move.question is None and done is not None and done.outcome == "handed_back"
    assert done.reason == "the confirmer could not decide whether the reading of calc.double says what the brief says"


def test_a_confirmer_writer_fault_is_remeasure_of_the_confirmer_and_the_unit_is_confirmed_on_the_second_try(tmp_path):
    answers = [verdict("confirmed"), confirm_module.ConfirmResult("writer", "unavailable", "", None, None, REPLY)]
    entries = {"double returns twice n.": [("required", "calc.double", "result == n * 2")]}
    tools = instruments(Script(DOUBLE), entries, confirm=lambda *a, **k: answers.pop())
    r = started_for(tmp_path, tools, "double returns twice n.", "def double(n: int) -> int: ...\n")
    read_move(r)
    move, done = step(r)
    assert move.kind == "remeasure" and move.units == ("calc.double",) and done is None
    assert statuses(r) == {"s1.1": "known"}


def test_a_clauses_writer_fault_is_remeasure_and_the_span_is_read_again_at_the_clauses_rung(tmp_path):
    answers = [clauses_module.ClausesResult(clauses_module.SOURCE, "proposed", (clauses_module.Restated(AGE_SENTENCE, AGE_SENTENCE),), REPLY),
               clauses_module.ClausesResult("writer", "unavailable", (), REPLY)]
    tools = instruments(Script(AGE_WRITE), {}, clauses=lambda *a, **k: answers.pop(), propose=never("reader.propose"))
    r = started_for(tmp_path, tools, AGE_SENTENCE, AGE_DECLARATIONS)
    read_move(r)
    assert run.assemble(r).readings[0].rung == "clauses" and statuses(r) == {}
    move, done = step(r)
    assert move.kind == "remeasure" and move.spans == ("s1",) and done is None
    assert statuses(r) == {"s1.1": "proposed"}, "the remeasure reads again; the unit is due and the next read move confirms it"
    read_move(r)
    assert statuses(r) == {"s1.1": "known"}


def test_a_non_bearing_reading_is_an_abstention_judged_by_the_abstention_check(tmp_path):
    judged: list[str] = []

    def abstention(brief, span, *, num_predict, timeout):
        judged.append(span.id)
        return ReviewResult("reviewer", "confirmed", "states nothing", REPLY)

    non_bearing = lambda brief, span, *, number_from: gse_code.Reading("non_bearing", (), (), (), ((0, 4, "descriptive"),), {})  # noqa: E731
    tools = instruments(Script(DOUBLE), {}, read_code=non_bearing, review_abstention=abstention, clauses=never("clauses"),
                        propose=never("reader.propose"))
    r = started_for(tmp_path, tools, "Both are plain functions.", DECLARATIONS)
    read_move(r)
    assert judged == ["s1"] and run.assemble(r).readings[0].abstention is not None
    assert state_module.unconfirmed_spans(run.assemble(r)) == ()
    assert "confirmation" not in kinds_of(r), "a unit with no prose obligation is not confirmed"


def test_a_dissent_from_a_code_readers_abstention_marks_the_span_reread_at_the_clauses_rung(tmp_path):
    non_bearing = lambda brief, span, *, number_from: gse_code.Reading("non_bearing", (), (), (), ((0, 4, "descriptive"),), {})  # noqa: E731
    dissent = lambda brief, span, *, num_predict, timeout: ReviewResult("reviewer", "dissent", "no", REPLY)  # noqa: E731
    tools = instruments(Script(DOUBLE), {}, read_code=non_bearing, review_abstention=dissent, clauses=never("clauses"))
    r = started_for(tmp_path, tools, "Both are plain functions.", DECLARATIONS)
    read_move(r)
    reading = run.assemble(r).readings[0]
    assert reading.reread and reading.rung == "clauses"


def test_the_clauses_rung_is_skipped_with_a_named_detail_when_no_callable_reads_the_span(tmp_path, monkeypatch):
    monkeypatch.setattr(gse_code, "chosen_callable", lambda *a, **k: None)
    entries = {"double returns twice n.": [("required", "calc.double", "result == n * 2")]}
    tools = instruments(Script(DOUBLE), entries, clauses=never("clauses"))
    r = started_for(tmp_path, tools, "double returns twice n.", "def double(n: int) -> int: ...\n")
    read_move(r)
    skipped = [e.payload for e in r.record.entries if e.kind == "reply" and e.payload.get("source") == "clauses"]
    assert skipped == [{"source": "clauses", "span": "s1", "code": "skipped", "detail": "no callable to read the clauses for"}]
    assert codes.is_code("clauses", "skipped")
    assert run.assemble(r).readings[0].rung == "formula" and statuses(r) == {"s1.1": "known"}


EXAMPLE_BRIEF = "double returns twice n.\n\n>>> double(3)\n6\n"


def test_a_reading_that_contradicts_an_example_is_sent_one_rung_down_with_the_refusal_in_full_and_the_confirmer_is_not_called(tmp_path):
    brief = read_brief(EXAMPLE_BRIEF, MODULE, "def double(n: int) -> int: ...\n")
    wrong = lambda brief_, span, *, number_from: reading_of(brief_, span, "result == n + 1")  # noqa: E731
    previous_seen: list[tuple] = []

    def clauses(brief_, span, *, num_predict, timeout, previous=()):
        previous_seen.append(previous)
        return clauses_module.ClausesResult(clauses_module.SOURCE, "unattested", (), REPLY)

    confirms = Calls(ladder_fakes.confirming)
    tools = instruments(Script(DOUBLE), {}, read_code=wrong, clauses=clauses, confirm=confirms)
    r = started_for(tmp_path, tools, EXAMPLE_BRIEF, "def double(n: int) -> int: ...\n", examples=example_compiler.compile_all(brief))
    read_move(r)
    assert confirms.calls == []
    contradicted = run.assemble(r).confirmations[0]
    assert (contradicted.result.source, contradicted.result.code, contradicted.spans) == ("example_check", "contradicts_example", ("s1",))
    assert run.assemble(r).readings[0].reread and run.assemble(r).readings[0].rung == "clauses"
    assert statuses(r)["s1.1"] == "proposed"
    read_move(r)
    assert len(previous_seen) == 1 and len(previous_seen[0]) == 1
    assert "— refused: contradicts_example: contradicts the example at brief line 3" in previous_seen[0][0]
    assert ">>> double(3)" in previous_seen[0][0]


def test_a_unit_whose_obligations_changed_after_a_confirmation_is_confirmed_again(tmp_path):
    confirms = Calls(ladder_fakes.confirming)
    entries = {"double returns twice n.": [("required", "calc.double", "result == n * 2")]}
    tools = instruments(Script(DOUBLE), entries, confirm=confirms)
    r = started_for(tmp_path, tools, "double returns twice n.", "def double(n: int) -> int: ...\n")
    read_move(r)
    assert statuses(r) == {"s1.1": "known"} and len(confirms.calls) == 1
    again = {"double returns twice n.": [("required", "calc.double", "result >= n")]}
    r.instruments = dataclasses.replace(tools, propose=fake_propose(again))
    run._mark_reread(r, "s1")
    read_move(r)
    assert len(confirms.calls) == 2 and statuses(r) == {"s1.1": "known"}


def test_an_answer_that_replaces_a_reading_does_not_send_the_unit_back_to_its_confirmer(tmp_path):
    entries = {**REQUIRED, **OPEN}
    brief = BRIEF + " The sign of inc's result is left open."
    confirms = Calls(ladder_fakes.confirming)
    r = started(tmp_path, instruments(Script(DOUBLE), entries, confirm=confirms), brief=brief, stdin="B\n")
    read_move(r)
    calls = len(confirms.calls)
    move, _ = step(r)
    assert move.kind == "ask" and statuses(r)["s2.1"] == "known"
    assert len(confirms.calls) == calls
    carried = [e.payload for e in r.record.entries if e.kind == "confirmation" and e.payload.get("code") == "carried"]
    assert carried and all(p["source"] == "answer" for p in carried) and codes.is_code("confirmer", "carried")


def gse_code_lexicon_seed_root() -> str:
    from uroboros import gse_code_lexicon

    return gse_code_lexicon.seed().root()


def test_the_real_instruments_give_the_code_reader_the_clauses_and_the_confirmer():
    tools = cli.real_instruments()
    assert tools.clauses is clauses_module.propose and tools.confirm is confirm_module.confirm
    read_code = cast(Any, tools.read_code)
    assert read_code.func is gse_code.read_span and read_code.keywords["lexicon"].root() == gse_code_lexicon_seed_root()


def test_a_not_decidable_finding_does_not_block_the_confirmation_and_is_held_for_the_report(tmp_path, monkeypatch):
    finding = example_check.Finding("x1", "not_decidable", ("s1.1",), "not decidable from the example's calls")
    monkeypatch.setattr(run.example_check, "check", lambda *a, **k: (finding,))
    entries = {"double returns twice n.": [("required", "calc.double", "result == n * 2")]}
    r = started_for(tmp_path, instruments(Script(DOUBLE), entries), "double returns twice n.", "def double(n: int) -> int: ...\n")
    read_move(r)
    assert statuses(r) == {"s1.1": "known"}
    held = [(c.result.source, c.result.code) for c in run.assemble(r).confirmations]
    assert held == [("example_check", "not_decidable"), ("confirmer", "confirmed")]
    from uroboros import report as report_module

    text = report_module.report(run.assemble(r), "delivered", "").residuals
    assert any(t.startswith("example check not decidable (did not block): unit calc.double:") for t in text)
