# Same-task retained-learning follow-up

This isolated extension measures two additional RLE runs after the original four-run local-4B follow-up completes without drift. It reuses the actual three-rule ledger retained by the original RLE/inquiry-2 run: one rule originated in that run's own experiment and two in its junction observations. This is same-task cross-run reuse. It is neither cross-problem transfer nor a seed derived from the baseline run. No held-out inputs, expected values or acceptance outcomes supply the seed.

The seed source is `.detective/fresh-campaign/local4b-followup-01/01-run_length_encode-inquiry-2/project/attempt_00/learning-memory.json`. Its exact 44,228 bytes have SHA256 `6625f2840571a081340aa04e5c02043ed57266ef5fd3fdc13e943c8602aca423`; `learning.validate` accepts all three rules. The original controller artifact manifest binds those bytes and names that ledger as its retained memory. The donor's selected round is `attempt_00/round_01`, with checked admission and module SHA256 `1291a660bd18e94f28447f49bf79e5eb7e11c6e23b9ff7c8cf5d848a4403e282`. `preparation.json` records this pure provenance verification. It does not claim a new admission or acceptance measurement.

Predeclared order: retained RLE/inquiry-0, then retained RLE/inquiry-2. Each run starts a new project with the same copied seed bytes. The second run does not inherit the first retained run's new ledger. All other options match the original campaign: design budget 2, ceiling 2, active learning questions 0, taste enabled, repair rendering `record`, no placement target, and model profile `qwen3.5-4b`. Retention, destination checking and application remain active at question budget zero. The comparison is diagnostic: two extra unreplicated runs can describe observed call counts, decisions, delivery and held-out behavior, not establish a general causal estimate.

The installed command for each arm is:

```
.venv/bin/uroboros --model qwen3.5-4b project CONTRACT --out PROJECT --design-budget 2 --ceiling 2 --inquiry-budget N --learning-budget 0 --learning-memory ABSOLUTE_COPIED_SEED --repair-render record --taste
```

`N` is 0 or 2. `options.learning_memory_file` in measurement and selection validation is the same absolute copied seed path passed to the CLI. The selected project's `initial_learning` digest and `learning-original.json` must also equal the frozen seed before independent acceptance is attempted.

Before any generation, the runner requires the original campaign's `completed` receipt, exactly its four declared arms, equal per-arm result records, and unchanged before/after fingerprints against its original basis. The compared basis itself is frozen here as `compared-basis.json`, SHA256 `6db2bcfe0f254103d2aee1a82055e34a23be0491c596f4b9f0c5fa156e00b966`. A pending, interrupted, refused or drifted original campaign does not authorize the extension. The donor selection and ledger are revalidated; the fixed independently confirmed contracts are copied through the reviewed helper. This plan, runner and exact seed are copied or hashed before generation.

The extension imports the reviewed `live-followup/run_followup.py` and reuses its snapshot, process, selected_delivery, accept, observations and wire_summary functions. It does not duplicate the observer, runtime/model fingerprinting, admission-selection logic or acceptance instrument. Source/runtime/profile/model/server/environment fingerprints must match the original four-run basis before generation and remain unchanged before and after each new arm. Git head/status receipts are compared with the original recorded receipts. The extended snapshot additionally binds this plan and script, their output copies, preparation record, source/copied seed bytes, donor project/selection, original campaign/result/basis receipts and copied inputs. Any drift stops later runs.

The first retained attempt refused before generation because only `CODEX_TOOL_CALL_ID` changed between invocations. That zero-call refusal remains intact. The declared cross-run comparison now allows only a value change to this invocation identifier when both receipts contain valid hash values. `original-comparison.json` and the top-level receipt record its old and new hashes explicitly. Stored snapshots retain their actual complete environment maps; no receipt is normalized. Every other environment key, source/model/runtime field and key-presence change remains checked. Within the new campaign, all keys including `CODEX_TOOL_CALL_ID` must remain identical before and after each run. This exception also applies to the planned post-fix diagnostic's cross-run model/environment comparison.

Each project retains the original 900-second owned-process limit. Independent acceptance uses the original frozen held-out script and sandbox driver only after successful CLI exit and a checked, attempt-owned selected delivery. Full process, wire, inquiry, retained-learning, exact contradiction, bridge-candidate, construction and taste evidence comes from the reviewed helpers. Missing measurements remain named; no output or failed artifact is promoted through a fallback search.

Run only after parent review and after the original four-run campaign has completed without drift:

```
/Users/rohanvinaik/Projects/SquishOS/ops/agents/bin/owned-run --label local4b-retained -- .venv/bin/python -B .detective/completion-drafts/retained-followup/run_retained.py --out .detective/fresh-campaign/local4b-retained-01
```

The output must be new. `retained.json` distinguishes completed, refused, drifted and interrupted execution; completion means both scheduled measurements were attempted, not that either delivered. No model generation, metadata request, Detective measurement or acceptance execution is part of preparation. The parent owns live execution and interpretation.
