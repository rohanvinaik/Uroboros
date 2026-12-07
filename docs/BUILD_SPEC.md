# The build specification

How Uroboros is built from the other documents. A module is built when its row's Built column says `built`.

Rulings: the 2026-12-04 entries on the build workflow (the haiku workflow), on the existing code ("re-derive"
and "Correct"), on the scope of the first build, on taste, on the five gaps, on the second review's five
decisions, and on the examples; the 2026-12-05 entries on the stress levels and on negative specification (Phase 2S); the 2026-12-05 entry on checking
what the small agent does and the 2026-12-06 entries on the contract writer (Phase 2C); the 2026-12-07 entry on the
reader's second register (Phase 2R); prompts 164, 234, 235, 244, 246, 272, 283 and 284.

"The code should be organized and clean, SICP-style, flat modules. Professional, you know? Each single element
is built coherently and atomically." (rulings, 2026-12-04)

The design is in [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md),
[SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md) and [FORM.md](FORM.md). This document says what is built, in what
order, by whom, and how it is accepted.

## Rules of the build

- Work on `main`, inside this repository.
- One unit is one commit. A unit is one module with its tests, staged alone.
- Modules are flat and in `uroboros/`. One concern each. Built atomically.
- A unit that decides something is a pure decision. It returns codes from `codes.py`, the one code table, and has its
  own tests. It has no table of its own.
- Each unit's interface is fixed in its unit brief, written by the lead from this document.
- One writer at a time.
- A worker never judges its own unit. Tests, the guards and the reviewer do. The reviewer is given Rohan's words
  and the diff.
- Commits carry no AI attribution.
- A unit's commit marks its own row `built`.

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
| Reader | proposed | check the proposal | `checker.py` |
| Reader | abstained | check the abstention | `review.py` |
| Proposal checker | admitted | review the proposal against its span | `review.py` |
| Proposal checker | syntax | re-propose for the span | `read` |
| Proposal checker | undeclared_call | re-propose for the span | `read` |
| Proposal checker | unsupported_form | re-propose for the span | `read` |
| Proposal checker | unlifted | re-propose for the span | `read` |
| Proposal checker | type_mismatch | re-propose for the span | `read` |
| GSE reader | structured | show a disagreement between GSE's structure and the proposal to the reviewer | independent reviewer |
| GSE reader | unread | none: carries no evidence (the informational zero) | none |
| GSE reader | partial | none: carries no evidence (the informational zero) | none |
| Independent reviewer | confirmed | the obligation is confirmed by this check; with its unit's confirmation it becomes known, with the brief span as authority; it may be a premise | solver |
| Independent reviewer | dissent | the span is read again, one rung down | `read` |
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
| Rival state | no_separator | no history separates it: a named residual, carried by deliver and hand_back | `report.py` |
| Rival state | equivalent | out | none: the rival is dropped from H* |
| Rival state | admissible | none: every realization of the rival satisfies the target at a settled site (DOF⁰, Negative Specification §4); reported apart from H* | report.py |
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
| Runtime observer | contradicted | the observer reports only what happened; the controller matches the outcome to a rival, using the planner's predictions | `next_move` |
| Runtime observer | unreached | repair the prerequisite | `repair_prerequisite` |
| Runtime observer | prerequisite_failed | repair the prerequisite | `repair_prerequisite` |
| Runtime observer | unavailable | fix the instrument | `remeasure` |
| Budget measurement | within_bound | counts as the authored performance bound passed | transition comparator |
| Budget measurement | exceeds_bound | counts as the bound contradicted | `repair` |
| Budget measurement | unmeasured | an authored form obligation gates delivery, so an unmeasured bound is not met: fix the instrument; if it stays unmeasured, hand back with the named residual, never deliver | `next_move` → `remeasure`, then `hand_back` |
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
| Transition comparator | gained | progress | `budget.py` |
| Transition comparator | preserved | the obligation is in the protected set; the reason is written | `transition.py` |
| Transition comparator | lost | if it also gained, isolate; otherwise reject the candidate, keep the incumbent, and repair with that realization excluded; hand back if nothing new can be excluded | `isolate`, `repair`, `hand_back` |
| Transition comparator | still_open | continue with the next separator or repair | `next_move` |
| Transition comparator | rung_up | progress | `budget.py` |
| Transition comparator | same_rung | change approach: repair with the previous realization excluded | `repair` |
| Transition comparator | rung_down | reject the candidate, keep the incumbent, and repair with that realization excluded; hand back if nothing new can be excluded | `repair`, `hand_back` |
| Run record | repeated_request | change the move: repair with the previous realization excluded, else hand back | `repair`, `hand_back` |
| Controller | read | the span is read, or read again one rung down (the deterministic reader, else the 4B's clauses, else the 4B's formula proposal); the units that are due are confirmed | `gse_code.py`, `clauses.py`, `reader.py`, `confirm.py` |
| Controller | ask | put the highest-κ question to the person | `questions.py` |
| Controller | construct | issue the first request | `render_enforcement.py`, `render_request.py` |
| Controller | repair | name the semantic step in the request | `render_enforcement.py`, `render_request.py` |
| Controller | repair_prerequisite | repair the prerequisite | `render_enforcement.py`, `render_request.py` |
| Controller | reconstruct | re-issue the slot with the refusal | `render_enforcement.py`, `render_request.py` |
| Controller | isolate | graft a subset of the changed bodies onto the incumbent | `graft.py` |
| Controller | remeasure | fix the instrument | the faulted instrument: `observer.py` or `model_client.py` |
| Controller | form_move | carry out the gated move | `detective_adapter.py` when Detective has a deterministic transform; `render_enforcement.py`, `render_request.py` when it has none |
| Controller | deliver | admit the exact bytes, with named residuals | `admission.py` |
| Controller | hand_back | return the result with its residuals | `report.py` |
| Admission | admitted | delivered | `report.py` |
| Admission | withheld | hand back with the reason | `hand_back` |
| Sign | positive | the premise pins one outcome at this input: a test | partition |
| Sign | negative | the premise cuts outcomes at this input: a test of the fence | partition |
| Sign | silent | the premise says nothing at this input | partition |
| Partition | dof_plus | one outcome is allowed: a test pins it | `construct` |
| Partition | dof_minus | a proper subset is allowed: a test of the fence; the writer is free inside it | `construct` |
| Partition | open | an intent rival differs here: ask by κ | `ask` |
| Partition | dof_zero | every outcome is admissible: the writer chooses and the person is never asked | `report.py` |
| Partition | collision | no outcome is allowed: a repair question, else hand back | `ask`, `hand_back` |
| Partition | bounded | the item stays open and is never treated as settled; carried as a named residual | `report.py`, `deliver`, `hand_back` |
| Example compiler | compiled | the example is a known obligation (a point obligation or a history); no model call | `state.py` |
| Example compiler | syntax | refuse to start, naming the line; the person revises the example | `cli.py` |
| Example compiler | undeclared_call | refuse to start, naming the line | `cli.py` |
| Example compiler | type_mismatch | refuse to start, naming the line | `cli.py` |
| Example compiler | contradiction | refuse to start, naming both examples' lines | `cli.py` |
| Example check | consistent | the reading allows the example's outcome (or the readings are inconsistent among themselves: Phase 2S's collision); go on to confirmation | `confirm.py` |
| Example check | contradicts_example | refuse the reading, naming the example's lines; the spans that decide it go down the ladder | `read` |
| Example check | bounded | the check was cut by the ceiling: not settled, so the unit is not confirmed on this pass; the readings stay proposed, a named residual, and the pass counts against the reading budget | `read` |
| Example check | unsupported_query | the solver could not take the example's outcome as a query: handled as `bounded` | `read` |
| Example check | not_decidable | the reading cannot be decided from the example's public calls (it reads a state role or an event): a named residual of the check, not `consistent`, and it does not block confirmation; the confirmer and the observer judge it | `confirm.py` |
| Deterministic reader | read | the obligations are proposed, each with its clause; the unit's confirmer judges them | `confirm.py` |
| Deterministic reader | non_bearing | the span states no requirement the reader sees: check the abstention | `review.py` |
| Deterministic reader | refused | the 4B restates the span as clauses | `clauses.py` |
| Clauses | proposed | each clause goes through the deterministic reader | `gse_code.py` |
| Clauses | abstained | check the abstention | `review.py` |
| Clauses | unattested | re-propose for the span: a clause cites words the span does not hold | `read` |
| Clauses | skipped | the span goes to the formula rung; the detail names why (no callable to read the clauses for) | `read` |
| Confirmer | confirmed | the unit's proposed obligations become known | solver |
| Confirmer | abstained | the obligations stay proposed; open intent | `ask` |
| Confirmer | unattested | the dissent is not acted on; confirm again, within the reading budget | `read` |
| Confirmer | addition | the spans of the quoted restatement lines are read again, one rung down | `read` |
| Confirmer | omission | the spans that hold the quoted brief words are read again, one rung down | `read` |
| Confirmer | contradiction | both sets of spans are read again, one rung down | `read` |
| Confirmer | decided_but_open | the spans of the quoted restatement lines are read again, one rung down | `read` |
| Confirmer | open_but_decided | the spans that hold the quoted brief words are read again, one rung down | `read` |
| Confirmer | carried | none; the unit's other readings stand confirmed (a teacher's answer replaced one reading; the record names the source `answer`) | `state.py` |

The same code name can appear under two sources (`admitted`, `bounded`, `unreached`, `out_of_scope`). The key is
the pair.

## Lead's decisions

These are the lead's wiring and layering decisions. They are not Rohan's rulings. Each can be overruled by a ruling.

Codes and wiring:

- GSE `structured` is a cross-check for the reviewer: a disagreement between GSE's structure and the proposal is
  shown to the reviewer. `unread` and `partial` carry no evidence and change nothing.
- A reviewer `abstained` leaves the proposal proposed, never a premise. The span's obligation is open intent, so
  `ask`.
- A `bounded` item stays open and is never treated as settled. `report.py`, `deliver` and `hand_back` list it as
  a named residual.
- Solver `unsupported_query` goes to `read`. If it is unsupported again, it is a named residual.
- Rival state `out_of_scope`: no action in this unit. The resolvers keep it for the unit whose scope it is (L8).
- Operator generator `inapplicable`: no rival, recorded for coverage in `report.py`. `unsupported` and `bounded`:
  named residuals in `report.py`.
- Form planner `no_structure` gives `construct` with one slot per declared callable.
- Comparator `still_open`: `next_move` continues with the next separator or repair. `rung_down`: the candidate is
  rejected, the incumbent is kept, and the move is `repair` with that realization excluded. `lost` without
  `gained` is the same. If nothing new can be excluded, `hand_back`.
- Comparator `preserved` is consumed by `transition.py`, which keeps the protected set.
- Observer `contradicted`: the observer reports only what happened. The controller matches the outcome to a rival,
  using the planner's predictions. Observer `unreached` sits on the prerequisite-failure rung.
- The authored performance bound's measurement codes are `within_bound`, `exceeds_bound` and `unmeasured`.
  `within_bound` counts as the obligation passed. `exceeds_bound` counts as contradicted, and leads to `repair`.
  `unmeasured` is not met, because an authored form obligation gates delivery: the move is `remeasure`, and if it
  stays unmeasured, `hand_back` with the named residual, never `deliver`.
- `deliver` is a state condition in `next_move`: every enrolled obligation is `passed` on the incumbent, no
  question with κ > 0 is pending, no constructive form verdict with a gated move is pending, no authored form
  obligation is unmeasured or exceeded, and admission is `admitted`.
- The run reaches its boundary when no move is eligible or a budget is exhausted.
- The solver's and planner's bound is an instrument ceiling, not a task budget (see Budgets).
- Obligation status: a reader proposal is `proposed`. With checker `admitted` and reviewer `confirmed` it becomes
  `known`, with the brief span as authority. A teacher answer is `known`, with the person, or the operator in their
  place, as authority. `interpolated` by the person, or an operator answering in their place, with that authority
  recorded (the lead's decision, not a ruling of Rohan's).
- The move's data shape (see [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md)).

Reading and asking:

- The 4B chooses an entry's sign and scope as constrained fields. The checker validates them and the reviewer
  confirms them against the span.
- `review.py` is a fresh call of the local model. It sees only the original span, the declarations and the
  proposal, never the reader's prompt or reasoning. Calls to the same model family can share a misreading, and the
  record notes that.
- A question from `questions.py` is the separating history as concrete public calls, with each reading's
  predicted outcome, asking which the person wants. It does not paraphrase the brief.
- The `read` stop rule (see Budgets).

Definitions and exclusions:

- Sorts can be ordered, mutable or keyed.
- The teacher is the person, or an operator answering in the person's place. An answer carries its authority as
  provenance.
- Rewrite-in-another-language is excluded because Uroboros writes Python. The language/paradigm-fit bank may
  vote but has no move.
- The ladder-step codes `rung_up`, `same_rung` and `rung_down`.
- The budget definitions in Budgets, including σ remaining, and the form budget as an extension of Rohan's ruling.

Modules and layers:

- `checker.py`, `budget.py` and `model_client.py` are modules of the lead's design.
- Construction and observation is L5. Form is L6.

Banks still to be designed:

- Each of the four banks Uroboros builds (duplication, organization, lint surface, naming) gets a design from the
  lead before its unit brief: what it reads, and its vote thresholds from structural rules or corpus-calibrated
  backstops (`PARSIMONY_ADVISORY.md`, Law 5). The lead showed the four designs to Rohan, who approved them (rulings,
  2026-12-05). They are not designed here.

The writer's reply allowance is in proportion to the size of the open slots. The remedy for `reply_incomplete`
is narrowing the slot (see Budgets).

### Decisions made during the build (2026-12-05)

Each bullet is the lead's decision as the module's docstring records it. None is a ruling of Rohan's. They are
grouped by layer, as the module tables below place each module.

L1 intent language:

- `obligations.py`: an `interpolated` status takes the authority "person" or "operator", the person, or an operator answering in their place, with that authority recorded.

L2 reading:

- `brief.py`: a parameter's kind is taken from the declaration, so the observer calls each parameter the way its kind takes it.
- `brief.py`: a callable's `__init__` header is shown as the person's own declared interface, and is None when the class has none.
- `checker.py`: a proposal in form "expr" may carry `when`, one expression over the roles of its scope that says when the obligation applies, on Rohan's ruling of the same date.

L3 operators:

- `operators.py`: a quantifier is typed "bool", because a quantifier is a predicate.
- `op_outcome.py`: a literal in a Boolean position (an operand of `and`, `or` or `not`, or an `ifelse` condition) is a guard, not a meaning, so it is not retyped.

L4 separation:

- `separators.py`: for a history probe, `events` holds the event names in call order, with no default; a probe's `kind` is "expression" or "history", and every consumer branches on `kind`, never on `unit[0] == "history"`.
- `separators.py`: a separation's `kind` is "allows", "allows_nothing" or "no_return", so the questions render each differently.
- `separators.py`: a separating probe is "fence" or "narrowing"; the overall direction is "fence" if any probe fences, and "narrowing" only if every probe of the declared domain was decided and none fences.
- `separators.py`: `Plan.unsupported` is additive: the obligation ids all of whose rivals are unsupported.
- `separators.py`: `Plan.empty_target` lists each probe at which the target's own set allows no outcome, with the solver's deciding obligation ids, and the controller consumes it as a solver `inconsistent`, which routes to `ask`.
- `separators.py`: `sigma` is exactly the minimum cover of the separated rivals, or, when the search is cut, the greedy cover as an upper bound on that minimum.
- `separators.py`: a direction is "holds" when the set allows no outcome at a probe, since every claim then follows from it: the claim is vacuous.
- `separators.py`: a claim "fails" when it refutes the other reading or is undetermined with a negative witness, an assignment where the claim is False.
- `separators.py`: an Undefined where a claim could not be evaluated is not a difference, so undetermined with no negative witness is "void".
- `separators.py`: a raise counts as the return, so a differing raise set is a fence both ways.
- `separators.py`: the fresh values for a `list` are `[]`, `[f0]`, `[f0, f1]`, and so on; `tuple`, `set` and `frozenset` are the same, and `dict` takes `{}`, `{f0: f0}`, and so on.
- `separators.py`: computed values are a value the obligation names at that grounding, under the 2026-12-05 domain ruling.
- `separators.py`: the rival's predicted outcome is read with each reading taken as holding, and every other open obligation of the set constrains nothing.
- `separators.py`: a rival agrees only when every probe was decided "holds" both ways, with no probe void, none bounded and none cut.
- `separators.py`: an obligation whose claim mentions roles and no return role and no history result role constrains the inputs, so it is a precondition.
- `separators.py`: a fence rival is covered only by a probe where it fences, and a narrowing rival by any probe that separates it; the search covers at most `ceiling` subsets.
- `rival_state.py`: a sign is "open" when the sentence leaves the site undecided.
- `questions.py`: a Detective intent residual becomes a question at the witness input, with A the candidate's outcome and B the mutant's, and carries no rivals.

L5 construction and observation:

- `python_compiler.py`: the reply's `path` is the path of the slot it was compiled for, set by `compile_reply` on every result, so a refusal names its slot.
- `python_compiler.py`: an import in the writer's def whose top-level module is not a standard library module is a scope refusal.
- `observer.py`: `violated` for a history test is the indices of its expectations that were contradicted or undetermined, in order; it is `()` for an expression test.
- `observer.py`: a test whose obligation's sign is open or permitted raises a ValueError, because no test checks those.
- `observer.py`: the sandbox's time limit is the number of calls plus 2 seconds: one per call, one for import and startup, and one as margin.
- `observer.py`: a forbidden history's body is the conjunction of its expectations, and the obligation forbids it.
- `observer.py`: a test's id is the obligation id, then "@" and the first 12 hex characters of the sha256 of the obligation's claim and the probe's identity, so a reading replaced under the same id is a new test.
- `observer.py`: a raise is evaluated without the call's result; where the applicability is False at the input, the claim holds, and otherwise a required claim is contradicted while a forbidden one passes.
- `observer.py`: a required history is contradicted by any violated expectation, then by any undetermined one, then unreached if one is unreached, and otherwise passed.
- `observer.py`: a forbidden history is passed when any expectation is violated, since the body is then not realized; otherwise an undetermined one contradicts, then an unreached one is unreached, and otherwise it is passed.
- `detective_adapter.py`: the default fresh project root is under `~/.cache/uroboros/detective`.
- `detective_adapter.py`: Detective's converge is called with `write_dir=None`, so the standing is that of the suite the project holds, with nothing added, since converge's own synthesized tests would pin the candidate's current behaviour.
- `detective_adapter.py`: after the standing, a survivor is returned as a probe when some confirmed obligation (status known or interpolated) of the callable has an applicability that evaluates True at the probe's inputs.
- `detective_adapter.py`: a witness argument comes back as an exact literal, so a container argument has the same standing as a scalar.
- `detective_adapter.py` (Phase 2S unit 7, from the live standing of 2026-12-05): Detective's `mutant_id` is a content hash (`OUTPUT_822e7ee1`) and never names the μ⁻ mode, and a Form A diff shows only the replaced body, so the first key rule (mode contained in `mutant_id`) matched nothing. The lead's decision: the key is taken from Wesker's `Mutant.dimension`, recorded in the script by wrapping `Detective.engine.generate_mutants` (nothing of Detective or Wesker is modified); `perturbation` is `None`, never `""`, where no mapping exists. Live on `double` with a weak test: `const`, `id` and `stale` for the three `OUTPUT` survivors, `None` for the `VALUE` and `ARITHMETIC` ones.
- `detective_adapter.py`: a witness argument is grounded when its exact sort is the parameter's declared sort, or when the parameter declares no sort; any other argument is refused.
- `solver.py` (Phase 2S, performance, no behaviour change): `decide` remembers its answer by the repr of its exact arguments; `decide_fresh` is the computation. A live-sized run spent over 90% of its time in `separators.plan` re-deciding the same queries (about 78% of 280,000 calls were repeats, across the plan's two passes and its recomputation after each review); the partition is 0.026 s of 214 s. `tests/test_solver_memo.py` asserts every decision of a scripted discount_price run equals the fresh one.
- `compiled.py` (Phase 2S, performance, no behaviour change): `compile_term(t)(env)` is `evaluate(t, env)`, the term walked once into a closure; `solver._feasible` and `_judge` use it. `evaluate.py` stays the reference. Apply and Quant are left to it. `tests/test_compiled.py` compares the two over 32,000 seeded random term/environment pairs; with `UROBOROS_CHECK_COMPILED=1` (`tests/conftest.py`) every call the solver makes in the whole suite is evaluated both ways and must agree exactly.
- `solver.py` (Phase 2S, performance, no behaviour change): `_feasible` remembers its enumeration by the repr of the members' formulas, the keys and their domains, and replays the blockers the enumeration recorded; the per-outcome decides of `_decided` and the subsets `_minimal` tries share it. `tests/test_memo_identity.py` runs every scenario with and without it.
- `graft.py`: a whole def is the unit of change, so a header-only or decorator-only edit is a change.
- `graft.py`: each changed procedure is grafted alone, one at a time, and is separated from the others.

L6 form:

- `form_plan.py`: `ScopeStructure` is a frozen dataclass; a history obligation's scope is a class or a module, not one callable, so its rivals reach no callable's groups.
- `form_plan.py`: independent groups with no named relation stay in their callable's slot, and the plan records the groups.
- `form_plan.py`: a callable's header is `brief.Callable.header` unchanged, and a relation's header is built from its params, each annotated with its sort, and its static sort as the return sort.

L7 controller:

- `state.py`: `answered` holds (obligation id, probe) for each answered question, the history that `tests_for` enrols as a test of the chosen obligation; a residual answer's probe is its witness.
- `state.py`: `unsupported` names each obligation whose rivals were all void for `unsupported_query` at every probe, as the residual "unsupported_query: <id>".
- `state.py`: `measurements` holds one (code, detail) pair per authored bound, with code `within_bound`, `exceeds_bound` or `unmeasured`.
- `state.py`: `excluded` holds each excluded realization as a (key, def source) pair, so a move always carries the text.
- `state.py`: `last_move` is what makes "same_rung after a repair" decidable.
- `state.py`: the κ order is descending κ, with ties in the order `resolvers.kappa` returns.
- `state.py`: a narrowing rival is never refuted.
- `next_move.py`: `current` is the kept def text of each opened slot that the kept source (the incumbent's, else the candidate's) defines; context stays the procedures not opened.
- `next_move.py`: the eligibility order is the one shown to Rohan, and the first eligible move wins.
- `next_move.py`: with the construction budget exhausted, a construction-phase move becomes `hand_back`.
- `next_move.py`: a Move's refusals carry (path, code, detail) of each refusal, and after `reply_incomplete` only the first is reopened.
- `next_move.py`: after `same_rung` on a repair, the step is treated as `rung_down`, so the previous realization is excluded.
- `next_move.py`: a HistoryObligation's owners are the declared callables its history calls, in call order, since its scope is a class or a module.
- `next_move.py`: `exceeds_bound` counts as contradicted and leads to `repair`, with a Step whose operator is "authored_bound" opening the slot at the bound's region.
- `next_move.py`: an absent admission is a named blocker of `deliver`, never an admitted one; the run loop computes `state.admission` on every step.
- `next_move.py`: a prediction's UNLISTED member is skipped, never read as a value the brief does not name.
- `next_move.py`: `state.measurements` is one (code, detail) pair per authored bound, and `deliver` needs every code to be `within_bound`.
- `next_move.py`: after `same_rung` the incumbent is kept.
- `next_move.py`: the spans of obligations whose rivals were void for `unsupported_query` at every probe are read again.
- `next_move.py`: the kept def text of each opened slot the kept source defines is carried in the move.
- `next_move.py`: each excluded realization's def text is carried in the move, the new ones after the held ones, each once.
- `next_move.py`: the slots that own the obligations are an expression obligation's scope unit path, or, for a history obligation, its declared callables in call order.
- `next_move.py`: each reply the compiler refused is listed with its slot path, code and detail, so the writer sees why.
- `next_move.py`: a rejected candidate outranks a prerequisite repair: the ladder path runs, with the previous realization excluded, or `hand_back` when nothing new can be excluded.
- `next_move.py`: `exceeds_bound` counts as contradicted, with the slot at its region.
- `next_move.py`: for a history test, the point rival is at the first violated expectation, at site `point/<event>/<index>`.
- `next_move.py`: the run reaches its boundary when a budget is exhausted; with the construction budget exhausted, a construction-phase move is `hand_back`, while reading, asking, `form_move` and `deliver` are not preempted.
- `budget.py`: σ remaining is the minimum cover of the separating rivals not yet refuted on the incumbent; the definition is the lead's, approved by Rohan as "(σ remaining)".
- `budget.py`: `max(…, 1)`: with nothing remaining, one non-progress attempt ends that phase.
- `budget.py`: the counters reset to 0 on progress and rise by 1 otherwise.
- `budget.py`: the reply allowance is 2 × ceil(len(slots_text) / 3) tokens, in characters of the opened slots and their checks only.
- `budget.py`: the instrument ceiling has no default; a flag or the `UROBOROS_CEILING` variable must declare it.
- `budget.py`: `sigma_remaining`'s `exact` is also False when the plan's own σ is not exact.
- `run.py`: an answer replaces an obligation by the rival's obligation, with the same id, status known, the answer's authority, and the span kept.
- `run.py`: a reviewer's dissent is shown only as a fact, never with its reason, in the re-read.
- `run.py`: a `reply_incomplete` is a writer-channel event, not a construction attempt, and counts as non-progress only when the request already held one slot.
- `run.py`: a Detective residual is a question, and the answer adds a known required obligation with the run's authority.
- `render_request.py`: a `form_move`'s text is the kept def text of the slot, else its header.
- `render_enforcement.py`: a move's step and its compiler refusals are rendered with the same content in both renderings, and the run record logs the enforcement with each request.
- `render_enforcement.py`: a float that is infinite is rendered as `float('-inf')`, also inside a container, and every value this module renders goes through that rule.
- `report.py`: the report's `empty` field keeps absence and emptiness apart, after Communicating Determinism §9.5.
- `report.py`: the derivations of H0, L, L_ind, H* and I_ext are the lead's, taken from the code table and the resolvers, not Rohan's words.
- `report.py`: `admissible` is reported apart from H*, never folded into L.
- `report.py`: `out_of_scope` is the rivals whose state is out_of_scope, reported apart from H*.
- `cli.py`: the three limits are recorded with the ceiling at the start of the run. The authored performance bounds are the `# bound: <class>` comment lines of the declarations file (`brief.py`: a comment directly above a def; the class one of Detective's growth classes; an unknown class or a misplaced comment refuses to start), measured on each accepted incumbent (`run.py`, a `measurement` record entry per bound).
- `cli.py`: an ask with no question is printed, and the run hands back with its text as the reason, so the person revises the brief.
- `cli.py`: the defaults of the three limits are properties of the instruments, not task budgets, which are σ's.

## Modules

Nine layers, L0 to L8, Phase 2S between L7 and L8, and Phase 2C after it. A module's tier is in the Tier column (see Tiers). Where the interface of a module is not given
here, it is fixed in its unit brief.

### L0 vocabulary

| Module | Concern | Tier | Built |
|---|---|---|---|
| `codes.py` | the one code table | Haiku | built |
| `model_client.py` | the one Ollama client, model qwen3.5:4b, used by `reader.py`, `review.py` and `writer.py` | Haiku | built |

### L1 intent language

See [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md).

| Module | Concern | Tier | Built |
|---|---|---|---|
| `values.py` | typed values, exact-typed equality, sorts | Haiku | built |
| `terms.py` | terms and typed roles | Haiku | built |
| `relations.py` | relations, guards, named relations, instantiation with capture avoidance | Haiku | built |
| `obligations.py` | scoped obligations: id, sign, body, applicability, scope, status, provenance | Haiku | built |
| `scope.py` | entry contexts and the scope formula | Haiku | built |
| `histories.py` | ordered calls, events, state at an event, outcome channels | Haiku | built |
| `evaluate.py` | evaluation of terms and relations | Haiku | built |
| `solver.py` | `decide(query, premises, context, domains, ceiling, relations)` | Haiku | built |

### L2 reading

| Module | Concern | Tier | Built |
|---|---|---|---|
| `brief.py` | intake of the brief, and its spans | Haiku | built |
| `proposal_expr.py` | a proposal in form (a): an expression parsed with `ast` into terms | Haiku | built |
| `proposal_history.py` | a proposal in form (b): a restricted straight-line history | Haiku | built |
| `lifting.py` | witness lifting | Sonnet | built |
| `checker.py` | the proposal checker: owns the checker codes, and calls `proposal_expr.py`, `proposal_history.py` and `lifting.py` | Haiku | built |
| `reader.py` | the 4B proposal call | Haiku | built |
| `review.py` | the independent reviewer call: a fresh call that sees only the span, the declarations and the proposal | Haiku | built |
| `gse_reader.py` | GSE as a source: the structure it recovers | Haiku | built |

### L3 operators

See [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md).

| Module | Concern | Tier | Built |
|---|---|---|---|
| `operators.py` | the interface, the registry, the footprint | Haiku | built |
| `op_binding.py` | binding and reference | Haiku | built |
| `op_domain.py` | domain, guard and polarity | Haiku | built |
| `op_outcome.py` | outcome and type | Haiku | built |
| `op_identity.py` | identity and multiplicity | Haiku | built |
| `op_effects.py` | effects, order and preservation | Haiku | built |
| `op_selection.py` | selection and ties | Haiku | built |
| `op_computation.py` | computation | Haiku | built |
| `op_composition.py` | composition and interface | Haiku | built |
| `rivals.py` | the rivals the structured families generate at the sites of a contract. It does not call `op_point.py` | Haiku | built |

### L4 separation

| Module | Concern | Tier | Built |
|---|---|---|---|
| `separators.py` | the planner: σ exactly by minimum cover within a bound, else a bound | Sonnet | built |
| `op_point.py` | `point_outcome`: its rivals are generated here, in L4, from the planner's grounded histories | Haiku | built |
| `rival_state.py` | the typed state of each rival | Haiku | built |
| `resolvers.py` | the resolvers in order, and κ | Haiku | built |
| `questions.py` | a question: the separating history as concrete public calls, each reading's predicted outcome, asking which the person wants | Haiku | built |

### L5 construction and observation

| Module | Concern | Tier | Built |
|---|---|---|---|
| `python_compiler.py` | the writer reply's AST checks: slot, scope, declarations, excluded realizations | Haiku | built |
| `observer.py` | sandbox execution over histories | Haiku | built |
| `detective_adapter.py` | Detective and Wesker as a source | Haiku | built |
| `transition.py` | the transition comparator | Haiku | built |
| `admission.py` | admission | Haiku | built |
| `graft.py` | the `isolate` graft: a subset of the candidate's changed procedure bodies onto the incumbent; deterministic, no writer | Haiku | built |

### L6 form

See [FORM.md](FORM.md).

| Module | Concern | Tier | Built |
|---|---|---|---|
| `form_plan.py` | the form planner | Sonnet | built |
| `detective_banks.py` | the adapter to Detective's eight built parsimony banks: complexity, cohesion, overload, interface width, seam, γ-seam, regime, purity | Haiku | built |
| `bank_duplication.py` | the duplication bank | Haiku | built |
| `bank_organization.py` | the organization bank | Haiku | built |
| `bank_budget.py` | the budget bank: Detective's budget instrument (opcode counts on fixed inputs and a size ladder, growth class, paired disposition) read as a vote, and the authored performance bound's measurement | Haiku | built |
| `bank_paradigm.py` | the language/paradigm-fit bank: Detective's computation-shape templates read as a vote; a matched template names its move by Detective's TEMPLATE_GRAMMAR | Haiku | built |
| `bank_lint.py` | the lint surface bank | Haiku | built |
| `bank_naming.py` | the naming bank | Haiku | built |
| `form_controller.py` | the interference verdicts, by Detective's `controller.controller_verdict` rule exactly (see [FORM.md](FORM.md)) | Haiku | built |
| `form_moves.py` | the candidate moves, listed only. Rendering is L7's. A move uses Detective's deterministic transform where one exists, else a writer request rendered from the move by `render_request.py` | Haiku | built |

The banks Detective has not built are built here, one flat module per bank. Rohan (2026-12-04): "I get your
reasoning here, it's valid, but I'd rather build in Uroboros. They're more relevant for Urobros, not the
single-function scope that Detective works best in. I was trying to make ALL of this work in Detective, but
eventually it might just make sense to pull the others that fit best in Uroboros out from Detective and work them
all in here. Having these five built here would create the structure that would make this a cleaner future
operation."

Other taste pieces that fit Uroboros may later move here from Detective. No action now.

`DETERMINISTIC_SICP.md` §4.1 marks six banks BUILD, but its §13 status ledger and Detective's code show three of them
built: γ-seam (`parsimony.py`), budget (`budget.py`) and language/paradigm fit (`templates.py`). They come in through
adapters (`detective_banks.py`, `bank_budget.py`, `bank_paradigm.py`), following Rohan's ruling that Detective's
built pieces move here later, not now. Uroboros builds duplication, organization, lint surface and naming. Rohan
approved their designs (rulings, 2026-12-05). This correction is the lead's (2026-12-05).

Rohan confirmed the language/paradigm-fit bank (rulings, 2026-12-04): "Yes, agree on the sixth one also".

### L7 controller

| Module | Concern | Tier | Built |
|---|---|---|---|
| `state.py` | assembly of all the source outputs | Haiku | built |
| `next_move.py` | `next_move(state)`, a pure function returning one move | Sonnet | built |
| `render_enforcement.py` | the move rendered as compiler enforcement | Sonnet |built |
| `render_request.py` | the same move rendered as the writer request | Sonnet |built |
| `writer.py` | the writer call: one request, one reply, through `model_client.py` | Haiku | built |
| `budget.py` | the σ-derived limits, the non-progress counters and the form budget | Haiku | built |
| `record.py` | the run record, the return path; detects a repeated request with nothing changed (prompt 235), and keeps the attribution of every teacher answer | Haiku | built |
| `report.py` | the report: H₀, L, L_ind, H*, I_ext; L_ind is `unmeasured` until the corpus resolver exists | Haiku | built |
| `cli.py` | `build`: the command line, the real instruments, the outputs and the exit codes | Sonnet | built |
| `run.py` | the run loop: the facts of a build, the State assembled from them, and each move carried out | Sonnet | built |
| `episode.py` | the episode record: a pure, total encoder and decoder of every value reachable from `State`, the content-addressed object store, and the five entry kinds of `<out>/episode/episode.jsonl` (schema: [EPISODE.schema.json](EPISODE.schema.json)) | Sonnet | built |

`render_enforcement.py` and `render_request.py` are the two renderings of one move: one derivation, N renderers
(Communicating Determinism §9 item 8). They may differ in wording, never in content. There is no split between
what the compiler enforces and what the writer is told (prompt 284).

#### The episode record

Rohan, 2026-12-05: "What I'm trying to do is what I've told you--produce a machine-readable record of the trace of what
happened, the full problem-solving process, sequential actions, full history, etc, that is sufficient to record the entire
problem-solving process, sufficient to then be used to later train a learning network of the type that I've laid out
earlier, the law-driven problem-solving network that encodes the logic of coding." The reading he confirmed ("Yes,
correct"): one complete episode per run whose every step records the state, the move and why it was chosen over the
others, what every channel reported back, and how the state changed. Asked whether a step is a move or an instrument
call: "Both of them". Prompt 878: the record keeps "what it tried vs what the state it was given at that stage was, and
the *resultant* errors that remain". Communicating Determinism: absence is never rendered as emptiness, so an absent
value is `null` in the episode.

Every `uroboros build` writes `<out>/episode/` beside `record/run.jsonl`, which stays as it was: an append-only
`episode.jsonl` and an `objects/` store. The design is the lead's, under that ruling.

- **`objects/`** holds one file per object, `objects/<sha256>.gz`, holding gzip of exactly the bytes whose digest it is: source texts,
  pytest sources, model message lists and raw replies as JSON, encoded State values. An entry names an object by its
  digest, and a reference says what it points at: `{"object": digest, "kind": "text"}` or `{"object": digest, "kind": "json"}`; writing an existing digest is a no-op. A State is stored per field (the lead's decision, 2026-12-05): its object maps each State field name to the digest of that field's encoded value, which is itself an object, so a field that did not change is one object across the whole episode; `episode.load_state` reassembles the encoded State exactly. Sharing goes all the way down (the lead's decision, 2026-12-05): any encoded sub-value whose canonical text is longer than 4 KB is stored as an object of its own and linked, bottom up, so two Plans that share most separations share most objects; and an object is stored gzip-compressed as `objects/<sha256>.gz`, the digest being that of the uncompressed canonical bytes (`episode.get` reads one, `episode.expand` and `load_state` follow the links). (A two-function fake run: 618,877 object bytes whole, 190,136 per field, 40,888 with nested links and compression.)
- **The encoding** is `episode.py`: pure and total over every type reachable from `state.State`, each object carrying a
  `"type"` tag; tuples, sets and frozensets tagged so they decode exactly; non-finite floats tagged; `None` kept as
  `null`; a value the encoder has no form for is tagged `opaque` with its class and repr, never dropped (no real State
  holds one). `decode` is its inverse and imports only classes of this package. The round-trip test encodes the States a
  real end-to-end run reads and checks each decodes to an equal value, field by field.
- **The entries**, each `{"seq", "kind", ...}`: `header` (the format `uroboros-episode/1`, the brief and the declarations
  as objects, the module, the authority, the ceiling, the timeouts, whether Detective runs, the model name and its Ollama
  digest, the temperature the model is called with by default (each model call also records the temperature of its own request payload), for Uroboros, Detective and Wesker the revision and whether the working tree has changes, the ruff, Python, pytest and hypothesis versions, the start time; whatever cannot be
  read is `null`, never guessed); `step`, one per move, written when the move is chosen (the step number, the digest of
  the State the controller read, the Move as encoded, and `eligibility`: every rule of `next_move`'s order with whether it
  is eligible and why, from `next_move.eligibility`, which derives from the same order `next_move` reads); `call`, one per
  instrument call (the step, the call number, the instrument, its inputs and outputs, the digest of the State assembled
  after its result was taken into the run, and the delta from the entry before); `consequence`, closing the step (the
  transition with its rungs, step code, gained, lost, protected and whether it was accepted; the budget counters that
  moved and whether each counted as progress; the digest of the State after, and the delta from the step's State);
  `outcome`, last (delivered, handed back or fault, the reason, the report as `report.json` has it, the paths of the files
  written). Every step, call and consequence also carries `run_facts`, the run's own memory outside the State that steers it (what was remeasured, asked, kept, pending, resolved); a consequence carries `unsent_request` when the step's request repeated an earlier one and was not sent; a writer call carries the Enforcement its request was rendered with; a person call carries every raw line typed for it, the invalid ones too; a model call carries the reply as it came back (content unblanked for any done_reason, thinking, timings, token counts). A fault writes its outcome with the last line of the traceback and no report. Both granularities are kept:
  the step and, inside it, each call, with its own State and delta.
- **What the lead decided and Rohan did not rule on**: a call is written when its result is in the run's facts, so the
  State after it shows what it changed (a reading gains its reply, its GSE and each review one by one; an accepted
  candidate is the incumbent with its observations, then its verdicts, moves, standing and each measurement, one call
  each); a result that changes no fact (a compile with every slot admitted, an isolate experiment that was dropped, a lint
  fix not yet observed) is a call with an empty delta. The incumbent is observed on the tests a move enrolled inside the
  step of that move, so a step's consequence is the State the next step reads. A rule of `next_move` that is not eligible
  gives the condition that failed, in terms of the state (for example "an incumbent exists", "every span is confirmed: 2 of 2
  spans confirmed", "test <id> has not passed on the incumbent (contradicted)"): each rule returns its move or that reason
  from the one predicate that decides it, so the order and the reasons cannot differ. A State's delta lists, for each field whose
  encoding differs, the items added and removed (a tuple field) or the two encodings.
- **Added by the coder, to be ruled on**: the header also records the authority and whether Detective ran; `run.py`
  keeps the last answer of `_rivals_and_plan` while its inputs are equal (a State is now assembled after every call, and
  the planner is pure in those inputs; the whole suite is faster with it).

The record is written by `episode.py`, wired in `run.py` and `cli.py`; its entries are validated against [EPISODE.schema.json](EPISODE.schema.json) by `tests/test_episode_schema.py`.

### Phase 2S: the two-sign layer

Between L7 and L8. Its units are built on the working core, in the order below, by the rules of the build above. Rohan, 2026-12-05, on the stress
levels and negative specification: "your reading about "negative specification" is a very important element that we haven't yet built
properly/fully. That's a key element of the semantic computer." Then: "We need to properly spec out then build this, as we did earlier
for the whole uroboros project. Let's work out the spec so Haiku-level agents can plow through the build". The design he approved (the lead's, with
the readings put to him): "Yes, approved, including your readings". On levels: "Should work on prior states ... preserve earlier work
while *changing* the spec in ways that are not contradictory." The design is in [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), The
two-sign partition; the operators in [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md), The repair family; the theory in
[THESIS.md](THESIS.md), Two signs.

What the approved design is, in the order of the lead's statement of it that he approved: per unit and probe the allowed outcomes are propagated and each input is classed DOF⁺, DOF⁻,
open, DOF⁰ or collision; each premise's sign at an input is computed, not declared; the partition is in the State and the episode, and
the report carries two-sign counts; collision repair (the region R, `op_repair`, one question at a witness in R, the answer a known
obligation with its authority, else hand-back); negative survivors from Detective's two-sign converge routed by the existing fates, with
the triage question "A: only y; B: y' is also acceptable", B being acknowledged free and never a pin of the mutant's value; `uroboros
build --from` starting from existing code as the incumbent, with the levels chained in the corpus's RUN.md; censors deferred to L8.
Everything else in this section, including the names of the modules and the order and boundaries of the twelve units, is the lead's
decision, and each can be overruled by a ruling.

#### Codes the phase adds

Not yet in The code table. A unit that first needs a source adds its rows to The code table (in this order, after Admission), its source
to `codes.SOURCES` and `codes.TABLE`, its name to `SOURCE_NAMES` in `tests/test_codes.py`, and moves the row count there, in the same
commit. The count is 94 now; unit 1 makes it 97 and unit 2 makes it 103. These are the lead's names, from Rohan's terms.

| Source | Code | Remedy | Consumer |
|---|---|---|---|
| Sign | positive | the premise pins one outcome at this input: a test | partition |
| Sign | negative | the premise cuts outcomes at this input: a test of the fence | partition |
| Sign | silent | the premise says nothing at this input | partition |
| Partition | dof_plus | one outcome is allowed: a test pins it | `construct` |
| Partition | dof_minus | a proper subset is allowed: a test of the fence; the writer is free inside it | `construct` |
| Partition | open | an intent rival differs here: ask by κ | `ask` |
| Partition | dof_zero | every outcome is admissible: the writer chooses and the person is never asked | `report.py` |
| Partition | collision | no outcome is allowed: a repair question, else hand back | `ask`, `hand_back` |
| Partition | bounded | the item stays open and is never treated as settled; carried as a named residual | `report.py`, `deliver`, `hand_back` |

The code name `open` is also the Brief's: the key is the pair. No code is added for the repair rivals (they use the Operator
generator's four), for a negative survivor (it is a Detective code, carried unchanged) or for `--from` (a start, not a verdict). The
survivor fate `acknowledged_free` is not a code of a source but a value of `detective_adapter.FATES`, like `resolved_by_person`.

#### Lead's decisions of the phase

Not Rohan's rulings. Each is also named in the unit that acts on it.

- The twelve units and their order are the list the lead gave as approved by Rohan (2026-12-05). Their files, interfaces and algorithms are the lead's decisions. Tiers: Sonnet for units 2 and 7.
- Units 2, 4, 6, 8 and 10 touch more than one module, an exception to "one unit is one module" (Rules of the build): a public entry
  of the planner, a State field, a field of Residual, an answer and a flag cannot land without their call sites. Each is still one commit, staged alone. Where the approved list names a function (`obligations.sign_at`, `terms.substitute(term, role, replacement)`) the function is named there and no module of its own is made, so `sign.py` and `collision.py` do not exist.
- A premise's sign at an input is computed from the outcomes its claim allows by itself there against the domain (unit 1): positive, negative or silent. It evaluates the claim over the domain, as the solver does for a premise with no other premise, and takes the domain from the planner.
- The domain is the planner's own at the probe, so a class is relative to the declared domain, as σ is. A bound such as `result >= 0`
  shows as a fence only where some value in the domain violates it: the rivals the operators generate name such values (a shifted
  boundary names the literal minus one), and a computed value the other premises name counts.
- The classes are read in the order bounded, collision, DOF⁺, open, DOF⁻, DOF⁰; DOF⁺ needs a domain of at least two outcomes
  (unit 2). A probe's pending rivals are recorded whatever its class.
- An expression probe where no premise names the return role has no outcome to class: it is kept as a region `dof_zero` with `deciding` () and the detail
  "no premise speaks of the result here" (absence would read as nothing). A premise naming more than one outcome role at a probe makes the probe's region `bounded`,
  its detail naming the premise and the roles, never a fault (the lead's decisions, 2026-12-05).
- A probe the confirmed preconditions exclude (outside the declared inputs) has no region unless a pending rival differs there (a call question of an input condition):
  then an `open` region carrying those rival ids, its `deciding` the excluded preconditions' ids, its detail "outside the declared inputs unless <ids> is varied" and
  its `allowed` the outcomes with those preconditions lifted (the space the rival would open). Probes with no pending rival stay without a region
  (the lead's decision, 2026-12-05; `ProbeOutcome.excluded` carries the ids).
- Units that have at least one generated rival have regions: an expression unit with a return role, and a history unit. A history
  probe's outcomes are the joint assignments of the result roles its body reads (and the `role@event` values), each role over the
  planner's domain for it; its one premise is the history obligation, so its collision is a self-contradictory history, which has no
  repair. Raise expectations are fixed by the obligation and add no outcome dimension (unit 2).
- The partition adds no test: σ is the planner's minimum cover, unchanged. DOF⁺ and DOF⁻ are tested by the tests the cover already
  enrols; open is asked as κ already orders; DOF⁰ is asked nothing; collision is the new route.
- Repair rivals are not in `State.generated`, not planned by `separators.plan`, and not counted in H₀. They are in `State.repairs`.
- A collision repairs only where a pinning premise exists (unit 3's step 3). Otherwise it stays the conflict hand-back it is now.
- The repair question's κ is the number of collision probes of its group. It is asked before the conflict ask. Its reading A, the
  brief as written, is a hand back.
- A premise that yields is replaced by its yielding form, known, with the answer's authority and the span kept. "R never occurs" is
  added as a new known obligation with that authority and no span, id `p<n>.1`.
- The rivals per yielding premise are two (Rohan, 2026-12-05: "Agreed, both as rivals to test against the encoded spec"): the full
  yield (applicability and not R; on R the others constrain, any value they allow) and the minimal yield (on R the result is the value
  the other premises allow nearest to the yielding premise's demanded value e). The minimal yield is the pinning premise's only, and is
  offered only where that nearest value is unique and expressible (unit 3); otherwise only the full yield. The lead's correction,
  recorded here: the earlier reading of the table, "the floor wins, so 0", was the minimal yield, not the full yield. Their
  construction, and the wording of the question, are the lead's.
- Detective's standing is always the two-sign standing (Rohan's ruling, 2026-12-05, "agreed on the triage point"): `standing` has `two_sign=True` as its default, and no flag is added.
- A survivor is negative exactly when its category is `OUTPUT` (Wesker's `MutationCategory.OUTPUT`, the μ⁻ operator).
- A negative survivor is routed by the existing fates; one with no speaking obligation becomes a triage question, one per survivor
  (Rohan's ruling, 2026-12-05, as above). B gives the fate `acknowledged_free` (the lead's name), with no obligation and no test.
- The μ⁻ operators Wesker's `MU_MINUS_CATALOG` marks `partial` or `unsupported` are named residuals of every report whose standing was
  two-sign.
- `--from` takes the path of a Python file, not a module name: the text becomes the incumbent of `--module`, whose name differs from the
  earlier level's. A seeded incumbent is not taken through `run._adopt`: its votes, form moves and standing are not run until the first
  accepted candidate replaces it, and its bounds are measured by the existing `remeasure` rule.
- A level starts from the previous level's code whatever its exit code (the lead's decision, 2026-12-05, on Rohan's "Should work on prior
  states ... preserve earlier work while *changing* the spec"): the delivered `<out>/<module>.py` when the previous level exited 0, else the
  handed-back `<out>/<module>.handed_back.py` when that file exists, else no `--from`. This supersedes unit 11's step 2, which chained only
  after exit 0. The corpus's MANIFEST carries both candidate paths (`from_delivered`, `from_handed_back`), and RUN.md section 2 chooses between them.
- The acceptance of the phase is deterministic, in the manner of `tests/test_acceptance.py` (readings supplied, writer scripted, the
  rest real). A live run of the 4B is not a gate. The unit tests use synthetic contracts, not the corpus briefs.
- A premise with no span of the brief (one an answer added, so with no span) is shown in the repair question as its claim rendered by `proposal_expr.render_term`, then its id in brackets, and does not raise (the lead's decision, 2026-12-05). It supersedes unit 5's row "a premise with no span | its id alone". The wrapper of an applicability-`True` claim is dropped in the rendering (see the bullet on `not True` below).
- With a repair available, the run asks the repair question; at end of input it hands back "no answer" (the lead's decision, 2026-12-05). A collision with no repair stays the conflict ask, which run hands back with its text.
- A negative residual's `ask` carries `questions.triage_question` as its question, the first negative residual's; a positive residual carries no question and run asks it as `residual_question` (the lead's decision, 2026-12-05). Unit 8 handles the answer.
- Wherever a claim or a region is rendered for the person, an implication whose antecedent is `not True` is shown as its consequent (the body, or its negation for a forbidden premise), by one helper in `questions.py` (the lead's decision, 2026-12-05). A term is not simplified otherwise.
- An input condition that an answer made (the `p<n>.1` that "R never occurs" adds, unit 8) is not varied by operators: its region is exact by construction from the brief's own terms and the person has just chosen it, so it raises no question about calls (the lead's decision, 2026-12-05). Only answer-made input conditions are excluded; every other obligation keeps its rivals. `run._answer_condition` and `run._plan_rivals` carry it.
- Censors (Def 9.1 to 9.5) are an L8 item.

#### Modules

| Module | Concern | Tier | Built |
|---|---|---|---|
| `obligations.py` (`sign_at`, `claim`) | a premise's sign at an input, computed | Haiku | built |
| `partition.py` | the region table; with `separators.outcomes_at`; the partition in State, the episode and `run` | Sonnet | built |
| `terms.py`, `obligations.py` | `substitute_role`; the collision region R | Haiku | built |
| `op_repair.py` | the repair family: `yield_on_region`, `yield_nearest` and `exclude_region`; `State.repairs`; `separators.predict`; not registered | Haiku | built |
| `questions.py` | the repair question and the triage question | Haiku | built |
| `next_move.py` | a collision is asked or handed back; DOF⁰ is never asked; a negative residual is triaged | Haiku | built |
| `detective_adapter.py` | the two-sign standing, the perturbation key on each survivor, Wesker's μ⁻ catalog | Sonnet built |
| `run.py` | the answers to both questions; acceptance checks 1 and 2 | Haiku | built |
| `report.py` | the two-sign counts per unit; survivors by sign | Haiku | built |
| `cli.py`, `run.py`, `episode.py` | `build --from`; acceptance checks 3 and 5 | Haiku | built; check 5 is xfail on check 1's two runs (a pending question's probe has no partition region: unit 2) |
| the corpus's RUN.md and MANIFEST.json | the levels chained | Haiku | built |
| the documents | THESIS, SEMANTIC_COMPUTER, SEMANTIC_OPERATORS and these rows | Haiku | built |

The twelve rows are units 1 to 12, in the order of the approved list. A unit's commit marks its own row `built`. Unit 12 is built by the commits that wrote the four documents.

#### Order

Unit 2 needs 1; unit 3 needs 1 and 2; unit 4 needs 2 and 3; unit 5 needs 4; unit 6 needs 2, 4 and 5; unit 7 needs 6 (the `Residual.sign` field);
unit 8 needs 4 to 7; unit 9 needs 2 and 7; unit 10 needs L7 (its check 5 needs 2); unit 11 needs 10; unit 12 needs nothing. The units are
built one at a time, in the order 1, 2, ..., 11, which respects every dependency. The phase's acceptance tests go with the last code unit
each needs: checks 1 and 2 with unit 8, checks 3 and 5 with unit 10.

#### Unit 1: `obligations.sign_at`

Purpose. A premise's sign at an input is computed, not declared ("each premise's sign at an input computed, not declared").

Files. `uroboros/obligations.py`, `uroboros/separators.py` (`claim` delegates), `tests/test_obligations.py`; the three rows of Sign in The code table,
`codes.py` and `tests/test_codes.py` (count 97). Depends on. L1 (`evaluate.py`, `terms.py`).

Frozen interface (additions to `obligations.py`; pure).

```
claim(ob: Obligation) -> Term            # moved from separators.py unchanged; separators.claim now returns obligations.claim(ob)
sign_at(obligation: Obligation, probe: separators.Probe | None, domain: tuple[object, ...], assignment: dict[str, object] | None = None) -> str
    one of codes.codes_of("sign"): positive, negative, silent
sign_over(claim_term: Term, env: dict[str, object], outcomes: tuple[dict[str, object], ...]) -> str
    the same decision over joint outcomes: each outcome is a dict of the outcome roles' values (a history probe's result roles); sign_at is sign_over with {result: v} for each v in domain
```

`probe` is read only through `probe.assignment`; a caller that has no Probe passes `None` and the `assignment` dict (so `obligations.py` does not import `separators.py`, which imports it).

Algorithm of `sign_at`:

1. `env = dict(probe.assignment)` (or `assignment`). `claim_term = claim(obligation)`. `unbound = free_roles(claim_term) - env.keys()`. When `unbound` is empty, the code is `silent` when the claim evaluates to True at `env` and `negative` otherwise (an input-only claim that is False cuts every outcome). More than one unbound role is a ValueError ("a premise names more than one outcome role"); the one unbound role is the result role.
2. `allowed` = the members `v` of `domain` for which `evaluate.evaluate(claim_term, {**env, result: v})` is not `False` (a value for which the claim is True or Undefined is allowed, as the solver leaves an Undefined premise unconstrained). `evaluate.UNLISTED` is a member of `domain` like any other.
3. `len(allowed) == len(domain)`: `silent`. Else `len(allowed) == 1`: `positive`. Else (a proper subset of two or more, or none): `negative`.

`sign_over(claim_term, env, outcomes)` is steps 2 and 3 with `{**env, **outcome}` in place of `{**env, result: v}`, over `outcomes`; with `outcomes == ()` it is `silent`. `sign_at` computes its `domain` as `tuple({result: v} for v in domain)` and calls it.

The solver's own enumeration is not used: sign_at is pure and cheap, and it agrees with `separators`' allowed sets because the two evaluate the same claim over the same domain (the lead's decision).

Codes added. Sign: positive, negative, silent. Consumers. `partition.py` (unit 2).

Tests that must fail before the unit exists (`tests/test_obligations.py`; obligation on `def f(n: int) -> int`, probe `n=0`, domain `(-1, 0, 1, 2, UNLISTED)`):

| Obligation | Expected |
|---|---|
| required `result == n + 1` | `positive` |
| required `result >= 0` | `negative` (allows 0, 1, 2 and UNLISTED, not -1) |
| required `result in (1, 2)` | `negative` |
| forbidden `result == 1` | `negative` |
| required `result == n` with applicability `n > 100` | `silent` |
| permitted `result == 5` | `silent` |
| open `result > n` | `silent` |
| required `n >= 5` (input-only, False at `n=0`) | `negative` |
| required `result == n + 1` on a one-outcome domain `(1,)` | `silent` |
| a claim with two unbound roles | ValueError |
| `sign_over` on outcomes `({"a": 0, "b": 0}, {"a": 0, "b": 1}, {"a": 1, "b": 0}, {"a": 1, "b": 1})` | claim `a == b`: `negative`; claim `a == 0 and b == 1`: `positive`; claim `a >= 0`: `silent`; no outcomes: `silent` |
| `separators.claim(ob) == obligations.claim(ob)` for each of the above | True; every existing test of `tests/test_separators.py` passes |

#### Unit 2: `partition.py` (Sonnet)

Purpose. Per unit and probe, the allowed outcomes are propagated and each input is classed DOF⁺, DOF⁻, open, DOF⁰ or collision; the partition is carried in the State, so in the episode, and assembled in `run`.

Files. `uroboros/partition.py`, `uroboros/separators.py` (two public additions; its existing behaviour does not change), `uroboros/state.py`, `uroboros/run.py`,
`tests/test_partition.py`, `tests/test_separators.py`, `tests/test_state.py`, `tests/test_report.py`, `tests/test_next_move.py`, `tests/test_episode.py`; the six rows of Partition
in The code table, `codes.py`, `tests/test_codes.py` (count 103). Depends on. Unit 1; L4.

Frozen interface.

```
# separators.py, added:
ProbeOutcome(probe: Probe, domain: tuple[object, ...], allowed: tuple[object, ...], signs: tuple[tuple[str, str], ...],
             deciding: tuple[str, ...], undecided: str)   # frozen
    domain: an expression probe: the return role's domain at the probe (the planner's: named values, computed values, fresh values, and UNLISTED when open).
            A history probe: the joint outcomes, each a tuple of (role key, value) pairs in sorted key order
    allowed: the members of domain the unit's confirmed obligations do not refute
    signs: (obligation id, obligations.sign_at / sign_over code) for each premise, in obligation order
    deciding: the deciding ids of the first "inconsistent" Decision when allowed is empty, else ()
    undecided: "" or the first solver code among bounded, unsupported_query, out_of_scope that any of this probe's queries returned
result_role(brief: Brief, path: tuple[str, ...]) -> tuple[str, str] | None
    the first role of roles_for(brief.declarations, path) that is not a declared parameter's name, as (name, sort); _Expression.__init__ calls it
outcomes_at(obligations: tuple, generated: tuple[Generated, ...], brief: Brief, ceiling: int) -> tuple[ProbeOutcome, ...]

# partition.py:
SOURCE = "partition"
Region(probe: Probe, code: str, allowed: tuple[object, ...], domain: tuple[object, ...], signs: tuple[tuple[str, str], ...],
       deciding: tuple[str, ...], rival_ids: tuple[str, ...], detail: str)     # frozen; code in codes.codes_of("partition"), else ValueError
    signs: the ProbeOutcome's, unchanged
Group(ids: tuple[str, ...], regions: tuple[Region, ...])                        # frozen: one collision and its probes
Partition(regions: tuple[Region, ...], collisions: tuple[Group, ...])           # frozen
partition(outcomes: tuple[separators.ProbeOutcome, ...], plan: separators.Plan, resolutions: tuple[resolvers.Resolution, ...]) -> Partition
```

Algorithm of `separators.outcomes_at` (the lead's decision throughout). For each `(key, entries)` of `_groups(obligations, generated)` (skip `key is None`), `unit = _build(brief, obligations, entries, ceiling)` (skip a `str`); `probes, _cut, _why = _enumerate(unit, ceiling)`.

An expression unit (key `("expression",) + path`):

1. Skip the unit when `unit.output is None` (no return role, no outcome to class). Drop the probes whose index is in `_excluded(unit, probes, "")` (outside the declared inputs).
2. For each remaining probe: `domains = unit._domains(dict(probe.assignment), (unit.target_set,))`; `domain = unit._decided((), domains)[0]`; `(allowed, code, deciding) = unit._decided(unit.target_set, domains)`.
   `_decided(premises, domains)` is the loop of `_Expression._allowed` returning the triple (the allowed outcomes; the first solver code among bounded, unsupported_query and out_of_scope that any `solver.decide` call returned, "" when none; the `deciding` ids of the first `inconsistent` Decision any call returned, () when none); `_allowed` becomes `self._decided(premises, domains)[0]`.
3. `signs = tuple((ob.id, obligations.sign_at(ob, probe, domain)) for ob in premises)`, `premises` being the required or forbidden known or interpolated obligations of `unit.target_set` that are not `obligations.is_precondition(ob, input names)`.
4. `ProbeOutcome(probe, domain, allowed, signs, deciding if allowed == () else (), code)`.

A history unit (key `("history", id)`; one HistoryObligation, its own premise, no preconditions; the planner computes a `Prediction` of its expectations per probe, and this is the allowed set those expectations describe over the result roles):

5. For each probe: `domains = unit._domains(dict(probe.assignment), (unit.target,))`. `roles` = the keys of `domains` that are not probe inputs, in sorted order. If any has an empty domain (no sort) the probe's `undecided` is `"unsupported_query"` with `domain = allowed = ()`. If `prod(len(domains[k].values) + (0 if domains[k].closed else 1) for k in roles) > ceiling`, `undecided = "bounded"`, `domain = allowed = ()`. With `roles == ()` the one outcome is the empty assignment.
6. `outcomes` = the product of the roles' domain values (and `evaluate.UNLISTED` for an open domain), each a dict; `domain = tuple(tuple(sorted(o.items())) for o in outcomes)` (keys are strings, so the sort is by key). `claim_term = obligations.claim(unit._as_obligation(unit.target))`; `allowed` = the members of `domain` whose outcome has `evaluate.evaluate(claim_term, {**dict(probe.assignment), **o})` not `False`.
7. `signs = ((unit.target.id, obligations.sign_over(claim_term, dict(probe.assignment), outcomes)),)`. `deciding = (unit.target.id,)` when `allowed == ()`, else `()`. `undecided` as in step 5.
8. Raise expectations are fixed by the obligation and are compared by the planner outside the solver; they add no outcome dimension, so a history with one is classed on its return roles (the lead's decision).

Return the `ProbeOutcome`s of all units, in group order and then probe order.

Algorithm of `partition.partition`:

1. `pending` = the rival ids of the resolutions with code `pending_teacher`. `differing` = a dict from `separators.probe_key(probe)` to the rival ids, in plan order, of each separation of `plan.separations` with code `separating` and a rival id in `pending`, for each probe of that separation.
2. For each outcome, in order: `signs = outcome.signs`; `rival_ids = tuple(differing.get(probe_key(outcome.probe), ()))`.
3. The code is the first that holds: `undecided != ""`: `bounded`; `allowed == ()`: `collision`; `len(allowed) == 1 and len(domain) >= 2`: `dof_plus`; `rival_ids != ()`: `open`; `len(allowed) < len(domain)`: `dof_minus`; else `dof_zero`.
4. `deciding`: `outcome.deciding` for `collision`, `()` for `bounded`, else the ids of the signs that are not `silent`, in order. `detail`: `bounded`: `outcome.undecided`; else `f"{len(allowed)} of {len(domain)} outcomes allowed"`.
5. `collisions`: the `collision` regions grouped by `frozenset(region.deciding)` (the solver's minimal deciding set is not guaranteed to come in one order, or to be the same choice, at every probe, so the same ids are one collision), in order of first appearance; each Group's `ids` is the first region's `deciding` and its `regions` are in region order. "The group's order" (here, in SEMANTIC_COMPUTER and in SEMANTIC_OPERATORS) is the order of the obligations in the State, not the solver's.

Change in `run.assemble`, after `resolutions`: `key = (obligations, generated, ceiling)`; `outs = run.outcomed[1]` when `run.outcomed` is not None and its key equals `key`, else `separators.outcomes_at(...)` stored as `run.outcomed = (key, outs)` (`Run` gains `outcomed: tuple[Any, Any] | None = None`); `State(..., partition=partition.partition(outs, plan, resolutions))`.
`State` gains `partition: Partition` at the end, with no default. Every site that builds a State gives it: `uroboros/run.py` (`assemble`) and the helper dicts `state(**overrides)` of `tests/test_report.py`, `tests/test_state.py` (which asserts `len(dataclasses.fields(State)) == 28`: it becomes 29) and `tests/test_next_move.py`, each `partition=Partition((), ())`. The episode's encoder is generic over dataclasses, so no case of its own is needed.

Codes added. Partition: dof_plus, dof_minus, open, dof_zero, collision, bounded. Consumers. `op_repair.py` (unit 4), `next_move.py` (unit 6), `report.py` (unit 9), the episode.

Tests that must fail before the unit exists. Each builds its own contract with `brief.read_brief(text, module, declarations)` and obligations as in `tests/operator_fixtures.py`, with `rivals.generate`, `separators.plan`, `rival_state.states`, `resolvers.resolve`.

| Test | Contract | Expected |
|---|---|---|
| pinned | `def f(n: int) -> int`, required `result == n + 1` | at `n=0`: `dof_plus`, `allowed == (1,)`, signs `(("o1", "positive"),)` |
| fenced | required `result in (1, 2)` | a region `dof_minus`, allowed a proper subset of its domain with at least two outcomes, sign `negative` |
| collision | `a1` required `result == n - 5`, `a2` required `result >= 0` | at `n=0`: `collision`, `allowed == ()`, `set(deciding) == {"a1", "a2"}`; `Partition.collisions` has one Group |
| free | required `result == n` with applicability `n > 100` | at `n=0`: `dof_zero`, sign `silent` |
| open | open `result > n` | at least one region `open` with `rival_ids` not empty, and no region with empty `rival_ids` is `open` |
| bounded, by hand | a `ProbeOutcome` with `undecided="bounded"`, `allowed=(1,)`, `domain=(0, 1, 2)` | `bounded` (never `dof_plus`), `deciding == ()` |
| bounded, by the solver | the `pinned` contract with `ceiling=1` | every outcome has `undecided == "bounded"`; none is `dof_zero` |
| a one-outcome domain, by hand | `domain=(5,)`, `allowed=(5,)` | `dof_zero`, never `dof_plus` |
| preconditions skip probes | `a1` plus required `n >= 10` | no region at a probe with `n < 10` |
| no return role | `def g(n: int): ...`, required `n >= 0` | no region |
| a history, pinned | the Ledger history of `tests/test_acceptance.py` (post 5 to ann, then `balance` returns 5), grounded at `amount=5` | at least one region is `dof_plus` with exactly one allowed outcome, in which the `balance` result role is 5; its sign is `positive`; `Region.probe.kind == "history"` |
| a history, silent | a history obligation whose sign is open | `dof_zero` at each probe, signs `silent`; `open` where a rival is pending |
| a history that contradicts itself | asserts `r == 1` and `r == 2` on one result role | `allowed == ()`, `collision`, `deciding == (its id,)`, and `Partition.collisions` has a Group for it; no Repair is made for it |
| a history with an unnamed sort | a result role with no declared sort | `undecided == "unsupported_query"`, region `bounded`, detail `unsupported_query` |
| a history over the ceiling | outcome space larger than `ceiling` | region `bounded`, never `dof_zero` |
| one collision from two orders | regions whose `deciding` are `("a1", "a2")` and `("a2", "a1")` | one Group; two different sets: two Groups, in first-appearance order |
| the State | `state.partition` of a real run (`cli.main`, `--no-detective`) | non-empty for a unit with generated rivals; every `Region.probe` a `separators.Probe`; `len(fields(State)) == 29` |
| the episode | a real run with a collision, readings supplied | the State encodes and decodes equal (`UNLISTED` included); `episode.load_state` gives the same fields |
| the cache | assembling twice with unchanged inputs | `separators.outcomes_at` is called once |
| consistency | each probe of `state.plan.empty_target` | has a `collision` region with the same ids |
| `separators` unchanged | every existing test of `tests/test_separators.py` | passes; `result_role` equals what `_Expression.output` was |

#### Unit 3: `terms.substitute_role` and the collision region

Purpose. "The collision region predicate R": R = not other[result := e], by substitution.

Files. `uroboros/terms.py`, `uroboros/obligations.py`, `tests/test_terms.py`, `tests/test_obligations.py`. Depends on. Units 1 and 2.

Frozen interface.

```
terms.substitute_role(term: Term, role: str, replacement: Term) -> Term          # = substitute(term, {role: replacement}); the approved list's substitute(term, role, replacement)
obligations.Collision(pin: Obligation, members: tuple[Obligation, ...], result: Role, x: Term, r: Term, nearest: Term | None)      # frozen
obligations.collision_region(members: tuple[Obligation, ...], inputs: tuple[str, ...], result: Role, witness: dict[str, object]) -> Collision | None
```

Algorithm of `collision_region` (the lead's decision, under the approved reading "when a premise in the deciding group is `result == e`, R = not other[result := e] by substitution"; `members` is the group in the order of the obligations):

1. None unless `len(members) >= 2`.
2. The pinning premise `pin`: the first member with `sign == "required"`, status known or interpolated, and `body == Op("eq", (result, e))` or `Op("eq", (e, result))`, where `free_roles(e) <= set(inputs)` and `at_events(e)` is empty. None when there is none.
3. `others` = the members other than `pin`; each claim is `terms.substitute_role(claim(member), result.name, e)`; `x` is the single claim when there is one, else `Op("and", claims)` in the order of `others`.
4. `free_roles(x) <= set(inputs)`, else None.
5. `r = Op("not", (x,))`.
6. `evaluate.evaluate(r, witness) is True`, else None (the witness lies in R).
7. `nearest` (the minimal yield's value, the lead's construction of Rohan's "nearest allowed value", 2026-12-05; None unless every condition holds): `len(others) == 1`; the other, `o`, has sign `required`, status known or interpolated and `o.applicability == Lit(True)` (a bound that does not always apply would make `max(e, c)` wrong off R); its body is `Op(op, (result, c))`, or `Op(op, (c, result))` read with `op` reversed (`ge` with `le`, `gt` with `lt`), for `op` in `ge`, `le`, `gt`, `lt`, with `free_roles(c) <= set(inputs)` and `at_events(c)` empty; and `result.sort` is `int` or `float` for `ge` and `le`, `int` only for `gt` and `lt` (a strict bound on a float has no nearest value). Then: `ge`: `Op("max", (e, c))`; `le`: `Op("min", (e, c))`; `gt`: `Op("max", (e, Op("add", (c, Lit(1)))))`; `lt`: `Op("min", (e, Op("sub", (c, Lit(1)))))`. On R the value is `c` (or `c` plus or minus the integer step), off R it is `e`, so `result == nearest` is the pin with its value projected onto what the other allows.
8. `Collision(pin, members, result, x, r, nearest)`.

Codes added. None. Consumers. `op_repair.py` (unit 4).

Tests that must fail before the unit exists, on `a1` (required `result == n - 5`) and `a2` (required `result >= 0`), module `m`, function `f`, witness `{"n": 0}`:

| Test | Expected |
|---|---|
| `substitute_role(Op("add", (Role("r","int"), Lit(1))), "r", Lit(7))` | `Op("add", (Lit(7), Lit(1)))`; equals `substitute(term, {"r": Lit(7)})`; an `AtEvent` of that role and a non-Role replacement is ValueError, as `substitute` |
| the condition | `pin.id == "a1"`; `x == Op("or", (Op("not", (Lit(True),)), Op("ge", (Op("sub", (Role("n", "int"), Lit(5))), Lit(0)))))`; `r == Op("not", (x,))`; `evaluate(r, {"n": 0}) is True`; `evaluate(r, {"n": 9}) is False` |
| `result >= 0` and `result <= -1` | None (no pinning premise) |
| a body `result == result + 1` | None (`e` reads the result role) |
| one member | None |
| a forbidden pin | None |
| `e == result` the other way round | the same condition |
| witness `{"n": 9}` | None (the witness is not in R) |
| three members (`a1`, `a2`, `a3` required `result <= 3`) | `x == Op("and", (claim a2 with the result replaced, claim a3 with the result replaced))`; `nearest is None` |
| `nearest`, `a2` required `result >= 0` | `Op("max", (e, Lit(0)))` with `e = Op("sub", (Role("n", "int"), Lit(5)))` |
| `nearest`, `a2` required `result <= 3` | `Op("min", (e, Lit(3)))` |
| `nearest`, `a2` required `result > 0` (int) | `Op("max", (e, Op("add", (Lit(0), Lit(1)))))`; `result < 4`: `Op("min", (e, Op("sub", (Lit(4), Lit(1)))))` |
| `nearest`, `a2` required `0 <= result` | `Op("max", (e, Lit(0)))` |
| `nearest`, a strict bound on a float result | None |
| `nearest`, `a2` with applicability `n > 0`; or body `result in (1, 2)`; or `c` reading the result | None |

#### Unit 4: `op_repair.py`

Purpose. "op_repair generates one rival per premise 'this premise yields on R' and one 'R never occurs' (a precondition), separated by one question at a witness in R"; and, by Rohan's 2026-12-05 ruling ("Agreed, both as rivals to test against the encoded spec"), two yields for a yielding premise: the full yield and the minimal yield.

Files. `uroboros/op_repair.py`, `uroboros/separators.py` (one public addition), `uroboros/state.py`, `uroboros/run.py`, `tests/test_op_repair.py`, `tests/test_separators.py`, and the State helper sites of unit 2 (State becomes 30 fields). Depends on. Units 2 and 3, `operators.py`. The module is not registered in `rivals.py` (`rivals.registry()` still has 33 operators), as `op_point.py` is not.

Frozen interface.

```
# separators.py, added:
predict(readings: tuple[tuple[Obligation, ...], ...], probe: Probe, brief: Brief, ceiling: int) -> tuple[Prediction, ...]
    one Prediction per premise set, all under ONE domain: unit = _Expression(brief, declared, readings[0], rivals, ceiling) where declared is the callable of probe.unit
    and rivals is every obligation of the other readings not in readings[0] (one pool of named values, so one domain);
    domains = unit._domains(dict(probe.assignment), readings); the result is tuple(unit._prediction(r, domains) for r in readings)

# op_repair.py:
YIELD = "yield_on_region"; NEAREST = "yield_nearest"; EXCLUDE = "exclude_region"; FAMILY = "repair"
OPERATORS: tuple[operators.Operator, operators.Operator, operators.Operator]     # apply(obligation, roles) gives one "inapplicable" Generated: "repair rivals come from collisions (op_repair.repair_rivals), not from an obligation alone"
Repair(group: tuple[str, ...], pin: str, region: Term, requirement: Term, witness: separators.Probe, kappa: int,
       rivals: tuple[operators.Generated, ...], predictions: tuple[separators.Prediction, ...])     # frozen
    region is R, requirement is X; rivals are, for each member in group order, its full yield and, for the pin when `cond.nearest` is not None, its minimal yield straight after, and then the exclude rival; predictions[0] is the brief as written at the witness, predictions[1 + i] is rivals[i]'s
repair_rivals(obligations: tuple, collisions: tuple[partition.Group, ...], brief: Brief, ceiling: int) -> tuple[Repair, ...]
```

The exact table of the two operators is SEMANTIC_OPERATORS, The repair family and its realization rows.

Algorithm of `repair_rivals`, for each `Group` of `collisions`, in order:

1. `members` = the `Obligation`s of `obligations` whose id is in `group.ids`, in the order of `obligations`; skip the group unless `len(members) == len(group.ids)` and all share one `scope.unit.path`. `name, sort = separators.result_role(brief, path)` (None skips), `inputs` = the declared parameter names of `path`, `witness = group.regions[0].probe`.
2. `cond = obligations.collision_region(members, inputs, Role(name, sort), dict(witness.assignment))`; skip the group when None.
3. `site = f"region/{cond.pin.id}"`. For `n`, `member` in `enumerate(cond.members, start=1)`: `applicability = cond.x` when `member.applicability == Lit(True)`, else `Op("and", (member.applicability, cond.x))`; `varied = dataclasses.replace(member, id=f"{member.id}~{n}", applicability=applicability)`; the rival is `Rival(f"{YIELD}:{member.id}:{site}:{n}", YIELD, FAMILY, member.id, site, varied, ("return",), f"{member.id} yields on the region where {render_term(cond.r)}")` in a `Generated("generated", YIELD, member.id, rival, "")` (the full yield). When `member` is `cond.pin` and `cond.nearest is not None`, the next rival, with the next `n`, is the minimal yield: `varied = dataclasses.replace(member, id=f"{member.id}~{n}", body=Op("eq", (cond.result, cond.nearest)))` (applicability unchanged), `Rival(f"{NEAREST}:{member.id}:{site}:{n}", NEAREST, FAMILY, member.id, site, varied, ("return",), f"{member.id} gives way to the nearest allowed value where {render_term(cond.r)}")`, in a `Generated("generated", NEAREST, member.id, rival, "")`. `n` runs through the rivals in the order emitted.
4. The exclude rival, with the next `n`: `Obligation(f"{cond.pin.id}~{n}", "required", cond.x, cond.pin.scope, cond.pin.status, cond.pin.provenance)`; `Rival(f"{EXCLUDE}:{cond.pin.id}:{site}:{n}", EXCLUDE, FAMILY, cond.pin.id, site, that, ("return",), f"{render_term(cond.r)} never occurs")` in a `Generated("generated", EXCLUDE, cond.pin.id, rival, "")`.
5. `base` = every `Obligation` of `obligations` with status known or interpolated and the scope unit path of the pin. The readings: `base`; for each full or minimal yield rival, `base` with that member replaced (by id) by `varied`; and `base + (the exclude obligation,)`. `predictions = separators.predict(readings, witness, brief, ceiling)`.
6. `Repair(tuple(m.id for m in cond.members), cond.pin.id, cond.r, cond.x, witness, len(group.regions), rivals, predictions)`: `Repair.group` is in the order of the obligations.

`State` gains `repairs: tuple[Repair, ...]` after `partition`, with no default; `run.assemble` sets `repairs=op_repair.repair_rivals(obligations, partition.collisions, run.brief, ceiling)`; the helper dicts of the tests give `repairs=()`.

Codes added. None (the rivals are the Operator generator's `generated`). Consumers. `questions.py` (unit 5), `next_move.py` (unit 6), `run.py` (unit 8).

Tests that must fail before the unit exists, on unit 3's contract:

| Test | Expected |
|---|---|
| one Repair | `group == ("a1", "a2")`, `pin == "a1"`, `kappa == len(group.regions)`, `witness` the first collision probe, four rivals in the order a1 full, a1 minimal, a2 full, exclude |
| the full yield on `a1` | `rival.rival.id == "a1~1"`, applicability `x`, body unchanged; `rival.id == "yield_on_region:a1:region/a1:1"` |
| the minimal yield on `a1` | `rival.rival.id == "a1~2"`, applicability unchanged, body `Op("eq", (Role("result","int"), Op("max", (e, Lit(0)))))`; `rival.id == "yield_nearest:a1:region/a1:2"` |
| the full yield on `a2` | `rival.rival.id == "a2~3"`, applicability `x`; no minimal yield for `a2` |
| the exclude rival | `Obligation` id `"a1~4"`, required, body `x`, applicability `Lit(True)`, status of `a1` |
| predictions at `n=0` | `[0].kind == "allows_nothing"`; `a1` full: kind `allows`, `-5` not in `allowed`, every nonnegative value of the domain in it; `a1` minimal: `allowed == (0,)`; `a2` full: `allowed == (-5,)`; exclude: `allows_nothing` |
| no minimal yield | with `a2` required `result in (1, 2)`: three rivals, none named `yield_nearest` |
| a pre-existing applicability | `a1` with applicability `n > 0` gives `and(n > 0, x)` |
| no pinning premise | the list is empty |
| not registered | `len(rivals.registry()) == 33`; each of the three `OPERATORS` `apply(...)` gives one `inapplicable` |
| not planned | the module never calls `separators.plan` |
| the State | `state.repairs` of a real run with a collision has one Repair; `len(fields(State)) == 30`; the episode round trip holds |

#### Unit 5: `questions.py`, the repair question and the triage question

Purpose. The collision's one question at a witness in R, and "A: only y; B: y' is also acceptable".

Files. `uroboros/questions.py`, `tests/test_questions.py`. Depends on. Unit 4.

Frozen interface (additions).

```
repair_question(repair: op_repair.Repair, brief: Brief, obligations: tuple) -> Question
triage_question(residual: detective_adapter.Residual, brief: Brief) -> Question
```

Algorithm of `repair_question`.

1. `probe = repair.witness`, `kappa = repair.kappa`, `calls = calls_text(probe, None, brief)`, `observed = ""`.
2. `premise_text(id)`: the span text of the obligation of that id (the `brief.spans` entry with `(start, end) == obligation.provenance.span`) in double quotes followed by ` [id]`; the id alone when it has no span.
3. Reading A: `Reading("A", f"the brief as written, {', '.join(premise_text(i) for i in repair.group)}, allows no outcome for these calls")`.
4. Letters `B`, `C`, ... in the order of `repair.rivals`. A `yield_on_region` rival: `Reading(letter, f"{premise_text(rival.obligation_id)} does not apply where {render_term(repair.region)}; {outcome}")`, `outcome` being `"any value the other sentences allow (the writer chooses)"` when its prediction `repair.predictions[1 + i]` allows more than one outcome, else `_prediction_text` of it. A `yield_nearest` rival: `Reading(letter, f"{premise_text(rival.obligation_id)} gives way to the nearest value the other sentences allow where {render_term(repair.region)}; {_prediction_text(repair.predictions[1 + i])}")`. The `exclude_region` rival: `Reading(letter, f"{render_term(repair.requirement)} always holds, so these calls are never made")`.
5. `rival_ids = tuple(g.rival.id for g in repair.rivals)`; `letters = tuple((letter, (rival id,)))` in the same order.
6. `Question(probe, kappa, calls, observed, readings, rival_ids, letters)`. `render` is unchanged.

`triage_question(residual, brief)`: `Question(residual.probe, 1, calls_text(residual.probe, None, brief), "", (Reading("A", f"only {residual.original}"), Reading("B", f"{residual.mutant} is also acceptable")), (), (("B", ()),))`. It does not read the residual's sign: the caller routes.

`answers_for` is used for neither: a repair question's `rival_ids` are repair rivals, which are not resolver rivals, and a triage question has none.

Codes added. None. Consumers. `next_move.py` (unit 6), `run.py` (unit 8).

Tests that must fail before the unit exists, on unit 4's contract (spans "A is n minus five." for `a1`, "A is never negative." for `a2`):

| Test | Expected |
|---|---|
| `render(repair_question(...))` | the calls `m.f(n=0)`; `A: the brief as written, "A is n minus five." [a1], "A is never negative." [a2], allows no outcome for these calls`; a `B:` line for `a1` yielding fully, ending `any value the other sentences allow (the writer chooses)`; a `C:` line for `a1` giving way to the nearest value, ending `returns 0`; a `D:` line for `a2` yielding, ending `returns -5`; an `E:` line `... always holds, so these calls are never made`; `Which do you want: A, B, C, D or E?` |
| `letters`, `rival_ids`, `kappa` | `letters == (("B", (id1,)), ("C", (id2,)), ("D", (id3,)), ("E", (id4,)))`; `kappa == repair.kappa` |
| a premise with no span | its id alone in the readings |
| `render(triage_question(...))` | the calls, `A: only 15`, `B: None is also acceptable` (original `15`, mutant `None`), `Which do you want: A or B?` |
| `residual_question` | unchanged |

#### Unit 6: `next_move.py`, the collision is asked and the negative residual is triaged

Purpose. A collision routes to `ask` (the repair question) or to `hand_back`; DOF⁰ is never asked; a negative residual routes to the triage question.

Files. `uroboros/next_move.py`, `uroboros/detective_adapter.py` (one field), `tests/test_next_move.py`, `tests/test_detective_adapter.py`. Depends on. Units 2, 4 and 5.

Frozen interface. A new rule `_ask_repair(state) -> Verdict`; `_ask` tries its rules in this order: `_ask_repair`, `_ask_conflict`, `_ask_ruled_out`, `_ask_residual`, `_ask_unread`, `_ask_abstained`, `_ask_question`. `detective_adapter.Residual` gains `sign: str = "positive"` (a field with a default; unit 7 fills it).

Algorithm.

1. `_ask_repair`: with `state.repairs == ()`, `_no("no collision has a repair: no pinning premise names one")`. Else `repair = state.repairs[0]`; `question = questions.repair_question(repair, state.brief, state.obligations)`; `_yes(_move(ASK, (("partition", "collision"),), question=question, spans=_spans_of(state, repair.group)))`.
2. A collision with no repair stays `_ask_conflict`, unchanged: the existing ask with no question, which `run` hands back. That is the `hand_back` route of the table.
3. DOF⁰ is never asked: no rule reads a `dof_zero` region, and `_ask_question` takes only `state.pending_questions`, which are the questions of pending rivals (a `dof_zero` region has none by the region table). A test pins it.
4. `_residual_text(residual)`: for `residual.sign == "negative"`, `f"no obligation speaks at {_probe_text(residual.probe)}: the original gives {residual.original}, a perturbed output gives {residual.mutant}"`; the positive text is unchanged. The warrant stays `(codes.DETECTIVE_PASSTHROUGH, meaning)`.
5. `_named_residuals(state)` gains, after the existing items, `f"partition: bounded at {_probe_text(region.probe)} ({region.detail})"` for each region of `state.partition.regions` with code `bounded`. It does not block `deliver`.

Codes added. None. Consumers. `run.py` (unit 8).

Tests that must fail before the unit exists:

| Test | Expected |
|---|---|
| a State with one `Repair` and the matching `plan.empty_target` | `ask`, warrant `(("partition", "collision"),)`, `move.question.rival_ids` the repair's; no `hand_back` |
| a collision and no repair | `ask`, `("solver", "inconsistent")`, the conflict text, as today |
| two Repairs | the first |
| a State whose partition has only `dof_zero` regions and no pending question | no `ask` |
| a negative residual | `_residual_text` names "a perturbed output"; a positive one is unchanged |
| a `bounded` region | named in the residuals of a `hand_back`; `deliver` is not blocked by it |
| `considered(state)` | the same rules in the same order; the eligibility reason of `ask` with a repair names `partition collision` |
| `Residual(..., probe, "1", "2")` | `sign == "positive"` |

#### Unit 7: `detective_adapter.py`, the two-sign standing (Sonnet)

Purpose. "Two-sign converge, the perturbation key on each survivor."

Files. `uroboros/detective_adapter.py`, `tests/test_detective_adapter.py`. Depends on. L5's adapter and unit 6's `Residual.sign`. Reads, at run time only, Detective's public `converge(..., two_sign=...)` (`Detective/converge.py`; the flag the CLI's `--two-sign` sets through `UniverseOptions(two_sign=...)`) and Wesker's `Wesker.mu_minus.MU_MINUS_CATALOG` (`MuMinusOperator(key, family, form, status, modes, note)`).

Frozen interface (additions; every existing name and call keeps working).

```
NEGATIVE_CATEGORY = "OUTPUT"                  # Wesker's MutationCategory.OUTPUT.value: the mu-minus operator's category
sign_of(category: str) -> str                 # "negative" iff category == NEGATIVE_CATEGORY, else "positive"
standing(source, module, test_source, functions, *, deadline, parent=None, two_sign: bool = True, run=subprocess.run)
Standing(function, exit_code, exit_meaning, causes, survivors, detail, unbuilt: tuple[tuple[str, str], ...] = ())
Survivor(mutant_id, category, diff, witness_args, original, mutant, perturbation: str = "")
Residual(function, probe, original, mutant, sign: str = "positive")      # sign exists from unit 6
FATES = (..., "resolved_by_person", "acknowledged_free")
```

Algorithm.

1. `CONVERGE_SCRIPT` calls `converge(plan["file"], plan["function"], plan["root"], write_dir=None, deadline_s=plan["deadline"], two_sign=plan["two_sign"])`.
2. In the same try block it imports `from Wesker.mu_minus import MU_MINUS_CATALOG` and puts `out["unbuilt"] = [[op.key, f"{op.status}: {op.note}"] for op in MU_MINUS_CATALOG if op.status in ("partial", "unsupported")]` and `out["catalog"] = [[op.key, list(op.modes)] for op in MU_MINUS_CATALOG]`, so a failed import is the existing `error` path.
3. `standing` puts `"two_sign": two_sign` in each plan; `_standing_from` reads `payload.get("unbuilt", [])` into `Standing.unbuilt` as tuples of two strings.
4. The perturbation key (the lead's decision, 2026-12-05, after the live standing): `CONVERGE_SCRIPT` wraps `Detective.engine.generate_mutants` in its own process to map each generated mutant's `mutant_id` to Wesker's `Mutant.dimension` (`OUTPUT:<mode>:<line>`), and each verdict carries that `dimension`. For a verdict whose category is `OUTPUT`, `Survivor.perturbation` is the key of the first catalog entry whose `modes` contains `OUTPUT:<mode>` for the dimension's mode, Form A and Form B alike; `None` where no mapping exists (never `""`: absence is not emptiness), also for a non-`OUTPUT` verdict. The sign never depends on it: it is `sign_of(category)`.
5. `grounded` builds each `Residual` with `sign=sign_of(survivor.category)`. Its routing of every survivor is otherwise unchanged: the fates `grounded_probe`, `question`, `outside_inputs`, `no_witness` and `witness_inexpressible` apply to a negative survivor exactly as to a positive one.
6. `acknowledged_free` is the run's (unit 8), like `resolved_by_person`.

Codes added. None (Detective's codes are carried unchanged; `acknowledged_free` is a fate value). Consumers. `run.py` (unit 8), `report.py` (unit 9).

Tests that must fail before the unit exists (the fake `run` of `tests/test_detective_adapter.py` captures argv):

| Test | Expected |
|---|---|
| the plan JSON of a standing with no argument | `"two_sign": true`; with `two_sign=False`, false |
| `ast.parse(CONVERGE_SCRIPT)` | parses; contains `two_sign=plan["two_sign"]` and `MU_MINUS_CATALOG` |
| a payload with `"unbuilt": [["stale", "built: x"]]` | `Standing.unbuilt == (("stale", "built: x"),)`; without the key, `()` |
| `sign_of("OUTPUT")`, `("VALUE")`, `("")` | `"negative"`, `"positive"`, `"positive"` |
| a payload verdict of category `OUTPUT`, `mutant_id` containing `return_none`, catalog `[["none", ["OUTPUT:return_none"]]]` | `perturbation == "none"`; a verdict with no matching mode: `""`; a `VALUE` verdict: `""` |
| a survivor of category `OUTPUT` at a witness no obligation speaks for | one `Residual` with `sign == "negative"` and a `Fate` of fate `question` |
| a survivor of category `VALUE` at the same witness | `sign == "positive"`; the existing tests pass unchanged |
| a survivor of category `OUTPUT` with an obligation speaking at the witness | fate `grounded_probe`, a probe, no residual |
| `Fate(..., "acknowledged_free", ...)` | valid; `"bogus"` still a ValueError |
| the live standing (`UROBOROS_LIVE_DETECTIVE`) | skipped unless set; with it, the survivors' `perturbation` and `mutant_id` are printed into the failure message when a `OUTPUT` survivor has `perturbation == ""`, so the match rule is corrected from fact |

The fakes of other test files that define `standing(source, module, test_source, functions, *, deadline)` are instruments given to `run.Instruments`, and `run._stand` does not pass `two_sign`, so they need no change.

#### Unit 8: `run.py`, the answers (and checks 1 and 2 of the phase's acceptance)

Purpose. "The chosen edit becomes a known obligation with its authority"; B of the triage is acknowledged free and never a pin.

Files. `uroboros/run.py`, `tests/test_two_sign_answers.py` (using `build` and `reading` of `tests/test_acceptance.py`), `tests/test_two_sign_acceptance.py` (created here, with acceptance checks 1 and 2). Depends on. Units 4, 5, 6 and 7.

Algorithm.

1. `_ask` branches first on `current.repairs`: `repair = next((r for r in current.repairs if tuple(g.rival.id for g in r.rivals) == move.question.rival_ids), None)` when `move.question` is not None; with a repair it calls `_ask_repair(run, current, move, repair)`.
2. `_ask_repair`: as the existing question path: `text = questions.render(question)`, the `asked` digest guard (a question already answered with the same words hands back), the `question` log entry (`rival_ids` the repair's), `_letter`, `_took_person`. Letter `A`: `Finish(HANDED_BACK, f"the person kept the brief as written, which allows no outcome for: {question.calls}", current)`, the `answer` logged with choice `target`. Another letter: `run.answer_log.append((first line of the text, question.rival_ids, letter, "chosen", authority))`, the `answer` logged with choice `chosen`, then `_settle_repair`.
3. `_settle_repair(run, repair, letter)`: `rival = repair.rivals[ord(letter) - ord("B")].rival`. For `yield_on_region` and `yield_nearest` alike: `original` is the obligation of `rival.obligation_id` among the current obligations; `run.replaced[rival.obligation_id] = dataclasses.replace(rival.rival, id=rival.obligation_id, status="known", provenance=Provenance(run.options.authority, original.provenance.span))`. For `exclude_region`: `run.added.append(dataclasses.replace(rival.rival, id=f"p{len(run.added) + 1}.1", status="known", provenance=Provenance(run.options.authority, None)))`.
4. The triage: `_ask_residual` builds `questions.triage_question(residual, run.brief)` when `residual.sign == "negative"`, else `questions.residual_question`. In `_take_residual_answer`, for a negative residual and letter `B`, the literal evaluation of the chosen outcome is skipped, `_acknowledge_free(run, residual)` is called and no obligation is added; letter `A` takes the existing path (chosen = the original). The `answer` entry and the `answer_log` row are as today, with choice `residual.mutant` for B.
5. `_acknowledge_free(run, residual)`: as `_resolve_by_person` but with `Fate(residual.function, "", "", residual.probe.assignment, "acknowledged_free", None)`; the residual leaves `run.residuals`; and `_mark_resolved` replaces a survivor with `fate=fate.fate` (each resolved Fate keeps its own fate), not always `resolved_by_person`.

Codes added. None. Consumers. The run record, the report, the episode.

Tests that must fail before the unit exists (`tests/test_two_sign_answers.py`; readings supplied, writer scripted, `--no-detective`; the survivor test scripts its standing as `tests/test_acceptance.py::test_a_surviving_mutant_with_a_witness_is_resolved_as_a_test_a_question_or_out` does):

| Test | Expected |
|---|---|
| the collision contract (`a1`, `a2` of unit 3), stdin `B\n` | the `question` entry has letters B, C, D, E; the `answer` entry has choice `chosen`; the next plan has no collision at the group's probes; `a1` is replaced, known, authority `operator`, applicability X |
| stdin `E\n` | a new obligation `p1.1`, required, body X, known, authority `operator`, no span; the run goes on to construct |
| stdin `A\n` | hands back "the person kept the brief as written"; exit 1; no request sent |
| the repair question asked twice with the same words | hands back, as any question does |
| a negative survivor with a witness no obligation speaks for, scripted standing, stdin `B\n` | a `question` entry whose text has `A: only` and `is also acceptable`; no obligation added; the survivor's fate in `report.json` is `acknowledged_free`; no request holds a test at the witness |
| the same, stdin `A\n` | a known required obligation `q1.1` with body `result == <original>`; a test at the witness is enrolled |
| a positive survivor, stdin `B\n` | unchanged: B pins the mutant's outcome |
| `_mark_resolved` | a `resolved_by_person` survivor still reports `resolved_by_person` |

Acceptance checks 1 and 2 (below) go in this unit, because they need the answers.

#### Unit 9: `report.py`, the two-sign counts per unit

Purpose. "Two-sign counts per unit."

Files. `uroboros/report.py`, `tests/test_report.py`. Depends on. Units 2 and 7.

Frozen interface. `Report` gains two fields at the end, with defaults so that every existing construction keeps working:
`regions: tuple[tuple[str, str, int], ...] | str = NOT_READ` and `survivor_signs: tuple[tuple[str, str, int], ...] = ()`.

Algorithm.

1. `regions`: `NOT_READ` when `state.readings` is empty; else, for each unit with a region, in order of first appearance, one `(unit, code, n)` for each code of `codes.codes_of("partition")` in table order, `unit` the dotted `probe.unit` and `n` the number of that unit's regions with that code. Zero rows are kept: absence is not emptiness.
2. `survivor_signs`: `(sign, fate, n)` for each distinct pair over `state.survivors`, `sign = detective_adapter.sign_of(survivor.category)`, ordered `positive` then `negative` and within a sign by the order of `detective_adapter.FATES`; only pairs with `n > 0`.
3. `_residuals` gains, after the existing items: for each region with code `bounded`, `f"partition: bounded at {probe text} ({detail})"`; and, once each, for each `(key, text)` of the `unbuilt` of the incumbent's standings, `f"two-sign: mu-minus operator {key} is {text}"`.
4. `render`: after the `reason:` line, one line per unit, `two-sign regions of <unit>: dof_plus 3, dof_minus 1, ...` (`two-sign regions: not read` when so); after the survivors section, a section "survivors by sign and fate", one line `f"{sign} {fate}: {n}"` each.
5. `as_json` is unchanged (it is `asdict`).

Codes added. None. Consumers. The report file and the episode's `outcome` entry.

Tests that must fail before the unit exists: a State with no readings gives `regions == "not read"`; a partition of one unit `m.f` with three `dof_plus` and one `collision` region gives `(("m.f", "dof_plus", 3), ("m.f", "dof_minus", 0), ("m.f", "open", 0), ("m.f", "dof_zero", 0), ("m.f", "collision", 1), ("m.f", "bounded", 0))`; two units give two blocks; survivor `Fate`s with categories `OUTPUT` (fate `question`), `VALUE` (fate `grounded_probe`) and `OUTPUT` (fate `acknowledged_free`) give `survivor_signs == (("positive", "grounded_probe", 1), ("negative", "question", 1), ("negative", "acknowledged_free", 1))`; no survivors give `()`; a `bounded` region and an `unbuilt` row `(("stale", "partial: x"),)` repeated by two standings are residuals, the latter once; the render has the `two-sign regions of` lines after `reason:` and the survivors-by-sign section; every existing test of `tests/test_report.py` is unchanged.

#### Unit 10: `uroboros build --from` (and checks 3 and 5 of the phase's acceptance)

Purpose. "`uroboros build --from <module>` starting from existing code as the incumbent": the earlier level's code, with the obligations it satisfied protected.

Files. `uroboros/cli.py`, `uroboros/run.py`, `uroboros/episode.py`, `docs/EPISODE.schema.json`, `tests/test_cli.py`, `tests/test_episode_schema.py`, `tests/test_two_sign_acceptance.py` (checks 3 and 5). Depends on. L7, unit 2 for check 5; it is the last code unit.

Frozen interface.

```
build --from PATH            # PATH: a Python file; its text becomes the incumbent of --module
run.start_from(run: Run, source: str) -> None
episode.header(..., start_from: str | None = None)      # the header entry gains "start_from": a text digest, or null
```

Algorithm.

1. `build_parser` adds `--from` (`dest="start_from"`, `type=Path`, default None, help "a Python file whose text is the incumbent the build starts from").
2. `_start`, inside the existing refusal block: when `args.start_from` is not None, read it as UTF-8 (an `OSError` is a refusal) and `ast.parse` it (a `SyntaxError` is a refusal naming the path and the error); a refusal is exit 2, printed `uroboros: --from <path>: <reason>`.
3. After the `Run` is made, `run.start_from(started, source)` sets `run.incumbent = Candidate(source, _digest_of(source), (), Attempt("admitted", ()), (), (), (), ())` and logs one `start_from` entry of the run record (`digest`, `bytes`). It does not call `_adopt`.
4. `episodes.header(..., start_from=source)` writes `"start_from": put_text(...)` (a digest), or null.
5. The schema's header gains the optional property `start_from` (a digest or null); its `required` list is unchanged.
6. Nothing else changes. The first move is `read`; once spans are confirmed, `_ready` observes the incumbent on every enrolled test; `construct` is not eligible with an incumbent; a contradicted test is a `repair`; if every enrolled test passes the move is `deliver` and the delivered bytes are the seeded bytes. A candidate that loses an obligation the incumbent passed is not adopted, by the existing comparator, whatever its raw count (part 9).

Codes added. None. Consumers. The comparator (`transition.compare`, unchanged), the episode.

Tests that must fail before the unit exists:

| Test | Expected |
|---|---|
| `build --help` | lists `--from` |
| `--from` a file with a syntax error; a missing file | exit 2; stderr names the path |
| `--from` the source of a function that passes every obligation read, writes `[]` | exit 0; `<out>/<module>.py` equals the file's bytes; the writer never called; moves `read`, `deliver` |
| `--from` a source that violates one obligation, writer scripted to fix it | moves `read`, `repair`, `deliver`; the first request holds the violated test and the `current` text of the seeded def |
| a candidate that gains one obligation and loses another the seed passed | its transition holds `gained` and `lost`, `protected` holds the lost obligation's id; the next move is `isolate`; the candidate is not adopted |
| the header | `start_from` is the sha256 of the file's text; absent `--from`, null; both validate against the schema |

Acceptance checks 3 and 5 (below) go in this unit.

#### Unit 11: the levels chained in RUN.md and MANIFEST

Purpose. "Levels chained in RUN.md."

Files. `experiments/stress-20261205/RUN.md`, `experiments/stress-20261205/MANIFEST.json`. Depends on. Unit 10.

Algorithm.

1. `MANIFEST.json`: each entry of a progressive task (`level` 2, 3 or 4) gains `"from": "<the previous level's out>/<the previous level's module>.py"`; every other entry `"from": null`.
2. `RUN.md` section 2: for an entry whose `from` is not null and whose previous level exited 0, the command gains ` --from <E.from>`; when the previous level did not exit 0, the command is unchanged and the `SUMMARY.md` note says `no earlier level to start from`. "Never add a flag" reads "never add a flag other than `--from` where the manifest names one".
3. `RUN.md` section 6: the sentence "Each level is a separate run from scratch with its own complete brief and declarations: do not copy anything from one level's output into the next" becomes: each level keeps its own complete brief and declarations and starts from the previous level's delivered module through `--from`; nothing else is copied.

Tests. A check that every manifest entry has a `from` key, that a level 2 to 4 entry's `from` is the previous level's `out` and module, and that every other is null (a small test over the JSON file in `tests/test_two_sign_acceptance.py`'s neighbour `tests/test_manifest.py`).

#### Unit 12: the documents

Purpose. The approved text in the documents.

Files. `docs/THESIS.md` (`8cbc5b85`), `docs/SEMANTIC_COMPUTER.md` (`efe312fe`), `docs/SEMANTIC_OPERATORS.md` (`ed02ebd1`), `docs/BUILD_SPEC.md` (this section). Built by the lead's commits that wrote them; this row is `built`.

#### Acceptance of the phase

Written in `tests/test_two_sign_acceptance.py`: checks 1 and 2 by unit 8, checks 3 and 5 by unit 10. Deterministic, in the manner of `tests/test_acceptance.py` (the lead's decision): readings supplied, the reviewer confirming, GSE
unread, the writer scripted, `--no-detective` except in the survivor check, everything else real; each check asserts on
`<out>/record/run.jsonl`, the episode and the report.

1. **A collision reaches a repair question instead of a hand-back.** The brief of `experiments/stress-20261205/tasks/discount_price`
   (`brief.txt`, `decl.py`), module `discount_price`, with the readings of its sentences supplied: sentence 2, required
   `percent_off >= 0 and percent_off <= 100`; sentence 3, required `result == price - price * percent_off // 100 - coupon`; sentence 5,
   required `result >= 0`; the others abstain. Before the phase (checked at HEAD, with `--ceiling 40`: the `build` helper's 20000 takes over twenty minutes on this
   brief, so the test calls `cli.main` with `--ceiling 40`), the moves are `read`, `read`, `ask`, the ask has no question and the run
   hands back with "the brief conflicts: the obligations ... [s3.1], ... [s5.1] allow no outcome at discount_price.price_after(price=0,
   percent_off=0, coupon=100) and 20 other inputs"; `ask_ruled_out` does not fire. After it, the run's first ask carries a `question` entry whose text contains `allows no outcome for these
   calls` and whose letters include `B`, `C`, `D` and `E`, and the run record has no `handed back` for a conflict. With stdin `E\n` followed by five `A\n` (R never occurs; then A to each of the five call questions that follow, which keep
   `percent_off` within 0 to 100) the run adds an obligation `p1.1`, constructs, and delivers with a scripted writer (`price - price * percent_off // 100 - coupon`).
   In that test the reviewer's verdicts on the abstentions of spans 1 and 4 are scripted, not the 4B's: span 1 is confirmed, and span 4 is dissented from once and
   then confirmed on the re-read. Span 4 states a real requirement, and the live direct question answers yes there, so on a live run span 4 is read again and is
   not settled by an abstention. With
   stdin `A\n` it hands back "the person kept the brief as written".
2. **A negative survivor gives a triage question whose B leaves no pin.** The contract of `triple` in `tests/test_acceptance.py` with a
   scripted survivor of category `OUTPUT` at `n=5` (original `15`, mutant `None`), the adapter's own classification real: the
   `question` text has `A: only 15` and `None is also acceptable`; with stdin `B\n` the report's survivor fate is `acknowledged_free`, no
   obligation is added, and no request after the answer holds a test at `n=5`; with stdin `A\n` an obligation `q1.1` with body
   `result == 15` is known and a test at `n=5` is enrolled.
3. **A later level keeps the earlier level's obligations protected.** A synthetic two-level contract on `def rate(n: int) -> int`
   (the pattern of `tests/test_acceptance.py::test_a_lost_protected_obligation_rejects_a_candidate_whose_raw_count_rose`, with `--from`
   in place of the first candidate). Level 1's brief: "rate returns 5 when n is 0. rate returns 6 when n is 1." Level 2's brief adds
   "rate returns 7 when n is 2. rate returns 8 when n is 3.", each sentence read as `required result == <value>` with applicability
   `n == <input>`. The seed, level 1's delivered source: `def rate(n: int) -> int:\n    return {0: 5, 1: 6}.get(n, 0)\n`. Run with
   `--from` the seed and writer replies `{0: 5, 2: 7, 3: 8}.get(n, 0)` and then `n + 5`: the incumbent is observed first and passes
   `s1.1` and `s2.1`; the first candidate passes `s1.1`, `s3.1` and `s4.1` and loses `s2.1`, so its transition holds `gained` and
   `lost`, and the record's `protected` set holds `s1.1` and `s2.1`; the moves include `repair`, `isolate` and `deliver`, in that order,
   and no `construct`; the delivered module contains `n + 5` and not `{0: 5, 2: 7, 3: 8}`.
4. **The corpus procedure (not a gate; run by the corpus's runner on a live 4B).** `discount_price` reaches a repair question; the
   `room_booking` levels 1 and 2 run in the order of the manifest with `--from` level 1's delivered module, and level 2's episode shows
   the level 1 sentences' obligations in the transition's `protected` set of the first candidate's consequence.
5. **Consistency, on every run of the checks above.** Each probe of a pending question has a region whose `rival_ids` names that
   question's rivals; each probe of `plan.empty_target` has a `collision` region; and the report's region counts of each unit add to the
   number of that unit's regions in the final State's partition.

What a yielding premise leaves at R is answered by the two yields (Rohan, 2026-12-05: "Agreed, both as rivals to test against the encoded
spec"): the full yield leaves the other premises' own allowed set, and the minimal yield leaves the nearest allowed value. Which the
person means is the person's answer; neither is chosen by the system. Whether the writer given the full yield on a bound such as
"never below zero" then writes the clamp is what the rivals are for testing; no clamp is specified beyond the minimal yield.

#### Checking every output of the small model

Rohan, 2026-12-05: "Exactly, anything that the small agent does should be checked. LLMs are agents of hallucination and fluid
proposal/generation, not statements of truth. What they propose needs to be checked to ensure it does not violate a requirement that
has been established". Also, 2026-12-05: "the reviewer stays a fresh call"; the reviewer's dissent reaches the reader only as a fact. An
audit found two outputs of the small model that nothing checked. Everything below is the lead's decision, from those words; each can
be overruled by a ruling. Built, in two commits.

**A reader's abstention is a proposal the reviewer checks (built).**

- A reader reply that abstains (no entries; `reader.propose` already keeps the entries of a reply that sets `abstain` true with
  entries, as proposals) is the proposal "this sentence states no requirement on the code", and it is checked.
  `review.review_abstention(brief, span, *, num_predict, timeout, chat) -> ReviewResult` asks a direct question as its own fresh call:
  `review.ABSTENTION_SYSTEM` ("does the sentence state anything the code must do or must not do ... Answer yes ... no ... unsure"),
  then the sentence and the declarations; no example turns; the reply `{answer: yes|no|unsure, reason}`. yes is dissent, no is
  confirmed, unsure is abstained. `run.Instruments` gains `review_abstention`.
  The first design (the reviewer's system message plus a rule sentence, its two example pairs, and the proposed reading as a line)
  was evaluated on held-out sentences on the live 4B and dissented on all 14 (7 descriptive, 7 requirements): no information. The
  direct question scored 13/14 on that set and 15/16 on a second fresh set, every miss in the safe direction (a type-only sentence
  called a requirement). Adding the rule "restating declared types is no requirement" produced an unsafe miss ("total is 0 for an
  empty Cart" answered no), so it is not used.
- Confirmed: the span is settled with no obligation. `state.SpanReading` gains `abstention` (the verdict, default `None`);
  `state.abstention_settled(reading)` is true for a reader that abstained with a confirmed verdict; `state.unconfirmed_spans` no longer
  lists such a span, and lists an abstained span whose abstention was not confirmed (before, every abstained span was left out, whatever
  became of it). `next_move` does not read it again. The report carries `settled_spans` (span id, the sentence, the reviewer's
  reason) and renders it under "settled: states no requirement"; the run record's `reply` entry carries the abstention verdict; the
  episode holds it in the State (`SpanReading.abstention`) and as a `reviewer` call whose `obligation` is null.
- Dissent: the span is read again, within the reading budget as now, warrant `("reviewer", "dissent")`; the reader is shown "an
  independent check found that this sentence does state a requirement" and never the reviewer's reason. Abstained: `ask` as a
  reviewer's abstention on a proposal, warrant `("reviewer", "abstained")`. An instrument fault (a writer-source verdict) leaves the span
  as an unchecked abstention (read again, warrant `("reader", "abstained")`); an unavailable one is a `remeasure` of the reviewer.
- Check 1 of the phase's acceptance (`tests/test_two_sign_acceptance.py`, "after E the run constructs and delivers") no longer fails
  at the hand-back of spans 1 and 4: its reviewer confirms span 1's abstention, dissents once from span 4's and confirms it on the
  re-read. Behind that hand-back were five call questions that the run now reaches; the test answers E, then A to each (A keeps
  `percent_off` within 0 to 100, the brief's second sentence). The strict xfail is removed. Check 1's text above gives the stdin the test
  takes.

**The writer's reply outside its slot defs is checked, never dropped silently (built).**

- `writer.py` reads everything at top level that is not a slot def into `WriterReply.outside`, in source order, each a
  `python_compiler.Outside` (kind, label, the names it binds, its source, and for a member of the class that holds a method slot,
  that class as owner). An `import X` or `from X import Y` where X is in `sys.stdlib_module_names` is kind `import`; anything else
  (a helper def, a class, an assignment, an expression, a non-standard-library import) is kind `code`. A slot with two defs in the
  reply takes the first and is named in `WriterReply.duplicates`. `WriterReply` gains both fields, with default `()`.
- `python_compiler.compile_slots(defs, slots, excluded, duplicates, outside)` replaces the per-slot loop of `run._compile`. For each
  slot: two defs, refused, code `scope`, detail "two definitions of <slot>" (the compiler has no code for an ambiguous reply;
  `scope` is the one that already refuses a reply of the wrong shape); a def that uses a name that `code` outside defines (a bare
  name, or `self.<name>` / `cls.<name>` for a member of a class; a name the def binds itself is not a use), refused, code `scope`,
  detail "`<name>` is defined outside the slot"; else `compile_reply` as before. The refusal reaches the writer as any compiler refusal
  does, through the `Refused:` section of `render_request`, which already prints each refusal's detail. Code outside that no slot def
  uses is dropped and recorded: `Judged.dropped`, (label, source) each. A kept import is in `Judged.imports`.
- `graft.add_imports(text, statements)` puts the kept imports at the module's top, after its last top-level import (else after its
  docstring, else first), not again where every name of a statement is already imported. `run.Run.imports` holds them while the
  slots' defs accumulate over replies (cleared where `kept` is), and `run._module_source` adds them after grafting the defs.
- The record has an `outside` entry (`imports`, `dropped`) for each reply that kept or dropped anything, and the episode's `compiler`
  call carries `duplicates` and `outside` as inputs and `judged` as an output. `record.KINDS` gains `outside`.
- Not detected: a name used from outside code that the def reaches only through an attribute of something other than `self` or
  `cls`, a `from X import *`, and names bound by a statement nested in outside code (`if`, `for`); such outside code is dropped and
  recorded, and a def that uses what it gave fails in the observer, as before.

### Phase 2C: the contract from the brief

Between Phase 2S and L8. It recovers the contract writer, the part of the project that turned a brief into the obligations the rest
of the system works from. Its units are built on the working core, in the order below, by the rules of the build above.

Rohan, 2026-12-06, after the fleet pilot: "I think you've made the contract-writing part weaker than the one the project had much
earlier, at the point where this was at the higher solve rate". Then: "this specification/contract weakness is another part that was
abandoned for some unacountable reason. We need to properly build the spec to work out how to recover the *correct* version, then
bring it back to life". Asked whether briefs carry their worked examples: "Yes". Asked whether the old deterministic reader is
recovered or spec'd afresh: "Spec'd afresh. We changed a LOT since then, the *idea* is correct, but we shouldn't try to retrofit the old
code to the current system. A proper rebuild". Asked whether the first lexicon comes from the old one or afresh: "You can bootstrap from
the old one, use it as a "cheat sheet", but the point is to build it right/afresh. So, both, essentially". Asked whether the intent
language should be extended with a conditional raise ("raises E when C") so that the reader and the two-sign partition reason about it:
"Yes it should, and this is what I mean by "afresh", as you put it." Earlier rulings it acts on. 2026-12-05: "anything that the small agent does should be
checked. LLMs are agents of hallucination and fluid proposal/generation, not statements of truth. What they propose needs to be checked
to ensure it does not violate a requirement that has been established". 2026-12-04: "GSE is the intended *final* reader ... If not, the
workarround was for the small model to propose and have that be checked against the spec, like code is checked/corrected against a
compiler". Prompt 284: "ONE loop". Prompt 246: "Show that changing the contract changes what it derives, tests, and repairs on an unseen
variation". The inventory of the earlier system is `d0973f54` (read with `git show d0973f54:<path>`): it is a reference for the idea,
never a source to port.

The design is in [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), The contract from the brief, and [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md),
The reader and Examples. What this document adds is the units, their interfaces, their tests and the acceptance.

#### What the earlier system did, and what this phase takes from it

The 32 of 51 delivered at `d0973f54` did not run the confirmer. They ran the receiver route: the brief's worked-example tables were
compiled to literal histories with no model, and the writer was given the brief's whole prose beside them. The confirmer, the
deterministic reader and the restatement ran on the module route, on about 17 cases. This phase takes the three together because the
lead's inventory found all three in the earlier system and Rohan asked for the correct version to be recovered (rulings, 2026-12-06):
the examples compiled without a model, the prose read by a deterministic reader that refuses what it cannot read, and the whole brief
confirmed against a restatement in words. The inventory also records what it could not establish: that the confirmer, which ran on the
module route, produced the 32 of 51. Nothing here claims it did. What it does not take: the typed-AST wire, the problem-specific
operation frames (`least_sufficient_count`, `lower_median`), the job-queue recognizer, any recognizer for a problem shape (AGENTS.md).

#### The design of Phase 2C

Everything in this list is the lead's decision, from Rohan's words above. Each can be overruled by a ruling.

1. **Briefs carry worked examples, in native Python.** The form is doctest. No grammar of our own.
2. **The example compiler has no model.** Each example block becomes a known obligation (a point obligation or a `HistoryObligation`, decision 9), authority `brief`, provenance its exact
   lines. Literals stay literal. A refusal names its line.
3. **The deterministic reader is rebuilt, as GSE for code.** Layers after GSE's architecture (decision 12): lexicon,
   tokens, parse, operators, claims, emit. It emits obligations of the current intent language, each with the clause it came from. It
   abstains rather than guesses. A span it cannot read is refused with a code, never partly read.
4. **The 4B proposes only what is checked.** For a span the reader refuses, the 4B restates it as short plain-English clauses, each citing
   exact words of the span (checked by substring). Each clause goes back through the deterministic reader. Only if the reader refuses the
   restatement too does the existing formula proposal (`reader.py`) run, as the last resort the 2026-12-04 ruling allows. Its result passes
   the unit's confirmation like every other reading.
5. **The whole brief confirms a restatement in words.** A deterministic renderer turns a unit's obligations into plain English. One fresh
   4B call per unit sees the whole brief, the declarations and the restatement, never the reader's prompt. It confirms, dissents with a
   class and checked quotes, or abstains.
6. **The writer sees the brief's words.** The request carries the brief's text verbatim beside the checks.
7. **There is one loop.** The per-span reviewer stays only for the last-resort formula proposals; the abstention check stays. What replaces
   what is in The reading of a span below.
8. **The stress corpus's worked examples move into its briefs**, in doctest form. `intent.md` keeps them as the runner's answer key.

The lead's corrections of the draft (the review of 2026-12-06 against Rohan's words), each the lead's decision:

9. **A worked example is a positive claim by authority** (DOF⁺, Negative Specification Def 4.1, approved). A single-call example is a
   known point obligation: its applicability is the inputs equal to the example's literals and its body is the result equal to the expected
   value. It is a solver premise, so it pins its input in the partition and collides with prose by Prop 5.5. In `op_repair` it is a premise
   like any other: "the example yields" is a rival the person may choose ("a user's choice remains a user's choice"). A single-call example
   whose expected outcome is a raise (a Traceback) is a point obligation too: its body is the result equal to a raise of that class
   (decision 14). A multi-call example, and a call of a method or of a callable with no declared return, stay a `HistoryObligation` test.
10. **Every proposed reading is checked against the examples before it is confirmed**, deterministically, with the new code
    `contradicts_example` (unit 5a). Rohan, 2026-12-05: "What they propose needs to be checked to ensure it does not violate a requirement
    that has been established".
11. **The confirmer sees the examples and may quote them.** A quote from an example block is attested.
12. **The reader is rebuilt, not ported.** Each layer's interface is derived from the current intent language (`terms.py`, `obligations.py`)
    and GSE's own architecture (`~/Projects/GSE/docs/ARCHITECTURE.md`: the encoder's tokens and lexicon lookup, the trace of operators,
    `from_trace`, `resolve`, `evaluate_tree`, NOT as a sign and never an operator, abstain rather than guess). `d0973f54` is cited only as
    the place where the idea was shown to work. No geometry in this phase: nothing consumes it, so there is no basis layer.
13. **The first build reads functions, methods and classes**, since most of the corpus is classes.

From Rohan's answers of 2026-12-06 above, each the lead's decision:

14. **The intent language states a conditional raise** (Rohan: "Yes it should, and this is what I mean by "afresh""). An obligation can say
    that a call raises E where C, with scope, applicability and sign as for any obligation, so the two-sign partition and the operators
    reason about a raise as they do about a returned value. No channel is added: return, raise and later read are INTENT_LANGUAGE's. The
    mechanism is the spec's own, S15 to S20 below, built as units 0a to 0f before everything else of the phase, level by level: the language
    and the solver, then the sign and the partition, then the operators and the observer, then the proposal forms. The reader reads
    "raises E when C" in its own units (7 and 9 to 15), not as a later addition.
15. **The first lexicon is built afresh, with the old one as a cheat sheet** (Rohan: "You can bootstrap from the old one, use it as a
    "cheat sheet", but the point is to build it right/afresh. So, both, essentially"). `git show d0973f54:uroboros/semantics/lexicon.py`
    says which forms to cover. Each entry is re-derived for the current intent language and the layers of units 7 to 15, and none is kept
    without its own test that reads a sentence using it (unit 15a). The seed that ships is no longer empty.
#### The spec's own decisions, for the lead to confirm

These are not in the lead's list or in any ruling. They were needed to make a unit buildable, and each is named in the unit that acts on
it. Each can be overruled.

- **S1. (Reversed by the lead's decision 9.)** The draft made every example a history. A single-call example, a raise included, is a
  point obligation; a multi-call example, a method call, or a call of a callable with no declared return is a history. A point obligation is a premise, so the operators vary its applicability literals and may
  ask about neighbouring inputs; that is the cost of being a positive claim, and it is not checked here.
- **S2. A prompt with no expected line states no expectation.** Doctest would require the call to print nothing, which a method returning
  a value would violate. Here a call with no expected line is a step, and a block that has no expected line and no Traceback at all
  states nothing and is refused (`syntax`).
- **S3. A Traceback is compared by exception class only**, as `Expect(kind="raise")` is. The message after the colon is ignored.
- **S4. The example is lowered to the straight-line Python `proposal_history` already parses**, so there is one history grammar. The
  compiler adds no parser of its own. The example's literals are not lifted; their types are checked by `lifting.check_literals` (unit 2).
- **S5. (Reversed by the lead's decision 13.)** The reader reads functions, methods and classes. A sentence about stored state, which no
  expression over a callable's roles states, is refused and goes down the ladder.
- **S6. (Reversed by Rohan's answer of 2026-12-06 and the lead's decision 14.)** The draft's first build read value outcomes only and
  refused a sentence that raises, because the intent language stated a raise only in a history, which has no applicability. The reader now
  reads `result is X` and "raises E", each under an applicability (units 9 to 15), through S15 to S20.
- **S7. A confirmation belongs to a unit**: a declared top-level function, or a declared class with its methods, or the module (an
  obligation scoped to the module). Its key is the obligation's scope path cut to its first two names (module and name); a module-scope
  obligation's key is the module. A brief with several units is shown whole to each unit's confirmer, which is told that a sentence about
  another unit is no omission. A unit with no prose obligation is not confirmed: the abstention check judges its spans.
- **S8. Confirmation is part of the `read` move.** No twelfth move, no change to the move table. `read` reads the spans that need it and
  confirms the units that are due. The alternative, a `confirm` move, would change the move table, `next_move`'s eligibility order, the
  episode and the code table, for no difference in what is decided.
- **S9. A dissent moves each span it names one rung down the ladder.** The deterministic reader re-reads identically, so re-reading it is
  no progress (the same logic as `repeated_request`, prompt 235). See The reading of a span.
- **S10. The confirmation rounds are inside the reading budget** (Budgets), with no counter of their own: a re-confirmation after a
  dissent counts as a re-read of the spans the dissent named.
- **S11. Example blocks are masked, not removed.** `Brief.text` and the episode header still hold the verbatim brief. A prose span never
  overlaps an example block, and `Span.text == brief.text[start:end]` still holds.
- **S12. The renderer's glossary, and the confirmer's instructions, are the lead's drafts below.** They are kept only after the held-out
  evaluation of Prompt text, as every prompt text is.
- **S13. The code names** are the lead's, from Rohan's terms: the five dissent classes are those of the lead's brief for this phase, and each is a code because the
  remedies differ (Communicating Determinism §9 item 1).
- **S14. A complement ("otherwise") is read within one sentence.** The reader reads one span at a time and a span is a sentence, so an
  `otherwise` that opens a span is refused `complement_scope`. The clauses rung can restate it with its condition spelled out.

The mechanism of the conditional raise (the lead's decision 14 fixes that it exists; how it is stated is the spec's, and is built from what
is already in the code, checked 2026-12-06 against `values.py`, `evaluate.py`, `solver.py`, `separators.py`, `partition.py`, `op_outcome.py`,
`op_point.py`, `observer.py`, `render_enforcement.py`, `questions.py`, `checker.py` and `episode.py`). Units 0a to 0f act on it.

- **S15. A raise is an outcome, a value of the call's outcome role.** `values.Raised(exception: str)`, a frozen dataclass, is the outcome "the
  call raised an exception of this class". It is outside `values.SORTS` (`sort_of` still raises ValueError for it, so the ten sorts and every
  consumer that iterates them are unchanged). `terms.Lit(Raised("E"))` states it. "The call raises E where C" is then the ordinary
  obligation: sign `required`, applicability C, body `eq(Role(result, sort), Lit(Raised("E")))`, scope the callable. "Does not raise E
  where C" is the same with `ne`, or `forbidden` with `eq`. No obligation field, no term node and no channel is added; the raise channel
  is the one INTENT_LANGUAGE already names. `proposal_expr.render_term` shows the literal as `raises(E)`, display only and not Python, as
  it shows an `AtEvent`; `parse_expr` does not read it. A history keeps its raise as `Expect(kind="raise")`, unchanged.
- **S16. A claim about a returned value says nothing at a raise.** `eq`, `ne`, `in` and `not_in` compare a `Raised` by `values.same`: equal
  only to a `Raised` of the same class, and different from every other value. Any other operator reading a `Raised` is `Undefined("raised")`,
  as `UNLISTED` is `Undefined("unlisted")` today. So `result >= 0` is Undefined where the call raises: the solver leaves the raise
  unconstrained by it (Undefined is unresolved, never false), `obligations.sign_at` counts it allowed, and the observer, which now binds the
  result role to the observed `Raised` and evaluates the claim as it does for any outcome, passes a claim Undefined with the reason
  "raised" and contradicts one that is False or Undefined for another reason. The one consequence that matters: "The result is never below
  zero." and "The function raises ValueError when percent_off is over 100." do not collide at `percent_off = 150`; the outcome there is
  pinned to the raise (DOF⁺), which is what the brief says. The earlier observer contradicted a raise whenever the claim did not hold
  without a result; that rule is replaced (the lead's decision, 2026-12-06; Q9, closed).
- **S17. The outcome domain.** A result role's open domain holds, as named values, each `Raised(E)` that a literal of the unit's target set
  or of any rival of it names (so a raise is a value the premises name, as a number is), besides the sort's values. `UNLISTED` stands for
  every outcome nothing names: a returned value, or a raise of a class nothing names. The domain, the allowed outcomes, the signs and the
  regions of the partition therefore treat a raise as one more outcome of the call. A history unit's domain is unchanged.
- **S18. A proposal states a raise by a constrained field, not by an expression.** Python has no expression that means "raises", and
  AGENTS.md forbids an invented wire grammar. A proposal entry of form `expr` gains `raises`, null or an exception class name, beside
  `when` (the lead's earlier precedent for a constrained field). With `raises` set the entry's body is the empty string and its body term is
  built by the checker as S15 says; with it null the entry is as before. Form `history` keeps `with raises(E):`, unchanged. (The
  lead's decision, 2026-12-06: the field is built; Q12, closed.)
- **S19. A raise needs an outcome role.** An obligation that states a raise is over a callable with a declared return (a role that is no
  parameter). A callable with none, a constructor included, has no outcome role to state a raise on: the reader refuses it `no_outcome`,
  the checker refuses it `unsupported_form`, and a Traceback example of it stays a `HistoryObligation` (the lead's decision, 2026-12-06; Q10, closed).
- **S20. The operators reach a raise by `return_or_raise` and `exception_class` only.** Both gain the expression obligations whose body
  compares the result role with a `Raised` (unit 0d); every other operator leaves a `Raised` literal alone, as `exact_type` leaves a
  literal of no sort alone; `point_outcome` is unchanged in construction.

#### Open questions, for Rohan

Q2, Q4 and Q6 of the draft are answered by the lead's decisions 9 and 13 and the removal of the basis, and are not asked.

Each is answerable in a line. A unit that depends on one builds the mechanism and a fixture; it does not guess the answer.

- **Q1. (Answered, Rohan 2026-12-06.)** "You can bootstrap from the old one, use it as a "cheat sheet", but the point is to build it
  right/afresh. So, both, essentially". Unit 15a builds the first lexicon's entries in the new format, each with a test that reads a
  sentence using it; the shipped seed is no longer empty. What the answer leaves open is Q11.
- **Q3. (Answered, Rohan 2026-12-06.)** "Yes it should, and this is what I mean by "afresh", as you put it." The intent language states a
  conditional raise (decision 14, S15 to S20, units 0a to 0f), and the reader reads it. The questions it raised, Q9, Q10 and Q12, are closed by the lead's decisions of 2026-12-06.
- **Q5. Should a quote have a minimum length?** One word such as "the" attests as a substring and selects every line that holds it.
  Recommended default: none now, and the record flags a quote that selects every line of the restatement as broad.
- **Q7. May the clause restatement and the formula proposal also see the brief's examples?** Both see one span only (the approved L2
  design). The recommended default is that they do not.
- **Q8. Should the reader see the earlier spans' claims, so that "otherwise" can complement rules of an earlier sentence?** It is a new
  mechanism (a span would no longer be read alone). The default is no: the clauses rung restates such a sentence with its condition.
- **Q9. (Closed: the lead's decision, 2026-12-06.)** Does a claim about a returned value say anything at a raise? The spec says no (S16): `result >= 0` is Undefined at a raise, so
  "never below zero" and "raises ValueError when percent_off is over 100" do not collide, and the observer now passes such a claim at a
  raise. The alternative is that `result >= 0` is False at a raise, which makes those two sentences collide at every input where the call
  raises, and keeps the earlier observer rule. The default is the spec's. Confirmed: a value claim says nothing at a raise (S16).
- **Q10. (Closed: the lead's decision, 2026-12-06.)** May a raise be stated of a callable with no declared return, a constructor included? "Store(capacity) raises ValueError when
  capacity is negative" is common, and a class has no outcome role (S19). The default is that the reader refuses it (`no_outcome`) and the
  clauses and formula rungs carry it as a history, which has no applicability: it holds for the lifted inputs, not for a condition. Confirmed: the reader refuses it `no_outcome` and the clauses and formula rungs carry it as a history (S19).
- **Q11. (Answered for the second register, Rohan 2026-12-07: "yes please"; Phase 2R.) Which registers does the lexicon read beyond the first?** The old reader had two_inputs, domains, arithmetic, apply, transforms and
  discourse. Rohan's answer ("both") does not say; the first build reads the first register only (`REGISTERS = ("first",)`), and a later
  register is a unit of its own with its own question. Likewise the old forms the first build has no grammar for: the quantifiers, "unless"
  and "except", and the infix raise forms ("is refused with", "is rejected with"), which are not entered (unit 15a).
- **Q12. (Closed: the lead's decision, 2026-12-06.)** Is the proposal's `raises` field (S18) wanted? With it the last rung can state a conditional raise as a constrained field. Without
  it that rung states a raise only inside a history, which has no applicability. The default is to build it (unit 0f). Confirmed: the field is built.

#### The reading of a span, in one loop

A prose span is read on a ladder of three rungs. A span at a rung is read by that rung's source, and a refusal or a dissent moves it down.

| Rung | Source | Emits | A refusal or a dissent goes to |
|---|---|---|---|
| `reader` | the deterministic reader (units 7 to 15) | proposed obligations, each with its clause | `clauses` |
| `clauses` | the 4B's clauses (unit 16), each clause read by the deterministic reader | proposed obligations, each with its clause | `formula` |
| `formula` | the 4B's formula proposal (`reader.py`), the checker, the per-span reviewer | proposed obligations | the same rung, again (the existing re-proposal, within the reading budget) |

- A first reading walks the ladder in one go: reader, then clauses if the reader refused, then formula if the clauses were refused. A
  rung's `non_bearing`, `abstained` or empty outcome is an abstention, and the abstention check (`review.review_abstention`) judges it
  as it does now: confirmed, the span is settled with no obligation; dissent, the span moves one rung down; abstained, `ask`.
- A re-read (a dissent of the abstention check, of the per-span reviewer, or of a unit confirmation) starts at the rung below the one
  the span stands on. That is what makes it progress.
- The per-span reviewer (`review.py`) judges only an admitted entry of the `formula` rung. The abstention check judges any rung's
  abstention. Nothing else of `review.py` is called.
- GSE (`gse_reader.py`) is called only on the `formula` rung, as the per-span reviewer's cross-check, as now. It is a source with its own
  row. When it produces signed obligations it replaces the deterministic reader's layers; it does not run beside them.
- The reader and the clauses emit obligations only as `proposed`. The unit's confirmation is what makes them known.
- A span with no callable to read it (`gse_code.chosen_callable` is `None`) skips the clauses rung: the clauses are not asked for, the span goes to the formula rung, and the run record names the skip with the detail "no callable to read the clauses for", so the skip is never silent. Decision of the lead, 2026-12-06 (option b). Units 20 and 21 consume it.

**Status.** The statuses of INTENT_LANGUAGE's second rule, as they are with this phase:

| Origin | Becomes `known` when |
|---|---|
| an example block | compiled (unit 3): no model call, authority `brief`, provenance its lines |
| the `reader` or `clauses` rung | its unit's confirmer confirms the restatement it is in (unit 18) |
| the `formula` rung | the checker admitted it, the per-span reviewer confirmed it, and its unit's confirmer confirmed the restatement it is in |
| a teacher's answer | as now: known, the answer's authority |

**What replaces what.** No path is left beside another.

| Before | Now |
|---|---|
| `run._read_span`: the 4B proposes, the checker checks, the reviewer reviews each entry | `run._read_span` walks the ladder; the old sequence is the `formula` rung, unchanged |
| a reviewer's `confirmed` makes an entry known | it is one of two checks at the `formula` rung; the unit's confirmation is the other, and the only one for the other rungs |
| `state.unconfirmed_spans`: no known obligation, no settled abstention | the same, but a span with only proposed obligations is *pending* (unit 20), read no more, awaiting its unit's confirmation |
| `Reader` source row: the proposal for every span | the last rung's: a proposal in a proposal form, when the deterministic reader and the clauses were refused |
| `Independent reviewer` row: whether a proposal matches its span | whether a formula proposal matches its span, and whether an abstention is one |
| `render_proposal` (Python-shaped) | unchanged; it serves the per-span reviewer. `restatement.py` is a second renderer of the same obligations for the unit's confirmer: one derivation, N renderers |

#### Codes Phase 2C adds

Not yet in The code table. A unit that first needs a source adds its rows to The code table (after Partition), its source to
`codes.SOURCES` and `codes.TABLE`, its name to `SOURCE_NAMES` in `tests/test_codes.py`, and moves the row count there, in the same commit.
The count is 103 now; unit 3 makes it 108, unit 5a makes it 113, unit 15 makes it 116, unit 16 makes it 119, unit 18 makes it 127 and unit 21 makes it 129 (the Confirmer's `carried` and the Clauses' `skipped`). These are the lead's
names, from Rohan's terms and the lead's five classes. The consumer of every row exists in this phase. Units 0a to 0f and 15a add no code
(a raise is a value, S15; their refusals use codes that exist, and the reader's refusal names are the `why`s of `gse_code_claims.WHYS`), so
these counts stand.

| Source | Code | Remedy | Consumer |
|---|---|---|---|
| Example compiler | compiled | the example is a known obligation (a point obligation or a history); no model call | `state.py` |
| Example compiler | syntax | refuse to start, naming the line; the person revises the example | `cli.py` |
| Example compiler | undeclared_call | refuse to start, naming the line | `cli.py` |
| Example compiler | type_mismatch | refuse to start, naming the line | `cli.py` |
| Example compiler | contradiction | refuse to start, naming both examples' lines | `cli.py` |
| Example check | consistent | the reading allows the example's outcome (or the readings are inconsistent among themselves: Phase 2S's collision); go on to confirmation | `confirm.py` |
| Example check | contradicts_example | refuse the reading, naming the example's lines; the spans that decide it go down the ladder | `read` |
| Example check | bounded | the check was cut by the ceiling: not settled, so the unit is not confirmed on this pass; the readings stay proposed, a named residual, and the pass counts against the reading budget | `read` |
| Example check | unsupported_query | the solver could not take the example's outcome as a query: handled as `bounded` | `read` |
| Example check | not_decidable | the reading cannot be decided from the example's public calls (it reads a state role or an event): a named residual of the check, not `consistent`, and it does not block confirmation; the confirmer and the observer judge it | `confirm.py` |
| Deterministic reader | read | the obligations are proposed, each with its clause; the unit's confirmer judges them | `confirm.py` |
| Deterministic reader | non_bearing | the span states no requirement the reader sees: check the abstention | `review.py` |
| Deterministic reader | refused | the 4B restates the span as clauses | `clauses.py` |
| Clauses | proposed | each clause goes through the deterministic reader | `gse_code.py` |
| Clauses | abstained | check the abstention | `review.py` |
| Clauses | unattested | re-propose for the span: a clause cites words the span does not hold | `read` |
| Clauses | skipped | the span goes to the formula rung; the detail names why (no callable to read the clauses for) | `read` |
| Confirmer | confirmed | the unit's proposed obligations become known | solver |
| Confirmer | abstained | the obligations stay proposed; open intent | `ask` |
| Confirmer | unattested | the dissent is not acted on; confirm again, within the reading budget | `read` |
| Confirmer | addition | the spans of the quoted restatement lines are read again, one rung down | `read` |
| Confirmer | omission | the spans that hold the quoted brief words are read again, one rung down | `read` |
| Confirmer | contradiction | both sets of spans are read again, one rung down | `read` |
| Confirmer | decided_but_open | the spans of the quoted restatement lines are read again, one rung down | `read` |
| Confirmer | open_but_decided | the spans that hold the quoted brief words are read again, one rung down | `read` |
| Confirmer | carried | none; the unit's other readings stand confirmed (a teacher's answer replaced one reading; the record names the source `answer`) | `state.py` |

The sources' keys in `codes.py` are `example_compiler`, `example_check`, `code_reader`, `clauses` and `confirmer`. A code name can appear under two sources
(`syntax`, `undeclared_call` and `type_mismatch` under the Proposal checker too; `proposed`, `abstained` and `confirmed` under the Reader and the
Independent reviewer): the key is the pair. The remedies of four existing rows
change in their text and consumer only, in unit 21 (their keys and the count do not change; `tests/test_codes.py` compares the text with
`codes.py`):

| Source | Code | Remedy | Consumer |
|---|---|---|---|
| Reader | abstained | check the abstention | `review.py` |
| Independent reviewer | confirmed | the obligation is confirmed by this check; with its unit's confirmation it becomes known, with the brief span as authority; it may be a premise | solver |
| Independent reviewer | dissent | the span is read again, one rung down | `read` |
| Controller | read | the span is read, or read again one rung down (the deterministic reader, else the 4B's clauses, else the 4B's formula proposal); the units that are due are confirmed | `gse_code.py`, `clauses.py`, `reader.py`, `confirm.py` |

The code for each reply of the deterministic reader is one of three. A refusal's reason is not a code, because every reason has one
remedy (the clauses): it is the `why` of the refusal, a name listed in `gse_code_claims.WHYS` (unit 12). The five dissent classes are
codes because their remedies differ: which spans are read again is in the table above and in unit 19.

#### Modules of Phase 2C

| Module | Concern | Tier | Built |
|---|---|---|---|
| `values.py`, `evaluate.py`, `terms.py`, `obligations.py`, `proposal_expr.py` | 0a: `Raised`, its evaluation, its hash and display, its sign and its collision (S15, S16) | Haiku | built |
| `solver.py` | 0b: a raise among the named values of a role (S17) | Sonnet | built |
| `separators.py`, `partition.py`, `questions.py`, `episode.py` | 0c: the outcome domain, the predictions, the regions and the question text with a raise; the episode encoding | Sonnet | built |
| `op_outcome.py`, `op_point.py`, `operators.py` | 0d: `return_or_raise` and `exception_class` on a raise obligation; every other operator leaves it alone | Haiku | built |
| `observer.py`, `render_enforcement.py` | 0e: a raise observed as an outcome, judged by the claim; a raise test rendered as `pytest.raises` | Haiku | built |
| `checker.py`, `reader.py`, `review.py` | 0f: the proposal's `raises` field (S18) | Haiku | built |
| `brief.py` | `ExampleBlock`, `Brief.examples`, the prose spans cut around the blocks | Haiku | built |
| `lifting.py` | `check_literals`: the types of a history's literals, with no lifting | Haiku | built |
| `example_compiler.py` | a doctest block to a known point `Obligation` (a single call of a declared function with a declared return, a Traceback included) or a known `HistoryObligation` test (every other block), or a refusal with its line | Haiku | built |
| `example_conflicts.py` | two examples with the same calls and different expected results | Haiku | built |
| `cli.py`, `run.py`, `record.py` | the examples compiled at the start; a refusal is exit 2; the `examples` entry | Haiku | built |
| `example_check.py` | a reading checked against the examples: `contradicts_example`, `bounded`, `unsupported_query` | Sonnet | built |
| `gse_code_lexicon.py` | L1: forms to entries, registers, the Merkle root (the label RAISE among them) | Haiku | built |
| `gse_code_tokens.py` | L2: prose to typed tokens with exact spans | Haiku | built |
| `gse_code_parse.py` | L3: tokens to conditions and predicates | Sonnet | built |
| `gse_code_sentence.py` | L3: statements and linkers | Sonnet | built |
| `gse_code_operators.py` | L4: one pure function per operator label, to the intent language's terms | Haiku | built |
| `gse_code_claims.py` | L5: claims, the commitment gate, the coverage gate, the refusal names | Sonnet | built |
| `gse_code_complement.py` | L5: "otherwise" and "anything else" | Sonnet | built |
| `gse_code_emit.py` | L6: committed claims to proposed obligations | Haiku | built |
| `gse_code.py` | the entry: `read(text, frame, lexicon)` | Haiku | built |
| `gse_code_seed.py` | the first lexicon's entries, built afresh from the old lexicon as a cheat sheet, each with a test that reads a sentence (unit 15a) | Haiku | built |
| `clauses.py` | the 4B's plain-English clauses for a refused span, each citing the span's words | Haiku | built |
| `restatement.py` | a unit's obligations in plain English, with a glossary and each line's clause | Haiku | built |
| `confirm.py` | the confirmer's sheet, reply, quote check and class | Haiku | built |
| `confirm_acts.py` | the spans a dissent sends down the ladder | Haiku | built |
| `state.py`, `next_move.py` | rungs, pending spans, units due | Sonnet | built |
| `run.py`, `cli.py` | the ladder, the confirmation, the statuses; the real instruments | Sonnet | built |
| `render_request.py`, `render_enforcement.py` | the brief's words in the request | Haiku | built |
| the corpus's briefs | the worked examples in doctest form | Haiku | built |
| the documents | SEMANTIC_COMPUTER, INTENT_LANGUAGE and these rows | Haiku | built |
| `tests/test_contract_acceptance.py` | the acceptance of the phase | Sonnet | built |

The Reader's layer modules are named `gse_code_*`, flat in `uroboros/`, so that none collides with `operators.py` (the L3 registry),
`reader.py` (the 4B proposal) or `gse_reader.py` (GSE as a source). The old `predicates` layer is not rebuilt: the intent language's
`terms.py` is the predicate language, so a second one would be a parallel structure (AGENTS.md). The operators layer emits terms.

#### Order of Phase 2C

Units 0a to 0f, the conditional raise, are first and are a chain by level: 0a (the value and its evaluation) needs only the built L1; 0b (the
solver) needs 0a; 0c (the outcome domain, the partition) needs 0b; 0d (the operators) needs 0c; 0e (the observer and the rendered test)
needs 0c; 0f (the proposal field) needs 0a. Unit 2 needs 1's interface only for its tests. Unit 3 needs 0a, 1 and 2. Unit 4 needs 3. Unit 5
needs 3 and 4. Unit 5a needs 0c, 3 and 5. Units 7 to 15 are a chain: each needs the one before it (unit 11 also needs `terms.py` and 0a, unit
14 `obligations.py`). Unit 15a needs 15: its tests read sentences through the reader, so it is built after the reader although it
completes the lexicon of unit 7. Unit 16 needs 15. Unit 17 needs L1, 0a and `proposal_expr.py`. Unit 18 needs 17. Unit 19 needs 18. Unit 20
needs 5, 15, 16, 18 and 19. Unit 21 needs 20. Unit 22 needs L7. Unit 23 needs 5 and 21. Unit 24 needs nothing. Unit 25 needs 21 and 22.
The units are built one at a time, in the order 0a, 0b, 0c, 0d, 0e, 0f, 1, 2, 3, 4, 5, 5a, 7, 8, ..., 15, 15a, 16, ..., 25, which respects every
dependency (unit 6 is withdrawn). The examples (units 1 to 5) and the confirmation (units 17 to 19) do not wait for the reader (units 7 to 15):
a fixture lexicon stands in for the seed, whose entries are unit 15a's.

#### Prompt text

Two units carry prompt text: unit 16 (the clauses' system message) and unit 18 (the confirmer's instructions). Each is the lead's draft,
written in the unit. Rohan's rule for prompt text applies (rulings, 2026-12-05): a prompt example or instruction is kept only if it
improves results on fresh held-out sentences or briefs it was not built from, against the prompt without it, and is reverted otherwise;
the held-out set is discarded after the decision; no new prompt example is added during acceptance. So: neither prompt ships with an
example turn. Their text is evaluated by the lead on the live 4B, at temperature 0 ("temp 0 is the intent here. Should be nice and
dumb"), before the phase is called done. That evaluation is a procedure (Acceptance, check 5), not a gate of the build.

#### The conditional raise, units 0a to 0f

Rohan, 2026-12-06: "Yes it should, and this is what I mean by "afresh", as you put it." The mechanism is S15 to S20 above. The units are
built first and level by level, so that each level's tests can use the one below. Every unit here changes a module that is already built
(the Built column of the module tables names it), keeps every existing test passing unchanged, and adds the tests that fail before it (the
one behaviour the phase changes, the observer's verdict on a claim that is Undefined at a raise, is not fixed by any existing test: the three
raise tests of `tests/test_observer.py` use `result == 0`, which is False at a raise and stays contradicted). No unit adds a code. In every table below, `E` is `ValueError`, `result` the callable's outcome role, and "raises E" the literal
`Lit(Raised("E"))`.

#### 2C unit 0a: `Raised`, its evaluation, its sign

Purpose. A raise is a value of the call's outcome role (S15), so that the language, the evaluator and the sign computation take it with no
new term and no new field.

Files. `uroboros/values.py`, `uroboros/evaluate.py`, `uroboros/terms.py`, `uroboros/obligations.py`, `uroboros/proposal_expr.py`,
`tests/test_values.py`, `tests/test_evaluate.py`, `tests/test_terms.py`, `tests/test_obligations.py`, `tests/test_proposal_expr.py`.
Depends on. The built L1. Haiku.

Frozen interface (additions).

```
values.Raised(exception: str)             # frozen dataclass; ValueError for an exception that is not a Python identifier
values.same(a, b)                         # Raised is same as Raised of the same exception, and as nothing else; no ValueError for it
values.sort_of(Raised("E"))               # still ValueError: a raise is no sort, and SORTS keeps its ten
values.is_raised(value) -> bool
terms.Lit(Raised("E"))                    # equality is values.same; the hash is hash(("Raised", exception))
evaluate: eq, ne, in, not_in take a Raised by values.same (also as an element of a literal container); every other operator with a
          Raised argument is Undefined("raised"); a Raised is a value a term may end in
proposal_expr.render_term(Lit(Raised("E")))      # "raises(E)": display only, not Python; parse_expr does not read it
```

Rules.

1. `evaluate` takes a `Raised` as it takes `UNLISTED` (S16) with one difference: `UNLISTED` is not a value a term can end in, a `Raised` is
   (`ifelse(c, raises(E), 1)` is a value). `Undefined("raised")` propagates as every Undefined does, the first wins.
2. `obligations.sign_at` and `sign_over` need no change in code: an outcome is allowed unless the claim is False at it, and the claim of
   `result == raises(E)` is False at every outcome but that raise. The tests below fix what that gives. `is_precondition`: an obligation
   that names the result role is never a precondition, so a raise body is not one.
3. `obligations.collision_region` needs no change in code: the pin `result == e` takes `e = Lit(Raised("E"))`, which reads no role and no
   event, and `_nearest` is None for it (its other premise is not a plain bound). A test fixes this.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `values.same(Raised("E"), Raised("E"))`; `same(Raised("E"), Raised("K"))`; `same(Raised("E"), 1)`; `same(1, Raised("E"))` | True; False; False; False, none raising |
| `values.sort_of(Raised("E"))` | ValueError; `values.SORTS` has ten names |
| `Raised("not valid")` | ValueError |
| `Lit(Raised("E")) == Lit(Raised("E"))`, and `!= Lit(Raised("K"))`, `!= Lit(1)`; their hashes | equal; unequal; consistent |
| `evaluate(eq(Role result, Lit(Raised E)), {"result": Raised("E")})` | True; with `Raised("K")`, with `5`, with `UNLISTED`: False |
| `evaluate(ne(...))` the same cases | the negations |
| `evaluate(in(Role result, Lit((Raised E, 5))), ...)` with `Raised("E")`, with `5`, with `6` | True, True, False |
| `evaluate(ge(Role result, Lit(0)), {"result": Raised("E")})`; `add(result, 1)`; `abs(result)` | `Undefined("raised")` each |
| `evaluate(or(not(ge(age, 0)), ge(result, 0)), {"age": -1, "result": Raised("E")})` | True (Kleene: the left is True) |
| `evaluate(and(ge(age, 0), ge(result, 0)), {"age": 1, "result": Raised("E")})` | `Undefined("raised")` |
| `sign_at` of `required`, applicability `lt(age, 0)`, body `result == raises(E)`, at `age = -1`, over the domain `(0, 1, Raised E, UNLISTED)` | `positive` |
| the same at `age = 5` | `silent` |
| `sign_at` of `required result >= 0`, at any input, over the same domain | `silent` (the raise and UNLISTED are not refuted: S16) |
| `sign_at` of `forbidden result == raises(E)` over the same domain | `negative` |
| `collision_region` of the pin `age < 0 -> result == raises(E)` and `age < 0 -> result == 0` | a Collision with `nearest` None |
| `is_precondition(required result == raises(E))` over the inputs `(age,)` | False |
| `render_term(Lit(Raised("E")))` and `render_term(eq(result, raises(E)))` | `raises(E)`, and the comparison with that operand written as `render_term` writes any comparison; `parse_expr` of `raises(E)` is `undeclared_call` |

#### 2C unit 0b: the solver names a raise

Purpose. The solver extends an open domain with the values the component names (its named values). A raise the component names must be
one of them, and only for a role that is compared with it (S17).

Files. `uroboros/solver.py`, `tests/test_solver.py`. Depends on. 0a. Sonnet: the extension rule decides which role takes a raise.

Frozen interface (additions; the signatures do not change).

- `_flatten` and `_named_values` keep a `Raised` (the two now skip only a value that is neither in `values.SORTS` nor a `Raised`).
- `_takes(value, sorts)`: a `Raised` is taken by a role only when the component compares that role with a raise: some `eq`, `ne`, `in` or
  `not_in` node of a premise or of the query has the role (a `Role`, or an `AtEvent` as "role@event") as one operand and, as the other, a
  `Lit` that is a `Raised` or a container that holds one. Every value of a sort is still taken by the sorts rule alone. A `Raised` listed in
  a caller's `Domain` is a member as any value is, and a closed domain is never extended.
- The blockers, the order of decision and the verdicts are unchanged.

Rules. `UNLISTED` still stands for a value no member of the component names, now including a raise of a class it does not name. Nothing in
the solver knows which role is a result role.

Tests that must fail before the unit exists (the context a function `f(age: int) -> int`, `age` a closed singleton domain, the result role an
open domain of the ints `(0, 1)`):

| Premises, query | Expected |
|---|---|
| required `age < 0 -> result == raises(E)`; query `result == raises(E)` at `age = -1` | `entailed` |
| the same at `age = 5` | `undetermined` (nothing says what happens at 5) |
| the same premise; query `result == 0` at `age = -1` | `refuted` |
| the same premise; query `result == raises(K)` at `age = -1` | `refuted` |
| required `age < 0 -> result == raises(E)` and required `age < 0 -> result == 0`, at `age = -1`; any query | `inconsistent` (a collision) |
| required `result >= 0` and required `age > 100 -> result == raises(E)`, at `age = 150`; query `result == raises(E)` | `entailed` (S16: the first premise is Undefined at the raise) |
| the same, query `result >= 0` | `unsupported_query` (the one feasible outcome is the raise, where the query is Undefined) |
| required `result == raises(E)` alone, the result domain closed `(0, 1)`, query `result == 0` | `inconsistent`: a closed domain is never extended, so the premise cannot hold |
| no premises, query `age == raises(E)`, `age` a closed singleton `(1,)` | `refuted`: an input role takes no raise |
| required `result in (raises(E), 5)`, query `result == raises(E)` | `undetermined` (the result role takes `Raised("E")`, and 5) |
| every existing test | passes unchanged |

#### 2C unit 0c: the outcome domain, the partition, the questions and the episode

Purpose. A raise is one more outcome of a call at a probe, so that DOF⁺, DOF⁻, open, DOF⁰ and collision are computed over it with no
second mechanism (S17).

Files. `uroboros/separators.py`, `uroboros/partition.py` (tests only, unless a test finds otherwise), `uroboros/questions.py`,
`uroboros/episode.py`, `docs/EPISODE.schema.json` (only if it lists value tags), `tests/test_separators.py`, `tests/test_partition.py`,
`tests/test_questions.py`, `tests/test_episode.py`. Depends on. 0b. Sonnet.

Frozen interface (additions).

- `separators._raised(term_list) -> list`: every `Raised` that a literal of the terms is, or holds in a container, in first-occurrence order,
  deduplicated by `values.same`. It is separate from `_literals`, which keeps to the sorts (so `_of_sort` never meets a `Raised`).
- `_Expression._domains`: the output role's domain is `_domain_of(sort, pool, fresh)` followed by the raises of `_raised` over the target set
  and the rival set, appended after the sort's values, so that a probe's values and fresh values keep their order. An input role's domain is
  unchanged (a closed singleton). The result role of a unit with no return role has no domain, as now.
- `_History._domains` is unchanged: a history's raise stays an expectation, compared outside the solver (the existing rule).
- `Prediction.allowed` may hold `Raised("E")`. `Region.allowed` and `Region.domain` may hold it. `episode.encode` of a `Raised` is the
  dataclass tag of its qualified name with the field `exception`, and `decode` returns an equal value (the existing dataclass path; a test
  fixes it, and the schema lists the tag if it lists any).
- `questions.py`: an outcome that is a `Raised` is shown to the person as `raises E` (the text next to `UNLISTED_TEXT`), in each reading's
  predicted outcome and where a claim is rendered; a `Raised` is never shown by `repr`.

Rules.

1. `_decided` asks `eq(result, value)` of each member of the domain, `Raised` members included, and the unlisted query is `not_in(result,
   all members)`: unchanged code, which now reaches the raises.
2. A unit whose scope callable has no return role (S19) has no result role, so a raise obligation of it has no region, as an obligation of
   it has none now.
3. `plan` and `sigma`: a raise rival is separated, and covered, as any value rival is. No new direction.
4. The partition table is read as before, so over a domain of at least two outcomes, one outcome allowed is `dof_plus`.

Tests that must fail before the unit exists, on `def f(age: int) -> int`:

| Premises (known) | At | Expected |
|---|---|---|
| `age < 0 -> result == raises(E)` | `age = -1` | domain holds `Raised E`, `UNLISTED` and the ints; allowed `(Raised E,)`; class `dof_plus`; the premise's sign `positive` |
| the same | `age = 5` | no premise speaks there: allowed is the whole domain; `dof_zero` |
| `age < 0 -> result == raises(E)` and `result >= 0` | `age = -1` | allowed `(Raised E,)`; `dof_plus` (S16: no collision); the second premise's sign `negative` |
| `age < 0 -> result == raises(E)` and `age < 0 -> result == 0` | `age = -1` | allowed `()`; `collision`; deciding both ids |
| the same collision, grouped | | one Group; the repair rivals of Phase 2S are generated as for a value collision (the yield of each premise, "the example yields" when one is an example, and the exclusion of the region), with no minimal-yield rival since `nearest` is None |
| `forbidden age < 0 -> result == raises(E)` | `age = -1` | the raise is refuted, the ints and `UNLISTED` allowed; `dof_minus` |
| a rival of `open age < 0 -> result == raises(E)` generated by `exception_class` (0d), pending | `age = -1` | `open`; the rival's prediction shows `Raised K` allowed |
| `age < 0 -> result == 7` only (nothing names a raise) | `age = -1` | the domain holds no `Raised`; allowed `(7,)`; `dof_plus` |
| a history unit with a raise expectation | | its outcome, domain and region are what they were |
| a question at a probe where one reading predicts `Raised E` and the other `0` | | the question text says `raises E` and `0`, never `Raised(exception=...)` |
| `episode.encode` of a ProbeOutcome and a Region holding a `Raised`, then `decode` | | equal values, `Raised` retained |
| every existing test | | passes unchanged |

Corrections made in the build (2026-12-06, the lead's decisions). (1) A known premise has no pending rival, and one allowed outcome is
`dof_plus` before `open` (rule 4), so the rival row is of an `open` premise, whose region at the probe is `open`. (2) The domain at
`age = -1` also holds `-1`, a value a literal of the unit names, which `result >= 0` refutes, so the second premise's sign is `negative`,
not `silent`; the outcome allowed, the class and the absence of a collision are as stated. (3) A claim shown to the person in a question
reads `raises E` (`questions._shown`); `render_term` keeps `raises(E)` for every other display.

#### 2C unit 0d: the operators on a raise

Purpose. `return_or_raise` and `exception_class` act on a raise stated in an expression obligation as they act on a raise expectation of a
history (S20), and no other operator touches a raise.

Files. `uroboros/op_outcome.py`, `uroboros/op_point.py`, `uroboros/operators.py` (only if a helper is needed), `tests/test_op_outcome.py`,
`tests/test_op_point.py`, `tests/test_rivals.py`. Depends on. 0c. Haiku.

Rules.

1. A *raise body* is an expression obligation whose body is `eq(Role result, Lit(Raised E))` or `eq(Lit(Raised E), Role result)`, or `ne` of
   either. The exception names an operator may use are `STANDARD_EXCEPTIONS` and the classes the obligation names, as for a history.
2. `exception_class` on a raise body: one variant per exception name other than E, replacing the literal. Site `body`. Footprint `raise`.
   On any other obligation it is as now (a history's raise expectation).
3. `return_or_raise` on a raise body `eq`: one variant, the raise removed, whose body is `ne` of the same operands (the call may return
   or raise some other class: the rival "it does not raise E here"). On a `ne` raise body: one variant, `eq` (the call raises E). Footprint
   `raise`, `return`. An obligation that is not a raise body has no variant from either operator: a raise is not invented for an obligation
   that names none, as for a history, which uses only the exception names it holds (an `inapplicable` result, as the operators give now).
4. Every other operator leaves a `Raised` literal as it is: `exact_type`, `result_relation` and every operator that varies literals see no
   neighbour of a raise. `point_rivals` is unchanged: for a raise body its rival at a probe is `ifelse(<inputs equal the probe>, not(body),
   body)`, "the call does not raise E at this input", and its prediction reads the domain of 0c. `op_point` skips no raise obligation.

Tests that must fail before the unit exists, on `def f(age: int) -> int`:

| Obligation | Expected |
|---|---|
| `age < 0 -> result == raises(E)`, `exception_class` | variants for `KeyError`, `IndexError`, `TypeError`, site `body` |
| the same, `return_or_raise` | one variant, body `result != raises(E)` |
| `age < 0 -> result != raises(E)`, `return_or_raise` | one variant, body `result == raises(E)` |
| `age < 0 -> result == 0`, `return_or_raise` and `exception_class` | no variant; the operators' usual `inapplicable` result |
| `age < 0 -> result == raises(E)`, `exact_type`, `result_relation`, the other registered operators | no variant changes the literal `raises(E)`; no ValueError |
| `point_rivals` of `age < 0 -> result == raises(E)` with a probe at `age = -1` | one rival, site `point/age=-1`; its body at `-1` is `not(result == raises(E))` |
| `point_rivals` of a precondition `age >= 0` | as now: one `inapplicable` entry |
| every existing test | passes unchanged |

#### 2C unit 0e: the observer sees a raise as an outcome

Purpose. The observer binds the result role to what the call did, a returned value or a raise, and judges the claim by `evaluate` (S16). A
test for a raise is rendered as the Python a test would be.

Files. `uroboros/observer.py`, `uroboros/render_enforcement.py`, `tests/test_observer.py`, `tests/test_render_enforcement.py`.
Depends on. 0c. Haiku.

Rules.

1. `observer._judge_raise` becomes: the claim is evaluated over the probe's inputs plus the result role bound to `Raised(<observed class>)`.
   `True` is `passed`. `False` is `contradicted`. `Undefined` whose reason is `raised` is `passed` ("the claim says nothing of a raise",
   S16). Any other Undefined is `contradicted`. The detail of a contradiction by a raise is `the call raised <E>`, as it is. A forbidden obligation's claim is `not(body)` and is judged
   the same, so a forbidden body that is not realized passes.
2. A history test is judged as now: its raise expectation holds when that event raised the named class.
3. `render_enforcement` of an expression test whose checked claim (the body alone, or `not(body)` when forbidden, where the applicability
   holds at the probe, else the claim) is `result == raises(E)` renders `with pytest.raises(E):` around the call, with no assignment of the
   result and no assert. A claim `result != raises(E)` or `not(result == raises(E))` renders the call inside `try`/`except E`, ending in
   `pytest.fail("the call raised E")`. A claim that names a `Raised` in any other shape is a ValueError naming it, as a state read at an
   event is. A claim that names none is rendered as now. `render_request` shows the same text (one derivation).

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| a test of `age < 0 -> result == raises(E)` at `age = -1`; the code raises `ValueError` | `passed` |
| the same, the code returns `0` | `contradicted`, detail names the returned value |
| the same, the code raises `KeyError` | `contradicted`, detail `the call raised KeyError` |
| a test of `result >= 0` (applicability true), the code raises `ValueError` | `passed`, detail "says nothing of a raise" |
| a test of `result >= 0`, the code returns `-1` | `contradicted` |
| a test of `forbidden result == raises(E)`, the code returns `3` | `passed` |
| the same, the code raises `E` | `contradicted` |
| a test of `result == 5`, the code raises `E` | `contradicted` (False, not Undefined) |
| a test of `age < 0 -> result == raises(E)` at `age = 5` (applicability false), the code returns | `passed` |
| a history test with a raise expectation | as now |
| render of the first test above | `with pytest.raises(ValueError):` then the call; no `assert` |
| render of `forbidden result == raises(E)` | the `try`/`except` form ending in `pytest.fail` |
| render of `result == raises(E) or result == 0` | ValueError naming the term |
| every existing test | passes unchanged |

#### 2C unit 0f: the proposal's `raises` field

Purpose. The last rung can state a conditional raise as a constrained field, not as an expression (S18). Python has no expression that
means "raises", and AGENTS.md forbids a grammar of our own.

Files. `uroboros/checker.py`, `uroboros/reader.py`, `uroboros/review.py`, `tests/test_checker.py`, `tests/test_reader.py`,
`tests/test_review.py`. Depends on. 0a. Haiku. The instruction sentence about `raises` in the reader's system message is prompt text: it is
the lead's draft and is kept only by the held-out rule (Prompt text); the field, the schema and the checker are not prompt text.

Frozen interface (additions).

- `checker.Entry(span_id, sign, scope, event, form, body, when, raises=None)`: a fourth optional field after `when`; `raises` is None or an
  exception class name.
- `reader`: the entry's JSON schema gains `"raises": {"type": ["string", "null"]}`, optional, as `when` is; `ENTRY_KEYS` is unchanged.
- `review.render_proposal` shows `raises: E` in place of `body:` when the entry has it, and `when:` as it does.

Rules. In the order of refusal, after the scope and before the body: an entry with `raises` set and `form` history is `unsupported_form`
("raises applies to expressions only"); with a non-empty body is `unsupported_form` ("an entry has a raises or a body"); a `raises` that is
not an identifier that is a built-in exception or ends in `Error` or `Exception` is `undeclared_call` naming it; at a scope with no result
role (a class, a module, a callable with no declared return: S19) is `unsupported_form` ("no outcome to raise from"). Admitted: the
obligation's body is `eq(Role(result role, its sort), Lit(Raised(raises)))`, its applicability the `when` term as for any expression, its
sign the entry's.

Tests that must fail before the unit exists, on `def f(age: int) -> int`:

| Entry | Expected |
|---|---|
| form `expr`, scope `m.f`, sign `required`, body "", `when` `age < 0`, `raises` `ValueError` | `admitted`; body `eq(result, raises(ValueError))`, applicability `lt(age, 0)` |
| the same with sign `forbidden` | `admitted`, sign forbidden |
| the same with body `result == 0` | `unsupported_form` |
| `raises` `"valid"` | `undeclared_call` |
| `raises` on a form `history` entry | `unsupported_form` |
| `raises` at a class scope, and on a callable with no declared return | `unsupported_form` |
| an entry with no `raises` key | as before |
| the reader's schema | validates an entry with `raises` null and one with a string |
| `render_proposal` of the admitted entry | shows `when: (age < 0)` and `raises: ValueError`, no body line |

#### 2C unit 1: `brief.py`, the example blocks

Purpose. A brief carries worked examples in doctest form. `brief.py` finds them, and cuts the prose spans around them.

Files. `uroboros/brief.py`, `tests/test_brief.py`. Depends on. L2 (`brief.py`).

Where examples sit. In the brief's text, as blocks of lines, beside the prose. A block is a maximal run of consecutive non-blank lines
that begins with a prompt line. A blank line ends it, so a prose sentence after a block follows a blank line.

```
Prices are whole cents.

>>> price_after(1000, 10, 50)
850
>>> price_after(100, 100, 0)
0

pop raises IndexError on an empty stack.
```

A `>>>` line always begins a block unless a block is open. A prose sentence after a block follows a blank line, as in doctest: a line
directly after a block's last line is part of the block, as expected output.

Frozen interface (additions; pure).

```
ExampleLine(kind: str, text: str, start: int, end: int)      # frozen
    kind: "prompt" (a line that begins, after its indentation, with ">>>" and then a space or the end of the line),
          "continuation" ("..." and then a space or the end of the line, directly after a prompt or another continuation),
          "expected" (any other non-blank line of the block).
    text: the line without its indentation and its ">>> " or "... " prefix (an expected line: without its indentation).
    start, end: half-open offsets into Brief.text of that text.
ExampleBlock(id: str, start: int, end: int, lines: tuple[ExampleLine, ...])    # frozen
    id: "x1", "x2", ... in text order. start: the offset of the first line's own text (its ">>>"), end: the end of the last line's text.
cut_example_blocks(text: str) -> tuple[ExampleBlock, ...]
cut_prose_spans(text: str, blocks: tuple[ExampleBlock, ...]) -> tuple[Span, ...]
line_of(text: str, offset: int) -> int          # the 1-based line number of an offset
Brief(text, spans, declarations, examples=())     # a fourth field with the default ()
read_brief(text, module, declarations_source) -> Brief      # examples = cut_example_blocks(text); spans = cut_prose_spans(text, examples)
```

Rules.

1. `cut_example_blocks`: split at "\n". A line whose stripped text starts with ">>>" followed by a space or the end of the line opens a
   block, unless a block is open, when it is a prompt line of that block. Inside a block, a line is a prompt, a continuation or expected
   as defined above; a `...` line after an expected line is expected. A blank line (empty or only whitespace) closes the block. A `>>>`
   line is never expected output. Indentation is free and may differ between lines.
2. `cut_prose_spans`: with no blocks it is `cut_spans(text)`. Otherwise each maximal stretch of text outside the blocks is cut by
   `cut_spans` on its own, offsets shifted back into `text`, and the spans are numbered `s1`, `s2`, ... in text order across the stretches.
   A block is masked, not removed: the text is unchanged, so `span.text == text[span.start:span.end]` for every span, and no span
   overlaps a block.
3. `cut_spans(text)` keeps its signature and behaviour. A brief with no `>>>` line reads exactly as before.

Tests that must fail before the unit exists (`tests/test_brief.py`):

| Text | Expected |
|---|---|
| `"A.\n\n>>> f(1)\n2\n\nB.\n"` | one block `x1`: lines prompt `f(1)`, expected `2`; spans `A.` and `B.`, ids `s1`, `s2` |
| `">>> s = S()\n... \n>>> s.get()\n1"` (a continuation line after a prompt) | one block, lines prompt, continuation, prompt, expected |
| `">>> f(1)\n2\n>>> f(2)\n3"` | one block of four lines; the second prompt is in the same block |
| `"  >>> f(1)\n  2"` | one block; the prompt's `text` is `f(1)`, its `start` the offset of `f` |
| `">>>f(1)"` (no space) | no block; the line is prose |
| `"A.\n>>> f(1)\n2\nB."` | one block of three lines: prompt `f(1)`, expected `2`, expected `B.` (no blank line ends it); one span, `A.` |
| a brief with no `>>>` | `examples == ()` and `spans == cut_spans(text)` |
| every case above | `span.text == text[span.start:span.end]`; no span overlaps a block; `Brief("t", (), decl)` still builds |
| `line_of("a\nb\nc", 4)` | 3 |

(The sixth row fixes a rule that is easy to read the other way. Prose after an example needs a blank line.)

#### 2C unit 2: `lifting.check_literals`

Purpose. An example's literals stay literal, so the compiler needs the type check of lifting without its lifting.

Files. `uroboros/lifting.py`, `tests/test_lifting.py`. Depends on. L2 (`lifting.py`). `lift` and its tests do not change.

Frozen interface (addition; pure).

```
check_literals(history: histories.History, decl: brief.Declarations) -> tuple[str, str]
    (code, detail): code is one of "admitted", "type_mismatch", "undeclared_call"; detail is "" when admitted.
```

Algorithm. For each call in order, with the callable found as `_Lifter._callable` finds it (a receiver is a constructed instance, else the
function or class by name):

1. The callable is not declared, or its receiver is not a constructed instance: `undeclared_call`, the call and the name.
2. More positional arguments than declared parameters: `undeclared_call`, "more positional arguments than declared parameters".
3. A parameter without a default that no positional argument and no keyword fills: `undeclared_call`, "argument <name> is missing" (the
   lead to confirm: the checker's codes have no arity code, and a call the signature cannot take could never run).
4. For each literal argument (a `Lit`) and its declared parameter: a sort `""` accepts any literal; a sort in `values.SORTS` that differs
   from the literal's sort is `type_mismatch` with the message of `_check_sort` (an int literal for a float parameter is accepted; a
   bool is never an int); a literal for which `values.sort_of` raises ValueError is `type_mismatch` naming the value.
5. The first refusal in call order is returned.

Tests that must fail before the unit exists, on `def price_after(price: int, percent_off: int, coupon: int) -> int` and a class
`Store` with `def put(self, key: str, value: int) -> None`:

| History | Expected |
|---|---|
| `price_after(1000, 10, 50)` | `admitted` |
| `price_after(1000, 10, "50")` | `type_mismatch`, naming `coupon` and `str` |
| `price_after(1000, 10)` | `undeclared_call`, "argument coupon is missing" |
| `price_after(1, 2, 3, 4)` | `undeclared_call`, "more positional arguments" |
| `price_after(price=1, percent_off=2, coupon=3)` | `admitted` |
| a parameter annotated `float` given `3` | `admitted` |
| a parameter annotated `int` given `True` | `type_mismatch` |
| an unannotated parameter given any literal | `admitted` |
| a method call on a name no earlier call constructed | `undeclared_call` |
| every existing test of `lift` | passes unchanged |

#### 2C unit 3: `example_compiler.py`

Purpose. Each example block becomes a known obligation (a point obligation or a history) with no model call, or a refusal that names its line.

Files. `uroboros/example_compiler.py`, `uroboros/codes.py`, `tests/test_example_compiler.py`, `tests/test_codes.py` (the five rows of Example
compiler in The code table, the source `example_compiler`, count 108). Depends on. Units 0a, 1 and 2; `proposal_history.py`.

Frozen interface.

```
SOURCE = "example_compiler"
Group(line: int, source: str, expected: tuple[str, ...], expected_line: int)    # frozen
    line: the 1-based line number of the group's first prompt line. source: the prompt line and its continuations, joined by "\n".
    expected: the group's expected lines, in order. expected_line: the 1-based line number of the first expected line, else 0.
Compiled(block_id: str, code: str, obligation: Obligation | HistoryObligation | None, history: History | None, detail: str, line: int)    # frozen
    code: a code of codes.codes_of("example_compiler"): compiled, syntax, undeclared_call, type_mismatch (contradiction is unit 4's).
    obligation: the point obligation or the HistoryObligation when compiled; history: the parsed history, kept for both forms. detail: "" when compiled. line: 0 when compiled, else the refused line.
groups(block: ExampleBlock, text: str) -> tuple[Group, ...]
lower(groups: tuple[Group, ...]) -> str                  # the straight-line Python; ValueError(line, detail) names a lowering refusal
compile_block(block: ExampleBlock, brief: Brief) -> Compiled
compile_all(brief: Brief) -> tuple[Compiled, ...]        # one per block, in block order
```

Algorithm of `compile_block`.

1. `groups`: a group is a prompt line and the continuation lines after it; the expected lines that follow, up to the next prompt, are its
   expected.
2. `lower` (the lead's decision S4: one history grammar). For each group, in order:
   - no expected lines: the source as it stands.
   - the first expected line starts with `Traceback`: the exception is the last expected line, read as `Name` or `Name: message`
     (`Name` an identifier, or dotted, of which the last part is taken); the message is ignored (S3). The lowered text is
     `with raises(Name):` and then the source indented by four spaces. The source must be one call (no assignment): else `syntax`.
   - otherwise: the expected lines joined by "\n" must be accepted by `ast.literal_eval`, else `syntax` at the first expected line
     ("an expected value is a Python literal"). The source must be one expression (not an assignment, not a statement with no value),
     else `syntax` ("an expected value follows a statement that has no value"). The lowered text is `assert <source> == <expected>`.
   Expected `None` is `== None`.
3. A block with no expected line and no Traceback in any group states nothing: `syntax`, "an example states nothing: no expected
   value and no Traceback", at the block's first line (S2).
4. The text is parsed with `proposal_history.parse_history(text, brief.declarations)`. Its refusals: `syntax`, `undeclared_call` and
   `type_mismatch` pass through with their detail; `unsupported_form` is reported as `syntax` with its detail (the doctest form has no
   statement outside calls, assignments of calls and expressions). Then `lifting.check_literals` on the history; its refusal passes through.
5. The refused line is that of the first group at which a prefix of the block's groups is refused (parse the first k groups lowered
   alone, for k = 1, 2, ...; the first k that refuses names group k); a lowering refusal carries its own line.
6. **The point obligation** (decision 9). A block that is exactly one group, whose source is a call, as an expression statement, of a declared
   top-level function that has a declared return sort, with every declared parameter given as a literal (by position or by keyword) and an
   expected value or a Traceback, is a point obligation: `Obligation(block.id, "required", eq(Role(result_role, return_sort), Lit(expected)),
   Scope(Unit("function", (module, name))), "known", Provenance("brief", (block.start, block.end)), applicability=A)`, where `A` is
   `eq(Role(p, sort), Lit(v))` for the parameters in declared order, joined by `and` when there are two or more, and `Lit(True)` for none.
   For a Traceback the expected value is `Raised(Name)`, the class of step 2 (S15), so the body is `eq(Role(result_role, return_sort),
   Lit(Raised(Name)))`: the example says the call raises that class at those inputs. `result_role` is `brief.roles_for`'s return role. It is
   built from the parsed history, whose arguments are literals; their types were checked by `check_literals`. Every other block is a history
   (step 7): several groups, a method, a class, and a function with no declared return, a Traceback included (S19).
7. The unit of the scope of a history. The history's calls are scanned: a constructor call of a declared class, or a call whose receiver is a result of
   one, names that class. Exactly one class named: `Scope(Unit("class", (module, Class)))`. None, or more than one: `Scope(Unit("module", (module,)))`.
8. The history obligation: `HistoryObligation(block.id, "required", history, (), (), scope, "known", Provenance("brief", (block.start, block.end)))`.
   The id is the block's id, `x1`, `x2`, ... Literals stay literal: the history is the parsed one, with `params == ()`.
9. **Decision made in the build (the lead, 2026-12-06): a unary minus on a numeric constant is the literal.** After step 4 the parsed
   history's call arguments and expectation terms are folded: `neg` of a `Lit` that is an int or a float (a bool is not a number here) is
   `Lit` of the negated value, as `ast.literal_eval` reads `-1` and `-1.5`; nothing else is folded (`-(1 + 2)`, `-x` and a double
   negation stay as parsed). So `band(-1)` is a point example (step 6). Ruling of the lead, 2026-12-06: the same reading holds inside a list,
   tuple, set or dict display (`normalize_scores([-10, 0, 10])`), which `proposal_expr` reads as a display element, so the reading of a
   proposal's display is the same too.

Tests that must fail before the unit exists. Declarations of the stress corpus: `discount_price` (the function `price_after` above) and
`min_stack` (the class `MinStack` with `push`, `pop`, `peek`, `smallest`, `size`).

| Block | Expected |
|---|---|
| `>>> price_after(1000, 10, 50)` then `850` | `compiled`; id `x1`; a point `Obligation`: required, body `result == 850`, applicability `price == 1000 and percent_off == 10 and coupon == 50`, scope function `("discount_price","price_after")`, status `known`, provenance the block's span; `history` is the one-call history |
| the same with keyword arguments in another order | the same obligation (applicability in declared order) |
| a call that leaves a defaulted parameter out | a `HistoryObligation`, scope `module`, params `()` |
| two calls of `price_after` in one block, each with a result | two point `Obligation`s, ids `x1.1` and `x1.2` (decision 2 after the acceptance); a block with an assignment, a bare call, a method or a function with no declared return stays one `HistoryObligation` |
| `price_after(1, 2, 3)` with a Traceback `ValueError` | a point `Obligation`: required, body `result == raises(ValueError)`, applicability `price == 1 and percent_off == 2 and coupon == 3`, scope function, status `known`; `history` is the one-call history with its raise expectation |
| a declared top-level function with no return annotation, with a Traceback | a `HistoryObligation` with a raise expectation (S19) |
| `price_after(1, 2, 3)` then a Traceback, and a second call in the block | two point `Obligation`s, the first a raise (decision 2 after the acceptance) |
| a method call on `MinStack`, a value or a Traceback | a `HistoryObligation` (never a point obligation) |
| `>>> s = MinStack()`, `>>> s.push(5)`, `>>> s.size()` then `1`, `>>> s.pop()` then `5`, `>>> s.pop()` then `Traceback (most recent call last):` then `IndexError` | `compiled`; scope `class` `("min_stack", "MinStack")`; lowers to `s = MinStack()`, `s.push(5)`, `assert s.size() == 1`, `assert s.pop() == 5`, `with raises(IndexError):` / `    s.pop()` |
| `>>> s.push(5)` then `>>> s.size()` then `1` (no constructor line) | `compiled`; the implicit constructor event `e0` of `proposal_history` |
| a Traceback with `  File "x", line 1` between header and `IndexError: empty stack` | `compiled`; the message is ignored |
| `>>> price_after(1000, 10, "50")` then `850` | `type_mismatch`, line 1 |
| `>>> price_after(1000, 10)` then `850` | `undeclared_call`, line 1, "argument coupon is missing" |
| `>>> mystery(1)` then `2` | `undeclared_call`, line 1 |
| `>>> price_after(1, 2, 3` then `4` | `syntax`, line 1 |
| `>>> price_after(1, 2, 3)` with no expected line | `syntax`, "an example states nothing" |
| `>>> price_after(1000, 10, 50)` then `thirty` | `syntax`, the line of `thirty` |
| two groups, the second refused | the line is the second group's prompt line |
| `>>> x = price_after(1, 2, 3)` then `4` | `syntax`, "an expected value follows a statement that has no value" |
| `compile_all` on a brief with no example block | `()` |
| every compiled obligation | `status == "known"`, authority `brief`, the span equals `(block.start, block.end)`, no model call (the unit imports no model module) |

#### 2C unit 4: `example_conflicts.py`

Purpose. Two examples that make the same calls and expect different results contradict the brief. "Only conflicting expectations after
identical prefixes contradict the contract" (the earlier system's rule, `state_contract`).

Files. `uroboros/example_conflicts.py`, `tests/test_example_conflicts.py`. Depends on. Unit 3. The code `contradiction` is unit 3's row.

Frozen interface.

```
Conflict(first: str, second: str, event: str, detail: str)      # frozen: the two block ids, the event of the first, one sentence
conflicts(compiled: tuple[Compiled, ...], brief: Brief) -> tuple[Conflict, ...]
```

Algorithm. A point obligation is keyed by `Compiled.history`, the one-call history it was built from, so the two forms compare. For each compiled block and each expectation of its history (a return or assert of the form `result == literal`, or a raise)
at event `e_k`, the key is the calls of the history up to and including `e_k`, each as (the class and name called, the arguments as
literal values, the keyword arguments as sorted pairs); a role standing for an earlier call's result is written `r<position>` by the
position of that call, so equal sequences have equal keys. The expected is ("value", v) or ("raise", ClassName). Two expectations with
equal keys and unequal expecteds (values compared by `values.same`; a value and a raise are unequal) are a Conflict, in the order of the
blocks. Blocks that are not compiled are skipped. `detail` names both blocks and their first lines: `x1 (line 3) and x3 (line 9) make
the same calls and expect 3 and 4`.

Tests that must fail before the unit exists:

| Compiled blocks | Expected |
|---|---|
| `price_after(1,2,3) == 4` and `price_after(1,2,3) == 5` | one Conflict |
| the same two with equal expecteds | none |
| `s.push(1); s.size() == 1` and `s.push(1); s.push(2); s.size() == 2` | none: different calls |
| `s.size() == 0` and `s.push(1); s.size() == 1` | none |
| `s.pop()` raises IndexError and `s.pop() == 3` on a fresh receiver | one Conflict (a raise and a value) |
| `1` against `True` | one Conflict (`values.same` is exact-typed) |
| a refused block among them | skipped |

#### 2C unit 5: the examples at the start of a run

Purpose. The examples are compiled before any model call. A refused one stops the run before it starts.

Files. `uroboros/cli.py`, `uroboros/run.py`, `uroboros/record.py`, `tests/test_cli.py`, `tests/test_acceptance.py`,
`tests/test_record.py`. Depends on. Units 3 and 4. An exception to "one unit is one module" for the reason of Phase 2S's: a refusal, a
field and a record kind cannot land without their call sites. One commit.

Frozen interface.

- `cli._intake` compiles `example_compiler.compile_all(brief)` and `example_conflicts.conflicts`. Any refused block, and any conflict, is
  collected, and `ValueError` is raised naming every one, one per line: `brief line 12: syntax: <detail>` or `brief lines 3 and 9:
  contradiction: <detail>`. The run does not start (exit 2: Starting). The compiled obligations are returned with the brief.
- A point example is a premise like any other: `run._plan_rivals` varies it and `op_repair` may offer "the example yields". Nothing excludes it.
- `run.Run` takes `examples: tuple[Compiled, ...] = ()`. `run._obligations` returns the prose obligations, then the compiled examples'
  obligations in block order, then `run.added`. An example is never replaced by an answer (`run.replaced` has no key of an example id).
- `record.KINDS` gains `examples`. `cli._start` appends one `examples` entry after `ceiling` and before any model call, payload
  `{"blocks": [{"id", "line", "code", "obligation"}, ...]}` (`obligation` the id, or null).
- `uroboros --help` is unchanged.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| a brief with a `price_after(1000, 10, "50")` block | `cli.main` returns 2; stderr names the line and `type_mismatch`; the `--out` directory holds no record |
| two contradicting blocks | exit 2; stderr names both lines and `contradiction` |
| a brief of examples only, with fake instruments that fail the test if any model instrument is called | the `examples` entry is in the record before any other kind but `ceiling`; no `reply`, `question` or `request` entry is a model call of reading; the examples' obligations are in the State's confirmed set; a point example is in the solver's premises |
| a brief with prose and examples | `state.confirmed` holds the examples' obligations, ids `x1`..., and the prose obligations come before them in `State.obligations` |

#### 2C unit 6: withdrawn (no basis layer)

The draft had a basis layer (`gse_code_basis.py`: banks, primes, a fingerprint). The lead's decision 12 removes it: nothing in this phase
consumes it, and the lexicon's entries carry no decomposition. GSE's HDC substrate is a floor under similarity, which this phase does not
use (Communicating Determinism §9 item 2). A later phase that needs similarity builds it with its consumer. The unit number is kept so the
others keep theirs.

#### 2C unit 5a: `example_check.py`

Purpose. Every proposed reading is checked against the examples before it is confirmed, deterministically (decision 10). Rohan,
2026-12-05: "What they propose needs to be checked to ensure it does not violate a requirement that has been established". An example is
brief authority, so a reading that cannot give an example's stated outcome at its input is refused, by name, with the example's lines.

Files. `uroboros/example_check.py`, `uroboros/codes.py`, `tests/test_example_check.py`, `tests/test_codes.py` (the five rows of Example
check, the source `example_check`, count 113). Depends on. Units 0c, 3 and 5; `solver.py`, `separators.py`. Tier Sonnet.

Frozen interface.

```
SOURCE = "example_check"
Finding(example_id: str, code: str, deciding: tuple[str, ...], detail: str)       # frozen
    code: a code of codes.codes_of("example_check"): consistent, contradicts_example, bounded, unsupported_query, not_decidable. deciding: the ids of the prose obligations that decide it.
check(unit_obligations: tuple, examples: tuple, brief: Brief, ceiling: int) -> tuple[Finding, ...]      # one per example, in block order
```

Rules. `unit_obligations` are the unit's prose obligations, proposed or known, and the answer-made ones; `examples` are the compiled
obligations of the brief (units 3), never part of `unit_obligations`. An example whose scope is not the unit's is skipped.

1. A point example: the solver is asked `decide(query = the example's body, premises = unit_obligations + one extra premise, a required
   obligation whose body is the example's applicability, which pins its inputs)`, with the planner's domains and the ceiling. The verdict
   `refuted` (the readings force a result other than the example's at that input) is `contradicts_example`, `deciding` the prose ids among
   the verdict's deciding premises, `detail` "contradicts the example at brief line a to b". `inconsistent` is
   a collision between the readings themselves and is Phase 2S's, so it is `consistent`. `bounded` and `unsupported_query` are their own
   codes (the lead's decision, 2026-12-06, on Rohan's 2026-12-05 "What they propose needs to be checked to ensure it does not violate a
   requirement that has been established", and the rule that a bound "stays open and is never treated as settled"): the example's outcome is
   not checked, so the readings are not passed. `detail` names the solver's code and the example's lines. Every other verdict is `consistent`. An example whose
   outcome is a raise is checked the same way: its body is `result == raises(E)`, the solver names the raise (unit 0b), and a reading that
   returns a value at that input refutes it, as a reading that raises another class does.
2. A history example: the outcomes the unit's readings allow at the example's probe, `Probe(("history", id), (), "history", events)`, by
   `separators.outcomes_at` (the existing prediction over the example's calls); the example's stated outcome must be among them, else
   `contradicts_example`. Where the separators cannot take the readings' expression obligations at a history probe's calls, the unit stops and
   reports (Tiers); it adds no mechanism.
3. The lead's rule, "with the unit's known premises", is read as the unit's readings, proposed or known. A reading is checked alone only
   when the unit has one: a faithful "the percentage is taken off first, then the coupon" formula contradicts the example `(1000, 50, 600) -> 0`
   until the sentence "The result is never below zero." is among the premises, so the check runs once every span of the unit is read.

Tests that must fail before the unit exists, on `def band(n: int) -> int`, with the example `band(11) -> 7`:

| Readings | Expected |
|---|---|
| `n < 12 -> result == 5` | `contradicts_example`, deciding that reading's id |
| `n < 10 -> result == 5` and `n >= 10 -> result == 7` | `consistent` |
| `n < 5 -> result == 1` (silent at 11) | `consistent` |
| on `price_after`, `result == price - price * percent_off // 100 - coupon` with the example `(1000, 50, 600) -> 0` | `contradicts_example` |
| the same plus `result >= 0` | `consistent` (the readings are inconsistent at that input: Phase 2S's collision) |
| a history example against a reading that forbids its stated outcome | `contradicts_example` |
| with the example `band(-1)` raising `ValueError`: the reading `n < 0 -> result == 0` | `contradicts_example`, deciding that reading's id |
| the same example: the reading `n < 0 -> result == raises(ValueError)` | `consistent` |
| the same example: the reading `n < 0 -> result == raises(KeyError)` | `contradicts_example` |
| the same example: the reading `result >= 0` alone | `consistent` (S16: it says nothing at a raise) |
| the example `band(11) -> 7` and the reading `n > 10 -> result == raises(ValueError)` | `contradicts_example` |
| a bound reached | `bounded`, not `consistent`; the detail names the example's lines |
| the solver's `unsupported_query` for the example's body | `unsupported_query` |
| no example | `()` |

Decisions made in the build (the lead, 2026-12-06; each can be overruled by a ruling).

- The planner's domains come from `separators.expression_domains(brief, declared, premises, extra, assignment, ceiling) -> (Unit, dict)`,
  a public function; `example_check.py` reaches no private name.
- A detail naming one line reads "line 5"; a range reads "line 3 to 4".
- An example that no reading's scope reaches has no `Finding`. A method-scoped reading counts as reaching a history example whose scope
  is the method's class or the module.
- A history example against an expression obligation scoped to a method. An obligation that reads only that method's parameters and
  its result role (no state role, no event) is evaluated, as its claim (`obligations.claim`), at each call of the example that
  calls that method on a receiver of its class: the call's literal arguments as the parameters, the call's stated outcome as the
  result (a stated value, or `Raised(E)` for a stated raise); a call with no stated outcome is not evaluated when the claim reads the
  result. `False` is `contradicts_example`, naming the example's lines. An obligation that reads a state role or an event, and one
  whose call has an argument that is not a literal, cannot be decided from the example's public calls: the code `not_decidable`
  (its own row, because its remedy differs from `bounded`: the readings are not held back), `deciding` its ids, `detail` "not
  decidable from the example's calls". It is a named residual of the check, is not `consistent`, and does not block confirmation (the
  confirmer and the observer judge it). Of one example's verdicts, `contradicts_example` outranks `bounded` and `unsupported_query`,
  which outrank `not_decidable`, which outranks `consistent`.
- A history reading over the example's calls is compared by the outcomes `separators.outcomes_at` gives it; a raise expectation is
  compared by its event and class: a reading that returns where the example raises, raises where it returns, or raises another class,
  contradicts it.

#### 2C unit 7: `gse_code_lexicon.py` and `gse_code_seed.py`, L1 of the reader

Purpose. Forms to entries, under a Merkle root. The mechanism and the format, whatever the entries are (the entries are unit 15a's). After GSE's lexicon lookup
(longest form from a position, multiword forms first-class, a word's operator metadata: label, arity, position), with no word-scale
decomposition: nothing in this phase reads one. The labels and roles are what the intent language can state: COMPARE maps to `lt`, `le`,
`eq`, `ne`, `ge`, `gt` of `terms.OPS`, AND and OR to `and` and `or`, RETURN and RAISE to an outcome (`eq` of the result role with a value, or
with a raise: S15; a RAISE with `signs` `{-1}` is a prohibition, the sign carried by the operand and never an operator), a negation word is a sign on its operand (never an operator).

Files. `uroboros/gse_code_lexicon.py`, `uroboros/gse_code_seed.py` (the module with `ENTRIES = ()`, filled by unit 15a), `tests/gse_code_fixtures.py`,
`tests/test_gse_code_lexicon.py`. Depends on. Nothing (the basis layer is withdrawn: unit 6).

Frozen interface (pure).

```
POSITIONS = ("prefix", "postfix", "infix")
LABELS = ("COMPARE", "BETWEEN", "SIGN", "RETURN", "RAISE", "IMPLIES", "OTHERWISE", "AND", "OR")     # IMPLIES and OTHERWISE are structural: unit 11 gives them no operation
ROLES = ("comparator", "postfix_bound", "sign", "range_link", "range_from", "range_between", "inclusivity", "outcome", "connective",
         "complement", "then", "negation", "type", "subject", "copula", "determiner")
REGISTERS = ("first",)       # the registers built; a later register is added with its own unit and its question (Q11)
Operator(label: str | None, arity: int, signs: frozenset | None, position: str | None, role: str | None, sort: str | None = None)     # frozen
    label: one of LABELS, or None for a word with a sentence role but no operation of its own.
    sort: a name of values.SORTS, or None; a type word (role "type") names the sort it stands for. In `canonical` and so in the root.
    signs: for a comparator or a sign word its disjunctive truth set (frozenset({0, 1}) for "at least"); for a range or inclusivity word
           the sign it adds to each end (frozenset({0}): the end is included; frozenset(): it is not); else None (unstated).
Entry(form: tuple[str, ...], operator: Operator | None, sources: tuple[str, ...], register: str = "first")   # frozen
    form: lowercase words; a multiword form is first-class ("at", "least"). sources: ids with a prefix "curated:", "stdlib:", "brief-reader" or "gse:".
Lexicon(entries: tuple[Entry, ...])
    ValueError for: two entries with the same form and register; a label not None and not in LABELS; a role not None and not in ROLES; signs outside {-1,0,1};
    a position not None and not in POSITIONS; a register not in REGISTERS; a source id with no known prefix.
    lookup(words: tuple[str, ...], start: int, registers: tuple[str, ...]) -> tuple[Entry, int] | None     # the longest form at start, within registers
    root() -> str                # the Merkle root over canonical(entry), in form order: pairs hashed upward, an odd one carried up; changes iff an entry changes
canonical(entry: Entry) -> str   # sorted-key JSON; sign sets as sorted lists
seed() -> Lexicon                # Lexicon(gse_code_seed.ENTRIES)
gse_code_seed.ENTRIES: tuple[Entry, ...] = ()      # empty in this unit; unit 15a fills it (Rohan, Q1, 2026-12-06)
```

The fixture lexicon, `tests/gse_code_fixtures.py`: `FIXTURE_ENTRIES` and `fixture_lexicon()`. It is a test fixture, not Rohan's lexicon, and
no module of `uroboros/` imports it. Entries (form, role, label, arity, signs, position):

| Forms | Role | Label, arity, signs, position |
|---|---|---|
| at least | comparator | COMPARE, 2, {0, 1}, prefix |
| at most | comparator | COMPARE, 2, {-1, 0}, prefix |
| less than, under, below | comparator | COMPARE, 2, {-1}, prefix |
| more than, greater than, over, above | comparator | COMPARE, 2, {1}, prefix |
| equal to | comparator | COMPARE, 2, {0}, prefix |
| other than | comparator | COMPARE, 2, {-1, 1}, prefix |
| or older, or more | postfix_bound | COMPARE, 2, {0, 1}, postfix |
| or fewer, or less | postfix_bound | COMPARE, 2, {-1, 0}, postfix |
| negative | sign | SIGN, 1, {-1}, None |
| positive | sign | SIGN, 1, {1}, None |
| nonnegative | sign | SIGN, 1, {0, 1}, None |
| through | range_link | BETWEEN, 3, {0}, infix |
| to | range_link | BETWEEN, 3, None, infix |
| from | range_from | BETWEEN, 3, None, prefix |
| between | range_between | BETWEEN, 3, None, prefix |
| inclusive | inclusivity | None, 0, {0}, postfix |
| exclusive | inclusivity | None, 0, {}, postfix |
| the result is, returns, it returns | outcome | RETURN, 1, None, prefix |
| raises, raise, it raises, the function raises | outcome | RAISE, 1, None, prefix |
| does not raise, do not raise, never raises, never raise, must not raise | outcome | RAISE, 1, {-1}, prefix |
| the function, the method, it | subject (this callable) | None, 0, None, prefix |
| is, are | copula | None, 0, None, None |
| a, an, the | determiner | None, 0, None, None |
| if, when | connective | IMPLIES, 2, None, infix |
| and | connective | AND, 2, None, infix |
| or | connective | OR, 2, None, infix |
| otherwise | complement | OTHERWISE, 1, None, prefix |
| then | then | None, 0, None, prefix |
| not | negation | None, 0, None, prefix |
| integer, integers, an integer | type | None, 0, None, None; sort int |
| string, strings, a string | type | None, 0, None, None; sort str |

Tests that must fail before the unit exists: the fixture builds; `lookup(("at","least","13"), 0, ("first",))` returns the entry for
"at least" and length 2; `lookup(("at",), 0, ...)` is None; the longest form wins ("or older" over "or"); a lookup in a register not named
is None; two entries of one form raise; `root()` is the same for the same entries in any
order of construction and different when one `signs` changes; `Lexicon(()).root()` is the hash of the empty string (the seed has entries
from unit 15a, so this test builds the empty lexicon itself); `lookup(("raises","ValueError"), 0, ("first",))` returns the entry for
"raises" and length 1; the longest form wins for "the function raises"; every entry of the fixture round-trips through
`canonical`; a label `RAISE` is accepted and a label `RAISES` is a ValueError.

Decision made in the build (the lead, 2026-12-06, from the stop on unit 12): a type word carries the sort it stands for. `Operator` gains
`sort: str | None = None`, in `canonical` and the root and checked against `values.SORTS` (a sort outside it is a ValueError); a type entry
is `Operator(None, 0, None, None, "type", sort=...)`. The earlier "a type word has no operator" held for absence of meaning; a type word does
carry one, and unit 10's type-restatement tree and unit 12's `type_restatement` and `type_mismatch` compare it with a role's declared sort.

#### 2C unit 8: `gse_code_tokens.py`, L2 of the reader

Purpose. Prose to typed tokens with exact spans.

Files. `uroboros/gse_code_tokens.py`, `tests/test_gse_code_tokens.py`. Depends on. Unit 7; `brief.py`.

Frozen interface (pure).

```
KINDS = ("WORD", "NUMBER", "STRING", "BOOL", "NONE", "EXCEPTION", "INPUT", "FUNCTION", "PUNCT")
Token(text: str, kind: str, span: tuple[int, int], value: object)      # frozen
    span: half-open offsets into the text read; text == text_read[span[0]:span[1]].
Frame(path: tuple[str, ...], kind: str, roles: tuple[tuple[str, str], ...], inputs: tuple[str, ...], callables: tuple[str, ...], result_role: str, registers: tuple[str, ...] = ("first",))   # frozen
    path: the callable's declared path (a function, a method or a class); kind: "function", "method" or "class"; roles: (name, sort) of
    every role of `brief.roles_for(decl, path)`, in order; inputs: the parameters' names; callables: the names of every declared
    callable (functions, classes, methods); result_role: the return role's name, "" for a class or a callable with no declared return.
frame_for(brief: Brief, path: tuple[str, ...]) -> Frame        # KeyError when the path is not declared (decision 13: any declared callable)
tokenize(text: str, frame: Frame) -> tuple[Token, ...]
```

Rules. Deterministic. The text is read left to right. NUMBER: an integer or decimal numeral, a leading `-` only when it follows a space or
the start and a digit follows it; `value` is an int, or a `Fraction` exactly when the numeral has a decimal point (`"5.0"` stays a
Fraction), made through `decimal.Decimal`. STRING: a quoted literal with `'` or `"`, `value` the str; a possessive apostrophe never
opens a string; an unclosed quote is a PUNCT. BOOL: `True` or `False`. NONE: `None`. EXCEPTION: a CamelCase name that is a built-in
exception or ends in `Error` or `Exception`; `value` the name. INPUT: a parameter's name as written, the same with its first letter
capitalised, or its plural (the name lowercased then `s`); `value` the parameter's name. FUNCTION: a declared callable's name (function, method or class). WORD: any other run
of letters, digits and `_` and `-` inside it (hyphenated words stay one word); `value` lowercased. PUNCT: every other mark, with `<=`, `>=`, `==`, `!=` as
one token.

Tests that must fail before the unit exists, with `Frame(("m","age_group"), "function", (("age","int"),("result","str")), ("age",), ("age_group",), "result")`:

| Text | Tokens (kind: text) |
|---|---|
| `If age is under 13.` | WORD If, INPUT age, WORD is, WORD under, NUMBER 13 (value 13), PUNCT . |
| `Ages are below 5.0` | INPUT Ages (value `age`), WORD are, WORD below, NUMBER 5.0 (value `Fraction(5)`) |
| `the result is 'child'` | WORD the, WORD result, WORD is, STRING 'child' (value `child`) |
| `it's -5` | WORD it's, NUMBER -5 |
| `x-5` | WORD x-5 |
| `raises ValueError` | WORD raises, EXCEPTION ValueError |
| `True or None` | BOOL, WORD or, NONE |
| `age_group(3)` | FUNCTION age_group, PUNCT (, NUMBER 3, PUNCT ) |
| `a <= b` | WORD a, PUNCT <=, WORD b |
| every case | `tokens[i].text == text[span[0]:span[1]]`; the tokens in order cover no overlap |
| `frame_for` on a method of `MinStack` | kind `method`, roles the parameters and the result role; on the class: kind `class`, `result_role == ""`; on an undeclared path: KeyError |

#### 2C unit 9: `gse_code_parse.py`, L3 of the reader: conditions and outcomes

Purpose. Tokens to the trees of one condition or one outcome. After GSE's symbolic evaluator (`from_trace`, `resolve`): a tree of operators
over operands, each lexicon operator carrying its label, arity and sign set; NOT is a sign carried by an operand and never an operator
(GSE's own rule); argument swap and clause order stay distinct; what cannot be read is left unread and named, never guessed.

Files. `uroboros/gse_code_parse.py`, `tests/test_gse_code_parse.py`. Depends on. Unit 8; unit 7's fixture. Tier Sonnet: the machine is a
judgment inside a fixed target.

The target is what the intent language can state (`terms.py`, `obligations.py`), not a grammar borrowed from elsewhere. A condition is a
term over the callable's roles and literals built from `terms.OPS`: a comparison (`lt le gt ge eq ne`) of a role with a literal or with another role of
the callable; a range as the `and` of two comparisons; a sign word as a comparison with 0; conditions joined by `and`, or by `or`; `not` as a
sign. An outcome is `eq(result role, X)` where X is a literal or another role, or a raise: `eq(result role, raises(E))` (S15). Operands that are arithmetic (`add sub mul floordiv`),
membership, quantifiers and the other ops of `terms.OPS` are a later register (Q11): the unit reads none, and a sentence that holds one is refused.

Frozen interface (pure).

```
Atom(token: Token, entry: Entry | None)                      # frozen; entry None for a literal, a role or a name
Op(label: str, operands: tuple, sign: int, span: tuple[int, int], signs: frozenset | None)    # frozen
    sign: +1 or -1 (NOT folded into the operand). signs: the entry's sign set, never narrowed ("at least 65" is {0, +1}).
Unread(span: tuple[int, int], why: str)                      # frozen; why is a name of gse_code_claims.WHYS
parse_condition(tokens, start: int, lexicon, frame) -> tuple[Op | Unread, int]    # the condition read from start, and the index after it
parse_outcome(tokens, start: int, lexicon, frame) -> tuple[Op | Unread, int]
```

Rules.

- Conditions are joined by `and`, or by `or`, never both in one condition (`and_or_mixed`, abstain rather than guess).
- The subject of a comparison is a role of the callable named by an INPUT token, or the one role of the operand's sort when the comparison
  names none and exactly one fits (`subject_unread` or `subject_ambiguous` otherwise). A comparison with nothing after the subject that a
  predicate can read is `unparsed`.
- A comparison after `and` or `or` with no subject of its own is about the subject before it.
- A range whose words state no inclusivity ("to", "between ... and", "from ... to") is `range_unspecified` unless the word `inclusive` follows;
  "through" states both ends included. A condition nothing satisfies, decided over the integers for comparisons with literals only, is
  `empty_condition`.
- The sorts of the two sides must agree as `proposal_expr`'s type check says (`type_mismatch`).
- An outcome is `the result is X`, `it returns X`, `return X`, or `<callable name> returns X` for the frame's own callable; or a raise:
  `raises E`, `raise E`, `it raises E`, `the function raises E` or `<callable name> raises E`, with E one EXCEPTION token, read as
  `Op("RAISE", (E,), +1, span, None)`; and its prohibition, `does not raise E`, `never raises E` and the like, `Op("RAISE", (E,), -1, span, {-1})`
  (the lead's decision, 2026-12-06: the negative specification of the two-sign design, INTENT_LANGUAGE.md, A raise). A raise whose operand is
  no EXCEPTION token ("raises an error") is `unparsed`. A callable with no result role has
  no outcome to read, a raise included (`no_outcome`: S19, Q10).
- Anything the machine cannot read is an `Unread` over the exact span, never dropped, never partly read.

Tests that must fail before the unit exists, with the fixture lexicon, `age: int` and, where a second role is named, `weight: int`:

| Text | Expected |
|---|---|
| `age is under 13` | `Op("COMPARE", (role age, literal 13), +1, span, {-1})` |
| `age is not under 13` | the same Op with sign -1 |
| `age is at least 13 and at most 19` | an AND of two COMPARE ops over `age` |
| `age is 20 or older` | COMPARE with {0, +1} |
| `age is from 0 through 12` | BETWEEN with the sign set {0} |
| `age is between 0 and 12` | `Unread(range_unspecified)` |
| `age is between 0 and 12 inclusive` | BETWEEN with {0} |
| `age is from 12 through 0` | `Unread(empty_condition)` |
| `a negative age` | SIGN over `age`, {-1} |
| `age is under 13 and over 5 or equal to 2` | `Unread(and_or_mixed)` |
| `age is under weight` | `COMPARE(age, weight)`: another role is an operand the language can state |
| `age is under heft` (`heft` not a role) | `Unread(unread_token)` |
| `age is under 'x'` | `Unread(type_mismatch)` |
| `the result is 'child'` (outcome) | `Op("RETURN", (literal 'child',), +1, ...)` |
| `the function raises ValueError` (outcome) | `Op("RAISE", (exception ValueError,), +1, span, None)` |
| `it raises ValueError` and `age_group raises ValueError` (the frame's own callable) | the same Op |
| `raises an error` (outcome) | `Unread(unparsed)` |
| `does not raise ValueError`, `never raises ValueError` (outcome) | `Op("RAISE", (exception ValueError,), -1, span, {-1})` |
| `does not raise an error` (outcome) | `Unread(unparsed)` |
| `the function raises ValueError` on a frame with no result role | `Unread(no_outcome)` |

Decision of the lead, Q1 (Rohan's rule, 2026-12-06, recorded here where the unit's parser is): a copula followed directly by a literal or an input is equality (`key is 'a'` is `key == 'a'`; `is not 'a'` is `ne`, the sign -1 of the same comparison). The copula is read by its role; the equality's sign set {0} is the relation itself, not a word. A copula followed by a postfix bound (`is 20 or older`) is still the bound. Built in unit 9 (`gse_code_parse._equality`), with tests; the earlier row that `age is 20` is unparsed is replaced.

#### 2C unit 10: `gse_code_sentence.py`, L3 of the reader: statements and linkers

Purpose. Conditions and outcomes to statements: the linkers `if`, `when`, `otherwise`, `then`, and a fronted condition.

Files. `uroboros/gse_code_sentence.py`, `tests/test_gse_code_sentence.py`. Depends on. Unit 9. Tier Sonnet.

Frozen interface (pure).

```
Clause(kind: str, parts: tuple, span: tuple[int, int])         # frozen; kind: "statement", "condition", "consequent", "otherwise", "heading"
Linked(linker: str, clauses: tuple, span: tuple[int, int])     # frozen; linker: "IMPLIES", "OTHERWISE", "AND", "OR"
parse_sentence(tokens, lexicon, frame) -> Linked | Clause | Unread     # one tree per sentence
```

The statement forms. A sentence is an optional heading before a colon, then statements joined by commas, semicolons and `and`. A statement is
`<outcome> if|when <condition>`, `If|When <condition>, <outcome>`, a fronted condition `<condition>, <outcome>`, or `Otherwise, <outcome>`
(an OTHERWISE linker over what precedes). An outcome with no condition is a statement of its own (2R unit 1; unit 12 commits it under `Lit(True)`); an `if` clause with no outcome is `antecedent_unattached`; two `if` clauses on one outcome are
`antecedent_twice`. A heading whose list was read and which holds no operator, constant or bearing word is a `heading`.

Tests that must fail before the unit exists:

| Sentence | Expected |
|---|---|
| `If age is under 13, the result is 'child'.` | `Linked("IMPLIES", (condition clause, consequent clause), span)` |
| `The result is 'child' if age is under 13.` | the same IMPLIES, clauses in the same roles |
| `The result is 'child' when age is under 13.` | the same |
| `The function raises ValueError when age is negative.` | `Linked("IMPLIES", (condition clause, consequent clause), span)`, the consequent a RAISE |
| `If age is negative, it raises ValueError.` | the same |
| `The function raises ValueError.` | a `Clause("statement", ...)` over a RAISE with no condition (2R unit 1; unit 12 commits it under `Lit(True)`) |
| `The function never raises ValueError when age is negative.` | `Linked("IMPLIES", ...)`, the consequent a negated RAISE |
| `The function never raises ValueError.` | a `Clause("statement", ...)` over a negated RAISE with no condition: a prohibition stands without one |
| `Age is under 13, the result is 'child'.` (fronted) | the same |
| `Otherwise, the result is 'adult'.` | `Linked("OTHERWISE", ...)` |
| `The result is 'child'.` | a `Clause("statement", ...)` over a RETURN with no condition (2R unit 1; unit 12 commits it under `Lit(True)`) |
| `If age is under 13.` | `Unread(antecedent_unattached)` |
| `If age is under 13, if age is over 5, the result is 'x'.` | `Unread(antecedent_twice)` |
| two statements joined by `;` | a `Linked("AND", ...)` of two IMPLIES |
| a sentence with a word outside the lexicon | `Unread(unread_token)` over that word's span |

Decision made in the build (the lead, 2026-12-06, from the stop on unit 12): structure is the parse layer's job, so a type restatement is read here,
not recognised in unit 12. A statement `<role> is|are [not] <type>` (an input's name, the lexicon's `copula`, optional `negation` and `type` roles, the type
entry carrying its sort: unit 7) is `Clause("type", (Op("TYPE", (role atom, type atom), sign, span, None),), span)`; the type atom's entry has the sort.
`TYPE` is a structure label of this layer, not one of the lexicon's LABELS, and `evaluate` never sees it. It joins statements like any other. Tests: the
`Age is an integer.` rows at the end of `tests/test_gse_code_sentence.py`. Unit 12 sets it aside or refuses it.

#### 2C unit 11: `gse_code_operators.py`, L4 of the reader

Purpose. One pure function per operator label. Each yields a term of the intent language, or a refusal name. There is no layer of predicate
types of its own: `terms.py` is the predicate language (INTENT_LANGUAGE.md).

Files. `uroboros/gse_code_operators.py`, `tests/test_gse_code_operators.py`. Depends on. Unit 10; `terms.py`, `values.py` (unit 0a).

Frozen interface (pure).

```
OPERATIONS: dict[str, Callable[[tuple, int, frozenset | None], Term | str]]     # keys COMPARE, BETWEEN, SIGN, RETURN, RAISE, AND, OR; (operands, sign, signs) -> a term, or a name of WHYS
                                                                                 # IMPLIES and OTHERWISE have none: they are structure (units 10 and 13)
evaluate(tree, frame) -> Term | str      # a parse tree to a term, or a refusal name; never a guess
```

Rules. COMPARE: the entry's truth set maps exactly to one operator (`{-1}` lt, `{-1,0}` le, `{0}` eq, `{-1,1}` ne, `{0,1}` ge, `{1}` gt); a sign -1
takes the complement set (`{-1,0,1}` minus `signs`), which must be non-empty and not the whole set (else `empty_condition`). The subject
is `Role(input, sort)`, the constant `Lit`. BETWEEN: `and(<lower end>, <upper end>)`, each end `ge`/`le` when its sign set holds 0, else `gt`/`lt`; a sign
set of None is `range_unspecified`. SIGN: COMPARE against `Lit(0)` with the sign word's set. RETURN: `eq(Role(result_role, sort), Lit(value))`. RAISE:
`eq(Role(result_role, sort), Lit(Raised(name)))` for its one EXCEPTION operand, the result role of the frame (S15), whatever its sign (the
sign stays on the tree and becomes the claim's sign: unit 12); a frame with no result role is `no_outcome`. AND and OR:
`and`/`or` of the terms. Satisfiability of a conjunction of comparisons on one input is decided over the integers
(`empty_condition` when nothing satisfies it, such as "13 and 14").

Tests that must fail before the unit exists: each row of unit 9's table, as a term: `age is under 13` is `lt(Role("age","int"), Lit(13))`; `at least 13
and at most 19` is `and(ge(age, 13), le(age, 19))`; `not under 13` is `ge(age, 13)`; `from 0 through 12` is `and(ge(age,0), le(age,12))`; `age is 13 and
14` is `empty_condition`; `the result is 'child'` is `eq(Role("result","str"), Lit("child"))`; `raises ValueError` is `eq(Role("result","str"), Lit(Raised("ValueError")))`, and
`no_outcome` on a frame with no result role; `never raises ValueError` is the same term with the sign -1 kept on the tree; `positive` is `gt(age, 0)`; a label outside `OPERATIONS` is
a ValueError, and `OPERATIONS` has no key outside the lexicon's `LABELS`.

Decisions made in the build (the lead, 2026-12-06, from the first stop on this unit):
1. RETURN and RAISE take the frame's result role as their first operand: `evaluate` passes `Role(result_role, sort)` and the outcome's value, so the frozen signature stays. A frame with no result role is `no_outcome` before `OPERATIONS` is called.
2. BETWEEN with sign -1 is the complement of the range, each end negated (`ge` to `lt`, `le` to `gt`, `gt` to `le`, `lt` to `ge`), joined by `or`. For inclusive ends this is `or(lt(x, low), gt(x, high))`.
3. A decimal literal becomes `Lit(float(<its source text>))`.
4. A sign set that is not one of the six named sets is refused `unparsed`.
5. The complement rule (sign -1 takes `{-1,0,1}` minus `signs`) applies to SIGN as well.

Built: `uroboros/gse_code_operators.py`, `tests/test_gse_code_operators.py` (29 rows).

#### 2C unit 12: `gse_code_claims.py`, L5 of the reader: claims and the commitment gate

Purpose. Propositions with their commitment: what a tree may become in the intent language, a conditional raise among them (S15). An obligation there has a body under an
applicability (`obligations.py`), so a conditional is committed as one rule, neither arm alone, and an outcome with no condition we can read
is not committed on its guess. This layer also holds the coverage gate (every token accounted for, GSE's abstain-rather-than-guess) and the
names a refusal can take.

Files. `uroboros/gse_code_claims.py`, `tests/test_gse_code_claims.py`. Depends on. Unit 11. Tier Sonnet.

Frozen interface (pure). Built on `terms.Term` and `obligations`.

```
COMMITMENTS = ("obligation", "rule", "non_bearing", "unresolved")
WHYS: tuple[str, ...]      # the names a refusal can take
Claim(condition: Term | None, outcome: Term | None, commitment: str, span: tuple[int, int], why: str, sign: str = "required")     # frozen
    sign: "required", or "forbidden" for a negated raise (the outcome term is then the raise itself: `forbidden`, body `result == raises(E)`)
    rule: condition and outcome set. non_bearing: why is "heading" or "type_restatement". unresolved: why is a name of WHYS and span is the refused span.
claims(trees, tokens, frame) -> tuple[Claim, ...]       # every tree's claims, in order; an Unread becomes unresolved with its span
```

`WHYS`, derived from what the layers above can fail to read in the intent language (the lead's draft; a unit adds no name that no test of
its own exercises, and a name a test needs that is not here stops the unit, Tiers): `no_rule` (nothing read and nothing refused),
`no_outcome` (the callable has no result role to state, a raise included: S19), `unread_token` (a token no layer accounted for),
`unparsed` (a sentence the machine could not read), `antecedent_unattached`, `consequent_unattached`, `antecedent_twice`,
`range_unspecified`, `empty_condition`, `and_or_mixed`, `type_mismatch`, `subject_unread`, `subject_ambiguous`, `complement_scope`,
`complement_of_unread`, `complement_empty`, `after_complement`, `frame_unbuilt` (added in the build, the lead's decision, 2026-12-06: a span the reader cannot read because a declaration gives a role of the frame no sort, an unannotated parameter; the refusal is over the whole span and the trace names the role as `unbuilt_role`).

Rules.

1. A tree that is a `Linked("IMPLIES")` is a `rule` claim. A heading set aside is `non_bearing` with why `heading`. A sentence that restates the
   declared sorts of the inputs and agrees with them ("Age is an integer.", `type` role entries) is `non_bearing` with why `type_restatement`;
   one that disagrees is `unresolved` `type_mismatch`. Only these two rules set a span aside.
2. **The coverage gate.** After the trees, every token of the text that no claim accounted for (not inside any claim's span, not a
   punctuation mark between statements) makes an `unresolved` claim `unread_token` over that token. A reading with one is never partial.
3. A sentence naming a word the lexicon does not hold, as a WORD that is no part of any entry used, is `unread_token`. A statement
   with an outcome and no condition is a rule claim whose condition is `Lit(True)` (2R unit 1, 2026-12-07, replacing the first build's `consequent_unattached`), of sign
   `forbidden` for a negated raise, else `required`; the `otherwise` claim keeps `consequent_unattached`.
4. Claims keep the order of the text.

Tests that must fail before the unit exists:

| Input | Expected |
|---|---|
| `If age is under 13, the result is 'child'.` | one `rule` claim; condition `lt(age, 13)`, outcome `eq(result, 'child')`, the span of the sentence |
| `If age is negative, the function raises ValueError.` | one `rule` claim; condition `lt(age, 0)`, outcome `eq(result, raises(ValueError))`, the span of the sentence |
| `The function raises ValueError.` | `rule`, condition `Lit(True)`, sign `required` (2R unit 1, rule 3) |
| `If age is negative, the function never raises ValueError.` | one `rule` claim, sign `forbidden`; condition `lt(age, 0)`, outcome `eq(result, raises(ValueError))` |
| `The function never raises ValueError.` | one `rule` claim, sign `forbidden`, condition `Lit(True)` |
| `Age is an integer.` with `age: int` | one `non_bearing`, `type_restatement` |
| `Age is a string.` with `age: int` | `unresolved`, `type_mismatch` |
| `Pricing rules:` followed by a read list | the heading `non_bearing` |
| `Whatever the age, the result is 'x'.` | `unresolved`, `unread_token`, span over `Whatever` |
| a sentence with every token accounted for | no `unread_token` |
| `claims(())` | `()` |

Decisions made in the build (the lead, 2026-12-06, from the stops on this unit):
1. The type rows need structure, which is the parse layer's: unit 10 reads `<role> is|are [not] <type>` as a `Clause("type")` and unit 7's type entries carry a sort. `claims` compares the entry's sort with the role's declared sort: equal (unequal when negated) is `non_bearing` `type_restatement`, else `unresolved` `type_mismatch`. The signature stays frozen.
2. An `otherwise` statement is `unresolved` with why `consequent_unattached` (it has no condition until unit 13), its outcome term set, over the span of its OTHERWISE linker. Unit 13 finds it by that span and gives it its condition.
3. Coverage gate: the stops `, ; . :` are exempt and break a run; each maximal run of consecutive uncovered tokens is one `unread_token` claim. A sentence the parser refused (an `Unread` tree) is accounted for in full by its one refusal claim, which keeps the refused span, so no claim follows it from the rest of its sentence; a sentence is cut at the final stop `.`.
4. A refusal the operators give a rule (`evaluate` returns a name) is claimed over the whole statement (the `Linked` span), so no token of it is left over. A rule claim's `why` is `""`.
5. Rule 3's first sentence (a WORD that is no part of any entry used) stays with the parser, which refuses it `unread_token` already; `claims` holds no lexicon to read it again.
6. Every refusal name unit 9 to 11 use is in WHYS; a test collects them from the modules' source.

Built: `uroboros/gse_code_claims.py`, `tests/test_gse_code_claims.py` (33 rows).

#### 2C unit 13: `gse_code_complement.py`, L5 of the reader: "otherwise"

Purpose. "Otherwise" and "anything else" mean what the earlier rules leave. That needs the earlier rules, so it is its own layer. It reads
within one sentence: the reader reads one span at a time (the approved L2 design), so an `otherwise` that opens a span has no earlier rule to
complement (S14, Q8).

Files. `uroboros/gse_code_complement.py`, `tests/test_gse_code_complement.py`. Depends on. Unit 12. Tier Sonnet.

Frozen interface (pure).

```
resolve(claims: tuple[Claim, ...], trees: tuple, frame: Frame) -> tuple[Claim, ...]    # each OTHERWISE claim given its condition, or refused
```

Rules (the earlier reader's, in the terms of the intent language, and within one sentence). An `otherwise` outcome becomes a `rule` claim
whose condition is `not(or(c1, ..., cn))` (`not(c1)` for one) over the conditions of the rules that come before it in its own sentence,
when it is the last statement of that sentence. Else the claim is `unresolved`: `complement_scope` (no rule before it in its own sentence: it
opens the sentence, or the rules are in other sentences), `complement_of_unread` (a statement before it in its sentence was refused),
`complement_empty` (the earlier conditions cover every input of the sort, decided over the integers), `after_complement` (a statement
after it in its sentence).

Tests that must fail before the unit exists:

| Sentences | Expected |
|---|---|
| `If age is under 13, the result is 'child'; otherwise, the result is 'adult'.` | the second claim's condition is `not(lt(age, 13))` |
| `If age is under 13, the result is 'c'; if age is over 64, the result is 'o'; otherwise, the result is 'a'.` | condition `not(or(lt(age,13), gt(age,64)))` |
| `Otherwise, the result is 'adult'.` alone | `complement_scope` |
| `If age is under 13, the result is 'c'. Otherwise, the result is 'a'.` (two sentences) | `complement_scope` for the second |
| a refused statement before `otherwise` in its sentence | `complement_of_unread` |
| `If age is under 13, the result is 'c'; if age is at least 13, the result is 'a'; otherwise, the result is 'x'.` | `complement_empty` (the two conditions cover every int) |
| a statement after `otherwise, ...` in the sentence | `after_complement` |

Decisions made in the build (the lead, 2026-12-06): an OTHERWISE claim is the one unit 12 leaves `unresolved` `consequent_unattached` with its outcome set over the span of an OTHERWISE linker of a tree; its sentence is the tree that holds it (one per sentence). When more than one name applies the order of the checks is `complement_scope`, `complement_of_unread`, `after_complement`, `complement_empty`. A forbidden rule's condition counts like any rule's (a prohibition under `Lit(True)` makes the complement empty); a heading is not a statement. `complement_empty` is decided over the integers only for conditions that compare one int role with number literals, or are a bool literal (evaluated at each literal's floor plus -1, 0, 1 and 2); any other condition is never decided empty. `complement_of_unread` cannot come from the built parser (a refused statement refuses its whole sentence), so its test builds the tree by hand with a comparison the operators refuse.

Built: `uroboros/gse_code_complement.py`, `tests/test_gse_code_complement.py` (14 rows).

#### 2C unit 14: `gse_code_emit.py`, L6 of the reader

Purpose. Committed claims to proposed obligations of the current intent language, each with the clause it came from. A reading is never
partial.

Files. `uroboros/gse_code_emit.py`, `tests/test_gse_code_emit.py`. Depends on. Unit 13; `obligations.py`, `scope.py`.

Frozen interface (pure).

```
Origin(obligation_id: str, start: int, end: int, text: str)          # frozen: the exact words of the text read that the obligation came from (its clause)
Emitted(obligations: tuple[Obligation, ...], origins: tuple[Origin, ...], refused: tuple[tuple[int, int, str], ...], non_bearing: tuple[tuple[int, int, str], ...])
emit(claims: tuple[Claim, ...], text: str, frame: Frame, *, span: tuple[int, int], id_prefix: str, number_from: int = 1) -> Emitted
```

Rules. Each `rule` claim is one `Obligation(f"{id_prefix}.{n}", claim.sign, outcome, Scope(Unit(frame.kind, frame.path)), "proposed",
Provenance("brief", span), applicability=condition)`, numbered from `number_from` in claim order. Its `Origin` is `text[claim.span]`.
`refused` and `non_bearing` list `(start, end, why)` over exact spans of `text`. If any claim is `unresolved`, `obligations` and `origins` are `()`
(a reading is never partial: nothing the text said is silently dropped).

Tests that must fail before the unit exists: one rule claim gives one required, proposed obligation with provenance the span given and the
origin the claim's words; a rule claim whose outcome is a raise gives the same, its body `eq(result, raises(E))` and its applicability the
condition, scoped to the frame's callable; two rules give ids `s1.1`, `s1.2`; with `number_from=3`, `s1.3`; one unresolved claim among rules gives
no obligations and one `refused` entry; only `non_bearing` claims give no obligations and one `non_bearing` entry; every `refused` span is an
exact substring of the text.

#### 2C unit 15: `gse_code.py`, the reader's entry

Purpose. The reader as one function: tokenize, parse, evaluate, claim, complement, emit. And the choice of the declared function a sentence is
about.

Files. `uroboros/gse_code.py`, `uroboros/codes.py`, `tests/test_gse_code.py`, `tests/test_codes.py` (the three rows of Deterministic reader, the
source `code_reader`, count 116). Depends on. Units 7 to 14.

Frozen interface (pure).

```
SOURCE = "code_reader"
Refusal(start: int, end: int, text: str, why: str)       # frozen; why is a name of gse_code_claims.WHYS; text an exact substring of the text read
Reading(code: str, obligations: tuple, origins: tuple, refused: tuple[Refusal, ...], non_bearing: tuple, trace: dict)     # frozen
    code: a code of codes.codes_of("code_reader"): read, non_bearing, refused.
    trace: {"lexicon": the Merkle root, "tokens": the token count}; its sha256 is stable.
read(text: str, frame: Frame, lexicon: Lexicon | None = None, *, span: tuple[int, int], id_prefix: str, number_from: int = 1) -> Reading
read_span(brief: Brief, span: Span, lexicon: Lexicon | None = None, *, number_from: int = 1) -> Reading
```

Rules of `read`. `lexicon` None is `gse_code_lexicon.seed()`. Any refusal: code `refused`, no obligations. Else some obligations: `read`. Else something
set aside: `non_bearing`. Nothing read and nothing refused: `refused`, `no_rule`, over the whole text. A malformed frame is the caller's
fault: ValueError, never a refusal.

Rules of `read_span` (decision 13). The span is offered to each declared callable (function, method, class) by `frame_for`. A callable reads it
only if every INPUT token of the span is that callable's parameter and, when the span holds a FUNCTION token, it is that callable's. Exactly one callable
`read`: that Reading. None reads: when every function's reading is `non_bearing`, the first function's `non_bearing` reading; else the refusal of the first
callable, in declaration order, whose reading is `refused`; and `refused`, `no_rule`, over the whole span when nothing is declared. More than one reads: `refused`, `subject_ambiguous`.

Tests that must fail before the unit exists, with the fixture lexicon and `def age_group(age: int) -> str`:

| Text | Expected |
|---|---|
| `If age is under 13, the result is 'child'.` | `read`; one obligation `s1.1`, required, proposed, applicability `lt(age,13)`, body `eq(result,'child')`, scope function `("m","age_group")`, provenance the span; origin the sentence |
| the first sentence plus `If age is at least 13 and at most 19, the result is 'teen'.` | `read`, two obligations |
| `If age is under 13, the result is 'child'; otherwise, the result is 'adult'.` | `read`, two obligations; the second's applicability is `not(lt(age,13))` |
| `If age is under 13, the result is 'child'. Otherwise, the result is 'adult'.` | `refused`, `complement_scope` (the reader reads within a sentence; S14) |
| `The function raises ValueError when age is negative.` | `read`; one obligation `s1.1`, required, proposed, applicability `lt(age,0)`, body `eq(result, raises(ValueError))`, scope function `("m","age_group")`; origin the sentence |
| `If age is under 13, the result is 'child'; if age is negative, it raises ValueError.` | `read`, two obligations, the second a raise |
| `If age is negative, the function raises ValueError; otherwise, the result is 'adult'.` | `read`, two obligations; the second's applicability is `not(lt(age,0))` |
| `The function raises ValueError.` (no condition) | `read`, a required raise under `Lit(True)` (2R unit 1) |
| `The function never raises ValueError when age is negative.` | `read`; one obligation, sign `forbidden`, applicability `lt(age,0)`, body `eq(result, raises(ValueError))` |
| `The function never raises ValueError.` | `read`; one obligation, sign `forbidden`, applicability `Lit(True)` |
| `If age is negative, the function raises an error.` | `refused`, `unparsed` |
| `If age is negative, the function raises ValueError.` on a callable with no declared return | `refused`, `no_outcome` |
| `Age is an integer.` | `non_bearing` |
| `Whatever the age, the result is 'x'.` | `refused`, `unread_token`, the refusal's text is `Whatever` |
| `` (empty) | `refused`, `no_rule` |
| `Lexicon(())` on any sentence | `refused` |
| a brief of two functions; a span naming only the first's input | the first function's reading |
| a span naming two functions' different inputs (corrected, Rohan's lead's decision Q2): the other function's input is a word unread in this callable's frame, so the span is refused `unread_token` on that word and goes down the ladder (`subject_ambiguous` is reached only when two callables read the span, e.g. a shared input name) | `refused`, `unread_token` |
| `trace` | the same sha256 for the same text and lexicon, a different one for a lexicon with one entry changed |
| `class Store` with `def get(self, key: str) -> int` and the span `If key is 'a', get returns 1.` | `read`; one obligation scoped to the method `("m","Store","get")` |
| a class constructor's parameter in a span with an outcome (corrected: the sentence is `If capacity is negative, the result is 'a'.`, the build's test) | `refused`, `no_outcome` |
| every `Refusal.text` | `text[start:end]` |

Decisions of the lead on the build of unit 15 (2026-12-06): (1) the row `If key is 'a', get returns 1.` reads as written, after the copula-equality decision of unit 9 (no substitute sentence). (2) A span naming two functions' different inputs is not read by either callable: the other's input is a word unread in this frame, so the span is refused `unread_token` and goes down the ladder; `subject_ambiguous` is reached only when two callables read the span. The row above is corrected to say so. (3) `subject_unread` (a span naming another callable's function) stands. (4) Refusal and Origin offsets are relative to the text read (for `read_span`, to `span.text`), as the module's docstring says. (5) A malformed frame (an unknown sort, a role named twice, or a result role on a class, which has no declared return) raises ValueError in `read` and `read_span` (`gse_code._check_frame`), with tests written first and run failing.
(6) The lead's decision of 2026-12-06, for unit 16 (one derivation, no parallel copy): `gse_code.chosen_callable(brief, span, lexicon)` is the callable `read_span` reads the span as, the exact selection `read_span` makes, including its first-refused fallback; `read_span` and `chosen_callable` share one selection. It is `None` when no callable is declared or when two callables read the span (`subject_ambiguous`), since no single callable is chosen. Built with tests in `tests/test_gse_code.py` (the six rows named `chosen_callable`).

#### 2C unit 15a: `gse_code_seed.py`, the first lexicon's entries

Rohan, 2026-12-06: "You can bootstrap from the old one, use it as a "cheat sheet", but the point is to build it right/afresh. So, both,
essentially".

Purpose. The entries the reader ships with, in the format of unit 7. The old lexicon (`git show d0973f54:uroboros/semantics/lexicon.py`: its
`_REGISTER`, which ported the brief reader's, and its `_WORDS`) is a cheat sheet for which forms are worth covering. No entry is copied from it:
each is derived for the intent language as it is now and for the layers of units 8 to 15, and is kept only with its own test. It is built
after unit 15 because each test reads a sentence through the reader; it completes the lexicon of unit 7.

Files. `uroboros/gse_code_seed.py`, `tests/test_gse_code_seed.py`. Depends on. Units 7 and 15. Haiku. The lead reads the entries against the
cheat sheet (a worker does not judge its own unit).

Rules.

1. **Register `first` only.** `REGISTERS` is `("first",)`: a later register is its own unit with its own question (Q11).
2. **Which forms are entered.** A form of the cheat sheet is entered only when all three hold. Its role and label are in unit 7's `ROLES`
   and `LABELS`. Units 9 to 13 have a rule that reads it. A sentence using it, read by `gse_code.read` with the seed, gives the obligation the
   entry says. The roles that qualify: comparator (prefix), postfix_bound, sign, range_link, range_from, range_between, inclusivity, outcome
   (RETURN, and RAISE in its prefix forms), connective (IMPLIES, OTHERWISE, AND, OR), complement ("any other", "anything else" and the
   like), then, negation, type, and the verb "is" and "are" with no operation. The `type` forms are derived from `values.SORTS`, one noun and its
   plural per sort a brief names a parameter by ("integer", "string", "boolean", "float", "list", ...), each with the source
   `stdlib:builtins.<sort>`.
3. **Which are not entered**, each listed by name in the test file as "not read in this build" so that an absence is never mistaken for an
   omission: the quantifiers (any, every, each, no), the indefinite and count words, the connectives UNLESS and EXCEPT, the infix RAISE forms
   ("is refused with", "is rejected with"), the symbol comparators (`<`, `<=`, `==`, `!=`), the datum and action words of `_WORDS`, and every
   register beyond the first. A form that names a quantity of one problem ("older", "younger") is not entered either: no mechanism exists
   for one example (AGENTS.md), so only the neutral forms of its group are ("or more", "or less", "or fewer", "or greater", "or higher", "or
   lower", "or above", "or below", "or over", "or under").
4. **Each entry is derived, not copied.** Its `Operator` facts follow unit 7's format: a comparator's `signs` is the truth set of its
   relation and nothing else; "through" states both ends included and the other range links do not; a sign word is a comparison with zero;
   RETURN and RAISE are prefix with arity 1. Its sources are `curated:<note naming the role>` or `stdlib:...`; the cheat sheet is not a source.
5. **No entry without its test, and no test without its entry.** `tests/test_gse_code_seed.py` holds `ENTRY_TESTS`, a table from each form to
   one sentence that uses it, its frame and the obligation terms the sentence must give. A structural test asserts that every form of
   `ENTRIES` is a key of `ENTRY_TESTS` and every key is a form of `ENTRIES`, and that the keys of the not-entered list are in no entry. The
   sentence of an entry is not one of unit 9's or unit 15's table rows.
6. **The root is pinned.** The test records `seed().root()`, so that a change of an entry fails the test until the test is changed on purpose.

Tests that must fail before the unit exists (illustrative rows of `ENTRY_TESTS`, on `age: int` and `-> str` unless the row says; the worker
writes one row for every entry):

| Form | Sentence | Expected |
|---|---|---|
| `at least` | `If age is at least 13, the result is 'a'.` | `ge(age, 13)` |
| `fewer than` | `If age is fewer than 5, the result is 'a'.` | `lt(age, 5)` |
| `no more than` | `If age is no more than 5, the result is 'a'.` | `le(age, 5)` |
| `or more` | `If age is 65 or more, the result is 'a'.` | `ge(age, 65)` |
| `negative` | `If age is negative, the result is 'a'.` | `lt(age, 0)` |
| `through` | `If age is from 0 through 12, the result is 'a'.` | `and(ge(age,0), le(age,12))` |
| `between` | `If age is between 0 and 12 inclusive, the result is 'a'.` | the same |
| `when` | `The result is 'a' when age is under 13.` | `lt(age, 13)` |
| `raises` | `If age is negative, the function raises ValueError.` | applicability `lt(age,0)`, body `eq(result, raises(ValueError))` |
| `never raises` | `The function never raises ValueError when age is negative.` | sign `forbidden`, the same body and applicability |
| `does not raise` | `If age is negative, it does not raise ValueError.` | the same |
| `it raises` | `If age is negative, it raises ValueError.` | the same |
| `anything else` | `If age is under 13, the result is 'c'; anything else, the result is 'a'.` | the second's applicability `not(lt(age, 13))` |
| `integer` | `Age is an integer.` | `non_bearing` |
| `older` (not entered) | `If age is 65 or older, the result is 'a'.` | `refused` (no obligation), a refusal whose text holds `older` |
| `every` (not entered) | `Every age under 13 gives 'c'.` | `refused`, no obligation |
| `is refused with` (not entered) | `A negative age is refused with ValueError.` | `refused` |
| the structural test | | every entry has its row, every row its entry, none of the not-entered forms is an entry |
| the root | | equals the pinned constant |

Decisions made in the build (the lead, 2026-12-06, from Rohan's rulings on the first lexicon). The seed has 123 entries; its
root is pinned in `tests/test_gse_code_seed.py`.
- The article type forms ("an integer", "a string", ...) are entered beside each noun and its plural: the type clause does not skip a
  determiner, and the unit 7 fixture table has them. The type nouns are the nine the brief names by a sort: integer, string, boolean,
  float, list, tuple, dict, set, frozenset. A type word is read only in a type clause after a copula, so the verb "set" elsewhere is not
  read as the type (the test is `test_set_as_a_verb_in_prose_is_not_read_as_a_type`).
- "larger than", "smaller than", "or larger" and "or smaller" are neutral comparatives and are entered.
- "both inclusive" and "both exclusive" are inclusivity forms: "both" is part of the fixed phrase, not a count word. The sentence is read
  without the comma ("from 0 to 12 both inclusive"); with the comma the reader refuses it `range_unspecified`, and the reader is not changed.
- Not entered, since no sentence reads them as the entry says: the determiners "an" and "the" (the parse takes a determiner only before a
  sign word, `gse_code_parse.py`; entered in the second register by Phase 2R unit 9), the connective "else" (the clause layer reads only the complement role for "otherwise"), and the bare
  "-" as a range link ("from 0 - 12 inclusive" is unparsed). Each is named in the test file as not entered.
- Not entered, as Rule 3 and Q11 require: the symbol comparators, "older" and "younger", the quantifiers (any, every, all, each, no, none,
  nothing, nobody), some, something, several, both (alone), the UNLESS and EXCEPT forms, the infix raise forms, and the datum and action
  words.

#### 2C unit 16: `clauses.py`, the 4B's plain-English clauses

Decision of the lead, 2026-12-06 (the approved option for the callable): `read_clauses` takes the callable from `gse_code.chosen_callable` (unit 15, decision 6). When it is `None`, the clauses rung does not run for the span: the span goes to the formula rung, and the run record names the skip (detail "no callable to read the clauses for"). Decision of the lead, 2026-12-06 (option b; no clauses code is added). `read_clauses` raises ValueError when given such a span, so the skip cannot be silent in the caller either.

Built: `uroboros/clauses.py`, `tests/test_clauses.py` (18 rows), the three rows of Clauses in `uroboros/codes.py` and in the code table above (count 119).

Purpose. For a span the deterministic reader refused, the 4B restates it as short plain-English clauses, each citing exact words of the
span. Each clause then goes through the deterministic reader. The 4B writes no formula here. The earlier system did this (`_revise_reading`).

Files. `uroboros/clauses.py`, `uroboros/codes.py`, `tests/test_clauses.py`, `tests/test_codes.py` (the three rows of Clauses, the source
`clauses`, count 119). Depends on. Unit 15; `reader.py` (`declaration_headers`), `model_client.py`.

Frozen interface.

```
SOURCE = "clauses"
Restated(source: str, text: str)                                 # frozen: one clause, and the words of the span it cites
ClausesResult(source: str, code: str, clauses: tuple[Restated, ...], reply: object)    # frozen
    source "clauses" for a reading (code proposed, abstained or unattested) or "writer" on an instrument fault (the model client's code).
clauses_messages(brief, span, *, previous=()) -> list[dict]    # the system message, then the user message; no example turns
clauses_schema() -> dict                                        # required "clauses" (objects with source and text) and "abstain"
propose(brief, span, *, num_predict, timeout, chat=model_client.chat, previous=()) -> ClausesResult
read_clauses(result: ClausesResult, brief, span, lexicon=None) -> gse_code.Reading
```

The system message (the lead's draft; no example turns; kept only by the held-out rule):

> You restate one sentence of a request for Python code as short plain-English clauses. Each clause states one thing the code must do or
> must not do, in the plainest words, naming the declared inputs. For each clause give `source`: the exact words of the sentence it comes
> from, copied unchanged. Write only what the sentence states. Do not add a requirement, a bound, a rounding rule or an example the sentence
> does not state. If restating the sentence would require deciding something it leaves open, return no clauses and set abstain to true. If
> the sentence states no requirement, return no clauses and set abstain to true. Return only the JSON the schema asks for.

The user message holds the span text, the declarations as Python headers (`reader.declaration_headers`), the roles and sorts of each
callable, and, when `previous` is non-empty, "Your last restatement for this sentence was not accepted:" and those lines. Nothing else: no
other span, no example block, no earlier reply (Q7).

Rules. A reply that is not `replied` is a writer fault with that code; a reply that is not valid JSON of the schema's shape is an
instrument fault, source `writer`, code `unavailable`. No clauses is `abstained`. Every clause's `source` must be a substring of the span's text,
else the whole result is `unattested` (a restatement is not partly accepted) and the clauses are kept for the record. `read_clauses` reads each
clause's text with `gse_code.read(text, frame, lexicon, span=(span.start, span.end), id_prefix=span.id, number_from=<the next number>)` for the
one callable `read_span` would choose; the Reading it returns is the clauses' obligations together, or the first refusal's. A refusal of any clause
refuses the span at this rung (never partly read). Clauses all `non_bearing` are `non_bearing`.

Tests that must fail before the unit exists, with a scripted `chat`:

| Case | Expected |
|---|---|
| a reply with two clauses, each `source` in the span | `proposed`; `read_clauses` with the fixture lexicon reads each |
| one clause with a `source` not in the span | `unattested`, no clause read |
| `abstain: true` and no clauses | `abstained` |
| a `reply_incomplete` reply | `source == "writer"`, code `reply_incomplete` |
| a reply that is not JSON | `source == "writer"`, code `unavailable` |
| `previous` given | the user message ends with the header and the lines; without it, no header |
| the messages | contain the span, the headers and no other brief text; no example turn |
| two clauses where the second is refused by the reader | `read_clauses` is `refused`, no obligation |
| a clause `It raises ValueError when age is negative.` whose `source` is in the span | `proposed`; `read_clauses` with the fixture lexicon gives one obligation, applicability `lt(age,0)`, body `eq(result, raises(ValueError))` |
| obligations from two clauses | ids `s2.1`, `s2.2`, provenance the whole span |

#### 2C unit 17: `restatement.py`, a unit's obligations in plain English

Purpose. The confirmer compares the brief with words, not with Python-shaped lines. A deterministic renderer turns a unit's obligations
into plain English: one derivation, N renderers (Communicating Determinism §9 item 8). `review.render_proposal` is the renderer for the
per-span reviewer; this is the renderer for the unit's confirmer. They differ in wording, never in what the obligation says.

Files. `uroboros/restatement.py`, `tests/test_restatement.py`. Depends on. L1; unit 0a; `proposal_expr.py` (its structure), `review.py`
(`input_names`), `brief.py`.

Frozen interface (pure).

```
GLOSSARY: tuple[str, ...]          # the fixed glossary lines, below
Line(id: str, obligation_ids: tuple[str, ...], start: int, end: int)      # frozen: id "L1", "L2", ...; offsets of the line in Restatement.text
Restatement(unit: str, text: str, lines: tuple[Line, ...], digest: str)   # frozen; digest is the sha256 hex of text
unit_key(obligation) -> str        # the scope path cut to its first two names, dotted; a module-scope obligation: the module
words(term: Term, result: str | None = None) -> str           # a term in English, below; result is the callable's result role (the last role, op_outcome's rule), None when there is none
restate(unit: str, obligations: tuple, brief: Brief) -> Restatement
```

`words(term)` has the structure of `proposal_expr.render_term`, with each infix operator in words, and the outermost parentheses removed.
Every nested binary, comparison and boolean sub-term stays parenthesized. A role is its name; a literal is its `repr`; a role at an event is
"<role> as of <event>".

| Op | Words |
|---|---|
| add, sub, mul | plus, minus, times |
| truediv, floordiv, mod | divided by, divided by and rounded down, modulo |
| neg | minus (prefix) |
| eq, ne | equals, differs from |
| lt, le, gt, ge | is less than, is at most, is greater than, is at least |
| in, not_in | is among, is not among |
| and, or, not | and, or, not |
| ifelse | `if T then X otherwise Y` |
| getitem | `element I of X` |
| len, abs, sum | the length of X, the absolute value of X, the sum of X |
| sorted, distinct | X in order, the distinct values of X |
| min, max | the smallest of, the largest of |
| round | X rounded (to N places) |
| Quant all, any | `every x in D: B`, `some x in D: B` |
| `eq` or `ne` of the result role with a `Raised` literal (either order) | `the call raises E`, `the call does not raise E` (S15) |
| a `Raised` literal anywhere else | `a raise of E` |
| `Apply` of a relation | `<relation>(<args in words>)`, the arguments comma-separated (added 2026-12-06, the lead's ruling) |
| `eq` or `ne` of a role that is not the result role with a `Raised` literal | the generic rules: `<role> equals a raise of E` (a parameter is not the outcome) |
| any other op (the L3-internal ones) | ValueError naming it, as `render_term` does |

The text of a restatement, in this order. Lines are separated by "\n".

```
Callable: <unit>
Declared: <the header of each declared callable of the unit, one per line; for the module: the module's name>
Glossary of this restatement's own terms (what the system means by them; not guidance on reading any brief):
- A statement says something only for calls where its "where" part holds. For other calls it says nothing.
- "must hold" is required: a result that violates it is wrong. "must never hold" is forbidden. "may hold" is permitted: the brief allows it and it requires nothing. "left undecided" is the brief's own doubt: it requires nothing.
- "Assumes" is a condition on the inputs that the brief takes for granted. Calls outside it are not decided.
- "result" is the value the call returns.
- "the call raises E" is that the call ends by raising an exception of class E, so that it returns nothing. A statement that only bounds "result" (such as "result is at least 0") says nothing of a call that raises.
- "<role> as of <event>" is the value of a role at that point of a sequence of calls.
Statements, each followed by the brief's own words:
<n>. [<obligation ids>] <statement> The brief: "<clause>"
...
Nothing else is decided. Where no statement applies, the brief is read as saying nothing.
```

The statement of an obligation, `S` its scope path dotted, `A` the words of its applicability (omitted when it is `Lit(True)`), `B` the words of
its body:

| Obligation | Statement |
|---|---|
| a precondition (`obligations.is_precondition` with the scope's input names) | `For S, assumes B. Calls outside it are not decided.` (forbidden: `assumes not B`; with `A`: `where A, ` after `For S,`) |
| required | `For S, where A, it must hold that B.` |
| forbidden | `For S, where A, it must never hold that B.` |
| permitted | `For S, where A, it may hold that B. This requires nothing.` |
| open | `For S, where A, this is left undecided: B. This requires nothing.` |
| a `HistoryObligation` | `For S, <witness>MODAL: the calls in order <e1: call; e2: call; ...> give: <e2 returns X; e3 raises E; after e2, <words(term)>>.` where `<witness>` is `for any <role (sort), ...> (the brief's example used <role = witness>, ...), ` (omitted with no params) and MODAL is by sign (ruling of 2026-12-06): required `must happen`; forbidden `must never happen`; permitted `may happen`, with ` This requires nothing.` after the period; open `is left undecided`, with ` This requires nothing.` after the period. Each call is written as Python, `receiver.name(args)` with its result role as `role = ` when it has one.

`<clause>` is the brief text of the obligation's provenance span with every run of whitespace made one space, quoted with `json.dumps(...,
ensure_ascii=False)`. An obligation with no span, or whose authority is not `brief`, has no statement: a restatement is of the brief's own
reading, and answers and examples are not in it (the examples are shown to the confirmer in the brief itself). The statements are in the
obligations' order, numbered from 1. With no statement the line `There are no statements.` stands in their place. `Line.start` and `Line.end`
are the offsets of each numbered line in `text`.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `words(eq(Role result, sub(Role price, Lit 5)))` | `result equals (price minus 5)`: no outer parentheses on the root, one pair on the nested |
| every op of the table | the words shown; an L3-internal op raises ValueError |
| a required obligation with applicability `ge(percent_off, 0)` on `discount_price.price_after`, span "The result is never below zero." | one numbered line `1. [s5.1] For discount_price.price_after, where percent_off is at least 0, it must hold that result is at least 0. The brief: "The result is never below zero."` (the `where` and the body from the obligation) |
| a forbidden, a permitted and an open obligation | the three statements of the table |
| a precondition `0 <= percent_off <= 100` | `assumes ...`, no "must hold" |
| a `HistoryObligation` with a lifted role and a raise expectation | the history statement, with the roles, the witness and `raises` |
| a required obligation, applicability `lt(age, 0)`, body `eq(result, raises(ValueError))`, span "The function raises ValueError when age is negative." | `1. [s1.1] For m.age_group, where age is less than 0, it must hold that the call raises ValueError. The brief: "The function raises ValueError when age is negative."` |
| a forbidden obligation with the same body | `... it must never hold that the call raises ValueError.` |
| `ne(result, raises(E))` as a body | `the call does not raise E` |
| `words(Lit(Raised("E")))` | `a raise of E` |
| the glossary | holds the line for "the call raises E" |
| an answer-made obligation (authority `person`) | no statement |
| no obligation | `There are no statements.` and the closing line |
| the digest | equal for equal obligations; different when one statement changes |
| `unit_key` of scope paths `("m","f")`, `("m","C","push")`, `("m",)` | `m.f`, `m.C`, `m` |
| every `Line` | `text[line.start:line.end]` starts with its number |

Built: `uroboros/restatement.py`, `tests/test_restatement.py` (60 rows, with the parametrized operators). The history statement carries its sign (the modal table above, the lead's ruling of 2026-12-06). Where a unit's header is several callables, `Declared:` is on its own line and the headers follow, one per line.

#### 2C unit 18: `confirm.py`, the confirmer

Purpose. One fresh 4B call per unit sees the whole brief, the declarations and the restatement, never the reader's prompt. It confirms,
dissents with a class and checked quotes, or abstains. A quote is checked by substring before the dissent is acted on.

Files. `uroboros/confirm.py`, `uroboros/codes.py`, `tests/test_confirm.py`, `tests/test_codes.py` (the eight rows of Confirmer, the source
`confirmer`, count 127). Depends on. Unit 17; `model_client.py`, `reader.declaration_headers`.

Frozen interface.

```
SOURCE = "confirmer"
CLASSES = ("addition", "omission", "contradiction", "decided_but_open", "open_but_decided")
INSTRUCTIONS: str                                         # below
Dissent(kind: str | None, brief_quote: str | None, restatement_quote: str | None, reason: str)    # frozen
Attested(spans: tuple[str, ...], examples: tuple[str, ...], lines: tuple[Line, ...], broad: tuple[str, ...] = ())  # frozen (broad: the lead's ruling, 2026-12-06; the ids of the lines a quote selected when it selects every numbered line, else ()): the prose span ids and the example block ids the brief quote lies in; the restatement lines the other lies in
ConfirmResult(source: str, code: str, reason: str, dissent: Dissent | None, attested: Attested | None, reply: object)    # frozen
    source "confirmer" for a verdict (code confirmed, abstained, unattested or a class) or "writer" on an instrument fault (the model client's code).
confirm_messages(brief, unit: str, restatement: Restatement) -> list[dict]
confirm_schema() -> dict
locate(quote: str, text: str) -> tuple[tuple[int, int], ...]
check_quotes(dissent: Dissent, brief: Brief, restatement: Restatement) -> Attested | None
confirm(brief, unit, restatement, *, num_predict, timeout, chat=model_client.chat) -> ConfirmResult
```

`INSTRUCTIONS`, the lead's draft in the spirit of the earlier confirmer's (`d0973f54:uroboros/harness/confirmation.py`, `INSTRUCTIONS`); kept
only by the held-out rule (Prompt text), with no example turn:

> You are an independent confirmer for Uroboros. You are a fresh, separate call, and you did not write the restatement. You are given a
> request for Python code in full, with its sentences and its worked examples, the declared interface, and a restatement of what one
> callable must do, written by a program from a reading of the request. Compare the whole request with the restatement, using only this
> sheet. Rejecting is a correct and useful outcome wherever the restatement does not say what the request means. A sentence about another
> callable is not a missing statement. A worked example is part of the request.
> Confirm only if every statement agrees with the request, nothing the request states about this callable is missing, and nothing
> contradicts it.
> Otherwise dissent, with one class. addition: a statement says something the request does not say. omission: the request states
> something about this callable that no statement covers. contradiction: a statement says the opposite of the request, or something
> incompatible with it. decided_but_open: a statement decides something the request leaves open. open_but_decided: a statement leaves
> open, or only permits, something the request decides.
> A dissent quotes. restatement_quote is words copied exactly from the restatement. brief_quote is words copied exactly from the request.
> addition needs restatement_quote. omission needs brief_quote. The other three need both. A quote that is not in the text is refused.
> Abstain when the text does not settle a material distinction.
> Return only the JSON the schema asks for.

The user message: `The request, in full:` and `brief.text` verbatim; `Declared interface:` and the declarations as Python headers; `Restatement of
<unit>:` and `restatement.text`. Nothing else. `confirm_schema()`: an object, all of these required: `decision` (confirm, dissent, abstain),
`kind` (one of CLASSES or null), `brief_quote` (string or null), `restatement_quote` (string or null), `reason` (string).

Rules.

1. `locate(quote, text)`: every non-overlapping match of the quote's words, taken one by one and joined by runs of whitespace, in `text`
   (an exact match up to whitespace); `()` for an empty quote.
2. `check_quotes`: every quote present must be located in its text (the brief quote in `brief.text`, the other in `restatement.text`), else
   None. The restatement quote must overlap at least one numbered line of the restatement (a quote in the header or the glossary selects no line).
   The brief quote must overlap at least one prose span or example block (decision 11: the confirmer sees the examples, and a quote from an example block is attested). The quotes a class
   needs: addition the restatement quote; omission the brief quote; the other three both. A missing one is None. A `kind` that is None or not in
   CLASSES is None.
3. `confirm`: a reply that is not `replied` is a writer fault with that code; a reply that is not valid JSON of the schema's shape is an
   instrument fault, source `writer`, code `unavailable`. `confirm` is `confirmed`; `abstain` is `abstained`; a `dissent` whose quotes `check_quotes`
   returns None for is `unattested` (it is not acted on); else the code is its class, with `attested` set. The reason is kept in the result and
   the record, and is never shown to a reader (rulings, 2026-12-05: a reviewer's dissent reaches the reader only as a fact).
4. A quote that selects every numbered line of the restatement is attested, and the record names it `broad` (Q5). A quote is `broad` only when the restatement has two or more numbered lines and the quote selects all of them: a one-line restatement's quote is never broad (the lead's ruling, 2026-12-06).

Tests that must fail before the unit exists, with a scripted `chat`:

| Case | Expected |
|---|---|
| `confirm` | `confirmed`, `attested` None |
| `abstain` | `abstained` |
| `dissent`, `addition`, a restatement quote that is a substring of a numbered line | `addition`; `attested.lines` holds that line |
| the same with a quote that is not in the restatement | `unattested` |
| the same with a quote inside the glossary | `unattested` |
| `dissent`, `omission`, brief quote inside prose span `s2` | `omission`; `attested.spans == ("s2",)` |
| `omission` with the brief quote inside an example block only | `omission`; `attested.spans == ()`, `attested.examples == ("x1",)` |
| `contradiction` with only one of the two quotes | `unattested` |
| `addition` with a restatement quote and also a brief quote that is not in the brief | `unattested` (a quote present must be found) |
| a quote with different whitespace (a newline for a space) | located |
| `kind` null on a dissent | `unattested` |
| a quote that occurs on two lines | both lines in `attested.lines` |
| `reply_incomplete`; a reply that is not JSON | `source == "writer"`, the code `reply_incomplete`; `unavailable` |
| the messages | contain `brief.text` verbatim, the headers, the restatement, and no other text; no example turn; none of the reader's prompt |

Built: `uroboros/confirm.py`, `tests/test_confirm.py` (34 tests, the parametrized rows included). `Attested` gains `broad` (the lead's ruling, 2026-12-06): the ids of the restatement lines a quote selected when it selects every numbered line, `()` when none, no bool, and `()` for a one-line restatement whatever the quote (the lead's ruling, 2026-12-06); unit 21 records it., the eight rows of Confirmer in `codes.py` and in the code table (count 127). INSTRUCTIONS is the lead's draft, taken verbatim from this section, with no example turn. Unit 21 records it: the `confirmation` entry's `broad` field is `Attested.broad`.

#### 2C unit 19: `confirm_acts.py`, what a dissent does

Purpose. Each class of dissent sends spans down the ladder. This unit is that table, as a pure function.

Files. `uroboros/confirm_acts.py`, `tests/test_confirm_acts.py`. Depends on. Unit 18.

Decisions of the lead, 2026-12-06 (recorded here, where the unit is built): (1) `acts` takes the unit's obligations, as the confirmer saw them restated, so that a line's obligation is found by its id and its span by its provenance: the obligation's span is the brief span whose offsets equal its provenance span. (2) "([ids])" in the text rows means the obligation ids of the attested restatement lines, in restatement order, joined by ", ". (3) A brief quote that lies only in an example block (`attested.spans` empty) names every span that holds an obligation of the unit, as the table's last paragraph says. (4) An attested line whose obligation is not among the given obligations is a ValueError.

Frozen interface (pure).

```
FACT = "an independent check of the whole brief found that this reading does not say what the brief says"
Acts(spans: tuple[str, ...], obligations: tuple[str, ...], fact: str, text: str)       # frozen
acts(result: ConfirmResult, brief: Brief, obligations: tuple) -> Acts      # ValueError unless result.code is in CLASSES; obligations: the unit's obligations (Obligation or HistoryObligation), as the confirmer saw them restated
```

The table. `L` is the spans that hold the obligations of the attested restatement lines (an obligation's span is the brief span whose offsets
equal its provenance span); `B` is `attested.spans`.

| Class | Needs | Spans read again, one rung down | The line's obligations |
|---|---|---|---|
| addition | restatement quote | `L` | named in the record; replaced by whatever the lower rung reads, or by nothing when the abstention check confirms the span states no requirement |
| omission | brief quote | `B` | kept until the lower rung's reading replaces them |
| contradiction | both | `L` and `B` | as addition |
| decided_but_open | both | `L` | as addition |
| open_but_decided | both | `B` | kept until replaced |

Addition and decided_but_open act alike on the ladder. They differ in what the dissent had to show (decided_but_open must also quote the
brief where it leaves the matter open), and in the hand-back text. So there are five codes, because the quotes required and the reports differ, though there are three distinct sets of spans.

`spans` are the ids, in the order of the brief, without repeats. A brief quote that lies only in an example block (decision 11) names no prose span: the spans read again are then every span that holds an obligation of the unit (`L` of all the unit's lines), since the restatement lacks or contradicts what an example states and no sentence is named. The example itself is never changed (it is brief authority, known at compile time). `obligations` are the ids of the attested lines' obligations, in order.
`fact` is `FACT`: the only thing a reader is ever shown of the dissent (never the reason, never the quotes). `text` is the reason a run
hands back with when the reading budget ends on this dissent (`ask` with no question):

| Class | `text` |
|---|---|
| addition | `the confirmer found a statement the brief does not make ([ids]): "<restatement quote>"` |
| omission | `the confirmer found something the brief states that the reading lacks: "<brief quote>"` |
| contradiction | `the confirmer found a statement that contradicts the brief ([ids]): "<restatement quote>" against "<brief quote>"` |
| decided_but_open | `the confirmer found a statement that decides what the brief leaves open ([ids]): "<restatement quote>"` |
| open_but_decided | `the confirmer found that the reading leaves open what the brief decides: "<brief quote>"` |

Tests that must fail before the unit exists: each class on a result whose line holds obligation `s1.1` (span `s1`) and whose brief quote lies in
`s3`: addition `spans == ("s1",)`; omission `("s3",)`; contradiction `("s1", "s3")`; decided_but_open `("s1",)`; open_but_decided `("s3",)`;
the order follows the brief when the spans are given in the other order; the texts as in the table with the ids and quotes filled in; a code
`confirmed` is a ValueError; `fact` is `FACT` and holds no quote.

Built: `uroboros/confirm_acts.py`, `tests/test_confirm_acts.py` (21 tests, the parametrized rows included). No code rows are added (the five classes' rows are unit 18's).

#### 2C unit 20: `state.py` and `next_move.py`, the rung, the pending span and the unit due

Purpose. The controller sees the ladder and the confirmations. Confirmation is part of `read` (S8): no new move.

Files. `uroboros/state.py`, `uroboros/next_move.py`, `uroboros/codes.py` (no row: the codes are unit 3's, 5a's, 15's, 16's and 18's),
`tests/test_state.py`, `tests/test_next_move.py`, `tests/test_episode.py`, `docs/EPISODE.schema.json` where it lists calls or State fields.
Depends on. Units 5, 15, 16, 18 and 19. Tier Sonnet. An exception to "one unit is one module", as Phase 2S's units 2, 4, 6 and 8.

Frozen interface.

```
RUNGS = ("reader", "clauses", "formula")
next_rung(rung: str) -> str                       # reader to clauses, clauses to formula, formula to formula
SpanReading gains: rung: str = "reader", code_reading: gse_code.Reading | None = None, clauses: ClausesResult | None = None, reread: bool = False
Confirmation(unit: str, digest: str, result: ConfirmResult, spans: tuple[str, ...])       # frozen
State gains: confirmations: tuple[Confirmation, ...]     # the last field; every constructor of State in tests gains it
pending_spans(state) -> tuple[str, ...]           # span ids with at least one proposed prose obligation, no known one, and reread False
reading_spans(state) -> tuple[str, ...]           # unconfirmed_spans(state) minus pending_spans(state), plus every span with reread True
units_due(state) -> tuple[str, ...]               # the units to confirm, below
unit_obligations(state, unit) -> tuple            # the unit's prose obligations, in obligation order
Move gains: units: tuple[str, ...] = ()
```

Rules.

1. `unconfirmed_spans` keeps its meaning: no known obligation and no settled abstention. `pending_spans` is the part of it that is waiting for
   a confirmation and no reading.
2. `units_due(state)`: the units (the lead's decision, 2026-12-06: a confirmation belongs to a unit, S7, so a unit is due when its own spans are settled, whatever other units' spans are doing; the text had "empty while `reading_spans(state)` is non-empty")
   (by `restatement.unit_key`) of the proposed prose obligations, in first-appearance order, for which no `Confirmation` has `digest ==
   restatement.restate(unit, unit_obligations(state, unit), state.brief).digest` and a code of `confirmed` or `abstained`. A dissent or an
   unattested verdict at the current digest leaves the unit due: the confirmer is called again (bounded by the reading budget). A unit with no
   prose obligation is not confirmed (S7): the abstention check judges its spans.
3. `next_move`'s `read` rule is eligible when `reading_spans` or `units_due` is non-empty. The move's `spans` are `reading_spans` followed by the
   spans of the due units' obligations, in brief order; its `units` are `units_due`; its warrant is the codes that caused it: `(reader,
   abstained)` as now, `(code_reader, refused)` for a refusal at the first rung, `(confirmer, <code>)` for a confirmation that sent spans down or is
   to be repeated, `(reviewer, dissent)` as now.
4. `ask` is eligible for a unit whose last `Confirmation` at the current digest is `abstained`, warrant `(confirmer, abstained)`, with no
   question: the run hands back with the reason `the confirmer could not decide whether the reading of <unit> says what the brief says`. For a
   dissent the reading budget has ended on, `ask` carries `confirm_acts.acts(...).text` as the reason. These are the existing `_ask_abstained`
   and `_ask_unread` rules widened; no new ask rule.
5. A rung is never lowered by `next_move`; `run` sets `reread` and the rung (unit 21).
6. The episode encodes `Confirmation`, `Reading`, `ClausesResult` and `ConfirmResult` as it encodes every value reachable from State.

Tests that must fail before the unit exists:

| State | Expected |
|---|---|
| two spans, neither read | `reading_spans` both; `read` with both |
| both read at rung `reader`, each with a proposed obligation of unit `m.f`, no confirmation | `pending_spans` both; `reading_spans` empty; `units_due == ("m.f",)`; `read`, `units == ("m.f",)`, spans both |
| the same with a `Confirmation` of code `confirmed` at the current digest and the obligations known | no `read`; the next rule |
| a `Confirmation` of code `addition` at the current digest, spans `s1` marked `reread` | `reading_spans == ("s1",)`; `read` with `s1` |
| a `Confirmation` of code `unattested` at the current digest | `units_due` still holds the unit |
| a `Confirmation` of code `abstained` at the current digest | `ask`, no question, warrant `(confirmer, abstained)` |
| a `Confirmation` at a digest the restatement no longer has | the unit is due again |
| a unit with spans all settled by confirmed abstentions | no unit due |
| a reading with `reread` and rung `clauses` | `next_rung == "formula"` |
| every code in a warrant | in the code table (the `Move` validator) |
| `State` and `SpanReading` built as before | still build (the defaults) |

Built: `uroboros/state.py`, `uroboros/next_move.py`, `tests/test_state.py`, `tests/test_next_move.py`, `tests/test_episode.py` (the encoding of the new values), `tests/test_report.py` (the State fixture gains the field). The interface as frozen: `RUNGS`, `next_rung`, `SpanReading`'s four fields, `Confirmation`, `State.confirmations` (the last field, no default), `pending_spans`, `reading_spans`, `units_due`, `unit_obligations`, `Move.units`. Decisions of the lead, 2026-12-06 (made in the build): (1) `pending_spans` and `reading_spans` as frozen plus the formula-span condition below; `read` takes the existing criteria for the spans that need reading, plus `reread` spans, plus the unsupported spans, plus the spans of the due units; `run` sets `reread` on a formula-rung span whose entries all dissented; tests show the old behaviour kept in each of the four cases (a reviewer or abstention check that abstained goes to `ask`; `state.unsupported` spans are read again; a dissented span is read again and a confirmed sibling settles it; a formula span with an unconfirmed review is not pending). (2) `run.assemble` passes `confirmations=()` in this commit. (3) A check finding, or a confirmer's writer fault, is a `Confirmation` whose result names its source (`example_check` or `writer`). Decision of the lead, 2026-12-06 (made in the build): `report.py` is in this unit's scope. The report names the residuals of the example check with their units and details: `bounded`, `unsupported_query` and `contradicts_example` where they stand, and `not_decidable` as a residual that did not block (State holds it as a `Confirmation` of source `example_check`). Readings of the worker, not yet ruled on by the lead, where the text left the choice, each to be confirmed:
- `unit_obligations` takes the prose obligations by their provenance span being a brief span (never by authority: an example's obligation has authority `brief` too).
- `pending_spans` adds one condition to the text's: a formula-sourced span (its `reader` is not None) is pending only when some admitted entry's per-span review confirmed it. Without it a span whose reviewer dissented or abstained would be pending and its unit due.
- `next_move`'s `read` rule takes the spans that need reading by the criteria it had (an unread span, a reader's abstention, a dissent, `reply_incomplete`, a checker refusal, `state.unsupported`), plus every span marked `reread`, then the spans of the due units. It does not take every member of `reading_spans`, which holds a span whose reviewer abstained: that span goes to `ask` as before.
- A `Confirmation`'s `result` is also the shape of a finding that kept the confirmer from being called (`ConfirmResult` with source `example_check` and the finding's code, its detail as the reason) and of a confirmer's writer fault (source `writer`). That is how `ask` carries the text of an example check left undecided, and how `remeasure` names a unit.
- `ask` names the dissent's own text (`confirm_acts.acts(...).text`) for a span a current dissent sent down, once the reading budget has ended on it; the text the table gives as `([ids])` is the ids joined, as unit 19's decision (2) says.
- `run.assemble` passes `confirmations=()` in this commit (unit 21's file; one line) so that State still builds.

#### 2C unit 21: `run.py` and `cli.py`, the ladder, the confirmation and the statuses

Purpose. `run` walks a span down the ladder, confirms the units that are due, and gives the statuses of Status.

Files. `uroboros/run.py`, `uroboros/cli.py`, `uroboros/record.py`, `uroboros/codes.py` (the remedy text of four rows, no new row),
`tests/test_acceptance.py`, `tests/test_two_sign_acceptance.py`, `tests/test_two_sign_answers.py`, `tests/test_cli.py`, `tests/test_record.py`. Depends on. Unit 20. Tier
Sonnet. An exception to "one unit is one module".

Frozen interface.

- `run.Instruments` gains `read_code(brief, span, *, number_from) -> gse_code.Reading`, `clauses(brief, span, *, num_predict, timeout, previous) ->
  ClausesResult` and `confirm(brief, unit, restatement, *, num_predict, timeout) -> ConfirmResult`. `cli.real_instruments()` gives
  `gse_code.read_span` with `gse_code_seed.seed()`, `clauses.propose` and `confirm.confirm`. A test gives fakes.
- `run._read_span(run, span)` walks the ladder from the span's start rung (`reader`, or the rung below the last when the span is `reread`):
  1. rung `reader`: `read_code`. `read`: the obligations are proposed; `non_bearing` is an abstention; `refused` goes to the next rung.
  2. rung `clauses`: `clauses` then `clauses.read_clauses`. `proposed` and read: the obligations are proposed. `abstained`, or every clause
     `non_bearing`: an abstention. `unattested`, or a refusal of any clause: the next rung. A writer fault is the instrument's `remeasure`.
  3. rung `formula`: the existing sequence, unchanged: `propose`, the checker, `gse_code`'s GSE call (`read_gse`), the per-span reviewer on each
     admitted entry (`_review_one`). An entry the reviewer confirmed has its per-span check.
  4. An abstention at any rung is judged by `_review_abstention` (unchanged): confirmed, the span is settled; dissent, the span is
     marked `reread` and its rung is the next one; abstained, `ask`.
  5. The `SpanReading` records the rung, `code_reading` and `clauses`. The calls are recorded as `gse_code` and `clauses` in `_took`.
- `run._confirm(run, unit)`: first `example_check.check` over the unit's prose obligations and the brief's examples. A `contradicts_example` finding
  marks the spans of its deciding obligations `reread`, one rung down, and shows the next call of each span the refusal in full (the checker's
  refusals are shown in full, being deterministic: the example's lines and the outcome); the confirmer is not called on that pass. A `bounded` or
  `unsupported_query` finding (the lead's decision, 2026-12-06) is not a pass: the confirmer is not called, the unit's obligations stay `proposed`,
  no span is marked `reread` (re-reading would give the same readings), the finding is recorded as a named residual (the example's lines and
  the solver's code) in the record and the report, as a `bounded` region is, the unit stays due, and the pass counts one against the reading
  budget like a refusal; when the budget ends the run hands back (`ask` with no question) with the residual's text. Else `restatement.restate(unit, unit_obligations, brief)`, `confirm.confirm`, a `Confirmation`, and a `confirmation`
  record entry (`unit`, `digest`, `code`, `reason`, the quotes, `broad`, the acts). `confirmed`: the unit's obligations become known. A class: `confirm_acts.acts`; each
  span it names is marked `reread` with its rung moved one down, and `FACT` is added to what the next call of that span shows (the clauses
  `previous` lines and the reader's, as `_ABSTENTION_FACT` is). `unattested`: nothing is marked; the unit stays due. `abstained`: `ask`. A writer fault
  is `remeasure` of the confirmer.
- `run._read(run, current, move)`: reads `move.spans` that need it (not the pending ones), then confirms `move.units`. The reading budget
  counts the pass as a re-read when any of its spans was read before, and its progress is more confirmed spans (unchanged).
- Status (`run._span_obligations` and `run._obligations`): a prose obligation is `known` when its unit's `Confirmation` at the current digest is
  `confirmed` and, when its span's rung is `formula`, the per-span reviewer confirmed it. Else `proposed`. An example is `known` already.
- The four remedy texts and consumers of The code table named in Codes Phase 2C adds are changed, in the table and in `codes.py`.

Test defaults, so that the existing end-to-end tests keep their move sequences. `tests/test_cli.py`'s `instruments(...)` and the bases of
`tests/test_acceptance.py`, `tests/test_two_sign_acceptance.py` and `tests/test_two_sign_answers.py` give the three new instruments these
fakes: `read_code` returns a `refused` Reading (`unread_token`); `clauses` returns an `unattested` result (never `abstained`: an abstention would
reach the abstention check and settle the span before the formula rung ran, and every scripted reading would disappear); `confirm` returns
`confirmed`. A `read` move reads its spans and then assembles the State again and confirms the units then due, in the same move, so a
first reading and its confirmation are one `read` move. With these defaults every existing end-to-end test passes with its moves unchanged;
a test that asserts the whole record's kinds is updated for the `confirmation` entries and the new calls, and each such change is
reported. These test files are in this unit's Files.

Tests that must fail before the unit exists (scripted instruments):

| Case | Expected |
|---|---|
| a span the fixture lexicon reads; the confirmer confirms | one `read_code` call, no `clauses` and no `reader` call; the obligation `known` after the confirmation; the record has a `confirmation` entry |
| a span the lexicon refuses; the clauses are read | no `reader.propose` call; the clauses' obligations `known` after the confirmation |
| a span refused at both | the formula rung runs, `read_gse` and the per-span reviewer are called; the obligation is `proposed` until the confirmation, and not `known` when the reviewer dissents |
| a confirmer `addition` quoting the line of a `reader`-rung obligation | the span is marked `reread` at rung `clauses`; the next read calls `clauses`, not `read_code`; the dissent's reason is in no model message |
| a span at rung `formula` and a dissent | the span is re-proposed with the fact line |
| an example check `bounded` or `unsupported_query` on a unit | the confirmer is not called; the obligations stay `proposed`; one pass is counted against the budget; at the budget's end the run hands back naming the residual |
| a confirmer `unattested` | no span marked; the confirmer is called again; after the reading budget the run hands back |
| a confirmer `abstained` | `ask`, no question; hand back with the text of unit 20 rule 4 |
| a reading that contradicts an example | `contradicts_example`; its deciding spans are `reread` one rung down; the confirmer is not called on that pass; the next call of the span shows the refusal in full |
| a unit whose obligations changed after a confirmation | confirmed again |
| `reader.propose` | is not called for a span the first or second rung read |
| `review.review` | is not called for any entry of the first two rungs |
| `review.review_abstention` | is called for a `non_bearing` reading |

Built: `uroboros/run.py`, `uroboros/cli.py`, `uroboros/record.py`, `uroboros/codes.py` (the four remedy texts and the Controller read consumers, and the main code table's four rows), `uroboros/next_move.py` (a settled span marked `reread` is read again; the due units' spans are the pending ones), `tests/ladder_fakes.py` (the three default fakes), `tests/test_cli.py` (the unit's rows), `tests/test_record.py`, `uroboros/report.py`, `tests/test_report.py`, and the existing tests whose fixtures or counts changed (below). Readings of the worker, not yet ruled on by the lead, where the text left the choice, each to be confirmed:
- The record: a new kind `confirmation` (the unit, digest, source, code, reason, both quotes, `broad`, the spans, the acts). The rungs' replies, the skipped clauses rung (`reply`, source `clauses`, code `skipped`, detail "no callable to read the clauses for"), the example check's findings (`reply`, source `example_check`) and the abstention check's verdict are `reply` entries with their source; no other kind is added.
- A finding of the example check that kept the confirmer from being called is held in State as a `Confirmation` whose result has source `example_check` (unit 20's reading); a `bounded` or `unsupported_query` finding marks no span, a `contradicts_example` finding marks the spans of its deciding obligations (none when it has none: the unit then stays due and the budget ends it).
- A formula-rung span none of whose entries the per-span reviewer confirmed, the last of which it dissented from, is marked `reread` (rung `formula`: the same rung again); this keeps the old behaviour that a dissented span is read again, within the rule that a span with a proposed obligation is pending unless `reread`.
- (Decided by the lead, 2026-12-06: the carry-over stays; the person's answer is its own authority and does not change what the confirmer judged of the other readings; `carried` is a row of the Confirmer in the code table, and the record names the source `answer`.) A teacher's answer that replaces a reading changes its unit's digest, since the replaced reading leaves the restatement (it no longer has authority `brief`). Without more, the unit's other readings would revert to proposed and be confirmed again after every answer, which changes the end-to-end moves the unit says must not change. `run._replace` carries each `confirmed` Confirmation of the unit from the old digest to the new, and the record names it (`confirmation`, source `answer`, code `carried`, a row of the code table).
- Decided by the lead, 2026-12-06: `gse_code.read_span` and `chosen_callable` no longer fault on a declaration with an unannotated parameter: the span is refused `frame_unbuilt` (unit 15's `WHYS` gains the name), the clauses read refuses the same way, and `run` holds no guard of its own.
- Decided by the lead, 2026-12-06: the gate is per unit (unit 20, rule 2): a unit is due when its own spans are settled, whatever other units' spans are doing. A span that stays unread therefore no longer hides a collision among other units' readings; Phase 2S acceptance checks 1 and 1A pass as before Phase 2C with no scripted abstentions (the ones this worker had added are removed). At the reading budget's end the run hands back naming the spans and units left unconfirmed; the gate is not released.
Existing tests whose expectations changed: `tests/test_episode.py` (the call names of a plain run gain `gse_code`, `clauses` and two `confirmer` calls; the delta test reads the `gse_code` call), `tests/test_episode_paths.py` (a plain run replays 18 calls, not 12), `tests/test_cli.py` (the abstention reply is the one whose source is `reader`).

#### 2C unit 22: the brief's words in the request

Purpose. The writer sees the brief's words, verbatim, beside the checks. The earlier writer's request put the brief's whole prose first
(`interface_build._message`); the writer here sees only checks rendered as Python.

Files. `uroboros/render_enforcement.py`, `uroboros/render_request.py`, `tests/test_render_enforcement.py`, `tests/test_render_request.py`.
Depends on. L7.

The rule is one derivation, N renderers: both renderers already take the `brief`. `Enforcement` gains `words: str`, which is `brief.text` verbatim
(prose and examples). `request` has a new second section, after the instruction and before the functions, in every kind that has a request:

```
The brief, in the person's own words (read-only; the checks below come from it):
```text
<brief.text, verbatim, with its trailing whitespace removed>
```
```

It is read-only context and not a check: the compiler enforces tests, slots and exclusions, and reads none of the brief's prose, as it reads
none of `Move.context`. So the rule "differ in wording, never in content" holds: what is enforced is all in the request, and the request's
one addition is words that nothing enforces. The run record logs `Enforcement.words` with each request. A pass count is still never shown;
an example is the person's words, not a score.

Tests that must fail before the unit exists: for each of the five kinds, `request(...)` contains `enforcement.words` verbatim as its second
section; the brief with examples is in it with its `>>>` lines; `enforce(...).words == brief.text`; the sections after it are as before and in
the same order; the request digest changes when the brief's text changes and nothing else does; a brief with no prose (examples only) renders; no
section carries a count of passing tests.

Built: `uroboros/render_enforcement.py` (`Enforcement.words`, the last field, `brief.text` verbatim), `uroboros/render_request.py` (the
section `_words`, after the instruction, `brief.text` with its trailing whitespace removed), `tests/test_render_enforcement.py` (three
rows added) and `tests/test_render_request.py` (the rows above; the old "nothing to say" row now carries the words section). The run
record does not log `Enforcement.words`, and `run.py` is not changed: the brief's text is in the episode header and the request itself is
recorded with each send, so the words are in the record through them (the lead's ruling, 2026-12-06). The request reads `brief.text`
directly, not `enforce(...).words`: the same text, without a second enforcement.

#### 2C unit 23: the corpus's briefs

Purpose. The stress corpus's worked examples move into its briefs, in doctest form. `intent.md` keeps them as the runner's answer key, unchanged.

Files. `experiments/stress-20261205/tasks/*/brief.txt` and the briefs of the levels, `tests/test_corpus_examples.py`,
`tests/fixtures/discount_price/brief.txt` and `tests/fixtures/discount_price/decl.py`, `tests/test_two_sign_acceptance.py`. Depends on. Units 3, 4,
5 and 21. Haiku, with the lead reading each brief's diff against its `intent.md` (a worker does not judge its own unit).

Rule of transcription. An example is transcribed only where `intent.md` gives a concrete call and its concrete result, in the form
`name(args) -> value` or `name(args) raises E`, as an intended example. Not transcribed: a result `intent.md` marks as not intended ("Coupon
first would have given 200: that is NOT intended"), a prose consequence with no call, an "open point". A call that `intent.md` gives as
`name(args) raises E` is transcribed as a block with a Traceback of that class (`Traceback (most recent call last):` then `E`); on a declared
function with a return annotation it compiles to a point obligation (S15), on any other callable to a history. A sequence on a class
(`push(5); push(3); size() -> 2`) is one block on a fresh receiver; a block that `intent.md` says continues from an earlier state is the same block.
Each block follows a blank line and is followed by one. Prose is not changed. A call with no stated result is not transcribed.

Example (discount_price):

```
Prices and coupons are whole cents.
The percent off is a whole number from 0 to 100.
The percentage is taken off the price first, and then the coupon is taken off what is left.
The amount taken off by the percentage is rounded down to a whole cent.
The result is never below zero.

>>> price_after(1000, 10, 50)
850
>>> price_after(1000, 50, 600)
0
>>> price_after(999, 15, 0)
850
>>> price_after(199, 33, 0)
134
>>> price_after(100, 0, 500)
0
>>> price_after(100, 100, 0)
0
```

`tests/test_corpus_examples.py`: every brief of `MANIFEST.json` that has a `>>>` line compiles with no refusal and no conflict
(`example_compiler.compile_all`, `example_conflicts.conflicts`) against its own `decl.py`; every brief without one is listed in the test as having
none, so a brief that loses its examples is seen. The two-sign acceptance test is edited to read its brief and declarations from
`tests/fixtures/discount_price/`, copies of the files as they were before this unit: its checks (the sequence `read`, `read`, `ask`, the
`E` answer, the delivery) describe that brief, and the examples change what a run of the new brief does. `tests/test_manifest.py` still
passes. The fleet job and `RUN.md` are not changed.

Built: the 43 briefs of MANIFEST.json that have an intended example carry their examples (190 blocks, 787 stated results; the 44th,
`adjust_value`, has none, its intent gives no intended call), in `tests/test_corpus_examples.py` (compiled with no refusal and no conflict,
all pass). The two-sign test reads `tests/fixtures/discount_price/` (copies of the pre-unit files), reached as `TASK` by
`tests/test_solver_memo.py` and `tests/test_memo_identity.py`, which script that run. Decisions of the lead, 2026-12-06, applied: a level's brief carries the examples of every level up to it, as its
prose does; `normalize_scores([-10, 0, 10]) -> [0, 50, 100]` is carried, the compiler folding a unary minus inside a display (unit 3,
step 9); the library level 2 tie (Zed and Abe) is dropped, as intent names no member for its lends; `lend("cy", "Emma") -> False` is
carried, since `lend` is declared to return bool; the session_cache level 1 `drop` sentence keeps only `drop("never") -> False`, as its
own fresh group, since its other calls need a `put` that intent does not state in that sequence. Not transcribed, as intent states no
argument or result for them: `int_sqrt`'s `10**12` is written as `1000000000000` (the same value); the `restore` and `fetch_at` calls with no
time; the `ship` of a sku whose quantity intent does not give; `find_room` with no rooms; the negative `add`; a `put` replacing a key; the
restore-replaces-everything group.

#### 2C unit 24: the documents

Purpose. The approved text in the documents.

Files. `docs/SEMANTIC_COMPUTER.md` (part 2, The controller's moves' `read` row, What the writer sees, Rival resolution's worked-example bullet, The
two-sign partition's region table and its note on the domain, The contract from the brief, the source table), `docs/INTENT_LANGUAGE.md`
(Obligations, with rule 2, Histories' outcome channels, The solver, The reader, Proposal forms, Examples, Checker codes),
`docs/BUILD_SPEC.md` (this section and the rows of the module tables), and `docs/SEMANTIC_OPERATORS.md` (the Realization table's rows for
`return_or_raise` and `exception_class`, which say they act on histories only: they now also act on an expression obligation that states a
raise, unit 0d). `docs/THESIS.md` holds no claim that this phase changes and is not touched. Built by the lead's commit that writes them;
this row is `built` then.

Built: the approved text was written by the lead's spec commit 6c92198a, in SEMANTIC_COMPUTER.md (the read row, What the writer sees, the
worked-example bullet of Rival resolution, the region table and its domain note, The contract from the brief, the source table) and in
INTENT_LANGUAGE.md (A raise, the Obligations status rule, the outcome channels, The solver, The reader, Proposal forms, Examples). Unit 24
checked each listed place against this design and found those in place. It added two rows to SEMANTIC_OPERATORS.md's Realization table
(`return_or_raise` and `exception_class` also act on a body that states a raise, unit 0d) and a sentence to INTENT_LANGUAGE.md's Examples on
`contradicts_example`. The codes `contradiction` and `contradicts_example` belong to their own sources (the example compiler and the example
check), not to the proposal checker, so they are not in INTENT_LANGUAGE.md's Checker codes (the lead's ruling, 2026-12-06). THESIS.md is not touched.

#### 2C unit 25: the acceptance of the phase

Purpose. The checks below, in `tests/test_contract_acceptance.py`.

Files. `tests/test_contract_acceptance.py`. Depends on. Units 21 and 22. Tier Sonnet.

Built: `tests/test_contract_acceptance.py` (31 tests: 25 pass and 6 are `xfail(strict=True)`, each naming what the built system does otherwise; no
module was changed). The checks are the spec's 1, 2, 3, 3b, 3c and 4 and its 5 (the consistency check, held inside the harness on every run
of the file); the spec's 6, the live procedure, is the lead's. The results are under Acceptance of Phase 2C, Results. Readings of the worker,
where the text left the choice: the confirmer is the real `confirm.confirm` over a scripted `chat` (so its reply is parsed and its quotes are
checked by the real code); `clauses.read_clauses` is patched in the harness to the fixture lexicon, since `run` calls it with no lexicon and
`Instruments` has no seam for it, so the seed would stand in at rung 2 (a gap of the seam, not worked around in `run.py`); the checks share runs
through module fixtures, which keeps the file at about a minute.

#### Acceptance of Phase 2C

Deterministic, in the manner of `tests/test_acceptance.py` and `tests/test_two_sign_acceptance.py` (the lead's decision): the readings of the
4B, the reviewer, the clauses and the confirmer are scripted; the reader's lexicon is the fixture lexicon (so no check depends on the seed's
entries, which unit 15a tests on their own); the
writer is scripted; `--no-detective`; everything else is real. Each check asserts on `<out>/record/run.jsonl`, the episode and the report.
The unit tests use synthetic contracts and not the corpus briefs.

1. **(c) Every example in a brief becomes a known obligation with no model call.** A brief of examples only on `price_after`, and one on
   `MinStack` with the receiver implicit, with instruments that fail the test when any model instrument is called: the `examples` entry names
   each block with `compiled`; every example's obligation is in the confirmed set from the first state; tests enrolled for them are the
   examples' histories; the point examples are in the solver's premises; a scripted writer's right reply is delivered; and a brief with a refused example exits 2 and writes no record.
2. **(a) Prices and coupons.** The `discount_price` brief with its examples (the corpus's, unit 23), readings scripted. Sentence 1, "Prices
   and coupons are whole cents.": the fixture lexicon refuses it, the clauses are scripted to abstain, the formula proposal is scripted to the
   pilot's own miss (`result == price - price * percent_off // 100 - coupon`), the per-span reviewer scripted to confirm. The unit's
   confirmer is scripted to dissent with class `addition` and a restatement quote taken from that line. The quote is attested; sentence 1 is
   marked `reread`; the formula rung's re-proposal is scripted to abstain; the abstention check to confirm; the second confirmation to confirm.
   (With the example check on, the readings of sentences 1, 3 and 5 are inconsistent among themselves at `(1000, 50, 600)`, so the check
   passes them, `consistent`: that collision is Phase 2S's. The confirmer is what removes sentence 1.) Then: the run holds no obligation from sentence 1; no `answer`; and with the other sentences read as in the Phase 2S check 1 the run's
   first `ask` carries a question whose readings include one that predicts 0 at the witness `(100, 100, 100)`, or the run delivers. With
   the confirmer scripted to confirm at once instead, the obligation from sentence 1 is known: that is the pilot's miss, and the check
   shows the confirmer is what removes it.
3. **(b) Changing the contract changes what is derived, tested and repaired** (prompt 246), on a variation the system has not seen. Two
   briefs on `def band(n: int) -> int` read by the fixture lexicon. Brief A is the sentence `If n is under 10, the result is 5; otherwise,
   the result is 7.`, a blank line, and the block `>>> band(11)` then `7`. Brief B is `If n is under 12, the result is 5; otherwise, the
   result is 7.`, a blank line, and the block `>>> band(11)` then `5`. They differ in one clause and in one example: the restatement text differs in that clause only; the obligations'
   applicability differs; the separating history and the writer request differ (the request holds the changed brief text verbatim, and the
   changed test); a scripted writer right for the first is refused by the second's test and repaired by a request that names the step.
3b. **A reading that contradicts an example is refused, by the solver, with no model.** On `band` with the example `band(11) -> 7`, a reader
   rung scripted to read "If n is under 12, the result is 5." alone: `contradicts_example`, naming the example's lines; the span moves to the
   `clauses` rung; the confirmer is not called on that pass. With the sentence read as `n < 10 -> 5` and `n >= 10 -> 7` it is `consistent` and goes on.
   A point example pins its input: the partition class at `n = 11` is `dof_plus`; and an example against a prose collision reaches Phase 2S's
   repair question, in which "the example yields" is among the rivals.
3c. **A conditional raise is stated, partitioned, tested and repaired like a returned value** (Rohan, 2026-12-06: "Yes it should"). On `def
   band(n: int) -> int`, the fixture lexicon, a brief of the sentence `If n is negative, the function raises ValueError.` then `If n is
   at least 0 and under 10, the result is 5.` then `If n is at least 10, the result is 7.` (decision 4 after the acceptance: the first
   wording, `If n is under 10, the result is 5; otherwise, the result is 7.`, collided with the raise at every `n < 0`) and the block `>>> band(-1)` with a Traceback `ValueError`. (i) The example is a
   known point obligation, `result == raises(ValueError)` at `n == -1`, with no model call; the sentence is read by the first rung into a
   required obligation of the same body under `n < 0`. (ii) At `n = -1` the partition class is `dof_plus` with the one allowed outcome the
   raise, and so at every probe with `n < 0`; at a probe with `0 <= n < 10` the allowed outcome is `5`. (iii) The example check on a reading of `If n is
   negative, the result is 0.` is `contradicts_example`; with both that sentence and the raising one the partition at every probe with `n < 0` is a
   `collision`, which reaches Phase 2S's repair question, whose readings include one that predicts `raises ValueError` and one that predicts
   `0`, with the text `raises ValueError` and never `Raised(...)`. (iv) The tests the plan enrols for the raise are rendered with
   `pytest.raises(ValueError)`; a scripted writer that returns 5 at `n = -1` is `contradicted` by the observer, naming the step, and a
   repaired reply that raises is `passed`. (v) A reading `result >= 0`, scripted into the formula rung for a sentence of the brief, beside the raising sentence
   leaves every probe with `n < 0` `dof_plus`, not a collision (S16). (vi) No `Raised` object appears in any text sent to a model or shown to the person.
4. **(d) A planted addition in a restatement is dissented with a checked quote.** A reading of `band` that carries one obligation the
   brief does not state (scripted into the reader's rung); the confirmer scripted to dissent `addition`, quoting the added line: attested, the
   span `reread`, the obligation not known. The same with a quote that is in neither the brief nor the restatement: code `unattested`, no span
   marked, the unit confirmed again. A `contradiction` with only one quote: `unattested`. An omission quoting an example line only: attested, every span that holds an obligation of the unit read again, the example untouched.
5. **Consistency, on every run of the checks above.** No `reader.propose` call for a span the first two rungs read; no `review.review` call for
   an entry of the first two rungs; every `confirmation` entry's `digest` equals the digest of the restatement text of its unit at that time; the
   brief's words are the second section of every writer request; the reason of a dissent is in no message to a model; the record has no
   `answer` that no `question` preceded.
6. **The procedure, not a gate (run by the lead on a live 4B).** (i) The held-out evaluation of Prompt text on fresh briefs and sentences. (ii)
   The corpus: `discount_price` and the `room_booking` levels, as the Phase 2S procedure ran them, with the examples in the briefs; the report
   states how many spans each rung read and how many confirmations dissented.

##### Results (2026-12-06, unit 25)

As first written, 25 passed and 6 strict xfail. After the decisions below ("Decisions made after the acceptance") every check passes and no xfail
of the acceptance file remains; read the paragraphs below with those decisions.

`tests/test_contract_acceptance.py`: 25 passed, 6 strict xfail. Instruments scripted: the 4B's formula proposals, its clauses, the per-span
reviewer, the abstention check, the confirmer's chat and the writer. Real: the deterministic reader over the fixture lexicon, the example
compiler, the example check, the restatement, the confirmer's parse and quote check, the solver, the partition, the planner, the
renderers, the observer and the record. The consistency check (the spec's 5) is asserted in `build` on every run of the file: the calls of
`propose` and `review` equal the formula-rung replies of the record and none reads a span the first two rungs read unless a confirmation
named it; every `confirmation` entry's digest is the digest of the restatement the confirmer was shown (it does not recompute `restate(...)`
from the State); the brief's words are the second section of every writer request; the dissent's reason (a sentinel) is in no message to a
model; no `Raised(` is in a text sent to a model or in the stdout; the record has no `answer` before a `question`.

- Check 1: passes as to the compiled blocks, the `known` obligations in the first State, no instrument that a model stands behind called, the
  region at an example's inputs `dof_plus` with the example deciding, and the exit 2 and no `out` of a refused example. Strict xfail: every
  example has an enrolled test. At `--ceiling 150` the plan enrols the test of the first example only; a point example is a test of its own only
  where it separates a rival (the same cause as the xfails of checks 3 and 3c iv). With the examples at `(1000, 10, 50)` and `(100, 0, 500)` and
  a ceiling of 20000 both were enrolled (a run of about two minutes, which the file does not repeat).
- Check 2: the rungs read the five sentences of the corpus brief (one block of six calls, so one history example `x1`) as follows. Rung 1
  (`code_reader`, fixture lexicon) refuses all five (`unparsed` for 1 to 4; `unread_token` on `never` for 5). Rung 2 (`clauses`) abstains for
  1 and is unattested for 2 to 5. Rung 3 (formula) proposes 2, 3 and 5; abstains for 4 (the abstention check dissents, then confirms); for 1,
  whose rung-2 abstention the abstention check dissents from, proposes the pilot's miss on the next read, and abstains at rung 3 after the
  confirmer's `addition`. Observed sequence of the confirmer, as first built: `confirmed` (sentences 2, 3 and 5: sentence 1 is then unread, the
  per-unit gate), then `addition` quoting the numbered line of `s1.1` (attested: span `s1`, broad empty); sentence 1 is re-read and
  abstains (the abstention check confirms); no third call is made, since the unit again has the digest of the first confirmation. After
  decision 3 below the sequence is `addition` (the unit is not due while sentence 1, attributed to `price_after`, is unread), then
  `confirmed`, at the digest the unit has without `s1.1`: the spec's "second confirmation to confirm" happens as worded. The run holds no
  obligation from sentence 1 and no `answer`, and its first `ask` is the collision question with the readings `returns 0` (C) and
  `returns -100` (D). With the confirmer confirming at once there is one call, `confirmed`; `s1.1` is `known`, its body equal to
  `s3.1`'s, and the first question (at `(100, 100, 100)`) has no reading that returns 0: the confirmer is what removes the miss.
  Decision 2 after the acceptance: the corpus's six `>>>` lines are six point examples `x1.1` to `x1.6`, and the example check's findings
  are six `consistent`. The witness of the first ask is path-dependent by design (decision 7): on the dissent path it is `(0, 0, 100)`,
  and the question's `yield_nearest` reading (C, the minimal yield) returns 0, which is what the corpus's examples state wherever the
  stated formula is below zero; the check asserts that and is a plain test. `(100, 100, 100)` is the first ask on the confirm-at-once path.
- Check 3: the restatements of `band` A and B differ only in `10` and `12`; the obligations' applicability, the enrolled tests
  (`band.band(10)` against `band.band(12)`) and the request differ; each request holds its own brief verbatim. Strict xfail: a writer right for A
  refused by B's tests and repaired. B's tests are at n = 5, 12 and 13, none at n = 11, so A's writer is delivered for B and fails B's own
  example (`band(11)` is 5). An example whose input the prose already covers is not tested.
- Check 3b passes. A reading `n < 12 -> 5` against `band(11) -> 7` is `contradicts_example` (the finding, no model), naming brief lines 3 to
  4; the span goes to the clauses rung with the refusal in full; the confirmer is called only after the pass; read as `n < 10 -> 5` and
  `n >= 10 -> 7` it is consistent and goes on to delivery. The region at `n = 11` is `dof_plus` (7,), `x1` positive. An example against a
  prose collision (`n < 12 -> 5`, `n > 10 -> 7`, `band(11) -> 7`) reaches the repair question with `yield_on_region:x1` (the example yields)
  among the rivals.
- Check 3c on the spec's own brief (as reworded by decision 4 after the acceptance): (i) passes: `x1` is a known point `Obligation`
  `result == raises ValueError` at `n == -1` in the first State, no model call, and `s1` is read by rung 1 to the same body under `n < 0`
  (and `s2`, `s3` by rung 1). (ii) passes: every probe with `n < 0` is `dof_plus` with the raise as the one allowed outcome, and the probes
  with `0 <= n < 10` allow 5. (iii) passes: `If n is negative, the result is 0.` against the raising example is `contradicts_example`;
  with both sentences every probe with `n < 0` is a `collision` whose question has `raises ValueError` and `returns 0`. (iv) passes: the
  plan enrols `with pytest.raises(ValueError)`, the writer's 5 at `-1` is `contradicted`, the repair request names the step and the repaired
  reply that raises is `passed`. (v) passes: with the second sentence read by the formula rung as `result >= 0` every probe with `n < 0` is
  `dof_plus` with the raise. (vi) passes: no `Raised(` in any request, question, restatement, confirmer message, stdout or report; the
  spec's brief asks no question.
- Check 4 passes. A planted `s1.3` (`result >= 0`) in the code reader's reading: `addition` quoting its numbered line, attested, `s1` re-read
  at the clauses rung, no construct before the re-read, `s1.3` absent from the end. A quote in neither text: `unattested`, no span marked, the
  confirmer called again at the same digest. A `contradiction` with one quote: `unattested`. An `omission` quoting `>>> band(11)` only:
  attested to the example, `s1` read again, `x1` unchanged.

##### Decisions made after the acceptance (2026-12-06, the lead's, after unit 25)

1. **Every example is a test.** `next_move.tests_for` enrols each compiled example at its own grounding, whether or not it separates a
   rival: a point example (a known `Obligation` whose provenance is an example block, its applicability `role == literal`) is the test
   `observer.test_id(ob, probe)` at the probe of those literals (kind `expression`, the function's path); a history example was already
   its own witness test. A rival's fence at the same probe of the same obligation is the same test (one id). Built; tested in
   `tests/test_next_move.py`. Check 1's every-example test and check 3's refuse-and-repair test, strict xfails of the acceptance, pass
   and are plain tests; check 3c (iv) stays an xfail (see decision 4).
1a. **The planner's speed-ups give the same results (the lead, 2026-12-06).** Decision 2 below multiplies the point premises the planner
   holds, and the planner's cost with them; two changes to `separators.py`, each its own commit, each proved by
   `tests/test_planner_identity.py` (every plan, outcome list and partition of the scenarios of `tests/test_partition.py` and
   `tests/test_two_sign_acceptance.py`, and of point-example scenarios of its own, equal to the reference kept in the test, as
   `tests/test_memo_identity.py` does for the memory).
   (a) `_deduplicated` keeps a seen set of `value_key`, the exact-typed canonical text, not a pairwise `values.same`. Built.
   (b) A point premise (a required or forbidden obligation whose applicability is a conjunction of input equalities) that the probe's
   inputs make false constrains nothing there, so `_Expression.directions` and `.predictions` leave it out of the premises they hand
   the solver; the domains are still drawn from the whole set. The solver's witness assigns every role of the claim's component, and
   the value it picks for a role depends on the roles it enumerates, so `directions` drops the premises only when the component,
   apart from the inputs, is the same without them (else it keeps them all), and puts back into the witness the input roles only the
   dropped premises joined. Built. On the corpus brief with its six points (ceiling 40) the plan takes 14 seconds, from 44 with (a).
   (c) `_computed` remembers each term's computed values by the term's identity and the probe's exact-typed key (the same premise terms are
   computed at the same probes by every rival; equality of terms is not the key, since `Lit(1)` equals `Lit(True)`). Built. The plan
   takes 11 seconds.
   (d) `solver._extend` decides whether a named value is already a member of a domain by a set of exact keys (`solver._exact_key`: a scalar's
   repr, a container's type and its elements' keys in a sorted order, a Raised by its exception), not pairwise by `values.same`; a value
   or a member with no key (outside the sorts, `UNLISTED`) keeps the pairwise test. Built. The plan takes 9.7 seconds; each `discount_price`
   fixture of the acceptance about 45 (from about 90 after (b), with decision 3).
2. **Calls of a declared top-level function in one doctest block are point examples.** A block of several groups, each a call of a
   declared top-level function (no receiver, no assignment) that states a value or a raise, with a declared return and every parameter
   a literal, compiles to one point `Obligation` per call, ids `x1.1`, `x1.2`, ... (a function has no receiver state for the calls to
   share); `Compiled.obligations` holds them and `Compiled.obligation` is the first. Any other block (an assignment, a bare call, a
   method, a function with no declared return, a defaulted parameter left out) stays one history. `Compiled.history` is still the
   whole block's. Built in `example_compiler.py`; `run.py` and the examples entry of `cli.py` read `obligations`. Check 2: the
   corpus's six lines are the points `x1.1` to `x1.6`, and the example check's six findings are `consistent`; its strict xfail passes.
3. **A unit is due only when every span attributed to it has a reading or a confirmed abstention (the lead, 2026-12-06; the part of the
   per-unit ruling at "Decided by the lead, 2026-12-06: the gate is per unit" that it changes).** The gate stays per unit. A waiting span
   that holds an obligation is its unit's own, as before. A waiting span that holds none (unread, refused, or an abstention not yet
   confirmed) is attributed to the unit of the callable `gse_code.chosen_callable` picks for it, the reader's own selection (`State.attributed`,
   one `(span id, unit)` pair for each span, `run._attributed`, made once; the unit is the callable's path cut to two names, as
   `restatement.unit_key` cuts a scope path); where no callable can be chosen it is attributed to none and holds back every unit.
   Confirming a unit while a sentence about it is unread would only draw an omission, and a collision asked before its readings settle may
   be asked about the wrong premises. `State` gains the required field `attributed` (last). Phase 2S checks 1 and 1A are given scripted
   abstention confirmations again, with their reason in the tests (the abstaining sentences of `discount_price` are about its one callable).
   Decision 6 below corrects the attribution of a span nothing reads.
4. **The brief of check 3c does not collide with its own raise (the lead, 2026-12-06).** Its sentences are `If n is negative, the function
   raises ValueError.`, `If n is at least 0 and under 10, the result is 5.` and `If n is at least 10, the result is 7.` (no "otherwise",
   which would say 7 at `n < 0` too), then the example. Check 3c (ii) and (iv) pass. Built in `tests/test_contract_acceptance.py`.
5. **The lexicon of the clauses rung is carried by the Instruments.** `run.Instruments` gains `lexicon: Lexicon | None = None`; `run`'s
   clauses read passes it to `clauses.read_clauses` (None is the seed, as before); `cli.real_instruments` builds the seed once and gives it
   to both `read_code` and `lexicon`. The acceptance harness hands the fixture lexicon in `lexicon` and patches nothing of `clauses`.
   Built; tested in `tests/test_cli.py`.
6. **A span nothing reads is attributed to the one callable its FUNCTION tokens name (the lead, 2026-12-06).** In `gse_code._select`, after
   the `frame_unbuilt` rule and before the first-refused rule, a span whose FUNCTION tokens name exactly one declared callable is that
   callable's, with its own reading; so `chosen_callable` and `read_span` (the reader) and `State.attributed` (the unit gate) share it. The
   sentence "inc returns n plus one." is `inc`'s, not `double`'s, and the `test_cli` test of a test enrolled after the incumbent needs no
   scripted abstention. Built; tested in `tests/test_gse_code.py`.
7. **Check 2's witness is path-dependent by design (the lead, 2026-12-06).** The acceptance asks for the collision question with a reading
   that predicts the outcome the examples state at its witness, wherever the witness is.
   Built in `tests/test_contract_acceptance.py`: on the dissent path, at `(0, 0, 100)`, the `yield_nearest` reading returns 0 and the
   examples state 0 wherever the stated formula is below zero.

### Phase 2R: the reader's second register

Between Phase 2C and L8. It widens the deterministic reader of Phase 2C (units 7 to 15a) by the forms the two measurements of 2026-12-07 show
missing, so that more spans and more of the 4B's clauses are read by the first two rungs and fewer reach the last. Its units are built on the
working core, in the order below, by the rules of the build above. Nothing in it changes the ladder, the confirmer, the example check or the
solver: it changes what the reader's lexicon, tokens, parse, operators and claims accept, and the seed.

Rohan, 2026-12-07, approving the lead's recommendation that the reader's second register be built before the corpus is run, its forms taken from
what both measurements show missing, judged on fresh held-out briefs, with method-effect sentences as a third register: "yes please". Earlier,
2026-12-06, on the reader and its lexicon: "Spec'd afresh. We changed a LOT since then, the *idea* is correct, but we shouldn't try to retrofit the
old code to the current system. A proper rebuild"; "You can bootstrap from the old one, use it as a "cheat sheet", but the point is to build it
right/afresh. So, both, essentially". On prompt and example tuning, 2026-12-05: each is "kept only if it improves results on fresh held-out
sentences it was not built from, against the prompt without it, and reverted otherwise; the held-out set is discarded after the decision". AGENTS.md:
"No mechanism that exists for one example"; "No recognizers for particular problems or problem shapes"; "No fixed grading set".

The old lexicon (`git show d0973f54:uroboros/semantics/lexicon.py`) is a cheat sheet for which forms exist, as unit 15a used it. No entry, rule or
test is copied from it.

#### What the measurements show, and what the built reader already reads

The lead's measurements (2026-12-07). The reader with the 123-entry seed reads 0 of the stress corpus's 404 prose spans (285 `unparsed`, 119
`unread_token`); the most frequent unread words are "the" (44), role names in prose, "no", "an", and whole method-behaviour sentences. An
unconditional outcome is refused ("The result is at least 0."), "never" with a comparison is refused on "never", and of the 4B's clauses for 10 fresh
sentences, all attested, 1 read back.

What the built reader does with those forms, checked on 2026-12-07 with `gse_code.read` and the seed (`uroboros/gse_code*.py` at `17e11a68`):

- **Already read, and so not built here.** "If a is 1 and b is 2 then the result is 0.", "The result is 0 when a is 1 and b is 2.", "It returns 0 when
  a is 1 and b is 2.", "f returns 0 if a is 1 or b is 2.", "The function raises ValueError when a is 1 and b is 2.", "If age is not under 13, the
  result is 'adult'." Conjoined and disjoined conditions with `then`, a trailing `when` or `if`, and a negated comparison in a condition are
  read. A 4B clause of the shape "If X is zero and Y is zero then <the callable's name> is zero." is refused on its last statement (`unparsed`), not on its conjunction. Item 5
  of the brief therefore needs no grammar of its own: unit 8 pins it with rows, and what the worked forms need is in units 4 and 5.
- **The one missing rule.** An outcome is only `<outcome entry> <literal or input>`, so the result role is only ever compared by equality
  with one literal or one input (`gse_code_parse.Reader._return`). "is at least 0", "is zero", "must be 100", "must not exceed bill", "<the callable's name> is zero"
  and "never below zero" are all one thing: an outcome that is a predicate (comparator, sign word, equality, range) whose subject is the result role,
  said with a subject (the result, the output, the callable's own name) and a verb (is, must be, must not exceed, returns). Unit 5 states it once,
  over the conditions' own predicate grammar, so that every comparator, sign word, postfix bound and range of the lexicon is available to outcomes.
  Units 1, 2, 3, 4 and 6 are what it needs: the commitment rule, the registers and roles, number words, references and determiners, arithmetic.
- **Role names in prose** ("qty", "on_hand", "fetch") are mostly not a missing form. On `stock_room` level 2, "qty is always at least 1." is
  refused `unread_token` on `qty`, because `qty` is a parameter of two methods, the span names no callable, nothing reads it, and `read_span`
  reports the refusal of the first declared callable (`StockRoom`, whose frame has no `qty`). A role is read by its declared name already, as
  an `INPUT` token, when the callable that declares it reads the span. The sentence's real gap is `always` and that it states no outcome:
  it is read as a precondition (design item 14). Lexicon entries for corpus role names would be words of one problem, which AGENTS.md forbids, so none are built.
- **Most of the corpus is the third register.** Of the ten spans of `stock_room` level 2, none is expected to be read by anything this phase builds
  ("receive adds qty units ...", "A StockRoom starts with no stock."): they state effects on stored state. The corpus's count of spans read is a report of this phase, never
  its target (Acceptance of Phase 2C: "It's not an engineering "build target", it's a sanity check"), and it is expected to move little.

#### The design of Phase 2R

Each item is the lead's decision from Rohan's words above, unless marked "the spec's", which is a decision needed to make a unit buildable and
which the lead may overrule.

1. **Unconditional outcomes are committed.** A statement with an outcome and no condition is a rule claim whose condition is `Lit(True)`, as the
   negated raise already is (unit 12, rule 3, replaced). Its sign is `required`, or `forbidden` for a negated raise. The confirmer is the check on what is read
   (Phase 2C, decision 5), as for every other reading, and the example check is the check against the examples (decision 10). That a raise with no
   condition ("The function raises ValueError.") is now a required raise under `Lit(True)` follows from this and is not an exception to it (Q3, decided yes by the lead, 2026-12-07).
2. **What still refuses**, so that description is not read as requirement: (a) a sentence with no outcome (no result reference, callable name,
   outcome entry or subject entry followed by a verb the reader takes): `unparsed`, or `unread_token` over the first word the lexicon does not
   hold; (b) any word the lexicon does not hold, anywhere in the sentence (the coverage gate, unchanged): `unread_token`; (c) a type restatement,
   of a parameter or of the result ("N is an integer.", "The result is an integer."): `non_bearing`, or `type_mismatch` when it disagrees with the
   declared sort; (d) a heading: `non_bearing`; (e) a condition the reader cannot state over the callable's roles ("when dividing by zero", "if the
   item is missing"): the refusal of that condition; (f) an `otherwise` with no rule before it in its sentence: `complement_scope`; (g) a sentence over parameters with no modal word ("Hours is at least 0."): a description; (h) a sentence about
   stored state or history (the third register): `unread_token` or `unparsed`. Nothing in this phase makes a descriptive word read.
3. **A negation in an outcome keeps the brief's sign** (the lead, 2026-12-07, replacing the spec's first draft). "The result is never below zero.", "The result must not be negative."
   and "The result must not be 0." read as the forbidden obligations `forbidden lt(result, 0)` and `forbidden eq(result, 0)`: the stated comparison, sign `forbidden`, the form
   INTENT_LANGUAGE defines (`scope ∧ applicability → ¬body`), so that the two-sign distinction (negative specification) is kept in what is read. The complement comparison stays only for
   a negated CONDITION ("not under 13" is `ge`, Phase 2C unit 11, decision 5), which is not an obligation's sign. A negated outcome Op keeps `sign -1` through the parse; `gse_code_claims`
   gives the claim the sign `forbidden` and evaluates the Op as stated (sign +1), as it already does for a negated RAISE. This also makes a `RETURN` of sign -1 meaningful: a forbidden
   equality. The evaluation-equivalence of the two forms is kept as a test, not as the reading: probed 2026-12-07, `obligations.claim` gives `not A or ge(result, 0)` and `not A or not lt(result, 0)`, which
   evaluate identically on {-2, -1, 0, 1, 2, `Raised(ValueError)`, `UNLISTED`} and give the same `sign_at` (unit 5's equivalence row).
4. **The result role has references.** "the result", "result", "the output", "output", "the return value", "return value", "the returned value",
   "returned value" and the frame's own callable's name each name the frame's result role (`frame.result_role`, `"result"`, or `"result_"` when a
   parameter is called `result`: `brief._result_role`). A declared parameter wins: the tokenizer makes a parameter an `INPUT` before any word,
   so a parameter called `result`, `output` or `value` is that parameter and not the result. A result reference is the subject of an outcome only;
   anywhere else (a condition, an operand) it is refused `result_misplaced`.
5. **Determiners and the word "input" are read by role, before a reference.** "the" and "an" (and "a", already in) are accounted for only when a
   reference the reader takes follows: a parameter, the result, the callable's own name, or an arithmetic operand. Before anything else they stay
   unread, and the sentence is refused on the word that follows. "the input score" is the parameter `score`: `input` is a marker before a parameter.
6. **Modal and negative forms.** "must", "should", "shall" and "will" are modals, all read as "must" (the lead, 2026-12-07, Q2: in a brief they state what the code does; the
   confirmer remains the check): each is accounted for and adds no operation, since a requirement is what the reader emits already. "always" is a modal entry too (item 14).
   "not" (existing) and "never" (new, outcome position only) negate the outcome's sign (item 3: `forbidden`, the comparison as stated); in a condition they complement (Phase 2C unit 11). At most one negation per outcome.
   "must not raise E" and "never raises E" stay the existing entries, a RAISE of sign -1 (forbidden); "must never raise E" is the modal "must" and "never"
   with the RAISE entry, the same Op.
7. **Arithmetic outcomes.** "X plus Y", "X minus Y", "X times Y", "X multiplied by Y", "X divided by Y" and "X divided by Y rounded down" over parameters
   and number literals, as `add`, `sub`, `mul`, `truediv` and `floordiv` of `terms.OPS`. One operation per operand: English marks no precedence, so a second
   arithmetic word is refused `arith_chain`, as `and_or_mixed` refuses a mixed condition. "rounded down" is read only after a division (`rounding_unread`
   otherwise): "X divided by Y rounded down" is `floordiv(X, Y)`, the term `restatement.py` already renders ("divided by and rounded down").
8. **"the integer part of X divided by Y" is `trunc(truediv(X, Y))`** (the lead, 2026-12-07, Q1: truncation toward zero, its mathematical meaning). `terms.OPS` holds `trunc` and
   `evaluate.py` gives it its value (an internal operator: the reader is the second producer, by this ruling). `restatement._CALLS` has no rendering for it, so unit 7a adds one
   ("the integer part of"). It differs from `floordiv` for a negative quotient, which is why the two forms are different entries. Read only before a division (`rounding_unread` otherwise).
9. **Number words are number tokens** (the spec's addition to unit 8, since the forms need them: "is zero", "divided by two"). The tokenizer reads
   `zero` through `ten`, case-insensitively, as a `NUMBER` token whose `value` is the integer and whose `text` is the word as written. No token kind,
   role or `Operator` field is added. A parameter of that name is still an `INPUT` first. The one consequence: the first-register sign word `zero`
   can no longer be looked up (the tokenizer takes it first), and "a zero balance" is refused; "age is zero" is the same term through the copula's
   equality (unit 9, Q1 of Phase 2C). The seed's `zero` entry is removed in unit 9 (Q5, decided yes by the lead, 2026-12-07).
10. **The second register is its own entries, in its own module**, `gse_code_seed_second.py`, with the register name `second`. `lexicon.REGISTERS`
    becomes `("first", "second")` and `Frame.registers` defaults to `("first", "second")`, so that `gse_code_lexicon.seed()` looks them up. A rule of
    the grammar fires from the role of an entry it finds, so a lexicon without the second register's entries refuses as before, except for what units 1 and 3
    change in every lexicon (the commitment rule; number words); the fixture lexicon is unchanged (`fixture_lexicon()` keeps its root), and the new
    `fixture_lexicon_second()` is the fixture of this phase, so no test of Phase 2C that reads through the fixture changes except by units 1 and 3. Q11 of Phase 2C is answered for this register by Rohan's 2026-12-07 "yes please".
11. **No domain word.** The new forms are role-neutral: result, output, input, number, code, must, never, be, exceed, plus, minus, times, multiplied by,
    divided by, rounded down, and the determiners. The entries are built by unit 9 on the lead's reading of the measurements, and each is then kept or reverted by the held-out evaluation (below); a further form is added by the lead's reading and kept the same way.
12. **No new code.** A reader refusal's reason is the `why` of `gse_code_claims.WHYS` (Phase 2C, The code for each reply of the deterministic reader), not a
    code: its one remedy is the clauses rung. Phase 2R adds three names to `WHYS`, each in the unit whose test exercises it (a unit adds no name no
    test of its own exercises): `result_misplaced` (unit 4), `arith_chain` and `rounding_unread` (unit 6). The code table's rows and the count in
    `tests/test_codes.py` (129) do not change. `tests/test_gse_code_claims.py::test_every_refusal_name_a_built_layer_uses_is_in_whys` collects the names
    from the modules' source (its module list gains `gse_code_refer`, `gse_code_outcome` and `gse_code_arith` in the units that add them, a Sonnet-unit duty), so a name used and
    not listed fails; `test_the_whys_are_the_names_of_the_spec_in_its_order` takes the new names in the order of their units.
13. **The third register is not in this phase** (Phase 2M, below; the name is the lead's, Q6, decided).
14. **An input-only sentence with "always" or a must-form commits as a required precondition** (the lead, 2026-12-07, Q4: "qty is always at least 1." is read; Phase 2S's approved
    handling, `obligations.is_precondition`). A statement over a parameter alone, with a modal ("must", "should", "shall", "will", "always") and a predicate, is a rule claim
    under `Lit(True)`, required (forbidden when negated), whose body is the predicate over the parameter (`ge(qty, 1)`), a negation giving the sign `forbidden` over the comparison as stated (item 3). Without a modal word ("qty is at least 1.")
    it is a description and stays refused (`unparsed`). Unit 5a.

#### Open questions, for Rohan

Q1 to Q6 of the first draft are closed by the lead's decisions of 2026-12-07, each recorded in the item it acts on and in the Phase 2R unit it changes:

- **Q1 (decided).** "the integer part of" is truncation toward zero: `trunc(truediv(X, Y))` (item 8; units 2, 6, 7, 7a, 9).
- **Q2 (decided).** "should", "shall" and "will" read as "must" (item 6; unit 9).
- **Q3 (decided).** The unconditional raise is committed as a required raise under `Lit(True)` (item 1; unit 1).
- **Q4 (decided).** An input-only sentence with "always" or a must-form is a required precondition (item 14; unit 5a).
- **Q5 (decided).** The sign word `zero` is retired for the number word (item 9; unit 9).
- **Q6 (decided).** The third register is Phase 2M.

No question is open.

#### Held-out evaluation, a procedure of the phase

Not a gate of the build and not a unit: the lead runs it, as Phase 2C ran the prompt evaluation (Acceptance of Phase 2C, check 6). It decides whether a
form is kept. The lead's script for it is not kept: the set is discarded after the decision.

1. **The categories** (names only; the worker sees no entry of the lexicon, no sentence of the corpus, this phase's spec or BUILD_SPEC at all):
   (a) an outcome with no condition: a value, a comparison with a bound, a sign, a range; (b) an outcome said with a modal ("must"), a negation ("not", "never")
   or "is"/"be"; (c) the result named in different ways: the result, the output, the return value, the callable's own name; (d) parameters named with a
   determiner or with the word "input"; (e) an outcome given as arithmetic of parameters and numbers: sum, difference, product, quotient, quotient rounded
   down; (f) conditions joined by "and" or by "or", with "if ... then", a fronted "if", and a trailing "when"; (g) a raise under a condition, and a prohibition
   of a raise; (h) number words; (i) controls, sentences that state no outcome (a description, a quantifier, an effect on stored state), written to be refused.
2. **The set.** A separate worker, which has not read the reader's code, the lexicon, the corpus or this section, writes N briefs (N fixed by the lead before the
   run), each a declaration (a function signature) and sentences over its parameters, on varied callables, and for every sentence the obligations it
   intends, in the intent language, in one canonical notation the lead gives it (the notation is the language's, not the lexicon): sign `required`, or `forbidden` (a negated raise, comparison or value); the applicability `Lit(True)` for an outcome with no condition; a negation in an outcome or a precondition as the sign `forbidden` over the comparison as stated, a negation in a condition as the complement comparison (design item 3); an
   outcome comparison as `op(Role(result), bound)`; a raise as `eq(Role(result), raises(E))`; integer literals as integers; a division as `truediv`, a division
   rounded down as `floordiv`. A control has no intended obligation (the controls, and their measure (iii) below, are the spec's addition to the lead's brief, for the commitment rule; the lead may strike them). The lead reads every pair and strikes a sentence whose intended obligation does not say
   what the sentence says, before any reading is run.
3. **Measures**, for each unit's change: (i) the fraction of non-control sentences the reader reads (`read`); (ii) of those, the fraction whose obligations equal
   the intended ones exactly (the same set of `(sign, applicability, body)`, terms equal by `Lit` equality, i.e. `values.same`), and the list in full of
   those that do not; (iii) the number of controls read (it should be 0, and each is listed); (iv) the same (i) and (ii) on the 4B's clauses for those
   sentences (`clauses.read_clauses` on the live 4B at temperature 0, the lead's), the read-back rate being the fraction of sentences whose clauses all
   read, and the exactness of those. A mismatch that is logically equivalent to the intended obligation is still a mismatch and is listed as such.
4. **Keeping.** A unit's change, and an entry or rule group, is kept only if (i) rises and neither (ii) nor (iii) is worse than the tree without it. The
   comparison is per unit, against the tree before its commit (an entry group by removing its entries from the lexicon given to `read`, which needs no
   code; a grammar rule or unit 1 or 3 by the tree before its commit in a throwaway checkout, the lead's experiment copy, discarded after the decision).
   One fresh set serves one decision round, and is not reused to tune a form after a reversal: a later change gets a new set. The set is never committed.
5. **The corpus** is re-measured as a report: the number of the 404 spans read and the refusal reasons by count, before and after. It is not a target.
6. The results are recorded in this section, as the Phase 2S and 2C results were: counts and decisions, never the sentences.

#### Modules of Phase 2R

| Module | Concern | Tier | Built |
|---|---|---|---|
| `gse_code_sentence.py`, `gse_code_claims.py` | 1: an outcome with no condition is committed under `Lit(True)` | Sonnet | built |
| `gse_code_lexicon.py` | 2: the register `second`, new roles and labels | Haiku | built |
| `gse_code_tokens.py` | 3: number words; `Frame.registers` defaults to both registers | Haiku | built |
| `gse_code_refer.py` | 4: determiners, the word "input", result references, the callable's own name | Sonnet | built |
| `gse_code_outcome.py`, `gse_code_parse.py` | 5: an outcome as a predicate over the result; modal and negative forms | Sonnet | built |
| `gse_code_arith.py` | 6: one arithmetic operation as an operand; "rounded down" | Sonnet | built |
| `gse_code_operators.py` | 7: the operations of the new labels | Haiku | built |
| `restatement.py` | 7a: `trunc` rendered in plain English | Haiku | built |
| `gse_code_sentence.py`, `gse_code_claims.py` | 5a: a modal input-only sentence is a required precondition | Sonnet | built |
| `tests/test_gse_code_conjunction.py` | 8: conjoined conditions, `then`, a trailing `when`, pinned | Haiku | built |
| `gse_code_seed_second.py`, `gse_code_seed.py` | 9: the second register's entries, each with its test | Haiku | built |
| the documents | 10: these rows and the rule that changed | Haiku | built |
| `tests/test_reader_register_acceptance.py` | 11: the acceptance of the phase | Sonnet built |

#### Order of Phase 2R

Unit 1 and unit 2 have no dependency. Unit 3 needs 2. Unit 4 needs 2 and 3. Unit 5 needs 4. Unit 5a needs 5. Unit 6 needs 5 (its rows read outcomes). Unit 7 needs 6. Unit 7a needs 7. Unit 8
needs 5. Unit 9 needs 1 to 8 (each entry's test reads a sentence through the reader). Unit 10 needs 9. Unit 11 needs 9. They are built one at a time, in the order
1, 2, 3, 4, 5, 5a, 6, 7, 7a, 8, 9, 10, 11. The held-out evaluation follows unit 9 and may reverse a unit (Held-out evaluation, 4).

The tests in every unit are written first and run failing. In every table below the frames are: `band`: `def band(n: int) -> int`; `grade`: `def grade(mark: int) -> str`;
`pay`: `def pay(hours: int, rate: int) -> int`; `fare`: `def fare(distance: int, stops: int) -> int`. `E` is `ValueError`, `result` the result role, and a term is
written as in Phase 2C's tables. A row's lexicon is `fixture_lexicon_second()` from unit 2 on, and `fixture_lexicon()` where it says so.

#### 2R unit 1: an outcome with no condition is committed

Purpose. Replace the first build's rule that an outcome with no condition is refused (Phase 2C unit 12, rule 3; unit 10's `consequent_unattached`), by design
item 1: such a statement is a rule claim under `Lit(True)`. What still refuses is design item 2.

Files. `uroboros/gse_code_sentence.py` (`_without_condition`: a statement with an outcome and no condition is `Clause("statement", (outcome,), span)` for any outcome, a
negated raise or not; the check that nothing but a stop or an `and`/`or` follows is kept), `uroboros/gse_code_claims.py` (rule 3 and `_of_clause`: the claim is `rule`,
condition `Lit(True)`, sign by `_sign_of`; the OTHERWISE claim stays `unresolved` `consequent_unattached`, since unit 13 finds it by that marker, and the name stays in `WHYS`),
the tests named below, and the lines of this document named below. Depends on. Phase 2C built. Tier Sonnet: it rewrites rows of several built units.

Rows replaced (by name; each is rewritten in the same commit, none deleted):
`tests/test_gse_code_sentence.py::test_a_raise_with_no_condition_is_consequent_unattached` and `::test_an_outcome_with_no_condition_is_consequent_unattached`;
`tests/test_gse_code_claims.py::test_a_raise_with_no_condition_is_unresolved_consequent_unattached`; `tests/test_gse_code.py::test_a_raise_with_no_condition_is_refused_consequent_unattached`;
in this document, unit 10's table rows `The function raises ValueError.` and `The result is 'child'.`, unit 12's rule 3 and its row `The function raises ValueError.`, unit 15's row
`The function raises ValueError.` (no condition). Unchanged and still asserted: the OTHERWISE claim's `consequent_unattached` (`test_an_otherwise_is_unresolved_consequent_unattached_with_its_outcome_set`,
`tests/test_gse_code_emit.py` line 81), and the whole of `tests/test_contract_acceptance.py` and `tests/test_acceptance.py`.

Tests that must fail before the unit exists (fixture lexicon, `band`):

| Text | Expected |
|---|---|
| `The result is 5.` | one `rule` claim; condition `Lit(True)`, outcome `eq(result, 5)`, required; the emitted obligation `s1.1` has applicability `Lit(True)` |
| `The function raises ValueError.` | one `rule` claim, required, condition `Lit(True)`, outcome `eq(result, raises(ValueError))` (replaces `consequent_unattached`) |
| `The function never raises ValueError.` | unchanged: one `rule` claim, forbidden, condition `Lit(True)` |
| `If n is under 10, the result is 5; the result is 7.` | `read`, two obligations; the second's applicability is `Lit(True)` (their collision is Phase 2S's) |
| `If n is under 10, the result is 5; otherwise, the result is 7.` | unchanged: the second's applicability `not(lt(n, 10))` |
| `The result is 5; otherwise, the result is 7.` | `refused`, `complement_empty` (an unconditional rule covers every input) |
| `Otherwise, the result is 5.` | unchanged: `complement_scope` |
| `The result is.` | `refused`, `unparsed` |
| `Results are cached.` | `refused`, `unread_token`, the refusal's text `Results` (a description is not read) |
| `N is an integer.` | unchanged: `non_bearing`, `type_restatement` |
| `The result is 5 frobbed.` | `refused`, `unread_token` over `frobbed` (never partly read) |

Decision recorded here. This unit changes every reading of a span with an unconditional outcome, the reading of the first register included. That is the lead's
replacement of the rule and not a register's entry (design item 1).

#### 2R unit 2: the register `second`, new roles and labels

Purpose. The lexicon's format admits the second register and the roles and labels its entries and rules use. Mechanism only: the entries are unit 9's.

Files. `uroboros/gse_code_lexicon.py`, `tests/gse_code_fixtures.py` (adds `FIXTURE_ENTRIES_SECOND` and `fixture_lexicon_second()`; `fixture_lexicon()` and its root are unchanged),
`tests/test_gse_code_lexicon.py`. Depends on. Nothing. Tier Haiku.

Decision recorded here (the lead, 2026-12-07). The fixture's forms were first placeholders, the unit 2 worker's choice where this text left it open; the rows of units 4 to 6 need real words, so `FIXTURE_ENTRIES_SECOND` holds the real forms of unit 9's table (source `curated:fixture-second`; `the` and `an` stay the fixture's first-register determiners). There is one second-register fixture, not two.

Interface additions (frozen with the unit; unit 7's names otherwise unchanged).

```
REGISTERS = ("first", "second")
LABELS += ("ADD", "SUB", "MUL", "DIV", "ROUND_DOWN", "INT_PART")   # ADD, SUB, MUL, DIV: arity 2, infix. ROUND_DOWN: arity 1, postfix. INT_PART: arity 1, prefix.
ROLES  += ("modal", "result_ref", "input_marker", "outcome_negation", "verb_comparator", "noun", "arithmetic", "rounding")
```

Rules. A `verb_comparator` is an entry with label COMPARE and a sign set, as a `comparator` is; the grammar (unit 5) lets it follow a subject with no copula. A `result_ref`, a
`modal`, an `input_marker`, an `outcome_negation` and a `noun` carry no label (`Operator(None, 0, None, None, role)`); an `arithmetic` entry carries ADD, SUB, MUL or DIV
(`position` infix); a `rounding` entry ROUND_DOWN (`position` postfix) or INT_PART (`position` prefix). No `Operator` field is added. `Entry.register` may now be `second`. `OPERATIONS`'s keys stay a subset of
`LABELS` (unit 11's test, which this unit extends to the new labels once unit 7 adds their operations).

Tests that must fail before the unit exists:

| Check | Expected |
|---|---|
| `Entry(("exceed",), Operator("COMPARE", 2, {1}, "prefix", "verb_comparator"), ("curated:x",), register="second")` in a `Lexicon` | accepted |
| `lookup(("exceed",), 0, ("first",))` on that lexicon | `None`; with `("first","second")` the entry, length 1 |
| a register `third` | `ValueError` |
| each new role, and each new label | accepted; a label `ADDS` is a `ValueError` |
| `fixture_lexicon().root()` | equals the root before this unit (pinned in the test) |
| `fixture_lexicon_second()` | builds; its entries are the fixture's plus a second-register row for each role of the new roles and each new label; its root differs from `fixture_lexicon()`'s |
| a second-register entry with a changed `signs` | a different root |

#### 2R unit 3: number words, and the default registers

Purpose. Design items 9 and 10: a number word is a number token; `Frame.registers` defaults to both registers.

Files. `uroboros/gse_code_tokens.py`, `tests/test_gse_code_tokens.py`. Depends on. Unit 2. Tier Haiku.

Rules. The tokenizer reads `zero one two three four five six seven eight nine ten`, case-insensitively and as a whole word (a hyphenated word stays one `WORD`: "one-time"), as `Token(text,
"NUMBER", span, value)` with `value` the integer. A parameter of that name is an `INPUT` first (unit 8's order: INPUT, FUNCTION, then the rest). `Frame.registers` defaults to
`("first", "second")`; `frame_for` is unchanged otherwise.

Tests that must fail before the unit exists (frame `pay`, unless said):

| Text | Tokens |
|---|---|
| `If hours is zero` | WORD If, INPUT hours, WORD is, NUMBER zero (value 0) |
| `divided by Two` | WORD divided, WORD by, NUMBER Two (value 2) |
| `one-time` | WORD one-time |
| `tens`, `none`, `someone` | one `WORD` each |
| `no one` | WORD no, NUMBER one (value 1) |
| frame with a parameter `two`, text `two is one` | INPUT two, WORD is, NUMBER one |
| `Frame(...)` built with no `registers` | `registers == ("first", "second")` |
| every row | `tokens[i].text == text[span[0]:span[1]]` |

#### 2R unit 4: references and determiners

Purpose. Design items 4 and 5: the references the reader takes (a parameter with an optional determiner and "input", the result words, the callable's own name) and where a
determiner is accounted for.

Files. `uroboros/gse_code_refer.py`, `uroboros/gse_code_parse.py` (the condition's subject and every operand go through `gse_code_refer`; a result reference in a condition or as an
operand is `Unread(result_misplaced)`), `uroboros/gse_code_claims.py` (`result_misplaced` in `WHYS`), `tests/test_gse_code_refer.py`, `tests/test_gse_code_parse.py`, `tests/test_gse_code_claims.py`.
Depends on. Units 2 and 3. Tier Sonnet.

Frozen interface (pure).

```
Reference(atom: Atom, next: int, kind: str)                  # frozen; kind: "input", "result" or "callable"
determiner_before(reader, i: int, end: int) -> int           # i past a determiner entry at i when a reference follows it, else i
input_reference(reader, i: int, end: int) -> Reference | None    # [determiner] [input_marker] INPUT-token
result_reference(reader, i: int, end: int) -> Reference | None   # [determiner] result_ref entry; or the FUNCTION token naming the frame's own callable
```

Rules. `reader` is `gse_code_parse.Reader`. The atom of a result reference is `Atom(Token(text, "INPUT", span, frame.result_role), entry)`, so that `gse_code_operators` makes `Role(result_role, sort)`
of it as it does of a parameter; a frame with no result role has none (`result_reference` is `None`, and an outcome is refused `no_outcome` as before). A determiner is taken only when
`input_reference` or `result_reference` (or an arithmetic operand, unit 6) follows; the "a" before a sign word (unit 9) is unchanged. A FUNCTION token naming another declared callable is
not a reference of this frame (`subject_unread`, unit 15). Order of reading: an `INPUT` token, then the own callable's `FUNCTION` token, then the result words.

Tests that must fail before the unit exists (frame `pay`, unless said; the unit-level rows call the functions on tokens, the others `parse_condition` and `gse_code.read`):

| Input | Expected |
|---|---|
| `input_reference` on `the hours` | `Reference(atom hours, next 2, "input")` |
| `input_reference` on `the input hours`, `an input hours`, `input hours` | the same atom; the whole phrase accounted for |
| `input_reference` on `hours` | `Reference(atom hours, next 1, "input")` |
| `result_reference` on `the result`, `result`, `the output`, `output`, `the return value`, `the returned value` | `Reference(result atom, ..., "result")`, `Role("result","int")` once evaluated |
| `result_reference` on `pay` (the frame's own callable) | `Reference(result atom, 1, "callable")` |
| `result_reference` on `band` where `band` is another declared callable | `None` |
| frame `def f(output: int) -> int`, `If the output is under 10, the result is 5.` | `read`; applicability `lt(output, 10)` (the parameter wins; `result_reference` on `the output` is `None`) |
| frame `def f(result: int) -> int` (result role `result_`), `If result is under 10, the output is 5.` | the parameter is the subject: applicability `lt(result, 10)`; the body is on `result_`: `eq(result_, 5)` |
| `If the hours is under 10, the result is 5.` | `read`; applicability `lt(hours, 10)` |
| `If hours is under the rate, the result is 5.` | `read`; applicability `lt(hours, rate)` (a determiner before an operand) |
| `If the weather is bad, the result is 5.` | `refused`, `unread_token` over `weather` (the determiner is not accounted for) |
| `If the output is under 10, the result is 5.` | `refused`, `result_misplaced` over `the output` |
| `If pay is under 10, the result is 5.` | `refused`, `result_misplaced` |
| `If hours is under the result, the result is 5.` | `refused`, `result_misplaced` |
| `If hours is under 10, the result is 5.` on a callable with no result role | `refused`, `no_outcome` |
| `determiner_before` on `the` followed by an unread word | `i` unchanged |
| `WHYS` | holds `result_misplaced`; `test_every_refusal_name_a_built_layer_uses_is_in_whys` runs over `gse_code_refer` too and passes |

Decisions recorded here (the lead, 2026-12-07; built). The row `def f(result: int) -> int`, `If result is under 10, the output is 5.` needs an outcome headed by a result reference ("the output is"), which is unit 5's grammar: it moves to unit 5, and unit 4 asserts its condition half only, through `parse_condition` (`lt(result, 10)`). `gse_code_refer` also holds `misplaced(reader, i, end)`, the one place `result_misplaced` is made, so that the refusal-name collector finds it in the module the spec names. A condition's end is found after a leading reference (so that `If pay is under 10` is `result_misplaced`, not an empty condition), and `Reader.unread_at` looks past a determiner no reference follows to the word refused.

#### 2R unit 5: an outcome as a predicate over the result; modal and negative forms

Purpose. Design items 1, 3, 4 and 6, the one missing rule of the measurements: an outcome is a predicate whose subject is the result role. The condition's own predicate grammar
(comparator, sign word, postfix bound, range, equality after a copula) is reused with the result atom as the subject, so no predicate is written twice.

Files. `uroboros/gse_code_outcome.py`, `uroboros/gse_code_parse.py` (`Reader.outcome` and `Reader.starts_outcome` delegate to it), `uroboros/gse_code_claims.py` (`_sign_of`: any outcome Op of sign -1 is `forbidden`), `uroboros/gse_code_sentence.py` (a type restatement of the result
or the callable's own name: `The result is an integer.`), `tests/test_gse_code_outcome.py`, `tests/test_gse_code_parse.py`, `tests/test_gse_code_sentence.py`. Depends on. Unit 4. Tier Sonnet.

Frozen interface (pure).

```
parse_outcome_predicate(reader, start: int) -> tuple[Op | Unread, int]   # the outcome read from start, and the index after it
starts_outcome(reader, i: int) -> bool                                    # whether an outcome begins at i (so that a condition ends before it)
```

Grammar (what the unit reads; all else is `unparsed`, or `unread_token` on a word the lexicon does not hold):

```
outcome   := head [modal] [negation] verb tail
head      := result reference | the callable's own name | subject entry ("it", "the function", "the method", "the code")
verb      := copula ("is", "are", "be")       after a result reference or the callable's own name
           | "return" / "returns" (RETURN)     after the callable's own name or a subject entry
           | "raise" / "raises" (RAISE)        after the callable's own name or a subject entry
           | verb_comparator ("exceed", "exceeds")   no copula; after a result reference or the callable's own name
negation  := "not" | "never" (outcome_negation), before or after the verb, at most one in all
tail      := after a copula or RETURN: a value (equality) | comparator operand | operand postfix_bound | [determiner] sign word [noun] | range
                                                     [a type word: a type restatement, below]
           | after RAISE: one EXCEPTION token       | after a verb_comparator: an operand
```

The outcome entries of the first register ("the result is", "returns", "it returns", "the function returns", "raises", "it raises", "the function raises", "does not raise", "never raises",
"must not raise", ...) are heads that carry their own verb: the grammar applies after them (`the result is never below zero`, `returns at least 0`). The unit reads, in all of them, the tail as
the condition grammar reads a predicate: `Op("COMPARE" | "SIGN" | "BETWEEN", (result atom, ...), sign, span, signs)` with the sign of the negation, -1, kept on the Op (item 3); a bare value after a copula or RETURN stays `Op("RETURN", (value,), sign, ...)`, with sign -1 when negated. `gse_code_claims` gives a rule claim over an outcome Op of sign -1 the sign
`forbidden` and evaluates the Op with sign +1 (the stated comparison); only a condition's sign -1 is complemented. A negated RAISE is
`Op("RAISE", (E,), -1, span, {-1})`, whichever way it is said. `must` before a RAISE or a verb adds nothing. A type word after a copula (`The result is an integer.`) is a type restatement
of the result role: `Clause("type")`, agreeing with the result's declared sort or `type_mismatch`. A statement over an input only, with no outcome, is unit 5a's.
A result with no declared role is `no_outcome`.

Tests that must fail before the unit exists (`fixture_lexicon_second()`; the terms are those `gse_code.read` emits; each row's applicability is `Lit(True)` unless a condition is written):

| Text (frame) | Expected |
|---|---|
| `The result is at least 0.` (band) | required, `ge(result, 0)` |
| `The result is never below zero.` (band) | forbidden, `lt(result, 0)` (design item 3) |
| `The result must be at least 0.` (band) | `ge(result, 0)` |
| `The result must not be negative.` (band) | forbidden, `lt(result, 0)` |
| `The result must not exceed hours.` (pay) | forbidden, `gt(result, hours)` |
| `The output must never exceed 500.` (pay) | forbidden, `gt(result, 500)` |
| `Result is no more than 500.` (pay) | `le(result, 500)` (a result reference with no determiner) |
| `If hours exceeds rate, the result is 1.` (pay) | applicability `gt(hours, rate)` (a `verb_comparator` is read by the predicate grammar with no copula, in a condition as in an outcome) |
| `pay must not return a negative number.` (pay) | forbidden, `lt(result, 0)` |
| `The result is a negative number.` (band) | `lt(result, 0)` |
| `The result is not 0.` (band) | forbidden, `eq(result, 0)` |
| `The result must not be 0.` (band) | forbidden, `eq(result, 0)` |
| `The result is from 0 through 10.` (band) | `and(ge(result, 0), le(result, 10))` |
| `The result is not from 0 through 10.` (band) | forbidden, `and(ge(result, 0), le(result, 10))` |
| `If n is not under 10, the result must not be 3.` (band) | applicability `ge(n, 10)` (a condition complements), forbidden `eq(result, 3)` |
| the equivalence | a test: `sign_at` of `required ge(result, 0)` and of `forbidden lt(result, 0)` is the same on {-2, -1, 0, 1, 2, `Raised(ValueError)`, `UNLISTED`}, and `evaluate` of their claims is equal at each (probed 2026-12-07) |
| `If mark is at least 50, result must be 'pass'.` (grade) | applicability `ge(mark, 50)`, body `eq(result, 'pass')` |
| `If the input mark is under 50, the output must be 'fail'.` (grade) | applicability `lt(mark, 50)`, body `eq(result, 'fail')` |
| `fare is 0 when distance is 0.` (fare) | applicability `eq(distance, 0)`, body `eq(result, 0)` |
| `The code must raise ValueError when hours is negative.` (pay) | required, applicability `lt(hours, 0)`, body `eq(result, raises(ValueError))` |
| `The code must never raise ValueError.` (pay) | forbidden, `Lit(True)`, body `eq(result, raises(ValueError))` |
| `The function must not raise ValueError when hours is 5.` (pay) | forbidden, applicability `eq(hours, 5)` (the existing entry) |
| `The result is an integer.` (band) | `non_bearing`, `type_restatement` |
| `The result is a string.` (band) | `refused`, `type_mismatch` |
| `The result is never.` (band) | `refused`, `unparsed` |
| `The result never must be 5.` , `The result must never not be 5.` (two negations) | `refused`, `unparsed` |
| `It must be 5.` (band) | `refused`, `unparsed` (a subject entry takes only RETURN and RAISE) |
| `The result should be 5.` (band), `shall be`, `will be` | `eq(result, 5)`, as `must` (Q2) |
| `Hours is at least 0.` (pay) | `refused`, `antecedent_unattached` (no modal: a description; unit 5a; the lead, 2026-12-07: the more specific refusal names its remedy) |
| `The result cannot be negative.` (band) | `refused`, `unread_token` over `cannot` |
| `The code must raise ZeroDivisionError when dividing by zero.` (pay) | `refused`, `unread_token` over `dividing` (a condition no role states) |
| `The result is at least 0.` on a callable with no result role | `refused`, `no_outcome` |
| `The result is 'a'.` (band) | `refused`, `type_mismatch` (the sort of the value and the result's) |
| `The result is at least 0.` read with `fixture_lexicon()` | `refused` (the rule fires from the second register's entries) |

Decisions recorded here (unit 5 built; the lead's rulings of 2026-12-07 and the build's). (1) The row `Hours is at least 0.` is refused `antecedent_unattached`, the built reader's refusal of a fronted condition with no outcome and no linker (`tests/test_gse_code_sentence.py::test_a_fronted_condition_with_no_outcome_is_antecedent_unattached` asserts it), not `unparsed`; a refusal either way (the lead, 2026-12-07: keep it, since the more specific refusal names its remedy; the rows of units 5 and 5a are amended). (2) The row `If result is under 10, the output is 5.` of unit 4 is asserted here through `read`, with body `eq(result_, 5)`. (3) The rule fires from the second register's entries: `Reader.has_second` is true when the lexicon holds an entry of the register `second`; with none, an outcome entry is followed by a value alone, as in Phase 2C unit 9, so that `The result is at least 0.` is refused under `fixture_lexicon()`. (4) A result reference is found through `Reader.entry_of(i, role)`, the longest entry of a role at a position even where a longer entry of another role stands there ("the result is" is a first-register outcome entry; "the" and "result" are a determiner and a `result_ref`). (5) A statement that opens with a result reference and is no outcome is refused by the outcome's failure (the word after the reference: `unread_token` over `cannot`, `unparsed` over a modal out of its place), not as a condition `result_misplaced`. (6) The grammar's predicate reads `a negative number` (a determiner before a sign word, and a `noun` after it) and a `verb_comparator` with no copula in conditions as in outcomes; the fixture's second register holds `return` and `no more than` for the rows that need them.

#### 2R unit 5a: a modal input-only sentence is a required precondition

Purpose. Design item 14. A statement over a parameter with a modal word and a predicate, and no outcome, is committed as a required obligation over the inputs.

Files. `uroboros/gse_code_sentence.py` (`Clause("precondition", (op,), span)` for `<input> [copula] <modal> [negation] [copula] <predicate>` where the predicate is the condition grammar's, and the modal is one of the
entries of role `modal`), `uroboros/gse_code_claims.py` (a `precondition` clause is a `rule` claim, condition `Lit(True)`, outcome the comparison term as stated, required, or forbidden when negated: item 3), `tests/test_gse_code_sentence.py`,
`tests/test_gse_code_claims.py`. Depends on. Unit 5. Tier Sonnet.

Rules. At least one modal word is required, and at most one negation; a statement with none ("Hours is at least 0.") is a description: `unparsed`. A precondition is an obligation whose applicability is `Lit(True)` and
whose body names inputs only, which `obligations.is_precondition` classes as one; this unit adds no field and no sign. The subject is a parameter by `input_reference` (unit 4), not a result reference
(`result_misplaced`).

Tests that must fail before the unit exists (`fixture_lexicon_second()`; frame `pay`):

| Text | Expected |
|---|---|
| `Hours must be at least 0.` | required, applicability `Lit(True)`, body `ge(hours, 0)`; `obligations.is_precondition(ob, ("hours", "rate"))` is true |
| `Hours is always at least 1.` | `ge(hours, 1)` |
| `The input rate should not be negative.` | forbidden, `lt(rate, 0)` |
| `Hours must never be 0.` | forbidden, `eq(hours, 0)` |
| `Hours must be under rate.` | `lt(hours, rate)` (names two inputs: still a precondition) |
| `Hours is at least 0.` | `refused`, `antecedent_unattached` (the lead, 2026-12-07) |
| `Hours must not not be 0.` | `refused`, `unparsed` |
| `The result must be at least 0.` | the outcome of unit 5, not a precondition |
| `Hours must be at least 0 and rate must be at least 1.` | two preconditions |
| `Hours must be.` | `refused`, `unparsed` |

Decisions recorded here (unit 5a built). (1) The row `Hours must be at least 0 and rate must be at least 1.` is tested with a comma: the built coverage gate (Phase 2C unit 12) refuses a joining `and` between two statements as an unread token (`If n is under 10, the result is 5 and the result is 6.` is refused the same way), and unit 5a does not change it; the lead's ruling is awaited. (2) A statement that opens with a parameter, an optional copula and a modal is a precondition start for `Reader.clause_end` too, so a predicate ends before the next precondition. (3) The unit 4 row `If result is under 10, the output is 5.` is asserted in `tests/test_gse_code_sentence.py`.

Follow-up to unit 5a (the lead, 2026-12-07; built in the sentence layer). Two statements joined by `and` or a comma are two claims, each under the sentence's condition when it has one: `If n is under 10, the result is 5 and the result is 6.` reads two obligations under `lt(n, 10)`. A statement with its own condition keeps it; a semicolon does not carry the condition (Phase 2R unit 1's row stands); the connective between joined statements is accounted for by the coverage gate (`gse_code_claims._joins`). Unit 5a's row is restored to `and`, and the first Phase 2C wording that a joining `and` is an unread token no longer holds.

#### 2R unit 6: arithmetic operands

Purpose. Design items 7 and 8: an operand of an outcome or of a comparison is one arithmetic operation over parameters and number literals.

Files. `uroboros/gse_code_arith.py`, `uroboros/gse_code_parse.py` (`Reader._operand` delegates), `uroboros/gse_code_claims.py` (`arith_chain` and `rounding_unread` in `WHYS`),
`tests/test_gse_code_arith.py`, `tests/test_gse_code_parse.py`, `tests/test_gse_code_claims.py`. Depends on. Unit 5. Tier Sonnet.

Frozen interface (pure).

```
operand(reader, i: int, end: int, start: int) -> tuple[Atom | Op | Unread, int]    # an atom, or Op(ADD|SUB|MUL|DIV|ROUND_DOWN, operands, +1, span, None)
```

Rules. `operand := [integer-part] atom [arithmetic atom] [rounding]`, with `atom := [determiner] [input_marker] INPUT | NUMBER` (a string, a boolean and `None` are not arithmetic operands). The `arithmetic` role gives
ADD, SUB, MUL or DIV; a `rounding` entry after a DIV gives `Op("ROUND_DOWN", (the DIV Op,), ...)`, and "the integer part of" before a DIV expression gives `Op("INT_PART", (the DIV Op,), ...)` (item 8); either of the two on anything but a DIV is `rounding_unread`. A second arithmetic word, however said, is `arith_chain`; a `rounding` word after anything but a
DIV is `rounding_unread`; an operand of sort `str`, `bool` or `none` is `type_mismatch`; a literal zero divisor is `unparsed`. The sort of an arithmetic Op is `float` for DIV and ROUND_DOWN of floats,
`int` for two ints otherwise (so that `_agree` of unit 9 decides against the subject's sort as for a literal). An arithmetic expression is an operand only: as a subject (`hours plus rate is over 10`)
it is `unparsed`. A comparison whose bound is an Op is never decided empty (`gse_code_parse._decidable` reads number tokens only), not refused.

Tests that must fail before the unit exists (`fixture_lexicon_second()`; the terms need unit 7, so the rows through `gse_code.read` are asserted after it and the tree rows now):

| Text (frame) | Expected tree, then term |
|---|---|
| `The result is hours times rate.` (pay) | `RETURN`-equivalent over `Op(MUL, (hours, rate))`; `eq(result, mul(hours, rate))` |
| `The result is hours multiplied by rate.` | the same |
| `The result is hours plus 1.` / `hours plus one` | `add(hours, 1)` |
| `The result is hours minus rate.` | `sub(hours, rate)` |
| `The result is hours divided by 2.` | `truediv(hours, 2)` |
| `The result is hours divided by 2 rounded down.` | `floordiv(hours, 2)` |
| `The result is at least hours minus rate.` | `ge(result, sub(hours, rate))` |
| `If hours is over rate minus 1, the result is 0.` | applicability `gt(hours, sub(rate, 1))` |
| `If hours is over rate minus 1 and under 0, the result is 5.` | `read` (an Op bound makes the leaf undecidable for `empty_condition`; it is never decided empty) |
| `The result is hours plus rate plus 1.` | `refused`, `arith_chain` |
| `The result is hours plus rate times 2.` | `refused`, `arith_chain` |
| `The result is hours rounded down.` | `refused`, `rounding_unread` |
| `The result is hours times rate rounded down.` | `refused`, `rounding_unread` |
| `The result is hours divided by 0.` / `by zero` | `refused`, `unparsed` |
| `The result is 'a' plus 'b'.` (grade) | `refused`, `type_mismatch` |
| `If hours plus rate is over 10, the result is 5.` | `refused`, `unparsed` |
| `The result is the integer part of hours divided by 2.` | tree `INT_PART(DIV(hours, 2))`; term `trunc(truediv(hours, 2))` |
| `The result is the integer part of hours plus 2.` | `refused`, `rounding_unread` |
| `The result is the integer part of hours divided by 2 rounded down.` | `refused`, `arith_chain` (two roundings) |
| `WHYS` | holds `arith_chain` and `rounding_unread`; the collecting test runs over `gse_code_arith` too and passes |

Decisions recorded here (unit 6 built). The rows are asserted on the tree (and the refusals through `gse_code.read`); the rows that give a term wait for unit 7, as the unit says, so `evaluate` raises on an arithmetic Op until then (nothing in the shipped seed reads one). `Reader._sort` of an Op is `gse_code_arith.sort_of`; `Reader._decidable` reads a leaf with an Op bound as undecidable. `the integer part of` before an atom with no division, and a rounding word after an atom, are `rounding_unread`.

#### 2R unit 7: the operations of the new labels

Purpose. One pure function per new label, as unit 11, to terms of the intent language.

Files. `uroboros/gse_code_operators.py`, `tests/test_gse_code_operators.py`. Depends on. Unit 6. Tier Haiku.

Rules. `OPERATIONS` gains ADD, SUB, MUL, DIV and ROUND_DOWN: `add`, `sub`, `mul`, `truediv` of the two operand terms; ROUND_DOWN of a `truediv` term is the `floordiv` of the same arguments, INT_PART of a `truediv` term is `trunc` of it, and either of anything
else is `rounding_unread`. An operand of a COMPARE, RETURN, BETWEEN may be an Op (evaluated first); a decimal literal stays `Lit(float(source))`. An outcome Op of sign -1 is evaluated by the claims layer with sign +1 and the sign `forbidden` (design item 3); `evaluate` of a condition Op of sign -1 complements, as before.
`OPERATIONS`'s keys remain a subset of `LABELS`.

Tests that must fail before the unit exists (hand-built trees and, after unit 6, parsed ones): `Op(ADD, (hours, 1))` is `add(Role hours, Lit 1)`; `SUB`, `MUL`, `DIV` as `sub`, `mul`, `truediv`;
`ROUND_DOWN` over `DIV(hours, 2)` is `floordiv(hours, Lit 2)`; `INT_PART` over `DIV(hours, 2)` is `trunc(truediv(hours, 2))`, and evaluated at hours = -3 gives -1 where the `floordiv` gives -2; `INT_PART` over an `ADD` is `rounding_unread`; `ROUND_DOWN` over an `ADD` is `rounding_unread`; `COMPARE` with an arithmetic bound under sign -1 is the complement comparison of it
(`sub` inside); `RETURN` of sign -1 evaluates to the stated equality (the sign is the claims layer's: `forbidden`); every key of `OPERATIONS` is a label of `LABELS`; a label outside `OPERATIONS` is still a `ValueError`; the result atom of unit 4 evaluates to `Role("result", sort)`.

#### 2R unit 7a: `trunc` in the restatement

Purpose. The restatement renders every term the reader emits; `trunc` is the one it has no words for (`restatement._CALLS`).

Files. `uroboros/restatement.py` (`_CALLS["trunc"] = "the integer part of {0}"`), `tests/test_restatement.py`. Depends on. Unit 7. Tier Haiku.

Tests that must fail before the unit exists: `words(trunc(truediv(hours, 2)))` is `the integer part of (hours divided by 2)`; the restatement of a unit holding `eq(result, trunc(truediv(hours, 2)))` has that line and no `trunc(`; the existing `floordiv` line is unchanged ("divided by and rounded down").

Decision of the lead (Q1, 2026-12-07, recorded here): the division is parenthesized, "the integer part of (hours divided by 2)". Unparenthesized, the words also read as "(the integer part of hours) divided by 2"; the restatement is what the confirmer judges, so it must not be ambiguous. The expected string above is corrected to match. The rendering is `_CALLS["trunc"] = "the integer part of {0}"`, with the argument nested as every one-argument call's is.

#### 2R unit 8: conjoined conditions, `then`, a trailing `when`: pinned

Decision of the lead, 2026-12-07: a row of this unit is not a sentence of the held-out set of 2026-12-07 (that set is discarded after its decision, and a pinned test of one of its sentences would make
it a fixed set). The 4B clause of the measurement of that day whose shape is "If X is zero and Y is zero then <callable name> is zero." is therefore pinned by a fresh sentence of the same shape, with other roles and other numbers
(`fare`, `distance`, `stops`).

Purpose. Item 5 of the lead's brief. The built reader reads these (the probes above), so the unit adds rows and no grammar; a row that fails on the tree after unit 5 stops the unit and goes to the lead.

Files. `tests/test_gse_code_conjunction.py`. Depends on. Unit 5. Tier Haiku.

Tests (written first; those marked "today" read on the built reader before unit 1, the others after unit 5; `fixture_lexicon_second()`):

| Text (frame) | Expected |
|---|---|
| `If hours is under 10 and rate is over 5, the result is 0.` (pay), today | `and(lt(hours, 10), gt(rate, 5))`, `eq(result, 0)` |
| `If distance is 0 and stops is 0 then the result is 0.` (fare), today | `and(eq(distance, 0), eq(stops, 0))` |
| `If distance is one and stops is three then fare is five.` (fare) | applicability `and(eq(distance, 1), eq(stops, 3))`, body `eq(result, 5)` |
| `The result is 0 when distance is 1 and stops is 2.` (fare), today | the same shape, trailing `when` |
| `fare is 0 when distance is 1 or stops is 2.` (fare) | `or(eq(distance, 1), eq(stops, 2))` |
| `The code must raise ValueError when distance is negative or stops is negative.` (fare) | `or(lt(distance, 0), lt(stops, 0))`, body the raise |
| `If distance is 1, then the result is 0.` (fare), today | applicability `eq(distance, 1)` (the comma before `then`) |
| `If distance is under 3 and over 1 or equal to 5, the result is 0.` (fare), today | `refused`, `and_or_mixed` |
| `If distance is 1 and stops is 2, then the result is 0 and distance is 3.` (fare), today | `refused` (never partly read) |
| `If distance is 1 and f is 2` where `f` is no role | `refused`, `unread_token` |

#### 2R unit 9: the second register's entries

Rohan, 2026-12-06: "You can bootstrap from the old one, use it as a "cheat sheet", but the point is to build it right/afresh."

Purpose. The entries the second register ships with, in unit 7's format, each derived for the intent language and the layers of units 2 to 7, and none without its test that reads a sentence through
the reader (15a, rule 5). The old lexicon is a cheat sheet for which forms exist; none is copied. The forms are those the measurements show missing and that are role-neutral (design item 11).

Files. `uroboros/gse_code_seed_second.py` (`ENTRIES`), `uroboros/gse_code_seed.py` (`ENTRIES` is the first register's entries then the second's; the sign entry `zero` is removed, Q5), `tests/test_gse_code_seed_second.py`,
`tests/test_gse_code_seed.py` (the root re-pinned on purpose; `the` and `an` leave `NOT_ENTERED`; `zero` leaves the sign rows and joins the list of forms not read in this build). Depends on. Units 1 to 8. Tier Haiku. The lead reads the entries against the forms of the measurements (a worker does not judge its own unit).

Entries (all `register="second"`; sources `curated:<role>`):

| Forms | Role | Operator |
|---|---|---|
| the, an | determiner | None, 0, None, None |
| result, output, return value, returned value | result_ref | None, 0, None, prefix |
| input | input_marker | None, 0, None, prefix |
| must, should, shall, will, always | modal | None, 0, None, prefix |
| never | outcome_negation | None, 0, None, prefix |
| be | copula | None, 0, None, None |
| exceed, exceeds | verb_comparator | COMPARE, 2, {1}, prefix |
| number | noun | None, 0, None, None |
| the code | subject | None, 0, None, prefix |
| plus | arithmetic | ADD, 2, None, infix |
| minus | arithmetic | SUB, 2, None, infix |
| times, multiplied by | arithmetic | MUL, 2, None, infix |
| divided by | arithmetic | DIV, 2, None, infix |
| rounded down | rounding | ROUND_DOWN, 1, None, postfix |
| the integer part of | rounding | INT_PART, 1, None, prefix |

Not entered, each named in `tests/test_gse_code_seed_second.py` as "not read in this build" and read to a refusal: `cannot`, `can't`, `may`, `dividing`, `starts`, `removes`, `stores`, `does not change anything` (the third register), `no` and the other quantifiers, `exactly` as a verb. The `zero` sign entry and `a zero balance` are in the same list.

Rules. 1. `tests/test_gse_code_seed_second.py` holds `ENTRY_TESTS`, a table from each form to one sentence using it, its frame and the obligation terms it must give; a structural test asserts that every form of `ENTRIES`
is a key and every key a form, and that no not-entered form is an entry. 2. The sentence of an entry is not a row of units 4 to 8. 3. The root of `seed()` is pinned. 4. Tests that read through the real seed and hold a scripted
formula reading for a sentence the second register now reads (for example the arithmetic sentences of `tests/test_acceptance.py`, if they reach the seed) are listed by the worker in its report and are not altered without the lead's word;
tests that read through `fixture_lexicon()` or a scripted `read_code` are not affected.

Tests that must fail before the unit exists (illustrative rows of `ENTRY_TESTS`; the worker writes one for every entry; frames `band`, `pay`, `grade`):

| Form | Sentence | Expected |
|---|---|---|
| `the` | `If the hours is under 10, the result is 5.` (pay) | applicability `lt(hours, 10)` |
| `an` | `If an input hours is over 5, the result is 0.` (pay) | `gt(hours, 5)` |
| `output` | `The output is at least 1.` (band) | `ge(result, 1)` |
| `return value` | `The return value must not exceed rate.` (pay) | forbidden, `gt(result, rate)` |
| `must` | `The result must be 7.` (band) | `eq(result, 7)` |
| `never` | `The result is never above 100.` (band) | forbidden, `gt(result, 100)` |
| `be` | `The result must be positive.` (band) | `gt(result, 0)` |
| `exceeds` | `If hours exceeds rate, the result is 1.` (pay) | `gt(hours, rate)` |
| `number` | `The result is a positive number.` (band) | `gt(result, 0)` |
| `the code` | `The code must raise ValueError when n is negative.` (band) | the raise under `lt(n, 0)` |
| `plus` | `The result is n plus 1.` (band) | `eq(result, add(n, 1))` |
| `divided by` + `rounded down` | `The result is n divided by 2 rounded down.` (band) | `floordiv(n, 2)` |
| `zero` (number word) | `If n is zero, the result is zero.` (band) | `eq(n, 0)`, `eq(result, 0)` |
| `a zero balance` (not entered) | `If a zero n is under 5, the result is 1.` | `refused` |
| `should` | `The result should be 5.` (band) | `eq(result, 5)` |
| `always` | `Hours is always at least 1.` (pay) | precondition `ge(hours, 1)` |
| `the integer part of` | `The result is the integer part of n divided by 2.` (band) | `eq(result, trunc(truediv(n, 2)))` |
| `cannot` (not entered) | `The result cannot be negative.` (band) | `refused`, `unread_token` over `cannot` |
| the root | | equals the pinned constant |

#### 2R unit 10: the documents

Purpose. The rows of this phase and the rule that changed, in the documents that state them.

Files. `docs/BUILD_SPEC.md` (the module rows of Phase 2R marked `built`; the pointers added to the Phase 2C text that units 1 and 9 replace are checked; the results of the held-out evaluation recorded here), `docs/INTENT_LANGUAGE.md`
(The reader, item 1: one sentence, "A statement that gives an outcome and no condition is committed under an applicability that is always true; the registers are `first` and `second`."). `docs/SEMANTIC_COMPUTER.md` is not changed: its table says the reader reads "the registers its lexicon reads".
`docs/rulings.md` and `docs/SESSION_USER_PROMPTS.md` are never touched by a worker. Depends on. Unit 9. Tier Haiku.

Tests. None of its own; `tests/test_codes.py` and the documents' consistency checks pass unchanged.

#### 2R unit 11: the acceptance of the phase

Purpose. Show, deterministically and through `cli.main` as `tests/test_contract_acceptance.py` does, that the new forms are read by the first rung and change nothing downstream.

Files. `tests/test_reader_register_acceptance.py`. Depends on. Units 9 and 10. Tier Sonnet. The readings of the 4B, the clauses, the per-span reviewer, the confirmer and the writer are scripted and fail the test if called when they should not be;
the lexicon is the real seed; everything else is real.

1. **A brief of the new forms is read by rung 1 alone.** On `def pay(hours: int, rate: int) -> int`, a brief of four sentences (an unconditional comparison with a modal, a negated comparison with a conjoined condition, an arithmetic outcome, a raise with a modal) and one example:
   the record shows `code_reader` `read` for each span; no `clauses`, no `reader.propose` and no `review.review` call; the unit's confirmer is called once on the restatement; the obligations are the intended terms; the restatement text renders each (including `floordiv` and the unconditional rule) and never `Raised(`.
2. **A refused form still goes down the ladder.** A sentence of an unread form ("The result cannot be negative.", "The code must raise ZeroDivisionError when dividing by zero.") is refused by rung 1 and goes to the clauses rung, unchanged.
3. **Changing the contract changes what is derived.** Two briefs differing in one comparator ("must not exceed hours" against "must not exceed rate"): the restatement text, the obligations and the planned tests differ in that clause only.
4. **An unconditional outcome collides with a conditional one at Phase 2S's partition**, and the collision question is asked (the commitment rule is not silent).
5. **Nothing downstream of the reader changes.** `tests/test_contract_acceptance.py`, `tests/test_acceptance.py` and `tests/test_two_sign_acceptance.py` pass; a test whose scripted rung-3 reading the seed's rung 1 now takes is listed and decided by the lead (unit 9, rule 4); the code table's count is 129.
6. **Procedure, not a gate (the lead).** The held-out evaluation above, and the corpus re-measure.

##### Results (2026-12-07, unit 11)

`tests/test_reader_register_acceptance.py`: 11 passed, no xfail. Through `cli.main` with the shipped seed (both registers; `cli.real_instruments()`, not the fixture lexicon) on
`def pay(hours: int, rate: int) -> int`; scripted and failing if called where the check says they must not be: the 4B's proposals, its clauses, the per-span reviewer, the abstention check and the writer;
the confirmer is the real one over a scripted chat. The consistency checks of `tests/test_contract_acceptance.py` are asserted on every run.

- Check 1: a brief of four sentences (an unconditional negated comparison with a modal, a negated comparison under a conjoined condition, an arithmetic outcome under a condition, a raise with a modal) and one example.
  Passes: `code_reader` `read` for each span; no `clauses`, `reader` or `reviewer` reply and no `propose`, `review`, `review_abstention` or `clauses` call; the confirmer called once; the obligations equal the intended terms (signs, applicabilities, bodies);
  the restatement renders the unconditional rule with no "where", `floordiv` as "divided by and rounded down", and no `Raised(` in it or in the output.
- Check 2: passes. "The result cannot be negative." is refused `unread_token` over `cannot`, and "The code must raise ZeroDivisionError when dividing by zero." over `dividing`; each goes to the clauses rung (unattested) and then the formula rung, unchanged.
- Check 3: passes. Two briefs differing in `hours` against `rate` in one comparator: the restatements differ in the one line of that clause, the obligations differ in that clause's body only, the planned tests differ.
- Check 4: passes. "The result is 5." with "If hours is under 10, the result is 6." both read; the run asks the collision question ("allows no outcome for these calls", naming both statements) and hands back, since no answer is given.
- Check 5: the code table's count is 129 (a test of its own here). The other three acceptance files are run by the same suite and pass; no test's scripted rung-3 reading was found taken by the seed's rung 1 in this unit's runs (rule 4 stays the lead's to decide on the whole suite).
- Corrected (after unit 11): no collision occurs, and S16 holds. An unconditional bound on the result ("must be at least 0", read `required`, `Lit(True)`, `ge(result, 0)`) beside "The code must raise ValueError when hours is negative." is no collision: the premise is `Undefined("raised")` at the raise and constrains nothing there. Three reproductions: the existing `tests/test_partition.py::test_a_claim_about_a_value_is_no_collision_with_a_raise_and_says_nothing_at_it`; the reader's own obligations over `(hours, rate)` through the partition, with and without applicability `Lit(True)`, in both orders, no collision in any region; and the full run through `cli.main` with BRIEF_1 using "must be at least 0", which exits 0, asks no question and delivers. The test's earlier choice of the forbidden form was not needed; `test_check_1b_a_bound_on_the_result_beside_a_raise_sentence_asks_no_collision_question` pins it.

Held-out evaluation (the lead, 2026-12-07; a procedure, not a gate): the first register read 10 of 65 held-out spans, 10 exact; with the second register 39 of 65 read, 39 of 39 exact (by evaluation over a grid of inputs and results). Controls: 0 of 12 wrongly read. The 4B's clauses on the 26 refused: 26 attested, 6 read back, 3 of those wrong (a conditional raise restated as a precondition). Every form kept. The set was discarded after the decision.

Corpus re-measure, a report and not a target (all 44 briefs of `experiments/stress-20261205/MANIFEST.json`, `gse_code.read_span` with the seed): 2 of 404 prose spans read (Phase 2C: 0 of 404; 285 `unparsed`, 119 `unread_token`).
Refusals of the other 402 by the first refusal's reason: `unread_token` 271, `unparsed` 106, `no_outcome` 14, `type_mismatch` 4, `subject_ambiguous` 4, `result_misplaced` 2, `range_unspecified` 1. As the design says, most of the corpus is the third register (Phase 2M) and the count was expected to move little.

#### Phase 2M: the reader's third register (named here, out of scope)

Rohan, 2026-12-07: "yes please", to method-effect sentences being a third register after the second. It is not specified here. It is the sentences that state what a method does to stored state ("drop removes a key", "a SessionCache starts empty",
"next_up does not change anything", "receive adds qty units of a sku"), which most of the corpus's spans are. What it needs, so that it is its own phase with its own questions (the lead's name, decided):

- The reader emitting **history or effect obligations**, not only `Obligation`s over one call's roles: a body is a term (INTENT_LANGUAGE.md, History obligations), and "drop removes a key" is a statement across calls. The existing forms are `HistoryObligation` (a lifted history with grounding, run as a test), terms over `AtEvent` (a role as it stood at an event), and the effects family of `op_effects.py`. Which one an effect sentence becomes is the first question, and Rohan's.
- A way to observe state with no recognizer for one problem: the sentence names an effect on a **stored attribute** ("on hand", "the queue"), which is not a parameter and so no role of the frame (`roles_for` holds parameters and the result). The reader would need the class's observing public calls named by the declarations or by the brief, and a rule for which call observes what, without a word of one problem's domain (AGENTS.md).
- The **verbs of effect** as their own register (adds, removes, stores, starts, empties, does not change) and the sentence forms of "starts empty" and "changes nothing", each with its own ruled meaning: "does not change anything" is a statement that the state before a call equals the state after it, which needs an event reference.
- The **ladder and the confirmer** need nothing new if those obligations are the language's: restatement and the example check already take histories. Whether `example_check` can decide an effect reading from the examples' calls is the same question as `not_decidable`.
- The same discipline: held-out sentences, per unit, with the corpus a report and not a target.

### L8 composition

After the single-module core works. The same obligations, scoped to the export and the unit.

- the corpus resolver: call-site evidence from other units of the same build;
- the static layout check on the assembled code's import graph (module count, ownership, import direction);
- the wiring of `op_composition.py`;
- the emitted-output channel in `observer.py`;
- a `project.py` assembly;
- censors (NEGATIVE_SPECIFICATION Def 9.1 to 9.5): population-derived negative constraints, `UNVERIFIED` until spine-sourced and
  admissible, read by the corpus resolver (deferred from Phase 2S, 2026-12-05).

## Order

L0 → L1 → L2 and L3 → L4 → L5 → L6 → L7 → Phase 2S → Phase 2C → Phase 2R → L8. L5 is construction and observation. L6 is form, after behaviour, and `bank_budget.py` needs the observer. L2 and L3 do not depend on each other. `op_point.py` is in L4 because it needs the planner's grounded histories; the rest of L3 does not.

Scope of the first build: functions, modules, and supplied classes (behaviour across calls). Multi-module work is
specified here and built after, as the composition family on the working core (rulings, scope of the first
build).

## Tiers

The haiku workflow (rulings, 2026-12-04).

- Haiku builds each unit whose row and interface the lead has fixed.
- The Sonnet coder builds the units that need judgment within a fixed design: `lifting.py`, `separators.py`,
  `form_plan.py`, `next_move.py`, `render_enforcement.py`, `render_request.py`, and, in Phase 2S, `partition.py` and the two-sign
  `detective_adapter.py` (units 2 and 7). In Phase 2C: the reader's `gse_code_parse.py`, `gse_code_sentence.py`, `gse_code_claims.py` and
  `gse_code_complement.py` (units 9, 10, 12 and 13), the conditional raise's solver and partition (units 0b and 0c), the wiring of
  `state.py`, `next_move.py`, `run.py` and `cli.py` (units 20 and 21) and the acceptance (unit 25). The other Phase 2C units are Haiku's. In Phase 2R: the sentence and
  claims change that commits an unconditional outcome (unit 1), `gse_code_refer.py` (unit 4), `gse_code_outcome.py` (unit 5), the precondition (unit 5a), `gse_code_arith.py` (unit 6) and the acceptance (unit 11) are Sonnet's; the lexicon format, the number words, the operations
  of the new labels and `trunc`'s rendering (units 7 and 7a), the pinned conjunction rows, the second register's entries and the documents (units 2, 3, 7, 7a, 8, 9 and 10) are Haiku's, and the lead reads the entries (unit 9). The held-out evaluation is the lead's.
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
 Confirmed: the field is built (unit 0f).
- **Histories checked:** σ, exact or its bound.
- **Questions to the person:** they stop at κ → 0.
- **Construction:** it continues while each attempt makes progress (`rung_up` or `gained`). It stops after as many
  consecutive non-progress attempts as σ remaining. σ remaining is the size of the minimum cover of the rivals not
  yet refuted on the incumbent. Settled-site tests that do not yet pass are among them. The definition is the
  lead's. Rohan approved "(σ remaining)" in the lead's message.
- **Reading:** re-proposals continue while each confirms more spans; the first reading of a span is not counted. After as many consecutive non-progress
  re-proposals as there are spans still unconfirmed, those spans go to `ask`. This is the lead's, in the same
  principle.
- **Form moves:** they proceed while each makes progress on the banks (a constructive verdict resolved). They stop
  after as many consecutive non-progress moves as there are constructive regions remaining. This rule is the
  lead's extension of Rohan's ruling.
- **The solver's and planner's bound:** an instrument ceiling, not a task budget. The bound is exhaustive
  enumeration over the declared finite domains of the query's component. If that exceeds the machine's declared
  resource ceiling, a property of the run's environment, which `budget.py` reads and `record.py` records in the run record, the result is `bounded`,
  a named residual. The design has no fixed count.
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

### Results (2026-12-05)

`tests/test_acceptance.py` drives `cli.main` end to end with the real planner, operators, separators, observer, compiler,
graft, admission, controller and record. Only the reader (the reading a test supplies), the reviewer (confirms), GSE (unread)
and the writer (a scripted sequence of replies) are replaced; Detective's standing runs only in the survivor check, scripted,
with the adapter's own classification real; the banks and the instruments behind them are silent except in the form-verdict
checks. Each check asserts on `<out>/record/run.jsonl` and the report.

- A stated site producing a test: `test_a_stated_site_produces_a_test_that_separates_the_rival_the_brief_refuted`. The request
  holds one test at `lo != hi`, observed `passed`; H0 equals L, H* and I_ext are empty, and no question is asked.
- An open site producing a question: `test_an_open_site_produces_a_question_and_no_request_is_sent_before_it_is_answered`. One
  `question` entry with kappa above 0, its rival ids and letters; no writer request and no `answer`; handed back with I_ext non-empty.
- A worked example settling only its own history: `test_a_worked_example_settles_only_its_own_history`. The request holds the one
  history as its only test; the only observation is that test, `passed`; every rival is settled by structure on it; no question; a
  writer reply right on that history and wrong for every other name and amount is delivered. Not shown: a rival left unrefuted by
  the example going to the person; on a confirmed, lifted history every generated rival is refuted on the history itself, and the
  meanings about other inputs are reported as unsupported operators (`effect_target`, `return_phase`). Asking the person about
  them is an open design (SEMANTIC_COMPUTER.md, Rival resolution, 2026-12-05), to be built with those operators.
- An unlifted history: `test_an_unlifted_history_is_refused_by_name_read_again_and_never_reaches_the_writer`. Two reader replies
  checked `unlifted` with "the parameter is unannotated, so the literal has no declared role"; moves read, read, ask; no request
  sent and no admission; handed back "not confirmed within the reading budget".
- `out_of_scope`: not shown. `test_a_rival_whose_target_scope_does_not_apply_is_out_of_scope_and_reported_apart` is
  `xfail(strict=True)`: `run._rival_states` asks each rival in the scope unit of its own target and `scope.applies(unit, unit)`
  is always true, so no rival reaches `out_of_scope` through `cli.main` and the report's section is always empty.
- A lost protected obligation rejecting a candidate whose raw count rose: `test_a_lost_protected_obligation_rejects_a_candidate_whose_raw_count_rose`.
  The first candidate passes s1.1 and s2.1; the second passes s2.1, s3.1 and s4.1 (three, up from two) and loses s1.1; the record
  holds a move `isolate` with warrant comparator `gained` and `lost`, only the first and the last candidates have an `admission`
  entry, and the delivered module is the third.
- A repeated request detected: `test_a_request_identical_to_an_earlier_one_with_the_state_unchanged_is_detected_and_not_sent`. A
  `request` entry with `repeated: true` carries the request digest and state digest of an earlier sent one; the writer was called
  once per sent request only; handed back "repeated request with nothing new to exclude".
- The consequence of each form verdict, four tests. Constructive: `test_a_constructive_verdict_is_carried_out_as_a_gated_move_within_the_form_budget`,
  a `form_move` with warrant form_controller `constructive`, the writer's request showing the move, the gating observation `passed`,
  admission, delivered. Destructive: `test_a_destructive_verdict_blocks_its_move_family_for_the_region`, the declarations
  carrying `# fence: rename` above the def (brief.py reads it into `Declarations.fences`; `run._adopt` passes each to
  `form_controller.verdicts` as a `Fence`): the same naming smell that was carried out as a `form_move` is not, the moves are
  read, construct, deliver, and the report names "form: rename at form.widen is destructive: declarations line 1: # fence: rename". Ambiguous: `test_an_ambiguous_verdict_does_not_block_delivery_and_is_a_named_residual`, no form move,
  delivered, the residual "form: extract_function at form.widen is ambiguous" in the report. Silent: `test_a_silent_verdict_does_nothing`,
  moves read, construct, deliver and no form residual.
- A teacher answer carrying its attribution into the run record: `test_a_teacher_answer_carries_the_operator_as_its_authority_into_the_record`
  and `test_a_teacher_answer_carries_the_person_as_its_authority_when_the_run_was_started_so`. Each `answer` entry holds
  `authority` (`operator` or `person` as the run was started), the letter and the rival ids the preceding `question` named. The
  final report's "settled by teacher" is empty once the answered rivals are regenerated; the attribution is in the record.
- A surviving mutant with a witness input resolved as a test, a question or out: `test_a_surviving_mutant_with_a_witness_is_resolved_as_a_test_a_question_or_out`.
  Three scripted survivors of `triple`, classified by the real adapter: n=20 `grounded_probe` (enrolled, the incumbent observed
  `passed` on it); n=5 `question` (asked as `mult.triple(n=5)` with A: 15 and B: 16, the answer recorded with authority `operator`
  and choice 15); n=-4 `outside_inputs` (the precondition n >= 0 is false there; no question, no test).

Derivation, readings supplied: for each family (binding, domain, outcome, identity, selection, effects) a pair of contracts with
one clause changed delivered, and the separating history and the writer request changed with the clause (binding: elapsed(0, 1)
== 1 − 0 vs 0 − 1; domain: checks at 12, 10, 9 vs 11, 9, 10; outcome: raises IndexError vs ValueError; identity:
tag_count(['s0','s0']) == len(set(…)) vs len(…); selection: best([0, 1]) == max vs min; effects: pop() == 1 vs 2 after pushing
1 then 2). Point outcome ran in all; composition is L8.

Prompt examples, held-out: kept only if they improved results on fresh sentences they were not built from: reader `when` 13/14
vs 7/14 (kept); reader Counter 22/26 with and without (reverted, 535a7768); writer fee 12/14 vs 7/14 (kept); reviewer area and
remaining 51/52 vs 50/52 (area alone) vs 48/52 (none) (kept). The held-out sets were discarded after the decision.
