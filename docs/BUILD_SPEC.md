# The build specification

How Uroboros is built from the other documents. Nothing here is marked as implemented.

Rulings: the 2026-12-04 entries on the build workflow (the haiku workflow), on the existing code ("re-derive"
and "Correct"), on the scope of the first build, on taste, on the five gaps, on the second review's five
decisions, and on the examples; prompts 164, 234, 235, 244, 246, 272 and 283.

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
the source table of [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md). Its remedies and consumers come from the move
table and the source table there.

| Source | Code | Remedy | Consumer |
|---|---|---|---|
| Brief | stated | the site is settled; its rivals are refuted by authority | structure resolver |
| Brief | open | the site is open; its rivals go to the person | `ask` |
| Brief | conflict | resolve the conflict with the person | `ask` |
| Reader | proposed | check the proposal | proposal checker |
| Reader | abstained | propose again for the span | `read` |
| Proposal checker | admitted | review the proposal against its span | independent reviewer |
| Proposal checker | syntax | re-propose for the span | `read` |
| Proposal checker | undeclared_call | re-propose for the span | `read` |
| Proposal checker | unsupported_form | re-propose for the span | `read` |
| Proposal checker | unlifted | re-propose for the span | `read` |
| Proposal checker | type_mismatch | re-propose for the span | `read` |
| GSE reader | structured | show a disagreement between GSE's structure and the proposal to the reviewer | independent reviewer |
| GSE reader | unread | none: carries no evidence (the informational zero) | none |
| GSE reader | partial | none: carries no evidence (the informational zero) | none |
| Independent reviewer | confirmed | the obligation may be a premise | solver |
| Independent reviewer | dissent | re-propose for the span | `read` |
| Independent reviewer | abstained | the proposal stays proposed, never a premise; the span's obligation is open intent | `ask` |
| Solver | entailed | use the consequence to settle rivals | structure resolver |
| Solver | refuted | use the consequence to settle rivals | structure resolver |
| Solver | undetermined | the site is open; ask | `ask` |
| Solver | inconsistent | fix the premise set with the person | `ask` |
| Solver | out_of_scope | the obligation is not asked in this context | rival state `out_of_scope` |
| Solver | bounded | the item stays open and is never treated as settled; carried as a named residual | `report.py`, `deliver`, `hand_back` |
| Solver | unsupported_query | re-propose the span; if unsupported again, a named residual | `read`, `report.py` |
| Operator generator | generated | separate the rival | separator planner |
| Operator generator | inapplicable | no rival; recorded for coverage | `report.py` |
| Operator generator | unsupported | a named residual | `report.py` |
| Operator generator | bounded | a named residual | `report.py` |
| Separator planner | separating | a test at a settled site, a question at an open site | `construct`, `ask` |
| Separator planner | agreeing | the rival is equivalent; out | rival state `equivalent` |
| Separator planner | no_probe | no probe exists | rival state `no_separator` |
| Separator planner | bounded | report σ as a bound; the item stays open and is carried as a named residual | `report.py`, `deliver`, `hand_back` |
| Rival state | refuted_by_authority | the separating history is a test the writer must pass | `construct`, `repair` |
| Rival state | open_question | ask the person | `ask` |
| Rival state | observed | compare with the incumbent | transition comparator |
| Rival state | unreached | repair the prerequisite | `repair_prerequisite` |
| Rival state | no_separator | find another probe, or hand back | `hand_back` |
| Rival state | equivalent | out | none: the rival is dropped from H* |
| Rival state | out_of_scope | no action in this unit; kept for the unit whose scope it is (L8) | resolvers |
| Rival state | bounded | the item stays open and is never treated as settled; carried as a named residual | `report.py`, `deliver`, `hand_back` |
| Resolvers | settled_by_structure | counts in L | `report.py` |
| Resolvers | settled_by_teacher | counts as answered in I_ext | `report.py` |
| Resolvers | pending_teacher | ask the person | `ask` |
| Resolvers | corpus_unmeasured | L_ind is reported `unmeasured` | `report.py` |
| Form planner | independent | one slot per procedure, with seams where γ = 0 | `construct` |
| Form planner | entangled | one slot per procedure, with seams where γ = 0 | `construct` |
| Form planner | seam | one slot per procedure, with seams where γ = 0 | `construct` |
| Form planner | no_structure | one slot per declared callable | `construct` |
| Writer | replied | compile the reply | compiler |
| Writer | reply_incomplete | narrow the slot | `reconstruct` |
| Writer | unavailable | fix the instrument | `remeasure` |
| Compiler | admitted | observe the reply | runtime observer |
| Compiler | syntax | show the refusal in the same slot | `reconstruct` |
| Compiler | scope | show the refusal in the same slot | `reconstruct` |
| Compiler | declaration | show the refusal in the same slot | `reconstruct` |
| Compiler | excluded_realization | show the refusal in the same slot | `reconstruct` |
| Runtime observer | passed | compare with the incumbent | transition comparator |
| Runtime observer | contradicted | name the rival the outcome matches | `repair` |
| Runtime observer | unreached | repair the prerequisite | `repair_prerequisite` |
| Runtime observer | prerequisite_failed | repair the prerequisite | `repair_prerequisite` |
| Runtime observer | unavailable | fix the instrument | `remeasure` |
| Detective/Wesker | Detective's own codes | Detective's own remedies; a survivor with a witness input becomes a grounded history for `point_outcome` | `detective_adapter.py` |
| Detective/Wesker | carried unchanged | Detective's own remedies; a survivor with a witness input becomes a grounded history for `point_outcome` | `detective_adapter.py` |
| Each taste bank | +1 | vote; an unmeasured bank votes 0 | form controller |
| Each taste bank | 0 | vote; an unmeasured bank votes 0 | form controller |
| Each taste bank | −1 | vote; an unmeasured bank votes 0 | form controller |
| Each taste bank | unmeasured | vote; an unmeasured bank votes 0 | form controller |
| Form controller | constructive | carry out the gated move | `form_move` |
| Form controller | destructive | block that move family for the region | `next_move` |
| Form controller | ambiguous | do not block delivery; name the residual | `deliver` |
| Form controller | silent | none | none |
| Authored form | as for any obligation | gates delivery | transition comparator, `deliver` |
| Transition comparator | gained | progress | construction budget |
| Transition comparator | preserved | none | none |
| Transition comparator | lost | reject the candidate; if it also gained, isolate | `isolate` |
| Transition comparator | still_open | continue with the next separator or repair | `next_move` |
| Transition comparator | rung_up | progress | construction budget |
| Transition comparator | same_rung | change approach: repair with the previous realization excluded | `repair` |
| Transition comparator | rung_down | reject the candidate, keep the incumbent, and repair with that realization excluded | `repair` |
| Run record | repeated_request | change the move: repair with the previous realization excluded, else hand back | `repair`, `hand_back` |
| Controller | read | the 4B proposes or re-proposes for the span | `render_enforcement.py`, `render_request.py` |
| Controller | ask | put the highest-κ question to the person | `render_enforcement.py`, `render_request.py` |
| Controller | construct | issue the first request | `render_enforcement.py`, `render_request.py` |
| Controller | repair | name the semantic step in the request | `render_enforcement.py`, `render_request.py` |
| Controller | repair_prerequisite | repair the prerequisite | `render_enforcement.py`, `render_request.py` |
| Controller | reconstruct | re-issue the slot with the refusal | `render_enforcement.py`, `render_request.py` |
| Controller | isolate | graft a subset of the changed bodies onto the incumbent | `graft.py` |
| Controller | remeasure | fix the instrument | `render_enforcement.py`, `render_request.py` |
| Controller | form_move | carry out the gated move | `render_enforcement.py`, `render_request.py` |
| Controller | deliver | admit the exact bytes, with named residuals | `render_enforcement.py`, `render_request.py` |
| Controller | hand_back | return the result with its residuals | `render_enforcement.py`, `render_request.py` |
| Admission | admitted | delivered | `report.py` |
| Admission | withheld | hand back with the reason | `hand_back` |

The same code name can appear under two sources (`admitted`, `bounded`, `unreached`, `out_of_scope`). The key is
the pair.

Cells beyond what the move table and the source table give are the lead's wiring decisions, not Rohan's:

- GSE `structured` is a cross-check for the reviewer. `unread` and `partial` change nothing.
- A reviewer `abstained` leaves the proposal proposed, and the span becomes open intent.
- A `bounded` item stays open. It is never treated as settled, and `report.py`, `deliver` and `hand_back` list it.
- Solver `unsupported_query` is re-proposed. If it is unsupported again, it is a named residual.
- Rival state `out_of_scope` is kept by the resolvers for the unit whose scope it is.
- Operator generator `inapplicable` is recorded for coverage. `unsupported` and `bounded` are named residuals.
- Form planner `no_structure` gives one slot per declared callable.
- Comparator `still_open` continues with the next separator or repair. `rung_down` rejects the candidate and keeps
  the incumbent.

The writer's reply allowance is in proportion to the size of the open slots. The remedy for `reply_incomplete`
is narrowing the slot (see Budgets).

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
| `detective_banks.py` | the adapter to Detective's seven built banks: complexity, cohesion, overload, interface width, seam, regime, purity | Haiku |
| `bank_gamma_seam.py` | the γ-seam bank | Haiku |
| `bank_duplication.py` | the duplication bank | Haiku |
| `bank_organization.py` | the organization bank | Haiku |
| `bank_budget.py` | the budget bank | Haiku |
| `bank_paradigm.py` | the language/paradigm-fit bank | Haiku |
| `bank_lint.py` | the lint surface bank | Haiku |
| `bank_naming.py` | the naming bank | Haiku |
| `form_controller.py` | the interference verdicts | Haiku |
| `form_moves.py` | the candidate moves. A move uses Detective's deterministic transform where one exists, else a writer request rendered from the move by `render_request.py` | Haiku |

The banks Detective has not built are built here, one flat module per bank. Rohan (2026-12-04): "I get your
reasoning here, it's valid, but I'd rather build in Uroboros. They're more relevant for Urobros, not the
single-function scope that Detective works best in. I was trying to make ALL of this work in Detective, but
eventually it might just make sense to pull the others that fit best in Uroboros out from Detective and work them
all in here. Having these five built here would create the structure that would make this a cleaner future
operation."

Other taste pieces that fit Uroboros may later move here from Detective. No action now.

`DETERMINISTIC_SICP.md` §4.1 lists six unbuilt banks: γ-seam, duplication, organization, budget,
language/paradigm fit and lint surface. All six are built here, with naming. Rohan confirmed the sixth,
`bank_paradigm.py` (rulings, 2026-12-04): "Yes, agree on the sixth one also".

### L6 construction and observation

| Module | Concern | Tier |
|---|---|---|
| `python_compiler.py` | the writer reply's AST checks: slot, scope, declarations, excluded realizations | Haiku |
| `observer.py` | sandbox execution over histories | Haiku |
| `detective_adapter.py` | Detective and Wesker as a source | Haiku |
| `transition.py` | the transition comparator | Haiku |
| `admission.py` | admission | Haiku |
| `graft.py` | the `isolate` graft: a subset of the candidate's changed procedure bodies onto the incumbent; deterministic, no writer | Haiku |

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
- the static layout check on the assembled code's import graph (module count, ownership, import direction);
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

Rohan (2026-12-04): "Budget is based on how complex the task is, obviously, that's just common sense. σ is
*literally* a complexity metric. The connection seems self-evident to me. Like, you compute the budget by guessing
how many resources the task will take, the resource cost is inherently a function of complexity, σ is literally a
measure of complexity". And earlier (prompt 164): "The link to complexity should keep everything genuinely
well-calibrated to complexity".

σ is the budget. There are no fixed counts.

- **Histories checked:** σ, exact or its bound.
- **Questions to the person:** they stop at κ → 0.
- **Construction:** it continues while each attempt makes progress (`rung_up` or `gained`). It stops after as many
  consecutive non-progress attempts as there are rivals still open (σ remaining).
- **Form moves:** they proceed while each makes progress on the banks (a constructive verdict resolved). They stop
  after as many consecutive non-progress moves as there are constructive regions remaining.
- **The writer's reply allowance:** in proportion to the size of the open slots. A reply that ends incomplete gets
  its own code, `reply_incomplete`, and a remedy: narrow the slot. The allowance is never doubled without bound
  (prompt 234).
- Design, inquiry, model and form budgets are recorded separately.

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
