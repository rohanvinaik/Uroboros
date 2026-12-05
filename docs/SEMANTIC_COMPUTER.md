# The semantic computer

Uroboros is a semantic computer in the sense of Detective's CLI: a set of sources, each deciding only its own
part, and a controller that composes them (prompt 103, in [rulings.md](rulings.md)). Nothing in it decides
success. This document describes the intended design. What is built is marked in BUILD_SPEC.md's module tables.

Rulings: 2026-11-27 (prompts 103, 132), 2026-12-02 (prompt 284), 2026-12-01 (prompt 270), and the 2026-12-04
entries on where judgement lives, on the reader, on the operator tables and the resolution of rivals, on taste,
on the five gaps (the controller's moves, the ladder of error kinds, what the writer sees, survivors flowing back
into meaning, the writer and run-record rows), on the examples, and on structural learning.

The theory is in [THESIS.md](THESIS.md). The language is in [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md). The
operators are in [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md). Form is in [FORM.md](FORM.md). The build is in
[BUILD_SPEC.md](BUILD_SPEC.md).

## Parts

1. **Intent language.** Built as SICP builds a language: primitives, means of combination, means of abstraction.
   It has typed roles, named relations and scoped obligations. Each obligation carries a sign (required,
   forbidden, permitted or open), a scope, a status, its source span and its authority. See
   [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md).

2. **Reader and checker.** The local model proposes a reading in one of two proposal forms. A checker validates
   the proposal against the intent language and its source span. GSE recovers the structure it can from a span as
   a cross-check, and is the intended final reader. The independent reviewer compares the proposal with the
   original wording.

3. **Operator universe.** A fixed, versioned registry with one operator per semantic degree of freedom, in eight
   families and a backstop. Each operator has a site pattern, an applicability, a transformation and a footprint.
   See [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md).

4. **Solver.** `decide(query, premises, context, domains, ceiling, relations)` returns one of entailed, refuted, undetermined, inconsistent,
   out_of_scope, bounded or unsupported_query, with the minimal premises that decided it and the blockers that
   stopped it. Its bound is an instrument ceiling, not a task budget (see [BUILD_SPEC.md](BUILD_SPEC.md)). It uses the standard library only, in the shape of TrialLedger's `layer2/entail.py`. The solver
   proposes; execution decides.

   `bounded` is kept apart from `undetermined`. TrialLedger reports a reached bound as UNDETERMINED with a
   blocker. Here raising the bound and asking the person are different remedies, so Communicating Determinism §3
   (two states whose remedies differ must not share a signifier) requires two codes. This is a deliberate
   departure from TrialLedger.

5. **Rival state.** Each rival meaning has a typed state: whether it is separable, whether a separating history
   was reached on the candidate, whether it was observed, and which resolver must settle it. This is the alphabet
   of a survivor's state in Knowability II (§5), transposed from mutants to rival meanings. States with different
   remedies get different codes.

6. **Three resolvers, tried in order.** See Rival resolution below.

7. **Form planner, banks and form controller.** The form planner reads the contract and derives the
   decomposition it implies. The taste banks vote on the candidate. The form controller reads their votes by
   interference. See [FORM.md](FORM.md).

8. **Controller.** `next_move(state)` is a pure function that returns one move, from the table in The
   controller's moves. Its inputs are the outputs of every source in the table below: the brief, the reader, the
   checker, GSE, the reviewer, the solver, the operator generator, the rival state, the resolvers, the separator
   planner, the form planner, the authored form, the compiler, the writer, the observer, Detective, the taste
   banks, the form controller, the transition comparator, admission and the run record.

   Compiler enforcement and the writer request are two renderings of that one move: the theorem and the prompt
   (Communicating Determinism, §6). The rule is one derivation, N renderers (Communicating Determinism, §9 item
   8). The enforcement and the request may differ in wording, never in content (prompt 284). §6 also gives the
   rule that the writer is never shown a pass count. The run record is the return path, so an utterance repeated
   with nothing changed is detectable (Communicating Determinism, §5).

9. **Transition comparator.** Compares attempts by obligation identity: gained, preserved, lost, still open. A
   candidate that loses a protected obligation is rejected, whatever its raw count. A protected obligation is one
   the incumbent was observed to pass on the current comparison basis: the same applicable authority, history and
   observer. It also keeps the ladder of error kinds, below.

10. **Report.** Five quantities in place of one delivery rate (Knowability II, Definition 6.3, transposed): H₀,
    the rival meanings in the universe; L, those resolved by structure; L_ind, those the corpus resolver could
    resolve; H*, those still open; and I_ext, the teacher's queue, ordered by κ. Until the corpus resolver
    exists, L_ind is reported `unmeasured`, never 0 (Communicating Determinism §9, items 5 and 7).

11. **Wiring guards.** Detective's `consumption` and `distinction` guards run over Uroboros's decisions.

## The controller's moves

`next_move(state)` returns exactly one of these. Every outcome of every source is wired to one of them.

| Move | Called by | What it does |
|---|---|---|
| `read` | reviewer `dissent`; a checker refusal (`syntax`, `undeclared_call`, `unsupported_form`, `unlifted`, `type_mismatch`); solver `unsupported_query`; spans not yet read (reader `abstained`) | The 4B proposes, or re-proposes, for the affected spans. |
| `ask` | an open-site rival with κ > 0; brief `conflict`; solver `inconsistent`; reviewer `abstained`; any open intent, conflicts included | The highest-κ question goes to the person, in their terms. |
| `construct` | the first request | One slot per procedure from the form plan, with tests from the separators at settled sites. |
| `repair` | a test failed and the observed outcome matches a rival's prediction; a contradiction that matches no structured rival; `same_rung` after a repair; `rung_down`; `lost` without `gained`; `repeated_request` | The request names the semantic step, the operator and the site, and opens only the procedure that owns it. When nothing structured matches, `point_outcome` supplies the rival: every single changed outcome on a grounded history matches some rival, so a repair always names a step. After `same_rung`, `rung_down`, `lost` or `repeated_request`, the previous realization is added to the excluded realizations, and the incumbent is kept. If nothing new can be excluded, the move is `hand_back`. |
| `repair_prerequisite` | observer `prerequisite_failed`, or `unreached` | No behaviour verdict yet. The prerequisite is repaired. |
| `reconstruct` | the compiler refused the reply; writer `reply_incomplete`; no admissible reply | The same slot, with the refusal and the excluded realization shown. After an incomplete reply the slot is narrowed. |
| `isolate` | an edit gained obligations but lost a protected one | A construction experiment on part of the edit, to separate the effects: progress in one place and regress in another (prompt 100). It grafts a subset of the candidate's changed procedure bodies onto the incumbent. It is deterministic, and no writer is called (`graft.py`). |
| `remeasure` | observer `unavailable`; writer `unavailable`; any instrument fault, writer or observer | The instrument is fixed. No behaviour verdict. |
| `form_move` | the form controller is constructive and the move is gated | The move is carried out as a construction experiment ([FORM.md](FORM.md)). |
| `deliver` | a state condition: every enrolled obligation is `passed` on the incumbent, no question with κ > 0 is pending, no constructive form verdict with a gated move is pending, no authored form obligation is unmeasured or exceeded, and admission is `admitted` | Admission of the exact bytes. It carries named residuals, such as an ambiguous taste verdict. |
| `hand_back` | admission `withheld`; `same_rung`, `rung_down`, `lost` or `repeated_request` with nothing new to exclude; the run reaches its boundary | The result is returned with its named residuals, and with the reason when admission was withheld. |

The run reaches its boundary when no move is eligible or a budget is exhausted ([BUILD_SPEC.md](BUILD_SPEC.md)).
The stop rule for `read` is in the Budgets there.

### The move's data shape

A move is one value. Both renderers derive only from its fields.

- **kind:** one of the 11 moves.
- **warrant:** the deciding codes and their sources.
- **step:** the operator, the site and the rival, when the move is a repair.
- **slots opened:** the procedures.
- **tests:** histories with expected outcomes.
- **exclusions:** the excluded realizations.
- **read-only context.**
- **residuals.**

This shape is the lead's.

## The ladder of error kinds

Rohan (prompt 100): "if an error is of the same type after an attempted fix, then that is informative. it tells
you that the fix failed. If the error type *changes* and it changes to a different, or even lesser KIND of error,
then that tells you that you made *progress* and that in *itself* is informative."

The transition comparator keeps the ladder: compiler refusal < prerequisite failure < behavioural contradiction <
pass. An observer `unreached` sits on the prerequisite-failure rung. Rohan (2026-12-04): "Good, correct, the change in kind of error is quite important to include as a measure
of "progeress" for how code is written by Uroboros".

- The comparator reports the step a candidate moved on the ladder, in addition to the change per obligation.
- `next_move` uses it.
- Staying on the same rung after a repair means change approach, not repeat.

The step is reported as one of three codes: `rung_up`, `same_rung` or `rung_down`. These names are the lead's, not
Rohan's.

## What the writer sees

The writer receives one request, a rendering of the one move.

- The open slots, as native Python definitions.
- The read-only context.
- The tests it must pass, as concrete histories.
- On a repair, the one named semantic step. For example: "the remaining lifetime is taken at capture, not
  restore".
- The excluded realizations.
- One instruction. No menu.
- Never a pass count.

## Rival resolution

- A rival at a site the brief settled is refuted by authority. The structure resolver does this, and it is free.
  Its separating history becomes a test the writer must pass. This is mutation testing's pinning: the rival is
  the mutant, the separating history is the killing test.
- A rival at a site the brief left open cannot be refuted by any source. Its separating history becomes a
  question to the person, in their terms: the separating history as concrete public calls, with each reading's predicted outcome, asking which the person wants (the lead's design). Questions are ordered by κ, how many rivals the answer settles, and
  stop at κ → 0.
- A worked example settles only its own history. If the brief gives `get("a") → 1` and nothing more about what
  `get` returns, rivals that are not refuted on that exact history stay open and go to the person. The exception
  is an example whose lifted relation came through lifting cleanly and was confirmed by the independent reviewer
  against the brief. Its refutations count as stated.
- Open design (2026-12-05). Under the split ruling of 2026-12-04, operators on a history act only on what it states, so
  every rival they generate is refuted on the example's own history, and no rival about other inputs (such as what `get`
  returns for a key never put) reaches the person. In this build those meanings are reported as unsupported operators
  (`effect_target`, `return_phase`), with their reasons. Asking the person about them is open design, to be built with those
  operators.

Resolvers, tried in order:

1. **Structure.** Free.
2. **Corpus.** The call-site evidence from other units of the same build (in Knowability II §6, the population of
   call sites, such as a censor "no caller passes a negative amount"). It arrives with the multi-module phase
   (L8 in [BUILD_SPEC.md](BUILD_SPEC.md)). Until then it is unbuilt, and reports `corpus_unmeasured`.
3. **Teacher.** The person, or an operator answering in the person's place. Its queue is ordered by κ and stops when κ reaches
   zero.

Structural learning is not the corpus resolver. It is a classical model trained on Uroboros's solving traces,
and it is outside this build entirely (rulings, 2026-12-04).

The report is H₀, L, L_ind, H* and I_ext.

**An answer is a source like any other.** In practice the person Uroboros asks may be played by an LLM operator.
Rohan (2026-12-04): "Do note that while Uroboros is written as if driven directly by a human operator, the cheap
hack/dirty run I'm using right now is to have an LLM like you actually be the "human" driving it. That shouldn't
actually change anything about Urobros itself". So an answer carries its authority as provenance, in the
obligation's provenance field: the person, or an operator answering in their place. The run record keeps it.

### Survivors flow back into meaning

A mutant that survives Detective's suite and has a witness input becomes a grounded history for `point_outcome`.
It is resolved by the rule above.

- A settled site: a new test.
- An open site: a question to the person. This is the intent residual of Knowability §10.
- Classed equivalent: out. The rival state is `equivalent`, which is distinct from `no_separator`.

Rohan (2026-12-04): "Yes, and these are the sorts of things that are important to get right, why "semantic
computer" isn't just a cute nickname."

## The source table

This is the one place judgement lives. A source is used only for what its second column says.

| Source | Can establish | Cannot establish | Codes |
|---|---|---|---|
| Brief (person) | intent | none | stated, open, conflict |
| Reader (4B proposal) | a proposed reading in a proposal form | anything, until checked and reviewed | proposed, abstained |
| Proposal checker | whether a proposal is admissible in the intent language and lifts | meaning | admitted, syntax, undeclared_call, unsupported_form, unlifted, type_mismatch |
| GSE reader | the structure it recovers from a span (such as a conditional) | sign, until it produces signed obligations | structured, unread, partial |
| Independent reviewer | whether a proposal matches its span | behaviour | confirmed, dissent, abstained |
| Solver | consequences of confirmed premises | intent | entailed, refuted, undetermined, inconsistent, out_of_scope, bounded, unsupported_query |
| Operator generator | rival meanings at a site | which rival is intended | generated, inapplicable, unsupported, bounded |
| Separator planner | histories where target and rival differ, or that they agree everywhere on the declared domain; σ exactly or bounded | which rival is intended | separating, agreeing, no_probe, bounded |
| Rival state | the typed state of each rival: separable, reached, observed, and which resolver settles it | which rival is intended | refuted_by_authority, open_question, observed, unreached, no_separator, equivalent, admissible, out_of_scope, bounded |
| Resolvers | whether a rival is settled, and by which resolver | which rival is intended, beyond what structure or the teacher gave | settled_by_structure, settled_by_teacher, pending_teacher, corpus_unmeasured |
| Form planner (from the contract) | the decomposition the spec implies: procedures, seams where γ = 0, role names | behaviour | independent, entangled, seam, no_structure |
| Writer | a reply text | anything about it | replied, reply_incomplete, unavailable |
| Compiler | whether a writer reply is admissible Python in the issued slot | behaviour | admitted, syntax, scope, declaration, excluded_realization |
| Runtime observer | what this source did on this history | intent, and which rival a contradiction matches | passed, contradicted, unreached, prerequisite_failed, unavailable |
| Budget measurement (an authored performance bound) | a deterministic operation count against the bound | behaviour | within_bound, exceeds_bound, unmeasured |
| Detective/Wesker | mutation standing of the candidate against its tests | whether a distinction matters (the intent residual, Knowability §10 in `/Users/rohanvinaik/tools/Detective/docs/theory/operator_completeness/KNOWABILITY.md`) | Detective's own codes, carried unchanged |
| Each taste bank (complexity, cohesion, overload, interface width, seam, regime, purity, γ-seam, duplication, organization, budget, language/paradigm fit, naming, lint surface) | its own vote on the candidate | anything gating behaviour | +1, 0, −1, unmeasured |
| Form controller | which move family the banks agree on, by interference | whether the move preserves behaviour | constructive, destructive, ambiguous, silent |
| Authored form (the brief states a layout or a performance bound) | a form obligation (gating, not advisory) | none | as for any obligation |
| Transition comparator | change per obligation between attempts, and the step moved on the ladder | cause, without a separating experiment | gained, preserved, lost, still_open, rung_up, same_rung, rung_down |
| Run record | what was issued and what came back, and the authority of each answer | whether the request was right | repeated_request |
| Controller | the one next move | success or failure | read, ask, construct, repair, repair_prerequisite, reconstruct, isolate, remeasure, form_move, deliver, hand_back |
| Admission | delivery of the exact bytes | none | admitted, withheld |

The rival states `equivalent` and `no_separator` differ in remedy. `equivalent`: the rival agrees with the target
everywhere on the declared domain; it is out. `no_separator`: no probe exists; find another probe, or hand back.
The three ladder-step codes (`rung_up`, `same_rung`, `rung_down`) are the lead's names, not Rohan's.

`admissible` (the lead's decision, 2026-12-05): a rival that only narrows the target at a settled site. Every realization of it satisfies the target, so no test can kill it and none is needed; it lies in DOF⁰ (`/Users/rohanvinaik/tools/Detective/docs/theory/NEGATIVE_SPECIFICATION.md` §4). It is reported apart from H*, never folded into L. At an open site the same rival is a question.

`repeated_request` is an identical request with nothing changed. It forces a different move (prompt 235). The
writer's reply allowance is in proportion to the size of the open slots. The remedy for
`reply_incomplete` is narrowing the slot, never unbounded doubling of the allowance (prompt 234).

The code table described in [BUILD_SPEC.md](BUILD_SPEC.md) carries these codes without renaming. A code that is
not in this table stops the unit that needs it, and goes to the lead.

## Communicating Determinism, as reviewer checks

From `/Users/rohanvinaik/tools/Detective/docs/theory/COMMUNICATING_DETERMINISM.md`, §9. A reviewer of any change
checks these.

1. No new bool where two states differ in remedy. A decision returns named codes, exhaustive over its state space.
2. Every declared decision has a production consumer, or a written reason naming what consumes it.
3. Every consumer distinguishes all of a decision's codes, or names the ones it collapses and why.
4. A verb exits 0 only if it names the cause of anything it could not establish.
5. Absence and emptiness never render identically, at any layer, including a document's own status vocabulary.
6. No weighted sum over non-commensurable axes. Fusion is agreement-count over ternary votes.
7. An unmeasured input votes zero, and no default value stands where a renamed field could turn into a silent
   clean verdict.
8. One derivation, N renderers. A second reading of the same facts is drift with a delay fuse.

## One example, no more

The worked example is the document store (prompt 188) in [the README](../README.md), worked through in
[SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md). It shows one operator at one site, a pair of separating
histories, and what changes when one clause of the contract changes. It is not part of the design.
