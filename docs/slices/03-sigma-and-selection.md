# Slice 3 — σ(R) and selection: the certificate cost, not immediate coverage

Bottom-up, sequential, gated: **Task W** (Wesker — the honest obligation universe, via static redundancy
elimination) → **Task D** (Detective — σ(R) and the Δσ ordering over that universe, emitted across the cassette
contract) → **Task U** (Uroboros — the teacher-question ordering consumes Δσ in place of immediate coverage). Each
task's RETIREs and stale-test deletions happen inside it. Slice 3 is the first of the four thesis-measure slices.

## Thesis basis — Significance Weighting §5, §13, §7/§15

- **σ(R) is the minimum certificate cost.** Fix a finite family of tests jointly covering a finite set `P` of
  unresolved obligations; `D(e) ⊆ P` is the obligations test `e` detects. For a residual `R ⊆ P`, `σ(R)` is the
  minimum cost of a feasible test suite detecting every member of `R`. With unit costs, `σ(R)` is the size of a
  minimum covering subset of tests over `R`.
- **The selection rule is Δσ-drop, not coverage.** `Δσ(e│R) = σ(R) − σ(R∖D(e)) ∈ {0,1}`. A query belongs to **some
  optimal certificate exactly when it strictly drops the minimum residual cost by one** (`minimum_residual_add_one_eq_iff`).
  The §5 table is the whole point: `A` detects `{1,2,3,4}` (coverage 4), `B` `{1,2,5}`, `C` `{3,4,6}`; the minimum
  certificate is `{B,C}` (cost 2); `A` has the most coverage yet `Δσ(A)=0` (after `A`, `{5,6}` still needs both `B`
  and `C`), while `Δσ(B)=Δσ(C)=1`. **The selection must pick B,C — never A.** This is the acceptance test of the slice.
- **The universe must be genuine (§13, semantic sufficiency).** σ(R) is the cost to certify the *real* distinctions.
  A structurally-redundant mutant — one the code's own structure proves can create no independent distinction — is not
  an obligation; counting it inflates σ(R) and makes the selection chase phantom work. Hence Task W.
- **The three quantities stay distinct (§7).** Obligations to distinguish, certificate cost σ(R), and budgeted access
  are complementary; none is a substitute, and they are never collapsed into one uncalibrated score. A raw graph-reach
  or raw-coverage proxy is certified only under §15's 2δ lead, which is not asserted here — so the proxies are retired,
  not re-weighted.

## The gap (traced to file:line)

- **Wesker** `subsumption.py`: only **empirical** `redundancy_groups(kill_matrix)` (mutants killed by the same test
  set — dynamic, post-run) and `distinct_obligations`. Static/structural subsumption is explicitly disclaimed
  (`subsumption.py:22-24`) and absent. Coverage proxies `spec_pct`/`dof_pct` (`engine.py:985/991`) are percentages of
  dimensions reached/pinned, no cover minimization.
- **Detective** has the honest primitives but does not compute σ(R): `minimize.coverage_by_test` (`minimize.py:27`,
  `mutant→[tests]` ⇒ `test→{mutants}` = `D(e)`) and `minimize.minimal_cover` (`minimize.py:36`, greedy set-cover,
  lexicographic tie-break, **requires the full relation** per its own docstring #145 — `audit.kill_relation_of`). The
  named proxy `sigma_proxy_teaching_set = len(load_bearing)` (`scope.py:258`) is all killers, not a cover, and is
  **dead** (serialized, no live production reader).
- **Uroboros** `answer.questions` orders teacher-questions by immediate coverage: `found.sort(key=lambda question:
  -question["coverage"])` (`answer.py:169`), where `coverage(records, call) = max(1, len(pinned))` (`answer.py:67`) —
  the κ-for-a-fact lower-bound count. This is "pick A". The minimum-cover machinery that already exists
  (`learning_questions._cover` → `receiver_specification._cover`, returning a `sigma`) solves the auto-decidable
  candidate-reply side (→ `learning.json`), not this teacher-question ordering (→ `questions.json`).

## Task W — Wesker: static structural redundancy elimination (correct the oopsie)

In `/Users/rohanvinaik/tools/Wesker`, on `main`. Wesker was always meant to contain this; `subsumption.py:22-24`
disclaims it. Add the static half beside the empirical half.

- **W1.** A pure function `static_subsumption(node, mutants)` in `subsumption.py` that, from the function's AST and
  each mutant's site (not from any kill matrix — this is structural, pre-run), returns the mutants the structure
  proves create **no independent distinction**. The three provable kinds, and only these (what the AST settles, not a
  general logic prover):
  - **Short-circuited operand** — a mutation whose site is an operand that is provably never evaluated: the right side
    of `and` under a constant-false left, the right side of `or` under a constant-true left, a ternary branch not taken
    under a constant test.
  - **Provably-dead region** — a mutation inside a statically-unreachable block: `if False:`/`if 0:`, code after an
    unconditional `return`/`raise`/`continue`/`break` in the same block, `while False:`.
  - **Same-site domination** — of two mutations at one AST node whose structural effect is identical (e.g. two
    rewrites that produce the same node), one dominates; keep the lexicographically-first mutant id, mark the other.
  Each marked mutant carries *why* (a named structural reason), never a bare drop — absence of an independent
  distinction is a stated proof, not a silent prune.
- **W2 (ruling R6).** Static subsumption MARKS; it does NOT shrink Wesker's operator universe. The operator universe —
  `total_mutants`, `universe_size`, `COMPLETE`, `survivor_records` — stays FULL (the policy-id invariant; no pre-run
  exclusion). Wesker carries the marked set as a declared field `static_subsumed` (mutant_id → structural reason).
  Only the OBLIGATION universe, `distinct_obligations` (`subsumption.py:59`), excludes the marked set (not an
  obligation, including a killed one under same-site domination). The module's "never shrink the universe" rule still
  binds the *empirical* grouping; the static proof is the licensed exception for the *obligation count* only — a
  program property, not a suite artifact. The universe becomes honest for the cost in Detective: σ(R) (Task D) excludes
  `static_subsumed` from the residual R.
- **W3.** The sign (slice 1) is untouched. A statically-subsumed μ⁻ mutant is not a fence obligation (it can't forbid a
  behaviour it can't change); confirm it never reaches the μ⁻ survivor set.
- **W4.** Tests: the three structural kinds each pin a subsumed mutant with its reason; a genuine independent mutation
  at a reachable site is **not** subsumed (the guard against over-pruning); `distinct_obligations` drops exactly the
  statically-subsumed count. Stale: any test asserting the universe counts a now-subsumed mutant as an obligation dies.

STOP AND REPORT if: a mutant's site cannot be located in the AST (so subsumption cannot be decided) — report it, do
not guess; or if the engine forms its universe somewhere other than the `distinct_obligations` site.

## Task D — Detective: σ(R) and the Δσ ordering (over the honest universe)

In `/Users/rohanvinaik/tools/Detective`, on `main`. Builds on the cassette contract (slice 2) and the honest universe
(Task W).

- **D1. σ(R).** A pure function `sigma_cost(relation, residual)` in `minimize.py`: `σ(R) = len(minimal_cover(relation
  restricted to R))` over the **full** kill relation (`audit.kill_relation_of`, never the first-killer `kill_matrix`),
  where `R` is the residual obligation set: the killable universe minus the already-resolved AND minus Wesker's
  `static_subsumed` marked set (the structural non-obligations, ruling R6). So σ(R) is computed over the genuine
  obligations. Reuse `coverage_by_test`/`minimal_cover`; do not re-implement set-cover.
- **D2. Δσ and the ordering.** `delta_sigma(relation, residual, e) = sigma_cost(relation, residual) −
  sigma_cost(relation, residual ∖ D(e))`, and an ordering `certificate_order(relation, residual)` that returns the
  candidate queries in optimal-certificate order: at each step choose a query with `Δσ=1` (a member of some optimal
  certificate), remove its `D(e)` from the residual, repeat; queries that never reach `Δσ=1` (the "A"s) sort after all
  certificate members. This is the §5 criterion made operational, not greedy max-coverage.
- **D3. Retire the dead proxy.** Remove `sigma_proxy_teaching_set` (`scope.py:258`) and its field; nothing in
  production reads it. Its honest replacement, where a single number is wanted, is `sigma_cost` over the full relation.
- **D4. Emit across the cassette contract.** Extend the declared `survivor_report` payload (slice 2's
  `_survivor_report_payload`) with the Uroboros-relevant selection values: per obligation its detection set `D(e)`
  (the tests/distinctions that resolve it) and the `certificate_order` ordering (or, per obligation, its `Δσ` and its
  certificate-membership). These are declared values, not reflection — the same cassette-contract discipline as
  slice 2. The detection sets and the ordering are what Uroboros consumes; the full relation stays Detective-internal.
- **D5. Tests:** the §5 table is the pin — build its six-obligation relation (A/B/C), assert `sigma_cost = 2`,
  `certificate_order` returns `[B, C]` (or `[C, B]`) before `A`, `Δσ(A)=0`, `Δσ(B)=Δσ(C)=1`. Plus: σ(R) computed over
  the honest (post-subsumption) universe matches the universe Task W produces. Stale: any test pinning
  `sigma_proxy_teaching_set` dies.

STOP AND REPORT if: `kill_relation_of` does not yield the full (test, obligation) relation for a converge (D1 needs
it); or if the residual obligation set is not recoverable from the survivor_report + decision.state.

## Task U — Uroboros: the teacher-question ordering consumes Δσ

In `/Users/rohanvinaik/tools/Uroboros`, on `main`. Builds on Task D (the contract now carries the ordering).

- **U1.** `answer.questions` (`answer.py:148`) orders the asks/confirms by the **Δσ certificate order** Detective
  emits, not `-coverage`. Replace the `found.sort(key=lambda question: -question["coverage"])` (`answer.py:169`) with a
  sort by each question's position in Detective's `certificate_order` for its obligation (certificate members first, in
  cover order; non-members after). The mapping from a teacher-question to its obligation(s) — and therefore to its Δσ
  rank — is the one cell this spec leaves to its own task: it is pinned precisely when Task U is specced, after Task D
  lands and the emitted shape is concrete. (Each ask/confirm already names its `call` and its pinned `records`; the
  obligation is the distinction those records witness.)
- **U2.** `coverage` (`answer.py:67`) is no longer the ordering key. Keep it as a reported field (it is still the
  κ-for-a-fact lower bound) and, at most, a deterministic tie-break within equal Δσ rank; it does not drive order.
- **U3. Tests:** a questions set whose obligations form the §5 A/B/C shape orders the certificate-member questions
  (B,C) ahead of the high-coverage non-member (A). Stale: any test asserting the coverage-descending order dies.

STOP AND REPORT if the question↔obligation mapping cannot be made total from what Detective emits (then Task D's D4
emission is short a value — a Task D gap, not a Task U guess).

## Slice gate (lead)

Bottom-up and sequential. **Task W** first: full Wesker suite green, the static-subsumption structural cases pinned,
the over-pruning guard pinned; commit, push. **Task D**: full Detective suite green, the §5 A/B/C table pinned as the
σ(R)/Δσ acceptance; commit, push. **Task U**: full Uroboros suite as the lead gate, the §5 ordering pinned; commit,
push. The acceptance for the whole slice is the §5 case end to end: a selection over the A/B/C obligations asks the
minimum-certificate questions (B,C) first and the max-coverage non-member (A) last — the thesis's "a last rare
distinction can be decisive while contributing little total coverage." The pre-existing `test_capture_run`
folio-resume failure is excepted. Then slice 4 (the SSL cycle closed — the withheld-audit, the loop, and the κ
re-flow, **built**).
