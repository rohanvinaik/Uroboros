"""Ask a standalone public history question through the same local 4B transport."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
import time

from variation import MODEL, ROOT, live_preflight, load, serialized_model, sha, write

QUESTION = (
    "Start a new counter. Two labels print. Then a new roll is installed. "
    "Read the count just after the roll switch. What should total() return?"
)
CALL_QUESTION = (
    "Start a new counter. Call printed() twice. Call switch_roll() once. "
    "Then call total(). What should total() return?"
)
ALTERNATIVES = {
    0: "0 means the count reads zero.",
    2: "2 means the count still reads two.",
    "undecided": "The string undecided means the request does not settle what it reads.",
}


def wire(brief, options, independent, encoding, history):
    question = QUESTION if history == "events" else CALL_QUESTION
    if encoding == "neutral":
        mapping = dict(zip("ABC", (2, "undecided", 0) if independent else (0, 2, "undecided"), strict=True))
        visible_order = "CBA" if independent else "ABC"
        schema_order = "ABC" if independent else "CBA"
        values = {0: "the integer 0", 2: "the integer 2",
                  "undecided": "undecided because the request does not settle the answer"}
        labels = [f"{label} represents {values[mapping[label]]}." for label in visible_order]
    else:
        schema_order = ("undecided", 2, 0) if independent else (0, 2, "undecided")
        mapping = {item: item for item in schema_order}
        labels = [ALTERNATIVES[item] for item in schema_order]
    options_text = " ".join(labels)
    request = (
        "Answer the question using the original request and the stated history. "
        "Return JSON with exactly one field, answer.\n\n"
        f"Original request\n{brief}\n"
        f"History question\n{question}\n\n"
        f"Alternatives\n{options_text}"
    )
    schema = {
        "type": "object", "additionalProperties": False, "required": ["answer"],
        "properties": {"answer": {"enum": list(schema_order)}},
    }
    if encoding == "neutral":
        schema["properties"]["answer"]["type"] = "string"
    return {
        "model": MODEL, "messages": [{"role": "user", "content": request}],
        "stream": False, "options": options, "format": schema, "think": False, "keep_alive": "5m",
    }, mapping


def run_one(chat, request, mapping, endpoint, timeout, api, fail_type):
    start = time.monotonic()
    try:
        response, telemetry = chat(endpoint, request, timeout, api)
        try:
            value = json.loads(response)["answer"]
        except (KeyError, TypeError, json.JSONDecodeError):
            value = None
        admitted = type(value) in (int, str) and value in mapping
        disposition = {
            "standing": "admitted" if admitted else "unadmitted",
            "answer_label": value, "answer": mapping[value] if admitted else None,
            "reply": response, "telemetry": telemetry,
        }
    except fail_type as failure:
        disposition = {"standing": "transport_fault", "error": str(failure)}
    return {
        "request": request, "typed_mapping": [{"label": label, "value": value} for label, value in mapping.items()],
        "elapsed_s": round(time.monotonic() - start, 3), **disposition,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--encoding", choices=("mixed", "neutral"), default="mixed")
    parser.add_argument("--history", choices=("events", "calls"), default="events")
    args = parser.parse_args()
    live_preflight(args.revision)
    from uroboros.harness import model

    measurements = ROOT / "measurements" / args.revision[:12]
    source_bundle = Path(load(measurements / "interleave/live/j.json")["bundle"])
    role_receipt = source_bundle / "raw/run/receiver_roles.json"
    shell = load(role_receipt)["calls"][0]["request"]
    options = shell["payload"]["options"]
    experiment = measurements / "communication"
    if (args.encoding, args.history) != ("mixed", "events"):
        experiment = experiment / f"{args.encoding}-{args.history}"
    experiment.mkdir(parents=True, exist_ok=True)
    with serialized_model():
        for cell in ("h", "i"):
            destination = experiment / f"{cell}.json"
            if destination.exists():
                raise FileExistsError(destination)
            original = ROOT / "final/public" / cell / "brief.txt"
            brief = original.read_text()
            result = {
                "standing": "communication_only_no_build", "cell": cell, "revision": args.revision,
                "source_brief_sha256": sha(original), "transport_options_receipt_sha256": sha(role_receipt),
                "model": MODEL, "model_digest": "d8b0f5e9760c",
                "question": QUESTION if args.history == "events" else CALL_QUESTION,
                "encoding": args.encoding, "history": args.history,
                "fresh_at_utc": datetime.now(UTC).isoformat(),
                "calls": [
                    run_one(model.chat, *wire(brief, options, independent, args.encoding, args.history),
                            shell["endpoint"], shell["timeout_s"], shell["api"], model.TransportError)
                    for independent in (False, True)
                ],
            }
            first, independent = result["calls"]
            result["independent_agreement"] = (
                first["standing"] == independent["standing"] == "admitted"
                and first["answer"] == independent["answer"]
            )
            write(destination, result)
            print(cell, result["standing"], first.get("answer"), independent.get("answer"), flush=True)
    live_preflight(args.revision)


if __name__ == "__main__":
    main()
