# Form

Behaviour says what the code does. Form says how the code is shaped while doing it. Form is an information
channel in its own right. The taste elements of Detective "are absolutely available as first-class,
above-entropic information channels that can feed into the logic of the semantic computer" (rulings, 2026-12-04).
What is built is marked in BUILD_SPEC.md's module tables.

Rulings: the 2026-12-04 entries on taste (as σ_form, what it does before delivery, an authored form as an
obligation that gates) on the second review's decisions (the declarations, the banks Detective has not built, how a form move is carried out, the budget), and on the scope of the first build; prompt 092 (the naming hygiene); prompt 103.

The theory is in [THESIS.md](THESIS.md). The sources are in [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md). The
build is in [BUILD_SPEC.md](BUILD_SPEC.md).

## Taste as σ_form

Taste is σ_form, the fourth transport of specification complexity (`DETERMINISTIC_SICP.md` §3 in
`/Users/rohanvinaik/tools/Detective/docs/theory/deterministic_sicp/`). It is the third layer beside σ_sem and σ
in [THESIS.md](THESIS.md).

| Specification Complexity | σ_form |
|---|---|
| program identity | the target: the region's σ + γ + I⁻ minimal member of its behaviour class |
| surviving mutant | a candidate move (transform × site) the evidence leaves admissible |
| a test that kills a mutant | a bank read of the region |
| bulk phase | lint-grade moves that one read settles |
| tail phase | the performance-engineering residual |

The transform dictionary for the candidate moves is closed. Its first version is the same-language moves of
`DETERMINISTIC_SICP.md` §3.1, each with its gate: extract-function, inline-function, deduplicate, hoist-invariant,
memoize, vectorize-loop, parallelize-map, batch-io and relocate. Rewrite-in-another-language is excluded.

The dictionary is one object with construction. Construction places code at a shape of it (the realization scaffold,
[SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md), The realization scaffold), and a form move goes from one shape to another, behind its
gate: `DETERMINISTIC_SICP.md` §6 calls the same kind of object a computation-shape template, and §8's rule is the same on both sides, no
gate, no arc. The dictionary is adapted from Detective's `templates.py` (its `TEMPLATE_GRAMMAR` is read for the names and gates of
the moves it already has), not copied, so that a template named there is the one named here. A shape or a move is added only by
`DETERMINISTIC_SICP.md` §4.2, item 3, the admission law: a mechanistic justification independent of the failure that prompted it, a
population-level measurement, out-of-sample validation. [BUILD_SPEC.md](BUILD_SPEC.md), Phase 2K, K1 and K12, say what is in it.

## The banks

The bank protocol is Detective's (`/Users/rohanvinaik/tools/Detective/docs/PARSIMONY_ADVISORY.md` §§3–5).

- Each bank votes +1 (clean), 0 (no opinion) or −1 (smell).
- A bank whose input was not measured votes 0. "We did not measure this" and "we measured it and it is clean"
  never render identically.
- Votes are fused by agreement count over the ternary votes: a smell needs at least two agreeing banks. Never a
  weighted sum.
- Each flagged read names its dominant bank.

| Bank | Reads | Status in Detective |
|---|---|---|
| complexity | cognitive complexity | built |
| cohesion | def-use components of the statements | built |
| overload | behavioural degrees of freedom per line | built |
| interface width | parameters | built |
| seam | extraction candidates | built |
| regime | entanglement of the behaviour | built |
| purity | whether the function is pure | built |
| γ-seam | the interface cost of a candidate split | built (`parsimony.py`) |
| duplication | near-twins across the code | `DETERMINISTIC_SICP.md` §4.1; built in Uroboros |
| organization | placement against the module's declared role | `DETERMINISTIC_SICP.md` §4.1; built in Uroboros |
| budget | deterministic cost profile | built (`budget.py`) |
| language/paradigm fit | the shape of the computation against the implementation idiom | built (`templates.py`) |
| lint surface | density of pinned-linter findings | `DETERMINISTIC_SICP.md` §4.1; built in Uroboros |
| naming | role names against the contract | Uroboros's own |

The banks Detective has not built are built in Uroboros, one flat module per bank, and `detective_banks.py`
adapts the eight parsimony banks Detective has built; `bank_budget.py` and `bank_paradigm.py` adapt Detective's budget
instrument and template library ([BUILD_SPEC.md](BUILD_SPEC.md)). Rohan (2026-12-04): "I'd rather build in
Uroboros. They're more relevant for Urobros, not the single-function scope that Detective works best in." Other
taste pieces that fit Uroboros may later move here from Detective. No action now.

Rohan confirmed the language/paradigm-fit bank (rulings, 2026-12-04): "Yes, agree on the sixth one also". It may
vote. A matched template names its same-language move by Detective's TEMPLATE_GRAMMAR (memoize, hoist-invariant and
the rest), each with its gate; rewrite-in-another-language stays excluded because Uroboros writes Python.

How each bank is built, and what each reads from a candidate, is fixed in the unit brief. Each of the four banks
Uroboros builds (duplication, organization, lint surface, naming) had a design from the lead, shown to Rohan and
approved (rulings, 2026-12-05). The designs are fixed in their unit briefs.

## Form from the contract, before construction

Form can be derived from the contract before any code exists, because it reads the spec and not the code (prompt
103: what the requirements need can be bounded from the spec without the code existing).

- Rivals separated by disjoint histories are independent degrees of freedom.
- Rivals that share separators are entangled. This is the bulk and tail structure, and the composition gap γ
  (Specification Complexity, Theorem 3.15).

From that:

- Named relations become procedures.
- Independent rival groups go in separate functions.
- Entangled groups stay together.
- The first writer request opens one scaffold per procedure, with seams where γ = 0: the procedure's slot is the key of its scaffold, whose holes are all the writer is asked for.

The form planner reports independent, entangled, seam or no_structure.

## The naming bank

The naming bank is Rohan's naming hygiene (prompt 092).

Three tiers, in Rohan's words (prompt 092).

1. **Names a user would see: the contract's roles.** They take meaningful contract names. "Things that are
   standard points of explicit semantic intent--something that you would actually *see* if you tried to run the
   actual code or test it as an actual user--all have entirely normal and obvious names."
2. **Persistent internal objects.** They are meaningful, and each takes a distinct name, used consistently. "Objects
   with any persistence at all ARE objects, they DO mean something, they CAN have statefulness and questions
   about them can be correct and *wrong* as well. So they get names." And: "it DOES matter if you mix up Jenny
   and Steve, because they exist and they have non-zero information".
3. **Pure placeholders,** such as the arguments of a lambda. These are the only meaningless names. "It doesn't
   matter if you flip a or b if you are consistent."

The contract fixes the first tier exactly. The other two are read from the code's own data flow.

## The budget bank

The budget bank reads deterministic operation counts (`DETERMINISTIC_SICP.md` §7).

- Counts are taken on fixed inputs and over a size ladder. Never wall-clock.
- Paired arms are gated to a behaviour delta of exactly 0.
- An authored performance bound is read as a declaration and checked by this bank's measurement. A measurement
  can gate; a vote cannot.

A stated performance or complexity requirement changes no outcome on any channel. It is not a semantic operator.

## No gate, no move

A form move is a construction experiment. It is adopted only if every protected obligation is preserved and
Detective's mutation standing holds. Two ledgers: the proof gate owns validity, and taste owns worth.

## Ordering

Style after behaviour (`DETERMINISTIC_SICP.md` §14.1). A form move is tried on a candidate only once its
behavioural obligations pass. The form derived from the contract precedes construction because it reads the spec,
not code.

## What taste may do before delivery

The form controller reads the banks by interference and returns one verdict per region. The rule is Detective's
`controller.controller_verdict`, used exactly:

- a fence with supports ≥ 2: ambiguous;
- a fence: destructive;
- supports ≥ 2: constructive;
- 0 < supports < 2: ambiguous;
- otherwise: silent.

The votes are oriented as Detective's `orient_for_change` orients them: a smell supports change, and a clean vote
orients to 0. A region is a function or method, which is Detective's unit. The move family, and which banks bear
on it, come from the dictionary in `DETERMINISTIC_SICP.md` §3.1. The per-family bank mapping is fixed in the
`form_controller.py` unit brief. A move is gated when its proof gate exists (`DETERMINISTIC_SICP.md` §8). Progress
is that the region's verdict for that family is no longer constructive after the move. This paragraph is the
lead's design.

| Verdict | What happens |
|---|---|
| constructive | A gated move is carried out within the form budget, as a behaviour-preserving construction experiment. |
| destructive | That move family is blocked for that region. |
| ambiguous | Delivery is not blocked. It goes into the hand-back as a named residual. |
| silent | Nothing. |

Two further rules.

- Taste never overrules a behavioural obligation.
- An authored form obligation gates delivery. The brief stating a layout or a performance bound makes one.

## Authored form obligations

An authored form obligation gates delivery, whichever kind it is.

- **A performance bound** is read as a declaration and checked by the budget bank's measurement.
- **A layout** (module count, ownership, import direction) is checked statically on the assembled code's import
  graph. This is in the multi-module phase (L8 in [BUILD_SPEC.md](BUILD_SPEC.md)).

The declaration form is fixed in the unit brief, for its exact syntax only.

## How a form move is carried out

- A form move uses Detective's deterministic transform where one exists, such as its extract-function gate.
- Otherwise it is a writer request, rendered from the move by `render_request.py`. Under the scaffold a form move does not ask for a
  whole definition (no request does): a move between shapes is a re-derivation at the target shape, with no model; a move that only
  the writer can carry out is a request over the holes of the region. What a constructive verdict on a region with no hole becomes
  is open (BUILD_SPEC.md, Phase 2K, Q6, for Rohan). The spec's recommendation: such a region is derived from the contract and has
  nothing for the writer to change, so its verdict is a named residual and no move. Until it is ruled, K12 builds the recommendation and
  marks it so.

## The form budget

σ is the budget ([BUILD_SPEC.md](BUILD_SPEC.md)). Form moves proceed while each makes progress on the banks, which
means a constructive verdict resolved. They stop after as many consecutive non-progress moves as there are
constructive regions remaining. There are no fixed counts. The form budget is recorded apart from the design,
inquiry and model budgets.

## Detective's documents

Detective's `PARSIMONY_ADVISORY.md` §1 says "SICP signals are out of Uroboros's action loop". Its
`DETERMINISTIC_SICP.md` §10 says "the fully-driverless form of this loop is Uroboros's territory and remains out
of scope" for Detective. Detective's `NEGATIVE_SPECIFICATION.md` also mentions Uroboros, in the earlier framing.
These describe the earlier crawler. The 2026-12-04 ruling governs this Uroboros. The Detective documents are left
for Rohan to revise in that repository.
