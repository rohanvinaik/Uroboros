# The semantic computer

Uroboros is a semantic computer in the sense of Detective's CLI: a set of sources, each deciding only its own
part, and a controller that composes them (prompt 103, in [rulings.md](rulings.md)). Nothing in it decides
success. This document describes the intended design. Nothing here is marked as implemented.

The theory is in [THESIS.md](THESIS.md). The operators are in [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md).

## Parts

1. **Intent language.** Built as SICP builds a language: primitives, means of combination, means of abstraction.
   It has typed roles, named relations and obligations. Each obligation carries a sign (required, forbidden,
   permitted or open), its source span, and its authority.

2. **Operator universe.** A fixed, versioned registry with one operator per semantic degree of freedom, in seven
   families. Each operator has a pattern, an applicability check, a transformation and a footprint. See
   [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md).

3. **Solver.** `decide(query, premises, bound)` returns one of entailed, refuted, undetermined or inconsistent,
   with the minimal premises that decided it and the blockers that stopped it. It uses the standard library only,
   in the shape of TrialLedger's `layer2/entail.py`. The solver proposes; execution decides.

4. **Rival state.** Each rival meaning has a typed state: whether it is separable, whether a separating history
   was reached on the candidate, whether it was observed, and which resolver must settle it. This is the survivor
   grid of Knowability II (§5) transposed from mutants to rival meanings. States with different remedies get
   different codes.

5. **Three resolvers, tried in order.**
   - Structure: free.
   - Corpus: a named slot, unbuilt. Structural learning is later.
   - Teacher: the person, or a reviewer holding his words. Its queue is ordered by κ, how much an answer
     collapses, and stops when κ reaches zero.

6. **Controller.** `next_move(state)` is a pure function that returns one move. Compiler enforcement and the
   writer request are two renderings of that one move: the theorem and the prompt (Communicating Determinism, §6).
   The writer is never shown a pass count. The run record is the return path, so an utterance repeated with
   nothing changed is detectable (Communicating Determinism, §5).

7. **Transition comparator.** Compares attempts by obligation identity: gained, preserved, lost, still open. A
   candidate that loses a protected obligation is rejected, whatever its raw count. A protected obligation is one
   the incumbent was observed to pass on the current comparison basis: the same applicable authority, history and
   observer.

8. **Report.** Five quantities in place of one delivery rate (Knowability II, Definition 6.3, transposed): H₀, the
   rival meanings in the universe; L, those resolved by structure; L_ind, those the corpus resolver could resolve
   (a named, unbuilt slot, since structural learning is later); H*, those still open; and I_ext, the teacher's
   queue, ordered by κ.

9. **Wiring guards.** Detective's `consumption` and `distinction` guards run over Uroboros's decisions.

## The source table

This is the one place judgement lives. A source is used only for what its second column says.

| Source | Can establish | Cannot establish | Codes |
|---|---|---|---|
| Brief (person) | intent | none | stated, open, conflict |
| Reader (local model) | a proposed typed reading of a span | anything, until reviewed | proposed, abstained, unsupported_span |
| Independent reviewer | whether a proposal matches its span | behaviour | confirmed, dissent, abstained |
| Solver | consequences of confirmed premises | intent | entailed, refuted, undetermined, inconsistent, bounded |
| Operator generator | rival meanings at a site | which rival is intended | generated, inapplicable, unsupported, bounded |
| Separator planner | histories where target and rival differ; σ exactly or bounded | which rival is intended | separating, agreeing, no_probe, bounded |
| Compiler | whether a reply is admissible Python in the issued slot | behaviour | admitted, syntax, scope, declaration, excluded_realization |
| Runtime observer | what this source did on this history | intent | passed, contradicted, unreached, prerequisite_failed, unavailable |
| Detective/Wesker | mutation standing of the candidate against its tests | whether a distinction matters (the intent residual, Knowability §10 in `/Users/rohanvinaik/tools/Detective/docs/theory/operator_completeness/KNOWABILITY.md`) | Detective's own codes, carried unchanged |
| Taste lenses | advice only | anything gating | constructive, ambiguous, silent |
| Transition comparator | change per obligation between attempts | cause, without a separating experiment | gained, preserved, lost, still_open |
| Admission | delivery of the exact bytes | none | admitted, withheld |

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

The worked example is the document store in [the README](../README.md). It shows one operator at one site, a
pair of separating histories, and what changes when one clause of the contract changes. It is not part of the
design.
