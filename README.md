# Uroboros

Uroboros writes Python from a plain-language request by splitting the job in two.

1. What operations the code must perform.
2. How to write those operations in Python.

A symbolic system works out the first. A small local model writes Python into the open slots the symbolic
system leaves it. The two were entangled when small models failed at coding. Here they are separate, and each is
checked by something deterministic.

## The idea

The request says what the code should do. It also leaves a lot unsaid. Every unsaid choice is a place where two
programs, both consistent with the request, behave differently. Uroboros finds those places, names the rival
meanings at each one, and finds the smallest set of histories that tells the rivals apart. Those histories decide
what gets checked, and how much checking the request needs.

Nothing decides success by itself. The person decides what was meant. A reader proposes a meaning from the
request. An independent reviewer checks the proposal against the words. A solver draws consequences. The compiler
says whether a reply is Python that fits its slot. Running the code says what it did on a given history. Each
source speaks only to its own part. A controller composes their answers and picks the next move.

The change between one attempt and the next is itself evidence. A candidate that loses a protected
obligation is rejected, whatever its raw count. A protected obligation is one the incumbent, the currently selected source,
was observed to pass on the current comparison basis: the same applicable authority, history and observer.

## An example

A document store lets you back up a document and restore it later. The request says a restored document keeps
its remaining lifetime. It does not say what "remaining" is measured from.

The contract binds the remaining lifetime at the moment of the backup. Changing what is bound at that one place
gives two rival meanings: keep the original absolute expiry, or restart the full lifetime.

Documents are written at time 0 with a lifetime of 10, so their expiry is 10. One is backed up at time 2 and
another at time 7. Their remaining lifetimes are 8 and 3. Both are restored at time 20, so the required restored
expiries are 28 and 23. A read at 25 sees the first document and misses the second. Keeping the original expiry
of 10 misses both. Restarting the full lifetime gives expiry 30 for both, so it sees both. That pair of histories
separates all three readings.

The writer is told the binding and the separating histories. It is told nothing about document stores.

Now change the clause to "restore grants a full fresh lifetime". The same kind of change at the same place has a
different target. The histories chosen, the request to the writer and any repair all change, and no code knows
what a document store is.

## Status

Uroboros is built from its specification, layer by layer. Layers L0 to L7, the single-module core, are built;
BUILD_SPEC.md's module tables mark each built module. L8, the multi-module phase, is not built. Acceptance
(BUILD_SPEC.md, Acceptance) has not been run.

- [docs/THESIS.md](docs/THESIS.md): what the project claims and why.
- [docs/SEMANTIC_COMPUTER.md](docs/SEMANTIC_COMPUTER.md): the architecture.
- [docs/INTENT_LANGUAGE.md](docs/INTENT_LANGUAGE.md): the language a request is read into.
- [docs/SEMANTIC_OPERATORS.md](docs/SEMANTIC_OPERATORS.md): the operators that generate rival meanings.
- [docs/FORM.md](docs/FORM.md): the shape of the code, as a channel of its own.
- [docs/BUILD_SPEC.md](docs/BUILD_SPEC.md): what is built, in what order, by whom.
- `docs/rulings.md`: the design owner's rulings, in his words, dated; kept locally, not in this repository. They outrank everything else here.

## Running it

Run it from the repository checkout, through the project's environment:

```
uv run uroboros build --brief BRIEF.txt --declarations DECLS.py --module NAME --out DIR --ceiling N --authority {person,operator}
```

- `--brief BRIEF.txt`: the brief, as text.
- `--declarations DECLS.py`: the declared interface, as Python headers.
- `--module NAME`: the module's name.
- `--out DIR`: a directory that does not exist or is empty.
- `--ceiling N`: the instrument ceiling (else the `UROBOROS_CEILING` variable). It has no default.
- `--authority {person,operator}`: who answers a question: the person, or an operator in their place.
- `--model-timeout S`: seconds for each model call. Optional.
- `--test-timeout S`: seconds for each call a test makes. Optional.
- `--detective-deadline S`: seconds for each Detective run. Optional.
- `--no-detective`: do not run Detective's standing. Optional.

Exit codes: 0 delivered, 1 handed back, 2 refused to start, 3 a fault of Uroboros itself.

It needs a local Ollama with `qwen3.5:4b`. Detective and Wesker are checked out as siblings (`../Detective`,
`../Wesker`, see [pyproject.toml](pyproject.toml)); `--no-detective` skips only Detective's standing run.
