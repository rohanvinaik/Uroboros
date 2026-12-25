# Uroboros refactor — the build, task by task

The idea and the element map are in [ARCHITECTURE.md](ARCHITECTURE.md). This file is the build: the refactor
broken into **fine, behavior-preserving tasks** — one tiny, independently reviewable and revertible task per
duplication or consolidation. The comparison element is the worked pilot; the other elements and the
built-out obligation follow its pattern.

## How each task is written and run

- **Grounded first, located by symbol.** Every task is written from a grounding of what the base does, not
  from memory, and names its sites by `file::symbol` and a grep-able pattern with an occurrence count —
  **never by raw line number**, which goes stale the moment an earlier edit in the same file lands and would
  send a worker to the wrong place.
- **Behavior-preserving, with a two-tier gate (`rulings.md`).** Each task changes no verdict. **Per task** the
  gate is the **fast targeted tests** that actually exercise the sites it touches (seconds, run locally; a
  pin or suite that does not cover a changed function gates nothing — do not list it). For the
  reader/formalize roles those are the parity and register suites (`tests/test_semantics_parity.py`,
  `tests/test_semantics_registers.py`) plus the sites' other semantics tests; for the gate role, the Detective
  pins on `harness/premises.py`/`entail.py` and the premises/entail suites. **Per core section** — an
  element's completed task sequence — the gate is the **full fast suite** (`uv run pytest -q`, routed; a run
  clocked ~12 min), judged as **no new failures versus the baseline (HEAD) in the same environment**: this
  checkout has tests that fail regardless of any change (the live `qwen3.5-4b` capture tests when the model
  server is down; archive tests when the `.detective` fixtures are absent), so the bar is
  identical-to-baseline, not absolute all-green. **`harness/brief.py` — what parity compares against — is not
  permanent (`rulings.md`):** as it is retired, the reorganized reader and `emit` (which has no test of its
  own today) must grow their own independent tests, which then become the gate. The only new behaviour in the
  whole refactor is the obligation element, built last.
- **Pure decisions.** A pure decision over `str/bool/int/list/dict` returning a named string code is converged
  with Detective at write time (`--deadline 120`); anything outside that input/return grammar (e.g. a
  `frozenset` lookup) is hand-tested instead, and the task says which.
- **One task, one worker.** A worker builds exactly the code and test files a task names and **nothing else**:
  it does not edit `ARCHITECTURE.md` or this file, and it does not commit. The lead reviews the diff, makes the
  matching spec/doc edit, runs the repo's own gate `scripts/ci_local.sh` on the export of the commit
  (AGENTS.md), and commits the task's files and the doc edit together, one commit per task.

---

## The comparison element — the pilot

**The target.** In the finished system the comparison element is one flat module that owns its three roles:
reading a comparison phrase into a `Comparison`, formalizing a `Comparison` into a premise (a rule-triple or a
relation), and gating a comparison-derived premise. Today that logic is spread across
`semantics/operators.py` (`_compare`, `_sign`, `_length`, `_divisible`), `semantics/lexicon.py` (the
COMPARE/SIGN entries and `_RELATION`), `semantics/parse.py` (the comparator/sign/length/divisible parse
sites), `semantics/claims.py` (subject binding and normal form), `semantics/emit.py` (the rule/relation/domain
rendering), `semantics/formal.py` (the Python-notation reader), `harness/project_behavior.py` (a separate
comparison builder), and the gate in `harness/premises.py` + `harness/entail.py`.

**The honest difficulty.** That logic is interwoven with the other elements: `claims._atom` handles a
comparison alongside membership, subject binding and disjunctive normal form; `emit._part` renders a
comparison alongside negation, ranges and quantifiers. So "one flat module" is not reached in a single move —
it is the sequence of small consolidations below, each behavior-preserving.

### Task C1 — one home for the comparison sign/operator table (reader side)

The comparison element's core knowledge — which set of signs `⊆ {-1,0,+1}` means which operator, and which
operator is its negation — is copied in **six places inside the reader** (`semantics/`): `parse._OP`,
`emit._OP`, `claims._OP` (signs→op), `claims._SIGNS` (op→signs), `claims._NEGATED`, `emit._NEGATED`. Five are
written-out literals; `claims._OP` is derived from `claims._SIGNS` by a comprehension. Collapsing those six
into one home is the first brick. (Deferred to later tasks: `harness/brief.py::_NEGATED`, the legacy reference
reader the parity suites compare against — C1c; `harness/project_behavior._COMPARISONS`, a plain `set` whose
key order is a schema enum — C1b; and the differently-keyed forms `formal._SIGNS`, `lexicon._RELATION`,
`entail.COMPARE`, `premises._PREMISE_OPS`.)

*The worker writes exactly these five paths and touches nothing else; it does not edit the spec and does not
commit:* new `semantics/comparison.py`; new `tests/test_comparison_table.py`; edits to `semantics/parse.py`,
`semantics/emit.py`, `semantics/claims.py`.

*New `semantics/comparison.py`* (this path is provisional until C4 settles where the whole comparison module
lives):
```python
"""The comparison element's sign/operator table — the one home for which sign-set means which operator,
and which operator is its negation. Interface frozen: SIGNS, NEGATED, op_for, signs_for, negated_op. The
other forms of this knowledge elsewhere in the base (ast-keyed, schema-enum, basis-decomposition, and the
evaluator callables) are brought to derive from here in later tasks."""
SIGNS = {"<": frozenset({-1}), "<=": frozenset({-1, 0}), ">": frozenset({1}),
         ">=": frozenset({0, 1}), "==": frozenset({0}), "!=": frozenset({-1, 1})}
NEGATED = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}
_OP = {signs: op for op, signs in SIGNS.items()}   # signs -> op, the inverse (the comprehension claims._OP used)
def op_for(signs):  return _OP[signs]       # KeyError on an unmapped sign-set, as the base's _OP[signs]
def signs_for(op):  return SIGNS[op]        # KeyError on an unknown op, as the base's _SIGNS[op]
def negated_op(op): return NEGATED[op]      # KeyError on an unknown op, as the base's _NEGATED[op]
```
These three are plain lookups over `frozenset`/`str`, not Detective pin targets (a `frozenset` cannot be an
`--input` literal, and the base has no pin on any `semantics/` function). The hand-written
`tests/test_comparison_table.py` asserts: the six `SIGNS` entries; that `op_for` is their exact inverse; the
six `NEGATED` entries; and that `op_for`, `signs_for` and `negated_op` each raise `KeyError` on an unmapped
input.

*Replacements — delete the module-level tables and call the module instead* (absolute import, as the base
uses: `from uroboros.semantics import comparison`). Locate by symbol and pattern, confirming the counts by
`grep`; do not use line numbers.
- Delete the module-level definitions: `_OP` in `parse.py`; `_OP` and `_NEGATED` in `emit.py`; `_SIGNS`, the
  derived `_OP` comprehension, and `_NEGATED` in `claims.py`.
- Replace every subscript of a deleted table with the matching call: `_OP[x]` → `comparison.op_for(x)`,
  `_SIGNS[x]` → `comparison.signs_for(x)`, `_NEGATED[x]` → `comparison.negated_op(x)`.
- Counts are **by occurrence** (one line may hold two subscripts — `emit` line 209 does), so count with
  `grep -o`; the real check is that after the edit a `grep` for `_OP[`, `_SIGNS[`, `_NEGATED[` over the three
  files is empty. `parse.py` — `_OP[…]` ×2; `emit.py` — `_OP[…]` ×4, `_NEGATED[…]` ×1; `claims.py` —
  `_SIGNS[…]` ×2, `_OP[…]` ×5, `_NEGATED[…]` ×1 (15 call-sites in all).

*Gate (per task) — the targeted tests that exercise the comparison reader, run locally in seconds* (from the
repo root after `uv sync`):
```
uv run pytest -q tests/test_semantics_parity.py tests/test_semantics_registers.py \
  tests/test_semantics_basis.py tests/test_semantics_project_phrases.py \
  tests/test_semantics_spelled_multiplier.py tests/test_semantic_interface.py \
  tests/test_semantic_gate.py tests/test_comparison_table.py
```
The **full fast suite** (baseline-diff) is the comparison-section gate, run once at the element's completion,
not per task. Already run for C1 as the template's first proof: **4809 passed** (21 of them the new table
tests); the only failures are the two environment-dependent `tests/test_capture_run.py` tests that fail
identically at HEAD — the live `qwen3.5-4b` capture test with the model server down, and the archive test
with the `.detective` fixture absent — so C1 changes no verdict.

*Done — the worker:* `semantics/comparison.py` and `tests/test_comparison_table.py` exist as above; the six
reader-side tables are gone, replaced by `comparison.*` calls; the pytest command passes; the only changed or
added paths are those five files. *Then the lead:* reviews, makes the matching ARCHITECTURE/BUILD edit, runs
`ci_local.sh` on the export of the commit, and commits them together.

### Task C2 — the comparison module owns its read-builder operations

The comparison element's read-builders — the `OPERATIONS` functions that turn a parsed `Op` into a
`Comparison`/`Interval` predicate — are `_compare` (COMPARE), `_sign` (SIGN, a comparison with zero) and
`_between` (BETWEEN, a range = two comparisons). They live in `operators.py` today; they move into
`comparison.py` so the element owns them. `operators.py` keeps the dispatcher `evaluate` and the `OPERATIONS`
registry — the shared core the cassettes plug into — and the shared placeholder `SUBJECT` moves to the new
`semantics/base.py` so both the moved and the remaining operations reach it without a circular import
(`rulings.md`). (`_length` and `_divisible` build a `Comparison` of a *derived* term — a length, a modulo — so
they compose a measure/arithmetic element with comparison, and they and `_sum` stay for their own elements'
tasks. The parse routing that feeds these stays in `parse.py`; untangling the parser per element is a later,
separate task.)

*The worker writes exactly these paths; it does not edit the spec and does not commit:* new
`semantics/base.py`; edits to `semantics/comparison.py` and `semantics/operators.py`. Move function bodies
**verbatim** — copy them, do not rewrite. If a move would change behavior, or a name a moved function needs is
not reachable without a circular import, STOP and report.

*New `semantics/base.py`* — the shared reader substrate (grows only as elements split; for now just the
subject placeholder):
```python
"""semantics.base — the shared reader substrate the element modules (cassettes) plug into: the unbound
placeholders and shared constants that operation functions across elements depend on. operators.py keeps the
evaluate dispatcher and the OPERATIONS registry; element modules own their operations and import from here."""
from uroboros.semantics.predicates import Var
SUBJECT = Var("_", None)  # the subject a condition is about, bound by the claims layer
```

*Into `semantics/comparison.py`* — add the imports it needs (`from uroboros.semantics.base import SUBJECT`;
`from uroboros.semantics.predicates import Comparison, Interval, Negation, Literal, complement`) and move in,
verbatim from `operators.py`: the helper `_numeric`; the constant `INCLUDED = frozenset({0})`; and the
functions `_compare`, `_sign`, `_between` (`INCLUDED` and `_numeric` are used only by `_between`, so they move
with it, not to `base`).

*Edit `semantics/operators.py`:*
- Delete the definitions now moved: `SUBJECT`, `INCLUDED`, `_numeric`, `_compare`, `_sign`, `_between`.
- Add two imports: `from uroboros.semantics.base import SUBJECT` (the remaining operations `_length`, `_in`,
  `_divisible` still use it) and `from uroboros.semantics import comparison` — `operators.py` does **not**
  import `comparison` yet (C1 did not touch this file), and the rewired `OPERATIONS` entries below need it.
- In the `OPERATIONS` dict, point the three labels at the moved functions: `"COMPARE": comparison._compare`,
  `"SIGN": comparison._sign`, `"BETWEEN": comparison._between`.
- Change nothing else — `evaluate`, every other `OPERATIONS` entry, and every other operation stay exactly as
  they are.

*Gate (per task) — the targeted tests that exercise the comparison read end-to-end and the registry, locally
in seconds:*
```
uv run pytest -q tests/test_semantics_parity.py tests/test_semantics_registers.py \
  tests/test_semantics_basis.py tests/test_semantics_project_phrases.py \
  tests/test_semantics_spelled_multiplier.py tests/test_semantic_interface.py \
  tests/test_semantic_gate.py tests/test_operation_roles.py tests/test_comparison_table.py
```
(The full-suite baseline-diff is the comparison-section gate, run once at the element's completion.)

*Done when* (conditions to reach, not a record that they hold): `semantics/base.py` holds `SUBJECT`;
`_compare`/`_sign`/`_between` (+ `_numeric`, `INCLUDED`) live in `comparison.py` with bodies unchanged;
`operators.py` no longer defines them or `SUBJECT`, imports `SUBJECT` from `base` and `comparison` as a module,
and `OPERATIONS` points `COMPARE`/`SIGN`/`BETWEEN` at `comparison.*`; the targeted gate passes; the only
changed or added **code** paths are `base.py`, `comparison.py`, `operators.py` (the lead's uncommitted `docs/`
are separate and untouched). *Then the lead:* reviews, runs the section gate at the element's completion,
commits.

### Task C3 — the comparison module owns its formalize rendering

The formalize role has two dispatchers in `emit`: `_part` routes a predicate to Python, `python` routes a
term. Rendering is top-down and recursive (rendering a comparison renders its two sides back through
`python`), so the dispatchers stay in `emit` as the chassis; the comparison element owns the rendering of
**its own nodes** — `Comparison` and `Interval` — and calls back through the shared term renderer for the
sub-terms, which are not its to render. (Read moved bottom-up and cleanly; formalize cannot, because `python`
dispatches to the arithmetic/count/transform term-rendering and recurses.)

Today that rendering is two branches of `emit._part` plus the helper `emit._range` with its `_LOW`/`_HIGH`
bound maps. They move into `comparison.py` as functions that take the shared term renderer as an **argument**,
so `comparison` needs no import of `emit` and there is no cycle. `emit._part` then delegates the two branches.

*The worker writes exactly these paths; it does not edit the spec and does not commit:* edits to
`semantics/comparison.py` and `semantics/emit.py`. Move bodies verbatim except the one mechanical change named
(reading the term renderer from the parameter instead of the module-level `python`). If a move would change a
rendered string, STOP and report.

*Into `semantics/comparison.py`* — add, owning comparison's formalize rendering:
```python
_LOW = {frozenset({0, 1}): "<=", frozenset({1}): "<"}    # a range's low bound, written before its term
_HIGH = {frozenset({0, -1}): "<=", frozenset({-1}): "<"}  # and its high bound, after

def render_comparison(part, negated, render_term):
    """A Comparison as Python, ``lhs op rhs`` (op negated under NOT); render_term is the shared term renderer."""
    op = negated_op(op_for(part.signs)) if negated else op_for(part.signs)
    return f"{render_term(part.lhs)} {op} {render_term(part.rhs)}"

def render_range(part, negated, render_term):
    """An Interval as one chained comparison ``low <= x <= high`` (each bound as inclusive as stated); under NOT, wrapped."""
    low = f"{render_term(part.low.rhs)} {_LOW[part.low.signs]} " if part.low is not None else ""
    high = f" {_HIGH[part.high.signs]} {render_term(part.high.rhs)}" if part.high is not None else ""
    text = f"{low}{render_term(part.term)}{high}"
    return f"not ({text})" if negated else text
```
(`op_for` and `negated_op` are already in `comparison` from C1.)

*Edit `semantics/emit.py`:*
- Delete `_range`, `_LOW` and `_HIGH` (moved; `_range` is called only from `_part`, and `_LOW`/`_HIGH` only
  from `_range`).
- In `_part`, replace the `Interval` branch body (`return f"not ({_range(part)})" if negated else
  _range(part)`) with `return comparison.render_range(part, negated, python)`.
- Replace the final `Comparison` branch (the `op = ...` line and `return f"{python(part.lhs)} {op}
  {python(part.rhs)}"`) with `return comparison.render_comparison(part, negated, python)`.
- Change nothing else — `python`, every other `_part` branch, and the rest of `emit` stay exactly as they are
  (`emit` already imports `comparison`).

*Gate (per task) — the targeted tests that exercise emit's comparison/range rendering end-to-end, locally in
seconds:*
```
uv run pytest -q tests/test_semantics_parity.py tests/test_semantics_registers.py \
  tests/test_semantics_basis.py tests/test_semantics_project_phrases.py \
  tests/test_semantics_spelled_multiplier.py tests/test_semantic_interface.py \
  tests/test_semantic_gate.py tests/test_comparison_table.py
```
(The full-suite baseline-diff is the comparison-section gate, at the element's completion.)

*Done when:* `comparison.py` has `render_comparison`, `render_range`, `_LOW`, `_HIGH`, producing byte-identical
strings to the old `emit` branches; `emit` no longer defines `_range`/`_LOW`/`_HIGH` and its `_part` delegates
the `Comparison` and `Interval` branches to `comparison.*`; the targeted gate passes; only the two code paths
changed. *Then the lead:* reviews, runs the section gate at the element's completion, commits.

### The remaining comparison tasks (to be written to C1's bar)

- **C1b** — `harness/project_behavior._COMPARISONS` (`{"==": {0}, "!=": {-1,1}, "<": {-1}, ...}`) duplicates
  comparison's op→signs content as plain sets, in its own schema-enum order `== != < <= > >=`, used two ways:
  `{"enum": list(_COMPARISONS)}` (order matters — it is `project_behavior`'s own schema) and
  `frozenset(_COMPARISONS[op])` (a signs lookup). Take the signs from `comparison`, keep the order local:
  add `from uroboros.semantics import comparison`; replace the `_COMPARISONS` dict with a tuple
  `_COMPARE_OPS = ("==", "!=", "<", "<=", ">", ">=")`; the enum becomes `{"enum": list(_COMPARE_OPS)}`
  (byte-identical list) and the lookup becomes `comparison.signs_for(op)` (the same frozenset). Gate: the
  `project`/`project_behavior` suites plus `tests/test_comparison_table.py`, behavior unchanged.
- **C1c (deferred, knowingly).** `brief.py::_NEGATED` is a copy of comparison's negation map in the legacy
  reference reader the parity suites compare `semantics` against. Folding it into `comparison` now would couple
  the oracle to the code it checks and remove the parity cross-check on that table — and `brief.py` is not
  permanent (`rulings.md`). The sounder move is to leave `brief.py` independent until it is retired as a whole
  (a larger task tied to giving the reorganized reader its own tests, the oracle question), so this single
  duplicate goes when `brief.py` does, not before.
- **C4 (the gate role) — no code to move.** The deciding engine (`entail`, a cohesive TrialLedger port; the
  relation sandbox; `premises`' generic compile/decide) is shared chassis that decides every element's
  constraints alike as `Literal(key, op, value)` (`rulings.md`). The comparison element already owns the
  *form* of its gate-constraint the chassis consumes — the `when`-triple operator (`comparison.op_for`, C1)
  and the relation string (`comparison.render_*`, C3). So C4 is this recognition, not an edit; the comparison
  module does not reach into the harness.

---

## The membership element

Membership (`Membership(element, collection, sign)` — a character or value in or not in a string/collection,
"with '='", "without '='") is leaner than comparison: no sign/operator table, no duplication to collapse (the
`_BEARING_WORDS` copy in `parse`/`brief` is a heading-word list, not membership's), and the gate is shared
chassis again — a `Membership` never becomes an entail `Literal`; it renders to a relation string the sandbox
evaluates (grounding: `/tmp/uro_extract/ground/membership.md`). So it is two moves mirroring C2 and C3, plus
the same gate finding.

### Task M1 — the membership module owns its read-builder

`operators._in` (`OPERATIONS["IN"]`) is the only producer of `Membership`; it moves into a new
`semantics/membership.py`. The parse routing that reads "with"/"without"/"containing" stays in the `parse`
chassis (per-element parser untangling is a later, separate task, as for comparison).

*Worker writes exactly these paths; does not edit the spec, does not commit:* new `semantics/membership.py`;
edits to `semantics/operators.py`. Move the body verbatim. STOP and report if a move would change behavior or
need a circular import.

*New `semantics/membership.py`:*
```python
"""The membership element — a character or value in or not in a string/collection ("with '='", "without
'='"). Owns its read-builder _in (Op "IN" -> a Membership predicate) and, after M2, its formalize renderer;
its parse routing stays in parse, and its gate is the shared relation-string machinery."""
from uroboros.semantics.base import SUBJECT
from uroboros.semantics.predicates import Membership, Literal


def _in(operands, sign, signs):
    """"with '='", "without '='": the character in the subject (sign -1: not in it)."""
    if len(operands) != 1 or not isinstance(operands[0], Literal):
        return "operand_not_constant"
    return Membership(operands[0], SUBJECT, sign)
```
(Copy `_in`'s body verbatim from `operators.py`.)

*Edit `semantics/operators.py`:* delete `_in`; add `from uroboros.semantics import membership`; point
`OPERATIONS["IN"]` at `membership._in`; if `Membership` is now unused in `operators.py` (confirm by grep —
`_in` was its only user), drop it from the `predicates` import. Change nothing else.

*Gate (per task):*
```
uv run pytest -q tests/test_semantics_registers.py tests/test_semantics_parity.py \
  tests/test_semantics_basis.py tests/test_semantic_gate.py tests/test_semantic_interface.py \
  tests/test_semantics_project_phrases.py tests/test_semantics_spelled_multiplier.py
```
(848 at baseline; the membership subset is `-k "character or without or transforms or containing"`, 27 tests.)

*Done when:* `membership.py` holds `_in`; `operators` no longer defines it, imports `membership`, and
`OPERATIONS["IN"]` is `membership._in`; the gate passes unchanged; only the two code paths changed.

### Task M2 — the membership module owns its formalize rendering

The `Membership` branch of `emit._part` moves into `membership.py` as `render_membership(part, negated,
render_term)`, taking the shared term renderer as an argument (as C3 did); `emit._part` delegates.

*Worker writes:* edits to `semantics/membership.py` and `semantics/emit.py`.

*Into `membership.py`:*
```python
def render_membership(part, negated, render_term):
    """A Membership as Python: ``element in collection`` / ``element not in collection``; inside iff
    (sign > 0) != negated. render_term is the shared term renderer."""
    inside = (part.sign > 0) != negated
    return f"{render_term(part.element)} {'in' if inside else 'not in'} {render_term(part.collection)}"
```
*Edit `emit._part`:* replace the `Membership` branch body (the `inside = (part.sign > 0) != negated` line and
the `return f"{python(part.element)} ..."`) with `return membership.render_membership(part, negated, python)`;
add `from uroboros.semantics import membership`; keep the `isinstance(part, Membership)` dispatch and the
`Membership` import. Change nothing else.

*Gate:* the same semantics set as M1. *Done when:* `membership.render_membership` renders byte-identically to
the old branch; `emit._part` delegates; the gate is unchanged; two code paths changed.

### Gate (the end role) — nothing to move

As for comparison: a `Membership` is decided by the shared chassis (`claims._held` → a relation string →
`emit._relation`/`_condition` → the sandbox and `premises._relations_say`), all general. Nothing
membership-specific lives in `premises`/`entail` to move; `entail`'s own `in`/`not_in` means "a value among a
tuple of constants", which the base never maps `Membership` to.

## The remaining elements

Comparison (the pilot) and membership have their sections above. Still to author, each from its own grounding,
on the same template — the contained reader-side ones next, then the entangled, then the new element last:

- **Property** (`refuses`/type assertions — `TypeAssertion`) and **quantification** (`any` over lines —
  `Quantified`): contained reader-side elements, expected to mirror the membership shape (a read-builder move,
  a formalize-render move, the shared gate).
- **Arithmetic** (`PLUS`/`MINUS`/… , `SUM`, `ROUND` — `Arithmetic`): entangled, because the shared term
  renderer `emit.python` dispatches into its rendering (`_rounding`/`_bounds`/`_normal`/…); its split needs
  care and is grounded when reached.
- **Outcome and refusal** (return a value / raise): the most cross-cutting element — its result-form string
  `returns:<repr>`/`raises:<Name>` is handled inline in ~a dozen reader and harness sites with no shared
  constant, and it is duplicated in the legacy `brief.py`. First brick is a shared home for the result-form;
  its gate must name the tests that actually exercise the touched `premises` functions, not `tests/detective`
  (no pins there). Grounding: `/tmp/uro_extract/ground/outcome-refusal.md`.
- **Obligation** (the deontic *must* / *must not*): new to the base, built out last, of the same three-role
  shape.
