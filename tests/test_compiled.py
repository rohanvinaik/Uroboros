"""uroboros/compiled.py: compile_term(t)(env) is evaluate(t, env), over hand-made terms and over seeded random terms and environments."""

import random

import pytest

from conftest import same_outcome
from uroboros.compiled import compile_term
from uroboros.evaluate import UNLISTED, evaluate
from uroboros.terms import OPS, AtEvent, Apply, Lit, Op, Quant, Role, Var

ROLES = ("x", "y", "z")
VALUES = (0, 1, -1, 2, 7, 100, True, False, 0.0, 1.5, -2.5, "", "a", "ab", (1, 2), [1, 2, 3], [], {"a": 1}, None, UNLISTED)


def random_term(rng: random.Random, depth: int):
    if depth == 0 or rng.random() < 0.25:
        pick = rng.random()
        if pick < 0.4:
            return Lit(rng.choice(VALUES[:-1]))
        if pick < 0.85:
            return Role(rng.choice(ROLES), "int")
        return AtEvent(rng.choice(ROLES), "e1") if pick < 0.95 else Var("v")
    if rng.random() < 0.05:
        return Quant(rng.choice(("all", "any")), "v", rng.choice(ROLES), random_term(rng, depth - 1))
    if rng.random() < 0.02:
        return Apply("r", (random_term(rng, depth - 1),))
    name = rng.choice(sorted(OPS))
    arity = OPS[name]
    count = arity if arity is not None else rng.choice((2, 3) if name in ("and", "or") else (1, 2))
    return Op(name, tuple(random_term(rng, depth - 1) for _ in range(count)))


def random_env(rng: random.Random) -> dict:
    env = {name: rng.choice(VALUES) for name in ROLES if rng.random() < 0.9}
    if rng.random() < 0.5:
        env["x@e1"] = rng.choice(VALUES)
    return env


def outcome_of(run, *arguments):
    try:
        return run(*arguments)
    except Exception as exc:
        return exc


def test_compiled_equals_the_interpreter_over_random_terms_and_environments():
    rng = random.Random(20261205)
    seen_undefined = seen_value = 0
    for _ in range(4000):
        term = random_term(rng, rng.randint(1, 5))
        run = compile_term(term)
        for _ in range(8):
            env = random_env(rng)
            reference = outcome_of(evaluate, term, env)
            got = outcome_of(run, env)
            if isinstance(reference, Exception):
                assert type(got) is type(reference) and str(got) == str(reference), (term, env, got, reference)
            else:
                assert same_outcome(got, reference), (term, env, got, reference)
                seen_undefined += type(reference).__name__ == "Undefined"
                seen_value += type(reference).__name__ != "Undefined"
    assert seen_undefined > 2000 and seen_value > 2000


def test_a_quantifier_and_an_event_role_and_ifelse_agree():
    term = Op("ifelse", (Quant("all", "v", "x", Op("gt", (Var("v"), Lit(0)))), AtEvent("y", "e1"), Lit(5)))
    for env in ({"x": [1, 2], "y@e1": 9}, {"x": [0], "y@e1": 9}, {"x": [1], "y": 3}, {}):
        assert same_outcome(compile_term(term)(env), evaluate(term, env))


def test_an_application_without_relations_raises_as_the_interpreter_does():
    term = Apply("missing", (Lit(1),))
    with pytest.raises(ValueError) as reference:
        evaluate(term, {})
    with pytest.raises(ValueError) as got:
        compile_term(term)({})
    assert str(got.value) == str(reference.value)
