# Rulings — Rohan Vinaik, verbatim and dated

The project's rulings file. His words are the specification; recorded verbatim so a compaction cannot lose
them. Context lines are the lead's; the quoted text is his.

## 2026-12-25

**Documentation and where the work lives.** "We should replace the documentation. ARCHITECTURE should hold
the full idea as we're spec-ing out to implement completely, rulings as well. No 'refactor' folder—this
isn't a special sub-project, it IS the project, when we're done this is the only 'project' form that should
exist."

**What a semantic operator is.** "The 'semantic operators' are, essentially, the problem-solving approaches,
the core elements of what it means when one is engaging in the process of connecting intent to execution.
Essentially, the conceptual basis of what SICP outlines as the organizing principle for how code is written."

**What a semantic operator is — the resolved definition (one element, three roles).** "it's an atomic
element of meaning. At the front, it's where the literal intent of the task to be coded/executed comes in and
is understood symbolically. Then it proceeds into a formal spec, an articulation of constraints and
requirements. Then it becomes a gate against which the requirements for what constitutes a correct
implementation/output from Uroboros are measured/validated. It's SICP--code is written flat, modules engage
in one semantic domain, the things that get measured and computed are organized according to what they mean."

**The formal spine.** "the significance weighting paper is the most complete and formal version of the thesis
that these three projects worked to instantiate, so using it to replace the current build is entirely
appropriate."

**Interference between atomic channels.** "The truth can come from constructive and destructive interference
between two atomic channels. Sometimes, the fact that two domains are really intertwined can say something,
like if a bit of coding logic requires both, or if it doesn't require both, that can also be interesting and
meaningful. It's the logic and epistemology of set theory, cybernetics, and conditional reasoning."

**On communication, and on extracting warrant (a correction).** "What you're writing there isn't appropriate
communication with me as a human operator. It's model jargon that carries no information, it's statistical
noise... articulate the issues, the uncertainties, in prose that carries meaning that can be understood by a
rational actor who is familiar with the underlying idea of the project but not any of your specific jargon."
And: the items "reflect you missing core elements of the thesis and replacing engagement with it with a
specialized sub-language to try and get me to answer a Y/N and hand you warrant, certainty, for an
understanding of the project that is not based on my actual words, but is a distillation of inference, priors,
and uncertainty."

**Using sub-agents for the sources.** "I've pointed out the source context for all the parts of this project,
my theses and projects. Use sub-agents to explore as needed, don't have to go digging through millions of
tokens of context. Use sub-agents tactically to answer all you need to know."

**Two structural decisions, confirmed.** "Agreed on these. Let's proceed." — confirming the lead's two
readings: (1) a module is **one atomic element of meaning**, not a register (finer than the base, which is
organized by register / semantic domain); (2) the **obligation** (the deontic *must* / *must not*) is **built
out** as part of the refactor, because the end-stage gate is a check on what a correct output must and must
not do, even though it is new to the base.

**Task granularity and where the detail lives.** "Yes to both." — (1) the build is broken into **fine tasks**:
one tiny, independently reviewable and revertible task per duplication/consolidation, each behavior-preserving;
(2) that fine per-task detail lives in a **separate build file** (`docs/BUILD.md`), while `docs/ARCHITECTURE.md`
stays at the level of the idea and the element map.

**The legacy reader is not a permanent reference.** "It's not a permanent reference, it's absolutely subject
to change/retirement." — `harness/brief.py`, the reader the `semantics/` parity suites compare against, will
be changed or retired. So behavior-preservation cannot rest on parity-against-`brief` in the long run: as
`brief` is retired, the reorganized reader (and `emit`, which has no test of its own today) must grow their
own independent tests, which become the gate.

**Go deep before broad.** "agreed" — prove the comparison element end-to-end: build C1 → C2 → C3 → C4 with a
worker, settling on a real green build whether an element can own its gate (the end role) and still change no
verdict, before authoring any other element's tasks. Locate every task's edits by symbol and a grep-able
pattern with a count, never by raw line number (line numbers shift as earlier edits in the same file land).

**Testing rhythm: targeted per task, full suite per section.** "Seems entirely reasonable to break the
verification gates. Keep the fine-grained implementation, move the gates to only after each core section of
the build." — the fine-grained tasks stay; each task's own gate is the **fast targeted tests** that exercise
the sites it touches (seconds, run locally); the **full fast suite** (baseline-diff; a routed run clocked
~12 min) runs only at the boundary of each core section (an element's completed task sequence), not per task.
Dozens of per-task full runs would be hours of fleet time for no added signal the targeted tests plus the
section gate do not already give.

**Shared reader substrate lives in a small base module.** "Agreed, a small base module." — when an element's
operation functions move into its element module, the reader substrate they lean on that is **used across
more than one element** (the unbound placeholders `SUBJECT`, `UNIT`, `LINE`; the term-kind tuple `_TERMS`; and
like cross-element constants) lives in a small shared `semantics/base.py`. `operators.py` keeps the dispatcher
`evaluate` and the `OPERATIONS` registry; each element module owns its own operation functions and imports
what it needs from `base` and `predicates`. The base is what the element cassettes plug into, and it grows only
as each element splits out (move only what the current task needs).

**Single-element helpers stay in their element.** "Stay in there own element's module." — only substrate used
by more than one element goes to `base.py`; a helper or constant used by a single element (e.g. `_numeric` and
`INCLUDED`, used only by comparison's `_between`) stays in that element's module. So `base.py` currently holds
only `SUBJECT`.

**What "owns its three roles" means at the gate.** "yes, approved." — the gate's deciding engine
(`harness/entail.py`, a cohesive port from TrialLedger that decides every element's constraints uniformly as
`Literal(key, op, value)` by exact finite enumeration; the sandbox for relations; and `premises`' generic
compile/decide) is **shared chassis**, not per-element — fragmenting it would only duplicate logic the general
engine already does, against its own stated intent to stay a cohesive port. An element owns, across the three
roles, its read-builders, its formalize-rendering, and the **form of its gate-constraint** that the shared
decider consumes — not the decider itself. For comparison that form is already owned: the operator in a rule's
`when`-triple (`comparison.op_for`, C1) and the relation string (`comparison.render_*`, C3). So the comparison
element is complete after C1–C3 apart from the deferred duplication cleanups C1b and C1c; there is no gate
code to move, and "C4" is this recognition, not an edit.

## 2026-12-24

**The refactor's nature.** The reverted build "started out clean, and the form of it remained clean-sounding,
but it perverted the whole point of the actual idea underneath it." The refactor is of the living base (the
last version before the semantic operators); "the meaning is plain Python, not a second language"; the
operators plug in cassette-style (a clean inset/eject) with the core structure and function of Uroboros
fixed; the design is language-agnostic (structurally identical between this version and a Rust/C++ version),
and the specific nature of the design is why.

**Why the simpler model is correct.** "The simpler model is the *right* one... the limited capacity to
generate confident inference and connections in an abstract conceptual space makes it *structurally* more
correct. Just the act of *thinking* about what given signals might mean is less correct than simply engaging
with them mechanically." The system is "Detective mechanized and automated."

**The operators as the actual elements.** The semantic-operator redesign's point "was genuinely important—it
brought down the logic of the project to its actual elements, the semantic operators, instead of building a
thoroughly nested and hand-built pile of spaghetti code that would be resistant to adding or removing
operators."
