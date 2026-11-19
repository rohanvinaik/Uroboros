"""A redesign retains independently readable answers from its scoped prefix."""

import copy
import json

from tests.test_build import AGREE, MODEL, _chat
from tests.test_project_confirmation import BRIEF_FILE, CONTROL_PROPOSAL, CONTROL_REPAIR
from uroboros.harness import module_project, project_translation

REDESIGN = {"outcome": "redesign", "reason": "The public route needs a different declaration."}
ABSTAIN = {"outcome": "abstain", "reason": "No different design is available."}


def _prior(tmp_path):
    old = tmp_path / "old"
    old.mkdir()
    choice = copy.deepcopy(CONTROL_PROPOSAL)
    # Retain the recorded helper shape. The independent public refusal keeps
    # the redraw decision reachable after spelled multipliers became readable.
    choice["public"]["behavior"]["text"] = "Return the unspecified charge."
    brief = BRIEF_FILE.read_text()
    first = project_translation.translate(brief, old, MODEL, [], _chat(choice))
    assert first["code"] == "project:semantic_residual"
    prior = module_project._summary({"code": first["code"], "translation": first})
    current = tmp_path / "current"
    current.mkdir()
    return brief, prior, current


def _prompt(row):
    return json.loads(row["request"]["payload"]["messages"][0]["content"])


def test_redraw_carries_checked_prefix_but_full_proposal_can_change_scope(tmp_path):
    brief, prior, current = _prior(tmp_path)
    proposed = {
        "outcome": "proposed",
        "public": {"name": "charge", "parameter": "text", "return_type": "int",
                   "implementation_module": "stamp_rate_impl", "prose": "Return charge_impl(text)."},
        "command": CONTROL_PROPOSAL["command"],
        "helpers": [{"name": "charge_impl", "implementation_module": "stamp_rate_impl",
                     "inputs": [{"name": "label", "type": "str"}], "prose": "Return 3 times the length of label."}],
    }
    result = project_translation.translate(brief, current, MODEL, [prior],
                                           _chat(CONTROL_REPAIR, REDESIGN, proposed, AGREE, AGREE, AGREE))
    assert result["code"] == "project:ready", result["residuals"]
    helper, redraw, full, independent, *local = result["calls"]
    assert [row["operation"] for row in result["calls"]] == [
        "project_behavior_revision", "project_behavior_revision", "project_translation",
        "project_translation_review", "build_confirm", "build_confirm",
    ]
    proposal = _prompt(full)
    evidence = proposal["behavior_redesign"]
    assert evidence["reason"] == REDESIGN["reason"] and evidence["requested_by"] == redraw["identity"]
    prefix = evidence["earlier_hypotheses"]
    assert prefix["basis"] == prior["identity"] and prefix["standing"] == "compiler_readable_hypotheses"
    [claim] = prefix["hypotheses"]
    assert claim["origin"] == helper["identity"] and claim["dependencies"] == []
    assert claim["frame"] == {"name": "charge_impl", "inputs": [["text", "str"]],
                              "return_type": "int", "module": "stamp_rate_impl"}
    assert claim["rendered"] == "Return (the length of text times 3)."
    [checked] = json.loads((current / "behavior-prefix.json").read_text())["checks"]
    assert checked["proposal"] == CONTROL_REPAIR and checked["reading"] == claim["reading"]
    assert checked["outcome"] == "readable"
    assert full["value"] == proposed
    assert result["spec"]["functions"][1] == {"name": "charge_impl", "inputs": {"label": "str"},
                                             "prose": "Return 3 times the length of label."}
    assert _prompt(independent)["proposal"] == proposed
    assert "earlier_hypotheses" not in _prompt(independent)
    assert len(local) == 2


def test_invalid_prefix_is_recorded_without_offering_hypothesis(tmp_path):
    brief, prior, current = _prior(tmp_path)
    invalid = {"outcome": "replace", "behavior": {"kind": "prose", "text": "Return the absent metric."}}
    result = project_translation.translate(brief, current, MODEL, [prior], _chat(invalid, REDESIGN, ABSTAIN))
    assert result["code"] == "project:translation_abstained"
    assert len(result["calls"]) == 3
    assert "earlier_hypotheses" not in _prompt(result["calls"][-1])["behavior_redesign"]
    [checked] = json.loads((current / "behavior-prefix.json").read_text())["checks"]
    assert checked["outcome"] == "refused"
    assert [row["code"] for row in checked["residuals"]] == ["semantics:reference_unresolved"]
    assert not result["confirmations"]


def test_zero_prefix_redraw_keeps_ordinary_handoff(tmp_path):
    brief, prior, current = _prior(tmp_path)
    result = project_translation.translate(brief, current, MODEL, [prior], _chat(REDESIGN, ABSTAIN))
    assert result["code"] == "project:translation_abstained"
    revision, full = result["calls"]
    assert revision["operation"] == "project_behavior_revision" and full["operation"] == "project_translation"
    assert "earlier_hypotheses" not in _prompt(full)["behavior_redesign"]
    assert not (current / "behavior-prefix.json").exists()


def test_prefix_depends_on_the_exact_frame_at_the_answer(tmp_path):
    brief = BRIEF_FILE.read_text()
    old, current = (tmp_path / name for name in ("old", "current"))
    old.mkdir()
    current.mkdir()
    chosen = {
        "outcome": "proposed",
        "public": {"name": "charge", "parameter": "text", "return_type": "int",
                   "implementation_module": "stamp_rate_impl", "prose": "Return the undisclosed charge."},
        "command": CONTROL_PROPOSAL["command"],
        "helpers": [{"name": name, "implementation_module": "stamp_rate_impl",
                     "inputs": [{"name": "text", "type": "str"}], "prose": "Return the undisclosed amount."}
                    for name in ("charge_impl", "width")],
    }
    first = project_translation.translate(brief, old, MODEL, [], _chat(chosen, AGREE))
    prior = module_project._summary({"code": first["code"], "translation": first})
    helper = {"outcome": "replace", "return_type": "int",
              "behavior": {"kind": "prose", "text": "Return width(text)."}}
    width = {"outcome": "replace", "return_type": "int",
             "behavior": {"kind": "prose", "text": "Return the length of text."}}
    result = project_translation.translate(brief, current, MODEL, [prior], _chat(helper, width, REDESIGN, ABSTAIN))
    assert result["code"] == "project:translation_abstained"
    earlier, later = json.loads((current / "behavior-prefix.json").read_text())["checks"]
    assert earlier["dependencies"] == [{"name": "width", "inputs": [["text", "str"]],
                                        "return_type": None, "module": "stamp_rate_impl"}]
    assert earlier["residuals"] == [{"code": "project:behavior_prefix_scope_changed", "function": "charge_impl"}]
    assert later["outcome"] == "readable"
    hypotheses = _prompt(result["calls"][-1])["behavior_redesign"]["earlier_hypotheses"]["hypotheses"]
    assert [record["function"] for record in hypotheses] == ["width"]
