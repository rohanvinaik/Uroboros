# From a prose brief to verified Python

Read [THESIS.md](THESIS.md) and [DESIGN_RECORD.md](DESIGN_RECORD.md) for the learning mechanism and owner decisions. The [professional engineering contract](PROFESSIONAL_CODING.md) applies to changes in this runner as well as the code it produces.

## Start with a local brief

`uroboros build` accepts a framed JSON brief (`path`, `doc`, and `functions`, each with `name`, `prose` and `inputs`) or a text file with `--path MODULE.py`. The framed form declares intent and interfaces; it contains no implementation or invented test suite. A free text brief first receives a bounded local framing proposal and a separate review. The semantic reader derives premises, independent local calls compare their restatements to the original, and authoring derives tests and scaffolds before the ordinary line runs.

```sh
uv run uroboros --model qwen3.5-4b build examples/packing.brief.json --out RUN --taste
uv run uroboros --model qwen3.5-4b build examples/offset.brief.txt --path offset.py --out OTHER_RUN
```

The ordinary `build`, `project`, `line` and `play` commands also create a sibling `RUN.invocations/`. Each invocation has its own timestamped receipt, options, public input snapshots and process outcome. A subsequent resume has its own record. For a portable, verified stress-test example with family assignment and a view of what was knowable at each decision, use the [collection workflow](LEARNING_LAYER.md#operator-protocol-for-corpus-collection).

Use a fresh output directory. Read `build.json` for the original brief, readings, independent calls, confirmation decisions, final contract, line outcome and residuals. The framing receipt names each proposal and reviewer. A structural objection with excerpts from the brief and proposal can trigger one fresh revision and review. An open intent question comes back to the operator. For one ordinary function on the prose path, a reader refusal can trigger a source-linked restatement through the same reader. It still needs independent confirmation against the original request. The authored-form path covers meaning beyond the current reader's register. [Operating decisions](OPERATING_DECISIONS.md)

For a two- or three-module command with one string argument, put the original prose in a text file and start the project controller directly. An explicit declaration such as `Expose quote(text: str) -> int from the importable module pricing.` fixes the public interface. Describe the required behavior and command-line outputs in the same brief.

```sh
uroboros --model qwen3.5-4b project --from-brief brief.txt --out run
uroboros --model qwen3.5-4b project --from-brief brief.txt --out run --resume
```

Use the same input, output directory and options on restore. The command prints a delivery path after unit admission, module assembly and public-interface checks. An unresolved run records the exact stopping decision and each attempted translation in the output directory. Use the delivery directory for a checked project. When Git delivery is requested, supply a clean target on `main` and check the placement receipt for the commit. Use `--target REPO` on the prose-project invocation. The placement path measures each emitted owner before committing sources, tests and certificates together. Restore verifies those committed artifacts. [Composed placement](PROJECT_CONTROLLER.md#composed-project-placement) A checked assembly can remain available after a target gate refuses placement. A supplied-class build has its own finite-history standing.

An operator can attach an organization contract with `--organization layout.json`. For example, `{"module_count":2,"requires_edges":[["stamp_rate","pricing"]],"guidance":["Keep command-line formatting at the public boundary."]}` requires the first module to import the second. The module count and import direction are enforceable. The guidance is a preference. State which parts came from the person and which the operator proposed. The project saves the accepted organization beside the checkpoint and can restore it after the external attachment is removed. [Organization and design guidance](PROJECT_CONTROLLER.md#stated-organization-and-design-guidance)

## Attach an authored semantic contract

The attachment describes relations, the authority that warrants them, executable probes and an operator policy. It is bound against the confirmed public declaration. Use the [semantic wire and examples](SEMANTIC_OPERATORS.md#build-specification) to author it and retain the original brief alongside it.

For a single module, put the frame under the top-level `semantic` key of a framed JSON brief and choose the direct line:

```sh
uv run uroboros --model qwen3.5-4b build framed.json --design-budget 0 --out MODULE_RUN
```

Read `MODULE_RUN/semantic.json` for the plan and generated checks. The line runs its original checks and the derived exact-type and value tests. Read `MODULE_RUN/line/line.json` for the checked rounds. The attachment belongs to the direct line. A nonzero design budget on this route returns a named refusal.

For a prose project, pass the frame as a separate file:

```sh
uv run uroboros --model qwen3.5-4b project --from-brief brief.txt --semantic-contract semantic.json --out PROJECT_RUN
uv run uroboros --model qwen3.5-4b project --from-brief brief.txt --out PROJECT_RUN --resume
```

Use the same other options for restore. The controller pins the frame's bytes as `PROJECT_RUN/semantic-contract.json` and reobserves the delivered public callable under that frame. Read the selected design's `semantic.json` and integration report for the typed results. A supplied frame on restore must match the pinned bytes. A changed or unavailable observation leaves a named restore refusal.

## Inspect the writer handoff

With automatic authoring, the local model proposes a frame for free text, another call reviews it, and GSE reads the frame and prose into proposed premises. For supported briefs, the harness uses confirmed premises to derive positive and negative intent tests and to fix the parts of the scaffold the premises settle. With an authored form, the operator supplies that structure and the tests. In either route, the confirmed contract is the stored specification and the starting point for the line.

Run `uv run uroboros --model qwen3.5-4b request CONFIRMED.json QUALNAME` before a fill to inspect the initial model request without sending it. Use the qualified name printed by `check`. Read `payload.messages` for the actual function context and `payload.format` for the reply schema. The context includes file declarations, the target's prose and intent tests, its template and in-scope dependency information. For a scaffold with open cells, the model replies with the declared AST `holes` and any finite `choices`. The harness checks the reply against the current contract and renders Python.

For a function with confirmed compilable premises, `function.writer_intent` shows the declared parameter order and types, any explicit return annotation and domain, the rules and relations with their source clauses, and the restatement digest. Both the preview and the actual line use this projection. The premise deciders own the complete specification and judge witnesses against it. During a run, `round_NN/calls.jsonl` records the actual model payload under `request`, its reply, and the fill result. Read the specific retry there for its rejected code, repair instruction and evidence. The [archived print-shop writer records](../experiments/assisted-print-shop/writer-calls.json) show the earlier baseline before the confirmed intent projection.

A return annotation describes the Python interface. To require an exact built-in return type in a hand-authored contract, add a source-linked relation `type(result) is int` or `type(result) is str` and confirm the new restatement. Teaching can render the corresponding runtime test. Fresh typed witnesses can decide it. When a pin lacks type evidence, the premise decider reports the missing observation.

For a confirmed single expression hole under a fixed signature, add `--source-expressions` to `request` and `line`. The local Ollama model returns one Python expression. The source bridge turns it into an ordinary typed fill. With the same option, `line` can offer a repair of that expression after a checked contradiction on the same contract. It reruns the displayed witness calls on the proposed expression before continuing through the usual checks. A refused expression or unsupported shape leaves the usual AST request available. Inspect `source_expression` on the call record for the attempt's disposition and any witness checks.

The ordinary line can also choose the expression form during repair. If the writer repeats an earlier rejected AST, the line looks up the checked contradiction for that exact fill on the current contract. With an eligible expression cell and a retry left, it spends the next writer call on a Python expression. Inspect `native_repeat` on the refused call, then `automatic_expression_retry` and the checked witnesses on the next call. Each witness identifies the earlier round that produced it. This route uses the existing retry ceiling. The replacement goes through the ordinary fill, retained-point checks and admission.

`build` and both forms of `project` also accept `--source-expressions`. For `project --resume`, use the same setting as the original invocation. The checkpoint records it with the other options that determine which requests the writer can receive.

A contract author can give `build` a framed operation for a least-sufficient count or a lower median. The `operation` field supplies the operand roles and source clauses. Every clause must occur in the function prose. Uroboros lowers the proposal to typed premises, asks a separate local call to compare the restatement with the brief, and derives the tests from what was confirmed. The return expression remains for the writer. See the [postcard frame](../experiments/assisted-print-shop/framed-operation.json) and [median frame](../experiments/assisted-median/framed-operation.json).

The writer can see a sample of the generated tests for these operations. `intent_test.source_view` names the full source hash and the number of omitted cases. The contract stores the full test source for verification. If the test source or confirmed restatement changes, the old sample cannot be used.

For a raw prose build, `--operation-frames` lets the local framing call propose one of these operations when the brief supports it. It can also use the ordinary framing path. Structural review and premise confirmation are separate calls.

```sh
uv run uroboros --model qwen3.5-4b build experiments/assisted-print-shop/framed-operation.json --out NEW_RUN --design-budget 0 --source-expressions
```

## Investigate and repair

`build` defaults to `--inquiry-budget 2`; `line` defaults to zero for compatibility with earlier call sequences. Enable it there with `--inquiry-budget 2`, up to eight selections per repair. Generation and inquiry have separate bounds. A selection can compile a proposed construction, evaluate a bounded expression, execute a self-contained experiment, retain a tentative hypothesis, or stop. The harness performs the experiment and records the result. The model does not grade it.

Read each `inquiry_NN/inquiry.json` for exact source, compiler diagnostics, typed runtime outcomes, hypotheses, provenance and residuals. These records feed the next fill. A compiler acceptance, a returned value, a failed assertion, an unsupported experiment and an unavailable measurement remain distinct. Experiments do not edit confirmed premises or the authoritative intent tests.

Inquiry replies can revise a current hypothesis by its ID while preserving its alternatives. Exact closed experiments can reuse facts under the same interpreter/worker/policy scope. Changed contracts move inapplicable hypotheses into the historical lists. Within a line run this memory is carried automatically between repairs. Across runs the transcript is reusable through `inquiry.investigate(..., memory=record)`; `--repair-memory` restores rejection evidence only, not inquiry transcripts.

`--repair-render prompt` gives the code writer an actionable rendering of the original evidence, with failing-test observations when available. `--repair-memory PREVIOUS/repair-memory.json` restores matching, warranted exclusions in a fresh `line` run. A changed contract/dependency basis invalidates them. Unknown terminal diagnoses are retained as evidence without becoming exclusions. Finite multi-choice repairs constrain whole surviving combinations; open AST holes retain exact rejection checks and accumulated intent tests.

For a reported failing test, the repair record's `test_rerun` gives the sandboxed rerun status and the observed test phase, assertion or error where available. A simple literal call in that assertion can be observed again on the rejected candidate. Only a fresh contradiction decided by the confirmed premises becomes a writer witness. The failing assertion and the judgment remain individually visible.

`--taste` runs the optional form pass after a baseline is admitted. The line's `selected` points to the retained delivery. Failed or unmeasurable improvements leave that baseline available, with the optional pass's own evidence preserved.

## Continue after a construction failure

`uroboros project CONTRACT --out RUN` runs the coding line under a durable construction controller. On a typed `decompose` hand-back it can ask the local model for a finite alternative from the existing scaffold catalogue, preserving the fixed interface, confirmed premises, domain, effects and intent tests. The changed construction runs through the whole line again. A design proposal cannot inherit the previous admission.

```sh
uv run uroboros --model qwen3.5-4b project CONFIRMED.json --out PROJECT_RUN --taste
uv run uroboros --model qwen3.5-4b project CONFIRMED.json --out PROJECT_RUN --taste --resume
```

Use the same source and options when resuming. `project.json` binds the original bytes, implementation, model profile, learning ledger and retained artifacts. It preserves interrupted attempts, charges a design call before making it, and consumes a saved completed proposal without another call. Restored completion is explicitly historical. Changed evidence is refused.

The installed `build` command defaults to `--design-budget 2` and enters this controller after finalization; `--design-budget 0` preserves the original direct-line path. The Python build API defaults to zero for compatibility. Standalone `project` also defaults to two construction calls, two inquiry selections per repair and two learning questions per open function. All three budgets accept 0 through 8. `line` remains the underlying single-construction entry.

The confirmed-contract controller, `project CONTRACT`, operates on one module. It revises catalogue constructions under fixed intent. The separate `project --from-brief` controller can propose and arrange a small set of modules, observe their assembled command and revise a scoped helper under checked conditions. General dependency-aware project revision remains a reach goal. [Project paths and acceptance checks](PROJECT_CONTROLLER.md)

Successful compile experiments and returned execute experiments can also supply an ordinary whole-body candidate without another writer call. `inquiry_NN/candidate.json` records the original source, operation, observation status, any local renaming, the learning check and disposition. Compilation supplies syntax evidence only; the constructed body remains an unverified proposal. Fresh checks against retained constraints can reject it immediately, and Detective, the premise junction and admission remain necessary.

## Reuse distinctions across a project

The [learning layer](LEARNING_LAYER.md) retains points resolved by confirmed premises, including localized returned target calls from inquiry. A new candidate is observed at applicable points and judged against its own function's current premises. This can reject a different body and a different wrong result from the original failure. It does not transplant another function's expected value.

`line` writes `learning-memory.json` and accepts `--learning-memory FILE` to restore a shared ledger. Retention and application run automatically. `--learning-budget 2` additionally selects questions over a bounded finite reply family before generation; the existing `line` defaults to zero questions, while `build` defaults to two. Inquiry and generation keep their separate budgets. The writer receives bounded guidance and narrowed whole-choice combinations; full observations and judgments stay in the artifacts.

For several modules, declare a project manifest whose paths are relative to the manifest:

```json
{"units": {"billing": "billing.contract.json", "reporting": "reporting.contract.json"}}
```

```sh
uv run uroboros learn project.json --out PROJECT_LEARNING --question-budget 2
uv run uroboros --model qwen3.5-4b line reporting.contract.json --out RUN \
  --learning-memory PROJECT_LEARNING/learning.json --learning-budget 2 --inquiry-budget 2
```

`learn` invokes no model. It shares the ledger across every declared unit and reapplies new constraints to previously visited units. Its compact receipt names the full `project.json` evidence and `learning.json` ledger. Exit 1 preserves named unresolved scope or an exhausted finite family; it is not a correctness verdict. A caller with open AST cells can remain unenumerated even when a finite helper has been reduced to one alternative.

Question ranking measures separated candidate pairs at literal intent-test calls and retained points. Selection is adaptive within each function; the project allocates its shared question budget in deterministic unit/function order, not by a claimed global optimum. Bounds are 32 alternatives and 32 candidate points per planning operation. Unsupported execution, unknown judgments and unavailable measurements exclude nothing. Changed intent, dependencies and runtime are rechecked rather than trusting persisted eliminations.

## Set up the runner

Install Git, [uv](https://docs.astral.sh/uv/) and Ollama. Check out [Detective](https://github.com/rohanvinaik/Detective) and [Wesker](https://github.com/rohanvinaik/Wesker) beside this repository, as `../Detective` and `../Wesker`. From the Uroboros checkout run `uv sync`, which installs both engines from those checkouts, editable, under a uv-managed Python. A change in either engine is what the next run measures. Make `qwen3.5:4b` available with `ollama pull qwen3.5:4b`.

`UROBOROS_DETECTIVE_PATH` overrides the engine roots for one run (the two roots joined by the platform's path separator). `UROBOROS_DETECTIVE_PYTHON` selects a different interpreter. `UROBOROS_LLM_ENDPOINT` overrides the model endpoint. On macOS, model-written code runs only inside an operating-system sandbox. `UROBOROS_SANDBOX=0` turns it off, and the run records `opted_out`. Run `scripts/ci_local.sh` before calling a change ready.

## Author the form

1. Keep the prose brief. Resolve questions that change an observable result or a refusal. Make each function small enough to test as a unit, and specify the order of dependencies.
2. Run `uv run uroboros schema` for the JSON form schema. Read [the usage-billing form](../examples/usage-bill.form.json) for the relationship between `combines`, intent tests, and open AST subtrees. The [settings parser](../examples/pairs.form.json) demonstrates finite choices. Use `combines` to declare a function dependency. Seating gives the dependency a qualified name for scheduling. The renderer emits both module-level functions at module scope, where either can be public. Use the names printed by `check` when previewing calls.
3. Fill the module path, imports, test imports, docstring, objects, and function entries. Each function needs prose, operation categories, and executable pytest intent tests. `covers` names required behavior. `never` names `OUTPUT` operations whose undesired behavior the tests fence off.
4. Give each function its `premises`: the brief translated into what decides its witnesses. `inputs` types each parameter. `rules` are case splits on one input against constants, with `results` closed where the outcome set is finite. `relations` cover everything else: a defining relation `result == <expression>` where the brief states a formula, a refusal relation `(raised == 'Exc') == <condition>` where it states a refusal, property relations where it states properties, and `SILENT` where it says nothing. Each rule and relation carries the clause it translates. Write them `proposed`. The [age bands](../examples/age-bands.form.json), the [usage bill](../examples/usage-bill.form.json) and the [settings parser](../examples/pairs.form.json) show the three shapes. Comparisons between two inputs are relations, never rules.
5. Leave the function's outer `signature` and `code` at `null`. For a loop the catalogue covers, name an `archetype` and its parameters (`uroboros.harness.archetypes.CATALOG`); seating expands it into a template of expression holes. For any other fixed scaffold, use an optional `ast_template`. It can hold a signature and the structure settled by intent, with `{"$slot": "name"}` at an open position. Declare a slot in `choices` for finite alternatives or in `holes` for an `expr`, `stmt`, or `body` AST subtree. A template can restrict the constructor and operator families inside the holes through `syntax`. The harness derives the reply schema from those declarations. An untemplated function gets the full typed AST reply schema.
6. Seat, check and preview the form. The seat runs the authoring gate. It refuses, as `authoring`, premises that do not compile, fail an intent test, leave a supported region undecided, overlap, or contradict a successful legacy rule reading. That prose cross-check currently skips refused readings and relation-only premises; [SEMANTICS.md](SEMANTICS.md#how-a-reading-is-checked) records the gap. Confirm the plain-words restatement `uroboros premises` prints through a separate recorded call or a person; the line runs nothing until confirmation is recorded. `build` performs its local confirmation automatically. An authored revision can use `seat --revises PREVIOUS_SNAPSHOT`, where the snapshot is the exact filled contract from the prior run.

```sh
uv run uroboros seat FORM.json --out CONTRACT.json
uv run uroboros check CONTRACT.json
uv run uroboros premises CONTRACT.json
```

A confirmation records who confirmed, as a typed identity, and the digest of the restatement they confirmed. The confirmer must be independent of the premises' author: a person, or a model in a call other than the one that wrote them. Editing the premises afterwards unconfirms them, and so does changing the declared domain, which the restatement states. To have a model confirm, follow [CONFIRMING.md](CONFIRMING.md): a sheet built by script, and a fixed instruction template the author does not touch.

Use the recorded reviewer and contract author to set the variables below. The independent reviewer records the confirmation. A person uses `--kind person` and omits `--model`.

```sh
uv run uroboros premises CONTRACT.json --confirm --by "$confirmer_name" --kind model --model "$confirmer_model" --call "$confirmer_call" --out CONFIRMED.json
uv run uroboros --model qwen3.5-4b line CONFIRMED.json --out RUN --contract-writer "$contract_author" --inquiry-budget 2
```

An answers file records the actual answering identity in `confirmer`, for example `{"kind":"model","model":"qwen3.5:4b","call":"actual-answer-call-id"}`. An explicit person identity is also supported. A missing identity returns `premises:unattested` and writes no revision.

`line` uses the local 4B profile unless you select another profile with `uroboros --model PROFILE line`. `--ceiling 2` allows up to two local repair decisions per function. `--mode escalate` records a hand-back from the first play. `play` runs a single pass, and `reissue` clears one function for a manual retry.

The write request logs the contract score, reply form and output reservation. Calibrated forms derive that reservation from measured successful calls. A form with no matching calibration records the profile fallback explicitly. The context window grows to fit the assembled request and the reply reservation. The shipped 4B profile has measured calibration for expression holes. Whole-body and full-AST calls use the logged profile reservation until there is calibration for those forms.

## Read the result and admit it

Start with `RUN/line.json`. It points to the last play and records repair rounds or escalation. The play directory contains `play.json`, `contract.json`, `calls.jsonl` when a fill was needed, and `handbacks.jsonl`. A verified play contains generated Python, intent tests, Detective's tests, and `tests/detective/certificates.json`. Use a new output directory for each attempt.

Use `--target /path/to/clean/git/repo` with `line` to admit a verified unit, or run `uv run uroboros-admission admit PLAY --target REPO` after reviewing it. Admission expects a clean target on `main`. It runs the target's `scripts/ci_local.sh` when present, or pytest, then commits the files and certificate. If your target enforces strict pytest markers, register the `detective` marker in its pytest configuration before running admission. Keep the exact admitted snapshot for later revisions. A failed placement returns a receipt describing the failure and rollback.

If the receipt records a rolled-back certificate write, keep the checked play. After correcting the placement fault, rerun `uroboros-admission admit PLAY --target REPO` on that play. Report Git delivery only after the admission receipt identifies the resulting commit. A target test failure needs the actual failing check and its scope before choosing whether to revisit code, integration or the target environment.

The line decides each record Detective pinned from the function's confirmed premises: the junction. Its witness judgments are mechanical. Rules are decided by exact entailment and relations are evaluated at the record's call in the sandbox. A record the premises contradict, such as a boundary witness returning the wrong band, becomes a derived intent test computed from the premises, and the function is reissued against it; the test needs no confirmation. Two confirmed premises deciding differently at one call end `intent:spec_conflict`, for the author. A record no premise decides becomes an `ask` in `RUN/questions.json`, and while any question is open the line ends `questions` and admits nothing. Answer in a file of the `uroboros.answers/1` form and run `uv run uroboros answer RUN/round_NN/contract.json RUN/questions.json ANSWERS.json --out NEXT.json`, then run `line` on the revision. An `expected` or `intended` answer becomes a premise at that call, and `outside_domain` declares the domain. A revision keeps the written code, so Detective re-verifies it against the larger specification. State each function's input domain in its prose or as its `domain`: Detective pins inputs outside it too, and a witness outside a declared domain is recorded, never asked. Do not edit Detective's generated test files before admission. An edited file is refused as `unit:pin_edited`, because the certificate belongs to the tests Detective wrote.

Contract questions go back to the contract author. A runtime fault can be replayed once. A known Detective edge case can stop a repeated request after a supplied value made progress when the requested witness is unchanged. Retain the hand-back and its evidence for review.

## Test a fresh session

Give a fresh frontier model this repository and a prose brief for a small, unfamiliar module. Ask it to author the form, seat and check it, run the documented local line, and report the terminal result. Keep the authored form and the exact reply schemas with the run. Check how much of the implementation was open and what AST the local model actually supplied. Use a new output directory and a disposable Git target. Record the original brief, time to a checked contract, any questions, the saved contract and `line.json`, the target gate, and the certificates. A useful authoring target is a few minutes to half an hour. To assess reliability, repeat across unfamiliar tasks and compare review and correction effort with a direct implementation of each brief. Keep independent acceptance cases outside the authored contract until after the run.

## Run a stress campaign

For the semantic-operator pass, follow the [eleven-run collection protocol](LEARNING_LAYER.md#collect-the-sicp-centered-corpus). Keep the question view, runtime outcome and actual next request so the corpus can distinguish symbolic action, model construction and independent acceptance. Use the verified v3 bundle for new captures.

A stress campaign is a fixed set of fresh briefs graded outside generation. Before the first model call, assign each task's project, family and split, record the brief, organization, grader and reference digests, and name the outcomes. `experiments/stress-20261127/` is the worked instance: [its README](../experiments/stress-20261127/README.md) lists the assignment, commands and falsifiers, and `campaign.py freeze` writes `assignment.json`, which `launch` re-checks.

1. Preflight with no model: `.venv/bin/python experiments/stress-20261127/campaign.py prepare --out DIR`. It checks the digests, that the public inputs hold only the brief and organization, that the independent grader accepts the held-out reference, that `uroboros project` offers the options used, and that the practice sittings prepare.
2. Launch only from the tree the gate released, in that tree's environment: `campaign.py launch --out FRESH_DIR`. It refuses without a valid `acceptance-go.json` and, unless `--allow-dirty`, refuses a tree with uncommitted changes. All live inference happens under that one command, one task at a time.
3. A prose project runs under `scripts/capture_run.py`, so a delivery, a refusal and an interrupted run each yield a verified bundle. The checkpoint is restored with the paired capture (`--resume-from`, `--resume-at`) in the sandbox with the network denied. The grade is attached to a new bundle that holds the captured before-state; the original bundle is untouched. [Capture and verify](LEARNING_LAYER.md#operator-protocol-for-corpus-collection)
4. A progressive class sitting is run by `experiments/stateful-build-20261127/run.py` through the installed `build` command, and `experiments/stress-20261127/handoff_sittings.py` converts the output into one bundle per task. A grade is attributed only to a level whose selected bytes match the graded claim; otherwise it is withheld with its reason.
5. Report each task under its named outcome. A refusal, a stop at a level or an unresolved project is a documented boundary with its bundle. Do not describe it as a delivery, and do not drop it from the report.

Independence is positional: the grader and the reference are written and frozen before the run, never appear in a public input, and run after generation. The grader's own tests show it accepts the reference and rejects each named fault. A single run is one observation of one model on one family.

## What the trials established

The unit trials below trace the development of the junction and its judge. For the later live writer runs, the Level 4 controller experiment and the matched transfer results, see [what the runs establish](THESIS.md#what-the-runs-establish).

- **Usage billing.** Qwen3.5 4B supplied both expression subtrees. The run passed Detective and the target's Git admission gate. An independent oracle agreed on 65,536 input combinations. The excess-usage function retained two candidate-equivalent mutants in its receipt. In a separate run with a deliberately wrong rate expression, Detective's hand-back led to one local reissue, verification, and admission.
- **Fresh-session image buffers.** A fresh contract author seated and checked a form in about two minutes. The local model supplied three expression subtrees. The intent tests exposed incorrect alignment arithmetic, and the first run escalated after repeating the rejected proposal. With the repair hand-back carrying the rejected code and Detective's observations, a full rerun from the original contract corrected the alignment in one typed reissue. Both functions reached Detective's complete standing with zero recorded residuals, passed Git admission, and passed 8,406 independent cases.

- **Six fresh sessions, 2026-11-12.** Six fresh contract authors each turned an unfamiliar brief into a checked contract in three to six minutes. The briefs were [age bands](../examples/age-bands.form.json), [money rounding](../examples/money.form.json), [slugs](../examples/slug.form.json), an [ISBN-10 chain](../examples/isbn.form.json), [durations](../examples/duration.form.json) and [range merging](../examples/ranges.form.json). Every author checked their intent tests against a reference implementation of their own. The held-out [acceptance checks](../examples/acceptance.py) were written before any run.
  - Only age bands, two expression holes, reached a certificate, and it passed all 352 acceptance cases.
  - Every brief that needed statements or a loop body failed on Qwen3.5 4B and on Qwen3 8B alike. The 4B wrote code that cannot run: it called a module as a function, read undefined names, recursed forever. The 8B wrote plausible, wrong code and truncated body replies at 4,096 tokens.
  - Detective and the intent tests rejected every wrong fill, and no certified unit failed its acceptance check. That covers two naturally certified units, so it is a small sample.
  - Giving the 4B the failing assertions as well as the failing test names changed none of six paired repairs into a pass.
  - With weak intent tests and an off-by-one fill (`age < 12`), the line certified a wrong age-bands unit COMPLETE. Detective's own first witness, `age_band(12) == "teen"`, was the bug. Admission's intent check now reads Detective's witnesses against the prose, and it holds that unit back on exactly that record.

- **The build's acceptance scenarios** (`tests/test_build_scenarios.py`) run the real engines with scripted model replies. They prove the line routes each case correctly, not that a local model writes or judges well. Live evidence comes from the trials above and the run below.
- **Choosing the junction's judge, 2026-11-12** (the first stage, at commit `2cc7e6c`; live, temperature 0, no thinking). The benchmark showed each candidate 51 witnesses: one distinguishing and two agreeing witnesses for each of 11 first-order age-band mutants that survive weak intent tests, plus 18 correct records at the boundaries. The writer, Qwen3.5 4B, named the right value for 9 of the 11 mutants, with 7 false holds on 39 correct records. Qwen3 8B named it for 2 of 11 (3 false holds). Qwen3 4B Instruct named 4 of 11, but left 8 of its 14 calls without a verdict. Granite 4.2 8B named 1 of 11, with no false holds, and Gemma3 4B named none. At that revision the profile used the writer as its own judge and the admissions said `self-judged`. The next trial replaced that decision with confirmed premises. The falsifiability law asks for a judge that can disagree with the writer, and none of the small local models measured here can yet. A false hold costs a reissue against a wrong derived test until the teacher rejects it; it never costs a wrong certificate. The benchmark measured the judge on mutants it did not write. It did not measure whether the writer, judging itself, confirms its own mistakes, so self-judging is a stated limit, not a validated choice.

- **Replacing the judge with premises, 2026-11-12** (`scripts/judge_benchmark.py`, now scoring the deciders; no model). On the same 11 mutants and 51 witnesses, the exact deciders over the examples' confirmed premises caught all 11, and each contradiction's expected value was the correct code's own. They held none of the 39 correct records and read the billing record at -1 everywhere as `outside_domain`, at about 8 ms a record. The model judge is retired, and admissions say `judged by premises`. The deciders are exact relative to the premises; whether the premises say what the brief means is what the authoring gate and the teacher's confirmation answer. The shipped examples' confirmations are their author's, made on the teacher's behalf.
- **A 4B on an archetype, 2026-11-12.** `merge_ranges` as the `scan_merge` archetype, with each hole's names enumerated from its scope: one live request to Qwen3.5 4B filled three of the five holes correctly, with none of the campaign's failure classes. The other two used a tuple as a list index, which the grammar admits, and the module failed its acceptance check. A request whose schema leaves `start` out of the names produced a reply without it, so the reply schema, and with it the scope, holds while decoding.

- **Live, second stage, 2026-11-12.** The README's billing example on Qwen3.5 4B, judged by premises, was admitted in 72 seconds after one reissue. The first fill, `(used <= included) - max(0, used - included)`, failed an intent test, and Detective's hand-back reissued it. The second fill was right, and every pinned record was decided by the premises. `merge_ranges` as the `scan_merge` archetype escalated as `no_new_evidence` after three identical fills. Three of the five holes were right, and `joins` was written as an addition where a comparison belongs.

- **Live, end to end, 2026-11-12.** The README's billing example ran on the real Qwen3.5 4B, writing and judging itself, with the local engines and the sandbox. The model wrote both functions correctly on the first fill. The judge entailed every pin but one and asked one question: `total_cents(used=-1, included=-1, rate_cents=-1, base_cents=-1) -> -1`, an input the prose never covers. Answered `outside_domain` through `uroboros answer`, the revision ran with no write call and no round, and was admitted with both certificates COMPLETE and the commit marked `self-judged`.

  The first live attempt had exposed three faults that no scripted scenario could. The judge gave its `expected` in the record's own shape (`{"returns": "11"}`), which read as a contradiction of a correct value. The impossible derived test this produced then failed in the callee's audit too, and the line blamed the callee. Finally, it marked the true owner `blocked_by` its own callee. Each is fixed and pinned by a test that replays the live run's exact replies.

To diagnose a length stop, read the writer call’s `write_budget`, `context`, `telemetry` and `transport_deadline` together. The budget gives the reply form, the source of its allowance and `num_predict`. The context gives the requested total window, `num_ctx`, sized to fit the prompt, chat framing and reply together. The telemetry gives the backend’s actual prompt and output token counts and its stop reason. A reported length stop with the allowance fully spent is an output-budget stop. When the count is lower or unavailable, the receipt records a backend length stop and leaves the cause open. A sizing refusal occurs before transport, and a transport timeout occurs while waiting for a reply.

The production Qwen3.5 4B profile gives each initial reply twice its baseline allowance, subject to the available window. An uncalibrated ordinary body fill starts at 4,096 tokens. If the backend reports a truncated reply, the ordinary writer can request 8,192 and reserve a larger window as needed. A timeout is sized separately. The budget records the original and effective allowances and whether the baseline came from same-form measurements or the profile fallback. A reply can stop as soon as it completes. [Historical budget receipts](../experiments/transfer-20261113/results/local4b-writer-01/evidence.tar.gz)

## Build an implementation of a supplied class

For a concrete class, pass its Python file with `--interface` and the desired filename with `--path`. For a supplied base class and editable subclass, pass both Python files and the implementation filename. It reads their declarations before the first writer call. For example, a lamp brief can include this history on one receiver:

```text
read() returns False
press() returns None
read() returns True
```

```sh
uv run uroboros --model qwen3.5-4b build brief.txt --path desk_lamp.py \
  --interface lamp.py --starter desk_lamp.py --out RUN
```

An existing implementation can serve as the starter for a revision. Repeat `--method NAME` to scope the public methods for a particular increment. Add `--behavior-test PATH` for each supplied unittest file. Use `--behavior-python PATH` when the tests use dependencies from another interpreter. Each example history begins on a fresh instance. Separate histories with a blank line. A JSON brief can embed the interface sources, tests and structured histories in its `interface` field. For a constructor taking arguments, a history can specify `"construct":{"args":[5],"kwargs":{}}`.

Read `RUN/receiver_contract.json` for the signatures, method observations and their source, and `RUN/build.json` for the selected implementation. A bare behavioral brief with no literal examples can take a local proposal and independent review before the first candidate. An unresolved reading stops at contract authoring. The observer executes the selected class in a sandbox. `checked_histories` identifies the finite obligations and supplied tests it satisfied. `--interface-attempts` sets a limit from 1 to 16 (default 8). Each attempt retains its request, reply, observations and selection decision.

For requirements that refer to a value from a prior event, supply confirmed bindings with
`--state-bindings FILE` or embed the object as `interface.state_bindings` in a framed JSON brief.
Use `--derive-state-bindings` with a prose brief to request a typed draft and an independent intent
review. The bindings identify the state relevant to each required observation, such as a saved
lifetime or a parent transaction's visible value. Read the receiver contract for that relation and
its provenance, and read the attempt's request and decision for its use in repair. The
[semantic operator policy](SEMANTIC_OPERATORS.md#wire-contract) defines the authored format and
the covered alternatives.

A framed receiver brief may instead include `interface.semantic` with `contract`,
`authority`, `probes`, and `policy` from the
[shared evaluator wire](SEMANTIC_OPERATORS.md#frozen-first-implementation).
The finite frame can name a parameterized rule and declare alternatives at the rule's
definition. Each probe specifies both its role bindings and public execution context.
The controller can measure a separating history on the starter and scope its first
writer request from the checked result. The semantic and state-binding forms are separate
seats. Their exact premises and observer results remain available in the run directory.

For a supplied interface and a prose brief, add `--derive-receiver-semantics`
to request this finite relational frame. The draft cites the supplied requirements
and uses only the supported public operations. The compiler checks the draft and a
fresh review judges it against the original prose. Read
`RUN/receiver_semantic_authoring.json` for the proposal, provenance and review.
A named refusal leaves the affected relation open. Keep the original brief if
you supply an attributed authored frame in a later run.

Add `experiments` to the semantic frame when the role domains and action prerequisites
can supply the histories. A receiver call can capture a returned built-in collection.
A later declared `set_item` action and public read can then check whether a returned view
shares state. Read `semantic_synthesis.json` for the generated histories and any unresolved
guards. The [experiment and handle formats](SEMANTIC_OPERATORS.md#completing-the-production-paths)
describe the supported actions.

For a checked transition, read the applicable `semantic_question_*.json` alongside
the raw observation and the next attempt's `request.json`. A question can run
while a required behavior is contradicted if its own public setup is executable.
Read which predictions survived on the observed source before interpreting the
repair scope. A passing return value and its required preceding effect have their
own judgments.

On a failed build, inspect the last attempt's `decision.json` alongside its `candidate/observations.json`, if a candidate was produced. A row can show a correct return and a later row the first contradiction on that receiver. The bounded attribute comparison can help trace where the implementation kept or lost information. An unobserved attribute has no bearing on a public test result. A changed test inventory has its own refusal with the missing and added IDs. The build records the observer hashes alongside the selection.

A mixed edit can improve one public history and undo another. Use the selected path and digest in `build.json` for the handoff. The last writer reply, its candidate, and the source Uroboros selected can all differ. In the Integer Container replay the retained file came from `attempt_05/probe_02/`; `attempt_05/candidate/` contains the rejected two-method change. The decision names both experiments and the obligations each gained or lost. [Worked repair](../README.md#a-repair-the-model-never-proposed)

### Standard-library imports in a writer proposal

The writer may add ordinary imports for copying (`copy`), numeric and binary values (`array`, `binascii`, `cmath`, `colorsys`, `decimal`, `fractions`, `math`, `numbers`, `statistics`, `struct`), data structures and algorithms (`bisect`, `collections`, `functools`, `graphlib`, `heapq`, `ipaddress`, `itertools`) and text (`difflib`, `fnmatch`, `re`, `textwrap`, `unicodedata`). The same vocabulary covers a module fill and a supplied class. For example, a writer can choose `from copy import deepcopy` to isolate nested mutable data across calls. The behavioral contract establishes whether the resulting copy has the required semantics. Imports supplied by the contract author retain their original authority.

For mixed-purpose modules, use named imports. Examples include `from json import loads, dumps`, `from datetime import timedelta`, `from operator import itemgetter`, `from string import ascii_lowercase`, `from enum import IntEnum` and `from typing import Optional, Union`. Aliases are supported. The decoder and post-generation checker use the same tables in [the contract module](../uroboros/harness/contract.py). The supplied class keeps its declared header when the writer uses an equivalent spelling of a union in a proposed method.

In a receiver patch, put new imports before the method definitions. The patch checker reuses identical imports from the current module, including when a reply groups the names differently. New names still go through the import policy. If an import is refused, the next request names what to remove or which existing binding to preserve.

Named in-memory operations also include `csv.reader`, `writer`, `DictReader` and `DictWriter` with `io.StringIO` or `BytesIO`; `base64.b64encode`, `b64decode` and their URL-safe variants; `hashlib.sha256` and `blake2b`; and `urllib.parse.urlsplit`, `parse_qs`, `quote` and `urlencode`. Use `from … import …` for these members.

### Read the complexity and repair decisions

On a supplied-class build, open `RUN/specification_complexity.json` to see the finite contract that existed before writing began. Its policy changes one explicitly required outcome at one public call prefix. Each declared history is an available test. `full` gives the minimum number of those tests needed to distinguish the stated outcomes, or bounds with their search limit. `chosen_histories` names the witnesses. Supplemental Python tests keep their own results.

Each `attempt_*/budget.json` records the model, reply form, measured complexity, calibration basis, output allowance, context window and HTTP deadline. The operator's `--interface-attempts` remains the maximum number of writer calls. A length stop can change the next reply allowance. A scoped single-method construction gets the complexity for the histories that exercise that method and its downstream effects. A new reply form may still require the profile's uncalibrated allowance.

On an executed failure, the source directory's `repair_guidance.json` records type, lint and receiver evidence used in repair. `ty` and Ruff each report whether they found a problem, completed cleanly, or could not measure the source. A type finding suggests a place to look. The public trace decides whether a proposed correction restores behavior. A repeat can reopen one method with its header fixed and its body supplied by the writer. Consult the actual `request.json` and `reply.txt` to see what changed on that call.
