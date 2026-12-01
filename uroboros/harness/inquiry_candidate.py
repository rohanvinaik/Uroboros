"""Convert an observed source's exact function body to an unverified code proposal.

``select(unit, qualname, report, *, rejected=())`` is pure and returns
``{status: proposed|unavailable, reply, contract, provenance, residuals}``.
An open template may have one whole-body hole or only expression holes, without
choices. Expression proposals must match every fixed scaffold field exactly through
inquiry_slots.extract; they cannot replace the fixed body wholesale. Attested source
is validated against the current contract before recovering its original bindings.
The report must match the current unit/function basis and pass inquiry._knowledge.
Successful compile facts and returned execute facts in that basis and runtime
scope are candidates. A freshly validated construction warrant can also reuse an
unchanged compile fact from an earlier basis in the same runtime scope; its old
observation basis and current construction basis remain separate. Compilation
establishes syntax only: it supplies neither a
runtime observation nor a behavioral rule. Provenance records ``operation`` and
``observation_status``. The observed fact is unchanged; the construction remains
proposed until the ordinary line and admission checks pass.

The newest suitable current proposal wins, including later ordinary selections
that reuse a cached fact. Current observed/reused episodes order proposals without
changing the underlying observation's basis, provenance or stored position.
Exact source is parsed, never executed here. A compact execute fact supplies
its original definition only through a linked, re-rendered envelope and validated
observer representation. Provenance retains the definition, literal call,
representation and actual observation separately from the executed ``source``.
The envelope requires the exact fixed signature, including annotations. Legacy
raw observations keep their previous checks; the whole-body route takes the
fixed annotations and return declaration from the contract.
Nested definitions, classes, lambdas, decorators, imports and global/nonlocal are
unsupported. Current inquiry execution policy and ordinary fill remain mandatory.

Only local Name bindings outside the body's existing write scope are renamed,
bijectively into unused names already in that scope. Parameters, free/global
reads, attributes, constants and alias relationships remain unchanged. Experiment
assertions outside the definition and observed values are never made into tests.
Exact typed rejected replies are skipped. Every returned contract is an ordinary
unverified proposal; the caller must run the existing line and admission path.
No authority, premise, test, declaration or scope is widened by this bridge.

``feedback(candidate_result) -> dict`` projects a freshly computed ``select``
result to ``{standing: construction_only, status, residuals, guidance}``. Each
residual retains its named code and experiment identity and gains a plain-language
reason. Execution-policy explanations come from inquiry._feedback. This projection
contains no candidate body or correctness verdict. Malformed input yields named
``inquiry_candidate:feedback_invalid`` guidance. Callers must run select against
the current contract and rejected replies; stored feedback is never authority.
An execution-policy residual also carries freshly computed ``diagnostics`` from
inquiry.execution_diagnostics for that exact fact source. Feedback retains the
bounded sites/source identity/coverage and adds the existing remedy to each site.
This locates unsupported expressions without rewriting them or judging behavior.
The current execution policy includes direct bounded list.append, set.add and str.join;
the bridge grants no additional method permission and still uses ordinary fill.
"""

from __future__ import annotations

import ast
import copy

from uroboros.harness import contract as contracts
from uroboros.harness import (
    inquiry,
    inquiry_schema,
    inquiry_slots,
    observer_bindings,
    repair,
)


def _unavailable(code, residuals=(), **details):
    return {"status": "unavailable", "reply": None, "contract": None, "provenance": None,
            "residuals": [*residuals, {"code": code, **details}]}


def _frame(unit, qualname):
    verdict = contracts.contract_verdict(unit)
    if verdict != "ok":
        return "inquiry_candidate:contract_invalid", {"detail": verdict}
    node, kind, _ = contracts._find(unit, qualname)
    if kind != "function":
        return "inquiry_candidate:unknown_target", {}
    template = node.get("ast_template")
    if not isinstance(template, dict):
        return "inquiry_candidate:body_shape", {}
    holes = template.get("holes")
    if not isinstance(holes, dict) or len(holes) != 1 or template.get("choices"):
        return "inquiry_candidate:body_shape", {}
    hole, kind = next(iter(holes.items()))
    if kind != "body" or repair.candidate_key(template.get("code")) != repair.candidate_key({"$slot": hole}):
        return "inquiry_candidate:body_shape", {}
    if node.get("code") is not None:
        return "inquiry_candidate:already_filled", {}
    signature = template.get("signature")
    if contracts._signature_verdict(signature) != "ok":
        return "inquiry_candidate:signature_unfixed", {}
    scope = contracts._hole_scopes(unit, qualname).get(hole)
    if not isinstance(scope, dict):
        return "inquiry_candidate:scope_unavailable", {}
    args = contracts.ast_from_json(signature["args"], "arguments")[1]
    return "ready", {"node": node, "hole": hole, "signature": signature, "args": args, "scope": scope}


def _argument_key(arguments):
    copied = copy.deepcopy(arguments)
    for node in ast.walk(copied):
        if isinstance(node, ast.arg):
            node.annotation = None
            node.type_comment = None
    return ast.dump(copied, include_attributes=False)


def _body(source, target, frame):
    if len(source) > inquiry.MAX_SOURCE:
        return "inquiry_candidate:source_limit", None
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return "inquiry_candidate:source_syntax", None
    definitions = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if len(definitions) != 1 or not isinstance(definitions[0], ast.FunctionDef):
        return "inquiry_candidate:definition_shape", None
    definition = definitions[0]
    if definition.name != target:
        return "inquiry_candidate:target_mismatch", None
    if definition.decorator_list or getattr(definition, "type_params", ()):
        return "inquiry_candidate:definition_shape", None
    banned = (ast.ClassDef, ast.Lambda, ast.Global, ast.Nonlocal, ast.Import, ast.ImportFrom)
    for node in ast.walk(tree):
        if isinstance(node, banned) or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node is not definition:
            return "inquiry_candidate:binding_scope", None
    if _argument_key(definition.args) != _argument_key(frame["args"]):
        return "inquiry_candidate:signature_mismatch", None
    policy = inquiry.execution_policy(source)
    if policy != "admitted":
        return "inquiry_candidate:execution_policy:" + policy, None
    return "ready", definition.body


def _rename(body, frame):
    """One injective renaming within the function's sole supported binding scope."""
    nodes = [node for statement in body for node in ast.walk(statement)]
    names = {node.id for node in nodes if isinstance(node, ast.Name)}
    parameters = contracts._arg_names(frame["args"])
    scope = frame["scope"]
    local = list(dict.fromkeys(node.id for node in nodes
                               if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del))
                               and node.id not in parameters and node.id not in scope["write"]))
    available = sorted(set(scope["write"]) - names - parameters - set(scope["read"]) - set(scope["call"]))
    if len(available) < len(local):
        return "inquiry_candidate:local_capacity", None, {}
    mapping = dict(zip(local, available))

    class Rename(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in mapping:
                return ast.copy_location(ast.Name(id=mapping[node.id], ctx=node.ctx), node)
            return node

    return "ready", [Rename().visit(copy.deepcopy(statement)) for statement in body], mapping


def _candidate(unit, qualname, source, frame):
    code, body = _body(source, qualname.rsplit(".", 1)[-1], frame)
    if code != "ready":
        return code, None
    code, body, mapping = _rename(body, frame)
    if code != "ready":
        return code, None
    code, encoded = contracts.json_from_ast(body)
    if code != "ok":
        return "inquiry_candidate:body_encoding:" + code, None
    reply = {"holes": {frame["hole"]: encoded}}
    code, filled = contracts.fill(unit, qualname, reply)
    if code != "filled":
        return "inquiry_candidate:fill:" + code, None
    return "proposed", {"reply": reply, "contract": filled, "local_names": mapping}


def _constructed(unit, qualname, report, knowledge, exclusions):
    """Validate current construction warrants independently of observed fact bases."""
    rows = report.get("constructions", [])
    if not isinstance(rows, list) or len(rows) > inquiry.MAX_BUDGET:
        return _unavailable("inquiry_candidate:construction_invalid")
    facts = {fact["experiment"]: fact for fact in knowledge["facts"]}
    for row in reversed(rows):
        if not isinstance(row, dict) or set(row) != {"format", "basis", "scope", "experiment", "holes", "source", "representation", "local_names", "provenance"}:
            return _unavailable("inquiry_candidate:construction_invalid")
        if row["format"] != "uroboros.inquiry-construction/1" or row["basis"] != report["basis"] or row["scope"] != report["scope"]:
            return _unavailable("inquiry_candidate:construction_invalid")
        origin = row["provenance"]
        if (not isinstance(origin, dict) or set(origin) != {"transcript", "episode"}
                or type(origin["transcript"]) is not str or type(origin["episode"]) is not int
                or not 0 <= origin["episode"] < inquiry.MAX_BUDGET):
            return _unavailable("inquiry_candidate:construction_invalid")
        rendered = inquiry_slots.render(unit, qualname, row["holes"])
        if rendered["status"] != "rendered" or any(
            repair.candidate_key(row[key]) != repair.candidate_key(rendered.get(key, {}))
            for key in ("source", "representation", "local_names")
        ):
            return _unavailable("inquiry_candidate:construction_invalid")
        fact = facts.get(row["experiment"])
        if (fact is None or fact["operation"] != "compile" or fact["observation"]["status"] != "compiled"
                or fact["source"] != rendered["representation"]["rendered_source"]):
            return _unavailable("inquiry_candidate:construction_unobserved")
        if repair.candidate_key(rendered["reply"]) in exclusions:
            continue
        return {"status": "proposed", "reply": rendered["reply"], "contract": rendered["contract"],
                "provenance": {"kind": "inquiry_slots", "standing": "proposed", "function": qualname,
                               "basis": report["basis"], "scope": report["scope"], "runtime": copy.deepcopy(report["runtime"]),
                               "operation": "compile", "observation_status": "compiled", "experiment": row["experiment"],
                               "source": row["source"], "origin": copy.deepcopy(row["provenance"]),
                               "observation_basis": fact["basis"], "observation_origin": copy.deepcopy(fact.get("provenance")),
                               "assumption_refs": copy.deepcopy(fact["assumption_refs"]),
                               "construction": copy.deepcopy(row), "local_names": copy.deepcopy(row["local_names"])}, "residuals": []}
    return None


def _execution_definition(unit, qualname, report, fact):
    """Recover the original envelope, not a guessed slice of the observer program."""
    invalid = "inquiry_candidate:execution_origin_invalid"
    if fact["operation"] != "execute":
        return None
    origin = fact.get("provenance")
    receipt = fact.get("execution_origin")
    linked = [row for row in report.get("episodes", []) if isinstance(row, dict)
              and row.get("experiment") == fact["experiment"] and row.get("status") == "observed"]
    if ("execution_origin" not in fact and not linked
            and not (isinstance(origin, dict) and set(origin) == {"transcript", "episode"})):
        return None  # legacy raw experiment; never peel off a wrapper here
    if (not isinstance(origin, dict) or set(origin) != {"transcript", "episode"}
            or type(origin["transcript"]) is not str or not origin["transcript"]
            or type(origin["episode"]) is not int or not 0 <= origin["episode"] < inquiry.MAX_BUDGET):
        return invalid
    current = report.get("transcript")
    if current is not None and (type(current) is not str or not current):
        return invalid
    episode = None
    if linked or current == origin["transcript"]:
        if (len(linked) != 1 or type(linked[0].get("index")) is not int or linked[0]["index"] != origin["episode"]
                or current is not None and current != origin["transcript"]):
            return invalid
        episode = linked[0]
    if receipt is not None:
        value = receipt["selection"]  # _knowledge already checked the receipt digest
    elif episode is not None and current is None:
        # Older transcripts carry the origin through a check, not a fact receipt.
        checks = report["knowledge"]["checks"]
        if not any(check.get("reused") is False and check.get("provenance") == origin
                   and all(repair.candidate_key(check.get(key)) == repair.candidate_key(fact[key])
                           for key in ("experiment", "basis", "scope", "operation", "source", "observation", "assumption_refs"))
                   for check in checks):
            return invalid
        value = (episode.get("selection") or {}).get("value")
    else:
        return invalid
    if (not isinstance(value, dict) or set(value) != {"operation", "definition", "call", "claim", "revision_of"}
            or value["operation"] != "execute" or type(value["claim"]) is not str
            or value["revision_of"] is not None and type(value["revision_of"]) is not str):
        return invalid
    frame = inquiry_schema.frame(unit, qualname)
    rendered = inquiry_schema.render(frame, value)
    if rendered["status"] != "rendered":
        return invalid
    try:
        represented = observer_bindings.validate(unit, qualname, fact.get("representation"))
    except ValueError:
        return invalid
    if (rendered["source"] != represented["source"] or represented["rendered_source"] != fact["source"]
            or inquiry.execution_policy(fact["source"]) != "admitted"):
        return invalid
    if episode is not None:
        selection, request = episode.get("selection"), episode.get("request_representation")
        if (not isinstance(selection, dict) or selection.get("outcome") != "admitted"
                or not isinstance(request, dict) or repair.candidate_key(request.get("frame")) != repair.candidate_key(frame)
                or repair.candidate_key(selection.get("value")) != repair.candidate_key(value)
                or episode.get("source_rendering") != rendered or episode.get("representation") != represented
                or repair.candidate_key(episode.get("observation")) != repair.candidate_key(fact["observation"])):
            return invalid
    return {"definition": value["definition"], "call": value["call"], "representation": represented,
            "observation": copy.deepcopy(fact["observation"])}


def _selection_order(report, facts):
    """Order known facts by fresh observed/reused selections, then stored order."""
    episodes = report.get("episodes", [])
    if not isinstance(episodes, list) or len(episodes) > inquiry.MAX_BUDGET:
        raise ValueError("inquiry_candidate:episodes_invalid")
    basis = report["basis"]
    known = {fact["experiment"]: fact for fact in facts if fact["operation"] != "execute" or fact["basis"] == basis}
    selected = {}
    for episode in episodes:
        if not isinstance(episode, dict) or episode.get("status") not in {"observed", "reused"}:
            continue
        index, key = episode.get("index"), episode.get("experiment")
        if type(index) is not int or not 0 <= index < inquiry.MAX_BUDGET or type(key) is not str:
            continue
        fact = known.get(key)
        if fact is None or repair.candidate_key(episode.get("observation")) != repair.candidate_key(fact["observation"]):
            continue
        if ("execution_origin" in fact and episode["status"] == "reused"
                and repair.candidate_key(episode.get("origin")) != repair.candidate_key(fact["provenance"])):
            continue  # an unlinked cache hit cannot change the order of valid proposals
        fact_key = inquiry._fact_key(key, fact["operation"], fact["basis"])
        selected[fact_key] = max(index, selected.get(fact_key, -1))
    ranked = [(selected.get(inquiry._fact_key(fact["experiment"], fact["operation"], fact["basis"]), -1), index, fact)
              for index, fact in enumerate(facts)]
    return [(fact, episode) for episode, _, fact in sorted(ranked, reverse=True)]


def select(unit, qualname, report, *, rejected=()):
    """Return an exact source-derived fill proposal, or named unavailable evidence."""
    try:
        repair.candidate_key(unit)
        repair.candidate_key(report)
        if type(qualname) is not str or not qualname or not isinstance(rejected, (list, tuple)):
            return _unavailable("inquiry_candidate:input_invalid")
        exclusions = {repair.candidate_key(reply) for reply in rejected}
        code, frame = _frame(unit, qualname)
        slots = inquiry_slots.frame(unit, qualname) if code == "inquiry_candidate:body_shape" else None
        if slots is not None and slots["status"] == "ready" and all(kind == "expr" for kind in slots["holes"].values()):
            code, frame = "ready", {"slots": True}
        if code != "ready":
            return _unavailable(code, **frame)
        if not isinstance(report, dict) or not isinstance(report.get("runtime"), dict):
            return _unavailable("inquiry_candidate:report_invalid")
        runtime = report["runtime"]
        basis = inquiry._digest({"contract": unit, "function": qualname, "runtime": runtime})
        if report.get("basis") != basis:
            return _unavailable("inquiry_candidate:basis_changed")
        knowledge = inquiry._knowledge(report, basis, runtime, unit=unit, qualname=qualname)
        if isinstance(knowledge, str):
            return _unavailable(knowledge)
        constructed = _constructed(unit, qualname, report, knowledge, exclusions)
        if constructed is not None and constructed["status"] != "proposed":
            return constructed
        residuals = []
        for fact, selection_index in _selection_order(report, knowledge["facts"]):
            if constructed is not None:
                selected_origin = constructed["provenance"]["origin"]
                if selection_index <= selected_origin["episode"]:
                    return {**constructed, "residuals": residuals}
            evidence: dict = {"experiment": fact["experiment"]}
            if fact["basis"] != basis:
                residuals.append({"code": "inquiry_candidate:fact_basis_changed", **evidence})
                continue
            operation, status = fact["operation"], fact["observation"]["status"]
            if (operation, status) not in (("compile", "compiled"), ("execute", "returned")):
                code = "not_compiled" if operation == "compile" else "not_returned_execute"
                residuals.append({"code": "inquiry_candidate:" + code, **evidence})
                continue
            execution = _execution_definition(unit, qualname, report, fact)
            if isinstance(execution, str):
                return _unavailable(execution, residuals, **evidence)
            source = execution["definition"] if execution is not None else fact["source"]
            if frame.get("slots"):
                if execution is None and "representation" in fact:
                    source = observer_bindings.validate(unit, qualname, fact["representation"])["source"]
                candidate = inquiry_slots.extract(unit, qualname, source)
                code = "proposed" if candidate["status"] == "proposed" else candidate["code"]
            else:
                code, candidate = _candidate(unit, qualname, source, frame)
            if code != "proposed":
                if code.startswith("inquiry_candidate:execution_policy:"):
                    evidence["diagnostics"] = inquiry.execution_diagnostics(fact["source"])
                residuals.append({"code": code, **evidence})
                continue
            if repair.candidate_key(candidate["reply"]) in exclusions:
                residuals.append({"code": "inquiry_candidate:rejected", **evidence})
                continue
            return {"status": "proposed", "reply": candidate["reply"], "contract": candidate["contract"],
                    "provenance": {"kind": "inquiry_body", "standing": "proposed", "function": qualname,
                                   "operation": operation, "observation_status": status,
                                   "basis": basis, "scope": report["scope"], "runtime": copy.deepcopy(runtime),
                                   **evidence, **(execution or {}), "source": fact["source"], "origin": copy.deepcopy(fact.get("provenance")),
                                   "assumption_refs": copy.deepcopy(fact["assumption_refs"]),
                                   "local_names": candidate["local_names"]}, "residuals": residuals}
        return {**constructed, "residuals": residuals} if constructed is not None else _unavailable("inquiry_candidate:no_candidate", residuals)
    except (KeyError, TypeError, ValueError, RecursionError, AttributeError) as exc:
        return _unavailable("inquiry_candidate:input_invalid", error=type(exc).__name__)


def _construction_reason(code):
    """Explain the existing construction boundary without supplying an algorithm."""
    if code.startswith("inquiry_candidate:execution_policy:"):
        reason = inquiry._feedback({"status": "refused", "code": code.removeprefix("inquiry_candidate:execution_policy:")})
        return (
            f"{reason} This is the first policy refusal, not an exhaustive check of the body. "
            "The other body restrictions still apply: no imports, private names, f-strings, comprehensions or exception handlers; "
            "no attribute operations except direct list.append(value), set.add(value) and bounded str.join(iterable) with one positional argument; exceptions only through direct raise ValueError(...) "
            "with positional expression arguments, without a cause, keyword/starred arguments or separate constructor value."
        )
    reasons = {
        "binding_scope": "Use one target function without nested functions, classes, lambdas, imports, global or nonlocal declarations.",
        "definition_shape": "Supply exactly one synchronous target function without decorators or type parameters.",
        "target_mismatch": "Use the fixed target function name supplied by the current contract.",
        "signature_mismatch": "Keep the fixed parameter names, order, kinds and defaults; change only the function body.",
        "local_capacity": "Use fewer distinct local bindings so they can fit the current body's permitted write scope.",
        "source_limit": "Shorten the source to the stated inquiry source limit.",
        "source_syntax": "Correct the Python syntax before using the source as a function body.",
        "not_compiled": "Correct the compiler diagnostic; this source did not compile successfully.",
        "not_returned_execute": "This observation is not a successful compile or returned execute fact from which this bridge can construct a proposal.",
        "rejected": "Choose a different whole-body implementation; this exact typed reply is already excluded for the current contract.",
        "body_shape": "Use one open whole-body hole or the current fixed expression-hole scaffold, without choices. A whole-function replacement cannot overwrite fixed structure.",
        "already_filled": "The target is already filled; this bridge only proposes into an open body.",
        "basis_changed": "The report does not match the current contract and function; it cannot authorize a current construction.",
        "fact_basis_changed": "This fact belongs to another contract basis and cannot supply the current function's body.",
        "execution_origin_invalid": "The execute definition is not linked to this exact observer program and return. Use an attested current experiment; do not copy an unrelated return or supply source outside the definition.",
        "no_candidate": "No retained source currently supplies an available body proposal. Revise the source using the specific construction diagnostics above.",
        "feedback_invalid": "Construction feedback could not be read; no feasibility or behavior conclusion is available.",
    }
    short = code.removeprefix("inquiry_candidate:")
    if short.startswith("fill:bad_reply:scope:"):
        return "Use only the current hole's permitted names and calls; ordinary fill rejected a name outside that scope."
    if short.startswith("fill:"):
        return "Revise the body to satisfy the current contract's ordinary fill policy, scope, grammar and module checks."
    return reasons.get(short, "The current source cannot be used through this construction boundary; resolve the named limitation without changing the contract.")


def _diagnostic_feedback(report):
    """Validate the bounded diagnostic shape, then explain its existing named sites."""
    if not isinstance(report, dict) or set(report) != {"code", "source_sha256", "coverage", "diagnostics", "omitted"}:
        raise ValueError("invalid execution diagnostics")
    code, digest, coverage, sites, omitted = (report[key] for key in ("code", "source_sha256", "coverage", "diagnostics", "omitted"))
    if type(code) is not str or not code or digest is not None and (
        type(digest) is not str or len(digest) != 64 or any(character not in "0123456789abcdef" for character in digest)
    ):
        raise ValueError("invalid execution diagnostic identity")
    if not isinstance(sites, list) or len(sites) > 8 or coverage not in ("complete", "bounded", "preflight_only"):
        raise ValueError("invalid execution diagnostic coverage")
    if coverage == "preflight_only":
        if sites or omitted is not None:
            raise ValueError("invalid preflight coverage")
    elif type(omitted) is not int or omitted < 0 or (omitted > 0) != (coverage == "bounded"):
        raise ValueError("invalid omitted-site count")
    for site in sites:
        if not isinstance(site, dict) or set(site) != {"code", "node_type", "line", "column", "end_line", "end_column", "snippet", "snippet_status"}:
            raise ValueError("invalid diagnostic site")
        if any(type(site[key]) is not str or not site[key] for key in ("code", "node_type")):
            raise ValueError("invalid diagnostic code")
        for key in ("line", "end_line", "column", "end_column"):
            if site[key] is not None and (type(site[key]) is not int or site[key] < (1 if key.endswith("line") else 0)):
                raise ValueError("invalid diagnostic coordinate")
        snippet, status = site["snippet"], site["snippet_status"]
        if status == "exact":
            if type(snippet) is not str or len(snippet) > 256:
                raise ValueError("invalid diagnostic snippet")
        elif status not in ("unavailable", "omitted_size") or snippet is not None:
            raise ValueError("invalid omitted snippet")
        site["reason"] = inquiry._feedback({"status": "refused", "code": site["code"]})
    return report


def feedback(candidate_result):
    """Project a freshly selected candidate's diagnostics; never restore or judge it."""
    try:
        repair.candidate_key(candidate_result)
        if not isinstance(candidate_result, dict) or candidate_result.get("status") not in ("proposed", "unavailable"):
            raise ValueError("invalid candidate result")
        rows = candidate_result.get("residuals")
        if not isinstance(rows, list) or any(
            not isinstance(row, dict) or type(row.get("code")) is not str or not row["code"]
            or ("experiment" in row and type(row["experiment"]) is not str) for row in rows
        ):
            raise ValueError("invalid candidate residuals")
        residuals = [{**copy.deepcopy(row), "reason": _construction_reason(row["code"])} for row in rows]
        for row in residuals:
            if "diagnostics" in row:
                row["diagnostics"] = _diagnostic_feedback(row["diagnostics"])
        status = candidate_result["status"]
    except (KeyError, ValueError, TypeError, RecursionError):
        code = "inquiry_candidate:feedback_invalid"
        residuals, status = [{"code": code, "reason": _construction_reason(code)}], "unavailable"
    return {
        "standing": "construction_only", "status": status, "residuals": residuals,
        "guidance": "These checks concern whether retained source can fill the current construction. Compilation remains syntax evidence only. No behavioral contradiction, observer constraint or new exclusion follows from this guidance; every proposal still needs ordinary learning, line and admission checks.",
    }
