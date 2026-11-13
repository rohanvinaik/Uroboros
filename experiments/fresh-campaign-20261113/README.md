# Frozen three-task local-4B pilot

This package preserves the pilot's inputs and instrument. The completed pilot is recorded in RESULTS.md and receipts/campaign.original.json; those results are separate from the frozen instrument. Accumulating raw wire traces remain at the recorded local paths. The broader campaign is a separate experiment. The authoritative execution configuration is `receipts/plan.original.json`; `PLAN.md` retains the narrative preparation protocol.

## What is exact

`run_campaign.py`, the six original/framed brief files, three authored forms, and four independent acceptance files are byte-identical copies. Their hashes match the original input manifest and execution plan. The forms retain the original recorded author and proposed premises; a replay obtains fresh actual local-model confirmation rather than copying a previous confirmation.

`receipts/inputs.original.json`, `receipts/plan.original.json`, and `receipts/model.original.json` are exact immutable receipts from the original run. They intentionally retain its absolute paths, runtime/package versions, source/engine hashes, model digest and profile. Those paths are provenance; the launcher never treats them as current replay inputs. Original source identity is the content fingerprint in the plan, not a guessed commit.

`manifest.json` lists every packaged file with its SHA-256 and role. `inputs.relative.json` changes only the original manifest's file-path values to paths relative to this package. All input content hashes and all non-path fields remain unchanged. Acceptance scripts and their expectations remain separate from the model inputs.

## Replay without rewriting the frozen runner

Install this directory at `experiments/fresh-campaign-20261113/` inside an existing Uroboros checkout. Keep the repository's declared `.venv` and installed `uroboros` entry point. The runner also requires its sibling Detective and Wesker checkouts, the owned-run launcher, a usable OS sandbox, and the locally served Ollama `qwen3.5:4b` profile. This package supplies no model weights or environment installer. Compare the new plan/model/source receipts with the originals before making a comparability claim.

The separate `replay.py` launcher verifies packaged bytes before importing the unchanged runner. It rebinds only repository, interpreter, installed entry point, owned-run and worker-entry paths. It resolves the relative input manifest into a fresh workspace. The frozen runner's logic, prompt construction, four conditions, repair-render factor, budgets, model profile and held-out cases are unchanged. Both launcher and frozen-runner hashes enter the new source fingerprint. Child workers receive the same explicit path bindings.

Set machine-specific locations, then verify the package and prepare a local plan. These two actions do not call a model or run Detective:

```sh
project_root=/path/to/Uroboros
owned_run=/path/to/SquishOS/ops/agents/bin/owned-run
"$owned_run" --label pilot-package-verify -- "$project_root/.venv/bin/python" -B "$project_root/experiments/fresh-campaign-20261113/replay.py" verify
"$owned_run" --label pilot-replay-plan -- "$project_root/.venv/bin/python" -B "$project_root/experiments/fresh-campaign-20261113/replay.py" plan --repository "$project_root" --owned-run "$owned_run" --workspace "$project_root/.detective/pilot-replay-plan-01"
```

The next command **does call the local model and executes the campaign**. Use a new workspace, and keep other local-model calls and heavy gates serialized with it:

```sh
"$owned_run" --label pilot-replay -- "$project_root/.venv/bin/python" -B "$project_root/experiments/fresh-campaign-20261113/replay.py" run --repository "$project_root" --owned-run "$owned_run" --workspace "$project_root/.detective/pilot-replay-01"
```

Each workspace records `replay-basis.json` and `inputs.resolved.json`; a run then records its own `run/plan.json`, model receipt, wire captures and campaign results. Changed paths and launcher hashes mean this is a new labeled execution basis, never a byte-identical continuation of the original run. Runtime or model differences remain visible in its receipts. Temperature zero and one run per condition do not guarantee absolute determinism or establish a reliability estimate.

The controlled coding arm is eligible only after a clean semantic-reader refusal. Confirmation dissent or abstention stops a task. The seed comes only from actual baseline replies and mechanically retained distinctions. Empty seeds remain `not_exposed`. Independent acceptance runs only after a run; it never supplies repair evidence. Keep the original receipts unchanged when adding any later final report.
