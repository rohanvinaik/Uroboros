# Everyday Python workflow checks on 7562f33

The prospective user supplies the problem in ordinary language. The operator supplies
filenames and contracts for routes that require them. Each case records which support
it received. Local inference used Qwen3.5 4B. The independent grader stayed outside
every writer input tree.

| Job | Conditions | Result |
|---|---|---|
| Rehearsal-studio booking charge | Plain prose | Independent framing review abstained. The proposal added an extra parameter. |
| Count unique sign-ups from CSV | Plain prose | Independent framing review dissented. The quoted-CSV parser was disconnected from the count. |
| Both single-function tasks | Operator supplied the callable and parameter type, preserving the original prose. | GSE declined the prose at draft with named `no_outcome` and `modal` spans. |
| Implement an equipment-loan shelf | Operator supplied declarations, a worked history and the authored ownership frame. | The 4B reached five passing obligations. Three later candidates fixed returns for known borrowed kits but also admitted unknown returns. The controller retained the original passes and exhausted its four-attempt allowance. |
| Repair the equipment-loan shelf | Same authored contract and a supplied, deliberately faulty shared-list incumbent. | Stock inquiry constructed a separating experiment and found a contradiction. The 4B repaired it in one scoped reply. Independent acceptance passed 610 of 610. |
| Repair the same incumbent with a controlled reply | Same as maintenance with a scripted response supplied only once the scope was chosen. | All seven prior obligations were preserved and the newly contradicted one was resolved. The independent checker measured 268 of 610 on the shared-list incumbent and 610 of 610 on the output. |

## Decision trace

The available shelf reads the same whether the returned list is shared or independent.
The user's ordinary-language requirement licenses editing the handed-out list without
changing availability. The authored frame names both alternatives. The planner
grounds a history that captures the list, replaces its first item with `phantom` and
calls `is_available("camera")`. It predicts `True` under the confirmed ownership
requirement and `False` under the shared-storage alternative. The sandbox returns
`False` on the supplied implementation. The controller keeps the checked prior
history and opens the methods `available` and `is_available`.

The live writer returned `sorted(self._available)` in `available`. The repeated
experiment observes the camera still available. All prior obligations pass and the
holdout checker independently exercises borrowing, returning, unknown kits and edits
to snapshots on new histories. Its receipt is bound to the selected source digest.

The from-scratch case supplies a separate feedback trace. A rewrite added two passes
for returning a borrowed kit and restoring its availability and lost one for refusing
an unknown kit. The rejected source repeated. The verified run shows the next actual
request scoped to the retained source. Its reply still used absence from the available
list as permission to return an arbitrary kit. The two subset observations from that
reply failed to establish a safe selection.

## Use the records

The [archive](verified-runs.tar.gz) contains the eight verified v3 bundles, one directory
per case. The [manifest](manifest.json) binds the archive and each bundle index.
Extract it into a fresh working directory. Read the two sides of the live maintenance
question separately.

```sh
uv run --no-sync python scripts/record_run.py question \
  DIRECTORY/shelf-existing-live-graded --event run:semantic_question:1
uv run --no-sync python scripts/record_run.py outcome \
  DIRECTORY/shelf-existing-live-graded --event run:semantic_question:1
```

Use the event `run:receiver_attempt:1` to review the scoped writer request, the live
reply, its remeasurement and selection. The grader source and result are in the
graded bundle under `raw/evaluation/`. The result concerns one fresh maintenance
case and the declared alternative family. Learning reusable repair strategies across
separate problem families requires fresh destination checks and a matched comparison.

## Follow-up during development

The [follow-up archive](follow-up-runs.tar.gz) preserves five additional bundles
from development trees. Keep their provenance with their outcomes.

- Two initial framing trials ended in abstention even though their review reasons
  described alignment. The returned decision and the prose reason remain visible.
- A subsequent studio run confirmed its structural proposal. When the deterministic
  reader declined the wording, the next call attempted a source-linked restatement.
  It abstained, citing the reader's own limitations as though they were ambiguity
  in the person's request. This identifies a communication defect in the handoff.
- Both shelf continuations reused three archived 4B replies and then called the
  live writer. The first opened the initializer and three linked methods. The
  writer put a whole class in a method cell, and the decoder refused it.
- The second displayed the retained and rejected measurements separately, with
  the calls ordered by history. The reply compiled and added
  one measured pass. It did so by inverting the availability query while still
  refusing a valid return. The known-versus-unknown state distinction stayed
  unresolved. A higher pass count here does not establish a solved representation.

## Replay an evidence-driven decision

The [return relation](shelf-repair.semantic.json) binds the permission to return a
kit to its prior loan state. It also states what should be possible after a return.
The replay uses the first archived reply and withholds all later replies and the
independent grade. The original frame and a control with a different exact prefix
both go straight from the same checked reply to ordinary repair. The return frame
binds the checked `False` to the borrowed kit's return. That eliminates the
alternatives that accept any absent kit or any registered kit as explanations of
this source. A separate unknown-kit probe can no longer distinguish the first
alternative on this source.

The controller checks whether the microphone can be borrowed again after a return
and whether an unborrowed camera can be returned. Python reports `False` on the
first and `True` on the second. The confirmed requirements expect the opposite.
The next writer request scopes the repair to the `put_back` body. The replay
checks that request and its evidence with the reply withheld. A second acceptance
case uses an inner rollback to distinguish the committed, outer and inner values.
It retains the earlier outer rollback check. These replays establish controller
behavior with archived or supplied source, with no local inference.

```sh
uv run --no-sync pytest -q tests/test_semantic_repair_replay.py
```
