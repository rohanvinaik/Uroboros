# GSE for code: the semantic platform

`uroboros/semantics` is GSE's architecture and theory instantiated for programming briefs rather than English. It is the deterministic route from a prose brief to a typed contract, and it is meant as a general platform for reasoning on communication data, built first for code. This document is its design and its record. [ARCHITECTURE.md](ARCHITECTURE.md) places it in the build (the third stage, item 11), and its modules' docstrings fix its shapes.

## Why it exists

Uroboros's witness judgments come from exact deciders over confirmed premises. The earlier frontier-author workflow translated the brief into functions, dependencies, intent tests and premises; the recorded eight-example baseline seated none when a 4B model was asked to write that unrestricted form (ARCHITECTURE.md, the third stage, (f)). That historical result motivated deriving the structure the brief settles. The current `build` path uses this platform through `authoring.draft`, followed by a separate local call's restatement review and `authoring.finalize`. Much of a supported contract follows from that reading: dependencies, signatures, premises and derived obligations. Unsupported prose and scaffolds remain explicit residuals. The shared authoring gate compares existing authored contracts with the same semantic reader.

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

A framed brief and an existing authored contract now pass through the same GSE reader. `authoring.draft` reads the complete prose with the declared input types and function names. An unread span prevents a runnable draft. The local confirmer reviews the restatement in a separate call. At finalization, and whenever an authored contract passes the authoring gate, `premises._reading` rereads each function with its actual dependency scope. It compares the two sets of premises before inspecting any implementation.

| Outcome | Warrant and consequence |
|---|---|
| `matched` | The comparison establishes the obligations stated in the supported reading. An author may add a rule where the brief is silent. |
| `differs` | A supported rule is missing, two rules prescribe different results on a satisfiable overlap, the explicit scalar domains differ, or both sets of premises give different outcomes at a recorded legal input. The gate reports `premises:reading_differs`. Seating, checking, line preflight and build finalization use this finding. |
| `unresolved` | The report names the refused spans, unsupported comparison, unavailable observation, or sample bound. Existing contracts can still proceed with independent confirmation and their other checks. A fresh brief that GSE cannot read still stops at drafting. |

Finite rules use the existing entailment decider. Outcome comparisons use the intersection of the two domains. When the prose leaves its domain unstated, the authored domain applies. If that domain excludes every member of a satisfiable case explicitly named in a conditional, the gate reports the omitted case. An explicit semantic domain is compared against the author's domain in both directions. If the brief states no domain, there is no domain-equivalence claim. Identical relation expressions and guards agree structurally, including the literal types. For other relations the comparison takes at most sixteen deterministic points from the two teaching generators. It requires affirmative membership in both domains and evaluates the premise definitions in two sandbox batches. A differing defined scalar or named exception supplies a counterexample. Only an applicable rule or a defining relation supplies the outcome at a point. A definition checks literal type and value, so a definition of 1 refutes True and 1.0. A property expressed with Python equality can hold for all three and supplies no forced value. Coinciding samples, an open result, a property without a defined value, and unavailable after-state leave a residual. These checks neither establish general relation equivalence nor confer confirmation authority.

The optional `readings` mapping on `premises.authoring_gate` carries the per-function outcomes, semantic trace hashes, refused spans, findings and residuals. The `premises` command prints residuals. A build persists the full account in `finalized.json`. Other gate consumers act on blocking findings. Intent-test failures, scaffold applicability and witness verdicts keep their existing decision paths.

The stage-19 regressions exercise the two recorded escapes. A leading nonnegative-domain sentence no longer hides a changed finite result. Changing “Return x plus 7” to “Return x plus 9” now produces a concrete input and both premise-defined outcomes. Reordering addition in that example produces an unresolved comparison with the sample count. The tests also exercise a refused second sentence, declared dependencies, independent confirmation and an unevaluable domain. [Comparison tests](../tests/test_semantic_gate.py)

### Explicit Python interfaces in project briefs

`semantics.interface.read_interface` reads a bounded register of positive export declarations. It returns an identified callable, module, single string parameter, result type and exact character spans in the original brief. Conflicting declarations, an incompatible declared signature and absence of a supported declaration have separate outcomes. The project proposer uses the identified fields as singleton decoding choices. Independent review still compares the proposed behavior and rendered command with the entire brief.

A framed function may declare `returns` as `int` or `str`. The authoring path carries that annotation into the draft, confirmation sheet and finalized signature. A return value decided by the premises can contradict the declared type. The decision records that witness before code generation. The assembled project separately checks the actual annotation and actual returns at its public interface.

## The local model's place

GSE's discipline is to give a model bounded, typed questions where deterministic structure leaves a choice. Unknown-word decompositions and archetype selection describe the intended extension; the current semantic reader refuses unsupported spans rather than invoking a model to invent their meaning. The running build already delegates bounded framing and independent restatement review to local calls, and the code writer fills typed AST cells under a decoding schema. The local model makes these autonomous decisions; deterministic checks retain their own authority, and abstention stays distinct from zero. Human approval is not a required intermediate gate.

The [Socratic design thesis](THESIS.md) extends this into self-directed inquiry. A model can hold alternative code hypotheses and design compiler/runtime experiments with incomplete knowledge. Observations and proposed rules have different standing. An observed example may guide generation and further questions without becoming a universal semantic law or a new premise of the person's intent. TrialLedger's hypothetical design frames supply the precedent for retaining that distinction while reasoning dynamically.

Equivalence is domain-specific. `predicates.canonical` preserves typed literal identity for semantic predicates; `claims` and `entail` normalize and compare supported meanings; `repair.candidate_key` defines strict JSON AST-reply identity. Python's own equality remains available inside its semantic domain. `True == 1` does not authorize treating two differently typed AST candidates as one. A new rule must declare which relation and domain it constrains.

[The reusable learning layer](LEARNING_LAYER.md) constrains a behavioral similarity class at a retained input point. Argument-role and type compatibility locates possible transfers; it is never itself an entailment. Every destination observes its candidate afresh and asks the existing premise deciders. The ledger retains the originating judgment and provenance, while each application records its own warrant. Runtime outcome partitions may select a useful question; only premise contradictions eliminate candidates. This keeps similarity, observed distinction and intended correctness as three separate operations.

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
| Current consumers | `authoring.draft` uses the platform in the public build path. The shared authoring gate uses the same reader for existing contracts and build finalization. See the comparison warrants above. |
| Milestone 1: parity | **Reached.** The brief reader's grammar is ported into the layers. `semantics.read` reproduces `brief.reading` exactly (outcome, premises, refused spans and codes, non-bearing spans) on all of these, with no mismatch: <ul><li>the 220 inputs the brief reader's own suite exercises</li><li>the twelve functions of the eight example briefs</li><li>16 edge cases the suite never reaches</li><li>1,500 seeded mutants inside the suite</li><li>about 165,000 fuzzed mutants outside it</li></ul> The standing obligations are pinned: argument swap and clause order give different claim keys, the same meaning in other words gives the same key, and the same input gives the same trace hash. `tests/test_semantics_parity.py`. |
| The CODE basis | Built: `code-basis/1`, 49 primes, exact orthogonality and opposition, its fingerprint pinned by its tests. |
| Registers after parity | Each one switchable (`frame["registers"]`, recorded in the trace; `()` is the first register alone). Parity is tested in three tiers: <ul><li>exact with no registers;</li><li>exact, with every register on, on all brief reads;</li><li>every input brief refused either still reads as brief does or appears in a pinned table of new readings, so a register that changes an unrelated case fails.</li></ul> **R1, comparisons between two inputs: built.** "At or below the allowance the result is zero" reads as `SILENT if used > included else result == 0`. It agrees with the authored premises at every sampled point, checked both ways through the deciders over each side's derived sample, and the misreading `result == 1` is contradicted at 15 points. R1 adds two reading rules, each an inference the owner can veto, and each refusing where it is ambiguous: <ul><li>a comparison with no subject of its own binds the one other input of the operand's kind;</li><li>a word placed right after exactly one input names that input throughout the brief ("the included allowance").</li></ul> **R2, domain sentences: built.** "Both inputs are nonnegative integers" becomes the function's domain (`used >= 0 and included >= 0`), not a refusal. It is equivalent to the authored domain on all three functions that state one, by mutual entailment, and a `> 0` variant is told apart. A type sentence among statements is a statement of its own, and an input written as its words ("basis points") is the input. **R3, arithmetic: built.** Outcome terms: inputs, constants, `+ - * / // %` as marks or as words, and "the number of A above B" as a count. A conditional term outcome is a guarded relation, and an unconditional one an obligation `result == T`. **`excess_units` now reads whole from its prose**: a count of the units above the allowance, zero at or below it, and the declared domain. Its premises agree with the authored ones at every point of both derived samples, and the tempting `used - included` is caught. `percent_of` and `total_cents` still refuse by span, correctly: their briefs leave unstated links that a reading would have to guess ("the portion" and "the exact portion", "the base fee" naming no input, "the invoice" never made the result), and an exact division has no exact relation rendering yet (`division_inexact`, never a silent rounding). **R4, applying a declared function: built.** `f(a, b)` reads as a term, evaluated through f's own confirmed premises, never its code. "f refuses x" reads as `refuses(f, x)`. A brief restating `total_cents` in R4's words agrees with the authored premises at all 160 points both ways, and the `times base_cents` misreading is contradicted at 101. No example brief newly reads whole, and correctly so: "isbn_checksum refuses exactly those" turns on an anaphor and an argument with its hyphens removed, and the literal reading is contradicted at 12 points. **R5, lengths and transforms: built.** It reads "the length of x", "the last character of x", "x with every '-' removed", "stripped of surrounding spaces", "in lowercase", "<n> characters", "with/without '<c>'", "anything that …" bound to the one input with a length, and "f refuses any line of x". isbn_checksum's length refusal and read_pair's missing-'=' refusal now read, each agreeing with the authored premises everywhere it speaks. A sentence that states part of a function is checked only where its condition holds, since one refusal sentence does not claim to be the function's only refusal. Hyphen removal makes "isbn_checksum refuses text with every hyphen removed" agree both ways, where the literal reading was contradicted at 12 points. No brief newly reads whole. **Every remaining obstacle is discourse:** an anaphor ("those", "it", "each side"), a definition used in another sentence, a procedure whose scope spans sentences, or a quantifier whose range a previous sentence sets. That is GSE's paragraph scale, so the next register is DISCOURSE. **DISCOURSE: built.** It covers:
<ul>
<li>definitions referenced across sentences ("the portion" is the later "exact portion");</li>
<li>anaphora, bound only where exactly one antecedent fits by type and position;</li>
<li>procedures whose result a later clause reads ("Removes every hyphen from text and returns True when the result's checksum …");</li>
<li>rounding rendered exactly in integers (half away from zero, its examples checked against the rule);</li>
<li>unit equations checked against the formula they restate;</li>
<li>a definition the brief calls exact checked against its term: an exact rational (int constants and inputs under <code>+ - * /</code> and negation) reads, and <code>//</code>, <code>%</code>, a rounding, a float or a non-number is <code>exact_inexact</code>, so "The exact portion is amount_cents * basis_points // 10000", which used to read at face value, now refuses;</li>
<li>permissions checked against the domain;</li>
<li>an implementation constraint emitted as `unexpressed`, with an honest account of where it is held.</li>
</ul>
Every binding is recorded as provenance; a reference with two antecedents is refused as `anaphor_ambiguous`, both recorded. **`percent_of` now reads whole** and agrees with the authored premises at all 320 points both ways. **Three of the twelve example functions read whole from their prose**: `age_band`, `excess_units` and `percent_of`, where the brief reader read only `age_band`. The rest refuse by span, each for a stated reason: `is_valid_isbn10`'s "those" has two antecedents; `read_pair`'s "nothing before it" is a positional anaphor; `total_cents` never says the invoice is its result; `read_settings`' "blank" is contested. Fuzzing 225,000 mutated briefs found no crash and no parity mismatch; four crash classes found on the way are now refusals. A fifth, found later, shipped in the commit that built these registers: the term evaluator built every operator's result at once, so "… / (10000 - 0)" divided by zero inside the reader; it now computes only the operator asked for. Emit writes a nested quotient in one form, `(a / b) / c` as `a / (b * c)` with a constant divisor folded, so "/ 100 / 100" reads whole, emits the authored relation word for word and agrees at 320 of 320 points both ways; "/ 10000 / 2" still refuses, as `unit_inconsistent`. The fuzz then found two crash classes in code already committed. The first is fixed: a used definition whose own term has no reading ("the number of basis_points" with no antecedent) is refused by its own code, where its refusal used to escape the discourse and unit judges. The second is fixed too: a measure is of what has one, and is compared only with its own kind. An end character or length of a number, a string transform of a non-string, or a comparison or range whose sides differ in kind is refused as `constant_type`, in statements and in outcome terms alike ("Return the length of age." used to read as `result == len(age)`). A range over a measure is written as one chained comparison. A third fuzz oracle now evaluates every emitted relation on typed samples, and finds none that raises. Next: collection properties and positional anaphora. |
| The owner's lexicon | Read through an adapter when it lands. |
| Placement, as built | Which refusal wins depends on what the document has already read and refused, so state lives where state is: <ul><li>`parse` holds the grammar as pure syntax and stops at the first phrase it cannot read, leaving an `Unread` there;</li><li>`claims` walks the statements in order, with the type checks, subject binding, satisfiability, the commitment gate and the complements ("otherwise", "anything else");</li><li>`emit` only renders.</li></ul> A decimal literal is the float its text reads as, made where the term is built. That keeps a rule and its complement computing the same boundary. |
| Measurement scope | The parity and register rows above preserve their recorded measurements. The stage-19 gate has its own comparison bounds and regressions above. Broader brief coverage remains separate work. |

### Executable project behavior

The local project proposer can select a composed behavior per function. Typed postfix steps describe named inputs, bounded integers, length, multiplication and declared positional helper calls. The compiler renders the expression in the ordinary GSE register and compares its rereading with the proposed predicate. A mismatch or a type, arity or scope error returns a located residual. The raw proposal and this trace accompany the design. The independent reviewer sees the rendered functions and their declared calls. Open behavior can still use prose. Ordinary drafting, confirmation, graph checks and admission remain responsible for the selected design. The live project demonstration is tracked in the [execution contract](ARCHITECTURE.md#completion-sequence-after-the-first-project-campaigns).

The guarded behavior form adds a separate Boolean condition and explicitly names `ValueError`. A true condition refuses the input and a false condition evaluates the result. The typed-result register accepts bounded delimiter split counts, zero-based components, ASCII decimal checks, integer conversion, integer comparisons and subtraction. A split count saturates at the declared limit plus one. Comparing it to the limit detects extra as well as missing components. Decimal recognition requires one through the stated maximum number of ASCII digits and permits leading zeroes.

The reader follows short-circuit evaluation order. Component extraction requires a prior exact-arity fact that covers the index. Conversion requires a prior true bounded decimal check on the same term. A missing or ill-ordered guard refuses the affected source span. The reader emits ordinary refusal and defining relations from GSE predicates. Teaching derives bounded candidate inputs from the stated delimiter and arity. The existing evaluator determines each candidate's outcome before teaching uses it. A valid case that teaching cannot produce remains a named residual. The project proposer and independent reviewers can see the original behavior and its rendered form.

The delegate form states a result definition and a separate `ValueError` refusal for the same direct helper call. It names the unary helper and the caller's parameter. Authoring fixes the return call when the helper is a confirmed dependency with matching argument types, no narrower domain, and `ValueError` as its sole named exception. The direct call propagates that exception. The refusal stays in the contract for premise evaluation and derived intent tests. A different helper or argument in either relation leaves the delegation unsupported.

When a legacy prose design receives independent whole-project approval but the draft reader refuses specific functions, the next design attempt can revise just those behaviors. The controller reconstructs the declarations and residuals from sealed evidence and rereads the same prose. Each affected function gets one bounded choice, up to eight per design attempt. The proposer can supply an executable behavior, request a different design, or abstain. Existing function names, ordered inputs, module ownership and command bindings stay fixed. An untyped helper may receive an explicit result type. Typed helper applications determine the revised graph. The old approval only qualifies the design for a scoped question. A fresh reviewer compares the full revised project with the original brief, and each function still goes through ordinary premise confirmation.

A composed proposal refused by the behavior compiler before review can also receive a scoped question. Its standing is unconfirmed. The controller replays the exact compiler refusals and reads the remaining functions for additional open behavior. The result tree requires both arithmetic operands and every declared positional helper argument, with names and argument types drawn from the fixed declaration frame. It lowers to the ordinary behavior compiler and GSE checks. Guarded behavior and prose remain available. A compiler refusal describes a representational problem. Determining whether a changed behavior satisfies the brief still requires independent whole-project review.

The unconfirmed repair prompt describes only the behavior choices offered by its reply form. It leads with the total result tree when available and presents guarded parsing as optional for functions that reject some inputs. The original brief and exact residuals remain in the request. Command argument handling, streams and exits stay outside the function question.

A freshly replayed missing-operand refusal can make the existing postfix expression a partial candidate. The same scoped question offers completion before wholesale replacement. The reply fills just the typed parameter or integer slots and states the relative operand order when a multiplication already has one operand. For a declared helper whose arguments are all missing, argument positions and types come from its declaration. Retained steps stay in their original order. Unsupported fragments leave the ordinary revision choices available. Each completion records the failed proposal identity, exact compiler refusal and chosen operands, and runs through the ordinary compiler, GSE and independent whole-project review. The partial operations supply no new intent or behavioral authority.

Ordinary arithmetic reads a bare number word from the existing finite lexicon at an explicit multiplication factor. For example, “Return three times the length of text” yields `result == 3 * len(text)` and keeps the original clause as provenance. The word can occur on either side of `times` or `*`. A declared input or function keeps its binding. A bare outcome, additive operand, divisor, unary spelling or unsupported number word keeps the existing reader's refusal. The ordinary type and whole-brief checks still apply. This reading supplies a result relation. Project call edges still come from declared applications, and taste remains a separate judgment about the chosen design.

#### Sealed hard-11 replay

`tests/test_project_hard_expressivity.py` verifies the sealed archive and reuses the actual scoped question and full-redesign reply forms. The recorded scoped choice requested redesign after the parser's missing-argument refusal. Its integer result declaration still permits a guarded `ValueError`. The scoped tree offers the bound string parameter for the delimiter argument. A quoted colon can pass through the prose choice and the ordinary GSE reader, while the tree and guarded postfix forms have no string-literal operand. Delimiter-aware split and component steps accept the colon as configuration. The full composed form also rejects tuple and list helper result declarations.

The recorded full-redesign reply abstained. A separate scripted two-module proposal preserves the public signature and the command declaration, moves parsing into one guarded helper, and delegates the callable's result and refusal. The replay checks the generated GSE premises, the resulting call and module edges, and the reference outcomes at valid and malformed inputs. This check establishes expressibility for that topology. Whole-project review, callable confirmation, executable delivery, and command behavior remain separate evidence.

#### Explicit operands in a full proposal

In hard-12 the full proposer received the scoped author's redesign reason and the compiler's arity finding. It returned seven functions across two modules. Five function bodies started by calling a helper with no operands, and two tried to call an undeclared helper. All seven stopped before review. The public proposal called a declared unary helper, `parse_and_validate_span`, but supplied no `text`.

A full proposal can now put a call and its operands in one expression tree. The call requires one through eight positional arguments during decoding. The draft introduces the helper and its signature in the same reply. Once declarations are available, the compiler checks the callee, its exact arity, argument types and result. Scoped repairs can use the known declaration to require each argument by name during decoding. Both trees lower to the same instructions. The ordinary GSE reader checks the rendered predicate, and the whole-project reviewer receives the original tree, its rendered behavior and the helper relationship.

Replaying the hard-12 redraw and changing only the public expression to a tree with its declared input removed the public arity finding. The six helper findings reproduced unchanged. This expresses an ordinary call. Propagating a helper's `ValueError` requires its own obligation. A separate scripted CLI check sends a two-argument helper through whole-project review, callable confirmation, assembly, integration and checkpoint restore. The writer line in that check is scripted. Live selection of the new expression remains a separate measurement.

Hard-13 exercised two different declaration states. The accepted module move preserved all eight integer return types. In that frame the scoped `parse_span` request could select `parse_positions(text)` with a checked operand, or express an integer result guarded by a `ValueError` refusal. The 4B requested redesign. Its prose proposal preserved parameters and owners but omitted all seven helper result types. A further scoped repair would have to select a return type before it could use the same type-directed call choices. The model's two-endpoint helper design also asks for an aggregate, whereas the full composed form supports integer or string results. The public obligation itself is expressible with an integer result and a guarded refusal. [Hard-13 archive](../experiments/project-20261118/results/local4b-hard-13/manifest.json)

Control-14 provides an isolated lexical test. On its original compiler, substituting “left times right” for “left multiplied by right” resolves the multiplication finding. Substituting “the length of text” for “the number of characters in text” resolves the separate measurement finding. Substituting both produces a draft with a valid module graph. The brief explicitly specifies Python string length. Registering either spelling must preserve its source span and the canonical operation's typed inputs. A character count on Python strings counts code points. Counting bytes or grapheme clusters requires a different operation. Each change will be tested separately against the saved proposal. [Control-14 evidence](../experiments/project-20261118/results/local4b-control-14/manifest.json)
The arithmetic register now reads the two unbound words “multiplied by” in the same operand order and at the same precedence as “times”. The reading of the saved integer helper produces `result == left * right` and retains “left multiplied by right” as the expression span. The words only act as an operator together. An input or helper with either name keeps its binding, and a standalone descriptive use of “multiplied” keeps its previous alias reading. The contract produced by the drafter still requires independent confirmation. [Sealed helper and register tests](../tests/test_semantics_project_phrases.py)

The transforms register reads “the number of characters in text” over a declared Python string as `len(text)`. It preserves the expression's source span and shares the canonical claim key for “the length of text”. A finite domain consisting entirely of strings also establishes the required type. An unknown operand, a list, a byte or grapheme count, or a declared name that would shadow the intrinsic remains unresolved. The sandboxed reference and premise decider distinguish a single precomposed “é” from an “e” followed by a combining accent, and count the three code points in “🧑‍🚀”. [Character-count tests](../tests/test_semantics_project_phrases.py)

With both spellings registered, the original control-14 proposal drafts all four functions with proposed premises and empty code cells. Its declared module graph passes `layout:ready` with `stamp_rate` depending on `stamp_rate_impl`. This offline replay reaches the boundary for subsequent review and construction. A separate older conditional, “if text is exactly two characters long”, still accepts a declared list through its general sized-subject binding. Qualifying that subject by type requires a change to conditional binding. [Recorded control](../experiments/project-20261118/results/local4b-control-14/manifest.json)

### Stateful method contracts

A supplied Python base class and starter subclass carry the public declaration into `build`. The class can have a zero-argument method, arbitrary supported Python return annotations and persistent receiver state. Worked examples compile into ordered public calls on fresh receivers. An explicit `returns None`, a named exception, an unspecified return and an unavailable observation have separate records. The semantic basis includes constructor arguments and call history. Two fixed calls with different results after different histories can distinguish states even when both implementations hide their representation.

The authoring record includes each method's declared signature, cited observations and references to later observations. Source-linked examples are executable before the model writes any Python. In the absence of examples, a separate local proposal and review can ground concrete histories in the requirements. That authority is recorded as model confirmation. A disagreement or an unsupported binding leaves a residual. The method writer chooses its implementation against these histories, and the observation worker checks actual Python results and supplied behavioral tests. [Class build workflow](CODING.md#build-an-implementation-of-a-supplied-class)

An `observable_effects` entry requires two examples with the same construction, the same later public call and different required outcomes. Removing one intervening call from the longer prefix must recover the entire shorter prefix. Both example locations accompany the distinction. An ordinary before-and-after history can constrain the result even when no such control exists. A diagnostic projection of Python attributes belongs to the attempted implementation alone. It cannot add a private representation requirement to either example.

The [semantic operator policy](SEMANTIC_OPERATORS.md) inventories these supported distinctions and specifies the state-reference operator. A state binding names the relevant value at its event and supplies a scope for subsequent references. The policy varies a reference in an intended outcome while holding the calls fixed. A resulting distinguishing history uses the receiver observer's ordinary interface. Its origin in the intent policy stays visible alongside the observer's finding and the point-based teaching measure.

## Choosing a question after a checked distinction

In a completely enumerated choice product, each surviving whole writer reply is a candidate. For each available unanswered call, observe those candidates. Two observations with different typed outcomes distinguish that pair of replies. An unavailable observation supplies no pair. The resulting matrix identifies the smallest suite of available calls that separates every pair observed to be distinguishable, or a lower bound and a witnessed upper bound when bounded search stops. The true target outcome can still be unknown at this point. This is a pair-identification problem over this family. Its measure and the target-specific teaching dimension answer different questions.

The question planner chooses a call in that suite, spending one unit of its question allowance. The destination's confirmed premises judge the actual observations at this call. Only a checked contradiction removes a candidate. The planner recomputes the matrix over the survivors before its next question. Unseparated pairs, unobserved cells and finite search bounds remain in the selection receipt. Supplied partial alternatives retain their narrower scope. Open ASTs do not acquire a measured global size. The regression uses five whole replies for which the largest immediate partitions tie and one tied call lies outside every minimum suite. It checks the actual question chosen and the changed live family after each answer. [Question planner](../uroboros/harness/learning_questions.py) · [Executable tests](../tests/test_learning_questions.py)

## Source-bound propagation across the receivers

A checked consequence keeps the source, basis and observer that produced it as it moves from a measurement to a writer request, a selection or a delivery. Each outcome below has a named test that fails when it is lost. The consumer audit's six allegations were checked against the producers and callers, not accepted. Two of them, one added defect and one hardening are real.

| Outcome | Scope and falsifier | Test |
|---|---|---|
| A coverage matrix authorizes a witness only with its own identity | `receiver_specification.attests` requires that the matrix's basis equals the basis re-measured from the histories being rendered and, when a digest is supplied, that its `source_sha256` equals the source observed. A matrix of another contract or source authorizes nothing. | `tests/test_receiver_propagation.py` (foreign contract, foreign source) |
| An executed contradiction stays visible when coverage cannot decide | If the matrix is unmeasurable (history depth, step or value bounds), foreign, or has no checked cover, `interface_build._feedback` and `history_contrast.project` show the observer's first contradiction in execution order. It is labeled `selection` (`basis_identity_mismatch`, `coverage_undecided`, `execution_order`) and says nothing about which edit is responsible. A matrix that does attest and has a witness still decides which contradiction is shown (`checked_cover`). | same file, plus `tests/test_receiver_checked_cover.py` |
| A receipt separates judged passes from observed steps | A step with no declared expectation is observed and never judged, so it is not an abstention. `checked_histories` reports `observations_unjudged` beside `observations_passed`. | `test_receipt_separates_judged_passes_from_unjudged_observations` |
| The reported source identity is the exact bytes | The selected file is read with `read_bytes` and hashed against the encoded source, so a CRLF-only replacement is detected (`interface:selected_source_changed`, with the found digest). An absent or unreadable file ends as `interface:selected_source_unreadable`. Neither produces `checked_histories` or `selected_sha256`. | `test_exact_bytes_or_a_named_source_ending`, through `build.build` (crlf, absent, unreadable) and the installed `uroboros build` |
| One verdict concerns one tree in the taste pass | Preservation runs on the preservation copy. The after-read, certification and admission run on the play folder. The scope is labeled in the record (`trees.scope`): module bytes and `tests/test_<module>.py` bytes, which must be identical before and after verification and in the play folder. Every other `*.py` (excluding caches and `tests/detective`, which the verifier writes) is inventoried and must match between the preservation copy before verification and the play folder. Otherwise the outcome is `verified_tree_differs`. | `tests/test_taste_run.py::test_verdict_cannot_cross_trees` (tool edit, drift, CRLF-only, sibling test file) and `test_supported_single_unit_tree_has_no_sibling_python` |

**Taste scope.** The supported path is one rendered module that imports only the standard library, with its intent tests, so a sibling module cannot be imported by the observed module. A sibling Python file could be collected beside the tests, which the inventory catches. An imported project owner or a multi-module layout is outside this single-unit path and this check does not cover it. A tool-written `tests/detective` store is excluded and remains Detective's own evidence. The check says the verified, read and admitted trees agree. It does not say the rewrite caused the taste improvement.

**Checked and not found.**

- *Reissue excludes a reply measured on an earlier fill (G1).* `run_line` only reissues hand-backs of the latest play, and `replies.pop` removes a function's reply when it is reissued. The final retention loop also compares `entry["round"]` with `reply_rounds`. No path gives `reissue` an older reply.
- *The receiver sees observations from another source (R1).* `evidence[name]` stores the hand-back, contract node, round and observations in one `play` call, from one snapshot. A hand-back with no terminal run carries empty observations, not stale ones.
- *Project parent drift cannot be told from a revision (P1).* The brief and optional organization are fixed inputs of a run, and a requirement revision is a new run with a new checkpoint basis. Inside a run the confirmed parent is the authority, and `project:parent_interface_changed` is a refusal against it.
- *Historical design exclusions apply across public signatures (P2).* A design-learning receipt exists only after `_attempt` has matched the CLI and public inputs to the parent. `_alternatives` applies the same match, and `feedback` also binds each witness's literal argument through the parent's own parameter.
- *All-unjudged histories with one passed test claim readiness (I1).* The observer emits `unjudged` only for a step with no expectation. Declared expectations are always judged, so the finding reduces to the missing count above.

Exactness is scoped. These results concern the named observer receipts and scripted writers. They show no live benefit, and an unavailable observer still cannot answer intent.

An authored semantic frame is another source of typed obligations. It declares the relations,
authority and semantic operators that may vary those relations. The receiver can ground a
legal history, choose a separator and use its checked consequence in the next repair.
The module and assembled-project observers accept their own finite probe modes. These paths
share the evaluator and preserve the independent confirmation of the brief. The [operator
specification](SEMANTIC_OPERATORS.md) defines the language and the limits of each observer.
