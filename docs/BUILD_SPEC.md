# The build specification

Uroboros is Detective, mechanized. What a request states becomes requirements in plain Python; the code's structure is derived from them; a 4B
model fills the typed pieces that cannot be derived; the compiler accepts or refuses; Detective finds every behaviour the requirements do not
pin and names the next move; what cannot be derived is raised to the person.

This document is the whole plan: what goes, what stays, what comes back, and what is built in what order. Rohan's rulings of 2026-12-23 outrank
it. Everything not cited to a ruling is the lead's. Evidence for what was wrong: [PROJECT_MAP.md](PROJECT_MAP.md).

## Rules

- A requirement is written as a plain Python expression. Uroboros has no solver or planner of its own.
- Detective decides what is known and what comes next. Uroboros reads `converge --json`, field `decision`, and never re-derives it.
- The 4B is a function called at temperature 0 for one typed piece. It never sees a score, a loop or a whole function.
- An unknown word is the machine's work before it is the person's. The person is asked about outcomes, never vocabulary.
- One module, one concern; one task, one commit, on `main`. A worker never edits an acceptance test or this document.
- A pure decision returns a named code and is converged by Detective before anything calls it.

## 1. Elimination

Already gone (tag `archive/pre-rebuild-2026-12-23`): the closure reader, the old loop, the whole-function writer, the old specification, the
records of deleted versions.

**E1 and E2: done 2026-12-23**, tag `archive/pre-loop`. The modules that represented meaning as `Term` objects in place of Python expressions, and what
existed only to serve them. For recovery only.

| Group | Modules |
|---|---|
| Language | `terms relations evaluate compiled scope obligations histories` |
| Solver and planner | `solver separators budget` |
| Class state as solver premises | `abstract_value effect_roles frame_default state_model state_outcome state_tests state_unit` |
| Proposal forms | `proposal_expr proposal_history lifting checker` |
| Examples and observation over the language | `example_compiler example_check example_conflicts observer detective_adapter` |
| Semantic operators over the language | `operators rivals op_binding op_domain op_outcome op_identity op_effects op_selection op_computation op_composition op_repair` |

Also `graft`, `docs/INTENT_LANGUAGE.md` and `examples/`. `values` stays: `bank_duplication` uses it. **The semantic operators are not eliminated, only
that implementation of them.** Their catalogue is [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md).

## 2. Preservation

| Module | Why | Change |
|---|---|---|
| `python_compiler` | the refusals of a piece | gains the check of one expression (T3) |
| `model_client` | the one Ollama client | none |
| `brief` | declarations, sentences, example blocks | loses `declared_abstract` and its import (T0) |
| `admission`, `record` | exact bytes; the run's own memory | none |
| `codes` | the one code table | rows follow the modules (T0) |
| `detective_banks`, `bank_*`, `form_controller`, `form_moves` | taste, as ruled | `bank_budget` loses its `brief` types; used in M4 |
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
| **M1** | the loop, for functions, on requirements written by hand | the 16 one-module function tasks are delivered or raise only what their `intent.md` calls open; `fee` raises 99 | [LOOP_SPEC.md](LOOP_SPEC.md): tasks written |
| **M2** | classes: a method is a function of state and arguments; the class is a derived wrapper | the 8 class tasks, those with levels at level 4, same rule | after M1 |
| **M3** | sentences to requirements: words to senses to Python, by the resources StoryClaude pins; operators vary the reading | the hand-written requirements are reproduced from the briefs alone, on sentences the builder has not seen; the six cases below | alongside M1, needs nothing from it |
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
