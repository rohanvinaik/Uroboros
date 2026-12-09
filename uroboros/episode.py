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
        {"type": "complex", "real", "imag"}; an int of 2**53 or more {"type": "int", "value": decimal text} (or "hex" when Python's own
        conversion limit refuses the decimal text), so no reader rounds it and encode is total; a non-finite float {"type": "float", "value": "nan" | "inf" | "-inf"}; the one
        singleton evaluate.UNLISTED {"type": "singleton", "name"}. None is null, a bool, an int, a finite float and a str are
        themselves, a list is a list. A value with no form here is {"type": "opaque", "class", "repr"}: kept, named, never
        dropped (no value reachable from a State is opaque; a test walks real States for it).
    decode(data) -> the value, equal to the one encoded and of the same types. A tag outside this package's own modules, or one
        naming no class, is a ValueError: the decoder imports nothing it was not given a package name for.
    dumps(data) -> str: the canonical text (sorted keys, no spaces, ASCII, no bare NaN). digest_of(data) -> str: the sha256 hex of
        its UTF-8 bytes.

The second part: the record on disk (<out>/episode/).
    open_episode(directory) -> Episode: creates directory/episode.jsonl and directory/objects/. An existing non-empty
        episode.jsonl is refused with FileExistsError: an episode is never overwritten.
    put(episode, data: bytes) -> str: the object objects/<sha256 of data> holds exactly data; the digest is returned; writing an
        existing digest is a no-op. put_text(episode, text) stores the text's UTF-8 bytes; put_value(episode, value) the
        canonical text of encode(value).
    ref(episode, value): a str of at most INLINE_TEXT characters, or a value whose canonical encoding is at most INLINE_JSON
        characters, stands for itself (the encoding, for a value); anything larger is {"object": digest} of its text or of its
        canonical encoding, with the kind of what it names: {"object": digest, "kind": "text"} (the UTF-8 text itself) or
        {"object": digest, "kind": "json"} (the canonical JSON of an encoding). Only a reference is a JSON object with the keys
        "object" and "kind"; an encoded value always has "type". read(directory, value) gives back what a ref stands for. The plain
        digest fields (header brief and declarations: text; step state, state_after: a fielded State, see load_state) name their kind by their field.
    Entries, each {"seq", "kind", ...} appended to episode.jsonl as one canonical line, kinds fixed (docs/EPISODE.schema.json):
        header(...): first. begin_step(episode, state, move, trace): "step", written when the move is chosen, with the digest of
        the encoded State the controller read, the Move as encoded and the eligibility of every rule. call(episode, instrument,
        inputs, outputs, state): one "call" for an instrument call, written when its result has been taken into the run's
        facts, with the digest of the State assembled then and the delta from the entry before. note_transition and
        note_counter keep what the step's consequence will say. end_step(episode, state): "consequence", closing the step.
        outcome(...): last. A call outside an open step is a RuntimeError, not a silent drop.
    delta(episode, before, after) -> {field name: {"added": [...], "removed": [...]} or {"reordered": true} or {"before", "after"}}:
        for each State field whose encoding differs, the items added and removed when it is a tuple, else its two encodings; each
        item or encoding through ref.

Standard library and this package's own types.
"""

import dataclasses
import gzip
import hashlib
import importlib
import importlib.metadata
import importlib.util
import json
import math
import subprocess
import sys
import urllib.request
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from uroboros import bank_lint, evaluate, model_client
from uroboros.next_move import Eligibility, Move
from uroboros.state import State

PACKAGE = "uroboros"
_SINGLETONS = {"uroboros.evaluate.UNLISTED": evaluate.UNLISTED}
EXACT_INTS = 2 ** 53  # an integer of this size or more is tagged, so no reader of the JSON rounds it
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
    if kind is int and abs(value) >= EXACT_INTS:
        return _big_int(value)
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
        return _tagged(_qualified(kind), fields={f.name: _encode_field(f, getattr(value, f.name)) for f in dataclasses.fields(value)})
    if _importable(kind) and isinstance(value, tuple) and hasattr(kind, "_fields"):
        return _tagged(_qualified(kind), fields={name: encode(item) for name, item in zip(kind._fields, value)})
    return _tagged("opaque", **{"class": f"{kind.__module__}.{kind.__qualname__}", "repr": repr(value)})


def _encode_field(field_: dataclasses.Field, value: Any) -> Any:
    """A field's value; a function held in a field that no comparison reads (a Premise's test: reading_types.Premise) is behaviour, not data, and
    is null here: the premise is kept by its id, source, kind, identity and what it affirms, which is all of it that has a meaning to a reader."""
    if field_.compare is False and callable(value):
        return None
    return encode(value)


def _big_int(value: int) -> dict:
    """An integer a double cannot hold exactly, as its decimal text; one too long for Python's own decimal conversion limit as
    hex, so encode is total over any size."""
    try:
        return _tagged("int", value=str(value))
    except ValueError:
        return _tagged("int", hex=format(value, "x"))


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
    "int": lambda data: int(data["value"]) if "value" in data else int(data["hex"], 16),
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


# The record on disk.

FORMAT = "uroboros-episode/1"
FILE_NAME = "episode.jsonl"
OBJECTS = "objects"
COMPRESSED = ".gz"
LINK_LIMIT = 4096  # a sub-value whose canonical text is longer than this is stored as an object of its own and linked
INLINE_TEXT = 200
INLINE_JSON = 400
TEXT = "text"
JSON = "json"
KINDS = ("header", "step", "call", "consequence", "outcome")


@dataclass
class Episode:
    directory: Path
    seq: int = 0
    step: int = 0
    call: int = 0
    open: bool = False
    closed: bool = False  # the outcome has been written: nothing is written after it
    last: Any = None  # the encoded State of the latest entry that carries one: what the next delta is taken from
    entered: Any = None  # the encoded State the open step began with
    transition: dict | None = None
    counters: list = field(default_factory=list)
    unsent: dict | None = None  # a request the open step did not send because it repeated an earlier one


def open_episode(directory: Path) -> Episode:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / OBJECTS).mkdir(exist_ok=True)
    path = directory / FILE_NAME
    if path.exists() and path.stat().st_size > 0:
        raise FileExistsError(f"an episode already exists at {path}; an episode is never overwritten")
    path.touch(exist_ok=True)
    return Episode(directory)


def put(episode: Episode, data: bytes) -> str:
    """Store data as objects/<sha256 of data>.gz, gzip-compressed with a fixed timestamp so the file is the same whenever written;
    the digest is of the uncompressed bytes."""
    name = hashlib.sha256(data).hexdigest()
    target = episode.directory / OBJECTS / f"{name}{COMPRESSED}"
    if not target.exists():
        target.write_bytes(gzip.compress(data, mtime=0))
    return name


def get(directory: Path, digest: str) -> bytes:
    """The bytes the digest names. An object written plain (before objects were compressed) is read as it is."""
    target = directory / OBJECTS / f"{digest}{COMPRESSED}"
    if target.exists():
        return gzip.decompress(target.read_bytes())
    return (directory / OBJECTS / digest).read_bytes()


def put_text(episode: Episode, text: str) -> str:
    return put(episode, text.encode("utf-8"))


def put_value(episode: Episode, value: Any) -> str:
    return put_text(episode, dumps(encode(value)))


def ref(episode: Episode, value: Any) -> Any:
    if type(value) is str:
        return value if len(value) <= INLINE_TEXT else {"object": put_text(episode, value), "kind": TEXT}
    return ref_encoded(episode, encode(value))


def ref_encoded(episode: Episode, data: Any) -> Any:
    text = dumps(data)
    return data if len(text) <= INLINE_JSON else {"object": put_text(episode, text), "kind": JSON}


def read(directory: Path, value: Any) -> Any:
    """What a ref stands for: the text or the decoded value of the object a reference names (by its kind), else the inline value
    decoded. A reference of any other kind is a ValueError."""
    if isinstance(value, dict) and set(value) == {"object", "kind"}:
        if value["kind"] not in (TEXT, JSON):
            raise ValueError(f"an object of kind {value['kind']!r}: a reference is text or json")
        raw = get(directory, value["object"])
        return raw.decode("utf-8") if value["kind"] == TEXT else decode(json.loads(raw))
    return decode(value)


def _append(episode: Episode, kind: str, fields: dict) -> dict:
    entry = {"seq": episode.seq, "kind": kind, **fields}
    with (episode.directory / FILE_NAME).open("a", encoding="utf-8") as handle:
        handle.write(dumps(entry) + "\n")
        handle.flush()
    episode.seq += 1
    return entry


def shatter(data: Any, store) -> Any:
    """An encoded value with every sub-value whose canonical text is longer than LINK_LIMIT stored as an object of its own (store
    takes the text and returns its digest) and replaced by {"link": digest}, bottom up, so two values that share a large part share
    that part's objects at every depth. An encoded value never holds a JSON object without a "type", so a link is not mistaken."""
    if isinstance(data, list):
        node: Any = [shatter(item, store) for item in data]
    elif isinstance(data, dict):
        node = {key: shatter(item, store) for key, item in data.items()}
    else:
        return data
    text = dumps(node)
    return {"link": store(text)} if len(text) > LINK_LIMIT else node


def expand(directory: Path, data: Any, seen: dict | None = None) -> Any:
    """The inverse of shatter: each link replaced by the value of the object it names, recursively."""
    seen = {} if seen is None else seen
    if isinstance(data, list):
        return [expand(directory, item, seen) for item in data]
    if not isinstance(data, dict):
        return data
    if set(data) == {"link"}:
        if data["link"] not in seen:
            seen[data["link"]] = expand(directory, json.loads(get(directory, data["link"])), seen)
        return seen[data["link"]]
    return {key: expand(directory, item, seen) for key, item in data.items()}


def _field_digest(item: Any, store) -> str:
    """The digest of a field's object: the shattered encoding's own, or the link's target when the whole field was large."""
    shattered = shatter(item, store)
    if isinstance(shattered, dict) and set(shattered) == {"link"}:
        return shattered["link"]
    return store(dumps(shattered))


def _fielded(data: dict, store) -> dict:
    """The object a State is stored as: its class and, for each field, the digest of the field's (shattered) encoding."""
    return {"type": "fielded", "class": data["type"], "fields": {name: _field_digest(item, store) for name, item in data["fields"].items()}}


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def state_digest(data: dict) -> str:
    """The digest of an encoded State: that of its fielded object, each field named by the digest of its own shattered encoding."""
    return digest_of(_fielded(data, _hash))


def put_state(episode: Episode, state: State) -> str:
    return _store_state(episode, encode(state))


def _store_state(episode: Episode, data: dict) -> str:
    """Store each field's encoding as its own object and the map from field name to digest as the State's object, so a field that
    did not change is one object however many States hold it."""
    return put_text(episode, dumps(_fielded(data, lambda text: put_text(episode, text))))


def load_state(directory: Path, digest: str) -> dict:
    """The encoded State a state digest names, reassembled exactly from its field objects."""
    mapping = json.loads(get(directory, digest))
    if mapping.get("type") != "fielded":
        raise ValueError(f"object {digest} is not a fielded State")
    seen: dict = {}
    fields = {name: expand(directory, json.loads(get(directory, part)), seen) for name, part in mapping["fields"].items()}
    return {"type": mapping["class"], "fields": fields}


def _state_object(episode: Episode, state: State) -> tuple[str, Any]:
    data = encode(state)
    return _store_state(episode, data), data


def header(episode: Episode, *, brief: str, declarations: str, module: str, authority: str, ceiling: dict, timeouts: dict,
           detective: bool, found: dict, start_from: str | None = None) -> dict:
    """The first entry: what the run was given and what it ran on. found is environment()'s answer: a value it could not read is null.
    start_from is the text of the file the build starts from (--from), stored as its text digest; null when there is none."""
    return _append(episode, "header", {
        "format": FORMAT, "brief": put_text(episode, brief), "declarations": put_text(episode, declarations),
        "module": module, "authority": authority, "ceiling": ceiling, "timeouts": timeouts, "detective": detective,
        "model": model_client.MODEL, "temperature": _temperature(), "start_from": None if start_from is None else put_text(episode, start_from),
        **found,
        "started": datetime.now(UTC).isoformat(timespec="seconds"),
    })


def _temperature() -> float:
    import inspect

    return inspect.signature(model_client.chat).parameters["temperature"].default


def begin_step(episode: Episode, state: State, move: Move, trace: tuple[Eligibility, ...], facts: dict | None = None) -> dict:
    if episode.open:
        raise RuntimeError("a step is open: its consequence is not written")
    digest, data = _state_object(episode, state)
    episode.step += 1
    episode.call = 0
    episode.open = True
    episode.last = episode.entered = data
    episode.transition, episode.counters, episode.unsent = None, [], None
    return _append(episode, "step", {
        "step": episode.step, "state": digest, "decision": encode(move), "run_facts": _facts(episode, facts),
        "eligibility": [{"rule": e.rule, "eligible": e.eligible, "reason": e.reason} for e in trace],
    })


def call(episode: Episode, instrument: str, inputs: dict, outputs: dict, state: State, facts: dict | None = None) -> dict:
    """One instrument call of the open step, written when its result is in the run's facts: state is assembled from them then."""
    if not episode.open:
        raise RuntimeError(f"the {instrument} call is outside a step")
    digest, data = _state_object(episode, state)
    changed = delta(episode, episode.last, data)
    episode.last = data
    episode.call += 1
    return _append(episode, "call", {
        "step": episode.step, "call": episode.call, "instrument": instrument,
        "inputs": {name: ref(episode, item) for name, item in inputs.items()},
        "outputs": {name: ref(episode, item) for name, item in outputs.items()},
        "state_after": digest, "delta": changed, "run_facts": _facts(episode, facts),
    })


def _facts(episode: Episode, facts: dict | None) -> Any:
    """The run's own facts outside the State that steer it (the loop's memory: what was remeasured, asked, kept, pending,
    resolved), as one encoded value; null when the caller gave none."""
    return None if facts is None else ref_encoded(episode, encode(facts))


def note_unsent(episode: Episode, request: str, request_digest: str, state_digest: str, kind: str) -> None:
    """The open step's request that was not sent, because an earlier one was identical with the State unchanged."""
    episode.unsent = {"request": ref(episode, request), "request_digest": request_digest, "state_digest": state_digest, "kind": kind}


def summary(changed: Any) -> dict:
    """A transition as the record states it: its rungs, step code, the obligations gained and lost, the protected ones, every
    change and the reasons."""
    codes_of = {oid: code for oid, code in changed.changes}
    return {
        "rung_before": changed.rungs[0], "rung_after": changed.rungs[1], "step": changed.step,
        "gained": sorted(oid for oid, code in codes_of.items() if code == "gained"),
        "lost": sorted(oid for oid, code in codes_of.items() if code == "lost"),
        "protected": sorted(changed.protected), "changes": [list(pair) for pair in changed.changes],
        "reasons": [list(pair) for pair in changed.reasons],
    }


def note_transition(episode: Episode, changed: Any, accepted: bool) -> None:
    """The transition the open step's candidate made against the incumbent, and whether it was accepted."""
    episode.transition = {**summary(changed), "accepted": accepted}


def note_counter(episode: Episode, name: str, before: int, after: int, progressed: bool) -> None:
    episode.counters.append({"counter": name, "before": before, "after": after, "progress": progressed})


def end_step(episode: Episode, state: State, facts: dict | None = None) -> dict:
    digest, data = _state_object(episode, state)
    changed = delta(episode, episode.entered, data)
    episode.open, episode.last = False, data
    return _append(episode, "consequence", {
        "step": episode.step, "transition": episode.transition, "counters": episode.counters or None,
        "unsent_request": episode.unsent, "state_after": digest, "delta": changed, "run_facts": _facts(episode, facts),
    })


def outcome(episode: Episode, *, result: str, reason: str | None, report: dict | None, files: list[str] | None) -> dict:
    """The last entry, written once: a second is a RuntimeError. A reason or a list of files that is empty is absent, so null."""
    if episode.closed:
        raise RuntimeError("the episode has its outcome already")
    episode.closed = True
    return _append(episode, "outcome", {"outcome": result, "reason": reason or None, "report": report,
                                        "files": files or None})


# The delta between two encoded States.

def delta(episode: Episode, before: dict, after: dict) -> dict:
    return {
        name: _field_delta(episode, before["fields"][name], new)
        for name, new in after["fields"].items() if before["fields"][name] != new
    }


def _field_delta(episode: Episode, old: Any, new: Any) -> dict:
    if _is_tuple(old) and _is_tuple(new):
        return _items_delta(episode, old["items"], new["items"])
    return {"before": ref_encoded(episode, old), "after": ref_encoded(episode, new)}


def _is_tuple(data: Any) -> bool:
    return isinstance(data, dict) and data.get("type") == "tuple"


def _items_delta(episode: Episode, old: list, new: list) -> dict:
    gone = Counter(dumps(item) for item in old)
    came = Counter(dumps(item) for item in new)
    added = [item for item in new if not _spend(gone, dumps(item))]
    removed = [item for item in old if not _spend(came, dumps(item))]
    if not added and not removed:
        return {"reordered": True}
    return {"added": [ref_encoded(episode, item) for item in added], "removed": [ref_encoded(episode, item) for item in removed]}


def _spend(available: Counter, key: str) -> bool:
    """True, using one of the available copies, when key is among them."""
    if available[key] > 0:
        available[key] -= 1
        return True
    return False


# The environment a run ran on.

REVISION_TIMEOUT = 10.0
OLLAMA_TIMEOUT = 5.0
RUFF_TIMEOUT = 30.0
ENGINES = (("detective", "Detective"), ("wesker", "Wesker"))
PACKAGES = ("pytest", "hypothesis")


def unavailable() -> dict:
    """What the header holds when the environment was not read: every value null, never guessed."""
    return {"model_digest": None, "repos": None, "ruff": None, "python": None, "pytest": None, "hypothesis": None}


def environment(*, run=subprocess.run, urlopen=urllib.request.urlopen, find=importlib.util.find_spec,
                version=importlib.metadata.version) -> dict:
    """The environment of this machine, read now from the sources given (the real ones by default); a value whose source cannot be
    read is null. repos holds, for Uroboros, Detective and Wesker, the revision and whether the working tree has changes
    (`git status --porcelain`), or null for a repository that cannot be read."""
    roots: dict[str, Path | None] = {"uroboros": Path(__file__).resolve().parent.parent}
    for key, package in ENGINES:
        spec = find(package)
        roots[key] = Path(spec.origin).resolve().parent.parent if spec is not None and spec.origin else None
    return {"model_digest": _ollama_digest(urlopen), "repos": {key: _repository(root, run) for key, root in roots.items()},
            "ruff": _ruff_version(run), "python": ".".join(str(part) for part in sys.version_info[:3]),
            **{name: _package_version(name, version) for name in PACKAGES}}


def _git(root: Path, arguments: list[str], run) -> str | None:
    """The stdout of a git command in root, or None when it did not run or failed."""
    try:
        done = run(["git", "-C", str(root), *arguments], capture_output=True, text=True, timeout=REVISION_TIMEOUT, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


def _repository(root: Path | None, run) -> dict | None:
    if root is None:
        return None
    rev = _git(root, ["rev-parse", "HEAD"], run)
    if not rev or not rev.strip():
        return None
    status = _git(root, ["status", "--porcelain"], run)
    return {"rev": rev.strip(), "dirty": None if status is None else status.strip() != ""}


def _ruff_version(run) -> str | None:
    try:
        done = run([*bank_lint.RUFF_COMMAND, "--version"], capture_output=True, text=True, timeout=RUFF_TIMEOUT, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (done.stdout.strip() or None) if done.returncode == 0 else None


def _package_version(name: str, version) -> str | None:
    try:
        return version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def _ollama_digest(urlopen) -> str | None:
    """The digest Ollama lists for the model (/api/tags), or None when Ollama does not answer or does not list it."""
    host = model_client._resolve_host(None)
    try:
        with urlopen(f"{host}/api/tags", timeout=OLLAMA_TIMEOUT) as response:
            listed = json.loads(response.read().decode("utf-8"))
        models = listed["models"]
        return next((item["digest"] for item in models if model_client.MODEL in (item.get("name"), item.get("model"))), None)
    except (OSError, ValueError, KeyError, TypeError):
        return None
