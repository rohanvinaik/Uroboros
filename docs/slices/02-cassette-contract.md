# Slice 2 — the cassette contract: the `survivor_report` seam is declared, not reflected

Bottom-up, sequential, gated. Task D (Detective declares and emits the contract) lands first; Task U (Uroboros
consumes the declared contract) builds on it. This slice was surfaced by the witness fix (rulings 2026-12-28): the
build is how we find thesis violations, and the correct seam design goes in now, not a hand-built patch. It supersedes
the earlier "slice 1.5 (witness only)" framing — the witness is fixed *as* the declared contract. The σ(R)/selection
slice moves after this one.

## Scope (2026-12-28): the foundational core lands; the exhaustive declaration defers to slice 6

Inserting this slice re-ordered the plan's σ(R) and later slices down by one (`THESIS_REFACTOR.md`). Building Task D
showed that genuinely *verifying* the declared seam needs the whole converge payload declared and the governance sweep
re-rooted (option (d)) — a large Detective-internal serialization-and-instrument refactor whose scope overlaps slice 6
(the σ-core cleanup). Rohan's ruling (2026-12-28): land only the **foundational core** here, defer the exhaustive part
to slice 6, so the thesis-measure slices come sooner.

- **Lands now (the core):** the witness crosses as the distinguishing fact (Task D's `witness_fact` and
  `_survivor_report_payload`, Task U's consumer); the `survivor_report` the measure crosses is a declared contract,
  emitted via an `asdict`-override of the `survivor_report` key at the converge emission.
- **Deferred to slice 6:** replacing `asdict(ConvergeResult)` with a declared payload for *every* converge field, and
  re-rooting the governance sweep to verify the declared seam. Until then the static sweep still counts
  `survivor_report`'s fields as reflected (because `asdict(result)` still runs and the override is a runtime replace),
  recorded as a dated caveat on the governance count — not silently. The now-unread-field disposition
  (`MutantVerdict.dimension`, `SurvivorReport.unarmed_harvest`, the dropped verdict fields) belongs to that deferred
  work.

So Task D below, where it says "both emission points" and the full contract, is read at the foundational scope: the
converge emission only, the `survivor_report` key declared via override; the audit path and the whole-payload
declaration are not part of this landing.

## Thesis basis

The three projects are a stack bound by a shared **language of values and concepts**, not shared code (rulings
2026-12-27). The seam between two layers is each project's epistemic channel
(`Detective/docs/theory/COMMUNICATING_DETERMINISM.md`): a project communicates what it is *supposed* to — the facts it
established and the concepts the higher layer consumes — and keeps its measurement *mechanism* to itself. §11 names the
open blind spot: **serialization by reflection (`asdict`) defeats the channel** — a reflected field crosses the seam
naming nothing, so the internal shape leaks and the consumer cannot distinguish value from mechanism.

The cassette contract is drawn by **purpose**, SICP-style (rulings 2026-12-28): "For something that is entirely a
detective-scoped concern, all the middle-stage output stays in Detective. For things that are relevant for the problem
space of Uroboros, they get added cleanly to the cassette contract." Uroboros's problem space is settling the intent
residual; what it needs for that crosses, declared; Detective's middle-stage mechanism stays home.

## The violation (traced, by the reference graph and the serialization code)

Detective emits the converge and audit `--json` by reflection:

- converge: `_emit_causes({**asdict(result), "decision": _decision_payload(decision)}, causes)` — `cli.py:12133`.
- audit: `_emit_json(asdict(result), status, causes)` — `cli.py:11291-11292`.
- both dump through `json.dumps(_with_exit(payload, code, causes), indent=2, default=str)` — `cli.py:8848`.

So `result.survivor_report` crosses as `asdict`. `decision` is already a **declared** payload (`_decision_payload`,
`cli.py:6076`) — it is the template this slice follows; only the `survivor_report` channel is reflected.

The `Witness` dataclass (`equivalence.py:1378-1409`) carries `args`, `original` (outcome repr), `mutant` (outcome
repr), and — marked **"carried, never rendered"**, `compare=False` — `original_value`, `mutant_value` (live
pin-soundness payloads) and `state_pins`. `asdict` reflects all of it; `default=str` turns the live values into string
reprs. So `survivor_report.verdicts[].witness` arrives at the seam as
`{args, original, mutant, original_value, mutant_value, state_pins}` — Detective's internal dataclass, live payloads
and all. Uroboros then `tuple(entry["witness"])`s that dict (`residual.py`), yielding its **key names**; the person
settling a fence sees `["args","original","mutant","original_value","mutant_value","state_pins"]`, never the fact.

The full consumer path (Uroboros, one production edge each, LSP-traced): `residual.residual` builds
`Survivor.witness` (keys) → `line._negative_survivor_entry:1188` `"witness": list(s.witness)` →
`line.negative_survivors_map:1216` → `line.execute_line:1874` `result["negative_survivors"]` →
`line.execute_line:1895` `answer.questions(..., result["negative_survivors"])` → `answer._fences:141`
`"witness": survivor["witness"]` → the fence question → `questions.json` (`execute_line:1896`). There is **no fence
renderer** (`answer.py` prints only codes and ids); the person reads the witness from `questions.json`, so the
deliverable is the *fact in the question dict*.

## The contract (membership, by purpose)

**Crosses — the declared `survivor_report` contract** (what Uroboros reads from `survivor_report`):

- `verdicts`: one per measured mutant, carrying `mutant_id`, `polarity`, `operator`, `mode` (the sign, slice 1),
  `killable`, and `witness` = **the distinguishing fact** `{args, original, mutant, state_pins}` (or `null`).
- `unclassified`: the unclassified survivor ids (read by `residual` and counted by σ).
- `unclassified_signs`: the sign-carrying unclassified survivors (slice 1 carrier), positionally aligned with
  `unclassified`.

Already clean, kept as-is (scalars/lists `asdict` emits with no reflection problem, consumed top-level by σ and
completeness): `policy_id`, `cover_standing`, `minimal_test_count`, `line_complete`, top-level `killable`,
`function_basis.obligations.mutation_dims`, and `decision` (declared via `_decision_payload`). This slice does not
re-declare those; it declares the one reflected channel, `survivor_report`.

**Stays in Detective — never crosses** (middle-stage mechanism, reflected into today's `--json` but consumed by no
Uroboros reader): the `Witness` live `original_value`/`mutant_value`; `crash_witness` (crash-only is not a fence
verdict); `diff_summary` (the mutation's raw AST edit — the person settles behaviour, not Detective's probe mechanism,
confirmed 2026-12-28); the kill matrix; blocked-cause and write-refused display prose; `detecting_test`,
`witness_in_suite`, `history` internals; the page/report.

## Task D — Detective declares and emits the `survivor_report` contract

All in `/Users/rohanvinaik/tools/Detective`, on `main`.

- **D1. The witness fact.** Add a declared serializer for a `Witness` → the fact dict
  `{"args": list(w.args), "original": w.original, "mutant": w.mutant, "state_pins": (list-of-[attr,repr] or null)}`.
  `original_value` and `mutant_value` are **not** emitted. A `crash-only` witness is not emitted here (crash-only does
  not reach the contract's fence path). Place it in `cli.py` beside `_decision_payload` (`:6076`), where Detective's
  declared `--json` payload serializers live; name it `witness_fact`.
- **D2. The survivor_report payload.** Add `_survivor_report_payload(report)` (template: `_decision_payload`,
  `cli.py:6076`) returning the declared contract dict: `verdicts` as a list of per-mutant dicts
  `{"mutant_id", "polarity", "operator", "mode", "killable", "witness": <fact or null>}` built from each
  `MutantVerdict` (fields at `equivalence.py:2361-2452`; `witness` via D1), plus `"unclassified"` and
  `"unclassified_signs"` carried through unchanged from the report. Emit no other `SurvivorReport` field (they are the
  Detective-internal set above).
- **D3. Use it at both emission points**, replacing the reflected `survivor_report` key:
  - converge `cli.py:12133`: `{**asdict(result), "survivor_report": _survivor_report_payload(result.survivor_report), "decision": _decision_payload(decision)}`.
  - audit `cli.py:11291-11292`: the same override on the audit payload.
  The override replaces the key `asdict(result)` produced; `default=str` already keeps the dump from raising, so no
  other change to `_emit_json`/`_emit_causes` is needed.
- **D4. Stale/anti-drift.** Any Detective test that asserts the reflected witness shape
  (`original_value`/`mutant_value` present, or the witness as the full `asdict`) is stale per the correct design and
  dies; add tests pinning the contract: the emitted `survivor_report.verdicts[].witness` is exactly
  `{args, original, mutant, state_pins}`, the live values are absent, and the sign fields and `unclassified_signs` are
  carried unchanged.

STOP AND REPORT if: a Detective consumer of its own `--json` (its page, a sibling tool) reads
`survivor_report.verdicts[].witness`'s live-value keys or the dropped `SurvivorReport` fields — that consumer must be
read before the field is dropped (the lead resolves the seam-vs-internal split for it); or if `result.survivor_report`
is not a single `SurvivorReport` at an emission point.

## Task U — Uroboros consumes the declared contract

All in `/Users/rohanvinaik/tools/Uroboros`, on `main`. Builds on Task D (the contract shape).

- **U1. `residual` reads the witness as the fact.** `Survivor.witness` changes from `tuple | None` to the fact —
  a `frozen` `WitnessFact(args: tuple, original: str, mutant: str, state_pins: tuple | None)` (new, beside `Survivor`
  in `residual.py`) or `None`. `residual` reads `entry["witness"]` as the declared fact dict and builds the
  `WitnessFact` (coercing `args` to a tuple, `state_pins` to a tuple-or-`None`), with **no `tuple()` of the dict**. The
  sign reads (`polarity`/`operator`/`mode` off the verdict, `unclassified_signs` positionally) are unchanged — the
  contract keeps those names. Keep the tolerant-read discipline (a missing/malformed `witness` reads `None`, never
  defers the function).
- **U2. B2 carries the fact.** `line._negative_survivor_entry:1188`: the survivor dict's `"witness"` is the fact as a
  JSON-ready mapping `{"args", "original", "mutant", "state_pins"}` (or `null`), not `list(s.witness)`.
- **U3. B3 carries the fact into the question.** `answer._fences:141` already copies `survivor["witness"]`; it now
  carries the fact mapping. The person reads it in `questions.json`: on input `args`, the original returns `original`
  and the forbidden mutant returns `mutant`. Update `_questions_ok`/`_question_ok` (`answer.py:359-367`) so a fence
  question's `witness` is validated as the fact mapping (or `null`), not "a list or None".
- **U4. Stale pins die.** Every test asserting the witness as the key-names list or `[-5,-1,-10]`-style
  args-only tuple (e.g. `test_loop.py:507-508`, `:636-637`, `:650-651`; `test_residual.py` witness assertions;
  `test_answer.py:244-245`) pins the superseded shape and is rewritten to the fact, or dies if it only existed to pin
  the proxy. Migrate the recorded/crafted fixtures' `survivor_report.verdicts[].witness` to the fact shape.

STOP AND REPORT if: a consumer of `Survivor.witness` or the B2/B3 `"witness"` other than the one production edge
traced above turns up (the LSP graph showed exactly one for `Survivor.witness`); or if a real fixture's witness cannot
be expressed as the fact (e.g. it carried only the live value) — that is a Task D gap, report it, do not invent.

## Slice gate (lead)

Bottom-up and sequential. Build and gate **Task D first**: full Detective suite green (adjudicate each break against
the thesis — a reflected-witness assertion is stale and dies; a genuine Detective-internal consumer of a dropped field
is a real finding), commit, push. Then **Task U**: full Uroboros suite as the lead gate, each break adjudicated
(a key-names-witness pin is stale; a real regression is fixed), commit, push. End-to-end check: a fresh converge with
a killable μ⁻ survivor yields, in `questions.json`, a fence whose `witness` is the distinguishing fact (input and the
two outcomes), not key-names. The pre-existing `test_capture_run` folio-resume failure (environment-coupled, not the
seam) is excepted. Then the σ(R)/selection slice.
