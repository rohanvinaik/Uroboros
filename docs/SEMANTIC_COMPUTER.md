# The semantic computer

Uroboros is a semantic computer in the sense of Detective's CLI: a set of sources, each deciding only its own
part, and a controller that composes them (prompt 103, in [rulings.md](rulings.md)). Nothing in it decides
success. This document describes the intended design. Nothing here is marked as implemented.

Rulings: 2026-11-27 (prompts 103, 132), 2026-12-02 (prompt 284), 2026-12-01 (prompt 270), and the 2026-12-04
entries on where judgement lives, on the reader, on the operator tables and the resolution of rivals, on taste,
and on structural learning.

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

4. **Solver.** `decide(query, premises, bound)` returns one of entailed, refuted, undetermined, inconsistent,
   out_of_scope or bounded, with the minimal premises that decided it and the blockers that stopped it. It uses
   the standard library only, in the shape of TrialLedger's `layer2/entail.py`. The solver proposes; execution
   decides.

5. **Rival state.** Each rival meaning has a typed state: whether it is separable, whether a separating history
   was reached on the candidate, whether it was observed, and which resolver must settle it. This is the survivor
   grid of Knowability II (§5) transposed from mutants to rival meanings. States with different remedies get
   different codes.

6. **Three resolvers, tried in order.** See Rival resolution below.

7. **Form planner, banks and form controller.** The form planner reads the contract and derives the
   decomposition it implies. The taste banks vote on the candidate. The form controller reads their votes by
   interference. See [FORM.md](FORM.md).

8. **Controller.** `next_move(state)` is a pure function that returns one move. Its inputs are the outputs of
   every source in the table below: the brief, the reader, the checker, GSE, the reviewer, the solver, the
   operator generator, the separator planner, the form planner, the compiler, the observer, Detective, the taste
   banks, the form controller and the transition comparator. Compiler enforcement and the writer request are two
   renderings of that one move: the theorem and the prompt (Communicating Determinism, §6). The writer is never
   shown a pass count. The run record is the return path, so an utterance repeated with nothing changed is
   detectable (Communicating Determinism, §5).

9. **Transition comparator.** Compares attempts by obligation identity: gained, preserved, lost, still open. A
   candidate that loses a protected obligation is rejected, whatever its raw count. A protected obligation is one
   the incumbent was observed to pass on the current comparison basis: the same applicable authority, history and
   observer.

10. **Report.** Five quantities in place of one delivery rate (Knowability II, Definition 6.3, transposed): H₀,
    the rival meanings in the universe; L, those resolved by structure; L_ind, those the corpus resolver could
    resolve (a named, unbuilt slot, since structural learning is later); H*, those still open; and I_ext, the
    teacher's queue, ordered by κ.

11. **Wiring guards.** Detective's `consumption` and `distinction` guards run over Uroboros's decisions.

## Rival resolution

- A rival at a site the brief settled is refuted by authority. The structure resolver does this, and it is free.
  Its separating history becomes a test the writer must pass. This is mutation testing's pinning: the rival is
  the mutant, the separating history is the killing test.
- A rival at a site the brief left open cannot be refuted by any source. Its separating history becomes a
  question to the person, in their terms. Questions are ordered by κ, how many rivals the answer settles, and
  stop at κ → 0.
- A worked example settles only its own history. If the brief gives `get("a") → 1` and nothing more about what
  `get` returns, rivals that are not refuted on that exact history stay open and go to the person. The exception
  is an example whose lifted relation came through lifting cleanly and was confirmed by the independent reviewer
  against the brief. Its refutations count as stated.

Resolvers, tried in order:

1. **Structure.** Free.
2. **Corpus.** A named slot, unbuilt. Structural learning is later.
3. **Teacher.** The person, or a reviewer holding his words. Its queue is ordered by κ and stops when κ reaches
   zero.

The report is H₀, L, L_ind, H* and I_ext.

## The source table

This is the one place judgement lives. A source is used only for what its second column says.

| Source | Can establish | Cannot establish | Codes |
|---|---|---|---|
| Brief (person) | intent | none | stated, open, conflict |
| Reader (4B proposal) | a proposed reading in a proposal form | anything, until checked and reviewed | proposed, abstained |
| Proposal checker | whether a proposal is admissible in the intent language and lifts | meaning | admitted, syntax, undeclared_call, unsupported_form, unlifted, type_mismatch |
| GSE reader | the structure it recovers from a span (such as a conditional) | sign, until it produces signed obligations | structured, unread, partial |
| Independent reviewer | whether a proposal matches its span | behaviour | confirmed, dissent, abstained |
| Solver | consequences of confirmed premises | intent | entailed, refuted, undetermined, inconsistent, out_of_scope, bounded |
| Operator generator | rival meanings at a site | which rival is intended | generated, inapplicable, unsupported, bounded, agreeing |
| Separator planner | histories where target and rival differ; σ exactly or bounded | which rival is intended | separating, agreeing, no_probe, bounded |
| Form planner (from the contract) | the decomposition the spec implies: procedures, seams where γ = 0, role names | behaviour | independent, entangled, seam, no_structure |
| Compiler | whether a writer reply is admissible Python in the issued slot | behaviour | admitted, syntax, scope, declaration, excluded_realization |
| Runtime observer | what this source did on this history | intent | passed, contradicted, unreached, prerequisite_failed, unavailable |
| Detective/Wesker | mutation standing of the candidate against its tests | whether a distinction matters (the intent residual, Knowability §10 in `/Users/rohanvinaik/tools/Detective/docs/theory/operator_completeness/KNOWABILITY.md`) | Detective's own codes, carried unchanged |
| Each taste bank (complexity, cohesion, overload, interface width, seam, regime, purity, γ-seam, duplication, organization, budget, naming, lint surface) | its own vote on the candidate | anything gating behaviour | +1, 0, −1, unmeasured |
| Form controller | which move family the banks agree on, by interference | whether the move preserves behaviour | constructive, destructive, ambiguous, silent |
| Authored form (the brief states a layout or a performance bound) | a form obligation (gating, not advisory) | none | as for any obligation |
| Transition comparator | change per obligation between attempts | cause, without a separating experiment | gained, preserved, lost, still_open |
| Admission | delivery of the exact bytes | none | admitted, withheld |

The code table described in [BUILD_SPEC.md](BUILD_SPEC.md) carries these codes without renaming. A code
that is not in this table stops the unit that needs it, and goes to the lead. The operator tables are in [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md).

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
