"""What sizes a ``holes:body`` reply today, and what may and may not calibrate it (qwen3.5-4b, thinking off).

Grounded in the offline census of the repository's own receipts (experiments/stress-20261127/budget_owner_census.py).
No model is reached. The record under test is the profile without any output-headroom policy, so these facts hold whether or not
a profile also carries one: the form's own sizing is asked about, not a factor applied over it.

The structural score is a count over the prompt's contract context. It is a shape score, never σ, and nothing here
derives a reply size from σ.
"""

import io
import json
import tarfile
from pathlib import Path

from tests.test_inquiry_candidate_line import whole_body
from uroboros.harness import budget, contract

KEY = "qwen3.5-4b"
PROFILE = contract.MODELS[KEY]
ROOT = Path(__file__).resolve().parent.parent
MATCHED = ROOT / "experiments/transfer-20261113/results/local4b-writer-01/evidence.tar.gz"
FRAMING = 1024


def plain(**changes):
    record = {key: value for key, value in PROFILE.items() if key != "output_headroom"}
    return {**record, **changes}


def truncated_row(score=1145, tokens=2048):
    return {"score": score, "prompt_chars": 90576, "prompt_tokens": 29147, "output_tokens": tokens, "thinking": False,
            "correct": False, "fill": "truncated", "route": "skipped"}


def test_uncalibrated_body_reserves_the_profile_allowance_and_keeps_shape_and_sigma_apart():
    request = contract.call_payload(whole_body(), "clamp", plain(), "ollama")
    write = request["write_budget"]
    assert (write["form"], write["thinking"], write["source"], write["reason"]) == ("holes:body", False, "profile", "uncalibrated")
    assert request["payload"]["options"]["num_predict"] == write["num_predict"] == PROFILE["options"]["num_predict"]
    assert write["score"] == sum(write["parts"].values())  # the sum of syntax-tree and JSON node counts
    assert not [key for key in write if "sigma" in key]  # the score is not reported as σ, and σ did not size the reply


def test_a_length_stop_is_not_calibration_and_leaves_the_fallback_in_place():
    rows = [truncated_row(), truncated_row(286)]
    stats = budget.calibrate(rows, budget.DEFAULT_MARGIN)
    assert stats["plain"] is None and "plain" in stats["missing"]  # tokens spent at a cap measure nothing without a verified fate
    record = plain(write_calibration={"holes:body": {"margin": 2.0, "rows": rows}})
    write = contract.call_payload(whole_body(), "clamp", record, "ollama")["write_budget"]
    assert (write["source"], write["reason"]) == ("profile", "uncalibrated:tokens_per_point")
    assert write["num_predict"] == PROFILE["options"]["num_predict"]
    assert budget.route(KEY, record, "holes:body") == "call"  # nor does it vote to split the function


def test_length_retry_doubles_once_and_never_leaves_the_window():
    first = contract.call_payload(whole_body(), "clamp", plain(), "ollama")
    original = first["write_budget"]["num_predict"]
    assert contract._larger_reply(first, plain()) == 2 * original
    retry = contract.call_payload(whole_body(), "clamp", plain(), "ollama", reply_tokens=2 * original)
    assert retry["payload"]["options"]["num_predict"] == 2 * original
    assert (retry["write_budget"]["truncated_at"], retry["write_budget"]["source"]) == (original, "profile")
    prompt_bytes = first["context"]["prompt_bytes"]

    def at(room):
        record = plain(context_limit=prompt_bytes + FRAMING + room, options={**PROFILE["options"], "num_ctx": 1024})
        request = contract.call_payload(whole_body(), "clamp", record, "ollama")
        return request, record

    request, record = at(original + 1000)
    assert contract._larger_reply(request, record) == original + 1000  # held to what the window leaves
    request, record = at(original)
    assert contract._larger_reply(request, record) is None  # no larger reply fits: stated, not invented


def test_the_matched_receipts_are_two_length_stops_at_the_profile_allowance():
    with tarfile.open(fileobj=io.BytesIO(MATCHED.read_bytes())) as archive:
        calls = {arm: json.load(archive.extractfile(f"campaign/{arm}/writer-call.json")) for arm in ("record", "compact")}
    for call in calls.values():
        write, telemetry = call["write_budget"], call["telemetry"]
        assert (write["form"], write["thinking"], write["source"], write["reason"], write["num_predict"]) == ("holes:body", False, "profile", "uncalibrated", 2048)
        assert (call["fill"], telemetry["done_reason"], telemetry["output_tokens"]) == ("truncated", "length", 2048)
    # the two prompts differ about fourteen-fold in size and score the same output ceiling: neither supplies a ratio
    assert calls["record"]["write_budget"]["score"] > 3 * calls["compact"]["write_budget"]["score"]
