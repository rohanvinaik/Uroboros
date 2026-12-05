# The build specification

How Uroboros is built from the other documents. A module is built when its row's Built column says `built`.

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
- `detective_adapter.py`: a witness argument is grounded when its exact sort is the parameter's declared sort, or when the parameter declares no sort; any other argument is refused.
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

Nine layers, L0 to L8. A module's tier is in the Tier column (see Tiers). Where the interface of a module is not given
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

### L8 composition

After the single-module core works. The same obligations, scoped to the export and the unit.

- the corpus resolver: call-site evidence from other units of the same build;
- the static layout check on the assembled code's import graph (module count, ownership, import direction);
- the wiring of `op_composition.py`;
- the emitted-output channel in `observer.py`;
- a `project.py` assembly.

## Order

L0 → L1 → L2 and L3 → L4 → L5 → L6 → L7 → L8. L5 is construction and observation. L6 is form, after behaviour, and `bank_budget.py` needs the observer. L2 and L3 do not depend on each other. `op_point.py` is in L4 because it needs the planner's grounded histories; the rest of L3 does not.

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
