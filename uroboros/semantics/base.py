"""semantics.base — the shared reader substrate the element modules (cassettes) plug into: the unbound
placeholders and shared constants that operation functions across elements depend on. operators.py keeps the
evaluate dispatcher and the OPERATIONS registry; element modules own their operations and import from here."""
from uroboros.semantics.predicates import Var
SUBJECT = Var("_", None)  # the subject a condition is about, bound by the claims layer
