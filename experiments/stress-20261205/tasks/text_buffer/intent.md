# text_buffer

Class TextBuffer.

Sequence, all on one buffer:
- append("hello"); append(" world"); contents() -> "hello world"
- delete_last(3); contents() -> "hello wo"
- undo() -> True; contents() -> "hello world"   (the delete is reversed)
- undo() -> True; contents() -> "hello"          (the second append is reversed)
- undo() -> True; contents() -> ""
- undo() -> False; contents() -> ""

Sentence points:
- delete_last(n) with n larger than the length empties the buffer: buffer "ab", delete_last(5) -> contents() == ""; a following undo() restores "ab".
- OPEN POINT, intended reading: append("") and delete_last(0) still COUNT as actions: after append("x"); append(""); undo() -> True and contents() is still "x"; another undo() -> True and contents() is "".
- undo does not itself become an action that can be undone (there is no redo).
- A new append or delete_last after undos just adds a new action on top; the earlier undone actions are gone.
