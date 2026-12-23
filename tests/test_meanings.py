"""Every brief's own examples hold of the meanings written by hand in fixtures/meanings/corpus.py. The words of the language are given their
values here in plain Python, so this checks the meanings and the vocabulary, not the language's evaluator."""

import ast
import doctest
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "fixtures"))
from meanings.corpus import MEANINGS  # noqa: E402

TASKS = HERE.parent / "experiments" / "stress-20261205" / "tasks"


def fix(step, start):
    for _ in range(1000):
        after = step(start)
        if after == start:
            return start
        start = after
    raise AssertionError("no fixed point in 1000 steps")


def fold(step, items, start):
    for item in items:
        start = step(start, item)
    return start


def distinct(items):
    return [x for i, x in enumerate(items) if x not in items[:i]]


WORDS = dict(
    fix=fix, fold=fold, distinct=distinct, take=lambda xs, n: xs[:max(n, 0)], drop=lambda xs, n: xs[max(n, 0):], flat=lambda xs: [y for x in xs for y in x],
    count=lambda xs, x: sum(1 for y in xs if y == x), position=lambda xs, x: xs.index(x), numbers=lambda a, b: list(range(a, b)),
    split=lambda s, sep=None: s.split(sep), join=lambda sep, xs: sep.join(xs), upper=str.upper, lower=str.lower, strip=lambda s, cs: s.strip(cs),
    starts_with=lambda s, p: s.startswith(p), text_of=str, number=int, letter=str.isalpha, digit=str.isdecimal,
    put=lambda m, k, v: {**m, k: v}, get=lambda m, k, d: m[k] if k in m else d, keys=list,
    len=len, min=min, max=max, sum=sum, abs=abs, sorted=sorted, all=all, any=any, set=set)


def build(task, class_name, signatures):
    """The callables of a task, made from its meaning: functions, or one class whose instances hold the state roles."""
    m = MEANINGS[task]
    shared = dict(WORDS)
    if "uses" in m:
        shared.update(build(m["uses"], None, None))
    names = m.get("names", {})

    def scope(values):
        env = {**shared, **values}
        for name, (params, body) in names.items():
            env[name] = eval(f"lambda {', '.join(params.split())}: {body}", env)
        return env

    def call(name, values, state):
        env = scope({**values, **state})
        assert eval(m.get("given", {}).get(name, "True"), env), f"{name} called outside what the brief allows"
        live = [case for case in m["cases"][name] if eval(case[0], env)]
        assert len(live) == 1, f"{len(live)} cases hold of {name}({values})"
        _when, effects, outcome = live[0]
        after = {role: eval(text, env) for role, text in effects.items()}
        if outcome.startswith("raises "):
            raise {"ValueError": ValueError, "IndexError": IndexError}[outcome[7:]]
        return after, eval(outcome[2:], env) if outcome else None

    if "state" not in m:
        return {name: (lambda *a, _n=name, _p=params.split(): call(_n, dict(zip(_p, a)), {})[1]) for name, params in m["params"].items() if "cases" in m}

    class Model:
        def __init__(self):
            self.state = {role: eval(start) for role, (_sort, start) in m["state"].items()}

        def __getattr__(self, name):
            def method(*args):
                after, result = call(name, dict(zip(signatures[name], args)), self.state)
                self.state = {**self.state, **after}
                return result
            return method

    return {class_name: Model}


def declared(folder):
    tree = ast.parse((folder / "decl.py").read_text())
    cls = next((n for n in tree.body if isinstance(n, ast.ClassDef)), None)
    if cls is None:
        return None, None
    return cls.name, {f.name: [a.arg for a in f.args.args[1:]] for f in cls.body if isinstance(f, ast.FunctionDef)}


def blocks(folder):
    text = (folder / "brief.txt").read_text()
    return [b for b in text[text.index(">>>"):].split("\n\n") if ">>>" in b] if ">>>" in text else []


WITH_CASES = [t for t in MEANINGS if "cases" in MEANINGS[t]]


@pytest.mark.parametrize("task", WITH_CASES)
def test_the_briefs_examples_hold_of_the_meaning(task):
    folder = TASKS / task
    made = build(task, *declared(folder))
    ran = 0
    for block in blocks(folder):
        env = dict(made)
        for example in doctest.DocTestParser().get_examples(block + "\n"):
            source = example.source.strip()
            if example.exc_msg is not None:
                with pytest.raises(Exception) as caught:
                    eval(source, env)
                assert type(caught.value).__name__ == example.exc_msg.split(":")[0].strip(), source
            elif isinstance(ast.parse(source).body[0], ast.Expr):
                got = eval(source, env)
                assert example.want == "" or got == ast.literal_eval(example.want), f"{source}: {got!r}, the brief says {example.want}"
            else:
                exec(source, env)
            ran += 1
    assert ran, "no example ran"


@pytest.mark.parametrize("task", [t for t in MEANINGS if "holds" in MEANINGS[t] and not MEANINGS[t].get("collides")])
def test_the_briefs_examples_satisfy_what_must_hold(task):
    (name, params), = MEANINGS[task]["params"].items()
    for block in blocks(TASKS / task):
        for example in doctest.DocTestParser().get_examples(block + "\n"):
            args = [ast.literal_eval(a) for a in ast.parse(example.source.strip()).body[0].value.args]
            env = {**WORDS, **dict(zip(params.split(), args)), "result": ast.literal_eval(example.want)}
            assert all(eval(text, env) for text in MEANINGS[task]["holds"][name]), example.source


def test_the_one_brief_that_contradicts_itself_allows_no_result():
    claims = MEANINGS["adjust_value"]["holds"]["adjust"]
    assert not any(all(eval(c, {"value": 3, "result": r}) for c in claims) for r in range(-20, 20))


def test_every_task_has_a_meaning():
    found = {str(p.parent.relative_to(TASKS)) for p in TASKS.rglob("brief.txt")}
    assert {t for t in found if not t.endswith(("level1", "level2", "level3"))} == set(MEANINGS)


# What the authors' intent.md files say and the briefs' examples do not reach.

INTENDED = {
    "library_desk/level4": [("add_book", ("A", 1), 1), ("wait_for", ("ann", "A"), 0), ("lend", ("bob", "A"), True), ("wait_for", ("ann", "A"), 1),
                            ("wait_for", ("cy", "A"), 2), ("wait_for", ("ann", "A"), 1), ("give_back", ("bob", "A"), True), ("holdings", ("ann",), ["A"]),
                            ("wait_for", ("cy", "A"), 1)],
    "session_cache/level4": [("put", ("a", "x"), None), ("drop", ("a",), True), ("drop", ("a",), False)],
    "stock_room/level4": [("receive", ("bolt", 4), 4), ("reserve", ("o1", "bolt", 4), True), ("reserve", ("o2", "bolt", 1), False)],
}


@pytest.mark.parametrize("task", list(INTENDED))
def test_the_authors_intent_holds_of_the_meaning(task):
    name, signatures = declared(TASKS / task)
    model = build(task, name, signatures)[name]()
    for method, args, want in INTENDED[task]:
        assert getattr(model, method)(*args) == want, (method, args)
