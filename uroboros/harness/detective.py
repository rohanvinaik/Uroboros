"""uroboros.harness.detective — Detective's body: invoke its CLI in a workspace and read back its own record.

Run one Detective command as an argv with no shell. Resolve Detective and Wesker in the
selected interpreter or use the explicitly configured local checkout roots. It then reads what Detective wrote:
its stdout (with ``--json``, one JSON object holding Detective's own decision record: ``payload``), the newest record of
``.detective/ledger.jsonl`` (the named outcome code) and ``tests/detective/certificates.json`` (the standing). Which
recorded code is the run's own is Detective's decision, ``ledger.outcome_disposition``, loaded from the same engine
and given the partition its docstring asks the caller for; the harness keeps no copy of the rule. It also reads the text
of Wesker's ``engine.py`` from the same path, for its categories (``wesker_categories``). It decides nothing else;
``decisions`` and ``daemon`` do.

Every subprocess here that can run model-written code (``run``, ``pins_integrity``, ``place_certificates``, and any
caller of ``sandboxed``) runs under an operating-system sandbox that denies the network and every file write outside its
own folder, the system temporary directory, ``/dev`` and Detective's telemetry file (``sandbox_profile``). The rule
that keeps model code out of dunders and imports (``decisions.FORBIDDEN_NAMES``) is a guard against direct reach; a
module the contract author imported (``os``) reaches past it, and this is what stops the write. Where there is no
sandbox the run goes ahead unsandboxed and says so: ``sandbox_state`` names why, and ``run`` records it.
"""

from __future__ import annotations

import functools
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import ModuleType

from . import decisions

# ── Containment: the operating-system sandbox around every subprocess that runs model-written code ───────────────────
#
# What a contained run may write was measured, not assumed (2026-11-12): the billing line, run under a profile that
# allowed writes to its own folder and /dev alone, certified both functions, and the kernel's denials (``log show
# --predicate 'sender == "Sandbox"'``) named everything else it wrote. Two things:
#   - the system temporary directory, which Python's ``tempfile`` and pytest's ``tmp_path`` use (denied, ``tempfile``
#     fell back to the working directory, which is why it was not fatal);
#   - Detective's per-machine telemetry, ``~/.detective/telemetry.json``, written through ``telemetry.json.tmp-<pid>``
#     and renamed (``cli._update_per_mutant_ms``, best effort: denied, it is skipped).
# Wesker wrote only inside the run (``.wesker/``), and neither engine uses the network, a socket or ``multiprocessing``.
# Bytecode for the engines' own checkouts is deliberately not writable: a ``.pyc`` model code could plant in
# ``Detective/__pycache__`` would run in the harness, outside any sandbox (``_detective_module`` loads Detective's
# modules from that checkout). A denied ``.pyc`` write is silent in Python and only costs a compile.
#
# What it does not contain: reads (model code can read what the user can, but has no network to send it on), other
# processes it asks to act for it over IPC (``(allow default)`` leaves Mach services open), and the system temporary
# directory as a whole, which another run living there shares.

SANDBOX_EXEC = "/usr/bin/sandbox-exec"
SANDBOX_SETTING = "UROBOROS_SANDBOX"  # "0" opts out, explicitly and on the record; any other value keeps the sandbox
# The probe: a profile with a deny rule in it, applied to a program that does nothing, so a parent that will not let a
# sandbox be applied (a sandbox already around the harness) is found before Detective runs rather than read as its exit.
_PROBE = '(version 1)(allow default)(deny file-write*)(allow file-write* (subpath "/dev"))'


def sandbox_disposition(platform: str, setting: str, present: bool, applies: bool) -> str:
    """Whether a run that may execute model-written code is contained, from the four facts that decide it. Codes:
    ``sandboxed`` (macOS, ``sandbox-exec`` present and applied by the probe) · ``opted_out`` (``UROBOROS_SANDBOX=0``:
    the person chose an unsandboxed run, and it says so first) · ``unavailable:platform`` (not macOS: no sandbox is
    built for it) · ``unavailable:no_sandbox_exec`` (macOS without ``/usr/bin/sandbox-exec``) · ``unavailable:refused``
    (present, but the probe could not apply a sandbox, as under a sandbox already around the harness). Every code but
    ``sandboxed`` means the run goes ahead unsandboxed, with that code on its record."""
    if setting == "0":
        return "opted_out"
    if platform != "darwin":
        return "unavailable:platform"
    if not present:
        return "unavailable:no_sandbox_exec"
    if not applies:
        return "unavailable:refused"
    return "sandboxed"


def _sbpl(path: str) -> str:
    """``path`` as an SBPL string literal: a quote or a backslash in it is escaped, so no path can close the string and
    write a rule of its own."""
    return '"' + path.replace("\\", "\\\\").replace('"', '\\"') + '"'


def sandbox_profile(workspace: str, temps: list, home: str) -> str:
    """The ``sandbox-exec`` profile (SBPL) for one run, pure over resolved paths. Everything is allowed except the
    network (``(deny network*)``: sockets of every family, a local Unix socket and a localhost bind among them) and a
    file write anywhere but:

    - ``workspace`` and everything beneath it (the run folder; ``""`` for a run that writes nothing of its own);
    - each of ``temps`` and everything beneath it (the system temporary directory, and ``/tmp``);
    - ``/dev`` (``/dev/null``, the terminal);
    - Detective's telemetry under ``home``: the folder ``.detective`` itself, ``telemetry.json``, and the staging files
      ``telemetry.json.tmp-<pid>`` its atomic write renames from. Nothing else of ``home``.

    Every path must already be resolved (``os.path.realpath``): the kernel matches the real path of what is written,
    after symlinks and ``..``, so ``/var/...`` spelled for ``/private/var/...`` would match nothing. In SBPL a later rule
    wins, so the closing allow carves these out of the deny above it. Each path is written as an escaped literal
    (``_sbpl``)."""
    telemetry = home.rstrip("/") + "/.detective"
    rules = [f"(subpath {_sbpl(root)})" for root in dict.fromkeys([workspace, *temps, "/dev"]) if root]
    rules += [f"(literal {_sbpl(telemetry)})", f"(literal {_sbpl(telemetry + '/telemetry.json')})"]
    rules += [f"(prefix {_sbpl(telemetry + '/telemetry.json.tmp-')})"]
    allowed = "\n  ".join(rules)
    return f"(version 1)\n(allow default)\n(deny network*)\n(deny file-write*)\n(allow file-write*\n  {allowed})\n"


@functools.lru_cache(maxsize=1)
def _sandbox_applies() -> bool:
    """Whether this machine applies a sandbox to a child of this process: the probe profile around ``/usr/bin/true``.
    Asked once per process."""
    try:
        return subprocess.run([SANDBOX_EXEC, "-p", _PROBE, "/usr/bin/true"], capture_output=True, check=False, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def sandbox_state() -> str:
    """This process's ``sandbox_disposition``, read now: the platform, ``UROBOROS_SANDBOX``, whether
    ``/usr/bin/sandbox-exec`` is there, and (only when it would be used) the probe."""
    setting = os.environ.get(SANDBOX_SETTING, "")
    present = sys.platform == "darwin" and os.access(SANDBOX_EXEC, os.X_OK)
    applies = present and setting != "0" and _sandbox_applies()
    return sandbox_disposition(sys.platform, setting, present, applies)


def _contained(argv: list, workspace: Path | None) -> tuple[list, str]:
    """``argv`` as it is run, and the ``sandbox_state`` it ran under: inside ``sandbox-exec`` with the profile for
    ``workspace`` (``None``: no folder of its own to write) when sandboxed, else ``argv`` as it was."""
    state = sandbox_state()
    if state != "sandboxed":
        return list(argv), state
    temps = [os.path.realpath(tempfile.gettempdir()), os.path.realpath("/tmp")]
    profile = sandbox_profile(os.path.realpath(workspace) if workspace is not None else "", temps, os.path.realpath(os.path.expanduser("~")))
    return [SANDBOX_EXEC, "-p", profile, *argv], state


def sandboxed(argv: list, workspace: Path) -> list:
    """The command to run in place of ``argv`` so that it, and every process it starts, writes nowhere outside
    ``workspace``, the system temporary directory, ``/dev`` and Detective's telemetry, and reaches no network
    (``sandbox_profile``). ``argv`` unchanged when there is no sandbox; record ``sandbox_state()`` beside the run, so an
    unsandboxed one says why."""
    return _contained(argv, workspace)[0]


_ENGINE_ROOTS = """
import importlib.util
import os
from pathlib import Path

roots = []
for name in ("Detective", "Wesker"):
    spec = importlib.util.find_spec(name)
    if spec is None or not spec.origin:
        raise SystemExit(1)
    root = str(Path(spec.origin).resolve().parent.parent)
    if root not in roots:
        roots.append(root)
print(os.pathsep.join(roots))
"""


def engine() -> dict:
    """Resolve the installed engines or the explicitly configured local checkouts."""
    python = os.environ.get("UROBOROS_DETECTIVE_PYTHON") or sys.executable
    path = os.environ.get("UROBOROS_DETECTIVE_PATH", "")
    if not path:
        try:
            probe = subprocess.run(
                [python, "-c", _ENGINE_ROOTS],
                cwd=Path(__file__).resolve().parent,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if probe.returncode == 0:
                path = probe.stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            pass
    return {"pythonpath": path, "python": python, "state": "ok" if path else "detective_unset"}


def _last_json_line(path: Path) -> dict:
    try:
        lines = [ln for ln in path.read_text().splitlines() if ln.strip()]
        return json.loads(lines[-1]) if lines else {}
    except (OSError, ValueError):
        return {}


def _json_file(path: Path) -> dict:
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _detective_module(eng: dict, name: str) -> ModuleType | None:
    """Detective's own module ``name`` (``ledger``, ``atomic_store``: each imports only the standard library), loaded
    from the package ``eng`` resolved, or ``None`` when there is none to load."""
    for entry in str(eng.get("pythonpath") or "").split(os.pathsep):
        path = Path(entry) / "Detective" / f"{name}.py"
        if not path.is_file():
            continue
        spec = importlib.util.spec_from_file_location(f"_uroboros_detective_{name}", path)
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
        except Exception:  # noqa: BLE001 — a checkout that will not load leaves the decision unmade, named below
            return None
        return module
    return None


def wesker_categories(eng: dict) -> dict | str:
    """Wesker's mutation categories, each with the syntax nodes its mutator visits, read from the package ``eng``
    resolved (when called, never at import): the text of the first ``<entry>/Wesker/engine.py`` on its path, given to
    ``decisions.wesker_categories``, which executes nothing of Wesker's. The categories, or one code: that decision's
    own (``syntax_error`` · ``no_categories`` · ``no_mutator:<MEMBER>``) · ``unreadable`` (the file could not be read) ·
    ``wesker_unset`` (no entry of the path holds the file)."""
    for entry in str(eng.get("pythonpath") or "").split(os.pathsep):
        path = Path(entry) / "Wesker" / "engine.py"
        if not path.is_file():
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except OSError:
            return "unreadable"
        return decisions.wesker_categories(source)
    return "wesker_unset"


def outcome(entry: dict, verb: str, eng: dict) -> dict:
    """Which code, if any, the run's ledger entry holds as the invoked verb's own: Detective's
    ``outcome_disposition`` over the partition its docstring names (the codes this verb recorded, and the count any
    other verb recorded), and the code when it is authoritative. ``{"disposition": "unrecorded"}`` when Detective
    wrote no entry, ``"undecided"`` when its decision could not be loaded."""
    if not entry:
        return {"disposition": "unrecorded", "code": ""}
    observations = [o for o in entry.get("outcome") or [] if isinstance(o, list) and len(o) >= 2]
    mine = [o for o in observations if o[1] == verb]
    codes = {str(o[2]) for o in mine if len(o) >= 3}
    ledger = _detective_module(eng, "ledger")
    if ledger is None:
        return {"disposition": "undecided", "code": ""}
    disposition = ledger.outcome_disposition(len(mine), len(observations) - len(mine), len(codes) <= 1)
    return {"disposition": disposition, "code": next(iter(codes)) if disposition == "authoritative" else ""}


def samples(workspace: Path, eng: dict) -> dict:
    """Detective's store of the inputs supplied (``.detective/inputs.json``, written by ``samples.remember``), read
    without touching it. Detective's own reader sets a corrupt file aside, so the harness gathers the four facts itself
    and Detective's ``atomic_store.store_read_disposition`` names what they add up to: ``absent`` · ``unreadable`` ·
    ``corrupt`` · ``readable``, or ``undecided`` when that decision cannot be loaded. ``store`` is the file's object
    when it is readable, else ``{}``."""
    path = workspace / ".detective" / "inputs.json"
    exists, read_ok, parsed, store = path.exists(), False, False, None
    if exists:
        try:
            text = path.read_text(encoding="utf-8")
            read_ok = True
        except OSError:
            text = ""
        try:
            store = json.loads(text) if read_ok else None
            parsed = read_ok
        except ValueError:
            store = None
    atomic_store = _detective_module(eng, "atomic_store")
    if atomic_store is None:
        return {"read": "undecided", "store": {}}
    read = atomic_store.store_read_disposition(exists, read_ok, parsed, isinstance(store, dict))
    return {"read": read, "store": store if read == "readable" and isinstance(store, dict) else {}}


def _payload(stdout: str) -> dict | None:
    """``--json`` stdout as the one object Detective prints, or ``None`` when it is not exactly one JSON object."""
    try:
        parsed = json.loads(stdout)
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict) else None


def run(argv: list, workspace: Path, eng: dict, timeout_s: int = 900) -> dict:
    """One Detective invocation and what Detective recorded about it. ``exit`` 124 marks the wall. Every ``regime``,
    ``audit``, ``converge``, ``doctor`` and ``flag`` is run with ``--json`` (``decisions.json_argv``); ``argv`` is what
    ran, and ``payload`` its stdout read as the one JSON object it prints, ``None`` when it is not one. Detective writes
    its progress to stderr in both modes, so ``--json`` stdout is the payload alone. It runs contained to ``workspace``
    (``sandboxed``), and ``sandbox`` is the ``sandbox_state`` it ran under: ``sandboxed``, or the code naming why not."""
    sent = decisions.json_argv(argv)
    if isinstance(sent, str):
        # TRY004: the invalid-command contract includes empty lists, not only invalid types.
        raise ValueError(f"not a Detective command: {argv!r}")  # noqa: TRY004
    env = dict(os.environ)
    env["PYTHONPATH"] = eng["pythonpath"]
    before = _last_json_line(workspace / ".detective" / "ledger.jsonl")
    command, contained = _contained([eng["python"], "-m", "Detective", *sent], workspace)
    started = time.time()
    try:
        done = subprocess.run(command, cwd=workspace, env=env, capture_output=True, text=True, timeout=timeout_s, check=False)
        stdout, stderr, code = done.stdout, done.stderr, done.returncode
    except subprocess.TimeoutExpired:
        stdout, stderr, code = "", f"wall: no answer in {timeout_s}s", 124
    after = _last_json_line(workspace / ".detective" / "ledger.jsonl")
    entry = after if after != before else {}
    return {
        "argv": list(sent),
        "exit": code,
        "seconds": round(time.time() - started, 2),
        "stdout": stdout,
        "payload": _payload(stdout),
        "stderr": stderr,
        "ledger": entry,
        "outcome": outcome(entry, sent[0], eng),
        "certificates": _json_file(workspace / "tests" / "detective" / "certificates.json"),
        "samples": samples(workspace, eng),
        "sandbox": contained,
    }


def archived_converge(unit: Path) -> dict:
    """Recover the typed converge payloads from plays recorded before pin paths were stored in play.json."""
    records = {}
    for file in sorted(unit.glob("step_*_converge.txt"), key=lambda path: int(path.name.split("_")[1]) if path.name.split("_")[1].isdigit() else -1):
        try:
            payload, _end = json.JSONDecoder().raw_decode(file.read_text().lstrip())
        except (OSError, ValueError):
            continue
        if isinstance(payload, dict) and isinstance(payload.get("function"), str) and "written_path" in payload:
            records[payload["function"]] = payload
    return records


def pins_integrity(paths: list, eng: dict) -> dict | str:
    """Whether each test file Detective wrote is still the one it wrote, by Detective's own reading of the content digest
    it stamps on the file (``certify._content_digest_status`` and ``content_edited``), run under the same package and
    interpreter as the CLI, and contained with no folder of its own to write: it only reads. Returns ``{path: "intact" |
    "edited" | "unstamped"}`` for every path given, or ``"unavailable"`` when Detective could not answer for each of
    them."""
    program = r"""
import json
import sys
from Detective.certify import _content_digest_status, content_edited

out = {}
for path in json.load(sys.stdin):
    has, matches = _content_digest_status(path)
    out[path] = "edited" if content_edited(has, matches) else ("intact" if has else "unstamped")
print(json.dumps(out))
"""
    env = {**os.environ, "PYTHONPATH": eng["pythonpath"], "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        command = _contained([eng["python"], "-c", program], None)[0]
        result = subprocess.run(command, input=json.dumps(paths), env=env, text=True, capture_output=True, check=False, timeout=60)
        read = json.loads(result.stdout) if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        read = None
    return read if isinstance(read, dict) and set(read) == set(paths) else "unavailable"


def pin_identities(workspace: Path, paths: dict, eng: dict) -> dict | None:
    """Read recorded suites or their canonical retained paths through Detective's owner grammar."""
    program = r"""
import json
import sys
from pathlib import Path
from Detective.certify import generated_function_digest, generated_owner, synth_filename

root = Path.cwd() / "tests/detective"
out = {}
for key, recorded in json.load(sys.stdin).items():
    path = Path(recorded) if recorded else Path("tests/detective", synth_filename(key))
    if not path.resolve().is_relative_to(root):
        out[key] = {"path": str(path), "invalid": True}
    elif path.is_file():
        out[key] = {"path": str(path), "owner": generated_owner(str(path)), "digest": generated_function_digest(str(path))}
    else:
        out[key] = None
print(json.dumps(out))
"""
    env = {**os.environ, "PYTHONPATH": eng["pythonpath"]}
    try:
        result = subprocess.run(sandboxed([eng["python"], "-B", "-c", program], workspace), cwd=workspace, env=env,
                                input=json.dumps(paths), text=True, capture_output=True, check=False, timeout=60)
        read = json.loads(result.stdout) if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        read = None
    return read if isinstance(read, dict) and set(read) == set(paths) else None


def definition_digests(workspace: Path, module: str, targets: list[str], eng: dict) -> dict[str, str] | None:
    """Read the current definition identities using Detective's converge resolver."""
    if eng.get("state") != "ok":
        return None
    program = r"""
import ast
import json
import sys
from pathlib import Path
from Detective.engine import _resolve
from Detective.pins import function_digest

module = Path(sys.argv[1])
tree = ast.parse(module.read_text(encoding="utf-8"), filename=str(module))
digests = {}
for target in json.load(sys.stdin):
    path, _, function = target.partition("::")
    name, node = _resolve(tree, function)
    if path == str(module) and name == function and node is not None:
        digests[target] = function_digest(node)
print(json.dumps(digests))
"""
    argv = [eng["python"], "-B", "-c", program, module]
    env = {**os.environ, "PYTHONPATH": eng["pythonpath"]}
    try:
        done = subprocess.run(sandboxed(argv, workspace), cwd=workspace, env=env, input=json.dumps(targets),
                              text=True, capture_output=True, check=False, timeout=60)
        read = json.loads(done.stdout) if done.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None
    return read if isinstance(read, dict) and set(read) == set(targets) else None


def place_certificates(target: Path, module: str, labels: dict, eng: dict) -> str:
    """Write the unit's certificates using the same Detective package and interpreter that produced them, contained to
    ``target`` (``sandboxed``). Preserve Detective's ``modulo`` and archived ``floor``, including the distinction
    between recorded empty and unrecorded. Malformed qualifications refuse before any certificate is written."""
    # The certificate store imports Detective's package, so load it under the same environment as the CLI.
    program = r"""
import json
import sys
from inspect import signature
from Detective import certificates
from Detective.atomic_store import write_json_store

target, module = sys.argv[1:]
labels = json.load(sys.stdin)
parameters = signature(certificates.record_certificate).parameters


def mutant_ids(value):
    return isinstance(value, list) and all(type(item) is str and item for item in value)


for key, label in labels.items():
    if "floor" in label and not mutant_ids(label["floor"]):
        print(f"label_unwritten:floor:{key}")
        sys.exit(1)
    if "modulo" in label:
        modulo = label["modulo"]
        if not isinstance(modulo, dict) or not all(name and mutant_ids(ids) for name, ids in modulo.items()):
            print(f"label_unwritten:modulo:{key}")
            sys.exit(1)
        if "modulo" not in parameters:
            print(f"label_unwritten:modulo_unsupported:{key}")
            sys.exit(1)
for key, label in labels.items():
    qualifications = {}
    if "modulo" in label:
        qualifications["modulo"] = label["modulo"]
    if "floor" in parameters:
        qualifications["floor"] = tuple(label.get("floor", ()))
    path = certificates.record_certificate(
        target, key, label["function_digest"], label["standing"], label.get("refusal", ""),
        cut_reasons=tuple(label.get("cut_reasons", ())),
        **qualifications,
    )
    if not path:
        print(f"label_unwritten:{key}")
        sys.exit(1)
path = certificates._path(target, certificates.DEFAULT_WRITE_DIR)
entries = certificates._load_all(target, certificates.DEFAULT_WRITE_DIR)
stale = {key for key in entries if key.startswith(module + "::") and key not in labels}
current = {key: entry.copy() if key in labels else entry for key, entry in entries.items() if key not in stale}
for key, label in labels.items():
    # Older records can predate cut reasons. A floor remains an archival field on current Detective.
    if "cut_reasons" not in label:
        current[key].pop("cut_reasons", None)
    if "floor" in label:
        current[key]["floor"] = label["floor"]
    else:
        current[key].pop("floor", None)
if current != entries:
    code = write_json_store(path, current, dumps=lambda value: json.dumps(value, indent=2, sort_keys=True) + "\n")
    if code != "write":
        print("label_unwritten:ledger")
        sys.exit(1)
"""
    env = {**os.environ, "PYTHONPATH": eng["pythonpath"], "PYTHONDONTWRITEBYTECODE": "1"}
    command = sandboxed([eng["python"], "-c", program, str(target), module], target)
    result = subprocess.run(command, input=json.dumps(labels), env=env, text=True, capture_output=True, check=False)
    if result.returncode == 0:
        return "placed"
    code = result.stdout.strip()
    return code if code.startswith("label_unwritten:") else "label_unwritten:ledger"
