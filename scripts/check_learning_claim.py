"""Check an optional learning example against immutable Uroboros run receipts.

Usage: python scripts/check_learning_claim.py CLAIM BUNDLE [--recipient BUNDLE]
The point label describes the proposed candidate in the named receiver attempt.
An author's explanation and significance always have the standing of a hypothesis.
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

if not __package__:
    # A standalone checkout supplies both instruments, including under python -I.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import record_run
from uroboros.harness import receiver_specification as receiver

FORMAT = "uroboros-learning-claim-v1"
POINT = re.compile(r"history:(0|[1-9][0-9]*):(0|[1-9][0-9]*)")
DELTAS = {
    ("contradicted", "passed"): "resolved_point",
    ("passed", "contradicted"): "lost_point",
    ("contradicted", "contradicted"): "persistent_contradiction",
    ("passed", "passed"): "preserved_point",
}


def digest(value):
    encoded = json.dumps(
        value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    )
    return hashlib.sha256(encoded.encode()).hexdigest()


def _fields(value, names):
    if not isinstance(value, dict) or set(value) != set(names.split()):
        raise ValueError(f"expected fields {names}")


def _name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected a nonempty name")
    return value


def _file(raw, record, name):
    if name not in record["artifacts"]:
        raise ValueError(f"missing evidence: {name}")
    path = raw / name
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != record["artifacts"][name]["sha256"]:
        raise ValueError(f"artifact changed: {name}")
    return data


def _point(raw, record, directory, key, histories, witnesses):
    member = str(directory / "observations.json")
    receipt = json.loads(_file(raw, record, member))
    rows, inventory = receipt.get("rows"), receipt.get("test_inventory")
    if not isinstance(rows, list) or not isinstance(inventory, list):
        raise TypeError("incomplete observation inventory")
    ids = [_name(row["id"]) for row in rows]
    if len(set(ids)) != len(ids) or sorted(inventory) != sorted(
        k for k in ids if k.startswith("test:")
    ):
        raise ValueError("incomplete or duplicate observation inventory")
    if any(
        type(row.get("prefix_length")) is not int
        for row in rows
        if POINT.fullmatch(row["id"])
    ):
        raise ValueError("invalid history prefix length")
    # The production matcher walks from construction through every earlier
    # step and compares ordered inputs separately from typed outcome equality.
    judged = receiver._observations(receipt, histories, witnesses)
    if key not in judged:
        raise ValueError("point lacks a matching, executed, judged prefix")
    status, observed = judged[key]
    return {
        "receipt": {"artifact": member, "pointer": f"/rows/{ids.index(key)}"},
        "status": status,
        "observed": observed,
    }, sorted(ids)


def _test_sources(record, declared, directories):
    expected = {
        name: hashlib.sha256(source.encode()).hexdigest()
        for name, source in declared.items()
    }
    for directory in directories:
        prefix = str(directory / "tests") + "/"
        actual = {
            p.removeprefix(prefix): row["sha256"]
            for p, row in record["artifacts"].items()
            if p.startswith(prefix) and p.endswith(".py")
        }
        if expected != actual:
            raise ValueError("supplied test sources differ")
    return expected


def _candidate_pair(raw, record, scope, ordinal):
    """Trace the original selected baseline through retained and rolled-back attempts."""

    def read(path):
        return json.loads(_file(raw, record, str(path)))

    build = read(scope / "build.json")
    declared = read(scope / "brief.json")
    source_name = declared["path"]
    selected = scope / "baseline"
    initial = hashlib.sha256(declared["interface"]["starter"].encode()).hexdigest()
    if initial != record["artifacts"][str(selected / source_name)]["sha256"]:
        raise ValueError("initial source differs from declared starter")
    observer = build.get("observer_sha256")
    if (
        not isinstance(observer, dict)
        or not observer
        or any(
            record["artifacts"].get(str(scope / "observer" / name), {}).get("sha256")
            != identity
            for name, identity in observer.items()
        )
    ):
        raise ValueError("unverified observer basis")
    for n, row in enumerate(build["attempts"], 1):
        path = scope / f"attempt_{n:02d}"
        decision = read(path / "decision.json")
        if (
            type(row.get("number")) is not int
            or row["number"] != n
            or digest(decision) != digest(row)
        ):
            raise ValueError("attempt and decision differ")
        if (
            row.get("baseline")
            != record["artifacts"][str(selected / source_name)]["sha256"]
        ):
            raise ValueError("baseline does not follow retained source")
        proposal = path / "candidate"
        if "candidate" in row:
            if (
                row["candidate"]
                != record["artifacts"][str(proposal / source_name)]["sha256"]
                or type(row.get("selected")) is not bool
            ):
                raise ValueError("candidate identity or disposition differs")
        elif row.get("selected") is True:
            raise ValueError("absent candidate selected")
        if n == ordinal:
            if (
                row["code"] != "interface:observed"
                or "candidate" not in row
                or "transport" in row
            ):
                raise ValueError("attempt has no observed candidate")
            tests = _test_sources(
                record, declared["interface"]["tests"], (selected, proposal)
            )
            return selected, proposal, row, observer, tests
        if row.get("selected") is True:
            if row.get("code") != "interface:observed" or "transport" in row:
                raise ValueError(
                    "retained baseline lacks an observed candidate decision"
                )
            selected = proposal
        elif row.get("experiment", {}).get("selected"):
            # The writer proposal was rejected, but an observed proper subset survived.
            if record["format"] == record_run.LEGACY:
                raise ValueError("repack this run to bind the selected experiment")
            event_id = f"{scope.as_posix()}:receiver_attempt:{n}"
            event = next(item for item in record["iterations"] if item["id"] == event_id)
            ref, = event["evidence"]["selected_source"]
            selected = Path(ref["artifact"]).parent
    raise ValueError("attempt absent from build")


def _receiver(raw, record, event, key):
    scope = Path(event["scope"])
    match = POINT.fullmatch(key)
    if not match or event["kind"] != "receiver_attempt":
        raise ValueError("point comparison supports declared receiver histories")
    contract_member = str(scope / "receiver_contract.json")
    contract = json.loads(_file(raw, record, contract_member))
    h, i = map(int, match.groups())
    semantics = contract["semantics"]
    if (
        semantics.get("outcome") != "ready"
        or semantics.get("code") != "state_contract:ready"
    ):
        raise ValueError("receiver contract is not ready")
    histories = semantics["histories"]
    _, family, witnesses, basis = receiver._matrix(histories, None)
    witness = witnesses.get(key)
    if witness is None:
        raise ValueError("point has no declared outcome")
    old, proposed, row, observer, tests = _candidate_pair(
        raw, record, scope, event["ordinal"]
    )
    before, a = _point(raw, record, old, key, histories, witnesses)
    after, b = _point(raw, record, proposed, key, histories, witnesses)
    if a != b:
        raise ValueError("observation inventories differ")
    refs = event["evidence"].get("observation", [])
    if not any(r.get("artifact") == after["receipt"]["artifact"] for r in refs):
        raise ValueError("candidate observation is not linked to event")
    label = DELTAS[before["status"], after["status"]]
    if not isinstance(row.get("gained"), list) or not isinstance(row.get("lost"), list):
        raise TypeError("candidate has no transition decision")
    if (key in row["gained"]) != (label == "resolved_point") or (
        key in row["lost"]
    ) != (label == "lost_point"):
        raise ValueError("decision and point transition disagree")
    return {
        "label": label,
        "point": key,
        "family": "declared_receiver_history_points",
        "policy": receiver.POLICY,
        "declared_points": len(family),
        "history_basis_sha256": basis,
        "declaration": {
            "artifact": contract_member,
            "pointer": f"/semantics/histories/{h}/steps/{i}",
        },
        "contract_sha256": record["artifacts"][contract_member]["sha256"],
        "observer": observer,
        "inventory_sha256": digest(a),
        "test_sources": tests,
        "constraint_sha256": digest(
            [
                receiver._wire(receiver._args(witness["construct"])),
                *[
                    receiver._wire([step["method"], *receiver._args(step)])
                    for step in witness["prefix"]
                ],
                receiver._wire(witness["expect"], sort=True),
            ]
        ),
        "before": {**before, "source_sha256": row["baseline"]},
        "after": {**after, "source_sha256": row["candidate"]},
        "candidate_selected": row["selected"],
        "next_action": row.get("next_action"),
    }


def _example(bundle, reference, *, verifier):
    _fields(reference, "run_id case_sha256 inventory_sha256 event point")
    for k in ("run_id", "event", "case_sha256", "inventory_sha256"):
        _name(reference[k])
    key = reference["point"]
    if key is not None:
        _name(key)
    record = verifier(bundle)
    if (
        reference["run_id"] != record["case"]["run_id"]
        or reference["case_sha256"] != digest(record["case"])
        or reference["inventory_sha256"] != digest(record["artifacts"])
    ):
        raise ValueError("claim references a different run inventory")
    events = {row["id"]: row for row in record["iterations"]}
    event = events.get(reference["event"])
    if not event:
        raise ValueError("event absent from verified run")
    result = {
        "run": reference,
        "event": event["id"],
        "evidence": event["evidence"],
        "successor": event["successor"],
    }
    if key is None:
        return {**result, "label": "undetermined", "family": "unknown"}
    try:
        return {**result, **_receiver(bundle / "raw", record, event, key)}
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return {
            **result,
            "label": "undetermined",
            "family": "unknown",
            "reason": str(exc),
        }


def check(claim, bundle, recipient=None):
    _fields(claim, "format source label hypothesis proposed_significance recipient")
    if claim["format"] != FORMAT:
        raise ValueError("unknown claim format")
    for k in ("hypothesis", "proposed_significance"):
        _name(claim[k])
    donor = _example(bundle, claim["source"], verifier=record_run.verify)
    if claim["label"] != donor["label"]:
        raise ValueError(
            f"claimed {claim['label']!r}, derived {donor['label']!r}: {donor.get('reason', '')}"
        )
    transfer = {"standing": "not_rechecked"}
    if (claim["recipient"] is None) != (recipient is None):
        raise ValueError("recipient reference requires its own bundle")
    if recipient is not None:
        target = _example(recipient, claim["recipient"], verifier=record_run.verify)
        if (
            claim["source"]["inventory_sha256"]
            == claim["recipient"]["inventory_sha256"]
            and donor["event"] == target["event"]
        ):
            raise ValueError("an example cannot recheck itself")
        same = all(
            donor.get(k) and donor.get(k) == target.get(k)
            for k in ("contract_sha256", "constraint_sha256", "observer")
        )
        transfer = {
            "standing": "same_declared_point_rechecked"
            if same
            else "correspondence_unverified",
            "recipient": target,
        }
    return {
        "source": donor,
        "hypothesis": {"standing": "advisory", "text": claim["hypothesis"]},
        "proposed_significance": {
            "standing": "advisory",
            "text": claim["proposed_significance"],
        },
        "transfer": transfer,
        "effect_of_exposure": "undetermined",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("claim", type=Path)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--recipient", type=Path)
    args = parser.parse_args()
    try:
        result = check(record_run._json(args.claim), args.bundle, args.recipient)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
