# compress_runs

Function: compress_runs(text) -> str. Carries `# bound: linear`.

- compress_runs("aaabcc") -> "a3bc2"
- compress_runs("abc") -> "abc"
- compress_runs("") -> ""
- compress_runs("zzzzzzzzzzz") -> "z11"      (eleven z's: the count is written in full decimal)
- compress_runs("aA") -> "aA"                (case-sensitive: two runs of length one)
- compress_runs("aaAA") -> "a2A2"
The last sentence of the brief is the performance bound, also declared in the declarations file as linear.
