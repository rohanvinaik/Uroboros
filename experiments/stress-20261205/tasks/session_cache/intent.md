# session_cache

Class SessionCache. Four levels; each level's brief repeats every earlier requirement and each level is run on its own.
An example group starts from a fresh object unless it says it continues.

## Level 1
- put("a","x"); fetch("a") -> "x"; put("a","y"); fetch("a") -> "y"; fetch("b") -> None.
- drop("a") -> True; fetch("a") -> None; drop("a") -> False; drop("never") -> False.
- Empty-string values are real values: put("e",""); fetch("e") -> "" (not None).

## Level 2
Setup: put("user:1","a"); put("user:2","b"); put("cart:1","c").
- keys_with("user:") -> ["user:1","user:2"]; keys_with("") -> ["cart:1","user:1","user:2"]; keys_with("zzz") -> [].
- A key equal to the prefix matches: keys_with("cart:1") -> ["cart:1"].
- count() -> 3; after drop("cart:1"), count() -> 2; replacing a key via put does not change count.

## Level 3
- put_for(10, "t", "v", 5): fetch_at(10,"t") -> "v"; fetch_at(14,"t") -> "v"; fetch_at(15,"t") -> None (visible on [10, 15)).
- Visibility before the start time is NOT promised: fetch_at(9,"t") is not tested.
- put("p","v"); fetch_at(1000000,"p") -> "v".
- put("t","w") after put_for replaces and removes the lifetime: put_for(0,"t","v",1); put("t","w"); fetch_at(50,"t") -> "w".
- put_for after put replaces the value and gives it a lifetime: put("t","w"); put_for(0,"t","v",2); fetch_at(5,"t") -> None.
- INTENDED reading, "ignore lifetimes": after put_for(0,"t","v",1), fetch("t") -> "v" at any later time; keys_with("") -> ["t"]; count() -> 1. Expired keys stay stored until dropped or replaced.
- fetch_at on an unknown key -> None.

## Level 4
Each group of examples below starts from a fresh store.
- Remaining-lifetime meaning, INTENDED: the remaining lifetime of a key is (its end time) - (the snapshot time). After restore at time R the key is visible on [R, R + remaining).
- put_for(0,"a","x",10); snapshot(2,"s") -> 1; the remaining lifetime of "a" at the snapshot is 8.
- restore(20,"s") -> True; fetch_at(27,"a") -> "x"; fetch_at(28,"a") -> None.
- With a snapshot at time 7 instead: put_for(0,"b","y",10); snapshot(7,"s2") -> 1 (remaining 3); restore(20,"s2"); fetch_at(22,"b") -> "y"; fetch_at(23,"b") -> None. Keeping the original end time (10) is NOT intended; restarting the whole lifetime (end 30) is NOT intended.
- Keys not visible at snapshot time are not saved: put_for(0,"c","z",1); snapshot(5,"s3") -> 0.
- put keys are saved and restored with no lifetime: put("p","v"); snapshot(3,"s4") -> 1; restore(50,"s4"); fetch_at(9999,"p") -> "v".
- restore replaces EVERYTHING: after put("extra","e") following a snapshot, restore removes "extra" (fetch("extra") -> None, count() back to the snapshot's count).
- restore of an unknown name -> False and nothing changes. Snapshot under an existing name replaces it.
- Restoring may be done more than once from the same snapshot.
