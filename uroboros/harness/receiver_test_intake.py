"""Read a bounded literal unittest protocol as native receiver evidence.

Supplied assertions retain Python's comparison semantics. The ordinary
observer runs the original test suite and may separately observe the public
calls from an extracted prefix. Only singleton identity adds a typed expected
return. Unknown test constructs remain in the original executable suite.
"""

import ast
import builtins
import hashlib
import json
from pathlib import Path

from . import (
    method_construction,
    receiver_inquiry,
    receiver_progress,
    state_contract,
    test_repair_evidence,
)

FORMAT = "receiver_test_intake/1"
MESSAGE = ("Supplied unittest predicates and public calls. The original tests are checked separately. "
           "Treat equality, truthiness and exception-class assertions on their stated terms.\n")
TRIAL_MESSAGE = ("Recheck this supplied assertion with a local trial at its public call. "
                 "The failed comparison identifies a site to try. Preserve prior outcomes.\n")
TRIAL = "checked_native_test_trial"
_ASSERTIONS = {
    "assertEqual": ("equal", 2), "assertNotEqual": ("unequal", 2),
    "assertTrue": ("truthy", 1), "assertFalse": ("falsy", 1),
    "assertIsNone": ("is", 1), "assertIsNotNone": ("is_not", 1),
    "assertIs": ("is", 2), "assertIsNot": ("is_not", 2),
}
_MAX_BYTES, _MAX_STEPS = 60_000, 192


def _literal(node):
    if not test_repair_evidence._literal(node):
        raise ValueError("nonliteral test argument")
    return state_contract._value(ast.literal_eval(node), depth=8)


def _args(call):
    if any(keyword.arg is None for keyword in call.keywords):
        raise ValueError("expanded test arguments")
    return {"args": [_literal(arg) for arg in call.args],
            "kwargs": {keyword.arg: _literal(keyword.value) for keyword in call.keywords}}


def _name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        return node.value.id + "." + node.attr
    return None


def _span(node, source):
    return {"line": node.lineno, "end_line": node.end_lineno, "text": ast.get_source_segment(source, node)}


def _public(call, holders, methods):
    if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute) or call.func.attr not in methods:
        return None
    holder = _name(call.func.value)
    if holder not in holders or call.func.attr.startswith("_"):
        return None
    return holder, {"method": call.func.attr, **_args(call)}


def _main_guard(node):
    return (isinstance(node, ast.If) and ast.unparse(node.test) in {"__name__ == '__main__'", "__name__ == \"__main__\""}
            and not node.orelse)


def _imports(tree, module, class_name):
    receivers, bases, occupied = set(), set(), set()
    for node in tree.body:
        if isinstance(node, ast.ClassDef) or _main_guard(node):
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and type(node.value.value) is str:
            continue
        if not isinstance(node, (ast.Import, ast.ImportFrom)) or isinstance(node, ast.ImportFrom) and node.level:
            return set(), set(), set()
        for alias in node.names:
            name = alias.asname or alias.name.split(".")[0]
            if name in occupied or name == "*":
                return set(), set(), set()
            occupied.add(name)
            if isinstance(node, ast.ImportFrom) and node.module == module and alias.name == class_name:
                receivers.add(name)
            elif isinstance(node, ast.Import) and alias.name == "unittest":
                bases.add(name + ".TestCase")
            elif isinstance(node, ast.ImportFrom) and node.module == "unittest" and alias.name == "TestCase":
                bases.add(name)
            else:
                return set(), set(), set()
    names = [node.name for node in tree.body if isinstance(node, ast.ClassDef)]
    if len(names) != len(set(names)) or occupied & set(names):
        return set(), set(), set()
    return receivers, bases, occupied | set(names)


def _assignment(statement):
    if isinstance(statement, ast.Assign) and len(statement.targets) == 1:
        return _name(statement.targets[0]), statement.value
    return None, None


def _predicate(call, receiver, holders, values, methods):
    if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute)
            or _name(call.func.value) != receiver or call.keywords or call.func.attr not in _ASSERTIONS):
        return None
    operator, count = _ASSERTIONS[call.func.attr]
    if len(call.args) != count:
        return None
    for index in range(count):
        argument = call.args[index]
        named = values.get(_name(argument))
        bound = None if named else _public(argument, holders, methods)
        if named is None and bound is None:
            continue
        value = _literal(call.args[1 - index]) if count == 2 else None
        if operator in {"is", "is_not"} and value is not None and type(value) is not bool:
            return None
        predicate = {"relation": operator, "assertion": call.func.attr, "actual_side": index}
        if count == 2 or call.func.attr in {"assertIsNone", "assertIsNotNone"}:
            predicate["literal"] = value
        return named, bound, predicate
    return None


def _exception(statement, receiver, holders, methods, shadowed):
    if not isinstance(statement, ast.With) or len(statement.items) != 1 or len(statement.body) != 1:
        return None
    item, = statement.items
    call = item.context_expr
    if (item.optional_vars is not None or not isinstance(call, ast.Call) or len(call.args) != 1 or call.keywords
            or _name(call.func) != receiver + ".assertRaises" or not isinstance(statement.body[0], ast.Expr)):
        return None
    name = _name(call.args[0])
    cls = getattr(builtins, name, None) if name and name not in shadowed else None
    if not isinstance(cls, type) or not issubclass(cls, BaseException):
        return None
    bound = _public(statement.body[0].value, holders, methods)
    return (bound, {"relation": "exception_instance", "assertion": "assertRaises", "class": name}) if bound else None


def _method(test, fixture, receivers, methods, origin, source, global_names):
    receiver = test.args.args[0].arg
    holders, captured = {}, {}
    points = 0
    unsupported = None
    active = None
    assigned = {node.id for node in ast.walk(test) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)}
    if fixture:
        subject, call, statement = fixture
        active = receiver + subject
        holders[active] = {"construct": _args(call), "constructor": _span(statement, source), "steps": []}
    for statement in test.body:
        if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant) and type(statement.value.value) is str:
            continue
        target, value = _assignment(statement)
        point = {"site": _span(statement, source)}
        if isinstance(statement, ast.Expr):
            value = statement.value
        try:
            if (target and "." not in target and target not in global_names and target != receiver
                    and target not in holders and target not in captured and isinstance(value, ast.Call)
                    and _name(value.func) in receivers):
                holders[target] = {"construct": _args(value), "constructor": point["site"], "steps": []}
                active = target
                continue
            assertion = _predicate(value, receiver, holders, captured, methods)
            raised = _exception(statement, receiver, holders, methods, global_names | assigned)
            if assertion:
                captured_point, bound, predicate = assertion
                if captured_point is not None:
                    if "predicate" in captured_point or captured_point["position"] != points - 1:
                        raise ValueError("captured result is no longer known to be the snapshot at the call")
                    captured_point.update(predicate=predicate, assertion_site=point["site"])
                    continue
                point["predicate"] = predicate
            elif raised:
                bound, point["predicate"] = raised
            else:
                bound = _public(value, holders, methods)
            if bound is None or target is not None and (target in holders or target in captured or "." in target):
                raise ValueError("unsupported statement")
        except (ValueError, TypeError, RecursionError):
            unsupported = point["site"]
            break
        holder, step = bound
        # A distinct fixture can be composed only in a contiguous block.
        if holder != active:
            unsupported = point["site"]
            break
        point.update(call=step, position=points)
        holders[holder]["steps"].append(point)
        if target:
            captured[target] = point
        points += 1
    return [{**origin, **case, **({"unread_from": unsupported} if unsupported else {})} for case in holders.values()
            if any(point.get("predicate") for point in case["steps"])]


def _plain_method(method):
    args = method.args
    return (not method.decorator_list and len(args.args) == 1 and not
            (args.posonlyargs or args.vararg or args.kwonlyargs or args.kwarg or args.defaults)
            and args.args[0].annotation is None
            and (method.returns is None or isinstance(method.returns, ast.Constant) and method.returns.value is None))


def _file(filename, source, module, class_name, methods):
    tree = ast.parse(source)
    receivers, bases, shadowed = _imports(tree, module, class_name)
    if not receivers or not bases:
        return []
    digest = hashlib.sha256(source.encode()).hexdigest()
    witnesses = []
    for cls in (node for node in tree.body if isinstance(node, ast.ClassDef)):
        if (len(cls.bases) != 1 or _name(cls.bases[0]) not in bases or cls.keywords or cls.decorator_list
                or any(not isinstance(node, ast.FunctionDef) and not _doc(node) for node in cls.body)):
            return []
        functions = [node for node in cls.body if isinstance(node, ast.FunctionDef)]
        names = {node.name for node in functions}
        if (len(names) != len(functions) or any(not _plain_method(node) for node in functions)
                or any(not (name.startswith("test") or name == "setUp") for name in names)):
            return []
        fixture = None
        if setup := next((node for node in functions if node.name == "setUp"), None):
            subject, call = _assignment(setup.body[0])
            if (not _plain_method(setup) or len(setup.body) != 1 or subject is None
                    or not subject.startswith(setup.args.args[0].arg + ".")
                    or not isinstance(call, ast.Call) or _name(call.func) not in receivers):
                continue
            fixture = ("." + subject.split(".")[1], call, setup.body[0])
        for test in (node for node in functions if node.name.startswith("test")):
            origin = {"file": filename, "sha256": digest, "test": cls.name + "." + test.name,
                      "test_id": f"test:{filename}:1:supplied_{filename.removesuffix('.py')}.{cls.name}.{test.name}"}
            witnesses.extend(_method(test, fixture, receivers, methods, origin, source, shadowed))
    return witnesses


def _doc(node):
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and type(node.value.value) is str


def _prefixes(semantics):
    entries, expected = [], {}
    for history in semantics["histories"]:
        source = {"construct": history["construct"], "construct_source": history["construct_source"]} if "construct" in history else {}
        entries.append({**source, "steps": [(receiver_inquiry._plain(step), step.get("source")) for step in history["steps"]]})
        calls = [json.dumps(history.get("construct", {"args": [], "kwargs": {}}))]
        for step in history["steps"]:
            calls.append(json.dumps(state_contract.step_identity(step, include_event=False)))
            if "expect" in step:
                expected[tuple(calls)] = step["expect"]
    return entries, expected


def _novel(calls, site, expected):
    prior = expected.get(tuple(calls))
    predicate = site.get("predicate")
    if predicate is None:
        return False
    return prior is None or holds(predicate, prior) is not True


def prepare(spec, shape, semantics, *, norms=None):
    """Read authored public schedules and lower only observable, legal prefixes."""
    frame = spec["interface"]
    tests = frame.get("tests", {})
    additive = semantics["code"] == "state_contract:ready" and bool(norms and norms["clauses"])
    if (not (additive or semantics["code"] in {"state_contract:no_evidence", "state_contract:no_cross_call_observation"})
            or not tests or sum(len(source.encode()) for source in tests.values()) > _MAX_BYTES):
        return None
    method_names = shape["signatures"]
    methods = {name: state_contract._signature(name, header) for name, header in method_names.items()}
    cases = []
    for filename, source in sorted(tests.items()):
        try:
            cases.extend(_file(filename, source, spec["path"].removesuffix(".py"), shape["class_name"], methods))
        except (SyntaxError, TypeError, ValueError, RecursionError):
            continue
    if not cases or sum(len(case["steps"]) for case in cases) > _MAX_STEPS:
        return None
    entries, expected = _prefixes(semantics) if additive else ([], {})
    selected = []
    methods_with_clauses = {clause["method"] for clause in norms["clauses"]} if additive else set(methods)
    for case in cases:
        origin = {key: case[key] for key in ("test_id", "file", "sha256")}
        steps, novel, replayable = [], False, True
        calls = [json.dumps(case["construct"])]
        try:
            state_contract._construct({"construct": case["construct"]}, methods)
            for point in case["steps"]:
                state_contract._checked(point["call"], point["site"], methods)
        except state_contract._Refused:
            continue
        for point in case["steps"]:
            predicate = point.get("predicate", {})
            call = dict(point["call"])
            site = {"kind": "supplied_test", **origin, **point.get("assertion_site", point["site"]),
                    **({"predicate": predicate} if predicate else {})}
            calls.append(json.dumps(state_contract.step_identity(call, include_event=False)))
            if call["method"] in methods_with_clauses:
                novel |= _novel(calls, site, expected)
            if predicate.get("relation") == "exception_instance":
                replayable = False
            if not replayable:
                continue  # An independently run native test can continue after an accepted exception.
            if predicate.get("relation") == "is":
                call["expect"] = {"return": predicate["literal"]}
            steps.append((call, site))
        if not novel:
            continue
        selected.append(case)
        if len(steps) >= 2:
            entries.append({"construct": case["construct"], "construct_source": {**origin, **case["constructor"]},
                            "steps": steps})
            case["history"] = len(entries) - 1
    if not selected or not entries:
        return None
    try:
        evidence = state_contract._evidence(entries, methods, method_names, allow_single=True, allow_unjudged=True)
    except state_contract._Refused:
        return None
    basis = state_contract._digest(json.dumps([FORMAT, spec["prose"], method_names, semantics, selected], allow_nan=False))
    return {"format": FORMAT, "basis": basis, "cases": selected, "original": semantics,
            "semantics": {**semantics, "outcome": "ready", "code": "state_contract:ready", "scope": "supplied_unittest_protocols",
                          "basis": basis, "native_test_basis": basis, **evidence}}


def holds(predicate, observed):
    """Evaluate native semantics on an admitted builtin value or known exception class."""
    relation = predicate["relation"]
    if relation == "exception_instance":
        name = observed.get("raises")
        if name is None:
            return False if "return" in observed else None
        # The runtime receipt carries a simple name, which cannot authenticate
        # the MRO of an arbitrary candidate-defined class.
        return None
    if "return" not in observed:
        return False if "raises" in observed else None
    value = observed["return"]
    try:
        state_contract._value(value, depth=8)
    except state_contract._Refused:
        return None
    literal = predicate.get("literal")
    if relation == "truthy":
        return bool(value)
    if relation == "falsy":
        return not value
    if relation == "is":
        return value is literal
    if relation == "is_not":
        return value is not literal
    return value == literal if relation == "equal" else value != literal


def guidance(intake, measured):
    """Keep each native result and the distinct public replay comparison visible."""
    rows = {row["id"]: row for row in measured["rows"]}
    results = []
    for case in intake["cases"]:
        native = rows.get(case["test_id"], {}).get("status", "unobserved")
        schedule, traces = [], []
        prefix_reached = True
        for index, point in enumerate(case["steps"]):
            schedule.append(point["call"])
            row = rows.get(f"history:{case['history']}:{index}") if "history" in case else None
            step = row.get("step") or {} if row else {}
            admitted = (prefix_reached and row is not None and row.get("prefix_length") == index + 1
                        and step.get("source", {}).get("test_id") == case["test_id"]
                        and json.dumps(state_contract.step_identity(step)) == json.dumps(state_contract.step_identity(point["call"])))
            if "predicate" not in point:
                prefix_reached = admitted and receiver_progress.setup_completed(row, step)
                continue
            observed = row.get("observed") if admitted else None
            satisfied = holds(point["predicate"], observed) if observed else None
            prefix_reached = satisfied is True
            traces.append({
                "point": index, "predicate": point["predicate"], "site": point.get("assertion_site", point["site"]),
                "public_replay": {"observed": observed, "holds": satisfied} if observed else None,
            })
        results.append({"test": case["test_id"], "test_sha256": case["sha256"], "native_status": native,
                        "construct": case["construct"], "constructor_site": case["constructor"],
                        "calls": schedule, "assertions": traces,
                        **({"unread_from": case["unread_from"]} if "unread_from" in case else {})})
    return {"basis": intake["basis"], "standing": "native_predicates_and_separate_public_replay", "cases": results}


def contradicted(intake, measured, source, path, shape, basis):
    """Offer local trials only when a native failure and its exact public replay agree."""
    rows = {row["id"]: row for row in measured["rows"]}
    digest = hashlib.sha256(source.encode()).hexdigest()
    for case, read in zip(intake["cases"], guidance(intake, measured)["cases"], strict=True):
        if read["native_status"] != "contradicted":
            continue
        row = rows[case["test_id"]]
        frames = test_repair_evidence._FRAME.finditer(row.get("detail", ""))
        filename = Path(path).parent / "tests" / case["file"]
        method_name = case["test"].rsplit(".", 1)[-1]
        test_lines = {int(match[2]) for match in frames if Path(match[1]) == filename
                      and match[3] == method_name}
        for assertion in read["assertions"]:
            site, replay = assertion["site"], assertion["public_replay"]
            if (not replay or replay["holds"] is not False
                    or not test_lines.intersection(range(site["line"], site["end_line"] + 1))):
                continue
            point = case["steps"][assertion["point"]]
            method = point["call"]["method"]
            plan = method_construction.prepare(source, shape["class_name"], method, digest)
            if plan is not None:
                yield {**plan, "warrant": {
                    "type": TRIAL, "intake_basis": intake["basis"], "source_sha256": digest,
                    "behavior_basis": basis, "test": case["test_id"], "file_sha256": case["sha256"],
                    "point": assertion["point"], "assertion": assertion, "method": method,
                }}
