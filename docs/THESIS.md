# Thesis

Each claim cites the ruling it comes from, by prompt number or date, in [rulings.md](rulings.md). His prompts
are in [SESSION_USER_PROMPTS.md](SESSION_USER_PROMPTS.md). Nothing here is marked as implemented.

## Two problems

Coding is two separable problems: what operations the code must perform, and how to write them in Python
(prompt 093). A symbolic system solves the first. A small local model (qwen3.5:4b) writes Python into open
slots. Small models failed at coding because the two were entangled. Separated, each is a much smaller task,
and a deterministic compiler checks each stage.

## Specification complexity

Specification complexity, written σ, is the minimum set of histories that separates the intended meaning from
its rivals. It sets what to check and how much (prompts 127, 128). The budget comes from σ, not from a fixed
count. Specification complexity is the metric behind semantic specification learning; the references for both
are `/Users/rohanvinaik/resume/Specification_Complexity_Paper/specification_complexity_paper.md` and
`/Users/rohanvinaik/Projects/rohan-vinaik.github.io/papers/Core Documents/Semantic_Specification_Learning/01_PAPER_SKELETON.md`.
Both are unpublished; the README does not name them (prompt 147).

## Semantic operators

A semantic operator is a mutation operator over meaning. It belongs to the universe whenever it applies at a
site; it does not have to earn a place (prompts 188, 282). Where a mutation operator changes code, a semantic
operator changes a concept in the contract. The operators are the point of the design, and they make the joins
between stages clean and unambiguous (prompt 272).

## Nobody decides success

Each source of meaning decides only its own part. Nobody decides success or failure. A semantic computer, built
the way Detective's CLI is, composes the parts and makes the decisions (prompt 103). The worked example is
Detective's command surface and `/Users/rohanvinaik/tools/Detective/docs/theory/COMMUNICATING_DETERMINISM.md`
(prompt 270). Authority does not bleed between sources that cannot speak to each other's correctness.

## The change is a channel

If an error is of the same type after a fix, the fix failed. If the error changes to a different or lesser kind,
that is progress (prompt 100). The change in state between attempts is informative in itself (prompt 131). A
candidate whose raw pass count rose can be rejected, because specification as a complexity signal lets the system
reason over the problem space where a raw count cannot (prompt 132).

## One loop

Design and construction are one loop. There is no split between what the compiler enforces and what the writer
is told; both come from one decision (prompt 284). The two halves are not severable: one supplies the states of
truth and knowability the other needs.

## The writer's interface

The writer writes native Python. The Python interface stays (prompts 270, 258). Nothing replaces it with a
grammar of Uroboros's own.

## Generality

The system reasons in general terms. It does not recognize previously encountered problem states, and it is not
tuned to examples; examples exemplify and inspire the reasoning, nothing more (prompt 284). There is no fixed
set of problems to grade against; any number of outcome tests cannot pin correct behavior (prompts 272, 283).
The acceptance test is that changing the contract changes what the loop derives, tests and repairs, on a
variation it has not seen (prompt 246).

## Where judgement lives

Judgement is a small part of the system. It lives in what each information-theoretic source of meaning can say,
and in how those sources are wired into the semantic computer (2026-12-04). Mechanizable work is large and
rote; a reader or reviewer holding the design owner's words rules on meaning and intent (2026-12-04).

## Later, not now

Structural learning is a later reach goal, and it requires the system to be built and complete first. It would
take traces of the built system solving many coding problems and train a small, classical, law-driven model of
how problem-solving happens in coding (2026-12-04). It is not part of this build. The architecture keeps a named,
empty slot for it.
