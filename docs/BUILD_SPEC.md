# The build specification

How Uroboros is built from the other documents. Nothing here is marked as implemented.

Rulings: the 2026-12-04 entries on the build workflow (the haiku workflow), on the existing code ("re-derive"
and "Correct"), on the scope of the first build, and on taste; prompts 154, 234, 235, 246, 272 and 283.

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

`codes.py` is the one code table. Each row is a code, the source that emits it, its remedy and its consumer. It
has the shape of Detective's `exits.EXIT_TABLE`. Its codes are the codes in the source table of
[SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), by source:

| Source | Codes |
|---|---|
| Brief | stated, open, conflict |
| Reader | proposed, abstained |
| Proposal checker | admitted, syntax, undeclared_call, unsupported_form, unlifted, type_mismatch |
| GSE reader | structured, unread, partial |
| Independent reviewer | confirmed, dissent, abstained |
| Solver | entailed, refuted, undetermined, inconsistent, out_of_scope, bounded |
| Operator generator | generated, inapplicable, unsupported, bounded, agreeing |
| Separator planner | separating, agreeing, no_probe, bounded |
| Form planner | independent, entangled, seam, no_structure |
| Compiler | admitted, syntax, scope, declaration, excluded_realization |
| Runtime observer | passed, contradicted, unreached, prerequisite_failed, unavailable |
| Detective/Wesker | Detective's own codes, carried unchanged |
| Each taste bank | +1, 0, −1, unmeasured |
| Form controller | constructive, destructive, ambiguous, silent |
| Authored form | as for any obligation |
| Transition comparator | gained, preserved, lost, still_open |
| Admission | admitted, withheld |

The remedy and the consumer of each code are fixed in the unit brief for `codes.py`. A code a unit needs that
is not in this table is not added by the unit. The unit stops and escalates (see Tiers).

Two codes the design calls for are not in the table: the code for a writer reply that ends incomplete, and the
code for a repeated request with nothing changed. Their source and names are fixed in the unit brief after the
lead checks them against Rohan's words.

## Modules

Eight layers. A module's tier is in the last column (see Tiers). Where the interface of a module is not given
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
| `op_point.py` | `point_outcome` | Haiku |
| `rivals.py` | the rivals the registry generates at the sites of a contract | Haiku |

### L4 separation

| Module | Concern | Tier |
|---|---|---|
| `separators.py` | the planner: σ exactly by minimum cover within a bound, else a bound | Sonnet |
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
| `record.py` | the run record, the return path; detects a repeated request with nothing changed (prompt 235) | Haiku |
| `report.py` | the report: H₀, L, L_ind, H*, I_ext | Haiku |
| `cli.py` | `build` | Haiku |

`render_enforcement.py` and `render_request.py` are the two renderings of one move. There is no split between
what the compiler enforces and what the writer is told (prompt 284).

### L8 composition

After the single-module core works. The same obligations, scoped to the export and the unit.

- the wiring of `op_composition.py`;
- the emitted-output channel in `observer.py`;
- a `project.py` assembly.

## Order

L0 → L1 → L2 and L3 → L4 → L5 → L6 → L7 → L8. L2 and L3 do not depend on each other.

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

"When you set these budgets, set them like they were limits on YOU." (prompt 154)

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
- the consequence of each form verdict.

There is no fixed grading set (prompts 272, 283). The existing stress corpus is run afterwards as a sanity check
only.
