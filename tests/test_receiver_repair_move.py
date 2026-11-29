import hashlib
import json

from uroboros.harness import receiver_repair_move as move

SRC = (
    "class Box:\n"
    "    def __init__(self):\n"
    "        self.items = []\n"
    "        self.n = 0\n"
    "    def put_zz(self, x):\n"
    "        return x\n"
    "    def drop_yy(self, x):\n"
    "        return x\n"
    "    def peek_qq(self):\n"
    "        return len(self.items) + self.n\n"
    "    def other_ww(self):\n"
    "        return 1\n"
)
SIGS = {
    n: {}
    for n in ("__init__", "put_zz", "drop_yy", "peek_qq", "other_ww")
}
SHAPE = {"class_name": "Box", "signatures": SIGS}


def row(i, s, method, status, change, observed=None):
    return {
        "id": f"history:{i}:{s}",
        "step": {"method": method, "args": [], "kwargs": {}, "source": "x"},
        "status": status,
        "observed": observed if observed is not None else {"return": 1},
        "receiver_change": change,
    }


def change(**kw):
    base = {"code": "receiver:compared", "changed": [], "created": [], "removed": [], "equal": []}
    base.update(kw)
    return base


def measured(rows):
    return {"code": "interface:observed", "rows": rows}


def test_linked_scope_includes_failed_observer():
    rows = [
        row(0, 0, "put_zz", "passed", change(changed=["items"])),
        row(0, 1, "peek_qq", "contradicted", change()),
    ]
    plan = move.prepare(SRC, SHAPE, measured(rows), set())
    assert plan is not None
    assert set(plan["scope"]) == {"put_zz", "peek_qq"}
    assert plan["warrant"]["witnesses"][0]["effect"]["changed"] == ["items"]
    assert plan["warrant"]["witnesses"][0]["decisive"] == ["items"]
    assert plan["warrant"]["standing"] == "advisory"
    assert plan["warrant"]["failed_ids"] == ["history:0:1"]
    assert "other_ww" not in plan["scope"]


def test_multiple_linked_producers():
    rows = [
        row(0, 0, "put_zz", "passed", change(changed=["items"])),
        row(0, 1, "drop_yy", "unjudged", change(changed=["n"])),
        row(0, 2, "peek_qq", "contradicted", change()),
    ]
    plan = move.prepare(SRC, SHAPE, measured(rows), set())
    assert plan is not None
    assert set(plan["scope"]) == {"put_zz", "drop_yy", "peek_qq"}
    w = {x["method"]: x for x in plan["warrant"]["witnesses"]}
    assert w["put_zz"]["decisive"] == ["items"]
    assert w["drop_yy"]["decisive"] == ["n"]
    assert plan["warrant"]["failed_ids"] == ["history:0:2"]
    assert plan["warrant"]["bound"]["scope_size"] == 3


def test_multiple_contradictions_same_history():
    rows = [
        row(0, 0, "put_zz", "passed", change(changed=["items"])),
        row(0, 1, "peek_qq", "contradicted", change()),
        row(0, 2, "drop_yy", "passed", change(changed=["n"])),
        row(0, 3, "peek_qq", "contradicted", change()),
    ]
    plan = move.prepare(SRC, SHAPE, measured(rows), set())
    assert plan is not None
    assert set(plan["scope"]) == {"put_zz", "drop_yy", "peek_qq"}
    assert plan["warrant"]["failed_ids"] == ["history:0:1", "history:0:3"]


def test_inactive_method_excluded():
    shape = {"class_name": "Box", "signatures": {"peek_qq": {}}}
    rows = [
        row(0, 0, "put_zz", "passed", change(changed=["items"])),
        row(0, 1, "peek_qq", "contradicted", change()),
    ]
    plan = move.prepare(SRC, shape, measured(rows), set())
    assert plan is not None
    assert plan["scope"] == ["peek_qq"]


def test_max_scope_abstains():
    names = [f"m{i}" for i in range(7)]
    src = "class Box:\n" + "".join(
        f"    def {n}(self):\n        return self.a{i}\n"
        for i, n in enumerate(names)
    )
    src += "    def obs(self):\n        return [" + ",".join(f"self.a{i}" for i in range(7)) + "]\n"
    shape = {"class_name": "Box", "signatures": {n: {} for n in names + ["obs"]}}
    rows = [
        row(0, i, n, "passed", change(changed=[f"a{i}"]))
        for i, n in enumerate(names)
    ]
    rows.append(row(0, 7, "obs", "contradicted", change()))
    assert move.prepare(src, shape, measured(rows), set()) is None


def test_no_link_singleton():
    rows = [
        row(0, 0, "other_ww", "passed", change(changed=["zzz"])),
        row(0, 1, "peek_qq", "contradicted", change()),
    ]
    plan = move.prepare(SRC, SHAPE, measured(rows), set())
    assert plan is not None
    assert "part_plans" not in plan
    assert plan["scope"] == ["peek_qq"]
    assert "signature" in plan


def test_repeat_scope_abstains():
    rows = [
        row(0, 0, "put_zz", "passed", change(changed=["items"])),
        row(0, 1, "peek_qq", "contradicted", change()),
    ]
    digest = hashlib.sha256(SRC.encode()).hexdigest()
    plan = move.prepare(SRC, SHAPE, measured(rows), set())
    again = move.prepare(SRC, SHAPE, measured(rows), {(digest, tuple(plan["scope"]))})
    assert again is None


def test_other_history_not_used():
    rows = [
        row(1, 0, "put_zz", "passed", change(changed=["items"])),
        row(0, 0, "peek_qq", "contradicted", change()),
    ]
    plan = move.prepare(SRC, SHAPE, measured(rows), set())
    assert plan["scope"] == ["peek_qq"]


def test_unobserved_abstains():
    assert move.prepare(SRC, SHAPE, {"code": "interface:other", "rows": []}, set()) is None


def test_render_group_and_schema_refusal():
    rows = [
        row(0, 0, "put_zz", "passed", change(changed=["items"])),
        row(0, 1, "peek_qq", "contradicted", change()),
    ]
    plan = move.prepare(SRC, SHAPE, measured(rows), set())
    ok = move.render(json.dumps({"peek_qq": "return len(self.items) + 0"}), plan)
    assert isinstance(ok, str) and "def peek_qq" in ok
    bad = move.render(json.dumps({"other_ww": "return 2"}), plan)
    assert bad["outcome"] == "refused"
    empty = move.render(json.dumps({"peek_qq": ""}), plan)
    assert empty["outcome"] == "refused"
    dup = move.render('{"peek_qq": "return 1", "peek_qq": "return 2"}', plan)
    assert dup["outcome"] == "refused"
    notjson = move.render("nope", plan)
    assert notjson["outcome"] == "refused"


def test_module_binding_uses_compatible_refusal_and_rejects_foreign_decode_basis():
    from uroboros.harness import interface_calls, interface_shape

    source = "from itertools import product\n\n" + SRC
    frame = {"source": source, "module": None}
    shape = interface_shape.inspect_interface(source, source, None)
    basis = "a" * 64

    def refusal(text):
        patch = interface_calls.decode_archive(frame, source, text, None)
        return move.construction_refusal(patch, source, basis, None)

    first = refusal("def put_zz(self, x):\n    from itertools import product\n    return x")
    incompatible = refusal("def put_zz(self, x):\n    from itertools import product as cartesian\n    return x")
    assert not move.same_construction_refusal(first, incompatible)
    unknown = refusal("def invented(self):\n    from itertools import product\n    return 1")
    assert move.prepare_module_import(source, shape, frame, unknown, basis=basis) is None
    assert move.prepare_module_import(source, shape, frame, first, basis="f" * 64) is None
    plan = move.prepare_module_import(source, shape, frame, first, basis=basis)
    assert plan["fixed_module_import"]["standing"] == "existing"
    reply = json.dumps({"body": "return next(product([x]))[0]"})
    assert interface_calls.decode_archive(frame, source, reply, plan, basis="f" * 64)["code"] == "construction:basis"
    accepted = interface_calls.decode_archive(frame, source, reply, plan, basis=basis)
    assert accepted["source"].count("from itertools import product") == 1
    assert accepted["methods"] == ["put_zz"]
