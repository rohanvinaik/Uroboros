# Architecture

Uroboros puts a checked contract between the frontier author and a local build driven by Detective over Wesker. The contract records the intended interfaces, dependencies, and executable obligations. It can fix AST structure and declare which values or subtrees remain open.

## Authority

| Component | Authority |
|---|---|
| Person | Chooses what the program should do and which failures it should expose |
| Frontier author | Defines the functions and dependencies, writes intent tests of both signs, and checks the contract |
| Local model | Fills open AST cells, supplies a scoped witness when Detective asks, classifies an ambiguous hand-back, or, as the junction's judge, reads a pinned record against the intent. A reading is only ever a proposal: a contradiction becomes a derived test that the teacher must confirm |
| Harness | Validates and renders ASTs, bounds repair, follows Detective's typed decisions, and controls placement |
| Wesker | Generates the AST mutations for the declared regime |
| Detective | Measures the alternatives, verifies pins, and emits the typed next action or residual |

## Execution

`harness.contract` seats and validates the author's form. `call_order` gives a bottom-up schedule. `call_context` includes the current function, its contract and already-written dependencies. `call_schema` constrains the AST during decoding. A template can expose finite labels and typed expression, statement, or body subtrees. The same grammar tables drive decoding and `fill` checks. Model-written code may not use a forbidden builtin (`decisions.FORBIDDEN_NAMES`), a dunder name or attribute, or text spelling a dunder, in any scope, and may add imports only from `contract.FILL_IMPORTS`. That rule is a guard against direct reach, not a sandbox. `render_module` compiles the checked AST itself before generating Python from it, so the source is always the tree that was checked.

`harness.model` builds the native Ollama or compatible HTTP request. The write budget scores the structured contract, test ASTs, dependency ASTs, and object expressions. For a measured reply form, the profile derives the output allowance from that score and the calibration for the model and thinking setting. Uncalibrated forms record the profile fallback. The Ollama context window fits the assembled prompt, reply reservation, and chat framing within the declared model capacity.

`harness.daemon` follows Detective's structured decisions over Wesker. After setup it runs the action Detective names, supplies a typed witness when requested, or carries the ending forward with its evidence. It records each action, test observation and hand-back. A reissued fill receives the rejected code rendered from its saved AST, the receiver's `code_wrong` judgment, and Detective's named failing tests or other observed evidence. The response stays constrained to the contract's AST schema. `harness.line` bounds reissues and hands contract questions upstream. One replay is available for a machine fault. A second fault, unchanged evidence, abstention, or the configured ceiling ends local repair. When several audits report the same failing authored test, the loop gives the function that owns the test the first repair opportunity and remeasures through Detective.

`harness.admission` checks terminal routes, source and intent-test identity, certificate identity and the reported generated tests. It asks Detective whether each generated test file is still the one it wrote, by the content digest Detective stamps, and refuses one edited since or never stamped. Its gate is the junction (`harness.junction`, the design's item 1). It reuses the loop's junction for a function when that record's pin digest is unchanged, and otherwise runs it. Any junction hand-back, or any derived test the teacher has not confirmed, holds the unit back (`held_back`). A judge call that left no verdicts refuses it. `admission.json` records the judge, the writer, `self_judged`, and the sandbox state. A self-judged unit's commit message says so. With a Git target, it runs the target's gate inside the sandbox, writes the certificate with Detective, and commits the admitted files. Failed placement restores the paths it touched. A replacement must reference the exact contract snapshot of the previous admission.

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

**The guarantee.** Suppose a written Q passes the intent tests and differs from the intended P* by one Wesker operator. Then Detective's converge contains a witness separating Q from P*, unless that mutant is one Detective could not distinguish. A judge that can disagree with the writer, reading that witness against the intent, catches Q. A certified-but-wrong unit therefore needs one of three things: an error more than one mutation from correct, a failed distinguishing search, or a misread by the judge. The line reports which of these it cannot rule out. As built, the judge is the writer itself, recorded on every unit as `self_judged`. The benchmark found no other small local model that reads the intent better (docs/CODING.md). So the third escape, a misread by the judge, is the expected failure for errors the writer itself makes: a model that wrote `age < 12` believing it correct is the likeliest to read `age_band(12) -> 'teen'` as entailed. The falsifiability law is therefore not yet met. Configuring a judge that can disagree (`MODELS[writer]["judge"]`) meets it.

## The build

Each item reuses components that already exist. Items 1 to 3 close the loop; 4 and 5 complete the substrate.

1. **The junction, inside the loop.** Every record Detective pins for a function is read against its intent by a judge, which by design is not the writer. Until a model that judges better is measured, it is the writer, recorded as `self_judged`. Four verdicts, each a distinct sign:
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

The [legacy crawler architecture](LEGACY_ARCHITECTURE.md) describes the input-only predecessor.

Detective's [Communicating Determinism](https://github.com/rohanvinaik/Detective/blob/main/docs/theory/COMMUNICATING_DETERMINISM.md) supplies the record design. Distinct remedies have distinct typed states. The loop consumes Detective's decision and keeps its evidence and qualifications through reissue and admission.
