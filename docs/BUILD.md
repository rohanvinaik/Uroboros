# Uroboros build — the staged spec

The design is in [ARCHITECTURE.md](ARCHITECTURE.md); this file is the build chain that realizes it, run as the
SquishOS spec-driven, many-agent process (`ops/agents/reference/spec-driven-build.md`). It **supersedes** the
earlier element-refactor plan: the comparison and membership work is retired to git history (clean, committed,
not extended), subsumed by the re-aim (`rulings.md`, 2026-12-25). The whole thesis is built — the construction
itself the proof — and only the certificates keep the papers' honest decidability-and-adequacy qualifier.

## How each task is written and run

- **Grounded first, located by symbol.** Every task is written from a grounding of what the base and the driven
  engines (Wesker, Detective) actually do, not from memory, and names its sites by `file::symbol` and a
  grep-able pattern with a count — never by raw line number.
- **Traced to the papers.** Every design statement carries `[SRC]` with a verbatim paper (or grounding) quote
  and its section, or `[ADD]` with the reason it is there. A check confirms each paper quote verbatim.
- **Two-tier gate (`rulings.md`).** Per task, the fast targeted tests that exercise the touched sites. Per core
  section (a stage completed), the full fast suite judged as **no new failures versus the baseline (HEAD) in
  the same environment** — the checkout has environment-dependent tests (the live `qwen3.5-4b` capture; absent
  `.detective` fixtures) that fail regardless, so the bar is identical-to-baseline, not absolute all-green.
- **Detective on a still tree.** A pure decision over `str/bool/int/list/dict` returning a named string code is
  converged with Detective at write time, **two-sign** (`converge --two-sign --deadline 180`, both signs per the
  founder's standing rule), in the task's own worktree; anything outside that grammar is hand-tested, and the
  task says which. (The two-sign universe is bigger than one-sign, so its settle-peak is ~125–140 s; **180 s is
  the two-sign deadline** — it captures that peak and still cuts the 300 s absurd runs, Rohan 2026-12-26 —
  where 120 s was the one-sign figure.) Drive Detective as `python -m Detective …` — the `-c "…main()"` form
  swallows `main()`'s exit code, so exit codes are only real under `-m`; the deadline is never raised beyond
  its sign's value. Detective's minimization may
  find the hand-written tests are the minimal cover and keep no generated suite — that is fine, and a hand test
  it calls redundant is never deleted (a kill matrix cannot see what a test was written to mean).
  **Converge the pure decision UNWIRED** — before its shell calls it and before the shell's tests exist, or
  scope the converge's collection to the decision's OWN pin test only. If the shell (and the shell's tests)
  already reach the decision, the converge traces that whole integration suite — a "run wrong" a CUT can
  report. (A4's `_region_of` instead cut on *budget* — isolated, unwired, 0.08 s import — which is what set the
  two-sign deadline at 180 s.) On a CUT, first re-converge the decision isolated against its own test at its
  sign's deadline; only a two-sign CUT that persists at 180 s is a finding for the lead, never a deadline to
  raise further.
- **Worktree venv (not `uv`).** A task worktree cannot run `uv sync`/`uv run`: `pyproject`'s
  `[tool.uv.sources]` points Detective and Wesker at `../Detective`/`../Wesker`, which do not resolve beside
  `.claude/worktrees/<name>`. Use the main checkout's venv — `/Users/rohanvinaik/tools/Uroboros/.venv/bin/python`.
  **Put the worktree root first on `PYTHONPATH`** for Detective —
  `PYTHONPATH=<worktree>:$HOME/tools/Detective:$HOME/tools/Wesker` — or Detective traces the *main* checkout's
  copy of an edited module (A2's `regime` exited 2 reporting the main-checkout file); trust a converge only
  after `regime` prints the target importing as the worktree's file, per the machine's worktree rule. Pyright
  in a worktree likewise resolves an edited module's new symbols against the main checkout (an editable
  install), so a "unknown import symbol" there is a merge-cleared false positive, not a defect.
- **One task, one worker, lead commits.** A worker builds exactly the files a task names and nothing else; it
  does not edit the spec and does not commit. The lead reviews the diff, runs the gate, arbitrates the
  cross-review against the brief, and commits — one commit per task on `main`.
- **The loop per task:** worktree from `main` → build (small tier) → lead baseline gate → cross-review by a
  different model → lead arbitration (component defects to the builder; integration/acceptance to the lead) →
  merge. Failures and open decisions return to the lead; the lead settles what the sources settle and brings
  Rohan only what his intent must settle.

## The stages (the build chain)

The architecture's seven modules build in dependency order. Each stage is a pass planned before it is built,
its interfaces frozen in module docstrings, an engineering packet at its end; then its tasks are specced
(Phase 2), probed once (Phase 3), audited, and built one worktree per task. A stage below is a skeleton until
reached and specced to the task bar (Stage A is specced below).

### Stage A — the two-sign σ core (ARCHITECTURE §2, §4, §6.1–6.2)

The foundation and the frozen interface the rest rests on. Uroboros **drives the real two-sign Detective/Wesker**
and turns one run into typed in-repo objects: the **typed two-sign survivor residual** (each survivor carrying
its polarity and its resolution-status), the **σ̂ reading** (gated on `cover_standing`, with the `UNPROVEN`
candidate channel never folded to zero), the **DOF ternary** (+ / − / 0, with the proposed-vs-confirmed status
axis), and the **region diagnosis** (I ⊆ J ⊆ L ⊆ R ⊆ P). It removes the faked negative channel. It does **not**
compute contract-relative adequacy yet — that needs the authored-admissible set, which arrives with authoring
(B) and triage (C); Stage A produces the measurement those stages judge against. *Depends on:* the real
two-sign Detective/Wesker (grounded, `/tmp/uro_extract/ground/stage-a-twosign-interface.md`).

### Stage B — positive-sign authoring, and the real negative channel (ARCHITECTURE §6.3, §3, §4, §8)

The brief becomes DOF⁺ — the grounded "returns y on x" requirements — through the existing semantic reader,
demoted to one input of σ; the authored-admissible set `A` begins here. The negative channel is corrected to
what the papers describe (grounding + consult, 2026-12-26): `teaching._never` is **not** a fake to retire — it
is a compiler of the fences a confirmed premise *entails*, kept and cleaned (B1). The real negative
*measurement* is the μ⁻ run (B2), and its surviving candidates are dispositioned by the triage (B3).
*Depends on:* A (the residual).

### Stage C — triage and raising (ARCHITECTURE §6.4)

The human surface, and where contract-relative adequacy (`⋂A(z) ≠ ∅`) closes. The *finite* survivor set is
partitioned by the person into **contractually admissible** (authorized variation — not requiring proof of
semantic equivalence) and **forbidden** (a μ⁻/censor fence); a survivor is confirmed off the unresolved axis
only here. The un-triaged region is raised as questions; idiom proposes but never gates; censors keep the
SW §14 warrant; the confirmation guard is enforced with provenance. Replaces the judge seat's model-supplied
`freedom`/equivalence answers, which slice 4 (Task U1) has removed from the code. *Depends on:* A (the residual), B (the authored set).

### Stage D — synthesis and the agent-tail (ARCHITECTURE §6.5)

The model fills DOF⁰ at the single membership-query branch, with progress kept as **separate** measures
(discharged obligations / reduction in remaining certificate cost `s_i` / generation+verification cost), a
synthesized input treated as a membership query and a run of the implementation treated as a characterization
label whose authority over intent is established separately — behind a clean replaceable interface (qwen
3.5-4B now; the classical law-driven SoM agent later, by clean A/B). *Depends on:* A, B, C.

### Stage E — contract-preserving consolidation (ARCHITECTURE §6.6)

Consolidate to preserve the contract and every legitimate future implementation (SW §17 future-answer
preservation), using the composition bound σ(A∘B) ≤ σ(A)+σ(B)+γ; a canonical σ+γ-minimal representative is a
research objective, not a promised output. Drives Detective's `decompose`. *Depends on:* A–D.

### Stage F — the two-sign certificate (ARCHITECTURE §6.7)

Persist a certificate that records adequacy, not merely decidability — purpose and permitted variation, the
obligation inventory (required / forbidden / protected-open), the policy and its reach, the observation model,
the detector-adequacy evidence, witnesses with provenance, the residual, the preservation evidence, and the
cost — and names the strongest permitted conclusion of the four tiers. *Depends on:* A–E.

The review's **acceptance cases** (ARCHITECTURE §7) are mandatory finite system tests, assigned to the stage
that first makes each decidable (the two admissible placeholders → C/F; unresolved-vs-open kept distinct → A;
ternary return refusing absolute output adequacy → A/F; equivalent arithmetic under uniform output mutation →
A; self-generated expected result → C; six-obligation coverage-vs-cost → D; equal σ different witnesses → E;
finite domain incomplete reach refusing an exhaustive certificate → F).

## Stage A — tasks

Frozen interface for the stage: `harness/residual.py::TwoSignResidual` (A1), `harness/sigma.py::reading` (A2),
`harness/dof.py::classify` (A3), `harness/regions.py::diagnose` (A4). A1 is the **pilot**: specced to the bar
below, probed and built first, then the bar it establishes carries A2–A5.

### A1 — the typed two-sign survivor residual (pilot)

**Goal.** A pure parser turning one real two-sign Detective **`converge`** payload (and its certificate) into
a typed in-repo object: every surviving mutant with its polarity and its resolution-status, the typed classes
kept separate. This is the object A3 (DOF) and Stage C (triage) consume. (The `audit` verb emits a different
shape — `killable_gaps` strings and `*_ids` lists, no `survivor_report` — so parsing an audit payload is a
separate later task, not A1.)

**Files.** New `uroboros/harness/residual.py`; new `tests/test_residual.py`; fixtures under
`tests/fixtures/twosign/`: the **real recorded converge payload** `clamp_converge.json` and its certificate
`clamp_certificates.json` (copied from the Stage-A grounding run at `/tmp/uro_extract/ground/scratch2s/out1.json`
and `…/tests/detective/certificates.json`), the source `clamp_src.py`. Two **small crafted converge-shape payloads** (built inline in
`tests/test_residual.py`, not separate fixture files) matching the documented keys — one with a killable
`OUTPUT_` survivor carrying a witness, one carrying a `survivor_report.unclassified` id — exercise the
branches the settled real payload does not.

**Interface (frozen, in the module docstring).**
- `VERDICT_CLASSES = ("killable", "candidate_equivalent", "proven_equivalent", "crash_only", "history_dependent", "step_budget_divergent", "unclassified")` — the Detective survivor classes [SRC: grounding §2, `decision.state` keys + `survivor_report`].
- `@dataclass(frozen=True) class WitnessFact: args: tuple; original: str; mutant: str; state_pins: tuple | None` — the distinguishing fact of a killable survivor, as Detective declares it (`survivor_report.verdicts[].witness`).
- `@dataclass(frozen=True) class Survivor: mutant_id: str; polarity: str; verdict_class: str; witness: WitnessFact | None; resolution: str` — `polarity ∈ {"positive","negative"}`, `verdict_class ∈ VERDICT_CLASSES`, `resolution` is always `"unresolved"` at this stage.
- `@dataclass(frozen=True) class TwoSignResidual: policy_id: str; universe: tuple[str, ...]; survivors: tuple[Survivor, ...]; standing: str`.
- `def residual(payload: dict, certificates: dict, func_key: str) -> TwoSignResidual`.

**Behavior, every branch.**
- **polarity** — pure decision `_polarity(mutant_id: str) -> str`: returns `"negative"` if `mutant_id.startswith("OUTPUT_")`, else `"positive"` [SRC: grounding §4, "Polarity is recoverable ONLY from the id prefix (`OUTPUT_` = μ⁻)"; `cli.py::flag_id_admission` `text.startswith("OUTPUT_")`].
- **verdict classes** — pure decision `_verdict_class(state_key: str) -> str` mapping each of the six `decision.state` list names to its `VERDICT_CLASSES` member (`killable→killable`, `candidate_equivalent→candidate_equivalent`, …); a key not among the six **raises `KeyError`** — the caller records it; `TwoSignResidual` has no fault field.
- **assembly** (`residual`, the thin shell, hand-tested): read `payload["decision"]["state"]`; for each state list, each id → a `Survivor(mutant_id=id, polarity=_polarity(id), verdict_class=_verdict_class(key), witness=…, resolution="unresolved")`. For `killable` survivors, witness = the matching `payload["survivor_report"]["verdicts"][*]["witness"]` (matched on `mutant_id`) read as a `WitnessFact` (`args` as a tuple, `original`, `mutant`, and `state_pins` as a tuple of pairs or `None`); if there is no matching verdict entry, or it has no `witness`, or the witness is not a fact (`_is_witness_fact`: `None`, or a dict whose `args` is a list or tuple and whose `original` and `mutant` are strings), → `None`. A `state_pins` that is not a list whose every element is a two-element list or tuple reads `None`; the read never raises. Non-killable → `None`. **unclassified ids come from `payload["survivor_report"]["unclassified"]`, NOT top-level `payload["unclassified"]`** [SRC: grounding §3 and "Open 3" — the current `sigma._only_these_left` bug reads the top-level key, which Detective does not emit]. `universe = tuple(payload["function_basis"]["obligations"]["mutation_dims"])`. `policy_id = payload["policy_id"]`. `standing = certificates[func_key]["standing"]`. Cross-check: the id set in `certificates[func_key]["modulo"]["candidate_equivalent"]` must equal the `candidate_equivalent` state list, and `modulo["crash_class"]` the `crash_only` list; a mismatch **raises `ValueError`**.
- **order** — survivors are emitted deterministically: the six state names in the order `(killable, candidate_equivalent, proven_equivalent, crash_only, history_dependent, step_budget_divergent)`, ids within each in the payload's list order, then the `unclassified` ids in their list order.
- **absence** — if `payload` has no `decision.state` (not a settled two-sign run), return `TwoSignResidual(policy_id=payload.get("policy_id",""), universe=(), survivors=(), standing="unparsed")`; invent nothing.
- every `Survivor.resolution` is `"unresolved"` — a survivor is never born confirmed-0 [SRC: ARCHITECTURE §4; SC §3.3 proposed-vs-confirmed].

**Pinned at write time.** `_polarity` and `_verdict_class` are pure `str→str` decisions over the grammar →
converge each with Detective (`--deadline 120`) before wiring. `residual` is a thin dict-reading shell →
hand-written tests over the fixtures.

**Tests (inputs → expected).**
- real converge: `residual(clamp_converge, clamp_certs, "clamp.py::clamp")` → `standing == "complete"`; `len(universe) == 28`; a `Survivor("BOUNDARY_11afab2a", "positive", "candidate_equivalent", None, "unresolved")` present [SRC: grounding §2 live `decision.state`].
- crafted killable: a converge-shape payload with `decision.state.killable == ["OUTPUT_deadbeef"]` and a matching `survivor_report.verdicts` entry `{"mutant_id":"OUTPUT_deadbeef","killable":true,"witness":{"args":[-5,-1,-10],"original":"-1","mutant":"None","state_pins":null}}` → a `Survivor("OUTPUT_deadbeef", "negative", "killable", WitnessFact((-5,-1,-10), "-1", "None", None), "unresolved")` present [SRC: grounding §2, the killable-survivor shape; `OUTPUT_` polarity].
- regression for the bug: a crafted payload with no top-level `unclassified` key but `survivor_report.unclassified == ["X_deadbeef"]` → a `Survivor("X_deadbeef", "positive", "unclassified", None, "unresolved")` present (fails against a top-level read).
- a payload lacking `decision.state` → `standing == "unparsed"`, `survivors == ()`.

**Done when.** `residual` returns the typed object from the recorded two-sign fixtures with polarity,
verdict_class, witness and resolution as specified; the unclassified regression passes; `_polarity` and
`_verdict_class` are converged; the targeted suite (`tests/test_residual.py`) is green and the section gate
(full fast suite) shows no new failures versus baseline.

### A2 — the σ̂ reading (`harness/sigma.py::reading`)

**Goal.** From a real two-sign `converge` payload and its A1 residual, produce the σ̂ reading: the greedy
minimal-cover size, **gated on `cover_standing`**, with the `UNPROVEN` candidate count reported *beside* it and
never folded in. No `floor`/`ceiling`/range field — σ is a number for a fixed problem (ARCHITECTURE §2).

**Files.** `uroboros/harness/sigma.py` — ADD `reading` and `_sigma_gate`; leave the existing
`measure`/`_count`/`_only_these_left` in place (that is the old σ path, rewired and removed by a later task, not
A2). New `tests/test_sigma_reading.py`. Reuses the A1 fixtures `tests/fixtures/twosign/`.

**Interface (frozen, in the `reading` docstring).**
- `@dataclass(frozen=True) class SigmaReading: sigma_hat: int | None; unproven: int; why: str`.
- `def reading(payload: dict, residual: TwoSignResidual) -> SigmaReading` (import `TwoSignResidual` from `uroboros.harness.residual`).

**Behavior, every branch.**
- `_sigma_gate(cover_standing: str | None, has_count: bool) -> str` (pure `(str|None, bool) → str`): `"full_matrix"` if `cover_standing == "full_matrix"` and `has_count`; `"no_count"` if `cover_standing == "full_matrix"` and not `has_count`; `"unparsed"` if `cover_standing` is `None` or `""`; else `"partial_cover"`.
- `reading(payload, residual)` (thin shell, hand-tested):
  - if `residual.standing == "unparsed"` → `SigmaReading(None, 0, "unparsed")`.
  - `cover_standing = payload.get("cover_standing")`; `raw = payload.get("minimal_test_count")`; `has_count = isinstance(raw, int) and not isinstance(raw, bool)`.
  - `code = _sigma_gate(cover_standing, has_count)`.
  - `sigma_hat = raw if code == "full_matrix" else None` — σ̂ is trusted **only** on a full-matrix cover [SRC: grounding §2 — Detective emits `minimal_test_count` `None` unless `cover_standing == "full_matrix"`; the old `sigma._count` wrongly accepted any int].
  - `unproven = sum(1 for s in residual.survivors if s.verdict_class == "candidate_equivalent")` — the `UNPROVEN` channel (ARCHITECTURE §2).
  - `why = code` except `"partial_cover"` → `f"partial_cover:{cover_standing}"`.
  - return `SigmaReading(sigma_hat, unproven, why)`. **Never** `sigma_hat + unproven`, and no range field.

**Pinned at write time.** `_sigma_gate` is a pure `(str|None, bool) → str` decision → converge two-sign
(`converge --two-sign --deadline 120`, `python -m Detective`, main-checkout venv). `reading` is a thin shell →
hand-tested.

**Tests (inputs → expected).**
- real converge: `r = residual(clamp_converge, clamp_certs, "clamp.py::clamp")`; `reading(clamp_converge, r)` → `SigmaReading(sigma_hat=3, unproven=1, why="full_matrix")` [SRC: fixture — `minimal_test_count` 3, `cover_standing` "full_matrix", one `candidate_equivalent`].
- never folded: for that case assert `reading(...).sigma_hat == 3` and `.unproven == 1` are separate (σ̂ is not 4).
- partial cover (crafted): a payload with `cover_standing == "first_killer"`, `minimal_test_count == 5`, and a residual over it → `sigma_hat is None`, `why == "partial_cover:first_killer"`.
- no count (crafted): `cover_standing == "full_matrix"`, `minimal_test_count` absent/`None` → `sigma_hat is None`, `why == "no_count"`.
- unparsed: a residual with `standing == "unparsed"` → `SigmaReading(None, 0, "unparsed")`.

**Done when.** `reading` returns the gated σ̂ and the `UNPROVEN` count as separate fields, with no range field;
`_sigma_gate` is converged two-sign; `tests/test_sigma_reading.py` is green. (The section gate is the lead's.)

### A3 — the DOF ternary + resolution status (`harness/dof.py::classify`)

**Goal.** Split the universe into the DOF ternary that Stage C (triage) and the σ-core consume. A dimension's
ternary value `+`/`−` is settled **only by an intent kill**; a kill whose killing tests are all
`characterization`/`unattributed` pins the *behavior* but leaves intent **unresolved**; a survivor is `0`,
unresolved. (Confirmed 2026-12-26: a characterization kill is "the code's current behavior," not intent — the
§5 confirmation guard; treating it as a resolved `+`/`−` would freeze an accident as intent.)

**Files.** New `uroboros/harness/dof.py`; new `tests/test_dof.py`. Reuses the A1 fixtures and consumes
`TwoSignResidual` (A1).

**Interface (frozen, in the module docstring).**
- `@dataclass(frozen=True) class Dof: dimension: str; polarity: str; pinned_by: str` — for the *unresolved*
  region; `polarity ∈ {"positive","negative"}`, `pinned_by ∈ {"characterization","none"}` (`none` = survivor).
- `@dataclass(frozen=True) class DofSplit: plus: tuple[str, ...]; minus: tuple[str, ...]; unresolved: tuple[Dof, ...]` — `plus`/`minus` are the intent-pinned dimension ids (resolved `+`/`−`); `unresolved` is everything a person must still settle.
- `def classify(payload: dict, residual: TwoSignResidual) -> DofSplit` — payload-first, matching A2's `reading` (import `TwoSignResidual` from `uroboros.harness.residual`).

**Behavior, every branch.**
- `_dof_class(polarity: str, in_intent: bool, in_any: bool) -> str` (pure `(str, bool, bool) → str`): `"plus"` if `in_intent` and `polarity == "positive"`; `"minus"` if `in_intent` and `polarity == "negative"`; `"characterization"` if (not `in_intent`) and `in_any`; else `"open"`.
- `classify(payload, residual)` (thin shell, hand-tested):
  - `admitted = payload.get("function_basis", {}).get("admitted", [])`. `intent_killed = {d for r in admitted if r.get("origin") == "intent" for d in r.get("discharged", {}).get("mutation_dims", [])}`; `any_killed = {d for r in admitted for d in r.get("discharged", {}).get("mutation_dims", [])}` [SRC: grounding §2 — `admitted[*].origin` ∈ {"intent","characterization","unattributed"} (`audit.py:83`), `discharged.mutation_dims` the ids each test kills].
  - for each `d` in `residual.universe` (in universe order): `polarity` from the `OUTPUT_` prefix (reuse A1's rule — "negative" iff `d.startswith("OUTPUT_")`); `code = _dof_class(polarity, d in intent_killed, d in any_killed)`; append `d` to `plus`/`minus` for those codes, else a `Dof(d, polarity, "characterization" if code=="characterization" else "none")` to `unresolved`.
  - if `residual.standing == "unparsed"` → `DofSplit((), (), ())`.

**Pinned at write time.** `_dof_class` is a pure `(str, bool, bool) → str` decision → converge two-sign
(`converge --two-sign --deadline 120`, `python -m Detective`, main-checkout venv, worktree-root first on
`PYTHONPATH`). `classify` is a thin shell → hand-tested.

**Tests (inputs → expected).**
- real clamp: `r = residual(clamp_converge, clamp_certs, "clamp.py::clamp")`; `s = classify(clamp_converge, r)` → `s.plus == ()` and `s.minus == ()` (clamp is all `characterization`); `len(s.unresolved) == 28`; the survivor `Dof("BOUNDARY_11afab2a", "positive", "none")` is in `s.unresolved`; every `Dof` whose `dimension` starts `OUTPUT_` has `polarity == "negative"` and `pinned_by == "characterization"` (all 9 OUTPUT dims are characterization-killed) [SRC: fixture — 27 killed all `characterization`, 1 positive survivor].
- crafted intent kill (inline): an `admitted` row `{"origin":"intent","discharged":{"mutation_dims":["ARITH_x","OUTPUT_y"]}}`, a universe `("ARITH_x","OUTPUT_y")`, over a residual with those dims and no survivors → `s.plus == ("ARITH_x",)`, `s.minus == ("OUTPUT_y",)`, `s.unresolved == ()`.
- intent beats characterization (inline): a dim killed by both an `origin=="intent"` row and an `origin=="characterization"` row → it lands in `plus`/`minus`, not `unresolved`.
- survivor vs characterization (inline): a universe dim killed by no admitted row → `Dof(..., "none")`; one killed only by a `characterization` row → `Dof(..., "characterization")`.
- unparsed: `classify(payload_without_decision_state, unparsed_residual)` → `DofSplit((), (), ())`.

**Done when.** `classify` produces the split with intent-resolved `plus`/`minus` and the intent-unresolved
`unresolved` region (characterization-pinned and survivors distinguished by `pinned_by`); `_dof_class`
converged two-sign; `tests/test_dof.py` green. (The section gate is the lead's.)

### A4 — the region diagnosis (`harness/regions.py::diagnose`)

**Goal.** Place a function's obligations in the SW nesting `I ⊆ J ⊆ L ⊆ R ⊆ P` and name the three actionable
survivor residuals — which to keep searching, which need a better instrument, which need the person — and the
I-relative decomposition. The regions are a measurement off the payload + residual; the per-region *routing*
is an `[ADD]` use of them (the paper states the regions and the identity, not the routing rule).

**The mapping** (Detective survivor class → SW region), traced to the class meanings (grounding §2) and the
region meanings (SW §10, §12):
- `P` = the universe (all `mutation_dims`); `J` = killed (universe − survivors).
- `L∖J` = `killable` survivors (a witness was found — killable within budget: a *search* shortfall).
- `R∖L` = `crash_only` / `history_dependent` / `step_budget_divergent` / `unclassified` survivors
  (record-distinguishable or blocked, but not a plain value-kill: an *instrument/budget* gap).
- `P∖R` = `candidate_equivalent` survivors (no witness after search — not distinguishable by the searched
  record: *needs new admissible evidence*, i.e. the person).
- `proven_equivalent` survivors are resolved (a proven equivalence — no obligation), counted apart.
- `I` = the initially-split count = `universe_size − initial_survivors` (pre-existing pins; the payload names
  only the count, so `I` is an int, not an id-set). For clamp, `0`.

**Files.** New `uroboros/harness/regions.py`; new `tests/test_regions.py`. Reuses the A1 fixtures; consumes
`TwoSignResidual` (A1).

**Interface (frozen, in the module docstring).**
- `@dataclass(frozen=True) class Regions: universe: tuple[str, ...]; killed: tuple[str, ...]; search_shortfall: tuple[str, ...]; instrument_gap: tuple[str, ...]; needs_evidence: tuple[str, ...]; proven_equivalent: tuple[str, ...]; initially_split: int` — the three actionable residuals are `search_shortfall` (L∖J), `instrument_gap` (R∖L), `needs_evidence` (P∖R); `killed` is J; `universe` is P.
- `def diagnose(payload: dict, residual: TwoSignResidual) -> Regions` — payload-first (import `TwoSignResidual` from `uroboros.harness.residual`).
- `def decomposition(r: Regions) -> dict` — the I-relative counts `{"solve": |P∖I|, "ind": |L∖I|, "blocked": |R∖L|, "ext": |P∖R|}`, with the identity `solve == ind + blocked + ext` [SRC: SW §12 `I_solve = I_ind + I_blocked + I_ext`]; uniform weight (counts).

**Behavior, every branch.**
- `_region_of(verdict_class: str) -> str` (pure `str → str`): `"search_shortfall"` for `killable`;
  `"instrument_gap"` for `crash_only`/`history_dependent`/`step_budget_divergent`/`unclassified`;
  `"needs_evidence"` for `candidate_equivalent`; `"proven_equivalent"` for `proven_equivalent`. A class outside
  those raises `KeyError`.
- `diagnose(payload, residual)` (thin shell, hand-tested):
  - if `residual.standing == "unparsed"` → `Regions((), (), (), (), (), (), 0)`.
  - `universe = residual.universe`; `survivor_ids = {s.mutant_id for s in residual.survivors}`;
    `killed = tuple(d for d in universe if d not in survivor_ids)`.
  - bucket each `s` in `residual.survivors` by `_region_of(s.verdict_class)` into the four residual tuples,
    preserving `residual.survivors` order.
  - `initial = payload.get("initial_survivors")`; `initially_split = max(0, len(universe) - initial) if isinstance(initial, int) and not isinstance(initial, bool) else 0`.
  - return `Regions(universe, killed, search_shortfall, instrument_gap, needs_evidence, proven_equivalent, initially_split)`.
- `decomposition(r)`: `solve = len(r.universe) - len(r.proven_equivalent) - r.initially_split` (P excludes
  proven-equivalent survivors — a proven equivalence is no obligation, SW §13); `ind = len(r.killed) + len(r.search_shortfall) - r.initially_split` (L∖I); `blocked = len(r.instrument_gap)` (R∖L); `ext = len(r.needs_evidence)` (P∖R). The identity `solve == ind + blocked + ext` then holds because the *obligations* `P = killed ⊎ search_shortfall ⊎ instrument_gap ⊎ needs_evidence` (proven-equivalent excluded). Do NOT compute `ind` as `solve − blocked − ext` — that absorbs a proven survivor into `ind`.

**Pinned at write time.** `_region_of` is a pure `str → str` decision → converge two-sign
(`converge --two-sign --deadline 120`, `python -m Detective`, main-checkout venv, worktree-root first on
`PYTHONPATH`). `diagnose` and `decomposition` are thin shells → hand-tested.

**Tests (inputs → expected).**
- real clamp: `r = residual(clamp_converge, clamp_certs, "clamp.py::clamp")`; `d = diagnose(clamp_converge, r)` → `len(d.killed) == 27`, `d.needs_evidence == ("BOUNDARY_11afab2a",)`, `d.search_shortfall == ()`, `d.instrument_gap == ()`, `d.proven_equivalent == ()`, `d.initially_split == 0`, `len(d.universe) == 28`; `decomposition(d) == {"solve": 28, "ind": 27, "blocked": 0, "ext": 1}` and `solve == ind + blocked + ext`.
- one survivor of each class (crafted inline, a residual with a killable / crash_only / candidate_equivalent / proven_equivalent survivor) → lands in `search_shortfall` / `instrument_gap` / `needs_evidence` / `proven_equivalent` respectively.
- initially-split: a payload with `initial_survivors` less than `universe_size` → `initially_split == universe_size − initial_survivors`.
- proven excluded (catches the absorb-bug): a residual with one `killed` dim, one `killable` survivor, one `proven_equivalent` survivor, no `initial_survivors` → `decomposition(d) == {"solve": 2, "ind": 2, "blocked": 0, "ext": 0}` (the proven survivor is in neither `solve` nor `ind`).
- unparsed: an unparsed residual → `Regions((), (), (), (), (), (), 0)`.

**Done when.** `diagnose` names the three actionable residuals and `decomposition` returns the four counts with
the identity holding; `_region_of` converged two-sign; `tests/test_regions.py` green. (The section gate is the
lead's.)

### A5 — CANCELLED (the "faked negative channel" was a misreading)

The task "retire `teaching._never`" is **cancelled**. Grounding the Negative Specification paper (NS Def.
11.8/11.10, Remark 11.9b) and an independent consult (Codex Sol, 2026-12-26) showed `teaching._never` is not
the channel collapse §3 was said to forbid: the μ⁻ family is *mechanically generated* (extreme mutation,
established practice), and `_never` is a compiler of premise-*entailed* fences that simply never runs a
perturbation. The negative channel is not a premise-read at all — it is the μ⁻ *run* plus the *triage*.
ARCHITECTURE §3/§4/§8 are corrected accordingly, and the work is re-specced below as Stage B's **B1** (clean the
compiler), **B2** (the μ⁻ run → the survivor set), **B3** (the triage) (`rulings.md`, 2026-12-26). Stage A
closes at A1–A4 (the measurement layer), as built.

## Stage B — tasks

### B1 — clean the premise-entailment compiler (`teaching._never`)

**Goal.** `teaching._never` is **kept** and recast as what it is: a compiler of the fences a *confirmed premise
entails* (ARCHITECTURE §8; the entailed exclusions carry zero information conditional on the premises, §5 — a
consequence, not new intent). It is **not** retired, not removed. Fix its two defects; keep every entailed
fence. B1 is near-behavior-preserving (it removes only spurious fences and distinguishes abstention from
"nothing"), so it does **not** have the finalize-wide blast radius that removing `_never` would.

**The two defects (consult, 2026-12-26).**
1. The `type` branch (`teaching.py:~1279-1283`) fires when `isinstance` appears *anywhere* in a property's
   `holds` expression — including an `isinstance` on an **input** argument — so it can emit an `OUTPUT`/`type`
   result-type fence with no premise about the *result's* type. Fix: emit the `type` fence only when the
   relation constrains the **result** type (a `result_type`, or an `isinstance` whose subject is `result`),
   never one whose subject is an input.
2. `operations()` (`teaching.py:~1326-1329`) returns `NOTHING, {}` whenever `never` is empty — so a function
   with positive coverage but no premise-*entailed* fence (principled abstention on the negative) is
   indistinguishable from "derived nothing." Fix: return `OK, {"covers": covers, "never": never}` whenever
   `covers` is non-empty (an empty `never` is abstention, a valid state); return `NOTHING, {}` only when
   `not covers`.

**Files.** `uroboros/harness/teaching.py` (`_never`, `operations`); `tests/test_teaching.py`. Inspect
references first (grep) to confirm `_never`'s only caller is `operations` and the entailed-fence cases are left
intact.

**Behavior, every branch.**
- `_never`: the `type`-line is appended only for a relation whose type claim is on `result` (not on an input);
  all other fence lines (`none`, `const`, `id`, `abs`, `neg`, `±1`, `empty`, `true`/`false`/`not`) unchanged —
  these are the premise-entailed candidates (NS Def. 11.8).
- `operations()`: `covers = _covers(...)`; `never = _never(...)`; `if not covers: return NOTHING, {}`; else
  `return OK, {"covers": covers, "never": never}` (empty `never` is kept, not coerced to `NOTHING`).

**Pinned at write time.** None — B1 edits two existing impure functions (they read contracts/premises);
hand-tested.

**Tests.** A property with `isinstance` on an **input** emits no `type` fence; a result-type property still
emits it. `operations()` with positive coverage and an empty `never` returns `("ok", {"covers": [...],
"never": []})`, not `("teaching:nothing", {})`; with no coverage returns `("teaching:nothing", {})`. Every
existing entailed-fence case (where premises entail `none`/`const`/… ) is unchanged.

**Done when.** The two defects are fixed, every premise-entailed fence still emitted, the targeted suite green,
and the full suite shows no new failures beyond the baseline (B1 is near-behavior-preserving).

### B2 — surface the μ⁻ survivors (a new `negative_survivors` map in `line.json`)

**What's true (grounded and verified in the code, 2026-12-26).** The two-sign converge already runs on every
line (`daemon.drive`, `decisions.two_sign_argv`); its μ⁻ (`OUTPUT_`) survivors sit in each function's final
converge payload. **There is no single workspace cert store:** each round is its own Detective workspace
(`folder = out / f"round_{count:02d}"`, `line.py:1363`, in `execute_line`), and Detective's converge writes
that round's `<folder>/tests/detective/certificates.json`. A function's converge and its certificate therefore
live in the round folder that last measured it — `measured[qualname]` (`None` when it was not measured this
run). `completeness_map` already reads each function's converge from its own `measured` folder; the cert must be
read from the **same** folder, or `residual`'s cert↔`decision.state` cross-check is meaningless. Nothing
surfaces the survivors: `completeness` keeps only `decision.state` counts, and `residual.residual` (A1) has no
non-test caller (Serena-confirmed). So B2 is wiring the measurement layer to surface the survivors.

**Goal.** Surface each function's μ⁻ survivor set as a **new top-level `line.json` field, `negative_survivors`**,
via a new `negative_survivors_map`, reading each function's cert from its own round folder. Report-only: no
contract change, no verdict change. **It does not touch `completeness` / `completeness_map` /
`COMPLETENESS_KEYS`** — so their exact-shape tests (`test_loop.py:439/457/…`) are untouched.

**Files.** `uroboros/harness/line.py` — a new module-level `_negative_survivor_entry` + `negative_survivors_map`,
and two added lines in `execute_line`: the normal site (~`:1816`, beside `result["completeness"] =
completeness_map(...)`) and the escalated early-return (~`:1290`, `"negative_survivors": {}` beside
`"completeness": {}`). `residual` and `detective` need their own in-function imports in the new code (`residual`
is not imported in `line.py`; `detective` is imported only inside `execute_line`). Only read, unchanged:
`residual.residual`, `contract._step_payloads`, `contract.detective_targets`, `detective._json_file`,
`contract.contract_verdict`.

**Frozen interface.**
```
_negative_survivor_entry(converge: object, certs: dict, key: str) -> dict   # pure: the per-function entry, all branches
negative_survivors_map(final: dict, measured: dict) -> dict                 # impure wrapper: reads each round folder, calls the helper
```
`_negative_survivor_entry` is **the** place the branch logic lives — a pure total function of its three
arguments, directly hand-testable with no filesystem. `negative_survivors_map` is the thin impure wrapper: it
reads each function's own round folder and calls the helper. An entry is `{"standing": str, "survivors":
[{"mutant_id": str, "verdict_class": str, "witness": fact | None}, ...]}` — `witness` is the fact mapping, its `args` and `state_pins` JSON lists (not
tuples), so the entry round-trips through `line.json` unchanged (a tuple decodes back as a list and would break
any `json.loads(line.json) == result` equality). `negative_survivors_map` returns `{qualname: entry}`, one per
function in `contract.detective_targets(final)`, and `{}` when `contract.contract_verdict(final) != "ok"`
(mirror `completeness_map`'s guard).

**Where & how.** Mirror `completeness_map`'s iteration. For each `(qualname, key)` in
`contract.detective_targets(final)`: `folder = measured.get(qualname)`; the function's final converge is
`contract._step_payloads(folder, "converge").get(key, [None])[-1]` when `folder is not None`, else `None`; the
cert store is `detective._json_file(Path(folder) / "tests/detective/certificates.json")` when `folder is not
None`, else `{}` (read each distinct `folder` once; a small cache like `completeness_map`'s `read[folder]` is
fine). For each function, `negative_survivors_map` computes its `converge` and `certs` from its own folder and calls `_negative_survivor_entry(converge, certs, key)` for the entry (the ordered branches below). In `execute_line`, next to the `result["completeness"]`
assignment (`line.py:1816` — **`execute_line`, not `run_line`**), add
`result["negative_survivors"] = negative_survivors_map(final, measured)`. **Also** on the escalated
early-return (`line.py:1290`, which builds `result` with `"completeness": {}` and writes `line.json` before it
could reach `:1816`), add `"negative_survivors": {}` beside `"completeness": {}` so the field is present on
**every** path.

**Behavior — the per-function entry, ordered (first match wins).**
1. `folder is None`, or the converge is not a `dict` (the function was not measured this run) → `{"standing": "unmeasured", "survivors": []}`. (No `residual` call.)
2. elif `key not in certs` (converged but its cert not written to this folder) → `{"standing": "deferred", "survivors": []}`. (No `residual` call — it would `KeyError`.)
3. else: `try: r = residual.residual(converge, certs, key)` / `except (KeyError, ValueError, AttributeError, TypeError): entry = {"standing": "deferred", "survivors": []}`; on success → `{"standing": r.standing, "survivors": [{"mutant_id": s.mutant_id, "verdict_class": s.verdict_class, "witness": (None if s.witness is None else {"args": list(s.witness.args), "original": s.witness.original, "mutant": s.witness.mutant, "state_pins": (None if s.witness.state_pins is None else [list(p) for p in s.witness.state_pins])})} for s in r.survivors if s.polarity == "negative"]}`. The `except` is scoped to the `residual` call and catches **every** raise it makes on a malformed record → `deferred`, never a crash: `KeyError` (a cert present for `key` but missing `modulo`), `ValueError` (the cert's `modulo` disagrees with `decision.state`), `AttributeError` (`residual.py:86` is `payload.get("decision", {}).get("state")`, which a present-but-null `decision`, or `decision: []`, makes raise), `TypeError` (a null `function_basis`). An **absent** `decision` or `decision.state` does **not** raise — `residual` returns standing `"unparsed"` with no survivors, which flows through.

So the robustness is total over the record states, nothing crashing the line: **unmeasured** (not measured this run), **deferred** (cert absent; or present but malformed; or a modulo-mismatch; or the converge itself malformed — a null/`[]` `decision`, a null `function_basis`), **unparsed** (measured, cert present, converge well-formed but with no settled `decision.state`), or a parsed residual standing with its negative survivors.

**Pinned at write time.** None new. `_negative_survivor_entry` is a thin branch over the already-A1-pinned
`residual.residual` (an already-wired parser keeps its hand tests), and `negative_survivors_map` is impure
(reads payloads and files). Both hand-tested; no converge.

**Before adding the field:** grep the suite for any assertion on the line `result`'s / `line.json`'s
**top-level** key set (not the `completeness` sub-map). If one exists, update it to include
`negative_survivors`; otherwise confirm none does — do not assume (an unverified assumption of this kind broke
the earlier spec).

**Tests** (`tests/test_loop.py`, beside the completeness tests; `tests/fixtures/twosign/` and the
crafted-payload style of `tests/test_residual.py`).
- `_negative_survivor_entry` **directly** (pure, no filesystem), one case per branch: a two-sign converge + matching cert with a known `OUTPUT_` survivor → that survivor, its `verdict_class`, and a `witness` that is the fact mapping (or `None`); a positive-only converge (no `OUTPUT_`) → `survivors == []`, `standing` from the cert; `converge=None` → `{"standing": "unmeasured", "survivors": []}`; a converge with no / `null` `decision.state` **and a cert entry present for `key`** → `{"standing": "unparsed", "survivors": []}` (with the cert key ABSENT it is `deferred` by branch 2 — so the `unparsed` fixture must carry the cert key); `key` absent → `deferred`; a cert present with `modulo` disagreeing with `decision.state` (the `ValueError`), a cert present but malformed with no `modulo` (the `KeyError`), and a structurally malformed converge — a present-but-null `decision`, a `decision: []`, or a null `function_basis` (the `AttributeError`/`TypeError`) → **all** `deferred`, no exception escapes.
- `negative_survivors_map` with **two functions in two distinct `measured` folders**, to prove the per-round read a pure-helper test cannot: give one function its real cert in its own folder AND a *decoy* cert in the OTHER folder (same `modulo`, a different `standing`) → assert each entry's `standing` and survivors come from its OWN folder. Give one function **two `step_NN_converge.txt` steps** → assert the LAST is used. `contract_verdict(final) != "ok"` → `{}`.
- A persisted round-trip: with a non-null witness, assert `json.loads(json.dumps(entry)) == entry` (the fact's lists are lists, never tuples, so the round trip holds); and extend an `execute_line` test (e.g. the one that reads `result["completeness"]`) to assert `result["negative_survivors"]` is present and carries the field — pinning that the write path reaches the assignment. Also assert the **escalated early-return** path (`line.py:1290`) yields `result["negative_survivors"] == {}` (the field present and empty on that path).
- The existing `completeness` / `completeness_map` tests (`test_loop.py`) pass **unchanged**.

**Done when.** `line.json` carries a `negative_survivors` map with each function's μ⁻ survivor set
(negative-polarity, each with `verdict_class` and `witness`), read from that function's own round folder's
converge and cert, degrading to `unmeasured`/`unparsed`/`deferred` without ever crashing the line; `completeness`
and `COMPLETENESS_KEYS` and their tests are untouched; the targeted suite is green and the full suite shows no
new failures (strictly additive — one new top-level field).

### B3 — raise the μ⁻ survivors as questions (the triage, in the existing ask/answer flow)

**What's true (grounded 2026-12-27; ruling 2026-12-27).** From the user's view Uroboros asks questions and the
person answers with `uroboros answer`. The line already writes `questions.json` (`answer.questions`,
`line.py:1890`) when `open_questions` is non-zero — `_asks` (one per `intent:not_entailed` handback) and
`_confirms` (judge-proposed derived tests), each `{id, kind, function, call, observed, …}`; `TAKES` is the
answer vocabulary; `apply_answers` applies. The μ⁻ triage (NS Def. 12.1) is the *same thing*: a surviving μ⁻
mutant the person must settle is a question. **B3 raises it; B4 applies the answer.** The capability is usable
only once B4 lands (B3 alone raises questions `apply_answers` does not yet handle) — build B3 then B4 before
declaring the loop closed.

**Goal.** Raise each *dispositionable* μ⁻ survivor (from B2's `negative_survivors`) as a `fence` question in the
existing `questions.json`, so the person settles it in the same `uroboros answer` step. B3 only emits questions;
it changes no contract (B4 applies).

**Prerequisite amendment to B2.** `_negative_survivor_entry` (`line.py`) carries `{mutant_id, verdict_class,
witness}`; add **`meaning`** (a string) — the perturbation's human-readable description for the person. Source
it exactly as `witness` is: from the `payload["survivor_report"]["verdicts"]` entry whose `mutant_id` matches
the survivor, take its `diff_summary` ("returns empty on non-empty input", "ignores the input", …). When no
verdict entry matches the id, or it has no usable `diff_summary`, `meaning` is `""` — a state-list id the report
does not describe is possible; do not crash. (A `killable` survivor already takes its `witness` from that same
matched entry, or `None`; `meaning` is read the same way.) [Confirm against `residual`/the real `survivor_report`
exactly how the verdict is matched; + a test that two survivors with distinct `diff_summary`s each get their own
`meaning`, so a wrong match fails.]

**Files.** `uroboros/harness/answer.py` (a new `_fences` emitter; the `questions` signature; `_questions_ok`
accepts `kind == "fence"`); `uroboros/harness/line.py` (the B2 amendment; thread `negative_survivors` into
`answer.questions`; extend the `questions.json` trigger). B4 adds the `fence` answer kinds to `TAKES` and the
apply.

**Behavior.**
- `_fences(qualname, entry)` in `answer.py`: from the function's `negative_survivors` entry, one question per
  survivor with `verdict_class in {"candidate_equivalent", "killable"}` (the crash/history/unclassified classes
  are A4's instrument-gap regions, not the person's call — no question). Shape, matching the existing questions
  but **with no `coverage` and no `call`**: `{"id", "kind": "fence", "function": qualname, "mutant_id",
  "verdict_class", "meaning", "witness": <fact | None>}`.
- `questions(contract, contract_path, junctions, negative_survivors=None)` — a new last parameter, default
  `None` for back-compat. **Leave the existing per-function asks+confirms gathering and its descending-`coverage`
  stable sort unchanged;** then append the fence questions **after** all asks/confirms, in contract call order
  then survivor-list order, and number the whole `q0..` last. Fences are deliberately NOT part of the coverage
  sort — they carry no `coverage`, so entering them would `KeyError`; appending after it also preserves existing
  question IDs for the same asks/confirms inputs. A function with only fences still appears.
- `_questions_ok` (`answer.py:329`) today requires `TAKES` membership, a string `call`, and a dict `derived` for
  every non-`ask` kind — all of which a `fence` lacks. Add a **`fence` branch**: keep the shared id and
  contract-function checks; require `mutant_id`/`verdict_class`/`meaning` to be strings and `witness` a
  witness fact or `None` (`_is_witness_fact`); `call` and `derived` are optional/absent. Because the validator then lets `apply_answers` reach
  a fence, `apply_answers`/`_apply` must return `("unanswered:<id>", contract)` at a `fence` **even when a reply
  is supplied** — B3 does not apply fences; B4 adds `TAKES["fence"]` and the real apply. (This is the clean
  raise/apply interim: a fence is well-formed and *deferred*, never a crash.)
- `line.py`: at the `questions.json` write (~`:1890`) pass `result["negative_survivors"]` to `answer.questions`;
  extend the trigger (~`:1887`, `if any(entry["open_questions"] …)`) with the **same eligibility rule** `_fences`
  uses — also fire when any function's `negative_survivors` holds a `candidate_equivalent`/`killable` survivor (a
  separate check, NOT added to `open_questions`, which feeds `completeness`).

**Pinned at write time.** None — `_fences`/`questions` build dicts over their inputs; the
dispositionable-survivor predicate is a thin filter over the already-A1-pinned `verdict_class`. Hand-tested.

**Tests** (`tests/test_answer.py` beside the existing question tests; the line test in `tests/test_loop.py`).
- A **two-function** `negative_survivors` with a `candidate_equivalent`, a `killable`, and a `crash_only` μ⁻ survivor → `questions(...)` emits a `fence` for each dispositionable survivor and **none** for the crash one; **assert the full question sequence and the `q0..` IDs**, including a function with only fences, and that the asks/confirms keep their coverage-sorted order and IDs *ahead of* the fences.
- A **B3-only apply** case: `apply_answers` given exactly one reply to a `fence` returns `("unanswered:<id>", contract)`, the contract unchanged.
- `_questions_ok` accepts well-formed `fence` questions and rejects a malformed one.
- The **B2 `meaning`** fixture: two verdicts with **distinct** `diff_summary`s → each survivor's `meaning` is its own (a wrong match fails); a survivor with no matching verdict → `meaning == ""`, no crash.
- The **line** test, from zero existing `open_questions` and an otherwise admission-ready result: a dispositionable μ⁻ survivor writes `questions.json` and selects the `questions` outcome; an instrument-gap-only list leaves the existing admission path reachable (the same eligibility rule governs emission and the write trigger).
- The existing question tests pass unchanged.

**Done when.** The line raises a `fence` question per dispositionable μ⁻ survivor in `questions.json` beside the
asks/confirms; B2's survivor entries carry `meaning`; the `fence` questions are well-formed; the existing
question tests pass unchanged. (B4 adds the `fence` answers and the apply; the ask→answer→settle capability is
usable then.) *Depends on:* B2.

### B4 — the re-confirmed write-back, closing the loop *(to be specced to the bar before dispatch)*

**Intent.** Extend `answer.apply_answers` (`answer.py:359` — the one confirmed, digest-pinned,
independence-guarded contract-change) with a new μ⁻-triage `kind` in the closed `uroboros.questions/1` /
`answers/1` vocabularies (`TAKES`): an `invalid`-triaged survivor becomes an authored `OUTPUT` fence written
into `intent_test` (where `_flat_scope` re-splits it to `must_never`), under the existing confirmer /
`digest_mismatch` / `premises:not_independent` guard. Add the `negative_measured` marker (policy_id +
function_basis + survivor count) on the node, threaded through `_reseat`/`_flat_scope`. Resolve the
finalize-before-run ordering with the **negative-pending** `finalize` state so `_function_verdict` /
`contract_verdict` admits a contract whose fences are authored (complete) **or** whose marker records μ⁻ ran
with no surviving fence (measured-empty, complete), refusing only a genuinely unmeasured / positive-less one
(the measured-empty-vs-not-run distinction, ruling 2026-12-26). This is the write-back that closes the loop.
*Depends on:* B3. *To ground before speccing:* the exact `apply_answers`/`_apply` extension point, the `TAKES`
vocabulary, and the `_reseat`/`_flat_scope` threading. Then spec to the bar.

## Status

The architecture is revised and verified against the papers; the staged chain above matches it.

**A1–A4 are built and merged** — the Stage-A measurement layer, each pure decision pinned two-sign:
- A1 (`2fe5571b`) `harness/residual.py` — the typed `TwoSignResidual`, 13 tests.
- A2 (`d3341a18`) `harness/sigma.py::reading` — the gated σ̂ with the `UNPROVEN` channel beside it, 10 tests.
- A3 (`559b6067`) `harness/dof.py::classify` — the DOF ternary + resolution status, 14 tests.
- A4 (`9798d0ec`) `harness/regions.py::diagnose` — the SW region diagnosis + I-relative decomposition, 20 tests.

The pilot and these four calibrated the bar and the method: two-sign pins, `python -m Detective` (real exit
codes), main-checkout venv in worktrees, worktree-root first on `PYTHONPATH`, converge-the-decision-unwired,
and the **two-sign `--deadline 180`** (A4's `_region_of` needed it; the machine guard + `machine.md` +
`detective-protocol.md` were updated and synced). **Stage A is complete and section-gated at A1–A4** (full
fast suite: only the two known environmental failures, nothing new).

The "retire `teaching._never`" task (once A5, then B1) is **cancelled as a misreading** (grounding + Codex-Sol
consult, 2026-12-26): `_never` is not a faked channel collapse but a compiler of premise-*entailed* fences that
never runs a perturbation. ARCHITECTURE §3/§4/§8 are corrected. Stage B: **B1** is done (`4c1064d0`) — the compiler cleaned (two defects),
full-suite gate green (only the known `.detective` folio-fixture environmental failure, no new failures).
**B2** is done (`66ed9f13`): a new `line.json` field `negative_survivors` surfaces each function's μ⁻ survivor
set (the triage universe) via `residual`, through the pure `_negative_survivor_entry` helper, total over
malformed records, on every `line.json` path; `completeness` untouched; full-suite gate green (only the known
`.detective` folio environmental failure).

**B3** is done (`a04aeee7`): the line raises each dispositionable μ⁻ survivor (`candidate_equivalent`/`killable`)
as a `fence` question in the existing `questions.json`, beside the asks and confirms — the triage is questions in
the ask/answer flow, not a new surface. `_negative_survivor_entry` gained `meaning` (the matched verdict's
`diff_summary`); `apply_answers` returns `unanswered` for a fence (B4 applies it). Full-suite gate green (only the
known `.detective` folio failure). Next: **B4** — apply the `fence` answers (`forbidden` → author the fence,
`allowed` → `detective flag`), plus the measured-empty verdict and the negative-pending `finalize` — the
write-back that **closes the loop**. Open for B4: the `fence` `meaning` currently carries Detective's raw AST
`diff_summary` (no short description field exists in the engine output); decide the person-facing text before the
triage is used.

**Pending integration, not orphans (orphan-check, 2026-12-26):** `regions.diagnose`, `dof.classify`, and
`sigma.reading` are built and two-sign-pinned but have no non-test caller yet — B2 surfaces only the μ⁻
*survivors*; the σ̂ reading, the DOF ternary, and the region diagnosis are to be surfaced in the line's
reporting alongside `negative_survivors` (a B2-sibling, when the completeness/triage reporting matures).
Tracked here so they are not mistaken for dead code.
