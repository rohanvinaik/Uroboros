# Fixed-contract follow-up instrument

`PLAN.md` and `run_followup.py` are byte-exact copies of the reviewed four-run instrument. They preserve its original ignored pilot paths. The two confirmed contract pairs, original confirmation receipts, and historical model metadata are packaged under `inputs/`. These are existing artifacts, not new confirmation judgments or current model measurements.

Use `replay.py`, rather than editing the frozen runner, to execute from the packaged files. The adapter verifies every package hash and the parent instrument/acceptance dependencies. It validates each confirmation receipt's `contract` field against its recorded original absolute path. It then validates and loads the byte-identical file at its packaged location. The receipt itself is never modified or presented as a confirmation of a newly authored contract. Current `contract_verdict`, premise `state`, and matching independent confirmer identity checks remain required before generation.

The adapter rebinds only the repository/package/pilot locations, the fixed-input path comparison, and additional source fingerprint entries for the adapter/package. It does not change the four runs, model profile selection, request content, budgets, fresh memory, candidate selection, admission, or held-out acceptance. It uses the original parent campaign's wire observer and sandboxed acceptance driver. Held-out data is still never a model or learning input.

After installing this directory at `experiments/fresh-campaign-20261113/followup/`, verify its bytes without product imports, model calls, or engine runs:

```
.venv/bin/python -B experiments/fresh-campaign-20261113/followup/replay.py verify
```

For a new run, use a new ignored workspace under `.detective/` and the repository interpreter:

```
/Users/rohanvinaik/Projects/SquishOS/ops/agents/bin/owned-run --label followup-replay -- .venv/bin/python -B experiments/fresh-campaign-20261113/followup/replay.py run --workspace .detective/followup-replay-01
```

`replay-basis.json` explicitly records the original and current paths, frozen hashes, adapter hash, and new execution basis. Execution artifacts go under `run/`; current source/runtime/model/server/environment values are measured by the frozen runner before generation. The historical model receipt remains historical. This launcher cannot run from a proposal directory and refuses an existing workspace.

`manifest.json` lists every file except itself, avoiding a self-referential hash. Its `tasks` mapping distinguishes original paths from packaged paths; its `parent_dependencies` pins the unchanged original runner, replay launcher, and three acceptance files used here. The parent package manifest must also include this directory after integration. That is receipt maintenance, not a change to the original pilot inputs or instrument.

Closed follow-up and retained-run evidence is bundled under `evidence/`; the package `INDEX.md` locates each archive and its unchanged original receipts. Historical instruments and verification/seed provenance are under `archival/`. These additions do not rewrite the frozen replay instrument or present a later run as the same execution basis. Finite held-out checks retain their original scope.
