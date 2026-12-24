"""Prepare-only admission of a composed Uroboros delivery.

Recomputes the exact expected delivery from the unit contract, builds a fresh
stage, runs native `converge` once per physical owner, and admits nothing
unless every native certificate is complete and the stage is unchanged.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from . import contract, detective, module_layout, project

_PYTEST = (
    '[tool.pytest.ini_options]\npythonpath = ["."]\ntestpaths = ["tests"]\n'
    'markers = ["detective: generated Detective tests"]\n'
)
_TEST = "tests/test_project_contract.py"


def _fail(code: str, **evidence) -> dict:
    return {"outcome": "blocked", "code": code, **evidence}


def _setup(run, owner, stage, eng, index):
    """Read the process ledger before regime writes its own observation."""
    root = ["--project-root", str(stage)]
    doctor = run(["doctor", owner, *root, "--green", "--red"], stage, eng, timeout_s=25)
    regime = run(["regime", owner, *root], stage, eng, timeout_s=25)
    reference = f"measurement/{index}-setup.json"
    project._save(stage / reference, {"doctor": doctor, "regime": regime})
    green = (doctor.get("payload") or {}).get("green") or {}
    payload = regime.get("payload") or {}
    resolved = payload.get("regime") or {}
    decision = payload.get("decision") or {}
    blocked = (decision.get("state") or {}).get("blocked")
    if doctor.get("exit") != 0 or green.get("code") != "clean":
        return reference, "project:owner_setup_unavailable"
    if (
        regime.get("exit") != 0
        or blocked != []
        or resolved.get("shadow") is not None
        or resolved.get("root") != str(stage)
        or resolved.get("target") != str(stage / owner.partition("::")[0])
    ):
        return reference, "project:owner_regime_unavailable"
    return reference, None


def prepare(design: Path, report: dict, stage: Path, *, observe=None) -> dict:
    ref = None
    try:
        design, stage = Path(design).resolve(), Path(stage).resolve()
        assembly, translation = report["assembly"], report["translation"]
        layout, cli = translation["layout"], translation["cli"]
        if not (
            report["outcome"] == "done"
            and report["code"] == "project:checked"
            and report["delivery"] == "delivery"
            and assembly["outcome"] == "written"
            and report["integration"]["outcome"] == "checked"
            and isinstance(layout, dict)
            and layout
            and isinstance(cli, dict)
            and isinstance(assembly["files"], dict)
            and assembly["files"]
            and isinstance(assembly["owners"], dict)
            and assembly["owners"]
        ):
            return _fail("project:report_malformed")

        # Exact expected bytes, recomputed from the unit contract and its source.
        selected = report["selected_unit"]
        unit_dir = project._local(design, selected, directory=True)
        unit = project._load(project._local(design, f"{selected}/contract.json"))
        source = project._local(unit_dir, unit["path"]).read_text()
        problem, expected = module_layout._render(unit, source, layout, cli)
        if problem:
            return _fail("project:delivery_unrenderable", detail=problem)
        reported = assembly["files"]
        delivery = project._local(design, report["delivery"], directory=True)
        if set(expected) != set(reported) or any(
            Path(name).name != name
            or not name.endswith(".py")
            or hashlib.sha256(data).hexdigest() != reported[name]
            or project._hash(project._local(delivery, name)) != reported[name]
            for name, data in expected.items()
        ):
            return _fail("project:delivery_mismatch")
        owners = module_layout.ownership(unit, layout, expected)
        if not project._same(owners, assembly["owners"]):
            return _fail("project:ownership_mismatch")
        physical = sorted({entry["owner"] for entry in owners.values()})
        if len(physical) != len(owners) or any(
            o.split("::", 1)[0] not in expected for o in physical
        ):
            return _fail("project:owners_not_distinct")

        # Fresh stage: sources, contract tests, stage-only pytest configuration.
        if stage.exists():
            return _fail("project:stage_not_fresh")
        (stage / "tests").mkdir(parents=True, exist_ok=True)
        verdict, tests = contract.render_tests(
            {
                **unit,
                "test_imports": [
                    f"from {module} import {fn}"
                    for fn, module in sorted(layout.items())
                ],
            }
        )
        if verdict != "ok":
            return _fail("project:integration_tests", detail=verdict)
        seen = {**expected, _TEST: tests.encode()}
        for rel, data in seen.items():
            (stage / rel).write_bytes(data)
        config = stage / "pyproject.toml"
        config.write_text(_PYTEST)
        seen = {rel: hashlib.sha256(data).hexdigest() for rel, data in seen.items()}

        if detective.sandbox_state() != "sandboxed":
            return _fail("project:sandbox_unavailable")
        eng = detective.engine()
        if eng.get("state") != "ok":
            return _fail("project:engine_unavailable")
        run = observe or detective.run
        (stage / "measurement").mkdir()
        store, measurements, states, pins = {}, {}, {}, set()
        for n, owner in enumerate(physical, 1):
            setup, problem = _setup(run, owner, stage, eng, n)
            if problem:
                return _fail(problem, owner=owner, setup=setup)
            states[owner] = setup
            argv = ["converge", owner, "--project-root", str(stage), "--deadline", "45"]
            result = run(argv, stage, eng, timeout_s=55)
            ref = f"measurement/{n}.json"
            project._save(stage / ref, result)
            payload, certs = result.get("payload"), result.get("certificates")
            if not isinstance(payload, dict) or not isinstance(certs, dict):
                return _fail(
                    "project:owner_measurement_unavailable",
                    owner=owner,
                    measurement=ref,
                    native=result.get("outcome"),
                )
            state = payload["decision"]["state"]
            cert = certs.get(owner)
            digest = payload.get("function_digest")
            if not (
                type(result["exit"]) is int
                and result["exit"] == 0
                and result["sandbox"] == "sandboxed"
                and payload["function"] == owner
                and payload["measurement_gateable"] is True
                and state["standing"] == "complete"
                and isinstance(cert, dict)
                and cert["standing"] == "complete"
                and payload.get("cut_reasons", []) == []
                and cert.get("cut_reasons", []) == []
                and not cert.get("refusal")
                and isinstance(digest, str)
                and digest
                and digest == cert["function_digest"]
                and owner not in store
                and all(
                    k in store and project._same(certs[k], store[k])
                    for k in certs
                    if k != owner
                )
            ):
                return _fail(
                    "project:owner_measurement_unavailable",
                    owner=owner,
                    measurement=ref,
                    native=result.get("outcome"),
                    cut_reasons=payload.get("cut_reasons"),
                    setup=setup,
                )
            written = payload.get("written_path")
            if written:
                resolved = Path(written)
                if resolved.is_absolute():
                    resolved = resolved.relative_to(stage)
                path = project._local(stage, resolved.as_posix())
                if (
                    resolved.parent.as_posix() != "tests/detective"
                    or path.suffix != ".py"
                ):
                    return _fail(
                        "project:pin_path_invalid", owner=owner, measurement=ref
                    )
                pins.add(path)
            store[owner] = cert
            measurements[owner] = ref

        if pins:
            paths = sorted(str(pin) for pin in pins)
            if detective.pins_integrity(paths, eng) != dict.fromkeys(paths, "intact"):
                return _fail("project:pins_not_intact", measurement=ref)
        native_ledger = project._load(
            project._local(stage, "tests/detective/certificates.json")
        )
        if not project._same(store, native_ledger):
            return _fail("project:certificate_store_changed")
        files = {rel: project._hash(project._local(stage, rel)) for rel in seen}
        if files != seen or project._local(stage, config.name).read_text() != _PYTEST:
            return _fail("project:stage_changed", measurement=ref)
        files.update({p.relative_to(stage).as_posix(): project._hash(p) for p in pins})
        return {
            "outcome": "prepared",
            "code": "project:owners_checked",
            "files": files,
            "certificates": store,
            "measurements": measurements,
            "states": states,
            "owners": physical,
        }
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
        return _fail(
            "project:stage_evidence_malformed", measurement=ref, detail=str(exc)
        )
