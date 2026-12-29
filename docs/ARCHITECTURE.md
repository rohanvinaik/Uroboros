# Uroboros architecture — the σ(P, μ±) apparatus

This is the design. The idea it serves is in [THESIS.md](THESIS.md); the decisions behind it are recorded,
dated and verbatim, in [rulings.md](rulings.md). Its formal backing is four papers by the author, and they form
a lineage, not four equal pillars: the **Specification Complexity dissertation (SC)** is the controlling
reference; the revised **Significance Weighting (SW)** governs access and consolidation; **What a Mutation
Regime Can Know (KN)** gives the output-mutation boundary; and **Negative Specification (NS)** supplies the
two-sign engineering construction wherever its claims survive the later results (`rulings.md`, 2026-12-26).
Citations below give the real section and, where a claim is load-bearing, the verbatim words; a construct that
is the author's, not a paper's, is marked `[ADD]`. The build is specified task by task in [BUILD.md](BUILD.md)
and run as the SquishOS spec-driven, many-agent process. Run evidence from the earlier line lives in the
experiment directories.

This is a **wholesale re-aim** (`rulings.md`, 2026-12-25): the repo is rebuilt as the real apparatus of the
papers, nothing sacred, the construction itself the proof. The earlier positive-reader element refactor is
retired; what survives is named in *The base*.

## 1. The lineage: one information-theoretic body

Wesker, Detective and Uroboros are one lineage, implementing the same information-theoretic space at three
levels, and the names carry the thesis (`rulings.md`).

- **Wesker** *weaponizes* mutation: it turns perturbation from a random, messy process into directed
  evolutionary pressure, purging the accidental until only the hardest, cleanest form of a function remains.
  In this apparatus that is **mutation as selection pressure** toward the consolidated form (§6.6).
- **Detective** is the investigator over that landscape: it reads the evidence the mutations leave — what died,
  what survived — and deduces what the information space says is true, in a domain whose rules are not given
  but must be engaged dynamically (the `converge` loop, reading its own typed findings and acting on them).
  That is the **σ reading and the typed survivor residual**.
- **Uroboros** is that same investigation **mechanized** — autonomous and distributed: a tiny agent carrying
  the thesis's intent, inhabiting each unit of code and driving it to its complete two-sign teaching set and
  its consolidated form. "Detective mechanized." It is not a layer *over* the engine; it is the engine's own
  process, automated and scaled, one agent per organism.

The apparatus **drives** Wesker (the mutation universe, μ±) and Detective (the investigation) and **is** their
mechanization into the autonomous per-unit agent. It re-implements none of the information theory and is no
mere shell: it is the same space, one level up.

## 2. The object: σ, and contract-relative adequacy

Everything moves one quantity, but the goal is not to pin a function to a single implementation — that would be
over-specification (§4). The goal is **contract-relative adequacy**: drive the surviving behaviors down to the
*authored-admissible* set, excluding everything forbidden while keeping every legitimate alternative alive.

The dissertation states this exactly. The allowed answers are a set-valued map A: Z → 𝒫(𝒜); for a record o
with fiber V_o, the common permissible answer is C_r(o) = ⋂_{z∈V_o} A(z), and a suite is **adequate exactly
when C_r(o) ≠ ∅ on every realized fiber** (SC §2.1, §9.1: "A common action suffices exactly when
⋂_{z∈V_o}A(z) ≠ ∅"). Equivalently, a suite is adequate for a common-action purpose **exactly when it splits
every inclusion-minimal incompatible group** — a group G being incompatible when ⋂_{x∈G} A(x) = ∅ (SC §2.1;
SW §13.4). Adequacy "is consequently relative to the contract as well as to the operators that probe it"
(SC §5.1), and the paper's own example is ours: "when every nonempty placeholder is admissible, demanding the
original character would exclude behavior outside the author's stated obligation" (SC §5.1). Survivors need
only share a common allowed answer; they need not collapse to one state. This is principled abstention (§4) in
its formal form.

The **specification complexity** σ(P, μ) is "the minimum cardinality of such a suite" (SC §2.1) — the fewest
observations achieving adequacy — and it equals the teaching dimension, σ(P,μ) = TD(sem(P); H_{P,μ}) (SC
Thm 2.7). σ is a **number for a fixed specification problem, not a range**: what varies is the problem. Adding
rivals under a fixed observer "can only increase the minimum or leave it equal" (SC §2.1), so a *family* of
nested specification problems — the positive-spec intent minimum (the stated job working once on the happy
path) as its smallest member, the full two-sign problem larger — gives a family of minima, weakly increasing.
The happy-path suite is the σ of the smallest problem, **not** an intrinsic lower bound on a larger one `[ADD:
corrects the earlier "σ is a range" framing]`. The apparatus reports the observed σ̂ distinct from the
intrinsic σ — "there is no general one-sided comparison once both the rows and columns have been restricted"
(SC §2.1) — and keeps every undischarged candidate-equivalent explicitly `UNPROVEN`, never folded into a zero.
Computing the exact minimum is set cover (NP-hard); σ̂ is reached greedily.

## 3. The two signs, and why both are load-bearing

A mutation policy has a **sign**, assigned by the axis it probes. The **positive** policy μ probes the
computation (swap an operator, shift a boundary — a variant implementation). The **negative** policy μ⁻ probes
forbidden output: an output operator p: R → R with footprint Mov(p) = {r : p(r) ≠ r} (KN §2; SC §3.2; NS §3).
μ± = μ ∪ μ⁻, and a full score for the union requires tests on **both** signs.

The two signs are **information-theoretically isolated** — non-redundant — in the domain this apparatus works
in: there exist equivalent construct choices (sem(c₁) ≡ sem(c₂), invisible to the positive channel) that differ
in the negative channel (NS Thm 5.2, the `x + y` vs `(3x+3y)/3` divide-by-zero witness; the process-calculus
form is may/must testing, provably incomparable). That witness is **construct-dependent** — the difference is a
denominator in the *implementation*, observed as an exception, not a pure output-recoding `p∘f` — and is named
as such, with its observation model, so it is not mistaken for a plain fixed-operator witness. A general-case
objection holds that for extensionally equal functions any fixed output operator agrees (p∘f₁ = p∘f₂), so
isolation cannot be universal; that objection is theoretically valid but **unnecessary and invalid in the
specific** — Python, coding, intent-from-code are typed, formal, bounded semantic domains, and the isolation is
a genuine finding of generality given the qualifications that hold there (`rulings.md`, 2026-12-26). The claim
is scoped to that domain; it is not weakened.

**μ⁻ is a new kind of probe, not a new source of intent** (`rulings.md`, 2026-12-26). Generating its candidate
fences is mechanical and legitimate — the family is NS Def. 11.8's, typed by Forks 1/2 (Def. 11.10), and Remark
11.9b records that the universal sub-family *is* extreme mutation, established practice; generation is **not**
the channel collapse. What the negative channel must not do is *manufacture* intent: a μ⁻ perturbation is a
candidate MUST-NOT, and where the record underdetermines whether a surviving candidate is forbidden or
admissible, the teacher settles it (§4, the triage). The two policies contribute different obligations and one
assertion may discharge both, counted once in σ̂ (§2). The current base's `teaching._never` is therefore **not**
the collapse its earlier framing named: it reads confirmed premises and emits fence *names* without ever running
a perturbation — a premise-entailment compiler, not the μ⁻ measurement (see *The base*).

μ⁻'s family Π is indexed by codomain type, each perturbation fencing one MUST-NOT (NS §11.8): the universal
sub-family (output must exist; must depend on the input; must be a non-trivial transform) and type-conditional
families (numeric, string, container, structured, ordered, effect). Realization is Wesker's: Form A (a
return-site AST rewrite, return-total) and Form B (a runtime wrapper reaching the non-return codomain), typed
in two forks — Fork 1 always-applicable, Fork 2 sampled from observed returns (NS §11). **Reach is not
uniform**, and the architecture does not pretend it is (§6.1): the footprint adequacy theorem covers only
uniform total output recoding, and a sampled applicability is not a proof of exhaustiveness.

## 4. The behavioral degrees of freedom: a protected ternary

The behavior of f projects onto a **ternary** (`rulings.md`): each degree of freedom is **+** (a *must*, pinned
by the positive sign), **−** (a *must-not*, pinned by the negative fence), or **0** (*open*). These are not a
line with 0 in the middle: the two signs are one axis — the isolated + and − channels of §3 — and **0 is
orthogonal to it**, a first-class state, "open, and must stay open," never the mere absence of a claim (NS §4,
DOF⁰ = "the residual on which no intent of either sign has a claim ... every value consistent with DOF⁺ ∪ DOF⁻
is admissible").

**0 is principled abstention, and it is protected.** An unpinned behavior is one of two things: a required edge
case not yet written — intent that *does* exist (free shipping exactly at the limit, the round-half break at
0.5) — or a behavior deliberately left open, where pinning it is a **violation** ("free above X" licenses no
fence "free from X to ∞, never charge again"). So the apparatus's default is **abstention**, and
**over-specification is a first-class failure**, guarded as hard as an unkilled mutant. The μ⁻ family *generates*
candidate fences mechanically (§3); the guard against over-specification is **the triage, not a refusal to
generate**: a surviving candidate becomes a fence only when the teacher marks it `invalid`, and a candidate the
intent leaves open is marked `valid/equivalent` (admissible) — the move that keeps "free above X" from hardening
into "never charge above X" (NS Def. 12.1; `rulings.md`, 2026-12-26). The fence is thus mechanically *proposed*
and teacher-*confirmed*, never manufactured from the positive floor.

**Resolution status is a separate axis from the ternary.** A survivor is a *proposed* reading until confirmed —
"a proposed premise and a confirmed teaching constraint occupy different places in a specification … the
proposed premise retains that status until confirmed independently" (SC §3.3). So an **unresolved** survivor
(the applicable state not yet established) is distinct from a **confirmed-0** (deliberately open): the first
*blocks* a claim that the contract is complete; the second is *protected* against accidental pinning. The
default on first sight is unresolved-and-abstaining, not a stamped 0 `[ADD: separates status from state, on
SC §3.3; corrects the earlier "0 by default"]`.

**The open specification is the problem space.** DOF⁰ — the 0 region, bounded by the two authored fences — is
not merely a free interior to fill; it is the space reasoning is done *on* (`rulings.md`). Reasoning works
against the open dimensions, with the shape of what is open as the problem space. That is what makes
problem-solving structural rather than vibes-pinned, and what keeps a later change from shattering against an
arbitrary pin.

**The typed residual.** A surviving mutant is diagnosed into named classes, kept separate — dead site,
locally-equivalent, masked change, premise-conditional, candidate-equivalent (no witness, no proof, open), and
separately missing assertions, bounded unknowns, inconsistent premises (SC §3.3; KN §10). Each survivor carries
its sign (polarity) and its resolution status. This is what Detective's investigation produces and the triage
consumes.

## 5. The automation boundary and the confirmation guard

The person enters at exactly one place — the teaching set — and no tooling removes the dependency (NS Thm 6.2,
the **automation boundary**). The formal mechanism is record-insufficiency, which is the same boundary stated
exactly: when the common-answer intersection fails on a world fiber, ⋂_{z∈V_o} A(z) = ∅, "no observation that
factors through w can resolve it" (SC §9.1), and — by the indistinguishability lemma and data processing — "a
derivation from the same record cannot repair the collision" (SC §6.3). A new observation is required, and the
record is the author's: its insufficiency *is* the absence of an authored distinction (`rulings.md`,
2026-12-26). The teaching dimension can be computed from a truth table, but the truth table is the author's to
supply; that is not a loophole in the boundary but its content.

The guard that keeps the author irreplaceable there is information-theoretic: if a label T is a deterministic
function of (K, Y), then I(X; T | K, Y) = 0 (SC §6.3, verbatim; SW §14, `derived_record_same_fibers`: "the
appended value cannot distinguish any cases that z could not distinguish"). A self-derived answer is never
evidence; every datum carries a **provenance trace**, and only a label whose law depends on what remains
unresolved — the author's decision, a reference implementation, an independently supplied contract, an
authoritative external observation — counts. (A reference implementation's output is a *characterization*
label; its authority over *intended* behavior must be established separately — §6.5.)

## 6. The modules

Each module names the construct it realizes and the engine it drives.

1. **Mutation universe (drives Wesker).** μ (positive) and μ⁻ (negative, Π by codomain type, Forms A/B,
   Forks 1/2), under value-specification precedence (an assertion kill pins the value and is final; a crash
   kill is provisional). The real negative sign lives here, not a derivation of the positive. **It carries
   honest reach contracts:** for uniform total output recoding, the detector-adequacy criterion
   `∀t∈Γ ∀b∈t ∃s∈Π : b∈s⊆t`, which gives σ(P,Γ) ≤ σ(P,Π) (SC §3.2, "adequacy-complete"); the other mechanisms
   (single-return-site, return-an-input, return-previous, suppress-yield, modify-state, inject-exception) each
   carry their own applicability obligations, and observed return types establish applicability only for the
   observed cases — "better to carry the admitted types as data … than to treat observation as a proof of type
   exhaustiveness" (SC §5.1). The family runs; the certification claim is only as wide as the adequacy check
   establishes. [KN §2; SC §3.2, §5.1; NS §3, §11]
2. **σ-investigation (drives Detective), with the SW routing.** `converge`: run the two-sign universe, read
   the typed finding, add the input or killing test it names, iterate to adequacy or a named stall; produce σ̂
   and the typed survivor residual with its `UNPROVEN` candidates (SC §2.1, §7.1; the Detective protocol). This
   module also owns the **region diagnosis** that is the information-theoretic mechanization of Detective: the
   obligations split I ⊆ J ⊆ L ⊆ R ⊆ P — initially-split ⊆ this-run-achieved ⊆ accessible-within-budget ⊆
   record-distinguishable ⊆ all-declared (SW §10) — with the exact identity I_solve = I_ind + I_blocked + I_ext
   over W(P∖I), W(L∖I), W(R∖L), W(P∖R) (SW §12). The residual regions route the agent's next move `[ADD: the
   routing rule is the author's use of the regions, not stated in SW]`: L∖J (a search or computation shortfall,
   SW §10/§12) → keep searching or use a witness; R∖L (in the record, outside permitted operations or budget)
   → improve the instrument or budget; P∖R (needs an admissible extension) → raise a question to the author.
   These are mathematically distinct failures; a failed search does not establish which region an obligation
   occupies, so an unestablished membership stays unresolved (§4).
3. **Positive-sign authoring (the repurposed reader).** The brief becomes DOF⁺ — the grounded "returns y on x"
   requirements — through the existing semantic reader, demoted from the center to one input of σ. [base]
4. **Triage and raising (the human surface).** The *finite* two-sign survivor set is partitioned by the person
   into **contractually admissible** (authorized variation — which does *not* require proving semantic
   equivalence; the four relations stay distinct, THESIS) and **forbidden** (a μ⁻/censor fence). The un-triaged
   region is the high-entropy signal that *asks* the person. Idiom may propose a partition but **never gates**;
   a proposed entry stays `candidate — UNPROVEN` until a distinguishing input or an authored decision disposes
   it. **Censors** are population-derived forbidden pairs, kept as governance only if spine-sourced and still
   plural, but their warrant is SW §14, not retained-plurality itself: "independent" means the evidence "did
   not inherit the proposed conclusion … it does not mean statistical independence," retaining two readings
   "does not guarantee informative observations," and a truthful final observation may legitimately remove the
   last rival (SW §14). That no observed caller supplies `None` is evidence about the observed population, not a
   prohibition in the intended contract `[ADD]`. The confirmation guard (§5) is enforced here. This replaces the
   judge seat's model-supplied `freedom`/equivalence answers, which slice 4 (Task U1) has removed from the code.
5. **Free-interior synthesis and the agent-tail (Uroboros proper).** The model fills DOF⁰ — oracle-free where
   the search is decidable — as a schema-constrained tail invoked at the single membership-query branch (input
   synthesis). Progress is **not one scalar**: the module keeps separate the newly-discharged obligations, the
   reduction in remaining minimum certificate cost s_i (SC §7.1: "s_i−1 ≤ s_{i+1} ≤ s_i … a query can eliminate
   many rivals yet leave s_i unchanged"; the six-column greedy 3-vs-2 example, SW §5), and the candidate
   generation/verification costs. A synthesized input is a membership query; the trusted response is the
   membership answer; **running the implementation yields a characterization label whose authority over intent
   is established separately** (§5). The σ-gap guides but does not alone certify a learner — the greedy result
   is an exact learner only where the singleton-cover feasibility is established (SC §7.1, App A.6), and cannot
   by itself carry the strong NS §13 interpretation. The model sits behind a **clean replaceable interface**:
   qwen 3.5-4B now; the classical, law-driven SoM agent later, by clean A/B (`rulings.md`). The
   per-organism autonomous fleet is Def 13.6's horizon.
6. **Contract-preserving consolidation.** Once two-sign-adequate, the survivor is consolidated to preserve the
   contract and every legitimate future implementation. The composition bound σ(A∘B) ≤ σ(A) + σ(B) + γ holds
   under the stated transport assumptions (B surjective, A injective), with γ the minimum witness cost of the
   designated extra interface rivals, 0 ≤ γ ≤ |E|; "an exact equality between the composite count and the sum
   is not claimed" (SC §7.3, App B.2). A *canonical* σ+γ-minimal representative is a **research objective, not
   an established result**: semantic equivalence alone does not preserve mutation neighborhoods, equal σ does
   not establish identical obligations, and greedy deletion gives an irredundant set, not a minimum one. The
   working guarantee is SW §17's **future-answer preservation** — two representations' minimal witness families
   "agree for every label if and only if their answers agree for every label on every subset of U"
   (`forget_iff_same_futures`), and under budget, "each system can match every derivation of the other at equal
   or lower cost" (`forget_budget_iff`) — for monotone predicates only (SW §17). That is exactly what protects
   the deliberately-open dimensions: an arbitrary decision today must not destroy a legitimate implementation
   tomorrow. [SC §7.3; SW §17; Detective's `decompose`]
7. **The two-sign certificate.** Decidability is necessary but **not sufficient**: the certificate must also
   establish that the relevant question was decided successfully, since even a finite domain can have an
   incomplete operator family, an inaccurate contract or an inadequate oracle `[ADD]`. It records purpose and
   permitted variation, domain, the obligation inventory (required / forbidden / protected-open), the mutation
   policy and its reach, the observation model, the detector adequacy evidence, the witnesses with provenance,
   the residual (unresolved equivalences, missing intent, bounded unknowns, inaccessible witnesses), the
   preservation evidence (legitimate alternatives still admissible), and the cost. It differentiates the
   strongest permitted conclusion `[ADD, four tiers]`: observed mutation adequacy; policy-relative
   identification; contract-relative adequacy with protected freedom; exhaustive correctness against an
   independently established contract. A finite domain with decidable equivalence admits an exhaustive
   behavioral certificate, and restricted infinite-domain classes "can still admit decidable equivalence"
   (SC §3.3); the qualifier is decidability-and-adequacy, never tool maturity.

## 7. The build method

The refactor runs as the SquishOS spec-driven, many-agent process
(`ops/agents/reference/spec-driven-build.md`), and the full thesis is built — no construct withheld for want of
a prior formal proof, the construction itself the proof; only the certificates keep the papers' honest
decidability-and-adequacy qualifier. Phase 1 (read) is done: the extracts and the citation verifications are in
`/tmp/uro_extract/ground/`. Phase 2 writes the task-by-task spec in `BUILD.md`, module by module, every
statement traced to a verified paper quote or marked `[ADD]`. Phase 3 probes each brief once with a small-tier
worker. The build runs one worktree per task from `main` — build (small tier), lead baseline gate,
cross-review by a different model, lead arbitration against the brief, one commit per task. The lead holds the
thesis, the spec, and full-spec acceptance; it writes no component. The review's **acceptance cases** — the two
admissible placeholders preserved against the empty one, unresolved-vs-open kept distinct, a ternary return
refusing absolute output adequacy, equivalent arithmetic under uniform output mutation reporting identical
output behavior, a self-generated expected result permitting characterization but not intent confirmation, the
six-obligation coverage-vs-certificate-cost case, equal σ with different witness families refusing certificate
equivalence, a finite domain with incomplete operator reach refusing an exhaustive certificate — are mandatory
system-level tests, each a small finite example with an exact expected outcome `[ADD: from the Astra review]`.

## 8. The base

- **Retired:** the "coding conversation" contract-and-writer framing as the center; the judge seat's
  model-supplied `freedom`/equivalence answers (removed from the code in slice 4, Task U1; the teacher's triage done by a model, §5). The semantic-operator
  element refactor (comparison, membership) is subsumed — clean, committed, left in history, not extended.
- **Repurposed:** the semantic reader, demoted to positive-sign authoring (module 3); the Detective/Wesker
  subprocess bridge, deepened from a `--two-sign` flag into driving the real two-sign universe (modules 1–2);
  `sigma.py`, from a number into the σ̂ reading with its `UNPROVEN` channel and the region diagnosis (module 2);
  the writer's typed-hole filling, into the DOF⁰ agent-tail behind the replaceable interface (module 5);
  **`teaching._never`**, from a mis-named "faked negative channel" into what it actually is — a compiler of the
  fences a *confirmed premise entails* (zero information conditional on the premises, §5), its two defects fixed
  in B1 (`4c1064d0`): the `type` branch had fired on any `isinstance`, including one on an input; `operations()`
  had conflated an empty `never` with "derived nothing". The negative *channel* is not this compiler: it is the
  μ⁻ run (module 1) whose surviving candidates the triage (module 4) dispositions (`rulings.md`, 2026-12-26).
