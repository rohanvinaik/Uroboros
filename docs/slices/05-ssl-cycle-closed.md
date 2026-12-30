# Slice 5 — the SSL cycle closed

Bottom-up, gated, built as **three sub-slices** in dependency order (Rohan, 2026-12-29): **5.1 close the loop** →
**5.2 the audit** → **5.3 κ re-flow**, each complete before the next. This slice builds the mechanism slice 4
deliberately did not: the place where **unknown is legitimately RESOLVED**. It is the conceptual heart of the refactor
— the SSL cycle (freeze → choose an open coordinate → search for a reusable relation → stage the proposal with its
competitors → **audit on withheld cases** → admit + replay; keep the incomplete candidate until audited; κ re-flows).

Grounded 2026-12-29 by the refreshed Serena + aider + Hamilton trace (the three `docs/DATAFLOW.md` and
`docs/dataflow/` models are current at HEAD); file:lines below are HEAD then, confirm before editing.

## Thesis basis — SSL §(the cycle); Significance Weighting §(budgeted access, κ)

- **A committed observation resolves its own uncertainty AND enables further resolutions** (structural amplification):
  a learned rule is a signed, scoped implication with a recorded derivation. The cycle: **freeze** the admissible
  space; **choose** an informative open coordinate; **search** for a reusable relation; **stage** the proposal with
  its competitors; **audit on withheld cases**; **admit + replay**. The incomplete candidate is kept until audited —
  never admitted on a single reading, never discarded unaudited. `unknown` is never zero, and the ONLY thing that
  turns an unknown into a resolved 0-or-fence is the audit.
- **σ(R) and κ.** σ(R) (slice 3) is the certificate cost; κ (budgeted access) is what a learned shortcut makes
  reachable within a budget, and it **re-flows** as rules are learned (the Socratic loop). A static κ computed once is
  the amplification frozen.

## The grounded gap (2026-12-29 trace, file:line)

- **The loop is open.** The contract freezes at authoring (`authoring.py:410` `contract_verdict` + `authoring_gate`;
  the whole contract — premises, intent tests, declarations — is frozen, only the open code cells stay open to the
  writer). The μ⁻ run cannot revise it: `execute_line` passes `revise=None` (`line.py:1857`); a contract-wrong verdict
  becomes `escalate:contract_wrong` (`line.py:1638`), so `run_line`'s revise branch (`line.py:435-436`) never fires;
  `reissue` rewrites only code cells (`line.py:1845-1849`). The only route from the μ⁻ survivors back to the contract
  is manual (the run writes `questions.json`, the person runs `uroboros answer`), and even that **cannot apply a
  fence**: `apply_answers` returns `unanswered:<id>` for every fence (`answer.py:455-456`), `TAKES` has no fence kind.
  **B4 (the apply) is unbuilt** (`docs/BUILD.md`: B3 done `a04aeee7`, B4 pending). `decisions.flag_argv`
  (`decisions.py:1594`) is the orphan waiting to be its consumer — but it builds a no-`--fence` `detective flag`
  (verdict=equivalent) today; it needs a `--fence` form (slice-4 U1 note).
- **The audit-on-withheld-cases is absent end to end.** `grep -rniE "withheld|holdout|hold_out|held_out|heldout"`
  returns nothing in either `uroboros/` or `Detective/`. It is a NEW surface, not a rewiring.
- **Confirmation accepts a single model reading.** `build._confirm` (`build.py:304-340`) makes one bounded local call
  per function → `premises.confirm` (`premises.py:749-770`); `premises.independence` (`premises.py:673-685`) rejects
  only the same model in the same call. No second reading, no majority, no check against withheld cases. (Revising
  this is Rohan's 2026-12-29 decision; see rulings — it supersedes the 2026-11-12 single-reading ruling.)
- **κ is static, σ̂ hard-coded.** `kappa.py`/`promotion_ledger.py`/`censor.py` run κ over a static call graph;
  `corpus_fixpoint(..., sigma_hat_after=1)` (`promotion_ledger.py:220`) is never passed a measured σ̂, so
  `censor_retains_plurality` (`censor.py:61-70`) always passes — the σ̂ gate never gates. The real-σ̂ wiring is
  explicitly "not done" (`promotion_ledger.py:236`).

---

## Sub-slice 5.1 — close the loop

**Goal state.** A positive-authored contract → the μ⁻ run → the triage of its survivors → a **re-confirmed write-back**
of the authored fence(s) into the contract, with the finalize-before-run ordering resolved (the 2026-12-26 ruling:
"the two-sign loop must CLOSE — the write-back path is required, not report-only"). Concretely:

- **B4: apply a PERSON-AUTHORED fence.** `apply_answers` (`answer.py:399-456`) gains a fence-apply path: a `fence`
  answer the PERSON settled (via `uroboros answer`) authors the forbidden-output cover into the contract (via a
  `--fence` form of `flag_argv` / `detective flag --fence`, recording `verdict="fence"` — NOT the no-fence
  `verdict=equivalent` form `flag_argv` builds today). `TAKES` (or its successor) gains the fence kind. The person's
  fence is written back into the contract, not left `unanswered`. A machine-INFERRED fence (no person in the loop) does
  NOT land here — it goes through 5.2's audit-on-withheld-cases.
- **Make the contract revisable by the μ⁻ run.** Resolve the three open points so a μ⁻-surfaced fence revises the
  frozen contract rather than escalating or being dropped: the `revise=None` at `line.py:1857`, the
  revise→`escalate:contract_wrong` mapping at `line.py:1638`, and `reissue`'s code-only rewrite. The design must
  preserve the freeze for everything the person settled (premises, intent) and open ONLY the negative channel the μ⁻
  run measures — the write-back is of an authored/confirmed fence, not a free contract edit.
- **Keep a fenceless contract as an incomplete candidate** (slice-4's moved Task U2). A contract with positive coverage
  and no OUTPUT fence renders and plays as an incomplete CANDIDATE (not refused); its missing fence is an open negative
  obligation the μ⁻ run + triage resolve. **Measured-empty = COMPLETE** (Rohan, 2026-12-29): once the μ⁻ run ran and
  left no surviving fence, the contract is complete (the negative channel is satisfied); a contract whose μ⁻ never ran
  stays `missing_negative`/unknown. This needs a `negative_measured` marker distinguishing "ran, empty" from "never
  ran", and the admission path must carry the incomplete-candidate-vs-fenced-vs-measured-empty distinction (the gap the
  slice-4 U2 worker found: `contract_verdict` "ok" today erases it, and `uroboros-admission admit` bypasses the line's
  routing — both must carry the standing).

**Thesis guard — the authorship line (5.1 FIRM-UP QUESTION for Rohan).** The write-back closes the loop WITHOUT
collapsing unknown by splitting on AUTHORITY. A **person-authored** resolution — the person settles the μ⁻ question via
`uroboros answer`, authoring the fence or judging the survivor equivalent — is an authoritative human fact: it writes
back in 5.1 and needs no audit (the person IS the authority). A **machine-learned** rule — a machine-inferred fence (no
person in the loop), a censor, an equivalence, or a model's premise confirmation — is a generalization: it is NOT
admittable in 5.1 and lands only when audited against withheld cases (5.2). So 5.1 is self-contained (person-settled
write-back closes the loop, no collapse) and CANNOT re-collapse unknown in the 5.1→5.2 window — a machine rule has
nowhere to land until 5.2 exists. An un-triaged μ⁻ survivor stays unknown; a fenceless-but-measured-empty contract is
complete, a fenceless-unmeasured one is unknown. (SETTLED 2026-12-29: Rohan confirmed person = authority,
machine = audited; see `docs/rulings.md` and the note at the end.)

**Tasks (Detective + Uroboros).** To be detailed with confirmed file:lines in a grounding pass before dispatch (read
`run_line`'s revise branch `line.py:435-436`, `apply_answers` `answer.py:399-456`, authoring's finalize
`authoring.py:410-419`, the contract revise path, and Detective's `flag`/`equivalents.py:103-105` fence-record path).
The `--fence` form of the flag command is a Detective task (bottom-up: Detective records the fence, Uroboros applies
it); the write-back and the fenceless-candidate standing are Uroboros tasks.

## Sub-slice 5.2 — the audit (audit-on-withheld-cases)

**Goal state.** Build the audit-on-withheld-cases surface (new — none exists). A **machine-learned** rule — a
machine-inferred fence (no person settled it), a censor/equivalence, or a MODEL's premise confirmation (Rohan,
2026-12-29: premise confirmation goes through the audit, superseding the 2026-11-12 single-reading ruling) — is
**staged**, then **audited against withheld cases** before admission: hold back a portion of the evidence, learn/confirm
on the rest, check the staged rule against the held-back cases; admit only if it holds, else keep the incomplete
candidate. A PERSON-authored resolution is NOT in this set — it is authoritative and handled in 5.1.

**Open THESIS questions for Rohan (brought concretely in the 5.2 sub-spec, not lead-decided):**
- What "withheld cases" are for each kind. For a machine-inferred fence or a censor, held-back μ⁻ perturbations or
  observed cases are a natural evidence set. For a MODEL's **premise confirmation** it is a genuine thesis question,
  not a mechanism detail: a confirmation is a RESTATEMENT of the person's stated intent, not a generalization INDUCED
  from cases, so there may be nothing obvious to withhold — auditing it against withheld cases may not be coherent the
  way auditing a learned generalization is. The 2026-11-12 revision cashes out exactly here, so 5.2 brings Rohan a
  concrete proposal for what the premise-confirmation audit IS before building it.
Detailed when 5.1 lands.

## Sub-slice 5.3 — κ re-flow

**Goal state.** Wire the real σ̂ (Detective's candidate-equivalent count / `minimal_test_count`, slice 3) into
`promotion_ledger` so `censor_retains_plurality` is driven by a measured σ̂, not the hard-coded `sigma_hat_after=1`
(`promotion_ledger.py:220`); and make κ **re-flow** as rules are learned (not a one-time static call graph) — the
Socratic amplification the thesis names. Detailed when 5.2 lands.

## Slice gate (lead)

Each sub-slice is built, gated against its full suite(s), and committed before the next (5.1 → 5.2 → 5.3). The
dependency: 5.2's audit validates what 5.1's loop learns; 5.3's κ re-flows as 5.2's audited rules are admitted. The
slice acceptance is the SSL cycle closed end to end: a positive contract runs the μ⁻, its surviving fence is triaged,
staged, **audited against withheld cases**, and — if it holds — re-confirmed and written back into the contract, which
re-converges; an un-audited rule is never admitted and the incomplete candidate is kept; κ re-flows as rules land. The
pre-existing `test_capture_run` folio-resume failure is excepted. The per-task file:line specs are written (and
Rohan-firmed where a thesis decision remains) at each sub-slice's turn, not all now.

## Firm-up before 5.1 builds — SETTLED (2026-12-29)

- **The authorship line — SETTLED.** Rohan confirmed: a **person-authored** resolution (the person settles the μ⁻
  question via `uroboros answer` — authoring a fence or judging a survivor equivalent) is an authoritative human fact
  that writes back in 5.1 with NO audit; a **machine-learned** rule (a machine-inferred fence, a censor, an
  equivalence, a model's premise confirmation) is admittable only through 5.2's audit, never in 5.1. This keeps 5.1
  self-contained and uncollapsible (the advisor's 2026-12-29 catch). Recorded in `docs/rulings.md`.

5.1's per-task file:line spec is now written in a grounding pass (reading `run_line`'s revise branch, `apply_answers`,
authoring's finalize, the contract revise path, and Detective's fence-record path) and dispatched; no further thesis
firm-up is open for 5.1. (5.2 still has one open thesis question for its own turn: what the premise-confirmation audit
concretely IS — see sub-slice 5.2.)
