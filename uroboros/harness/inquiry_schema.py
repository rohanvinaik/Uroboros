"""Compact inquiry requests: a fixed definition envelope, not a Python proof.

``request(unit, qualname, *, revision_ids=(), exclusions=()) -> dict`` compiles
the actual decode form. Execute replies contain ``operation='execute'``,
``definition``, ``call``, ``claim`` and ``revision_of``. Definition text must
start with the compiler-owned exact signature and an indented body; call text
has the target-name call envelope. Filename-only definitions and interface
rewrites are excluded during decoding. Python syntax, literal arguments and
closed observer capabilities remain separate post-decode checks. A ``construct``
branch supplies bounded source strings for the exact current template holes;
inquiry_slots parses/fills/checks them before the compiler is invoked. Exact
failed fragment tuples are excluded as correlated objects, never by banning an
individual fragment in other combinations. Compile,
evaluate, hypothesize and stop retain their source/claim representation.

``render(frame, value) -> dict`` preserves compact source exactly, concatenating
definition + newline + ``result = `` + call. A parseable envelope must contain
one standalone definition and only the exact appended literal call assignment.
It never executes source, supplies an expected answer or invents a missing call. ``migrate(unit, qualname, source)``
is the replay boundary: an existing sole definition and concrete result call
may acquire the fixed header while their body/call text is retained. Only inert
builtin names and bounded generic type syntax may be normalized. Effectful or
unknown annotations, extra statements, missing calls, incompatible parameters
and filenames stay refused.

Exact operation/source exclusions use positive anchored string patterns and
correlated full-object ``anyOf`` branches, never ``not`` or lookahead. Unmatched
source pairs are not widened to a whole-body exclusion. Scope validation belongs
to inquiry's memory boundary and inquiry_render.request_feedback. Pattern and
schema budgets refuse oversized forms rather than silently dropping exclusions.
The caller owns exclusion authority. Existing static/refusal projections and the
separate fresh Session behavior projection may supply these exact strings/tuples;
this schema performs no behavioral judgment. The fixed-definition writer and the
scoped design-experiment retry may supply verified complete stems to string_form's terminal_trivia argument.
Each excludes its own ASCII space/tab/CR/LF suffix family within the source
length ceiling. Inquiry operation exclusions stay exact. Changed claim/revision labels do
not evade a listed source or complete tuple. A different execute call remains
available unless its exact full experiment is separately warranted and listed.
Saved representation refusals are independently re-rendered under their exact
frame, basis and scope; runtime faults never become representation exclusions.
Execute allocates 3574 definition characters, 512 call characters and a 10-character
separator within the 4096-character observer limit. Forms have a 1 MiB finite
budget and at most 64 exclusions. Balanced complement branches and disjoint
length ranges keep native nesting and each repetition at its tested bounds.

Patterns are explicitly ``x-uroboros-string-encoding='canonical-json/1'`` wire
patterns over JSON string contents, not ordinary decoded-value JSON-Schema
patterns. The backend converter lowers them literally. Their alphabet admits
raw Unicode and standard JSON escapes only, excluding alternate unicode/slash
escapes and raw controls/quotes. Local validation independently canonicalizes
the decoded string before matching. This narrow dialect is not a regex translator.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import json
import re
from collections import defaultdict

from . import contract as contracts
from . import local_calls, repair

FORMAT = "uroboros.inquiry-source/1"
MAX_SOURCE = 4096
MAX_CALL = 512
SEPARATOR = "\nresult = "
MAX_DEFINITION = MAX_SOURCE - MAX_CALL - len(SEPARATOR)
MAX_SCHEMA_BYTES = 1048576
MAX_EXCLUSIONS = 64
MAX_REPETITION = 2000
ENCODING = "canonical-json/1"
RAW = r'[^"\\\x00-\x1F]'
ANY = r'([^"\\\x00-\x1F]|\\["\\bfnrt])'
LINE = r'([^"\\\x00-\x1F]|\\["\\bft])'


def _refused(code, **details):
    return {"status": "refused", "code": code, **details}


def _literal(text):
    result = []
    for char in text:
        if char in "\\.^$*+?{}[]|()":
            result.append("\\" + char)
        else:
            result.append({"\n": r"\n", "\r": r"\r", "\t": r"\t"}.get(char, char))
    return "".join(result)


def _repeat(atom, minimum, maximum):
    """Keep every backend quantifier within its measured native repetition bound."""
    def fixed(count):
        pieces = []
        while count:
            size = min(count, MAX_REPETITION)
            pieces.append(atom + "{" + str(size) + "}")
            count -= size
        return "".join(pieces)

    remaining = maximum - minimum
    options = [atom + "{0," + str(min(remaining, MAX_REPETITION)) + "}"] if remaining else [""]
    offset = MAX_REPETITION
    while offset < remaining:
        options.append(fixed(offset) + atom + "{1," + str(min(remaining - offset, MAX_REPETITION)) + "}")
        offset += MAX_REPETITION
    return fixed(minimum) + (options[0] if len(options) == 1 else "(" + "|".join(options) + ")")


def _tokens(text):
    return tuple(json.dumps(char, ensure_ascii=False)[1:-1] for char in text)


def _canonical_tokens(tokens, multiline):
    escapes = {'\\"', "\\\\", "\\b", "\\f", "\\t"} | ({"\\n", "\\r"} if multiline else set())
    return all(token in escapes or len(token) == 1 and ord(token) >= 32 and token not in ('"', "\\")
               and not 0xD800 <= ord(token) <= 0xDFFF for token in tokens)


def _negative(tokens, multiline):
    chars = {token for token in tokens if len(token) == 1}
    escaped = [r'"\\\x00-\x1F']
    for char in sorted(chars):
        if char in "\\-]":
            escaped.append("\\" + char)
        else:
            escaped.append({"\n": r"\n", "\r": r"\r", "\t": r"\t"}.get(char, char))
    alternatives = ["[^" + "".join(escaped) + "]"]
    escapes = [char for char in ('"', "\\", "b", "f", "n", "r", "t")
               if "\\" + char not in tokens and (multiline or char not in ("n", "r"))]
    if escapes:
        alternatives.append("\\\\[" + "".join("\\\\" if char == "\\" else char for char in escapes) + "]")
    return "(" + "|".join(alternatives) + ")"


def _different_block(words, width, atom, multiline):
    """Positive complement of fixed-width words; recursion is bounded to 16 chars."""
    if width == 0:
        return None
    groups = defaultdict(list)
    for word in words:
        groups[word[0]].append(word[1:])
    options = [_negative(groups, multiline) + _repeat(atom, width - 1, width - 1)]
    for char, tails in sorted(groups.items()):
        remainder = _different_block(tails, width - 1, atom, multiline)
        if remainder is not None:
            options.append(_literal(char) + remainder)
    return "(" + "|".join(options) + ")"


def _different_words(words, width, atom, multiline):
    if width <= 16:
        return _different_block(words, width, atom, multiline)
    midpoint = width // 2
    groups = defaultdict(list)
    for word in words:
        groups[word[:midpoint]].append(word[midpoint:])
    options = [_different_words(list(groups), midpoint, atom, multiline) + _repeat(atom, width - midpoint, width - midpoint)]
    for prefix, tails in sorted(groups.items()):
        remainder = _different_words(tails, width - midpoint, atom, multiline)
        if remainder is not None:
            options.append(_literal("".join(prefix)) + remainder)
    return "(" + "|".join(options) + ")"


_TRIVIA = _tokens(" \t\r\n")
_TRIVIA_ATOM = r"( |\\[nrt])"
_NONTRIVIA_ATOM = _negative(_TRIVIA, True)


def _nonblank_tail(limit, fixed=False):
    """Match a nonblank in a bounded suffix. Long suffixes have fixed block boundaries."""
    if limit == 1:
        return _NONTRIVIA_ATOM
    if not fixed and limit > 8:
        # The first complete block containing a nonblank determines its branch.
        # Only the final partial block can vary in width before the input ends.
        # Otherwise a long suffix of ordinary code would admit many parse splits.
        block = 256 if limit >= 256 else (16 if limit >= 32 else 4)
        full, remainder = divmod(limit, block)
        blank_block = "(" + _repeat(_TRIVIA_ATOM, block, block) + ")"
        filled_block = _nonblank_tail(block, fixed=True)
        choices = [_repeat(blank_block, index, index) + filled_block + _repeat(ANY, 0, limit - (index + 1) * block)
                   for index in range(full)]
        choices.append(_repeat(blank_block, 0, full - 1) + _nonblank_tail(block - 1))
        if remainder:
            choices.append(_repeat(blank_block, full, full) + _nonblank_tail(remainder))
        return "(" + "|".join(choices) + ")"
    left = (limit + 1) // 2
    right = limit - left
    # Either the first block contains a nonblank, or it is full and all trivia.
    return ("(" + _nonblank_tail(left, fixed) + _repeat(ANY, right if fixed else 0, right) + "|"
            + _repeat(_TRIVIA_ATOM, left, left) + _nonblank_tail(right, fixed) + ")")


def _terminal_middle(words, terminals, limit, fixed=False):
    """Complement through the longest excluded prefix, at bounded or exact width."""
    if () in terminals:
        if any(word and any(char not in _TRIVIA for char in word) for word in words):
            # Overlapping stems need a larger grammar. The caller retains exact exclusions.
            raise ValueError("inquiry_schema:overlapping_terminal")
        return _nonblank_tail(limit, fixed) if limit else None
    first = int(() in words)
    longer = [word for word in words if word]
    if not longer:
        return _repeat(ANY, limit if fixed else first, limit) if first <= limit else None
    width = min(map(len, longer))
    groups = defaultdict(set)
    for word in longer:
        groups[word[:width]].add(word[width:])
    options = [_repeat(ANY, first, width - 1)] if not fixed and first < width else []
    options.append(_different_words(list(groups), width, ANY, True) + _repeat(ANY, limit - width if fixed else 0, limit - width))
    for prefix, tails in sorted(groups.items()):
        ends = {word[width:] for word in terminals if word[:width] == prefix}
        remainder = _terminal_middle(tails, ends, limit - width, fixed)
        if remainder is not None:
            options.append(_literal("".join(prefix)) + remainder)
    return "(" + "|".join(options) + ")"


def _terminal_pattern(words, terminals, limit):
    width = max(map(len, words))
    short = _terminal_middle(words, terminals, width)
    if width == limit:
        return short
    # Past every excluded word, one nonblank is enough to distinguish the source.
    # Share that suffix across all stems, and admit all-trivia extensions only
    # when their full-width prefix was already outside every terminal family.
    space = limit - width
    long = _repeat(ANY, width, width) + _nonblank_tail(space)
    clear = _terminal_middle(terminals, terminals, width, fixed=True)
    choices = [value for value in (short, long) if value is not None]
    if clear is not None:
        choices.append(clear + _repeat(_TRIVIA_ATOM, 1, space))
    return "(" + "|".join(choices) + ")"


def _exact_middle(words, atom, multiline, limit):
    alternatives, cursor = [], 0
    for length in sorted({len(word) for word in words}):
        if cursor < length:
            alternatives.append(_repeat(atom, cursor, length - 1))
        different = _different_words([word for word in words if len(word) == length], length, atom, multiline)
        if different is not None:
            alternatives.append(different)
        cursor = length + 1
    if cursor <= limit:
        alternatives.append(_repeat(atom, cursor, limit))
    if not alternatives:
        return None
    return alternatives[0] if len(alternatives) == 1 else "(" + "|".join(alternatives) + ")"


def string_form(*, prefix="", suffix="", excluded=(), multiline=True, maximum=MAX_SOURCE, terminal_trivia=()):
    """Bounded positive pattern. Optional whole terminals exclude ASCII space, tab and CR/LF suffixes."""
    limit = maximum - len(prefix) - len(suffix)
    if limit < 0:
        raise ValueError("inquiry_schema:source_limit")
    words, terminals = set(), set()
    if terminal_trivia and (suffix or not multiline):
        raise ValueError("inquiry_schema:terminal_envelope")
    if terminal_trivia and (maximum > MAX_SOURCE or len(terminal_trivia) > MAX_EXCLUSIONS):
        raise ValueError("inquiry_schema:pruning_budget")
    for value in (*excluded, *terminal_trivia):
        if type(value) is not str:
            raise ValueError("inquiry_schema:exclusions_invalid")
        if not value.startswith(prefix) or not value.endswith(suffix) or len(value) < len(prefix) + len(suffix):
            continue
        middle = value[len(prefix):len(value) - len(suffix) if suffix else len(value)]
        tokens = _tokens(middle)
        if len(middle) <= limit and _canonical_tokens(tokens, multiline):
            words.add(tokens)
            if value in terminal_trivia:
                terminals.add(tokens)
    middle = _terminal_pattern(words, terminals, limit) if terminals else _exact_middle(words, ANY if multiline else LINE, multiline, limit)
    if middle is None:
        raise ValueError("inquiry_schema:source_exhausted")
    pattern = "^" + _literal("".join(_tokens(prefix))) + middle + _literal("".join(_tokens(suffix))) + "$"
    if len(pattern.encode()) > MAX_SCHEMA_BYTES:
        raise ValueError("inquiry_schema:pruning_budget")
    try:
        re.compile(pattern)
    except (re.error, RecursionError) as error:
        raise ValueError("inquiry_schema:pruning_complexity") from error
    return {"type": "string", "pattern": pattern, "x-uroboros-string-encoding": ENCODING, "maxLength": maximum}


def frame(unit, qualname):
    """Read a fixed inert interface; unresolved signatures do not acquire defaults."""
    from . import inquiry

    try:
        repair.candidate_key(unit)
        if not isinstance(unit, dict) or type(qualname) is not str or not qualname:
            return _refused("inquiry_schema:input_invalid")
        node, kind, _ = contracts._find(unit, qualname)
        if kind != "function":
            return _refused("inquiry_schema:target_unavailable")
        signature = node.get("ast_template", {}).get("signature", node.get("signature"))
        if contracts._signature_verdict(signature) != "ok":
            return _refused("inquiry_schema:signature_unfixed")
        args = contracts.ast_from_json(signature["args"], "arguments")[1]
        returns = contracts.ast_from_json(signature.get("returns"), "expr", "?")[1]
        if signature.get("decorator_list") or not inquiry._inert_annotation(returns):
            return _refused("inquiry_schema:annotation_unsupported")
        if any(not inquiry._inert_annotation(argument.annotation) for argument in ast.walk(args) if isinstance(argument, ast.arg)):
            return _refused("inquiry_schema:annotation_unsupported")
        target = qualname.rsplit(".", 1)[-1]
        if not target.isidentifier() or target.startswith("_") or "__" in target or target in {*inquiry.NAMES, "ValueError", "result"}:
            return _refused("inquiry_schema:target_unsupported")
        definition = ast.FunctionDef(name=target, args=args, body=[ast.Pass()], decorator_list=[], returns=returns, type_params=[])
        header = ast.unparse(ast.fix_missing_locations(definition)).split("\n", 1)[0]
        return {"status": "ready", "format": FORMAT, "target": target, "header": header, "prefix": header + "\n    ",
                "signature": copy.deepcopy(signature)}
    except (KeyError, ValueError, TypeError, AttributeError, RecursionError):
        return _refused("inquiry_schema:input_invalid")


def _object(properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def _construction_forms(holes, excluded):
    """Positive complement of exact fragment tuples; preserve other combinations."""
    if not holes:
        return [] if excluded else [{}]
    name, *remaining = holes
    groups = defaultdict(list)
    for row in excluded:
        groups[row[name]].append(row)
    forms = [{name: string_form(excluded=list(groups)), **{key: string_form() for key in remaining}}]
    for value, rows in groups.items():
        forms.extend({name: {"enum": [value]}, **suffix} for suffix in _construction_forms(remaining, rows))
    return forms


def restore_constructions(memory, unit, qualname, basis, scope):
    """Recompute saved pure construction refusals; saved reasons grant no authority."""
    from . import inquiry_slots

    if memory is None:
        return {"status": "ready", "constraints": []}
    rows = memory.get("construction_constraints", [])
    if not isinstance(rows, list) or len(rows) > MAX_EXCLUSIONS:
        return _refused("inquiry_schema:construction_memory_invalid")
    if memory.get("basis") != basis or memory.get("scope") != scope:
        return {"status": "ready", "constraints": []}
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"holes", "code"}:
            return _refused("inquiry_schema:construction_memory_invalid")
        observed = inquiry_slots.render(unit, qualname, row["holes"])
        key = repair.candidate_key(row["holes"])
        if observed["status"] != "refused" or observed["code"] != row["code"] or key in seen:
            return _refused("inquiry_schema:construction_memory_invalid")
        seen.add(key)
    return {"status": "ready", "constraints": copy.deepcopy(rows)}


def request(unit, qualname, *, revision_ids=(), exclusions=(), construction_exclusions=(), definition=None):
    """Construct all correlated whole replies; an exclusion never drops another call."""
    from . import inquiry_slots

    current = frame(unit, qualname)
    construction = inquiry_slots.frame(unit, qualname)
    try:
        if (not isinstance(exclusions, (list, tuple)) or len(exclusions) > MAX_EXCLUSIONS
                or not isinstance(revision_ids, (list, tuple)) or any(type(value) is not str for value in revision_ids)):
            return _refused("inquiry_schema:exclusions_invalid")
        by_operation = defaultdict(list)
        for exclusion in exclusions:
            if (not isinstance(exclusion, dict) or set(exclusion) != {"operation", "source"}
                    or exclusion["operation"] not in {"compile", "evaluate", "execute"} or type(exclusion["source"]) is not str):
                return _refused("inquiry_schema:exclusions_invalid")
            by_operation[exclusion["operation"]].append(exclusion["source"])
        common = {"claim": {"type": "string", "maxLength": 1024}, "revision_of": {"enum": [None, *dict.fromkeys(revision_ids)]}}
        if (not isinstance(construction_exclusions, (list, tuple)) or len(construction_exclusions) > MAX_EXCLUSIONS
                or any(not isinstance(row, dict) or set(row) != set(construction.get("holes", {}))
                       or any(type(value) is not str or len(value) > MAX_SOURCE for value in row.values())
                       for row in construction_exclusions)):
            return _refused("inquiry_schema:construction_exclusions_invalid")
        choices = []
        if construction["status"] == "ready":
            if definition and definition["status"] == "offered" and definition["holes"] not in construction_exclusions:
                construction["try_definition"] = definition
                choices.append(_object({"operation": {"enum": ["try_definition"]},
                                        "relation": {"enum": [definition["relation"]]}, **common}))
            for properties in _construction_forms(list(construction["holes"]), construction_exclusions):
                choices.append(_object({"operation": {"enum": ["construct"]}, "holes": _object(properties), **common}))
        for operation in ("compile", "evaluate", "hypothesize", "stop"):
            choices.append(_object({"operation": {"enum": [operation]},
                                    "source": string_form(excluded=by_operation[operation]), **common}))
        unresolved = [] if current["status"] == "ready" else [{"code": current["code"]}]
        if current["status"] == "ready":
            groups = defaultdict(list)
            for source in by_operation["execute"]:
                definition, separator, call = source.rpartition("\nresult = ")
                if (separator and definition.startswith(current["prefix"]) and len(definition) <= MAX_DEFINITION
                        and call.startswith(current["target"] + "(") and call.endswith(")") and len(call) <= MAX_CALL
                        and _canonical_tokens(_tokens(definition), True) and _canonical_tokens(_tokens(call), False)):
                    groups[definition].append(call)
            call_form = string_form(prefix=current["target"] + "(", suffix=")", multiline=False, maximum=MAX_CALL)
            choices.append(_object({"operation": {"enum": ["execute"]},
                                    "definition": string_form(prefix=current["prefix"], excluded=list(groups), maximum=MAX_DEFINITION),
                                    "call": call_form, **common}))
            for definition, calls in sorted(groups.items()):
                choices.append(_object({"operation": {"enum": ["execute"]}, "definition": {"enum": [definition]},
                                        "call": string_form(prefix=current["target"] + "(", suffix=")", excluded=calls, multiline=False, maximum=MAX_CALL), **common}))
        form = {"anyOf": choices}
        size = len(json.dumps(form, ensure_ascii=False, separators=(",", ":")).encode())
        if size > MAX_SCHEMA_BYTES:
            return _refused("inquiry_schema:pruning_budget", schema_bytes=size)
        return {"status": "ready", "format": FORMAT, "form": form, "frame": current, "construction": construction,
                "residuals": unresolved, "exclusions": copy.deepcopy(list(exclusions)), "schema_bytes": size,
                "guarantee": "Fixed definition and target-call envelopes; syntax, literal arguments and observer policy are checked after decoding."}
    except (ValueError, TypeError, RecursionError) as error:
        return _refused(str(error) if str(error).startswith("inquiry_schema:") else "inquiry_schema:exclusions_invalid")


def _concrete_call(source, target):
    try:
        call = ast.parse(source, mode="eval").body
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != target:
            return "inquiry_schema:call_shape"
        if any(isinstance(argument, ast.Starred) for argument in call.args) or any(keyword.arg is None for keyword in call.keywords):
            return "inquiry_schema:call_shape"
        for value in [*call.args, *(keyword.value for keyword in call.keywords)]:
            ast.literal_eval(value)
    except (SyntaxError, ValueError, TypeError, RecursionError):
        return "inquiry_schema:call_not_literal"
    return "ready"


def render(current, value):
    """Assemble exact source; compiler diagnostics remain observations of that text."""
    try:
        repair.candidate_key(value)
        if not isinstance(value, dict) or type(value.get("operation")) is not str:
            return _refused("inquiry_schema:reply_invalid")
        operation = value["operation"]
        if operation != "execute":
            if operation not in {"compile", "evaluate", "hypothesize", "stop"} or type(value.get("source")) is not str:
                return _refused("inquiry_schema:reply_invalid")
            source = value["source"]
        else:
            if not isinstance(current, dict) or current.get("status") != "ready":
                return _refused("inquiry_schema:frame_unavailable")
            definition, call = value.get("definition"), value.get("call")
            if type(definition) is not str or type(call) is not str or not definition.startswith(current["prefix"]):
                return _refused("inquiry_schema:definition_envelope")
            call_status = _concrete_call(call, current["target"])
            if call_status != "ready":
                return _refused(call_status)
            source = definition + SEPARATOR + call
            if len(definition) > MAX_DEFINITION or len(call) > MAX_CALL:
                return _refused("inquiry_schema:source_limit")
            try:
                tree = ast.parse(source)
            except SyntaxError:
                tree = None  # the real compiler retains its own diagnostic path
            if tree is not None:
                try:
                    submitted = ast.parse(definition)
                except SyntaxError:
                    return _refused("inquiry_schema:definition_shape")
                if (len(submitted.body) != 1 or not isinstance(submitted.body[0], ast.FunctionDef)
                        or len(tree.body) != 2 or ast.dump(tree.body[0]) != ast.dump(submitted.body[0])
                        or not isinstance(tree.body[1], ast.Assign) or len(tree.body[1].targets) != 1
                        or not isinstance(tree.body[1].targets[0], ast.Name) or tree.body[1].targets[0].id != "result"
                        or ast.dump(tree.body[1].value) != ast.dump(ast.parse(call, mode="eval").body)):
                    return _refused("inquiry_schema:definition_shape")
                actual = tree.body[0]
                expected = ast.parse(current["header"] + "\n    pass").body[0]
                actual_returns = ast.dump(actual.returns) if actual.returns is not None else None
                expected_returns = ast.dump(expected.returns) if expected.returns is not None else None
                if (actual.name != expected.name or actual.decorator_list or getattr(actual, "type_params", ())
                        or ast.dump(actual.args) != ast.dump(expected.args) or actual_returns != expected_returns):
                    return _refused("inquiry_schema:interface_changed")
        if len(source) > MAX_SOURCE:
            return _refused("inquiry_schema:source_limit")
        return {"status": "rendered", "format": FORMAT, "operation": operation, "source": source}
    except (KeyError, ValueError, TypeError, AttributeError, RecursionError):
        return _refused("inquiry_schema:reply_invalid")


def _migration_annotation(node, depth=0):
    """Historical builtin generic syntax only; never erase an arbitrary expression."""
    from . import inquiry

    if node is None:
        return True
    if depth >= 8:
        return False
    if isinstance(node, ast.Name):
        return node.id in inquiry.ANNOTATION_TYPES
    if isinstance(node, ast.Subscript):
        return (isinstance(node.value, ast.Name) and node.value.id in {"list", "tuple", "dict", "set", "frozenset", "type"}
                and _migration_annotation(node.slice, depth + 1))
    if isinstance(node, ast.Tuple):
        return 0 < len(node.elts) <= 8 and all(_migration_annotation(item, depth + 1) for item in node.elts)
    return isinstance(node, ast.Constant) and node.value is Ellipsis


def migrate(unit, qualname, source):
    """Replay only a header change: preserve the original body and concrete call."""
    current = frame(unit, qualname)
    if current["status"] != "ready":
        return current
    if type(source) is not str or len(source) > MAX_SOURCE:
        return _refused("inquiry_schema:source_invalid")
    try:
        tree = ast.parse(source)
        if len(tree.body) != 2 or not isinstance(tree.body[0], ast.FunctionDef) or not isinstance(tree.body[1], ast.Assign):
            return _refused("inquiry_schema:migration_shape")
        definition, assignment = tree.body
        if (definition.name != current["target"] or definition.decorator_list or getattr(definition, "type_params", ())
                or len(assignment.targets) != 1 or not isinstance(assignment.targets[0], ast.Name) or assignment.targets[0].id != "result"):
            return _refused("inquiry_schema:migration_shape")
        annotations = [definition.returns, *(node.annotation for node in ast.walk(definition.args) if isinstance(node, ast.arg))]
        if any(not _migration_annotation(node) for node in annotations):
            return _refused("inquiry_schema:migration_annotation_unsupported")
        expected = ast.parse(current["header"] + "\n    pass").body[0]
        arguments = copy.deepcopy(definition.args)
        expected_arguments = copy.deepcopy(expected.args)
        for node in (*ast.walk(arguments), *ast.walk(expected_arguments)):
            if isinstance(node, ast.arg):
                node.annotation = None
                node.type_comment = None
        if ast.dump(arguments) != ast.dump(expected_arguments):
            return _refused("inquiry_schema:interface_changed")
        lines = source.splitlines(keepends=True)
        if definition.body[0].lineno <= definition.lineno or not lines[definition.lineno - 1].rstrip().endswith(":"):
            return _refused("inquiry_schema:migration_header_shape")
        body = "".join(lines[definition.lineno:definition.end_lineno]).rstrip("\r\n")
        call = ast.get_source_segment(source, assignment.value)
        value = {"operation": "execute", "definition": current["header"] + "\n" + body,
                 "call": call, "claim": "", "revision_of": None}
        planned = request(unit, qualname)
        if planned["status"] != "ready" or not local_calls.matches(value, planned["form"]):
            return _refused("inquiry_schema:migration_envelope")
        rendered = render(current, value)
        if rendered["status"] != "rendered":
            return rendered
        return {"status": "migrated", "format": FORMAT, "value": value, "source": source, "rendered_source": rendered["source"],
                "transformation": {"kind": "fixed_signature_header", "original_header": lines[definition.lineno - 1].rstrip("\r\n"),
                                   "header": current["header"], "body_sha256": hashlib.sha256(body.encode()).hexdigest(),
                                   "call": call, "source_sha256": hashlib.sha256(source.encode()).hexdigest()}}
    except (SyntaxError, ValueError, TypeError, AttributeError, RecursionError):
        return _refused("inquiry_schema:migration_unavailable")


def constraint(current, value, basis, scope, provenance):
    """Recompute one deterministic representation refusal; never cache a runtime fault."""
    try:
        if (not isinstance(current, dict) or current.get("status") != "ready" or not isinstance(value, dict)
                or set(value) != {"operation", "definition", "call", "claim", "revision_of"}
                or value["operation"] != "execute" or type(value["definition"]) is not str or type(value["call"]) is not str
                or type(basis) is not str or not basis or type(scope) is not str or not scope
                or not isinstance(provenance, dict) or set(provenance) != {"transcript", "episode"}
                or type(provenance["transcript"]) is not str or type(provenance["episode"]) is not int or provenance["episode"] < 0):
            return _refused("inquiry_schema:request_constraint_invalid")
        observed = render(current, value)
        if observed["status"] != "refused":
            return _refused("inquiry_schema:not_representation_refusal")
        source = value["definition"] + "\nresult = " + value["call"]
        reasons = {
            "inquiry_schema:call_not_literal": "Choose concrete Python literal arguments for the target call; do not refer to a variable or another function.",
            "inquiry_schema:call_shape": "Call the named target directly with literal positional or named arguments, without unpacking.",
            "inquiry_schema:definition_shape": "Put only the target definition in definition; the harness appends the result call. Keep other statements inside the function.",
            "inquiry_schema:source_limit": "Shorten the definition or literal call; their combined rendered source exceeds the experiment limit.",
            "inquiry_schema:interface_changed": "Keep the compiler-owned interface unchanged.",
            "inquiry_schema:definition_envelope": "Use the fixed function-definition header and indented body, never a filename.",
        }
        if observed["code"] not in reasons:
            return _refused("inquiry_schema:request_constraint_invalid")
        return {"standing": "representation_refusal", "frame": copy.deepcopy(current), "basis": basis, "scope": scope,
                "raw_selection": copy.deepcopy(value), "source": source,
                "observation": {"status": "refused", "code": observed["code"]},
                "reason": reasons[observed["code"]], "provenance": copy.deepcopy(provenance)}
    except (KeyError, TypeError, ValueError, RecursionError):
        return _refused("inquiry_schema:request_constraint_invalid")


def restore_constraints(memory, current, basis, scope):
    """Current-frame re-rendering is the sole authority for saved request exclusions."""
    if memory is None:
        return {"status": "ready", "constraints": [], "residuals": []}
    try:
        rows = memory.get("request_constraints", [])
        if not isinstance(rows, list):
            return _refused("inquiry_schema:request_memory_invalid")
        if not rows:
            return {"status": "ready", "constraints": [], "residuals": []}
        if memory.get("basis") != basis or memory.get("scope") != scope:
            return {"status": "ready", "constraints": [], "residuals": [{"code": "inquiry_schema:request_constraints_stale"}]}
        restored, seen = [], set()
        for row in rows:
            if not isinstance(row, dict) or repair.candidate_key(row.get("frame")) != repair.candidate_key(current):
                return _refused("inquiry_schema:request_memory_invalid")
            expected = constraint(current, row["raw_selection"], basis, scope, row["provenance"])
            if expected.get("status") == "refused" or repair.candidate_key(row) != repair.candidate_key(expected):
                return _refused("inquiry_schema:request_memory_invalid")
            identity = expected["source"]
            if identity in seen:
                return _refused("inquiry_schema:request_memory_invalid")
            seen.add(identity)
            restored.append(expected)
        return {"status": "ready", "constraints": restored, "residuals": []}
    except (KeyError, ValueError, TypeError, AttributeError, RecursionError):
        return _refused("inquiry_schema:request_memory_invalid")
