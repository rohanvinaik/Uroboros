# room_booking

Class RoomBooking. Four levels; each level's brief repeats every earlier requirement and each level is run on its own.
An example group starts from a fresh object unless it says it continues.

## Level 1
- add_room("A") -> True; add_room("A") -> False.
- book("A","ann",9,11) -> True; bookings_of("A") -> ["ann@9-11"].
- book("A","bob",10,12) -> False (overlaps hour 10); book("A","bob",11,12) -> True (back-to-back is fine); book("A","cy",8,9) -> True.
- bookings_of("A") -> ["cy@8-9","ann@9-11","bob@11-12"] (ordered by start).
- book("A","dee",5,5) -> False; book("A","dee",6,5) -> False (end not after start).
- book("Z","ann",1,2) -> False (no such room); bookings_of("Z") -> []; bookings_of of an empty room -> [].
- A booking inside another (book("A","x",9,10) when ann holds 9-11) -> False; one that covers another (8,12) -> False.
- The same guest may hold several bookings in a room or in several rooms.

## Level 2
Setup: add_room("B"); add_room("A"); book("A","ann",9,11).
- is_free("A",11,12) -> True; is_free("A",10,12) -> False; is_free("A",9,9) -> False (end not after start); is_free("Z",1,2) -> False (unknown room).
- find_room(9,10) -> "B" (A is taken); find_room(11,12) -> "A" (A is free and first alphabetically, even though B was added first).
- After book("B","bob",9,10): find_room(9,10) -> None.
- find_room(5,5) -> None; find_room with no rooms -> None.

## Level 3
Setup: add_room("A"); add_room("B"); book("A","ann",9,11); book("B","ann",1,2); book("A","bob",11,12).
- guest_hours("ann") -> 3 (2 + 1); guest_hours("bob") -> 1; guest_hours("zed") -> 0.
- cancel("A","ann",9) -> True; guest_hours("ann") -> 1; is_free("A",9,11) -> True.
- cancel("A","ann",9) -> False (already gone); cancel("A","ann",10) -> False (starts must match exactly); cancel("A","bob",9) -> False (wrong guest); cancel("Z","ann",9) -> False.
- A cancelled slot can be booked again by anyone.

## Level 4
Setup: add_room("A"); book("A","ann",9,11); book("A","bob",13,14).
- move("A","ann",9,10) -> True (becomes 10-12; overlaps only its own old hours); bookings_of("A") -> ["ann@10-12","bob@13-14"].
- Then move("A","ann",10,12) -> False (it would become 12-14, overlapping bob 13-14); bookings_of("A") still -> ["ann@10-12","bob@13-14"].
- Then move("A","ann",10,11) -> True (it becomes 11-13, which ends exactly when bob starts; back-to-back is fine); bookings_of("A") -> ["ann@11-13","bob@13-14"].
- Then move("A","ann",11,11) -> True with no change (a booking does not conflict with itself).
- move("A","zed",11,12) -> False (no such booking); move("A","ann",9,0) -> False (ann's booking now starts at 11, none starts at 9).
- The booking keeps its length: a 2-hour booking stays 2 hours.
