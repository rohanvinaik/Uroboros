"""Stock, inference-disabled handoffs from the exact semantic-closure public cut."""

import ast
import json
import shutil
from pathlib import Path

import pytest

from scripts import record_run, semantic_arc, session_arc
from scripts.replay_corpus_decisions import (
    CASES,
    DEFAULT_CORPUS,
    PublicCut,
    attempt,
    main,
    orderbook_fixture,
    props,
    replay_case,
    sha,
)
from tests.test_harness import _holds
from uroboros.harness import (
    detective,
    interface_build,
    interface_calls,
    interface_shape,
    receiver_ast,
    receiver_constituents,
    receiver_repair_move,
    receiver_specification,
)


def read(root, path):
    return json.loads((root / path).read_bytes())


@pytest.fixture(scope='module')
def handoffs(tmp_path_factory):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    out = tmp_path_factory.mktemp('receiver-handoffs') / 'replays'
    status = main(['--receiver-handoffs', '--out', str(out)])
    reports = read(out, 'replay_summary.json')['cases']
    assert status == 0, {k: v['checks'] for k, v in reports.items()}
    for name, report in reports.items():
        assert not report['live_model_initiation']
        expected = {*report['original']['input_sources'], 'run/brief.json'}
        if name != '80':
            expected.update(attempt(1, part) for part in ('request.json', 'reply.txt', 'decision.json'))
        if name != '59-recipe' or report['original']['original_argv'] is not None:
            expected.add('invocation.json')
        assert set(report['exposed_sha256']) == expected
        assert not set(report['comparison_only']) & {attempt(2, 'reply.txt'), 'grade.json', 'grader.py'}
        if name == '80':
            assert report['proposal_prefix'] == []
            assert not (out / name / attempt(1, 'reply.txt')).exists()
        else:
            [opening] = report['proposal_prefix']
            converted = report['opening_conversion']
            digest = converted['typed_reply_sha256'] if converted else opening['reply_sha256']
            assert digest == sha((out / name / attempt(1, 'reply.txt')).read_bytes())
            if converted:
                raw = read(out / name, attempt(1, 'reply.txt'))
                assert _holds(raw, read(out / name, attempt(1, 'request.json'))['format']) == ''
        assert not (out / name / report['withheld']['reply']).exists()
        assert report['withheld']['independent_evaluation'] == 'not opened or provided'
    return out, reports


def test_scheduler_checks_one_operand_on_the_frozen_observer(handoffs):
    out, reports = handoffs
    run = out / '45' / 'run'
    built = read(run, 'build.json')
    repair, = built['compiled_repairs']
    warrant = repair['warrant']
    execution_steps = warrant['prefix']
    assert [s['method'] for s in execution_steps] == ['submit_priority', 'submit_priority', 'start_next', 'fail', 'start_next']
    assert [s['args'] for s in execution_steps] == [['high', 4, 10], ['low', 5, 10], [0], ['high', 2], [3]]
    assert execution_steps[3]['expect'] == {'return': True}
    directory = run / Path(repair['directory']).name
    prior = (run / 'coverage/job_scheduler.py').read_text()
    compiled = (directory / 'job_scheduler.py').read_text()
    line, col, end_line, end_col = warrant['edit']['ast_span']
    assert line == end_line
    a, b = prior.splitlines(keepends=True), compiled.splitlines(keepends=True)
    assert a[:line-1] == b[:line-1] and a[line:] == b[line:]
    assert a[line-1][col:end_col] == 'self._insertion_order'
    assert b[line-1] == a[line-1][:col] + 'self._queue' + a[line-1][end_col:]
    assert repair['transition']['gained'] == [warrant['row']]
    assert reports['45']['cut'] is None and reports['45']['next_request'] is None
    assert built['outcome'] == 'checked_histories' and built['selected_sha256'] == warrant['candidate_sha256']


def test_rank_controls_do_not_admit_no_reentry_or_foreign_measurement(handoffs, tmp_path):
    out, _ = handoffs
    run = out / '45' / 'run'
    contract = read(run, 'receiver_contract.json')
    spec = read(run, 'brief.json')
    original_rows = read(run, 'attempt_01/candidate/observations.json')
    ordinary = read(run, 'attempt_01/candidate/specification_complexity.json')
    expanded = read(run, 'coverage/specification_complexity.json')
    extended_rows = read(run, 'coverage/observations.json')
    inquiry = read(run, 'receiver_inquiry.json')
    source = (run / 'coverage/job_scheduler.py').read_text()
    public = contract['semantics']['histories']
    extended = [*public, *(check['history'] for check in inquiry['checks'])]
    basis = inquiry['behavior_basis']

    def prepare(raw, histories, measured, transition_basis):
        return receiver_repair_move.prepare_ranked(
            source, contract['interface'], raw, prose=spec['prose'], histories=histories,
            basis=transition_basis, measurement=measured, frame=spec['interface'],
        )

    assert not any(r['status'] == 'contradicted' for r in original_rows['rows'])
    assert prepare(original_rows, public, ordinary, basis['prior']) is None
    assert prepare(extended_rows, extended, expanded, basis['active']) is not None
    assert prepare(extended_rows, extended, ordinary, basis['active']) is None

    # Also execute the exact ranked prefix cut before the reentry, on the
    # same source and frozen observer. No premise or observation is invented.
    check, = inquiry['checks']
    history = {**check['history'], 'steps': check['history']['steps'][:3]}
    no_reentry = [history]
    fresh = interface_build._measure(tmp_path / 'no-reentry', spec, contract['interface'],
                                     {'histories': no_reentry}, source, None, run / 'observer')
    assert fresh['code'] == 'interface:observed'
    assert next(row for row in fresh['rows'] if row['id'] == 'history:0:2')['observed'] == {'return': 'high'}
    assert all(row.get('step', {}).get('method') != 'fail' for row in fresh['rows'])
    digest = sha(source.encode())
    sigma = receiver_specification.measure(no_reentry, fresh, source_sha256=digest)
    no_reentry_basis = interface_build._transition_basis(
        spec, contract['interface'], no_reentry, None, fresh['receiver_execution']['observer_sha256'],
    )
    assert prepare(fresh, no_reentry, sigma, no_reentry_basis) is None


def test_type_contract_compiles_without_exposing_archived_replies(handoffs):
    out, reports = handoffs
    root = out / '80'
    report = reports['80']
    receipt = read(root, 'run/build.json')
    opening = read(root, 'run/compiled_opening/decision.json')
    assert opening == receipt['compiled_opening']
    assert opening['selected'] and not opening['transition']['lost']
    assert report['opening_conversion'] is report['next_request'] is report['cut'] is None
    assert report['withheld']['reply'] == attempt(1, 'reply.txt')
    assert not (root / 'run/attempt_01').exists()
    headers = read(root, 'run/receiver_contract.json')['interface']['signatures']
    assert headers['solve'] == 'def solve(self) -> dict[str, str] | None:'
    source = Path(receipt['selected']).read_bytes()
    assert sha(source) == opening['warrant']['candidate_sha256'] == receipt['selected_sha256']
    members = next(n for n in ast.parse(source).body if isinstance(n, ast.ClassDef)).body
    assert {n.name: interface_shape._signature(n) for n in members if isinstance(n, ast.FunctionDef)
            and n.name in headers} == headers
    assert set(opening['warrant']['lowered_cells']['bodies']) == set(headers)
    assert all(row['status'] == 'passed'
               for row in read(root, 'run/compiled_opening/observations.json')['rows'])


def test_typed_body_control_keeps_fixed_headers(handoffs):
    out, _ = handoffs
    root = out / '80'
    spec = read(root, 'run/brief.json')
    frame = spec['interface']
    baseline = frame['starter']
    header = 'def solve(self) -> dict[str, str] | None:'
    basis = 'b' * 64
    plan = receiver_ast.plan(frame, baseline, None, basis)
    assert plan['schema']['required'] == ['bodies']
    assert plan['headers']['solve'] == header

    def decode(body):
        return interface_calls.decode(frame, baseline, json.dumps({'bodies': {'solve': body}}),
                                      plan, basis=basis)

    assert decode(header + '\n    pass')['code'] == 'construction:payload'
    rendered = decode([{'line': 'return None'}])
    assert rendered['outcome'] == 'written' and rendered['methods'] == ['solve']
    members = next(n for n in ast.parse(rendered['source']).body if isinstance(n, ast.ClassDef)).body
    solve, = [n for n in members if isinstance(n, ast.FunctionDef) and n.name == 'solve']
    assert interface_shape._signature(solve) == header


def test_structured_orderbook_reopens_exact_name_failure_not_quote(handoffs):
    out, reports = handoffs
    root = out / '59'
    report = reports['59']
    first, stop = [read(root, attempt(n, 'decision.json')) for n in (1, 2)]
    assert first['next_action'] == 'retain_progress'
    construction = stop['construction']
    warrant = construction['warrant']
    source = root / attempt(1, 'candidate/orderbook.py')
    measurement = read(root, attempt(1, 'candidate/observations.json'))
    execution = measurement['receiver_execution']
    assert sha(source.read_bytes()) == first['candidate'] == execution['source_sha256'] == warrant['source_sha256']
    assert warrant['behavior_basis'] == first['transition']['candidate_basis']
    assert execution['observer_sha256'] == warrant['observer_sha256']
    for name, digest in execution['observer_sha256'].items():
        assert sha((root / 'run/observer' / name).read_bytes()) == digest
    rows = {r['id']: r for r in measurement['rows']}
    fault, child, independent = [rows[f'history:0:{i}'] for i in (3, 4, 2)]
    assert fault['id'] == warrant['row'] and fault['step'] == warrant['prefix'][-1]
    assert fault['observed'] == warrant['observed'] == {'raises': 'NameError'}
    assert fault['status'] == 'contradicted'
    assert child['observed'] == {'return': 98} and child['step']['expect'] == {'return': 100}
    assert child['status'] == 'contradicted' and child['step']['method'] == 'best_ask'
    assert independent['status'] == 'passed' and independent['observed'] == {'return': 98}
    assert child['id'] not in warrant['protected'] and independent['id'] in warrant['protected']
    site = warrant['site']
    assert site['qualname'] == 'OrderBook.add_order' and site['name'] == 'rest'
    assert source.read_text().splitlines()[site['line'] - 1][site['column']:site['end_column']] == 'rest'
    assert any(r['code'] == 'F821' and 'rest' in r['message'] for r in warrant['corroboration'])
    wire = read(root, report['next_request']['path'])
    assert props(wire) == {'replacement'}
    assert stop['wire_construction']['site'] == warrant['slot']
    assert 'Replace only add_order.body' in wire['messages'][0]['content']
    assert not any('/semantic_question_' in p for p in report['native_boards'])


def test_orderbook_plan_wire_and_joint_probe_on_the_blinded_cut(handoffs):
    out, reports = handoffs
    report = reports['59-recipe']
    author, reviewer = report['controlled_authoring_turns']
    assert (author['role'], reviewer['role']) == ('author', 'reviewer')
    payload = author['request']
    proposed, abstain = payload['format']['properties']['answer']['anyOf']
    assert proposed['additionalProperties'] is False and set(proposed['required']) == {'decision', 'selections'}
    assert set(abstain['required']) == {'decision', 'reason'}
    prompt = json.loads(payload['messages'][0]['content'])
    catalog = prompt['coverage']['call_planning']
    assert catalog['code'] == 'awaiting_values'
    assert all('expect' not in p['steps'][n]['outcome'] for p in catalog['plans'] for n in p['unlock'])
    authored = read(out, '59-recipe/run/receiver_semantic_authoring.json')
    [origin] = authored['witness_recipe']['probes'].values()
    assert origin['call_sheet'] in catalog['plans']
    assert authored['authority']['standing'] == 'independent_model_confirmation'
    checked = read(out, '59-recipe/run/semantic_question_01.json')
    selected = checked['plan']['selected']
    asserts = selected['execution']['history']['steps']
    assert selected['expected'] == 98 and asserts[3]['expect']['return'] == [
        ['s1', 'b1', 100, 5], ['s2', 'b1', 98, 1],
    ]
    assert report['checks']['prior_delivery_now_checks_reviewed_branch']
    assert report['cut']['reason'] == 'new_semantic_question'


def test_dissent_never_seats_the_compiled_recipe(tmp_path):
    if detective.sandbox_state() != 'sandboxed':
        pytest.skip('requires the production candidate sandbox')
    case = CASES[59]
    original = PublicCut(DEFAULT_CORPUS, case).json('run/brief.json')
    scripted = orderbook_fixture(original['prose'])

    def dissent(payload):
        turn = scripted(payload)
        if turn is None or turn[0] != 'reviewer':
            return turn
        role, reply, telemetry = turn
        assert json.loads(reply)['answer']['decision'] == 'confirm'
        return role, json.dumps({'answer': {'decision': 'dissent', 'reason': 'Scripted authority control.'}}), telemetry

    root = tmp_path / 'dissent'
    report = replay_case(case, DEFAULT_CORPUS, root, fixture=dissent)
    authored = read(root, 'run/receiver_semantic_authoring.json')
    assert authored['code'] == 'receiver_semantic_authoring:review_dissent'
    assert authored['authority']['standing'] == 'review_dissent' and 'document' not in authored
    assert authored['coverage']['witnesses']  # compilation alone did not grant authority
    assert not any('/semantic_question_' in p for p in report['native_boards'])
    assert not (root / 'run/receiver_semantic.json').exists()
    assert report['checks']['no_later_reply']


def test_native_handoffs_roundtrip_v3_without_opening_the_future(handoffs, tmp_path):
    out, reports = handoffs
    examples = {
        '45': ('semantic_question', 'plan', 'observation'),
        '59': ('receiver_attempt', 'construction_warrant', 'construction_warrant'),
        '59-recipe': ('semantic_question', 'grounding', 'observation'),
    }
    for name, (kind, before_key, after_key) in examples.items():
        raw = out / name
        case_path = tmp_path / f'{name}.json'
        case = {
            'run_id': f'offline:{name}', 'project_id': 'Uroboros', 'family_id': name,
            'split': 'development', 'mode': 'replay', 'entrypoint': 'build', 'execution_roots': ['run'],
            'inputs': reports[name]['original']['input_sources'], 'provenance': 'replay_summary.json',
        }
        case_path.write_text(json.dumps(case))
        bundle = tmp_path / name
        record = record_run.pack(raw, case_path, bundle)
        assert record_run.verify(bundle) == record
        if name == '45':
            [event] = [e for e in record['iterations'] if e['scope'].startswith('run/ranked_repair_')]
        elif name == '59-recipe':
            [event] = [e for e in record['iterations'] if e['kind'] == kind and 'grounding' in e['evidence']]
        else:
            [event] = [e for e in record['iterations'] if e['kind'] == kind and e['ordinal'] == 2]
        before = session_arc.question(bundle, record, event['id'])
        answer = session_arc.outcome(bundle, record, event['id'])['answers']
        assert before_key in before and after_key in answer
        assert 'reply' not in answer and 'independent_evaluation' not in before
        if name == '45':
            assert before['plan']['selected_role'] == 'current_entry'
            assert answer['checked_action'][0]['value']['gained'] == [before['plan']['row']]
            assert answer['receipt'][0]['value']['selected'] is True
            assert 'selected' not in before and 'checked_action' not in before
        elif name == '59-recipe':
            assert before['grounding']['contrast']['expected'] == 100
            assert (before['grounding']['required_point'], before['grounding']['observed_point']) == (3, 4)
            assert before['grounding']['plan'].startswith('plan:')
            assert before['grounding']['outcomes'][3]['answer']['return'] == [
                ['s1', 'b1', 100, 5], ['s2', 'b1', 98, 1],
            ]
            assert 'checked_action' in answer and 'coverage' not in before
        else:
            assert before['construction_warrant']['type'] == 'checked_binding_prerequisite'

        # Compare the exact before-cut view to a counterfactual future. Pack
        # the future only after the inference-disabled build and original cut.
        future_raw = tmp_path / f'{name}-future-raw'
        shutil.copytree(raw, future_raw)
        successor = future_raw / attempt(3, 'request.json')
        successor.parent.mkdir(exist_ok=True)
        successor.write_text('{"messages": [{"role": "user", "content": "future-writer"}]}')
        successor.with_name('reply.txt').write_text('future-reply')
        for leaf, content in [('grade.json', '{"result":"future-grade"}'), ('grader.py', '# future-grader')]:
            (future_raw / leaf).write_text(content)
        subject = next(p for p in sorted((future_raw / 'run/baseline').glob('*.py')))
        case['evaluation'] = {'receipt': 'grade.json', 'checker': 'grader.py',
                              'subjects': {subject.relative_to(future_raw).as_posix(): sha(subject.read_bytes())}}
        case_path.write_text(json.dumps(case))
        future = tmp_path / f'{name}-future'
        updated = record_run.pack(future_raw, case_path, future)
        assert record_run.verify(future) == updated
        assert session_arc.question(future, updated, event['id']) == before


@pytest.mark.parametrize("tamper", [None, "study", "basis_before", "basis_after", "instruction", "provenance",
                                    "missing_provenance"])
def test_early_v5_request_requires_its_recorded_issuer_and_exact_system_message(tmp_path, tamper):
    scope, provenance = Path("run"), Path("invocation.json")
    issuer = semantic_arc._EARLY_V5_PACKAGE
    invocation = {
        "study_conditions": "study.json",
        **{stage: {"packages": {"uroboros": {"python_source_sha256": "0" * 64 if tamper == stage else issuer}}}
           for stage in ("basis_before", "basis_after")},
    }
    conditions = {"uroboros_source_sha256": "0" * 64 if tamper == "study" else issuer}
    artifacts = {
        "study.json": {"format": "uroboros-study/1", "conditions": conditions},
        str(provenance): invocation,
    }
    if tamper == "provenance":
        provenance = Path("brief.json")
    if tamper == "missing_provenance":
        provenance = None
    index = semantic_arc._Index(tmp_path, artifacts, {"invocation.json"}, lambda path: artifacts[path.name],
                                provenance=provenance)
    full = f"Fill the requested cells. {receiver_constituents.INSTRUCTION}\nFixed headers:\ndef read(self):"
    old = full.replace(receiver_constituents.INSTRUCTION, semantic_arc._EARLY_V5_INSTRUCTION)
    if tamper == "instruction":
        old += "\nAdditional direction."
    request = {"messages": [{"role": "system", "content": old}]}
    assert index.early_v5_instruction(scope, request, full) is (tamper is None)


def test_all_complete_local_archive_bundles_still_verify():
    experiments = DEFAULT_CORPUS.parent
    complete = []
    failures = []
    for location in sorted(experiments.rglob('record.json')):
        if not (location.parent / 'case.json').is_file() or not (location.parent / 'raw').is_dir():
            continue
        stored = json.loads(location.read_bytes())
        if stored.get('format') != record_run.FORMAT:
            continue
        if not all((location.parent / 'raw' / name).is_file() for name in stored['artifacts']):
            continue  # public exports may intentionally omit sealed bytes
        complete.append(location)
        try:
            assert record_run.verify(location.parent) == stored
        except (OSError, ValueError) as exc:
            failures.append((str(location.relative_to(experiments)), str(exc)))
    assert complete, 'no complete v3 bundles available to verify'
    assert not failures, failures
    print(f'Verified {len(complete)} complete archived v3 bundles')


def test_authored_checked_prefix_accepts_the_original_scoped_then_broad_replies(tmp_path):
    from uroboros.harness import build

    archive = (DEFAULT_CORPUS.parent / "corpus-20261128-wave13-sicp-d0973f5" / "runs"
               / "04-placement-feasible-vs-opt")
    prior = archive / "raw" / "run"
    if not (prior / "build.json").is_file() or detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the archived authored placement build and observer")
    previous = json.loads((prior / "build.json").read_text())
    raw = tmp_path / "raw"
    shutil.copytree(archive / "raw" / "inputs", raw / "inputs")
    replies = iter(sorted(prior.glob("attempt_*/reply.txt")))
    issued = []

    def chat(_endpoint, payload, _timeout, _api):
        captured = next(replies)
        expected = json.loads(captured.with_name("request.json").read_text())
        assert expected.get("format") == payload.get("format")
        issued.append(payload)
        return captured.read_text(), {"done_reason": "stop"}

    result = build.build(previous["original"], raw / "run", "qwen3.5-4b", chat=chat, interface_attempts=2)
    assert result["outcome"] == "checked_histories", result["residuals"]
    check, accepted = result["attempts"]
    assert check["wire_construction"]["scope"] == previous["attempts"][0]["construction"]["scope"]
    assert check["candidate"] == previous["attempts"][0]["candidate"]
    assert check["selected"] is False and check["lost"] == []
    assert "format" not in issued[-1] and "construction" not in accepted
    assert result["selected_sha256"] == previous["selected_sha256"]
    assert (raw / "run" / "semantic_question_01.json").is_file()
    case = json.loads((archive / "case.json").read_text())
    case.update(run_id="authored-placement-replay", mode="replay", provenance="run/brief.json")
    manifest = tmp_path / "case.json"
    manifest.write_text(json.dumps(case))
    bundle = tmp_path / "bundle"
    assert record_run.pack(raw, manifest, bundle) == record_run.verify(bundle)
