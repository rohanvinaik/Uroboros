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
        undetermined; None otherwise. An assignment may hold UNLISTED (re-exported here for consumers) for an open
        domain: it stands for a value nothing in the component names. status: obligations.weakest of the deciding premises' statuses; None when
        deciding is empty.
    decide(query, premises, context, domains, ceiling, relations=None) -> Decision. domains maps a role key to a
        Domain. ValueError for two premises with one id, and for the id "query", which names the query in blockers.
    BLOCKER_KINDS: the kinds of blocker.

Blockers are evidence detail for the consumer, not codes: the verdict is the code. Each is "<kind>:<detail>", and the
kinds are listed in BLOCKER_KINDS. A blocker is matched by its whole string, never by a prefix, so the ids a and a:b
cannot hide each other's blocker.

Named values: before enumerating, each open domain of a component is extended with every value the component
names, so UNLISTED stands for a value nothing in it names: the literals of its contributing premises and the query,
the values of its domains, and the elements, keys and values of any container among them, deduplicated by
values.same and skipping values that are neither in values.SORTS nor a values.Raised. A role takes a named value only of its
own sort when that sort is in values.SORTS (the sorts of its Role nodes; a role key "role@event" uses the role's), and any
value otherwise. A Raised is the exception: a role takes it only when the component compares that role with a raise (some
eq, ne, in or not_in node has the role, or its "role@event", as one operand and a Lit that is a Raised, or holds one, as the
other), so UNLISTED also stands for a raise of a class nothing names (S17). A closed domain is never extended.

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
An undetermined verdict carries no_constraint_mentions_query when no in-scope premise (contributing, or dropped
for a missing or empty domain) mentions a role of the query, and undecided_by_constraints otherwise: a dropped
premise has its own blocker.
The solver keys an AtEvent value as "role@event" in domains and environments; a Quant domain is a key too.

Standard library only.
"""

from dataclasses import dataclass
from itertools import product
from math import prod

from uroboros import codes, values
from uroboros.compiled import compile_term
from uroboros.evaluate import UNLISTED, Undefined, evaluate, ordered
from uroboros.obligations import Obligation, weakest
from uroboros.relations import Relation, expand
from uroboros.scope import Unit, applies
from uroboros.terms import AtEvent, Apply, Comp, Lit, Op, Quant, Role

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

    def __post_init__(self):
        object.__setattr__(self, "values", tuple(self.values))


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
        self._seen: set[tuple[str, str]] = set()  # the (ident, reason) of each call that was recorded

    def add(self, blocker: str) -> None:
        self.items.add(blocker)

    def undefined(self, ident: str, reason: str) -> None:
        if ident not in self._undefined:
            self._undefined.add(ident)
            self._seen.add((ident, reason))
            self.items.add(f"undefined:{ident}:{reason}")


_MEMO: dict[str, Decision] = {}
_MEMO_LIMIT = 200_000


def decide(query, premises: tuple[Obligation, ...], context: Unit, domains: dict[str, Domain], ceiling: int,
           relations: dict[str, Relation] | None = None) -> Decision:
    """The decision, remembered by its exact arguments: decide_fresh is pure in them, so the same query over the same premises,
    context, domains, ceiling and relations is answered once. The key is their repr, which tells 1, 1.0 and True apart
    where equality would not. A call that raises is not remembered."""
    key = repr((query, premises, context, sorted(domains.items()), ceiling, None if relations is None else sorted(relations.items())))
    found = _MEMO.get(key)
    if found is None:
        found = decide_fresh(query, premises, context, domains, ceiling, relations)
        if len(_MEMO) >= _MEMO_LIMIT:
            _MEMO.clear()
        _MEMO[key] = found
    return found


def decide_fresh(query, premises: tuple[Obligation, ...], context: Unit, domains: dict[str, Domain], ceiling: int,
                 relations: dict[str, Relation] | None = None) -> Decision:
    _refuse_bad_ids(premises)
    rels = relations or {}
    query = expand(query, rels)
    query_keys = _keys(query)
    blockers = _Blockers()
    sifted = _sift(premises, context, domains, rels, blockers)
    statuses = {ob.id: ob.status for ob in premises}
    query_members, groups = _components(query_keys, sifted.contributing)
    query_domains = _extend(domains, _keys_of(query_members, query_keys), [query] + _formulas(query_members))
    others = [(g, _extend(domains, _keys_of(g, frozenset()), _formulas(g))) for g in groups]

    found = _find_contradiction([(query_members, query_domains)] + others, ceiling, blockers)
    if found is not None:
        members, doms = found
        deciding = _minimal(members, lambda subset: not _feasible(subset, frozenset(), doms, _Blockers()))
        return _verdict("inconsistent", deciding, blockers, statuses)

    speakers = _out_of_scope_speakers(query_keys, sifted)
    if speakers:
        return _verdict("out_of_scope", speakers, blockers, statuses)

    if not _query_has_domains(query_keys, domains, blockers):
        return _verdict("unsupported_query", (), blockers, statuses)

    query_component = _keys_of(query_members, query_keys)
    if _size(query_component, query_domains) > ceiling:
        blockers.add(_ceiling_blocker(query_component, query_domains))
        return _verdict("bounded", (), blockers, statuses)

    code, positive, negative = _judge(query, query_members, query_keys, query_domains, blockers)
    if code == "unsupported_query":
        return _verdict(code, (), blockers, statuses)
    deciding = _minimal(query_members,
                        lambda subset: _judge(query, subset, query_keys, query_domains, _Blockers())[0] == code)
    if code == "undetermined":
        blockers.add(_undetermined_blocker(query_keys, sifted))
    return _verdict(code, deciding, blockers, statuses, {"positive": positive, "negative": negative})


def _refuse_bad_ids(premises: tuple[Obligation, ...]) -> None:
    """ValueError for a repeated id, and for "query", which names the query in undefined:query:<reason>."""
    seen: set[str] = {"query"}
    for ob in premises:
        if ob.id == "query":
            raise ValueError('the obligation id "query" is reserved for the query')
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
    if isinstance(term, Comp):
        return _keys(term.source) | _keys(term.body)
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


def _find_contradiction(components: list[tuple[list[_Member], dict[str, Domain]]], ceiling: int,
                        blockers: _Blockers) -> tuple[list[_Member], dict[str, Domain]] | None:
    """The first component whose defined premises cannot all hold, with its domains. A component over the ceiling
    is skipped, named."""
    for members, domains in components:
        if not members:
            continue
        keys = _keys_of(members, frozenset())
        if _size(keys, domains) > ceiling:
            blockers.add(_ceiling_blocker(keys, domains))
            continue
        if not _feasible(members, frozenset(), domains, blockers):
            return members, domains
    return None


def _mentions(query_keys: frozenset[str], sifted: _Sifted) -> bool:
    """Whether an in-scope premise, contributing or dropped for a missing or empty domain, mentions the query's roles."""
    return bool(sifted.dropped & query_keys) or any(m.keys & query_keys for m in sifted.contributing)


def _out_of_scope_speakers(query_keys: frozenset[str], sifted: _Sifted) -> tuple[str, ...]:
    """The scoped-out premises that speak of the query, when no in-scope premise does."""
    if not query_keys or _mentions(query_keys, sifted):
        return ()
    return tuple(sorted(ident for ident, keys in sifted.scoped_out if keys & query_keys))


def _undetermined_blocker(query_keys: frozenset[str], sifted: _Sifted) -> str:
    """A dropped premise that mentions the query counts: its own blocker names why it was not used."""
    if _mentions(query_keys, sifted):
        return "undecided_by_constraints"
    return "no_constraint_mentions_query"


def _formulas(members: list[_Member]) -> list:
    return [m.formula for m in members]


def _nodes(term):
    """Every node of the term."""
    yield term
    if isinstance(term, (Op, Apply)):
        for arg in term.args:
            yield from _nodes(arg)
    elif isinstance(term, Quant):
        yield from _nodes(term.body)
    elif isinstance(term, Comp):
        yield from _nodes(term.source)
        yield from _nodes(term.body)


def _flatten(value, out: list) -> None:
    """The value and, recursively, the elements of a list, tuple, set or frozenset and the keys and values of a
    dict. A value that is neither in the sorts nor a Raised is not a named value."""
    if not values.is_raised(value):
        try:
            values.sort_of(value)
        except ValueError:
            return
    out.append(value)
    if isinstance(value, (list, tuple, set, frozenset)):
        for element in ordered(value):
            _flatten(element, out)
    elif isinstance(value, dict):
        for key, item in value.items():
            _flatten(key, out)
            _flatten(item, out)


def _named_values(domains: dict[str, Domain], keys: frozenset[str], terms: list) -> list:
    """Every value the component names: its literals and the values of its domains, containers taken apart."""
    out: list = []
    for term in terms:
        for node in _nodes(term):
            if isinstance(node, Lit):
                _flatten(node.value, out)
    for key in sorted(keys):
        if key in domains:
            for value in domains[key].values:
                _flatten(value, out)
    return out


def _role_sorts(terms: list) -> dict[str, set[str]]:
    sorts: dict[str, set[str]] = {}
    for term in terms:
        for node in _nodes(term):
            if isinstance(node, Role):
                sorts.setdefault(node.name, set()).add(node.sort)
    return sorts


def _holds_raise(value) -> bool:
    """Whether the value is a Raised, or a container that holds one at any depth."""
    if values.is_raised(value):
        return True
    if isinstance(value, (list, tuple, set, frozenset)):
        return any(_holds_raise(element) for element in value)
    if isinstance(value, dict):
        return any(_holds_raise(k) or _holds_raise(v) for k, v in value.items())
    return False


def _operand_key(term) -> str | None:
    """The domain key of a Role or an AtEvent operand, else None."""
    if isinstance(term, Role):
        return term.name
    if isinstance(term, AtEvent):
        return f"{term.role}@{term.event}"
    return None


def _raise_compared(terms: list) -> frozenset[str]:
    """The keys of the roles some eq, ne, in or not_in node of the terms compares with a raise: one operand a Role or an
    AtEvent, the other a Lit that is a Raised or a container that holds one (S17)."""
    keys: set[str] = set()
    for term in terms:
        for node in _nodes(term):
            if isinstance(node, Op) and node.name in ("eq", "ne", "in", "not_in") and len(node.args) == 2:
                for operand, other in (node.args, node.args[::-1]):
                    key = _operand_key(operand)
                    if key is not None and isinstance(other, Lit) and _holds_raise(other.value):
                        keys.add(key)
    return frozenset(keys)


def _takes(value, sorts: set[str] | None, compares_raise: bool = False) -> bool:
    """A role takes a named value of its own sort; a role whose sort is unknown or outside SORTS takes any. A Raised is
    taken only by a role the component compares with a raise (compares_raise)."""
    if values.is_raised(value):
        return compares_raise
    if not sorts or not sorts <= set(values.SORTS):
        return True
    return values.sort_of(value) in sorts


def _already(value, existing: list) -> bool:
    try:
        return any(values.same(value, other) for other in existing)
    except ValueError:
        return value in existing


def _exact_key(value) -> str | None:
    """values.same's equality as one canonical text (repr for a scalar, which tells 1, 1.0 and True apart; a container is its type and
    its elements' keys, a set or a dict in a sorted order); None where `same` would not decide it (a value outside the sorts, or a
    Raised, which is equal only by its exception)."""
    if values.is_raised(value):
        return f"raised:{value.exception}"
    if isinstance(value, (list, tuple)):
        parts = [_exact_key(item) for item in value]
        return None if None in parts else f"{type(value).__name__}[{', '.join(parts)}]"  # type: ignore[arg-type]
    if isinstance(value, (set, frozenset)):
        parts = [_exact_key(item) for item in value]
        return None if None in parts else f"{type(value).__name__}{{{', '.join(sorted(parts))}}}"  # type: ignore[arg-type,type-var]
    if isinstance(value, dict):
        pairs = [(_exact_key(k), _exact_key(v)) for k, v in value.items()]
        return None if any(a is None or b is None for a, b in pairs) else "dict{" + ", ".join(sorted(f"{a}: {b}" for a, b in pairs)) + "}"
    try:
        values.sort_of(value)
    except ValueError:
        return None
    return repr(value)


def _keys_of_members(members: list) -> set[str] | None:
    """The exact keys of the members, or None when one has none (then every membership is asked pairwise, as before)."""
    keys = [_exact_key(member) for member in members]
    return None if None in keys else set(keys)  # type: ignore[arg-type]


def _already_in(value, members: list, seen: set[str] | None) -> bool:
    """_already(value, members), decided by the exact keys when the value and every member have one; `seen` follows the members."""
    key = None if seen is None else _exact_key(value)
    if seen is None or key is None:
        return _already(value, members)
    if key in seen:
        return True
    seen.add(key)  # the caller appends the value when it is not already there
    return False


def _extend(domains: dict[str, Domain], keys: frozenset[str], terms: list) -> dict[str, Domain]:
    """The domains of one component with each open domain extended by every value the component names, so that
    UNLISTED stands for a value nothing in the component names. A closed domain is never extended."""
    open_keys = [k for k in sorted(keys) if k in domains and not domains[k].closed]
    if not open_keys:
        return domains
    named = _named_values(domains, keys, terms)
    sorts = _role_sorts(terms)
    compared = _raise_compared(terms)
    extended = dict(domains)
    for key in open_keys:
        members = list(domains[key].values)
        seen = _keys_of_members(members)
        for value in named:
            if _takes(value, sorts.get(key.split("@")[0]), key in compared) and not _already_in(value, members, seen):
                members.append(value)
        extended[key] = Domain(tuple(members))
    return extended


_FEASIBLE: dict[str, tuple[list, tuple[tuple[str, str], ...]]] = {}


def _feasible(members: list[_Member], base: frozenset[str], domains: dict[str, Domain], blockers: _Blockers) -> list:
    """The assignments over the component's keys where no member is False. An Undefined member is unresolved:
    it neither holds nor fails at that assignment, and records its blocker. The enumeration is pure in the members'
    formulas, the keys and their domains, so it is done once for them: the decisions of one premise set over many
    outcomes (`_decided`) and the subsets `_minimal` tries repeat it. A hit records the same blockers the enumeration did."""
    keys = sorted(_keys_of(members, base))
    key = repr((tuple((m.ob.id, m.formula) for m in members), keys, [domains[k] for k in keys]))
    found = _FEASIBLE.get(key)
    if found is None:
        recorder = _Blockers()
        found = (_enumerate_feasible(members, keys, domains, recorder), tuple(sorted(recorder._seen)))
        if len(_FEASIBLE) >= _MEMO_LIMIT // 10:
            _FEASIBLE.clear()
        _FEASIBLE[key] = found
    for ident, reason in found[1]:
        blockers.undefined(ident, reason)
    return found[0]


def _enumerate_feasible(members: list[_Member], keys: list[str], domains: dict[str, Domain], blockers: _Blockers) -> list:
    found = []
    checks = [(m, compile_term(m.formula)) for m in members]
    for combo in product(*(_members_of(domains[k]) for k in keys)):
        env = dict(zip(keys, combo))
        feasible = True
        for m, check in checks:
            value = check(env)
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
    ask = compile_term(query)
    for env in feasible:
        value = ask(env)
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
