"""The sites of a span and the neighborhood of each (docs/BUILD_SPEC.md, Phase 2L, unit 7; design items 1 and 3; L-S1, L-S2, L-S5).

A span is cut into sites; each site gets a finite, typed, deterministic neighborhood of candidate readings, generated wide
from the span's recognised tokens, the declarations and the language's own constructors, bounded by the ceiling. The
applicability and the outcome of a candidate are generated apart: where the condition parser (or the outcome parser) reads its
clause, that reading rules it and is the one seed; where it does not, the clause is unruled and its candidates are generated
wide and finite. Every candidate is a `proposed` obligation until a premise's survival decides its status.

Frozen interface (pure):
    OUTCOME_LABELS, RING_FAMILIES = ("Binding and reference",), SIGNS_GENERATED, CONNECTIVE_LABELS.
    Site(id, span_id, scope, window, tokens, frame, label, reading, detail, condition, role): frozen.
    Neighborhood(site, candidates, bounded, detail): frozen; candidates in id order, NONE (`.c0`) first.
    sites(brief, span, reading, lexicon, registers) -> tuple[Site, ...].
    neighborhood(site, brief, lexicon, ceiling, ring_families=RING_FAMILIES) -> Neighborhood.
    resolve_obligation(candidate, status, final_id, span) -> Obligation.
"""

import dataclasses
from dataclasses import dataclass

from uroboros import gse_code, gse_code_emit, rivals, values
from uroboros.abstract_value import StateRole
from uroboros.brief import Brief, Span
from uroboros.gse_code_lexicon import Lexicon
from uroboros.gse_code_operators import build_raise, build_return, evaluate
from uroboros.gse_code_parse import Op as ParsedOp
from uroboros.gse_code_parse import parse_condition, parse_outcome
from uroboros.gse_code_state import (
    EMPTY, _names, build_adjoin, build_increment, build_keep, build_remove_map_set, build_remove_sequence, build_start,
    build_store_map, build_store_sequence,
)
from uroboros.gse_code_tokens import Frame, Token, frame_for, tokenize
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.proposal_expr import render_term
from uroboros.reading_coordinates import features_of
from uroboros.reading_rulings import OUTCOME_LABELS, _label, _walk, _words, condition_clause, window_of
from uroboros.reading_types import Candidate, candidate_key, candidate_size
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role, Term

RING_FAMILIES: tuple[str, ...] = ("Binding and reference",)  # L-S5
SIGNS_GENERATED: tuple[str, ...] = ("required", "forbidden", "permitted")
CONNECTIVE_LABELS: tuple[str, ...] = ("AND", "OR")
CONDITION_LABELS: tuple[str, ...] = ("IMPLIES", "COMPARE", "SIGN", "BETWEEN", "MEMBER", "ABSENT")
COMPARISONS: tuple[str, ...] = ("lt", "le", "gt", "ge", "eq", "ne")
ARITHMETIC: dict[str, str] = {"ADD": "add", "SUB": "sub", "MUL": "mul", "DIV": "truediv"}
LITERAL_KINDS: tuple[str, ...] = ("NUMBER", "STRING", "BOOL", "NONE")
STATE_OUTCOMES: tuple[str, ...] = ("STORE", "REMOVE", "ADJOIN", "INCREMENT")
CONDITIONAL_OUTCOMES: tuple[str, ...] = ("RETURN", "RAISE") + STATE_OUTCOMES
NO_SEED_DETAILS: tuple[str, ...] = ("no_anchor", "no_callable", "no_outcome", "no_exception")


@dataclass(frozen=True)
class Site:
    """One place of a span that has candidate readings (unit 7)."""

    id: str
    span_id: str
    scope: Scope | None
    window: tuple[int, int]
    tokens: tuple[Token, ...]
    frame: Frame | None
    label: str | None
    reading: Obligation | HistoryObligation | None
    detail: str
    condition: tuple[int, int] | None
    role: StateRole | None


@dataclass(frozen=True)
class Neighborhood:
    site: Site
    candidates: tuple[Candidate, ...]
    bounded: bool
    detail: str


# The sites of a span.

def sites(brief: Brief, span: Span, reading: gse_code.Reading, lexicon: Lexicon, registers: tuple[str, ...]) -> tuple[Site, ...]:
    """The sites of the span, ids `<span id>.k<n>` in text order (L-S1; the rules of unit 7)."""
    callable_ = gse_code.chosen_callable(brief, span, lexicon, registers)
    if callable_ is None:
        return (dataclasses.replace(_no_callable_site(brief, span, lexicon, registers), id=f"{span.id}.k1"),)
    frame = frame_for(brief, callable_.path, registers)
    if reading.code == "read":
        found = _read_sites(span, reading, frame, lexicon, registers)
    elif reading.code == "non_bearing":
        found = _non_bearing_sites(span, reading.non_bearing, tokenize(span.text, frame), frame, lexicon, registers)
    else:
        found = _open_sites(span, frame, lexicon, registers)
    ordered = sorted(found, key=lambda site: site.window[0])
    return tuple(dataclasses.replace(site, id=f"{span.id}.k{n}") for n, site in enumerate(ordered, 1))


def _no_callable_site(brief: Brief, span: Span, lexicon: Lexicon, registers: tuple[str, ...]) -> Site:
    callables = brief.declarations.callables
    tokens = tokenize(span.text, frame_for(brief, callables[0].path, registers)) if callables else ()
    return Site("", span.id, None, (0, len(tokens)), tokens, None, None, None, "no_callable", None, None)


def _scope_of(frame: Frame) -> Scope:
    return Scope(Unit(frame.kind, frame.path))


def _site(span: Span, tokens, frame, window, label, reading=None, detail="", condition=None, role=None, scope=None) -> Site:
    return Site("", span.id, scope if scope is not None else _scope_of(frame), window, tokens, frame, label, reading, detail,
                condition, role)


def _token_window(tokens: tuple[Token, ...], start: int, end: int) -> tuple[int, int]:
    """The half-open token range of the tokens that lie within the character offsets [start, end)."""
    inside = [i for i, token in enumerate(tokens) if token.span[0] >= start and token.span[1] <= end]
    return (inside[0], inside[-1] + 1) if inside else (0, 0)


def _read_sites(span: Span, reading: gse_code.Reading, frame: Frame, lexicon: Lexicon, registers) -> list[Site]:
    tokens = tokenize(span.text, frame)
    found = _obligation_sites(span, reading.obligations, reading.origins, tokens, frame, lexicon, registers)
    return found


def _obligation_sites(span: Span, obligations_, origins, tokens, frame, lexicon, registers) -> list[Site]:
    by_id = {origin.obligation_id: origin for origin in origins}
    found = []
    for ob in obligations_:
        origin = by_id[ob.id]
        window = _token_window(tokens, origin.start, origin.end)
        label = _anchor_label(tokens, window, lexicon, registers)
        condition = condition_clause(tokens, window, lexicon, registers) if label else None
        found.append(_site(span, tokens, frame, window, label, ob, "", condition, None, ob.scope))
    return found


def _non_bearing_sites(span: Span, entries, tokens, frame, lexicon, registers) -> list[Site]:
    found = []
    for start, end, why in entries:
        window = _token_window(tokens, start, end)
        found.append(_site(span, tokens, frame, window, None, None, f"non_bearing: {why}"))
    return found


def _anchor_label(tokens, window, lexicon, registers) -> str | None:
    """The first outcome label of the entries across the window, or None."""
    for _index, _count, entry in _steps(tokens, window, lexicon, registers):
        label = _label(entry)
        if label in OUTCOME_LABELS:
            return label
    return None


def _open_sites(span: Span, frame: Frame, lexicon: Lexicon, registers) -> list[Site]:
    """Rule 3: each sentence whose claims are all resolved is read as committed; every other is an open sentence."""
    analysed = gse_code.analyse(span.text, frame, lexicon)
    tokens = analysed.tokens
    found: list[Site] = []
    number = 1
    for group in analysed.sentences:
        first, last = group[0].span[0], group[-1].span[1]
        mine = tuple(claim for claim in analysed.claims if first <= claim.span[0] < last)
        if any(claim.commitment == "unresolved" for claim in mine):
            found.extend(_anchor_sites(span, tokens, frame, group, lexicon, registers))
            continue
        emitted = gse_code_emit.emit(mine, span.text, frame, span=(span.start, span.end), id_prefix=span.id, number_from=number)
        number += len(emitted.obligations)
        found.extend(_obligation_sites(span, emitted.obligations, emitted.origins, tokens, frame, lexicon, registers))
        found.extend(_non_bearing_sites(span, emitted.non_bearing, tokens, frame, lexicon, registers))
    return found


def _anchor_sites(span: Span, tokens, frame: Frame, group, lexicon: Lexicon, registers) -> list[Site]:
    start = tokens.index(group[0])
    end = start + len(group)
    anchors = [(i, _label(entry)) for i, _count, entry in _steps(tokens, (start, end), lexicon, registers)
               if _label(entry) in OUTCOME_LABELS]
    if not anchors:
        return [_site(span, tokens, frame, (start, end), None, None, "no_anchor")]
    found: list[Site] = []
    for index, label in anchors:
        window = window_of(tokens, index, lexicon, registers)
        condition = condition_clause(tokens, window, lexicon, registers)
        found.extend(_sites_of_anchor(span, tokens, frame, window, label, condition, lexicon, registers))
    return found


def _sites_of_anchor(span, tokens, frame, window, label, condition, lexicon, registers) -> list[Site]:
    if label == "START":
        scope = Scope(Unit("method", _class_path(frame) + ("__init__",)))
        roles = frame.state or (None,)
        return [_site(span, tokens, frame, window, label, None, "", None, role, scope) for role in roles]
    if label == "KEEP":
        return [_site(span, tokens, frame, window, label, None, "", None, role) for role in _keep_roles(tokens, window, frame, lexicon, registers)]
    return [_site(span, tokens, frame, window, label, None, "", condition)]


def _class_path(frame: Frame) -> tuple[str, ...]:
    return frame.path if frame.kind == "class" else frame.path[:-1]


def _keep_roles(tokens, window, frame: Frame, lexicon, registers) -> tuple[StateRole | None, ...]:
    """The roles a KEEP window names, else every role if it holds an `everything` entry, else None (the roles are peers)."""
    named = tuple(role for role in frame.state
                  if any(token.kind == "WORD" and _names(str(token.value), role) for token in tokens[window[0]:window[1]]))
    if named:
        return named
    everything = any(entry is not None and entry.operator is not None and entry.operator.role == "everything"
                     for _i, _n, entry in _steps(tokens, window, lexicon, registers))
    if everything and frame.state:
        return frame.state
    return (None,)


# The neighborhood of a site.

def neighborhood(site: Site, brief: Brief, lexicon: Lexicon, ceiling: int, ring_families: tuple[str, ...] = RING_FAMILIES) -> Neighborhood:
    """The candidates of the site (the rules of unit 7): NONE, the reading or the seeds, the ring, merged and cut at the ceiling."""
    span = _span_of(site, brief)
    found: dict[str, dict] = {}
    notes: list[str] = []
    if site.reading is not None:
        _add(found, site.reading, "read")
        notes.append(_ring(found, (site.reading,), site, brief, ring_families, span))
    elif site.detail not in NO_SEED_DETAILS and not site.detail.startswith("non_bearing") and site.frame is not None:
        seeds, why = _seeds(site, lexicon, span)
        for seed in seeds:
            _add(found, seed, "generated")
        notes.append(why)
        notes.append(_ring(found, seeds, site, brief, ring_families, span))
    elif site.detail:
        notes.append(site.detail)
    return _assembled(site, found, ceiling, [note for note in notes if note], span)


def _span_of(site: Site, brief: Brief) -> Span:
    span = next((s for s in brief.spans if s.id == site.span_id), None)
    if span is None:
        raise ValueError(f"the brief has no span {site.span_id!r}")
    return span


def _add(found: dict[str, dict], obligation, origin: str) -> None:
    key = candidate_key(obligation)
    entry = found.setdefault(key, {"obligation": obligation, "origins": set()})
    entry["origins"].add(origin)


def _assembled(site: Site, found: dict[str, dict], ceiling: int, notes: list[str], span: Span) -> Neighborhood:
    """NONE, then the others in key order, cut at the ceiling (never silently); ids `<site id>.c<j>`."""
    keys = sorted(found)
    bounded = len(keys) + 1 > ceiling
    if bounded:
        keys = keys[:max(ceiling - 1, 0)]
        notes.append(f"cut at {ceiling}")
    provenance = Provenance("brief", (span.start, span.end))
    candidates = [Candidate(f"{site.id}.c0", None, frozenset({"generated"}), "", 0)]
    for j, key in enumerate(keys, 1):
        entry = found[key]
        cid = f"{site.id}.c{j}"
        ob = dataclasses.replace(entry["obligation"], id=cid, status="proposed", provenance=provenance)
        candidates.append(Candidate(cid, ob, frozenset(entry["origins"]), candidate_key(ob), candidate_size(ob)))
    return Neighborhood(site, tuple(candidates), bounded, "; ".join(notes))


def _ring(found: dict[str, dict], seeds, site: Site, brief: Brief, ring_families, span: Span) -> str:
    """The ring around each seed (L-S5): the registry's rivals of the families named, each a candidate in its own right; a rival that
    equals its seed on every coordinate is not a reading-level variant and is dropped (counted as `not_a_reading`)."""
    families = {op.name: op.family for op in rivals.registry()}
    dropped = 0
    for seed in seeds:
        reference = features_of(seed, brief)
        as_known = dataclasses.replace(seed, status="known")
        for generated in rivals.generate((as_known,), brief):
            rival = generated.rival
            if rival is None or families.get(generated.operator) not in ring_families:
                continue
            if not isinstance(rival.rival, (Obligation, HistoryObligation)):
                continue
            if features_of(rival.rival, brief) == reference:
                dropped += 1
                continue
            _add(found, rival.rival, "ring")
    return f"not_a_reading: {dropped}" if dropped else ""


# Outcome and applicability seeds.

def _seeds(site: Site, lexicon: Lexicon, span: Span) -> tuple[list[Obligation], str]:
    """The obligations that the outcome seeds, the applicability seeds and the signs give, and the detail when there is no outcome."""
    outcomes, why = _outcomes(site, lexicon)
    if not outcomes:
        return [], why
    conditions = _applicabilities(site, lexicon, outcomes)
    provenance = Provenance("brief", (span.start, span.end))
    scope = site.scope
    assert scope is not None
    built = [Obligation("seed", sign, body, scope, "proposed", provenance, applicability)
             for body in outcomes for applicability in conditions for sign in SIGNS_GENERATED]
    return built, ""


def _outcomes(site: Site, lexicon: Lexicon) -> tuple[list[Term], str]:
    frame, label = site.frame, site.label
    assert frame is not None
    if label is None:
        return [], "no_outcome"
    leaves = _leaves(site)
    result = Role(frame.result_role, dict(frame.roles)[frame.result_role]) if frame.result_role else None
    if label in ("RETURN", "RAISE"):
        read = _read_outcome(site, lexicon)
        if read is not None:
            return [read], ""
        return _return_or_raise(site, label, leaves, result, lexicon)
    if label == "START":
        return _start(site, frame)
    if label == "KEEP":
        return _keep(site, frame)
    if label in STATE_OUTCOMES:
        return _state_outcomes(label, leaves, frame)
    return [], "no_outcome"


def _leaves(site: Site) -> list[Term]:
    frame = site.frame
    assert frame is not None
    roles = dict(frame.roles)
    leaves: list[Term] = [Role(name, roles[name]) for name in frame.inputs]
    for token in site.tokens[site.window[0]:site.window[1]]:
        if token.kind in LITERAL_KINDS:
            literal = Lit(token.value)
            if literal not in leaves:
                leaves.append(literal)
    return leaves


def _read_outcome(site: Site, lexicon: Lexicon) -> Term | None:
    """Rule 3 (d): the outcome parser read at the anchor, if it ends before the condition begins (or the window ends)."""
    frame = site.frame
    assert frame is not None
    anchor = _anchor_index(site, lexicon)
    if anchor is None:
        return None
    tree, end = parse_outcome(site.tokens, anchor, lexicon, frame)
    limit = site.condition[0] if site.condition is not None else site.window[1]
    if not isinstance(tree, ParsedOp) or end > limit:
        return None
    term = evaluate(tree, frame)
    return None if isinstance(term, str) else term


def _anchor_index(site: Site, lexicon: Lexicon) -> int | None:
    assert site.frame is not None
    for index, _count, entry in _steps(site.tokens, site.window, lexicon, site.frame.registers):
        if _label(entry) == site.label:
            return index
    return None


def _return_or_raise(site, label, leaves, result, lexicon) -> tuple[list[Term], str]:
    if result is None:
        return [], "no_outcome"
    if label == "RAISE":
        names = []
        for token in site.tokens[site.window[0]:site.window[1]]:
            if token.kind == "EXCEPTION" and str(token.value) not in names:
                names.append(str(token.value))
        return [build_raise(result, name) for name in names], ("" if names else "no_exception")
    bodies: list[Term] = [build_return(result, leaf) for leaf in leaves]
    assert site.frame is not None
    for _i, _n, entry in _steps(site.tokens, site.window, lexicon, site.frame.registers):
        name = ARITHMETIC.get(_label(entry) or "")
        if name is not None:
            bodies.extend(build_return(result, Op(name, (left, right)))
                          for left in leaves for right in leaves if left != right)
    return bodies, ("" if bodies else "no_outcome")


def _start(site: Site, frame: Frame) -> tuple[list[Term], str]:
    role = site.role
    if frame.kind != "class" or role is None or role.abstract not in EMPTY:
        return [], "no_outcome"
    return [build_start(role)], ""


def _keep(site: Site, frame: Frame) -> tuple[list[Term], str]:
    if frame.kind != "method" or not frame.state:
        return [], "no_outcome"
    roles = (site.role,) if site.role is not None else frame.state
    return [build_keep(role) for role in roles], ""


def _state_outcomes(label: str, leaves: list[Term], frame: Frame) -> tuple[list[Term], str]:
    if frame.kind != "method":
        return [], "no_outcome"
    bodies: list[Term] = []
    for role in frame.state:
        bodies.extend(_effects_of(label, role, leaves))
    return bodies, ("" if bodies else "no_outcome")


def _effects_of(label: str, role: StateRole, leaves: list[Term]) -> list[Term]:
    kind = role.abstract
    if label == "STORE":
        if kind == "map":
            return [build_store_map(role, key, value) for key in leaves for value in leaves]
        return [build_store_sequence(role, item) for item in leaves] if kind == "sequence" else []
    if label == "REMOVE":
        if kind in ("map", "set"):
            return [build_remove_map_set(role, item) for item in leaves]
        return [build_remove_sequence(role)] if kind == "sequence" else []
    if label == "ADJOIN":
        return [build_adjoin(role, item) for item in leaves] if kind == "set" else []
    if kind == "counter":
        return [build_increment(role, n) for n in leaves]
    return [build_adjoin(role, item) for item in leaves] if kind == "set" else []


def _applicabilities(site: Site, lexicon: Lexicon, outcomes: list[Term]) -> list[Term]:
    """Rule 4: the condition clause as read is the one seed; else Lit(True) and, where the window bears a condition, the wide seeds."""
    frame = site.frame
    assert frame is not None
    if site.label not in CONDITIONAL_OUTCOMES:
        return [Lit(True)]
    if site.condition is not None:
        tree, end = parse_condition(site.tokens, site.condition[0], lexicon, frame)
        if isinstance(tree, ParsedOp) and end == site.condition[1]:
            term = evaluate(tree, frame)
            if not isinstance(term, str):
                return [term]
    labels = _labels(site, lexicon)
    seeds: list[Term] = [Lit(True)]
    if not any(label in CONDITION_LABELS for label in labels[0]):
        return seeds
    singles = _comparisons(site, frame) + _memberships(frame)
    seeds.extend(singles)
    connectives = [label for label in labels[1] if label in CONNECTIVE_LABELS]
    for label in dict.fromkeys(connectives):
        name = label.lower()
        seeds.extend(Op(name, (left, right)) for left in singles for right in singles if left != right)
    return seeds


def _labels(site: Site, lexicon: Lexicon) -> tuple[list[str], list[str]]:
    """The entry labels across the window, and across the condition clause (or the window when there is none)."""
    assert site.frame is not None
    registers = site.frame.registers
    clause = site.condition if site.condition is not None else site.window
    window = [_label(entry) or "" for _i, _n, entry in _steps(site.tokens, site.window, lexicon, registers)]
    inside = [_label(entry) or "" for _i, _n, entry in _steps(site.tokens, clause, lexicon, registers)]
    return window, inside


def _comparisons(site: Site, frame: Frame) -> list[Term]:
    roles = [Role(name, dict(frame.roles)[name]) for name in frame.inputs]
    literals = [leaf for leaf in _leaves(site) if isinstance(leaf, Lit)]
    found: list[Term] = []
    for name in COMPARISONS:
        for left in roles:
            if name in ("lt", "le", "gt", "ge") and not values.has_property(left.sort, "ordered"):
                continue
            for right in roles + literals:
                if right == left or (isinstance(right, Role) and right.sort != left.sort):
                    continue
                found.append(Op(name, (left, right)))
    return found


def _memberships(frame: Frame) -> list[Term]:
    found: list[Term] = []
    if frame.kind != "method":
        return found
    keys = [Role(name, dict(frame.roles)[name]) for name in frame.inputs]
    for role in frame.state:
        if role.abstract in ("map", "set"):
            for key in keys:
                found.append(Op("in", (key, AtEvent(role.name, "before"))))
                found.append(Op("not_in", (key, AtEvent(role.name, "before"))))
    return found


# Resolving a candidate.

def resolve_obligation(candidate: Candidate, status: str, final_id: str, span: Span) -> Obligation:
    """The candidate's obligation with the final id and status; known and proposed carry the brief span as provenance."""
    if candidate.obligation is None:
        raise ValueError("NONE has no obligation to resolve")
    if status == "interpolated":
        raise ValueError("no source of this phase makes an interpolated reading")
    if not isinstance(candidate.obligation, Obligation):
        raise ValueError("only an obligation is resolved here")
    return dataclasses.replace(candidate.obligation, id=final_id, status=status, provenance=Provenance("brief", (span.start, span.end)))


def _steps(tokens, window: tuple[int, int], lexicon: Lexicon, registers) -> list:
    """Unit 5's walk across the window: the longest entry at each index, advancing past it."""
    return _walk(tokens, _words(tokens), window, lexicon, registers)
