"""The one code table of Uroboros. This file is the table; no document repeats it.

Keyed by (source, code), in the shape of Detective's `exits.EXIT_TABLE`. Every deciding unit returns codes from
here, and each row gives the source that emits the code, its remedy and its consumer. Two sources are not
tabled here: Detective's and Wesker's codes are carried unchanged (DETECTIVE_PASSTHROUGH), and an authored form
obligation uses the obligation codes (AUTHORED_FORM_AS_OBLIGATION). Two states whose remedies differ must not
share a signifier, so the same code name under two sources is two rows.
"""

from typing import NamedTuple

DETECTIVE_PASSTHROUGH = "detective"  # Detective's codes are carried unchanged, not tabled here (BUILD_SPEC, The code table)
AUTHORED_FORM_AS_OBLIGATION = "authored_form"  # an authored form obligation uses the obligation codes (BUILD_SPEC)


class Row(NamedTuple):
    source: str
    code: str
    remedy: str
    consumer: str


SOURCES: tuple[str, ...] = (
    'writer',
    'compiler',
    'budget_measurement',
    'taste_bank',
    'form_controller',
    'run_record',
    'admission',
)
TABLE: dict[tuple[str, str], Row] = {
    ('writer', 'replied'): Row(
        'writer',
        'replied',
        'compile the reply',
        'compiler',
    ),
    ('writer', 'reply_incomplete'): Row(
        'writer',
        'reply_incomplete',
        'narrow the slot',
        'reconstruct',
    ),
    ('writer', 'unavailable'): Row(
        'writer',
        'unavailable',
        'fix the instrument',
        'remeasure',
    ),
    ('compiler', 'admitted'): Row(
        'compiler',
        'admitted',
        'observe the reply',
        'runtime observer',
    ),
    ('compiler', 'syntax'): Row(
        'compiler',
        'syntax',
        'show the refusal in the same slot',
        'reconstruct',
    ),
    ('compiler', 'scope'): Row(
        'compiler',
        'scope',
        'show the refusal in the same slot',
        'reconstruct',
    ),
    ('compiler', 'declaration'): Row(
        'compiler',
        'declaration',
        'show the refusal in the same slot',
        'reconstruct',
    ),
    ('compiler', 'excluded_realization'): Row(
        'compiler',
        'excluded_realization',
        'show the refusal in the same slot',
        'reconstruct',
    ),
    ('budget_measurement', 'within_bound'): Row(
        'budget_measurement',
        'within_bound',
        'counts as the authored performance bound passed',
        'transition comparator',
    ),
    ('budget_measurement', 'exceeds_bound'): Row(
        'budget_measurement',
        'exceeds_bound',
        'counts as the bound contradicted',
        'repair',
    ),
    ('budget_measurement', 'unmeasured'): Row(
        'budget_measurement',
        'unmeasured',
        'an authored form obligation gates delivery, so an unmeasured bound is not met: fix the instrument; if it stays unmeasured, hand back with the named residual, never deliver',
        'next_move → remeasure, then hand_back',
    ),
    ('taste_bank', '+1'): Row(
        'taste_bank',
        '+1',
        'vote; an unmeasured bank votes 0',
        'form controller',
    ),
    ('taste_bank', '0'): Row(
        'taste_bank',
        '0',
        'vote; an unmeasured bank votes 0',
        'form controller',
    ),
    ('taste_bank', '-1'): Row(
        'taste_bank',
        '-1',
        'vote; an unmeasured bank votes 0',
        'form controller',
    ),
    ('taste_bank', 'unmeasured'): Row(
        'taste_bank',
        'unmeasured',
        'vote; an unmeasured bank votes 0',
        'form controller',
    ),
    ('form_controller', 'constructive'): Row(
        'form_controller',
        'constructive',
        'carry out the gated move',
        'form_move',
    ),
    ('form_controller', 'destructive'): Row(
        'form_controller',
        'destructive',
        'block that move family for the region',
        'next_move',
    ),
    ('form_controller', 'ambiguous'): Row(
        'form_controller',
        'ambiguous',
        'do not block delivery; name the residual',
        'deliver',
    ),
    ('form_controller', 'silent'): Row(
        'form_controller',
        'silent',
        'none',
        'none',
    ),
    ('run_record', 'repeated_request'): Row(
        'run_record',
        'repeated_request',
        'change the move: repair with the previous realization excluded, else hand back',
        'repair, hand_back',
    ),
    ('admission', 'admitted'): Row(
        'admission',
        'admitted',
        'delivered',
        'report.py',
    ),
    ('admission', 'withheld'): Row(
        'admission',
        'withheld',
        'hand back with the reason',
        'hand_back',
    ),
}


def row(source: str, code: str) -> Row:
    """The row for (source, code). KeyError naming the pair when absent; there is no default."""
    try:
        return TABLE[(source, code)]
    except KeyError:
        raise KeyError(f"no code row for source={source!r} code={code!r}") from None


def codes_of(source: str) -> tuple[str, ...]:
    """That source's codes, in table order. KeyError when the source is unknown."""
    if source not in SOURCES:
        raise KeyError(f"unknown code source {source!r}")
    return tuple(code for (src, code) in TABLE if src == source)


def is_code(source: str, code: str) -> bool:
    """True when (source, code) is a row of the table."""
    return (source, code) in TABLE
