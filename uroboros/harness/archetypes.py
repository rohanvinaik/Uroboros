"""uroboros.harness.archetypes — control flow the model never writes (docs/ARCHITECTURE.md, The build, item 9).

ShortcutForge's lesson, measured there and confirmed here: a small model fills typed holes in a catalogued structure,
and never writes the structure. An archetype is a named Python body with expression holes; the contract author names
one and its parameters, and seating expands it into the function's ``ast_template``.

Frozen shapes (change only with the integrator):

form      A function entry may carry ``"archetype": {"name": <catalogue name>, "params": {<name>: <value>}}`` in place
          of an ``ast_template``. Seating expands it (``expand``) into an ``ast_template`` whose holes are ``expr`` and
          whose ``syntax`` is the archetype's; the original ``archetype`` entry is kept beside it for the record.
catalogue ``CATALOG[name] = {"doc": str, "params": {<name>: <kind>}, "source": "<Python with HOLE_<slot> names and
          {param} placeholders>", "holes": {<slot>: "<what the hole computes>"}, "syntax": {...}}``.
"""

from __future__ import annotations

CATALOG: dict = {}


def expand(archetype: dict, function: dict) -> tuple:
    """``("expanded", ast_template)`` for a function entry's archetype, or ``(code, None)``: ``unknown:<name>`` ·
    ``params:<what>`` · ``bad_source:<why>``."""
    raise NotImplementedError
