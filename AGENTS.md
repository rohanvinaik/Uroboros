# Uroboros: operate a coding conversation

Uroboros makes the engineering between a request and working Python an executable process. Intent, candidate design, construction and repair must share one changing state of warranted commitments, observations and eligible actions. The compiler’s enforced move and the writer’s actual request must derive from the same decision. The next checked execution feeds back into it. The table below describes the current CLI routes. Report any open obligation or missing handoff at the boundary the run actually reached. The [overhaul specification](docs/THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#the-interwoven-compiler-and-writer-loop) governs changes across them. [Project thesis](docs/THESIS.md) · [Codex-assisted repair](experiments/assisted-print-shop/README.md#how-the-local-writer-recovered-on-its-own)

As the operator, preserve the original prose and use the entry point that matches what the person supplied. With a supported brief, let the local system propose and review the design. In an assisted run you may frame the request, author a proposed contract or supply technical declarations on the person’s behalf. Let the writer fill the Python choices the current decision leaves open. An authored attachment supplies attributed input where supported. In the handoff, say which decisions the operator supplied, which the line made, what was checked and where the result landed. [Coding runbook](docs/CODING.md)

**Carry the evidence to the decision it can inform.** Read the actual
observation, which alternatives it distinguishes, the deciding source or
contract clause, and the action that consumes it. Tie each claim to its
deciding basis. For observed behavior, record the source revision, input or
history, observer and scope. Carry required and forbidden outcomes, allowed
alternatives, and open questions. Agreement among
rivals, a missing separator and exhaustion of a question queue each leave
an applicable specification check in force. Compare the actual reply schema
and request with the compiler rule, including exact exclusions and which
observations belong to the retained and rejected sources. An instrument
failure can explain why a point is open. It supplies no behavior verdict for
that point. Recheck transferred facts under the destination's authority. At a
changed decision, inspect the request really sent and keep every still-valid
support it needs. [Thesis](docs/THESIS.md#evidence-must-reach-the-decision-it-can-inform) · [Build requirements](docs/THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#evidence-propagation-across-the-build)

## Run a brief

Use the [operating decisions guide](docs/OPERATING_DECISIONS.md) to trace a hand-back from its checked basis to the next action. It covers framing dissent, open intent, unavailable measurements, checked conflicts and delivery. The worked everyday cases show how to read a v3 decision and its consequence.

For a stress campaign, assign the family, split and condition before running the brief. Wrap the ordinary installed CLI with capture and preserve every outcome. Verify each bundle. Use the question view as the input to a replay and the outcome view for scoring after the decision. Keep fresh local inference, replay and scripted runs distinct. Record what actually reached the next decision and the basis on which the observer checked the selected source. [Corpus collection](docs/LEARNING_LAYER.md#operator-protocol-for-corpus-collection) · [Stress collection](docs/LEARNING_LAYER.md#collect-the-sicp-centered-corpus)

1. **Keep the request.** Save the original prose as `brief.txt`. You choose a Python filename, function names and a fresh output directory unless the person specified them. Ask in ordinary words when a missing choice changes externally observable behavior. A person can describe inputs, results, boundaries or failures in their own words; the operator supplies JSON, types, commands and paths.
2. **Check the runner.** From the Uroboros checkout, use `uv sync` with Detective and Wesker checked out beside it. Check `uv run uroboros --help` and that the local Ollama server has `qwen3.5:4b` available. The CLI profile is `qwen3.5-4b`. [Runner setup](docs/CODING.md#set-up-the-runner)
3. **Choose the entry point.** Run the appropriate command below. Keep the output directory and the exact input. Read the returned record before trying another route.
4. **Continue from the result.** Keep `RUN.invocations/` beside the native run directory. Each attempt to launch or resume has its own input and exit receipt. Let the line handle its bounded code retries. Handle a contract question, a user decision or a delivery fault according to the outcome table below.
5. **Hand back the result.** Use the selected source or delivery path from the run, one example in the person's terms, and any unresolved requirement that affects use. For Git delivery report the commit from the successful admission receipt.

| Input and requested output | Run from the checkout | Start reading here |
|---|---|---|
| Prose for one Python module | `uv run uroboros --model qwen3.5-4b build brief.txt --path module.py --out RUN` | `RUN/build.json` |
| Prose and a supplied Python class with behavior across calls | `uv run uroboros --model qwen3.5-4b build brief.txt --interface base.py --starter impl.py --path impl.py --out RUN` | `RUN/receiver_contract.json` and `RUN/build.json` |
| Prose and a supplied class, with a proposed and independently reviewed relational frame | `uv run uroboros --model qwen3.5-4b build brief.txt --interface module.py --path module.py --derive-receiver-semantics --out RUN` | `RUN/receiver_semantic_authoring.json`, then the question and build records |
| Framed brief after a framing refusal | `uv run uroboros --model qwen3.5-4b build brief.json --out NEW_RUN` | `NEW_RUN/build.json` |
| Framed module brief with an authored `semantic` frame | `uv run uroboros --model qwen3.5-4b build brief.json --out RUN` | `RUN/semantic.json` and `RUN/project/project.json` (use `RUN/line/line.json` with an explicit zero design budget) |
| Framed module brief with an operator's proposed seat `form` | `uv run uroboros --model qwen3.5-4b build brief.json --out RUN` | `RUN/confirmations.json` and `RUN/line/line.json` |
| Confirmed module contract | `uv run uroboros --model qwen3.5-4b line CONFIRMED.json --out RUN --inquiry-budget 2` | `RUN/line.json` |
| Prose for a two- or three-module command taking one string argument | `uv run uroboros --model qwen3.5-4b project --from-brief brief.txt --out RUN` | `RUN/project.json` and the selected design's report |

For the prose-project route, state the public module and callable, its single string parameter and return type, and the required command-line outputs and exit behavior. Supply those technical declarations from the conversation. Use `--organization FILE` for authored module counts, ownership and import edges. Use `--semantic-contract FILE` for an authorized finite check of the assembled public callable. Resume with the same brief, run directory and options. The checkpoint can supply both pinned attachments. Optional `guidance` carries design preferences. Add `--taste` for the form pass. For requested project Git placement, supply `--target REPO` and report the commit only from a placement receipt. [Project controller](docs/PROJECT_CONTROLLER.md)

If two readings of a prose project disagree, read the design's `source-dispute.json` for the scoped source decision and `design-learning.json` for the measured separation. On `project:source_dispute_open`, use the `report.json` residual to ask about the specific disputed behavior. Keep the older run and use a new brief and run directory for the person's clarified intent. [Operating decisions](docs/OPERATING_DECISIONS.md#read-the-hand-back-and-act)

For a single concrete class, use its own filename for `--interface` and `--path` and omit `--starter`. Include any supplied examples and pass each supplied unittest file with `--behavior-test`. A `checked_histories` receipt names the selected Python file and the finite evidence checked on it. Return that exact file and describe the observed behavior. A mixed edit may be rejected and one of its method bodies subsequently selected through an experiment. Follow the selected source digest in `build.json` even when it differs from the most recent writer reply. [Class build workflow](docs/CODING.md#build-an-implementation-of-a-supplied-class)

Read `receiver_test_intake.json` when a supplied test contributes to the ordinary receiver history. It records the public calls and the original comparisons. Read `receiver_test_intake_checked.json` for the native verdict and the separate public replay on the selected source. Report any remaining source obligation alongside the measured result.

On an ordinary receiver build, read `receiver_contract.json` for given histories and per-method disposition. `receiver_public_relation.json` records scoped source bindings, exact or reviewed authority, and open readings. `receiver_public_relation_checked.json` records which linked histories finished on the selected Python. Follow a reached contradiction into the actual next writer request. In `build.json`, read `compiled_phases` for return-phase trials and `compiled_repairs` for rank repairs. Return the exact Python file at the `selected` path and report any source requirements listed in `receiver_unmeasured`. [Read the decision](docs/OPERATING_DECISIONS.md#read-the-hand-back-and-act)

When a scoped Python reply includes an unopened method, read
`attempt_NN/reply.txt` and `decision.json`. A `scope_projection` receipt
preserves the original scope refusal and identifies a separately compiled
proposal in `scope_projection.py`. Follow the projected candidate's own
observations and the selected source. If the attempt instead requests scoped
body strings, inspect the next request for the unchanged editable set.

For an authored receiver frame, pass `interface.semantic` in the framed brief. Supply the relation and its source authority, then the legal public protocol and finite policy. Use `--derive-receiver-semantics` to request a proposed frame and independent review. The ordinary class route also derives supported checks from prose. On either route, follow the question, raw observation and actual next request before reporting what the controller learned. Keep source readings, measured behavior and independent acceptance distinct. [Write and read a semantic experiment](docs/SEMANTIC_OPERATORS.md#production-paths)

## Hand the contract to the local writer

- **Through `build`.** The free-text route asks a local call to propose the function declarations from the brief and uses a separate call to review that framing. A framed JSON brief supplies `path`, `doc` and `functions`, with a unique `name`, `prose` and `inputs` for each function. Uroboros derives proposed executable premises and the draft, asks a fresh local call to check the premise restatement against the supplied intent, and finalizes the intent tests and scaffold before running the line. Keep the original prose alongside any reframing. [Framed example](examples/packing.brief.json)
- **Through an authored form.** If the reader cannot derive a contract, you can author the form yourself. Run `uv run uroboros schema` and follow the form example. Supply the module, declarations, dependencies, domain, source-linked premises and executable tests for required and forbidden behavior. Leave implementation cells open. Embed the proposed form under `form` in a matching framed brief for `build` to request independent review of the exact premises, scope and tests. You own contract hand-backs on this route. For manual confirmation use `seat`, `check` and `premises`, obtain independent confirmation, and run `line` on the confirmed file. A change in what the contract says requires a fresh confirmation. [Author the form](docs/CODING.md#author-the-form) · [Independent confirmation](docs/CONFIRMING.md)
- **Inspect the actual handoff.** `uv run uroboros --model qwen3.5-4b request CONFIRMED.json QUALNAME` shows the initial payload for an open function. Use the qualified name from `check`. The writer sees the function's prose, intent tests, scoped declarations, available dependency source and scaffold, along with a reply schema for the open cells. The line sends it automatically, one function at a time. The confirmed premises remain the basis for witness judgments. `round_*/calls.jsonl` records the requests actually sent, including retry evidence and schema. [Exact handoff and retries](docs/CODING.md#inspect-the-writer-handoff)

## Follow the outcome

| What the run reports | Operator's next move |
|---|---|
| Framing or reader refusal | Read the refused declaration or span. Supply supported wording or an authored form and keep the original request for comparison. |
| Code contradiction or failed test | Let the line run its bounded retries. It can reopen the failed function, reuse the rejection and add a premise-derived test when the witness is decidable. Read the last hand-back if it reaches its ceiling. |
| Open intent question or conflicting premises | Resolve the specific user-visible distinction or revise the proposed contract. Use `uroboros answer` with the exact filled snapshot, `questions.json` and an attributed answers file when the line issued questions. Then rerun against the resulting contract. |
| Instrument or delivery fault | Retain the candidate and the receipt. Address the reported tool, measurement, target gate or certificate fault before retrying that operation. |
| Checked module | Use the source under `selected`, or use `uv run uroboros-admission admit PLAY --target REPO` for Git delivery. The target must be clean on `main`. You can also pass `--target REPO` to `build` or `line`. Require an `admitted` receipt with the commit before reporting Git delivery. |
| Checked prose project | Return the reported delivery directory, its invocation and integration evidence. Include any independent acceptance result. If the person requested Git delivery, report the commit verified by the placement receipt or the specific placement refusal. |

[Result and admission guide](docs/CODING.md#read-the-result-and-admit-it) · [Worked operator example](experiments/assisted-print-shop/README.md)

## Change Uroboros

Start with [the required compiler and writer loop](docs/THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#the-interwoven-compiler-and-writer-loop) in the build specification. Trace every decision producer, field, enforcement rule, consumer and issued request that the pass changes. For decision flow, read [the semantic operators](docs/SEMANTIC_OPERATORS.md) and [the architecture](docs/ARCHITECTURE.md). Follow the actual path from authored authority through selected experiment and checked transition to the next request. Preserve each stage's evidence and authority. For corpus changes, keep the blinded question independent of its outcome. [Run record contract](docs/RUN_RECORD.schema.json)

Check the [completion contract and joint validation](docs/THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#completion-contract-and-joint-validation) before signing off. Keep the working Python interface and trace ordinary `build` from intent through the enforced move, the actual writer request and the next decision. Record which checks reached that boundary, the remaining gaps and any assistance that supplied a decision.

Keep functions small and specify their dependencies. A contract can fix AST structure that intent already settles and leave typed subtrees for the local model. Receiver suite requests use Python method definitions or scoped Python body strings. Exact-site requests use a Python expression. Check declarations, scope and canonical AST before grafting the parsed subtree into the class. For a narrowed construction retry, read the retained sibling proposals and unresolved methods before reporting progress. Use intent tests for required and forbidden behavior. Preserve hand-backs and certificate qualifications. Follow Detective's typed decisions and verify changes through the actual command. Run the ordinary pytest suite and an installed-entry-point check when changing the package or runner.

Work on `main` and keep changes in this repository. Gate a change with `scripts/ci_local.sh` on the exact tree being committed. When other work is in the tree, verify the commit as committed in an export. Record the pass brief in the owning specification before building, freeze changed interfaces in module docstrings, and keep the engineering receipt. Update the current documentation in the same commit. Keep dated outcomes in the [build history](docs/BUILD_HISTORY.md) or their experiment bundles.

Inspect symbol references before deleting code. Use Serena's reference search when available.

The original input-only crawler is documented in [docs/LEGACY_CRAWLER.md](docs/LEGACY_CRAWLER.md).
