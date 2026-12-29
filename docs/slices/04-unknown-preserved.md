# Slice 4 — Unknown preserved end to end: candidate-equivalent is UNPROVEN, never complete

Bottom-up, gated. The thesis's unknown is the **candidate-equivalent survivor** — a mutant no input was found to
distinguish, which an automated search never *proves* equivalent. "Unknown is never zero/complete" (THESIS_REFACTOR
gap 2). This slice stops three places from collapsing that unknown into "done": Detective's completion signals, a
model's `freedom` answer, and Uroboros's refusal of a fenceless contract. It does NOT add the mechanism that
legitimately *resolves* unknown — the audit-on-withheld-cases — which is slice 5 (Rohan, 2026-12-29: point 5 moved to
slice 5). Grounded 2026-12-29 by a read-only trace; file:lines are HEAD then, confirm before editing.

**Re-scope (2026-12-29, after the build).** Slice 4 delivered **Task D** (Detective's three-valued completion,
report-only; Detective `d14b3ef`) with a **calm-banner amendment** (the common-case `unknown` headline reads
residue-first behind a neutral `◦`, not the alarming `? UNKNOWN`; display-only, no logic/gate change), and **Task U1**
(retire the model-`freedom` flag; Uroboros `1c7d9041`). **Task U2 (the fenceless-contract refusal) moved to slice 5**
— it cannot be a report-only demotion and needs the μ⁻ write-back loop plus the measured-empty call Rohan deferred
(see the MOVED note on Task U2 and `docs/rulings.md` 2026-12-29). Gap-2's third Uroboros collapse — "accepts a single
model reading as confirmation" — was never in this spec and is likewise slice 5's confirmation-audit. So slice 4 = the
two unknown-collapses fixable WITHOUT the audit machinery; the two that need the place unknown is legitimately RESOLVED
are slice 5.

## Thesis basis — SSL "unknown is never zero"; Significance Weighting §13

- The admissible space's measure is `σ = log₂(admissible-space size)`; `0` is a *substantive* conclusion
  (orthogonality), and **unknown is never zero**. A candidate-equivalent mutant is the UNRESOLVED residue: no
  distinguishing input found, equivalence unproven. It is not an obligation the suite discharged (nothing killed it)
  and not a proof it is equivalent — it is **unknown**. Treating it as "complete" is the gap-2 collapse.
- **Proven-equivalent** (identical to the original — `MutantVerdict.identical`) is a real proof of 0: legitimately not
  a gap. **Crash-only** is an *observed* difference whose value-semantics are open; it is not "unknown" in the thesis
  sense (it is distinguished, just unpinned on value) and "owes no fix" — this slice leaves its current non-blocking
  treatment unchanged and does not fold it into the unknown.
- Detective's resolution-state classification is "the strongest fit anywhere" (THESIS_REFACTOR line 77) — candidate-
  equivalent already stays "UNPROVEN" in the `decision.state` partition and the CLI text. The collapse is only in the
  booleans derived from it.

## The gap (grounded to file:line)

- **Detective** `converge.py:2953-2959`: `functionally_complete` is True when no killable/unclassified/authored_fence/
  step_budget_divergent remain — **candidate-equivalent is absent from the conjunction**, so a candidate-equivalent-
  only run is "functionally complete". That boolean propagates: `ConvergeResult.complete`/`standing` via
  `certificate_standing` (`converge.py:750-787`) → `standing == "complete"`; and `FunctionBasis.action` via
  `has_open_obligations` (`engine.py:678-694`, which *folds candidate-equivalent into `settled_survivors`*) +
  `basis_action` (`engine.py:658-675`) → `action == "complete"`. The audit sibling `mutant_complete`
  (`audit.py:1170-1175`, settled sum `audit.py:1273`) repeats it. The `decision.state` partition (`cli.py:4973-4999`)
  and the CLI banner (`cli.py:2087-2130`) already distinguish candidate-equivalent — the collapse is the boolean/
  standing/action, not the human text. `decompose` already reads the trial outcome (`decompose.py:216-245`), not
  `functionally_complete`, and needs NO change.
- **Uroboros** the model `freedom` flag: a `freedom` answer (`decisions.py:1160` `FREEDOM_KINDS`; the schema branch at
  `decisions.py:1202-1205,1229-1236`; dispatch to flags `decisions.py:1303-1308`; `flag_argv` `decisions.py:1626-1633`;
  executed in `daemon.py:219-232`) runs `detective flag <id>` with **no `--fence`**, so Detective records
  `verdict="equivalent"` (`equivalents.py:98-108`) — a *manual equivalence on a single model reading, no audit* — and
  `classify_survivors` moves the mutant out of candidate-equivalent into manual_equivalent, out of the open set.
- **Uroboros** the fenceless-contract refusal: `contract.py` `_function_verdict` (`1574+`) returns
  `missing_negative:<qualname>` (`contract.py:1601-1603`) when a function has positive coverage but **no OUTPUT (μ⁻/
  fence) `covers` entry**; `contract_verdict` (`1647-1705`, check at `1694-1696`) propagates a single fenceless
  function to refuse the WHOLE contract, which gates `render_module`/`render_tests` (`2135-2137,2164-2166`),
  `admission.py:401`, and ~12 more non-"ok" sites. (The positive-coverage guard `missing_coverage` at `1599` is a
  separate, legitimate refusal and STAYS.)

## Task D — Detective: completion becomes three-valued

In `/Users/rohanvinaik/tools/Detective`, on `main`. Builds on the cassette contract (slice 2) and the sign (slice 1).
No version bump applies: `completion_state` is a `ConvergeResult` field, and the verdict cache keys on
`ProfilingResult` (Wesker's output), which is unchanged — so the 2026-12-29 cache-invalidation discipline is not
triggered here.

- **D1. The three-valued decision (pure, converge at write time).** Add a pure function in `converge.py` (beside the
  boolean), `completion_state(functionally_complete: bool, candidate_equivalent: bool) -> str` returning a named code:
  - `"incomplete"` — not `functionally_complete`.
  - else `"unknown"` — `candidate_equivalent` survivors remain (the UNPROVEN residue).
  - else `"complete"`.
  It is a small total function over bools returning a named string → **converge it** at write time (one-sign
  `--deadline 120`), before wiring. (Refinement ruled 2026-12-29: it derives from the *already cut-aware*
  `functionally_complete` — which encodes the killable/unclassified/authored_fence/step_budget_divergent conjunction
  AND the budget-cut forcing — rather than re-implementing that conjunction over five raw bools; this makes a cut or
  `survivor_report is None` run read `"incomplete"` with no special case. `history_dependent` is a subset of
  `candidate_equivalent`, so it is counted INSIDE the unknown; `crash_only` is NOT (it is complete-modulo, owes no fix),
  so a run with only crash-only reads `"complete"`.)
- **D2. Carry it, keep the boolean.** Add `completion_state: str = ""` to `ConvergeResult` (declared field, crosses the
  `--json` seam via `asdict`). The governance-count fixture `test_field_consumption_intent.py` **stays 38**, not 38→39:
  unlike `cover_exactness` (reflected-only, read only cross-repo by Uroboros), `completion_state` is read by the banner
  (`cli._completeness_verdict`/`_final_banner_status`), so it is a CONSUMED field, not reflected-only — it does not
  enter the reflected-only count. `functionally_complete` (the boolean) is UNCHANGED and
  stays — its narrow consumers want "every killable killed": `decompose`'s `proof_complete` (blocked-vs-residual),
  `rewrite.py` `receipt_proof_status`. Compute `completion_state` at `converge.py:2953` from the same
  `survivor_report` members plus `candidate_equivalent`.
- **D3. Report-only — standing, action and the gate stay admittable-modulo (the point-5 parallel, settled here not
  deferred to a worker).** Do NOT un-collapse `ConvergeResult.complete`/`certificate_standing` (`converge.py:750-787`)
  or `FunctionBasis.action`/`has_open_obligations`/`basis_action` (`engine.py:658-694`), and do NOT stop folding
  candidate-equivalent into `settled_survivors`. The gate reads the standing: `certify.py:908` (`cert_standing ==
  "complete"`) and Uroboros `admission.py:425` (`cert.get("standing") != "complete"` refuses) both admit on
  `"complete"`, and `result.complete`/`admits_certificate` drive it (`cli.py:2113,2273-2282`). Making a candidate-
  equivalent-only run (the COMMON case — most functions have a mutant the teaching inputs don't distinguish) report a
  non-`"complete"` standing would strand its admission/delivery until slice 5's audit exists — the identical
  flow-blocking shape Rohan moved point 5 to slice 5 to avoid (2026-12-29). So slice 4 PRESERVES and REPORTS the
  unknown (`completion_state` + the banner); slice 5's audit-on-withheld-cases is what makes the unknown
  gate-consequential (audited → `"complete"`; unaudited → blocks). `functionally_complete`, `standing`, `action` keep
  their current "every killable killed, modulo candidate-equivalent" meaning and are DOCUMENTED as such (a comment at
  `converge.py:2953` that the honest three-valued verdict is `completion_state`, whose unknown resolves via slice 5).
- **D4. The banner (the reporting surface).** `cli._completeness_verdict` (`cli.py:2087-2130`) already names candidate-
  equivalents but frames them as a ✓ positive. Reframe a `completion_state == "unknown"` run as an explicit
  **unknown/unproven** headline (not ✓ COMPLETE), reframed calmly (amended 2026-12-29): residue-first behind a
  neutral `◦`, e.g. verdict `"◦ N candidate-equivalent survivor(s) unproven (no distinguishing input found); every
  killable mutant killed and line-complete — [residual clauses]"` and FINAL line `"◦ N candidate-equivalent unproven
  (operator universe · every killable killed) · …"`. `"complete"` keeps ✓;
  `"incomplete"` keeps its gap text. This is reporting only — it does not change `result.complete` or the gate.
- **D5. Tests.** The pin: `completion_state` (the converged decision) returns `"unknown"` for a candidate-equivalent-
  only survivor set, `"incomplete"` when a killable/unclassified/fence/divergent survivor remains, `"complete"`
  otherwise; the banner prints the unknown headline for an `"unknown"` run. EXPLICITLY pin that `result.complete`,
  `standing`, `functionally_complete` and `action` are UNCHANGED for a candidate-equivalent-only run (still
  admittable-modulo) — the report-only guarantee, so a later reader cannot mistake this slice for the gate change.
  Full Detective suite is the lead gate.

STOP AND REPORT if `completion_state` cannot be computed from the `survivor_report` members the trace named (killable,
unclassified, authored_fence, step_budget_divergent, candidate_equivalent) — i.e. the partition is not available at
the `converge.py:2953` site.

## Task U1 — Uroboros: retire the model `freedom` flag; consume the three-valued completion

In `/Users/rohanvinaik/tools/Uroboros`, on `main`. Builds on Task D.

- **U1a. Retire `freedom`.** Remove the FREEDOM path so a model can no longer declare a mutant equivalent on a single
  reading: delete `FREEDOM_KINDS` and the freedom schema branch (`decisions.py:1160,1202-1205,1229-1236`), the
  freedom→flags dispatch (`decisions.py:1303-1308`) and its validation codes (`invalid:freedom_*`), and the flag
  execution in `daemon.py:161-235` (the `judged` flag loop `219-232` and the docstring claim at `164-170`). A model's
  answers become `supply` (inputs = kill attempts) and `cannot_tell` (abstain) only. A mutant no input distinguishes
  then STAYS candidate-equivalent = unknown — do NOT add a replacement resolver (the audited resolution is slice 5).
  **Preserve the authored-fence path.** `detective flag` also records `verdict="fence"` (an authored μ⁻ must-not,
  `equivalents.py:103-105`); the freedom path is only its `verdict="equivalent"` (no-audit equivalence) use. Retire
  ONLY the freedom→`verdict=equivalent` path; the fence-authoring caller of `flag_argv` (`decisions.py:1626-1633`)
  stays. Retire `flag_argv` itself only if Serena confirms the freedom path was its SOLE caller — STOP AND REPORT if
  it also serves fence-authoring or anything else (then it stays).
- **U1b. Consume `completion_state`.** `line.py` `completeness()` (`1096-1123`) already reads `decision.state` into a
  per-class residual map (it preserves candidate-equivalent). Surface Task D's three-valued verdict: read
  `completion_state` from the payload and carry it on the per-function completeness so the line distinguishes
  complete / unknown / incomplete (rather than only the residual counts). `residual.py` already preserves the
  partition; add only the `completion_state` read if the line needs the single verdict. Do NOT touch `cycle.py`
  (`cycle.py:197` collapses candidate-equivalent to `"pinned"`, but it is the LEGACY crawler, off the live path — its
  retirement is slice 6).
- **U1c. Tests.** A payload with a candidate-equivalent-only converge gives the line an `"unknown"` completeness, not
  "done"; a retired-freedom ask offers only `supply`/`cannot_tell` (no freedom branch in the schema), and a mutant no
  input distinguishes stays candidate-equivalent. Stale: any test asserting a `freedom` answer flags a mutant
  equivalent dies. Full Uroboros suite is the lead gate.

STOP AND REPORT if `completion_state` is absent from the payload Task D emits (a Task-D gap), or if retiring `freedom`
leaves the daemon unable to make progress on a converge it previously resolved by flagging (then the unknown is
simply carried forward — confirm that is the intended behavior, it is).

## Task U2 — MOVED TO SLICE 5 (Rohan, 2026-12-29)

> **This task moved out of slice 4.** Keeping a fenceless contract as an incomplete candidate cannot be a report-only
> demotion: admission has no field to distinguish incomplete-candidate from fenced (the only route to "renders and
> plays" is `contract_verdict` returning `"ok"`, which erases the sole `missing_negative` signal, and
> `uroboros-admission admit` bypasses the line's routing), applying a fence is unbuilt B4, and it conflicts with the
> 2026-12-26 rulings scoping the fenceless/negative-channel resolution to the μ⁻ run + the write-back loop (with the
> measured-empty-complete question deferred to Rohan). It lands in slice 5 with the loop-close and the audit. The U2
> worker's stop-report surfaced the conflict; `docs/rulings.md` (2026-12-29) records the decision. The grounded gap
> below is retained verbatim as slice 5's starting point.

### (deferred to slice 5) the grounded gap — keep a fenceless contract as an incomplete candidate

In `/Users/rohanvinaik/tools/Uroboros`, on `main`. Builds AFTER U1 — U2b touches `line.py` (the negative-survivor
path) and so does U1b (`completeness()`), so they are NOT disjoint: sequence U1 → U2 (one writer per tree), or give
each its own worktree. U2a (`contract.py`) is disjoint from U1.

- **U2a.** At `contract.py:1601-1603`, a `missing_negative:<qualname>` (positive coverage present, no OUTPUT/μ⁻ fence
  `covers` entry) must stop being a hard `contract_verdict` defect that refuses the whole contract. Demote it to a
  non-blocking **incomplete-candidate** standing: the contract still renders and plays, and the missing fence is
  recorded as an OPEN negative obligation, not a refusal. Keep the positive-coverage guard `missing_coverage`
  (`contract.py:1599`) as the hard defect it is.
- **U2b.** Surface the missing fence through the existing negative-survivor / open-question path rather than refusing:
  `line.py:1166-1218` (`_negative_survivor_entry`/`negative_survivors_map`) and the route to `answer.questions` when
  fenced/open (`line.py:1895-1897`), and/or hold it with the `repair_memory` / `representation_incomplete` candidate
  machinery (`repair.py`; `line.py:1276-1281`). The contract is kept as an incomplete candidate (unknown: it has no
  declared must-not yet), never silently complete and never refused.
- **U2c. Tests.** A contract with positive coverage and no OUTPUT fence renders and plays (not refused), and its
  missing fence appears as an open negative obligation / question; a contract missing POSITIVE coverage still refuses
  (`missing_coverage` unchanged). Stale: any test asserting a fenceless contract yields `missing_negative` as a
  whole-contract refusal dies. Full Uroboros suite is the lead gate.

STOP AND REPORT if demoting `missing_negative` lets a genuinely under-specified contract reach admission as if
complete (it must reach admission as an incomplete CANDIDATE, distinguishable from a fenced one — if the admission
path cannot carry that distinction, that is a gap to report, not to paper over).

## Slice gate (lead)

Each task's full suite is the gate; the `test_capture_run` folio-resume pre-existing failure is excepted. Sequence:
**Task D** → **Task U1**. (Task U2 moved to slice 5 — see the re-scope note above.) **Task D**: full Detective suite
green; the three-valued `completion_state` converged and pinned (candidate-equivalent-only → `"unknown"`); the banner
prints the **calm** unknown headline (residue-first behind a neutral `◦`, amended 2026-12-29 — display-only, no gate
change); the report-only guarantee pinned — `result.complete`/`standing`/`functionally_complete`/`action` are
UNCHANGED for a candidate-equivalent-only run (`basis_action`/`has_open_obligations` NOT touched); governance count
stays **38** (the banner CONSUMES `completion_state`, so it is not reflected-only); commit, push. **Task U1**: full
Uroboros suite; the freedom (`verdict=equivalent`) path gone (schema offers no freedom branch) while the authored-fence
path stays; the line surfaces `"unknown"` completeness report-only; commit, push. The lead verifies the live path: a
real converge whose only survivors are candidate-equivalent is REPORTED `"unknown"` at the banner and reaches
Uroboros's line as `"unknown"` completeness — while still admitting (admittable-modulo), since the gate is untouched
this slice. The slice acceptance is the two unknown-collapses fixable WITHOUT the audit machinery: a
candidate-equivalent survivor is now VISIBLE as unknown everywhere it is reported (Detective's `completion_state`/
banner, Uroboros's line), and no model `freedom` answer collapses it to equivalent. What this slice deliberately does
NOT do: keep a fenceless contract as an incomplete candidate (Task U2), require an audit rather than a single model
reading, or make the unknown gate-consequential — all three need the place unknown is legitimately RESOLVED (the
audit-on-withheld-cases + the write-back loop), which is slice 5.
