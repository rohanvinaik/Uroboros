#!/usr/bin/env python3
"""Fill the laptop's tailnet IPv4 into job.json (a template: its OLLAMA_HOST is a placeholder) and write job.local.json.

    python3 make_job.py            # job.local.json
    python3 make_job.py --pilot    # also job.pilot.json: the same job cut to its first item

Both outputs hold the address, so both are ignored by git (see .gitignore here). Run it after `tailscale` is up, before staging.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLACEHOLDER = "@OLLAMA_URL@"
PORT = 11435


def tailnet_ip() -> str:
    out = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True, check=False).stdout.split()
    if not out:
        raise SystemExit("no tailnet IPv4: `tailscale ip -4` printed nothing")
    return out[0]


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(prog="make_job.py")
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args(argv)
    job = json.loads((HERE / "job.json").read_text())
    if job["env"].get("OLLAMA_HOST") != PLACEHOLDER:
        raise SystemExit("job.json does not carry the placeholder " + PLACEHOLDER)
    job["env"]["OLLAMA_HOST"] = f"http://{tailnet_ip()}:{PORT}"
    (HERE / "job.local.json").write_text(json.dumps(job, indent=2) + "\n")
    print(f"wrote {HERE / 'job.local.json'} ({len(job['items'])} items)")
    if args.pilot:
        job["items"] = job["items"][:1]
        (HERE / "job.pilot.json").write_text(json.dumps(job, indent=2) + "\n")
        print(f"wrote {HERE / 'job.pilot.json'} (1 item: {job['items'][0]['id']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
