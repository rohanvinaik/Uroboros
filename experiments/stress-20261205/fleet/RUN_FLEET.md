# RUN_FLEET.md: the corpus as a fleet job

You are the runner. Follow this literally and do not improvise. It replaces RUN.md's sections 1 to 3 and 5 (how a run is started and
collected); everything else in `RUN.md` stands unchanged: the command and its `--from` rule (section 2), how a letter is chosen
(section 4), the rules (section 6) and the final report (section 7). Read `RUN.md` first.

All commands are run from `/Users/rohanvinaik/tools/Uroboros`. The fleet command is `/Users/rohanvinaik/Projects/SquishOS/.venv/bin/squishos-fleet`. The nodes are `squishhub`, `homebridge`, `sanjays-macbook-air`, `sanjays-imac`; the first is the pilot.

## What runs where

- One job item is one task (22: the 24 tasks less the two marked L8). Its levels run in order inside the item on one node, each level
  `--from` the previous one, by RUN.md's rule. `experiments/stress-20261205/fleet/run_task.py` is the worker; it runs exactly RUN.md's command.
- The model is one `qwen3.5:4b`, served from the laptop on its tailnet address, port 11435, to every node (`experiments/stress-20261205/fleet/serve_model.sh`).
- A node's outputs are in its checkout, `~/tools/Uroboros/experiments/stress-20261205/runs/` (ignored by git), and its logs and
  questions in `~/uroboros-corpus-20261205/io/` and `.../questions/`. `experiments/stress-20261205/fleet/collect.py` brings them to the laptop's `runs/`.
- The questions of the builds are answered from the laptop with `experiments/stress-20261205/fleet/answers.py`.

## 0. Before anything

1. `ollama list` shows `qwen3.5:4b`. If not, stop and report.
2. `git status --short` and `git rev-parse HEAD`. Write both at the top of your report. Do not change anything it lists.
3. `experiments/stress-20261205/fleet/job.json` is a template: its model address is a placeholder, so the address is kept out of git. Run `python3 experiments/stress-20261205/fleet/make_job.py` once (and `--pilot` in section 3) to write the ignored `job.local.json`, which every command below uses. The job pins Uroboros, Detective and Wesker at the commits in `staging.repos` of the job file. If Uroboros's HEAD has moved since and
   the lead wants the new one, stop and ask; do not re-pin yourself. `experiments/stress-20261205/fleet/run_task.py` is pinned by its sha256 (`staging.files`); if the
   file has changed, stop and ask.
4. `/Users/rohanvinaik/Projects/SquishOS/.venv/bin/squishos-fleet schedule nodes --nodes squishhub,homebridge,sanjays-macbook-air,sanjays-imac` shows all four reachable. A node that is not
   is left out and reported.

## 1. The model server

Start it with the shell tool's own background mechanism (never `nohup`, `disown` or a second shell):

```
experiments/stress-20261205/fleet/serve_model.sh
```

It runs `ollama serve` through `owned-run --label uroboros-corpus-model`, on the laptop's tailnet IPv4, port 11435 only, with
`OLLAMA_NUM_PARALLEL=4`. Then, from a node:

```
experiments/stress-20261205/fleet/serve_model.sh check
```

It must print `ok: squishhub sees qwen3.5:4b ...`. If it does not, stop and report its output. Nothing is dispatched before it prints `ok`.
This server is never stopped by a pattern; it closes with its owner (or stop that one background task by its own handle).

## 2. Stage

```
/Users/rohanvinaik/Projects/SquishOS/.venv/bin/squishos-fleet stage experiments/stress-20261205/fleet/job.local.json --nodes squishhub,homebridge,sanjays-macbook-air,sanjays-imac
```

Each node ends `staged` or `already_current`. A node that ends `dirty` or `failed` is reported with its reason and left out of `--nodes`
below. Never pass `--no-gate`. Afterwards `--check` on the same line must report every node `already_current`.

## 3. The pilot (one task, one node)

```
python3 experiments/stress-20261205/fleet/make_job.py --pilot
/Users/rohanvinaik/Projects/SquishOS/.venv/bin/squishos-fleet schedule run experiments/stress-20261205/fleet/job.pilot.json --out experiments/stress-20261205/runs/_schedule --nodes squishhub --slots squishhub=1
```

The item is `discount_price`. Run this in the background and answer its questions (section 5) while it runs. When it ends:

- RUN.md section 8 check: `ls experiments/stress-20261205/runs/discount_price` is on the node, so look there:
  `/Users/rohanvinaik/Projects/SquishOS/.venv/bin/squishos-fleet run squishhub -- 'ls ~/tools/Uroboros/experiments/stress-20261205/runs/discount_price ~/tools/Uroboros/experiments/stress-20261205/runs/discount_price/episode'`.
  If there is no non-empty `episode`, stop everything and report exactly that.
- Read the pilot's cost: `experiments/stress-20261205/runs/_schedule/records/discount_price.json` (`wall_s`, `peak_rss_mb`, the entry's exit
  and last line) and the number of questions. Report these to the lead and **stop**. The lead sets the slot counts and the memory model
  from them. Do not start section 4 until the lead says so.

## 4. The rest

With the lead's slot numbers (`--slots node=N`, repeated), on the same `--out`, so the finished pilot is kept and only the other items run:

```
/Users/rohanvinaik/Projects/SquishOS/.venv/bin/squishos-fleet schedule run experiments/stress-20261205/fleet/job.local.json --out experiments/stress-20261205/runs/_schedule --nodes squishhub,homebridge,sanjays-imac --slots squishhub=N --slots homebridge=N --slots sanjays-imac=N
```

**`sanjays-macbook-air` is staged (section 2) but is not in this `--nodes`.** SquishOS's `docs/spine/07-distributed-compute.md` says of it: the Air "SLEEPS with its lid closed ... So only sharded, resumable work that can continue elsewhere; nothing depends on it". A corpus item is not resumable (`max_attempts` is 1, and an entry whose `--out` directory exists cannot be run again), so no item is given to the Air. Do not add it.

Run it in the background, as one helper, and leave it running: **the scheduler's process must stay alive.** If it stops, each node's
watchdog kills that run's builds within three minutes. Running the same line again continues, but an entry whose `--out` directory
already exists on its node is not run into and not deleted (RUN.md section 6): that task stops there and reports `not run`. Report
every such task to the lead.

## 5. The questions

A build waits for its letter. Every few minutes:

```
python3 experiments/stress-20261205/fleet/answers.py list
```

It prints each pending question with its node, entry, task, level and the path of that task's `intent.md`. For each, choose the letter
by RUN.md section 4 (rules 1 to 4, unchanged: only `intent.md`; where it does not settle the question, `A`), then:

```
python3 experiments/stress-20261205/fleet/answers.py answer <node> <entry> <letter>
python3 experiments/stress-20261205/fleet/answers.py answer <node> <entry> A --guessed --note "<which part of rule 4 applied>"     # a rule 4 answer
```

`--guessed` is what counts toward `guessed:` in SUMMARY.md, and its note goes to the line's note. Answer each question once; if the
build prints that a letter `is not one of ...`, answer again with a valid one (it is asked again). Never ask the lead for help in the
middle of a run: note it and answer `A`.

## 6. Collect and report

When `schedule run` has ended (every item has a record, or it names what is pending):

```
python3 experiments/stress-20261205/fleet/collect.py
```

It brings every node's outputs into `experiments/stress-20261205/runs/` and appends the SUMMARY.md lines (RUN.md section 5 item 5, and
`<task> | - | not run | needs L8 | |` once per L8 task). Then report as RUN.md section 7 says, from `SUMMARY.md`, and add: which node
ran which task, each node's `s_per_item` (`/Users/rohanvinaik/Projects/SquishOS/.venv/bin/squishos-fleet schedule status experiments/stress-20261205/runs/_schedule experiments/stress-20261205/fleet/job.local.json`), and every
task that stopped or was killed.

A repeat of a run (RUN.md section 6: exit 2 or 3 whose message names Ollama, a connection or a model-service timeout) is not automatic
here: report the entry, the node and the message to the lead.

## What never to touch

- Rohan's Ollama service on `127.0.0.1:11434`: do not stop, restart, reconfigure or send it anything. Only the second server of section 1.
- No `pkill`, `killall` or any pattern kill. Stop a process only by its own handle.
- `tasks/`, `MANIFEST.json`, `RUN.md`, `intent.md`, `experiments/stress-20261205/fleet/job.json`, and any file of the repository except `SUMMARY.md` (by `collect.py`) and
  `runs/`.
- An existing `--out` directory, on a node or here: never run into it, never delete it.
- The nodes outside `~/tools/{Uroboros,Detective,Wesker}` and `~/uroboros-corpus-20261205/`. No raw `ssh`, `scp` or `rsync`: only the
  fleet's `run`, `get`, `put`, `stage`, `schedule`.
- `--no-gate`, and any job but this one on these nodes while it runs.
- The delivered code: do not read it, run it or judge it (RUN.md).
