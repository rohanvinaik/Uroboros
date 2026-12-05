# parse_quantity

Function: parse_quantity(text) -> int.

- parse_quantity(" 12 ") -> 12
- parse_quantity("007") -> 7
- parse_quantity("0") -> 0
- parse_quantity("\t5\t") -> 5
Raises ValueError (and nothing else):
- parse_quantity("") ; parse_quantity("   ") (empty after stripping)
- parse_quantity("-3"); parse_quantity("+3") (sign counts as non-digit)
- parse_quantity("1.5"); parse_quantity("12a"); parse_quantity("1 2") (a space inside is not a digit)
Only ASCII digits 0-9 are digits. Spaces and tabs are the only stripped characters.
