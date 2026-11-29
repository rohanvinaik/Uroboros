# Semantic degrees of freedom and operator policy

A degree of freedom is a difference in what a program is required to do. Two readings can preserve the same interface, types, data shape, and most observed answers. They differ when an allowed observation under the contract distinguishes them. A policy specifies which readings the machine can vary and which observations can bear on that variation. Changing the policy changes what can be claimed complete.

There are two neighborhoods. The intent neighborhood varies the meaning of a source-linked obligation. The implementation neighborhood varies realizations in Python. A program can be pinned under Detective and Wesker while realizing the wrong reading of the brief. An intent rival may encompass many Python programs. Several rewrites can realize the same reading. Each neighborhood keeps its own identities, witnesses, and conclusions. See [Specification Complexity, §§2, 2.3, 2.4 and 3.9](../../../resume/Specification_Complexity_Paper/specification_complexity_paper.md) and [the theory of the case](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md).

## The thesis

Writing a program involves two problems. Determine the operations that would fulfill the person's
intent, then realize those operations in the target language. Each problem admits alternatives and
has an independent source of evidence. A contract can determine the least sufficient integer
sheet count before any Python exists. The resulting Python can compute that count with division,
a loop, or another valid realization. If a writer reverses the operands, the contract can identify
which role the expression must realize. If the contract instead requires the count of full sheets,
even a thoroughly pinned implementation can deliver the wrong computation.

Uroboros treats the first problem as computation over a language of behavioral commitments. The
objects are typed relations over inputs, outcomes, effects, and histories. The machine can compose
them, calculate consequences, form a rival, derive a separating experiment, and choose the next
permitted action from checked evidence. Those decisions are executable symbolic rules. A model
can propose a reading, independently review a bounded reading when authorized, or write Python for
the still-open construction. The symbolic system owns the propagation, contradiction, selection,
and repair decisions. A scripted writer or a human can occupy the same construction seat.

This is how a small model can write a program whose design it could struggle to discover all at
once. The hard work of identifying the relevant operation, preserving the compatible part of a
design, and deciding what the next attempt must settle can happen in the controller. The writer's
task is the remaining realization. The program is delivered through its ordinary checking and
admission path. The strength of the demonstration is that a checked consequence changes the next
move, even when the writer never proposed that move. The existing withheld Level 4 replay is one
bounded demonstration. [Uroboros thesis](THESIS.md) · [Checked transition replay](../experiments/stateful-build-20261127/results/checked-transition-replay.json)

## SICP and the language of intent

SICP calls the construction of an evaluator *metalinguistic abstraction*. Its account of a language
asks for primitives, means of combination, and means of abstraction. It explicitly includes
the constraint network as a language. In Uroboros the primitives include typed values, scoped
role references, conditions, and observable relations. Combination joins obligations on shared
roles, guards them, and links event histories. Abstraction names a relation with parameters so
it can be used as one object, with a defined interface, in another contract. The symbolic
contract and the Python AST therefore have different meanings and different evaluators. A JSON
object is a serialization of the contract. The operations and laws that the evaluator implements
give it meaning. [SICP §1.1](https://sicp.sourceacademy.org/chapters/1.1.html) · [Chapter 4](https://sicp.sourceacademy.org/chapters/4.html) · [§4.1.7](https://sicp.sourceacademy.org/chapters/4.1.7.html)

SICP's rational-number and pair examples define abstractions by their operations and laws. A pair
can be represented by a closure or by a native data structure. The same selector laws hold.
Its picture language shows how a composition can itself be an object of the same kind. This is
the design principle for named commitments such as remaining lifetime, ranked choice, or a
transition that preserves the parent scope. One named relation can be used by a method, a
receiver, and a project boundary. An operator can vary the commitment at its owning layer and
let the evaluator compute the downstream effects. It need not mutate every use or expected
answer individually. [SICP §§2.1.2–2.1.3](https://sicp.sourceacademy.org/chapters/2.1.3.html) · [§2.2.4](https://sicp.sourceacademy.org/chapters/2.2.4.html)

| SICP mechanism | Work it licenses in Uroboros | Boundary |
|---|---|---|
| Constraint propagation (§3.3.5) | Bind roles, derive consequences through supported directions, and retain the grounds of each derived claim. The Celsius–Fahrenheit network can work in both directions and propagates the loss of a supporting input. | The squarer exercise shows that a stated relation can have an unsupported direction. A propagation refusal leaves the corresponding question open. Multiple surviving supports in Uroboros must be considered before retracting a consequence. |
| Unification and rules (§§4.4, 4.4.2, 4.4.4.4) | Join typed patterns under a shared frame. Preserve a partial binding, such as `x = pair("b", y)` with `y` still open. Freshen binders at rule application, preserve repeated variables, and reject cyclic term substitutions. | Unification solves structural equality. Arithmetic, ordering, effects, and quantified queries need their own stated decision procedures. |
| Nondeterministic evaluation (§4.3) | Hold alternate bindings or designs, follow the justified branch, and revisit an alternative when an experiment rules out the current one. Discarding a proposal need not discard what the experiment measured. | The application's state, a hypothetical branch, and the evidence ledger are three distinct objects. Returning to an incumbent changes the branch under construction. An observation remains valid for the source and basis on which it was made. |
| Sameness and change (§3.1.3) | Generate a write followed by a read through another handle to decide whether an effect is shared. Two identically valued accounts can differ in how a withdrawal propagates. | The experiment measures behavior under permitted operations. Python heap identity is relevant only when the contract exposes it. |
| Logic interpreted procedurally (§4.4.3) | Give each supported query mode its own bounds, ordering, and result code. A grounded disproof and an interrupted search have different consequences. | Failure to deduce a proposition supplies no warrant that it is forbidden. A missing observation cannot close a negative obligation. |

[Constraint networks](https://sicp.sourceacademy.org/chapters/3.3.5.html) · [Unification](https://sicp.sourceacademy.org/chapters/4.4.2.html) · [Rule application](https://sicp.sourceacademy.org/chapters/4.4.4.html#sec4.4.4.4) · [Backtracking](https://sicp.sourceacademy.org/chapters/4.3.3.html) · [Sameness and change](https://sicp.sourceacademy.org/chapters/3.1.3.html) · [Limits of the query evaluator](https://sicp.sourceacademy.org/chapters/4.4.3.html)

These mechanisms have separate jobs. Propagation determines what given commitments entail.
Search holds open what remains possible. Inquiry selects information that can change the surviving
possibilities. The controller decides which of those operations the current state licenses.

## Specification Complexity, SSL, and TrialLedger

Fix a contract language, a declared set of safe observation contexts, and the observable channels
for each context. Let `A(C, h)` be the outcomes permitted by contract `C` at history or input `h`.
A candidate outcome can include a typed return, an exception, an effect observed by a later call,
or another explicitly exposed channel. A semantic operator changes one declared commitment,
preserves the independent premises, and recomputes its consequences. Two rival meanings differ
when there is an admissible pair `(h, o)` for which the membership of `o` in their allowed outcome
sets differs. A difference unobservable under the declared probe family stays open unless
equivalence is proved on that family or a stronger stated domain.

A contract may permit several outcomes. That is one meaning. Several candidate contracts in
the version space represent uncertainty about which meaning holds. An observed answer in their
intersection can satisfy all of them. For example, if one reading permits any feasible placement
and another requires the lexicographic minimum, repeatedly seeing the minimum settles neither
reading. An authorized answer about whether a different feasible placement is permitted
distinguishes the readings. A controlled Python experiment can establish how a candidate behaves
on that case and an applicable premise can grade it. Successful candidate behavior alone has
no authority to narrow the intent.

Specification Complexity fixes a mutation policy and asks for the minimum teaching set that
distinguishes the target from its non-equivalent rivals. The SSL paper transports this to readings
as `sigma_sem`. Here the policy generates intent rivals by typed rewrites of contracts. The
evidence basis is the set of permissible, decidable queries with authoritative labels. Query costs
and units must be explicit. A whole receiver history can be one test containing several assertions.
The minimum for the finite set of available separators, the number of live rivals, and the number
of tokens needed to realize the next repair are different quantities. A solver can record a
witnessed upper bound and a search residual when it cannot establish a minimum. The single-rival
covers used in the Exact Specification Learning paper's Wesker benchmark have their own
optimality argument. Intent histories can discharge several overlapping alternatives.
[Specification Complexity, §§2–3](../../../resume/Specification_Complexity_Paper/specification_complexity_paper.md) · [SSL, §2](../../../Projects/rohan-vinaik.github.io/papers/Core%20Documents/Semantic_Specification_Learning/01_PAPER_SKELETON.md) · [Exact Specification Learning, §§2 and 5](../../../Projects/rohan-vinaik.github.io/papers/Core%20Documents/Semantic_Specification_Learning/06_EXACT_SPECIFICATION_LEARNING.md)

SSL gives the loop its trajectory. A plausible reading supplies hypotheses and a finite
frame in which to test them. Structure can settle some consequences as soon as the frame is
seated. A new warranted observation or determination can settle another distinction. Commit
that result with its support, propagate it to the relations that depend on it, measure the
remaining separable alternatives, and choose the next question from that residual. Credit the
directly settled distinction and the additional distinctions resolved by propagation separately.
This is the distinction between direct teaching and structural amplification in the SSL
completeness equation. In a fixed finite frame with an unchanged target and accumulating valid
evidence, the version space can shrink to the intended observational class. An amended scope,
newly expressible rival, or retracted premise creates a new basis and may reopen a question.
A coding run needs its own evidence before it can claim how much amplification it obtained.
[SSL, the Semantic Completeness Equation](../../../Projects/rohan-vinaik.github.io/papers/Core%20Documents/Semantic_Specification_Learning/04_SOCRATIC_SEPARATION.md)

For a finite version space `V`, the next space contains each member of `V` that has no
warranted contradiction under the new evidence and its supported consequences. An undecided
member stays live. If the basis supports exact enumeration of the surviving observational
classes, residual entropy is the base-two logarithm of their count. A singleton is the
zero-entropy case. An empty space calls for a disagreement or exhausted-family decision.
In the run record, distinguish the number of resolved commitments, the change in this
measured entropy, and the minimum number of questions. One answer can determine several
commitments without those three quantities having the same unit.

TrialLedger already instantiates the relevant pattern. Its scoped entailment builds a formula
from applicable assertions, evaluates typed variables on an admitted basis, and returns a
determination with support and blockers. Its design session preserves plausible alternatives
as first-class objects. To distinguish two feasible alternatives it checks the exclusive-or of
their queries under a common premise floor. A changed floor makes the comparison a different
question. It prepares a revision from the identified prior result and replays the analysis
under its own authority. The example with safety and quality-of-life populations derives a
bounded overlap once both counts are bound to the same cohort. The exact joint table remains
unknown. The binding supplies new consequences in the same sense that a fact supplied to
SICP's temperature network does. A Uroboros binding can similarly fix the expiry clock for
many reads without being directly taught every result. The observer can expose a contradiction
in an implementation of that contract. The implementation's output cannot turn a hypothesis
about intent into an adopted requirement.
[TrialLedger entailment](../../TrialLedger/TrialLedger/layer2/entail.py) · [Design-session alternatives and revision](../../TrialLedger/TrialLedger/layer2/design_session.py) · [Executed overlap example](../../TrialLedger/docs/POWERFUL_QUESTIONS.md)

## Policy

1. Define a target obligation, its typed roles, allowed events and observations, and source authority before asking a writer to realize it. A source-linked proposal acquires standing through independent review. Explicit authored declarations have their attributed authority. A runtime result attests to an execution.
2. An operator varies one role or relation while preserving the other commitments and the observing domain. It has an applicability predicate, a canonical variant identity, and an observation procedure. Inapplicable, unobserved, and same prediction on the tested domain have separate standing. Equivalent predictions over a bounded family describe that family alone.
3. Keep call inputs fixed across the target and a rival prediction for each witness. A separating observation has a distinct predicted outcome on that exact history. If the brief selects a reading, its prediction can judge the Python result. If intent is open, Python can expose the difference and an authorized reading must still settle it.
4. Find a minimum cover of the separated alternatives over whole histories where exhaustive search fits the declared bounds. Keep unseparated variants, unsupported cases, and exhaustion visible. The number of dimensions, the number of passing checks, and the minimum teaching set answer distinct questions.
5. Carry the same obligation into first construction, evidence selection, repair, and the run record. A failed prerequisite may leave a later assertion unreached. A contradiction identifies the source, observation basis, and intended relation. Reuse checked evidence on the same basis or after revalidation. Give warranted elimination, candidate selection, and compact writer rendering their own consumers.

A digest identifies the exact representation and its basis. A claim of semantic equivalence still
requires a declared observing domain. Two equivalent renderings can have different digests, and one
observed history can serve both a worked example and a named semantic distinction. The record keeps
both warrants when they share an observation.

### What an operator owns

A language operation expresses a law or a relation. A **semantic operator** generates a
counterfactual change to that law. Integer subtraction expresses a relation between roles.
A binding substitution can change which event supplies its subtrahend. A polarity change can
change whether a consequent is required or forbidden. A separately confirmed specification
determines which of these readings is authoritative. Merely appearing in the operator library
gives a reading no standing.

An operator has a stable name and version, a typed pattern and scope for the site it can own,
an applicability check, a transformation, and a contract for generating or recognizing a
separator. Its receipt identifies the changed commitment and the consequences recomputed
from it. Claim identity names the normalized relation and binders; evidence identity binds
the exact theory revision, domain, observer and provenance. A consistent alpha rename or a
different serialization must never turn one commitment into several counted distinctions.
Equal predictions on a sampled set alone leave the general equivalence question open.

The scale of an operator is set by the commitment. A single substitution at a reference
occurrence changes that occurrence. A substitution at the definition of a named relation
changes all dependent uses. The policy must say which it chose. Two variations can be
correlated through a relation or a shared interface. The evaluator holds whole assignments
with their dependencies intact, so excluding one combination does not erase each component
choice everywhere.

### Operator families and their consequences

The following is the proposed reviewable basis. Each row names a semantic change, a symbolic
question, and the evidence that can inform construction or repair. Existing code supports parts
of these families; the [build record](#build-specification) defines the intended extensions.

| Family | Variations of a commitment | How the symbolic engine decides and acts |
|---|---|---|
| **Binding and reference** | Substitute the operand, producer, receiver, scope, or event that supplies a named role. Substitute at a named relation or at one stated use. | Unify compatible typed roles and check lexical, receiver and event scope. Preserve distinctions between same-shaped roles, such as capture time and restore time. Ground the two readings under the same legal history. In nested rollback, the read must use the parent's value. The writer can receive that binding without being told whether to use a stack of mappings. |
| **Domain, guard, and polarity** | Tighten or relax a boundary, move a condition to a different branch, or change the sign of an obligation. | Solve for a legal probe where the guards disagree. Check the required outcome and the forbidden consequence, including preservation on refusal when specified. Expiry at exactly `t = expiry` separates `t < expiry` from `t <= expiry`. Preserve the difference between no warrant, an explicit prohibition, and leaving the supported domain. |
| **Outcome and type** | Change return versus raise, the required type, or the allowed result relation. | Compare exact typed outcomes on the declared channel. At order size 17, the integer answer `1` and Boolean `True` differ under an exact-integer contract even though Python equality agrees. A policy can allow a particular exception while leaving a different exception or an unexecuted branch incompatible or open for its own reason. |
| **Identity, scope, and multiplicity** | Change the unit bound or counted, such as occurrence, entity, distinct payload, or qualifying group. Move a quantifier to a different domain or binding site. | Join variables under their declared keys, preserve multiplicity where appropriate, and vary equal payload on distinct occurrences to produce a separator. Two equal queue entries can both count. Two derivations of the same entity contribute one entity when the aggregation declares that unit. Explicit domain and quantifier scope determine what a missing counterexample can prove. |
| **Effects, order, and preservation** | Change the transition's target region, its pre/post binding, the dependency of a later read on a write, or the required sequence. | Compose events by joining a permitted post-state with the next pre-state. Compare a write/read continuation, keeping earlier operations alike. LeaseLocker's returned view can appear correct until a later mutation changes a subsequent read. A missing restore can be required to preserve the live state. This family needs an observer able to exercise the stated continuation. |
| **Selection and ties** | Change any-feasible, first, optimal, or a secondary tie rule while holding feasibility fixed. | Construct at least two legal choices on the same basis. Check a strict improvement witness or an equal-primary candidate with the required secondary order. A FIFO retry and lexicographic placement are instances. Feasibility, optimality, tie order, and a deliberate refusal when infeasible retain their own obligations. |
| **Composition and exposed interface** | Change compatibility of a producer/consumer contract, the owner or dependency of a guaranteed effect, or a required public layout. | Check the import, call, type, or effect relation at the interface, then propagate along declared dependencies. A helper can change without moving the public callable. A contract that demands separate owners makes that layout a checkable obligation. When the contract leaves layout open, cohesion and form can guide choice through the separate taste channel. |

Register concrete transformations at the granularity at which they can be witnessed.
Changing the comparison at an interval endpoint, reversing a requirement's polarity, and
moving a guard between outcomes are separate transformations of the domain family. Likewise,
changing the identity key and moving a quantifier need distinct applicability and witnesses.
Within selection, replacing the objective and changing a secondary tie rule have different
separating cases. This granularity lets the controller explain which commitment failed and
keep the other commitments in the next construction.

Each family admits named compositions. For example, an expiry rule can combine a projection
of saved state, an integer duration, an exclusive bound, and a preservation requirement.
The named composition belongs in the vocabulary when it can serve as a contract at several
call sites. A new primitive or observer mode earns its place when two grounded obligations
collapse under the existing forms and a permitted experiment separates them. This makes the
universe extensible without adding a separate special case for every method name or brief.

### One learning epoch in executable terms

In DocStore, suppose the confirmed requirement binds remaining lifetime to the capture event.
The symbolic evaluator can derive `remaining = original_expiry - capture_time` and
`restored_expiry = restore_time + remaining`. Replacing the capture clock in the first
relation with the restore clock is a rival meaning. It predicts the original absolute expiry
even after restoring. The evaluator can choose a read after the old expiry and before the
required new one. It can make this prediction before writing or executing the candidate.

Run the history on the current candidate. If the read reports an expired document where it
must be live, the observation contradicts an obligation on that source. If the constructor
failed, the read was unreached. If restoration later succeeds and exposes this read for the
first time, that is progress in prerequisite satisfaction and a new behavioral observation.
If a patch corrects the expiry and breaks a required earlier preservation check, hold the
incumbent and keep the checked findings on the rejected branch. A controlled subpatch can
then separate the effects of two edits. Scope any causal attribution to what that experiment
actually varied. The next writer sees the separating history and the remaining binding or
effect obligation, with the rest of the selected interface protected.

This is the mechanism by which failure becomes a step of problem-solving. The system can
derive a different construction or inquiry even with all later writer replies withheld.
Record three transitions separately: the application's observed history, the change from
incumbent to candidate or hypothetical design, and the change in what the controller knows.
Each transition has a different subject and basis. A changed observation inventory alone
cannot stand for changed behavior, and a larger pass count cannot compensate for losing a
required prerequisite. [Communicating Determinism, §§4–6 and §9](../../Detective/docs/theory/COMMUNICATING_DETERMINISM.md)

## Inventory

This inventory describes observable obligations and implemented decision channels. A token in the CODE basis does not by itself supply an executable degree of freedom.

| Distinction | How it is wired today | Boundary |
|---|---|---|
| Declarations and roles | Public names, parameter kinds and order, call wiring, argument binding, exact literals and types, and declared return shape. GSE tokens and predicates preserve typed values. Supplied interfaces fix method declarations for writer and checker. | Python equality, typed literal identity, contract equivalence, and preference are separate relations. |
| Domain and membership | Sign sets encode strict and inclusive comparisons, intervals, membership, and Boolean conditions. Guards, return rules, and refusal premises supply executable teaching points where supported. | Unread spans, unsupported domains, and absent witnesses retain their own standing. |
| Required and forbidden outcomes | Guarded consequences, required and forbidden relations, exact returns and exceptions, and exact result type. Authoring finalizes confirmed rules and eligible scaffolds. Teaching compiles both signs. | A declaration or a sampled result alone does not create a behavioral obligation. |
| Computation and operand roles | Supported arithmetic, rounding, quantifiers, indexing, bounded parsing, collection and text operations, and calls through declared premises. Least-sufficient count and lower median can project confirmed roles into a scoped writer cell. | Median's duplicate counting and rank are a bounded case. |
| Call effects and sequence | The module line can teach call-local input effects such as `after.<argument>`. Receiver builds observe ordered histories, ground a declared action graph on finite bindings and can capture a returned container for a permitted write before a later public call. A narrow inquiry derives a FIFO retry contrast. | Stored attribute fingerprints are diagnostic. A handle belongs to one history. Unsupported mutations and unavailable results remain open. |
| State reference | A receiver contract can bind a typed semantic value to an event boundary and refer to it in later obligations. The state reference policy varies that binding and identifies separating histories for the receiver observer. | The source authority and finite case space determine the checked meaning. The contract leaves storage and algorithm open. |
| Named relations and finite inquiry | An authored frame can define parameterized relations, explicit variants and derivation at authorized operator sites. The shared evaluator derives allowed outcomes. The receiver planner can use grounded histories to choose a separator and the epoch reducer can route repair. The direct module line and assembled-project observer run their supported public probes. | The authority, domain and action protocol are declared. Module and project attachments plan their checks from the frame. The receiver updates its live question state after an observation. |
| Project composition | Declared callable and CLI behavior have separate observations. Organization can specify module count, ownership and graph constraints. A public counterexample can scope a dependency revision. | Public disagreement alone leaves the cause inside a helper open. Taste is advisory. |
| Candidate and revision equivalence | Finite whole-reply exclusion preserves correlations. Inquiry separates predictions. Destination validation reobserves retained points under current premises. Transitions retain checked gains, losses, and unavailable observations. | Text equality, source identity, behavior agreement, meaning, and evidence applicability warrant different decisions. |

The state-reference and returned-view fixtures exercise event binding and independence across a
later write. LeaseLocker still supplies a useful distinct acceptance case for occurrence identity.
PlacementSolver supplies a separate acceptance case for feasibility versus ranked selection.
Keep those tests tied to their own authorized basis and show which exact checked result changes
the next production decision.

The module line seats source-linked claims as premises and sends its writer the open implementation
cells. Tests, compiler findings, and Detective's results establish different facts about each reply.
The receiver line keeps its public declaration, checks ordered experiments, and passes the checked
contradiction back to its writer. The project line checks the public result separately from the
component layout, using the dependency graph to restrict revisions. The same rule applies to all three
paths. Evidence changes a permitted construction only where its basis licenses that change.
See [the semantic platform](SEMANTICS.md), [the architecture](ARCHITECTURE.md) and
[the project controller](PROJECT_CONTROLLER.md).

## State-relative bindings

A contract can bind the semantic value of a named part of state at an identified event. Later obligations can refer to that value. The relation identifies the event and its before or after boundary and carries source spans for the state it names. The bounded first representation grounds the value from confirmed arguments, constants, or already bound values. It describes abstract state at a witness point. The candidate's private fields and runtime outputs play no part in computing the target.

For DocStore, bind the remaining lifetime at capture and apply it to the restore clock. For TransactionalKV, bind the visible value established in an outer transaction. The read after inner rollback uses that value while the value written in the inner transaction is an eligible rival. Both use the same reference operation and leave the candidate's representation open.

In DocStore's worked histories the original expiry is 10 and restoration occurs at 20. Captures at
2 and 7 give restored expiries of 28 and 23 respectively. A read at 25 should see the first document
and miss the second. Keeping the original expiry makes both miss. Restarting the full lifetime
makes both live. Each wrong policy can agree with one supplied history, and the pair settles both.
The retained histories need the reason they separate those policies. A later writer should receive
the clock binding and the actual contradiction together, with the originating requirement still
inspectable. [DocStore brief and histories](../experiments/corpus-20261128-wave11-retest-3dfaf97/runs/05-doc-store-L4/raw/inputs/brief.txt)

### Wire contract

The existing `build` receiver path accepts optional `interface.state_bindings`, format `uroboros.state-bindings/1`. Prose builds can explicitly request a typed proposal and independent review in the same format. Framed input can supply attributed authored bindings. Existing builds without either input keep their established behavior and request format.

- The object has `format` and `histories`. Each history has `id`, optional literal `construct`, `cases` (a nonempty list of maps from variable identifiers to typed JSON values), and ordered `steps`. A step has `id`, declared public `method`, argument terms in `args` and `kwargs`, 1-based `source_lines`, optional `bindings`, and optional `expect` (`{"return": TERM}` or `{"raises": NAME}`).
- A binding is `{"id": NAME, "subject": TEXT, "phase": "before" | "after", "value": TERM, "source_lines": [...]}`. Its enclosing step is the event. Arguments and expected returns can refer to previous events and the step's before bindings. After bindings are available to later steps. A binding's subject identifies its semantic role for evidence and rendering.
- The closed term language is `{"literal": JSON}`, `{"case": NAME}`, `{"ref": NAME}`, or `{"op": OP, "args": [TERM, ...]}`. Initial operations are integer `add`, `sub`, and `lt`, and lazy `if` with a Boolean condition. Return terms may mark alternatives with `{"ref": NAME, "alternatives": [NAME, ...]}`. Each variant substitutes exactly one reference at one return site. The alternative must be in scope and the same exact value type on every declared case, including inactive branches. Arguments and all other obligations stay fixed. No term executes as code.
- The pure compiler validates the wire, bounds the case space, and computes contract identity, literal target histories, witness provenance, variant predictions, and a minimum cover of the separated variants within its declared search bound. Equal predictions describe the tested cases. Unobserved or unsupported cases remain open. The point-based receiver teaching measure and this policy measure distinct neighborhoods.
- The controller records the confirmed contract before writing. It uses selected separating histories as ordinary checks. Every compiled target case remains eligible for checking even if it covers no rival. Append validated histories through the ordinary receiver compiler and observer, preserving prior examples, exact expectation identity, and stable case correspondence. The writer receives a compact relation with the same binding ID that appears in inquiry and repair. Record variant standing, source span, obligation identity, and exact observation basis. An existing literal history with a conflicting target is a contract refusal.
- Existing receiver inquiry can extend the combined basis and preserves checked obligations. A worked example and a separating history may share one execution when their calls and expectations agree and the record preserves both warrants. A new operator earns a place when two grounded obligations collapse under the current representation and an allowed experiment separates them.

### Acceptance

- Use the same wire terms and operator in DocStore and nested transactions. Vary capture time and scope. Preserve typed equality, reject an out-of-scope or ill-typed alternative, and account for equal predictions.
- Drive the normal receiver build with an invalid historical-state realization and a corrected reply. Check the first request, the exact contradiction, the next request, and the selected source. Preserve earlier passes. Malformed or foreign evidence and model disagreement fail at their own boundaries.
- Run the focused receiver tests and repository gate. Record exact source, input and observer identities, checked behavior, gate, and residuals. Scripted or withheld replies establish controller wiring and measured behavior. A live model claim requires its own run.

## Build specification

**Pass brief.** Given confirmed module, receiver, or project intent in the supported language,
Uroboros can hold rival readings and constructions, propagate supported consequences, choose a
separating observation, and make the next scoped construction or repair decision from that
observation. An operator works on contracts with the same abstract relations even when their
methods, examples, and Python implementations differ. The public command records what the
controller computed, what Python observed, and what remains open. The code writer fills the
resulting task. The evaluator must make the same decision with model access disabled once its
inputs, implementation hypotheses, and authoritative evidence are supplied.

The initial ground is the state-reference implementation and its [architecture record](ARCHITECTURE.md#receiver-state-references).
Its finite forward compiler already creates separating histories from declared alternatives and
propagates a checked contradiction into the actual writer request. It has no general
parameterized relation definitions, shared partial-binding evaluator, dynamic semantic witness
search, or common epoch state across the three controllers. The existing point-level,
receiver, and project learning paths already supply observations and admissible decisions.
Their exact checked behavior forms the migration baseline. The work below generalizes those
producers and consumers through one evaluator and compatible adapters.

### Contract and evidence boundaries

**Canonical contract.** A proposed `semantic.contract/1` value has a contract ID and version,
scope and imported obligations, declared sorts and domains, roles, named relation definitions,
committed obligations and provenance, and allowed observation modes. A role has a stable
binder within its lexical owner. A state projection additionally binds the receiver or region,
event reference, and before/after phase. Exact data types and role identity are independent.
Capture time and restore time may have the same time sort while naming different events.
Durations and timestamps have different roles in the operations that combine them. A versioned
constructor or compatibility check must encode that distinction before any substitution.

A definition declares its formal parameters and typed body. First bodies use exact typed
equality, ordered comparisons, supported arithmetic, Boolean composition and guards, explicit
finite-domain quantification, and transition composition. A transition binds pre-state,
event/arguments, typed outcome and post-state, including explicitly preserved projections.
An observation plan refers to public calls and declared channels. It can bind an opaque handle
returned by an authorized call and use it in a later permitted action. The handle's internal
representation remains local to the observer. Imports use explicit role mappings and retain
the qualification of the imported claim. Cites, rendered labels, and display order remain
available for explanations. Scope-resolved semantic identity and the digest of the exact
supplied evidence remain available separately.

**Version space.** Each record distinguishes a reading, a proposed design, and a Python
construction. A reading is an assignment of commitments on one contract basis. A design can
make additional explicit choices while leaving public intent fixed. A construction is a typed
AST assignment or source revision with an exact identity. A candidate can be consistent with
several readings. The controller retains the dependency links between these objects and the
claims that judge them. Enumeration scope and open cells are recorded. More than one authorized
outcome under a single contract can leave the implementation a choice even after meaning is
settled.

**Supports.** An admitted fact identifies its authority and the revision to which it applies.
A derived fact references its rule, grounded role substitutions, and the exact supporting
premises. An observation references the source, observer, executable context, and typed outcome.
A contradiction adds the deciding obligation and relevant dependencies. A cached derivation
must continue to have a valid support; if one support disappears, independently supported
consequences survive. Replay re-derives or revalidates affected consequences on changed
ground. A recorded experiment on a discarded branch remains an experiment on that branch.

**Decisions.** The evaluator can determine an obligation, contradict it, or leave it open.
The receipt further distinguishes missing or unbound premises, an unsupported direction,
inconsistent premises, an unavailable observer, an unreached assertion, and a resource bound.
A complete finite search may also establish that no variant, witness, or satisfying assignment
exists within its enumerated space. These codes cannot collapse at the action boundary.
An unreached assertion changes the next step differently from an observed wrong value.
A sound subset of implications may remain useful when another query stops at a bound.

For a supported finite logical query, the evaluator can check the admitted premises with the
query and with its explicit negation. Entailment requires a feasible premise basis and a
decided absence of a countermodel. Refutation requires the corresponding absence on the
positive side. Feasible models on both sides establish an open distinction. A contradiction
in the premises or a bound that prevents a decision travels with its own code. Use cheaper
sound propagation when it settles the same question. The scheduler acts on the named
result and its warrant. Enumeration is available only under its declared bounds.

### Modules and production handoffs

The paths in the **Proposed owner** column are implementation assignments. Freeze the signatures,
codes, and dependency direction in module docstrings and executable fixtures before parallel
work. Existing named owners are the migration seams. Any extraction of an existing canonical
computation has one owner and preserves all its callers.

| Proposed owner | Frozen responsibility and interface sketch | Existing producers and consumers |
|---|---|---|
| **`semantics/relational_contract.py`** | `validate(document) -> ContractResult`, `instantiate(definition, role_map, scope) -> Instantiation`. Immutable typed terms, definitions, scope and phase checks, capture-free role mappings, semantic and exact identities, citation refs. No I/O or mutation-policy code. | Use `semantics/predicates.py` and `claims.py` where their types already express the right distinction. Confirmed input comes through existing module and receiver authoring. Treat unsupported legacy predicates as explicit residuals at the adapter. |
| **`semantics/relational_eval.py`** | `evaluate(contract, facts, query, limits) -> Determination`. Check typed structural bindings, propagate registered relations, and run the bounded finite solver where required. Return named standing, partial bindings, support DAG, residuals, and consumed bounds. Keep rule modes explicit. A worklist reevaluates affected relations when a binding, fact, or support changes. | The pure layer is shared by all controllers. Keep the applicable confirmed premise deciders in authority. This computes consequences of admitted typed commitments and facts. It does not admit candidate behavior or silently replace `harness/premises.py`. |
| **`semantics/semantic_operators.py`** | `generate(contract, policy, sites, limits) -> VariantFamily`. Typed registry for applicability and one-site change, canonical variant identity, and explicit enumerated scope. Return a named result for malformed, inapplicable, contradictory, and bounded cases. Each record carries the changed commitment and a declarative separator shape. | Migrate reference substitution from `state_bindings.compile_bindings` behind the existing version-one wire adapter. Preserve its occurrence-level meaning and witness order where promised. A named relation becomes a new explicit site when its dependent uses are wired. |
| **`harness/semantic_contract.py`** | `seat(confirmed_input, declarations, supplied_policy) -> SeatedContract`. Translate previously confirmed declarations and bindings, retain source authority, and attach candidate-reading records without promoting proposals. Reuse the same identity for construction, checked observations, and resume. | `authoring` and `contract.play` on the module line, `state_binding_authoring` and `interface_build.run` on the receiver line, and the confirmed parent in `module_project`. Existing forms remain usable throughout migration. |
| **`harness/semantic_questions.py`** | `plan(seated, family, epoch, limits) -> QuestionPlan`. Obtain admissible histories and membership queries from operator obligations. Compute predictions under the same basis, record known separations, and select the next live separator with deterministic ties. Use minimum cover where measured and bounds where needed. Emits executable plans through existing observer adapters or a typed intent hand-back when the missing authority is intent. | Reuse `learning_questions`, `receiver_specification`, and `project_design_learning` separation and cover logic. Use the existing sandbox and `state_contract` validation. Migrate `receiver_inquiry`'s FIFO rule only after parity of warrant and tested history. LeaseLocker-style writes to returned views require a checked receiver observer mode, with explicit handles and action bounds. |
| **`harness/semantic_epoch.py`** | `advance(epoch, event, seated, limits) -> EpochDecision`. The pure controller applies the support rules, revalidates relevant retained evidence, recomputes the open distinctions, and emits a named next action with cause and scope. Its receipt references the incumbent, each considered alternative, the transition, and the observation/contract basis. It contains no model call, file operation, or delivery side effect. | Compose the evidence already in `revision_evidence`, `interface_transition`, and `project_design_learning`. Use `learning` for retained observations, with destination judgment. Production routing consumes the decision through `line.execute_line`, `interface_build.run`, and `module_project.run`. |

Observer adapters stay with the existing runtime. They execute a public history, invoke allowed
tools through their ordinary entry points, and return source-bound observations. Each output
schema must identify who can measure that channel and what an unavailable measurement means.
The compiler knows syntax and structural obligations. Python knows the observed computation.
The premises own meaning within their declared scope. Detective and Wesker own the standing
of their measured implementation certificate. An optional taste receipt can guide compatible
design choices. Delivery remains with admission. The controller composes those scoped
decisions without allowing any one instrument to speak for the rest.

The production flow is **seat → instantiate and propagate → select a construction or question →
observe → judge and compare → advance**. Authoring can involve a proposal and independent
review. Initial construction carries the settled operation, dependent commitments, and open
cells. Inquiry runs while its result can still change the next move. If a premise determines
a safe construction, the existing source-to-candidate bridge can render it and submit it
through the normal gate. For other work, the writer receives only the permitted scope and
the evidence needed to fill it. The compact request and the audit record are projections of
the same checked object. The exact source, basis, and observer remain recoverable.

### Next-move rules

| Checked state or transition | Controller move |
|---|---|
| The existing commitments force a result or a structural construction | Commit the supported consequence and propagate to dependents. Submit the derived construction through the ordinary checks, or constrain the next writer's open cell. |
| Two live readings have a decidable separator under the same basis | Select an admissible question. Derive its target from admitted premises where possible. Seek the missing intent determination when the difference is one of permission and the current evidence cannot settle it. |
| A candidate executes and contradicts a settled relation | Retain the exact witness. Exclude that realization within the checked scope or reopen the affected construction. Recheck the protected obligations before replacing the incumbent. |
| A mixed edit resolves some obligations and breaks others | Keep the incumbent and use the checked findings to scope a separating construction experiment. A proper subpatch can become the new incumbent if it exhibits the gain and preserves the required basis. |
| A prerequisite failed, or a change makes a previously unreached observation possible | Distinguish blocked observations from contradictions. Repair the prerequisite when needed. On a newly runnable candidate, consume the newly valid evidence and recompute the residual. |
| An actual observation is unavailable or the query is unsupported or bounded | Retain the named limitation. Choose an alternative admissible observer or narrower question when one can decide the issue. Hand back an open requirement if the actionable family is exhausted. |
| Source, premises, configuration, or observer basis changed | Make a new comparison basis and revalidate affected supports and observations. Preserve the old receipt as historical evidence and protect unaffected conclusions with still-valid support. |

For a fixed authoritative basis, checked exclusions narrow the live family. A greater raw pass
count never overrules a protected obligation. A binding or proof can affect several methods or
modules through the declared dependency graph. Any cross-project reuse proposes a relation or
question under a role mapping, with a fresh applicable authority and observation before it
can exclude an implementation. The current corpus and retained-rule layers can record that
experience. The later structural strategy learner has a separate build and consumes those
records after this loop can produce them reliably. [Reusable distinctions and run records](LEARNING_LAYER.md)

### Build order, work ownership, and gates

1. **Freeze the baseline and the seams.** Record the repository and compatible Detective/Wesker
   identities, the installed public commands, and the existing scripted and withheld artifacts.
   Map the production callers before changing a symbol, including the module, receiver, and
   project variants. Freeze a tiny canonical contract, the per-layer API and codes, and one
   exact expected receipt for each decision boundary. Save the replay inputs before changes.
   The acceptance fixtures must supply their own intent and hide later writer replies and
   grader answers from the controller.
2. **Build and pin the pure language.** Implement the canonical contract and evaluator.
   Use simple typed equality/unification, bounded arithmetic modes, guarded finite-domain
   reasoning, and ordered transition composition. Test partial binding, fresh scope on
   repeated rule application, type and clock-role separation, cycles, conflicting premises,
   repeated evidence, loss of the last support, and a supported consequence with an
   independent surviving justification. Check entailment and absence under explicit complete
   finite bounds. Gate the pure change with its documentation.
3. **Compile and exercise the operator families.** Start with the existing receiver substitution
   lifted through the adapter. Prove fixture parity at occurrence scope. Add named-relation
   scope and show a single changed clock propagating to multiple reads. Add each remaining
   family with separately stated applicability, variant identity, witnessing rule and two-sign
   tests. Bound composed variants and report unseparated, proven equivalent, unsupported and
   unmeasured cases. Check legal plural outcomes and the any-feasible versus optimum case.
   Reuse the cover solver. Where the family is finite and complete, verify the result against
   independent exhaustive enumeration on small fixtures.
4. **Make questions and revisions executable on the receiver path.** Feed the same checked
   operator object into the first request, the question planner, the sandbox and the next
   actual construction request. Reuse the receiver's existing coverage and transition gates.
   Replay DocStore and nested transactions with later answers withheld, then add LeaseLocker
   and a second task with an independent mutable view. Check that an output-handle witness
   can distinguish shared from independent state. Exercise an initially broken constructor,
   a mixed repair with a protected earlier obligation, and FIFO retry without a scheduler-specific
   operator. Record the exact action and its basis, including when no question has a warrant.
5. **Connect the ordinary module and project controllers.** Drive the postcard operand-role
   repair through `build` and `line` with the answer withheld. Drive a multi-module brief
   where an observed public disagreement reopens a helper, preserves placement and public
   signature, and changes the next action on the retained parent contract. Verify that a
   supported consequence crosses declared interfaces, stops at unsupported ones, and is
   revalidated on checkpoint restore with inference disabled. Port legacy producers only
   after their checked behavior and named refusals agree on the baseline fixtures.
6. **Check the production claim.** Require the public-entry-point runs, focused lint and type
   checks, and `scripts/ci_local.sh` on the exact tree for each reviewable change. Verify
   compatible prior inputs and adversarial cases, including malformed claims, omitted
   supports, wrong revisions, unknowns, and exhausted bounds. Preserve full receipts
   for source and observable identities, candidate transitions, classified effects,
   selected actions, actual writer requests, and any limits. A subsequent live 4B comparison
   uses independently checked fresh examples and an unchanged control. Its question is
   whether propagation leads to a useful different move and preserves intended behavior.
   Record resource cost separately from that behavior verdict.

After interface freeze, the contract/evaluator, operator families, and question planner can
be built by API workers on their assigned modules with conformance fixtures. The operator
and question lanes share frozen types; they cannot privately change the common wire format.
The epoch reducer can be developed against supplied producer receipts. Integrate one
production path at a time while independent sub-agents check callers, authority invariants,
and withheld replays. Keep the theory and assessed build boundaries in this record.
Follow the [professional coding and performance engineering discipline](../../../Projects/rohan-vinaik.github.io/papers/Core%20Documents/LLM_WORKFLOW/PROFESSIONAL_CODING_PERFORMANCE_ENGINEERING.md)
and the repository's exact-tree gate. Update the architecture's execution status when a stage
actually passes. A green compiler test, a passing generated program, a scripted replay, and
an autonomous live build each establish a different claim.

### Completion boundary

A complete operator universe names the contract language version, declared role and
effect domains, covered generators and composition bounds, and the observation modes.
For each applicable operator in that scope, the build can generate the governed alternatives,
test their observable distinction or state the reason it remains open, and feed the result
into a production decision. Finite exactness is a statement about this declared family.
Unknown, unexpressible, and unmeasured cases survive as residuals. A new covered distinction
changes the policy version and invalidates unsupported reuse of older completeness claims.

Completion of the semantic computer also requires the loop to make its next decision about
an unfamiliar case using those same objects and rules. A replay must show that a changed
warrant, a fork that loses a prerequisite, or a checked contradiction changes the actual
next action without a later model answer. The writer can be removed from that experiment
while the reasoning still runs. A real local writer must separately demonstrate that it
can realize the resulting tasks to the supported behavior and admission gates.

## Frozen first implementation

This is the first implemented slice of the build spec. The acceptance values for
[the lifetime experiment](../tests/fixtures/semantic_evaluator.json) and
[the permission question](../tests/fixtures/semantic_permission.json) are authored
independently of the evaluator. The first slice uses finite domains, explicit operator sites,
and explicit observation plans. It grounds predictions and can choose among those plans before
Python is written. Further automatic synthesis of histories, general proof search, and a
returned-object mutation observer extend this boundary in later stages.

The receiver uses the shared epoch from its first authorized semantic observation. The
ordinary module and multi-module project paths translate already checked point evidence into
that same transition reducer. They retain their existing premises and independent grading.
The [receiver acceptance](../tests/test_semantic_receiver.py) uses no writer result to decide
that a repair is needed. The [postcard replay](../tests/test_revision_evidence.py) and
[project replay](../tests/test_project_checked_transition.py) check the actual next request and
restore boundary through their established controllers.

### Shared wire and interfaces

- A `semantic.contract/1` document has exactly `format, id, roles, definitions, obligations`.
  `roles` maps identifiers to `{"sort": STRING, "domain": [TYPED_LITERAL, ...]}`. Sort names
  are nominal. `int`, `bool`, `str`, and `null` require their exact built-in value types.
  Other sort names have nonempty, homogeneous domains of exact scalar values and one
  consistent underlying scalar type throughout the contract. All domains
  are nonempty and deduplicated by exact typed identity. A semantic role can remain unbound
  at runtime even when its finite domain is declared.
- `definitions` maps a relation name to `{"parameters": [ROLE, ...], "body": TERM}`.
  Names in the parameter list are local at application and each has the declared role's sort.
  Arguments are substituted simultaneously with capture avoidance. Free role references in
  the definition bind the contract's roles. Definition references form a DAG.
  `obligations` is an ordered list of `{"id": STRING, "predicate": TERM, "source": STRING}`.
  Source names an authored requirement. Only Boolean terms are obligations.
- Term forms are `{"literal": TYPED_LITERAL}`, `{"ref": ROLE}`,
  `{"call": NAME, "args": [TERM, ...]}`, and `{"op": NAME, "args": [TERM, ...]}`.
  Integer operators are binary `add, sub, mul, lt, le`. Boolean operators are `not, and,
  or, implies` with arities one or two. `eq` compares exact values. Lazy `if` takes a
  Boolean condition and two branches with compatible kinds. A bounded quantifier is
  `{"quantifier": "all" | "any", "binder": NAME, "body": TERM}` with optional
  `"domain": ROLE`. Without that field the binder names the domain role. The separate
  domain field allows capture-free binder renaming while keeping the finite domain fixed.
  Branches are validated even when
  they are unreachable in a given evaluation. No term runs as Python source.
- `validate(document) -> dict` returns `{"code":"semantic_contract:ready",
  "contract": DOCUMENT, "basis": SHA256, "meaning": SHA256}` or a
  `semantic_contract:*` refusal with `detail`. Ready records are detached from inputs.
  Basis binds the exact accepted document. Meaning disregards provenance and alpha renaming
  of bound names where implemented and attested. Do not infer semantic equivalence from a hash.
  `instantiate(definition, role_map, scope) -> dict` takes the declaration above,
  a map from formal role names to argument terms, and a collection of in-scope role names.
  It returns `{"code":"semantic_contract:instantiated","term":TERM}` or named refusal.
- `evaluate(contract, facts, query, limits) -> dict` accepts a *validated* contract result,
  a list of `{"id": STRING, "basis": SHA256, "bindings": {ROLE: TYPED_LITERAL}}` from an
  admitted fact producer, an exact Boolean term, and optional nonnegative limits
  `{"assignments": INT, "steps": INT}`. Default limits are 4096 assignments and 100000
  term steps. The result contains `code, forced, support, witnesses, work`.
  Codes are `semantic_eval:entailed`, `refuted`, `open`, `inconsistent`,
  `bounded`, and `invalid` in that namespace. `forced` maps roles fixed in every
  expressly covered satisfying assignment to typed values. `support` lists fact and
  obligation IDs in a sufficient basis for the determination. Fact IDs cannot alias
  obligation IDs. The planner allocates an internal fact ID and keeps the original probe
  identity in its own receipt. `witnesses` has optional
  `positive` and `negative` role maps. A capped search can report observed witnesses
  but cannot infer universal results from the prefix. No applicable old support can be
  recovered merely by copying a receipt. Re-evaluation with the current admitted facts
  supplies retraction semantics.
- A `semantic.policy/1` has `{"format": ..., "sites": [SITE, ...]}`. A site is
  `{"id": STRING, "operator": STRING, "owner": "definition" | "obligation",
  "name": STRING, "path": [STRING | INT, ...], "alternatives": [TERM, ...]}`.
  The path starts at the selected predicate or body. `generate(contract, policy,
  sites, limits) -> dict` takes a validated result, the closed policy, optional site IDs
  (`None` means all), and an optional Uroboros `{"variants": INT}` cap (default 128).
  The result contains `code, basis, variants, residuals`. A variant contains
  `id, site, operator, contract` where `contract` is a fresh validated result.
  Use `semantic_variants:ready`, `bounded`, or `invalid` with named per-site refusals.
  A valid replacement preserves independent commitments and revalidates the new document.
  First registered operators are `substitute_reference` (same nominal sort),
  `vary_boundary` (exchange `lt` and `le` on the same arguments),
  `vary_polarity` (add or remove one `not`), `vary_quantifier` (exchange `all` and
  `any` with the same binder and body), and `replace_relation` (an explicitly authored
  alternative Boolean commitment at the same site). The last covers declared alternative
  effect or selection relations. Its receipt keeps their named distinction. It does not
  infer a reusable effect operator merely from their existence.

### Controller records

`seat(confirmed_input, declarations, supplied_policy) -> dict` takes
`{"contract": DOCUMENT, "authority": {"kind": "authored", "source": STRING},
"probes": [PROBE, ...]}`. The first policy accepts this explicit source of authority.
Legacy independently reviewed inputs keep their existing route and evidence.
`declarations` maps allowed callable names to signature text and may be empty for pure intent
queries. A ready record contains `code: "semantic_seat:ready"`, `validated`, `basis`,
`authority`, `declarations`, `probes`, `policy`. It binds the exact validated contract,
authority, allowable declarations, and probes to the resulting basis. Rebinding the
same laws with different observation contexts changes this controller basis.

A probe has `id, mode, bind, output`. Its bindings supply exact in-domain values for some
roles. `output` names an unbound role whose allowed outcomes the planner compares.
Modes `receiver`, `call`, and `project` also require a literal `execution` descriptor.
For a receiver it is `{"history": {"steps": [...]}, "point": INT}` with an optional
literal `construct` inside the history, using the existing receiver wire. The point indexes
one method return. For a direct call or project it is `{"name": STRING, "args": [...],
"kwargs": {...}}`. A mode of `intent` uses no execution field. Initial observer modes
support exact singleton return effects; unequal allowed sets with incomplete or nonsingleton
labels can still warrant an intent question. An unknown output is separate from a permitted
null. The receiver and line adapters are responsible for applicability of the concrete probe
to the actual observer. An executable probe can separate an alternative on its declared
return channel when the target is an exact singleton and that value is outside the rival's
decided allowed outcomes. A difference with overlapping allowed outcomes contributes to an
explicit intent probe's membership question. It supplies no executable cover. The planner
preserves the original probe's mode and execution descriptor.

`plan(seated, family, epoch, limits) -> dict` takes the ready seat, the generated family,
and an epoch containing at least `asked: [PROBE_ID, ...]`. Limits supply an optional
`probes` cap (default 32) and evaluator limits. The output has `code, basis, comparisons,
selected, coverage, residuals`. Codes use `semantic_questions:ready`, `open`, `bounded`,
or `invalid`. A comparison records `probe`, `target`, `rivals` (by variant ID), and
`separates`. Values are arrays of allowed literals where known and null where undetermined.
`coverage` records `standing`, `size` (exact minimum only when established) and `chosen`
(probe IDs). Measure the remaining available plans against known separated variants and keep
the uncovered or unknown variants in the residual. `selected` is `None` or an original probe descriptor
augmented by `expected` (the exact singleton when applicable), `separates`, and `basis`.
Choose the remaining plan with greatest known live variant coverage, preserving declaration
order for ties. The plan classifies executable observation versus intent question through its
mode; a runtime experiment cannot answer an unresolved permission question. Exhaustion,
insufficient evidence, and an incompatible basis have named dispositions.

`advance(epoch, event, seated, limits) -> dict` returns `{"code", "action", "epoch", "evidence"}`.
An epoch contains `basis`, `incumbent` (null or a checked observation snapshot),
`asked` (probe IDs), and `history` (signed transitions). An initial empty epoch can be
`None`. An event has exact seat `basis` and either `{"kind":"question", "plan": PLAN, ...}`
or `{"kind":"checked", "observation": SNAPSHOT, ...}`. A snapshot contains
`source` (exact source digest), `observer` (frozen measurement identity), and `rows`
(unique `{"id","standing","kind"}` plus optional `witness`). Standing is
`passed`, `contradicted`, `unreached`, or `unavailable`. Kind is `prerequisite` or
`behavior`. A `witness` is a structured observation and deciding obligation from that
measurement. Selection consumes only compatible checked observations. Action is one of
`observe`, `ask_intent`, `construct`, `repair`, `repair_prerequisite`,
`test_subpatch`, `retain_incumbent`, `inspect_observation`, `deliver`, or
`open` with the warrant for that decision. The controller compares obligations by identity.
Passing a prerequisite while exposing a formerly unreached contradiction can select a runnable
candidate and issue repair. A candidate that violates a protected prior pass stays discarded.
No epoch verdict grants a certificate or alters the normal delivery gates.

Question plans carry the seat basis and variant families carry the validated contract basis.
Epoch decisions use `semantic_epoch:ready` or a named refusal in that namespace. A question
event records a selected probe at most once. A checked event adds a transition to history.
When the snapshot changes, the epoch retains the measured gains, losses, blocked rows and
the adopted source. A changed observer identity or foreign basis cannot authorize adoption.

`advance_checked(epoch, observation, *, basis) -> dict` shares the checked transition
reducer with `advance`. This entry accepts an already attested observation from a legacy
producer. The ordinary module and project adapters establish an exact local basis from
their confirmed premises and measured source receipts before calling it. It preserves
checked evidence through the same reducer without fabricating an authored contract.
It cannot process a question event. Its action remains scoped to the supplied checked
rows, and gives no independent authority for a release.

## Completing the production paths

This stage retains the contract and epoch wire. The remaining production connections are
bounded synthesis of public histories, later actions on returned values, and the public
module and project consumers. Each uses the existing contract authority, planner, and observer
or admission instrument. Run focused checks during parallel work and run the single full
repository gate after integration and review.

### Synthesize receiver histories

An authored `interface.semantic` may add `experiments` alongside explicit `probes`.
`semantic_synthesis.synthesize(validated, experiments, limits=None)` returns
`{"code", "probes", "residuals"}` in the `semantic_synthesis` namespace. Each experiment
declares exactly `id, roles, output, actions, observe` and optional `construct`. `roles` is a
list of distinct finite contract roles to bind. `output` is an unbound role. `observe` names
the terminal public call whose return is read. An action has `id`, `requires` (action IDs)
and either `method, args`, optional `kwargs, capture`, or the handle action fields below.
An action can also have a Boolean `when` term. A public call before the observed point
can carry an authored `expect` with a literal `return` or named `raises` outcome. The
observer checks those outcomes along with the terminal result derived by the planner.
Argument terms are exact `literal` or bound `ref` leaves. `construct` is the original
literal history constructor, if needed.

Compute the dependency closure of the observed call, reject cycles and unknown dependencies,
and order it topologically with declared-order ties. Ground the arguments on the finite
role assignments. Every guard on that closure must be entailed by the target contract
under the chosen binding. A refuted guard rules out that history. Open, invalid, or bounded
answers keep a named residual, and cannot authorize an experiment. Stable probe IDs include
the experiment and assignment identity. Emit ordinary receiver descriptors and let the
existing planner calculate predictions and choose separators. A generated probe's binding
and literal call arguments therefore share a derivation. The action graph supplies an
authorized public protocol and dependencies. The symbolic evaluator provides compatible
grounded histories and their expected observations.

### Observe later writes through a returned handle

A public history call can declare an optional `capture` identifier. The existing sandbox
worker retains the raw return for that one history under the identifier. A later step can
declare `{"action":"set_item", "handle": NAME, "path": [KEY, ...], "value": JSON}`.
Only exact built-in lists and dictionaries along a nonempty bounded path participate.
List keys are exact in-range integers; dictionary keys are strings. Use the checked
receiver form `method: "@set_item", args: [handle, path, value], kwargs: {}` internally.
It is a test action, with no callable candidate declaration. A capture cannot be overwritten
or read before its producer. Missing or unsupported handles and inaccessible paths leave
a named observation unavailable and stop the dependent history. Never call candidate
methods or attributes to execute the mutation. Flush handles between histories. A later
ordinary read observes the consequence of the permitted write. The expected outcome comes
from the contract. Constructor, call, handle action, and measured behavioral contradiction
remain distinct.

### Use authored semantic contracts on the public module and project paths

The framed module brief can provide a top-level `semantic` frame containing the contract,
authority, probes and policy with `build --design-budget 0`. The prose-project command
accepts the same authored frame as `--semantic-contract FILE`. Each path binds the frame
against the confirmed declaration. Existing authoring transforms retain their own input and
authority.

An executable public probe yields a supported exact expected return, derived before grading.
The module binds the probe to its declared callable, materializes it as an ordinary derived
check beside the original obligations, and passes through `line` and admission. The project
runs its public probe on the actual assembled module via the established sandboxed public
observer. Keep scoped refusals for unsupported calls and open intent. Both paths preserve
the selected probe, input and expected outcome and the exact basis used to derive them.
Retain or reobserve all original required behavior. The project checkpoints record the exact
authored frame and checked probe results. On restore rebuild and revalidate the receipts
under their original authority without inference. A changed frame or unavailable or altered
observation cannot establish delivery.

### Derive alternatives at an authorized operator site

A policy site can use `"alternatives": "derive"` in place of a list. The site still declares
its owner, term path, and operator. The reference operator enumerates other in-scope roles
of the same nominal sort in stable lexical order. Boundary and quantifier operators generate
their defined counterpart. Polarity wraps the Boolean term or removes its outer negation.
An arbitrary `replace_relation` still requires explicit alternatives. Every generated term
goes through the same typed site and whole-contract validation, identity, and bound used
for an authored alternative. Derivation of rivals grants no authority to change intent.

### Acceptance for these connections

- Synthesized histories for DocStore must produce the authored early and late capture
  contrast without any concrete input histories supplied to semantic inquiry. The
  same-source control does not have to answer the new demand. Confirm which route the
  actual controller takes before supplying another writer reply.
- An independent and a shared returned view should agree on the first read. Measure
  a write through the captured result and a subsequent public read. The selected
  observation must distinguish them under the same authority and route repair of the
  contradicted source. Reject an unbound handle, unsafe action, and foreign provenance.
- For module and project, show a supported authored probe reaches a real check.
  Demonstrate a contradiction, a correct candidate, and an unavailable or otherwise
  unresolved probe. Restore a checked project without inference and refuse a changed
  semantic frame. Preserve the established routes when the frame is absent.

### Use checked transitions to reduce the receiver's alternatives

The target contract and the explanation of a candidate's behavior have different
subjects. Confirmed premises determine the outcomes the target permits. A runtime
observation determines what happened on one source and one public history.
Controller learning uses the second to narrow the bounded explanations of that
source's behavior. It changes the target only through a new authority decision.

For a checked observation `o` on public history `h`, let `A(r, h)` be the outcomes
that a bounded alternative `r` permits on that same history and output. A supported
exclusion requires a decided judgment that `o` is outside `A(r, h)`. Keep the exact
nominal type, source, observer, public history and contract basis in that judgment.
A permitted result leaves the alternative viable. An unavailable observation, an
open prediction or a shared result leaves the affected question open. The observed
source can behave outside the entire known family. A single survivor describes the
remaining modeled explanation under the measured basis. It does not prove that the
implementation has that design.

An SSL epoch retains both what was observed directly and the consequences that
follow from it. Excluding an alternative discharges its part of the remaining
separation problem for that source. A fact that binds a shared role can also make
new relations decidable, through the evaluator's supported modes. Record the
grounds of each consequence. Source revisions reopen source-specific predictions
unless the new source is observed or a scoped preservation proof applies. Retain a
failed candidate's checked evidence even when the construction branch is discarded.
This is the coding instance of Structural Amplification. Its marginal significance
is the still-open distinctions a fact can settle through the declared structure.
Test pass counts and writer token allowances use different units.

The question is the next operation of the semantic evaluator. A reachable observer
action can be useful while an earlier required result is contradicted. Separate
execution prerequisites, such as acquiring a live list handle, from expectations,
such as the list's contents. Within the available observations, choose a separator
of the remaining relevant alternatives. Reuse exact checked history observations
when their bindings agree, and preserve a named residual when an available history
cannot establish the relation. When a result determines a construction obligation,
send that scoped obligation and the source to edit. The writer chooses the Python
representation. For example, a return may require an outstanding loan at the call
boundary. A known loan and an unregistered key can both be absent from the current
listing. The contract separates them through prior state and the subsequent effects
of a return. Each public observation establishes only its declared projection.

Keep the planner's basis, the selected experiment and its observation, the updated
alternatives and the actual successor action in successive records. An engine that
has learned a distinction should take a different justified action in an
answer-withheld replay. Apply the same acceptance to another relation, such as which
state a nested rollback reveals. Keep independent delivery evidence and later
corpus-driven learning on their existing paths.

### Continue the acceptance plan

Use the eleven-run corpus to locate where the current representation or observer leaves a
distinction open. Keep the operator and its applicability general. Retain an answer-withheld
replay whenever a newly accepted observation is expected to change the next controller action.

| Remaining acceptance | Separating evidence and next move |
|---|---|
| Nested transaction state | Observe a read after rolling back the inner transaction. Give the committed store, outer transaction and inner transaction distinct observable values. The authorized state reference determines which value the read must reveal. Trace the scoped repair and check that outer rollback still works. |
| Lease occurrence identity | Issue two occurrences with equal public key values. An action warranted by the first must have the stated effect on that occurrence and preserve the second. Keep the occurrence binding across the history and observe the effect through the public API. |
| Feasibility and ranked choice | Give two feasible placements with different costs and at least one infeasible placement. Observe which values the contract permits when it requires feasibility and which remain when it requires an optimum. Carry the premise and the actual observed placement into the next decision. |
| Live production use | On a fresh brief, save the original contract, the chosen question, its observed answer, the actual 4B request that consumes it and the checked response. Grade the selected source independently. An offline replay can isolate the controller's effect with later replies withheld. |

Widen the evaluator or observation language only where a case locates the missing distinction.
Keep measured observer limits separate from type, compiler and writer failures. Use fresh
destinations to test whether a retained distinction or a proposed strategy changes a useful
decision. Broader project composition and the corpus-driven structural learner have separate
acceptance plans. [Reach goals](ARCHITECTURE.md#reach-goals)
