# word_counts

Function: word_counts(text) -> dict[str, int].

1. Split on any whitespace (spaces, tabs, newlines); runs of whitespace count as one separator; leading and trailing whitespace is ignored.
2. Keys are lower-cased.
3. One key per distinct lower-cased word; the value is the number of occurrences.
4. "Punctuation is part of a word." INTENDED: punctuation is NOT stripped. "a," and "a" are different words.

Examples:
- word_counts("The the THE cat") -> {"the": 3, "cat": 1}
- word_counts("a, a") -> {"a,": 1, "a": 1}
- word_counts("") -> {}
- word_counts("  x \n x\ty ") -> {"x": 2, "y": 1}
Dict order does not matter.
