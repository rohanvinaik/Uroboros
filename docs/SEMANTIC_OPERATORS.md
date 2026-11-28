# Semantic degrees of freedom and operator policy

A degree of freedom is a difference in what a program is required to do. Two readings can preserve the same interface, types, data shape, and most observed answers. They differ when an allowed observation under the contract distinguishes them. A policy specifies which readings the machine can vary and which observations can bear on that variation. Changing the policy changes what can be claimed complete.

There are two neighborhoods. The intent neighborhood varies the meaning of a source-linked obligation. The implementation neighborhood varies realizations in Python. A program can be pinned under Detective and Wesker while realizing the wrong reading of the brief. An intent rival may encompass many Python programs. Several rewrites can realize the same reading. Each neighborhood keeps its own identities, witnesses, and conclusions. See [Specification Complexity, §§2, 2.3, 2.4 and 3.9](../../../resume/Specification_Complexity_Paper/specification_complexity_paper.md) and [the theory of the case](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md).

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

## Inventory

This inventory describes observable obligations and implemented decision channels. A token in the CODE basis does not by itself supply an executable degree of freedom.

| Distinction | How it is wired today | Boundary |
|---|---|---|
| Declarations and roles | Public names, parameter kinds and order, call wiring, argument binding, exact literals and types, and declared return shape. GSE tokens and predicates preserve typed values. Supplied interfaces fix method declarations for writer and checker. | Python equality, typed literal identity, contract equivalence, and preference are separate relations. |
| Domain and membership | Sign sets encode strict and inclusive comparisons, intervals, membership, and Boolean conditions. Guards, return rules, and refusal premises supply executable teaching points where supported. | Unread spans, unsupported domains, and absent witnesses retain their own standing. |
| Required and forbidden outcomes | Guarded consequences, required and forbidden relations, exact returns and exceptions, and exact result type. Authoring finalizes confirmed rules and eligible scaffolds. Teaching compiles both signs. | A declaration or a sampled result alone does not create a behavioral obligation. |
| Computation and operand roles | Supported arithmetic, rounding, quantifiers, indexing, bounded parsing, collection and text operations, and calls through declared premises. Least-sufficient count and lower median can project confirmed roles into a scoped writer cell. | Median's duplicate counting and rank are a bounded case. |
| Call effects and sequence | The module line can teach call-local input effects such as `after.<argument>`. Receiver builds preserve ordered literal histories and can derive a bounded witness when inserting one call changes a later expected result. A narrow inquiry derives a FIFO retry contrast. | Stored attribute fingerprints are diagnostic. Receiver complexity measures point rivals at declared call prefixes. |
| State reference | A receiver contract can bind a typed semantic value to an event boundary and refer to it in later obligations. The state reference policy varies that binding and identifies separating histories for the receiver observer. | The source authority and finite case space determine the checked meaning. The contract leaves storage and algorithm open. |
| Project composition | Declared callable and CLI behavior have separate observations. Organization can specify module count, ownership and graph constraints. A public counterexample can scope a dependency revision. | Public disagreement alone leaves the cause inside a helper open. Taste is advisory. |
| Candidate and revision equivalence | Finite whole-reply exclusion preserves correlations. Inquiry separates predictions. Destination validation reobserves retained points under current premises. Transitions retain checked gains, losses, and unavailable observations. | Text equality, source identity, behavior agreement, meaning, and evidence applicability warrant different decisions. |

The next candidates are occurrence identity versus equal payload, independence versus observable sharing across future writes, and feasibility versus selection with a specified objective and tie rule. LeaseLocker distinguishes repeated equal occurrences and requires an independent returned view. PlacementSolver distinguishes feasibility from its lexicographic selection. Each is a candidate for a separately warranted operator, potentially composed from existing primitives. This stage adds the state reference operator.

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
