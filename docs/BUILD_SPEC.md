# The build specification

**State, 2026-12-23: being rewritten.** The reading layer, the control loop, the whole-function writer path and the former specification
were removed from `main`. They are at the git tag `archive/pre-rebuild-2026-12-23`, kept for recovery and not as a guide: do not
port code or rules from there. Why they were removed, with the evidence, is in [PROJECT_MAP.md](PROJECT_MAP.md).

There is no `uroboros` command until the new loop is built.

## What is on main

| Part | Modules |
|---|---|
| Intent language and solver | `values terms relations obligations scope histories evaluate compiled solver` |
| Class state | `abstract_value effect_roles frame_default state_model state_outcome state_tests state_unit` |
| Operators | `operators rivals op_binding op_domain op_outcome op_identity op_effects op_selection op_computation op_composition op_repair` |
| Separation | `separators budget` |
| Brief and examples | `brief example_compiler example_conflicts example_check lifting proposal_expr proposal_history checker` |
| Observation | `observer python_compiler detective_adapter graft admission` |
| Form | `form_controller form_moves detective_banks bank_*` |
| Shared | `codes model_client record` |

These passed their own tests under the old specification. Each is re-checked against the new one before anything is built on it.

## What the new specification must hold

The theory is `SIGNIFICANCE_WEIGHTING.md`, `STORY_OF_STORIES.md` and Detective's Knowability papers. Everything in this section is the
lead's reading and is not a ruling.

1. **States and obligations.** A state is one lawful joint reading of the whole brief. An obligation is a minimal group of readings with
   no program in common. A group that shares a program is never asked about, and the writer is free only within what the group shares.
2. **Reading, from words to meaning.** Below.
3. **Questions.** Asked only of a group nothing else can split; the cheapest set of questions, not the most popular one.
4. **Construction.** The body is derived from the obligations; the 4B fills warranted holes. It never writes a whole function.
5. **Repair.** The diagnosis states what the code did, a raise included. Fixing part of an obligation is progress.
6. **Learning across levels.** What was settled is kept when the specification grows, and re-checked where the new part touches it.

### Reading, from words to meaning

The model is StoryClaude's intent contract (`thesis.md` 6.5 to 6.7 and 6.9): established classical resources, pinned, with no model
deciding. An unknown word is the machine's work before it is ever the person's.

1. **Words to senses.** WordNet for terms; VerbNet and PropBank for verbs, their roles and typed effects. A name from the declarations
   refers to the program and takes no dictionary sense.
2. **Senses to the intent language.** A small authored table anchors senses and verb effects to the operators of the language; a word
   reaches an anchor by its lexical relations.
3. **Relations between readings.** Natural logic gives equal, narrower, wider or exclusive. A paraphrase is the same reading.
4. **Expand only where it matters.** Two readings are told apart only if some input gives them different outcomes.
5. **Close jointly** over every sentence, the declarations and the examples.
6. **The 4B** ranks readings, and proposes one for a word that reaches no anchor. What only it supports is provisional and is said so.
7. **The person** is asked last, about outcomes and never about vocabulary.

Example: in "price returns roughly half the amount", *half* reaches the fraction 1/2, and *roughly* widens it. "Exactly half" and "roughly
half" share a program, so nothing is asked, and rounding is free. Returning the whole amount is excluded.

### What the intent language cannot yet say

Found by writing meanings from the 2026-12-05 briefs by hand and giving them to `proposal_expr.parse_expr`. A sentence whose meaning has no
form here cannot be read by any reader, so the language is specified before the reader.

| Missing | Briefs that need it |
|---|---|
| Text: split, join, upper and lower case, strip, starts with, digits | initials, parse_quantity, word_counts, compress_runs, tokenizer, session_cache 2 |
| Ordering by a key, with a rule for ties | gift_cards 2, library_desk 2, stock_room 2, task_scheduler 1, word_report |
| Position in a sequence, slices, the first few | distinct_in_order, most_frequent, text_buffer, library_desk 3 |
| Building a mapping, counting by group | word_counts, library_desk 4 |
| Records and nested state (a member's copies of a title) | library_desk, room_booking, stock_room 3 |
| A named quantity or condition reused by other sentences ("available", "works like redeem") | stock_room 3, gift_cards 3, task_scheduler 3 |
| Repetition to a fixed point, and past actions (circular waits, undo) | task_scheduler 2 to 4, text_buffer |

Filter and map exist as terms (`Comp`), but the expression parser refuses them. Named relations exist as `Relation`, and nothing makes one.
This list is by reading, not a count of sentences covered.

## The code table

`codes.py` is the one code table: each row is keyed by (source, code) and gives its remedy and its consumer. Rows of removed sources are
gone. Some consumers named here are not on `main` until the new loop is built.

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
