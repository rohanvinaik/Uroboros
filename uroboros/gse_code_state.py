"""The reader's third register: sentences over a class's state (docs/BUILD_SPEC.md, Phase 2M, unit 14; docs/INTENT_LANGUAGE.md, State and
effects). A holding sentence reads an abstract value; an effect verb reads an obligation over the frame's state roles at before and after;
a selector reads a result from the state. Read only when the frame's registers name `third`; every other sentence is the first two
registers', unchanged. It reads the verbs as relations over before and after, never as the problem the class is about, and refuses what it
does not read: a sentence is never partly read.

Frozen interface (Phase 2M, unit 14, pure):
    StateItem(kind, scope, body, role, why): frozen. kind is "obligation", "value" (a proposed abstract role: role), or "declared" (a holding
        sentence for a class whose declarations already name its state: it proposes nothing). scope is "method" or "constructor"; body the
        obligation's term.
    parse_state(tokens, lexicon, frame) -> Clause | Unread | None: Clause("state", items, span) for a state sentence, an Unread (a name of
        gse_code_claims.WHYS) for one the register recognised and cannot read, None when the sentence is not a state sentence (the caller
        reads it as before). The sentence is `<subject> <verb> <noun phrases>.`; the subject is the callable's own name (or "it", "the
        method"), with a leading determiner for a class.

The verb's label says what it does to the role it acts on, and the abstract sort of a role says which verbs it takes (a role of a sort the
verb does not take is `type_mismatch`): STORE is put for a map ("<value> under <key>") and append for a sequence ("<item> [to <noun>]");
REMOVE is delete for a map or a set ("<key>"), tail for a sequence ("the first <noun>"); ADJOIN is adjoin for a set; INCREMENT is add for a
counter ("<n> to <noun>"; one verb, "adds", reads as an adjoin on a set role and an increment on a counter role); START is the constructor's after.r == the empty value of each role ("empty"); KEEP is after.r == before.r for the
roles named, or every role ("anything"). Each structural word of these (under, to, first, stored, empty, anything) is a lexicon entry read by
its role (container, destination, ordinal, stored, empty_state, everything); a lexicon without them refuses the sentence. HOLD reads "<noun> under <noun>" as a map, its key and value sorts the sorts of the class's
parameters named by those nouns.
The role a sentence acts on is the one the frame's state roles allow: a noun that names a role (its name or its plural) picks it, else the
only role the verb takes; two such roles are `role_ambiguous`, none is `no_outcome` (the sentence needs a role the class does not name: a
question). A noun is a parameter of the method (an INPUT token) or a noun a parameter of the class carries by name (the parameter of the
sort of the role's key or value, `role_ambiguous` when the method has two); any other noun is `unread_token`.
A membership condition (`when|if [the] <param> is stored|present|in|absent|not stored ... [the <role>]`) is the sentence's applicability, in or
not_in of the parameter over a map's keys or a set's members; with it `<callable> raises <EXCEPTION>` is read (result == raises(E)); the number
of a role's items is `len` of it. A selector is `returns [the] <noun> stored under [the] <key>` (getitem of the map), `returns [the] first <noun>` (getitem of the sequence at
0) or `returns [the] <role>` (the role read before the call).

Dependencies: abstract_value, gse_code_operators, gse_code_parse, gse_code_sentence, gse_code_tokens, terms. Standard library only.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from uroboros.abstract_value import StateRole
from uroboros.gse_code_lexicon import Lexicon
from uroboros.gse_code_operators import build_raise
from uroboros.gse_code_parse import Reader, Unread
from uroboros.gse_code_tokens import Frame, Token
from uroboros.terms import AtEvent, Lit, Op, Role, Term

VERB_ROLES = ("holder", "initially", "state_verb")
TAKES = {
    "STORE": ("map", "sequence"), "REMOVE": ("map", "set", "sequence"), "ADJOIN": ("set",), "INCREMENT": ("counter",), "KEEP": None,
}
EMPTY = {"map": {}, "set": set(), "sequence": [], "counter": 0}


@dataclass(frozen=True)
class StateItem:
    kind: str
    scope: str
    body: Term | None
    role: StateRole | None = None
    why: str = ""
    applicability: Term | None = None  # the condition a membership predicate gives the sentence (in or not_in over the role)


class _Refusal(Exception):
    def __init__(self, why: str, at: tuple[int, int]):
        self.why, self.at = why, at


def parse_state(tokens: tuple[Token, ...], lexicon: Lexicon, frame: Frame):
    from uroboros.gse_code_sentence import Clause
    if "third" not in frame.registers or not tokens:
        return None
    reader = Reader(tokens, lexicon, frame)
    end = len(tokens) - (1 if reader.punct(len(tokens) - 1, (".",)) else 0)
    cut = next((k for k in range(end) if reader.label(k) == "IMPLIES"), None)
    main = end if cut is None else cut
    head = _head(reader, main) or (_raise_head(reader, main) if cut is not None else None)
    if head is None:
        return None
    label, after = head
    try:
        applicability = None if cut is None else _condition(reader, frame, cut + reader.length(cut), end)
        items = _raise(reader, frame, after, main) if label == "RAISE" else _read(reader, frame, label, after, main)
    except _Refusal as refusal:
        return None if label == "RAISE" else Unread(refusal.at, refusal.why)
    if applicability is not None:
        items = tuple(dataclasses.replace(item, applicability=applicability) for item in items)
    return Clause("state", items, reader.span(0, end + (1 if end < len(tokens) else 0)))


def _head(reader: Reader, end: int) -> tuple[str, int] | None:
    """(the verb's label, the index after it) when the sentence is `<subject> <verb> ...` or a selector `<subject> returns ...`."""
    i = _subject_end(reader, 0, end)
    if i is None:
        return None
    for role in VERB_ROLES:
        found = reader.entry_of(i, role)
        if found is not None and found[0].operator is not None and found[0].operator.label is not None:
            return found[0].operator.label, i + found[1]
    found = reader.entry_of(i, "outcome")
    if found is not None and found[0].operator is not None and found[0].operator.label == "RETURN" and reader.frame.state:
        return "SELECT", i + found[1]
    return None


def _raise_head(reader: Reader, end: int) -> tuple[str, int] | None:
    """`<subject> raises` at the start, read only where a condition follows (a raise with none is the first register's)."""
    i = _subject_end(reader, 0, end)
    found = None if i is None else reader.entry_of(i, "outcome")
    if i is None or found is None or found[0].operator is None or found[0].operator.label != "RAISE" or found[0].operator.signs is not None:
        return None
    return "RAISE", i + found[1]


def _raise(reader: Reader, frame: Frame, i: int, end: int) -> tuple[StateItem, ...]:
    if frame.kind != "method" or not frame.result_role or end - i != 1 or reader.tokens[i].kind != "EXCEPTION":
        raise _Refusal("unparsed", reader.span(0, end))
    result = Role(frame.result_role, dict(frame.roles)[frame.result_role])
    return (StateItem("obligation", "method", build_raise(result, str(reader.tokens[i].value))),)


def _condition(reader: Reader, frame: Frame, i: int, end: int) -> Term:
    """`[the] <noun> <membership> [the <noun>]`: in or not_in of the parameter over the role's keys (a map) or members (a set)."""
    whole = reader.span(0, end)
    if frame.kind != "method":
        raise _Refusal("subject_unread", whole)
    noun, j = _phrase(reader, i, end)
    found = reader.entry_of(j, "membership") if j < end else None
    if found is None or found[0].operator is None or j + found[1] > end:
        raise _Refusal("unparsed", reader.span(i, end))
    name = "in" if found[0].operator.label == "MEMBER" else "not_in"
    j += found[1]
    named = None
    if j < end:
        named, k = _phrase(reader, j, end)
        if k != end:
            raise _Refusal("unparsed", reader.span(k, end))
    role = _role(reader, frame, ("map", "set"), named, whole)
    return Op(name, (_parameter(reader, frame, noun, role.element_sorts[0]), AtEvent(role.name, "before")))


def _subject_end(reader: Reader, i: int, end: int) -> int | None:
    if i < end and reader.role(i) == "determiner":
        i += reader.length(i)
    if i >= end:
        return None
    token = reader.tokens[i]
    if token.kind == "FUNCTION" and token.value == reader.frame.path[-1]:
        return i + 1
    if reader.role(i) == "subject":
        return i + reader.length(i)
    return None


# The verbs.

def _read(reader: Reader, frame: Frame, label: str, i: int, end: int) -> tuple[StateItem, ...]:
    if label == "HOLD":
        return _hold(reader, frame, i, end)
    if label == "START":
        return _start(reader, frame, i, end)
    if label == "KEEP":
        return _keep(reader, frame, i, end)
    if frame.kind != "method":
        raise _Refusal("subject_unread", reader.span(0, end))
    if label == "SELECT":
        return _select(reader, frame, i, end)
    return _effect(reader, frame, label, i, end)


def _is(reader: Reader, i: int, end: int, role: str) -> int:
    """The length of the entry of the role at i (within the sentence), 0 when there is none: the reader hard-codes no English word, so each
    structural word of a sentence (under, to, first, stored, empty, anything) is a lexicon entry read by its role."""
    found = reader.entry_of(i, role) if i < end else None
    return 0 if found is None or i + found[1] > end else found[1]


def _hold(reader: Reader, frame: Frame, i: int, end: int) -> tuple[StateItem, ...]:
    if frame.kind != "class" or end - i != 3 or not _is(reader, i + 1, end, "container"):
        raise _Refusal("unparsed", reader.span(i, end))
    if [role for role in frame.state if role not in frame.proposed]:
        return (StateItem("declared", "constructor", None),)
    words = [str(t.value).lower() for t in reader.tokens[i:end]]
    sorts = dict(frame.members)
    key, item = sorts.get(_singular(words[2])), sorts.get(_singular(words[0]))
    if key is None or item is None:
        raise _Refusal("unread_token", reader.span(i, end))
    try:
        role = StateRole(words[0], "map", (key, item))
    except ValueError:
        raise _Refusal("type_mismatch", reader.span(i, end)) from None
    return (StateItem("value", "constructor", None, role),)


def _start(reader: Reader, frame: Frame, i: int, end: int) -> tuple[StateItem, ...]:
    if frame.kind != "class" or not _is(reader, i, end, "empty_state") or i + _is(reader, i, end, "empty_state") != end:
        raise _Refusal("unparsed", reader.span(i, end))
    if not frame.state:
        raise _Refusal("no_outcome", reader.span(0, end))
    items = []
    for role in frame.state:
        if role.abstract not in EMPTY:
            raise _Refusal("type_mismatch", reader.span(i, end))
        items.append(StateItem("obligation", "constructor", build_start(role)))
    return tuple(items)


def _empty(abstract: str) -> object:
    held = EMPTY[abstract]
    return type(held)() if not isinstance(held, int) else held


def _keep(reader: Reader, frame: Frame, i: int, end: int) -> tuple[StateItem, ...]:
    if frame.kind != "method":
        raise _Refusal("subject_unread", reader.span(0, end))
    words = [str(t.value).lower() for k, t in enumerate(reader.tokens[i:end], start=i) if reader.role(k) != "determiner"]
    everything = _is(reader, i, end, "everything") and i + _is(reader, i, end, "everything") == end
    if not frame.state:
        raise _Refusal("no_outcome", reader.span(0, end))
    if everything:
        chosen = frame.state
    elif len(words) == 1 and any(_names(words[0], role) for role in frame.state):
        chosen = tuple(role for role in frame.state if _names(words[0], role))
    else:
        raise _Refusal("unread_token", reader.span(i, end))
    return tuple(StateItem("obligation", "method", build_keep(r)) for r in chosen)


def _names(word: str, role: StateRole) -> bool:
    return _singular(word) == _singular(role.name)


def _singular(word: str) -> str:
    return word[:-1] if word.endswith("s") and len(word) > 1 else word


# A noun phrase and the role.

def _phrase(reader: Reader, i: int, end: int) -> tuple[Token, int]:
    """[determiner] <noun> at i: the noun's token and the index after it."""
    if i < end and reader.role(i) == "determiner":
        i += reader.length(i)
    if i >= end or reader.tokens[i].kind not in ("INPUT", "WORD"):
        raise _Refusal("unparsed", reader.span(min(i, end - 1), end))
    return reader.tokens[i], i + 1


def _parameter(reader: Reader, frame: Frame, token: Token, sort: str) -> Term:
    """The method's parameter a noun names: an INPUT token, or the parameter of the sort the class's parameter of that name has."""
    roles = dict(frame.roles)
    if token.kind == "INPUT":
        name = str(token.value)
        if roles[name] != sort:
            raise _Refusal("type_mismatch", token.span)
        return Role(name, sort)
    carried = {name for name, held in frame.members if held == sort}
    if _singular(str(token.value)) not in carried and str(token.value) not in carried:
        raise _Refusal("unread_token", token.span)
    named = [name for name in frame.inputs if roles[name] == sort]
    if len(named) != 1:
        raise _Refusal("role_ambiguous" if named else "unread_token", token.span)
    return Role(named[0], sort)


def _role(reader: Reader, frame: Frame, takes: tuple[str, ...], noun: Token | None, at: tuple[int, int]) -> StateRole:
    candidates = [role for role in frame.state if role.abstract in takes]
    if not frame.state:
        raise _Refusal("no_outcome", at)
    if not candidates:
        raise _Refusal("type_mismatch", at)
    if noun is not None and noun.kind == "WORD":
        named = [role for role in candidates if _names(str(noun.value), role)]
        if len(named) == 1:
            return named[0]
    if len(candidates) != 1:
        raise _Refusal("role_ambiguous", at)
    return candidates[0]


def _destination(reader: Reader, i: int, end: int) -> Token | None:
    """An optional `to [the] <noun>` at i, to the end of the sentence."""
    if i == end:
        return None
    link = _is(reader, i, end, "destination")
    if not link:
        raise _Refusal("unparsed", reader.span(i, end))
    noun, j = _phrase(reader, i + link, end)
    if j != end:
        raise _Refusal("unparsed", reader.span(j, end))
    return noun


def _effect(reader: Reader, frame: Frame, label: str, i: int, end: int) -> tuple[StateItem, ...]:
    whole = reader.span(0, end)
    if label == "STORE":
        body = _store(reader, frame, i, end, whole)
    elif label == "REMOVE":
        body = _remove(reader, frame, i, end, whole)
    elif label in ("ADJOIN", "INCREMENT"):
        body = _adds(reader, frame, label, i, end, whole)
    else:
        raise _Refusal("unparsed", whole)
    return (StateItem("obligation", "method", body),)


def _eq(role: StateRole, term: Term) -> Term:
    return Op("eq", (AtEvent(role.name, "after"), term))


# The pure builders (Phase 2L, unit 6): the term of each outcome from its slots, shared by this reader and the neighborhood.

def _before(role: StateRole) -> Term:
    return AtEvent(role.name, "before")


def build_store_map(role: StateRole, key: Term, value: Term) -> Term:
    return _eq(role, Op("put", (_before(role), key, value)))


def build_store_sequence(role: StateRole, item: Term) -> Term:
    return _eq(role, Op("append", (_before(role), item)))


def build_remove_map_set(role: StateRole, x: Term) -> Term:
    return _eq(role, Op("delete", (_before(role), x)))


def build_remove_sequence(role: StateRole) -> Term:
    return _eq(role, Op("tail", (_before(role),)))


def build_adjoin(role: StateRole, x: Term) -> Term:
    return _eq(role, Op("adjoin", (_before(role), x)))


def build_increment(role: StateRole, n: Term) -> Term:
    return _eq(role, Op("add", (_before(role), n)))


def build_start(role: StateRole) -> Term:
    return _eq(role, Lit(_empty(role.abstract)))


def build_keep(role: StateRole) -> Term:
    return _eq(role, _before(role))


def _store(reader: Reader, frame: Frame, i: int, end: int, whole: tuple[int, int]) -> Term:
    first, j = _phrase(reader, i, end)
    if _is(reader, j, end, "container"):
        second, k = _phrase(reader, j + _is(reader, j, end, "container"), end)
        if k != end:
            raise _Refusal("unparsed", reader.span(k, end))
        role = _role(reader, frame, ("map",), second, whole)
        if role.abstract != "map":
            raise _Refusal("type_mismatch", whole)
        key = _parameter(reader, frame, second, role.element_sorts[0])
        value = _parameter(reader, frame, first, role.element_sorts[1])
        return build_store_map(role, key, value)
    noun = _destination(reader, j, end)
    role = _role(reader, frame, ("sequence",), noun, whole)
    if role.abstract != "sequence":
        raise _Refusal("type_mismatch", whole)
    return build_store_sequence(role, _parameter(reader, frame, first, role.element_sorts[0]))


def _remove(reader: Reader, frame: Frame, i: int, end: int, whole: tuple[int, int]) -> Term:
    start = i + (reader.length(i) if reader.role(i) == "determiner" else 0)
    if _is(reader, start, end, "ordinal"):
        _noun, j = _phrase(reader, start + _is(reader, start, end, "ordinal"), end)
        if j != end:
            raise _Refusal("unparsed", reader.span(j, end))
        role = _role(reader, frame, ("sequence",), None, whole)
        return build_remove_sequence(role)
    noun, j = _phrase(reader, i, end)
    if j != end:
        raise _Refusal("unparsed", reader.span(j, end))
    role = _role(reader, frame, ("map", "set"), None, whole)
    held = role.element_sorts[0]
    return build_remove_map_set(role, _parameter(reader, frame, noun, held))


def _adds(reader: Reader, frame: Frame, label: str, i: int, end: int, whole: tuple[int, int]) -> Term:
    """One verb for the two: read by the abstract sort of the role it acts on, an adjoin on a set and an increment on a counter."""
    amount, j = _phrase(reader, i, end)
    role = _role(reader, frame, ("set",) if label == "ADJOIN" else ("counter", "set"), _destination(reader, j, end), whole)
    if role.abstract == "set":
        return build_adjoin(role, _parameter(reader, frame, amount, role.element_sorts[0]))
    if amount.kind != "INPUT":
        raise _Refusal("unread_token", amount.span)
    return build_increment(role, _parameter(reader, frame, amount, "int"))


# The selector.

def _select(reader: Reader, frame: Frame, i: int, end: int) -> tuple[StateItem, ...]:
    whole = reader.span(0, end)
    if not frame.result_role:
        raise _Refusal("no_outcome", whole)
    result = Role(frame.result_role, dict(frame.roles)[frame.result_role])
    start = i + (reader.length(i) if reader.role(i) == "determiner" else 0)
    if _is(reader, i, end, "quantity"):
        noun, j = _phrase(reader, i + _is(reader, i, end, "quantity"), end)
        if j != end:
            raise _Refusal("unparsed", reader.span(j, end))
        role = _role(reader, frame, ("map", "set", "sequence"), noun, whole)
        read, sort = Op("len", (AtEvent(role.name, "before"),)), "int"
    elif _is(reader, start, end, "ordinal"):
        _noun, j = _phrase(reader, start + _is(reader, start, end, "ordinal"), end)
        if j != end:
            raise _Refusal("unparsed", reader.span(j, end))
        role = _role(reader, frame, ("sequence",), None, whole)
        read, sort = Op("getitem", (AtEvent(role.name, "before"), Lit(0))), role.element_sorts[0]
    else:
        noun, j = _phrase(reader, i, end)
        if _is(reader, j, end, "stored"):
            under = j + _is(reader, j, end, "stored")
            if not _is(reader, under, end, "container"):
                raise _Refusal("unparsed", reader.span(j, end))
            key, k = _phrase(reader, under + _is(reader, under, end, "container"), end)
            if k != end:
                raise _Refusal("unparsed", reader.span(k, end))
            role = _role(reader, frame, ("map",), None, whole)
            read = Op("getitem", (AtEvent(role.name, "before"), _parameter(reader, frame, key, role.element_sorts[0])))
            sort = role.element_sorts[1]
        elif j == end and any(_names(str(noun.value), role) for role in frame.state):
            role = next(role for role in frame.state if _names(str(noun.value), role))
            read, sort = AtEvent(role.name, "before"), role.concrete
        else:
            raise _Refusal("unread_token", noun.span)
    if result.sort != sort:
        raise _Refusal("type_mismatch", whole)
    return (StateItem("obligation", "method", Op("eq", (result, read))),)

