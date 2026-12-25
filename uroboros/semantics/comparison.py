"""The comparison element's sign/operator table — the one home for which sign-set means which operator,
and which operator is its negation. Interface frozen: SIGNS, NEGATED, op_for, signs_for, negated_op. The
other forms of this knowledge elsewhere in the base (ast-keyed, schema-enum, basis-decomposition, and the
evaluator callables) are brought to derive from here in later tasks."""
SIGNS = {"<": frozenset({-1}), "<=": frozenset({-1, 0}), ">": frozenset({1}),
         ">=": frozenset({0, 1}), "==": frozenset({0}), "!=": frozenset({-1, 1})}
NEGATED = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}
_OP = {signs: op for op, signs in SIGNS.items()}   # signs -> op, the inverse (the comprehension claims._OP used)
def op_for(signs):  return _OP[signs]       # KeyError on an unmapped sign-set, as the base's _OP[signs]
def signs_for(op):  return SIGNS[op]        # KeyError on an unknown op, as the base's _SIGNS[op]
def negated_op(op): return NEGATED[op]      # KeyError on an unknown op, as the base's _NEGATED[op]
