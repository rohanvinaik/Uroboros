# The intent language

The intent language is what Uroboros reads a request into, and what every other part reasons over. It is
built as SICP builds a language. What is built is marked in BUILD_SPEC.md's module tables.

Rulings: the 2026-12-04 entries in [rulings.md](rulings.md) on the reader (GSE, the proposal checked against the
spec), on the form of the small model's proposed reading, on its extension to sequences of calls, and on the scope
of the first build; the 2026-12-05 entry on checking everything the small agent does, and the 2026-12-06 entries on the contract writer
(the brief's examples, the deterministic reader rebuilt, the 4B proposing only what is checked); the 2026-12-08 entries on state and effects (the effect
premise, the frame default, selection and mapping terms; BUILD_SPEC.md, Phase 2M); prompts 103 and 093.

The theory is in [THESIS.md](THESIS.md). The sources that use this language are in
[SEMANTIC_COMPUTER.md](SEMANTIC_COMPUTER.md). The operators that act on it are in
[SEMANTIC_OPERATORS.md](SEMANTIC_OPERATORS.md).

## The language

Primitives, means of combination and means of abstraction.

- **Primitives.**
  - Typed values. Equality is exact-typed, so `1` is not `True`.
  - Typed roles: the named things a contract speaks about (an argument, a result, a stored value, a point in
    time).
  - Sorts: the types that roles and values range over. A sort can be ordered, mutable or keyed. These are the
    properties the operators test.
- **Means of combination.**
  - Relations over roles.
  - Guards.
  - Event-linked histories (see Histories below).
- Selection and mapping over a sequence (`Comp`, of kind `filter` or `map`), beside the aggregates and quantifiers, with `sorted` and
  `distinct`: SICP §2.2.3's enumerate, filter, map and accumulate each have a term (Rohan, 2026-12-08, "Yes it should").
- **Means of abstraction.**
  - Named relations with parameters.
  - A named relation is instantiated with capture avoidance.

## Obligations

An obligation is scoped, after TrialLedger's `ScopedAssertion`
(`/Users/rohanvinaik/tools/TrialLedger/TrialLedger/layer2/entail.py`). It has:

- an **id**;
- a **sign**: required, forbidden, permitted or open;
- a **body**, which is a relation;
- an **applicability condition**;
- a **scope**: a unit (function, method, class, module or export) plus an optional anchoring event;
- a **status**: proposed, interpolated or known;
- a **provenance**: the source span and the authority (`brief`, `person`, `operator`, or, for the one declared default below,
  `frame_default`).

What the obligation contributes to a query, in an entry context:

| Sign | Contributes |
|---|---|
| required | `scope ∧ applicability → body` |
| forbidden | `scope ∧ applicability → ¬body` |
| permitted | no constraint; it says so |
| open | no constraint; it says so |

Three rules.

1. A proposed obligation is never a premise.
2. A conclusion's status is the weakest of its premises. Nothing promotes interpolated to known. An obligation is
   interpolated when it is a working default adopted by the person, or by an operator answering in their place,
   with that authority recorded ("assume X unless I say otherwise"; the lead's decision).
   The system never creates one, with one exception: the frame default (State and effects, below), whose authority is `frame_default`.
   Rohan adopted it once, for now ("see how it works"), for every class, in his ruling of 2026-12-08 ("Let's go with A for now, see how it works, with b as the
   "reasoning floor" ... so a proposed, interpolated reading can be allowed to stand so long as it passes the strict compiler
   style/specification contract"); the system makes an instance of it for each method and role that no known obligation constrains,
   and nothing promotes it.
   A reading of the brief is `known`, with the brief span as authority, when closure (The reader, below) resolves its site at the
   known level: every other candidate was removed by a strict premise, and no premise is a 4B's. A candidate that only the 4B
   proposed (the clauses, the formula proposal) is `proposed` and is never a premise, whatever the unit's confirmer says: known
   comes only from sources independent of the 4B (the declarations, the deterministic reader, the examples, the person's answers;
   THE_REGULATORS_MODEL.md §4.4, "only a signal independent of the memory can teach it"). A worked example in the brief is `known`
   when it is compiled, with the brief's lines as authority. A teacher answer is `known`, with the person (or the operator in their
   place) as authority. These status rules are the lead's (Phase 2L, 2026-12-09, replacing those of Phase 2C).
3. An obligation whose scope is false in the asked context reports `out_of_scope`. That is a code distinct from
   `undetermined`.

### A raise

A call's outcome is a value of its result role, or a raise of an exception class (Rohan, 2026-12-06, on extending the language with a
conditional raise: "Yes it should"). A raise is a typed value, `Raised(E)`, which is no sort: it is equal to a `Raised` of the same class and
different from every other value, and an operator other than equality and membership has no value for it (Undefined, as for `UNLISTED`). So
"the call raises E where C" is an ordinary obligation: sign required, applicability C, body `result == raises(E)`, scoped to the callable;
"never raises E where C" is the same with the sign forbidden. A claim that only bounds the returned value (`result >= 0`) says nothing at a
raise, so it does not collide with a sentence that raises where the input is bad. A callable with no declared return has no result role to
raise on; a raise of it is stated in a history. The mechanism and its units are in BUILD_SPEC.md, Phase 2C, S15 to S20.

### History obligations

An obligation's body is a term; a history is a sequence of calls, which no term expresses. A history obligation
(`HistoryObligation`, beside `Obligation`) carries the lifted history, its lifted roles with their sorts
(universally quantified over), and each role's witness literal as grounding. It has the same sign, scope, status
and provenance rules. The solver works on obligations; history obligations go to the planner and the observer as
tests. This is the lead's decision.

## State and effects

Rulings: 2026-12-08 (the effect premise and its frame; selection and mapping). The units are in BUILD_SPEC.md, Phase 2M. The design
follows SICP §2.1.3: data is defined by selectors, constructors and "specified conditions that these procedures must fulfill".

**The abstract value.** A class declares what an instance holds as typed roles, each with an abstract sort: `map` (a `dict`), `set`,
`sequence` (a `list`), `counter` (an `int`) or `scalar` (a declared sort). An abstract sort is not a value sort. It names the terms a
role takes and the representation family that can realize it (Phase 2K). The declaration has a status and a provenance as an obligation
has: `known` when closure resolves its site at the known level (Phase 2L), `proposed` before. A class with no abstract value has no
state roles. A role takes the noun the brief uses for what an instance holds; a later sentence refers to it or its parts; a name in the declarations wins; no named holding is no role and a question (BUILD_SPEC.md, Phase 2M, design item 1). A class-level annotation in the declarations declares a known role with the person's authority: `values: dict[str, int]` is a map role named `values`, `set` a set, `list` a sequence, a bare `int` a counter, and any other sort of the language a scalar.

**Before and after.** A method's obligation reads a role `r` at the call's `before` or `after`: `AtEvent(r, "before")`, key `r@before`
in the solver. The two event names are reserved for the call under obligation. A constructor's obligation is scoped to the unit
`(class path, "__init__")` and reads `after` only. A method's result may read `before`. `terms.at_events`, not `free_roles`, tells
before from after.

**Terms over a state.** `put(m, k, v)` (a map with `k` mapped to `v`), `delete(c, x)` (a map without key `x`, or a set without `x`),
`adjoin(s, x)`, `append(q, x)` and `tail(q)` (all but the first), with membership, size, `getitem`,
equality and arithmetic. `delete` and `tail` are partial: Undefined where the key, element or sequence is absent or empty.
Undefined is unresolved, never false, so a sentence that says what a method does at a present key leaves the absent key undecided,
and the partition shows it so.

**An effect is an ordinary obligation.** It has a sign, a scope (the method), an applicability, a body over the parameters, the result
and the `before` and `after` roles, a status and a provenance, and it is a solver premise: "put stores a value under a key" is
`after.values == put(before.values, key, value)`; "starts empty" is the constructor's `after.values == {}`; "next_up does not change
anything" is one `after.r == before.r` per role, stated and known. A `HistoryObligation` stays a test.

**The reader's third register.** A sentence over a class's state is read by its verb's label and by the abstract sort of the role it acts on (the labels are `STORE`, `REMOVE`, `ADJOIN`, `INCREMENT`, `START`, `KEEP`, `MEMBER` and `ABSENT`, as `gse_code_lexicon.py` names them). `stores` is `put` on a map and `append` on a sequence; `removes` is `delete` on a map or a set and `tail` on a sequence; `adds` is `adjoin` on a set and an increment on a counter, one verb read by the sort; `starts empty` is the constructor's `after` value; `does not change anything` and `anything` are `after.r == before.r` for each role. Membership (`is stored`, `is present`, `is in`; `is absent`, `is not stored`, `is not in`) is the sentence's applicability over a map's keys or a set's members, and `the number of` is `len` of a role. A sentence whose verb takes no sort of its role is refused as a type mismatch, and one that needs a role the class does not name is a question; neither is partly read.

**The frame default.** For each method and each role of the abstract value that no known obligation names at `after` (in its body or
its applicability: `at_events`), the language holds `after.r == before.r`, required, status `interpolated`, authority `frame_default`, no span: "a method changes only what its
sentences say". Its applicability is the gaps: where none of the applicabilities of the known obligations that name the role holds (`Lit(True)`
when none names it, and no default when one is unconditional). A known pointwise effect, `getitem(after.r, k) == v`, gets a pointwise default for
the other keys under its own applicability. The default is Rohan's A, adopted "for now, see how it works", so it is provisional; it is never known; a conclusion that
rests on it is interpolated. There is none for the constructor. It is a function of the current known set and is recomputed when that set
changes.

**The floor.** Rohan's B is the same computation read with the default left out: what is warranted at the floor is what rests on no
default (a conclusion's status is the weakest of its premises, and the solver's deciding ids say which premises it rests on). A report
and an episode tell the two apart. A default stands while the candidate passes every strict check, and the report names each one the
delivery rests on; such a delivery ends `delivered_on_defaults`, exit 0, distinct from `delivered`. An effect stated with known authority that no observer method reads blocks `deliver` and is named in the hand-back; a role a frame default covers never does.

**A default is defeated, never chosen by order.** Where a decision is inconsistent, or refutes an example's outcome, and its minimal
deciding set holds frame defaults, all of them in it are suspended together and reported with their defeaters; the roles they covered
are open, and a question is asked where a rival differs. This is neither `contradicts_example` (the reading is not wrong) nor a Phase 2S
collision (the person never asserted the default).

**Observation and examples.** The model is the unit's effect and result obligations taken as an executable relation from the
constructor's post-state. A history of a class is evaluated against it, so a history example is decided with no `not_decidable`
(`example_check`), and an enrolled test of a state probe is a history the model predicts, run through the class's public observer
methods. An effect no observer method reads cannot be separated from its rivals by any history: it is named, never silently trusted.

## Entry contexts

The scopes are function, method, class, module and export.

A single-module build asks every query in its own unit's context. The multi-module build uses the same
obligations; interface obligations are scoped to the export. The invariants of the written code are the same at
every scale, scoped and relative (rulings: the scope of the first build).

## Histories

A history is an ordered list of public calls.

- **Events.** Each call is an event. A history links its events.
- **State named at an event.** A role can refer to the state as it stood at a named event.
- **Outcome channels.** Return, raise, later read. For the multi-module phase also emitted output: standard
  output and exit status. In a history a raise is an expectation of its event. In an obligation over one call, return and raise are both
  outcomes of the call's result role (see A raise), so the solver and the partition take a raise as one more outcome beside the returned
  values. No channel is added to these.

## The solver

`decide(query, premises, context, domains, ceiling, relations)` returns one of:

| Code | Meaning |
|---|---|
| entailed | the confirmed premises force the query |
| refuted | the confirmed premises force its negation |
| undetermined | both are feasible, or nothing constrains the query; never a negative finding |
| inconsistent | the premises cannot all hold |
| out_of_scope | only obligations scoped to other entry contexts speak of the query |
| unsupported_query | the query is no proposition, or holds content that is unresolved |
| bounded | the bound was reached before a decision |

- It enumerates exactly and finitely over the query's connected component.
- `domains` maps each role to a `Domain(values, closed=False)`. A domain is open by default: it has one extra
  member, `UNLISTED`, standing for every value not listed. It differs from every named value (`x == 1` is false for
  it), but ordering, arithmetic and the like are undefined on it. So a listed domain is never an unnamed premise:
  `x >= 0` over the open domain `{0, 1, 2, 3}` with no premises is `undetermined`, and `required x > 2` leaves
  `x == 3` undetermined, since x could be 4.
  A closed domain is the caller's assertion that the values are exhaustive (a bool, a declared finite sort) and has no
  extra member. An empty closed domain is treated like a missing one: the premise is dropped and named, and a query
  over it is `unsupported_query`.
- An assignment where the query is undefined is feasible and known neither way, so the verdict is then at most
  `undetermined`.
- A role read at an event is keyed `role@event`; for a class's state role the events are `before` and `after` (State and effects).
- A role that a premise compares with a raise (`result == raises(E)`) takes that raise among its named values, as it takes a number it is
  compared with; `UNLISTED` then stands for every outcome nothing names, a raise of another class included. A role of an input never takes a
  raise. A claim that only bounds a returned value is Undefined at a raise, so it leaves the raise unconstrained (Undefined is
  unresolved, never false).
- Every verdict carries the minimal deciding premises and the blockers.
- A contradiction anywhere makes the component inconsistent, and nothing is entailed from it.
- It uses the standard library only.
- The solver proposes; execution decides. A satisfying assignment is a candidate history, not a result.
- The bound is an instrument ceiling, not a task budget. It is exhaustive enumeration over the declared finite
  domains of the query's component. If that exceeds the machine's declared resource ceiling, a property of the
  run's environment, which `budget.py` reads and `record.py` records in the run record, the result is `bounded`, a named residual. The design has no
  fixed count.
- `bounded` is kept apart from `undetermined`. TrialLedger reports a reached bound as UNDETERMINED with a
  blocker. Raising the bound and asking the person are different remedies, so Communicating Determinism §3
  requires two codes. This is a deliberate departure.

## The reader

A prose span of the brief is read as a **closure** over a neighborhood of candidate readings, not on a ladder and not parse-or-refuse. The
lead's design (2026-12-09), from Rohan's ruling of that date, STORY_OF_STORIES.md and THE_REGULATORS_MODEL.md §6 and the rulings of
2026-12-04 and 2026-12-05 on the reader; the units are in BUILD_SPEC.md, Phase 2L.

1. **The deterministic reader**, GSE for code (a lexicon under a Merkle root, tokens with exact spans, a parse into operators over
   operands, one function per operator label giving terms, claims with a commitment gate, an emission to obligations of this language),
   reads a site whole where it can: that complete reading is a strict premise. Where it cannot it still rules: each token it recognises
   rules one coordinate of a reading yes, in or no, and a token it does not recognise rules nothing ("silence never narrows"). Its registers
   are `first`, `second` and `third`, the person's to widen.
2. **The neighborhood** of a site is generated from the span's recognised tokens, the declared callables, parameters and sorts, the
   abstract values, the literals of the span and the operator registry's binding family, and holds the reading NONE ("this statement states
   no requirement"). The declarations remove what is ill-sorted, with a recorded cause; the examples remove what cannot give their stated
   outcome; the person's answers choose.
3. **The 4B** (qwen3.5:4b) proposes: its plain-English clauses, each citing exact words of the span and read by the deterministic reader,
   and its formula proposal in a proposal form (below), add candidates to a site's neighborhood and rank them. They never rule, never
   remove and never confirm. Provenance decides: a reading of the 4B's words is a proposal and never a strict premise.
4. **Closure** removes candidates to a fixed point independent of the order of the premises and ends the site in `resolved`, `ask`,
   `certified_none` or `abstain` (SEMANTIC_COMPUTER.md, Reading as closure). The unit's confirmer, one fresh call per decided unit that sees
   the whole brief and a restatement in words, is an audit: it promotes nothing, and its dissent is a doubt that widens the site's
   neighborhood and can cost the person a question.

GSE proper (`GSEEncoder`, `propositions`) keeps its own row. The lead's run on 2026-12-04 returned a Conditional for "If the key is
missing, the method raises KeyError." but lost the prohibition in "Restoring a backup must not change the remaining lifetime of a
document.", with polarity None. Phase 2L (Q5) keeps it as a proposal source: it is asked with the 4B's formula proposal, and a signed obligation it produces is a
candidate of origin `gse`, proposal kind, never a premise; its role as the per-span reviewer's cross-check is retired with the reviewer.

## Proposal forms

The 4B's formula proposal writes in one of two forms. (Its clauses are plain English, and the example compiler reads
doctest: see The reader and Examples.) What it writes is a candidate for a site's neighborhood and never a premise. Sign and scope come from structure, not from the expression. "Structure"
here means a constrained field of the proposal entry, not the Python expression.

A reader proposal entry is:

- a source span;
- a sign, chosen by the 4B from the four, as a constrained field (the lead's design);
- a scope, chosen by the 4B from the declared units and events, as a constrained field;
- a Python body, in form (a) or form (b);
- optionally, for form (a), a `when` (the applicability) and a `raises`: an exception class name, as a constrained field.

The model writes only the body. The checker validates the fields. Whether the candidate stands is closure's: the strict premises of the
sentence's own tokens, the declarations and the examples remove it or leave it, and only the person's answer chooses among several. A conditional raise has no Python expression ("sign and scope come from structure"), so a form (a) entry that states one gives
its class in `raises` and an empty body: the checker builds the body `result == raises(E)` over the scope's result role, under the
`when`. A form (b) history keeps `with raises(E):`, which holds for its lifted inputs and has no applicability.

**(a) A single obligation.** A restricted Python expression over the declared roles, parsed with `ast` into
terms.

```python
restored_expiry == restore_time + (original_expiry - capture_time)
```

**(b) An obligation over a sequence of calls.** A restricted straight-line Python history:

- public calls on the declared class;
- assignments of their results;
- `assert` comparisons;
- `raises` blocks.

Anything else is refused: loops, helper functions, undeclared calls.

```python
s.put("k", 1); n = s.size(); s.remove("k")
with raises(KeyError): s.get("k")
assert s.size() == n - 1
```

**A declaration.** This is a third input to the reader, not a third proposal form. An authored performance bound
or layout is read as a declaration, not as a relation. The
declaration form is fixed in the unit brief, for its exact syntax only. How a declaration is checked is in
[FORM.md](FORM.md).

Order of obligations is a valid thing for a spec to contain. It can speak to dependency of logic in ways that
other, more explicit requirements might not make as clear (rulings, 2026-12-04).

## Examples

The brief carries worked examples in doctest form, in native Python (rulings, 2026-12-06: "Yes"; no grammar of our own). A block begins at a
`>>>` line, continues with `...` lines, and its other lines are the expected result, up to a blank line.

```
>>> price_after(1000, 10, 50)
850
>>> s = MinStack()
>>> s.pop()
Traceback (most recent call last):
IndexError
```

- An expected line is the repr of the result, a Python literal. A `Traceback` and an exception name expect a raise, of that class (the message
  is not compared). A call with no expected line is a step that states no result; a block with none at all states nothing and is refused.
- Consecutive `>>>` lines of one block make one history on one fresh receiver, so a block need not construct it when one declared class
  has a constructor that takes nothing.
- The compiler lowers a block to the straight-line Python of form (b) and parses it with the same parser; there is no second grammar. Its
  literals are not lifted: they are grounded values, DOF⁺ by authority. A worked example is a positive claim by authority (DOF⁺), known,
  with the block's lines as its provenance. A single call of a declared function with a declared return, every parameter a literal and a
  result expected, is a point obligation: applicability the inputs equal to the literals, body the result equal to the expected value,
  scoped to that function, required. It is a solver premise. Any other block (several calls, a method, a call of a callable with no declared
  return) is a `HistoryObligation` with no lifted roles, known, required, scoped to the class its calls name or else the module, and is a test.
- A raise is stated the same way: a Traceback, with the exception class on its last line. A single call of a declared function with a declared
  return, every parameter a literal, and a Traceback is a point obligation too, its body `result == raises(E)`. A raise of a method, a class
  or a callable with no declared return is a `HistoryObligation`.
- It is refused with its line: `syntax`, `undeclared_call` (a call not declared, or one the signature cannot take), `type_mismatch` (a literal of
  the wrong sort), and `contradiction` (two examples with the same calls and different expected results).
- A reading of the brief that forces an outcome other than an example's, at the example's input, is refused with `contradicts_example`,
  naming the example's lines; the spans that decide it go down the ladder (the example check, unit 5a; SEMANTIC_COMPUTER.md, The contract
  from the brief).

- A history example of a class with a known abstract value is decided against the abstract model (State and effects): a stated outcome the
  model refutes through known premises is `contradicts_example`; through a frame default it is `defeats_default`, and the default is
  suspended. A step whose before-state the floor determines is lifted into a known point obligation over the state (a solver premise, DOF⁺ by
  authority), so that a teacher's answer contradicting it is a collision and a repair question, as for a single call.

## Witness lifting

A proposed history is a witness, not the obligation. The checker lifts it into its relation.

- Literals become roles where the declared types allow.
- Each assertion binds to the event it refers to, not to its line position.
- Order as a requirement (an event reference, such as commit before read) is varied by the effects and order
  operators. Order as the shape of an example is grounding only and generates no rival.
- A history that cannot be lifted, because a literal has no declared role, gets its own code, `unlifted`. The
  checker never guesses.

## Checker codes

| Code | Meaning |
|---|---|
| admitted | the proposal is in the intent language and lifts |
| syntax | the proposal does not parse |
| undeclared_call | a call not on the declared class or roles |
| unsupported_form | a form outside the two proposal forms |
| unlifted | a history with a literal that has no declared role |
| type_mismatch | terms that do not fit their declared sorts |

A proposal entry's `raises` is refused with these codes: `unsupported_form` (with a body, on a history, or at a scope with no result role)
and `undeclared_call` (a name that is not an exception class).

`admitted` says the proposal is admissible and lifts. It says nothing about meaning. Meaning is the person's:
what the brief's words and the examples leave standing, or the person's answer.
