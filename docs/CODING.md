# From a prose brief to verified Python

## Set up the runner

Install Git, [uv](https://docs.astral.sh/uv/) and Ollama. Check out [Detective](https://github.com/rohanvinaik/Detective) and [Wesker](https://github.com/rohanvinaik/Wesker) beside this repository, as `../Detective` and `../Wesker`. From the Uroboros checkout run `uv sync`, which installs both engines from those checkouts, editable, under a uv-managed Python. A change in either engine is what the next run measures. Make `qwen3.5:4b` available with `ollama pull qwen3.5:4b`.

`UROBOROS_DETECTIVE_PATH` overrides the engine roots for one run (the two roots joined by the platform's path separator). `UROBOROS_DETECTIVE_PYTHON` selects a different interpreter. `UROBOROS_LLM_ENDPOINT` overrides the model endpoint. On macOS, model-written code runs only inside an operating-system sandbox. `UROBOROS_SANDBOX=0` turns it off, and the run records `opted_out`. Run `scripts/ci_local.sh` before calling a change ready.

## Author the form

1. Keep the prose brief. Resolve questions that change an observable result or a refusal. Make each function small enough to test as a unit, and specify the order of dependencies.
2. Run `uv run uroboros schema` for the JSON form schema. Read [the usage-billing form](../examples/usage-bill.form.json) for the relationship between `combines`, intent tests, and open AST subtrees. The [settings parser](../examples/pairs.form.json) demonstrates finite choices. Use `combines` to declare a function dependency. Seating gives the dependency a qualified name for scheduling. The renderer emits both module-level functions at module scope, where either can be public. Use the names printed by `check` when previewing calls.
3. Fill the module path, imports, test imports, docstring, objects, and function entries. Each function needs prose, operation categories, and executable pytest intent tests. `covers` names required behavior. `never` names `OUTPUT` operations whose undesired behavior the tests fence off.
4. Leave the function's outer `signature` and `code` at `null`. For a fixed scaffold, use an optional `ast_template`. It can hold a signature and the structure settled by intent, with `{"$slot": "name"}` at an open position. Declare a slot in `choices` for finite alternatives or in `holes` for an `expr`, `stmt`, or `body` AST subtree. A template can restrict the constructor and operator families inside the holes through `syntax`. The harness derives the reply schema from those declarations. An untemplated function gets the full typed AST reply schema.
5. Seat, check and preview the form. An authored revision can use `seat --revises PREVIOUS_SNAPSHOT`, where the snapshot is the exact filled contract from the prior run.

```sh
uv run uroboros seat FORM.json --out CONTRACT.json
uv run uroboros check CONTRACT.json
uv run uroboros request CONTRACT.json QUALNAME
uv run uroboros line CONTRACT.json --out RUN --contract-writer frontier-session
```

`line` uses the local 4B profile unless you select another profile with `uroboros --model PROFILE line`. `--ceiling 2` allows up to two local repair decisions per function. `--mode escalate` records a hand-back from the first play. `play` runs a single pass, and `reissue` clears one function for a manual retry.

The write request logs the contract score, reply form and output reservation. Calibrated forms derive that reservation from measured successful calls. A form with no matching calibration records the profile fallback explicitly. The context window grows to fit the assembled request and the reply reservation. The shipped 4B profile has measured calibration for expression holes. Whole-body and full-AST calls use the logged profile reservation until there is calibration for those forms.

## Read the result and admit it

Start with `RUN/line.json`. It points to the last play and records repair rounds or escalation. The play directory contains `play.json`, `contract.json`, `calls.jsonl` when a fill was needed, and `handbacks.jsonl`. A verified play contains generated Python, intent tests, Detective's tests, and `tests/detective/certificates.json`. Use a new output directory for each attempt.

Use `--target /path/to/clean/git/repo` with `line` to admit a verified unit, or run `uv run uroboros-admission admit PLAY --target REPO` after reviewing it. Admission expects a clean target on `main`. It runs the target's `scripts/ci_local.sh` when present, or pytest, then commits the files and certificate. If your target enforces strict pytest markers, register the `detective` marker in its pytest configuration before running admission. Keep the exact admitted snapshot for later revisions. A failed placement returns a receipt describing the failure and rollback.

The line reads each record Detective pinned against the function's prose and intent tests: the junction. A record the intent does not decide becomes an `ask` in `RUN/questions.json`. A record the judge reads as contradicting the intent, such as a boundary witness returning the wrong band, becomes a derived intent test. The function is reissued against it, and the derived test becomes a `confirm` question. While any question is open the line ends `questions` and admits nothing. Answer in a file of the `uroboros.answers/1` form and run `uv run uroboros answer RUN/round_NN/contract.json RUN/questions.json ANSWERS.json --out NEXT.json`, then run `line` on the revision. A revision keeps the written code, so Detective re-verifies it against the larger specification. State each function's input domain in its prose or as its `domain`: Detective pins inputs outside it too, and a witness outside a declared domain is recorded, never asked. Do not edit Detective's generated test files before admission. An edited file is refused as `unit:pin_edited`, because the certificate belongs to the tests Detective wrote.

Contract questions go back to the contract author. A runtime fault can be replayed once. A known Detective edge case can stop a repeated request after a supplied value made progress when the requested witness is unchanged. Retain the hand-back and its evidence for review.

## Test a fresh session

Give a fresh frontier model this repository and a prose brief for a small, unfamiliar module. Ask it to author the form, seat and check it, run the documented local line, and report the terminal result. Keep the authored form and the exact reply schemas with the run. Check how much of the implementation was open and what AST the local model actually supplied. Use a new output directory and a disposable Git target. Record the original brief, time to a checked contract, any questions, the saved contract and `line.json`, the target gate, and the certificates. A useful authoring target is a few minutes to half an hour. To assess reliability, repeat across unfamiliar tasks and compare review and correction effort with a direct implementation of each brief. Keep independent acceptance cases outside the authored contract until after the run.

## What the trials established

- **Usage billing.** Qwen3.5 4B supplied both expression subtrees. The run passed Detective and the target's Git admission gate. An independent oracle agreed on 65,536 input combinations. The excess-usage function retained two candidate-equivalent mutants in its receipt. In a separate run with a deliberately wrong rate expression, Detective's hand-back led to one local reissue, verification, and admission.
- **Fresh-session image buffers.** A fresh contract author seated and checked a form in about two minutes. The local model supplied three expression subtrees. The intent tests exposed incorrect alignment arithmetic, and the first run escalated after repeating the rejected proposal. With the repair hand-back carrying the rejected code and Detective's observations, a full rerun from the original contract corrected the alignment in one typed reissue. Both functions reached Detective's complete standing with zero recorded residuals, passed Git admission, and passed 8,406 independent cases.

- **Six fresh sessions, 2026-11-12.** Six fresh contract authors each turned an unfamiliar brief into a checked contract in three to six minutes. The briefs were [age bands](../examples/age-bands.form.json), [money rounding](../examples/money.form.json), [slugs](../examples/slug.form.json), an [ISBN-10 chain](../examples/isbn.form.json), [durations](../examples/duration.form.json) and [range merging](../examples/ranges.form.json). Every author checked their intent tests against a reference implementation of their own. The held-out [acceptance checks](../examples/acceptance.py) were written before any run.
  - Only age bands, two expression holes, reached a certificate, and it passed all 352 acceptance cases.
  - Every brief that needed statements or a loop body failed on Qwen3.5 4B and on Qwen3 8B alike. The 4B wrote code that cannot run: it called a module as a function, read undefined names, recursed forever. The 8B wrote plausible, wrong code and truncated body replies at 4,096 tokens.
  - Detective and the intent tests rejected every wrong fill, and no certified unit failed its acceptance check. That covers two naturally certified units, so it is a small sample.
  - Giving the 4B the failing assertions as well as the failing test names changed none of six paired repairs into a pass.
  - With weak intent tests and an off-by-one fill (`age < 12`), the line certified a wrong age-bands unit COMPLETE. Detective's own first witness, `age_band(12) == "teen"`, was the bug. Admission's intent check now reads Detective's witnesses against the prose, and it holds that unit back on exactly that record.

- **Choosing the junction's judge, 2026-11-12** (`scripts/judge_benchmark.py`; live, temperature 0, no thinking). The benchmark showed each candidate 51 witnesses: one distinguishing and two agreeing witnesses for each of 11 first-order age-band mutants that survive weak intent tests, plus 18 correct records at the boundaries. The writer, Qwen3.5 4B, named the right value for 9 of the 11 mutants, with 7 false holds on 39 correct records. Qwen3 8B named it for 2 of 11 (3 false holds). Qwen3 4B Instruct named 4 of 11, but left 8 of its 14 calls without a verdict. Granite 4.2 8B named 1 of 11, with no false holds, and Gemma3 4B named none. No model other than the writer judges well enough, so no `judge` is configured: the writer judges itself, and every admission says `self-judged`. The falsifiability law asks for a judge that can disagree with the writer, and none of the small local models measured here can yet. A false hold costs a reissue against a wrong derived test until the teacher rejects it; it never costs a wrong certificate.

The shipped write calibration covers the two successful billing expression calls. Statement holes, body holes, and full AST fills are supported by the schema and use the profile fallback until measured calibration is available for those forms.
