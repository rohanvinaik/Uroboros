# Evidence index

| Item | Record |
|---|---|
| Frozen instrument and preparation | [PLAN.md](PLAN.md), [manifest.json](manifest.json), [verification.json](verification.json) |
| Immutable instrument inventory | [archival-manifest.json](archival-manifest.json) |
| Added evidence inventory and checks | [evidence-manifest.json](evidence-manifest.json), [evidence-verification.json](evidence-verification.json) |
| Compiler-name gate, `6b1e54c` | [receipt](gates/16-public-design-locals-r2/receipt.json) |
| Inquiry first gate: two stale wire-version assertions | [failed receipt](gates/17-executable-inquiry/receipt.json) |
| Inquiry corrected gate, `38ac336` | [receipt](gates/17-executable-inquiry-r2/receipt.json) |
| Bounded ValueError gate and live source, `83ed6c9` | [receipt](gates/18-bounded-value-error/receipt.json) |
| Closed zero-call preflights | [01 archive manifest](evidence/local4b-inquiry-progress-01/manifest.json), [02 archive manifest](evidence/local4b-inquiry-progress-02/manifest.json) |
| Closed live campaign, completed both arms | [primary receipt](primary/local4b-inquiry-progress-03/progress.json), [archive manifest](evidence/local4b-inquiry-progress-03/manifest.json) |
| Split: unresolved; no acceptance | [result](primary/local4b-inquiry-progress-03/00-split_escaped-inquiry-2/result.json) |
| RLE: checked admission, 1,601 independent cases passed | [result](primary/local4b-inquiry-progress-03/01-run_length_encode-inquiry-2/result.json) |
| Delivered RLE source and qualifications | [source](evidence/local4b-inquiry-progress-03/selected/01-run_length_encode-inquiry-2/module.py.txt), [admission](evidence/local4b-inquiry-progress-03/selected/01-run_length_encode-inquiry-2/admission.json), [certificate](evidence/local4b-inquiry-progress-03/selected/01-run_length_encode-inquiry-2/certificate.json), [acceptance](evidence/local4b-inquiry-progress-03/selected/01-run_length_encode-inquiry-2/acceptance.json) |
| Historical failed-candidate replay | [script](regression/replay_retained_rle.py), [receipt](regression/receipt.json) |
| Primary-record consumption trace | [live trace](regression/live03-trace.json) |

The completed campaign used the same confirmed briefs, three-rule RLE seed and frozen options. It reported no within-run drift. Split used four calls and 6,927 output tokens; RLE used four calls and 1,691 output tokens. Source changes across campaigns were declared, so this is not a same-source ablation.

RLE explicitly revised its first hypothesis after an annotation refusal, obtained a returned observation, translated its body, and checked all three retained points against destination premises. The final ledger contains six rules, but no alternative was eliminated in this live run. Split changed its source after the same annotation feedback and then hit the separate f-string restriction. No identical experiment was repeated in either arm; exact-repeat suppression is tested separately.

RLE admission retains seven candidate-equivalent survivors and two crash-only distinctions. Taste measured an AMBIGUOUS seam; the local model chose `leave`, and no rewrite or improvement was measured. Hypotheses remain proposed; a successful concrete check does not establish every claim in the model's prose.

The historical replay changes only compiler-owned AST bindings and preserves original authority/bytes. Three private-name refusals become actual TypeErrors contradicted by destination premises. That tests restored learning observability separately from live generation.

The source-contract Detective record in `detective/` is qualified: 12 pinned and two unproven candidate equivalents. Its earlier stale run is retained as invalid evidence. Whole-harness ty exits in the gate receipts are advisory failures, not type-clean claims. The documentation/evidence commit receives its own exact-export gate at landing; its receipt is external to that same commit to avoid a self-referential commit hash.
