# Slice 1 — the sign

First conceptual slice of the thesis refactor (`docs/THESIS_REFACTOR.md`). One concept — **the sign** — built
clean and complete, bottom-up across the three layers, then gated. A μ± distinction's *sign* is **polarity +
operator + scope**; today Wesker mints none as a field, so the layers above re-derive them from raw encodings.
The thesis says the lower layer mints the sign and the higher consumes it (shared-language ruling, 2026-12-27).
This slice makes that true for the **per-survivor** sign (the live decode), and it unblocks B4: the operator
arrives as a concept, so no `OUTPUT:return_none` parser is ever written in Uroboros.

**Terms pinned by the trace.** polarity ∈ {`positive`, `negative`}; `negative` iff the mutant's `category` is
`OUTPUT` (μ⁻). operator = the `MU_MINUS_CATALOG` key (`none`, `const`, `id`, …) for μ⁻; `""` for μ⁺. mode = the
raw sub-mode (`return_none`, `return_stale`, …); `""` for μ⁺. scope = the already-present `mutated_line` (no new
field). unknown stays unknown: a survivor with no carried sign reads `""`, never a guessed value.

**In scope:** the per-survivor sign on the verdict path (Wesker mutant → Detective `MutantVerdict` → Uroboros
`residual`/`line._meaning`/B2/B3/B4). **Not in scope:** `dof.classify`'s `d.startswith("OUTPUT_")` decode — it is
on the *universe dimensions*, a distinct carrier, and `dof` has **no production caller** (pending-integration,
BUILD.md A3); it moves to slice 2 with the obligation-set restructure. σ(R), three-valued completion, the SSL
cycle, loop collapse are later slices. Do not disturb "unknown is never zero" at any layer.

**Order (sequential, each gated before the next):** W → gate → D → gate → U → gate.

---

## Task W — Wesker mints the sign  (`~/tools/Wesker`)

**W1. `operator_of(mode: str) -> str`** — new pure total function in `Wesker/mu_minus.py` (beside
`MU_MINUS_CATALOG`, `:237`). Build the inverse of the catalog: for a bare mode (`return_none`) or a prefixed one
(`OUTPUT:return_none`), return the `key` of the catalog row whose `modes` tuple contains `OUTPUT:<mode>` (or the
mode as given), **preferring the row whose status is `"built"`** over any `"realized_by"`/`"partial"`/`"unsupported"`
row. Return `""` when no row contains it. (`return_const` is in `const` (built) and `0` (realized_by) → `const`;
`return_drop` → `drop` (the only built row); `return_plus_one`/`return_minus_one` → `±1`.) If a mode is in two
`built` rows, raise `ValueError` (a catalog bug). Pin it with hand tests: every catalog mode → its key; the two
mixed-status modes → the built key; an unknown string → `""`.

**W2. `Wesker/engine.py:186` `class Mutant`.**
- Add two dataclass fields, **appended last** (after `wrapper_factory`), additive-defaulted:
  `operator: str = ""` and `mode: str = ""`. (Positional-shift hazard: append last, never mid-list — the bug P1
  hit; all construction in W3 is keyword, but other sites may be positional.)
- Add a `polarity` **property** (not a field — a field would need every μ⁺ generator to set it, and `asdict` is
  not used on `Mutant`): `@property def polarity(self) -> str: return "negative" if self.category == MutationCategory.OUTPUT else "positive"`.

**W3. Set `operator`/`mode` in the two μ⁻ generators** (the `mode` loop variable is in scope at both `Mutant(...)`
constructions):
- `_generate_output_wrappers` (`:3720`), the `Mutant(...)` at `:3746`: add `operator=operator_of(mode), mode=mode`
  (the loop is `for mode in form_b_output_modes(...)`, `:3735`).
- `_generate_output_perturbations` (`:3810`), the `Mutant(...)` at `:3852`: add `operator=operator_of(mode), mode=mode`
  (the loop is `for mode, desc in _output_sub_modes(observed)`, `:3828`).
- The μ⁺ generators are **untouched**: their mutants get `operator="" `/`mode=""` by default and `polarity="positive"`
  from the property.

**W4. `isolated_mutant_node` (`:3772`).** Replace `mode = mutant.dimension.split(":")[1] if mutant.dimension.count(":") >= 2 else ""`
(`:3782`) with `mode = mutant.mode`.

**W5. Carry the sign onto the record.** The survivor/kill record dicts are built at every site that writes
`"mutated_line":` from a mutant/result. `grep -n '"mutated_line":' Wesker/engine.py` → `:882, :1111, :10162,
:10253, :10277, :10544`. At each, add, beside `"mutated_line"`, three keys from the **same source** the adjacent
`"mutated_line"`/`"dimension"` uses (`mutant.X`, `r.mutant.X`, or `r.get("X")`):
`"polarity": …polarity, "operator": …operator, "mode": …mode`. The reshaper `value_survivor_records` crash-survivor
literal (`:879-888`) reads them with `r.get(...)`; the `**r` spread (`:894`) carries them for true survivors
built at the sites above.

**W tests.** `operator_of` (W1). Each μ⁻ mutant and its survivor record carry `operator`/`mode` and `polarity ==
"negative"` (include a `greedy=False` OUTPUT case, where `dimension == ""` today — the sign must still be there). A
μ⁺ mutant: `polarity == "positive"`, `operator == ""`, `mode == ""`. `isolated_mutant_node` uses `mutant.mode`.
**Delete** the three `m.dimension.split(":")` parse assertions (Wesker `docs/CODE_MAP.md` §F3) and assert the
fields instead. **Gate:** Wesker's full suite.

---

## Task D — Detective carries the sign up, drops its decode  (`~/tools/Detective`)

Mirror the `dimension` change already landed at `0c5e390` (which added one field this exact way).

**D1. `Detective/equivalence.py` `class MutantVerdict` (`:2363`).** Add three fields, **appended last**,
additive-defaulted (asdict emits them, so they must be fields, not properties): `polarity: str = ""`,
`operator: str = ""`, `mode: str = ""`.

**D2. Populate them in `classify_survivor`/`classify_survivors`.** Exactly as `dimension` was: add
`polarity`/`operator`/`mode` keyword params (default `""`) to `classify_survivor` and `_history_verdict`, set them
on every `MutantVerdict(...)` construction, and pass them at the `classify_survivors` call site
(`engine.py:4033`) from the record: `polarity=rec.get("polarity") or ""`, `operator=rec.get("operator") or ""`,
`mode=rec.get("mode") or ""`. Pure passthrough — Detective derives nothing.

**D3. Drop the `dimension` decode.** `form_b_mode` has two callers, both passing `rec.get("dimension")`:
`engine.py:4040` and `engine.py:4237`. Change both to `rec.get("mode")`, and reduce `form_b_mode` from a
`dimension`-parse to a membership check on the mode (`mode if mode in <the Form-B modes> else ""`). Fix the stale
"a Form A dimension carries no line" docstring (Detective `docs/CODE_MAP.md` §(c).2; Wesker mints
`OUTPUT:{mode}:{lineno}` for return-site rewrites too).

**D4. Governance.** `operator`/`mode`/`polarity` are reflected-only (surfaced for Uroboros, consumed nowhere in
Detective): in `tests/test_field_consumption_intent.py` bump the deliberate count by 3 (to the number the test
reports) and add the rationale, as `dimension` did.

**D tests.** The verdict and its `asdict` `--json` carry `polarity`/`operator`/`mode` from a crafted Wesker
record; `form_b_mode` reads `mode`, no `dimension` parse remains; the governance count updated. **Delete** the
`dimension`-decode / `form_b_mode`-parse pins (`test_stale_history_intent`, `test_removal_reach_intent`, the
`form_b_mode` tests). **Gate:** Detective's full suite (it caught the positional-shift and the governance count
last time — run it whole).

---

## Task U — Uroboros consumes the sign, never decodes  (`~/tools/Uroboros`)

**U1. `uroboros/harness/residual.py`.**
- `Survivor` (`:47`) gains `operator: str` and `mode: str` (the full sign). Update the frozen-interface docstring
  (`:13`): polarity is read from the verdict, now "positive", "negative" **or ""** (an id with no verdict entry —
  honest, unknown sign); operator/mode are the verdict's.
- `residual()` (`:75`): for **every** survivor (not only `killable`), match its `mutant_id` to its
  `report["verdicts"]` entry (the lookup already written at `:95`) and read `polarity`/`operator`/`mode` (and the
  existing `witness`) from it; `""`/`None` when no entry matches. **Delete `_polarity` (`:64`)** and its two call
  sites (`:98`, `:100`) — polarity comes from the verdict, never the `OUTPUT_` prefix. (Confirm against a real
  payload whether `survivor_report.unclassified` ids have verdict entries; if they do, there is no `""` case — do
  not invent one.)

**U2. The meaning becomes the operator's description.**
- **Delete `line._meaning` (`line.py:1166`)** — the `diff_summary` proxy the ruling forbids.
- In `_negative_survivor_entry` (`line.py:1179`), the survivor dict's `"meaning"` (`:1200`) becomes
  `OUTPUT_OPERATORS.get(s.operator, "")` (import `OUTPUT_OPERATORS` from `contract`), and the dict also carries
  `"operator": s.operator`. `s.operator` is the Survivor's field from U1.

**U3.** B3's `fence` question and B4's apply read `operator` (an `OUTPUT_OPERATORS` key, so a valid fence-cover
operator) straight from the survivor entry. No `OUTPUT:return_none` parser is written anywhere.

**U tests.** A crafted payload whose ids carry **no** `OUTPUT_` prefix still yields the right `polarity`/`operator`
(V1's harm gone). `_negative_survivor_entry`'s `meaning` is `OUTPUT_OPERATORS[operator]`, not raw diff. **Delete**
the stale pins: `test_residual.py` `OUTPUT_`-prefix polarity assertions; `test_answer.py:223-237` `meaning:
"DIFF_K"` fixtures (rewrite to the operator-derived meaning); any `line._meaning` test. **Gate:** targeted
(`test_residual`, `test_answer`, `test_loop`) then the full suite at the slice boundary.

(`dof.classify`'s `OUTPUT_` decode is **not** touched here — it is unwired and its carrier is the universe
dimensions; it moves to slice 2.)

---

## Slice gate (lead)

`grep` finds no `startswith("OUTPUT` on the verdict path, no `dimension.split`, no `diff_summary`-as-meaning
outside the seam. The sign crosses as a concept minted once at Wesker and read above with no re-derivation.
"Unknown is never zero" is unchanged at each layer. Each project's full suite is green (the known environmental
`.detective` folio failure excepted). Then slice 2 (σ(R), selection, and `dof`'s universe-polarity).

## Amendment (2026-12-28): the unclassified sign carrier

Task U's guardrail check caught a real §3 injectivity violation: removing `residual._polarity` exposed that
**Detective never carried the sign for unclassified survivors**. `survivor_report.unclassified` is a list of
display-prose strings, and unclassified survivors get no verdict entry, so under U1 their `polarity` reads `""`
and `_negative_survivor_entry`'s `== "negative"` filter drops them (measured 3→0) — unknown-becoming-not-negative.
HEAD only kept them because `_polarity` decoded the `OUTPUT_` prefix off the prose, the decode we removed.

The handoff forbids reshaping the `unclassified` list: the prose entry is a **key** into `_blocked_cause_ids`
and `_write_refused_ids` (`engine.py:3997-4016`, indexed at the `SurvivorReport` build `:4399-4401`), and its
contents flow to `rewrite.py:949` and the `cli.py:11568` `--json` dict. Reshaping it would misroute three
consumers (§3). So the fix is a **parallel carrier**, mirroring the existing `blocked_causes`/`write_refused_records`
maps the semantic computer already keys on the unclassified entry:

- **Task D amendment:** `SurvivorReport.unclassified_signs: tuple[dict, ...] = ()`, built in `_classify_pool`
  (one `{mutant_id, polarity, operator, mode}` per unclassified survivor, from the record, at every `_unclassified`
  append site), constructed at `:4394` beside `blocked_causes=`. Reflected-only → governance 40→41. The prose list
  and every existing consumer are byte-for-byte untouched.
- **Task U residual:** reads the unclassified survivors' sign (and clean `mutant_id`, fixing the prose-as-id quirk)
  from `unclassified_signs`, so an unclassified μ⁻ survivor stays `negative`/`unclassified`. The guardrail holds;
  injectivity preserved; no consumer loses a distinction.

## Out-of-scope finding, deferred: the witness is read as its key names

While hardening the sign reads, the worker found a pre-existing bug that is NOT the sign and is NOT touched in this
slice. `residual` reads a killable survivor's witness as `tuple(entry["witness"])`. Real Detective killable witnesses
are **dicts** (`{args, original, mutant, original_value, mutant_value, state_pins}`), so `tuple(dict)` yields the
witness's **key names**, not the witness — measured on `counter.json` steps 3-4 for `ARITHMETIC_cbedb188`,
`STATE_d9cd29eb`, `STMT_d9cd29eb`. HEAD has always done this; the B2 record and the B3 fence question therefore carry
the key-name tuple, not the distinguishing input, for killable μ⁻ survivors from real runs. This impairs the fence
question (the person settles a μ⁻ survivor without seeing the real witness). Slice 1 leaves the witness exactly as
HEAD read it (no regression); the fix — carrying the witness faithfully (likely the dict, which changes
`Survivor.witness`'s type and ripples to B2/B3) — is a dedicated later slice, since what the person consumes for the
triage is slice-2/3 territory, not the sign.
