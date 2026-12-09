# The build specification

How Uroboros is built from the other documents. A module is built when its row's Built column says `built`.

Rulings: the 2026-12-04 entries on the build workflow (the haiku workflow), on the existing code ("re-derive"
and "Correct"), on the scope of the first build, on taste, on the five gaps, on the second review's five
decisions, and on the examples; the 2026-12-05 entries on the stress levels and on negative specification (Phase 2S); the 2026-12-05 entry on checking
what the small agent does and the 2026-12-06 entries on the contract writer (Phase 2C); the 2026-12-07 entry on the
reader's second register (Phase 2R); the 2026-12-07 and 2026-12-08 entries on state and effects and the reader's third register (Phase 2M); the 2026-12-07 and 2026-12-08 entries on the realization scaffold (Phase 2K); the 2026-12-09 entry on reading as closure (Phase 2L, which falls between 2M and 2K); prompts 164, 234, 235, 244, 246, 272, 283 and 284.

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
| Reader | proposed | the entry, checked, joins the neighborhood as a candidate, proposal kind | `checker.py` |
| Reader | abstained | no candidate is added | `reading_proposals.py` |
| Proposal checker | admitted | the proposal joins the neighborhood as a candidate | `reading_proposals.py` |
| Proposal checker | syntax | no candidate is added from this entry | `reading_proposals.py` |
| Proposal checker | undeclared_call | no candidate is added from this entry | `reading_proposals.py` |
| Proposal checker | unsupported_form | no candidate is added from this entry | `reading_proposals.py` |
| Proposal checker | unlifted | no candidate is added from this entry | `reading_proposals.py` |
| Proposal checker | type_mismatch | no candidate is added from this entry | `reading_proposals.py` |
| GSE reader | structured | a candidate of origin `gse` when GSE produces a signed obligation: proposal kind, never a premise; until a producer maps its propositions, none is added | `reading_proposals.py` |
| GSE reader | unread | none: carries no evidence (the informational zero) | none |
| GSE reader | partial | none: carries no evidence (the informational zero) | none |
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
| Controller | read | the sites of the spans that need it are closed; the 4B's clauses and formula proposal are asked only where L-S12 says; the units that are due are audited by the confirmer | `gse_code.py`, `clauses.py`, `reader.py`, `confirm.py` |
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
| Frame default | standing | the default holds for this method and role: it is a premise, interpolated, never known; the report names it with what checked it | `report.py` |
| Frame default | suspended | a known premise, an answer or an example contradicts it: it is suspended with its defeaters and reported; the roles it covered are open and a question is asked where a rival differs | `ask`, `report.py` |
| Frame default | delivered_on_defaults | the candidate passed every strict check and rests on the defaults the report names: exit 0, a recorded ending distinct from `delivered`; the report and the episode name each default (the lead's decision, 2026-12-08, after Communicating Determinism §4 and §5) | `cli.py`, `report.py`, `episode.py` |
| Closure | resolved | one survivor: the site is decided; its status is its weakest support, and a `known` or `interpolated` one is a premise | `state.py`, the solver |
| Closure | ask | several survivors that a probe separates: put the highest-κ question to the person, the survivors as peers; the answer is a strict premise | `questions.py`, `ask` |
| Closure | certified_none | no survivor: a named conflict with the causes that removed each candidate; where its causes are a reading and an example, the reading is admitted and Phase 2S's collision repair asks; else hand back naming it | `reading_conflict.py`, `ask`, `hand_back` |
| Closure | abstain | several survivors no probe separates (`no_separator`): the survivors are a named residual; the writer's DOF⁰ where every survivor agrees | `report.py`, `deliver`, `hand_back` |
| Closure | silent | nothing was read and nothing was ruled out: the 4B's clauses and formula proposal are asked for candidates; if none survives, the person is asked to restate | `reading_proposals.py`, `ask` |
| Closure | proposed_only | a lone survivor that only the 4B proposed ("stated by the 4B only"): it stays `proposed`, never a premise; the person is asked one yes-or-no question, and a yes is an answer premise that makes it known | `questions.py`, `ask` |
| Closure | bounded | the neighborhood was cut by the ceiling: not settled, never treated as resolved; carried as a named residual | `report.py`, `deliver`, `hand_back` |
| Example compiler | compiled | the example is a known obligation (a point obligation or a history); no model call | `state.py` |
| Example compiler | syntax | refuse to start, naming the line; the person revises the example | `cli.py` |
| Example compiler | undeclared_call | refuse to start, naming the line | `cli.py` |
| Example compiler | type_mismatch | refuse to start, naming the line | `cli.py` |
| Example compiler | contradiction | refuse to start, naming both examples' lines | `cli.py` |
| Example check | consistent | the candidate stands | `confirm.py` |
| Example check | contradicts_example | the candidate is removed, cause: the example's lines | `read` |
| Example check | bounded | the candidate is not removed and the site is `bounded` | `read` |
| Example check | unsupported_query | the candidate is not removed and the site is `bounded` | `read` |
| Example check | not_decidable | the candidate stands; a named residual | `confirm.py` |
| Example check | defeats_default | the candidate stands; the default is suspended and reported | `confirm.py`, `report.py` |
| Deterministic reader | read | the obligations are the site's complete reading, a strict premise; the unit's confirmer is a second reader and promotes nothing | `confirm.py` |
| Deterministic reader | non_bearing | the reader's affirmation that the span states nothing: a premise that affirms NONE | `reading_rulings.py` |
| Deterministic reader | refused | the span is not refused: its recognised tokens rule, its seeds are generated, and closure decides | `reading_closure.py` |
| Clauses | proposed | each clause goes through the deterministic reader and its obligations join the neighborhood as candidates, proposal kind | `gse_code.py`, `reading_proposals.py` |
| Clauses | abstained | no candidate is added | `reading_proposals.py` |
| Clauses | unattested | no candidate is added from this reply; ask again within the reading budget | `read` |
| Clauses | skipped | the span goes to the formula rung; the detail names why (no callable to read the clauses for) | `read` |
| Confirmer | confirmed | recorded; changes no status | `record.py` |
| Confirmer | abstained | recorded | `record.py` |
| Confirmer | unattested | not acted on | `record.py` |
| Confirmer | addition | a doubt at the spans the dissent names: the site's complete reading loses its standing and its ring is widened | `reading_doubts.py` |
| Confirmer | omission | a doubt at the spans the dissent names: the site's complete reading loses its standing and its ring is widened | `reading_doubts.py` |
| Confirmer | contradiction | a doubt at the spans the dissent names: the site's complete reading loses its standing and its ring is widened | `reading_doubts.py` |
| Confirmer | decided_but_open | a doubt at the spans the dissent names: the site's complete reading loses its standing and its ring is widened | `reading_doubts.py` |
| Confirmer | open_but_decided | a doubt at the spans the dissent names: the site's complete reading loses its standing and its ring is widened | `reading_doubts.py` |
| Confirmer | carried | none; the unit's other readings stand confirmed (a teacher's answer replaced one reading; the record names the source `answer`) | `state.py` |

The same code name can appear under two sources (`admitted`, `bounded`, `unreached`, `out_of_scope`). The key is
the pair.

## Lead's decisions

These are the lead's wiring and layering decisions. They are not Rohan's rulings. Each can be overruled by a ruling.

Codes and wiring:

- GSE `structured` is a candidate of origin `gse`, proposal kind, never a premise (none is added until a producer
  maps its propositions); the cross-check role for the reviewer is retired with the reviewer. `unread` and
  `partial` carry no evidence and change nothing.
- A proposal stays proposed, never a premise. The span's obligation is open intent, so `ask`.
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
- Obligation status: a reader proposal is `proposed` and stays so; the 4B and its checker never make it known. A
  reading is `known` only when closure resolves its site from sources independent of the 4B (a strict premise),
  with the brief span as authority. A teacher answer is `known`, with the person, or the operator in their
  place, as authority. `interpolated` by the person, or an operator answering in their place, with that authority
  recorded (the lead's decision, not a ruling of Rohan's).
- The move's data shape (see [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md)).

Reading and asking:

- The 4B chooses an entry's sign and scope as constrained fields. The checker validates them; nothing
  confirms them, they stay proposals.
- `review.py` keeps only the renderers `render_proposal` and `input_names`, and `history_lines`; the reviewer
  call (`review`, `review_abstention` and their messages) was deleted by unit 15 (commit 77e15041).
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

Nine layers, L0 to L8, Phase 2S between L7 and L8, Phase 2C after it, Phase 2R after that, Phase 2M after Phase 2R, and Phase 2K after Phase 2M. A module's tier is in the Tier column (see Tiers). Where the interface of a module is not given
here, it is fixed in its unit brief.

### L0 vocabulary

| Module | Concern | Tier | Built |
|---|---|---|---|
| `codes.py` | the one code table | Haiku | built |
| `model_client.py` | the one Ollama client, model qwen3.5:4b, used by `reader.py` and `writer.py` | Haiku | built |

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
| `review.py` | the renderers `render_proposal`, `input_names` and `history_lines`; the reviewer call is retired (unit 15) | Haiku | built |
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

*Superseded by Phase 2L (2026-12-09): the ladder below, the status table and "What replaces what" are replaced by closure over a neighborhood of candidate readings (units 7 to 14 of Phase 2L). Kept as the record of what Phase 2C built.*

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

**Status.** (Superseded by Phase 2L: a reading is `known` when closure resolves its site at the known level, from sources independent of the 4B, and the unit's confirmer promotes nothing; the table is the record of what Phase 2C built.) The statuses of INTENT_LANGUAGE's second rule, as they are with this phase:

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

*Superseded by Phase 2L unit 14 (the one loop); the rung, `pending_spans` and the reread flag go in the same commit.*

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

*Superseded by Phase 2L unit 14 (the one loop of closure); the ladder and the confirmer's promotion go in the same commit.*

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

### Phase 2M: state and effects, and the reader's third register

Between Phase 2R and Phase 2K. It gives the intent language what a class has and a function has not: a state that a call reads and changes. It adds an abstract value for a class, effect obligations over it, a declared frame default beside them, the solver, the partition and the planner over states, the history examples decided against the model, the operators of the effects family as rewrites of effect obligations, selection and mapping terms, and the reader's third register that reads all of it from the brief. Its units are built on the working core, in the order below, by the rules of the build above. It replaces the note that named this phase (2R, design item 13, "the third register", decided by the lead as Phase 2M) and answers Phase 2K's Q2 ([SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), The two-sign partition, Over state; [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md), State and effects; [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md), Realization over state, are the design).

Rohan, 2026-12-07, approving the third register after the second ("yes please", Phase 2R). On Phase 2K's three open questions, 2026-12-08. Selection and mapping terms: "Yes it should". What an effect premise is: "Talk to me about this. I think it's a core part of the issue we've been having with the build", and: "Do recall and read to understand how decisions were meant to be made for this, both by recalling the "semantic computer" that was built from Detective's CLI and how it relates to knowability and truth, as well as the recent work in SquishOS I've been doing to instantiate the "Cybernetic brain" as a controls system, as well as the TrialLedger project for ow way this constraint ropogation has been instantiated, which should enable this sort of reasoning to be built". On the lead's proposal (an effect is an ordinary obligation over the class's abstract value with before and after roles) and the frame question, (a) a declared interpolated default "a method changes only what its sentences say" or (b) unstated effects stay open as questions: "Let's go with A for now, see how it works, with b as the "reasoning floor" the "knowably correct" extent of the semantic computer that can serve as a warrant of correctness at the floor and "usefulness" from a, which is then checked against the formal spec so a proposed, interpolated reading can be allowed to stand so long as it passes the strict compiler style/specification contract". Earlier rulings it acts on: 2026-12-04, the split on effects ("effects described only by example stay open and go to the person as questions; nothing infers what a method does", which this phase supersedes for stated effects and keeps for unstated ones at the floor); 2026-12-05, "anything that the small agent does should be checked"; prompt 284, "ONE loop". Sources read for the design: Knowability II (`/Users/rohanvinaik/tools/Detective/docs/theory/knowability_ii/KNOWABILITY_II.md`, §8 row D: the state codomain, the paper's §9 with ω = π_R, "a return-only assertion is a non-injective oracle on R × S"), the Fleet Clearinghouse design (`build-fleet-clearinghouse/design.md`, M4: censors eliminate with evidence, unknown is not false, `placed`, `certified_none`, `abstain`), TrialLedger's Theory of the Case (scoped relations; finite coordinate closure with recorded causes; known, interpolated, proposed; defaults with declared applicability and defeaters, conflicting defaults suspended and reported, not selected by order), and SICP §2.1.3 ("we can think of data as defined by some collection of selectors and constructors, together with specified conditions that these procedures must fulfill in order to be a valid representation"), §3.1, §3.3.2 and §3.3.3.

The earlier contract's `after.<input>` relations, which the lead's proposal cites, were not read by this spec; nothing below is derived from them.

#### What exists, and what this phase adds

- A `HistoryObligation` is a test, not a premise (INTENT_LANGUAGE.md, History obligations): the solver never sees it, so no effect stated as a history is a premise and none decides a partition region.
- `terms.AtEvent` and the solver's `role@event` keys exist, as does the typed role "a stored value" among the language's primitives; no unit makes them a state.
- `op_effects.py` varies histories only; on an `Obligation` its five operators are inapplicable, `effect_target` and `return_phase` unsupported.
- `example_check` marks a reading of a method that reads a state role `not_decidable`, a named residual that blocks nothing.
- `separators` plans a method's obligations as an expression unit over the method's parameters and result; a method with no return has no outcome and no region.
- `obligations.AUTHORITIES` is `brief`, `person`, `operator`, and `interpolated` is accepted only with `person` or `operator`: the language cannot hold the frame default.

What this phase adds is the abstract value, the effect obligation, the frame default, the state outcome, and the consumers of each. Everything that was a test stays a test; what becomes a premise is stated below.

#### The design of Phase 2M

Everything in this list is the lead's decision from Rohan's words above, unless it is marked "the spec's", which is a decision needed to make a unit buildable (collected below, The spec's decisions, for the lead to confirm). Each can be overruled by a ruling.

1. **A class's abstract value is declared, typed, and small.** (SICP §2.1.3: data is its selectors, its constructors and the conditions they fulfil; §2.1's abstraction barrier: nothing above it reads a representation.) An `AbstractValue` of a class is a tuple of roles, each a name with an abstract sort over the language's existing sorts: `map` (key sort, value sort; a `dict`), `set` (element sort; a `set`), `sequence` (element sort; a `list`), `counter` (an `int`) and `scalar` (a declared sort). An abstract sort is not a new value sort: it names the terms a role admits (item 3) and the representation family that can realize it (Phase 2K: table, set, queue, counter). It is read from a sentence of the brief that names what an instance holds ("holds values under keys": a map), `proposed` until its unit's confirmation confirms the restatement it is in, then `known`, with provenance as an obligation has. A class with no abstract value has no state roles, and its methods are judged as before. **Naming (the lead's decision, 2026-12-08, from prompt 092 and FORM.md's naming bank: a persistent object gets a meaningful, distinct name; a user-visible role a normal, obvious one; Q1).** A role takes the noun the brief uses for what an instance holds ("holds values under keys": a map named `values`, keyed by `key`). A later sentence refers to it by that noun or by its parts ("a key" is that map's key, bound to the parameter of that sort; if two parameters have it, the sentence is refused `role_ambiguous`). A name given in the declarations (a class-header annotation) wins: it is the person's authority. A class with no named holding has no role, and a sentence that needs one is a question (the intent residual), never a guess. `role_ambiguous` stays only for two holdings that share a noun.
2. **State is read at the call's `before` and `after`.** A role `r` of the abstract value is `AtEvent(r, "before")` or `AtEvent(r, "after")` in an obligation of a method of the class: the existing term form, with the two event names reserved for the call under obligation (the example compiler's events are `e1`, `e2`, ...; a history event named `before` or `after` is refused). The solver's key is `r@before`; the method's role table gains `r` with its concrete sort, so the planner's domain for the key is the sort's (`_History._domains` already looks up `key.split("@")[0]`). `terms.free_roles` counts an `AtEvent` by its role name, so before and after are one name there: whatever must tell them apart (the frame default, the observer methods, the lifting of examples) uses `terms.at_events`. A constructor's obligation is scoped to the unit `(class path + ("__init__",))` of kind `method` and may read `after` only; scoping it to the class would apply it to every method, by `scope.applies`' prefix rule. A method's result may read `before`: "get returns the value stored under the key" is `result == getitem(before.values, key)`.
3. **The terms over a state are the minimum the four abstractions need.** Five operators join `terms.OPS`: `put(m, k, v)` (the map with `k` mapped to `v`), `delete(c, x)` (a map without key `x`, or a set without element `x`), `adjoin(s, x)` (the set with `x`), `append(q, x)` (the sequence with `x` last) and `tail(q)` (all but the first). Membership (`in`), size (`len`), `getitem`, `eq`, `add`, `sorted` and `distinct` exist. `delete` and `tail` are partial: `Undefined` where the key, element or sequence is absent or empty, and Undefined is unresolved, never false, so a sentence "drop removes a key" leaves the case of an absent key undecided and the partition shows it as an open or free region: the contract leaves it undecided, and the system says so. The proposal forms (`proposal_expr`) do not parse these operators: the 4B's formula proposal has no state role to write, and only the deterministic reader (item 12) and the operators of the effects family (item 11) emit them. Nothing in them is the shape of a problem.
4. **An effect is an ordinary obligation** (the lead's proposal; INTENT_LANGUAGE.md, State and effects). Sign, scope (the method), applicability, body, status and provenance as any obligation; the body is over the parameters, the result, and `before` and `after` roles. "put stores a value under a key": `after.values == put(before.values, key, value)`. "drop removes a key": `after.values == delete(before.values, key)`. "starts empty": on the constructor, `after.values == {}`. "next_up does not change anything": one obligation per role, `after.r == before.r`, known: a stated effect, to be told from the default of item 6. "peek returns the front without removing it": two obligations, `result == getitem(before.values, 0)` and `after.values == before.values`. A refusal that leaves state unchanged is two ordinary obligations. Every effect obligation is a solver premise; none is a test. The shapes the reader emits are whole-value relations (`after.r == T`); a form that constrains one key only (`after.values[key] == value`) is an obligation too, and constrains `values` (item 6), but the reader does not emit it (Q2).
5. **A state is an outcome, joint with the result.** Knowability II's codomain, enlarged for a state: an input of a method is the pair of the abstract state before the call and the call's arguments, and its outcome is the joint assignment of the result role (when declared) and one `after` coordinate per role of the abstract value, each over the planner's open domain of named values (the values the unit's terms compute at the probe, the probe's own `before` value, fresh values, and `UNLISTED`). A method with no result role (no return annotation) and no state role still has no region; a method with a state role has regions, whether or not it declares a result (a `-> None` method has a result role of sort `none`, a one-valued domain that pins nothing, as it does today). `UNLISTED` stands for every state nothing names. This is the same two-sign partition, with the unit's outcome made joint, as history units already are; nothing else about it changes.
6. **The frame default** (the lead's, from Rohan's A, adopted "for now, see how it works": provisional; TrialLedger's defaults with declared applicability and defeaters). For each method of a class with an abstract value and each role `r` of it, the language holds up to two kinds of default over what the known obligations of the method (or of the class, whose scope applies to its methods) leave unsaid; each is required, scoped to the method, **status `interpolated`, authority `frame_default`**, no span. (a) The **gap default**: body `after.r == before.r`, applicability `G`, the conjunction of `not(A)` over the applicability `A` of every known obligation that names `(r, "after")` (`at_events` of its body or its applicability); with none, `G` is `Lit(True)`; if some `A` is `Lit(True)` there is none (the role is wholly the sentence's). So a role constrained only under a condition has the default where the condition does not hold (Q3). (b) The **pointwise default**, for each known required obligation whose body is `eq(getitem(after.r, k), v)` (either order) under applicability `A`: applicability `A`, body `eq(delete(after.r, k), ifelse(in(k, before.r), delete(before.r, k), before.r))`, every key but `k` unchanged (Q2). It is a default the person adopted once, by the ruling quoted above, for all classes: "a method changes only what its sentences say". It is never promoted: no check, confirmation or delivery makes it known; a conclusion resting on it is interpolated (INTENT_LANGUAGE.md, rule 2). There is none for the constructor (nothing precedes it: an initial value no sentence states is open). The defaults are a pure function of the current known set, recomputed whenever it changes; the frame does not persist. The restatement for the confirmer does not render a default: it is no reading of the brief, and the confirmer would dissent "addition"; the report names it (unit 16).
7. **The floor.** Rohan's B is the floor of the same computation, not a second one. A conclusion's status is the weakest of its premises, and the solver's `Decision.status` and `deciding` already say which premises a conclusion rests on. A region, a test, an example finding and a delivery **rests on a frame default** when a frame default is among its deciding premises (or, for a probe reached through a state, among the premises of the steps that reached it). What is warranted at the floor is what rests on none: `rests_on == ()`. What rests on a default is *useful*, never *known*, and every report and episode names the two apart. A second, known-only partition is not built: it would be a second reading of the same facts (Communicating Determinism §9, item 8).
8. **A default stands while the candidate passes every strict check** (Rohan: "so long as it passes the strict compiler style/specification contract"). The default's tests are ordinary tests, enrolled by the plan's cover like any other fence (the frame default is a premise; a rival of an ordinary obligation, such as `change_sign`'s `permitted` variant, is one that a test of the unchanged role kills); the form banks, the compiler and Detective read the candidate as for any. Delivery stands on a candidate that passes all of them, and the report names each interpolated default it rests on, and what it was checked by (Communicating Determinism §9, item 4: a verb names the cause of what it could not establish; item 7: no default stands unnamed).
9. **A default is defeated, never selected by order.** Defeat is a third outcome, separate from the two contradictions that exist. A reading that contradicts an example is `contradicts_example` and goes down the ladder; confirmed premises that contradict each other are Phase 2S's collision. A frame default that contradicts is neither: the reading is not wrong, and the person never asserted the default. The rule (the lead's, TrialLedger's): wherever a decision is `inconsistent`, or refutes an example's outcome, and its minimal deciding set holds one or more frame defaults, **every** frame default in that set is suspended, together, none chosen by their order, and the decision is made again without them, until its deciding set holds none. A minimal deciding set holds a premise only if the conclusion needs it, so a default in it is necessary to the contradiction. A suspended default is reported with its defeaters (the deciding obligations, the example's lines, or the answer), the roles it no longer covers are open (the floor's B), and a question is asked where a rival differs. Suspension is of the default for its method and role as a whole (the spec's, M-S3, Q4); nothing persists it, since defaults are recomputed and the defeaters are in the known set. A default is checked as known readings are (`example_check` reads its readings as known): the defaults it uses are those of the readings given it.
10. **The model decides histories; the observer reaches the state only through public calls.** The abstract model is the unit's effect and result obligations taken as an executable relation: from the constructor's post-state, a call's outcome is what the premises allow, the next state the `after` coordinates of the pinned outcome (exactly one allowed). A history of a class is evaluated against it, so `example_check` decides a history example (retiring `not_decidable` where the model covers the roles read) and a derived test predicts every observed result. The probes of a method unit are the reachable states and the arguments of its calls; a state is reachable only by a sequence of calls whose steps the premises pin (a test can choose only what the contract determines); a step that is not pinned ends that path, and the states beyond it are named, not guessed. The set of states is bounded by the machine's ceiling; beyond it a probe is `bounded`, and the spec says in advance that bounded counts will rise for stateful classes (as Phase 2K, design item 13, says for its numbers). The observer reads the state through **public observer methods**: a method of the class whose obligations name no `after` of a role other than by the frame default or by identity, and whose result obligation reads `r@before`. It does not read the representation. (Phase 2K's representations carry an abstraction function that adds a stronger check on derived code; this phase has no dependency on Phase 2K.) An effect on a role that no observer method reads cannot be separated from its rivals by any history: it is a named residual `unobserved`, and the planner's own `no_separator` for its rivals. This is Knowability II's non-injective oracle on R × S, named.
11. **The operators of the effects family are rewrites of effect obligations** (SEMANTIC_OPERATORS.md, Realization over state). Each keeps its meaning (the table of the families); what is new is its realization over the new terms. `reorder_effect` stays a rewrite of histories only; the lead's list does not include it and nothing here changes it.
12. **The third register reads it from the brief**, with no model, refusing what it does not read: the holding sentence (item 1), the effect verbs ("stores", "adds", "removes", "returns ... without removing"), the initial state ("starts empty"), "does not change anything", and conditions that read state ("when the key is not stored"). Each entry has a test that reads a sentence through the reader; the lead's held-out evaluation on fresh class briefs written blind keeps or reverts each (as Phase 2R). It reads the verbs as relations over `before` and `after`, never as the problem the class is about.
13. **Selection and mapping terms** (Rohan, 2026-12-08, "Yes it should"). `Comp(kind, binder, source, body)`, kind `filter` or `map`, `source` a term, `body` a term over `Var(binder)`; the unary operators `all` and `any` over a sequence of Booleans (Q5, decided); the existing `sorted` and `distinct` are the other two stages. A `Comp` renders as a Python comprehension (display and restatement); the 4B's proposal forms do not parse it (the formula rung stays as ruled on 2026-12-04), and the deterministic reader may emit it; SICP §2.2.3's enumerate, filter, map and accumulate each have a term.

#### What this phase does not do

- It does not build or choose a representation: that is Phase 2K, which now reads its class plan from this phase's effect obligations.
- It does not let a history example be a solver premise. A history example is lifted into point premises only where the floor model determines its before-state (unit 11), as 2C decision 9 does for a single call.
- It adds no move. The controller's moves carry what they carried; the partition's regions, the questions and the report carry the new classes.
- It does not read a statement about more than one instance, or a method that changes the state of an argument (the last is `alias_or_copy`'s, unsupported already). The reader does not emit a pointwise effect, though the language holds one and gives it its pointwise default (Q2).
- It reads nothing in the 4B's formula proposal form about state.

#### Open questions, for Rohan

None is open. Q1 to Q7 are decided by the lead on 2026-12-08, after the review of this section against Rohan's words, each with its source; they stay numbered because the units cite them.

- **Q1 (decided; naming).** As design item 1: the noun the brief uses for what an instance holds; a later sentence refers to it or its parts; a name in the declarations wins (the person's authority); no named holding is no role and a question. Source: prompt 092 and FORM.md's naming bank (persistent objects get meaningful, distinct names; user-visible roles normal, obvious ones).
- **Q2 (decided; pointwise).** A pointwise effect form gets a pointwise frame default for the other keys, interpolated (design item 6 (b)).
- **Q3 (decided; conditional constraint).** A role constrained only under a condition gets the default in the gaps, where the condition does not hold (design item 6 (a)).
- **Q4 (decided; suspension).** Suspension is of the whole default, a method and a role, as TrialLedger's "conflicting defaults are suspended and reported" reads (M-S3).
- **Q5 (decided; `all`, `any`).** Unary operators over a sequence of Booleans, `Quant` unchanged, and a test that the two agree (unit 3).
- **Q6 (decided; operations).** `remove` (table, set) and `count` (table, queue, set) are admitted: briefs state removal, and Python's container protocol has both. They are not in SICP's text for those structures, and stand provisionally (K13, rule 3). The language has no `init`: it is dropped.
- **Q7 (decided; effect sentence against an example).** A sentence that contradicts an example is refused (`contradicts_example`), as for a function; a teacher's answer that contradicts a lifted example step is a collision and a repair question (unit 11; acceptance 6).

#### The spec's decisions, for the lead to confirm

Needed to make a unit buildable; none is a ruling and none is in the lead's brief.

- **M-S1. Reserved events.** `before` and `after` are the call's own events; the example compiler's events and every history's events are refused if so named. An obligation scoped to a constructor reads `after` only (a read of `before` is `unsupported_form`, the checker's code).
- **M-S2. The constructor's unit** is `(class path + ("__init__",))`, kind `method`, present in the declarations' roles through the class's constructor parameters (`brief.roles_for` of the class path).
- **M-S3. Suspension is whole** (Q4, decided).
- **M-S4. A default is generated per (method, role), by `at_events`**, never by `free_roles`; its id is `frame:<method path joined by .>:<role>`; the order is the declarations' for methods and the abstract value's for roles.
- **M-S5. A state is reachable** when every step from the constructor's post-state is pinned (one allowed joint outcome, `Prediction` of kind `allows`); a raise is an outcome, and the state after a raised call is the pinned `after`. Arguments are drawn from the planner's input domains. A node is (the roles' values in role order); a witness is the shortest call sequence (ties by the order of the methods in the declarations, then of the arguments' domains).
- **M-S6. A probe's kind is `state`** (beside `expression` and `history`), its events the witness prefix's events then the call's, and its assignment the call's arguments and the `r@before` values. Every consumer that branches on `kind` names the new branch (unit 12 lists them).
- **M-S7. A derived test** of a state probe is a `HistoryObligation` the model predicts: the constructor, the witness calls, the call under test, and one observation call for each observer method needed to separate the target from each pending rival; expectations are the model's predicted results. Its status is the weakest of its deciding premises and its provenance that of the first of them (authority `frame_default`, no span, when the weakest is a default).
- **M-S8. Observer methods** (design item 10) are found from the obligations' own terms, never from names.
- **M-S9. Floor and default are one derivation** (design item 7): `rests_on` is read from `deciding`, never from a second partition.
- **M-S10. A history example's lifting** (unit 11) uses floor states only: where the model's before-state of a step depends on a default, the step is not lifted and the example stays a test.
- **M-S11. Codes** (Codes Phase 2M adds) are the spec's names, under Communicating Determinism §9 item 1.
- **Decisions of 2026-12-08 on the build (the lead's):** a lifted premise's id is `<example id>.<event>`; a role constrained only under a condition has the gap default `not(A)` (so a row that expects none under an applicability that names `after.r` reads as the conditional default); the unit 11 rows on `drop` then `size` are read as built (expected 0 without a sentence for `drop` is `defeats_default`; expected 1 with `D` is `contradicts_example`); a derived test's provenance is that of the first premise of the weakest status in id order; a unit is a state unit when its class has a known abstract value.
- **M-S12. The proposal forms are unchanged** for state and for selection and mapping (`parse_expr` refuses a comprehension as it does today); the deterministic reader and the operators emit state terms and `Comp`.

#### Codes Phase 2M adds

Built: the four rows below are in The code table and in `codes.py` (units 6 and 11; the count is 133), the Frame default rows after the Partition rows and the Example check's after `not_decidable`. Phase 2K's counts are rebased on 133 (K5 makes it 138, K6 139), and by Phase 2L on 137 (142, 143). They are kept here as the design wrote them; The code table is the one the tests read.

| Source | Code | Remedy | Consumer |
|---|---|---|---|
| Frame default | standing | the default holds for this method and role: it is a premise, interpolated, never known; the report names it with what checked it | `report.py` |
| Frame default | suspended | a known premise, an answer or an example contradicts it: it is suspended with its defeaters and reported; the roles it covered are open and a question is asked where a rival differs | `ask`, `report.py` |
| Frame default | delivered_on_defaults | the candidate passed every strict check and rests on the defaults the report names: exit 0, a recorded ending distinct from `delivered`; the report and the episode name each default (the lead's decision, 2026-12-08, after Communicating Determinism §4 and §5) | `cli.py`, `report.py`, `episode.py` |
| Example check | defeats_default | the example contradicts the readings only through a frame default: the default is suspended and reported, the reading stands | `confirm.py`, `report.py` |

The source key in `codes.py` is `frame_default`. `delivered_on_defaults` is a recorded ending of the run beside `delivered`, handed back and fault (the Admission rows are unchanged: the bytes were admitted); `consistent`, `contradicts_example`, `bounded`, `unsupported_query` and `not_decidable` of the Example check serve the model as they served the single call: `not_decidable` stays for a reading that reads a role the model does not cover (a class with no abstract value, or an event role). The partition's, the separator planner's and the observer's codes are unchanged: `unobserved` is a named residual in the report (text), not a code, because its remedy is the planner's own `no_separator` ("find another probe, or hand back"). A `defeats_default` does not block a unit's confirmation; a `contradicts_example` does, as before.

#### Prompt text

No unit of this phase carries prompt text. The restatement's wording of the new terms (units 2 and 3) is the deterministic renderer's. The held-out evaluation below is of the reader's entries, which are lexicon forms and not prompt text.

#### Held-out evaluation, a procedure of the phase

Not a gate of the build and not a unit: the lead runs it, as Phase 2R ran its own. It decides whether an entry of the third register is kept, and it is also how the lead sees "how it works" (Rohan's words on A): how often the frame default is the intended one.

1. **The categories** (names only; the worker sees no entry of the lexicon, no sentence of the corpus, this phase's spec or BUILD_SPEC at all): (a) a sentence naming what an instance holds; (b) a mutator sentence with an effect verb (stores, adds, removes, appends); (c) the initial state; (d) "does not change anything" and "without removing"; (e) a selector sentence returning something read from the state; (f) a raise or a refusal that reads the state ("when ... is not stored"); (g) a condition on the state's size or emptiness; (h) controls: sentences that state no effect, or an effect outside the register (a pointwise effect, an effect on an argument, a count across instances), written to be refused.
2. **The set.** A separate worker, which has not read the reader, the lexicon, the corpus or this section, writes N briefs (N fixed by the lead), each a class declaration (constructor and methods with signatures) and sentences over its methods, on varied classes (a store, a queue, a counter, a set, a mix of two roles), and for every sentence the obligations it intends, in the intent language, in the canonical notation the lead gives it (`before.r`, `after.r`, the five state terms); **and, per method, the roles it intends unchanged and the roles it intends changed** (the frame the writer means). The lead reads every pair and strikes a sentence whose intended obligations do not say what it says, before any reading is run.
3. **Measures**, per entry: (i) the fraction of non-control sentences read; (ii) of those, the fraction whose obligations equal the intended ones exactly, and the list of those that do not; (iii) the number of controls read (it should be 0); and, for the frame: (iv) the fraction of generated frame defaults that the writer's intended frame agrees with, and each default it contradicts, listed (a wrong default); (v) the number of roles the writer intends changed that no sentence states (a default that is missing a sentence, which the system leaves to the default and the tests); (vi) for each default contradicted, whether the run found it (an example or an answer that defeats it) or delivered on it.
4. **Keeping.** An entry or rule group is kept only if (i) rises and neither (ii) nor (iii) is worse, per entry against the lexicon without it. The frame default is kept as a design while (iv) holds on the held-out set; a fall in (iv) is reported to the lead and Rohan, who decide between his A and B: the default is a ruling and no unit decides it. One set serves one decision round; the set is never committed.
5. **The corpus** is re-measured as a report: the spans read of the 404 and the refusal reasons, before and after; and, for the briefs of `experiments/stress-20261205/MANIFEST.json` that declare a class, the units with an abstract value, the regions by class and by `rests_on`, the suspended defaults, and the `bounded` count. Never a target ("It's not an engineering "build target", it's a sanity check"); the `bounded` count is expected to rise (design item 10).
6. The results are recorded in this section, counts and decisions, never the sentences.

#### Modules of Phase 2M

| Module | Concern | Tier | Built |
|---|---|---|---|
| `SEMANTIC_OPERATORS.md`, `SEMANTIC_COMPUTER.md`, `INTENT_LANGUAGE.md` | 0: state and effects; rule 2 amended for the frame default; Realization over state | Sonnet | built (134f46b8) |
| `abstract_value.py` | 1: the abstract value, its sorts, its role keys | Haiku | built |
| `terms.py`, `evaluate.py`, `operators.py`, `proposal_expr.py`, `restatement.py` | 2: the five state operators: evaluation, static sort, rendering, wording | Haiku | built |
| `terms.py`, `evaluate.py`, `operators.py`, `proposal_expr.py`, `restatement.py` | 3: selection and mapping: `Comp`, `all`, `any`, the comprehension, wording | Haiku | built |
| `obligations.py` | 4: the authority `frame_default` | Haiku | built |
| `effect_roles.py`, `brief.py`, `operators.py` | 5: the roles of an effect obligation and its checks; `Brief.abstract` | Haiku | built |
| `frame_default.py`, `codes.py` | 6: the defaults, their suspension, their two codes | Sonnet | built |
| `state_outcome.py`, `separators.py` | 7: the joint outcome at a state probe | Sonnet | built |
| `state_model.py` | 8: reachable states, a history simulated, the observer methods | Sonnet | built |
| `state_unit.py`, `separators.py` | 9: the state unit of the planner: probes of kind `state`, rivals, cover | Sonnet | built |
| `partition.py`, `separators.py` | 10: `rests_on` and `suspended` on the outcome and the region | Haiku | built |
| `example_check.py`, `codes.py` | 11: history examples decided against the model; their lifting; `defeats_default` | Sonnet | built |
| `state_tests.py`, `next_move.py`, `questions.py` | 12: a state probe as a derived history test and as a question | Sonnet | built |
| `op_effects.py`, `operators.py`, `rivals.py` | 13: the effects family over effect obligations | Sonnet | built |
| `gse_code_lexicon.py`, `gse_code_tokens.py`, `gse_code_sentence.py`, `gse_code_claims.py`, `gse_code_emit.py`, `gse_code_state.py`, `gse_code.py`, `brief.py` | 14: the third register's mechanism | Sonnet | built |
| `gse_code_seed_third.py`, `gse_code_seed.py` | 15: the third register's entries | Haiku | built |
| `state.py`, `run.py`, `next_move.py`, `report.py`, `episode.py`, `cli.py` | 16: the abstract value, the defaults and the floor carried through the run, the report and the episode | Sonnet | built |
| the documents | 17: these rows and the rules that changed | Haiku | built |
| `tests/test_state_acceptance.py` | 18: the acceptance of the phase | built |

#### Order of Phase 2M

Unit 0 is written with this section and built (134f46b8). Units 1 to 4 have no dependency (2 and 3 share files, so they are built in order). Unit 5 needs 1 and 2. Unit 6 needs 1, 4 and 5. Unit 7 needs 2, 5 and 6. Unit 8 needs 7. Unit 9 needs 7 and 8. Unit 10 needs 9. Unit 11 needs 6, 7 and 8. Unit 12 needs 8 and 9. Unit 13 needs 1, 2 and 5. Unit 14 needs 1 and 5. Unit 15 needs 14. Unit 16 needs 6, 10, 11, 12 and 14. Unit 17 needs 16. Unit 18 needs 13, 15, 16 and 17. They are built one at a time, in the order 1 to 18, which respects every dependency. The held-out evaluation follows unit 15 and may reverse an entry. Phase 2K builds after this phase and has no unit that this phase depends on.

The tests in every unit are written first and run failing. In every table below the frames are: `Store`: `class Store`, a constructor taking nothing, `def put(self, key: str, value: int) -> None`, `def get(self, key: str) -> int`, `def drop(self, key: str) -> None`, `def size(self) -> int`, with the abstract value `values`, a map from `str` to `int`; `Tally`: `class Tally`, a constructor taking nothing, `def add(self, n: int) -> None`, `def value(self) -> int`, with the abstract value `count`, a counter; `Line`: `class Line`, a constructor taking nothing, `def push(self, item: int) -> None`, `def pop(self) -> int`, `def peek(self) -> int`, with the abstract value `waiting`, a sequence of `int`. `before.r` is `AtEvent("r", "before")` and `after.r` is `AtEvent("r", "after")`. `E` is `KeyError`, `result` the result role, and a term is written as in Phase 2C's tables. A frame's role names follow design item 1.

#### 2M unit 0: the documents (written with this section)

Purpose. The language's account of state and effects, where the language is stated.

Files. `docs/INTENT_LANGUAGE.md` (rulings line; selection and mapping among the means of combination; rule 2 amended for the frame default; the authority list; a section State and effects; the solver's key for a state role; examples of a class), `docs/SEMANTIC_COMPUTER.md` (part 14; the two-sign partition, Over state; the realization scaffold's class paragraph; the source table's Frame default row and the Example check, Deterministic reader and Partition rows), `docs/SEMANTIC_OPERATORS.md` (rulings line; the 12-04 split ruling marked superseded for stated effects; Realization over state), `docs/BUILD_SPEC.md` (this section; the Rulings line; the Modules intro; Order; Tiers). Every heading and every row of the Realization tables is verbatim, since built code and `tests/test_rivals.py` cite them. `docs/FORM.md`, `docs/THESIS.md`, `docs/rulings.md` and `docs/SESSION_USER_PROMPTS.md` are not changed. Depends on. Nothing. Tier Sonnet. Marked written, not committed, until the lead has read it.

Tests. None of its own; every test that reads a document (`tests/test_codes.py`, `tests/test_rivals.py`, `tests/test_manifest.py`, the acceptance and reader tests) passes unchanged; The code table is not touched by this unit.

#### 2M unit 1: `abstract_value.py`, the abstract value

Purpose. Design item 1 and item 2: a class's declared state, its roles with their abstract sorts, and the keys the solver reads them by. Replaces: nothing.

Files. `uroboros/abstract_value.py`, `tests/test_abstract_value.py`, the module row of this document. Depends on. Nothing. Tier Haiku.

Frozen interface (pure).

```
ABSTRACT_SORTS = ("map", "set", "sequence", "counter", "scalar")
RESERVED_EVENTS = ("before", "after")
StateRole(name, abstract, element_sorts)
    # frozen. abstract in ABSTRACT_SORTS. element_sorts: map (key sort, value sort); set and sequence (element sort,); counter (); scalar (the sort,).
    # ValueError for an unknown abstract sort, the wrong number of element sorts, an element sort outside values.SORTS, or a name that is not an identifier
StateRole.concrete -> str                       # map "dict", set "set", sequence "list", counter "int", scalar its sort
AbstractValue(id, unit, roles, status, provenance)
    # frozen. unit: the class path; roles: a tuple of StateRole. ValueError: no roles, a duplicate role name, a role named "before" or "after",
    # and, for status and provenance, the rules of an Obligation (obligations._validate), "interpolated" included
state_roles(av) -> dict[str, str]               # role name -> concrete sort
role_key(role, event) -> str                    # "values@before": the solver's key; ValueError for an event outside RESERVED_EVENTS
constructor_path(unit) -> tuple[str, ...]       # unit + ("__init__",)
```

Rules.

1. An `AbstractValue` is never a premise by itself and has no sign; it is a declaration. A `proposed` one is read by nothing downstream except the confirmer's restatement; defaults and probes read only a `known` one.
2. A class has at most one `AbstractValue`; a second sentence for the same class adds roles to it in the reader (unit 14), not a second value.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `StateRole("values", "map", ("str", "int")).concrete` | `"dict"` |
| `StateRole("n", "counter", ())`, `("q", "sequence", ("int",))`, `("s", "set", ("str",))`, `("x", "scalar", ("float",))` | concrete `"int"`, `"list"`, `"set"`, `"float"` |
| `StateRole("values", "map", ("str",))` | ValueError (arity) |
| `StateRole("values", "tree", ())` | ValueError |
| `StateRole("values", "map", ("str", "widget"))` | ValueError (sort) |
| an `AbstractValue` of two roles named `values` | ValueError |
| a role named `before` | ValueError |
| status `known` and authority `brief` with no span | ValueError, as for an `Obligation` |
| `state_roles` of the `Store` value | `{"values": "dict"}` |
| `role_key("values", "before")`; `role_key("values", "later")` | `"values@before"`; ValueError |
| `constructor_path(("m", "Store"))` | `("m", "Store", "__init__")` |

#### 2M unit 2: the five state operators

Purpose. Design item 3: the terms over a state, with their evaluation, their static sort and their wording. Replaces: nothing.

Files. `uroboros/terms.py` (`OPS`: `put` 3, `delete` 2, `adjoin` 2, `append` 2, `tail` 1; they are in `OPS` as the internal operators are, and the docstring says so), `uroboros/evaluate.py`, `uroboros/operators.py` (`static_sort`), `uroboros/proposal_expr.py` (`render_term` shows each as a call; `parse_expr` does not parse them), `uroboros/restatement.py` (`words`), their tests. Depends on. Nothing. Tier Haiku.

Rules.

1. Evaluation. Keys and elements are matched by `values.same`, as `getitem` on a dict does. `put(m, k, v)`: the dict `m` with `k` mapped to `v` (an existing key equal under `values.same` is replaced, else added); `Undefined("put: not a map")` for a non-dict; `Undefined("put: key collision")` when the result cannot be held as a Python dict (two keys equal under `==` but not under `values.same`). `delete(c, x)`: a dict without key `x`, or a set or frozenset without element `x`; `Undefined("delete: absent")` when it is absent; `Undefined("delete: not a map or set")` otherwise. `adjoin(s, x)`: the set with `x` (idempotent); `Undefined` for a non-set. `append(q, x)`: the list with `x` last; `Undefined` for a non-list. `tail(q)`: a non-empty list without its first item; `Undefined("tail: empty")` otherwise. Every other rule of `evaluate` (an Undefined argument propagates, `UNLISTED` and a `Raised` argument are Undefined) applies.
2. Static sort: `put`, `delete`, `tail` have the sort of their first argument; `adjoin` is `set`; `append` is `list`; a first argument whose sort is not settled gives no sort.
3. `render_term` writes `put(values@before, key, value)`; `parse_expr` of the same text is refused as any call outside its list is (a test pins the code it gives today for an unknown call, whatever it is). `restatement.words`: `put(m, k, v)` is "m with v stored under k"; `delete(c, x)` "c without x"; `adjoin(s, x)` "s with x added"; `append(q, x)` "q with x added at the end"; `tail(q)` "q without its first item"; an `AtEvent` at `before` reads "the values before the call" and at `after` "the values after the call" (the template "the <role> before/after the call", the lead's decision, 2026-12-08) (the existing wording is kept for any other event).

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `put({"a": 1}, "b", 2)`; `put({"a": 1}, "a", 2)` | `{"a": 1, "b": 2}`; `{"a": 2}` |
| `put([1], "a", 2)`; `put({1: "x"}, True, "y")` | Undefined; Undefined (key collision) |
| `delete({"a": 1, "b": 2}, "a")`; `delete({"a": 1}, "z")` | `{"b": 2}`; Undefined |
| `delete({1, 2}, 2)`; `delete({1, 2}, 3)`; `delete([1], 1)` | `{1}`; Undefined; Undefined |
| `adjoin({1}, 2)`; `adjoin({1}, 1)`; `adjoin([1], 2)` | `{1, 2}`; `{1}`; Undefined |
| `append([1], 2)`; `append((1,), 2)` | `[1, 2]`; Undefined |
| `tail([1, 2, 3])`; `tail([])` | `[2, 3]`; Undefined |
| `put(Role d, "k", Lit 1)` with `d = {}` and with `d` UNLISTED | `{"k": 1}`; Undefined |
| `static_sort(put(Role("d", "dict"), k, v))`; `adjoin`; `append`; `tail(Role("q","list"))` | `"dict"`; `"set"`; `"list"`; `"list"` |
| the wording of each of the five; of `before.values` and `after.values` | as in rule 3 |
| every other operator's evaluation and every existing test | unchanged |

#### 2M unit 3: selection and mapping terms

Purpose. Design item 13 (Rohan, "Yes it should"): the filter and map stages of SICP §2.2.3 have a term, so a program over a sequence is enumerate, filter, map, accumulate. Replaces: nothing; `Quant` is unchanged.

Files. `uroboros/terms.py` (`Comp(kind, binder, source, body)`; `OPS`: `all` 1, `any` 1; `free_roles`, `free_vars`, `at_events`, `substitute`), `uroboros/evaluate.py`, `uroboros/operators.py` (`static_sort`), `uroboros/proposal_expr.py` (`render_term` only: no parse), `uroboros/restatement.py`, their tests. Depends on. Nothing (built after unit 2, which shares its files). Tier Haiku.

Rules.

1. `Comp.kind` is `filter` or `map` (ValueError otherwise). `source` is a term; `body` a term that may read `Var(binder)`. `free_roles(Comp)` is the source's and the body's; `free_vars` is the body's minus the binder, plus the source's; `substitute` is capture-avoiding as `Quant`'s is (a renamed binder is free in no replacement, no body, and bound nowhere inside it).
2. Evaluation. `source` must evaluate to a list, tuple, set, frozenset or str (a set or frozenset taken in order of (type name, repr), as a quantifier takes it), else `Undefined("filter: not a sequence")`. `filter` keeps, in order, the elements at which the body is `True`; an element at which it is not a bool, or is Undefined, makes the whole Undefined (membership unknown is not false). `map` is the list of the body's value at each element, Undefined if any is. The result is a list.
3. `all` and `any` are unary over a list or tuple of Booleans, with a `Quant`'s Kleene rules (`all` of an empty sequence is True, `any` False; one False decides `all` and one True decides `any`, whatever else is Undefined; a non-bool element is Undefined). A test pins that `Quant("all", x, xs, p)` and `Op("all", (Comp("map", x, xs, p),))` agree at every assignment of a small grid (Q5, decided).
4. Static sort: a `Comp` of kind `map` is `list`; of kind `filter` the source's sort; `all`, `any` are `bool`.
5. `proposal_expr`. **The formula rung's parse is not widened** (the lead, 2026-12-08; the 2026-12-04 ruling that the 4B proposes in the two proposal forms stands): `parse_expr` of a comprehension is refused as it is today, and `all(p for x in xs)`, `any(...)` still parse to `Quant`. A `Comp` enters the intent language through its terms, its evaluation, its rendering and the deterministic reader's emission (and the operators', where one builds it). `render_term` writes a `filter` as `[x for x in <source> if <body>]`, a `map` as `[<body> for x in <source>]`, and a `map` over a `filter` on the same binder as one comprehension; a nested one as a parenthesized source; it is display and restatement text, as it is for `AtEvent`. No entry of this phase's third register emits a `Comp`; a form that does is a later register's, with its own held-out evaluation.
6. `restatement.words`: a `filter` is "the items of S for which B"; a `map` is "B for each item of S".

Tests that must fail before the unit exists (`xs = [1, -2, 3]`):

| Case | Expected |
|---|---|
| `Comp("filter", "x", Role xs, gt(Var x, 0))` | `[1, 3]` |
| `Comp("map", "x", Role xs, mul(Var x, 2))` | `[2, -4, 6]` |
| `sum(Comp("map", x, Comp("filter", x, xs, gt(x, 0)), mul(x, x)))` | `10` |
| `filter` at `xs = [1, "a"]` with `gt(x, 0)`; at `xs = 5` | Undefined; Undefined |
| `all(map(x > 0))` at `[1, 2]`, `[1, -1]`, `[]`; `any` at `[]` | `True`, `False`, `True`; `False` |
| `all` of `[Undefined, False]` and of `[Undefined, True]` | `False`; Undefined |
| `substitute(Comp("map", "x", xs, add(Var x, Role y)), {"y": Var x})` | the binder is renamed, the replacement's `x` stays free |
| `parse_expr("[x for x in xs if x > 0]", {"xs": "list"})`, `"{x for x in xs}"`, `"[x for x in xs for y in xs]"` | refused, with the code `parse_expr` gives for them today (a test pins it) |
| `render_term` of the `filter`, of the `map`, of the `map` over a `filter` | the comprehension texts of rule 5, parenthesized as the renderer always does |
| `parse_expr("all(x > 0 for x in xs)", ...)` | a `Quant`, as before |
| `Quant("all", x, xs, p)` against `all` over `map`, on the grid | equal at every assignment |
| the wording of a `filter` and a `map` | as in rule 6 |
| every existing test | unchanged |

#### 2M unit 4: the authority `frame_default`

Purpose. Design item 6: the language holds a default as an interpolated obligation with its own authority, and nothing else may promote it. Rohan, 2026-12-08, "Let's go with A for now". Replaces: the rule that `interpolated` takes `person` or `operator` only.

Files. `uroboros/obligations.py` (`AUTHORITIES`, `_validate`, `FRAME_DEFAULT`, `is_default`), each consumer of `AUTHORITIES` that `grep` finds (named in the unit's report), `tests/test_obligations.py`. Depends on. Nothing. Tier Haiku.

Rules.

1. `AUTHORITIES = ("brief", "person", "operator", "frame_default")`. `Provenance("frame_default", None)` is valid with status `interpolated` and no span; with status `known` or `proposed`, or with a span, ValueError. Every other combination is as it was. `is_default(ob)` is `True` for an obligation or history obligation whose authority is `frame_default`.
2. `weakest` is unchanged: a conclusion resting on a default is `interpolated`.
3. The solver already contributes an `interpolated` premise (only `proposed` contributes nothing), and `separators` already takes `known` and `interpolated` obligations of a unit into its target set: a default enters the computation with no change to either. A test pins it: `decide` over a default is `entailed` with status `interpolated`, and the plan's unit holds it.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `Obligation(..., "interpolated", Provenance("frame_default", None))` | valid |
| the same with status `known`; with `proposed`; with span `(0, 5)` | ValueError, ValueError, ValueError |
| `interpolated` with authority `person`, `operator`; with `brief` | valid; valid; ValueError (unchanged) |
| `is_default` of each | True only for the first |
| `decide(query, (a default premise,), ...)` where the default entails the query | `entailed`, status `interpolated` |
| `weakest(("known", "interpolated"))` | `interpolated` |
| `separators.plan` over a unit holding a default | the unit's target set holds it |
| every existing test | unchanged |

#### 2M unit 5: `effect_roles.py`, the roles of an effect obligation and its checks

Purpose. Design item 2: a method's role table holds the abstract value's roles, an effect obligation is checked against them, and the brief carries the abstract values so every module that holds a brief sees them. Replaces: nothing.

Files. `uroboros/effect_roles.py`, `uroboros/brief.py` (`Brief.abstract: tuple = ()`, a defaulted last field; `read_brief` leaves it empty), `uroboros/operators.py` (`role_table` takes the state roles through `roles_with_state`), `tests/test_effect_roles.py`, `tests/test_operators.py`. Depends on. Units 1 and 2. Tier Haiku.

Frozen interface (pure).

```
roles_with_state(brief, path) -> dict[str, str]
    # roles_for(brief.declarations, path) plus, for a method of a class with a known AbstractValue, its roles (name -> concrete sort);
    # for the constructor path (unit 1's constructor_path) the class's constructor parameters plus the roles; a path of no such class: roles_for
check(ob, brief) -> tuple[str, str]
    # (code, detail): ("admitted", "") or a code of the Proposal checker's: "unsupported_form" or "type_mismatch"
```

Rules for `check` (M-S1).

1. Every `at_events` pair of the obligation's body and applicability has event `before` or `after` and a role of the abstract value of its scope's class; any other pair is `unsupported_form`. A plain `Role` of a state role (read with no event) is `unsupported_form`. At a constructor scope an event `before` is `unsupported_form`.
2. An obligation whose scope is a method of a class with no known abstract value and that reads a pair is `unsupported_form`.
3. The two sides of an `eq` or `ne` whose sorts are both settled (`operators.static_sort` with `roles_with_state`) and differ are `type_mismatch`; a state role's sort is its concrete sort.
4. A history whose event is named `before` or `after` is refused by the example compiler's checks (`syntax`, the line named) and by the checker (`unsupported_form`).

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `roles_with_state(brief, ("m", "Store", "put"))` | the parameters `key: str`, `value: int`, the result `result: none` (declared `-> None`), and `values: dict` |
| `roles_with_state(brief, ("m", "Store", "get"))` | `key`, `result: int`, `values: dict` |
| `roles_with_state(brief, ("m", "Store", "__init__"))` | `values: dict` and no parameter |
| `roles_with_state(brief, ("m", "other"))` | what `roles_for` gives |
| `check` of `eq(after.values, put(before.values, key, value))` at `put` | admitted |
| the same at the constructor | `unsupported_form` (a `before`) |
| `eq(after.values, 5)` | `type_mismatch` |
| `eq(Role("values", "dict"), {})` (no event) | `unsupported_form` |
| `eq(after.nope, {})` | `unsupported_form` |
| a history call whose event is `before` | refused |
| `operators.role_table` of a `put` obligation | holds `values` |

#### 2M unit 6: `frame_default.py`, the defaults and their suspension

Purpose. Design items 6 and 9: the defaults as a pure function of the known set, and the rule that suspends them together. Replaces: nothing.

Files. `uroboros/frame_default.py`, `uroboros/codes.py` (the `frame_default` source and its three rows), `tests/test_frame_default.py`, `tests/test_codes.py` (`SOURCE_NAMES["Frame default"] = "frame_default"`; the count 129 to 132), the code table of this document and the module row. Depends on. Units 1, 4 and 5. Tier Sonnet.

Frozen interface (pure).

```
SOURCE = "frame_default"
Suspension(default_id, defeaters, origin)      # frozen. defeaters: the other deciding ids; origin: "premises", "example" or "answer"
Settled(premises, suspended)                   # frozen. premises: the premises without the suspended defaults; suspended: Suspensions in the order of the ids
defaults(brief, known) -> tuple[Obligation, ...]
    # known: obligations whose status is known or interpolated and whose authority is not frame_default (a proposed one, and a default given by mistake, are ignored)
settle(premises, deciding_of, origin) -> Settled
    # deciding_of(premises) -> the ids of a minimal contradiction of those premises (inconsistent, or the refutation of an example's outcome), () when there is none
code_of(default_id, settled) -> str            # "suspended" if it is in settled.suspended, else "standing"
```

Rules.

1. `defaults` (design item 6, M-S4). For each abstract value that is `known`, for each declared method of its class other than `__init__`, in the declarations' order, and for each role in the abstract value's order: let `named` be the obligations of `known`, of any sign, whose scope applies to the method (`scope.applies`, so a class's obligation counts) and that have `(role, "after")` in `at_events` of their body or their applicability. The **gap default** has id `frame:<path joined by ".">:<role>`, sign `required`, applicability `G` (the conjunction of `not(A)` over the applicability of each of `named`, `Lit(True)` when `named` is empty; none when some `A` is `Lit(True)`), body `eq(after.role, before.role)`. For each required obligation of `named` whose body is `eq(getitem(after.role, k), v)` in either order, a **pointwise default** with id `frame:<path>:<role>:pointwise:<obligation id>`, applicability the obligation's, body `eq(delete(after.role, k), ifelse(in(k, before.role), delete(before.role, k), before.role))`. All are status `interpolated`, provenance `("frame_default", None)`. The result is a pure function of its arguments, and mutates neither.
2. `settle` (design item 9, M-S3). Take `ids = deciding_of(premises)`. If it holds no frame default, stop. Else remove **every** frame default in `ids`, record a `Suspension` for each (its defeaters the non-default ids of `ids`, and the other defaults removed in the same step), and repeat on what remains, until `deciding_of` holds none or is empty. No default is chosen by its position; the removal of a set is one step. A premise set whose contradiction holds no default is returned unchanged: Phase 2S's collision and `contradicts_example` are not this unit's.
3. A role is "named" by `at_events` only, never by `free_roles`, which counts an `AtEvent` by its role name and merges before with after.

Tests that must fail before the unit exists (`Store`; `known` as named):

| Case | Expected |
|---|---|
| `known` holds `put`'s `after.values == put(...)`, `get`'s `result == getitem(before.values, key)`, `drop`'s `after.values == delete(...)`, `size`'s `result == len(before.values)` | defaults for `get` and `size`, none for `put` and `drop`; ids `frame:m.Store.get:values`, `frame:m.Store.size:values` |
| `known` is empty | a default for each of the four methods; none for `__init__` |
| `known` holds `put`'s pointwise `eq(getitem(after.values, key), value)` (required, applicability `Lit(True)`) | no gap default for `put` (its applicability is `Lit(True)`); one pointwise default `frame:m.Store.put:values:pointwise:<id>` with the body of rule 1 |
| the same pointwise obligation under applicability `ge(value, 0)` | a gap default for `put` with applicability `not(ge(value, 0))`, and the pointwise default under `ge(value, 0)` |
| a whole-value effect `eq(after.values, put(...))` under applicability `ge(value, 0)` | a gap default with applicability `not(ge(value, 0))` |
| `known` holds an obligation whose applicability names `after.values` but not its body, under `Lit(True)` | no gap default (the applicability counts) |
| a `forbidden` obligation naming `after.values` under `Lit(True)` | no gap default |
| a class-scoped obligation naming `after.values` under `Lit(True)` | no gap default for any method of the class |
| a `proposed` obligation naming `after.values`, and an abstract value that is `proposed` | defaults for the first case; none for the second |
| two roles, `values` and `count`, a sentence for `values` only | a default for `count` only |
| `defaults` called twice, and with `known` reordered | equal; a reordering changes nothing but the declared orders |
| `settle` where the deciding set is `{frame:..., a}` | the default removed, `a` kept, one `Suspension` (defeaters `("a",)`) |
| `settle` where the deciding set is `{frame:1, frame:2, a}` | both removed in one step; neither is preferred |
| `settle` where the contradiction holds no default | unchanged |
| `settle` where, after removing one default, a second contradiction holds another | both suspended, in two rounds |
| `code_of` | `suspended` and `standing` |
| `tests/test_codes.py` | 132 rows; the Frame default rows follow the Partition rows, in the table and in `codes.py` |

#### 2M unit 7: `state_outcome.py`, the joint outcome at a state probe

Purpose. Design item 5 and item 9: the outcome of a call at a state and arguments, joint over the result and every `after` role, decided by the solver; defaults suspended where they contradict. Replaces: nothing (the expression unit's outcome is unchanged).

Files. `uroboros/state_outcome.py`, `uroboros/separators.py` (`ProbeOutcome` gains `rests_on: tuple = ()` and `suspended: tuple = ()`; `_computed` reads a `r@before` key of the assignment as it reads an input), `tests/test_state_outcome.py`, `tests/test_separators.py`. Depends on. Units 2, 5 and 6. Tier Sonnet.

Frozen interface (pure).

```
outcome_at(brief, premises, path, assignment, ceiling) -> separators.ProbeOutcome
    # path: a method or constructor path of a class with a known abstract value. assignment: (name, value) pairs: the parameters and the "r@before" keys
    # (none for a constructor). premises: the known and interpolated obligations of the unit with the defaults (unit 6's defaults(brief, known) added by the caller).
```

Rules.

1. The input roles and the `r@before` keys are closed singleton domains. The outputs are the result role, when `roles_with_state` has one, and each `r@after` key for every role `r` of the abstract value, each an open `Domain` of the named values of its sort: the values the premises' terms compute at the assignment (each subterm whose keys are all assigned, evaluated, when defined), the `before` value of the role, fresh values (as many as there are outputs of that sort), and `UNLISTED`.
2. A joint outcome is a tuple of (key, value) pairs in sorted key order (the lead's decision, 2026-12-08: one derivation with `_history_outcome`, so `result` precedes `values@after`; the rows of this table that write the state first are read in that order). It is allowed iff the solver does not refute the conjunction `and(eq(o1, v1), eq(o2, v2), ...)` from the premises scoped to the path; the allowed set is the product of the output domains' values the premises do not refute, taken coordinate by coordinate first (a value refuted alone is dropped from the product) and then jointly. A product beyond `ceiling` is `undecided = "bounded"`, the ProbeOutcome's existing meaning.
3. `signs`, `deciding` and `excluded` are as for an expression unit (`obligations.sign_at`, `sign_over`; the preconditions that are False). `rests_on` is the ids among `deciding` that are frame defaults (`obligations.is_default`).
4. If the premises are inconsistent at the probe (no joint outcome is allowed), `frame_default.settle` is applied with the solver's deciding ids, and the outcome is recomputed without the suspended defaults; `suspended` holds the suspended ids. If it is still empty, the outcome is a collision, as for an expression unit.
5. A path with no result role and no abstract value has no outcome (a ValueError: the caller does not ask).

Tests that must fail before the unit exists (`Store`; premises as named; `P` is `put`'s `after.values == put(before.values, key, value)`; `G` is `get`'s `result == getitem(before.values, key)`; `C` is the constructor's `after.values == {}`):

| Case | Expected |
|---|---|
| constructor, no arguments, with `C` | allowed exactly `(("values@after", {}),)`, the one coordinate (a constructor has no result role); `deciding == ("C",)` |
| `put`, before `{}`, key `"a"`, value 1, with `P` | allowed exactly `(("values@after", {"a": 1}), ("result", None))` |
| `put` at a state `{"a": 1}`, key `"a"`, value 2 | allowed `values@after == {"a": 2}`, `result` `None` |
| `get`, before `{"a": 1}`, key `"a"`, with `G` and the default for `values` | allowed `(("values@after", {"a": 1}), ("result", 1))`; `rests_on == ("frame:m.Store.get:values",)` |
| `get`, before `{}`, key `"a"` | `getitem` is Undefined, `G` constrains nothing: the result's allowed values are every named value and `UNLISTED` (several outcomes); the state coordinate is still pinned by the default |
| `size`, before `{"a": 1}` with `result == len(before.values)` | allowed result 1 |
| `drop`, before `{}`, key `"z"`, with `after.values == delete(before.values, key)` | the `values@after` outcomes are every named value and `UNLISTED` (Undefined is unresolved); `result` is `None` |
| `put` with a second premise `after.values == {}` | allowed `()`: a collision |
| `size` where a known premise forces `after.values == {}` at `before = {"a": 1}` beside the default | the default is in the deciding set of the inconsistency: suspended; the outcome is recomputed and `suspended == ("frame:m.Store.size:values",)` |
| product of domains beyond `ceiling` | `undecided == "bounded"` |
| an expression unit's `outcome` (no state role) | unchanged (every existing test) |

#### 2M unit 8: `state_model.py`, the model of a class

Purpose. Design item 10: the reachable states, a history simulated against the model, and the observer methods. Replaces: nothing.

Files. `uroboros/state_model.py`, `tests/test_state_model.py`. Depends on. Unit 7. Tier Sonnet.

Frozen interface (pure).

```
Node(state, witness, rests_on)                 # frozen. state: ((role, value), ...) in the abstract value's role order; witness: ((method, args), ...) from construction; rests_on: ids of frame defaults used by the steps of the witness
Graph(nodes, edges, bounded, unreached)        # frozen. edges: (node index, method, args, successor index or None). bounded: True when the ceiling cut it. unreached: (node index, method, args, why) for each step not pinned
reachable(brief, premises, path_of_class, ceiling) -> Graph
Step(call, before, outcomes, pinned, after, rests_on)    # frozen. outcomes: the allowed joint outcomes; pinned: exactly one; after: the state after when pinned, else None
Trace(steps, complete)                                   # frozen. complete: True when every step was pinned
simulate(brief, premises, path_of_class, calls, ceiling) -> Trace # (the lead's decision, 2026-12-08: the ceiling is a required fifth argument; the instrument ceiling has no default) calls: ((method, args), ...) after construction (the constructor's own arguments first, as ("__init__", args))
observers(brief, premises, path_of_class) -> dict[str, tuple[str, ...]]   # role -> method names
```

Rules.

1. `reachable` starts at the constructor's post-state, taken from `outcome_at` of the constructor: it is a node only if exactly one joint outcome is allowed (pinned); an unpinned initial state gives a `Graph` with no node and `unreached` naming the constructor (an initial value no sentence states is open). From each node it applies each method of the class with each assignment of the product of the planner's input domains for that method's parameters; a step whose outcome is pinned adds (or finds) the successor node, and a step that is not pinned is an `unreached` entry and ends that path. Nodes are the states of M-S5, deduplicated by `values.same`; a node's witness is the first found in breadth-first order (ties by the order of the declarations, then of the arguments' domains). The number of steps examined is bounded by `ceiling`: beyond it `bounded` is True.
2. A raise is an outcome: a step whose pinned outcome has the result `Raised(E)` has the successor of its pinned `after` coordinates.
3. `simulate` runs the calls from the initial node, each step by `outcome_at` at the current state and the call's literal arguments; `pinned` and `after` as above; once a step is not pinned, the trace stops at the first step that is not pinned, with `complete = False`, and the later calls are not given a step.
4. `observers` (design item 10, M-S8): a method `m` observes role `r` if, among the obligations scoped to `m`, none names `(r, "after")` except `eq(after.r, before.r)` (by term equality) or the frame default's, and some obligation's body or applicability names `(r, "before")` and the result role. The order is the declarations'.
5. `rests_on` of a node and of a step is the union of the `rests_on` of the outcomes of its steps.

Tests that must fail before the unit exists (`Store`; premises `C`, `P`, `G`, `D` (`after.values == delete(before.values, key)`), `S` (`result == len(before.values)`) and the defaults; input domains: keys `"a"`, `"b"`, values 1, 2):

| Case | Expected |
|---|---|
| `reachable` | the initial node `{}` with witness `()`; `{"a": 1}` with witness `(("put", ("a", 1)),)`; a node for each subset-and-values up to the ceiling; no node reached through `drop` of an absent key (not pinned: `delete` Undefined) and an `unreached` entry for it |
| the same with a small `ceiling` | `bounded` True |
| `simulate(calls)` of `put("a", 1)`, `get("a")` | two pinned steps, `complete`, the second step's outcome has `result == 1` |
| `simulate` of `get("a")` first | the step is not pinned (result open); `complete == False`; one step |
| `simulate` of `put("a", 1)`, `size()` | the `size` step's `rests_on` holds the default of `size` (its `values` after) and `S` is known: `result == 1` |
| `observers` for `values` | `("get", "size")` (each names `values@before` and the result, and `after.values` only by the default) |
| `observers` for a mutator | `put` and `drop` are not observers |
| a class where no method reads `values@before` in a result | `observers` gives `()` for `values` |
| `reachable` twice | equal |

#### 2M unit 9: `state_unit.py`, the state unit of the planner

Purpose. Design item 5 and item 10: the planner's unit for a method or constructor with state roles, its probes of kind `state`, its rivals, its cover. Replaces: nothing (an expression unit is unchanged).

Files. `uroboros/state_unit.py`, `uroboros/separators.py` (`Probe.kind` admits `"state"`; `_build`, `_unit_key`, `_groups`, `_enumerate`, `outcomes_at`, `plan` and `predict` route a unit whose obligations read a state role to `state_unit`; `_Unit` is the union of three), `tests/test_state_unit.py`, `tests/test_separators.py`. Depends on. Units 7 and 8. Tier Sonnet.

Rules.

1. The unit's probes are, for each node of `state_model.reachable` and each assignment of the method's parameters from the product of its input domains, `Probe(path, assignment, "state", events)`, where `assignment` is the parameters and the `r@before` pairs, and `events` the witness's call events (`e1`, ...) then the call's. The constructor's probes are its arguments' assignments, with no before. `probe_key` includes `kind` and `events` as it does.
2. A rival's directions, predictions and cover are as for an expression unit, over the joint outcome: `Prediction.allowed` is the allowed joint outcomes of `outcome_at` for the target set and for the rival set; `kind` is `allows` or `allows_nothing`. Direction `fence` or `narrowing` is as in the table of the planner; `no_separator` is a rival no probe separates, so a rival whose difference no observer method reads is `no_separator` once the tests are derived (unit 12), and is reported `unobserved` (unit 16).
3. `σ` is the sum over units as before; a state unit's probes are bounded by `ceiling` and a rival the cut probes do not separate is `bounded`.
4. `outcomes_at` returns, for a state unit, one `ProbeOutcome` per probe, with `rests_on` and `suspended`.

Tests that must fail before the unit exists (`Store`, the premises of unit 8, the rival `change_sign`'s of `P`, the planner's `ceiling` as named):

| Case | Expected |
|---|---|
| probes of `put` | `kind == "state"`, one per (node, key, value) up to the ceiling; the events of a probe at a witness of two calls are `("e1", "e2", "e3")` |
| the constructor | probes with no `before` pair |
| a rival of `P` that stores nothing (`after.values == before.values`) | separating at the probes where `put` would change the state; direction `fence` where the rival allows what `P` forbids |
| the cover | the minimum number of state probes separating every separable rival; `sigma` the sum |
| `outcomes_at` for the `size` method | a region per node; `rests_on` holds the default of `size` |
| a rival no observer separates (a role no method reads) | `no_separator` after unit 12; before it, the planner's own answer is `separating` |
| an expression unit's plan | byte-for-byte unchanged (every existing test) |
| a unit beyond the ceiling | its unseparated rivals are `bounded` |

#### 2M unit 10: `rests_on` and `suspended` on the region

Purpose. Design item 7: the floor is read from the one derivation. Replaces: nothing.

Files. `uroboros/partition.py` (`Region` gains `rests_on: tuple = ()` and `suspended: tuple = ()` copied from the `ProbeOutcome`), `tests/test_partition.py`. Depends on. Unit 9. Tier Haiku.

Rules. The class of a region is read as before, from the outcomes the premises allow; `rests_on` and `suspended` are the outcome's, unchanged. A region is *warranted at the floor* iff `rests_on == ()`; the property `floor` of `Partition` is the tuple of such regions and `useful` the rest. A region with `suspended` non-empty is open where a pending rival differs there, and is asked.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| a region over a state probe whose deciding ids hold a default | `rests_on` that id; not in `floor` |
| a region whose deciding ids hold only known premises | `rests_on == ()`; in `floor` |
| a region built from a `ProbeOutcome` with `suspended` set | `suspended` carried |
| `Partition.floor` and `useful` | disjoint, and together every region |
| a partition of expression units | unchanged (every existing test) |

#### 2M unit 11: `example_check.py`, history examples decided against the model

Purpose. Design item 9 and item 10: a history example of a class is decided by simulating it; where it contradicts only through a default, the default is suspended and the reading stands; a step the floor model determines is lifted into a premise. Rohan, 2026-12-08, "which is then checked against the formal spec so a proposed, interpolated reading can be allowed to stand so long as it passes the strict compiler style/specification contract". Replaces: `not_decidable` for a reading of a class whose abstract value covers the roles it reads.

Files. `uroboros/example_check.py`, `uroboros/codes.py` (Example check: `defeats_default`, after `not_decidable`), `tests/test_example_check.py`, `tests/test_codes.py` (the count 132 to 133), the code table of this document. Depends on. Units 6, 7 and 8. Tier Sonnet.

Frozen interface additions.

```
check(...)  # unchanged signature; Finding.code may now be defeats_default; Finding.deciding holds the defaults' ids for it
lift(examples, brief, premises, ceiling) -> tuple[Obligation, ...]
    # the point premises of unit 11's rule 4, known, authority brief, provenance the example's lines
```

Rules.

1. A history example whose calls are of one class with a known abstract value is decided by `simulate` over the readings (as known, with `frame_default.defaults(brief, readings)` added), the calls being the example's, its literals the arguments. At each step with a stated outcome, the stated value (a return) or class (a raise) is compared with the step's allowed outcomes: not among them is **refuted**; among them but not the only one is **allowed**; the only one **entailed**.
2. The verdicts: every step entailed or allowed is `consistent`; a refuted step whose minimal deciding ids hold no frame default is `contradicts_example`, naming the example's lines, as for a function; a refuted step whose deciding ids hold one or more frame defaults is `defeats_default` with those ids, and the default is suspended (`frame_default.settle`, origin `example`) and the check is run again over the readings without it, which is then `consistent`, `contradicts_example` or `defeats_default` of another default; `bounded` and `unsupported_query` as for a single call; `not_decidable` only for a reading that reads a role outside the abstract value (an event role) or a class with no known abstract value, and an expression obligation of a method that reads only its parameters and result is evaluated as it is today.
3. A step whose before-state is open (the trace was not `complete`) is `allowed` for the stated outcome, and the check says `consistent` with the detail "state open after <call>"; it is never `contradicts_example`.
4. `lift` (M-S10). For each step of an example with a stated outcome whose before-state the *floor* model determines (a trace through readings that are known, with no default used: `rests_on == ()` for every step so far), one `Obligation`: required, scoped to the method, applicability `and` of `eq(Role p, literal)` for each parameter and `eq(before.r, state value)` for each role, body `eq(result, value)` for a return or `eq(result, raises(E))` for a raise, status `known`, authority `brief`, provenance the lines of the example. It is a solver premise, DOF⁺ by authority; a step the floor does not determine is not lifted and its example stays a test.

Tests that must fail before the unit exists (`Store`, `known` readings `C`, `P`, `G`, `D`, `S` unless named; example blocks as doctest):

| Case | Expected |
|---|---|
| `s = Store(); s.put("a", 1); s.get("a")` expecting `1` | `consistent`; the model decided it, no `not_decidable` |
| the same expecting `2` | `contradicts_example`, naming the lines (deciding holds `P`, `G`, no default) |
| `s = Store(); s.put("a", 1); s.size()` expecting `1`, with readings `C`, `P`, `S` | `consistent` |
| `s = Store(); s.put("a", 1); s.drop("a"); s.size()` expecting `1`, readings `C`, `P`, `S`, and no sentence for `drop` | `defeats_default`, deciding `("frame:m.Store.drop:values",)`; the default suspended; the finding does not block the unit |
| the same, with `D` among the readings | `contradicts_example` (the readings force the other outcome) |
| `s = Store(); s.get("a")` expecting `KeyError`, with `G` only | `consistent` (allowed: `getitem` Undefined, the result open) |
| `s = Store(); s.drop("a"); s.size()` expecting `0`, with `D` | `consistent`, detail "state open after drop" |
| a reading of a class with no abstract value | `not_decidable`, as before |
| `lift` of the first example | one premise, the `get` step: scoped to `get`, applicability `and(eq(key, "a"), eq(before.values, {"a": 1}))`, body `eq(result, 1)` |
| `lift` of the `size` example above, with no sentence for `drop` | the `size` step is not lifted: its before-state used the default of `drop`; the example stays a test |
| `lift`, then a teacher's answer `get("a")` is `2` at that state | the partition has a collision at that state; the repair question names the example's lines (Phase 2S, `yield_on_region` with "the example yields") |
| the count of `tests/test_codes.py` | 133 |

#### 2M unit 12: `state_tests.py`, a state probe as a test and as a question

Purpose. Design item 10: the enrolled test of a state probe is a history the model predicts, which the observer runs through the public calls of the class; the question of an open state region shows the same history for each reading. Replaces: nothing.

Files. `uroboros/state_tests.py`, `uroboros/next_move.py` (test enrolment from the plan's cover derives a history for a probe of kind `state`), `uroboros/questions.py` (the probe kinds at lines 91 and 407 gain `state`), `tests/test_state_tests.py`, `tests/test_next_move.py`, `tests/test_questions.py`. Depends on. Units 8 and 9. Tier Sonnet.

Frozen interface (pure).

```
derive(brief, premises, path_of_class, probe, rivals, ceiling) -> Derived
    # Derived(history_obligation, probe, unobserved): the HistoryObligation the observer runs (probe.kind "history", unit ("history", id)) and the rivals no observation separates (ids)
```

Rules (M-S7).

1. The history is the constructor's call, the witness calls of the probe's node, the call under test, and the observation calls: for each role of the abstract value whose after-state is pinned, an observer method of it (unit 8's `observers`) with arguments from the planner's domain, chosen as the smallest set such that, for each pending rival of the unit, some observation call has a different predicted result under the target and under the rival (a minimum cover, as σ is, within the ceiling). A rival no observation call separates is in `unobserved`.
2. The expectations are the model's: a `return` expectation at the call under test when its result is pinned, a `raise` expectation when a raise is pinned, and a `return` expectation at each observation call with its predicted result. No expectation is stated where the model does not pin.
3. `status` is the weakest of the deciding premises of the probe's outcome and of the witness's steps; `provenance` is that of the first of them in id order (`("frame_default", None)` when the weakest is a default). The id is `state:<method path joined by ".">:<sha256 of probe_key, first 12 hex digits>`.
4. A question over a state region (`questions.py`) shows, for each reading, the derived history and the reading's predicted outcome, as for a history unit; its wording of the state is `restatement.words` of the roles at `before` and `after`.

Tests that must fail before the unit exists (`Store`):

| Case | Expected |
|---|---|
| probe `put("a", 1)` at `{}`, rival "stores nothing" | calls: construct, `put("a", 1)`, `get("a")`; expectations: `get` returns 1 |
| the same with observers `get` and `size` and a rival that stores under another key | the observation set is the smaller set that separates both rivals |
| a role no observer reads | `unobserved` holds the rival ids; the history has no observation call for it |
| a probe through a witness of two calls | the calls are in order; the `e` names match the probe's events |
| a default among the deciding premises | `status == "interpolated"` and `provenance.authority == "frame_default"` |
| `derive` twice | equal |
| `next_move`'s enrolment of a `state` probe | a `Test` with the derived history and a `history` probe |
| the question over an open state region | one derived history per reading with each reading's predicted outcome |

#### 2M unit 13: `op_effects.py`, the effects family over effect obligations

Purpose. Design item 11: each operator of the effects family keeps its meaning and has a realization over effect obligations, as terms. SEMANTIC_OPERATORS.md, Realization over state, is the table. Replaces: "all five, on an Obligation: inapplicable" and the unsupported rows of `effect_target` and `return_phase`, for an obligation that reads a state role (the Realization table's rows stay, with a note). `reorder_effect` is unchanged: a rewrite of histories only.

Files. `uroboros/op_effects.py`, `uroboros/operators.py` (`Context`, `Operator.contextual`), `uroboros/rivals.py` (`generate` gives a contextual operator the `Context`: the obligations it was given and the brief), `tests/test_op_effects.py`, `docs/SEMANTIC_OPERATORS.md` (the note under the Realization table, if unit 0 did not write it). Depends on. Units 1, 2 and 5. Tier Sonnet.

Rules. (The lead's decision, 2026-12-08: an operator over state that needs the unit's other obligations or the class's abstract sorts is contextual and is given the `Context`; `effect_on_refusal`, `effect_target` and `return_phase` are, and without a context they are inapplicable.) The sites and variants are those of Realization over state; a variant that cannot be built (a ValueError from the obligation's own validation) is skipped, and a site with no variant is inapplicable with its detail, as in the Realization. The footprint is `later_read` for the effect operators and `return` for `return_phase`.

Tests that must fail before the unit exists (`Store`, `P` and `G` of unit 7):

| Operator and obligation | Expected rivals |
|---|---|
| `drop_effect` on `P` | one: body `eq(after.values, before.values)` |
| `drop_effect` on the frame default, on `after.values == before.values`, and on `after.values == {}` at the constructor | inapplicable (an identity; the constructor has no `before`) |
| `effect_on_refusal` on `P` with a known raise obligation `result == raises(E)` under `lt(value, 0)` | one: `P`'s applicability becomes `not(lt(value, 0))` (`and(A, not(C))` where `A` is not `Lit(True)`) |
| `effect_on_refusal` on `P` with no raise obligation of the method | inapplicable |
| `effect_target` on `P`, where `put` has no other parameter of sort `str` | inapplicable |
| `effect_target` on `D`, in a class with a second map role `other` | one: the effect on `other` in place of `values`; and, where a second `str` parameter exists, one: the key replaced by it |
| `repeat_policy` on `P` | `keep`: `after.values == ifelse(in(key, before.values), before.values, put(before.values, key, value))`; `accumulate`, since `value` is `int`: the value `add(getitem(before.values, key), value)` when the key is present |
| `repeat_policy` on `adjoin` obligation of a set | inapplicable (already idempotent); on `append` of a sequence, `keep` only |
| `return_phase` on a result obligation reading `before.values` where the method also has an effect on `values` | one: `before` read as `after` |
| `return_phase` on `G` (no effect on `values` by the method) | inapplicable |
| `reorder_effect`, `drop_effect` on a history | as before (every existing test) |
| a refuse variant of `repeat_policy` | unsupported, "needs a raise alongside the effect: a second obligation" |

#### 2M unit 14: the third register's mechanism

Purpose. Design item 12: the reader reads a holding sentence into an abstract value, and effect sentences into obligations over `before` and `after`, refusing what it does not read. Mechanism only: the entries are unit 15's. Replaces: nothing.

Revised, the lead's decisions of 2026-12-08: (1) the labels are `HOLD`, `STORE`, `REMOVE`, `ADJOIN` (a set's adjoin), `INCREMENT` (a counter's increment), `START`, `KEEP`; `ADD` stays arithmetic plus. (2) The declarations' class-level annotations are read (a name in the declarations wins): `brief.py` reads `values: dict[str, int]` as a known abstract value with that role (`dict` a map, `set` a set, `list` a sequence, a bare `int` a counter, any other sort of the language a scalar), authority `person`. (3) The noun phrases over the abstract value are reader grammar, generic over roles, no problem words: built as `uroboros/gse_code_state.py` (a new module, called from `parse_sentence`; the grammar of `gse_code_parse.py`, `gse_code_operators.py` and `gse_code_outcome.py` is unchanged), `uroboros/gse_code.py` (`Reading.values`). (4) A `Reading` gains the abstract values it proposes (`Reading.values`, status `proposed`, the span as provenance); the run keeping them in State until the unit's confirmation, and building a Frame from the known values plus the span's own proposals, are unit 16's; `Frame.state` and `Frame.members` carry what a read needs, and `frame_for(brief, path, registers)` names the registers (the third only when the caller names it). Not built as written: `effect_roles.check` is not applied inside the reader (it needs a Brief and a known value; the proposed roles are not known): the same rules (every read a role of the value at before or after, the sorts of the two sides of an eq) are those the mechanism applies as it builds, and the confirmation applies `check`. The refusal names used beyond the spec's: `no_outcome` (a sentence that needs a role the class does not name), `unread_token` (a noun that is no parameter), `role_ambiguous` (a WHY of the claims layer from this unit). The spec's list follows.

Files. `uroboros/gse_code_lexicon.py` (`REGISTERS` gains `third`; `LABELS` gain `HOLD`, `STORE`, `REMOVE`, `ADD`, `START`, `KEEP`; `ROLES` gain `state_verb`, `holder`, `initially`), `uroboros/gse_code_tokens.py` (`Frame` carries the abstract value's roles), `uroboros/gse_code_sentence.py`, `uroboros/gse_code_claims.py` (a state claim: one or several obligations, or an abstract value), `uroboros/gse_code_emit.py` (`Emitted.values`, the abstract values read), their tests, `tests/gse_code_fixtures.py` (`FIXTURE_ENTRIES_THIRD`, `fixture_lexicon_third()`). Depends on. Units 1 and 5. Tier Sonnet. The naming rule is design item 1 (Q1, decided): the unit takes the role a sentence acts on from the frame's roles; `role_ambiguous` only for two holdings sharing a noun or two parameters of the key's sort.

Rules.

1. A verb of effect (label `STORE`, `REMOVE`, `ADD`, `START`, `KEEP`) builds an obligation over the frame's state roles with the operator of the verb: `STORE` is `put` for a map and `append` for a sequence; `ADD` is `adjoin` for a set and `add` for a counter; `REMOVE` is `delete` for a map or a set and `tail` for a sequence; `START` is the constructor's `after.r == <value>`; `KEEP` is `after.r == before.r` for each role the sentence names (or every role for "anything"). A selector sentence is an ordinary result obligation reading `before.r`. A role of a sort the verb does not take is refused (`type_mismatch`).
2. A sentence whose verb or noun is not in the third register's entries is refused, never partly read, as in the first two registers; `non_bearing` and `unresolved` are as they are. A pointwise form is not emitted (Q2).
3. The obligations are `proposed`, scoped to the method (to the constructor unit for `START`), provenance the span; an abstract value is `proposed` with the span and its unit's confirmation promotes it. `effect_roles.check` is applied to every state obligation emitted and a refusal is the claim's refusal.
4. The registers a lexicon is read in are named by the caller; the first and second register's behaviour is unchanged, and a sentence they refuse (`starts`, `removes`, `stores`, `does not change anything` are "not read in this build" in 2R) stays refused unless the third register is named.

Tests that must fail before the unit exists (fixture lexicon third; `Store`):

| Text | Expected |
|---|---|
| `put stores the value under the key.` (frame `put`) | one obligation: required, `eq(after.values, put(before.values, key, value))` |
| `drop removes the key.` (frame `drop`) | `eq(after.values, delete(before.values, key))` |
| `A Store starts empty.` (the class) | the constructor unit's obligation `eq(after.values, {})` |
| `size does not change anything.` (frame `size`) | `eq(after.values, before.values)`, required, known after confirmation |
| `get returns the value stored under the key.` | `eq(result, getitem(before.values, key))` |
| two holding sentences with the same noun | refused `role_ambiguous` |
| `A Store holds values under keys.` | an abstract value with the map role `values`, key sort and value sort from the parameters of that sort |
| `drop removes a key.` | the key is `drop`'s parameter of the map's key sort; two such parameters refuse `role_ambiguous` |
| a class-header annotation `values: dict[str, int]` and a holding sentence with another noun | the annotation's name and sorts (the person's authority) |
| a sentence that needs a role, in a class with no named holding | refused, a question (the intent residual) |
| `put stores the value under the key.` read with the first two registers | refused `unread_token`, as before |
| `put stores a thing under the key.` (`thing` is no parameter) | refused, never partly read |
| the `Tally` and `Line` frames: `add adds n to the count.`; `push appends the item to the line.`; `pop removes the first item.` | `eq(after.count, add(before.count, n))`; `eq(after.waiting, append(before.waiting, item))`; `eq(after.waiting, tail(before.waiting))` |
| every first and second register test | unchanged |

#### 2M unit 15: the third register's entries

Purpose. The entries the third register ships with, in unit 7 of Phase 2C's format, each with its test that reads a sentence through the reader; role-neutral, with no word of any problem. Replaces: the "not read in this build" notes of 2R unit 9 for the forms it enters.

Grammar follow-up (the lead's decisions, 2026-12-08, from the gaps of the entries): "adds" is one entry, read by the abstract sort of the role (an adjoin on a set role, an increment on a counter role; no "adjoins" entry); membership predicates over a role ("is stored", "is present", "is in": `in`; "is absent", "is not stored", "is not present", "is not in": `not_in`; labels `MEMBER` and `ABSENT`, role `membership`) are a sentence's applicability over a map's keys or a set's members, and with one `<callable> raises <EXCEPTION>` is read; "the number of <role's items>" (role `quantity`) is `len` of the role. Not entered, left for the held-out evaluation to measure: "by", "changes nothing", "leaves ... unchanged", "without removing it".

Files. `uroboros/gse_code_seed_third.py` (`ENTRIES`), `uroboros/gse_code_seed.py` (`ENTRIES` is the first, second and third registers' entries; the root re-pinned on purpose), `tests/test_gse_code_seed_third.py`, `tests/test_gse_code_seed.py`. Depends on. Unit 14. Tier Haiku. The lead reads the entries (a worker does not judge its own unit).

Entries (all `register="third"`, sources `curated:<role>`; the forms are the spec's drafts, for the lead to read and the held-out evaluation to keep or revert):

| Forms | Role | Operator |
|---|---|---|
| holds, contains | holder | HOLD |
| stores, puts, records | state_verb | STORE |
| removes, deletes, drops (as a verb after a method name) | state_verb | REMOVE |
| adds, appends | state_verb | ADD |
| starts empty, is created empty | initially | START |
| does not change anything, changes nothing, leaves ... unchanged | state_verb | KEEP |
| without removing it | state_verb | KEEP |
| under, by (the key link of a map) | noun | None |
| is stored, is not stored, is present, is absent | comparator | `in`, `not_in` over the abstract value |
| the number of | noun | `len` |

Rules. 1. `tests/test_gse_code_seed_third.py` holds `ENTRY_TESTS` (each form to one sentence, its frame and the obligation terms), with the structural test of 2R unit 9. 2. `starts`, `removes`, `stores` and `does not change anything` leave the not-entered list of `tests/test_gse_code_seed_second.py` only under the third register, and stay refused under the first two. 3. The root of `seed()` is pinned. 4. A verb that is also a method name of the frame (`drop`, `put`) is read as a verb only after a subject that names a method, and a refusal otherwise.

Tests that must fail before the unit exists: a row per form as in unit 14's table, on `Store`, `Tally` and `Line`; each not-entered form refused under the first two registers; a control "A Store holds many things." (no role, no sort) refused; the root equals the pinned constant.

#### 2M unit 16: the abstract value, the defaults and the floor, carried through the run

Purpose. Design items 6 to 9: the run holds the abstract values and the defaults, the restatement leaves a default out, the question asks the suspended roles, and the report and the episode tell the floor from the default. Replaces: nothing.

Files. `uroboros/state.py` (the abstract values, the defaults, the suspensions), `uroboros/run.py` (the third register's abstract values go to `Brief.abstract` after their unit confirms; the defaults are recomputed whenever the known set changes), `uroboros/next_move.py` (an open region over a state is the question; `unobserved` and `unreached` are residuals), `uroboros/report.py`, `uroboros/episode.py`, `uroboros/cli.py`, their tests. Depends on. Units 6, 10, 11, 12 and 14. Tier Sonnet.

Built as the lead's decisions of 2026-12-08 read it: the third register is named in the real instruments (`cli.THIRD_REGISTERS`, `Instruments.registers`, `read_span(registers=)`); a span's own holding sentences give its other sentences their roles (`gse_code.read` reads a class span twice, `Frame.proposed`); the unit's restatement renders its abstract values, known or proposed, the same whatever their status (`restate(..., values_of_unit)`, `state.values_of_unit`, `state.restated`), so that the unit's confirmation promotes a proposed value (`run._promote`) with no change of digest; the defaults, the suspensions (`defeats_default` findings kept as Confirmations), the defaults in force, the ending and the unobserved effects are pure functions of the State (`state.default_obligations`, `suspensions`, `defaults_in_force`, `ending_of`, `unobserved`), State itself having no new field (a test pins that every field is set by the caller); the report carries the state facts (floor, defaults with the tests that check them, suspended, unobserved, unreached, bounded, no abstract value) and the outcome `delivered_on_defaults`; the episode encodes each region's `rests_on` and `suspended` (Region's fields) and, in the run facts, the defaults in force and the suspended ones; `cli.py` ends `delivered_on_defaults` with exit 0 where a default is in force. Follow-up (the lead's decisions, 2026-12-08): a span's Frame is the known abstract values plus every value the same unit's other spans propose (`run._with_proposals`; the unit's confirmation confirms them together, so a holding sentence and a method sentence in separate spans no longer deadlock the unit's gate; a span that proposes a value awaits its unit's confirmation as one with a proposed obligation does, and a unit that only holds is due); an effect stated with known authority that no observer method reads blocks `deliver` and is named in the hand-back (`next_move._delivery_blockers`, `state.unobserved(known_only=True)`), a default-covered role never does. The question for a suspended role is the existing one over an open state region (unit 12). The spans whose deterministic reading proposes a value are read first (`run._proposers_first`), so a method sentence before its holding sentence reads, and a class with a known value gains the roles other spans propose alongside it (`run._with_proposals`; the lead's decisions, 2026-12-08).

Rules.

1. **The restatement does not render a default.** It is no reading of the brief; the confirmer would dissent "addition". The restatement renders the abstract value and each effect obligation (known or proposed), nothing with authority `frame_default`.
2. **The report** (design items 7 and 8) carries, in this order, with the existing quantities unchanged: `floor: <n> regions warranted by known premises; <m> rest on frame defaults`; for each default in force, `frame default <id>: standing, checked by <k> tests`; for each suspended one, `frame default <id>: suspended by <defeaters>`; for each effect with no observer, `unobserved: <method> changes <role>; no observer method reads it`; for each unreached step, `state: <method> at <state> leaves the next state undecided; states beyond it are not reached`; the `bounded` count with the states in it. A delivery that rests on at least one default in force is `delivered_on_defaults` (rule 5) and names every default it rests on, with the tests that checked it (Communicating Determinism §9, item 4), and `report.py` never writes a default as known, or the absence of one as an empty list (item 5): a unit with no abstract value says so.
3. **The episode** encodes, for each region, `rests_on` and `suspended`, the defaults and suspensions of the state, and the run's ending, `delivered` or `delivered_on_defaults`, so that a learner reads the floor and the default as classes.
4. **The move.** `next_move` is unchanged in its table: a region `open` over a state is `ask` by κ, and a suspended default whose role is open where a rival differs is that question; a `collision` is the repair question (Phase 2S); `unobserved` is a residual that blocks `deliver` only when the person's brief states the effect with `known` authority and no test can check it, otherwise it is named.
5. **Delivery stands** on a candidate that passes every enrolled test, the compiler, the form banks and Detective, as for any candidate. **`delivered_on_defaults`** (the lead's decision, 2026-12-08, after Communicating Determinism §4 and §5: an exit that names what it rests on, and two states that differ in remedy do not share a signifier): when at least one frame default is in force for the delivered unit set (not suspended), the run ends with `delivered_on_defaults`, exit 0, a recorded ending distinct from `delivered`, and the report and the episode name each default it rests on with the tests that checked it; when none is in force (every role is the sentences'), the ending is `delivered`. `cli.py`'s exit-code text gains the ending ("0 delivered, or delivered on defaults"). Nothing here makes a default known.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| a run of the `Store` frame with readings for `put`, `get`, `drop` and none for `size` | the restatement has no line of `frame_default`; the report names `frame:m.Store.size:values` as standing |
| a run where an example defeats a default | the report names it suspended with the example's lines; the question for the role is asked |
| `report` of a unit with no abstract value | "no abstract value" and no floor line |
| `episode` of a region over a state probe | `rests_on` and `suspended` encoded |
| a delivery resting on a default | the ending `delivered_on_defaults`, exit 0; each default named in the report and the episode with its test count; `known` never written for it |
| a delivery with every role constrained by a sentence | the ending `delivered` |
| an effect with no observer | the `unobserved` line; `deliver` is not blocked for a default-covered role |
| every first-register and function run | byte-for-byte unchanged |

#### 2M unit 17: the documents

Purpose. The rows of this phase and the rules that changed, in the documents that state them.

Files. `docs/BUILD_SPEC.md` (the module rows of Phase 2M marked `built`; the code table's three rows; the Order and Tiers lines; unit 0's `written` replaced by the lead's decision; the results of the held-out evaluation, counts and decisions), `docs/SEMANTIC_COMPUTER.md`, `docs/INTENT_LANGUAGE.md`, `docs/SEMANTIC_OPERATORS.md` (the sentences that say "Phase 2M" in the future). `docs/rulings.md` and `docs/SESSION_USER_PROMPTS.md` are never touched by a worker. Depends on. Unit 16. Tier Haiku.

Tests. None of its own; `tests/test_codes.py` and the documents' consistency checks pass unchanged.

#### 2M unit 18: the acceptance of the phase

Purpose. Show, deterministically and through `cli.main` as `tests/test_contract_acceptance.py` does, that a class brief is read into an abstract value and effects with no model, that the default is interpolated and named, that a contradicting example defeats it, that a history example is decided with no `not_decidable`, and that the partition reports regions per state. Prompt 246: "Show that changing the contract changes what it derives, tests, and repairs on an unseen variation".

Files. `tests/test_state_acceptance.py`. Depends on. Units 13, 15, 16 and 17. Tier Sonnet. The 4B's readings, clauses, the per-span reviewer, the confirmer and the writer are scripted and fail the test if called when they should not be; the lexicon is the real seed; everything else is real.

See Acceptance of Phase 2M.

Decision of 2026-12-08 (the lead's), from the acceptance: at a state probe the state before the call is part of the probe's input, so `op_repair` and `obligations.collision_region` read `before.<role>` as they read an argument, a collision at a lifted step builds its region and its repair rivals, and the repair question over a state probe shows the history derived for it with each reading worded as a state outcome (`questions.repair_question(..., ceiling)`); check 6 passes.

Decision of 2026-12-08 (the lead's), from the acceptance: a suspended default leaves its role open at the floor. The run keeps a defeated default as an obligation with sign `open` (`run._suspended_defaults`), which no premise reads, which `frame_default.defaults` leaves out of the recomputed defaults (as it does a rival made of it), and which the operators and the backstop take as a target: `op_point.point_rivals(..., ceiling)` gives it, at each state probe of its method, one rival for each candidate outcome of its role (the role's named values there, the value the default kept excepted); the separator plans them, the region is open where one differs, and the question is asked with the derived history. No new move. Check 3 passes in both parts.

#### Acceptance of Phase 2M

1. **A fresh class brief is read with no model.** A brief of a class (not from the corpus) with a holding sentence, a constructor sentence, three effect sentences, a selector sentence and one example is read by the first three rungs' first rung alone: `code_reader` `read` for each span; no `clauses`, `reader.propose` or `review.review` call; the abstract value and the obligations are the intended terms; the restatement renders each in words and renders no default.
2. **The frame default is interpolated and named.** On that brief, a method with no sentence has a default `frame:<path>:<role>` in force: the report names it standing with the tests that checked it and the floor line separates it from what rests on known premises only; the delivered module is the one the default and the sentences allow; the run ends `delivered_on_defaults` (exit 0) and names each default; the default is never known in the record or the episode.
3. **A contradicting example defeats it.** An example block that contradicts a default (a method the brief says nothing of changes the state) gives `defeats_default`; the default is suspended and reported with the example's lines; the unit is confirmed; the role is open where a rival differs and the run asks the question, with the derived history for each reading.
4. **A history example is decided by the model.** The example of check 1 is `consistent` with no `not_decidable`; the same example altered to expect another result is `contradicts_example` naming its lines, and the span goes down the ladder as before.
5. **The partition reports per-state regions.** The record holds, for the class, a region per (reachable state, arguments) up to the ceiling, with `rests_on`, the counts by class, and the `bounded` count; the report says the `bounded` count includes the states cut.
6. **A teacher's answer against a lifted example is a repair question.** An answer that contradicts an example step the floor determines (lifted, unit 11) is a collision at that state and is asked as the repair question of Phase 2S, naming the example's lines (the brief's check "a collision between an effect sentence and an example is asked as a repair question" is read as this; Q7); a sentence that contradicts an example is `contradicts_example`, as it is for a function.
7. **Changing the contract changes what is derived, tested and repaired.** Two briefs differing in one effect verb ("removes" against "adds" for the same method): the obligations, the restatement, the planned state tests and the derived histories differ in that clause only.
8. **An effect no observer reads is named.** A class whose mutator changes a role no method reads reports `unobserved` for it, and no test is enrolled for that effect.
9. **Procedure, not a gate (the lead).** (a) The held-out evaluation above. (b) The corpus re-measure above. (c) Determinism of the defaults, the model and the derived tests is a test, not procedure.
10. **Nothing downstream changes.** `tests/test_acceptance.py`, `tests/test_contract_acceptance.py`, `tests/test_two_sign_acceptance.py` and `tests/test_reader_register_acceptance.py` pass; every function run is byte-for-byte unchanged; the code table's count is 133.

### Phase 2L: reading as closure

Between Phase 2M and Phase 2K (2K builds from whatever premises closure yields). It replaces how a span of the brief becomes obligations: the ladder of three rungs (the deterministic reader, the 4B's clauses, the 4B's formula proposal), each refusing a span whole and each reading made `known` by the unit's confirmer, becomes one closure over a typed neighborhood of candidate readings, in which every source narrows only through its own column and the 4B only proposes. Its units are built on the working core, in the order below, by the rules of the build above. Nothing in it is a recognizer of a problem or of a problem shape (AGENTS.md): the neighborhood is built from the language's own constructors, the lexicon's labels, the declarations and the span's tokens.

Rohan, 2026-12-09, on the lead's account of the issue (reading built as parse-or-refuse, which voids a sentence on one unread word; a 4B confirmer deciding status; examples used only as pass/fail checks) and on the lead's proposal of reading as typed closure over an enumerated neighborhood of candidate readings: "Spec it out fully so a bunch of haiku agents can build it with a workflow, let's see if it recorvers the actual intended build properly". He pointed to the two papers that state the intended design: `STORY_OF_STORIES.md` (§§1 to 3, 5, 6, 7, 11, 12: a text is a countable neighborhood of lawful readings, H(N) = log2 of the survivors, a constraint removes candidates, and a statement is ruled yes, no or not ruled, where "not ruled" contributes nothing and is never counted as a no) and `THE_REGULATORS_MODEL.md` (§3.4 to 3.6, 4.4, 6.1 to 6.4: "only a signal independent of the memory can teach it", provenance decides and never the label; typed closure, "silence never narrows", "Closure intersects domains to a fixed point independently of relation order", "An empty domain is a named conflict with the causes that removed its values; nothing is selected by agreement or vote", "Duplicate representations do not establish independent support"; the four honest endings, a ranked set, the next question, a certified nothing, an abstention). Standing rulings it acts on. 2026-12-05: "anything that the small agent does should be checked. LLMs are agents of hallucination and fluid proposal/generation, not statements of truth. What they propose needs to be checked to ensure it does not violate a requirement that has been established". 2026-12-04: "GSE is the intended *final* reader ... If not, the workarround was for the small model to propose and have that be checked against the spec". 2026-12-08: the frame default, "a proposed, interpolated reading can be allowed to stand so long as it passes the strict compiler style/specification contract". Prompt 284: "ONE loop". AGENTS.md: no recognizers, no source used outside its own column, no score shown to the writer.

Sources read for the design (not ported): TrialLedger's Theory of the Case, Reasoning and epistemic standing, and `TrialLedger/layer2/coherence.py` (`close`, `narrow_by_evidence`, `resolve`: known, interpolated and each proposal on its own; `domain_state`: resolved, conflict, unresolved, unnarrowed); SquishOS `close_nodes` (a premise applies by its own needs against the frozen snapshot of the round and never because of another node's closed state, so every ordering of the premises gives one answer; premises of one node and one identity count once; a node's status is the weakest status of the premises applied; the codes `coh_conflict`, `coh_resolved`, `coh_unnarrowed`, `coh_unresolved`) and its `place` endings (`placed`, `certified_none`, `abstain`); Homeostat's `eliminate_two_sign` (the check for a certified bottom precedes the check for a resolved answer; a plural residue is `ask` if a probe discriminates and `abstain` otherwise). The Regulator's Model records that TrialLedger's own guard, under which a relation applies only while another domain is non-empty, can make removals order-dependent in a conflicting case; this phase takes `close_nodes`' rule and not that guard (L-S6).

#### What the built system does, and what this phase changes

- The deterministic reader (`gse_code*.py`) reads a span whole or refuses it whole: `gse_code_claims` makes one `unread_token` claim over each run of tokens no claim holds, and `emit` returns `refused` if any claim is unresolved. One unread word voids the sentence. A real example: with `Pantry.add(self, name: str, amount: int)` and a class holding `quantities: dict[str, int]`, "add stores the amount under the item name." tokenizes as `add` FUNCTION, `stores` WORD (the lexicon's STORE entry, third register), `the` WORD, `amount` INPUT, `under` WORD, `the` WORD, `item` WORD (no entry), `name` INPUT, and `gse_code.read` refuses it `unparsed`, though only `item` is unread. (Checked 2026-12-09 by running the tokenizer and the reader.)
- A refused span goes to the 4B's clauses, then to the 4B's formula proposal; the per-span reviewer (a second 4B call) judges the formula proposal and the reader's abstentions; then the unit's confirmer (a third 4B call) makes the unit's proposed readings `known` by confirming a restatement (INTENT_LANGUAGE rule 2; the status table of Phase 2C). So a 4B decides status: the guard "only a signal independent of the memory can teach it" is not kept, and the 4B and the 4B's reviewer are one model family (the spec says so already: "Calls to the same model family can share a misreading").
- A worked example is a strict check only (`example_check`): it refuses a reading that contradicts it (`contradicts_example`) and sends the span a rung down. It never says what the sentence leaves unsaid.

What this phase does. A span is read as a **closure**: a finite neighborhood of candidate readings per site, narrowed to a fixed point by premises each in its own column, ending in one of four endings (resolved, ask, certified nothing, abstain). The 4B proposes candidates and ranks them and nothing else. Known comes only from sources independent of the 4B. The ladder, the per-span reviewer and the abstention check are retired. The example-conflict, the question and the collision paths of Phases 2S and 2M are reused as they are.

#### The frames of this phase's tables

`Pantry` (the lead's worked example): `class Pantry` with the declared abstract value `quantities`, a map from `str` to `int` (a class-header annotation `quantities: dict[str, int]`, so `brief.declared_abstract` reads it, known, the person's declaration); `def __init__(self) -> None`; `def add(self, name: str, amount: int) -> None`; `def count(self, name: str) -> int`. `Ledger` (two str parameters): `class Ledger` with `entries: dict[str, int]`; `def __init__(self) -> None`; `def add(self, name: str, label: str, amount: int) -> None`; `def count(self, name: str) -> int`. `clamp`: `def clamp(value: int, low: int, high: int) -> int`. `before.r` is `AtEvent("r", "before")`, `after.r` is `AtEvent("r", "after")`, and a term is written as in Phase 2C's tables; the state terms are Phase 2M's: the Pantry's reading is `eq(after.quantities, put(before.quantities, name, amount))`, written `after.quantities == put(before.quantities, name, amount)` (the lead's draft wrote `before.quantities | {name: amount}`; `|` is not in `terms.OPS` and is not added: `put` is the term).

Sentences of the tables, tokenized with the real tokenizer (2026-12-09): **P1** "add stores the amount under the item name." (`item` unread; `name` is an INPUT token); **P2** "add stores the amount under the item key." (`item` and `key` unread; no INPUT token names the key); **L1** the same words as P2, read in `Ledger` (`name` and `label` are parameters, neither named: the key is unruled by any token); **L2** "add stores the amount under the item label." read in `Ledger` (`label` is an INPUT token there); **C1** "count returns the amount stored under the name." (read whole by the built third register: `result == getitem(before.entries, name)`); **S1** "Ledger starts empty." (read whole: `after.entries == {}` on the constructor). A note for the lead, which is a finding and not a decision: in the lead's draft "item name" was unread so the key was unruled; with the real tokenizer `name` is an INPUT token, so in P1 the key is also ruled by the mention of `name` (L-S9, coordinate `mentions`), not only by its sort. P2 and L1 are the sentences in which the key is unruled by any token; P2 is resolved by sort alone and L1 asks.

#### The design of Phase 2L

Everything in this list is the lead's decision from Rohan's words and the papers above, unless it is marked "the spec's" (collected below, The spec's decisions, for the lead to confirm). Each can be overruled by a ruling.

1. **A span is a set of sites, each decided by closure, never refused whole.** A **site** is one thing a span states: one outcome the span's tokens anchor (a store, a return, a raise ...), or the whole sentence when it anchors none. A **candidate** is one reading of a site: one obligation, or the distinguished reading `NONE`, "this statement states no requirement on the code". The **neighborhood** of a site is its finite set of candidates, bounded by the machine's ceiling with a named `bounded`. Nothing is voided by an unread word: an unread token rules nothing (STORY_OF_STORIES §3, Figure 2: "A story that says nothing there contributes nothing, and is not counted as a no"; TrialLedger: "silence never narrows").
2. **The coordinates of a reading** (the dimensions a candidate is ruled on): eleven, each a function of an obligation to a finite set of atoms (unit 1). A source may rule one coordinate yes (the candidate has the atoms), in (it has one of them) or no (it has none of them), or leave it unruled; this is the ternary of the Story of Stories, per coordinate.
3. **The neighborhood is generated wide, deterministically, from the span, the declarations and the language, and never from a list of problems** (unit 7): the span's recognised tokens anchor outcome shapes (the lexicon's labels); an outcome or a condition clause that the first and second registers' parsers read is ruled by that reading and is the one seed, and one they do not read is seeded wide (comparisons of each role with each other role and literal, membership over the state roles, connectives only as the span's tokens say); each shape's open slots are filled with every role of the frame, every state role at `before` or `after` as its shape says, and every literal of the span, regardless of sort (so that the declarations remove what they remove, with a cause); the operator registry's rivals of a seed (the families named in `RING_FAMILIES`) join, as a generator of rivals around any candidate; `NONE` is always in; the 4B's proposals join (item 7). Where the reader reads a sentence whole, its reading is a seed too and a premise (item 4).
4. **Every source is a typed premise in its own column** (the source table below). The deterministic reader's rulings: its complete reading, and the partial rulings of the tokens it recognises. Sorts and declarations. The brief's examples. The person's answers. Each premise has a **relation kind**, `strict`, `default` or `proposal` (TrialLedger), and a premise removes a candidate only through its own test, with a recorded cause.
5. **Closure** (unit 3). Candidates are removed by premises to a fixed point, independent of order. Every removal is recorded with its premise and cause. Premises of one source and one identity count once. A candidate's status is `known`, `interpolated` or `proposed`, the weakest of its supports (L-S7). At the known level only strict premises remove; at the interpolated level defaults too; a proposal premise is applied on its own and shown apart, never built on.
6. **Four endings per span site** (unit 4): `resolved` (one survivor, status its weakest support), `ask` (several survivors that a probe separates: the existing separator and question machinery, ordered by κ, the survivors shown as peers), `certified_none` (no survivor: a named conflict with the causes, handed to Phase 2S's collision repair where it can be), `abstain` (several survivors nothing separates, or nothing read, or a lone proposal of the 4B: a named residual). The check for `certified_none` comes first, as in Homeostat.
7. **The 4B proposes and ranks; it never narrows, never confirms** (Law 4 of DETERMINISTIC_SICP: statistical components rank, never fence, never emit content; the guard). The 4B's clauses (each read by the deterministic reader) and its formula proposal (checked by the checker) add candidates to a site's neighborhood if absent, with `origins` naming the proposing source, and the rank of a candidate is the number of distinct proposal sources that proposed it (a source never counts twice). A 4B candidate stands or falls on the strict premises like every other, and what it alone supports is `proposed`, never a premise. Rulings read out of the 4B's text are proposal kind and are never strict: provenance decides the kind and never the label (Regulator's Model §4.4), so the deterministic reader's reading of the 4B's clauses yields candidates, never rulings.
8. **The confirmer's role changes** (unit 13). It no longer makes anything known: known comes only from sources independent of the 4B (declarations, deterministic rulings, examples, the person's answers). The confirmer stays as an independent second reader of each decided unit (one call per unit, as built). Its `confirmed` is recorded and changes no status. Its dissent is a **doubt**: it withdraws the standing of the deterministic reader's complete reading at the sites it names and widens their rings; it never removes a candidate and never confirms one. So it can cost the person a question; it can never decide a thing true or false.
9. **The examples tell, and are hypotheses where they only tell** (unit 10; STORY_OF_STORIES §3). As strict premises (unit 8) an example eliminates any candidate that cannot give its stated outcome, per point or per history (the built `example_check`). Across a unit's several point examples, the ternary (agreement, joint absence, contradiction, interactions by the most parsimonious rule) yields **hypotheses**: `proposal`-kind premises, never `known`, applied on their own and used only to order what the strict premises leave. Whether a hypothesis may ever be `interpolated` is a ruling of Rohan's (open question Q2); this phase does not build it.
10. **One loop** (units 14 and 15). The `read` move closes the sites of the spans that need it. The ladder, the per-span reviewer, the abstention check and the reviewer's use of GSE are retired (GSE proper stays, as a proposal source: Q5); the 4B rungs are proposal sources called only where closure without them ends in `silent`, `abstain` or `certified_none`, or where a doubt names the site. The controller's moves, the move table and the episode are unchanged.

**Coverage and what is not in this phase.** The seeds cover eight outcome labels (RETURN, RAISE, STORE, REMOVE, ADJOIN, INCREMENT, START, KEEP) and a condition clause of single comparisons, membership, and pairs joined by the AND or OR the span holds; a BETWEEN or OTHERWISE clause, a complement, a conditional raise whose class is unnamed, and arithmetic of more than one operation are read by the parser or fall to NONE and the 4B (`silent`). The held-out procedure measures it. No new move. No change to the intent language's terms (the state terms of Phase 2M are what the Pantry's reading is made of). No new operator: the neighborhood's ring is the registry's. No fixed grading set: the held-out procedure below is a report, never a target (Rohan: "It's not an engineering "build target", it's a sanity check"). No score shown to the writer.

#### The sources of Phase 2L, each in its own column

| Source | Kind | Can remove (with its recorded cause) | Cannot |
|---|---|---|---|
| Deterministic reader: its complete reading of a site (`ReadRuling`) | strict | every candidate whose coordinates differ from the reading's | anything where the reader read nothing whole; anything once a doubt names the site |
| Deterministic reader: the rulings of the span's recognised tokens (`TokenRuling`) | strict | candidates that lack what a recognised token states | anything for a token it does not recognise: an unread token rules nothing |
| Sorts and declarations (`SortPremise`) | strict | a candidate that is ill-sorted against the declared roles, element sorts, abstract values or callables | which of the well-sorted candidates is meant |
| Examples (`ExamplePremise`, by `example_check`) | strict | a candidate that cannot give an example's stated outcome at its input, or over its calls | what an example does not state; a candidate through a frame default alone (`defeats_default` removes nothing) |
| The person's answers (`AnswerPremise`) | strict | every candidate but the one chosen, with the answer's authority | none |
| The telling hypotheses over a unit's examples (`Hypothesis`) | proposal | nothing: shown on their own, used to order | anything |
| The 4B's clauses and formula proposal | proposal | nothing: they add candidates and rank | anything |
| The confirmer's doubt | proposal | nothing: it withdraws a `ReadRuling`'s standing and widens the ring at the sites it names | confirm; remove |
| The separator planner (`equivalent`) | strict | a survivor that agrees with another on every probe of the declared domain | which survivor is intended |
| The frame default of Phase 2M | default | it is not a closure premise: it is an obligation over the abstract value, as built | it is never promoted |

The relation kinds and what they support: `strict` supports `known`, `default` supports `interpolated`, and `proposal` supports `proposed`. No source of this phase emits a `default` premise (INTENT_LANGUAGE rule 2: "The system never creates one, with one exception: the frame default"); the kind is built and tested on synthetic premises so that a ruling of Rohan's about the example hypotheses (Q2) adds a producer and changes nothing else.

#### The spec's decisions, for the lead to confirm

Needed to make a unit buildable; none is a ruling and none is in the lead's brief. Each can be overruled.

- **L-S1. A site, and its id.** A site is found per span by `reading_neighborhood.sites`: the span is cut into sentences as `gse_code._sentences` cuts it (a span is normally one sentence). If the deterministic reading of the span (the `Reading` the instrument gave, for the callable `gse_code.chosen_callable` names) is `read`, each of its obligations is a site whose candidates include that obligation (`origins` holds `read`). If it is `refused` or `non_bearing`, each *outcome anchor* of the span (a token whose lexicon entry has a label in OUTCOME_LABELS, START and KEEP among them, which are per state role) is a site; a span with no outcome anchor is one site of the whole span. A site's id is `<span id>.k<n>`, n from 1 in text order of its anchor; a candidate's id is `<site id>.c<j>`, j from 1 in ascending order of the candidate's key (L-S2), and `NONE` is `<site id>.c0`. A resolved site's obligations are numbered `<span id>.<n>`, n counting the span's resolved obligations in site order from `number_from`, as the reader numbers them today.
- **L-S2. A candidate's key, and parsimony.** The key is the string `"<sign>|<render_term(applicability)>|<render_term(body)>"` (`proposal_expr.render_term`); `NONE`'s key is the empty string. The **size** of a candidate is the count of nodes of its body plus its applicability (every `Lit`, `Role`, `Var`, `AtEvent` and `Op` is 1 and its children are counted; a `Quant` or `Comp` is 1 plus its parts; `Lit(True)` is 0); `NONE`'s size is 0. **A `HistoryObligation` candidate** (the lead's decision, 2026-12-09): its key is `"<sign>|<calls>|<expects>"`, where `<calls>` is its calls in order, each as `<event>: <call>` joined by `"; "` and `<call>` written as the restatement writes it (`receiver.name(args)`, with `role = ` when it has a result; arguments by `proposal_expr.render_term`), and `<expects>` is its expectations in order, written as the restatement writes them, joined by `"; "`; so the key is the same text the restatement gives the calls and the expected outcome. Its size is the sum of the node counts (as above) of the terms of its arguments (keyword values included) and of its expectations' terms, plus one per call; a `raise` expectation has no term and counts 0. Parsimony orders by (size ascending, key ascending). It is a fixed count, MDL as the Story of Stories names it (§3), and it orders; it never narrows.
- **L-S3. The 11 coordinates** are named in unit 1; their atoms are text; `features_of` is pure.
- **L-S4. NONE is bearing-exempt.** `NONE` has no atoms on any coordinate. It is removed only by a premise that says so, and the premises that do are exactly these: a ruling of unit 5 whose coordinate is in `BEARING = ("channel", "effect", "raises")` and whose polarity is `has` or `in`; a `read_ruling` (NONE differs from every reading); an `answer_premise` for another candidate. No other premise removes it (the sorts, the examples, the other rulings and the hypotheses keep it), so a mention (`mentions`) or an operator ruling never makes a sentence bearing. A lone survivor `NONE` ends `resolved` only if a premise **affirms** it (the reader's `non_bearing` claim: a heading, a type restatement, a declared holding sentence); otherwise it is `silent` (nothing was read and nothing was ruled out: the closed-world move that silence is a no is not made).
- **L-S5. The ring.** `RING_FAMILIES = ("Binding and reference",)`: the registry's `swap_operands` and `substitute_role` (and `rebind_event` for histories) around each seed. A rival of the ring that equals its seed on all eleven coordinates is not a reading-level variant and is dropped (recorded as `not_a_reading`); the families that vary what a sentence's tokens do not name (computation, selection, identity, effects, composition, domain, outcome) stay at the rival layer after the site is resolved, as built. Widening the ring is the doubt's act (unit 13) and the lead's question Q4. The registry's `rivals.generate` skips `proposed` obligations: the ring is asked for each seed taken `known` (as `example_check._as_known` does), and a ring rival is a candidate in its own right with its own status (the premises decide it).
- **L-S6. Order independence is `close_nodes`' rule, and the examples read only the original knowns (approved by Rohan, 2026-12-09, "Approved").** A premise's test reads the candidate and a frozen `Snapshot` and never another candidate's removal. `Snapshot.known` is the **base**: the obligations that the declarations, the deterministic rulings and the person's answers alone decide (every site closed with no premise of source `example` and no hypothesis; the declared abstract values). The example premises read the base and never the knowns that the examples themselves, or a later round, derived, so a removal by an example never depends on another site's result after it and the removals are monotone across rounds. The run closes the sites twice (first without the examples, giving the base; then with them) and repeats the second closure only where an answer arrived; the bound is `1 + total candidates` closures per answer; a site still changing at the bound is `bounded` (never resolved on the last pass).
- **L-S7. Status, exactly.** For a survivor `s` of a closed site: `origin_status(s)` is `known` if `s.origins` holds `read`, `generated` or `ring`, else `proposed` (a candidate only the 4B proposed). `best_removal_status(r)` for a removed candidate `r` is the strongest status among the premises that removed it (`strict` is `known`, `default` is `interpolated`; a `proposal` premise never removes). `status(s)` is `weakest(origin_status(s), every best_removal_status(r) for the removed candidates r)`; a site with one candidate has `origin_status` alone. (This is `close_nodes`' "the weakest status of the premises applied", with the removal each rival needed at its strongest, and the origin cap so that a 4B candidate that no strict premise rules or removes stays `proposed`.)
- **L-S8. A lone proposal is asked, never resolved (approved by Rohan, 2026-12-09, "Approved").** A lone survivor whose origins are all in `("clauses", "formula", "gse", "doubt")` ends `ask` with the code `proposed_only`: "stated by the 4B only". Its obligation is carried `proposed` (never a premise) and the person is asked one yes-or-no question (unit 11, `confirm_question`). A yes enters as `answer_premise(site, n, <that candidate's id>, authority)`, which removes every other candidate and **affirms** the chosen one: an answer-affirmed candidate has `origin_status` `known` (the person's answer is independent of the 4B). A no enters as `answer_premise(..., yes=False)`, which removes only that candidate. Two or more survivors of which any is proposal-only go to `ask` like any plural set. One rule everywhere: the code table, unit 4 and unit 14 say the same.
- **L-S9. Token rulings are exactly the table of unit 5.** An INPUT token rules `mentions` yes for that role (a sentence that names an input requires the reading to use it): a strict ruling of the deterministic reader, flagged in Q1 because it is stronger than the lead's draft assumed.
- **L-S10. The sign is ruled only by a read word (approved by Rohan, 2026-12-09, "Approved").** An unread token rules nothing, so there is no list of sign words and no unread-word exception. The `sign` coordinate is ruled by: a negation entry (role `negation` or `outcome_negation`) outside a condition clause, `forbidden`; a modal entry (role `modal`: must, should, shall, will, always), `required`; the outcome verb's own read entry (RETURN, RAISE, STORE, REMOVE, ADJOIN, INCREMENT, START, KEEP) with neither, `required`, as the reader commits an indicative statement. With none of these the sign is unruled and every sign stays a candidate. The cost, said plainly: an unread "may" beside a read outcome verb does not change the ruling (it is unread), so the held-out category (g) measures it.
- **L-S15. An unread modifier inside a ruled clause makes its rulings defaults (approved by Rohan, 2026-12-09, "Approved").** When the `condition` clause of a site holds a WORD token with no lexicon entry beside a COMPARE, SIGN, MEMBER or ABSENT entry that rules the clause, the clause's `operator` and `binding` rulings (unit 5) are premises of kind `default` and not `strict`: the words as read say one thing, and the unread word might change it ("nearly at least"). Closure then gives the clause as read as the lone survivor of the default level with status `interpolated`, and unit 4 makes that ending `ask`: its peers are the strict-level survivors (the clause as read and its neighbors over the same operands and the other comparators), so the unread word costs a question and is never assumed away. The `mentions` rulings of the clause stay strict. A clause the condition parser reads whole, and an unread word outside both the condition and the outcome clause, make no default.
- **L-S11. The equivalence collapse keeps the strongest origin (approved by Rohan, 2026-12-09, "Approved").** Survivors that the separator planner finds `agreeing` with the first survivor (the lowest key) are removed with the cause `equivalent` (source `separator`, kind strict) and the class they and the first form is **represented** by its member of the strongest origin: a candidate whose origins hold a deterministic origin (`read`, `generated`, `ring`) over one the 4B only proposed; ties by key; the representative takes the union of the class's origins. A 4B candidate therefore never removes a known one. The representative and the remaining survivors are the peers of `ask`.
- **L-S12. Proposal rung economy.** The 4B's clauses are asked for a site only when its closure without the 4B ends `silent`, `abstain` or `certified_none`, or when a doubt names it; its formula proposal, and with it the GSE subprocess, only when the clauses added no candidate that survived. A site that ends `resolved` or `ask` asks the 4B nothing (a proposal cannot narrow, and an `ask` is the person's).
- **L-S13. The unit's confirmer is called once per decided unit at the digest of its restatement**, as `state.units_due` decides today, with the unit's resolved and proposed obligations; its `confirmed` and `abstained` are recorded (`Confirmation`) and change nothing else.
- **L-S14. Codes.** Seven rows of a source `closure` (below); three rows retired (the Independent reviewer's); the count is 137 (133 + 7 - 3): only the Independent reviewer's three rows are retired, because GSE stays as a proposal source (Q5, decided). Phase 2K's counts are rebased by four (K5 makes it 142, K6 143).

#### Open questions, for Rohan

None is open. Q1 to Q7 were put by the spec and decided by the lead on 2026-12-09, each with its source; they stay numbered because the units cite them. Each can be overruled by a ruling.

- **Q1 (decided). A deterministic complete reading and its token rulings are `known`,** with no confirmer: the reader is an independent, rule-derived source, a deterministic function of the brief's words and not a 4B (TrialLedger: "Known is a source fact or a strict conclusion from known premises"). A named input as a strict ruling (L-S9) is part of this decision.
- **Q2 (decided). The example hypotheses stay `proposal` kind, ordering only** (STORY_OF_STORIES §3: the common elements are "a prior and not a conclusion"). No `interpolated` is made (INTENT_LANGUAGE rule 2).
- **Q3 and Q7 (decided). The confirmer is kept as an audit; its dissent can only add a doubt,** which costs a question and never removes or confirms (the guard, THE_REGULATORS_MODEL §4.4). Phase 2C's acceptance check 4 is restated: "a planted addition **from the 4B** is `proposed` and never known" (a candidate only the 4B proposed stays `proposed`, whatever the confirmer says); a dissent from a reading the deterministic reader read whole records a doubt, the status stays, and on a sentence whose own tokens determine the reading it changes nothing.
- **Q4 (decided). The ring is binding-only (L-S5),** widened by a doubt (unit 13).
- **Q5 (decided). GSE stays, as a proposal source** (Rohan: "GSE is the intended *final* reader"): `gse_reader.py` and its three rows stay; GSE produces propositions and no producer maps them to obligations, so `from_gse` gives no candidate until one is specified (unit 9, the lead's decision, 2026-12-09); GSE stays wired as a proposal source; its role as the per-span reviewer's cross-check is retired with the reviewer. The count is 137.
- **Q6 (decided). Every history example is lifted** (unit 12): where the floor model does not determine a step's before-state, the step is lifted by replaying the example's own earlier calls under the admitted reading, so that a `certified_none` caused by a history example reaches the collision repair; this extends Phase 2M's M-S10, which lifted only the steps the floor determined, and a step lifted through a frame default rests on it (`rests_on`).

#### Codes Phase 2L adds

Not yet in The code table. The first unit to need the source adds its rows (unit 2), by the practice of 2C and 2M: after the Frame default rows (which follow Partition), the source name in `codes.SOURCES` and `codes.TABLE`, `SOURCE_NAMES["Closure"] = "closure"` in `tests/test_codes.py`, and the count moved in the same commit. The count is 133 now; unit 2 makes it 140, and unit 15 (which retires the Independent reviewer's three rows) makes it 137. The key is the pair (source, code).

| Source | Code | Remedy | Consumer |
|---|---|---|---|
| Closure | resolved | one survivor: the site is decided; its status is its weakest support, and a `known` or `interpolated` one is a premise | `state.py`, the solver |
| Closure | ask | several survivors that a probe separates: put the highest-κ question to the person, the survivors as peers; the answer is a strict premise | `questions.py`, `ask` |
| Closure | certified_none | no survivor: a named conflict with the causes that removed each candidate; where its causes are a reading and an example, the reading is admitted and Phase 2S's collision repair asks; else hand back naming it | `reading_conflict.py`, `ask`, `hand_back` |
| Closure | abstain | several survivors no probe separates (`no_separator`): the survivors are a named residual; the writer's DOF⁰ where every survivor agrees | `report.py`, `deliver`, `hand_back` |
| Closure | silent | nothing was read and nothing was ruled out: the 4B's clauses and formula proposal are asked for candidates; if none survives, the person is asked to restate | `reading_proposals.py`, `ask` |
| Closure | proposed_only | a lone survivor that only the 4B proposed ("stated by the 4B only"): it stays `proposed`, never a premise; the person is asked one yes-or-no question, and a yes is an answer premise that makes it known | `questions.py`, `ask` |
| Closure | bounded | the neighborhood was cut by the ceiling: not settled, never treated as resolved; carried as a named residual | `report.py`, `deliver`, `hand_back` |

The remedies and consumers of these existing rows change in their text (their keys do not): Deterministic reader `read` ("the obligations are the site's complete reading, a strict premise; the unit's confirmer is a second reader and promotes nothing"), `non_bearing` ("the reader's affirmation that the span states nothing: a premise that affirms NONE"), `refused` ("the span is not refused: its recognised tokens rule, its seeds are generated, and closure decides"); Clauses `proposed` ("each clause goes through the deterministic reader and its obligations join the neighborhood as candidates, proposal kind"), `abstained` ("no candidate is added"), `unattested` ("no candidate is added from this reply; ask again within the reading budget"), `skipped`; Reader `proposed` ("the entry, checked, joins the neighborhood as a candidate, proposal kind"), `abstained` ("no candidate is added"); Proposal checker `admitted` ("the proposal joins the neighborhood as a candidate"), `syntax`, `undeclared_call`, `unsupported_form`, `unlifted`, `type_mismatch` ("no candidate is added from this entry"; the consumer is `reading_proposals.py`); Example check `consistent` ("the candidate stands"), `contradicts_example` ("the candidate is removed, cause: the example's lines"), `bounded` ("the candidate is not removed and the site is `bounded`"), `unsupported_query` (same), `not_decidable` ("the candidate stands; a named residual"), `defeats_default` ("the candidate stands; the default is suspended and reported"); Confirmer `confirmed` ("recorded; changes no status"), `abstained` ("recorded"), `unattested` ("not acted on"), `addition`, `omission`, `contradiction`, `decided_but_open`, `open_but_decided` ("a doubt at the spans the dissent names: the site's complete reading loses its standing and its ring is widened"); Controller `read` ("the sites of the spans that need it are closed; the 4B's clauses and formula proposal are asked only where L-S12 says; the units that are due are audited by the confirmer"); Admission, Solver and the rest unchanged.

#### Held-out evaluation, a procedure of the phase

Not a gate of the build and not a unit: the lead runs it, as Phases 2R and 2M ran theirs ("a sanity check"). A report, never a target; a number is never shown to the writer.

1. **The categories** (names only; the worker sees no entry of the lexicon, no sentence of the corpus, no row of this section): (a) class sentences with a mutator whose noun phrase contains a word the lexicon lacks; (b) the same with two parameters of the key's sort; (c) function sentences with a comparator word the lexicon lacks; (d) sentences stating one thing the lexicon reads and one it does not; (e) controls: sentences that state no requirement (headings, definitions, rationale), written to be read as `NONE`; (f) controls: sentences stating two incompatible things; (g) sentences whose only unread word changes the sign ("never", "may"); (h) conditional sentences with one unread word in the condition clause and the outcome read; (i) conditional sentences with the condition read and one unread word in the outcome; (j) START and KEEP sentences with one unread word; (k) conditional sentences with a connective, with BETWEEN, and with OTHERWISE (outside the seeds: expected to fall to NONE and the 4B).
2. **The set.** A separate worker, which has not read the reader, the lexicon, the corpus or this section, writes N function briefs and N class briefs blind (N fixed by the lead), with for every sentence the obligations it intends, in the canonical notation the lead gives it. The lead reads every pair and strikes one whose intended obligations do not say what it says.
3. **Measures**, per category: (i) the fraction of sites `resolved`; (ii) of those, the fraction whose obligation equals the intended one exactly; (iii) the number of controls read as an obligation (it should be 0); (iv) questions asked per sentence and the fraction of those that the intended reading was among; (v) the fraction of `certified_none`, `abstain`, `silent` and `proposed_only`; (vi) for every resolved site resting on a token ruling of INPUT mention (L-S9), whether the reading is the intended one; (vii) how many sentences the old ladder read that the closure does not resolve, and the reverse.
4. **Keeping.** A coordinate ruling or a shape of unit 7 is kept only if (i) rises and neither (ii) nor (iii) is worse, per entry against the build without it. L-S9 and the ring are kept while (ii) and (iii) hold; a fall is reported to the lead and Rohan, who decide (Q1, Q4). One set serves one decision round; the set is never committed.
5. **The corpus** (`experiments/stress-20261205/MANIFEST.json`) is re-run as a report: the sites by ending, the questions per brief, the spans the old ladder read and the closure reads, before and after. Never a target.
6. The results are recorded in this section, counts and decisions, never the sentences.

#### Modules of Phase 2L

| Module | Concern | Tier | Built |
|---|---|---|---|
| `SEMANTIC_COMPUTER.md`, `INTENT_LANGUAGE.md`, `BUILD_SPEC.md` | 0: the documents | Haiku | built |
| `reading_coordinates.py` | 1: the eleven coordinates and `features_of` | Haiku | built |
| `codes.py` | 2: the Closure source's seven rows (the retirements are unit 15's) | Haiku | built |
| `reading_types.py`, `reading_closure.py` | 3: candidate, premise, removal, closed site; the closure, its causes, its statuses, its order independence | Haiku | built |
| `reading_endings.py` | 4: the four endings and their codes | Haiku | built |
| `reading_rulings.py` | 5: tokens to rulings; a complete reading to a ruling | Haiku | built |
| `gse_code_lexicon.py`, `reading_rulings.py`, `reading_neighborhood.py` | 5a: an ambiguous token rules only what its entries agree on | Sonnet | built |
| `gse_code_state.py`, `gse_code_operators.py` | 6: the builders by slots, behaviour unchanged | Sonnet | built |
| `reading_neighborhood.py` | 7: sites, anchors, shapes, seeds, the ring, `NONE`, the ceiling | Sonnet | built |
| `reading_premises.py` | 8: sorts, the examples, the answers, the affirmations | Haiku | built |
| `reading_proposals.py` | 9: the 4B's clauses and formula proposal as candidates and rank | Haiku | built |
| `reading_tellings.py` | 10: the ternary hypotheses over a unit's examples | Haiku | built |
| `reading_ask.py`, `questions.py` | 11: survivors as peers, the separation, the question, the answer | Sonnet | built |
| `reading_conflict.py`, `example_check.py`, `obligations.py` | 12: a certified nothing handed to the collision repair | Sonnet | built |
| `reading_doubts.py`, `confirm_acts.py` | 13: the confirmer's dissent as a doubt | Haiku | built |
| `state.py`, `next_move.py`, `run.py`, `cli.py`, `record.py`, `episode.py`, `report.py`, `budget.py`, `confirm_acts.py`, the tests and fixtures that build a `State` or `Instruments` | 14: the one loop: closed sites in the state, the rounds, the 4B's proposals, the audit, the answers (one commit, the gate green) | Sonnet | built |
| `review.py`, `budget.py`, `codes.py`, what `grep` finds uncalled, their tests | 15: what is retired | Sonnet | built |
| the documents | 16: these rows and the rules that changed | Haiku | built |
| `tests/test_closure_acceptance.py` | 17: the acceptance of the phase | Sonnet | built |

#### Order of Phase 2L

Unit 0 is written with this section. Units 1, 2 and 6 have no dependency (6 changes no behaviour). Unit 3 needs 1 and 2. Unit 4 needs 3. Unit 5 needs 1 and 3 and the built lexicon. Unit 7 needs 1, 3, 5 and 6. Unit 8 needs 1 and 3 and the built `example_check`. Unit 9 needs 3, 4 and 7. Unit 10 needs 1 and 3. Unit 11 needs 3, 4 and 7 and the built separators, resolvers and questions. Unit 12 needs 3, 4 and 8. Unit 13 needs 3, 4 and 7. Unit 14 needs 4, 7, 8, 9, 11, 12 and 13. Unit 15 needs 14. Unit 16 needs 15. Unit 17 needs 16. They are built one at a time, in the order 1 to 17, which respects every dependency. Phase 2K builds after this phase: it reads known obligations and the partition, which a closure's `resolved` sites give as before.

**Parallelism, for a workflow.** The rounds say what depends on what; one writer at a time on `main` still holds. Round A: 1, 2, 6. Round B: 3. Round C: 4, 5, 8, 10. Round D: 7. Round E: 9, 11, 12, 13. Round F: 14. Round G: 15. Round H: 16. Round I: 17. Within a round the units share no file (checked against the Files lines of the units).

The tests in every unit are written first and run failing. Every table below uses the frames above.

#### 2L unit 0: the documents (written with this section)

Purpose. The language's account of reading as closure, where the language is stated.

Files. `docs/SEMANTIC_COMPUTER.md` (Parts, item 2; The contract from the brief: The ladder and Status marked superseded; the source table's rows for Deterministic reader, Clauses, Reader and Confirmer, and a Closure row; a section Reading as closure; the rows of the GSE reader and the Independent reviewer, the moves table's `read` row and Parts item 8 stay as built until unit 16), `docs/INTENT_LANGUAGE.md` (rule 2's sentences about a reading becoming `known` when its unit's confirmation confirms; The reader, with the paragraph on GSE proper kept until Q5 is ruled), `docs/BUILD_SPEC.md` (this section; the Rulings line; Order; Tiers; Phase 2K's text that cites the ladder, the per-span reviewer or a count). `docs/THESIS.md` is not changed. `docs/rulings.md` and `docs/SESSION_USER_PROMPTS.md` are never touched. Depends on. Nothing. Tier Haiku. Marked written, not committed, until the lead has read it.

Tests. None of its own; every test that reads a document (`tests/test_codes.py`, `tests/test_rivals.py`, `tests/test_manifest.py`, the acceptance and reader tests) passes unchanged.

Built: the text was written by the lead's spec commit 7e4cd66d, in SEMANTIC_COMPUTER.md, INTENT_LANGUAGE.md and BUILD_SPEC.md; this row is `built`. No test of its own: the tests that read the documents pass unchanged.

#### 2L unit 1: `reading_coordinates.py`, the coordinates of a reading

Purpose. Design item 2: the dimensions a candidate obligation is ruled on, as eleven pure functions of an obligation, so that a source can rule one coordinate yes, in or no, or leave it unruled. Replaces: nothing.

Files. `uroboros/reading_coordinates.py`, `tests/test_reading_coordinates.py`, the module row. Depends on. Nothing. Tier Haiku.

Frozen interface (pure).

```
COORDINATES = ("scope", "sign", "channel", "raises", "effect", "state_role", "mentions", "operator", "condition", "literals", "binding")
BEARING = ("channel", "effect", "raises")          # the coordinates whose has/in rulings remove NONE (L-S4)
POLARITIES = ("has", "in", "not")
features_of(candidate_obligation, brief) -> dict[str, frozenset[str]]
    # candidate_obligation: an Obligation, a HistoryObligation or None (NONE). Every coordinate is a key. None: every coordinate is frozenset().
holds(polarity, atoms, value) -> bool
    # has: every atom is matched by a value atom; in: some atom is; not: none is. ValueError for another polarity.
    # an atom matches a value atom if equal, or if it begins "*:" and its text after "*:" equals the value atom's text after its first two colon-separated fields
    # (the prefix a or b and the path), so "*:ge/0=role:n" matches "a:root:ge/0=role:n" and "b:1:ge/0=role:n".
```

Rules for `features_of` of an `Obligation` `ob`, with `body` and `applic` its body and applicability, `callable` the declared callable whose path is `ob.scope.unit.path` (None if none), `inputs` its parameter names (empty if no callable), and `result` the name of the callable's role that is no parameter (`brief.roles_for`; None if none):

1. `scope`: `{".".join(ob.scope.unit.path)}`. `sign`: `{ob.sign}`.
2. `channel`: `{"raise"}` if `body` has a `Lit` whose value is a `values.Raised` as an argument of an `eq` or `ne`; else `{"state"}` if `terms.at_events(body)` holds a pair whose event is `"after"`; else `{"input"}` if `obligations.is_precondition(ob, inputs)`; else `{"return"}`. A `HistoryObligation` has channel `{"history"}`.
3. `raises`: `{E}` for each `Raised(E)` literal of `body`.
4. `effect` (only when channel is `state`; else empty). The conjuncts of `body` (flatten `and`); for each conjunct of the form `eq(AtEvent(r, "after"), T)` (either order): `T` an `Op` named `put` or `append`: `store`; `delete` or `tail`: `remove`; `adjoin`: `adjoin`; `add` whose first argument is `AtEvent(r, "before")`: `increment`; `T == AtEvent(r, "before")`: `keep`; `T` a `Lit`: `start`; any other `T`, and any conjunct that reads `after` in another form: `other`.
5. `state_role`: `{r}` for each `(r, "after")` of `at_events(body)`.
6. `mentions`: `{"role:" + n}` for each name `n` of `free_roles(body) | free_roles(applic)` that is not a name of `at_events(body | applic)` and is not `result`.
7. `operator`: `{"op:" + name}` for every `Op` of `body` and of `applic` at any depth (a `Quant` gives `op:all` or `op:any`, a `Comp` `op:filter` or `op:map`).
8. `condition`: `{"unconditional"}` if `applic == Lit(True)`; else `{"role:" + n for n in free_roles(applic)} | {"op:" + name for every Op of applic}`.
9. `literals`: `{"lit:" + repr(v)}` for each `Lit` of `body` and, unless `applic == Lit(True)`, of `applic`; a `Raised(E)` literal is `"lit:raises(E)"`.
10. `binding`: for each `Op` of `body` (prefix `b`) and of `applic` (prefix `a`) in pre-order, with its path `p` (the child indices, joined by `.`; `root` for the empty path), and for each argument index `i` whose argument is a leaf (`Lit`, `Role`, `Var`, `AtEvent`): the atom `"<prefix>:<p>:<name>/<i>=<leaf>"`, where `<leaf>` is `role:x`, `lit:<repr>`, `var:x` or `at:<r>@<event>`.

Tests that must fail before the unit exists (the Pantry frame; `P` is the reading `eq(after.quantities, put(before.quantities, name, amount))` scoped to `m.Pantry.add`):

| Case | Expected |
|---|---|
| `features_of(P)["channel"]`, `["effect"]`, `["state_role"]` | `{"state"}`, `{"store"}`, `{"quantities"}` |
| `features_of(P)["mentions"]` | `{"role:name", "role:amount"}` |
| `features_of(P)["operator"]` | `{"op:eq", "op:put"}` |
| `holds("has", {"*:ge/0=role:n"}, {"a:root:ge/0=role:n"})`; `holds("in", {"*:ge/0=role:n"}, {"b:1:ge/0=role:cap"})` | True; False |
| `features_of(P)["binding"]` | `{"b:root:eq/0=at:quantities@after", "b:1:put/0=at:quantities@before", "b:1:put/1=role:name", "b:1:put/2=role:amount"}` |
| `P` with the key and the value swapped | equal in every coordinate but `binding` |
| `features_of(P)["condition"]`, `["literals"]`, `["raises"]` | `{"unconditional"}`, `frozenset()`, `frozenset()` |
| C1's reading `eq(result, getitem(before.entries, name))` at `m.Ledger.count` | channel `{"return"}`, effect empty, state_role empty, mentions `{"role:name"}` |
| `eq(result, raises(ValueError))` under `n < 0` at `m.f` | channel `{"raise"}`, raises `{"ValueError"}`, condition `{"role:n", "op:lt"}`, operator `{"op:eq", "op:lt"}`, literals `{"lit:raises(ValueError)", "lit:0"}` |
| a precondition `ge(high, low)` of `clamp` | channel `{"input"}` |
| `features_of(None)` | every coordinate `frozenset()`; the keys are exactly `COORDINATES` |
| `holds("has", {a, b}, {a})`; `holds("in", {a, b}, {a})`; `holds("not", {a, b}, {c})` | False; True; True |
| `holds("some", ...)` | ValueError |
| the same obligation twice | equal results (pure) |

#### 2L unit 2: `codes.py`, the Closure source's rows

Purpose. The codes of the four endings and their kinds, in the one code table, so that every later unit imports them. Replaces: nothing (the retirements are unit 15's).

Files. `uroboros/codes.py` (the `closure` source and its seven rows, after the Frame default rows), `tests/test_codes.py` (`SOURCE_NAMES["Closure"] = "closure"`; the count 133 to 140), `tests/test_reader_register_acceptance.py::test_check_5_the_code_table_count_is_133` and `tests/test_state_acceptance.py::test_10_the_code_table_count_is_133` (each asserts the count: they are 140 from this unit and are named for the count, so the name is changed with the number; `grep -rn "133\|len(codes.TABLE)" tests/` finds them all), the code table of this document gains the seven rows of Codes Phase 2L adds, in that order, after the Frame default rows. Depends on. Nothing. Tier Haiku.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `codes.codes_of("closure")` | `("resolved", "ask", "certified_none", "abstain", "silent", "proposed_only", "bounded")` |
| `len(codes.TABLE)` | 140 |
| every existing row | unchanged, in order |
| the rows of this document's code table and `codes.TABLE` | equal row for row |

#### 2L unit 3: `reading_types.py` and `reading_closure.py`, the closure

Purpose. Design items 4 and 5: a site's candidates narrowed by premises to a fixed point independent of order, every removal recorded with its cause, statuses as the weakest support, duplicates of one source counted once. Replaces: nothing. (`close_nodes`' rule, L-S6.)

Files. `uroboros/reading_types.py`, `uroboros/reading_closure.py`, `tests/test_reading_closure.py`, the module row. Depends on. Units 1 and 2. Tier Haiku.

Frozen interface (pure; standard library and the language's types only).

```
KINDS = ("strict", "default", "proposal")
STATUS_OF_KIND = {"strict": "known", "default": "interpolated", "proposal": "proposed"}
ORIGINS = ("read", "generated", "ring", "clauses", "formula", "gse", "doubt")
DETERMINISTIC_ORIGINS = ("read", "generated", "ring")
Candidate(id, obligation, origins, key, size)    # frozen. obligation: Obligation | HistoryObligation | None (None is NONE: key "" and size 0, else ValueError).
                                                 # origins: a non-empty frozenset within ORIGINS, else ValueError. id: str.
Snapshot(brief, examples, known, ceiling)        # frozen. examples: the compiled example obligations; known: the base (L-S6): the obligations the declarations, the deterministic rulings and the answers alone decide; never what an example or a later round derived.
Premise(id, source, kind, identity, test, affirms=())
    # frozen; test: Callable[[Candidate, Snapshot], str | None] with compare=False and repr hidden: None keeps the candidate, a str removes it and is the cause.
    # kind in KINDS else ValueError. affirms: candidate ids this premise positively supports (a strict premise that says "this reading, and no other": the reader's non_bearing for NONE).
Removal(candidate_id, premise_id, source, kind, cause)           # frozen
Alternative(premise_id, survivors)                               # frozen: a proposal premise applied on its own to the strict and default closure
Closed(site_id, candidates, premises, removals, survivors, strict_survivors, statuses, alternatives, duplicates, suspended, affirmed, withheld)
    # frozen. candidates in id order; premises: the premises after dedupe, in id order; removals: strict premises first, then default, each in (premise id, candidate id) order;
    # survivors: ids in candidate-id order; statuses: ((id, status), ...) for the survivors; alternatives: one per proposal premise in id order;
    # duplicates: ids of premises dropped for repeating a (source, identity) already held; suspended: ids of default premises set aside; affirmed: ids a held premise affirms;
    # withheld (the lead's decisions, 2026-12-09): the `Removal`s of the default premises that took no effect, because the default level left two or more candidates or none (a suspended default's removals are held here too, with their causes, so every removal is recorded; `suspended` keeps naming the premise), kind `default`, in (premise id, candidate id) order; `()` otherwise. They are not in `removals` and no status reads them.
close(site_id, candidates, premises, snapshot) -> Closed
origin_status(candidate, affirmed_by_answer=False) -> str   # "known" if candidate.origins holds a DETERMINISTIC_ORIGINS member or an answer premise affirms it, else "proposed"
status_of(survivor_id, closed) -> str            # L-S7
candidate_key(obligation) -> str; candidate_size(obligation) -> int       # L-S2 (the key and the size)
```

Rules for `close`.

1. Candidate ids must be distinct (ValueError otherwise). Candidates and premises are processed in id order, whatever order they are given in.
2. **Duplicates.** Premises with the same `(source, identity)` count once: the lowest id stays, the others' ids go to `duplicates`, and they remove nothing and affirm nothing. ("Duplicate representations do not establish independent support.")
3. **The strict level.** For each strict premise, each candidate: a str from `test` is a `Removal` and the candidate is out. A candidate already out is still tested (every premise's removal of it is recorded; the cause set of a conflict is complete). `test` is called with a candidate and the one `Snapshot` and nothing else: a premise never reads another candidate's state (L-S6).
4. **The default level.** The strict survivors are tested by each default premise in the same way; a default premise's removals are recorded with kind `default`. If the strict level leaves none, the default level is not applied. If the default level would leave none (and the strict level some), the defaults are **suspended together**: every default premise that removed something goes to `suspended`, none chosen by order, their removals are not in `removals` but in `withheld`, with their causes (the lead's decision, 2026-12-09), and the survivors are the strict ones (TrialLedger: "conflicting defaults are suspended and reported, not selected by order"). If the default level leaves two or more candidates, it takes no effect (rule 5): the removals of the default premises that removed something are not in `removals` but in `withheld`, each with its cause, and those premises are not in `suspended` (the lead's decision, 2026-12-09). Only when the default level leaves exactly one candidate are its removals in `removals`.
5. **Survivors.** `strict_survivors` are the candidates the strict level leaves. If the default level leaves exactly one candidate, it is the survivor. Otherwise the survivors are the strict level's: a default narrows only to a single survivor, and never narrows an `ask` (L-S7 note). Rule 5 governs (the lead's decision, 2026-12-09): a default level that leaves more than one candidate does not narrow, and the survivors are the strict level's.
6. **Proposal premises** never remove: each is applied alone to the survivors and gives an `Alternative(premise id, ids it keeps)`; the survivors are not changed.
7. `statuses` are `status_of` of each survivor: `weakest(origin_status(s, affirmed by a premise of source answer), best_removal_status(r) for every removed candidate r)` where `best_removal_status(r)` is the strongest `STATUS_OF_KIND` among the removals of `r` that are in `removals` (the computation uses the removals that took effect only: a `withheld` or `suspended` removal is never read); a closed site with one candidate has `origin_status` alone (`obligations.weakest`).
8. `affirmed` is the union of `affirms` of the premises held (after dedupe).
9. The result is a pure function of the **set** of candidates and the **set** of premises and the snapshot: every ordering of the inputs gives an equal `Closed`.

Tests that must fail before the unit exists (candidates `a`, `b`, `c` with origins `{"generated"}` unless stated; a premise is written `S(kills)` strict removing the named candidates):

| Case | Expected |
|---|---|
| `S(b)` and `S(c)` | survivors `(a,)`, status `known`; removals: b by the first, c by the second, each with its cause |
| `S(b)` and a default premise removing `c` | survivors `(a,)`, status `interpolated`; the default's removal is recorded with kind `default` |
| `S(a, b, c)` | survivors `()`; every removal recorded: the cause set is complete |
| a default premise removing `a`, `b`, `c`, with `S(c)` | survivors `(a, b)`; `suspended` names the default; its removals are not in `removals`; `withheld` holds its removals of `a` and `b` with their causes (the lead's decision, 2026-12-09) |
| `S(c)`, and two default premises, one removing `a` and one removing `b` | the strict survivors are `(a, b)`; the defaults together would leave none, so both are in `suspended`, none chosen by order, and the survivors are `(a, b)` |
| a default removing `b`, `S(c)` | survivors `(a,)` (the default leaves one: it decides a lone survivor), status `interpolated`, the removal of `b` in `removals` |
| a default removing `b`, no `S(c)` (the lead's decision, 2026-12-09: rule 5 governs) | the default level would leave `(a, c)`, two: it does not narrow; survivors `(a, b, c)` (the strict level's), status `known` for each; `removals` is `()`; `withheld` holds the removal of `b` by the default with its cause; `suspended` is `()` |
| two premises of one source and one identity, both removing `b` | one removal; the higher id in `duplicates` |
| the same two with different identities | two removals |
| a proposal premise whose test removes `b` | survivors unchanged; one `Alternative` listing the survivors without `b` |
| a candidate with origins `{"clauses"}` alone, no premise | survivors `(it,)`, status `proposed` (never `known`) |
| a candidate with origins `{"clauses"}` and `S(a)` removing the only other (generated) candidate | survivors `(it,)`, status `proposed` (the origin caps it) |
| a candidate with origins `{"clauses", "generated"}` alone | status `known` |
| six premises (strict and default) over four candidates, all 720 orderings | one equal `Closed` |
| the candidates shuffled | one equal `Closed` |
| two candidates with one id | ValueError |
| `Premise` of kind `"sure"`; `Candidate` with no origin; `Candidate(None, ...)` with a non-empty key | ValueError |
| a premise whose test raises ValueError | the ValueError propagates (nothing is swallowed) |
| `candidate_size` of the body `eq(after.q, put(before.q, name, amount))` with applicability `Lit(True)` | 6 (eq, after.q, put, before.q, name, amount; the true applicability is 0) |
| `candidate_key` of the same, sign required | `required\|True\|(q@after == put(q@before, name, amount))` (the text `render_term` gives; `Lit(True)` renders as `True`; corrected from the `eq(...)` literal by the lead's decision, 2026-12-09) |
| `candidate_key` of a `HistoryObligation`, sign required, calls `e1: s = MinStack()`, `e2: s.push(5)`, `e3: s.pop()`, the expectation `e3 raises IndexError` (the lead's decision, 2026-12-09) | `required\|e1: s = MinStack(); e2: s.push(5); e3: s.pop()\|e3 raises IndexError` |
| `candidate_size` of the same history obligation (the lead's decision, 2026-12-09) | 4 (the argument `5` is 1, the three calls are 3, the raise expectation has no term) |

#### 2L unit 4: `reading_endings.py`, the four endings

Purpose. Design item 6: a closed site ends `resolved`, `ask`, `certified_none` or `abstain`, with a code for each of the three kinds of abstention and for the bound, the check for a certified nothing coming first. Replaces: nothing.

Files. `uroboros/reading_endings.py`, `tests/test_reading_endings.py`, the module row. Depends on. Unit 3. Tier Haiku.

Frozen interface (pure).

```
ENDINGS = ("resolved", "ask", "certified_none", "abstain")
Ending(code, survivors, status, detail)       # frozen. code in codes.codes_of("closure"); survivors: ids; status: str | None; detail: text
ending_of(closed, verdicts, bounded) -> Ending
    # verdicts: a mapping from each survivor id but the first to its separation code against the first:
    # "separating", "agreeing", "no_probe" or "bounded" (reading_ask computes them; {} when there are fewer than two survivors).
    # first: the survivor of the lowest key, ties by id (L-S11; "first" carries no preference).
    # bounded: the neighborhood was cut by the ceiling (reading_neighborhood). The frozen signature carries this flag only (see rule 2).
ending_name(code) -> str                      # the ending a code belongs to: resolved; ask for ask and proposed_only; certified_none; abstain for abstain, silent, bounded
```

Rules, in this order (Homeostat's: the check for a certified nothing precedes the check for a resolved answer).

0. **Verdicts are checked first** (ValueError otherwise). Each verdict is one of the four codes above. Its keys are exactly the survivors but the first: a key that is not a survivor, the first itself, or a survivor with no key, each raises ValueError. With fewer than two survivors the mapping is `{}`.
1. No survivor: `certified_none`, survivors `()`, status None, detail `"removed: "` followed by each removal's `"<candidate id> by <premise id>: <cause>"`, joined by `"; "`, in `removals` order.
2. `bounded` is true: `bounded`, the survivors kept (`closed.survivors`), status None, detail `""`. (Corrected 2026-12-09, not as written: the spec gave the neighborhood's detail, `cut at <ceiling>`, but the frozen signature carries the flag only, and the ceiling is not in `Closed`; the neighborhood's text reaches the state in unit 7 and unit 14.)
3. Let the **collapsed** survivors be the survivors minus those whose verdict is `agreeing` (each is recorded in the detail as `"<id> equivalent to <first id>"`; L-S11).
4. One collapsed survivor `s`, checked in this order: (a) if `s` is NONE (its candidate has no obligation): `resolved` if `s` is in `closed.affirmed`, status `known`; else `silent`, status None. (b) If `s`'s origins are all in `("clauses", "formula", "gse", "doubt")` and no premise of source `answer` affirms `s` (scan `closed.premises`; `closed.affirmed` alone loses the source): `proposed_only` (an `ask`, L-S8), status None. (c) Otherwise, if `status_of(s, closed)` is `interpolated` (it rests on a `default` premise: the unread modifier of unit 5): `ask` with the survivors `closed.strict_survivors`, status None (L-S15). (d) Otherwise `resolved`, status `status_of(s, closed)`. The survivors of `resolved`, `silent` and `proposed_only` are `(s,)`.
5. Two or more collapsed survivors: if any verdict among them is `bounded`: `bounded`. Else if any is `separating`: `ask` with the collapsed survivors (in id order), status None. Else `abstain`, detail `"no_separator"` (its survivors are the collapsed ones, in id order).

6. **Details** (the lead's decision, 2026-12-09, that every `ask` names the withheld defaults: they rank the survivors and decide nothing). A detail is the parts that apply, joined by `"; "`, in this order: the rule's own text; then, for each collapsed-away survivor, `"<id> equivalent to <first id>"` in key order (every ending but `bounded` and `certified_none`, which carry none: those two have no agreeing survivor to name); then, for every `ask` (`proposed_only`, the interpolated `ask` and the separating `ask`), `"withheld defaults: <ids>"` when `closed.withheld` is not empty, the distinct premise ids of `closed.withheld`, sorted. The rule's own texts: `certified_none`, `"removed: "` and the removals as rule 1 gives them; `proposed_only`, `"stated by the 4B only; origins "` and the origins sorted and joined by `", "`; the interpolated `ask`, `"rests on default "` and the sorted ids of the default premises in `closed.removals`; `abstain`, `"no_separator"`; `resolved`, `silent`, `bounded` and the separating `ask`, none (`bounded` is rule 2).

Tests that must fail before the unit exists (closed sites built with `reading_closure.close` over synthetic candidates):

| Case | Expected |
|---|---|
| no survivor, two removals | `certified_none`; the detail names both candidate ids and both premise ids and causes |
| no survivor and `bounded=True` | `certified_none` (the check for a certified nothing is first) |
| one generated survivor removed rivals by strict premises | `resolved`, status `known` |
| the same with a default premise doing the removing (corrected 2026-12-09, not as written: rule 4(c) governs; the lone survivor is interpolated) | `ask` with the strict survivors (a and c, the strict level's: `S(b)` only), status None, the detail naming the default |
| one survivor only the 4B proposed, rivals struck by strict premises | `proposed_only` (an `ask`), status None |
| the same, a premise of source `answer` affirms it | `resolved`, status `known` |
| one survivor resting on a default premise, the strict level leaving four | `ask` with the four strict survivors, the detail names the default |
| one survivor with origins `{"clauses", "generated"}` | `resolved` |
| the lone survivor is NONE and nothing affirms it | `silent` |
| the lone survivor is NONE and a premise affirms it | `resolved`, status `known` |
| two survivors, verdict `separating` | `ask` with both survivors, status None, detail `""` (no withheld default: none is named) |
| two survivors, verdict `agreeing` | `resolved` on the first; the detail names the equivalent one |
| two survivors, verdict `no_probe` | `abstain`, detail `no_separator` |
| two survivors, verdict `bounded` | `bounded` |
| three survivors, verdicts `agreeing` and `separating` | `ask` with two survivors (the agreeing one collapsed) |
| `bounded=True` with two survivors | `bounded` |
| `ending_name("silent")`, `("proposed_only")`, `("resolved")` | `abstain`, `ask`, `resolved`; `ending_name("bounded")` is `abstain`; `ending_name("known")` is ValueError |
| a verdict mapping that names an id that is not a survivor | ValueError |
| a verdict mapping that names the first survivor, or leaves one survivor out, or names a verdict code outside the four | ValueError |
| verdicts `{}` with two survivors; a verdict with one survivor | ValueError |
| `Ending(code="silent" ...)` is valid; `Ending(code="known", ...)` | the second is ValueError (the code is in `codes.codes_of("closure")`) |
| the first is the lowest key, not the lowest id: candidates `s1.c10` (key `"required|True|x"`) and `s1.c2` (key `"proposed|True|y"`), both survivors, verdict `{"s1.c10": "separating"}` | the first is `s1.c2` (its key sorts lower), the verdict names the other survivor, and the `ask` has both survivors, in id order |
| a default removing `b` alone over a, b, c, d, with `S(c)` (the default leaves a and d: two, so it is withheld; `b` is not removed), verdicts `{b: separating, d: separating}` against `a` | `ask` with survivors a, b, d, status None; detail `withheld defaults: <the default's id>` (the default is in `closed.withheld`, not `closed.removals`) |
| the same `ask` with no withheld default (no default premise) | detail `""` |

#### 2L unit 5: `reading_rulings.py`, tokens and complete readings as premises

Purpose. Design item 4, the deterministic reader's column: the complete reading of a site, and the partial rulings of the tokens it recognises, each a strict premise with a cause; an unread token rules nothing. Replaces: the coverage gate's refusal of a span for an unread token (the reader's own refusal stays as built: it is what `read` calls an incomplete reading).

Files. `uroboros/reading_rulings.py`, `tests/test_reading_rulings.py`, the module row. Depends on. Units 1 and 3 and the built lexicon and tokens. Tier Haiku.

Frozen interface (pure).

```
SOURCE = "reader"
window_of(tokens, anchor_index, lexicon, registers) -> tuple[int, int]
    # the half-open range of token indexes of the clause around the anchor: the maximal run containing it with no PUNCT token whose text is in gse_code_parse.STOPS and no token whose lexicon entry has the label AND, OR or OTHERWISE
condition_clause(tokens, window, lexicon, registers) -> tuple[int, int] | None
    # the half-open token range of the clause that states when the outcome applies: after an IMPLIES token inside the window ("returns 0 when n is at least cap"), to the first STOP token, OUTCOME-label token or the window's end;
    # or, when the window begins after a STOP and the clause before it begins with an IMPLIES token ("when n is at least cap, return 0"), that clause after the IMPLIES; else None
rulings_of_tokens(tokens, window, lexicon, frame, site_id, condition=None) -> tuple[Premise, ...]
condition_ruling(term, site_id) -> Premise     # strict, source reader, id <site>.cond, identity "condition:" + render_term(term): removes every candidate with an obligation whose applicability is not term; keeps NONE
read_ruling(obligation, site_id, brief) -> Premise
affirm_none(site_id, why) -> Premise
```

Rules for `rulings_of_tokens`. The words of the window are formed as `gse_code_parse.Reader` forms them (`str(t.value)` for a WORD token, `"<KIND>"` otherwise); at each index the longest lexicon entry within `frame.registers` is looked up (`Lexicon.lookup`), and the window advances past its length (one token if none). Each premise is strict, source `reader`, id `<site_id>.r<n>` (n from 1 in window order), identity `"<coordinate>:<polarity>:<sorted atoms joined by ,>"`, test `holds(polarity, atoms, features_of(candidate.obligation, brief)[coordinate])` negated: the cause is `"<coordinate> <polarity> <atoms>: the word <text!r> states it"`. A premise on a coordinate in `BEARING` with polarity `has` or `in` removes `NONE` (empty features); on any other coordinate it never removes `NONE` (L-S4). The table:

| Token or entry | Rulings |
|---|---|
| entry label STORE, REMOVE, ADJOIN, INCREMENT | `channel in {state}`; `effect in {store}`, `{remove}`, `{adjoin}`, `{increment}` |
| entry label START, KEEP | `channel in {state}`; `effect in {start}`, `{keep}` |
| entry label RETURN | `channel in {return}` |
| entry label RAISE | `channel in {raise}` |
| entry label COMPARE or SIGN with `signs` S, one of the six named sets | `operator in {op:N}`, N being `COMPARISON_OF_SET[S]` of `gse_code_operators`, when no negation entry lies in the comparison's clause (the `condition` range if the entry is inside it, else the window); `{op:N'}`, N' that of the complement set (`ALL_SIGNS - S`), when a negation entry does. Call this the **allowed set** (one operator name). And `binding in {"*:M/0=<subject leaf>" for M in the allowed set}` where the subject is the nearest INPUT token before the entry in its clause, and `binding in {"*:M/1=<object leaf>" ...}` where the object is the nearest INPUT, NUMBER or STRING token after it (SIGN has the subject only); a leaf is `role:x` or `lit:<repr>`. |
| entry label ADD, SUB, MUL, DIV | `operator has {op:add}`, `{op:sub}`, `{op:mul}`, `{op:truediv}` |
| entry label ROUND_DOWN, INT_PART | `operator has {op:floordiv}`, `{op:trunc}` |
| entry label IMPLIES | `condition not {unconditional}` |
| entry label MEMBER, ABSENT | `operator has {op:in}`, `{op:not_in}` |
| EXCEPTION token E | `raises has {E}` |
| INPUT token x | `mentions has {role:x}` |
| a modal entry (role `modal`) in the window, when no row below gives `forbidden` | `sign in {required}` |
| a bearing entry (STORE, REMOVE, ADJOIN, INCREMENT, START, KEEP, RETURN, RAISE) with no negation entry in the window outside the `condition` range and no modal entry | `sign in {required}` (the read verb's own ruling) |
| a negation entry (role `negation` or `outcome_negation`) in the window and outside the `condition` range, with a bearing entry | `sign in {forbidden}` |
| every other token (an unread word, a NUMBER, a STRING, a stop) | nothing: silence never narrows |

`read_ruling(ob, site_id, brief)`: strict, source `reader`, id `<site_id>.read`, identity `"read:" + candidate_key(ob)`; its test removes a candidate whose `features_of` differs from `features_of(ob, brief)` in any coordinate (NONE differs), the cause `"the deterministic reader read this sentence as <render_term of the body>"`. `affirm_none(site_id, why)`: strict, id `<site_id>.none`, identity `"non_bearing:" + why`; its test removes every candidate that has an obligation; `affirms` is `(<site_id>.c0,)`; the cause `"the reader found no requirement: <why>"`.

Tests that must fail before the unit exists (the `Pantry` frame with the third register and the seed lexicon; P1, P2 are the sentences above; windows over the whole sentence):

| Case | Expected |
|---|---|
| `rulings_of_tokens` over P1 | `channel in {state}`, `effect in {store}`, `mentions has {role:amount}`, `mentions has {role:name}`, `sign in {required}`: five premises; nothing for `the`, `item`, and nothing for `under`, whose two entries (the first register's COMPARE lt and the third register's container word) agree on no coordinate (unit 5a) |
| the same over P2 | the same but no mention of `name` (the key is not named): four premises (`channel`, `effect`, `mentions has {role:amount}`, `sign in {required}`) |
| `item` is unread | no premise cites `item` |
| the INPUT token `amount` twice in a window | two premises of one identity (`close` counts them once) |
| a sentence with the unread word `may` and a RETURN entry | `sign in {required}` from the read verb; `may` rules nothing |
| a window with no bearing entry and no modal or negation | no `sign` ruling (all signs stay candidates) |
| `band must not ever raise ValueError.` (`must not raise` is one seed entry, so the sentence has `ever` between; a modal and a negation with a RAISE) | `channel in {raise}`, `sign in {forbidden}`, no `sign in {required}` (the negation governs the modal: not_as_written) |
| `n is nearly at least cap` (COMPARE `at least`, signs {0, 1}, unread `nearly`), inside the condition clause | `operator in {op:ge}`, `binding in {*:ge/0=role:n}`, `binding in {*:ge/1=role:cap}`, `mentions has {role:n}`, `mentions has {role:cap}`; nothing for `nearly`; the `operator` and `binding` rulings are of kind **default** (L-S15), the `mentions` rulings strict |
| the same with a negation entry inside the clause | `operator in {op:lt}`, the bindings with `lt` |
| the same with an unread `may` in the window | `operator in {op:ge}` (the unread word rules nothing) |
| `condition_clause` of "band returns 0 when n is nearly at least cap."; of "when n is at least cap, band returns 0."; of "band returns 0." | tokens 4 to 10; the clause after `when`; None |
| `condition_ruling(ge(n, cap))` against a candidate with that applicability; with another; against NONE | kept; removed; kept |
| an empty lexicon | only the `mentions` and `raises` rulings (EXCEPTION and INPUT tokens need no entry) |
| the NONE candidate against `mentions has {role:name}` | kept (a mention never removes NONE) |
| the NONE candidate against `channel in {state}` | removed |
| `read_ruling(P, ...)` against `P`'s own candidate; against the swapped key and value; against NONE | kept; removed (binding differs); removed |
| `affirm_none(site, "heading")` against NONE; against `P` | kept, and `affirms == (site.c0,)`; removed |
| `window_of` over "add stores the amount, and remove deletes the key." at `stores` | the tokens up to the comma only |

#### 2L unit 5a: an ambiguous token rules only what its entries agree on

Purpose. A lead's fix (2026-12-09), found by units 5 and 7. `under` has entries in two registers: the first register's COMPARE lt and the third register's container word. `Lexicon.lookup` takes the first register's, so unit 5 ruled `operator in {op:lt}` and its bindings on P1 (a guess ruled as known, which removed P1's intended reading and left P1 `certified_none`), and unit 7 treated `under` as condition-bearing, adding membership and comparison applicabilities that nothing removed. That breaks "silence never narrows" and the ternary (a dimension is ruled only where the reading decides it).

Rules (the lead's decision, 2026-12-09).

1. Where a token's surface (the same span of tokens, the longest form at the index) has more than one entry among the registers in force, it rules only the coordinates on which all its entries agree (the same coordinate, polarity and atoms; the weaker kind where the kinds differ), and nothing on the rest: each entry's reading stays a candidate through the neighborhood. The sign is ruled by a token only if every entry of its surface is a bearing, modal or negation entry as the rule states.
2. A token bears a condition (unit 7 rule 4(b)) only if every one of its entries does. A label, role or sign set of a surface is the one all its entries share, else none.
3. A token with one entry rules as before.

Files. `uroboros/gse_code_lexicon.py` (`Lexicon.lookup_all(words, start, registers) -> (entries, length) | None`: every entry of the longest form within the registers), `uroboros/reading_rulings.py` (the walk keeps every entry of a surface; the rulings of each entry are intersected), `uroboros/reading_neighborhood.py` (the anchors, the KEEP roles and the condition labels read the agreed label or role), `tests/test_reading_ambiguity.py`, the changed rows of `tests/test_reading_rulings.py` and `tests/test_reading_neighborhood.py`, the module row. Depends on. Units 5 and 7. Tier Sonnet.

Tests that must fail before the unit exists (`Pantry` with `quantities: dict[str, int]` and `add(self, name: str, amount: int)`, `Ledger` with `add(self, name: str, label: str, amount: int)`, `band(n, cap)`; P1, L1 as in the frames):

| Case | Expected |
|---|---|
| `lookup_all` of `under`, all registers; the third only; an unread word; `stores` | two entries (first, third), length 1; one entry; None; one entry |
| `rulings_of_tokens` over P1; over L1's sentence | five premises (`channel`, `effect`, `mentions` of `amount` and `name`, `sign`); four (no `name`): no `operator` and no `binding` from `under` |
| the same over `band returns 0 when n is at least cap.` | `operator in {op:ge}` and the two `ge` bindings, as before (one entry) |
| two entries of one surface, STORE and REMOVE (both state_verb) | `channel in {state}` and `sign in {required}` ruled, no `effect` |
| `neighborhood` of P1; of L1 in `Ledger` | 13 candidates (NONE, 4 fills times `Lit(True)` times 3 signs), no `in` or `not_in` applicability; 28 (NONE, 9 fills times `Lit(True)` times 3 signs, no ring-only) |
| end to end over units 1 to 8 for P1 (sites, neighborhood, `rulings_of_tokens`, `sort_premise`, `close`, `ending_of`) | one survivor, `required`, body `quantities@after == put(quantities@before, name, amount)`; ending `resolved`, status `known`; no 4B |
| the same for L1 | two survivors, the key over `name` and the key over `label`; with the separator's `separating` verdict, ending `ask` |

Changed rows of earlier units: unit 5 (P1 now five premises, P2 four) and unit 7 (P1 13 candidates, L1 28), as written in those units.

Built: `Lexicon.lookup_all`; the walk of `reading_rulings` keeps every entry of a surface, `_agreed_rulings` intersects each entry's rulings and the label, role and sign set of a surface are the shared ones; the sign rules read only surfaces all of whose entries qualify; `reading_neighborhood` reads the agreed label and role. P1 ends `resolved`, `known`, and L1 ends `ask` (the verdicts supplied, the separator of unit 11 not yet built).

#### 2L unit 6: the builders by slots, and the analysis of a text (no behaviour change)

Purpose. The neighborhood fills an outcome's slots with every role; the existing reader finds its operands by the position of tokens. So the pure part of each outcome, the term it builds from its operands, is separated from the token reading, with no behaviour change: one construction, not two (AGENTS.md: no parallel structure beside the real one). Replaces: nothing.

Files. `uroboros/gse_code_state.py` (new public pure builders; `_store`, `_remove`, `_adds`, `_start`, `_keep` call them), `uroboros/gse_code_operators.py` (`build_return`, `build_raise`, `build_compare`), `uroboros/gse_code.py` (`analyse`), `tests/test_gse_code_builders.py`; every existing test passes unchanged. Depends on. Nothing. Tier Sonnet.

Frozen interface (pure).

```
# gse_code_state.py
build_store_map(role, key, value) -> Term         # eq(AtEvent(role.name, "after"), put(AtEvent(role.name, "before"), key, value))
build_store_sequence(role, item) -> Term          # eq(after, append(before, item))
build_remove_map_set(role, x) -> Term             # eq(after, delete(before, x))
build_remove_sequence(role) -> Term               # eq(after, tail(before))
build_adjoin(role, x) -> Term                     # eq(after, adjoin(before, x))
build_increment(role, n) -> Term                  # eq(after, add(before, n))
build_start(role) -> Term                         # eq(after, Lit(empty value of the role's abstract sort))
build_keep(role) -> Term                          # eq(after, before)
# gse_code_operators.py
build_return(result, value) -> Term               # Op("eq", (result, value))
build_raise(result, exception) -> Term            # Op("eq", (result, Lit(values.Raised(exception))))
build_compare(subject, bound, name) -> Term       # Op(name, (subject, bound)), name one of COMPARISONS
# gse_code.py
Analysis(tokens, sentences, trees, claims)        # frozen: the tokens; the sentences as gse_code._sentences cuts them; the parse trees; the claims after the complement is resolved
analyse(text, frame, lexicon=None) -> Analysis    # exactly the first five lines of _read_once, as a function; _read_once calls it
```

Rules. No existing function changes its result. `_read_once` is `analyse` followed by `emit`. A builder is the term the existing code built at that line, with the role's name; `build_store_map` is called by `_store` with the key and value `_parameter` gives it.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `build_store_map(StateRole("quantities", "map", ("str","int")), Role("name","str"), Role("amount","int"))` | `eq(after.quantities, put(before.quantities, name, amount))` |
| `build_store_sequence`, `build_remove_map_set`, `build_remove_sequence`, `build_adjoin`, `build_increment`, `build_start` of a map, a set, a sequence and a counter, `build_keep` | the terms in the interface |
| `build_return(Role("result","int"), Lit(1))`, `build_raise(Role("result","int"), "ValueError")`, `build_compare(Role("n","int"), Lit(0), "ge")` | `eq(result, 1)`, `eq(result, raises(ValueError))`, `ge(n, 0)` |
| `build_compare(..., "zz")` | ValueError |
| `analyse(P1 text, frame).claims` | the same claims `claims(...)` gives for it today (an `unresolved` one over the sentence) |
| `gse_code.read` of P1 and of "add stores the amount under the name." | `refused` and `read`, as before; the term of the second equals `build_store_map(...)` |
| the whole existing suite | passes unchanged |

#### 2L unit 7: `reading_neighborhood.py`, the sites and the neighborhood

Purpose. Design items 1 and 3: a span is cut into sites; each site gets a finite, typed, deterministic neighborhood of candidate readings, generated wide from the span's recognised tokens, the declarations and the language's own constructors, bounded by the ceiling. The applicability and the outcome of a candidate are generated apart: where the first and second registers' condition parser (or outcome parser) reads its clause, that reading rules it and is the one seed; where it does not, the clause is unruled and its candidates are generated wide and finite. Replaces: the whole-span refusal of `gse_code.emit` as the only thing a refused span leaves (the reader itself is unchanged).

Files. `uroboros/reading_neighborhood.py`, `tests/test_reading_neighborhood.py`, the module row. Depends on. Units 1, 3, 5 and 6. Tier Sonnet.

Frozen interface (pure).

```
OUTCOME_LABELS = ("RETURN", "RAISE", "STORE", "REMOVE", "ADJOIN", "INCREMENT", "START", "KEEP")
RING_FAMILIES = ("Binding and reference",)                                          # L-S5
SIGNS_GENERATED = ("required", "forbidden", "permitted")
CONNECTIVE_LABELS = ("AND", "OR")
Site(id, span_id, scope, window, tokens, frame, label, reading, detail, condition, role)
    # frozen. scope: scope.Scope of the site's candidates (None when no callable can be chosen); window: (i, j), half-open indexes into tokens; tokens: the span's tokens;
    # frame: gse_code_tokens.Frame (None when no callable); label: the anchor's lexicon label, or None; reading: the reader's complete Obligation for the site, or None;
    # condition: the half-open token range of the condition clause (reading_rulings.condition_clause) or None; role: the state role a START or KEEP site is about, else None;
    # detail: "", "non_bearing: <why>", "no_anchor", "no_callable", "no_outcome" or "no_exception"
Neighborhood(site, candidates, bounded, detail)      # frozen; candidates: reading_types.Candidate in id order
sites(brief, span, reading, lexicon, registers) -> tuple[Site, ...]
neighborhood(site, brief, lexicon, ceiling, ring_families=RING_FAMILIES) -> Neighborhood
resolve_obligation(candidate, status, final_id, span) -> Obligation | HistoryObligation   # a history candidate resolves to a HistoryObligation
```

Rules for `sites`. `reading` is the `gse_code.Reading` of the span as the instrument gave it; `lexicon` and `registers` are the run's.

1. `gse_code.chosen_callable(brief, span, lexicon, registers)` is the site's callable. None (none declared, or two read the span): one site over the whole span, `scope` None, `detail` `no_callable`.
2. `reading.code == "read"`: one site per obligation of the reading, `reading` that obligation, `window` the token range inside its `Origin`; `scope` the obligation's. `reading.code == "non_bearing"`: one site per `non_bearing` entry, `detail` `non_bearing: <why>`. A reading's `values` are not sites (Phase 2M: they are the span's abstract values).
3. `reading.code == "refused"`: `gse_code.analyse(span.text, frame, lexicon)`. For each sentence: if no claim in it is `unresolved`, its committed claims are emitted (`gse_code_emit.emit`) and are read sites as in rule 2. Otherwise it is an **open sentence**: its **anchors** are the indexes of its tokens whose longest lexicon entry (unit 5's walk) has a label in `OUTCOME_LABELS`. One site per anchor in text order, with `window = reading_rulings.window_of(...)`, `condition = reading_rulings.condition_clause(...)` and `label` the anchor's, except: a START anchor gives one site per state role of the class, and a KEEP anchor gives one site per state role the window names (a WORD token `gse_code_state._names` says names the role) or, if the window holds an `everything` entry, per state role, or, if it names none, one site with `role` None whose candidates are the keep obligation of each state role (the roles are its peers). With no anchor: one site over the sentence, `label` None, `detail` `no_anchor`.
4. Site ids are `<span id>.k<n>`, n from 1 over all the span's sites in text order (L-S1).

Rules for `neighborhood`. All candidates are `proposed` obligations with provenance `Provenance("brief", (span.start, span.end))` until resolved (`resolve_obligation`); a candidate's id is `<site id>.c<j>`, j from 1 in ascending key order, and `NONE` is `.c0` (L-S1, L-S2). An obligation is a pair of an **applicability** and an **outcome** body; the seeds are the product of the outcome seeds, the applicability seeds and the signs of `SIGNS_GENERATED`.

1. **NONE** is always a candidate (origins `{"generated"}`).
2. A site with `reading`: the reading is a candidate (origins `{"read"}`). A site with detail `non_bearing`, `no_anchor` or `no_callable`: no seed (the candidates are NONE and what the 4B adds).
3. **Outcome seeds** for an anchored open site. Let `leaves` be the frame's input roles `Role(name, sort)` in declaration order, then the window's literal tokens (NUMBER, STRING, BOOL, NONE) as `Lit`, in text order, each once; `states` the frame's `StateRole`s; `result` the frame's result role or None.
   (d) **Read first.** For a RETURN or RAISE anchor the outcome parser is tried at the anchor: `gse_code_parse.parse_outcome(tokens, anchor_index, lexicon, frame)`; if it gives an `Op` that ends no later than the condition clause begins (or the window's end) and `gse_code_operators.evaluate` gives a term, that term is the one outcome seed (the sentence's own words read the outcome). Probed 2026-12-09: "band returns 0 when n is nearly at least cap." gives `result == 0` at the anchor. Otherwise the outcome is unread and is seeded from the label:

| Label | Outcome seeds (the body) | No seed, with the detail |
|---|---|---|
| RETURN | `build_return(result, V)`, V over `leaves`, and, for each arithmetic label in the window (ADD, SUB, MUL, DIV), `Op(add, sub, mul, truediv)(L, R)` over every ordered pair of distinct `leaves` | `no_outcome` when `result` is None |
| RAISE | `build_raise(result, E)` for each EXCEPTION token E of the window | `no_outcome` (no result) or `no_exception` |
| STORE | for each state role: a map, `build_store_map(role, K, V)` over every ordered pair of `leaves`; a sequence, `build_store_sequence(role, X)` over `leaves` | `no_outcome` (no method frame, or no role takes it) |
| REMOVE | a map or set, `build_remove_map_set(role, X)` over `leaves`; a sequence, `build_remove_sequence(role)` | as STORE |
| ADJOIN | a set, `build_adjoin(role, X)` over `leaves` | as STORE |
| INCREMENT | a counter, `build_increment(role, N)`; a set, `build_adjoin(role, X)`, over `leaves` | as STORE |
| START | `build_start(role)` for the site's `role`; the scope is the class's constructor | `no_outcome` (the frame is not a class, or the role has no empty value) |
| KEEP | `build_keep(role)` for the site's `role`, or for each state role when `role` is None; the scope is the method | `no_outcome` (the frame is not a method) |

   The fills are sort-blind: the declarations remove the ill-sorted ones with a recorded cause (unit 8), so that no fill is chosen by the generator.
4. **Applicability seeds.** Only for RETURN, RAISE, STORE, REMOVE, ADJOIN and INCREMENT sites (START and KEEP states are unconditional). Let `clause` be `site.condition`.
   (a) **The condition clause is read.** If `clause` is not None and `gse_code_parse.parse_condition(tokens, clause start, lexicon, frame)` gives an `Op` ending at the clause's end and `gse_code_operators.evaluate` a term `C`, then `C` is the one applicability seed, and `reading_rulings.condition_ruling(C, site id)` is a premise of the site (the applicability is ruled by it, whatever the outcome part gave).
   (b) **The condition clause is unread, or there is none to read.** The applicability is unruled and the seeds are, finite and wide: `Lit(True)` (the sentence's condition may be absent; if a `when`, `if` or the like (IMPLIES) is in the window, the ruling `condition not {unconditional}` removes it, with its cause); each comparison `Op(name, (A, B))` for `name` in `lt, le, gt, ge, eq, ne` with `A` an input role of an ordered sort (`values.has_property(sort, "ordered")`, any sort for `eq` and `ne`) and `B` another input role of the same sort or a literal of the window (ordered pairs); for each map or set state role `r` of a method frame, `Op(in, (K, before.r))` and `Op(not_in, (K, before.r))` for each input role `K` (sort-blind); and, only if the clause (or, with no clause, the window) holds an AND or OR token, `Op(and, (c1, c2))` or `Op(or, (c1, c2))` over every ordered pair of distinct single comparisons above, as the recognised connective says and no other. A window with no condition-bearing token (no IMPLIES, COMPARE, SIGN, BETWEEN, MEMBER, ABSENT) has only `Lit(True)`. A token bears a condition only if every one of its entries does (unit 5a): a token whose surface has entries in several registers, one of which is not a condition word, bears none. A BETWEEN or OTHERWISE token adds no seed of its own (no ruling and no seed: such a clause is read by the parser or falls to the 4B).
5. **The ring.** For each seed and for the site's `reading`: `rivals.generate((seed taken known,), brief)` (the registry skips `proposed` obligations: the seed is passed as a copy with status `known`, as `example_check._as_known` does); the `generated` entries whose operator's family is in `ring_families` give candidates (origins `{"ring"}`); a ring rival whose `features_of` equal its seed's in every coordinate is not a reading-level variant and is dropped, counted in the detail as `not_a_reading`. A rival is a candidate in its own right, its status decided by the premises (L-S5).
6. **Merging.** Candidates with one key are one, with the union of their origins.
7. **The ceiling.** If seeds, ring and NONE are more than `ceiling`, the candidates are NONE and the first `ceiling - 1` others in key order, `bounded` is true and the detail `cut at <ceiling>`; the cut is never silent and a bounded site never ends `resolved` (unit 4). A conditional site's product is large (B1 below has 376); the ceiling is the machine's, and a cut is `bounded`, never a guess.
8. `neighborhood` is deterministic: the same arguments give equal results, ids included.

`resolve_obligation(candidate, status, final_id, span)`: the candidate's obligation with `id=final_id`, `status`, and the provenance `("brief", (span.start, span.end))` for `known` and `proposed`; `interpolated` is a ValueError (no source of this phase makes an interpolated reading, Q2); a NONE candidate is a ValueError.

Frames added for these rows: `def band(n: int, cap: int) -> int` (checked 2026-12-09). **B1** "band returns 0 when n is nearly at least cap." (the outcome is read: `result == 0`; the condition clause is unread: `nearly`); **B2** "band returns 0 when n is nearly large." (the condition clause unread, no comparator word, no second parameter named); **B4** "band quietly returns 0 when n is at least cap." (both clauses read; `quietly` in neither); **B3** "band returns the mystery when n is at least cap." (the condition clause is read: `ge(n, cap)`; the outcome is unread: `the mystery`); **T1** "Pantry starts totally empty." (`totally` unread; refused by the reader as `unparsed`, checked).

Tests that must fail before the unit exists (P1, P2, L1, C1, S1 as in the frames; the third register; `lexicon` the seed):

| Case | Expected |
|---|---|
| `sites` of P1 (reading `refused`) | one site, label `STORE`, `reading` None, detail ``, condition None, scope `m.Pantry.add`, id `s1.k1` |
| `sites` of C1 in `Ledger` (reading `read`) | one site with `reading` the obligation `result == getitem(before.entries, name)`, id `s1.k1` |
| `sites` of S1 | one site, `reading` the constructor obligation |
| `sites` of "Overview of the pantry." | one site over the sentence, label None, detail `no_anchor` |
| `sites` of B1 | one site, label RETURN, `condition` the tokens after `when` |
| `sites` of "add stores X and remove deletes Y." with both anchors, refused | two sites, k1 and k2, windows that do not overlap |
| `sites` of T1 | one site per state role (`quantities`): `label` START, `role` `quantities`, scope the constructor |
| a KEEP sentence with the lexicon's KEEP entry and one unread word added to "count does not change anything." (the test finds the anchor and asserts it) | one site per named role, or per role for `everything`; an unread noun: one site with `role` None |
| `neighborhood` of P1 | 13 candidates: NONE and 12 seeds, the four fills of the key and value over `name` and `amount` (4) times one applicability (`Lit(True)`: `under` has entries in two registers, so it bears no condition, unit 5a, and rule 4(b) adds no wide seed) times the three signs (12); the ring adds none; the key `required\|True\|(quantities@after == put(quantities@before, name, amount))` has origins `{"generated"}`; ids by key order; `bounded` False |
| `neighborhood` of P1 | the candidate `.c0` has no obligation; every other is a `proposed` obligation with provenance `("brief", (0, len))` |
| `neighborhood` of L1 (`Ledger`: `name`, `label`, `amount`) | 28 candidates: NONE and 27 seeds (9 fills times one applicability, `Lit(True)`, times 3 signs; `under` bears no condition, unit 5a), and no ring-only candidate (every rebinding of a seed is another seed); the fills of the key over `name` and `label` with the value `amount` (a seed with the applicability `Lit(True)`) have origins `{"generated", "ring"}`; with `ring_families=()` there are 28 |
| `neighborhood` of P1 with the ceiling 5 | NONE and 4 candidates in key order, `bounded` True, detail `cut at 5` |
| `neighborhood` of B1 | the outcome seed is `result == 0` (parser); 25 applicabilities (`Lit(True)` and the four role-pairs and role-literal pairs `(n, cap)`, `(cap, n)`, `(n, 0)`, `(cap, 0)` under each of the six comparisons) in each of three signs: 75 seeds; with NONE and the 300 ring-only candidates: 376 candidates |
| `neighborhood` of B4 | the outcome `result == 0` and the one applicability `ge(n, cap)` (the parser reads both), three signs: 3 seeds; with NONE and the 21 ring-only candidates: 25 candidates |
| `neighborhood` of B2 | the outcome `result == 0` (parser) and the same 25 applicabilities as B1 (the window holds the literal `0`): the same 75 seeds and 376 candidates |
| `neighborhood` of B3 | the one applicability `ge(n, cap)`; the outcome seeds `result == n` and `result == cap` (`leaves` has no literal), each in three signs: 6 seeds; with NONE and the 45 ring-only candidates: 52 candidates |
| `neighborhood` of a Pantry-like method with a map role `r` and an unread condition | the applicabilities include `in(K, before.r)` and `not_in(K, before.r)` for each input role K; with an AND token in the clause, `and` over ordered pairs of distinct single comparisons; with none, no connective |
| `neighborhood` of T1 | NONE and `after.quantities == {}` in three signs |
| `neighborhood` of a RETURN site with an ADD in the window over `x: int`, `y: int` and the result `int`, outcome unread | the seeds include `result == add(x, y)` and `result == add(y, x)` and `result == x`; none for `sub` |
| `neighborhood` of the `no_anchor` site | NONE alone |
| `neighborhood` of the RAISE site with no EXCEPTION token | NONE alone, detail `no_exception` |
| `neighborhood` of a site with `reading` | the reading, its ring rivals not equal to it in a coordinate, and NONE |
| `neighborhood` run twice | equal |
| `resolve_obligation(c, "known", "s1.1", span)` | the obligation with id `s1.1`, status `known`, provenance `("brief", span)` |
| `resolve_obligation(c, "interpolated", ...)`; of NONE | ValueError; ValueError |

#### 2L unit 8: `reading_premises.py`, sorts, examples and answers

Purpose. Design item 4: the strict sources that are not the reader: the declarations, the brief's examples (per point or per history), and the person's answers, each a premise with a recorded cause. Replaces: `example_check`'s role as a gate that sends a span down a rung (the module stays, as the test a premise calls).

Files. `uroboros/reading_premises.py`, `tests/test_reading_premises.py`, the module row. Depends on. Units 1 and 3 and the built `example_check`, `effect_roles`, `operators`. Tier Haiku.

Frozen interface (pure).

```
SOURCES = ("sorts", "example", "answer")
sort_cause(obligation, brief) -> str | None
sort_premise(site_id) -> Premise                 # id "<site>.sorts", source "sorts", strict, identity "declarations"
example_premise(example, site_id) -> Premise     # id "<site>.<example id>" (the example ids are x1, x2, ...), source "example", strict, identity "example:<id>"
undecided_examples(candidates, examples, snapshot) -> tuple[str, ...]    # the ids of examples whose check of a candidate was bounded or unsupported_query
answer_premise(site_id, number, chosen, authority, yes=True) -> Premise   # id "<site>.a<number>", source "answer", strict, identity "answer:<chosen>:<yes>"; yes: affirms=(chosen,); not yes: removes chosen only
```

Rules.

1. **`sort_cause`** is None for NONE and otherwise a text for the first of these that applies, in order. (a) `effect_roles.check(ob, brief)` is not `admitted`: `"<code>: <detail>"`. (b) a `Role` of the body or the applicability that is not in `effect_roles.roles_with_state(brief, path)`, or is there with another sort: `"role <name> is not declared at <path>"` or `"role <name> is declared <sort> and used as <other>"`. (c) the operand sorts of the state terms, with `E` and `K`/`V` the element sorts of the abstract value's role (`StateRole.element_sorts`) when the container argument is an `AtEvent` of a state role: `put(M, k, v)` needs `sort_of(k) in (None, K)` and `sort_of(v) in (None, V)`; `delete(M, x)` and `adjoin(S, x)` and `append(Q, x)` need `sort_of(x) in (None, E)`; `getitem(M, k)` over a map needs `sort_of(k) in (None, K)`; `add(before.c, n)` over a counter needs `n` `int`; where `sort_of` is `operators.static_sort` with the role table, and None (unsettled) is never a violation. The cause names the term, the operand and the two sorts: `"put value: expects int, found str"`. (d) an `eq` or `ne` whose two sides' sorts are both settled and differ; an ordering comparison whose sorts are settled and differ or are not ordered (`values.has_property(sort, "ordered")`).
2. **`example_premise`**: for a candidate with an obligation, `example_check.check((candidate taken known,) + the unit's known obligations of the snapshot, (example,), brief, ceiling)`; a finding `contradicts_example` removes the candidate, the cause being its detail (which names the example's lines); `consistent`, `defeats_default`, `not_decidable`, `bounded` and `unsupported_query` keep it. NONE is kept: an example does not make a sentence bearing. `undecided_examples` lists the examples with a `bounded` or `unsupported_query` finding for any candidate; the closure of a site with any such example is `bounded` (unit 14 passes it to `ending_of`).
3. **`answer_premise`**: with `yes` (the default) it removes every candidate whose id is not `chosen`, the cause `"the <authority> answered <chosen>"`, and affirms `chosen` (so that an answered 4B-only candidate is `known`: unit 3's `origin_status`); with `yes=False` it removes `chosen` alone, the cause `"the <authority> rejected <chosen>"`, and affirms nothing; authority `person` or `operator`, else ValueError; `chosen` is a candidate id.
4. A premise's test is pure in the candidate and the snapshot; `sort_premise` and `example_premise` read `snapshot.brief`, `snapshot.known` and `snapshot.ceiling` and nothing else.

Tests that must fail before the unit exists (the `Ledger` frame with `S1` and `C1` known in the snapshot, `known = (S1's obligation, C1's obligation)`; candidates `K(name)` and `K(label)` the readings `eq(after.entries, put(before.entries, name|label, amount))` of `add`):

| Case | Expected |
|---|---|
| `sort_cause` of `put(before.quantities, name, name)` in `Pantry` | `put value: expects int, found str` |
| of `put(before.quantities, amount, amount)`; of `put(before.quantities, amount, name)` | `put key: expects str, found int` (and the value) |
| of `put(before.quantities, name, amount)` | None |
| of an obligation that reads `before.nope` | the cause names `unsupported_form` |
| `sort_cause(None)` | None |
| the example "add("a", "b", 3); add("b", "a", 1); count("a") returns 3" (crossing) | `example_premise` removes `K(label)` with a cause naming the example's lines; keeps `K(name)` and NONE |
| the example "add("a", "b", 3); count("a") returns 3" | keeps both (the absent key is open: Undefined is not false) |
| an example whose check is `bounded` for a candidate | the candidate is kept and `undecided_examples` names the example |
| `answer_premise(site, 1, "s1.k1.c3", "person")` | removes every candidate but `.c3`; the cause `the person answered s1.k1.c3`; `affirms == ("s1.k1.c3",)` |
| `answer_premise(site, 1, "s1.k1.c3", "person", yes=False)` | removes `.c3` only; affirms nothing |
| `answer_premise(..., "teacher")` | ValueError |

#### 2L unit 9: `reading_proposals.py`, the 4B's proposals

Purpose. Design item 7: the 4B's clauses and formula proposal add candidates and a rank, never a ruling and never a status. Replaces: `run._rung_clauses` and `run._rung_formula` as rungs of a ladder (the instruments they call stay).

Files. `uroboros/reading_proposals.py`, `tests/test_reading_proposals.py`, the module row. Depends on. Units 3, 4 and 7 and the built `clauses`, `checker`. Tier Haiku.

Frozen interface (pure).

```
SOURCES = ("clauses", "formula", "gse")
from_gse(result, site, brief) -> tuple[Candidate, ...]            # result: a gse_reader.GseResult; () for every result (2026-12-09: no producer maps GSE's propositions to obligations yet)
from_clauses(reading, site, brief) -> tuple[Candidate, ...]      # reading: the gse_code.Reading of read_clauses; its obligations, origins {"clauses"}
from_formula(checked, site, brief) -> tuple[Candidate, ...]      # checked: the checker.Checked entries; only code "admitted"; origins {"formula"}
with_proposals(neighborhood, proposals) -> Neighborhood           # a candidate whose key is present gains the origin; an absent one is added; ids re-assigned by key order
rank_of(candidate) -> int                                         # the number of distinct proposal sources among its origins
```

Rules. `from_gse` reads a `gse_reader.GseResult` and gives `()` for every result, `structured`, `partial` and `unread` alike (the lead's decision, 2026-12-09, after this unit blocked: GSE gives propositions, not obligations, and no producer maps them to obligations, so no candidate is made until one is specified; a later unit that specifies the producer changes this function and its rows). GSE stays wired as one proposal source, with origin `gse` in `SOURCES`, and it counts once in the rank. A proposal is a candidate with an obligation. It is never a premise and carries no ruling: this module does not import `reading_rulings`, so the deterministic reader's reading of the 4B's clause yields candidates and no rulings (provenance decides the kind and never the label; test by import scan). An entry whose code is not `admitted` (`syntax`, `undeclared_call`, `unsupported_form`, `unlifted`, `type_mismatch`) adds nothing. A proposal whose scope differs from the site's scope is added to the site all the same: the strict premises decide it there. Two proposals of one source count once in the rank. A candidate's status follows unit 3: one that only the 4B proposed is `proposed`.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| a clause restating P1 as "add stores the amount under the name", read by the reader with all three registers named (the literal "the amount is stored under the name" is refused by the reader: "stored" is a third-register word the clause has no subject for; corrected 2026-12-09, not_as_written), where P1 is "add stores the amount under the item name." (unit 7's fixture) | one candidate with the key of the P1 reading, origins `{"clauses"}`; `with_proposals` merges it into P1's neighborhood: origins `{"generated", "clauses"}`, rank 1 |
| the same candidate from `from_formula` too | origins `{"generated", "clauses", "formula"}`, rank 2 |
| two clause readings of the same key | rank 1 |
| a formula entry whose code is `unlifted` | no candidate |
| a clause candidate absent from the neighborhood | added, origins `{"clauses"}`; its `status_of` in a closed site where no strict premise ruled or removed it is `proposed` |
| fixture of the guard: a site with the generated candidate `g` and a formula candidate `f`, no premise removing either | survivors `(f, g)`: `ending_of` is `ask`, never `resolved` |
| the same where strict premises remove `g` only | `ending_of` is `proposed_only`, an `ask` (the 4B's candidate is never known by itself); with the person's yes as an `answer_premise` on it, `resolved`, `known` |
| a scan of the module's imports | no `reading_rulings` |
| `from_gse` of a structured result; of a partial result; of `unread` (2026-12-09: no producer, so every result gives nothing) | `()`; `()`; `()` |

#### 2L unit 10: `reading_tellings.py`, what the examples tell

Purpose. Design item 9, STORY_OF_STORIES §3: across a unit's examples, agreement, joint absence and contradiction on a coordinate are hypotheses, ordered by the most parsimonious rule. They are `proposal`-kind premises: never `known`, never `interpolated` (Q2), applied on their own and shown apart. Replaces: nothing.

Files. `uroboros/reading_tellings.py`, `tests/test_reading_tellings.py`, the module row. Depends on. Units 1 and 3. Tier Haiku.

Frozen interface (pure).

```
KINDS = ("rule", "negative", "irrelevant")
Telling(kind, coordinate, atoms, examples)         # frozen; examples: the ids of the point examples that tell it
tellings(examples, brief, unit_path) -> tuple[Telling, ...]
hypothesis_premises(tellings, site_id) -> tuple[Premise, ...]      # kind proposal, source "hypothesis", id "<site>.h<n>", identity "<kind>:<coordinate>:<sorted atoms>"
hypothesis_rank(candidate_id, closed) -> int                       # how many of closed.alternatives keep the candidate
```

Rules. The examples considered are the compiled **point** obligations whose scope path is `unit_path` (a single call with a stated outcome, a raise included); history examples tell nothing here. An example's channel atom is `raise` if its body has a `Raised` literal, else `return`; its raises atom is that class. With fewer than two such examples there are no tellings ("A story must be ruled on the dimension ... A story that says nothing there contributes nothing").

1. **rule** (agreement): all share one channel atom `c`: `Telling("rule", "channel", {c})`; all raise one class `E`: also `Telling("rule", "raises", {E})`.
2. **negative** (joint absence): for each exception class `E` named by an EXCEPTION token of the brief's text that no example raises: `Telling("negative", "raises", {E})`.
3. **irrelevant** (contradiction): at least one example returns and at least one raises: `Telling("irrelevant", "condition", {"unconditional"})`: the outcome depends on the input, so an unconditional reading of either channel is not the rule.
4. **interactions** are not a premise: the most parsimonious reading (L-S2) is the ordering the survivors are shown in.

A hypothesis premise's test: `rule` keeps a candidate that `has` the atoms on the coordinate and removes the others that have an obligation scoped to `unit_path` (others are kept); `negative` removes a candidate that has the atom; `irrelevant` removes a candidate scoped to `unit_path` whose `condition` is `{"unconditional"}` and whose `channel` is not empty. A premise of this unit is kind `proposal`, so `close` applies it alone (an `Alternative`) and the survivors never change.

Tests that must fail before the unit exists (`f(n: int) -> int`; examples are point obligations):

| Case | Expected |
|---|---|
| `f(2) == 4`, `f(3) == 9` | `rule channel {return}` |
| the same plus `f(-1)` raises ValueError, and the brief names ValueError | `irrelevant condition {unconditional}` only (the agreement fails; ValueError is raised, so no `negative`) |
| `f(2) == 4`, `f(3) == 9`, the brief names ValueError | `rule channel {return}` and `negative raises {ValueError}` |
| one example only | `()` |
| a history example only | `()` |
| `close` with the `irrelevant` premise over an unconditional candidate and a conditional one | survivors unchanged; one alternative keeping the conditional one; `hypothesis_rank` 1 for it, 0 for the other |
| every premise made | kind `proposal` |

#### 2L unit 11: `reading_ask.py` and `questions.py`, survivors as peers

Purpose. Design item 6, `ask`: several survivors that a probe separates are put to the person by the existing separator and question machinery, ordered by κ, **as peers**: no survivor is "the brief's reading" (selection by order is what TrialLedger forbids). The answer is a strict premise. Replaces: nothing; `questions.answers_for` stays for the rival questions.

Files. `uroboros/reading_ask.py`, `uroboros/questions.py` (`Question.peers: bool = False` and `Question.sentence: str = ""`; `render` prints a first line for a peer question; `answers_for` is a ValueError for one), `tests/test_reading_ask.py`, `tests/test_questions.py`, and any test that pins a question's JSON or fields (`grep -ln "letters\|rival_ids" tests/`: `tests/test_record.py` and `tests/test_cli.py` among them; the two new fields have defaults and are appended, so a positional construction is unchanged), the module row. Depends on. Units 3, 4 and 7 and the built `separators`, `resolvers`, `questions`. Tier Sonnet.

Frozen interface.

```
first_of(survivors) -> Candidate                  # the lowest key (L-S11): "first" everywhere; it carries no preference
peer_obligation(candidate, first) -> Obligation   # the candidate's obligation; for NONE, first's obligation with sign "open" (it constrains nothing)
verdicts(survivors, snapshot, scope_known) -> tuple[dict[str, str], bool]
    # (separation code of each survivor but the first against the first: "separating", "agreeing", "no_probe", "bounded"; True if any is bounded)
    # one separators.plan((first taken known,) + scope_known, generated, brief, ceiling) where each other survivor is a Generated of operator "reading", family "Reading", footprint (channels it can move), rival the peer obligation
site_questions(closed, ending, snapshot, scope_known, span_text) -> tuple[Question, ...]
    # rival states: separating is open_question (the site is open by construction: the survivors are what the sentence leaves undecided); agreeing equivalent; no_probe no_separator; bounded bounded;
    # resolvers.resolve without answers (every open_question is pending_teacher), resolvers.kappa, questions.questions; the questions have peers True and sentence span_text
confirm_question(candidate, span_text, snapshot, scope_known) -> Question   # a lone proposal-only survivor (L-S8): peers True, first line `The sentence "<sentence>" was read by the 4B only, as:`, then the candidate's restatement (`restatement.words` of its obligation) and "A: yes, this is what it means" / "B: no"; a yes is `answer_premise(site, n, candidate.id, authority)`, a no `answer_premise(..., yes=False)`
choice_of(question, letter, closed) -> str       # the candidate id the letter names: "A" is first_of(survivors); another letter, the first candidate id of that letter's rival ids
```

Rules. (1) The letters are assigned in the order `questions.questions` assigns them (A the first survivor, then one letter per distinct prediction), and the text of a peer question's first line is `The sentence "<sentence>" can mean:`; no line of it says which reading is the brief's. (2) `answers_for(question, letter, authority)` of a peer question is a ValueError: the caller uses `choice_of` and `reading_premises.answer_premise`. (3) The questions of a site are in κ order (descending), ties broken by `hypothesis_rank` (higher first), then by the site id. (4) A survivor set whose separation is `no_probe` for every other survivor is not asked: `ending_of` gives `abstain` and the report names it (the planner's own `no_separator`). (5) `scope_known` is the known obligations of the snapshot whose scope applies to the site's scope (`scope.applies`), the frozen set of the round.

Tests that must fail before the unit exists (the L1 site, closed over the premises of units 5 and 8 with `S1` and `C1` known):

| Case | Expected |
|---|---|
| `verdicts` of survivors `K(label)`, `K(name)` | the first is `K(label)` (its key sorts before `K(name)`'s, `l` before `n`); `K(name)` is `separating`; bounded False |
| `site_questions` | one question per separating probe (six for L1, each κ 1: `questions.questions` makes one per probe), in plan order; each has `peers` True and two readings A and B; the first line is `The sentence "add stores the amount under the item key." can mean:`; no text says "the brief's"; the first is `obj = Ledger()`, `obj.add('s0', 's1', 0)`, with A "the entries after the call is {'s1': 0}" and B "... {'s0': 0}" (probed 2026-12-09 with a `Generated` of operator `reading`, which the planner accepts although it is not in the registry) |
| the same with no `count` sentence (no observer reads `entries`) | still `separating` (probed): the planner reads the abstract state after the call, so the question is asked; that no public call observes the effect is Phase 2M's `unobserved` residual, reported as built |
| `answers_for(that question, "A", "person")` | ValueError |
| `choice_of(question, "A", closed)`; `choice_of(question, "B", closed)` | the first survivor's id; the other's |
| survivors `{NONE, X}` | the peer obligation of NONE is X's with sign `open`; the verdict is computed (not an error) |
| two peer questions of equal κ | ordered by `hypothesis_rank`, then site id |
| `confirm_question` of a lone formula candidate | a peer question with the two letters; its A is `answer_premise` yes, its B `yes=False`; no text says the brief's |
| `render` of a non-peer question | unchanged from before |

Built: `reading_ask.py` as the frozen interface gives it, and `questions.Question.peers` and `Question.sentence` (appended, defaulted), `questions.render` with a peer first line, `questions.answers_for` a ValueError for a peer question. Added beyond the interface, as the rows need them: `reading_ask.order_key(question, closed)` (the sort key of rule 3: `(-kappa, -hypothesis_rank, site id)`, the rank of a question being the highest rank among the candidates it names), `questions.is_confirmation` and the constants `PEER_YES` and `PEER_NO` (the readings of a confirmation question, which `render` and `choice_of` know it by; its `rival_ids` are the candidate and `choice_of` of either letter is that candidate, the caller deciding yes or no). The planner reads a rival only if it is `known` (a `proposed` one predicts nothing), so each peer is passed to `separators.plan` as a copy with status `known`, as `example_check._as_known` does; the first is the target taken known; where the first is NONE the target is the lowest other survivor's obligation with the sign `open` (`peer_obligation`), so that every survivor but NONE is a rival of it. The states are made over the target with the sign `open` (the site is open by construction). `Generated.rival.id` is the candidate id, so `choice_of` reads the letters' rival ids as candidate ids. Probed 2026-12-09: L1 gives six questions, the first with the calls `obj = Ledger()  # e0` and `obj.add('s0', 's1', 0)  # e1`, A `{'s1': 0}`, B `{'s0': 0}`.

#### 2L unit 12: `reading_conflict.py`, a certified nothing and the collision repair

Purpose. Design item 6, `certified_none`: no survivor is a named conflict with the causes that removed every candidate. Where the cause is an example against a reading, the conflict is Phase 2S's collision: the reading is admitted and the existing repair question asks which yields. Replaces: nothing (`contradicts_example` no longer sends a span down a rung).

Files. `uroboros/reading_conflict.py`, `uroboros/example_check.py` (`lift` gains the replay of the example's earlier calls for a step the floor does not determine: M-S10 of Phase 2M, changed by the lead's Q6), `uroboros/obligations.py` (`_validate`, below), `tests/test_reading_conflict.py`, `tests/test_example_check_state.py`, `tests/test_obligations.py`, the module row. Depends on. Units 3, 4 and 8. Tier Sonnet.

Frozen interface (pure).

```
ROUTES = ("collision", "ask", "hand_back")
Conflict(site_id, route, causes, admitted, detail)       # frozen. route in ROUTES (else ValueError); causes: the Removals; admitted: candidate ids; detail: text
conflict_of(closed, without_examples, lifted) -> Conflict
    # closed: the site's Closed (no survivor; ValueError if it has one: a site with a survivor is not a conflict); without_examples: the same site closed with no premise of source "example"; lifted: ids of the obligations example_check.lift made from the history examples
```

Interfaces fixed by the lead's decisions of 2026-12-09 (the unit blocked on each until it was decided).

1. **`lifted` holds ids.** An entry is the id of a lifted obligation (`<example id>.<event>`, as `lift` names it) or the id of a point example (a premise already: the caller adds it, since `conflict_of` is not given the examples). An example is **lifted** when an entry is its id or begins with its id and a ".". The example of a removal is read from the premise that made it: a premise of source `example` whose identity is `example:<id>`.
2. **A lifted step that rests on a default carries it in the existing field.** Its `Obligation` status is `interpolated` (a conclusion carries its weakest support), not a new field or a pair; `lift`'s signature is unchanged. `_lifted` no longer stops at a step that used a default (Q6: every history example is lifted); it stops only at a step the model does not pin (an earlier step not pinned: the later steps are not lifted). A step reached with no default stays `known`. Authority `brief`, provenance the example's lines, as before.
3. **`obligations._validate` permits status `interpolated` with authority `brief` and a half-open span** (`0 <= start < end`; with no span it is still a ValueError): a premise stated in the brief whose derivation rests on a default is interpolated, its weakest support (TrialLedger: interpolated rests on a default; the source stays the brief). `is_default` stays true only for authority `frame_default`, so a lifted step is never treated or suspended as a default. The frame default's rules are unchanged (`frame_default` is interpolated, with no span).
4. **`conflict_of`'s detail for a history example whose earlier calls no premise pins** is derived from its inputs: an example whose id appears in a removal's premise (identity `example:<id>`) but has no lifted obligation in `lifted` is named `example <id> not lifted: its earlier calls are not pinned`. No new input.

Rules, in the order they are tried (the order is the lead's decision; the rules are numbered as the design numbered them). (3) `without_examples` has no survivor (the sorts, the rulings and the answers conflict among themselves): route `hand_back`, the detail names every removal's cause as `<candidate> removed by <premise>: <cause>`, joined by `"; "`. (2) `without_examples` has two or more survivors: route `ask`: the site is asked among them (unit 11) and closed again with the answer and the examples. (1) `without_examples` has exactly one survivor `s`, and every removal of a candidate by an example premise is of an example in `lifted` (a point example is a premise already, and is in `lifted` by its own id), and an example removed `s`: route `collision`, `admitted` `(s,)`: the run admits `s`'s obligation with its status, beside the example's premise, and Phase 2S's partition finds the collision and `op_repair` asks the repair question; the example is never silently preferred. (4) Every history example is lifted (Q6, decided): `lifted` is computed by `example_check.lift` and, for a step whose before-state the floor model does not determine, by replaying the example's own earlier calls under the admitted reading (readings taken known, frame defaults included, a step that rests on a default `interpolated`); a step still not lifted (its earlier calls are not pinned by any premise) leaves the example a test, and a conflict only that example causes is route `hand_back` with the detail of interface 4 (and, with exactly one survivor that no example removed, the detail `no example removes <s>`). In every route the `causes` hold every removal of every candidate (`closed.removals`), so that the person's reason is complete.

Tests that must fail before the unit exists (`Ledger` with S1, C1 and the sentence L2 "add stores the amount under the item label." (`label` is an INPUT token: the mention ruling leaves only the `label` key) and the crossing example, which a reader of the brief would take as keyed by `name`):

| Case | Expected |
|---|---|
| L2 with the crossing example | the site is `certified_none` (the example removes the only survivor of the rulings); `conflict_of(...)` route `collision`, `admitted` the `label` candidate, `causes` holding the example's removal |
| the run's partition over that admitted reading and the lifted example | a collision region; `op_repair` gives a repair question whose rivals include the example yields, `yield_on_region:x1.e4:region/C1:2` (the corrected literal, the lead's decision: the rival id is `yield_on_region:<member id>:region/<pin id>:<k>`, the pin being C1 and the lifted example `x1.e4` the second member), and `yield_on_region:C1:region/C1:1`; the rendered question says "allows no outcome for these calls" (`tests/test_contract_acceptance.py` check 3b is the same shape) |
| L1 with the crossing example | not a conflict: the example removes `K(label)` and the site is `resolved` on `K(name)`, known; `conflict_of` is a ValueError |
| a synthetic site: strict premises remove `a` and `b`, another removes `c`, no example premise | route `hand_back`; the detail names the three removals' premises and causes |
| a history example whose step's before-state the floor does not determine but whose earlier calls are pinned (the Store's `put`, `drop`, `size` example) | `lift` gives the step with status `interpolated`, authority `brief`, not a default; route `collision` |
| a history example whose earlier calls no premise pins | route `hand_back`, the detail `example x1 not lifted: its earlier calls are not pinned` |
| the reading-only closure plural | route `ask` |
| the rule order and the edges | no survivor without the examples is `hand_back` though an example removed something; one unlifted example among lifted ones is `hand_back` naming only it; a point example's own id counts as lifted and `x10.e2` is not `x1`'s; a survivor no example removed is `hand_back`; `ROUTES`; `Conflict` frozen |

Changed tests (listed, the unit's rule 2 and 3). `tests/test_example_check_state.py::test_a_step_whose_state_rests_on_a_default_is_not_lifted` is replaced by `test_a_step_whose_state_rests_on_a_default_is_lifted_interpolated_and_is_not_a_default`, with `test_a_step_whose_construction_is_not_pinned_is_not_lifted` and `test_the_steps_the_floor_determines_stay_known_when_a_later_one_rests_on_a_default`. `tests/test_obligations.py::test_interpolated_with_the_brief_is_still_refused` is replaced by rows for the newly allowed pair (brief with a span is valid; with no span or a span that is not half-open is refused; `is_default` false; the frame default's rules unchanged), and `test_history_obligation_same_validation_as_obligation` no longer expects a ValueError for a brief history obligation with a span and status `interpolated`.

#### 2L unit 13: `reading_doubts.py`, the confirmer's dissent as a doubt

Purpose. Design item 8: the confirmer can no longer make anything known; its dissent is a doubt that can cost the person a question and can never decide a thing true or false. Replaces: `confirm_acts`' sending of spans one rung down (there is no rung), and its `FACT` shown to a reader.

Files. `uroboros/reading_doubts.py`, `tests/test_reading_doubts.py`, the module row; `confirm_acts.py` is not changed here (it still serves the loop until unit 14 replaces it, so that this unit adds and removes nothing and the gate stays green). Depends on. Units 3, 4 and 7 (the tests close sites and call `ending_of`). Tier Haiku.

Frozen interface (pure).

```
Doubt(site_id, kind, quote)                         # frozen; kind: a confirm.CLASSES member; quote: the dissent's brief quote or restatement quote
doubts_of(result, brief, unit_obligations, sites) -> tuple[Doubt, ...]
    # result a confirm.ConfirmResult; sites: the unit's reading_neighborhood.Site tuple. () for a result whose code is not in confirm.CLASSES.
    # the doubted sites are every site of every span that confirm_acts.acts(result, brief, unit_obligations).spans names (a quote only in an example names every span of the unit, as acts decides)
withdrawn(doubts, site_id) -> bool                  # the site's complete reading has lost its standing
ring_for(doubts, site_id) -> tuple[str, ...]        # RING_FAMILIES, or every family of the registry (rivals.registry()) but "repair" and "backstop" when the site is doubted
```

Rules. A doubt **removes no candidate and confirms none**. Its three effects, applied by the loop (unit 14) when it closes the site again: the site's `read_ruling` premise is not held (the complete reading no longer removes what differs from it; the site's own window's token rulings are held instead, so that what the sentence's words state still narrows); the neighborhood is made with `ring_for` (the wide ring); the 4B's clauses and formula proposal are asked for the site (L-S12). A site that the remaining strict premises still leave with one survivor stays `resolved` and the doubt is only recorded. `confirmed`, `abstained`, `unattested` and a writer fault give no doubt.

Tests that must fail before the unit exists (the Pantry brief P1 with C1-like sentences; a scripted `ConfirmResult`):

| Case | Expected |
|---|---|
| an `addition` dissent whose attested lines hold the obligation of span `s1` | one `Doubt` per site of `s1` |
| an `omission` whose brief quote lies in span `s2` | doubts at the sites of `s2` only |
| a `contradiction` | doubts at the sites of both sets of spans |
| `open_but_decided` and `decided_but_open` | as `omission` and `addition` |
| a brief quote only in an example block | doubts at every site of the unit |
| `confirmed`, `abstained`, `unattested`, a writer fault | `()` |
| `withdrawn(doubts, site)` for a doubted site; for another | True; False |
| `ring_for` of a doubted site | every family of `rivals.registry()` but `repair` and `backstop`; for another, `RING_FAMILIES` |
| a doubt on C1's site, the site closed again with no `read_ruling`, the window's token rulings and the wide ring | one survivor (`resolved`, `known`); the doubt is in the record and removed nothing (corrected 2026-12-09, not as written: the row named P1's site, whose token rulings do not order its key and value, so they leave two survivors, see the next row; C1's rulings leave one) |
| a doubt on P1's site, the site closed again with no `read_ruling` and the window's token rulings (corrected 2026-12-09, not as written: the rulings `mentions` of `amount` and `name` do not order them, so the token rulings leave the two key orders, and the wide ring adds ring-only rivals that no token ruling removes: three survivors) | `ask`: the person is asked; nothing was removed by the doubt, every removal is a token ruling's |
| a doubt on a site whose token rulings leave several survivors | `ask`: the person is asked; nothing was removed by the doubt |
| `confirm_acts.acts` | unchanged by this unit (the spans and obligation ids it gives are what `doubts_of` reads) |

#### 2L unit 14: the one loop (`state.py`, `next_move.py`, `run.py`, `cli.py`, `record.py`, `episode.py`, `report.py`, `budget.py`, `confirm_acts.py`, and the tests that build a `State` or `Instruments`)

Purpose. Design items 8 and 10: the state holds each site's closure and ending in place of each span's ladder; the `read` move closes the sites; the 4B's clauses and formula proposal are asked only where L-S12 says; the confirmer audits each decided unit and its dissent is a doubt; the person's answer to a closure question is a premise; closure is re-run in rounds to a fixed point. It is one commit, because the state, the controller, the loop, the instruments and the tests that build them change together and the gate (`scripts/ci_local.sh`) must pass on the exact tree: a state with no ladder and a loop that still builds one cannot both be committed. Replaces: `SpanReading`, `RUNGS`, `next_rung`, `abstained`, `abstention_settled`, `pending_spans`, the reread flag, `next_move._reading_need`, `_formula_need`, `_reread_pairs`, `_abstention_need`, `_abstention_pair`, `_ask_abstained`, `run._read_span`, `_rung_reader`, `_rung_clauses`, `_rung_formula`, `_judge_abstention`, `_review_abstention`, `_review_one`, `_mark_reread`, `_promote`, the confirmer's promotion of a unit's readings to `known`, `confirm_acts.FACT` and `Acts.text`, and the `review` and `review_abstention` fields of `run.Instruments`.

Files. `uroboros/state.py`, `uroboros/next_move.py`, `uroboros/run.py` (`Instruments` loses `review` and `review_abstention`; `read_code`, `read_gse`, `clauses`, `propose`, `confirm`, `lexicon` and `registers` stay), `uroboros/cli.py` (`real_instruments`), `uroboros/record.py`, `uroboros/episode.py`, `uroboros/report.py`, `uroboros/budget.py` (`after_reading` and `reading_exhausted` are not called; they are deleted in unit 15), `uroboros/confirm_acts.py` (the docstring says the acts are the spans a dissent names; `FACT` and `Acts.text` are removed), and in the same commit every test and fixture that builds a `State` or an `Instruments`: `tests/ladder_fakes.py`, `tests/state_fixtures.py`, `tests/test_acceptance.py`, `tests/test_contract_acceptance.py`, `tests/test_two_sign_acceptance.py`, `tests/test_reader_register_acceptance.py`, `tests/test_state_acceptance.py` and the unit tests of `state`, `next_move` and `run`, changed as the table under Acceptance of Phase 2L says. Depends on. Units 4, 7, 8, 9, 11, 12 and 13. Tier Sonnet.

Frozen interface.

```
SiteReading(site, neighborhood, closed, ending, proposals, doubts, conflict)
    # frozen. site: reading_neighborhood.Site; neighborhood: Neighborhood; closed: reading_closure.Closed; ending: reading_endings.Ending;
    # proposals: ("clauses", "formula") asked so far for this site, in order; doubts: the Doubts naming it; conflict: reading_conflict.Conflict | None (only for certified_none)
State.sites: tuple[SiteReading, ...]        # replaces State.readings
State.facts_digest: str                     # the digest of the premises and candidates the sites were closed on, so that a changed premise is a new reading
site_obligations(state) -> tuple            # the resolved obligations in site order, numbered <span id>.<n> (L-S1), each reading_neighborhood.resolve_obligation of the survivor at its status
decided(state, span_id) -> bool             # every site of the span has the ending resolved (a resolved NONE counts), or certified_none routed to collision or ask
undecided_spans(state) -> tuple[str, ...]   # the spans that are not decided, in brief order (replaces unconfirmed_spans)
units_due(state) -> tuple[str, ...]         # a unit is due when its spans are decided and no Confirmation at the digest of its restatement holds: the audit of L-S13
confirmed(state) -> tuple                   # unchanged: the obligations with status known or interpolated
```

Rules for the loop (`run.py`).

1. **The deterministic step.** For each span with no site facts: `instruments.read_code(brief, span, number_from=1)` gives its `Reading`; `reading_neighborhood.sites(...)` and `neighborhood(...)` give its sites; they are facts of the run (`Run.sites`). A `Reading.values` (abstract values) is `known` when every site of its span is `resolved` known (the reader read the holding sentence whole, a strict source; the confirmer no longer promotes them), `proposed` before.
2. **The premises of a site**, built in `assemble` (a pure function of the facts): `reading_rulings.read_ruling` for a site with `reading` that no doubt has withdrawn; `reading_rulings.rulings_of_tokens` over the site's window for an open site and for a withdrawn read site; `affirm_none` for a `non_bearing` site; `reading_premises.sort_premise`; one `example_premise` per compiled example of the brief; `answer_premise` for each answer given to the site; the hypotheses of `reading_tellings` for the site's unit. `Snapshot(brief, examples, known, ceiling)` with `known` the base (L-S6): the resolved obligations of the closure of every site with no example premise, and the brief's declared abstract values.
3. **Rounds** (L-S6). First every site is closed with no premise of source `example`: the resolved ones are the base. Then every site is closed with all its premises, the examples reading the base; `ending_of` with `reading_ask.verdicts` for the sites with two or more survivors and `bounded` the neighborhood's, or true when `undecided_examples` is non-empty or the bound `1 + (the total number of candidates)` was reached with a site still changing. A new answer repeats the second closure. Memoized on the digest of its inputs, as `_rivals_and_plan` is.
4. **The 4B's proposals** (L-S12). The `read` move, for a site with a warrant, calls `instruments.clauses` (then `read_clauses`, then `reading_proposals.from_clauses`), and only if the site still ends `silent`, `abstain` or `certified_none` or is doubted, `instruments.propose` (then `checker.check`, then `from_formula`); each reply and its candidates are facts; the site's neighborhood is `with_proposals`. A writer fault of either (the model client's `reply_incomplete`, `unavailable`) stands as it did: the instrument's `remeasure`.
5. **The audit.** `_confirm_due` is called as before for each unit due; the result is a `Confirmation`; `doubts_of` gives the `Doubt`s, kept in `Run.doubts`. `confirmed` and `abstained` are recorded and promote nothing. The example check is no longer called before the confirmer: examples are premises. (Corrected 2026-12-09, not as written: `example_check.check` is still called for the unit, only for its `not_decidable` and `defeats_default` findings, which are recorded as `Confirmation`s of source `example_check`, block nothing and are what suspends a frame default; a `contradicts_example`, `bounded` or `unsupported_query` finding gates nothing.)
6. **Answers.** A closure question's answer is `reading_ask.choice_of` and `reading_premises.answer_premise` (authority the run's); the run logs it as an `answer` entry with the question's text, the site and the candidate. A rival question's answer goes as built.
7. **Certified nothing.** A `certified_none` site's `conflict_of` is computed with `without_examples` (the site closed again with no premise of source `example`) and `lifted` (`example_check.lift` over the examples). Route `collision`: the admitted candidate's obligation is added to the run's obligations beside the lifted examples. Route `ask`: the site is asked among the `without_examples` survivors. Route `hand_back`: the run hands back with the conflict's text.
8. **The record and the episode.** Each site's closure is an entry: `closure` with the site id, the candidate count and `bounded`, each removal as (premise id, candidate id, source, kind, cause), the `withheld` removals in the same form (the lead's decision, 2026-12-09: a default's removals that took no effect), the survivors, the statuses, the ending and its detail, the alternatives; the `Doubt`s and the proposals asked are entries too. The episode validates as before: the state delta of a step names the sites whose ending changed. `report.py` lists, per span, the sites with their endings, the removals that decided each (the causes), what rests on a proposal (nothing is known by it), the doubts, and `abstain`, `silent`, `proposed_only` and `bounded` sites as named residuals; it names the `withheld` removals of a site as defaults that did not narrow; it never shows a score to the writer.
9. **`cli.real_instruments()`** no longer builds a reviewer; the GSE subprocess stays (`read_gse`), called with the formula proposal (L-S12), and its result gives no candidate until a producer maps its propositions to obligations (unit 9, the lead's decision, 2026-12-09); `unread` and `partial` add nothing.

Rules for `next_move`.

1. `read` is eligible when a span has no SiteReading yet (the deterministic reading is not yet taken), or a site's ending is `silent`, `abstain`, `certified_none` (route not `collision`) or has a doubt, and the 4B source named in L-S12 has not been asked for it at this `facts_digest`, or a unit is due for its audit. The warrant pairs are `("closure", <ending code>)`, `("confirmer", <class>)`, and as before `("solver", "unsupported_query")`. A span all of whose sites are `resolved` is read no more. (Corrected 2026-12-09, not as written: a doubted site that ends `resolved` or `ask` asks the 4B nothing, as L-S12 says; the 4B is asked for a doubted site only when it ends `bounded`. A span whose reading gave no site, a holding sentence that only proposes an abstract value, is read when the brief holds a value whose provenance is that span, and its values are known at once: every site of it, none, is resolved known.)
2. `ask` keeps its order: `_ask_repair`, `_ask_conflict`, `_ask_ruled_out`, `_ask_residual`; then `_ask_closure_conflict` (a `certified_none` routed `hand_back`: the text of the conflict, handed back), `_ask_silent` (a site `silent` after the 4B was asked: the sentence is handed back to be restated, naming it), `_ask_proposed` (a `proposed_only` site: the one yes-or-no question of unit 11, "stated by the 4B only"), `_ask_question` (the closure questions of the `ask` sites, among the rival questions: one per separating probe, in κ order, ties by `hypothesis_rank`; the move puts the first, and the answer closes its site).
3. `abstain` and `bounded` endings are named residuals the report and `deliver` carry; they do not block a delivery that does not rest on them, and a delivery that would is a `hand_back` naming them. (Fixed 2026-12-09, the lead's reading where the rule is silent: a delivery rests on an `abstain` or `bounded` site when an obligation it is held to has that site's span as its provenance, because the sentence is only partly read and the code answers to the part that was; `deliver` and `hand_back` both carry every site residual. The second closure reads the base of L-S6 only, so it is one pass per closing and no result is fed back; the bound `1 + total candidates` is then never reached with a site changing.)
4. The reading budget has no counter: the 4B is asked at most once per site per source and at most once more per doubt (L-S12), so the reading is bounded by the sites.

Tests that must fail before the unit exists (through the real loop, the instruments scripted, each scripted instrument failing the test if called where it should not be; P1, L1, L2, C1, S1):

| Case | Expected |
|---|---|
| P1 through `run.drive` | the sites close in the first round, `resolved` known; `clauses` and `propose` called 0 times; the audit calls `confirm` once per unit; the obligation is known before the audit returns |
| the same with `confirm` scripted `confirmed`, and again scripted `abstained` | the same obligations, the same statuses |
| the same with `confirm` scripted to dissent (`addition`) | the obligation stays known; a `Doubt` is recorded; the site is closed again with the wide ring and the window's token rulings; it stays `resolved` (the tokens decide) |
| L1 | the site ends `ask`; the questions are one per separating probe, the first put with κ 1; no `clauses` call; with the answer scripted `A` the site closes `resolved` on `first_of(survivors)`, authority recorded |
| a site that ends `silent` | `clauses` is called once, then `propose` once; if neither adds a candidate: handed back naming the sentence |
| a formula candidate that no strict premise rules or removes, beside NONE (corrected 2026-12-09, not as written: L-S11 governs; the planner finds the candidate agreeing with NONE and NONE, of a deterministic origin, represents the class) | the site ends `silent`; nothing the 4B proposed is `known` or a premise; where it is the lone survivor of the strict level (NONE removed by a bearing ruling) the site ends `proposed_only` and is asked yes or no |
| L2 with the crossing example | the site is `certified_none`, route `collision` (the example lifts to a known point obligation, `x1.e4`); the collision is the partition's and the repair question is asked |
| the state of P1 closed | `State.sites` one `SiteReading`, ending `resolved`, `known`; `site_obligations` the obligation `s1.1`, `eq(after.quantities, put(before.quantities, name, amount))`, known, provenance the brief span |
| a state with one site `silent` and no proposals asked | `next_move` is `read` with the warrant `("closure", "silent")` |
| the same after the clauses and the formula were asked and still `silent` | no `read`; `ask` hands back naming the sentence |
| a site `proposed_only` | `ask` puts the yes-or-no question of unit 11 (corrected 2026-12-09, not as written: its words are "was read by the 4B only"; "stated by the 4B only" is the ending's detail); the answer yes closes the site `resolved`, `known`, authority the run's; no is a removal of that candidate |
| a site `abstain` | named as a residual; no question |
| `decided`, `undecided_spans` of a brief with one ask site | the span is undecided |
| `units_due` with a decided unit and no confirmation; with one at the digest | the unit; none |
| `Instruments` | has no `review` or `review_abstention` field and keeps `read_gse`; `State` has no field `readings`; `state` has no `RUNGS` |
| the record of a run | holds a `closure` entry per site with every removal's cause; `jsonable` round-trips it |
| the episode of P1 | validates; no step names a rung |
| `confirm_acts.acts` | the same spans and obligation ids as before; no `FACT` |
| the whole suite | passes, with the five acceptance files changed as the table under Acceptance of Phase 2L says |

#### 2L unit 15: what is retired

Purpose. Design item 10 and the lead's "no parallel path": after this unit no ladder, no per-span reviewer, no abstention check, no use of GSE as the reviewer's cross-check and no confirmer promotion remains. Replaces: the listed items and every test of them. A function with no caller after unit 14 and no test but its own is deleted; the unit lists what it deleted, by `grep`, in its commit message.

Files. `uroboros/review.py` (the call path no longer called after unit 14: `review`, `review_abstention`, `review_messages`, `abstention_messages`, `review_schema`, `example_turns` and their prompt text; `render_proposal`, `input_names` and `ReviewResult` stay while anything imports them, which `grep` decides, and the module keeps only those), `uroboros/budget.py` (`after_reading`, `reading_exhausted`, the `reading` counter's use), whatever `grep` finds in `state.py`, `next_move.py`, `run.py` and `confirm.py` that no code calls after unit 14, `uroboros/codes.py` and every test that asserts the count (`tests/test_codes.py`, `tests/test_reader_register_acceptance.py`, `tests/test_state_acceptance.py`; found by `grep -rn "140\|len(codes.TABLE)" tests/`): the Independent reviewer's three rows go and the count is 140 to 137, the code table of this document, `docs/SEMANTIC_COMPUTER.md`'s rows for them, the tests of every deleted function. Depends on. Unit 14. Tier Sonnet.

Rules. `scripts/ci_local.sh` passes on the exact tree. The Sign, Partition, Frame default, Closure and all other rows are unchanged. The remedies and consumers of the rows listed under Codes Phase 2L adds are rewritten in the table and in `codes.py`. No test of a retained module is deleted; a test of a retired behaviour is deleted with it and the commit says which.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `review.review`, `review.review_abstention`, `budget.after_reading`, `budget.reading_exhausted` | absent |
| `len(codes.TABLE)`; `codes.codes_of("independent_reviewer")` | 137; the source is absent (the GSE source stays) |
| a scan of the package for `"Functions to write:"`-style leftovers is 2K's; here a scan for the identifiers above | none |
| the suite | passes; the deleted modules' tests are gone |

#### 2L unit 16: the documents

Purpose. The rows of this phase and the rules that changed, in the documents that state them.

Files. `docs/BUILD_SPEC.md` (the module rows of Phase 2L marked `built`; the code table's rows (units 2 and 15); the Order and Tiers lines; the Budgets bullet "Reading"; Phase 2K's text as in this section; the Phase 2C status table, ladder and unit 20 and 21 text marked superseded by this phase), `docs/SEMANTIC_COMPUTER.md` (the Independent reviewer's rows removed with their codes, the GSE reader's `structured` remedy rewritten as a candidate of origin `gse`, the Controller's moves table `read` row and Parts item 8 rewritten to the loop of unit 14, the Closure row kept), `docs/INTENT_LANGUAGE.md` (the Reader section's paragraph on GSE proper rewritten: a proposal source, Q5). `docs/rulings.md` and `docs/SESSION_USER_PROMPTS.md` are never touched by a worker. Depends on. Unit 15. Tier Haiku.

Tests. None of its own; `tests/test_codes.py` and the documents' consistency checks pass unchanged.

#### 2L unit 17: the acceptance of the phase

Purpose. Show, deterministically and through `cli.main` as `tests/test_contract_acceptance.py` does, that a sentence with an unread word still narrows, that the Pantry resolves with no 4B and no new lexicon entry, that the two-str-parameter variant asks one question, that an example removes candidates with a recorded cause, that the 4B never makes anything known, and that closure is independent of order. Prompt 246: "Show that changing the contract changes what it derives, tests, and repairs on an unseen variation."

Files. `tests/test_closure_acceptance.py` (the five acceptance files were changed in unit 14, as listed under Acceptance). Depends on. Unit 16. Tier Sonnet. The instruments are scripted as the earlier acceptance tests script them; the 4B's clauses, formula proposal and confirmer fail the test if called where they should not be; everything else is real.

See Acceptance of Phase 2L.

#### Acceptance of Phase 2L

All through `cli.main` with the real planner, solver, closure, operators, separators, partition, observer, compiler, admission and record; the scripted instruments are the confirmer (as stated per check), the writer (a scripted sequence), `clauses` and `propose` (failing the test if called), and the real `read_code` with the shipped seed lexicon.

1. **The Pantry resolves with no 4B and no new lexicon entry.** Brief: the `Pantry` frame, S1-like "Pantry starts empty.", P1, and C1 as "count returns the amount stored under the name.". The lexicon is the shipped seed, unchanged (its Merkle root is asserted). `clauses` and `propose` are called 0 times. The site of P1 is `resolved`, status `known`; its obligation is `eq(after.quantities, put(before.quantities, name, amount))`; the record's closure entry for it holds the removals of the ill-sorted fills with causes that name the declared sorts, and the removal of `NONE` by `channel in {state}`; the other sites are as the reader reads them. The run's delivery is as for any known contract.
2. **A sentence with an unread word still narrows.** P2 ("item key": `item` and `key` unread, the key named by no token) in `Pantry`: `resolved` on the same obligation, known, resting on the declarations alone (the removals of its rivals are by `sorts` and by the token rulings, none by a 4B); the report names the unread words as ruling nothing.
2b. **A conditional sentence with an unread word in a clause that is not the condition resolves by closure; one inside the condition asks.** B4 in `band` ("band quietly returns 0 when n is at least cap.", checked 2026-12-09: the outcome parser reads `result == 0` at `returns`, the condition parser reads `ge(n, cap)`, `quietly` lies in neither): `clauses` and `propose` called 0 times; the site is `resolved`, `known`, `result == 0` under `ge(n, cap)`; the removals are recorded with causes (`sign in {required}`, the bindings of `at least`, NONE by `channel in {return}`; the condition clause read is the generator's one applicability seed, so the loop builds no `condition_ruling` premise and the ring's other applicabilities are removed by the bindings); `quietly` rules nothing; the lexicon's Merkle root is unchanged. B1 ("band returns 0 when n is nearly at least cap."): the clause's `operator` and `binding` rulings are defaults (L-S15); the strict level leaves the 12 comparisons that name `n` and `cap` (six comparators in two operand orders); the default level leaves `ge(n, cap)` alone, status `interpolated`; the ending is `ask` with the 12 strict survivors, the detail naming the default; no `clauses` call; the questions are one per separating probe, the first is put; with an answer scripted the site closes `resolved` on the chosen applicability, `known`, authority the run's.
2c. **A conditional sentence that cannot be resolved asks.** B2 ("band returns 0 when n is nearly large."): the site ends `ask`; the generator's 18 survivors are every comparison that names `n` (no token says which), beside the ring's own candidates, which the unread clause cannot rule out (unit 7); the questions are one per separating probe in κ order, the first is put; no `clauses` call; with an answer scripted the site closes `resolved` on the chosen applicability. B3 ("band returns the mystery when n is at least cap.", the condition read, the outcome unread): the applicability is the one seed of the clause as read, `ge(n, cap)`, and the site ends `ask` between `result == n` and `result == cap` (the generator's two survivors, beside the ring's `result == result`).
2d. **START and KEEP seeds.** T1 ("Pantry starts totally empty.") in `Pantry`: one site, `resolved` known on `after.quantities == {}` at the constructor, the removals recorded (NONE by `channel in {state}`, the other signs by `sign in {required}`).
3. **The two-str-parameter variant asks one question.** L1 in `Ledger` with S1 and C1: the site ends `ask` with two survivors `K(name)` and `K(label)`; the move is `ask`; the questions are one per separating probe (six, each κ 1), the first is put, its first line `The sentence "add stores the amount under the item key." can mean:`, no text says "the brief's"; no `clauses` call. Scripted answer `B`: the site closes `resolved` on the chosen candidate, status `known`, authority the run's, and the answer is in the record with the question's text; no second question is put. Without the C1 sentence the site still ends `ask` (the planner reads the abstract state after the call) and the effect is named `unobserved` as Phase 2M names it.
4. **An example resolves it instead.** L1 with the crossing example (add("a","b",3); add("b","a",1); count("a") returns 3): the example removes `K(label)`, the cause names the example's lines; the site is `resolved` on `K(name)`, known; no question is put.
5. **A contradicting example removes candidates with a recorded cause, and a conflict is a collision.** L2 ("item label") in `Ledger` with the crossing example: the rulings leave only `K(label)`, the example removes it, the site is `certified_none` with the causes of the rulings and of the example; the route is `collision`; the repair question is asked (the example yields, the sentence yields); the answer is a known obligation with its authority.
6. **A 4B proposal never becomes known by itself.** `propose` scripted to give an admitted entry whose obligation is in no neighborhood and which no strict premise removes, beside a generated candidate: the site ends `silent` (the planner finds the candidate agreeing with NONE, which represents the class: unit 14, corrected 2026-12-09), or, where it is the lone survivor of the strict level, `proposed_only` and asked yes or no, never `resolved` on the 4B's until the person answers yes; the entry's obligation is never a premise (`state.confirmed` does not hold it); with the confirmer scripted `confirmed` the same. A proposal that the sentence's tokens contradict (a candidate that mentions no `amount`, for a sentence that names it and states nothing else: the expression subset has no `effect` remove form) is removed with the cause of the ruling.
7. **The confirmer no longer decides status.** Pantry as in 1 with the confirmer scripted `confirmed`, then `abstained`, then an attested `addition`: the obligations and statuses are the same in the three runs; in the third a `Doubt` is recorded and the site stays `resolved` (the tokens decide); the confirmer's call count is one per unit.
8. **Closure is independent of order.** A test over every ordering of six premises of one site (the sorts premise, three token rulings, an example, an answer), and of the candidates, gives one `Closed` (unit 3's test, here through the run's own premise builder); two runs of the same brief give a byte-identical record of the closures.
9. **The earlier phases' acceptance still passes, or each change is listed.** The five acceptance files pass with the changes listed below. `tests/test_codes.py` counts 137 (140 between units 2 and 15).
10. **Procedure, not a gate (the lead).** The held-out evaluation of this phase (Held-out evaluation, above), and the corpus re-run: a report of the sites by ending, the questions per brief, and the spans the old ladder read that the closure does not resolve, and the reverse. Never a target ("It's not an engineering "build target", it's a sanity check").

**The tests of the five acceptance files that change, and why.** Every builder of `run.Instruments` in them stops giving `review` and `review_abstention` (the fields are gone; `read_gse` stays, scripted unread as before) and gives readings through a scripted `read_code` where it gave them through a scripted `propose` that the scripted reviewer confirmed (a 4B reading is no longer known), which is a change of the helper (`ladder_fakes`, `build`, `confirming_review`, `dissenting`, `abstentions`), not of each claim.

| File | Tests | Change and why |
|---|---|---|
| `tests/test_acceptance.py` | all 16 | The readings the tests supply move from `propose` plus the confirming reviewer to a scripted `read_code` (a reading the deterministic reader read whole is a strict premise: known at closure). Assertions on `review` and `review_abstention` calls are removed. `test_an_unlifted_history_is_refused_by_name_read_again_and_never_reaches_the_writer` is rewritten: an unlifted history proposed by the 4B is a candidate no strict premise removes and the site is `proposed_only`, handed back; the sentence of its claim ("never reaches the writer") holds. `test_a_worked_example_settles_only_its_own_history` and the derivation pairs keep their claims. |
| `tests/test_contract_acceptance.py` | `test_check_1_*` (5) | Unchanged in claim. |
| | `test_check_2_*` (6) | The first two rungs are no longer a ladder: "no span is read by the first two rungs so the formula rung reads them all" becomes "the closure reads them with no 4B call where it can, and the formula proposal only where the site ends `silent`"; "the confirmer removes sentence 1 with an attested quote and the run asks the collision question" becomes "a dissent is a doubt; the collision question comes from the example and the reading, as before"; "with the confirmer confirming at once the obligation is known" becomes "known at closure, the confirmer changes nothing". |
| | `test_check_3_*` (3) | Unchanged in claim (the restatements, obligations, tests and requests differ in the changed clause only). |
| | `test_check_3b_*` (5) | "a reading that contradicts an example is refused ... the confirmer is not called" becomes "the example removes the candidate with its lines as the cause"; "the span moves to the clauses rung which is shown the refusal in full" is deleted (no rung); the point example, the consistent readings and the collision with a repair question keep their claims. |
| | `test_check_3c_*` (8) | Unchanged in claim; `test_check_3c_iii_a_reading_that_returns_0_for_a_negative_n_contradicts_the_raising_example` reads "removes the candidate". |
| | `test_check_4_*` (4) | "a planted addition is dissented with an attested quote, the span is read again and the obligation is not known" becomes (the lead's restatement, Q3) "a planted addition **from the 4B** (a candidate only the 4B proposed) is `proposed` and never known, whatever the confirmer says; a dissent from a reading the reader read whole records a doubt, the status is unchanged and the site is closed again with the wide ring"; the unattested quote and the omission-in-an-example claims keep their meaning (no doubt; every span of the unit is doubted, the example untouched). |
| `tests/test_two_sign_acceptance.py` | all 7 | The readings and the abstentions are supplied through `read_code` (a `non_bearing` reading affirms NONE); the abstention check's scripted verdicts are removed; "a unit is due only when each span attributed to it is read or its abstention confirmed" becomes "when each of its spans is decided". Claims unchanged. |
| `tests/test_reader_register_acceptance.py` | `test_check_1_*` | "each span is read by the first rung and no other rung is asked" keeps its claim (no `clauses`, `propose`, `review` call); "the unit is confirmed once on the restatement" becomes "audited once". |
| | `test_check_2_*` | "rung 1 refuses each over the first word the lexicon does not hold" becomes "the reader refuses each whole and the closure reads what its tokens state"; "the clauses rung is asked for each and then the ladder goes on as before" becomes "the clauses are asked for the sites that end `silent`, once, then the formula proposal once". |
| | `test_check_3_*`, `test_check_4_*` | Unchanged in claim. |
| | `test_check_5_the_code_table_count_is_133` | the count is 140 from unit 2 and 137 from unit 15; unit 14 changes neither the assertion nor its number. |
| `tests/test_state_acceptance.py` | `test_1_*` ... `test_9c_*` | Unchanged in claim; the `never("review")` and `never("review_abstention")` guards are removed with the instruments; `test_3_an_example_that_contradicts_a_default_defeats_it_and_the_unit_is_confirmed` reads "...and the unit is audited"; `test_10_the_code_table_count_is_133` is 140 from unit 2 and 137 from unit 15 (unit 14 leaves the number as it is). |

Not shown here and left to the held-out procedure: that the seeds cover the sentences of the corpus (eight outcome labels and single-clause conditions: unit 7; BETWEEN, OTHERWISE and multi-operation arithmetic are outside them), and that the ring and the mention rulings (L-S5, L-S9) ask no more questions than the old ladder let pass.

### Phase 2K: the realization scaffold

Between Phase 2M and L8. It gives the writer's side of the one loop its structure back: the body of each function is built from the confirmed premises by fixed rules, with no model, and the 4B is asked only for the holes the premises warrant and for finite choices. Its units are built on the working core, in the order below, by the rules of the build above. It changes what `construct`, `reconstruct` and `repair` ask of the writer; it adds no move and changes no other source ([SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), The realization scaffold, is the design; [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md), What an operator is, is the reading of the operators it rests on).

Rohan, 2026-12-07, on recovering the scaffold (the contract-history report: archetype catalogue, `ast_template` holes and choices, decode-time schema and scope, the 4B picking shapes; the collapse traced to the 11-29 invented receiver wire; the 12-04 restart rebuilt without the scaffold). Asked whether the lead was clear enough to spec it, the lead said not yet and put three questions. His answers: "1. Really look into what was working connected to my words. The idea was to keep it to an AST subtree design, then I allowed some *warranted* hole-filling of specifics to cover an imperfect AST construction pipeline to encode the spec. Consider this from the underlying approach to information theory in Detective and its knowability paper 2. Derived from someplace principled. We should have that, considering what these projects are and how they were working at one point. 3. I think not. I'd like you to re-read "semantic operators" in light of you having just read the "knowability" paper and also "communicating determinism" before you do that. I'm concerned that "Semantic operators" does not describe the thesis accurately, and this was the source of a lot of the drift". Earlier the same day: "This was how it worked before, something was broken by the other agent during the "semantic operators" refactor. I had built a rather specific contract, down to the level of specific contracts for functions and type-binding and whatnot."

On the lead's re-reading of SEMANTIC_OPERATORS (an operator is its footprint; the thesis's object is which outcomes at which inputs the contract leaves undecided; the text-rewrite families are at most a generator; "One instruction. No menu." misapplied Communicating Determinism §6 to the writer): "Yes, I believe so, but I would also like you to briefly study where the "taste" elements of detective are described more formally. They weigh upon the information theory element of this part as well, in a way". On the lead's reading of Detective's formal taste theory as bearing on the scaffold (enumeration fidelity, regime conversion, Law 4 "statistical components rank, never fence, never emit content", no gate no arc, the admission law, one shared dictionary for construction and form): "Yes please". On SICP §2.2.3's conventional interfaces as the principled source of the iteration shapes: "Yes, it is. I even showed the other agent the literal SICP textbook and walked through some key sections, you can find it yourself on GitHub if you need". On the classes (the representation chosen from a standardized family of SICP chapter 3 mutable data abstractions behind an abstraction barrier, a DOF⁰ choice among equivalent representations, each method the fixed operation its effect relations name): "Yes, this is correct". Standing rulings it acts on: prompt 270, "The python interface was fine"; AGENTS.md, "No invented wire grammar. The writer writes native Python."; prompt 284, one loop; 2026-12-05, "anything that the small agent does should be checked".

On Phase 2K's three open questions, 2026-12-08. How the 4B writes a hole: "Agree with your recommendation" (native Python text per hole, in a schema-fixed JSON object, parsed and checked against syntax, enumerated scope and result kind before running; choices enforced at decode time). Whether the language gains selection and mapping terms: "Yes it should". What an effect premise is: answered by Phase 2M (an effect is an ordinary obligation over the class's abstract value, with a declared interpolated frame default; Rohan, "Let's go with A for now, see how it works, with b as the "reasoning floor""), so that the class plan K13 and K14 build from is derived, no longer handed. The lead's decisions on the rest (Q3, Q5 to Q9) are recorded under Open questions below.

#### What the history shows, and what this phase takes

The lead's inventory of the earlier system (the contract-history report, 2026-12-07) found, at `c173836b^` and verified from its source: a per-function contract with `premises`; a scaffold `ast_template` (`signature`, `code` with `{"$slot": name}` markers, `choices`, `holes`, `syntax`, `results`) or an `archetype` expanded on every seat; a decode-time JSON schema (`call_schema`) under which the 4B filled only `choices` (finite labels the author fixed) and `holes` (subtrees held to the template's `syntax` whitelist); a per-hole scope enumeration (`_hole_scopes`: the parameters, the locals bound before the hole, the callables, the allowlisted builtins, a name outside it `bad_reply:scope:<name>`); a result kind per hole (`RESULT_KINDS`); `authoring._scaffold`, which derived with no model: finite rules emitted complete code, a refusal relation emitted a fixed `if cond: raise E`, a defining relation left one expression hole `result` after the guards; and `design.py`, an enumerated pick of shapes (at most 256 alternatives, `abstain` allowed). Control flow was never the 4B's. The collapse was not at that contract; the history traces it to the receiver route's invented typed wire (11-29), which the 12-04 restart then rebuilt without the scaffold.

What the present package has: nothing of it. `writer.py` sends the request as free text and reads back whole native Python definitions; `python_compiler.py` checks them after the fact (one def, standard library imports, the declared header, names outside the slot, the excluded realization); `form_plan.py` opens one slot per procedure, and a slot is a bare header the writer completes. Control flow is the 4B's. `proposal_expr.py`'s static checks bind the reader's expressions only.

**Taken** (rebuilt afresh, never ported): an AST-subtree design where the body is derived and the 4B fills only warranted holes; the shape of each hole (a result kind, an enumerated scope, a syntax whitelist); finite labels for choices, enforced at decode time; the principle that the 4B proposes and a deterministic check disposes. **Not taken**: the catalogue's problem-shaped entries (`scan_merge` "for merging intervals", `regex_parse`) and `operation_roles` (`least_sufficient_count`, `lower_median`), which are recognizers and are forbidden (AGENTS.md); the typed-AST and receiver wires (prompts 258, 270); a whole untemplated function written by the 4B under the full AST grammar (the old "untemplated function only" case), which Rohan refused ("I think not" (his answer to the lead's question 3 of 2026-12-07: may the writer still write a whole function when no derived shape fits)); the old module route's separate stack (prompt 284: one loop).

#### The design of Phase 2K

Everything in this list is the lead's decision, from Rohan's words above, unless it is marked "the spec's", which is a decision needed to make a unit buildable (the spec's decisions are collected below, for the lead to confirm). Each can be overruled by a ruling.

1. **An operator is its footprint, and the hole is held to the same object.** The documents say so (unit K0, done with this section). The object is which outcomes, at which inputs, the confirmed premises leave undecided: the partition's classes (DOF⁺, DOF⁻, open, DOF⁰, collision, bounded). A rival's footprint says what to ask, a test's cover what to pin, a hole's footprint what the writer may fill. The scaffold reads `partition.Region.code` and `separators.Plan.cover`; it adds no classification of its own.
2. **The body is derived from the premises' own forms, with no model.** A confirmed `Obligation` of a callable, required and over its inputs and result, becomes a row of the body by its form: a refusal (`result == raises(E)` under an applicability) is a guard `if c: raise E`, placed before the table; a case rule (`result == e` under an applicability that is not always true) is a branch `if c: return e`, in the obligations' order, the rules of one literal outcome being one branch (a value guard, K-S15); a defining relation (`result == e` under `Lit(True)`) is the final `return e`. The forms are those of the obligation's terms, so no recognizer of a problem or its shape is involved: "its body is `eq(result, Lit(Raised(E)))`" is a structural fact about an obligation, as an operator's site is (SEMANTIC_OPERATORS, Realization). This is `authoring._scaffold`'s idea, built afresh over the present language.
3. **A row is written out when its expression is expressible.** Expressible (the spec's, K-S1) is: built from the operators the approved Python subset reads and writes back (`proposal_expr.parse_expr` and `render_term`: the arithmetic and comparison operators, `and`, `or`, `not`, `ifelse`, `getitem`, `len`, `abs`, `sorted`, `sum`, `round`, `min`, `max`, `distinct` as `set`, `all` and `any` as a quantifier), a literal of a sort, a role that is an input, a variable bound by an enclosing quantifier, and the call of a named relation (`Apply`), which is the call of that relation's own procedure ([FORM.md](FORM.md); `form_plan.py`). Not expressible: the internal operators `trunc`, `floor`, `ceil`, `round_half_up` and `fmod`, which have no Python builtin of their own, a state read at an event, and a raise used as a value.
4. **A hole exists only at the maximal inexpressible subterm of a row, or where no row speaks.** Where an expression is not expressible, its maximal inexpressible subterm is one expression hole; the contract says what it must be, which is pinned by the tests the premises derive, so the hole is the "warranted hole-filling of specifics to cover an imperfect AST construction pipeline" (Rohan). Where no row speaks at an input (the probes no row claims), one expression hole `result` follows the table: the contract fences it (DOF⁻), pins it by examples (DOF⁺) or leaves it free (DOF⁰). A hole's result kind is the static sort of what it replaces, or the callable's declared return sort for the fall-through; one whose sort is not settled is not derived (`no_shape`).
5. **Sequences take SICP's conventional interface.** SICP §2.2.3: a program over a sequence is enumerate, filter, map, accumulate, and "the use of conventional interfaces" is what lets the same signal flow serve different programs. The stage of a term is its operator's: the accumulate stage is `sum`, `len`, `min`, `max`, `all` or `any` itself (a quantifier renders as `all(<body> for x in xs)`), the enumerate stage is the sequence role it ranges over, and the quantifier's body is the per-element stage; a hole inside a body is an **element hole**. All four stages have a term (Phase 2M, unit 3; Rohan, 2026-12-08, "Yes it should"): the filter and the map stage are `Comp` terms (a `filter` or `map` over a source, written as a Python comprehension), and the accumulate stage is the term's own operator over them (`all` and `any` over a mapped sequence are unary operators; a `Quant` still renders as `all(<body> for x in xs)`). A hole inside the body of a `Quant` is an element hole, and inside the body of a `filter` or a `map` a filter hole or a map hole (the four stages of a hole: result, element, filter, map). `sorted` and `distinct` are sequence-to-sequence operators with no per-element body of their own, so they own no stage and no hole; the stages of their argument are read. The combiner is always the term's own operator; it is never a hole. This is the lead's mapping, and every part of it is in the term forms: nothing keys on what the brief is about.
6. **Classes take SICP's mutable data abstractions behind a barrier.** The family is the lead's, approved by Rohan ("Yes, this is correct"): table (SICP §3.3.3), queue (§3.3.2), counter (§3.1.1, the accumulator of local state) and set (§2.3.3, where SICP gives sets; it is immutable there, and mutable here by §3.1's assignment). Each abstraction is its operations: a constructor, selectors, mutators. In the first dictionary each abstraction has **one** representation (the lead's decision, 2026-12-08, from the admission law: no second representation is justified yet), so the representation is fixed and is not a choice of the 4B; a second enters only by DETERMINISTIC_SICP §4.2 item 3 (K-S9), with its differential check against the first, and only then is the choice among "mathematically equivalent" realizations (SICP §4.4) a DOF⁰ choice offered as a label. A method is the fixed operation its effect names, instantiated with the method's parameters, and no other expression reads the state (the barrier). The state attribute takes the abstract role's own name (`self.values`), never a generic one (prompt 092, FORM.md's naming bank). **Which operation a method names is derived** from Phase 2M's effect obligations (an effect is an ordinary obligation over the class's abstract value with `before` and `after` roles, the lead's proposal, taken up in Rohan's ruling on its frame: "Let's go with A for now, see how it works, with b as the "reasoning floor""): a method binds to the operation of the abstraction whose defining relation its obligations over the abstract value equal (K14; the relations are K13's), so that a class plan is no longer handed to the scaffold. A class with no known abstract value, or one whose methods bind to no operation of the family, hands back naming what was not derivable.
7. **The 4B fills warranted holes and chooses among finite labels; it never authors structure.** Structure and choices come under DETERMINISTIC_SICP Law 4 ("Statistical components rank, never fence, never emit content"): the body's structure is derived and a choice is a label from a finite list. A hole's fill is different, and is not cited to Law 4 (which says a statistical component never emits content): it is the "warranted hole-filling of specifics to cover an imperfect AST construction pipeline" that Rohan allowed (2026-12-07), bounded by the checks below. A choice is a finite list of labels and a hole is an expression. The reply is checked by the decode-time schema (the enum is the JSON schema, so a label outside the set is undecodable) and, for each hole, by a deterministic check before anything runs: the text parses with `ast`, uses only the hole's syntax whitelist, reads only its enumerated scope, and has the hole's result kind. **Recommendation (the lead's; Q1):** a hole's fill is native Python text (prompt 270; AGENTS.md), one string per hole in an object whose keys are fixed by the schema; the alternative, Python's own AST as JSON under a decode-time schema (the founder's form, prompts 216 and 217), is an open question for Rohan.
8. **A hole is warranted by the partition, and by nothing else.** The table in The warrant, below. A hole whose footprint holds an open probe is a question, never a hole ("no gate, no hole"; Knowability §10: the intent residual stays the person's). Pinned and fenced probes need an enrolled test (the plan's cover); free probes need none. The 2026-12-07 words: warranted "only where every outcome they move is pinned and covered or behaviourally free".
9. **No whole function by the 4B.** A contract the dictionary derives nothing from (no shape fits, no outcome role, a state operation that no relation of the family equals) is `no_shape`: the intent residual, asked where the partition has an open region, else handed back naming what was not derivable. No request, of any move, asks for a whole definition. (Rohan, 2026-12-07, "I think not" (his answer to the lead's question 3 of 2026-12-07: may the writer still write a whole function when no derived shape fits): "I think not.")
10. **One dictionary.** `scaffold_shapes.py` holds the shapes construction places code at, their holes' whitelists, and the moves the form planner may make between shapes, each with its gate. It is adapted from Detective's `templates.py`: `TEMPLATE_GRAMMAR`'s transform names and gates are read from it, not copied, so a template named there is the one named here. A shape or a move joins it only by DETERMINISTIC_SICP §4.2, item 3 (the admission law; K-S9). The first dictionary is deliberately small and its entries are pairwise disjoint in the premise form that derives them; a unit test asserts it.
11. **One loop, no parallel path.** The scaffold is what a `construct`, `reconstruct` or `repair` move carries, in place of a bare-header slot. A scaffold with no hole is the candidate and no writer is called. The operators' rivals, the partition and the separating tests are what the holes' footprints are read against; the form planner's slots are the keys of the scaffolds; Detective's banks and the form controller read the code the scaffold produced, as they read any candidate. The whole-definition path survives until K15 for build order only (units are built one at a time, and the path must work until the scaffold replaces it); the end state is one loop (prompt 284), and no move uses both.
12. **Examples are tests, not rows** (the lead's decision, Q3, closed; K-S6). An obligation whose provenance span lies in an example block is a point obligation that pins its own input; a row built from it would be a mechanism that exists for one example (AGENTS.md). Rows come from obligations of the brief's prose (authority `brief`, outside the example blocks) and from a teacher's answers (authority `person` or `operator`).
13. **What no longer builds.** With the whole-definition path retired (K15), a unit with no derivable shape hands back, and so does every class with no known abstract value or whose methods bind to no operation of the family (Phase 2M gives the abstract value and the effects a brief can state; Q2 is answered). Most of the stress corpus is classes (Phase 2R), and those the reader (Phase 2M, the third register) does not read into an abstract value and effects hand back. And the reader, at 2 of 404 spans read (Phase 2R's results), leaves most units with no row at all, so that their scaffold is one free `result` hole: what the corpus builds is then what one expression can compute (Q9, decided). The corpus re-run is a report, never a target; this paragraph says in advance that its numbers can fall.

#### The warrant

A hole's **footprint** is the set of probes of its unit at which the hole's expression is evaluated: for a row's hole, the probes where the row's applicability is True and no earlier row's is (an applicability that is not True, Undefined included, claims nothing: K-S7); for the fall-through, the probes no row claims. Its warrant is read from the partition's `Region.code` at each of those probes and from `Plan.cover`:

| Class at a probe of the footprint | The hole |
|---|---|
| `dof_zero` | free: warranted, no test needed (the writer chooses; Thm 6.2) |
| `dof_plus`, `dof_minus` | warranted only if the plan's cover holds a probe in the footprint (covered, K-S3); else `uncovered` |
| `open` | `open_outcome`: a question, never a hole |
| `collision` | `open_outcome`: the repair question |
| `bounded` | `uncovered`: a named residual |
| the footprint is empty | `uncovered`: a hole that moves no outcome is not warranted by any |

Read over the whole footprint, and in this precedence: `open_outcome`, then `uncovered`, else warranted. A scaffold's code is `holed` when it has a hole or a choice and every hole is warranted, `derived` when it has neither, and otherwise the code of the first unwarranted hole.

#### What Phase 2K replaces

No path is left beside another.

| Before | Now |
|---|---|
| `form_plan.Procedure.slot`: a bare header the writer completes | the slot keys a `Scaffold`: derived Python with named holes and choices; the header is the scaffold's own |
| `render_request._functions`: "Functions to write:" fences of headers or kept def text | the scaffold's source with its holes, then "Holes:" and "Choices:"; a kept def text is shown with its holes' fills |
| `render_request._INSTRUCTIONS`: "Write the body of each function ..." | per kind, an instruction over holes (Prompt text, below) |
| `writer.write` and `writer.EXAMPLE`: one request, whole defs read back by `_FENCE`, one worked example that is a whole def | `scaffold_write.write_holes`: one request, one decode-time schema, one reply of fills and labels; no worked example is sent |
| `python_compiler.compile_slots`: a reply's defs, its `Outside` code and duplicates judged | each fill checked by `scaffold_fill` (syntax, scope, result kind), the assembled def by `compile_reply` (declaration, excluded realization); the outside and duplicate judgements have no reply to judge and are retired in K15 |
| `run._write` and `_take_reply`: the reply's defs kept per slot | derived slots are kept without a call; holed slots from the fills; the rest of `_take_reply` (kept, pending, refused, observed, settled) is unchanged |
| `next_move` `construct`, `reconstruct`, `repair`: slots opened by header | the same moves open scaffolds; a `repair` opens the hole whose footprint holds the contradicted probe, and a contradicted probe in derived text is a hand-back |
| `form_moves` writer requests ("Rewrite the function below ...") | a request over the holes of the region, or a named residual where the region has none (Q6) |
| `SEMANTIC_COMPUTER.md` "One instruction. No menu." | corrected (K0) |

#### Open questions, for Rohan

Q1 to Q9 of the first draft are closed (2026-12-08), each recorded in the item it acts on. Q1 and Q4 are Rohan's rulings, quoted below; Q2 is answered by Phase 2M on Rohan's ruling of its frame; the others are the lead's decisions (the lead's message of 2026-12-08), recorded as the lead's.

- **Q1 (decided; Rohan, 2026-12-08: "Agree with your recommendation").** A hole's fill is native Python text, one string per hole in a schema-fixed JSON object, parsed with `ast` and checked against syntax, enumerated scope and result kind before anything runs; choices are enforced at decode time (design item 7; K6, K8).
- **Q2 (answered by Phase 2M).** An effect premise is an ordinary obligation over the class's abstract value with `before` and `after` roles, with a declared interpolated frame default (Rohan: "Let's go with A for now, see how it works, with b as the "reasoning floor""). K13 and K14 derive the class plan from those obligations; no fixture is handed (design item 6; K13, K14, K15, acceptance 3).
- **Q3 (decided, the lead's).** A worked example never gives a row of the body (design item 12; K-S6).
- **Q4 (decided; Rohan, 2026-12-08: "Yes it should").** The language has selection and mapping terms (Phase 2M, unit 3), so the filter and map stages exist (design item 5; K1, K3).
- **Q5 (decided, the lead's).** A literal `trunc`, `floor`, `ceil`, `fmod` or `round_half_up` is a warranted hole.
- **Q6 (decided, the lead's).** A form verdict on derived code is a named residual and no move (K12).
- **Q7 (decided, the lead's).** `build --from` starts from the incumbent as the first candidate (K11 rule 6).
- **Q8 (decided; the family is Rohan's, 2026-12-07, "Yes, this is correct"; the representations are the lead's, and one per abstraction in the first dictionary, 2026-12-08).** Table, queue, counter and set, each with K13's one representation; a second enters only by the admission law (K-S9).
- **Q9 (decided, the lead's).** A hole is one expression for now; a statement hole only by the admission law (K-S9).

Phase 2M's Q6 (`remove` and `count` admitted, `init` dropped) is decided and bears on K13.

#### The spec's decisions, for the lead to confirm

Needed to make a unit buildable; none is a ruling and none is in the lead's brief. Each is named in the unit that acts on it.

- **K-S1. Expressible** is as design item 3, with `Apply` as the call of the relation's procedure, a `Comp` of kind `filter` or `map` (written as a comprehension) and the unary `all` and `any` over it (Phase 2M, unit 3). A term over a state role (`AtEvent`) and the six state operators are not expressible here; only K14 writes them, through a representation's `abstraction`.
- **K-S2. The whitelists.** Two named sets (K1). `value`, for a hole of any sort but `bool`: the nodes Constant, Name (in scope), BinOp (`Add Sub Mult Div FloorDiv Mod`), UnaryOp `USub`, Subscript (not a slice) and Call to `len min max abs sum sorted round int float str set bool`. `condition`, for a hole of sort `bool`: the `value` nodes plus Compare, BoolOp, UnaryOp `Not`, and `all` or `any` over one generator with a Name target. Neither has IfExp, Lambda, any other comprehension, Attribute, Starred, NamedExpr, Await, an f-string or a call outside its list.
- **K-S3. Covered** (the warrant's second row) is that the plan's cover holds at least one probe in the hole's footprint, not a test at every probe: σ is the minimum cover (SEMANTIC_COMPUTER, The two-sign partition), and one separating test kills the correlated rivals of a region (the bulk).
- **K-S4. Names.** A hole in a scaffold is `h1`, `h2`, ... in the order of the source; its key in a reply and a schema is `<dotted slot path>#<id>`; in the scaffold's text it is the Name `HOLE_<id>`; a parameter named with the prefix `HOLE_` is `no_shape`.
- **K-S5. Exclusions stay whole.** The excluded realizations are whole assembled defs (`python_compiler.realization_key`), as now: "Whole rejected replies remove whole assignments" (the earlier `constraints.narrow`). A hole's fills are recovered from a def by `scaffold_assemble.recover`, for the request to show them; no new State field holds fills.
- **K-S6. Rows** come from obligations that are known or interpolated, required, scoped to the callable, over its inputs and result, whose provenance span lies outside every example block of the brief. An obligation that reads a state role (an effect obligation, or a frame default) is not a row: K2's `reads_outside_inputs` already says so, and it is K14's.
- **K-S7. A probe is claimed by a row** when the row's applicability evaluates (`evaluate.evaluate`, at the probe's assignment) to True; False and Undefined claim nothing.
- **K-S8. `holed` covers a choice** as well as a hole: both are what the writer is asked for.
- **K-S9. The admission law, transposed.** DETERMINISTIC_SICP §4.2, item 3 admits "a new bank, norm, or template" only with "(i) a mechanistic justification independent of the failure that prompted it, (ii) a population-level measurement over the full corpus, (iii) out-of-sample validation. Parameterization is by rank/read/norm, never by identity of the function that annoyed us"; §8: "Until a move's gate exists, its arc does not". For a shape or a representation here: (i) a justification from the SICP text or the intent language, not from a brief; (ii) a measurement over every contract the loop has met, of how often its premise form occurs; (iii) the same measurement on held-out briefs (the held-out discipline of Prompt text); and a gate: the shape's derivation tested row by row, and for a representation the differential check of K13. Every entry of the first dictionary (its shapes, and the four abstractions with their operations and their one representation each) stands provisionally: "admitted on mechanism; population measurement and out-of-sample validation pending". Each is justified by (i) alone and carries its tests; none has had (ii) or (iii), and the report says so. The held-out evaluation of Phase 2M measures them before they are kept, and one that fails is reverted (the lead's decision, 2026-12-08).
- **K-S10. The shared dictionary and Detective.** `TEMPLATE_GRAMMAR`'s five moves (`memoize`, `set_membership`, `hoist_invariant`, `closed_form`, `direct_iteration`) are read for their names and gates. Only `direct_iteration` (index bookkeeping to iteration over the elements) has a shape of the first dictionary as its target, `quantified`; the other four have none and are form moves on code a hole's fill could not contain (no loops, K1's whitelists), so they stay as they are.
- **K-S11. The codes** (Codes Phase 2K adds) are the spec's names, under Communicating Determinism §9 item 1: no new bool where remedies differ.
- **K-S12. No new move.** The scaffold is carried by `construct`, `reconstruct`, `repair` and `form_move`; deriving is part of building their Move, as the tests are.
- **K-S13. A scaffold's code is not a verdict on success.** `derived` says the def is complete from the premises; it says nothing about behaviour, which only the observer and Detective decide (prompt 103).
- **K-S14. A step whose site lies in derived text hands back.** A contradicted probe that no hole holds means the observer and the derivation disagree (a fault), so the move is `hand_back` with a residual and no request is sent; the alternative, a repair that rewrites derived text, would be the 4B's control flow.
- **K-S16. One abstraction per class** in the first build (K14 rule 1): a class with more than one abstract role is `no_shape`; composing abstractions, one attribute per role, is not specified.
- **K-S15. One branch per value guard, grouped.** The brief's "one branch per value guard" (Knowability's γ_r, Corollary 4.1: one guard per outcome value) is built as: case rules whose outcome is a literal of one value (`values.same`) are one branch, its condition the `or` of their applicabilities in the obligations' order, placed where the first of them stood; a case rule whose outcome is not a literal keeps its own branch; refusals are guards, one each, and are not grouped. The alternative, one branch per rule, gives the same behaviour and a longer text.

#### Codes Phase 2K adds

Not yet in The code table. A unit that first needs a source adds its rows to The code table, its source to `codes.SOURCES` and `codes.TABLE`, its name to `SOURCE_NAMES` in `tests/test_codes.py`, and moves the row count there, in the same commit. The count is 133 after Phase 2M (129 now, Phase 2M's units 6 and 11 add four) and 137 after Phase 2L (its unit 2 adds seven, its unit 15 retires three); K5 makes it 142 and K6 makes it 143. The Compiler's new row goes straight after its `excluded_realization` row, both in the table and in `codes.py`, so that the table and `codes.py` stay equal row for row. The consumer of every row exists in this phase.

| Source | Code | Remedy | Consumer |
|---|---|---|---|
| Scaffold | derived | the def is complete from the confirmed premises, with no model: it is the candidate; no writer is called | `run.py` |
| Scaffold | holed | the def has holes or choices the partition warrants: the writer is asked for them, and for nothing else | `render_request.py` |
| Scaffold | open_outcome | a hole would move an outcome the contract leaves open, or a collision: never a hole; the question is asked | `next_move` |
| Scaffold | uncovered | a hole moves a pinned or fenced probe with no enrolled test, a bounded probe, or none: no hole; a named residual | `hand_back` |
| Scaffold | no_shape | no shape of the dictionary derives from the contract (no outcome role, an effect with no premise, an unsettled sort): the intent residual; hand back naming what was not derivable | `hand_back` |
| Compiler | result_kind | the fill's result kind is not the hole's: show the refusal in the same hole | `reconstruct` |

The source key in `codes.py` is `scaffold`. The Compiler's `syntax` and `scope` serve the fills (a fill that does not parse, a reply that does not conform to its envelope; a node, a name or a call outside the hole's whitelist or scope, a hole or label outside the schema), with the refusal's detail naming the hole and the node or name; `excluded_realization` and `declaration` serve the assembled def as they serve any def. `reply_incomplete` and `unavailable` of the Writer are as before. The three non-complete Scaffold codes have three remedies, each with its own owner: `open_outcome` is asked of the person; `uncovered` is a fault of the instrument (a cover with no test where the premises pin or fence), named and handed back; `no_shape` is the person's to state more (the intent residual), else handed back naming what was not derivable. That is why they are three codes (Communicating Determinism §9 item 1).

#### Prompt text

One unit carries prompt text: K10's instructions (the lead's drafts, in the unit). Rohan's rule for prompt text applies (rulings, 2026-12-05, as Phase 2C's Prompt text states it): an instruction or example is kept only if it improves results on fresh held-out contracts it was not built from, against the request without it, and is reverted otherwise; the held-out set is discarded after the decision; no new example is added during acceptance. So the request ships with no example turn: `writer.EXAMPLE` is a whole fenced def, shows the very thing this phase retires, and is not sent with a hole request. Whether a worked example of holes helps is for that evaluation, at temperature 0 on the live 4B, and is a procedure (Acceptance of Phase 2K, check 9), not a gate of the build.

#### Modules of Phase 2K

| Module | Concern | Tier | Built |
|---|---|---|---|
| `SEMANTIC_OPERATORS.md`, `SEMANTIC_COMPUTER.md`, `FORM.md` | K0: an operator is its footprint; "One instruction. No menu." corrected; the scaffold's design; the shared dictionary | Sonnet | written (uncommitted) |
| `scaffold_shapes.py` | K1: the one dictionary: shapes, whitelists, kinds, the moves read from Detective, and the types Hole, Choice, Scaffold | Haiku | |
| `scaffold_rows.py` | K2: confirmed obligations to the rows of the body (guards, branches, the defining return), with what was not used | Haiku | |
| `scaffold_stages.py` | K3: a term to Python text: expressible, the quantifier's conventional interface, the maximal inexpressible subterm as a hole | Haiku | |
| `scaffold_warrant.py` | K4: a hole's footprint and its warrant from the partition and the plan | Sonnet | |
| `scaffold.py` | K5: `derive`, the one entry: the scaffold of a slot, or why none | Sonnet | |
| `scaffold_fill.py` | K6: a fill checked before anything runs: syntax, whitelist and scope, result kind | Haiku | |
| `scaffold_assemble.py` | K7: fills substituted into a scaffold; fills recovered from a def | Haiku | |
| `scaffold_schema.py`, `scaffold_write.py` | K8: the decode-time schema; the one writer call for holes and choices | Haiku | |
| `next_move.py`, `state.py`, `episode.py` | K9: `Move.scaffolds`; construct, reconstruct and repair carry them; the episode encodes them | Sonnet | |
| `render_enforcement.py`, `render_request.py` | K10: the holes in the enforcement and in the request: one derivation, two renderings | Sonnet | |
| `run.py`, `cli.py`, `record.py` | K11: derived slots kept with no call; holed slots written, checked, assembled, observed; the record | Sonnet | |
| `form_moves.py`, `next_move.py` | K12: the dictionary's gates; a form move over holes; no hole, a residual | Sonnet | |
| `scaffold_repr.py` | K13: the four abstractions (table, queue, counter, set), each with its operations, their defining relations and its one representation, and the differential check that gates a second | Haiku | |
| `scaffold_class.py`, `scaffold.py` | K14: a class's scaffold from its effect obligations: the binding of each method to an operation, the barrier, the derived operations | Sonnet | |
| `writer.py`, `python_compiler.py`, `render_request.py` | K15: the whole-definition path retired | Sonnet | |
| the documents | K16: these rows and the rules that changed | Haiku | |
| `tests/test_scaffold_acceptance.py` | K17: the acceptance of the phase | Sonnet | |

#### Order of Phase 2K

Phase 2M is built before this phase: K3 needs Phase 2M unit 3, K13 unit 2, K14 units 5, 6 and 9. K0 is written with this section. K1 needs nothing. K2 needs K1. K3 needs K1. K4 needs K1 and the built partition and separators. K5 needs K2, K3 and K4. K6 needs K1. K7 needs K1. K8 needs K1 and K6. K9 needs K5 and K7. K10 needs K8 and K9. K11 needs K6, K7, K8, K9 and K10. K12 needs K1, K9 and K10. K13 needs K1 and Phase 2M unit 2 (K13a to K13d are one module built in four commits, one abstraction each: table, queue, counter, set). K14 needs K5, K13 and K7, and Phase 2M units 5, 6 and 9. K15 needs K11, K12 and K14. K16 needs K11. K17 needs K11, K14 and K16. They are built one at a time, in the order K1, K2, K3, K4, K5, K6, K7, K8, K9, K10, K11, K12, K13, K14, K15, K16, K17, which respects every dependency. The held-out evaluation of the prompt text follows K10 and may reverse its instructions.

The tests in every unit are written first and run failing. In every table below the frames are: `band`: `def band(n: int) -> int`; `grade`: `def grade(mark: int) -> str`; `pay`: `def pay(hours: int, rate: int) -> int`; `share`: `def share(total: int, parts: int) -> int`; `small`: `def small(xs: list[int], limit: int) -> bool`; `total`: `def total(xs: list[int]) -> int`; `Stack`: `class Stack` with a constructor taking nothing, `def size(self) -> int`. `E` is `ValueError`, `result` the result role, and a term is written as in Phase 2C's tables; an obligation row names its sign, its applicability when it is not `Lit(True)`, its body, and its status (`known`, authority `brief`, a span outside every example block, unless said). Each unit's rows that rewrite an existing test name it, as 2R unit 1 did: the unit rewrites it in the same commit, none is deleted.

#### 2K unit K0: the documents (written with this section)

Purpose. An operator is its footprint; the writer's "one instruction" is one instruction and not a ban on a finite choice; the scaffold's design and the shared dictionary stated where the design lives.

Files. `docs/SEMANTIC_OPERATORS.md` (the opening, a new section What an operator is: its footprint with the Knowability-to-Uroboros table, a guard sentence under Membership that being its footprint is no condition of membership, the families' lead-in; the Realization tables and every heading are unchanged, since built code cites them), `docs/SEMANTIC_COMPUTER.md` (part 13, the `construct` and `repair` and `reconstruct` rows, What the writer sees, the new section The realization scaffold, and the source table's rows Scaffold, Writer and Compiler), `docs/FORM.md` (the shared dictionary, the first writer request, the form move over holes), `docs/BUILD_SPEC.md` (this section). `docs/THESIS.md` is not changed: no claim there changes. `docs/INTENT_LANGUAGE.md` is not changed: no stated rule of the language changes; the scaffold reads obligations as they are. `docs/rulings.md` and `docs/SESSION_USER_PROMPTS.md` are never touched by a worker. Depends on. Nothing. Tier Sonnet. Marked written, not committed, until the lead has read it.

Tests. None of its own; every test that reads a document (`tests/test_codes.py`, `tests/test_manifest.py`, the acceptance and reader tests) passes unchanged; The code table is not touched by this unit.

#### 2K unit K1: `scaffold_shapes.py`, the one dictionary

Purpose. The shapes construction places code at, the whitelists and kinds their holes are held to, the moves the form planner may make, and the three value types every later unit passes. Replaces: nothing (the earlier `archetypes.CATALOG` is not ported).

Files. `uroboros/scaffold_shapes.py`, `tests/test_scaffold_shapes.py`. Depends on. Nothing. Tier Haiku.

Frozen interface.

```
Whitelist(name, nodes, calls)                 # frozen; nodes: frozenset of ast node class names; calls: frozenset of builtin call names
WHITELISTS: dict[str, Whitelist]              # "value", "condition" (K-S2)
Hole(id, kind, whitelist, scope, stage, moves, says)
    # frozen. id "h1"...; kind: one of values.SORTS; whitelist: a WHITELISTS key; scope: the names a fill may read, in order;
    # stage: "result", "element", "filter" or "map"; moves: the probe keys (separators.probe_key) of its footprint; says: the contract's term at the
    # hole as render_term writes it, or "" for a fall-through
Choice(id, labels)                            # frozen; labels: a non-empty tuple of distinct strings
Scaffold(path, code, source, holes, choices, shapes, detail, fills=())
    # frozen. code: one of codes.codes_of("scaffold") (K5 adds the source; until then the unit checks the names against SCAFFOLD_CODES here);
    # source: the def's text with each hole the Name HOLE_<id>, None unless code is derived or holed; shapes: the shape names used, in order;
    # detail: "" or why not; fills: ((hole id, text), ...) the fills the source was last assembled with
SCAFFOLD_CODES = ("derived", "holed", "open_outcome", "uncovered", "no_shape")   # until K5 adds the source to codes.py; K5 replaces it by codes.codes_of("scaffold")
Shape(name, form, holes, family)              # frozen. form: the premise form that derives it, a key of FORMS; holes: "none", "result" or "element"; family: a TEMPLATE_GRAMMAR transform name or None
SHAPES: tuple[Shape, ...]                     # refusal_guard, decision_table, defining_return, fall_through, quantified
FORMS = ("refusal", "case_rule", "defining_relation", "unrendered_remainder", "quantified_term")
PLACEHOLDER = "HOLE_"
placeholder(hole_id) -> str                   # "HOLE_h1"
hole_key(path, hole_id) -> str                # "mod.f#h1", the path dotted
shape(name) -> Shape                          # ValueError for an unknown name
moves() -> tuple[tuple[str, str, str], ...]   # (family, template, gate) read from Detective.templates.TEMPLATE_GRAMMAR, in its order
gate_of(family) -> str                        # ValueError for a family not in moves()
```

Rules.

1. `FORMS` are pairwise distinct and each shape has its own: no two shapes derive from one premise form. A test asserts it (design item 10).
2. The whitelists are K-S2's exactly; `value` has no `IfExp`, `BoolOp` or `Compare`; `condition` has them and `Not`; neither has `Lambda`, `ListComp`, `Attribute`, `Starred`, `NamedExpr`, `Await` or `JoinedStr`; `GeneratorExp` is allowed in `condition` only as the one argument of `all` or `any`.
3. Only `quantified` has a `family`, `direct_iteration` (K-S10); every `family` that is not None is a transform name in `TEMPLATE_GRAMMAR`'s values.
4. `moves()` reads `TEMPLATE_GRAMMAR` at call time and prefixes each gate as `form_moves._TEMPLATE_GATES` does ("Detective <gate>"), so a gate changed in Detective is changed here (adapted, not copied).
5. A `Hole` with a `kind` outside `values.SORTS`, a `stage` other than the four, a whitelist not in `WHITELISTS` or `kind == "bool"` with whitelist `value` is a ValueError (a `bool` hole is held to `condition`; any other kind to `value`).
6. A `Scaffold` whose `source` is not None must parse with `ast`; a `derived` one has no hole and no choice; a `holed` one has at least one; one whose code is neither has `source` None and a non-empty `detail`.
7. The form `quantified_term` is a `Quant`, a `Comp`, or `all` or `any` over a `Comp` (Phase 2M, unit 3); no shape is added for the filter and map stages: they are the stages of that one shape, justified by SICP §2.2.3 alone (K-S9 (i)).

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `[s.name for s in SHAPES]` | `["refusal_guard", "decision_table", "defining_return", "fall_through", "quantified"]` |
| `len(set(s.form for s in SHAPES)) == len(SHAPES)` and every form is in `FORMS` | True |
| `shape("quantified").family`; every other shape's | `"direct_iteration"`; None |
| `moves()` | five entries, the order of `TEMPLATE_GRAMMAR`, each gate starting `Detective ` |
| `gate_of("memoize")`; `gate_of("nonsense")` | the gate of `memoizable_pure_recursion`; ValueError |
| `WHITELISTS["value"].nodes` has `IfExp` | False; `condition` has `Compare`, `BoolOp`: True |
| `Hole("h1", "bool", "value", ("n",), "result", (), "")` | ValueError; with `"condition"`: built |
| `Hole("h1", "int", "condition", ...)` | ValueError |
| `placeholder("h1")`; `hole_key(("m", "f"), "h1")` | `HOLE_h1`; `m.f#h1` |
| `Scaffold(path, "derived", "def f():\n    return 1", (), (), (), "")` | built; with `holes=(Hole(...),)`: ValueError |
| `Scaffold(path, "holed", source, (), (), (), "")` (no hole, no choice) | ValueError |
| `Scaffold(path, "no_shape", "def f(): ...", ...)` (source set) | ValueError; with `source=None` and `detail=""`: ValueError |
| `Scaffold(path, "derived", "def f(:", ...)` | ValueError (does not parse) |

#### 2K unit K2: `scaffold_rows.py`, the premises to the rows of the body

Purpose. Design item 2 and K-S6: which confirmed obligations are rows of a callable's body, of what kind, in what order; and, for every other obligation of the callable, why it is not a row, so that nothing is dropped silently (Communicating Determinism §9 item 5). Replaces: nothing; this is `authoring._scaffold`'s `finite_rules`, `refusal` and `defining` cases, rebuilt over `Obligation`.

Files. `uroboros/scaffold_rows.py`, `tests/test_scaffold_rows.py`. Depends on. K1. Tier Haiku.

Frozen interface (pure).

```
Row(kind, obligation_id, condition, outcome, exception)   # frozen. kind: "refusal", "case_rule" or "defining_relation"; condition: a Term (Lit(True) for a defining relation); outcome: the Term e of `result == e`, None for a refusal; exception: the class name for a refusal, else None
Unused(obligation_id, reason)                              # frozen. reason: "example", "not_confirmed", "not_required", "not_a_definition", "reads_outside_inputs", "defines_again"
Rows(rows, unused)                                         # frozen; rows in body order
rows_of(obligations, path, roles, brief) -> Rows
```

Rules.

1. The candidates are the `Obligation`s whose `scope.unit.path == path`, in the order given. A `HistoryObligation` and an obligation of another scope are not listed in either field.
2. In this order, a candidate is `Unused` with the first reason that holds: its provenance span lies inside an example block of `brief.examples` (`example`); its status is `proposed` (`not_confirmed`); its sign is not `required` (`not_required`); its body is not `eq` of the result role with another term, in either order, or is an `eq` that names the result role on both sides (`not_a_definition`: a bound, a relation, a prohibition); the applicability or the outcome term names a role that is not an input of `path`, a `Var` unbound by a quantifier, or an `AtEvent` (`reads_outside_inputs`).
3. A candidate that is none of those is a row: `refusal` when its outcome is `Lit` of a `Raised` (its `exception` is the class name, its `outcome` None), `defining_relation` when its applicability is `Lit(True)`, else `case_rule`.
4. Order: every refusal, in the obligations' order; then every case rule, in order; then the defining relation. A second `defining_relation` is `Unused` (`defines_again`), the first kept; its outcome differing from the first's is the solver's `inconsistent`, which `ask` has already met (a test fixes this).
5. A row's roles are the declared roles of `path` (`brief.roles_for`); the result role is the one `roles_for` names.

Tests that must fail before the unit exists (frame `band`, `roles = {"n": "int", "result": "int"}`):

| Obligations | Expected |
|---|---|
| required, `lt(n, 10)`, `eq(result, 5)` | one row: case_rule, condition `lt(n, 10)`, outcome `Lit(5)` |
| required, `Lit(True)`, `eq(result, 7)` | one row: defining_relation, outcome `Lit(7)` |
| required, `lt(n, 0)`, `eq(result, raises(E))` | one row: refusal, exception `ValueError`, outcome None |
| given in the order defining, refusal, case | rows in the order refusal, case, defining |
| `eq(5, result)` under `lt(n, 10)` | a case_rule with outcome `Lit(5)` (either order) |
| forbidden `eq(result, 3)` | no row; Unused `not_required` |
| required `ge(result, 0)` | no row; Unused `not_a_definition` |
| required `eq(result, result)` | Unused `not_a_definition` |
| status `proposed` | Unused `not_confirmed` |
| span inside an example block | Unused `example` |
| required `eq(result, add(n, k))`, `k` no input | Unused `reads_outside_inputs` |
| a body with `AtEvent` (an effect obligation or a frame default: K14's) | Unused `reads_outside_inputs` |
| two defining relations, `Lit(7)` then `Lit(8)` | the first a row; the second Unused `defines_again` |
| a `HistoryObligation` of the same scope; an obligation of another callable | neither listed |
| `rows_of` called twice on the same arguments | equal values |

#### 2K unit K3: `scaffold_stages.py`, a term to Python text, with its holes

Purpose. Design items 3, 4 and 5: whether a term is expressible, its text when it is, the conventional interface of a quantifier, and, where it is not, its maximal inexpressible subterms as holes. Replaces: nothing; it is the part of the earlier archetypes that wrote `source` with `HOLE_<slot>` names, derived from terms and not catalogued by problem.

Files. `uroboros/scaffold_stages.py`, `tests/test_scaffold_stages.py`. Depends on. K1. Tier Haiku.

Frozen interface (pure).

```
STAGES: dict[str, str]                 # operator, quantifier or Comp kind to its stage: sum, len, min, max, all, any: "accumulate"; filter: "filter"; map: "map"
Rendered(text, holes, unsettled)       # frozen. text: Python expression text with HOLE_ names, None when unsettled; holes: Hole without moves (moves ()) in source order, ids from the counter given; unsettled: why text is None, else ""
element_sorts(callable) -> dict[str, str]    # role name to element sort, from the declared annotation text: `list[int]` gives int; absent when the annotation does not say
expressible(term, inputs, bound) -> bool
render(term, roles, elements, inputs, first_id=1, bound=()) -> Rendered
```

Rules.

1. `expressible` is K-S1: `Lit` of a sort (not a `Raised`, and a non-finite float is written as `render_enforcement.python_value` writes it), a `Role` in `inputs`, a `Var` in `bound`, an `Apply` whose arguments are all expressible, an `Op` whose name is in the approved subset (design item 3) with expressible arguments, a `Quant` of kind `all` or `any` whose domain is a role in `inputs` and whose body is expressible with its binder added to `bound`, and a `Comp` whose source is expressible and whose body is expressible with its binder added to `bound` (the unary `all` and `any` are in the approved subset). Everything else is not.
2. `render` writes an expressible term with `proposal_expr.render_term`, an `Apply` as `name(arg, ...)`, a `Quant` as `all(<body> for <binder> in <domain>)` or `any(...)`, and a `Comp` as a comprehension (`[<body> for x in <source>]`, `[x for x in <source> if <body>]`; Phase 2M, unit 3, rule 5), the binder and domain being the contract's own names; the text returned is then normalized by `ast.unparse(ast.parse(text, mode="eval"))`, because `render_term` parenthesizes every binary and comparison form (`((hours * rate) + 1)`), so that every text of the scaffold is `ast.unparse`'s and one rule gives it (a generator that is the only argument of `all` is written by `ast.unparse` with its own parentheses: `all((x >= 0 for x in xs))`).
3. A term that is not expressible is rendered with each of its **maximal** inexpressible subterms replaced by the Name `HOLE_h<n>` and a `Hole` for it: `kind` the static sort of the subterm (`operators.static_sort` over `roles`, with each bound variable taken as a role of the element sort of its domain role, `elements`; a domain whose element sort is not declared leaves the sort unsettled), `whitelist` `condition` for `bool` and `value` otherwise, `scope` the names in `inputs` then those in `bound` at that position, `stage` `element` when it lies inside a `Quant` body, `filter` or `map` when it lies inside the body of a `Comp` of that kind, and `result` otherwise, `says` the subterm as `render_term` writes it. Ids count from `first_id`, in source order.
4. A subterm whose static sort is not settled (None, or a raise used as a value) makes the whole rendering `unsettled` with the reason naming the subterm; the text is None and the holes are ().
5. `STAGES` names the accumulate stage of the six operators, and the `filter` and `map` stages of a `Comp`; `sorted` and `distinct` are in none (they have no per-element body: design item 5). A stage is assigned only where a term states it.

Tests that must fail before the unit exists:

| Term (frame) | Expected |
|---|---|
| `add(mul(hours, rate), 1)` (`pay`) | text `hours * rate + 1`, no hole |
| `ifelse(lt(n, 3), 1, 2)` (`band`) | text `1 if n < 3 else 2` |
| `len(xs)` (`total`, with `xs: list`) | text `len(xs)` |
| `trunc(truediv(total, parts))` (`share`) | text `HOLE_h1`; one hole: kind `int`, whitelist `value`, scope `("total", "parts")`, stage `result`, says `trunc((total / parts))` |
| `add(trunc(truediv(total, parts)), 1)` | text `HOLE_h1 + 1` |
| `and(ge(total, 0), ge(trunc(truediv(total, parts)), 0))` | text `total >= 0 and HOLE_h1 >= 0`; one hole, kind `int`, not the whole conjunction |
| `Quant("all", "x", "xs", ge(x, 0))` (`small`) | text `all((x >= 0 for x in xs))`; STAGES of `all` is `accumulate` |
| `Quant("all", "x", "xs", ge(trunc(truediv(x, 2)), 0))` (`small`, elements `{"xs": "int"}`) | text `all((HOLE_h1 >= 0 for x in xs))`; one hole, stage `element`, scope `("xs", "limit", "x")`, kind `int`, says `trunc((x / 2))` |
| the same term, `elements` empty | unsettled: the element sort of `xs` is not declared |
| `element_sorts` of `small`; of a parameter `xs: list` | `{"xs": "int"}`; `{}` |
| `Quant("any", "x", "ys", ...)` where `ys` is no input | `expressible` False; unsettled |
| `Apply("cap", (n,))` with `cap` a relation | text `cap(n)` |
| `Lit(Raised("E"))` in a value position | unsettled, the reason names the raise |
| two disjoint inexpressible subterms | holes `h1`, `h2` in source order; `first_id=3` gives `h3`, `h4` |
| a `Var` not in `bound` | unsettled |
| `sum(Comp("map", "x", xs, mul(x, 2)))` (`total`) | text `sum([x * 2 for x in xs])`, no hole |
| `len(Comp("filter", "x", xs, ge(trunc(truediv(x, 2)), 0)))` (`small`, elements `{"xs": "int"}`) | text `len([x for x in xs if HOLE_h1 >= 0])`; one hole, stage `filter`, scope `("xs", "limit", "x")`, kind `int` |
| `Op("all", (Comp("map", "x", xs, ge(trunc(truediv(x, 2)), 0)),))` (`small`) | text `all([HOLE_h1 >= 0 for x in xs])`; one hole, stage `map` |
| `STAGES` | the six accumulate keys, `filter` and `map`; `sorted` and `distinct` absent |
| every rendered text | `ast.parse(text, mode="eval")` succeeds |

#### 2K unit K4: `scaffold_warrant.py`, a hole's footprint and its warrant

Purpose. Design item 8: the footprint of each row and of the fall-through, and the warrant read from the partition. It is one lookup over what exists, so that there is no second classification. Replaces: nothing; the earlier `scaffold_applicability` (removing alternatives that a bounded witness contradicts) is not ported.

Files. `uroboros/scaffold_warrant.py`, `tests/test_scaffold_warrant.py`. Depends on. K1; the built `partition.py`, `separators.py`, `evaluate.py`. Tier Sonnet: it evaluates conditions at probes and reads two structures.

Frozen interface (pure).

```
Warrant(code, detail, moves)                                  # frozen. code: "holed", "open_outcome" or "uncovered" (the Scaffold codes); moves: the probe keys of the footprint
claimed(rows, regions) -> tuple[tuple[str, ...], ...]         # for each row, in order, the probe keys of the regions it claims and no earlier row claimed; then, last, the keys no row claims
warrant(keys, regions, cover) -> Warrant                      # keys: the probe keys of one footprint
```

Rules.

1. `regions` are the `partition.Partition.regions` of the unit (those whose `probe.unit == path`), `cover` is `Plan.cover`. A probe is identified by `separators.probe_key`.
2. A row claims a region's probe when `evaluate.evaluate(row.condition, dict(probe.assignment))` is True (K-S7); a refusal row claims first. The returned groups are disjoint; the last group is the fall-through's.
3. `warrant` reads the classes of the regions at `keys` and applies the table of The warrant, in this precedence: any `open` or `collision` is `open_outcome` (its detail names the class and the first probe); else any `bounded`, or an empty footprint, or any `dof_plus` or `dof_minus` with no probe of `cover` among `keys`, is `uncovered` (the detail names which); else `holed`. A footprint of only `dof_zero` regions is `holed` whatever the cover.
4. A key with no region at all (the planner holds no probe for it) cannot occur from `claimed`, which reads the regions; `warrant` of a key with no region is a ValueError.

Tests that must fail before the unit exists (frame `band`; regions built by hand with the stated codes):

| Case | Expected |
|---|---|
| rows: case `lt(n, 10)` then defining; probes at n = 5, 10, 15 | groups: `[n=5]` for the case; `[n=10, n=15]` for the defining row; fall-through `[]` |
| a refusal `lt(n, 0)` and a case `lt(n, 10)`; probe n = -1 | claimed by the refusal alone |
| only a case `lt(n, 10)`; probes 5, 10 | fall-through `[n=10]` |
| a row whose condition is Undefined at a probe | the probe is the fall-through's |
| footprint all `dof_zero`, cover empty | `holed` |
| one `dof_plus`, the cover holds a probe of the footprint | `holed` |
| one `dof_plus`, the cover holds none of them | `uncovered`, the detail says so |
| one `dof_minus` and one `dof_zero`, cover empty | `uncovered` |
| one `open` | `open_outcome`, detail names `open` and the probe |
| one `collision` | `open_outcome`, detail names `collision` |
| one `bounded` | `uncovered`, detail `bounded` |
| `open` and `bounded` together | `open_outcome` (the precedence) |
| an empty footprint | `uncovered`, detail names an empty footprint |
| `warrant` of a key with no region | ValueError |

#### 2K unit K5: `scaffold.py`, `derive`, the one entry

Purpose. Compose K2 to K4 into the scaffold of a slot, or the reason it has none: design items 2, 4, 8 and 9. Replaces: the bare-header slot of `form_plan` as what the first writer request opens (the slot stays the key).

Files. `uroboros/scaffold.py`, `uroboros/codes.py` (the `scaffold` source and its five rows), `tests/test_scaffold.py`, `tests/test_codes.py` (`SOURCE_NAMES["Scaffold"] = "scaffold"`; the count 137 to 142), the module rows of this document. Depends on. K2, K3, K4. Tier Sonnet.

Frozen interface.

```
derive(slot, obligations, partition, plan, brief, relations) -> Scaffold
    # slot: python_compiler.Slot; obligations: the confirmed obligations (state.confirmed); relations: the named relations;
    # the element sorts come from brief.declarations (scaffold_stages.element_sorts of the slot's Callable)
```

Rules.

1. A slot whose callable has no outcome role (a class, a constructor, a method of a class, a callable with no return annotation) is `no_shape`. A slot of a class with a known abstract value, and its constructor, is K14's: `derive` returns `no_shape` with the detail "a class slot: scaffold_class" until K14 routes it. A slot of a class with no known abstract value, or of a callable with no return annotation, has the detail "no outcome role, and no abstract value declared for the class: the language has no state for it". A slot that is a relation procedure is a callable of its own and takes its body from the relation: the term of `Relation.body` is its one defining row (K3 renders it).
1b. A method of a class with no known abstract value and no expression obligation of its own is `no_shape` with the detail "its behaviour is stated across calls and the class declares no abstract value", whether or not a history mentions it.
2. The rows are `scaffold_rows.rows_of`. Each row is written by K3, a refusal as `if <condition>: raise <E>` and a case rule as `if <condition>: return <outcome>`, in row order, with case rules of one literal outcome grouped into one branch (K-S15), the defining relation as `return <outcome>`; holes of a row's outcome take ids in source order across the whole body. A row's `unsettled` makes the scaffold `no_shape` with that reason.
3. Footprints come from `scaffold_warrant.claimed`; a hole of a row is given that row's keys as `moves`. If some probe is claimed by no row and the last row is not a defining relation, one fall-through hole follows the table: `return HOLE_<id>`, kind the declared return sort (`no_shape` when it is not a sort of `values.SORTS`), whitelist by kind, scope the inputs, stage `result`, says "", moves the unclaimed keys. When no row exists and the unit has regions, the fall-through is the whole body.
4. Each hole is warranted by `scaffold_warrant.warrant`; the first unwarranted hole, `open_outcome` before `uncovered`, gives the code, with its detail and the probe keys; no source. Otherwise the code is `holed` when any hole exists, else `derived`.
5. The source is the declared header (`Callable.header` without its trailing ` ...`) followed by the body, written by `ast.unparse` of the assembled def, so its text is deterministic. A name in the body that begins with `HOLE_` and is not a placeholder, a parameter so named, or a def whose header does not parse is `no_shape`.
6. `derive` makes no model call and reads nothing but its arguments; the same arguments give an equal `Scaffold`.
7. The codes: the `scaffold` source and its five rows are added to The code table after the Confirmer's, with `SCAFFOLD_CODES` of K1 replaced by `codes.codes_of("scaffold")`.

Tests that must fail before the unit exists (the obligations are rows of K2's table; the partition and the plan are built by hand with the stated classes and a cover):

| Case | Expected |
|---|---|
| `band`: case `lt(n, 10)` → 5; case `not(lt(n, 10))` → 7; every probe `dof_plus`, cover non-empty | `derived`; source `def band(n: int) -> int:` then `    if n < 10:` / `        return 5` / `    if not n < 10:` / `        return 7`; no hole |
| `pay`: defining `mul(hours, rate)` | `derived`; the body `return hours * rate` |
| `band`: case `lt(n, 3)` → 5, case `gt(n, 8)` → 5, case `eq(n, 5)` → 6 | one branch for the value 5: `if n < 3 or n > 8:` / `    return 5`, then `if n == 5:` / `    return 6` (K-S15) |
| `band`: case `lt(n, 3)` → 5 and case `gt(n, 8)` → `add(n, 1)` | two branches (the second outcome is not a literal) |
| `band`: two refusals of the same class | two guards, not grouped |
| `band`: refusal `lt(n, 0)`, case `lt(n, 10)` → 5, defining → 7 | `derived`; the raise first, the branch second, the return last |
| `share`: defining `trunc(truediv(total, parts))`, probes `dof_plus` with a cover | `holed`; `return HOLE_h1`; one hole, kind `int`, says `trunc((total / parts))`, moves the row's keys |
| `band`: no obligation, every probe `dof_zero` | `holed`; `return HOLE_h1` with kind `int`, scope `("n",)`, says "" |
| `band`: required `ge(result, 0)` only, probes `dof_minus`, cover holds one | `holed`, one fall-through hole |
| the same with an empty cover | `uncovered` |
| `band`: a probe `open` | `open_outcome`; no source |
| `band`: a probe `collision` | `open_outcome` |
| `small` (elements `{"xs": "int"}`): defining `Quant("all", "x", "xs", ge(trunc(truediv(x, 2)), 0))` | `holed`; `return all((HOLE_h1 >= 0 for x in xs))`; the hole stage `element`, kind `int` |
| `Stack.size`: the constructor `Stack.__init__`, the class with no abstract value | `no_shape`, detail "no outcome role" |
| a method with a declared return and only a `HistoryObligation` of its class, the class with no abstract value | `no_shape`, detail names the missing abstract value |
| a callable with no return annotation | `no_shape` |
| a parameter named `HOLE_x` | `no_shape` |
| `share` with a term whose sort is not settled | `no_shape`, detail names the term |
| the same arguments twice | equal `Scaffold`s |
| `band` with the literal 10 changed to 11 in the case rule | the source differs in that line only; nothing else about the scaffold differs (the acceptance of prompt 246, at this layer) |
| `band` with every obligation `proposed`, every probe `dof_zero` | `holed`, the fall-through hole only: a proposed obligation is never a row |
| `tests/test_codes.py` | 142 rows; the sources in order |

#### 2K unit K6: `scaffold_fill.py`, a fill checked before anything runs

Purpose. Design item 7: the deterministic check of one fill against its hole, the answer to "a name outside the hole's scope is `bad_reply:scope:<name>`" of the earlier system, rebuilt over `ast`. Replaces: the part of `python_compiler.compile_reply` that judged a whole def's names after the fact, for fills.

Files. `uroboros/scaffold_fill.py`, `uroboros/codes.py` (the Compiler's `result_kind`), `tests/test_scaffold_fill.py`, `tests/test_codes.py` (the count 142 to 143), the module rows of this document. Depends on. K1. Tier Haiku.

Frozen interface (pure).

```
Fill(code, hole_id, expr, text, detail)       # frozen. code: one of codes.codes_of("compiler"); expr: the ast.expr when admitted, else None
check_fill(hole, text, function_name, roles) -> Fill
```

Rules. The checks run in order and the first refusal is the result; the detail names the hole and the node, name or kinds.

1. `syntax`: `ast.parse(text, mode="eval")` fails, the text is empty, or it holds more than one expression or a statement.
2. `scope`: a node whose class name is not in the hole's whitelist `nodes`; a `Call` whose function is not a Name in the whitelist `calls`; a `Name` that is not in the hole's `scope`, a variable bound by a generator inside it, or a whitelisted call name; the slot's own `function_name` (no recursion); a `GeneratorExp` that is not the one argument of `all` or `any`.
3. `result_kind`: the static kind of the expression is decided and is not the hole's. The static kind is computed structurally: a `Constant` is its type's sort; a `Name` is its declared role sort; `BinOp`: `Div` is `float`, `FloorDiv` and `Mod` and `Add`, `Sub`, `Mult` over `int` and `int` are `int`, over a `float` operand `float`, `Add` over two `str` is `str`; `Compare`, `BoolOp`, `Not`, `all`, `any` and `bool(...)` are `bool`; `len` is `int`; `int(...)`, `float(...)`, `str(...)`, `round(x)` (one argument) are `int`, `float`, `str`, `int`; `abs(x)` is the sort of `x`; any other form is not decided. A decided kind that is not the hole's (an `int` hole given a `float` or a `bool`; an `int` and a `float` do not mix) is the refusal; an undecided kind is admitted (the observer decides).
4. Otherwise `admitted`, with `expr` the parsed node.

Tests that must fail before the unit exists (hole `h1`, kind `int`, whitelist `value`, scope `("total", "parts")`, function `share`, roles `total: int`, `parts: int`, unless said):

| Fill | Expected |
|---|---|
| `total // parts` | admitted |
| `int(total / parts)` | admitted |
| `total //` | `syntax` |
| `a; b`; `x = 1`; the empty string | `syntax` |
| `rate * parts` | `scope`, the detail names `rate` |
| `total.bit_length()` | `scope`, the detail names `Attribute` |
| `[t for t in range(3)]` | `scope` |
| `1 if total else 2` | `scope` (`IfExp`) |
| `__import__('os')` | `scope` (a call outside the list) |
| `share(total, parts)` | `scope` (the slot's own name) |
| `total / parts` | `result_kind` (a `float` for an `int`) |
| `total > parts` | `result_kind` (a `bool` for an `int`) |
| `str(total)` | `result_kind` |
| `min(total, parts)` | admitted |
| hole kind `bool`, whitelist `condition`: `total > parts and parts != 0` | admitted |
| the same hole: `total + parts` | `result_kind` |
| the same hole: `all(t > 0 for t in xs)` with `xs` in scope | admitted; with `t` also read outside the generator: `scope` |
| the same hole: `total > parts if parts else False` | `scope` |
| `tests/test_codes.py` | 143 rows; the Compiler's `result_kind` row follows `excluded_realization` |

#### 2K unit K7: `scaffold_assemble.py`, fills in, fills back out

Purpose. The substitution of admitted fills into a scaffold, and the recovery of fills from a def built from it, for the request to show a kept or excluded def's fills (K-S5). Replaces: nothing; it is the step the earlier `contract.fill` did.

Files. `uroboros/scaffold_assemble.py`, `tests/test_scaffold_assemble.py`. Depends on. K1. Tier Haiku.

Frozen interface (pure).

```
assemble(scaffold, fills) -> str            # fills: {hole id: ast.expr}; the def's text by ast.unparse
recover(scaffold, source) -> dict[str, str] # {hole id: the fill's text} read from a def with the scaffold's shape; ValueError when source does not have it
```

Rules.

1. `assemble` is ValueError for a scaffold that is not `holed`, a hole with no fill, or a fill for no hole. It replaces each `Name(HOLE_<id>)` by the fill's node (a fill is a complete expression, so parenthesization is `ast.unparse`'s), and returns the def's text. A scaffold with a choice and no fills for it is ValueError (a choice is resolved by K14, never here).
2. `recover` parses `source` and the scaffold's source and walks them together; each placeholder position gives the text `ast.unparse` writes for the node there; any other difference between the two is a ValueError (the def was not built from this scaffold).
3. `recover(scaffold, assemble(scaffold, fills))` gives `{id: ast.unparse(node)}` for every fill.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| scaffold `return HOLE_h1`, fill `total // parts` | `def share(total: int, parts: int) -> int:` then `    return total // parts` |
| scaffold `return all((HOLE_h1 >= 0 for x in xs))`, fill `x // 2` | `    return all((x // 2 >= 0 for x in xs))` |
| two holes, two fills | both substituted |
| a fill that is a sum, in a position of higher precedence (`HOLE_h1 * 2`, fill `a + b`) | `(a + b) * 2` |
| a missing fill; a fill for `h9` | ValueError each |
| a scaffold that is `derived` | ValueError |
| `recover` of an assembled def | the fills' text |
| `recover` of a def with a changed derived line | ValueError |
| the round trip | equal |

#### 2K unit K8: `scaffold_schema.py` and `scaffold_write.py`, the decode-time schema and the one call

Purpose. Design item 7: the schema the model is decoded under, derived from the scaffolds of a move, and the one writer call for holes and choices. Replaces: `writer.write`'s free-text call and its `EXAMPLE` for any request that has a scaffold.

Files. `uroboros/scaffold_schema.py`, `uroboros/scaffold_write.py`, `tests/test_scaffold_schema.py`, `tests/test_scaffold_write.py`. Depends on. K1, K6; the built `model_client.py`, `budget.py`. Tier Haiku.

Frozen interface.

```
schema(scaffolds) -> dict
    # {"type": "object", "properties": {"choices": {"type": "object", "properties": {key: {"enum": labels}}, "required": [...], "additionalProperties": false},
    #   "holes": {"type": "object", "properties": {hole key: {"type": "string", "minLength": 1}}, "required": [...], "additionalProperties": false}},
    #  "required": ["choices", "holes"], "additionalProperties": false}
HoleReply(code, text, fills, choices, missing, extra, reply)
    # frozen. code: one of codes.codes_of("writer"); fills: ((hole key, text), ...); choices: ((choice key, label), ...); missing: the keys with no value; extra: the keys the reply held outside the schema; reply: the model_client.Reply
write_holes(request, scaffolds, *, num_predict, timeout, chat=model_client.chat) -> HoleReply
```

Rules.

1. The key of a hole is `scaffold_shapes.hole_key(path, id)`; of a choice, `<dotted path>#<id>` too. `schema` is ValueError for no scaffold with a hole or a choice.
2. `write_holes` sends `request` as one user message with no system message and no example turn, `think=False`, `format=schema(scaffolds)`, through `chat` (the one client, `model_client.chat`'s `format` parameter), with the given `num_predict` and `timeout`.
3. A reply whose `code` is not `replied` has no fills and every key missing, as `writer.write` does. A reply that is `replied` and parses as an object gives each present hole key's string as a fill, each present choice key's string as a choice, the keys not in the schema as `extra` (recorded and never used: "anything that the small agent does should be checked"), and the keys the schema requires but the reply lacks as `missing`. A reply that is not JSON or not an object is `replied` with no fills and every key missing, its text kept.
4. `write_holes` makes exactly one `chat` call.
5. `HoleReply` has the attributes `next_move` and `run` read of `WriterReply` (`code`, `text`, `reply`) and `missing`, here hole and choice keys; until K15 `State.writer_reply` is typed `WriterReply | HoleReply`.

Tests that must fail before the unit exists (a fake `chat`):

| Case | Expected |
|---|---|
| `schema` of one scaffold with hole `h1` and no choice | `holes` has the one key `m.share#h1`; `choices` has none; `additionalProperties` False throughout |
| `schema` with a choice `representation` of labels `a`, `b` (a fixture: no abstraction has two representations in the first dictionary) | `choices.properties["m.Stack#representation"]["enum"] == ["a", "b"]` |
| `schema` of two scaffolds | the keys of both; a hole key never occurs twice |
| `schema` of scaffolds with no hole and no choice | ValueError |
| a reply `{"choices": {}, "holes": {"m.share#h1": "total // parts"}}` | `replied`; fills `(("m.share#h1", "total // parts"),)`; none missing |
| the reply lacks the hole | `missing` holds the key |
| the reply holds `holes.m.other#h1` | `extra` holds it; it is in no fill |
| the reply is `not json` | `replied`, no fills, every key missing, the text kept |
| the fake reports `reply_incomplete` | no fills, every key missing, code `reply_incomplete` |
| the fake reports `unavailable` | the same with `unavailable` |
| the call made | one; `format` equals `schema(...)`; one message; no system message; `think` False |
| the reply allowance is the caller's | `num_predict` is passed through unchanged |

#### 2K unit K9: `next_move.py`, `state.py`, `episode.py`: the move carries the scaffolds

Purpose. Design items 9 and 11: a `Move` that opens slots carries the scaffold of each; `repair` opens the hole that holds the contradicted probe; a scaffold that is not complete is a hand-back or a question. Replaces: a `construct`, `reconstruct` or `repair` that opens a bare header.

Files. `uroboros/next_move.py` (`Move.scaffolds`, added last with default `()`; `construct`, `reconstruct`, `repair` and `form_move` build them), `uroboros/state.py` (no field is added: the plan, the partition, the obligations and the form plan are in the State; a helper `scaffolds_for(state, slots)` here or in `next_move`), `uroboros/episode.py` and `docs/EPISODE.schema.json` (a `Scaffold`, its holes and choices are encoded; the schema gains their entries), `tests/test_next_move.py`, `tests/test_state.py`, `tests/test_episode.py`, `tests/test_episode_schema.py`. Depends on. K5, K7. Tier Sonnet.

Rules.

1. `Move.scaffolds` is `((slot path, Scaffold), ...)` for the slots the move opens, in the slots' order, each from `scaffold.derive(slot, state.obligations confirmed, state.partition, state.plan, state.brief, relations)`; it is `()` for a move that opens no slot. A `Move` built without it is as before.
2. A `construct` move is returned only when every scaffold is `derived` or `holed`: a module with one slot missing cannot be observed, so one slot without a shape hands the run back, naming it. A scaffold with `open_outcome` at construct (a question is pending for it, so `ask` has met it: the rule order puts `ask` before `construct`) is the move `hand_back`, its residual `scaffold: open_outcome at <slot>: <detail>` (a fault in the state, named, never a hole). `uncovered` and `no_shape` are `hand_back` with the residual `scaffold: <code> at <slot>: <detail>`. This is the intent residual of Knowability §10 where the partition has an open region, and a named absence otherwise.
3. The warrant of such a move names the codes: `(scaffold, derived)` or `(scaffold, holed)` beside the existing warrant.
4. `reconstruct` reopens exactly the refused or missing holes (a missing key reopens the slot its path part names; the scaffold of that slot is derived again, equal to the one before, so that the hole is the same): the scaffold of the slot is the same (derived again, equal to the one before), and `Move.refusals` carries `(slot path, code, "<hole key>: <detail>")`; after a `reply_incomplete` only the first hole is reopened.
5. `repair`: the step names an obligation and the contradicted observation names a test and so a probe. The hole whose `moves` hold that probe's key is the one opened: the move's scaffold is that slot's, with `fills` set from `scaffold_assemble.recover` of the kept def (the incumbent's, else the candidate's), and the contradicted fill is the one to change. A probe that no hole holds is in derived text: the move is `hand_back` with the residual `scaffold: derived text contradicted at <probe> in <slot>: the premises derived it` (the observer and the derivation disagree: a fault, never a request; the spec's decision, K-S14).
6. `Move.current` holds, for a scaffolded slot, the kept def text, as before; `exclusions` are whole def texts, as before (K-S5).
7. `episode.py` encodes `Scaffold`, `Hole` and `Choice` exactly and totally, and decodes them; `EPISODE.schema.json` validates them.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| a state of the `band` contract, no incumbent | `construct`; `scaffolds` holds one `derived` scaffold; the warrant holds `("scaffold", "derived")`; `slots`, `tests`, `exclusions` as before |
| a state of the `share` contract with a trunc definition | `construct`; one `holed` scaffold with one hole |
| a state whose partition has an `open` probe and a pending question | `ask`, as before (a test that this rule precedes `construct`) |
| a state whose scaffold is `open_outcome` and no question pending | `hand_back`, the residual names the slot and the probe |
| a state whose scaffold is `no_shape` (a method of a class with no known abstract value) | `hand_back`, the residual `scaffold: no_shape at <slot>` with the detail |
| a state whose scaffold is `uncovered` | `hand_back`, the residual `scaffold: uncovered at <slot>` |
| `reconstruct` after a `scope` refusal of one hole of two | the scaffold of that slot; the refusal `("m.f", "scope", "m.f#h2: ...")` |
| `repair`, the contradicted probe lies in a hole's footprint | the scaffold with `fills` set, the hole named by the step; the previous def in `exclusions` |
| `repair`, the contradicted probe lies in derived text | `hand_back`, the residual names the probe |
| `Move(...)` built as the existing tests build it | equal to before; `scaffolds == ()` |
| episode round trip of a State and a Move with scaffolds | decodes equal; every entry validates against the schema |
| the existing rows of `tests/test_next_move.py` that assert `slots`, `tests`, `exclusions`, `current` of construct, reconstruct and repair | pass unchanged; the rows that script a bare-header slot are listed by the suite's failure and rewritten in the same commit, none deleted |

#### 2K unit K10: `render_enforcement.py`, `render_request.py`: the holes, one derivation, two renderings

Purpose. Design items 7 and 11: the enforcement carries the scaffolds and the decode-time schema; the request shows the scaffold and its holes, never a bare header. Replaces: `render_request._functions` and `_INSTRUCTIONS` for a move that has scaffolds; the bare-header rendering for any move that opens a slot.

Files. `uroboros/render_enforcement.py` (`Enforcement.scaffolds` and `Enforcement.schema`), `uroboros/render_request.py`, `tests/test_render_enforcement.py`, `tests/test_render_request.py`. Depends on. K8, K9. Tier Sonnet.

Rules.

1. `Enforcement` gains `scaffolds` (the move's) and `schema` (`scaffold_schema.schema` of the scaffolds that have a hole or a choice, else None). Both derive from the one Move, never from the State.
2. `request(move, module, brief)` for a move with scaffolds: the sections of the present request in the present order, with section 2 replaced by **"Functions (derived; fill only the holes):"** (each scaffold's source in a Python fence, a hole as its `HOLE_` name; for a `repair` the kept def text with the hole's fill in place), then **"Holes:"** (one line per hole: its key, its kind, the names it may read, the syntax it may use as a short list from its whitelist, and, when `says` is not empty, "the contract says: <says>"), then **"Choices:"** (one line per choice: its key and its labels), then the rest as before. A scaffold with no hole and no choice is not shown to the writer at all; a move whose scaffolds are all so has no request, and `request` is a ValueError for it ("a derived move has no writer request"). No fence of a request holds a bare header (a line ending `: ...`).
3. The section "Do not write these again:" shows, for each excluded def of the move, the fills of the holes the move opens (`scaffold_assemble.recover`), as `<hole key>: <fill>`.
4. The request and the schema name the same holes, kinds, scope names and labels: a test derives both from one Move and compares the sets. They may differ in wording, never in content (prompt 284).
5. **The instructions, the lead's drafts** (Prompt text; kept only after the held-out evaluation), one per kind: construct, `Fill each hole in the functions below so that every check under "Checks" holds. A hole is one Python expression; write only that expression, reading only the names listed for it.`; reconstruct, `Your last reply was refused. Fill these holes again so that the reasons under "Refused" no longer apply and every check holds.`; repair, `Change the fill of the hole below so that the function computes what the contract says, not what it computes now.`; repair_prerequisite, `Change the fill of the hole below so that every check can run to its end.`; form_move, `Change the fill of the hole below as described, keeping the function's behaviour exactly the same.`
6. The request never contains a pass count, a score or a count of tests (as before).

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| construct, one holed scaffold (`share`) | sections in order: the instruction; the brief's words; "Functions (derived; fill only the holes):" with `return HOLE_h1`; "Holes:" with the line for `m.share#h1`, kind `int`, reads `total, parts`, "the contract says: trunc((total / parts))"; "Checks:" |
| a scaffold with a choice | "Choices:" lists its key and labels |
| two scaffolds | one "Functions" section with two fences |
| repair on a hole | the kept def with the contradicted fill in place; "What is wrong:" as before; "Do not write these again:" shows `m.share#h1: <fill>` |
| a move whose scaffolds are all `derived` | `request` is a ValueError; `enforce` still returns an Enforcement with `schema` None |
| any request | no line ends with `: ...`; none contains "Write the body of" |
| `enforce(move).schema` and the request's holes | the same keys, kinds, scopes, labels |
| a bare-header move kind with no scaffolds (a hand-built Move) | unchanged output (`scaffolds == ()` keeps the existing rendering until K15) |
| the repair's instruction text | the draft above, verbatim |
| no pass count in any request | no digit run follows "pass" |
| the existing rows of `tests/test_render_request.py` and `tests/test_render_enforcement.py` | pass unchanged for moves without scaffolds |

#### 2K unit K11: `run.py`, `cli.py`, `record.py`: derived slots kept, holed slots written and checked

Purpose. Design items 9 and 11: the run loop takes a derived scaffold as the candidate with no call, writes only the holes of the others, checks each fill, assembles, compiles, observes. One loop: `_take_reply`'s kept, pending, refused, observed and settled steps are unchanged. Replaces: `run._write`'s whole-definition request and `_send`'s `writer.write` for a slot that has a scaffold; the `run.kept` of a slot is now a derived or an assembled def.

Files. `uroboros/run.py`, `uroboros/cli.py` (`real_instruments` gains `write_holes`), `uroboros/record.py` (the `scaffold` entry), `tests/test_acceptance.py`, `tests/test_contract_acceptance.py`, `tests/test_two_sign_acceptance.py`, `tests/test_reader_register_acceptance.py`, `tests/test_cli.py`, `tests/test_episode*.py`. Depends on. K6, K7, K8, K9, K10. Tier Sonnet.

Rules.

1. `_write` for a move with scaffolds: each `derived` scaffold is kept at its slot at once (`run.kept`), with one `scaffold` entry in the run record (the slot, the code, the source's digest) and no request, no writer call and no `request` entry. If every slot of the move is derived, the module is assembled, compiled by `python_compiler.compile_reply` against the declared header, observed and settled, as `_take_reply` does after a reply.
2. For the `holed` scaffolds one request is rendered (K10), `record.is_repeated` is applied to it as now, and `instruments.write_holes` is called once for all of them with an allowance in proportion to the size of what is shown (`budget.reply_allowance` over the scaffolds' sources, the holes' lines and the checks).
3. Each fill of the reply is checked by `scaffold_fill.check_fill`; an admitted one is assembled (`scaffold_assemble.assemble`) and the assembled def is compiled by `compile_reply` (declaration, excluded realization). A refused fill, a missing key, a label outside the schema, or a refusal of the assembled def is a `Compiled` for the slot with the code of the refusal and the detail `<hole key>: <what>`; the slot is refused, the others kept, exactly as a refused def is today (`_refused`, the candidate, the ladder of error kinds). `reply_incomplete` and `unavailable` are as before.
4. No choice arises on the run path in the first dictionary: each abstraction has one representation (design item 6). The choice machinery (K1's `Choice`, K8's schema) is exercised by fixtures and is for a second representation admitted by K-S9. A key outside the schema is refused as above.
5. The record keeps the reply, the fills, the `extra` keys and the checks, as it keeps the reply and the compile of a def; the episode's `writer` call carries the schema and the fills.
6. `--from` (Q7, the spec's recommendation, open): the incumbent is the first candidate; a `repair` on a slot with a scaffold opens its holes as above and the assembled def replaces the incumbent's def at that slot, the transition comparator keeping every protected obligation; a slot with `no_shape` hands back.
7. The tests that script a whole-definition writer reply: the suite is run before the unit and the failures after it are listed with their reasons. A test whose reason is that its slot is now derived is rewritten to assert that `write_holes` is **not** called and that the candidate equals the derived text; one whose slot is now holed has its scripted reply rewritten to the hole's fill; any other failure stops the unit and goes to the lead. Each rewritten test is named in the commit, none deleted (2R unit 1's way). The files are `tests/test_acceptance.py`, `tests/test_contract_acceptance.py`, `tests/test_two_sign_acceptance.py`, `tests/test_reader_register_acceptance.py`, `tests/test_cli.py` and `tests/test_episode*.py`.

Tests that must fail before the unit exists (through `cli.main`, the readings supplied, every instrument but the writer real, the writer scripted and failing if called where a row says not):

| Case | Expected |
|---|---|
| the `band` contract of two rules | `write_holes` is not called; the record has a `scaffold` entry `derived` and no `request`; the delivered module is the derived text |
| the `share` trunc contract, a scripted fill `int(total / parts)` | one `write_holes` call; the fill admitted; assembled; observed; delivered, or repaired through the one hole by the tests |
| a scripted fill naming `rate` | refused `scope`, naming `m.share#h1` and `rate`; the observer is not called for that candidate; the next move is `reconstruct` and its request names the refusal |
| a scripted fill of the wrong kind | refused `result_kind` the same way |
| a scripted reply not in the schema's keys | `extra` is recorded; the fill missing; refused |
| a contradicted test on a holed slot | `repair`; the request opens the hole; the previous def is excluded; a repeated fill is refused `excluded_realization` |
| a contradicted test on derived text | the run hands back with the residual of K9, and no request |
| two slots, one derived and one holed | one call, for the holed; both kept; one module |
| a request identical to an earlier one with the state unchanged | detected and not sent, as before |
| the episode of a derived run | validates; its steps and calls show the `scaffold` entry |
| `--from` with a derivable slot | the incumbent observed first; a repair opens a hole; a lost protected obligation rejects the candidate |

#### 2K unit K12: `form_moves.py`, `next_move.py`: the dictionary's gates and a form move over holes

Purpose. Design item 10 and FORM.md: `form_moves` reads the gates from the one dictionary; a form move that only the writer can carry out is a request over the holes of its region; a constructive verdict on a region with no hole is a named residual (Q6). Replaces: `form_moves._TEMPLATE_GATES`, built from `TEMPLATE_GRAMMAR` directly, and the whole-def form-move request.

Files. `uroboros/form_moves.py`, `uroboros/next_move.py`, `tests/test_form_moves.py`, `tests/test_next_move.py`. Depends on. K1, K9, K10. Tier Sonnet.

Rules.

1. `form_moves._mechanism_and_gate` reads a template move's gate through `scaffold_shapes.gate_of`, and its family names through `scaffold_shapes.moves()`; the values are those it had (a test pins them).
2. A `form_move` whose mechanism is `writer_request` is built only when the region's scaffold has a hole; the move carries that scaffold and the request is over the hole (K10). For a region whose scaffold has no hole, the verdict is constructive and no move is built: the residual `form: <family> at <region> is constructive on derived text: no hole to change` is named in `residuals`, and `deliver` is not blocked by it (it is an ambiguous-like named residual; Q6).
3. `extract_function` and `lint_fix` keep their deterministic mechanisms (Detective's transform, the linter's own fix), as before.
4. The form budget counts a residual of rule 2 as no progress and no move.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `moves()` through `form_moves` for a `memoize` verdict | the same `Move`, family and gate as before |
| a constructive `deduplicate` on a holed region | one `form_move` carrying the scaffold; the request has "Holes:" |
| a constructive `deduplicate` on a derived region | no move; the residual of rule 2 in the report |
| a constructive `extract_function` on a derived region | the Detective transform, as before |
| a destructive or ambiguous verdict | as before |
| `deliver` with the residual of rule 2 pending | not blocked |

#### 2K unit K13: `scaffold_repr.py`, the family of mutable data abstractions

Purpose. Design item 6: the standard abstractions, each with its operations, their defining relations and its one representation, and the differential check that gates any further representation. Replaces: nothing (the earlier `collect_mapping` archetype was a problem-shaped catalogue entry and is not ported). The units K13a to K13d are one module built in four commits, one abstraction each, so that each is small.

Files. `uroboros/scaffold_repr.py`, `tests/test_scaffold_repr.py`. Depends on. K1 and Phase 2M unit 2 (the state terms its relations are written in). Tier Haiku.

Frozen interface (pure).

```
ATTRIBUTE = "{role}"                          # the placeholder in a body for the state attribute: the attribute is the abstract role's own name, self.<role> (prompt 092), never a generic name
Operation(name, kind, params, relation)       # frozen. kind: "constructor", "selector" or "mutator"; params: the parameter names, after self; relation: ((applicability, body), ...) over the placeholder role R and the params, terms of Phase 2M (before.R, after.R, put, delete, adjoin, append, tail)
Abstraction(name, operations, source)         # frozen. source: the SICP section it is taken from
Representation(abstraction, name, attribute_init, bodies, abstraction_text)
    # frozen. attribute_init: the Python expression the constructor assigns to the state attribute; bodies: {operation name: the Python source of the operation's body statements over ATTRIBUTE},
    # for every operation but the constructor; abstraction_text: a Python expression over ATTRIBUTE that gives the abstract value (the role's concrete sort)
ABSTRACTIONS: dict[str, Abstraction]          # table, queue, counter, set
REPRESENTATIONS: dict[str, tuple[Representation, ...]]   # one entry per abstraction in the first dictionary
representations(abstraction) -> tuple[str, ...]          # the labels; ValueError for an unknown abstraction
operation_text(abstraction, representation, operation, params, role) -> str   # the body with the method's parameter names and the role's name in place of ATTRIBUTE, one statement list; ValueError for a role that is not an identifier or is a Python keyword
relations(abstraction, operation) -> tuple[tuple[Term, Term], ...]
abstract_text(abstraction, representation, role) -> str
differential(abstraction, trace) -> bool      # run one trace of operations on each representation and compare each selector's result and the abstraction text with the abstraction's relations evaluated as a model
```

Rules.

1. Every body mentions the state only as `ATTRIBUTE` (so `self.<role>`), and only the operations of its own abstraction are defined for it.
2. **One representation per abstraction** (the lead's decision, 2026-12-08, from the admission law; Rohan's family "Yes, this is correct" is of the abstractions). With one representation the representation is fixed and is not a choice of the 4B (design item 6). A second enters only by DETERMINISTIC_SICP §4.2 item 3 (K-S9): a justification independent of any brief, a population measurement, an out-of-sample validation, and the differential check below against the first. A second `counter` representation has no justification.
3. **Provisional.** The abstractions, their operations and their representations stand "admitted on mechanism; population measurement and out-of-sample validation pending" (K-S9); Phase 2M's held-out evaluation measures them, and one that fails is reverted. The operations marked † (`remove` of a table and of a set, `count` of a table, a queue and a set) are admitted by the lead (2026-12-08: briefs state removal, and Python's container protocol has both); they are not in SICP's text for those structures (§3.3.3 gives a table `lookup` and `insert!`, §2.3.3 a set `element-of-set?` and `adjoin-set`, §3.3.2 a queue `empty-queue?`, `front-queue`, `insert-queue!`, `delete-queue!`).
4. `differential` is exhaustive over a finite alphabet: every trace of up to four operations drawn from the abstraction's operations with the arguments `{0, 1}`; after every operation each selector's result and `abstraction_text` equal the relations' model. It is the gate of an entry (K-S9) and the check a second representation must also pass against the first: an entry that fails it is not in `REPRESENTATIONS`.
5. The relations (R is the one role; `before.R` and `after.R` are `AtEvent("R", ...)`). A selector's relation has two pairs: the identity `after.R == before.R` (applicability `Lit(True)`) and its result relation. `table`: `insert(key, value)`: `Lit(True)`, `after.R == put(before.R, key, value)`; `lookup(key)`: `in(key, before.R)`, `result == getitem(before.R, key)`; `remove(key)` †: `in(key, before.R)`, `after.R == delete(before.R, key)`; `count()` †: `Lit(True)`, `result == len(before.R)`. `queue`: `insert(item)`: `after.R == append(before.R, item)`; `front()`: `gt(len(before.R), 0)`, `result == getitem(before.R, 0)`; `delete()`: `gt(len(before.R), 0)`, `after.R == tail(before.R)`; `is_empty()`: `result == eq(len(before.R), 0)`; `count()` †. `counter`: `add(amount)`: `after.R == add(before.R, amount)`; `value()`: `result == before.R`. `set`: `adjoin(item)`: `after.R == adjoin(before.R, item)`; `contains(item)`: `result == in(item, before.R)`; `remove(item)` †: `in(item, before.R)`, `after.R == delete(before.R, item)`; `count()` †. The constructor of each is `after.R == {}`, `[]`, `0` or `set()`. Outside an applicability the relation says nothing; what the text does there is the contract's, by a refusal (K14 rule 3) or left free.
6. The abstraction is what a differential test of derived code reads (K17); the observer does not read it (Phase 2M, design item 10).

| Abstraction | Source | Operations | Representation |
|---|---|---|---|
| `table` | SICP §3.3.3 | `lookup(key)` selector, returns the value or `None`; `insert(key, value)` mutator; `remove(key)` mutator †; `count()` selector † | `dict`; attribute `{}`; abstraction text `ATTRIBUTE` |
| `queue` | SICP §3.3.2 | `is_empty()` selector; `front()` selector, the oldest item (a ValueError on an empty queue, as SICP's error); `insert(item)` mutator at the rear; `delete()` mutator at the front, returns nothing; `count()` selector † | `deque` (`collections.deque`); attribute `deque()`; abstraction text `list(ATTRIBUTE)` |
| `counter` | SICP §3.1.1 | `value()` selector; `add(amount)` mutator; the constructor sets 0 | `int`; attribute `0`; abstraction text `ATTRIBUTE` |
| `set` | SICP §2.3.3, made mutable by §3.1's assignment | `contains(item)` selector; `adjoin(item)` mutator, a no-op when present; `remove(item)` mutator †; `count()` selector † | `set`; attribute `set()`; abstraction text `ATTRIBUTE` |

Tests that must fail before the unit exists (each abstraction's block is its own commit; † rows are part of the block):

| Case | Expected |
|---|---|
| `ABSTRACTIONS` | exactly `table`, `queue`, `counter`, `set`, in that order, each with its SICP section |
| `representations("table")`, `("queue")`, `("counter")`, `("set")` | `("dict",)`, `("deque",)`, `("int",)`, `("set",)` |
| `representations("stack")` | ValueError |
| `operation_text("table", "dict", "lookup", ("k",), "values")` | `return self.values.get(k)` |
| `operation_text("table", "dict", "insert", ("k", "v"), "values")`; `"remove"` ; `"count"` | `self.values[k] = v`; `del self.values[k]`; `return len(self.values)` |
| `operation_text("queue", "deque", "insert", ("x",), "waiting")`; `"delete"`; `"front"` | `self.waiting.append(x)`; `self.waiting.popleft()`; `return self.waiting[0]` |
| `operation_text("counter", "int", "add", ("n",), "count")` | `self.count += n` |
| `operation_text("set", "set", "adjoin", ("x",), "members")`; `"remove"`; `"contains"` | `self.members.add(x)`; `self.members.remove(x)`; `return x in self.members` |
| `operation_text(..., role="class")` or a role that is not an identifier | ValueError |
| `relations("table", "insert")`; `relations("queue", "delete")` | the `put` pair; the `tail` pair with its applicability |
| `abstract_text("queue", "deque", "waiting")` | `list(self.waiting)` |
| `differential` of each abstraction over every trace of length at most 4 | True |
| a deliberately wrong representation (`insert` that does not store) in a throwaway test | `differential` is False |
| every body, parsed | `ast.parse` succeeds; the only attribute read is the role's own name |
| the operation names of each abstraction | exactly those of the table above |

#### 2K unit K14: `scaffold_class.py`, a class's scaffold from its effect obligations

Purpose. Design item 6: a class's methods are the fixed operations of one abstraction behind the barrier, each method bound to its operation by the relation of its effect obligations (Phase 2M); the representation is the abstraction's one and is fixed. Replaces: the writer's whole-class and whole-method writing, for a class whose abstract value is known and whose methods bind; and the handed `ClassPlan` of the first draft, which `bind` now produces.

Files. `uroboros/scaffold_class.py`, `uroboros/scaffold.py` (`derive` routes the slots of a class with a known abstract value, and its constructor, to `derive_class`; K5's detail "a class slot: scaffold_class" goes), `tests/test_scaffold_class.py`, `tests/test_scaffold.py`. Depends on. K5, K7, K13, and Phase 2M units 5, 6 and 9 (the abstract value and the effect obligations, the default, the regions per state). Tier Sonnet.

Frozen interface.

```
Binding(method, operation, params)             # frozen. method: a declared method name; operation: an operation name of the abstraction; params: the method's parameter names, in the operation's order
ClassPlan(path, role, abstraction, bindings, representation)
    # frozen. role: the abstract role's name, which is also the state attribute (self.<role>); representation: the abstraction's one label
NoPlan(path, why)                              # frozen. why: the method and what was not matched
bind(brief, obligations, path) -> ClassPlan | NoPlan
    # obligations: the confirmed obligations and the frame defaults (state.confirmed, Phase 2M unit 6's defaults)
derive_class(plan, brief, obligations, partition, plan_of_separators, relations) -> dict[tuple[str, ...], Scaffold]
    # one Scaffold per slot of the class: its `__init__` and each bound method, keyed by slot path
```

Rules.

1. `bind` reads the class's known `AbstractValue` (Phase 2M unit 1). One role gives the abstraction by its abstract sort: `map` is `table`, `sequence` is `queue`, `counter` is `counter`, `set` is `set`; a `scalar`, or more than one role, is a `NoPlan` (K-S16).
2. A method's state obligations are those of `obligations` (known, or the frame default, which is interpolated) scoped to the method that name `before` or `after` of the role (`terms.at_events`). The method binds to the operation of the abstraction whose `relation` pairs (K13) equal the state obligations' (applicability, body) pairs as sets, after substituting the method's own parameter names for the operation's and its role name for the placeholder `R`, term equality being `Lit` equality; the frame default `after.R == before.R` is the identity half of a selector's relation, and the other half is the method's result obligation. No operation, or two, is a `NoPlan` naming the method and what did not match. A method with only the frame default and no result obligation is a `NoPlan` ("no premise says what it does").
3. A method's other obligations are not dropped silently. A refusal whose applicability reads `before.R` is a guard written before the operation, each `before.R` read through the representation's `abstraction` (K13); a refusal and a case rule over the inputs alone are K2's rows. A state-reading result obligation that is not the operation's relation is a `NoPlan`. The text is the guards, then `operation_text` with the method's parameter names.
4. `__init__` binds to the constructor operation iff its constructor obligation `after.R == v` has `v` equal to the abstraction's initial value (`{}`, `[]`, `0`, `set()`); any other is a `NoPlan`.
5. The representation is the abstraction's one (K13 rule 2): every slot is `derived`; there is no choice and no label on this path. The scaffold of a class with a second representation, admitted later by K-S9, would offer a choice only where the partition (Phase 2M unit 9: a region per reachable state and arguments) has no `open` or `collision` region at any probe of the class's methods, else `open_outcome`; that is not built here.
6. The state attribute is the role's own name. A role whose name is a method or parameter name of the class, or a Python keyword, is a `NoPlan` (the attribute would shadow it). The role's name appears as `self.<role>` only in the constructor, the operation bodies and the abstraction text (the barrier; a test asserts it).
7. A `NoPlan` makes every slot of the class `no_shape` with its `why`; `derive_class` makes no model call and reads nothing but its arguments.

Tests that must fail before the unit exists (class `Store`, role `values`, `put(key, value)` and `get(key)`; the obligations `C` (`after.values == {}` at the constructor), `P` (`after.values == put(before.values, key, value)`), `G` (`result == getitem(before.values, key)`) and the frame default of `get`; `drop` and `size` rows use K13's † operations):

| Case | Expected |
|---|---|
| `bind` of `C`, `P`, `G` and the default | a `ClassPlan` with abstraction `table`, bindings `put` to `insert`, `get` to `lookup`, representation None |
| `bind` then `derive_class` | `__init__` is `self.values = {}`; `put` is `self.values[key] = value`; `get` is `return self.values.get(key)`; all `derived`; no choice |
| the open region (`get` at an absent key, the contract silent) | the class is still `derived` (the representation is fixed); the open region is the question the partition already asks, not a hole |
| the same, with a refusal `result == raises(KeyError)` under `not_in(key, before.values)` | `get` has the guard `if key not in self.values:` / `raise KeyError` before the lookup (the abstraction text is `self.values`) |
| `Tally`: `after.count == add(before.count, n)` for `add`, `result == before.count` for `value`, `after.count == 0` for the constructor | `derived`; no choice (one representation) |
| a method whose state obligation is `after.values == {}` (a `clear`) | `NoPlan` naming `clear`; every slot `no_shape` |
| a class with two roles | `NoPlan`, the detail names K-S16 |
| a constructor obligation `after.values == {"a": 1}` | `NoPlan` |
| a method with only the frame default | `NoPlan`, "no premise says what it does" |
| the barrier | in every scaffold's source `self.values` occurs only in the constructor, the operation bodies and the abstraction text; no body mentions another abstraction's operation |
| a role named `get` or `key` or `class` | `NoPlan` (shadowing or keyword) |
| the same arguments twice | equal |

#### 2K unit K15: the whole-definition path retired

Purpose. Design items 9 and 11, and the lead's G: "no parallel path". After this unit no request of any move asks for a whole definition. Replaces: `writer.write`, `writer.EXAMPLE`, the def-finding and `Outside` judgement of `writer.py`, `python_compiler.compile_slots` and `Outside`, `render_request._functions`' header branch and `_INSTRUCTIONS`' bare-header texts, `run._slots_allowance`, and every test of them. A function with no caller after K11 to K14 and no test but its own is deleted; the unit lists what it deleted by `grep` in its commit message.

Files. `uroboros/writer.py` (removed; `HoleReply` replaces `WriterReply` in `State.writer_reply`, `next_move`, `run` and the episode encoding), `uroboros/python_compiler.py`, `uroboros/render_request.py`, `uroboros/run.py`, their tests. Depends on. K11, K12 and K14. With Phase 2M a class whose abstract value is stated and whose methods bind is derived (K14); a class with none, or one the family does not cover, hands back, which design item 13 says in advance. Tier Sonnet.

Rules. `scripts/ci_local.sh` passes on the exact tree. The Writer source's rows and the Compiler's are unchanged except their remedies' text, if the lead rules so. `tests/test_scaffold_acceptance.py` check 5 (no request asks for a whole def) is added here as a scan of the module, not only of a run: no function of the package builds a request from a bare header.

Tests that must fail before the unit exists:

| Case | Expected |
|---|---|
| `render_request._INSTRUCTIONS` | has no text that begins "Write the body of each function" |
| `writer.EXAMPLE`; `python_compiler.compile_slots`; `python_compiler.Outside` | absent |
| a scan of the package's string literals for "Functions to write:" | none |
| the suite | passes; the deleted modules' tests are gone, and no test of a retained module is deleted |

#### 2K unit K16: the documents

Purpose. The rows of this phase and the rules that changed, in the documents that state them.

Files. `docs/BUILD_SPEC.md` (the module rows of Phase 2K marked `built`; the code table's six rows (units K5 and K6 added them); the Order and Tiers lines; K0's `written` replaced by the lead's decision), `docs/SEMANTIC_COMPUTER.md` (any sentence that still says a class's scaffold is built from a premise handed to it), `docs/FORM.md`. `docs/rulings.md` and `docs/SESSION_USER_PROMPTS.md` are never touched by a worker. Depends on. K11. Tier Haiku.

Tests. None of its own; `tests/test_codes.py` and the documents' consistency checks pass unchanged.

#### 2K unit K17: the acceptance of the phase

Purpose. Show, deterministically and through `cli.main` as `tests/test_contract_acceptance.py` does, that the scaffold derives, writes only holes, refuses before running, and asks where the contract is open. Prompt 246: "Show that changing the contract changes what it derives, tests, and repairs on an unseen variation."

Files. `tests/test_scaffold_acceptance.py`. Depends on. K11, K14, K16. Tier Sonnet. The readings are supplied as the earlier acceptance tests supply them (after Phase 2L: through a scripted `read_code`); the 4B's clauses and formula proposal, the confirmer and the writer are scripted and fail the test if called when they should not be; everything else is real.

See Acceptance of Phase 2K.

#### Acceptance of Phase 2K

1. **Finite rules build with no writer call.** A brief of the `band` frame with two rules (a branch and its complement, the second a refusal in a variant) is delivered with `write_holes` never called; the record holds `scaffold` entries `derived` and no `request`; the episode validates; the delivered module is the derived text.
2. **A sequence aggregation builds from its conventional interface.** A contract whose defining relation is a quantifier over a sequence role with a body holding an internal operator is built with the body of the quantifier as the one hole: the request shows `return all((HOLE_h1 >= 0 for x in xs))`, one hole of stage `element`, and the fill is the only thing the writer produced.
3. **A class builds from its effect obligations.** Through `cli.main`, a fresh class brief of Phase 2M's kind (a holding sentence, effect and selector sentences, a refusal that reads the state): the abstract value and the effect obligations are read (Phase 2M, the third register), `bind` gives the plan, and the module is derived with no writer call; the state attribute is the role's own name; the representation is the abstraction's one, with no choice; a differential test of the derived class reads the abstraction text against the model after each call; the barrier test holds.
4. **A fill that names an out-of-scope name or has the wrong result kind is refused before running.** The observer is not called for the refused candidate; the refusal's code is the Compiler's `scope` or `result_kind`, its detail names the hole and the name or the kinds; `reconstruct` reopens that hole alone.
5. **No request ever asks for a whole def.** Every request in the record of every check above holds a scaffold with `HOLE_` names and no bare header; after K15 the package has no function that builds one.
6. **A contract that leaves an outcome open yields a question, never a hole.** Two readings that differ at a probe leave it `open`: the move is `ask`; no scaffold with holes is derived; no request is sent; the collision of an unconditional and a conditional rule is the repair question, not a hole.
7. **Changing the contract changes what is derived, tested and repaired.** Two briefs differing in one comparator or one literal: the derived text, the planned tests and the restatement differ in that clause only; a contradicted fill is repaired through the one hole that holds its probe, and the repair request differs between the two.
8. **A derived row contradicted by the observer hands back.** A scripted observation that contradicts derived text ends in `hand_back` with the residual of K9, and no request.
9. **Procedure, not a gate (the lead).** (a) The held-out evaluation of the prompt text (Prompt text). (b) The corpus re-run: the briefs of `experiments/stress-20261205/MANIFEST.json` run as a report: the units derived, holed, `open_outcome`, `uncovered` and `no_shape`, by count, and the number delivered; never a target ("It's not an engineering "build target", it's a sanity check"), and expected, by design item 13, to fall for classes the third register does not read. (c) The shape disjointness and the derivation's determinism are tests, not procedure.
10. **Nothing downstream changes.** `tests/test_acceptance.py`, `tests/test_contract_acceptance.py`, `tests/test_two_sign_acceptance.py` and `tests/test_reader_register_acceptance.py` pass; the tests K11 rewrote are listed in its commit and decided by the lead, and their claims are kept where they still hold, in particular the derivation pairs of Acceptance (2026-12-05) whose "the writer request changed with the clause" now reads "the derived text changed with the clause" (prompt 246, at this layer); the code table's count is 143.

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

L0 → L1 → L2 and L3 → L4 → L5 → L6 → L7 → Phase 2S → Phase 2C → Phase 2R → Phase 2M → Phase 2L → Phase 2K → L8. L5 is construction and observation. L6 is form, after behaviour, and `bank_budget.py` needs the observer. L2 and L3 do not depend on each other. `op_point.py` is in L4 because it needs the planner's grounded histories; the rest of L3 does not.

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
  of the new labels and `trunc`'s rendering (units 7 and 7a), the pinned conjunction rows, the second register's entries and the documents (units 2, 3, 7, 7a, 8, 9 and 10) are Haiku's, and the lead reads the entries (unit 9). The held-out evaluation is the lead's. In Phase 2M: the documents (unit 0), the frame default (6), the state outcome, the model and the state unit (7 to 9), the example check over the model (11), the derived tests and questions (12), the effects family over effect obligations (13), the third register's mechanism (14), the run's wiring (16) and the acceptance (18) are Sonnet's; the abstract value, the state operators, selection and mapping terms, the authority, the effect roles, the region fields, the third register's entries and the documents' rows (1 to 5, 10, 15, 17) are Haiku's, and the lead reads the entries (15). The held-out evaluation is the lead's. In Phase 2K: the documents (K0), the warrant, `scaffold.py`, the move's carrying of scaffolds, the two renderings, the run loop's wiring, the form moves over holes, the class scaffold, the retirement of the whole-definition path and the acceptance (K4, K5, K9 to K12, K14, K15, K17) are Sonnet's; the dictionary, the rows, the stages, the fill check, the assembly, the schema and the one call, the family of data abstractions and the documents' rows (K1 to K3, K6 to K8, K13, K16) are Haiku's, and the lead reads each dictionary entry, whitelist and representation (K1, K13). The held-out evaluation of the prompt text is the lead's. In Phase 2L: the builders by slots (unit 6), the neighborhood (7), survivors as peers (11), the certified nothing (12), the one loop (14), what is retired (15) and the acceptance (17) are Sonnet's; the coordinates, the Closure rows, the closure, the endings, the rulings, the premises, the 4B's proposals, the tellings, the doubts and the documents (1 to 5, 8 to 10, 13, 16) are Haiku's, and the lead reads each row of the rulings' table (5), each shape of the seed table (7) and the list of what is retired (15). The held-out evaluation is the lead's.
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
- **Reading:** (Phase 2L replaces the earlier rule, "re-proposals continue while each confirms more spans".) Closure is a pure function of the premises and has no budget. The 4B is asked at most once per site per source, and once more per doubt (L-S12), so the reading is bounded by the sites and not by a counter; a read move is progress when a site's survivors fall or a site reaches `resolved` (a report, never a counter). The deterministic reader and the closure cost no model call.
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
