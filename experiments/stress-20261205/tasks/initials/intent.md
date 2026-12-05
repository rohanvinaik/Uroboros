# initials

Function: initials(name) -> str.

- initials("ada  lovelace") -> "AL"            (two spaces between words count as one separator)
- initials("  grace brewster hopper ") -> "GBH"
- initials("") -> ""
- initials("   ") -> ""
- initials("x") -> "X"
Only the first character of each word is used; the rest is ignored. Only the space character is a separator.
