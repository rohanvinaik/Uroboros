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

**An element is a meaning, not a predicate class.** "Yes, I believe this is correct." — `TypeAssertion` is one
dataclass carrying three unrelated meanings, told apart only by position (`.property` is never read): a
call-refusal condition (`refuses(f, x)`, rendered by `emit._part`), an exact-result obligation
(`isinstance(result, int) and not isinstance(result, bool)`, rendered by `emit._said`), and an input
type-restatement (non-bearing, never rendered). It is not a "property element." The atomic element is the
*meaning*, so the three demultiplex into their proper elements — the refusal-condition with the
apply/function-call element, the exact-result with the arithmetic/exactness obligation, the type-restatement
with the type/domain reading — each rendered where it belongs; there is no standalone type-assertion module.
Why this is forced, not merely tidy, is the interference account: see `docs/THESIS.md` / `docs/ARCHITECTURE.md`
(truth as the constructive/destructive interference of atomic channels requires each channel to carry one
meaning; an overloaded carrier is several channels superimposed, and their interference is undefined until
demultiplexed).

**The thesis, confirmed; and full reign over the prior agent's content.** "this idea is the *core* point
here." / "Yes, and … make it the head of the thesis document. Hell, rewrite it if you want — you're doing FAR
better than the agent that wrote it, you have full reign to do whatever you want to any content it produced."
The thesis, worked through and confirmed on 2026-12-25 and now at the head of `docs/THESIS.md`: correctness is
a two-signed **shape**, neither a complete spec nor guessed requirements. A **positive sign** (what the code
must do) and a **negative sign** (what it must never do) are information-theoretically **isolated**, hence
non-redundant (`Detective/docs/theory/NEGATIVE_SPECIFICATION.md` §5; the `x+y` vs `(3x+3y)/3` divide-by-zero
witness is Rohan's own example). The two fences together close the legal universe, so the whole outside — the
edge cases — is wrong by construction, never enumerated. What mutation testing cannot know — whether an
unpinned distinction *matters* — is the **intent residual**, finite and named (`KNOWABILITY.md` §10), and it
is the teacher's (the person's), at the information-theoretic minimum (the **automation boundary**,
NEGATIVE_SPECIFICATION §6: automatable below the two fences, undefined at them). Uroboros's purpose is to
**define the shape of knowability** — pin what intent pins, and **raise** the unpinned to the writer, never
hallucinate it — and it is the fully-automated two-sign form named in NEGATIVE_SPECIFICATION §13. The three
tools: **Wesker** (what is knowable), **Detective** (checks the knowable/unknowable split is honest and raises
the unpinned), **Uroboros** (one level up, on the intent residual). Rooted in Winston's two operators
(generalize from an example; specialize from a near-miss — the dropped MUST-NOT, restored). Rohan gave full
authority to rewrite any content the prior agent produced; `docs/THESIS.md` was rewritten on that authority.

**The re-aim: a wholesale, thesis-connected refactor.** "do a wholesale, repo-level refactor to make this the
REAL thing. It goes EVERYWHERE. NOTHING is sacred ... I don't care if we don't get a single legal function
[r]ewritten for months. This is a thesis on information theory. It only works if it's rigorously connected to
the actual information theory ideas in my papers. Anything that maybe works today isn't 'making progress'
towards the goal--it's what will *kill* the project." The element-refactor is retired; the whole repo is
rebuilt as the real σ(P, μ±) apparatus of the papers. The only measure of progress is rigorous connection to
the papers' constructs; "works today" is the drift that kills the project. The build runs as the SquishOS
spec-driven, many-agent process.

**The four architecture answers (2026-12-25).**
1. **Uroboros is the σ(P, μ±) apparatus itself.** "Your read is correct." The contract-and-writer "coding
   conversation" framing is retired; Uroboros is the two-sign specification-complexity / teaching-dimension
   engine driving code to its complete two-sign teaching set and canonical form.
2. **One lineage; the names carry the thesis; "Detective mechanized."** "Yes and no ... it is implementing the
   same exact information theoretic space as the other two projects. They are part of a single, direct
   lineage. I've often described Uroboros as 'detective mechanized'. The names are the key, actually, they're
   not just silly jokes." **Wesker** (the mutation engine): "the driver behind the scenes ... weaponizes
   mutation and takes it from a random, messy process into a refined tool of evolution and perfection,
   achievment of an agent's ideal potential. Purging of the impurities to reveal only the hardest, cleanest
   version of the truth." **Detective**: "named literally (it examines the information theoretic landscape,
   deduces what the evidence says about the truth of the information space)," and a Resident Evil S.T.A.R.S.
   reference — "special investigations and operation in a complex domain where the rules aren't always known,
   need to be engaged with dynamically as the situation requires." **Uroboros**: "Wesker's grand design, his
   final solution ... his thesis about the nature of what it means to be a living being, and the 'correct' way
   that biology should exist, manifested into an intelligence that could automate it at scale, distribute the
   intent of his thesis, his design, in a tiny agent that runs autonomously, inhabiting every organism
   directly, working autonomously to fulfil his intent." So Uroboros drives Wesker (mutation) and Detective
   (investigation / σ) and *is* the same information-theoretic space mechanized into the autonomous,
   distributed, per-unit agent form — not a thin orchestration shell.
3. **The model is a replaceable bounded tail.** "Correct. Right now we stick with the same standard 4B model
   (qwen 3.5 4B). Eventually, we should be able to design a tiny model of the classical type, law-driven,
   SoM-style, with individual members driven to match 'Semantic operator'-driven laws/dynamics ... build the
   thing with the standard model, then replac[e] the model with this version that matches its behavior or
   improves upon it once it's done, a clean A/B." The classical law-driven agent is the realized Uroboros
   agent (the horizon); the architecture keeps the model behind a clean, replaceable interface.
4. **Build the full thing; the build is the proof.** "No, we do the full thing. It's more proved than it
   seems, and I'm actively proving more. But this is all an incestuous relationship between all my work, we
   shouldn't hold it to one part being 'unproven', building it in projects, like this one, *is* the proof we
   need. If we wait for 'proof', we're in a catch-22 unworkable space where nothing works." The spec builds
   the full thesis, not a proved subset; certificates keep the thesis's own honest decidability qualifiers,
   but no construct is withheld for want of a prior formal proof.

**The floor of σ is the positive specification (the intent minimum).** "The intent minimum is actually pretty
common-sense in shape. It's positive specification. A code's minimum required specification is that it does
what it's supposed to, even just the one time, in the one happy path. What the coding task is said to attempt
to build." Examples: "A thing that rounds to whole numbers", "free shipping above <X> dollars". So σ's floor
is the stated job shown to work once on the happy path; a *complete positive cover* is a point inside the band,
not the floor; the ceiling is the full two-sign exact specification (the whole operator space, both signs).

**Principled abstention: DOF⁰ is a first-class, protected, open value — the third state of the ternary.** An
unpinned behavior is one of two things: "(1) they didn't specify required edge cases that must be handled (e.g.
free shipping *exactly* at the limit level, or rounding break upwards or downwards at exactly 0.5 ...)" — a
missing + or − the person does intend — "or (2) it's something that's *supposed* to be open, because the
intent holder explicitly didn't want to define it to that level of specificity, and making that a formal and
bounded requirement would be a *violation*. Like forcing the code to ONLY ever have shipping be free above the
free shipping price, NEVER allowing a version that might later come in and add in shipping for someone who
spends $35 million at your store, is actively wrong. We only specified 'free above X', not free from
X-->inf." The rule: "If a code doesn't pin behavior, and nothing is there that pins behavior, then pinning that
behavior is *wrong*." Over-specification is wrong exactly as under-specification is. So the third value is
"open, and must stay open," **orthogonal** to the must/must-not axis (the two isolated signs) — not a midpoint
between them — which is why the logic is ternary ("principled abstention", "orthogonal ternary projection").
Consequences for the apparatus: the default for an unpinned survivor is **abstention**; a fence (DOF⁻) is
**authored, never inferred** from the positive floor (inferring one is the free-shipping-to-infinity error, and
is a second reason the faked `teaching._never` channel is wrong — it both collapses the isolated channels and
infers fences from the positive); and **over-specification is a first-class failure**, guarded as hard as an
unkilled mutant. The triage distinguishes case (1) from case (2): pin the missing edge case, or protect the
abstention.

**The open specification is the problem space; reasoning is done on it.** "This is how the *logic* of coding
and problem-solving is something we can build out structurally. Without it, code is only ever buildable to the
arbitrary state at which this is run the first time, and every future operation shatters according to the
random vibes against which Uroboros decides to pin DOF⁰. With this in place, problem-solving becomes
structural, reasoning is worked against the open specification dimensions, reasoning is done *on* this space,
with the shape of the open specification as the problem space upon which reasoning happens." DOF⁰ — the
principled-abstention space, bounded by the two authored fences — *is* the reasoning / problem space; the agent
reasons on the shape of what is open. This is what makes problem-solving structural rather than vibes-pinned,
and keeps future operations from shattering against an arbitrary pin.

**Adjudication of the Astra faithfulness review (2026-12-26).** A Codex Astra consult carrying the four papers
and `ARCHITECTURE.md` returned a dense review. Rohan adjudicated it:
- **Channel isolation (NS Thm 5.2): reject Astra's narrowing.** "this is a tired old critique from 'advanced'
  models. They miss the bigger picture, and how the claims are scoped by semantic domains, how it's a genuine
  finding of generality *given* certain qualifications that hold in the specific problem spaces in which we
  work. python, coding, intent from code—these are much more typed and formal and limited semantic domains
  than the thesis holds for in general, the limitiation is answering a problem that is valid as a theoretical
  but unecessary/invalid in the specific. Reject its narrowing." The two-sign isolation stands; the KN Prop 7.2
  objection is a general-case narrowing, theoretically valid but unnecessary and invalid in the typed, formal
  domain of Python / coding / intent-from-code, where the isolation holds as a genuine finding of generality
  given the qualifications that obtain there. The architecture may *scope* the claim to that domain; it does
  not weaken it.
- **Automation boundary (NS Thm 6.2): reject as pedantry.** "It's being pedantic. The TD can be computed from a
  truth table, but from where does the truth table come? What makes the record insufficient? Not having it
  defined by the human. It's playing with semantics, none of this changed the underlying idea." The record /
  truth-table is the human's; record-insufficiency is precisely the absence of a human-defined teaching set.
  Astra's "record-insufficiency, not TD-undefinedness" is the same boundary in other words; the human-necessity
  idea is unchanged.
- **The genuine math corrections: take the right math.** "Smaller--math is math, right math over wrong math,
  etc." Where Astra's point is a genuine correctness matter, take the correct math: σ is a number per
  specification problem, not a range (the band is a family of specification problems); the
  unresolved-vs-confirmed-0 separation; admissibility vs semantic equivalence in the triage; separated learner
  progress measures; honest μ⁻ reach / applicability (the KN footprint theorem covers only uniform total output
  recoding); the censor warrant via SW §14; contract-preserving consolidation via SW §17; the certificate
  beyond decidability; SC §3.3 on the finite/infinite dichotomy. This sweep is read to include the central
  contract-relative recentering of σ — V(T) = 𝒜, the surviving behavioral class driven to the authored-
  admissible class rather than to the single target — as the correct objective, which is the mathematical form
  of principled abstention ("exact specification can preserve freedom").
- **The Significance Weighting omission: adopt.** "Missed gap--Astra has that one, yes." Fold SW's region
  structure (I ⊆ J ⊆ L ⊆ R ⊆ P), the work decomposition, and the escalation routing into module 2 as the
  information-theoretic mechanization of Detective.
- **Controlling reference order:** the Specification Complexity dissertation is the controlling formal
  reference; the revised Significance Weighting governs access and consolidation; KN gives the output-mutation
  boundary; NS supplies the two-sign engineering construction wherever its claims survive the later results
  (channel isolation and the automation boundary do survive, per the two rejections above).

**A1 pilot: two-sign write-time pins; push to sync origin (2026-12-26).** "Confirm two sign and
gate/commit/push." — write-time pins converge under **both signs** (`converge --two-sign --deadline 120`), the
founder's standing rule ("every contract's intent tests carry both signs", 2026-10-06) applied to pinning the
apparatus's own code; the pins stand on whatever minimal cover Detective finds (for A1 the hand-written tests),
and a hand test it calls redundant is never deleted. "Push to main" — the build's per-task worktrees are cut by
the Agent's native isolation from `origin/main`, which was 23 commits stale (this session's work was local and
unpushed), so the pilot's first worktree landed on the wrong base and the worker correctly refused to build;
the fix is to **push local `main` to `origin` after each task commit** so the worktree base stays current. The
pilot also fixed the method: a task worktree uses the **main checkout's venv** (`uv` cannot resolve
`../Detective`/`../Wesker` beside `.claude/worktrees/`), and Detective is driven via `python -m Detective`
(the `-c "…main()"` form swallows the exit code). A1 (`harness/residual.py`) merged at `2fe5571b`.

**Two-sign converges get a 180 s deadline (2026-12-26).** "For two sign, I'm willing to push the deadline a
bit and re-run." The 120 s deadline was calibrated on *one-sign* converge data (the ledger's 15–93 s hump,
with CUTs piling at the 300 s default). Two-sign converges (μ ∪ μ⁻, the pin standard) have a bigger universe
and a settle-peak of ~125–140 s: A2's `_sigma_gate` and A3's `_dof_class` (57 mutants) settled at ~124.6 s
just over 120, and A4's `_region_of` (67 mutants) CUT — while isolated, unwired, with a 0.08 s import, so not
"run wrong." So **two-sign pin converges use `--deadline 180`**, which captures the two-sign peak and still
cuts the 300 s absurd; 120 s stays the one-sign figure. The deadline is never raised beyond its sign's value;
a two-sign CUT that persists at 180 s is a finding for the lead.

**Stage A closes at A1–A4; the faked-channel retirement moves to the front of Stage B (2026-12-26).** "Okay,
your recommendation is approved." Grounding showed `teaching._never` (the faked negative channel — it derives
the `never`/μ⁻ obligations from the *positive* premises) is not a leaf: it flows through `authoring` (which
requires both signs and merges them), the `intent_test` schema (`never` required, `minItems: 1`,
`contract.py:1746`), the OUTPUT-category re-split (`contract.py:1955`), the gate's `must_never`
(`contract.py:2791`), and ~6 test files. Removing it standalone in Stage A would be behavior-changing and would
leave the negative channel empty and the plumbing half-torn until Stage B/C re-sourced it — a broken interim,
the tests churned twice. So **Stage A closes at A1–A4** (the additive measurement layer: residual, σ̂, the DOF
ternary, the region diagnosis), and the `teaching._never` retirement is **moved to the opening of Stage B**,
where the fake is removed and the real μ⁻ residual is wired into the contract's negative obligations in one
coherent change.

**The three projects are a stack bound by a shared language of values, not shared code or versions (2026-12-27).**
Uroboros ▸ Detective ▸ Wesker. Each is SICP-clean on its own (small functions each doing one thing; values
computed once and consumed, never re-computed; flat, no parallel structures). The seam between two layers carries
a shared **language**, not an implementation or a version, and two kinds of thing cross it:
(1) **VALUES** — objective truths, recorded once, spoken in the shared vocabulary every layer understands (e.g. a
mutant's `dimension`, `OUTPUT:return_none`); (2) **CONCEPTUAL OBJECTS** — the interpretation a higher layer
consumes, which is the **lower's job** to produce (e.g. "this survivor is a `none` fence"). A higher layer
consumes the concept as a clean operation; it must **never** re-derive it from a raw data field — that both
re-computes a value the lower owns and hard-wires the higher to the lower's encoding. His words: "values of
things should be recorded as objective truths … communicated with a 'shared language' across everything, but the
things that get consumed by higher-order operations are *conceptual* objects that are the job of the lower, not a
single data field that should be treated as a static fact." The payoff is language-agnostic **cassettes**:
Wesker/Detective (Rust, C++, … editions) swap beneath the layer above because the seam is a shared language of
concepts; the layer above consumes `none`/`const`/`id` unchanged. Operationalized first in the μ⁻ operator seam
(the operator is surfaced *by the lower*; Uroboros consumes it and owns only the fence *semantics*,
`OUTPUT_OPERATORS`; `dimension` stays as the recorded value; `meaning` is `OUTPUT_OPERATORS[operator]`, a derived
view, never a stored fact). A code-map of all three projects (`docs/CODE_MAP.md` each) catalogues where each does
and does not meet this.

**The cassette boundary is the SICP communicating-determinism contract, not an API/protocol toggle (2026-12-27).**
"It's SICP-inspired — the projects should keep what they are doing to themselves, they should communicate what
they are supposed to communicate — which is the cassette design contract." The seam is each project's **epistemic
channel** (`Detective/docs/theory/COMMUNICATING_DETERMINISM.md`): a project communicates the facts it established,
the states it did *not* establish (the alphabet of §4 — absence ≠ emptiness, "could not measure" ≠ "measured no
gap", refusal-as-output), and its forward claim (the next-action concept), under one law — the map from epistemic
state to emitted sign is **injective** (two states whose remedies differ never share a signifier). The measurement
*mechanism* — Python `ast` nodes, live callables, private names, the store layout — is what the project keeps to
itself; it must never cross a seam. A cassette (Wesker/Detective in Rust, C++, …) reproduces the **channel** (the
same injective epistemic signs, in the shared language), not the mechanism. Two of the code-maps' seam findings
are this contract violated: `asdict`-reflected `--json` with no declared schema is exactly §11's open blind spot
(a reflected field names nothing, so consume/distinguish checks cannot see it), and Uroboros decoding `OUTPUT_`
ids / `diff_summary` / `<raised …>` text is reading the lower's *mechanism* where it should consume a *sign*. So
the boundary is read off what each concept is FOR, channel by channel, against injectivity — never set by one
global switch.

**The CLI is a semantic computer; trace a channel's whole handoff before reshaping it (2026-12-28).** "The CLI
is doing things you might not expect. It's a 'semantic computer', hamilton/symbolic trace will be very important
to make sure information is handed through the complex hot-potato handoff of information without being dropped or
handed to the wrong consumer." A value in Detective's surface can be a **key** passed through several consumers,
not just a datum: e.g. `survivor_report.unclassified` holds display-prose entries that key `_blocked_cause_ids`
and `_write_refused_ids` and are indexed at the report build, and also reach `rewrite` and the `--json`. Reshaping
such a channel silently misroutes those consumers (COMMUNICATING_DETERMINISM §3 injectivity; §3.2 every consumer
must still distinguish every state; §11 asdict reflection hides consumers from a reference trace). So before
changing a surface channel, trace its full handoff (symbolically — Serena/call-graph; hamilton the package only
reads Hamilton-decorated dataflow, which Detective is not) and prefer an **additive parallel carrier** over a
reshape when other consumers key on the existing shape — as `unclassified_signs` does beside `blocked_causes`
(slice 1 amendment, `docs/slices/01-sign.md`). The guardrail that caught this: "unknown is never zero" — an
unclassified μ⁻ survivor's class is unknown but its polarity is known; dropping it is unknown-becoming-not-negative.

**The witness fix is folded in before slice 2 — get the thesis correct (2026-12-28).** "Fold in the witness fix
first. The idea is to get the thesis correct, as I said in the pre-compact part of the session." The witness is the
distinguishing input the person consumes to settle a μ⁻ survivor (the B3 fence question). `residual` reads a killable
survivor's witness as `tuple(entry["witness"])`, and real Detective witnesses are **dicts**, so it yields the dict's
key *names*, not the witness — a lossy proxy exactly like the retired `OUTPUT_` decode, and the person settles blind.
This "works but is wrong": it renders, but it is not the witness, so by the governing aim (re-do code that works but
is wrong; a green suite on wrong-per-thesis code is worthless) it is re-done now, as its own slice (slice 1.5),
before slice 2. The thesis-correct form, per the cassette / shared-language ruling: the witness is a **value** (the
distinguishing input and the differing outputs), recorded once by the lower (Detective) and consumed faithfully by
the higher (Uroboros → B2 → the B3 question) in the shared language — never re-derived or proxied from the lower's
internal shape. Slice 1 left the witness exactly as HEAD read it (no regression); slice 1.5 makes it right.

**Do the correct design now, where the build surfaces the violation — do not defer it (2026-12-28).** Offered a choice
between a hand-built witness-specific patch (defer the complete fix) and the complete design, Rohan: "the point is to
do this right from the start, right now. The build is *how* we discover instances of thesis violation, so we should
not be deferring correct design implementations with the mechanized workflow and symbolic tracing." The build is the
discovery instrument: when it surfaces a thesis violation (here, the `--json` reflecting Detective's internal objects
via `asdict(result)`, leaking the `Witness`'s "carried, never rendered" fields across the seam and forcing Uroboros to
`tuple()`-coerce a reflected dict), the correct design is implemented then, not patched over with the real fix booked
for later. So the witness fix is done as the real seam design, not a one-off.

**The cassette contract is drawn by purpose, SICP-style — Detective-scoped middle-stage output stays home; only the
Uroboros problem space crosses (2026-12-28).** "The idea is SICP. You think about the projects by what they each are
supposed to do, how they engage with the problem space. For something that is entirely a detective-scoped concern, all
the middle-stage output stays in Detective. For things that are relevant for the problem space of Uroboros, they get
added cleanly to the cassette contract." The seam (what Uroboros consumes from the converge payload — `survivor_report`
and `decision`, not Detective's whole `--json`) becomes a **declared cassette contract**, replacing `asdict(result)`
reflection for that channel. Its membership is decided by purpose: a value Uroboros needs to settle the intent residual
(the sign, the witness as the *distinguishing fact*, the verdict class, the σ inputs, the certificate modulo) is added
cleanly to the contract; a value that is a Detective-internal middle-stage concern (the live outcome objects, the kill
matrix, blocked-cause display prose, the page rendering) stays in Detective and never crosses. The witness crosses as
the fact (input + the two outcomes), not the internal `Witness`; the slice-1 sign values (`polarity`/`operator`/`mode`,
`unclassified_signs`), which cross by reflection today, move into the same declared contract. This is the §11
asdict-reflection seam violation fixed at this channel — the cassette contract made real, not patched.

**The whole converge payload is the declared contract; the governance sweep is re-rooted to verify it (2026-12-28).**
"Approved." — on option (d). Building Task D surfaced that declaring `survivor_report` alone cannot be *verified*: the
governance sweep (`Detective/field_consumption.py`, the thesis instrument that checks the seam carries only declared
values) is static — it reaches `SurvivorReport`/`Witness` from `ConvergeResult.survivor_report`'s annotation and marks
`_run_converge` an `asdict` site, so a runtime override of one key leaves the sweep counting the whole dataclass as
reflected (measurably wrong: `MutantVerdict.dimension`, `SurvivorReport.unarmed_harvest`, and the dropped verdict
fields counted as reflected though not emitted). The build discovered the reflection is the **whole**
`asdict(ConvergeResult)`, not just `survivor_report`. So the correct design — per the do-it-now ruling — is to declare
the entire converge payload: a declared serializer emits every `ConvergeResult` field explicitly (using
`_survivor_report_payload` and `_decision_payload` for those two), `asdict(ConvergeResult)` is retired at the converge
emission, and the governance sweep is re-rooted so it verifies the declared payload rather than a reflected dataclass.
This is the true form of "declare the converge seam", not an expansion of it; the `survivor_report` contract (the
witness as the distinguishing fact, the six verdict keys, `unclassified_signs`) is unchanged within it.

**Land the foundational core; defer the exhaustive option (d) to slice 6; the plan records the deferral and re-ordering
(2026-12-28).** "Land the foundational core, but make sure the plan we have, the formal workflow/spec, notes where
we've deferred or re-ordered." On re-reading the whole build plan: the witness fix grew, under do-it-right, into option
(d) — a large Detective-internal serialization-and-instrument refactor (declare the whole converge payload, re-root the
governance sweep, dispose every now-unread `ConvergeResult` field) whose scope overlaps slice 6 (move Detective's
layers out of the σ core, retire scaffolding). Decision: slice 2 lands only the **foundational core** — the witness as
the distinguishing fact, and the declared `survivor_report` contract the measure crosses (emitted via an
`asdict`-override), with the governance sweep's inability to verify that override recorded as an honest, dated caveat —
and the exhaustive whole-converge-payload declaration + the governance re-root are **deferred to slice 6** (the σ-core
cleanup), so σ(R) and the remaining thesis-measure slices come sooner. The plan (`THESIS_REFACTOR.md`) and the slice
spec (`02-cassette-contract.md`) record the inserted cassette-contract slice (which re-ordered σ(R) and the rest down
by one), the landed core, and the deferral — because a reordered plan that does not say so is how drift hides.

**Slice 3 (σ(R) and selection): the architecture, the build-don't-hedge correction, and Wesker's missing structural
redundancy (2026-12-28).** Three decisions settling slice 3, after grounding σ(R) in Significance Weighting §5 and
tracing the current proxies:
- **Architecture (confirmed).** Detective computes σ(R) — the §5 **minimum certificate cost**, via `minimal_cover`
  over the residual's detection sets — and the **Δσ-drop ordering** (a query belongs to an optimal certificate iff it
  strictly drops the minimum residual cost by one, §5; the §5 table: test A has the most coverage yet is not in the
  minimum certificate {B,C}). Detective emits σ(R), the per-obligation detection sets, and the ordering across the
  cassette contract (slice 2's declared seam, extended). Uroboros's teacher-question ordering (`answer.py`'s
  immediate-coverage sort, `-question["coverage"]`) consumes the Δσ ordering instead. The dead
  `sigma_proxy_teaching_set = len(load_bearing)` (no live reader) is retired.
- **Build it, don't hedge it (a correction of the lead's over-hedging).** On whether to defer the κ re-flow because
  the paper/code call it "open", Rohan: "you guys constantly talk yourselves into circles by over-hedging, then using
  the over-hedge an excuse for not building the thing, then the fact you didn't build it somewhere is another point of
  evidence to hedge more. It's fine, it's not an open problem, and it's fine to just build it." The κ re-flow (κ
  recomputed on the graph a learned rule changes — the Socratic loop, §7b) is buildable and is **built in slice 4**;
  "the paper hasn't closed it" is not a defer-reason. The named anti-pattern: don't-build → cite not-built as evidence
  → hedge more. It governs the whole refactor, not just κ.
- **Wesker is supposed to contain structural redundancy elimination; its absence is a bug to correct.** "wesker is
  supposed to contain structural redundancy elimination. That's an oopsie, should be corrected." Wesker today has only
  **empirical** redundancy grouping (mutants killed by the same test set — dynamic, post-run); the **static/structural**
  kind (a mutant the code structure proves creates no independent distinction — a short-circuited operand, a
  provably-dead region, a same-site dominated mutation) is explicitly disclaimed and missing. Slice 3 corrects it, so
  the obligation universe σ(R) is computed over is the genuine one (semantic sufficiency, §13).

**Stale tests die, in all three projects (2026-12-27).** "If a test is stale it dies. Same for all three
projects." A test that pins a version of the code the refined thesis wants re-done is worthless — a green suite on
wrong-per-thesis code is not evidence of anything. The stale test is **deleted**; the refined thesis, not the old
test, is the spec for its replacement. So the stale-pin candidates the code-maps flagged — the `OUTPUT_`-prefix
polarity decodes (`test_residual`, `test_dof`), the model-`freedom` triage path, the four `missing_negative`
interim assertions, the raw-diff `meaning` fixtures (`test_answer.py:223-237`), the `dimension.split(":")`
sub-mode pins in Wesker — are deletions, not rewrites-to-keep.

**The refined formal thesis is the measure; code that works but is wrong is re-done (2026-12-27).** "We have a
thesis that this is meant to instantiate. I started a build, then later refined the thesis and wanted to complete
a full refactor to re-create the code to the correct formal thesis build, re-doing any code that works but is
wrong. So a test that passes isn't useful if it's testing a version of the code I wanted us to re-do with the new
thesis." The current code is an earlier, pre-refinement build. Alignment is measured against the **refined formal
thesis** — never the existing tests, and not only the re-aim docs (which may not yet state the whole refined
thesis). "Unknown"-alignment code is therefore not dispositioned wholesale: each part is read against the
thesis — **keep** (it instantiates the thesis), **re-do** (it works but is wrong for the refined thesis), or
**retire** (the thesis does not call for it). Settling the unknown set needs the thesis↔code alignment, not a
line-count.

**The refactor runs bottom-up and complete, one conceptual slice at a time (2026-12-27).** "Bottom-up and
complete. The global SquishOS workflow guidance — we make a clean spec that points to exactly what needs to be
done, sub-agents work through and build it clean, then we move on to the next conceptual slice until it's done,
however long it takes." A **conceptual slice** is one thesis concept, built clean and complete across the layers
it touches, bottom-up within it (Wesker ▸ Detective ▸ Uroboros); gated against the thesis; then the next slice,
until the whole conforms. Nothing is half-built before the next. For each slice the lead writes a clean spec that
points to **exactly** what the thesis needs done — anchored in the two papers and the keep/re-do/retire maps, not
a performance around trivial work (the rigor-theater this replaces) — sub-agents build it clean, the lead gates.
The ordered slices and the full picture are `docs/THESIS_REFACTOR.md`. His frame: "I built these natural
philosophy-style — I built something to understand how it works. Now I have the formal theory work done, there is
absolutely a better way to do it, which is the point of this work." The first slice, bottom-up, is **the sign**
(polarity + operator + scope), minted at Wesker's origin.

**A test gate is valid only as far as the suite is thesis-correct; a break under a refactor slice is adjudicated,
never auto-made-green (2026-12-27).** "'gated to Wesker's full suite' is only appropriate if the suite is built
according to the correct/intended design." All three suites hold stale tests pinning the understanding-phase
design. In the refactor, a test that breaks under a slice's change is adjudicated **against the thesis**, not
forced green: a genuine thesis-regression is fixed in the code; a stale pin (it pinned the superseded design) is
**deleted — it dies**. A stale test passing is not evidence the code is wanted; a stale test breaking is not a
regression to fix. So the worker builds the component, adds the slice's new thesis-tests, deletes the stale pins
the slice names, and **reports any other break rather than forcing it green**; the lead owns the broader gate and
adjudicates each break against the thesis (bringing a genuinely ambiguous one to Rohan). The two-tier gate stands,
but the lead's tier gates against the suite **as it should be under the correct design**, not as inherited.

**The μ⁻ triage is questions in the ask/answer flow, not a separate surface (2026-12-27).** Asked to frame the
triage "seen from a user/external perspective," then "Good, then you can proceed?" From the user's view Uroboros
is one CLI: a brief in, checked code out, and whenever only the person can decide, it **asks a question
(`questions.json`) and waits** for `uroboros answer`. So the triage of the μ⁻ survivors is **not** a new
surface (no `uroboros triage` command, no new disposition vocabulary). The line raises each surviving μ⁻ mutant
the person must settle as a question in the existing `questions.json` (**B3**), and `apply_answers` applies the
answer — flag it equivalent, or author the fence (**B4**). The person's experience is unchanged: they answer
what Uroboros asks. This dissolves the taste-vs-answer / new-CLI / disposition-set questions the lead was
circling on.

**Surface the μ⁻ operator at the source, in Detective (2026-12-27).** "Yes, approve the first, that's the
correct, proper way to do it." A μ⁻ survivor's operator/sub-mode (Wesker's `dimension`, `OUTPUT:return_none:<n>`)
must reach Detective's converge JSON / `survivor_report` per survivor, so Uroboros reads it rather than parsing
the AST `diff_summary` back into an operator (a lossy proxy the thesis forbids). Then B2 carries the operator, B3's
`fence` question shows a real description (not just the raw diff), and B4 authors the `OUTPUT` cover with it.
The change is made in Detective/Wesker, directly; it blocks B4's forbidden-fence authoring until done.

**Rigor theater — the process serves the spec and the build, it is not a ritual (2026-12-27).** "The process is
meant to refine the spec to be clean and rigorous, then the build mechanizable and effective. This has become
rigor theater." The spec-driven, one-worktree-per-task, small-tier-worker, consult-each-spec apparatus exists to
produce clean specs and effective builds; applied to small, sequential, interdependent integration wiring
(B1/B2/B3) it became pure overhead — spec-to-the-bar + a sealed consult + a Haiku dispatch + a worker-stop cycle
+ a 12-minute full-suite gate, all per tiny task, each full gate against the 2026-12-25 section-boundary ruling.
That is a performance of rigor, not rigor. Going forward: **the lead works sequential integration wiring
directly on `main`** (read the code, make the change, targeted tests), with a full-suite gate only at the
**section** boundary, and reserves the spec/worker/consult apparatus for work that is genuinely parallel,
independent, and substantial. The real rigor stays — correct code grounded in the actual code, tested,
section-gated, Detective-pinned where a genuine pure decision exists; the theater goes.

**`teaching._never` is the mechanizable μ⁻, not a fake — the "retire" task is cancelled (2026-12-26, corrects
the entry above).** "Approved, continue." A re-grounding of the Negative Specification paper and an independent
Codex-Sol consult (sealed: the paper + the architecture + the code, no lead framing) overturned the prior
entry's premise. `teaching._never` is **not** the channel collapse §3 was said to forbid. NS Def. 11.8/11.10
generate the μ⁻ fence family (`none`/`const`/`id`/`abs`/`neg`/`empty`/`type`…) mechanically — Fork 1 universal,
Fork 2 typed from observed returns — and Remark 11.9b records that the universal family *is* extreme mutation,
established practice; §5 isolation is an existence witness of non-redundancy, never a bar on *generating*
fences. Rohan's correction: "I don't think negative specification is *entirely* unmechanizable, the thesis lays
it out in more detail." The consult sharpened it: `_never` emits fence *names* from the premises and never runs
a perturbation, so it is a premise-*entailment* compiler (its entailed exclusions carry zero information
conditional on the premises, §5), not the μ⁻ measurement. The negative *channel* is the μ⁻ *run* plus the
*triage* (Def. 12.1), where the over-specification guard lives — a surviving candidate marked `valid/equivalent`
keeps "free above X" from hardening into "never charge above X," not a per-fence confirmation step. μ⁻ is a new
kind of *probe*, not a new source of *intent*; the divide-by-zero isolation witness is a *construct-dependent*
probe (the denominator is in the implementation, observed as an exception) and is named as such — the
general-case narrowing of isolation stays rejected. So the "retire `teaching._never`" task is **cancelled**;
ARCHITECTURE §3/§4/§8 corrected; Stage B re-specced as B1 (clean the compiler: the `type` branch must not fire
on an input `isinstance`, and `operations()` must not conflate an empty `never` with "derived nothing"), B2
(the μ⁻ run → the survivor set), B3 (the triage).

**Empty-but-measured negative channel → decided in B2 (2026-12-26).** "Yes, approved." B1's `operations()`
abstention fix means a function with no premise-entailed fence now reaches `contract_verdict` as
`missing_negative` (the `intent_test` schema requires `never` ≥ 1) rather than the old `teaching:nothing` — the
refusal is preserved, only its code changes. Whether an empty-but-*measured* negative channel (the μ⁻ run left
no surviving fence) is admissible as a *complete* contract — as against `missing_negative` for a channel never
run — is **carried to B2**, not resolved in B1. The interim stands: a fenceless auto-derived contract is
honestly `missing_negative` until the μ⁻ run exists.

**The two-sign loop must CLOSE — the write-back path is required (2026-12-26).** "Yeah, we need the write-back
path. This unclosed loop was the prior agent fucking up the design, that's not workable, need to add that in as
the spec/build." Grounding found the pipeline freezes the contract at `finalize` (`contract_verdict` at
`authoring.py:410`, before any converge) and never lets the μ⁻ measurement revise it (`run_line(revise=None)`;
only `with_derived` feedback), so the two-sign loop does **not** close: the μ⁻ run measures against a frozen
contract, its surviving fences cannot enter it, and a "μ⁻ ran, no surviving fence" state is unreachable (the
fenceless contract was already refused at finalize). That unclosed loop was the prior build's design failure and
is not workable. The apparatus must close the loop as spec and build: a positive-authored contract → the μ⁻ run
→ the triage of its survivors → a **re-confirmed write-back** of the authored fences (and the measured-empty
marker) into the contract, with the finalize-before-run ordering resolved. Not report-only.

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

## 2026-12-29

(Slice 2 — the cassette contract — and Task W — Wesker static structural redundancy elimination — landed in
this interval; their K1–K7 rulings are recorded verbatim in the commit messages, Detective `8e2518c`, Uroboros
`8a04f5cf`, Wesker `be9171f`.)

**The dataflow method: Apache Hamilton + Serena + aider, on every project.** Rohan: "Apache Hamilton. That, plus
serena and aider all working together, should make understanding what every project is and does nice and clean
so we don't run into issues like this." And: "For each of these three, same approach." Apache Hamilton is not
for the projects being Hamilton-*written*; it MODELS a project's dataflow as a DAG (a function's name is the
value it produces, its parameters the values it consumes; an unconsumed value is a dangling orphan), so the
wiring is a *fact about the code*, not a prose claim — `project-composition.md` is the reference, and skipping it
is what produced the σ(R) mis-architecture. Applied to all three repos before any further σ(R) spec (a
`docs/DATAFLOW.md` + a reproducible Hamilton model in `docs/dataflow/` per repo). It immediately caught that
Wesker's `static_subsumed` has no reader, and refuted two successive σ(R) mis-architectures before either cost a
build. The lead stands the three up to understand a project before speccing against it.

**Post-compact, re-ground on the artifacts, not the agents' messages.** Rohan: "since it's post compact re-read
the traces/hamilton trace we produced." The agents' hand-back messages are summaries; the verifiable ground is
the written `DATAFLOW.md` and the Hamilton models. Re-read them before speccing.

**Slice 3 is binding (a): the exact certificate COST, not the Δσ selection.** The dataflow proved Detective's
live cover (`minimal_cover_2axis`) is GREEDY ("NOT the smallest such set"), its length crosses as
`minimal_test_count`, and Uroboros reads it as the σ̂ that drives budget routing. The §5 **selection** (Δσ, pick
B/C over A) is already realized for the *candidate-reply* side (`learning_questions` → `receiver_specification._cover`);
the *teacher-question* ordering cannot use it — survivors aren't killed, so there is no survivor→answer detection
relation, and the junction `mutant_id` is usually empty. So slice 3 = the exact σ(R) **cost** (replace the greedy
count with the exact minimum over the honest universe), not the selection. Ordering the teacher questions by σ(R)
is **binding (b)**, a later slice that must first build the survivor-detection relation. Rohan: "Yes, the real
version."

**σ(R) covers both axes.** Rohan (chosen 2026-12-29): σ(R) is the exact minimum test set that kills every
residual mutation AND covers every line — replacing `minimal_test_count` in place (Uroboros unchanged in shape),
with Wesker's `static_subsumed` excluded from the kill obligations only. The certificate Detective actually
requires is two-axis.

**A bounded cover is acceptable as the routing cost, recorded as bounded (lead decision, this slice is the
cost).** The exact cover follows `_cover`'s greedy-upper-bound + bounded-exhaustive pattern; when the search
exhausts its budget it returns the greedy upper bound labeled `cover_exactness="bounded"`, and the live σ path
records `why="bounded_cover"`. An upper bound is a sound, conservative cost estimate for budget routing, but it
is never presented as the exact σ(R).

**Bump the engine version on any change to a cached result's SHAPE (surfaced by a side agent, relayed by Rohan,
2026-12-29).** Detective's verdict cache keys on `engine_fingerprint()` = `d<det>+w<wesker>+r<routing>+p<policy_id>`.
Task W added `ProfilingResult.static_subsumed` without bumping Wesker's `__version__`, and its "mark, don't shrink"
(R6) leaves the policy_id unchanged, so the key did not move: a result cached before Task W restores with
`static_subsumed` absent → `{}` → the full, non-honest universe, with no error. The Task-D purge fixed only the
laptop cache; each fleet node keeps its own. Fix: Wesker `1.2.2 → 1.3.0` (Wesker `7164222`), moving the fingerprint
so every stale row recomputes. Discipline going forward: any change to a cached result's shape bumps `__version__`
(the `engine_fingerprint` docstring already warns of this — Wesker 0.7.2 served fabricated failures past its own
fix). The same class applies to Uroboros's `RUN/sigma.json` basis (deferred, Task U note 5): new runs compute fresh,
so it is not blocking, but the basis should eventually carry a Detective revision.

**The fresh trace (2026-12-29) confirmed the slice-3/4 wiring and found the dataflow artifacts stale.** A Serena +
aider + Hamilton trace of all three repos at HEAD (`7164222`/`d14b3ef`/`1c7d9041`) confirmed: Wesker's
`static_subsumed` is consumed by Detective's `exact_minimal_cover_2axis` (`converge.py:3167-3172`) — the orphan the
dataflow method first caught is resolved; Detective's `completion_state` is read only by the two banner functions
(`cli.py:2125,2389`), never by `complete`/`standing`/`certificate_standing`/`basis_action`/`has_open_obligations`/
admission (the report-only guarantee holds, the UNKNOWN branch guarded by `result.complete and completion_state ==
"unknown"`); Uroboros's `freedom` path is gone from the code, `line.completeness` carries `completion_state`
report-only (admission gates on `cert["standing"]` at `admission.py:425`), and `flag_argv` is the one deliberately-
kept orphan, pending slice 5's fence write-back. The trace also found the three `DATAFLOW.md`/Hamilton models now
stale against slices 3–4 (Detective's still models deleted nodes `minimal_cover_1axis`/`coverage_by_test`/
`redundant_tests_1axis` and lacks `cover_exactness`/`completion_state`; Wesker's denies the Detective reader of
`static_subsumed`; Uroboros's predates slice 4). They are refreshed as slice 5's grounding step, not left as silent
drift.

**Slice-3 completion: the honest universe governs the redundant-test deletion proposals too (2026-12-29).** Rohan
chose "Fix now." The trace found `redundant_2axis` (the deletion proposals) counts `static_subsumed` mutants as kill
obligations while σ(R) (`exact_minimal_cover_2axis`) excludes them, so a subsumed-only test is not proposed for
deletion though the cost ignores it. Per the 2026-12-29 "`static_subsumed` excluded from the kill obligations" ruling
(general), `redundant_2axis` gains a `subsumed_ids` parameter threaded at its three sites (`converge.py:3165`, `:2744`,
`audit.py:1266`); σ(R) was already correct, so only the deletion proposals change. The fix aligns the UNIVERSE (both
honest), not the counts (redundant is a greedy proposal, σ(R) the exact minimum).

**The common-case "unknown" banner reads calmly, residue-first — display-only (2026-12-29).** Rohan: "Calm the
common-case framing." Slice 4 (Task D) made Detective headline every candidate-equivalent run `? UNKNOWN`; because an
unproven leftover is the COMMON case (most functions carry one), that became the dominant headline — alarming, though
it is the honest label and ships identically (display-only; gating is slice 5). The banner's `"unknown"` branch now
leads with the residue behind a neutral `◦` glyph (the achievement, "every killable killed", in the parenthetical),
dropping the alarm glyph while staying NOT `✓ COMPLETE`; the `"incomplete"` gap text stays starker, so the calm
unknown is still distinct from a genuine gap. No `completion_state` logic, report-only guarantee, or gate change. The
advisor caught that the first draft led with the achievement (the "reads as complete" drift); Rohan's own accepted
example was residue-first, which is both the thesis and what he endorsed.

**The fenceless-contract point moves to slice 5 (2026-12-29).** Rohan chose "Move to slice 5." Keeping a fenceless
contract as an incomplete candidate cannot be a report-only slice-4 demotion: the admission path has no field to
distinguish incomplete-candidate from fenced (the only route to "renders and plays" is `contract_verdict` returning
`"ok"`, which erases the sole `missing_negative` signal, and `uroboros-admission admit` bypasses the line's routing),
and applying a fence is unbuilt B4. It conflicts with the dated 2026-12-26 rulings, which scope the fenceless/negative-
channel resolution to the μ⁻ run + the write-back loop (B2/B4) with the measured-empty-complete question deferred to
Rohan. And a definitional tension: slice-4's unknown is the candidate-equivalent residue (a μ⁻ mutant no input
distinguishes), whereas a fenceless contract's "unknown" is "no μ⁻ fence declared/run yet" — resolved only by the μ⁻
loop. So the fenceless resolution lands in slice 5 with the loop-close and the audit; Rohan's dated rulings outrank the
slice-4 gap-2 placement.

**"Require an audit rather than a single model reading" is slice-5 work (2026-12-29).** Gap-2's third Uroboros item
(the daemon "accepts a single model reading as confirmation") was never in the slice-4 spec; it is the confirmation-
audit, which belongs to slice 5's audit-on-withheld-cases. So slice 4 = Detective Task D (three-valued completion,
report-only) + Uroboros U1 (retire the model-`freedom` flag) — the two unknown-collapses fixable WITHOUT the audit
machinery; the other two (fenceless-as-candidate, single-reading-confirmation) move to slice 5 because both need the
place unknown is legitimately RESOLVED.

**Run the three projects on local checkouts; fingerprint the cache on the code, not `__version__` (2026-12-29).**
Rohan: "have them all run on local checkouts/code, not a specific commit or published version." Detective now resolves
Wesker from the local editable checkout (`../Wesker`, Detective `f0b230a`), as Uroboros already did, and CI checks
Wesker out beside Detective. The bump-`__version__`-on-shape-change discipline (Wesker `7164222`) is a band-aid — the
robust fix is a content-based `engine_fingerprint` that auto-invalidates on any change to the verdict-producing code,
retiring the manual bump; a slice-5/6 Detective follow-up.

**Slice 5 (the SSL cycle closed) is built as three sub-slices (2026-12-29).** Rohan chose "Three sub-slices." The
slice bundles five interrelated concepts; it is built, gated and committed in dependency order, complete before the
next: **5.1 close the loop** — build B4 so a μ⁻ fence is APPLIED, not just raised (`flag_argv --fence` writes the
authored fence into the contract); make the contract revisable by the μ⁻ run, resolving the three open points the
trace found (`revise=None` at `line.py:1857`, revise→`escalate:contract_wrong` at `line.py:1638`, `reissue` rewriting
only code cells); and keep a fenceless contract as an incomplete candidate. **5.2 the audit** — build the
audit-on-withheld-cases surface (none exists in either repo — a new build) and route the loop's learned rules AND the
premise confirmation through it. **5.3 κ re-flow** — wire the real σ̂ into `promotion_ledger` (retiring the hard-coded
`sigma_hat_after=1` at `promotion_ledger.py:220`) and make κ re-flow as rules are learned, not a one-time static
graph. Grounded 2026-12-29 by the refreshed dataflow trace: the contract freezes at authoring (`authoring.py:410`,
whole contract, only code cells open); the loop is open in the three places above; a fence can be raised
(`questions.json`) but not applied (`apply_answers` returns `unanswered:<id>`, `answer.py:456`; B4 unbuilt, `flag_argv`
the waiting consumer); no `withheld`/`holdout` surface exists in either repo; κ is static with σ̂ hard-coded.

**Premise confirmation goes through the audit — supersedes the 2026-11-12 single-reading ruling (2026-12-29).** Rohan
chose "Premise confirmation too." The refreshed trace found the only single-model-reading confirmation left (after U1
retired the `freedom` flag) is the premise/intent confirmation: `build._confirm`→`premises.confirm`, and
`premises.independence` (`premises.py:673-685`) rejects only the SAME model in the SAME call — the 2026-11-12 ruling
("An LLM CAN provide that confirmation, just not the SAME call with the SAME model"). gap-2's "require an audit rather
than a single model reading" now applies to premise confirmation too: slice 5.2 routes it through the
audit-on-withheld-cases, not a single independent reading. This SUPERSEDES the 2026-11-12 ruling. The lead surfaced
the conflict (a dated ruling permitting what gap-2 forbids); Rohan resolved it by revising the ruling. The HOW — what
"withheld cases" means for premise/intent confirmation (held-back teaching/intent examples the confirmation is audited
against) — is a 5.2 design question the lead works out in the sub-spec.

**Measured-empty negative channel is COMPLETE — resolves the 2026-12-26 deferral (2026-12-29).** Rohan chose
"Complete." A fenceless contract whose μ⁻ run RAN and left no surviving fence (measured-empty) is a complete contract:
a measured, empty residue, parallel to a converge where every mutant is killed — the negative channel is satisfied.
This is distinguished from a contract whose μ⁻ never ran, which stays `missing_negative` / unknown. Resolves the
"empty-but-measured negative channel" question carried to "B2" on 2026-12-26.

**The authorship line: person-authored is authoritative, machine-learned is audited (2026-12-29).** Rohan confirmed
"Person authoritative, machine audited." A PERSON-authored resolution — the person settles a μ⁻ question via `uroboros
answer`, authoring a fence or judging a survivor equivalent — is an authoritative human fact: it writes back into the
contract in slice **5.1** with NO audit (the person IS the authority; the person supplies the intent). A
MACHINE-learned rule — a machine-inferred fence (no person in the loop), a censor, an equivalence, or a model's premise
confirmation — is a generalization: it is admittable only through slice **5.2**'s audit-on-withheld-cases, never in
5.1. This keeps 5.1 self-contained and uncollapsible — the advisor's 2026-12-29 catch: without the line, a fence
writes back and the contract re-converges to "complete" in the 5.1→5.2 window, before the audit that should gate it
exists (the gap-2 collapse, reintroduced). It matches the thesis: the person supplies intent; the machine's
generalizations are audited on withheld cases.

**A witness-less fence is an honest incomplete (2026-12-29).** Rohan chose "Accept it — honest incomplete." Grounded
2026-12-29: an `OUTPUT` cover in the contract is declaration-only (`render_tests` emits `intent_test.source` +
`_derived_tests`, never `covers`), `detective flag --fence` files an unenforced `authored_fence` gap (incomplete), and
ONLY a killing test in `intent_test.source` closes the loop. So a person-authored fence write-back is a PAIR: the
`OUTPUT` cover (the declared must-not + `contract_verdict` consistency) AND an enforcing test built from the survivor's
witness (assert the forbidden output does not occur), which kills the μ⁻ mutant on re-converge. A KILLABLE survivor
has a witness → the test closes the loop clean. A CANDIDATE-EQUIVALENT survivor (the slice-4 unknown — no witness, no
distinguishing input found) cannot get an enforcing test, so fencing it records the must-not (the cover) but leaves
the run honestly INCOMPLETE (`authored_fence` → `functionally_complete` false → `completion_state` incomplete); the
re-converge carries the fence as an obligation that drives the writer, or a later supplied input, to enforce it. A
fence never falsely completes an unenforceable must-not — slice-4's unknown is preserved. (Corollary on mechanism: the
"equivalent" answer — the person judging a μ⁻ survivor harmless — suppresses it via `detective flag` WITHOUT `--fence`
[`equivalents.json`, read back by `classify_survivors`]; the "fence" answer writes the pair into the contract. Both
are person-authored and authoritative per the authorship line; neither is the retired model-`freedom` flag.)

**The vacuous negative channel is complete (2026-12-29).** Rohan chose "Complete — vacuous, substantive σ=0." A
function with no μ⁻ sites — the μ⁻ policy RAN (two_sign on; `policy_id` carries `+neg`) but `filter_categories`
produced zero OUTPUT mutants (the function has no forbiddable output) — has a negative channel that is COMPLETE,
vacuously: the μ⁻ ran and the negative admissible space is genuinely empty, so σ=0 is a substantive conclusion
(orthogonality), not an absence of measurement. It is distinct from μ⁻-never-ran (no `+neg`, or a missing payload),
which stays unknown. So the measured-complete derivation 5.1-U1 uses is: `policy_id` has `+neg` AND no μ⁻-polarity
survivors AND the cert passes → complete, REGARDLESS of the `OUTPUT_` mutant count (zero = vacuous complete; >0
all-killed = measured-empty complete). This avoids stranding output-less functions, which could otherwise never
complete their negative channel. (Overrules the grounding worker's conservative "unknown" recommendation, on the
thesis — a measured empty space is a substantive 0, not an unknown.)

**A person-authored fence is record-only — honest incomplete (2026-12-29).** Rohan chose "Record-only." The 5.1-U2
grounding found that my first spec underspecified the fence apply (my failure, surfaced by the worker's correct stop):
an `OUTPUT` cover is declaration-only (`render_tests` never reads `covers`), `authored_fence` comes ONLY from
`detective flag --fence` (not from a cover), auto-building a killing test from the witness hits five cases Detective
already solves internally (`==`-but-distinct values, receiver-state witnesses, raised originals, JSON-lossy tuple
args, non-literal reprs), and `apply_answers` is pure so it cannot run the flag. The resolved mechanism: when the
person settles a μ⁻ survivor as a **fence**, 5.1-U2 RECORDS the authored must-not — it writes the `OUTPUT` cover into
the contract's negative channel (the spec record, satisfying the 2026-12-26 "write-back into the contract") AND runs
`detective flag --fence` into the project's `.detective/equivalents.json`, which `classify_survivors` reads back on
re-converge → `authored_fence` → `functionally_complete` false → the run is honestly INCOMPLETE (an authored must-not
no test yet enforces). Uniform for killable and witness-less survivors — no hand-built witness-test. The loop still
COMPLETES the common way (measured-empty, 5.1-U1); an authored surviving fence stays honestly incomplete until a test
enforces it (a later, explicit step, not 5.1). The **"equivalent"** answer (the person judges the μ⁻ harmless)
suppresses via `detective flag` WITHOUT `--fence`. The flag executor lives in `answer_command` (NOT the pure
`apply_answers`), keyed off the person's answer — authoritative, no audit (the authorship line).

**The authored fence reaches the measure by crossing to converge, not a flag store (2026-12-29).** Rohan chose "Cross
the contract's fences to converge." The 5.1-U2 grounding found the `detective flag` path unworkable for the loop: the
line runs each converge in a fresh ephemeral per-round workspace (`round_NN`) with its own `.detective/`, nothing
carries it forward, so a flag written at answer time is STRANDED before the revised contract's re-converge (a new
`round_00`); and the flag is keyed to the exact mutation diff, so even if it persisted it would break the moment the
writer re-writes the code on re-converge. So the authored fence crosses to Detective's converge as a DECLARATION from
the contract (the `OUTPUT` covers, operator-keyed): Uroboros passes the contract's authored fences to converge, and
`classify_survivors` marks the matching μ⁻ survivors as `authored_fence`. The contract is the single source — the
cassette-contract thesis (the spec's must-nots cross to the measure) — and it is robust to code changes (operator-
keyed, not diff-keyed). This is a bounded Detective-converge input, so slice 5 DOES touch Detective (correcting the
earlier "5.1 is Uroboros-only" — the loop's persistence needs the seam). The "equivalent" answer (suppress a harmless
μ⁻) is revisited under the same lens in the re-spec — it has the same stranding problem and likely crosses the same
way (a person-declared equivalence on the contract). The lead under-grounded the loop persistence twice; 5.1-U2 is
re-grounded on this direction before re-specking, no third piecemeal attempt.

**Fencing is witness-less only; a killable μ⁻ survivor is a witnessed gap (2027-01-01).** Rohan chose "Witness-less
only; killable is a gap." The B grounding found killable μ⁻ survivors outrank any flag in Detective's classifier
(`equivalents.py:182-183`, `engine.py:4097-4103`) — a demonstrated forbidden output (a witness) is a witnessed gap,
not something record-only fencing can resolve (it would stay `killable`). So person-authored fencing and equivalence
(record-only, via the covers→converge seam) apply to CANDIDATE-EQUIVALENT (no-witness) μ⁻ survivors ONLY; the μ⁻
question offers fence/equivalent only for them. A killable μ⁻ survivor — the forbidden output demonstrably occurs — is
a gap the writer closes with a killing test (the existing daemon `write_tests` path), not a fence. Thesis-coherent (a
demonstrated violation is a gap; a witness-less unknown is fenced) and forced by record-only. `FENCE_VERDICTS`
(`answer.py:50`) narrows from {candidate_equivalent, killable} to {candidate_equivalent}.
