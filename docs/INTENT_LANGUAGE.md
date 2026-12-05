# The intent language

The intent language is what Uroboros reads a request into, and what every other part reasons over. It is
built as SICP builds a language. What is built is marked in BUILD_SPEC.md's module tables.

Rulings: the 2026-12-04 entries in [rulings.md](rulings.md) on the reader (GSE, the proposal checked against the
spec), on the form of the small model's proposed reading, on its extension to sequences of calls, and on the scope
of the first build; prompts 103 and 093.

The theory is in [THESIS.md](THESIS.md). The sources that use this language are in
[SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md). The operators that act on it are in
[SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md).

## The language

Primitives, means of combination and means of abstraction.

- **Primitives.**
  - Typed values. Equality is exact-typed, so `1` is not `True`.
  - Typed roles: the named things a contract speaks about (an argument, a result, a stored value, a point in
    time).
  - Sorts: the types that roles and values range over. A sort can be ordered, mutable or keyed. These are the
    properties the operators test.
- **Means of combination.**
  - Relations over roles.
  - Guards.
  - Event-linked histories (see Histories below).
- **Means of abstraction.**
  - Named relations with parameters.
  - A named relation is instantiated with capture avoidance.

## Obligations

An obligation is scoped, after TrialLedger's `ScopedAssertion`
(`/Users/rohanvinaik/tools/TrialLedger/TrialLedger/layer2/entail.py`). It has:

- an **id**;
- a **sign**: required, forbidden, permitted or open;
- a **body**, which is a relation;
- an **applicability condition**;
- a **scope**: a unit (function, method, class, module or export) plus an optional anchoring event;
- a **status**: proposed, interpolated or known;
- a **provenance**: the source span and the authority.

What the obligation contributes to a query, in an entry context:

| Sign | Contributes |
|---|---|
| required | `scope ∧ applicability → body` |
| forbidden | `scope ∧ applicability → ¬body` |
| permitted | no constraint; it says so |
| open | no constraint; it says so |

Three rules.

1. A proposed obligation is never a premise.
2. A conclusion's status is the weakest of its premises. Nothing promotes interpolated to known. An obligation is
   interpolated when it is a working default adopted by the person, or by an operator answering in their place,
   with that authority recorded ("assume X unless I say otherwise"; the lead's decision).
   The system never creates one.
   A reader proposal is `proposed`. With checker `admitted` and reviewer `confirmed` it becomes `known`, with the
   brief span as authority. A teacher answer is `known`, with the person (or the operator in their place) as
   authority. These status rules are the lead's.
3. An obligation whose scope is false in the asked context reports `out_of_scope`. That is a code distinct from
   `undetermined`.

### History obligations

An obligation's body is a term; a history is a sequence of calls, which no term expresses. A history obligation
(`HistoryObligation`, beside `Obligation`) carries the lifted history, its lifted roles with their sorts
(universally quantified over), and each role's witness literal as grounding. It has the same sign, scope, status
and provenance rules. The solver works on obligations; history obligations go to the planner and the observer as
tests. This is the lead's decision.

## Entry contexts

The scopes are function, method, class, module and export.

A single-module build asks every query in its own unit's context. The multi-module build uses the same
obligations; interface obligations are scoped to the export. The invariants of the written code are the same at
every scale, scoped and relative (rulings: the scope of the first build).

## Histories

A history is an ordered list of public calls.

- **Events.** Each call is an event. A history links its events.
- **State named at an event.** A role can refer to the state as it stood at a named event.
- **Outcome channels.** Return, raise, later read. For the multi-module phase also emitted output: standard
  output and exit status.

## The solver

`decide(query, premises, context, domains, ceiling, relations)` returns one of:

| Code | Meaning |
|---|---|
| entailed | the confirmed premises force the query |
| refuted | the confirmed premises force its negation |
| undetermined | both are feasible, or nothing constrains the query; never a negative finding |
| inconsistent | the premises cannot all hold |
| out_of_scope | only obligations scoped to other entry contexts speak of the query |
| unsupported_query | the query is no proposition, or holds content that is unresolved |
| bounded | the bound was reached before a decision |

- It enumerates exactly and finitely over the query's connected component.
- `domains` maps each role to a `Domain(values, closed=False)`. A domain is open by default: it has one extra
  member, `UNLISTED`, standing for every value not listed. It differs from every named value (`x == 1` is false for
  it), but ordering, arithmetic and the like are undefined on it. So a listed domain is never an unnamed premise:
  `x >= 0` over the open domain `{0, 1, 2, 3}` with no premises is `undetermined`, and `required x > 2` leaves
  `x == 3` undetermined, since x could be 4.
  A closed domain is the caller's assertion that the values are exhaustive (a bool, a declared finite sort) and has no
  extra member. An empty closed domain is treated like a missing one: the premise is dropped and named, and a query
  over it is `unsupported_query`.
- An assignment where the query is undefined is feasible and known neither way, so the verdict is then at most
  `undetermined`.
- Every verdict carries the minimal deciding premises and the blockers.
- A contradiction anywhere makes the component inconsistent, and nothing is entailed from it.
- It uses the standard library only.
- The solver proposes; execution decides. A satisfying assignment is a candidate history, not a result.
- The bound is an instrument ceiling, not a task budget. It is exhaustive enumeration over the declared finite
  domains of the query's component. If that exceeds the machine's declared resource ceiling, a property of the
  run's environment, which `budget.py` reads and `record.py` records in the run record, the result is `bounded`, a named residual. The design has no
  fixed count.
- `bounded` is kept apart from `undetermined`. TrialLedger reports a reached bound as UNDETERMINED with a
  blocker. Raising the bound and asking the person are different remedies, so Communicating Determinism §3
  requires two codes. This is a deliberate departure.

## The reader

GSE is the intended final reader. It does not yet produce signed obligations. The lead's run on 2026-12-04,
through GSE's public API (`GSEEncoder`, `propositions`), returned a
Conditional for "If the key is missing, the method raises KeyError." but lost the prohibition in "Restoring a
backup must not change the remaining lifetime of a document.", with polarity None.

So the reading is done in three steps, as code is checked against a compiler before anyone works with it.

1. The local model (qwen3.5:4b) proposes.
2. A checker validates the proposal against the intent language and its source span, like a compiler.
3. The independent reviewer compares the proposal with the original wording. It is a fresh call of the local
   model that sees only the original span, the declarations and the proposal, never the reader's prompt or
   reasoning. Calls to the same model family can share a misreading, and the record notes that. This is the
   lead's design.

GSE keeps its own row in the source table. It establishes the structure it actually recovers, such as
conditionals, as a cross-check. When it produces signed obligations it takes the reader row without rewiring.

## Proposal forms

The model writes in one of two forms. Sign and scope come from structure, not from the expression. "Structure"
here means a constrained field of the proposal entry, not the Python expression.

A reader proposal entry is:

- a source span;
- a sign, chosen by the 4B from the four, as a constrained field (the lead's design);
- a scope, chosen by the 4B from the declared units and events, as a constrained field;
- a Python body, in form (a) or form (b).

The model writes only the body. The checker validates the fields. The independent reviewer confirms them against
the span.

**(a) A single obligation.** A restricted Python expression over the declared roles, parsed with `ast` into
terms.

```python
restored_expiry == restore_time + (original_expiry - capture_time)
```

**(b) An obligation over a sequence of calls.** A restricted straight-line Python history:

- public calls on the declared class;
- assignments of their results;
- `assert` comparisons;
- `raises` blocks.

Anything else is refused: loops, helper functions, undeclared calls.

```python
s.put("k", 1); n = s.size(); s.remove("k")
with raises(KeyError): s.get("k")
assert s.size() == n - 1
```

**A declaration.** This is a third input to the reader, not a third proposal form. An authored performance bound
or layout is read as a declaration, not as a relation. The
declaration form is fixed in the unit brief, for its exact syntax only. How a declaration is checked is in
[FORM.md](FORM.md).

Order of obligations is a valid thing for a spec to contain. It can speak to dependency of logic in ways that
other, more explicit requirements might not make as clear (rulings, 2026-12-04).

## Witness lifting

A proposed history is a witness, not the obligation. The checker lifts it into its relation.

- Literals become roles where the declared types allow.
- Each assertion binds to the event it refers to, not to its line position.
- Order as a requirement (an event reference, such as commit before read) is varied by the effects and order
  operators. Order as the shape of an example is grounding only and generates no rival.
- A history that cannot be lifted, because a literal has no declared role, gets its own code, `unlifted`. The
  checker never guesses.

## Checker codes

| Code | Meaning |
|---|---|
| admitted | the proposal is in the intent language and lifts |
| syntax | the proposal does not parse |
| undeclared_call | a call not on the declared class or roles |
| unsupported_form | a form outside the two proposal forms |
| unlifted | a history with a literal that has no declared role |
| type_mismatch | terms that do not fit their declared sorts |

`admitted` says the proposal is admissible and lifts. It says nothing about meaning. Meaning is the person's,
confirmed by the independent reviewer against the brief.
