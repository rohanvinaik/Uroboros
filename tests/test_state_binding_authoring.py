"""Exercise state binding authoring at the public build boundary."""

import hashlib
import json

import pytest

from uroboros.harness import build, contract, detective, local_calls, model


@pytest.mark.parametrize(
    "options",
    [
        ("--state-bindings", "missing.json"),
        ("--state-bindings", ""),
        ("--derive-state-bindings",),
    ],
)
def test_cli_requires_interface_for_state_binding_options(
    tmp_path, monkeypatch, capsys, options
):
    brief = tmp_path / "brief.txt"
    brief.write_text("A receiver has observable behavior across calls.\n")

    def unexpected_build(*_args, **_kwargs):
        pytest.fail("Invalid receiver options must stop at the CLI boundary")

    monkeypatch.setattr(build, "build", unexpected_build)
    code = contract.main(
        [
            "build",
            str(brief),
            "--path",
            "receiver.py",
            "--out",
            str(tmp_path / "run"),
            *options,
        ]
    )
    assert code == 2
    assert "interface:input" in capsys.readouterr().out
    assert not (tmp_path / "run").exists()


def test_cli_preserves_state_bindings_from_framed_input(tmp_path, monkeypatch):
    framed = tmp_path / "brief.json"
    spec = {
        "path": "receiver.py",
        "prose": "A receiver has observable behavior across calls.",
        "interface": {
            "state_bindings": {"format": "uroboros.state-bindings/1", "histories": []},
        },
    }
    framed.write_text(json.dumps(spec))

    def check_handoff(received, _out, _model, **_kwargs):
        assert received == spec
        return {"outcome": "checked_histories", "stage": "complete"}

    monkeypatch.setattr(build, "build", check_handoff)
    code = contract.main(["build", str(framed), "--out", str(tmp_path / "run")])
    assert code == 0


REGISTER = """class Register:
    def __init__(self):
        self.value = 0
        self.saved = 0

    def write(self, value: int) -> None:
        self.value = value

    def remember(self) -> None:
        self.saved = self.value

    def recalled(self) -> int:
        return self.saved
"""
PROSE = """Write a new current value with write.
Save the current value with remember.
Return the saved value with recalled, even after a subsequent write.
"""


def _register_bindings():
    def binding(identifier, subject, value, line):
        return {
            "id": identifier,
            "subject": subject,
            "phase": "after",
            "value": value,
            "source_lines": [line],
        }

    def step(identifier, method, line, *, args=(), bindings=(), expect=None):
        value = {
            "id": identifier,
            "method": method,
            "source_lines": [line],
            "args": list(args),
            "kwargs": {},
        }
        if bindings:
            value["bindings"] = list(bindings)
        if expect is not None:
            value["expect"] = {"return": expect}
        return value

    return {
        "format": "uroboros.state-bindings/1",
        "histories": [
            {
                "id": "read_after_write",
                "cases": [{"first": 7, "second": 9}],
                "steps": [
                    step(
                        "initial_write",
                        "write",
                        1,
                        args=[{"case": "first"}],
                        bindings=[
                            binding(
                                "initial",
                                "current value before saving",
                                {"case": "first"},
                                1,
                            ),
                        ],
                    ),
                    step(
                        "save",
                        "remember",
                        2,
                        bindings=[
                            binding("saved", "value at save", {"ref": "initial"}, 2),
                        ],
                    ),
                    step(
                        "subsequent_write",
                        "write",
                        1,
                        args=[{"case": "second"}],
                        bindings=[
                            binding(
                                "current",
                                "current value after later write",
                                {"case": "second"},
                                1,
                            ),
                        ],
                    ),
                    step(
                        "read",
                        "recalled",
                        3,
                        expect={"ref": "saved", "alternatives": ["current"]},
                    ),
                ],
            }
        ],
    }


@pytest.mark.parametrize("review", ["confirm", "dissent", "abstain", "same_call"])
def test_state_binding_proposal_requires_fresh_review_of_compiled_contract(
    tmp_path, monkeypatch, review
):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    interface = tmp_path / "register.py"
    interface.write_text(REGISTER)
    brief = tmp_path / "brief.txt"
    brief.write_text(PROSE)
    out = tmp_path / "run"
    requests = []

    def scripted_chat(_endpoint, payload, _timeout, _api):
        requests.append(payload)
        if len(requests) == 1:
            assert "binding_json" in json.dumps(payload["format"])
            answer = {
                "decision": "propose",
                "binding_json": json.dumps(_register_bindings()),
            }
        else:
            assert len(requests) == 2, (
                "no writer may run with a conforming or disconfirmed baseline"
            )
            text = payload["messages"][-1]["content"]
            assert "value at save" in text and "recalled" in text and "current" in text
            decision = "confirm" if review == "same_call" else review
            answer = {
                "decision": decision,
                "reason": "Reviewed the historical binding against the brief.",
            }
        return json.dumps({"answer": answer}), {"scripted": True}

    monkeypatch.setattr(model, "chat", scripted_chat)
    if review == "same_call":
        ask = local_calls.ask

        def aliased_identity(*args, **kwargs):
            receipt = ask(*args, **kwargs)
            receipt["identity"]["call"] = "one_call"
            return receipt

        monkeypatch.setattr(local_calls, "ask", aliased_identity)
    code = contract.main(
        [
            "--model",
            "qwen3.5-4b",
            "build",
            str(brief),
            "--path",
            "register.py",
            "--interface",
            str(interface),
            "--derive-state-bindings",
            "--out",
            str(out),
        ]
    )
    result = json.loads((out / "build.json").read_text())
    assert len(requests) == 2, result
    if review != "confirm":
        assert code == 1, result
        refusal = "independence" if review == "same_call" else "review_" + review
        assert any(
            item["code"] == "state_binding_authoring:" + refusal
            for item in result["residuals"]
        ), result
        assert not (out / "baseline").exists()
        return
    assert code == 0 and result["outcome"] == "checked_histories", result
    receiver = json.loads((out / "receiver_contract.json").read_text())
    authority = receiver["semantics"]["state_bindings"]["authority"]
    assert authority["standing"] == "independent_model_confirmation"
    assert authority["author"]["call"].startswith("state_binding_propose:")
    assert authority["confirmer"]["call"].startswith("state_binding_review:")
    sheet = requests[1]["messages"][-1]["content"]
    assert authority["sheet_sha256"] == hashlib.sha256(sheet.encode()).hexdigest()
    observed = json.loads((out / "baseline" / "observations.json").read_text())
    assert observed["rows"][-1]["observed"] == {"return": 7}
