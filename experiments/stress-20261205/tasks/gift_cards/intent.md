# gift_cards

Class GiftCards. Four levels; each level's brief repeats every earlier requirement and each level is run on its own.
An example group starts from a fresh object unless it says it continues.

## Level 1
- issue("G1",50) -> True; balance("G1") -> 50; issue("G1",70) -> False; balance("G1") -> 50.
- redeem("G1",20) -> True; balance("G1") -> 30; redeem("G1",31) -> False (all or nothing); balance -> 30; redeem("G1",30) -> True; balance("G1") -> 0 (a card at 0 still exists: balance is 0, not None).
- redeem("nope",1) -> False; balance("nope") -> None.
- "Ever been issued" matters from level 4 on; at this level it is the same as "exists".

## Level 2
Setup: issue("B",20); issue("A",20); issue("C",5); redeem("C",5).
- top_up("C",10) -> 10; top_up("none",5) -> None.
- (before the top_up) total_outstanding() -> 40; codes_by_balance() -> ["A:20","B:20","C:0"] (tie A before B; the emptied card is listed).
- After top_up("C",10): total_outstanding() -> 50; codes_by_balance() -> ["A:20","B:20","C:10"].
- Empty store: total_outstanding() -> 0; codes_by_balance() -> [].

## Level 3
Setup: issue("G",50); set_expiry("G",10) -> True; set_expiry("none",10) -> False.
- redeem_on(10,"G",20) -> True (day 10 is the last usable day); balance("G") -> 30.
- redeem_on(11,"G",5) -> False; balance("G") -> 30 (unchanged).
- balance_on(10,"G") -> 30; balance_on(11,"G") -> 0; balance_on(11,"none") -> None.
- redeem("G",5) -> True even after day 10 (plain redeem ignores expiry); balance("G") -> 25; total_outstanding() counts G at 25.
- No expiry: issue("H",7); redeem_on(999,"H",7) -> True.
- set_expiry again replaces the earlier day: set_expiry("G",20) makes redeem_on(15,"G",1) -> True.

## Level 4
Setup: issue("K",10); issue("X",25); set_expiry("X",5); issue("K2",4).
Steps in order:
- combine("K","X") -> True; balance("K") -> 35; balance("X") -> None; K has no expiry, so redeem_on(100,"K",1) -> True and balance("K") -> 34. (K keeps its own expiry, here none; X's expiry day 5 is NOT carried over.)
- issue("X",1) -> False (a combined-away code is never reissued).
- combine("K","X") -> False (X no longer exists); combine("K","K") -> False; combine("K","nope") -> False; combine("nope","K") -> False.
- void("K") -> 34 (the balance it held); balance("K") -> None; void("K") -> None; issue("K",5) -> False.
- total_outstanding() and codes_by_balance() leave out nonexistent cards.
- Combining a card with balance 0: issue("Z",3); redeem("Z",3); combine("K2","Z") -> True and balance("K2") -> 4 (unchanged); balance("Z") -> None.
