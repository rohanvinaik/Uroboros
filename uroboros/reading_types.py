"""The types of a site's closure (docs/BUILD_SPEC.md, Phase 2L, unit 3; design items 1, 4 and 5; L-S2 for the key and the
size of a candidate). A candidate is one reading of a site (an obligation, a history obligation, or NONE); a premise is
one source's relation to the candidates, of a relation kind (strict, default or proposal); a removal is a premise's
recorded cause for taking a candidate out; a closed site is the result of closure."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable

from uroboros import histories, obligations, proposal_expr, restatement, terms

if TYPE_CHECKING:
    from uroboros.brief import Brief

KINDS: tuple[str, ...] = ("strict", "default", "proposal")
STATUS_OF_KIND: dict[str, str] = {"strict": "known", "default": "interpolated", "proposal": "proposed"}
ORIGINS: tuple[str, ...] = ("read", "generated", "ring", "clauses", "formula", "gse", "doubt")
DETERMINISTIC_ORIGINS: tuple[str, ...] = ("read", "generated", "ring")


@dataclass(frozen=True)
class Candidate:
    """One reading of a site. obligation None is NONE: its key is "" and its size 0, else ValueError."""

    id: str
    obligation: "obligations.Obligation | obligations.HistoryObligation | None"
    origins: frozenset[str]
    key: str
    size: int

    def __post_init__(self):
        origins = frozenset(self.origins)
        if not origins or not origins <= frozenset(ORIGINS):
            raise ValueError(f"a candidate needs origins within {ORIGINS}, got {sorted(origins)}")
        object.__setattr__(self, "origins", origins)
        if self.obligation is None and (self.key != "" or self.size != 0):
            raise ValueError("NONE has the key '' and the size 0")


@dataclass(frozen=True)
class Snapshot:
    """What a premise's test may read besides the candidate: the brief, the compiled examples, the base of known
    obligations (L-S6) and the neighborhood's ceiling. Nothing here is another candidate's state."""

    brief: "Brief | None"
    examples: tuple
    known: tuple
    ceiling: int


@dataclass(frozen=True)
class Premise:
    """One source's premise. test(candidate, snapshot) is None to keep the candidate, or a str, the cause, to remove it.
    affirms: the candidate ids this premise positively supports. The test is not compared or shown."""

    id: str
    source: str
    kind: str
    identity: object
    test: Callable[[Candidate, Snapshot], str | None] = field(compare=False, repr=False)
    affirms: tuple[str, ...] = ()

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"unknown relation kind: {self.kind}")
        object.__setattr__(self, "affirms", tuple(self.affirms))


@dataclass(frozen=True)
class Removal:
    """A candidate taken out by a premise, with the premise's cause."""

    candidate_id: str
    premise_id: str
    source: str
    kind: str
    cause: str


@dataclass(frozen=True)
class Alternative:
    """A proposal premise applied on its own to the survivors: the survivors it keeps."""

    premise_id: str
    survivors: tuple[str, ...]


@dataclass(frozen=True)
class Closed:
    """A closed site. candidates and premises are in id order; removals are the strict removals, then the default
    removals that took effect (each in premise id, candidate id order); survivors are candidate ids in id order;
    statuses are (id, status) for the survivors; alternatives are one per proposal premise in id order; duplicates
    are the ids of premises dropped for repeating a (source, identity); suspended are the ids of default premises set
    aside; affirmed are the ids a held premise affirms; withheld are the removals of default premises that took no
    effect (the default level left two or more candidates, or none), with their causes. No status reads withheld."""

    site_id: str
    candidates: tuple[Candidate, ...]
    premises: tuple[Premise, ...]
    removals: tuple[Removal, ...]
    survivors: tuple[str, ...]
    strict_survivors: tuple[str, ...]
    statuses: tuple[tuple[str, str], ...]
    alternatives: tuple[Alternative, ...]
    duplicates: tuple[str, ...]
    suspended: tuple[str, ...]
    affirmed: tuple[str, ...]
    withheld: tuple[Removal, ...]


def candidate_key(obligation: "obligations.Obligation | obligations.HistoryObligation | None") -> str:
    """The key of a candidate (L-S2): '<sign>|<applicability>|<body>' for an obligation, the calls and the expectations
    for a history, and '' for NONE."""
    if obligation is None:
        return ""
    if isinstance(obligation, obligations.HistoryObligation):
        calls = "; ".join(f"{call.event}: {_call_text(call)}" for call in obligation.history.calls)
        expects = "; ".join(_expect_text(expect) for expect in obligation.history.expects)
        return f"{obligation.sign}|{calls}|{expects}"
    applicability = proposal_expr.render_term(obligation.applicability)
    return f"{obligation.sign}|{applicability}|{proposal_expr.render_term(obligation.body)}"


def candidate_size(obligation: "obligations.Obligation | obligations.HistoryObligation | None") -> int:
    """The size of a candidate (L-S2): the node count of an obligation's body and applicability (Lit(True) is 0), or
    of a history's argument and expectation terms plus one per call; NONE is 0."""
    if obligation is None:
        return 0
    if isinstance(obligation, obligations.HistoryObligation):
        total = 0
        for call in obligation.history.calls:
            total += 1 + sum(_nodes(arg) for arg in call.args) + sum(_nodes(value) for _name, value in call.kwargs)
        total += sum(_nodes(expect.term) for expect in obligation.history.expects if expect.term is not None)
        return total
    return _nodes(obligation.body) + _nodes(obligation.applicability)


def _nodes(term: terms.Term) -> int:
    if isinstance(term, terms.Lit):
        return 0 if term == terms.Lit(True) else 1
    if isinstance(term, (terms.Role, terms.Var, terms.AtEvent)):
        return 1
    if isinstance(term, (terms.Op, terms.Apply)):
        return 1 + sum(_nodes(arg) for arg in term.args)
    if isinstance(term, terms.Quant):
        return 1 + _nodes(term.body)
    if isinstance(term, terms.Comp):
        return 1 + _nodes(term.source) + _nodes(term.body)
    raise ValueError(f"not a term: {term!r}")


def _call_text(call: histories.Call) -> str:
    """The call as the restatement writes it: receiver.name(args), with 'role = ' when it has a result."""
    target = f"{call.receiver}.{call.name}" if call.receiver is not None else call.name
    args = [proposal_expr.render_term(arg) for arg in call.args]
    args += [f"{name}={proposal_expr.render_term(value)}" for name, value in call.kwargs]
    text = f"{target}({', '.join(args)})"
    return text if call.result is None else f"{call.result} = {text}"


def _expect_text(expect: histories.Expect) -> str:
    """The expectation as the restatement writes it (its result role is not known here, so none is named)."""
    if expect.kind == "raise":
        return f"{expect.event} raises {expect.exception}"
    if expect.term is None:
        raise ValueError(f"the expectation at {expect.event} has no term")
    if expect.kind == "return":
        return f"{expect.event} returns {restatement.words(expect.term)}"
    return f"after {expect.event}, {restatement.words(expect.term)}"
