"""Observe exact repetition and body-envelope progress on incomplete receiver output.

Neither observation assembles code. A closed JSON array is a delimiter fact,
with no claim that it contains a valid AST or a correct implementation.
"""

from __future__ import annotations

import hashlib
import json
import re

MIN_PERIOD = 64
MAX_PERIOD = 4096
MIN_COPIES = 4
MIN_BYTES = 1024
_DELIMITER = re.compile(r'["{}\[\]]')
_SPACE = re.compile(r'[ \t\n\r]*')
_BODY_ARRAY = re.compile(r'[ \t\n\r]*:[ \t\n\r]*\[')
_DECODER = json.JSONDecoder()


def repetition(text: str) -> dict | None:
    """Evidence that the end of ``text`` is an exact repeated block, else None.

    A suffix of period P (64..4096 bytes) repeats when the final bytes equal the
    block shifted by P; a partial final cycle counts when the tail is periodic.
    Requires at least four complete copies totaling at least 1024 bytes.
    """
    if not isinstance(text, str):
        return None
    data = text.encode("utf-8", errors="surrogatepass")
    n = len(data)
    if n < MIN_BYTES:
        return None
    window = data[-MAX_PERIOD * 16 :]
    m = len(window)
    for period in range(MIN_PERIOD, min(MAX_PERIOD, m // MIN_COPIES) + 1):
        copies = max(MIN_COPIES, (MIN_BYTES + period - 1) // period)
        extent = copies * period
        block = window[-period:]
        if extent > m or not block.strip():
            continue
        if window[-extent:] != block * copies:
            continue
        while extent + period <= m and window[-extent - period : -extent] == block:
            extent += period
        return {
            "code": "receiver:exact_output_repetition",
            "period_bytes": period,
            "copies": extent // period,
            "repeated_bytes": extent,
            "block_sha256": hashlib.sha256(block).hexdigest(),
        }
    return None


def _array_end(text, start):
    """Return the closing offset, or None for an unclosed array."""
    stack = ["]"]
    cursor = start + 1
    while match := _DELIMITER.search(text, cursor):
        token = match[0]
        cursor = match.end()
        if token == '"':
            try:
                _, cursor = _DECODER.raw_decode(text, match.start())
            except json.JSONDecodeError as error:
                if error.msg == "Unterminated string starting at":
                    return None
                raise
        elif token in "[{":
            stack.append("]" if token == "[" else "}")
        elif token != stack.pop():
            raise ValueError("mismatched body delimiters")
        elif not stack:
            return cursor
    return None


def _skip_space(text, cursor):
    spacer = _SPACE.match(text, cursor)
    assert spacer is not None
    return spacer.end()


def body_prefix(text, scope):
    """Find an open allowed top-level body in the writer's leading bodies object."""
    envelope = re.match(r'\s*\{\s*"bodies"\s*:\s*\{', text)
    if envelope is None:
        return None
    closed = []
    cursor = envelope.end()
    try:
        while True:
            cursor = _skip_space(text, cursor)
            if text[cursor:cursor + 1] != '"':
                return None
            name, cursor = _DECODER.raw_decode(text, cursor)
            if name not in scope or name in closed:
                return None
            marker = _BODY_ARRAY.match(text, cursor)
            if marker is None:
                return None
            end = _array_end(text, marker.end() - 1)
            if end is None:
                return {"closed_bodies": closed, "open_body": name}
            closed.append(name)
            cursor = _skip_space(text, end)
            if text[cursor:cursor + 1] != ",":
                return None
            cursor += 1
    except ValueError:
        return None


def compare_prefix(prior, current, scope, *, locate=body_prefix):
    """Check byte reproduction and whether the two replies still occupy one cell."""
    if not prior or not current.startswith(prior):
        return None
    evidence = {"relationship": "equal" if current == prior else "proper_prefix",
                "prefix_sha256": hashlib.sha256(prior).hexdigest(),
                "prior_bytes": len(prior), "current_bytes": len(current)}
    first = locate(prior.decode("utf-8"), scope)
    second = locate(current.decode("utf-8"), scope)
    if first is not None and first == second:
        evidence["body_progress"] = {**first, "disposition": "same_open_body"}
    return evidence
