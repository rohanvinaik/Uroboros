from copy import deepcopy

from uroboros.harness import (
    history_contrast,
    interface_build,
    interface_calls,
    interface_observer,
    receiver_specification,
)

SHA = "a" * 64


class Pair:
    def add(self):
        return 0

    def read(self):
        return 2

    def inspect(self):
        return True


def step(method, expected=...):
    item = {"method": method, "args": [], "kwargs": {}, "source": {"text": method}}
    if expected is not ...:
        item["expect"] = {"return": expected}
    return item


def observations(histories):
    return {
        "code": "interface:observed",
        "rows": [
            row
            for h, hist in enumerate(histories)
            for row in interface_observer._history(Pair, h, hist)
        ],
    }


def test_selected_cover_drives_exact_witness_contrast_and_actual_writer_feedback():
    histories = [
        {"steps": [step("add"), step("read", 1)]},
        {"steps": [step("add", None), step("read", 1)]},
        {"steps": [step("inspect", True)]},
    ]
    observed = observations(histories)
    cert = receiver_specification.measure(histories, observed, source_sha256=SHA)
    assert (
        history_contrast.project(observed, histories)["failing_call"]["id"]
        == "history:0:1"
    )
    assert cert["residual"]["chosen_histories"] == ["history:1"]
    witness = receiver_specification.checked_witness(cert)
    assert (
        witness["id"] == "history:1:0"
        and witness["observed"] == {"return": 0}
        and witness["expect"] == {"return": None}
    )
    contrast = history_contrast.project(observed, histories, basis=cert)
    assert contrast["failing_call"]["id"] == witness["id"] and contrast[
        "distinguishing_methods"
    ] == ["add"]
    assert contrast["control_histories"] == ["history:2"]
    assert (
        interface_build._feedback(observed, histories, basis=cert)["history"]["id"]
        == witness["id"]
    )
    text = interface_calls._basis_text(cert)
    assert (
        witness["id"] in text
        and "must produce" in text
        and "{'return': None}" in text
        and "{'return': 0}" in text
        and SHA in text
    )
    scoped = receiver_specification.measure(
        histories, observed, source_sha256=SHA, method="read"
    )
    assert (
        receiver_specification.checked_witness(scoped)["prefix"][-1]["method"] == "read"
    )


def test_partial_duplicate_cannot_supply_an_unobserved_cover_edge():
    histories = [{"steps": [step("add", None), step("read", 1)]}] * 2
    observed = observations(histories)
    # The first copy covers one observed fault. Only the second covers both.
    observed["rows"].pop(1)
    result = receiver_specification.measure(histories, observed, source_sha256=SHA)
    assert result["full"]["chosen_histories"] == ["history:0"]
    assert (
        result["residual"]["chosen_histories"] == ["history:1"]
        and result["residual"]["sigma"] == 1
    )
    assert "history:0:1" not in result["residual"]["eligible_witness_ids"]
    unavailable = deepcopy(observed)
    unavailable["rows"] = []
    unknown = receiver_specification.measure(histories, unavailable, source_sha256=SHA)
    assert receiver_specification.checked_witness(unknown) is None
    # Coverage cannot decide, but Python executed a contradiction: it stays visible, unselected.
    shown = interface_build._feedback(observed, histories, basis=unknown, source_sha256=SHA)
    assert shown["history"]["id"] == "history:0:0"
    assert shown["history"]["selection"] == "coverage_undecided"
