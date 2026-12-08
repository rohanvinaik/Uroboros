# Semantic operators

A semantic operator is a mutation operator over meaning. A mutation-testing engine has a registry of operators.
Each one rewrites a program at a site and produces a mutant. A semantic operator rewrites a concept of the
contract at a site and produces a rival meaning: a reading of the request that differs from the intended one at
that point (prompt 188, in [rulings.md](rulings.md)).

What such an operator is, is its footprint (Knowability, Proposition 2.4; What an operator is, below). The
thesis's object is not a list of text rewrites. It is which outcomes, at which inputs, the contract leaves
undecided. The two-sign partition computes that object ([SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), The two-sign
partition); the operators are how it is probed and asked about.

Rulings: 2026-11-28 (prompt 188), 2026-12-02 (prompt 282), 2026-12-01 (prompt 272), the 2026-12-04 entries on
the operator tables and on the six additions to the operator universe, the 2026-12-05 entry on the two-sign layer (the repair family), the 2026-12-08 entry on state and effects (Realization over state, below), and the 2026-12-07 entries on the
realization scaffold, where Rohan, on the concern that "Semantic operators" does not describe the thesis accurately
("this was the source of a lot of the drift"), agreed to the lead's re-reading of this document (an operator is its footprint; the
object is which outcomes at which inputs the contract leaves undecided; the families are at most a generator): "Yes, I believe so". The
section What an operator is, below, states that re-reading in the document's own terms; Rohan has not yet read that section's text. What is built is marked in BUILD_SPEC.md's module tables.

The operators are not mathematical or coding operators. They act on semantic concepts. Sites, roles and
histories are those of [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md).

## Membership

An operator is in the universe whenever it applies at a site. Nothing else is asked of it (prompt 282).

A mutation-testing engine does not require an operator to earn its place before it is allowed to mutate. If a
site can be mutated, mutating it is valid. The same holds here. Whether a rival is the intended meaning is never
the operator's question. It is settled elsewhere, by the sources in [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md).

An operator is applied wherever it applies. Whether a rival equals the target everywhere on the declared domain
is decided by the separator planner, which reports it `agreeing`. The operator generator never drops a rival. The planner may classify a rival
`equivalent`. It then leaves H* and is recorded, not deleted (Rohan: "equivalent → out").

That an operator is its footprint (What an operator is, below) is a statement of what an operator is, not a condition of
belonging. An operator whose footprint is empty at a site, or is a union of other operators' footprints there, is still in the
universe: that is redundancy, not invalidity (The addition criterion).

## What an operator is: its footprint

Detective's Knowability paper (`/Users/rohanvinaik/tools/Detective/docs/theory/operator_completeness/KNOWABILITY.md`) gives the
frame. A program is a function f from inputs D to results R. An operator p is a map on results, and its **footprint** is
Mov(p), the set of results it changes (Definition 2.2). Writing I for the results the program can reach and O for those a
suite observes, Proposition 2.4 says an operator is its footprint: p∘f is equivalent iff Mov(p) ∩ I = ∅, and a suite kills
it iff Mov(p) ∩ O ≠ ∅. Whether a rival survives depends on nothing but its footprint, and two operators with one footprint
are interchangeable. What a regime of operators can establish is a property of the family of its footprints (Theorem 3.2:
sufficient for a target class iff every target footprint is a union of regime footprints contained in it).

Transposed to meaning, and read with the two-sign partition:

| Knowability | Uroboros |
|---|---|
| the footprint Mov(p) | the probes at which a rival and the target differ: the separations of the separator planner (`separators.Separation.probes`), at one site |
| equivalent: Mov(p) ∩ I = ∅ | the rival agrees with the target everywhere on the declared domain: `agreeing`, rival state `equivalent`, out |
| killed: Mov(p) ∩ O ≠ ∅ | a separating history the confirmed premises settle: a test at a settled site |
| a surviving non-equivalent mutant | a rival no premise refutes: an open site, a question to the person (the intent residual, Knowability §10) |
| the value guard γ_r, footprint {r} (Corollary 4.1) | `point_outcome`: one outcome on one grounded history on one channel |
| σ(f), the number of reachable outputs (Theorem 8.1) | σ, the minimum cover of the separating histories |
| the ceiling: a full score means O = I (Theorem 4.5) | a settled unit: every outcome the premises leave allowed is pinned or fenced by a test, or is free (DOF⁰) |

So the object the thesis cares about is the set of outcomes the contract leaves undecided at each input, and it is the
partition's: at an input the allowed outcomes are one (DOF⁺), a proper subset (DOF⁻), several with a rival differing
(open), several with none differing (DOF⁰), or none (collision). An operator's footprint says where that object can be
probed; it does not define a different object. The text rewrites of the families below are one **generator** of the
plausible rivals: the freedoms a reader of English would hold open. A generator is sufficient for a target footprint only if
that footprint is a union of the footprints it generates; the structured families do the bulk, and `point_outcome` makes the
universe sufficient on its declared channels (Corollary 4.1: a value guard for every reachable result). Nothing in the
families is the definition of an operator, and an operator that is not a text rewrite (a value guard, a repair of a collision)
is as much an operator as one that is.

The footprint is also what a derived function's holes are held to ([SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), The realization
scaffold): a hole may exist only where every outcome it moves is pinned and covered by a test, or is free. One object, read
three ways: a rival's footprint (what to ask), a test's cover (what to pin), a hole's footprint (what the writer may fill).

## What an operator has

Each operator has four parts.

- **Site pattern.** The shape of contract site it can act on, written in the intent language.
- **Applicability.** The pattern plus the types. This alone decides whether the operator generates a rival at a
  site.
- **Transformation.** One change, with everything else held fixed. The result is one rival meaning.
- **Footprint.** The outcomes the transformation can move.

The footprint is what lets the separator planner find histories where the intended meaning and a rival differ.
An operator that cannot move any outcome at a site has an empty footprint there, and generates a rival that no
history can separate.

The operator generator reports one code per attempt at a site: `generated`, `inapplicable`, `unsupported` or
`bounded`. The remedy and consumer of each are in the code table described in
[BUILD_SPEC.md](BUILD_SPEC.md).

## The degrees of freedom, and the registry that generates rivals for them

A semantic degree of freedom is a choice the request leaves open that changes observable behavior. It is the partition's region: the
inputs (and, for a class, the states) at which the confirmed premises leave several outcomes allowed, and which rival differs there
([SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), The two-sign partition). The registry is not a list of those freedoms. It is a fixed,
versioned set of operators, each with a pattern, that **generates rivals** for the freedoms the contract leaves open; a rival is a
reading that differs at a site, and its footprint is the region it moves. An operator does not know which problem it is looking at; it
knows a pattern. Redundancy among operators is not invalidity (Membership, above).

## The families

Nine families and a backstop; the ninth, repair, acts on a collision and not on a site. The families group the freedoms, and their tables are the generator of rivals (What an operator is, above): each row writes down one rewrite and the footprint it is expected to have. They are not a classifier of problems, and they are not the definition of an operator.

### 1. Binding and reference

| Operator | Site pattern | Applicability | Transformation | Footprint |
|---|---|---|---|---|
| `swap_operands` | a relation with two operands | the operands have the same sort | the order of the two operands (a − b → b − a) | results where the operands differ |
| `substitute_role` | a reference to a role | another in-scope role has the same sort | the reference to one role becomes a reference to the other | inputs where the two roles differ |
| `rebind_event` | a state reference bound to an event | the history has another event the state can bind to | the event the state reference binds to, between named events in the history (capture → restore) | histories where that state differs between the two events |

### 2. Domain, guard and polarity

| Operator | Site pattern | Applicability | Transformation | Footprint |
|---|---|---|---|---|
| `shift_boundary` | a comparison, or an integer endpoint | an ordered sort | `<` ↔ `<=`, `>` ↔ `>=`; an integer endpoint ± 1 | the boundary point |
| `negate_guard` | an applicability condition | always | applicability c → ¬c | which branch each input takes |
| `drop_guard` | an applicability condition | always | applicability → always | inputs outside the guard |
| `change_sign` | an obligation | always | required ↔ forbidden ↔ permitted | inputs where the body holds or fails |

### 3. Outcome and type

| Operator | Site pattern | Applicability | Transformation | Footprint |
|---|---|---|---|---|
| `return_or_raise` | a guarded outcome | the guard is on the same inputs for both outcomes | return a value ↔ raise, on the same guard | the guarded inputs' outcome channel |
| `exception_class` | a raise of a declared or standard exception | another declared or standard exception exists | one exception class → another | raised class name |
| `exact_type` | a value of a sort with a near sort | the sort is int, bool, float, list, tuple, None or a container that can be empty | int ↔ bool ↔ float, list ↔ tuple, None ↔ empty container | typed identity (1 vs True) |
| `result_relation` | a result | the result's relation can take an allowed set | exact result ↔ any member of an allowed set | inputs with more than one allowed result |

### 4. Identity and multiplicity

| Operator | Site pattern | Applicability | Transformation | Footprint |
|---|---|---|---|---|
| `count_unit` | a count over a collection | the collection can hold duplicates | count occurrences ↔ count distinct values | inputs with duplicates |
| `identity_key` | an equality on values | the value has a declared key | equality on the whole value ↔ on a declared key | values equal on the key, different elsewhere |
| `vary_quantifier` | a quantifier over a domain | the domain is members, or members over time | all ↔ any; over current members ↔ over every member ever added | mixed domains; histories with removals |
| `alias_or_copy` | a returned container held in state | the container is mutable | a live view ↔ an independent copy (SICP §3.1.3) | a write through the handle then a later read |
| `output_order` | a returned sequence | the sequence can have more than one element | insertion order ↔ sorted ↔ order not significant | returns with more than one element |

### 5. Effects, order and preservation

| Operator | Site pattern | Applicability | Transformation | Footprint |
|---|---|---|---|---|
| `drop_effect` | an operation's state effect | the effect is on named state | the effect → none | any later read of that state |
| `effect_on_refusal` | a refused call | the call can be refused | a refused call preserves state ↔ applies part of its effect | a read after a refusal |
| `reorder_effect` | an effect and a later event | the later event exists in the history (such as a commit) | effect visible before ↔ after that event | reads between the two events |
| `effect_target` | an effect on a key or region | another key or region exists, or the function's own arguments | the named key or region ↔ another or all; the function's own arguments count as a region | reads of untouched regions, including arguments after the call |
| `return_phase` | the return of a state-changing call | the call changes state it also returns | the returned value read before ↔ after the operation's own effect | the return of a state-changing call |
| `repeat_policy` | a call that can repeat on an existing key | the key can already exist | replaces ↔ keeps ↔ refuses ↔ accumulates | histories where the call repeats |

### 6. Selection and ties

| Operator | Site pattern | Applicability | Transformation | Footprint |
|---|---|---|---|---|
| `objective` | a choice among feasible candidates | more than one candidate can be feasible | any feasible ↔ optimal | inputs with several feasible choices |
| `direction` | an optimal choice | the candidates are ordered | min ↔ max | inputs with distinct candidates |
| `tie_rule` | a choice among candidates tied on the primary order | the candidates have an insertion order or a secondary order | first-inserted ↔ last-inserted ↔ lexicographic | inputs tied on the primary order |
| `infeasible_outcome` | a choice that can have no feasible candidate | the choice can be infeasible | refuse ↔ return a sentinel (None, -1, empty) | infeasible inputs |

### 7. Computation

| Operator | Site pattern | Applicability | Transformation | Footprint |
|---|---|---|---|---|
| `rounding_mode` | a rounding | a numeric sort | floor ↔ round-half-up ↔ banker's ↔ truncation | values at the rounding points |
| `division_kind` | a division or modulo | a numeric sort | true ↔ floor division; the sign of modulo | non-exact quotients; negative operands |
| `index_base` | an index into a sequence | an ordered sequence | 0-based ↔ 1-based | every indexed result |
| `range_inclusive` | a range | an ordered sort | the range end included ↔ excluded | the end point |

### 8. Composition and interface

Specified now. Wired in the multi-module phase, on the working single-module core. The obligations are the same;
they are scoped to the export and the unit.

| Operator | Site pattern | Applicability | Transformation | Footprint |
|---|---|---|---|---|
| `move_owner` | an obligation scoped to a unit | another unit exists in the build | scoped to unit A ↔ unit B | the entry context each unit's checks run in |
| `interface_assumption` | a consumer's use of a producer's output | the property is one of sorted, unique, non-empty | the consumer assumes the property ↔ does not | producer outputs lacking the property |
| `effect_owner` | an effect between a caller and a callee | both units exist in the build | the caller performs the effect ↔ the callee does | which unit's state changes |

### 9. Repair

The lead's two-sign design, approved by Rohan on 2026-12-05 with the readings put to him ("Yes, approved, including your readings"): collision repair is this family. When the confirmed premises of a unit allow no outcome at an input (a collision, the `collision` class of [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), The two-sign partition), and a premise in the deciding group is `result == e`, the region R = not other[result := e] is built by substitution, where `other` is what the rest of the deciding group claims. `op_repair` generates, per yielding premise, two rivals (Rohan, 2026-12-05: "Agreed, both as rivals to test against the encoded spec"): the full yield, "this premise yields on R", and for the pinning premise the minimal yield, "on R the result is the value the other premises allow nearest to `e`"; and one more, "R never occurs", a precondition. They are separated by one question at a witness in R. The answer is a known obligation with its authority; otherwise the run hands back.

This family differs from families 1 to 8 in three ways, each the lead's decision (2026-12-05).

- **Its site is a collision, not a term.** Families 1 to 8 vary one obligation at one site. A collision is a set of premises, so the family has no `apply` of its own: like `point_outcome` it gives one `inapplicable` entry when asked about an obligation alone, and its rivals come from `op_repair.repair_rivals`, which is given the partition's collision regions. It is not registered in `rivals.registry`.
- **Its rivals are not planned by the separator planner.** The target set of a collision allows no outcome at the witness, and the planner reads an inconsistent set as holding every claim vacuously (BUILD_SPEC, L4), so the planner would call each repair rival `agreeing` or `no_probe`. Each repair rival instead carries its own prediction at the witness, taken from the same solver and the same domain the planner uses (`separators.predict`).
- **It generates what a person must choose, never what a test can settle.** Theory: the deciding premises are named and the choice of repair is left to the person (TrialLedger, `docs/THEORY_OF_THE_CASE.md`, Reasoning and epistemic standing).

| Operator | Site pattern | Applicability | Transformation | Footprint |
|---|---|---|---|---|
| `yield_on_region` | a premise in the deciding group of a collision | the group holds a required premise `result == e` in which `e` reads inputs only, so that R reads inputs only | the premise's applicability := its applicability and not R: the premise does not apply on R | return, on the inputs of R |
| `yield_nearest` | the pinning premise of a collision | the group is the pinning premise and one other, a required bound `result >= c`, `<= c`, `> c` or `< c` with no applicability and `c` reading inputs only; a strict bound only on an int; so the nearest value is unique and expressible | the pinning premise's body := `result == max(e, c)` for a lower bound, `min(e, c)` for an upper one, with `c + 1` or `c - 1` for a strict bound: on R the result is the value the other premise allows nearest to `e` (the projection of `e` onto its allowed set) | return, on the inputs of R |
| `exclude_region` | the collision itself | as above | the precondition "not R" is added: R never occurs, so the function is never called there | return: whether the function is called at the inputs of R |

An operator of this family mentions no problem, domain or example. It knows one pattern, a premise that pins the result to an expression of the inputs, and one operation, substitution of that expression for the result in the other premises' claims.

### The backstop

| Operator | Site pattern | Applicability | Transformation | Footprint |
|---|---|---|---|---|
| `point_outcome` | one grounded history on one channel | the planner has grounded the history | exactly one outcome on that history on that channel | that point; bounded to the histories the planner has grounded |

`point_outcome` is the semantic analogue of Knowability's value guards. It makes the universe sufficient on its
declared channels. The structured families do the efficient bulk work; `point_outcome` covers the tail. It is not
a recognizer.

`point_outcome` needs the histories the separator planner has grounded, so its module is built after the planner
([BUILD_SPEC.md](BUILD_SPEC.md)).

How each site pattern is matched against the intent language, and the exact applicability test of each operator,
is fixed in the unit brief for the operator's module.

## Sufficiency

Completeness of the operator universe is relative to the declared observation channels, as σ is relative to μ
(Specification Complexity §2.3). Knowability's criterion gives the test: a regime is sufficient iff every target
footprint is a union of the regime's footprints. `point_outcome` is the backstop that makes the universe
sufficient on its channels.

## What is not an operator

A stated performance or complexity requirement changes no outcome on any channel. It is not an operator. It is
an authored form obligation, checked by the budget bank. See [FORM.md](FORM.md).

## The addition criterion

From Knowability II, §8 (`/Users/rohanvinaik/tools/Detective/docs/theory/knowability_ii/KNOWABILITY_II.md`): a
candidate operator is worth adding "iff its local footprint (Def 2.1) is not a union of existing footprints at
that site (Thm 3.1), or it probes a codomain the positive side cannot reach (state, raise, stream)". This rule
governs adding to the registry. It is not a test an existing operator must pass to stay. An operator whose
footprint is a union of existing ones generates no rival the others do not. That is redundancy, not invalidity.
Validity is applicability alone (prompt 282).

## No problem-specific mechanisms

An operator mentions no problem, domain or example. If an operator exists for one example, it does not belong in
the registry. The test of generality is the one in [THESIS.md](THESIS.md): change the contract, and what the
operators generate, what is tested and what is repaired changes, with no code that knows the problem.

## The one worked example

The document store (prompt 188) is one operator, `rebind_event`, at one site. A restored document keeps its
remaining lifetime. The state reference "remaining lifetime" binds to an event: the capture, or the restore.

- Documents are written at time 0 with a lifetime of 10.
- Captures at 2 and 7 give remaining lifetimes of 8 and 3.
- A restore at 20 gives expiries of 28 and 23.
- A read at 25 sees the first document and misses the second.
- Keeping the original expiry of 10 misses both.
- Restarting the full lifetime gives 30 for both and sees both.

That pair of histories separates all three readings.

Change the clause to "restore grants a full fresh lifetime". The target changes at the same site. The separator,
the writer request and any repair change, with no code that knows what a document store is.

`return_phase` is a separate operator because it varies the call's own boundary (the value read before or after the
operation's own effect), not a stored capture. `rebind_event` varies only between named events in the history.

## Realization

Rulings: 2026-12-04, the split on how operators act on the two kinds of obligation. The table below is the lead's
realization of the families above under that split. It is decided; the operator modules (L3) build it as written.

The split, in two sentences. Expression obligations: every operator acts as the tables say, with predictions from
the solver. History obligations: operators act only on what the history states (the expected outcomes, the sign,
the exception class and the assert terms), and effects described only by example stay open and go to the person
as questions; nothing infers what a method does.

Superseded for stated effects (2026-12-08): an effect a sentence states is an ordinary obligation over the class's abstract value, and the
effects family acts on it as on any obligation (Realization over state, below). What stays as the split ruling put it is the unstated:
an effect no sentence states is not inferred from an example; at the floor it is open, and above the floor it is the declared frame
default ([INTENT_LANGUAGE.md](INTENT_LANGUAGE.md), State and effects).

Vocabulary. "Terms" means an Obligation's body and applicability, and a HistoryObligation's assert and return
terms. "Histories" means HistoryObligation only. A rival never changes anything except its one site. An operator
produces one rival per variant.

| Module | Operator | Site and applicability | Transformation | Footprint |
|---|---|---|---|---|
| op_binding | `swap_operands` | terms: `sub`, `truediv`, `floordiv`, `mod`, `lt`, `le`, `gt`, `ge` whose two arguments have the same static sort (not none) | swap the two arguments | return |
| op_binding | `substitute_role` | terms: each role occurrence `r`, for each other role `r'` in the role table with the same sort | replace that occurrence by `r'` | return |
| op_binding | `rebind_event` | histories: an assert or return term's role bound as the result of call `ei` (method `m`, receiver `s`) where another call `ej` (ej ≠ ei) of `m` on `s` has a result role | replace with `ej`'s result role | later_read |
| op_domain | `shift_boundary` | terms: an ordering comparison (`lt`, `le`, `gt`, `ge`) whose operands have an ordered sort; an int (not bool) literal operand of one (lead's reading: an equality's literal is not an endpoint) | `lt` ↔ `le`, `gt` ↔ `ge`; the literal ± 1 (two variants) | return |
| op_domain | `negate_guard` | an Obligation's applicability other than `Lit(True)`; terms: an `ifelse` condition | wrap in `not` | return |
| op_domain | `drop_guard` | an Obligation's applicability other than `Lit(True)` | applicability := `Lit(True)` | return |
| op_domain | `change_sign` | any obligation whose sign is required, forbidden or permitted | each of the other two of those three | return, raise |
| op_outcome | `return_or_raise` | histories: a raise expectation (→ remove it: the call returns); an assert reading the result role of a call (→ replace that assert by a raise expectation at that call, one variant per exception class named in the obligation's history); expressions: a body `eq` or `ne` of the result role and a raise literal, `result == raises(E)` or `result != raises(E)` in either order (→ the other of `eq` and `ne`) (2C unit 0d) | as stated | raise, return |
| op_outcome | `exception_class` | histories: a raise expectation of `X`; expressions: a body `eq` or `ne` of the result role and a raise literal of `X` (2C unit 0d) | `X` → each of `KeyError`, `ValueError`, `IndexError`, `TypeError` other than `X` (in a body, the raise literal takes that class) | raise |
| op_outcome | `exact_type` | terms: `Lit`, except a literal in a Boolean position (an Obligation's applicability, an operand of `and`/`or`/`not`, an `ifelse` condition, the root of an assert term) (lead's decision) | int `v` → `float(v)` (skipped when too large for a float), and `bool(v)` if `v` in (0, 1); bool → int; integral float → int; list ↔ tuple; `None` → `[]`; `[]` → `None` | return |
| op_outcome | `result_relation` | terms: `eq` whose one side is a literal `L`, when the obligation's terms name at least one other literal of `L`'s sort | `eq(t, L)` → `in(t, Lit(tuple of L and those literals))` | return |
| op_identity | `count_unit` | terms: `len(t)`; `len(distinct(t))` | `len(t)` → `len(distinct(t))`; `len(distinct(t))` → `len(t)` (the same homolog both ways: Rohan, 2026-12-05, "Yes, approved") | return |
| op_identity | `identity_key` | — | unsupported: "the language declares no keys yet" | return |
| op_identity | `vary_quantifier` | terms: a quantifier | `all` ↔ `any` (over every member ever added is unsupported: said so in the detail when a quantifier is present) | return |
| op_identity | `alias_or_copy` | — | unsupported: "histories carry no handle writes yet" | later_read |
| op_identity | `output_order` | terms: `sorted(t)` (→ `t`); `eq(a, b)` where `a` or `b` has static sort list (→ `eq(sorted(a), sorted(b))`) | as stated | return |
| op_effects | `drop_effect` | histories: a call `ei` with no result role (an effect call) that has at least one expectation after it | one variant per later expectation: that expectation negated (assert `t` → assert `not t`; a raise expectation removed) | later_read |
| op_effects | `effect_on_refusal` | histories: a call `ei` under a raise expectation, with an expectation after it | as `drop_effect`, for expectations after `ei` | later_read |
| op_effects | `reorder_effect` | histories: two consecutive effect calls `ei`, `ei+1` with no expectation between them | swap the two calls (events keep their names in the new order); expectations unchanged | later_read |
| op_effects | `repeat_policy` | histories: a call that repeats an earlier call of the same method with the same argument terms, with an expectation after it | as `drop_effect`, for expectations after the repeat | later_read |
| op_effects | `effect_target`, `return_phase` | — | unsupported: "needs a stated relation over regions / call boundaries; effects by example stay open (2026-12-04 split ruling)" | later_read / return |
| op_effects | all five, on an Obligation | — | inapplicable (effects act on histories) | — |
| op_selection | `direction` | terms: `min` ↔ `max` | swap | return |
| op_selection | `objective`, `tie_rule`, `infeasible_outcome` | — | unsupported: "needs a stated selection relation" | return |
| op_computation | `rounding_mode` | terms: `round` with one argument | `round` → `floor`, `trunc`, `round_half_up` (three variants) | return |
| op_computation | `division_kind` | terms: `truediv` ↔ `floordiv`; `mod` → `fmod` | as stated | return |
| op_computation | `index_base` | terms: `getitem(x, i)` where `x`'s static sort is list, tuple or str | `i` → `sub(i, 1)`, `i` → `add(i, 1)` | return |
| op_computation | `range_inclusive` | terms: `and(c1, c2)` where `c1` is `lt`/`le`(a, m) and `c2` is `lt`/`le`(m, b) with the same middle term `m` | toggle `c2`'s `lt` ↔ `le` | return |
| op_composition | `move_owner`, `interface_assumption`, `effect_owner` | — | unsupported: "multi-module phase (L8)" | — |

A variant that cannot be constructed (a ValueError from the obligation's own validation) is skipped. If no variant
at a site survives, the site's result is inapplicable and its detail says so.

### Realization of the repair family

The lead's realization (2026-12-05), built in Phase 2S ([BUILD_SPEC.md](BUILD_SPEC.md)). Vocabulary as above; "the group" is the deciding obligation ids of one collision, "the pinning premise" is the required premise `result == e` (or `e == result`) first in the order of the obligations, "R" and "X" are as in [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), The two-sign partition: X is the conjunction, in the group's order, of the claims (`separators.claim`) of the group's other premises with the result role replaced by `e`; R is `not X`.

| Module | Operator | Site and applicability | Transformation | Footprint |
|---|---|---|---|---|
| op_repair | `yield_on_region` | one rival for each premise of the group, when a pinning premise exists and X reads inputs only; site `region/<pinning premise id>` | the premise's applicability := `X`, or `and(applicability, X)` when it is not `Lit(True)`: the premise applies only where X holds, so it yields on R | return |
| op_repair | `yield_nearest` | the pinning premise, on the condition of the table above (one other premise, a required bound with no applicability whose limit reads inputs only; a strict bound only on an int) | the pinning premise's body := `eq(result, max(e, c))`, `eq(result, min(e, c))`, with `add(c, 1)` or `sub(c, 1)` for a strict bound; applicability unchanged | return |
| op_repair | `exclude_region` | one rival for the collision, on the same condition | a new required obligation whose body is X, applicability `Lit(True)` and scope that of the pinning premise: the function is never called where R holds | return |
| op_repair | both | no pinning premise, or X reading a role other than an input | not generated; the collision stays a conflict, handed back as before | none |

The rival's id is `f"{operator}:{obligation_id}:{site}:{n}"` as for the other families, `n` running through the rivals in the order emitted (each member's full yield, the pinning premise's minimal yield straight after its full yield, then the exclusion); its varied obligation's id is `f"{obligation_id}~{n}"`, and the `exclude_region` obligation's id is `f"{pinning premise id}~{n}"` with the next n. Neither is passed to `separators.plan`.

### Realization over state

The lead's realization (2026-12-08), built in Phase 2M ([BUILD_SPEC.md](BUILD_SPEC.md), unit 13). Vocabulary as above; an **effect obligation** is a
required `Obligation` scoped to a method whose body is `eq(after.r, T)` for a role `r` of the class's abstract value; `before.r` and `after.r`
are `AtEvent(r, "before")` and `AtEvent(r, "after")`. This realization supersedes, for an obligation that reads a state role, the
Realization rows "`effect_target`, `return_phase`: unsupported" and "all five, on an Obligation: inapplicable"; those rows stay as they are for
every other obligation, and `reorder_effect` stays a rewrite of histories only. The operators act on a frame default as on any obligation
(`change_sign`, `drop_guard`), except where a row below says otherwise.

| Module | Operator | Site and applicability | Transformation | Footprint |
|---|---|---|---|---|
| op_effects | `drop_effect` | an effect obligation whose `T` is not `before.r` (an effect that is the identity, and a constructor's, have no variant) | body := `eq(after.r, before.r)`: the effect → none | later_read |
| op_effects | `effect_on_refusal` | an effect obligation with applicability `A`, when another required obligation of the method has body `eq(result, raises(E))` under applicability `C` and `A` is not already `not(C)` | one variant per such `C`: applicability := `not(C)` when `A` is `Lit(True)`, else `and(A, not(C))`: a refused call preserves state. "Applies part of its effect" is unsupported: it needs a stated split of the effect | later_read |
| op_effects | `effect_target` | an effect obligation whose `T` is rooted at `put`, `delete`, `adjoin` or `append`: (a) the method has another parameter of the sort of the key or item argument; (b) the class has another role of the same abstract sort and element sorts | (a) the key or item argument := each such parameter, one variant each; (b) the obligation retargeted to the other role (`after.r'`, `before.r'`), one variant each. The function's own arguments as a region are unsupported: "histories carry no handle writes yet" | later_read |
| op_effects | `repeat_policy` | an effect obligation whose `T` is rooted at `put` or `append` | `keep`: `T` := `ifelse(in(k, before.r), before.r, T)` (`in(item, ...)` for `append`); `accumulate`, for `put` with a numeric value sort: the value argument := `ifelse(in(k, before.r), add(getitem(before.r, k), v), v)`. `refuse` is unsupported: "needs a raise alongside the effect: a second obligation". `adjoin` is idempotent already: inapplicable | later_read |
| op_effects | `return_phase` | a required obligation whose body reads `before.r` and the result role, where the method has an effect obligation on `r` whose `T` is not `before.r` | every `before.r` in the body := `after.r` (the returned value read after the operation's own effect); the reverse for a body that reads `after.r` and the result | return |

A variant that cannot be constructed is skipped; a site with no variant is inapplicable and its detail says so, as above. An effect no
observer method reads has rivals no history separates: the planner's own `no_separator` ("find another probe, or hand back"), reported as
unobserved.
