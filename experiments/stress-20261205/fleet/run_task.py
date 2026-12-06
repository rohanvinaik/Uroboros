#!/usr/bin/env python3
"""The fleet worker of the stress corpus: one item is one task; its manifest entries run in order, as RUN.md says.

Standard library only, Python 3.9 syntax (the nodes' system Python is old). It speaks the scheduler's batch protocol
(`squishos.fleet.schedule.job`): `--batch` the batch file, `--out` the JSON Lines file, one `fleet.schedule.line/1` line
written and flushed as each task finishes. Started in the staged Uroboros checkout (the job's `cwd`), so the manifest's
relative paths are used as they are.

Per entry (RUN.md sections 2, 3, 5 and 6, unchanged):
  command  uv run uroboros build --brief B --declarations D --module M --out O --ceiling 20000 --authority operator [--from F]
  --from   level 2 to 4 only; from the previous level's `io/<P>.exit`: `0` gives the delivered module, else the handed-back
           module if it exists, else nothing (RUN.md section 2 a, b, c)
  stdin    `tail -f -n +1 <work>/questions/<entry>.answers`, the answers file the laptop appends to (answers.py)
  log      <work>/io/<entry>.log; when its last line starts with "Which do you want" the question is written to
           <work>/questions/<entry>.pending (the last 40 lines of the log) until it is answered
  exit     <work>/io/<entry>.exit, then <work>/io/<entry>.result.json (read by collect.py)
  an --out directory that already exists is never run into and never deleted: the task stops there
  a run whose log has not changed for 60 minutes and is not waiting for a letter is killed, and only that run
"""
import argparse
import json
import os
import resource
import signal
import subprocess
import sys
import time

LINE_SCHEMA = "fleet.schedule.line/1"
MANIFEST = "experiments/stress-20261205/MANIFEST.json"
QUESTION = "Which do you want"
STALL_S = 3600
POLL_S = 2
PENDING_LINES = 40
KILLED_LINE = "killed after 60 minutes without output"


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def last_line(text):
    lines = [x for x in text.splitlines() if x.strip()]
    return lines[-1] if lines else ""


def entry_name(entry):
    """RUN.md section 3: the `out` directory's last component (the task name, `<task>-L<n>`, or a module's directory)."""
    return os.path.basename(entry["out"])


def decide_from(entry, io_dir):
    """RUN.md section 2: (extra argv, note)."""
    if entry["from_delivered"] is None:
        return [], ""
    prior = "%s-L%d" % (entry["task"], entry["level"] - 1)
    first = read_text(os.path.join(io_dir, prior + ".exit")).splitlines()
    if first and first[0] == "0":
        return ["--from", entry["from_delivered"]], ""
    if os.path.exists(entry["from_handed_back"]):
        return ["--from", entry["from_handed_back"]], "from the handed-back module of " + prior
    return [], "no earlier level to start from"


def build_argv(entry, extra):
    return ["uv", "run", "uroboros", "build", "--brief", entry["brief"], "--declarations", entry["decl"], "--module", entry["module"],
            "--out", entry["out"], "--ceiling", "20000", "--authority", "operator"] + extra


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def update_pending(log_path, pending_path, state):
    """Write the pending question once per growth of the log: after it is answered (the file removed) it is not written again
    until the log has grown."""
    text = read_text(log_path)
    size = len(text)
    if last_line(text).startswith(QUESTION) and size != state.get("size"):
        write_text(pending_path, "\n".join(text.splitlines()[-PENDING_LINES:]) + "\n")
        state["size"] = size
    return size, last_line(text).startswith(QUESTION)


def stop_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass
    proc.wait()


def run_entry(entry, work, env):
    """One build. Returns (exit code as text, last line printed, note)."""
    name = entry_name(entry)
    io_dir, q_dir = os.path.join(work, "io"), os.path.join(work, "questions")
    log_path, answers = os.path.join(io_dir, name + ".log"), os.path.join(q_dir, name + ".answers")
    pending = os.path.join(q_dir, name + ".pending")
    extra, note = decide_from(entry, io_dir)
    write_text(answers, "")
    tail = subprocess.Popen(["tail", "-f", "-n", "+1", answers], stdout=subprocess.PIPE, start_new_session=True)
    with open(log_path, "wb") as log:
        build = subprocess.Popen(build_argv(entry, extra), stdin=tail.stdout, stdout=log, stderr=subprocess.STDOUT, env=env, start_new_session=True)
    tail.stdout.close()
    state, seen, changed, killed = {}, -1, time.monotonic(), False
    while build.poll() is None:
        time.sleep(POLL_S)
        size, waiting = update_pending(log_path, pending, state)
        if size != seen:
            seen, changed = size, time.monotonic()
        elif not waiting and time.monotonic() - changed > STALL_S:
            stop_group(build)
            killed = True
    stop_group(tail)  # only our own reader, never a pattern
    if os.path.exists(pending):
        os.remove(pending)
    code = "killed" if killed else str(build.returncode)
    write_text(os.path.join(io_dir, name + ".exit"), code + "\n")
    return code, KILLED_LINE if killed else last_line(read_text(log_path)), note


def record_of(entry, code, line, note):
    return {"entry": entry_name(entry), "task": entry["task"], "level": entry["level"], "exit": code, "last_line": line, "note": note}


def run_task(task, manifest, work, env):
    results = []
    for entry in [e for e in manifest if e["task"] == task and e["needs"] is None]:
        if os.path.exists(entry["out"]):  # RUN.md section 6: never run into it, never delete it; stop and report
            stopped = record_of(entry, "not run", "out directory exists: " + entry["out"], "stopped")
            write_text(os.path.join(work, "io", entry_name(entry) + ".result.json"), json.dumps(stopped) + "\n")
            results.append(stopped)
            break
        code, line, note = run_entry(entry, work, env)
        result = record_of(entry, code, line, note)
        write_text(os.path.join(work, "io", entry_name(entry) + ".result.json"), json.dumps(result) + "\n")
        results.append(result)
    return results


def peak_mb():
    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return round(peak / (1024 * 1024) if sys.platform == "darwin" else peak / 1024, 1)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="run_task.py")
    parser.add_argument("--batch", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    with open(args.batch, encoding="utf-8") as handle:
        batch = json.load(handle)
    work = os.path.expanduser(batch["params"].get("work", "~/uroboros-corpus-20261205"))
    for sub in ("io", "questions"):
        os.makedirs(os.path.join(work, sub), exist_ok=True)
    with open(MANIFEST, encoding="utf-8") as handle:
        manifest = json.load(handle)
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    env["PATH"] = os.pathsep.join([os.path.expanduser("~/.local/bin"), "/opt/homebrew/bin", env.get("PATH", "")])
    with open(args.out, "a", encoding="utf-8") as out:
        for item in batch["items"]:
            started = time.monotonic()
            results = run_task(item["input"]["task"], manifest, work, env)
            line = {"schema": LINE_SCHEMA, "id": item["id"], "outcome": "done", "wall_s": round(time.monotonic() - started, 2),
                    "peak_rss_mb": peak_mb(), "record": {"task": item["input"]["task"], "node": batch.get("node"), "entries": results}, "error": None}
            out.write(json.dumps(line) + "\n")
            out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
