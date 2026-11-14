# Architecture

**Current operating map, 2026-11-14.** This map and the Authority and Execution sections below describe the current code. Numbered build entries preserve earlier plans and measurements; where an earlier proposal differs, its later owner decision and the current map govern. The latest closed donor probe and 18-cell comparison are recorded in [23l](#23l-usable-donors-and-the-second-transfer-comparison-closed); pending comparisons in earlier entries describe those earlier checkpoints.

| Entry or layer | Current production path and authority |
|---|---|
| `uroboros build` | `harness.build` frames free prose with a bounded local proposal and a separate review, or accepts a supplied frame. `authoring.draft` reads it through `uroboros.semantics.read`; a fresh local call compares each generated restatement with the original intent. `authoring.finalize` derives obligations and supported scaffolds, then runs the seat, contract verdict and authoring gate before construction. The installed command defaults to `project.run` with two bounded design calls; design budget zero preserves direct `line.execute_line`. |
| `uroboros line` | Starts from a contract. `contract.play` supplies typed cells to the local writer; Detective measures the rendered program over Wesker's regime. The line follows typed repair decisions, retains substantive diagnoses, and checks admission. The local receiver classifies ambiguous failures; exact premise deciders judge witnesses. |
| `uroboros project` | Durable single-module construction controller around the line. Typed decomposition hand-backs can select a different existing catalogue scaffold, preserve parent authority and rerun every function. Checkpoints bind sources, options and artifacts; resume retains spent calls and prior evidence. [Controller scope](PROJECT_CONTROLLER.md) excludes helper synthesis, translation revision and multi-module graph construction. |
| Self-directed inquiry | When enabled, the local model chooses hypotheses and bounded compiler/runtime experiments through `inquiry.investigate`. The line carries observations and still-proposed hypotheses into generation. A successfully compiled or returned matching whole-body experiment can supply a deterministic AST proposal, checked against learning constraints before ordinary play and admission. Compilation supplies syntax evidence only. Compiler/runtime outcomes describe the experiment; they do not decide intent. |
| Reusable learning | `learning_questions.plan` measures bounded whole-reply alternatives and selects distinguishing input points. `learning.check` observes each candidate and asks the destination's confirmed premises. The line retains resolved junction records; `learning_inquiry.harvest` can retain a completed experiment's identifiable literal target call after the same premise check. Unknown evidence excludes nothing. |
| `uroboros learn` | Reads an explicit manifest, shares the validated ledger across units, and reapplies the final constraints to earlier units. Question allocation is deterministic by unit/function under one budget; pair separation ranks questions within each function. It writes the ledger and detailed evidence, and prints a compact receipt. Ordinary line/build runs can restore that ledger. |
| Optional taste | After baseline admission, `taste_run` consumes Detective's CLI records. A separate local call chooses leave/proceed where needed. A bounded rewrite must preserve behavior, certify its new definition and satisfy the measured improvement gate before replacing the baseline. |

The local model is the autonomous decision-maker in these bounded roles: framing, independent restatement review, code generation, ambiguous repair classification, inquiry selection, finite construction choice and optional taste choice. The person supplies intent; the workflow requires no human approval after the initial brief. The same model may serve different roles through different recorded calls. A writing call cannot confirm its own work. Missing meaning, dissent or unavailable evidence remains a named residual rather than an invented decision or successful delivery.

[The 2026-11-13 completion packet](BUILD_2026_11_13.md) records the compiler-to-candidate and controller gates, fixed-contract 4B inquiry comparison, same-task retained-learning tests, reply-budget repair and dated evidence package. It separates usable construction, constraint application, elimination and delivery; none is a substitute for the others.

**Current semantic integration gap.** The build's prose derivation uses the semantic platform, but the shared authoring gate still calls `premises._reading` → `harness.brief.read`. That cross-check compares finite rules only, skips relation-only premises, and skips a prose reading the legacy reader refuses. It does not compare semantic domains or relation references. A passing gate therefore does not establish agreement with every prose construct the platform supports. [SEMANTICS.md](SEMANTICS.md#how-a-reading-is-checked) records this remaining integration work; it is not repaired by the learning pass.

**17. Reusable learning and project propagation** was planned in [LEARNING_LAYER.md](LEARNING_LAYER.md) before implementation. Its production writer, inquiry-retention and explicit project consumers are now implemented. [The stage-17 packet](BUILD_LEARNING_2026_11_12.md) records public-entry transfer, live ledger consumption and the aggregate verification receipt; this map does not claim arbitrary-brief coverage or broader live-model competence.

[THESIS.md](THESIS.md) states the full design thesis, including Socratic self-directed inquiry, compiler and runtime grounding, constraint propagation, and optional SICP-inspired taste. [DESIGN_RECORD.md](DESIGN_RECORD.md) preserves the owner's clarifications and implementation consequences across sessions. [PROFESSIONAL_CODING.md](PROFESSIONAL_CODING.md) binds its implementation to the owner's engineering discipline. The inquiry build contract is frozen in [AUTONOMOUS_BUILD.md](AUTONOMOUS_BUILD.md) before implementation; its status must follow observed entry-point results.

The owner authorised an autonomous implementation pass with parallel builders on 2026-11-12. [AUTONOMOUS_BUILD.md](AUTONOMOUS_BUILD.md) freezes its scope, ownership, interfaces and end-to-end acceptance obligations before code is built. It connects the repair, taste and locally derived contract stages below while preserving existing in-progress work and every certificate qualification.

[BUILD_2026_11_12.md](BUILD_2026_11_12.md) is its integration packet. Read its recorded live outcomes and final verification receipt before treating a planned stage or an older measurement below as current capability.

Uroboros puts a checked contract between the person's intent and a local build driven by Detective over Wesker. The contract records the intended interfaces, dependencies and executable obligations, and the function's premises with their independent confirmation. It can fix AST structure and declare which values or subtrees remain open.

**Reading guide.** This document is the design and its build record, and it grew in stages:
- [Authority](#authority) and [Execution](#execution): who decides what, and the path a contract takes from seat to admission, as it runs today.
- [The design in the theory's terms](#the-design-in-the-theorys-terms): why it is shaped this way. Specification complexity is a teaching dimension, the teaching set needs a teacher, and a judge must be able to disagree with the writer.
- [The build](#the-build): items 1 to 10, the first stage (the junction, questions, routing, σ, the sandbox) and the second (premises, exact deciders, the authoring gate, scope and archetypes, the brief reader). Each stage has its pass brief, results and engineering packet.
- [The third stage](#the-third-stage-the-contract-written-locally): items 11 to 14, the contract written by the local model, deterministically wherever the brief allows. Item 11 is GSE for code, the semantic platform, described in full in [SEMANTICS.md](SEMANTICS.md).

[CODING.md](CODING.md) is the runbook for turning a brief into a run, and the record of every trial. The [README](../README.md) is the outside view.

**Document ownership.** THESIS owns the conceptual account; DESIGN_RECORD owns the owner's decisions and corrections; this document owns the current architecture, next pass and historical build index. AUTONOMOUS_BUILD and LEARNING_LAYER are versioned stage-interface contracts, PROFESSIONAL_CODING applies the external process, and CODING/CONFIRMING are command runbooks. BUILD and LANDING packets preserve historical evidence and link computed receipts; they are not parallel sources of current status. Keep their links stable rather than copying their measurements into every document. Current state comes from the applicable command/receipt, with its source and environment identity.

## Completion pass: measurement and autonomous redesign

Planned after the seven-mechanism landing, before new production mechanisms. The owner supplied a second-reader review and reaffirmed the full [professional engineering process](PROFESSIONAL_CODING.md). The SSL/Socratic thesis is the instrument; source paths, frozen local-model runs and project deliveries are the specimens. Review suggestions become implementation premises only after their source claims are checked. No new human approval gate is introduced.

| Pass field | Contract |
|---|---|
| Objective | Complete the path from an initial idea through autonomous design, construction, investigation, revision and a reproducible project delivery. |
| Protected behavior | Original intent, both signs of its obligations, typed equality distinctions, explicit unknowns, provenance, optional taste, admitted baselines and qualified certificates. |
| Permitted change | Previously authorized implementation on main, one mechanism per gated commit; preserve concurrent edits. The current phase freezes production code for capability measurement. |
| Workload | First, the prepared whole-body algorithm pilot; then a broader frozen task set and a small multi-module project that requires redesign. |
| Entry | Installed build/line/learn commands; the planned outer controller must call the line and consume its typed outcomes. |
| Environment | Record actual source, engine and configuration hashes, interpreter/packages, local-model digest, profile, sandbox and input identities for each campaign basis. |
| Gate | Existing ci_local.sh on the exact commit export, relevant behavior receipts, adversarial public-entry observations, and independent acceptance. Measurement work is serialized. |
| Unknowns | Inquiry benefit, useful cross-run transfer, live adaptive questions, local confirmation reliability, semantic coverage, design payoff and project completion. Each retains its own observation rather than one score. |

### 18. Freeze and run the capability measurement

The prepared three-task pilot uses run-length encoding, escaped-comma splitting and maximal uncovered half-open spans. These are whole-body construction problems, with no algorithm scaffold or supplied answer alternatives. Record public-build results first. A separately authored fixed-intent contract is an eligible coding-line fallback only after a semantic-reader refusal, never after confirmation dissent or another failure. Report that fallback as authored-contract evidence, not autonomous prose derivation. Its premises require an actual separate local confirmation; dissent or abstention stops that task.

Hold the repair render explicitly at `record`. Use the same model profile, writer ceiling 2, learning-question budget 0 and enabled optional taste in all arms. Compare fresh-memory baseline, inquiry budget 2, baseline-derived retained memory, and retained memory with inquiry. Baseline already includes automatic within-run learning; the contrast is prior resolved distinctions, not all learning off. Extra inquiry calls are extra compute. An empty derived ledger is `not_exposed`, not evidence against learning. Build baseline seeds only from its actual valid replies and mechanically resolved records; held-out acceptance supplies no prompts, questions or repairs. Run conditions in the recorded phase-major order and local calls sequentially.

Write the measures before the first model call:

| Observation | Operational definition and limit |
|---|---|
| Candidate progress | Distinct valid whole replies, exact repeats, parse/fill refusals and actual line transitions. A changed reply alone is not an improvement. |
| Resolved distinction | A fresh valid observation that the current substrate resolves; record its scope, witness and deciding operation. Separately record whether it excludes an actual candidate or reaches a later decision/request. Exposure is not a causal benefit claim. |
| Hypothesis revision | A new retained frame with a valid parent revision identity, changed construction or claim, and attached actual checks. Merely stating a different explanation is not a verified correction. |
| New follow-up | A different operation/source question following available evidence. Record repeats/reuse separately; novelty alone is not usefulness. |
| Selected useful question | Measured pair separation among actual live candidates, followed by the premise decision, surviving family and any exclusions. Unknown observations exclude nothing. |
| Transfer | Retained points applied to new actual candidates, with fresh destination judgments. Same-task cross-run reuse and cross-problem transfer are different observations. |
| Delivery | Typed line outcome, checked or placed admission, and independent held-out outcomes by input class. Missing code, wrong result, refusal, unavailable measurement and timeout stay distinct. |
| Cost | Every actual model call, available token/server-time counters, process wall and missing telemetry. One run per condition does not establish timing spread or a fixed-compute advantage. |

Temperature zero does not replace recording execution conditions or repeating a reliability measurement. The pilot diagnoses mechanisms; it does not estimate general competence. Before a broader competence claim, freeze a breadth campaign of eight to ten distinct tasks, preferring task diversity over additional prompt arms. Keep the 15a message-format experiment separate, or declare its interaction with inquiry and learning explicitly. Do not choose reported measures or omit failed tasks after seeing results.

### 19. Close integration gaps one cause at a time

The shared authored-contract semantic cross-check is already a documented gap. Route it through the semantic platform and preserve distinct agreement, disagreement and unsupported-comparison outcomes. Broaden authoring from supported definitions to collection/procedural obligations through declared typed construction choices, with tests for each added register and scaffold. Measurement refusals must remain refusals.

Reproduce the review's other reported issues before changing them: the check command's unconfirmed-premise exit, unmeasured versus failed calibration outcomes, model-equivalence attribution and contradictory derived tests, and declared decision/consumer coverage. Record each as its own observation and gated change when warranted. Preserve autonomous model judgments; an attributed model decision need not claim to be a mechanically checked proof. Every declared controller outcome must map to an executable next action or an explicitly justified terminal residual, and the tests must exercise those routes.

### 19a. Calibration observation boundary (implemented 2026-11-13)

A filled reply whose sibling prevented the module from reaching Detective has no behavioral fate. Its saved row retains `fill=filled`, `route=skipped`, the incomplete ending and token counts. The routing consumer now distinguishes `unmeasured` from `wrong`, alongside `correct`, `truncated` and `invalid`; only actual failure votes count toward decomposition. Historical profile rows without harvest fields retain their explicit correctness semantics. Token calibration and storage retain the original observations. The calibration CLI names nonzero unmeasured/truncated counts.

Pass: preserve reply sizing, prior profile compatibility and real measured-failure routing while correcting this one distinction. Production path: `contract.play` → `_calibration_rows` → stored rows → `budget.route` → `_attempt_status` → `_decision` → call or decompose. Tests exercise partial plays, CLI harvest/merge, absent and malformed fates, boolean/integer distinctions, success, threshold, thinking and sigma-regime boundaries. This does not yet classify every tool/epistemic handback as a distinct behavioral standing. Behavior is intentionally CHANGED for unmeasured replies; runtime payoff is UNMEASURED. The exact-commit gate receipt is retained under `.detective/landing/gates/09-calibration-observation/`.

### 19b. Bounded list-building experiments (implemented 2026-11-13)

The frozen harder-brief pilot at `.detective/fresh-campaign/live-20261113-pilot-01/campaign.json` completed without a delivered module. Public semantic derivation refused all three briefs. The local model confirmed run-length encoding and escaped splitting; interval gaps stopped on confirmation dissent. Run-length writer replies failed scope checks; splitting exhausted both reply allowances. Inquiry selected four run-length executions, including one explicit hypothesis revision removing unsupported annotations, but all observations were refused (annotation shape, then direct list append). Both baseline ledgers were empty, so retained-memory arms were recorded `not_exposed`. This supplies no delivery or learning-benefit claim; taste never reached its post-admission pass.

The first observation repair admits direct `list.append` only in execute experiments. Its worker requires an exact builtin list, bounds arguments and resulting state, checks capacity before growth, preserves aliasing and the None return, and never grants general attribute lookup or method extraction. The prompt discloses that capability. Policy and worker identity change, so older-scope facts cannot silently carry forward. The rest of the runtime and expression grammar remain in force.

Pass: preserve the closed observer while allowing this measured list-building operation. Tests exercise real sandbox observations, null/incorrect receivers, arity errors, extracted/private/other attributes, aliasing, typed booleans/integers, nested receivers, zero/128/129 items and cyclic state. The exact previously refused model-authored source now returns its concrete run encoding in `.detective/fresh-campaign/append-source-replay-01/replay.json`. This is a deterministic source replay, not a new model success or project certification. Behavior is CHANGED within the declared grammar; cost benefit is UNMEASURED. Exact-commit gate: `.detective/landing/gates/10-inquiry-append/`.

### 19c. Autonomous judgment provenance (implemented 2026-11-13)

The judgment seat keeps its autonomous decision role. Every invocation receives a fresh recorded identity before the call, and retains its exact shown context and complete outcome. Freedom flags carry that identity and their reason as `model_judgment`; Detective retains its existing authority to accept or refuse the flag. The same model may fill and judge in separate calls. No human approval step or claimed mechanical equivalence proof is added.

The shown contract includes all derived intent-test records, stated premises, their current state and compiled restatement (or the exact compilation residual), alongside the authored obligations. This closes the missing-context path without replacing a compiler or exact witness result with a model answer.

Pass: preserve existing judgment dispatch and refusal behavior, expose the actual evidence and attribute each resulting action. Scripted play/daemon tests cover distinct actual call identities, failed transport, preflight refusal with no wire call, Detective refusal and complete derived/premise context. They establish wiring, not live judgment reliability. Exact-commit gate: `.detective/landing/gates/11-judgment-provenance-r2/`.

### 19d. Compiler experiment to ordinary candidate (implemented 2026-11-13)

The failed whole-body pilot exposed a second representation boundary: the model could express a plausible algorithm as Python, while its typed AST replies failed scope checks. `inquiry_candidate.select` now translates a current returned execute experiment into a proposal for a single whole-body hole. It verifies the exact target interface, refuses unsupported binding structures, renames only locals into unused permitted names, and uses ordinary fill validation. Original source, runtime/fact identity and the renaming map remain in the candidate receipt.

The production consumer is `line.reissue`: after inquiry and retention it checks the proposed body against retained learning constraints. A contradiction records a witnessed exclusion and returns to generation. Otherwise the next ordinary play consumes the filled contract, with Detective, the premise junction and admission intact. No writer call or telemetry is fabricated. Failed source-derived candidates enter the same repair memory, including their actual checking round. Unsupported forms keep the existing writer route.

Pass: a returned example is construction evidence only. Tests cover signature/default preservation, aliases, type-distinct candidate identities, stale or malformed knowledge, name capacity, unsupported source, wrong returned bodies, learning contradiction, ordinary admission refusal and rejection memory. The 34 source-conversion tests and four production-line tests use real bounded execution and scripted model/Detective boundaries; they establish wiring only. The exact-commit gate is `.detective/landing/gates/12-inquiry-candidate/`. Live benefit is still unmeasured at this change.

### 19e. Inquiry after representation exhaustion (implemented 2026-11-13)

Pass planned from the completed four-run follow-up, before production changes. Both escaped-splitting arms ended without a candidate after the writer exhausted its typed-AST reply allowance. The inquiry-enabled arm also recorded a transport fault and ordinary replay. Neither reached inquiry. An exhausted serialization budget supplies no behavioral counterexample.

The production path is installed `project` → `line.execute_line` → `contract.play`'s `reply_budget` hand-back → bounded `investigate` route → existing inquiry, retention, source-to-AST bridge and learning check → ordinary play and admission. With inquiry enabled, this event records `representation_incomplete`, not `code_wrong`. It preserves raw attempts and consumes the normal per-function ceiling. No parsed partial reply enters the behavioral exclusion memory. Existing warranted exclusions remain valid on their recorded basis.

Only a usable source-derived proposal resumes play. No candidate returns `refused:inquiry:no_candidate`; a fresh learned contradiction returns `refused:learning:contradicts`. Neither result silently retries the oversized AST writer. Inquiry zero retains immediate escalation. Parent intent, source grammar, exact observation scope, mutation regime and admission remain unchanged. This changes the remedy for a representation failure, not the authority that decides correctness.

Pass obligations: exercise the real double-truncation producer, actual compiler/runtime observation, successful bridging and ordinary admission, refusal at admission, no usable experiment, learned contradiction, zero inquiry, exhausted ceiling and subsequent ordinary history consumption. Scripted transport and engine boundaries establish wiring only. The gate runs `scripts/ci_local.sh` on the exact commit export; a separate fresh local-4B splitting attempt measures the changed live path. Behavior is CHANGED for reply exhaustion with positive inquiry; general resource payoff is UNMEASURED.


### 20. Close the project-design loop

The current production line escalates contract revision and decomposition. The next controller belongs in a separate project-level module that calls the line; it must not be added as another responsibility inside execute_line. Before moving existing orchestration, trace its nested state and consumers, specify stage interfaces, retain its behavior basis and verify the move. Function length locates a code-shape concern; it is not a measured runtime bottleneck or sufficient reason to refactor.

The controller owns a durable project state: original brief identity, current parent contracts, module/interface dependency graph, alternative design frames and revision ancestry, scoped evidence, unresolved obligations and completed deliveries. Model calls propose finite typed construction/decomposition choices. Compiler/runtime and Detective observations check those choices. The controller resumes affected units and revalidates their consumers when dependencies change.

Contract revision has two distinct routes. A decomposition preserves the parent contract, domain, effects and required/forbidden obligations as its authority; child contracts begin as conditional design proposals. A claimed translation error creates a proposed parent revision tied to the unchanged original brief and a fresh independent local review, plus the semantic and authoring checks applicable to that revision. Passing the present implementation never authorizes weakening its contract. Persist the old contract, exact changes, review and unresolved comparisons. The same local model may propose and review in distinct recorded calls.

Composed implementations must satisfy the retained parent obligations, current applicable behavior gates and project integration checks. Passing the parent's derived tests is necessary evidence; it does not by itself prove every proposed child premise or universal preservation. Report the exact mutation regime and residual. A smaller family of unresolved alternatives is progress even before a delivery is admitted.

The composition relation σ(A∘B) ≤ σ(A) + σ(B) + γ motivates inspecting interface obligations and specification independence. The current Detective γ-seam lens reports an interface-crossing proxy for the scale of a γ bound, explicitly not measured γ; its static plan price is generated mutant count, not measured σ or runtime cost. Keep those signals separate and attributed. Use admissible seams and the actual decompose/preservation gates where available. Do not label a sum of these proxies an exact σ+γ objective or allow a lower score to override behavior. Comparative pricing of richer proposed designs remains an explicit observing obligation.

The owner took the Detective implementation: [Detective #147 — measured composition costs for decomposition candidates](https://github.com/rohanvinaik/Detective/issues/147). Uroboros owns consuming the resulting typed evidence when available; it continues to label existing proxies explicitly and does not implement a competing γ estimator here.

The acceptance target for this stage is a fresh two- or three-module project, not postponed until a final breadth campaign. Its frozen brief requires parsing/validation, a core transformation and an executable interface. The run must encounter an observed construction/design failure, retain that evidence, revise a decomposition, rebuild affected units, pass parent and integration obligations, and resume from a saved checkpoint. No frontier/manual code or contract repair may enter that run. Record both a scripted transition test and a live 4B attempt; only the latter is capability evidence.

### 20a. Bounded construction controller (implemented 2026-11-13)

`project.run` now consumes the line's `decompose` outcome through `design.propose`, whose complete finite schema selects an existing catalogue construction. Only the target scaffold and open code cells change; the exact signature and all parent authority survive. Each proposal records an actual local call, revision ancestry and construction identity. The prompt exposes advisory state/effect/interface guidance without claiming a measured taste payoff or composition cost. A changed construction reruns the entire unit through the line and admission.

The public `project` command owns a resumable checkpoint. Original source and learning bytes are read once, implementation/model-profile/options are bound, and owned evidence files are hashed. Typed outcomes, selected deliveries and ordered proposal/attempt history are checked on restoration. Interrupted calls consume their allowance; a completed saved proposal is reused without a new call. A completed restored delivery is marked historical. The installed `build` command enters this controller by default after finalization; the Python API preserves direct-line compatibility unless a design budget is supplied.

Pass: exercise actual public adapters, named malformed/missing inputs, authority preservation, shared learning restoration, construction cycles, interrupted lines/proposals, changed evidence and whole-unit dependency reruns. The 165 focused tests cover design, controller, installed entry refusals and brief-to-controller wiring with scripted model/engine boundaries. Exact-commit gate: `.detective/landing/gates/13-project-controller/`. New module type checks pass; live capability remains for the separately frozen campaign.

This completes the first bounded controller increment, not stage 20's full multi-module acceptance target. No helper contracts, parent translation changes or new cross-module interfaces are synthesized. Nonempty generated imports/objects remain supported for delivery but return an explicit unsupported redesign state. Model weight and external engine identities are campaign bindings, not controller checkpoint attestations. [PROJECT_CONTROLLER.md](PROJECT_CONTROLLER.md) freezes these interfaces and limitations.

### 21. Extend learning and design guidance from observed residuals

The post-fix splitting diagnostic reached inquiry after reply exhaustion but twice proposed the filename `split_escaped.py` as executable source. Both observations were refused, yielding no candidate. Preserve this distinction from unsupported useful program syntax: the next pass must test experiment representation and response to repeated refusal, including the cost of carrying the truncated AST in context. The observer is not authorized to execute a filename merely because the model names it.

The retained-learning comparison observed one concrete integration obligation: catalogue-generated `_design_fields_*` locals are refused by the inquiry observer's private-name rule, so learning application on that scaffold reports unobserved points. Preserve that residual and specify a bounded representation bridge for compiler-owned bindings before changing observation policy. The successful whole-body run rechecked all retained points; neither run demonstrated productive candidate elimination. See the completion packet for exact evidence and scope.

Use the campaign and project-loop residuals to choose the next representation change. Preserve compiler-grounded facts even when they cannot decide the full intent. Extend durable inquiry restoration and retain alternative decomposition frames without converting a successful example into a universal rule. Question selection can compare bounded live design alternatives and their shared unresolved obligations when those consequences are computable. Cross-project expected values never transfer without the destination's own authority.

Taste remains optional. Make its criteria available during design formation as well as post-certification investigation, with explicit exposure records. Preserve independent lens meanings, baseline retention and behavior gates. Measure initial form separately from subsequent interventions; silence is neither demonstrated usefulness nor uselessness.

### Work ownership and completion evidence

One integrator owns main, shared line/contract edits and commit exports. Semantic authoring, bounded decision fixes and the new project controller may be separate code lanes after their interfaces and file ownership are frozen. During a fixed-source campaign those lanes perform read-only design or prepare changes outside its measurement basis; they do not silently alter its production source. Learning across design state follows measured residuals. Full gates, Detective converges and live-model runs never overlap in this pass.

The completion packet links setup and source receipts, a reconciled code-shape/path map, obligations and suite cost, independent live acceptance, behavior and resource dispositions, and named unexamined scope. THESIS, DESIGN_RECORD and this architecture remain the authorities; stage packets preserve dated evidence. A fresh checkout must reproduce the declared setup and entry. The endpoint is a local system that constructs, investigates, redesigns, delivers and revises a project after its initial intent, with bounded decisions and retained knowledge throughout.

## Authority

| Component | Authority |
|---|---|
| Person (the intent owner) | States what the program should do and which failures it should expose. May supply or revise a contract, confirm premises, or answer a residual; these are available interventions rather than required approval gates in the autonomous build. |
| Contract authoring | The build derives supported premises, dependencies, signatures, obligations and scaffold structure from the framed brief. Bounded local calls propose framing and independently review it. Existing authored contracts remain supported. |
| Local model | Makes bounded autonomous decisions: fills AST cells, supplies requested witnesses, classifies ambiguous hand-backs, designs inquiry experiments, reviews restatements and answers optional taste choices. Independent review uses a different recorded call; the model itself may be the same. |
| Premise deciders | Judge observed candidate behavior against the current confirmed premises. Neither the writer, an exploratory hypothesis nor a retained source observation supplies that verdict. |
| Harness | Validates and renders ASTs, bounds repair, follows Detective's typed decisions, and controls placement |
| Wesker | Generates the AST mutations for the declared regime |
| Detective | Measures the alternatives, verifies pins, and emits the typed next action or residual |

## Execution

`harness.contract` seats and validates the author's form. `call_order` gives a bottom-up schedule. `call_context` includes the current function, its contract and already-written dependencies. `call_schema` constrains the AST during decoding. A template can expose finite labels and typed expression, statement, or body subtrees. The same grammar tables drive decoding and `fill` checks. Model-written code may not use a forbidden builtin (`decisions.FORBIDDEN_NAMES`), a dunder name or attribute, or text spelling a dunder, in any scope, and may add imports only from `contract.FILL_IMPORTS`. That rule is a guard against direct reach, not a sandbox. `render_module` compiles the checked AST itself before generating Python from it, so the source is always the tree that was checked.

`harness.model` builds the native Ollama or compatible HTTP request. The write budget scores the structured contract, test ASTs, dependency ASTs, and object expressions. For a measured reply form, the profile derives the output allowance from that score and the calibration for the model and thinking setting. Uncalibrated forms record the profile fallback. The Ollama context window fits the assembled prompt, reply reservation, and chat framing within the declared model capacity.

`harness.daemon` follows Detective's structured decisions over Wesker. After setup it runs the action Detective names, supplies a typed witness when requested, or carries the ending forward with its evidence. It records each action, test observation and hand-back. A reissued fill receives the rejected code rendered from its saved AST, the receiver's `code_wrong` judgment, and Detective's named failing tests or other observed evidence. The response stays constrained to the contract's AST schema. `harness.line` bounds reissues and hands contract questions upstream. One replay is available for a machine fault. A second fault, unchanged evidence, abstention, or the configured ceiling ends local repair. When several audits report the same failing authored test, the loop gives the function that owns the test the first repair opportunity and remeasures through Detective.

`harness.admission` checks terminal routes, source and intent-test identity, certificate identity and the reported generated tests. It asks Detective whether each generated test file is still the one it wrote, by the content digest Detective stamps, and refuses one edited since or never stamped. Its gate is the junction (`harness.junction`, the design's item 1). It reuses the loop's junction for a function when that record's pin digest is unchanged and its judge was the premises, and otherwise runs it. A function whose premises are missing or unconfirmed refuses the unit before any record is read. Any junction hand-back, or any derived test a model judge proposed that the teacher has not confirmed, holds the unit back (`held_back`). `admission.json` records the judge (`premises`), the writer, `self_judged` (false), and the sandbox state, and the commit message says the unit was judged by premises. With a Git target, it runs the target's gate inside the sandbox, writes the certificate with Detective, and commits the admitted files. Failed placement restores the paths it touched. A replacement must reference the exact contract snapshot of the previous admission.

## The design in the theory's terms

Uroboros is exact specification learning run as a production line. The theory is the author's: Specification Complexity (σ(P, μ), the least evidence that identifies a program among its first-order alternatives, proved equal to the teaching dimension and to Angluin query complexity, T5.17, T6.6), Detective's automation boundary (Negative Specification, Theorem 6.2: the two-sign teaching set Σ± needs a teacher, and everything below it is computable without one), Semantic Specification Learning and its code-domain sibling, Exact Specification Learning. The homology below is argued from those proved identities; it is not separately proved for the line.

| Theory | Uroboros |
|---|---|
| The artifact: one function's specification, a closed object inside the open field of programming | One unit's contract |
| Target concept P* | The program the person means |
| Concept class Mut_μ, the degree-of-freedom universe | Wesker's first-order alternatives to the written program |
| Teacher, and the facts that must be told (I_solve) | The person, through the contract author; the intent tests of both signs |
| What structure resolves without a teacher | The fixed scaffold, and Detective's mechanical residual (DOF⁰) |
| Exact learner, a pure function from residual to candidate ("agency is the bug") | The local model, filling typed holes |
| Near misses, where learning happens | Detective's distinguishing witnesses, each separating the written Q from a neighbour Q′ |
| Surprise | Q's value at a witness against what the intent says |
| Three information regimes | At each witness the intent entails Q's value, contradicts it, or does not entail it (certified non-membership) |
| Falsifiability (`self_confirming_cannot_certify`, `falsifiability_pivot`) | The judge must be able to disagree with the writer |
| Completeness equation dH/dt = −Σ(1 + κ), highest-coverage facts first | Each answer becomes an intent test that kills many neighbours; questions go out in order of coverage |
| Composition gap σ(A∘B) ≤ σ(A) + σ(B) + γ: decompose, do not drill | An entangled or over-ceiling hole goes back to be split |
| σ is a computable Blum measure; Kolmogorov K is not | Holes are routed by σ, which Detective measures |
| Forward and backward duality: the σ-gap ranks a learner and trains it | The line's verified fills are its learner's curriculum |

The loop closes at two scales. Within a brief, the measurement produces exactly the questions whose answers become the next round's teaching set. Across briefs, certified fills train the learner that writes the next ones.

**The guarantee.** Suppose a written Q passes the intent tests and differs from the intended P* by one Wesker operator. Then Detective's converge contains a witness separating Q from P*, unless that mutant is one Detective could not distinguish. A judge that can disagree with the writer, reading that witness against the intent, catches Q. A certified-but-wrong unit therefore needs one of three things: an error more than one mutation from correct, a failed distinguishing search, or a misread by the judge. The line reports which of these it cannot rule out. In the first stage the judge was the writer itself, recorded as `self_judged`, and the benchmark found no other small local model that reads the intent better (docs/CODING.md). The falsifiability law was therefore not met. Item 7 below meets it: witnesses are decided by exact deciders over teacher-confirmed premises, so the third escape becomes a premise translated wrongly. That is visible in the restatement the teacher confirmed, and it is no longer a per-witness misreading.

## The build

The first stage, items 1 to 5, is built and gated: the junction in the loop, teacher questions and answers, deterministic routing with the completeness map, σ-routing with the curriculum harvest, and the substrate. The second stage, items 6 to 10, is built and gated; what it measured is under "Second stage: results" below.

The measurements behind the second stage:
- The self-judge is the writer, wrongly flags about 18% of correct records, and caught 9 of 11 seeded bugs.
- The 4B wrote control flow that cannot run (`re(...)`, undefined names, self-recursion).
- TrialLedger's entailment engine decided every age-band witness exactly, with the deciding rule as proof.
- A lexicon alone cannot make GSE read briefs: the leverage is in grammar, operators and predicate types.

The second stage therefore replaces the model judge with premises and exact deciders, and moves control flow out of the model's reach.

1. **The junction, inside the loop.** Every record Detective pins for a function is decided against its intent. In the first stage a model judge did this. Item 7 replaces it with exact deciders. Five verdicts, each a distinct sign:
   - `entailed`: the pin stands.
   - `contradicts:<intent test or covers[j]>`: the judge reads the intent as deciding another value. That reading is an inference from the prose, not the teacher's word. So it becomes a **derived intent test**: the call with the value the judge reads, its cited clause, and the provenance `judge`. The function is reissued against it at once, carrying the witness.
   - `not_entailed`: a teacher question.
   - `cannot_tell`: the judge could not decide.

   A pin the harness cannot read is a fifth sign, `unread`: a format fault for the harness, never a question. Records come from Detective's own reader where it has one (its pinned-property store), so the test format has a single owner. A witness whose call lies outside the function's declared domain is `outside_domain`: recorded, not asked. Admission keeps the junction as its gate and reuses the loop's verdicts when the pin file's digest is unchanged.
2. **Teacher questions and answers.** Two kinds of question go into `RUN/questions.json`, each carrying the function, the call, the observed value and the intent clauses the judge read:
   - `ask`, for a `not_entailed` witness;
   - `confirm`, for each derived intent test.

   The line stops when an `ask` is open. A unit with an unconfirmed derived test is never admitted, so a judge's misreading can steer a fill but never reach a certificate unseen. `uroboros answer` turns the answers into the next contract revision:
   - "the observed value is intended" and "the value should be X" both become authored intent tests;
   - "outside the domain" extends the function's domain;
   - "confirmed" turns a derived test into an authored one, and a rejection replaces it with the teacher's value.

   The revision references the exact snapshot it revises, and the line resumes from it.
3. **Deterministic routing and the completeness map.** Each ending the line can type, it routes without asking a model:
   - `intent:contradicts` reissues;
   - `intent:unchecked`, where the judge's call failed or broke its form so no verdict exists, replays the unit once as a machine fault, then escalates;
   - `truncated` is retried once with a larger reply budget, then escalates as `reply_budget`;
   - an observer failure in model code (for example `RecursionError`) is `code_wrong`;
   - a function whose dependency escalated is `blocked_by:<dependency>`;
   - a hole fill identical to a rejected one is refused before Detective runs;
   - a statement or body hole that reaches the ceiling escalates as `decompose`.

   The receiver is asked only where the evidence is ambiguous. `line.json` carries a completeness map per function: behaviours (H₀), pinned by authored intent, pinned by derived intent, pinned by Detective, residual classes, and open questions (I_solve). `line` prints a DO THIS block that names the next command and who runs it.
4. **σ-routing and the curriculum.** Every fill writes a calibration row: model, form, score, output tokens, ending, and the function's measured σ. `uroboros calibrate` merges reviewed rows into the shipped profile data. Before a call, a form the model has measurably never completed is handed back as `decompose`. The shipped data (`calibration.json`) starts empty, so this route fires only once reviewed runs have been merged with `uroboros calibrate --write`. `uroboros harvest` collects verified (request, fill) pairs as the learner's training set.
5. **The substrate.** Each function may declare its input domain. Every subprocess that runs model-written code runs under an operating-system sandbox (`detective.sandboxed`; macOS `sandbox-exec`). That covers Detective's runs, the pin reads and certificate placement, and the target's admission gate.

   The sandbox denies the network and denies file writes everywhere except the run folder, the system temp directory, `/dev` and Detective's telemetry file. Its limits, as measured:
   - the shared temp directory stays writable;
   - inter-process messaging (Mach/XPC) is not contained or measured;
   - reads are unrestricted, though with no network there is nothing to send them over;
   - off macOS there is no sandbox.

   Each run records its state (`sandboxed`, `opted_out` through `UROBOROS_SANDBOX=0`, or `unavailable:<why>`), and `line` names any state but `sandboxed`. `scripts/ci_local.sh` is the one gate: a setup receipt, the locked sync, the test suite, the entry points, and the acceptance scenarios.
6. **Premises: the teacher's specification, typed.** Each function's contract carries `premises`. The contract author writes them from the brief, and the teacher confirms them from a plain-words restatement generated from the compiled premises, never from the author's wording.
   - `inputs`: each parameter's type: `int`, `float`, `str`, `bool`, or `{"enum": [...]}`.
   - `results`: for a case-split function, its finite set of mutually exclusive outcomes, each `returns:<Python literal>` or `raises:<ExceptionName>`.
   - `rules`: case splits. Each rule is a conjunction of `[parameter, comparison, constant]` conditions with one outcome and the clause it translates.
   - `relations`: Python boolean expressions over the parameters, `result` and `raised` that must hold, optionally under conditions. A relation of the form `result == <expression>` is a defining relation.
     - A relation may use only parameters, constants, allowlisted builtins and other functions' defining relations. It never calls written code.
     - Where the brief states a formula, the teaching set is that formula. Where it states properties (sorted, disjoint, covers the same values), relations state those properties without implementing the function.
     - A refusal relation, `(raised == '<Exc>') == <condition>`, states where the function refuses. The exception is named as a string: `(raised == None) == <condition>`, or a bool there, names none, so it is a property (the call returns exactly where the condition holds). Measuring the deciders found it read as a refusal of `None`, which left every record undecided or crashed the reference. A defining relation does not apply where a refusal's condition holds, so a function that refuses some inputs and computes a formula on the rest is a refusal relation beside an unguarded `result == <expression>`.
     - `refuses(f, *args)` reads whether another function's premises refuse a call, from its refusal relation.
     - A relation evaluates to `SILENT` where the brief says nothing. The witness is then the teacher's question, never refuted. Any value other than `True`, `False` or `SILENT` cannot be read, so a slip in a relation never passes as a silence.
   - `unexpressed`: each obligation the brief states that premises cannot decide (an effect, such as "the input is not modified"), with where it is held instead (`held_by`) and, when an intent test holds it, that test's name (`test`). The restatement says so, and shows the cited test's code, so a confirmer judges that the limit is declared honestly and that the test holds it. The confirmation binds that code.
   - `status`: `proposed` until the teacher confirms, then `known`, with `confirmation`: who confirmed, and the sha256 of the restatement they confirmed. A function's premises count as confirmed only while that digest is still their own restatement's, so an edit after confirming unconfirms them. Declaring a domain does not, because the domain is not part of the restatement. The line refuses, with no model call, to run a function whose premises are missing or unconfirmed, and `uroboros premises CONTRACT --confirm --by WHO` confirms them from the restatement it prints.
   - An answer to a teacher question becomes a premise: `expected` or `intended` adds the point the teacher stated, and `outside_domain` declares the domain.
   - **Who may confirm: epistemic independence** (the owner's decision, 2026-11-12). Confirmation is not about whether the confirmer is a person. It is the falsifiability law applied to the premises (`self_confirming_cannot_certify`): the confirmer may be a person or a model, but never the same call of the same model that wrote what it confirms.
     - Both the premises' author and the confirmer are recorded as typed identities: their kind (person or model), the model and the call.
     - A confirmation counts only when it is independent of the author, and fails closed. One whose confirmer is not recorded is `premises:unattested`. One whose confirmer is the author's own call is `premises:not_independent`.
     - A model confirming does so in a call of its own, reading the brief and the generated restatement, never the author's premises or reasoning.
     - Before this rule, the shipped examples were confirmed by the same helper call that wrote them. The first independent confirmation was a fresh call that read only each brief and its generated restatement. It confirmed four modules (age bands, duration, ISBN-10, slug) and rejected four, each for a real defect that self-confirmation had passed:
       - The domains of `percent_of`, `excess_units` and `total_cents` were declared but absent from the restatement, so the premises appeared to forbid behaviour the brief permits.
       - `merge_ranges`' "the input list is not modified" was held by nothing the premises state.
       - `read_settings`' silence covered whole texts the brief decides under every reading.
     - The fixes:
       - The restatement now states the declared domain, and its digest covers it. A teacher's `outside_domain` answer is re-confirmed in the teacher's name.
       - Premises gain `unexpressed`: each obligation of the brief that premises cannot decide, because premises decide only what a call returns or raises, named with where it is held instead (here, an intent test).
       - `read_settings` is silent exactly where its two open questions change the answer. Its outcome is computed under every reading, and the region is open only where the readings disagree.
     - A second fresh call re-checked all eight from the new restatements. It confirmed five, `usage-bill` among them now that its domain shows, and rejected three, finding three more gaps:
       - `percent_of`'s "integer arithmetic only, never a float" is about how the result is computed, so it is declared `unexpressed`, honestly: the exact result at every integer input is decided, and how it is computed is not observed.
       - `read_settings` had left space-only lines open. By the standard meaning of "blank line", and by consistency with `read_pair`, which treats spaces as nothing, the brief settles them as skipped; only other whitespace and the separators stay open.
       - `merge_ranges`' "pairs of ints" is an input domain, not a limit of the premise language, so it belongs in the domain. The domain grammar is being extended to quantify over a collection.
     - It also found a gap in the deciders. "Raises ValueError exactly when P" did not require a return where P is false, so a property-only function could raise another exception there and pass. A closure rule makes the call return outside every refusal.
     - A third fresh call confirmed all twelve functions. That round was not independent in one respect. After the second round, the integrator rewrote `read_settings`' premises itself, so it was their author. It then wrote the third confirmer's instructions with the hint that words such as "blank line" carry their standard technical meaning, which is the reading its rewrite depends on. The author steered the confirmation of its own work, against the owner's rule.
     - So a fourth fresh call re-confirmed all eight modules from a neutral sheet: the briefs, the restatements stripped of every earlier confirmation, and a glossary of the restatement's own terms, with no guidance on reading any brief. Its instructions were the first confirmer's.
       - It confirmed seven modules, `read_settings` among them, on its own reading of "blank line".
       - It rejected `merge_ranges`, whose output endpoints were unconstrained (`[(1.0, 3.0)]` passed).
     - A fifth call, given the fixed template, found the next defect. The domain admitted bools as ints, which the output forbade, and sets and dicts as pairs. The domain now says what the brief says: a list of tuple or list pairs of ints, never bools.
     - A sixth call confirmed it, after checking every input over a small range against every candidate output.
     - Every example now carries a neutral, independent confirmation, and every round found something the author had passed. The rule this exposed: whoever writes or revises premises must not write the confirmer's instructions. The sheet is built by `scripts/confirmation_sheet.py` and the instructions are a fixed template, both in [CONFIRMING.md](CONFIRMING.md).
     - **An obligation held "by test X" was taken on the author's word**, since a confirmer cannot read the tests. Now an `unexpressed` item may name the intent test that holds it (`test`). The authoring gate refuses a name the intent tests do not define (`premises:held_by_missing:<test>`), and the restatement shows the cited test's code, with any definition of the intent tests it uses (`premises.cited`).
       - A seventh call judged `merge_ranges` with its test in view. It found two narrow gaps in the test itself: a refused call was never checked for leaving its input alone, and list pairs were never exercised. The integrator strengthened the test to catch both, checked against the held-out reference and two mutants.
       - The integrator then recorded the seventh call's confirmation, although that call had judged the earlier test, not the strengthened one. The confirmation's digest covered the restatement, and the test's code was not part of it, so the record still read as confirmed. A side review caught it.
       - Fixed at the root: the cited test's code is now part of the restatement, so the digest binds it. Editing a cited test, or a helper it uses, after a confirmation leaves the premises unconfirmed; laying the same code out differently does not (`ast.unparse`).
       - An eighth call, from a newly built sheet with the strengthened test in its restatement, confirmed `merge_ranges`. It enumerated 120,100 candidate outputs for each of 151 inputs; the four relations accepted exactly the reference merge every time. The reading it chose that decides its verdict: a two-element list is a "(start, end) pair", since the brief names tuples only for the output.
     - Each round found defects the author had passed (the self-confirmation before them passed everything). That is the falsifiability law doing its work on the specification itself.
7. **Two exact deciders at the junction.** Each witness is decided without a model.
   - **Rules** go to the program-domain entailment engine, `entail`. It is ported from TrialLedger's layer two (commit `4716ee6`), and the port records that origin. It is a port, not a dependency, because the two engines own different facts: TrialLedger's is clinical entailment, held at 96.5% mutant-complete, while this one must grow integer types and outcome enums that do not belong in a clinical tool. It runs an exact finite enumeration over integer-normalised comparisons of one input against a constant, and answers entailed, refuted with the deciding rules as proof, undetermined, or inconsistent. A comparison between two inputs (`used <= included`) would break the per-input thresholds that keep the enumeration exact, so it is a relation's, never a rule's.
   - **Relations** are evaluated at the witness's call, inside the sandbox.

   The outcomes:
   - A contradiction is computed from confirmed premises, so its derived test needs no confirmation.
   - A witness refuted with no outcome entailed becomes a derived negative test (`!= observed`).
   - A witness that no premise decides is a teacher question.
   - Premises that contradict each other at a witness end as `intent:spec_conflict`, for the author.

   The model judge is retired, with no silent fallback.
8. **The authoring gate.** Before any code exists, `seat` and `check` verify four things:
   - the premises compile;
   - the reference they define satisfies every intent test, run in the sandbox;
   - they decide the result everywhere in the declared domain, tested over a sample generated from their thresholds (`entail.cover`), with a cut sample reported, never passed;
   - where the brief reader reads the prose (item 10), the author's rules entail every rule it reads, and none of them meets a rule of the reading that decides another outcome (`premises:reading_differs`). Where the brief says nothing, the premises may say more, as a teacher's answer does.

   These are slips, the author's to correct: `seat` refuses them as `authoring`, and `check` exits 1 on them. An uncovered region is a teacher question, asked before any code exists. An overlap goes back to the author. Premises missing or awaiting confirmation are states, not slips: `uroboros premises` shows them, and the line escalates them.
9. **Control flow out of the model's reach.**
   - Each hole's names are an enumeration of what is in scope at that hole:
     - the parameters;
     - the locals bound before it;
     - the functions it may call;
     - the module's objects and imports;
     - allowlisted builtins.

     The enumeration is computed at each hole's own position in the scaffold, held at decode time in the reply schema and checked again at fill, from one table. A name outside it is refused as `bad_reply:scope:<name>`, which the line reissues as the model's fault. A function never names itself; no contract field allows recursion yet. Attributes come from an allowlist. This replaces the first stage's rule that names inside a body are left to Detective's first run, on the campaign's evidence. Untemplated calls have no scope until the reply writes its own signature, so the sandbox still holds for them.
   - Loops and statements come from an archetype catalogue, `archetypes`: `scan_merge`, `fold`, `filter_map`, `guard_then_compute`, `decision_table`, `search_first`, `regex_parse` (its pattern the author's, never the model's) and `collect_mapping`. The author names an archetype and its parameters in place of a template. Seating expands it on every seat into a template whose holes are expressions, so a revision of its parameters can never keep a stale template. The request carries each hole's description, and the model fills only the holes.
   - Not built: re-seating a statement or body hole that reaches its ceiling as an archetype where one fits.
10. **The brief reader.** A controlled-register reader, `brief`, compiles the brief's prose into premises deterministically. It follows GSE's design (clause linkers, scope and commitment, an explicit refusal gate) without importing GSE's tree.
    - What it cannot read, it refuses, naming the span, and the author translates that part. A reading is never partial, and no statement becomes an unconditional fact unless the sentence states one.
    - Its output counts only when its premises satisfy the intent tests and match the author's.
    - It moves into GSE when GSE's rebuild lands.

### Second stage: pass brief, receipt and code shape

This follows the owner's engineering process (`PROFESSIONAL_CODING_PERFORMANCE_ENGINEERING.md`): the pass brief, the setup receipt and the code-shape sketch come first.

| Pass brief | |
|---|---|
| Objective | Witnesses are decided by exact deciders over teacher-confirmed premises, with no model judge. Control flow is out of the model's reach. A brief's prose compiles to premises where it can. |
| Protected behaviour | All first-stage behaviour: the endings, routing, questions and answers, admission and its gate, the sandbox, and the eight acceptance scenarios S1 to S8 (rewritten where the model judge appeared). The fast suite stays green at every commit. |
| Permitted change | The junction's judge is replaced. Contracts gain `premises` and an optional `archetype`. Templated holes gain scope enumerations. The model judge is removed. Strict, by the owner's decision (2026-11-12): there is no fallback for a function without confirmed premises, and the build writes and confirms premises for all eight examples. A shipped example's confirmation is recorded as made by the example author on the teacher's behalf. Derived tests computed from confirmed premises carry provenance `premise` and need no confirmation. |
| Workload | The eight example forms. The judge benchmark's 11 first-order mutants (`scripts/judge_benchmark.py`). A live line run per example on qwen3.5:4b. |
| Entry points | `uroboros seat`, `check`, `line`, `answer`; `uroboros-admission admit`. |
| Gate | `scripts/ci_local.sh`: the receipt, the locked sync, the fast suite, the entry points, every scenario. |
| Environment, 2026-11-12 | Uroboros 87e4eff. Detective 91cc3fb and Wesker 2fbd029, editable siblings. TrialLedger 4716ee6, the port's source. Python 3.14, uv-managed. The sandbox reads `sandboxed`. Ollama with qwen3.5:4b. The machine is heavily loaded (load about 11). |
| Unknowns, each with the observation that settles it | (a) Whether a 4B fills name-constrained archetype holes: one live run on `merge_ranges`. (b) Whether the deciders catch all 11 benchmark mutants with no false holds: a benchmark rerun. (c) Whether the brief reader covers the example briefs' register: its refusal rate on the eight forms. |

| Module | Owns | Imports | Consumed by |
|---|---|---|---|
| `entail` (new; ported from TrialLedger `layer2/assertions.py` and `entail.py` at 4716ee6, with a program vocabulary) | Typed literals and connectives; exact finite enumeration; `decide`, giving the verdict, proof and blockers | the standard library | `premises` |
| `premises` (new) | Compiling a function's premises; the plain-words restatement; deciding a witness by rules (through `entail`) and by relations (in the sandbox); the authoring gate; the reference the premises define | `contract`, `entail`, `detective` | `junction`, the `seat` and `check` commands |
| `junction` (changed) | Records, verdicts, derived tests, hand-backs. Its judge becomes `premises.decide_witness`, and the model call is removed | `premises` | `contract.play`, `admission` |
| `archetypes` (new) | The catalogue, and expanding an archetype into an `ast_template` | `contract` grammar tables | `contract.seat_contract` |
| `contract` (changed) | The `premises` and `archetype` fields' structure; scope enumerations in `call_schema` and `fill` | `archetypes` (lazily) | everything |
| `brief` (new) | The controlled-register reader: prose to premises, or a refusal naming the unread span | the standard library | the author's tooling; `premises` validation |

The order follows the unknowns:
1. Scope enumerations, then the live `merge_ranges` measurement.
2. The port and the deciders, then the benchmark rerun.
3. The brief reader.

Each change is verified through the real entry points and gated before it is committed.

### Second stage: results

The three unknowns, as measured on 2026-11-12:

- **(b) The deciders on the benchmark.** `scripts/judge_benchmark.py` now scores the deciders over the examples' confirmed premises, on the same 11 kept mutants and 51 witnesses that chose among the model judges. They caught 11 of 11, and every contradiction's expected value was the correct code's own. They held none of the 39 correct records, and read the billing record at -1 everywhere as `outside_domain`, at about 8 ms a record. The writer judging itself had caught 9 of 11 and falsely held 7 of the 39. The deciders are exact only relative to the premises. Whether the premises say what the brief means is what the authoring gate and the teacher's confirmation answer, and here the confirmation is the example author's, made on the teacher's behalf.
- **(a) A 4B on an archetype's holes.** One live request (qwen3.5:4b, temperature 0) for `merge_ranges` as `scan_merge` with scope enumerations, through the request the line sends.
  - It filled three of the five holes correctly: `invalid`, `empty` and `fresh`.
  - `joins` and `extended` used `merged[-1,]`, a tuple as an index, which the grammar admits. The module failed 1,659 of 3,010 acceptance cases, all with TypeError.
  - None of the campaign's failure classes appeared: no module called as a function, no undefined name, no self-recursion.
  - The same request under the schema without scope enumerations gave a byte-identical reply: the model had stayed in scope unaided. A second request, its schema leaving `start` out of the name enumeration, settled that the schema is enforced while decoding: the reply named no `start` at all, writing `end` in its place. So scope enumerations hold at decode time, not only at fill.
  - That is one function, one sample.
- **(c) The brief reader on the eight briefs.** It reads one of the twelve functions, `age_band`, into exactly the author's five rules. It refuses the other eleven, naming each span: formulas, string shapes, collections, comparisons between two inputs and domain sentences, which are relations or domains, the author's to translate. Of the twelve sentences GSE misread, five read, each into a conditional rule, and seven refuse by name.

The examples. All twelve functions in the eight forms carry premises, confirmed by the example author on the teacher's behalf. The authoring gate finds nothing on any form. Ten of the twelve define a reference, which passes their intent tests; `slugify` and `merge_ranges` state properties only. Over every intent-test call and about seven perturbed outcomes each, the deciders entail every correct record and contradict every perturbation.

Live, through the whole line on Qwen3.5 4B with the deciders and no model judge:
- **Usage billing**, the README's example, was admitted in 72 seconds. The first `excess_units` fill, `(used <= included) - max(0, used - included)`, failed an intent test, and Detective's hand-back reissued it. The second fill was right. The premises decided every pinned record: each was entailed, and the negative billing record read `outside_domain`. Both functions certified COMPLETE, and the commit says `judged by premises`.
- **`merge_ranges` as `scan_merge`** escalated as `no_new_evidence` after 89 seconds. The model wrote the same fill three times: `invalid`, `empty` and `fresh` right; `joins` as `merged[-1,] + start`, an addition where a comparison belongs; `extended` as `(merged[-1,], end)`. At temperature 0 the reissue's evidence did not change its reply, and the line refused the repeats before Detective ran. The archetype and the scope removed the campaign's failure classes, but the model's reading of the hole is the limit here.

Every example, live on Qwen3.5 4B through the second stage (`uroboros line`, temperature 0, each with a disposable Git target, one at a time):

| Example | Outcome | Seconds | What the 4B wrote |
|---|---|---|---|
| usage bill | admitted | 72 | One wrong `excess_units`, reissued by Detective's hand-back, then right |
| age bands | admitted | 23 | Both holes right on the first fill; 352 of 352 held-out acceptance cases pass |
| settings parser | admitted | 16 | Two finite choices, right; it has no held-out oracle |
| money | escalated, `ceiling` | 39 | `percent_of`'s rounding wrong in three fills |
| slug | escalated, `ceiling` | 26 | `repr(title.encode, encoding='utf-8')`, three times |
| ISBN-10 | escalated, `ceiling` | 191 | `isbn_digit`'s holes nonsense in three fills; its dependents blocked, never reissued |
| duration | escalated, `reply_budget` | 217 | The reply truncated twice |
| ranges, as `scan_merge` | escalated, `no_new_evidence` | 89 | The same fill three times, three of five holes right |

Three of eight reach a certificate. On the six campaign briefs that is unchanged from the first stage: only the age bands certify. The bill, which the first stage also certified live, certifies again, now with no model judge. What changed is the kind of failure. Every name the model wrote was in scope, and none of the campaign's code that cannot run appeared. What remains is semantic: the model's reading of the holes, and at temperature 0 its repetition. Only `merge_ranges` was moved onto an archetype here; the other forms keep their authored templates.

The engine. Detective measured `entail`'s six core functions after converging their suites (`tests/detective`). Each is complete modulo the survivors it keeps listed as unproven-equivalent or crash-only: `decide` 88.4%, `cover` 91.8%, `_integer` 90.9%, `_domain` 97.9%, `_sample` 96.3%, `_proof` 88.2%. `_sample`'s unlisted string had been chosen by an unbounded loop, which made three mutants unmeasurable; it is now chosen without one.

Open after the second stage:
- **Per-hole result types: built 2026-11-12.**
  - **The design.** A template may declare `"results": {hole: "condition" | "int" | "str"}`, and an archetype declares its own. In `scan_merge` the condition holes are exactly where the scaffold tests the hole.
  - **What a condition admits.** Its root, and every operand of its `and`, `or` and `not`, must be a comparison, a boolean operation, `not`, a name, a bool or a predicate call. A builtin or container method known to return something else is refused, and a comparison must have a comparator.
  - **Indexing.** A local the scaffold binds as a list never takes a tuple index.
  - **One table.** `_hole_scopes` holds the kinds, and both the reply schema (decoding) and `fill` (`bad_reply:result_type:<hole>`, reissued as the model's fault) read them.
  - **Measured live on Qwen3.5 4B:**
    - Every measured mistake class is now refused while decoding: `merged[-1,]` as an index, a sum in a condition, `str('0123456789X')` as a condition, and an empty comparison.
    - Duration on `regex_parse` no longer truncates. Caveat: the builder that moved duration onto `regex_parse` had read the held-out acceptance check first, and the pattern it fixed in the contract is character for character that check's own regex. So `o_duration`'s refusal half is not independent of the contract; it would be checking the contract's pattern against itself. A second duration oracle, built by a fresh call from the brief alone, restores an independent check. Its second run's fills were all well typed, but semantically wrong: an always-true refusal, and `int('groups[0]')`.
    - isbn_digit wrote `isinstance('0123456789X', ch)`, a predicate call with nonsense arguments, but `ord(ch) - 48` right.
    - Neither form certified. What remains is the model's reading of what a hole should compute, which types cannot settle, and slug's `repr(title.encode, encoding=…)`, deliberately not held.
  - **Measured by Detective.** Each new check measures complete modulo listed survivors.
- **A reissue that changes nothing.** At temperature 0 the 4B repeats a rejected fill, and the line ends `no_new_evidence`, correctly but without progress.
- **The full gate on the line.** Before any call, the line checks that the premises are confirmed. It does not rerun the authoring gate on a contract edited after `seat`; `check` does.
- **No contract field allows recursion.** Not built either: re-seating a statement or body hole that reaches its ceiling as an archetype.
- **σ-routing is keyed by reply form, not by measured σ.** The six live runs left 17 calibration rows: 2 for finite choices, both correct, and 15 for expression holes, 1 correct. They were not merged into `calibration.json`. Merged, they would change no route, and they would derive the expression-hole reply allowance from one short success. The theory routes by the function's measured σ, and the rows carry it, but the route reads only the reply form ("holes:expr"). The owner decided (2026-11-12) that it routes by σ. It is being built as follows:
  - σ is measured on the premises' reference, which is the intended program P, before any code exists. It is the teaching dimension, a count of examples, so it is measured with no authored tests: Detective converges with one example per piece of evidence, sampling from the premises' own derived points. A count of authored test functions would measure how an author grouped assertions. Measured that way, age_band gives 3, where examples give 11, its edges and their neighbours. Each σ records the regime it was measured under, and values from different regimes are never compared.
  - The rows record that σ.
  - A function is decomposed when the model has failed at least three times on functions at least that hard and never succeeded there.
  - A function whose premises define no reference falls back to the reply form, and the run records that.
  - **Built and measured** (`uroboros/harness/sigma.py`). Detective converges the reference with no authored tests, sampling from teaching's derived calls (`examples:teaching`), or from the intent tests' literal calls where teaching refuses (`examples:intent_calls`). Rows record the σ and the regime it was measured under, and the route compares only rows of the same regime. σ of P, against the 4B's live outcomes:

    | Function | σ | 4B live |
    |---|---|---|
    | `excess_units` | 4 | certified |
    | `total_cents` | 5 | certified |
    | `percent_of` | 7 | failed |
    | `age_band` | 13 | certified |
    | `isbn_digit` | 14 | failed |

    **σ of P does not separate them.** `age_band` certified at 13 while `percent_of` failed at 7. σ measures P's specification complexity, the evidence needed to pin the whole function down. The model fills only the open holes of a scaffold that already fixes most of P: `age_band`'s σ comes from its four edges, which its template settles, and its holes were easy. The theory's composition bound points at what to route by instead: the σ of what is left open, measured over the holes' own mutants. Routing by that is an owner decision. With five attempted functions, this is an observation, not a claim.
  - **A line finding.** A reference that raises a bare exception lets Detective plan a pin that tells a mutant apart only by its exception's message. The premises read refusals by class, so they cannot tell such a mutant from P. The line hands it back as `converge:close_the_gap:same_type_mutant_message`, again on every reissue. That can block certifying a correct `parse_duration` or `read_pair`, and it leaves `parse_duration`'s σ unmeasured. Open.
- **The 4B's reading of a hole.** The line routed each of the five live failures above to its ending, and nothing wrong was admitted, but five of the eight examples did not reach a certificate.

Open teacher questions the premises leave as `SILENT`, for `read_settings`:
- Is a line of only spaces or tabs blank (skipped), or a line `read_pair` refuses?
- Does a line end only at `\n`, or also at `\r\n`, `\r` and the other separators `str.splitlines` knows?

`read_pair`'s brief says a line "with nothing before" the `=` is refused, while its tests also refuse `'   = value'`; the brief should say "nothing but spaces". Not expressible in premises: `merge_ranges`' "a new list" and "the input is not modified", and `percent_of`'s "integer arithmetic only" beyond an exact integer result.

### Second stage: the engineering packet

The final packet of the owner's process (`PROFESSIONAL_CODING_PERFORMANCE_ENGINEERING.md`, section 10), for the pass from `41f79d9` to its last commit. The commits are `41f79d9` (the plan), `c6db9e9` (the interface freeze), `b4bffaf` (the entailment port), `7bf4ef3` (the brief reader), `e7b2e71` (items 6 to 9 and the examples), `d4de1ba` (the README), `2ec69dd` (the engine's Detective suites), `7c3d6e7` (the results), and the commit that adds this packet with the deciders' Detective suites and S7's stronger assertion.

**Setup.** The receipt: `scripts/ci_local.sh` from a clean checkout with Detective and Wesker as editable siblings, `uv sync --locked`, Python 3.14 (uv-managed), the sandbox `sandboxed`, Ollama with qwen3.5:4b for the live runs only. The gate needs no network and no model. There is no missing prerequisite. The machine was loaded throughout (load 6 to 11, another session's 27B model resident), so timings are indicative.

**Path.** `uroboros seat FORM` → `contract.seat_contract` (expanding archetypes) → `premises.authoring_gate` (entail, the sandboxed intent tests, `brief.read`) → `uroboros premises --confirm` → `uroboros line` → `line.premises_unready` (no model call when unconfirmed) → `contract.play`: `call_payload` with each hole's scope enumeration → the 4B → `fill` (policy, then scope, then grammar) → Detective over Wesker → `junction.run` → `premises.decide_records` (rules through `entail.decide`, relations in the sandbox) → derived tests or questions or hand-backs → `line` routing → `admission.admit` → a Git commit that says `judged by premises`.

**Code shape, reconciled.** The module table above holds, with these edges it did not name: `premises` reads `brief` (the gate's cross-check); `contract` reads `premises` lazily (the gate in `seat` and `check`); `answer` (an answer becomes a premise), `line` (the pre-check) and `admission` (the state refusal) read `premises`. Nothing reads the model judge; it is removed.

**Test suite.** The fast suite holds 787 tests, with 13 scenarios beside it. New: `test_entail` (49), `test_premises` (36), `test_brief` (109), `test_scope` and `test_archetypes` (48), and Detective's converged suites for `entail` and the deciders in `tests/detective`. Obligations changed: S1, S2 and S7 are re-expressed for the second stage (S7 now has to show its reach was played through Detective). The scripted model judge is gone from the scenario harness. `test_loop`'s recursion test now asserts the fill is refused at fill, which drops its real-engine coverage of `observer_failed:RecursionError`; the routing of that ending is still pinned on a recorded decision.

| Candidate | Finding | Change | Behaviour and evidence | Status | Residual and next action |
|---|---|---|---|---|---|
| The model judge | The writer judged its own witnesses: 9 of 11 seeded bugs, 7 false holds on 39 correct records | Premises, confirmed by digest, decided exactly (items 6 to 8). The judge removed, with no fallback | The benchmark: 11 of 11 caught, 11 with the right expected value, 0 of 39 false holds, about 8 ms a record. S1, S2, S9 to S11. Live: the bill admitted, judged by premises | Implemented and verified | Measured against premises their author confirmed on the teacher's behalf, not a teacher's reading. Next: a teacher confirms one example's premises from the restatement alone |
| The rule decider | Rules needed exact entailment over integers and closed outcomes | `entail`, ported from TrialLedger `4716ee6` | 49 authored tests; Detective: the six core functions complete modulo listed survivors (88 to 98%); `_literal` 97.2%, two killable mutants left | Implemented and verified | `decide`'s further decision, pruning 15 tests redundant to it, is declined, and so is the same decision for `_relations_say` and `_state`: each is redundancy relative to one function's mutants, and `_literal` alone is reached by 37 tests |
| The relation decider and verdicts | The deciders now decide every witness; their own functions had not been measured | `premises`: relations in the sandbox, refusal relations, `SILENT`, `refuses`, the verdict mapping | 36 authored tests, the examples' decide sweep. Detective, before converging: `_verdict` 87.5%, `_rules_say` 82%, `_relations_say` 78.9%, `_defines` 77.5%, `_refusal` 67.5%, `_state` 87% | Implemented and verified by tests and scenarios; measured by Detective in part | After converging: `_relations_say` 82.5% and `_state` 91.3% complete modulo listed survivors. `_verdict` 88.4% and `_rules_say` 83.6% are incomplete, each with a one-line gap. `_defines` and `_refusal` were cut by the deadline twice: their input is relation source text, which Detective cannot synthesize in time. Next: `converge --input` with distinguishing relation strings |
| The authoring gate | Slips in premises reached code | `seat` refuses, `check` exits 1: uncompilable, failing an intent test, uncovered, overlapping, or disagreeing with the brief reader | `test_harness` and `test_premises` pins; all eight examples pass it | Implemented and verified | The line checks confirmation before any call but does not rerun the gate on a contract edited after `seat` |
| Scope enumerations | The 4B called modules, read undefined names, recursed | Each templated hole's names are its scope, in the schema and at fill | A live request whose schema omits `start` returns no `start`: enforced while decoding. No live fill named anything out of scope | Implemented and verified | Untemplated calls have no scope until the reply's signature; no contract field allows recursion |
| Archetypes | The 4B could not write loops | Eight archetypes, expanded on every seat, with hole notes in the request | Live `merge_ranges`: three of five holes right, escalated `no_new_evidence` | Implemented; its live payoff not shown | Next: per-hole result types (a condition hole admits only comparisons), an owner decision |
| The brief reader | GSE asserted conditional results as facts | `brief`, a controlled register with a refusal gate, and the gate's cross-check | Reads 1 of 12 example functions, exactly; 12 GSE sentences pinned; a moved edge is caught | Implemented and verified | Its register is narrow by construction; it moves into GSE when GSE's rebuild lands |
| Answers | Only `outside_domain` answers converged | An `expected` or `intended` answer becomes a point premise, re-confirmed with the teacher named | `test_answer`: the answered witness is decided from then on | Implemented and verified | A raise answer over a collection input stays a property |
| A repeated reissue | At temperature 0 the 4B repeats a rejected fill | None | Live: ranges and slug repeated themselves | Hypothesis | Owner decision: whether a reissue may vary decoding |

**Overview.** Setup and integration gaps: none open (the stale engines and the outside folder were fixed in the first stage). Implemented gains: seven rows. Reviewable opportunities: per-hole result types, and a varied reissue. Measurement limits: the benchmark's premises are author-confirmed; five of eight examples do not certify live on the 4B; `junction`'s path, the scope tables in `contract`, `archetypes` and `brief` are covered by tests and scenarios but not measured by Detective. The pass covered the eight example briefs, the benchmark's two units, and the scenarios; it did not cover briefs beyond them.

**Disclosures.** `e7b2e71` bundles items 6 to 9 with the examples' premises, against one reviewable change per item: the scope tables, the premises structure and the CLI interleave in `contract.py`, and strict premises need the examples confirmed in the same tree. `main` was not rewritten to split it. `b4bffaf` and `7bf4ef3` were committed on the reasoning that each was a leaf module, without running the gate on the exact commit. Each was checked afterwards, exported as committed. `b4bffaf` passes its fast suite (565). `7bf4ef3` fails one test, `test_the_age_band_brief_reads_into_the_authors_five_rules_exactly`, because the scenario fixture it imports still said `known` until `e7b2e71`. Every code commit from `e7b2e71` on was gated on its exact tree.

## The third stage: the contract written locally

The owner's top-line goal (2026-11-12): the local model writes the whole contract, and as much of it as possible is not written by any model at all. It is derived, deterministically, from the brief through GSE. The person owns intent. The current autonomous path uses a separate local call to confirm the generated restatement; confirmation does not require another model or a human approval step.

The brief's prose already fixes most of a contract once its premises are read. The stage takes each part of the contract writer's form from the most deterministic source that can supply it:

11. **GSE for code: the semantic platform the contract is read through** (`uroboros/semantics`, the owner's direction, 2026-11-12). GSE's architecture and theory, instantiated for programming briefs rather than English, as a general platform for reasoning on communication data. It lives in this repository, standalone, importing nothing from GSE's tree, with GSE's layer contracts so that it can move into GSE. The owner's English lexicon, when it lands, is read through an adapter, as a source with provenance.
    - **Carried over unchanged, the invariants that make it GSE** (GSE's ARCHITECTURE.md binds over its papers where the code calls a paper's claim drift):
      - a closed, versioned basis with a fingerprint, changed only by migration;
      - ternary values where zero is not unknown and a conflict is explicit;
      - separate scales that stay transparent to one another;
      - geometry for similarity only, truth by deterministic dispatch on typed labels;
      - NOT as a sign carried by an operand, never an operator;
      - one left-to-right state machine, with a clause as a super-word read recursively;
      - one rule per operator: a lexicon entry, a pure function, a frozen predicate and its operand fields;
      - abstain rather than guess;
      - argument swap and clause order kept distinct, as standing proof obligations.
    - **Rebuilt for code:**
      - **The basis.** A `CODE` scale beside GSE's word basis. Its bipolar dimensions are SAME/OTHER (equality), INSIDE/OUTSIDE (membership, in range), BEFORE/AFTER (sequence), FIRST/LAST, WITH/WITHOUT (include, exclude), TRUE/FALSE, GREATER/LESS and RETURN/RAISE (accept, refuse). Datum kinds and actions are unipolar. MUST, CAN, IF and NOT are reused, and quantifiers come from the QUANTITY hierarchy (NONE … ALL).
      - **Typed literals outside the vector.** GSE has no cardinal numbers; its numbers are ordinal everywhere. A numeral, a quoted string or an exception name is a `Literal(value, type)` leaf, never a coordinate.
      - **The operators:** strict and non-strict comparison, AT_LEAST, AT_MOST, BETWEEN with inclusivity per bound, IN, EXCEPT, EACH, EVERY, ANY, NO, UNLESS, OTHERWISE, RETURN and RAISE. They sit in the sentence scale's reserved bank.
      - **The predicates:**
        - `Comparison(lhs, rhs, signs)`, where `signs ⊆ {-1, 0, +1}` is a disjunctive truth condition that is never narrowed (≥ is {0, +1});
        - `Interval` as two comparisons;
        - `Membership`, `Quantified`, `Outcome`, `Refusal`, `TypeAssertion` (a property) and `Equality`.
      - **Frames:** function, input, outcome, refusal, property and relation, with typed input variables.
      - **The commitment gate, for briefs.** A deontic MUST is a committed obligation. A refusal or a MUST NOT is a committed negated obligation. A conditional is committed as a rule, with neither arm committed. An abstained or unresolved clause is a hand-back, never an obligation. GSE's narrative gate commits none of these, which is how its conditionals became facts.
      - **The lexicon.** Each entry is a lemma or multiword form with its decomposition over the basis as value domains, its operator metadata and its sources, under a Merkle root. It is seeded from the brief reader's lexicon and from the standard library's signatures. A new prime or operator is a versioned migration, added when two briefs that need different contracts collapse to the same claim keys.
    - **Emitted:** a function's claims become its contract's parts: premises (rules and relations), domain, signature and frame, `combines`, and the material item 12 derives intent tests from. Each claim carries its span, and anything not read is refused by span, as item 10 does.
    - **The local model's place** is GSE's: a bounded model answers one typed question at a time where the deterministic layers abstain, such as an unknown word's decomposition or a finite choice. Its answer is rechecked under closure, and an abstention stays distinct from a zero. Contract writing becomes typed holes in a contract the platform derives, filled the way code holes are.
    - **Parity first, the original integration plan.** The brief reader (item 10) becomes this platform's first register, ported into its layers, not rewritten. The first milestone is parity: `semantics.read` reproduces `brief.read` on its tests and on the eight-brief table. Parity was measured and later registers were built, but the planned redirect of `brief.read` through the platform has not been implemented. The build consumes the platform directly; the authored-contract cross-check still consumes the legacy reader. The registers that followed were mapped from the reader's refused spans:
      - arithmetic terms (a formula, a sum over each excess unit, exact division and rounding);
      - applying a declared function, read through that function's premises;
      - lengths and indices ("exactly ten characters", "the last character");
      - library transforms (strip, lowercase, split at the first '=', sorted);
      - two-input comparisons and domain sentences.
    - **How a reading is checked: current boundary and remaining work.** `premises._reading` compares only a successful legacy rule reading: the authored premises must entail each read rule, and overlapping rules may not decide different outcomes. Authored premises may add behavior where that reading is silent. The planned platform-wide domain and relation comparison is not implemented in this gate. Reference agreement over derived samples appears in semantic measurements, not as an automatic prose comparison in `authoring_gate`. Current detected rule disagreements are `premises:reading_differs`; legacy refusals and relation-only prose currently add no reading finding.
12. **Intent tests derived from confirmed premises.** Both signs, generated, never written:
    - each rule's outcome at its thresholds and their neighbours (`entail.cover`'s sample);
    - each refusal raised where its condition holds, and not raised beside it;
    - each defining relation's reference value at the sample points;
    - each property checked over generated inputs.

    The `covers` and `never` operation lines come from the same premises.
13. **The scaffold chosen, not written.** Signatures come from the premises' inputs, and `combines` from the functions their relations name. The template comes from the premises' shape where it settles it: a case split is a decision table, a refusal beside a definition is a guard then a computation, a definition alone is one expression hole. Otherwise the local model chooses an archetype and its parameters as a finite choice from the catalogue, held to an enumeration while decoding.
14. **The local model in the contract writer's seat.** What remains for it is measured the way the judge was: on the eight briefs, against the authored forms, with the authoring gate and the teacher's confirmation as the checks. A contract the local model writes is held to exactly the gate a frontier author's is.

Unknowns, each with the observation that settles it:
- (d) How much of the eight briefs the platform reads: its read and refusal table, as item 10's, before and after the owner's lexicon lands. Its readings must agree with the authored premises by mutual entailment, and keep argument swaps and clause orders distinct.
- (e) Whether derived intent tests are as strong as authored ones: Detective's kill rate on each example's reference, under derived tests and under the authored ones.
- (f) What the local 4B gets right in the contract writer's seat today: a baseline on the eight briefs.

**Historical effects decision prompt, resolved below.** Before the owner's answer and item 16, premises decided only what a call returned or raised. The following records that earlier choice; item 16 is the current vocabulary and its limits.
- **What that leaves out.** An effect the brief states is `unexpressed`: an input left unmodified, a new list returned, a file written, an order of calls. A cited intent test holds it, written by someone and judged by a confirmer from its code (item 6).
- **Why derivation cannot reach it.** Derived tests come from premises, so they cannot hold what premises cannot state. When derived tests replace the authored ones, a cited test is kept as written.
- **The choice for the third stage.** Either someone keeps writing these tests, or premises gain a way to state effects.
- **Recommended: a small effects vocabulary.**
  - The evaluator binds each input's state after the call beside its state before, and lets a relation compare the result's identity with an input. Then `ranges == after.ranges` and `result is not ranges` are relations a confirmer reads like any other.
  - Derived tests can check those relations directly, since they run real code.
  - The witness deciders can decide them only once Detective's records carry each argument's state after the call. Today they do not.

**15. Taste after certification, and the channel to the small model** (historical initial design, 2026-11-12). The owner asked how Detective's taste layer belongs in the local loop, read from its CLI as implemented and from [Communicating Determinism](https://github.com/rohanvinaik/Detective/blob/main/docs/theory/COMMUNICATING_DETERMINISM.md) (CD). The labels below describe that snapshot. The owner's answers and implemented item 15b supersede its human-only ambiguity route and report-only rewrite proposal; the current operating map describes the running system.

- **What Detective's taste layer is, as implemented** (Detective `91cc3fb`):
  - `plan` is the controller over a module. Per function it reads seven static lenses (complexity, cohesion, overload, seam, γ-seam, interface width, purity), each a ternary vote, and fuses them by counting agreement, never by a weighted sum. The verdict is SILENT, CONSTRUCTIVE (two or more lenses agree), AMBIGUOUS (one lens, or a fence against a consensus: "where taste lives") or DESTRUCTIVE (a fence). A move is admitted only if it is CONSTRUCTIVE, pinned, a recognised template, and gated; every exclusion is named. `--json` gives each region as a typed record (verdict, reason, status, template, move, gate, judgment).
  - `doctor --yellow` reports a ceiling, never a quality: `extractable_core`, `impure_body`, `trapped_by_imports`, `unresolved_param`. `survey` and `extract` find and propose the pure decision trapped behind an impure shell.
  - `templates.py` holds five conservative recognisers (`memoizable_pure_recursion`, `quadratic_membership_scan`, `loop_invariant_recompute`, `accumulator_series`, `manual_index_iteration`), each naming its transform and the gate it needs. Transforms are not applied automatically.
  - `flag --style --leave|--proceed` records the driver's answer to an AMBIGUOUS region, keyed to the function's digest and the verdict, and reopened when either moves. `receipt` and `verify-rewrite` prove a rewrite preserved behaviour.
  - The order law: style after behaviour, strictly. A taste read on an unmeasured or unpinned function is `taste_without_measurement` or `taste_before_behaviour`.
- **Where taste meets the loop, initial proposal (superseded by 15b):**
  - It runs after a function certifies, never inside the fill decision. *Design.*
  - The harness reads it from `plan --json` and `doctor --json` as typed decisions, never the page. *Detective built.* Uroboros declares `STYLE_VERBS` and nothing consumes it: CD §3.2(1)'s defect, a decision with no consumer, inside Uroboros.
  - AMBIGUOUS goes to the teacher's queue, the channel open premises already use, never to the 4B: a dumb relentless process cannot adjudicate it (DETERMINISTIC_SICP §10). The harness records the answer with `flag --style`. Whoever answers must be independent of the writer, the same rule as confirmation, and the answer reopens when the code or the verdict moves, as a confirmation does when its digest moves. *Detective built; Uroboros design.*
  - A CONSTRUCTIVE, admissible region lands only through `receipt` and `verify-rewrite`, run by the harness: `daemon_argv` forbids both to the model, correctly. Detective emits no transform today, so applying one *needs a Detective issue*. Until then such a region is reported, not changed.
  - Recognition on a filled AST is recorded beside the fill and never vetoes it: correctness decides the fill, and a recogniser that rejected one would be `taste_before_behaviour`. *Design.* The archetype catalogue is the template library's twin on the writing side: recognition is deterministic from the premises' shape where it can be, and the 4B only ranks within the recognised candidates (DETERMINISTIC_SICP §9, law 4).
  - The yellow codes become contract-shape checks for the third stage. A contract whose function mixes I/O with a decision is split by the contract writer (`impure_body`, `extractable_core`), so Detective can reach the decision. *Design.*
  - The lens thresholds are provisional (law 8: constants do not transport), so taste never gates admission.
- **The channel to the 4B, historical diagnosis and current replacement** (CD §6 and Detective's parked MCP surface: a model caller needs a prompt, not a theorem):
  - The initial inspection described a reissue (`line.reissue`, rendered by `contract.call_payload`) as the repair record whole, in JSON: ending code, Detective's decision record, observations, rejected replies, and the instruction "Use the authored intent tests to check your replacement". The record render remains the compatibility default.
  - That inspection reported no intent tests in the request and no experiment channel, with no live request retained. This is not a current capability statement: `contract.call_context` includes `function.intent_test`, and enabled `inquiry.investigate` gives the local model bounded compiler/runtime experiments between attempts.
  - The prompt render was then planned and is now implemented as an opt-in `repair_render`: the persisted record remains intact, while the writer sees an imperative, actionable rejection evidence and the rejected body. `contract.call_payload` preserves inquiry evidence and bounded learning guidance beside that rendered prompt. The full channel experiment remains a separately measured question; implementing its arms is not its result.
  - The experiment, on the open owner decision about varied decoding: at temperature 0, on `merge_ranges` and `slugify`, a prompt-shaped repair against the record dump. If the repeat stops, that decision changes; if it does not, varied decoding stays on the table. *Proposed.*
  - Opaque labels as an anti-affordance (CD §8) stay a hypothesis to measure, as CD itself marks it.
- **In SSL's terms.** AMBIGUOUS is a region where σ_sem > 0: the evidence leaves more than one lawful reading, and the teacher resolves it. A controller that settled it by itself would be the self-confirming frame SSL prices at zero, the same law that makes confirmation independent.
- **Owner decisions the initial proposal raised, answered below:** whether the line runs a taste pass at all, since it is advisory (the founder's 2026-10-05 ruling: optional, within best judgement); who answers an AMBIGUOUS style question; whether to file the Detective issue for transform emission; and whether to run the channel experiment before deciding on varied decoding.

**The owner's answers (2026-11-12), verbatim where quoted:**
1. Effects: premises gain a way to state them (item 16).
2. The taste pass runs. It «IS optional for any specific operation. But good code is obviously desireable, and since this is explicitly a project that uses a tiny 4-8B parameter open-source model to replace the coding capacity of multi-TRILION parameter SOTA models, I feel like deterministic and computed guidance about objective metrics to assess the quality of code can only be useful». It stays advisory: it never gates a delivery.
3. AMBIGUOUS is answered inside the loop. «The purpose of Uroboros is inherent in the name--it is a project dedicated to the vision of automating and mechanizing coding, turning it from an idiomatic art to an assembly line. One CAN have specific input, of course, but the core workflow is driven with a tiny model looping on the process of coding». So a local-model call answers, never the call that wrote the code, and a person may answer instead.
4. The Detective issue is filed: [Detective #146](https://github.com/rohanvinaik/Detective/issues/146), template transforms named but never emitted.
5. The channel experiment runs, «proper scientific discipline is only a plus».

**15a. The channel experiment** (historical plan and step-0 receipt). The plan required an export of a fixed commit so concurrent work could not move it. The rendering arms are now implemented; the comparative campaign's result must come from its recorded run, not from this plan or the existence of the rendering code.
- **Step 0, reproduce.** The repeat at temperature 0 was seen before scope enumerations, result types, archetypes and premises. Under today's render (arm A), replay `merge_ranges` and `slugify` from a rejected first fill and see whether the reissue repeats it. If it does not repeat, report that and stop: arm B cannot fix what is not there.
- **Arms.**
  - A is the repair record as sent today.
  - B is a prompt: one imperative; each witness as the call, the value observed, and the premise it broke, by clause, since these two functions state properties only and have no reference value; a flat prohibition naming the rejected body; no ending codes or decision records.
- **Step 0's result** (export of `e670d2a`; qwen3.5:4b digest `d8b0f5e9…`, temperature 0). The repeat reproduces on both functions, but neither first rejection is a witness.
  - `merge_ranges`' first fill named `current`, which is not in its cell's scope, so it was refused before Detective (`bad_reply:scope:current`). Both reissues returned it byte for byte (`bad_reply:repeated`), and it escalated `decompose`.
  - `slugify`'s first fill failed eight authored intent tests (`audit:fix_failing_test`). Both reissues returned the same AST, and it escalated `ceiling`.
  - So arm B, as written around witnesses, would have nothing to render.
- **Arms, amended after step 0 and before any arm B run.** The owner chose the fuller render (2026-11-12): «We're building out the WHOLE project, why not put in the work».
  - **B, the channel being built (the decision rule applies to it).** One imperative, and a flat prohibition naming the rejected body. The rejection's reason is made actionable:
    - for a scope refusal: the undefined name, where it appears in the rejected body, the names in scope, and the cell's result type;
    - for a failed audit: each failing intent test by name, with its failing assertion and the value observed. The audit keeps test ids only: Wesker's baseline run drops the assertion's text (`engine._baseline_failures`). So the harness reruns only the failing intent tests, in the sandbox the junction uses (`detective.sandboxed`), and reads each failure's assertion message from pytest's report. If that rerun fails or times out, B falls back to the test's name and source, from the contract, and says so;
    - for a witness: the call, the value observed, and the premise it broke, by its clause.
    - No ending codes, decision records, or instructions the call cannot carry out.
  - **B0, the control.** Exactly A's information, rendered as a prompt. B0 against A isolates the render; B against B0 isolates the added information.
  - **C, exploratory.** The imperative and the prohibition alone.
- **Held fixed.** The first fill is replayed from a cassette in both arms, so the reissue's render is the only variable. Also fixed: qwen3.5:4b at temperature 0, with the model digest, the tree hash and each contract's digest recorded.
- **Measured.** Whether the reissue repeats a rejected fill (the same AST); whether the function certifies; and the calls it takes.
- **Decision rule, stated before the run.** If B stops the repeat on both functions, varied decoding is not needed for this case. If not, it stays open.
- **Disclosed.** B changes several things at once, so a positive result shows that the render matters, not which part of it. With two functions it is an observation, not a claim.

**15b. The taste pass** (implemented 2026-11-12; verification and live scope are recorded in the autonomous build packet).
- **Sequence.** A function certifies, and that version is admitted first. Then `taste_run` consumes Detective's `plan`, `flag --style`, `receipt` and `verify-rewrite` CLI records. The `STYLE_VERBS` constant itself is not a runtime dispatch dependency. The certified version is always the fallback, so the pass never costs the line a delivery.
- **Per region:**
  - SILENT: nothing.
  - AMBIGUOUS: a question is asked only for a current pinned, measured region whose supplied evidence can support a rewrite inside the existing contract. A question no answer can change is recorded and passed over: its value of information is zero (SSL), and CD warns against a question that cannot move the outcome. Unmeasured, malformed or contract-changing regions are reported rather than treated as actionable ambiguity.
    - A local-model call other than the writer's answers it, as a binary choice enforced in decoding. Its identity is recorded as a confirmation's is (`kind`, `model`, `call`) and checked against the writer's call with `premises.independence`.
    - The harness records the answer with `flag --style`, so it reopens when the code or the verdict moves.
  - CONSTRUCTIVE and admissible, or answered proceed: when `taste.next_move` permits the rewrite, the harness takes a `receipt` and reissues the function to the local model. The reissue's prompt carries the template's evidence and the lenses that objected, as guidance. The route admits funded/admissible moves and the explicit `no_template` extension; it reports unpriced, over-budget and ungated moves.
    - The rewrite lands, as its own admission, only if `verify-rewrite` reads PRESERVED, the function certifies again (a new body is a new digest, so the earlier certificate does not carry over), and the recogniser no longer fires (the discharge property).
    - A template whose gate also names a paired opcode budget requires a measured refund or parity. Missing or regressed payoff does not count as improvement.
    - Otherwise the certified version stands.
  - **Widened beyond the five templates** (2026-11-12, from a side review, under the owner's answer 2). Detective's `plan` admits a move only with a recognised template, because Detective applies moves itself and has transforms for none yet. In Uroboros the 4B writes every body, and `receipt` plus `verify-rewrite` proves any rewrite, not only a template's; DETERMINISTIC_SICP §8 lists them as the gate for extract, inline and hoist. So a region with no template gets the same guided rewrite:
    - Its guidance is each lens that objects, with its measured value beside its zero: for example, a cognitive complexity above the norm, two independent computations sharing one body, or more parameters than the clean bound. The AMBIGUOUS region's single lens is guidance the same way, once proceed is answered.
    - It is accepted only if `verify-rewrite` reads PRESERVED, the function certifies again, strictly fewer lenses object, and none newly objects.
    - The lens thresholds are provisional (law 8). They decide only which of two versions proven to behave the same is kept, never a delivery.
  - A seam or cohesion smell that Detective's `decompose --apply` would split deterministically adds functions the contract does not declare, and that have no premises. That makes it a contract change, so it is recorded for the contract writer, not taken here.
- **Budget.** At most one rewrite and one question per function per run, recorded.
- **Frozen interfaces, in `uroboros/harness/taste.py`** (pure over `plan --json`'s record): `regions(record) -> {qualname: read}` and `next_move(read) -> leave | ask | rewrite | report`.

**16. Effects in premises** (the vocabulary built 2026-11-12, on fixtures; `merge_ranges` itself not yet converted).
- **The vocabulary.** In a relation, an input's name is its value before the call. That is what it already means: derived tests bind a relation's inputs to their own literals, apart from the argument the call receives. `after.<input>` is the argument object itself after the call.
  - "Not modified" is `after.ranges == ranges`.
  - "A new list" is `raised is not None or result is not after.ranges`.
- **Interfaces, frozen in `premises`' docstring before code:**
  - `contract._relation_ok` admits `after.<input>` for declared inputs only, and refuses a parameter named `after`.
  - Compiling marks a relation that reads `after` as an effect.
  - The restatement gains its line explaining before and after only when some relation reads `after`, so no other example's digest moves.
  - The deciders never evaluate an effect relation on a record, which carries no after-state. They name it unobserved, and it neither refutes nor confirms.
  - `teaching` derives each effect relation as its own test, `x = <literal>` then `f(x)`, beside the literal-call tests that Detective's `call_sites` reads its inputs from.
- **Then.** `merge_ranges`' `unexpressed` obligation becomes two effect relations, confirmed by a fresh independent call, after 15a has run.
  - `percent_of`'s "integer arithmetic only" is about how the result is computed, not an effect, so it stays `unexpressed`.
  - Deciding effects on witnesses would need Detective's records to carry each argument's after-state. That is out of scope here, and no issue is filed without the owner.
- **Constraint.** builder-measure is converging `_defines`, `_refusal`, `_verdict` and `_rules_say`. Item 16 leaves those four functions untouched until that measurement is committed.
- **Checks.** Derived tests catch an implementation that sorts in place, one that returns its input, and one that mutates before refusing. No other example's verdict or digest changes. The authoring gate passes, and so does the full suite.
- **Built.** The interfaces are frozen in `premises`' docstring ("Effects") and implemented in `contract._relation_ok`, `premises.compile_premises`, the restatement, `decide_records` and `teaching`. The four functions under measurement, and `_relations_say`, are unchanged.
  - An effect is always a property, whatever its form: `result == after.ranges` defines nothing and `(raised == 'ValueError') == (after.ranges != ranges)` refuses nothing, so no reference ever reads `after`. `premises.effects` names a function's effects.
  - An effect does not bring in the closure (`_closes` counts no effect). Otherwise a function stated by effects alone would refute a raise on a record, and the effect would have decided it.
  - Every shipped example's restatement digest is unchanged, and each still reads `known`.
  - The fixture is the shipped `merge_ranges` premises with `unmodified` (`after.ranges == ranges`) and `new_list` (`raised is not None or result is not after.ranges`) added and the `unexpressed` item dropped. The derived tests pass a correct merge. Each mutant fails exactly the effect it breaks: sorting in place fails `unmodified`, returning its input when it is already merged fails `new_list`, and clearing its input before refusing fails `unmodified`. The shipped derived tests pass all three mutants.
  - On records, the fixture gives exactly the verdicts the premises give without the effects, and no effect is cited. A function stated by effects alone decides nothing on a record.
- **Found while building, then repaired.** "An input's name is its value before the call" held in the derived tests, but the deciders originally shared mutable input objects across relations.
  - `_relation_ok` admits method calls, so `ranges.reverse() is None` passes.
  - At one record the evaluator gives every relation the same input objects. Measured: with that relation first, `result == ranges` then refutes a correct record.
  - In the authoring gate, the reference binds its parameters to the intent test's own argument objects. `refuses(f, x)` and `f(x)` in a relation pass the relation's objects on to f.
  - The repair snapshots the argument graph for each relation and each nested reference/refusal call. Internal aliases survive within a snapshot, while mutation cannot reach another relation or its caller. The plain reference source and teaching driver use the same before-state discipline; SILENT retains its identity. The decision functions under measurement remain unchanged. Twelve isolation tests exercise the public witness, reference, derive and gate paths.
- **Open.**
  - The confirmation sheet and local confirmer now share `harness.confirmation.GLOSSARY`, including `after` and unobserved effects. The restatement's `unexpressed` wording is kept because `percent_of`'s digest covers it; it remains to be reconciled in a separately confirmed revision.
  - The derived points hold tuple pairs only, though the domain admits list pairs. After the conversion, list pairs are checked only by the authored test the obligation cites today, which the confirmation would no longer bind, unless teaching learns to generate list elements.
  - `judged` does not carry "unobserved", since its shape is frozen. An effect is named unobserved in the relations' answer and by `premises.effects`.

**(e), measured 2026-11-12** (`uroboros/harness/teaching.py`, `scripts/teaching_measure.py`): yes, derived tests are as strong as authored ones.
- **The method.** Intent tests are derived from each function's confirmed premises alone. Points come from the premises' own constants; each test names the premise it comes from; and every expected value is computed by the premises' reference in the sandbox.
- **Detection matches.** On all ten example functions that have a reference, the derived tests detect exactly the mutants the authored tests detect, under Detective's two-sign audit. The suites ran on implementations written to a different shape from the tuned ones, and no mutant is detected by one suite and not the other.
- **Value pinning favours the derived suites.** They pin by value at least as many mutants on nine of the ten. The exception is `isbn_digit`, where an authored test pins a non-ASCII digit that no premise names.
- **What survives both suites** is premise silence on a result's type (`excess_units`, `total_cents`, `isbn_checksum` and `isbn_digit` state no int type), and mutants equivalent within the domain.
- **Limits.**
  - Beside a refusal, a derived test asserts that the refusal's exception is not raised, not that nothing is raised. Where a rule or definition decides the value there, its own test asserts that value.
  - `merge_ranges` and `slugify` state properties only, so they have no reference to measure against.
  - The held-out implementations implement the same eight premise sets; new briefs would be a stronger test.
- **Code shape.** `teaching` drives the relation evaluator and the coverage sample through private names in `premises` and `entail`. Public interfaces for both are owed.
- **Next.** Whether to state integer result types is the owner's decision. Where derived tests land in a contract is item 13's to settle.

**(f), measured 2026-11-12** (`scripts/author_benchmark.py`): Qwen3.5 4B in today's contract writer's seat, one call per brief at temperature 0, given each form's module path, function names, parameters and prose.
- **Seated 0 of 8.** Every reply was refused before the gate. The causes:
  - `combines` named the parameters or the function itself;
  - objects were named after AST node types, read from the seat's own record;
  - signatures were free-form.
- **No test function anywhere.** Intent test sources were bare expressions, and test import lines were not imports. The contract verdict had accepted both; it now refuses them (`no_test_function`, `bad_test_import`).
- **What derives instead:**
  - `combines`, from which functions a brief mentions: right on 8 of 8 briefs, where the 4B got 0 of 7;
  - the path, the names, the parameters and the test imports, which the brief already holds;
  - the scaffold, where the premises' shape settles it: a definition alone is one expression hole, 3 of 3.

So the seat is not re-measured as it stands. It is rebuilt as item 13 says: derive what derives, and hold the model to finite choices for the rest.

The second stage's mechanical leftovers run beside it: per-hole result types, the failing forms moved onto archetypes where one fits, σ-routing calibrated from the live runs, the authoring gate rerun by the line, and the deciders' measurement completed.

The [legacy crawler architecture](LEGACY_ARCHITECTURE.md) describes the input-only predecessor.

Detective's [Communicating Determinism](https://github.com/rohanvinaik/Detective/blob/main/docs/theory/COMMUNICATING_DETERMINISM.md) supplies the record design. Distinct remedies have distinct typed states. The loop consumes Detective's decision and keeps its evidence and qualifications through reissue and admission.


### Stage 22 — executable inquiry and compatible compiler bindings

Compiler-owned locals use collision-free public names, with allocation policy in the design basis; historical artifacts remain unchanged. A separately gated observer capability admits direct builtin ValueError with bounded positional arguments. Scan/merge and guard/compute reach returned and raised observations, and a guarded returned experiment passes the ordinary candidate bridge. Other exception capabilities remain named refusals. Inquiry format 3 requests inline source and retains recomputable exact static refusals under their policy basis. A repeated refused selection consumes budget without repeating execution; it is still selectable in that version. Runtime faults and resource residuals remain retryable. Full repair transcripts remain evidence while requests receive the existing diagnostic projection. Stage 23 adds decoding-time representation and exclusion, rather than attributing that stronger property to format 3.

The allocator, inquiry protocol and ValueError changes landed separately (`6b1e54c`, `38ac336`, `83ed6c9`). Their exact export gates passed respectively 2,632, 2,661 and 2,706 ordinary tests, plus 13 real-engine scenarios and five installed entry checks each. Required Ruff, import-origin and diff checks passed; whole-harness type checking remained advisory with findings. These are historical receipts, not current test counts.

#### Historical live build record

The [first evidence package](../experiments/fresh-campaign-20261113/INDEX.md) preserves byte-exact inputs, actual separate local confirmations, full wire records, preflights, selected source, certificates, independent acceptance and replay instruments. All runs used local `qwen3.5-4b`, temperature zero, design budget two, repair ceiling two, learning-question budget zero, taste enabled and repair rendering `record`. Inquiry budget and seed vary only as stated. Each completed run had no recorded within-run drift. These are single observations, not a reliability estimate; a token total with a fault is partial.

| Source / task / seed | Inquiry | Calls | Output tokens | Process seconds | Result |
|---|---:|---:|---:|---:|---|
| `8bf5eee`, RLE, empty | 0 | 8 | 6,351 | 204.664 | Finite construction revision; unresolved |
| `8bf5eee`, RLE, empty | 2 | 4 | 1,964 | 70.576 | Admitted; 1,601 independent cases passed |
| `8bf5eee`, splitting, empty | 0 | 2 | 6,144 | 158.788 | Reply budget exhausted |
| `8bf5eee`, splitting, empty | 2 | 4 | At least 8,192 | 460.834 | Transport fault, then reply budget exhausted |
| Retained comparison, RLE, three rules | 0 | 8 | At least 4,385 | 379.583 | Transport fault; three private-name checks unobserved; unresolved |
| Retained comparison, RLE, three rules | 2 | 7 | 3,419 | 176.597 | Admitted; 1,601 independent cases passed |
| Reply-budget fix, splitting, empty | 2 | 4 | 6,378 | 155.551 | Two filename experiments refused; no candidate |
| `83ed6c9`, splitting, empty | 2 | 4 | 6,927 | 165.281 | Annotation then f-string refusal; no candidate |
| `83ed6c9`, RLE, same three-rule seed | 2 | 4 | 1,691 | 62.735 | Admitted; 1,601 independent cases passed |

The seed consists of three actual resolved records from the earlier successful RLE run, SHA256 `6625f2840571a081340aa04e5c02043ed57266ef5fd3fdc13e943c8602aca423`. Each seeded run began from those same bytes; it did not inherit another arm's additions. This was same-task reuse, not transfer. The first retained preflight made zero calls because an invocation identifier differed. Its subsequent narrowly named exception is historical evidence; stage 23 replaces that practice with a written volatile-identifier policy.

The reply-budget change (`d1515a6`) lets a double-truncated representation reach bounded inquiry without treating the partial reply as behaviorally wrong. Its gate passed 2,619 ordinary tests and the same scenario/entry checks. The post-fix split run selected `split_escaped.py` twice. The observer refused both as attributes; no code was admitted and no held-out acceptance ran. Its two inquiry requests spent 16,207 prompt tokens for 234 output tokens. Compact rendering is therefore a separate experimental factor, not an assumed cause or a simultaneous treatment in the transfer comparison.

The [later evidence package](../experiments/inquiry-progress-20261113/INDEX.md) freezes the `83ed6c9` diagnostic and historical replay. Two preflights made zero generation calls because Python package discovery exposed a different number of distribution rows. The launcher restored the original search-path arrangement; no comparison rule, model, dependency or contract was changed. The third launch completed. Its snapshot did not measure historical third-party installed-file bytes, so matching package metadata is not a claim about those bytes.

In that run the splitter's two AST replies truncated at 2,048/4,096 tokens. It then revised an unsupported annotation and added a concrete call, but retained an unsupported f-string: two tool constraints, no fact. RLE's initial writer failed `bad_reply:scope:i`; its revised inquiry explicitly referenced the first hypothesis, returned a concrete result, and supplied its exact body through the compiler bridge. Fresh checks at all three retained points were compatible. Both hypotheses remained proposed; compatibility with one check was not promoted to a universal claim. The final ledger held six records, with no candidate eliminated. Neither task repeated an identical inquiry, so live exact-repeat suppression was not exercised.

RLE acceptance comprised 1,093 exhaustive short cases, eight long/large boundaries, 300 seeded lists and 200 seeded runs. Its certificate retained seven candidate-equivalent survivors and two crash-only distinctions. Taste reported an AMBIGUOUS seam and the model chose leave. Those results establish autonomous candidate recovery, consumed retention and hypothesis lineage, but no causal retention benefit or taste improvement. Optional taste guidance remains part of the workflow; lack of an intervention does not establish lack of value.

The historical failed scan/merge candidate was separately replayed at its same three points. A verified compiler-only alpha-renaming changed no signature, premise, hole algorithm or original artifact. All three points then raised TypeError and the destination decider contradicted the return obligation. Stage 23 replaces that replay-specific transformation with a production provenance bridge. Neither transformation supplies a better algorithm.

Earlier construction/candidate mechanisms (`d348940`, `d01a321`, `0806071`, `8bf5eee`) each received their own exact export gate. The controller gate passed 2,606 ordinary tests and the same 13 scenarios/five entry checks. Its live finite construction revision remained unresolved. The controller contract is in [PROJECT_CONTROLLER.md](PROJECT_CONTROLLER.md); semantic authoring unification, useful adaptive questions on fresh tasks, warranted broader transfer, measured taste benefit and stage 20's multi-module acceptance remain separate completion obligations. Acceptance data is never fed back into a measured build.

### Stage 23 — represented friction and the first matched transfer campaign

The owner's next instruction is: “Check the fixes without live calls first.” SSL and the engineering contract are the instruments; recorded refused/unobserved experiments and the current production consumers are the specimens. The pass first makes compiler provenance, executable request structure and exact refusal exclusions explicit. It preserves confirmed intent, the closed observer, runtime identity and ordinary admission. It does not broaden private-name permission or silently repair an algorithm. The public-name allocator already landed in stage 22 remains valid; historical compiler bindings need attested compatibility, not prefix trust.

The observer bridge must attest exactly the bindings generated by the declared compiler construction and bind that evidence to the contract/source. Unattested private names, forged provenance, stale source and private attributes remain refused. Both retained-point observations and inquiry retention must consume the same representation rather than diverging into separate permissions.

Experiment requests must represent a function definition, its fixed interface and a concrete invocation. The actual decoding form must exclude filenames; post-hoc rejection alone is insufficient. The chosen compact representation must state what the schema guarantees and what remains a compiler/observer check. Existing source/fact/candidate provenance remains available. Exact deterministic refusals become exclusions in the next request's decoding representation, with a plain-language remedy. Changed scope invalidates exclusions; transient faults stay retryable. Post-decode validation remains a second boundary, never the sole claimed pruning mechanism.

Prompt compaction is a separate opt-in factor. Freeze the current repair rendering as the baseline, retain the complete raw evidence and record which representation was shown. Do not attribute a simultaneous representation-and-prompt change to either factor individually.

Before any live generation, inventory all refused/unobserved experiments from the recorded campaigns. Replay immutable original replies through the baseline and revised representation/observer, retaining input and source hashes, provenance transformations, named residuals and per-class transitions to observations. A decoding constraint cannot retroactively turn a filename into an algorithm; record it as excluded, not rescued. Count actual observations separately from excluded malformed proposals, contradiction decisions and delivered programs. These are deterministic mechanism tests, not model capability evidence.

The transfer campaign uses related but different donor/recipient tasks, including encoding/decoding, merged/uncovered intervals and escaped splitting/joining. Prepare six to ten recipients with frozen contracts and independent acceptance. Compare empty memory, relevant retained rules and valid irrelevant sham memory; match declared memory size and report actual token exposure. Fresh destination premises own every decision. Fix inquiry budget, repair render, model identity, temperature, contracts, bounds and measures before calls: checked admission plus independent acceptance; writer calls/tokens to delivery; and candidates eliminated by retained rules. Report faults and unsuccessful cells explicitly. Temperature zero is a sampling setting, not a determinism guarantee or a substitute for uncertainty about a small task set.

The environment policy will exclude enumerated volatile invocation identifiers from comparison while retaining their hashed raw inventory; stable configuration remains bound. No incident-specific waiver substitutes for that written policy. Live inference, full exact-tree gates and heavy engine measurements stay serialized.

Parallel file ownership is assigned before edits: observer/provenance; request schema and local-call validation; refusal exclusions and render helpers. Shared inquiry integration has one owner. Independent later lanes unify the authoring semantic cross-check and prepare stage 20's multi-module brief, contracts and independent acceptance. All lanes use main and leave landing to the integrator. Module docstrings freeze their interfaces before implementation, and each mechanism receives its own exact-tree gate.

Documentation consolidation belongs to this pass: ARCHITECTURE owns the current map and build record; evidence remains in versioned receipts/packages. Fold duplicated completion narratives here, preserve links with short relocation notices, and retain distinct theory, interfaces and runbooks rather than creating another packet.

#### 23a. Refusal feedback and an independent compact-render factor

`inquiry_render` supplies two pure projections for the request compiler. The default repair projection preserves the existing field selection exactly. The optional compact projection bounds diagnostics and records omissions by original path, serialized size and digest; the complete repair remains in the inquiry transcript. It is not enabled for the transfer comparison. The refusal projection accepts only scope-matched, already revalidated static tool constraints and returns exact operation/source exclusions with plain-language remedies. It rejects stale or malformed constraint collections as a whole and keeps runtime faults retryable. The schema compiler, added next, owns actual decoding-time enforcement; this helper alone makes no pruning claim. Authored tests cover baseline compatibility, nonmutation, type distinctions, boundary omissions, malformed inputs, scope changes and transient outcomes. Exact-tree gate receipts live under `.detective/landing/gates/20-inquiry-render/`.


#### 23b. Attested compiler bindings at the observation boundary

`observer_bindings.prepare` reconstructs the declared catalogue expansion and current or historical deterministic allocator, recovers the typed hole assignment from the proposed source, and verifies that ordinary `contract.fill` produces the exact function AST. It then renders only those verified private local bindings as capture-free public names. The attestation binds contract, target, scaffold, allocator, original source and executed source. Revalidation recomputes it; a name prefix or supplied assertion grants no permission. The closed observer grammar is unchanged.

Fresh retained-point checks consume this representation before execution and retain both the actual observation and original/rendered provenance. Inquiry harvesting validates the same representation before retaining a returned point; ledger restoration rejects forged attestations. Arbitrary private names, private arguments/attributes, altered fixed scaffold statements, invalid holes, stale source or contract identities remain refused. Public compiler source is byte-preserved. Behavioral authority still belongs to the destination premises. The separate inquiry request integration must bind these representation functions into its runtime identity and store facts under the actual executed source. Authored tests exercise both production learning paths and adversarial provenance cases. Exact-tree gate receipts live under `.detective/landing/gates/21-observer-bindings-r4/`.

The first provenance export stopped at three assertions that still required the historical private-name refusal. The revised obligations require a witnessed result through verified rendering, preserve the original artifact, and separately require raw private-name source and private user parameters to remain refused. No production rule was weakened to satisfy the gate.

#### 23c. Executable request envelopes and exact refusal pruning

Inquiry format 4 compiles the actual local-call decoding form through `inquiry_schema.request`. Execute selections contain a complete definition beginning with the fixed compiler header and a target-call field; the harness appends the result assignment. Filenames and interface changes cannot inhabit that envelope. The compiler still owns syntax diagnostics, and literal-argument and closed-observer checks remain separate. This is a constrained source channel, not a claim that the schema proves Python semantics.

The schema uses an explicitly marked canonical-JSON wire-pattern dialect for Ollama's native converter. Ordinary decoded-value regex semantics would not enforce this boundary. Positive complement patterns exclude an exact definition/call pair while retaining changed calls and bodies. Balanced branches, disjoint length ranges and bounded repetitions keep the form within the tested backend limits; oversized forms return named residuals. Non-Ollama transports refuse this dialect before sending a request. The native converter/parser check covers 836 finite adversarial cases with zero mismatches or warnings, bound to the schema source digest; it does not test live routing, tokenization or model capability.

Deterministic observer refusals and representation refusals retain separate evidence. Restoration recomputes each refusal under its current policy, frame and basis. A compiler-binding rendering stores its attestation beside the actual executed source; pruning its original request spelling requires fresh same-basis validation. Cross-basis reuse grants no private-name permission or original-spelling exclusion. Runtime faults remain retryable. The full repair transcript remains on disk; the matched transfer campaign keeps the existing `record` projection, so compact rendering is not a simultaneous treatment.

The schema mechanism's unsuccessful exports remain under `.detective/landing/gates/22-inquiry-schema*/`; the first integrated gate under `.detective/landing/gates/26-inquiry-schema/` was invalidated by engine drift, and the revised gate is `.detective/landing/gates/28-inquiry-schema/`. Its first full gate passed 2,820 ordinary tests and failed 44 legacy raw-execute fixtures in the append, progress and ValueError suites; it stopped before scenarios. Those failures require migration to the new protocol while preserving their observer obligations, not a production grammar relaxation. The resumed pass detected a dependency jump from Detective `91cc3fb` to `f272a92` (81 commits) and Wesker `2fbd029` to `2e4865b` (55 commits). New receipts bind the current imported engine sources. Earlier gates and live observations retain their historical engine identities; no result is silently transferred across this change. Deterministic corpus replay and the new engine gate must finish before any live comparison.


#### 23d. Current-engine boundary witnesses and certificate qualifications

The final integrated schema gate passed on commit `24a35b8`: 2,933 ordinary tests, 13 real-engine/scripted-model scenarios and all five installed entry points. Detective `54bfc22` and Wesker `40756f4` remained source-identical throughout gate 28. The harness-wide type pass remains advisory and reports existing findings. The mechanism is landed; this gate is not live capability evidence.

The second schema export passed 2,867 ordinary tests and all five installed entry points, then failed S1 and S9 in the real-engine suite (11 passed, two failed). Detective now retains a BOUNDARY pin containing two literal calls and an inequality, without single-value golden data. The existing junction cannot read that form and escalates `intent:unread`; it does not admit the wrong implementation. This is an adapter mismatch, separate from request decoding.

The compatibility change is planned before implementation: recognize only the exact two-assignment boundary form for the expected target, and only after Detective's verified store renders byte-for-byte to the certified pin. Execute the ordered calls through Detective's bounded observer, snapshot each actual result from its invocation, and emit separate premise records with source/property/pin provenance and an explicit fresh-observation origin. No return value is inferred from the inequality. Unsupported forms, outcomes, target mismatches and observation failures remain named unread residuals. Existing premise decisions and ordinary reissue/admission consume the point records; the cross-call relation remains separately recorded. Regression obligations retain S1/S9's contradiction at the boundary, reissue and admission, plus adversarial malformed forms and unavailable outcomes.

The certificate placement adapter now passes every recorded conditional mutation floor to the updated engine writer. Historical absence remains distinct from an explicit empty floor; malformed floor data across all supplied labels refuses before any write. Other modules' labels survive cleanup, and admission keeps its existing rollback behavior. Nine actual-engine tests cover floor contents/order, legacy absence, empty floors, malformed values and preservation of unrelated labels. The exact-tree gate is `.detective/landing/gates/25-certificate-floor/`. This preserves certificate qualifications without changing admission policy; validation of unrelated label fields and legacy cut-reason normalization remain unchanged.

The worker uses the canonical owner import with Detective's suite path policy under the bounded write guard. It isolates bytecode reads in a fresh empty cache directory while disabling writes, leaving project caches untouched. Direct use of the engine loader was rejected by the focused test because its stale-bytecode purge attempts a filesystem write even when the cache is absent. This loading adjustment preserves the ordinary compiler and the same bounded outcome observer.

The focused bridge verification passes 70 checks (56 new and 14 existing junction checks), including actual engine observation, premise contradiction, derived repair and learning retention. The bridge remains limited to the two direct literal-call boundary form and bounded built-in literal returns; other relations and raised outcomes retain named residuals. The full bridge-only export gate is recorded under `.detective/landing/gates/24-boundary-witness/`.

The bridge-only gate begins with Detective `f272a92` and Wesker `40756f4`; Wesker advanced another 13 commits before that gate started. Its receipt binds the imported engine package sources before and after the run. A dependency change during a gate invalidates the receipt, even if tests pass. These identities qualify that verification and do not rewrite earlier replay or test identities.



A later engine advance invalidated the first integrated schema gate: Detective changed during the run from `f272a92` to `54bfc22`, and the ordinary suite ended with 2,916 passes and 16 failures before scenarios. Detective removed the unused `ExecutableProperty.confidence` and `source_lenses` fields while preserving old stored-pin loading and the executable renderer. The junction's fixed metadata reads then failed, causing a file-reader fallback; direct fixture construction also rejected the retired keywords. Gate 26 is failed and its candidate remains unlanded.

The follow-on compatibility change projects only the current executable property fields and provenance used by this boundary: category, setup, assertion, preconditions, oracle requirement, function/mutant identity and golden case. Historical raw rows keep their old metadata; the current engine reader owns their migration. Confidence and lens labels supply no return value or intent verdict. An actual-worker regression requires old JSON containing both retired keys to retain its bytes while still producing the same fresh observations through the current reader. Observation grammar, bounded execution and premise decisions are unchanged. Its separate gate is `.detective/landing/gates/27-property-metadata/`.

#### 23e. Matched transfer instrument and launch clearance

The versioned campaign package is `experiments/transfer-20261113/`; `PLAN.md` fixes the conditions before generation. Thirteen proposed contracts receive separate actual local confirmation calls. Five donor builds supply only their own observed code, including failed candidates whose outcomes the donor premises resolve. Six distinct recipients each run with empty, relevant and unrelated sham memory, in task-major counterbalanced order. No recipient feeds another arm. The three predeclared training points per family are experiment inputs, not autonomous question selections; shortages remain explicit and no reference implementation supplies a seed. The inverse tasks are compatibility probes, not claimed deliveries or output-to-input transport.

The campaign fixes `qwen3.5-4b`, temperature zero, design budget two, repair ceiling two, inquiry budget two, learning-question budget zero, the existing repair record projection and taste enabled. Independent held-out acceptance runs only on the checked selected source and never supplies prompts or repair evidence. The writer's visible learning context and actual token counters are measured separately from ledger size.

Launch clearance binds the passed production source, deterministic replay corpus/results, native decoding evidence and three backend binaries. It additionally requires the exact engine import origins, revisions and complete package source inventories from that verification basis. Resolution uses the configured engine interpreter and Python path. Initial mismatch refuses before generation; every stage compares snapshots before and after execution. The written environment policy excludes only enumerated volatile invocation identifiers while retaining their hashed inventory. No incident-specific waiver or automatic retry changes a comparison condition.

The summary instrument reports every declared cell, including absent, refused, faulted and unresolved cells. Checked admission plus independent acceptance is the delivery measure. Writer/all-role calls and tokens retain missing-counter and no-call states. Actual checked retained-rule contradictions supply elimination counts; candidate identity includes the construction-contract digest, target function and typed reply, so repeated checks and different constructions are not conflated. Inquiry returns, refusals, reuse, explicit revisions and candidate bridges remain separate records. Per-arm totals and paired task outcomes are descriptive; a capability or causal claim needs the recorded exposure and mechanism, not simply a larger memory.

Pre-launch review closed two acceptance boundaries before freezing the live plan. Expected built-in exceptions are checked by class identity, so a user-defined namesake cannot impersonate one. A worker's `passed` label must carry a complete, internally consistent census matching the independently constructed cases and classes; missing or malformed counts are unresolved, never delivery. All 17 regressions that failed against the earlier instrument pass after correction, within 63 fixture tests. The before/after receipts are in `experiments/transfer-20261113/evidence/acceptance-boundaries.json` and its archive; the separate full gate is `.detective/landing/gates/30-acceptance-boundaries/`. These changes qualify the acceptance instrument without changing any of the 41 protected brief, contract, form, training-input or case-definition files, or the campaign conditions.

The new engine reader and report are measurement instruments, not additions to the model's reasoning policy. Their synthetic tests establish instrumentation behavior only. Full live results and the final zero-call replay identities belong to this build record after the scheduled campaign closes.

The owner confirmed that engine updates continue in the background. The comparison therefore uses a fixed measurement export of the exact gated Uroboros tree with read-only Detective `54bfc22` and Wesker `40756f4` source archives beside it. Their package bytes match gate 28; export origins and all engine source identities are bound again by the campaign gate and clearance. Implementation continues on main in the original repositories. Background changes there cannot silently substitute a different instrument between arms. Changes to the actual measurement exports still refuse the run.

The final no-model replay is retained in `experiments/friction-20261113/`: `baseline-final.json`, `revised-final.json` and computed `summary.json` share that fixed engine basis. Of 20 inquiry episodes, nine baseline observations persist, three refusals become observations, seven malformed requests are excluded and one f-string refusal remains. All three previously unobserved learning checks become observations. The separate `provenance-final.json` reproduces three actual `TypeError` contradictions from the historical candidate and retained points without editing the algorithm or premises. The native evidence manifest and its three linked binaries were rechecked; the source-bound 836-case native result remains a finite decoding test, not live inference. Earlier unsuccessful and superseded receipts remain in the evidence package.

The closed 4B campaign is retained in [`results/local4b-transfer-01`](../experiments/transfer-20261113/results/local4b-transfer-01/manifest.json), with its computed [`summary.json`](../experiments/transfer-20261113/results/local4b-transfer-01/summary.json). All 13 contracts were independently confirmed, all 18 scheduled recipient cells finished, and all recorded cell conditions matched. The run recorded 165 returned model calls and two 180-second transport timeouts, both in `run_lengths`' sham arm. Its 1,372 archived files preserve the raw calls, contracts, observations, seeds and environment records. The launch gates are preserved in `experiments/transfer-20261113/evidence/launch-gates.json` and its archive.

| Recipient arm (six tasks each) | Delivered | No selected code | Writer calls | Distinct candidates eliminated by retained checks |
|---|---:|---:|---:|---:|
| Empty | 0 | 6 | 17 | 0 |
| Relevant | 0 | 6 | 16 | 1 |
| Sham | 0 | 6 | 18 | 1 |

These are failed delivery attempts, not 18 failed independent acceptance executions: no recipient supplied selected code to that checker. Costs describe attempts; there is no cost-to-delivery measurement. The two faulting calls have missing token counters, which remain missing in the summary. No recipient reached the post-admission taste pass.

Exposure was narrower than the planned task census. Only the run family acquired three relevant and three matched sham rules. The other four recipients had zero matched seed exposure because their donors supplied no eligible relevant observations; their cells cannot test transfer benefit. In `consecutive_run_count`, both relevant and sham points produced three fresh `TypeError` contradictions and eliminated one candidate per arm. The destination premises expected integer results; the selected scan/merge scaffold instead unpacked input integers as pairs. This is live cross-task constraint application without the earlier private-name refusal, but no relevance-specific elimination or delivery advantage. Inquiry produced compiler observations and explicit revision links, but its compiled function bodies remained excluded by the old bridge. The campaign does not measure autonomous question selection: its training points were predeclared and its learning-question budget was zero.

The next capability measurement must use the separately gated bridge below, verify donor acquisition and actual seed exposure, and retain the same distinction between source reuse, candidate elimination and delivery. Prompt compaction remains its own factor. This closed campaign is never resumed or rewritten to include the fix.

#### 23f. Compiled source as an unverified construction

The first matched campaign completed unchanged on the `89724b0` measurement export. Its RLE donor produced a complete function through `compile`, then reused that syntax observation. The production bridge excluded it as `inquiry_candidate:not_returned_execute` before body extraction. A separate pure translation probe of the unchanged recorded source passed the existing frame, body, renaming and ordinary fill checks; it did not execute, admit or inject that candidate into the campaign.

The follow-on change accepts a successful compile fact as a source of an unverified whole-body proposal, alongside the existing returned execute facts. The same current-basis validation, bounded execution grammar, fixed interface, capture-free local renaming, ordinary fill, rejected-reply exclusion, fresh learning checks and admission remain mandatory. Compile evidence still means syntax acceptance only; it supplies no runtime observation or retained behavioral rule. Provenance must distinguish its operation and observation standing. Unsupported, refused, stale and malformed facts remain unavailable. A wrong but compiling body must reach ordinary rejection, never delivery by syntax alone.

Implementation and focused non-engine tests may proceed on main while the campaign reads its fixed export. Full gates and any follow-on live calls wait until that campaign closes. Its results cannot be attributed to this subsequent change.

The implemented selector accepts `compile/compiled` and `execute/returned` facts after the unchanged knowledge validation; provenance records both operation and observation status. Focused verification passed 68 bridge/line checks and 13 shared reply-budget checks, using scripted model and engine records where needed. A compiling division-by-zero body remains only a proposal; compile facts still supply no behavioral learning. Regressions require ordinary admission refusal and a fresh retained-rule contradiction to reject compiled proposals. The exact recorded RLE source also reaches ordinary fill without execution. These are mechanism checks, not live delivery results.

A separate paired translation replay of all 11 closed donor inquiry reports changed six selections from unavailable to proposed, representing four distinct source bodies; five remained unavailable. The reports, reopened contract basis and original rejected replies were held fixed. Four residuals are unsupported construction shapes; escaped splitting still fails the closed raise policy. Interval merging selects an earlier body after the later lambda-bearing body is refused; selection does not assert that the earlier algorithm is correct. `experiments/transfer-20261113/evidence/compiled-proposals.json` and its archive bind the original reports, instrument and both implementations. No model call, runtime observation, learning decision or admission ran in this diagnostic.

The exact-tree landing gate for this change is recorded under `.detective/landing/gates/31-compiled-candidates-r2/`: `receipt.json` binds the candidate commit, required `scripts/ci_local.sh` result, installed entry checks, source identity and before/after engine inventories. The first attempt remains under `31-compiled-candidates/`; it stopped at a test import-formatting error before the suite ran. The harness type pass remains advisory and separately reported. Landing requires a passed receipt with unchanged source and engines. This gate verifies integration; live delivery improvement from compiled proposals remains unmeasured.

#### 23g. Live compiled proposals and donor readiness (probe closed; comparison pending)

The next pass first tests the landed `998d268` bridge with the local 4B on the five existing donor briefs. It retains the same model, temperature, contracts, budgets, repair rendering and fixed engine sources. A fresh zero-call replay and launch clearance bind this implementation before generation. The existing campaign's confirmation, installed project command, wire capture, candidate collection and seed worker remain the instruments; a separate donor probe records their results without launching recipient cells.

Donor delivery and seed readiness are distinct. Independent acceptance may examine a checked selected donor but supplies no model feedback or training answers. A failed donor may still supply a valid resolved distinction. Each family must acquire three distinct relevant and three sham rules from actual donor candidates, and the proposed recipient frames must map all three points, before the next full matched comparison is launched. Mapping alone does not establish a recipient verdict: every application still requires fresh observation and that recipient's confirmed premises. Missing code, refused observations, incomplete seeds and unmapped points remain named prerequisites, not padded evidence.

The donor probe uses immutable output directories and source/engine/runtime snapshots around each stage. Any measured harness defect is repaired on main as a separate gated mechanism with its own replay; changed code requires a new probe. The subsequent comparison starts fresh, including independent confirmations and donor acquisition, rather than treating probe recipients or acceptance results as training. All 18 recipient cells retain the original conditions and predeclared measures. Full gates, heavy engine checks and live calls remain serialized, and the closed first campaign remains unchanged.

The comparison now consumes `donor_readiness.assess(families, memories, recipients)` after acquisition and before recipient generation. The pure helper revalidates ledgers, their declared donor functions, distinct points and all twelve nonempty arm/recipient mappings. It distinguishes missing measurements from measured zero exposure and requires no donor admission. The runner reads the same bytes it hashes, records the decision as a snapshot-bound stage, and refuses `transfer:seeds_unready` before spending recipient calls. The readiness record also binds the recipient contract bytes. Each later cell copies both its rechecked seed and that exact confirmed contract, refusing changed frames before generation. Source identities and file access remain runner-owned; the helper performs no execution or I/O. Scripted entry-point checks cover all 18 independent copies when ready and no recipient calls when unready, plus changed-seed refusal. These establish instrument behavior, not transfer benefit.

The completed `local4b-donors-01` probe used the landed `998d268` export and the fixed engines. All five independent confirmations succeeded and every stage snapshot matched. RLE, list length and character count passed checked admission and respectively 669, 1,428 and 600 held-out acceptance cases. Interval merging and escaped splitting supplied no checked selected source, so acceptance did not run for them. RLE's delivered body came from a `compile/compiled` fact through the new bridge. The failed interval donor nevertheless supplied three resolved relevant rules. Runs and intervals each acquired three rules per arm and mapped all three points to both recipients. Escaping acquired zero relevant rules against three available sham rules, leaving zero matched exposure. This is a concrete remaining prerequisite, so no recipient comparison was launched.

The immutable evidence is `experiments/transfer-20261113/results/local4b-donors-01/`: a verified 632-file archive, its SHA256 inventory, computed donor/seed summary and a separate zero-call replay through the new readiness helper against the recorded seed bytes. Its archive hash is `50913630aaf699f45c665b3a036136b06a2d634fef3c38077154078d08e56000`. The compiled bridge now has live delivery evidence; a relevant-memory advantage remains unmeasured. The readiness change and this record use the exact-tree gate under `.detective/landing/gates/32-donor-readiness-r3/`; landing requires passed source, engine and instrument checks. The first `32-donor-readiness` attempt passed the product gate but stopped at experimental test collection because a new test fixture import lacked the repository root under the pytest console entry point. Its failed receipt remains intact; the second attempt stopped at unused lint directives before running tests. The third exact-tree attempt includes the explicit test setup with those directives removed. This change affects comparison orchestration, not the model's construction algorithm or budgets.

#### 23h. Construction feedback inside bounded inquiry (implemented; live probe closed)

The first live compiled-donor probe again produced escaped-split functions that compile but cannot cross the bridge because their raises violate the existing execution policy. The two-call inquiry loop currently finishes before the selector names that residual; its next request cannot use the result. The pass will expose the same pure bridge feasibility check between inquiry episodes, before the next model call, and carry final bridge residuals into the ordinary repair context. The live source and exact refusal remain evidence; no reference implementation or acceptance answer enters the prompt.

The feedback has construction standing only: a compile fact stays a compile fact, and a bridge refusal does not become a behavioral contradiction. The same fixed target, closed execution policy, ordinary fill, rejected-reply rules and call budget remain authoritative. Unsupported source shapes receive named, plain-language remedies; this pass does not widen the language or add retries. Interfaces must be frozen in module docstrings before implementation. Adversarial tests must prove the next actual request contains the current residual, stale construction feedback is not restored as authority, compiler facts remain unchanged, and a source revised within the existing budget still crosses ordinary checking. Replay the recorded escaped-split replies through the new feedback path before a new live probe; model improvement remains unmeasured until that probe.

The implemented inquiry loop calls the existing selector after validating restored facts and after each observation, using the current contract and rejected replies. `inquiry_candidate.feedback(candidate_result)` supplies construction-only remedies before the next request; the final selector result also reaches every writer repair rendering through the existing nested inquiry payload. No observer constraint or new schema exclusion is derived from this projection, and stored feedback is ignored when restoring evidence. The execution-policy reminder explicitly names its first-refusal limit and the remaining body restrictions.

The final focused tree passed 354 inquiry, learning, bridge and line checks. A zero-model replay used the two original escaped-split response bodies unchanged: both remained compile facts with `executed: false`, no observer constraints were added, and the second request acquired the current raise-policy feedback. The final candidate correctly remained unavailable. `experiments/transfer-20261113/evidence/construction-feedback.json` and its archive retain the original report, replay program, transcript and source-bound receipt. This establishes feedback delivery, not model response or seed utility. The exact-tree gate is `.detective/landing/gates/33-construction-feedback/`; a fresh fixed-engine replay and launch clearance must precede the next live donor probe.

The fresh `local4b-donors-02` probe ran on the landed `04de7f5` export after its passed exact-tree gate and fresh zero-call replay. Its five donor confirmations succeeded; all 21 recorded stage comparisons matched. RLE, list length and character count again supplied checked source and passed 669, 1,428 and 600 independent cases respectively. Interval merging and escaped splitting delivered no code. There were 37 captured calls including confirmations; a transport timeout in interval generation remained recorded. Runs and intervals each acquired three relevant and three sham rules. Escaping acquired zero relevant rules, so readiness stopped the driver before recipient generation.

The second actual escaping inquiry request carried the first source's construction feedback. The model explicitly revised its hypothesis and removed the f-string, but retained `raise TypeError(...)` and string `.join(...)` calls. Both observations remained successful compilation with no execution, and neither source crossed the bridge. This is observed partial revision after feedback, without an experimental comparison establishing that feedback caused it or produced usable knowledge. The failed writer's malformed/truncated responses supplied no alternative candidate for seed acquisition.

The immutable record is [donor probe 02](../experiments/transfer-20261113/results/local4b-donors-02/summary.json), with 637 hash-verified archived files and a separate zero-call readiness check of the acquired bytes and recipient frames. Archive SHA256: `cc0aa0bf704109eff68755f2fb74be53208b7f75170d1d4dbcaaf8889b3edf45`. The full matched comparison remains pending; the missing escaping exposure is not a negative learning result.

#### 23i. Locate construction refusals in the proposed source (implemented; live probe closed)

The completed `local4b-donors-02` probe on `04de7f5` again acquired three relevant and three sham rules for runs and intervals, but zero relevant escaping rules. No recipient comparison launched. Both escaping experiments compiled; the second explicitly revised the first and removed its f-string while retaining the unsupported `raise TypeError(...)` and string `.join(...)` calls. Construction feedback reached that next request, but named only the first general policy code, without its offending source location. This is partial channel revision, not a usable seed or behavioral correction.

Pass: expose the existing policy's located source diagnostics through the already wired construction feedback. The grammar, first-refusal decision, candidate admission, confirmed contracts, inquiry budgets, prompt rendering mode and experimental conditions stay fixed. The node-policy checks will have one canonical producer: their ordered failures feed the existing first-code API and a bounded diagnostic projection. Each diagnostic names the actual node, line/column and exact source segment where available; neither the projector nor a model explanation edits source or supplies an intended implementation. Whole-source preflight failures retain named codes when a node cannot be located. Restored feedback remains non-authoritative.

Production path: inquiry selector -> current execution-policy diagnostics -> candidate residual -> existing inquiry/repair feedback -> next bounded call. Freeze interfaces in module docstrings, inspect the existing expression/execute/static-refusal consumers, and preserve their decisions. Test null/malformed and size boundaries, direct ValueError and append context, multiple independent refusal sites, source identity and the actual second request. Replay recorded donor sources without model calls and compare all prior first-code decisions before any new live probe. New diagnostics are construction evidence only; compile facts do not become behavioral rules. The exact-tree gate and a new identified donor probe must precede the still-pending full matched comparison. Archive the closed probe unchanged; do not resume it or pad its missing seeds.

The implementation shares execution preflight and ordered node failures between the existing first-code policies and `execution_diagnostics`. Candidate feedback validates and retains the bounded source report, with existing remedies beside each location. The focused consumer suite passed 464 tests; the changed files passed Ruff and the advisory type check. A static replay of all 30 rendered inquiry episodes in the two closed donor probes compared both execution and expression decisions: all 60 remained identical, across 12 distinct source bodies. The new report locates the second escaped-split source's TypeError and both join sites without executing it. [The replay inventory](../experiments/transfer-20261113/evidence/located-policy.json) binds original reports, before/after source, tests and replay program; it records zero model and candidate-runtime calls. The exact-tree gate is `.detective/landing/gates/34-located-policy/`. Landing and a fresh live probe require that gate to pass with stable sources and engines. This changes diagnostic detail; live seed benefit remains unmeasured.

Commit `689268e` passed 3,019 ordinary tests, all five installed entry checks, 13 real-engine/scripted-model scenarios and 210 measurement tests on its exact export; source and engine inventories were stable. The whole-harness type advisory was byte-identical to the preceding gate, and the changed files and measurement package passed their separate type checks. The fresh `local4b-donors-03` probe then completed all 21 stages with matching model, server and engine identities. All five confirmations succeeded. RLE, list length and character count again passed checked admission and their 669, 1,428 and 600 independent cases; interval merging and escaped splitting delivered no code. The probe captured 38 calls including confirmations, with no transport faults.

Runs and intervals again supplied three relevant and three sham rules; escaping supplied zero relevant against three available sham rules. The separate readiness helper checked the acquired bytes, declared donors and proposed recipient frames, then stopped comparison alongside the probe's own readiness check. The second escaping source removed both the TypeError raise and the f-string and retained only the two unsupported joins. That is partial source revision after located feedback, not a causal benefit estimate or a resolved behavioral rule. [The closed probe record](../experiments/transfer-20261113/results/local4b-donors-03/summary.json) preserves 649 archived files (SHA256 `d08dc34ef0dda65197ee5f19909479bd5fa787f07dc7ef351e89f1fa6a8918d8`), including the independent readiness receipt and its instrument. No recipient cell ran.

#### 23j. Bounded direct string joining (implemented; subsequent probe closed)

The closed `local4b-donors-03` probe used the landed `689268e` located-diagnostic change. The second escaping source replaced TypeError with ValueError and removed the f-string. Its only remaining execution-policy failures are two direct `''.join(current_field)` calls. It still supplied no candidate or relevant seed, so both readiness checks stopped the driver before comparison. The original source, feedback and zero-exposure result remain archived unchanged under `experiments/transfer-20261113/results/local4b-donors-03/`.

Pass: add direct string joining as one explicit bounded capability, analogous to direct list append. This deliberately extends the declared grammar; it is not merely a different refusal message or a claim that the old grammar already allowed the program. A direct `.join` call must use one positional iterable argument, with no keyword or starred arguments, and its runtime receiver must be an exact builtin string. The supported iterable is an exact list, tuple or string whose elements are exact builtin strings. Unsupported receivers and iterable/item kinds retain named refusals; no arbitrary attribute lookup, extracted method, custom iterator, subclass dispatch or unbound descriptor is admitted. Preserve empty sequences, separators, Unicode, input ordering and non-mutation. Compute the prospective result length before allocating and enforce the worker's existing string and collection bounds. No algorithm or contract is rewritten.

Production path: the shared static node policy -> existing guarded worker Call transform -> private typed join helper -> existing observation, source bridge, fresh premise decisions and ordinary admission. Keep expression-only mode unchanged. Update the declared capability, remedies and policy identity together so older observation scope cannot masquerade as the new capability. Freeze interfaces before code; verify current callers and the second expression path. Test actual sandbox execution at empty/singleton, Unicode, type, arity, alias/non-mutation and exact allocation boundaries, plus forbidden attribute/method extraction and ordinary source-to-candidate checking. Replay the unchanged escaping donor sources and its frozen learning points before live calls, retaining returned/raised/refused and resolved/unknown separately. A fresh gate and measurement identity are required. The donor and full comparison retain their original model, contracts, budgets, repair rendering and acceptance separation; missing seeds are never supplied by hand.

The implementation uses policy `bounded-experiments/7`, a static `join_shape` decision, and private worker helpers that validate the exact receiver before evaluating the argument, then check iterable/item kinds and prospective allocation before builtin joining. This ordering was corrected during review: `(1).join(1 / 0)` must refuse the unsupported receiver rather than report a fabricated division exception. Valid string receivers still expose actual argument exceptions. Expression-only mode and all other method permissions stay unchanged. The focused suite passed 520 tests and the changed files passed the advisory type check. The first exact-tree gate, `.detective/landing/gates/35-bounded-join/`, stopped before tests on two test-only lint findings: intentional execution of trusted worker definitions and a deliberately failing subclass length method. The revised test explicitly attributes the trusted-code execution and raises AssertionError in the forbidden-dispatch sentinel. The corrected exact-tree gate is `.detective/landing/gates/35-bounded-join-r2/`; the failed receipt remains intact.

The [recorded-source replay](../experiments/transfer-20261113/evidence/bounded-join.json) keeps both original escaping sources and the confirmed contract unchanged. The first remains refused for its TypeError raise and yields zero rules. The second passes ordinary fill: its three predeclared points produce two returns and one ValueError; fresh destination-premise decisions are all entailed, offline retention yields three rules, and a fresh learning check is compatible. Compiler facts remain `executed: false`. This diagnostic used zero model calls and no acceptance input; its ledger is not a campaign seed. Fresh live acquisition is still required.

#### 23k. Validate append receivers before arguments (implemented; gate passed)

Review of the new join capability exposed the same ordering defect in existing append instrumentation. A real sandbox reproduction of `result = (1).append(1 / 0)` reports a raised ZeroDivisionError because the argument runs before the helper rejects the invalid receiver. That is not a Python observation of this source: method lookup would fail first. Within the closed observer, an unsupported receiver must instead retain its named refusal.

Pass: apply a private exact-list receiver check at the call's receiver-evaluation boundary before evaluating arguments, preserving each valid receiver and argument's single evaluation, order, aliases and existing capacity checks. Keep append arity/error behavior for admitted receivers, all static grammar and join behavior unchanged. The worker digest must invalidate old observation reuse. Verify actual public sandbox calls for invalid receivers with raising/side-effecting arguments and valid receivers with genuine argument exceptions, plus existing alias and size boundaries. This is a separate observational-correctness fix and gated commit, required before the fresh campaign; it supplies no algorithm, seed or additional model budget.

The worker now checks the exact list receiver before arguments, with its existing append value, arity and capacity checks afterward. All 30 outer function ASTs remain identical to the join-only baseline; the worker digest changes. A focused 331-test suite passed. [The paired sandbox record](../experiments/transfer-20261113/evidence/receiver-order.json) shows both invalid-receiver cases becoming `append_receiver` refusals with no observed fact, while a valid receiver's ZeroDivisionError and the once-only receiver/argument order retain identical outcomes. The final-worker replay of the unchanged escaping donor still yields three observed, entailed and retained points, with a compatible fresh check; the original TypeError-bearing source remains refused. These are zero-model diagnostics, not campaign seeds or deliveries. The separate exact-tree gate is `.detective/landing/gates/36-append-receiver-order/`; the fresh live run waits for both gates and a new launch clearance.

The two changes landed separately: `7bcd27b` after gate `35-bounded-join-r2`, then `c7cd969` after gate `36-append-receiver-order`. Their exact exports passed respectively 3,075 and 3,083 ordinary tests, all five installed entry checks, 13 integration scenarios and 210 measurement tests. Source and engine inventories remained stable. Whole-harness type checking retained its advisory failure; measurement-package type checking passed. The subsequent live runs used the final export, a fresh zero-call replay and new launch clearance, with the same fixed Detective/Wesker basis.

#### 23l. Usable donors and the second transfer comparison (closed)

The continuation completed the authorized pass: “Yes, continue from that exact point. Check the running process, finish the gate, verify the donor seeds, and complete the matched 4B comparison. Keep landing gated commits and updating the design and theory docs.” The SSL/Socratic design is the instrument; the frozen donor, recipient, request and acceptance records are the specimens. The claim ledger below separates observed mechanisms from the broader capability claim.

| Claim and kind | Scope and falsifier | Observed test/status |
|---|---|---|
| Usable retained distinctions — empirical | Declared donors, three families, six recipient frames; invalid, missing or unmappable rules defeat readiness | Both probe checks and the fresh campaign readiness passed; each nonempty arm has three distinct rules and mapped calls |
| Inquiry supplies a construction — empirical | Exact model source must reach the selected implementation through ordinary checking | Nine recipient deliveries trace from compiled inquiry source to checked admission and independent acceptance |
| Relevant memory improves delivery — experimental hypothesis | Compare the predeclared empty/relevant/sham cells, retaining condition violations and unresolved outcomes | No delivery advantage over empty memory established; one relevant cell is condition-invalid |
| Retained knowledge excludes alternatives — empirical | A fresh destination-premise contradiction must reject an identified candidate | One relevant-arm and three sham-arm candidates were excluded; these runs did not subsequently deliver |

The [donor-04 report](../experiments/transfer-20261113/results/local4b-donors-04/summary.json) records five successful independent confirmations, 21 matched stages and 44 captured calls. RLE, list length and character count passed checked admission and 669, 1,428 and 600 independent acceptance cases. Interval merging and escaped splitting delivered no code, but their actual candidates supplied resolved distinctions. All three families acquired three relevant and three sham rules. A separate pure readiness replay verified the acquired bytes, donor provenance and proposed recipient mappings before the full comparison started. The earlier offline join-replay ledger was never injected as a seed.

The [comparison-02 report](../experiments/transfer-20261113/results/local4b-transfer-02/summary.json) records thirteen fresh confirmations, five donor builds and seed acquisition, followed by all eighteen recipient cells under the original plan. Its readiness binds the six confirmed recipient frames and nine seed files; every cell receives its own rechecked copies. All 43 stage comparisons matched across 87 runtime snapshots. The campaign captured 167 calls: 13 confirmations, 47 donor calls and 107 recipient calls. A donor transport fault remains recorded. All recipient calls returned.

| Recipient | Empty memory | Relevant memory | Sham memory |
|---|---|---|---|
| `run_lengths` | Delivered, 669 cases | Delivered, 669 cases | Delivered, 669 cases |
| `consecutive_run_count` | Delivered, 669 cases | Delivered, 669 cases | Delivered, 669 cases |
| `uncovered_intervals` | Delivered, 757 cases | Unresolved; condition-invalid | Unresolved |
| `covered_length` | Delivered, 757 cases | Delivered, 757 cases | Unresolved |
| `field_count` | Unresolved | Unresolved | Unresolved |
| `field_lengths` | Unresolved | Unresolved | Unresolved |

“Delivered” requires checked admission and separate acceptance; all listed acceptance cases passed. The nine other cells supplied no checked selected code, so they are unresolved rather than acceptance failures. Certificates retain their recorded mutation-regime qualifications. All nine deliveries came through the compiled-source bridge with zero model calls in the selected play; the preceding writer and inquiry calls still count. Their optional taste passes retained the admitted baseline: seven recorded model choices to leave, one silent/clean read, and one constructive read ending `receipt_unavailable`. This demonstrates a functioning construction route, without an inquiry-off or taste-off contrast.

Relevant memory made 15 applicable point checks and two checked contradictions, eliminating one `field_lengths` candidate. Sham memory made 15 checks and nine contradictions, eliminating one candidate each for `covered_length`, `field_count` and `field_lengths`. Each elimination used the destination's premises; donor outputs did not become recipient answers. In the two `field_lengths` memory arms the bridge rejected the same wrong construction before play. Because the preceding writer had exhausted its representation budget, `execute_line.reissue` returned `refused:learning:contradicts`; the controller stopped at `design:unresolved` with no post-rejection model call. Constraint use is observed; productive recovery after that use remains a concrete residual.

Recipient attempt costs were 13/10/19 writer calls and 31/27/49 all-role calls for empty/relevant/sham. Writer prompt/output tokens were 34,802/35,824; 12,280/26,123; and 216,651/28,521 respectively. These totals include unresolved attempts and the invalid cell, and are not costs to successful delivery. The computed report retains matched delivered-pair costs, actual visible context sizes and per-call counters. Three rules per arm do not guarantee equal prompt sizes. The six deterministic-temperature task comparisons do not establish general reliability, and the fixed zero learning-question budget leaves autonomous next-question selection untested.

The invalid condition is exact: `08-uncovered_intervals-relevant/process/wire/call_0004.json` used temperature 0.1. The daemon judgment cassette's explicit setting overrides the profile's zero in `daemon._seat`; the wire recorder reported `transfer:temperature_changed`. Source and environment stability did not establish sampling-policy agreement. This cell remains in the archive with its cost and unknown delivery, and cannot support a matched effect estimate. No acceptance-informed retry or replacement cell was added.

The unchanged archives contain 671 donor-probe files and 2,338 comparison files, each verified against its SHA256 inventory and available originals. Their archive digests are `369b7e4d30e3756f7d2ecc2419e9858159225e21bfa1c09eeed27e71962443db` and `8b6e93c5ac444da17128dda07db797b0695e7688092086d659b878420a7a4e89`. The [verification supplement](../experiments/transfer-20261113/results/verification-04/manifest.json) retains the independent checks and the probe verifier whose hash was recorded but whose source bytes were omitted from the original archives. It supplements their provenance without rewriting them. This evidence/documentation change has its own exact-tree gate, `.detective/landing/gates/37-transfer-evidence/`.

#### 23m. Next pass from the recorded residuals (planned)

First, make a declared experiment sampling policy reach every model seat, including daemon judgment, while preserving the ordinary seat-specific defaults outside that explicit policy. Inspect both cassette precedence and direct-call paths; test actual outgoing requests at every role before another live comparison. A new campaign must record its new basis rather than relabel comparison 02.

Then trace the terminal learning rejection through the controller: a fresh counterexample must reach a remaining authorized revision opportunity, or the receipt must name why no opportunity remains. Replay the recorded `field_lengths` rejection before new calls. Preserve its exact contradiction, candidate identity, budgets and unknowns; do not loosen the observer or supply the correct implementation. A compact failure render remains a separate factor. These repairs address observed experiment control and recovery boundaries; they do not replace the still-open semantic cross-check, adaptive-question and multi-module construction stages above.
