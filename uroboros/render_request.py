"""The move rendered as the writer's request (docs/BUILD_SPEC.md, L7, the render_request.py row; docs/SEMANTIC_COMPUTER.md, What
the writer sees; Communicating Determinism §6 and §9 item 8).

Rohan's words behind it. Prompt 284: "There should be no split between what the compiler enforces and what the writer is
told, they should be part of ONE loop." Prompts 270 and 258: the writer writes native Python; nothing here replaces it with a
grammar of Uroboros's own. Prompt 092: a repair "was just one, small semantic distinction away from being right", so it names
that one distinction. This is the prompt; render_enforcement.py is the theorem. Both derive from the one next_move.Move, never
from the State, and the tests are rendered by render_enforcement.histories_as_python, the one rendering of a test. They may
differ in wording, never in content.

Frozen interface (L7, unit 9):
    request(move, module, brief) -> str. A move that has no writer request (its kind is none of construct, reconstruct,
        repair, repair_prerequisite, form_move) is a ValueError. Plain text and fenced Python; no score, no count of passing
        or failing tests, no menu of alternatives. Sections, in this order, each only when non-empty:
        1. The one instruction, by kind.
        2. "Functions to write:" each open slot. construct and reconstruct: its header. repair, repair_prerequisite and
           form_move: the current def text when the move's context holds it (the def whose text begins with the slot's
           header up to its " ..."), else the header. (next_move.Move.context holds only the procedures the move does not
           open, so a Move from next_move.next_move never holds it; see the report of this unit.)
        3. "Read-only context (do not change):" the move's context, except a def shown in section 2.
        4. "Checks:" each test as histories_as_python renders it.
        5. repair only: "What is wrong:" with "The code behaves as if:" (the step's rival), "The contract says:" (its target)
           and "The difference:" (its description). A step of the operator authored_bound names the bound: its description.
        6. reconstruct only: "Refused:" one line per refusal, the slot path and the compiler's detail.
        7. "Do not write these again:" each excluded def text.
        8. form_move only: "Move:" the family and region, the move's detail, and its gate as the reason behaviour must not
           change.

Standard library, and the package's own types.
"""

from uroboros.brief import Brief
from uroboros.next_move import Move, Step
from uroboros.python_compiler import Slot
from uroboros.render_enforcement import histories_as_python

_INSTRUCTIONS = {
    "construct": 'Write the body of each function below so that every check under "Checks" holds.',
    "reconstruct": 'Your last reply was refused. Write these functions again so that the reasons under "Refused" no longer apply and every check holds.',
    "repair": "Change the function below so that it computes what the contract says, not what it computes now.",
    "repair_prerequisite": "Change the function below so that every check can run to its end.",
    "form_move": "Rewrite the function below as described, keeping its behaviour exactly the same.",
}
_EDITED_KINDS = ("repair", "repair_prerequisite", "form_move")
_AUTHORED_BOUND = "authored_bound"
_HEADER_TAIL = " ..."


def request(move: Move, module: str, brief: Brief) -> str:
    if move.kind not in _INSTRUCTIONS:
        raise ValueError(f"a {move.kind} move has no writer request")
    current = _current_texts(move)
    sections = [
        _INSTRUCTIONS[move.kind],
        _functions(move, current),
        _context(move, tuple(current.values())),
        _checks(move, module, brief),
        _wrong(move),
        _refused(move),
        _excluded(move),
        _form(move),
    ]
    return "\n\n".join(section for section in sections if section)


def _fenced(text: str) -> str:
    return f"```python\n{text.rstrip()}\n```"


def _titled(title: str, blocks: list[str]) -> str:
    return "" if not blocks else "\n\n".join([title] + blocks)


# 2. The functions to write.

def _current_texts(move: Move) -> dict[tuple[str, ...], str]:
    """The def text, from the move's context, of each open slot the writer edits. A construct or reconstruct writes anew."""
    if move.kind not in _EDITED_KINDS:
        return {}
    found = {}
    for slot in move.slots:
        text = next((text for text in move.context if _is_def_of(text, slot)), None)
        if text is not None:
            found[slot.path] = text
    return found


def _is_def_of(text: str, slot: Slot) -> bool:
    return text.lstrip().startswith(slot.header.strip().removesuffix(_HEADER_TAIL))


def _functions(move: Move, current: dict[tuple[str, ...], str]) -> str:
    return _titled("Functions to write:", [_fenced(current.get(slot.path, slot.header)) for slot in move.slots])


# 3. The read-only context.

def _context(move: Move, shown: tuple[str, ...]) -> str:
    return _titled("Read-only context (do not change):", [_fenced(text) for text in move.context if text not in shown])


# 4. The checks.

def _checks(move: Move, module: str, brief: Brief) -> str:
    return _titled("Checks:", [_fenced(source) for _id, source in histories_as_python(move, module, brief)])


# 5. What is wrong.

def _wrong(move: Move) -> str:
    if move.kind != "repair" or move.step is None:
        return ""
    return f"What is wrong:\n{_step_text(move.step)}"


def _step_text(step: Step) -> str:
    if step.operator == _AUTHORED_BOUND:
        return step.description
    return (f"The code behaves as if:\n{step.rival}\n\n"
            f"The contract says:\n{step.target}\n\n"
            f"The difference:\n{step.description}")


# 6. What was refused.

def _refused(move: Move) -> str:
    if move.kind != "reconstruct" or not move.refusals:
        return ""
    return "Refused:\n" + "\n".join(f"{'.'.join(path)}: {detail}" for path, _code, detail in move.refusals)


# 7. What not to write again.

def _excluded(move: Move) -> str:
    return _titled("Do not write these again:", [_fenced(text) for text in move.exclusions])


# 8. The form move.

def _form(move: Move) -> str:
    chosen = move.form_move
    if move.kind != "form_move" or chosen is None:
        return ""
    lines = ["Move:", f"family: {chosen.family}", f"region: {'.'.join(chosen.region)}"]
    if chosen.detail:
        lines.append(chosen.detail)
    lines.append(f"Behaviour must not change; the gate is: {chosen.gate}.")
    return "\n".join(lines)
