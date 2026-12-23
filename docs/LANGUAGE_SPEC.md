# The language: specification, part 1

Part 1 of the new build specification ([BUILD_SPEC.md](BUILD_SPEC.md)). It gives the intent language what the task briefs need and
nothing else. **Status: withdrawn as a build, 2026-12-23. Do not build from it.** It makes a second language beside Python, and its review found that most of
its open decisions came from that. The fixture below stands. The replacement is being worked out from the project's first design, in which the
meaning is written as plain Python and measured by Detective before any code exists (`uroboros/harness/sigma.py` at commit `620ef40a`).

**Evidence.** `tests/fixtures/meanings/corpus.py` states the meaning of all 24 tasks by hand. `tests/test_meanings.py` runs the briefs' own
591 examples against them. Every word below is used by that fixture. Neither file may be edited by a worker.

## Design

1. **Few forms, many meanings (SICP 1.1, 2.2.3).** No operation is named after a problem. "Most frequent", "compress" and "available" are
   built from `count`, `fold` and a named relation.
2. **A meaning is a set of cases.** Each has a condition, what the state becomes, and an outcome. Exactly one holds at every call the brief
   covers. None holding is something the brief did not say; two holding is a conflict.
3. **Named relations carry reused ideas.** A relation is a name, parameters and a body. "Units available are on hand minus reserved" is one.
4. **State is flat.** "Copies of a title a member holds" is one map keyed by `(member, title)`, never a map of maps.
5. **A map or set has no order.** Going through one always uses the canonical order of `evaluate.ordered`. An order a brief states is written
   with `sorted`, or kept as a list in the state.
6. **Undefined is never false**, as now. A new operation that cannot be computed is `Undefined(reason)`, with the reason given here.

## The surface form

Native Python expressions, parsed with `ast`. This is the form the lead, the reader and the tests write. It is **not** the 4B's proposal
subset (`proposal_expr`), which Rohan approved separately and which these tasks do not change.

| Surface | Term |
|---|---|
| `[a, b]`, `(a, b)`, `{a, b}` | `Op("list")`, `Op("tuple")`, `Op("set")`; a display of constants only is a `Lit`, as now |
| `[e for x in s if c]` | `Comp("map", x, Comp("filter", x, s, c), e)`; no `if`: no filter; `e` is `x` itself: no map |
| `{e for x in s if c}` | `Op("set_of", (the list form,))` |
| `{k: v for x in s if c}` | `Table(x, s or its filter, k, v)` |
| `all(...)`, `any(...)`, `sum(...)` of a generator | `Op(name, (the list form,))` |
| `sorted(s, key=lambda x: k)` | `Order(x, s, k)`; without a key, `Op("sorted")` |
| `fold(lambda a, x: b, s, start)` | `Fold(a, x, s, start, b)` |
| `fix(lambda a: b, start)` | `Fix(a, start, b)` |
| `a \| b` | `Op("union")` |
| `f(a, b)` where `f` is a named relation | `Apply(f, (a, b))` |
| a bound name; a parameter or `result`; a state role | `Var`; `Role`; `AtEvent(role, "before")` |

## Operations added to `terms.OPS`

"Sequence" is a list, tuple or str. An int is never a bool. Any argument of another kind gives `Undefined("<op>: <what it needs>")`.

| Op | Arity | Value | Edge cases |
|---|---|---|---|
| `list`, `tuple`, `set` | any number | the container of the arguments | two set elements equal under `==` but not `values.same`: `Undefined("set: collision")` |
| `set_of` | 1 | the set of a list's elements | same collision rule |
| `union` | 2 | the set union | same collision rule; needs two sets |
| `take`, `drop` | 2 | the first n; all but the first n; same type as the input | n below 0 counts as 0; n past the end is not an error |
| `flat` | 1 | the lists of a list joined | needs a list of lists |
| `count` | 2 | how many elements are `values.same` as the second argument | a str is counted by character |
| `position` | 2 | the index of the first such element | none: `Undefined("position: absent")` |
| `numbers` | 2 | the ints from a up to but not including b | b at or below a: `[]`; more than 100,000: `Undefined("numbers: too long")` |
| `get` | 3 | `m[k]` by `values.same`, else the third argument | needs a dict |
| `keys` | 1 | a dict's keys, a list in canonical order | |
| `split` | 1 or 2 | `str.split()`; `str.split(sep)` | an empty sep is Undefined |
| `join` | 2 | `sep.join(xs)` | needs a list of str |
| `upper`, `lower` | 1 | as `str` | |
| `strip` | 2 | the text without the given characters at both ends | |
| `starts_with` | 2 | as `str.startswith` | |
| `text_of` | 1 | an int in decimal | a bool is refused |
| `number` | 1 | the int of a text of characters 0 to 9 | otherwise `Undefined("number: not digits")` |
| `letter`, `digit` | 1 | `isalpha`, `isdecimal` of one character | needs a str of length 1 |

Unchanged and relied on: `add` joins texts and lists, `mul` repeats a list, `getitem` takes a negative index, `in` reads a dict's keys.
`sorted` compares tuples element by element.

## Forms added to `terms.Term`

All frozen dataclasses. `ordered(source)` gives the elements; a dict gives its keys in canonical order (new: `_comp` refuses a dict today).

| Form | Value |
|---|---|
| `Order(binder, source, key)` | the elements, stably sorted by key; keys that do not compare: `Undefined("order: TypeError")` |
| `Table(binder, source, key, value)` | a dict built by `put`, in order, a later key replacing an earlier one |
| `Fold(acc, binder, source, start, body)` | start, replaced by body at each element |
| `Fix(binder, start, body)` | start, replaced by body until `values.same`; after 10,000 steps `Undefined("fix: no fixed point")` |

An Undefined source, start, key, value or body makes the whole Undefined, the first one met.

**A named relation is evaluated by binding,** not by copying its body. Arguments are evaluated first; an Undefined one is held and matters only if the
body reads it. The body sees its parameters over the roles, and none of the caller's bound names. A recursive relation is a `ValueError`,
as now, found before evaluation.

## Tasks

One module or one change each, in this order; tests first. Tasks on one line may run in parallel.

| Task | Files | What | Done when |
|---|---|---|---|
| **A1** | `terms.py` | `children(term) -> tuple[Term, ...]` and `rebuild(term, children) -> Term` for the present forms, in field order (a `Quant`'s domain is a name, not a child). `free_roles`, `free_vars`, `at_events`, `_bound_vars` rewritten over them | `rebuild(t, children(t)) == t` for every form; a wrong child count is `ValueError`; every existing test passes unedited |
| **A2**, **A3** | `sorts.py` (new); `evaluate.py` | A2: a sort written as a Python annotation: `parse_sort`, `render_sort`, `holds(value, sort)`; names of `values.SORTS`, `list[S]`, `set[S]`, `dict[K, V]`, `tuple[S, ...]` with one sort per position, `S \| None`; anything else `ValueError`. A3: `Apply` by binding | A2: round trip on every sort in the fixture; `holds(True, "int")` is false. A3: existing relation tests pass; a parameter shadows a role of its name; a caller's binder is not seen |
| **B1** | `terms.py` | the four forms, `children`, `rebuild`, and capture-avoiding `substitute` (a `Fold` binds two names; source and start are outside both) | a table of substitutions, one per form, with a captured binder in each |
| **B2**, **B3**, **B4** | `ops_text.py`, `ops_sequence.py`, `ops_map.py` (new) | the operations above, one pure function each, in a `dict` name to function. B4 holds `set`, `set_of`, `union`, `get`, `keys` | every row above, its edge cases, and one wrong kind of argument each |
| **B5** | `terms.py`, `evaluate.py` | register the operations and their arities; call the three tables; the four forms; a dict source | each form on an empty source, an Undefined body, and a set source given in two insertion orders with one result |
| **C1**, **C2** | `operators.py`, `lifting.py`, `effect_roles.py`, `relations.py`, `solver.py`, `separators.py`, `op_identity.py`; `compiled.py` | C1: each walk over a term's kinds becomes `children`/`rebuild`. C2: compile the new forms, or call `evaluate` for them | existing tests pass unedited; `term_sites` reaches inside each new form; compiled equals evaluated on every fixture term |
| **C3** | `surface.py` (new) | `parse(text, params, state, relations) -> Term`, by the surface table; a form outside it is `ValueError` naming the node and column | every expression of the fixture parses |
| **D1** | `meaning.py` (new) | `Case`, `Meaning`, and `obligations_of(meaning, brief)`: for each case one required obligation per named role (`after.r == effect`), one for the result (`result == e` or `result == raises(E)`), and `after.r == before.r` for each role not named. `given` is a precondition | the obligations of `min_stack` and `parse_quantity` written out in full in the task |
| **D2** | the lead | the 591 examples through `surface`, `meaning` and `evaluate` in place of the test's plain Python | all hold |

## Open in this part

- **Rich state and the planner.** The separator planner lists small values of each sort. A state such as `session_cache`'s is far too large to
  list. States will have to come from histories of calls (`state_model`), not from listing. That is settled in part 2, before the
  planner meets these sorts; no task here depends on it.
- **The argument left unchanged** ("The list given is not changed") has no form: it is about the caller's object, not a result.
- **D1 and the frame.** `after.r == before.r` is written here as part of the authored meaning. Which standing it has when a *reader* produces it
  follows the 12-08 ruling on frame defaults, in part 2.
