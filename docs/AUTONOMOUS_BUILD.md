# The autonomous coding line

Implementation pass authorised 2026-11-12. The owner's objective is a person with a general idea arriving at a complete project through tiny locally hosted models, with coding, repair, and optional design improvement carried by the machine. This extends the third stage in [ARCHITECTURE.md](ARCHITECTURE.md); its current operating map is the authoritative production summary. This document preserves the pass contract and names the implemented interfaces, without upgrading planned or historical measurements to current capability.

## Pass brief

| Field | Contract |
|---|---|
| Objective | Connect brief derivation, bounded local choices, independent confirmation, persistent repair, and optional taste improvement through public commands. |
| Protected behavior | Exact decisions remain relative to confirmed premises. Detective's regime, named residuals, and certificate qualifications survive every adapter. Existing commands and authored contracts remain supported. |
| Permitted change | Implement missing connections and leaf decisions; retain pre-existing work in the shared tree. Work on main. |
| Workload | Authored examples, unfamiliar small briefs, repeated wrong fills, changed dependencies, malformed replies, and certified code with actionable taste findings. |
| Entry | `uroboros build` derives and confirms a supported brief; `uroboros line` starts with a contract. Stage 17 adds `uroboros learn` for an explicit project manifest. Model calls use the existing local wire. |
| Environment | Started at c639663 with existing repair-render and effects edits. The gate records interpreter, engine revisions, sandbox and source state. |
| Gate | `scripts/ci_local.sh`, installed command checks, adversarial integration scenarios, then actual local-model campaigns with retained requests and results. |
| Unknowns | Live convergence, deterministic brief coverage, local confirmation reliability, and taste payoff are measured separately. Scripted models establish routing, never model capability. |

## Completion contract

The engineering target is an unattended run after the initial brief. A complete output carries the declared project files, executable intent obligations, current per-function certificates, and the exact regime and remaining qualifications. An unresolved meaning or invalid measurement never becomes success to keep a run unattended. The local model makes the bounded framing, generation, repair, inquiry and taste decisions. Independent local calls author and confirm within the owner's confirmation policy: the same model may serve both roles through different recorded calls, and a writing call cannot confirm itself. These roles require no human approval step; the person remains the source of intent and may intervene or revise it.

The thesis is tested through the public end-to-end path. A live run records its original brief, models and digests, choices and defaults, intermediate contracts, repair evidence, typed decisions, admitted source, and independent acceptance results. Module existence and a green scripted suite alone do not establish it.

## First build wave

Root owns integration, CLI behavior, live experiments and the engineering packet. Parallel builders own their assigned new leaf modules and tests. Existing shared files are edited by root after symbolic reference checks. Each new module freezes its interface in its docstring before implementation.

### Persistent repair: `harness/repair.py`

Pure interfaces: `remember(memory, basis, candidate, record) -> dict` and `recall(memory, basis, candidate) -> dict | None`. The caller supplies a basis digest covering the contract and dependency state, excluding only the target's generated cells. A repeated-candidate event cannot overwrite its substantive rejection. This repair memory does not transfer observations to another candidate or basis. The line owns persistence and renders retained evidence while preserving the latest typed event separately. Derived intent tests retain their executable obligations; stage 17 separately retains reusable diagnostic points whose application requires fresh observation and a destination-premise judgment.

Acceptance: failure A then repeated A preserves A's original diagnosis; B does not acquire A's observed outcome; a changed basis invalidates old observations; unavailable evidence never becomes a pass or contradiction.

### Taste decisions: `harness/taste.py`

Pure interfaces: `regions(record) -> dict | str`, `next_move(read) -> leave | ask | rewrite | report`, `guidance(read) -> str`, and `improvement(before, after, verification, certified, interface_unchanged=True) -> named code`. Retain Detective's rows and distinguish malformed/refused/empty/unread. Use the actual lens detail supplied by the CLI; never reconstruct numerical norms from prose.

The integration runs after a certified version is retained. An independent local call can answer actionable ambiguity as leave/proceed. A rewrite must preserve behavior against its receipt, satisfy original intent, certify its new definition, and discharge its template or strictly reduce objections without adding one. Missing measurements cannot count as improvement. Changed interfaces and added functions or dependencies return to contract authoring. One question and one rewrite per function bound this optional pass; a declined improvement never removes the certified delivery.

### Brief derivation

The implemented `authoring.draft(spec, author)` takes a framed brief `{path, doc, functions: [{name, prose, inputs}]}` and reads each complete function prose through `semantics.read`. Applied declared functions determine dependencies. `authoring.finalize(confirmed_draft)` derives teaching obligations, signatures and supported scaffold structure, then uses the existing seat, contract verdict and authoring gate. A draft is explicitly non-runnable until independent confirmation and derived obligations make a complete form; it contains no placeholder tests or fabricated confirmation. Unsupported shapes remain named residuals.

The shared authoring gate still uses the legacy rule-only prose cross-check in `premises._reading`, including its skips for legacy-reader refusals and relation-only premises. The build's semantic derivation is implemented; a semantic-platform cross-check for existing authored contracts is remaining integration work. [SEMANTICS.md](SEMANTICS.md#how-a-reading-is-checked) states that boundary explicitly.

## Self-directed inquiry and full entry: interface freeze

The owner clarified that K'mon illustrates self-directed learning without a complete external oracle. The implementation therefore investigates the current residual rather than reproducing a fixed curriculum. A compiler and runtime are available sources of grounding. Hypotheses can guide a candidate while remaining explicitly defeasible. In addition to compilation and primitive expression evaluation, inquiry supports bounded self-contained experiment programs: local functions, control flow and assertions with a final `result`. This lets a learner investigate an algorithm through examples it designs itself. Such programs run only through the existing sandbox, with an explicit AST/name policy, step and allocation bounds, and a timeout. A missing result, refused operation or exhausted budget remains named.

`harness/inquiry.py` owns `investigate(contract, qualname, repair, folder, model_key, *, chat=None, budget=2, memory=None) -> dict`. It asks bounded local questions using `local_calls.ask`. Each reply selects `compile`, `evaluate`, `execute`, `hypothesize` or `stop`, with source text, a claim and `revision_of` (null or a current hypothesis ID). Compilation checks syntax without running source. Evaluation admits a bounded expression; execution admits a self-contained program with a final `result`. Both use an explicit AST/name policy, the existing sandbox, a timeout and typed result encoding. No arbitrary model command runs. The result contains status, basis, episodes, retained knowledge and residuals; `inquiry.json` preserves the transcript. `line.execute_line` invokes this between a substantive rejection and the next generation when inquiry is enabled, and carries its knowledge into that generation. The model never grades the experiment.

The `uroboros.inquiry/2` record separates facts, proposed hypothetical frames, exact checks and historical frames/checks. IDs bind each hypothesis to its source, claim, basis, parent and provenance. A successful compile or return is `compatible_with_this_check`; a failed assertion is a counterexample to that experiment's assertion. Neither decides the prose claim universally. Each new frame retains earlier alternatives. Facts bind exact operation/source to interpreter, environment, sandbox, worker and policy digests. They can transfer across changed contracts only for that same closed experiment and runtime; old contract-dependent hypotheses remain historical and cannot authorize current revisions. Runtime/policy changes invalidate reuse. The line retains inquiry across repairs within a run; durable transcripts can be passed to the inquiry API as `memory`, but automatic cross-run inquiry restoration is not yet a CLI feature. Repair-memory restoration is separately implemented.

Retained evidence is a snapshot, never a shared mutable back-reference to the record that later consumes it. Integration verification must serialize the next actual writer request, not merely inspect a standalone inquiry result.

The live annotation-only experiment exposed an interface obstacle. Experiment policy `bounded-experiments/3` admits plain builtin type-name annotations and continues to refuse annotation calls, attributes and composites, decorators and type parameters. Execution requires an actual call or computation binding `result`; a definition alone yields `inquiry:no_result`. The next selection receives actionable feedback for these shape/result issues without an invented result. The generic define/call/result example is interface guidance, not an answer to the task. Policy and worker scopes retain the distinction between old and new runs.

[`harness/build.py`](../uroboros/harness/build.py) owns `build(spec, out, model_key, *, chat=None, runner=None, target=None, ceiling=2, inquiry_budget=2, taste=False, learning_memory_file=None, learning_budget=2) -> dict`. A framed brief follows `authoring.draft` → independent local restatement confirmation → `authoring.finalize` → `line.execute_line`. The original brief and all local calls remain recorded. Refused readings, dissent and missing premises stop with named residuals. A free prose brief `{path, prose}` first receives a bounded structural proposal (names, declared input types, verbatim supporting prose); this is independently reviewed against the original before it can become premises. Separate calls have separate identities, never invented human confirmation. The CLI exposes this through `uroboros build INPUT --out DIR`, with `--path MODULE.py` for a text brief; the global `--model` option precedes `build`. Optional taste runs only on a behaviorally admitted baseline and retains its own result.

The public build and line commands accept `--learning-memory FILE` and `--learning-budget N`. Both inquiry and learning budgets are integers from 0 through 8. Build defaults to two inquiry selections per repair and two learning questions per open function in a play; line defaults both budgets to zero for compatibility. Retained learning constraints still apply at a zero question budget. The implementation validates restored learning memory before output creation or model calls. The source interfaces are frozen in [`line.py`](../uroboros/harness/line.py), [`learning.py`](../uroboros/harness/learning.py) and [`learning_questions.py`](../uroboros/harness/learning_questions.py).

Stage 17's inquiry bridge, [`learning_inquiry.harvest`](../uroboros/harness/learning_inquiry.py), consumes validated experiment knowledge after investigation. A completed execute experiment ending in a literal target call can supply a diagnostic record; `learning.retain` rejudges it against the current confirmed premises before storing it. An unlocated raise, another inquiry basis, a hypothesis, or an unrelated experiment supplies no transferable intent judgment. Applying the resulting point to another candidate still requires fresh observation and that destination's own premise decision.

`uroboros learn MANIFEST --out DIR [--learning-memory FILE] [--question-budget N]` delegates to [`learning_project`](../uroboros/harness/learning_project.py). Its manifest explicitly maps unit labels to contract files. It shares a ledger across those units under one question budget, then reapplies final constraints to earlier units. Stdout is a compact receipt; `learning.json` stores the ledger and `project.json` stores full question evidence with ledger references. Project scheduling is deterministic by unit/function; measured candidate-pair separation ranks points within each function. [LEARNING_LAYER.md](LEARNING_LAYER.md) records the stage's scope. These consumers are implemented; the stage-17 packet links the final aggregate verification receipt.

Acceptance obligations: compiler diagnostics can revise an inquiry without a teacher; execution facts remain distinct from hypotheses; a failed experiment does not become an observed returned value; changed intent invalidates hypothesis applicability and changed runtime invalidates runtime reuse; unknown evidence does not eliminate candidates; typed candidate identity distinguishes bool/int/float; multi-choice exclusions preserve correlations; a proposal cannot confirm itself; unsupported briefs produce named residuals; public CLI execution reaches every new layer. A live local-model campaign and the repository gate follow integration. Their outcomes, not this plan, establish completion.

`harness/constraints.py` owns the pure `narrow(schema, rejected, limit=4096)` operation used by `contract.call_payload`. For a finite whole reply it subtracts exact rejected assignments and encodes the surviving relation in the decoding schema. Multiple choices retain their correlations. Open AST holes and an enumeration beyond the declared bound return explicit non-enumeration observations, never an invented empty family. An exclusion is warranted by a recorded rejection, not by an exploratory hypothesis. The existing repeat guard enforces whole-reply identity again after decoding.

## Integration sequence

1. Record the existing-tree gate. Preserve repair-render and effects work already present.
2. Integrate repair memory and explicit pytest outcomes in the richer failure report. Expose render selection through the CLI for the planned A/B/B0/C experiment.
3. Integrate bounded taste through Detective's CLI. Keep the valid baseline and all preservation refusals. A failed rewrite's behavioral counterexample is not automatically a form censor.
4. Connect deterministic brief derivation and independent local confirmation to the line. Broaden from the supported semantic register through explicit typed residuals.
5. Run public commands with real local models, retaining exact trees, schemas, requests, results and independent acceptance cases. Choose subsequent work from observed residuals.

The completion packet names implemented consumers, checks, live outcomes, and remaining work. Historical measurements are never restated as current.

The [2026-11-12 integration packet](BUILD_2026_11_12.md) records this stage's implemented paths, live attempts, independent acceptance and verification receipts. The [stage-17 packet](BUILD_LEARNING_2026_11_12.md) records the subsequent learning integration and its aggregate verification receipt.
