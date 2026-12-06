# The build specification

How Uroboros is built from the other documents. A module is built when its row's Built column says `built`.

Rulings: the 2026-12-04 entries on the build workflow (the haiku workflow), on the existing code ("re-derive"
and "Correct"), on the scope of the first build, on taste, on the five gaps, on the second review's five
decisions, and on the examples; the 2026-12-05 entries on the stress levels and on negative specification (Phase 2S); prompts 164, 234,
235, 244, 246, 272 and 283.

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
| Reader | abstained | propose again for the span | `read` |
| Proposal checker | admitted | review the proposal against its span | `review.py` |
| Proposal checker | syntax | re-propose for the span | `read` |
| Proposal checker | undeclared_call | re-propose for the span | `read` |
| Proposal checker | unsupported_form | re-propose for the span | `read` |
| Proposal checker | unlifted | re-propose for the span | `read` |
| Proposal checker | type_mismatch | re-propose for the span | `read` |
| GSE reader | structured | show a disagreement between GSE's structure and the proposal to the reviewer | independent reviewer |
| GSE reader | unread | none: carries no evidence (the informational zero) | none |
| GSE reader | partial | none: carries no evidence (the informational zero) | none |
| Independent reviewer | confirmed | the obligation becomes known, with the brief span as authority; it may be a premise | solver |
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
| Controller | read | the 4B proposes or re-proposes for the span | `reader.py` |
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

Nine layers, L0 to L8, and Phase 2S between L7 and L8. A module's tier is in the Tier column (see Tiers). Where the interface of a module is not given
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

L0 → L1 → L2 and L3 → L4 → L5 → L6 → L7 → Phase 2S → L8. L5 is construction and observation. L6 is form, after behaviour, and `bank_budget.py` needs the observer. L2 and L3 do not depend on each other. `op_point.py` is in L4 because it needs the planner's grounded histories; the rest of L3 does not.

Scope of the first build: functions, modules, and supplied classes (behaviour across calls). Multi-module work is
specified here and built after, as the composition family on the working core (rulings, scope of the first
build).

## Tiers

The haiku workflow (rulings, 2026-12-04).

- Haiku builds each unit whose row and interface the lead has fixed.
- The Sonnet coder builds the units that need judgment within a fixed design: `lifting.py`, `separators.py`,
  `form_plan.py`, `next_move.py`, `render_enforcement.py`, `render_request.py`, and, in Phase 2S, `partition.py` and the two-sign
  `detective_adapter.py` (units 2 and 7).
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
