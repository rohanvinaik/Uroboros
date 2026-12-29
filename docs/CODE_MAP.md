# Uroboros code map

A navigable map of `uroboros/` (the package; tests and scripts excluded), made 2026-12-27, read-only, against the
architecture ruled in `docs/rulings.md` ("The three projects are a stack bound by a shared language of values, not
shared code or versions", 2026-12-27). Nothing in the code was changed to make it.

**Size.** 122 Python files, 47,802 lines, 2,045 symbols (1,901 module-level, the rest nested), 1,964 functions and
methods of which 61 run over 60 lines, 21 over 100, 11 over 150. Plus `harness/calibration.json` and 6 cassette
directories (12 files) under `harness/cassettes/`.

**Reachability.** One full-suite run under `coverage` (4,893 passed, 2 failed, 3 skipped, 13 deselected, 12 min):
**90.3 % line coverage** (28,021 statements, 2,723 missing). The 2 failures are in `tests/test_capture_run.py`
(`test_interrupted_capture_and_interrupted_resume_stay_visible_and_resumable`,
`test_hand_assembled_archive_can_be_read_but_not_resumed`); I did not diagnose them, and cannot say whether coverage
tracing caused them. Coverage does not follow sandboxed subprocesses (Detective, `interface_observer`,
`junction_observer`'s helper), so those read lower than they run. Coverage tells whether a line ran under tests; it
does **not** tell whether production code calls it. For that I counted references by name across `uroboros/`
(Python `ast`, a floor: a name shared with another symbol hides an orphan) and confirmed the suspects with Serena
(`find_referencing_symbols`) and `grep`. `hamilton` does not apply (Uroboros is not a Hamilton dataflow project).

**Terminology trap.** Uroboros uses "cassette" for its own *model-operation cartridge* (`harness/cassette.py`,
`harness/cassettes/<id>/cassette.toml`: a declared prompt, typed slots and hand-back for one local-model call). That
is **not** the architecture's "cassette" (a Wesker/Detective edition that swaps beneath the layer above). This map
uses "cassette" only in the architecture's sense unless it says "cartridge".

**Two axes, kept apart.** *Reachability* (coverage, references) says whether code runs and who calls it. The
*thesis verdict* (KEEP / RE-DO / RETIRE, section (e)) says whether it instantiates the loop of the two papers
(Semantic Specification Learning; Significance Weighting), and never rests on the tests: a covered, reached module can
be wrong for the thesis, and a passing test can be the stale pin.

**Integration vocabulary** (from AGENTS.md): REACHED (production consumer and run under tests) ·
REACHABLE-UNEXERCISED (production entry exists, tests barely run it) · ORPHANED (no production consumer) ·
PENDING INTEGRATION (deliberately built, unwired, tracked in `docs/BUILD.md`).

---

## (a) Module map

Layers, top to bottom of the process: CLI → `line`/`contract` (the line) → `daemon`/`detective` (the one seam to
Detective) → model wire. `semantics/` is the brief reader. Importers = number of other production modules that
import the module.

### Entry points and CLI surfaces

| module | lines | symbols | cov % | importers | integration status (reachability) | thesis verdict | role in the SSL learning loop |
|---|---:|---:|---:|---:|---|---|---|
| `__init__.py` | 3 | 0 | 100 | 1 | REACHED | KEEP (high) | X infrastructure |
| `__main__.py` | 4 | 0 | 0 | 0 | REACHED (entry; `python -m uroboros`) — 0% under pytest: only run as a process | KEEP (high) | X infrastructure |
| `harness/__init__.py` | 6 | 0 | 100 | 74 | REACHED | KEEP (high) | X infrastructure |
| `harness/cli.py` | 225 | 10 | 66 | 0 | REACHED (entry `uroboros-cassette`; no importer by design) | KEEP (high) | X infrastructure |
| `harness/run_origin.py` | 169 | 10 | 89 | 1 | REACHED | KEEP (high) | X infrastructure |

### Legacy input-only crawler (`uroboros-crawl`, `uroboros-launch`)

| module | lines | symbols | cov % | importers | integration status (reachability) | thesis verdict | role in the SSL learning loop |
|---|---:|---:|---:|---:|---|---|---|
| `cycle.py` | 319 | 7 | 10 | 0 | REACHABLE-UNEXERCISED (legacy entry `uroboros-crawl`; 9.7% covered) | RETIRE (high) | superseded crawler |
| `drive.py` | 468 | 17 | 63 | 1 | REACHABLE-UNEXERCISED (legacy; consumed only by cycle.py) | RETIRE (high) | superseded crawler |
| `launch.py` | 127 | 4 | 34 | 0 | REACHABLE-UNEXERCISED (legacy entry `uroboros-launch`) | RETIRE (high) | superseded crawler |
| `nextstep.py` | 292 | 15 | 89 | 1 | REACHABLE (legacy; consumed only by cycle.py) — PARALLEL STRUCTURE, see V3 | RETIRE (high) | superseded crawler |
| `preflight.py` | 68 | 5 | 26 | 1 | REACHABLE-UNEXERCISED (legacy; consumed only by cycle.py) | RETIRE (high) | superseded crawler |
| `synth.py` | 322 | 11 | 56 | 2 | REACHABLE-UNEXERCISED (legacy) | RETIRE (high) | superseded crawler |

### Detective/Wesker seam: invoke, read back, decide

| module | lines | symbols | cov % | importers | integration status (reachability) | thesis verdict | role in the SSL learning loop |
|---|---:|---:|---:|---:|---|---|---|
| `harness/detective.py` | 436 | 19 | 86 | 18 | REACHED | RE-DO (high) | the seam to Detective |
| `harness/daemon.py` | 313 | 11 | 94 | 3 | REACHED | RE-DO (high) | S4 the judge seat |
| `harness/decisions.py` | 1742 | 75 | 90 | 16 | REACHED | KEEP (high) | S4/S1 seam by typed decision record |
| `harness/residual.py` | 112 | 5 | 100 | 4 | REACHED (line.negative_survivors) | KEEP (high) | M measurement of the space |
| `harness/dof.py` | 84 | 4 | 100 | 0 | PENDING INTEGRATION (no production caller; BUILD.md A3) | KEEP (high) | M measurement of the space |
| `harness/regions.py` | 102 | 4 | 100 | 0 | PENDING INTEGRATION (no production caller; BUILD.md A4) | KEEP (high) | M measurement of the space |
| `harness/sigma.py` | 331 | 16 | 96 | 1 | REACHED (`measure`) + PENDING INTEGRATION (`reading`, `SigmaReading`; BUILD.md A2) | KEEP (high) | M measurement of the space |
| `harness/taste.py` | 277 | 8 | 93 | 1 | REACHED | KEEP (medium) | S3/S5 consolidation and delivery |
| `harness/taste_run.py` | 438 | 17 | 85 | 1 | REACHED | KEEP (medium) | S3/S5 consolidation and delivery |
| `harness/observations.py` | 106 | 4 | 100 | 1 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/harvest.py` | 183 | 8 | 96 | 2 | REACHED | RETIRE (low) | training-data harvest of the line's verified pairs ('the same verified evidence trains it') |
| `harness/admission.py` | 558 | 23 | 87 | 3 | REACHED (entry `uroboros-admission`, and via build/line `--target`) | KEEP (medium) | S3/S5 consolidation and delivery |
| `harness/junction.py` | 624 | 27 | 92 | 2 | REACHED | KEEP (high) | S4 counterexample diagnosis |
| `harness/junction_observer.py` | 374 | 14 | 88 | 2 | REACHED | KEEP (high) | S4 counterexample diagnosis |

### The line and the contract (single-module build)

| module | lines | symbols | cov % | importers | integration status (reachability) | thesis verdict | role in the SSL learning loop |
|---|---:|---:|---:|---:|---|---|---|
| `harness/line.py` | 2039 | 69 | 94 | 4 | REACHED | RE-DO (high) | the SSL loop driver (converge -> residual -> ask -> re-confirm -> re-converge). The role is exactly the thesis; the module is wrong for it |
| `harness/contract.py` | 4577 | 165 | 92 | 45 | REACHED | RE-DO (high) | hub of contract schema, seat, fill, play and CLI; holds a static copy of Wesker's categories and the 38 operator keys, recounts operations() from the AST, and the Detective-payload readers |
| `harness/answer.py` | 497 | 26 | 95 | 2 | REACHED | KEEP (high) | S5 admit + replay / teacher channel |
| `harness/authoring.py` | 418 | 17 | 89 | 7 | REACHED | RE-DO (high) | the SSL loop driver (converge -> residual -> ask -> re-confirm -> re-converge). The role is exactly the thesis; the module is wrong for it |
| `harness/build.py` | 475 | 15 | 92 | 6 | REACHED | KEEP (medium) | S3/S5 consolidation and delivery |
| `harness/premises.py` | 1838 | 81 | 94 | 27 | REACHED | KEEP (high) | S3 rules / structural amplification |
| `harness/premises_review.py` | 74 | 5 | 100 | 2 | REACHED | KEEP (high) | S3 rules / structural amplification |
| `harness/teaching.py` | 1330 | 69 | 93 | 6 | REACHED | KEEP (high) | S3 rules / structural amplification |
| `harness/entail.py` | 536 | 35 | 100 | 3 | REACHED | KEEP (high) | S3 rules / structural amplification |
| `harness/archetypes.py` | 378 | 12 | 98 | 3 | REACHED | KEEP (medium) | S1 freeze / structure the space |
| `harness/design.py` | 455 | 18 | 85 | 2 | REACHED | KEEP (high) | S4 stage competing proposals |
| `harness/constraints.py` | 68 | 1 | 100 | 1 | REACHED | KEEP (high) | S4 keep the counterexample |
| `harness/confirmation.py` | 113 | 5 | 100 | 1 | REACHED | KEEP (high) | S3 rules / structural amplification |
| `harness/semantic_gate.py` | 317 | 14 | 88 | 1 | REACHED | KEEP (high) | S3 rules / structural amplification |
| `harness/scaffold_applicability.py` | 330 | 14 | 93 | 2 | REACHED | KEEP (medium) | S1 freeze / structure the space |
| `harness/operation_roles.py` | 265 | 16 | 96 | 2 | REACHED | KEEP (medium) | S1 freeze / structure the space |
| `harness/repair.py` | 160 | 9 | 99 | 29 | REACHED | KEEP (high) | S4 keep the counterexample |
| `harness/revision_evidence.py` | 134 | 5 | 96 | 3 | REACHED | KEEP (high) | S4 keep the counterexample |

### Model wire, cassettes (Uroboros's own model-operation cartridges) and budget

| module | lines | symbols | cov % | importers | integration status (reachability) | thesis verdict | role in the SSL learning loop |
|---|---:|---:|---:|---:|---|---|---|
| `harness/model.py` | 324 | 17 | 85 | 7 | REACHED | KEEP (high) | X infrastructure |
| `harness/cassette.py` | 215 | 13 | 99 | 7 | REACHED | KEEP (high) | X infrastructure |
| `harness/schema.py` | 295 | 9 | 90 | 2 | REACHED | KEEP (high) | X infrastructure |
| `harness/run.py` | 267 | 9 | 99 | 6 | REACHED | KEEP (high) | X infrastructure |
| `harness/local_calls.py` | 125 | 3 | 96 | 16 | REACHED | KEEP (high) | X infrastructure |
| `harness/budget.py` | 601 | 32 | 91 | 4 | REACHED | KEEP (high) | X infrastructure |
| `harness/_interface_calibration.py` | 670 | 0 | 100 | 1 | REACHED (generated data module read by interface_budget) | KEEP (medium) | W agent tail behind the replaceable model interface |

### Inquiry, writer repair and learning

| module | lines | symbols | cov % | importers | integration status (reachability) | thesis verdict | role in the SSL learning loop |
|---|---:|---:|---:|---:|---|---|---|
| `harness/inquiry.py` | 1333 | 32 | 91 | 9 | REACHED | RE-DO (medium) | S2 model-chosen experiments |
| `harness/inquiry_candidate.py` | 390 | 14 | 91 | 4 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/inquiry_definition.py` | 116 | 6 | 91 | 1 | REACHED | RETIRE (medium) | narrow expressibility rescue |
| `harness/inquiry_learning.py` | 192 | 11 | 93 | 1 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/inquiry_render.py` | 179 | 4 | 100 | 1 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/inquiry_schema.py` | 604 | 25 | 90 | 8 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/inquiry_slots.py` | 289 | 13 | 88 | 6 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/learning.py` | 499 | 25 | 90 | 13 | REACHED | KEEP (high) | S2 question selection by certificate cost |
| `harness/learning_inquiry.py` | 116 | 3 | 90 | 1 | REACHED | KEEP (high) | S2 question selection by certificate cost |
| `harness/learning_project.py` | 133 | 8 | 53 | 1 | REACHED (partly: 53%) | KEEP (high) | S2 question selection by certificate cost |
| `harness/learning_questions.py` | 404 | 16 | 91 | 3 | REACHED | KEEP (high) | S2 question selection by certificate cost |
| `harness/history_contrast.py` | 116 | 3 | 89 | 1 | REACHED | RETIRE (low) | advisory hints with no authority that resolve nothing in the admissible space (static-analysis findings, lexical edit locations, history contrasts, attribute-access advice). Not a step of the learning cycle |
| `harness/writer_expression.py` | 201 | 4 | 94 | 2 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/writer_intent.py` | 64 | 1 | 90 | 2 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/writer_repair.py` | 116 | 6 | 99 | 1 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/writer_source.py` | 439 | 17 | 89 | 4 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/source_diagnostics.py` | 203 | 5 | 90 | 1 | REACHED | RETIRE (low) | advisory hints with no authority that resolve nothing in the admissible space (static-analysis findings, lexical edit locations, history contrasts, attribute-access advice). Not a step of the learning cycle |
| `harness/test_repair_evidence.py` | 334 | 8 | 87 | 1 | REACHED | RETIRE (low) | advisory hints with no authority that resolve nothing in the admissible space (static-analysis findings, lexical edit locations, history contrasts, attribute-access advice). Not a step of the learning cycle |

### Class-interface (receiver) build

| module | lines | symbols | cov % | importers | integration status (reachability) | thesis verdict | role in the SSL learning loop |
|---|---:|---:|---:|---:|---|---|---|
| `harness/interface_budget.py` | 414 | 4 | 90 | 1 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/interface_build.py` | 900 | 24 | 88 | 2 | REACHED | RE-DO (high) | a parallel driver |
| `harness/interface_calls.py` | 164 | 3 | 96 | 1 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/interface_observer.py` | 240 | 21 | 45 | 0 | REACHED in a subprocess worker (45% — the tracer does not follow the sandboxed child) | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/interface_repair.py` | 95 | 4 | 95 | 1 | REACHED | RE-DO (medium) | repair-tail machinery that re-implements repair memory per domain (a receiver repair move, an interface repair renderer, a transition probe, a project behavior reviser and its inquiry) |
| `harness/interface_shape.py` | 479 | 26 | 94 | 4 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/interface_transition.py` | 366 | 12 | 86 | 1 | REACHED | RE-DO (medium) | repair-tail machinery that re-implements repair memory per domain (a receiver repair move, an interface repair renderer, a transition probe, a project behavior reviser and its inquiry) |
| `harness/method_construction.py` | 199 | 8 | 93 | 3 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/observer_bindings.py` | 224 | 12 | 92 | 5 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/receiver_changes.py` | 213 | 8 | 88 | 1 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/receiver_inquiry.py` | 335 | 20 | 89 | 1 | REACHED | KEEP (high) | S1/M for stateful code |
| `harness/receiver_output.py` | 49 | 1 | 96 | 2 | REACHED | KEEP (medium) | W agent tail behind the replaceable model interface |
| `harness/receiver_repair_move.py` | 343 | 15 | 85 | 2 | REACHED | RE-DO (medium) | repair-tail machinery that re-implements repair memory per domain (a receiver repair move, an interface repair renderer, a transition probe, a project behavior reviser and its inquiry) |
| `harness/receiver_specification.py` | 416 | 13 | 91 | 5 | REACHED | KEEP (high) | S1/M for stateful code |
| `harness/state_contract.py` | 501 | 23 | 94 | 3 | REACHED | KEEP (high) | S1/M for stateful code |
| `harness/state_proposal.py` | 214 | 11 | 90 | 1 | REACHED | KEEP (medium) | S1 propose + S4 independent adjudication |
| `harness/state_repair_guidance.py` | 233 | 8 | 90 | 1 | REACHED | RETIRE (low) | advisory hints with no authority that resolve nothing in the admissible space (static-analysis findings, lexical edit locations, history contrasts, attribute-access advice). Not a step of the learning cycle |

### Prose-project controller

| module | lines | symbols | cov % | importers | integration status (reachability) | thesis verdict | role in the SSL learning loop |
|---|---:|---:|---:|---:|---|---|---|
| `harness/project.py` | 805 | 41 | 88 | 4 | REACHED | RE-DO (high) | a parallel driver |
| `harness/module_project.py` | 580 | 20 | 88 | 1 | REACHED | RE-DO (high) | a parallel driver |
| `harness/module_layout.py` | 367 | 15 | 94 | 9 | REACHED | KEEP (medium) | S1 structure as signed requirements |
| `harness/project_admission.py` | 222 | 3 | 81 | 1 | REACHED | KEEP (medium) | S3/S5 consolidation and delivery |
| `harness/project_behavior.py` | 279 | 12 | 94 | 3 | REACHED | RE-DO (medium) | repair-tail machinery that re-implements repair memory per domain (a receiver repair move, an interface repair renderer, a transition probe, a project behavior reviser and its inquiry) |
| `harness/project_behavior_inquiry.py` | 256 | 12 | 95 | 3 | REACHED | RE-DO (medium) | repair-tail machinery that re-implements repair memory per domain (a receiver repair move, an interface repair renderer, a transition probe, a project behavior reviser and its inquiry) |
| `harness/project_behavior_repair.py` | 803 | 28 | 95 | 1 | REACHED | RE-DO (medium) | repair-tail machinery that re-implements repair memory per domain (a receiver repair move, an interface repair renderer, a transition probe, a project behavior reviser and its inquiry) |
| `harness/project_branch_experiment.py` | 82 | 5 | 100 | 1 | REACHED | RETIRE (medium) | narrow expressibility rescue |
| `harness/project_design_learning.py` | 362 | 19 | 91 | 1 | REACHED | KEEP (high) | S4 stage competing proposals |
| `harness/project_examples.py` | 156 | 5 | 87 | 1 | REACHED | KEEP (medium) | S3/S5 consolidation and delivery |
| `harness/project_expression.py` | 91 | 7 | 98 | 2 | REACHED | RETIRE (medium) | narrow expressibility rescue |
| `harness/project_formula.py` | 100 | 7 | 100 | 3 | REACHED | RETIRE (medium) | narrow expressibility rescue |
| `harness/project_fragment.py` | 154 | 11 | 85 | 1 | REACHED | RETIRE (medium) | narrow expressibility rescue |
| `harness/project_guard_construction.py` | 130 | 8 | 99 | 1 | REACHED | RETIRE (medium) | narrow expressibility rescue |
| `harness/project_integration.py` | 136 | 3 | 85 | 1 | REACHED | KEEP (medium) | S3/S5 consolidation and delivery |
| `harness/project_operand_form.py` | 78 | 5 | 100 | 1 | REACHED | RETIRE (medium) | narrow expressibility rescue |
| `harness/project_organization.py` | 221 | 13 | 100 | 2 | REACHED | KEEP (medium) | S1 structure as signed requirements |
| `harness/project_partition.py` | 326 | 17 | 94 | 2 | REACHED | KEEP (medium) | S1 structure as signed requirements |
| `harness/project_review.py` | 282 | 13 | 89 | 1 | REACHED | RE-DO (medium) | model-as-judge of intent |
| `harness/project_signature_repair.py` | 156 | 9 | 97 | 1 | REACHED | RETIRE (medium) | narrow expressibility rescue |
| `harness/project_translation.py` | 624 | 16 | 79 | 3 | REACHED (partly: 79%) | KEEP (medium) | S1 structure as signed requirements |

### Semantic platform (`semantics/`, GSE: the brief reader)

| module | lines | symbols | cov % | importers | integration status (reachability) | thesis verdict | role in the SSL learning loop |
|---|---:|---:|---:|---:|---|---|---|
| `harness/brief.py` | 1168 | 80 | 99 | 0 | TEST-ONLY (no production consumer; the parity oracle for `semantics/`, rulings.md:58 says to retire) | RETIRE (high) | the retired element-refactor reader; parity oracle only |
| `semantics/__init__.py` | 28 | 0 | 100 | 14 | REACHED | KEEP (high) | S1 freeze |
| `semantics/base.py` | 5 | 0 | 100 | 3 | REACHED | KEEP (high) | S1 freeze |
| `semantics/basis.py` | 278 | 13 | 99 | 2 | REACHED | KEEP (high) | S1 freeze |
| `semantics/claims.py` | 1209 | 68 | 96 | 3 | REACHED | KEEP (high) | S1 freeze |
| `semantics/comparison.py` | 71 | 9 | 95 | 5 | REACHED | KEEP (high) | S1 freeze |
| `semantics/emit.py` | 386 | 20 | 97 | 1 | REACHED | KEEP (high) | S1 freeze |
| `semantics/formal.py` | 228 | 14 | 92 | 7 | REACHED | KEEP (high) | S1 freeze |
| `semantics/interface.py` | 124 | 4 | 99 | 1 | REACHED | KEEP (high) | S1 freeze |
| `semantics/lexicon.py` | 290 | 15 | 98 | 4 | REACHED | KEEP (high) | S1 freeze |
| `semantics/membership.py` | 20 | 2 | 89 | 2 | REACHED | KEEP (high) | S1 freeze |
| `semantics/operators.py` | 336 | 24 | 68 | 1 | REACHED (partly: 68%) | KEEP (high) | S1 freeze |
| `semantics/parse.py` | 1694 | 107 | 97 | 3 | REACHED | KEEP (high) | S1 freeze |
| `semantics/predicates.py` | 220 | 21 | 99 | 10 | REACHED | KEEP (high) | S1 freeze |
| `semantics/read.py` | 103 | 5 | 97 | 6 | REACHED | KEEP (high) | S1 freeze |
| `semantics/tokens.py` | 135 | 7 | 100 | 3 | REACHED | KEEP (high) | S1 freeze |


### Where the weight is

`harness/contract.py` (4,577 lines, 165 symbols, 45 importers) is the hub: contract schema, seating, fill, play,
CLI dispatch (`main`, `_dispatch`) and the Detective-payload readers `_step_payloads`/`_sigma` all live in one module.
`line.py` (2,039) is the second: `execute_line` is 666 lines. `decisions.py` (1,742, 75 symbols) is the pure-decision
library and is the best-shaped large module: small, total, documented per-rule functions.

Longest functions (SICP check; each does several jobs): `line.execute_line` 666 · `interface_build.run` 416 ·
`contract.play` 346 · `inquiry.investigate` 335 · `interface_budget.plan` 280 · `daemon.drive` 231 ·
`project_translation.translate` 212 · `line.reissue` 210 · `line.run_line` 197 · `contract._dispatch` 185 ·
`project_admission.prepare` 172 · `interface_transition.investigate` 149 · `line.play` 148 · `admission.admit` 133 ·
`contract.main` 124 · `cycle.main` 115 (legacy).

### Fully unexecuted functions under the whole suite (62)

Legacy crawler (`cycle.process_function` 65 stmts, `cycle.main` 82, `synth.synthesize_inputs`, `preflight.*`,
`launch.*`, `drive.det/verify_engine/_git_dirty/_lint_count/_missing_import`) · `harness/learning_project.main/
_evidence/_residual_counts` · `harness/cli._cmd_list/_cmd_check` · `harness/model._post/list_models` ·
`harness/project_translation._joint_revision` (33 stmts) · `harness/interface_observer` unittest-result class
(subprocess) · `semantics/operators` connective helpers (`_implies`, `_defines`, `_otherwise`, `_conjoin`, `_disjoin`,
`_every`, `_no`, `_connective`, `_example`) · `harness/detective.archived_converge` · `harness/contract.grammar_verdict`,
`_pattern_names`, `_object_callable` · `harness/teaching._floats` · `harness/interface_build.attach` ·
`harness/project_admission._fail`.

### Orphan and pending-integration inventory

| symbol | evidence | class |
|---|---|---|
| `harness/regions.py` (whole: `Regions`, `diagnose`, `decomposition`, `_region_of`) | Serena: referenced only by `tests/test_regions.py`; BUILD.md "Pending integration" | PENDING INTEGRATION (A4) |
| `harness/dof.py` (`Dof`, `DofSplit`, `classify`, `_dof_class`) | no importer, tests only; BUILD.md | PENDING INTEGRATION (A3) |
| `sigma.reading`, `sigma.SigmaReading`, `sigma._sigma_gate` | no production caller; BUILD.md | PENDING INTEGRATION (A2) |
| `harness/brief.py` (1,168 lines, 80 symbols) | importers are `tests/test_brief.py`, `test_semantics_*`, `scripts/author_benchmark.py`; rulings.md:58 plans its retirement | TEST-ONLY parity oracle; a second reader parallel to `semantics/` |
| `contract.grammar_verdict` | 0 references anywhere (tests, scripts, prod), 0 lines run | ORPHANED, dead |
| `semantics/predicates.Obligation` | defined, listed in a field table, never constructed | ORPHANED (dead class) |
| `premises.decide_witness` | referenced by tests and `scripts/judge_benchmark.py` only | test/script-only; not in BUILD.md pending list |
| `teaching.intent_tests` | tests and `scripts/teaching_measure.py` only | test/script-only |
| `design.choice_form` | tests only (named in the module's frozen interface) | test-only |
| `model.temperature_policy` | tests only (its docstring calls it an "experiment override") | test-only |
| `harvest.collect` | tests only; `harvest_command` calls `_harvest` directly | test-only |
| `admission.clean`, `inquiry_schema.migrate`, `inquiry._repair_context`, `basis.vector`, `basis.similarity`, `claims.claim_key` | tests only | test-only; BUILD.md does not say "pending" for any |
| `detective.archived_converge` | 0 lines run; duplicates the parsing of `contract._step_payloads` | dead-or-unexercised duplicate |
| legacy crawler (`cycle`, `drive`, `launch`, `nextstep`, `preflight`, `synth`; 1,744 lines) | entry points in `pyproject.toml`; `docs/LEGACY_CRAWLER.md` | REACHABLE-UNEXERCISED, and the worst seam offender (V3) |
| `harness/junction_observer.typed_returns` | looks orphaned by name; it is called through `helper.typed_returns` inside a subprocess program string in `junction.py:396` | REACHED (not an orphan) |

Records to add to BUILD.md's "pending integration" paragraph if intended: the six test-only helpers above are
unrecorded; either wire them, mark them pending with their consumer, or delete.

---

## (b) The Detective seam

The seam, by consumption point. **VALUE** = a recorded fact in the shared vocabulary, read as it is. **CONCEPT** =
an interpretation the lower produced, consumed as an operation. **DECODED** = the field is a raw encoding and
Uroboros recovers a concept from it (the violation). **COUPLED** = Uroboros reaches into Detective's code, files or
private API, so a Rust/C++ edition could not stand beneath it.

### The sanctioned pattern (not a violation)

`decisions.wesker_categories(source)` (`decisions.py:1678`) reads Wesker's category vocabulary from the **text** of
`Wesker/engine.py` with `ast.parse` (never imports or runs it); `detective.wesker_categories` finds the file;
`contract.write_contract` calls it at call time (`contract.py:3544`). It is the one authoritative source for the
vocabulary, read, never copied. Classified: **sanctioned**. Caveat in V5: a static copy of the same table exists
beside it.

### Consumption points

| # | where | what is read | class |
|---|---|---|---|
| S1 | `detective.run` (`detective.py:288`) | runs `python -m Detective <verb> --json …` in a sandbox; reads stdout JSON, newest line of `.detective/ledger.jsonl`, `tests/detective/certificates.json`, `.detective/inputs.json` | CLI is the shared contract (fine); the three file paths and `PYTHONPATH`/`-m Detective` are Python-edition layout (COUPLED, mild) |
| S2 | `decisions.json_argv`, `two_sign_argv`, `daemon_argv`, `flag_argv`; `JSON_VERBS`, `TWO_SIGN_VERBS`, `_DETECTIVE_VERBS` | which verbs take `--json` / `--two-sign`; argv shape of `flag` | a copied table of Detective's CLI surface (duplicated vocabulary, mild) |
| S3 | `decisions.payload_decision` | `payload["verdict"]=="REFUSED"`, `payload["decision"]` record | CONCEPT (the typed decision record). Good |
| S4 | `decisions.detective_move` and the daemon loop (`daemon.drive`) | `decision.verb/code/route/step.kind/argv/plan/then/remedy`; `STEP_KINDS`, `SUPPLY_KINDS`, `TEST_KINDS` | CONCEPT: Uroboros follows Detective's DO THIS. This is the model seam |
| S5 | `decisions.pin_case` (`decisions.py:875`) | parses `original`/`mutant` outcome strings: `"<raised T: msg>"` prefix/suffix, splits type and message | **DECODED** (V2) |
| S6 | `decisions.ending_class` and `_CLEAN_ENDINGS`, `_WORLD_CODES`, `_UNTRUSTED_CODES`, `_LOAD_CODES` | maps `<verb>:<code>` to clean / world_wrong / untrusted / handed_back when exit code is 0 | a second copy of Detective's code taxonomy (duplicated vocabulary, V4) |
| S7 | `detective.outcome` | loads Detective's own `ledger.py` by file path and calls `outcome_disposition`; reads `entry["outcome"]` triples | CONCEPT consumed correctly (no copy), but through Python source import (COUPLED to the Python edition); ledger line layout read raw |
| S8 | `detective.samples` | `.detective/inputs.json` + `atomic_store.store_read_disposition` | same: concept from Detective, reached by loading its module |
| S9 | `detective.pins_integrity` | subprocess imports private `Detective.certify._content_digest_status`, `content_edited` | **COUPLED** to private API (V6) |
| S10 | `detective.place_certificates` | subprocess imports `Detective.certificates` (`record_certificate` via `inspect.signature`, private `_path`, `_load_all`, `DEFAULT_WRITE_DIR`) and `atomic_store.write_json_store`; **writes** Detective's certificate store | **COUPLED**, and Uroboros writes a lower layer's store (V6) |
| S11 | `residual.residual` (`residual.py:75`) | `decision.state` six list names, `survivor_report.verdicts[].mutant_id/witness`, `survivor_report.unclassified`, `function_basis.obligations.mutation_dims`, `policy_id`, certificate `modulo.candidate_equivalent/crash_class/standing` | mostly VALUES (good). `_polarity(mutant_id)` **DECODED** (V1). The certificate-vs-state equality check re-verifies Detective's own consistency (V4) |
| S12 | `dof.classify` (`dof.py:62`) | `function_basis.admitted[].origin == "intent"`, `.discharged.mutation_dims`; `d.startswith("OUTPUT_")` | polarity **DECODED** a second time (V1); the "which dimensions did intent kill" set is a re-walk of a value Detective could hand up (V4) |
| S13 | `regions._region_of`, `regions.diagnose` | verdict class → SW region; `payload["initial_survivors"]` | the mapping is Uroboros's own theory (SW nesting), so a legitimate higher-layer concept; keyed on class-name strings (mild) |
| S14 | `sigma.reading` | `cover_standing == "full_matrix"`, `minimal_test_count` | VALUES + Uroboros's own gate. Good |
| S15 | `sigma._message_only`, `_only_these_left` | plan `items[].original/mutant` (via `pin_case`), `line_complete`, `unclassified`, `state.killable` | judgement is Uroboros's own ("premises cannot tell"), but built on the S5 decode |
| S16 | `line._credits`, `_test_kind`, `completeness` (`line.py:1072-1140`) | `function_basis.admitted[].test/discharged.mutation_dims`, `decision.state`, `total_mutants`; classifies a test as authored/derived/detective by **file path and name** | VALUES, but a **second, different** classifier of test origin than S12's `origin == "intent"` (V4) |
| S17 | `line._meaning` (`line.py:1166`) | `survivor_report.verdicts[].diff_summary`, the raw AST diff text, shown to the person as the fence's meaning | **DECODED proxy**, the exact thing the 2026-12-27 ruling forbids ("a lossy proxy"). Tracked as open for B4 (V1) |
| S18 | `contract._step_payloads`, `_sigma`, `detective.archived_converge` | re-reads `step_NN_<verb>.txt` artifacts with `raw_decode`; picks `total_mutants/killed/minimal_test_count` | VALUES. Two parsers of the same artifact (V7) |
| S19 | `admission.py` (lines 59-79, 166, 420-425) | certificate `standing`, `function_digest`, typed-state `standing/facts/residual`; literal path `tests/detective/certificates.json` | CONCEPT (standing) + a Python-edition file path |
| S20 | `taste.regions`, `taste.next_move` | the `plan --json` envelope: `kind`, `funded`, `excluded`, `regions`, per-region `smells/gate/move/next_command` | CONCEPT. Its docstring: "no field is reconstructed from its prose". The best example in the package of the intended shape |
| S21 | `nextstep.derive_next_step` (legacy) | `survivor_report.verdicts[].killable/crash_only/witness/diff_summary`, `missing_lines`, `missing_line_guards`, `param_names` | **DECODED, a faithful port of Detective's `cli._derive_inputs`, `_boundary_hint`, `is_expressible`** (V3) |
| S22 | `drive._resolve_engine`, `det` (legacy) | its own engine ladder (`uv run --with detective-spec`, `.venv/bin/detective`, global) | a parallel to `detective.engine()` (V7) |
| S23 | `contract.operations`, `coverage_gaps` and static `WESKER` (`contract.py:260`) | walks the body AST to count nodes per Wesker category | re-derives "which categories apply to this body" that Detective's universe (`total_mutants`, `mutation_dims`) already states; table is a static copy (V4, V5) |

### Decode-a-raw-field-to-recover-a-concept: the confirmed cases

1. **μ⁻ polarity from an id prefix.** `residual._polarity` (`residual.py:64`) returns "negative" when
   `mutant_id.startswith("OUTPUT_")`; `dof.classify` (`dof.py:74`) repeats `d.startswith("OUTPUT_")` on dimension ids.
   Two copies of one decode. The recorded dimension for these mutants is `OUTPUT:<mode>:<line>` (Wesker
   `engine.py:3755`, `mu_minus.py`), so the encoding Uroboros tests for is the id scheme of the current Python
   edition, not a shared term. Detective now surfaces `dimension` per verdict (`Detective` commit `0c5e390`); that is a
   value, and neither `residual` nor `line` reads it yet.
2. **Outcome strings.** `pin_case` splits `"<raised T: msg>"` text.
3. **`diff_summary` as meaning.** `line._meaning` hands the person raw diff text.
4. **Legacy `nextstep`**: the entire module re-derives Detective's next-input concept.

### What is **not** decoded (correct today)

The decision record, step kinds, ledger disposition, certificate standing, plan envelope, `minimal_test_count`,
`cover_standing`. These cross as concepts or values.

---

## (c) Violations, ranked by cassette / shared-language harm

Rank = how badly a Detective/Wesker edition swap, or a change to the lower's encoding, would break or silently
mislead Uroboros.

**V1. Concepts re-derived from raw fields in the μ⁻ seam (highest: this is the seam the ruling is operationalising).**
`residual._polarity`, `dof.classify` (id-prefix `OUTPUT_`), `line._meaning` (`diff_summary` text). Harm: a Rust edition
that names μ⁻ dimensions differently, or emits no `OUTPUT_` ids, makes every μ⁻ survivor read as positive and the
`fence` questions (B3) silently vanish. Detective does not yet hand up the concept: it hands up `dimension` (a value)
but no `operator`/`sign`. The ruling says the lower surfaces the operator and Uroboros owns only the meaning
(`OUTPUT_OPERATORS[operator]`); the lower's side is half done, Uroboros's side is not started. Not yet present:
anything that parses `OUTPUT:return_none:<n>` (nothing in `uroboros/` mentions `return_none`), so the planned B4
decode can still be avoided if the lower hands up `operator` and `sign`.

**V2. Outcome-string decode (`pin_case`, S5, and `_message_only`, S15).** Uroboros learns "raised vs value, same type,
message added" by string-matching Detective's `repr` encoding. Harm: couples to Python `repr` and Detective's
`<raised …>` wrapper; another language's edition cannot supply it. The concept ("this mutant differs from the
original only in the exception message") belongs to Detective's classification.

**V3. Legacy `nextstep.py`: a parallel copy of a lower concept** (the module's own `DRIFT NOTE`: "if Detective changes
its derivation logic, this copy must be updated in lockstep"). 292 lines re-deriving witness / test / lines /
boundary / internal / author from the survivor report. It is the single clearest instance of "re-compute what the
lower owns" and of hard-wiring to its encoding. It is reachable only by `uroboros-crawl`, and `docs/LEGACY_CRAWLER.md`
and `THEORY_OF_THE_CASE…` already call the crawler older than the typed decision record. 9.7 % covered.

**V4. Values recomputed instead of consumed; duplicated classifiers.**
- test-origin classified two ways: `dof.classify` (`origin == "intent"`) and `line._test_kind` (file path plus derived
  function names); `dof.classify` and `line._credits` both walk `function_basis.admitted[].discharged.mutation_dims`.
- `ending_class` keeps a code→class table (S6) beside Detective's exit codes and `outcome_disposition`.
- `residual.residual` re-verifies certificate `modulo` against `decision.state` and raises on disagreement.
- `contract.operations` (S23) recounts categories from the AST.
- `_VERDICT_OF_STATE` / `_STATE_NAMES` in `residual.py` and `VERDICT_CLASSES` re-state the six state names; `regions`
  re-states them a third time in `_region_of`.

**V5. Duplicated vocabularies, no drift check.**
- `contract.WESKER` (`contract.py:260`, "at 9e5023c") is a static copy of Wesker's categories and visited nodes. It
  feeds the `covers` schema enum (`contract.py:1721,1724`), `operations`, and `coverage_gaps`. The live source read
  (`wesker_categories`) feeds only the contract writer's prompt. Two vocabularies in one package; the sanctioned
  pattern is bypassed in the four places that matter for validation. No test compares them (`grep` of `tests/`: `WESKER`
  appears only as a membership check).
- `contract.OUTPUT_OPERATORS` (38 keys with meanings) is the paper's operator family. The *meaning* column is
  Uroboros's by ruling; the *key set* is Wesker's vocabulary (Wesker `mu_minus.py` holds a `MuMinusOperator` registry),
  copied rather than read. The contract's own comment says only nine keys (twelve sub-modes) are built and measured,
  so the table already has two statuses in one list.
- `decisions` copies Detective's verbs, step kinds and code families (S2, S4, S6).

**V6. Coupling to Detective's private API and store layout (hard blocker for a non-Python cassette).**
`pins_integrity` imports `Detective.certify._content_digest_status`; `place_certificates` imports
`Detective.certificates._path/_load_all/DEFAULT_WRITE_DIR` and introspects `record_certificate`'s signature to decide
whether `modulo`/`floor` are supported. `detective._detective_module` loads `ledger.py` and `atomic_store.py` by path
(Python source, standard library only). `.detective/ledger.jsonl`, `.detective/inputs.json`,
`tests/detective/certificates.json` are read directly. None of these is a shared-language value; each is the Python
edition's implementation. A Rust Detective has no `certify.py` to import. The right shape is a CLI verb or `--json`
field from Detective for each (integrity, certificate placement, disposition).

**V7. Parallel structures.** Two engine resolvers (`detective.engine()` vs the legacy `drive._resolve_engine`); two
parsers of `step_NN_<verb>.txt` (`contract._step_payloads`, `detective.archived_converge`); two readers of a brief
(`harness/brief.py`, 1,168 lines, vs `semantics/`; the first is now a parity oracle only); two test-origin
classifiers (V4).

**V8. Non-SICP shape (fat, several-job functions).** `line.execute_line` (666), `interface_build.run` (416),
`contract.play` (346), `inquiry.investigate` (335), `interface_budget.plan` (280), `daemon.drive` (231, a closure
holding `execute`, `judged`, and the loop). `contract.py` holds the schema, the seat, the fill, the CLI, and the
Detective-payload readers in one 4,577-line file; the Detective readers (`_step_payloads`, `_sigma`) belong in the
seam modules. By contrast `decisions.py`, `residual.py`, `dof.py`, `regions.py`, `sigma.reading`, `taste.py` follow the
intended shape: small total pure functions with frozen interfaces.

**V9. Dead / orphaned / unrecorded-pending code.** See the inventory above: `grammar_verdict`, `Obligation`,
`archived_converge`, six test-only helpers not on the pending list, `brief.py`, and the legacy crawler.

---

## (d) Work needed: Uroboros's "new process"

Ordered. Items marked (lower) are changes the layer beneath must make first; Uroboros must not decode in the
meantime.

1. **Consume one concept for μ⁻ sign and operator.** (lower) Detective/Wesker hand up per verdict and per dimension
   an `operator` (`none`/`const`/`id`/…) and a `sign` (positive/negative), derived once at the source from Wesker's
   dimension. Uroboros then: delete `residual._polarity` and the `startswith` in `dof.classify`; read `sign`; replace
   `line._meaning`'s `diff_summary` with `OUTPUT_OPERATORS[operator]` (the derived view the ruling names). Do this
   before B4 so no `OUTPUT:return_none:<n>` parser is ever written. Pin with a test that feeds a payload whose ids
   carry no `OUTPUT_` prefix and checks the sign still comes through.
2. **Hand up, do not decode, outcome-string classes.** (lower) Detective names the case `pin_case` computes
   (`same_print`, `only_mutant_raises`, `same_type_mutant_message`, `pinnable`) in the plan item; Uroboros drops
   `pin_case`/`_raised` and `_message_only` reads the field.
3. **Retire the legacy crawler's `nextstep.py` (and with it the crawler), or rebuild it on the typed decision
   record.** Decide with Rohan: the typed-record route (`daemon.drive`) already supersedes it. If kept, delete the
   port and drive off `decision.step` as `daemon` does.
4. **Replace the static `WESKER` table.** Read categories once through `wesker_categories` (cached per run) wherever
   `WESKER` is used (`contract.py:1721, 1724, 2752, 2756, 2771`), or move those four uses to a seam function in
   `detective.py` that returns the vocabulary. Add a test that fails if two vocabularies exist. For
   `OUTPUT_OPERATORS`, keep the meanings (Uroboros's) and read the key set from Wesker's operator registry as
   vocabulary, mirroring `wesker_categories`.
5. **One classifier for test origin and one walk of `function_basis.admitted`.** Decide where it lives (the lower
   should hand up per-dimension "pinned by intent / characterization / none"); then `dof.classify`, `line._credits`
   and `line._test_kind` share it. Remove the second.
6. **Cut the private-API and file-layout couplings (V6).** (lower) CLI verbs or `--json` fields for pin-integrity
   status, certificate placement with `modulo`/`floor`, outcome disposition, inputs-store read state. Uroboros's
   `detective.py` then becomes: run a verb, read JSON. Remove `_detective_module`, `pins_integrity`'s embedded
   program, and `place_certificates`'s embedded program.
7. **Make `ending_class` read a lower-supplied class.** (lower) Detective names the class (`clean`, `world_wrong`,
   `untrusted`, `handed_back`) with its exit code and codes; delete `_CLEAN_ENDINGS`, `_WORLD_CODES`,
   `_UNTRUSTED_CODES`, `_LOAD_CODES`.
8. **Wire or retire the pending-integration set.** `regions.diagnose`, `dof.classify`, `sigma.reading` into the
   line's reporting beside `negative_survivors` (BUILD.md already says so), after item 1 and 5 so they wire to
   concepts, not to the decodes. Decide for each of the six test-only helpers and `grammar_verdict`, `Obligation`,
   `archived_converge`: wire, mark pending with a consumer in BUILD.md, or delete (after Serena reference check).
9. **Retire `harness/brief.py` once the parity suites no longer need it** (rulings.md:58); it is a second reader.
10. **Split the fat functions along the seam.** Move `_step_payloads`, `_sigma` out of `contract.py` into the seam
    layer; break `execute_line`, `daemon.drive`, `contract.play` into the small pure decisions plus a thin shell
    (the pattern `decisions.py` already uses), converging each pure decision with Detective as Rohan's protocol
    requires.
11. **Guard the language.** A single `tests/` check that no module under `uroboros/` other than the seam module
    contains `startswith("OUTPUT`, `"<raised`, `diff_summary`, or an import of a `Detective.` private name; and a
    drift check that every verdict/state/step-kind vocabulary Uroboros names is read from the lower or equal to it.
12. **Open question for Rohan (a spec gap, not decided here):** whether the certificate store is written by
    Uroboros at all (S10), or by Detective on request. The current design has the higher layer writing the lower's
    store.
13. **Delete the tests that pin wrong-per-thesis code** (section (e), tests table), after Rohan confirms the
    medium/low RETIRE verdicts. Do not use their green status as evidence the code is wanted.
14. **Build SSL step S5.** An audit on withheld cases, admit, and replay of the whole population is absent end to end.
    Learned rules (`learning.retain`), model confirmations and the B4 write-back each need it.
15. **Remove the three places UNKNOWN becomes ZERO** (the model-supplied `freedom` flag, removed in slice 4 Task U1; the fenceless-contract
    refusal; single-reading model confirmation), keeping the incomplete candidate with its open coordinates.
16. **Collapse four drivers to one loop** (`line`, `interface_build`, `project`, `module_project`); the space is a
    parameter.
17. **Choose questions by certificate cost, and re-flow after each answer**: reuse `learning_questions`' covering
    set for the line's `ask`/`confirm`/`fence` questions, and recompute after every committed answer (SW §5, §7b).

---

## (e) Thesis alignment: keep / re-do / retire against the two papers

**The measure is the actual thesis**, not the in-repo docs (which Rohan has said are stale):
*From semantic teaching to reusable lexical rules* (SSL; the GSE lexicon paper, §§1–5 and the mandatory joint-space
phase) and *Significance weighting* (SW, §§1–9). The in-repo `THESIS`/`ARCHITECTURE`/`BUILD` were used only for
what they say the code is. The earlier "unknown" verdicts on 71 modules came from reading those docs; this section
replaces them.

**The loop the papers describe, in the program domain.** A finite space of admissible readings (here: program
behaviors the tests and spec leave open) is resolved by teaching. A committed observation resolves its own
uncertainty and, through a learned rule (a signed, scoped implication with a recorded derivation), enables further
resolutions. The cycle: **S1** freeze the candidate, basis, facts and budget · **S2** choose an informative open
coordinate · **S3** search for a reusable relation · **S4** stage the proposal with its competitors, keep the
counterexample · **S5** audit on withheld cases, admit, replay the whole population, keep the incomplete candidate
until audited. Selection (SW §5–7): what must be distinguished; certificate cost σ(R), the query that drops the
minimum residual cost, **not** the most immediate coverage; budgeted access; never one uncalibrated score; κ
re-flows as rules are learned. "0" is substantive; **UNKNOWN is never ZERO**. σ_GSE = log₂|space| is, in the
program domain, σ(P,μ±) (the SSL paper says it is "distinct from the minimum distinguishing-test quantity σ(P,μ)"; the
three projects are that instantiation). Roles: Wesker generates μ±, Detective measures the space, Uroboros runs the
learning conversation. Added labels used below: **M** measurement of the space · **T** teacher/observation channel ·
**W** writer, the agent tail (candidate generation behind the replaceable model interface) · **X** infrastructure.

**Verdicts.** KEEP = instantiates the thesis (it may carry the listed fixes). RE-DO = plays a role the thesis calls
for, but the module is wrong for it. RETIRE = the thesis does not call for it. Confidence is stated per module in the
table. How I judged: module docstrings, signatures and the code around the seam, with the learning, project,
receiver and inquiry families read at docstring and selected-function level, **not line by line**. A "medium" or
"low" verdict is a reading to be confirmed; the RETIRE verdicts at medium or low confidence are Rohan's call.

| verdict | modules | lines |
|---|---:|---:|
| KEEP | 86 | 29,237 |
| RE-DO | 16 | 13,825 |
| RETIRE | 20 | 4,740 |

Of the 71 modules earlier called "unknown": **47 KEEP (14,686 lines), 11 RE-DO (6,042), 13 RETIRE (1,976)**.

### Where the code instantiates the thesis (strongest fits)

- **`semantics/basis.py`** is SSL's sign domain in code: `Value` is a non-empty subset of {−1, 0, +1}; `{0}` is
  asserted orthogonality, the full set is unknown, and an empty intersection is a conflict, "never a value".
  `claims.py` commits obligation / negated obligation / rule and keeps `abstained` and `unresolved` as hand-backs,
  "never obligations". UNKNOWN≠ZERO is built into the reader.
- **`learning.py` + `learning_questions.py` (+ `learning_inquiry`, `learning_project`)** are SSL steps S2–S3 over a
  finite family of candidate writer replies: a minimum covering set of questions (certificate cost, SW §5, not
  coverage), questions answered by the confirmed premises, resolved judgments retained as content-addressed rules
  freshly applied to each candidate, "unknown, conflicting, outside-domain and unavailable evidence eliminates
  nothing" (the unknown-is-not-zero rule), and `project()` re-applies the final ledger to every earlier unit
  (structural amplification across units).
- **`design.py` + `project_design_learning.py`** stage competing alternatives under unchanged parent intent and choose
  new questions by maximal outcome-pair separation (S4, S2).
- **`repair.py`, `revision_evidence.py`, `constraints.py`** keep the rejected candidate by identity so a revision
  faces the same evidence again (SSL S4, near word for word) and narrow a finite choice space without breaking
  correlations.
- **`state_contract.py`** leaves an absent expectation OPEN; **`receiver_specification.py`** is a σ by minimum set
  cover of point-rival kill columns, with its regime kept apart from the open-world σ ("σ values of different
  regimes are never compared"); **`teaching._never`** is the mechanizable μ⁻; **`junction`** decides Detective's
  witnesses against the confirmed premises, never a model; **`residual`/`dof`/`regions`/`sigma.reading`** read the
  σ(P,μ±) measurement.

### Thesis-fit findings (what the code does not do, or does against it)

1. **No audit on withheld cases, anywhere.** SSL S5 (audit new signs on withheld senses, admit, replay the whole
   population) has no counterpart: `grep -i "withheld\|held.out\|holdout" uroboros/` finds nothing. Learned rules are
   retained on one resolved observation; a model's reading is accepted without a withheld audit. This is the largest
   gap between the cycle and the code.
2. **UNKNOWN becomes ZERO in three places.** (a) `daemon.judged`: a model's "freedom" answer flagged mutants equivalent
   in Detective (`daemon.py:223`), no audit, no teacher (retired in slice 4 Task U1). (b) `contract_verdict`/`authoring.finalize` refuse a
   fenceless contract (`missing_negative`) where SSL keeps the incomplete candidate and its open coordinates. (c)
   `project_review` and the model-confirmation seats accept a model's single reading as the confirmation.
3. **The loop does not close and κ does not re-flow.** The contract freezes before converge; answers are applied in
   one batch (`answer.apply_answers`) and the next play starts fresh. SW §7b: κ must be recomputed after each
   learned rule.
4. **Question order is by immediate coverage.** `answer.questions` sorts asks and confirms by record count
   (`answer.py:168`, "κ… lower bound"), which SW §5's six-obligation example shows is not the cheapest-certificate
   query; `fence` questions are appended unordered. `learning_questions` already has the right criterion (minimum
   covering set); the line's questions should use it, against the σ(R) of the open fences.
5. **The model picks the questions in `inquiry`.** Five operations chosen by the model, budget counted in
   selections: SW says "never one uncalibrated score" and selection is by certificate cost and budgeted access.
6. **Four loops, not one.** `line.execute_line`, `interface_build.run`, `project.run` and `module_project.run` each own
   routing, repair and confirmation. The thesis has one learning cycle whose space varies. This is also the
   biggest SICP violation ("parallel structures").
7. **Competing proposals are staged in one place only** (`design`, `project_design_learning`). The line stages a single
   fill and a single contract revision; the "stage the proposal and competing rules over the population" step does
   not exist at the contract level.
8. **No budgeted-access measure.** Nothing computes what a learned shortcut makes reachable under a proof-cost
   budget (SW §6); `budget.py` routes the model by σ but does not value a rule by access gained.
9. **σ is measured, but the question loop does not consume it.** `residual`, `dof`, `regions` and `sigma.reading` are
   built and unwired; the two halves of the thesis (measure the space; choose the next question by its σ) meet only in
   `learning_questions`, on a different space (candidate replies, not program behaviors).

### Disposition of the 71 formerly-unknown modules

| family | modules | verdict | reason (SSL role) |
|---|---|---|---|
| bounded inquiry | `inquiry` | **RE-DO** | model-chosen experiments (finding 5); the executor is useful, the selection is wrong |
| | `inquiry_candidate`, `inquiry_slots`, `inquiry_schema`, `inquiry_render`, `inquiry_learning` | KEEP | W: turn an observed source into a checked proposal; feed rules |
| | `inquiry_definition` | RETIRE (low) | one bounded definition language (`len`, integer `+ - *`): a per-shape rescue |
| learning | `learning`, `learning_questions`, `learning_inquiry`, `learning_project` | KEEP | S2–S3 (above) |
| | `harvest` | RETIRE (low) | training-data harvest; not in either paper; keep only the calibration use, in `budget` |
| writer tail | `writer_intent`, `writer_expression`, `writer_source`, `writer_repair` | KEEP | W: confirmed premises → writer context; a fixed seat per kind of hole |
| | `history_contrast`, `source_diagnostics`, `test_repair_evidence`, `state_repair_guidance` | RETIRE (low) | advisory hints with no authority; they resolve nothing in the space |
| repair memory | `repair`, `revision_evidence`, `constraints`, `scaffold_applicability`, `operation_roles`, `archetypes`, `design` | KEEP | S1, S4 |
| receiver / class build | `state_contract`, `receiver_specification`, `receiver_inquiry`, `state_proposal` | KEEP | S1, M (interim σ until Detective covers methods) |
| | `interface_shape`, `interface_calls`, `interface_budget`, `_interface_calibration`, `interface_observer`, `method_construction`, `observer_bindings`, `receiver_changes`, `receiver_output` | KEEP | W/X for the class domain |
| | `interface_build` | **RE-DO** | the line's loop a second time (finding 6) |
| | `interface_repair`, `interface_transition`, `receiver_repair_move` | **RE-DO** | per-domain repair renderers; fold into repair memory |
| project controller | `project`, `module_project` | **RE-DO** | a third and fourth driver (finding 6) |
| | `project_review` | **RE-DO** | model-as-judge without audit (finding 2c) |
| | `project_behavior`, `project_behavior_repair`, `project_behavior_inquiry` | **RE-DO** | per-project repair paths; fold into the one loop |
| | `project_translation`, `project_organization`, `project_partition`, `module_layout`, `project_admission`, `project_integration`, `project_examples`, `project_design_learning` | KEEP | S1 (structure as signed MUST / MUST-NOT), S4, delivery |
| | `project_formula`, `project_fragment`, `project_guard_construction`, `project_operand_form`, `project_expression`, `project_branch_experiment`, `project_signature_repair` | RETIRE (medium) | per-shape expressibility decoders; the thesis stages a proposal with competitors and audits, it does not decode a shape at a time |
| infrastructure | `budget`, `build`, `admission`, `junction`, `junction_observer`, `observations` | KEEP | M, S4, S5 |

### Tests: wrong-per-thesis code takes its tests with it

Passing is not evidence the code is wanted. Under the rule "a test pinning wrong-per-thesis code is deleted":

| tests | what they pin | action |
|---|---|---|
| `tests/test_nextstep.py`, 14 `tests/detective/test_uroboros_nextstep*_synth.py` | the copy of Detective's derivation | **delete** with `nextstep.py` |
| `tests/test_uroboros.py`, 7 `…drive…_synth.py`, `…launch…_synth.py` | legacy crawler | **delete** |
| `tests/test_brief.py` (431) | the retired reader | **delete**; `test_semantics_parity.py`, `test_semantics_registers.py` lose their oracle and need rewriting against the semantic contract |
| `test_project_formula`, `_fragment`, `_guard_construction`, `_operand_form`, `_expression`, `_branch_experiment`, `_signature_repair`, `_hard_expressivity`, `_draft_expression`; `test_inquiry_definition`, `test_harvest`, `test_source_diagnostics`, `test_receiver_test_repair_evidence`, `test_state_repair_guidance` | the RETIRE modules above (2,027 lines) | **delete** if Rohan confirms the medium/low RETIRE verdicts |
| the freedom pins: `test_actual_play_logs_fresh_call_identities_and_binds_every_freedom` and `test_detective_refusal_keeps_provenance_and_does_not_resume` (`tests/test_judgment_provenance.py`), `test_a_freedom_flags_a_mutant_by_a_command_the_harness_builds_whole` (`tests/test_harness_phase_decisions.py`), the `freedom` reply text in `detective_replay.py` | the model-supplied freedom → flag path | **freedom pins deleted** in slice 4 Task U1 (UNKNOWN→ZERO, finding 2a); the files and their other tests are kept |
| `tests/test_harness.py:1362, 1365, 1433, 2047` | `missing_negative` refusal of a fenceless contract | **rewrite** when the incomplete candidate is kept (B4) |
| `tests/test_residual.py`, `test_dof.py`; `test_answer.py:223-237` | the `OUTPUT_` id-prefix as the sign; raw diff text as meaning | **rewrite** with ids that carry no prefix and a lower-supplied sign |
| `tests/test_teaching.py:318` | membership in the static `contract.WESKER` | **rewrite** |
| `tests/test_loop.py` (965) and the `test_interface_*`, `test_receiver_*`, `test_project_*`, `test_inquiry_*` suites for RE-DO modules | behaviour of the four drivers and the per-domain repair paths | **rewrite** onto the one loop |

Not stale: `test_learning*.py`, `test_state_contract`, `test_receiver_specification`, `test_premises`, `test_entail`,
`test_teaching`, `test_junction*`, `test_design*`, `test_repair_memory`, `test_taste*` and the `semantics` tests.

Fixtures under `tests/fixtures/` record one Python-edition payload shape (`OUTPUT_<hash>` ids, `diff_summary`); they
are evidence of that edition, not of the shared language.

