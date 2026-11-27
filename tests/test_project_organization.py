"""Authored organization remains binding through revisions and restore."""

import json

import pytest

from tests.test_build import AGREE
from tests.test_module_project import (
    proposal,
    read_report,
    scripted_selection,
    world,  # noqa: F401 -- shared CLI fixture
)
from uroboros.harness import project_organization as po


def test_organization_revision_and_restore(world, monkeypatch, tmp_path):  # noqa: F811
    _, root, responses, requests, invoke = world
    calls = scripted_selection(monkeypatch)
    org = {
        "module_count": 2,
        "owners": {"measure": "measure_cmd", "width": "math_core"},
        "requires_edges": [["measure_cmd", "math_core"]],
        "forbids_edges": [["math_core", "measure_cmd"]],
        "guidance": ["Keep effects at the command boundary."],
    }
    path = tmp_path / "authored_organization.json"
    path.write_text(json.dumps(org))

    first = proposal()  # 3 modules: violates authored module_count 2
    second = proposal()
    second["public"]["implementation_module"] = "measure_cmd"
    second["helpers"][0]["implementation_module"] = "math_core"

    responses.extend([first, second, AGREE, AGREE, AGREE])
    status, out = invoke("--organization", str(path), budget=1)
    assert status == 0 and out["code"] == "project:checked", out
    assert read_report(root, 0)["code"] == "project:organization_module_count"
    accepted = read_report(root, 1)["translation"]
    assert accepted["layout"] == org["owners"]
    assert accepted["organization"] == org
    assert len(calls) == 1 and not responses and len(requests) == 5
    assert json.loads((root / "organization.json").read_text()) == org
    for request in requests[:2]:
        wire = json.loads(request["messages"][0]["content"])
        assert wire["organization"] == org
    assert wire["previous_attempts"][0]["residuals"] == [
        {
            "code": po.CODE_MODULE_COUNT,
            "required": 2,
            "observed": 3,
            "modules": ["measure_cmd", "measure_logic", "width_logic"],
        },
    ]

    saved = (root / "organization.json").read_bytes()
    path.unlink()
    status, out = invoke("--resume", budget=1)
    assert status == 0 and out["restored"]
    assert (root / "organization.json").read_bytes() == saved
    assert len(requests) == 5 and len(calls) == 1

    (root / "organization.json").write_text(json.dumps({**org, "module_count": 3}))
    status, out = invoke("--resume", budget=1)
    assert status == 2 and out["code"] == "project:checkpoint_basis_changed"
    assert len(requests) == 5 and len(calls) == 1

    # Missing persisted authority fails closed.
    (root / "organization.json").unlink()
    status, out = invoke("--resume", budget=1)
    assert status == 2 and out["code"] == "project:checkpoint_basis_changed"
    assert len(requests) == 5 and len(calls) == 1

    # An incompatible explicit authority file fails too.
    (root / "organization.json").write_bytes(saved)
    other = tmp_path / "other_organization.json"
    other.write_text(json.dumps({**org, "module_count": 3}))
    status, out = invoke("--resume", "--organization", str(other), budget=1)
    assert status == 2 and out["code"] == "project:checkpoint_organization_changed"
    assert len(requests) == 5 and len(calls) == 1


def test_validate_canonicalizes_authority():
    spec = {
        "module_count": 3,
        "owners": {"width": "b_mod", "measure": "a_mod"},
        "requires_edges": [["c_mod", "b_mod"], ["b_mod", "a_mod"]],
        "forbids_edges": [["c_mod", "a_mod"]],
        "guidance": ["Prefer small modules."],
    }
    got = po.validate(spec)
    assert list(got["owners"]) == ["measure", "width"]
    assert got["requires_edges"] == [["b_mod", "a_mod"], ["c_mod", "b_mod"]]
    assert got["guidance"] == ["Prefer small modules."]
    assert po.validate({"guidance": ["only advice"]}) == {"guidance": ["only advice"]}
    assert po.validate(got) == got


def test_decode_rejects_repeated_keys_and_bad_encoding():
    for raw in (
        b'{"module_count": 2, "module_count": 3}',
        b'{"owners": {"f": "a_mod", "f": "b_mod"}}',
        b"\xff",
        b"{",
        b"[" * 100000,
    ):
        with pytest.raises(ValueError) as caught:
            po.decode(raw)
        assert str(caught.value) == po.INVALID
    assert po.decode(b'{"module_count": 2}') == {"module_count": 2}


@pytest.mark.parametrize(
    "bad",
    [
        None,
        [],
        {},
        {"unknown": 1},
        {"module_count": True},
        {"module_count": 1},
        {"module_count": 4},
        {"module_count": 2.0},
        {"owners": {}},
        {"owners": {"measure": 1}},
        {"owners": {"measure": "a", "width": "b", "x": "c"}, "module_count": 2},
        {"requires_edges": [["a_mod", "a_mod"]]},
        {"requires_edges": [["a_mod", "b_mod"], ["a_mod", "b_mod"]]},
        {"requires_edges": [["a_mod"]]},
        {"requires_edges": [["a_mod", "b_mod"]], "forbids_edges": [["a_mod", "b_mod"]]},
        {"guidance": []},
        {"guidance": ["  "]},
        {"guidance": [1]},
        {"requires_edges": [["a_mod", "b_mod"], ["b_mod", "a_mod"]]},
        {
            "requires_edges": [
                ["a_mod", "b_mod"],
                ["b_mod", "c_mod"],
                ["c_mod", "a_mod"],
            ]
        },
        {"module_count": 2, "requires_edges": [["a_mod", "b_mod"], ["b_mod", "c_mod"]]},
        {
            "module_count": 2,
            "owners": {"f": "c_mod"},
            "requires_edges": [["a_mod", "b_mod"]],
        },
    ],
)
def test_validate_rejects_malformed_and_conflicting(bad):
    with pytest.raises(ValueError) as caught:
        po.validate(bad)
    assert str(caught.value) == po.INVALID


def test_check_layout_reports_exact_residuals():
    spec = {"module_count": 2, "owners": {"measure": "a_mod", "width": "b_mod"}}
    cli = {"module": "a_mod"}
    assert po.check_layout(spec, {"measure": "a_mod", "width": "b_mod"}, cli) is None
    owner = po.check_layout(
        {"owners": {"measure": "a_mod", "width": "b_mod"}},
        {"measure": "a_mod", "width": "c_mod"},
        cli,
    )
    assert owner == {
        "code": po.CODE_OWNER,
        "function": "width",
        "required": "b_mod",
        "observed": "c_mod",
    }
    missing = po.check_layout({"owners": {"zed": "a_mod"}}, {"measure": "a_mod"}, cli)
    assert missing["observed"] is None
    count = po.check_layout(
        {"module_count": 3}, {"measure": "a_mod", "width": "b_mod"}, cli
    )
    assert count == {
        "code": po.CODE_MODULE_COUNT,
        "required": 3,
        "observed": 2,
        "modules": ["a_mod", "b_mod"],
    }


def test_check_edges_required_and_forbidden_residuals():
    spec = {
        "requires_edges": [["a_mod", "b_mod"]],
        "forbids_edges": [["b_mod", "a_mod"]],
    }
    assert po.check_edges(spec, {"a_mod": ["b_mod"], "b_mod": []}) is None
    assert po.check_edges(spec, {"b_mod": []}) == {
        "code": po.CODE_REQUIRED_EDGE,
        "edge": ["a_mod", "b_mod"],
        "required": True,
        "observed": False,
    }
    assert po.check_edges(spec, {"a_mod": ["b_mod"], "b_mod": ["a_mod"]}) == {
        "code": po.CODE_FORBIDDEN_EDGE,
        "edge": ["b_mod", "a_mod"],
        "required": False,
        "observed": True,
    }
    assert po.check_edges({"forbids_edges": [["x_mod", "y_mod"]]}, {}) is None


def test_review_gets_advisory_guidance(world, monkeypatch, tmp_path):  # noqa: F811
    _, _, responses, requests, invoke = world
    scripted_selection(monkeypatch)
    org = {
        "module_count": 3,
        "guidance": ["Keep effects at the command boundary."],
    }
    path = tmp_path / "org.json"
    path.write_text(json.dumps(org))
    responses.extend([proposal(), AGREE, AGREE, AGREE])
    status, out = invoke("--organization", str(path), budget=1)
    assert status == 0, out
    wire = json.loads(requests[1]["messages"][0]["content"])
    assert wire["organization"] == org
    assert "binding" in wire["organization_note"]
    assert "guidance field is advisory" in wire["organization_note"]


def test_cli_refuses_forbidden_edge_on_viable_two_modules(world, monkeypatch, tmp_path):  # noqa: F811
    _, root, responses, requests, invoke = world
    calls = scripted_selection(monkeypatch)
    path = tmp_path / "org.json"
    path.write_text(
        json.dumps(
            {"module_count": 2, "forbids_edges": [["measure_cmd", "width_logic"]]}
        )
    )
    two = proposal()
    two["public"]["implementation_module"] = "measure_cmd"
    two["helpers"][0]["implementation_module"] = "width_logic"
    responses.extend([two, AGREE])
    status, out = invoke("--organization", str(path), budget=0)
    assert status == 1 and out["code"] == po.CODE_FORBIDDEN_EDGE
    assert read_report(root, 0)["code"] == po.CODE_FORBIDDEN_EDGE
    assert not calls and not responses and len(requests) == 2


def test_single_module_first_design_selects_partition(world, monkeypatch, tmp_path):  # noqa: F811
    _, root, responses, requests, invoke = world
    calls = scripted_selection(monkeypatch)
    org = {
        "module_count": 2,
        "owners": {"measure": "logic", "width": "logic"},
        "requires_edges": [["measure_cmd", "logic"]],
        "guidance": ["Isolate effects."],
    }
    path = tmp_path / "org.json"
    path.write_text(json.dumps(org))

    single = proposal()
    single["public"]["implementation_module"] = single["command"]["module"]
    single["helpers"][0]["implementation_module"] = single["command"]["module"]

    reply = {
        "outcome": "move_owners",
        "module": "logic",
        "owners": {"measure": True, "width": True},
    }
    responses.extend([single, reply, AGREE, AGREE, AGREE])
    status, out = invoke("--organization", str(path), budget=1)
    assert status == 0 and out["code"] == "project:checked", out
    report = read_report(root, 1)
    assert (
        report["translation"]["calls"][0]["operation"] == "project_partition_selection"
    )
    assert report["translation"]["layout"] == org["owners"]
    assert report["translation"]["organization"] == org
    assert len(calls) == 1 and not responses and len(requests) == 5
    wire = json.loads(requests[1]["messages"][0]["content"])
    assert wire["organization"] == org
