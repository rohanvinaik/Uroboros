"""Verify archived instrument bytes without importing helpers or executing code.

verify(folder, original=None) checks the separate archival manifest, all immutable
copies, the original package manifest and preparation receipt. Optional original
compares the 25 frozen-package files directly; historical paths are not required.
Cache directories are refused. README/INDEX are intentionally outside the frozen
measurement manifest, so closed-run evidence can be indexed later without changing it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

CACHES = {'__pycache__', '.pytest_cache', '.ruff_cache', '.mypy_cache', '.hypothesis', '.cache', '.ty_cache'}
FORMAT = 'uroboros.inquiry-progress-archival-files/1'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local(root, relative):
    if not isinstance(relative, str) or not relative:
        raise ValueError('archive_package:path_invalid')
    part = Path(relative)
    if part.is_absolute() or part.as_posix() != relative or any(piece in ('.', '..') for piece in part.parts):
        raise ValueError('archive_package:path_invalid')
    path = root / part
    if path == root or not path.resolve().is_relative_to(root):
        raise ValueError('archive_package:path_foreign')
    if any(piece.is_symlink() for piece in [path, *path.parents] if piece.is_relative_to(root)):
        raise ValueError('archive_package:symlink')
    if not path.is_file():
        raise ValueError('archive_package:file_missing:' + relative)
    return path


def verify(folder, original=None):
    folder = Path(folder).resolve()
    try:
        manifest = json.loads((folder / 'archival-manifest.json').read_text())
        if not isinstance(manifest, dict) or manifest.get('format') != FORMAT:
            raise ValueError('archive_package:manifest_invalid')
        records = manifest.get('immutable_files')
        if not isinstance(records, dict) or not records:
            raise ValueError('archive_package:manifest_invalid')
        for path in folder.rglob('*'):
            relative = path.relative_to(folder)
            if set(relative.parts) & CACHES or path.suffix in {'.pyc', '.pyo'}:
                raise ValueError('archive_package:cache_present:' + relative.as_posix())
        compared, originals = 0, 0
        for relative, record in records.items():
            if (not isinstance(record, dict) or not isinstance(record.get('sha256'), str)
                    or len(record['sha256']) != 64 or set(record['sha256']) - set('0123456789abcdef')
                    or type(record.get('bytes')) is not int or record['bytes'] < 0
                    or record.get('origin') not in ('frozen_inquiry_progress_package', 'reviewed_closed_run_archiver')):
                raise ValueError('archive_package:manifest_invalid')
            path = local(folder, relative)
            if path.stat().st_size != record['bytes'] or sha(path) != record['sha256']:
                raise ValueError('archive_package:bytes_changed:' + relative)
            if record['origin'] == 'frozen_inquiry_progress_package':
                originals += 1
                if original is not None:
                    other = local(Path(original).resolve(), relative)
                    if path.read_bytes() != other.read_bytes():
                        raise ValueError('archive_package:original_changed:' + relative)
                    compared += 1
        frozen = json.loads(local(folder, 'manifest.json').read_text())
        preparation = json.loads(local(folder, 'verification.json').read_text())
        if (frozen.get('format') != 'uroboros.inquiry-progress-package/1'
                or preparation.get('manifest_sha256') != sha(folder / 'manifest.json')
                or originals != manifest.get('original_package_files')
                or len(frozen['files']) != manifest.get('original_pinned_files')
                or len(frozen['files']) != preparation.get('pinned_files')):
            raise ValueError('archive_package:original_receipt_mismatch')
        for relative, expected in frozen['files'].items():
            if relative not in records or records[relative]['sha256'] != expected:
                raise ValueError('archive_package:original_manifest_mismatch:' + relative)
        return {'status': 'verified', 'immutable_files': len(records), 'original_package_files': originals,
                'original_manifest_pins': len(frozen['files']), 'original_files_compared': compared,
                'scope': 'static bytes and receipt consistency only; no model, product or generated-code execution'}
    except (OSError, TypeError, KeyError, AttributeError, json.JSONDecodeError) as error:
        raise ValueError('archive_package:unreadable_or_malformed') from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', nargs='?', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--original', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.folder, args.original), indent=2))


if __name__ == '__main__':
    main()
