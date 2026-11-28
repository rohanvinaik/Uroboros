# Stress campaign: a fresh project and two progressive sittings

One operator command runs three local-model tasks in series and grades them outside generation:

| Task | Entry point | Family and split | Why that split |
|---|---|---|---|
| Convoy toll: a fresh two-module command with an authored organization and a placement target | `uroboros project --from-brief` | `convoy-toll-records`, **evaluation** | No earlier mechanism was built against this family. |
| Integer Container, four levels | `uroboros build` per level, driven by [`run.py`](../stateful-build-20261127/run.py) | `integer_container`, **development** | Earlier sittings of this task shaped the writer and observer, so it cannot be held out. |
| In-Memory Database, four levels | same | `in_memory_database`, **development** | Same reason. |

The frozen assignment is [`assignment.json`](assignment.json). It binds the brief, organization, grader, reference and operator-code digests, the named outcomes and the falsifiers, and `campaign.py launch` refuses to start if any of them changed.

## The fresh project

[`convoy_toll.txt`](convoy_toll.txt) asks for `toll(text: str) -> int` in `convoy_toll`, owned with the command, and a reusable `toll_record` module that it must import. The input is `route,vehicles`: the route is any non-empty run of characters before a single comma, `vehicles` is one to three ASCII decimal digits, and the toll is their product. Everything else is `ValueError`, and the command exits 2 with `invalid convoy`. An argument may begin with a hyphen. [`convoy_toll.organization.json`](convoy_toll.organization.json) requires two modules, `toll` in `convoy_toll`, the import edge `convoy_toll → toll_record`, and forbids the reverse.

Fresh was checked, not assumed. An earlier draft (`board_shop`, a `str.split()` word count with a decimal-string result) was **not used**. Observed: the semantic reader, given three wordings of its word-count rule, refuses "the number of words" as `reference_unresolved` (and the other two wordings as `no_outcome` and `typed_syntax`), and the typed register used for the convoy brief has `size`, `integer`, `ascii_decimal`, `split_count`, `component` with `*` and `-`. Not observed: a build of the full `board_shop` brief was never run, so what it would end in is unknown. Inferred, and only as the reason for the choice: a refused central sentence would probably have left that run measuring the reader's register rather than the writer, so the draft was set aside for this evaluation, not ruled out as a build. The convoy brief's behaviour was confirmed to read in the typed register (`Refuse with ValueError when: split_count(text, ',', 2) != 2 or size(component(text, ',', 0)) < 1 or not ascii_decimal(component(text, ',', 1), 3)` and `Return typed result: size(component(text, ',', 0)) * integer(component(text, ',', 1))` produce two premises and no refusal). That shows the behaviour is *expressible*. It does not show the 4B can find it.

## Independent grading, held out

[`accept_convoy_toll.py`](accept_convoy_toll.py) runs only after generation. It parses the delivered files with `ast` for module ownership and import edges, then runs 55 API calls, 55 commands and 4 wrong-arity commands, each in a fresh sandboxed child. Expected values are constructed in that file from the brief. It checks Unicode characters (combining marks, a ZWJ sequence), non-ASCII digits, `+`, `-`, `_`, whitespace, a trailing newline, four digits, a hyphen-leading argument, silence on import and call, that a returned toll came through the helper, and that the returned type is exactly `int`.

[`heldout/reference/`](heldout/README.md) is the author's correct answer. It exists only so the grader can be shown to accept a correct delivery and reject faults. `test_accept_convoy_toll.py` runs the grader on the reference (and on a resume), then on 13 single-fault mutants and 6 structural faults, and each must fail on its own observation. A mutant that merely fails unpacking is equivalent in this reference (still `ValueError`) and is deliberately absent. The launcher builds a public input directory holding `brief.txt` and `organization.json` only and refuses names such as `accept_` or `heldout`.

The practice sittings are graded by the practice replica's own grader (`app.runner.submit`, run in the sandbox by `run.py`), then replayed in a fresh workspace and, after four levels, compared with the practice reference on 64 unseen histories of 120 operations by [`holdout.py`](../stateful-build-20261127/holdout.py). The reference stays in the practice checkout; only its digest is recorded.

## The out-of-register case

The first draft brief is kept, not discarded. [`out_of_register/board_shop.txt`](out_of_register/board_shop.txt) is that exact brief, and [`out_of_register/reader_preflight.json`](out_of_register/reader_preflight.json) is the reader's actual answer to three wordings of its word-count rule over the frame of its public function: `reference_unresolved`, `no_outcome` and `typed_syntax`, with no premises and no model call. [`preflight.py`](out_of_register/preflight.py) reproduces the receipt and `test_out_of_register.py` fails when the reader's answer or the brief changes. This is an observed boundary for those wordings. It does not say what a full run, or any paraphrase, would do, and the convoy project's outcome cannot erase it. The convoy brief is the fresh in-register workload; if its design is revised during the run, the project checkpoint records the revision, and a first-pass delivery, a stop and a witnessed revision stay three different outcomes. Report the board_shop boundary next to whatever the convoy run returns.

## Running it

From a clean export of the tested tree (or the checkout when it is clean), in that tree's environment:

```sh
.venv/bin/python experiments/stress-20261127/campaign.py prepare --out /abs/fresh/prepare      # no model; ~5 s
.venv/bin/python experiments/stress-20261127/campaign.py launch  --out /abs/fresh/run          # needs acceptance-go.json
.venv/bin/python experiments/stress-20261127/campaign.py publish --out /abs/fresh/run \
    --dest experiments/stress-20261127/results/<label>
```

`launch` reads `acceptance-go.json` (default: the campaign folder of the main checkout; `--go` overrides). It must be a JSON object. If it names `head` (a prefix is enough) it must equal this tree's HEAD, and if it names `export` that must be this tree. A dirty tree is refused unless `--allow-dirty`, which records the porcelain list. `watch --out DIR` polls for the signal and then launches, re-executing from the named export when needed. A second `launch` into an existing folder is refused (`launch.lock`). The project runs under `scripts/capture_run.py`, so a refusal or an interrupted run still earns a verified bundle. Restoration is the paired capture (`--resume-from`, `--resume-at`) under the sandbox with the network denied, and its bundle is verified. Every process runs under `owned-run`.

`prepare` also replays the archived frozen Integer Container sitting on the tree being released, with recorded replies only and no model reachable (`replay_build.py --changed-policy`, about 4 seconds). On the working tree at 19:28 it reproduced external scores 100, 200, 300 and 400, requested no additional reply, and matched the practice reference on 7,680 unseen operations with no mismatch. At level four it selected a different source from the original live sitting (`same_selection` false, one recorded reply unused). The decision chains agree through attempt 5 (gained 5, lost 2); the current tree then runs the transition experiment and selects the restore-only probe, where the live sitting wrote a sixth reply. That is the documented later mechanism, not drift. A replay that requests an unrecorded reply, reports implementation drift or fails the holdout makes `prepare` report `ready: false`.

Outputs in `--out`: `campaign.json` (every stage, process receipts, basis before and after), `preflight.json` when prepared, `project-bundle/` (as captured), `project-bundle-restored/`, `project-bundle-graded/` (the captured before-state plus the independent grade, bound to the delivered bytes), `evaluation/*.acceptance.json`, `practice/` (the `run.py` output), `practice-bundles/<task>/`, and `basis-before.json` / `basis-after.json` (model digest, source digest over Uroboros, Detective and Wesker, runtime). `publish` verifies each bundle again and writes tarballs with a hash manifest.

## Named outcomes

Project: `delivered_restored_accepted`, `delivered_acceptance_failed`, `restore_mismatch`, `restored_acceptance_failed`, `unresolved:<code>`, `refused:<code>`, `instrument_error`, `basis_changed`. A checked assembly survives a refused placement, so delivery decides the project outcome and placement is recorded on its own (`project:admitted`, a refusal code, or `not_reached`). Sitting: `delivered_all_levels`, `holdout_mismatch`, `stopped_at_L<n>:<outcome>`, `no_level_started`. An `unresolved` or `stopped` result is a documented boundary with its bundle, not a failed run and not a delivery.

## Falsifiers

The campaign's claims are void if the grader passes a named mutant or fails the reference; if a public input contains a held-out name; if the restored checkpoint bytes or historical result differ (`restore_mismatch`); if a bundle fails `record_run.py verify` or a grade is attached to bytes it did not grade (`handoff_sittings.attribute` withholds it and says why); or if the model, source or runtime digest changes between the first and last observation (`basis_changed`).

## Reading the sitting bundles

[`handoff_sittings.py`](handoff_sittings.py) converts a `run.py` output into one verified bundle per task using the installed collector. It stages each level's brief, input record, starter, log and whole native `build/` tree. That tree contains `brief.json` with the interface, unlocked tests and starter exactly as the writer received them. The grading and replay files stay outside the public side. The attributed `evaluation` lists graded subjects whose selected bytes match the grade and lie inside that level's build. A stopped level keeps its build tree and has no grade. Run it on the archived frozen sittings to see both shapes. For new semantic-operator stress runs, use the [current collection protocol](../../docs/LEARNING_LAYER.md#collect-the-sicp-centered-corpus).

```sh
mkdir -p /tmp/frozen && for a in live-evidence raw-run-files; do tar -xzf experiments/stateful-build-20261127/results/frozen/$a.tar.gz -C /tmp/frozen; done
.venv/bin/python experiments/stress-20261127/handoff_sittings.py /tmp/frozen /tmp/frozen-bundles --label frozen-replay --split development
.venv/bin/python scripts/record_run.py verify /tmp/frozen-bundles/integer_container
```

The Integer Container bundle binds four graded sources and the 7,680-operation comparison to the delivered digest. The In-Memory Database bundle binds three graded sources and keeps the refused level four as a result with no grade.

## Tests

```sh
.venv/bin/pytest -q experiments/stress-20261127 -p no:cacheprovider
```

43 tests, about 2 minutes 20 seconds on a loaded machine: `test_accept_convoy_toll.py` (20, ~90 s, sandbox required), `test_handoff_sittings.py` (8, includes the real frozen archives), `test_campaign.py` (15, including a real inference-disabled replay of the frozen sitting). `test_campaign.py` replaces only the model transport: a scripted writer lays down the capture and resume file shapes, and the real packer, grader, restore comparison and publisher run on them. Its sittings test substitutes the archived frozen sittings (real, relocated model output) for the practice driver and checks the named outcomes `delivered_all_levels` and `stopped_at_L4:build_stopped` against them. Scripted-project outcomes are not model results. The same launcher code was also run with the model endpoint pointed at a closed port, which gives the real `unresolved:project:proposal_unavailable` bundle, a network-denied paired restore and verified bundles, with zero inference.

## Limits

One run per task is a single observation: no spread, no timing advantage, no transfer claim. The practice sittings measure progressive construction on development families. The convoy project measures one fresh family on one model. Taste is off, and placement uses a disposable repository on `main`; neither is a measure of design preference. Live results, once they exist, are recorded in `results/` and the architecture record, separately from these replays.
