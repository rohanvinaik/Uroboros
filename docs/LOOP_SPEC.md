# M1: the core loop and the Python cassette, for functions

Part of [BUILD_SPEC.md](BUILD_SPEC.md). Requirements are given. The loop produces the function, its tests, and what must be asked.

## Layout

```
uroboros/core/       notation.py requirement.py judge.py shell.py language.py move.py ask.py loop.py
uroboros/languages/  python/ : write.py piece.py run.py engine.py kit.py
uroboros/cli.py      the only module that names a cassette
```
`core/` imports nothing from `languages/`. `cli` picks the kit by name.

## The cycle

1. **Shell.** `core/shell.py` derives branches from the requirements. Where none speaks, the last branch is *unstated*.
2. **Holes.** An outcome described but not given as an expression is a hole. The 4B writes one expression for it; the kit checks it.
3. **Examples.** The kit runs the function on each example's input; the core judges. All must agree before measuring.
4. **Measure.** The kit's engine measures the function and returns the inputs it used and one `Step`.
5. **Judge** every input, by the requirements alone.
6. **Move**, by the table.
7. **Close the shell.** After a pass in which no input is judged `unstated`, the unstated branch goes and the last value branch loses its condition. Measure
   once more. An input the requirements do not cover is still caught by step 5, because judging never reads the code.

Checked by hand (2026-12-23): on `if price >= 100: return 7`, then `raise Unstated`, Detective's first move names input `(99,)` with outcome
`<raised Unstated: fee>`. The question is ready to ask and nothing was invented.

## Judging

Read in this order; the first that applies is the code.

| Code | When | Then |
|---|---|---|
| `excluded` | a `given` is false at the input | drop it: no test, no question |
| `undefined` | a condition or check could not be evaluated | raise it, naming the sentence |
| `unstated` | nothing covers the input | raise it |
| `conflict` | two covering demands (`equals`, `raises`) differ, or a covering requirement fails and no hole produced the outcome | raise it, naming the sentences |
| `disagrees` | a covering requirement fails | back to the hole that produced it |
| `unchecked` | only `described` requirements cover it | keep; the piece is provisional |
| `agrees` | otherwise | keep the input as a test |

An `unchecked` piece may be delivered, and the ending says so with its sentence and expression (the 2026-12-08 ruling on an interpolated reading).

## The move table

`Step.kind` is the core's own word; the Python kit translates Detective's (T8).

| Step | Move |
|---|---|
| `done` | close the shell if it is open; else finish |
| `try` (inputs the engine found) | measure again with them |
| `reach` (conditions the engine could not satisfy) | the 4B supplies inputs (T7); measure again |
| `pin` (inputs whose outcome no test fixes) | judge them; each `agrees` becomes a test; measure again |
| `blocked` | stop, naming its reason |

A raised input is asked before any other move. A pass that brings no input not seen before, with the same `Step`, ends `stopped`. No other step kind
exists: a kit that cannot translate its engine's move returns `blocked` with that move's name.

**Endings and exit codes:** `delivered` 0; `delivered_provisional` 0; `raised` 1 (a question had no answer); `stopped` 2. A fault of Uroboros is 3.

## Attempts at a hole

An attempt's rank: 0 refused by the kit, 1 raised where a value was required, 2 disagrees, 3 no failure. It is progress when the rank rises, or is the
same with fewer failing inputs. The best attempt is kept. The hole ends `stopped` after `1 + (requirements of the hole)` attempts in a row without progress,
or when the model repeats a refused piece.

## Tasks

Each is one module with its tests, tests first. Every function named *pure* is converged by Detective before anything calls it, except where it takes a
dataclass or a callable: those have hand-written tests. `E` is notation text. All dataclasses are frozen. Codes go in `codes.py` under source `loop`
(T0, the lead).

Order: T1. Then T2, T3, T4, T5 and T6 in parallel. Then T7 and T8 in parallel. Then T9. Then T10.

### T1. `core/notation.py`, `core/requirement.py`
```python
# notation
NAMES: frozenset      # abs all any bool dict enumerate float int len list max min range reduce reversed round set sorted str sum tuple zip
METHODS: frozenset    # count endswith find get index intersection isalnum isalpha isdecimal isdigit isspace items join keys lower lstrip replace rstrip split
                      # startswith strip union upper values difference
parse(text) -> ast.Expression                      # ValueError(reason)
evaluate(text, env, definitions=()) -> tuple[str, object]      # ("value", v) or ("undefined", exception class name)
same(a, b) -> bool
# requirement
class Signature:   name: str; params: tuple[tuple[str, str], ...]; returns: str
class Definition:  name: str; params: tuple[str, ...]; text: E
class Requirement: id: str; sentence: str; when: E; kind: str; text: str = ""; example: bool = False
class Problem:     signature: Signature; requirements: tuple[Requirement, ...]; definitions: tuple[Definition, ...] = ()
```
- `parse` refuses, with the reason text in brackets: not one expression (`syntax: <message>`); a node of `Await Yield YieldFrom NamedExpr Starred JoinedStr`
  anywhere (`form: <node>`); an attribute that is not called or not in `METHODS` (`method: <name>`).
- `evaluate` gives the expression `env`, `NAMES` and the definitions, nothing else. An unknown name is `("undefined", "NameError")`. A definition may use
  earlier definitions.
- `same`: equal type and equal value, element by element in list, tuple, dict and set. `7` and `7.0` differ; `True` and `1` differ; two nan are the same.
- `kind` is one of `given equals raises holds described`; any other is `ValueError` in `Requirement`. `given` uses `when` as the condition and has no
  `text`; `described` has no `text`; the others need one. `when` and `text` are parsed at construction, except a `raises` text, which must be an identifier.

*Checks:* `evaluate("price >= 100", {"price": 99})` is `("value", False)`; `"1 // 0"` is `("undefined", "ZeroDivisionError")`; `"x.__class__"`, `"a := 1"` and
`"f'{x}'"` are refused; `same([1], [True])` is false; `reduce(lambda a, b: a + b, xs, 0)` evaluates.

### T2. `core/judge.py`, pure
```python
Outcome = tuple[str, object]      # ("return", value) ("raise", name) ("opaque", repr) ("timeout", None)
judge(problem, args: tuple, outcome, hole: str | None) -> tuple[str, tuple[str, ...]]
```
- The codes and order of the table. The ids returned are those that decided: every one that failed to evaluate; every false `given`; the differing demands;
  the failing ones; for `unchecked` and `agrees`, every covering one; for `unstated`, none. Always in the problem's order.
- `equals` fails on anything but a `return` that is `same`. `raises` fails on anything but that name. `holds` fails on anything but a `return` for which it is
  `True`. `opaque` and `timeout` fail all three.
- An example is judged like any other requirement.

*Checks,* `fee(price: int) -> int`, R1 `price >= 100` equals `7`, R2 `price < 0` raises `ValueError`, R3 `price >= 200` equals `9`, G given `price < 1000`, D `price == 5` described:

| Requirements | args | outcome | hole | Result |
|---|---|---|---|---|
| R1 | 100 | return 7 | none | `agrees` R1 |
| R1 | 100 | return 7.0 | h1 | `disagrees` R1 |
| R1 | 100 | return 7.0 | none | `conflict` R1 |
| R1 | 99 | raise Unstated | none | `unstated` |
| R1 R2 | -1 | raise ValueError | none | `agrees` R2 |
| R1 R3 | 250 | return 7 | none | `conflict` R1 R3 |
| R1 G | 5000 | return 7 | none | `excluded` G |
| R1 D | 5 | return 2 | h1 | `unchecked` D |
| R1 | 100 | timeout | h1 | `disagrees` R1 |

### T3. `core/shell.py`, pure
```python
class Branch: when: E; kind: str; text: str; requirement_ids: tuple[str, ...]      # kind: raise | value | hole | unstated
class Shell:  problem: Problem; branches: tuple[Branch, ...]; closed: bool
derive(problem) -> Shell
close(shell) -> Shell
branch_at(shell, args) -> Branch
```
- Order: every `raises` that is not an example, in order; then each distinct `when` of the `equals`, `holds` and `described` that are not examples, in order of
  first appearance, `True` always last; then, unless a `True` branch exists, `Branch("True", "unstated", "", ())`. Two `when` are the same when their
  `ast.unparse` is.
- For one `when`: the first `equals` gives kind `value` and its text; with no `equals`, one `hole` whose text is `h1`, `h2`, ... in branch order. The ids are all
  those with that `when`.
- With no requirement but examples and `given`, one `hole` with `when` `True`.
- `close` drops the unstated branch and sets the last remaining branch's `when` to `True`, unless that branch is a `raise`; then it changes nothing but
  `closed`. `branch_at` takes the first branch whose `when` is `True` at the arguments; one that does not evaluate is passed over.

*Checks:* the branches of `fee`, `score_band`, `parse_quantity` and `closest_to` (one hole) written out in the test; `score_band` closed ends in the F branch with `when`
`True`; two `equals` on one `when` use the first.

### T4. `core/language.py`
```python
class Piece: code: str; text: str; detail: str           # ok | syntax | form | scope
class Step:  kind: str; inputs: tuple[tuple, ...]; conditions: tuple[str, ...]; reason: str
class Kit(Protocol):
    name: str
    def write(self, shell: Shell, pieces: dict[str, str]) -> str: ...
    def check(self, text: str, names: tuple[str, ...]) -> Piece: ...
    def run(self, source: str, name: str, calls: tuple[tuple, ...]) -> tuple[Outcome, ...]: ...
    def test(self, problem: Problem, kept: tuple[tuple, ...]) -> str: ...
    def measure(self, source: str, tests: str, name: str, inputs: tuple[tuple, ...]) -> tuple[tuple[tuple, ...], Step]: ...
```
Only these types. The tests hold a toy kit, `tests/toy_kit.py`, whose language is the notation itself, whose `measure` returns `done` with the inputs given. A
second test reads the imports of every module of `core/` and fails on any of `languages`.

### T5. `languages/python/write.py`, `piece.py`, pure
`write(shell, pieces)` gives one module, exactly in this form (`fee`, open):
```python
class Unstated(Exception):
    """The requirements do not say what happens here."""


def fee(price: int) -> int:
    if price >= 100:
        return 7
    raise Unstated("fee")
```
- A branch with `when` `True` has no `if`. A `raise` branch is `raise Name`, and a name that is not a builtin exception is declared like `Unstated`. A closed shell
  has no `Unstated`. A definition is a function without annotations, above, in order. `reduce` in use adds `from functools import reduce` as the first line. A
  piece is written as `return <text>`. A hole with no piece is `ValueError`. Two blank lines between definitions; one newline at the end.
- `check(text, names)`: `syntax`, then `form` (T1's forms, or more than 2,000 characters), then `scope` (a name loaded that is not in `names`, not in
  `notation.NAMES` and not bound in the expression, or an attribute `parse` refuses). The first found is the code; `detail` names it. `ok` returns
  `ast.unparse` of it.

*Checks:* the text above; `score_band` closed; `fee = 7` syntax; `prise + 1` scope `prise`; `min(xs, key=lambda x: abs(x - t))` ok.

### T6. `languages/python/run.py`
`run(source, name, calls)` runs the source in one new process of this interpreter (`python -I`), 5 seconds for each call, and returns an outcome for each call in
order. A returned value that survives `ast.literal_eval(repr(v))` as `same` is `return`; else `opaque`. An exception is its class name. After a
timeout the rest run in a new process. Source that does not load gives every call `("raise", <class name>)`. Each call gets its own copy of its arguments.

### T7. `core/ask.py` (the model)
```python
class ModelUnavailable(Exception)
ask_piece(problem, branch, failures: tuple[tuple[str, str], ...], language: str, *, chat) -> str
ask_inputs(problem, condition: str, *, chat) -> tuple[tuple, ...]
```
- `ask_piece`, one user message, lines in this order: `Write one <language> expression for the value of <name>(<a: int, b: str>).`; `When: <when>` unless `True`;
  `What it must be: <sentences, joined by a space>`; for each definition `<name>(<params>) is available.`; `Use only the names <params>.` Then for each
  failure, an assistant turn `{"expression": <earlier text>}` and a user turn with the reason. A kit's refusal reads `Refused: <code>, <detail>.`; a wrong
  outcome reads `At <name>(<args>) it gave <outcome>. <sentence>`. At most the three latest failures. Never a count or a score.
- `chat` is called with `num_predict=400`, `timeout=90`, `temperature=0`, `think=False` and the schema `{"expression": string}`. `reply_incomplete`, bad JSON or a missing key
  returns `""`, which the kit refuses as `syntax`. `unavailable` raises `ModelUnavailable`; the loop ends `stopped`.
- `ask_inputs` sends the signature, then `Give calls for which this is true: <condition>`. The schema is `{"calls": [object]}`, at most five, each with every parameter
  required and none added. `int`, `float` and `str` parameters take an enumeration of the literals of that type in the requirements, and for `int` each plus and minus
  one, or any value of the type; `bool` a boolean; `list[...]` an array and `dict[...]` an object, of the inner type; any other annotation, any value. Returns tuples in
  parameter order, without repeats. Any failure returns `()`.

### T8. `languages/python/engine.py`, `kit.py`
- `measure` writes `<name>.py`, `tests/test_requirements.py` and a `pyproject.toml` (pytest `pythonpath = ["."]`, `testpaths = ["tests"]`, the `detective` marker) in a new
  temporary directory, and runs this interpreter with `-c "from Detective.cli import main; main()" converge <name>.py::<name> --project-root <dir> --deadline 120 --json`,
  one `--input` for each input, as `repr` of the tuple.
- `translate(payload) -> Step`, pure, from `payload["decision"]` only:

| `step.kind` | `plan.kind` | Step |
|---|---|---|
| `done` | | `done` |
| `run` | `witness` | `try`, the items' `input` |
| `supply` | `lines` | `reach`, the items' `guard`; the line of the `Unstated` branch is left out; none left is `done` |
| `supply` | `boundary`, `internal` | `reach`, the items' `condition` |
| `write_test` | `hand_pin`, `repeated` | `pin`, the items' `input`, without repeats |
| any other pair | | `blocked`, `<step.kind>/<plan.kind or "none">: <step.remedy>` |

- `inputs_of(suite, name, params)`, pure: every call of the function in the written suite whose arguments are literals, keyword arguments put in parameter order, and
  each first member of a `parametrize("args, expected", [...])` row. The asserted value is not read.
- `measure` returns the inputs given, the inputs of the suite, and those of the step, without repeats. No JSON on stdout is `blocked` with the last line of stderr.
- `test(problem, kept)`: one test for each kept input, asserting what its first `equals` or `raises` demands, or each `holds`.

*Checks:* `translate` on `tests/fixtures/detective/fee_unstated.json` is `pin` with `(99,)` among its inputs; on `fee_filled.json`, `pin` with `(100,)`.
**The lead first confirms the item keys of `lines`, `boundary` and `internal` plans from recorded payloads and adds them as fixtures.**

### T9. `core/move.py`, `core/loop.py`
```python
next_move(step_kind: str, raised: bool, shell_closed: bool, new_inputs: bool) -> str      # pure
#   ask | close | finish | measure | reach | stop
class Question: call: tuple; outcome: Outcome; code: str; sentences: tuple[str, ...]
class Ending:   code: str; source: str; tests: str; questions: tuple[Question, ...]; provisional: tuple[tuple[str, str], ...]; reason: str
build(problem, kit, *, chat, person, record) -> Ending
```
- `next_move`, first that applies: `raised` gives `ask`; `blocked` gives `stop`; `done` gives `close`, or `finish` when closed; no new input gives `stop`; `reach` gives
  `reach`; else `measure`.
- `person(question) -> Outcome | None`. An outcome becomes a requirement with id `a1`, `a2`, ..., the question's call as the sentence, `when` the parameters equal to the call,
  `equals` or `raises`; `("never", None)` becomes a `given` that excludes the call; `None` ends `raised`. After an answer the shell is derived again, open; a piece is kept for a
  hole with the same `when` and ids.
- One question at a time: the first raised input in the order judged. Each step is written with `record.append`: kinds `move`, `reply`, `compile`, `observation`, `question`,
  `admission`. An answer is a `question` entry with its outcome.

### T10. `cli.py`
`uroboros build --problem FILE.py --out DIR [--language python] [--no-ask]`. The file defines `PROBLEM`. `DIR` must not exist or be empty. Writes the function, its tests and
`run.jsonl`. A question prints the call, what the code does there, and each covering sentence, or `The requirements do not say.`; a reply is a value in the notation,
`raises NAME` or `never`; an empty line is no answer. `[project.scripts] uroboros = "uroboros.cli:main"`.

## The lead's part

- **T0:** the elimination (done), the `loop` codes, the recorded payloads.
- `tests/fixtures/problems.py`: the 16 one-module function tasks as `Problem`s, from the meanings fixture.
- `tests/test_loop_acceptance.py`: those tasks and BUILD_SPEC's function rows, with the real Detective and the real 4B.

## Known limits of M1

- "The list given is not changed" and a performance bound have no form here. They are named in the ending's reason, not checked. M4 checks a bound.
- `adjust_value` contradicts itself; it must end in a `conflict` question.
- How many questions a brief costs is measured on the 16 tasks, not assumed.
