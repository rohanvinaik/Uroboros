"""The solver: decide a query from scoped premises by exact finite enumeration (docs/INTENT_LANGUAGE.md, The solver;
docs/BUILD_SPEC.md, L1). After TrialLedger's assertion_formula and decide (layer2/entail.py).

Frozen interface (L1, unit 8):
    Domain(values, closed=False): frozen dataclass; the finite values a role can take. An open domain (the default)
        also has one extra member, evaluate.UNLISTED, standing for every value not listed, as TrialLedger keeps an
        unlisted member on an open enumerated domain. UNLISTED is a value no assertion names: it differs from every
        named value, but ordering, arithmetic and the like are Undefined("unlisted") on it, so a domain never acts
        as an unnamed premise: x >= 0 over the open domain (0, 1, 2, 3) with no premises is undetermined, while
        required x == 1 entails x == 1, and required x > 2 leaves x == 3 undetermined (x could be 4). A closed domain is the caller's assertion that the values are exhaustive (a bool, a declared
        finite sort) and has no extra member.
    Decision(code, deciding, blockers, witness, status=None): frozen dataclass. code is one of
        codes.codes_of("solver"). deciding: obligation ids of a minimal deciding set (minimal, not necessarily
        minimum) for entailed, refuted, undetermined and inconsistent; for out_of_scope, the scoped-out premises
        that speak of the query; () for bounded and unsupported_query. blockers: sorted tuple of evidence strings.
        witness: {"positive": assignment or None, "negative": assignment or None} for entailed, refuted and
        undetermined; None otherwise. status: obligations.weakest of the deciding premises' statuses; None when
        deciding is empty.
    decide(query, premises, context, domains, ceiling, relations=None) -> Decision. domains maps a role key to a
        Domain. ValueError for two premises with one id.
    BLOCKER_KINDS: the kinds of blocker.

Blockers are evidence detail for the consumer, not codes: the verdict is the code. Each is "<kind>:<detail>", and the
kinds are listed in BLOCKER_KINDS. A blocker is matched by its whole string, never by a prefix, so the ids a and a:b
cannot hide each other's blocker.

Order of decision (TrialLedger entail.py, 400-460):
    1. contributing premises are chosen (below);
    2. every connected component of them is checked for a contradiction among its defined premises. A component
       over the ceiling is skipped and named ceiling:<size>:<its role keys, comma-separated>. Any contradiction is inconsistent, and nothing
       is entailed from it, wherever it lies;
    3. out_of_scope, when no in-scope premise (contributing, or dropped for a missing or empty domain) mentions the
       query's roles but a scoped-out one does;
    4. unsupported_query, when a role of the query has a missing or an empty closed domain;
    5. bounded, when the query's component, with the query's roles, exceeds the ceiling (ceiling:<size>:<role keys>);
    6. the verdict over the query's component.

Premise contribution (required: applicability -> body; forbidden: applicability -> not body). A proposed premise
contributes nothing and records proposed_refused:<id>. Permitted and open premises contribute nothing. A premise
whose scope does not apply in the context is scoped out.

Undefined is unresolved, never false (lead's ruling, after TrialLedger's Opaque content):
    - a premise that is Undefined at an assignment leaves that assignment unconstrained by that premise, and records
      undefined:<id>:<reason> once. It can only weaken a conclusion, and it never makes a component inconsistent;
    - an assignment where the query is Undefined, or not a bool, is feasible and known neither way. So entailed
      needs the query True on every feasible assignment, and refuted needs it False on every one. If any feasible
      assignment leaves the query Undefined the verdict is at most undetermined, with undefined:query:<reason>
      once. Only when every feasible assignment is so is the verdict unsupported_query.
A contributing premise that uses a role with no domain, or with an empty closed domain, cannot be enumerated, so it
is not used and records no_domain:<id>:<role> or empty_domain:<id>:<role>. An empty closed domain is not a
contradiction. Dropping a premise only weakens a conclusion. A query role with no domain is unsupported_query with
no_domain:query:<role>, and with an empty closed one, empty_domain:query:<role>.
An undetermined verdict carries no_constraint_mentions_query when no contributing premise shares a role with the
query, and undecided_by_constraints otherwise.
The solver keys an AtEvent value as "role@event" in domains and environments; a Quant domain is a key too.

Standard library only.
"""

from dataclasses import dataclass
from itertools import product
from math import prod

from uroboros import codes
from uroboros.evaluate import UNLISTED, Undefined, evaluate
from uroboros.obligations import Obligation, weakest
from uroboros.relations import Relation, expand
from uroboros.scope import Unit, applies
from uroboros.terms import AtEvent, Apply, Op, Quant, Role

BLOCKER_KINDS: tuple[str, ...] = (
    "proposed_refused",
    "no_domain",
    "empty_domain",
    "undefined",
    "ceiling",
    "no_constraint_mentions_query",
    "undecided_by_constraints",
)


@dataclass(frozen=True)
class Domain:
    values: tuple
    closed: bool = False


@dataclass(frozen=True)
class Decision:
    code: str
    deciding: tuple[str, ...]
    blockers: tuple[str, ...]
    witness: dict | None
    status: str | None = None


@dataclass(frozen=True)
class _Member:
    ob: Obligation
    formula: object
    keys: frozenset[str]


@dataclass
class _Sifted:
    contributing: list[_Member]
    dropped: frozenset[str]
    scoped_out: list[tuple[str, frozenset[str]]]


class _Blockers:
    """The blocker strings, with undefined:<ident>:<reason> recorded once per ident, matched exactly."""

    def __init__(self) -> None:
        self.items: set[str] = set()
        self._undefined: set[str] = set()

    def add(self, blocker: str) -> None:
        self.items.add(blocker)

    def undefined(self, ident: str, reason: str) -> None:
        if ident not in self._undefined:
            self._undefined.add(ident)
            self.items.add(f"undefined:{ident}:{reason}")


def decide(query, premises: tuple[Obligation, ...], context: Unit, domains: dict[str, Domain], ceiling: int,
           relations: dict[str, Relation] | None = None) -> Decision:
    _refuse_duplicate_ids(premises)
    rels = relations or {}
    query = expand(query, rels)
    query_keys = _keys(query)
    blockers = _Blockers()
    sifted = _sift(premises, context, domains, rels, blockers)
    statuses = {ob.id: ob.status for ob in premises}
    query_members, groups = _components(query_keys, sifted.contributing)

    contradiction = _find_contradiction([query_members] + groups, domains, ceiling, blockers)
    if contradiction is not None:
        deciding = _minimal(contradiction, lambda subset: not _feasible(subset, frozenset(), domains, _Blockers()))
        return _verdict("inconsistent", deciding, blockers, statuses)

    speakers = _out_of_scope_speakers(query_keys, sifted)
    if speakers:
        return _verdict("out_of_scope", speakers, blockers, statuses)

    if not _query_has_domains(query_keys, domains, blockers):
        return _verdict("unsupported_query", (), blockers, statuses)

    query_component = _keys_of(query_members, query_keys)
    if _size(query_component, domains) > ceiling:
        blockers.add(_ceiling_blocker(query_component, domains))
        return _verdict("bounded", (), blockers, statuses)

    code, positive, negative = _judge(query, query_members, query_keys, domains, blockers)
    if code == "unsupported_query":
        return _verdict(code, (), blockers, statuses)
    deciding = _minimal(query_members, lambda subset: _judge(query, subset, query_keys, domains, _Blockers())[0] == code)
    if code == "undetermined":
        blockers.add(_undetermined_blocker(query_keys, sifted.contributing))
    return _verdict(code, deciding, blockers, statuses, {"positive": positive, "negative": negative})


def _refuse_duplicate_ids(premises: tuple[Obligation, ...]) -> None:
    seen: set[str] = set()
    for ob in premises:
        if ob.id in seen:
            raise ValueError(f"duplicate obligation id: {ob.id}")
        seen.add(ob.id)


def _sift(premises: tuple[Obligation, ...], context: Unit, domains: dict[str, Domain], rels: dict[str, Relation],
          blockers: _Blockers) -> _Sifted:
    """Split the premises into those that contribute, the keys of those dropped for a missing or empty domain, and
    the keys of those whose scope does not apply."""
    sifted = _Sifted([], frozenset(), [])
    for ob in premises:
        if ob.status == "proposed":
            blockers.add(f"proposed_refused:{ob.id}")
            continue
        if ob.sign in ("permitted", "open"):
            continue
        applicability = expand(ob.applicability, rels)
        body = expand(ob.body, rels)
        if not applies(ob.scope, context):
            sifted.scoped_out.append((ob.id, _keys(applicability) | _keys(body)))
            continue
        formula = _formula(ob.sign, applicability, body)
        keys = _keys(formula)
        if _domain_blockers(ob.id, keys, domains, blockers):
            sifted.dropped = sifted.dropped | keys
            continue
        sifted.contributing.append(_Member(ob, formula, keys))
    return sifted


def _domain_blockers(ident: str, keys: frozenset[str], domains: dict[str, Domain], blockers: _Blockers) -> bool:
    """Record no_domain or empty_domain for each key that cannot be enumerated. True if there was any."""
    found = False
    for key in sorted(keys):
        if key not in domains:
            blockers.add(f"no_domain:{ident}:{key}")
            found = True
        elif _is_empty(domains[key]):
            blockers.add(f"empty_domain:{ident}:{key}")
            found = True
    return found


def _is_empty(domain: Domain) -> bool:
    return domain.closed and not domain.values


def _query_has_domains(keys: frozenset[str], domains: dict[str, Domain], blockers: _Blockers) -> bool:
    return not _domain_blockers("query", keys, domains, blockers)


def _members_of(domain: Domain) -> tuple:
    """The values an assignment can give the role: the listed ones, and UNLISTED when the domain is open."""
    return domain.values if domain.closed else domain.values + (UNLISTED,)


def _ceiling_blocker(keys: frozenset[str], domains: dict[str, Domain]) -> str:
    return f"ceiling:{_size(keys, domains)}:" + ",".join(sorted(keys))


def _size(keys: frozenset[str], domains: dict[str, Domain]) -> int:
    return prod(len(_members_of(domains[k])) for k in keys)


def _formula(sign: str, applicability, body):
    if sign == "required":
        return Op("or", (Op("not", (applicability,)), body))
    return Op("or", (Op("not", (applicability,)), Op("not", (body,))))


def _keys(term) -> frozenset[str]:
    """Domain keys a term reads: a role's name, an AtEvent's "role@event", and a quantifier's domain."""
    if isinstance(term, Role):
        return frozenset({term.name})
    if isinstance(term, AtEvent):
        return frozenset({f"{term.role}@{term.event}"})
    if isinstance(term, (Op, Apply)):
        return frozenset().union(*(_keys(arg) for arg in term.args)) if term.args else frozenset()
    if isinstance(term, Quant):
        return _keys(term.body) | {term.domain}
    return frozenset()


def _keys_of(members: list[_Member], base: frozenset[str]) -> frozenset[str]:
    return frozenset(base).union(*(m.keys for m in members))


def _close(seed: frozenset[str], pool: list[_Member]) -> tuple[list[_Member], list[_Member]]:
    """The members of the pool connected to the seed through shared keys, and the rest of the pool."""
    keys = set(seed)
    members: list[_Member] = []
    rest = list(pool)
    grew = True
    while grew:
        grew = False
        for m in list(rest):
            if m.keys & keys:
                keys |= m.keys
                members.append(m)
                rest.remove(m)
                grew = True
    return sorted(members, key=lambda m: m.ob.id), rest


def _components(query_keys: frozenset[str], contributing: list[_Member]) -> tuple[list[_Member], list[list[_Member]]]:
    """The query's component, and the other connected components of the contributing premises."""
    query_members, rest = _close(query_keys, contributing)
    groups: list[list[_Member]] = []
    while rest:
        seed = rest[0]
        members, rest = _close(seed.keys, rest[1:])
        groups.append(sorted([seed] + members, key=lambda m: m.ob.id))
    return query_members, groups


def _find_contradiction(components: list[list[_Member]], domains: dict[str, Domain], ceiling: int,
                        blockers: _Blockers) -> list[_Member] | None:
    """The first component whose defined premises cannot all hold. A component over the ceiling is skipped, named."""
    for members in components:
        if not members:
            continue
        keys = _keys_of(members, frozenset())
        if _size(keys, domains) > ceiling:
            blockers.add(_ceiling_blocker(keys, domains))
            continue
        if not _feasible(members, frozenset(), domains, blockers):
            return members
    return None


def _out_of_scope_speakers(query_keys: frozenset[str], sifted: _Sifted) -> tuple[str, ...]:
    """The scoped-out premises that speak of the query, when no in-scope premise does."""
    if not query_keys:
        return ()
    if sifted.dropped & query_keys or any(m.keys & query_keys for m in sifted.contributing):
        return ()
    return tuple(sorted(ident for ident, keys in sifted.scoped_out if keys & query_keys))


def _undetermined_blocker(query_keys: frozenset[str], contributing: list[_Member]) -> str:
    if any(m.keys & query_keys for m in contributing):
        return "undecided_by_constraints"
    return "no_constraint_mentions_query"


def _feasible(members: list[_Member], base: frozenset[str], domains: dict[str, Domain], blockers: _Blockers) -> list:
    """The assignments over the component's keys where no member is False. An Undefined member is unresolved:
    it neither holds nor fails at that assignment, and records its blocker."""
    keys = sorted(_keys_of(members, base))
    found = []
    for combo in product(*(_members_of(domains[k]) for k in keys)):
        env = dict(zip(keys, combo))
        feasible = True
        for m in members:
            value = evaluate(m.formula, env)
            if isinstance(value, Undefined):
                blockers.undefined(m.ob.id, value.reason)
            elif value is False:
                feasible = False
        if feasible:
            found.append(env)
    return found


def _judge(query, members: list[_Member], base: frozenset[str], domains: dict[str, Domain], blockers: _Blockers):
    """The code for the query over the members' feasible assignments, with a witness for each side. Entailed needs
    the query True on every feasible assignment and refuted needs it False on every one; one that leaves it
    Undefined (or not a bool) is known neither way, so the verdict is then undetermined."""
    feasible = _feasible(members, base, domains, blockers)
    if not feasible:
        return "inconsistent", None, None
    positive = negative = None
    defined = unresolved = 0
    for env in feasible:
        value = evaluate(query, env)
        if isinstance(value, Undefined):
            blockers.undefined("query", value.reason)
            unresolved += 1
        elif not isinstance(value, bool):
            blockers.undefined("query", "not boolean")
            unresolved += 1
        else:
            defined += 1
            if value and positive is None:
                positive = dict(env)
            if not value and negative is None:
                negative = dict(env)
    if defined == 0:
        return "unsupported_query", None, None
    if unresolved or (positive is not None and negative is not None):
        return "undetermined", positive, negative
    return ("entailed" if positive is not None else "refuted"), positive, negative


def _minimal(members: list[_Member], still) -> tuple[str, ...]:
    """Drop members one at a time, in id order, while the verdict stays the same. The remainder is minimal."""
    current = list(members)
    for m in list(members):
        candidate = [x for x in current if x is not m]
        if still(candidate):
            current = candidate
    return tuple(sorted(x.ob.id for x in current))


def _verdict(code: str, deciding: tuple[str, ...], blockers: _Blockers, statuses: dict[str, str],
             witness: dict | None = None) -> Decision:
    assert codes.is_code("solver", code), code
    status = weakest(tuple(statuses[i] for i in deciding)) if deciding else None
    return Decision(code, deciding, tuple(sorted(blockers.items)), witness, status)
