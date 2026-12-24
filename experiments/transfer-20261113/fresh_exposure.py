"""Prospective first-writer exposure matching and offline donor acquisition.

Draft-contract renders are conditional on independent live confirmation. The
offline projection bypasses only the method's authority gate, creates no
confirmation or candidate observations, and cannot launch a recipient. Replay
selects points by input visibility alone, then observes the original sham
candidate under its unchanged confirmed donor authority.
"""

from __future__ import annotations

import ast
import hashlib
import json
import random
import shutil
import string
import subprocess
import sys
import tarfile
from itertools import pairwise
from pathlib import Path
from unittest.mock import patch

import controlled_inputs as historical
import run_transfer as transfer

from uroboros.harness import (
    budget,
    contract,
    detective,
    inquiry,
    learning,
    learning_questions,
    model,
    observer_bindings,
    premises,
)

ROOT = Path(__file__).resolve().parent / "fresh"
RECEIPT = ROOT / "first-writer-exposure.json"
MEMORY = ROOT / "matched-escape-sham.json"
TASKS = ("longest_field", "leading_empty_fields")
SEED = 90145
LIMIT = 384
DONOR = "character_count"
DONOR_ROOT = "campaign/donors/character_count/project/attempt_00/round_00/"
DONOR_CALL = DONOR_ROOT + "calls.jsonl"
DONOR_CONTRACT = DONOR_ROOT + "contract.json"
DONOR_CONFIRMED = "campaign/confirmations/character_count/confirmed.contract.json"
QWEN = "d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04"
SENTINEL = "<|im_end|>"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def _json(value):
    return json.dumps(value, ensure_ascii=False, indent=1)


def _request(unit, task, memory):
    known = premises.state(unit, task)
    if known not in ("known", "premises:unconfirmed"):
        raise ValueError("fresh_exposure:premise_state")
    planned = _initial_plan(unit, task, memory, known)
    if planned["question_count"] or planned["rejected"] or planned["family"]["scope"] != "unenumerated":
        raise ValueError("fresh_exposure:unexpected_plan")
    repair = {"rejected": [], "learning": contract._learning_context(planned)} if planned["constraints"] else None
    record = contract.MODELS[transfer.MODEL]
    profile = {**record, "write_calibration": budget.profile_calibration(transfer.MODEL, record)}
    with model.temperature_policy(transfer.TEMPERATURE):
        payload = contract.call_payload(unit, task, profile, "ollama", repair)
    if isinstance(payload, str):
        raise TypeError("fresh_exposure:writer_refused:" + payload)
    return payload["payload"], planned


def _initial_plan(unit, task, memory, known):
    if known == "known":
        return learning_questions.plan(unit, task, memory, budget=historical.COMMON["learning_budget"])
    # Conditional on future confirmation. This touches no contract or memory and
    # preserves the same production planner and output formatting.
    with patch.object(learning_questions, "_unit_problem", return_value=None):
        return learning_questions.plan(unit, task, memory, budget=historical.COMMON["learning_budget"])


def _sent(request):
    [message] = request["messages"]
    context = json.loads(message["content"])
    return message["content"], _json(context["learning"]) if "learning" in context else None


def _proposal_blocks(requests, planned, values):
    blocks = []
    for task in TASKS:
        content, _ = _sent(requests[task])
        context = json.loads(content)
        plan = {**planned[task], "constraints": [{"call": f"{task}({value!r})"} for value in values]}
        ready = learning_questions._finish(plan, {}, {}, planned[task]["family"]["scope"], False, None)
        context["learning"] = contract._learning_context(ready)
        blocks.extend((_json(context), _json(context["learning"])))
    return blocks


def tokenizer():
    root = Path.home() / ".ollama/models"
    manifest = (root / "manifests/registry.ollama.ai/library/qwen3.5/4b").read_bytes()
    if sha(manifest) != QWEN:
        raise ValueError("fresh_exposure:model_changed")
    layer = next(row["digest"] for row in json.loads(manifest)["layers"]
                 if row["mediaType"] == "application/vnd.ollama.image.model")
    binary = shutil.which("llama-tokenize")
    if binary is None:
        raise ValueError("fresh_exposure:tokenizer_missing")
    owner = Path.home() / "Projects/SquishOS/ops/agents/bin/owned-run"
    command = [str(owner), "--label", "fresh-writer-tokenizer", "--", binary, "--offline", "--no-bos",
               "--no-escape", "-m", str(root / "blobs" / layer.replace(":", "-")),
               "--ids", "--stdin", "--log-disable"]
    identity = {"model_manifest_sha256": QWEN, "model_layer": layer,
                "tokenizer_sha256": sha(Path(binary).read_bytes()), "flags": ["--offline", "--no-bos", "--no-escape"],
                "scope": "raw UTF-8 text, excludes Ollama chat wrapper"}
    return command, identity


def _count(command, texts):
    if not texts or any(SENTINEL in text for text in texts):
        raise ValueError("fresh_exposure:tokenizer_boundaries")
    wire = SENTINEL + SENTINEL.join(texts) + SENTINEL
    done = subprocess.run(command, input=wire, encoding="utf-8", capture_output=True, timeout=60, check=True)
    ids = json.loads(done.stdout)
    boundaries = [index for index, token in enumerate(ids) if token == ids[0]]
    if len(boundaries) != len(texts) + 1 or boundaries[-1] != len(ids) - 1:
        raise ValueError("fresh_exposure:tokenizer_boundaries")
    return [right - left - 1 for left, right in pairwise(boundaries)]


def _trials(masks):
    randomizer = random.Random(SEED)
    for _ in range(LIMIT):
        inputs = []
        for prefix, length in zip("qvz", (5, 9, 11), strict=True):
            used = randomizer.randrange(length)
            varying = "".join(randomizer.choice(string.ascii_lowercase + string.digits) for _ in range(used))
            stem = randomizer.choice("aemost")
            inputs.append(prefix + stem * (length - 1 - used) + varying)
        values = tuple(inputs)
        if not set(values) & masks:
            yield values


def _select(requests, plans, masks, command):
    targets = [part for task in TASKS for part in _sent(requests[task])]
    if not all(isinstance(text, str) for text in targets):
        raise ValueError("fresh_exposure:learning_absent")
    target_bytes = [len(text.encode()) for text in targets]
    candidates = list(dict.fromkeys(_trials(masks)))
    blocks = [_proposal_blocks(requests, plans, values) for values in candidates]
    if any([len(text.encode()) for text in row] != target_bytes for row in blocks):
        raise ValueError("fresh_exposure:trial_width_mismatch")
    counts = _count(command, targets + [text for row in blocks for text in row])
    target = counts[:len(targets)]
    for index, candidate in enumerate(candidates):
        offset = len(target) * (index + 1)
        if counts[offset:offset + len(target)] == target:
            return candidate, {"trial_index": index, "trial_count": len(candidates), "seed": SEED,
                               "search_limit": LIMIT, "slot_bytes": [5, 9, 11], "exact_prompt_and_learning_match": True}
    raise ValueError("fresh_exposure:no_exact_match")


def _units(fixtures):
    return {task: transfer.read(ROOT / metadata["files"]["contract"]["path"])
            for task, metadata in fixtures["tasks"].items()}


def _mask(fixtures):
    import fresh_controlled_inputs as fresh

    original = fresh._module(historical.FIXTURES.parent / "acceptance/cases.py", "original_exposure_input_mask")
    current = fresh._module(ROOT / "acceptance/cases.py", "fresh_exposure_input_mask")
    strings = {row["args"][0] for task in ("character_count", "field_count", "field_lengths")
               for row in original.cases(task)}
    strings.update(row["args"][0] for task in TASKS for row in current.cases(task))
    training = transfer.read(ROOT / "training_points.json")["families"]["escapes"]
    strings.update(ast.literal_eval(literal) for values in training.values() for literal in values)
    for task, unit in _units(fixtures).items():
        if task in TASKS:
            source = contract._find(unit, task)[0]["intent_test"]["source"]
            strings.update(node.value for node in ast.walk(ast.parse(source))
                           if isinstance(node, ast.Constant) and isinstance(node.value, str))
    return strings


def _donor():
    if transfer.digest(historical.ARCHIVE) != historical.ARCHIVE_SHA256:
        raise ValueError("fresh_exposure:donor_archive_changed")
    with tarfile.open(historical.ARCHIVE) as archive:
        members = {}
        for name in (DONOR_CALL, DONOR_CONTRACT, DONOR_CONFIRMED):
            member = archive.extractfile(name)
            if member is None:
                raise ValueError("fresh_exposure:missing_donor_member")
            members[name] = member.read()
    [row] = [json.loads(line) for line in members[DONOR_CALL].splitlines()]
    if row["qualname"] != DONOR:
        raise ValueError("fresh_exposure:donor_call_changed")
    reply = json.loads(row["reply"])
    confirmed = json.loads(members[DONOR_CONFIRMED])
    status, reopened, _ = contract.reissue(json.loads(members[DONOR_CONTRACT]), DONOR)
    opening = contract._find(reopened, DONOR)[0]
    authority = contract._find(confirmed, DONOR)[0]
    if (status not in ("unwritten", "reissued") or opening["premises"] != authority["premises"]
            or opening.get("domain") != authority.get("domain") or premises.state(reopened, DONOR) != "known"
            or contract.fill(reopened, DONOR, reply)[0] != "filled"):
        raise ValueError("fresh_exposure:donor_authority")
    return reopened, reply, {"archive_sha256": historical.ARCHIVE_SHA256,
                             "members": {name: sha(body) for name, body in members.items()},
                             "reply_sha256": sha(transfer.key(reply).encode()), "call_index": 0,
                             "confirmed_contract": contract.contract_digest(confirmed)}


def _observed_sham(values):
    unit, reply, donor = _donor()
    memory, events = learning.empty(), []
    for value in values:
        literal = repr(value)
        call = f"{DONOR}({literal})"
        observation = learning.observe(unit, DONOR, reply, call)
        if observation["status"] != "observed":
            raise ValueError("fresh_exposure:donor_observation:" + call)
        representation = observation["representation"]
        origin = {"kind": "declared_transfer_training", "input_literal": literal,
                  "candidate": {"member": DONOR_CALL, "index": 0, "kind": "writer", "sha256": donor["members"][DONOR_CALL]},
                  "source": representation["rendered_source"], "representation": representation}
        retained = learning.retain(memory, unit, DONOR, observation["record"], origin=origin)
        if retained["status"] != "retained" or retained["check"] != "checked":
            raise ValueError("fresh_exposure:donor_premise:" + call)
        memory = retained.pop("memory")
        events.append({"call": call, "observation": observation, "retention": retained})
    return memory, donor, events


def _wire_identity(request):
    prompt, shown = _sent(request)
    context = json.loads(prompt)
    context.pop("learning", None)
    normalized = {**request, "messages": [{**request["messages"][0], "content": _json(context)}]}
    return {"prompt_sha256": sha(prompt.encode()), "prompt_bytes": len(prompt.encode()),
            "learning_bytes": len(shown.encode()) if shown is not None else None,
            "learning_sha256": sha(shown.encode()) if shown is not None else None,
            "request_sha256": sha(json.dumps(request).encode()),
            "outside_learning_sha256": sha(json.dumps(normalized).encode()), "options": request["options"]}


def matrix(fixtures, memories, command=None):
    matrix = {}
    texts, positions = [], []
    for task, unit in _units(fixtures).items():
        rows = {}
        for arm in historical.SEEDS:
            payload, planned = _request(unit, task, json.loads(memories[fixtures["tasks"][task]["family"], arm]))
            row = _wire_identity(payload)
            row["visible_calls"] = [item["call"] for item in planned["constraints"]]
            if len(row["visible_calls"]) != (0 if arm == "empty" else 3):
                raise ValueError("fresh_exposure:visible_rule_count")
            if command is not None:
                for label, text in zip(("prompt_tokens", "learning_tokens"), _sent(payload), strict=True):
                    row[label] = None
                    if text is not None:
                        positions.append((row, label))
                        texts.append(text)
            rows[arm] = row
        matrix[task] = rows
    if command is not None:
        for (row, label), size in zip(positions, _count(command, texts), strict=True):
            row[label] = size
    return matrix


def _matched(comparison, *, tokens):
    fields = ["prompt_bytes", "learning_bytes", "outside_learning_sha256"]
    if tokens:
        fields.extend(("prompt_tokens", "learning_tokens"))
    for task, rows in comparison.items():
        if any(rows["relevant"][name] != rows["sham"][name] for name in fields):
            raise ValueError("fresh_exposure:first_writer_unmatched:" + task)


def _encode(value):
    return (_json(value) + "\n").encode()


def _mask_digest(masked):
    return sha(json.dumps(sorted(masked), ensure_ascii=True, indent=1).encode())


def _observer_identity():
    modules = (contract, inquiry, learning, observer_bindings, premises)
    return {"sandbox": detective.sandbox_state(), "python": sys.version,
            "source_sha256": {module.__name__: transfer.digest(module.__file__) for module in modules}}


def capture():
    """Regenerate the receipt and memory offline, with fresh observations."""
    import fresh_controlled_inputs as fresh

    fixtures, _, memories, _ = fresh.preflight(corrected=False)
    observer = _observer_identity()
    if observer["sandbox"] != "sandboxed":
        raise ValueError("fresh_exposure:observer_unsandboxed")
    command, tokenizer_identity = tokenizer()
    units = _units(fixtures)
    requests, plans = {}, {}
    for task in TASKS:
        requests[task], plans[task] = _request(units[task], task, json.loads(memories["escapes", "relevant"]))
    masked = _mask(fixtures)
    values, search = _select(requests, plans, masked, command)
    memory, donor, events = _observed_sham(values)
    encoded = _encode(memory)
    corrected = {**memories, ("escapes", "sham"): encoded}
    comparison = matrix(fixtures, corrected, command)
    _matched(comparison, tokens=True)
    return ({"format": "uroboros.fresh-exposure/1", "search": search, "selected": list(values),
             "exclusion_inputs_sha256": _mask_digest(masked), "tokenizer": tokenizer_identity,
             "observer": observer, "donor": donor, "donor_observations": events, "memory_sha256": sha(encoded),
             "comparison": comparison, "model_calls": 0}, encoded)


def validated(fixtures, memories):
    """Bind a saved exact exposure and checked donor receipt to live launch inputs."""
    receipt = transfer.read(RECEIPT)
    encoded = MEMORY.read_bytes()
    if (receipt["format"] != "uroboros.fresh-exposure/1" or receipt["memory_sha256"] != sha(encoded)
            or receipt["tokenizer"]["model_manifest_sha256"] != QWEN or receipt["model_calls"] != 0
            or receipt["observer"] != _observer_identity()):
        raise ValueError("fresh_exposure:receipt_changed")
    masked = _mask(fixtures)
    selected = tuple(receipt["selected"])
    if (receipt["exclusion_inputs_sha256"] != _mask_digest(masked) or selected not in _trials(masked)
            or tuple(map(len, selected)) != (5, 9, 11)):
        raise ValueError("fresh_exposure:selection_changed")
    memory = learning.validate(json.loads(encoded))
    _, _, donor = _donor()
    if donor != receipt["donor"] or len(memory["rules"]) != 3 or len(receipt["donor_observations"]) != 3:
        raise ValueError("fresh_exposure:donor_changed")
    for value, event, rule in zip(selected, receipt["donor_observations"], memory["rules"], strict=True):
        observation, retained = event["observation"], event["retention"]
        if (event["call"] != f"{DONOR}({value!r})" or observation["status"] != "observed"
                or retained["status"] != "retained" or retained["check"] != "checked"
                or rule["record"] != observation["record"] or rule["judgment"] != retained["judgment"]
                or rule["id"] != retained["rule"] or rule["record"]["call"] != event["call"]
                or rule["source"]["function"] != DONOR or rule["origin"]["candidate"]["sha256"] != donor["members"][DONOR_CALL]):
            raise ValueError("fresh_exposure:observed_rule_changed")
    compared = matrix(fixtures, {**memories, ("escapes", "sham"): encoded})
    _matched(receipt["comparison"], tokens=True)
    raw = {task: {arm: {key: value for key, value in row.items() if key not in ("prompt_tokens", "learning_tokens")}
                  for arm, row in rows.items()} for task, rows in receipt["comparison"].items()}
    if compared != raw:
        raise ValueError("fresh_exposure:comparison_basis_changed")
    return receipt, encoded


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("replay", "capture"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.mode == "capture" and args.out is None:
        parser.error("capture requires a fresh --out directory")
    receipt, encoded = capture()
    if args.mode == "replay":
        if receipt != transfer.read(RECEIPT) or encoded != MEMORY.read_bytes():
            raise ValueError("fresh_exposure:replay_changed")
    else:
        args.out.mkdir(parents=True)
        (args.out / RECEIPT.name).write_bytes(_encode(receipt))
        (args.out / MEMORY.name).write_bytes(encoded)
    print(json.dumps({"status": args.mode, "model_calls": 0, "selected": receipt["selected"],
                      "matched_recipients": len(receipt["comparison"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
