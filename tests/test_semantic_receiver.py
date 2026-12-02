"""A named semantic distinction changes a real receiver move before a writer reply."""

import hashlib
import json
from pathlib import Path

import pytest

from uroboros.harness import build, contract, detective, model, receiver_ast

FIXTURE = Path(__file__).parent / "fixtures" / "semantic_evaluator.json"

PROSE = """put sets an expiry and returns None.
save records the remaining lifetime and returns None.
restore starts the saved remaining lifetime at the restore time and returns None.
visible_at returns whether the requested time is earlier than the resulting expiry.

put(10) returns None
save(2) returns None
restore(20) returns None
visible_at(20) returns True
"""

SOURCE = """class SavedLifetime:
    def __init__(self):
        self.expiry = 0
        self.saved = 0
        self.original = 0

    def put(self, expiry: int) -> None:
        self.expiry = expiry
        self.original = expiry

    def save(self, now: int) -> None:
        self.saved = self.expiry - now

    def restore(self, now: int) -> None:
        self.expiry = now + self.original

    def visible_at(self, now: int) -> bool:
        return now < self.expiry
"""


def _read(path):
    return json.loads(path.read_text())


def _build(tmp_path, name, semantic=None, *, source=SOURCE, prose=PROSE):
    spec = {
        "path": "saved_lifetime.py",
        "prose": prose,
        "interface": {"module": None, "source": source, "starter": source},
    }
    if semantic is not None:
        spec["interface"]["semantic"] = semantic
    brief = tmp_path / f"{name}.json"
    brief.write_text(json.dumps(spec))
    out = tmp_path / name
    code = contract.main(
        [
            "--model",
            "qwen3.5-4b",
            "build",
            str(brief),
            "--out",
            str(out),
            "--interface-attempts",
            "2",
        ]
    )
    return code, _read(out / "build.json")


def _semantic(authored):
    return {
        **{key: authored[key] for key in ("contract", "probes", "policy")},
        "authority": {"kind": "authored", "source": "saved lifetime fixture"},
    }


@pytest.mark.parametrize("initial", [False, True])
def test_receiver_identity_prediction_requires_its_bound_read(tmp_path, initial):
    source = f"""class Latch:
    def __init__(self):
        self.flag = {initial!r}

    def peek(self) -> bool:
        return self.flag

    def keep(self) -> bool:
        return self.flag
"""
    signed = "Keep returns the state observed immediately before it."
    rule = {"id": "identity", "predicate": {"op": "eq", "args": [{"ref": "out"}, {"ref": "before"}]},
            "source": signed}
    roles = {name: {"sort": "bool", "domain": [False, True]} for name in ("before", "out")}
    semantic = {
        "contract": {"format": "semantic.contract/1", "id": "latch", "roles": roles,
                     "definitions": {}, "obligations": [rule]},
        "authority": {"kind": "authored", "source": signed},
        "probes": [{"id": "keep_false", "mode": "receiver", "bind": {"before": False}, "output": "out",
                    "execution": {"history": {"steps": [{"method": "peek", "expect": {"return": False}},
                                                        {"method": "keep"}]}, "point": 1}}],
        "policy": {"format": "semantic.policy/1", "sites": [
            {"id": "constant", "operator": "replace_relation", "owner": "obligation",
             "name": "identity", "path": ["args", 1], "alternatives": [{"literal": True}]},
        ]},
    }

    def withheld(*_):
        raise model.TransportError("writer reply withheld")

    run = tmp_path / "run"
    result = build.build({"path": "latch.py", "prose": signed + "\n\npeek() returns False\nkeep() returns False\n",
                          "interface": {"module": None, "source": source, "starter": source, "semantic": semantic}},
                         run, "qwen3.5-4b", chat=withheld, interface_attempts=1)
    residual = _read(run / "semantic_baseline.json")["behavioral"]
    if initial:
        [blocked] = residual["blockers"]
        assert blocked["reason"] == "unmatched_normative_prefix" and not residual["direct"]
        assert blocked["rows"][0]["outcome"] == {"return": True}
        assert residual["target"]["source_fit"]["standing"] == "unclassified"
        assert not result["attempts"][0]["semantic_request"].get("construction_requirement", {}).get("rule_out")
    else:
        assert result["outcome"] == "checked_histories" and not residual["blockers"]
        assert residual["target"]["source_fit"]["standing"] == "consistent_on_checked_points"


def test_checked_semantic_probe_changes_delivery_to_repair_before_writer_reply(
    tmp_path, monkeypatch
):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    authored = _read(FIXTURE)
    expected = authored["expected"]
    semantic = _semantic(authored)

    def unexpected_writer(*_args, **_kwargs):
        pytest.fail("The control has no disagreement in its ordinary histories")

    monkeypatch.setattr(model, "chat", unexpected_writer)
    examples = "\n".join(line for line in PROSE.splitlines() if line.startswith(("put(", "save(", "restore(", "visible_at(")))
    code, control = _build(tmp_path, "control", prose=examples)
    assert code == 0 and control["outcome"] == "checked_histories", control
    assert not control["attempts"]

    out = tmp_path / "semantic"
    requested = []

    def withheld_writer(_endpoint, payload, _timeout, _api):
        requested.append(payload)
        assert len(requested) == 1
        opening = _read(out / "receiver_semantic_opening.json")
        by_probe = {check["probe"]["id"]: check for check in opening["checks"]}
        assert set(by_probe) == set(expected["target"])
        assert not opening["unresolved"]
        first, late = [by_probe[expected[key]] for key in ("first_question", "second_question")]
        assert late["probe"]["judgment"] == {"return": expected["target"][late["probe"]["id"]]}
        changed = _read(out / "semantic_baseline.json")
        assert changed["action"] == "repair"

        observations = _read(out / "baseline" / "observations.json")
        [witness] = [
            row for row in observations["rows"] if row["status"] == "contradicted"
        ]
        first_row = next(row for row in observations["rows"] if row["id"] == f"history:{first['history']}:3")
        assert first_row["status"] == "passed" and first_row["observed"] == {"return": True}
        assert witness["id"] == f"history:{late['history']}:3"
        assert witness["step"]["method"] == "visible_at"
        assert witness["step"]["args"] == [25]
        assert witness["step"]["expect"] == {"return": False}
        assert witness["observed"] == {"return": True}
        incumbent = changed["epoch"]["incumbent"]
        assert incumbent["source"] == hashlib.sha256(SOURCE.encode()).hexdigest()
        assert changed["epoch"]["basis"] == late["probe"]["basis"]
        [checked_row] = [
            row for row in incumbent["rows"] if row["standing"] == "contradicted"
        ]
        assert checked_row["id"] == f"probe:{late['probe']['id']}:3"
        assert checked_row["witness"]["observation"] == witness
        assert checked_row["id"] in changed["evidence"]["obligations"]
        message = payload["messages"][-1]["content"]
        marker = "Resolve this checked public obligation within the opened scope:\n"
        issued, _ = json.JSONDecoder().raw_decode(message.split(marker, 1)[1])
        assert issued["observation"] == witness
        assert issued["link"]["expected"] == witness["step"]["expect"]
        assert first_row["id"] in issued["protected"]
        assert "Semantic receiver decision" in message
        raise model.TransportError("writer reply withheld for acceptance")

    monkeypatch.setattr(model, "chat", withheld_writer)
    code, decision = _build(tmp_path, "semantic", semantic)

    assert code == 1 and decision["outcome"] == "refused", decision
    assert len(requested) == 1
    [attempt] = decision["attempts"]
    assert attempt["code"] == "interface:transport_unavailable"
    assert attempt["semantic_request"]["action"] == "repair"
    assert attempt["construction"]["scope"] == ["put", "save", "restore", "visible_at"]
    assert "format" not in requested[0]
    assert "Define only these methods: put, save, restore, visible_at." in requested[0]["messages"][0]["content"]
    wire = attempt["wire_construction"]
    frame = decision["original"]["interface"]
    basis = wire["behavior_basis"]
    plan = receiver_ast.plan(frame, SOURCE, {**attempt["construction"], "behavior_basis": basis}, basis,
                             version=receiver_ast.CURRENT_VERSION, public_layout="layout_policy" in wire)
    assert receiver_ast.schema_sha256(plan["schema"]) == wire["schema_sha256"]
    unauthorized = receiver_ast.decode(frame, SOURCE, "def extra(self): pass", plan, basis=basis)
    assert unauthorized["code"] == "construction:scope"
    allowed = receiver_ast.decode(frame, SOURCE, "def restore(self, now: int) -> None:\n    self.expiry = now + self.saved",
                                  plan, basis=basis)
    assert allowed["outcome"] == "written"
    assert attempt["counters"]["completed_replies"] == 0
    assert _read(out / "attempt_01" / "request.json") == requested[0]
    assert not (out / "attempt_01" / "reply.txt").exists()
    assert not (out / "attempt_01" / "candidate").exists()
    assert (out / "baseline" / "saved_lifetime.py").read_bytes() == Path(
        control["selected"]
    ).read_bytes()


def test_satisfying_both_semantic_probes_reaches_existing_delivery_gate(
    tmp_path, monkeypatch
):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    authored = _read(FIXTURE)
    source = SOURCE.replace("now + self.original", "now + self.saved")

    def unexpected_writer(*_args, **_kwargs):
        pytest.fail("A conforming starter needs no writer after the probes")

    monkeypatch.setattr(model, "chat", unexpected_writer)
    code, result = _build(tmp_path, "correct", _semantic(authored), source=source)
    assert code == 0 and result["outcome"] == "checked_histories", result
    assert result["attempts"] == []
    out = tmp_path / "correct"
    checked = _read(out / "receiver_public_targets_checked.json")
    targets = {row["link"]["probe"]: row["link"]["expected"] for row in checked["checks"].values()
               if row["link"].get("relation") is not None and row["standing"] == "checked"}
    assert targets == {name: {"return": value} for name, value in authored["expected"]["target"].items()}
    baseline = _read(out / "semantic_baseline.json")
    assert baseline["action"] == "deliver"
    assert baseline["evidence"]["adopted"] == checked["source_sha256"] == result["selected_sha256"]
    assert result["selected_sha256"] == hashlib.sha256(source.encode()).hexdigest()


def test_receiver_hands_back_intent_without_running_its_writer(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    semantic = _semantic(_read(FIXTURE))
    for probe in semantic["probes"]:
        probe["mode"] = "intent"
        del probe["execution"]

    def unexpected_writer(*_args, **_kwargs):
        pytest.fail("The writer cannot answer an intent question")

    monkeypatch.setattr(model, "chat", unexpected_writer)
    code, result = _build(tmp_path, "intent", semantic)
    assert code == 1 and result["outcome"] == "refused", result
    assert result["attempts"] == []
    assert [row["code"] for row in result["residuals"]] == [
        "interface:semantic_intent_open"
    ]
    out = tmp_path / "intent"
    question = _read(out / "semantic_question_01.json")
    assert question["question"]["action"] == "ask_intent"
    assert not (out / "semantic_observations_01").exists()


RETURN_STARTER = """class ItemPool:
    def __init__(self):
        self.free = {'known'}
        self.requested = False

    def withdraw(self, item):
        self.free.remove(item)
        self.requested = False
        return True

    def restore(self, item):
        self.requested = item == 'known'
        return False

    def listed(self, item):
        return item in self.free

    def contains(self, item):
        return item in self.free
"""
RETURN_PROSE = """Withdrawing the known item removes it from the pool. Restore must put it back and report success. Listing and membership must both reflect the pool. Restoring a foreign item is refused.

withdraw('known') returns True
restore('known') returns True
listed('known') returns True
restore('foreign') returns False
"""
MIXED_RETURN = """def restore(self, item):
    self.free.add(item)
    return True

def listed(self, item):
    return item in self.free or (item == 'known' and self.requested)
"""


def _return_frame():
    # Two rivals agree on the ordinary report and listing, but only one
    # predicts a correct-looking projection despite a missing effect.
    roles = ("reported", "listed_value", "actual")

    def predicts(*values):
        terms = [{"op": "eq", "args": [{"ref": role}, {"literal": value}]}
                 for role, value in zip(roles, values, strict=True)]
        return {"op": "and", "args": [terms[0], {"op": "and", "args": terms[1:]}]}

    def calls(*names):
        return [{"method": name, "args": ["known"]} for name in names]

    def probe(identifier, role, steps):
        return {"id": identifier, "mode": "receiver", "bind": {}, "output": role,
                "execution": {"history": {"steps": steps}, "point": len(steps) - 1}}

    # Same public method name as the experiment, but unrelated execution and
    # unrelated variant. Its larger coverage must not make it an early question.
    def unrelated(value):
        return {"op": "eq", "args": [{"ref": "unrelated"}, {"literal": value}]}

    return {
        "authority": {"kind": "authored", "source": RETURN_PROSE},
        "contract": {
            "format": "semantic.contract/1", "id": "effect_vs_projection",
            "roles": {key: {"sort": "bool", "domain": [False, True]}
                      for key in (*roles, "unrelated")},
            "definitions": {},
            "obligations": [
                {"id": "return_to_pool", "predicate": predicts(True, True, True),
                 "source": "Restoration reports success and makes the item present."},
                {"id": "fresh_pool", "predicate": unrelated(True),
                 "source": "Membership of the known item in a fresh pool."},
            ],
        },
        "policy": {"format": "semantic.policy/1", "sites": [
            {"id": "projection_only", "owner": "obligation", "name": "return_to_pool",
             "operator": "replace_relation", "path": [],
             "alternatives": [predicts(False, True, False), predicts(False, True, True)]},
            {"id": "fresh_membership", "owner": "obligation", "name": "fresh_pool",
             "operator": "replace_relation", "path": [], "alternatives": [unrelated(False)]},
        ]},
        "probes": [
            probe("fresh_membership", "unrelated", calls("contains")),
            probe("report_after_withdrawal", "reported", calls("withdraw", "restore")),
            probe("listing_after_restore", "listed_value", calls("withdraw", "restore", "listed")),
            probe("check_effect", "actual", calls("withdraw", "restore", "contains")),
        ],
    }


@pytest.mark.parametrize("semantic", [False, True], ids=["ordinary", "semantic"])
def test_mixed_reply_and_false_projection_change_the_next_request(tmp_path, semantic, typed_receiver_reply):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    out = tmp_path / "mixed"
    frame = {"module": None, "source": RETURN_STARTER, "starter": RETURN_STARTER}
    if semantic:
        frame["semantic"] = _return_frame()
    spec = {"path": "pool.py", "prose": RETURN_PROSE, "interface": frame}
    calls = []

    def scripted(_endpoint, payload, _timeout, _api):
        calls.append(payload)
        if len(calls) == 1:
            assert not list(out.glob("semantic_question_*.json"))
            return typed_receiver_reply(MIXED_RETURN)
        assert len(calls) == 2
        first = _read(out / "attempt_01" / "decision.json")
        assert first["transition"]["gained"] and first["transition"]["lost"]
        assert not first["selected"]
        if not semantic:
            assert not list(out.glob("semantic_question_*.json"))
            experiment = first["experiment"]
            assert "selected" not in experiment
            by_method = {tuple(probe["methods"]): probe for probe in experiment["probes"]}
            assert set(by_method) == {("listed",), ("restore",)}
            listing = by_method["listed",]["receiver_progress"]
            assert listing["preserved"] and not listing["progress"]
            assert not listing["completed_prefix_gains"]
            assert listing["raw_gains_outside_complete_prefixes"] == ["history:0:2"]
            restore = by_method["restore",]
            assert restore["code"] == "interface:probe_rejected"
            assert restore["receiver_progress"]["completed_prefix_gains"] == ["history:0:1", "history:0:2"]
            assert restore["transition"]["lost"] == ["history:0:3"]
            assert "history:0:3" in first["receiver_reasoning"]["protected"]
            assert first["next_action"] == "restore_prior_behavior"
            prompt = payload["messages"][-1]["content"]
            assert "Restore the previously passing obligations lost by this edit." in prompt
            retained = (out / "baseline" / spec["path"]).read_text()
            assert f"Current editable module:\n{retained}\n\n" in prompt
            raise model.TransportError("Control's later reply withheld")

        assert first["experiment"]["probes"][-1]["methods"] == ["listed"]
        receipt = _read(out / "semantic_question_01.json")
        assert receipt["question"]["action"] == "observe"
        assert receipt["plan"]["selected"]["id"] == "check_effect"
        assert receipt["plan"]["receiver_question"]["linked"] == ["report_after_withdrawal"]
        digest = first["experiment"]["selected"]
        assert receipt["source_sha256"] == digest
        assert first["semantic_decision"]["behavioral"]["source"] == first["candidate"]
        subset = first["semantic_selected_subpatch"]["behavioral"]
        assert subset["source"] == digest
        family = _read(out / "receiver_semantic.json")["family"]
        projection_only, effect_required = [v for v in family["variants"] if v["site"] == "projection_only"]
        for variant in (projection_only, effect_required):
            key = variant["id"]
            assert subset["rivals"][key]["supports"] == ["report_after_withdrawal", "listing_after_restore"]
            delta = first["semantic_selected_subpatch"]["evidence"]["behavioral_delta"]
            assert delta["rivals"][key] == {"before": "refuted", "after": "consistent_on_checked_points"}
        effect = receipt["checked"]["construction_requirement"]
        assert effect["observation"] == {"return": False}
        assert effect["expected"] == {"return": True}
        [fresh] = [v for v in family["variants"] if v["site"] == "fresh_membership"]
        assert effect["rule_out"] == [effect_required["id"], fresh["id"]]
        assert effect["exclusions"] == [
            {"variant": variant["id"], "witnesses": probes,
             **{k: variant[k] for k in ("site", "operator", "change")}}
            for variant, probes in (
                (effect_required, ["check_effect"]),
                (fresh, ["report_after_withdrawal", "check_effect"]),
            )
        ]
        [row] = receipt["coverage"]["contradicted"]
        assert set(effect["witnesses"]) == {"report_after_withdrawal", "check_effect"}
        assert effect["witnesses"]["check_effect"] == {
            "row": row["id"], "bindings": {}, "output": "actual",
            "observation": row["observed"], "expected": row["step"]["expect"],
        }
        assert effect["witnesses"]["report_after_withdrawal"]["output"] == "reported"
        assert effect["relations"]["obligations"] == frame["semantic"]["contract"]["obligations"]
        assert receipt["checked"]["behavioral"]["target"]["standing"] == "confirmed_reference"
        marker = "Semantic receiver decision from checked evidence:\n"
        text = payload["messages"][-1]["content"].split(marker, 1)[1]
        wire, _ = json.JSONDecoder().raw_decode(text)
        assert wire["construction_requirement"] == effect
        assert wire["evidence"]["source"] == effect["source"] == digest
        assert wire["evidence"]["observer"] == effect["observer"] == subset["observer"]
        assert wire["evidence"]["basis"] == effect["basis"] == subset["basis"]
        assert effect["obligation"] == "probe:check_effect:2"
        assert "rows" not in wire["evidence"] and "behavioral" not in wire
        assert set(payload["format"]["properties"]["bodies"]["properties"]) == {"withdraw", "restore", "contains"}
        # Execute an actual completion on the normal gate, but only after
        # demonstrating the changed task without a supplied repair answer.
        return typed_receiver_reply(
            "def restore(self, item):\n    if item != 'known' or item in self.free:\n        return False\n"
            "    self.free.add(item)\n    return True"
        )

    result = build.build(spec, out, "qwen3.5-4b", chat=scripted, interface_attempts=2)
    assert len(calls) == 2
    if not semantic:
        assert result["attempts"][-1]["code"] == "interface:transport_unavailable"
        first, second = result["attempts"]
        assert second["baseline"] == first["baseline"]
        return
    assert result["outcome"] == "checked_histories", result["residuals"]
    first, second = result["attempts"]
    assert second["baseline"] == first["experiment"]["selected"]
    assert second["selected"]
    assert second["semantic_decision"]["behavioral"]["target"]["source_fit"]["standing"] == "consistent_on_checked_points"
    candidate = _read(out / "attempt_02" / "candidate" / "observations.json")
    assert any(row.get("step", {}).get("source", {}).get("probe") == "check_effect"
               and row.get("observed") == {"return": True} and row["status"] == "passed"
               for row in candidate["rows"])
    checked = _read(Path(result["selected"]).parent / "observations.json")
    assert all(row["status"] in {"passed", "unjudged"} for row in checked["rows"])
