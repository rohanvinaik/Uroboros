"""Blinded receiver decisions through the ordinary CLI and isolated observer."""

import ast
import json
import shutil
from copy import deepcopy
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from scripts.replay_corpus_decisions import InferenceForbidden, _run_cli, sha
from scripts.replay_receiver_moves import STOP, _relocate_request
from uroboros.harness import detective, receiver_ast, receiver_reasoning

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
    assert question['wire_construction']['required_bodies'] == warrant['selected']['required_bodies']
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
    ('competing_producers', 'ambiguous_producer'),
])
def test_nonwitness_states_do_not_require_a_producer(replay, tmp_path, control, residual):
    source, prose = ARCHIVE, ARCHIVE_BRIEF
    if control == 'different_state':
        source = source.replace('return None', 'self._visibility = 2\n        return None')
    elif control == 'unsupported_state':
        source = source.replace('self._visibility = 0', 'self._visibility = 0\n        self._audit = []')
    else:
        source += '\n    def sign(self):\n        return None\n'
        prose += '\n\nsign() returns None\nvisible() returns 2'
    _, requests, result = replay(tmp_path, source, prose, ARCHIVE_REPLY)
    first, successor = result['attempts']
    assert residual in first['receiver_reasoning']['residuals']
    assert successor.get('construction', {}).get('warrant', {}).get('type') != receiver_reasoning.TYPE
    assert 'required' not in requests[1]['format']['properties']['bodies']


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
