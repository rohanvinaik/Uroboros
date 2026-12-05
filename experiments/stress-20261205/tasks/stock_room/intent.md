# stock_room

Class StockRoom. Four levels; each level's brief repeats every earlier requirement and each level is run on its own.
An example group starts from a fresh object unless it says it continues.

## Level 1
- receive("bolt",10) -> 10; receive("bolt",5) -> 15; on_hand("bolt") -> 15; on_hand("nut") -> 0.
- remove("bolt",15) -> True; on_hand("bolt") -> 0 (exactly enough is enough).
- remove("bolt",1) -> False (none left); remove("nut",1) -> False (never received).
- remove("bolt",3) when 2 on hand -> False and on_hand("bolt") still 2.

## Level 2
Setup: receive("bolt",10); receive("nut",3); receive("cog",3); receive("pin",1); remove("pin",1).
- low_stock(5) -> ["pin:0", "cog:3", "nut:3"] (pin has 0, emptied but still known; cog before nut on the tie).
- low_stock(3) -> ["pin:0"] (3 is not below 3); low_stock(0) -> []; low_stock(100) -> ["pin:0","cog:3","nut:3","bolt:10"].
- total_units() -> 16 on that setup (10+3+3+0). Empty room -> 0.

## Level 3
Setup: receive("bolt",10).
- reserve("o1","bolt",4) -> True; available("bolt") -> 6; on_hand("bolt") -> 10.
- reserve("o1","bolt",3) -> True (accumulates: o1 holds 7); available -> 3.
- reserve("o2","bolt",4) -> False (only 3 available); available -> 3.
- remove("bolt",4) -> False (4 > 3 available even though 10 on hand); remove("bolt",3) -> True; on_hand -> 7; available -> 0.
- release("o1") -> True; available("bolt") -> 7; release("o1") -> False; release("none") -> False.
- low_stock and total_units count on-hand units: after the reserves above total_units() is unchanged by reserve and release.
- reserve of an unknown sku: reserve("o3","ghost",1) -> False; available("ghost") -> 0.

## Level 4
Setup: receive("bolt",10); reserve("o1","bolt",4).
- ship("o1") -> True; on_hand("bolt") -> 6; available("bolt") -> 6 (the reservation is gone); shipped_units("bolt") -> 4.
- ship("o1") -> False (already shipped); release("o1") -> False; reserve("o1","bolt",1) -> False (id has shipped, even though stock exists).
- ship("zzz") -> False; shipped_units("nut") -> 0.
- ship covers every sku of the order: reserve("o2","bolt",1); reserve("o2","nut",1) (nut received); ship("o2") -> True; both shipped_units rise by 1.
- Release then ship: reserve("o3","bolt",2); release("o3") -> True; ship("o3") -> False (nothing reserved).
- After a release, the order id may be reserved again (only shipped ids are barred): reserve("o3","bolt",1) -> True.
