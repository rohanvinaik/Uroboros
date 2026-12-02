# Uroboros

**Uroboros is a coding system that reasons in ordinary Python.** It can take a
failed attempt, work out what it needs to learn, construct an experiment, and
use the result to decide what to repair. A small local model proposes Python.
The design calls for intent, candidate design and checked evidence to drive
one construction and repair loop. The same supported decisions must determine the compiler’s permitted moves
and the writer’s requests.

The hard part is getting each fact to the decision it can inform. Python
can tell you that one call returned 22. A comparison tells you which proposed
explanations that result distinguishes. The person's requirements tell you
whether 22 is allowed. If the contract requires 21, the outcome matters even
when every proposed explanation predicts 21. The next request needs the
failed requirement and the facts the repair must preserve. When the evidence
leaves the cause open, the system can run an experiment to narrow it down.

That is the intelligence this project is about. A 4B model can write code for
a bounded request. The system around it can decide what a failure means and
which experiment or construction comes next. Together they make a coding
assembly line for the work Uroboros can express.

[Run it](#run-it) · [Operate it from prose](AGENTS.md) · [Architecture](docs/ARCHITECTURE.md) · [Thesis](docs/THESIS.md) · [Overhaul specification](docs/THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#the-interwoven-compiler-and-writer-loop)

## Trace an ordinary build

In a supplied-class build, `read(1)` could return `True`, return the exact
integer `1`, or raise `LookupError`. The incumbent returned float `1.0`,
which compares equal to `1` in Python and violates the typed contract.
The next request opened only `read` and carried that contradiction. A
fresh local reply also supplied a constructor. The compiler recorded the
scope refusal and measured a separately assembled proposal containing the
authorized method. The selected Python passed 20 independent observations
in each of the fresh and archived-reply conditions. The packet also records
where fresh raw-prose module, receiver and project runs stopped.
[Issued request, refusal, observations and selected source](experiments/contract-variation-20261130/reports/20261202-ordinary-loop/README.md)

## A repair the model never proposed

An integer container stores expiring values and can back them up and restore
them. A value with eight ticks left at backup should live until tick 28 when
restored at tick 20. Deletion must remove only the earliest live copy.

At Level 4 of this practice task, a local Qwen3.5 4B reply changed both
`restore` and `delete_at`. Together the edits fixed five observations and
broke two that already passed. **The score went up. Uroboros rejected the
combined patch.** The protected observations still applied.

| Experiment on the retained source | Gained | Lost | Decision |
|---|---:|---:|---|
| Both proposed bodies | 5 | 2 | Keep the incumbent and investigate |
| Only the proposed deletion | 0 | 2 | Discard the edit |
| Only the proposed restore | 5 | 0 | Select this source |

The rule was written in advance. The answer had to be found. The controller
constructed the proper subpatches, held the rest of the source fixed and ran
the checks itself. It selected a combination the model's reply had never
submitted. The selected code passed the four practice levels and agreed with
an independent implementation over 7,680 held-out operations. This is an
answer-withheld replay of real local replies. The controller worked out the
repair without further inference. [Decision record and grade](experiments/stateful-build-20261127/results/checked-transition-replay.json)

## An experiment the specification makes possible

Suppose an equipment shelf should allow a borrowed microphone to be returned,
reject a return of an unknown item, and expose availability. Both a borrowed item
and an unknown item can be absent. The loan history gives those cases different
meanings. An availability result alone leaves open whether a return actually
restored the state.

When a candidate refused the borrowed microphone, Uroboros used the observed
result to eliminate two represented explanations. A question about an unknown
item became redundant on that source. The system instead checked whether the
microphone could be borrowed again after a return and whether an unborrowed
camera could be returned. Both outcomes contradicted the confirmed behavior.
The next writer request contained the observations and narrowed the construction
to `put_back`. A control with a different exact history went straight to
ordinary repair.

This is the SICP connection in operation. The declarations give the controller
relations, legal ways to combine actions, and an abstraction for the state of
a loan. Python can then work out which observation matters. This replay stops
at the changed writer request. In a separate live shelf repair, the controller
used a public write through a returned list to distinguish sharing from
independence. The local writer repaired the checked fault, and the selected
source passed 610 independent checks. [Shelf decision and live repair](experiments/naive-workflows-20261128/README.md) · [Semantic operators](docs/SEMANTIC_OPERATORS.md)

## When the same update has a different return

In a live class build, advancing a dial by −3 from 4 had to leave it at 1. Two
operator-authored contracts differed only in the return from that call.
One required the previous value, 4. The other required the resulting value, 1.
The local writer produced the same implementation in both runs. The build
kept it for the resulting-value contract. For the previous-value contract,
the checker reached a wrong return and the compiler tried capturing the
value before the update. The trial passed the new check and preserved the
previously checked behavior. Both selected implementations passed independent
acceptance. [Live dial control](docs/BUILD_HISTORY.md#checked-return-phase-repair-2026-11-30)

Scripted ordinary builds also exercised an advance operation absent from the
worked examples and repaired the removal of one label while preserving
another. In fresh plain-prose runs, the system reached a public question about
a copy effect, then stopped when the source readings did not confirm it.
[Unexercised operation](docs/BUILD_HISTORY.md#unexercised-public-operations-2026-11-30) · [Public history results](docs/BUILD_HISTORY.md#public-history-before-whole-source-binding-2026-11-30)

## An earlier Codex-assisted run

A print shop fits seventeen postcards on a sheet. Pull enough whole sheets
for the order. Pull one fewer and the order must no longer fit. These two
requirements give each nonnegative order exactly one answer while leaving
the choice of algorithm open.

In a live run from a Codex-authored, independently confirmed operator
contract, the 4B's first expression failed
at zero. Guarding zero exposed a different error. At one postcard the writer
pulled seventeen sheets. The line carried the corrected zero case and the
remaining minimality violation into the next construction. It rechecked both
on the resulting implementation. Source, tests and the qualified certificate
landed together. The committed code passed 4,109 independently checked orders.
[Postcard repair and qualifications](experiments/assisted-print-shop/README.md)

## From a paragraph to two modules

The prose-project route can propose and review the design of a small command
with a reusable public function. For the stamp-rate brief, the local system
derived the callable and command behavior, built the two module owners, and
checked the assembled command. Restoring the verified checkpoint with
networking disabled reproduced the delivered source and independent results.
The [project controller](docs/PROJECT_CONTROLLER.md) defines the supported
public interface, organization constraints, diagnosis revision and placement.
[Stamp-rate delivery and restore](experiments/project-20261118/results/stamp-rate-prose-delivery.json)

## The whole system is the intelligence

1. **Read and confirm intent.** A local call can propose a public declaration.
   The compiler translates supported clauses into source-linked premises. A
   separate recorded review or the person can confirm those premises. An
   unsupported clause or a material choice produces its own hand-back.
2. **Compile the open construction.** The contract fixes settled interfaces,
   operations and dependencies. A scoped schema constrains the model's
   remaining AST or Python choices, and the compiler checks the candidate
   before execution.
3. **Observe and judge.** Python establishes what a candidate did. Confirmed
   premises judge the outcome where applicable. Detective and Wesker measure
   implementation distinctions under a versioned mutation regime.
4. **Choose the next move.** A checked observation can narrow the live
   alternatives, preserve a working incumbent, license an experiment or
   route a scoped repair. The contract and evidence survive across calls.

These are different sources of knowledge. A person owns the intent. The same
local model can serve different roles through separate attributed calls.
A writing call cannot independently confirm itself. A supported route can
continue without a person between attempts. A genuine open choice about
behavior can still go back to its owner. [Independent confirmation](docs/CONFIRMING.md)

The system has to carry every fact that can change the next decision and
respect what each fact actually establishes. A missed check can hide a wrong
answer. A check of one input can settle that input while leaving its cause or
a different call open. The module and receiver builds carry independent
grounds into repair. The assembled project checks applicable finite public
obligations even when all represented designs agree. [Evidence propagation in the build](docs/THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#evidence-propagation-across-the-build) · [Checked scope](docs/THEORY_OF_THE_CASE_INTENT_AND_COMMUNICATION.md#current-scope-of-evidence-propagation)

## What mutation tests add

Wesker generates implementation alternatives. Detective measures whether the
tests distinguish them and retains the standing of each finding. Uroboros
routes observed witnesses back to confirmed premises, where they can be
judged as intended behavior. A witness whose intent remains open can become
a question. A finite receiver-history check and an assembled public-project
check come from their own observers.

## What a certificate means

A qualified unit certificate names the measured operator regime and scope.
Assertion kills, crash-only distinctions, candidate equivalence judgments
and residuals retain their separate standings. Code selection, independent
acceptance and Git placement are separate events. Require the applicable
receipt and exact source identity when reporting each one.
[Delivery and interpretation](docs/CODING.md#read-the-result-and-admit-it)

## Learning without a teacher who knows every answer

An experiment can resolve one part of a problem while other parts remain
open. Its observation can rule out several related alternatives and change
the next question. Uroboros retains scoped distinctions and can revalidate
them against a related unit's own premises. Historical findings carry
provenance. An observation applies where its source, observer and authority
support it. The corpus records each decision before its answer and keeps
the outcome and independent grade available for later evaluation.
[Learning and corpus protocol](docs/LEARNING_LAYER.md)

## Taste

An authored project contract can require module ownership and dependency
boundaries. Optional design guidance can also inform choices the person
left open. Detective's taste lenses can suggest improvements in form,
cohesion and simplicity. On the supported unit path, accepting an actual
rewrite requires preservation, applicable fresh certification and a
measured reason to prefer it. [Operating the optional form pass](docs/AUTONOMOUS_BUILD.md#optional-taste-and-delivery)

## Current scope

| Work | Current route |
|---|---|
| A supported prose or framed brief for one module | `build` derives and confirms a contract, then runs the local writer and checks. |
| A seated, confirmed contract | `line` runs construction, inquiry, repair and optional taste. |
| Behavior across calls to a supplied Python class | `build --interface` preserves declarations and given histories. Supported prose can open a public question before the writer. Checked outcomes can constrain the next request or justify a compiler trial. |
| A bounded command with two or three module owners | `project --from-brief` checks the composed public interface and supports checkpoint restore and optional Git placement. |
| Reuse of concrete distinctions across declared units | `learn` revalidates scoped constraints and chooses bounded questions. |

Supported vocabularies, public observer actions, inference and search bounds
define the scope of a run. A reader refusal, an open question, a failed
candidate and a delivery fault each have their own output. The two
[reach goals](docs/ARCHITECTURE.md#reach-goals) are corpus-driven acquisition
of new problem-solving strategies and coordinated revision of larger
module-by-module projects. [Evidence index](docs/BUILD_HISTORY.md#evidence-index) · [Matched delivery evidence](experiments/contract-variation-20261130/README.md#the-51)

## Run it

Install Git and [uv](https://docs.astral.sh/uv/). Run [Ollama](https://ollama.com)
and check out Detective and Wesker alongside Uroboros as `../Detective` and
`../Wesker`. From the Uroboros checkout:

```sh
uv sync
ollama pull qwen3.5:4b
run_dir=$(mktemp -d)
uv run uroboros --model qwen3.5-4b build examples/packing.brief.json --out "$run_dir/build"
```

Read `build.json` and follow its selected source or hand-back. For free text,
supply a module path. For a supplied class, add `--interface` and optionally
`--starter`. Start with `receiver_contract.json` and `build.json`. Follow
`receiver_roles.json` for source questions and `receiver_coverage.json` for
coverage when the run records them. Use `--derive-receiver-semantics` when
explicitly requesting a proposed relational frame and its independent review.

```sh
uv run uroboros --model qwen3.5-4b build brief.txt --path module.py --out "$run_dir/prose"
uv run uroboros --model qwen3.5-4b build class-brief.txt --path module.py \
  --interface module.py --out "$run_dir/class"
```

The [coding runbook](docs/CODING.md) covers authoring and inspecting contracts,
project options, checkpoint restore, admission, stress campaigns and what to
do with each result. [Agent and operator instructions](AGENTS.md) describe how
someone can run the line on behalf of a person using ordinary prose. The
legacy input-only tool is available separately as
[`uroboros-crawl`](docs/LEGACY_CRAWLER.md).

*MIT — Rohan Vinaik.*
