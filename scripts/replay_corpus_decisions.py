"""Answer-withheld replay of selected public decisions in the original full v3 corpus.

Use ``uv run python scripts/replay_corpus_decisions.py --out /tmp/NEW``. By default
this uses the indexed repository archive; --corpus can point to the same original
bundle in a workbench. All generated boards are native build files under --out.
Only the original CLI's input and output locations are relocated. The callback
replays public writer proposals, not the old controller's findings or a grader.
A timeout at the first unavailable reply is an intentional cut, not a live
transport fault. No held-out delivery claim is made.
"""

import argparse
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
from unittest.mock import patch

if __package__:
    from .replay_receiver_moves import STOP, props, user_text, _relocate_request
else:
    from replay_receiver_moves import STOP, props, user_text, _relocate_request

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
        self.root = Path(corpus).resolve() / "runs" / case.slug
        self.record = _pinned(self.root / "record.json", case.record_sha)
        meta = self.record["case"]
        if (self.record["format"], meta["mode"], meta["entrypoint"], meta["run_id"]) != (
            "uroboros-run-record-v3", "live", "build", f"{CORPUS_NAME}:{case.slug}"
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
        try:
            provenance = self.json("invocation.json")
        except FileNotFoundError:
            provenance = None
        if provenance is not None and provenance["argv"][1:-2] != cli:
            raise ValueError("original invocation differs from pinned manifest")
        # --path is a logical output module, even when its spelling equals
        # --starter. Only the positional brief and file-reading flags move.
        read_positions = {3} | {i + 1 for i, flag in enumerate(cli)
                                if flag in {"--interface", "--starter", "--behavior-test"}}
        argv = [str(cwd / item) if i in read_positions else item for i, item in enumerate(cli)]
        argv += ["--out", str(dest)]
        return original, provenance and provenance["argv"], argv


def _form(wire):
    """Ignore prompt prose/order and budgets for the legal reply form comparison."""
    return wire.get("format"), wire.get("model")


def _projection(row):
    keys = ("baseline", "candidate", "code", "selected", "next_action", "repeated", "detail")
    return {k: row[k] for k in keys if k in row}


class Prefix:
    """Transport of recorded proposals; read the next proposal only if still applicable."""

    def __init__(self, cut, run, *, fixture=None):
        self.cut, self.run, self.fixture = cut, run, fixture
        self.used, self.authored = [], []
        self.stopped = self.withheld_wire = None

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
            if not _compatible_predecessor(previous, self.used[-1]["archived_decision"]):
                self.stop(n, payload, "changed_predecessor")
        archived_wire = self.cut.json(attempt(n, "request.json"))
        # The archived writer reply does not answer a changed scoped request.
        # QoS changes and additive diagnostics do not change the legal form.
        if _form(payload) != _form(archived_wire):
            self.stop(n, payload, "changed_reply_form")
        old = self.cut.json(attempt(n, "decision.json"))
        raw = self.cut.read(attempt(n, "reply.txt"))
        self.used.append({"attempt": n, "reply_sha256": sha(raw), "archived_telemetry": old["telemetry"],
                          "wire": self._compare_wire(payload, archived_wire, old), "archived_decision": _projection(old),
                          "archived_observation_basis": old.get("transition"), "archived_gain": old.get("gained", [])})
        return raw.decode("utf-8"), deepcopy(old["telemetry"])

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


def _orderbook_proposal(prose):
    """A bounded sell-side contrast derived from requirements 5–10 and 14."""
    lines = prose.splitlines()

    def cite(*numbers):
        return [{"line": n, "text": lines[n - 1]} for n in numbers]

    def call(name, prior, method, args, result=None):
        return {"id": name, "requires": [prior] if prior else [], "method": method,
                "args": [{"literal": value} for value in args],
                **({"expect": {"return": result}} if result is not None else {})}

    experiment = "sell_across_bids"
    actions = [
        call("low", None, "add_order", ["low", "buy", 101, 2], []),
        call("high", "low", "add_order", ["high", "buy", 104, 3], []),
        call("middle", "high", "add_order", ["middle", "buy", 102, 3], []),
        call("sell", "middle", "add_order", ["s", "sell", 101, 4],
             [["high", "s", 104, 3], ["middle", "s", 102, 1]]),
        call("quote", "sell", "best_bid", []),
    ]
    relation = "quote_uses_remaining_bid"

    def eq(ref):
        return {"op": "eq", "args": [{"ref": "quote"}, {"ref": ref}]}

    return {
        "contract": {"format": "semantic.contract/1", "id": experiment,
                     "roles": {name: {"sort": "int", "domain": domain} for name, domain in
                               [("remaining_bid", [102]), ("exhausted_bid", [104]), ("quote", [102, 104])]},
                     "definitions": {}, "obligations": [{"id": relation, "predicate": eq("remaining_bid")}]},
        "policy": {"format": "semantic.policy/1", "sites": [
            {"id": "keep_exhausted_bid", "operator": "replace_relation", "owner": "obligation",
             "name": relation, "path": [], "alternatives": [eq("exhausted_bid")]},
        ]},
        "probes": [],
        "experiments": [{"id": experiment, "roles": ["remaining_bid", "exhausted_bid"],
                         "output": "quote", "actions": actions, "observe": "quote"}],
        "citations": {"obligations": {relation: cite(8, 9, 10, 14)}, "definitions": {}, "probes": {},
                      "experiments": {experiment: {"actions": {
                          **{name: cite(5, 7, 10) for name in ("low", "high", "middle")},
                          "sell": cite(5, 8, 9, 10), "quote": cite(14),
                      }}}},
    }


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
    # Read the branch independently: best bid first, trade at the resting price;
    # 104 is exhausted and the bid at 102 retains two, so the next quote is 102.
    if [(s["method"], s["args"]) for s in steps] != [
        ("add_order", ["low", "buy", 101, 2]), ("add_order", ["high", "buy", 104, 3]),
        ("add_order", ["middle", "buy", 102, 3]), ("add_order", ["s", "sell", 101, 4]), ("best_bid", []),
    ] or [s.get("expect") for s in steps] != [
        {"return": []}, {"return": []}, {"return": []},
        {"return": [["high", "s", 104, 3], ["middle", "s", 102, 1]]}, None,
    ]:
        return False
    return (probe["execution"]["point"] == 4 and bool(sheet.get("coverage_witnesses"))
            and any(row["probe"] == probe["id"] and row["target"] == [102]
                    and [104] in row["rivals"].values() for row in sheet["grounding"]["comparisons"]))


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
            role, answer = "author", {"decision": "propose", "semantic": _orderbook_proposal(prose)}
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


def _run_cli(argv, callback, archive_root):
    from uroboros.harness import build, contract, model

    native = build.build

    def injected(*args, **kwargs):
        return native(*args, **kwargs, chat=callback)

    def guarded_open(file, *args, **kwargs):
        if not isinstance(file, int):
            path = Path(file).resolve()
            if path.is_relative_to(archive_root) or path.name == "orderbook-sweep.semantic.json":
                raise InferenceForbidden(f"controller attempted to read a non-staged replay input: {path}")
        return _DISK_OPEN(file, *args, **kwargs)

    # These are in-process guards around the trusted controller. Public Python
    # proposals still run only through the ordinary build's candidate sandbox.
    with (patch.object(build, "build", injected), patch.object(model, "chat", _forbid),
          patch.object(model, "_post", _forbid), patch.object(model, "_post_stream", _forbid),
          patch("socket.create_connection", _forbid), patch("socket.socket.connect", _forbid),
          patch("socket.socket.connect_ex", _forbid), patch("socket.socket.sendto", _forbid),
          patch("io.open", guarded_open), patch("builtins.open", guarded_open)):
        return contract.main(argv)


def _try_json(path):
    return json.loads(path.read_bytes()) if path.is_file() else None


def replay_case(case, corpus, out, *, fixture=None):
    """Run the unmodified CLI route; return a companion receipt for its native boards."""
    corpus, out = Path(corpus).resolve(), Path(out).resolve()
    if out.is_relative_to(corpus) or corpus.is_relative_to(out):
        raise ValueError("replay output must be separate from the original archive")
    manifest = _pinned(corpus / "manifest.json", MANIFEST_SHA)
    manifest_row, = (row for row in manifest["cases"] if row["index"] == case.number and row["slug"] == case.slug)
    cut = PublicCut(corpus, case)
    dest = out / "run"
    cwd = out / "inputs"
    out.mkdir(parents=True)
    cwd.mkdir()
    old_brief, old_argv, argv = cut.stage(cwd, dest, manifest_row["cli_args"])
    if case.number == 59 and fixture is None:
        fixture = orderbook_fixture((cwd / "brief.txt").read_text(encoding="utf-8"))
    callback = Prefix(cut, dest, fixture=fixture)
    exit_code = _run_cli(argv, callback, corpus)
    cut.retired = True
    receipt = _try_json(dest / "build.json") or {}
    seen = len(callback.used)
    stopped = callback.stopped
    next_path = attempt(seen + 1, "request.json") if stopped else None
    later_name = attempt(seen + 1, "reply.txt")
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
        "original_opening_reply_form": bool(callback.used and callback.used[0]["wire"]["same_reply_form"]),
        "no_later_reply": {name for name in cut.reads if name.endswith("/reply.txt")} ==
            {attempt(n, "reply.txt") for n in range(1, seen + 1)} and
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
    if case.number == 45:
        historic = old_boards.get("run/receiver_inquiry.json", {})
        checks["selected_source_gets_checked_relation_form"] = bool(
            old_before_cut.get("selected") and next_form_changed
            and warrant.get("type") == "checked_receiver_relation"
            and historic.get("source_sha256") == old_before_cut.get("candidate")
            == before_cut.get("candidate") == successor.get("baseline") == warrant.get("source_sha256"))
    elif case.number == 65:
        evidence = before_cut.get("semantic_decision", {}).get("evidence", {})
        checks["unchanged_behavior_does_not_replace_protected_incumbent"] = bool(
            old_before_cut.get("selected") and before_cut.get("selected") is False
            and evidence.get("reason") == "no_checked_improvement" and evidence.get("protected")
            and evidence.get("adopted") == successor.get("baseline") != old_before_cut.get("candidate"))
    elif case.number == 80:
        checks["same_refusal_changes_legal_form_not_behavior"] = bool(
            next_form_changed and old_before_cut.get("code") == before_cut.get("code") == "interface:body_ast"
            and old_before_cut.get("detail") == before_cut.get("detail")
            and before_cut.get("next_action") == "construct_module_binding"
            and warrant.get("type") == "checked_construction_form" and warrant.get("behavior_authority") is False)
    elif case.number == 59:
        checks["prior_delivery_now_checks_reviewed_branch"] = bool(
            old_before_cut.get("next_action") == "deliver" and before_cut.get("next_action") == "check_open_coverage"
            and old_before_cut.get("candidate") == before_cut.get("candidate") == successor.get("baseline")
            and stopped and stopped["reason"] == "new_semantic_question"
            and successor.get("semantic_request", {}).get("action") == "repair")
    report = {
        "mode": "answer_withheld_replay", "live_model_initiation": False, "case": case.number,
        "original": {"run_id": cut.record["case"]["run_id"], "record_sha256": case.record_sha,
                     "original_argv": old_argv, "manifest_cli_args": manifest_row["cli_args"],
                     "input_sources": list(cut.inputs), "manifest_sha256": MANIFEST_SHA},
        "replay_argv": argv, "exposed_sha256": cut.reads, "comparison_only": cut.comparison_reads,
        "available_prefix_max": case.max_prefix, "proposal_prefix": callback.used,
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
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--out", type=Path, required=True, help="fresh output directory, outside the corpus")
    parser.add_argument("--case", type=int, choices=sorted(CASES), action="append")
    args = parser.parse_args(argv)
    out = args.out.resolve()
    corpus = args.corpus.resolve()
    if out.is_relative_to(corpus) or corpus.is_relative_to(out):
        parser.error("--out must be separate from --corpus")
    out.mkdir(parents=True)
    ids = dict.fromkeys(args.case or sorted(CASES))
    reports = {n: replay_case(CASES[n], corpus, out / str(n)) for n in ids}
    write_json(out / "replay_summary.json", {"cases": reports})
    print(json.dumps({n: row["checks"] for n, row in reports.items()}, sort_keys=True))
    return int(not all(all(row["checks"].values()) for row in reports.values()))


if __name__ == "__main__":
    raise SystemExit(main())
