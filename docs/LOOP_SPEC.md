# M1: the loop, for functions

Part of [BUILD_SPEC.md](BUILD_SPEC.md). Requirements are given, in Python. The loop produces the function, its tests and what must be asked.

## The cycle

1. **Derive the shell** from the requirements: a branch for each stated condition. Where no requirement speaks, it raises `Unstated`.
2. **Fill the holes.** Only an outcome that is described but not given as an expression is a hole. The 4B writes one expression for it.
3. **`detective converge`** on the function, with the examples as its suite.
4. **Judge every input Detective used** against the requirements.
5. **Carry out Detective's `decision.step`**, or raise.

Checked by hand (2026-12-23): with the shell `if price >= 100: return 7`, then `raise Unstated`, Detective's first move names the input
`(99,)` and the outcome `<raised Unstated: fee>`. That is the question, with nothing invented.

## Judging an input

| Code | When | Move |
|---|---|---|
| `unstated` | no requirement covers the input | raise it |
| `conflict` | two covering requirements demand different outcomes | raise it, naming both sentences |
| `agrees` | every covering requirement holds of the outcome | keep the input as a test of the requirement |
| `disagrees` | one does not hold | back to the hole that produced it; with no hole there, it is `conflict` |
| `undefined` | a condition or check fails to evaluate | raise it, naming the sentence |

Read in the order `undefined`, `unstated`, `conflict`, `disagrees`, `agrees`.

## Carrying out Detective's step

`decision.step.kind`, with `decision.plan.kind` where the kind depends on it. Every value Detective can emit is here.

| step | plan | Move |
|---|---|---|
| `done` | | finish: `delivered` if nothing is raised, else `raised` |
| `run` | `witness` | converge again with the plan's inputs, after judging each |
| `run` | other | run `step.argv` as given, once; the same step again is `stopped` |
| `supply` | `lines`, `boundary`, `internal`, `author`, `sample` | the 4B supplies inputs (T6), then as `witness`; the same plan again is `stopped` |
| `write_test` | `hand_pin`, `repeated` | judge each item's input; write a requirement test where it `agrees`; else as judged |
| `hand_back` | any | `stopped`, naming `remedy` or the plan |
| `stop`, `unknown` | any | `stopped`, naming `remedy` |
| `decide` | | a requirement test fails on the code: treat its input as `disagrees` |

Endings: `delivered`, `raised`, `stopped`. Exit codes 0, 1, 2; 3 is a fault of Uroboros itself.

A difference Detective finds only in type (7 against 7.0) is judged like any outcome: the declared return annotation is a requirement.

## Tasks

Pure functions unless said. `E` is a Python expression as text. An outcome is `("return", value)` or `("raise", name)`.
T1, T2, T3 and T5 may be built in parallel after T0. Then T4 and T6, then T7, then T8.

### T0. Clear the ground
E1 and E2 of BUILD_SPEC. `brief.py`: delete `declared_abstract`, `_declared_role`, `_GENERIC_SORTS` and `Brief.abstract`. `codes.py` and its table in
BUILD_SPEC: delete the rows of removed sources, add source `loop` with the codes of the three tables above and the endings.
*Done:* the gate passes; `python -c "import uroboros.brief"` imports no removed module.

### T1. `requirements.py`
```python
@dataclass(frozen=True)
class Signature:   name: str; params: tuple[tuple[str, str], ...]; returns: str      # (name, annotation)
@dataclass(frozen=True)
class Requirement: id: str; sentence: str; when: E; kind: str; text: str; example: bool = False
covers(req, sig, args) -> "covers" | "silent" | "undefined"
holds(req, sig, args, outcome) -> "holds" | "fails" | "undefined"
judge(reqs, sig, args, outcome) -> tuple[str, tuple[str, ...]]        # a code above, and the ids that decided it
```
- `kind`: `equals` (`text` is E for the result), `raises` (`text` is an exception name), `holds` (`text` is E over the parameters and `result`),
  `described` (`text` is empty: a sentence with no check).
- `args` is a tuple in parameter order. `when` and `text` are evaluated with the parameters, `result` where allowed, and these names only: `abs all any
  bool dict enumerate float int len list max min range reversed round set sorted str sum tuple zip`. A `when` that is not a bool, or any
  exception, is `undefined`.
- `equals` holds when type and value are equal, containers element by element: `7` is not `7.0`, `True` is not `1`. A raised outcome fails `equals` and
  `holds`. `raises` holds only for that name.
- `described` covers and always holds.
- `judge`: demands are made by `equals` and `raises` only. Two covering demands conflict when they differ. An outcome `("raise", "Unstated")` with
  something covering is `disagrees`. The ids are the covering ones that decided; for `unstated`, none.

*Checks,* `sig = fee(price: int) -> int`, R1 `price >= 100` equals `7`, R2 `price < 0` raises `ValueError`, R3 `price >= 200` equals `9`:

| reqs | args | outcome | judge |
|---|---|---|---|
| R1 | (100,) | return 7 | `agrees`, (R1) |
| R1 | (100,) | return 7.0 | `disagrees`, (R1) |
| R1 | (99,) | raise Unstated | `unstated`, () |
| R1 R2 | (-1,) | raise ValueError | `agrees`, (R2) |
| R1 R2 | (-1,) | raise KeyError | `disagrees`, (R2) |
| R1 R3 | (250,) | return 7 | `conflict`, (R1, R3) |
| `when` `price > "a"` | (1,) | return 7 | `undefined`, (its id) |

### T2. `shell.py`
```python
@dataclass(frozen=True)
class Hole:  id: str; when: E; sentences: tuple[str, ...]; requirement_ids: tuple[str, ...]
@dataclass(frozen=True)
class Shell: source: str; holes: tuple[Hole, ...]
derive(sig, reqs) -> Shell
fill(shell, pieces: dict[str, E]) -> str        # ValueError when a hole has no piece, or a piece names no hole
hole_at(shell, sig, args) -> str | None         # the hole whose branch an input takes
```
- `source` is a module: `class Unstated(Exception)`, then the function. Requirements with `example` true make no branch.
- Branches, in this order: each `raises`, in order, `if when: raise Name`; then each distinct `when` text, in order of first appearance: the first
  `equals` with it gives `return text`; with none, one hole for all its `holds` and `described`. A `when` of `True` is written without the `if`, last. With
  no `True` branch the function ends `raise Unstated("<name>")`.
- A hole is the name `HOLE_h1`, `HOLE_h2`, in source order. Text is `ast.unparse` of each expression.
- With no requirement but examples, one hole with `when` `True` and the examples' sentences.

*Checks:* the `fee` shell above, character for character; `parse_quantity` and `score_band` from the meanings fixture; `closest_to` gives one hole; two `equals` on
one `when` use the first.

### T3. `piece.py`
```python
@dataclass(frozen=True)
class Piece: code: str; text: str; detail: str      # code: ok | syntax | shape | scope | repeated
check(text, names, refused: frozenset[str] = frozenset()) -> Piece
```
- `syntax`: `ast.parse(text, mode="eval")` fails; `detail` is the message. `shape`: a node of `Await Yield YieldFrom NamedExpr Starred` at the top,
  or a text over 2,000 characters. `scope`: a loaded name that is not in `names`, not in T1's list and not bound inside the
  expression, or an attribute that begins with `_`; `detail` names it. `repeated`: the `ast.unparse` text is in `refused`.
- `ok` returns the unparsed text.

*Checks:* `7 if price >= 100 else 0` ok; `fee = 7` syntax; `prise + 1` scope `prise`; `min(xs, key=lambda x: abs(x - t))` ok; `x.__class__` scope.

### T4. `ask_piece.py` (calls the model through `model_client.chat`)
```python
request(sig, hole, refusals: tuple[tuple[str, str], ...]) -> list[dict]
ask(sig, hole, refusals, *, chat, timeout) -> Piece
```
- One user message: `Write one Python expression for the value of <name>(<params>).`, then `When: <when>` unless `True`, then `What it must be:` and the
  sentences, then `Use only the names <params>.` For each refusal, the earlier reply as an assistant turn and `Refused: <reason>` as a user turn.
- Schema `{"expression": string}`, temperature 0, `think` false. A reply that is unavailable raises `ModelUnavailable`; the loop ends `stopped`.
- A wrong outcome is a refusal too, worded `At <call> it gave <outcome>; <sentence>`. Never a count or a score.

### T5. `engine.py` (runs Detective)
```python
@dataclass(frozen=True)
class Step: kind: str; code: str; remedy: str; plan_kind: str; items: tuple[dict, ...]; argv: tuple[str, ...]; suite: str | None; exit_code: int
converge(root, target, inputs: tuple[str, ...], *, timeout) -> Step
read(payload: dict) -> Step                     # pure
inputs_of(suite_text, name, params) -> tuple[tuple, ...]      # pure
```
- Runs `python -c "from Detective.cli import main; main()" converge <target> --project-root <root> --deadline 120 --json`, each input as `--input`, in the
  project's own interpreter. No JSON on stdout gives `kind` `stop`, `remedy` the last line of stderr.
- `read` takes fields from `decision` only, with `written_path` and `exit_code`. A missing `decision` is `ValueError`.
- `inputs_of` reads the calls of the function in a generated suite: literal positional or keyword arguments, and the `args` of a `parametrize`. A
  call it cannot read as literals is left out. The value the suite asserts is not read: the outcome comes from running the code.

*Checks:* the two payloads recorded on 2026-12-23 (`fee` with a filled branch; `fee` with `Unstated`), kept as fixtures by the lead.

### T6. `ask_inputs.py` (calls the model)
A schema with one object per call, a property per parameter, all required, none added; a scalar property is an enumeration of the literals in the
requirements and their neighbours, or the declared type. The request names one condition from the plan's item and nothing else. Returns
tuples in parameter order; one that does not survive `ast.literal_eval(repr(x))` is dropped.

### T7. `loop.py`
`next_move(step, judgements, asked, seen) -> tuple[str, dict]`, pure, by the two tables; and `run(sig, reqs, root, *, chat, person) -> Ending`, which carries
moves out and writes each to `record`. The function's file and tests are written under `root`. An outcome comes from calling the function in
a separate process with a 5 second limit. The person's answer becomes a requirement `equals` or `raises` on the condition they give, or
on that input alone.

### T8. `cli.py`
`uroboros build --requirements FILE.py --out DIR`. The file holds a `SIGNATURE` and a list `REQUIREMENTS`. Prints each question as the call and what
each covering sentence says, or that none does.

## The lead's part

- The fixture requirements for the 16 one-module function tasks, from `tests/fixtures/meanings/corpus.py`.
- `tests/test_loop_acceptance.py`: those tasks and the function rows of BUILD_SPEC's acceptance, with the real Detective and the real 4B.

## Open in M1

- **How many questions.** Several unstated inputs often share one answer. M1 asks one at a time, the first Detective gives, and re-runs after
  each answer. Whether that is few enough is measured on the 16 tasks.
