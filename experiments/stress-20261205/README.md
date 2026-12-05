# stress-20261205

A fresh stress-test corpus for Uroboros, with the protocol another agent follows to run it.

In Rohan's words (2026-12-05): "The whole pOINT of the stress test corpus was to test the Uroboros system in a variety of generic, wide-ranging coding tasks, with CodeSignals "industry coding assessment" serving as a sort of working standard approach to demonstrate coding problem-solving behavior, and learn/record the solving process to then use to train the learning network later. The "corpus" isn't something that means anything, it's just my attempt to collect a bunch of problem types and problem-solving types to really test out the system and its edge case behavior." And: "re-do the stress test corpus to run cleanly and unambiguously correctly by another agent".

The tasks were written blind: no task was run through Uroboros or any model before it was written down.

- `tasks/`: one directory per task. Each run unit has a `brief.txt` and a `decl.py`; each task has an `intent.md` that says what the author meant.
- `MANIFEST.json`: every run unit, in run order.
- `RUN.md`: the protocol for the agent that runs them.
- `SUMMARY.md`: one line per run, appended by the runner.
- `runs/`: the output of each run. The episode records under `runs/*/episode/` are the product. The run's own log is `runs/*/record/run.jsonl`.

The delivered code is not graded. The corpus exists to record the solving process.
