# GSE for code: the semantic platform

The semantic platform gives the coding loop its typed roles, relations,
scope and explicit limits. Use those objects in framing, design,
construction, observation and revision, projecting each checked decision
both to enforcement and to its human or model recipient. The registers
and routes below identify the current lowerings. [Overhaul specification](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#the-interwoven-compiler-and-writer-loop)

`uroboros/semantics` adapts the geometric semantic encoding architecture to
programming briefs. It compiles supported prose into typed claims with exact
source spans. The [architecture](ARCHITECTURE.md) follows the current callers.
The [semantic operator language](SEMANTIC_OPERATORS.md) works with authorized
relations, alternatives and observations after framing and confirmation.

The semantic reader carries information from the person's words into a
form that later stages can use. A supported clause names its provenance,
role bindings and scope. Confirmed constraints must reach every dependent
judgment with the authority needed to judge both required and forbidden
outcomes and any allowed alternatives. Unsupported clauses, ambiguity and
conflicting premises remain explicit. An observed Python result can
distinguish proposed readings, while the original source and its independent
review determine which reading can govern. [Build specification](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#evidence-propagation-across-the-build)

## Why it exists

A supported brief can settle interfaces, operand roles, decision regions,
obligations and parts of a construction before Python is generated. Encoding
those commitments makes the local writer's task smaller and gives the system
an independent basis for judging the resulting code.

`authoring.draft` uses the reader to propose premises from the declarations
and prose. Independent review checks an exact restatement against its source.
`authoring.finalize` derives supported checks and scaffolds. The same semantic
reader participates in the authoring gate for seated contracts. Refusals
identify what the current register could not establish.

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

A framed brief and an existing authored contract now pass through the same GSE reader. `authoring.draft` reads the complete prose with the declared input types and function names. An unread span prevents a runnable draft. The local confirmer reviews the restatement in a separate call. At finalization, and whenever an authored contract passes the authoring gate, `premises._reading` rereads each function with its actual dependency scope. It compares the two sets of premises before inspecting any implementation.

| Outcome | Warrant and consequence |
|---|---|
| `matched` | The comparison establishes the obligations stated in the supported reading. An author may add a rule where the brief is silent. |
| `differs` | A supported rule is missing, two rules prescribe different results on a satisfiable overlap, the explicit scalar domains differ, or both sets of premises give different outcomes at a recorded legal input. The gate reports `premises:reading_differs`. Seating, checking, line preflight and build finalization use this finding. |
| `unresolved` | The report names the refused spans, unsupported comparison, unavailable observation, or sample bound. Existing contracts can still proceed with independent confirmation and their other checks. A fresh brief that GSE cannot read still stops at drafting. |

Finite rules use the existing entailment decider. Outcome comparisons use the intersection of the two domains. When the prose leaves its domain unstated, the authored domain applies. If that domain excludes every member of a satisfiable case explicitly named in a conditional, the gate reports the omitted case. An explicit semantic domain is compared against the author's domain in both directions. If the brief states no domain, there is no domain-equivalence claim. Identical relation expressions and guards agree structurally, including the literal types. For other relations the comparison takes at most sixteen deterministic points from the two teaching generators. It requires affirmative membership in both domains and evaluates the premise definitions in two sandbox batches. A differing defined scalar or named exception supplies a counterexample. Only an applicable rule or a defining relation supplies the outcome at a point. A definition checks literal type and value, so a definition of 1 refutes True and 1.0. A property expressed with Python equality can hold for all three and supplies no forced value. Coinciding samples, an open result, a property without a defined value, and unavailable after-state leave a residual. These checks neither establish general relation equivalence nor confer confirmation authority.

The optional `readings` mapping on `premises.authoring_gate` carries the per-function outcomes, semantic trace hashes, refused spans, findings and residuals. The `premises` command prints residuals. A build persists the full account in `finalized.json`. Other gate consumers act on blocking findings. Intent-test failures, scaffold applicability and witness verdicts keep their existing decision paths.

The comparison checks a changed finite result even when the brief also declares a domain. Different supported defining relations can yield a concrete differing input. Agreement on bounded sample points leaves general equivalence unresolved. [Comparison tests](../tests/test_semantic_gate.py)

### Explicit Python interfaces in project briefs

`semantics.interface.read_interface` reads a bounded register of positive export declarations. It returns an identified callable, module, single string parameter, result type and exact character spans in the original brief. Conflicting declarations, an incompatible declared signature and absence of a supported declaration have separate outcomes. The project proposer uses the identified fields as singleton decoding choices. Independent review still compares the proposed behavior and rendered command with the entire brief.

A framed function may declare `returns` as `int` or `str`. The authoring path carries that annotation into the draft, confirmation sheet and finalized signature. A return value decided by the premises can contradict the declared type. The decision records that witness before code generation. The assembled project separately checks the actual annotation and actual returns at its public interface.

## The local model's place

The local model can frame a brief, review a restatement in a separate
attributed call, or propose a bounded experiment or implementation. The
deterministic reader and compiler retain their own decisions. A framing or
restatement may be revised under the existing authority. A user-visible open
choice and a reader limitation have separate hand-backs. [Confirmation](CONFIRMING.md)

Typed literal identity, host-language equality, contract equivalence and
design preference are separate relations. A retained diagnostic point can
suggest a fresh question about a related unit. Destination declarations
and confirmed premises own the next judgment. [Learning layer](LEARNING_LAYER.md)

## Current production coverage

### Module authoring and checks

Supported registers cover typed declarations, arithmetic and operand roles,
case splits, comparisons, membership, refusal and executable properties.
`build` can also lower a supported explicit operation frame to typed premises
and bounded construction cells. The authoring gate checks the applicable
readings against the seated contract and retains exact spans for unresolved
or unsupported clauses. A nominal result annotation and a source-linked
exact-result-type obligation keep their own meanings.
[Module authoring workflow](CODING.md#author-the-form)

### Executable project behavior

The bounded project path reads callable declarations, typed dependencies,
supported expressions and refusals. The command adapter owns argv, streams
and exit behavior. Each callable's confirmation covers its own approved
declaration and dependencies. The assembled checks observe the callable
and command in their respective scopes. Organizational obligations can
specify owners and dependency edges separately. [Project controller](PROJECT_CONTROLLER.md)

### Stateful method contracts

`build --interface` preserves a supplied class signature and checks ordered
public histories on fresh receivers. A specified return, a named exception,
an unjudged step and an unavailable observation have distinct standings.
Typed writer slots and syntax refusals are not public observations. A checked
lookup may open the expression at one structural path without settling the
intended value. A disjoint lookup found on a checked trial is a separate
prerequisite at its own path, not a behavioral pass.
The ordinary receiver reader tracks which declared branches the supplied
histories exercise. Where the reader identifies a source-linked missing
branch, a proposed separating history can be checked and independently
reviewed against the original brief. Existing public expectations remain
in force. The receipt scopes both the admitted fragment and the gaps.
State-relative bindings can reference a value at a named event. An authored
frame or `--derive-receiver-semantics` can add finite relations and an admitted
public experiment protocol. The resulting scope and authority apply to
the measured public history. Private receiver fingerprints can guide
diagnosis. Public measurements and confirmed premises determine behavior.
[Supplied class workflow](CODING.md#build-an-implementation-of-a-supplied-class)

## Choosing a question after a checked distinction

Finite alternative families can be compared by their typed outcome partitions.
Apply confirmed premises before eliminating a candidate. For receiver inquiry,
bind exact observed points to the compatible public prefix and source. An
excluded explanation can remove an otherwise pending question, and an
independent executable observation can narrow a residual before the next
writer call. A failed prefix can instead warrant repairing a prerequisite.
An admitted exception expectation can permit execution to continue under
the public observer's rules. A finite authored frame, a minimum cover over available inputs
and the set of all Python implementations have different scopes.
[Question policy](LEARNING_LAYER.md#question-policy) · [Receiver operator contract](SEMANTIC_OPERATORS.md#use-checked-transitions-to-reduce-the-receivers-alternatives)

## Source-bound propagation across the receivers

A witness, its observation basis and the target construction must agree
before a fact reaches the next writer, project selection or delivery.
A receiver cover for a foreign source or contract warrants no measurement.
An executed contradiction can still be reported in execution order where
coverage is unavailable. The selected file is checked by exact bytes.
An absent, unreadable or changed file has a named ending. The optional
single-unit taste route also verifies that the measured, reviewed and
admitted tree bases agree. A fresh run establishes its own evidence.
[Observer roles and delivery](ARCHITECTURE.md#from-prose-to-checked-behavior)

## Extending it

- **An operator** is four things, added together:
  - a lexicon entry (its forms and its `Operator(label, arity, signs)`);
  - a pure function in `operators.OPERATIONS`;
  - the predicate it produces;
  - that predicate's `OPERAND_FIELDS` row.

  Verify structural applicability and role preservation, including operand
  swaps where the relation distinguishes them. GSE lexical operations produce
  relations. The semantic variation policy defines lawful changes to those
  relations, with its own applicability and observation standing.
- **A prime** is a basis migration. It changes `FINGERPRINT`, and every lexicon entry built against the old basis is re-checked. Add one when two briefs that need different contracts collapse to the same claim keys.
- **A register** (a class of sentences, such as arithmetic) must preserve the
  typed relations and source scope when the brief reader lowers it. Keep the
  original brief set as a regression check. Verify additional constructions,
  authorized variations and explicit refusals on independent source cases.
