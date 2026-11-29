"""Checked consequences keep their source when a receiver build selects, narrows or reports them.

Python's own observations and the finite-history measure have different standing. A measure that
could not read the contract must not hide a contradiction the observer really executed, and a
receipt must say which observations were judged and which were only observed.
"""

import pytest

from tests.test_receiver_checked_cover import SHA, observations, step
from uroboros.harness import (
    build,
    detective,
    history_contrast,
    interface_build,
    receiver_specification,
)


def _unmeasurable():
    """The first call is wrong, and the history is longer than the finite measure admits."""
    long = {"steps": [step("add", 1), *[step("add") for _ in range(128)]]}
    control = {"steps": [step("inspect", True)]}
    return [long, control]


def test_refused_matrix_still_carries_the_executed_contradiction_to_the_writer():
    histories = _unmeasurable()
    observed = observations(histories)
    cert = receiver_specification.measure(histories, observed, source_sha256=SHA)
    assert cert["basis_sha256"] is None and not receiver_specification.selects(cert)
    assert receiver_specification.checked_witness(cert) is None
    assert interface_build._feedback(observed, histories, basis=cert)["history"]["id"] == "history:0:0"
    contrast = history_contrast.project(observed, histories, basis=cert)
    assert contrast["standing"] == "advisory" and contrast["failing_call"]["id"] == "history:0:0"
    assert contrast["control_histories"] == ["history:1"]


_STORE = {
    "path": "store.py",
    "prose": "Remember the initial value until it is changed.",
    "interface": {
        "module": None,
        "source": "class Store:\n def __init__(self, seed): self.v = seed\n def read(self): return self.v\n def change(self, v): self.v = v",
        "histories": [
            {
                "construct": {"args": ["start"]},
                "steps": [
                    {"method": "read", "args": [], "expect": {"return": "start"}},
                    {"method": "change", "args": [True]},
                    {"method": "read", "args": [], "expect": {"return": True}},
                ],
            }
        ],
    },
}


def _store():
    spec = {**_STORE, "interface": {**_STORE["interface"]}}
    spec["interface"]["starter"] = spec["interface"]["source"]
    return spec


def test_receipt_separates_judged_passes_from_unjudged_observations(tmp_path):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    result = build.build(_store(), tmp_path / "run", "qwen3.5-4b", chat=lambda *args: pytest.fail("baseline passes"))
    assert result["outcome"] == "checked_histories", result
    assert result["observations_passed"] == 2 and result["observations_unjudged"] == 1


def _foreign_matrix():
    """A matrix whose chosen witness id, history:1:0, names a different step in the rendered histories."""
    measured = [
        {"steps": [step("add"), step("read", 1)]},
        {"steps": [step("add", None), step("read", 1)]},
        {"steps": [step("inspect", True)]},
    ]
    cert = receiver_specification.measure(measured, observations(measured), source_sha256=SHA)
    assert receiver_specification.checked_witness(cert)["id"] == "history:1:0"
    rendered = [{"steps": [step("add", 1)]}, {"steps": [step("read", 2)]}, {"steps": [step("inspect", True)]}]
    return cert, rendered, observations(rendered)


def test_matrix_of_another_contract_cannot_authorize_a_witness():
    cert, rendered, observed = _foreign_matrix()
    assert not receiver_specification.attests(cert, rendered, SHA)
    shown = interface_build._feedback(observed, rendered, basis=cert, source_sha256=SHA)
    assert shown["history"]["id"] == "history:0:0" and shown["history"]["selection"] == "basis_identity_mismatch"
    contrast = history_contrast.project(observed, rendered, basis=cert, source_sha256=SHA)
    assert contrast["standing"] == "advisory" and contrast["selection"] == "execution_order"
    assert contrast["failing_call"]["id"] == "history:0:0"


def test_matrix_of_another_source_cannot_authorize_a_witness():
    histories = [{"steps": [step("add", None), step("read", 1)]}, {"steps": [step("inspect", True)]}]
    observed = observations(histories)
    cert = receiver_specification.measure(histories, observed, source_sha256=SHA)
    other = "b" * 64
    assert receiver_specification.attests(cert, histories, SHA) and not receiver_specification.attests(cert, histories, other)
    assert "selection" not in interface_build._feedback(observed, histories, basis=cert, source_sha256=SHA)["history"]
    assert interface_build._feedback(observed, histories, basis=cert, source_sha256=other)["history"]["selection"] == "basis_identity_mismatch"
    assert history_contrast.project(observed, histories, basis=cert, source_sha256=SHA)["selection"] == "checked_cover"
    assert history_contrast.project(observed, histories, basis=cert, source_sha256=other)["selection"] == "execution_order"


def test_undecided_coverage_keeps_the_observer_disagreement_in_contrast():
    histories = [{"steps": [step("add", None), step("read", 1)]}, {"steps": [step("inspect", True)]}]
    observed = observations(histories)
    undecided = receiver_specification.measure(histories, {**observed, "rows": []}, source_sha256=SHA)
    assert receiver_specification.attests(undecided, histories, SHA)
    assert receiver_specification.checked_witness(undecided) is None
    contrast = history_contrast.project(observed, histories, basis=undecided, source_sha256=SHA)
    assert contrast["standing"] == "advisory" and contrast["selection"] == "execution_order"
    assert contrast["failing_call"]["id"] == "history:0:0"


def _selected_file(monkeypatch, rewrite):
    measure = interface_build._measure

    def drifting(directory, spec, *args, **kwargs):
        receipt = measure(directory, spec, *args, **kwargs)
        rewrite(directory / spec["path"])
        return receipt

    monkeypatch.setattr(interface_build, "_measure", drifting)


@pytest.mark.parametrize("name, rewrite, code", [
    ("crlf", lambda path: path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n")), "interface:selected_source_changed"),
    ("absent", lambda path: path.unlink(), "interface:selected_source_unreadable"),
    ("unreadable", lambda path: (path.unlink(), path.mkdir()), "interface:selected_source_unreadable"),
])
def test_exact_bytes_or_a_named_source_ending(tmp_path, monkeypatch, name, rewrite, code):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    _selected_file(monkeypatch, rewrite)
    result = build.build(_store(), tmp_path / name, "qwen3.5-4b", chat=lambda *args: pytest.fail("baseline passes"))
    assert result["outcome"] != "checked_histories" and "selected_sha256" not in result, result
    assert [row["code"] for row in result["residuals"]] == [code]
