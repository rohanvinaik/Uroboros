# One more postcard

A print shop puts **17 postcards on a sheet**. An order for 17 takes one sheet. An order for 18 takes two. Can someone describe that job in ordinary words and have a local 4B model write exact Python for it?

Here is the expression Qwen3.5 4B returned on November 20, 2026. The request gave it the shop's paragraph, the parameter name and one empty Python expression to fill. Every character below came from its reply. [Original request](request.txt) · [Full prompt and native reply](local-reply.json)

```python
(postcards + 16) // 17
```

Ask the resulting function to quote two orders differing by one postcard.

| Postcards | Sheets pulled |
|---:|---:|
| 153,122,387,330,596,864 | 9,007,199,254,740,992 |
| 153,122,387,330,596,865 | 9,007,199,254,740,993 |

Both orders round to the same binary64 floating-point number. The second order fills one more sheet. The distinction survives in the model's Python because the arithmetic stays in integers.

### How the local writer recovered on its own

On November 27 the ordinary line started from the operator's independently confirmed contract, with empty memory and one open return expression. Both live 4B runs had four writer calls available. The first three replies matched byte for byte.

| Call | Proposal | What the line established |
|---|---|---|
| 1 | `17 // postcards` | Zero postcards raised `ZeroDivisionError`. The contract requires a return. |
| 2 | A zero guard around the same division | The guard returned zero. At one postcard the expression returned 17 sheets, violating minimality. |
| 3 | The original division again | It repeated a rejected assignment. The line refused it before execution. |
| 4 | `(postcards + 16) // 17` | The line offered the same cell as a Python expression. It rechecked zero and one, checked the unit, and the code passed 4,109 independent orders. |

The fourth AST-only control reply had an invalid Python comparison. The automatic run used its fourth call for the expression and needed no operator intervention between attempts. Its generated source, tests and certificate landed together at `5c12623` in the local delivery target. Detective reported completion under the measured operator policy with one crash-only value gap. The comparison changed the representation, witness message and effective token settings together. [Matched runs, placement and independent check](automatic-repair.json)

**Try it.** From the Uroboros checkout, this runs the actual saved Python against the checker written before the model was called. It needs only Python. It checks the exact return type and whether the order fits on the returned sheets and would overflow one fewer. The 4,109 distinct orders include empty orders, exact multiples, either side of a sheet boundary, and counts exceeding a thousand bits. [Generated module](press.py) · [Checker](check.py)

```sh
python3 -B experiments/assisted-print-shop/check.py experiments/assisted-print-shop/press.py sheets
# 4109 orders passed
```

### The earlier operator-assisted run on November 20

**Who did what.** Codex supplied the signature, the two capacity conditions, and example intent tests. A separate local call reviewed the conditions against the shop's words. The successful writer saw the original request and expression-format instructions. Its first reply in that format supplied the calculation in 35 output tokens. The operator passed it unchanged to Uroboros's source bridge and ran the coding line. The line checked the function under the stated mutation regime. Detective recorded one crash-only distinction and zero listed killable survivors. [Operator's form](operator-form.json) · [Independent confirmation](confirmation.json) · [Certificate](certificate.json)

**What it took to get there.** The prose-only build gave two functions the same name. With a single typed AST hole the 4B first wrote `17 // postcards`. The line sent the failed test name and rejected source to the next call. The next reply protected zero while leaving the division backwards. The third request listed both rejected replies and the harness refused its exact repeat of the first. Giving the model two holes for full sheets and leftovers also reached the repair ceiling. The operator then chose the source-expression route described above. That fresh request changed both the prompt and the output representation. [Exact writer requests and replies](writer-calls.json) · [Attempt record](run.json)

**Where the November 20 delivery stopped.** The generated module passed the three target tests. The certificate placement then returned `label_unwritten:ledger` and the target rolled back. The receipt identifies a delivery failure after a checked unit. The later unseeded run above recorded a successful Git placement. The earlier receipt preserves the rollback on its own target and source. The checked module is runnable here. The separate two-module stamp-rate example shows an assembled CLI passing 25 independent observations from a confirmed starting point. [Unit check](unit-check.json) · [Target tests](target-gate.txt) · [Placement receipt](placement.json) · [Stamp-rate assembly](../project-20261118/results/local4b-confirmed-unit-02/summary.json)

### Replay the operator's handoff

With the project dependencies installed, this passes the saved local reply through the same production bridge into the confirmed contract. Run from the checkout. The output is a filled contract for the usual `line` command. Use a fresh directory for its output.

```sh
out=$(mktemp -d)
uv run python - "$out/filled.json" <<'PY'
import json
import sys
from pathlib import Path
from uroboros.harness import inquiry_slots

case = Path("experiments/assisted-print-shop")
contract = json.loads((case / "confirmed.json").read_text())
reply = json.loads((case / "local-reply.json").read_text())
candidate = inquiry_slots.render(contract, "sheets", reply["value"])
if candidate["status"] != "rendered":
    raise SystemExit(candidate["code"])
Path(sys.argv[1]).write_text(json.dumps(candidate["contract"]))
PY
uv run uroboros --model qwen3.5-4b line "$out/filled.json" --out "$out/run" --contract-writer Codex --taste
```

### Test a live repair from the archived failure

The [repair probe](retry_probe.py) verifies the archived contract and writer-call hashes. It injects the recorded zero-guarded reversed division into the first expression request. All later calls use the local 4B. The ordinary line runs the audit, reissues the open expression with evidence and checks the replacement. A successful probe requires a real expression repair in the accepted round and a passing independent check.

```sh
uv run python experiments/assisted-print-shop/retry_probe.py --out NEW_RUN
```

Supply `--target CLEAN_REPO` to exercise certificate-backed Git placement and run the independent checker against the delivered file. Read `probe_receipt.json` alongside `line.json` and the round's exact call log. The first reply is labelled `archive_seed` in the call log.
