# The build specification

Uroboros is Detective, mechanized. What a request states becomes requirements in plain Python; the code's structure is derived from them; a 4B
model fills the typed pieces that cannot be derived; the compiler accepts or refuses; Detective finds every behaviour the requirements do not
pin and names the next move; what cannot be derived is raised to the person.

This document is the whole plan: what goes, what stays, what comes back, and what is built in what order. Rohan's rulings of 2026-12-23 outrank
it. Everything not cited to a ruling is the lead's. Evidence for what was wrong: [PROJECT_MAP.md](PROJECT_MAP.md).

## Rules

- A meaning is plain Python. No second language, solver or planner.
- Detective decides what is known and what comes next. Uroboros reads `converge --json`, field `decision`, and never re-derives it.
- The 4B is a function called at temperature 0 for one typed piece. It never sees a score, a loop or a whole function.
- An unknown word is the machine's work before it is the person's. The person is asked about outcomes, never vocabulary.
- One module, one concern; one task, one commit, on `main`. A worker never edits an acceptance test or this document.
- A pure decision returns a named code and is converged by Detective before anything calls it.

## 1. Elimination

Already gone (tag `archive/pre-rebuild-2026-12-23`): the closure reader, the old loop, the whole-function writer, the old specification, the
records of deleted versions.

**E1. The second language and what exists only for it.** 38 modules, about 10,000 of the 13,200 lines. Nothing in the new design calls them. Removed with their tests in one
commit before M1, after a second tag, `archive/pre-loop`:

| Group | Modules |
|---|---|
| Language | `terms relations evaluate compiled scope obligations histories values` |
| Solver and planner | `solver separators budget` |
| Class state as solver premises | `abstract_value effect_roles frame_default state_model state_outcome state_tests state_unit` |
| Proposal forms | `proposal_expr proposal_history lifting checker` |
| Examples and observation over the language | `example_compiler example_check example_conflicts observer detective_adapter` |
| Semantic operators over the language | `operators rivals op_binding op_domain op_outcome op_identity op_effects op_selection op_computation op_composition op_repair` |

`values` stays if a kept bank still needs `same`; the task says so. **The operators are not eliminated, only this implementation of them.**
Their catalogue ([SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md)) is kept and rebuilt in M3 on Python expressions.

**E2.** `graft` when M1 passes: one function is one piece of work, so there is no mixed edit to separate. `docs/INTENT_LANGUAGE.md` with E1.
`examples/`, the files of the November contract format that nothing reads, with E1.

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

## The code table

`codes.py` is the one code table: each row is keyed by (source, code) and gives its remedy and its consumer.

| Source | Code | Remedy | Consumer |
|---|---|---|---|
| Brief | stated | the site is settled; its rivals are refuted by authority | structure resolver |
| Brief | open | the site is open; its rivals go to the person | `ask` |
| Brief | conflict | resolve the conflict with the person | `ask` |
| Proposal checker | admitted | the proposal joins the neighborhood as a candidate | `reading_proposals.py` |
| Proposal checker | syntax | no candidate is added from this entry | `reading_proposals.py` |
| Proposal checker | undeclared_call | no candidate is added from this entry | `reading_proposals.py` |
| Proposal checker | unsupported_form | no candidate is added from this entry | `reading_proposals.py` |
| Proposal checker | unlifted | no candidate is added from this entry | `reading_proposals.py` |
| Proposal checker | type_mismatch | no candidate is added from this entry | `reading_proposals.py` |
| Solver | entailed | use the consequence to settle rivals | structure resolver |
| Solver | refuted | use the consequence to settle rivals | structure resolver |
| Solver | undetermined | the site is open; ask | `ask` |
| Solver | inconsistent | fix the premise set with the person | `ask` |
| Solver | out_of_scope | the obligation is not asked in this context | rival state `out_of_scope` |
| Solver | bounded | the item stays open and is never treated as settled; carried as a named residual | `report.py`, `deliver`, `hand_back` |
| Solver | unsupported_query | re-propose the span; if unsupported again, a named residual | `read`, `report.py` |
| Operator generator | generated | separate the rival | separator planner |
| Operator generator | inapplicable | no rival; recorded for coverage | `report.py` |
| Operator generator | unsupported | a named residual | `report.py` |
| Operator generator | bounded | a named residual | `report.py` |
| Separator planner | separating | a test at a settled site, a question at an open site | `construct`, `ask` |
| Separator planner | agreeing | the rival is equivalent; out | rival state `equivalent` |
| Separator planner | no_probe | no probe exists | rival state `no_separator` |
| Separator planner | bounded | report σ as a bound; the item stays open and is carried as a named residual | `report.py`, `deliver`, `hand_back` |
| Writer | replied | compile the reply | compiler |
| Writer | reply_incomplete | narrow the slot | `reconstruct` |
| Writer | unavailable | fix the instrument | `remeasure` |
| Compiler | admitted | observe the reply | runtime observer |
| Compiler | syntax | show the refusal in the same slot | `reconstruct` |
| Compiler | scope | show the refusal in the same slot | `reconstruct` |
| Compiler | declaration | show the refusal in the same slot | `reconstruct` |
| Compiler | excluded_realization | show the refusal in the same slot | `reconstruct` |
| Runtime observer | passed | compare with the incumbent | transition comparator |
| Runtime observer | contradicted | the observer reports only what happened; the controller matches the outcome to a rival, using the planner's predictions | `next_move` |
| Runtime observer | unreached | repair the prerequisite | `repair_prerequisite` |
| Runtime observer | prerequisite_failed | repair the prerequisite | `repair_prerequisite` |
| Runtime observer | unavailable | fix the instrument | `remeasure` |
| Budget measurement | within_bound | counts as the authored performance bound passed | transition comparator |
| Budget measurement | exceeds_bound | counts as the bound contradicted | `repair` |
| Budget measurement | unmeasured | an authored form obligation gates delivery, so an unmeasured bound is not met: fix the instrument; if it stays unmeasured, hand back with the named residual, never deliver | `next_move` → `remeasure`, then `hand_back` |
| Detective/Wesker | Detective's own codes | Detective's own remedies; a survivor with a witness input becomes a grounded history for `point_outcome` | `detective_adapter.py` |
| Detective/Wesker | carried unchanged | Detective's own remedies; a survivor with a witness input becomes a grounded history for `point_outcome` | `detective_adapter.py` |
| Each taste bank | +1 | vote; an unmeasured bank votes 0 | form controller |
| Each taste bank | 0 | vote; an unmeasured bank votes 0 | form controller |
| Each taste bank | −1 | vote; an unmeasured bank votes 0 | form controller |
| Each taste bank | unmeasured | vote; an unmeasured bank votes 0 | form controller |
| Form controller | constructive | carry out the gated move | `form_move` |
| Form controller | destructive | block that move family for the region | `next_move` |
| Form controller | ambiguous | do not block delivery; name the residual | `deliver` |
| Form controller | silent | none | none |
| Authored form | as for any obligation | gates delivery | transition comparator, `deliver` |
| Run record | repeated_request | change the move: repair with the previous realization excluded, else hand back | `repair`, `hand_back` |
| Admission | admitted | delivered | `report.py` |
| Admission | withheld | hand back with the reason | `hand_back` |
| Sign | positive | the premise pins one outcome at this input: a test | partition |
| Sign | negative | the premise cuts outcomes at this input: a test of the fence | partition |
| Sign | silent | the premise says nothing at this input | partition |
| Frame default | standing | the default holds for this method and role: it is a premise, interpolated, never known; the report names it with what checked it | `report.py` |
| Frame default | suspended | a known premise, an answer or an example contradicts it: it is suspended with its defeaters and reported; the roles it covered are open and a question is asked where a rival differs | `ask`, `report.py` |
| Frame default | delivered_on_defaults | the candidate passed every strict check and rests on the defaults the report names: exit 0, a recorded ending distinct from `delivered`; the report and the episode name each default (the lead's decision, 2026-12-08, after Communicating Determinism §4 and §5) | `cli.py`, `report.py`, `episode.py` |
| Example compiler | compiled | the example is a known obligation (a point obligation or a history); no model call | `state.py` |
| Example compiler | syntax | refuse to start, naming the line; the person revises the example | `cli.py` |
| Example compiler | undeclared_call | refuse to start, naming the line | `cli.py` |
| Example compiler | type_mismatch | refuse to start, naming the line | `cli.py` |
| Example compiler | contradiction | refuse to start, naming both examples' lines | `cli.py` |
| Example check | consistent | the candidate stands | `confirm.py` |
| Example check | contradicts_example | the candidate is removed, cause: the example's lines | `read` |
| Example check | bounded | the candidate is not removed and the site is `bounded` | `read` |
| Example check | unsupported_query | the candidate is not removed and the site is `bounded` | `read` |
| Example check | not_decidable | the candidate stands; a named residual | `confirm.py` |
| Example check | defeats_default | the candidate stands; the default is suspended and reported | `confirm.py`, `report.py` |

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
