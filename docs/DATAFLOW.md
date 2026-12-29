# Uroboros dataflow

Made 2026-12-28 and refreshed 2026-12-29 at HEAD `1c7d9041` (slices 3 and 4), read-only against the code (nothing in `uroboros/` was changed). It makes "what Uroboros does and
what flows where" a fact traced with three tools, per `project-composition.md`:

- **Serena** `find_referencing_symbols` for the real reference graph (the file:line facts below).
- **aider-map** (PageRank symbol map) and an `ast` import-graph count for module reachability.
- **Apache Hamilton** for the DAG model: `docs/dataflow/uroboros_dataflow.py` (32 nodes; validated with
  `driver.Builder().with_modules(...).build()`), with `uroboros_dataflow.dot` and `.svg` beside it.

The Hamilton module is a *model of the wiring* (stub bodies; each node's `source` tag is the traced producer). It is
not the code, and a DAG cannot express the cross-round and cross-run loops (section f). The existing
`docs/CODE_MAP.md` records that Uroboros is not itself a Hamilton project; this models its core only.

## (a) The input to output pipeline

```
brief.txt
  -> semantics/* + harness/build.py        frame the brief (harness/brief.py is not on this path)
  -> premises.compile_premises, seat       contract form (premises, intent tests, open cells)
  -> confirmation / premises_review        CONFIRMED contract
  -> line.execute_line (line.py:1247)      per round, per open function, contract.play (contract.py:3771):
       sigma.measure (3933)                  sigma of the reference, through Detective converge --json
       budget.route (3937)                   call, or decompose (no call made)
       learning_questions.plan (3949)        finite-family selection (uses _cover) -> learning.json
       writer calls (call_payload, writer_*) the local model proposes code
       daemon.drive -> detective.run         Detective converge --json, certificates.json
       junction / residual                   records, survivors (line.py:1182, 1198), completeness (1137)
  -> execute_line tail (line.py:1893-1912)
       questions remain?  answer.questions -> RUN/questions.json     outcome "questions"
       else               admission.admit  -> checked source / Git commit
       always             RUN/line.json
```

The person then runs `uroboros answer` (`answer.answer_command`, answer.py:479; `apply_answers` 399) to write a revised
contract and re-runs `line`. That second turn is a manual cross-run edge. Entry points (`pyproject.toml:18`):
`uroboros` (contract.main), `uroboros-admission`, `uroboros-cassette`, plus the legacy `uroboros-crawl`/`-launch`.

## (b) The core dataflow as a Hamilton DAG

Externals (4): `brief_text`, `learning_budget`, `repair_memory` (prior-round ledger), `teacher_answers`.

| node | role | producer (file:symbol) |
|---|---|---|
| framed_brief, contract_form, confirmed_contract | stage | semantics/*, build.py; contract seat; confirmation.py |
| sigma_reference | value | sigma.py:249 `measure` (contract.py:3933) |
| route_decision | stage | budget.py:497 `route` |
| selection_plan | stage | learning_questions.py `plan` (contract.py:3949) |
| **sel_cover_sigma** | value | learning_questions.py:221 -> receiver_specification.py:176 `_cover` |
| judged_choice, learning_memory | stage/value | premises.decide_records; learning.retain |
| writer_reply | stage | contract.call_payload, writer_*.py |
| converge_payload, certificates | stage/value | detective.run `--json`; `_step_payloads` (contract.py:3612) |
| junction_records | stage | junction.py; play result (line.py:1487) |
| two_sign_residual, negative_survivors | stage/value | residual.py:102; line.py:1198 |
| completeness | value | line.py:1137 |
| **sel_coverage_proxy** | value | answer.py:67 `coverage` |
| teacher_questions | stage | answer.py:148 `questions` (sort at 169) |
| learning_json, questions_json, line_json, checked_code | output | contract.py:3895; line.py:1897; line.py:1912; admission |
| admission_receipt, revised_contract | stage | admission.admit; answer.apply_answers |
| pending_sigma_reading, pending_dof, pending_regions | pending | sigma.py:320 `reading` (via `_sigma_gate`:305); dof.classify; regions.diagnose |
| pending_flag_argv | pending | decisions.py:1594 `flag_argv` |

Hamilton's check of the model: terminals (no consumer) are exactly `checked_code`, `learning_json`, `line_json`,
`revised_contract` (the hand-off to the next run) and the four `pending_*` nodes. Nothing else dangles.

## (c) Orphans and unwired code

Counted with an `ast` import graph (importers per module) and confirmed with Serena.

- **Pending integration (built, no production consumer, tests only):** `dof.py` (BUILD.md A3), `regions.py` (A4),
  `sigma.reading` and `SigmaReading` (A2; only `tests/test_sigma_reading.py`). `residual.residual` is reached only
  through `line._negative_survivor_entry` (line.py:1182); the A2 to A4 consumers of the residual are the unwired part.
- **Legacy crawler, off the main path:** `cycle.py` (entry `uroboros-crawl`), `launch.py` (entry `uroboros-launch`),
  and the modules only `cycle.py` imports: `drive.py`, `nextstep.py`, `preflight.py`; `synth.py` is legacy too.
- **No production importer:** `harness/brief.py` is imported only by tests and `scripts/author_benchmark.py`. Its
  grammar was ported into `uroboros/semantics/` (the semantics modules cite it), so it is a superseded reader.
- **Not orphans despite zero importers:** `harness/cli.py` (entry), `__main__`, `interface_observer.py` (run as a
  sandboxed subprocess, `interface_build.py:115-132`), `learning_project.py` (reached by `uroboros learn`,
  contract.py:4396).
- **Single-importer chains are layered, not orphaned** (for example `taste_run` from `line`, `project_*` from
  `module_project`).

### Slice 3 and slice 4 state (2026-12-29, HEAD `1c7d9041`)

- **Slice 3, wired.** `sigma._count` (sigma.py:190) adds `:bounded_cover` to the ending when Detective's payload has
  `cover_exactness == "bounded"`; it is called from `_followed` (221, 227), reached by `measure` (257), which
  `contract.play` calls (contract.py:3934) for `budget.route` and `program_sigma`.
- **Slice 3, pending (A2, intended).** `sigma._sigma_gate(cover_standing, has_count, cover_exactness)` (305) reads
  `cover_exactness` (`full_matrix` only when exact, else `bounded_cover`). Its only caller is `sigma.reading` (320),
  whose only consumer is `tests/test_sigma_reading.py`. It stays pending until slice 3's U2 / A2 wiring.
- **Slice 4 (U1).** `line.completeness` (line.py:1096) carries `completion_state` (line.py:1066 keys, 1124 read) from
  the final converge payload: **report only**. No other module reads it. `admission.admit` gates on certificate
  `standing == "complete"` (admission.py:425). `completeness` reaches the outcome only through `open_questions` and the
  fences (line.py:1899: questions, else admit).
- **Retired.** The model-supplied `freedom` path is gone from the code (no `freedom` symbol in `uroboros/`;
  judgment offers carry supply / cannot_tell).
- **Orphan, kept.** `decisions.flag_argv` (decisions.py:1594) has no caller, in production or tests, since U1 removed its
  only user. Pending integration: slice 5's fence write-back (`answer.apply_answers` still returns `unanswered` for
  any fence, answer.py:456).

## (d) Key values, producers and consumers (Serena-traced)

| value | producer | consumers |
|---|---|---|
| `_cover` result (`standing`, `sigma`, `lower`, `upper`, `chosen_histories`) | receiver_specification.py:176 | `learning_questions._next_question` (221); `receiver_specification.measure` (358, 412) |
| the interface-route `measure` receipt | receiver_specification.measure (308) | interface_build (509, 525, 577, 757, 801), interface_budget:202, interface_calls:65, `checked_witness` in history_contrast:64 / interface_calls:34 / interface_build:212 |
| `learning_questions.plan` result | learning_questions.py (`plan`) | contract.play:3949 (writes `learning.json`); `project` (384, 390) via learning_project:105; experiments |
| `answer.coverage` | answer.py:67 | only `_asks` (107) and `_confirms` (127), both inside `answer.questions` |
| `answer.questions` | answer.py:148 | line.execute_line:1896 only (production) |
| `sigma.measure` | sigma.py:249 | contract.play:3933, feeding `budget.route` and the `program_sigma` handed to `call_payload` |
| `residual.residual` | residual.py:102 | line._negative_survivor_entry:1182, then `negative_survivors_map` and `answer.questions` fences |
| Detective converge payload | detective.run (`--json`), kept as `step_NN_converge.txt` | `contract._step_payloads` (3612) to `junction`, `residual`, `completeness_map`, `sigma._converged` |

## (e) The sigma(R) selection answer

**The claim is verified, with two corrections.**

1. **Where the exact minimum cover is computed:** `receiver_specification._cover` (receiver_specification.py:176): a
   greedy upper bound, then exhaustive smaller cardinalities within a `budget` of subsets (`20_000` from
   `learning_questions`). It returns `standing` `exact` (with `sigma`) or `bounded`, `lower`, `upper` and
   `chosen_histories`.
2. **Who consumes it.** Serena finds exactly two production callers.
   - `learning_questions._next_question` (learning_questions.py:221). Rows are unanswered calls and points are
     pairs of live candidate replies a call separates. The chosen call is the question, and a call is chosen only
     when the family is complete. When the family is not complete it falls back to the `observed_pair_count` ranking
     (`ranked[0]`). The result is recorded in the plan and reaches `RUN/round_*/learning.json` through
     `contract.play` (3949 then 3895). This is **wired**, but `line --learning-budget` defaults to 0
     (contract.py:4333), so under `line` it is off unless asked for; `build` defaults it to 2 (4353).
   - `receiver_specification.measure` (358, 412) for the class/interface route (`build --interface`), where it
     feeds `checked_witness` and the receipts above. That is a third selection use you did not name.
3. **The teacher-question ordering does not touch it.** `answer.py` imports only `contract`, `decisions`,
   `premises` and `residual._is_witness_fact`; it has no import of `receiver_specification` or `learning_questions`.
   Its order is `found.sort(key=lambda q: -q["coverage"])` (answer.py:169), where `coverage` is
   `max(1, number of pinned records at this call)` (answer.py:67) and is a recorded lower bound.
   Hamilton shows the same split: `sel_cover_sigma` is consumed only by `judged_choice` and `learning_json`;
   `sel_coverage_proxy` only by `teacher_questions`; `learning_json` has no `sel_coverage_proxy` ancestor.
   The one link is **indirect**: the plan shapes the writer's code, and that changes what Detective later finds
   (so `teacher_questions` has `sel_cover_sigma` as a transitive ancestor through `writer_reply`). No value from
   `_cover` is read by the question ordering.

**Two different selections, kept apart.** The `_cover` questions are asked of `premises.decide_records` (the
confirmed premises acting as the judge, `_ask`, learning_questions.py:226ff), over *candidate replies*. The
`questions.json` questions are asked of the *person*, over *Detective survivors at a call*. They share no value and
never meet.

**Whether the ordering could consume `_cover`, as the code stands.** `_cover(rows, points, eligible, budget)` needs
rows (a question to the set of distinctions its answer settles) over a point set. `answer.questions` has the
questions (one per distinct call) but not the rows. Each record at a call is decided by the same answer, so the
per-call sets are disjoint and the exact cover is every call (nothing to prune, only an order). A non-trivial cover
needs a distinction that one answer settles across calls, and the code cannot supply it today: the junction record's
`mutant_id` is usually empty (answer.py:73-75, Detective's pinned store leaves it so), and `negative_survivors`
carries witnesses but not a call-by-mutant kill matrix. `_cover` also returns a *set* of `chosen_histories`, not a
ranking, so an order would still need a tie-break (today: coverage, then call order). So the selection could consume
it only after a row builder exists; that is new work, not a rewiring.

## (f) SSL conversation: realized and claimed

**Realized.**
- Inside a run: the finite-family learning loop is real and tested (`plan`: apply retained constraints, partition
  live replies by observed outcome, choose a call by minimum cover, judge it, `learning.retain`, re-partition).
- Across a run: converge (Detective) to surface (`negative_survivors`, `completeness`) to ask (`questions.json`, with
  fences for the person to settle) to answer (`uroboros answer`) to a revised contract and a re-run `line`.

**Claimed but not realized (against `docs/THESIS_REFACTOR.md`).**
- The audit-on-withheld-cases step is absent (THESIS_REFACTOR.md:65).
- No in-process loop: `execute_line` writes `questions.json`, sets outcome `questions` and returns
  (line.py:1895-1900). Re-confirm and re-converge are two manual commands, so the conversation is a sequence of
  runs, not one loop.
- The sigma(R)-cost selection does not drive the teacher questions (section e); they use the immediate-coverage proxy.
- `sigma.reading`, `dof`, `regions` are unwired (section c), so the sigma-hat/unproven reading is not on the path.
- `line` defaults `--learning-budget 0`, so the one wired sigma selection is off by default on that route.
