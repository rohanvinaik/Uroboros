"""Measure the same archived JSON reply against three writer grammars, without inference.

Run with the timed native character-grammar probe and a new receipt path. Each
process measures conversion, initialization plus character acceptance, CPU and
peak resident memory. Rotate arm order across three repetitions. Replay source
boundaries and maximum-size histories separately from the matched timing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
import resource
import statistics
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import probe_writer_source_handoff as handoff

from uroboros.harness import inquiry_schema, writer_source

HERE = Path(__file__).resolve().parent
CONTROLS = {
    "exact": ("local4b-writer-pruned-history-01", "7e89dc1ebaff761d371809c62974d759c9fa1ba955e826917a95f4b04725dc8d"),
    "previous": ("local4b-writer-pruned-trivia-01", "367caf693f34666945077747a414015c6aaf88cdc0eb3123eca2864a17f5d66a"),
}


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _wire(name, digest):
    path = HERE / "results" / name / "evidence.tar.gz"
    if _sha(path.read_bytes()) != digest:
        raise ValueError("writer_grammar:changed_control")
    with tarfile.open(path) as archive:
        row = json.load(archive.extractfile("campaign/wire/call_0000.json"))
    if row["content"] != row["raw_response"]["message"]["content"]:
        raise ValueError("writer_grammar:wire_mismatch")
    return row


def _native(path):
    """One fresh Python child per native run isolates RUSAGE_CHILDREN counters."""
    completed = subprocess.run([path], input=sys.stdin.buffer.read(), capture_output=True, timeout=75, check=True)
    if completed.stderr:
        raise ValueError("writer_grammar:native_diagnostic:" + completed.stderr.decode())
    data = json.loads(completed.stdout)
    grammar = data["grammar"].encode()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"conversion_ns": data["conversion_ns"], "samples": data["samples"],
            "grammar_bytes": len(grammar), "grammar_sha256": _sha(grammar),
            "peak_rss_bytes": int(usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024)),
            "user_seconds": usage.ru_utime, "system_seconds": usage.ru_stime}


def _measure(probe, schema, samples):
    request = {"schema": schema, "samples": [{"id": label, "json": wire} for label, wire, _ in samples]}
    completed = subprocess.run([sys.executable, __file__, "_native", str(probe)], input=_json(request),
                               capture_output=True, text=True, timeout=85, check=True)
    if completed.stderr:
        raise ValueError("writer_grammar:measurement_diagnostic:" + completed.stderr)
    result = json.loads(completed.stdout)
    if [(v["id"], v["accepted"]) for v in result["samples"]] != [(k, expected) for k, _, expected in samples]:
        raise ValueError("writer_grammar:native_acceptance_mismatch")
    wire = _json(schema).encode()
    return {"schema_sha256": _sha(wire), "schema_bytes": len(wire), **result}


def _maximum_histories(sizes):
    probe = handoff.definition
    frozen = probe.writer.inputs()
    unit, name = frozen["unit"], probe.writer.TARGET
    base = probe._plan(frozen)
    basis = probe.contract.contract_digest(unit)
    history, samples = [], []
    for size, (key, padding) in zip(sizes, (("x", "\\"), ("y", '"'), ("z", "\t")), strict=True):
        prefix, end = base["header"] + "#" + key, "\n    return f'{text}'"
        source = prefix + padding * (size - len(prefix) - len(end)) + end
        refusal = writer_source._convert(unit, name, base, {"definition": source})
        if refusal["code"] != "writer_source:execution_policy:inquiry:syntax_not_allowed:JoinedStr":
            raise ValueError("writer_grammar:history_changed")
        row = {"qualname": name, "reply": _json({"definition": source}), "source_repair": refusal}
        history.append(writer_source.history_row(row, basis, name))
        samples.extend(((key + "_exact", _json({"definition": source}), False),
                        (key + "_padded", _json({"definition": source + "\r\n\t "}), False),
                        (key + "_changed", _json({"definition": source.replace("{text}", "{text!r}")}), True)))
    form, evidence = writer_source._pruned_form(unit, name, base, history)
    if len(evidence) != len(history) or len(_json(form).encode()) > inquiry_schema.MAX_SCHEMA_BYTES:
        raise ValueError("writer_grammar:production_budget")
    return form, samples, evidence


def run(probe, reps):
    if reps < 3 or reps % 3:
        raise ValueError("Use a positive multiple of three repetitions to balance arm order.")
    wires = {arm: _wire(*control) for arm, control in CONTROLS.items()}
    reference = wires["previous"]["request"]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "replay"
        offline = handoff.execute(out, "behavioral", representation="definition", prune_history=True)
        planned = json.loads((out / "request.json").read_bytes())
    requests = {**{arm: row["request"] for arm, row in wires.items()}, "production": planned}
    if (offline["model_calls"] or any({**value, "format": reference["format"]} != reference for value in requests.values())):
        raise ValueError("writer_grammar:changed_request")
    measured = wires["previous"]["content"]
    samples = [("archived_response", measured, True)]
    files = [probe, Path(inquiry_schema.__file__), Path(writer_source.__file__), Path(__file__)]
    libraries = [Path("/opt/homebrew/opt/llama.cpp/lib") / name for name in ("libllama-common.0.dylib", "libllama.0.dylib")]
    files.extend(path for path in libraries if path.exists())
    hashes = {str(path): _sha(path.read_bytes()) for path in files}
    order = list(requests)
    random.Random(109).shuffle(order)
    runs = []
    for rep in range(reps):
        for arm in order:
            runs.append({"rep": rep + 1, "arm": arm, **_measure(probe, requests[arm]["format"], samples)})
        order = [*order[1:], order[0]]
    stem = json.loads(wires["exact"]["content"])["definition"].rstrip(" \t\r\n")
    room = inquiry_schema.MAX_SOURCE - len(stem)
    mixed = (" " * 31 + "x") * (room // 32) + "x" * (room % 32)
    source_cases = [("archived_newline", stem + "\n", False), ("max_blank", stem + " " * room, False),
                    ("max_early_change", stem + "x" + " " * (room - 1), True),
                    ("max_late_change", stem + " " * (room - 1) + "x", True),
                    ("max_dense", stem + "x" * room, True), ("max_mixed", stem + mixed, True),
                    ("over_limit", stem + "x" * (room + 1), False)]
    boundaries = _measure(probe, planned["format"], [(k, _json({"definition": v}), e) for k, v, e in source_cases])
    stress = []
    for sizes in ((1024, 1024, 1024), (1022, 1023, 1024)):
        form, cases, evidence = _maximum_histories(sizes)
        stress.append({"source_bytes": sizes, "exclusions": evidence, **_measure(probe, form, cases)})
    if hashes != {str(path): _sha(path.read_bytes()) for path in files}:
        raise ValueError("writer_grammar:basis_changed")
    medians = {arm: statistics.median(r["samples"][0]["grammar_parse_and_accept_ns"] for r in runs if r["arm"] == arm)
               for arm in requests}
    return {"format": "uroboros.writer-grammar-cost/1", "status": "observed", "model_calls": 0,
            "platform": platform.platform(), "basis": hashes, "archives": CONTROLS,
            "reply_sha256": _sha(measured.encode()), "definition_characters": len(json.loads(measured)["definition"]),
            "held_request_sha256": _sha(_json({k: v for k, v in reference.items() if k != "format"}).encode()),
            "runs": runs, "median_parse_accept_ns": medians, "boundaries": boundaries, "maximum_histories": stress}


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "_native":
        print(json.dumps(_native(sys.argv[2])))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--probe", type=Path, required=True)
        parser.add_argument("--out", type=Path, required=True)
        parser.add_argument("--repetitions", type=int, default=3)
        args = parser.parse_args()
        if args.out.exists():
            parser.error("Choose a new receipt path.")
        receipt = run(args.probe.resolve(), args.repetitions)
        with args.out.open("x") as stream:
            stream.write(json.dumps(receipt, indent=1) + "\n")
        print(json.dumps(receipt["median_parse_accept_ns"]))
