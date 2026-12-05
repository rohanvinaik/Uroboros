"""The reader: one brief span read by the small model into proposed entries (docs/RULINGS, 2026-12-04 approval of the L2
reader, the proposal forms and the expression subset; docs/BUILD_SPEC.md, L2).

Frozen interface (L2, part 2):
    ReaderResult(source, code, entries, reply): frozen dataclass. source is "reader" for a reading (code "proposed" or
        "abstained") or "writer" on an instrument fault (code is the model client's writer code: "reply_incomplete" or
        "unavailable"). entries are checker.Entry values, in the reply's order, each with span_id set to the span.
    reader_messages(brief, span, *, previous=()) -> list[dict]: the system message (the rules only), then each approved
        example (_EXAMPLES) as a user/assistant pair in the user-message format, then the real user message. The user
        message holds the span text, the declarations as Python headers, the roles and sorts of each callable path, and the scope
        paths. When previous is non-empty (one line per refused or dissented entry of the span's last proposal, built by
        run.py), it ends with "Your last proposal for this sentence was not accepted:" and those lines. Nothing else: no
        other span, no earlier reply.
    reader_schema(brief) -> dict: the JSON schema for the Ollama format field. Required "entries" (objects with sign,
        scope, event, form, body, and an optional when: a string or null) and "abstain".
    propose(brief, span, *, num_predict, timeout, chat=model_client.chat, previous=()) -> ReaderResult. A reply that is not
        "replied" is a writer fault with that code. A reply that is not valid JSON of the schema's shape is an
        instrument fault: source "writer", code "unavailable" (a malformed structured reply is an instrument fault, not
        a reading). No entries is "abstained" with no entries. Entries with abstain true are kept and read as "proposed":
        the checker and the reviewer judge them, so the abstain flag never discards a proposal.
    declaration_headers(decl) -> str: the declarations as Python headers, shared with review.py.
    scope_paths(decl) -> list[str]: the module and each callable path, dotted, in declaration order.

Standard library only.
"""

import json
from dataclasses import dataclass
from typing import NamedTuple

from uroboros import model_client, obligations
from uroboros.brief import Callable, Declarations, Span, Brief, read_brief, roles_for
from uroboros.checker import FORMS, Entry

ENTRY_KEYS: tuple[str, ...] = ("sign", "scope", "event", "form", "body")

_OPERATIONS = (
    "+ - * / // % and unary -; == != < <= > >=, chained, in, not in; and, or, not, x if c else y; "
    "xs[i], d[k]; calls to len, min, max, abs, sorted, sum, round and set only; all(... for x in role) and "
    "any(... for x in role)"
)

_SYSTEM = (
    "You read one sentence of a request for Python code and propose the obligations it states. "
    "Each entry has a sign: required means the sentence says the thing must happen; forbidden means it must not "
    "happen; permitted means it may happen; open means the sentence leaves it undecided. "
    "Each entry has a scope: one of the scope paths listed in the user message. An expression at a class or module "
    "scope names no roles. "
    "Each entry has an event: a short name for the call the entry is about, or null. "
    "Each entry has a form. Form \"expr\" is one Python expression over the roles of its scope, using only these "
    f"operations: {_OPERATIONS}. "
    "An expression entry may carry when: one Python expression over the same roles saying when the obligation "
    "applies; the body then says what holds when it applies. "
    "Form \"history\" is straight-line Python: constructor and method calls on the declared classes, assignments of "
    "their results, assert, and with raises(Name): around one call. "
    "Equal values in a history mean the same thing, so use distinct values for distinct things. "
    "A history puts one statement per line: a with block is its own line, and the call under it is indented on the "
    "next line. "
    "In code, write declared names without the module prefix; the dotted paths are only for the scope field. "
    "Leave event null unless you mean one call of your own history, named e1, e2, ... in order. "
    "Write only what the sentence states. Do not add calls or asserts the sentence does not mention. "
    "If the sentence states no obligation, return no entries and set abstain to true. "
    "Otherwise set abstain to false and return the entries. Return only the JSON the schema asks for."
)

_STORE_SOURCE = """
class Store:
    def __init__(self) -> None: ...
    def put(self, key: str, value: int) -> None: ...
    def get(self, key: str) -> int: ...
    def remove(self, key: str) -> None: ...
    def size(self) -> int: ...
"""

_HISTORY_BODY = (
    's = Store()\n'
    's.put("k", 7)\n'
    "n = s.size()\n"
    's.remove("k")\n'
    "with raises(KeyError):\n"
    '    s.get("k")\n'
    "assert s.size() == n - 1"
)


class Example(NamedTuple):
    """An approved example, given as a prior user/assistant pair: its declarations, its sentence and its answer entries."""
    module: str
    source: str
    sentence: str
    entries: tuple[dict, ...]


_EXAMPLES: tuple[Example, ...] = (
    Example(
        "lifetime",
        "def restored_expiry(original_expiry: int, capture_time: int, restore_time: int) -> int: ...\n",
        "The restored document keeps the lifetime it had left when it was captured.",
        ({"sign": "required", "scope": "lifetime.restored_expiry", "event": None, "form": "expr",
          "body": "result == restore_time + (original_expiry - capture_time)"},),
    ),
    Example(
        "store",
        _STORE_SOURCE,
        "Removing a stored key makes a later get of it raise KeyError and reduces the size by one.",
        ({"sign": "required", "scope": "store.Store", "event": None, "form": "history", "body": _HISTORY_BODY},),
    ),
    Example(
        "limits",
        "def limit(value: int, low: int) -> int: ...\n",
        "limit returns low when value is less than low.",
        ({"sign": "required", "scope": "limits.limit", "event": None, "form": "expr", "body": "result == low",
          "when": "value < low"},),
    ),
    Example(
        "c",
        "class Counter:\n    def add(self, n: int) -> None: ...\n    def total(self) -> int: ...\n",
        "After adding 3 and then 4 to a new Counter, total returns 7.",
        ({"sign": "required", "scope": "c.Counter", "event": None, "form": "history",
          "body": "c = Counter()\nc.add(3)\nc.add(4)\nassert c.total() == 7"},),
    ),
)


@dataclass(frozen=True)
class ReaderResult:
    source: str
    code: str
    entries: tuple[Entry, ...]
    reply: model_client.Reply


def scope_paths(decl: Declarations) -> list[str]:
    return [decl.module] + [".".join(callable_.path) for callable_ in decl.callables]


def reader_messages(brief: Brief, span: Span, *, previous: tuple[str, ...] = ()) -> list[dict]:
    turns = [turn for example in _EXAMPLES for turn in _example_turns(example)]
    return [{"role": "system", "content": _SYSTEM}, *turns, {"role": "user", "content": _user(brief, span, previous)}]


def _example_turns(example: Example) -> list[dict]:
    brief = read_brief(example.sentence, example.module, example.source)
    answer = {"entries": list(example.entries), "abstain": False}
    return [{"role": "user", "content": _user(brief, brief.spans[0], ())},
            {"role": "assistant", "content": json.dumps(answer)}]


def _user(brief: Brief, span: Span, previous: tuple[str, ...]) -> str:
    parts = [
        f"Sentence:\n{span.text}",
        f"Declarations:\n```python\n{declaration_headers(brief.declarations)}\n```",
        f"Roles and sorts:\n{_roles_text(brief.declarations)}",
        "Scopes: " + ", ".join(scope_paths(brief.declarations)),
    ]
    if previous:
        parts.append("Your last proposal for this sentence was not accepted:\n" + "\n".join(previous))
    return "\n\n".join(parts)


def reader_schema(brief: Brief) -> dict:
    entry = {
        "type": "object",
        "properties": {
            "sign": {"type": "string", "enum": list(obligations.SIGNS)},
            "scope": {"type": "string", "enum": scope_paths(brief.declarations)},
            "event": {"type": ["string", "null"]},
            "form": {"type": "string", "enum": list(FORMS)},
            "body": {"type": "string"},
            "when": {"type": ["string", "null"]},
        },
        "required": list(ENTRY_KEYS),
    }
    return {
        "type": "object",
        "properties": {
            "entries": {"type": "array", "items": entry},
            "abstain": {"type": "boolean"},
        },
        "required": ["entries", "abstain"],
    }


def propose(brief: Brief, span: Span, *, num_predict: int, timeout: float,
            chat=model_client.chat, previous: tuple[str, ...] = ()) -> ReaderResult:
    reply = chat(reader_messages(brief, span, previous=previous), num_predict=num_predict, timeout=timeout,
                 format=reader_schema(brief), think=False)
    if reply.code != "replied":
        return ReaderResult("writer", reply.code, (), reply)
    parsed = _parse_reply(reply.text)
    if parsed is None:
        return ReaderResult("writer", "unavailable", (), reply)
    _abstain, raw = parsed  # entries decide: the abstain flag alone does not discard a proposal
    if not raw:
        return ReaderResult("reader", "abstained", (), reply)
    entries = tuple(_entry(span.id, item) for item in raw)
    return ReaderResult("reader", "proposed", entries, reply)


def declaration_headers(decl: Declarations) -> str:
    lines: list[str] = []
    for callable_ in decl.callables:
        if callable_.kind == "class":
            lines.append(f"class {callable_.path[-1]}:")
            lines.append(f"    def __init__({_arguments(callable_, ['self'])}) -> None: ...")
        elif callable_.kind == "method":
            lines.append(f"    def {callable_.path[-1]}({_arguments(callable_, ['self'])}){_returns(callable_)}: ...")
        else:
            lines.append(f"def {callable_.path[-1]}({_arguments(callable_, [])}){_returns(callable_)}: ...")
    return "\n".join(lines)


def _arguments(callable_: Callable, leading: list[str]) -> str:
    parts = list(leading)
    for param in callable_.params:
        shown = param.annotation or _annotation(param.sort)
        text = param.name + (f": {shown}" if shown else "")
        parts.append(text + (" = ..." if param.has_default else ""))
    return ", ".join(parts)


def _returns(callable_: Callable) -> str:
    if callable_.returns == "":
        return ""
    return f" -> {callable_.returns_annotation or _annotation(callable_.returns)}"


def _annotation(sort: str) -> str:
    return "None" if sort == "none" else sort


def _roles_text(decl: Declarations) -> str:
    lines = [f"{decl.module}: module, no names in an expression"]
    for callable_ in decl.callables:
        path = ".".join(callable_.path)
        if callable_.kind == "class":
            lines.append(f"{path}: class, no names in an expression")
            continue
        roles = roles_for(decl, callable_.path)
        described = ", ".join(f"{name}: {sort or 'unannotated'}" for name, sort in roles.items())
        lines.append(f"{path}: {described or 'no roles'}")
    return "\n".join(lines)


def _parse_reply(text: str) -> tuple[bool, list[dict]] | None:
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    entries, abstain = data.get("entries"), data.get("abstain")
    if not isinstance(entries, list) or not isinstance(abstain, bool):
        return None
    if not all(_valid_entry(item) for item in entries):
        return None
    return abstain, entries


def _valid_entry(item: object) -> bool:
    if not isinstance(item, dict) or not all(key in item for key in ENTRY_KEYS):
        return False
    strings = all(isinstance(item[key], str) for key in ("sign", "scope", "form", "body"))
    when = item.get("when")
    event_ok = item["event"] is None or isinstance(item["event"], str)
    return strings and event_ok and (when is None or isinstance(when, str))


def _entry(span_id: str, item: dict) -> Entry:
    return Entry(span_id=span_id, sign=item["sign"], scope=item["scope"], event=item["event"],
                 form=item["form"], body=item["body"], when=item.get("when"))
