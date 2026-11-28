# Design record: self-directed coding

This record preserves the owner's decisions and their implementation consequences across sessions. It is read with [THESIS.md](THESIS.md), [ARCHITECTURE.md](ARCHITECTURE.md), [AUTONOMOUS_BUILD.md](AUTONOMOUS_BUILD.md) and [PROFESSIONAL_CODING.md](PROFESSIONAL_CODING.md). A plan is not a measurement; current receipts belong in the engineering packet.

## Owner decisions, 2026-11-12

1. **The whole system is the coding intelligence.** The objective is a general idea developed into high-quality, SICP-inspired code through tiny local models and roughly mutant-complete specification. Semantic structure, compiler/runtime feedback, constraints, Detective, Wesker and optional taste do the engineering around bounded model choices.
2. **Python equivalences must be represented explicitly.** `True` and `1` genuinely compare equal in Python, while their typed AST identities differ. The existing symbolic semantic machinery is part of the design; repairs must not bypass it with accidental host-language equality or erase appropriate value equivalence.
3. **TrialLedger and ShortcutForge are implemented antecedents of SSL.** TrialLedger's continuing clinical design loop holds hypothetical designs, explores their consequences and revises them against a retained evidence floor. ShortcutForge demonstrates grammar, typed representation and compilation supporting a small model in a language it did not need to memorize during training.
4. **K'mon illustrates a learning mechanism, not a prescribed curriculum.** The owner clarified: “I just showed that to you as a way that learning can become self-directed without a complete and coherent oracle of external correctness, as a means of instantiating the ‘Socratic learning’ concept.” Do not import its levels, exercise counts or grading fallbacks as Uroboros requirements.
5. **Compilers participate in learning.** The owner added: “you can literally do problem-solving and check your thinking with compilers that can check your work, entirely without a literal teacher.” Inquiry can ask and investigate its own questions. Compiler/runtime observations are independent evidence; an absent complete intent oracle does not prevent useful learning.
6. **Hypothesized implementations remain live objects.** The owner specifically identified TrialLedger's “clinical trial design loop” and its “hypothesized” designs being worked out dynamically. Preserve alternative frames, revision lineage, conditional consequences and open questions. A retry log alone is insufficient.
7. **Document while building.** The owner explicitly required updating the project's design and theory during iteration so that new sessions and post-compaction work preserve these elements. A new implementation decision updates its owning document in the same change.
8. **No intervention does not mean no value.** The owner clarified: “That's not to say we should NOT be implementing them in the workflow, or change anything about the design. It's guidance as to why \"not being used\" is not the same as \"useless\"”. Preserve the optional taste workflow. Distinguish its explicit interventions from the possible influence of tool/design awareness on earlier reasoning; neither is inferred from invocation counts alone.
9. **Resolved distinctions become reusable structure.** The next instruction is: “Continue. Implement the learning layer: retain resolved distinctions as reusable constraints, propagate them across the project, and use them to choose useful next questions. Keep the theory and design docs updated.” [LEARNING_LAYER.md](LEARNING_LAYER.md) freezes the stage before code: behavioral constraints over candidate families, destination revalidation, an explicit project ledger, and questions ranked over live alternatives. This extends the existing inquiry and repair paths; it does not replace them or change taste's optional standing.

10. **Autonomous decisions are part of the design.** The owner corrected a review's framing: “The whole POINT is to have this be entirely autonomous coding--a fully-mechanized assembly line. So the small model SHOULD be assigning some decisions itself. That's kind of the whole point”. This is a design instruction about who acts. Preserve bounded model decisions, including separate-call confirmation and ambiguous repair or taste choices. The same model may occupy several roles through distinct recorded calls. Recording a decision's source does not require human approval. The narrow answers-file correction requires an explicit confirmer identity and stops inventing a person when none was recorded; an independent local model remains an accepted confirmer. The autonomous equivalence-decision path is unchanged.

11. **Use the full professional engineering process.** The owner supplied another agent's feedback and explicitly reaffirmed: “You should also be following the ‘professional coding performance engineering’ document for the engineering discipline and rigor that should be used”. The source process governs setup, code shape, producer/consumer tracing, baseline evidence, obligations, one-cause changes, behavior verification, resource accounting and durable packets. The review is evidence to check, not a replacement authority for the owner's design. [The completion pass](ARCHITECTURE.md#completion-pass-measurement-and-autonomous-redesign) records the resulting plan and its observing boundaries. Existing agents' edits are preserved for review; a clean working tree alone does not authorize reverting them.

12. **Detective owns measured decomposition costs.** On the gap between its existing γ-seam proxy and measured composition pricing, the owner instructed: “Throw that gap in as something to be fixed in Detective, I'll handle it. A GH issue”. [Detective #147](https://github.com/rohanvinaik/Detective/issues/147) records the source evidence and acceptance criteria. This pass does not edit Detective to implement it; Uroboros retains responsibility for consuming the future typed result without relabeling current proxies.

### Claim ledger for the taste clarification

The supplied explanation was: “Yeah, I imagine that the taste elements won't bite for these toy projects. And in fact, if they're simply *brought up* to the model as things to look for, they might not actually need to be used. Simply the existence of the tools would probably serve as a form of context engineering to guide the models to prioritize those elements of tasteful code design in how they engage in problem-solving and overall coding design”. The design thesis is the instrument; model attempts under controlled exposure to taste guidance are the specimen. The subsequent clarification above preserves the workflow rather than requesting a new mechanism.

| Claim | Kind and scope | Falsifier and test | Standing |
|---|---|---|---|
| Awareness of taste criteria/tools can improve initial design without requiring a corrective intervention | Empirical conjecture about bounded model reasoning, not a theorem of SSL | Matched tasks with the same tool workflow and varied guidance; compare initial design, per-lens findings and intervention outcomes. No detectable design difference would fail to support the proposed effect on that workload | Unmeasured; a SILENT plan alone cannot decide it |

## Consequences for the build contract

Inquiry selects bounded compiler, runtime or reasoning operations; retains exact observations separately from proposed hypotheses; feeds those records into subsequent investigation and generation; and reuses only compatible evidence. The execute operation supports self-contained algorithm experiments and assertions, not just literal arithmetic. A tentative hypothesis need not be universally proved to guide investigation. A correctness certificate still requires its applicable verification route.

Hypotheses carry an identity, parent revision, source/structure, basis, standing and checks. A check is attached to its actual hypothetical frame. Conditional compatibility is not unconditional adoption. Unknown, conflicting, unsupported and invalid measurements remain distinct. Changed intent or dependency state reopens affected reasoning; it does not erase historical observations.

Repair retains substantive causal evidence across repeated replies, uses typed whole-reply identity, and can restore matching evidence in a fresh run. Finite multi-cell choices retain correlations when exclusions propagate. Open AST spaces are not falsely described as enumerated.

Taste remains optional for a particular operation, as the owner specified. It guides form and decomposition through independent lenses. Accepted rewrites require preservation, renewed certification and admission; unsuccessful experiments retain the valid baseline.

## Implementation status at this checkpoint

This table records the November 12 integration. Later evidence for each kind of repair and transfer is indexed in [the thesis](THESIS.md#what-the-runs-establish). The [integration packet](BUILD_2026_11_12.md) and its final verification receipt distinguish the completed stage from the wider competence thesis:

| Element | State and next observing boundary |
|---|---|
| Reusable distinctions, project propagation and residual-directed questions | Implemented in the public project, writer and repair paths; [stage-17 packet](BUILD_LEARNING_2026_11_12.md) records deterministic transfer, live consumption, qualifications and the final verification receipt |
| Typed repair identity, substantive memory, cross-run restoration, finite-choice correlations | Implemented in production paths; focused tests pass; exact-tree verification is recorded in the packet's final receipt |
| Deterministic authoring and independent local confirmation through `uroboros build` | Implemented with the shared neutral glossary. The initial 4B confirmation abstention is retained; the neutral-sheet packing run passed. The free-text offset run refused duplicate function names |
| Compiler and expression inquiry | Implemented and wired between repair and generation; real compiler/runtime tests pass |
| Bounded program experiments and explicit hypothetical revision frames | Implemented as `uroboros.inquiry/2`; 99 component tests and actual compiler-to-writer integration checks pass. The live feedback campaign executed a proposed experiment, reused its exact fact and repaired the code. This packet measured reuse of an exact fact. A later RLE run revised its experiment and delivered the translated body. [Inquiry archive](../experiments/inquiry-progress-20261113/README.md) |
| Optional taste pass | Implemented and wired after admission; scripted orchestration and real target-gate checks pass; live benefit unmeasured |
| Premise before-state isolation | Fixed across witness, reference, nested-call and teaching paths; fresh snapshots preserve internal aliases and SILENT. Isolation and reference suites pass; the packet records the full gate |
| Detective checks of new decisions | `rejected_candidates` measured COMPLETE 11/11, with a crash-only qualification; `candidate_key` and `constraints.narrow` met named engine measurement refusals. The packet must preserve those refusals |
| General project-scale coding competence | Not established by these component checks; requires the live acceptance campaign and explicit residual accounting |

Do not convert a previous green run, a historical COMPLETE result or a scripted model into a current capability claim. Read the final receipt before treating this integrated stage as verified on the current source tree.

## Semantic operators and stress collection, 2026-11-28

The current stage records how SICP's primitives, means of combination and abstraction make the
language of intent executable. Checked consequences determine which commitments can travel to
the next choice. An observation names the candidate and basis it concerns. The effect of a
retained distinction on a future task needs fresh destination evidence.

The owner will rerun eleven stress cases on this design. The corpus must preserve the problem-solving
trajectory, including open or unavailable observations, lawful alternatives, selection and rollback,
and the exact evidence passed to a later decision. Keep the independent grade outside generation.
The future structural learner follows a larger corpus and remains the owner's design work.
[Operator universe and build](SEMANTIC_OPERATORS.md) · [Collection procedure](LEARNING_LAYER.md#collect-the-sicp-centered-corpus) · [Reach goals](ARCHITECTURE.md#reach-goals)
