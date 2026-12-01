# Stock prose comparison on the final installed source

Measured revision `a62eb45483921d5ca7aac71a393256ea4e2bf8bf`, tree `4b8d216dc242cda76c673d2bcda309dcdbdbb54d`. Two fresh builds and two exact pre-code-reply controls verified as native v3. This pair was sealed before its first exposure on `6c693f0`, and the final run is a regression comparison of the same public bytes.

Both builds formed a prospective operation history from the unchanged examples. Each created the gauge, observed 5, dialed 9, observed 9 shown and 2 saved, then proposed testing `read_card()`, `shown()`, and `saved()` in that order. The contract requires `9, 9, 9` for copy and `9, 9, 2` for preserve. Both local predictions were `9, 9, 2`. Both candidate program sets shared the same two scalar program IDs. A single scalar with a constant getter can preserve the default saved reading. Copying while preserving the independently changeable shown slot needs a representation for both.

The fresh reviewer for copy explicitly identified that the affected value should be 9. It abstained, describing the mismatch as a contradiction in the specification. The preserve reviewer acknowledged the correct shown return of 9 and abstained pending evidence of the implementation. The native receipt gave both `receiver_history:open`. Neither prospective history executed under checked authority. Both next ordinary writer requests opened all five bodies, and both native runs refused delivery at open intake.

The actual history question asked “Read the customer's request. On the same new instance, make the given calls in order, then make the listed test calls. What does each test call return or raise on that exact sequence? Use open when the request leaves a result or call uncertain. Give only the public results.” The reviewer was asked to confirm whether each call was legal at that point and whether each result followed. The preserved role receipts retain the entire unchanged request, typed schema, exact question, prediction and independent reply.

The matched controls each consumed the two exact fresh pre-code replies and one common prepared writer body. Its candidate SHA-256 was `da97baed9c97d11da76209b4876f637da3d6ac886dc84b37c14ef62980d1c4d6` in both replays. The ordinary observer passed the same four authorized example rows and stopped without delivery at open intake. Independently grading that exact trial after the cut gave 17/17 under copy and 13/17 under preserve, with the changed saved-state effects among the failures. Those are trial-only grades and have no delivery standing.

The installed build therefore derived a relevant prospective question from supplied examples. It did not resolve the contract difference into an executed, checked test or a resulting repair. The separately published fresh authored pair supplies a positive measurement for those later stages when the behavior contract has been seated.

From the experiment directory, reproduce the independent trial grades on the two published candidate files:

```sh
python3 -I -B interleave/private/grade.py j native/a62eb4548392/interleave/prefix/j/run/attempt_01/candidate/gauge.py.txt
python3 -I -B interleave/private/grade.py k native/a62eb4548392/interleave/prefix/k/run/attempt_01/candidate/gauge.py.txt
```

The native model runs used the public briefs and supplied class under `interleave/public`. The independent grader was withheld from build.

[Final fresh stock outcomes](../../native/a62eb4548392/interleave/live) · [Attested replay controls](../../native/a62eb4548392/interleave/prefix) · [Fresh authored control](assisted-dial)
