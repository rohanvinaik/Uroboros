"""The reader's claims (docs/BUILD_SPEC.md, 2C unit 12, L5 of the deterministic reader): propositions with their commitment. A tree of
unit 10 becomes what it may be in the intent language, a conditional raise among them (S15). An obligation has a body under an
applicability (obligations.py), so a conditional is committed as one rule, neither arm alone, and an outcome with no condition we can
read is not committed on its guess. This layer also holds the coverage gate (every token accounted for: GSE's abstain rather than
guess) and the names a refusal can take.

Frozen interface (2C unit 12, pure):
    COMMITMENTS: "obligation", "rule", "non_bearing", "unresolved".
    WHYS: the names a refusal can take (the spec's list, in its order).
    Claim(condition, outcome, commitment, span, why, sign="required"): frozen. sign is "required", or "forbidden" for a negated raise
        (the outcome term is then the raise itself, body `result == raises(E)`). A rule has a condition and an outcome and why "".
        non_bearing has why "heading". unresolved has why a name of WHYS and span the refused span.
    claims(trees, tokens, frame) -> tuple[Claim, ...]: every tree's claims in the order of the text; an Unread becomes unresolved.

Decisions of the build:
    - An outcome with no condition is a `rule` claim whose condition is `Lit(True)`, sign by its outcome (2R unit 1, replacing rule 3).
    - An `otherwise` statement is `unresolved` with why `consequent_unattached` (it has no condition until unit 13) and its outcome
      term set, over the span of its OTHERWISE linker. Unit 13 gives it its condition.
    - The coverage gate exempts the stops between statements (gse_code_parse.STOPS), which also break a run; each maximal run of
      consecutive tokens no claim's span holds is one `unread_token` claim over the run. A sentence the parser refused is accounted for in
      full by its one refusal claim (over the refused span), so no claim follows it from the rest of that sentence (the lead, 2026-12-06).
    - A third-register sentence (Phase 2M, unit 14) is a claim of commitment `state` carrying its StateItems; one for a class whose declarations
      already name its state is non_bearing `declared`; two holding sentences of one noun are `role_ambiguous`.
    - A type restatement (unit 10's `Clause("type")`) agrees when its type entry's sort is the role's declared sort, the other way about
      when negated: `non_bearing` `type_restatement`, else `unresolved` `type_mismatch`, over the clause's span.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from uroboros import terms
from uroboros.gse_code_operators import evaluate
from uroboros.gse_code_parse import STOPS, Op, Unread
from uroboros.gse_code_sentence import Clause, Linked
from uroboros.gse_code_tokens import Frame, Token

Span = tuple[int, int]
COMMITMENTS: tuple[str, ...] = ("obligation", "rule", "non_bearing", "unresolved", "state")
WHYS: tuple[str, ...] = (
    "no_rule", "no_outcome", "unread_token", "unparsed", "antecedent_unattached", "consequent_unattached", "antecedent_twice",
    "range_unspecified", "empty_condition", "and_or_mixed", "type_mismatch", "subject_unread", "subject_ambiguous",
    "complement_scope", "complement_of_unread", "complement_empty", "after_complement", "frame_unbuilt",
    "result_misplaced", "arith_chain", "rounding_unread", "role_ambiguous",
)


@dataclass(frozen=True)
class Claim:
    condition: terms.Term | None
    outcome: terms.Term | None
    commitment: str
    span: tuple[int, int]
    why: str
    sign: str = "required"
    state: tuple = ()  # a commitment "state": the gse_code_state.StateItems of the sentence, one or several obligations or an abstract role


def claims(trees: tuple, tokens: tuple[Token, ...], frame: Frame) -> tuple[Claim, ...]:
    """Every tree's claims, then the coverage gate's, in the order of the text."""
    found = [claim for tree in trees for claim in _of_tree(tree, frame)]
    found = _unambiguous_holdings(found)
    found += _uncovered(found, tokens, _refused_sentences(trees, tokens) + [gap for tree in trees for gap in _joins(tree)])
    return tuple(sorted(found, key=lambda claim: claim.span[0]))


def _of_tree(tree, frame: Frame) -> list[Claim]:
    if isinstance(tree, Unread):
        return [_refused(tree.why, tree.span)]
    if isinstance(tree, Clause):
        return [_of_clause(tree, frame)]
    if tree.linker == "AND":
        return [claim for child in tree.clauses for claim in _of_tree(child, frame)]
    if tree.linker == "OTHERWISE":
        return [_of_otherwise(tree, frame)]
    return [_of_implies(tree, frame)]


def _of_clause(clause: Clause, frame: Frame) -> Claim:
    if clause.kind == "state":
        if all(item.kind == "declared" for item in clause.parts):
            return Claim(None, None, "non_bearing", clause.span, "declared")
        return Claim(None, None, "state", clause.span, "", "required", clause.parts)
    if clause.kind == "heading":
        return Claim(None, None, "non_bearing", clause.span, "heading")
    if clause.kind == "type":
        return _of_type(clause, frame)
    (outcome,) = clause.parts      # a statement with no condition (2R unit 1), or a precondition (unit 5a): a rule under Lit(True)
    term = evaluate(_stated(outcome), frame)
    if isinstance(term, str):
        return _refused(term, outcome.span)
    return Claim(terms.Lit(True), term, "rule", clause.span, "", _sign_of(outcome))


def _unambiguous_holdings(found: list[Claim]) -> list[Claim]:
    """Two holding sentences of one noun in a span are `role_ambiguous`: the later one is refused (design item 1, Q1)."""
    seen: set[str] = set()
    out = []
    for claim in found:
        names = [item.role.name for item in claim.state if item.kind == "value" and item.role is not None]
        if any(name in seen for name in names):
            out.append(_refused("role_ambiguous", claim.span))
            continue
        seen.update(names)
        out.append(claim)
    return out


def _of_type(clause: Clause, frame: Frame) -> Claim:
    """A type restatement agrees when the type entry's sort is the role's declared sort (the other way about when negated)."""
    (op,) = clause.parts
    role, typed = op.operands
    stated = typed.entry.operator.sort if typed.entry is not None and typed.entry.operator is not None else None
    declared = dict(frame.roles).get(str(role.token.value))
    if (declared == stated) == (op.sign == 1):
        return Claim(None, None, "non_bearing", clause.span, "type_restatement")
    return _refused("type_mismatch", clause.span)


def _of_implies(tree: Linked, frame: Frame) -> Claim:
    condition_clause, consequent_clause = tree.clauses
    (condition_op,), (outcome_op,) = condition_clause.parts, consequent_clause.parts
    condition = evaluate(condition_op, frame)
    if isinstance(condition, str):
        return _refused(condition, tree.span)
    outcome = evaluate(_stated(outcome_op), frame)
    if isinstance(outcome, str):
        return _refused(outcome, tree.span)
    return Claim(condition, outcome, "rule", tree.span, "", _sign_of(outcome_op))


def _of_otherwise(tree: Linked, frame: Frame) -> Claim:
    (clause,) = tree.clauses
    (outcome_op,) = clause.parts
    outcome = evaluate(_stated(outcome_op), frame)
    if isinstance(outcome, str):
        return _refused(outcome, clause.span)
    return Claim(None, outcome, "unresolved", tree.span, "consequent_unattached", _sign_of(outcome_op))


def _sign_of(outcome: Op) -> str:
    """A negation in an outcome is the brief's sign (2R item 3): any outcome Op of sign -1 is `forbidden`."""
    return "forbidden" if outcome.sign == -1 else "required"


def _stated(outcome: Op) -> Op:
    """The outcome as stated: evaluated with sign +1, since only a condition's sign complements."""
    return dataclasses.replace(outcome, sign=1) if outcome.sign == -1 else outcome


def _refused(why: str, span: tuple[int, int]) -> Claim:
    return Claim(None, None, "unresolved", span, why)


def _uncovered(found: list[Claim], tokens: tuple[Token, ...], accounted: list[Span]) -> list[Claim]:
    """The coverage gate: one unread_token claim per maximal run of consecutive tokens no claim's span and no refused sentence holds.
    A stop between statements is exempt and breaks a run."""
    held = [c.span for c in found] + accounted
    runs: list[list[Token]] = []
    previous_open = False
    for token in tokens:
        open_ = not _stop(token) and not any(a <= token.span[0] and token.span[1] <= b for a, b in held)
        if open_:
            if previous_open:
                runs[-1].append(token)
            else:
                runs.append([token])
        previous_open = open_
    return [_refused("unread_token", (run[0].span[0], run[-1].span[1])) for run in runs]


def _joins(tree) -> list[Span]:
    """The connective between the statements an `and` joins: the gap between one statement's span and the next's is accounted for."""
    if not isinstance(tree, Linked) or tree.linker != "AND":
        return []
    gaps = [(a.span[1], b.span[0]) for a, b in zip(tree.clauses, tree.clauses[1:])]
    return gaps + [gap for child in tree.clauses for gap in _joins(child)]


def _refused_sentences(trees: tuple, tokens: tuple[Token, ...]) -> list[Span]:
    """For each tree the parser refused, the sentence it stands in: from after the last final stop before it to the next final stop."""
    stops = [t.span for t in tokens if t.kind == "PUNCT" and t.text == "."]
    end_of_text = tokens[-1].span[1] if tokens else 0
    spans = []
    for tree in trees:
        if not isinstance(tree, Unread):
            continue
        start = max((e for _, e in stops if e <= tree.span[0]), default=0)
        end = min((e for s0, e in stops if s0 >= tree.span[1]), default=end_of_text)
        spans.append((start, end))
    return spans


def _stop(token: Token) -> bool:
    return token.kind == "PUNCT" and token.text in STOPS
