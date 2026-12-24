"""Re-enter the reviewed wire observer after location-only binding; no new env key."""

import sys
from pathlib import Path

from bundle import HERE, digest, helpers, read


def main():
    if sys.argv[1:2] != ["_cli"]:
        raise ValueError("progress:wire_cli_only")
    if "--wire-dir" not in sys.argv or sys.argv.index("--wire-dir") + 1 >= len(sys.argv):
        raise ValueError("progress:wire_directory_missing")
    wire = Path(sys.argv[sys.argv.index("--wire-dir") + 1]).resolve()
    paths = [parent / "bindings.json" for parent in [wire, *wire.parents] if (parent / "bindings.json").is_file()]
    if not paths:
        raise ValueError("progress:bindings_missing")
    bindings = read(paths[0])
    if (bindings.get("format") != "uroboros.inquiry-progress-bindings/1" or bindings.get("package") != str(HERE)
            or bindings.get("manifest_sha256") != digest(HERE / "manifest.json")):
        raise ValueError("progress:bindings_changed")
    _base, _retained, _postfix, helper = helpers(bindings["repository"], bindings["owned_run"])
    return helper.main()


if __name__ == "__main__":
    raise SystemExit(main())
