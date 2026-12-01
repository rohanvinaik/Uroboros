import ast
import copy
import json
from pathlib import Path

import pytest

from uroboros.harness import (
    detective,
    interface_build,
    interface_shape,
    receiver_inquiry,
    receiver_rank_binding,
    receiver_repair_move,
    receiver_specification,
    state_contract,
)

ARCHIVE = (Path(__file__).resolve().parents[1] / 'experiments' / 'corpus-20261128-semantic-closure'
           / 'local4b' / '45-wave4-job_scheduler-L4' / 'raw')

PORTABLE = '''class Register:
    def __init__(obj) -> None:
        obj.inbox = []
        obj.registry = {}
        obj.first_seen = []
        obj.calls = 10 + 9

    def enroll(obj, token: str, weight: int, priority: int) -> None:
        if token in obj.registry:
            raise ValueError(token)
        metadata = {'weight': weight, 'band': priority, 'state': 'waiting', 'used': False}
        obj.first_seen.append(token)
        obj.registry[token] = metadata
        obj.inbox.append(token)

    def dispatch(obj, epoch: int) -> str | None:
        ranked = []
        obj.calls += 1
        for token in obj.inbox:
            ranked.append((obj.registry[token]['band'], obj.first_seen.index(token), token))
        if not ranked:
            return None
        ranked.sort(key=lambda entry: (entry[0], entry[1]))
        selected = ranked[0][2]
        obj.inbox.remove(selected)
        obj.registry[selected]['state'] = 'active'
        return selected

    def reschedule(obj, token: str, epoch: int) -> bool:
        metadata = obj.registry.get(token)
        if metadata is None or metadata['state'] != 'active':
            return False
        if metadata['used']:
            metadata['state'] = 'discarded'
            return False
        metadata['state'] = 'waiting'
        obj.inbox.append(token)
        metadata['used'] = True
        return True
'''
PORTABLE_PROSE = '''dispatch picks the queued job with lowest integer priority, breaking ties by FIFO insertion order.
- reschedule(obj, token: str, epoch: int) -> bool:
  Each job starts with 1 retry remaining. If retries_left > 0, decrement retries_left, set status back to "queued" and re-enqueue it (at the back for its priority), and return True.

enroll("late", 3, 8) -> None
enroll("early", 7, 1) -> None
dispatch(0) -> "early"
reschedule("early", 1) -> True
dispatch(2) -> "early"
reschedule("early", 3) -> False
'''


def _archive_source():
    return (ARCHIVE / 'run' / 'attempt_01' / 'candidate' / 'job_scheduler.py').read_text()


def _class(source):
    return next(node for node in ast.parse(source).body if isinstance(node, ast.ClassDef))


def _stub(cls, name, bases):
    cls = copy.deepcopy(cls)
    cls.name, cls.bases = name, [ast.Name(n, ast.Load()) for n in bases]
    for fn in cls.body:
        fn.body = [ast.Pass()]
    return ast.unparse(ast.fix_missing_locations(cls)) + '\n'


def _build(folder, prose, source, encode, *, archive=False, tests=None, keep=True):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('ordinary receiver build requires its OS sandbox')
    cls = _class(source)
    if archive:
        path, module = 'job_scheduler.py', 'job_scheduler_base'
        interface = _stub(cls, 'JobSchedulerBase', [])
        starter = 'from job_scheduler_base import JobSchedulerBase\n\nclass JobScheduler(JobSchedulerBase):\n    pass\n'
    else:
        path, module = 'dispatch_register.py', None
        interface = starter = _stub(cls, cls.name, [])
    calls = []
    author_calls = []

    def chat(endpoint, payload, timeout, api):
        if "answer" in payload.get("format", {}).get("properties", {}):
            assert not calls and not author_calls, "role reading precedes the only writer reply"
            author_calls.append(payload)
            return json.dumps({"answer": {"decision": "abstain", "reason": "This reading remains open."}}), {}
        assert not calls, 'later model replies are withheld'
        calls.append(payload)
        tree = ast.parse(source)
        proposal = [*([tree.body[1]] if archive else []), *cls.body]
        assert "format" not in payload
        return encode(proposal)

    result = {'original': {'path': path, 'prose': prose, 'interface': {
        'module': module, 'source': interface, 'starter': starter, 'tests': tests or {},
    }}, 'residuals': [], 'artifacts': {}}
    interface_build.run(folder, result, 'qwen3.5-4b', chat, 1, None)
    assert len(calls) == 1 and len(result['attempts']) == 1
    if author_calls:
        roles = json.loads((folder / "receiver_roles.json").read_text())
        assert roles["code"] == "receiver_roles:author_abstained"
    compiled, = result['compiled_repairs']
    assert compiled['selected'] is keep
    if not keep:
        return result, compiled, None, None
    assert compiled['transition']['lost'] == []
    assert compiled['transition']['basis'] == compiled['warrant']['behavior_basis']
    checked = result['receiver_coverage_status']['checked_scope']
    assert compiled['transition']['candidate'] == checked['source_sha256']
    baseline = json.loads((folder / 'receiver_inquiry.json').read_text())
    assert compiled['warrant']['protected'] == baseline['passed_ids']['after']
    before = (folder / 'attempt_01' / 'candidate' / path).read_text()
    return result, compiled, before, Path(checked['path']).read_text()


def test_archived_prefix_repaired_in_ordinary_build_with_no_later_reply(tmp_path, python_receiver_reply):
    source = _archive_source()
    prose = (ARCHIVE / 'inputs' / 'brief.txt').read_text()
    result, compiled, before, after = _build(tmp_path, prose, source, python_receiver_reply, archive=True)
    assert result["outcome"] == "checked_histories"
    assert result["receiver_unmeasured"][0]["code"] in {"receiver_roles:author_abstained", "receiver_roles:unrepresented"}
    assert len(result['receiver_coverage_status']['checked_scope']['passed_ids']) == 31
    # The compiled move is independent of delivery gates for other clauses.
    assert result['receiver_coverage_status']['checked_scope']['path'] == str(
        (Path(compiled['directory']) / 'job_scheduler.py').resolve()
    )
    assert compiled['transition']['gained'] == ['history:4:4']
    alternatives = compiled['warrant']['alternatives']
    assert alternatives['original_entry']['return'] == 'high'
    assert alternatives['current_entry']['return'] == 'low'
    assert after == before.replace('self._insertion_order.index(job_id)', 'self._queue.index(job_id)', 1)


def test_portable_control_flow_and_supplied_test_are_preserved(tmp_path, python_receiver_reply):
    suite = '''import unittest
from dispatch_register import Register

class Contract(unittest.TestCase):
    def test_nominal(self):
        receiver = Register()
        receiver.enroll('right', 4, 10)
        receiver.enroll('left', 9, 4)
        self.assertEqual(receiver.dispatch(0), 'left')
        self.assertTrue(receiver.reschedule('left', 1))
        self.assertEqual(receiver.dispatch(1), 'left')
        self.assertFalse(receiver.reschedule('left', 2))
        self.assertEqual(receiver.dispatch(2), 'right')
'''
    result, compiled, before, after = _build(tmp_path, PORTABLE_PROSE, PORTABLE, python_receiver_reply, tests={'test_nominal.py': suite})
    assert result.get('outcome') == 'checked_histories', result['residuals']
    assert result['observations_passed'] == 12
    assert any(p.startswith('test:') for p in compiled['warrant']['protected'])
    assert after == before.replace('obj.first_seen.index(token)', 'obj.inbox.index(token)', 1)
    assert compiled['warrant']['edit']['method'] == 'dispatch'


def test_observer_rejects_tie_candidate_that_loses_a_protected_test(tmp_path, python_receiver_reply):
    # Deliberately conflicting supplied obligation, solely to exercise rollback.
    suite = '''import unittest
from dispatch_register import Register

class Protected(unittest.TestCase):
    def test_second_pick(self):
        receiver = Register()
        receiver.enroll('x', 3, 0)
        receiver.enroll('y', 4, 0)
        self.assertEqual(receiver.dispatch(0), 'x')
        self.assertTrue(receiver.reschedule('x', 1))
        self.assertEqual(receiver.dispatch(2), 'x')
'''
    result, compiled, _, _ = _build(
        tmp_path, PORTABLE_PROSE, PORTABLE, python_receiver_reply, tests={'test_protected.py': suite}, keep=False,
    )
    assert compiled['transition']['code'] == 'interface:probe_mixed'
    assert compiled['transition']['gained'] == ['history:1:4']
    assert len(compiled['transition']['lost']) == 1
    assert compiled['transition']['lost'][0] in compiled['warrant']['protected']
    assert result.get('outcome') != 'checked_histories'
    assert any(r['code'] == 'interface:repair_ceiling' for r in result['residuals'])


def _observation(prose, source, tmp_path, *, history=None):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('observation requires its OS sandbox')
    frame = {'module': None, 'source': source, 'starter': source}
    shape = interface_shape.inspect_interface(source, source, None)
    if history is None:
        semantics = state_contract.derive(prose, shape['signatures'])
        plan = receiver_inquiry.plan(prose, shape['signatures'], semantics)
        assert plan['checks'], plan
        expanded = plan['semantics']
    else:
        expanded = state_contract.derive(history, shape['signatures'])
        assert expanded['code'] == 'state_contract:ready', expanded
    observer, hashes = interface_build._freeze_observer(tmp_path)
    spec = {'path': 'dispatch_register.py', 'prose': prose, 'interface': frame}
    observed = interface_build._measure(tmp_path / 'baseline', spec, shape, expanded, source, None, observer)
    digest = interface_build._hash(source)
    histories = expanded['histories']
    return shape, observed, {
        'prose': prose, 'histories': histories, 'frame': frame,
        'basis': interface_build._transition_basis(spec, shape, histories, None, hashes),
        'measurement': receiver_specification.measure(histories, observed, source_sha256=digest),
    }


def test_unattested_source_state_and_seen_candidate_abstain(tmp_path):
    shape, measured, kwargs = _observation(PORTABLE_PROSE, PORTABLE, tmp_path)
    proposal = receiver_repair_move.prepare_ranked(PORTABLE, shape, measured, **kwargs)
    assert proposal is not None
    assert receiver_repair_move.prepare_ranked(PORTABLE, shape, measured, **{
        **kwargs, 'seen': {proposal['warrant']['candidate_sha256']},
    }) is None
    assert receiver_repair_move.prepare_ranked(PORTABLE + '\n', shape, measured, **kwargs) is None
    modified = copy.deepcopy(measured)
    row = next(r for r in modified['rows'] if r['id'] == 'history:1:3')
    row['receiver_change']['code'] = 'receiver:partial'
    assert receiver_repair_move.prepare_ranked(PORTABLE, shape, modified, **kwargs) is None
    row['receiver_change']['code'] = 'receiver:compared'
    row['step']['args'][0] = 'late'
    assert receiver_repair_move.prepare_ranked(PORTABLE, shape, modified, **kwargs) is None


TIE = '''enroll("early", 7, 8) -> None
enroll("late", 3, 8) -> None
dispatch(0) -> "early"
reschedule("early", 1) -> True
dispatch(2) -> "late"
'''


@pytest.mark.parametrize('history', [
    TIE.replace('reschedule("early", 1) -> True', 'reschedule("late", 1) -> False')
       .replace('dispatch(2) -> "late"', 'dispatch(2) -> "early"'),
    TIE.replace('reschedule("early", 1) -> True', 'dispatch(1) -> "late"'),
    TIE.replace('"early", 7, 8', '"early", 7, 1'),
    'dispatch(-5) -> None\n' + TIE,
    TIE.replace('"early", 7, 8', '"early", 7, False').replace('"late", 3, 8', '"late", 3, 0'),
], ids=['swapped-retry', 'no-reentry', 'different-ranks', 'unrelated-prefix', 'boolean-not-int'])
def test_contradicted_but_unseparated_public_history_abstains(tmp_path, history):
    shape, observed, kwargs = _observation(PORTABLE_PROSE, PORTABLE, tmp_path, history=history)
    assert any(r['status'] == 'contradicted' for r in observed['rows'])
    assert receiver_repair_move.prepare_ranked(PORTABLE, shape, observed, **kwargs) is None


def test_rank_formal_is_bound_at_the_source_read_not_named_by_the_brief(tmp_path):
    source = PORTABLE.replace('priority', 'grade')
    shape, observed, kwargs = _observation(PORTABLE_PROSE, source, tmp_path, history=TIE)
    assert receiver_repair_move.prepare_ranked(source, shape, observed, **kwargs) is not None


@pytest.mark.parametrize('source', [
    PORTABLE.replace('obj.inbox.append(token)\n        metadata', 'obj.first_seen.append(token)\n        metadata'),
    PORTABLE.replace('obj.inbox.append(token)\n        metadata', 'obj.inbox.insert(0, token)\n        metadata'),
    PORTABLE.replace('obj.first_seen.index(token)', 'token'),
    PORTABLE.replace('(entry[0], entry[1])', '(entry[1], entry[0])'),
    PORTABLE.replace('obj.first_seen = []', 'obj.first_seen = obj.inbox'),
])
def test_unmapped_or_different_source_roles_do_not_lower(source):
    assert receiver_rank_binding.bind(source, 'Register', 'enroll', 'dispatch', 'reschedule') is None
