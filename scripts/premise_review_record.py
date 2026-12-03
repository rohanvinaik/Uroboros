"""Recompute the native ordinary premise review chain before indexing it.

The predecision projection has the verified request. Checked findings and
confirmation receipts belong to the outcome that produced them.
"""

import json
import posixpath

from uroboros.harness import build, confirmation, contract, local_calls, premises, premises_review


def _same(left, right):
    return json.dumps(left, ensure_ascii=False, allow_nan=False) == json.dumps(right, ensure_ascii=False, allow_nan=False)


def _require(condition, reason):
    if not condition:
        raise ValueError(f"ordinary premise review: {reason}")


def _copy(folder, leaf, value, read):
    path = folder / leaf
    if value:
        _require(path.is_file() and _same(read(path), value), f"missing or changed {leaf}")
    else:
        _require(not path.exists(), f"unexpected {leaf}")


def _capture_policy(provenance):
    package = provenance.get("basis_before", {}).get("packages", {}).get("uroboros", {})
    return package.get("ordinary_premise_review")


def _wire_has_policy(calls):
    for call in calls:
        if call.get("operation") != "build_confirm":
            continue
        for message in (call.get("request") or {}).get("payload", {}).get("messages", []):
            try:
                content = json.loads(message["content"])
            except (TypeError, ValueError, KeyError):
                continue
            if isinstance(content, dict) and "protocol" in content:
                return True
    return False


def _journals(raw, scope, files):
    if not scope.name:
        return []
    parent = raw / scope.with_name(scope.name + ".invocations")
    return [raw / name for name in files if (raw / name).parent.parent == parent and (raw / name).name == "invocation.json"]


def require_native_build(raw, files, roots, case, read):
    """A completed current build cannot lose its enclosing producer receipt."""
    if case["entrypoint"] != "build":
        return
    provenance = read(raw / case["provenance"])
    for scope in roots:
        if (scope / "build.json").as_posix() in files:
            continue
        calls_path = scope / "calls.json"
        wire_policy = calls_path.as_posix() in files and _wire_has_policy(read(raw / calls_path))
        if wire_policy or _capture_policy(provenance) == confirmation.ORDINARY_POLICY:
            completed = any(record.get("command") == "build" and record.get("status") == "exited" and record.get("exit_code") in (0, 1)
                            for record in map(read, _journals(raw, scope, files)))
            retained = any((scope / leaf).as_posix() in files for leaf in ("brief.json", "calls.json", "contract.json"))
            _require(not (completed and (wire_policy or retained or provenance.get("exit_code") == 0)),
                     "missing native build receipt")


def _native_input(raw, folder, original, files, case, read):
    """Bind a capture to the public input through the native invocation journal."""
    receipts = _journals(raw, folder.relative_to(raw), files)
    _require(len(receipts) == 1, "missing or ambiguous build invocation")
    record = read(receipts[0])
    options = record["options"]
    [binding] = [item for item in record["inputs"] if item["field"] == "input"]
    public = posixpath.normpath("inputs/" + options["input"])
    copy = receipts[0].parent / binding["copy"]
    _require(record["command"] == "build" and binding["status"] == "captured" and public in case["inputs"]
             and copy.relative_to(raw).as_posix() in files and files[public] == files[copy.relative_to(raw).as_posix()]
             and files[public]["sha256"] == binding["sha256"], "unbound public input")
    expected = {"path": options["path"], "prose": copy.read_text()} if options["path"] else read(copy)
    _require(_same(original, expected), "source differs from public input")


def _admitted(call, form, decode):
    value = call["value"]
    dispatch = call["records"]
    moves = [item for item in dispatch["records"] if item["admission"] == "admitted"]
    _require(len(moves) == 1 and dispatch["status"] == "admitted" and _same(dispatch["values"], {"answer": value})
             and _same(decode(moves[0]["content"], "premise review reply"), {"answer": value})
             and local_calls.matches(value, form), "reply differs from admitted wire")
    return value


def _walk(data, draft, decode):
    """Yield the replayed receipts, final confirmed draft and links to issued calls."""
    calls = data["calls"]
    indices = [i for i, call in enumerate(calls) if call["operation"] == "build_confirm"]
    _require(not indices or indices == list(range(indices[0], len(calls))), "unbound review call order")
    earlier = [call["identity"] for call in calls[:indices[0]] if "identity" in call] if indices else []
    reviews, confirmations, links = [], [], {}
    position, terminal = 0, None
    for name in contract.call_order(draft):
        compiled = premises.compile_premises(draft, name)
        if isinstance(compiled, str):
            terminal = build._residual(compiled, "the proposed premises did not compile", name)
            break
        prompt, form, required, scope_digest = build.ordinary_material(data, draft, compiled)
        action = None
        first = None
        for retry in (False, True):
            if position == len(indices):
                raise ValueError("ordinary premise review: missing issued review or recheck")
            i = indices[position]
            call = calls[i]
            position += 1
            linked = links.setdefault(i, {})
            if retry and "request" in call:
                links[first]["recheck"] = i
            expected = json.dumps(prompt, ensure_ascii=False)
            _require(call["function"] == name, "callable changed")
            if "request" in call:
                _require(local_calls.matches_request(call, expected, form) and call["request"]["slots"][0]["form"] == form,
                         "issued messages or reply form changed")
            terminal = build.call_failure(call, "build_confirm", name)
            if terminal is not None:
                break
            identity = call["identity"]
            _require("request" in call and call["request"]["payload"]["model"] == identity["model"] == call["records"]["model"],
                     "review call model differs from wire")
            value = _admitted(call, form, decode)
            terminal = build.independence_failure([compiled["authored"], *earlier], identity, name)
            if terminal is not None:
                break
            earlier.append(identity)
            action, grounding = confirmation.ordinary_decision(prompt["sheet"], value, required, retry=retry)
            linked["review"] = len(reviews)
            reviews.append(build._premise_review_row(name, call, prompt, action, grounding))
            if action == "recheck":
                if grounding is None:
                    raise ValueError("ordinary premise review: missing recheck evidence")
                first = i
                prompt = confirmation.recheck(prompt, grounding)
                continue
            if action == "confirm":
                attribution = "independent local comparison with supplied intent"
                status, draft = premises.confirm(draft, name, attribution, identity)
                restatement = premises.restatement(compiled)
                receipt = build._review_receipt(call, restatement, premises_review.view(compiled))
                if scope_digest is not None:
                    receipt["authored_scope_and_tests_sha256"] = scope_digest
                linked["confirmation"] = len(confirmations)
                confirmations.append({"function": name, "outcome": status, "identity": identity, "restatement": restatement,
                                      "reason": call["value"]["reason"], "review": receipt})
                if status != "confirmed":
                    terminal = build._residual(status, "premise confirmation was not admitted", name)
            else:
                terminal = build.ordinary_refusal(action, name, value, grounding, required)
            break
        if action != "confirm" or terminal is not None:
            break
    _require(position == len(indices), "unexpected review after a terminal decision")
    return reviews, confirmations, draft, links, terminal


def _check_transition(path, data, terminal, confirmations, confirmed, read):
    finalized = data.get("finalized")
    stage = data.get("stage")
    if terminal is not None:
        _require(stage == "confirmation" and data.get("outcome") == "refused" and _same(data.get("residuals"), [terminal])
                 and finalized is None and data.get("line") is None and data.get("project") is None
                 and not any((path / leaf).exists() for leaf in ("finalized.json", "contract.json", "project", "line")),
                 "terminal refusal differs from the checked decision")
        return
    names = contract.call_order(confirmed)
    _require(stage in {"finalization", "semantic", "line", "project"} and isinstance(finalized, dict) and bool(names)
             and len(confirmations) == len(names) and all(premises.state(confirmed, name) == "known" for name in names),
             "continuation differs from complete review")
    _copy(path, "finalized.json", finalized, read)
    final_path = path / "contract.json"
    if stage in {"line", "project"}:
        _require(finalized.get("outcome") == "written" and final_path.is_file(), "missing construction contract")
    if final_path.is_file():
        unit = read(final_path)
        for name in names:
            actual = premises.compile_premises(unit, name)
            reviewed = premises.compile_premises(confirmed, name)
            _require(isinstance(actual, dict) and isinstance(reviewed, dict)
                     and premises.state(unit, name) == "known" and _same(actual["confirmation"], reviewed["confirmation"]),
                     "construction contract lost reviewed authority")


def verify(raw, folder, data, files, case, read, decode):
    """Validate the current protocol and return only established evidence links."""
    path = raw / folder
    try:
        policy = data.get("premise_review_protocol")
        provenance = read(raw / case["provenance"])
        draft_result = data.get("draft") or {}
        native = (_capture_policy(provenance) == confirmation.ORDINARY_POLICY
                  and folder.as_posix() in case["execution_roots"] and case["entrypoint"] == "build"
                  and data.get("stage") in {"confirmation", "finalization", "semantic", "line", "project"}
                  and "interface" not in (data.get("original") or {}))
        calls_path = folder / "calls.json"
        wire_policy = (_wire_has_policy(data.get("calls", []))
                       or calls_path.as_posix() in files and _wire_has_policy(read(raw / calls_path)))
        if not (native or policy is not None or wire_policy):
            return {}
        _require(policy == confirmation.ORDINARY_POLICY, "missing or unknown protocol")
        original, spec = data["original"], data["spec"]
        _require(_same(original, read(path / "brief.json")), "brief differs from build source")
        if native:
            _native_input(raw, path, original, files, case, read)
        if "prose" in original:
            _require(spec["path"] == original["path"] and all(item["prose"] in original["prose"] for item in spec["functions"]),
                     "reviewed frame is absent from the source")
        else:
            _require(_same(spec, {key: value for key, value in original.items() if key not in {"authored", "semantic", "form"}}),
                     "supplied declaration changed")
        _copy(path, "draft.json", draft_result, read)
        _copy(path, "calls.json", data["calls"], read)
        reviews, confirmations, confirmed, links, terminal = _walk(data, draft_result["contract"], decode)
        _require(_same(reviews, data.get("premise_reviews", [])) and _same(confirmations, data["confirmations"]),
                 "missing or changed review or confirmation receipt")
        _copy(path, "confirmation-reviews.json", reviews, read)
        _copy(path, "confirmations.json", confirmations, read)
        _copy(path, "confirmed.json", confirmed if any(row["outcome"] == "confirmed" for row in confirmations) else None, read)
        _check_transition(path, data, terminal, confirmations, confirmed, read)
        return links
    except (KeyError, IndexError, TypeError, AttributeError, StopIteration) as exc:
        raise ValueError("malformed ordinary premise review evidence") from exc
