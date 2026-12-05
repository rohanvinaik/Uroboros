# most_frequent

Function: most_frequent(items) -> str.

1. The item with the highest count.
2. Tie rule, INTENDED: among the tied items, the one whose first appearance in the list is earliest.
   - most_frequent(["b", "a", "a", "b"]) -> "b"   (b and a both 2; b appears first)
   - most_frequent(["a", "b", "c", "b"]) -> "b"
   - most_frequent(["x"]) -> "x"
   - most_frequent(["c", "a", "b"]) -> "c"        (all tied at 1; c is first)
   Alphabetical order is NOT the tie rule.
3. Precondition: the list is never empty; the empty case is not intended to occur and has no required behaviour.
