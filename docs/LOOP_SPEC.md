# The loop: part 2 of the specification

**Status: draft.** Detective is the semantic computer. Uroboros is Detective mechanized: it hands Detective code to measure, carries out the move
Detective names, and calls the small model as a pure function where code or an input is needed. It adds no planner, solver or language of
its own to this loop.

## Who does what

| Part | Does | Never |
|---|---|---|
| Requirements | What the problem states, each as a condition and a check in plain Python, with its sentence. A worked example is one | say more than its words |
| The 4B, temperature 0 | writes one typed piece: an expression for a slot, or an input Detective asks for | drive, judge, or see a score |
| The compiler | accepts or refuses the piece: syntax, names, types, the slot's shape | say whether it is right |
| Detective | mutates the code, finds what no test pins, writes the test, names the next move | say what was meant |
| The person | decides what the requirements do not | be asked about anything derivable |

The small model is the right instrument, not the cheap one. A piece is typed and specific, and what is wanted is that it be carried out, not
interpreted. A piece it cannot write is not finished being specified.

## The cycle, one function at a time

A method is a function of its state and arguments. State is passed in.

1. **Requirements become tests**, before any code.
2. **The 4B writes the open slot.** The compiler refuses it, or not. A refusal goes back with its reason.
3. **The requirement tests run.** A failure goes back with the call, what was required and what the code did.
4. **`detective converge`** runs with the requirement tests as the suite.
5. **Each test Detective writes is a behaviour the requirements did not pin.** It is routed by asking the requirements about its input:

| At that input | Means | Move |
|---|---|---|
| a requirement holds and agrees | derivable | keep the test |
| a requirement holds and disagrees | the code is wrong there | back to the 4B, with that one case |
| two requirements hold and disagree | the brief contradicts itself | raise, naming both sentences |
| none holds | the brief does not say | raise: this input, what the code does now |

6. **Anything else Detective reports** follows its own typed next step: paste the input it found, have the 4B supply one, re-run, or stop.
7. **Done** when Detective is done and nothing is raised. An answer is a new requirement, and the cycle resumes at 1.

The same refused piece twice is not sent a third time. The bound on a function's cycle is what Detective still has open, which is sigma.

## Checked by hand, 2026-12-23

"fee returns 7 when price is at least 100." The 4B first wrote an assignment, and the compiler refused it. Told why, it wrote
`price * (price < 100) + 7 * (price >= 100)`. With the sentence's test in place, Detective found 20 behaviours and wrote one test:
`fee(99) == 99`. No requirement holds at 99, so it is raised. The removed build delivered this case with nothing said.

Detective also asked for one more distinction, 7 against 7.0. The declared `-> int` decides it.

## Open in this part

- Which of Detective's outputs the loop reads: `converge --json` for the typed state, as the August crawler did
  (`uroboros/nextstep.py` at `b996fa76`). It must be read from Detective's own fields, not from a copy of its logic.
- Which modules now on `main` this makes unnecessary. The solver, separators and operators are candidates. None is removed before the loop
  runs on the task briefs.
