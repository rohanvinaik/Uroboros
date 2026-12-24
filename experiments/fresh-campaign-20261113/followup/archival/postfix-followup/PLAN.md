# One post-fix split diagnostic

This isolated diagnostic schedules exactly one `split_escaped` run with inquiry budget 2, design budget 2, ceiling 2, active learning questions 0, taste enabled, repair rendering `record`, and no restored learning seed or placement target. It uses the original independently confirmed fixed contract and original held-out acceptance instrument. It does not revise intent, reconfirm premises or train on acceptance data.

The parent supplies the full gated Uroboros commit through required `--expected-head`. The wrapper checks the actual Git HEAD before and after execution and refuses a different revision. It records a new complete source/runtime/model/environment basis and requires that current basis to stay unchanged throughout the run. This is explicitly a post-fix source comparison: the current implementation may differ from the original four-run campaign, and the receipt records both implementation fingerprints and changed file names. It never represents the two source versions as identical.

The previous campaign's model profile, API/endpoint, served model digest, server version, interpreter/packages and environment must match. The sole cross-run environment exception is the reviewed change to `CODEX_TOOL_CALL_ID`: both actual hashes are recorded, neither stored environment map is normalized, and missing/malformed identifier values are not exempt. All environment keys, including this identifier, must remain identical within the new run. The wrapper reuses the exact frozen comparator from the retained-learning runner; it does not alter that runner, its plan, seed, provenance or live receipts.

Fixed inputs, owned subprocess execution and wire observation, selected-delivery validation, measurements and independent acceptance reuse the reviewed `live-followup/run_followup.py` helpers. The one project uses the installed command:

```
.venv/bin/uroboros --model qwen3.5-4b project CONTRACT --out PROJECT --design-budget 2 --ceiling 2 --inquiry-budget 2 --learning-budget 0 --repair-render record --taste
```

`options.learning_memory_file` stays null and the command has no `--learning-memory`. The original 900-second project limit and sandboxed held-out acceptance checks remain intact. Acceptance runs only after successful CLI exit and a checked, owned, hash-verified selected artifact. Refusals, timeouts, unresolved states and drift remain named results; there is no failed-candidate fallback.

Before generation the wrapper pins its own script, plan, copied plan, the frozen comparator, original comparison basis, fixed inputs, installed entry point and current package/cassette/runtime/model/environment fingerprints. Those actual receipts are retained before and after the single run. Git status is recorded for review alongside the required HEAD; the actual source fingerprint is the content basis. No production modification, model request, metadata request, Detective execution or acceptance execution occurs while preparing this diagnostic.

After the parent gates and commits the fix, it may run:

```
/Users/rohanvinaik/Projects/SquishOS/ops/agents/bin/owned-run --label local4b-postfix -- .venv/bin/python -B .detective/completion-drafts/postfix-followup/run_postfix.py --out .detective/fresh-campaign/local4b-postfix-01 --expected-head FULL_40_CHARACTER_COMMIT
```

The output directory must be new. `postfix.json` separates completed measurement from successful delivery and records the declared source change. One unreplicated run is a bounded diagnostic, not evidence of broad project competence or a general causal estimate. The parent owns execution and interpretation.
