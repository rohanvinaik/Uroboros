# Progressive class construction through stock build

This experiment tests whether Uroboros can turn a supplied Python class interface and worked histories into checked implementations as the requirements grow. The two specimens are Integer Container and In-Memory Database from CodeSignal_Practice. Each sitting starts with the replica's empty implementation, and each later level starts with the previous native build's selected Python. No other campaign supplies code.

Run both sittings with an installed Uroboros development environment, the local 4B service and a checkout of the practice replica with its own Python environment. Choose a new output directory. The driver owns temporary assessment workspaces inside it and leaves the user's practice workspace alone.

```sh
.venv/bin/python -B experiments/stateful-build-20261127/run.py \
  --practice /path/to/CodeSignal_Practice --out /path/to/fresh-run
```

Use `--task integer_container` or `--task in_memory_database` for a single fresh sitting. Add `--prepare` for a local check of the first unlocked brief and invocations without calling a model.

To continue a sitting that passed level three, [`continue_checkpoint.py`](continue_checkpoint.py) takes `--practice`, `--task`, `--out` and `--prior`, the original sitting directory in place. It rechecks the prior receipts and that level three's selected source is the native, locally selected candidate, regrades the same bytes through the ordinary unlocks, and then starts level four from them. With `--prepare` it stops before any build: it records `prepared` and level four's invocation under `--out` and runs no model. Receipts record absolute paths, so an extracted archive copy is refused. [Tests](test_continue_checkpoint.py) run against the original frozen Integer Container sitting and skip when it or the replica is absent.

## Evidence at each level

1. The driver saves the level's complete prose and supplied example tables. The interface is the original locked file. It takes the active method names from the published signatures in the unlocked requirements. It supplies the scored test files that the practice editor has already unlocked; each test file and the interface are checked byte-for-byte against their originals.
2. The installed `uroboros --model qwen3.5-4b build` receives the brief, locked interface, starter, active methods, unlocked tests, and the practice interpreter for those tests. The receipt records the exact command, hashes and checked-out implementation digest. The per-level writer attempt ceiling defaults to eight.
3. A checked native selection is copied unchanged to the isolated workspace. The replica grades it in a separate Python process. All current and earlier scored tests must pass within the task's time limit before the driver requests the next level. A refusal, time limit, or failed grade ends the sitting.
4. After the sitting, the driver replays the last fully passed source in a second fresh workspace without inference, rechecking each previously earned level. After a four-level delivery it also compares the same source against the reference on 64 unseen histories, 120 operations each. The reference and its results stay outside all writer calls.

Read `campaign.json` for both sittings, `<task>/result.json` for each progression, and `<task>/L<n>/build/build.json` for Uroboros's own decisions. The practice grades live in `<task>/L<n>/submission.json`. The independent histories and fresh unlock replay are summarized in `<task>/replay/receipt.json`. A four-level practice delivery requires 400/400; CodeSignal certified scores use a separate reporting system.

## Follow one repair through the archive

Each archived sitting has an `experience.json` beside its `live-evidence.tar.gz`. Open a task, level and attempt. `baseline` identifies the source the model was given. `request.feedback` points into the exact application-level message with character offsets and a digest. `method_definition_changes` compares the proposed methods to that baseline. Follow `measurement` to the observer's rows and `decision` to the line's disposition. `selected_after` identifies the source carried forward, even when the attempted edit was discarded. `successor_request` tells you what was actually sent next within the same build. A terminal attempt can have a measured outcome without another writer ever seeing it. [Frozen sitting index](results/frozen/experience.json) · [Indexer and format](experience.py)

Only comparisons with a shared measurement basis support conclusions about changed behavior. In the exploratory database run two comparisons listed 34 newly passing and 34 lost obligations apiece because the observer's test identities changed. The original decisions are preserved and the index marks those comparisons incomparable. A request can also carry a traceback or result without spelling out an obligation ID. Its full message is the evidence for what the writer received. Independent grades and held-out comparisons have their own receipts. The supplementary `raw-run-files.tar.gz` and its manifest retain the original briefs, console output and additional execution files. [Exploratory index](results/exploratory/experience.json) · [Expanded-policy index](results/expanded/experience.json) · [Frozen raw-file manifest](results/frozen/raw-run-files.json)

To regenerate the frozen index, run this from its sitting directory:

```sh
python3 ../../experience.py live-evidence.tar.gz --out experience.json
```

## What the local writer delivered

For the exact exchange behind a successful rollback and a source-policy refusal, read [Two level-four repair exchanges](EXPERIENCE.md). It follows the actual writer requests, both branches of the integer repair, and the later independent replay of the database proposal.

| Campaign | In-Memory Database | Integer Container |
|---|---|---|
| [Exploratory live sitting](results/exploratory/index.json), with the observer changing during development | Three levels, 300/400 | Three levels, 300/400 |
| [Frozen live sitting](results/frozen/index.json) | Three levels, 300/400 in 19m 37s. The source policy refused the final three proposals at level four. | Four levels, 400/400 in 14m 02s. The delivered class also matched the reference across 7,680 unseen operations. |
| [Expanded import policy, original replies replayed without inference](results/changed-policy-replay.json) | Four levels, 400/400. Stock build accepted the sixth level-four proposal. The selected class matched the reference across 7,680 unseen operations. | Outside this replay |
| [Expanded import policy, fresh live sitting](results/expanded/index.json) | Two levels, 200/400 in 7m 45s. Seven level-three proposals requested an import outside the policy. Level four stayed locked. | Four levels, 400/400 in 6m 25s. The delivered class matched the reference across 7,680 unseen operations. |
| [Named imports and equivalent annotations, fresh live sitting](results/typing/index.json) | Three levels, 300/400 in 20m 04s. At level four, five identical replies retained a candidate that counted records but never saved the snapshot. | Three levels, 300/400 in 12m 28s. At level four the retained candidate granted restored items their original lifetime, including time that had already elapsed. |
| [Scoped writer budget and narrowed repairs, fresh sitting 05](results/guided/index.json) | Three levels, 300/400. A single-method repair gained six obligations at level four. Two supplied tests still failed. | Two levels, 200/400. The writer revised a body at level three without resolving the remaining return-count and deletion failures. Level four stayed locked. |

Across the first four live sittings, the experience indexes cover 90 attempts in 31 builds. In the fourth sitting the database writer repaired its level-three implementation on the sixth attempt. At level four its selected baseline met 65 of 73 observations. After restore, two scans still returned an empty list. Integer Container met all three earlier levels but left four level-four tests and a worked history unresolved. Both tasks stopped at the eight-attempt limit. [Fourth sitting, exact writer exchanges and successors](results/typing/experience.json)

In a later answer-withheld replay, stock `build` received only the first five frozen Integer Container replies. It separated the fifth reply’s method changes, rejected deletion alone, and kept restore alone. That selection satisfied 73 of 73 observations and matched on 7,680 independently checked operations. All later replies were withheld. The sixth reply described below belongs to the original live sitting. [Checked transition replay](results/checked-transition-replay.json)

The frozen integer run gives one trace of a successful revision. At level four, the first two attempts fixed some observations while breaking previously passing ones. The line rolled them back. The third retained nine newly passing observations. The fifth fixed five restore observations while breaking two deletion tests, and the line rolled it back. The sixth delivered the class and passed all 40 practice tests. Its final source passed a fresh progressive grading run with the supplied interface and tests unchanged. [Integer receipt](results/frozen/integer_container/receipt.json) · [Selected source](results/frozen/integer_container/integer_container_impl.py.txt)

The frozen database writer's sixth level-four proposal imported `deepcopy` from Python's `copy` module. The import was unused. The old source policy refused this proposal and each of the two subsequent replies before grading any of them. In a separate diagnosis, the sixth reply with its Markdown fence removed passed the full fresh grader and all 7,680 held-out operations. With the expanded import policy, native replay selected the sixth reply and its emitted source passed the same independent checks. The original live sitting stopped with its level-three selection. [Original source-policy diagnosis](results/refused-import-diagnostic.json) · [Original level-four source](results/refused-database-L4-attempt06.py.txt) · [Native replay selection](results/changed-policy-database-L4.py.txt)

The inference-disabled replay of the frozen implementation reproduced all eight level outcomes and receiver contracts, seven submitted grades and all selected file hashes. The 21 writer requests matched after relocating the absolute output-directory path. The replay consumed every recorded reply and requested no additional ones. [Frozen replay](results/frozen/replay.json)

In the fresh sitting, the database writer exhausted its output budget at level three before producing any source. Its next seven proposals requested `from typing import Optional`. Six were byte-identical. Stock build refused each at source validation and submitted the level-two file as its last delivery. The integer writer's fourth level-four attempt resolved the final six obligations without losing any previously passing ones. Its final class passed all 40 practice tests again in a fresh workspace. [Database receipt](results/expanded/in_memory_database/receipt.json) · [Integer receipt](results/expanded/integer_container/receipt.json) · [Selected integer class](results/expanded/integer_container/integer_container_impl.py.txt)

Inference-disabled replay reproduced all seven level outcomes, six submitted grades and 17 requests from that fresh sitting after relocating the output path. Across the three live campaigns, the 23 recorded build inputs matched the reconstructed public requirements and worked examples, original interface, unlocked tests and permissible starter in full. The compressed campaigns contain the writer exchanges and grade receipts. All three archives were checked against the hashes of both practice reference implementations. The reference runner was used after submission for independent comparisons. [Fresh replay](results/expanded/replay.json) · [Archived input provenance](results/input-provenance.json)

[`repair_focus.py`](repair_focus.py) and its [tests](test_repair_focus.py) are an offline comparison of passing and failing call histories. In the first four sittings its computed list stayed offline. Their live feedback came from the stock builder's observations of the candidate, including the sequence of calls leading up to a failed expectation.

To reproduce a verifier comparison without Ollama, extract the campaign's recorded inputs, replies and build receipts from its evidence bundle, then point the replay driver at that directory. Use a fresh destination for each run. Add `--changed-policy` to record how a later verifier treats the archived replies, including a fresh reference comparison when it completes level four.

```sh
mkdir -p /tmp/uroboros-frozen-evidence
tar -xzf experiments/stateful-build-20261127/results/frozen/live-evidence.tar.gz \
  -C /tmp/uroboros-frozen-evidence
.venv/bin/python -B experiments/stateful-build-20261127/replay_build.py \
  --practice /path/to/CodeSignal_Practice --campaign /tmp/uroboros-frozen-evidence \
  --out /path/to/fresh-replay
```

## What the residual changed on the wire in sitting 05

At database level four the pre-code teaching-set size was four on the declared worked-history basis. The first edit resolved eight observations. The remaining two worked contradictions were covered by one history. A length-truncated reply supplied no edit. The next full-class reply repeated the selected source. Attempt four received a schema for the body of `backup`, a method-scoped residual of one and a 2,048-token reservation. Its new body produced the expected results at both downstream scans and passed four additional supplied tests. The observer recorded six gains and zero losses. Its next whole-class request recorded a worked-history residual of zero. The independent public suite still distinguished this candidate on repeated restore and a later expiration boundary. Both remained open at the ceiling. The attempt demonstrates exposure, a changed implementation and measured progress. A causal benefit attributable to σ alone would require a comparison holding the rendering and reply form fixed.

At integer level three, a first edit gained eleven observations. One worked contradiction and five test failures remained. Single-method requests targeted four methods and ultimately revisited one. None resolved an additional observation. An edit to deletion changed source while preserving the observed pass set. The unresolved history counted an expired element, returning four where three were required. The held-out level-four histories were never run on either sitting. Replay reproduced all seven level outcomes and all five external grades with the 21 recorded writer requests, including both stopped builds. [Complete attempt chains](results/guided/experience.json) · [Inference-disabled replay](results/guided/replay.json)
