# Rebuilding the stack to the formal thesis

Wesker ▸ Detective ▸ Uroboros were built natural-philosophy style — build the thing to learn how it
works. The formal theory is now written, so there is a better way, and rebuilding them to it is the point
of the work. This document is the refactor's spec-basis: the thesis, what each project is against it, and
the bottom-up conceptual slices that make the whole conform. Per-module verdicts live in each project's
`docs/CODE_MAP.md`.

## The thesis (the measure)

Two papers, one idea:

- **Semantic Specification Learning** — `papers/Core Documents/Semantic_Specification_Learning/07_GSE_LEXICON_NSM_WORKING_DRAFT.md`
- **Significance Weighting** — `papers/Core Documents/SIGNIFICANCE_WEIGHTING.md`

There is a **finite space of admissible readings** — the configurations consistent with the evidence and
rules so far. Teaching/observation **resolves** it; the measure of what's left is **σ = log₂ of the
admissible-space size**. `0` is a substantive conclusion (orthogonality); **unknown is never zero**. *SSL*
is the learning: a committed observation resolves its own uncertainty *and* a learned rule — a signed,
scoped implication with a recorded derivation — enables *further* resolutions (structural amplification);
the cycle is freeze → choose an informative open coordinate → search for a reusable relation → stage the
proposal with its competitors → **audit on withheld cases** → admit + replay; keep the incomplete candidate
until audited. *Significance weighting* is which question to ask next, by three non-collapsible quantities:
what must be distinguished; **certificate cost σ(R)** (the least work to establish it — the query that drops
the minimum residual cost, not the one with the most immediate coverage); and **budgeted access** (what a
learned shortcut makes reachable within a budget). κ re-flows as rules are learned (the Socratic loop).

**The program-specification instantiation.** SSL §(joint-space phase) states σ_GSE is "distinct from the
minimum distinguishing-test quantity σ(P, μ) in the program-specification papers." That line is the bridge:
the three projects are that program-domain instantiation. The admissible space is the program behaviours the
tests/spec leave open; σ(P, μ±) is the program analog of σ_GSE and *is* Significance Weighting's certificate
cost σ(R).

- **Wesker** — generates the perturbations μ± (the candidate distinctions: μ⁻ forbidden-output, μ⁺ computation).
- **Detective** — measures the space: a surviving mutant is an unresolved obligation, the suite is the
  certificate, σ(P, μ) is the minimum distinguishing-test cost.
- **Uroboros** — the SSL learning conversation: intent/premises teach; derived premises are structural
  amplification; inquiry is significance-weighted selection; converge→surface→ask→re-confirm→re-converge is
  the Socratic loop.

## Scorecard (thesis-aligned reading judgments, to confirm)

| Project | Role | KEEP | RE-DO | RETIRE | Other |
|---|---|---:|---:|---:|---|
| Wesker | μ± generation | 15 | 7 | 3 | 1 undecided |
| Detective | σ(P, μ) measurement | 38 | 9 | 17 | — |
| Uroboros | SSL conversation | 86 | 16 | 20 | — |

The 71 formerly-"unknown" Uroboros modules resolve to 47 KEEP (the learning layer, candidate staging, repair
memory, the receiver's σ obligations — the SSL machinery, built correctly), 11 RE-DO, 13 RETIRE. The re-aimed
Uroboros *is* the learning conversation; that half of the codebase belongs.

## The five systemic gaps (each found independently on more than one layer)

1. **σ(R), the certificate cost, is computed nowhere; a proxy wears its name.** `spec_pct`/`dof_pct`
   (Wesker), `sigma_proxy_teaching_set = len(load_bearing_tests)` (Detective), and Uroboros's line all select
   by greatest immediate coverage — the rule SW §5 proves picks a test the minimum certificate omits. The
   correct selection already exists in Uroboros `learning_questions` (minimum covering set) and is ignored by
   the line.
2. **Unknown collapses into zero/complete.** Detective's `functionally_complete` ignores candidate-equivalents
   (and `decompose` consumes that as proof); Uroboros's `daemon` lets a model's "freedom" answer flag mutants
   equivalent with no audit, refuses a fenceless contract instead of keeping it as an incomplete candidate,
   and accepts a single model reading as confirmation. Wesker's "unknown never zero" is its *strongest*
   practice and the re-do must preserve it.
3. **The SSL cycle is incomplete.** The audit-on-withheld-cases step is **absent end to end** (no
   `withheld`/`holdout` anywhere). The loop doesn't close (the contract freezes before converge). The Socratic
   κ-reflow is dormant (Detective `kappa.py` is a static-graph copy, promotion deferred; Uroboros batch-applies).
4. **The sign isn't minted at its origin.** A sign is polarity + operator + scope; Wesker mints none as a
   field, so every layer re-derives them.
5. **"One cycle, varying space" is four cycles** (Uroboros `line`/`interface_build`/`project`/`module_project`),
   and Detective carries 17 style/refactor files that consume the measurement without being it.

## What is already right (the refactor conforms the whole; it is not a rewrite)

- `semantics/basis.py` **is** the SSL sign domain in code: a subset of {−1, 0, +1}, `{0}` = asserted
  orthogonality, the full set = unknown, empty = conflict (never a value).
- Detective's resolution-state classification is the strongest fit anywhere — candidate-equivalent stays
  "UNPROVEN"; `flag` records a signed, scoped judgment (`equivalent` = proven 0, `fence` = recorded must-not).
- `learning`/`learning_questions` already do certificate-cost selection and cross-unit rule propagation;
  `repair` already keeps the rejected candidate by identity.

## The build: bottom-up conceptual slices, each complete before the next

Each slice is one thesis concept, built clean and complete across the layers it touches, bottom-up within it;
gated against the thesis; then the next. A slice's RETIREs and stale-test deletions happen inside it.

Re-ordering note (2026-12-28): slice 2 below, **the cassette contract**, was inserted after the sign (surfaced by
the witness fix), which pushed the original σ(R)/unknown/SSL/one-loop slices down by one (they were 2–5, now 3–6).
Slice 2 lands only its foundational core; its exhaustive part is deferred into slice 6. Both facts are recorded here
and in `docs/slices/02-cassette-contract.md` and `docs/rulings.md` (2026-12-28), so the reorder does not hide drift.

1. **The sign** — polarity + operator + scope. Wesker mints it on the mutant/record at origin → Detective
   carries it on `MutantVerdict`, drops its `dimension` decode → Uroboros consumes the sign (`residual`/`dof`
   read the sign, not an `OUTPUT_` prefix; `meaning` = `OUTPUT_OPERATORS[operator]`; the triage/B4 author from
   the sign). Finishes the operator seam correctly. **(done — pushed across all three.)**
2. **The cassette contract** (inserted 2026-12-28) — the seam carries DECLARED shared-language values, not
   `asdict`-reflection (COMMUNICATING_DETERMINISM §11). Foundational core *(done — Detective `8e2518c`, Uroboros
   `8a04f5cf`)*: the witness crosses as the
   distinguishing fact (not key-names), and the `survivor_report` the measure crosses is a declared contract (emitted
   via an `asdict`-override), with the governance sweep's inability to verify that override recorded as a dated
   caveat. **Deferred to slice 6:** declaring every converge field (retiring `asdict(ConvergeResult)`) and re-rooting
   the governance sweep to verify it, plus the unread-field disposition that follows.
3. **σ(R): the exact certificate cost** *(done — Wesker `be9171f`, Detective `fba502a`, Uroboros `b0344f3e`; + a
   2026-12-29 redundant-universe completion)* — Detective computes the exact minimum two-axis certificate cost (kills
   + lines) over the honest universe (Wesker's static subsumption excludes dead obligations), replacing the greedy
   count it crossed as `minimal_test_count`; Uroboros's live σ consumes it and its exactness standing. The Δσ
   **selection** (ordering the *teacher* questions by residual-cost drop) is **binding (b)**, deferred to a later
   slice — it needs a survivor→answer detection relation that does not exist yet; the selection is already realized on
   the candidate-reply side (`learning_questions`). (Re-spec 2026-12-29, `docs/slices/03-sigma-and-selection.md`.)
4. **Unknown preserved end to end** *(substantively done — Detective `d14b3ef`, Uroboros `1c7d9041`; calm-banner
   amendment + a slice-3 redundant-universe completion landing in the closeout)* — Detective's completion becomes
   three-valued (unknown ≠ complete), reported calmly in the banner (residue-first, display-only); Uroboros retires
   the model-`freedom` flag, so a single model reading no longer flags a mutant equivalent with no audit. The other
   two gap-2 collapses — keep a fenceless contract as an incomplete candidate, and require an audit rather than a
   single model reading as confirmation — **moved to slice 5** (2026-12-29): both need the place unknown is RESOLVED
   (the write-back loop + the audit), which slice 4 deliberately does not build.
5. **The SSL cycle closed** — add the audit-on-withheld-cases step; close the loop (the contract is not frozen
   before converge; the re-confirmed write-back lands); make κ re-flow as rules are learned. **Absorbs from slice 4**
   (2026-12-29): keep a fenceless contract as an incomplete candidate (needs the μ⁻ write-back + the measured-empty
   call deferred to "B2"), and require an audit rather than a single model reading as confirmation.
6. **One loop + σ-core cleanup** — collapse the four Uroboros cycles to one whose admissible space varies; move
   Detective's style/refactor layers out of the σ core; retire the dead and scaffolding code; and complete the
   deferred cassette contract from slice 2 (declare the whole converge payload, re-root the governance sweep, dispose
   the unread fields). Also (deferred here by the 2026-12-29 trace): make the certificate covers **exact** everywhere
   — audit's greedy `minimal` (`audit.py:1274`) → the exact cover, and converge's `redundant_tests` → the complement
   of the exact certificate, closing the greedy-vs-exact minimal/redundant overlap (a test landing in both the exact
   minimal and the greedy-complement redundant); and consolidate the honest-universe filter, now inline in four
   `minimize`/`audit` sites, into one helper. (The honest *universe* itself was threaded everywhere in the slice-3
   completion; only the greedy→exact *cover* axis remains.)

## Open rulings (surfaced by the maps)

- Wesker `run_function_converged` vs Detective's `converge` — duplicate, or distinct? (Wesker's 1 undecided.)
- Whether the DATAFLOW family's "tripling the universe" is distinctions the spec legitimately leaves open.
- Detective's 5 RETIRE files that Uroboros calls (`decompose`, `plan`, `survey`, `parsimony`, `extract`) —
  RETIRE there means "move out of the σ core."

## Process

Governed by the SquishOS spec-and-subagent workflow and the rulings in `docs/rulings.md` (2026-12-27): a clean
spec per slice that points to exactly what the thesis needs done, sub-agents build it clean, the lead gates
against the thesis, then the next slice. Stale tests — those pinning the understanding-phase build — are
deleted in all three projects, not kept. The refined formal thesis, never the existing tests, is the measure.
