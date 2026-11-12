"""uroboros.semantics — GSE for code: the semantic platform a brief is read through (docs/ARCHITECTURE.md, the third
stage, item 11).

GSE's architecture and theory instantiated for programming briefs, as a general platform for reasoning on
communication data. Standalone: it imports nothing from GSE's tree, and keeps GSE's layer contracts so that it can
move into GSE. The invariants it carries over unchanged are those GSE's own ARCHITECTURE.md binds: a closed,
versioned basis with a fingerprint; ternary values where zero is not unknown; separate scales; geometry for
similarity only and truth by deterministic dispatch on typed labels; NOT as a sign, never an operator; one
left-to-right state machine with clauses read recursively; one rule per operator; abstain rather than guess; argument
swap and clause order kept distinct.

The layers, each a module, each with its frozen shapes in its docstring (change only with the integrator):

    basis      L0  the CODE scale: banks, bipolar and unipolar primes, hierarchies, ternary vectors, fingerprint
    lexicon    L1  forms → decompositions over the basis, operator metadata and sources, under a Merkle root
    tokens     L2  prose → typed tokens with exact spans
    parse      L3  tokens → expression trees, by one left-to-right state machine
    predicates L4  frozen predicate types, the typed literal, OPERAND_FIELDS
    operators  L4  one pure function per operator label: operands → predicate
    claims     L5  propositions with their scopes, the commitment gate for briefs, claim keys
    emit       L6  committed claims → a function's contract parts (premises, domain, frame), refusals by span
    read       the platform's entry: ``read(prose, frame) -> Reading``
"""

# The platform's entry, as ``semantics.read(prose, frame)``.
from .read import Reading, read

__all__ = ["Reading", "read"]
