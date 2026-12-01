"""Adjudicate a disputed prose-project premise independently of its predictions.

The first generated design supplies a comparison reference. It is not the
source of an obligation that another independently reviewed reading disputes.
A source choice has a cited original span, scope and exact comparison basis.
"""

import json

from . import contract, local_calls, model as transport, premises, project_review, repair, state_proposal

OPERATION = 'project_source_dispute_review'
POLICY = 'project_source_dispute/1'
OPEN = 'project:source_dispute_open'
BINDING = 'project:source_dispute_binding'


def _nodes(unit):
    return {node['function']: (name, node) for name, kind, node, _ in contract.elements(unit) if kind == 'function'}


def person_confirmed(unit, function):
    _, node = _nodes(unit)[function]
    identity = (node['premises'].get('confirmation') or {}).get('confirmer')
    return contract._identity_ok(identity) and identity['kind'] == 'person'


def _identities(unit, translation):
    seats = [call['identity'] for call in translation.get('calls', ()) if isinstance(call.get('identity'), dict)]
    for _, node in _nodes(unit).values():
        assertions = node['premises']
        for seat in (assertions.get('authored'), (assertions.get('confirmation') or {}).get('confirmer')):
            if contract._identity_ok(seat):
                seats.append(seat)
    return seats


def _reading(unit, name, affected):
    nodes = _nodes(unit)
    return {
        key: {'description': nodes[key][1]['doc']['prose'], **_claims(nodes[key][1])}
        for key in (name, *affected) if key in nodes
    }


def _claims(node):
    authored = node['premises']
    return {'inputs': authored['inputs'], 'domain': node.get('domain'),
            'rules': authored.get('rules', []), 'relations': authored.get('relations', [])}


def _preserves(parent, current, entry, retired):
    """The admitted candidate must keep all earlier executable premises outside the one signed retirement."""
    old, new = _nodes(parent), _nodes(current)
    for name, (_, node) in old.items():
        if name not in new:
            return False
        before, after = _claims(node), _claims(new[name][1])
        if repair.candidate_key([before['inputs'], before['domain']]) != repair.candidate_key([after['inputs'], after['domain']]):
            return False
        for kind in ('rules', 'relations'):
            held = [row for row in before[kind] if name != entry or row['id'] not in retired]
            current_keys = {repair.candidate_key(row) for row in after[kind]}
            if any(repair.candidate_key(row) not in current_keys for row in held):
                return False
    return True


def _question(brief, parent, current, translation, comparison):
    witness = comparison['witness']
    entry = translation['cli']['function']
    if person_confirmed(parent['unit'], entry):
        return None, None, None
    # Only cite literal original passages, not prose from either model translation.
    reading = translation['source_reading']
    rows = [row['source'] for row in reading['residuals']]
    rows.extend(row['source'] for row in reading['facts'] if row['field'] in {'error_text', 'error_exit'})
    sources = {f'S{index}': row for index, row in enumerate(rows, 1)
               if brief[row['start']:row['end']] == row['text']}
    affected = [row['function'] for row in comparison['callers'] if row['status'] in {'changed', 'new', 'removed'} and row['function'] != entry]
    request = {
        'protocol': POLICY, 'function': entry, 'distinguishing_input': witness['call'],
        'instructions': ('Identify which reading of the public obligation follows from the original source at this input. '
                         'Choose one reading and cite the requirement. The readings are proposals; earlier review and '
                         'runtime results carry no authority here. If neither reading is licensed or the original leaves '
                         'a choice open, choose open. Choose candidate only if its reading replaces the exact derived premise, '
                         'rather than disagreeing on just this input. Preserve all other obligations.'),
        'original_source': sources,
        'disputed_parent_premise': {'ids': witness['judgment']['by'], 'clause': witness['judgment']['clause']},
        'readings': {'parent': {'contract': comparison['parent'], 'claims': _reading(parent['unit'], entry, affected)},
                     'candidate': {'contract': comparison['candidate'], 'claims': _reading(current, entry, affected)}},
    }
    form = {'anyOf': [state_proposal._object({'choice': {'enum': ['open']}, 'reason': state_proposal._TEXT})]}
    if sources:
        citation = {'citation': {'enum': list(sources)}, 'reason': state_proposal._TEXT}
        form['anyOf'].append(state_proposal._object({'choice': {'enum': ['parent']}, **citation}))
        if len(witness['judgment']['by']) == 1:
            form['anyOf'].append(state_proposal._object({'choice': {'enum': ['candidate']}, **citation,
                                                       'replaces': {'enum': witness['judgment']['by']}}))
    return request, form, sources


def _judge(brief, parent, current, translation, comparison, call):
    request, form, sources = _question(brief, parent, current, translation, comparison)
    protected = comparison['witness']['judgment']['by']
    basis = {'policy': POLICY, 'parent': comparison['parent'], 'candidate': comparison['candidate'],
             'point': comparison['witness']['call'], 'premises': protected}
    if request is None:
        return {**basis, 'code': BINDING, 'choice': 'parent', 'standing': 'person_confirmed'}
    if call is not None and call.get('outcome') == 'admitted':
        value = call['value']
        authors = [*_identities(parent['unit'], parent.get('translation', {})), *_identities(current, translation)]
        if (repair.candidate_key(project_review.recorded_prompt(call)) == repair.candidate_key(request)
                and local_calls.matches(value, form) and all(
                premises.independence(other, call['identity']) == 'known' for other in authors)):
            choice = value['choice']
            if choice == 'open':
                return {**basis, 'code': OPEN, 'choice': choice, 'standing': 'source_review', 'question': request,
                        'identity': call['identity'], 'reason': value['reason']}
            if value.get('citation') in sources:
                if choice == 'candidate' and (protected != [value.get('replaces')]
                                               or not _preserves(parent['unit'], current, request['function'], protected)):
                    return {**basis, 'code': OPEN, 'choice': choice, 'standing': 'scope_unresolved', 'question': request,
                            'identity': call['identity'], 'citation': sources[value['citation']], 'reason': value['reason']}
                return {**basis, 'code': BINDING, 'choice': choice, 'standing': 'source_review',
                        'identity': call['identity'], 'citation': sources[value['citation']], 'reason': value['reason']}
    return {**basis, 'code': OPEN, 'choice': 'open', 'standing': 'source_review_unavailable', 'question': request}


def seat(brief, parent, current, translation, comparison, model, chat):
    request, form, _ = _question(brief, parent, current, translation, comparison)
    if request is None:
        call = None
    else:
        try:
            call = {'operation': OPERATION, **local_calls.ask(model, json.dumps(request, ensure_ascii=False), form, OPERATION, chat=chat)}
        except (transport.TransportError, OSError, TimeoutError, TypeError, ValueError) as error:
            call = {'operation': OPERATION, 'outcome': 'error', 'reason': str(error)}
    return {'call': call, 'authority': _judge(brief, parent, current, translation, comparison, call)}


def restore(brief, parent, current, translation, comparison, receipt):
    verified = _judge(brief, parent, current, translation, comparison, receipt['call'])
    return repair.candidate_key(receipt['authority']) == repair.candidate_key(verified)
