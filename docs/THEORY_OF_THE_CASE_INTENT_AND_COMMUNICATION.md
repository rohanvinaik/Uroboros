# Theory of the case for intent, implementation and repair

The [thesis](THESIS.md) states the general claim. This document preserves the
owner's framing and specifies how Uroboros first constructs code from intent
and then computes a successor from a rejected implementation. The
[build history](BUILD_HISTORY.md#evidence-index) preserves earlier variants
of the design and the runs that tested them.

## Owner's prompts

### The rejection loop and the operating procedure

> I think the certificate placement rolling it back is a core part of the thesis. Before you proceed, I think we need to get aligned on what the thesis here actually is, and what is built. It was my understanding that we HAD the capacity for the system to learn from failures by the explicit rejection certificate/reason/error, then use THAT to issue the proper code after iterative attempts?
>
> Also, the way that this is run, *precisely* how the contract of what the code is supposed to be gets handed to the model to write, and how this model writes that contrract, and GIVEN that what a person or subscription LLM is supposed to do to run the project should be properly established and written up in an AGENTS.md file. The thesis has to work, but also *how* you use it, the *literal* workflow and requirements for what need to be provided, should be spelled out cleanly and unambiguously. Take a look at my "TrialLedger" project for an example of this

### The theory behind the tool

> Good, yes, this is correct and reasonable, but this is also an instantiation of an idea, not just a little tool. Do you get the idea? It's based on my "specification complexity" and novel learning theory.
>
> Read these, then let's discuss what this is and how the core thesis behind it informs how it should be completed:

The attachments were Specification Complexity, Understanding as Constrained Resolution, and Exact Specification Learning.

### Semantic distance and the provenance of names

> Good on understanding, less on the completion metrics. You're too focused on "metrics" rather than ideas, and that makes you chase the lesser at the expense of the greater
>
> Consider the division issue. It's a rather small thing the model got wrong, no? It got the order of what gets dIvided by what wrong. The ENTIRE architecture of how it approached the problem space was *genuinely* correct, but it was just one, small semantic distinction away from being right.
>
> Consider this from the perspective of "Specification complexity" as an actual approach to engineering and information theory. Without it, yeah, the small model is toast. It's SO close to being right, SO many checks are green, it's essentially trapped in a well of local information coherence, where any change would be a major refactor away from the stable state, so the model--trained as a predictive model meant to maximize statistical measures of correct output--instead flails at edge cases then gives up or times out. That is only sensible--a mostly-correct output, guided by a neural net interpretation of intent from prose, should not try to destabilize everything arbitrarily (Hopfield had good research/math laying out when and how that happens), and doing so also *wouldn't* get it closer to the answer.  Because the actual answer IS a small change...in *semantic* complexity. If the "coherence" and "small change" elements are measured as small changes in the *semantic* model of the output, then the universe of possible fixes, the "mutant universe", if you will, of the kinds of things to try, should be quite obvious. And if the intent is spelled out clearly enough in both positive and negative specification dimensions (what the thing SHOULD do, and what it should NOT do), then the possible things to fix should be entirely obvious just from that. Enough that the *quality* of the failure (passing engineering and python syntax texts, but failing a contract) should also guide it to what KIND of change to try on the next attempt. If the failure is in a base test of behavior, then it should try rewriting basic python. If everything is fine by the basic tests and the compiler but the *certificate* is off, then the change should NOT be in how the basic code is written, but in how the *contract* is executed from a purposivistic sense.&#x20;
>
> I'm going to show you a document. It's something i've been using to teach myself how to code. I think it might make this concept a little more obvious. I've laid out the syntax of how basic problems/functions are written out in Python. You'll notice that most of the variables are *completely* silly. Things that are standard points of explicit semantic intent--something that you would actually *see* if you tried to run the actual code or test it as an actual user--all have entirely normal and obvious names. But the ones that are *not* meant to be meaningful tokens are all *silly*. Things that are simply placeholders for concepts or containers used for writing the logic of the code are given silly names. "Steve". "Jenny". Etc. Things that are written *purely* for the sake of being logical objects that are placeholders for computed values are given the most meaningless names of all--single letters
>
> It's not just done for silly fun. It is actually an argument about information theoretic hygiene from the perspective of semantic intent and specification. Things should get names that reflect their meaning. A name that ONLY exists for the purpose of a placeholder for logical operation--say, two objects that are used to write a lambda function--are literally meaningless, they ONLY are meant to represent a spatial position in a data storage container. They contain no semantic intent in and of themselves, so they should be treated as meaningless. Objects with any persistence at all ARE objects, they DO mean something, they CAN have statefulness and questions about them can be correct and *wrong* as well. So they get names. "Steve" isn't better than "Jenny"...but they are *different*, and that difference matters. It doesn't matter if you flip a or b if you are consistent. But it DOES matter if you mix up Jenny and Steve, because they exist and they have non-zero information (in the information-theoretic sense of "non-empty information above entropy")
>
> Take a look, think about it, tell me what you understand about how this relates to meaning for semantic correctness and this project overall

The attachment was the annotated Python practice sheet, words.pdf.

### Specification of intent and specification of code

> Mostly correct, but you're a little too eager to apply this to engineering. Before you start applying it to Uroboros, this needs to be framed as a core element of the information-theoretic thesis i've shown you. Take the concept of specification complexity. We use mutants for how we talk about it as it applies to a coding project. Understandable, mutation testing *is* how that concept is instantiated and made computable. But while the idea is compatible conceptually, we need to really understand what "specification" means for the *intent* of code. I use the word mutant casually there--"the universe of possible fixes, the "mutant universe", if you will..."--but the way we build this as part of an explicit engineered workflow in the actual Uroboros repo needs to be carefully considered. So, tell me, what IS the "semantic mutant" of something like the postcard issue, in general? What does it mean for code to be completely correct in the literal mutant operator universe probed by Detective/Wesker, but require a change that is NOT in contradiction to that mutant-complete status, but is a sort of *semantic* error that needs to be corrected while maintaining *mutation*-correctness? That is what can make a small coding model able to write complex code; a complex idea is split into "the operations it has to execute" and the code/math/operations required to execute those functions, each of which is a MUCH smaller task, well within the capabilities of a small model. "Find the median value in a list" is not hard to understand, and if you lay out what the exact operations need to be to do that, it's not hard to write it in correct syntax. The reason coding thus far has NOT been reliably done by small models is that the two were entangled together. The thesis here, the capacity specification complexity allows, is for both to be isolated and rendered as computable objects and solved independently, and for both to be checked against a deterministic compiler, each stage of which IS doable by even a small model.

### What to establish in the running project

> Save out these prompts i've sent and your understanding of them in a document somewhere, a "theory of the case" document (a new one with the specific scope made clear if one already exists). Then make sure you are PROPERLY looking at what we have in the project, module-by-module, with Serena or other whole-codebase tracing tools to make sure you understand what exists. Then tell me what you understand, and what would complete the remaining work to turn what we have (which DOES already contain semantic intent as a computable object--hence why the postcard code was rejected) into both (1) how the code is *initially* written by the small model, and (2) how errors in the implementation can be communicated to the model (modeled after the "communication determinism" paper in the Detective project repo, which explains how the form of communication of information is a related but *different* idea to what the complete form of that information actually is) to complete the theory properly

## Reading of the case

There are two specification problems. The first identifies the operations the intended behavior commits us to. The second identifies which implementation choices realize those operations. Each identification is relative to a declared neighborhood of alternatives and the evidence that can distinguish them. The first neighborhood contains differences such as rounding down versus choosing the least sufficient count, and changes to the role of an operand. The second can contain changes to Python arithmetic, control flow, call wiring and state. Some changes live in both neighborhoods. The neighborhoods have different authorities and stopping conditions.

A contract can establish an exact result or a set of allowed results while leaving the Python realization open. A precise implementation of a misread contract can satisfy every measured mutation obligation and still contradict the source request. Correcting authority or realization creates a new basis for checking and certification. The [Codex-assisted print shop](../experiments/assisted-print-shop/README.md) records the earlier construction and qualifications.

The annotated Python sheet separates interface terms, persistent names, local bindings and literals. A capture-free rename can preserve a binding. Exchanging two roles can change behavior even when the names are single letters. A record key can be part of a private schema shared across methods. The useful representation keeps identities, roles and the provenance of a commitment independently of surface spelling. That is how a small semantic repair can preserve the rest of a coherent construction.

Intent and realization are independently representable and subject to their own checks. Interpret the owner's earlier wording about solving them independently in that sense. A proposed design and its Python realization participate in the same changing state of supported operations, observations and residuals from first reading through the last successor. Run candidate Python through an independent observer. Exact checking is bounded by the represented obligations and the instruments' capabilities. Open intent belongs to the person or an authorized independent review. Typed findings, runtime observations and mutant distinctions each supply their own kind of evidence.

The handoff is itself an information channel. Detective's *Communicating Determinism* distinguishes the fact established, a complete audit rendering and the message that lets a reader take the proper next action. Different remedies require different emitted signs. A model-facing projection can omit detail with no bearing on its choice while retaining the exact warrant and a path back to the complete record. The rule applies to what the first writer is asked to construct and to what a later writer learns from rejection.

### How scoped determinations compose

The owner's clarification on 2026-11-27: “Things decide what they can decide, and they only decide their little part, they don't get to decide "success" or "fail".” A formal contract can determine behavior before any implementation exists. Explicit result types can change what the same value-level relations allow. Preserve the independent grounds for the value and the type, along with the representation choices still open. See [Exact result type](#exact-result-type).

Specification Complexity identifies a target relative to the alternatives a mutation policy and faithful observations can distinguish. SSL makes the analogous demand on readings of intent. A constraint resolves a distinction when it separates live rivals within the declared frame. An attractive explanation can motivate a question while that explanation remains open. In particular the monotone growth of a distinguishing test set for a fixed neighborhood gives no ordering of successive edits to a program.

Detective's CLI is the model for composing these judgments. Python establishes the observed outcome, the confirmed premises judge it within their domain, Detective names its measured standing, and admission records placement. A deterministic consumer derives the next permitted action from those scoped findings. No component needs authority over the truth of all the others. Different remedies must remain distinguishable in the emitted sign. An action can be determinate while a proposed cause remains unresolved. The next invocation supplies evidence about the action's consequence.

The ternary distinctions have subjects. SSL tracks a prediction as confirmed, contradicted or standing. Detective's optional advisory lenses express support, silence or warranted opposition to a suggestion. Clean and unmeasured inputs can both supply zero support and still require distinct evidence records. Advisory concurrence can warrant a design suggestion. A behavioral contradiction requires its own deciding premise. See [source documents](#source-documents).

## Build specification

### Pass brief

A person supplies the intended behavior and any external constraints, such as
signatures, return types, module ownership and how state is exposed. An operator
can supply declarations or an authored form. A supported autonomous route can
propose a frame and obtain an independent review. The specification must
establish what is fixed, what the writer can vary and how checked results will
distinguish those choices. The output bears the exact evidence for its standing.

The current receiver authoring interface accepts Python method definitions
or scoped Python bodies and keeps the expression wire for an exact-site
edit. The compiler owns headers, layout and canonical AST. Only the first
construction and statement-grammar notes below describe retired writer
forms. Their recorded contracts remain available for replay.

#### Historical receiver construction, 2026-11-30

The early pass used compact role-typed AST cells. It parsed bounded
expression and statement leaves in their own roles and represented nested
suites as explicit children. It kept declarations and enclosing layout in
the compiler and lowered through the canonical AST and ordinary checks.
Replay preserves exact source, observer basis, headers, exclusions and
archived wire identities. The live Python surface still uses the applicable
import and exact-site construction checks.

#### Receiver evidence and selection, 2026-11-30

Join a stated repeated-key guard to exact same-receiver public histories at the
declared key type. Two action outcomes can be compatible with several guards.
Require a source-linked relation between the stated action and guard to seat
that finite evidence, or two checked branches with a declared per-key state read
to separate the guard itself. Any remaining ambiguity carries its original
source and the compatible outcomes. Track the effect on per-key state as a
separate obligation.

Compare gains and losses across all completed authored prefixes, standalone
test verdicts, and reached constructor boundaries. Apply preservation to the
writer candidate, proper subpatch and checked delivery. A successful call with
an unused opaque result establishes execution. Value and capture claims require
their own observations. Keep later raw outcomes even when a failed earlier
expectation leaves their prefix incomplete. A separate proof or controlled
contrast supplies causal standing. Preserve the policy, exact observation basis
and checked selection in the v3 outcome. Link the successor only after checking
the issued schema, retained source and same behavior basis. Record coverage
remeasurement on its expanded basis.

#### Historical receiver statement grammar, 2026-11-30

The v5 writer filled whole Python constituents inside role-tagged cells. A
line cell held one simple statement. A compound cell held its header or
clause and separately named suites. The compiler tried supported header
spellings under the same syntactic role and accepted one canonical AST.
Ambiguous results, a foreign header and a suite embedded in a line or
header produced construction refusals. V5 assemblies used the public
histories and supplied tests for source selection.

The native v5 grammar admitted only closed statement objects in a suite.
Assignments and loops kept their targets and matching values together.
The compiler parsed each clause in its owning enclosure and located a refusal
at the exact cell. Earlier v1–v4 wire identities, including the v3 leaf-string
and v4 opcode grammars, remain available for verification and offline replay.

#### Receiver output allowance, 2026-11-30

Size the issued construction form from the declared work, its measured
receiver scope and the profile's headroom. For the same source, frozen
history and observer, and legal form, permit one larger reservation after
a backend length stop. Bound it by
twice the initial reservation and the context room. A second length stop or
unavailable room retires that form on the same basis. Continue only through a
preflighted narrower construction or return a typed blocker. Record the wire,
allowances, telemetry and disposition before decoding any successful reply.
Length and prefix reproduction carry construction standing alone.

#### Receiver Python proposal surface, 2026-11-30

Give open receiver suites a native Python proposal surface. Validate offered
method declarations against the compiler's headers, then lower their suites
to the same canonical AST cells. Keep the checked expression wire for exact
site moves. Preserve the method scope, permitted bindings and helpers, exact
checked exclusions, and ordinary observation and selection. Replay v1–v5
under their recorded wire rules. Record the new wire and budget from its
actual request. When construction can independently admit sibling proposals
on the same source and basis, retain them as construction evidence and
request the unresolved methods. Reassemble and revalidate before observing
any candidate.

#### Receiver writer communication, 2026-11-30

Use the natural opening when the unchanged starter, public contract, and
checked baseline witness already convey every decision the writer needs.
Record source, scope, construction and rendering identities outside the
prompt. If an additional premise, exclusion, or permission changes the
construction, carry it in the request. After a checked no-op or rejected
trial, communicate the reached discrepancy and the protected evidence in the
warranted edit scope. Show editable code and read-only context by their actual
roles. Bind the rendering to the exact source, history, observation and
issued request, and preserve historical receipt verification.

#### Supplied receiver assertions, 2026-11-30

When prose gives no runnable receiver history, read eligible supplied unittest
methods before asking a model to infer a private state program. When a history
already exists and source clauses are open, retain only added information from
supplied predicates on the scoped protocol. Preserve the fixture, exact public
call order, source spans and native predicate semantics.
Constructor and setup calls may establish a runnable sequence without
asserting an exact outcome. Attribute a stronger typed expectation separately.
Keep the original test verdict and inventory as independent obligations. A
supplied clause and a public replay that agree about a reached contradiction
can open a scoped method trial. Source-bound effects and guards require
independent support.
Replay from the original test bytes, and leave unrepresented requirements
open beside the measured candidate.

#### Relative receiver run records, 2026-11-30

Record the canonical artifact root when an ordinary receiver build starts.
Verify checked relations from that root and the archived source and observer
digests, including after a bundle moves. For an earlier relative build,
bind the absolute root through its captured invocation or the observed
starter in the inventoried baseline. A selected path alone supplies no root
authority. Keep the historical absolute layout available.

#### Ordinary receiver admission, 2026-12-01

Use the original natural Python writer handoff and retain checked AST scope.
An ordinary build can deliver its finite checked source history and supplied tests.
Report unresolved optional source readings alongside that result with their own
standing. A conflict, required observation, failed enrolled check or explicit
request to derive a contract retains its force.

#### Broad Python patch assembly, 2026-12-01

Pass ordered method definitions to the existing interface compiler. It keeps
legal lexical definitions and class member order, discards inert module and
class string expressions, and checks headers, imports and dispatch writes.
Effectful statements outside method bodies still refuse. The assembled AST
must satisfy the same exclusions and candidate checks. Recorded earlier
layouts verify with their issued policy.

At an authored opening, a checked prefix failure may direct the first edit
when it blocks an unobserved probe. If a judged history already reached the
same terminal operation and recorded a contradiction, that evidence remains
in the opening alongside the prefix failure.

#### Instructions for broad Python requests, 2026-12-01

Use the original Python writer instructions whenever the entire method patch
is open. Put additional checked evidence and checked exclusions in the
user message. Verify the issued system instructions and the evidence-bearing
request under their recorded rendering policy.

### The interwoven compiler and writer loop

This pass specifies the overhaul required by the [2026-12-02 owner
ruling](DESIGN_RECORD.md#owner-ruling-the-compilers-enforcement-and-the-writers-request-2026-12-02).
It governs construction from the first request through repair, restore and
admission. The following production notes and dated mechanisms describe the
implementation at the time recorded. A working case establishes only its
recorded route, authority, domain and observation.

**One derivation for each decision.** Compile the authorized contract and
reduce checked findings into the current decision state. Derive the legal
action, its enforcement and its projections from that state. The model's
issued request and reply schema, the compiler's actual acceptance rule, the
controller's next move, the operator's hand-back and the replayable receipt
all refer to that decision. The enforcement rule may be AST equality or
membership while the writer sees a concrete excluded construction and its
basis. Auditing can require more detail than writing. Each projection must
preserve the distinctions, prohibitions and permissions the recipient can
act on. A bounded directive can forbid retrying a known construction within
the current basis without making a claim about every possible program.

**Each authority makes its own determination.** Authorized prose, reviewed
readings and explicit answers govern intended behavior. Typed relations
compute its scoped consequences. Candidate Python, the compiler and the
observer supply construction and execution facts. Detective and Wesker
determine what their declared mutation regimes distinguish. A supported
localization can constrain a repair, while independent acceptance,
certification and placement each decide their own results. Optional taste
findings can guide choices among eligible realizations. Silence, a clean
lens and an unmeasured lens retain their own standing. Concurrence can
support a preference. Any candidate selected from that advice must preserve
behavior and satisfy the same applicable checks and gates.

**Keep the propositions and their bases.** Give the supported conclusion and
each independent ground a stable identity. Record the subject, alternatives
or allowed set, positive and negative premises, source spans and confirmer,
exact candidate and retained sources, public history or input, observer,
scope and dependencies. Record the observation separately from its judgment.
Distinguish confirmed, refuted, open intent, contradictory premises, inapplicable
variant, unsupported operation, bounded search, no distinguishing prediction,
unattempted observation, blocked prefix, unavailable or invalid measurement,
and a reached observation with no discrepancy. Keep genuinely permitted
alternatives together. A failed observer may justify a remedy for the
observer. Only a comparable observation on an applicable basis can justify
a behavioral judgment. Where remedies differ, give each state its own
machine-readable standing and preserve it in the message the recipient uses.

**Close the return path.** Record the actual issued action, its entering
decision and basis, the next invocation or receipt that consumed it, the
result, and the subsequent disposition. On the same basis, discharge only
what the new evidence warrants. On a changed source, dependency, observer,
history or authority, recompute applicability and dependent conclusions.
Withdrawing one support leaves any conclusion with a surviving applicable
ground in force. A public observation always belongs to the source it
observed. A changed basis can require reexecution, re-adjudication or both.
Attach a transferred relation or witness to a role mapping and check its
destination authority and observer before it constrains that destination.
An admitted move can expose another open or contradicted point.

#### Repair obligations on the current routes

These baseline defects and capability limits motivated the overhaul. The
[decision interface inventory](#decision-interface-inventory) records the
implemented paths, observed returns and outstanding scope.

For the prose-project pass of 2026-12-03, project design requests expose
typed-result notation in the existing prose alternative. A bounded formula
reply can express the arithmetic and conditional operations already read by
that notation. A project inquiry communicates the exact single declaration
and the observer operations offered on that move. A refusal can warrant a
narrower inquiry when one remains. The final decision carries the refusal
as evidence and offers only its own design choices. These observations
describe the submitted definition and calls. A source-grounded open choice
still requires authority from the source.

| Baseline defect or capability limit | Required behavior and decisive installed-route check |
|---|---|
| Module default dispatch. Before the pass, a framed module with a `semantic` attachment refused the default design route and required `--design-budget 0`. [Dispatch](../uroboros/harness/contract.py) · [Build](../uroboros/harness/build.py) · [Public planner](../uroboros/harness/semantic_public.py) | Seat applicable attached obligations before choosing the direct line or bounded design route. Preserve their support into each design, line check, successor and restore. Vary one attached commitment with the default CLI and with explicit zero. Inspect changed eligibility, generated checks, actual requests and final standing. Include same-call conflicting premises beside an independent check, and withdraw one of two grounds. An authored form's separate input restrictions retain their own refusal. |
| Ordinary receiver. The baseline policy could turn `review_needed` into a source-coverage hand-back before a missing consequence gets an executable, reviewed obligation. A public return can be settled while the subsequent public state remains unmeasured. [Coverage](../uroboros/harness/receiver_coverage.py) · [Build](../uroboros/harness/interface_build.py) · [Public relation](../uroboros/harness/receiver_public_relation.py) | Carry the exact source clause, return, effect and current prefix into the existing source-reading and public-history machinery. When a supported continuation can establish the subsequent state, compile and check it under its own authority and pass any reached consequence to the next action. Preserve an independently established return when the effect remains open. Use ordinary prose and hold the public interface, starter and examples fixed. Reverse one effect while keeping the return equal, then exercise a missing prerequisite and a legitimate measurement or representation limit. Verify the partial result and hand-back when the continuation cannot be checked. |
| Authored receiver. Previously, an unrelated `vary_polarity` rival at `healthy()` could steer selection away from a still-required `invariant()`. The skipped point can be recorded as `unmatched_execution` and the run can reach `checked_histories` with no residual even though the unchanged source returns false at the required invariant. [Receiver attachment](../uroboros/harness/receiver_semantic.py) · [Question selection](../uroboros/harness/semantic_questions.py) · [Build selection](../uroboros/harness/interface_build.py) | Enroll and track applicable target obligations independently of the queue of separators. Ground both from the same authority and share an execution when its exact history and observer support both claims. Exhausted rivalry leaves the invariant eligible for execution. Compare the same faulty source with and without the unrelated rival. Require the same reached contradiction and repair or explicit outstanding obligation if the instrument cannot execute it. Check acceptance, certificate qualification and the actual successor on both runs. |
| Scoped receiver request. The baseline scoped writer message could omit an enforced exact exclusion or misattribute a missing-member observation to the incumbent. The historical archive verifier could miss those defects. [Reasoning](../uroboros/harness/receiver_reasoning.py) · [Construction](../uroboros/harness/interface_build.py) · [Writer calls](../uroboros/harness/interface_calls.py) · [Communication](../uroboros/harness/receiver_communication.py) · [Verifier](../scripts/semantic_arc.py) | Derive the open slots, protected observations, exact canonical exclusion and writer projection together on every form that consumes them. Show the editable retained source and read-only context with their roles. Name the rejected source and exact forbidden realization in the actual request in a form the writer can avoid. Verify both broad and scoped requests and the exact-site projection when applicable. Tamper with the excluded AST, change only its spelling, swap the rejected and retained sources, omit a fact and change an independent support in replay. Require the verifier to distinguish each consequence, including retention when another ground survives. |
| Bespoke lowering. Existing examples demonstrate tight operation patterns, including least-sufficient count and lower median scaffolds, and narrow receiver transition pieces. [Authoring](../uroboros/harness/authoring.py) · [Writer projection](../uroboros/harness/writer_intent.py) · [Relational evaluator](../uroboros/semantics/relational_eval.py) | Lower typed roles and their scoped compositions into checks, decidable structure and remaining Python cells through the common state. Re-express the existing cases through reusable definitions where supported. Check the same roles on new names and lawful compositions that change a sign, operand, event, effect or selection rule. A bound or unsupported form has its own disposition. Keep the established Python construction surface and check that its previously supported workloads still work. |

#### Decision interface inventory

The table follows the serialized decision to the action that can use it.
Read the linked run records at the reached boundary. The closing column
specifies the observed level and where the route remains open.

| Channel | Producer and binding | Consumer, enforcement and issued action | Checked return and limit |
|---|---|---|---|
| Module intake and dispatch | `build` preserves original source and declarations. Independent framing and premise review attribute their own readings and dissent. `module_semantics` binds typed checks into the finalized contract, including applicable authored checks and unresolved authority. | `build` dispatches the same tests and premises to the bounded controller or direct line. Framing, dissent and uncovered source go to the source-authoring or operator action before construction. | The fresh framed net case reached construction, its converse stopped on positional-order dissent, and both fresh raw surcharge briefs stopped at source reading. Scripted default and zero-budget attachment checks exercise pending authority and independent supports. |
| Module construct, check and reopen | The attempt contract identifies the writer's open cells, confirmed source clauses, derived `intent_test` assertions and typed witness support. A reached Python result has its own source and point. | The writer receives the exact declaration, allowed cells and applicable assertions in the actual `calls.jsonl` payload. The compiler checks the fill. A typed contradiction carries the rejected realization and surviving supports into the repair request. Joint premise conflict routes to contract revision. | The fresh framed net source passed the bounded checks and 25 independent points. Scripted repair and source restore controls check counterfactual or missing supports. Independent acceptance and Git placement are separate. |
| Receiver source and public observations | Given histories, source-scoped finite review and authored frames supply scoped obligations. `receiver_public_targets_checked.json` binds exact histories, allowed sets, source and observer. Prospective or unconfirmed effects retain a residual. | The planner uses rivalry to choose useful questions and enrolls applicable target checks independently. Independent dissent goes to a bounded source revision or an operator hand-back. The observer checks the exact ordered prefix and keeps independent returned facts when later measurements are unavailable. | The fresh plural target refuted float `1.0` and preserved the independent slot. The two ordinary ticket variants carried dissent into source revision and stopped without a candidate. Scripted controls exercise later effects and blocked or unavailable observations. |
| Receiver construct and select | The checked retained/rejected sources, exact witness and behavior basis determine the next permitted methods or expression. Canonical exclusions apply on their own basis. | Version 7 writes native Python suites, scoped body strings or an exact expression. The decoder fixes headers and untouched context, rejects the canonical forbidden realization and can compile an independently admissible scope projection after refusing the original. The actual request carries scope, source roles and applicable evidence. | The fresh and archived-reply plural runs measured the same projected candidate and selected it with 20/20 independent observations each. Scripted broad, scoped, exact-site, and body-retry controls cover other moves and limit cases. |
| Project scope and continuation | A reviewed public declaration, authored targets and layout give the assembled check its scope. A destination owner receives only its warranted obligations. Each frozen public observation belongs to its observed source. | Translation, review and the public owner request carry applicable public authority. Localized obligations go to the unit writer, while assembly-only points stay at integration. The resumed controller verifies checkpoint evidence and applies the recorded protocol before any new action. | A scripted project measures 21, carries it into the retry expecting 20, observes 20 and checks assembly. Fresh label points stopped before the unit and assembly, then restored that unresolved disposition with zero new model calls. |
| Restore, certificate and placement | The recorder binds native inputs, policies, requests and returns. Tests, observer bindings and certificate metadata identify the subject and its scope. | Receiver replay reconstructs recorded requests using the attested wire and observation policy. Module construction restore verifies the scoped successor request and checked source receipts. Assembled project restore can reobserve delivered public behavior or retry a sealed unavailable observation. Admission and placement make their own decision on exact source, tests, gates and unresolved authority. | A fresh run, archived reply, scripted runtime and restored checkpoint each have their own warrant. Versioned replay cannot establish fresh model application. The live packet records finite checked or unresolved results without Git placement evidence. |

[Native ordinary-loop evidence](../experiments/contract-variation-20261130/reports/20261202-ordinary-loop/README.md) ·
[Module and project tests](../tests/test_module_runtime_loop.py) ·
[Receiver replay tests](../tests/test_receiver_reasoning_replay.py) ·
[Project runtime tests](../tests/test_project_runtime_loop.py)

#### Completion contract and joint validation

The owner on 2026-12-03: “Keep the working Python interface and trace ordinary
`build` from intent through the enforced move, the actual writer request and
the next decision.” Completion requires one executable loop with the following
properties. Each validation changes a deciding condition and checks the
consequence on the installed route. The controls keep the other grounds fixed.

| Required property | Decisive validation |
|---|---|
| Retain source-grounded requirements, prohibitions, permitted alternatives and open choices. Bind each to the clause, public declaration, scope and authority that warrants it. | Change one clause in ordinary prose while keeping the interface, examples and starting source fixed. Check that the derived relation and the downstream action change where the clause matters. Check all permitted outcomes, a forbidden outcome, a genuinely open question and a conflicting premise alongside an independent obligation. |
| Derive semantic alternatives wherever a typed operator applies at an authorized role. Track operator applicability, variant prediction, distinguishing evidence and applicable obligation checks independently. Compose the changed role with the unchanged relations that need it. | Exercise the same operator on different names and in a new composition. Add an unrelated rival, exhaust the question queue and use a call where all rivals agree. Require the applicable target check on each run. Record an unsupported operator, unavailable measurement and blocked history with their own dispositions. |
| Share one decision across design and construction, from the first eligible design to later revisions. Compute the remaining specification complexity relative to the live alternatives, declared domain and observation policy. Use a supported distinguishing inquiry to resolve an actionable residual. | Record the alternatives before and after a checked observation and which obligations it settles or propagates. Show a question or construction choice that changes for that reason. Report an exact minimum only on an enumerated basis with sufficient evidence. Report a supported bound or the unresolved scope otherwise. Record design, test, model and inquiry budgets separately. Exhaust a budget and verify that required checks retain their standing. |
| Preserve the scope of source authority, compiler enforcement, runtime observations, Detective and Wesker mutation findings, optional taste, and independent acceptance and admission. | Exercise different remedies for source dissent, compiler refusal, a reached behavioral contradiction and an instrument failure. Include a candidate whose measured mutation standing leaves a semantic contradiction. Preserve supported behavior when applying an optional form proposal. Record silence, unmeasured findings and any certificate qualification at their own scope. |
| Carry every applicable ground of a consequence to the consumer that can use it. Invalidate dependent standing on a changed basis and retain independent support where it still applies. | Withdraw one of two grounds, then withdraw the last. Change source, dependency, observer and history in separate controls. Check the result in the actual issued successor, restore and delivery standing. Rebind and freshly check a transferred witness or relation under the destination's own authority and observation basis before using it there. |
| Derive the enforced move and actual writer request from the same decision. Keep native Python for broad proposals, scoped method definitions or body strings, and exact expressions. Preserve declared headers, retained siblings and closed context. | Compare the issued messages and reply schema with the compiler's opening, protected commitments and exact canonical exclusion. Exercise an accepted proposal and the corresponding refusals, including the excluded AST with equivalent surface spelling. Verify that the request attributes rejected and retained sources and their observations correctly, including on a narrower retry. |
| Check the consequence of the chosen move as a comparison on the applicable basis. Select, narrow or roll back using gained, preserved, lost and unresolved obligations. | Run a mixed repair against its incumbent. If it gains a check and loses a prior commitment, use a supported separating experiment to isolate the changes. Check the original reply and any projected or partial candidate separately, then follow the actual selected source into the next decision. Include an independent point that survives the repair and a point whose verdict remains open. |
| Preserve state-relative effects, project ownership, composition and restore. Bind each receiver observation to the event, ordered public history and state it can observe. | Hold an action's immediate return equal while changing a later effect, and check that the continuation changes the decision. Revise a shared project contract so that a dependent owner reopens and unrelated evidence survives. Check the assembled public behavior, including an assembly-only obligation. Restore the same checked state with inference disabled and retry an unavailable observation on the sealed source. |
| Deliver the selected Python or assembled project with the applicable engineering, integration, independent acceptance and admission receipts. | Check the exact selected bytes with the applicable quality and behavior gates. Exercise both a qualified hand-back and successful delivery. When Git placement applies, exercise admission on a checked target and verify the placed digest and commit. Report open intent, unmet checks or an unavailable instrument at the boundary reached. |

**Reproducible evidence.** Capture each native invocation as a verified v3
bundle, including refusals and interrupted or unresolved runs. Freeze commit,
inputs, environment, model and options, family, split and comparison condition.
At each cut, replay from the blinded question available at that decision.
Score the checked consequence from the outcome and independent grader. Check
that two different futures with the same entering evidence expose the same
question. Require replay to detect modified authority, removed applicable
evidence, swapped source roles, altered exclusions or schema, and tampered
successor or observation bindings, including semantic inconsistencies after
resealing digests. Apply the versioned [run record contract](RUN_RECORD.schema.json)
and [corpus protocol](LEARNING_LAYER.md#operator-protocol-for-corpus-collection).

Each prospective receiver choice and its independent review has its own v3
cut. The question exposes the issued prompt and schema before that call's
answer. A review can use the choice already made on its entering basis. The
outcome exposes the call's native standing and response. Replay derives the
sequence from the applicable source revision protocol, including calls that
refused or failed before a wire was recorded.

**Joint signoff.** Show the chain on actual structural interventions from
ordinary `build`, including a changed source contract and a checked fault
that changes the next eligible move. Follow the original intent, decision,
compiler action, actual request, selected source, fresh observation and next
decision on the relevant module, receiver and supported project paths. Include
fresh local checked delivery with independent grading. Credit a route as
autonomous where local framing, review, design, construction and repair perform
the relevant work without an operator supplying semantic decisions. Attribute
operator framing, authored attachments and any other assistance at the actual
step it supplies. Report archived replies and scripted runs with their own
warrant. Re-run the full existing corpus under matched conditions and add
unseen variations across the affected operator, construction and remedy
families. Use paired results to locate lost capabilities and show why a change
in the tested condition changes the actual action. Report the measured scope,
uncertainties and residuals by route. A numerical target alone supplies no
signoff. Gate the change with `scripts/ci_local.sh` on the exact tree being
committed. When other work is present, verify the commit as committed in an
export. This engineering check and the joint behavioral evidence each have
their own result.

The decision interface inventory gives the current evidence and gaps. In
particular, fresh ordinary-prose construction, checked repair and independent
delivery still need to be demonstrated together across the supported paths.
Project contract revision likewise needs a fresh checked dependent reopening
and assembled result. Keep these gaps open until their joint checks are
recorded. Learning new procedures across problems remains a separate
[reach goal](ARCHITECTURE.md#learn-reusable-coding-strategies-from-checked-runs).

#### Order of implementation and acceptance

The module pass binds declaration-scoped public obligations into the finalized
contract before the direct and bounded construction routes diverge. Each line
attempt recovers its observation plan from the executable intent tests carried
by its exact contract. A design revision may change the scaffold while keeping
those tests and their authority. Confirmed relations and the corresponding
scaffold and check plans must reach the initial writer and each reissue.
The source intake keeps exact declaration spans separate from the behavioral
clauses, including scope and both branches of a stated choice. A replacement
reading must account for the behavioral source and obtain independent review
before its compiled premises enter construction. Replay compares the actual
successor request with independently reconstructed native source and check
records on the same basis.

1. **Inventory the decision interfaces.** For each producer, field, standing
   and consumer on module, receiver and project paths, record the deciding
   basis, actual action and emitted projections. Include entry dispatch,
   planning, selection, construction, repair, restore, reporting, certification
   and placement. Trace serialized fields through the decoder, including
   reflection or default reads. Require a production consumer or a named reason
   and destination. Check that each consumer distinguishes the standing codes
   it can receive, or record the scoped grounds for a common action. Pin
   remedy-changing pairs and omissions with fixtures for cold and restored
   invocations. Freeze the shared decision interfaces in their owning modules.
2. **Join obligation and experiment planning.** Use the shared typed relation
   and evidence dependencies in direct and default module builds, ordinary and
   authored receivers, and assembled projects. An authored attachment is
   an intake mode. Ordinary fresh prose framing, first design and each design
   revision produce semantic hypotheses with explicit source authority, typed
   roles, authorized variation sites, applicable checks, open questions and
   consequences learned from the exact source. Use them in choosing and
   constraining the first construction and each revision. Compare fresh prose
   briefs differing in one source commitment without supplying an attachment.
   Require the derived relation to change the justified question or eligible
   construction and the actual downstream request, with separate controls for
   unsupported language and for a proof reached before any rival is proposed.
   Carry applicable checks, separators, unavailable boundaries, independent
   supports and conflicts through the actual controller. Exercise the first three gaps in
   the table before expanding operator coverage. Check source, observer and
   history changes separately from authority withdrawal. An all-agreeing or
   exhausted rival family and a passing applicable obligation have distinct
   receipts.
   The assembled-project pass seats a pinned public frame at the declared
   export, carries its scoped outcomes through translation and review, and
   projects executable checks onto the finalized public child. Restore
   rederives that child contract and verifies the issued projections. The
   assembled observer has its own source and observer identity. A reached
   contradiction can enter the next project translation with its public
   scope while its cause remains open.
3. **Join construction and communication.** Derive both from the selected
   action on every writer form and all successive retries. Verify exact issued
   payloads and schema, any admitted siblings, the opening scope and the
   compiler's matching refusal. Make archive reconstruction enforce the
   relationship for every current form. Preserve historical verifiers for
   their recorded versions and verify the next observation on the actual
   assembled source.
4. **Finish the project and delivery path.** Propagate only supported owner,
   interface, dependency and integration findings to the child and later
   project translator. Recheck cross-owner bindings on the assembled public
   boundary. Restore without new inference against the saved basis, and route
   observer retry to the exact sealed source it can measure. On an explicit
   revision, re-adjudicate prior observations on the active parent and protect
   surviving grounds. Verify withheld placement on applicable unresolved
   authority or failed checks, and a successful admission receipt for a
   checked target. Test an unchanged restore, changed provenance, a withdrawn
   premise, an independent surviving premise, a tampered request and an
   unmeasured assembled observation.
5. **Measure specificity and preserve capability.** Compare runs that change
   one commitment with same-basis controls, and genuine scope/observer changes
   with controls that leave the evidence applicable. Keep declared alternative
   universe, exact or bounded teaching complexity, separation, behavioral
   preservation, mutation standing, construction cost and elapsed resources
   in their own units. Check actual requests before successor replies are visible.
   Separately demonstrate fresh local construction, repair and independent
   acceptance on varied supported workloads, including native broad Python,
   scoped suites, exact expression sites, multi-method edits and project
   composition. Match each claimed preserved or restored capability to its
   historical evidence and current observation. Use the
   [blinded receiver decisions](BUILD_HISTORY.md#blinded-full-corpus-decisions)
   for scoped body and import permissions, the
   [receiver construction record](BUILD_HISTORY.md#typed-receiver-construction-and-evidence-2026-11-29)
   for construction controls and their limitations, the
   [selected restore subpatch](../experiments/stateful-build-20261127/results/checked-transition-replay.json)
   for mixed-edit selection, and the
   [stamp-rate record](../experiments/project-20261118/results/stamp-rate-prose-delivery.json)
   for composition and restore. Check varied problem families and all
   affected remedies. Record measured coverage and remaining limits in
   build history.

Read Detective's [Communicating Determinism](../../Detective/docs/theory/COMMUNICATING_DETERMINISM.md)
§§3–7, 9 and 11 for the encoding requirement, return path, audience-specific
rendering, advisory evidence and the checks missing from the reference graph.
Verify the typed projection mechanically against actual calls and inspect the
human and model wording for the decision it can convey. A valid bundle proves
its recorded consistency within its verification scope. It leaves behavioral
breadth, independent acceptance and the reader's interpretation to their own
evidence. [Engineering contract](PROFESSIONAL_CODING.md)

### Evidence propagation across the build

The [2026-12-01 ruling](DESIGN_RECORD.md#owner-ruling-2026-12-01) specifies
what each pass must carry. The build contract requires the following chain.

| Question | Basis and permitted consequence |
|---|---|
| Can we run the intended observation? | The operator or controller chooses the public question, relations, legal history and observer policy. The compiler and observer establish applicability and reach. Refusal, budget exhaustion and a missing execution have their own remedies. |
| What did this implementation do? | An independent observation of the exact candidate supplies a typed outcome at the stated input or reached event. Record source, observer, policy, history and dependencies. |
| What does it distinguish? | Compare predictions on that same input within the declared family. Carry both discriminating facts and facts shared by all live predictions. Preserve unsupported cases and the bounds of the family. |
| What does the specification say about it? | The applicable source or confirmed contract supplies positive requirements, prohibitions, allowed plural results, or an open choice. Preserve the deciding premises and independent support sets. A conflict identifies the conflicting premises. |
| What can the run decide or do? | Route warranted findings to the relevant consumer. A contradiction can justify rejection or an experiment while its cause remains open. Localizing a cause requires evidence isolating that cause. Selection, acceptance, certification and placement have their own checks and authorities. |

Deliver every fact that can change the question, judgment, eligibility, scope
or next action. Give each recipient the smallest projection that still
preserves those changes. Attach the conditions and derivation needed to use
the conclusion, including equalities or bindings on which it depends. Keep
the exact observation and the actual issued request so the propagation can
be checked. If a support is removed, recompute the dependent projection and
retain conclusions with other applicable support. Repeat the check after
substantive changes to the source, dependency, domain, observer or authority.
A transferred witness or relation needs destination revalidation.

**Public obligation pass, 2026-12-02.** Seat the authored target independently
of question selection. Ground each executable probe in the public declaration,
combine requirements on the same bound call, and project finite typed membership
to the ordinary line and the assembled project observer. Exercise the same source
under changed rival coverage and changed target support, as well as legal and
illegal Python calls and exceptions raised by the callable itself.

**Receiver pass, 2026-12-02.** Carry normative source classification into
fallback and replay. Enroll authored public targets before selecting rival
questions. Keep the same signed outcomes and their source support in the
observer's history, the checked repair decision and the issued Python request.
An inferred outcome domain bounds evaluation. An independently grounded
outcome constraint determines the verdict outside that domain. Keep the
action return and each later public effect on their own checked rows, so a
missing continuation cannot discharge the applicable effect.

Independent checks for a change exercise both directions. Add or withdraw
one support while the source and other bases stay fixed and trace the
difference through to the actual decision or request. Also keep a still-valid
independent support in one control. Check a nonseparating but specification-
relevant observation and a separating observation whose intent is open.
Treat typed instrument failure as evidence about measurement, and expect no
behavioral judgment for the unreached point. Permit every supported outcome
when the specification authorizes more than one. A known allowed set calls
for a typed membership check. An empty or impossible rival carries its own
standing and leaves independent applicable obligations in force. A probe
must bind its arguments to the real declaration. When several predictions
refer to the same executable call, relate each role binding to an observable
input or context before lowering the checks. If their applicable requirements
conflict, identify the conflicting supports rather than send mutually
contradictory tests to the writer. A transient observer fault needs a route
to fresh observation on the retained source and basis.

#### Public obligation checks

A finite authored target set contributes a typed membership check whether
rivals agree, disagree or lack a feasible prediction. Unknown target membership
remains open at its own probe. For one concrete call, the planner binds each
descriptor to the public declaration and intersects the separately supported
allowed sets. It retains their probe IDs, role bindings and sets. An empty
intersection names a conflict. Independent applicable checks run beside
conflicts or descriptor-local refusals. A malformed attachment or duplicate
probe identity can prevent seating the catalog.

Framed module `build` lowers accepted checks into the finalized contract
before the default bounded construction controller or the direct line with
`--design-budget 0`. Either route derives the writer request and line checks
from the exact attempt contract. The contract snapshot
and play record carry `public_authority_pending` for unresolved authority.
Admission, taste and placement use that standing even from a copied round.
`project --from-brief` observes the assembled callable under its pinned
attachment. An invalid keyword fails during binding. A body-raised
`TypeError` after valid binding is an observed outcome.

[Public planner](../uroboros/harness/semantic_public.py) ·
[Build and project regressions](../tests/test_semantic_public.py)

#### Project evidence continuation

A transient public observer fault leaves a sealed candidate awaiting
observation. The project resumes from its checked unit, assembly, integration
and pinned semantic frame. Each retry receipt binds to the original sealed
report. Recovery observes the same source and consumes no design or writer
slot. A known observer identity and previously measured results constrain
the retry. An observed contradiction keeps its effect when another probe
is unavailable. [Project controller](../uroboros/harness/module_project.py) ·
[CLI regression](../tests/test_semantic_public.py)

A new checked comparison point is retained even when it excludes only an
earlier design. The same child receives the expanded ledger. Later
translation receives the historical witness when the current parent still
refutes that observation. Restore checks the observed rows and preserves
unavailable historical rows as such. It verifies the child's incoming
ledger against the comparison that produced it. [Learning projection](../uroboros/harness/project_design_learning.py) ·
[CLI regressions](../tests/test_project_learning_feedback.py)

Source supersession changes the authority of design exclusions. A comparison
keeps the historical witness and re-adjudicates the saved observations under
the active parent. The observed outcome at a retired premise can permit a
design into the current family. A separate observed contradiction keeps that
design excluded. The actual translation request carries the current standing
and attributes the earlier judgment to its original authority. Each design
still needs independent checks for selection. When one comparison excludes
both the successor and an earlier design, recheck each newly retained
observation separately. The child's ledger and later translation receive
only the new contradictions supported by the successor. [Alternative collection](../uroboros/harness/module_project.py) ·
[CLI regressions](../tests/test_project_learning_feedback.py)

#### Current scope of evidence propagation

**Receiver repair.** A request using an authored, checked witness follows
the obligations through its intermediate roles and carries the definitions
and domains that govern them. It checks the projected basis against the
seated predictions and retains parallel clauses that can supply a binding.
Withdrawing the last such clause reopens the prediction while a separately
checked public history can still support repair.
[Receiver semantic rendering](../uroboros/harness/receiver_semantic.py)

For ordinary and authored receiver histories, a reached comparison needs a
comparable value or an exact mismatch in outer kind or outcome channel. A
same-kind codec failure leaves value comparison unavailable. The family
excludes a rival only when the observation refutes every outcome it predicts
at that call. A historical record with only a nominal type name leaves the
value unavailable.
[Observer](../uroboros/harness/interface_observer.py) · [Receiver comparison](../uroboros/harness/receiver_public_trial.py) · [Progress projection](../uroboros/harness/receiver_progress.py)

**Module premises.** Every confirmed ground that refutes a reached outcome
can constrain the next repair. When confirmed premises close all authorized
outcomes at a bound call and rule them all out, the line sends
`intent:spec_conflict` to the contract author. The joint proof handles
supported scalar definitions, literal guards, comparisons and closed outcome
enumerations. Unknown result types and still-authorized exceptions can leave
joint consistency open while permitting pointwise refutations. An untyped
numeric equality pin needs a fresh typed observation before it can support a
negative result test. A source exclusion restored from an older receipt
requires fresh execution and agreement on every stored observation and
deciding ground. The current check can supply additional type and ground
information without rewriting the archive.
[Premise adjudication](../uroboros/harness/premises.py) · [Joint conflict proof](../uroboros/harness/premise_conflict.py)

**Project acceptance.** Project comparisons use admitted inputs under
declared dependencies. An applicable exclusion changes eligibility. A
candidate restored to the eligible family still needs the independent
assembly, integration and applicable public checks. A persistent instrument
fault or unfinished authority remains a named residual. The prose project
route supports a bounded command and its declared callable owners. The
receiver routes likewise operate at the supported public histories and relations.

These laws apply across the build. The checked examples establish the
specified decisions on their recorded finite bases. Coverage of more public
protocols, dependency shapes and independently graded problem families is a
separate empirical question. [Build history and evidence](BUILD_HISTORY.md#evidence-index) · [Reach goals](ARCHITECTURE.md#reach-goals)

### Interfaces and ownership

| Interface | Purpose and authority |
|---|---|
| Original brief and declared interface | Preserve the person's intent and invocable boundary, including observable effects and forbidden behavior. |
| Executable contract and authority | Carry supported operations, typed results, scope, dependencies and named open questions. Confirmation is tied to the exact premise revision. |
| Construction and writer schema | Fix what has been settled and expose bounded open AST or source cells. The compiler owns declaration, binding, type and construction checks. |
| Observation and scoped judgment | Identify the exact source, observer, contract, public input, typed outcome and deciding premise. Preserve unknown, unavailable and interrupted observations. |
| Checked transition and residual | Name protected obligations, gained and lost standings, eligible alternatives and the evidence that excludes them. A rejected source keeps its measured consequences. |
| Successor request and result | Carry the actual action, the applicable witness and the construction it opens. Record the writer's response and the next checked source separately. |
| Selection, integration and placement | Report the selected bytes and the scope checked. Detective and Wesker own the mutation finding. An assembled public check and Git placement have their own receipts. |

[Workflow and roles](AUTONOMOUS_BUILD.md) · [Deterministic authoring](SEMANTICS.md) · [Independent confirmation](CONFIRMING.md)

### Initial implementation

Determine the operations and relations the brief fixes before asking for an
implementation. Where the language supports executable obligations, compile
them with their source authority. A public interface may be supplied rather
than inferred. An open behavioral choice gets its own question. The inability
of a reader or observer to represent a claim leaves a different residual.

The writer sees the authorized public contract, relevant dependency declarations
and the allowed construction. For a fixed intent, several realizations can be
equally valid. A compiler-derived construction can reduce the work the model
needs to supply. Compile and check the proposed Python before giving it any
behavioral standing. Type, runtime, intent and mutation checks supply distinct
judgments.

### Exact result type

If the result must be an exact integer, preserve that requirement in the
confirmed premises, the typed observer and the check that enforces it.
A nominal annotation describes the public interface. The obligation and its
decider establish what a candidate must return. A result `True` can satisfy
an ordinary Python equality check for `1` while violating an exact type
requirement. Similarly, correctly satisfying a numerical inequality may
leave fractional answers admissible until the result domain is fixed. State
the appropriate equality relation where the contract needs it.
[Typed semantic distinctions](SEMANTIC_OPERATORS.md#inventory)

### Implementation repair and its communication

A failure constrains the next decision only through the facts it establishes.
An arithmetic exception calls for a different investigation from a well-formed
wrong operand relation. Fixing the exception can reveal that relation as the
remaining contradiction. Reissue a construction from the current evidence
and preserve the corrected case on the new checks. A source whose result
property still fails can legitimately remain the best observed incumbent.

A mixed edit carries its whole checked delta. The controller can investigate
proper subsets of compatible changes while keeping the incumbent. Where the
confirmed semantic frame applies to the exact public history, a checked result
can also refute alternatives and license an independent experiment before all
obligations pass. Preserve the subject of the inference. An observed
candidate behavior can eliminate a proposed explanation on that source.
A different interpretation of the brief needs its own confirmation.

The repair problem can change when a new stated commitment becomes observable.
A role-bound case with no observation has open coverage. A checked prerequisite
can explain why a specific experiment cannot yet run. A construction refusal can
eliminate a way of expressing an edit before any candidate exists. These facts
change the feasible next moves on their own bases. Keep the earlier checked
obligations when a new observation is admitted, and grade the new construction on
the resulting basis.

The full receipt and the message to the local writer serve different purposes.
The receipt holds source, observer, authority, dependencies, transition and
derivation. The successor request states the checked requirement, scope, usable
witnesses and exclusions relevant to construction. A decision derived from a
different source or basis needs fresh justification. This is the
*Communicating Determinism* requirement at the model boundary.
[Receiver operator specification](SEMANTIC_OPERATORS.md#use-checked-transitions-to-reduce-the-receivers-alternatives)

### State as a degree of freedom

A role can refer to a value at a named event boundary. On restore, document
contents can refer to the capture event while the new expiration refers to
the restore event plus the captured remaining lifetime. An inner rollback can
expose the outer transaction state while a later outer rollback exposes the
committed state. These distinctions belong in the contract before a particular
storage representation is chosen. A public history can test the effect using
observations under the same role and event bindings.
[State-relative binding specification](SEMANTIC_OPERATORS.md#state-relative-bindings)

### General reasoning loop, 2026-11-29

The ordinary receiver build carries three distinct things into the next
decision: authorized outcomes, checked facts about particular sources, and
the constructions or experiments those facts make eligible. Each support
identifies its source, site, observer, authority and ordered public history.
Several independently sufficient sets can support one conclusion. The epoch
revalidates those sets on the current basis and retracts the conclusion when
its last applicable set expires. A rejected proposal retains its own evidence.
The incumbent's standing comes from its separate checked observations.
[Receiver reasoning](SEMANTIC_OPERATORS.md#use-receiver-evidence-to-constrain-the-next-ast-request)

A receiver may expose typed membership, order, state and live identity after
a named call, including relations over earlier captured results. Each judgment
covers its declared endpoints and event. A state collision joins comparable
public histories, the exact observer read dependency and an independently
checked no-effect producer. A missing-member load can instead constrain the
owning body or a corroborated expression slot. Compatible obligations can
constrain a shared construction while competing remedies keep their own
preconditions. A checked two-body reply can open a producer-only wire when
its optional observer edit loses a protected control that executes without
the producer. The AST compiler checks a scoped fill against exclusions
warranted on the current basis. A changed scope or wire spelling preserves
an applicable exclusion. When a previously checked outcome is unavailable,
inspect the measurement. An exclusion in that case requires a separate
observed loss. A refused duplicate of a mixed trial can reuse the earlier
exact transition and its lawful repair scope. That transition retains its
original measurement identity. [Collection projection](SEMANTIC_OPERATORS.md#observe-a-collection-at-a-public-event) · [Checked transitions](ARCHITECTURE.md#checked-transitions-on-ordinary-builds)

The bounded source readers can close part or all of an opening before the
writer. They bind recognized finite-domain or graph laws to the supplied
declarations and ground finite public histories. The ordinary observer
measures the compiled trial before adoption. A partial opening supplies only
its remaining body cells to the writer, and the public checks follow an open
query with observations of the settled graph. The prose project reader carries
explicit interface, ownership, import and command commitments into translation,
assembly and restore. Source spans that the reader cannot represent stay with
the original brief and its review. An explicitly open observable choice can
produce a source-linked question. [Receiver openings](SEMANTIC_OPERATORS.md#lower-a-finite-domain-receiver) · [Project controller](PROJECT_CONTROLLER.md#building-a-project-from-a-prose-file)

Before a candidate exists, a repeated refusal can authorize a distinct legal
AST request within the same source and observation basis. The controller
records the refusal, spent construction forms and remaining blocker if no
eligible form exists. The refusal describes construction. Checked public
behavior requires a measured candidate. [Decisions](OPERATING_DECISIONS.md#read-the-hand-back-and-act)

These are within-run propagation rules for the supported finite representations.
SSL supplies the rule of evidence, Specification Complexity supplies the
policy-relative distinctions, and SICP supplies typed relations, dependency
joins, scoped projection and bounded search. Communicating Determinism
requires the selected experiment to execute or the AST restriction to reach
the actual request. Verified v3 question views stop before the named reply or
observation. Outcome views carry later measurements, checked decisions and
independent grades at their respective scope. [Operator basis](SEMANTIC_OPERATORS.md#sicp-and-the-language-of-intent) · [Replay protocol](LEARNING_LAYER.md#operator-protocol-for-corpus-collection) · [Dated evidence](BUILD_HISTORY.md#within-run-propagation-and-openings-2026-11-29)

### Carry one obligation through ordinary builds, 2026-11-30

The owner’s direction: “Good. Record this in the build spec, then use cheaper
workers to wire the full reasoning loop into `build`. Show that changing the
contract changes what it derives, tests, and repairs on an unseen variation.
The 51 are the sanity check.”

The owner later withdrew the framing around 51. The [current completion
contract](#completion-contract-and-joint-validation) calls for matched full
corpus evidence and unseen variations with structural changes to the actual
decision.

1. Define the obligation, typed roles, lawful events, observations and exact
   source authority before construction. A proposal needs independent review
   unless explicit authorship or a bounded source rule already warrants it.
2. Vary one authorized relation or binding at a scoped site. Preserve the
   other premises and distinguish an inapplicable operation, an unobserved
   outcome and equal predictions on the bounded domain.
3. Ground rival predictions on the same legal history. The settled requirement
   judges the observation. An open interpretation requires an authorized
   decision even after observing Python.
4. Choose a minimum cover of separated alternatives when exhaustive search
   fits the declared bounds. Retain unresolved comparisons and exhausted or
   unsupported cases on that basis.
5. “Carry the same obligation into first construction, evidence selection,
   repair, and the run record.” Separate a failed prerequisite from a reached
   contradiction. Bind support to source, history, observer and authority, and
   revalidate it before reuse. Feed a warranted exclusion or selected
   experiment to its actual consumer.

The production path starts at ordinary prose `build --interface` on main.
Use the supplied method declarations to bind typed roles in supported
source-linked readings. Compose constructor, write, guard and read relations
over the same public receiver and event order. Calculate observable
consequences under the stated policy and its lawful alternatives before
executing Python. The first supported state abstraction is keyed membership
with exact public outcomes, preservation or replacement, and cardinality.
Method names, storage and collection implementation remain degrees of freedom.
Bounds restrict observation. A reading outside this vocabulary retains its
source and reasons.

Formal method references in prose can state obligations. Before reading
concrete examples, bind prospective formal arguments to the supplied
declarations and retain those clauses with their original source positions.
Keep concrete worked assertions strict. The bounded author proposes only
source-to-role bindings for operations the compiler already supports. A
fresh review checks the same original clauses, exception conditions and
omissions. Reuse the keyed transition compiler for a confirmed relation.
For a standalone input guard, vary the bound argument on an existing public
prefix and judge only the sourced exception. A valid result or post-failure
state requires its own authority.

Put the grounded construction constraints and selected public histories in
the initial AST request. Use the receiver observer and checked selection to
measure the same histories on each applicable source. Where a reached
contradiction warrants a scoped edit, communicate that scope and witness to
the next writer. Give the selected source credit only for checks it actually
passed. Preserve declaration and delivery checks, existing public examples
and tests, and archived replay. Record authority, derived consequences,
selected histories, measurements, scoped move and successor identity on
their respective bases.

The integration check varies the stated contract while holding the supplied
interface and initial candidate fixed. The change must distinguish the
derived predictions, executable histories and permitted repair. Include an
unsupported or unauthorized control and a failed-prerequisite control. Use
the installed Python environment, the ordinary entry point and
`scripts/ci_local.sh`. Grade a held-out variation independently. Check
that independently scoped authorities compose, conditional evidence stays
with its satisfied premises, and a change to source or observer withdraws
inapplicable conclusions. The prior cohort is dated evidence. Coverage beyond
the finite language, available observations and runtime budget remains open.

### Factor receiver state, effects, and outcomes, 2026-11-30

The ordinary receiver authoring seat chooses typed state and operation roles
from the supplied declarations and cites the exact clause that settles each
choice. A separate review checks the reading before it can constrain Python.
Use a closed branch form with a predicate, a state delta and a public outcome.
Initialization, membership, scalar assignment, keyed storage or removal,
return and refusal have independent authority. An unsupported term or a
material omitted branch leaves the scoped obligation open.

Evaluate the state program from its initial boundary across legal public
invocations. Derive boundary, repeat and independent-key experiments from the
types and predicates. Vary one decision at a time while keeping call inputs
fixed. Record distinguishable predictions, unobserved transitions and the
bounded rival cover. Only the checked preceding prefix gives a reached
observation repair standing.

Where a reviewed program settles all active public operations and owns their
storage, the compiler may try one canonical typed Python realization. An
existing implementation with open or unowned behavior keeps that behavior in
the candidate's protected checks. Proven source bindings may support a narrower
operation trial. The representation is a construction hypothesis. It earns
selection by being measured on the ordinary receiver observer, gaining a
reached obligation and keeping earlier ones. The run record identifies the
authority, source, compiled construction, observation and selected source.

Exercise the installed ordinary build on independent scalar and keyed
contracts that vary one branch, effect or outcome on the same calls. Include
a refused source mapping, a partial guard, and a stale observation control.
The exact-tree gate follows the blinded variation. Establish each operator's
applicability, its compiler-derived prediction and the actual successor action.
Cost and coverage outside the declared finite observation bounds remain open.

### Narrow receiver readings with worked histories, 2026-11-30

Replay each worked public call against a draft state program before semantic
review. Bind inputs by their declarations and compare the typed observation at
the reached event. A contradiction at that event rules out the reading. A
blocked or unsupported observation leaves it open. Vary nearby typed guards,
effects, outcomes and state shapes within the search budget. Keep alternatives
that agree on the given histories. When they predict different results on a
legal public continuation, ask which result the original prose supports, or
record why the choice stays open. Independent review checks the selected
reading against the full source. Check any claimed worked counterexample
against its exact given row before asking for another review.

### Start receiver search from public evidence, 2026-11-30

Build a finite hypothesis basis from fixed scalar declarations and worked
public histories before asking the reader for a draft. Assign typed operation
choices along the reached prefix and prune them against exact judgments.
Retain the limits of the search and keep unresolved material choices open.
Present surviving choices using public observations and method-scoped source
sites. A source reading and independent confirmation authorize the law before
its construction earns credit through execution.

### Reach source branches absent from worked histories, 2026-11-30

Link a prose clause to each declared method it may concern. Keep unassigned
context for scoped source reading, including prose that names no method.
Shared mentions are possible references. A source reader binds exact lines
to the claims they support, and independent review checks the full reading.

Use type declarations, construction, and prospective source conditions to
open a finite branch site. Run the given histories through reached branches
and keep unexercised siblings open. Test a bounded completion with a public
continuation from a known prefix. If rivals give the same immediate result,
ask about a later observation from that sequence. Preserve the original
worked rows and identify predicted setup as provisional. A source correction
can refine the same question once. A remaining gap keeps its own standing.

### Examine every declared public operation, 2026-11-30

Start source reading when supported worked histories establish a partial
public protocol. Record each declared operation and its evidence. Leave
unexercised behavior as a typed choice. Extend a given legal setup with the
unexercised call and compare its outward result. Ask about a later read when
the state effect varies independently. Keep any other affected keys under
separate controls. Independently reviewed source supplies the expectation.
An unexamined source obligation prevents delivery while other supported
checks and repairs can proceed.

### Ask about public behavior before mapping the whole source, 2026-11-30

When declarations and given histories support a public distinction, ask about
that sequence first. Preserve the exact constructor and judged setup. A
single effect contrast can be asked in ordinary words, with its later results
computed by the transition evaluator. A fresh reader checks the proposed
history against the unchanged request. Readings carry their source and
identities. Readers using the same model can share an interpretation error.

Measure the reviewed history on the ordinary receiver. Distinguish the
trigger's return from later observations and keep unaffected keys in scope
as controls. A reached contradiction licenses the dependency scope of a
repair, with earlier checks protected. Preserve the finite warrant if later
review confirms a complete program. Unreviewed obligations can block delivery
while the checked source remains available. Authored singleton observations
earn a runtime check even when the variant family provides no separation.

In the current ordinary supplied-class build, the finite program search uses
one scalar register or one keyed map. A public experiment can still settle
the return or later effect of a particular call beyond that representation.
A method absent from the worked histories keeps its own disposition.
Construction can proceed on a checked part while remaining source
obligations stay open. The explicit authored receiver route can also
measure a singleton observation on the first call after a licensed
constructor. A constructor, givens and authored outcomes must agree
before joining their checks.

### Bind finite public relations to individual source clauses, 2026-11-30

Start with a literal public history, the supplied signatures and the exact
source clauses. Ask for the missing relation in terms of the public calls
and typed values already in scope. A prior result can supply a later return
or a write to a different observable slot. An ordered sequence read can
expose membership before an operation and its effect on the same key after
the operation. These are commitments about a receiver's observable
behavior. The writer owns its storage and means of realizing the effect.

The ordinary `build` command asks for an attributed source reading on a
bounded reply form, then obtains a fresh independent review of the exact
role bindings and legal witness histories. Compute the consequences from
the bindings. Keep setup expectations distinct from newly grounded
expectations, preserve unchanged-slot controls, and keep missing or
unrepresented clauses open. Record source authority and execution as
separate evidence. A finite witness can discharge only the clause and
channels it establishes on its own domain, after the ordinary observer
confirms them on the selected source. Replay reconstructs the question,
reading, reviewed scope and derived histories before reusing that evidence.

Verify ordinary prose that varies a copy and a preserve effect on the same
interface and prefix, and an ordered membership guard with distinct hit
and miss histories. Use a renamed receiver, an unrelated observer, missing
and contradictory source controls, and a forged recording. Verify that a
reached disagreement changes the actual repair request and that the
candidate keeps other checked obligations. Preserve historical run replay.

### Search uncovered branches on exact public prefixes, 2026-11-30

A method being called in a worked example establishes only that call on
that prefix. Bind potential branch sites from declared formals and exact
source references. Assemble prospective calls from typed roles in public
histories. A known before projection can establish membership or absence
on a branch that has no worked action. Keep admissibility, immediate
outcome, and a projected effect separate. The observer may test later
effects after a call with no settled return value.

Prefer controls from existing public anchors and bind any derived value
to its independently reviewable producer. Relative order needs the
acted-on member and two distinct unacted-on members. Prefer an authored
projection of that size. Otherwise propose an expansion only by applying a
separately worked producer of a fresh, typed member to the same public
constructor and a source-linked position. Review that enlarged prefix and
observe its order before the action. Use a separate receiver with the same
prefix and no action as the control. A size or eviction restriction
withholds speculative expansion. Leave the relative-order obligation open
when no admissible witness distinguishes it.

An independently reviewed introductory result description can share the same
formal return commitment as present and absent source cases. Require the
matching actor, value, scope and both outcomes. An introduction that adds
another consequence retains its own standing.

When a review abstains, record
that experiment and try another separating experiment if the declared
family contains one. Deduplicate complete public histories and their
predicted outcomes on the source and frozen history basis. Dissent or
exhaustion keeps its own standing. Each new experiment still needs its
own confirmation. Preserve the earlier receipt version and reconstruct
the exact sequence of proposed and reviewed experiments in replay.

### Continue from a confirmed receiver outcome, 2026-12-03

When a bounded prospective reading earns independent source confirmation,
replay its exact ordered calls and result to narrow the live alternatives.
If the result leaves a source-linked transition effect open, compose typed
effects at that reached point and search its bounded public continuations.
Require an equal result at the event and a later difference attributable to
the effect. The new question carries the already confirmed prefix and needs
its own source review. Retain all admitted histories in the ordinary checked
contract and the issued writer request. Preserve abstention, unavailable
predictions, exhaustion and the remaining source obligations in the receipt.
Replay reconstructs the decisions for the recorded inquiry protocol.

Bind a separating continuation to its reached effect event, its observing
operation and the checked public prefix. Recheck these grounds when asking
or attaching the history. Keep source support for the observed result
separate from diagnostic predictions about the effect. If a reader leaves
one question open, use a distinct informative observation of the same
effect within the remaining inquiry and search bounds. Keep the open
question, earlier checks and any unrelated authority.
The receiver continuation uses `build --inquiry-budget` for new questions
after the first finite source history. Each question can issue one chooser
and one independent review. Earlier role authoring and the first finite
history keep their own policy, and the deterministic search and Python
writer have separate bounds.

On a bound effect continuation, request the typed result itself. A source
reading can name a required result, cite explicitly permitted rival results,
identify an ungrounded setup call, lack enough source, or abstain. Review a
required result or permitted set independently on the exact ordered history.
An allowed set closes the outcome domain only when reviewed as exhaustive.
Reader silence and free-text reasoning supply no outcome or intent verdict.
Prefer a distinct informative observation when a reader cannot settle one.
When that family is exhausted and the inquiry allowance remains, one fresh
adjudication may review the finite alternatives on their original scope.
Advertise the extra inquiry and its review separately, and check any conflict
between structured readings before using their selected outcome.

### Verify an archived inline-statement repair, 2026-11-30

On a recorded v5 construction path, a checked statement-role refusal can
identify one compiler normalization of the received reply. Replay a
single unindented compound in a statement cell. Admit the normalization when
the compiler can express its one simple child in the existing typed suite
and re-lower it to the identical canonical AST. Continue through the actual
body, scope, import, declaration and checked exclusion gates. Keep the raw
reply, normalized form, source, schema, and refusal. Verify the repair
outcome on its observation basis. Replay historical requests under their
recorded policy.

### Repair the phase of a public return, 2026-11-30

A checked contradiction can distinguish the same scalar storage value before
and after one mutation. Join an exact typed expected and observed return to
the measured field at those boundaries. Inspect the actual method's direct
read or uniquely held snapshot. On a plain receiver with a straight-line
mutation, try moving that read across the unchanged effect through the typed
body editor. This move is a construction hypothesis on the measured prefix.

A checked rejected source can supply that method when its edit scope and
protected observations agree with the incumbent. Keep the incumbent until a
fresh measurement gains the triggering prefix and preserves the incumbent's
checked histories and tests. Record the rejected source, retained source,
typed edit, exact observation and selection. Reconstruct them from the v3
bundle. Unsupported evaluation, aliasing and stale evidence leave the
ordinary repair path available.

### Build order and acceptance

1. Compile the authorized intent at the appropriate public entry point. Verify
   which choices it opens and which issues it refuses or leaves unresolved.
2. Check a candidate on the declared basis. Preserve independent findings from
   compile, runtime, intent, mutation and optional form.
3. Commit checked consequences to the current reasoning state. Where the
   consequences change a represented distinction, show how they reach the
   selected construction, public experiment or intent question.
4. Exercise the actual successor and record its effects on previously checked
   obligations. Reobserve evidence that depends on changed source or authority.
5. Verify selection and delivery on the applicable scope. A replay with
   later replies withheld establishes the controller's choice. Fresh local
   generation establishes the writer's behavior. An independent checker
   establishes its own acceptance scope.

Include an incompatible or missing observation as an adversarial control.
A blocked prerequisite, an unobserved branch and an actual contradiction
must retain their separate remedies. Preserve typed equality, source
identity, transitive dependencies and the standing of previously checked
behavior. [Engineering contract](PROFESSIONAL_CODING.md) · [Working evidence](BUILD_HISTORY.md#evidence-index)

### Source documents

- [Project thesis](THESIS.md), [architecture and completion plan](ARCHITECTURE.md), [semantic platform](SEMANTICS.md) and [operator workflow](CODING.md).
- [Specification Complexity](../../../resume/Specification_Complexity_Paper/specification_complexity_paper.md).
- [Understanding as Constrained Resolution](<../../../Projects/rohan-vinaik.github.io/papers/Core Documents/Semantic_Specification_Learning/01_PAPER_SKELETON.md>) and [Exact Specification Learning](<../../../Projects/rohan-vinaik.github.io/papers/Core Documents/Semantic_Specification_Learning/06_EXACT_SPECIFICATION_LEARNING.md>).
- [Communicating Determinism](../../Detective/docs/theory/COMMUNICATING_DETERMINISM.md), especially sections 3–7, 9 and 11.
- [Annotated Python practice sheet](../../../Downloads/words.pdf).
