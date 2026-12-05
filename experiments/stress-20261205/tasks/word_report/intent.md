# word_report

Two modules. Module tokenizer stands alone. Module word_report imports split_words from tokenizer.
NOT RUN NOW (needs L8).

## tokenizer: split_words(text) -> list[str]
- Words are separated by whitespace and returned in lower case, in the order they appear.
- Characters that are not letters or digits are removed from the start and the end of each word, not from its middle.
- A word that is empty after that removal is dropped.
- split_words("Hello, World!") -> ["hello", "world"]; split_words("it's -- fine") -> ["it's", "fine"]; split_words("  ") -> []; split_words("(a) b.c") -> ["a", "b.c"].

## word_report: top_words(text, n) -> list[str]
- Uses split_words from the tokenizer module (imported, not rewritten) to get the words.
- Returns up to n distinct words, the most frequent first; words with equal counts are ordered alphabetically.
- n is never negative. n = 0 gives [].
- top_words("b a b c a b", 2) -> ["b", "a"]; top_words("x y z", 2) -> ["x", "y"]; top_words("", 3) -> []; top_words("A a, a!", 5) -> ["a"].
