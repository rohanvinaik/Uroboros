"""uroboros.semantics.emit — L6, committed claims to a function's contract parts (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator; ``frame["prose"]`` added with the integrator, 2026-11-12):

emit(claims, frame) -> dict  ``frame`` is ``{"inputs", "functions", "prose"}``: the reading's frame and the prose its
                             claims' spans index. Returns ``{"premises": <the contract's premises form, status proposed> | None, "domain": <a
                             contract domain expression> | None, "frame": {"inputs", "returns", "raises",
                             "functions"}, "refused": [{"span", "why"}], "non_bearing": [{"span", "why"}]}``.
                             Rules come from Conditionals over one input against literals; relations from everything
                             else (defining ``result == E``, refusal ``(raised == 'Exc') == cond``, properties,
                             ``SILENT`` where the brief is silent); each with its clause, the claim's exact span. A
                             claim it cannot emit is refused by span, never dropped. Premises pass
                             ``contract._premises_ok``.

The first register's emission, ported from ``uroboros.harness.brief._premises`` and ``reading``. Claims carry
``(start, end)`` offsets and a contract part carries exact text, cut from ``frame["prose"]``; a rule whose result is
no name is named by its claim's provenance (its sign word). emit only renders: every refusal and every complement was
decided in ``claims``. Rules keep each comparison exactly as stated and are listed
in prose order with unique ids; ``results`` lists each outcome once, in order. The refused spans are listed sorted and
once each, the non-bearing ones sorted; a reading with nothing read and nothing refused is refused as ``no_rule``,
over the whole prose. A reading is never partial: any refusal means no premises. The first register reads no domain
and no relation.

two_inputs: a rule whose condition compares two inputs ("at or below the allowance") is no rule (a rule compares one
input with a constant) but a relation, defining its outcome where its condition holds and silent elsewhere:
``SILENT if used > included else result == 0``, or ``... else raised == 'ValueError'`` for a refusal. Its id is
named as a rule's, in prose order with the rules, and ``results`` still closes the outcomes, every one a literal.

arithmetic: a rule whose outcome is a term is a relation like a rule over two inputs, and an obligation is the
relation ``result == <term>``; a term is written as Python a relation reads (``python``), a count in closed form,
``len(range(least, greatest + 1))``. Exact division has no exact form among the relation builtins (no Fraction), so
a claim that holds it is refused, ``division_inexact``, never rounded. With any term among the outcomes, ``results``
is left open.

apply: an application is written ``f(a, b)`` and "f refuses x" ``refuses(f, x)``, both read by the relation decider
through f's own premises; a rule holding either is a relation.

refusals under the closure: the premises' deciders close a function stated by relations alone (it returns wherever
none of its refusals applies), so a refusal that cannot be a rule is a refusal relation, ``(raised == 'E') ==
<condition>``, and all the brief's refusals of that exception are one, their conditions disjoined: the brief's whole
account of when it raises. ``results`` keeps their outcome beside the rules'.

transforms: a library transform is written as the Python it names (``len(x)``, ``x.strip(' ')``, ``x.lower()``,
``x.replace('-', '')``, ``x.split('\\n')``), an end character as a slice (``x[-1:]``), a character's membership as
``in``, and ANY over the lines as ``any(...)``; a rule holding any of them is a relation.

discourse: a quotient rounded to whole units by the brief's tie rule is written in integer arithmetic alone, n/d half
away from zero as ``(1 if n >= 0 else -1) * ((2 * abs(n) + d) // (2 * d))`` (a half toward zero likewise; a half to
even has no such form here and is refused). Its quotients are put in one form first, the same exact value: ``(a / b)
/ c`` is ``a / (b * c)`` and a divisor of int constants alone is folded to one, so "/ 100 / 100" is written as "/
10000"; a divisor that is not then a positive int constant is ``division_inexact``. An obligation that the result be exact is ``isinstance(result, int) and not isinstance(result, bool)``, and
how it is computed ("integer arithmetic only, never a float"), which no premise observes, is an ``unexpressed`` entry
``{"clause", "held_by"}`` of the premises, ``held_by`` saying honestly what is decided instead. Definitions, rounding
sentences, unit equations and permissions read by their checks are listed among the non-bearing spans, each with its
reason.

domains: the ``domain`` claims become the contract's ``domain``, one expression over the inputs, their comparisons
conjoined in prose order, each once: "Both inputs are nonnegative integers" is ``used >= 0 and included >= 0``. Like
the premises it is given only for a reading that refuses nothing.
"""

from __future__ import annotations

import copy
import re

from uroboros.semantics import formal
from uroboros.semantics.predicates import (
    Apply,
    Arithmetic,
    Comparison,
    Conditional,
    Conjunction,
    Disjunction,
    Index,
    Interval,
    Literal,
    Membership,
    Negation,
    Outcome,
    Quantified,
    Refusal,
    TypeAssertion,
    Var,
)

_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_OP = {frozenset({-1}): "<", frozenset({-1, 0}): "<=", frozenset({1}): ">", frozenset({0, 1}): ">=", frozenset({0}): "==", frozenset({-1, 1}): "!="}


def outcome(predicate: object) -> str:
    """An Outcome or Refusal in the premises form: ``returns:<literal>`` or ``raises:<Exception>`` (pure)."""
    if isinstance(predicate, Refusal):
        return f"raises:{predicate.exception.value}"
    if isinstance(predicate, Outcome):
        return f"returns:{predicate.value.value!r}"
    raise ValueError(f"not an outcome: {predicate!r}")


def _rule_id(predicate: object, sign: str | None, n: int) -> str:
    """A rule's id: its result when that is a name-like string, else its sign word, else ``r<n>`` (pure)."""
    value = predicate.value.value if isinstance(predicate, Outcome) and isinstance(predicate.value, Literal) else None
    if isinstance(value, str) and _IDENT.fullmatch(value):
        return value
    return sign or f"r{n}"


_NEGATED = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}


def _side(term: object) -> str:
    """A comparison's side as Python: an input by name, a constant by its literal (pure)."""
    return term.name if isinstance(term, Var) else repr(term.value)


def _bounds(domain: object) -> tuple:
    """A count's units as two Python bounds, the least and the greatest (pure)."""
    low, high = [], []
    for c in domain.parts:
        side = python(c.rhs, top=True)
        if c.signs in (frozenset({0, 1}), frozenset({1})):
            low.append(side if 0 in c.signs else f"{python(c.rhs)} + 1")
        else:
            high.append(side if 0 in c.signs else f"{python(c.rhs)} - 1")
    pick = {1: "{0}", 2: "{name}({0}, {1})"}
    return pick[len(low)].format(*low, name="max"), pick[len(high)].format(*high, name="min")


def python(term: object, top: bool = False) -> str:
    """A term as a Python expression a relation reads (pure). A count, the sum of one over each unit between two
    bounds, is ``len(range(least, greatest + 1))``: exact, and as quick for a large bound as for a small one."""
    if isinstance(term, Literal):
        return repr(term.value)
    if isinstance(term, Var):
        return term.name
    if isinstance(term, Conditional):
        return f"({python(term.consequent)} if {_part(term.condition, False)} else {python(term.alternative)})"
    if isinstance(term, Arithmetic) and term.op.startswith("round_"):
        return _rounding(term)
    if isinstance(term, Arithmetic) and term.op == "sum":
        (counted,) = term.operands
        low, high = _bounds(counted.domain)
        return f"len(range({low}, {high} + 1))"
    if isinstance(term, Arithmetic):
        left, right = term.operands
        text = f"{python(left)} {term.op} {python(right)}"
        return text if top else f"({text})"
    if isinstance(term, Apply) and term.callee == "@integer":
        return f"int({python(term.args[0])})"
    if isinstance(term, Apply) and term.callee == "@component":
        subject, delimiter, index = (python(arg) for arg in term.args)
        return f"({subject}).split({delimiter}, {formal.MAX_PARTS})[{index}]"
    if isinstance(term, Apply) and term.callee == "@split_count":
        subject, delimiter, limit = (python(arg) for arg in term.args)
        return f"len(({subject}).split({delimiter}, {limit}))"
    if isinstance(term, Apply) and term.callee == "@ascii_decimal":
        subject, limit = (python(arg) for arg in term.args)
        return f"(0 < len({subject}) <= {limit} and ({subject}).isascii() and ({subject}).isdecimal())"
    if isinstance(term, Apply) and term.callee in _LIBRARY:
        return _LIBRARY[term.callee].format(*(python(a) for a in term.args))
    if isinstance(term, Apply):
        return f"{term.callee}({', '.join(python(a, top=True) for a in term.args)})"
    if isinstance(term, Index):
        return f"{python(term.term)}[:1]" if term.index.value == 0 else f"{python(term.term)}[-1:]"
    raise ValueError(f"not a term: {term!r}")


# The library transforms (``operators.LIBRARY``) as Python a relation reads; an end character is a slice of at most
# one character, so "the last character" of an empty string is none, never an error.
_LIBRARY = {"len": "len({0})", "strip": "{0}.strip({1})", "lower": "{0}.lower()", "remove": "{0}.replace({1}, '')", "lines": "{0}.split('\\n')"}


_LOW = {frozenset({0, 1}): "<=", frozenset({1}): "<"}  # a range's low bound, written before its term
_HIGH = {frozenset({0, -1}): "<=", frozenset({-1}): "<"}  # and its high bound, after


def _range(part: Interval) -> str:
    """A range held whole as one chained comparison, ``low <= x <= high`` (each bound as inclusive as stated)."""
    low = f"{python(part.low.rhs)} {_LOW[part.low.signs]} " if part.low is not None else ""
    high = f" {_HIGH[part.high.signs]} {python(part.high.rhs)}" if part.high is not None else ""
    return f"{low}{python(part.term)}{high}"


def _part(part: object, negated: bool) -> str:
    """One condition of a rule as Python, or its negation: a comparison, a range (``0 <= len(text) <= 12``), "f
    refuses x" (``refuses(f, x)``), a character in a string (``'=' in line``), or ANY over the lines (``any(... for
    _line in text.split('\\n'))``)."""
    if isinstance(part, Literal) and part.type == "bool":
        return repr(not part.value if negated else part.value)
    if isinstance(part, Negation):
        return _part(part.part, not negated)
    if isinstance(part, Conjunction | Disjunction):
        connector = " and " if isinstance(part, Conjunction) else " or "
        text = "(" + connector.join(_part(term, False) for term in part.parts) + ")"
        return f"not {text}" if negated else text
    if isinstance(part, Apply) and part.callee == "@ascii_decimal":
        text = python(part)
        return f"not {text}" if negated else text
    if isinstance(part, Var) and part.type == "bool":
        text = python(part)
        return f"not {text}" if negated else text
    if isinstance(part, Interval):
        return f"not ({_range(part)})" if negated else _range(part)
    if isinstance(part, TypeAssertion):
        call = part.term
        text = f"refuses({', '.join([call.callee, *(python(a, top=True) for a in call.args)])})"
        return f"not {text}" if negated else text
    if isinstance(part, Quantified):
        text = f"any({_part(part.body, False)} for {part.var.name} in {python(part.domain)})"
        return f"not {text}" if negated else text
    if isinstance(part, Membership):
        inside = (part.sign > 0) != negated
        return f"{python(part.element)} {'in' if inside else 'not in'} {python(part.collection)}"
    op = _NEGATED[_OP[part.signs]] if negated else _OP[part.signs]
    return f"{python(part.lhs)} {op} {python(part.rhs)}"


# A quotient n / d (d a positive whole number) rounded to the nearest whole, in integers alone (exact at any size): the
# sign, times the size's whole part after adding half of d, by tie rule.
_ROUNDINGS = {
    "round_half_away": "(1 if {n} >= 0 else -1) * ((2 * abs({n}) + {d}) // (2 * {d}))",
    "round_half_toward": "(1 if {n} >= 0 else -1) * ((2 * abs({n}) + {d} - 1) // (2 * {d}))",
}


def _folded(term: object) -> int | None:
    """A term of int constants alone under ``+ - *`` and negation, as its value (pure); None for any other term."""
    if isinstance(term, Literal):
        return term.value if term.type == "int" and type(term.value) is int else None
    if not isinstance(term, Arithmetic) or term.op not in ("+", "-", "*", "neg"):
        return None
    values = [_folded(o) for o in term.operands]
    if None in values:
        return None
    if term.op == "neg":
        return -values[0]
    left, right = values
    return left + right if term.op == "+" else left - right if term.op == "-" else left * right


def _normal(term: object) -> object:
    """A term with its quotients in one form (pure, the same exact value): ``(a / b) / c`` is ``a / (b * c)``, and a
    divisor of int constants alone is folded to one constant, so "/ 100 / 100" is "/ 10000"."""
    if not isinstance(term, Arithmetic) or term.op == "sum":
        return term
    term = Arithmetic(term.op, tuple(_normal(o) for o in term.operands))
    if term.op != "/":
        return term
    left, right = term.operands
    if isinstance(left, Arithmetic) and left.op == "/":
        return _normal(Arithmetic("/", (left.operands[0], Arithmetic("*", (left.operands[1], right)))))
    value = _folded(right)
    return term if value is None or isinstance(right, Literal) else Arithmetic("/", (left, Literal(value, "int")))


def _rounding(term: Arithmetic) -> str:
    """A rounded term as Python: a quotient by a positive whole number in integer arithmetic (its quotients in one form
    first, ``_normal``); any other term, whole already, as itself. ``round_half_even`` of a quotient has no such form
    here, and is refused by emit."""
    (inner,) = term.operands
    inner = _normal(inner)
    if isinstance(inner, Arithmetic) and inner.op == "/" and isinstance(inner.operands[1], Literal) and inner.operands[1].type == "int" and inner.operands[1].value > 0 and term.op in _ROUNDINGS:
        return _ROUNDINGS[term.op].format(n=python(inner.operands[0]), d=python(inner.operands[1]))
    if _divides(inner):
        raise ValueError(f"no exact rounding of {inner!r}")
    return python(inner, top=True)


def _said(consequent: object) -> str:
    """What an outcome says, as a relation reads it: ``result == <value>``, ``raised == '<Exception>'``, or of an exact
    result (discourse) that it is an int, never a bool."""
    if isinstance(consequent, Refusal):
        return f"raised == {consequent.exception.value!r}"
    if isinstance(consequent, TypeAssertion):
        return "isinstance(result, int) and not isinstance(result, bool)"
    return f"result == {python(consequent.value, top=True)}"


def _literal(consequent: object) -> bool:
    return isinstance(consequent, Refusal) or isinstance(consequent, Outcome) and isinstance(consequent.value, Literal)


def _relation(condition: object, consequent: object) -> str:
    """A rule over two inputs, or with a term for its outcome, as a relation: its outcome where its condition holds,
    ``SILENT`` elsewhere (pure)."""
    parts = condition.parts
    guard = _part(parts[0], True) if len(parts) == 1 else "not (" + " and ".join(_part(c, False) for c in parts) + ")"
    return f"SILENT if {guard} else {_said(consequent)}"


def _divides(term: object) -> bool:
    """Whether a term holds exact division that no relation builtin computes exactly (pure): a quotient rounded to
    whole units by a positive whole number is computed exactly in integers, so it is not one."""
    if isinstance(term, Arithmetic) and term.op in _ROUNDINGS:
        (inner,) = term.operands
        inner = _normal(inner)
        whole = isinstance(inner, Arithmetic) and inner.op == "/" and isinstance(inner.operands[1], Literal) and inner.operands[1].type == "int" and inner.operands[1].value > 0
        return _divides(inner.operands[0]) if whole else _divides(inner)
    if isinstance(term, Arithmetic):
        return term.op == "/" or term.op == "round_half_even" or any(_divides(p) for p in term.operands)
    if isinstance(term, Quantified):
        return any(_divides(c.rhs) for c in term.domain.parts)
    return False


def _consequent(claim: object) -> object:
    return claim.predicate if claim.commitment == "obligation" else claim.predicate.consequent


def _ruled(claim: object) -> bool:
    """Whether a rule claim is a rule in the premises form: one input against literals, a literal outcome (pure)."""
    parts = claim.predicate.condition.parts
    return claim.provenance.get("register") != "typed-result/1" and _literal(claim.predicate.consequent) and all(isinstance(c, Comparison) and isinstance(c.lhs, Var) and isinstance(c.rhs, Literal) for c in parts)


def _condition(condition: object) -> str:
    """A rule's condition as Python, holding where it holds (pure)."""
    parts = [_part(c, False) for c in condition.parts]
    return parts[0] if len(parts) == 1 else "(" + " and ".join(parts) + ")"


def _premises(committed: list, inputs: dict, cite, attributions: dict) -> dict:
    """The rule and obligation claims as proposed premises in the contract's form, in prose order with unique ids:
    rules, and as relations the rules over two inputs, the rules whose outcome is a term and the obligations.
    ``results`` closes the outcomes only when every one is a literal.

    A refusal that cannot be a rule is a refusal relation, ``(raised == 'E') == <condition>``: the premises' closure
    (a function stated by relations alone returns wherever none of its refusals applies) makes the brief's refusals
    its whole account of when it raises, so all its refusals of one exception, once any of them is a relation, are one
    relation, their conditions disjoined in prose order, at the first one's place, its id, and their clauses."""
    ids, seen = [], set()
    for n, claim in enumerate(committed, 1):
        base = _rule_id(_consequent(claim), claim.provenance.get("sign"), n)
        rid, k = base, 2
        while rid in seen:
            rid, k = f"{base}_{k}", k + 1
        seen.add(rid)
        ids.append(rid)
    refusing = {c.predicate.consequent.exception.value for c in committed if c.commitment == "rule" and isinstance(c.predicate.consequent, Refusal) and not _ruled(c)}
    grouped: dict = {}
    for rid, claim in zip(ids, committed, strict=True):
        if claim.commitment == "rule" and isinstance(claim.predicate.consequent, Refusal) and claim.predicate.consequent.exception.value in refusing:
            grouped.setdefault(claim.predicate.consequent.exception.value, []).append((rid, claim))
    out, relations, placed = [], [], set()
    for rid, claim in zip(ids, committed, strict=True):
        consequent = _consequent(claim)
        clause, spans = cite(claim.span)
        if claim.commitment == "obligation":
            relations.append({"id": rid, "when": [], "holds": _said(consequent), "clause": clause})
        elif isinstance(consequent, Refusal) and consequent.exception.value in grouped:
            exception = consequent.exception.value
            if exception not in placed:
                placed.add(exception)
                group = grouped[exception]
                conditions = " or ".join(_condition(c.predicate.condition) for _, c in group)
                citations = [cite(c.span) for _, c in group]
                clauses = "; ".join(text for text, _ in citations)
                spans = [row for _, points in citations for row in points]
                relations.append({"id": rid, "when": [], "holds": f"(raised == {exception!r}) == ({conditions})", "clause": clauses})
            else:
                continue
        elif not _ruled(claim):
            relations.append({"id": rid, "when": [], "holds": _relation(claim.predicate.condition, consequent), "clause": clause})
        else:
            when = [[c.lhs.name, _OP[c.signs], c.rhs.value] for c in claim.predicate.condition.parts]
            out.append({"id": rid, "when": when, "then": outcome(consequent), "clause": clause})
        if spans:
            attributions[rid] = list({row["id"]: row for row in spans}.values())
    premises = {"status": "proposed", "inputs": copy.deepcopy(inputs), "rules": out}
    consequents = [_consequent(claim) for claim in committed]
    if consequents and all(_literal(c) for c in consequents):
        premises["results"] = list(dict.fromkeys(outcome(c) for c in consequents))
    return {**premises, "relations": relations} if relations else premises


def domain(claims: list) -> str | None:
    """The domain the ``domain`` claims state: their comparisons conjoined, in order, each once; None for none (pure)."""
    parts = [_part(c, False) for claim in claims if claim.commitment == "domain"
             for c in (claim.predicate.parts if isinstance(claim.predicate, Conjunction) else (claim.predicate,))]
    return " and ".join(dict.fromkeys(parts)) or None


def _why(claim: object) -> str:
    return claim.provenance.get("why") or ("heading" if claim.predicate is None else "type_restatement")


def _citation(prose, links):
    """Bind reader coordinates to the original spans of each normalized clause."""
    ranges, start = [], 0
    for link in links:
        end = start + len(link["read_as"])
        ranges.append((start, end, link))
        start = end + 1

    def cite(span):
        start, end = span
        sources = [link for low, high, link in ranges if low < end and start < high]
        if sources:
            return "; ".join(link["source"] for link in sources), [row for link in sources for row in link["spans"]]
        return prose[start:end], []

    return cite


def emit(claims: list, frame: dict) -> dict:
    """A function's contract parts from its claims."""
    prose, inputs = frame["prose"], frame["inputs"]
    cite = _citation(prose, frame.get("source_links", ()))
    attributions: dict = {}
    rules = [c for c in claims if c.commitment in ("rule", "obligation")]
    refused = [(c.predicate.span, c.predicate.why) for c in claims if c.commitment == "unresolved"]
    refused += [(c.span, "division_inexact") for c in rules if isinstance(_consequent(c), Outcome) and not _literal(_consequent(c)) and _divides(_consequent(c).value)]
    if not refused and not rules:
        refused.append(((0, len(prose)), "no_rule"))
    non_bearing = sorted((c.span, _why(c)) for c in claims if c.commitment == "non_bearing")
    refused = [{"span": prose[s:e], "why": why} for (s, e), why in sorted(dict.fromkeys(refused))]
    premises = None if refused else _premises(rules, inputs, cite, attributions)
    unexpressed = [{"clause": cite(c.span)[0], "held_by": c.provenance["held_by"]} for c in claims if c.commitment == "abstained" and "held_by" in c.provenance]
    if premises is not None and unexpressed:
        premises["unexpressed"] = unexpressed
    then = [outcome(_consequent(c)) for c in rules if _literal(_consequent(c))]  # a literal's, never an exact result's
    return {
        "premises": premises,
        **({"source_links": {"clauses": attributions, "domain": list({
            row["id"]: row for claim in claims if claim.commitment == "domain" for row in cite(claim.span)[1]
        }.values())}} if frame.get("source_links") else {}),
        "domain": None if refused else domain(claims),
        "frame": {
            "inputs": copy.deepcopy(inputs),
            "returns": list(dict.fromkeys(t for t in then if t.startswith("returns:"))),
            "raises": list(dict.fromkeys(t.removeprefix("raises:") for t in then if t.startswith("raises:"))),
            "functions": list(frame.get("functions") or []),
        },
        "refused": refused,
        "non_bearing": [{"span": prose[s:e], "why": why} for (s, e), why in non_bearing],
    }
