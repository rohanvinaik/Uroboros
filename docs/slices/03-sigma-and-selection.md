# Slice 3 — σ(R): the exact certificate cost, not a greedy count

Bottom-up, sequential, gated: **Task W** (Wesker — the honest obligation universe, via static redundancy
elimination; **landed**, Wesker `be9171f`) → **Task D** (Detective — the exact minimum certificate cover over that
universe, replacing the greedy count it crosses today) → **Task U** (Uroboros — `sigma.py` consumes the exact σ and
its exactness standing). Slice 3 is the first of the four thesis-measure slices.

## Correction — what the dataflow phase (2026-12-29) changed

This slice was first specced as "Detective computes σ(R) via `minimize.minimal_cover` over a survivor residual, emits
a Δσ ordering across the cassette contract, and Uroboros's teacher-question ordering (`answer.py`) consumes it." A
clean dataflow pass over all three projects (Apache Hamilton + Serena + aider, per
`~/Projects/SquishOS/ops/agents/reference/project-composition.md`; the models and `DATAFLOW.md` live in each repo's
`docs/dataflow/`) refuted it on traced facts, and Rohan chose the real binding (2026-12-29). The facts:

- **`minimize.minimal_cover` (1-axis) is dead** — zero production callers (the Detective `DATAFLOW.md` names it: "a
  spec that assumed this was the live exact minimum named a dead greedy"). The **live** cover is
  `minimize.minimal_cover_2axis` — **greedy**, over two axes (killed mutants **and** covered lines), whose own
  docstring says "It is NOT the smallest such set." Its length crosses the `--json` seam as
  `ConvergeResult.minimal_test_count`, and Uroboros `sigma.py` reads that as σ̂ (which drives **budget routing**).
- **The per-test kill relation does cross the seam**, transposed, as `function_basis.admitted[].discharged.mutation_dims`
  — but Uroboros reads only `function_basis.obligations.mutation_dims` and ignores `admitted[]`. The raw relation
  stays in-process (`audit.kill_relation_of`); Detective holds it where the cover is computed.
- **A σ(R) ordering over the *teacher questions* has no detection relation to cover.** The teacher questions
  (`answer.questions`) ask the *person* about *Detective survivors*; a survivor is unkilled, so it is not in
  `admitted[]`, and the per-call junction sets are disjoint (`mutant_id` is usually empty there). The §5 **selection**
  rule (Δσ, pick B,C over A) *is* already realized — but on the **candidate-reply** side, through
  `learning_questions._next_question → receiver_specification._cover` (the exact bounded cover, returning a σ), judged
  by `premises.decide_records`. Ordering the teacher questions by σ(R) is a different build that must first create a
  survivor→answer detection relation; that is **binding (b)**, deferred to its own slice, **not** this one.

So slice 3 is **binding (a): the exact certificate cost.** σ(R) is the exact minimum of the cover Detective already
computes greedily and already crosses. Scope **both axes** (kills + lines), replacing `minimal_test_count` in place
(Rohan, 2026-12-29): the certificate Detective actually requires is two-axis, and Uroboros is then unchanged in shape.
`answer.py` is **not** touched. The Δσ selection is out of scope (already realized for candidate replies; the
teacher-question version is binding (b)).

## Thesis basis — Significance Weighting §5, §13

- **σ(R) is the minimum certificate cost.** Fix a finite family of tests jointly covering a finite set `P` of
  unresolved obligations; `D(e) ⊆ P` is the obligations test `e` detects. For a residual `R ⊆ P`, `σ(R)` is the
  minimum cost of a feasible suite detecting every member of `R`; with unit costs, the size of a minimum covering
  subset over `R`. **A greedy cover is an upper bound, not σ(R).** The §5 table is exactly this gap: `A` detects
  `{1,2,3,4}`, `B` `{1,2,5}`, `C` `{3,4,6}`; the minimum certificate is `{B,C}`, **σ = 2**; greedy takes `A` first (most
  immediate coverage) and lands on `{A,B,C}`, **3**. The acceptance of this slice is that σ(R) reports **2**, not 3.
- **The universe must be genuine (§13).** σ(R) is the cost to certify the *real* distinctions. A structurally-redundant
  mutant — one the code's own structure proves can create no independent distinction — is not an obligation; counting
  it inflates σ(R). Hence the honest universe (Task W): σ(R)'s kill obligations exclude `static_subsumed`.
- **The three quantities stay distinct (§7).** Obligations, certificate cost σ(R), and budgeted access are
  complementary and never collapsed. (R, D) for this slice, as concrete code objects:
  - **R** = `{('m', mutant) : mutant is a killed obligation AND its id ∉ static_subsumed} ∪ {('l', line) : line is a
    covered executable line}` — the two-axis obligations, honest.
  - **D(test)** = `{('m', mutant) : test kills mutant} ∪ {('l', line) : test covers line}` — from the full kill
    relation and `line_coverage`.
  - **σ(R)** = the size of the exact minimum subset of tests whose `D` union covers `R`.

## Task W — Wesker: static structural redundancy elimination — LANDED

Committed Wesker `be9171f` (full Wesker suite green, 2262 passed). `subsumption.subsumption_reason` (pure, converged)
beside `static_subsumption(node, mutants) -> dict[mutant_id, reason]`; four reasons `dead_region`,
`short_circuit_operand`, `same_site_dominated`, `identical_to_original`; `ProfilingResult.static_subsumed`
(mutant_id → reason) emitted in `to_dict` (`engine.py:1024`); the operator universe stays full (ruling R6). **Its
output is pending integration** — the Wesker `DATAFLOW.md` confirms `static_subsumed` currently has no reader. Its
consumer is Task D (the honest universe), which closes that orphan. Flagged follow-up (not this slice): Wesker's
EXCEPTION generator emits a no-op mutant when the widen target equals the caught type; subsumption handles it
(`identical_to_original`), the generator should not emit it.

## Task D — Detective: the exact minimum certificate cover

In `/Users/rohanvinaik/tools/Detective`, on `main`. Builds on Task W (the honest universe) and the cassette contract
(slice 2). All file:lines read at Wesker `be9171f` / Detective `main` on 2026-12-29; confirm before editing.

- **D1. The exact cover (pure, converge at write time).** In `Detective/minimize.py`, add
  `exact_minimal_cover_2axis(kill_matrix: dict[str, list[str]], line_coverage: dict[str, list[int]], subsumed_ids:
  frozenset[str], budget: int = 20_000) -> tuple[set[str], str]` returning `(cover, standing)`:
  - **Obligations.** Build the two-axis obligation set as `minimal_cover_2axis`/`_obligations_by_test` do, with ONE
    change: a kill obligation `('m', mutant)` is **excluded when the mutant's id is in `subsumed_ids`**. The kill_matrix
    keys are `"mutant_id: description"` (the #145 key space), so the id is `key.split(": ", 1)[0]`; exclude when that id
    ∈ `subsumed_ids`. Line obligations are unchanged.
  - **Exactness.** Follow the pattern of Uroboros's `receiver_specification._cover` (read it as the reference; do NOT
    import it — re-implement in Detective): compute the greedy two-axis cover as an upper bound `U` (reuse
    `minimal_cover_2axis`'s logic over the honest obligations), then search for a feasible cover of size `< len(U)` by
    bounded enumeration of test subsets in increasing cardinality, counting subsets examined. Return `(minimum,
    "exact")` when the search proves the minimum within `budget` subsets examined; else `(U, "bounded")` — `U` is a
    sound upper bound, the true minimum is `≤ len(U)` but unproven.
  - Pure (no I/O, total over the typed inputs), but it returns `tuple[set, str]` — a collection, not a string-coded
    decision — and the bounded subset search is not an isolated pure decision (it would CUT at the converge deadline).
    Per the Detective protocol, and exactly as ruling K5 settled for `distinct_obligations` this slice, **hand-write
    its tests; do NOT converge it.** D4 is those tests.
- **D2. Wire it at the converge cover site.** Where `minimal_test_count` is computed (`converge.py:3129`, emitted
  `converge.py:3264`): read `result.static_subsumed` from the Wesker `ProfilingResult` (the ids; `{}` / missing degrades
  to `frozenset()` — an older engine, never a crash), and set `minimal_test_count = len(cover)` from
  `exact_minimal_cover_2axis(..., subsumed_ids=...)`. Cross the standing as a **new declared field**
  `cover_exactness` on `ConvergeResult` (`"exact"` | `"bounded"`; `""` when no cover was attempted), emitted by
  `asdict`. `minimal_cover_2axis` is **retained unchanged** for `redundant_2axis` (suite-trimming keeps its greedy
  safety property; the exact minimum cardinality is not a safe-to-delete set).
- **D3. Retire the dead σ-proxy and the dead 1-axis cover.** Remove `scope.sigma_proxy_teaching_set` (`scope.py:258`)
  and `load_bearing_tests` if Serena confirms no production reader (the `DATAFLOW.md` says only `diagnose --json`
  emits them and nothing reads them); and `minimize.minimal_cover` / `redundant_tests` / `coverage_by_test` (the dead
  1-axis trio) if Serena confirms zero production callers. Delete their generated/hand tests. STOP AND REPORT any that
  a reference search shows is still read in production rather than deleting it.
- **D4. Tests.** The §5 table is the pin. `kill_matrix` is keyed **obligation → [killing tests]**, so the §5 relation
  is `{'1': ['A','B'], '2': ['A','B'], '3': ['A','C'], '4': ['A','C'], '5': ['B'], '6': ['C']}` (tests A,B,C; A covers
  obligations 1–4, B covers 1,2,5, C covers 3,4,6), with empty `line_coverage` and empty `subsumed_ids`. Assert the
  exact cover is `{'B','C'}` and its size is `2`, and that greedy `minimal_cover_2axis` on the same relation is `3`
  (it takes A first for its 4-obligation gain, then needs B and C — the gap the slice closes). **Both axes** (the axis
  Rohan chose must be exercised): a case with non-empty `line_coverage` where a line obligation forces a test into the
  cover the kill axis alone would not pick, and the cover covers every kill AND every line. Honest universe: adding a
  mutant whose id is in `subsumed_ids` does NOT change the cover (it is not an obligation); removing one that was
  carrying an otherwise-needed test drops the cover size accordingly. Exactness: a relation small enough to settle
  within budget reports `"exact"`; construct one large enough to exhaust the budget and assert `"bounded"` with the
  greedy UB returned. Full Detective suite is the lead gate. Stale: any existing test pinning a specific
  `minimal_test_count` **value** the greedy produced will change when the count goes exact — those flips are expected
  at the suite gate (update to the exact value), not regressions.

STOP AND REPORT if: `result.static_subsumed` is not present on the `ProfilingResult` Detective actually receives on
its profiling path (Wesker Path D, `run_function_profiling`) — then Task W's field does not reach Detective and the
honest universe is a Task-W/wiring gap, not a Task-D guess; or if the kill_matrix keys are not the `"id: desc"` space
the id-bridge assumes.

## Task U — Uroboros: `sigma.py` consumes the exact σ and its exactness

In `/Users/rohanvinaik/tools/Uroboros`, on `main`. Builds on Task D (the payload now carries exact `minimal_test_count`
and `cover_exactness`). **`answer.py` is not touched** — the teacher-question ordering is binding (b), out of this
slice.

- **U1 (the live path — the slice's actual production effect).** The σ that reaches `budget.route` flows `measure()`
  → `_followed` → `_count` (`sigma.py:249, 276, 188`), reading `payload["minimal_test_count"]` — now the exact count
  (Task D). `_count` must ALSO read `payload["cover_exactness"]` and record it in the returned `why`: when `"bounded"`,
  `why` carries `bounded_cover`. **Decision (this slice is the cost, Rohan 2026-12-29):** a bounded cover is ACCEPTABLE
  as the routing cost estimate — it is a sound upper bound, so routing stays conservative — but it is RECORDED as
  bounded and never presented as the exact σ(R). `budget.route` consumes the count unchanged. This is the slice's live
  input→output effect: an exact cover flows to routing as the honest minimum; a bounded one flows labeled.
- **U2 (the dormant reader, kept honest for when it is wired).** `sigma.reading` / `_sigma_gate` / `SigmaReading`
  (`sigma.py:296, 307`) is tests-only today (pending integration per the Uroboros `DATAFLOW.md` §c) — the slice's
  production effect is U1, not this. Gate it the same way: `sigma_hat = minimal_test_count` only when `cover_standing
  == "full_matrix"` AND `cover_exactness == "exact"`; a full-matrix-but-`bounded` cover gives `why == "bounded_cover"`
  and reads the count as an upper bound, not σ̂. Keep `unproven` beside it, never folded in (ARCHITECTURE §2). Update
  the docstring: "greedy minimal-cover size" → "exact minimum-cover size when `cover_exactness == exact`, else a named
  upper bound."
- **U3. Tests.** Live path: `_count`/`measure()` returns `why` carrying `bounded_cover` on a bounded payload and the
  plain converge code on an exact one, passing the count through either way. Dormant: `SigmaReading` gates `sigma_hat`
  on `full_matrix` AND `exact`. Stale: any test asserting σ̂ is a "greedy" size by name, or pinning a greedy count
  value. Full Uroboros suite is the lead gate.

STOP AND REPORT if `cover_exactness` is absent from the payload Task D emits (then Task D's D2 is short the field — a
Task-D gap, not a Task-U guess).

## Slice gate (lead)

Bottom-up and sequential. **Task W**: landed (Wesker `be9171f`). **Task D**: full Detective suite green; the §5 A/B/C
table pinned (exact cover `{B,C}`, σ = 2, vs greedy 3); the honest-universe, both-axes, and exactness-standing tests
pinned (`exact_minimal_cover_2axis` is hand-tested, NOT converged — it returns a collection); the dead proxy and dead
1-axis cover retired; commit, push. **Task U**: full Uroboros suite as the lead gate; the exact/bounded gating pinned;
commit, push.

The lead verifies the **live** input→output path, not only the unit tests (AGENTS.md: trace the real path, classify
what the change touched): run a real `uroboros` σ measurement whose converge returns a `full_matrix`/`exact` cover and
confirm the exact count reaches `budget.route` through `measure()`, and one whose cover is `bounded` and confirm the
σ is labeled `bounded_cover` there. `SigmaReading` is **pending integration** (unwired; its edit is kept honest for
when it is wired, not a production effect) — do not report it as the slice's live effect. The slice acceptance is the
§5 cost end to end: on the A/B/C obligations σ(R) reports the minimum **2**, not the greedy 3 — "the honest certificate
cost, not the immediate-coverage count" — and that honest cost is what the live routing path now consumes. The
pre-existing `test_capture_run` folio-resume failure is excepted. The Δσ **selection** (the teacher-question ordering,
binding (b)) and the κ re-flow follow in later slices; this slice is the cost alone.
