# normalize_scores

Function: normalize_scores(scores) -> list[int]. Carries `# fence: extract_function` (the form must not pull helper functions out of this function).

Formula: for each s, (s - lo) * 100 // (hi - lo), where lo is the minimum and hi the maximum.
- normalize_scores([10, 20, 40]) -> [0, 33, 100]    ((20-10)*100//30 = 33)
- normalize_scores([5, 5]) -> [0, 0]
- normalize_scores([]) -> []
- normalize_scores([3]) -> [0]                      (all scores equal)
- normalize_scores([40, 10]) -> [100, 0]            (order kept, not sorted)
Negative scores are fine and follow the same formula: [-10, 0, 10] -> [0, 50, 100].
