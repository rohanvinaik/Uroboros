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

The postcard contract requires enough sheets to fit the order and forbids pulling enough that one sheet could be removed. Those two properties settle ceiling division over nonnegative orders and leave its realization open. A program specified to count only full sheets could have a fully pinned implementation under its mutation policy. The certified behavior would still contradict the shop's request. Correcting the contract or its realization creates a new basis for checking and certification. The old evidence retains its historical scope.

The annotated Python sheet separates interface terms, persistent names, local bindings and literals. A capture-free rename can preserve a binding. Exchanging two roles can change behavior even when the names are single letters. A record key can be part of a private schema shared across methods. The useful representation keeps identities, roles and the provenance of a commitment independently of surface spelling. That is how a small semantic repair can preserve the rest of a coherent construction.

The intent stage produces supported, reviewable operations with explicit residuals. The implementation stage receives those operations and writes their still-open realizations. It can use Python as an independent observer. Exact checking is bounded by the represented obligations and the instruments' capabilities. Open intent belongs to the person or an authorized independent review. Typed findings, runtime observations and mutant distinctions each supply their own kind of evidence.

The handoff is itself an information channel. Detective's *Communicating Determinism* distinguishes the fact established, a complete audit rendering and the message that lets a reader take the proper next action. Different remedies require different emitted signs. A model-facing projection can omit detail with no bearing on its choice while retaining the exact warrant and a path back to the complete record. The rule applies to what the first writer is asked to construct and to what a later writer learns from rejection.

### How scoped determinations compose

The owner's clarification on 2026-11-27: “Things decide what they can decide, and they only decide their little part, they don't get to decide "success" or "fail".” A formal contract can determine a behavior before any implementation exists. For nonnegative integer order size `n` and integer result `r`, the postcard obligations jointly require `17*(r-1) < n <= 17*r`. The half-open intervals for successive integer values of `r` partition the domain. Every order therefore has one answer while the writer retains a choice of algorithms. The integer-result premise matters. Arithmetic over an unconstrained result also admits `2.5` at 35. See [Exact result type](#exact-result-type).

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

#### Open project and receiver gaps

**Project observation can depend on rival discrimination.** In a scripted
diagnostic based on the [public semantic project test](../tests/test_semantic_public.py),
the assembled callable returned 20 at `semantic-only-input` and 22 at
`semantic-extra-input`. The targets were 20 and 21, respectively. A rival
predicted 19 on the first input. With its prediction at the second input set
to 21, the chooser skipped that input and the project returned
`project:checked` for the assembled source. Changing only the rival's second
prediction to 22 caused that input to be observed and the same source to be
rejected. The probe-selection and
judgment path is in [semantic public checking](../uroboros/harness/semantic_public.py)
and its consumer is the [module project controller](../uroboros/harness/module_project.py).
This diagnostic is an adaptation of the test, with a scripted writer and
real observer. The current code can miss a confirmed obligation because all
represented alternatives agree there. A stopping rule for discrimination
supplies no waiver for an applicable specification check.

**Public planning can suppress an applicable check.** In variations of the
[same public test fixture](../tests/test_semantic_public.py), an authored
allowed set `{1, 2}` with rival `{3}` produced `semantic_public:open`.
An exact target of `1` with a viable rival of `2` became
`semantic_public:unavailable` when a rival with a false predicate was added.
The singleton gate and empty prediction handling can prevent the public route
from grading obligations whose expected standing is already established.
[Public probe planning](../uroboros/harness/semantic_public.py)

**Role bindings can produce conflicting checks on one concrete call.** In
a framed module diagnostic, two probe IDs both execute `offset(-6)`. One
binds Boolean `flag` to true and predicts `1`. The other binds it to false
and predicts `2`. Neither descriptor passes that role to the callable.
The rivals swap the two labels. The build lowers both equalities to the
ordinary line on the same call. In the equal-label control both checks
require `1`. The diagnostic reaches the line handoff with a scripted
recipient. [Probe seating](../uroboros/harness/semantic_contract.py) · [Test lowering](../uroboros/harness/line.py)

**An invalid project argument can be judged as behavior.** The assembled
project returns `20` for `measure(text="semantic-only-input")`. Using
`not_text` as the keyword leaves the argument count and value type unchanged.
The current public observer reports Python's binding `TypeError` as
`project:semantic_probe_contradicted`. The probe must establish applicability
against the public signature before grading the callable's behavior.
[Project observer](../uroboros/harness/project_integration.py)

**A transient project observer fault can survive resume as a terminal
result.** A scripted project run with an injected observer launch fault
records `project:semantic_observation_unavailable` in a sealed, non-revisable
report. After restoring the real observer, a direct observation of the same
assembled source yields `20`. The normal `--resume` still returns the
unavailable result, with no new observer or model call. Checked-delivery
revalidation and retry of an unavailable first observation require different
control paths. [Project controller](../uroboros/harness/module_project.py)

**A receiver conclusion can reach repair without its derivation.** In a
diagnostic variation of the [receiver repair replay](../tests/test_semantic_repair_replay.py),
an equality bound Boolean `outstanding_status` to `outstanding`. The binding
fed the rule for whether a return was permitted. Withdrawing
`bind_outstanding_status` widened the predictions for the first three
alternatives. The issued repair omitted that binding and its Boolean sort,
although the preceding inference depended on them. See the
[receiver semantic rendering](../uroboros/harness/receiver_semantic.py).
The open requirement is to carry independently verified causal supports for
conclusions used in repair through to the actual writer request.

**An unsupported receiver value can reach repair as a contradiction.** On
the ordinary source-derived Shelf `preview` route, the correct move-last
implementation passed. A finite no-op gave a checked `preview` repair.
An implementation returning a recursive list produced the same raw
`unsupported_type='list'` at two history rows. The enrolled rival comparison
treated the value as unavailable. At `history:5:4`, without an enrolled
rival, the issued request labeled the same kind of observation a
contradiction without a checked trial. The transition recorded it as
unobserved. Preserve the measured outer type and any mismatch proved on
that basis. A codec failure supplies no comparable value.
[Base Shelf fixture](../tests/test_receiver_public_relation.py) · [Observer](../uroboros/harness/interface_observer.py) · [Receiver comparison](../uroboros/harness/receiver_public_trial.py) · [Progress projection](../uroboros/harness/receiver_progress.py) · [Transition](../uroboros/harness/interface_transition.py)

**A module repair can omit independent grounds or retry against conflicting
authority.** On a retained `offset(4)` point, guarded integer predicates
`result > 0` and `result < 0` collectively exclude every result. The line
issued `code_wrong` at observed `1` and `-1` and exhausted at `0`.
Withdrawing either predicate allowed the corresponding repair. In a separate
control, `result > 0` and `result >= 1` each refuted `0`. The request
carried one ground. Withdrawing that ground assigned the refutation to the
other, and withdrawing both permitted `0` under the remaining rules.
Where the relation language can decide joint inconsistency, surface the
conflict before requesting code repair. Keep all independently valid grounds
and recompute how withdrawal changes the next request.
[Premise adjudication](../uroboros/harness/premises.py) · [Learning point check](../uroboros/harness/learning.py)

**A checked project distinction can stop at the comparison.** A temporary
comparison-observer fault kept `design_01` live. With one question available,
the next compatible design, `design_02`, excluded that older design and
produced a `retained_rule`. The checked exclusion changed eligibility. No
`design_memory` file was written, and the newly checked point did not reach
the child or the fourth translation request, including after resume. A
control with an independently applicable rule already in memory carried
the same point to those consumers. Preserve parent-relative evidence
according to its comparison basis. Before applying it to a destination,
revalidate its authority or carry the specific question that needs review
against the original brief.
[Project comparison and child handoff](../uroboros/harness/module_project.py) · [Learning projection](../uroboros/harness/project_design_learning.py) · [Fixture](../tests/test_project_learning_feedback.py)

**A project exclusion can outlive its deciding premise.** In a scripted
variation of the [source supersession fixture](../tests/test_module_project.py),
the original parent required `len(text) + 2` and rejected `design_01`,
which used `len(text) + 1`. Original-source review later retired premise
`r1` and authorized `len(text) + 1` in `design_02`. Rechecking the
older design's observed `measure('') == 1` yielded `entailed` under the
new parent. The `design_03` comparison nevertheless kept `design_01`
excluded as `project:design_contradicts_parent`. Resume repeated that
exclusion. The [alternative collector](../uroboros/harness/module_project.py)
scopes exclusions learned about other designs to their parent authority.
It also carries a direct contradiction by its historical code without
re-evaluating its authority. On premise retirement, revalidate eligibility
under the new parent. A compatible finding removes this exclusion ground.
Selection still requires its own checks.

These diagnostic outcomes bound claims about the current system. A correct
transition on one route earns its own standing. The build specification above
applies across routes.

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
- [Communicating Determinism](../../Detective/docs/theory/COMMUNICATING_DETERMINISM.md), especially sections 3, 5, 6, 8 and 9.
- [Annotated Python practice sheet](../../../Downloads/words.pdf).
