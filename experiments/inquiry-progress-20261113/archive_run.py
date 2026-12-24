"""Archive a closed campaign as byte-exact data; never import or execute its code.

prepare(source, output, receipt, status, tracked_root, *, context=None,
selected_results=()) writes deterministic evidence.tar.gz, per-member manifest,
optional selected-delivery sidecars. The supplied
root receipt must explicitly record the requested closed status. Only generated
bytecode and .controller.lock files are excluded. Source inventory and every
included byte are checked again after copying. verify(output) validates exact tar
membership, stable metadata and all recorded hashes without extracting files.
The helper supports completed follow-ups and separately labeled closed drift
records. It does not combine runs, infer absent outcomes or rewrite receipts.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import sys
import tarfile
import zlib
from pathlib import Path

CLOSED = ("completed", "drifted", "refused", "interrupted")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def inventory(source):
    records = {}
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise ValueError("archive:symlink:" + str(path))
        if not path.is_file():
            continue
        data = path.read_bytes()
        name = path.relative_to(source).as_posix()
        reason = "generated_bytecode" if "__pycache__" in path.parts or path.suffix == ".pyc" else "controller_lock" if path.name == ".controller.lock" else None
        records[name] = {"original_path": str(path), "bytes": len(data), "sha256": digest(data), "excluded": reason}
    return records


def sidecar(output, name, source, records):
    target = output / name
    target.parent.mkdir(parents=True, exist_ok=True)
    data = source.read_bytes()
    target.write_bytes(data)
    records[name] = {"original_path": str(source), "bytes": len(data), "sha256": digest(data), "byte_identical": True}


def selected(output, source, result_path, records):
    result = json.loads(result_path.read_text())
    selection = result.get("selection", {})
    if selection.get("status") != "selected":
        raise ValueError("archive:selection_unavailable")
    folder = Path(selection["selected"])
    module = Path(selection["module"])
    acceptance = Path(result["acceptance"]["file"])
    sources = {"module.py.txt": module, "certificate.json": folder / "tests/detective/certificates.json",
               "admission.json": folder / "admission.json", "acceptance.json": acceptance}
    for path in sources.values():
        if not path.is_relative_to(source) or not path.is_file() or path.is_symlink():
            raise ValueError("archive:foreign_selection")
    if digest(module.read_bytes()) != selection["module_sha256"]:
        raise ValueError("archive:selected_source_changed")
    for name, path in sources.items():
        sidecar(output, "selected/" + result_path.parent.name + "/" + name, path, records)


def verify(output):
    manifest = json.loads((output / "manifest.json").read_text())
    archive = output / "evidence.tar.gz"
    archive_bytes = archive.read_bytes()
    if digest(archive_bytes) != manifest["archive"]["sha256"] or len(archive_bytes) != manifest["archive"]["bytes"]:
        raise ValueError("archive:archive_changed")
    if archive_bytes[:3] != b"\x1f\x8b\x08" or archive_bytes[3] & 8 or archive_bytes[4:8] != b"\0\0\0\0":
        raise ValueError("archive:gzip_metadata_changed")
    seen = []
    with tarfile.open(archive, "r:gz") as held:
        for member in held:
            if not member.isfile() or member.name not in manifest["members"]:
                raise ValueError("archive:member_invalid")
            if (member.uid, member.gid, member.uname, member.gname, member.mtime, member.mode) != (0, 0, "", "", 0, 0o644):
                raise ValueError("archive:metadata_changed")
            stream = held.extractfile(member)
            if stream is None:
                raise ValueError("archive:member_missing")
            data = stream.read()
            record = manifest["members"][member.name]
            if len(data) != record["bytes"] or digest(data) != record["sha256"]:
                raise ValueError("archive:member_changed")
            seen.append(member.name)
    if seen != sorted(manifest["members"]):
        raise ValueError("archive:membership_changed")
    for name, record in manifest["sidecars"].items():
        path = output / name
        if path.is_symlink() or not path.resolve().is_relative_to(output.resolve()):
            raise ValueError("archive:sidecar_path_invalid")
        data = path.read_bytes()
        if len(data) != record["bytes"] or digest(data) != record["sha256"]:
            raise ValueError("archive:sidecar_changed")
    return {"status": "verified", "members": len(seen), "member_bytes": sum(r["bytes"] for r in manifest["members"].values()),
            "archive_bytes": archive.stat().st_size, "sidecars": len(manifest["sidecars"]),
            "archive_sha256": manifest["archive"]["sha256"]}


def prepare(source, output, receipt, status, tracked_root, *, context=None, selected_results=()):
    source, output = source.resolve(), output.resolve()
    if not source.is_dir() or output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError("archive:recursive_or_missing_source")
    if status not in CLOSED or Path(receipt).name != receipt:
        raise ValueError("archive:receipt_options_invalid")
    value = json.loads((source / receipt).read_text())
    if not isinstance(value, dict) or value.get("status") != status:
        raise ValueError("archive:receipt_not_closed_as_declared")
    initial = inventory(source)
    output.mkdir(parents=True, exist_ok=False)
    members = {"run/" + name: {key: value for key, value in row.items() if key != "excluded"}
               for name, row in initial.items() if row["excluded"] is None}
    archive = output / "evidence.tar.gz"
    with archive.open("wb") as file, gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) as zipped, tarfile.open(fileobj=zipped, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for name, row in sorted(members.items()):
            data = Path(row["original_path"]).read_bytes()
            if digest(data) != row["sha256"]:
                raise ValueError("archive:source_changed")
            info = tarfile.TarInfo(name)
            info.size, info.mode, info.mtime = len(data), 0o644, 0
            info.uid, info.gid, info.uname, info.gname = 0, 0, "", ""
            tar.addfile(info, io.BytesIO(data))
    sidecars = {}
    if context is not None:
        sidecar(output, "context/parent-manifest.original.json", context.resolve(), sidecars)
    for name in selected_results:
        selected(output, source, source / name, sidecars)
    manifest = {"format": "uroboros.campaign-archive/1", "original_root": str(source),
                "closed_receipt": "run/" + receipt, "recorded_status": status,
                "proposed_tracked_root": tracked_root,
                "archive": {"file": archive.name, "bytes": archive.stat().st_size, "sha256": digest(archive.read_bytes()),
                            "tar": "sorted regular members; uid/gid=0; uname/gname empty; mode=0644; mtime=0", "gzip": "empty filename; mtime=0",
                            "tar_sha256": digest(gzip.decompress(archive.read_bytes())),
                            "compression_runtime": {"python": sys.version, "zlib": zlib.ZLIB_RUNTIME_VERSION}},
                "members": members,
                "excluded": {name: row for name, row in initial.items() if row["excluded"] is not None},
                "sidecars": sidecars, "source_inventory_sha256": digest(json.dumps(initial, sort_keys=True, separators=(",", ":")).encode()),
                "provenance": "Every receipt/member and selected sidecar is byte-identical. Original absolute paths remain historical; archive extraction is not a resumed execution.",
                "verification_scope": "Static byte equality, exact member census and stable archive metadata only. No model, engine, acceptance or generated-code execution."}
    save(output / "manifest.json", manifest)
    if inventory(source) != initial:
        raise ValueError("archive:source_changed")
    checked = verify(output)
    for name, row in members.items():
        if digest(Path(row["original_path"]).read_bytes()) != row["sha256"]:
            raise ValueError("archive:source_changed")
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("verify")
    check.add_argument("output", type=Path)
    build = commands.add_parser("prepare")
    build.add_argument("--source", type=Path, required=True)
    build.add_argument("--out", type=Path, required=True)
    build.add_argument("--receipt", required=True)
    build.add_argument("--status", choices=CLOSED, required=True)
    build.add_argument("--tracked-root", required=True)
    build.add_argument("--context-manifest", type=Path)
    build.add_argument("--selected-result", action="append", default=[])
    args = parser.parse_args()
    result = verify(args.output) if args.command == "verify" else prepare(
        args.source, args.out, args.receipt, args.status, args.tracked_root,
        context=args.context_manifest, selected_results=args.selected_result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
