"""Locate a supplied unittest contradiction in the selected receiver's own source context.

project returns advisory edit locations from a straight-line supplied test. Its
prefix is lexical. The traceback identifies the assertion that failed; it does
not establish the internal cause or a new typed receiver-history expectation.
The original grader and candidate observer retain decision authority.
"""

import ast
import hashlib
import re
import textwrap
from collections import Counter
from pathlib import Path

_FRAME = re.compile(r'^  File "([^"]+)", line (\d+), in ([^\n]+)$', re.MULTILINE)
_FAILURE = re.compile(r"^(?:AssertionError|Exception): ([^\n]+)", re.MULTILINE)
_ASSERTIONS = {
    "assertEqual": (2, "compares equal to"),
    "assertNotEqual": (2, "compares unequal to"),
    "assertTrue": (1, "is truthy"),
    "assertFalse": (1, "is falsy"),
    "assertIsNone": (1, "is None"),
    "assertIsNotNone": (1, "is not None"),
}


def _abstain(reason):
    return {"standing": "abstained", "code": "test_guidance:" + reason}


def _one_method(cls, name):
    methods = [
        node
        for node in cls.body
        if isinstance(node, ast.FunctionDef) and node.name == name
    ]
    return methods[0] if len(methods) == 1 else None


def _fixture(test_class, tree, implementation, class_name):
    testcase_names = set()
    for node in tree.body:
        if (
            isinstance(node, ast.ImportFrom)
            and node.module == "unittest"
            and not node.level
        ):
            testcase_names.update(
                alias.asname or alias.name
                for alias in node.names
                if alias.name == "TestCase"
            )
        if isinstance(node, ast.Import):
            testcase_names.update(
                (alias.asname or alias.name) + ".TestCase"
                for alias in node.names
                if alias.name == "unittest"
            )
    if (
        len(test_class.bases) != 1
        or ast.unparse(test_class.bases[0]) not in testcase_names
    ):
        return None
    for node in test_class.body:
        if isinstance(node, ast.FunctionDef) and node.name in _ASSERTIONS:
            return None
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and any(
            isinstance(target, ast.Name) and target.id in _ASSERTIONS
            for target in ast.walk(node)
        ):
            return None
    setup = _one_method(test_class, "setUp")
    if not setup or len(setup.body) != 1 or len(setup.args.args) != 1:
        return None
    statement = setup.body[0]
    if not isinstance(statement, ast.Assign) or len(statement.targets) != 1:
        return None
    target = statement.targets[0]
    if (
        not isinstance(target, ast.Attribute)
        or not isinstance(target.value, ast.Name)
        or target.value.id != setup.args.args[0].arg
    ):
        return None
    call = statement.value
    if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name):
        return None
    imports = [
        alias.asname or alias.name
        for node in tree.body
        if isinstance(node, ast.ImportFrom)
        and not node.level
        and node.module == implementation
        for alias in node.names
        if alias.name == class_name
    ]
    return target.attr if imports == [call.func.id] else None


def _literal(node):
    """Check the restricted literal input grammar without evaluating supplied code."""
    return (
        isinstance(node, ast.Constant)
        or (
            isinstance(node, ast.UnaryOp)
            and isinstance(node.op, (ast.USub, ast.UAdd))
            and isinstance(node.operand, ast.Constant)
            and type(node.operand.value) in (int, float)
        )
        or (
            isinstance(node, (ast.List, ast.Tuple))
            and all(_literal(item) for item in node.elts)
        )
        or (
            isinstance(node, ast.Dict)
            and all(
                k is not None and _literal(k) and _literal(v)
                for k, v in zip(node.keys, node.values)
            )
        )
    )


def _step(statement, receiver, fixture, methods):
    if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
        return None
    invocation = statement.value
    assertion = None
    if (
        isinstance(invocation.func, ast.Attribute)
        and isinstance(invocation.func.value, ast.Name)
        and invocation.func.value.id == receiver
    ):
        assertion = invocation.func.attr
        form = _ASSERTIONS.get(assertion)
        if not form or len(invocation.args) != form[0] or invocation.keywords:
            return None
        extra = invocation.args[1:]
        if not all(_literal(arg) for arg in extra):
            return None
        predicate = form[1] + (" " + ast.unparse(extra[0]) if extra else "")
        invocation = invocation.args[0]
    if not isinstance(invocation, ast.Call) or not isinstance(
        invocation.func, ast.Attribute
    ):
        return None
    holder = invocation.func.value
    if not (
        isinstance(holder, ast.Attribute)
        and holder.attr == fixture
        and isinstance(holder.value, ast.Name)
        and holder.value.id == receiver
        and invocation.func.attr in methods
    ):
        return None
    if not all(_literal(arg) for arg in invocation.args) or not all(
        kw.arg and _literal(kw.value) for kw in invocation.keywords
    ):
        return None
    item = {
        "method": invocation.func.attr,
        "line": statement.lineno,
        "call": ast.unparse(invocation),
    }
    if assertion:
        item.update(assertion=assertion, predicate=predicate)
    return item


def _locate(row, tests, candidate_path, class_name, methods):
    parts = row["id"].split(":", 3)
    if (
        len(parts) != 4
        or parts[0] != "test"
        or parts[1] not in tests
        or parts[2] != "1"
    ):
        return None
    filename, qualified = parts[1], parts[3].split(".")
    if len(qualified) != 3 or qualified[0] != "supplied_" + Path(filename).stem:
        return None
    frames = list(_FRAME.finditer(row.get("detail", "")))
    if not frames:
        return None
    frame = frames[-1]
    path, line, name = frame.groups()
    if Path(path) != candidate_path.parent / "tests" / filename or name != qualified[2]:
        return None
    reported = _FAILURE.search(row["detail"], frame.end())
    if not reported:
        return None
    tree = ast.parse(tests[filename])
    classes = [
        n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == qualified[1]
    ]
    if len(classes) != 1:
        return None
    test = _one_method(classes[0], name)
    recorded = ast.parse(textwrap.dedent(row.get("source", ""))).body
    if (
        not test
        or len(test.args.args) != 1
        or len(recorded) != 1
        or ast.dump(recorded[0]) != ast.dump(test)
    ):
        return None
    fixture = _fixture(classes[0], tree, candidate_path.stem, class_name)
    if not fixture:
        return None
    if sum(s.lineno <= int(line) <= s.end_lineno for s in test.body) != 1:
        return None
    prefix = []
    for statement in test.body:
        if (
            isinstance(statement, ast.Expr)
            and isinstance(statement.value, ast.Constant)
            and type(statement.value.value) is str
        ):
            continue
        item = _step(statement, test.args.args[0].arg, fixture, methods)
        if not item:
            return None
        prefix.append(item)
        if statement.lineno <= int(line) <= statement.end_lineno:
            if "assertion" not in item:
                return None
            return {
                "test_id": row["id"],
                "file": filename,
                "line": int(line),
                "prefix": prefix,
                "reported_failure": reported.group(1),
                "test_sha256": hashlib.sha256(tests[filename].encode()).hexdigest(),
            }
    return None


def _bodies(source, class_name):
    classes = [
        n
        for n in ast.parse(source).body
        if isinstance(n, ast.ClassDef) and n.name == class_name
    ]
    if len(classes) != 1:
        return {}
    return {
        n.name: [ast.dump(s) for s in n.body]
        for n in classes[0].body
        if isinstance(n, ast.FunctionDef)
    }


def project(
    path,
    source,
    class_name,
    tests,
    observed,
    *,
    source_sha256,
    editable_methods,
    prior_source=None,
):
    """Identify one observed failure with an unambiguous literal call sequence in the supplied method."""
    if hashlib.sha256(source.encode()).hexdigest() != source_sha256:
        return _abstain("source_mismatch")
    if observed.get("code") != "interface:observed":
        return _abstain("unobserved")
    rows = [
        r
        for r in observed.get("rows", ())
        if r.get("status") == "contradicted" and r["id"].startswith("test:")
    ]
    ids = Counter(r["id"] for r in rows)
    inventory = set(observed.get("test_inventory", ()))
    for row in rows:
        if ids[row["id"]] != 1 or row["id"] not in inventory:
            continue
        try:
            witness = _locate(row, tests, Path(path), class_name, editable_methods)
        except (SyntaxError, ValueError, RecursionError):
            continue
        if not witness:
            continue
        prefix = witness["prefix"]
        last = prefix[-1]
        counts = Counter(item["method"] for item in prefix)
        recent = list(dict.fromkeys(item["method"] for item in reversed(prefix)))
        methods = list(dict.fromkeys([*(m for m in recent if counts[m] > 1), *recent]))
        comparison = {}
        if prior_source is not None:
            previous, current = (
                _bodies(prior_source, class_name),
                _bodies(source, class_name),
            )
            unchanged = [
                m for m in methods if m in current and current[m] == previous.get(m)
            ]
            comparison = {
                "prior_source_sha256": hashlib.sha256(
                    prior_source.encode()
                ).hexdigest(),
                "unchanged_method_bodies": unchanged,
            }
        prior_calls = [item["method"] for item in prefix[:-1]]
        sequence = ", ".join(prior_calls[-8:]) or "none"
        if len(prior_calls) > 8:
            sequence = "…, " + sequence
        assertion = f"{last['call']} {last['predicate']}"
        if len(assertion) > 220:
            assertion = f"the {last['assertion']} condition on {last['method']}"
        hint = (
            f"At {witness['file']}:{witness['line']}, the supplied test checks whether {assertion}. "
            f"Python reported {witness['reported_failure'][:180]}. Previous calls in this test: {sequence}. "
            f"Inspect {', '.join(methods[:4])}."
        )
        if comparison.get("unchanged_method_bodies"):
            hint += (
                " Bodies unchanged by the last edit: "
                + ", ".join(comparison["unchanged_method_bodies"][:4])
                + "."
            )
        return {
            "standing": "advisory",
            "code": "test_guidance:supplied_assertion",
            "source_sha256": source_sha256,
            "scope": "supplied_unittest_failure_and_lexical_prefix",
            **witness,
            "editable_methods": methods,
            "writer_hint": hint,
            **comparison,
        }
    return _abstain("no_linked_failure")
