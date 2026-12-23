"""The one code table of Uroboros (docs/BUILD_SPEC.md, The code table).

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
    'brief',
    'checker',
    'solver',
    'operator_generator',
    'separator_planner',
    'writer',
    'compiler',
    'observer',
    'budget_measurement',
    'taste_bank',
    'form_controller',
    'run_record',
    'admission',
    'sign',
    'frame_default',
    'example_compiler',
    'example_check',
)
TABLE: dict[tuple[str, str], Row] = {
    ('brief', 'stated'): Row(
        'brief',
        'stated',
        'the site is settled; its rivals are refuted by authority',
        'structure resolver',
    ),
    ('brief', 'open'): Row(
        'brief',
        'open',
        'the site is open; its rivals go to the person',
        'ask',
    ),
    ('brief', 'conflict'): Row(
        'brief',
        'conflict',
        'resolve the conflict with the person',
        'ask',
    ),
    ('checker', 'admitted'): Row(
        'checker',
        'admitted',
        'the proposal joins the neighborhood as a candidate',
        'reading_proposals.py',
    ),
    ('checker', 'syntax'): Row(
        'checker',
        'syntax',
        'no candidate is added from this entry',
        'reading_proposals.py',
    ),
    ('checker', 'undeclared_call'): Row(
        'checker',
        'undeclared_call',
        'no candidate is added from this entry',
        'reading_proposals.py',
    ),
    ('checker', 'unsupported_form'): Row(
        'checker',
        'unsupported_form',
        'no candidate is added from this entry',
        'reading_proposals.py',
    ),
    ('checker', 'unlifted'): Row(
        'checker',
        'unlifted',
        'no candidate is added from this entry',
        'reading_proposals.py',
    ),
    ('checker', 'type_mismatch'): Row(
        'checker',
        'type_mismatch',
        'no candidate is added from this entry',
        'reading_proposals.py',
    ),
    ('solver', 'entailed'): Row(
        'solver',
        'entailed',
        'use the consequence to settle rivals',
        'structure resolver',
    ),
    ('solver', 'refuted'): Row(
        'solver',
        'refuted',
        'use the consequence to settle rivals',
        'structure resolver',
    ),
    ('solver', 'undetermined'): Row(
        'solver',
        'undetermined',
        'the site is open; ask',
        'ask',
    ),
    ('solver', 'inconsistent'): Row(
        'solver',
        'inconsistent',
        'fix the premise set with the person',
        'ask',
    ),
    ('solver', 'out_of_scope'): Row(
        'solver',
        'out_of_scope',
        'the obligation is not asked in this context',
        'rival state out_of_scope',
    ),
    ('solver', 'bounded'): Row(
        'solver',
        'bounded',
        'the item stays open and is never treated as settled; carried as a named residual',
        'report.py, deliver, hand_back',
    ),
    ('solver', 'unsupported_query'): Row(
        'solver',
        'unsupported_query',
        're-propose the span; if unsupported again, a named residual',
        'read, report.py',
    ),
    ('operator_generator', 'generated'): Row(
        'operator_generator',
        'generated',
        'separate the rival',
        'separator planner',
    ),
    ('operator_generator', 'inapplicable'): Row(
        'operator_generator',
        'inapplicable',
        'no rival; recorded for coverage',
        'report.py',
    ),
    ('operator_generator', 'unsupported'): Row(
        'operator_generator',
        'unsupported',
        'a named residual',
        'report.py',
    ),
    ('operator_generator', 'bounded'): Row(
        'operator_generator',
        'bounded',
        'a named residual',
        'report.py',
    ),
    ('separator_planner', 'separating'): Row(
        'separator_planner',
        'separating',
        'a test at a settled site, a question at an open site',
        'construct, ask',
    ),
    ('separator_planner', 'agreeing'): Row(
        'separator_planner',
        'agreeing',
        'the rival is equivalent; out',
        'rival state equivalent',
    ),
    ('separator_planner', 'no_probe'): Row(
        'separator_planner',
        'no_probe',
        'no probe exists',
        'rival state no_separator',
    ),
    ('separator_planner', 'bounded'): Row(
        'separator_planner',
        'bounded',
        'report σ as a bound; the item stays open and is carried as a named residual',
        'report.py, deliver, hand_back',
    ),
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
    ('observer', 'passed'): Row(
        'observer',
        'passed',
        'compare with the incumbent',
        'transition comparator',
    ),
    ('observer', 'contradicted'): Row(
        'observer',
        'contradicted',
        "the observer reports only what happened; the controller matches the outcome to a rival, using the planner's predictions",
        'next_move',
    ),
    ('observer', 'unreached'): Row(
        'observer',
        'unreached',
        'repair the prerequisite',
        'repair_prerequisite',
    ),
    ('observer', 'prerequisite_failed'): Row(
        'observer',
        'prerequisite_failed',
        'repair the prerequisite',
        'repair_prerequisite',
    ),
    ('observer', 'unavailable'): Row(
        'observer',
        'unavailable',
        'fix the instrument',
        'remeasure',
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
    ('sign', 'positive'): Row(
        'sign',
        'positive',
        'the premise pins one outcome at this input: a test',
        'partition',
    ),
    ('sign', 'negative'): Row(
        'sign',
        'negative',
        'the premise cuts outcomes at this input: a test of the fence',
        'partition',
    ),
    ('sign', 'silent'): Row(
        'sign',
        'silent',
        'the premise says nothing at this input',
        'partition',
    ),
    ('frame_default', 'standing'): Row(
        'frame_default',
        'standing',
        'the default holds for this method and role: it is a premise, interpolated, never known; the report names it with what checked it',
        'report.py',
    ),
    ('frame_default', 'suspended'): Row(
        'frame_default',
        'suspended',
        'a known premise, an answer or an example contradicts it: it is suspended with its defeaters and reported; the roles it covered are open and a question is asked where a rival differs',
        'ask, report.py',
    ),
    ('frame_default', 'delivered_on_defaults'): Row(
        'frame_default',
        'delivered_on_defaults',
        "the candidate passed every strict check and rests on the defaults the report names: exit 0, a recorded ending distinct from delivered; the report and the episode name each default (the lead's decision, 2026-12-08, after Communicating Determinism §4 and §5)",
        'cli.py, report.py, episode.py',
    ),
    ('example_compiler', 'compiled'): Row(
        'example_compiler',
        'compiled',
        'the example is a known obligation (a point obligation or a history); no model call',
        'state.py',
    ),
    ('example_compiler', 'syntax'): Row(
        'example_compiler',
        'syntax',
        'refuse to start, naming the line; the person revises the example',
        'cli.py',
    ),
    ('example_compiler', 'undeclared_call'): Row(
        'example_compiler',
        'undeclared_call',
        'refuse to start, naming the line',
        'cli.py',
    ),
    ('example_compiler', 'type_mismatch'): Row(
        'example_compiler',
        'type_mismatch',
        'refuse to start, naming the line',
        'cli.py',
    ),
    ('example_compiler', 'contradiction'): Row(
        'example_compiler',
        'contradiction',
        "refuse to start, naming both examples' lines",
        'cli.py',
    ),
    ('example_check', 'consistent'): Row(
        'example_check',
        'consistent',
        'the candidate stands',
        'confirm.py',
    ),
    ('example_check', 'contradicts_example'): Row(
        'example_check',
        'contradicts_example',
        "the candidate is removed, cause: the example's lines",
        'read',
    ),
    ('example_check', 'bounded'): Row(
        'example_check',
        'bounded',
        'the candidate is not removed and the site is bounded',
        'read',
    ),
    ('example_check', 'unsupported_query'): Row(
        'example_check',
        'unsupported_query',
        'the candidate is not removed and the site is bounded',
        'read',
    ),
    ('example_check', 'not_decidable'): Row(
        'example_check',
        'not_decidable',
        'the candidate stands; a named residual',
        'confirm.py',
    ),
    ('example_check', 'defeats_default'): Row(
        'example_check',
        'defeats_default',
        'the candidate stands; the default is suspended and reported',
        'confirm.py, report.py',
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
