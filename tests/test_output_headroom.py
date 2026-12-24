"""The production 4B output-headroom policy through the real call paths (budget.reply_allowance).

Every wire is a scripted chat function: no model is reached. The tests pin what the policy does to the
first-attempt reply allowance of each production seat, what the length retry and the transport deadline then
are, and that a profile or record without the policy keeps the allowance it names."""

import json
from pathlib import Path

from tests.detective_replay import FakeChat
from tests.test_inquiry_candidate_line import whole_body
from uroboros.harness import (
    budget,
    contract,
    daemon,
    interface_budget,
    local_calls,
    run,
)
from uroboros.harness.cassette import find_cassette
from uroboros.harness.model import TransportError

KEY = "qwen3.5-4b"
PROFILE = contract.MODELS[KEY]
EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
FORM = {"type": "object", "properties": {"decision": {"enum": ["yes", "no"]}}, "required": ["decision"], "additionalProperties": False}


def frozen(**changes):
    """The 4B profile as a caller-frozen experiment would hold it: no headroom policy."""
    record = {key: value for key, value in PROFILE.items() if key != "output_headroom"}
    return {**record, **changes}


def body_request(record=PROFILE):
    request = contract.call_payload(whole_body(), "clamp", record, "ollama")
    assert isinstance(request, dict)
    return request


def test_only_the_4b_profile_names_the_policy():
    assert PROFILE["output_headroom"] == {"policy": budget.OUTPUT_HEADROOM_QWEN35_4B, "factor": 2, "deadline_tokens": 2048}
    assert PROFILE["options"]["num_predict"] == 2048  # the allowance the profile's 180 s wall was set for
    assert [key for key, record in contract.MODELS.items() if "output_headroom" in record] == [KEY]


def test_reply_allowance_scales_once_and_stays_inside_the_room():
    record = {"output_headroom": {"policy": "p", "factor": 2}}
    assert budget.reply_allowance({}, 2048, prompt_bytes=10, maximum=262144) is None
    whole = budget.reply_allowance(record, 2048, prompt_bytes=10, maximum=262144)
    assert (whole["original"], whole["wanted"], whole["effective"], whole["limited_by"], whole["applied"]) == (2048, 4096, 4096, None, True)
    assert whole["available"] == 262144 - 10 - budget.FRAMING_TOKENS
    cut = budget.reply_allowance(record, 2048, prompt_bytes=0, maximum=1024 + 3000)
    assert (cut["available"], cut["effective"], cut["limited_by"], cut["applied"]) == (3000, 3000, "context", True)
    only = budget.reply_allowance(record, 2048, prompt_bytes=0, maximum=1024 + 2048)
    assert (only["effective"], only["limited_by"], only["applied"]) == (2048, "context", False)
    under = budget.reply_allowance(record, 2048, prompt_bytes=0, maximum=1024 + 100)
    assert under["effective"] == 2048 and under["available"] == 100
    unbounded = budget.reply_allowance(record, 2048, prompt_bytes=0, maximum=None)
    assert unbounded["effective"] == 4096 and unbounded["available"] is None
    for bad in ({"output_headroom": {"policy": "p", "factor": True}}, {"output_headroom": {"policy": "p", "factor": 0}}, {"output_headroom": 2}):
        refused = budget.reply_allowance(bad, 2048, prompt_bytes=0, maximum=None)
        assert refused["applied"] is False and refused["effective"] == 2048 and refused["why"] == "output_headroom:invalid"
    assert budget.reply_allowance(record, None, prompt_bytes=0, maximum=None)["why"] == "output_headroom:allowance_invalid"


def test_deadline_prefers_measured_throughput_then_scales_then_keeps_the_base():
    assert budget.transport_deadline(180, None, 4096)["basis"] == "profile_timeout"
    assert budget.transport_deadline(180, 2048, 2048)["seconds"] == 180
    assert budget.transport_deadline(180, 2048, 86)["seconds"] == 180  # a small measured task is not given a longer wall
    scaled = budget.transport_deadline(180, 2048, 4096)
    assert (scaled["seconds"], scaled["basis"]) == (360, "profile_timeout_scaled_to_allowance")
    measured = budget.transport_deadline(180, 2048, 8192, {"done_reason": "length", "output_tokens": 4096, "total_ms": 100000})
    assert (measured["seconds"], measured["basis"]) == (280, "prior_length_total_ms_and_output_tokens")
    stopped = budget.transport_deadline(180, 2048, 4096, {"done_reason": "stop", "output_tokens": 10, "total_ms": 1000})
    assert stopped["basis"] == "profile_timeout_scaled_to_allowance"


def test_uncalibrated_body_asks_4096_with_its_basis_and_unavailable_sigma_kept_apart():
    request = body_request()
    write = request["write_budget"]
    assert request["payload"]["options"]["num_predict"] == write["num_predict"] == 4096
    assert (write["form"], write["source"], write["reason"]) == ("holes:body", "profile", "uncalibrated")
    allowance = write["reply_allowance"]
    assert (allowance["original"], allowance["effective"], allowance["factor"]) == (2048, 4096, 2)
    assert allowance["available"] > 4096 and allowance["limited_by"] is None
    assert "program_sigma" not in write  # the structural score is never reported as σ
    assert write["score"] > 0
    assert (request["timeout_seconds"], request["transport_deadline"]["basis"]) == (360, "profile_timeout_scaled_to_allowance")
    standing = {"standing": "unavailable", "sigma": None, "regime": None, "why": "stand_in"}
    assert contract.call_payload(whole_body(), "clamp", PROFILE, "ollama", program_sigma=standing)["write_budget"]["program_sigma"] == standing


def test_length_stop_retries_once_at_8192_with_measured_deadline_and_cause():
    request = body_request()
    seen = []

    def send(endpoint, payload, timeout_s, api):
        seen.append((payload["options"]["num_predict"], timeout_s))
        if len(seen) == 1:
            return '{"holes":{"body":[', {"done_reason": "length", "output_tokens": 4096, "total_ms": 100000}
        return "{}", {"done_reason": "stop", "output_tokens": 7}

    entries, _reply, code = contract._ask(send, "e", "ollama", 180, whole_body(), "clamp", PROFILE, None, request)
    assert entries[0]["fill"] == "truncated"
    assert seen == [(4096, 360), (8192, 280)]
    again = entries[1]["write_budget"]
    assert (again["truncated_at"], again["num_predict"]) == (4096, 8192)
    assert again["retry"] == {"cause": "output_allowance_spent", "done_reason": "length", "allowance": 8192}
    assert entries[1]["transport_deadline"]["basis"] == "prior_length_total_ms_and_output_tokens"
    assert code != contract.decisions.REPLY_BUDGET


def test_a_record_without_the_policy_keeps_its_original_meaning():
    plain = frozen()
    request = body_request(plain)
    assert request["payload"]["options"]["num_predict"] == 2048
    assert "reply_allowance" not in request["write_budget"] and "timeout_seconds" not in request
    assert contract._larger_reply(request, plain) == 4096
    explicit = contract.call_payload(whole_body(), "clamp", PROFILE, "ollama", reply_tokens=3000)
    assert explicit["payload"]["options"]["num_predict"] == 3000  # an explicit allowance is never scaled again
    other = contract.MODELS["qwen3-coder-next"]
    assert contract.call_payload(whole_body(), "clamp", other, "ollama")["payload"]["options"]["num_predict"] == 16384


def test_measured_form_is_doubled_and_stays_smaller_than_the_fallback():
    code, built = contract.seat_contract(json.loads((EXAMPLES / "usage-bill.form.json").read_text()))
    assert code == "ok"
    request = contract.call_payload(built, "total_cents.excess_units", PROFILE, "ollama")
    write = request["write_budget"]
    assert write["source"] == "measured" and write["form"] == "holes:expr"
    allowance = write["reply_allowance"]
    assert allowance["effective"] == 2 * allowance["original"] == write["num_predict"]
    assert allowance["effective"] < body_request()["write_budget"]["num_predict"]


def test_near_context_limit_keeps_the_original_and_only_refuses_what_never_fit():
    first = body_request()
    prompt_bytes = first["context"]["prompt_bytes"]

    def at(room):
        record = {**PROFILE, "context_limit": prompt_bytes + budget.FRAMING_TOKENS + room, "options": {**PROFILE["options"], "num_ctx": 1024}}
        return contract.call_payload(whole_body(), "clamp", record, "ollama")

    cut = at(3000)["write_budget"]["reply_allowance"]
    assert (cut["effective"], cut["limited_by"], cut["applied"]) == (3000, "context", True)
    only = at(2048)
    assert only["payload"]["options"]["num_predict"] == 2048 and only["write_budget"]["reply_allowance"]["applied"] is False
    assert at(2047) == "context_over_capacity"


def test_transport_failure_names_the_deadline_apart_from_an_allowance_spent(monkeypatch):
    request = body_request()
    clock = iter([0.0, 361.0])
    monkeypatch.setattr(contract.time, "monotonic", lambda: next(clock))

    def refuse(*_args):
        raise TransportError("unreachable: timed out")

    entry, reply = contract._sent(refuse, "e", "ollama", 180, "clamp", request)
    assert reply is None and entry["transport"] == "unreachable: timed out"
    assert entry["transport_cause"] == "deadline" and entry["transport_deadline"]["wall_seconds"] == 360
    clock = iter([0.0, 0.2])
    monkeypatch.setattr(contract.time, "monotonic", lambda: next(clock))
    assert contract._sent(refuse, "e", "ollama", 180, "clamp", request)[0]["transport_cause"] == "other"
    clock = iter([0.0, 0.1])
    monkeypatch.setattr(contract.time, "monotonic", lambda: next(clock))
    cut = lambda *_args: ('{"holes":', {"done_reason": "length", "output_tokens": 4096})
    stopped, _ = contract._sent(cut, "e", "ollama", 180, "clamp", request)
    assert stopped["fill"] == "truncated" and "transport_cause" not in stopped


def test_local_seats_share_the_policy_through_the_public_ask_and_judge_seat():
    chat = FakeChat('{"answer": {"decision": "yes"}}')
    result = local_calls.ask(KEY, "Compare the supplied intent.", FORM, "project_translation_review", chat=chat)
    assert result["outcome"] == "admitted"
    assert chat.payloads[0]["options"]["num_predict"] == 4096
    assert chat.timeouts == [360.0]
    allowance = result["request"]["reply_allowance"]
    assert (allowance["original"], allowance["effective"]) == (2048, 4096)
    assert result["records"]["records"][0]["telemetry"]["reply_allowance"] == allowance
    other = FakeChat('{"answer": {"decision": "no"}}')
    local_calls.ask("qwen3-coder-next", "Compare.", FORM, "taste-choice", chat=other)
    assert other.payloads[0]["options"]["num_predict"] == 4096 and "reply_allowance" not in run.plan(
        daemon._seat(find_cassette("receiver"), contract.MODELS["qwen3-coder-next"]), {"record": "x"}, {"answer": FORM})
    judge = run.plan(daemon._seat(find_cassette("daemon-judge"), PROFILE), {"record": "x"}, {"answers": FORM})
    assert judge["payload"]["options"]["num_predict"] == 2048 and judge["reply_allowance"]["original"] == 1024
    assert judge["timeout_s"] == 180  # 2048 is the allowance the profile's wall was set for


def test_receiver_seat_keeps_a_near_limit_original_and_refuses_only_what_cannot_fit():
    from tests.test_interface_budget import inputs

    kwargs = {"form": interface_budget.SINGLE_BODY, "method": "read", "thinking": True, "schema": {"enum": ["x"]}}
    messages = [{"content": "Write the body."}]
    prompt_bytes = interface_budget.plan(KEY, PROFILE, *inputs(), messages, **kwargs)["context"]["prompt_bytes"]

    def at(room):
        record = {**PROFILE, "context_limit": prompt_bytes + budget.FRAMING_TOKENS + room, "options": {**PROFILE["options"], "num_ctx": 1024}}
        return interface_budget.plan(KEY, record, *inputs(), messages, **kwargs)

    only = at(2048)
    assert only["outcome"] == "ready" and only["options"]["num_predict"] == 2048
    assert only["write_budget"]["reply_allowance"]["limited_by"] == "context"
    assert at(2047)["code"] == "interface:context_budget"
    clipped = at(5000)
    assert clipped["options"]["num_predict"] == 5000
    assert clipped["write_budget"]["receiver_reply_floor"]["limited_by"] == "context_reply_room"
    measured = interface_budget.plan(KEY, PROFILE, *inputs(), [{"content": "Implement the declared method."}], thinking=True)
    assert measured["write_budget"]["receiver_reply_floor"]["estimate"] < 2048
    assert measured["options"]["num_predict"] == 16384 and measured["timeout_seconds"] == 3360
    first = interface_budget.plan(KEY, PROFILE, *inputs(), messages, **kwargs)
    assert first["timeout_seconds"] == 3360 and first["transport_deadline"]["basis"] == "profile_timeout_scaled_to_allowance"
    legacy = interface_budget.plan(KEY, frozen(receiver_reply_floor=None), *inputs(), messages, **kwargs)
    assert legacy["options"]["num_predict"] == 2048 and legacy["timeout_seconds"] == 420
    assert legacy["transport_deadline"]["basis"] == "existing_interface_http_deadline"


def test_receiver_length_retry_cause_follows_the_reported_count_like_the_writer_seat():
    from tests.test_interface_budget import inputs

    kwargs = {"form": interface_budget.SINGLE_BODY, "method": "read", "thinking": True, "schema": {"enum": ["x"]}}
    messages = [{"content": "Write the body."}]
    first = interface_budget.plan(KEY, PROFILE, *inputs(), messages, **kwargs)["options"]["num_predict"]

    def retry(telemetry):
        plan = interface_budget.plan(KEY, PROFILE, *inputs(), messages, previous_limit=first, previous_telemetry=telemetry, **kwargs)
        assert plan["outcome"] == "ready" and plan["options"]["num_predict"] == 2 * first
        return plan["write_budget"]

    assert retry({"done_reason": "length", "output_tokens": first})["retry_cause"] == "output_allowance_spent"
    assert retry(None)["retry_cause"] == "output_allowance_spent"  # no reply carried: the original receipt
    lower = retry({"done_reason": "length", "output_tokens": 300})
    assert (lower["retry_cause"], lower["previous_output_tokens"]) == ("backend_length_stop", 300)
    for unusable in ({"done_reason": "length"}, {"done_reason": "length", "output_tokens": 0}):
        missing = retry(unusable)
        assert missing["retry_cause"] == "backend_length_stop" and "previous_output_tokens" not in missing
    assert contract._length_retry(8192, 4096, {"output_tokens": 300})["cause"] == retry({"output_tokens": 300})["retry_cause"]


def test_archived_field_lengths_production_decision_against_its_recorded_baseline():
    """The archived ordinary request recorded the profile's own 2048-token allowance. The production profile asks for the
    same request with that allowance doubled once, and a reported length stop retries at twice that."""
    import tarfile

    archive = Path(__file__).resolve().parents[1] / "experiments/transfer-20261113/results/local4b-construction-03/evidence.tar.gz"
    base = "campaign/recipients/17-field_lengths-relevant/"
    with tarfile.open(archive) as tar:
        recorded = json.load(tar.extractfile(base + "process/wire/call_0004.json"))["request"]
        unit = json.load(tar.extractfile(base + "project/attempt_00/round_01/contract.json"))
    original = json.loads(recorded["messages"][0]["content"])
    repair = {**original["repair"], "learning": original["learning"]}
    name = original["target"]
    historic = contract.call_payload(unit, name, frozen(), "ollama", repair)
    production = contract.call_payload(unit, name, PROFILE, "ollama", repair)
    assert historic["payload"]["options"] == recorded["options"]
    assert recorded["options"]["num_predict"] == 2048
    assert production["payload"]["options"] == {**recorded["options"], "num_predict": 4096}
    assert production["payload"]["messages"] == historic["payload"]["messages"]
    assert production["payload"]["format"] == historic["payload"]["format"]
    assert contract._larger_reply(historic, frozen()) == 4096
    assert contract._larger_reply(production, PROFILE) == 8192


def test_length_retry_cause_needs_the_counted_allowance_not_the_backend_reason_alone():
    """``done_reason`` ``length`` is the backend's reason. Only a reported count reaching the replaced allowance says the
    allowance was spent; a smaller count or no usable count does not, and an unattached record keeps its receipt."""
    request = body_request()
    first = request["write_budget"]["num_predict"]
    assert first == 4096

    def retry(telemetry):
        return contract.call_payload(whole_body(), "clamp", PROFILE, "ollama", reply_tokens=8192, previous_telemetry=telemetry)["write_budget"]["retry"]

    spent = {"cause": "output_allowance_spent", "done_reason": "length", "allowance": 8192}
    assert retry({"done_reason": "length", "output_tokens": first}) == spent
    assert retry(None) == spent  # no reply carried: the original receipt
    below = retry({"done_reason": "length", "output_tokens": 300})
    assert below == {**spent, "cause": "backend_length_stop", "previous_output_tokens": 300}
    for unusable in ({"done_reason": "length"}, {"done_reason": "length", "output_tokens": 0}, {"done_reason": "length", "output_tokens": True}):
        refused = retry(unusable)
        assert refused["cause"] == "backend_length_stop" and "previous_output_tokens" not in refused
    # The retry itself is unchanged by the label: the same doubled allowance goes on the wire.
    assert contract.call_payload(whole_body(), "clamp", PROFILE, "ollama", reply_tokens=8192, previous_telemetry={"done_reason": "length"})["payload"]["options"]["num_predict"] == 8192
    # An exact-cap stop at the profile's own 2048 is still a spent allowance, apart from a context refusal and a timeout.
    plain = frozen()
    exact = contract.call_payload(whole_body(), "clamp", plain, "ollama", reply_tokens=4096, previous_telemetry={"done_reason": "length", "output_tokens": 2048})
    assert exact["write_budget"]["truncated_at"] == 2048 and exact["write_budget"]["retry"]["cause"] == "output_allowance_spent"
    assert contract.call_payload(whole_body(), "clamp", {**PROFILE, "context_limit": 100, "options": {**PROFILE["options"], "num_ctx": 100}}, "ollama") == "context_over_capacity"


def test_a_profile_without_a_reply_budget_keeps_its_provider_defaults():
    """No ``num_predict`` is no allowance to scale: the openai wire sends none (its own default), and the adaptive Ollama
    wire names the missing option rather than asking for ``None``."""
    local = {"name": "local-openai", "options": {}}
    request = contract.call_payload(whole_body(), "clamp", local, "openai")
    assert isinstance(request, dict) and "max_tokens" not in request["payload"] and "timeout_seconds" not in request
    headroom = {**PROFILE, "options": {"temperature": 0, "num_ctx": 16384}}
    assert contract.call_payload(whole_body(), "clamp", headroom, "ollama") == "context_options_invalid"
    assert contract.call_payload(whole_body(), "clamp", headroom, "openai")["write_budget"]["reply_allowance"]["why"] == "output_headroom:allowance_invalid"
