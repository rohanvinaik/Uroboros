"""episode.environment: what the header records of the machine, each value read from its source and null when the source cannot be
read. Every source is injected, so each failure path is driven without a machine that has it."""

import io
import json
import subprocess
from importlib.metadata import PackageNotFoundError
from types import SimpleNamespace

from uroboros import episode, model_client

DONE = subprocess.CompletedProcess


def runner(answers: dict):
    """A subprocess.run whose answer is chosen by the git or ruff command's last words."""
    def run(command, **kwargs):
        key = " ".join(command[-2:]) if command[0] == "git" else "ruff"
        answer = answers[key] if key in answers else answers["*"]
        if isinstance(answer, Exception):
            raise answer
        return DONE(command, answer[0], answer[1], "")

    return run


def listing(models):
    def urlopen(url, timeout):
        assert url.endswith("/api/tags")
        return io.BytesIO(json.dumps({"models": models}).encode())

    return urlopen


def finder(found=("Detective", "Wesker")):
    def find(name):
        return SimpleNamespace(origin=f"/x/{name}/{name}/__init__.py") if name in found else None

    return find


def versions(known):
    def version(name):
        if name not in known:
            raise PackageNotFoundError(name)
        return known[name]

    return version


GOOD = {"*": (1, ""), "rev-parse HEAD": (0, "abc123\n"), "status --porcelain": (0, ""), "ruff": (0, "ruff 0.17.5\n")}
MODEL = {"name": model_client.MODEL, "digest": "d1g3st"}


def read(**overrides):
    given = dict(run=runner(GOOD), urlopen=listing([MODEL]), find=finder(), version=versions({"pytest": "9.1.1", "hypothesis": "6.0"}))
    given.update(overrides)
    return episode.environment(**given)


def test_every_value_is_read_from_its_source():
    found = read()
    assert found["model_digest"] == "d1g3st" and found["ruff"] == "ruff 0.17.5"
    assert found["repos"]["uroboros"] == {"rev": "abc123", "dirty": False}
    assert set(found["repos"]) == {"uroboros", "detective", "wesker"}
    assert found["pytest"] == "9.1.1" and found["hypothesis"] == "6.0" and found["python"].count(".") == 2
    assert set(found) == set(episode.unavailable())


def test_a_repository_with_changes_is_dirty_and_one_whose_status_cannot_be_read_is_null_dirty():
    dirty = dict(GOOD, **{"status --porcelain": (0, " M uroboros/run.py\n")})
    assert read(run=runner(dirty))["repos"]["uroboros"] == {"rev": "abc123", "dirty": True}
    unreadable = dict(GOOD, **{"status --porcelain": (128, "")})
    assert read(run=runner(unreadable))["repos"]["uroboros"] == {"rev": "abc123", "dirty": None}


def test_a_repository_whose_revision_cannot_be_read_is_null():
    for failure in ((128, ""), (0, ""), OSError("no git"), subprocess.TimeoutExpired("git", 1)):
        broken = dict(GOOD, **{"rev-parse HEAD": failure})
        assert read(run=runner(broken))["repos"] == {"uroboros": None, "detective": None, "wesker": None}


def test_an_engine_that_is_not_importable_has_no_revision():
    found = read(find=finder(found=("Wesker",)))
    assert found["repos"]["detective"] is None and found["repos"]["wesker"]["rev"] == "abc123"
    assert read(find=finder(found=()))["repos"]["wesker"] is None


def test_ruff_that_does_not_run_is_null():
    for failure in ((1, ""), (0, ""), OSError("no uvx"), subprocess.TimeoutExpired("uvx", 1)):
        assert read(run=runner(dict(GOOD, ruff=failure)))["ruff"] is None


def test_an_ollama_that_does_not_answer_does_not_list_the_model_or_answers_badly_gives_null():
    def refuses(url, timeout):
        raise OSError("connection refused")

    def garbage(url, timeout):
        return io.BytesIO(b"not json")

    def unrelated(url, timeout):
        return io.BytesIO(json.dumps({"other": 1}).encode())

    assert read(urlopen=refuses)["model_digest"] is None
    assert read(urlopen=garbage)["model_digest"] is None
    assert read(urlopen=unrelated)["model_digest"] is None
    assert read(urlopen=listing([{"name": "another:1b", "digest": "z"}]))["model_digest"] is None
    assert read(urlopen=listing([{"model": model_client.MODEL, "digest": "viaModel"}]))["model_digest"] == "viaModel"


def test_a_package_that_is_not_installed_has_no_version():
    found = read(version=versions({}))
    assert found["pytest"] is None and found["hypothesis"] is None


def test_the_real_environment_reads_this_machine_without_raising():
    found = episode.environment()
    assert set(found) == set(episode.unavailable()) and found["python"]
    assert found["repos"]["uroboros"] is None or len(found["repos"]["uroboros"]["rev"]) == 40
