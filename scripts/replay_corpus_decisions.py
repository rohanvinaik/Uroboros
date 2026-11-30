"""Answer-withheld replay of selected public decisions in the original full v3 corpus.

Use ``uv run python scripts/replay_corpus_decisions.py --out /tmp/NEW``. By default
this uses the indexed original full-v3 archive. Use ``--receiver-handoffs`` for
semantic-closure 45, structured 59, and 80, plus the full-v3 Order Book recipe
trace. ``--corpus`` can point to the corresponding pinned archive in a workbench.
All generated boards are native build files under --out.
Only the original CLI's input and output locations are relocated. The callback
replays public writer proposals, not the old controller's findings or a grader.
A compiler-led opening withholds the entire historical writer exchange.
A timeout at the first unavailable reply is an intentional cut, not a live
transport fault. No held-out delivery claim is made.
"""

import argparse
import hashlib
import io
import json
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

if __package__:
    from .replay_receiver_moves import STOP, _relocate_request, props, user_text
else:
    from replay_receiver_moves import STOP, _relocate_request, props, user_text

CORPUS_NAME = "corpus-20261128-full-v3-d0973f5"
DEFAULT_CORPUS = Path(__file__).resolve().parents[1] / "experiments" / CORPUS_NAME
MANIFEST_SHA = "50561e1851820badd72c585fcfb6b3ee72cdd921fe56a036c823d986602ff70a"


@dataclass(frozen=True)
class Case:
    number: int
    slug: str
    record_sha: str
    max_prefix: int
    comparisons: tuple = ()


CASES = {
    case.number: case for case in (
        Case(45, "45-wave4-job_scheduler-L4", "242547f31f7d08c1b2e73dde2a8ed956d9c50c8feaa778e5ac90222f2f14d198", 1,
             ("run/receiver_inquiry.json", "run/coverage/observations.json")),
        Case(65, "65-wave7-archetypes-06-sweep-line", "1c088a27e6014a87d685f9d04351a5d736b0650b552b616acb6af7228c93502d", 3),
        Case(80, "80-wave9-csp-dev-05-type-constraint-infer", "067735778ca2a0b29f6621fbe12e3e1e95bdc09c1e98a2ed7566cd1bd55e5558", 3),
        Case(59, "59-wave6-freaky-08-limit-orderbook", "bbc4fe2857f1994b770c8378d833f1de4369ec660b1ee278acd968ea507aa435", 1,
             ("run/receiver_inquiry.json",)),
    )
}
DEFAULT_CLOSURE = DEFAULT_CORPUS.with_name("corpus-20261128-semantic-closure")


@dataclass(frozen=True)
class ClosureCase(Case):
    lane: str = "local4b"


CLOSURE_CASES = {
    case.number: case for case in (
        ClosureCase(45, CASES[45].slug, "34c83e75a5adbc6424af91d55c3aee3c99abe8da2857cc806625f006f4db85c7", 1),
        ClosureCase(59, CASES[59].slug, "c90dde53afddbaf53b684d2e6074547c94ad3fd30a6a0062d7ae12aea5796985", 1,
                    lane="structured-4b"),
        ClosureCase(80, CASES[80].slug, "5495fbed10821dc30fbec03b3e8cbf83f18d08cca9880507c6eb6cdc75c8cc2e", 0),
    )
}
_DISK_OPEN = io.open


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def attempt(n, filename):
    return f"run/attempt_{n:02d}/{filename}"


def _pinned(path, digest):
    data = path.read_bytes()
    if sha(data) != digest:
        raise ValueError(f"original corpus digest mismatch: {path}")
    return json.loads(data)


class PublicCut:
    """Authenticate only opened bytes against a pinned v3 record, not a full verify.

    Full bundle verification opens later artifacts. This projected verification
    uses the original record as a hash index and never traverses the raw archive.
    A separate comparison view unlocks only public historical decision artifacts
    after the fresh controller has stopped. No method unlocks a withheld reply.
    """

    def __init__(self, corpus, case):
        self.case = case
        closure = isinstance(case, ClosureCase)
        self.root = Path(corpus).resolve() / (case.lane if closure else "runs") / case.slug
        run_id = f"semantic-closure-{case.lane}-{case.slug}" if closure else f"{CORPUS_NAME}:{case.slug}"
        self.record = _pinned(self.root / "record.json", case.record_sha)
        meta = self.record["case"]
        if (self.record["format"], meta["mode"], meta["entrypoint"], meta["run_id"]) != (
            "uroboros-run-record-v3", "live", "build", run_id
        ):
            raise ValueError("expected original live v3 build")
        self.inputs = tuple(meta["inputs"])
        if any(Path(name).parts != ("inputs", Path(name).name) for name in self.inputs):
            raise ValueError("expected flat original CLI inputs")
        self.reads = {}
        self.comparison_reads = {}
        self.retired = False
        self.allowed = {*self.inputs, "invocation.json", "run/brief.json"}
        events = {e["ordinal"]: e for e in self.record["iterations"] if e["kind"] == "receiver_attempt"}
        for n in range(1, case.max_prefix + 1):
            for field, filename in (("request", "request.json"), ("decision", "decision.json"), ("reply", "reply.txt")):
                name = attempt(n, filename)
                if events[n]["evidence"][field] != [{"artifact": name}]:
                    raise ValueError(f"unexpected v3 event reference: {name}")
                self.allowed.add(name)
        self.comparisons = {*case.comparisons, *(attempt(n, "request.json") for n in range(1, case.max_prefix + 2))}

    def _verified(self, name, data, ledger):
        stamp = {"bytes": len(data), "sha256": sha(data)}
        if stamp != self.record["artifacts"][name]:
            raise ValueError(f"original artifact mismatch: {name}")
        ledger[name] = stamp
        return data

    def read(self, name, *, comparison=False):
        allowed = self.comparisons if comparison else self.allowed
        if name not in allowed or self.retired != comparison:
            raise PermissionError(f"not visible at this cut: {name}")
        path = self.root / "raw" / name
        if path.resolve() != path:
            raise ValueError(f"symlink in original artifact path: {name}")
        with _DISK_OPEN(path, "rb") as stream:
            data = stream.read()
        return self._verified(name, data, self.comparison_reads if comparison else self.reads)

    def json(self, name, **kwargs):
        return json.loads(self.read(name, **kwargs))

    def stage(self, cwd, dest, cli):
        """Stage only exact public inputs; check the original invocation when present."""
        original = self.json("run/brief.json")
        try:
            provenance = self.json("invocation.json")
        except FileNotFoundError:
            if cli is None:
                raise
            provenance = None
        if provenance is not None:
            recorded = provenance["argv"]
            if recorded[-2] != "--out" or (cli is not None and recorded[1:-2] != cli):
                raise ValueError("original invocation differs from pinned build command")
            cli = recorded[1:-2]
        # In a public export the CLI inputs can be embedded in the indexed frame.
        # Never accept a re-encoding unless it is exactly the original input bytes.
        frame = original["interface"]
        embedded = {
            cli[3]: original["prose"],
            cli[cli.index("--interface") + 1]: frame["source"],
            cli[cli.index("--starter") + 1]: frame["starter"],
            **frame["tests"],
        }
        for name in self.inputs:
            filename = Path(name).name
            try:
                data = self.read(name)
            except FileNotFoundError:
                data = self._verified(name, embedded[filename].encode("utf-8"), self.reads)
            (cwd / filename).write_bytes(data)
        # --path is a logical output module, even when its spelling equals
        # --starter. Only the positional brief and file-reading flags move.
        read_positions = {3} | {i + 1 for i, flag in enumerate(cli)
                                if flag in {"--interface", "--starter", "--behavior-test"}}
        argv = [str(cwd / item) if i in read_positions else item for i, item in enumerate(cli)]
        argv += ["--out", str(dest)]
        return original, provenance and provenance["argv"], argv


def _form(wire):
    """Compare compiler exclusions alongside the legal reply schema."""
    from uroboros.harness.receiver_ast import exclusion_wire_digests

    excluded = tuple(digest for message in wire.get("messages", ()) if message.get("role") == "system"
                     for digest in exclusion_wire_digests(message["content"]))
    return wire.get("format"), wire.get("model"), excluded


def _projection(row):
    keys = ("baseline", "candidate", "code", "selected", "next_action", "repeated", "detail")
    return {k: row[k] for k in keys if k in row}


class Prefix:
    """Transport of recorded proposals; read the next proposal only if still applicable."""

    def __init__(self, cut, run, *, fixture=None, bridge_frame=None):
        self.cut, self.run, self.fixture = cut, run, fixture
        self.used, self.authored = [], []
        self.stopped = self.withheld_wire = None
        self.bridge_frame = bridge_frame
        self.bridge = None

    def stop(self, n, payload, reason):
        self.withheld_wire = deepcopy(payload)
        self.stopped = {"attempt": n, "reason": reason, "properties": sorted(props(payload)),
                        "model": payload.get("model")}
        raise TimeoutError(STOP)

    def __call__(self, endpoint, payload, timeout, api):
        n = len(self.used) + 1
        if self.stopped:
            raise InferenceForbidden("transport invoked after the answer-withheld cut")
        if self.fixture is not None:
            turn = self.fixture(deepcopy(payload))
            if turn is not None:
                role, reply, telemetry = turn
                if role not in {"author", "reviewer"}:
                    raise ValueError("only fixture author and reviewer turns are allowed")
                self.authored.append({"role": role, "request": deepcopy(payload), "reply": reply,
                                      "telemetry": telemetry, "authority": "controlled fixture, not live initiation"})
                return reply, telemetry
        if props(payload) == {"answer"}:
            raise InferenceForbidden("unhandled author/review request")
        if any(self.run.glob("semantic_question_*.json")):
            self.stop(n, payload, "new_semantic_question")
        if n > self.cut.case.max_prefix:
            self.stop(n, payload, "prefix_exhausted")
        if n > 1:
            previous = json.loads((self.run / f"attempt_{n-1:02d}/decision.json").read_bytes())
            archived = self.used[-1]
            checked = previous.get("transition")
            historic = archived["archived_observation_basis"]
            if (not _compatible_predecessor(previous, archived["archived_decision"])
                    or (checked is None) != (historic is None)
                    or (checked is not None and any(checked.get(key) != historic.get(key)
                        for key in ("code", "gained", "lost", "scope")))):
                self.stop(n, payload, "changed_predecessor")
        archived_wire = self.cut.json(attempt(n, "request.json"))
        # The archived writer reply does not answer a changed scoped request.
        # QoS changes and additive diagnostics do not change the legal form.
        if _form(payload) != _form(archived_wire) and self.bridge_frame is None:
            self.stop(n, payload, "changed_reply_form")
        raw = self.cut.read(attempt(n, "reply.txt"))
        converted = None
        if self.bridge_frame is not None:
            if n != 1:
                self.stop(n, payload, "bridge_first_only")
            converted, self.bridge = _bridge_opening(self.bridge_frame, raw, archived_wire, payload)
            if converted is None:
                self.stop(n, payload, "archived_opening_not_convertible")
        old = self.cut.json(attempt(n, "decision.json"))
        self.used.append({"attempt": n, "reply_sha256": sha(raw), "archived_telemetry": old["telemetry"],
                          "wire": self._compare_wire(payload, archived_wire, old), "archived_decision": _projection(old),
                          "archived_observation_basis": old.get("transition"), "archived_gain": old.get("gained", [])})
        return (converted, {}) if converted is not None else (raw.decode("utf-8"), deepcopy(old["telemetry"]))

    def _compare_wire(self, payload, archived, decision):
        prior = Path(decision["directory"]).parent
        return {"exact": payload == archived,
                "equal_after_run_path_relocation": _relocate_request(payload, self.run) == _relocate_request(archived, prior),
                "same_reply_form": _form(payload) == _form(archived)}


def _compatible_predecessor(new, old):
    """Prior public action and branch must agree before another reply is eligible."""
    if any(new.get(k) != old.get(k) for k in ("baseline", "candidate", "code", "selected")):
        return False
    if new.get("next_action") == old.get("next_action"):
        return True
    # Diagnostic placement advice for the exact same refusal does not change
    # the editable source or reply language (the wire form is checked separately).
    # A binding or a differently scoped construction, in contrast, ends the cut.
    return (new.get("next_action") == "correct_statement_placement" and old.get("next_action") is None
            and new.get("code") == "interface:body_ast" and new.get("detail") == old.get("detail"))


def _bridge_opening(frame, raw, archived_wire, payload):
    """Translate a legal historical opening, retaining headers only by exact attestation."""
    import ast

    from uroboros.harness import (
        contract,
        interface_calls,
        interface_shape,
        receiver_ast,
    )

    report = {"source_reply_sha256": sha(raw), "standing": "offline_conversion_not_typed_inference"}
    if archived_wire.get("format") is not None or payload.get("model") != archived_wire.get("model"):
        return None, {**report, "code": "bridge:form"}
    source = frame["starter"]
    args = (frame["source"], source, frame["module"])
    active = frame.get("methods")
    text = raw.decode("utf-8")
    historical = interface_shape.apply_patch(*args, text, active)
    if historical["outcome"] != "written":
        return None, {**report, "code": historical["code"], "detail": historical.get("detail")}
    plan = receiver_ast.plan(frame, source, None, "offline_bridge", version=receiver_ast.ARCHIVED_VERSION)
    schema = payload.get("format")
    if not isinstance(schema, dict) or receiver_ast.schema_sha256(schema) != receiver_ast.schema_sha256(plan["schema"]):
        return None, {**report, "code": "bridge:changed_opening_scope"}
    shape = interface_shape._shape(*args, active)
    known = {interface_shape._import_key(node, alias) for node in shape.tree.body
             if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names}
    bodies, imports, helpers = {}, [], []
    for node in interface_shape._patch_nodes(text, shape):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            node.names = [alias for alias in node.names if interface_shape._import_key(node, alias) not in known]
            if node.names:
                imports.append(contract.json_from_ast(node)[1])
        elif isinstance(node, ast.FunctionDef):
            if node.name in plan["headers"]:
                bodies[node.name] = contract.json_from_ast(node.body)[1]
            else:
                helpers.append(contract.json_from_ast(node)[1])
    data = {"bodies": {name: bodies[name] for name in plan["scope"] if name in bodies}, "imports": imports}
    if helpers:
        data["helpers"] = helpers
    reply = json.dumps(data, ensure_ascii=True)
    converted = interface_calls.decode(frame, source, reply, plan, basis="offline_bridge")
    if converted["outcome"] != "written" or converted["source"] != historical["source"]:
        return None, {**report, "code": "bridge:nonidentical_compile", "detail": converted.get("code")}
    return reply, {**report, "code": "bridge:exact_compile", "typed_reply_sha256": sha(reply.encode()),
                   "candidate_sha256": sha(converted["source"].encode())}


def _orderbook_proposal(context):
    """Label an existing compiler plan using the public resting-price rule."""
    candidates = context["call_planning"]["plans"]
    chosen, = [p for p in candidates if [(s["method"], s["args"]) for s in p["steps"]] == [
        ("add_order", ["s1", "buy", 100, 5]), ("add_order", ["s2", "buy", 98, 3]),
        ("best_bid", []), ("add_order", ["b1", "sell", 98, 6]), ("best_bid", []),
    ]]
    if chosen["unlock"] != [2, 3, 4] or any("expect" in s["outcome"] for s in chosen["steps"]):
        raise InferenceForbidden("changed prefixes must await values")
    return [{"plan": chosen["id"], "results": [
        {"point": 2, "return": 100, "source_lines": [10, 14]},
        {"point": 3, "return": [["s1", "b1", 100, 5], ["s2", "b1", 98, 1]], "source_lines": [5, 8, 9, 10]},
        {"point": 4, "return": 98, "source_lines": [8, 9, 10, 14]},
    ]}]


def _review_orderbook(sheet, prose):
    """Check the actual review sheet; do not echo the author's decision or read a grade."""
    if sheet.get("supplied_intent") != prose:
        return False
    lines = prose.splitlines()
    citations = sheet.get("citations", {})
    graphs = citations.get("experiments", {})
    cited = [v for graph in graphs.values() for v in graph["actions"].values()]
    cited += list(citations.get("obligations", {}).values())
    if not cited or not all(ref["text"] == lines[ref["line"] - 1] for refs in cited for ref in refs):
        return False
    probes = sheet.get("grounded_probes", [])
    if len(probes) != 1:
        return False
    probe = probes[0]
    steps = probe["execution"]["history"]["steps"]
    # Independently apply the public rule on the exact review sheet: highest
    # qualifying resting bid first, at the resting price, keep the remainder.
    if [s["method"] for s in steps] != ["add_order", "add_order", "best_bid", "add_order", "best_bid"]:
        return False
    if any(s.get("kwargs") for s in steps) or steps[2]["args"] or steps[4]["args"]:
        return False
    seller, side, limit, remaining = steps[3]["args"]
    bids = [s["args"] for s in steps[:2]]
    if side != "sell" or any(side != "buy" for _, side, _, _ in bids):
        return False
    if len({seller, *(bid[0] for bid in bids)}) != 3:
        return False
    if any(type(n) is not int or n <= 0 for n in [limit, remaining, *(v for bid in bids for v in bid[2:])]):
        return False
    before = max(p for _, _, p, _ in bids)
    fills, residual = [], []
    for buyer, _, price, quantity in sorted(bids, key=lambda bid: -bid[2]):
        filled = min(remaining, quantity) if price >= limit else 0
        if filled:
            fills.append([buyer, seller, price, filled])
            remaining -= filled
        if quantity > filled:
            residual.append(price)
    after = max(residual, default=None)
    origin = sheet["witness_recipe"]["probes"][probe["id"]]
    return (len(fills) == 2 and type(after) is int and before != after
            and [s.get("expect") for s in steps] == [None, None, {"return": before}, {"return": fills}, None]
            and origin["plan"] in {p["id"] for p in sheet["coverage"]["call_planning"]["plans"]}
            and probe["execution"]["point"] == 4 and any(
                w["probe"] == probe["id"] and (w["action_point"], w["terminal_point"]) == (3, 4)
                for case in sheet.get("coverage_witnesses", []) for w in case["witnesses"])
            and any(row["probe"] == probe["id"] and row["target"] == [after]
                    and [before] in row["rivals"].values() for row in sheet["grounding"]["comparisons"]))


def orderbook_fixture(prose):
    """Controlled replies to two production cassette requests, never a writer reply."""
    seen = []

    def respond(payload):
        if props(payload) != {"answer"}:
            return None
        try:
            sheet = json.loads(user_text(payload))
        except ValueError:
            return None
        if not seen and "supplied_lines" in sheet and "coverage" in sheet:
            if [row["text"] for row in sheet["supplied_lines"]] != prose.splitlines():
                raise InferenceForbidden("author sheet differs from original prose")
            if sheet.get("protocol") != "receiver.coverage.plan/1":
                raise InferenceForbidden("expected the bounded call-plan protocol")
            role, answer = "author", {"decision": "propose", "selections": _orderbook_proposal(sheet["coverage"])}
        elif seen == ["author"] and "grounded_probes" in sheet and "coverage" in sheet:
            role = "reviewer"
            confirmed = _review_orderbook(sheet, prose)
            answer = {"decision": "confirm" if confirmed else "dissent",
                      "reason": "Controlled check of the resting-price fills and immediately following bid."}
        else:
            return None
        seen.append(role)
        return role, json.dumps({"answer": answer}), {"scripted": True}

    return respond


class InferenceForbidden(BaseException):
    """Must escape the build's normal transport/error handling."""


def _forbid(*args, **kwargs):
    raise InferenceForbidden("uncontrolled inference transport in replay")


def _run_cli(argv, callback, archive_root, *, archival=False, archived_ast=None, current_policy=False):
    from uroboros.harness import build, contract, interface_build, model

    native = build.build
    current_runner = interface_build.run

    def injected(*args, **kwargs):
        return native(*args, **kwargs, chat=callback)

    def guarded_open(file, *args, **kwargs):
        if not isinstance(file, int):
            path = Path(file).resolve()
            if (any(path.is_relative_to(root) for root in (archive_root, DEFAULT_CORPUS, DEFAULT_CLOSURE))
                    or path.name == "orderbook-sweep.semantic.json"):
                raise InferenceForbidden(f"controller attempted to read a non-staged replay input: {path}")
        return _DISK_OPEN(file, *args, **kwargs)

    # These are in-process guards around the trusted controller. Public Python
    # proposals still run only through the ordinary build's candidate sandbox.
    def runner(*args):
        if archival:
            return interface_build.run_archived(*args, current_policy=current_policy)
        if archived_ast is not None:
            return interface_build.run_archived_ast(*args, wire_version=archived_ast, current_policy=current_policy)
        return current_runner(*args)
    with (patch.object(build, "build", injected), patch.object(model, "chat", _forbid),
          patch.object(interface_build, "run", runner),
          patch.object(model, "_post", _forbid), patch.object(model, "_post_stream", _forbid),
          patch("socket.create_connection", _forbid), patch("socket.socket.connect", _forbid),
          patch("socket.socket.connect_ex", _forbid), patch("socket.socket.sendto", _forbid),
          patch("io.open", guarded_open), patch("builtins.open", guarded_open)):
        return contract.main(argv)


def _try_json(path):
    return json.loads(path.read_bytes()) if path.is_file() else None


def _rank_checks(run, receipt, opening, archived):
    repairs = receipt.get("compiled_repairs", [])
    if len(repairs) != 1:
        return {"single_compiled_rank_repair": False}
    repair, = repairs
    folder = run / Path(repair["directory"]).name
    warrant, transition = repair["warrant"], repair["transition"]
    source_name = receipt["original"]["path"]
    checked = _try_json(folder / "observations.json") or {}
    before = _try_json(run / "coverage" / "observations.json") or {}
    execution = checked.get("receiver_execution", {})
    prior = before.get("receiver_execution", {})
    old_rows = {row["id"]: row for row in before.get("rows", [])}
    rows = {row["id"]: row for row in checked.get("rows", [])}
    row = warrant["row"]
    frozen = {name: sha((run / "observer" / name).read_bytes()) for name in receipt["observer_sha256"]}
    return {
        "single_compiled_rank_repair": _try_json(folder / "decision.json") == repair,
        "archived_source_to_frozen_observer": bool(
            opening.get("selected") and archived.get("selected")
            and archived["candidate"] == opening["candidate"] == warrant["source_sha256"]
            == transition["baseline"] == prior.get("source_sha256")
            == sha((run / "coverage" / source_name).read_bytes())
            and execution.get("observer_sha256") == prior.get("observer_sha256") == frozen
            == receipt["observer_sha256"]
            and execution.get("histories_sha256") == prior.get("histories_sha256")
            and transition["basis"] == transition["candidate_basis"] == warrant["behavior_basis"]),
        "current_entry_wins_checked_contrast": bool(
            warrant["type"] == "checked_event_relative_rank_binding"
            and warrant["selected_role"] == "current_entry"
            and warrant["alternatives"]["original_entry"]["boundaries"] == [0, 1]
            and warrant["alternatives"]["current_entry"]["boundaries"] == [3, 1]
            and {"return": warrant["alternatives"]["original_entry"]["return"]}
            == warrant["observed"] == old_rows[row]["observed"] == {"return": "high"}
            and {"return": warrant["alternatives"]["current_entry"]["return"]}
            == warrant["expected"] == rows[row]["observed"] == {"return": "low"}),
        "smallest_candidate_checked_and_retained": bool(
            repair["action"] == "observe_compiled_rank_operand" and repair["selected"] is True
            and transition["scope"] == [warrant["edit"]["method"]] == ["start_next"]
            and warrant["edit"]["operand"] == 1 and row in transition["gained"] and not transition["lost"]
            and set(warrant["protected"]) == {k for k, r in old_rows.items() if r["status"] == "passed"}
            <= {k for k, r in rows.items() if r["status"] == "passed"}
            and execution.get("source_sha256") == transition["candidate"] == warrant["candidate_sha256"]
            == sha((folder / source_name).read_bytes()) != prior.get("source_sha256")),
    }


def replay_case(case, corpus, out, *, fixture=None, current_policy=False):
    """Run the unmodified CLI route; return a companion receipt for its native boards."""
    from uroboros.harness import receiver_ast

    corpus, out = Path(corpus).resolve(), Path(out).resolve()
    if out.is_relative_to(corpus) or corpus.is_relative_to(out):
        raise ValueError("replay output must be separate from the original archive")
    closure = isinstance(case, ClosureCase)
    compiled_opening = closure and case.number == 80
    cli = None
    if not closure:
        manifest = _pinned(corpus / "manifest.json", MANIFEST_SHA)
        manifest_row, = (row for row in manifest["cases"] if row["index"] == case.number and row["slug"] == case.slug)
        cli = manifest_row["cli_args"]
    cut = PublicCut(corpus, case)
    dest = out / "run"
    cwd = out / "inputs"
    out.mkdir(parents=True)
    cwd.mkdir()
    old_brief, old_argv, argv = cut.stage(cwd, dest, cli)
    if case.number == 59 and fixture is None:
        fixture = orderbook_fixture((cwd / "brief.txt").read_text(encoding="utf-8"))
    callback = Prefix(cut, dest, fixture=fixture, bridge_frame=old_brief["interface"] if closure else None)
    exit_code = _run_cli(argv, _forbid if compiled_opening else callback, corpus, archival=not closure,
                         archived_ast=receiver_ast.ARCHIVED_VERSION if closure else None,
                         current_policy=current_policy)
    cut.retired = True
    receipt = _try_json(dest / "build.json") or {}
    seen = len(callback.used)
    stopped = callback.stopped
    next_path = attempt(seen + 1, "request.json") if stopped else None
    later_name = attempt(max(seen, 1 if callback.bridge else 0) + 1, "reply.txt")
    old_contract_path = cut.root / "raw/run/receiver_contract.json"
    # Comparison only. Do not seat this contract in the new build.
    if old_contract_path.is_file():
        cut.comparisons.add("run/receiver_contract.json")
        old_contract = cut.json("run/receiver_contract.json", comparison=True)
    else:
        old_contract = None
    old_boards = {name: cut.json(name, comparison=True) for name in case.comparisons
                  if (cut.root / "raw" / name).is_file()}
    if case.number == 45 and not seen:
        name = attempt(1, "decision.json")
        cut.comparisons.add(name)
        old_boards[name] = _projection(cut.json(name, comparison=True))
    old_next = None
    if stopped and next_path in cut.record["artifacts"] and (cut.root / "raw" / next_path).is_file():
        old_next = cut.json(next_path, comparison=True)
    new_next = _try_json(out / next_path) if next_path else None
    new_contract = _try_json(dest / "receiver_contract.json")
    historic_sem = (old_contract or {}).get("semantics", {})
    current_sem = (new_contract or {}).get("semantics", {})
    old_histories, new_histories = historic_sem.get("histories", []), current_sem.get("histories", [])
    # The original histories are an authority floor; new coverage may append or
    # re-render them, so compare the original public protocol and expectations.
    def history_key(history):
        return json.dumps([history.get("construct"), [{k: s[k] for k in ("method", "args", "kwargs", "expect") if k in s}
                                                       for s in history["steps"]]], sort_keys=True)

    checks = {
        "exact_original_frame": receipt.get("original") == old_brief,
        "ordinary_receiver_stage": receipt.get("stage") == "interface_check",
        "same_public_interface": bool(old_contract and new_contract) and
            old_contract["interface"]["signatures"] == new_contract["interface"]["signatures"],
        "original_histories_preserved": bool(old_histories) and
            {history_key(h) for h in old_histories} <= {history_key(h) for h in new_histories},
        "opening_protocol_attested": (
            receipt.get("compiled_opening", {}).get("action") == "observe_compiled_receiver_opening"
            if compiled_opening else bool(callback.bridge and callback.bridge.get("code") == "bridge:exact_compile")
            if closure else bool(callback.used and callback.used[0]["wire"]["same_reply_form"])
        ),
        "no_later_reply": {name for name in cut.reads if name.endswith("/reply.txt")} ==
             {attempt(n, "reply.txt") for n in range(1, (1 if closure and callback.bridge else seen) + 1)} and
            {p.relative_to(out).as_posix() for p in dest.glob("attempt_*/reply.txt")} ==
            {attempt(n, "reply.txt") for n in range(1, seen + 1)},
        "intentional_cut": bool(stopped and new_next == callback.withheld_wire and
                                any(r.get("detail") == STOP for r in receipt.get("residuals", []))),
    }
    next_form_changed = _form(new_next) != _form(old_next) if new_next and old_next else None
    # Assess the native choice, not just successful injection of the STOP sentinel.
    new_attempts = receipt.get("attempts", [])
    before_cut = new_attempts[seen - 1] if seen and len(new_attempts) >= seen else {}
    old_before_cut = callback.used[-1]["archived_decision"] if seen else {}
    successor = new_attempts[seen] if len(new_attempts) > seen else {}
    warrant = successor.get("construction", {}).get("warrant", {})
    if closure and case.number != 80:
        checks["first_archived_proposal_only"] = seen == 1
        checks["historical_candidate_recreated"] = before_cut.get("candidate") == old_before_cut.get("candidate")
    if case.number == 45:
        # No successor writer is needed when the controller itself checks the
        # operand edit. The first archived reply is still the only proposal.
        checks.pop("intentional_cut")
        checks["no_unneeded_writer_after_compiled_probe"] = not stopped and len(new_attempts) == 1
        checks.update(_rank_checks(dest, receipt, before_cut, old_before_cut))
    elif compiled_opening:
        checks.pop("intentional_cut")
        opening = receipt.get("compiled_opening", {})
        transition = opening.get("transition", {})
        warrant = opening.get("warrant", {})
        epoch = opening.get("semantic_decision", {}).get("epoch", {})
        candidate = dest / "compiled_opening" / old_brief["path"]
        checks["no_opening_reply_or_request"] = not (seen or stopped or callback.bridge or new_attempts)
        checks["source_authority_reaches_compiler"] = (
            warrant.get("prose_sha256") == sha(old_brief["prose"].encode())
            and warrant.get("interface_sha256") == sha(old_brief["interface"]["source"].encode())
            and warrant.get("source_sha256") == sha(old_brief["interface"]["starter"].encode())
            and warrant.get("open_cells") == []
        )
        checks["shared_transition_selects_compiled_source"] = bool(
            opening == _try_json(dest / "compiled_opening/decision.json") and opening.get("selected")
            and transition.get("gained") and not transition.get("lost")
            and transition.get("basis") == transition.get("candidate_basis") == warrant.get("behavior_basis")
            and candidate.is_file() and receipt.get("outcome") == "checked_histories"
            and sha(candidate.read_bytes()) == transition.get("candidate") == warrant.get("candidate_sha256")
            == receipt.get("selected_sha256") == epoch.get("incumbent", {}).get("source")
        )
    elif case.number == 80:
        bodies = (new_next or {}).get("format", {}).get("properties", {}).get("bodies", {})
        signatures = (new_contract or {}).get("interface", {}).get("signatures", {})
        refusal = warrant.get("refusal", {})
        checks["fixed_headers_before_reply"] = bool(
            next_form_changed and before_cut.get("code") == old_before_cut.get("code") == "interface:signature_change"
            and before_cut.get("next_action") == "construct_fixed_signatures"
            and "candidate" not in before_cut and before_cut.get("behavioral_observation", False) is None
            and warrant.get("type") == "fixed_signature_cells" and warrant.get("behavior_authority") is False
            and refusal.get("expected") == signatures.get("solve") == old_before_cut.get("detail")
            and refusal.get("offered") != refusal["expected"]
            and props(new_next) == {"bodies", "imports"} and bodies.get("additionalProperties") is False
            and set(bodies.get("properties", {})) == set(signatures) == set(successor["construction"]["scope"])
            and all(sig in user_text(new_next) for sig in signatures.values())
            and before_cut["baseline"] == successor["baseline"])
    elif closure and case.number == 59:
        checks["binding_prerequisite_reopens_only_producer"] = bool(
            next_form_changed and warrant.get("type") == "checked_binding_prerequisite"
            and warrant.get("site", {}).get("name") == "rest" and warrant.get("observed") == {"raises": "NameError"}
            and warrant.get("corroboration") and successor["construction"]["scope"] == ["add_order"]
            and props(new_next) == {"replacement"} and warrant.get("slot")
            and warrant["source_sha256"] == successor["baseline"] == before_cut["candidate"])
    elif case.number == 65:
        evidence = before_cut.get("semantic_decision", {}).get("evidence", {})
        checks["unchanged_behavior_does_not_replace_protected_incumbent"] = bool(
            old_before_cut.get("selected") and before_cut.get("selected") is False
            and evidence.get("reason") == "no_checked_improvement" and evidence.get("protected")
            and evidence.get("adopted") == successor.get("baseline") != old_before_cut.get("candidate"))
    elif case.number == 59:
        checks["prior_delivery_now_checks_reviewed_branch"] = bool(
            old_before_cut.get("next_action") == "deliver" and before_cut.get("next_action") == "check_open_coverage"
            and old_before_cut.get("candidate") == before_cut.get("candidate") == successor.get("baseline")
            and stopped and stopped["reason"] == "new_semantic_question"
            and successor.get("semantic_request", {}).get("action") == "repair")
    report = {
        "mode": "answer_withheld_replay", "live_model_initiation": False, "case": case.number,
        "controller_policy": "current" if current_policy else "historical",
        "original": {"run_id": cut.record["case"]["run_id"], "record_sha256": case.record_sha,
                     "original_argv": old_argv, "original_cli_args": old_argv[1:-2] if closure else cli,
                     "input_sources": list(cut.inputs),
                     **({} if closure else {"manifest_cli_args": cli, "manifest_sha256": MANIFEST_SHA})},
        "replay_argv": argv, "exposed_sha256": cut.reads, "comparison_only": cut.comparison_reads,
        "available_prefix_max": case.max_prefix, "proposal_prefix": callback.used,
        "opening_conversion": callback.bridge,
        "controlled_authoring_turns": callback.authored,
        "withheld": {"reply": later_name, "archived_reply_exists": later_name in cut.record["artifacts"],
                     "independent_evaluation": "not opened or provided"},
        "cut": stopped, "cli_exit": exit_code, "native_residuals": receipt.get("residuals", []),
        "next_request": {"path": next_path, "sha256": sha((out / next_path).read_bytes())} if new_next else None,
        "historical_comparison": {"boards": old_boards, "next_writer_form_changed": next_form_changed},
        "native_attempts": [_projection(row) for row in receipt.get("attempts", [])],
        "native_boards": {path.relative_to(out).as_posix(): sha(path.read_bytes())
                          for path in sorted(dest.rglob("*.json"))},
        "checks": checks,
    }
    write_json(out / "replay_summary.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receiver-handoffs", action="store_true", help="replay the ordinary construction fixes")
    parser.add_argument("--current-policy", action="store_true", help="compare with the current receiver evidence policy")
    parser.add_argument("--corpus", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="fresh output directory, outside the corpus")
    parser.add_argument("--case", type=int, choices=sorted(CASES), action="append")
    args = parser.parse_args(argv)
    out = args.out.resolve()
    cases, default = (CLOSURE_CASES, DEFAULT_CLOSURE) if args.receiver_handoffs else (CASES, DEFAULT_CORPUS)
    corpus = (args.corpus or default).resolve()
    if out.is_relative_to(corpus) or corpus.is_relative_to(out):
        parser.error("--out must be separate from --corpus")
    ids = dict.fromkeys(args.case or sorted(cases))
    if ids.keys() - cases.keys():
        parser.error("case does not belong to this replay suite")
    out.mkdir(parents=True)
    reports = {str(n): replay_case(cases[n], corpus, out / str(n), current_policy=args.current_policy) for n in ids}
    if args.receiver_handoffs and 59 in ids:
        reports["59-recipe"] = replay_case(CASES[59], DEFAULT_CORPUS, out / "59-recipe", current_policy=args.current_policy)
    write_json(out / "replay_summary.json", {"cases": reports})
    print(json.dumps({n: row["checks"] for n, row in reports.items()}, sort_keys=True))
    return int(not all(all(row["checks"].values()) for row in reports.values()))


if __name__ == "__main__":
    raise SystemExit(main())
