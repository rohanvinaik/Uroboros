# Semantic degrees of freedom and operator policy

This is the semantic operator policy for the entire coding loop. The
[build specification](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#the-interwoven-compiler-and-writer-loop) governs the overhaul.
The production paths below describe bounded implementations. The
[build history](BUILD_HISTORY.md) preserves prior proposals and measurements.

## The thesis

The intended operations and their Python realizations are individually
computable problems inside one design loop. Candidate designs carry typed
relations over inputs, results, effects and histories, together with their
source authority and what remains open. Those relations govern a first
construction, a language of eligible variations and the questions that can
change the next design. New construction findings, measured behavior and
authorized intent decisions return to that same state within their scope.

The controller uses symbolic rules to compose relations, compute their
consequences, derive legal probes, reduce alternatives and choose the next
permitted action. The compiler's acceptance rule and the writer's issued
request derive from the same action and support. A model can propose readings,
independently review them when authorized, or write Python in open cells.
A scripted writer or a person can occupy the same construction seat.
[Uroboros thesis](THESIS.md) · [Measured evidence](BUILD_HISTORY.md#evidence-index)

### What must propagate

An operator generates a lawful variation at an applicable site. A probe
answers a scoped question and can establish reach and an observed outcome. Comparing that outcome with rival predictions can exclude
some alternatives. The applicable specification independently supplies the
judgment. A further rule can act on that judgment if it has the support needed
for its own question. No single operator owns the resulting acceptance,
admission, diagnosis or edit.

Completeness requires that a fact reach every consumer whose decision it can
change, including an applicable obligation on a history that separates no
rivals. Soundness requires that each consumer use only applicable evidence
on the named authority, observer, source, scope and legal history. Keep
positive and negative commitments, allowed plural outcomes, and named
conflicts, measurement bounds and missing observations. A failure to reach a
point can inform a reachability experiment. It leaves the behavioral verdict
open.

Composition carries the derivation, including the bindings and equalities
that let the result follow. Independent support remains in force after one
support is withdrawn. Learning uses newly checked transitions, and transfer
requires destination revalidation. Check the projection against the actual
successor request. [Build specification](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#evidence-propagation-across-the-build)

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

1. Represent the proposed or authorized obligation, its typed roles, allowed events and observations, source authority, and open choices before asking a writer to realize it. A source-linked proposal acquires standing through independent review. Explicit authored declarations have their attributed authority. A runtime result attests to an execution.
2. An operator varies one role or relation while preserving the other commitments and the observing domain. It has an applicability predicate and a canonical variant identity. Determine which observation procedures, if any, can ground the distinction on the current basis. Inapplicable, unobserved, and same prediction on the tested domain have separate standing. Equivalent predictions over a bounded family describe that family alone.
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
an applicability check and a transformation. The question policy uses supported
observation procedures to seek or recognize separators. Its receipt identifies the changed commitment and the consequences recomputed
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
| **Binding and reference** | Substitute the operand, producer, receiver, scope, or event that supplies a named role. Substitute at a named relation or at one stated use. | Unify compatible typed roles and check lexical, receiver and event scope. Preserve distinctions between same-shaped roles, such as capture time and restore time. Ground the two readings under the same legal history. A contract that restores the parent value on nested rollback can bind the read to that event while leaving the storage representation open. |
| **Domain, guard, and polarity** | Tighten or relax a boundary, move a condition to a different branch, or change the sign of an obligation. | Solve for a legal probe where the guards disagree. Check the required outcome and the forbidden consequence, including preservation on refusal when specified. Expiry at exactly `t = expiry` separates `t < expiry` from `t <= expiry`. Preserve the difference between no warrant, an explicit prohibition, and leaving the supported domain. |
| **Outcome and type** | Change return versus raise, the required type, or the allowed result relation. | Compare exact typed outcomes on the declared channel. At order size 17, the integer answer `1` and Boolean `True` differ under an exact-integer contract even though Python equality agrees. A policy can allow a particular exception while leaving a different exception or an unexecuted branch incompatible or open for its own reason. |
| **Identity, scope, and multiplicity** | Change the unit bound or counted, such as occurrence, entity, distinct payload, or qualifying group. Move a quantifier to a different domain or binding site. | Join variables under their declared keys, preserve multiplicity where appropriate, and vary equal payload on distinct occurrences to produce a separator. Two equal queue entries can both count. Two derivations of the same entity contribute one entity when the aggregation declares that unit. Explicit domain and quantifier scope determine what a missing counterexample can prove. |
| **Effects, order, and preservation** | Change the transition's target region, its pre/post binding, the dependency of a later read on a write, or the required sequence. | Compose events by joining a permitted post-state with the next pre-state. Compare a write/read continuation, keeping earlier operations alike. LeaseLocker's returned view can appear correct until a later mutation changes a subsequent read. A missing restore can be required to preserve the live state. This family needs an observer able to exercise the stated continuation. |
| **Selection and ties** | Change any-feasible, first, optimal, or a secondary tie rule while holding feasibility fixed. | Construct at least two legal choices on the same basis. Check a strict improvement witness or an equal-primary candidate with the required secondary order. A FIFO retry and lexicographic placement are instances. Feasibility, optimality, tie order, and a deliberate refusal when infeasible retain their own obligations. |
| **Composition and exposed interface** | Change compatibility of a producer/consumer contract, the owner or dependency of a guaranteed effect, or a required public layout. | Check the import, call, type, or effect relation at the interface, then propagate along declared dependencies. A helper can change without moving the public callable. A contract that demands separate owners makes that layout a checkable obligation. When the contract leaves layout open, cohesion and form can guide choice through advisory taste evidence. |

Define transformations at the granularity of a typed semantic commitment.
Changing an interval endpoint, reversing polarity and moving a guard across
outcomes vary separate commitments even when the available observations
cannot distinguish them. An identity key, a quantifier domain, a primary
objective and a secondary tie rule each have their own applicability.
Represent those commitments independently so a checked consequence can
reopen one and preserve the others.

A variation belongs to the language wherever its operator is structurally
legal at the site and its declared types, scope and applicability allow it.
Grounding and prediction are further decisions on a declared finite basis.
A permitted observation may separate the eligible variants, leave them
indistinguishable on that basis, or be unavailable. Source authority
establishes which reading is required, permitted, forbidden or open. Keep
these determinations independent of which variants are useful to try.

Operators compose across roles. An expiry relation can combine a projection
of saved state, an integer duration, an exclusive bound and preservation.
Lower those roles through shared definitions and observers. Give new
primitives, composition rules and observation modes explicit semantics and
scoped verification. An example tests their reach.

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
| Receiver guards, effects and results | `receiver_program` evaluates ordered guards and then independently evaluates an identity, assignment, store or erase effect and a return, exception or open outcome. It can return the previous or current scalar, or the corresponding keyed value, independently of the update it commits. | The factored program has one scalar register or one keyed map. An unexercised declaration remains open until applicable authority and checked behavior cover it. Public histories can still test a concrete consequence outside this state representation. |
| Named relations and finite inquiry | An authored frame can define parameterized relations, explicit variants and derivation at authorized operator sites. The shared evaluator derives allowed outcomes. The receiver planner can use grounded histories to choose a separator and the epoch reducer can route repair. The direct module line and assembled-project observer run their supported public probes. | The authority, domain and action protocol are declared. Module and project attachments plan their checks from the frame. The receiver updates its live question state after an observation. |
| Project composition | Declared callable and CLI behavior have separate observations. Organization can specify module count, ownership and graph constraints. A public counterexample can scope a dependency revision. | Public disagreement alone leaves the cause inside a helper open. Taste is advisory. |
| Candidate and revision equivalence | Finite whole-reply exclusion preserves correlations. Inquiry separates predictions. Destination validation reobserves retained points under current premises. Transitions retain checked gains, losses, and unavailable observations. | Text equality, source identity, behavior agreement, meaning, and evidence applicability warrant different decisions. |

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
The retained histories carry the reason they separate those policies. A successor can receive
the clock binding and the actual contradiction together, with the originating requirement still
inspectable.

### Wire contract

The existing `build` receiver path accepts optional `interface.state_bindings`, format `uroboros.state-bindings/1`. Prose builds can explicitly request a typed proposal and independent review in the same format. Framed input can supply attributed authored bindings. With or without bindings, the interface compiler lowers Python method proposals into compiler-owned AST slots. A checked runtime/static lookup join may restrict the slot to a single expression, without authorizing a particular semantic value. A new lookup can extend an exact checked trial; this does not record a discharged behavioral obligation.

- The object has `format` and `histories`. Each history has `id`, optional literal `construct`, `cases` (a nonempty list of maps from variable identifiers to typed JSON values), and ordered `steps`. A step has `id`, declared public `method`, argument terms in `args` and `kwargs`, 1-based `source_lines`, optional `bindings`, and optional `expect` (`{"return": TERM}` or `{"raises": NAME}`).
- A binding is `{"id": NAME, "subject": TEXT, "phase": "before" | "after", "value": TERM, "source_lines": [...]}`. Its enclosing step is the event. Arguments and expected returns can refer to previous events and the step's before bindings. After bindings are available to later steps. A binding's subject identifies its semantic role for evidence and rendering.
- The closed term language is `{"literal": JSON}`, `{"case": NAME}`, `{"ref": NAME}`, or `{"op": OP, "args": [TERM, ...]}`. Initial operations are integer `add`, `sub`, and `lt`, and lazy `if` with a Boolean condition. Return terms may mark alternatives with `{"ref": NAME, "alternatives": [NAME, ...]}`. Each variant substitutes exactly one reference at one return site. The alternative must be in scope and the same exact value type on every declared case, including inactive branches. Arguments and all other obligations stay fixed. No term executes as code.
- The pure compiler validates the wire, bounds the case space, and computes contract identity, literal target histories, witness provenance, variant predictions, and a minimum cover of the separated variants within its declared search bound. Equal predictions describe the tested cases. Unobserved or unsupported cases remain open. The point-based receiver teaching measure and this policy measure distinct neighborhoods.
- The controller records the confirmed contract before writing. It uses selected separating histories as ordinary checks. Every compiled target case remains eligible for checking even if it covers no rival. Append validated histories through the ordinary receiver compiler and observer, preserving prior examples, exact expectation identity, and stable case correspondence. The writer receives a compact relation with the same binding ID that appears in inquiry and repair. Record variant standing, source span, obligation identity, and exact observation basis. An existing literal history with a conflicting target is a contract refusal.
- Existing receiver inquiry can extend the combined basis and preserves checked obligations. A worked example and a separating history may share one execution when their calls and expectations agree and the record preserves both warrants.

### Observe a collection at a public event

An authored history can add an `event` name and a `projection` to a public
call. State-binding steps and synthesized actions use their IDs as event names
when they ground a projected check. A projection reads immediately after the
call. It can read the live result or an earlier result named by `capture`.
The event and the producing capture remain attached to the checked point.

```json
{
  "method": "view",
  "args": [],
  "event": "view after edit",
  "projection": {
    "relation": "same_identity",
    "target": {"root": "return", "path": [0]},
    "other": {"root": "handle", "handle": "earlier_view", "path": [0]}
  },
  "expect": {"projected": true}
}
```

| Relation | Public reading |
|---|---|
| `member` with `item` | Exact typed membership in a sequence, set or mapping keys. |
| `order` | The items of a sequence or keys of a mapping in iteration order. |
| `precedes` with `first` and `second` | Whether the first item precedes the second in a sequence or mapping key order. Duplicate operands can leave the order unresolved. |
| `state` | The exact bounded JSON value at the endpoint. Mapping state uses key/value equality. |
| `same_identity` with `other` | Whether two endpoints designate the same live built-in collection. |
| `aliases` with `targets` | The equivalence partition of the listed endpoints, numbered by first occurrence in the listed order. |

Paths use exact integer sequence indices or string dictionary keys. A missing
path, unsupported type or exhausted observation bound produces an unavailable
measurement with its reason. A synthesized terminal projection needs an output
in the finite relational role domain. A list-valued order or alias partition
can serve as an earlier judged observation in that same history.

Two checked histories can constrain a successor when an inserted no-effect
producer leaves the declared observer reading equal but the histories require
different outcomes. The reducer requires exact public prefixes, runtime
dispatch and a source-verified direct observer field. The comparison covers
the declared component and its checked capture endpoints. Other state
dependencies stay open.

## Build specification

The [owning build specification](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#the-interwoven-compiler-and-writer-loop) sets the cross-route requirements.
This inventory identifies implemented components and production consumers.

| Implemented owner | Responsibility and production consumer |
|---|---|
| `semantics/relational_contract.py` and `relational_eval.py` | Validate typed finite contracts and evaluate definitions, predicates and queries with explicit bounds and standing. |
| `semantics/semantic_operators.py` | Generate typed changes at declared sites and identify unsupported, inapplicable or bounded variants. |
| `harness/semantic_contract.py` and `semantic_synthesis.py` | Bind authority and public scope, and ground declared action dependencies to legal finite receiver probes. |
| `harness/receiver_semantic_authoring.py` | Validate source-linked proposals for explicit and ordinary prose entry points. Record independent confirmation or a scoped refusal. |
| `harness/receiver_keyed.py` and `receiver_progress.py` | Bind supported keyed clauses, compose public histories, and identify reached obligations on the exact observation basis. The first request consumes the grounded relations. A checked successor consumes the relevant row and allowed edit scope. |
| `harness/semantic_questions.py` and `semantic_epoch.py` | Compare permissible outcomes, use attested source observations to reduce the relevant alternatives, and record the warranted next action under the applicable basis. |
| `harness/receiver_semantic.py` and `interface_build.py` | Lower selected receiver probes to real public histories. Bind each observed point to its exact source and history, apply the checked transition and send the scoped consequence into construction. |
| `harness/receiver_phase_repair.py` | Move one plain scalar read across the mutation already present in a measured method. Check the same reached public prefix and preserve the retained source's completed prefixes. |
| `harness/semantic_public.py`, `line.py`, and `module_project.py` | Lower supported checks into the direct module line and observe the assembled project callable. Revalidate observations when restoring a checked project delivery. |
| `scripts/semantic_arc.py` and `record_run.py` | Preserve grounding, planned question, observation and subsequent action in verified version 3 run records. |

The [case specification](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#build-specification)
defines what the initial construction and successor repair must communicate.
The [engineering contract](PROFESSIONAL_CODING.md) defines change verification.

V6 uses Python definitions to propose open method suites. Offered headers
pass the compiler's declaration checks before the compiler grafts their
canonical body ASTs into its layout. Scope, imports and checked rejected
realizations are decided at construction. Runtime observations still decide
selection. A partial syntax or declaration refusal can preserve independently
admitted siblings and open the unresolved methods on the same source and
basis. The v3 outcome binds that narrower request to the raw refused reply.
V5 records retain their typed statement grammar and inline normalization
receipts.

An ordinary opening can reuse the natural public message on the unchanged
starter. The rendering receipt attests the actual payload and its observer
basis. Available scoped authority, checked exclusions and construction
permissions still govern which AST slots open. After an exact no-op or an
observed rejection, a reached checked relation can supply a focused
display of the allowed edit and equivalent public prefixes. The rejected
source's outcome remains a statement about that candidate. Replay derives
the display from prior replies and observations and verifies the request that
was actually issued.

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

## Shared wire and interfaces

- A `semantic.contract/1` document has exactly `format, id, roles, definitions, obligations`.
  `roles` maps identifiers to `{"sort": STRING, "domain": [TYPED_LITERAL, ...]}`. Sort names
  are nominal. `int`, `bool`, `str`, and `null` require their exact built-in value types.
  The built-in `receiver_outcome` sort has a domain of complete channel objects, with one
  key per object. It accepts `{"return": VALUE}`, `{"projected": VALUE}`, and
  `{"raises": NAME}`. A `VALUE` is a bounded JSON literal tree of null, Booleans,
  integers, finite floats, strings, arrays and string-keyed objects. A `NAME` is an
  exact string satisfying Python's `str.isidentifier()`, representing the exception
  class name. A domain can contain members from different channels.
  Other sort names have homogeneous domains of exact scalar values and one consistent
  underlying scalar type throughout the contract. All domains are nonempty and
  deduplicated by exact typed identity. A semantic role can remain unbound at runtime
  even when its finite domain is declared.
- `definitions` maps a relation name to `{"parameters": [ROLE, ...], "body": TERM}`.
  Names in the parameter list are local at application and each has the declared role's sort.
  Arguments are substituted simultaneously with capture avoidance. Free role references in
  the definition bind the contract's roles. Definition references form a DAG.
  `obligations` is an ordered list of `{"id": STRING, "predicate": TERM, "source": STRING}`.
  Source names an authored requirement. Only Boolean terms are obligations.
- Term forms are `{"literal": TYPED_LITERAL}`, `{"ref": ROLE}`,
  `{"call": NAME, "args": [TERM, ...]}`, and `{"op": NAME, "args": [TERM, ...]}`.
  Integer operators are binary `add, sub, mul, lt, le`. Boolean operators are `not, and,
  or, implies` with arities one or two. `eq` compares exact values. Complete outcome
  objects are accepted as literals. Equality and domain membership for those objects
  compare the channel and payload recursively with exact types. Array order matters.
  Objects compare by keys and corresponding values regardless of key order. Float
  comparison distinguishes signed zero. An order projection exposes order as an array,
  and the receiver's execution identity preserves visible argument and mapping order.
  Lazy `if` takes a Boolean condition and two branches with compatible kinds. A bounded
  quantifier is `{"quantifier": "all" | "any", "binder": NAME, "body": TERM}` with optional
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
"probes": [PROBE, ...]}`. An authored frame supplies this explicit authority. The opt-in reviewed receiver route
retains author and reviewer evidence in its authoring receipt and binds the confirmed
frame through the same seat.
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
a public call. For a direct call or project it is `{"name": STRING, "args": [...],
"kwargs": {...}}`. A mode of `intent` uses no execution field. A `receiver_outcome`
output is available to receiver and intent probes. For a receiver trial, the compiler
lowers an exact singleton outcome object directly to the call step's `expect`. A scalar
expectation instead gets the step's return or projection channel. Seating validates
projected payloads where the projection fixes the result type. Membership, precedence
and identity require Booleans. Order and aliases require arrays, and alias labels
follow first occurrence order. The native observer emits a return, a projection at
the declared event, or an exception name.
The semantic comparison consumes the whole observed channel object from the applicable
public prefix. The current receiver opening seats its executable target checks
independently of the rival cover. A finite target with an applicable positive
rule ruling out other values lowers to an exact outcome or to
`{"any_of": [OUTCOME, ...]}`. If the finite evaluation enumerates
only part of the public domain, the judgment includes `domain` and reports
outside values as unavailable. An equality, disjunction of equalities or
guarded positive rule can establish a closed set on grounded bindings.
The seating receipt keeps the rules, membership signs and unresolved outcomes.
Each reached terminal and each required prefix check has its own observation.
Receiver enrollment combines all judgments on the same physical prefix before
selecting an executable history. Event names stay in the evidence. Matching
finite sets intersect, and distinct supporting clauses remain attached to their
own points. A conjunction with an open domain retains each applicable judgment,
including unavailable outcomes. An omitted argument binds to a safely readable
literal default. A named role that depends on a nonliteral default stays open.

An executable probe can separate an alternative when the target is an exact singleton
and that value is outside the rival's decided allowed outcomes. The receiver and line
adapters check whether the concrete probe applies to the actual observer. Unequal allowed
sets with incomplete or nonsingleton labels can still warrant an explicit intent probe's
membership question. An unknown output is separate from a permitted null. The planner
preserves the original probe's mode and execution descriptor.

`plan(seated, family, epoch, limits=None, *, receiver=None) -> dict` takes the ready seat, the generated family,
and an epoch containing at least `asked: [PROBE_ID, ...]`. Limits supply an optional
`probes` cap (default 32) and evaluator limits. The output has `code, basis, comparisons,
selected, coverage, residuals`. Codes use `semantic_questions:ready`, `open`, `bounded`,
or `invalid`. A comparison records `probe`, `target`, `rivals` (by variant ID), and
`separates`. Values are arrays of allowed literals where known and null where undetermined.
`coverage` records `standing`, `size` (exact minimum only when established) and `chosen`
(probe IDs). Measure the remaining available plans against known separated variants and keep
the uncovered or unknown variants in the residual. `selected` is `None` or an original probe descriptor
augmented by `expected` (the exact singleton when applicable), `separates`, and `basis`.
Without a repair context, choose the probe with greatest known variant coverage,
with declaration order for ties. With checked receiver context, the plan can also carry
`behavioral_residual` for the exact source and observer. Repair-time selection ranks
applicable unmeasured questions by their remaining distinctions and records the warrant
in `receiver_question`. The plan classifies executable observation versus intent question through its
mode; a runtime experiment cannot answer an unresolved permission question. Exhaustion,
insufficient evidence, and an incompatible basis have named dispositions.

`advance(epoch, event, seated, limits) -> dict` returns `{"code", "action", "epoch", "evidence"}`.
An epoch contains `basis`, `incumbent` (null or a checked observation snapshot),
`asked` (probe IDs), and `history` (digest-chained transitions). An initial empty epoch can be
`None`. An event has exact seat `basis` and either `{"kind":"question", "plan": PLAN, ...}`
or `{"kind":"checked", "observation": SNAPSHOT, ...}`. A snapshot contains
`source` (exact source digest), `observer` (frozen measurement identity), and `rows`
(unique `{"id","standing","kind"}` plus optional `witness`). A compatible receiver
snapshot may also carry checked public points on its attested execution basis. Standing is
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

## Production paths

Framed receiver and module input can include an authored semantic frame. On
a prose brief with a supplied interface, the ordinary reader can compile
literal public outcomes and identify recognized branch commitments that still
lack a history. The compiler preserves the source spans, role binding and
required observation channels. For a two-branch ordered selection with a
stated effect and projection, the compiler substitutes exact branch members
in a checked sibling history. It tries the direct substitution first, then
one same-sort non-role argument at a time, from the checked setup in formal and
step order. It enumerates declared nullary projections lexically for each
trial, using the same projection before and after the action. It keeps at most
eight call sheets per case, eight action choices per seed and twelve steps per
sheet. The contrast changes the referenced event, not the observed call. A
substitution does not prove feasibility, observer purity, or mirror semantics.

`receiver.coverage.plan/1` lets the proposer select a compiler sheet and label
its unlocked points with cited returns, or abstain. A checked expectation is
carried only at an identical prefix. Equal proposed projection returns do not
separate; different exact sorts are outside this contrast operator. The existing
recipe assembles the finite frame and its event-reference alternative. Only a
fresh, independent confirmation of the legal domain and the action return plus
following state on that exact history authorizes the added check. The legacy
literal-case recipe still takes entire proposed histories on its separate route.
When the planner returns `plan_unavailable` for an otherwise reviewable case,
`independently_reviewed_source_linked_witness` requests a finite public history
on the closed `receiver.coverage.witness/1` wire. It preserves the planner's
basis and exact refusal, and adds no compiler-sheet provenance. The witness
must still cite the source, preserve earlier histories, join the required
outcomes on one prefix, and separate a typed contrast. Missing or unsupported
outcomes and reviewer dissent leave named residuals, not authority. Branch
completeness is relative to an explicitly enumerated domain; otherwise the
reader covers only the known pair. Predictions for runtime selection are
finite witness hypotheses, not settlements of broader intent.

`build --derive-receiver-semantics` explicitly requests a source-linked finite
frame and fresh local review. A compiler or review refusal leaves its own
hand-back. Support is bounded by the declared roles, term and action languages,
and available public observer.
[Operating syntax](CODING.md#build-an-implementation-of-a-supplied-class)

The current receiver requests use native Python. The broad and scoped
method forms identify editable bodies and retained context. An exact-site
form takes a Python expression. Version 7 decodes each form against its
canonical AST and applicable exclusions. The stored construction schema
and issued text together identify the expected submission. A compatible
overscoped reply can yield a separately compiled proposal under
`receiver_scope_projection/1`. The original scope refusal, verbatim
reply, projected Python and fresh candidate observations each keep their
own record. Replaying older witnesses uses their recorded policies and
forms. [Scope-projection evidence](../experiments/contract-variation-20261130/reports/20261202-ordinary-loop/README.md)

### Ground an ordinary receiver opening

A supplied unittest can contribute a finite public protocol before speculative
state authoring. The intake reads a bounded straight-line fixture, its constructor
and public calls, and the exact assertion text. The original test is run under
unittest and retains its own inventory and verdict. A repeated prose history
keeps its typed outcomes. Intake extends it only when a supplied test adds
information under a source-scoped method. Named exception matching can add
information to a history whose observer records only an exception name.

Native equality, inequality and truthiness use their original comparison rules.
Only asserted singleton identity can seat the corresponding typed return.
Public replay represents the legal setup and compares serializable observations
as a separate measurement. Exception-class membership remains with the native
suite where the public observer records only the name. A native failure at the
cited assertion and a failed comparison on the replayed prefix can warrant a
scoped method trial. Fresh execution decides whether to retain the edit.
An explicit integer guard can use the constructor and valid call from a
supplied protocol to select boundary trials. The cited source supplies the
exception and the covered input domain. A guard for nonpositive integers and
Booleans leaves other out-of-domain arguments open. Effects need their own
admissible reading and observation.
Version 3 checks the exact supplied bytes, request, comparison and check against
its selected source and behavior basis.

On an ordinary build, an unanswered source reading is reported in
`receiver_unmeasured` after the enrolled histories and supplied tests pass.
An explicit derivation, a contradiction between authorities, and a failed
enrolled check retain their hand-back. On a live construction the writer uses
Python method definitions, the existing scoped Python body envelope, or one
Python expression at a checked site. The compiler still owns the allowed
subtree and verifies the result against prior checked behavior. Broad Python
requests use the original general implementation instructions. New checked
evidence and applicable exclusions appear in the user message.

The keyed reader binds declaration-scoped clauses to an initially empty state,
one producer, and one or more public readers. The typed interface supplies
argument roles. The original clauses supply transition and observation authority.
The supported state tracks `str` or `int` keys and optional scalar values.
A producer can insert, refuse a repeated key with an explicit preservation
clause, keep the original value, or replace it. An optional guard can reject an
empty string or govern an integer operand. Membership, cardinality, and value
lookup are public projections of the abstract state. These laws leave the
Python representation and implementation open.

The evaluator composes successive writes and projects a terminal reader on each
history. Where a refusal has a preservation clause, the same populated prefix
can end by observing the target key, an untouched key, or the total. A return
clause alone leaves effects of that read open. A numeric guard with an exact
integer role supports a Boolean separator. A refusal with unspecified effects
supplies a terminal exception and leaves its post-state open. The rival cover
minimizes the histories that distinguish known alternatives. Required observations
are enrolled independently, including preservation observations with equal rival
predictions. Unseparated variants and source clauses outside the bounded reader
remain visible in the corresponding receipt.

The ordinary reviewed route can ground other finite relations when the original
prose has no literal evidence, and can review supported coverage gaps even when
examples are supplied. Its proposed terms and legal call protocol require
independent confirmation against the original source. The evaluator seats the
selected public cover and the independently required observations before the
baseline. Unsupported prose, open intent, and unobserved behavior have different
standing. A literal worked history supplies evidence for its exact scope.

When construction needs a writer, the applicable authority, public histories
and relations enter the first writer request. The observation reducer identifies the first reached contradiction
or a checked prerequisite on the retained source. A failing earlier check can
leave a later raw result visible without completing its prefix. The repair
warrant tells the writer which method bodies it may edit and which completed
prefixes and supplied tests the candidate must preserve. A scoped repair is a
construction experiment. Causal attribution requires a separate checked
comparison. The v3 verifier reconstructs the entering authority and history
basis from the original brief and captured observer. It reconstructs the scoped
warrant from the observed row and checks it against the actual request and its
two receipt copies. It checks delivery on the archived selected source.
[Operating decisions](OPERATING_DECISIONS.md#read-the-hand-back-and-act)

### Ask about a public history

On the applicable ordinary supplied-class route, the system can ask about
one public sequence before assigning each requirement to a method. It starts
from a lawful constructor and a supported given call prefix. It asks for
the observable result or exception at a specific call under the original
brief. If two represented readings differ at one state effect, it can ask
which effect the brief requires and derive their downstream predictions.
Follow-up reads can expose a difference in state even when the trigger
returns the same result. A different key can supply a control.

A separate call checks the proposed result on that exact sequence against
the same original brief. These calls record attributed readings. Calls to
the same model family can share a misreading. Open or disputed points remain
open, and an open earlier point cannot authorize a dependent continuation.
Confirmed points narrow compatible programs and can seat finite experiments
even when a full program remains outside the current language. Complete
reviewed authority can continue through the factored program route.

### Bind finite public clauses

Ruling, 2026-12-01. “The entire point of the refactor around the "Semantic
operators" was to make the joins clean and unambiguous.”

Pass brief, 2026-12-01. Join independently scoped obligations on their own
source authority and distinguish compatible duplicates, exact conflicts,
unresolved readings and unavailable measurements. Compile a finite comparison
catalog from source-bound roles and eligible public prefixes. Use the shared
question planner to select a separating trial and revisit the same relation family
with checked observations. Compare complete typed outcomes at their original
channels. Protect completed prefixes and independent tests, and retain open
obligations and source conflicts even when a sibling relation completes. Follow
the checked observation into the ordinary Python construction request.

The ordinary class build can ground source fragments before choosing a whole
state program. It uses exact worked calls as givens and preserves their
constructor, bindings, typed outcomes and order. It enumerates roles from
declared public calls, including calls with arguments and more than one
return sort. A supported result can refer to a named prior reading. A
separate effect can copy that value to another public slot or preserve the
slot's previous value. An observer's read-only contract supplies the control.
Preservation by the triggering operation requires its own action premise.

For ordered membership, the planner prefers histories with an authored order
observation on each side of the guard. It holds the action and typed key
fixed and finds a member whose position can distinguish the proposed ordered
effect from preservation. A producer's cited key/value role can ground the
hit value. A miss has its own outcome and history. With no suitable existing
anchor, a separating setup is a hypothesis for review. A position that
would be the same under both effect readings earns no separation. A
no-action control and a history without the inserted order read can check
the contribution of the action on the finite prefix.

An exact scoped integer guard uses the argument type and boundary with a
given valid control. It derives separate out-of-domain calls and their named
exception. A Boolean remains distinct from an integer. A guard and a later
effect compose as separate obligations. A conflict with an explicit worked
outcome keeps both source positions and prevents a delivery decision on
that disputed basis.

The current public relation review asks for the actor, meaning and exact
source citation for each disputed role. A required setup assumption is named
separately. The reviewer sees source wording and declarations. The compiler
keeps calculated outcomes and rival predictions in the trial receipt.
Review cannot enroll a binding for a different actor or citation. A checked
terminal outcome applies only to the enrolled ordered call prefix and the
observed source. A rival's fit can reach a scoped writer request. A source edit
requires fresh observation, and a result outside the family leaves the original
obligation in force.

Unsettled bindings get a bounded question in the user's terms. The reply
chooses one publicly observable consequence or leaves it open. An inferred
role and its exact source spans require fresh independent review. The review
sees the original request and concrete calls. Source authority precedes
execution. A `checked` clause receipt requires the linked prefix and named
outcome on the exact selected source. It describes that finite observation,
including the required controls. It gives no authority to infer a broader
meaning or discharge a separate fragment on the same line. The recorder
reconstructs the source binding and request, then the checked result. It
retains distinct standing for unreviewed, unsupported and unobserved clauses.
[Dated controls](BUILD_HISTORY.md#composed-finite-public-relations-2026-11-30)

### Compose factored state transitions

The bounded search can form typed alternatives from the declarations and
worked histories before asking a model to author a program. Exact outcomes
constrain the observed branches. Source requirements can introduce branches
unexercised by those histories. The ordinary role binder can also propose a
program using declared method and parameter names. A program has one scalar register with a typed initial
literal or one initially empty keyed state with typed keys and values. It uses
ordered public branches. Each branch states a predicate, an independent state
effect, and an outward return or exception. The reading cites the original
clause and requires independent review. Read and update terms distinguish the
previous and current event boundary. A refusal can have an independently
authorized effect. A Boolean return can accompany identity, assignment,
storage or erasure. The typed language supports scalar integer addition
and subtraction with admitted operands, exact identity of typed literals,
and keyed membership and size observations.

The finite evaluator composes calls and derives expected outcomes and later
state readings. Its experiment catalog preserves distinct coverage signatures
before choosing a bounded minimum cover. Typed boundaries, repeats, key
separation, and protected other-key observations supply separate goals.
One-site rivals change a guard, an effect, or a public result. A rival can be
unseparated even when the target branch ran. The receipt gives exploration
depth and budget. The direct typed search works with a nullary constructor
and two to four typed public operations with up to three typed arguments
each. Exhaustion of that search gives a bounded result. Unsupported branches,
unbound effects and methods with no grounded obligation stay open.

On a fully bound public receiver, a stub can receive one owned private state
representation. On a live class, a matching constructor assignment and a
reached public contradiction can authorize a single method trial on the
existing state. The typed editor assembles it with the declared headers.
The candidate remains an implementation hypothesis until the observer sees a
gain on an enrolled prefix and verifies preservation of completed checks,
constructor boundaries and supplied tests. The archive reconstructs the typed
trial and the checked choice from its original input and frozen observations.

### Repair a measured return phase

An expected return can match a plain stored scalar before a call while the
observed return matches that same scalar after it, or vice versa. Uroboros
checks exact typed fingerprints at both boundaries. It can try capturing a
direct field read in a fresh local before the mutation, or replacing that
exact capture with a direct read after the mutation. The typed body editor
keeps the mutation and method declaration. Callable expressions, conditional
paths, descriptors, aliased or unavailable values, and inherited storage fall
outside this bounded edit.

The measured source can be the retained source or a rejected writer
candidate with one changed method and no protected observation losses.
The compiler tries this edit on an attested semantic execution basis.
Active state-binding routes use their own repair rules.
The resulting trial receives a fresh ordinary observation. It can replace
the incumbent only after the affected prefix passes and protected observations
remain established. Read the rejected writer measurement, the
`phase_trial_NN/decision.json` warrant and fresh measurement, and
`compiled_phases` in `build.json`. The v3 record reconstructs the trial
from both source identities, the observed boundary and the exact typed edit.
It also reconstructs the enrolled prefix and terminal grounds sent in the
preceding writer request from the planner-selected public history.
See the [authored live control](BUILD_HISTORY.md#checked-return-phase-repair-2026-11-30).

### Lower a finite-domain receiver

The ordinary supplied-class build recognizes a complete `Requirements:`
register of five method headers and their laws. The registry introduces a
string variable with a finite allowed string set and intersects its set on
repeat registration. Two methods require equality and disequality between
registered variables. The projection returns sorted values that occur in
at least one globally valid assignment. The least-assignment method returns
the lexicographic minimum by sorted assignment items, or `None` for an
infeasible relation. The exact register is exercised by the
[renamed fixture](../tests/test_receiver_construction.py). Signature and
method order can vary. One quantity role must connect all five laws.

The two readouts lower to one assignment enumerator. The relation accepts the
empty assignment on an empty registry, since the conjunction over its variables
is vacuous. A registered variable with an empty domain makes the relation
infeasible. Projection then returns an empty list. The generated histories
exercise these boundaries, repeated intersection, a relational contradiction,
and projection of values beyond the winning assignment. They use the shared
finite evaluator to ground expected outcomes. The laws, grounded expectations,
exact source identities, AST cells and observed candidate are available in the
opening receipts.

All public laws in the fragment must be present and compatible with the fixed
declarations. Extra clauses, unknown-variable behavior and stated performance
requirements can leave construction open. The opening accepts compatible
stubs and preserves inert private constructor state. The executable trial uses
enumeration and earns finite receiver-history standing through the ordinary
observer, supplied tests and semantic epoch.

### Open a directed receiver

A header-scoped graph law binds the two explicit `str` operands in
`Register both start and end as nodes and add directed edge start -> end.`
A readout can specify a path of zero or more edges between registered
endpoints. The component readout can say
`Return components of mutual directed reachability, with vertices in each
component sorted and components sorted by their first vertex.` The header
fixes each operation's public type. The operand identifiers come from the
clauses and are checked against that header.

These operations compose through directed edges and registered vertices.
The finite oracle quantifies bounded path lengths on the nominated
public histories. The generated receiver walks the actual input graph.
A header-scoped minimum-edge-count law with `-1` for an unreachable or
unregistered pair is independently observable in the same register.
Its implementation remains a body cell for the writer. The opening is
adopted only on an exact comparable observation with the compiled
public checks satisfied and prior passes preserved. The next request
opens only the remaining body cell. Generated histories follow a distance
query with a further query and a settled graph observation on the same
receiver. That check can catch a correct distance that destroys state.

A repeated construction refusal can open a distinct admissible form
where the measured starter or an exact reported site warrants it.
The source, authority, observer, histories, refusal and spent wire
identities stay together. If no distinct form remains, the decision
names the blocker. A form refusal supplies no behavioral observation.
The module line records its representation recovery under
`construction_decisions`, indexed as a plan in a run record. A decision
based on comparable behavior measurements stays under `semantic_decisions`
and is indexed as a checked action.

The production receiver writer fills compiler-owned suites with Python method
definitions. The compiler checks their previously declared headers and derives
one canonical AST before using it for source identities, exact site grafting
and behavioral exclusions. A genuinely changed method outside the issued
scope is refused. A direct misplaced import can
warrant a compiler-owned module binding after the ordinary import gate
admits it. Checked failed lookups admit an exact expression replacement,
one named import or an unambiguous local assignment. Constructor refusals
and these permissions carry construction standing. Adoption still depends
on the applicable checked histories.

### Read the prose project surface

The bounded project register reads an explicit Python export, named
ownership, an exact flat module count, positive and negative import
directions, and an exact shared invalid-input and arity convention.
The translator receives those constraints before drafting, and the
assembled graph and command are checked against them. Every unsupported
normative span remains in the source reading for independent review.
A named responsibility can preserve an import obligation without
inventing a Python helper name. An explicitly undecided exit status
with two concrete outcomes yields a question before translation. Restore
recomputes those source commitments from the same brief and checks the saved
layout, command and import graph. Older checkpoints use the recomputed scope
when the source-reading field is absent.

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

The synthesizer computes the dependency closure of the observed call, rejects cycles and
unknown dependencies, and orders it topologically with declared-order ties. Ground the arguments on the finite
role assignments. Every guard on that closure must be entailed by the target contract
under the chosen binding. A refuted guard rules out that history. Open, invalid, or bounded
answers keep a named residual, and cannot authorize an experiment. Stable probe IDs include
the experiment and assignment identity. Emit ordinary receiver descriptors and let the
existing planner calculate predictions and choose separators. A generated probe's binding
and literal call arguments therefore share a derivation. The action graph supplies an
authorized public protocol and dependencies. The symbolic evaluator provides compatible
grounded histories and their expected observations.

On an eligible authored opening, a singleton expected observation can
still authorize measurement when the frame supplies no separating rival.
A lawful constructor can suffice as setup for the first public call.
If a target remains undecidable, the opening retains that observation as an
explicit residual. Existing supplied observations are checked for conflicts
before the histories are combined.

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
authority, probes and policy on the default or direct module construction route.
The prose-project command
accepts the same authored frame as `--semantic-contract FILE`. Each path binds the frame
against the confirmed declaration. Existing authoring transforms retain their own input and
authority.

An applicable executable public probe contributes its finite typed set of allowed
returns. The target judgment uses its own evaluation. Rival agreement, an
infeasible rival, or an incomplete rival leaves that check in force. A malformed
individual descriptor, unsupported binding, same-call conflict, or unknown
or infeasible target leaves independent applicable checks in force. A malformed
contract or duplicate probe identity prevents seating the catalog as a whole.
Python binding validates the
descriptor against the confirmed declaration. A role named for an argument must
agree with that argument. Other sourced bindings are authored context for the
bound call. Conjoin their allowed sets on the same call, retaining the supporting
probes. An empty intersection reports a conflict with its supports.

The module sends checks and their supporting probes through the ordinary derived
intent tests in `line`. When an authored point remains unresolved, the contract
snapshot retains the attachment basis and findings in `public_authority_pending`.

The ordinary raw and framed module paths project independently confirmed integer definitions
into the same finite relation language when their terms fit the supported fragment.
Integer arithmetic, ordered comparisons in guards and conditional expressions can
compose. The native teaching set supplies bound calls. The alternate reference and
comparison-boundary sites describe rival predictions at those calls. Unrepresented
premises retain their native checks and a named projection residual. The selected
separator runs first while every applicable enrolled return keeps its check.
For a direct comparison whose operands can be grounded at equality, the
native premise checker adjudicates that point before the planner can use
it to distinguish strict and inclusive alternatives.

Each line attempt reconstructs the enrolled tests from the executable contract.
It observes each public call on the exact rendered candidate and records typed
returns, reached exceptions and unavailable outcomes. A checked contradiction
links the exact assertion and candidate to the repair, including the rival
predictions at that point and the previous realization excluded by the compiler.
Admission requires observed passes again on its submitted source and runs its
ordinary checks.
The same per-assertion comparison checks the raw typed outcome in live runs,
admission and replay. A reached type assertion and a reached value assertion
can have different results. Replay also checks the terminal copy against its
round-local receipts.

The current construction checkpoint and archive verifier reconstruct public
repair findings from the earlier contract, exact source and test bytes, and
typed observer receipt. They compare that reconstruction with the actual next
writer request and the compiler's repeat refusal when present. The archive
retains observation evidence without running the historical Python.
The line can record checks on that snapshot. Standalone admission, taste and
placement also recognize the unresolved authority in a copied round.
The project observes the actual assembled module in the
public sandbox. An invalid argument descriptor is unsupported. A `TypeError`
raised by a callable after a valid binding is a measured outcome. Both paths
preserve the executable probe, allowed values, bindings and deciding basis.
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

The receiver observer can return an exact outer kind when the return value
cannot be encoded. That evidence can refute an expected exception or an
incompatible return kind on the reached call. Ordinary and authored plans
exclude an enrolled alternative only when the observation refutes every
outcome it predicts for the checked call. The return supplies no comparable
value, and alternatives that allow the same outer kind remain open. The
writer receives the excluded alternatives and the exact-kind evidence that
supports each exclusion. A historical record containing only the nominal
type name leaves the value comparison unavailable.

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

Coverage, reachability and construction each put a different restriction on the
next computation. A represented requirement needs a source-linked observation
that exercises it. A selected history also needs an executable prefix under the
observer's rules. A refused patch supplies a fact about the construction language
and the proposed edit site. An exact construction refusal can constrain the next
reply form even when the behavioral alternatives have received no new evidence.
For each restriction, record its basis and the operation that can resolve it.

An event-relative rank can use the first entry or the current entry of the
same object. An equal-priority history with a successful reentry separates
these roles. The public contract settles the desired binding. The source
projection licenses a candidate edit when the ranking operand and collection
effects can be located. Recheck the edit against the exact history and the
protected obligations before selecting it.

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

The construction request carries obligations that constrain the witnessed
output through intermediate roles, along with the definitions, sorts and
domains needed to read them. Each projection uses the witness's exact bindings
and checks that finite membership agrees with the seated target or changed
alternative. Parallel supports remain present when either can ground the
conclusion. Withdrawing the final support reopens the prediction while
preserving any separately checked history obligation.

Keep the planner's basis, the selected experiment and its observation, the updated
alternatives and the actual successor action in successive records. An engine that
has learned a distinction should take a different justified action in an
answer-withheld replay. Apply the same acceptance to another relation, such as which
state a nested rollback reveals. Keep independent delivery evidence and later
corpus-driven learning on their existing paths.

### Use receiver evidence to constrain the next AST request

An ordinary receiver can bind consecutive calls with authorized outcomes to
the same exact value of the declared key type. The pair supplies finite
outcome evidence for a source-linked action such as definition or queue entry.
Several state readings may permit the same pair. The coverage receipt keeps a
guard open when the source supplies no relation between the action and the
guard. A named per-key state read followed by the governed action can separate
the positive and negative branches for that key. The checked coverage names
each completed branch, the selected source and the frozen observation basis.

A matching tail return after an earlier failed expectation remains a raw
observation. Completing a checked prefix, reaching calls after a checked
constructor failure, or gaining a standalone supplied test can advance
selection. Preserve every previously completed prefix, reached constructor
boundary and standalone pass in a candidate and its proper subpatch. An opaque
unused setup return can establish successful execution. A later handle action
or value judgment still needs its own evidence. A causal claim also needs an
observed relation on the same source and observer basis. The v3 verifier
recomputes the versioned progress receipt from the native records. The outcome
contains the claim and links the next request when its typed schema, retained
source and behavior basis agree. Coverage can remeasure the same source on an
expanded basis. The resulting writer request has its own checked basis.

After a checked candidate transition, the supplied-class controller joins
source-linked authorized outcomes, checked occurrences and concrete source
proofs. A finding can have several independently sufficient sets of support.
The epoch keeps the sets still attested by the current source, observer,
authority and ordered history. When the last set expires, the conclusion and
its downstream construction requirements lose eligibility. Rejected-source
occurrences and incumbent behavior retain their separate standing.

A state collision needs two comparable public histories and one inserted
producer. The measured observer must make a source-verified direct receiver
read. The dispatched producer must have a separately corroborated no-effect
body. The comparison can use plain scalar storage or a [declared collection
component](#observe-a-collection-at-a-public-event), with exact event and
capture evidence for the latter. If comparable readings agree and the
authorized outcomes differ, the represented observer-only edit is excluded.
The issued body schema requires a changed producer and can also open its
observer. A projection gap stays open at its declared dependency.

When an issued two-body repair edits both methods and loses a protected
observer control whose prefix excludes the producer, a separate
producer-only construction can leave the observer fixed. The controller
matches the issued warrant, exact before and after source, ordered prefix,
observations and runtime dispatch. The broader construction has its own
eligibility and spent state. The narrower candidate still goes through the
ordinary checks.

A rejected candidate can establish a missing-member occurrence at an exact
receiver load. Its own runtime and source proof warrant an owning-body move.
A replacement remains eligible only where its exact slot is established on
the retained source. Compatible requirements can join across methods.
Mutually exclusive remedies keep their own scope and preconditions. The
compiler compares the assembled AST to the checked rejected realizations
whose source and basis still apply. The same exclusions in the AST plan
produce the concrete rejected Python diff and source-labelled comparison in
the issued broad, scoped, body or expression request. The writer sees the
edit it can make and which context is read-only. A widened scope or alternate
serialization leaves the whole-module AST comparison in force.

The checked request carries import remedies from the exact construction
refusal. A protected observation that became unavailable carries its own
measurement retry alongside any checked discrepancy. The request also names
changed test inventory, unmet enrolled controls and a lookup trial's
separate incumbent when those receipts apply. Replay checks an import remedy
against the original compiler refusal and retains the earlier rendering
policy for older recordings.

A scoped Python reply with extra definitions receives the ordinary whole-reply
scope refusal. A complete, uniquely parsed reply can supply a separate
candidate containing only its admitted method definitions. The compiler
checks the exact headers, closed declarations, lexical dependencies and
assembled exclusions again. It keeps the refused reply, isolated proposal and
measured source as distinct artifacts. The whole-candidate observation and
protected checks still determine selection. When safe isolation is
unavailable, an eligible retry asks for the same scope through the body map.
The archive reconstructs that changed reply form from the native refusal.

The reasoning reducer uses typed outcome compatibility before requiring a
producer edit or calling same-history requirements contradictory. Overlapping
closed alternatives stay eligible together. A result outside a sampled
domain keeps its unavailable standing. Findings sent to the writer name the
source in the checked claim. An independently applicable occurrence still
supports the finding after another occurrence is withdrawn.

An unavailable formerly protected outcome leaves preservation unproven and
warrants another measurement. In `receiver_selection_progress/2`,
`checked_losses` names the observation that defeats each protected check.
A failed constructor or reached prerequisite can defeat a dependent prefix.
An unavailable or unsupported result leaves that prefix open. A proper-subpatch
experiment requires a checked gain and a checked loss. A refused exact duplicate
of a mixed trial can reuse its earlier transition and linked repair scope on the
same basis.
The reused rows and probes retain their original measurement identities.
The v3 verifier applies the recorded policy and reconstructs the original
`receiver_selection_progress/1` evidence for archived runs.

The v3 record verifies the checked support behind a reasoning decision.
It links a successor request when the transmitted warrant, scope, slot or
required bodies and actual schema agree. For `receiver_checked_realization/1`
it also reconstructs the exclusion and source-labelled findings from the
verified predecessor. Under `receiver_complete_request/1` it regenerates
both writer messages and the complete response format. The native brief and
captured invocation inputs bind the source declaration. The exact entering
source, its observer, prior observations and checked decision supply the
request context. An opened method is listed as editable. A closed method,
including a synthesized constructor, is explicitly read-only. Earlier
records retain their original reasoning and rendering policies. The successor's question view
includes the issued request and its warrant before the reply. The earlier
event's outcome records what was checked and which remedies were eligible.
A named blocker remains when the evidence leaves the next construction open.
[Build contract](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#general-reasoning-loop-2026-11-29)

## Acceptance and limits

An exactness claim names the contract version, declared operator family,
applicable domain and observation modes. Unsupported, unmeasured and
unseparated cases remain in the residual. An answer-withheld replay can check
that an applicable observation changes the actual next action before another
writer responds. A fresh local run tests the writer's application of the
handoff. Keep those determinations and independent acceptance distinct.

Receiver acceptance varies a scoped requirement while holding declarations,
starter and worked examples fixed. A change in the authorized commitment must reach the compiled relation and
its construction consequences. When an available probe separates the
readings, trace the chosen experiment and the actual next action through
its result. Keep a legal variant with no available probe visible on its own
basis. Check compatible and
competing source facts, failed prerequisites, and withdrawal of evidence
after source, observer or authority changes. Required independent checks
keep their standing throughout. A retained shelf transition, state-relative
nested rollback, reviewed prose, an authored return-phase pair and prior
cohort grades are dated evidence.
The remaining breadth questions concern which public protocols and distinctions
need further coverage, such as identity of equal-valued occurrences and
feasibility versus ranked choice in other problem families. State which
semantics, type and scope rules a language extension adds. Verify its
consequences, including a legal variant with no currently available separator. [Evidence index](BUILD_HISTORY.md#evidence-index) · [Reach goals](ARCHITECTURE.md#reach-goals)
