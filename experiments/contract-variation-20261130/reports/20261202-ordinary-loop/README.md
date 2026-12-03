# Ordinary build and project handoffs, 2026-12-02

The [manifest](manifest.json) identifies the Python source and dependency
snapshots, invocation conditions, native ledger digests and archived bytes.
An exact entry has the original bytes. An excerpt gives the original native
digest and its archived digest, with local paths replaced by aliases. The
packet keeps the decision-bearing fields and selected native payloads. It
omits redundant logs, machine state and large schemas where a digest and the
action-bearing payload fields suffice. The captures used successive frozen
implementation snapshots with a common recorded Git base and different
Python-tree hashes. The packet records no Git placement.

## Scoped receiver repair

The [public frame and starter](receiver-scope-live/input/brief.json) require
`read(0)` to return `True` and allow `read(1)` to return `True`, return the
integer `1`, or raise `LookupError`. The
[baseline](receiver-scope-live/baseline/receiver.py) returned float `1.0` at
slot 1. The check preserves the type distinction. It also protects the
independent result at slot 0. The
[actual request](receiver-scope-live/attempt_01/request.json) displayed that
evidence and opened only `read`, with the remaining class context read-only.

The [verbatim fresh reply](receiver-scope-live/attempt_01/reply.txt) supplied
both `read` and an unopened constructor. The decoder refused the original
with `construction:scope`. It compiled the
[projected method proposal](receiver-scope-live/attempt_01/scope_projection.py)
on the retained source after checking the same scope and dependencies. The
[decision](receiver-scope-live/attempt_01/decision.json) attributes construction
refusal to the original reply and runtime results to the new candidate. The
[exact candidate](receiver-scope-live/attempt_01/candidate/receiver.py)
returns `True` at slot 0 and raises `LookupError` at slot 1. Its
[observations](receiver-scope-live/attempt_01/candidate/observations.json)
show the gained target and the preserved point. The
[final build](receiver-scope-live/build.json) reports `checked_histories`.

One condition sent the current request to local Ollama Qwen3.5 4B. The other
substituted [one archived model reply](receiver-scope-replay/archived-model-reply.txt)
at transport and permitted no further response. Both selected source SHA-256
`febaeef866b9c1f6c694f40f7f593bc5cc7457ffe258ea0664fc862161831f3f`.
The independent grader had no part in generation and checked four sequences
on fresh instances with positional and keyword calls. It passed
[20/20 fresh](receiver-scope-live/independent-grade.json) and
[20/20 replay](receiver-scope-replay/independent-grade.json).
The two earlier preflight faults in the manifest have no writer reply or
behavioral verdict. The fixture uses an authored receiver frame. The ticket
cases below record the separate ordinary prose intake.

From this packet directory, rerun the independent checks on the exact bytes.

```sh
python3 receiver-scope-live/grade.py receiver-scope-live/attempt_01/candidate/receiver.py
python3 receiver-scope-replay/grade.py receiver-scope-replay/attempt_01/candidate/receiver.py
python3 balance-net/grade.py balance-net balance-net/selected/balance.py balance
```

## Module premise review and construction

The [balance-net prose](balance-net/input/original-brief.txt) was supplied
through an [operator frame](balance-net/input/brief.json) on the default
installed `build` route. Independent confirmation settled
`received - spent`. The [lowered plan](balance-net/semantic.json) includes an
equal-input check where the represented alternatives agree, as well as points
that separate them. The [actual writer call](balance-net/writer-call.json)
carries its finite intent tests and fill schema. The source checked and
selected by the controller passed [25/25 independent points](balance-net/independent-grade.json).
The converse specification
[stopped at independent dissent](balance-reverse/build.json) because the
compiled restatement reversed the source's positional parameter order.
Fresh raw [inclusive](surcharge-inclusive/build.json) and
[exclusive](surcharge-exclusive/build.json) variants reached
`build:reading_revision:abstain` before construction. No selected Python
was available for independent grading in those three cases.

## Ordinary receiver source revision

For the [remove](tickets-remove/receiver-roles.json) and
[preserve](tickets-preserve/receiver-roles.json) ticket briefs, separate local
review rejected a proposed source reading and cited the governing clause.
The successor request carried that finding and the exact rejected hypothesis.
The proposed diagnostic histories lacked valid argument binding or valid
constructor binding. Both source-revision calls returned a program
identical to the rejected proposal, leaving the role review open. The
[remove calls](tickets-remove/source-review-and-revision.json) and
[preserve calls](tickets-preserve/source-review-and-revision.json) preserve
each issued request's action-bearing content and returned model reading.
The runs ended at `state_proposal:author_abstained` before a candidate,
execution, or grade.

## Project source boundary and public runtime control

Fresh [label points](label-points/input/brief.txt) entered
`project --from-brief` with its
[authored public frame](label-points/input/semantic.json).
The [behavior calls](label-points/behavior-calls.json) carried that public
authority into revision. The
[proposed Python experiments](label-points/behavior-inquiries.json) were
refused by experiment policy or form validation before a valid observation.
The model then abstained. The native project ended at
`project:behavior_revision_abstained` before the unit writer and assembly.
With networking disabled, restore re-established that same unresolved result
with zero new model calls and the checkpoint files identical. The manifest
carries the restore receipt digest and the per-file comparison.

A [separate scripted project regression](../../../../tests/test_project_runtime_loop.py)
exercises a reached public contradiction. On `measure('semantic-only-input')`
the [first checked unit source](project-scripted-21-to-20/round_00/project_unit.py)
returned 21. The [issued successor excerpts](project-scripted-21-to-20/round_01/writer-calls.json)
carry the observed value, rejected fill and expected value 20. The
[second checked source](project-scripted-21-to-20/round_01/project_unit.py)
returned 20, and the
[assembly observed 20](project-scripted-21-to-20/assembled-semantic.json)
on its own source basis. The regression uses scripted replies, native
Python observations and an admission stub. It also checks that restore
refuses resealed changes to a derived successor or to the authority shown to
translation. The project regression was rerun with this packet's capture.

```sh
uv run pytest -q tests/test_project_runtime_loop.py::test_project_writes_public_only_and_rechecks_changed_source_on_retry
```
