"""Reply-budget investigation through real line/inquiry with scripted wire.

Detective, junction and admission responses are replayed routing fixtures; no
model capability or new mutation-adequacy claim follows from these tests.
"""
import copy
import json

import pytest

from tests.detective_replay import FakeChat, Replay, fixture
from tests.test_inquiry_candidate_line import experiment, returning, whole_body
from tests.test_loop import WRITER, Junctions, Rounds, written
from tests.test_repair_line import checked_admission, replay_round
from uroboros.harness import (
    admission,
    contract,
    decisions,
    junction,
    learning,
    line,
    repair,
)

PARTIALS = ('{"holes":{"body":[', '{"holes":{"body":[{"_type":"Return","value":')
STOP = json.dumps({'answer': {'operation': 'stop', 'source': '', 'claim': 'The recorded experiment is sufficient for this proposal.', 'revision_of': None}})


class TruncatedWire(FakeChat):
    """First two actual wire returns exhaust their allowances with malformed JSON.

    The scripted wire reports the count a real exact-cap stop reports, ``output_tokens`` equal to the request's
    ``num_predict``: that count, not ``done_reason`` ``length`` alone, is the evidence an allowance was spent."""

    def __init__(self, *later):
        super().__init__(*PARTIALS, *later)

    def __call__(self, endpoint, payload, timeout_s, api='openai'):
        content, telemetry = super().__call__(endpoint, payload, timeout_s, api)
        if self.calls <= 2:
            return content, {**telemetry, 'done_reason': 'length', 'output_tokens': payload['options']['num_predict']}
        return content, {**telemetry, 'done_reason': 'stop'}


def rows(path):
    return [json.loads(row) for row in path.read_text().splitlines()]


def initial_is_unmeasured(root):
    return Replay([])  # Any Detective invocation in the incomplete first round fails.


def read_inquiry(out):
    return json.loads((out / 'inquiry_01/inquiry.json').read_text())


def request_repair(report):
    request = report['episodes'][0]['selection']['request']['payload']['messages'][0]['content']
    return json.loads(request)['repair']


def changed_interface_experiment():
    selection = json.loads(experiment('return min(max(value, low), high)'))
    selection['answer']['definition'] = 'def clamp(value, low, high, extra=1):\n    return min(max(value, low), high)'
    return json.dumps(selection)


def assert_double_truncation(out, wire):
    calls = rows(out / 'round_00/calls.jsonl')
    real = [row for row in calls if not row.get('adversarial_journal_fixture')]
    assert [row['reply'] for row in real] == list(PARTIALS)
    assert [row['fill'] for row in real] == ['truncated', 'truncated']
    assert [row['telemetry']['done_reason'] for row in real] == ['length', 'length']
    # The uncalibrated body's profile fallback (2048) is doubled once by the 4B headroom policy; the one
    # length retry then doubles the allowance it replaces.
    assert [wire.payloads[0]['options']['num_predict'], wire.payloads[1]['options']['num_predict']] == [4096, 8192]
    write = [row['write_budget'] for row in real]
    assert [w['reply_allowance']['original'] for w in write] == [2048, 2048]
    assert [w['num_predict'] for w in write] == [4096, 8192] and write[1]['truncated_at'] == 4096
    assert write[1]['retry']['cause'] == 'output_allowance_spent'
    assert all(w['program_sigma']['standing'] == 'unavailable' for w in write)  # no measured program σ under this stand-in runner
    handbacks = rows(out / 'round_00/handbacks.jsonl')
    assert handbacks[0]['ending'] == 'reply_budget'
    assert handbacks[0]['evidence']['reply'] == PARTIALS[-1]
    return calls


@pytest.mark.parametrize('budget', [1, 2])
@pytest.mark.parametrize('accepted', [True, False])
def test_double_truncation_reaches_runtime_body_and_ordinary_admission(tmp_path, monkeypatch, budget, accepted):
    out = tmp_path / 'run'
    admitted = checked_admission(monkeypatch)
    if not accepted:
        monkeypatch.setattr(admission, 'admit', lambda *args, **kwargs: {'outcome': 'refused'})
    checks = Junctions(False)
    monkeypatch.setattr(junction, 'run', checks)
    wire = TruncatedWire(experiment('return min(max(value, low), high)'), *([STOP] if budget == 2 else []))
    runner = Rounds(out, initial_is_unmeasured, replay_round(fixture('clamp')))
    original = whole_body()
    result = line.execute_line(written(tmp_path, original), out, WRITER, 'local', 2,
                               chat=wire, runner=runner, inquiry_budget=budget)
    assert result['outcome'] == ('done' if accepted else 'admission_failed')
    assert wire.calls == 2 + budget
    assert_double_truncation(out, wire)
    # The inquiry selection is a separate local seat: the same policy, applied once to its own request.
    assert wire.payloads[2]['options']['num_predict'] == 4096
    assert len(result['rounds']) == 1
    assert {k: result['rounds'][0][k] for k in ('ending', 'decision', 'by', 'step')} == {
        'ending': 'reply_budget', 'decision': 'representation_incomplete', 'by': 'ending', 'step': 'reissue'}
    assert not (out / 'receiver.jsonl').exists()
    assert not (out / 'round_01/calls.jsonl').exists()
    inquiry = read_inquiry(out)
    assert inquiry['knowledge']['facts'][0]['observation']['status'] == 'returned'
    assert inquiry['knowledge']['facts'][0]['observation']['value'] == {'type': 'int', 'value': '1'}
    evidence = request_repair(inquiry)
    assert evidence['judgment'] == 'representation_incomplete'
    assert evidence['rejected'] == []
    assert 'fill_failure' not in evidence
    assert inquiry['repair']['fill_failure']['reply'] == PARTIALS[-1]
    candidate = json.loads((out / 'inquiry_01/candidate.json').read_text())
    assert candidate['status'] == 'proposed' and candidate['disposition'] == 'proposed_for_play'
    assert len(checks.calls) == 1
    assert all(replay.left == 0 for replay in runner.replays.values())
    final = json.loads((out / 'round_01/contract.json').read_text())
    assert final['body'][0]['premises'] == original['body'][0]['premises']
    assert final['body'][0]['intent_test'] == original['body'][0]['intent_test']
    assert json.loads((out / 'repair-memory.json').read_text()) == {}
    if accepted:
        assert admitted[0][0] == out / 'round_01'


@pytest.mark.parametrize('selection', [
    json.dumps({'answer': {'operation': 'compile', 'source': 'def broken(:\n    pass', 'claim': 'Check syntax.', 'revision_of': None}}),
    changed_interface_experiment(),
    STOP,
])
def test_no_usable_experiment_refuses_without_another_writer(tmp_path, monkeypatch, selection):
    out = tmp_path / 'run'
    admitted = checked_admission(monkeypatch)
    wire = TruncatedWire(selection)
    runner = Rounds(out, initial_is_unmeasured)
    result = line.execute_line(written(tmp_path, whole_body()), out, WRITER, 'local', 2,
                               chat=wire, runner=runner, inquiry_budget=1)
    assert result['outcome'] == 'escalated'
    assert result['escalated'][0]['why'] == 'refused:inquiry:no_candidate'
    assert result['rounds'][0]['decision'] == 'representation_incomplete'
    assert wire.calls == 3 and not admitted
    assert_double_truncation(out, wire)
    assert not (out / 'round_01').exists()
    assert not (out / 'receiver.jsonl').exists()
    assert json.loads((out / 'repair-memory.json').read_text()) == {}
    assert all(not replay.ran for replay in runner.replays.values())


@pytest.mark.parametrize('seeded', [False, True])
def test_contradicted_runtime_body_guides_writer_and_remembers_only_actual_candidate(tmp_path, monkeypatch, seeded):
    out = tmp_path / 'run'
    admitted = checked_admission(monkeypatch)
    monkeypatch.setattr(junction, 'run', Junctions(False))
    good = {'holes': {'body': fixture('clamp')['contract']['body'][0]['code']}}
    wire = TruncatedWire(experiment('return high'), json.dumps(good))
    runner = Rounds(out, initial_is_unmeasured, replay_round(fixture('clamp')))
    original = whole_body()
    seed = None
    if seeded:
        retained = learning.retain(learning.empty(), original, 'clamp', {
            'id': 'interior', 'call': 'clamp(2, 1, 3)', 'observed': {'returns': '2'},
        })
        assert retained['status'] == 'retained'
        seed = written(tmp_path, retained['memory'], 'learning.json')
    result = line.execute_line(written(tmp_path, original), out, WRITER, 'local', 2,
                               chat=wire, runner=runner, inquiry_budget=1, learning_memory_file=seed)
    assert result['outcome'] == 'done' and wire.calls == 4
    assert admitted[0][0] == out / 'round_01'
    assert_double_truncation(out, wire)
    assert len(result['rounds']) == 1
    assert result['rounds'][0]['ending'] == 'reply_budget'
    assert result['rounds'][0]['decision'] == 'representation_incomplete'
    assert not (out / 'receiver.jsonl').exists()
    candidate = json.loads((out / 'inquiry_01/candidate.json').read_text())
    assert candidate['disposition'] == 'rejected_by_learning'
    assert candidate['continuation'] == 'writer:learning:contradicts'
    assert candidate['status'] == ('unavailable' if seeded else 'proposed')
    rejected_reply = candidate['learning_rejections'][0]['reply'] if seeded else candidate['reply']
    memory = json.loads((out / 'repair-memory.json').read_text())['clamp']
    assert repair.rejected_candidates(memory, memory['basis']) == [rejected_reply]
    held = repair.recall(memory, memory['basis'], rejected_reply)
    assert held is not None
    assert held['judgment'] == 'code_wrong' and held['ending'] == 'learning:contradicts'
    assert held['witnesses'] and held['evidence_round'] == str(out / 'inquiry_01')
    assert request_repair(read_inquiry(out))['rejected'] == []
    [logged] = rows(out / 'round_01/calls.jsonl')
    context = json.loads(logged['request']['messages'][0]['content'])
    guidance = context['repair']
    assert guidance['judgment'] == 'code_wrong' and guidance['ending'] == 'learning:contradicts'
    assert guidance['origin'] == {'ending': 'reply_budget', 'judgment': 'representation_incomplete',
                                   'evidence_round': str(out / 'round_00')}
    assert guidance['rejected'] == [rejected_reply]
    assert guidance['witnesses'] == held['witnesses']
    assert guidance['learning_check']['status'] == 'contradicts'
    assert guidance['fill_failure']['reply'] == PARTIALS[-1]
    assert 'executable inquiry candidate contradicts' in guidance['instruction']
    assert context['learning']['constraints']
    assert logged['learning']['status'] == 'compatible'
    assert learning.validate(json.loads((out / 'learning-memory.json').read_text()))['rules']
    final = json.loads((out / 'round_01/contract.json').read_text())
    assert final['body'][0]['premises'] == original['body'][0]['premises']
    assert final['body'][0]['intent_test'] == original['body'][0]['intent_test']
    assert all(replay.left == 0 for replay in runner.replays.values())


@pytest.mark.parametrize('ceiling', [1, 2])
def test_repeated_inquiry_candidate_is_excluded_and_continuation_obeys_ceiling(tmp_path, monkeypatch, ceiling):
    out = tmp_path / 'run'
    admitted = checked_admission(monkeypatch)
    repeated = returning('high')
    later = [STOP, repeated] if ceiling == 2 else []
    wire = TruncatedWire(experiment('return high'), repeated, *later)
    runner = Rounds(out, *([initial_is_unmeasured] * (ceiling + 1)))
    result = line.execute_line(written(tmp_path, whole_body()), out, WRITER, 'local', ceiling,
                               chat=wire, runner=runner, inquiry_budget=1)
    assert result['outcome'] == 'escalated'
    assert result['escalated'][0]['why'] == 'decompose'
    assert wire.calls == 2 + 2 * ceiling and not admitted
    assert len(result['rounds']) == ceiling
    assert result['rounds'][0]['decision'] == 'representation_incomplete'
    assert not (out / 'receiver.jsonl').exists()
    assert not (out / f'round_{ceiling + 1:02d}').exists()
    for index in range(1, ceiling + 1):
        [logged] = rows(out / f'round_{index:02d}/calls.jsonl')
        assert logged['fill'] == 'bad_reply:repeated'
    memory = json.loads((out / 'repair-memory.json').read_text())['clamp']
    assert repair.rejected_candidates(memory, memory['basis']) == [json.loads(repeated)]
    held = repair.recall(memory, memory['basis'], json.loads(repeated))
    assert held is not None and held['ending'] == 'learning:contradicts' and held['witnesses']
    assert all(not replay.ran for replay in runner.replays.values())


def test_inquiry_zero_preserves_reply_budget_escalation(tmp_path, monkeypatch):
    out = tmp_path / 'run'
    admitted = checked_admission(monkeypatch)
    wire = TruncatedWire()
    result = line.execute_line(written(tmp_path, whole_body()), out, WRITER, 'local', 2,
                               chat=wire, runner=Rounds(out, initial_is_unmeasured), inquiry_budget=0)
    assert result['outcome'] == 'escalated' and result['escalated'][0]['why'] == 'reply_budget'
    assert result['rounds'] == [] and wire.calls == 2 and not admitted
    assert_double_truncation(out, wire)
    assert not (out / 'inquiry_01').exists()
    assert not (out / 'receiver.jsonl').exists()
    assert json.loads((out / 'repair-memory.json').read_text()) == {}


@pytest.mark.parametrize('contradicted', [False, True])
def test_parseable_partial_journal_entry_never_becomes_rejected_code(tmp_path, monkeypatch, contradicted):
    """Adversarial cached reply: journal parsing must not assign a behavior judgment.

    Actual wire truncations stay intact. The extra journal row deliberately models
    a parseable partial observation, which current _sent itself does not produce.
    """
    original_log = contract._log
    partial = {'holes': {'body': []}}

    def journal(folder, entry):
        original_log(folder, entry)
        if entry.get('reply') == PARTIALS[-1]:
            original_log(folder, {**entry, 'reply': json.dumps(partial), 'adversarial_journal_fixture': True})

    monkeypatch.setattr(contract, '_log', journal)
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, 'run', Junctions(False))
    out = tmp_path / 'run'
    good = {'holes': {'body': fixture('clamp')['contract']['body'][0]['code']}}
    selections = [experiment('return high'), json.dumps(good)] if contradicted else [experiment('return min(max(value, low), high)')]
    wire = TruncatedWire(*selections)
    result = line.execute_line(written(tmp_path, whole_body()), out, WRITER, 'local', 2,
                               chat=wire, runner=Rounds(out, initial_is_unmeasured, replay_round(fixture('clamp'))), inquiry_budget=1)
    assert result['outcome'] == 'done' and wire.calls == (4 if contradicted else 3)
    assert len(assert_double_truncation(out, wire)) == 3
    assert request_repair(read_inquiry(out))['rejected'] == []
    memory = json.loads((out / 'repair-memory.json').read_text())
    if contradicted:
        saved = memory['clamp']
        assert repair.rejected_candidates(saved, saved['basis']) == [json.loads(returning('high'))]
        assert repair.recall(saved, saved['basis'], partial) is None
        [logged] = rows(out / 'round_01/calls.jsonl')
        assert partial not in json.loads(logged['request']['messages'][0]['content'])['repair']['rejected']
    else:
        assert memory == {}


@pytest.mark.parametrize('ceiling', [1, 2])
def test_representation_round_counts_toward_ceiling_and_is_valid_later_history(tmp_path, monkeypatch, ceiling):
    out = tmp_path / 'run'
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, 'run', Junctions(False))
    later = [json.dumps({'decision': 'code_wrong'}), experiment('return min(max(value, low), high)')] if ceiling == 2 else []
    wire = TruncatedWire(experiment('return high', 'clamp(4, 1, 3)'), *later)
    plays = [initial_is_unmeasured, replay_round(fixture('clamp_failing'))]
    if ceiling == 2:
        plays.append(replay_round(fixture('clamp')))
    next_calls = []
    original_next = decisions.receiver_next

    def next_step(decision, current, history, *args):
        next_calls.append((decision, copy.deepcopy(history)))
        return original_next(decision, current, history, *args)

    monkeypatch.setattr(decisions, 'receiver_next', next_step)
    result = line.execute_line(written(tmp_path, whole_body()), out, WRITER, 'local', ceiling,
                               chat=wire, runner=Rounds(out, *plays), inquiry_budget=1)
    assert_double_truncation(out, wire)
    assert len(result['rounds']) == ceiling
    assert result['rounds'][0]['decision'] == 'representation_incomplete'
    assert wire.calls == (3 if ceiling == 1 else 5)
    if ceiling == 1:
        assert result['outcome'] == 'escalated'
        assert result['escalated'][0]['why'] == 'decompose'
        assert next_calls == []
    else:
        assert result['outcome'] == 'done'
        assert next_calls[0][0] == 'code_wrong'
        assert next_calls[0][1][0]['decision'] == 'representation_incomplete'
        assert result['rounds'][1]['step'] == 'reissue'


def test_investigate_route_skips_receiver_and_next_step_and_stops_at_ceiling():
    def never(*args):
        raise AssertionError('investigation must not call judgment adapters')

    calls = []

    def play(path, excluded):
        return {'played': 'run', 'contract': 'filled.json', 'done': False,
                'handbacks': [{'function': 'f', 'ending': 'reply_budget', 'evidence': 'unchanged'}]}

    def reissue(path, function):
        calls.append((path, function))
        return 'reissued.json'

    result = line.run_line('initial.json', 'local', 1, play, never, never, never, reissue, never,
                           route=lambda handback: 'investigate')
    assert calls == [('filled.json', 'f')]
    assert result['escalated'] == [{'function': 'f', 'why': 'ceiling'}]
    assert result['rounds'] == [{'function': 'f', 'ending': 'reply_budget', 'evidence': 'unchanged',
                                 'decision': 'representation_incomplete', 'by': 'ending', 'step': 'reissue'}]
