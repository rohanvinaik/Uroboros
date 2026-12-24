"""uroboros.harness.harvest — the line's measured record, as calibration and as curriculum
(docs/ARCHITECTURE.md, The build, item 4).

Forward, the σ-gap ranks a learner; backward, the same verified evidence trains it.

row      One per write call, appended to RUN/round_NN/calibration.jsonl:
         {"model": <model key>, "form": "holes:expr" | "holes:body" | "holes:<kinds joined by +>" | "choices" | "ast",
          "qualname": str, "score": int, "prompt_chars": int, "thinking": bool, "output_tokens": int | None,
          "prompt_tokens": int | None, "done_reason": str | None, "fill": "<fill code>",
          "route": "done" | "handback" | "skipped", "ending": str,
          "sigma": {"total_mutants": int | None, "killed": int | None, "minimal_test_count": int | None},
          "sigma_reference": int | None, "sigma_regime": str | None, "route_by": "sigma" | "form",
          "correct": bool}
         ``sigma`` is Detective's measure of the WRITTEN code; ``sigma_reference`` is σ of P, the intended program,
         measured on the premises' reference before any code (``harness.sigma``), under ``sigma_regime``
         (``examples:teaching`` or ``examples:intent_calls``; σ values of different regimes are never compared).
         ``route_by`` says whether the route read σ or, with σ unmeasured, only the reply form.
         ``correct``: the fill was admitted, its function routed done, and every junction verdict on it was entailed
         or outside_domain. The write call's own fields are known when it returns; route, ending, sigma and correct
         when Detective and the junction have read the function.
example  One verified training pair:
         {"model", "form", "qualname", "messages": [...], "format": {...}, "reply": "<the raw reply>",
          "sigma": {...}, "run": "<round folder>"}
"""

from __future__ import annotations

import json
from pathlib import Path


def plays(runs: list) -> list:
    """The play folders of the given runs, in order, each once: a run's ``round_NN`` folders, sorted, or the folder
    itself when it has none (a play folder given directly)."""
    out: list = []
    seen: set = set()
    for run in runs:
        rounds = sorted(p for p in Path(run).glob("round_*") if p.is_dir())
        for folder in rounds or [Path(run)]:
            if folder.resolve() not in seen:
                seen.add(folder.resolve())
                out.append(folder)
    return out


def _jsonl(path: Path) -> list | None:
    """The records of one ``.jsonl`` file, in order: ``[]`` when there is no such file, ``None`` when it cannot be read
    or a line is not JSON."""
    if not path.exists():
        return []
    try:
        return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    except (OSError, ValueError):
        return None


def read_rows(runs: list) -> list | str:
    """Every calibration row the runs recorded, as ``(play folder, row)`` in order; or ``unreadable:<path>`` (a run that
    is not a folder, or a ``calibration.jsonl`` that cannot be read as JSON lines)."""
    found: list = []
    for run in runs:
        if not Path(run).is_dir():
            return f"unreadable:{run}"
    for folder in plays(runs):
        rows = _jsonl(folder / "calibration.jsonl")
        if rows is None:
            return f"unreadable:{folder / 'calibration.jsonl'}"
        found += [(folder, row) for row in rows]
    return found


def reply_format(request: object) -> dict | None:
    """The reply schema a request held its model to, on either wire (``model.request_payload``): Ollama's ``format``,
    or the OpenAI wire's ``response_format.json_schema.schema``; None when it holds none."""
    if not isinstance(request, dict):
        return None
    if isinstance(request.get("format"), dict):
        return request["format"]
    wrapped = request.get("response_format")
    schema = (wrapped.get("json_schema") or {}).get("schema") if isinstance(wrapped, dict) else None
    return schema if isinstance(schema, dict) else None


def pair(folder: Path, row: object, call: object) -> tuple:
    """One correct row paired with the exact request its own write call sent (pure): ``call`` is the ``calls.jsonl``
    entry at the row's index, since a play writes the two files one-to-one, in the same order (a truncated call and
    its retry share a qualname, so a qualname cannot pair them). ``("paired", example)``, or why not: ``not_correct``
    (the row is not ``correct: true``) · ``no_call`` (no entry at its index, or one for another function, or one whose
    fill is not ``filled``) · ``no_request`` (the call does not record its request: ``calls.jsonl``'s ``"request"``,
    the payload sent, with its ``messages`` and its reply schema, ``reply_format``) · ``no_reply`` (the call holds no
    raw reply). Nothing is reconstructed: a pair is the request and the reply exactly as they were."""
    if not isinstance(row, dict) or row.get("correct") is not True or not isinstance(row.get("qualname"), str):
        return "not_correct", None
    if not isinstance(call, dict) or call.get("qualname") != row["qualname"] or call.get("fill") != "filled":
        return "no_call", None
    request = call.get("request")
    if not isinstance(request, dict) or not isinstance(request.get("messages"), list) or reply_format(request) is None:
        return "no_request", None
    if not isinstance(call.get("reply"), str):
        return "no_reply", None
    example = {
        "model": row.get("model"),
        "form": row.get("form"),
        "qualname": row["qualname"],
        "messages": request["messages"],
        "format": reply_format(request),
        "reply": call["reply"],
        "sigma": row.get("sigma"),
        "run": str(folder),
    }
    return "paired", example


def _harvest(runs: list) -> tuple:
    """``(examples, unpaired)``: the verified pairs, each once by its request and reply, and a count per reason of the
    correct rows that could not be paired. Row i pairs with call i; a play whose two files differ in length is not
    one-to-one, and its correct rows are ``misaligned``. An unreadable play adds nothing."""
    examples: list = []
    seen: set = set()
    unpaired: dict = {}
    for folder in plays(runs):
        rows, calls = _jsonl(folder / "calibration.jsonl"), _jsonl(folder / "calls.jsonl")
        if rows is None or calls is None:
            continue
        if len(rows) != len(calls):
            correct = sum(1 for row in rows if isinstance(row, dict) and row.get("correct") is True)
            unpaired["misaligned"] = unpaired.get("misaligned", 0) + correct
            continue
        for row, call in zip(rows, calls, strict=True):
            code, example = pair(folder, row, call)
            if code == "not_correct":
                continue
            if code != "paired":
                unpaired[code] = unpaired.get(code, 0) + 1
                continue
            key = json.dumps([example["messages"], example["format"], example["reply"]], sort_keys=True, ensure_ascii=False)
            if key not in seen:
                seen.add(key)
                examples.append(example)
    return examples, unpaired


def collect(runs: list[Path]) -> list:
    """Every verified (request, fill) pair in the given run folders: a fill whose row is ``correct``, paired with
    the exact request ``calls.jsonl`` recorded for it, as ``example`` records.

    A run folder's plays are its ``round_NN`` folders (or the folder itself, given a play). Row i of a play's
    ``calibration.jsonl`` pairs with line i of its ``calls.jsonl`` (``pair``). A correct row whose call recorded no
    request yields nothing, since a reconstructed request is not the one the model answered, and neither does a play
    whose two files are not one-to-one. The same request and reply given twice (one run named twice, or a run and its
    round) is one example."""
    return _harvest(runs)[0]


def harvest_command(runs: list, out_path: Path) -> int:
    """``harvest RUN... --out FILE``: the verified pairs (``collect``) written to ``FILE`` as JSON lines, one example
    each, with their count per model and form, and the count of correct rows that could not be paired, by reason.
    Exit codes: 0 harvested · 1 no verified pair (nothing is written) · 2 unreadable (a run, or a play's
    ``calibration.jsonl`` or ``calls.jsonl``)."""
    for run in runs:
        if not Path(run).is_dir():
            print(f"unreadable:{run}")
            return 2
    for folder in plays(runs):
        for name in ("calibration.jsonl", "calls.jsonl"):
            if _jsonl(folder / name) is None:
                print(f"unreadable:{folder / name}")
                return 2
    examples, unpaired = _harvest(runs)
    for reason, count in sorted(unpaired.items()):
        print(f"unpaired {reason}\t{count}")
    if not examples:
        print("no_examples")
        return 1
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("".join(json.dumps(example, ensure_ascii=False) + "\n" for example in examples))
    counts: dict = {}
    for example in examples:
        counts[(str(example["model"]), str(example["form"]))] = counts.get((str(example["model"]), str(example["form"])), 0) + 1
    for (model_key, form), count in sorted(counts.items()):
        print(f"{model_key}\t{form}\t{count}")
    print(f"harvested {len(examples)} into {out_path}")
    return 0
