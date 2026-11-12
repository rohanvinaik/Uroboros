# GSE for code: the semantic platform

`uroboros/semantics` is GSE's architecture and theory instantiated for programming briefs rather than English. It is the deterministic route from a prose brief to a typed contract, and it is meant as a general platform for reasoning on communication data, built first for code. This document is its design and its record. [ARCHITECTURE.md](ARCHITECTURE.md) places it in the build (the third stage, item 11), and its modules' docstrings fix its shapes.

## Why it exists

Uroboros already holds its guarantee: no model judges a witness. Exact deciders over the teacher's confirmed premises do. What a contract still needs from a model is its writing. A frontier session translates the brief into functions, dependencies, intent tests and premises. The owner's goal is a contract written on the person's own hardware, and as much of it as possible not written by any model at all: derived from the brief. A 4B model in today's contract writer's seat seated none of the eight example contracts (ARCHITECTURE.md, the third stage, (f)). Much of a contract follows from the brief once it is read: its dependencies, its signatures, its premises, and the intent tests the premises imply. Reading the brief is the gap.

[GSE](https://github.com/rohanvinaik/gse), the owner's geometric semantic encoding, is the principled reader, but it is built for English, and a probe found it could not read a brief. Its lexicon was not the obstacle. GSE has no cardinal numbers, no comparators with inclusivity, no intervals, no refusal and no quantifiers, and its commitment gate commits neither a "must" nor a "refuse". So it turned "If the age is at most 12, the result is 'child'" into an unconditional fact. The answer is not a larger word list. It is GSE's machinery, re-instantiated for the domain of code.

## Lineage

The theory is the owner's, in `rohan-vinaik.github.io/papers/Core Documents/GSE/`:
- `GSE_V2.md`: banks, bipolar dimensions, hierarchies, the Merkle lexicon.
- `GSE_HDC_architecture.md`: word and sentence scales, compositional operators as set operations.
- `GSE_Novel_Contributions.md`: Hadamard and ternary vectors, polarity, the constraint cascade.
- `geometric_frame_semantics_theory_v2.md` and `geometric_frame_semantics_architecture_v2.md`.
- `GFS_IMPLEMENTATION_SPEC_v3.md`.
- `sentence_architecture.md` and `complex_sentence_architecture.md`: the left-to-right state machine, NOT as a sign, a clause as a super-word.
- `numerical_semantics_theory.md` and `pronouns_numbers.md`: numbers are ordinal there; cardinals are deferred.

Where GSE's papers and its live code disagree, GSE's own `docs/ARCHITECTURE.md` governs. It ranks the owner and then the code, and it marks pattern networks and cosine-decided discourse as drift.

The platform is standalone. It imports nothing from GSE's tree, which is mid-rebuild, and it keeps GSE's layer contracts so that it can move into GSE. The owner's English lexicon, when it lands, is read through an adapter as one source among others, with provenance.

## What carries over unchanged

These are the invariants that make it GSE:
- A closed, versioned basis with a fingerprint. Changing it is a migration.
- Ternary values, where zero (asserted orthogonality) is not unknown and a conflict is explicit, never a value.
- Separate scales that stay transparent to one another.
- Geometry for similarity only. Truth is decided by deterministic dispatch on typed labels: "pure Python, order of operations, set theory".
- NOT is a sign carried by an operand, never an operator.
- One left-to-right state machine. A clause is a super-word, read by the same machine recursively.
- One rule per operator: a lexicon entry, a pure function, a frozen predicate and its operand fields.
- Abstain rather than guess.
- Argument swap and clause order are kept distinct, as standing proof obligations.

## What is rebuilt for code

- **The CODE basis.** It is a scale of its own beside GSE's word basis. Its bipolar dimensions are each one dimension with exactly opposite poles:
  - SAME/OTHER (equality)
  - INSIDE/OUTSIDE (membership, in range)
  - GREATER/LESS (order)
  - RETURN/RAISE (accept or refuse)
  - TRUE/FALSE
  - BEFORE/AFTER (sequence)
  - FIRST/LAST
  - WITH/WITHOUT (include, exclude)
  - UPPER/LOWER (case)

  Datum kinds and actions are unipolar. Quantifiers are a middle-anchored ordinal hierarchy, NONE … ALL.
- **The basis as built** (`code-basis/1`): 49 primes in 8 banks, each prime in exactly one bank:
  - DATUM (what a scalar is)
  - QUANTITY (the ordinal hierarchy and its steps)
  - RELATION (every comparator: SAME/OTHER, GREATER/LESS, INSIDE/OUTSIDE, WITH/WITHOUT, so a comparison's signs -1, 0 and +1 are LESS, SAME and GREATER)
  - OUTCOME (RETURN/RAISE)
  - TEXT
  - COLLECTION (containers, positions, sequence, ends)
  - ACTION (read, mutate, call, transform, split, join, strip, sort, merge, count, sum)
  - LOGICAL (MUST, CAN, IF, NOT, TRUE/FALSE)

  Library transforms are compositions, not new primes. `reversed`, for instance, is TRANSFORM with SEQUENCE at its AFTER pole.

  Four departures from GSE's live basis, each justified in `basis.py`:
  - Every prime owns a fixed 32-dimension partition of its bank, rather than `1024 // primes-in-bank`. Every prime then weighs the same in a cosine, whichever bank it is in.
  - The hierarchy is signed steps `HIER_1..3`, rather than `HIER_PLUS` with a count, which no ternary value can hold. The unused steps are asserted zero, so two different levels conflict rather than one narrowing to the other.
  - The steps live in QUANTITY, so a quantifier lies in one bank.
  - Patterns are odd Sylvester–Hadamard rows, which are exactly balanced, rather than row 0.

  Inclusivity is deliberately not a coordinate. It has two values and no degree, and it is exactly whether SAME joins an ORDER pole, which a comparison's sign set already says. A coordinate for it would put a truth condition into the geometry.
- **Typed literals, outside the vector.** GSE's numbers are ordinal everywhere. A brief's numbers are exact, so a numeral, a quoted string or an exception name is a `Literal(value, type)` leaf, never a coordinate.
- **Comparisons as sign sets.** `Comparison(lhs, rhs, signs)` with `signs ⊆ {-1, 0, +1}`: ">" is {+1}, "at least" is {0, +1}, "is" is {0}, "is not" is {-1, +1}. The set is a disjunctive truth condition and is never narrowed, so "at least" can never silently become "more than". An interval is two comparisons, each bound with its own inclusivity.
- **One comparator, its meaning a sign set.** Every comparator word ("below", "at most", "at least", "other than", "65 or older") is the single operator `COMPARE`, carrying its lexicon entry's sign set. The parse records that set on the operator node, and the operator's one function reads it. "at least" and "no less than" are therefore the same rule by construction, and NOT stays a sign: "not at least 65" is `COMPARE {0, +1}` negated, the complement `{-1}`.
- **The two scales kept apart in the lexicon.** An entry's decomposition carries word-scale meaning only: what a term denotes over the basis. Where an operator stands and what part it plays are sentence-scale facts, carried on the operator itself, never encoded in the decomposition. Its position is prefix ("at least 65"), postfix ("65 or older") or infix. Its role is a range's opening word, its link ("through"), its inclusivity, a connective or a quantifier.
- **Meaning and provenance kept apart in a claim.** A claim's key is computed from its predicate alone, so "a negative age" and "an age below 0" are one claim. The words that produced it travel beside it as provenance (a rule's id, its clause), and never enter the key.
- **Terms for what briefs compute:**
  - arithmetic (sums, exact division, rounding);
  - applying a declared function, read through that function's own premises, never its written code;
  - library transforms named in the lexicon (length, strip, lowercase, split at the first `=`, sorted);
  - indexing.
- **The commitment gate for briefs.** GSE's narrative gate files a "must" and a "refuse" as non-committed. That is right for narrative and wrong for a brief, and it is how GSE's conditionals became facts. Here:
  - a deontic MUST, or a plain statement of what the function does, is a committed obligation;
  - a refusal or a MUST NOT is a committed negated obligation;
  - a conditional is committed as a rule, with neither arm committed alone;
  - an abstained or unresolved clause is a hand-back, never an obligation.

## The layers

| Module | Layer | Owns |
|---|---|---|
| `basis` | L0 | The CODE scale: banks, primes, hierarchies, ternary sparse vectors over Hadamard partitions, `FINGERPRINT`. |
| `lexicon` | L1 | Forms, multiword first-class, mapped to decompositions over the basis, with operator metadata and sources, under a Merkle root. |
| `tokens` | L2 | Prose to typed tokens with exact spans: numbers, strings, exception names, declared inputs and functions. |
| `parse` | L3 | One left-to-right state machine producing atoms, operators with their sign, clauses, linked clauses (IMPLIES, UNLESS, OTHERWISE, AND, OR, EACH), and unread spans with a refusal code. |
| `predicates` | L4 | The frozen predicate and term types, and `OPERAND_FIELDS`, the one recursion map. |
| `operators` | L4 | One pure function per operator label: the only place that label's meaning lives. |
| `claims` | L5 | Propositions with their commitments, and claim keys. |
| `emit` | L6 | Committed claims to a function's contract parts: premises, domain, frame. Anything not read is refused by its exact span. |
| `read` | entry | `read(prose, frame) -> Reading`, with a trace whose hash makes a reading reproducible. |

## How a reading is checked

A reading counts only when it agrees with the author's premises. Until the third stage removes the author, the platform is a second, independent translator, and the two must agree:
- **Rules** are compared by mutual entailment through the exact rule decider (`premises._reading`). Every rule the brief states must be entailed by the premises, and no rule of the premises may meet a rule of the reading that decides another outcome.
- **Relations** are compared by evaluating both references over the derived sample (item 12) in the sandbox.

Any disagreement is `premises:reading_differs`, which the authoring gate reports and `seat` refuses.

## The local model's place

GSE's discipline: a bounded model answers one typed question at a time, and only where the deterministic layers abstain. Examples are an unknown word's decomposition over the basis, or a finite choice such as which archetype a loop is. Its answer is rechecked under closure, and an abstention stays distinct from a zero. Contract writing then becomes what code writing already is in Uroboros: typed holes in a structure the platform derives, filled under a schema enforced while decoding, and checked before use.

## Extending it

- **An operator** is four things, added together:
  - a lexicon entry (its forms and its `Operator(label, arity, signs)`);
  - a pure function in `operators.OPERATIONS`;
  - the predicate it produces;
  - that predicate's `OPERAND_FIELDS` row.

  It also needs tests, including the argument-swap obligation.
- **A prime** is a basis migration. It changes `FINGERPRINT`, and every lexicon entry built against the old basis is re-checked. Add one when two briefs that need different contracts collapse to the same claim keys.
- **A register** (a class of sentences, such as arithmetic) lands only after the platform keeps parity with the brief reader. It is measured by the read/refused table on the eight example briefs and by agreement with their authored premises.

## Status

| | |
|---|---|
| Interfaces | Frozen, commit `ca4c493`. |
| Milestone 1: parity | **Reached.** The brief reader's grammar is ported into the layers. `semantics.read` reproduces `brief.reading` exactly (outcome, premises, refused spans and codes, non-bearing spans) on all of these, with no mismatch: <ul><li>the 220 inputs the brief reader's own suite exercises</li><li>the twelve functions of the eight example briefs</li><li>16 edge cases the suite never reaches</li><li>1,500 seeded mutants inside the suite</li><li>about 165,000 fuzzed mutants outside it</li></ul> The standing obligations are pinned: argument swap and clause order give different claim keys, the same meaning in other words gives the same key, and the same input gives the same trace hash. `tests/test_semantics_parity.py`. |
| The CODE basis | Built: `code-basis/1`, 49 primes, exact orthogonality and opposition, its fingerprint pinned by its tests. |
| Registers after parity | Mapped from the brief reader's refused spans: arithmetic terms, applying a declared function, lengths and indices, library transforms, two-input comparisons, domain sentences. Not started. |
| The owner's lexicon | Read through an adapter when it lands. |
| Placement, as built | Which refusal wins depends on what the document has already read and refused, so state lives where state is: <ul><li>`parse` holds the grammar as pure syntax and stops at the first phrase it cannot read, leaving an `Unread` there;</li><li>`claims` walks the statements in order, with the type checks, subject binding, satisfiability, the commitment gate and the complements ("otherwise", "anything else");</li><li>`emit` only renders.</li></ul> A decimal literal is the float its text reads as, made where the term is built. That keeps a rule and its complement computing the same boundary. |
| Measured | Parity, above. Unknown (d), the read/refused table on the eight briefs as the registers grow, is next. |
