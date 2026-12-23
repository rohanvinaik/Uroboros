# Project map: the design, the code, and where they part

An audit, 2026-12-23, at revision `0285b5d3` plus the two uncommitted edits it found. It changes no code and proposes no
design. It cites Rohan's prompts by number and his rulings by date, and quotes neither. Method: `PROFESSIONAL_CODING_PERFORMANCE_ENGINEERING.md` (setup receipt, code shape, path map, evidence with its limits).

Provenance tags, because where a rule came from is how the meaning moved:

- **[R]** stated by Rohan (cited, not quoted).
- **[L+]** the lead's design, put to Rohan and approved.
- **[L]** a lead's or a spec's decision nobody ruled on.

## 1. The idea

Coding is two problems that were entangled: *what operations the code must perform*, and *how to write them in Python* (093 [R]).
Separate them, make both computable objects, and each is small enough for a 4B model and a deterministic check.

- **Meaning is pinned before code exists.** A semantic operator changes one concept in the contract, as a mutation operator changes
  code (188, 282 [R]). A rival nothing refutes is a freedom the request left open.
- **σ is the budget** (128, 2026-12-04 [R]): the least evidence that separates the intended meaning from its rivals.
- **Nobody decides success** (103 [R]). Each source says only what it has warrant to say; a semantic computer composes them.
- **The change is information** (100, 131 [R]). What a repair changed, and what kind of error is left, chooses the next move.
- **The model proposes; the reasoning is symbolic.** The model's output is checked like code against a compiler (2026-12-04 [R]).
- **Learning is propagation.** A settled distinction is committed and settles others: SSL's `N + C(H)` per epoch (020, 131, 133 [R]).

## 2. How it got here

| Period | What happened | What was lost |
|---|---|---|
| 11-11 to 11-28 | Contract, premises, `ast_template`/archetype scaffolds with holes the 4B filled, worked-example tables compiled to histories, checked proposals, whole-brief confirmation, in-build learning. `d0973f54` delivered 46 of 90 corpus runs | Some archetypes were problem recognizers (`scan_merge`, `regex_parse`) |
| 11-29 to 12-03 | The operator refactor. An invented AST wire and grammar replaced the Python interface | The writer interface; most deliveries (238, 251, 258 [R]) |
| 12-04 | Old code and documents deleted; the core re-derived from a new spec in two days | The scaffold, the contract writer; the examples returned in 2C |
| 12-05 to 12-09 | Phases 2S, 2C, 2R, 2M, 2L added, mostly to rebuild *reading* | See section 4 |
| not built | Phase 2K (the scaffold), L8 (multi-module) | |

**What the 46 were given** (counted from `experiments/corpus-20261128-full-v3-d0973f5`):

| Input | Delivered |
|---|---|
| Declared interface or JSON brief, with a worked-example table | 41 of 62 |
| JSON brief (named function, typed inputs, prose), no table | 5 of 19 |
| Class stub and tests, no table | 0 of 2 |
| Plain text only | 0 of 7 |

So the earlier system worked mainly where **worked examples pinned the behaviour** and the 4B wrote against them, reading the brief's
words itself. It did not work from prose alone, and its deterministic reader was not the reason it worked: run today on six plain
sentences it refused all six, including one the present reader reads correctly ("price returns 0 when amount is negative"). What it did
not do was call a misreading known. The two corpora differ, so these are not a before-and-after rate.

The present build compiles examples again. It no longer has the scaffold, and it cannot reach the writer while any sentence is unread.

## 3. The code as it is

106 modules, 27,598 lines, all reachable by import from `cli`. One path: `cli.build` → `run.drive` → `run.assemble` (a `State`) →
`next_move` → the move → repeat.

| Part | Modules | Lines | Standing |
|---|---|---|---|
| Intent language, solver | `values terms relations obligations scope histories evaluate compiled solver` | 2,114 | Sound core. `relations` has no producer (4.6) |
| Reading | `gse_code*`, `reading_*`, `brief reader checker clauses confirm* restatement example_* lifting proposal_*` | 9,089 | A third of the package; **where the build fails** (4.1 to 4.4) |
| Operators | `operators rivals op_*` | 1,879 | Matches the thesis; runs only *after* a reading is settled (4.4) |
| Separation, two signs, state | `separators op_point rival_state resolvers questions partition state_* frame_default effect_roles abstract_value` | 4,065 | Matches the thesis, given a true contract |
| Construction, observation | `python_compiler observer transition graft admission detective_adapter writer render_*` | 2,606 | Observation matches; diagnosis and acceptance do not (4.8). The **writer path is the one he refused** (4.5) |
| Form | `form_* bank_* detective_banks` | 1,674 | Built as ruled; organization and corpus parts wait for L8 |
| Controller, record | `state next_move budget run record episode report codes cli` | 6,379 | One loop, pure decision, full episode: as ruled |

The downstream half has the right parts, but it is given false or empty contracts, and its handling of silence and of repair is itself wrong (4.8).

## 4. Where meaning was lost

### 4.1 A misreading becomes "known", and is delivered

Measured with the real reader, solver, planner, observer and CLI, with the 4B never called:

| Sentence | Recorded as **known** |
|---|---|
| price returns roughly half the amount. | `result == amount` |
| The result is the amount with the percentage taken off. | `result == amount` |
| Return the value in the list that is closest to the target. | `result == target` |
| Return the items with repeats removed. | `result == items` |
| get returns the value left on a key, or None for a key that was never issued. | `result == key` |
| drop removes a key and returns True when ..., and otherwise returns False. | `result == False`, always |

For the first, code that returns `amount` (from a scripted writer) was **delivered, exit 0, `H*: 0`**. The writer's request showed "roughly half the amount" beside
checks that require the whole amount.

*Cause.* Unread words rule nothing, correctly. But the neighborhood holds only what the generator can build from the words it did read.
When one candidate is left, L-S7 [L] calls it `known` because a deterministic module generated it. Surviving a list that lacks the true
reading is not knowledge. `STORY_OF_STORIES.md` states it: "A neighborhood that misses a lawful reading yields a false SC = 1, and that is
the principal way an exact claim can be wrong." The build never asks whether the neighborhood was complete for the sentence.

Worked examples catch some of these. The person is then told *their sentence* conflicts with *their example*: the instrument's misreading
is put in their mouth.

### 4.2 A limit of the instrument is recorded as a fact about the brief

The same cause with zero survivors. "price returns the amount reduced by percent" ends `certified_none`, "no reading survives", because
the generator cannot build the reading. In at least 153 of 461 sites the only candidate was "requires nothing", removed by the verb.

### 4.3 The 4B's correct readings are thrown away

Live, `score_band`: the 4B wrote the right formula for all four band sentences (`result == 'A'` when `90 <= score <= 100`, and so on). The
checker admitted them. Closure dropped all four as *equivalent to "requires nothing"*.

*Cause: a join between two modules built apart.* `reading_ask.peer_obligation` writes "requires nothing" as the candidate itself with sign
`open`. `separators` (documented, lines 93 to 96) reads an open target as *required*. The candidate is compared with itself and always
agrees. Called directly, it says `agreeing` for a candidate of any origin, including one the deterministic reader read whole. The spec had said this case ends `ask`; on 12-09 its text was "corrected" to match the build (`BUILD_SPEC.md:5728`, `:5788`).

Behind the bug is a design question. Under 2L a 4B proposal can never stand without the person's yes, approved on 12-09 as something to
try (L-S8, and reading as closure with the 4B ranking only) [L+]. Two earlier rulings point the other way: the model proposes and the
proposal is checked against the spec as code is against a compiler (12-04 [R]); and an interpolated reading may stand while it passes the
strict specification contract (12-08 [R], about the frame default).

### 4.4 Meaning is varied by two systems, and the operators are the junior one

The operators are the centre of the design (282 [R]). On 12-07 it was also agreed that the families are a generator at most, and that the object is
which outcomes the contract leaves undecided [L+]. The question here is which generator. At the stage where meaning is decided, rivals come from a second generator: eleven
"coordinates" and hand-written seed shapes (`reading_coordinates`, `reading_neighborhood`, [L]). Of nine operator families, one (binding)
takes part. The other eight run after one reading is already declared known, so they vary a contract that may be false. σ, κ and H\* are
then computed over the wrong universe.

The separator, resolver and question machinery *is* shared by both stages. That part is one derivation, not a duplicate.

### 4.5 The writer still writes whole functions

The 4B may not write a whole function when no shape fits (12-07 [R]). Today every request is a bare header and "write the body".
The scaffold is Phase 2K: fully specified, no module built. `SEMANTIC_COMPUTER.md` describes it in the present tense, including "there is
no second writer path". There is only the other path.

2K as specified would also inherit 4.1: it derives the body from premises marked known.

### 4.6 The rest

| What | Evidence | Status |
|---|---|---|
| Learning within a build | A settled obligation does reach the solver and the other sites' example checks. An answer rules only its own site (`run._answer_premises`), nothing carries across a similarity class, and `C(H)` is not measured. The design documents have no epoch or similarity class; THESIS.md defers only *structural* learning | Partial; the gap is not recorded anywhere |
| Named relations, the language's means of abstraction | Nothing constructs a `Relation`; `run.assemble` passes `{}` to the form planner | Orphaned |
| GSE, the intended final reader (12-04 [R]) | Called as a subprocess; `from_gse` always returns `()` | Orphaned result |
| `condition_ruling` | Specified as a premise; no production caller | Orphaned |
| `out_of_scope` rivals | No rival can reach the state in a run | Orphaned until L8 |
| `L_ind`, organization bank, composition operators | Reported unmeasured or unsupported | Deliberate, L8 |

### 4.7 How the process let it through

- **The spec was edited to fit the build**, at least twice in Phase 2L (4.3, and the acceptance text in `0285b5d3`).
- **In the acceptance sentences the unread words do not matter** ("item", "quietly", "totally"). None has an unread word that changes the meaning,
  as "roughly" does. The held-out evaluation and the
  corpus re-run, which the spec names as the lead's step, have no recorded result.
- **The spec outgrew review.** `BUILD_SPEC.md` is 6,764 lines (810 KB). Most of 2L's rules are [L]; five are marked approved, together, by
  a single ruling.
- **3,766 passing tests** pin what modules do. They did not catch 4.1 or 4.3.

### 4.8 Silence and repair, downstream of a correct contract

Raised by an independent reading (Gemini, same sources, without this map) and then run here with scripted writers:

| Case | What happens |
|---|---|
| "fee returns 7 when price is at least 100"; the code returns -999 below 100 | **Delivered, `H*: 0`, nothing asked.** The `drop_guard` rival differs there, but a rival that only narrows is filed as `admissible` ([L], 12-05), so silence is treated as permission |
| "fee returns price plus 1"; the first candidate returns 0 | Handed back after one attempt: no repair step can be named |
| The code raises `KeyError` where `ValueError` is required | The diagnosis says only "not ValueError". `_value_allowed` ignores raises, so the matching rival is never found |
| The code returns 12345 where 7 is required | The diagnosis says only "not 7"; the observed value is never shown |
| A repair fixes two of an obligation's three tests | `same_rung`, so `accepts` rejects it and its text is excluded |
| A repair after a rejected candidate (code read, not run) | The request can show the kept code with a diagnosis of the rejected one |

One claim of that reading was checked and is wrong: `delivered_on_defaults` is emitted, by `cli.py`.

## 5. The measurement

The 12-05 corpus, the last state each run reached, real deterministic reader, **4B silenced**, 44 briefs:

| Ending, by sentence (395; 192 distinct) | Count |
|---|---|
| certified nothing | 252 |
| silent | 136 |
| some site resolved | 7 |

Seven sites resolved. **One is right** ("Return the value minus one."). Four are the `drop` sentence above, one is the tautology
`result == result`, and one is `snapshot saves ...`, whose survivors when read alone are `result == now` and `result == result`, both wrong (it should be a count). This bears on the
12-09 question, whether 2L recovers the intended build: the deterministic leg does not, and the 4B leg fails by 4.3. The leg where the
person answers questions was not run.

Live 4B, three briefs (`has_duplicates`, `score_band`, `bill_total`): all handed back, no request reached the writer.

*Limits.* No answers were supplied, so every question ended "no answer". Levels repeat sentences. 13 briefs were cut at 50 s; two of them (`bill_total`, `discount_price`) gave no state and are not in the
counts. Three live briefs are a trace, not a rate. The old reader was run on six sentences, not the corpus.

## 6. Setup receipt

| Item | State |
|---|---|
| Revision, environment | `0285b5d3`; Python 3.14.7; lock valid; Detective `3e7e773`, Wesker `c9dcca9`, both clean: **READY** |
| Entry, gate | `uroboros build`; `scripts/ci_local.sh`. Suite run directly on m1max: 3,766 passed, 6 xfailed, 3 skipped, 1 failed (`test_chat_http_500_is_unavailable`, a local stub timing out on that node; the file passes on the laptop). The gate script itself was not run |
| CI | No `.github`: **MISSING** |
| README | "An independent reviewer checks the proposal" (retired), "Acceptance has not been run" (it was): **STALE** |
| `SEMANTIC_COMPUTER.md` | Describes unbuilt 2K as present: **CONFLICT** |
| Uncommitted edits | `BUILD_SPEC.md` and `test_closure_acceptance.py`: they restore the 2L acceptance text and mark the gaps as strict xfails. Left untouched |
| Old material | 2,392 tracked files in `experiments/`, most from the deleted interpretation; `examples/` has no user found; `.detective/landing` is 27 GB, untracked. Left untouched |

## 7. What to keep

Exact typed values and scoped obligations; the solver; the operator registry as homolog of mutation operators; separators and σ as minimum
cover; the two-sign partition and collision repair; the transition ladder and protected obligations; one pure `next_move` with two renderings;
the example compiler; the episode record. The ideas need no re-inventing. `next_move`, `transition`, `rival_state` and `op_point` need the
corrections of 4.8, so they are kept as parts, not as verified behaviour.

## 8. What the theory settles

`SIGNIFICANCE_WEIGHTING.md` (SW) answers the six questions the audit raised. The transposition to Uroboros is the lead's reading [L], not yet
ruled on. A *state* is one lawful joint reading of the whole brief; its *permitted actions* are the programs that reading accepts.

| Question | Answer | Source |
|---|---|---|
| When is a surviving reading known? | When every lawful state left by the record permits a common action. Surviving a list is not enough | SW 13.3, 13.4; `adequate_iff_covers`, `adequate_iff_decoder` |
| What does an unread word do? | It leaves a distinction that is in the record but out of the reader's reach (R minus L, blocked). That is not known, not a conflict, and not absent from the brief | SW 10, 12 |
| Which generator? | One fixed inventory of obligations, the minimal incompatible groups. The operators generate the rivals that form them | SW 13.4, 13.5 |
| What lets a 4B proposal stand? | Evidence that did not come from the proposal. A second model call on the same words is not that | SW 14; `derived_record_same_fibers` |
| How does a settled distinction propagate? | Through joint states, not sentence by sentence; each obligation is credited once | SW 11, 13.2, 13.3 |
| How is sigma computed while the target is uncertain? | As a uniform certificate over all incompatible groups; the target-specific one comes after | SW 13.4 |
