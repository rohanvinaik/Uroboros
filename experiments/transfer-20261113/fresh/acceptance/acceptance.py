"""Run the existing transfer acceptance driver with this cohort's held-outs."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve()
SHARED = SCRIPT.parents[2] / "fixtures/acceptance/acceptance.py"


def main():
    spec = importlib.util.spec_from_file_location("fresh_transfer_acceptance_driver", SHARED)
    if spec is None or spec.loader is None:
        raise ValueError("fresh_acceptance:driver_unavailable")
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    driver.__file__ = str(SCRIPT)
    shared_description = driver.description

    def description(task, cases):
        return {**shared_description(task, cases),
                "scope": "Hand-checked boundary and adverse inputs. Training and intent examples excluded."}

    driver.__dict__["description"] = description
    return driver.main()


if __name__ == "__main__":
    raise SystemExit(main())
