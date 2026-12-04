# Semantic operators

A semantic operator is a mutation operator over meaning. A mutation-testing engine has a registry of operators.
Each one rewrites a program at a site and produces a mutant. A semantic operator rewrites a concept of the
contract at a site and produces a rival meaning: a reading of the request that differs from the intended one at
that point (prompt 188, in [rulings.md](rulings.md)).

Rulings: 2026-11-28 (prompt 188), 2026-12-02 (prompt 282), 2026-12-01 (prompt 272), and the 2026-12-04 entries on
the operator tables and on the six additions to the operator universe. Nothing here is marked as implemented.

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

## One operator per semantic degree of freedom

A semantic degree of freedom is a choice the request leaves open that changes observable behavior. The registry
holds one operator per such freedom. It is fixed and versioned. An operator does not know which problem it is
looking at; it knows a pattern.

## The families

Eight families and a backstop. The families group the freedoms. They are not a classifier of problems.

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
