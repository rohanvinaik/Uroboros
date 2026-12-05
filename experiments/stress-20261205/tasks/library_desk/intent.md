# library_desk

Class LibraryDesk. Four levels; each level's brief repeats every earlier requirement and each level is run on its own.
An example group starts from a fresh object unless it says it continues.

## Level 1
- add_book("Dune", 2) -> 2 ; then add_book("Dune", 1) -> 3.
- Owned copies include lent ones: add_book("Dune", 2); lend("ann", "Dune") -> True; add_book("Dune", 1) -> 3 (not 2).
- copies >= 1 is a precondition; copies of 0 or less are not intended to occur and have no required behaviour.
- lend: add_book("Dune", 1); lend("ann", "Dune") -> True; lend("bob", "Dune") -> False (none left, nothing changes); lend("ann", "Emma") -> False (unknown title).
- Same member twice: add_book("Dune", 2); lend("ann", "Dune") -> True; lend("ann", "Dune") -> True; on_shelf("Dune") -> 0. There is no per-title limit.
- give_back: after the above, give_back("ann", "Dune") -> True; on_shelf("Dune") -> 1; give_back("bob", "Dune") -> False; give_back("ann", "Dune") -> True; give_back("ann", "Dune") -> False (she holds none now).
- on_shelf("Nope") -> 0.

## Level 2
Setup S: add_book("Dune", 3); add_book("Emma", 1); lend("ann","Dune"); lend("bob","Dune"); lend("ann","Emma"); lend("cy","Emma") (fails, no copy left).
- holdings("ann") -> ["Dune", "Emma"]; holdings("bob") -> ["Dune"]; holdings("zed") -> [].
- After also lend("ann","Dune") (a second copy): holdings("ann") -> ["Dune", "Dune", "Emma"].
- most_lent(2) on S -> ["Dune", "Emma"] (Dune lent 2 times, Emma 1; the failed lend by cy is not counted).
- most_lent(1) -> ["Dune"]; most_lent(10) -> ["Dune", "Emma"] (only lent titles); most_lent(0) -> [].
- Counts never go down: give_back does not reduce a title's lend count.
- Tie: titles "Zed" and "Abe" each lent once -> ["Abe", "Zed"].

## Level 3
- Limit: after add_book("A",5) and lend("ann","A") three times, lend("ann","A") -> False and on_shelf("A") stays 2. Holdings of 1 of each of three different titles also total 3.
- wait_for on a title with a copy on the shelf: add_book("A",1); wait_for("ann","A") -> 0, and ann is NOT queued.
- wait_for with no copy: add_book("A",1); lend("bob","A") -> True; wait_for("ann","A") -> 1; wait_for("cy","A") -> 2; wait_for("ann","A") -> 1 (keeps place).
- wait_for on an unknown title: wait_for("ann","Ghost") -> 1 (queued; nothing on the shelf).
- Hand-over on give_back: continuing, give_back("bob","A") -> True; ann now holds A (holdings("ann") -> ["A"]); on_shelf("A") -> 0; the queue is now [cy]: wait_for("cy","A") -> 1.
- INTENDED reading of hand-over: the 3-copy limit is NOT applied to a hand-over (the copy goes to the first queued member even if they hold 3). A hand-over counts as a successful lend for most_lent.
- Hand-over from add_book (fresh desk): wait_for("ann","A") -> 1; wait_for("cy","A") -> 2; add_book("A",3) -> 3 (owned: 2 held + 1 on the shelf); holdings("ann") -> ["A"]; holdings("cy") -> ["A"]; on_shelf("A") -> 1; the queue is now empty.
- The lend limit applies to lend only (and wait_for returning 0 does not check the limit).

## Level 4
- add_book("Dune",2); lend("ann","Dune"); lose("ann","Dune") -> True; audit() -> {"Dune": 1}; add_book("Dune",1) -> 2 (one lost copy is not counted).
- lose("ann","Dune") again -> False (she holds none). lose("zed","Dune") -> False.
- Single copy lost: add_book("Emma",1); lend("bob","Emma"); lose("bob","Emma") -> True; audit() has no key "Emma". If Emma is added again, add_book("Emma",1) -> 1.
- audit counts shelf plus held copies. Queued members do not count. audit() on a new desk -> {}.
- Losing a copy does not change most_lent counts. holdings no longer lists the lost copy.
