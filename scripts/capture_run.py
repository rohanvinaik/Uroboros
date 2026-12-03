"""Run the installed Uroboros CLI and save a portable corpus bundle.

The inputs directory is the complete public input tree. CLI arguments after --
are relative to its working copy. The recorder owns --out. A nonzero child exit
still yields a record and remains the exit status of this command.

Resuming a project is a paired act: --resume-from VERIFIED_BUNDLE and --resume-at
ORIGINAL_OUT, with --resume among the Uroboros arguments. The native checkpoint
binds its absolute output path, so the child receives that path unchanged and
writes into the live directory. Before launch the predecessor is verified and the
directory must match its recorded bytes exactly; afterwards the directory and its
invocation journal are copied into a new capture. The native controller alone
decides whether the restore is allowed, and a refusal is recorded like any run.
"""

import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory


def _save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def _utc():
    return datetime.now(UTC).isoformat()


def _package(name):
    spec = importlib.util.find_spec(name)
    if spec is None or spec.origin is None:
        return {"standing": "unavailable"}
    folder = Path(spec.origin).resolve().parent
    sources = sorted(folder.rglob("*.py"))
    digest = hashlib.sha256()
    for path in sources:
        digest.update(str(path.relative_to(folder)).encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    git = subprocess.run(
        ["git", "-C", str(folder), "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    )
    protocols = {}
    if name == "uroboros":
        from uroboros.harness import confirmation

        if getattr(confirmation, "ORDINARY_POLICY", None):
            protocols["ordinary_premise_review"] = confirmation.ORDINARY_POLICY
    return {
        "standing": "observed",
        "origin": str(folder),
        "python_source_sha256": digest.hexdigest(),
        "files": len(sources),
        "git_head": git.stdout.strip() if git.returncode == 0 else None,
        **protocols,
    }


def _basis(executable):
    cli = shutil.which("ollama")
    inventory = {"standing": "unavailable"}
    if cli:
        try:
            result = subprocess.run([cli, "list"], capture_output=True, text=True, timeout=5, check=False)
            if result.returncode == 0:
                inventory = {"standing": "observed", "command": [cli, "list"], "output": result.stdout}
        except (OSError, subprocess.TimeoutExpired):
            pass
    return {
        "python": sys.version,
        "interpreter": sys.executable,
        "platform": platform.platform(),
        "executable_sha256": hashlib.sha256(executable.read_bytes()).hexdigest(),
        "ollama_cli_inventory": inventory,
        "packages": {name: _package(name) for name in ("uroboros", "Detective", "Wesker")},
        "installed": sorted(
            (d.metadata["Name"], d.version) for d in importlib.metadata.distributions() if d.metadata["Name"]
        ),
    }


def _spelled(options, name, shortest):
    """True when an argument spells the flag, even by the shortest prefix argparse accepts."""
    for arg in options:
        flag = arg.split("=", 1)[0]
        if len(flag) >= shortest and flag.startswith("--") and name.startswith(flag):
            return True
    return False


def _resume_check(args, source, study_bytes, inputs, dest, raw):
    """Verify the predecessor and the live native tree before anything is written."""
    from record_run import _json
    from resume_native import (
        canonical,
        digest,
        predecessor,
        require_same,
        sidecar,
        state,
    )

    prior = args.resume_from.resolve(strict=True)
    native = canonical(args.resume_at, "--resume-at")
    if not native.is_dir() or native.is_symlink():
        raise ValueError(f"The native run directory is absent or not a directory: {native}")
    for held in (native, sidecar(native), prior):
        if any(held.is_relative_to(new) or new.is_relative_to(held) for new in (dest, raw, source)):
            raise ValueError(f"The new capture would overlap an existing location: {held}")
    if native.is_relative_to(prior) or prior.is_relative_to(native):
        raise ValueError("The native run directory must lie outside the predecessor bundle.")
    record = predecessor(prior, native)
    case = record["case"]
    for key, value in (("project_id", args.project_id), ("family_id", args.family_id), ("split", args.split)):
        if case[key] != value:
            raise ValueError(f"The predecessor's {key} is {case[key]!r}, not {value!r}.")
    if case["run_id"] == args.run_id:
        raise ValueError("Give the resumed capture its own run identifier.")
    held = {name: record["artifacts"][name]["sha256"] for name in case["inputs"]}
    supplied = {name: hashlib.sha256((source / Path(name).relative_to("inputs")).read_bytes()).hexdigest()
                for name in inputs}
    if held != supplied:
        raise ValueError("The public inputs differ from the predecessor's recorded bytes.")
    study_before = (prior / "raw" / "study.json").read_bytes() if "study.json" in record["artifacts"] else None
    if study_before != study_bytes:
        raise ValueError("The study conditions differ from the predecessor's.")
    require_same("The native run directory", state(prior / "raw" / "run"), state(native))
    journal = state(prior / "raw" / "run.invocations")
    require_same("The invocation journal", journal, state(sidecar(native)))
    invocation = _json(prior / "raw" / "invocation.json")
    return native, {
        "predecessor_record_sha256": hashlib.sha256((prior / "record.json").read_bytes()).hexdigest(),
        "predecessor_run_id": case["run_id"],
        "predecessor_status": invocation.get("status"),
        "predecessor_exit_code": invocation.get("exit_code"),
        "native_out": str(native),
        "native_tree_sha256": digest(state(native)),
        "journal_sha256": None if journal is None else digest(journal),
    }


def _snapshot(native, raw):
    """Copy the live directory and journal after the child; report what could not be copied."""
    from record_run import _tree
    from resume_native import sidecar

    try:
        _tree(native, raw / "run")
        journal = sidecar(native)
        if os.path.lexists(journal):
            _tree(journal, raw / "run.invocations")
    except (OSError, ValueError) as exc:
        return {"status": "failed", "detail": str(exc)}
    return {"status": "copied", "journal": (raw / "run.invocations").is_dir()}


def capture(args, options):
    from record_run import pack
    from study_conditions import validate

    source = args.inputs.resolve(strict=True)
    dest = args.out.resolve()
    if not all(name.strip() for name in (args.run_id, args.project_id, args.family_id)):
        raise ValueError("Supply nonempty run, project and family identifiers.")
    if not source.is_dir() or dest.exists() or dest.is_relative_to(source):
        raise ValueError("Use a public input directory and a fresh output outside that directory.")
    study_bytes = None
    if args.study is not None:
        study = args.study.resolve(strict=True)
        if study.is_relative_to(source):
            raise ValueError("Keep study conditions outside the generation inputs.")
        from record_run import _decode
        study_bytes = study.read_bytes()
        validate(_decode(study_bytes, study))
    paths = sorted(source.rglob("*"))
    if any(p.is_symlink() or not (p.is_dir() or p.is_file()) for p in paths):
        raise ValueError("The public inputs must contain ordinary files and directories.")
    inputs = [(Path("inputs") / p.relative_to(source)).as_posix() for p in paths if p.is_file()]
    if not inputs:
        raise ValueError("At least one public input file is required.")
    command_args = options
    if options[:1] == ["--model"]:
        command_args = options[2:]
    elif options and options[0].startswith("--model="):
        command_args = options[1:]
    if not command_args or command_args[0] not in ("build", "line", "project", "play"):
        raise ValueError("Supply build, line, project or play after the optional --model.")
    if _spelled(options, "--out", 4):
        raise ValueError("The recorder supplies --out.")
    resuming = args.resume_from is not None
    if resuming != _spelled(options, "--resume", 5) or (resuming and command_args[0] != "project"):
        raise ValueError("Resume needs the project command with --resume and both --resume-from and --resume-at.")
    executable = Path(sys.executable).with_name("uroboros")
    if not executable.is_file():
        raise ValueError("Run with the Uroboros environment, for example uv run python.")
    raw = dest.with_name(dest.name + ".capture")
    if os.path.lexists(raw):
        raise ValueError(f"The raw capture location already exists: {raw}")
    native, resume = (None, None)
    if resuming:
        native, resume = _resume_check(args, source, study_bytes, inputs, dest, raw)
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Keep the raw evidence next to the requested bundle even after interruption
    # or a pack failure. The operator can recover it with the offline packer.
    raw.mkdir()
    case = {
        "run_id": args.run_id,
        "project_id": args.project_id,
        "family_id": args.family_id,
        "split": args.split,
        "mode": "live",
        "entrypoint": command_args[0],
        "inputs": inputs,
        "execution_roots": ["run"],
        "provenance": "invocation.json",
    }
    if study_bytes is not None:
        (raw / "study.json").write_bytes(study_bytes)
    _save(raw / "case.json", case)
    shutil.copytree(source, raw / "inputs")
    stdout, stderr = "stdout.log", "stderr.log"
    with TemporaryDirectory(prefix="uroboros-inputs-") as temporary:
        work = Path(temporary) / "inputs"
        shutil.copytree(raw / "inputs", work)
        command = [str(executable), *options, "--out", str(native or raw / "run")]
        provenance = {
            "format": "uroboros-run-provenance-v1",
            "study_conditions": "study.json" if study_bytes is not None else None,
            "argv": command,
            "cwd": str(work),
            "start_utc": _utc(),
            "end_utc": None,
            "exit_code": None,
            "status": "started",
            "basis_before": _basis(executable),
            "basis_after": None,
            "visibility": {"public_inputs": inputs, "independent_evaluation": "not_supplied_by_recorder"},
            "stdout": stdout,
            "stderr": stderr,
        }
        if resume is not None:
            provenance["resume"] = resume
        _save(raw / "invocation.json", provenance)
        with (raw / stdout).open("wb") as out, (raw / stderr).open("wb") as err:
            try:
                child = subprocess.Popen(command, cwd=work, stdout=out, stderr=err)
            except OSError as exc:
                provenance.update(status="launch_failed", detail=str(exc))
            else:
                try:
                    code = child.wait()
                except KeyboardInterrupt:
                    child.send_signal(signal.SIGINT)
                    code = child.wait()
                    provenance["status"] = "interrupted"
                else:
                    provenance["status"] = "exited"
                provenance["exit_code"] = code
        provenance.update(end_utc=_utc(), basis_after=_basis(executable))
        if native is not None:
            provenance["resume"]["snapshot"] = _snapshot(native, raw)
        _save(raw / "invocation.json", provenance)
    code = provenance["exit_code"]
    if native is not None and provenance["resume"]["snapshot"]["status"] != "copied":
        print(f"capture_run: could not copy the native run; raw evidence kept at {raw}: "
              f"{provenance['resume']['snapshot']['detail']}", file=sys.stderr)
        return os.EX_IOERR
    try:
        pack(raw, raw / "case.json", dest)
    except (OSError, ValueError) as exc:
        print(f"capture_run: could not pack; raw evidence kept at {raw}: {exc}", file=sys.stderr)
        return os.EX_SOFTWARE
    print(dest / "record.json", flush=True)
    return os.EX_OSERR if code is None else (128 - code if code < 0 else code)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, help="predeclared study conditions, kept outside the writer inputs")
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--family-id", required=True)
    parser.add_argument("--split", choices=("development", "evaluation", "unassigned"), required=True)
    parser.add_argument("--resume-from", type=Path, help="verified bundle of the capture being resumed")
    parser.add_argument("--resume-at", type=Path, help="that capture's original --out, an existing directory")
    if argv in (["--help"], ["-h"]):
        parser.print_help()
        return 0
    if "--" not in argv:
        parser.error("Separate the Uroboros CLI arguments with --.")
    sep = argv.index("--")
    args = parser.parse_args(argv[:sep])
    if (args.resume_from is None) != (args.resume_at is None):
        parser.error("--resume-from and --resume-at are used together.")
    try:
        return capture(args, argv[sep + 1 :])
    except (OSError, ValueError) as exc:
        print(f"capture_run: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
