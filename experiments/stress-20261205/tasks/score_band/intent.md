# score_band

Function: band(score) -> str.

Bands (lower bound inclusive, upper bound exclusive, except A which includes 100):
- band(100) -> "A"; band(90) -> "A"; band(89) -> "B"; band(80) -> "B"; band(79) -> "C"; band(70) -> "C"; band(69) -> "F"; band(0) -> "F".
- Outside 0..100: band(-1) raises ValueError; band(101) raises ValueError.

Sentence by sentence:
1-4. Exactly the boundaries above. No open points; the boundary values 90, 80, 70 belong to the higher band.
5. "The band is returned as the one-letter string." The return is the string "A", "B", "C" or "F", nothing else.
6. "A score below 0 or above 100 raises ValueError." Both ends raise; 0 and 100 do not.
