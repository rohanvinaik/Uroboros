# Uroboros

**Describe what a program must do. A system running on your own machine reads the brief, a model small enough to fit on a phone writes the code, and it comes back mutant-complete: every behaviour pinned by a test that fails the moment that behaviour changes.**

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/rohanvinaik/Uroboros?style=flat-square&amp;color=5b6abf" alt="License: MIT"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.12%2B-3776ab?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.12+"></a>
</p>

`Mutant-complete · 4B local model · The whole system is the intelligence`

Mutant-complete specification is a standard almost no code is held to. It means the test suite tells the code apart from every non-equivalent mutant [Wesker](https://github.com/rohanvinaik/Wesker) can make of it. Flip an operator, move a boundary, swap two arguments or delete a statement, and some test goes red. That is stricter than any coverage gate, and stricter than MC/DC, the bar aviation software is certified against. No sane engineer spends that effort on a billing helper, and almost no team asks them to.

Uroboros makes it the default, and it does the engineering itself:
- **Your brief becomes a contract.** It is read into typed premises: what each function must return, refuse and preserve. The contract adds the signatures, the dependency order, tests of what each function must do and must never do, and typed holes where the implementation goes.
- **A 4B local model fills the holes**, and [Detective](https://github.com/rohanvinaik/Detective) and Wesker take the result apart, until nothing survives that shouldn't.
- **What comes out** is ordinary Python, an ordinary pytest suite and a certificate stating exactly what that suite rules out.

Coding stops being an idiomatic art and becomes an assembly line, running on hardware you own.

---

## Six bytes where there should be zero

The brief was a paragraph about image buffers. Each row occupies the smallest multiple of the requested alignment that can hold it. A nine-byte row aligned to eight occupies sixteen, and an empty row occupies zero. The arithmetic has to hold for byte counts too large for a float to represent exactly.

That paragraph became a checked contract: two signatures, the dependency between them, intent tests of both signs, and three typed holes, the expressions where the arithmetic goes. Everything after that ran locally, on Qwen3.5 4B.

The first answer was wrong:

```python
# aligned_bytes(row_bytes, alignment), first fill
return -1 % alignment + row_bytes
```

It is a well-formed expression, and it even gets the brief's own example right: nine bytes at alignment eight comes out to sixteen. It also allocated six bytes for an empty row. The intent test for the zero-byte row went red, and Detective named it. The harness reopened that one hole and handed the model its rejected code along with the evidence against it. The model's next answer was:

```python
# the same hole, reissued with the evidence against the first answer
return -row_bytes % alignment + row_bytes
```

Then Detective ran over both functions and wrote a distinguishing test for each surviving mutant. The finished suites killed **14 of 14** alignment mutants and **15 of 15** buffer-size mutants. The target repository's own gate passed, and Uroboros committed the code and its certificates. An acceptance check written separately from the contract, and never shown to the cycle, then passed **8,406 of 8,406** cases.

The first time this ran, the model repeated its rejected answer and the run stopped. That failure is why a retry now carries the rejected code and the evidence against it. On a full rerun from the same contract, the model fixed the arithmetic in one attempt.

---

## The whole system is the intelligence

The usual way to make a model's code trustworthy is a bigger model. Uroboros puts the intelligence in the arrangement instead:
- semantic representation of the brief;
- the constraints the contract fixes;
- the compiler and the runtime;
- the evidence each attempt leaves behind;
- mutation analysis, and design judgment;
- a bounded model.

The model is one component. The specification and the accumulated knowledge live outside it, so the guarantee does not depend on how capable it is. That is why 4B is enough.

**The brief is read deterministically.** [GSE for code](docs/SEMANTICS.md), the owner's geometric semantic encoding re-instantiated for programs, reads a brief's sentences into premises. Case splits, formulas, refusals and properties each stay tied to the sentence they translate. A reading that would have to guess is refused by span, never invented.

**The contract fixes whatever intent already settles**: signatures, control flow and dependencies. It leaves typed holes for the rest. Here is everything the billing example leaves open in `excess_units`:

```json
"code":   [{"_type": "Return", "value": {"$slot": "result"}}],
"holes":  {"result": "expr"},
"syntax": {"expr": ["Name", "Constant", "BinOp", "Compare", "IfExp", "Call"],
           "operator": ["Sub"], "cmpop": ["Gt", "GtE", "Lt", "LtE"]}
```

The model writes one expression. It may subtract, compare, branch and call, and nothing else. It may name only what is in scope at that hole: the parameters, the locals bound before it, the functions it may call. Each hole compiles to a schema that is enforced while the model is still generating. It cannot produce malformed syntax, a statement where an expression belongs, an operator the contract left out, or a name that does not exist. Loops come from a catalogue of archetypes, so control flow is chosen from a finite set. The harness checks the returned syntax tree again before rendering a line of Python.

**Every witness is decided exactly.** What the code should have done at each input Detective pins is decided by entailment over the premises' rules and by evaluating their formulas in a sandbox. A wrong value comes back with the right one and the premise that says so. On the benchmark's eleven seeded bugs, the deciders caught all eleven with no false alarms.

**The model makes real decisions, and no call judges its own work.**
- **What it decides.** Local model calls frame briefs, fill holes, supply values Detective asks for, and judge whether a hand-back is a code problem or a contract problem. They also decide whether a survivor Detective's search could not separate is equivalent, and answer design questions.
- **The independence rule.** The rule is epistemic, not biological: a model may confirm or judge, but never in the same call, with the same model, that wrote what it is judging. Premises are confirmed by an independent call, or by you, from a plain-words restatement generated from the premises themselves. The harness enforces it from the identities it records.

| Who | Holds |
|---|---|
| **You** | What the program should do, and which failures it must expose. You can confirm premises and answer questions yourself whenever you want to |
| **GSE for code** | The deterministic reading of the brief into premises |
| **Local model calls** | Framing, filling holes, witness values, hand-back and equivalence judgments, design answers, and independent confirmation, each by a call other than the one that wrote what it judges |
| **The compiler and runtime** | Observations independent of every model: what compiles, what runs, what an experiment returns |
| **The harness** | Validating and rendering syntax trees, bounding repair, retaining evidence, following Detective's typed decisions, and placing code in Git |
| **Wesker** | The mutation regime |
| **Detective** | The measurement, the tests, the verdict and the next move |

---

## Wesker, without his hand

Wesker is the intelligence that decides what *correct* means, by breaking things. Every mutant asks one question: could the code do this instead? The specification is whatever survives all of them. Detective is how those questions get answered. It derives the input that separates the code from each mutant, writes the test, confirms the test kills the mutant it was written for, and names what it cannot know.

On its own, Detective is a command you drive one function at a time, and someone still has to write the function first. Uroboros is the version that runs without anyone's hand. Release it once with a brief and it feeds on its own output:

1. The local model fills each open hole, in dependency order.
2. Wesker generates the mutants of what it wrote.
3. Detective measures them, writes a test for every survivor it can distinguish, and records the ones it can't.
4. Detective names the next move. Wrong code reopens its hole, and the rejected implementation goes back to the model with the reason it failed. A contradiction in the contract goes back to the contract.
5. The new code goes back to step 2.

Each round's evidence becomes part of the next round's context. Nobody steers. The cycle ends when nothing survives that shouldn't, or with a question the premises leave open, typed, with its evidence attached.

The first Uroboros ran the same cycle in the other direction. Point it at existing Python and it pins every function, splitting tangled ones only where Detective proves behaviour is preserved. It still ships as `uroboros-crawl` ([docs](docs/LEGACY_CRAWLER.md)).

---

## Learning without a teacher who knows every answer

Learning does not need an oracle that already knows the answer. A difficulty can produce a smaller question, and the compiler can answer it. The full account is the thesis, [coding as grounded, self-directed inquiry](docs/THESIS.md), an application of the owner's Semantic Specification Learning. [The design record](docs/DESIGN_RECORD.md) keeps the owner's decisions across sessions.
- **Inquiry.** When a fill fails, the model can propose a bounded experiment: compile this, run that on this input. The compiler and runtime perform it. The model proposes and interprets; it never manufactures the result.
- **Hypotheses stay live.** A candidate implementation is held as a hypothesis with its own identity, scope and checks, the way TrialLedger's clinical design loop holds hypothetical designs and works out their consequences. Passing a check means compatible with that check, never adopted wholesale.
- **Evidence persists.** Repair memory carries the causal evidence of every failed attempt forward, within a run and into later runs whose basis matches.
- **Distinctions propagate.** A resolved distinction becomes a constraint on every candidate at that input. `uroboros learn` carries retained distinctions across a declared project and chooses the next questions over the alternatives still alive.

Four relations stay separate, because each answers a different question:
- whether two replies are the same candidate;
- Python's own value semantics, where `True == 1`;
- whether two implementations behave the same under the confirmed premises;
- whether one design is preferable to another.

---

## Taste

Mutant-completeness settles behaviour. Taste is the other half of SICP: coherent primitives, explicit means of combination, useful abstractions.
- **The read.** After a function is certified, `--taste` reads it through Detective's independent lenses, such as complexity, cohesion, interface width, purity and seams.
- **The rewrite.** Where they agree that the form can improve, the model gets a guided rewrite. It lands only if Detective proves the behaviour preserved, the function certifies again, and the form measurably improves. Otherwise the certified version stands.
- **The criteria.** They are part of the context the model reasons with, not only a filter applied afterwards.

---

## What comes back

Every run ends in one distinct state, and each calls for a different response. Within a run, wrong code is reopened and retried automatically, up to `--ceiling` repair rounds per function (default 2).

| Ending | What it means | Your move |
|---|---|---|
| **certified** | Code, intent tests, Detective's tests and a certificate. With `--target`, committed after the repository's own gate passes | Read the receipt |
| **premises to confirm** | The premises are new or edited since they were confirmed. Nothing has been sent to a model | Confirm the restatement: `uroboros premises CONTRACT --confirm --by NAME --kind person --call SESSION` |
| **a question** | Detective pinned an input the premises say nothing about | Answer it with `uroboros answer`. The answer becomes a premise, and the rerun keeps the code |
| **contract question** | The premises contradict each other or the intent tests, or the contract can't express what was meant | The contract is revised, and the cycle reruns from the revision |
| **stopped with evidence** | A repeated failure, unchanged evidence, an abstention, a second machine fault or the ceiling | Read the hand-back. The rejected implementation and its evidence are attached |
| **admission failed** | The code certified, but the target repository's gate refused it | Read the gate's output in the run |

A certificate says exactly what its suite rules out. In the billing example, Qwen3.5 4B wrote the excess-usage and metered-charge expressions. The module passed Git admission, and an independent oracle agreed with it on all **65,536** input combinations. The receipt lists two *candidate-equivalent* mutants in the excess-usage helper beside the kills: survivors for which Detective searched and found no distinguishing input.

---

## What a certificate means

- **It holds what was confirmed, exactly.** The intent tests and the premises are the brief made executable. Every input Detective pins is decided against the premises. Where they are silent, the line asks rather than pinning whatever the model happened to write.
- **Complete within a stated regime.** Every verdict is measured against Wesker's versioned, first-order operator set, and the certificate names it.
- **Distinctions stay distinct.** Assertion kills, crash distinctions, candidate equivalents and named residuals are recorded separately, never folded into one number.
- **Detective's boundaries come with it.** Code that reads the clock, the filesystem or the environment is declined, and the remedy is named.

---

## Where it is going

- **Today.** `uroboros build` takes a brief to admitted code locally: GSE for code reads it, a local call confirms it independently, the line builds it and taste refines it. Contracts the reader cannot yet derive still go through the authored-form path.
- **Next.** The register GSE for code reads widens sentence by sentence, and `learn` carries what one build resolves into the next.
- **The destination.** A person with an idea, and a local system doing the engineering between the idea and the certified project.

The design and its build record are in [ARCHITECTURE.md](docs/ARCHITECTURE.md). The current build contract is [AUTONOMOUS_BUILD.md](docs/AUTONOMOUS_BUILD.md), and the learning layer is [LEARNING_LAYER.md](docs/LEARNING_LAYER.md).

---

## Run it

You need Git, [uv](https://docs.astral.sh/uv/) and a running [Ollama](https://ollama.com) server. Not yet on PyPI. The trilogy builds as one: check out Detective and Wesker beside this repository (`../Detective`, `../Wesker`), then run from the Uroboros checkout.

From a brief:

```bash
uv sync
ollama pull qwen3.5:4b
run_dir=$(mktemp -d)
uv run uroboros --model qwen3.5-4b build examples/packing.brief.json --out "$run_dir/build" --taste
```

`build` reads `examples/packing.brief.json` into a contract, confirms it with an independent local call, runs the line with two bounded inquiry calls per repair, and records every step in the build record.

From an authored contract:

```bash
uv run uroboros seat examples/usage-bill.form.json --out "$run_dir/contract.json"
uv run uroboros check "$run_dir/contract.json"
uv run uroboros premises "$run_dir/contract.json"
uv run uroboros line "$run_dir/contract.json" --out "$run_dir/run"
cat "$run_dir/run/line.json"
```

`check` prints the build order (`total_cents.excess_units`, then `total_cents`). `premises` prints what each function's premises say in plain words; each example's are confirmed already, by an independent model call recorded in its form. `line` runs the whole cycle and prints its outcome. Start from `line.json` and follow it to the implementation, the tests and the certificate, or to the hand-back.

| Command | Writes | Does |
|---|---|---|
| `uroboros build BRIEF --out RUN` | build and run | Reads a framed JSON brief into a contract, confirms it locally and runs the line; `--path MODULE.py` for a text brief, `--taste` for the design pass |
| `uroboros learn MANIFEST --out OUT` | learning record | Propagates retained distinctions across a declared project and selects bounded next questions |
| `uroboros schema` | nothing | Prints the form a contract author fills in |
| `uroboros seat FORM --out CONTRACT` | contract | Seats an authored form, or refuses it and says why |
| `uroboros check CONTRACT` | nothing | Validates the contract and its premises, and prints the call order |
| `uroboros premises CONTRACT [--confirm …]` | contract, with `--confirm` | Restates the premises in plain words; `--confirm --by NAME --kind person\|model [--model M] --call ID` confirms them, never by the call that wrote them |
| `uroboros request CONTRACT FN` | nothing | Shows the exact request one fill would send |
| `uroboros line CONTRACT --out RUN` | run directory | Runs the whole cycle. `--target REPO` admits a certified unit into Git; `--taste`, `--inquiry-budget N`, `--repair-render prompt` and `--repair-memory FILE` tune it |
| `uroboros answer CONTRACT QUESTIONS ANSWERS --out NEXT` | contract | Writes the answers into the next revision |
| `uroboros harvest RUN… --out FILE` | examples | Collects the verified request and fill pairs of runs as training examples |
| `uroboros-admission admit PLAY --target REPO` | your repository | Admits a reviewed play |
| `uroboros-crawl PATH` | test files | Runs the original direction: pins existing code |

To write a contract by hand from your own brief, give a chat model this repository and the [coding runbook](docs/CODING.md). The runbook also covers model profiles, repairs and admission, and [CONFIRMING.md](docs/CONFIRMING.md) covers independent confirmation.

---

## What the cycle is for

Detective's README ends on a claim: coding stops being a craft and becomes an assembly line. Uroboros is that line, running.

Rigour has always been rationed: by seniority, by headcount, by which organisation could pay someone patient enough to test what happens at exactly fifty dollars. Uroboros removes the ration. The expertise lives in the cycle, the cycle runs on a model small enough to fit in a pocket, and it needs no one's hand to keep going. Anyone who can say what they want can now have it held to a standard almost no engineering team holds itself to.

That is not something anyone can take back.

---

*Wesker asks the question by breaking things. Detective writes down what can be known. Uroboros lets it loose.*

*MIT — Rohan Vinaik.*
