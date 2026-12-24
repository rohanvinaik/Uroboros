"""Compact decoding and real public inquiry obligations; model wire only is scripted."""

import ast
import copy
import itertools
import json

import pytest

from tests.detective_replay import FakeChat
from tests.test_inquiry_candidate import _unit
from tests.test_observer_bindings import experiment, legacy_scan
from uroboros.harness import (
    contract,
    inquiry,
    inquiry_candidate,
    inquiry_schema,
    local_calls,
)


@pytest.fixture
def unit():
    return _unit()


def reply(unit, body="return []", call="f([1])", claim="", revision_of=None):
    frame = inquiry_schema.frame(unit, "f")
    assert frame["status"] == "ready"
    return {"operation": "execute", "definition": frame["prefix"] + body,
            "call": call, "claim": claim, "revision_of": revision_of}


def run(unit, path, *values, **kwargs):
    chat = FakeChat(*(json.dumps({"answer": value}) for value in values))
    result = inquiry.investigate(unit, "f", {"ending": "fix"}, path, contract.LINE_MODEL,
                                 chat=chat, budget=len(values), **kwargs)
    return result, chat


@pytest.mark.parametrize("bad", [None, {}, {"operation": "execute", "source": "f.py", "claim": "", "revision_of": None}])
def test_malformed_or_legacy_execute_never_enters_the_decode_family(unit, bad):
    request = inquiry_schema.request(unit, "f")
    assert request["status"] == "ready"
    assert not local_calls.matches(bad, request["form"])


@pytest.mark.parametrize("definition", ["f.py", "./module.py", "def other(items: list) -> list:\n    return []",
                                        "def f(items: list[int]) -> list:\n    return []", "```python\ndef f(items): pass\n```", None])
def test_definition_filename_interface_and_annotation_changes_are_decoding_exclusions(unit, definition):
    value = reply(unit)
    value["definition"] = definition
    assert not local_calls.matches(value, inquiry_schema.request(unit, "f")["form"])


@pytest.mark.parametrize("call", [None, "module.py", "other([1])", "f(\n[1])", "f([1])\n"])
def test_target_call_envelope_is_a_decoding_constraint(unit, call):
    value = {**reply(unit), "call": call}
    assert not local_calls.matches(value, inquiry_schema.request(unit, "f")["form"])


@pytest.mark.parametrize("call", ["f(items)", "f(len([]))", "f(*[1])", "f(**{'items': []})"])
def test_literal_call_is_an_explicit_post_decode_boundary(unit, call):
    request = inquiry_schema.request(unit, "f")
    value = reply(unit, call=call)
    assert local_calls.matches(value, request["form"])
    result = inquiry_schema.render(request["frame"], value)
    assert result["status"] == "refused"
    assert result["code"] in ("inquiry_schema:call_shape", "inquiry_schema:call_not_literal")


def test_definition_extra_top_level_code_is_refused_without_execution(unit, tmp_path):
    value = reply(unit, body="return []\nprint('extra')")
    assert local_calls.matches(value, inquiry_schema.request(unit, "f")["form"])
    result, _ = run(unit, tmp_path, value)
    assert result["knowledge"]["facts"] == []
    assert result["episodes"][0]["observation"]["code"] == "inquiry_schema:definition_shape"


def test_exact_source_hypothesis_and_candidate_survive_the_public_path(unit, tmp_path):
    value = reply(unit, body="output = []\n    for item in items:\n        output.append(item)\n    return output",
                  call="f([3, 3])", claim="This copy may preserve the two elements.")
    result, chat = run(unit, tmp_path, value)
    expected = value["definition"] + "\nresult = " + value["call"]
    [fact] = result["knowledge"]["facts"]
    assert fact["source"] == expected
    assert fact["representation"]["source"] == fact["representation"]["rendered_source"] == expected
    assert result["knowledge"]["hypotheses"][0]["standing"] == "proposed"
    assert result["knowledge"]["hypotheses"][0]["source"] == expected
    assert result["episodes"][0]["selection"]["value"] == value
    proposed = inquiry_candidate.select(unit, "f", result)
    assert proposed["status"] == "proposed", proposed
    assert proposed["provenance"]["source"] == expected
    assert len(chat.payloads) == 1
    assert chat.payloads[0]["format"]["properties"]["answer"] == inquiry_schema.request(unit, "f")["form"]
    assert json.loads((tmp_path / "inquiry.json").read_text()) == result


def test_syntax_error_has_a_real_compiler_observation_not_a_schema_correctness_claim(unit, tmp_path):
    value = reply(unit, body="return (")
    assert local_calls.matches(value, inquiry_schema.request(unit, "f")["form"])
    result, _ = run(unit, tmp_path, value)
    assert result["knowledge"]["facts"][0]["observation"]["status"] == "compile_error"
    assert result["knowledge"]["facts"][0]["source"] == value["definition"] + "\nresult = " + value["call"]


def test_exact_refused_pair_is_pruned_but_the_same_body_with_another_call_remains(unit, tmp_path):
    first = reply(unit, body="return items.__class__", call="f([1])")
    second = {**first, "call": "f([2])"}
    result, chat = run(unit, tmp_path, first, second)
    assert result["knowledge"]["facts"] == []
    assert len(result["knowledge"]["constraints"]) == 2
    sent_form = chat.payloads[1]["format"]["properties"]["answer"]
    assert not local_calls.matches(first, sent_form)
    assert local_calls.matches(second, sent_form)
    assert "inquiry:attribute_not_allowed" in json.dumps(chat.payloads[1])
    assert result["episodes"][1]["request_representation"]["exclusions"] == [
        {"operation": "execute", "source": first["definition"] + "\nresult = " + first["call"]}]


def test_an_injected_repeated_refusal_fails_local_validation_without_reexecution(unit, tmp_path, monkeypatch):
    value = reply(unit, body="return items.__class__")
    monkeypatch.setattr(inquiry, "_execute", lambda *_: pytest.fail("static refusals do not execute"))
    result, _ = run(unit, tmp_path, value, value)
    assert result["status"] == "selection_failed"
    assert len(result["knowledge"]["constraints"]) == 1
    assert result["episodes"][1]["selection"]["outcome"] == "schema_violation"


def test_scope_change_discards_old_exclusions(unit, tmp_path, monkeypatch):
    value = reply(unit, body="return items.__class__")
    first, _ = run(unit, tmp_path / "first", value)
    monkeypatch.setattr(inquiry, "POLICY", inquiry.POLICY + "-changed")
    second, chat = run(unit, tmp_path / "second", value, memory=first)
    assert second["scope"] != first["scope"]
    assert second["episodes"][0]["request_representation"]["exclusions"] == []
    assert local_calls.matches(value, chat.payloads[0]["format"]["properties"]["answer"])


def test_corrupt_same_basis_source_attestation_refuses_before_call(unit, tmp_path):
    first, _ = run(unit, tmp_path / "first", reply(unit))
    first["knowledge"]["facts"][0]["representation"]["rendered_source"] += "\n"
    calls = []
    result = inquiry.investigate(unit, "f", {}, tmp_path / "second", contract.LINE_MODEL,
                                 budget=1, memory=first, chat=lambda *args: calls.append(args))
    assert result["status"] == "refused" and calls == []
    assert result["residuals"] == [{"code": "inquiry:memory_invalid"}]


def test_ordinary_baseline_projection_is_exact_and_compact_is_explicit(unit, tmp_path):
    repair = {"ending": "fix", "prior_code": "x" * 800, "fill_failure": {"raw": "retained only"}}
    baseline = inquiry.investigate(unit, "f", repair, tmp_path / "baseline", contract.LINE_MODEL, budget=0)
    compact = inquiry.investigate(unit, "f", repair, tmp_path / "compact", contract.LINE_MODEL, budget=0, inquiry_render="compact")
    assert baseline["repair"] == compact["repair"] == repair
    assert baseline["request_representation"]["repair_context"] == inquiry._repair_context(repair)
    assert compact["request_representation"]["repair_render"] == "compact"
    assert compact["request_representation"]["repair_context"]["omissions"]


@pytest.mark.parametrize("mode", [None, "other", 3])
def test_bad_render_mode_refuses_without_a_call(unit, tmp_path, mode):
    calls = []
    result = inquiry.investigate(unit, "f", {}, tmp_path, contract.LINE_MODEL, inquiry_render=mode,
                                 chat=lambda *args: calls.append(args))
    assert result["status"] == "refused" and calls == []
    assert result["residuals"][0]["code"] == "inquiry_render:mode_invalid"


def test_migration_changes_only_header_and_preserves_body_and_call(unit):
    source = "def f(items: list[int]) -> list[tuple[int, int]]:\n    output = []\n    return output\nresult = f([1, 1])"
    before = copy.deepcopy(unit)
    result = inquiry_schema.migrate(unit, "f", source)
    assert result["status"] == "migrated", result
    assert result["source"] == source and unit == before
    assert result["rendered_source"] == "def f(items: list) -> list:\n    output = []\n    return output\nresult = f([1, 1])"
    assert result["transformation"]["call"] == "f([1, 1])"
    old = ast.parse(source).body[0]
    new = ast.parse(result["rendered_source"]).body[0]
    assert isinstance(old, ast.FunctionDef) and isinstance(new, ast.FunctionDef)
    assert [ast.dump(node) for node in old.body] == [ast.dump(node) for node in new.body]


@pytest.mark.parametrize("source", ["f.py", "def f(items):\n    return []", "def f(other):\n    return []\nresult = f([])",
                                      "def f(items):\n    return []\nassert f([]) == []\nresult = f([])",
                                      "def f(items):\n    return []\nresult = f(items)"])
def test_migration_never_invents_missing_calls_or_repairs_an_algorithm(unit, source):
    assert inquiry_schema.migrate(unit, "f", source)["status"] == "refused"


@pytest.mark.parametrize('annotation', ['evil()', 'obj.attr', 'Unknown', 'list[evil()]',
                                      "__import__('os').system('anything')", 'list[' * 9 + 'int' + ']' * 9])
@pytest.mark.parametrize('position', ['argument', 'return'])
def test_migration_does_not_erase_effectful_or_unknown_annotations(unit, annotation, position):
    signature = f'def f(items: {annotation}) -> list:' if position == 'argument' else f'def f(items: list) -> {annotation}:'
    source = signature + '\n    return []\nresult = f([])'
    result = inquiry_schema.migrate(unit, 'f', source)
    assert result == {'status': 'refused', 'code': 'inquiry_schema:migration_annotation_unsupported'}


def test_fixed_field_allocation_excludes_oversized_total_during_decode(unit):
    value = reply(unit, body="return '" + "a" * 2400 + "'", call="f('" + "b" * 2000 + "')")
    assert not local_calls.matches(value, inquiry_schema.request(unit, "f")["form"])
    assert inquiry_schema.render(inquiry_schema.frame(unit, "f"), value) == {"status": "refused", "code": "inquiry_schema:source_limit"}


def test_pruning_budget_refuses_without_dropping_constraints_or_calling(unit, tmp_path, monkeypatch):
    monkeypatch.setattr(inquiry_schema, "MAX_SCHEMA_BYTES", 1)
    calls = []
    result = inquiry.investigate(unit, "f", {}, tmp_path, contract.LINE_MODEL,
                                 chat=lambda *args: calls.append(args), budget=1)
    assert result["status"] == "refused" and calls == []
    assert result["residuals"][0]["code"] == "inquiry_schema:pruning_budget"


def test_positive_wire_pattern_complement_preserves_exact_decoded_values():
    alphabet = ('a', 'b', '\n', '"', '\\', '^', '雪')
    forbidden = ['a\nb', 'a"b', 'a\\b', '^雪', '']
    form = inquiry_schema.string_form(excluded=forbidden, maximum=4)
    for length in range(4):
        for chars in itertools.product(alphabet, repeat=length):
            value = ''.join(chars)
            assert local_calls.matches(value, form) == (value not in forbidden)
    assert form['x-uroboros-string-encoding'] == inquiry_schema.ENCODING
    assert 'not' not in form and '(?!' not in form['pattern']


@pytest.mark.parametrize("exclusions", [None, {}, [{"operation": "execute", "source": None}], [{"operation": "unknown", "source": "x"}]])
def test_malformed_exclusions_never_become_partial_pruning(unit, exclusions):
    result = inquiry_schema.request(unit, "f", exclusions=exclusions)
    assert result['status'] == 'refused'
    assert result['code'] == 'inquiry_schema:exclusions_invalid'


@pytest.mark.parametrize('bad_body,bad_call,changed_call', [
    ('return []', 'f(items)', 'f([1])'),
    ("return []\nprint('extra')", 'f([1])', 'f([2])'),
])
def test_representation_refusal_is_removed_from_next_actual_payload(unit, tmp_path, bad_body, bad_call, changed_call):
    first = reply(unit, body=bad_body, call=bad_call)
    changed = {**first, 'call': changed_call}
    result, chat = run(unit, tmp_path, first, changed)
    [refusal, *_] = result['request_constraints']
    assert refusal['standing'] == 'representation_refusal'
    assert refusal['raw_selection'] == first
    assert not result['knowledge']['constraints']
    actual = chat.payloads[1]['format']['properties']['answer']
    assert not local_calls.matches(first, actual)
    assert not local_calls.matches({**first, 'claim': 'A different interpretation.'}, actual)
    assert local_calls.matches(changed, actual)
    expected = inquiry_schema.request(unit, 'f', exclusions=[{'operation': 'execute', 'source': refusal['source']}])
    assert actual == expected['form']
    assert refusal['reason'] in json.dumps(chat.payloads[1])


def test_restored_representation_refusal_is_freshly_recomputed(unit, tmp_path):
    first_value = reply(unit, call='f(items)')
    first, _ = run(unit, tmp_path / 'first', first_value)
    second, chat = run(unit, tmp_path / 'second', reply(unit), memory=json.loads(json.dumps(first)))
    assert second['knowledge']['facts'][0]['observation']['status'] == 'returned'
    assert not local_calls.matches(first_value, chat.payloads[0]['format']['properties']['answer'])
    assert second['request_constraints'] == first['request_constraints']


@pytest.mark.parametrize('corruption', ['code', 'frame', 'selection', 'container'])
def test_corrupt_request_constraint_cannot_drive_pruning(unit, tmp_path, corruption):
    first, _ = run(unit, tmp_path / 'first', reply(unit, call='f(items)'))
    if corruption == 'code':
        first['request_constraints'][0]['observation']['code'] = 'invented'
    elif corruption == 'frame':
        first['request_constraints'][0]['frame']['header'] = 'def changed():'
    elif corruption == 'selection':
        first['request_constraints'][0]['raw_selection']['call'] = 'f([])'
    else:
        first['request_constraints'] = None
    calls = []
    result = inquiry.investigate(unit, 'f', {}, tmp_path / 'second', contract.LINE_MODEL, memory=first,
                                 chat=lambda *args: calls.append(args))
    assert result['status'] == 'refused' and not calls
    assert result['residuals'][0]['code'] == 'inquiry_schema:request_memory_invalid'


def test_stale_request_constraint_is_named_and_not_applied(unit, tmp_path):
    first, _ = run(unit, tmp_path / 'first', reply(unit, call='f(items)'))
    changed = {**unit, 'doc': 'A changed contract basis.'}
    second, chat = run(changed, tmp_path / 'second', reply(changed), memory=first)
    assert not second['request_constraints']
    assert {'code': 'inquiry_schema:request_constraints_stale'} in second['residuals']
    assert local_calls.matches(reply(changed, call='f(items)'), chat.payloads[0]['format']['properties']['answer'])


def test_field_lengths_have_explicit_finite_quantifiers_below_backend_threshold(unit):
    request = inquiry_schema.request(unit, 'f')
    assert inquiry_schema.MAX_DEFINITION + inquiry_schema.MAX_CALL + len(inquiry_schema.SEPARATOR) == inquiry_schema.MAX_SOURCE
    for kind, limit in [('definition', inquiry_schema.MAX_DEFINITION), ('call', inquiry_schema.MAX_CALL)]:
        value = reply(unit)
        if kind == 'definition':
            prefix = inquiry_schema.frame(unit, 'f')['prefix']
            value[kind] = prefix + 'a' * (limit - len(prefix))
        else:
            value[kind] = 'f(' + 'a' * (limit - 3) + ')'
        assert local_calls.matches(value, request['form'])
        value[kind] = value[kind][:-1] + 'a' + value[kind][-1]
        assert not local_calls.matches(value, request['form'])


def test_two_maximum_sized_refusals_fit_the_production_schema_budget(unit):
    frame = inquiry_schema.frame(unit, 'f')
    values = []
    for char in ('a', 'b'):
        start = frame['prefix'] + 'return []  #'
        definition = start + char * (inquiry_schema.MAX_DEFINITION - len(start))
        call = "f('" + char * (inquiry_schema.MAX_CALL - 5) + "')"
        values.append({**reply(unit), 'definition': definition, 'call': call})
    exclusions = [{'operation': 'execute', 'source': value['definition'] + inquiry_schema.SEPARATOR + value['call']}
                  for value in values]
    assert all(len(row['source']) == inquiry_schema.MAX_SOURCE for row in exclusions)
    request = inquiry_schema.request(unit, 'f', exclusions=exclusions)
    assert request['status'] == 'ready', request
    assert request['schema_bytes'] <= inquiry_schema.MAX_SCHEMA_BYTES
    for value in values:
        assert not local_calls.matches(value, request['form'])
        assert local_calls.matches({**value, 'call': 'f([])'}, request['form'])


@pytest.mark.parametrize('codepoint', [0, 1, 0xD800, 0xDFFF])
def test_outside_alphabet_exclusions_never_reopen_an_execute_branch(unit, codepoint):
    unsupported = chr(codepoint)
    value = reply(unit, body='return "' + unsupported + '"')
    source = value['definition'] + inquiry_schema.SEPARATOR + value['call']
    baseline = inquiry_schema.request(unit, 'f')
    pruned = inquiry_schema.request(unit, 'f', exclusions=[{'operation': 'execute', 'source': source}])
    assert pruned['status'] == 'ready'
    assert not local_calls.matches(value, baseline['form'])
    assert not local_calls.matches({**value, 'call': 'f([2])'}, pruned['form'])
    assert pruned['form'] == baseline['form']


def test_canonical_wire_form_refuses_non_ollama_before_transport(unit, tmp_path, monkeypatch):
    monkeypatch.setenv('UROBOROS_LLM_API', 'openai')
    calls = []
    result = inquiry.investigate(unit, 'f', {}, tmp_path, contract.LINE_MODEL, budget=1,
                                 chat=lambda *args: calls.append(args))
    assert not calls
    assert result['status'] == 'selection_failed'
    assert result['residuals'] == [{'code': 'local_calls:encoding_backend_unsupported', 'episode': 0}]
    [episode] = result['episodes']
    assert episode['selection']['request']['api'] == 'openai'
    assert episode['selection']['records']['records'] == []
    assert episode['selection']['reason'] == 'local_calls:encoding_backend_unsupported'


def test_ordinary_form_still_uses_the_openai_api(monkeypatch):
    monkeypatch.setenv('UROBOROS_LLM_API', 'openai')
    form = {'type': 'object', 'properties': {'decision': {'enum': ['yes']}},
            'required': ['decision'], 'additionalProperties': False}
    chat = FakeChat(json.dumps({'answer': {'decision': 'yes'}}))
    result = local_calls.ask(contract.LINE_MODEL, 'Choose.', form, 'ordinary', chat=chat)
    assert result['outcome'] == 'admitted'
    assert result['value'] == {'decision': 'yes'}
    assert chat.payloads[0]['response_format']['json_schema']['schema']['properties']['answer'] == form


def test_unknown_wire_encoding_is_refused_even_on_ollama(monkeypatch):
    monkeypatch.setenv('UROBOROS_LLM_API', 'ollama')
    form = {'type': 'string', 'x-uroboros-string-encoding': 'unknown'}
    calls = []
    result = local_calls.ask(contract.LINE_MODEL, 'Choose.', form, 'unknown', chat=lambda *args: calls.append(args))
    assert result['reason'] == 'local_calls:encoding_backend_unsupported' and not calls
    assert not local_calls.matches('value', form)
    assert not local_calls.matches('value', None)


def test_a_literal_dialect_key_in_ordinary_enum_data_does_not_change_routing(monkeypatch):
    monkeypatch.setenv('UROBOROS_LLM_API', 'openai')
    value = {'x-uroboros-string-encoding': 'canonical-json/1'}
    form = {'type': 'object', 'enum': [value], 'properties': {'x-uroboros-string-encoding': {'type': 'string'}},
            'required': ['x-uroboros-string-encoding'], 'additionalProperties': False}
    chat = FakeChat(json.dumps({'answer': value}))
    result = local_calls.ask(contract.LINE_MODEL, 'Choose.', form, 'ordinary', chat=chat)
    assert result['outcome'] == 'admitted' and result['value'] == value
    assert chat.calls == 1


def private_request(unit, call='f([(1j, 3)])'):
    migrated = inquiry_schema.migrate(unit, 'f', experiment(unit, call=call))
    assert migrated['status'] == 'migrated', migrated
    return migrated['value']


def test_attested_private_request_refusal_is_excluded_by_original_text(tmp_path):
    unit = legacy_scan()
    first = private_request(unit)
    changed = private_request(unit, 'f([(2j, 3)])')
    result, chat = run(unit, tmp_path, first, changed)
    assert len(result['knowledge']['constraints']) == 2
    row = result['knowledge']['constraints'][0]
    assert row['observation']['code'] == 'inquiry:literal_type'
    assert row['basis'] == result['basis']
    original = first['definition'] + inquiry_schema.SEPARATOR + first['call']
    assert row['representation']['source'] == original
    assert row['source'] == row['representation']['rendered_source'] != original
    assert not local_calls.matches(first, chat.payloads[1]['format']['properties']['answer'])
    assert local_calls.matches(changed, chat.payloads[1]['format']['properties']['answer'])
    assert result['knowledge']['facts'] == []


@pytest.mark.parametrize('damage', ['proof', 'source'])
def test_saved_private_constraint_requires_fresh_matching_basis_attestation(tmp_path, damage):
    unit = legacy_scan()
    first, _ = run(unit, tmp_path / 'first', private_request(unit))
    row = first['knowledge']['constraints'][0]
    if damage == 'proof':
        row['representation']['attestation']['bindings'][0]['renames']['_design_fields_0'] = 'invented'
    else:
        row['source'] += '\n'
        row['experiment'] = inquiry._experiment_key(first['scope'], 'execute', row['source'])
    calls = []
    result = inquiry.investigate(unit, 'f', {}, tmp_path / 'second', contract.LINE_MODEL, memory=first,
                                 chat=lambda *args: calls.append(args))
    assert result['status'] == 'refused' and not calls
    assert result['residuals'] == [{'code': 'inquiry:memory_invalid'}]


def test_another_basis_reuses_closed_refusal_without_borrowing_raw_name_exclusion(tmp_path):
    unit = legacy_scan()
    value = private_request(unit)
    first, _ = run(unit, tmp_path / 'first', value)
    changed = {**unit, 'doc': unit['doc'] + ' Changed contract basis.'}
    second, chat = run(changed, tmp_path / 'second', value, memory=first)
    form = chat.payloads[0]['format']['properties']['answer']
    assert local_calls.matches(value, form)
    assert second['episodes'][0]['status'] == 'refusal_reused'
    assert second['knowledge']['facts'] == []
