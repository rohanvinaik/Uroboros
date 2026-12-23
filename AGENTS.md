# Uroboros: instructions for an agent working here

Uroboros is being rebuilt from a new specification, [docs/BUILD_SPEC.md](docs/BUILD_SPEC.md). Its reading layer, control loop and writer
path were removed on 2026-12-23. The git tag `archive/pre-rebuild-2026-12-23` holds them for recovery only: do not read them as a guide
or port from them.

## Read first, in this order

1. [docs/rulings.md](docs/rulings.md). The design owner's words, dated. A ruling outranks every other document
   here. A later ruling outranks an earlier one.
2. [docs/THESIS.md](docs/THESIS.md).
3. [docs/PROJECT_MAP.md](docs/PROJECT_MAP.md). What was removed, and why.
4. [docs/INTENT_LANGUAGE.md](docs/INTENT_LANGUAGE.md).
5. [docs/SEMANTIC_OPERATORS.md](docs/SEMANTIC_OPERATORS.md).
6. [docs/FORM.md](docs/FORM.md).
7. [docs/BUILD_SPEC.md](docs/BUILD_SPEC.md). What is built, in what order, by whom.

[docs/SESSION_USER_PROMPTS.md](docs/SESSION_USER_PROMPTS.md) holds his prompts, cited by number in the rulings.

## Prohibitions

- No recognizers for particular problems or problem shapes.
- No invented wire grammar. The writer writes native Python.
- No source used outside its own column of the source table.
- No score shown to the writer.
- No fixed grading set.
- No mechanism that exists for one example.

## How to work

- Work on `main`, inside this repository. No side branch, worktree or folder outside it.
- One unit of work is one commit, staging only the files you changed.
- Gate a change with `scripts/ci_local.sh` on the exact tree being committed.
- Keep functions small and name their dependencies. Split work across modules; do not collapse it into one file.
- Do not invent mechanisms, schemas, module names or examples the documents do not give. If the design does not
  say, stop and ask.
- The documents mark nothing as implemented. When something is built, record that where the project keeps such
  records, in the same commit.
- Commits carry no AI attribution and no Co-Authored-By trailer.
