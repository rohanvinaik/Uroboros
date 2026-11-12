# Working on Uroboros

Read [README.md](README.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) first; its reading guide says where each part of the design and its build record lives. Use [docs/CODING.md](docs/CODING.md) to turn a new prose brief into a checked contract and run it. [docs/SEMANTICS.md](docs/SEMANTICS.md) describes GSE for code, the semantic platform briefs are read through.

The person owns intent and is the teacher: they confirm each function's premises from a generated restatement and answer what the premises leave open. The contract author fixes interfaces, dependencies, executable obligations of both signs and the premises; today that is a frontier session, and the third stage moves it to the local model, deriving what the brief settles. The local model fills the open typed AST cells and never judges a witness. Exact deciders over the confirmed premises do. The harness renders Python and acts on Detective's typed decisions. Wesker supplies the mutation regime. Detective measures it and names the next move or the exact residual.

Keep functions small and specify their dependencies. A contract can fix AST structure that intent already settles and leave typed subtrees for the local model. Enforce the reply schema during decoding and check the returned AST before rendering. Use intent tests for required and forbidden behavior. Preserve hand-backs and certificate qualifications. Follow Detective's typed decisions and verify changes through the actual command. Run the ordinary pytest suite and an installed-entry-point check when changing the package or runner.

Work on `main` only, and keep everything in this repository. Gate a change with `scripts/ci_local.sh` on the exact tree being committed; when other work is in the tree, verify the commit as committed in an export. A build stage is planned in docs/ARCHITECTURE.md before it is built, with its pass brief, interfaces frozen in module docstrings, and an engineering packet at its end. Update the documentation in the same commit as the change it describes.

Inspect symbol references before deleting code. Use Serena's reference search when available.

The original input-only crawler is documented in [docs/LEGACY_CRAWLER.md](docs/LEGACY_CRAWLER.md).
