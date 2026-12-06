"""Check mode for the compiled evaluator (uroboros/compiled.py). With UROBOROS_CHECK_COMPILED=1 every term the solver compiles is
also evaluated by the interpreter (evaluate.evaluate, the reference) at every environment it is called with, and the two must agree
exactly (same type, same value, same Undefined reason, same exception): the whole suite then checks it over all its calls."""

import os

import pytest

from uroboros import solver
from uroboros.evaluate import evaluate


def same_outcome(compiled, reference) -> bool:
    return type(compiled) is type(reference) and repr(compiled) == repr(reference)


def checked(term):
    from uroboros.compiled import compile_term
    run = compile_term(term)

    def both(env):
        try:
            reference = evaluate(term, env)
        except Exception as exc:
            try:
                run(env)
            except Exception as got:
                assert type(got) is type(exc) and str(got) == str(exc), (term, env, got, exc)
                raise
            raise AssertionError(f"the compiled term did not raise {exc!r}: {term}")
        got = run(env)
        assert same_outcome(got, reference), (term, env, got, reference)
        return got

    return both


@pytest.fixture(autouse=True)
def compiled_checked(monkeypatch):
    if os.environ.get("UROBOROS_CHECK_COMPILED") == "1":
        monkeypatch.setattr(solver, "compile_term", checked)
    yield
