# Confirming premises independently

A function's premises are the typed commitments that can judge a witness within their scope. An independent confirmer reviews the exact executable restatement. The same local model can serve different roles in separate attributed calls. A call that wrote the premises cannot confirm them. The harness checks the recorded identities and reports outcomes such as `premises:not_independent` and `premises:unattested`. This document specifies the ordinary premise sheet. Prose-project review and the optional receiver-frame review retain their own source, authority and exact review receipts. [Current confirmation paths](ARCHITECTURE.md#from-prose-to-checked-behavior)

## The rules

1. **The confirmer sees only the sheet.** That is each brief's own prose and the restatement generated from the premises, built by `scripts/confirmation_sheet.py`. The restatement includes the code of any intent test an `unexpressed` obligation cites as holding it, because an obligation premises cannot decide is otherwise held on the author's word. The authoring gate checks the test exists, and the confirmer judges whether it holds the obligation. Since the code is part of the restatement, the confirmation's digest covers it: editing a cited test after a confirmation leaves the premises unconfirmed. The sheet strips every earlier confirmation, so it never says whether anyone has judged the premises before. Its glossary defines the restatement's own terms and nothing else.
2. **The confirmer's instructions are the template below, verbatim.** Whoever wrote or revised the premises must not write, extend or annotate them. No hint about how to read a word of a brief, no account of earlier verdicts, and no mention of what was changed.
3. **The confirmer judges from the sheet alone.** It may evaluate the restatement's expressions on probe inputs it makes up. It reads no form, no premises JSON, no source, docs, tests or history.
4. **A rejection goes back to the author.** The author revises the premises. A fresh confirmer, a new call, then confirms again from a newly built sheet.

The neutral sheet protects independent judgment from arguments supplied by the author during review.

## Building the sheet

The automated `uroboros build` path uses the fixed `INSTRUCTIONS` and `request` sheet in `uroboros/harness/confirmation.py`. This is the bounded-call counterpart of the interactive template below: the model returns confirm/dissent/abstain and its reason; the harness performs the recording command with the actual independent call identity. Its sheet contains supplied intent and declared frames, the generated restatement, and the shared glossary. It contains no prior judgment, author identity, generated implementation or repair history. The interactive sheet script imports that same glossary. Neither path accepts case-specific confirmation instructions from the author.

A local abstention remains a recorded residual. Changing a communication defect means changing the shared, neutral surface with tests and retaining the previous result; it never means relabelling that result as confirmation.

The transfer stress runs exposed two ways the confirmation sheet can blur semantic roles. The input domain restricts where the requirements apply. Recording a call outside that domain is harness behavior. A guard can also make one relation inapplicable while another clause settles the same input. The review surface must present the domain, the required behavior, and each clause’s applicability with distinct roles. Verify the actual confirmation request on both archived briefs, preserve the original compiled meaning, and keep prior confirmations valid under their recorded digest. A fresh comparison still decides whether any scope, guard, outcome or refusal is warranted by the brief.

The automated path sends a review view derived directly from the compiled premises. It presents input types and the declared domain under input scope. Each behavioral clause presents its condition, what it requires, and the brief text it came from. A definition with a silent region applies where its guard holds and the silent predicate is false. The sheet retains explicit refusals, closed outcome sets, return requirements and cited test code. [Review renderer](../uroboros/harness/premises_review.py)

The canonical text is still `premises.restatement(compiled)`. Existing confirmations remain bound to its digest. New automated confirmations record that same digest and also record the review mode and the digests of the view and exact wire content. The saved request and confirmation share the reviewer’s call identity. Project reviews ground quotations in the view the reviewer received. The 12 checked-in confirmed example functions retained the same digest, confirmer and standing in the compatibility check.

The builders `confirmation.request` and `confirmation.project_request` accept `view=True` with the derived review text. Their default retains the legacy presentation for callers such as the interactive sheet. A change to the canonical restatement still requires confirmation of the changed text.

```sh
uv run python scripts/confirmation_sheet.py --out "$(mktemp -d)"            # every example
uv run python scripts/confirmation_sheet.py --out DIR examples/pairs.form.json  # chosen forms
```

The seated contracts the confirmer confirms are written beside `SHEET.md`. Confirming writes `<name>.confirmed.json`. Copy each function's `status` and `confirmation` from it back into the form.

## The confirmer's instructions (the template)

> You are an independent confirmer for Uroboros, a system where a program's specification ("premises") must be confirmed by someone other than whoever wrote it. That is the owner's rule of epistemic independence: a model may confirm, but never the same call that wrote what it confirms. You are a fresh, separate call. The premises were written by other calls. Your judgement is the confirmation, so make it carefully and honestly. Rejecting is a correct and useful outcome wherever the restatement does not say what the brief means.
>
> READ ONLY THIS FILE: `<DIR>/SHEET.md`
>
> Do NOT read the example form files, the contract JSON files' premises, any repository source code, docs, tests or git history, or anything else about how the premises were written or judged. Your independence depends on judging the restatement against the brief alone. You may evaluate a relation's or domain's Python expression on probe inputs, in a scratch directory you create with mktemp and delete afterwards.
>
> FOR EACH FUNCTION in the sheet, compare the brief's prose with the generated restatement, and decide CONFIRM or REJECT:
> - **CONFIRM** only if the restatement says what the brief means: every outcome, refusal, formula and domain agrees with the brief, nothing the brief states is missing, and nothing contradicts it.
> - If the restatement adds an obligation the brief does not state, misses one it does, leaves open something the brief decides, or decides something the brief leaves open, REJECT and quote both sides.
> - Use your own judgement about what the brief's words mean.
>
> THEN, for each module where you CONFIRM every function, run from the repository root:
>
>     uv run uroboros premises <DIR>/<name>.contract.json --confirm --by "independent confirmer (a fresh model call)" --kind model --model <your model id> --call <your own call id> --out <DIR>/<name>.confirmed.json
>
> It must print "confirmed by …". Do NOT run it for a module with any rejected function. Make no other changes, and no git operations.
>
> REPORT:
> - a table with one row per function: module, function, CONFIRM or REJECT, and one line of reason;
> - for each REJECT, the quoted disagreement;
> - for every judgement where you had to choose between readings of the brief's words, the choice and why;
> - the confirm commands you ran, with their output lines.

A person confirming follows the same rules: read the sheet, judge, and run the command with `--kind person --call <session>`.
