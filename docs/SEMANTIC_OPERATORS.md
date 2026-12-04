# Semantic operators

A semantic operator is a mutation operator over meaning. A mutation-testing engine has a registry of operators.
Each one rewrites a program at a site and produces a mutant. A semantic operator rewrites a concept of the
contract at a site and produces a rival meaning: a reading of the request that differs from the intended one at
that point (prompt 188, in [rulings.md](rulings.md)).

The operators are not mathematical or coding operators. They act on semantic concepts.

## Membership

An operator is in the universe whenever it applies at a site. Nothing else is asked of it (prompt 282).

A mutation-testing engine does not require an operator to earn its place before it is allowed to mutate. If a
site can be mutated, mutating it is valid. The same holds here. Whether a rival is the intended meaning is never
the operator's question. It is settled elsewhere, by the sources in [SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md).

## What an operator has

Each operator has four parts.

- **Pattern.** The shape of contract site it can act on.
- **Applicability.** A check that the pattern holds at a given site. This alone decides whether the operator
  generates a rival there.
- **Transformation.** The change it makes to the concept at that site. The result is one rival meaning.
- **Footprint.** The observable outcomes the transformation can move.

The footprint is what lets the separator planner find histories where the intended meaning and a rival differ.
An operator that cannot move any outcome at a site has an empty footprint there, and generates a rival that no
history can separate.

## One operator per semantic degree of freedom

A semantic degree of freedom is a choice the request leaves open that changes observable behavior. The registry
holds one operator per such freedom. It is fixed and versioned. An operator does not know which problem it is
looking at; it knows a pattern.

## The seven families

1. Binding and reference.
2. Domain, guard and polarity.
3. Outcome and type.
4. Identity and multiplicity.
5. Effects, order and preservation.
6. Selection and ties.
7. Composition and interface.

The families group the freedoms. They are not a classifier of problems.

## The addition criterion

From Knowability II, §8 (`/Users/rohanvinaik/tools/Detective/docs/theory/knowability_ii/KNOWABILITY_II.md`): a
candidate operator is worth adding "iff its local footprint (Def 2.1) is not a union of existing footprints at
that site (Thm 3.1), or it probes a codomain the positive side cannot reach (state, raise, stream)". This rule governs adding to the registry. It is not a test an existing operator must pass to
stay.

## No problem-specific mechanisms

An operator mentions no problem, domain or example. If an operator exists for one example, it does not belong in
the registry. The test of generality is the one in [THESIS.md](THESIS.md): change the contract, and what the
operators generate, what is tested and what is repaired changes, with no code that knows the problem.

The worked example in [the README](../README.md) uses one operator of the binding and reference family, one that changes which event supplies a remaining lifetime, at one site.
It is an illustration of one operator at one site. It is not a catalogue.
