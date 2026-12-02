"""uroboros.harness.junction — where Detective's pins meet the intent (docs/ARCHITECTURE.md, The build, items 1 and 7).

Detective's distinguishing witnesses are the near misses of the written code: each separates it from one first-order
neighbour. The junction decides each one against the function's teacher-confirmed premises with the two exact deciders
(``premises.decide_records``: rules through ``entail``, relations in the sandbox), never with a model, and types what
it finds. The shapes below are frozen for the build; change them only with the integrator.

record    One pinned behaviour, read through Detective's own pinned-property store where it can be (one owner of the
          format), else from the pin file:
          {"id": "r<i>", "call": "<f(a=1, b=2)>", "observed": {"returns": "<repr>"} | {"raises": "<Type>", "message":
          str | None}, "mutant_id": str, "category": str,
          "source": "detective_store" | "test_file" | "detective_observation"}
          A pin the harness cannot read: {"id": "r<i>", "unread": "<why>", "source": ...}.
          A verified two-call boundary relation may yield two FRESH point observations through Detective's bounded
          observer, numbered "r<i>.0" and "r<i>.1", source "detective_observation". Their "provenance" retains the
          original relation, module source/hash, pin hash, source/canonical call and observer limits. The relation
          supplies no expected value; each actual return is decided independently by the existing premises.
          Property provenance projects Detective's eight current executable fields: category, setup_code,
          assertion_code, preconditions, needs_oracle, function_key, mutant_id and golden_case. Retired confidence
          and source_lenses metadata are neither observations nor intent verdicts; historical store bytes remain
          untouched and Detective's own loader handles their older shape.
judged    The deciders' answer for one record, ``premises``'s ``judged`` shape:
          {"verdict": "entailed" | "contradicts:rule:<id>" | "contradicts:relation:<id>" | "not_entailed" |
          "cannot_tell" | "outside_domain" | "spec_conflict", "expected": "<Python literal>" | "raises:<Name>" |
          "!=<Python literal or raises:<Name>>" | None, "clause": "<the deciding premise's clause>" | None,
          "by": [premise ids]}. The harness adds one verdict of its own, "unread", and gives "outside_domain" itself to
          a record whose call lies outside the declared domain; both carry expected and clause null and by empty.
junction  What one function's junction leaves, at play.json["junction"][<qualname>]:
          {"judge": "premises", "writer": <model key>, "self_judged": false, "pin_file": <path relative to the unit>,
          "pin_digest": <sha256 hex of the pin file>, "records": [record], "judged": {"r<i>": judged},
          "derived": [<derived intent test, contract.DERIVED_KEYS, provenance "premise">], "handbacks": [handback]}
          Two keys added with the integrator (2026-11-12): "check", the deciders' code (``premises.decide_records``:
          "checked" | "nothing_to_check" | "premises:missing" | "premises:unconfirmed" | "premises:uncompilable:<why>" |
          "relations_failed:<why>"), and "sandbox", detective.sandbox_state() for the subprocesses that read Detective's
          store (it re-executes model-written code) and evaluated the relations.
handback  {"function": <qualname>, "ending": decisions.INTENT_* | decisions.PREMISES_*, "evidence": {"record": record,
          "judged": judged}, "receivers": decisions.handback_receivers(ending), "decisions":
          list(decisions.RECEIVER_DECISIONS)}. A contradiction's handback also names its derived test:
          evidence["derived"]. A check that left no verdicts (any "check" but "checked" and "nothing_to_check") is one
          handback for the function, evidence {"check": <the code>}, beside any intent:unread ones: premises missing or
          uncompilable end decisions.PREMISES_MISSING, unconfirmed ones decisions.PREMISES_UNCONFIRMED (both the
          contract author's), and a failed relation evaluation decisions.INTENT_UNCHECKED (a machine fault).
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import subprocess
from pathlib import Path

from . import contract as contracts
from . import decisions, detective, junction_observer, premises

# The two verdicts the harness gives a record itself, before any premise is read.
HARNESS_VERDICTS = ("unread", "outside_domain")

# What each verdict that does not pass routes to. A contradiction (``contradicts:<kind>:<id>``) routes to
# ``decisions.INTENT_CONTRADICTS``; ``entailed`` and ``outside_domain`` pass and route nowhere.
_ENDINGS = {
    "not_entailed": decisions.INTENT_NOT_ENTAILED,
    "cannot_tell": decisions.INTENT_CANNOT_TELL,
    "unread": decisions.INTENT_UNREAD,
    "spec_conflict": decisions.INTENT_SPEC_CONFLICT,
}

# The deciders' codes that leave verdicts to act on; any other is one hand-back for the function (``_UNCHECKED``).
CHECKED = ("checked", "nothing_to_check")

# Who the function's one hand-back goes to when its records were not decided: premises that cannot decide go to the
# contract author; a sandboxed evaluation that left no answer is a machine fault, replayed once by the line.
_UNCHECKED = {premises.MISSING: decisions.PREMISES_MISSING, premises.UNCONFIRMED: decisions.PREMISES_UNCONFIRMED}

# Who decides a junction's records: the premises, through the two exact deciders. Never the writer, so never
# self-judged (falsifiability: ``self_confirming_cannot_certify``).
JUDGE = "premises"

# ── The forms Detective writes its pins in (pure) ────────────────────────────────────────────────────────────────


def _is_name(node: object, name: str) -> bool:
    return isinstance(node, ast.Name) and node.id == name


def _equals(node: object) -> tuple:
    """``assert <left> == <right>``: ``(left, right)``, or ``(None, None)``."""
    if isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare) and len(node.test.ops) == 1 and isinstance(node.test.ops[0], ast.Eq):
        return node.test.left, node.test.comparators[0]
    return None, None


def _raised(node: ast.Try) -> dict | None:
    """Detective's raise pin (``_raises_witness_property``): the call in a ``try``, its error caught by type, its
    message asserted or passed, any other error and a return each failing. ``{"call", "raises", "message"}`` or
    ``None``."""
    if len(node.body) != 1 or len(node.handlers) != 2 or not node.orelse or node.finalbody:
        return None
    assign, caught, other = node.body[0], node.handlers[0], node.handlers[1]
    if not (isinstance(assign, ast.Assign) and len(assign.targets) == 1 and _is_name(assign.targets[0], "_result") and isinstance(assign.value, ast.Call)):
        return None
    if not (isinstance(caught.type, ast.Name) and caught.name == "_exc" and _is_name(other.type, "BaseException")):
        return None
    if len(caught.body) == 1 and isinstance(caught.body[0], ast.Pass):
        return {"call": ast.unparse(assign.value), "raises": caught.type.id, "message": None}
    left, right = _equals(caught.body[0]) if len(caught.body) == 1 else (None, None)
    said = isinstance(left, ast.Call) and _is_name(left.func, "str") and len(left.args) == 1 and _is_name(left.args[0], "_exc")
    if said and isinstance(right, ast.Constant) and isinstance(right.value, str):
        return {"call": ast.unparse(assign.value), "raises": caught.type.id, "message": right.value}
    return None


def _typed(node: object) -> str | None:
    """Detective's type pin after a value pin (``assert type(result) is int``, where ``==`` alone cannot tell the
    outcome from its mutant's): the type's name, or ``None``."""
    if not (isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare) and len(node.test.ops) == 1 and isinstance(node.test.ops[0], ast.Is)):
        return None
    left, right = node.test.left, node.test.comparators[0]
    pinned = isinstance(left, ast.Call) and _is_name(left.func, "type") and len(left.args) == 1 and _is_name(left.args[0], "result")
    return ast.unparse(right) if pinned and isinstance(right, ast.Name | ast.Attribute) else None


def _pinned(fn: ast.FunctionDef) -> list:
    """One of Detective's tests as its records: a value pin, a raise pin, or a golden table of calls."""
    body = fn.body[1:] if fn.body and isinstance(fn.body[0], ast.Expr) and isinstance(fn.body[0].value, ast.Constant) else fn.body
    table = next((d for d in fn.decorator_list if isinstance(d, ast.Call) and ast.unparse(d.func) == "pytest.mark.parametrize"), None)
    if table is not None:
        left, right = _equals(body[0]) if len(body) == 1 else (None, None)
        rows = table.args[1] if len(table.args) == 2 and isinstance(table.args[1], ast.List | ast.Tuple) else None
        star = isinstance(left, ast.Call) and len(left.args) == 1 and isinstance(left.args[0], ast.Starred) and not left.keywords
        if not (star and isinstance(left, ast.Call) and _is_name(right, "expected") and rows is not None and ast.literal_eval(table.args[0]) == "args, expected"):
            return [{"test": fn.name, "unread": "form"}]
        out = []
        for i, row in enumerate(rows.elts):
            if not (isinstance(row, ast.Tuple) and len(row.elts) == 2 and isinstance(row.elts[0], ast.Tuple)):
                return [{"test": fn.name, "unread": "form"}]
            call = ast.Call(func=left.func, args=list(row.elts[0].elts), keywords=[])
            out.append({"test": f"{fn.name}[{i}]", "call": ast.unparse(call), "outcome": {"returns": ast.unparse(row.elts[1])}})
        return out
    typed = _typed(body[2]) if len(body) == 3 else None
    if (len(body) == 2 or typed) and isinstance(body[0], ast.Assign) and len(body[0].targets) == 1 and _is_name(body[0].targets[0], "result") and isinstance(body[0].value, ast.Call):
        left, right = _equals(body[1])
        if _is_name(left, "result") and right is not None:
            outcome = {"returns": ast.unparse(right), **({"type": typed} if typed else {})}
            return [{"test": fn.name, "call": ast.unparse(body[0].value), "outcome": outcome}]
    if len(body) == 1 and isinstance(body[0], ast.Try):
        raised = _raised(body[0])
        if raised is not None:
            return [{"test": fn.name, "call": raised["call"], "outcome": {"raises": raised["raises"], "message": raised["message"]}}]
    return [{"test": fn.name, "unread": "form"}]


def pins(source: str) -> list:
    """The records Detective pinned in one of its test files (pure), each ``{"test", "call", "outcome"}``: the call as
    written (``clamp(value=1, low=2, high=3)``) and its outcome, ``{"returns": <the literal>}`` or ``{"raises": <type>,
    "message": <the text, or None>}``; a golden table gives one record per row (``<test>[<i>]``). A test in any other
    form is ``{"test", "unread": "form"}``, never guessed; a file that does not parse is ``[{"test": "", "unread":
    "syntax"}]``."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return [{"test": "", "unread": "syntax"}]
    out: list = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            out.extend(_pinned(node))
    return out


def intent_names(source: object) -> list:
    """The intent tests a function's contract states, by name, in order (pure); ``[]`` when its source does not
    parse."""
    try:
        tree = ast.parse(source if isinstance(source, str) else "")
    except SyntaxError:
        return []
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]


# ── Records, from Detective's store or its pin file ──────────────────────────────────────────────────────────────


def _observed(outcome: dict) -> dict:
    """A pin's outcome in the record's form: the value returned, as its literal, or the error raised and its message."""
    if "raises" in outcome:
        return {"raises": outcome["raises"], "message": outcome.get("message")}
    return {"returns": outcome["returns"]}


def _assertion(code: str) -> dict:
    """One stored property's assertion read as the test it renders (pure): ``{"call", "outcome"}`` by the same reader
    as a pin file (``pins``), or ``{"unread": "syntax" | "form"}``."""
    try:
        body = ast.parse(code).body
    except (SyntaxError, ValueError):
        return {"unread": "syntax"}
    test = ast.FunctionDef(name="test_property", args=ast.arguments(posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[]), body=body, decorator_list=[], returns=None, type_params=[])
    read = _pinned(test)
    return read[0] if len(read) == 1 else {"unread": "form"}


def _materialized(prop: dict, result: object) -> list:
    """Read the worker's optional boundary observations; malformed evidence stays named unread."""
    if not isinstance(result, dict):
        return [{"unread": "boundary:observation_invalid"}]
    if result.get("status") == "unread" and isinstance(result.get("code"), str):
        return [{"unread": result["code"], "observation": result}]
    rows = result.get("records")
    if result.get("status") != "observed" or not isinstance(rows, list) or len(rows) != 2:
        return [{"unread": "boundary:observation_invalid"}]
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not isinstance(row.get("provenance"), dict):
            return [{"unread": "boundary:observation_invalid"}]
        provenance, observed = row["provenance"], row.get("observed")
        parsed = junction_observer.boundary_calls(prop.get("assertion_code"), provenance.get("owner"))
        if not (
            parsed["status"] == "recognized"
            and provenance.get("format") == junction_observer.FORMAT
            and provenance.get("kind") == "fresh_engine_observation"
            and provenance.get("property") == prop
            and type(provenance.get("call_index")) is int
            and provenance.get("call_index") == index
            and provenance.get("source_call") == parsed["calls"][index]["source_call"]
            and isinstance(row.get("call"), str)
            and row["call"] == provenance.get("canonical_call")
            and isinstance(observed, dict)
            and set(observed) == {"returns"}
            and isinstance(observed["returns"], str)
            and len(observed["returns"]) <= junction_observer.MAX_LITERAL
            and provenance.get("engine_outcome") == observed["returns"]
        ):
            return [{"unread": "boundary:observation_invalid"}]
        try:
            value = ast.literal_eval(observed["returns"])
        except (ValueError, TypeError, SyntaxError, RecursionError):
            return [{"unread": "boundary:observation_invalid"}]
        if junction_observer._literal_code(value):
            return [{"unread": "boundary:observation_invalid"}]
    return rows


def store_records(properties: list, observations: list | None = None) -> list:
    """Detective's stored properties as records (pure), in the store's order. Each is read from Detective's own fields:
    the call from the property's assertion, as the test it renders states it, and the value from its golden case where
    it carries one, else from that assertion. A property that does not read, or that needs an oracle (Detective
    renders it skipped: it pins nothing), is ``unread``. Optional ``observations`` are aligned with properties and
    come from the verified sandbox worker, never inferred here. Only a relation this pure reader cannot read is
    expanded, with fresh-observation provenance and one point record per ordered call. Without runtime evidence a
    relation remains unread, including the direct file-reader fallback."""
    out: list = []
    for i, prop in enumerate(properties):
        read = _assertion(str(prop.get("assertion_code") or ""))
        why = "needs_oracle" if prop.get("needs_oracle") else read.get("unread")
        observation = observations[i] if isinstance(observations, list) and i < len(observations) else None
        if why and why != "needs_oracle" and observation is not None:
            for index, row in enumerate(_materialized(prop, observation)):
                out.append({**row, "id": f"r{i}.{index}", "mutant_id": str(prop.get("mutant_id") or ""), "category": str(prop.get("category") or ""), "source": "detective_observation"})
            continue
        if why:
            out.append({"id": f"r{i}", "unread": why, "source": "detective_store"})
            continue
        observed = _observed(read["outcome"])
        golden = prop.get("golden_case")
        if isinstance(golden, list) and len(golden) == 2 and "returns" in observed:
            observed = {"returns": str(golden[1])}
        mutant, category = str(prop.get("mutant_id") or ""), str(prop.get("category") or "")
        out.append({"id": f"r{i}", "call": read["call"], "observed": observed, "mutant_id": mutant, "category": category, "source": "detective_store"})
    return out


def _category(test: str) -> str:
    """The category a generated test's name carries (``test_<f>_<category>_<i>``; a golden table's rows are VALUE)."""
    name = test.partition("[")[0]
    if name.endswith("_golden"):
        return "VALUE"
    parts = name.rsplit("_", 2)
    return parts[1].upper() if len(parts) == 3 and parts[2].isdigit() else ""


def file_records(source: str) -> list:
    """A pin file's records (pure), in the file's order, read by Detective's test forms (``pins``)."""
    out: list = []
    for i, read in enumerate(pins(source)):
        if "unread" in read:
            out.append({"id": f"r{i}", "unread": read["unread"], "source": "test_file"})
            continue
        out.append({"id": f"r{i}", "call": read["call"], "observed": _observed(read["outcome"]), "mutant_id": "", "category": _category(read["test"]), "source": "test_file"})
    return out


# Run in the engine's interpreter: it loads Detective's store through its own reader, which re-executes each property
# against the module (``property_holds``), so model-written code runs here and never in the harness. The certificate
# rests on the minimized pin file, and the store is an accumulator, so the store is used only when its properties
# render, through Detective's own renderer, to exactly the file's bytes. Measured 2026-11-12 on the bands line: the
# store's properties carry no mutant_id (""), so the correspondence cannot be matched by mutant; it is checked whole.
_STORE_READER = r"""
import hashlib
import importlib.util
import json
import os
import sys
import tempfile

from Detective import pins
from Detective.certify import _CONTENT_DIGEST_PREFIX, _stamp_content_digest, generated_function_digest, generated_owner
from Detective.converge import property_holds
from Detective.synthesis.oracle_light import importable_module
from Detective.synthesis.writer import numeric_backend_for, render_module

root, pin_path, helper_path, expected_target = sys.argv[1:]

def read():
    owner, digest = generated_owner(pin_path), generated_function_digest(pin_path)
    with open(pin_path, "rb") as fh:
        pin_bytes = fh.read()
    text = pin_bytes.decode("utf-8")
    source_path = os.path.join(root, owner.partition("::")[0]) if owner else ""
    source_bytes = b""
    if source_path:
        with open(source_path, "rb") as fh:
            source_bytes = fh.read()
    source_digest = hashlib.sha256(source_bytes).hexdigest()
    module_name = importable_module(owner.partition("::")[0], root) if owner else ""
    preloaded = module_name in sys.modules
    held = pins.load(root, owner, digest, verify=lambda setup, check, at: property_holds(setup, check, at, timeout_s=5.0)) if owner and digest else []
    body = text.partition("\n")[2] if text.startswith(_CONTENT_DIGEST_PREFIX) else text
    backend = numeric_backend_for(source_bytes.decode("utf-8")) if held else ""
    rendered = render_module(owner, held, function_digest=digest, numeric_backend=backend) if held else ""
    fields = ("category", "setup_code", "assertion_code", "preconditions", "needs_oracle", "function_key", "mutant_id", "golden_case")
    properties = [{f: getattr(p, f) for f in fields} for p in held]
    corresponds = bool(held) and rendered == body and (not text.startswith(_CONTENT_DIGEST_PREFIX) or _stamp_content_digest(rendered) == text)
    observations = [None] * len(properties)
    if corresponds and owner.rpartition("::")[2] == expected_target:
        spec = importlib.util.spec_from_file_location("_uroboros_junction_observer", helper_path)
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        pin = {"path": os.path.relpath(pin_path, root), "sha256": hashlib.sha256(pin_bytes).hexdigest(), "source_sha256": source_digest}
        observations = [
            ({"status": "unread", "code": "boundary:owner_preloaded"} if preloaded else helper.observe(root, owner, prop, pin))
            if prop["category"] == "BOUNDARY" else None for prop in properties
        ]
        with open(source_path, "rb") as fh:
            same_source = hashlib.sha256(fh.read()).hexdigest() == source_digest
        with open(pin_path, "rb") as fh:
            same_pin = fh.read() == pin_bytes
        if not same_source or not same_pin:
            code = "boundary:source_changed" if not same_source else "boundary:pin_changed"
            observations = [{"status": "unread", "code": code} if prop["category"] == "BOUNDARY" else None for prop in properties]
    return {"owner": owner, "corresponds": corresponds, "properties": properties, "observations": observations}

# An empty owned cache prefix prevents even timestamp-valid stale project pyc reads.
# The ordinary loader compiles source; no existing cache is deleted or rewritten.
with tempfile.TemporaryDirectory(prefix=".uroboros-junction-", dir=root) as cache:
    previous_prefix, previous_writes = sys.pycache_prefix, sys.dont_write_bytecode
    sys.pycache_prefix, sys.dont_write_bytecode = cache, True
    try:
        result = read()
    finally:
        sys.pycache_prefix, sys.dont_write_bytecode = previous_prefix, previous_writes
print(json.dumps(result))
"""


def _stored(unit: Path, pin_path: Path, eng: dict, qualname: str) -> dict | None:
    """What Detective's store holds for the function a pin file belongs to, read in the engine's interpreter under the
    sandbox: ``{"owner", "corresponds", "properties", "observations"}``, or ``None`` when the engine could not
    answer. The absolute helper path selects this installed harness's exact observer even if the engine interpreter
    has no Uroboros installation. Only a byte-corresponding pin for ``qualname`` permits fresh observations."""
    if eng.get("state") != "ok":
        return None
    helper = Path(junction_observer.__file__).resolve()
    command = detective.sandboxed([eng["python"], "-c", _STORE_READER, str(unit.resolve()), str(pin_path.resolve()), str(helper), qualname], unit)
    env = {**os.environ, "PYTHONPATH": eng["pythonpath"], "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        done = subprocess.run(command, cwd=unit, env=env, text=True, capture_output=True, check=False, timeout=300)
        read = json.loads(done.stdout) if done.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None
    return read if isinstance(read, dict) and isinstance(read.get("properties"), list) and isinstance(read.get("owner"), str) else None


_TYPED_READER = r"""
import importlib.util
import json
import sys
import tempfile

root, helper_path, owner, digest = sys.argv[1:]
spec = importlib.util.spec_from_file_location("_uroboros_junction_observer", helper_path)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
with tempfile.TemporaryDirectory(prefix=".uroboros-junction-", dir=root) as cache:
    sys.pycache_prefix = cache
    sys.dont_write_bytecode = True
    result = helper.typed_returns(root, owner, json.load(sys.stdin), digest)
print(json.dumps(result))
"""


def _read_typed_returns(unit: Path, owner: str, calls: list[str], digest: str, eng: dict) -> dict:
    """Replay literal observations on exact rendered source in a fresh contained interpreter."""
    if eng.get("state") != "ok" or detective.sandbox_state() != "sandboxed":
        return {"status": "unread", "code": "result_type:observer_unavailable"}
    helper = Path(junction_observer.__file__).resolve()
    argv = [eng["python"], "-B", "-c", _TYPED_READER, str(unit.resolve()), str(helper), owner, digest]
    env = {**os.environ, "PYTHONPATH": eng["pythonpath"]}
    try:
        done = subprocess.run(detective.sandboxed(argv, unit), cwd=unit, input=json.dumps(calls), env=env,
                              text=True, capture_output=True, check=False, timeout=90)
        evidence = json.loads(done.stdout) if done.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        evidence = None
    return evidence if isinstance(evidence, dict) else {"status": "unread", "code": "result_type:observation_failed"}


def _type_records(unit: Path, contract: dict, qualname: str, node: dict, pin: Path, records: list, eng: dict, *, forced: bool = False) -> list:
    """Keep the old asserted value and independently observe the actual value and its type."""
    compiled = premises.compile_premises(contract, qualname)
    if (not isinstance(compiled, dict) or premises._state(compiled) != "known"
            or not (forced or any("result_type" in relation for relation in compiled["relations"]))):
        return records
    eligible = [row for row in asked(node, records) if "returns" in row.get("observed", {}) and "result_type" not in row]
    calls = list(dict.fromkeys(row["call"] for row in eligible))[:junction_observer.MAX_TYPE_CALLS]
    if not calls:
        return records
    owner = dict(contracts.detective_targets(contract)).get(qualname)
    status, rendered = contracts.render_module(contract)
    if owner is None or status != "ok":
        return records
    digest = hashlib.sha256(rendered.encode()).hexdigest()
    before = _digest(pin)
    evidence = _read_typed_returns(unit, owner, calls, digest, eng)
    if before is None or before != _digest(pin):
        evidence = {"status": "unread", "code": "result_type:pin_changed"}
    rows = evidence.get("records") if evidence.get("status") == "observed" and evidence.get("source_sha256") == digest else None
    for record in eligible:
        call = record["call"]
        observed = rows.get(call) if isinstance(rows, dict) else None
        actual = observed.get("observed") if isinstance(observed, dict) else None
        if (isinstance(actual, dict) and set(actual) == {"returns"} and isinstance(actual["returns"], str)
                and observed.get("call") == call and isinstance(observed.get("result_type"), str)):
            record.update(pin_observed=record["observed"], observed=observed["observed"], result_type=observed["result_type"],
                          result_type_observation={"status": "observed", "source_sha256": digest, "pin_sha256": before})
        else:
            error = observed.get("code") if isinstance(observed, dict) else evidence.get("code")
            if call not in calls:
                error = "result_type:replay_limit"
            record["result_type_observation"] = {"status": "unread", "code": error or "result_type:unobserved"}
    return records


def _needs_exact_negative(record: dict, judgment: dict) -> bool:
    """Equality pins can identify different Python numeric return types as equal."""
    expected = judgment.get("expected")
    if ("result_type" in record or not isinstance(expected, str) or not expected.startswith("!=")
            or not str(judgment.get("verdict", "")).startswith("contradicts:")):
        return False
    try:
        return type(ast.literal_eval(expected[2:])) in (bool, int, float)
    except (SyntaxError, ValueError):
        return False


def read_records(unit: Path, qualname: str, pin_file: str, eng: dict) -> list:
    """The records Detective pinned for one function, exactly the set its certified pin file holds, read through
    Detective's pinned-property store in the engine's interpreter (it re-executes properties, so never in this
    process); a record that cannot be read is ``unread``.

    The store is used when its verified properties render to the pin file byte for byte (``source``
    ``detective_store``). Only the recognized two-call boundary form is expanded by fresh bounded engine calls
    (``detective_observation``), retaining the original relation and source/pin provenance; these returns were
    observed now, not contained as expected values in the assertion. Otherwise, or when the engine cannot answer,
    the records are read from the file itself (``test_file``), where a relation remains unread. A pin file that cannot
    be read is one record, ``unread: "pin_file:<error>"``; one whose header names another function is
    ``unread: "owner:<func_key>"``.

    Why a byte-for-byte render and not a match by mutant: measured 2026-11-12 on the bands line, every property in
    Detective's store has an empty ``mutant_id`` and an empty ``function_key``, so nothing in a stored property names
    the mutant or the test it became. The store's properties rendered exactly to the certified pin file there (5 of
    5). Detective's subprocess runs under ``detective.sandboxed``, with no network, writing only in the unit."""
    path = unit / pin_file
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [{"id": "r0", "unread": f"pin_file:{type(exc).__name__}", "source": "test_file"}]
    stored = _stored(unit, path, eng, qualname)
    owner = stored["owner"] if stored else ""
    if owner and owner.rpartition("::")[2].rpartition(".")[2] != qualname.rpartition(".")[2]:
        return [{"id": "r0", "unread": f"owner:{owner}", "source": "detective_store"}]
    if stored and stored.get("corresponds") is True:
        return store_records(stored["properties"], stored.get("observations"))
    return file_records(source)


# ── The declared domain, and the records the deciders read (pure) ───────────────────────────────────────────────

# One owner: ``premises`` binds a call and evaluates the declared domain; the junction asks it.
outside_domain = premises.outside_domain


def asked(node: dict, records: list) -> list:
    """The records the deciders read (pure): each readable one inside the function's declared domain."""
    return [r for r in records if "unread" not in r and not outside_domain(node, r)]


# ── The junction ─────────────────────────────────────────────────────────────────────────────────────────────────


def _harness(verdict: str) -> dict:
    return {"verdict": verdict, "expected": None, "clause": None, "by": []}


def derived(records: list, judged: dict) -> list:
    """The derived intent tests a function's contradictions give (pure), one per distinct call and value, in record
    order: the call, the value the confirmed premises give there (or ``!=<observed>``), the deciding premise's clause,
    provenance ``premise`` (computed, so it needs no confirmation), and the record itself as the witness
    (``contract.DERIVED_KEYS``)."""
    out: list = []
    for record in records:
        given = judged.get(record.get("id"))
        if not (isinstance(given, dict) and str(given.get("verdict")).startswith("contradicts:")):
            continue
        item = {"call": record["call"], "expected": given["expected"], "clause": given["clause"], "provenance": "premise", "witness": record}
        if all((d["call"], d["expected"]) != (item["call"], item["expected"]) for d in out):
            out.append(item)
    return out


def _handback(qualname: str, ending: str, evidence: dict) -> dict:
    return {"function": qualname, "ending": ending, "evidence": evidence, "receivers": decisions.handback_receivers(ending), "decisions": list(decisions.RECEIVER_DECISIONS)}


def unchecked_ending(check: str) -> str:
    """The ending of the one hand-back a check that left no verdicts gives its function (pure):
    ``decisions.PREMISES_MISSING`` for premises missing or uncompilable, ``decisions.PREMISES_UNCONFIRMED`` for
    unconfirmed ones, ``decisions.INTENT_UNCHECKED`` for anything else (the relations' evaluation failed)."""
    if check.startswith(premises.UNCOMPILABLE):
        return decisions.PREMISES_MISSING
    return _UNCHECKED.get(check, decisions.INTENT_UNCHECKED)


def handbacks(qualname: str, records: list, judged: dict, proposed: list, check: str = "checked") -> list:
    """The hand-backs one function's junction leaves (pure), in record order, each routed as every hand-back is
    (``decisions.handback_receivers``). ``intent:contradicts`` with the derived test it gives; ``intent:not_entailed``,
    ``intent:cannot_tell``, ``intent:spec_conflict`` and ``intent:unread`` with the record and its verdict.
    ``entailed`` and ``outside_domain`` pass. A ``check`` that left no verdicts (not in ``CHECKED``) adds one hand-back
    for the function, ending ``unchecked_ending(check)``, with the check's code as its evidence: no verdict exists, so
    nothing is passed."""
    out: list = []
    for record in records:
        given = judged.get(record.get("id"))
        verdict = given.get("verdict") if isinstance(given, dict) else None
        if verdict in (None, "entailed", "outside_domain"):
            continue
        evidence: dict = {"record": record, "judged": given}
        if str(verdict).startswith("contradicts:"):
            ending = decisions.INTENT_CONTRADICTS
            evidence["derived"] = next(d for d in proposed if (d["call"], d["expected"]) == (record["call"], given["expected"]))
        else:
            ending = _ENDINGS.get(verdict, decisions.INTENT_CANNOT_TELL)
        out.append(_handback(qualname, ending, evidence))
    if check not in CHECKED:
        out.append(_handback(qualname, unchecked_ending(check), {"check": check}))
    return out


def _digest(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return ""


def _relative(unit: Path, pin_file: str) -> str:
    """The pin file's path relative to the unit, as the junction records it (Detective may name it absolutely)."""
    path = Path(pin_file)
    if path.is_absolute() and path.resolve().is_relative_to(unit.resolve()):
        return str(path.resolve().relative_to(unit.resolve()))
    return str(pin_file)


def run(unit: Path, contract: dict, qualname: str, pin_file: str, writer_key: str, eng: dict | None = None) -> dict:
    """The junction for one function whose Detective run reached done: its records, the deciders' verdicts over its
    confirmed premises, the derived intent tests its contradictions give, and its hand-backs, as the ``junction``
    shape above. No model is called, so none can be passed.

    Besides that shape it records ``sandbox``, the containment Detective's store was read under and the relations
    were evaluated under (``detective.sandbox_state``), and ``check``, the deciders' code
    (``premises.decide_records``). Under ``checked`` or ``nothing_to_check`` every record has a verdict. A relation
    failure leaves pending records unchecked while independent judgments still reach their own hand-backs.
    ``unchecked_ending`` carries the failed instrument's code."""
    unit = Path(unit)
    relative = _relative(unit, pin_file)
    node, _kind, _lineage = contracts._find(contract, qualname)
    node = node if isinstance(node, dict) else {}
    eng = eng if eng is not None else detective.engine()
    records = read_records(unit, qualname, relative, eng)
    records = _type_records(unit, contract, qualname, node, unit / relative, records, eng)
    code, decided = premises.decide_records(contract, qualname, asked(node, records), eng)
    numeric = [row for row in records if _needs_exact_negative(row, decided.get(row["id"], {}))]
    if numeric:
        pending = [row for row in numeric if "result_type_observation" not in row]
        _type_records(unit, contract, qualname, node, unit / relative, pending, eng, forced=True)
        checked, exact = premises.decide_records(contract, qualname, [row for row in numeric if "result_type" in row], eng)
        if checked not in CHECKED and code in CHECKED:
            code = checked
        for row in numeric:
            decided[row["id"]] = exact.get(row["id"], _harness("cannot_tell"))
    judged: dict = {}
    for record in records:
        if "unread" in record:
            judged[record["id"]] = _harness("unread")
        elif record["id"] in decided:
            judged[record["id"]] = decided[record["id"]]
        elif outside_domain(node, record):
            judged[record["id"]] = _harness("outside_domain")
    proposed = derived(records, judged)
    return {
        "judge": JUDGE,
        "writer": writer_key,
        "self_judged": False,
        "pin_file": relative,
        "pin_digest": _digest(unit / relative),
        "check": code,
        "sandbox": detective.sandbox_state(),
        "records": records,
        "judged": judged,
        "derived": proposed,
        "handbacks": handbacks(qualname, records, judged, proposed, code),
    }
