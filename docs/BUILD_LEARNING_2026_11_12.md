# Stage 17: reusable learning integration

> Historical engineering packet. Scope and outcomes refer to the recorded revision.
> For today's behavior, see the [current architecture](ARCHITECTURE.md).

This packet covers [LEARNING_LAYER.md](LEARNING_LAYER.md), planned before implementation, and extends the [autonomous-build packet](BUILD_2026_11_12.md). The owner's request was:

> Continue. Implement the learning layer: retain resolved distinctions as reusable constraints, propagate them across the project, and use them to choose useful next questions. Keep the theory and design docs updated.

The instrument is the SSL/Socratic design thesis; the specimen is the production learning path. The owner subsequently reaffirmed that the small model should make autonomous decisions. That correction governs this pass: independent local calls remain allowed, and no human approval gate was added.

## Production path

`learning.retain` validates and rejudges a resolved record, retaining its source contract, typed argument frame and literal point. `learning.check` observes each new candidate at applicable points, then asks the destination's current confirmed premises. An unrelated specification never inherits the source's intended value. Historical judgments supply provenance, not authority for a fresh exclusion. Unknown, outside-domain, unavailable and conflicting results remove nothing.

`learning_questions.plan` measures a bounded family of whole replies and ranks input points by how many live candidate pairs they separate. It recomputes after answers and preserves correlated choices. Open AST families remain unenumerated; their actual fills still receive applicable checks. `learning_questions.project` shares a ledger across declared units and revisits earlier units after later learning. Scheduling is deterministic by unit/function, under one project question budget.

`uroboros learn` consumes an explicit manifest and writes `learning.json` plus `project.json`. `line` and `build` accept that ledger, persist new resolutions, narrow the actual writer schema and check each returned fill. `learning_inquiry.harvest` also retains completed experiments whose final literal target call can be localized and judged. A failed earlier assertion is not misattributed to that target call.

The writer receives bounded guidance rather than the full ledger. Inspection of the live request exposed duplicate learning guidance under both `repair` and the top-level payload. The final integration sends it once, retaining other repair evidence and the complete artifact record. Raw and rendered-prompt paths, including the larger retry, are covered by the integration checks.

## Public-entry evidence

Artifacts are in `.detective/learning-campaign/` and are local, ignored run evidence. Their source manifests distinguish the live-run tree from the later final verification tree.

| Observation | Artifact and scope |
|---|---|
| One question reduced two three-choice helper families to one candidate each | `project-final/project.json`: the selected `bottles(1)` separated three pairs, versus two at `bottles(0)`. The second module asked zero new questions; its two new wrong bodies were excluded by destination revalidation. |
| Open caller families remained explicit residuals | The same project receipt reports `learning_open_ast` and a 100-to-32 point bound. Its exit 1 is unresolved planning scope, not a failed correctness judgment. |
| Restored constraints reached the live writer | `live/round_00/calls.jsonl`: Qwen3.5 4B received only `x` in the helper's reply enum, returned `x`, and its actual behavior received a fresh entailed judgment. |
| The real line completed without repair | `live/line.json`: sandboxed, both functions complete with no recorded survivor residuals, admission `checked`. No target repository was supplied, so this is not a placement or commit claim. |
| Independent code checks passed | `acceptance.json`: 3,350 cases, including large integers, under the sandbox. `accept.py` checks the final project artifacts, actual writer schema, admission receipt and emitted module. |
| Taste ran and retained the baseline | Both live regions were SILENT and the pass returned unchanged. This does not measure either benefit or absence of benefit from taste awareness. |

The command was:

```sh
uv run --no-sync uroboros --model qwen3.5-4b line \
  .detective/learning-campaign/b.json --out .detective/learning-campaign/live \
  --learning-memory .detective/learning-campaign/project-final/learning.json \
  --learning-budget 0 --inquiry-budget 2 --taste
```

`live-receipt.json` records exit 0 and unchanged Uroboros Python sources during that run. This is the packing brief with deliberately different finite alternatives, not a fresh-brief capability campaign or a controlled estimate of learning's benefit. The final compatibility, answer-identity and prompt-duplication fixes postdate that run and are checked in the aggregate gate.

## Verification and dispositions

The final computed receipt is `.detective/learning-campaign/final-verification.json`; its logs and before/after manifests are beside it. It records required Ruff checks over changed authored Python, type checks over the new modules, `git diff --check`, and `scripts/ci_local.sh` (ordinary suite, installed entry points, real-engine scenarios). Broader type diagnostics in existing integration modules remain separately advisory. Read that receipt for the outcome on its exact recorded tree; this prose does not substitute for it. Another agent owns README only, and the manifest explicitly records any concurrent README change separately from verification-input changes.

The earlier full gate in `gate.log` failed one legacy CLI compatibility assertion because default learning kwargs were passed to an old caller. The corrected command omits those kwargs when no learning option is supplied. An answer scenario's positive fixture was also updated to record an explicit test-model confirmer.

Detective measured `learning_inquiry._target_call` as COMPLETE **modulo six unproven-equivalent survivors and ten crash-only value gaps**: 44/50 killed, 34/50 value-pinned, policy `9.261d14e34119`. Its ten generated tests and qualified certificate are retained. The full report is `converge__target_call.txt`; the malformed-source environmental measurement refusal is preserved. This is not a mutation-completeness claim for the entire learning layer.

The answers-file correction returns `premises:unattested` when no confirmer identity was recorded, rather than inventing a person. Explicit person and independent-model identities still work; the same writing call cannot confirm itself. Installed-command evidence is in `.detective/answer-confirmer-fixed-logh1wey/summary.json`. Autonomous equivalence judgments remain enabled. The separate audit found that Detective displays manual equivalence flags as proven without storing actor/call or proof-object fields; this pass neither changes that representation nor converts a model judgment into an independently checked proof claim.

## Remaining scope

The shared authored-contract gate still uses the legacy rule reader, including its refusal and relation-only skips. [SEMANTICS.md](SEMANTICS.md#how-a-reading-is-checked) records reproduced bypasses and the remaining semantic-platform integration. That boundary is independent of the learning implementation.

The next capability measurement needs fresh briefs, live hypothesis revisions, adaptive follow-up questions, transfer across distinct problems, and a controlled prompt-format comparison with inquiry/learning exposure fixed or varied explicitly. The present evidence establishes deterministic propagation and live consumption on a bounded example. It does not establish project-scale autonomous competence, taste payoff, universal exact learning, or improved 4B success rates. These are empirical questions about the thesis's instantiation; they do not change its autonomous objective.
