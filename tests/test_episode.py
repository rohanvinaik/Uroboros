"""The episode record's encoder and decoder (uroboros/episode.py): every value reachable from state.State becomes JSON data with a
"type" tag on each object, and decodes to an equal value. The States are real ones, read by the controller in end-to-end runs
(tests/test_cli.py's fakes and real checker, planner, controller, compiler, observer and admission)."""

import io
import json
import math

import pytest

from uroboros import episode, evaluate, next_move, run, separators
from uroboros.state import State

import test_cli as scenario


def states_read_in(monkeypatch, tmp_path, tools, **build_arguments) -> list[State]:
    """Every State the controller read in one end-to-end run."""
    seen: list[State] = []
    original = next_move.next_move

    def watching(current):
        seen.append(current)
        return original(current)

    monkeypatch.setattr(run.next_move, "next_move", watching)
    tmp_path.mkdir(parents=True, exist_ok=True)
    scenario.build(tmp_path, tools, **build_arguments)
    return seen


def all_states(monkeypatch, tmp_path) -> list[State]:
    scripted = scenario.Script(scenario.DOUBLE + "\n" + scenario.INC)
    found = states_read_in(monkeypatch, tmp_path / "plain", scenario.instruments(scripted, scenario.REQUIRED))
    entries = {**scenario.REQUIRED, **scenario.OPEN}
    asked = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), entries)
    found += states_read_in(monkeypatch, tmp_path / "asked", asked, stdin="A\n",
                            brief=scenario.BRIEF + " The sign of inc's result is left open.")
    smelling = scenario.instruments(
        scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED,
        votes=scenario.smelling_until("# linted", scenario.smell("lint surface", "lint_fix")),
        lint_fix=lambda source, module: source + "\n# linted\n",
        lint_fixable=lambda source, module: frozenset({("calc", "double")}))
    found += states_read_in(monkeypatch, tmp_path / "smelling", smelling)
    wrong = scenario.instruments(scenario.Script("def double(n: int) -> int:\n    return n * 3\n\n" + scenario.INC,
                                                 scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED)
    found += states_read_in(monkeypatch, tmp_path / "wrong", wrong)
    first = "def double(n: int) -> int:\n    return n * 2 + 1\n"
    second = "def double(n: int) -> int:\n    return n * 2 + 2\n"
    rejected = scenario.instruments(scenario.Script(first + "\n" + scenario.INC, second, scenario.DOUBLE), scenario.REQUIRED)
    found += states_read_in(monkeypatch, tmp_path / "rejected", rejected)
    return found


def test_a_real_state_encodes_to_json_with_a_type_tag_and_decodes_to_an_equal_state(monkeypatch, tmp_path):
    states = all_states(monkeypatch, tmp_path)
    assert len(states) >= 12
    for current in states:
        data = episode.encode(current)
        assert data["type"] == "uroboros.state.State"
        text = episode.dumps(data)
        assert json.loads(text) == data
        again = episode.decode(json.loads(text))
        assert again == current
        assert episode.encode(again) == data


def test_every_field_of_every_real_state_round_trips_by_itself(monkeypatch, tmp_path):
    for current in all_states(monkeypatch, tmp_path):
        data = episode.encode(current)
        for name in State.__dataclass_fields__:
            field = episode.decode(data["fields"][name])
            assert field == getattr(current, name), name


def test_the_real_states_hold_the_rich_parts_the_record_must_keep(monkeypatch, tmp_path):
    states = all_states(monkeypatch, tmp_path)
    final = states[-1]
    kinds = set()

    def walk(data):
        if isinstance(data, dict):
            if "type" in data:
                kinds.add(data["type"])
            for item in data.values():
                walk(item)
        elif isinstance(data, list):
            for item in data:
                walk(item)

    for current in states:
        walk(episode.encode(current))
    assert {"uroboros.state.Candidate", "uroboros.obligations.Obligation", "uroboros.transition.Transition",
            "uroboros.terms.Op", "uroboros.separators.Probe", "uroboros.separators.Plan", "uroboros.questions.Question",
            "uroboros.form_plan.FormPlan", "uroboros.admission.Admission", "tuple", "frozenset"} <= kinds
    assert "opaque" not in kinds
    assert final.incumbent is not None


def test_none_is_null_and_never_an_empty_value():
    data = episode.encode(None)
    assert data is None
    assert episode.encode(()) == {"type": "tuple", "items": []}
    assert episode.encode("") == ""
    assert episode.decode(None) is None


@pytest.mark.parametrize("value", [
    0, 1, -7, 2 ** 80, True, False, "", "text", "snow ☃ and a lone \ud800", 1.5, -0.0, 0.0, 1e300,
    (), (1, "a", None), [1, [2, (3,)]], frozenset(), frozenset({1, "b", (2, 3)}), {1, 2}, {}, {"a": 1},
    {(1, 2): "pair", 3: [4]}, b"\x00\xffbytes", complex(1, -2),
])
def test_plain_values_round_trip_exactly_in_type_and_value(value):
    data = episode.encode(value)
    again = episode.decode(json.loads(episode.dumps(data)))
    assert type(again) is type(value) and again == value
    if isinstance(value, float):
        assert math.copysign(1.0, again) == math.copysign(1.0, value)


def test_a_bool_is_not_an_int_and_a_float_is_not_an_int_after_decoding():
    assert episode.decode(json.loads(episode.dumps(episode.encode([True, 1, 1.0])))) == [True, 1, 1.0]
    again = episode.decode(json.loads(episode.dumps(episode.encode([True, 1, 1.0]))))
    assert [type(item) for item in again] == [bool, int, float]


def test_non_finite_floats_are_tagged_and_the_text_holds_no_bare_nan():
    for value in (math.inf, -math.inf):
        data = episode.encode(value)
        assert data["type"] == "float"
        assert episode.decode(json.loads(episode.dumps(data))) == value
    nan = episode.decode(json.loads(episode.dumps(episode.encode(math.nan))))
    assert math.isnan(nan)
    assert "NaN" not in episode.dumps(episode.encode([math.nan, math.inf]))


def test_sets_encode_in_one_order_whatever_their_iteration_order():
    left = episode.dumps(episode.encode(frozenset({"b", "a", "c"})))
    right = episode.dumps(episode.encode(frozenset({"c", "a", "b"})))
    assert left == right


def test_a_singleton_and_a_named_tuple_round_trip():
    assert episode.decode(json.loads(episode.dumps(episode.encode(evaluate.UNLISTED)))) is evaluate.UNLISTED
    answer = separators.Answer("holds", (("n", 1),))
    again = episode.decode(json.loads(episode.dumps(episode.encode(answer))))
    assert type(again) is separators.Answer and again == answer


def test_a_value_the_encoder_has_no_form_for_is_tagged_opaque_with_its_class_and_repr_never_dropped():
    class Odd:
        def __repr__(self):
            return "<odd>"

    data = episode.encode([Odd()])
    assert data[0]["type"] == "opaque"
    assert data[0]["repr"] == "<odd>" and data[0]["class"].endswith("Odd")
    again = episode.decode(data)
    assert isinstance(again[0], episode.Opaque) and again[0].repr == "<odd>"


def test_a_type_tag_outside_the_package_is_refused_by_the_decoder():
    with pytest.raises(ValueError):
        episode.decode({"type": "os.system", "fields": {}})
    with pytest.raises(ValueError):
        episode.decode({"type": "uroboros.state.NoSuchClass", "fields": {}})


def test_the_digest_is_the_sha256_of_the_canonical_text_and_equal_values_share_it():
    first = episode.digest_of(episode.encode((1, "a")))
    assert first == episode.digest_of(episode.encode((1, "a")))
    assert first != episode.digest_of(episode.encode([1, "a"]))
    assert len(first) == 64
