"""Fresh destination-premise checks between bounded inquiry selections.

``Session(unit, qualname, memory=None, *, rejected=())`` validates/copies the ledger
and fixes the unit/function for one invocation. Malformed memory raises
ValueError('learning_memory_invalid'). ``assess(report) -> candidate_result`` calls
the existing source selector and learning.check, considering only current-basis
selectable proposals. Exact contradicted replies are excluded; unavailable/unknown
checks grant no exclusion. Same-invocation candidate checks are not repeated.

``record()`` returns independent {contract_digest, ledger_digest, checks, rejected}
data; each check records reply, source provenance and full learning result.
``feedback()`` projects fresh checked counterexamples to the next actual request.
It shows at most the newest two rejected sources and eight exact points per source,
with explicit omission counts; typed whole-reply keys and full checks stay in record().
``residuals()`` names all selectable candidates rejected without claiming success.
``exclusions(report)`` freshly maps this Session's contradicted typed replies to
recorded source choices and construction tuples through the existing selector.
It returns a separate ``fresh_behavior_exclusions`` record with exact
``source_exclusions``, correlated ``construction_exclusions``, full ``mappings``
and named ``residuals``. Each mapping is tied to this contract and ledger digest.
Execute excludes only its exact original definition/call experiment, never all
calls. Unrecorded source variants, claims and semantic equivalence are not inferred.
Inherited ``rejected`` replies remain selector-only: they supply no fresh checked
authority to this projection. Full mappings stay in transcripts; only counts and
the exact schema constraints need reach the next request. Malformed/stale report
data supplies no mapping. This channel is not a static observer constraint.
No saved Session data is accepted: restoration must create a new session and check
eligible compiler/runtime facts again. This module does not change facts, hypotheses,
premises, observer constraints or the ledger, and adds no model calls. Ordinary final
learning and admission checks remain the caller's responsibility.
"""

from __future__ import annotations

import copy
import hashlib

from . import contract, inquiry_candidate, learning
from .repair import candidate_key


def _choice_view(report, *, fact=None, construction=None):
    """Isolate one recorded representation without inventing an observation."""
    view = copy.deepcopy(report)
    view["constructions"] = [] if construction is None else [copy.deepcopy(construction)]
    if fact is not None:
        view["knowledge"]["facts"] = [copy.deepcopy(fact)]
    return view


def _exclusion_record(contract_digest, ledger_digest):
    return {"standing": "fresh_behavior_exclusions", "contract_digest": contract_digest,
            "ledger_digest": ledger_digest, "source_exclusions": [], "construction_exclusions": [],
            "mappings": [], "residuals": [], "coverage": "recorded_exact_representations_only"}


def _mapped_choice(unit, qualname, view, rejected):
    selected = inquiry_candidate.select(unit, qualname, view)
    if selected["status"] != "proposed":
        return None, selected["residuals"]
    key = candidate_key(selected["reply"])
    return (selected if key in rejected else None), []


def _invalid_mapping(residuals):
    return any(row["code"] in {"inquiry_candidate:construction_invalid", "inquiry_candidate:construction_unobserved",
                               "inquiry_candidate:execution_origin_invalid", "inquiry_candidate:input_invalid",
                               "inquiry_candidate:basis_changed", "inquiry:memory_invalid"}
               for row in residuals)


class Session:
    """Own fresh checks and exclusions for one fixed contract/ledger invocation."""

    def __init__(self, unit, qualname, memory=None, *, rejected=()):
        self.ledger = learning.validate(learning.empty() if memory is None else memory)
        self.unit = copy.deepcopy(unit)
        self.qualname = qualname
        self.excluded = copy.deepcopy(list(rejected))
        self.checked: dict[str, dict] = {}
        self.rejected: list[dict] = []
        self.candidate: dict = {"status": "unavailable", "residuals": []}
        self.contract_digest = contract.contract_digest(unit)
        self.ledger_digest = hashlib.sha256(candidate_key(self.ledger).encode()).hexdigest()

    def assess(self, report):
        """Select and freshly check each newly available proposal until one remains."""
        while True:
            selected = inquiry_candidate.select(self.unit, self.qualname, report, rejected=self.excluded)
            self.candidate = selected
            if selected["status"] != "proposed":
                return selected
            key = candidate_key(selected["reply"])
            if key in self.checked:
                return selected
            try:
                checked = learning.check(self.ledger, self.unit, self.qualname, selected["reply"])
            except (OSError, ValueError, TypeError, KeyError) as error:
                checked = {"status": "unresolved", "candidate_key": key, "checks": [], "applicable_rules": [],
                           "residuals": [{"code": "inquiry:learning_check_fault:" + type(error).__name__}]}
            row = {"candidate_key": key, "reply": copy.deepcopy(selected["reply"]),
                   "provenance": copy.deepcopy(selected["provenance"]), "result": checked}
            self.checked[key] = row
            if checked["status"] != "contradicts":
                return selected
            self.rejected.append(row)
            self.excluded.append(copy.deepcopy(selected["reply"]))

    def record(self):
        """Return evidence, never a restorable cache or mutation of the input ledger."""
        return copy.deepcopy({"contract_digest": self.contract_digest, "ledger_digest": self.ledger_digest,
                              "checks": list(self.checked.values()), "rejected": self.rejected})

    def feedback(self):
        """Expose exact destination judgments separately from compiler/tool evidence."""
        counterexamples = []
        for row in self.rejected[-2:]:
            provenance = row["provenance"]
            points = [point for point in row["result"]["checks"] if point["status"] == "contradicts"]
            proposal = learning.proposal_points(self.unit, self.qualname, row["reply"], row["result"])
            counterexamples.append({
                "candidate_sha256": hashlib.sha256(row["candidate_key"].encode()).hexdigest(), "source": provenance["source"],
                "provenance": {key: provenance[key] for key in ("basis", "experiment", "origin", "operation", "observation_status", "local_names")},
                "points": [{"input": point["call"], "observed": copy.deepcopy(point["record"]["observed"]),
                            "expected": point["judgment"].get("expected"), "deciding_premise": copy.deepcopy(point["judgment"]),
                            "rules": list(point["rules"])}
                           for point in points[:8]], "omitted_points": max(0, len(points) - 8),
                **({"proposal_points": learning.display_proposal(proposal)} if proposal is not None else {}),
            })
        return {"standing": "fresh_destination_checks", "contract_digest": self.contract_digest,
                "ledger_digest": self.ledger_digest, "counterexamples": counterexamples,
                "omitted_candidates": max(0, len(self.rejected) - 2),
                "unresolved": [{"candidate_sha256": hashlib.sha256(row["candidate_key"].encode()).hexdigest(), "residuals": copy.deepcopy(row["result"]["residuals"])}
                               for row in self.checked.values() if row["result"]["status"] == "unresolved"],
                "guidance": "Each listed counterexample is a fresh observation of the displayed candidate on an exact input, judged by this contract's confirmed premises. Revise rejected source using its observed result and deciding premise within the unchanged intent and remaining selections. An empty list establishes no correctness. Compilation remains syntax evidence; unknown checks reject nothing."}

    def exclusions(self, report):
        """Reconstruct exact decode choices from fresh contradictions, never summaries."""
        result = _exclusion_record(self.contract_digest, self.ledger_digest)
        rejected = {row["candidate_key"] for row in self.rejected}
        if not rejected:
            return result
        # The full selector validates the report's basis, knowledge and current
        # construction before any narrower view can provide exclusion authority.
        validated = inquiry_candidate.select(self.unit, self.qualname, report)
        if validated["status"] != "proposed":
            result["residuals"] = copy.deepcopy(validated["residuals"])
            return result
        for fact in report["knowledge"]["facts"]:
            view = _choice_view(report, fact=fact)
            selected, residuals = _mapped_choice(self.unit, self.qualname, view, rejected)
            if selected is None:
                if _invalid_mapping(residuals):
                    refused = _exclusion_record(self.contract_digest, self.ledger_digest)
                    refused["residuals"] = copy.deepcopy(residuals)
                    return refused
                result["residuals"].extend(copy.deepcopy(residuals))
                continue
            source = fact.get("representation", {}).get("source", fact["source"])
            choice = {"operation": fact["operation"], "source": source}
            if choice not in result["source_exclusions"]:
                result["source_exclusions"].append(choice)
                result["mappings"].append({"kind": "source", "choice": copy.deepcopy(choice),
                                           "candidate_key": candidate_key(selected["reply"]),
                                           "provenance": copy.deepcopy(selected["provenance"])})
        for construction in report.get("constructions", []):
            view = _choice_view(report, construction=construction)
            # A newer ordinary source must not hide this particular warrant.
            view["episodes"] = []
            selected, residuals = _mapped_choice(self.unit, self.qualname, view, rejected)
            if selected is None:
                if _invalid_mapping(residuals):
                    refused = _exclusion_record(self.contract_digest, self.ledger_digest)
                    refused["residuals"] = copy.deepcopy(residuals)
                    return refused
                result["residuals"].extend(copy.deepcopy(residuals))
                continue
            if selected["provenance"]["kind"] != "inquiry_slots":
                result["residuals"].append({"code": "inquiry:behavior_construction_unmapped"})
                continue
            holes = construction["holes"]
            if holes not in result["construction_exclusions"]:
                result["construction_exclusions"].append(copy.deepcopy(holes))
                result["mappings"].append({"kind": "construct", "holes": copy.deepcopy(holes),
                                           "candidate_key": candidate_key(selected["reply"]),
                                           "provenance": copy.deepcopy(selected["provenance"])})
        return result

    def residuals(self):
        """Retain a terminal obstruction without treating lack of a proposal as success."""
        if self.rejected and self.candidate["status"] == "unavailable":
            return [{"code": "inquiry:learning_candidates_rejected",
                     "candidate_sha256": [hashlib.sha256(row["candidate_key"].encode()).hexdigest() for row in self.rejected],
                     "candidate_residuals": copy.deepcopy(self.candidate["residuals"])}]
        return []
