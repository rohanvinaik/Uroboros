"""Admit a unit from its terminal Detective records and carry its evidence into a target repository.

Detective supplies current definition identity and the audit gate. The junction
judges the pin records against the current confirmed premises.
The target gate runs on the placed module and tests. A successful placement copies Detective's
certificate and commits the paths. A failed placement restores them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

from . import contract, decisions, detective, junction, premises

# Detective's own classes of what a settled converge leaves, as possession's typed state names them
# (possession._ROWS["converge"]): still killable, unclassified, unresolved, unproven-equivalent, crash-only.
SURVIVOR_CLASSES = ("killable", "unclassified", "unresolved", "unproven_equivalent", "crash_only")

# ── The clean check and the survivors (pure) ─────────────────────────────────────────────────────────────────────


def clean(record: object) -> str:
    """Did the unit's Detective phase end clean (pure)? ``clean``; or ``not_written:<outcome>`` when the play wrote no
    module; or the first ending that is not clean, as ``<class>:<qualname>`` (the folder's setup as ``<class>:``); or
    ``unread`` for a record that is not a play's."""
    if not isinstance(record, dict) or not isinstance(record.get("outcome"), str):
        return "unread"
    if record["outcome"] != "written":
        return f"not_written:{record['outcome']}"
    detective = record.get("detective")
    setup = detective.get("setup") if isinstance(detective, dict) else None
    functions = detective.get("functions") if isinstance(detective, dict) else None
    if not isinstance(setup, dict) or not isinstance(functions, dict):
        return "unread"
    for qualname, outcome in [("", setup), *functions.items()]:
        given = outcome.get("class") if isinstance(outcome, dict) else None
        if given != "clean":
            return f"{given if isinstance(given, str) and given else 'unread'}:{qualname}"
    return "clean"


def _last_state(outcome: object) -> object:
    runs = outcome.get("runs") if isinstance(outcome, dict) else None
    correctness = [r for r in runs or [] if isinstance(r, dict) and not r.get("taste")] if isinstance(runs, list) else []
    if not correctness:
        return None
    last = correctness[-1]
    decision = last.get("decision")
    return decision.get("state") if isinstance(decision, dict) else last.get("state")


def survivors(record: object) -> dict:
    """Each function's survivors, by Detective's own class, as its last correctness run left them (pure):
    ``{<qualname>: {"standing", "killed", "residual", <class>: <count>, ...}}``, its last typed state's own fields
    (``SURVIVOR_CLASSES``); a function with no typed state is ``{"standing": "unread"}``. Nothing is flagged and
    nothing probed beyond Detective's own blocks (the founder, 2026-10-07, separation [8] and [11]): the module is
    admitted modulo these, as Detective's COMPLETE reads them."""
    detective = record.get("detective") if isinstance(record, dict) else None
    functions = detective.get("functions") if isinstance(detective, dict) else None
    out: dict = {}
    for qualname, outcome in (functions or {}).items() if isinstance(functions, dict) else []:
        state = _last_state(outcome)
        if not isinstance(state, dict):
            out[qualname] = {"standing": "unread"}
            continue
        given_standing, given_facts = state.get("standing"), state.get("facts")
        if isinstance(given_standing, str):
            terminal = outcome["runs"][-1]["decision"]
            out[qualname] = {"standing": given_standing, "residual": terminal.get("residual"), **{k: v for k, v in state.items() if k != "standing"}}
            continue
        standing: dict = given_standing if isinstance(given_standing, dict) else {}
        facts: dict = given_facts if isinstance(given_facts, dict) else {}
        classes = {name: facts[name] for name in SURVIVOR_CLASSES if name in facts}
        out[qualname] = {"standing": standing.get("code", "unread"), "killed": standing.get("killed"), "residual": facts.get("residual"), **classes}
    return out


def pinned_file(record: object, qualname: str) -> str:
    """The test file Detective wrote its pins for one function into, as its last correctness run names it (pure), or
    ``""`` when it wrote none."""
    detective = record.get("detective") if isinstance(record, dict) else None
    functions = detective.get("functions") if isinstance(detective, dict) else None
    state = _last_state(functions.get(qualname)) if isinstance(functions, dict) else None
    facts = state.get("facts") if isinstance(state, dict) else None
    wrote = facts.get("wrote") if isinstance(facts, dict) else None
    path = wrote.get("path") if isinstance(wrote, dict) else None
    return path if isinstance(path, str) else ""


# ── The junction, under the names admission has always offered (one implementation: ``junction``) ──────────────

pins = junction.pins
intent_names = junction.intent_names
held_back = junction.handbacks


# ── Placement and the replay (each acts) ─────────────────────────────────────────────────────────────────────────


def _gate(target: Path) -> list:
    """The target repository's own gate: its ``scripts/ci_local.sh``, else its test suite under its own interpreter."""
    if (target / "scripts" / "ci_local.sh").exists():
        return ["bash", "scripts/ci_local.sh"]
    python = target / ".venv" / "bin" / "python"
    return [str(python) if python.exists() else sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]


def placed_files(unit: Path, source: dict, pinned: list) -> list:
    """What placement copies (pure over the unit's folder): ``[[from, to], ...]``, each ``to`` relative to the target:
    the module at its contract path, its intent tests, and each test file Detective pinned for it."""
    path = PurePosixPath(source["path"])
    tests = f"tests/test_{path.stem}.py"
    out = [[str(unit / str(path)), str(path)], [str(unit / tests), tests]]
    return out + [[str(unit / p), p] for p in pinned if p]


def place(unit: Path, source: dict, pinned: list, target: Path, message: str, run: Callable | None = None, *,
          labels: dict | None = None, project_files: list | None = None, audit_basis=None, destination_audit=None) -> tuple:
    """Place a checked unit or explicit project manifest and undo failed placement."""
    if contract.PUBLIC_AUTHORITY_PENDING in source:
        return contract.PUBLIC_AUTHORITY_PENDING, ""
    sh = run or subprocess.run

    def git(*args: str, index: Path | None = None) -> subprocess.CompletedProcess:
        options = {} if index is None else {"env": {**os.environ, "GIT_INDEX_FILE": str(index)}}
        return sh(["git", "-C", str(target), *args], capture_output=True, text=True, check=False, **options)

    top = git("rev-parse", "--show-toplevel")
    if top.returncode or Path(top.stdout.strip()).resolve() != target.resolve():
        return "target:not_a_repository", ""
    git_dir = git("rev-parse", "--absolute-git-dir")
    if git_dir.returncode:
        return "target:not_a_repository", ""
    lock = Path(git_dir.stdout.strip()) / "uroboros-admission.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        return "target:busy", ""
    except OSError as exc:
        return "target:lock", str(exc)
    try:
        if audit_basis is None:
            return _place_locked(unit, source, pinned, target, message, sh, git, labels, project_files)
        with TemporaryDirectory() as temporary:
            index_path = Path(temporary) / "index"

            def isolated_git(*args):
                return git(*args, index=index_path)

            return _place_locked(unit, source, pinned, target, message, sh, git, labels, project_files,
                                 audit_basis=audit_basis, destination_audit=destination_audit,
                                 isolated_git=isolated_git)
    finally:
        lock.rmdir()


def _valid_project_files(names, ledger):
    if type(names) is not list or not names or any(type(name) is not str for name in names) or len(set(names)) != len(names):
        return False
    for name in names:
        relative = PurePosixPath(name)
        if (not name or name == "." or name == ledger or name.startswith("/") or "\\" in name or "\0" in name
                or ".." in relative.parts or relative.as_posix() != name):
            return False
    return True


def _placement_audit(target, module, labels, pinned, paths, basis, git):
    """Audit the staged destination without writing Detective state into the target."""
    if _file_digests(target, basis) != basis:
        return "target:audit_basis_changed", {}
    staged = git("add", "-A", "--", *paths)
    if staged.returncode:
        return "target:audit_stage", {"detail": staged.stderr}
    with TemporaryDirectory() as directory:
        snapshot = Path(directory)
        copied = git("checkout-index", "--all", f"--prefix={snapshot}/")
        if copied.returncode:
            return "target:audit_snapshot", {"detail": copied.stderr}
        if _file_digests(snapshot, basis) != basis:
            return "target:audit_basis_changed", {}
        status, evidence = _audit_current(snapshot, module, labels, pinned, detective.engine())
    if status != "checked":
        return "target:" + status, evidence
    if _file_digests(target, basis) != basis or git("diff", "--quiet", "--", *paths).returncode:
        return "target:audit_basis_changed", evidence
    return "checked", evidence


def _commit_audited(git, isolated_git, parent, message, paths, ledger, carry_ledger, undo):
    """Commit exactly the audited index plus the newly installed certificate ledger."""
    if carry_ledger:
        staged = isolated_git("add", "--", ledger)
        if staged.returncode:
            return undo(f"stage:{staged.returncode}", staged.stderr)
    tree = isolated_git("write-tree")
    if tree.returncode:
        return undo("target:audit_tree", tree.stderr)
    if git("rev-parse", "HEAD").stdout.strip() != parent:
        return undo("target:head_changed")
    committed = isolated_git("commit", "-q", "--allow-empty", "-m", message)
    if committed.returncode:
        return undo(f"commit:{committed.returncode}", committed.stderr)
    revision = git("rev-parse", "HEAD", "HEAD^", "HEAD^{tree}")
    identities = revision.stdout.splitlines()
    if revision.returncode or len(identities) != 3:
        return "target:commit_unproven", revision.stderr
    commit, actual_parent, actual_tree = identities
    if actual_parent != parent or actual_tree != tree.stdout.strip():
        return "target:commit_basis_changed", {"commit": commit, "expected_tree": tree.stdout.strip()}
    reset = git("reset", "-q", commit, "--", *paths)
    if reset.returncode:
        return "target:index_sync_unproven", reset.stderr
    return "placed", commit


def _place_locked(unit, source, pinned, target, message, sh, git, labels, project_files=None, *,
                  audit_basis=None, destination_audit=None, isolated_git=None):
    status = git("status", "--porcelain")
    if status.returncode or status.stdout.strip():
        return "target:dirty", ""
    if git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip() != "main":
        return "target:not_main", ""
    parent = git("rev-parse", "HEAD").stdout.strip() if isolated_git is not None else None
    module = source["path"]
    ledger = "tests/detective/certificates.json"
    subject = f"admit {module}:"
    revision_base = git("log", "-1", "--fixed-strings", f"--grep={subject}", "--format=%H").stdout.strip()
    previous = git("show", "-s", "--format=%B", revision_base).stdout.splitlines() if revision_base else []
    revises = source.get("revises")
    if project_files is not None:
        if revises:
            return "unit:project_revises", ""
        if not _valid_project_files(project_files, ledger):
            return "unit:invalid_project_files", ""
    revision = bool(revises and previous[:2] == [subject, f"contract {revises}"])
    if project_files is not None:
        files = [[str(unit / name), name] for name in project_files]
    else:
        files = placed_files(unit, source, pinned)
        if labels is not None and (unit / f"tests/test_{PurePosixPath(module).stem}_asked.py").is_file():
            asked = f"tests/test_{PurePosixPath(module).stem}_asked.py"
            files.append([str(unit / asked), asked])
    owned = set()
    if revision:
        manifests = [line.removeprefix("files ") for line in previous if line.startswith("files ")]
        if manifests:
            try:
                manifest = json.loads(manifests[-1])
            except ValueError:
                return "target:invalid_manifest", ""
            if not isinstance(manifest, list) or not all(isinstance(name, str) for name in manifest):
                return "target:invalid_manifest", ""
            owned = set(manifest)
        else:
            owned = set(git("show", "--format=", "--name-only", revision_base).stdout.splitlines())
    current = {to for _, to in files}
    stale = sorted(name for name in owned - current if name.startswith("tests/") and name.endswith(".py") and (target / name).is_file())
    carry_ledger = labels is not None and (bool(labels) or (target / ledger).exists())
    paths = [to for _, to in files] + stale + ([ledger] if carry_ledger else [])
    if len(set(paths)) != len(paths):
        return "unit:duplicate_path", ""
    for origin, to in files:
        relative = PurePosixPath(to)
        if relative.is_absolute() or ".." in relative.parts or (not Path(origin).resolve().is_relative_to(unit.resolve())):
            return f"unit:invalid_path:{to}", ""
        if not Path(origin).is_file():
            return f"unit:missing:{origin}", ""
    for to in paths:
        where = target / to
        relative = PurePosixPath(to)
        through_link = where.is_symlink() or any((target / parent).is_symlink() for parent in relative.parents if parent != PurePosixPath("."))
        if relative.is_absolute() or ".." in relative.parts or not where.resolve().is_relative_to(target.resolve()) or through_link:
            return f"target:path:{to}", ""
        if where.exists() and to != ledger and (to not in owned or git("diff", "--quiet", revision_base, "--", to).returncode):
            return f"target:exists:{to}", ""

    created = [to for to in paths if not (target / to).exists()]
    dirs = {str(parent) for to in created for parent in PurePosixPath(to).parents if str(parent) != "." and not (target / parent).exists()}
    deepest_first = sorted(dirs, key=lambda name: (name.count("/"), name), reverse=True)

    def undo(code, detail=""):
        result = undo_placement(str(target), paths, created, deepest_first, sh)
        return (code if result == "undone" else result), {"undo": result, "detail": detail}

    try:
        if audit_basis is not None and (set(audit_basis) != current or _file_digests(unit, audit_basis) != audit_basis):
            return "unit:audit_basis_changed", ""
        for origin, to in files:
            where = target / to
            where.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origin, where)
        if audit_basis is not None and _file_digests(target, audit_basis) != audit_basis:
            return undo("target:audit_basis_changed")
        for to in stale:
            (target / to).unlink()
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        # The gate runs pytest over model-written code, so it runs in the sandbox, writing only in the target and the
        # temporary directory: a gate that needs more fails closed (UROBOROS_SANDBOX=0 is the recorded opt-out).
        gate = sh(detective.sandboxed(_gate(target), target), cwd=str(target), env=env, capture_output=True, text=True, check=False)
        (unit / "admission_gate.log").write_text(f"{gate.stdout}\n--- stderr ---\n{gate.stderr}")
        if gate.returncode:
            return undo(f"gate:{gate.returncode}")
        if audit_basis is not None:
            entered = isolated_git("read-tree", parent)
            if entered.returncode:
                return undo("target:audit_index", entered.stderr)
            status, evidence = _placement_audit(
                target, module, labels, pinned, [*sorted(current), *stale], audit_basis, isolated_git,
            )
            if destination_audit is not None:
                destination_audit.update(evidence)
            if status != "checked":
                return undo(status)
        if carry_ledger:
            code = detective.place_certificates(target, module, labels, detective.engine())
            if code != "placed":
                return undo(code)
        if audit_basis is not None and _file_digests(target, audit_basis) != audit_basis:
            return undo("target:audit_basis_changed")
        if labels is not None:
            message = f"{message}\nfiles {json.dumps(sorted(current))}"
        if isolated_git is not None:
            return _commit_audited(git, isolated_git, parent, message, paths, ledger, carry_ledger, undo)
        staged = git("add", "-A", "--", *paths)
        if staged.returncode:
            return undo(f"stage:{staged.returncode}", staged.stderr)
        done = git("commit", "-q", "--allow-empty", "-m", message, "--", *paths)
        if done.returncode:
            return undo(f"commit:{done.returncode}", done.stderr)
    except KeyboardInterrupt:
        return undo("interrupted")
    except OSError as exc:
        return undo("placement_io", str(exc))
    return "placed", git("rev-parse", "HEAD").stdout.strip()


# ── Undoing a placement ──────────────────────────────────────────────────────────────────────────────────────────
#
# Committed on main only if the gate passes (separation [8]): when a placement fails at the gate or at the commit, the
# target is put back exactly as it was. Not pure: it runs ``git`` and touches the file system, only within what
# placement wrote.


def _git(run, target, *args):
    """Run `git -C <target> <args>` through run; the result, or None when git could not even be started."""
    try:
        return run(["git", "-C", target, *args], capture_output=True, text=True, check=False)
    except OSError:
        return None


def _git_succeeds(run, target, *args):
    """True only when git ran and its return code is 0."""
    done = _git(run, target, *args)
    return done is not None and done.returncode == 0


def _is_clean(run, target):
    """True only when `git status --porcelain` ran, returned 0 and printed nothing."""
    done = _git(run, target, "status", "--porcelain")
    return done is not None and done.returncode == 0 and done.stdout == ""


def _remove_created_files(target, created_files):
    """Delete each created file that exists; False at the first OSError."""
    for relative in created_files:
        try:
            (Path(target) / relative).unlink(missing_ok=True)
        except OSError:
            return False
    return True


def _remove_empty_folders(target, created_dirs):
    """Remove each created folder that exists and is empty, leaving any other; False at the first OSError."""
    for relative in created_dirs:
        folder = Path(target) / relative
        try:
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
        except OSError:
            return False
    return True


def undo_placement(target, placed, created_files, created_dirs, run=subprocess.run):
    """Put a target repository back as it was before a placement.

    The baseline is the target's HEAD: placement only ever starts on a clean main, so HEAD is what it was.
    target: the repository's path, a str.
    placed: every path placement wrote, relative to target.
    created_files: those placed paths that did not exist before.
    created_dirs: the folders placement created, relative to target, deepest first.
    run: called as run(argv, capture_output=True, text=True, check=False), like subprocess.run.

    The steps, in order. Each one stops the undo at its own code if it fails:
      1. "reset":    git -C <target> reset -q HEAD -- <every placed path>, putting the index back to HEAD for them;
      2. "checkout": git -C <target> checkout -- <the placed paths that are not in created_files>, skipped when there
                     are none;
      3. "remove":   delete each created file that exists;
      4. "rmdir":    remove each created folder that is empty; a folder that is not empty is left;
      5. "status":   git -C <target> status --porcelain must print nothing.
    A git step fails when its return code is not 0. Steps 3 and 4 fail on an OSError.
    Returns "undone", or "undo_failed:<step>". For step 5 the code is "undo_failed:dirty".
    Nothing outside placed, created_files and created_dirs is ever touched.
    """
    # With nothing placed there is no pathspec to give, and `git reset -q HEAD --` on its own would put the whole
    # index back to HEAD, which is outside what placement wrote. So step 1 is skipped, as step 2 is.
    if placed and not _git_succeeds(run, target, "reset", "-q", "HEAD", "--", *placed):
        return "undo_failed:reset"
    existed_before = [path for path in placed if path not in created_files]
    if existed_before and not _git_succeeds(run, target, "checkout", "--", *existed_before):
        return "undo_failed:checkout"
    if not _remove_created_files(target, created_files):
        return "undo_failed:remove"
    if not _remove_empty_folders(target, created_dirs):
        return "undo_failed:rmdir"
    # Step 5 has the one code "dirty": git status failing and git status printing something both leave the undo
    # unproven.
    if not _is_clean(run, target):
        return "undo_failed:dirty"
    return "undone"


def attestations(source: dict) -> dict:
    """Who wrote and who confirmed each admitted function's premises, in the order Detective targets them (pure):
    ``{qualname: {"authored": <identity>, "confirmer": <identity>, "by": str}}``, read from a contract whose premises
    are all ``known`` (``premises.state``), so each identity is recorded and the confirmer is independent of the
    author."""
    out = {}
    for qualname, _key in contract.detective_targets(source):
        held = contract._find(source, qualname)[0].get("premises") or {}
        confirmation = held.get("confirmation") or {}
        out[qualname] = {"authored": held.get("authored"), "confirmer": confirmation.get("confirmer"), "by": confirmation.get("by")}
    return out


def judged_line(attested: dict) -> str:
    """The commit message's judged line (pure): ``judged by premises confirmed by <kind>:<call>``, each distinct
    confirmer once, in the call order. A confirmer that is the author's own model in another call, which the rule
    allows, says so."""
    names: list = []
    for entry in attested.values():
        confirmer, authored = entry.get("confirmer") or {}, entry.get("authored") or {}
        name = premises.named(confirmer)
        if confirmer.get("kind") == "model" and confirmer.get("model") == authored.get("model"):
            name += " (the author's model, in another call)"
        if name not in names:
            names.append(name)
    return "judged by premises confirmed by " + ", ".join(names) if names else "judged by premises"


def _file_digests(workspace, names):
    return {name: hashlib.sha256((workspace / name).read_bytes()).hexdigest() for name in names}


def _audit_current(unit, module, labels, pinned, eng):
    """Check the current native audit receipt while its delivered inputs stay fixed."""
    asked = Path("tests", f"test_{PurePosixPath(module).stem}_asked.py")
    names = [module, f"tests/test_{PurePosixPath(module).stem}.py", *dict.fromkeys(pinned)]
    if (unit / asked).is_file():
        names.append(str(asked))

    try:
        before = _file_digests(unit, names)
        runs = {}
        for key in labels:
            result = detective.run(["audit", key, "--check", "--two-sign", "--project-root", str(unit.resolve())], unit, eng)
            if _file_digests(unit, names) != before:
                return "current_audit:basis_changed", {"basis": before, "runs": runs, "unbound": result}
            payload = result.get("payload")
            gate = payload.get("gate") if isinstance(payload, dict) else None
            if (not isinstance(gate, dict) or payload.get("function") != key
                    or type(result.get("exit")) is not int or payload.get("exit_code") != result["exit"]
                    or gate.get("exit") != result["exit"] or gate.get("strict") is not False
                    or type(gate.get("causes")) is not list or gate["causes"] != payload.get("exit_causes")):
                return f"current_audit:unavailable:{key}", {"basis": before, "runs": runs, "refusal": result}
            runs[key] = {"sandbox": result["sandbox"], "gate": gate, "decision": payload.get("decision")}
            if result["exit"] == 2:
                return f"current_audit:setup:{key}", {"basis": before, "runs": runs}
            if result["exit"] == 1 and gate.get("spec_gap") is True:
                return f"current_audit:gap:{key}", {"basis": before, "runs": runs}
            if result["exit"] or gate.get("spec_gap") is not False or gate.get("measurement_incomplete") is not False:
                return f"current_audit:unavailable:{key}", {"basis": before, "runs": runs}
        return "checked", {"basis": before, "runs": runs}
    except OSError as exc:
        return "current_audit:unavailable", {"detail": str(exc)}


def admit(unit: Path, target: Path | None = None, model_key: str | None = None, run: Callable | None = None) -> dict:
    """Check or place a unit using the contract, Detective's terminal routes, its recorded labels, the integrity of its
    pins and the junction over what they pin. The writer is the model the unit's own play names, else ``model_key``,
    else the line's model; the judge is the premises (``junction.JUDGE``): no model reads the pins. Outcomes besides
    placement's: ``checked`` · ``<premises state>:<key>`` (``premises:missing``, ``premises:unconfirmed``,
    ``premises:unattested``, ``premises:not_independent`` or ``premises:uncompilable:<why>``: a function whose premises
    are not confirmed independently of their author is never admitted, by the owner's strict decision) · ``held_back`` (a junction left a hand-back, listed in ``held_back``, or the contract
    still holds a derived intent test a model judge proposed that the teacher has not confirmed, listed in
    ``unconfirmed``; one computed from confirmed premises needs no confirmation) · ``intent_check:<check>:<key>`` (the
    junction's check left no verdicts: the unit is refused, never admitted). ``admission.json`` records the judge, the
    writer, ``self_judged`` (always false), the ``sandbox`` state, and who wrote and who confirmed each function's
    premises (``premises``, ``attestations``); the commit message says ``judged by premises confirmed by
    <kind>:<call>`` (``judged_line``), and ``sandbox: <state>`` when the state is not ``sandboxed``. The target's gate runs in the sandbox."""
    record: dict = {"unit": str(unit), "outcome": ""}

    def finish(outcome: str) -> dict:
        record["outcome"] = outcome
        if unit.is_dir():
            (unit / "admission.json").write_text(json.dumps(record, indent=1, ensure_ascii=False, default=str))
        return record

    try:
        played = json.loads((unit / "play.json").read_text())
        source = json.loads((unit / "contract.json").read_text())
    except (OSError, ValueError):
        return finish("unreadable")
    verdict = contract.contract_verdict(source)
    if verdict != "ok" or not isinstance(played, dict):
        return finish(f"invalid_contract:{verdict}" if verdict != "ok" else "unreadable")
    pending = contract.PUBLIC_AUTHORITY_PENDING
    if pending in source or pending in played:
        record[pending] = source.get(pending, played.get(pending))
        record["contract_digest"] = contract.contract_digest(source)
        return finish(pending)
    record["grant"] = played.get("grant")
    driven = played.get("detective")
    driven = driven if isinstance(driven, dict) else {}
    verdict = decisions.admission_bar(played.get("outcome"), driven.get("setup"), driven.get("functions"), contract.call_order(source))
    record["bar"] = verdict
    if verdict != "pass":
        return finish(f"unclean:{verdict}")
    record["survivors"] = survivors(played)
    module = PurePosixPath(source["path"])
    for path, rendered in ((module, contract.render_module(source)), (PurePosixPath("tests", f"test_{module.stem}.py"), contract.render_tests(source))):
        try:
            actual = (unit / path).read_text()
        except OSError:
            return finish(f"unit:missing:{path}")
        if rendered != ("ok", actual):
            return finish(f"unit:changed:{path}")
    from . import line

    public = line.public_checks_from_contract(source)
    if public:
        record["public_observation"] = line._public_check_run(unit, source, contract.contract_digest(source), played, public)
        if not line.public_checks_complete(record["public_observation"]):
            return finish("semantic_public:observation_incomplete")
    certs = detective._json_file(unit / "tests/detective/certificates.json")
    labels, finals, pin_paths = {}, [], {}
    archived = None
    for qualname, key in contract.detective_targets(source):
        cert = certs.get(key)
        if not isinstance(cert, dict) or cert.get("standing") != "complete" or not cert.get("function_digest"):
            return finish(f"label_missing:{key}")
        function = driven["functions"][qualname]
        runs = function.get("runs") or []
        decision = (runs[-1].get("decision") or {}) if runs else {}
        final = decision.get("final")
        if not isinstance(final, str) or not final.startswith(f"FINAL {key}:"):
            return finish(f"final_missing:{key}")
        labels[key] = cert
        finals.append(f"{key}: {final}")
        run_record = runs[-1]
        if "written_path" not in run_record:
            if archived is None:
                archived = detective.archived_converge(unit)
            run_record = archived.get(key, run_record)
        if run_record.get("function_digest") and run_record["function_digest"] != cert["function_digest"]:
            return finish(f"label_stale:{key}")
        written = contract._pin_write(function)
        if written is not None and written.get("function_digest") and written["function_digest"] != cert["function_digest"]:
            return finish(f"label_stale:{key}")
        path = (written or run_record).get("written_path") or pinned_file(played, qualname)
        pin_paths[key] = path or None
        if not path and "written_path" not in run_record:
            return finish(f"pin_evidence_missing:{key}")
    # A certificate is admitted with the tests that earned it. Detective stamps each file it writes with a content
    # digest; one edited since, or never stamped, is no longer Detective's measurement, so it is refused by name.
    eng = detective.engine() if labels else None
    pinned, owners = [], []
    if pin_paths:
        identities = detective.pin_identities(unit, pin_paths, eng)
        if identities is None:
            return finish("unit:pin_unverified:unavailable")
        for key, identity in identities.items():
            if identity is None:
                if pin_paths[key]:
                    return finish(f"unit:missing_pin:{key}")
                continue
            if identity.get("invalid"):
                return finish(f"unit:invalid_pin:{key}")
            if (identity["owner"] or not pin_paths[key]) and identity["owner"] != key:
                return finish(f"unit:pin_foreign:{key}")
            if (identity["digest"] or not pin_paths[key]) and identity["digest"] != labels[key]["function_digest"]:
                return finish(f"unit:pin_stale:{key}")
            origin = (unit / identity["path"]).resolve()
            if not origin.is_relative_to(unit.resolve() / "tests/detective"):
                return finish(f"unit:invalid_pin:{key}")
            pinned.append(str(origin.relative_to(unit.resolve())))
            owners.append((key, str(origin)))
    if owners:
        integrity = detective.pins_integrity([path for _key, path in owners], eng)
        if isinstance(integrity, str):
            return finish(f"unit:pin_unverified:{integrity}")
        record["pins"] = {key: integrity[path] for key, path in owners}
        for key, path in owners:
            if integrity[path] != "intact":
                return finish(f"unit:pin_{integrity[path]}:{key}")
    # The junction is the gate (docs/ARCHITECTURE.md, The build, items 1 and 7; the founder, 2026-11-12: failing
    # closed). Detective pins what the code does, including the input that tells it from each surviving neighbour; the
    # exact deciders read each pinned record against the function's teacher-confirmed premises, so a unit whose
    # premises are not confirmed is refused before any record is read. Admission reruns that judgment on its current
    # premises. Any hand-back holds the unit back, and so does a derived intent test a model judge proposed
    # that the teacher has not confirmed. Measured 2026-11-12: an off-by-one past weak intent tests was certified
    # COMPLETE with Detective's own witness ``age_band(12) -> 'teen'`` among its pins, and the check named exactly that
    # record.
    for qualname, key in contract.detective_targets(source):
        ready = premises.state(source, qualname)
        if ready != "known":
            return finish(f"{ready}:{key}")
    record["premises"] = attestations(source)
    record["contract_digest"] = contract.contract_digest(source)
    if labels:
        digests = detective.definition_digests(unit, str(module), list(labels), eng)
        if digests is None:
            return finish("label_basis_unavailable")
        for key, label in labels.items():
            if digests[key] != label["function_digest"]:
                return finish(f"label_stale:{key}")
    writer = played.get("model") if isinstance(played.get("model"), str) and played.get("model") else (model_key or contract.LINE_MODEL)
    record.update({"judge": junction.JUDGE, "writer": writer, "self_judged": False, "sandbox": detective.sandbox_state()})
    pinned_at = dict(owners)
    checks, held, unconfirmed = {}, [], []
    for qualname, key in contract.detective_targets(source):
        node = contract._find(source, qualname)[0]
        unconfirmed += [{"function": qualname, **item} for item in node["intent_test"].get("derived") or [] if item.get("provenance") == "judge"]
        if key not in pinned_at:
            checks[key] = {"check": "nothing_to_check", "reused": False}
            continue
        pin = str(Path(pinned_at[key]).relative_to(unit.resolve()))
        found = junction.run(unit, source, qualname, pin, writer, eng=eng)
        checks[key] = {"check": found["check"], "judge": found["judge"], "reused": False, "judged": found["judged"]}
        if found["check"] not in junction.CHECKED:
            record["intent_check"] = {"functions": checks}
            return finish(f"intent_check:{found['check']}:{key}")
        held += found["handbacks"]
    record["intent_check"] = {"functions": checks}
    if held or unconfirmed:
        record["held_back"], record["unconfirmed"] = held, unconfirmed
        return finish("held_back")
    if labels:
        audit, record["current_audit"] = _audit_current(unit, str(module), labels, pinned, eng)
        if audit != "checked":
            return finish(audit)
    if target is None:
        return finish("checked")
    unsandboxed = [f"sandbox: {record['sandbox']}"] if record["sandbox"] != "sandboxed" else []
    message = "\n".join([f"admit {module}:", f"contract {record['contract_digest']}", *finals, "measured in the unit", judged_line(record["premises"]), *unsandboxed])
    destination_audit = {}
    code, detail = place(unit, source, pinned, target, message, run, labels=labels,
                         audit_basis=record.get("current_audit", {}).get("basis"),
                         destination_audit=destination_audit)
    if destination_audit:
        record["destination_audit"] = destination_audit
    record["placement"] = {"code": code, "detail": detail}
    return finish("admitted" if code == "placed" else code)


def replay(unit: Path, out: Path, model_key: str = contract.DEFAULT_MODEL, chat: Callable | None = None, runner: Callable | None = None) -> dict:
    """The receiver's ``machine_wrong`` (the founder, 2026-10-07, separation [8]): the unit played again once into
    ``out``, nothing on the machine changed, from its contract as it was written (every cell filled, so no write call
    is made and Detective runs again). A unit that is itself a replay is not played again: its record's outcome is
    ``second_machine_wrong``, for the founder."""
    try:
        played = json.loads((unit / "play.json").read_text())
    except (OSError, ValueError):
        played = None
    if isinstance(played, dict) and played.get("replay_of"):
        out.mkdir(parents=True, exist_ok=True)
        record = {"replay_of": str(unit), "outcome": "second_machine_wrong", "receivers": ["founder"]}
        (out / "play.json").write_text(json.dumps(record, indent=1))
        return record
    grant = played.get("grant") if isinstance(played, dict) else None
    grant = grant if isinstance(grant, dict) else {}
    record = contract.play(unit / "contract.json", out, model_key, chat=chat, runner=runner, contract_writer=grant.get("contract_writer"), admission=grant.get("admission"))
    record["replay_of"] = str(unit)
    (out / "play.json").write_text(json.dumps(record, indent=1, ensure_ascii=False, default=str))
    return record


def main(argv: list | None = None) -> int:
    """``admit UNIT [--target REPO]`` (the clean check, the survivors, the intent check, and placement when a target is
    given; ``UNIT/admission.json``) · ``replay UNIT --out DIR`` (``machine_wrong``: played again once). Exit codes: 0
    admitted, checked or replayed · 1 held back, unclean, or a second machine_wrong · 2 anything else."""
    parser = argparse.ArgumentParser(prog="uroboros-admission", description="Admit a played unit's code.")
    parser.add_argument("--model", default=None, choices=sorted(contract.MODELS), help=f"admit: the unit's writer when its play names none, as recorded; replay's player (default: {contract.DEFAULT_MODEL})")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("admit")
    one.add_argument("unit")
    one.add_argument("--target", default=None, help="the repository the module is placed into")
    again = commands.add_parser("replay")
    again.add_argument("unit")
    again.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    if args.command == "replay":
        result = replay(Path(args.unit), Path(args.out), args.model or contract.DEFAULT_MODEL)
        print(result["outcome"])
        return 1 if result["outcome"] == "second_machine_wrong" else result.get("exit_code", 2)
    result = admit(Path(args.unit), Path(args.target) if args.target else None, args.model)
    print(result["outcome"])
    if result["outcome"] in ("admitted", "checked"):
        return 0
    return 1 if result["outcome"] == "held_back" or result["outcome"].startswith("unclean:") else 2


if __name__ == "__main__":
    raise SystemExit(main())
