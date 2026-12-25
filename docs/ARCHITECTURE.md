# Uroboros — the idea, and the architecture it dictates

This document holds the whole idea of the project and the specification we build from it. It is written to
be understood first and built from second. The detailed, task-by-task specification is assembled beneath
this foundation as we spec the project out to implement it completely; the older documents are retired as
this supersedes them. (The previous build-record version of this file is in git history.)

## What Uroboros is

A person says what a program must do, in their own words. Uroboros does the engineering between that request
and working, checked code, and it does it as an explicit, inspectable process rather than a black box. It
reads the request into meaning, turns the meaning into a precise specification, has a small local model
propose the code, and checks that code against the specification — settling with the person only the things
their words genuinely left open. At every step you can read exactly why it did what it did.

## The one idea: a semantic operator

The system is organized around a single kind of thing, the **semantic operator**: an **atomic element of
meaning** — one indivisible piece of what a task means. The logic of the whole system is these elements and
the ways they combine, and nothing else. It is deliberately *not* a deep, hand-built nest of special cases
with meaning scattered through it.

The force of the idea is that the *same* atomic element of meaning appears at three points on the journey
from a request to a running program, in three roles:

1. **It enters as understanding.** At the front, a piece of the person's literal intent is read symbolically
   out of their words. "Customers over 65" becomes a definite comparison; "at most ten characters" becomes a
   definite bound on length. The element of meaning is recognized here.
2. **It becomes a requirement.** That same element then takes its place in a formal specification — a stated
   constraint the finished program must satisfy.
3. **It becomes a gate.** And that same element, at the end, is the yardstick: a candidate implementation's
   output is held up against it to decide whether the implementation is correct.

One element, three roles — understood, then required, then checked — the same thing carried the whole length
of the arc, not three separate mechanisms that happen to resemble one another. This is why a capability can
be added or removed cleanly: you insert or eject a single atomic element, and it carries through all three
roles at once. That clean insert-and-eject is what keeps the system from becoming spaghetti, and it is also
why the design is language-agnostic — the elements and the way they are arranged are the same whether the
program is written in Python, Rust, or C++; only the rendering inside each element changes.

## Organized by meaning

The organizing principle is the one SICP names for how code is written, turned onto meaning instead of onto
Lisp. The code is written **flat**, not nested into a pile. Each module stays inside a **single semantic
domain**. Everything that gets measured and computed is grouped **by what it means**. The atomic elements of
meaning are the axis the whole system is laid out along — they are the organization itself, not a layer set
on top of a program arranged some other way.

## Where the intelligence actually is

The intelligence is in this arrangement, not in the model. A small local model proposes code into one
bounded, typed opening at a time; the deterministic machinery settles everything that can be settled; and
the person settles only what their request genuinely left open. A deliberately simple model is the right
one, not a compromise: with little room to generate confident guesses about what signals "really" mean, it
engages the problem mechanically, and the act of mechanically engaging the explicit requirements is more
correct than thinking about what they might mean. The meaning the model works against is rendered as
ordinary Python, never a second invented language, so what is pinned and checked is plain and readable.

This is "Detective, mechanized": the existing tools already do, for written code, the thing Uroboros does for
meaning — they take a function, surface every behavior its tests leave open, and name what can and cannot be
known. Uroboros runs that same discipline one level up, over the request's meaning, with the person as the
authority on the one thing no measurement can settle — which reading was actually intended.

## Who holds what

The person owns what the program is for and which failures it must expose. The reader turns their words into
meaning. The local model proposes, and judges where judgment is allowed, but never judges its own work. The
compiler and runtime observe what actually happens, independent of any model. The measuring engine
(Detective over Wesker) establishes which distinctions are pinned and names the next move. And where the
request genuinely leaves a behavior open, the system asks the person rather than guessing.

## The formal backing

The complete, formal version of this thesis is the significance-weighting work; it is what the three
projects — Uroboros, Detective, Wesker — were built to instantiate, and it is the account the specification
is measured against. It gives the precise form of the gate role (what correct output is checked against), of
how atomic elements of meaning combine, and of the case that matters most here: when two elements are
genuinely intertwined — a piece of logic needs both, or tellingly needs only one — their constructive or
destructive interference is itself information, in the way set theory and conditional reasoning make that
precise.

---

## The specification (built out beneath this)

What follows this foundation, as it is written, is the specification proper: the actual set of atomic
elements of meaning the system affords (drawn from what the base already does, not invented), how each is
read at the front, formalized in the middle, and gated at the end, how the existing base is reorganized
around them, and the whole broken into single tasks a builder can execute without deciding anything. Each
part is grounded in the owner's sources before it is written, reviewed against his words, probed once with a
builder-tier worker, and audited — so it cannot drift from the idea above.

## The atomic elements of meaning, and their three roles

The base already carries a fixed vocabulary of meaning-shapes (`semantics/predicates.py`). Read through the
SICP lens the idea names, they fall into three kinds — and keeping them apart matters, because only the first
kind are the atomic elements:

- **The atomic elements** — the indivisible distinctions a request can make. A **comparison** (a value stands
  in a relation to another: "over 65", "at most ten characters"; `Comparison`). A **membership** (something
  is or isn't in a collection: "contains a '-'"; `Membership`). A **quantification** (a claim ranges over a
  collection: "any line of x is refused"; `Quantified`, today only in narrow forms). A **property** of a
  value or of a function applied to an input ("the result is an integer"; "f refuses x"; `TypeAssertion`). A
  **returned value** (`Outcome`). A **refusal** (the function raises; `Refusal`). And the **arithmetic** a
  value is computed by (`Arithmetic`).
- **The means of combination** — how elements are joined, not elements themselves: **and / or / not**
  (`Conjunction`, `Disjunction`, `Negation`); a **condition** that gates an element ("if the span is
  reversed"; `Conditional`); and a **range**, which is itself two comparisons joined ("between 1 and 17";
  `Interval` is a low comparison and a high comparison — `claims` splits it into its two bound-conditions,
  and `emit` renders a held one whole as a chained comparison).
- **The operands** elements range over — a literal, an input, an applied function, an index (`Literal`,
  `Var`, `Apply`, `Index`).

Two shapes the vocabulary names but the base does not carry. An **obligation** — a deontic *must* / *must
not* (`Obligation`) — has no reader, no rendering and no gate; it is only a shell. And `Equality` is used
only narrowly: to record a definition, and to check a rounding example against the tie rule — a plain "equal
to" is read as a comparison, and nothing renders an `Equality`. My reading is that the obligation will have
to be built out, because the end role (the gate for what a correct output must and must not do) is a
permission structure, and the significance-weighting account rests on which actions a state permits — but a
new reader for "must / must not" cuts against "refactor the living base, keep the core fixed," so this is
flagged for you to confirm, not settled (see the two open points below).

Each element's three roles, **as the base runs them today**:

- **Read (front).** A phrase is read into an element by one *or more* small reading rules — a lexicon
  operator (e.g. `COMPARE`, with its word-forms, arity and which sides of the line it means), the sign words,
  hard-wired parser rules (length, divisibility, membership), or the separate Python-notation reader —
  chosen by which *register* of language is in play. The registers are `two_inputs`, `domains`, `arithmetic`,
  `apply`, `transforms` and `discourse`, over a first register of comparators, ranges, signs, quantifiers,
  outcomes and connectives. One element, such as a comparison, is read by several of these.
- **Formalize (middle).** `emit` renders the reading into premises. A constraint simple enough — one input
  against a constant, giving a literal result — becomes a **rule** (a triple: `input, relation, constant →
  returns/raises`); otherwise it becomes a **relation** (an ordinary Python expression that must hold). There
  are a few further forms: a closed list of declared outcomes, a domain, and obligations the base can state
  but not observe. Where the premises pin the result everywhere, those same premises render as the function's
  meaning in plain Python; where they do not, that rendering is refused with a stated reason.
- **Gate (end).** A candidate's output is checked against those premises, never against the meaning-shapes
  themselves — and the check is **generic, not per-element**: a rule is decided by entailment over the pinned
  call, a relation is evaluated in a sandbox against the observed result, and the judge is the premises, never
  a model. The base has no decider keyed to a particular element.

**The reorganization the idea asks for.** Today an element's three roles are scattered — read in the lexicon
and parser, formalized in `emit`, gated generically in the premises and junction — and the base organizes the
reading by *register* (a semantic domain such as arithmetic or transforms), not by element. The idea —
"bring the logic down to its actual elements" — asks for something finer: each atomic element of meaning
collected into one flat module that owns all three of its roles, so that adding or removing an element is
inserting or ejecting that one module. That single move is the cassette, and it is what makes the design
language-agnostic: the element and its three roles are the invariant; only the rendering inside each changes
between Python, Rust or C++.

The two structural points are confirmed: a module is one atomic element of meaning (not a register), and the
obligation (the deontic *must* / *must not*) is built out as a new element of the same shape. *(The element
account above is grounded in `semantics/predicates.py`, `lexicon.py`, `operators.py`, `parse.py`, `emit.py`
and `harness/premises.py`, `junction.py`, `entail.py`, plus the registers in the older `SEMANTICS.md`; traced
in `/tmp/uro_extract/ground/three-roles.md`.)*

## The build

The idea above dictates the build: reorganize the base so each atomic element of meaning becomes one flat
module owning its three roles — read, formalize, gate — as a series of **small, behavior-preserving
consolidation tasks**, one tiny task per duplication or consolidation, element by element, with the obligation
built out last. The comparison element is the worked pilot. The full task-by-task breakdown lives in
[BUILD.md](BUILD.md).
