# From a prose brief to verified Python

The commands below describe the current runner. The
[overhaul specification](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#the-interwoven-compiler-and-writer-loop) requires the same
warranted design and repair state to govern the permitted compiler move
and the actual writer request. Authored attachment flags select current
input capabilities. Check the issued requests and the execution or
hand-back that follows them.

Read [THESIS.md](THESIS.md) and [DESIGN_RECORD.md](DESIGN_RECORD.md) for the learning mechanism and owner decisions. The [professional engineering contract](PROFESSIONAL_CODING.md) applies to changes in this runner as well as the code it produces.

On each handoff, ask what changed and on which evidence. A reached observation
reports what the candidate did. The attached source clause or confirmed premise explains
whether it was required, allowed or forbidden. A separate comparison tells
you what it distinguishes. Carry the checked protection for already-correct
behavior as well as the new contradiction, and name whatever the observer
could not reach. Read the exact subsequent request when deciding whether the
line used a fact. [Decision guide](OPERATING_DECISIONS.md) · [Warrant across the build](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#evidence-propagation-across-the-build)

## Start with a local brief

`uroboros build` accepts a framed JSON brief (`path`, `doc`, and `functions`, each with `name`, `prose` and `inputs`) or a text file with `--path MODULE.py`. The framed form declares intent and interfaces; it contains no implementation or invented test suite. A free text brief first receives a bounded local framing proposal and a separate review. The semantic reader derives premises, independent local calls compare their restatements to the original, and authoring derives tests and scaffolds before the ordinary line runs.

```sh
uv run uroboros --model qwen3.5-4b build examples/packing.brief.json --out RUN --taste
uv run uroboros --model qwen3.5-4b build brief.txt --path module.py --out OTHER_RUN
```

The ordinary `build`, `project`, `line` and `play` commands also create a sibling `RUN.invocations/`. Each invocation has its own timestamped receipt, options, public input snapshots and process outcome. A subsequent resume has its own record. For a portable, verified stress-test example with family assignment and a view of what was knowable at each decision, use the [collection workflow](LEARNING_LAYER.md#operator-protocol-for-corpus-collection).

Use a fresh output directory. Read `build.json` for the original brief, readings, independent calls, confirmation decisions, final contract, line outcome and residuals. The framing receipt names each proposal and reviewer. An exact source declaration can supply an empty structural proposal or ground a correction to a conflicting proposal. A structural objection with excerpts from the brief and proposal can trigger one fresh revision and review. An open intent question comes back to the operator.

For a single ordinary function, a reader refusal can trigger a source-linked restatement. Its clauses must cover the behavioral source in order. A stated alternative requires both branches in the source-linked typed return. The independent reviewer compares the restatement, domain and clause mapping with the original. Read `reading-revision.json` for any uncovered clause and the independent premises that were retained. The authored-form path covers meaning beyond the current reader's register. [Operating decisions](OPERATING_DECISIONS.md)

For a two- or three-module command with one string argument, put the original prose in a text file and start the project controller directly. An explicit declaration such as `Expose quote(text: str) -> int from the importable module pricing.` fixes the public interface. Describe the required behavior and command-line outputs in the same brief.

```sh
uroboros --model qwen3.5-4b project --from-brief brief.txt --out run
uroboros --model qwen3.5-4b project --from-brief brief.txt --out run --resume
```

Use the same input, output directory and options on restore. The command prints a delivery path after unit admission, module assembly and public-interface checks. An unresolved run records the exact stopping decision and each attempted translation in the output directory. Use the delivery directory for a checked project. When Git delivery is requested, supply a clean target on `main` and check the placement receipt for the commit. Use `--target REPO` on the prose-project invocation. The placement path measures each emitted owner before committing sources, tests and certificates together. Restore verifies those committed artifacts. [Composed placement](PROJECT_CONTROLLER.md#composed-project-placement) A checked assembly can remain available after a target gate refuses placement. A supplied-class build has its own finite-history standing.

An operator can attach an organization contract with `--organization layout.json`. For example, `{"module_count":2,"requires_edges":[["stamp_rate","pricing"]],"guidance":["Keep command-line formatting at the public boundary."]}` requires the first module to import the second. The module count and import direction are enforceable. The guidance is a preference. State which parts came from the person and which the operator proposed. The project saves the accepted organization beside the checkpoint and can restore it after the external attachment is removed. [Organization and design guidance](PROJECT_CONTROLLER.md#stated-organization-and-design-guidance)

## Attach an authored semantic contract

The attachment describes relations, the authority that warrants them, executable probes and an operator policy. It is bound against the confirmed public declaration. Use the [semantic wire](SEMANTIC_OPERATORS.md#shared-wire-and-interfaces) to author it and retain the original brief alongside it.

For a single module, put the frame under the top-level `semantic` key of a framed JSON brief:

```sh
uv run uroboros --model qwen3.5-4b build framed.json --out MODULE_RUN
```

Read `MODULE_RUN/semantic.json` for the plan, allowed returns, supporting bindings and generated checks.
The line runs its original checks and the derived typed return checks. The default
controller records each attempt under `MODULE_RUN/project`. With `--design-budget 0`,
read `MODULE_RUN/line/line.json`. Each round's `semantic-checks.json` links observed
results to the exact candidate and projected assertions.

If a probe remains unresolved, read its named finding alongside any independent
checked rounds. The contract snapshot carries `public_authority_pending`, which
blocks admission and taste for that snapshot, including a copied round. Resolve
the attachment and run the brief with new output before requesting delivery.
On this route, use a public semantic attachment or an operator-supplied
`form`. Supplying both returns `build:form:ambiguous_authority` before review.

For a prose project, pass the frame as a separate file:

```sh
uv run uroboros --model qwen3.5-4b project --from-brief brief.txt --semantic-contract semantic.json --out PROJECT_RUN
uv run uroboros --model qwen3.5-4b project --from-brief brief.txt --out PROJECT_RUN --resume
```

Use the same other options for restore. The controller pins the frame as
`PROJECT_RUN/semantic-contract.json`. Read the design's `semantic.json` and
integration report for the planned and observed checks. Restoring a checked
delivery reobserves its public callable under the same frame. A supplied
frame must match the pinned bytes. A changed or unavailable reobservation
leaves a named restore refusal. If the first run sealed an unavailable
semantic observation, resume checks the existing candidate and retries the
observer. Read `semantic_retries` in `project.json` for those observations
and the original report digest. [Restoration and limits](PROJECT_CONTROLLER.md#authored-relations-on-the-assembled-public-callable)

## Inspect the writer handoff

With automatic authoring, the local model proposes a frame for free text, another call reviews it, and GSE reads the frame and prose into proposed premises. For supported briefs, the harness uses confirmed premises to derive positive and negative intent tests and to fix the parts of the scaffold the premises settle. With an authored form, the operator supplies that structure and the tests. In either route, the confirmed contract is the stored specification and the starting point for the line.

Run `uv run uroboros --model qwen3.5-4b request CONFIRMED.json QUALNAME` before a fill to inspect the initial model request without sending it. Use the qualified name printed by `check`. Read `payload.messages` for the actual function context and `payload.format` for the reply schema. The context includes file declarations, the target's prose and intent tests, its template and in-scope dependency information. For a scaffold with open cells, the model replies with the declared AST `holes` and any finite `choices`. The harness checks the reply against the current contract and renders Python.

For a function with confirmed compilable premises, `function.writer_intent` shows the declared parameter order and types, any explicit return annotation and domain, the rules and relations with their source clauses, and the restatement digest. Both the preview and the actual line use this projection. The premise deciders own the complete specification and judge witnesses against it. During a run, `round_NN/calls.jsonl` records the actual model payload under `request`, its reply, and the fill result. Read the specific retry there for its rejected code, repair instruction and evidence. The original scoped payload and exact successor payload remain available in the native call records.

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

For a live supplied class, the actual request is
`attempt_NN/request.json`. Its companion `decision.json` names the internal
construction schema, selected scope and witness. Keep it next to
`reply.txt`, the baseline and any measured candidate. A scope refusal can
warrant a separate `scope_projection.py` under `receiver_scope_projection/1`.
The receipt keeps the rejected reply's construction standing and projected
candidate's source identity. If projection cannot be admitted and a retry
remains, an eligible request can keep the same methods and ask for scoped
body strings. Compare observations on the retained and candidate sources.
[Worked evidence packet](../experiments/contract-variation-20261130/reports/20261202-ordinary-loop/README.md)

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

On the supplied-class route, a repeated refusal before candidate execution
can lead to a different typed request on the same basis. Read the
`construction_recovery` receipt for the source, authority, observer,
ordered histories and spent forms, then read the issued request or returned
blocker. A compiler refusal supplies form evidence. Runtime findings come
from the later measured candidate.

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

Read the [packing brief](../examples/packing.brief.json) for a source-linked
requirement before implementation, the [order book frame](../examples/orderbook-sweep.semantic.json)
for an authored public relation and probes, and the [usage-billing form](../examples/usage-bill.form.json)
for positive and forbidden behavior. Each example and its checks retain the
meaning and scope of that brief. A corresponding operation in another task
needs its own authority and observation.

1. Keep the prose brief. Resolve questions that change an observable result or a refusal. Make each function small enough to test as a unit, and specify the order of dependencies.
2. Run `uv run uroboros schema` for the JSON form schema. Read [the usage-billing form](../examples/usage-bill.form.json) for the relationship between `combines`, intent tests, and open AST subtrees. The [settings parser](../examples/pairs.form.json) demonstrates finite choices. Use `combines` to declare a function dependency. Seating gives the dependency a qualified name for scheduling. The renderer emits both module-level functions at module scope, where either can be public. Use the names printed by `check` when previewing calls.
3. Fill the module path, imports, test imports, docstring, objects, and function entries. Each function needs prose, operation categories, and executable pytest intent tests. `covers` names required behavior. `never` names `OUTPUT` operations whose undesired behavior the tests fence off.
4. Give each function its `premises`: the brief translated into what decides its witnesses. `inputs` types each parameter. `rules` are case splits on one input against constants, with `results` closed where the outcome set is finite. `relations` cover everything else: a defining relation `result == <expression>` where the brief states a formula, a refusal relation `(raised == 'Exc') == <condition>` where it states a refusal, property relations where it states properties, and `SILENT` where it says nothing. Each rule and relation carries the clause it translates. Write them `proposed`. The [age bands](../examples/age-bands.form.json), the [usage bill](../examples/usage-bill.form.json) and the [settings parser](../examples/pairs.form.json) show the three shapes. Comparisons between two inputs are relations, never rules.
5. Leave the function's outer `signature` and `code` at `null`. For a loop the catalogue covers, name an `archetype` and its parameters (`uroboros.harness.archetypes.CATALOG`); seating expands it into a template of expression holes. For any other fixed scaffold, use an optional `ast_template`. It can hold a signature and the structure settled by intent, with `{"$slot": "name"}` at an open position. Declare a slot in `choices` for finite alternatives or in `holes` for an `expr`, `stmt`, or `body` AST subtree. A template can restrict the constructor and operator families inside the holes through `syntax`. The harness derives the reply schema from those declarations. An untemplated function gets the full typed AST reply schema.
6. Seat, check and preview the form. The authoring gate checks compilation, intent tests, coverage and overlap of supported rules, and agreement with the current GSE reading. It compares supported relations as well as finite rules and records unresolved readings separately. Confirm the plain-words restatement `uroboros premises` prints through a separate recorded call or a person. The line requires confirmation. `build` performs its local confirmation automatically. An authored revision can use `seat --revises PREVIOUS_SNAPSHOT`, where the snapshot is the exact filled contract from the prior run. [How the reading is checked](SEMANTICS.md#how-a-reading-is-checked)

```sh
uv run uroboros seat FORM.json --out CONTRACT.json
uv run uroboros check CONTRACT.json
uv run uroboros premises CONTRACT.json
```

To run the authored form in one build, embed the same **proposed** seat form
under `form` in the framed JSON brief and run
`uv run uroboros --model qwen3.5-4b build BRIEF.json --out RUN`.
The framed module path, function names and input declarations must match the
form. The operator supplies the premises, scope, open scaffold and executable
tests. A separate local call reviews them against the original framed prose
before the ordinary line and its authoring gate run. Read `RUN/confirmations.json`
for the review receipt and `RUN/line/line.json` for the outcome. This route
uses the direct line and keeps contract hand-backs with the operator.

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

Use `--target /path/to/clean/git/repo` with `line` to admit a verified unit, or run `uv run uroboros-admission admit PLAY --target REPO` after reviewing it. Admission expects a clean target on `main`. It runs the target's `scripts/ci_local.sh` when present, or pytest, then audits the staged destination and commits those files with the certificate. Git hooks run against the placement's own index. The target's ordinary index receives only the admitted paths after Git confirms the commit. If your target enforces strict pytest markers, register the `detective` marker in its pytest configuration before running admission. Keep the exact admitted snapshot for later revisions. A failed placement returns a receipt describing the failure and any rollback.

If the receipt records a rolled-back certificate write, keep the checked play. After correcting the placement fault, rerun `uroboros-admission admit PLAY --target REPO` on that play. Report Git delivery only after the admission receipt identifies the resulting commit. A target test failure needs the actual failing check and its scope before choosing whether to revisit code, integration or the target environment.

The junction judges the points Detective pinned against confirmed premises.
It uses exact entailment for rules and evaluates relations at the recorded
call in the sandbox. A checked contradiction can produce a derived intent
test and a new writer request carrying each independent ground. The derived
test uses the existing confirmation. When the premises conflict, including a
supported joint proof that every authorized outcome at a bound call is
impossible, the line returns `intent:spec_conflict` to the contract author.

A record no premise decides becomes an `ask` in `RUN/questions.json`.
With an open question the line ends in `questions` and withholds admission.
Answer in a file of the `uroboros.answers/1` form and run
`uv run uroboros answer RUN/round_NN/contract.json RUN/questions.json ANSWERS.json --out NEXT.json`,
then run `line` on the revision. An `expected` or `intended` answer becomes
a premise at that call. An `outside_domain` answer declares the domain.
Detective re-verifies retained code against the revised specification.
State each function's input domain in its prose or as its `domain` so the
line can record out-of-domain witnesses without asking about them.
Keep Detective's generated tests intact for admission. An edited file is
refused as `unit:pin_edited` because the certificate binds the original tests.

Contract questions go back to the contract author. A runtime fault can be replayed once. A known Detective edge case can stop a repeated request after a supplied value made progress when the requested witness is unchanged. Retain the hand-back and its evidence for review.

## Test a fresh session

Give an operator a fresh prose brief and the [agent instructions](../AGENTS.md). Record which declarations and premises the operator supplies, then run the documented local entry point. Keep the original prose, the confirmed contract or refusal, the actual writer payloads, candidate and selected source, checks and any placement receipt. Use a fresh output directory and a disposable Git target. Grade outside generation. For a reliability comparison, hold the scope and run conditions fixed and use fresh task families. [Decision collection](LEARNING_LAYER.md#operator-protocol-for-corpus-collection)

## Run a stress campaign

For a new semantic-operator campaign, follow the [collection protocol](LEARNING_LAYER.md#collect-the-sicp-centered-corpus). Keep the question view, runtime outcome and actual next request so the corpus can distinguish symbolic action, model construction and independent acceptance. Use the verified v3 bundle for new captures.

A stress campaign is a fixed set of fresh briefs graded outside generation. Before the first model call, assign each task's project, family and split, record the brief, organization, grader and reference digests, and name the outcomes. `experiments/stress-20261127/` is the worked instance: [its README](../experiments/stress-20261127/README.md) lists the assignment, commands and falsifiers, and `campaign.py freeze` writes `assignment.json`, which `launch` re-checks.

1. Preflight with no model: `.venv/bin/python experiments/stress-20261127/campaign.py prepare --out DIR`. It checks the digests, that the public inputs hold only the brief and organization, that the independent grader accepts the held-out reference, that `uroboros project` offers the options used, and that the practice sittings prepare.
2. Launch only from the tree the gate released, in that tree's environment: `campaign.py launch --out FRESH_DIR`. It refuses without a valid `acceptance-go.json` and, unless `--allow-dirty`, refuses a tree with uncommitted changes. All live inference happens under that one command, one task at a time.
3. A prose project runs under `scripts/capture_run.py`, so a delivery, a refusal and an interrupted run each yield a verified bundle. The checkpoint is restored with the paired capture (`--resume-from`, `--resume-at`) in the sandbox with the network denied. The grade is attached to a new bundle that holds the captured before-state; the original bundle is untouched. [Capture and verify](LEARNING_LAYER.md#operator-protocol-for-corpus-collection)
4. A progressive class sitting is run by `experiments/stateful-build-20261127/run.py` through the installed `build` command, and `experiments/stress-20261127/handoff_sittings.py` converts the output into one bundle per task. A grade is attributed only to a level whose selected bytes match the graded claim; otherwise it is withheld with its reason.
5. Report each task under its named outcome. A refusal, a stop at a level or an unresolved project is a documented boundary with its bundle. Do not describe it as a delivery, and do not drop it from the report.

Independence is positional: the grader and the reference are written and frozen before the run, never appear in a public input, and run after generation. The grader's own tests show it accepts the reference and rejects each named fault. A single run is one observation of one model on one family.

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

A receiver build records a canonical artifact root for either spelling of
`--out`. A packed v3 bundle can move directories and still verify the same
selected source. For earlier relative receipts, verification recovers the
native root from captured invocation evidence or the archived baseline
source and its observer.

Read `RUN/receiver_contract.json` for the signatures, method observations and their source, and `RUN/build.json` for the selected implementation. A bare behavioral brief with no literal examples can take a local proposal and independent review before the first candidate. A recognized unresolved reading has a hand-back tied to the original clause. The observer executes the selected class in a sandbox. `checked_histories` identifies the finite obligations and supplied tests it satisfied. `--interface-attempts` sets a limit from 1 to 16 (default 8). Each attempt retains its request, reply, observations and selection decision.

On an ordinary build, `RUN/receiver_test_intake.json` can record a new public
protocol from a straight-line supplied test. Read its constructor, public calls
and assertion spans alongside the prose histories. A native equality assertion
uses Python equality. A native exception assertion accepts the named class and its
subclasses. Tests with additional Python still execute through unittest. The
actual writer request carries the comparisons and available observations. When
unittest and a separately replayed public call agree about a reached failure, the
line can trial a replacement of the method at that call. Read
`RUN/receiver_test_intake_checked.json` for the suite verdict and the separately
observed outcomes on the selected bytes. A source coverage hand-back can still
leave a method's broader behavior open after its supplied tests pass.

Ordinary builds can derive public histories before the first writer request.
For a keyed receiver, scope explicit clauses under the supplied method
headings. State what starts empty, what a write stores and returns, and what
membership, size or value calls expose. Describe what happens to the same key
on another write and state any preservation required on refusal. The compiler
binds these clauses to the typed declarations and composes their effects. For
example, “Raise ValueError if label is already in the registry, without
changing the registry.” and “Replace the existing value if label is already
in the registry.” predict different results and later reads on the same calls.
An explicit positive or nonnegative integer guard on a producer argument
derives its boundary controls. Wording that requires an exact integer also
licenses a Boolean counterexample.

An ordinary brief can also use a public formal reference such as
`reserve(label, amount)` in a requirement. The reader binds it to the
declaration and retains the sentence in `RUN/receiver_norms.json`. Keep
worked examples in their own section or use literal call assertions. A
closed proposal and fresh review in `RUN/receiver_roles.json` bind source
clauses to the supported keyed operations and guards. An independently
reviewed input guard can reuse a supplied public prefix and derive an
exception case before writing. The guard gives no expectation for a valid
result or a later state unless another obligation supplies one. Review
dissent, unrepresented source clauses and a missing legal prefix each keep
their own standing.

`RUN/receiver_keyed.json` records the exact clauses, compatible roles, bounded
rival cover and required observations. An independently reviewed relational
reading records its selected public cover in `RUN/receiver_semantic_opening.json`.
Both use the normal observer and communicate the authority and public histories
to the writer before observing a reply. The next scoped request carries the
reached contradiction or prerequisite, its dependency scope and the protected
observations. `RUN/receiver_opening_checked.json` binds successful checks to the
exact selected source. An unsupported or disputed clause keeps its source and
reason in its reading receipt.

Ordinary role review can also bind a factored scalar or keyed state program.
In `receiver_roles.json`, each reviewed branch records its predicate, state
effect and outward result. `receiver_keyed.json` carries the finite public
history plan, including scalar programs. A complete program with owned
storage can reach a compiled trial under `program_trial_*/`. Its decision
identifies the entering state, approved source, scope, measured gain and
protected outcomes. An unsupported representation leaves ordinary typed
construction available when the public contract is grounded.

For a draft state program, `receiver_roles.json` records the given histories,
typed replay findings and bounded alternatives. If the build asks a further
source question, read its public prefix, distinguishing call and candidate
results, or the single proposed revision it asks the reader to cite. A fresh
review still checks any choice against the source. When an open role reading
coexists with usable worked histories, the build can continue their separate
checks and repairs. The unresolved role remains a delivery residual.

On independent source dissent, read `source_revision` in
`receiver_roles.json`. The revision schema uses the same constructor and
method citation scopes as the compiler. The receipt preserves the exact
reply and the compiler counts repeated citations once. The comparison uses
the same legal calls on both programs. An earlier effect can explain a
later result when restoring that one transition changes the prediction.
Incompatible state representations leave that intervention unavailable.
A bounded search can supply another public prefix. Where the comparison
leaves the issue open, the fresh review can resolve a changed reading from
the cited clause itself. The issued review binds any confirmation to its
scope and records the reason. Predictions and any reviewer-proposed results
remain hypothetical. Separately given histories keep their authority. Follow
an open dispute into the fallback request for independently reviewable
histories. Replay verifies that request even when its author declines before
construction.

When a source reread repeats the rejected program, the receiver can compare
bounded typed alternatives on calls reachable by the competing readings.
It asks about one source-scoped public result and accepts an outcome beyond
the proposed choices or an open answer. An independent reader checks the exact
prefix and asserted result. A confirmed result enters the ordinary writer and
observer as a finite history. Unjudged setup calls carry no result obligation.
The run keeps remaining source clauses open and records the search bounds and
unavailable alternatives.

For supported worked histories, `receiver_roles.json` can begin with a
`basis_intake` record instead of a draft. The compiler searched typed
transitions against the given results. Read the actual `receiver_basis_choice`
calls for a separating public question or the remaining behavior choices.
An `outside` answer says the source settles a behavior beyond the listed
choices and sends the brief to ordinary role authoring. An `open` answer
leaves the source choice unsettled. The selected law still needs fresh
independent review before the compiler can try it as Python.

The current basis can retain a branch named by the source even when every
worked example succeeds. Read `source_sites`, `dimensions` and `latent_sites`
in `basis_intake` for the prospective binding. Whole-clause references can
link more than one operation. When the public-history route finds an applicable
sequence, it can ask the behavioral question directly against the original
brief. Other source questions can bind a specific customer requirement to
its operation. A rare branch question can ask what a later public read
observes after a given setup.
Only the original worked rows are given evidence at this point. The checked
opening and selected execution receipts show which newly warranted predictions
were actually measured.

An existing grounded public inquiry or exact repeated-key guard keeps its
ordinary observer and scoped repair path. Supplied test suites reach the
instrument's load check before optional source authoring. A suite load fault
has its own receipt and leaves the writer unopened.

In `receiver_contract.json`, `method_disposition` records whether an operation
has a given judgment, grounded behavior, or an unresolved source obligation.
Methods outside a literal-only brief have their own standing. An unexercised
operation in a prose contract can have a question for its immediate result and
another for its effect on a later read. Source questions use requirement IDs
from the customer's wording. Report unmeasured source requirements alongside
the checked finite result.

Read `receiver_public_relation.json` when the ordinary build grounds one or
more public clauses from the declarations and given histories. It records
the proposed source spans, any focused questions, and the deciding authority.
Read `receiver_public_relation_checked.json` for the linked outcomes that
completed on the retained source. A typed branch check carries the scope of
its legal history. Missing observation, source conflict and open source
coverage require separate decisions. Follow `checked_opening_relation` into
the actual writer request when a reached contradiction opens a method.

On receiver returns that cannot be encoded, inspect the exact outer kind in
`observations.json` and the expectation for the same reached call. An incompatible
kind can warrant repair. A same-kind failure leaves the value unavailable.
In an authored semantic repair, read the witness bindings and supporting
obligations in the actual `request.json`, including any rule that constrains an
intermediate role used to derive the expectation.

When `receiver_roles.json` contains `public_history`, the first source query
describes a constructor, given calls and the specific public distinction.
`receiver_history_review` records the fresh source reading. A reached
contradiction can guide a scoped edit while further source coverage stays
open. On an ordinary checked delivery, report the `selected` file and the
remaining scope in `receiver_unmeasured`.
`public_completion` records a later complete program when review can settle
it. An authored receiver frame enrolls each grounded target check alongside
the questions that distinguish rivals. A legally constructed receiver can
expose an authored result on its first method call. That result joins the
given histories on the same constructor and observation basis.

The ordinary route can compile a complete finite-domain receiver or settle
part of a directed graph receiver before the first writer request. Read
`RUN/receiver_construction.json` for the exact clauses, public operands,
generated histories and open cells. The trial and its observation are under
`RUN/compiled_opening/`. The decision records the exact selected source
when the shared checks adopt it. For a partial opening, the first request
opens the remaining method bodies, and the observer rechecks settled behavior
after those methods execute. [Opening rules](SEMANTIC_OPERATORS.md#open-a-directed-receiver)

An authored receiver history can declare an event and a collection projection.
Use the `projected` expectation channel for bounded membership, order, state
or identity at that event. A projection can read an earlier named capture.
Check `public_projection` in the observer's row for the event, capture origins
and any unavailable dependency. [Public projection wire](SEMANTIC_OPERATORS.md#observe-a-collection-at-a-public-event)

On the ordinary receiver route, read `RUN/receiver_coverage.json` for the public
commitments the bounded reader recognized and the histories that cover them.
`call_planning` records candidate call sheets and their bounds. The current
build can also ask for a finite witness on a missing source clause using
`receiver.coverage.witness/2`. The writer's checks may include either the
action return, a supported later public read, or both. A separating contrast
is optional. The source reviewer checks each asserted outcome, its cited
lines and the full public prefix on which it applies. The authoring receipt
names a directly specified literal or an independently reviewed finite
assertion for each channel. Read `RUN/receiver_semantic_authoring.json` for
the exact proposal and review and `RUN/receiver_coverage_checked.json` for the
checked channels. A missing continuation or review refusal leaves its source
scope open. Preserve the original brief and declarations when continuing.
For source role programs, the ordinary proposer and its bounded reread use
the same exact operand sorts as the compiler. Each candidate state sort
retains its legal scalar or keyed operations. The proposal can refer to an
argument only where its type supports that effect or return.
When an independent reviewer cites a source discrepancy, the bounded reread
receives the exact rejected hypothesis and the finding. A reviewer-proposed
trace can compare outcomes on the rejected hypothesis. It supplies no new
expected behavior. The trace uses typed public calls on the program's nullary
constructor. The revised program needs fresh independent confirmation.
If the reread cannot settle the issue, the history proposer receives the
outstanding source finding with its attribution.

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
[shared evaluator wire](SEMANTIC_OPERATORS.md#shared-wire-and-interfaces).
The finite frame can name a parameterized rule and declare alternatives at the rule's
definition. Each probe specifies both its role bindings and public execution context.
The controller seats its required outcomes separately from rival selection.
`RUN/receiver_semantic_opening.json` records the bound calls, signed outcomes
and their authorization. A lone separating singleton uses the existing
question path with its target evidence in `RUN/receiver_public_target_question.json`.
The question keeps its planner identity and executes the composed judgments
on that same receiver. Its receipt identifies the enforced prefix and the
checked evidence used by the writer.
For an enrolled set, `RUN/receiver_public_targets_checked.json` records observed
prefixes, contradictions and unavailable measurements. The writer receives
the same allowed outcomes and the checked discrepancy.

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
guards. The [experiment and handle formats](SEMANTIC_OPERATORS.md#production-paths)
describe the supported actions.

For a checked transition, read the applicable `semantic_question_*.json` alongside
the raw observation and the next attempt's `request.json`. A question can run
while a required behavior is contradicted if its own public setup is executable.
Read which predictions survived on the observed source before interpreting the
repair scope. A passing return value and its required preceding effect have their
own judgments.

If the exact public prefix cannot run, read `semantic_remaining.json` beside the
selected source. A known contradiction at a prerequisite can warrant a scoped
repair before the later question is runnable. The later question remains open.

The ordinary opening asks for complete Python method definitions. A scoped
repair can ask for Python body strings in the original single-method or
method-keyed envelope. The compiler checks offered declarations and grafts
the parsed body into its own class layout. Omitted methods stay in the
incumbent. Helpers and imports require authority from the request and pass
the ordinary declaration and import gates.

Read `wire_construction` for the issued scope and form. An exact-site request
shows the old expression and asks for one replacement Python expression.
Archived requests use their recorded forms during verification.

An ordinary broad opening on the unchanged starter uses the natural writer
message when the public contract and checked baseline already convey the
applicable decisions. Read the `receiver_natural_opening/1` rendering
receipt for the exact request identity. Generated traceback frames under
the run directory use relative paths in writer feedback. The observation
keeps the original traceback.

A checked lookup can open an exact expression at a `Name` path. The compiler
revalidates the observed path before grafting the replacement.
Read `wire_construction`, the `construction` warrant and the actual
`request.json`. A `prerequisite_trial` can supply the source for a later
edit while the selected source still reflects the previous public checks.
If the controller compiles a rank-operand edit,
read `compiled_repairs` in `build.json` for the witness, candidate observation,
and selection. The next writer reply can be unnecessary when the new source
passes the frozen histories and all other checked obligations.

On a failed build, inspect the last attempt's `decision.json` alongside its `candidate/observations.json`, if a candidate was produced. A row can show a correct return and a later row the first contradiction on that receiver. The bounded attribute comparison can help trace where the implementation kept or lost information. An unobserved attribute has no bearing on a public test result. A changed test inventory has its own refusal with the missing and added IDs. The build records the observer hashes alongside the selection.

A mixed edit can improve one public history and undo another. Use the selected path and digest in `build.json` for the handoff. The last writer reply, its candidate, and the source Uroboros selected can all differ. In the Integer Container replay the retained file came from `attempt_05/probe_02/`; `attempt_05/candidate/` contains the rejected two-method change. The decision names both experiments and the obligations each gained or lost. [Worked repair](../README.md#a-repair-the-model-never-proposed)

A checked return-phase trial appears under `compiled_phases` in `build.json`.
Read its `phase_trial_*/decision.json` beside the original writer attempt.
The warrant gives the exact expected and observed return and the measured
before and after field. The progress receipt records the check gained by the
typed edit and the incumbent checks it preserved. Use the selected file and
digest when the trial advances. [Return phase repair](SEMANTIC_OPERATORS.md#repair-a-measured-return-phase)

### Standard-library imports in a writer proposal

The writer may add ordinary imports for copying (`copy`), numeric and binary values (`array`, `binascii`, `cmath`, `colorsys`, `decimal`, `fractions`, `math`, `numbers`, `statistics`, `struct`), data structures and algorithms (`bisect`, `collections`, `functools`, `graphlib`, `heapq`, `ipaddress`, `itertools`) and text (`difflib`, `fnmatch`, `re`, `textwrap`, `unicodedata`). The same vocabulary covers a module fill and a supplied class. For example, a writer can choose `from copy import deepcopy` to isolate nested mutable data across calls. The behavioral contract establishes whether the resulting copy has the required semantics. Imports supplied by the contract author retain their original authority.

For mixed-purpose modules, use named imports. Examples include `from json import loads, dumps`, `from datetime import timedelta`, `from operator import itemgetter`, `from string import ascii_lowercase`, `from enum import IntEnum` and `from typing import Optional, Union`. Aliases are supported. The decoder and post-generation checker use the same tables in [the contract module](../uroboros/harness/contract.py). The receiver writer does not propose alternate spellings of known annotations; it fills under their supplied declarations.

New receiver imports go in the `imports` array as single import statements.
The compiler admits them under the existing policy and places them at module
scope. A checked direct statement refusal can authorize the compiler to supply
the admitted binding in the next scoped request. Read `fixed_module_import`
in the wire record. Existing imports from the supplied interface are already
available to the writer.

Named in-memory operations also include `csv.reader`, `writer`, `DictReader` and `DictWriter` with `io.StringIO` or `BytesIO`; `base64.b64encode`, `b64decode` and their URL-safe variants; `hashlib.sha256` and `blake2b`; and `urllib.parse.urlsplit`, `parse_qs`, `quote` and `urlencode`. Use `from … import …` for these members.

### Read the complexity and repair decisions

On a supplied-class build, open `RUN/specification_complexity.json` to see the finite contract that existed before writing began. Its policy changes one explicitly required outcome at one public call prefix. Each declared history is an available test. `full` gives the minimum number of those tests needed to distinguish the stated outcomes, or bounds with their search limit. `chosen_histories` names the witnesses. Supplemental Python tests keep their own results.

Each `attempt_*/budget.json` records the model, reply form, actual backend schema and its cost when present, measured complexity, output allowance, context window and HTTP deadline. A receiver request uses the allowance policy for its issued form and profile. `--interface-attempts` bounds completed replies. Incomplete replies use a separate bounded wire allowance, and a length stop can raise the allowance for the same construction. A scoped single-method construction gets the complexity for the histories that exercise that method and its downstream effects.

A refusal can yield `revise_unresolved_python_methods`. Read `python_repair`
for the exact prior reply, the retained sibling proposals and the methods
still open. The compiler checks those siblings separately for construction,
then combines them with the narrowed reply and rechecks the whole AST before
any observation. The original refusal has no runtime result. Historical v5
inline normalization continues to replay from the received and normalized
artifacts.

For a checked scoped repair, `receiver_checked_repair/1` records the
reached call, its expected and observed outcomes, the retained source and the
earlier attempt. An exact AST no-op has no new execution. A rejected trial
can contribute a different measured outcome on the same prefix. The request
labels editable definitions and read-only context separately. Review the
original and trial observations before assigning any causal interpretation.

On an executed failure, the source directory's `repair_guidance.json` records type, lint and receiver evidence used in repair. `ty` and Ruff each report whether they found a problem, completed cleanly, or could not measure the source. The public trace decides whether a proposed correction restores behavior. A malformed fill or AST no-op produces no observation; its checked refusal can change or narrow the next request and survives transport-only retries. Consult `decision.json`, `request.json` and `reply.txt` to see what changed on that call.
