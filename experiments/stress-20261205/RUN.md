# RUN.md: the protocol for running the corpus

You are the runner. Follow this literally. Do not improvise. You need no knowledge of this project beyond this file and the files it names.

All paths below are relative to the repository root, `/Users/rohanvinaik/tools/Uroboros`. Every command is run from there. The paths in `MANIFEST.json` are already relative to that root: paste them as they are.

## What you do, in one paragraph

For each entry of `MANIFEST.json` whose `needs` is `null`, in the order listed, run one build with the command below, answer any question it asks on the terminal using that task's `intent.md`, and append one line to `SUMMARY.md`. You never edit, grade or judge the delivered code. The product is the record each run writes under its `--out` directory.

## 1. Environment check (once, before the first run)

1. Ollama is running and has the model: `ollama list` shows `qwen3.5:4b`. If it does not, stop and report that.
2. `cd /Users/rohanvinaik/tools/Uroboros && uv run uroboros build --help` prints a usage text that includes `--authority`. If it does not, stop and report that.
3. `experiments/stress-20261205/runs/` exists (create it with `mkdir -p`), and so does `experiments/stress-20261205/runs/_io/`.
4. Run `git status --short` and write its output at the top of your report; do not change anything it lists.

## 2. The command

For each manifest entry `E` with `needs` null, the command is this, with `E.brief`, `E.decl`, `E.module` and `E.out` copied from the entry, and with `<FROM>` replaced as step 1 or step 2 below says:

```
uv run uroboros build --brief <E.brief> --declarations <E.decl> --module <E.module> --out <E.out> --ceiling 20000 --authority operator<FROM>
```

How `<FROM>` is decided. Every entry has the keys `from_delivered` and `from_handed_back` in `MANIFEST.json`.

1. If `E.from_delivered` is `null`, `E` is not a level 2, 3 or 4, and `<FROM>` is empty. This is the case for every level 1 entry and every entry of a single-level task or a multi-module task.
2. Otherwise `E` is level 2, 3 or 4 of a progressive task. Its previous level is the entry of the same task with the level one lower; its name is `P`, written `<task>-L<n-1>` (see section 3). Read the first line of the file `experiments/stress-20261205/runs/_io/P.exit`. Then choose the first of these that holds:
   - (a) that line is exactly `0`: `<FROM>` is one space, then `--from`, then one space, then `E.from_delivered` copied from the entry. The file it names is the delivered module of `P`. The `note` of this entry's line in `SUMMARY.md` is empty for this case.
   - (b) the line is anything else, and the file `E.from_handed_back` exists: `<FROM>` is one space, then `--from`, then one space, then `E.from_handed_back` copied from the entry. The file it names is the handed-back module of `P`. The `note` of this entry's line in `SUMMARY.md` is exactly `from the handed-back module of P`, with `P` replaced by its name.
   - (c) neither holds: `<FROM>` is empty, and the `note` of this entry's line in `SUMMARY.md` is exactly `no earlier level to start from`.
   Check (a), then (b), then (c). Use the file's existence as stated; do not open or judge the file.

Example for (a): ` --from experiments/stress-20261205/runs/library_desk-L1/library_desk_l1.py`. Example for (b): ` --from experiments/stress-20261205/runs/library_desk-L1/library_desk_l1.handed_back.py`.

Never change a flag. The only flag you may add is `--from`, and only by step 2 above. The `--out` directory must not exist before the run (see section 6 if it does).

## 3. How to run one entry, so that you can answer its questions

Uroboros reads its questions' answers from standard input, one letter per line, and it waits for them. A shell that cannot type into a running command needs the answers file below. Use this method for every entry. Name the entry `X`: for a single-level task `X` is the task name; for a progressive task it is `<task>-L<n>`; for a module of a multi-module task it is the `out` directory's last component.

Start the run (one command, from the repository root; replace the four `<...>` values, `X`, and `<FROM>` with the text section 2 decides for the entry):

```
: > experiments/stress-20261205/runs/_io/X.answers
nohup bash -c 'uv run uroboros build --brief <E.brief> --declarations <E.decl> --module <E.module> --out <E.out> --ceiling 20000 --authority operator<FROM> < <(tail -f -n +1 "$0"); echo $? > "$1"' experiments/stress-20261205/runs/_io/X.answers experiments/stress-20261205/runs/_io/X.exit > experiments/stress-20261205/runs/_io/X.log 2>&1 &
```

If you have a real interactive terminal where you can type into the running command, you may instead run the command of section 2 directly and type each letter and press Enter. Both methods are the same command; the first only feeds its standard input from the answers file.

Then watch the log: `cat experiments/stress-20261205/runs/_io/X.log`. Read it again whenever you want to know what happened. A model call can take several minutes; waiting is normal.

- If the file `X.exit` exists, the run is over: go to section 5.
- Otherwise, if the last line of the log starts with `Which do you want:`, the run is waiting for a letter: go to section 4.
- Otherwise the run is still working. Read the log again later. Do not start anything else. If the log has not changed for 60 minutes, kill only that run (`pkill -f "module <E.module>"`), write `killed after 60 minutes without output` as its last line in `SUMMARY.md` with the exit code `killed`, and continue with the next entry.

## 4. Answering a question

A question is the text just above the last line `Which do you want: ...`. It shows a call or a sequence of calls on the task's functions or class, possibly a line `If the calls return:`, and then one line per reading: `A: ...`, `B: ...`, and so on. Each reading says what the calls give. Choose the letter as follows.

1. Open `E.intent` (the entry's `intent` path). For a progressive task, use the section of the entry's level, and the sections of the levels before it.
2. Find the requirement and the example in `intent.md` that cover the calls shown. Each example there is written as input then output.
3. Choose the letter whose reading gives the output the `intent.md` states for those calls. Copy nothing else into your decision: do not use your own sense of what is right.
4. If `intent.md` says a point is open, or says "either is acceptable", or says the brief contradicts itself, or does not cover the calls shown, or no letter matches what it states: answer `A`, and note it (section 5, the `note`).
5. Type the letter by appending it to the answers file: `echo A >> experiments/stress-20261205/runs/_io/X.answers`. (Replace `A` with your chosen letter. One letter per line; nothing else.) Then read the log again.
6. If the log says a letter `is not one of ...`, it was not accepted; append a valid letter.
7. Remember each answer: for the SUMMARY line you need how many questions were asked, and how many were answered `A` by rule 4 (the guessed ones).

A run may print an ask that is not a question (a plain message, then `handed back: ...`). Do nothing for it; the run ends by itself.

## 5. After the run ends

1. Read the exit code from `X.exit`.
   - 0: delivered. 1: handed back. 2: refused to start. 3: a fault of Uroboros itself.
2. Stop the leftover reader: `pkill -f "tail -f -n +1 experiments/stress-20261205/runs/_io/X.answers"`.
3. Take the last line of the log: `tail -n 1 experiments/stress-20261205/runs/_io/X.log`.
4. List what the run wrote: `ls <E.out>` and `ls <E.out>/episode`. Record in your report only the names present.
5. Append one line to `experiments/stress-20261205/SUMMARY.md`, in this form, using `>>`:
   `<task> | <level or -> | <exit code> | <last line printed> | questions: <asked>, guessed: <answered by rule 4, 0 if none> | <note, empty if none>`
6. For exit 2 or 3, also keep the full message: it is in the log (the lines beginning `uroboros:`). Copy it into your final report.

Then go to the next entry. Do not look at the delivered code except as part of `ls`. Do not run the delivered code. Do not judge, grade or comment on whether it is right.

## 6. Rules

- Entries run in the order of `MANIFEST.json`, one at a time. Never run two builds at once. Never start the next before the previous `X.exit` exists (or it was killed under section 3).
- A progressive task's levels (`level` 1, 2, 3, 4) run in that order. Each level keeps its own complete brief and declarations. A level 2 to 4 starts from its previous level's code whatever that level's exit code: its delivered module, else its handed-back module, else nothing, as section 2 decides and only through `--from`; copy nothing else from one level's output into the next. Run all four levels even if an earlier level was handed back or refused.
- Entries whose `needs` is `"L8"` are not run now. Add one line for each to `SUMMARY.md`: `<task> | - | not run | needs L8 | |`.
- Edit nothing outside `experiments/stress-20261205/runs/` and `experiments/stress-20261205/SUMMARY.md`. Never edit `tasks/`, `MANIFEST.json`, `RUN.md`, `intent.md`, or any file of the repository.
- Never change the command's flags. Section 2 is the only place a flag is added, and the only one it adds is `--from`.
- If an `--out` directory already exists, do not run into it and do not delete it on your own. Stop and report which one it is.
- A run may be repeated only when the exit code is 2 or 3 and the message in the log names Ollama, a connection, or a timeout of the model service, which is a failure of the environment and not of the run. To repeat it: move its log files (`runs/_io/X.*`) to names with the suffix `.first`, delete only that run's `--out` directory (`rm -r <E.out>`, nothing else), run it again, and put the words `REPEAT of X, first attempt: <the message>` in the note of the SUMMARY line. Repeat each run at most once. Never repeat a run because you dislike its outcome.
- The question answers come only from `intent.md` and the rules in section 4. If `intent.md` does not settle a question, answer `A` and note it. Never ask the lead for help in the middle of a run; note and answer `A`.

## 7. At the end

Report: the number of entries run, and the count for each exit code (0, 1, 2, 3, killed); the list of entries not run (needs L8); the list of every exit 2 and every exit 3 with its full message, one after the other; the count of guessed answers per task; the count of level 2 to 4 runs by how they started: with `--from` of a delivered module (section 2 case a), with `--from` of a handed-back module (case b), and with no `--from` (case c), each count listed per task; and the output of `git status --short` now.

## 8. The check after the first run: where the episode record lands

The product of each run is `<E.out>/episode/`. The run's own log is `<E.out>/record/run.jsonl`. After the FIRST run (`discount_price`), `ls experiments/stress-20261205/runs/discount_price` must show an `episode` directory that is not empty. If it does not, stop all running and report exactly that: the code that writes the episode record is not yet part of the command. Do not go on and do not try to fix it.
