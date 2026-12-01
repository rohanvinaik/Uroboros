"""Bounded, grounded inquiry; no teacher, correctness oracle, or model-graded result.

Frozen interface (docs/AUTONOMOUS_BUILD.md):
``investigate(contract, qualname, repair, folder, model_key, *, chat=None,
budget=2, memory=None, inquiry_render='record', learning_memory=None) -> dict``. Each local_calls.ask selection chooses compile,
evaluate, execute, hypothesize or stop, with source and claim. The budget counts selections,
including refused experiments and cache hits; it is separate from generation.

``construct`` supplies source strings for the current typed holes. inquiry_slots
parses them, uses ordinary fill, composes the fixed scaffold and checks unchanged
observer capabilities before compilation. A successful compile fact remains syntax
evidence; the existing learning session checks its proposal in the same selection.
The first request exposes this route, fixed scaffold and scopes. General experiment
operations remain available. Exact pure construction refusals are pruned from the
correlated hole-string schema, and revalidated on restoration. Stored feedback never
grants authority; no extra selection or behavioral oracle is introduced.

After a recorded failure, a single confirmed, unconditional definition may supply
a finite ``try_definition`` choice alongside ordinary ``construct``. Its exact
typed frame and checked distinguishing input come from inquiry_definition.
The model selects the hypothesis. The line still owns play, measurement and admission.

Compile calls Python's compiler in exec mode without executing source. Evaluate
accepts only the explicit bounded expression grammar below, then uses Detective's
sandbox wrapper and a timed, fixed Python worker. Named primitive builtins retain
Python equality, type and truthiness semantics. Project function calls, attributes,
imports, comprehensions, arbitrary callable expressions and exponentiation
are unsupported. Identity checks are limited to type and singleton identity: guarded
arithmetic is not an observer of Python's constant-folding object identity. Resource
guards refuse oversized intermediate values before sequence
allocation. Refusal, runtime infrastructure failure and unknown output never become a
returned value. Runtime exceptions are observations of this experiment, not verdicts
about the contract. No shell command or project module is executed.

Execute admits a self-contained experiment: local functions, assignments, collection
item updates, if/for/while, return/break/continue and assertions. It captures the final
variable ``result``; no binding is ``inquiry:no_result``, never an invented None.
Local function calls retain Python argument binding, returns, closures and exception
semantics; they are not primitive-dispatch calls. Execute additionally admits only
direct ``raise ValueError(expression, ...)``: no bare raise, cause, keyword
or starred argument, other exception class, or exception constructor/value outside
that raise site. ValueError cannot be rebound. A private worker helper bounds each
evaluated argument before raising the real builtin ValueError; argument order and
tuple/value arguments retain ordinary Python semantics. Handlers remain unsupported. Execution has at most 4096 statement
steps and 256 local function entries. Parameter and return annotations may be plain
builtin type names from ANNOTATION_TYPES; the worker preserves them. Calls, attributes,
composite annotations and forward-reference strings are refused. Builtin/function
rebinding, indirect calls, decorators, type parameters, classes, exception handlers
and global/nonlocal are refused. Function-shape and missing-result refusals carry
actionable guidance without changing their typed status or manufacturing a fact.
These bounds and the closed capability grammar are policy limitations, not measured
failures of the algorithm. The model proposes its own discriminating experiments.

Execute's direct method capabilities are list.append(value), set.add(value) and
str.join(iterable).
Append checks its exact builtin list receiver through a private helper before
evaluating arguments. Unsupported receivers remain runtime_limit:append_receiver
refusals; valid receivers retain argument evaluation, builtin arity errors, aliases
and the existing post-argument value/capacity checks. Receiver and argument
expressions are each evaluated once, in Python's order. The worker digest scopes
these observations separately from older argument-first instrumentation.
Add likewise checks an exact builtin set receiver before argument evaluation, with
unsupported receivers refused as runtime_limit:add_receiver. Arguments retain
builtin arity/keyword errors and Python hashing/equality, including True/1
equivalence and the first stored element's type. At the existing 128-member limit,
adding an equal member remains permitted; a new member is refused before growth.
Native unhashable-value errors remain observations, never duplicate exemptions.
Aliases, None returns, evaluation order and existing nested value bounds remain.
Join requires exactly one positional argument, with no keywords or starred values
(``inquiry:join_shape`` otherwise). The private worker helper requires an exact
builtin str receiver and an exact list, tuple or str iterable of exact str items;
other kinds return named runtime_limit:join_receiver/join_iterable/join_item refusals.
Receiver admission runs before argument evaluation, at the method-lookup boundary.
It checks the existing collection/value bounds and prospective result length <=2048
before allocating through builtin str.join. Empty/singleton inputs, separators,
Unicode, ordering and non-mutation retain Python semantics. No extracted method,
generic attribute lookup, subclass dispatch or custom iterator is admitted.
Expression-only mode has no method capability and is unchanged.

The result has format, status, basis, runtime, episodes, knowledge and residuals.
``construction_feedback`` is separate advisory guidance from a fresh pure
inquiry_candidate.select/feedback assessment against the current contract and
repair's rejected replies. After each observation it is recorded on the episode
and shown to the next selection within the same budget. Matching restored facts
are assessed again; saved construction feedback is ignored. It neither changes
compiler/runtime facts nor enters observer constraints or behavioral exclusions.
Optional ``learning_memory`` is validated and independently copied before any
selection; None supplies an empty ledger. A fresh invocation-local learning session
checks selectable source proposals through existing learning.check against current
destination premises. Its ``learning`` records and ``learning_feedback`` remain
separate from knowledge: exact contradicted replies are excluded, and concrete
observed/expected/premise counterexamples reach the next request within the same
selection budget. Unknown, unavailable and conflicting judgments exclude nothing.
Before every next selection, ``behavior_exclusions`` freshly maps this session's
contradicted replies through the current source selector into exact operation/source
choices and complete construct tuples. The actual decode form excludes those exact
representations independently of claim/revision labels. Different execute inputs
and unrecorded representations are not generalized away. Full mapping evidence is
transcript-only; a compact count/guidance record accompanies the actual pruned form.
Inherited repair exclusions remain selector-only. This separate channel never
changes compiler facts or static tool/representation constraints, and is recomputed
after restored facts receive fresh current-ledger checks.
Each candidate identity is checked once within this invocation; restored learning
records/rejections/feedback have no authority and are never reused. The line imports
only freshly produced rejection records, still runs final learning/admission, and
preserves terminal all-candidates-rejected/budget residuals with their evidence.
Execute selections use the inquiry_schema compact fixed-definition/target-call
envelope during decoding; filename-only definitions cannot satisfy that form.
This is not a promise of complete Python grammar. Literal calls, source assembly,
attested compiler-local rendering and the unchanged observer remain separately
checked. Exact deterministic refusals are removed from the next correlated form.
Canonical JSON wire patterns have their explicitly named encoding semantics,
not the ordinary decoded-value meaning of a JSON-Schema pattern. The exact form,
raw selection, assembled source and observation representation remain recorded.
Compiler-local representation and schema identity are part of the runtime scope.
The report names its ``transcript``; new execute facts carry ``execution_origin``
(the raw admitted envelope and an integrity digest over it and the fact). This
keeps the original construction and observation linked across same-basis cache
reuse. The digest is an integrity check, not an independent attestation. The
candidate bridge still re-renders and validates the envelope and observer binding.
``inquiry_render='compact'`` is a separate opt-in prompt projection; record keeps
the baseline repair projection. Full repair is retained in either case.
The request carries semantic repair diagnostics, not raw truncated AST/wire records.
Full repair evidence remains in the transcript. ``knowledge.constraints`` retains
exact static tool refusals, revalidated against the current source/operation/policy
on restoration. They suppress repeated execution and guide the next selection,
including without a model claim. ``refusal_reused`` consumes a selection and retains
the original refusal provenance. Constraints are neither facts nor behavioral
exclusions; runtime faults, resource limits and missing results remain retryable.
When compiler locals were rendered, a constraint retains the raw/rendered proof.
Only fresh same-basis proof validation projects the original request-source
exclusion; another basis may reuse the closed refusal, never its binding authority.
``knowledge`` separates ``facts`` (actual completed compiler/runtime observations,
scoped by operation, exact source and runtime/worker/policy) from
``hypotheses`` (every nonempty model claim, always proposed and framed hypothetical)
and ``checks`` (the exact observation/status linked to a proposal). A hypothesis has
an immutable harness-generated id, revision_of, basis, source, claim and provenance.
The model may select revision_of only from None and existing same-basis ids. Facts
carry assumption_refs; a check is scoped to its exact experiment. Compilation or a
return never adopts a hypothesis, and AssertionError is a counterexample to that
experiment's assertion, not automatically to its prose. Revisions retain all earlier
alternatives, facts and checks. There is no automatic promotion or generalization.
The result itself may be supplied as memory on the next
call. Matching-runtime evaluation and compilation facts can satisfy the identical
self-contained experiment under another contract. Selecting an executable function
again on a changed contract observes it on that basis. Contract/function bases govern hypotheses and checks: other
bases live in historical_hypotheses/historical_checks and cannot be revision parents.
A changed runtime/worker/policy reuses nothing. Malformed matching-runtime memory
refuses inquiry. Reused facts retain original assumption references and provenance,
and are explicitly marked reused; they do not adopt the original hypothetical frame.

``folder/inquiry.json`` retains all selections and their wire records, actual results,
proposed hypotheses and unresolved questions. Existing transcripts are never replaced.
The parent line owns injection of bounded knowledge into generation and any durable
cross-run restoration. Inquiry does not change premises, certify
code, or treat a model's stop selection as a solved problem.

``execution_diagnostics(source) -> dict`` is a pure construction diagnostic view:
``{code, source_sha256, coverage, diagnostics, omitted}``. It shares execution's
whole-source preflight and the ordered node-failure producer used by both existing
first-code policies. At most eight distinct sites name code, node_type, one-based
lines, zero-based UTF-8 byte columns and an exact snippet of at most 256 characters.
Long snippets are omitted explicitly, never rewritten or presented as complete.
``coverage`` is complete, bounded (with an exact omitted-site count), or
preflight_only (omitted=None; node checking did not run). No source identity is
invented for non-string input; string hashes use UTF-8 with surrogatepass so even
invalid Unicode source can retain an identity. These are source/capability diagnostics,
not execution observations, behavioral constraints or instructions to change intent.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import inspect
import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

from . import detective, inquiry_schema, inquiry_slots, local_calls, observer_bindings
from . import inquiry_render as rendering
from . import repair as identities

FORMAT = "uroboros.inquiry/4"
POLICY = "bounded-experiments/8"
MAX_SOURCE = 4096
MAX_NODES = 128
MAX_BUDGET = 8
TIMEOUT = 5
NAMES = (
    "bool", "int", "float", "str", "list", "tuple", "dict", "set", "frozenset",
    "len", "sum", "min", "max", "sorted", "abs", "round", "all", "any", "type",
    "isinstance", "repr", "range", "divmod",
)
ANNOTATION_TYPES = ("bool", "int", "float", "str", "list", "tuple", "dict", "set", "frozenset", "range", "type")
_NODES = (
    ast.Expression, ast.Constant, ast.Name, ast.Load, ast.List, ast.Tuple, ast.Set,
    ast.Dict, ast.Subscript, ast.Slice, ast.Call, ast.keyword, ast.BinOp, ast.UnaryOp,
    ast.BoolOp, ast.Compare, ast.IfExp, ast.Add, ast.Sub, ast.Mult, ast.Div,
    ast.FloorDiv, ast.Mod, ast.UAdd, ast.USub, ast.Not, ast.And, ast.Or,
    ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Is, ast.IsNot,
    ast.In, ast.NotIn,
)
_STATEMENTS = (
    ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Assign,
    ast.AugAssign, ast.Expr, ast.If, ast.For, ast.While, ast.Assert,
    ast.Break, ast.Continue, ast.Pass, ast.Store, ast.Attribute, ast.Raise,
)

# This worker receives only source admitted by expression_policy/execution_policy.
# Python executes it; guards bound allocation and steps, not truth or equality.
_WORKER = r'''
import ast, builtins, json, operator, sys

class Limit(Exception):
    pass

def bounded(value, depth=0, remaining=None):
    if remaining is None:
        remaining = [2048]
    remaining[0] -= 1
    if remaining[0] < 0:
        raise Limit("total_items")
    if depth > 16:
        raise Limit("value_depth")
    kind = type(value)
    if value is None or kind in (bool, float):
        return value
    if kind is int:
        if value.bit_length() > 4096:
            raise Limit("integer_size")
    elif kind is str:
        if len(value) > 2048:
            raise Limit("string_size")
    elif kind in (list, tuple, set, frozenset, dict, range):
        try:
            size = len(value)
        except OverflowError:
            raise Limit("collection_size") from None
        if size > 128:
            raise Limit("collection_size")
        for item in value:
            bounded(item, depth + 1, remaining)
            if kind is dict:
                bounded(value[item], depth + 1, remaining)
    elif kind is type and value in (bool, int, float, str, list, tuple, dict, set, frozenset, range, type, type(None)):
        pass
    else:
        raise Limit("result_type")
    return value

names = "bool int float str list tuple dict set frozenset len sum min max sorted abs round all any type isinstance repr range divmod".split()
allowed = {name: getattr(builtins, name) for name in names}

def raise_value_error(*args):
    for value in args:
        bounded(value)
    raise ValueError(*args)

def invoke(name, /, *args, **kwargs):
    if name == "type" and (len(args) != 1 or kwargs):
        raise Limit("type_constructor")
    for value in (*args, *kwargs.values()):
        bounded(value)
    return bounded(allowed[name](*args, **kwargs))

def append_receiver(receiver):
    # Refuse unsupported method lookup before evaluating any argument.
    if type(receiver) is not list:
        raise Limit("append_receiver")
    return receiver

def append(receiver, /, *args, **kwargs):
    # Attribute syntax grants this one builtin operation, never arbitrary getattr.
    receiver = append_receiver(receiver)
    bounded(receiver)
    for value in (*args, *kwargs.values()):
        bounded(value)
    if len(args) == 1 and not kwargs and len(receiver) >= 128:
        raise Limit("collection_size")
    result = list.append(receiver, *args, **kwargs)
    bounded(receiver)
    return bounded(result)

def add_receiver(receiver):
    # Admit only the exact builtin method before evaluating any argument.
    if type(receiver) is not set:
        raise Limit("add_receiver")
    return receiver

def add(receiver, /, *args, **kwargs):
    receiver = add_receiver(receiver)
    bounded(receiver)
    for value in (*args, *kwargs.values()):
        bounded(value)
    if len(args) == 1 and not kwargs and len(receiver) >= 128:
        # Membership alone accepts an unhashable set as a frozenset lookup;
        # set.add does not. Preserve its native TypeError before capacity checks.
        hash(args[0])
        if args[0] not in receiver:
            raise Limit("collection_size")
    result = set.add(receiver, *args, **kwargs)
    bounded(receiver)
    return bounded(result)

def join_receiver(receiver):
    # Resolve the sole capability before evaluating the call's argument.
    if type(receiver) is not str:
        raise Limit("join_receiver")
    bounded(receiver)
    return receiver

def join(receiver, items, /):
    # Exact builtin types preclude descriptor, iterator and subclass dispatch.
    receiver = join_receiver(receiver)
    if type(items) not in (list, tuple, str):
        raise Limit("join_iterable")
    if len(items) > (2048 if type(items) is str else 128):
        raise Limit("string_size" if type(items) is str else "collection_size")
    total = len(receiver) * max(0, len(items) - 1)
    for item in items:
        if type(item) is not str:
            raise Limit("join_item")
        total += len(item)
    bounded(items)
    if total > 2048:
        raise Limit("string_size")
    return str.join(receiver, items)

ops = {"Add": operator.add, "Sub": operator.sub, "Mult": operator.mul,
       "Div": operator.truediv, "FloorDiv": operator.floordiv, "Mod": operator.mod}
inplace_ops = {"Add": operator.iadd, "Sub": operator.isub, "Mult": operator.imul,
               "Div": operator.itruediv, "FloorDiv": operator.ifloordiv, "Mod": operator.imod}

def size_guard(name, left, right):
    sequence = (str, list, tuple)
    if name == "Mult":
        if type(left) in sequence and type(right) in (int, bool):
            if len(left) * max(right, 0) > (2048 if type(left) is str else 128):
                raise Limit("sequence_size")
        if type(right) in sequence and type(left) in (int, bool):
            if len(right) * max(left, 0) > (2048 if type(right) is str else 128):
                raise Limit("sequence_size")
    if name == "Mod" and type(left) is str:
        raise Limit("string_format_unsupported")

def binary(name, left, right):
    size_guard(name, left, right)
    return bounded(ops[name](left, right))

def inplace(name, left, right):
    bounded(left)
    bounded(right)
    size_guard(name, left, right)
    if name == "Add" and type(left) is list and type(right) in (str, list, tuple, set, frozenset, dict, range):
        if len(left) + len(right) > 128:
            raise Limit("collection_size")
    return bounded(inplace_ops[name](left, right))

steps = 0
calls = 0

def tick():
    global steps
    steps += 1
    if steps > 4096:
        raise Limit("steps")

def enter():
    global calls
    calls += 1
    if calls > 256:
        raise Limit("function_calls")

def roots(target):
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, (ast.Tuple, ast.List)):
        return [name for item in target.elts for name in roots(item)]
    while isinstance(target, ast.Subscript):
        target = target.value
    return [target.id] if isinstance(target, ast.Name) else []

def helper(name, *arguments):
    return ast.Call(ast.Name(name, ast.Load()), list(arguments), [])

class Guards(ast.NodeTransformer):
    def generic_visit(self, node):
        super().generic_visit(node)
        for field, value in ast.iter_fields(node):
            if isinstance(value, list) and value and all(isinstance(item, ast.stmt) for item in value):
                body = []
                for statement in value:
                    body.extend([ast.copy_location(ast.Expr(helper("_tick")), statement), statement])
                    if isinstance(statement, ast.Assign):
                        names = {name for target in statement.targets for name in roots(target)}
                        body.extend(ast.copy_location(ast.Expr(helper("_bounded", ast.Name(name, ast.Load()))), statement) for name in sorted(names))
                setattr(node, field, body)
        return node
    def visit_Call(self, node):
        self.generic_visit(node)
        if isinstance(node.func, ast.Attribute):
            method = {"append": "_append", "add": "_add", "join": "_join"}[node.func.attr]
            receiver_check = {"append": "_append_receiver", "add": "_add_receiver", "join": "_join_receiver"}[node.func.attr]
            receiver = helper(receiver_check, node.func.value)
            return ast.copy_location(ast.Call(ast.Name(method, ast.Load()), [receiver, *node.args], node.keywords), node)
        if node.func.id in allowed:
            return ast.copy_location(ast.Call(ast.Name("_invoke", ast.Load()), [ast.Constant(node.func.id), *node.args], node.keywords), node)
        return node
    def visit_BinOp(self, node):
        self.generic_visit(node)
        return ast.copy_location(ast.Call(ast.Name("_binary", ast.Load()), [ast.Constant(type(node.op).__name__), node.left, node.right], []), node)
    def visit_FunctionDef(self, node):
        self.generic_visit(node)
        arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
        arguments += [item for item in (node.args.vararg, node.args.kwarg) if item is not None]
        checks = [ast.Expr(helper("_bounded", ast.Name(item.arg, ast.Load()))) for item in arguments]
        node.body[0:0] = [ast.copy_location(item, node) for item in [ast.Expr(helper("_enter")), *checks]]
        return node
    def visit_For(self, node):
        self.generic_visit(node)
        node.iter = helper("_bounded", node.iter)
        node.body[0:0] = [ast.copy_location(ast.Expr(helper("_bounded", ast.Name(name, ast.Load()))), node) for name in roots(node.target)]
        return node
    def visit_Return(self, node):
        self.generic_visit(node)
        if node.value is not None:
            node.value = helper("_bounded", node.value)
        return node
    def visit_Raise(self, node):
        arguments = [self.visit(argument) for argument in node.exc.args]
        return ast.copy_location(ast.Expr(helper("_raise_value_error", *arguments)), node)
    def visit_Assign(self, node):
        self.generic_visit(node)
        node.value = helper("_bounded", node.value)
        return node
    def visit_AugAssign(self, node):
        self.generic_visit(node)
        value = helper("_inplace", ast.Constant(type(node.op).__name__), ast.Name(node.target.id, ast.Load()), node.value)
        return ast.copy_location(ast.Assign([node.target], value), node)

def encode(value):
    kind = type(value)
    name = kind.__name__
    if value is None or kind in (bool, str):
        return {"type": name, "value": value}
    if kind is int:
        return {"type": name, "value": str(value)}
    if kind is float:
        return {"type": name, "value": value.hex()}
    if kind is type:
        return {"type": "type", "value": value.__name__}
    if kind is dict:
        return {"type": name, "items": [[encode(k), encode(v)] for k, v in value.items()]}
    if kind is range:
        return {"type": name, "start": value.start, "stop": value.stop, "step": value.step}
    items = [encode(v) for v in value]
    if kind in (set, frozenset):
        items.sort(key=lambda item: json.dumps(item, sort_keys=True))
    return {"type": name, "items": items}

try:
    task = json.load(sys.stdin)
    mode = "exec" if task["operation"] == "execute" else "eval"
    tree = ast.fix_missing_locations(Guards().visit(ast.parse(task["source"], mode=mode)))
    environment = {"__builtins__": {}, "_invoke": invoke, "_append": append, "_append_receiver": append_receiver, "_add": add, "_add_receiver": add_receiver, "_join": join, "_join_receiver": join_receiver, "_binary": binary, "_inplace": inplace, "_bounded": bounded, "_tick": tick, "_enter": enter, "_raise_value_error": raise_value_error, **allowed}
    code = compile(tree, "<inquiry>", mode, optimize=0)
except Exception as exc:
    result = {"status": "fault", "code": "inquiry:instrumentation:" + type(exc).__name__}
else:
    try:
        if mode == "exec":
            exec(code, environment, environment)
            result = {"status": "returned", "value": encode(bounded(environment["result"]))} if "result" in environment else {"status": "unresolved", "code": "inquiry:no_result"}
        else:
            result = {"status": "returned", "value": encode(bounded(eval(code, environment, environment)))}
    except Limit as exc:
        result = {"status": "refused", "code": "inquiry:runtime_limit:" + str(exc)}
    except MemoryError:
        result = {"status": "fault", "code": "inquiry:runtime_memory"}
    except Exception as exc:
        message = str(exc)
        result = {"status": "raised", "exception": {"type": type(exc).__name__, "message": message}} if len(message) <= 2048 else {"status": "refused", "code": "inquiry:runtime_limit:exception_message"}
print(json.dumps(result, allow_nan=False))
'''


def expression_policy(source: str) -> str:
    """Name the bounded expression's admission or exact unsupported syntax; never evaluate."""
    if type(source) is not str or len(source) > MAX_SOURCE:
        return "inquiry:source_limit"
    try:
        tree = ast.parse(source, mode="eval")
    except (SyntaxError, ValueError, RecursionError):
        return "inquiry:expression_syntax"
    return _node_policy(list(ast.walk(tree)), set(NAMES), set(NAMES), False)


def _target_roots(target: ast.expr) -> set[str] | None:
    """Names whose storage an assignment can change; computed bases are unsupported."""
    if isinstance(target, ast.Name):
        return {target.id}
    if isinstance(target, (ast.List, ast.Tuple)):
        found = [_target_roots(item) for item in target.elts]
        return None if any(item is None for item in found) else set().union(*(item for item in found if item is not None))
    while isinstance(target, ast.Subscript):
        target = target.value
    return {target.id} if isinstance(target, ast.Name) else None


def _execution_context(source: str) -> str | tuple[list[ast.AST], set[str], set[str]]:
    """Run execution's ordered whole-source preflight before node capability checks."""
    if type(source) is not str or len(source) > MAX_SOURCE:
        return "inquiry:source_limit"
    try:
        tree = ast.parse(source, mode="exec")
    except (SyntaxError, ValueError, RecursionError):
        return "inquiry:execution_syntax"
    nodes = list(ast.walk(tree))
    functions = [node.name for node in nodes if isinstance(node, ast.FunctionDef)]
    if len(functions) > 8 or len(functions) != len(set(functions)):
        return "inquiry:function_declarations"
    protected = set(NAMES) | set(functions) | {"ValueError"}
    stores = {node.id for node in nodes if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)}
    arguments = {node.arg for node in nodes if isinstance(node, ast.arg)}
    bindings = stores | arguments
    if bindings & protected or set(functions) & (set(NAMES) | {"ValueError"}):
        return "inquiry:protected_binding"
    names = set(NAMES) | bindings | set(functions)
    if any(name.startswith("_") or "__" in name for name in names):
        return "inquiry:private_name"
    for node in nodes:
        if isinstance(node, ast.FunctionDef) and (node.decorator_list or not _inert_annotation(node.returns) or getattr(node, "type_params", ())):
            return "inquiry:function_shape"
        if isinstance(node, ast.arg) and not _inert_annotation(node.annotation):
            return "inquiry:function_shape"
        if isinstance(node, ast.AugAssign) and not isinstance(node.target, ast.Name):
            return "inquiry:augmented_target"
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, (ast.AugAssign, ast.For)) else []
        for target in targets:
            roots = _target_roots(target)
            if roots is None:
                return "inquiry:assignment_target"
            if roots & protected:
                return "inquiry:protected_binding"
    return nodes, names, set(NAMES) | set(functions)


def execution_policy(source: str) -> str:
    """A closed statement/call capability grammar for a self-contained experiment."""
    context = _execution_context(source)
    return context if isinstance(context, str) else _node_policy(*context, True)


def _inert_annotation(node: ast.expr | None) -> bool:
    """Only builtin type-name annotations belong to this closed experiment grammar."""
    return node is None or isinstance(node, ast.Name) and node.id in ANNOTATION_TYPES


def _value_error_raise(node: ast.Raise) -> bool:
    """The sole exception capability: a direct raise with positional expressions."""
    call = node.exc
    return (node.cause is None and isinstance(call, ast.Call)
            and isinstance(call.func, ast.Name) and call.func.id == "ValueError"
            and not call.keywords and not any(isinstance(argument, ast.Starred) for argument in call.args))


def _join_shape(node: ast.Call) -> bool:
    """The direct join capability has one positional iterable and no expanded values."""
    return len(node.args) == 1 and not isinstance(node.args[0], ast.Starred) and not node.keywords


def _node_failures(nodes: list[ast.AST], names: set[str], calls: set[str], statements: bool) -> Iterator[dict]:
    """Canonical ordered checks; contextual append/add/join/ValueError sites grant no other calls."""
    if len(nodes) > (512 if statements else MAX_NODES):
        yield {"code": "inquiry:execution_size" if statements else "inquiry:expression_size", "node": None}
        return
    allowed = _NODES + _STATEMENTS if statements else _NODES
    append_sites = {id(node.func) for node in nodes if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute) and node.func.attr == "append"} if statements else set()
    add_sites = {id(node.func) for node in nodes if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and node.func.attr == "add"} if statements else set()
    join_sites = {id(node.func) for node in nodes if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Attribute) and node.func.attr == "join"} if statements else set()
    method_sites = append_sites | add_sites | join_sites
    raise_sites = {id(node.exc) for node in nodes if isinstance(node, ast.Raise) and _value_error_raise(node)} if statements else set()
    raise_names = {id(node.func) for node in nodes if isinstance(node, ast.Call) and id(node) in raise_sites}
    for node in nodes:
        if not isinstance(node, allowed):
            yield {"code": f"inquiry:syntax_not_allowed:{type(node).__name__}", "node": node}
        if isinstance(node, ast.Raise) and not _value_error_raise(node):
            yield {"code": "inquiry:raise_shape", "node": node}
        if isinstance(node, ast.Name) and node.id not in names and id(node) not in raise_names:
            yield {"code": f"inquiry:name_not_allowed:{node.id}", "node": node}
        if isinstance(node, ast.Attribute) and id(node) not in method_sites:
            yield {"code": "inquiry:attribute_not_allowed", "node": node}
        if isinstance(node, ast.Call) and id(node.func) in join_sites and not _join_shape(node):
            yield {"code": "inquiry:join_shape", "node": node}
        if isinstance(node, ast.Call) and id(node) not in raise_sites and id(node.func) not in method_sites and (not isinstance(node.func, ast.Name) or node.func.id not in calls):
            yield {"code": "inquiry:call_not_allowed", "node": node}
        if isinstance(node, ast.Compare):
            operands = [node.left, *node.comparators]
            for index, operation in enumerate(node.ops):
                if isinstance(operation, (ast.Is, ast.IsNot)):
                    pair = operands[index:index + 2]
                    singleton = any(isinstance(operand, ast.Constant) and (operand.value is None or type(operand.value) is bool) for operand in pair)
                    if not singleton and not all(_identity_operand(operand) for operand in pair):
                        yield {"code": "inquiry:identity_scope", "node": node}
        if isinstance(node, ast.keyword) and node.arg is None or isinstance(node, ast.Dict) and None in node.keys:
            yield {"code": "inquiry:unpacking_not_allowed", "node": node}
        if isinstance(node, ast.Constant):
            value = node.value
            if value is not None and type(value) not in (bool, int, float, str):
                yield {"code": "inquiry:literal_type", "node": node}
            if type(value) is str and len(value) > 256 or type(value) is int and value.bit_length() > 256:
                yield {"code": "inquiry:literal_size", "node": node}


def _node_policy(nodes: list[ast.AST], names: set[str], calls: set[str], statements: bool) -> str:
    """Keep the first-code decision while diagnostics may inspect later failures."""
    return next(_node_failures(nodes, names, calls, statements), {"code": "admitted"})["code"]


def _located_failure(source: str, failure: dict) -> dict:
    """Preserve exact AST byte coordinates; never substitute a rewritten expression."""
    node = failure["node"]
    segment = ast.get_source_segment(source, node)
    snippet = segment if segment is not None and len(segment) <= 256 else None
    return {
        "code": failure["code"], "node_type": type(node).__name__,
        "line": getattr(node, "lineno", None), "column": getattr(node, "col_offset", None),
        "end_line": getattr(node, "end_lineno", None), "end_column": getattr(node, "end_col_offset", None),
        "snippet": snippet,
        "snippet_status": "exact" if snippet is not None else "unavailable" if segment is None else "omitted_size",
    }


def execution_diagnostics(source: str) -> dict:
    """Bounded source evidence from the same preflight and node checks as execution."""
    context = _execution_context(source)
    result: dict = {"code": context if isinstance(context, str) else "admitted",
              "source_sha256": hashlib.sha256(source.encode("utf-8", errors="surrogatepass")).hexdigest() if type(source) is str else None,
              "coverage": "preflight_only", "diagnostics": [], "omitted": None}
    if isinstance(context, str):
        return result
    sites = []
    seen = set()
    for failure in _node_failures(*context, True):
        if result["code"] == "admitted":
            result["code"] = failure["code"]
        if failure["node"] is None:
            return result
        located = _located_failure(source, failure)
        # Several checks can name the same AST site; retain its first refusal.
        key = id(failure["node"])
        if key not in seen:
            seen.add(key)
            sites.append(located)
    result.update({"coverage": "bounded" if len(sites) > 8 else "complete",
                   "diagnostics": sites[:8], "omitted": max(0, len(sites) - 8)})
    return result


def _identity_operand(node: ast.expr) -> bool:
    """Type objects and None/bool singletons keep identity under the expression guards."""
    if isinstance(node, ast.Constant):
        return node.value is None or type(node.value) is bool
    if isinstance(node, ast.Name):
        return node.id in {"bool", "int", "float", "str", "list", "tuple", "dict", "set", "frozenset", "range", "type"}
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "type" and len(node.args) == 1 and not node.keywords


def _compile(source: str) -> dict:
    """Observe compilation only; even syntactically valid source is never executed."""
    try:
        compile(source, "<inquiry>", "exec")
    except SyntaxError as exc:
        return {"status": "compile_error", "diagnostic": {
            "type": type(exc).__name__, "message": exc.msg, "line": exc.lineno,
            "offset": exc.offset, "text": exc.text,
        }}
    except (ValueError, RecursionError, MemoryError) as exc:
        return {"status": "fault", "code": "inquiry:compiler:" + type(exc).__name__}
    return {"status": "compiled", "executed": False}


def _typed(value: object, depth: int = 0) -> bool:
    """Recognize the worker's value codec without collapsing its Python type distinctions."""
    if not isinstance(value, dict) or depth > 16:
        return False
    kind, scalar = value.get("type"), value.get("value")
    if type(kind) is not str:
        return False
    if kind in {"NoneType", "bool", "str"}:
        return type(scalar) is {"NoneType": type(None), "bool": bool, "str": str}[kind]
    if kind == "type":
        return type(scalar) is str and scalar in {"bool", "int", "float", "str", "list", "tuple", "dict", "set", "frozenset", "range", "type", "NoneType"}
    if kind in {"int", "float"}:
        if type(scalar) is not str or len(scalar) > 1300:
            return False
        try:
            return str(int(scalar)) == scalar if kind == "int" else float.fromhex(scalar).hex() == scalar
        except ValueError:
            return False
    if kind == "range":
        return all(type(value.get(key)) is int for key in ("start", "stop", "step")) and value["step"] != 0
    items = value.get("items")
    if kind not in {"list", "tuple", "set", "frozenset", "dict"} or not isinstance(items, list) or len(items) > 128:
        return False
    if kind == "dict":
        return all(isinstance(pair, list) and len(pair) == 2 and all(_typed(item, depth + 1) for item in pair) for pair in items)
    return all(_typed(item, depth + 1) for item in items)


def _observed(observation: object, operation: str) -> bool:
    """A completed, typed observation can be retained; a fault or absence cannot."""
    if not isinstance(observation, dict):
        return False
    status = observation.get("status")
    if type(operation) is not str or type(status) is not str:
        return False
    if operation == "compile" or operation == "execute" and status == "compile_error":
        if status == "compiled":
            return observation.get("executed") is False
        detail = observation.get("diagnostic")
        return status == "compile_error" and isinstance(detail, dict) and all(type(detail.get(key)) is str for key in ("type", "message"))
    if operation not in {"evaluate", "execute"}:
        return False
    if status == "returned":
        return _typed(observation.get("value"))
    detail = observation.get("exception")
    return status == "raised" and isinstance(detail, dict) and all(type(detail.get(key)) is str for key in ("type", "message"))


def _evaluate(source: str) -> dict:
    """Run an admitted primitive expression under the existing sandbox and a wall timeout."""
    policy = expression_policy(source)
    if policy != "admitted":
        return {"status": "refused", "code": policy}
    return _runtime(source, "evaluate")


def _execute(source: str) -> dict:
    """Compile, admit and run a bounded algorithm experiment without an answer oracle."""
    compiled = _compile(source)
    if compiled["status"] != "compiled":
        return compiled
    policy = execution_policy(source)
    if policy != "admitted":
        return {"status": "refused", "code": policy}
    return _runtime(source, "execute")


def _runtime(source: str, operation: str) -> dict:
    """One shared sandbox/timeout/codec boundary for expression and statement experiments."""
    with tempfile.TemporaryDirectory(prefix="uroboros-inquiry-") as temporary:
        root = Path(temporary)
        # No site packages or current-directory imports; fixed hash seed makes collection
        # iteration's environment explicit, unlike -I which would ignore that setting.
        command = detective.sandboxed([sys.executable, "-S", "-P", "-B", "-c", _WORKER], root)
        try:
            done = subprocess.run(
                command, input=json.dumps({"source": source, "operation": operation}), cwd=root, text=True,
                capture_output=True, check=False, timeout=TIMEOUT, env={"PYTHONHASHSEED": "0"},
            )
        except subprocess.TimeoutExpired:
            return {"status": "fault", "code": "inquiry:runtime_timeout"}
        except OSError as exc:
            return {"status": "fault", "code": "inquiry:runtime_os:" + type(exc).__name__}
    if done.returncode:
        return {"status": "fault", "code": f"inquiry:runtime_exit:{done.returncode}", "stderr": done.stderr[:2048]}
    try:
        result = json.loads(done.stdout)
        identities.candidate_key(result)
    except ValueError:
        return {"status": "unknown", "code": "inquiry:runtime_unreadable"}
    if not isinstance(result, dict) or type(result.get("status")) is not str or result["status"] not in {"returned", "raised", "refused", "fault", "unresolved"}:
        return {"status": "unknown", "code": "inquiry:runtime_shape"}
    if result["status"] in {"returned", "raised"} and not _observed(result, operation):
        return {"status": "unknown", "code": "inquiry:runtime_shape"}
    if result["status"] in {"refused", "fault", "unresolved"} and type(result.get("code")) is not str:
        return {"status": "unknown", "code": "inquiry:runtime_shape"}
    return result


def _digest(value: object) -> str:
    return hashlib.sha256(identities.candidate_key(value).encode()).hexdigest()


def _experiment_key(basis: str, operation: str, source: str) -> str:
    return _digest({"basis": basis, "operation": operation, "source": source})


def _fact_key(experiment: str, operation: str, basis: str) -> tuple[str, str]:
    """Use a current execution to ground a typed candidate on its own contract."""
    return experiment, basis if operation == "execute" else ""


def _execute_origin(fact: dict, selection: dict) -> dict:
    """Bind the exact envelope to the observed fact for same-basis cache reuse."""
    payload = {key: value for key, value in fact.items() if key != "execution_origin"}
    return {"selection": copy.deepcopy(selection), "digest": _digest({"fact": payload, "selection": selection})}


def _hypothesis_id(hypothesis: dict) -> str:
    """An immutable identity binds the hypothetical frame and its harness provenance."""
    return "hypothesis:" + _digest({key: value for key, value in hypothesis.items() if key != "id"})


def _check_disposition(observation: dict) -> str:
    """Name only the experiment's result; never decide the prose hypothesis."""
    status = observation.get("status")
    if status in {"compiled", "returned"}:
        return "compatible_with_this_check"
    if status == "compile_error":
        return "compiler_rejected_source"
    if status == "raised":
        exception = observation.get("exception") or {}
        return "counterexample_to_experiment_assertion" if exception.get("type") == "AssertionError" else "observed_exception"
    return "unresolved"



def _source_contract(operation: str, source: str) -> str:
    """Reject empty/file-only execute selections; never open or infer a file's contents."""
    if operation == "execute" and (not source.strip() or re.fullmatch(r"[\w./\\-]+\.py", source.strip())):
        return "inquiry:inline_source_required"
    return "admitted"


def _static_refusal(operation: str, source: str) -> dict | None:
    """Recomputable tool limitation, not a behavioral observation or transient fault.

    Compile errors retain the compiler's diagnostic path. Runtime limits, missing
    results, transport failures and exceptions are deliberately not cached here.
    """
    code = _source_contract(operation, source)
    if code == "admitted":
        if operation == "evaluate":
            code = expression_policy(source)
        elif operation == "execute":
            if _compile(source)["status"] != "compiled":
                return None
            code = execution_policy(source)
            if code == "inquiry:execution_syntax":
                return None
    return None if code == "admitted" else {"status": "refused", "code": code}


def _repair_context(repair: dict) -> dict:
    """Compatibility entry for the unchanged baseline repair projection."""
    return rendering.repair_context(repair, "record")


def _feedback(observation: dict) -> str | None:
    """Explain how to revise an unsupported experiment without supplying its answer."""
    code = observation.get("code", "")
    if code == "inquiry:inline_source_required":
        return "Write the actual Python program in source, not a filename or path. Define the target function with its fixed signature, then call it on a concrete input and assign the output to result. No file is opened by this tool."
    if code == "inquiry:private_name":
        return "Use public local names without a leading underscore or double underscore; private names are reserved by the observer."
    if code == "inquiry:attribute_not_allowed":
        return "Use indexing, allowed builtins and explicit loops. Only direct list.append(value), set.add(value) and bounded str.join(iterable) are admitted attribute operations; do not extract methods or reference a module/file."
    if code == "inquiry:runtime_limit:add_receiver":
        return "Use direct set.add(value) on an exact builtin set receiver. The set may contain at most 128 members; an equal member may be added at that limit. Python hashing, equality, unhashable-value errors and the None return are unchanged. No extracted method or arbitrary attribute access is supported."
    if code in {"inquiry:join_shape", "inquiry:runtime_limit:join_receiver", "inquiry:runtime_limit:join_iterable", "inquiry:runtime_limit:join_item"}:
        return "Use direct str.join(iterable) with exactly one positional argument and no keywords or starred values. The receiver must be an exact string; iterable must be an exact list, tuple or string containing exact strings. Existing value and collection bounds apply; joined output is limited to 2048 characters."
    if code == "inquiry:function_shape":
        return "Use plain functions without decorators or type parameters. Parameter and return annotations may only be builtin type names (" + ", ".join(ANNOTATION_TYPES) + ") or omitted. Calls, attributes and composite annotation expressions are outside this experiment grammar."
    if code == "inquiry:raise_shape":
        return "Only direct raise ValueError(...) with positional expression arguments is supported. Do not use bare raise, a cause, keyword/starred arguments, another exception class, or the constructor as a separate value."
    if observation.get("code") == "inquiry:no_result":
        return "The experiment completed without binding result. Call your function with concrete inputs that test your claim and assign its output to result. Defining a function alone does not produce a result observation."
    if observation.get("status") == "refused":
        return "Revise the source or operation to fit the stated experiment grammar and bounds. This refusal describes the tool, not whether your intended algorithm is correct. Repeating the identical source and operation cannot resolve it."
    return None


def _references(refs: object, proposals: dict, operation: str, source: str, basis: str) -> bool:
    """Checks and facts may refer only to their exact same-basis hypothetical construction."""
    return isinstance(refs, list) and all(
        type(ref) is str and ref in proposals and proposals[ref]["operation"] == operation and proposals[ref]["source"] == source and proposals[ref]["basis"] == basis
        for ref in refs
    )


def _knowledge(memory: object, basis: str, runtime: dict, *, unit=None, qualname=None) -> dict | str:
    """Reuse exact closed experiments; partition proposed applicability by contract basis."""
    empty = {"facts": [], "hypotheses": [], "checks": [], "historical_hypotheses": [], "historical_checks": [], "constraints": []}
    if memory is None:
        return empty
    if type(memory) is not dict:
        return "inquiry:memory_invalid"
    try:
        identities.candidate_key(memory)
    except ValueError:
        return "inquiry:memory_invalid"
    if identities.candidate_key(memory.get("runtime")) != identities.candidate_key(runtime):
        return empty
    if memory.get("format") != FORMAT or memory.get("scope") != _digest(runtime):
        return "inquiry:memory_invalid"
    knowledge = memory.get("knowledge")
    if not isinstance(knowledge, dict) or any(not isinstance(knowledge.get(key), list) for key in empty):
        return "inquiry:memory_invalid"
    proposals = {}
    hypotheses = knowledge["historical_hypotheses"] + knowledge["hypotheses"]
    for hypothesis in hypotheses:
        if not isinstance(hypothesis, dict) or hypothesis.get("standing") != "proposed" or hypothesis.get("frame") != "hypothetical":
            return "inquiry:memory_invalid"
        if any(type(hypothesis.get(key)) is not str for key in ("id", "claim", "source", "operation", "basis")) or not hypothesis["basis"]:
            return "inquiry:memory_invalid"
        parent = hypothesis.get("revision_of")
        if parent is not None and (type(parent) is not str or parent not in proposals or proposals[parent]["basis"] != hypothesis["basis"]):
            return "inquiry:memory_invalid"
        if "revision_of" not in hypothesis or hypothesis["id"] in proposals or hypothesis["id"] != _hypothesis_id(hypothesis):
            return "inquiry:memory_invalid"
        proposals[hypothesis["id"]] = hypothesis
    scope = _digest(runtime)
    seen_facts = set()
    for fact in knowledge["facts"]:
        if not isinstance(fact, dict) or fact.get("standing") != "observed" or fact.get("scope") != scope or type(fact.get("basis")) is not str or not fact["basis"] or identities.candidate_key(fact.get("runtime")) != identities.candidate_key(runtime):
            return "inquiry:memory_invalid"
        operation, source, observation = fact.get("operation"), fact.get("source"), fact.get("observation")
        if type(source) is not str or not _observed(observation, operation):
            return "inquiry:memory_invalid"
        if fact.get("experiment") != _experiment_key(scope, operation, source):
            return "inquiry:memory_invalid"
        fact_key = _fact_key(fact["experiment"], operation, fact["basis"])
        if fact_key in seen_facts:
            return "inquiry:memory_invalid"
        seen_facts.add(fact_key)
        if "execution_origin" in fact:
            origin = fact["execution_origin"]
            if (operation != "execute" or not isinstance(origin, dict) or not isinstance(origin.get("selection"), dict)
                    or identities.candidate_key(origin) != identities.candidate_key(_execute_origin(fact, origin["selection"]))):
                return "inquiry:memory_invalid"
        if not _references(fact.get("assumption_refs"), proposals, operation, source, fact.get("basis")):
            return "inquiry:memory_invalid"
        if fact.get("basis") == basis and unit is not None and "representation" in fact:
            if not isinstance(qualname, str):
                return "inquiry:memory_invalid"
            try:
                representation = observer_bindings.validate(unit, qualname, fact["representation"])
            except ValueError:
                return "inquiry:memory_invalid"
            if representation["rendered_source"] != source:
                return "inquiry:memory_invalid"
    seen_constraints = set()
    fact_keys = {fact["experiment"] for fact in knowledge["facts"]}
    for constraint in knowledge["constraints"]:
        if not isinstance(constraint, dict) or constraint.get("standing") != "tool_constraint" or constraint.get("scope") != scope:
            return "inquiry:memory_invalid"
        operation, source = constraint.get("operation"), constraint.get("source")
        if operation not in ("compile", "evaluate", "execute") or type(source) is not str or len(source) > MAX_SOURCE:
            return "inquiry:memory_invalid"
        key = _experiment_key(scope, operation, source)
        expected = _static_refusal(operation, source)
        if expected is None or constraint.get("experiment") != key or key in seen_constraints or key in fact_keys:
            return "inquiry:memory_invalid"
        if identities.candidate_key(constraint.get("observation")) != identities.candidate_key(expected):
            return "inquiry:memory_invalid"
        if constraint.get("feedback") != _feedback(expected):
            return "inquiry:memory_invalid"
        provenance = constraint.get("provenance")
        if not isinstance(provenance, dict) or type(provenance.get("transcript")) is not str or type(provenance.get("episode")) is not int or provenance["episode"] < 0:
            return "inquiry:memory_invalid"
        seen_constraints.add(key)
    if unit is not None and isinstance(_request_exclusions(knowledge["constraints"], basis, unit, qualname), str):
        return "inquiry:memory_invalid"
    checks = knowledge["historical_checks"] + knowledge["checks"]
    for check in checks:
        if not isinstance(check, dict) or type(check.get("basis")) is not str or check.get("scope") != scope:
            return "inquiry:memory_invalid"
        operation, source, observation = check.get("operation"), check.get("source"), check.get("observation")
        if type(source) is not str or type(operation) is not str or operation not in {"compile", "evaluate", "execute"} or not isinstance(observation, dict) or type(observation.get("status")) is not str:
            return "inquiry:memory_invalid"
        unresolved = observation.get("status") in {"refused", "fault", "unknown", "unresolved"} and type(observation.get("code")) is str
        if not _observed(observation, operation) and not unresolved:
            return "inquiry:memory_invalid"
        if check.get("experiment") != _experiment_key(scope, operation, source) or check.get("disposition") != _check_disposition(observation):
            return "inquiry:memory_invalid"
        if not _references(check.get("assumption_refs"), proposals, operation, source, check["basis"]):
            return "inquiry:memory_invalid"
    try:
        identities.candidate_key(knowledge)
    except ValueError:
        return "inquiry:memory_invalid"
    return copy.deepcopy({
        "facts": knowledge["facts"],
        "constraints": knowledge["constraints"],
        "hypotheses": [row for row in hypotheses if row["basis"] == basis],
        "checks": [row for row in checks if row["basis"] == basis],
        "historical_hypotheses": [row for row in hypotheses if row["basis"] != basis],
        "historical_checks": [row for row in checks if row["basis"] != basis],
    })


def _request_exclusions(constraints, basis, unit, qualname):
    """Project original source only from a freshly checked same-basis binding proof."""
    exclusions = []
    for row in constraints:
        if "representation" not in row:
            continue
        if type(row.get("basis")) is not str or not row["basis"] or row.get("operation") != "execute":
            return "inquiry:memory_invalid"
        if row["basis"] != basis:
            continue
        if not isinstance(qualname, str):
            return "inquiry:memory_invalid"
        try:
            represented = observer_bindings.validate(unit, qualname, row["representation"])
        except ValueError:
            return "inquiry:memory_invalid"
        if represented["rendered_source"] != row["source"]:
            return "inquiry:memory_invalid"
        if represented["source"] != row["source"]:
            exclusions.append({"operation": "execute", "source": represented["source"]})
    return exclusions


def investigate(contract, qualname, repair, folder, model_key, *, chat=None, budget=2, memory=None, inquiry_render="record", learning_memory=None) -> dict:
    """Select bounded experiments, retain their actual observations, and save every episode."""
    folder = Path(folder)
    runtime = {
        "implementation": sys.implementation.name, "version": sys.version,
        "executable": sys.executable, "platform": sys.platform,
        "hash_seed": "0", "site": False, "safe_path": True,
        "sandbox": detective.sandbox_state(), "policy": POLICY,
        "worker_digest": hashlib.sha256(_WORKER.encode()).hexdigest(),
        "source_representation": {"format": inquiry_schema.FORMAT,
                                  "implementation_sha256": hashlib.sha256(Path(inquiry_schema.__file__).read_bytes()).hexdigest(),
                                  "construction_sha256": hashlib.sha256(Path(inquiry_slots.__file__).read_bytes()).hexdigest(),
                                  "observer_bindings": observer_bindings.policy_identity()},
        "policy_digest": _digest({
            "definitions": [inspect.getsource(function) for function in (expression_policy, execution_policy, _execution_context, _node_policy, _node_failures, _identity_operand, _target_roots, _inert_annotation, _value_error_raise, _join_shape, _source_contract, _static_refusal)],
            "names": list(NAMES), "nodes": [node.__name__ for node in (*_NODES, *_STATEMENTS)],
            "annotation_types": list(ANNOTATION_TYPES),
            "source_limit": MAX_SOURCE, "node_limit": MAX_NODES, "timeout": TIMEOUT,
        }),
    }
    scope = _digest(runtime)
    result: dict = {
        "format": FORMAT, "status": "refused", "basis": None, "scope": scope, "runtime": runtime,
        "episodes": [], "knowledge": {"facts": [], "hypotheses": [], "checks": [], "historical_hypotheses": [], "historical_checks": [], "constraints": []}, "residuals": [],
        "construction_feedback": None, "constructions": [],
    }
    transcript = folder / "inquiry.json"
    result["transcript"] = str(transcript)
    if transcript.exists():
        result["residuals"].append({"code": "inquiry:out_exists"})
        return result

    learning_session = None

    def finish(status: str) -> dict:
        result["status"] = status
        if learning_session is not None:
            result["residuals"].extend(learning_session.residuals())
        try:
            folder.mkdir(parents=True, exist_ok=True)
            transcript.write_text(json.dumps(result, indent=1, ensure_ascii=False, allow_nan=False))
        except (OSError, ValueError) as exc:
            result["status"] = "fault"
            result["residuals"].append({"code": "inquiry:transcript:" + type(exc).__name__})
        return result

    if type(budget) is not int or not 0 <= budget <= MAX_BUDGET:
        result["residuals"].append({"code": "inquiry:budget_invalid"})
        return finish("refused")
    if type(contract) is not dict or type(repair) is not dict or type(qualname) is not str or not qualname:
        result["residuals"].append({"code": "inquiry:input_invalid"})
        return finish("refused")
    try:
        basis = _digest({"contract": contract, "function": qualname, "runtime": runtime})
        identities.candidate_key(repair)
    except ValueError:
        result["residuals"].append({"code": "inquiry:input_invalid"})
        return finish("refused")
    result["basis"] = basis
    result["repair"] = copy.deepcopy(repair)
    from . import contract as contracts
    from . import learning
    from .inquiry_learning import Session

    try:
        learning_session = Session(contract, qualname, learning_memory, rejected=repair.get("rejected", ()))
    except (ValueError, TypeError) as error:
        result["residuals"].append({"code": "inquiry:learning_memory_invalid" if str(error) == "learning_memory_invalid" else "inquiry:input_invalid"})
        return finish("refused")
    result["learning"] = learning_session.record()
    result["learning_feedback"] = learning_session.feedback()
    result["behavior_exclusions"] = learning_session.exclusions(result)
    try:
        repair_context = rendering.repair_context(repair, inquiry_render)
    except ValueError as error:
        result["residuals"].append({"code": str(error)})
        return finish("refused")
    result["request_representation"] = {"source": inquiry_schema.FORMAT, "repair_render": inquiry_render,
                                        "repair_context": copy.deepcopy(repair_context)}
    knowledge = _knowledge(memory, basis, runtime, unit=contract, qualname=qualname)
    if isinstance(knowledge, str):
        result["residuals"].append({"code": knowledge})
        return finish("refused")
    result["knowledge"] = knowledge
    from . import inquiry_candidate, inquiry_definition

    definition = inquiry_definition.offer(contract, qualname, repair, learning_memory=learning_session.ledger) if budget else None
    if definition is not None and definition.get("code") != "inquiry_definition:no_failed_candidate":
        result["definition_offer"] = definition

    def assess_construction():
        selected = learning_session.assess(result)
        result["learning"] = learning_session.record()
        result["learning_feedback"] = learning_session.feedback()
        result["behavior_exclusions"] = learning_session.exclusions(result)
        return inquiry_candidate.feedback(selected)

    if knowledge["facts"]:
        result["construction_feedback"] = assess_construction()
    restored_requests = inquiry_schema.restore_constraints(memory, inquiry_schema.frame(contract, qualname), basis, scope)
    if restored_requests["status"] != "ready":
        result["residuals"].append({"code": restored_requests["code"]})
        return finish("refused")
    result["request_constraints"] = restored_requests["constraints"]
    result["residuals"].extend(restored_requests["residuals"])
    restored_constructions = inquiry_schema.restore_constructions(memory, contract, qualname, basis, scope)
    if restored_constructions["status"] != "ready":
        result["residuals"].append({"code": restored_constructions["code"]})
        return finish("refused")
    result["construction_constraints"] = restored_constructions["constraints"]
    facts = {_fact_key(fact["experiment"], fact["operation"], fact["basis"]): fact for fact in knowledge["facts"]}
    constraints = {row["experiment"]: row for row in knowledge["constraints"]}
    for index in range(budget):
        feedback = rendering.request_feedback(knowledge["constraints"], scope)
        if isinstance(feedback, str):
            result["residuals"].append({"code": feedback})
            return finish("refused")
        original_exclusions = _request_exclusions(knowledge["constraints"], basis, contract, qualname)
        if isinstance(original_exclusions, str):
            result["residuals"].append({"code": original_exclusions})
            return finish("refused")
        request_exclusions = [{"operation": "execute", "source": row["source"]} for row in result["request_constraints"]]
        behavior = learning_session.exclusions(result)
        result["behavior_exclusions"] = behavior
        exclusions = list({identities.candidate_key(row): row for row in (
            feedback["exclusions"] + original_exclusions + request_exclusions + behavior["source_exclusions"]
        )}.values())
        construction_exclusions = list({identities.candidate_key(holes): holes for holes in (
            [row["holes"] for row in result["construction_constraints"]] + behavior["construction_exclusions"]
        )}.values())
        behavior_context = {
            "standing": behavior["standing"], "source_choices": len(behavior["source_exclusions"]),
            "construction_tuples": len(behavior["construction_exclusions"]), "coverage": behavior["coverage"],
            "guidance": "The decode form excludes these exact recorded choices because their freshly reconstructed typed candidates contradicted current destination premises. Changing only claim or revision_of does not change the excluded implementation. Revise source using learning_feedback. Other input calls and unrecorded source variants are outside this behavior projection; their behavior must still be checked.",
        }
        planned = inquiry_schema.request(contract, qualname,
                                         revision_ids=[hypothesis["id"] for hypothesis in knowledge["hypotheses"]],
                                         exclusions=exclusions,
                                         construction_exclusions=construction_exclusions,
                                         definition=definition)
        if planned["status"] != "ready":
            result["residuals"].append({"code": planned["code"]})
            return finish("refused")
        form = planned["form"]
        construction_task = (
            "Choose try_definition to submit the displayed confirmed expression for repair, or construct to try your own implementation. The recorded observations cover one input. The selected candidate still needs admission."
            if "try_definition" in planned["construction"] else
            "When repairing code, first use construct to propose a checkable implementation in the declared holes."
        )
        prompt = json.dumps({
            "construction_task": construction_task + " Supply ordinary Python source fragments, not JSON AST and not a whole function for a body or expression hole. The harness supplies the fixed scaffold, compiles it, and checks retained input points before your next selection. Use the counterexamples to revise within the remaining budget. If a smaller experiment is needed, the other operations remain available. Keep construction source in the observer's language: explicit loops instead of comprehensions, direct list.append or set.add instead of other mutating methods, plain strings instead of f-strings, and only direct raise ValueError(...) for exceptions. These are tool capabilities, not the intended algorithm. Compiling alone never establishes correctness.",
            "construction": planned["construction"],
            "construction_refusals": result["construction_constraints"],
            "task": "Investigate the current difficulty with your own discriminating experiment; there is no expected-answer oracle. Execute replies use definition (complete Python function text beginning with the fixed header) and call (the target called with concrete Python literals), plus claim and revision_of. The harness appends result = call. Do not supply a filename or JSON AST. Compile/evaluate/hypothesize/stop replies use source, claim and revision_of. Compiler/runtime facts have only their recorded scope. Hypotheses are not correctness verdicts. Use earlier diagnostics to revise the next question.",
            "contract": contract, "function": qualname, "repair": repair_context,
            "request_representation": {"format": inquiry_schema.FORMAT, "frame": planned["frame"], "guarantee": planned["guarantee"],
                                       "residuals": planned["residuals"], "repair_render": inquiry_render},
            "refusal_feedback": feedback,
            "representation_refusals": [{"code": row["observation"]["code"], "reason": row["reason"],
                                          "operation": "execute", "source": row["source"]}
                                         for row in result["request_constraints"]],
            "basis": basis,
            "construction_feedback": result["construction_feedback"],
            "learning_feedback": result["learning_feedback"],
            **({"proposal_points": learning.display_proposal(proposal)}
               if (proposal := learning.proposal_context(repair, contracts.contract_digest(contract), qualname)) is not None else {}),
            "behavior_exclusions": behavior_context,
            "hypothetical_frames": "Keep alternatives proposed. To revise one, choose its known current-basis id as revision_of and supply your new source and claim. Historical frames are not applicable to this intent. Runtime facts can be reused only for their exact source/runtime check. Compilation/returning checks only that experiment; an assertion failure does not automatically refute unrelated prose.",
            "allowed_names": NAMES, "expression_policy": POLICY,
            "execute": {
                "statements": ["def", "assignment", "if", "for", "while", "assert", "return", "break", "continue", "raise ValueError(...)"],
                "exceptions": "Only direct raise ValueError(...) with positional expression arguments; no bare raise, cause, keywords, starred arguments, rebinding, separate constructor/value, or handlers.",
                "methods": ["direct list.append(value), with an exact builtin list receiver and at most 128 items",
                            "direct set.add(value), with an exact builtin set receiver and at most 128 members; equal-member additions remain allowed at capacity; native Python hashing/equality, unhashable errors and None return",
                            "direct str.join(iterable): exact str receiver; exactly one positional exact list, tuple or str of exact str items; no keywords/starred values; existing value/collection limits and at most 2048 output characters"],
                "result": "result", "steps": 4096, "function_calls": 256, "annotation_types": ANNOTATION_TYPES,
                "example": {"definition": "def probe(value: int) -> int:\n    return value + 1", "call": "probe(2)"},
                "note": "Choose your own discriminating inputs. Defining a function alone does not produce a result observation; call it and assign the output to result.",
            },
            "unsupported": ["project imports/calls (write a self-contained experiment)", "attribute access other than direct list.append, set.add and bounded str.join", "imports", "comprehensions", "exponentiation", "indirect calls", "builtin/function rebinding", "decorators", "type parameters", "annotations beyond plain builtin type names", "exception handlers", "object identity except types and None/bool singletons"],
            "remaining_selections": budget - index, "knowledge": knowledge,
            "constraint_rule": "Tool constraints reject only that exact source/operation under this policy. Revise your experiment using the recorded feedback; an unchanged refused selection consumes a selection but is not rerun. They never judge the intended algorithm. Runtime faults remain retryable.",
            "episodes": [{**{key: item for key, item in episode.items() if key not in ("selection", "learning_feedback")}, "proposal": episode["selection"].get("value")} for episode in result["episodes"][-1:]],
        }, ensure_ascii=False)
        try:
            selected = local_calls.ask(model_key, prompt, form, "inquiry", chat=chat)
        except (KeyError, ValueError, OSError) as exc:
            result["residuals"].append({"code": "inquiry:selection_fault:" + type(exc).__name__})
            return finish("selection_failed")
        episode: dict = {"index": index, "selection": selected,
                         "behavior_exclusions": copy.deepcopy(behavior_context),
                         "request_representation": {"format": inquiry_schema.FORMAT, "schema_bytes": planned["schema_bytes"],
                                                    "frame": planned["frame"], "exclusions": exclusions,
                                                    "residuals": planned["residuals"], "repair_render": inquiry_render}}
        result["episodes"].append(episode)
        if selected.get("outcome") != "admitted":
            episode["status"] = "selection_failed"
            code = (selected["reason"] if selected.get("reason") == "local_calls:encoding_backend_unsupported"
                    else "inquiry:selection:" + str(selected.get("outcome")))
            result["residuals"].append({"code": code, "episode": index})
            return finish("selection_failed")
        value = selected.get("value")
        try:
            valid = local_calls.matches(value, form)
        except (TypeError, ValueError, RecursionError):
            valid = False
        if not valid or not isinstance(value, dict):
            episode["status"] = "selection_failed"
            result["residuals"].append({"code": "inquiry:selection:schema_violation", "episode": index})
            return finish("selection_failed")
        chose_definition = value["operation"] == "try_definition"
        if chose_definition:
            value = {**value, "holes": planned["construction"]["try_definition"]["holes"]}
        constructed = chose_definition or value["operation"] == "construct"
        rendered = (inquiry_slots.render(contract, qualname, value["holes"]) if constructed
                    else inquiry_schema.render(planned["frame"], value))
        episode["source_rendering"] = {key: item for key, item in rendered.items() if key not in ("contract", "reply")}
        if rendered["status"] != "rendered":
            episode["status"] = "refused"
            episode["observation"] = {"status": "refused", "code": rendered["code"]}
            result["residuals"].append({"code": rendered["code"], "episode": index})
            if constructed:
                constraint = {"holes": copy.deepcopy(value["holes"]), "code": rendered["code"]}
                if constraint not in result["construction_constraints"]:
                    result["construction_constraints"].append(constraint)
                episode["feedback"] = "These source fragments cannot fill and execute the current construction. Resolve the named syntax, scope, fill or observer limitation; no behavior was observed."
                continue
            refusal = inquiry_schema.constraint(planned["frame"], value, basis, scope,
                                                 {"transcript": str(transcript), "episode": index})
            if refusal.get("standing") == "representation_refusal":
                result["request_constraints"].append(refusal)
                episode["feedback"] = refusal["reason"]
            continue
        operation, source, claim = ("compile" if constructed else value["operation"]), rendered["source"], value["claim"]
        if constructed:
            representation = rendered["representation"]
            source = representation["rendered_source"]
        else:
            representation = None
        if operation == "execute":
            representation = observer_bindings.prepare(contract, qualname, source)
            episode["representation"] = representation
            if representation["status"] == "prepared":
                source = representation["rendered_source"]
            else:
                result["residuals"].append({"code": representation["code"], "episode": index})
                # A refused attestation grants no permissions: original text still
                # meets the unchanged static observer boundary below.
                representation = None
        provenance = {"transcript": str(transcript), "episode": index}
        refs = []
        if value["revision_of"] is not None and not claim:
            episode["status"] = "refused"
            result["residuals"].append({"code": "inquiry:empty_revision", "episode": index})
            continue
        if claim:
            hypothesis = {
                "standing": "proposed", "frame": "hypothetical", "revision_of": value["revision_of"],
                "claim": claim, "source": source, "operation": operation,
                "basis": basis, "provenance": {**provenance, "identity": selected.get("identity")},
            }
            if representation is not None:
                hypothesis["representation"] = copy.deepcopy(representation)
            hypothesis["id"] = _hypothesis_id(hypothesis)
            knowledge["hypotheses"].append(hypothesis)
            refs.append(hypothesis["id"])
        episode["assumption_refs"] = refs
        if operation == "stop":
            episode["status"] = "stopped"
            result["residuals"].append({"code": "inquiry:stopped", "detail": claim, "episode": index})
            return finish("stopped")
        if operation == "hypothesize":
            episode["status"] = "proposed"
            continue
        key = _experiment_key(scope, operation, source)
        fact_key = _fact_key(key, operation, basis)
        episode["experiment"] = key
        if fact_key in facts:
            previous = facts[fact_key]
            episode.update({"status": "reused", "observation": copy.deepcopy(previous["observation"]), "origin": previous["provenance"]})
        elif key in constraints:
            prior = constraints[key]
            episode.update({"status": "refusal_reused", "observation": copy.deepcopy(prior["observation"]), "origin": prior["provenance"]})
            result["residuals"].append({"code": prior["observation"]["code"], "episode": index, "reused": True})
        else:
            refusal = _static_refusal(operation, source)
            observation = refusal if refusal is not None else {"compile": _compile, "evaluate": _evaluate, "execute": _execute}[operation](source)
            episode["observation"] = observation
            if refusal is not None:
                constraint = {"standing": "tool_constraint", "experiment": key, "scope": scope,
                              "operation": operation, "source": source, "observation": copy.deepcopy(refusal),
                              "provenance": provenance, "feedback": _feedback(refusal)}
                if representation is not None:
                    constraint.update({"basis": basis, "representation": copy.deepcopy(representation)})
                constraints[key] = constraint
                knowledge["constraints"].append(constraint)
            if _observed(observation, operation):
                episode["status"] = "observed"
                fact = {
                    "standing": "observed", "experiment": key, "basis": basis, "scope": scope, "runtime": runtime,
                    "operation": operation, "source": source, "observation": observation, "provenance": provenance,
                    "assumption_refs": list(refs),
                }
                if representation is not None:
                    fact["representation"] = copy.deepcopy(representation)
                if operation == "execute":
                    fact["execution_origin"] = _execute_origin(fact, value)
                facts[fact_key] = fact
                knowledge["facts"].append(fact)
            else:
                episode["status"] = observation["status"]
                result["residuals"].append({"code": observation["code"], "episode": index})
        feedback = _feedback(episode["observation"])
        if feedback is not None:
            episode["feedback"] = feedback
        if refs:
            knowledge["checks"].append({
                "assumption_refs": list(refs), "basis": basis, "scope": scope, "experiment": key,
                "operation": operation, "source": source, "observation": copy.deepcopy(episode["observation"]),
                "disposition": _check_disposition(episode["observation"]), "provenance": provenance,
                "reused": episode["status"] in {"reused", "refusal_reused"},
                **({"feedback": feedback} if feedback is not None else {}),
                **({"representation": copy.deepcopy(representation)} if representation is not None else {}),
            })
        if constructed and episode["observation"].get("status") == "compiled":
            result["constructions"].append({
                "format": "uroboros.inquiry-construction/1", "basis": basis, "scope": scope,
                "experiment": key, "holes": copy.deepcopy(value["holes"]),
                "source": rendered["source"], "representation": copy.deepcopy(representation),
                "local_names": copy.deepcopy(rendered.get("local_names", {})), "provenance": provenance,
            })
        if knowledge["facts"]:
            result["construction_feedback"] = assess_construction()
            episode["construction_feedback"] = copy.deepcopy(result["construction_feedback"])
            episode["learning_feedback"] = copy.deepcopy(result["learning_feedback"])
            candidate = learning_session.candidate
            if (constructed and candidate["status"] == "proposed" and candidate["provenance"]["experiment"] == key
                    and inquiry_definition.matches_choice(contract, qualname, planned["construction"].get("try_definition"),
                                                          value["holes"], candidate["reply"])):
                return finish("construction_proposed")
    # The line attaches this result to its repair record after return. Retain a
    # snapshot: sharing that mutable record would make the next request cyclic.
    result["residuals"].append({"code": "inquiry:budget_exhausted", "question": copy.deepcopy(repair)})
    return finish("budget_exhausted")
