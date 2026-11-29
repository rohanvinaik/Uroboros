"""Focused offline acceptance on the indexed original v3 public cut."""

import ast
from copy import deepcopy
import json
import socket

import pytest

from scripts.replay_corpus_decisions import (
    CASES,
    DEFAULT_CORPUS,
    InferenceForbidden,
    PublicCut,
    _review_orderbook,
    _run_cli,
    attempt,
    orderbook_fixture,
    props,
    replay_case,
    sha,
    user_text,
)
from uroboros.harness import contract, detective, model


def _read(out, name):
    return json.loads((out / name).read_bytes())


def _passed(receipt):
    return {row['id'] for row in receipt['rows'] if row['status'] == 'passed'}


@pytest.fixture
def run_case(tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')

    def run(number):
        out = tmp_path / str(number)
        report = replay_case(CASES[number], DEFAULT_CORPUS, out)
        assert all(report['checks'].values()), {
            'checks': report['checks'], 'cut': report['cut'], 'native_attempts': report['native_attempts'],
            'receipt': str(out / 'replay_summary.json'),
        }
        assert not report['live_model_initiation']
        assert report['withheld']['independent_evaluation'] == 'not opened or provided'
        assert not (out / report['withheld']['reply']).exists()
        first = report['proposal_prefix'][0]
        assert first['wire']['same_reply_form']
        argv = report['replay_argv']
        original = report['original']['manifest_cli_args']
        assert argv[argv.index('--path') + 1] == original[original.index('--path') + 1]
        assert argv[argv.index('--starter') + 1] != argv[argv.index('--path') + 1]
        for row in report['proposal_prefix']:
            path = attempt(row['attempt'], 'reply.txt')
            assert sha((out / path).read_bytes()) == row['reply_sha256'] == report['exposed_sha256'][path]['sha256']
            assert _read(out, attempt(row['attempt'], 'decision.json'))['telemetry'] == row['archived_telemetry']
        successor = report['next_request']
        assert sha((out / successor['path']).read_bytes()) == successor['sha256']
        return out, report

    return run


def test_job_scheduler_same_selected_source_gets_scoped_fifo_warrant(run_case):
    out, report = run_case(45)
    historic = report['historical_comparison']['boards']
    old = historic['run/receiver_inquiry.json']
    old_attempt = report['proposal_prefix'][-1]['archived_decision']
    assert old_attempt['selected'] and old_attempt['candidate'] == old['source_sha256']
    new = _read(out, 'run/receiver_inquiry.json')
    n = report['cut']['attempt']
    construction = _read(out, attempt(n, 'decision.json'))['construction']
    warrant = construction['warrant']
    assert warrant['relation']['rule'] == 'priority_fifo_retry_requeue'
    assert warrant['source_sha256'] == new['source_sha256'] == old['source_sha256']
    assert warrant['behavior_basis'] == new['behavior_basis']['active']
    assert warrant['standing'] == 'checked_expectation_not_causal_attribution'
    new_rows = _read(out, 'run/coverage/observations.json')
    old_rows = historic['run/coverage/observations.json']
    row = next(row for row in new_rows['rows'] if row['id'] == warrant['row'])
    assert row in old['contradicted']
    assert row['status'] == 'contradicted' and row['step'] == warrant['prefix'][-1]
    assert row['observed'] == warrant['observed'] == {'return': 'high'}
    assert row['step']['expect'] == warrant['expected'] == {'return': 'low'}
    assert _passed(old_rows) <= set(warrant['protected']) <= _passed(new_rows)
    request = _read(out, report['next_request']['path'])
    assert props(request) == set(construction['scope'])
    text = user_text(request)
    assert warrant['key'] in text and warrant['relation']['rule'] in text
    assert report['historical_comparison']['next_writer_form_changed']


def test_sweep_line_keeps_prior_passes_and_does_not_adopt_no_gain_edit(run_case):
    out, report = run_case(65)
    before, rejected = report['proposal_prefix'][-2:]
    a = _read(out, attempt(before['attempt'], 'decision.json'))
    b = _read(out, attempt(rejected['attempt'], 'decision.json'))
    assert a['candidate'] == before['archived_decision']['candidate'] == b['baseline']
    assert b['candidate'] == rejected['archived_decision']['candidate'] != b['baseline']
    checked = b['semantic_decision']
    evidence = checked['evidence']
    assert checked['action'] == 'retain_incumbent'
    assert evidence['reason'] == 'no_checked_improvement'
    old_passes = set(before['archived_observation_basis']['gained'])
    assert old_passes and old_passes <= set(evidence['protected'])
    prior = _read(out, attempt(before['attempt'], 'candidate/observations.json'))
    new = _read(out, attempt(rejected['attempt'], 'candidate/observations.json'))
    assert old_passes <= _passed(prior) & _passed(new)
    assert not b['transition']['gained'] and not b['transition']['lost']
    assert b['transition']['basis'] == b['transition']['candidate_basis']
    assert any(row.get('step', {}).get('method') == 'max_concurrency'
               and row.get('observed') == {'return': 2} and row['step']['expect'] == {'return': 1}
               for row in prior['rows'] if row['status'] == 'contradicted')
    successor = report['native_attempts'][-1]
    assert successor['baseline'] == evidence['adopted'] == a['candidate']
    assert a['candidate'] in user_text(_read(out, report['next_request']['path']))
    assert report['withheld']['archived_reply_exists']


def test_type_solver_keeps_signatures_and_moves_ast_refusal_to_legal_form(run_case):
    out, report = run_case(80)
    archived = {row['attempt']: row['archived_decision'] for row in report['proposal_prefix']}
    signature = next(row for row in archived.values() if row['code'] == 'interface:signature_change')
    assert any(row['code'] == signature['code'] and row['detail'] == signature['detail']
               for row in report['native_attempts'])
    n = report['cut']['attempt']
    last = _read(out, attempt(n - 1, 'decision.json'))
    refusal = last['construction_refusal']
    prev = _read(out, attempt(refusal['prior_attempt'], 'decision.json'))['construction_refusal']
    assert prev['source_sha256'] == refusal['source_sha256'] and prev['basis'] == refusal['basis']
    # Absolute source coordinates may differ in separate proposal renderings.
    keys = ('method', 'category', 'path', 'direct', 'import')
    assert all(prev['site'][key] == refusal['site'][key] for key in keys)
    assert refusal['site']['method'] == 'surviving_domain'
    assert refusal['site']['category'] == 'ImportFrom'
    assert last['detail'] == archived[n - 1]['detail'] and last['behavioral_observation'] is None
    successor = _read(out, attempt(n, 'decision.json'))
    construction = successor['construction']
    warrant = construction['warrant']
    assert warrant['refusal'] == refusal and not warrant['behavior_authority']
    assert successor['baseline'] == construction['source_sha256'] == refusal['source_sha256']
    statement = warrant['binding']['statement']
    assert isinstance(ast.parse(statement).body[0], ast.ImportFrom)
    assert warrant['binding']['standing'] == 'module_only'
    wire = _read(out, report['next_request']['path'])
    assert props(wire) == set(construction['scope'])
    instruction = '\n'.join(m['content'] for m in wire['messages'] if m['role'] == 'system')
    assert statement in instruction and 'module scope' in instruction
    signatures = _read(out, 'run/receiver_contract.json')['interface']['signatures']
    assert signatures['solve'] in user_text(wire)
    assert report['historical_comparison']['next_writer_form_changed']


def test_orderbook_checks_fills_and_quote_from_one_reviewed_history(run_case):
    out, report = run_case(59)
    authored = _read(out, 'run/receiver_semantic_authoring.json')
    a, b = report['controlled_authoring_turns']
    assert (a['role'], b['role']) == ('author', 'reviewer')
    propose, abstain = a['request']['format']['properties']['answer']['anyOf']
    assert propose['additionalProperties'] is False
    assert set(propose['required']) == {'decision', 'semantic'}
    assert abstain['properties']['decision']['enum'] == ['abstain']
    shape = propose['properties']['semantic']
    assert shape['type'] == 'object' and shape['additionalProperties'] is False
    assert set(shape['required']) == {'contract', 'policy', 'probes', 'citations'}
    assert shape['properties']['experiments']['type'] == 'array'
    assert 'semantic_json' not in json.loads(user_text(a['request']))['instructions']
    answer = json.loads(a['reply'])['answer']
    assert set(answer) == {'decision', 'semantic'} and type(answer['semantic']) is dict
    assert json.loads(b['reply'])['answer']['decision'] == 'confirm'
    assert authored['code'] == 'receiver_semantic_authoring:ready'
    assert authored['authority']['independence'] == 'known'
    assert authored['authority']['author']['call'] != authored['authority']['confirmer']['call']
    original = _read(out, 'run/brief.json')
    assert 'semantic' not in original['interface'] and 'derive_receiver_semantics' not in original['interface']
    assert not any('orderbook-sweep.semantic.json' in path for path in report['exposed_sha256'])
    edited = report['native_attempts'][0]
    assert edited['candidate'] == report['proposal_prefix'][0]['archived_decision']['candidate']
    for path in report['native_boards']:
        if '/semantic_question_' in path:
            question = _read(out, path)
            selected = question['plan']['selected']
            if selected and selected['id'].startswith('sell_across_bids:'):
                break
    else:
        pytest.fail('the reviewed sell branch was not selected in the native board')
    assert question['question']['action'] == 'observe' and question['checked']['action'] == 'repair'
    index = path.rsplit('_', 1)[1].split('.')[0]
    folder = out / 'run' / f'semantic_observations_{index}'
    obs = _read(folder, 'observations.json')
    assert sha((folder / original['path']).read_bytes()) == question['source_sha256'] == edited['candidate']
    assert obs['semantic_execution']['source'] == question['source_sha256']
    assert obs['semantic_execution']['observer'] == question['checked']['epoch']['incumbent']['observer']
    rows = {row['step']['source']['step']: row for row in obs['rows']
            if row.get('step', {}).get('source', {}).get('probe') == selected['id']}
    quote_index = selected['execution']['point']
    fills, quote = rows[quote_index - 1], rows[quote_index]
    assert fills['step']['method'] == 'add_order' and fills['step']['args'][1] == 'sell'
    assert fills['step']['expect'] == {'return': [['high', 's', 104, 3], ['middle', 's', 102, 1]]}
    assert fills['observed'] == {'raises': 'ValueError'} and fills['status'] == 'contradicted'
    assert quote['step']['method'] == 'best_bid' and quote['step']['expect'] == {'return': 102}
    assert quote['observed'] == {'return': 104} and quote['status'] == 'contradicted'
    assert quote['prefix_length'] == fills['prefix_length'] + 1
    assert _passed(_read(out, attempt(1, 'candidate/observations.json'))) <= _passed(obs)
    next_ = _read(out, attempt(report['cut']['attempt'], 'decision.json'))
    assert 'add_order' in next_['construction']['scope'] and next_['baseline'] == edited['candidate']
    assert selected['id'] in user_text(_read(out, report['next_request']['path']))

    # The earlier basis cannot masquerade as this exact, measured sell-side
    # experiment. The controlled reviewer also cannot confirm just one channel.
    baseline = _read(out, 'run/semantic_baseline.json')
    assert not any(row['probe'] == selected['id'] for row in baseline['behavioral']['direct'])
    sheet = json.loads(user_text(b['request']))
    assert _review_orderbook(sheet, original['prose'])
    wrong_fill = deepcopy(sheet)
    wrong_fill['grounded_probes'][0]['execution']['history']['steps'][-2]['expect'] = {'return': []}
    assert not _review_orderbook(wrong_fill, original['prose'])
    wrong_quote = deepcopy(sheet)
    wrong_quote['grounding']['comparisons'][0]['target'] = [104]
    assert not _review_orderbook(wrong_quote, original['prose'])


def test_unsupported_probe_control_is_not_a_checked_gap_or_a_grader(tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    case = CASES[59]
    # An alternate controlled proposal on the *same* authenticated public brief.
    # Claiming an undeclared observation channel cannot stand in for the quote.
    prose = PublicCut(DEFAULT_CORPUS, case).json('run/brief.json')['prose']
    scripted = orderbook_fixture(prose)

    def alternate(payload):
        turn = scripted(payload)
        if turn is None:
            return None
        role, reply, telemetry = turn
        assert role == 'author', 'unsupported proposal must be refused before review'
        answer = json.loads(reply)['answer']
        graph = answer['semantic']['experiments'][0]
        next(action for action in graph['actions'] if action['id'] == graph['observe'])['method'] = 'private_quote'
        return role, json.dumps({'answer': answer}), telemetry

    out = tmp_path / 'unsupported'
    report = replay_case(case, DEFAULT_CORPUS, out, fixture=alternate)
    authored = _read(out, 'run/receiver_semantic_authoring.json')
    assert authored['code'] == 'receiver_semantic_authoring:public_operation'
    assert 'document' not in authored and not any('/semantic_question_' in p for p in report['native_boards'])
    assert not report['checks']['prior_delivery_now_checks_reviewed_branch']
    receipt = _read(out, 'run/build.json')
    assert receipt['outcome'] == 'refused'
    assert all(residual.get('detail') != 'STOP' for residual in receipt['residuals'])
    assert report['checks']['no_later_reply']


def test_archive_allowlist_never_unlocks_held_out_reply():
    cut = PublicCut(DEFAULT_CORPUS, CASES[80])
    withheld = attempt(cut.case.max_prefix + 1, 'reply.txt')
    assert withheld in cut.record['artifacts']
    with pytest.raises(PermissionError, match='not visible'):
        cut.read(withheld)
    cut.retired = True
    with pytest.raises(PermissionError, match='not visible'):
        cut.read(withheld, comparison=True)
    with pytest.raises(PermissionError, match='not visible'):
        cut.read(attempt(1, 'reply.txt'))
    assert not cut.reads and not cut.comparison_reads


@pytest.mark.parametrize('bypass', ['chat', 'socket', 'archive', 'prewritten_frame'])
def test_guard_fails_closed_before_uncontrolled_transport_or_hidden_file(tmp_path, monkeypatch, bypass):
    archive = tmp_path / 'archive'

    def cli(_argv):
        if bypass == 'chat':
            model.chat('unused', {}, 1, 'ollama')
        elif bypass == 'socket':
            with socket.socket() as conn:
                conn.connect_ex(('127.0.0.1', 1))
        elif bypass == 'archive':
            (archive / 'held-out').read_bytes()
        else:
            (tmp_path / 'orderbook-sweep.semantic.json').read_bytes()

    monkeypatch.setattr(contract, 'main', cli)
    with pytest.raises(InferenceForbidden):
        _run_cli([], lambda *_: pytest.fail('not a replay request'), archive)
