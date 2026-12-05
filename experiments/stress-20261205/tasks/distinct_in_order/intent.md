# distinct_in_order

Function: distinct_in_order(items) -> list[int].

1-2. Keep the first occurrence of each value; drop later ones; preserve the order of first occurrences.
   - distinct_in_order([3, 1, 3, 2, 1]) -> [3, 1, 2]
   - distinct_in_order([]) -> []
   - distinct_in_order([5, 5, 5]) -> [5]
   - distinct_in_order([1, 2, 3]) -> [1, 2, 3]
3. The input list is not mutated: after the call the argument still equals its original value.
4. The last sentence is the performance bound; the declarations carry `# bound: linear` above the function.
