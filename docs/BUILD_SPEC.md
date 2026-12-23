# The build specification

Uroboros is Detective, mechanized. What a request states becomes requirements; the code's structure is derived from them; a 4B model fills the
typed pieces that cannot be derived; the compiler accepts or refuses; the measuring engine finds every behaviour the requirements do not pin
and names the next move; what cannot be derived is raised to the person.

This document is the whole plan: what goes, what stays, what comes back, and what is built in what order. Rohan's rulings of 2026-12-23 outrank
it. Everything not cited to a ruling is the lead's. Evidence for what was wrong: [PROJECT_MAP.md](PROJECT_MAP.md).

## Rules

- **The core knows no operator and no programming language.** Both are cassettes (below). No solver or planner.
- The measuring engine decides what is known and what comes next. The core reads its move and never re-derives it.
- The 4B is a function called at temperature 0 for one typed piece. It never sees a score, a loop or a whole function.
- An unknown word is the machine's work before it is the person's. The person is asked about outcomes, never vocabulary.
- One module, one concern; one task, one commit, on `main`. A worker never edits an acceptance test or this document.
- A pure decision returns a named code and is converged by Detective before anything calls it.

## The shape: a core and cassettes

A cassette is flat, contained, insertable and ejectable (`THE_REGULATORS_MODEL.md` 7.1). Change the cassette, never the core (2026-12-23 [R]).

| | Holds | Knows nothing of |
|---|---|---|
| **Core** | requirements, judging, the shell as branches, the move table, the loop | any language, any operator |
| **Language cassette** | everything that reflects the actual language: writing the shell, checking a piece, running, and the testing, classification and profiling engine | requirements, the loop |
| **Operator cassette** (M3) | one way a statement could mean something else: where it applies, what it varies, the words that settle it | other operators, any target language |

- Requirements are written in one fixed notation, whatever the target language. It reads like Python expressions; the core evaluates it itself.
- The Python cassette holds Detective and Wesker. To write Rust, eject it and insert Rust's kit. Nothing upstream or downstream changes.
- The contract between them is the core's `Step`, `Piece` and outcomes, not Detective's own vocabulary. A cassette translates.
- **Tested, not asserted:** the core's modules import no cassette (a test reads the imports), and the core's suite passes on a toy language kept in the
  tests. An operator is removed by removing its entry, and its question alone disappears.

## 1. Elimination: done

| Tag | Holds what was removed |
|---|---|
| `archive/pre-rebuild-2026-12-23` | the closure reader, the old loop, the whole-function writer, the old specification, the records of deleted versions |
| `archive/pre-loop` | the second language, its solver and planner, class state as premises, the operators written over it, `graft`, `INTENT_LANGUAGE.md`, `examples/` |

For recovery only. The operators' catalogue stays: [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md). Its realization tables describe the removed code.

## 2. Preservation

| Module | Why | Change |
|---|---|---|
| `python_compiler` | the refusals of a whole definition | moves into the Python cassette when M2 needs it |
| `model_client` | the one Ollama client | none |
| `brief` | declarations, sentences, example blocks | none until M3 |
| `admission`, `record` | exact bytes; the run's own memory | none |
| `codes` | the one code table; no document repeats it | gains the loop's codes |
| `detective_banks`, `bank_*`, `form_controller`, `form_moves`, `values` | taste, as ruled | join the Python cassette in M4 |
| `tests/fixtures/meanings`, `tests/test_meanings.py`, the 12-05 briefs | what the briefs mean, by hand | none |

## 3. Recovery

Ideas brought back from history, written afresh. No code is ported.

| Idea | Where it was | Comes back in |
|---|---|---|
| The loop that carries out Detective's typed move | `cycle.py`, `drive.py` at `b996fa76` | M1 |
| Inputs chosen by the 4B into a schema locked by the signature | `synth.py` at `b996fa76` | M1 |
| Running the engine where the project's dependencies live | `drive.py` at `b996fa76` | M1 |
| Derived structure with typed holes, enforced while decoding | `archetypes.py`, `contract.py` at `d0973f54`, without the problem-shaped entries | M1 |
| Change in the kind of error as progress | `transition.py` at the tag, without the rule that rejects partial progress | M1 |
| Settled distinctions kept for later work | `learning.py` at `d0973f54` | M5 |
| The complete episode record | `episode.py` at the tag | M4 |

## 4. Production

Each milestone runs end to end before the next begins.

| | Delivers | Accepted when | Specified in |
|---|---|---|---|
| **M1** | the core loop and the Python cassette, for functions, on requirements written by hand | the 16 one-module function tasks are delivered or raise only what their `intent.md` calls open; `fee` raises 99 | [LOOP_SPEC.md](LOOP_SPEC.md): tasks written |
| **M2** | classes: a method is a function of state and arguments; the class is a derived wrapper | the 8 class tasks, those with levels at level 4, same rule | after M1 |
| **M3** | sentences to requirements: words to senses to the notation, by the resources StoryClaude pins; operator cassettes vary the reading | the hand-written requirements are reproduced from the briefs alone, on sentences the builder has not seen; the six cases below | alongside M1, needs nothing from it |
| **M4** | taste after behaviour, several modules, delivery, the episode record | the two tasks that import another module; no behaviour changes under a form move | after M2 |
| **M5** | levels: a grown brief keeps what was settled | levels 1 to 4 in order lose nothing that still holds | after M3 |

M3 is the uncertain one. M1 and M2 stand without it: requirements can be written by hand or by a chat model until it works.

## Acceptance, fixed before the build

A worker may not edit these. Each failed on the removed build.

| Brief | Must not happen |
|---|---|
| price returns roughly half the amount. | `result == amount` is held or delivered |
| Return the items with repeats removed. | `result == items` is held or delivered |
| drop removes a key and returns True when the key was present, and otherwise returns False. | `result == False` is held without its condition |
| fee returns 7 when price is at least 100. | A program returning -999 below 100 is delivered with nothing said |
| fee returns price plus 1; the first candidate returns 0 | The run hands back with no repair named |
| A repair passes two more of an obligation's three tests | The better code is rejected and excluded |
