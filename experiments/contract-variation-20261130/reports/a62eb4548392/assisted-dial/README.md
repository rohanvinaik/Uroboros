# Fresh matched authored-contract control

Both stock CLI invocations ran on `a62eb45483921d5ca7aac71a393256ea4e2bf8bf` with the same interface, starter and confirmed semantic frame apart from which phase the return referred to. They executed the same first semantic history, calling `mark()` and then `advance(-3)` from an initial reading of 4. The authored contract changed the checked expectation from 4 to 1. The original source returned 0 under both.

Both model calls produced identical first replies. In the previous-value arm, the compiler observed the wrong phase in the rejected reply and synthesized a new `advance` body that captured the reading before mutation. Its trial restored the required outward result and preserved the update. In the updated-value arm, the same writer reply already matched the required phase and was selected with zero compiler trials. Both selected sources passed all 24 separate independent checks.

[Measured artifact index](manifest.json) · [Previous-value native decision](before/run/phase_trial_01/decision.json) · [Independent observations](independent-observations.json)

Each arm's `inputs/` contains its exact runnable `brief.json`. From an installed checkout of the measured revision, run `uroboros --model qwen3.5-4b build PATH_TO_BRIEF --interface-attempts 2 --out FRESH_RUN` to make a new live observation. For an offline check of the extracted bytes and independent histories, run `python -B verify.py` here. This is an assisted control with authored authority. The evidence for ordinary prose grounding is in the separate stock comparison.
