# Friction replay evidence

This package records deterministic mechanism checks before the matched live transfer campaign. No model generated any replay result.

| Evidence | Record |
|---|---|
| Original recorded replies, contexts and hashes | [corpus.json](corpus.json) |
| Reproduction instrument | [replay.py](replay.py) |
| Final baseline export replay on fixed engines | [baseline-final.json](baseline-final.json) |
| Final revised exact-export replay on fixed engines | [revised-final.json](revised-final.json) |
| Computed per-record transitions | [summary.json](summary.json) |
| Final actual historical private-binding checks | [provenance-final.json](provenance-final.json) |
| Native decoding verification | [native-verification.json](native-verification.json) |
| Native source pins, probes, inputs, results and historical failures | [native-evidence.tar.gz](native-evidence.tar.gz) |
| Fixed engine export identities and archive hashes | [engine-export.json](engine-export.json) |
| Gate and engine archive inventory, hashes and native recheck | [evidence.json](evidence.json) |
| Gate receipts/logs, dependency archives and preparation instruments | [gate-and-engine-evidence.tar.gz](gate-and-engine-evidence.tar.gz) |

The final replay pair uses the same fixed Detective `54bfc22b4672ecef10004f7b53d7a63b270f445e` and Wesker `40756f4a83a413fbba2f7c462107c489c8b27d3f` exports measured by gate 28. The baseline is the stage-19 export; the revised source is the stage-28 export corresponding to Uroboros `24a35b80d347a116727351d63b3a63bc44ce3012`. Both receipts record stable implementation and engine inventories and zero model calls. The engine-export receipt binds the dependency archives to the gate's source inventory, including manifests and locks; the replay receipts additionally record the resolved engine paths and package-source hashes.

The inventory covers 20 live execute episodes and three unobserved retained-rule checks from the three campaign roots declared by the instrument. One explicitly scripted replay is excluded. Repeated live episodes remain separate occurrences; the 14 historically unobserved inquiry episodes contain ten unique source strings.

Against the committed baseline, three refused inquiry episodes become returned observations and three retained-rule checks become observations. Nine baseline observations remain observations. Seven requests are excluded: five definitions without concrete calls and two filenames. One f-string (`JoinedStr`) refusal remains. An exclusion is not a rescued implementation or a behavioral contradiction. No algorithm, missing invocation or answer was supplied by the replay.

The separate provenance receipt runs the original failed compiler candidate at its three retained points through the production binding bridge. All three produce actual `TypeError` observations contradicted by the unchanged return obligation. This establishes restored observability of those checks, not live candidate improvement or admission.

Native validation covers 836 finite cases through the installed converter and character-level grammar parser: zero mismatches and warnings. Its source pins identify the Ollama-vendored converter and byte-equal installed library sources. It does not measure live server routing, tokenizer behavior or model competence. The archive includes the initially failing wire-escape, exclusion, recursion and repetition cases; those failures are not successful measurements.

Earlier `baseline.json`, `baseline-rechecked.json`, `baseline-bound.json`, `revised-working.json`, `revised-exact.json`, `revised-bound.json`, `provenance-replay.json` and `summary-prior.json` remain historical receipts. The final pair supplies the input hashes in `summary.json`; earlier measurements are not relabeled as final. Campaign clearance separately binds the passed production export, fixed dependency archives and replay/native artifact hashes under the [transfer measurement policy](../transfer-20261113/PLAN.md#fixed-conditions-and-evidence).
