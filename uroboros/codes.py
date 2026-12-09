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
    'reader',
    'checker',
    'gse_reader',
    'reviewer',
    'solver',
    'operator_generator',
    'separator_planner',
    'rival_state',
    'resolvers',
    'form_planner',
    'writer',
    'compiler',
    'observer',
    'budget_measurement',
    'taste_bank',
    'form_controller',
    'comparator',
    'run_record',
    'controller',
    'admission',
    'sign',
    'partition',
    'frame_default',
    'closure',
    'example_compiler',
    'example_check',
    'code_reader',
    'clauses',
    'confirmer',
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
    ('reader', 'proposed'): Row(
        'reader',
        'proposed',
        'check the proposal',
        'checker.py',
    ),
    ('reader', 'abstained'): Row(
        'reader',
        'abstained',
        'check the abstention',
        'review.py',
    ),
    ('checker', 'admitted'): Row(
        'checker',
        'admitted',
        'review the proposal against its span',
        'review.py',
    ),
    ('checker', 'syntax'): Row(
        'checker',
        'syntax',
        're-propose for the span',
        'read',
    ),
    ('checker', 'undeclared_call'): Row(
        'checker',
        'undeclared_call',
        're-propose for the span',
        'read',
    ),
    ('checker', 'unsupported_form'): Row(
        'checker',
        'unsupported_form',
        're-propose for the span',
        'read',
    ),
    ('checker', 'unlifted'): Row(
        'checker',
        'unlifted',
        're-propose for the span',
        'read',
    ),
    ('checker', 'type_mismatch'): Row(
        'checker',
        'type_mismatch',
        're-propose for the span',
        'read',
    ),
    ('gse_reader', 'structured'): Row(
        'gse_reader',
        'structured',
        "show a disagreement between GSE's structure and the proposal to the reviewer",
        'independent reviewer',
    ),
    ('gse_reader', 'unread'): Row(
        'gse_reader',
        'unread',
        'none: carries no evidence (the informational zero)',
        'none',
    ),
    ('gse_reader', 'partial'): Row(
        'gse_reader',
        'partial',
        'none: carries no evidence (the informational zero)',
        'none',
    ),
    ('reviewer', 'confirmed'): Row(
        'reviewer',
        'confirmed',
        "the obligation is confirmed by this check; with its unit's confirmation it becomes known, with the brief span as authority; it may be a premise",
        'solver',
    ),
    ('reviewer', 'dissent'): Row(
        'reviewer',
        'dissent',
        'the span is read again, one rung down',
        'read',
    ),
    ('reviewer', 'abstained'): Row(
        'reviewer',
        'abstained',
        "the proposal stays proposed, never a premise; the span's obligation is open intent",
        'ask',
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
    ('rival_state', 'refuted_by_authority'): Row(
        'rival_state',
        'refuted_by_authority',
        'the separating history is a test the writer must pass',
        'construct, repair',
    ),
    ('rival_state', 'open_question'): Row(
        'rival_state',
        'open_question',
        'ask the person',
        'ask',
    ),
    ('rival_state', 'observed'): Row(
        'rival_state',
        'observed',
        'compare with the incumbent',
        'transition comparator',
    ),
    ('rival_state', 'unreached'): Row(
        'rival_state',
        'unreached',
        'repair the prerequisite',
        'repair_prerequisite',
    ),
    ('rival_state', 'no_separator'): Row(
        'rival_state',
        'no_separator',
        'no history separates it: a named residual, carried by deliver and hand_back',
        'report.py',
    ),
    ('rival_state', 'equivalent'): Row(
        'rival_state',
        'equivalent',
        'out',
        'none: the rival is dropped from H*',
    ),
    ('rival_state', 'admissible'): Row(
        'rival_state',
        'admissible',
        'none: every realization of the rival satisfies the target at a settled site (DOF⁰, Negative Specification §4); reported apart from H*',
        'report.py',
    ),
    ('rival_state', 'out_of_scope'): Row(
        'rival_state',
        'out_of_scope',
        'no action in this unit; kept for the unit whose scope it is (L8)',
        'resolvers',
    ),
    ('rival_state', 'bounded'): Row(
        'rival_state',
        'bounded',
        'the item stays open and is never treated as settled; carried as a named residual',
        'report.py, deliver, hand_back',
    ),
    ('resolvers', 'settled_by_structure'): Row(
        'resolvers',
        'settled_by_structure',
        'counts in L',
        'report.py',
    ),
    ('resolvers', 'settled_by_teacher'): Row(
        'resolvers',
        'settled_by_teacher',
        'counts as answered in I_ext',
        'report.py',
    ),
    ('resolvers', 'pending_teacher'): Row(
        'resolvers',
        'pending_teacher',
        'ask the person',
        'ask',
    ),
    ('resolvers', 'corpus_unmeasured'): Row(
        'resolvers',
        'corpus_unmeasured',
        'L_ind is reported unmeasured',
        'report.py',
    ),
    ('form_planner', 'independent'): Row(
        'form_planner',
        'independent',
        'one slot per procedure, with seams where γ = 0',
        'construct',
    ),
    ('form_planner', 'entangled'): Row(
        'form_planner',
        'entangled',
        'one slot per procedure, with seams where γ = 0',
        'construct',
    ),
    ('form_planner', 'seam'): Row(
        'form_planner',
        'seam',
        'one slot per procedure, with seams where γ = 0',
        'construct',
    ),
    ('form_planner', 'no_structure'): Row(
        'form_planner',
        'no_structure',
        'one slot per declared callable',
        'construct',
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
    ('comparator', 'gained'): Row(
        'comparator',
        'gained',
        'progress',
        'budget.py',
    ),
    ('comparator', 'preserved'): Row(
        'comparator',
        'preserved',
        'the obligation is in the protected set; the reason is written',
        'transition.py',
    ),
    ('comparator', 'lost'): Row(
        'comparator',
        'lost',
        'if it also gained, isolate; otherwise reject the candidate, keep the incumbent, and repair with that realization excluded; hand back if nothing new can be excluded',
        'isolate, repair, hand_back',
    ),
    ('comparator', 'still_open'): Row(
        'comparator',
        'still_open',
        'continue with the next separator or repair',
        'next_move',
    ),
    ('comparator', 'rung_up'): Row(
        'comparator',
        'rung_up',
        'progress',
        'budget.py',
    ),
    ('comparator', 'same_rung'): Row(
        'comparator',
        'same_rung',
        'change approach: repair with the previous realization excluded',
        'repair',
    ),
    ('comparator', 'rung_down'): Row(
        'comparator',
        'rung_down',
        'reject the candidate, keep the incumbent, and repair with that realization excluded; hand back if nothing new can be excluded',
        'repair, hand_back',
    ),
    ('run_record', 'repeated_request'): Row(
        'run_record',
        'repeated_request',
        'change the move: repair with the previous realization excluded, else hand back',
        'repair, hand_back',
    ),
    ('controller', 'read'): Row(
        'controller',
        'read',
        "the span is read, or read again one rung down (the deterministic reader, else the 4B's clauses, else the 4B's formula proposal); the units that are due are confirmed",
        'gse_code.py, clauses.py, reader.py, confirm.py',
    ),
    ('controller', 'ask'): Row(
        'controller',
        'ask',
        'put the highest-κ question to the person',
        'questions.py',
    ),
    ('controller', 'construct'): Row(
        'controller',
        'construct',
        'issue the first request',
        'render_enforcement.py, render_request.py',
    ),
    ('controller', 'repair'): Row(
        'controller',
        'repair',
        'name the semantic step in the request',
        'render_enforcement.py, render_request.py',
    ),
    ('controller', 'repair_prerequisite'): Row(
        'controller',
        'repair_prerequisite',
        'repair the prerequisite',
        'render_enforcement.py, render_request.py',
    ),
    ('controller', 'reconstruct'): Row(
        'controller',
        'reconstruct',
        're-issue the slot with the refusal',
        'render_enforcement.py, render_request.py',
    ),
    ('controller', 'isolate'): Row(
        'controller',
        'isolate',
        'graft a subset of the changed bodies onto the incumbent',
        'graft.py',
    ),
    ('controller', 'remeasure'): Row(
        'controller',
        'remeasure',
        'fix the instrument',
        'the faulted instrument: observer.py or model_client.py',
    ),
    ('controller', 'form_move'): Row(
        'controller',
        'form_move',
        'carry out the gated move',
        'detective_adapter.py when Detective has a deterministic transform; render_enforcement.py, render_request.py when it has none',
    ),
    ('controller', 'deliver'): Row(
        'controller',
        'deliver',
        'admit the exact bytes, with named residuals',
        'admission.py',
    ),
    ('controller', 'hand_back'): Row(
        'controller',
        'hand_back',
        'return the result with its residuals',
        'report.py',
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
    ('partition', 'dof_plus'): Row(
        'partition',
        'dof_plus',
        'one outcome is allowed: a test pins it',
        'construct',
    ),
    ('partition', 'dof_minus'): Row(
        'partition',
        'dof_minus',
        'a proper subset is allowed: a test of the fence; the writer is free inside it',
        'construct',
    ),
    ('partition', 'open'): Row(
        'partition',
        'open',
        'an intent rival differs here: ask by κ',
        'ask',
    ),
    ('partition', 'dof_zero'): Row(
        'partition',
        'dof_zero',
        'every outcome is admissible: the writer chooses and the person is never asked',
        'report.py',
    ),
    ('partition', 'collision'): Row(
        'partition',
        'collision',
        'no outcome is allowed: a repair question, else hand back',
        'ask, hand_back',
    ),
    ('partition', 'bounded'): Row(
        'partition',
        'bounded',
        'the item stays open and is never treated as settled; carried as a named residual',
        'report.py, deliver, hand_back',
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
    ('closure', 'resolved'): Row(
        'closure',
        'resolved',
        'one survivor: the site is decided; its status is its weakest support, and a known or interpolated one is a premise',
        'state.py, the solver',
    ),
    ('closure', 'ask'): Row(
        'closure',
        'ask',
        'several survivors that a probe separates: put the highest-κ question to the person, the survivors as peers; the answer is a strict premise',
        'questions.py, ask',
    ),
    ('closure', 'certified_none'): Row(
        'closure',
        'certified_none',
        "no survivor: a named conflict with the causes that removed each candidate; where its causes are a reading and an example, the reading is admitted and Phase 2S's collision repair asks; else hand back naming it",
        'reading_conflict.py, ask, hand_back',
    ),
    ('closure', 'abstain'): Row(
        'closure',
        'abstain',
        "several survivors no probe separates (no_separator): the survivors are a named residual; the writer's DOF⁰ where every survivor agrees",
        'report.py, deliver, hand_back',
    ),
    ('closure', 'silent'): Row(
        'closure',
        'silent',
        "nothing was read and nothing was ruled out: the 4B's clauses and formula proposal are asked for candidates; if none survives, the person is asked to restate",
        'reading_proposals.py, ask',
    ),
    ('closure', 'proposed_only'): Row(
        'closure',
        'proposed_only',
        'a lone survivor that only the 4B proposed ("stated by the 4B only"): it stays proposed, never a premise; the person is asked one yes-or-no question, and a yes is an answer premise that makes it known',
        'questions.py, ask',
    ),
    ('closure', 'bounded'): Row(
        'closure',
        'bounded',
        'the neighborhood was cut by the ceiling: not settled, never treated as resolved; carried as a named residual',
        'report.py, deliver, hand_back',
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
        "the reading allows the example's outcome (or the readings are inconsistent among themselves: Phase 2S's collision); go on to confirmation",
        'confirm.py',
    ),
    ('example_check', 'contradicts_example'): Row(
        'example_check',
        'contradicts_example',
        "refuse the reading, naming the example's lines; the spans that decide it go down the ladder",
        'read',
    ),
    ('example_check', 'bounded'): Row(
        'example_check',
        'bounded',
        'the check was cut by the ceiling: not settled, so the unit is not confirmed on this pass; the readings stay proposed, a named residual, and the pass counts against the reading budget',
        'read',
    ),
    ('example_check', 'unsupported_query'): Row(
        'example_check',
        'unsupported_query',
        "the solver could not take the example's outcome as a query: handled as bounded",
        'read',
    ),
    ('example_check', 'not_decidable'): Row(
        'example_check',
        'not_decidable',
        "the reading cannot be decided from the example's public calls (it reads a state role or an event): a named residual of the check, not consistent, and it does not block confirmation; the confirmer and the observer judge it",
        'confirm.py',
    ),
    ('example_check', 'defeats_default'): Row(
        'example_check',
        'defeats_default',
        'the example contradicts the readings only through a frame default: the default is suspended and reported, the reading stands',
        'confirm.py, report.py',
    ),
    ('code_reader', 'read'): Row(
        'code_reader',
        'read',
        "the obligations are proposed, each with its clause; the unit's confirmer judges them",
        'confirm.py',
    ),
    ('code_reader', 'non_bearing'): Row(
        'code_reader',
        'non_bearing',
        'the span states no requirement the reader sees: check the abstention',
        'review.py',
    ),
    ('code_reader', 'refused'): Row(
        'code_reader',
        'refused',
        'the 4B restates the span as clauses',
        'clauses.py',
    ),
    ('clauses', 'proposed'): Row(
        'clauses',
        'proposed',
        'each clause goes through the deterministic reader',
        'gse_code.py',
    ),
    ('clauses', 'abstained'): Row(
        'clauses',
        'abstained',
        'check the abstention',
        'review.py',
    ),
    ('clauses', 'unattested'): Row(
        'clauses',
        'unattested',
        're-propose for the span: a clause cites words the span does not hold',
        'read',
    ),
    ('clauses', 'skipped'): Row(
        'clauses',
        'skipped',
        'the span goes to the formula rung; the detail names why (no callable to read the clauses for)',
        'read',
    ),
    ('confirmer', 'confirmed'): Row(
        'confirmer',
        'confirmed',
        "the unit's proposed obligations become known",
        'solver',
    ),
    ('confirmer', 'abstained'): Row(
        'confirmer',
        'abstained',
        'the obligations stay proposed; open intent',
        'ask',
    ),
    ('confirmer', 'unattested'): Row(
        'confirmer',
        'unattested',
        'the dissent is not acted on; confirm again, within the reading budget',
        'read',
    ),
    ('confirmer', 'addition'): Row(
        'confirmer',
        'addition',
        'the spans of the quoted restatement lines are read again, one rung down',
        'read',
    ),
    ('confirmer', 'omission'): Row(
        'confirmer',
        'omission',
        'the spans that hold the quoted brief words are read again, one rung down',
        'read',
    ),
    ('confirmer', 'contradiction'): Row(
        'confirmer',
        'contradiction',
        'both sets of spans are read again, one rung down',
        'read',
    ),
    ('confirmer', 'decided_but_open'): Row(
        'confirmer',
        'decided_but_open',
        'the spans of the quoted restatement lines are read again, one rung down',
        'read',
    ),
    ('confirmer', 'open_but_decided'): Row(
        'confirmer',
        'open_but_decided',
        'the spans that hold the quoted brief words are read again, one rung down',
        'read',
    ),
    ('confirmer', 'carried'): Row(
        'confirmer',
        'carried',
        "none; the unit's other readings stand confirmed (a teacher's answer replaced one reading; the record names the source answer)",
        'state.py',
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
