# The semantic computer

Uroboros is a semantic computer in the sense of Detective's CLI: a set of sources, each deciding only its own
part, and a controller that composes them (prompt 103, in [rulings.md](rulings.md)). Nothing in it decides
success. This document describes the intended design. What is built is marked in BUILD_SPEC.md's module tables.

Rulings: 2026-11-27 (prompts 103, 132), 2026-12-02 (prompt 284), 2026-12-01 (prompt 270), and the 2026-12-04
entries on where judgement lives, on the reader, on the operator tables and the resolution of rivals, on taste,
on the five gaps (the controller's moves, the ladder of error kinds, what the writer sees, survivors flowing back
into meaning, the writer and run-record rows), on the examples, and on structural learning; 2026-12-05, on the stress levels
and on negative specification (the two-sign partition), and on checking everything the small agent does; and 2026-12-06, on the contract
writer (the brief's examples, the deterministic reader, the 4B proposing only what is checked, the whole brief confirming a restatement); 2026-12-07, on the realization scaffold (the writer's holes, how they are warranted, and what an operator is); and 2026-12-08, on state and effects (the effect premise, the frame default and its floor, selection and mapping terms).

The theory is in [THESIS.md](THESIS.md). The language is in [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md). The
operators are in [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md). Form is in [FORM.md](FORM.md). The build is in
[BUILD_SPEC.md](BUILD_SPEC.md).

## Parts

1. **Intent language.** Built as SICP builds a language: primitives, means of combination, means of abstraction.
   It has typed roles, named relations and scoped obligations. Each obligation carries a sign (required,
   forbidden, permitted or open), a scope, a status, its source span and its authority. See
   [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md).

2. **The contract from the brief.** The brief carries worked examples in doctest form, which an example compiler turns into known
   histories with no model. Its prose is read as a **closure** (Rohan, 2026-12-09; STORY_OF_STORIES.md, THE_REGULATORS_MODEL.md §6): each
   span is cut into sites, each site has a finite typed neighborhood of candidate readings, and every source narrows it only through its own
   column: the deterministic reader's complete reading and the rulings of the tokens it recognises, the declarations' sorts, the examples,
   the person's answers. An unread token rules nothing. The 4B's clauses and formula proposal add candidates and a rank and never narrow or
   confirm. A site ends `resolved`, `ask`, `certified_none` or `abstain`. A unit's obligations are then rendered as a restatement in plain
   English and one fresh call compares the whole brief with it: an audit whose dissent is a doubt and whose agreement promotes nothing. GSE proper (`gse_reader.py`) is the
   intended final reader and stays, as a proposal source: a signed obligation it produces is a candidate of origin `gse`, never a premise (Phase 2L, Q5). See Reading as closure below and BUILD_SPEC.md, Phase 2L.

3. **Operator universe.** A fixed, versioned registry of operators that generate rivals for the contract's degrees of freedom, in nine
   families and a backstop. Each operator has a site pattern, an applicability, a transformation and a footprint, and an operator is
   its footprint (Knowability, Proposition 2.4): the families are a generator of rivals, and the object is which outcomes, at which
   inputs, the contract leaves undecided. See [SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md).

4. **Solver.** `decide(query, premises, context, domains, ceiling, relations)` returns one of entailed, refuted, undetermined, inconsistent,
   out_of_scope, bounded or unsupported_query, with the minimal premises that decided it and the blockers that
   stopped it. Its bound is an instrument ceiling, not a task budget (see [BUILD_SPEC.md](BUILD_SPEC.md)). It uses the standard library only, in the shape of TrialLedger's `layer2/entail.py`. The solver
   proposes; execution decides.

   `bounded` is kept apart from `undetermined`. TrialLedger reports a reached bound as UNDETERMINED with a
   blocker. Here raising the bound and asking the person are different remedies, so Communicating Determinism §3
   (two states whose remedies differ must not share a signifier) requires two codes. This is a deliberate
   departure from TrialLedger.

5. **Rival state.** Each rival meaning has a typed state: whether it is separable, whether a separating history
   was reached on the candidate, whether it was observed, and which resolver must settle it. This is the alphabet
   of a survivor's state in Knowability II (§5), transposed from mutants to rival meanings. States with different
   remedies get different codes.

6. **Three resolvers, tried in order.** See Rival resolution below.

7. **Form planner, banks and form controller.** The form planner reads the contract and derives the
   decomposition it implies. The taste banks vote on the candidate. The form controller reads their votes by
   interference. See [FORM.md](FORM.md).

8. **Controller.** `next_move(state)` is a pure function that returns one move, from the table in The
   controller's moves. Its inputs are the outputs of every source in the table below: the brief, the example compiler, the deterministic
   reader, the 4B's clauses, the reader, the checker, GSE, the reviewer, the confirmer, the closure, the solver, the operator generator, the rival state, the resolvers, the separator
   planner, the form planner, the authored form, the compiler, the writer, the observer, Detective, the taste
   banks, the form controller, the transition comparator, admission and the run record.

   Compiler enforcement and the writer request are two renderings of that one move: the theorem and the prompt
   (Communicating Determinism, §6). The rule is one derivation, N renderers (Communicating Determinism, §9 item
   8). The enforcement and the request may differ in wording, never in content (prompt 284). §6 also gives the
   rule that the writer is never shown a pass count. The run record is the return path, so an utterance repeated
   with nothing changed is detectable (Communicating Determinism, §5).

9. **Transition comparator.** Compares attempts by obligation identity: gained, preserved, lost, still open. A
   candidate that loses a protected obligation is rejected, whatever its raw count. A protected obligation is one
   the incumbent was observed to pass on the current comparison basis: the same applicable authority, history and
   observer. It also keeps the ladder of error kinds, below.

10. **Report.** Five quantities in place of one delivery rate (Knowability II, Definition 6.3, transposed): H₀,
    the rival meanings in the universe; L, those resolved by structure; L_ind, those the corpus resolver could
    resolve; H*, those still open; and I_ext, the teacher's queue, ordered by κ. Until the corpus resolver
    exists, L_ind is reported `unmeasured`, never 0 (Communicating Determinism §9, items 5 and 7). The report also carries the
    two-sign counts: the inputs of each class of the partition, and the survivors by sign and fate.

11. **Wiring guards.** Detective's `consumption` and `distinction` guards run over Uroboros's decisions.

12. **Two-sign partition.** Each premise's sign at an input is computed. Each input of a unit is classed DOF⁺, DOF⁻, open,
    DOF⁰ or collision, and the classes are routed. See The two-sign partition below.

13. **Realization scaffold.** The function's body is built from the confirmed premises with no model: a case table, guards, an
    expression, the conventional interface of a sequence term, a standard representation of a class's state. The 4B fills only
    the holes the premises warrant, and chooses only among finite labels. See The realization scaffold below.

14. **State and effects.** A class declares an abstract value (a map, a set, a sequence, a counter, a scalar); a method's effect is an ordinary
    obligation over it, with `before` and `after` roles. A declared interpolated default says a method changes only what its sentences say
    (Rohan's A); the same roles left open are the floor (his B); a default is defeated, never chosen by order. The solver, the
    partition and the planner work over states, and a history example of a class is decided against the abstract model. See
    [INTENT_LANGUAGE.md](INTENT_LANGUAGE.md), State and effects, and The two-sign partition, Over state, below.

## The controller's moves

`next_move(state)` returns exactly one of these. Every outcome of every source is wired to one of them.

| Move | Called by | What it does |
|---|---|---|
| `read` | reviewer `dissent`; a checker refusal (`syntax`, `undeclared_call`, `unsupported_form`, `unlifted`, `type_mismatch`); solver `unsupported_query`; spans not yet read (reader `abstained`); a deterministic reader `refused`; clauses `unattested`; a confirmer dissent (`addition`, `omission`, `contradiction`, `decided_but_open`, `open_but_decided`) or `unattested`; a unit whose restatement is not yet confirmed | The affected spans are read, or read again one rung down the ladder, and the units that are due are confirmed. (Phase 2L, unit 14, replaces this row with the closure's: the sites of the spans are closed, the 4B asked only where Reading as closure says, the units due audited.) |
| `ask` | an open-site rival with κ > 0; brief `conflict`; solver `inconsistent`; confirmer `abstained`; a collision with a repair (partition `collision`); a negative survivor no obligation speaks for (the triage question); reviewer `abstained`; any open intent, conflicts included | The highest-κ question goes to the person, in their terms. A collision with a repair is asked first, as one repair question; a collision with none is a conflict, handed back as before. |
| `construct` | the first request | One scaffold per procedure from the form plan, derived from the confirmed premises (The realization scaffold), with tests from the separators at settled sites: the pins of DOF⁺ inputs and the fences of DOF⁻ inputs. A scaffold with no hole is the candidate, and no writer is called. With `--from`, there is no first request: the existing code is the incumbent and the first move is `read`. |
| `repair` | a test failed and the observed outcome matches a rival's prediction; a contradiction that matches no structured rival; `same_rung` after a repair; `rung_down`; `lost` without `gained`; `repeated_request` | The request names the semantic step, the operator and the site, and opens only the hole of the procedure that owns it (a step whose site lies in derived text opens nothing: the run hands back, naming it; the spec's decision, BUILD_SPEC.md, Phase 2K, K-S14). When nothing structured matches, `point_outcome` supplies the rival: every single changed outcome on a grounded history matches some rival, so a repair always names a step. After `same_rung`, `rung_down`, `lost` or `repeated_request`, the previous realization is added to the excluded realizations, and the incumbent is kept. If nothing new can be excluded, the move is `hand_back`. |
| `repair_prerequisite` | observer `prerequisite_failed`, or `unreached` | No behaviour verdict yet. The prerequisite is repaired. |
| `reconstruct` | the compiler refused the reply; writer `reply_incomplete`; no admissible reply | The same hole or holes, with the refusal and the excluded realization shown. After an incomplete reply the reply is narrowed to the first hole. |
| `isolate` | an edit gained obligations but lost a protected one | A construction experiment on part of the edit, to separate the effects: progress in one place and regress in another (prompt 100). It grafts a subset of the candidate's changed procedure bodies onto the incumbent. It is deterministic, and no writer is called (`graft.py`). |
| `remeasure` | observer `unavailable`; writer `unavailable`; any instrument fault, writer or observer | The instrument is fixed. No behaviour verdict. |
| `form_move` | the form controller is constructive and the move is gated | The move is carried out as a construction experiment ([FORM.md](FORM.md)). |
| `deliver` | a state condition: every enrolled obligation is `passed` on the incumbent, no question with κ > 0 is pending, no constructive form verdict with a gated move is pending, no authored form obligation is unmeasured or exceeded, and admission is `admitted` | Admission of the exact bytes. It carries named residuals, such as an ambiguous taste verdict. |
| `hand_back` | admission `withheld`; `same_rung`, `rung_down`, `lost` or `repeated_request` with nothing new to exclude; a collision with no repair, or a repair question the person answers with the brief as written; the run reaches its boundary | The result is returned with its named residuals, and with the reason when admission was withheld. |

The run reaches its boundary when no move is eligible or a budget is exhausted ([BUILD_SPEC.md](BUILD_SPEC.md)).
The stop rule for `read` is in the Budgets there.

### The move's data shape

A move is one value. Both renderers derive only from its fields.

- **kind:** one of the 11 moves.
- **warrant:** the deciding codes and their sources.
- **step:** the operator, the site and the rival, when the move is a repair.
- **slots opened:** the procedures.
- **tests:** histories with expected outcomes.
- **exclusions:** the excluded realizations.
- **read-only context.**
- **residuals.**

This shape is the lead's.

## The ladder of error kinds

Rohan (prompt 100): "if an error is of the same type after an attempted fix, then that is informative. it tells
you that the fix failed. If the error type *changes* and it changes to a different, or even lesser KIND of error,
then that tells you that you made *progress* and that in *itself* is informative."

The transition comparator keeps the ladder: compiler refusal < prerequisite failure < behavioural contradiction <
pass. An observer `unreached` sits on the prerequisite-failure rung. Rohan (2026-12-04): "Good, correct, the change in kind of error is quite important to include as a measure
of "progeress" for how code is written by Uroboros".

- The comparator reports the step a candidate moved on the ladder, in addition to the change per obligation.
- `next_move` uses it.
- Staying on the same rung after a repair means change approach, not repeat.

The step is reported as one of three codes: `rung_up`, `same_rung` or `rung_down`. These names are the lead's, not
Rohan's.

## What the writer sees

The writer receives one request, a rendering of the one move.

- The open scaffolds: for each open slot, its derived Python with its holes named, never a bare header to write a whole
  definition from. A hole is a Python expression, and the writer writes native Python for it.
- For each hole, its result kind, its scope (the names it may read) and what syntax it may use; for each choice, its finite labels.
- The read-only context.
- The tests it must pass, as concrete histories.
- On a repair, the one named semantic step. For example: "the remaining lifetime is taken at capture, not
  restore".
- The excluded realizations.
- The brief's own words, verbatim, prose and worked examples, as read-only context. The checks come from them and the writer reads
  both (the earlier writer was handed the brief's whole prose first). Nothing enforces the words, so the request and the compiler's
  enforcement still differ in wording, never in content.
- One instruction, because the move is one. A finite, typed choice that is valid by construction is part of a hole's or a choice's
  terms, not a second instruction: Communicating Determinism §6 ("one imperative and never a menu") is the criterion of Detective's command
  surface for its model caller, whose legal move set is singular and to whom a menu invites grinding. It is not a rule that the writer
  may be given no choice. Where the contract leaves a realization open, choosing among equivalent ones is the writer's part (DOF⁰,
  Thm 6.2), and it is offered as an enumeration the decode-time schema enforces.
- Never a pass count. This part of §6 does apply to the writer: a score is the most reliable way to make a model reach outside the tool and grind.

## The realization scaffold

Rohan, 2026-12-07, on how the earlier system wrote code: "The idea was to keep it to an AST subtree design, then I allowed some
*warranted* hole-filling of specifics to cover an imperfect AST construction pipeline to encode the spec. Consider this from the
underlying approach to information theory in Detective and its knowability paper". On where its shapes come from: "Derived from
someplace principled." On a whole function written by the 4B when no shape fits (his answer to the lead's question 3 of 2026-12-07: may the writer still write a whole function when no derived shape fits): "I think not." The design below is the lead's, from
those words and his approvals of the same day; the units are in BUILD_SPEC.md, Phase 2K. What is built is marked there.

**The body is derived, with no model, from the contract's footprint structure.** From a unit's confirmed premises the body is an AST
built by fixed rules, one shape per form of premise: finite case rules are a decision table, one branch per value guard (Knowability's
γ_r: one branch per outcome value, its condition the rules' applicabilities taken together; Phase 2K, K-S15); a refusal (a raise
under a condition) is a guard that precedes the table; a defining relation (`result == e`) is one return of `e`, written out when
`e` is expressible in the approved Python subset. Control flow is never the 4B's. The shapes are found in the confirmed obligations'
own terms, never in the problem the brief is about: that a term is `sum`, `len`, `min`, `max`, `all` or `any` over a sequence role, or
that an obligation's body is `result == raises(E)`, is a structural fact about the obligation, as an operator's site is.
Nothing here recognizes a problem or a problem shape (AGENTS.md).

**Sequences take SICP's conventional interface.** SICP §2.2.3 designs programs around sequences as conventional interfaces: enumerate,
filter, map, accumulate. A term that aggregates or quantifies over a sequence fixes the stages that exist and their order: the
accumulate stage is the term's own operator, the enumerate stage is the sequence role, and the quantifier's body is the per-element
stage. All four stages have a term: the filter and the map stage are `Comp` terms ([BUILD_SPEC.md](BUILD_SPEC.md), Phase 2M, unit 3; Rohan, 2026-12-08, "Yes it should").

**Classes take SICP chapter 3's data abstractions.** A class's state is a standard mutable data abstraction behind an abstraction
barrier (SICP §2.1, §3.3): a table (§3.3.3), a queue (§3.3.2), a counter (§3.1.1) or a set (§2.3.3, made mutable by §3.1's local
state). Its methods are the abstraction's fixed operations, so the representation is fixed once, behind the barrier. In the first
dictionary each abstraction has one representation, so there is no choice for the 4B; a second representation enters only by the
admission law, and only then is a choice among mathematically equivalent realizations (SICP §4.4: "the user must choose from the set of
mathematically equivalent networks") DOF⁰ by the partition. The state attribute takes the abstract role's own name. Which operation a
method names is read from its effect obligations (Phase 2M): it binds to the operation of the abstraction whose defining relation those
obligations equal, and where none binds nothing is written.

**A hole is warranted by the partition, never by hope.** A hole is a place the derivation cannot write: an expression the approved
subset cannot render, or an outcome the contract leaves free. Each hole carries the probes it moves, and the partition's class at
each decides it ([BUILD_SPEC.md](BUILD_SPEC.md), Phase 2K, The warrant): pinned or fenced (DOF⁺, DOF⁻) with the test enrolled, or
free (DOF⁰), is warranted; open is a question to the person, never a hole (the intent residual, Knowability §10); a collision
is a repair question; a probe that is bounded is a named residual. No test, no hole. This is the same object as a rival's footprint
([SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md), What an operator is), read a third way: what to ask, what to pin, what the writer may fill.

**The 4B fills warranted holes and chooses among finite labels; it never authors structure.** Structure and choices come under
DETERMINISTIC_SICP Law 4 (statistical components rank, never fence, never emit content): a choice is a finite label under a
decode-time schema, so a label outside the set is undecodable. A hole's fill is not cited to Law 4: it is the "warranted hole-filling of
specifics" Rohan allowed (2026-12-07), native Python text, parsed with `ast` and checked against the hole's syntax whitelist, its enumerated scope and its result kind
before anything runs. A fill that fails is refused, in that hole, with the reason, as a writer's reply always was.

**Where no shape fits, nothing is written.** A contract the dictionary derives nothing from is the intent residual, a question when the
partition has an open region, or a hand-back naming what was not derivable. The 4B never writes a whole function.

**One dictionary, one loop.** Construction places code at a shape, and a form move goes from one shape to another, gated (FORM.md):
both read one dictionary, which is adapted from Detective's `templates.py` (DETERMINISTIC_SICP §6), not copied. A shape is added
only by that document's admission law (§4.2, item 3). The scaffold is what `construct`, `reconstruct` and `repair` carry; there is no
second writer path beside it. The operators' rivals, the partition and the separating tests are what name a hole's footprint, and
Detective's banks read the code the scaffold produced.

## Rival resolution

- A rival at a site the brief settled is refuted by authority. The structure resolver does this, and it is free.
  Its separating history becomes a test the writer must pass. This is mutation testing's pinning: the rival is
  the mutant, the separating history is the killing test.
- A rival at a site the brief left open cannot be refuted by any source. Its separating history becomes a
  question to the person, in their terms: the separating history as concrete public calls, with each reading's predicted outcome, asking which the person wants (the lead's design). Questions are ordered by κ, how many rivals the answer settles, and
  stop at κ → 0.
- A worked example settles only its own input (a point example) or its own calls (a history). If the brief gives `get("a") → 1` and nothing more about what
  `get` returns, rivals that are not refuted on that exact history stay open and go to the person. An example in the brief's doctest
  form is compiled with no model into a known obligation, a positive claim by authority (DOF⁺, Negative Specification Def 4.1): a
  single-call example, a Traceback included (its body says the result is a raise of that class), is a point obligation, a solver premise that
  pins its input and collides with prose by Prop 5.5; a multi-call example, a method call or a call of a callable with no declared return is a
  history, a test the writer must pass. In `op_repair` an example is a premise like any other, and "the example
  yields" is a rival the person may choose. The exception for a model's proposed history is as before: its lifted relation
  came through lifting cleanly and was confirmed against the brief. Its refutations count as stated.
- Open design (2026-12-05). Under the split ruling of 2026-12-04, operators on a history act only on what it states, so
  every rival they generate is refuted on the example's own history, and no rival about other inputs (such as what `get`
  returns for a key never put) reaches the person. In this build those meanings are reported as unsupported operators
  (`effect_target`, `return_phase`), with their reasons. Asking the person about them is open design, to be built with those
  operators.

Resolvers, tried in order:

1. **Structure.** Free.
2. **Corpus.** The call-site evidence from other units of the same build (in Knowability II §6, the population of
   call sites, such as a censor "no caller passes a negative amount"). It arrives with the multi-module phase
   (L8 in [BUILD_SPEC.md](BUILD_SPEC.md)). Until then it is unbuilt, and reports `corpus_unmeasured`.
3. **Teacher.** The person, or an operator answering in the person's place. Its queue is ordered by κ and stops when κ reaches
   zero.

Structural learning is not the corpus resolver. It is a classical model trained on Uroboros's solving traces,
and it is outside this build entirely (rulings, 2026-12-04).

The report is H₀, L, L_ind, H* and I_ext.

**An answer is a source like any other.** In practice the person Uroboros asks may be played by an LLM operator.
Rohan (2026-12-04): "Do note that while Uroboros is written as if driven directly by a human operator, the cheap
hack/dirty run I'm using right now is to have an LLM like you actually be the "human" driving it. That shouldn't
actually change anything about Urobros itself". So an answer carries its authority as provenance, in the
obligation's provenance field: the person, or an operator answering in their place. The run record keeps it.

### Survivors flow back into meaning

A mutant that survives Detective's suite and has a witness input becomes a grounded history for `point_outcome`.
It is resolved by the rule above.

- A settled site: a new test.
- An open site: a question to the person. This is the intent residual of Knowability §10.
- Classed equivalent: out. The rival state is `equivalent`, which is distinct from `no_separator`.

Rohan (2026-12-04): "Yes, and these are the sorts of things that are important to get right, why "semantic
computer" isn't just a cute nickname."

## The two-sign partition

Rohan, 2026-12-05: "your reading about "negative specification" is a very important element that we haven't yet built properly/fully.
That's a key element of the semantic computer." Then: "We need to properly spec out then build this, as we did earlier for the
whole uroboros project. Let's work out the spec so Haiku-level agents can plow through the build". The lead's design, with its readings put to him,
was approved: "Yes, approved, including your readings". The theory is `/Users/rohanvinaik/tools/Detective/docs/theory/NEGATIVE_SPECIFICATION.md`
(Def 4.1, Prop 5.5, Thm 6.2, Def 12.1); see [THESIS.md](THESIS.md), Two signs. What follows is that design; what is built is marked in
BUILD_SPEC's Phase 2S table. Wording that is not Rohan's is marked the lead's decision.

### The region table and its routing

Per unit and probe, the allowed outcomes are propagated: from the confirmed premises of the unit, the outcomes of the return role that
the solver does not refute at that input. An outcome is a returned value or a raise of an exception class (the conditional raise, Rohan
2026-12-06: "Yes it should"; INTENT_LANGUAGE.md, A raise). Each input is then classed. The lead's table, approved by Rohan (2026-12-05, "Yes, approved, including your readings"):

| Allowed outcomes at an input | Class | Route |
|---|---|---|
| one, pinned by a positive claim | DOF⁺ | a test |
| a proper subset, cut by negative claims | DOF⁻ | a test of the fence |
| several, an intent rival differs | open | a question, by κ |
| several, no rival differs | DOF⁰ | the writer, never asked |
| none | collision | a repair question, else hand-back |

**Each premise's sign at an input is computed, not declared.** A premise declared `required` can be a negative claim: at an input where
it holds, `result >= 0` allows many outcomes and forbids some, and `forbidden result == 5` allows all but one. A premise's sign at an
input is read from the outcomes it allows by itself there, against the domain: one outcome, positive; a proper subset of several, or
none, negative; all of them, silent (it says nothing at this input, as where its applicability is false). The
domain is the planner's own at that probe (the values the premises name or compute, the raises they name, the fresh values, and `UNLISTED`
when the sort is open, which stands for every outcome nothing names, a raise of another class included), so a class is relative to the declared
domain as σ is. A premise that only bounds the returned value (`result >= 0`) says nothing at a raise, so a raise the brief states under a
condition is pinned (DOF⁺) there, not in collision with it.

The lead's decisions on the table (not Rohan's):

- The table is read top to bottom in this order, and the first row that matches is the class: bounded, collision, DOF⁺, open,
  DOF⁻, DOF⁰. A probe where the solver was cut by the ceiling has the class `bounded` and is never counted as settled. DOF⁺ needs
  a domain of at least two outcomes, so a one-outcome domain pins nothing and is DOF⁰.
- "A rival differs" means a rival whose resolution is `pending_teacher` and whose separation has this probe. Every pending rival of
  a probe is recorded with its region whatever the class, so none is hidden. An `admissible` narrowing rival does not count: it is DOF⁰
  by [NEGATIVE_SPECIFICATION.md](/Users/rohanvinaik/tools/Detective/docs/theory/NEGATIVE_SPECIFICATION.md) §4.
- Routing is by the mechanisms that already exist. A test, for DOF⁺ and DOF⁻, is a test the separator planner's cover enrols (σ stays the
  minimum cover: the partition does not add a test at every probe). A question, for open, is the question κ already orders. DOF⁰ is
  asked nothing, which is what the existing resolvers do. The partition makes the class explicit and recorded, counts it, and adds
  the one route that did not exist: collision.
- A unit with a generated rival has regions: an expression unit with a return role, and a history unit. At a history probe the outcomes
  are the joint assignments of the result roles the history reads, each over the planner's domain, and the one premise is the history
  itself, so its collision is a history that contradicts itself, which has no repair and is handed back as a conflict. A history's raise
  expectations are fixed by the obligation and add no outcome dimension; an expression unit's raise is an outcome of its return role, as above.
  A unit with no return role has no region, and states no raise (a raise of it is stated in a history).

The partition is carried in the State and in the episode, with each premise's sign at each probe, so that a trained learner reads the
classes and not only the moves. The report carries the two-sign counts.

### Collision repair

A collision is an input where the confirmed premises allow no outcome. That is Prop 5.5's inconsistency of a two-sign teaching set,
"the code analogue of mismatch repair". Until now a collision was a conflict and the run handed back with its text. Now, where the
brief's own premises pin the result by an expression, the collision is repaired by the person's choice (the solver names the deciding
premises; the repair is left to the person, as TrialLedger leaves it).

The reading approved: when a premise in the deciding group is `result == e`, the region R = not other[result := e] is built by
substitution, and `op_repair` generates one rival per premise, "this premise yields on R", and one rival "R never occurs" (a
precondition). One question at a witness in R separates them. The answer is a known obligation with its authority; otherwise the run
hands back.

In full (the steps are the lead's, under that reading):

- The **group** is the deciding obligation ids the solver names at a collision; probes with the same group are one collision.
- The **pinning premise** is the first premise of the group, in the order of the obligations, that is required, known or interpolated,
  and whose body is `result == e` or `e == result`, with `e` reading inputs only.
- **X** is the conjunction, in the group's order, of the claims of the group's other premises with the result role replaced by `e`.
  **R** is `not X`: the inputs at which what the pinning premise says violates what the others say.
- The rivals, for each premise of the group, are the **full yield**: that premise with its applicability conjoined with X (it applies
  only where X holds, so it yields on R, and the others constrain R: any value they allow). For the pinning premise there is also the
  **minimal yield**, Rohan's second rival (2026-12-05: "Agreed, both as rivals to test against the encoded spec"): on R the result is
  the value the other premises allow nearest to the value `e` the pinning premise demanded, the projection of `e` onto the allowed
  set. Against a bound `result >= c`, `<= c`, `> c` or `< c` it is the nearest endpoint, written by substitution as the pin's body
  `result == max(e, c)` (or `min`), with the integer step for a strict bound; it is offered only where that value is unique and
  expressible (one other premise, a bound with no applicability, its limit reading inputs only, a strict bound only on an int),
  otherwise only the full yield is. And one precondition whose body is X (R never occurs: the function is never called there). The
  witness is the group's first collision probe, which lies in R.
- The question shows the witness as concrete public calls. Reading A is the brief as written, which allows no outcome for those calls.
  Each other reading is a rival with the outcome it predicts at the witness, or that the calls never happen. The full yield of the
  pinning premise, which allows more than one outcome, is shown as "any value the other sentences allow (the writer chooses)".
- The answer: a premise that yields (fully or minimally) replaces that premise by its yielding form, known, with the answer's authority and the span kept;
  R never occurs adds the precondition, known, with that authority and no span; the brief as written is a hand back. Either way the run
  records the authority, and a later plan finds any collision that remains and asks again for that group.
- Where there is no pinning premise, or X reads anything but inputs, there is no repair: the collision is a conflict, handed back as before.

What the repair does not decide. Which premise yields, and how, or that R never occurs, is the person's. After a full yield the other
premises govern R, and what they allow there is classed like any input (open, DOF⁻ or DOF⁰); after a minimal yield the result on R is
the one nearest value.

The lead's correction (2026-12-05), recorded: the earlier reading of the table, "the floor wins, so the result is the bound (for a
price, 0)", was the minimal yield, not the full yield. Under the full yield the bound only allows any value at or above it.

### Negative survivors and triage

Detective's `converge` runs a two-sign policy (`two_sign=True`; the CLI's `--two-sign`; Wesker's policy id carries `+neg`). Its μ⁻
operators perturb the codomain: they replace a return with `None`, a constant, the argument, the previous call's value and so on
(Wesker's `MU_MINUS_CATALOG`, Def 11.8). A μ⁻ mutant the suite does not kill is a **negative survivor**: an outcome the covering tests
admit although no correct implementation may have produced it, or one the person never said was acceptable. It carries the sign
`negative`; a survivor of the program-text operators carries `positive`. The sign is the survivor's category (`OUTPUT`, Wesker's
`MutationCategory.OUTPUT`; the lead's decision). Detective's standing is always the two-sign standing (Rohan, 2026-12-05, on the triage point: "Agreed, both as rivals to test against the encoded spec, agreed on the triage point").

A negative survivor is routed by the existing fates. A witness with an obligation speaking at it is grounded and becomes a probe for
`point_outcome`, a test where the site is settled; outside the declared inputs, no witness and a witness the declarations cannot
express stay as they are. A negative survivor at a witness where no obligation speaks is the intent residual of Knowability §10 and
becomes a **triage question** (Def 12.1: the finite enumerated survivor set is partitioned by the operator): the calls, then (one triage question per negative survivor: Rohan's ruling, 2026-12-05, as above)

- A: only y (the candidate's outcome). The answer is a known required obligation `result == y` for those inputs, with the answer's
  authority, as for any residual.
- B: y' (the perturbed outcome) is also acceptable. The answer is acknowledged free: DOF⁰ by the person. It adds no obligation and no
  test, and it never pins y'. The survivor's fate is `acknowledged_free` (the lead's name), and it is reported.

The two readings differ from a positive survivor's question, where B is the mutant's behaviour taken as intended and so is pinned.
A negative survivor's B only says the outcome may be returned: it leaves the writer free there, which is what Thm 6.2 says DOF⁰ is.
The unbuilt μ⁻ operators (`partial`, `unsupported` in the catalog) are named residuals of every run that used the two-sign standing,
so that the absence of a survivor is not read as the absence of the probe.

### Starting from existing code

Rohan, 2026-12-05, on the stress levels: "Should work on prior states. The point of the CodeSignal-style approach is to test
problem-solving in the form of an evolving and expanding specification set. Uroboros is meant to build a simpler/more high-level spec,
then be able to problem-solve to reefactor to preserve earlier work while *changing* the spec in ways that are not contradictory."
`uroboros build --from <file>` starts from existing code as the incumbent, and the levels of a task are chained in the stress corpus's
RUN.md. The comparison basis is unchanged: an obligation the incumbent was observed to pass is protected (part 9), so a candidate that
loses an obligation the earlier code satisfied is rejected whatever its raw count.

### Over state

Rohan, 2026-12-08, on the effect premise and its frame: "Let's go with A for now, see how it works, with b as the "reasoning floor" the
"knowably correct" extent of the semantic computer that can serve as a warrant of correctness at the floor and "usefulness" from a, which is
then checked against the formal spec so a proposed, interpolated reading can be allowed to stand so long as it passes the strict
compiler style/specification contract". The units are in BUILD_SPEC.md, Phase 2M; the design is the lead's from that ruling and the sources
it named: Knowability II's state codomain, the Clearinghouse's censors (eliminate with evidence; unknown is not false) and TrialLedger's
defaults with defeaters.

A method of a class with a known abstract value has regions. Its input is the pair of the abstract state before the call and the call's
arguments, and its outcome is the joint assignment of the result and one `after` coordinate per role, each over the planner's open domain
of named values and `UNLISTED`. The table above is read unchanged over that outcome. A state is reachable only through calls whose steps the
premises pin (a test can choose only what the contract determines); a step that is not pinned ends the path and is named, not guessed. The
probes are bounded by the machine's ceiling, so `bounded` counts rise for classes, and the report says so. The test of a state probe is
a history the model predicts, observed through the class's public observer methods; an effect no observer reads is named `unobserved`. An effect stated with known authority that no observer reads blocks delivery and is named in the hand-back; a role a frame default covers never does.

Each region carries what it rests on. A region whose deciding premises hold a frame default rests on it; one that holds none is
warranted at the floor. A default that a known premise, an answer or an example contradicts is suspended with its defeaters (all
that are in the minimal deciding set together, never one chosen by order), reported, and its roles are open where a rival differs. A report
names each default a delivery rests on, and such a delivery ends `delivered_on_defaults` (exit 0), distinct from `delivered`; no default is ever written as known.

The report states the floor and the defaults in these lines, after the two-sign regions and in this order: `state: <unit>: no abstract value` for a class with none (no floor line and no empty list in its place); `floor: <n> regions warranted by known premises; <m> rest on frame defaults`; `frame default <id>: standing, checked by <k> tests`; `frame default <id>: suspended by <defeaters>`; `unobserved: <method> changes <role>; no observer method reads it`; `state: <method> at <state> leaves the next state undecided; states beyond it are not reached`; `bounded: <unit>: <n> states reached, cut by the ceiling`.

### Deferred

Censors (NEGATIVE_SPECIFICATION Def 9.1 to 9.5, population-derived negative constraints) are deferred to L8, which holds the corpus
resolver: a censor is `UNVERIFIED` until it is spine-sourced and passes the admissibility test, and is never promoted by assertion.

## The contract from the brief

Rohan, 2026-12-06: "this specification/contract weakness is another part that was abandoned for some unacountable reason. We need to
properly build the spec to work out how to recover the *correct* version, then bring it back to life". On the old deterministic reader:
"Spec'd afresh. We changed a LOT since then, the *idea* is correct, but we shouldn't try to retrofit the old code to the current system. A
proper rebuild". 2026-12-05: "anything that the small agent does should be checked. LLMs are agents of hallucination and fluid
proposal/generation, not statements of truth. What they propose needs to be checked to ensure it does not violate a requirement that has
been established". The design below is the lead's from those words; the units are in BUILD_SPEC.md, Phase 2C.

**Examples.** The brief carries worked examples (rulings, 2026-12-06: "Yes"), in native Python and no grammar of ours: doctest. A `>>>` line
begins a block, the lines after it are its expected output, a `Traceback` and an exception name expect a raise, and a blank line ends it.
Consecutive `>>>` lines of one block share one fresh receiver. The example compiler (no model) lowers a block to the straight-line Python
the history proposal form already is, parses it, checks its literals against the declared types, and keeps them literal: they are
grounded values, DOF⁺ by authority, not witnesses to lift. A single-call example becomes a known point
obligation (its applicability the inputs equal to its literals, its body the result equal to its expected value, or to a raise of the
Traceback's class), a solver premise; any other block becomes a known history. Its refusals name the line: `syntax`, `undeclared_call`, `type_mismatch`, and `contradiction` (two
examples that make the same calls and expect different results). A refused example stops the run before it starts.

**Readings are checked against the examples.** Before a unit is confirmed, every prose reading of it is checked, with no model, against
the examples: if the readings force an outcome other than an example's at its input, they are refused with `contradicts_example`, naming the
example's lines, and the spans that decide it go down the ladder. Rohan, 2026-12-05: "What they propose needs to be checked to ensure it
does not violate a requirement that has been established". Readings that are inconsistent among themselves are Phase 2S's collision,
not this check's.

**The ladder.** *(Superseded by Reading as closure, below: the three rungs are replaced by one closure, and the 4B's rungs are proposal sources. Kept as the record of Phase 2C.)* A prose span is read by the deterministic reader first. It abstains rather than guesses: a span it cannot read is refused
with a reason, never partly read, and a span it reads gives obligations with the clause each came from. A refused span goes to the 4B,
which restates it as short plain-English clauses, each citing exact words of the span (a clause whose words are not in the span is refused:
`unattested`); each clause goes back through the deterministic reader. Only if the reader refuses the restatement too does the 4B's
formula proposal run, the last resort the 2026-12-04 ruling allows ("the workarround was for the small model to propose and have that be
checked against the spec"). Its proposal is checked by the checker and the per-span reviewer, and then by the unit's confirmation like
every other reading. A reading that a later check dissents from moves one rung down, so a deterministic reading is never re-read the same way; at the last rung, the formula proposal, the span is proposed again, within the reading budget.

**Confirmation of a restatement in words.** A deterministic renderer turns a unit's obligations (a unit is a declared function, a class
with its methods, or the module) into plain English: a fixed glossary of the restatement's own terms, the declared interface, one
numbered statement per obligation, and each statement followed by the clause it came from. One derivation, N renderers: this is a second
renderer of the same obligations beside the Python-shaped one the per-span reviewer reads. One fresh call per unit sees the whole brief
(prose and examples), the declarations and the restatement, and never the reader's prompt. It confirms, abstains, or dissents with a class:

| Class | The restatement | Quotes it must give | Spans read again |
|---|---|---|---|
| addition | says something the brief does not | the restatement's | those of the quoted lines |
| omission | lacks something the brief states | the brief's | those that hold the quoted words |
| contradiction | says what is incompatible with the brief | both | both sets |
| decided_but_open | decides what the brief leaves open | both | those of the quoted lines |
| open_but_decided | leaves open what the brief decides | both | those that hold the quoted words |

A quote is checked by substring (up to whitespace) in the text the call received before the dissent is acted on. A dissent whose quote is
not there, or that lacks a quote its class needs, is `unattested`: it is not acted on, and the unit is confirmed again within the reading
budget. The reader is shown only the fact that an independent check found the reading does not say what the brief says, never the
reason or the quotes (rulings, 2026-12-05). The confirmer sees the examples and may quote them: a quote from an example block is attested. An example is brief authority and is never
changed by a dissent; a quote only inside an example doubts every site of the unit (Phase 2L: a dissent is a doubt and never moves a span down a ladder).

**Status.** *(Superseded by Reading as closure, below.)* An example is `known` when compiled. A reading is `known` when closure resolves its site at the known level, from premises none of which is the 4B's; what only the 4B proposed is `proposed` and is never a premise. The unit's confirmation promotes nothing (INTENT_LANGUAGE.md, rule 2).

**What is not here.** The typed-AST wire of the earlier system, its problem-specific operation frames, and any recognizer for a problem
shape (AGENTS.md). Any prompt text of this part is kept only after the held-out evaluation of BUILD_SPEC.md, Prompt text.

## Reading as closure

Rohan, 2026-12-09: "Spec it out fully so a bunch of haiku agents can build it with a workflow, let's see if it recorvers the actual intended build properly". The design is the lead's from STORY_OF_STORIES.md (§§1 to 3, 5 to 7, 11, 12) and THE_REGULATORS_MODEL.md (§§3.4 to 3.6, 4.4, 6.1 to 6.4), TrialLedger's `layer2/coherence.py`, SquishOS's `close_nodes` and Homeostat's `eliminate_two_sign`; the units and their rows are in BUILD_SPEC.md, Phase 2L. Where the sections above say a span is read on a ladder, or that a reading becomes `known` when its unit's confirmation confirms, this section replaces them.

**Sites and neighborhoods.** A span is cut into **sites**: one per outcome a recognised token anchors, or the whole sentence when it anchors none; where the deterministic reader reads a sentence whole, its reading is the site's. A site has a finite **neighborhood** of **candidates**, each one obligation or the reading NONE ("this statement states no requirement"), generated deterministically from the span's recognised tokens (the lexicon's labels), the declared callables, parameters and sorts, the abstract values and their sorts, the literals of the span and the operator registry's binding family as the generator of rivals, bounded by the ceiling with a named `bounded`. A condition or an outcome clause that the first and second registers' parsers read rules it and is the one seed; one they do not read is seeded wide (comparisons of each role with each other role and each literal of the span, membership over the state roles, connectives only as the span's tokens say). It is never made from a list of problems. A candidate is ruled on eleven **coordinates** (scope, sign, channel, raises, effect, state_role, mentions, operator, condition, literals, binding), each a finite set of atoms: a source may rule a coordinate yes (the candidate has the atoms), in (it has one) or no (it has none), or leave it unruled. This is the ternary of the Story of Stories on one dimension: a ruled yes or no narrows, and what is not ruled contributes nothing and is never counted as a no.

**Premises, each in its own column.** A premise removes a candidate only through its own test, and the removal is recorded with the premise and its cause. Its **kind** is `strict` (supports `known`), `default` (supports `interpolated`) or `proposal` (supports `proposed`; shown on its own and never built on). The deterministic reader gives a complete reading of a site, or the rulings of the tokens it recognises; the declarations give sorts; the examples give what a point or a history says; the person's answers give the chosen reading. The 4B's clauses and formula proposal are `proposal` kind: they add candidates and a rank; a ruling is never read out of the 4B's text, because provenance decides the kind and never the label. Nothing the 4B proposed becomes known by itself.

**Closure.** The candidates are narrowed to a fixed point that does not depend on the order of the premises: a premise applies by its own test against the frozen snapshot of the round and never because of another candidate's removal (SquishOS's `close_nodes`, not TrialLedger's guard). Premises of one source and one identity count once. A candidate's status is the weakest of what supports it; a candidate only the 4B proposed is `proposed`.

**Four endings per site.** `resolved`: one survivor, its status its weakest support. `ask`: several survivors that a probe separates: the existing separator and question machinery puts the highest-κ question, the survivors shown as peers (none is "the brief's reading"), and the answer is a strict premise. `certified_none`: no survivor, a named conflict with the causes that removed each candidate; where the cause is an example against a reading, Phase 2S's collision repair asks which yields. `abstain`: several survivors that nothing separates, nothing read, or a lone proposal of the 4B: a named residual. The check for `certified_none` comes first, so that no premise that empties a site is read as a resolution.

**What the 4B and the confirmer are.** The 4B proposes candidates and ranks them. The unit's confirmer is an independent second reader of each decided unit: its `confirmed` is recorded and promotes nothing, its dissent is a **doubt** that withdraws the standing of the deterministic reader's complete reading at the sites it names and widens their ring, so that it can cost the person a question and can never decide a reading true or false. The guard (THE_REGULATORS_MODEL.md §4.4): only a signal independent of the memory can teach it.

**What the examples tell.** As strict premises an example removes any candidate that cannot give its stated outcome. Across a unit's several point examples, agreement, joint absence and contradiction on a coordinate give hypotheses (STORY_OF_STORIES.md §3), of kind `proposal`: they are shown on their own and order what the strict premises leave, and they are never `known` and, until a ruling of Rohan's says otherwise, never `interpolated`.

## The source table

This is the one place judgement lives. A source is used only for what its second column says.

| Source | Can establish | Cannot establish | Codes |
|---|---|---|---|
| Brief (person) | intent | none | stated, open, conflict |
| Example compiler (the brief's doctest blocks, no model) | the obligations its examples state, exactly, with literals kept: known, authority the brief | what an example does not state (a point example settles its own input, a history example its own calls); anything about the prose | compiled, syntax, undeclared_call, type_mismatch, contradiction |
| Deterministic reader (GSE for code, rebuilt after GSE's architecture; layers lexicon, tokens, parse, operators, claims, emit; it reads functions, methods and classes) | the complete reading of a site it reads whole (a strict premise), and the rulings of the tokens it recognises (strict, each a coordinate yes, in or no); the abstention that a span states nothing | anything for a token it does not recognise: an unread token rules nothing; a candidate by its own reading of the 4B's clauses (those are proposals) | read, non_bearing, refused |
| Example check (readings against the examples, no model) | whether the unit's readings can give each example's stated outcome at its input; for a history example of a class with an abstract value, decided against the model, and whether it contradicts only through a frame default | which reading is right; the readings' own inconsistency (Phase 2S's collision); anything where the check was bounded or unsupported (not settled: the site is `bounded` and never resolved on it) | consistent, contradicts_example, defeats_default, bounded, unsupported_query |
| Clauses (the 4B's plain-English restatement of a span whose closure ends silent) | candidates for the neighborhood, each clause citing exact words of the span and read by the deterministic reader, and their rank | a ruling, a removal or a status: a candidate only the 4B proposed is `proposed` | proposed, abstained, unattested |
| Reader (4B formula proposal) | a candidate in a proposal form, where the clauses added none that survived | a ruling, a removal or a status | proposed, abstained |
| Proposal checker | whether a proposal is admissible in the intent language and lifts | meaning | admitted, syntax, undeclared_call, unsupported_form, unlifted, type_mismatch |
| Restatement renderer (a deterministic renderer of a unit's obligations) | the unit's obligations in plain English, each with its clause, under a fixed glossary | whether they are right: it decides nothing and has no codes | none |
| GSE reader | the structure it recovers from a span (such as a conditional); when it produces signed obligations, candidates for the neighborhood, proposal kind (Phase 2L: it stays as a proposal source; the reviewer's cross-check use is retired) | sign, until it produces signed obligations; a ruling, a removal or a status | structured, unread, partial |
| Independent reviewer | whether a formula proposal matches its span, and whether an abstention is one | behaviour | confirmed, dissent, abstained |
| Confirmer (one fresh call per decided unit, the whole brief in view; an audit) | whether the restatement says what the whole brief says; each dissent is of a class and carries checked quotes and is a doubt: the site's complete reading loses its standing and its ring is widened | any status: it confirms nothing and removes nothing; behaviour; intent beyond the brief | confirmed, abstained, unattested, addition, omission, contradiction, decided_but_open, open_but_decided |
| Closure (premises of every source above, over a site's neighborhood; no model) | for each site its survivors with the cause of every removal and the weakest support of each, and one of four endings | which survivor is intended, beyond what the premises said | resolved, ask, certified_none, abstain, silent, proposed_only, bounded |
| Solver | consequences of confirmed premises | intent | entailed, refuted, undetermined, inconsistent, out_of_scope, bounded, unsupported_query |
| Operator generator | rival meanings at a site | which rival is intended | generated, inapplicable, unsupported, bounded |
| Separator planner | histories where target and rival differ, or that they agree everywhere on the declared domain; σ exactly or bounded | which rival is intended | separating, agreeing, no_probe, bounded |
| Rival state | the typed state of each rival: separable, reached, observed, and which resolver settles it | which rival is intended | refuted_by_authority, open_question, observed, unreached, no_separator, equivalent, admissible, out_of_scope, bounded |
| Resolvers | whether a rival is settled, and by which resolver | which rival is intended, beyond what structure or the teacher gave | settled_by_structure, settled_by_teacher, pending_teacher, corpus_unmeasured |
| Form planner (from the contract) | the decomposition the spec implies: procedures, seams where γ = 0, role names | behaviour | independent, entangled, seam, no_structure |
| Scaffold (the derivation from the confirmed premises, the partition and the plan; no model) | the body's derived shapes and the holes the partition warrants, each with its footprint, kind and scope | which fill is right; behaviour | derived, holed, open_outcome, uncovered, no_shape |
| Writer | the fills of a scaffold's holes, each as native Python text, and its choices as labels | anything about them | replied, reply_incomplete, unavailable |
| Compiler | whether a fill is admissible in its hole (syntax, whitelist and scope, result kind, excluded realization) and the assembled def in its slot | behaviour | admitted, syntax, scope, declaration, excluded_realization, result_kind |
| Runtime observer | what this source did on this history | intent, and which rival a contradiction matches | passed, contradicted, unreached, prerequisite_failed, unavailable |
| Budget measurement (an authored performance bound) | a deterministic operation count against the bound | behaviour | within_bound, exceeds_bound, unmeasured |
| Detective/Wesker | mutation standing of the candidate against its tests, under the two-sign policy also the μ⁻ survivors, each marked with its sign | whether a distinction matters (the intent residual, Knowability §10 in `/Users/rohanvinaik/tools/Detective/docs/theory/operator_completeness/KNOWABILITY.md`); whether a negative survivor's outcome is acceptable | Detective's own codes, carried unchanged |
| Each taste bank (complexity, cohesion, overload, interface width, seam, regime, purity, γ-seam, duplication, organization, budget, language/paradigm fit, naming, lint surface) | its own vote on the candidate | anything gating behaviour | +1, 0, −1, unmeasured |
| Form controller | which move family the banks agree on, by interference | whether the move preserves behaviour | constructive, destructive, ambiguous, silent |
| Authored form (the brief states a layout or a performance bound) | a form obligation (gating, not advisory) | none | as for any obligation |
| Transition comparator | change per obligation between attempts, and the step moved on the ladder | cause, without a separating experiment | gained, preserved, lost, still_open, rung_up, same_rung, rung_down |
| Run record | what was issued and what came back, and the authority of each answer | whether the request was right | repeated_request |
| Controller | the one next move | success or failure | read, ask, construct, repair, repair_prerequisite, reconstruct, isolate, remeasure, form_move, deliver, hand_back |
| Admission | delivery of the exact bytes | none | admitted, withheld |
| Sign (a premise at an input) | the outcomes a premise allows by itself at an input, against the domain: its computed sign | intent, and the declared sign | positive, negative, silent |
| Partition (a unit at an input) | the class of the input: pinned, fenced, open, free or colliding, from the confirmed premises and the pending rivals; for a method of a class with an abstract value, of the reachable state and the arguments, with what each region rests on | which outcome is intended; which repair of a collision is intended | dof_plus, dof_minus, open, dof_zero, collision, bounded |
| Frame default (the declared interpolated default that a method changes only what its sentences say; no model) | for each method and role that no known obligation names at `after`, that the role is unchanged: interpolated, authority `frame_default`, never known | anything known, or which role the person meant to change | standing, suspended, delivered_on_defaults |

The rival states `equivalent` and `no_separator` differ in remedy. `equivalent`: the rival agrees with the target
everywhere on the declared domain; it is out. `no_separator`: no probe exists; find another probe, or hand back.
The three ladder-step codes (`rung_up`, `same_rung`, `rung_down`) are the lead's names, not Rohan's.

`admissible` (the lead's decision, 2026-12-05): a rival that only narrows the target at a settled site. Every realization of it satisfies the target, so no test can kill it and none is needed; it lies in DOF⁰ (`/Users/rohanvinaik/tools/Detective/docs/theory/NEGATIVE_SPECIFICATION.md` §4). It is reported apart from H*, never folded into L. At an open site the same rival is a question.

`repeated_request` is an identical request with nothing changed. It forces a different move (prompt 235). The
writer's reply allowance is in proportion to the size of the open slots. The remedy for
`reply_incomplete` is narrowing the slot, never unbounded doubling of the allowance (prompt 234).

The two rows added by the two-sign layer, Sign and Partition, are the lead's names (2026-12-05); `dof_plus`, `dof_minus` and `dof_zero` are
Rohan's DOF⁺, DOF⁻ and DOF⁰, and `collision` is the term of Prop 5.5.

The code table described in [BUILD_SPEC.md](BUILD_SPEC.md) carries these codes without renaming. A code that is
not in this table stops the unit that needs it, and goes to the lead.

## Communicating Determinism, as reviewer checks

From `/Users/rohanvinaik/tools/Detective/docs/theory/COMMUNICATING_DETERMINISM.md`, §9. A reviewer of any change
checks these.

1. No new bool where two states differ in remedy. A decision returns named codes, exhaustive over its state space.
2. Every declared decision has a production consumer, or a written reason naming what consumes it.
3. Every consumer distinguishes all of a decision's codes, or names the ones it collapses and why.
4. A verb exits 0 only if it names the cause of anything it could not establish.
5. Absence and emptiness never render identically, at any layer, including a document's own status vocabulary.
6. No weighted sum over non-commensurable axes. Fusion is agreement-count over ternary votes.
7. An unmeasured input votes zero, and no default value stands where a renamed field could turn into a silent
   clean verdict.
8. One derivation, N renderers. A second reading of the same facts is drift with a delay fuse.

## One example, no more

The worked example is the document store (prompt 188) in [the README](../README.md), worked through in
[SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md). It shows one operator at one site, a pair of separating
histories, and what changes when one clause of the contract changes. It is not part of the design.
