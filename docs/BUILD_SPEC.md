# The build specification

How Uroboros is built from the other documents. Nothing here is marked as implemented.

Rulings: the 2026-12-04 entries on the build workflow (the haiku workflow), on the existing code ("re-derive"
and "Correct"), on the scope of the first build, and on taste, on the five gaps, and on the examples; prompts 164, 234, 235, 244, 246, 272 and 283.

"The code should be organized and clean, SICP-style, flat modules. Professional, you know? Each single element
is built coherently and atomically." (rulings, 2026-12-04)

The design is in [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md),
[SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md) and [FORM.md](FORM.md). This document says what is built, in what
order, by whom, and how it is accepted.

## Rules of the build

- Work on `main`, inside this repository.
- One unit is one commit. A unit is one module with its tests, staged alone.
- Modules are flat and in `uroboros/`. One concern each. Built atomically.
- A unit that decides something is a pure decision with its own code table and tests.
- Each unit's interface is fixed in its unit brief, written by the lead from this document.
- One writer at a time.
- A worker never judges its own unit. Tests, the guards and the reviewer do. The reviewer is given Rohan's words
  and the diff.
- Commits carry no AI attribution.

## First unit

Delete the old `uroboros/` code and its tests. Rohan: "Correct". Git history keeps them. The gate then covers
only the new code as it lands.

Keep `scripts/ci_local.sh`. Adjust it in the same unit to the new package, with the entry point `uroboros`.

## The code table

`codes.py` is the one code table. Each row is keyed by (source, code), and gives the source that emits the
code, its remedy and its consumer. It has the shape of Detective's `exits.EXIT_TABLE`. Its codes are the codes in
the source table of [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), by source:

| Source | Codes |
|---|---|
| Brief | stated, open, conflict |
| Reader | proposed, abstained |
| Proposal checker | admitted, syntax, undeclared_call, unsupported_form, unlifted, type_mismatch |
| GSE reader | structured, unread, partial |
| Independent reviewer | confirmed, dissent, abstained |
| Solver | entailed, refuted, undetermined, inconsistent, out_of_scope, bounded, unsupported_query |
| Operator generator | generated, inapplicable, unsupported, bounded |
| Separator planner | separating, agreeing, no_probe, bounded |
| Rival state | refuted_by_authority, open_question, observed, unreached, no_separator, out_of_scope, bounded |
| Resolvers | settled_by_structure, settled_by_teacher, pending_teacher, corpus_unmeasured |
| Form planner | independent, entangled, seam, no_structure |
| Writer | replied, reply_incomplete, unavailable |
| Compiler | admitted, syntax, scope, declaration, excluded_realization |
| Runtime observer | passed, contradicted, unreached, prerequisite_failed, unavailable |
| Detective/Wesker | Detective's own codes, carried unchanged |
| Each taste bank | +1, 0, −1, unmeasured |
| Form controller | constructive, destructive, ambiguous, silent |
| Authored form | as for any obligation |
| Transition comparator | gained, preserved, lost, still_open |
| Run record | repeated_request |
| Controller | ask, construct, repair, repair_prerequisite, reconstruct, isolate, remeasure, form_move, deliver, hand_back |
| Admission | admitted, withheld |

The same code name can appear under two sources (`admitted`, `bounded`, `unreached`, `out_of_scope`). The key is
the pair.

The remedy and the consumer of each code are fixed in the unit brief for `codes.py`. A code a unit needs that
is not in this table is not added by the unit. The unit stops and escalates (see Tiers).

The writer's reply allowance is in proportion to the size of the open slots, with a generous floor. The remedy
for `reply_incomplete` is narrowing the slot (see Budgets).

## Modules

Nine layers, L0 to L8. A module's tier is in the last column (see Tiers). Where the interface of a module is not given
here, it is fixed in its unit brief.

### L0 vocabulary

| Module | Concern | Tier |
|---|---|---|
| `codes.py` | the one code table | Haiku |

### L1 intent language

See [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md).

| Module | Concern | Tier |
|---|---|---|
| `values.py` | typed values, exact-typed equality, sorts | Haiku |
| `terms.py` | terms and typed roles | Haiku |
| `relations.py` | relations, guards, named relations, instantiation with capture avoidance | Haiku |
| `obligations.py` | scoped obligations: id, sign, body, applicability, scope, status, provenance | Haiku |
| `scope.py` | entry contexts and the scope formula | Haiku |
| `histories.py` | ordered calls, events, state at an event, outcome channels | Haiku |
| `evaluate.py` | evaluation of terms and relations | Haiku |
| `solver.py` | `decide(query, premises, bound)` | Haiku |

### L2 reading

| Module | Concern | Tier |
|---|---|---|
| `brief.py` | intake of the brief, and its spans | Haiku |
| `proposal_expr.py` | a proposal in form (a): an expression parsed with `ast` into terms | Haiku |
| `proposal_history.py` | a proposal in form (b): a restricted straight-line history | Haiku |
| `lifting.py` | witness lifting | Sonnet |
| `reader.py` | the 4B proposal call | Haiku |
| `review.py` | the independent reviewer call | Haiku |
| `gse_reader.py` | GSE as a source: the structure it recovers | Haiku |

### L3 operators

See [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md).

| Module | Concern | Tier |
|---|---|---|
| `operators.py` | the interface, the registry, the footprint | Haiku |
| `op_binding.py` | binding and reference | Haiku |
| `op_domain.py` | domain, guard and polarity | Haiku |
| `op_outcome.py` | outcome and type | Haiku |
| `op_identity.py` | identity and multiplicity | Haiku |
| `op_effects.py` | effects, order and preservation | Haiku |
| `op_selection.py` | selection and ties | Haiku |
| `op_computation.py` | computation | Haiku |
| `op_composition.py` | composition and interface | Haiku |
| `rivals.py` | the rivals the registry generates at the sites of a contract | Haiku |

### L4 separation

| Module | Concern | Tier |
|---|---|---|
| `separators.py` | the planner: σ exactly by minimum cover within a bound, else a bound | Sonnet |
| `op_point.py` | `point_outcome`, over the histories the planner has grounded | Haiku |
| `rival_state.py` | the typed state of each rival | Haiku |
| `resolvers.py` | the resolvers in order, and κ | Haiku |
| `questions.py` | a question in the person's terms | Haiku |

### L5 form

See [FORM.md](FORM.md).

| Module | Concern | Tier |
|---|---|---|
| `form_plan.py` | the form planner | Sonnet |
| `banks.py` | Detective's banks, plus naming and budget | Haiku |
| `form_controller.py` | the interference verdicts | Haiku |
| `form_moves.py` | the candidate moves | Haiku |

### L6 construction and observation

| Module | Concern | Tier |
|---|---|---|
| `python_compiler.py` | the writer reply's AST checks: slot, scope, declarations, excluded realizations | Haiku |
| `observer.py` | sandbox execution over histories | Haiku |
| `detective_adapter.py` | Detective and Wesker as a source | Haiku |
| `transition.py` | the transition comparator | Haiku |
| `admission.py` | admission | Haiku |

### L7 controller

| Module | Concern | Tier |
|---|---|---|
| `state.py` | assembly of all the source outputs | Haiku |
| `next_move.py` | `next_move(state)`, a pure function returning one move | Sonnet |
| `render_enforcement.py` | the move rendered as compiler enforcement | Sonnet |
| `render_request.py` | the same move rendered as the writer request | Sonnet |
| `writer.py` | the Ollama client, model qwen3.5:4b | Haiku |
| `record.py` | the run record, the return path; detects a repeated request with nothing changed (prompt 235), and keeps the attribution of every teacher answer | Haiku |
| `report.py` | the report: H₀, L, L_ind, H*, I_ext; L_ind is `unmeasured` until the corpus resolver exists | Haiku |
| `cli.py` | `build` | Haiku |

`render_enforcement.py` and `render_request.py` are the two renderings of one move: one derivation, N renderers
(Communicating Determinism §9 item 8). They may differ in wording, never in content. There is no split between
what the compiler enforces and what the writer is told (prompt 284).

### L8 composition

After the single-module core works. The same obligations, scoped to the export and the unit.

- the corpus resolver: call-site evidence from other units of the same build;
- the wiring of `op_composition.py`;
- the emitted-output channel in `observer.py`;
- a `project.py` assembly.

## Order

L0 → L1 → L2 and L3 → L4 → L5 → L6 → L7 → L8. L2 and L3 do not depend on each other. `op_point.py` is in L4 because it needs the planner's grounded histories; the rest of L3 does not.

Scope of the first build: functions, modules, and supplied classes (behaviour across calls). Multi-module work is
specified here and built after, as the composition family on the working core (rulings, scope of the first
build).

## Tiers

The haiku workflow (rulings, 2026-12-04).

- Haiku builds each unit whose row and interface the lead has fixed.
- The Sonnet coder builds the units that need judgment within a fixed design: `lifting.py`, `separators.py`,
  `form_plan.py`, `next_move.py`, `render_enforcement.py`, `render_request.py`.
- Anything a unit's row does not cover stops and escalates to the lead. That includes a new code, and a source
  claiming something outside its column of the source table. The lead checks it against Rohan's words and
  records a ruling if one is needed.
- Judgement is a small part of the system. It is in what each source can say and how it is wired.

## Guards

- Detective's `consumption` and `distinction` guards run over the package.
- The Communicating Determinism §9 invariants, listed in [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), are the
  reviewer's checklist.

## Budgets

"Do we really have to push it to 2048 and 4096 tokens? I think we have WAY more headroom than that. The link to
complexity should keep everything genuinely well-calibrated to complexity" (prompt 164)

- σ sets which histories are checked.
- The writer's reply allowance is set from the size of the open slots, with a generous floor.
- A reply that ends incomplete gets its own code and a remedy: narrow the slot. The allowance is never doubled
  without bound (prompt 234).
- Design, inquiry, model and form budgets are recorded separately.
- The values of the budgets are fixed in the unit brief.

## Acceptance

Prompt 246: "Show that changing the contract changes what it derives, tests, and repairs on an unseen
variation."

For each operator family, a synthetic contract with one clause changed shows that the derived rivals, the chosen
separator and the actual writer request change, on a variation the system has not seen.

Separate checks for:

- a stated site producing a test;
- an open site producing a question;
- a worked example settling only its own history;
- an unlifted history;
- `out_of_scope`;
- a lost protected obligation rejecting a candidate whose raw count rose;
- a repeated request detected;
- the consequence of each form verdict;
- a teacher answer carrying its attribution into the run record;
- a surviving mutant with a witness input resolved as a test, a question or out.

There is no fixed grading set (prompts 272, 283). The existing stress corpus is run afterwards as a sanity check
only. Rohan (prompt 244): "It's not an engineering "build target", it's a sanity check ... ALL the checks in our
"stress-test" set should clear at basically ~100% completion without needing to test and build fixes for them
specifically."
