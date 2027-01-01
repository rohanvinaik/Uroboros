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

**Goal state.** The loop closes: a positive-authored contract → the μ⁻ run surfaces its survivors → the person triages
each via `uroboros answer` → a **re-confirmed write-back** into the contract → the person re-runs `line` → re-converge.
The finalize-before-run ordering is resolved by the EXISTING revision mechanism (`apply_answers` deep-copies the
contract, edits it, sets `revises=digest`; `admission.py:170-182` treats the admission as a replacement) — each run
re-finalizes the revised contract, so the freeze is correct and the loop closes across the ask→answer→re-run flow (the
intended two-command SSL conversation, AGENTS.md; an in-process single-command loop is NOT required here and is left to
slice 6's "one loop"). The only gap is that `apply_answers` cannot APPLY a triage answer today — it returns
`unanswered:<id>` (`answer.py:455-456`).

**Grounded mechanism (2026-12-29 trace).** An `OUTPUT` cover is declaration-only (`render_tests` emits
`intent_test.source` + `_derived_tests`, never `covers`); `detective flag --fence` files an unenforced `authored_fence`
gap (incomplete); ONLY a killing test in `intent_test.source` closes the loop. The `--fence` and `--two-sign` forms of
`detective flag` already exist (`cli.py:9353`, `:12916`) and a recorded flag is read back by every re-converge
(`classify_survivors` → `load_flags`, `engine.py:3645`), so the **Detective side needs no change**. The weight is in
Uroboros, in two tasks, built in order:

- **Task 5.1-U1 — the fenceless-contract standing (prerequisite).** In `contract.py`/`admission.py`. `missing_negative`
  (`contract.py:1601-1603`) stops being a hard whole-contract refusal and becomes a non-blocking **incomplete-candidate**
  standing: a contract with positive coverage and no OUTPUT fence RENDERS and PLAYS (so the μ⁻ run happens and surfaces
  the survivor to triage), not refused. A derived `negative_standing` (`measured_complete` /
  `unknown`), persisted per fenceless function in `play.json`, distinguishes "μ⁻ ran, no surviving fence" (=
  **COMPLETE**, Rohan 2026-12-29) from "μ⁻ never ran" (= `unknown`). (The name is `negative_standing` in the build;
  the earlier `docs/CODE_MAP.md`/`docs/BUILD.md` "negative_measured" is the superseded B4-planning name — a slice-6
  doc cleanup.) The admission path
  (`admission.py:425`) must CARRY the candidate / fenced / measured-empty / unknown standing — the gap the slice-4 U2
  worker found (`contract_verdict` "ok" erases it; `uroboros-admission admit` bypasses the line's routing; both must
  carry it). First, because a fenceless contract must play to surface the μ⁻ survivor the rest of 5.1 resolves.

  *Grounded mechanism (2026-12-29 trace — payload-sufficient, no Detective change):* keep `contract_verdict` returning
  `ok` for a fenceless candidate (so its ~38 callers do NOT change — a genuinely invalid contract still fails on a bad
  doc/test/unknown operator); carry the candidate / measured-empty / unknown standing in a SEPARATE field written into
  the unit's own files (`contract.json`/`play.json`), because `uroboros-admission admit` (`admission.py:535-565`) reads
  those, not `line.json` or any in-memory value, and the one `contract_verdict` check (`admission.py:401`) plus the one
  cert gate (`admission.py:425`) serve both the line and the CLI path. Add the key to `_flat_scope`'s copy list
  (`contract.py:1944-1970`) so a reseat does not drop it. The measured-empty standing is DERIVED by a reader beside
  `line._negative_survivor_entry` (`line.py:1169`) over the final converge payload: `policy_id` has `+neg` (the μ⁻
  policy ran) AND no μ⁻-polarity survivor (`survivor_report.verdicts[].polarity`) AND the cert passes → **complete** —
  regardless of the `OUTPUT_`-prefixed count in `function_basis.obligations.mutation_dims` (zero = vacuous complete per
  the 2026-12-29 ruling; >0 all-killed = measured-empty complete). No `+neg` / a missing payload → μ⁻ never ran →
  unknown (`_negative_survivor_entry` already returns `unmeasured`/`deferred`, `line.py:1178-1181`). `authored_fence`
  already makes `functionally_complete` false → the cert is non-complete → the existing gate (`admission.py:425`)
  refuses it; no new gate is needed for the fenced case.
- **Task 5.1-U2 — the person-authored apply, via the covers→converge seam.** Re-specced (2026-12-29→2027-01-01) after
  two grounded stops; `docs/rulings.md` records the path. The authored fence/equivalence crosses to Detective's
  converge FROM THE CONTRACT (operator-keyed, robust to code changes), NOT via the stranded, diff-keyed `detective
  flag` store (the line's per-round ephemeral `.detective/` strands it, and its diff key breaks when the writer
  re-writes the code). It applies to **CANDIDATE-EQUIVALENT (witness-less) μ⁻ survivors only** — a killable μ⁻ survivor
  is a witnessed gap the writer closes with a killing test (the existing daemon `write_tests`), never a record-only
  fence (it outranks any flag). Two tasks, bottom-up:
  - **5.1-U2a (Detective — the `--authored` seam).** Add `--authored FILE` to BOTH `converge` and `audit` (`audit` has
    no input surface today; mirror `--input`'s plumbing at `cli.py:12120-12146`; `audit_suite` `audit.py:1000-1008`,
    classify call `:1122`). The file declares, per function, the authored fences (operators) and equivalences. Plumb it
    (keyword-only, like `converge()` at `converge.py:1943-1962`, to both classify passes `converge.py:2543,2964`) to
    `classify_survivors`'s single verdict reader `_fv` (`engine.py:3650-3653`) — a SECOND, operator-keyed lookup beside
    the diff-keyed flag, NOT gated by the `if flags else ""` short-circuit (`:3653`). A witness-less μ⁻ survivor whose
    operator is an authored fence → `authored_fence`; whose operator is an authored equivalence → suppressed. Killable
    survivors are unaffected (they outrank — witnessed gaps). The run-state ledger digest (`cli.py:10063-10068`) gains
    the authored file (else a changed authored set reads as unchanged). The authored set reaches only the loop's
    converge/audit classify, not `_flag_distinction`, `decompose`, or the sigma-reference converges. Output buckets
    already exist (`authored_fence`, `manual_equivalent`).
  - **5.1-U2b (Uroboros — the apply + the seam write).** The contract gains an **equivalence field** (the one real gap —
    the fence has the `OUTPUT` cover, the equivalence had no home): a node-level key in `_flat_scope`'s copy list
    (`contract.py:1962`), validated in `contract_verdict`, accepted by seat/schema. `apply_answers` (PURE) applies a
    witness-less μ⁻ survivor's settled answer — **fence** → author the `OUTPUT` cover (`{category:"OUTPUT",
    subject:"the result", operator (carried in the question — `_fences` `answer.py:133-145` drops it today; add it,
    update `_question_ok` and the shape tests), range: the operator scope}`) into `intent_test.covers`; **equivalent**
    → record it in the new equivalence field. `contract.play` writes the per-round authored file (the contract's covers
    + equivalences) beside the module in `out_dir` (after `contract.py:4069`); the daemon's `admit` appends
    `--authored <file>` for the `audit`/`converge` verbs (`daemon.py:124-131`, verb-limited like `two_sign_argv`,
    `decisions.py:452,500`). The μ⁻ question offers fence/equivalent only for witness-less survivors (`FENCE_VERDICTS`
    `answer.py:50` narrows to `{candidate_equivalent}`). Re-confirmation (`answer.py:463-472`) and `revises=digest` run
    as today (a no-op for a fence/equivalence-only revision — fine). `flag_argv`/`.detective/equivalents.json` is NOT
    used for the loop; it stays only for any direct manual `detective flag`.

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

**Build order (grounded 2026-12-29→2027-01-01).** 5.1-U1 — the fenceless-contract standing — is DONE (Uroboros
`95d94be3`). Then bottom-up: **5.1-U2a** (Detective — the `--authored` seam on converge + audit, plumbed to `_fv`) →
**5.1-U2b** (Uroboros — the contract equivalence field, the witness-less apply, the per-round authored-file write, the
daemon `--authored` token). Each gated on its full suite before the next.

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
