# Span width project acceptance

Give only `brief.txt` to the local model. The frozen workload has two public interfaces, an importable pure function and a command. The application must contain two or three flat modules.

`accept_span.py describe` reports the brief, case and instrument digests. The independent verifier copies the selected source into a fresh sandbox for each observation. It checks 40 function calls and 43 command invocations, including boundaries, Unicode digits, malformed separators, reversed spans and argument count. Both streams and the exit status are observed.

```sh
.venv/bin/python experiments/project-20261118/accept_span.py check DELIVERY --receipt FIRST.json
.venv/bin/python experiments/project-20261118/accept_span.py check RESTORED_DELIVERY --resume-of FIRST.json --receipt RESTORED.json
```

A matching pair binds the tested sources and observed behavior. The controller separately records design revisions, component admission, integration and consumption of the checkpoint. Missing delivery leaves acceptance unmeasured.
