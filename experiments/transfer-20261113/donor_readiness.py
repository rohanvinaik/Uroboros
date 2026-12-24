"""Pure availability gate for this three-family matched transfer experiment.

``assess(families, memories, recipients) -> dict`` takes existing manifest family
declarations, ``{family: {relevant: ledger, sham: ledger}}`` and six recipient
contract objects keyed by their declared function names. Each family declares
``donor``, ``sham_donor`` and two distinct ``recipients``; six recipient names
must be unique across the three families. The recipient contracts may be proposed
or confirmed. Input objects are never mutated.

Readiness requires exactly three valid, distinct rules and input points in each
arm, each rule naming that arm's declared donor function, and exactly three
distinct ``learning.points`` calls in each recipient/arm mapping. Source ledgers
are checked through production ``learning.validate``. Missing, malformed, empty,
partial, excessive, duplicate and unmapped inputs remain distinct named
residuals; an unavailable measurement has null counts, never manufactured zero.

The result is ``{status: ready|unready, code: donor_readiness:<status>, scope,
requirements, families, residuals}``. Per-family measurements contain ``arms``
(rule_count, distinct_points, rule_ids) and ``recipients`` (per-arm calls and
distinct_calls). Each residual has a named code and the affected family, arm or
recipient where known. No input ledger or contract is copied into the result.

This establishes ledger availability and COARSE FRAME MAPPING only. It does not
execute donor or recipient code, rejudge behavior, establish recipient-domain
coverage, or require donor admission: a failed donor can supply valid rules.
The I/O owner must separately verify immutable seed bytes and source identities
before using this result. No model, observer, filesystem or network work occurs.
"""

from __future__ import annotations

import ast

from uroboros.harness import contract, learning
from uroboros.harness.repair import candidate_key

ARMS = ('relevant', 'sham')
REQUIRED = 3
SCOPE = 'validated_source_ledgers_and_coarse_recipient_frame_mapping'


def _residual(code, **where):
    return {'code': 'donor_readiness:' + code, **where}


def _result(measured, residuals):
    status = 'unready' if residuals else 'ready'
    return {'status': status, 'code': 'donor_readiness:' + status, 'scope': SCOPE,
            'requirements': {'families': 3, 'recipients': 6, 'rules_per_arm': REQUIRED,
                             'calls_per_recipient_arm': REQUIRED},
            'families': measured, 'residuals': residuals}


def _declarations(families):
    try:
        candidate_key(families)
    except (ValueError, TypeError, RecursionError):
        return None, [_residual('families_invalid')]
    if not isinstance(families, dict) or len(families) != 3:
        return None, [_residual('families_invalid')]
    names = []
    for family, declaration in families.items():
        if not isinstance(family, str) or not family or not isinstance(declaration, dict):
            return None, [_residual('family_invalid', family=family)]
        donors = [declaration.get('donor'), declaration.get('sham_donor')]
        recipients = declaration.get('recipients')
        if (any(not isinstance(name, str) or not name.isidentifier() for name in donors)
                or not isinstance(recipients, list) or len(recipients) != 2
                or any(not isinstance(name, str) or not name.isidentifier() for name in recipients)):
            return None, [_residual('family_invalid', family=family)]
        names.extend(recipients)
    if len(set(names)) != 6:
        return None, [_residual('recipients_duplicate')]
    return names, []


def _seed(memory, donor, family, arm):
    where = {'family': family, 'arm': arm}
    absent = {'rule_count': None, 'distinct_points': None, 'rule_ids': None}
    try:
        ledger = learning.validate(memory)
    except (ValueError, TypeError, RecursionError) as error:
        return None, absent, [_residual('seed_invalid', **where, detail=str(error))]
    rules = ledger['rules']
    points = {candidate_key({'frame': [{'kind': role['kind'], 'type': role['type']} for role in rule['frame']],
                             'point': rule['point']}) for rule in rules}
    measured = {'rule_count': len(rules), 'distinct_points': len(points), 'rule_ids': [rule['id'] for rule in rules]}
    residuals = []
    if len(rules) != REQUIRED:
        code = 'seed_empty' if not rules else 'seed_partial' if len(rules) < REQUIRED else 'seed_excess'
        residuals.append(_residual(code, **where, count=len(rules), required=REQUIRED))
    if len(points) != len(rules):
        residuals.append(_residual('seed_points_duplicate', **where, count=len(points), rules=len(rules)))
    wrong = [rule['id'] for rule in rules if rule['source']['function'] != donor]
    if wrong:
        residuals.append(_residual('seed_donor_mismatch', **where, expected_donor=donor, rules=wrong))
    return ledger, measured, residuals


def _mapping(ledger, unit, name, family, arm):
    absent = {'calls': None, 'distinct_calls': None}
    if ledger is None:
        return absent, []
    try:
        calls = learning.points(ledger, unit, name)
        if not isinstance(calls, list) or any(not isinstance(call, str) for call in calls):
            raise ValueError('mapping_shape')
        trees = [ast.parse(call, mode='eval') for call in calls]
        if any(not isinstance(tree.body, ast.Call) or not isinstance(tree.body.func, ast.Name) or tree.body.func.id != name for tree in trees):
            raise ValueError('mapping_target')
        distinct = {ast.dump(tree, include_attributes=False) for tree in trees}
    except (ValueError, TypeError, SyntaxError, RecursionError) as error:
        return absent, [_residual('mapping_invalid', family=family, recipient=name, arm=arm, detail=str(error))]
    measured = {'calls': list(calls), 'distinct_calls': len(distinct)}
    residuals = []
    if len(distinct) != len(calls):
        residuals.append(_residual('mapped_calls_duplicate', family=family, recipient=name, arm=arm))
    if len(distinct) != REQUIRED:
        code = 'recipient_unmapped' if not distinct else 'recipient_partial' if len(distinct) < REQUIRED else 'recipient_excess'
        residuals.append(_residual(code, family=family, recipient=name, arm=arm, count=len(distinct), required=REQUIRED))
    return measured, residuals


def assess(families, memories, recipients):
    """Measure only validated rule availability and frame mappings; return every identified residual."""
    names, residuals = _declarations(families)
    if names is None:
        return _result({}, residuals)
    for value, code in [(memories, 'memories_invalid'), (recipients, 'recipients_invalid')]:
        try:
            candidate_key(value)
        except (ValueError, TypeError, RecursionError):
            residuals.append(_residual(code))
        else:
            if not isinstance(value, dict):
                residuals.append(_residual(code))
    if residuals:
        return _result({}, residuals)
    for family in sorted(set(memories) - set(families)):
        residuals.append(_residual('memory_family_undeclared', family=family))
    for name in sorted(set(recipients) - set(names)):
        residuals.append(_residual('recipient_undeclared', recipient=name))
    measured = {}
    for family, declaration in families.items():
        record = {'arms': {}, 'recipients': {}}
        measured[family] = record
        supplied = memories.get(family)
        ledgers = dict.fromkeys(ARMS)
        if family not in memories:
            residuals.append(_residual('seed_family_missing', family=family))
        elif not isinstance(supplied, dict):
            residuals.append(_residual('seed_family_invalid', family=family))
        else:
            for arm in sorted(set(supplied) - set(ARMS)):
                residuals.append(_residual('seed_arm_undeclared', family=family, arm=arm))
        for arm in ARMS:
            record['arms'][arm] = {'rule_count': None, 'distinct_points': None, 'rule_ids': None}
            if not isinstance(supplied, dict):
                continue
            if arm not in supplied:
                residuals.append(_residual('seed_missing', family=family, arm=arm))
                continue
            donor = declaration['donor' if arm == 'relevant' else 'sham_donor']
            ledgers[arm], counts, findings = _seed(supplied[arm], donor, family, arm)
            record['arms'][arm] = counts
            residuals.extend(findings)
        for name in declaration['recipients']:
            record['recipients'][name] = {arm: {'calls': None, 'distinct_calls': None} for arm in ARMS}
            if name not in recipients:
                residuals.append(_residual('recipient_missing', family=family, recipient=name))
                continue
            verdict = contract.contract_verdict(recipients[name])
            if verdict != 'ok':
                residuals.append(_residual('recipient_invalid', family=family, recipient=name, detail=verdict))
                continue
            for arm in ARMS:
                mapping, findings = _mapping(ledgers[arm], recipients[name], name, family, arm)
                record['recipients'][name][arm] = mapping
                residuals.extend(findings)
    return _result(measured, residuals)
