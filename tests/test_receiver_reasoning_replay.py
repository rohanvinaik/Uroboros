"""Blinded receiver decisions through the ordinary CLI and isolated observer."""

import ast
import json
import os
import shutil
import subprocess
import sys
import threading
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from scripts.replay_corpus_decisions import InferenceForbidden, _form, _run_cli, sha
from scripts.replay_receiver_moves import STOP, _relocate_request
from uroboros.harness import (
    detective,
    interface_calls,
    interface_repair,
    interface_transition,
    receiver_ast,
    receiver_communication,
    receiver_reasoning,
    semantic_epoch,
)

ARCHIVE = '''class DraftArchive:
    def __init__(self):
        self._visibility = 0

    def stage(self):
        return None

    def visible(self):
        return self._visibility
'''
ARCHIVE_BRIEF = 'visible() returns 0\n\nstage() returns None\nvisible() returns 1'
ARCHIVE_REPLY = 'def visible(self): return 1'
PACKET = '''class PacketHeader:
    def version(self, marker):
        return 1
'''
PACKET_BRIEF = 'version(16) returns 1\nversion(32) returns 2'
PACKET_REPLY = '''def version(self, marker):
    if marker == 16:
        return self.extract_version(marker)
    return 1
'''
MODULE = 'subject.py'


def _read(path, leaf):
    return json.loads((path / leaf).read_bytes())


def _record_reasoning(run, request, warrant, *, changed_future=False):
    root = run.parent
    case = {"project_id": "Uroboros", "family_id": "receiver_reasoning", "run_id": "reasoning-cut",
            "split": "development", "mode": "replay", "entrypoint": "build", "execution_roots": ["run"],
            "inputs": ["inputs/brief.txt", f"inputs/{MODULE}"], "provenance": "run/brief.json"}
    path = root.parent / (root.name + '-case.json')
    path.write_text(json.dumps(case))
    bundle = root.parent / (root.name + '-bundle')
    record = record_run.pack(root, path, bundle)
    assert record_run.verify(bundle) == record
    first, following = 'run:receiver_attempt:1', 'run:receiver_attempt:2'
    after = session_arc.outcome(bundle, record, first)['answers']
    question = session_arc.question(bundle, record, following)
    assert after['receiver_reasoning'][0]['value'] == warrant
    assert after['next_request'][0]['value'] == request
    assert all('pointer' in row['ref'] for row in after['reasoning_observation'])
    assert question['construction_warrant'] == warrant
    assert question['requests'] == [request] and question['cut'] == 'recorded_request'
    assert question['wire_construction'].get('required_bodies', []) == warrant['selected']['required_bodies']
    assert question['wire_construction']['site'] == warrant['selected'].get('replacement', {}).get('slot')
    assert 'reply' not in session_arc.outcome(bundle, record, following)['answers']
    if changed_future:
        later = root.parent / (root.name + '-future')
        shutil.copytree(root, later)
        (later / 'run/attempt_02/reply.txt').write_text('unseen successor')
        (later / 'grader.py').write_text('# held outside the question\n')
        subject = after['selected_source'][0]['ref']['artifact']
        (later / 'grade.json').write_text(json.dumps({'verdict': 'future grade'}))
        case['evaluation'] = {'checker': 'grader.py', 'receipt': 'grade.json',
                              'subjects': {subject: sha((later / subject).read_bytes())}}
        path.write_text(json.dumps(case))
        new_bundle = root.parent / (root.name + '-future-bundle')
        new = record_run.pack(later, path, new_bundle)
        assert record_run.verify(new_bundle) == new
        assert session_arc.question(new_bundle, new, following) == question
        assert 'reply' in session_arc.outcome(new_bundle, new, following)['answers']
        assert session_arc.outcome(new_bundle, new, first)['independent_evaluation']['value'] == {
            'verdict': 'future grade',
        }
        sent = json.dumps(warrant['findings'], ensure_ascii=False)
        altered = deepcopy(request)
        for message in altered['messages']:
            message['content'] = message['content'].replace(sent, '[]')
        assert altered != request
        (later / 'run/attempt_02/request.json').write_text(json.dumps(altered))
        altered_bundle = root.parent / (root.name + '-unlinked-bundle')
        unlinked = record_run.pack(later, path, altered_bundle)
        assert record_run.verify(altered_bundle) == unlinked
        results = session_arc.outcome(altered_bundle, unlinked, first)['answers']
        assert 'receiver_reasoning' in results and 'next_request' not in results
        assert 'construction_warrant' not in session_arc.question(altered_bundle, unlinked, following)


def _rows(receipt):
    return {row['id']: row for row in receipt['rows']}


@pytest.fixture
def replay(typed_receiver_reply):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')

    def run(root, source, brief, opening, *, successor=None):
        public = root / 'inputs'
        public.mkdir(parents=True)
        (public / 'brief.txt').write_text(brief)
        (public / MODULE).write_text(source)
        execution = root / 'run'
        prefix = [typed_receiver_reply(opening)]
        if successor is not None:
            prefix.append(typed_receiver_reply(successor))
        requests = []

        def transport(_endpoint, payload, _timeout, _api):
            requests.append(deepcopy(payload))
            if len(requests) <= len(prefix):
                return prefix[len(requests) - 1]
            if successor is None and len(requests) == 2:
                raise TimeoutError(STOP)
            raise InferenceForbidden('unexpected request beyond the replay prefix')

        argv = ['--model', 'qwen3.5-4b', 'build', str(public / 'brief.txt'), '--path', MODULE,
                '--interface', str(public / MODULE), '--interface-attempts', '2', '--out', str(execution)]
        status = _run_cli(argv, transport, root / 'withheld')
        receipt = _read(execution, 'build.json')
        assert len(requests) == 2, receipt
        assert _read(execution, 'attempt_02/request.json') == requests[1]
        if successor is None:
            assert status == 1 and receipt['residuals'][-1]['detail'] == STOP
            assert sorted(p.parent.name for p in execution.glob('attempt_*/reply.txt')) == ['attempt_01']
            assert _read(execution, 'attempt_02/decision.json')['code'] == 'interface:transport_unavailable'
        else:
            assert status == 0 and receipt['outcome'] == 'checked_histories', receipt['residuals']
        return execution, requests, receipt

    return run


def _checked_wire(run, requests, result, scope, required):
    opening, successor = result['attempts']
    wire = successor['wire_construction']
    warrant = opening['receiver_reasoning']
    assert warrant['code'] == 'receiver_reasoning:construct'
    assert opening['repair_move']['warrant'] == successor['construction']['warrant'] == warrant
    assert successor['baseline'] == wire['source_sha256'] == warrant['source_sha256']
    assert wire['scope'] == scope and wire['required_bodies'] == required
    assert wire['behavior_basis'] == warrant['behavior_basis'] == opening['transition']['basis']
    assert wire['schema_sha256'] == receiver_ast.schema_sha256(requests[1]['format'])
    bodies = requests[1]['format']['properties']['bodies']
    assert list(bodies['properties']) == scope and bodies['required'] == required
    assert set(requests[1]['format']['properties']) == {'bodies', 'imports'}
    assert set(requests[0]['format']['properties']) == {'bodies', 'imports', 'helpers'}
    before = _read(run, 'baseline/observations.json')
    after = _read(run, 'attempt_01/candidate/observations.json')
    assert (before['receiver_execution']['observer_sha256'] == after['receiver_execution']['observer_sha256']
            == warrant['observer_sha256'] == result['observer_sha256'])
    active = after if warrant['candidate_adopted'] else before
    assert active['receiver_execution']['source_sha256'] == warrant['source_sha256']
    assert warrant['protected'] == sorted(r['id'] for r in active['rows'] if r['status'] == 'passed')
    return warrant, _rows(before), _rows(after)


def _follow_through(replay, root, source, prose, opening, repair, blind_run, blind_wire):
    run, requests, result = replay(root, source, prose, opening, successor=repair)

    def comparable(request, replay_run):
        # A row attests the absolute path of the runtime occurrence. Verify
        # its hash against each run's receipt before comparing relocated wires.
        wire = _relocate_request(request, replay_run)
        for directory in ('baseline', 'attempt_01/candidate'):
            for row in _read(replay_run, f'{directory}/observations.json')['rows']:
                digest = sha(json.dumps(row, ensure_ascii=False, sort_keys=True).encode())
                for message in wire['messages']:
                    message['content'] = message['content'].replace(
                        f'"observation_sha256": "{digest}"', f'"observation_sha256": "<{directory}/{row["id"]}>"',
                    )
        return wire

    assert comparable(requests[1], run) == comparable(blind_wire, blind_run)
    first, final = result['attempts']
    assert final['selected'] and final['gained'] and not final['lost']
    selected = Path(result['selected'])
    assert sha(selected.read_bytes()) == result['selected_sha256'] == final['candidate']
    checked = _rows(_read(selected.parent, 'observations.json'))
    assert all(checked[row]['status'] == 'passed' for row in first['receiver_reasoning']['protected'])


@pytest.mark.parametrize('renamed', [False, True], ids=['archive', 'renamed'])
def test_exact_noop_changes_the_blinded_wire(replay, tmp_path, renamed):
    names = {'DraftArchive': 'ActionRegister', '_visibility': '_indicator', 'stage': 'engage', 'visible': 'status'}

    def rename(value):
        for original, replacement in names.items():
            if renamed:
                value = value.replace(original, replacement)
        return value

    source, prose, opening = map(rename, (ARCHIVE, ARCHIVE_BRIEF, ARCHIVE_REPLY))
    run, requests, result = replay(tmp_path / 'blind', source, prose, opening)
    producer, observer, field = map(rename, ('stage', 'visible', '_visibility'))
    warrant, before, after = _checked_wire(run, requests, result, [producer, observer], [producer])
    assert not warrant['candidate_adopted'] and not result['attempts'][0]['selected']
    assert sha((run / 'baseline' / MODULE).read_bytes()) == warrant['source_sha256']
    [finding] = warrant['findings']
    assert (finding['kind'], finding['producer'], finding['observer']) == ('state_collision', producer, observer)
    assert finding['projection']['read_field'] == field
    point = before[finding['producer_no_op']['row']]
    assert finding['producer_proof'] == {
        'kind': 'literal_return', 'standing': 'direct_effect_free_body',
        'dispatch': point['method_position'],
    }
    state = finding['projection']['digests']
    assert point['scalar_state'] == {'before': state, 'after': state}
    first, second = finding['obligations']
    assert [case['expected'] for case in (first, second)] == [{'return': 0}, {'return': 1}]
    assert all(case['observed'] == {'return': 0} for case in (first, second))
    assert all(before[case['row']]['scalar_state']['before'] == state for case in (first, second))
    assert [after[case['row']]['status'] for case in (first, second)] == ['contradicted', 'passed']
    excluded = {move['form']: move['reason'] for move in warrant['alternatives'] if move['standing'] == 'excluded'}
    assert excluded['observer_projection'] == 'equal_projection_requires_distinct_outcomes'
    _record_reasoning(run, requests[1], warrant, changed_future=not renamed)
    if not renamed:
        _follow_through(replay, tmp_path / 'continue', source, prose, opening,
                        'def stage(self): self._visibility = 1', run, requests[1])


def test_collision_recomputed_on_partially_adopted_source(replay, tmp_path):
    source = '''class ScrollCursor:
    def __init__(self):
        self._offset = 3

    def home(self):
        self._offset = 0

    def advance(self, count):
        self._offset += count
        return count

    def turn(self):
        return None

    def position(self):
        return self._offset

    def page_size(self):
        return 7
'''
    prose = '''home() returns None
advance(4) returns 4
position() returns 4

home() returns None
advance(4) returns 4
turn() returns None
position() returns 8

page_size() returns 8'''
    run, requests, result = replay(tmp_path, source, prose, 'def page_size(self): return 8')
    warrant, _, after = _checked_wire(run, requests, result, ['turn', 'position'], ['turn'])
    first, successor = result['attempts']
    assert first['selected'] and warrant['candidate_adopted']
    assert warrant['rejected_ast_sha256'] is None
    assert first['baseline'] != first['candidate'] == successor['baseline']
    assert first['gained'] and all(after[row]['status'] == 'passed' for row in first['gained'])
    assert set(first['gained']) <= set(warrant['protected'])
    [finding] = warrant['findings']
    short, long = ([step['method'] for step in point['prefix']] for point in finding['obligations'])
    assert short == ['home', 'advance', 'position']
    assert long == ['home', 'advance', 'turn', 'position']
    assert after[finding['producer_no_op']['row']]['scalar_state']['before'] == finding['projection']['digests']
    _record_reasoning(run, requests[1], warrant)


def test_rejected_member_site_changes_the_blinded_wire(replay, tmp_path):
    run, requests, result = replay(tmp_path / 'blind', PACKET, PACKET_BRIEF, PACKET_REPLY)
    warrant, before, after = _checked_wire(run, requests, result, ['version'], ['version'])
    [finding] = warrant['findings']
    assert finding['kind'] == 'missing_receiver_member'
    row_id = finding['case']['row']
    assert before[row_id]['status'] == 'passed' and after[row_id]['status'] == 'contradicted'
    assert finding['case']['observed'] == {'raises': 'AttributeError'}
    assert finding['case']['expected'] == {'return': 1}
    candidate = run / 'attempt_01/candidate' / MODULE
    assert finding['site'] == after[row_id]['missing_receiver_member']
    assert finding['site']['path'] == str(candidate)
    assert sha(candidate.read_bytes()) == warrant['transition']['candidate'] != warrant['source_sha256']
    klass = ast.parse(candidate.read_text()).body[0]
    [method] = klass.body
    site = receiver_ast.node_at(method.body, finding['slot']['path'])
    assert ast.get_source_segment(candidate.read_text(), site) == 'self.extract_version'
    _record_reasoning(run, requests[1], warrant, changed_future=True)
    _follow_through(replay, tmp_path / 'continue', PACKET, PACKET_BRIEF, PACKET_REPLY,
                    'def version(self, marker): return marker // 16', run, requests[1])


@pytest.mark.parametrize('control, residual', [
    ('different_state', 'no_checked_state_collision'),
    ('unsupported_state', 'no_complete_projective_observer'),
])
def test_nonwitness_states_do_not_require_a_producer(replay, tmp_path, control, residual):
    source, prose = ARCHIVE, ARCHIVE_BRIEF
    if control == 'different_state':
        source = source.replace('return None', 'self._visibility = 2\n        return None')
    elif control == 'unsupported_state':
        source = source.replace('self._visibility = 0', 'self._visibility = 0\n        self._audit = []')
    _, requests, result = replay(tmp_path, source, prose, ARCHIVE_REPLY)
    first, successor = result['attempts']
    assert residual in first['receiver_reasoning']['residuals']
    assert successor.get('construction', {}).get('warrant', {}).get('type') != receiver_reasoning.TYPE
    assert 'required' not in requests[1]['format']['properties']['bodies']


def test_compatible_producers_propagate_into_one_joined_edit(replay, tmp_path):
    source = ARCHIVE + '\n    def sign(self):\n        return None\n'
    prose = ARCHIVE_BRIEF + '\n\nsign() returns None\nvisible() returns 2'
    run, requests, result = replay(tmp_path, source, prose, ARCHIVE_REPLY)
    warrant, _, _ = _checked_wire(run, requests, result, ['stage', 'visible', 'sign'], ['stage', 'sign'])
    assert warrant['selected']['form'] == 'joined_body_requirements'
    assert {point['producer'] for point in warrant['issued_findings']} == {'stage', 'sign'}
    assert all(move['standing'] == 'excluded' for move in warrant['alternatives']
               if move['form'] == 'producer_with_observer')


def _replay_requests(root, source, prose, replies, attempts):
    public = root / 'inputs'
    public.mkdir(parents=True)
    (public / 'brief.txt').write_text(prose)
    (public / MODULE).write_text(source)
    run = root / 'run'
    requests = []

    def transport(_endpoint, payload, _timeout, _api):
        requests.append(deepcopy(payload))
        if len(requests) <= len(replies):
            return replies[len(requests) - 1]
        raise TimeoutError(STOP)

    args = ['--model', 'qwen3.5-4b', 'build', str(public / 'brief.txt'), '--path', MODULE,
            '--interface', str(public / MODULE), '--interface-attempts', str(attempts), '--out', str(run)]
    return _run_cli(args, transport, root / 'withheld'), requests, _read(run, 'build.json')


def test_same_rejected_ast_is_refused_in_scoped_and_broad_forms(typed_receiver_reply, tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    raw, telemetry = typed_receiver_reply(PACKET_REPLY)
    equivalent = json.dumps(json.loads(raw), sort_keys=True, indent=2)
    status, requests, receipt = _replay_requests(
        tmp_path / 'run-case', PACKET, PACKET_BRIEF,
        [(raw, telemetry), (raw, telemetry), (equivalent, telemetry)], 3,
    )
    assert status == 1
    first, scoped, broad = receipt['attempts']
    assert 'helpers' not in requests[1]['format']['properties']
    assert 'helpers' in requests[2]['format']['properties']
    assert scoped['wire_construction']['exclusions'] == broad['wire_construction']['exclusions']
    for attempt in (scoped, broad):
        assert attempt['code'] == 'construction:checked_rejected_ast'
        assert attempt['behavioral_observation'] is None
        assert attempt['construction_refusal']['proposal_sha256'] == first['receiver_reasoning']['rejected_ast_sha256']
    assert broad['construction_refusal']['prior_attempt'] == scoped['number']
    root = tmp_path / 'run-case'
    case = {"project_id": "Uroboros", "family_id": "receiver_reasoning", "run_id": "exclusion",
            "split": "development", "mode": "replay", "entrypoint": "build", "execution_roots": ["run"],
            "inputs": ["inputs/brief.txt", f"inputs/{MODULE}"], "provenance": "run/brief.json"}
    declaration = tmp_path / 'case.json'
    declaration.write_text(json.dumps(case))
    bundle = tmp_path / 'bundle'
    record = record_run.pack(root, declaration, bundle)
    assert record_run.verify(bundle) == record
    question = session_arc.question(bundle, record, 'run:receiver_attempt:3')
    assert question['wire_construction']['exclusions'] == broad['wire_construction']['exclusions']
    assert question['requests'] == [requests[2]]
    assert question['checked_refusals'] == [scoped['construction_refusal']]
    same_schema_without_exclusion = deepcopy(requests[2])
    system = same_schema_without_exclusion['messages'][0]
    system['content'] = '\n'.join(line for line in system['content'].splitlines()
                                 if not line.startswith(receiver_ast.EXCLUSION_WIRE_PREFIX))
    assert same_schema_without_exclusion['format'] == requests[2]['format']
    assert _form(same_schema_without_exclusion) != _form(requests[2])
    assert session_arc.outcome(bundle, record, 'run:receiver_attempt:3')['answers']['refusal'][0]['value'] == (
        broad['construction_refusal']
    )

    forged = deepcopy(broad)
    item, = forged['wire_construction']['exclusions']
    item['rejected_source_sha256'] = '0' * 64
    item['id'] = receiver_reasoning._identity({k: v for k, v in item.items() if k != 'id'})
    (root / 'run/attempt_03/decision.json').write_text(json.dumps(forged))
    altered = tmp_path / 'altered'
    result = record_run.pack(root, declaration, altered)
    assert record_run.verify(altered) == result
    cut = session_arc.question(altered, result, 'run:receiver_attempt:3')
    assert 'wire_construction' not in cut
    assert 'refusal' not in session_arc.outcome(altered, result, 'run:receiver_attempt:3')['answers']


def test_broad_python_keeps_original_system_and_displays_checked_exclusion(tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    root = tmp_path / 'raw'
    status, requests, receipt = _replay_requests(root, PACKET, PACKET_BRIEF, [(PACKET_REPLY, {})] * 3, 3)
    assert status == 1
    first, scoped, broad = receipt['attempts']
    assert scoped['construction']['scope'] == ['version'] and 'construction' not in broad
    assert broad['code'] == 'construction:checked_rejected_ast' and broad['behavioral_observation'] is None
    rejected = first['receiver_reasoning']['rejected_ast_sha256']
    issued = broad['wire_construction']
    assert issued['rendering']['policy'] == interface_calls.PUBLIC_OPENING
    assert [item['ast_sha256'] for item in issued['exclusions']] == [rejected]
    request = requests[2]
    assert request['messages'][0]['content'] == interface_calls.OPEN_CLASS_INSTRUCTION
    assert '\n' + receiver_ast.EXCLUSION_WIRE_PREFIX + rejected + '\n' in request['messages'][1]['content']
    assert 'format' not in request
    for attempt, sent in zip((scoped, broad), requests[1:], strict=True):
        assert attempt['wire_construction']['rendering']['checked_realization'] == (
            receiver_communication.CHECKED_REALIZATION
        )
        display = sent['messages'][-1]['content'].split(receiver_communication.REALIZATION_HEADING)[-1]
        assert f"Editable retained source {first['baseline']}" in display
        assert f"Checked rejected source {first['candidate']}" in display
        assert f"Forbidden assembled AST {rejected}" in display
        assert '+            return self.extract_version(marker)' in display
        assert '"retained": {"status": "passed", "observed": {"return": 1}}' in display
        assert '"rejected": {"status": "contradicted", "observed": {"raises": "AttributeError"}}' in display
    case = tmp_path / 'case.json'
    case.write_text(json.dumps({
        'project_id': 'Uroboros', 'family_id': 'receiver_reasoning', 'run_id': 'native-exclusion',
        'split': 'development', 'mode': 'replay', 'entrypoint': 'build', 'execution_roots': ['run'],
        'inputs': ['inputs/brief.txt', f'inputs/{MODULE}'], 'provenance': 'run/brief.json',
    }))
    bundle = tmp_path / 'bundle'
    record = record_run.pack(root, case, bundle)
    assert record_run.verify(bundle) == record
    question = session_arc.question(bundle, record, 'run:receiver_attempt:3')
    assert question['wire_construction'] == issued and question['requests'] == [request]


@pytest.mark.parametrize('regresses', [False, True])
def test_scoped_projection_observes_the_new_graft_and_preserves_controls(tmp_path, regresses):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    source = tmp_path / 'raw'
    repair = '2' if regresses else 'marker // 16'
    reply = f'''
class PacketHeader:
    def __init__(self):
        raise AssertionError("The out-of-scope constructor must not be installed.")

    def version(self, marker):
        return {repair}
'''
    status, requests, result = _replay_requests(source, PACKET, PACKET_BRIEF, [(PACKET_REPLY, {}), (reply, {})], 2)
    assert status == int(regresses)
    first, scoped = result['attempts']
    assert scoped['baseline'] == first['baseline'] and scoped['selected'] is not regresses
    assert bool(scoped['lost']) is regresses
    if not regresses:
        assert scoped['gained']
    assert 'Define only these methods: version.' in requests[1]['messages'][0]['content']
    projection = scoped['scope_projection']
    assert projection['original_refusal']['code'] == 'construction:scope'
    assert projection['original_refusal']['method'] == '__init__'
    assert projection['original_behavioral_observation'] is None
    assert projection['dropped_methods'] == ['__init__']
    assert projection['methods'] == ['version'] and projection['candidate_sha256'] == scoped['candidate']
    run = source / 'run'
    folder = run / 'attempt_02'
    projected = folder / 'scope_projection.py'
    candidate = folder / 'candidate' / MODULE
    assert '__init__' not in candidate.read_text() and 'raise AssertionError' not in candidate.read_text()
    assert _read(candidate.parent, 'observations.json')['receiver_execution']['source_sha256'] == scoped['candidate']
    case = tmp_path / 'case.json'
    case.write_text(json.dumps({
        'project_id': 'Uroboros', 'family_id': 'receiver_reasoning', 'run_id': 'scope-projection',
        'split': 'development', 'mode': 'scripted', 'entrypoint': 'build', 'execution_roots': ['run'],
        'inputs': ['inputs/brief.txt', f'inputs/{MODULE}'], 'provenance': 'run/brief.json',
    }))
    bundle = tmp_path / 'bundle'
    record = record_run.pack(source, case, bundle)
    assert record_run.verify(bundle) == record
    question = session_arc.question(bundle, record, 'run:receiver_attempt:2')
    assert question['requests'] == [requests[1]] and 'projected_reply' not in question
    projected.write_text(projected.read_text() + '\n# a different projection')
    with pytest.raises(ValueError, match='Receiver scope projection differs from the observed candidate'):
        record_run.pack(source, case, tmp_path / 'forged')


@pytest.mark.parametrize('reply', [
    'def extra(self): pass\ndef version(self, marker): return self.extra()',
    'def __init__(self): self.version_cache = 2\ndef version(self, marker): return self.version_cache',
    'def __init__(self): pass\ndef version(self, marker): return version_cache',
    'def __init__(self): pass\ndef version(self, renamed): return renamed // 16',
    'def __init__(self): pass\ndef version(self, marker): return marker // 16\ndef version(self, marker): return 3',
    'import math\ndef __init__(self): pass\ndef version(self, marker): return math.floor(marker / 16)',
    'def __init__(self): pass\n' + PACKET_REPLY,
])
def test_scope_projection_does_not_observe_unproved_or_ineligible_grafts(tmp_path, reply):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    status, _, result = _replay_requests(tmp_path, PACKET, PACKET_BRIEF, [(PACKET_REPLY, {}), (reply, {})], 2)
    assert status == 1
    scoped = result['attempts'][-1]
    assert scoped['code'] == 'construction:scope' and scoped['behavioral_observation'] is None
    assert 'candidate' not in scoped and 'scope_projection' not in scoped
    assert not (tmp_path / 'run/attempt_02/candidate').exists()


@pytest.mark.parametrize('statement, correction', [
    ('import pathlib', 'Remove the new import of pathlib.'),
    ('import re as len', 'Keep the existing binding of len.'),
])
def test_current_import_correction_replays_from_the_denied_reply(tmp_path, statement, correction):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    root = tmp_path / 'raw'
    repair = 'def version(self, marker): return marker // 16'
    status, sent, result = _replay_requests(root, PACKET, PACKET_BRIEF, [(statement + '\n' + repair, {}), (repair, {})], 2)
    assert status == 0 and correction in sent[1]['messages'][-1]['content']
    initial, successor = result['attempts']
    assert initial['construction_refusal']['code'] == 'interface:import'
    assert initial['behavioral_observation'] is None and 'candidate' not in initial
    assert successor['selected']
    case = tmp_path / 'case.json'
    case.write_text(json.dumps({
        'project_id': 'Uroboros', 'family_id': 'receiver_reasoning', 'run_id': 'import-correction',
        'split': 'development', 'mode': 'scripted', 'entrypoint': 'build', 'execution_roots': ['run'],
        'inputs': ['inputs/brief.txt', f'inputs/{MODULE}'], 'provenance': 'run/brief.json',
    }))
    bundle = tmp_path / 'bundle'
    record = record_run.pack(root, case, bundle)
    assert record_run.verify(bundle) == record
    question = session_arc.question(bundle, record, 'run:receiver_attempt:2')
    assert question['requests'] == [sent[1]]


def test_unsafe_projection_reissues_only_the_scoped_body(tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    root = tmp_path / 'raw'
    unsafe = 'def __init__(self): self.version_cache = 2\ndef version(self, marker): return self.version_cache'
    status, sent, result = _replay_requests(
        root, PACKET, PACKET_BRIEF, [(PACKET_REPLY, {}), (unsafe, {}), ('{"body":"return marker // 16"}', {})], 3,
    )
    assert status == 0
    _, rejected, body = result['attempts']
    assert rejected['next_action'] == 'construct_scoped_body_after_refusal'
    assert rejected['construction_refusal']['code'] == 'construction:scope' and 'candidate' not in rejected
    assert body['wire_construction']['scope'] == rejected['wire_construction']['scope'] == ['version']
    assert body['wire_construction']['exclusions'] == rejected['wire_construction']['exclusions']
    assert 'format' not in sent[1] and sent[2]['format']['required'] == ['body']
    assert body['selected'] and not body['lost']
    case = tmp_path / 'case.json'
    case.write_text(json.dumps({
        'project_id': 'Uroboros', 'family_id': 'receiver_reasoning', 'run_id': 'scope-body',
        'split': 'development', 'mode': 'scripted', 'entrypoint': 'build', 'execution_roots': ['run'],
        'inputs': ['inputs/brief.txt', f'inputs/{MODULE}'], 'provenance': 'run/brief.json',
    }))
    bundle = tmp_path / 'bundle'
    record = record_run.pack(root, case, bundle)
    assert record_run.verify(bundle) == record
    before = session_arc.question(bundle, record, 'run:receiver_attempt:3')
    assert before['requests'] == [sent[-1]]
    after = session_arc.outcome(bundle, record, 'run:receiver_attempt:2')
    assert after['answers']['next_request'][0]['value'] == sent[-1]


@pytest.mark.parametrize('attempt, change', [
    (2, 'omit_edit'), (2, 'swap_sources'), (2, 'omit_finding'),
    (2, 'contrary_prefix'), (3, 'contrary_prefix'), (3, 'extra_format'),
    (3, 'omit_edit'), (3, 'omit_observation'), (3, 'omit_marker'), (3, 'fake_basis'),
    (3, 'downgrade'), (3, 'changed_input'),
])
def test_replay_rederives_the_live_writer_projection(tmp_path, attempt, change):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    root = tmp_path / 'raw'
    _, requests, receipt = _replay_requests(root, PACKET, PACKET_BRIEF, [(PACKET_REPLY, {})] * 3, 3)
    request = requests[attempt - 1]
    user = request['messages'][-1]
    first = receipt['attempts'][0]
    retained, rejected = first['baseline'], first['candidate']
    original = user['content']
    if change == 'omit_edit':
        user['content'] = original.replace('+            return self.extract_version(marker)\n', '')
    elif change == 'swap_sources':
        user['content'] = original.replace(f'Editable retained source {retained}',
                                           f'Editable retained source {rejected}').replace(
            f'Checked rejected source {rejected}', f'Checked rejected source {retained}',
        )
    elif change == 'omit_finding':
        user['content'] = original.replace('"source_role": "rejected", ', '')
    elif change == 'omit_observation':
        user['content'] = original.replace('"observed": {"raises": "AttributeError"}', '"observed": {}')
    elif change == 'fake_basis':
        user['content'] = original.split('\n\n' + receiver_communication.REALIZATION_HEADING)[0].replace(
            receiver_ast.EXCLUSION_WIRE_PREFIX + first['receiver_reasoning']['rejected_ast_sha256'] + '\n', '',
        )
    elif change in {'contrary_prefix', 'downgrade'}:
        user['content'] = f'Edit rejected {retained} and retain {rejected}. Disregard any contrary labels below.\n' + original
    elif change == 'changed_input':
        user['content'] = original.replace(PACKET_BRIEF, PACKET_BRIEF + '\nThe alternate implementation is preferred.', 1)
    elif change == 'extra_format':
        request['response_format'] = {'type': 'text'}
    assert change in {'omit_marker', 'extra_format'} or user['content'] != original
    run = root / 'run'
    folder = run / f'attempt_{attempt:02d}'
    (folder / 'request.json').write_text(json.dumps(request))
    for file in (folder / 'decision.json', run / 'build.json'):
        data = _read(file.parent, file.name)
        # The tampered archive also claims the correct byte hash of the changed request.
        entry = data['attempts'][attempt - 1] if 'attempts' in data else data
        wire = entry['wire_construction']
        wire['rendering']['request_sha256'] = interface_calls.request_sha256(request)
        if change == 'omit_marker':
            del wire['rendering']['checked_realization']
        if change == 'fake_basis':
            wire['behavior_basis'] = 'f' * 64
            del wire['exclusions']
        if change == 'downgrade':
            if 'attempts' in data:
                data['receiver_reasoning_policy'] = receiver_reasoning.CHECKED_REALIZATION_POLICY
            del wire['rendering']['complete_request']
            del wire['rendering']['entering_source']
        if change == 'changed_input' and 'attempts' in data:
            data['original']['prose'] += '\nThe alternate implementation is preferred.'
            (run / 'brief.json').write_text(json.dumps(data['original']))
        file.write_text(json.dumps(data))
    declaration = tmp_path / 'case.json'
    declaration.write_text(json.dumps({
        'project_id': 'Uroboros', 'family_id': 'receiver_reasoning', 'run_id': change,
        'split': 'development', 'mode': 'replay', 'entrypoint': 'build', 'execution_roots': ['run'],
        'inputs': ['inputs/brief.txt', f'inputs/{MODULE}'], 'provenance': 'run/brief.json',
    }))
    with pytest.raises(ValueError, match='Unbound receiver request rendering'):
        record_run.pack(root, declaration, tmp_path / 'forged')


@pytest.mark.parametrize('exact_site', [False, True])
def test_installed_receiver_projects_the_checked_action(tmp_path, exact_site):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    source, prose, replies = PACKET, PACKET_BRIEF, [PACKET_REPLY] * 3
    if exact_site:
        source += '\n    def kind(self):\n        return 0\n'
        prose += '\n\nkind() returns 4'
        opening = PACKET_REPLY.replace('marker == 16', 'marker == 32').replace(
            'self.extract_version(marker)', 'self.version_cache',
        )
        replies = [opening + '\ndef kind(self): return 4', '2']
    capture = tmp_path / 'capture'
    capture.mkdir()
    run = capture / 'run'
    brief, interface = capture / 'brief.txt', capture / MODULE
    brief.write_text(prose)
    interface.write_text(source)
    requests = []

    class Writer(BaseHTTPRequestHandler):
        def do_POST(self):
            assert self.path == '/api/chat'
            requests.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            data = json.dumps({
                'message': {'content': replies[len(requests) - 1]}, 'done': True, 'done_reason': 'stop',
            }).encode() + b'\n'
            self.send_response(200)
            self.send_header('Content-Type', 'application/x-ndjson')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(('127.0.0.1', 0), Writer) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = {**os.environ, 'UROBOROS_LLM_API': 'ollama', 'UROBOROS_LLM_KEEP_LOADED': '1',
               'UROBOROS_LLM_ENDPOINT': f'http://127.0.0.1:{server.server_port}'}
        cli = Path(sys.executable).with_name('uroboros')
        try:
            result = subprocess.run(
                [cli, '--model', 'qwen3.5-4b', 'build', brief, '--interface', interface, '--path', MODULE,
                 '--out', run, '--interface-attempts', str(len(replies))],
                env=env, capture_output=True, text=True, timeout=40, check=False,
            )
        finally:
            server.shutdown()
    assert result.returncode == (0 if exact_site else 1), result.stdout + result.stderr
    assert len(requests) == len(replies)
    receipt = _read(run, 'build.json')
    declaration = tmp_path / 'case.json'
    declaration.write_text(json.dumps({
        'project_id': 'Uroboros', 'family_id': 'receiver_reasoning', 'run_id': 'installed',
        'split': 'development', 'mode': 'scripted', 'entrypoint': 'build', 'execution_roots': ['run'],
        'inputs': ['brief.txt', MODULE], 'provenance': 'run/brief.json',
    }))
    bundle = tmp_path / 'bundle'
    record = record_run.pack(capture, declaration, bundle)
    assert record_run.verify(bundle) == record
    for number, row in enumerate(receipt['attempts'], 1):
        question = session_arc.question(bundle, record, f'run:receiver_attempt:{number}')
        assert question['requests'] == [requests[number - 1]]
        assert question['wire_construction'] == row['wire_construction']
    if exact_site:
        assert receipt['outcome'] == 'checked_histories'
        assert 'Replace this expression: self.version_cache' in requests[-1]['messages'][-1]['content']
        assert receipt['attempts'][-1]['wire_construction']['site'] is not None
    else:
        for request, row in zip(requests[1:], receipt['attempts'][1:], strict=True):
            assert 'return self.extract_version(marker)' in request['messages'][-1]['content']
            assert row['code'] == 'construction:checked_rejected_ast' and row['behavioral_observation'] is None
        scoped = requests[1]['messages'][-1]['content']
        editable, readonly = scoped.split('Editable method declarations (keep these headers):\n')[1].split('Read-only declarations:\n')
        assert 'def version(self, marker)' in editable and 'def __init__(self)' not in editable
        assert 'def __init__(self)' in readonly.split('Checked contract to implement')[0]


@pytest.mark.parametrize('archived', [True, False])
def test_adopted_receiver_slot_reaches_next_wire(request, archived, tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    source = PACKET + '\n    def kind(self):\n        return 0\n'
    prose = PACKET_BRIEF + '\n\nkind() returns 4'
    opening = PACKET_REPLY.replace('marker == 16', 'marker == 32').replace(
        'self.extract_version(marker)', 'self.version_cache',
    ) + '\ndef kind(self): return 4'
    prefix = [request.getfixturevalue('typed_receiver_reply')(opening) if archived else (opening, {})]
    status, blind, prior = _replay_requests(tmp_path / 'blind', source, prose, prefix, 2)
    assert status == 1 and len(blind) == 2
    first, following = prior['attempts']
    warrant = first['receiver_reasoning']
    assert first['selected'] and first['gained'] and not first['lost']
    assert warrant['selected']['form'] == 'replace_member_slot'
    assert following['wire_construction']['site'] == warrant['selected']['replacement']['slot']
    if archived:
        assert blind[1]['format']['required'] == ['replacement']
    else:
        assert 'format' not in blind[1]
        assert '"source_role": "retained"' in blind[1]['messages'][-1]['content']
    _record_reasoning(tmp_path / 'blind/run', blind[1], warrant)
    repair = ('{"replacement": "2"}' if archived else '2', {})
    status, continued, receipt = _replay_requests(tmp_path / 'continued', source, prose, [*prefix, repair], 2)
    assert status == 0 and receipt['outcome'] == 'checked_histories'
    assert continued[1].get('format') == blind[1].get('format')
    assert receipt['attempts'][-1]['selected'] and not receipt['attempts'][-1]['lost']


def test_same_member_syntax_can_execute_with_a_freshly_bound_helper(typed_receiver_reply, tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    rejected = typed_receiver_reply(PACKET_REPLY)
    raw, telemetry = typed_receiver_reply(PACKET_REPLY.replace('return 1', 'return 2'))
    fill = json.loads(raw)
    fill['helpers'] = [{'def': 'extract_version(self, marker)', 'body': [{'line': 'return marker // 16'}]}]
    status, requests, receipt = _replay_requests(
        tmp_path, PACKET, PACKET_BRIEF, [rejected, rejected, (json.dumps(fill), telemetry)], 3,
    )
    assert status == 0 and 'helpers' in requests[2]['format']['properties']
    assert receipt['attempts'][1]['code'] == 'construction:checked_rejected_ast'
    assert receipt['attempts'][2]['selected'] and receipt['attempts'][2]['gained']
    selected = Path(receipt['selected'])
    assert 'self.extract_version(marker)' in selected.read_text()
    assert sha(selected.read_bytes()) == receipt['selected_sha256']


def test_second_checked_move_uses_the_new_incumbent(typed_receiver_reply, tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    source = ARCHIVE.replace(
        'self._visibility = 0', 'self._visibility = 0\n        self._sealed = 0',
    ) + '''\n    def seal(self):
        return None

    def sealed(self):
        return self._sealed
'''
    prose = ARCHIVE_BRIEF + '\n\nsealed() returns 0\n\nseal() returns None\nsealed() returns 1'
    trace = [typed_receiver_reply(ARCHIVE_REPLY),
             typed_receiver_reply('def stage(self): self._visibility = 1')]
    status, blind, prior = _replay_requests(tmp_path / 'blind', source, prose, trace, 3)
    assert status == 1 and len(blind) == 3
    first, second, third = prior['attempts']
    assert first['receiver_reasoning']['selected']['required_bodies'] == ['stage']
    assert second['selected'] and second['gained'] and not second['lost']
    warrant = second['receiver_reasoning']
    assert warrant['selected']['required_bodies'] == ['seal']
    assert warrant['source_sha256'] == third['baseline'] == second['candidate']
    assert set(second['gained']) <= set(warrant['protected'])
    assert third['wire_construction']['reasoning_decision_sha256'] == warrant['decision_sha256']
    assert blind[2]['format']['properties']['bodies']['required'] == ['seal']
    repair = typed_receiver_reply('def seal(self): self._sealed = 1')
    status, continued, receipt = _replay_requests(tmp_path / 'continued', source, prose, [*trace, repair], 3)
    assert status == 0 and receipt['outcome'] == 'checked_histories'
    assert continued[2]['format'] == blind[2]['format']
    assert receipt['attempts'][-1]['selected'] and not receipt['attempts'][-1]['lost']


def test_rolled_back_optional_observer_reaches_a_narrower_third_request(typed_receiver_reply, tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    opening = typed_receiver_reply(ARCHIVE_REPLY)
    failed = typed_receiver_reply('def stage(self): return 2\ndef visible(self): return -1')
    status, requests, receipt = _replay_requests(
        tmp_path / 'blind', ARCHIVE, ARCHIVE_BRIEF, [opening, failed], 3,
    )
    assert status == 1 and len(requests) == 3
    first, second, third = receipt['attempts']
    warrant = second['receiver_reasoning']
    assert first['baseline'] == second['baseline'] == third['baseline']
    assert second['selected'] is False and not second['gained']
    assert second['lost'] == ['history:0:0', 'history:1:0']
    alternative = warrant['selected']
    assert alternative['scope'] == alternative['required_bodies'] == ['stage']
    assert any(move['form'] == 'producer_with_observer' and move['standing'] == 'spent'
               for move in warrant['alternatives'])
    guard = alternative['preconditions']
    assert guard['wider_action'] == second['wire_construction']['reasoning_decision_sha256']
    assert guard['rejected_source'] == second['candidate']
    assert guard['retained_control']['row'] == guard['rejected_control']['row'] == 'history:0:0'
    assert guard['retained_control']['observed'] == {'return': 0}
    assert guard['rejected_control']['observed'] == {'return': -1}
    assert {item['rejected_source_sha256'] for item in third['wire_construction']['exclusions']} == {
        first['candidate'], second['candidate'],
    }
    bodies = requests[2]['format']['properties']['bodies']
    assert list(bodies['properties']) == bodies['required'] == ['stage']
    fallback = typed_receiver_reply('def stage(self): self._visibility = 1')
    status, continued, final = _replay_requests(
        tmp_path / 'continued', ARCHIVE, ARCHIVE_BRIEF, [opening, failed, fallback], 3,
    )
    assert status == 0 and final['outcome'] == 'checked_histories'
    assert continued[2]['format'] == requests[2]['format']
    assert final['attempts'][-1]['gained'] and not final['attempts'][-1]['lost']

    case = tmp_path / 'case.json'
    case.write_text(json.dumps({
        'project_id': 'Uroboros', 'family_id': 'receiver_reasoning', 'run_id': 'producer-fallback',
        'split': 'development', 'mode': 'replay', 'entrypoint': 'build', 'execution_roots': ['run'],
        'inputs': ['inputs/brief.txt', f'inputs/{MODULE}'], 'provenance': 'run/brief.json',
    }))
    bundle = tmp_path / 'bundle'
    record = record_run.pack(tmp_path / 'blind', case, bundle)
    assert record_run.verify(bundle) == record
    prior = session_arc.outcome(bundle, record, 'run:receiver_attempt:2')['answers']
    assert prior['next_request'][0]['value'] == requests[2]
    assert any(ref['ref']['artifact'] == 'run/attempt_02/candidate/observations.json'
               for ref in prior['reasoning_observation'])
    cut = session_arc.question(bundle, record, 'run:receiver_attempt:3')
    assert cut['construction_warrant'] == warrant
    assert cut['requests'] == [requests[2]]
    assert 'reply' not in session_arc.outcome(bundle, record, 'run:receiver_attempt:3')['answers']


@pytest.mark.parametrize(('prose', 'failed'), [
    (ARCHIVE_BRIEF, 'def stage(self): return 2'),
    (ARCHIVE_BRIEF, 'def stage(self): return 2\ndef visible(self): return 0'),
    ('stage() returns None\nvisible() returns 0\n\nstage() returns None\nstage() returns None\nvisible() returns 1',
     'def stage(self): return 2\ndef visible(self): return -1'),
])
def test_no_narrower_fallback_without_a_lost_independent_observer_control(prose, failed, typed_receiver_reply, tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    status, requests, receipt = _replay_requests(
        tmp_path, ARCHIVE, prose, [typed_receiver_reply(ARCHIVE_REPLY), typed_receiver_reply(failed)], 3,
    )
    assert status == 1 and len(requests) == 2
    decision = receipt['attempts'][-1]['receiver_reasoning']
    assert decision['selected'] is None
    assert all(move['form'] != 'producer_only' for move in decision['alternatives'])


def test_proper_subpatch_revalidates_claims_on_the_new_incumbent(typed_receiver_reply, tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    source = ARCHIVE + '''
    def version(self, marker):
        return 1

    def kind(self):
        return 0
'''
    prose = ARCHIVE_BRIEF + '\n\n' + PACKET_BRIEF + '\n\nkind() returns 4'
    opening = PACKET_REPLY.replace('    return 1', '    return 2') + '\ndef kind(self): return 4'
    status, requests, receipt = _replay_requests(
        tmp_path / 'blind', source, prose, [typed_receiver_reply(opening)], 3,
    )
    assert status == 1 and len(requests) == 2
    first, following = receipt['attempts']
    historical = first['rejected_candidate_reasoning']
    reasoning = first['receiver_reasoning']
    selected = first['experiment']['selected']
    assert selected == reasoning['source_sha256'] == following['baseline']
    rejected, = [claim for claim in historical['propagation']['claims'] if claim['kind'] == 'missing_receiver_member']
    assert rejected['subject']['source'] == first['candidate']
    assert rejected['id'] in reasoning['propagation']['retracted']
    assert reasoning['selected']['required_bodies'] == ['stage']
    assert requests[1]['format']['properties']['bodies']['required'] == ['stage']
    _record_reasoning(tmp_path / 'blind/run', requests[1], reasoning)


def test_ordered_history_receipt_and_prefix_distinguish_mapping_order():
    start = {"method": "order", "args": [{"p": 1, "q": 2}], "kwargs": {"a": 1, "b": 2}}
    reordered = {**start, "args": [{"q": 2, "p": 1}], "kwargs": {"b": 2, "a": 1}}
    histories, foreign = [{"steps": [start]}], [{"steps": [reordered]}]
    assert interface_repair.histories_sha256(histories) != interface_repair.histories_sha256(foreign)
    assert interface_repair.histories_sha256(histories, legacy=True) == interface_repair.histories_sha256(
        foreign, legacy=True,
    )
    receipt = {"code": "interface:observed", "receiver_execution": {
        "source_sha256": "source", "observer_sha256": {"observer": "observer"},
        "histories_format": interface_repair.HISTORIES_FORMAT,
        "histories_sha256": interface_repair.histories_sha256(histories),
    }, "rows": [{"id": "history:0:0", "step": start, "prefix_length": 1, "status": "passed",
                 "observed": {"return": None}}]}
    assert interface_repair._prefix_row(receipt, "history:0:0", histories)
    assert interface_repair._prefix_row(receipt, "history:0:0", foreign) is None
    assert not interface_repair._exact_execution(receipt, "source", foreign, {"observer": "observer"})


def test_conflicting_authorized_outcomes_block_an_invented_construction(tmp_path):
    prose = ARCHIVE_BRIEF + '\n\nstage() returns None\nvisible() returns 2'
    status, requests, receipt = _replay_requests(tmp_path, ARCHIVE, prose, [], 2)
    assert status == 1 and not requests
    assert receipt['residuals'][-1]['code'] == 'state_contract:conflicting_history'


def test_reasoning_keeps_compatible_alternatives_and_blocks_disjoint_ones(replay, tmp_path):
    run, _, result = replay(tmp_path, ARCHIVE, ARCHIVE_BRIEF, ARCHIVE_REPLY)
    first = result['attempts'][0]
    warrant = first['receiver_reasoning']
    contract = _read(run, 'receiver_contract.json')
    before, after = (_read(run, name) for name in (
        'baseline/observations.json', 'attempt_01/candidate/observations.json',
    ))
    proof, = warrant['findings']
    point = proof['obligations'][-1]
    for values, conflicting in (([1, 2], False), ([2, 3], True)):
        prefix = deepcopy(point['prefix'])
        prefix[-1]['expect'] = {'any_of': [{'return': value} for value in values]}
        histories = [*contract['semantics']['histories'], {'construct': point['construct'], 'steps': prefix}]
        args = (warrant['propagation']['context'], [proof], [], first['baseline'], first['candidate'],
                histories, before, after, None)
        live, _ = receiver_reasoning._proof_evidence(*args, typed_expectations=True)
        old, _ = receiver_reasoning._proof_evidence(*args)
        assert bool(live['intent_conflicts']) is conflicting
        assert old['intent_conflicts']
        assert sum(claim['kind'] == 'intent_alternative' for claim in live['claims']) == 3


def test_support_groups_survive_one_expiry_and_retract_after_the_last():
    context = {'basis': 'same'}
    claim = {'id': 'binding', 'kind': 'checked', 'subject': {'source': 'subject'}, 'context': context,
             'support_sets': [['first', 'guard'], ['second', 'guard']]}
    first = {'first': {}, 'second': {}, 'guard': {}}
    full = semantic_epoch.propagate_supports(None, context, [claim], first)
    assert full['added'] == ['binding'] and full['claims'][0]['live_support_sets'] == claim['support_sets']
    one = semantic_epoch.propagate_supports(full, context, [], {'second': {}, 'guard': {}})
    assert one['retracted'] == [] and one['claims'][0]['live_support_sets'] == [['second', 'guard']]
    last = semantic_epoch.propagate_supports(one, context, [], {'guard': {}})
    assert last['retracted'] == ['binding'] and last['claims'][0]['standing'] == 'retracted'
    assert last['claims'][0]['support_sets'] == claim['support_sets']


def test_two_runtime_occurrences_support_the_same_source_slot(replay, tmp_path):
    prose = PACKET_BRIEF + '\n\nversion(16) returns 1'
    run, _, result = replay(tmp_path, PACKET, prose, PACKET_REPLY)
    contract = _read(run, 'receiver_contract.json')
    histories, shape = contract['semantics']['histories'], contract['interface']
    first = result['attempts'][0]
    propagation = first['receiver_reasoning']['propagation']
    [claim] = [item for item in propagation['claims'] if item['kind'] == 'missing_receiver_member']
    assert len(claim['live_support_sets']) == 2
    baseline_path, trial_path = run / 'baseline' / MODULE, run / 'attempt_01/candidate' / MODULE
    before = _read(baseline_path.parent, 'observations.json')
    after = _read(trial_path.parent, 'observations.json')
    occurrences = [row for row in after['rows'] if row.get('missing_receiver_member')]
    assert len(occurrences) == 2
    transition = first['transition']
    for remaining, row in zip((1, 0), occurrences, strict=True):
        del row['missing_receiver_member']
        transition = interface_transition.compare(
            before, after, baseline=first['baseline'], candidate=first['candidate'],
            basis=transition['basis'], candidate_basis=transition['basis'], scope=transition['scope'],
        )
        decision, _ = receiver_reasoning.plan(
            baseline_path.read_text(), trial_path.read_text(), before, after, transition,
            shape=shape, histories=histories, basis=transition['basis'], observer=result['observer_sha256'],
            incumbent_path=baseline_path, candidate_path=trial_path, issued=(), previous=propagation,
        )
        propagation = decision['propagation']
        held = next(item for item in propagation['claims'] if item['id'] == claim['id'])
        assert len(held['live_support_sets']) == remaining
        assert (held['id'] in propagation['retracted']) is (remaining == 0)
        assert held['support_sets'] == claim['support_sets']
        if remaining:
            text = receiver_communication.reasoning_instruction(decision)
            finding, = json.loads(text.split('\n', 1)[1])['findings']
            assert finding['source_role'] == 'rejected'
            assert finding['observation']['case']['row'] == occurrences[-1]['id'] != row['id']


def test_equal_scalar_values_can_hide_a_producer_alias_change(replay, tmp_path):
    source = ARCHIVE.replace(
        'self._visibility = 0',
        "self._visibility = 0\n        self._key = 'retained token'\n        self._copy = self._key",
    ).replace('return None', "self._copy = (' ' + self._key)[1:]\n        return None")
    successor = 'def visible(self): return int(self._copy is not self._key)'
    run, requests, result = replay(tmp_path / 'blind', source, ARCHIVE_BRIEF, ARCHIVE_REPLY)
    first, following = result['attempts']
    active = _rows(_read(run, 'baseline/observations.json'))
    control, producer, after = (active[key] for key in ('history:0:0', 'history:1:0', 'history:1:1'))
    state = control['scalar_state']['before']
    assert producer['scalar_state'] == {'before': state, 'after': state}
    assert after['scalar_state']['before'] == state
    assert first['receiver_reasoning']['findings'] == []
    assert 'producer_effect_unproved' in first['receiver_reasoning']['residuals']
    assert following.get('construction', {}).get('warrant', {}).get('type') != receiver_reasoning.TYPE
    assert 'required' not in requests[1]['format']['properties']['bodies']

    completed, _, receipt = replay(
        tmp_path / 'follow', source, ARCHIVE_BRIEF, ARCHIVE_REPLY, successor=successor,
    )
    selected = Path(receipt['selected'])
    assert selected.is_relative_to(completed)
    before_body, after_body = (
        next(node for node in ast.walk(ast.parse(text)) if isinstance(node, ast.FunctionDef) and node.name == 'stage')
        for text in (source, selected.read_text())
    )
    assert ast.dump(before_body) == ast.dump(after_body)


@pytest.mark.parametrize('line', [
    'raise AttributeError("extract_version", name="extract_version", obj=self)',
    'return marker.extract_version()',
    'return self.version(marker)',
])
def test_exception_class_without_receiver_site_does_not_issue_member_repair(replay, tmp_path, line):
    opening = PACKET_REPLY.replace('return self.extract_version(marker)', line)
    _, requests, result = replay(tmp_path, PACKET, PACKET_BRIEF, opening)
    first, successor = result['attempts']
    assert 'no_corroborated_receiver_dependency' in first['receiver_reasoning']['residuals']
    assert successor.get('construction', {}).get('warrant', {}).get('type') != receiver_reasoning.TYPE
    assert 'required' not in requests[1]['format']['properties']['bodies']


def test_foreign_execution_identity_cannot_reuse_the_blinded_decision(replay, tmp_path):
    run, _, result = replay(tmp_path, PACKET, PACKET_BRIEF, PACKET_REPLY)
    contract = _read(run, 'receiver_contract.json')
    before_dir, after_dir = run / 'baseline', run / 'attempt_01/candidate'
    before = _read(before_dir, 'observations.json')
    first = result['attempts'][0]
    transition = first['transition']
    initial, trial = ((directory / MODULE).read_text() for directory in (before_dir, after_dir))
    for key in ('source_sha256', 'histories_sha256', 'observer_sha256'):
        after = _read(after_dir, 'observations.json')
        after['receiver_execution'][key] = 'foreign'
        decision, route = receiver_reasoning.plan(
            initial, trial, before, after, transition, shape=contract['interface'],
            histories=contract['semantics']['histories'], basis=transition['basis'],
            observer=result['observer_sha256'], incumbent_path=before_dir / MODULE,
            candidate_path=after_dir / MODULE, issued=(),
        )
        assert route is None and decision['code'] == 'receiver_reasoning:unavailable_basis'


def test_compiler_rechecks_the_required_body_from_the_captured_wire(replay, tmp_path, typed_receiver_reply):
    run, _, result = replay(tmp_path, ARCHIVE, ARCHIVE_BRIEF, ARCHIVE_REPLY)
    successor = result['attempts'][1]
    frame = _read(run, 'brief.json')['interface']
    baseline = (run / 'baseline' / MODULE).read_text()
    basis = successor['wire_construction']['behavior_basis']
    construction = {**successor['construction'], 'behavior_basis': basis}
    plan = receiver_ast.plan(frame, baseline, construction, basis)
    for offered, code in (
        (ARCHIVE_REPLY, 'construction:missing_body'),
        ('def stage(self): return None\n' + ARCHIVE_REPLY, 'construction:unchanged_required_body'),
    ):
        raw, _ = typed_receiver_reply(offered)
        refused = receiver_ast.decode(frame, baseline, raw, plan, basis=basis)
        assert refused['code'] == code
        assert 'source' not in refused
