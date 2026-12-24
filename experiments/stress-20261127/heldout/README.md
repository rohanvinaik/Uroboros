# Held-out material

`reference/` is the author's own correct answer to `../convoy_toll.txt`. It exists so the independent grader
(`../accept_convoy_toll.py`) and its mutation tests can be shown to accept a correct delivery and reject known faults.
It is never copied into a public input directory, never shown to a model and never used by the build. The launcher
refuses to start if a file with these names appears in the public inputs.
