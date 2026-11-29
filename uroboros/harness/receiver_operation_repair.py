"""Carry a checked call obstruction from a measured lookup repair into the next real construction.

prepare(frame, shape, incumbent, base, trial, measured, warrant, histories, basis,
observer, candidate_path, tried) returns a scoped construction plan for the owning
method, or None. It is a refusal unless every one of these holds:

* the binding warrant's trial (base with only its old Name slot changed) was measured
  exactly (source, histories, observer, basis) and the same public row now raises a
  TypeError, per interface_repair.binding_check;
* the exact matched row is checked-contradicted (the expectation is not that
  exception), the protected rows still pass, and its ``failed_call`` is a plain CALL
  instruction (PEP 657 span) in the trial file, in the exact owning method,
  enclosing the old slot as a positional argument. Other rows (further TypeErrors,
  a separate NameError) neither confirm nor erase this occurrence;
* the same call occurrence (path, callee, arity) exists in the behavioral incumbent;
* independent static proof: the callee is an import of a class from the separate
  support module (the supplied interface), never rebound, with a decorator-free,
  metaclass-free, single-inheritance chain ending at ``object`` or a corroborated
  stdlib ``abc.ABC`` import, no ``__new__`` anywhere in it, whose instantiation
  cannot bind that many positional arguments (Python argument binding on the
  declared ``__init__`` or ``object``). Keywords, starred arguments, an unknown
  chain or a call that would bind are refused. The exception text is never read.

The plan carries a ``checked_call_obstruction`` warrant (trial, source, observer,
basis, row, old slot, blocked call, proof, protected rows). Its standing is
checked obstruction only: the trial is not adopted, behavior_authority is False,
and the intended algorithm is not inferred. The warrant is routing evidence only:
no call syntax is refused, since a rebinding or another prefix can make it valid;
every changed candidate is measured.
"""

import ast
import hashlib
from pathlib import Path

from . import (
    contract,
    interface_repair,
    interface_shape,
    receiver_ast,
    receiver_repair_move,
)

TYPE = "checked_call_obstruction"
_UNKNOWN = (KeyError, TypeError, ValueError, SyntaxError, RecursionError, AttributeError, IndexError, OSError,
            interface_shape._Refusal)


def _sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def key(warrant):
    call = warrant["blocked_call"]
    return (warrant["source_sha256"], warrant["behavior_basis"], warrant["row"], warrant["method"],
            tuple(call["path"]), interface_repair._wire(call["realization"]))


def _bindings(tree, name):
    """Count every way `name` can be bound in a tree; a sole binding is a stable reference."""
    count = 0
    for node in ast.walk(tree):
        match node:
            case ast.Name(id=bound, ctx=ast.Store() | ast.Del()):
                count += bound == name
            case (ast.FunctionDef(name=bound) | ast.AsyncFunctionDef(name=bound) | ast.ClassDef(name=bound)
                  | ast.ExceptHandler(name=bound) | ast.MatchAs(name=bound) | ast.MatchStar(name=bound)
                  | ast.MatchMapping(rest=bound) | ast.arg(arg=bound)):
                count += bound == name
            case ast.Import(names=aliases) | ast.ImportFrom(names=aliases):
                for alias in aliases:
                    count += 2 if alias.name == "*" else (alias.asname or alias.name.split(".")[0]) == name
            case ast.Global(names=names) | ast.Nonlocal(names=names):
                count += name in names
    return count


def _arity(function):
    """Positional-count range a plain __init__ accepts without keywords, or None if unknown."""
    arguments = function.args
    total = arguments.posonlyargs + arguments.args
    if function.decorator_list or not total or any(d is None for d in arguments.kw_defaults):
        return None
    required = len(total) - len(arguments.defaults)
    return max(required - 1, 0), None if arguments.vararg else len(total) - 1


def _accepts(tree, cls):
    """Positional range the support class's instantiation accepts, or None when not provable."""
    init = None
    for _ in range(16):
        # The whole ancestry is vetted before an explicit __init__ decides arity:
        # an inherited __new__, metaclass or decorator would change instantiation.
        if cls.decorator_list or cls.keywords or _bindings(cls, "__new__"):
            return None
        inits = [s for s in cls.body if isinstance(s, ast.FunctionDef) and s.name == "__init__"]
        if len(inits) > 1 or _bindings(cls, "__init__") != len(inits):
            return None
        init = init or (inits[0] if inits else None)
        if not cls.bases:
            break
        if len(cls.bases) != 1:
            return None
        base = cls.bases[0]
        if _is_abc(tree, base) or (isinstance(base, ast.Name) and base.id == "object" and not _bindings(tree, "object")):
            break
        if not isinstance(base, ast.Name):
            return None
        found = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == base.id]
        if len(found) != 1 or _bindings(tree, base.id) != 1:
            return None
        cls = found[0]
    else:
        return None
    return _arity(init) if init is not None else (0, 0)


def _is_abc(tree, base):
    """Statically corroborate stdlib abc.ABC: a sole import binding, no rebinding."""
    if isinstance(base, ast.Name):
        imports = [a for n in tree.body if isinstance(n, ast.ImportFrom) and n.level == 0 and n.module == "abc"
                   for a in n.names if a.name == "ABC" and (a.asname or a.name) == base.id]
        return len(imports) == 1 and _bindings(tree, base.id) == 1
    if isinstance(base, ast.Attribute) and base.attr == "ABC" and isinstance(base.value, ast.Name):
        name = base.value.id
        imports = [a for n in tree.body if isinstance(n, ast.Import) for a in n.names
                   if a.name == "abc" and (a.asname or "abc") == name]
        return len(imports) == 1 and _bindings(tree, name) == 1
    return False


def _proof(source, module, support, alias, count):
    """Prove from declarations that instantiating `alias` with `count` positionals must fail binding."""
    tree, base = ast.parse(source), ast.parse(support)
    imports = [a for n in tree.body if isinstance(n, ast.ImportFrom) and n.level == 0 and n.module == module
               for a in n.names if (a.asname or a.name) == alias and a.name != "*"]
    if len(imports) != 1 or _bindings(tree, alias) != 1:
        return None
    name = imports[0].name
    found = [n for n in base.body if isinstance(n, ast.ClassDef) and n.name == name]
    if len(found) != 1 or _bindings(base, name) != 1:
        return None
    accepted = _accepts(base, found[0])
    if accepted is None or accepted[0] <= count and (accepted[1] is None or count <= accepted[1]):
        return None
    return {"kind": "support_class_arity", "module": module, "class": name, "alias": alias,
            "positional": count, "accepts": list(accepted), "support_sha256": _sha(support)}


def _plain_call(node):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords
            and not any(isinstance(arg, ast.Starred) for arg in node.args))


def _site_key(call):
    if not isinstance(call, dict):
        return None
    return tuple(call.get(k) for k in ("path", "qualname", "line", "column", "end_line", "end_column"))


def prepare(frame, shape, incumbent, base, trial, measured, warrant, histories, basis, observer,
            candidate_path, tried):
    try:
        return _prepare(frame, shape, incumbent, base, trial, measured, warrant, histories, basis, observer,
                        candidate_path, tried)
    except _UNKNOWN:
        return None


def _site(measured, warrant, candidate_path, method, class_name):
    """Judge only the exact matched row; other rows neither confirm nor erase it."""
    rows = measured["rows"]
    row = [r for r in rows if r.get("id") == warrant["row"]]
    if len(row) != 1 or row[0].get("status") != "contradicted" or row[0].get("observed") != {"raises": "TypeError"}:
        return None
    if warrant["expected"] == row[0]["observed"] or _site_key(row[0].get("failed_call")) is None:
        return None
    status = {r.get("id"): r.get("status") for r in rows}
    if any(status.get(name) != "passed" for name in warrant["protected"]):
        return None
    call = row[0]["failed_call"]
    if (call.get("exception") != "TypeError" or call.get("opname") != "CALL"
            or call.get("path") != str(Path(candidate_path).resolve())
            or call.get("qualname") != f"{class_name}.{method}"):
        return None
    return row[0], call


def _prepare(frame, shape, incumbent, base, trial, measured, warrant, histories, basis, observer,
             candidate_path, tried):
    module = frame.get("module")
    if not module or warrant.get("type") != "checked_binding_prerequisite" or not basis:
        return None
    digests = {name: _sha(text) for name, text in (("incumbent", incumbent), ("base", base), ("trial", trial))}
    method, class_name = warrant["method"], shape["class_name"]
    if warrant["source_sha256"] != digests["base"] or method not in shape["signatures"]:
        return None
    followup = interface_repair.binding_check(warrant, measured, digests["trial"], histories, basis, observer)
    if (followup is None or followup["execution"] != "different_exception"
            or followup["after"] != {"raises": "TypeError"}):
        return None
    found = _site(measured, warrant, candidate_path, method, class_name)
    if found is None:
        return None
    row, failed = found
    members = {}
    for label, text in (("base", base), ("trial", trial), ("incumbent", incumbent)):
        _, cls = interface_shape._module(text)
        members[label] = interface_shape._members(cls, interface=False)[method].body
    call = receiver_ast.call_slot(members["trial"], failed)
    if call is None:
        return None
    path, old = call["path"], warrant["slot"]["path"]
    node = receiver_ast.node_at(members["trial"], path)
    prior = receiver_ast.node_at(members["incumbent"], path)
    if (not _plain_call(node) or not _plain_call(prior) or old[:len(path)] != path or len(old) <= len(path) + 1
            or old[len(path)] != "args" or ast.dump(node.func) != ast.dump(prior.func)
            or len(node.args) != len(prior.args)
            or receiver_ast.binding_slot(members["base"], warrant["site"]) != warrant["slot"]
            or not receiver_ast.same_outside_slot(base, trial, method, warrant["slot"])):
        return None
    proofs = [_proof(text, module, frame["source"], node.func.id, len(node.args)) for text in (trial, incumbent)]
    support = Path(candidate_path).with_name(module + ".py")
    if (proofs[0] is None or proofs[0] != proofs[1]
            or hashlib.sha256(support.read_bytes()).hexdigest() != proofs[0]["support_sha256"]):
        return None
    obstruction = {
        "type": TYPE, "standing": "checked_call_obstruction_not_intended_algorithm", "behavior_authority": False,
        "source_sha256": digests["incumbent"], "behavior_basis": basis, "observer_sha256": observer,
        "class_name": class_name, "method": method, "row": row["id"], "construct": warrant["construct"],
        "prefix": warrant["prefix"], "observed": row["observed"], "expected": warrant["expected"],
        "protected": list(warrant["protected"]),
        "trial": {"standing": "checked_trial_only", "adopted": False, "source_sha256": digests["trial"],
                  "base_source_sha256": digests["base"], "old_slot": warrant["slot"], "old_site": warrant["site"],
                  "observation_sha256": _sha(interface_repair._wire(row))},
        "blocked_call": {"path": path, "opname": failed["opname"], "realization": call["incumbent"],
                         "span": {k: failed[k] for k in ("line", "column", "end_line", "end_column")}},
        "incumbent_call": contract.json_from_ast(prior)[1], "proof": proofs[0],
    }
    if key(obstruction) in tried:
        return None
    plan = receiver_repair_move.prepare_scope(incumbent, shape, [method], warrant=obstruction)
    return None if plan is None else {**plan, "behavior_basis": basis}
