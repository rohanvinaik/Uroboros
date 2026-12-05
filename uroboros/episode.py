"""The episode record: one complete, machine-readable episode per run (docs/BUILD_SPEC.md, L7, the episode.py row, The episode
record; docs/rulings.md, 2026-12-05).

Rohan's words behind it, 2026-12-05: "What I'm trying to do is what I've told you--produce a machine-readable record of the trace
of what happened, the full problem-solving process, sequential actions, full history, etc, that is sufficient to record the entire
problem-solving process, sufficient to then be used to later train a learning network of the type that I've laid out earlier, the
law-driven problem-solving network that encodes the logic of coding." The reading he confirmed ("Yes, correct"): one episode per
run whose every step records the state, the move and why it was chosen over the others, what every channel reported back, and how
the state changed. Asked whether a step is a move or an instrument call: "Both of them". Prompt 878: the record keeps "what it
tried vs what the state it was given at that stage was, and the *resultant* errors that remain". Communicating Determinism:
absence is never rendered as emptiness, so an absent value is null here and an empty one is an empty one.

Interface (the first part: the encoding).
    encode(value) -> JSON data. Pure and total over every type reachable from state.State. Every object carries a "type" tag:
        a dataclass or NamedTuple of this package is {"type": "<module>.<Class>", "fields": {name: encoded}}; a tuple is
        {"type": "tuple", "items": [...]}; a set or frozenset the same with its items in one canonical order; a dict is
        {"type": "dict", "items": [[key, value], ...]} in its own order; bytes {"type": "bytes", "hex"}; a complex number
        {"type": "complex", "real", "imag"}; a non-finite float {"type": "float", "value": "nan" | "inf" | "-inf"}; the one
        singleton evaluate.UNLISTED {"type": "singleton", "name"}. None is null, a bool, an int, a finite float and a str are
        themselves, a list is a list. A value with no form here is {"type": "opaque", "class", "repr"}: kept, named, never
        dropped (no value reachable from a State is opaque; a test walks real States for it).
    decode(data) -> the value, equal to the one encoded and of the same types. A tag outside this package's own modules, or one
        naming no class, is a ValueError: the decoder imports nothing it was not given a package name for.
    dumps(data) -> str: the canonical text (sorted keys, no spaces, ASCII, no bare NaN). digest_of(data) -> str: the sha256 hex of
        its UTF-8 bytes.

Standard library and this package's own types.
"""

import dataclasses
import hashlib
import importlib
import json
import math
from dataclasses import dataclass
from typing import Any

from uroboros import evaluate

PACKAGE = "uroboros"
_SINGLETONS = {"uroboros.evaluate.UNLISTED": evaluate.UNLISTED}
_NON_FINITE = {"nan": math.nan, "inf": math.inf, "-inf": -math.inf}


@dataclass(frozen=True)
class Opaque:
    """A value the encoder has no form for, as it decodes: its class and its repr, nothing dropped."""

    class_name: str
    repr: str


def dumps(data: Any) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest_of(data: Any) -> str:
    return hashlib.sha256(dumps(data).encode("utf-8")).hexdigest()


# Encoding.

def encode(value: Any) -> Any:
    kind = type(value)
    if value is None or kind in (bool, int, str):
        return value
    if kind is float:
        return value if math.isfinite(value) else _tagged("float", value=_non_finite_name(value))
    if kind is list:
        return [encode(item) for item in value]
    if kind is tuple:
        return _tagged("tuple", items=[encode(item) for item in value])
    if kind in (set, frozenset):
        return _tagged(kind.__name__, items=_canonical(encode(item) for item in value))
    if kind is dict:
        return _tagged("dict", items=[[encode(key), encode(item)] for key, item in value.items()])
    return _encode_other(value)


def _encode_other(value: Any) -> Any:
    kind = type(value)
    if kind is bytes:
        return _tagged("bytes", hex=value.hex())
    if kind is complex:
        return _tagged("complex", real=encode(value.real), imag=encode(value.imag))
    for name, singleton in _SINGLETONS.items():
        if value is singleton:
            return _tagged("singleton", name=name)
    if isinstance(value, Opaque):
        return _tagged("opaque", **{"class": value.class_name, "repr": value.repr})
    if _importable(kind) and dataclasses.is_dataclass(value):
        return _tagged(_qualified(kind), fields={f.name: encode(getattr(value, f.name)) for f in dataclasses.fields(value)})
    if _importable(kind) and isinstance(value, tuple) and hasattr(kind, "_fields"):
        return _tagged(_qualified(kind), fields={name: encode(item) for name, item in zip(kind._fields, value)})
    return _tagged("opaque", **{"class": f"{kind.__module__}.{kind.__qualname__}", "repr": repr(value)})


def _tagged(tag: str, **parts: Any) -> dict:
    return {"type": tag, **parts}


def _non_finite_name(value: float) -> str:
    return "nan" if math.isnan(value) else ("inf" if value > 0 else "-inf")


def _canonical(items) -> list:
    """The encoded members of a set, in one order whatever the set's iteration order."""
    return sorted(items, key=dumps)


def _qualified(kind: type) -> str:
    return f"{kind.__module__}.{kind.__qualname__}"


def _importable(kind: type) -> bool:
    """A class of this package that decode can find again by its tag."""
    if not kind.__module__.startswith(PACKAGE + "."):
        return False
    try:
        return _resolve(_qualified(kind)) is kind
    except ValueError:
        return False


def _resolve(tag: str) -> type:
    parts = tag.split(".")
    if len(parts) < 3 or parts[0] != PACKAGE:
        raise ValueError(f"no class of this package is named {tag!r}")
    try:
        found: Any = importlib.import_module(".".join(parts[:2]))
        for name in parts[2:]:
            found = getattr(found, name)
    except (ImportError, AttributeError):
        raise ValueError(f"no class of this package is named {tag!r}") from None
    if not isinstance(found, type):
        raise ValueError(f"{tag!r} is not a class")
    return found


# Decoding.

def decode(data: Any) -> Any:
    if isinstance(data, list):
        return [decode(item) for item in data]
    if not isinstance(data, dict):
        return data
    tag = data.get("type")
    if not isinstance(tag, str):
        raise ValueError("an encoded object carries a string type tag")
    simple = _DECODERS.get(tag)
    if simple is not None:
        return simple(data)
    return _decode_class(tag, data)


def _decode_tuple(data: dict) -> tuple:
    return tuple(decode(item) for item in data["items"])


def _decode_dict(data: dict) -> dict:
    return {decode(key): decode(item) for key, item in data["items"]}


def _decode_float(data: dict) -> float:
    return _NON_FINITE[data["value"]]


def _decode_singleton(data: dict) -> Any:
    if data["name"] not in _SINGLETONS:
        raise ValueError(f"no singleton is named {data['name']!r}")
    return _SINGLETONS[data["name"]]


_DECODERS = {
    "tuple": _decode_tuple,
    "set": lambda data: {decode(item) for item in data["items"]},
    "frozenset": lambda data: frozenset(decode(item) for item in data["items"]),
    "dict": _decode_dict,
    "bytes": lambda data: bytes.fromhex(data["hex"]),
    "complex": lambda data: complex(decode(data["real"]), decode(data["imag"])),
    "float": _decode_float,
    "singleton": _decode_singleton,
    "opaque": lambda data: Opaque(data["class"], data["repr"]),
}


def _decode_class(tag: str, data: dict) -> Any:
    kind = _resolve(tag)
    fields = {name: decode(item) for name, item in data["fields"].items()}
    if dataclasses.is_dataclass(kind):
        return _build_dataclass(kind, fields)
    if issubclass(kind, tuple) and hasattr(kind, "_fields"):
        return kind(**fields)
    raise ValueError(f"{tag!r} is neither a dataclass nor a named tuple")


def _build_dataclass(kind: type, fields: dict) -> Any:
    made = {f.name for f in dataclasses.fields(kind) if f.init}
    built = kind(**{name: item for name, item in fields.items() if name in made})
    for name, item in fields.items():
        if name not in made:
            object.__setattr__(built, name, item)
    return built
