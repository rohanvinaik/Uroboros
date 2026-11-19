"""Frozen input and cell-order authority for the inquiry and project-guidance studies."""

from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

import donor_readiness
import run_transfer as transfer

from uroboros.harness import contract, premises

PACKAGE = Path(__file__).resolve().parent
FRESH = PACKAGE.parent / "fresh-campaign-20261113"
FIXTURES = PACKAGE / "fixtures/manifest.json"
ARCHIVE = PACKAGE / "results/local4b-transfer-04/evidence.tar.gz"
ARCHIVE_SHA256 = "30463f0b944947680a2cd9b1c8edebd0080c62f6a1cdfdfd91c14b831b5d5111"
SEEDS = ("empty", "relevant", "sham")
INQUIRY = (0, 2)
COMMON = {"ceiling": 2, "learning_budget": 2, "taste": True, "repair_render": "record"}
GUIDANCE_TASKS = ("ribbon_fee", "ink_load")
GUIDANCE = ("off", "on")


def _entry(archive, member):
    info = archive.getmember(member)
    if not info.isfile():
        raise ValueError("controlled:archive_member_not_regular")
    stream = archive.extractfile(info)
    if stream is None:
        raise ValueError("controlled:archive_member_unavailable")
    return stream.read()


def archived(families):
    """Return exact original input bytes and a summary of known historical outcomes."""
    if transfer.digest(ARCHIVE) != ARCHIVE_SHA256:
        raise ValueError("controlled:archive_changed")
    with tarfile.open(fileobj=io.BytesIO(ARCHIVE.read_bytes()), mode="r:gz") as archive:
        history = json.loads(_entry(archive, "campaign/campaign.json"))
        if history["status"] != "completed" or history["readiness"]["status"] != "ready":
            raise ValueError("controlled:historical_readiness")
        inputs = {}
        for family, group in families.items():
            for task in group["recipients"]:
                name = f"campaign/confirmations/{task}/confirmed.contract.json"
                inputs[task] = _entry(archive, name)
            for arm in SEEDS:
                name = f"campaign/frozen-seeds/{family}/{arm}.json"
                inputs[family, arm] = _entry(archive, name)
    recipients = {task: json.loads(inputs[task]) for group in families.values() for task in group["recipients"]}
    for task, unit in recipients.items():
        if contract.contract_verdict(unit) != "ok" or premises.state(unit, task) != "known":
            raise ValueError("controlled:recipient_unconfirmed:" + task)
    memories = {family: {arm: json.loads(inputs[family, arm]) for arm in SEEDS} for family in families}
    readiness = donor_readiness.assess(families, {family: {arm: arms[arm] for arm in ("relevant", "sham")}
                                               for family, arms in memories.items()}, recipients)
    if readiness["status"] != "ready" or any(arms["empty"]["rules"] for arms in memories.values()):
        raise ValueError("controlled:donor_parity")
    prior = [{"task": row["cell"]["task"], "arm": row["cell"]["arm"],
              "selection": row["result"]["selection"].get("status"),
              "ending": row["result"]["selection"].get("code"), "acceptance": row["result"]["acceptance"]["outcome"]}
             for row in history["cells"]]
    return inputs, readiness, prior


def inquiry_cells(families):
    """Cycle all six ordered conditions across the six compatible recipients."""
    pairs = [(family, task) for family, group in families.items() for task in group["recipients"]]
    conditions = [(arm, budget) for budget in INQUIRY for arm in SEEDS]
    if len(pairs) != len(conditions):
        raise ValueError("controlled:recipient_count")
    cells = []
    for offset, (family, task) in enumerate(pairs):
        for arm, budget in conditions[offset:] + conditions[:offset]:
            cells.append({"index": len(cells), "task": task, "family": family, "seed": arm, "inquiry_budget": budget})
    return cells


def guidance_cells(breadth):
    tasks = {row["task"]: row for row in breadth["tasks"]}
    cells = []
    for index, task in enumerate(GUIDANCE_TASKS):
        if tasks[task]["scope"] != "unary_project":
            raise ValueError("controlled:guidance_scope")
        for guidance in GUIDANCE[index:] + GUIDANCE[:index]:
            cells.append({"index": len(cells), "task": task, "project_guidance": guidance, "inquiry_budget": 2})
    return cells
