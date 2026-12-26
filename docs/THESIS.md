# Uroboros: coding to the shape of what is known

Someone wants a function. They say, in their own words, what it must do — *round the fee to the nearest cent,
and refuse a negative amount.* The whole distance between that sentence and a working, trusted piece of Python
is engineering: reading what they meant, settling what that pins and what it leaves open, writing code, and
holding the result against the intent until every line that matters has been checked. Uroboros's claim is that
this distance can be industrialized — not by guessing a complete specification from loose words, and not by
transcribing a spec that never fully existed, but by making the engineering explicit and letting a small local
model take the decisions the specification genuinely leaves open.

The rest of this document is the idea the build serves. Its formal backing is three papers by the author,
read directly and cited by section:
[*What a Mutation Regime Can Know About a Function*](../../Detective/docs/theory/operator_completeness/KNOWABILITY.md)
(the knowability boundary and the intent residual),
[*Negative Specification*](../../Detective/docs/theory/NEGATIVE_SPECIFICATION.md)
(the two signs, their isolation, the automation boundary, and where it first names Uroboros), and
[*Significance Weighting*](../../../Projects/rohan-vinaik.github.io/papers/Core%20Documents/SIGNIFICANCE_WEIGHTING.md)
(incompatible groups, minimal witnesses, σ).

## The two sides of knowing a function is right

Take the fee again: round to the nearest cent, keep it positive. There are two different things you need the
code to honor, and they are not the same statement twice.

The **positive side** says where a right answer must *land*: on a whole number of cents, as a positive value.
The **negative side** says what a right answer can *never be*: a fraction of a cent, a negative number. Put
only the positive side up and a thousand wrong answers still satisfy it; put only the negative side up and you
have forbidden regions but named no target. Put *both* up and you have enclosed the legal universe — and now a
half-cent, a −0.01, a divide-by-zero, a NaN are all wrong *by construction*, each outside a boundary you
already drew. You never enumerated the ways to be wrong. You drew two fences, and the whole infinite outside is
wrong without a word about it.

This is the thesis's first load-bearing fact, and it is a theorem, not a convenience. The two sides are two
*signs* of specification: the positive sign probes the computation (swap an operator, shift a boundary — does
some variant of the code behave differently?), the negative sign probes the output space (perturb the returned
value — does any test object?). *Negative Specification* §5 proves they are **information-theoretically
isolated** — non-redundant — with a witness that is exactly this kind of case: `x + y` and `(3x+3y)/3` compute
the same function (the positive sign cannot tell them apart), yet the second introduces a division that can be
driven to divide-by-zero — a MUST-NOT the first never has. The negative channel sees what the positive channel
cannot. That is why both are needed, and why neither can be derived from the other (§5, Cor 5.3; it is
may/must testing, De Nicola & Hennessy, whose preorders were proved incomparable forty years earlier). Older
still, these are Winston's two structural-learning operators (§2.6): *generalize* from an example, *specialize*
from a near-miss that installs a MUST-NOT. Software testing kept the first and quietly dropped the second;
restoring it is the point.

## What a mutation regime can and cannot know

Run mutation testing — break the code a thousand small ways and see which breakages a test catches — and a
surviving mutant is a behavior nothing you wrote pins down. *What a Mutation Regime Can Know* makes precise
what a clean score does and does not tell you by separating three questions (§1.2, §10):

- did the output actually *change* when the code was broken — can a difference even be seen;
- did the suite's checks *notice* the change, or did a test run the line and never look at what came back;
- does the change *matter* — is it a difference the person cared about.

It settles the first two cold. A perfect score against the full output regime means exactly one thing: every
value the function can return, some test actually looked at — **output coverage**, and nothing more (Thm 4.5).
And it proves the third is not in the code or the tests at all. Whether an unpinned difference matters can only
come from outside — from intent. The paper calls that leftover the **intent residual**, and its decisive
property is that it is *finite and named*: the knowability boundary "runs between output behavior that is
observed or proved, semantic equivalence that remains unresolved, and intent that the program text leaves
open… that the other two are finite and named is what makes the division a workflow rather than a fog" (§10).

## Define the shape; raise the rest; never hallucinate

Here is the discipline, and it is the part most easily gotten wrong. When mutation testing turns up a behavior
nothing pinned, that is **not** a hole to fill quietly with a plausible guess. It is a question to hand back:
*you never said what happens here — did you leave it free on purpose, or forget?* Detective's elegance is that
it *raises* this instead of answering it — a completeness checker made of math, able to say with certainty
"these mutants cannot be killed by anything you specified; that is the exact shape of what you left open." If
you meant to leave it open, you are done. If you forgot, now you know.

So Uroboros does not try to invent the implicit requirements that might kinda help. Its purpose is to **define
the shape of appropriate knowability**: pin what intent pins, measure the dimensions intent did not pin, and
surface them — never fabricate them. *Negative Specification* §4 names the pieces exactly. The behavioral
degrees of freedom of a function split three ways: `DOF⁺`, pinned by the positive sign (a grounded value,
"returns y on x"); `DOF⁻`, pinned by the negative fence ("no correct implementation produces (x, y)"); and
`DOF⁰`, the residual on which no intent of either sign has a claim — every value consistent with both fences is
admissible. `DOF⁰` is the free interior, and synthesis over it is oracle-free: a writer may pick any consistent
witness mechanically. The two fences are the person's, and only theirs — the **automation boundary** (Thm 6.2):
the specification of `DOF⁰` is computable without an oracle; the specification of the two fences is not, because
σ is a teaching dimension and a teaching dimension is undefined without a teacher. "Automation is total below
the teaching set and nil at it." The human contribution sits at its information-theoretic minimum — which
distinctions matter — and no refinement of tooling removes it.

The gap between what one particular piece of code *does* and everything the two fences still *allow* is the
entire space there is to reason in. That gap is why the writing can be automatic: not because the spec was
complete, but because the *shape* is — the legal region fenced, the free dimensions named, and code written to
a purpose inside it, with no one having had to hallucinate a missing requirement.

## The three tools, each earning its level

- **Wesker** says what is knowable at all: the versioned mutation regime, both signs, the operator universe.
  It is the engine of the first two kinds of knowledge — whether a break changes the output and whether a
  suite sees it.
- **Detective** sits above it. It takes the split into *knowable-and-pinned* against *left-open* and checks the
  left-open bucket is honest — every unpinned behavior either genuinely free or a forgotten pin — and raises
  each one to the writer rather than inventing it. It is run as a loop: converge, read the typed finding, add
  the input or the killing test it names, converge again, until nothing survives that should not.
- **Uroboros** operates one level above that, on the truly open — the intent residual. *Negative
  Specification* §13 names it there: the fully-automated form of the two-sign construction. It takes intent as
  a *shape* — the two fences plus the deliberately-free dimensions (how many significant figures as the
  magnitude grows, never rounding below a cent, whatever was pinned and whatever was not) — holds that shape,
  fills the free interior mechanically, and surfaces the fences the person must supply.

## σ: the cost, and the shape

The quantity underneath all of this is σ, the **specification complexity**: the fewest observations it takes to
pin a function down. But "pin down" is not "identify one implementation" — that would be over-specification. It
is to drive the surviving behaviors down to exactly the set the author allows: a suite is adequate when the
behaviors it leaves alive all share a permitted answer, so everything forbidden is excluded while every
legitimate alternative stays. The dissertation proves σ — the fewest observations achieving that — equals the
**teaching dimension** of the function's answer class, defined over examples of *both* signs. For a fixed job σ
is a single number; what forms a range is the *family of jobs* — the intent minimum (the happy-path suite
witnessing only that the function does what it was said to build) at one end, the exact specification at the
other. The distance across that family is the learning content, the space Uroboros works in. Computing the
minimum is NP-hard (set cover), so the tool reports σ̂, the observed estimate reached greedily, and names the
undischarged residual explicitly — `candidate-equivalent — UNPROVEN`, never silently promoted to equivalent.

## Where the intelligence is

The intelligence belongs to the arrangement, not to any one call. A local model proposes a reading, a
decomposition or a repair; a separate call reviews the framing. Python observes execution. The confirmed
premises judge the observed behavior. Detective measures which distinctions survive under Wesker's regime and
names the typed next move. The controller uses those scoped findings to choose an action — ask, build, revise,
or stop. A generated program is another candidate, never an answer key; a model's explanation never stands in
for a recorded compiler or runtime result; a defeasible hypothesis is useful before it is proved but never
decides a correctness verdict. The one thing no call supplies is the one the knowability paper proves no
program or test can supply — which differences matter. That stays the person's, and asking them, when an
ambiguity touches observable behavior and the evidence cannot settle it, is a valid outcome rather than a
failure.

Four relations must stay distinct throughout, because collapsing any two manufactures a false verdict:

1. **Typed candidate identity** — whether two serialized AST replies are the same candidate. Boolean `True`,
   integer `1` and float `1.0` are distinct here.
2. **Python value semantics** — equality, identity, truthiness, hashing, mutation and exceptions under the
   declared interpreter. `True == 1` is a real equality here.
3. **Contract-relative behavior** — whether implementations satisfy the same observations under the confirmed
   premises and declared domain.
4. **Design preference** — whether a permitted implementation has a more coherent decomposition or other
   desired form.

No relation silently decides another; an operation is shared only where its contract matches, never by
conflating domains into one universal equality.

## The design lineage, as working mechanisms

- **TrialLedger** supplies the version-space loop: explicit domains, scoped evidence, monotone constraint
  propagation, provenance for every removal, the consequences common to all surviving designs, and the
  questions that tell them apart. Unknown evidence removes nothing. Its clinical design session —
  hypothetical alternatives held in separate frames, revised against a fixed premise floor — is the homology
  a coding hypothesis instantiates: hold a design, work out its consequences, build a discriminating
  experiment, compare, revise, all while the confirmed intent stays fixed.
- **ShortcutForge** supplies the split between representation and proposal: a grammar, a typed IR, legal
  alternatives and a compiler make an unfamiliar language usable by a small model. Uroboros likewise fixes the
  structure intent already settles and asks only for the remaining typed cells.
- **Semantic Specification Learning** supplies the learning account: semantic constraints shrink a declared
  version space, answered questions become persistent structure, and propagation carries a resolved
  distinction to every choice that depends on it — transfer without weight updates or a complete teacher.
- **Detective and Wesker** supply the code-specific questions and their measurement. Detective's CLI is the
  operational protocol — consume its typed decision and evidence, preserve its refusals, return to the
  operation it names; Wesker fixes the versioned regime. Certificates keep assertion kills, crash
  distinctions, candidate-equivalence and unclassified residuals separate.

## Professional form

The SICP-inspired target is coherent primitives, explicit means of combination, and useful abstractions:
small functions owning intelligible decisions, declared dependencies, side effects behind a boundary, higher
functions composing lower ones. Function size alone is no criterion. Taste is *optional* guidance over the
space the behavioral contract leaves open — the free interior, never the fences. Independent lenses measure
their own properties; their agreement, disagreement and silence stay visible. A promising rewrite still needs
a behavior receipt, preserved intent, fresh certification and the target gate, and a failed taste experiment
leaves the certified baseline intact.

## Evidence, and the build

The runs that test these claims — local-writer recovery under a fixed contract, a 4B revising its own
experiment, repair short of delivery, the controller choosing a useful next question, transfer across briefs,
and whole-project delivery and restore — are recorded with their receipts in
[ARCHITECTURE.md](ARCHITECTURE.md) and the experiment directories, not inlined here; this document is the idea,
that one is the ledger. The reorganization of the running engine around the atomic elements of meaning — one
flat module per element, owning its three roles — is specified task by task in [BUILD.md](BUILD.md), and the
decisions behind it are recorded verbatim in [rulings.md](rulings.md).

## Source and implementation map

The formal spine is the three papers linked at the top. The engineering process is
`LLM_WORKFLOW/PROFESSIONAL_CODING_PERFORMANCE_ENGINEERING.md` in the owner's Core Documents, and the learning
account is the Semantic Specification Learning documents there. Within this repository:
[ARCHITECTURE.md](ARCHITECTURE.md) holds the idea and the element map (and owns the run evidence);
[BUILD.md](BUILD.md) holds the task-by-task reorganization; [SEMANTICS.md](SEMANTICS.md) describes the current
reader; [CODING.md](CODING.md) gives the running commands; [rulings.md](rulings.md) records the author's
decisions, dated and in his words.
