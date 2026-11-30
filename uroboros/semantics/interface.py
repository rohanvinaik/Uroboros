"""Read an explicit export of a flat Python function taking one annotated string.

An identified reading gives name, parameter, return_type, module and provenance.
Each provenance item is an exact half-open character span (start, end, text).
Other readings give status unresolved or conflict, a reason and provenance.
This closed register reads standalone export directives and module declarations.
Quoted, illustrative and conditional text supplies no public interface.
"""

from __future__ import annotations

import keyword
import re

_NAME = r"[A-Za-z][A-Za-z0-9_]{0,63}"
_SIGNATURE = re.compile(
    rf"(?P<name>{_NAME})\s*\(\s*(?P<parameter>{_NAME})\s*:\s*str\s*\)\s*->\s*(?P<return_type>int|str)"
)
_FUNCTION = r"(?:(?:the\s+)?(?:(?:pure|public)\s+)?function\s+)?"
_MODULE = r"(?:the\s+)?(?:(?:importable|Python)\s+)?module\s+"
_DECLARATIONS = (
    re.compile(rf"(?:expose|export)\s+{_FUNCTION}(?P<signature>.+?)\s+from\s+{_MODULE}(?P<module>\S+)", re.IGNORECASE),
    re.compile(rf"{_MODULE}(?P<module>\S+)\s+(?:exports|exposes)\s+{_FUNCTION}(?P<signature>.+)", re.IGNORECASE),
)
_QUOTED = re.compile(r'''"[^"]*(?:"|$)|“[^”]*(?:”|$)|(?<!\w)'[^']*(?:'|$)|‘[^’]*(?:’|$)|`[^`]*(?:`|$)''')
_SENTENCE = re.compile(r".+?(?:[.!?](?=\s|$)|$)", re.DOTALL)
_ILLUSTRATIVE = re.compile(r"\b(?:examples?|counterexamples?|illustrations?|hypothetical|suppose|imagine)\b", re.IGNORECASE)
_NEGATIVE = re.compile(r"^(?:do\s+not|never)\s+", re.IGNORECASE)


def _paragraphs(brief: str):
    """Yield ordinary prose with source offsets, excluding fenced code, quotes and example sections."""
    offset, start, fence = 0, 0, ""
    excluded_section = blockquote = False
    paragraph: list[str] = []
    for line in brief.splitlines(keepends=True):
        stripped = line.strip()
        blockquote = stripped.startswith(">") or (blockquote and bool(stripped))
        marker = re.match(r"^(`{3,}|~{3,})", stripped)
        if marker:
            if not fence:
                fence = marker.group()
            elif marker.group().startswith(fence):
                fence = ""
        heading = stripped.startswith("#") or stripped.endswith(":") or bool(re.fullmatch(
            r"(?:for example|here (?:is|are) (?:an? |some )?(?:examples?|illustrations?))\.", stripped, re.IGNORECASE))
        if heading and not fence and not blockquote:
            title = stripped.strip("#: ").casefold()
            excluded_section = not re.fullmatch(r"(?:(?:public|python|project|actual)\s+)?(?:api|interface|surface|requirements?|specification)", title)
        skip = not stripped or marker or fence or heading or excluded_section or blockquote or line.startswith(("    ", "\t"))
        if skip:
            if paragraph:
                yield start, "".join(paragraph)
                paragraph.clear()
        else:
            if not paragraph:
                start = offset
            paragraph.append(line)
        offset += len(line)
    if paragraph:
        yield start, "".join(paragraph)


def _declaration(sentence: str):
    for pattern in _DECLARATIONS:
        match = pattern.fullmatch(sentence)
        if match:
            # Inline Markdown can delimit an operand inside a declaration.
            # A complete directive inside code or quotation is outside this register.
            module = _inline_operand(match["module"])
            written = _inline_operand(match["signature"])
            if "(" not in written or ")" not in written:
                return None, None
            if not re.fullmatch(_NAME, module) or keyword.iskeyword(module):
                return None, "unsupported_module"
            signature = _SIGNATURE.fullmatch(written)
            if not signature or any(keyword.iskeyword(signature[key]) for key in ("name", "parameter")):
                return None, "unsupported_signature"
            return {**signature.groupdict(), "module": module}, None
    return None, None


def _inline_operand(text: str) -> str:
    match = re.fullmatch(r"`([^`]+)`", text)
    return match[1] if match else text


def read_interface(brief: object) -> dict:
    """Identify a positive, unambiguous declaration, with all its original source spans."""
    provenance, positive_spans, positive, negative = [], [], [], []
    problem = None
    if not isinstance(brief, str) or not brief.strip():
        return {"status": "unresolved", "reason": "missing_brief", "provenance": []}
    # Mask quoted punctuation before segmenting; quoted examples may span paragraphs.
    # Keep offsets and line breaks intact.
    masked_brief = _QUOTED.sub(lambda m: re.sub(r"[^\r\n]", "■", m.group()), brief)
    for offset, paragraph in _paragraphs(brief):
        masked = masked_brief[offset:offset + len(paragraph)]
        for span in _SENTENCE.finditer(masked):
            sentence = span.group().strip()
            if _ILLUSTRATIVE.search(sentence):
                break
            start = offset + span.start() + len(span.group()) - len(span.group().lstrip())
            end = start + len(sentence)
            if sentence.startswith("■") or sentence.endswith(("?", "!")):
                continue
            negative_scope = _NEGATIVE.match(sentence)
            body = brief[start + (negative_scope.end() if negative_scope else 0):end]
            surface, unsupported = _declaration(body.removesuffix("."))
            if surface is None and (unsupported is None or negative_scope):
                continue
            provenance.append({"start": start, "end": end, "text": brief[start:end]})
            if unsupported:
                problem = unsupported
            elif negative_scope:
                negative.append(surface)
            else:
                positive.append(surface)
                positive_spans.append(provenance[-1])
    if positive and (any(row != positive[0] for row in positive) or positive[0] in negative):
        return {"status": "conflict", "reason": "conflicting_declarations", "provenance": provenance}
    if problem or not positive:
        return {"status": "unresolved", "reason": problem or "no_positive_declaration", "provenance": provenance}
    return {"status": "identified", **positive[0], "provenance": positive_spans}


def prose_sentences(brief):
    """Yield exact statement boundaries in the same normative prose register."""
    masked = _QUOTED.sub(lambda m: re.sub(r"[^\r\n]", "■", m.group()), brief)
    for offset, paragraph in _paragraphs(brief):
        for span in _SENTENCE.finditer(masked[offset:offset + len(paragraph)]):
            written = span.group()
            stripped = written.strip()
            if _ILLUSTRATIVE.search(stripped):
                break
            if not stripped:
                continue
            start = offset + span.start() + len(written) - len(written.lstrip())
            stop = start + len(stripped)
            yield {"start": start, "end": stop, "text": brief[start:stop]}
