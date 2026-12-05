# task_scheduler

Class TaskScheduler. Four levels; each level's brief repeats every earlier requirement and each level is run on its own.
An example group starts from a fresh object unless it says it continues.

## Level 1
- add("a",1) -> True; add("b",5) -> True; add("c",5) -> True; next_up() -> "b" (5 beats 1; b before c, added earlier).
- add("a",9) -> False (id already added); next_up() unchanged.
- next_up() twice in a row gives the same answer.
- finish("b") -> True; next_up() -> "c"; finish("b") -> False; finish("zzz") -> False.
- After finish("b"), add("b",1) -> False (the id was used once). INTENDED: ids are never reused.
- Empty scheduler: next_up() -> None.
- Negative priorities are valid: add("n",-3); lower than 0.

## Level 2
Setup: add("a",1); add("b",9); add("c",5).
- depend("b","a") -> True; next_up() -> "c" (b is highest priority but needs a; c is next at 5).
- finish("c"); next_up() -> "a"; finish("a"); next_up() -> "b".
- Circle: depend("a","b") after depend("b","a") -> False (would be a circle); a chain a<-b<-c then depend("a","c") -> False.
- Same id: depend("a","a") -> False. Unknown: depend("a","zzz") -> False; depend("zzz","a") -> False.
- task_id already finished: finish("a"); depend("a","b") -> False.
- needs already finished: depend("b","a") with a finished -> True and b is selectable at once.
- finish on a blocked task works: add("x",1); add("y",1); depend("y","x"); finish("y") -> True.
- Duplicate depend: calling depend("b","a") twice both return True (the second changes nothing).

## Level 3
Setup: add("a",1); add("b",9); add("c",5); depend("b","a").
- run_order() -> ["c","a","b"]. Reason: ready tasks are initially a and c (b needs a); the higher priority c goes first; then a is the only ready task; once a is done, b is ready.
- run_order() twice gives the same answer and next_up() is still "c" afterwards.
- run_next() -> "c"; run_next() -> "a"; run_next() -> "b"; run_next() -> None.
- run_order() on an empty scheduler -> [].
- Tie by added order: add("p",3); add("q",3); run_order() -> ["p","q"].
- A re-prioritised order never happens: priorities are fixed at add.

## Level 4
Setup: add("a",1); add("b",2); add("c",3); add("d",4); depend("b","a"); depend("c","b").
- cancel("a") -> ["a","b","c"] (b needs a; c needs b); then run_order() -> ["d"].
- cancel("b") -> ["b","c"]; a and d remain waiting.
- cancel("d") -> ["d"]; cancel("zzz") -> []; cancel on a finished task -> [].
- After cancel("a"), add("a",1) -> False (the id was added before). depend("x","a") with a cancelled -> False; depend("a","x") with a cancelled -> False.
- Returned ids are sorted alphabetically, not in cancel-discovery order.
