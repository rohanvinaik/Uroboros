# Bounded construction and durable revision

Project proposals and revisions participate in the same reasoning state
as module construction. The [overhaul specification](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#the-interwoven-compiler-and-writer-loop)
requires owner, interface, behavior and integration evidence to reach each
applicable child, translation, restore or placement decision. The sections
below describe the current controller and attachment support.

Uroboros has a controller for construction under a fixed module contract and
a controller for a bounded assembled project. Both preserve the confirmed
authority, hold proposals as alternatives, and check the consequences of a
revision. They keep design, behavioral checks and delivery at their own scope.
[Current architecture](ARCHITECTURE.md) · [Project experiment archive](../experiments/project-20261118/README.md)

A design separator tells the controller which proposals predict different
outcomes at one input. The assembled observer tells it what the selected
source does. A confirmed public obligation judges that result even where all
represented designs agree. A measured disagreement can route a scoped source
question while leaving authority open. A public contradiction can warrant
repair or rejection while its cause remains unresolved. Transfer a point by
checking its scope and effects under the recipient design's authority.
[Public obligation and continuation checks](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#public-obligation-checks)

## One module under a fixed contract

```sh
uv run uroboros --model qwen3.5-4b project CONFIRMED.json --out RUN
```

The controller wraps the ordinary local line and admission. It can reopen a
supported construction after a registered decomposition hand-back or a checked
fixed-scaffold contradiction. Its catalogue includes scan/merge, fold, filter/map,
guard/compute, first-match search and mapping collection. Supported role
assignments are bounded and enforced during decoding. A proposed construction
preserves the confirmed signature, domain, premises, effects, tests, dependency
declarations and authority. A fresh line checks the whole module, including
callers of a changed function. Unsupported scaffold or scope decisions retain a
named residual.

A fixed path can refute a whole construction when the contradicted behavior
follows before any open cell can affect it. The applicability reader has
bounded fixed-unpack and empty-path cases. It requires admitted inputs, a
fresh premise contradiction and the relevant execution warrant. Unknown
calls, possible delayed execution and reached holes can leave applicability
undetermined. One failed fill supplies evidence about that fill.

The installed `build` uses this controller after finalizing a supported module
brief by default with two design calls. `--design-budget 0` uses the direct
line. Inquiry, learning, repair and design budgets have distinct scopes.
The `uroboros.construction/1` checkpoint binds the source, options, attempts,
selected construction and evidence. A completed proposal saved before interruption
can be consumed on resume without another model call. Changed inputs, options or
artifacts receive their own refusal. Restoring this checkpoint verifies the
recorded completion and does not measure fresh candidate behavior.

## Building a project from a prose file

```sh
uv run uroboros --model qwen3.5-4b project --from-brief brief.txt --out RUN
```

The supported route proposes two or three flat reachable Python modules and
a command with one string input. Name the public module and callable, a
single string parameter and its result type, and the required command output
and exit behavior. The original brief, complete declaration and command adapter
go to independent project review. Each callable's premises then receive their
own confirmation against its approved declaration and dependencies. The public
command's streams and exit status belong to that interface. A direct callable
keeps its own return, refusal and effect obligations.

The controller runs the selected unit through construction and admission. The
assembler emits named owners and validates call and import edges against the
selected source and layout. Integration observes the assembled callable and
command, runs the relevant tests with imports bound to the delivered owners,
and checks the required argument handling and supported success and refusal
cases. The checked delivery directory and design reports are linked from
`RUN/project.json`.

Read the design's `calls.json` and the unit writer's `round_*/calls.jsonl`
when an attached obligation changes construction. An applicable public
contradiction carries its exact source and public input into the next request.
A helper receives a translated constraint only when the destination scope
warrants it. The final assembled observer checks a distinct source basis.
The scripted trace reaches a 21-to-20 revision and independently reconstructs
the stored successor on restore. The fresh label-points run restored an
unresolved source-reading boundary with no new model calls and without
reaching assembly. [Both recorded conditions](../experiments/contract-variation-20261130/reports/20261202-ordinary-loop/README.md)

### Stated organization and design guidance

Use `--organization ORG.json` to supply any of the following organizational
commitments in addition to the prose brief.

```json
{
  "module_count": 3,
  "owners": {
    "parse_span": "parsing",
    "render": "formatting",
    "run": "cli"
  },
  "requires_edges": [["cli", "parsing"], ["cli", "formatting"]],
  "forbids_edges": [["parsing", "formatting"], ["formatting", "parsing"]],
  "guidance": ["Keep effects in the command adapter."]
}
```

Edges are importer first, imported second. Module names are flat stems without
`.py`. Ownership and module count are checked at binding. Edges are checked
after executable drafting. The file's guidance informs open design choices.
The source reader carries represented ownership, module count, import
direction and command conventions into the executable checks. Independent
review receives the original wording, including spans the reader cannot
represent. An explicitly undecided observable choice can return a
source-linked question before translation.

The canonical authority is pinned at `RUN/organization.json` and bound to the
checkpoint and design reports. A confirmed organization can be restored from
that copy. `--project-guidance on` or `off` controls exposure to design criteria.
If omitted it inherits `--taste`, which separately enables the optional
behavior-preserving unit form pass.

### Authored relations on the assembled public callable

Use `project --from-brief BRIEF --semantic-contract FILE --out RUN` to attach a finite, authored relation frame. The controller binds executable arguments to the confirmed public declaration. After the normal integration checks, it observes each supported public obligation on the assembled callable in the sandbox. The check uses typed membership in the target's allowed set, including points on which rivals agree. The result binds the probe basis and delivered file inventory. Its typed return or refusal stays distinct from the contract's prediction.

The frame is pinned byte for byte as `RUN/semantic-contract.json`. The
design's `semantic.json` and sealed report retain public observations and
planner evidence. Resume can use the pinned frame without the flag. Restoring
a checked delivery reobserves it without model inference and reports changed
or unavailable evidence. An unavailable initial observation keeps the
candidate sealed. Resume verifies its selected source, assembly, integration
and pinned frame, then runs the observer again without inference. The
checkpoint lists retries bound to the sealed report's digest. A successful
retry makes the candidate available for delivery. A retry must agree with
any identified observer and already observed results. An independent
contradiction stands even if another probe is unavailable. The parent-to-design revision
path can reopen a helper when its own evidence warrants that action.
[Running an attachment](CODING.md#attach-an-authored-semantic-contract) · [Propagation scope](THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#current-scope-of-evidence-propagation)

### Checked change across design attempts

Only an applicable refusal or a checked consequence can authorize a scoped
revision. A revalidated module binding or callable issue can reopen the
affected design while preserving the prior confirmations where applicable.
A project reviewer can supply a specific objection with the named surface
and original wording. The controller validates what its declarations and
receipts can decide, and retains the reviewer's attributed judgment. A
revised design faces the relevant review and assembly checks again.

For compatible finalized designs, a confirmed parent supplies the reference
for comparison at a retained point or a separating input from the represented
family. A supplied, independently confirmed binding contract retains its
authority. When two model-derived readings of the same brief disagree, a
fresh source review decides which scoped premise the original wording supports.
It sees the exact competing premises and the original wording. Their computed
outcomes stay in the comparison receipt. If the review supports one replacement,
the controller can retire that exact premise, preserve the other executable
premises, and check the assembled candidate again. If the source remains open,
the project records the precise disagreement and gives it back. The
`source-dispute.json` and `design-learning.json` receipts retain their own bases.
A checked distinction can enter the project's learning ledger even when it
excludes only a historical design. The child receives that point immediately
and later translation receives the applicable checked witness. Source
supersession triggers fresh adjudication of saved observations against the
active contract. The design family and translation request carry current
eligibility, while the comparison preserves the historical judgment. If
one comparison excludes the proposed successor and an earlier design,
transfer each newly retained observation only when the successor's
confirmed premises still refute it.
[Project question policy](LEARNING_LAYER.md#questions-over-project-designs)

An authored `--semantic-contract` is carried into the translator's issued
request as public authority. An explicit command declaration binds the checks
before the first translation. With no identified export, the first request
carries the authored frame and defers binding until a concrete proposal. The
whole-project reviewer and independent public callable reviewer see the bound
calls, allowed outcomes and grounds. The finalized `contract.json` remains
the authority used to compare translations. The controller derives
`construction-contract.json` and `semantic-construction.json` from it. Only
the public child receives the projected executable obligations. Its ordinary
writer and repair requests carry the same assertions that the line checks.
A scoped helper request receives the export's standing without its numeric
labels. A dependency in a reviewed typed clause can supply context. Only
a reviewed, unconditional identity call with matching declared types can
transfer the exact public return through an argument-role mapping.

After the child, a separate observer evaluates those calls against the
assembled, exported Python callable. The integration check continues to run
the ordinary unit tests and command cases. An unresolved attached obligation
prevents child admission and project placement. When ordinary play completed
before that guard, diagnostic assembly can still observe other applicable
checks. A reached public contradiction can warrant a bounded project revision
with the exact source, input and observer in the next translator request.
The scope of that observation leaves helper attribution open.

The controller can offer bounded inquiry during a supported scoped design
repair. Read the actual `calls.json` for the one-definition signature, available
builtins and literal calls the observer can check. After a static refusal,
the next request shows the checked diagnostic and the exclusion. The
experiment instructions appear only when that reply remains available.
Each observed result applies to its submitted definition and call. A
source-grounded open choice goes back to its authority.

The translation and scoped replacement requests also show the typed return
line and optional refusal line accepted in the prose field. Use the same
typed expression syntax when the formula repair form is offered. It
supports integer arithmetic and conditional results with equally typed
branches. The reader still checks types and the prerequisites of partial
operations. The assembled candidate still owes parent behavior and fresh
integration.

### Revise a delivered command diagnostic

Run `uroboros project PARENT_RUN --revise-diagnostic CHANGE.json --out NEW_RUN`
to change the diagnostic of a checked prose project. The operator supplies one
or both of `error_text` and `error_exit`, such as
`{"error_text":"Use one route and quantity.","error_exit":2}`. `error_text` is
a single line of at most 500 characters and `error_exit` is an integer from 1
through 125.

The controller verifies the parent checkpoint on its original basis. It changes
the command's diagnostic and checks the new assembly and public behavior. The
original callable and its layout are carried forward under their existing
obligations. Attached semantic checks are observed again when present. The
revision uses the existing renderer and sandbox, with no model invocation.
Use the fresh `delivery/` when `revision.json` reports
`project:diagnostic_revised`. This receipt names a checked revision, and the
ordinary project checkpoint remains the parent for future invocations.

### Composed project placement

Use `--target REPO` when the requested delivery includes Git placement.
The project keeps its checked assembly available on a placement refusal.
Placement measures the emitted module owners with their projected intent
tests. It records fresh Detective setup, regime and certificate evidence
on those owners. A previously checked monolith has its own scope.
The clean-main transaction places only the measured source, tests and
certificates, with rollback on target gate failure. Report the commit
only when the selected placement receipt names it.
[Target gate and receipt](CODING.md#read-the-result-and-admit-it)

### Restore

For the prose project, repeat the command with `--resume`, the same brief,
effective options and exact output path. The `uroboros.module-project/1`
checkpoint binds the source bytes, model profile, authority, relevant
options, attempt inventory and selected delivery. Pinned organization and
semantic files can supply their original inputs. Restore recomputes the
source constraints from the saved brief and checks the assembled layout,
command and edges against them. Older checkpoints without a source-reading
field use the recomputed reading. A stored reading must match it. Restore
also derives the augmented child contract again, validates the scoped authority
in the actual translator and review requests, and reobserves reached assembled
semantics on sealed sources. The fixed child controller independently derives
successor findings from the recorded prior source and observation before it
accepts the corresponding writer request. Restore verifies recorded placement.
Archive verification selects the historical or current public protocol from
the supplied trusted package manifest. A missing projection in a current run
cannot select legacy verification. The installed CLI still requires its own
exact implementation basis.
Use a new output directory for revisions with changed authorities. The
native restore path can verify a completed, unchanged checkpoint without
inference.

## Current boundary

This controller coordinates a supported command and its callable owners.
An authorized diagnostic revision changes the specified error text and exit
behavior of a checked parent. More general module-by-module change
propagation across a larger dependency graph belongs to the
[composition reach goal](ARCHITECTURE.md#compose-and-revise-a-project-module-by-module).
Check the [evidence index](BUILD_HISTORY.md#evidence-index) for the actual
scope of live delivery, restoration and unresolved designs.
