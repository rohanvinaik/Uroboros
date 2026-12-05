"""Tests for uroboros/gse_reader.py: the subprocess call and the code it gives, with a fake run. One live test runs
the real GSE when UROBOROS_LIVE_GSE is set."""

import json
import os
import subprocess

import pytest

from uroboros.gse_reader import GSE_PROJECT, SCRIPT, read_span

SENTENCE = "If the key is missing, the method raises KeyError."


class _Run:
    """A fake subprocess.run that returns one fixed completed process and records the call."""

    def __init__(self, stdout: str = "", returncode: int = 0, stderr: str = "", error: Exception | None = None):
        self.stdout, self.returncode, self.stderr, self.error = stdout, returncode, stderr, error
        self.calls: list[tuple[list, dict]] = []

    def __call__(self, argv, **kwargs):
        self.calls.append((argv, kwargs))
        if self.error is not None:
            raise self.error
        return subprocess.CompletedProcess(argv, self.returncode, stdout=self.stdout, stderr=self.stderr)


def _project(tmp_path):
    project = tmp_path / "GSE"
    project.mkdir()
    return project


def test_structured_when_a_conditional_is_read(tmp_path):
    stdout = json.dumps([{"kind": "Conditional", "commitment": "non_committed"}])
    result = read_span(SENTENCE, timeout=60, project=_project(tmp_path), run=_Run(stdout))
    assert result.code == "structured"
    assert result.propositions == ({"kind": "Conditional", "commitment": "non_committed"},)


def test_structured_when_a_committed_proposition_is_read(tmp_path):
    stdout = json.dumps([{"kind": "Predicate", "commitment": "committed"}])
    assert read_span(SENTENCE, timeout=60, project=_project(tmp_path), run=_Run(stdout)).code == "structured"


def test_partial_when_nothing_is_conditional_or_committed(tmp_path):
    stdout = json.dumps([{"kind": "Predicate", "commitment": "abstained"}])
    result = read_span(SENTENCE, timeout=60, project=_project(tmp_path), run=_Run(stdout))
    assert result.code == "partial"
    assert result.detail == "1 propositions read"


def test_the_run_is_uv_in_gse_with_the_span_on_stdin_and_the_timeout(tmp_path):
    run = _Run(json.dumps([{"kind": "Predicate", "commitment": "abstained"}]))
    project = _project(tmp_path)
    read_span(SENTENCE, timeout=45.0, project=project, run=run)
    argv, kwargs = run.calls[0]
    assert argv[:6] == ["uv", "run", "--project", str(project), "--locked", "python"]
    assert argv[6:] == ["-c", SCRIPT]
    assert kwargs["input"] == SENTENCE
    assert kwargs["timeout"] == 45.0
    assert kwargs["capture_output"] is True and kwargs["text"] is True


def test_missing_project_is_unread_without_running(tmp_path):
    run = _Run("[]")
    result = read_span(SENTENCE, timeout=60, project=tmp_path / "absent", run=run)
    assert (result.code, result.propositions) == ("unread", ())
    assert "not found" in result.detail
    assert run.calls == []


def test_nonzero_exit_is_unread_with_the_last_stderr_line(tmp_path):
    result = read_span(SENTENCE, timeout=60, project=_project(tmp_path),
                       run=_Run("", returncode=1, stderr="warning\nModuleNotFoundError: GSE"))
    assert result.code == "unread"
    assert "exited 1" in result.detail and "ModuleNotFoundError" in result.detail


def test_timeout_is_unread(tmp_path):
    run = _Run(error=subprocess.TimeoutExpired(["uv"], 60))
    result = read_span(SENTENCE, timeout=60, project=_project(tmp_path), run=run)
    assert result.code == "unread" and "timed out" in result.detail


def test_absent_uv_is_unread(tmp_path):
    run = _Run(error=FileNotFoundError("uv"))
    result = read_span(SENTENCE, timeout=60, project=_project(tmp_path), run=run)
    assert result.code == "unread" and "could not be run" in result.detail


def test_invalid_json_is_unread(tmp_path):
    result = read_span(SENTENCE, timeout=60, project=_project(tmp_path), run=_Run("not json"))
    assert result.code == "unread"


def test_wrong_shape_is_unread(tmp_path):
    project = _project(tmp_path)
    for stdout in (json.dumps({"kind": "x"}), json.dumps([{"kind": "x"}]), json.dumps([1])):
        assert read_span(SENTENCE, timeout=60, project=project, run=_Run(stdout)).code == "unread"


def test_empty_list_is_unread(tmp_path):
    result = read_span(SENTENCE, timeout=60, project=_project(tmp_path), run=_Run("[]"))
    assert result.code == "unread" and "no propositions" in result.detail


@pytest.mark.skipif(not os.environ.get("UROBOROS_LIVE_GSE"), reason="set UROBOROS_LIVE_GSE to run the real GSE")
def test_live_gse_reads_the_conditional_sentence_as_structured():
    if not GSE_PROJECT.is_dir():
        pytest.skip("the GSE checkout is not present")
    result = read_span(SENTENCE, timeout=600)
    assert result.code == "structured", result.detail
