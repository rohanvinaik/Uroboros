"""The neutral confirmation surface shared by local calls and review sheets.

``request(original, spec, qualname, restatement)`` emits only supplied intent,
declared input and optional return types, the generated restatement and the fixed instructions below.
No prior confirmation, author identity, generated implementation or repair history
is exposed. The glossary defines the harness's own notation, never a preferred
reading of a particular brief. Consumers: build._confirm and confirmation_sheet.
Only the translated-project path uses project_request after independent whole
review. Its callable declaration supplies the target's comparison scope.
"""

GLOSSARY = [
    "Glossary of the restatement's own terms (what the harness means by them; not guidance on reading any brief):",
    '- "These premises speak only where D": the premises decide calls satisfying D; a call outside D is recorded, never decided.',
    "- SILENT: a case the premises leave open on purpose; such a call becomes an unresolved intent question, never refuted.",
    '- "Not decided by these premises ... It is held by H": an obligation not decided by the witness record, with the separately stated test or evidence that holds it.',
    '- "Outside its refusals, it returns": a call no refusal condition covers must return rather than raise.',
    "- refuses(f, ...): whether function f's own premises refuse that call.",
    '- after.<input>: the input object after the call; the input name alone denotes its before-call value. Effects require observations of that state.',
    "- Where a 'Not decided' line is held by an intent test, the restatement shows that test's code so whether it holds the obligation can be judged.",
]

INSTRUCTIONS = """You are an independent confirmer for Uroboros. You are a fresh, separate call, and did not author the proposed premises. Compare the supplied intent with the generated restatement using only this sheet. Do not rely on earlier reviews, implementation code, or history. Rejecting is a correct and useful outcome wherever the restatement does not say what the brief means.

Confirm only if every stated outcome, refusal, formula and domain agrees, nothing the brief states is missing, and nothing contradicts it. If the restatement adds an obligation, misses one, leaves open something the brief decides, or decides something the brief leaves open, dissent and quote the disagreement. Use your own judgment about the brief's words. Abstain when the supplied text does not settle a material distinction. Return the requested decision and reason; the harness records your actual call identity and performs any confirmation."""

PROJECT_INSTRUCTIONS = """You are independently checking the generated premises for one callable. Compare the restatement with sheet.supplied_intent, the declaration for this callable in the reviewed project translation. Confirm only if its formula, domain, outcomes, refusals, required effects and declared calls agree. Check behavior of a direct Python call, including exceptions and effects on inputs. Dissent with a concrete difference if the restatement changes, adds or omits an obligation assigned to this callable. Abstain if the supplied declaration and context leave a material distinction unsettled. An earlier project review does not settle this comparison.

The original brief and project ownership are context for reading the callable. A command's argument count, stdout, stderr and exit statuses belong to the command adapter. Assembled integration checks public module bindings, command behavior, and the streams of observed direct public calls. Other callables have their own premise reviews. Keep effects in this callable's declaration in scope and use the declared dependency contracts to interpret its calls. Return the requested decision and reason."""


def request(original: dict, spec: dict, qualname: str, restatement: str) -> dict:
    """Build a neutral sheet from supplied intent, stripping provenance and prior judgments."""
    brief = original.get("prose")
    if brief is None:
        brief = {"doc": original["doc"], "functions": [
            {key: function[key] for key in ("name", "prose", "inputs", "returns") if key in function}
            for function in original["functions"]
        ]}
    return {"instructions": INSTRUCTIONS, "sheet": {
        "supplied_intent": brief, "function": qualname, "restatement": restatement,
        "declared_frames": [{key: function[key] for key in ("name", "inputs", "returns") if key in function} for function in spec["functions"]],
        "glossary": GLOSSARY,
    }}


def project_request(spec: dict, qualname: str, restatement: str, project: dict) -> dict:
    """Compare one callable against the exact declaration covered by whole review."""
    functions = {function["name"]: function for function in spec["functions"]}
    name = qualname.rsplit(".", 1)[-1]
    cli, layout, graph = project["cli"], project["layout"], project["graph"]
    interface = project["public_interface"]
    return {"instructions": PROJECT_INSTRUCTIONS, "sheet": {
        "supplied_intent": functions[name], "function": qualname, "restatement": restatement,
        "callable_role": {"kind": "public_callable" if name == cli["function"] else "helper",
                          "implementation_module": layout[name]},
        "declared_dependencies": [functions[dependency] for dependency in graph.get(qualname, [])],
        "project_context": {
            "original_brief": spec["doc"],
            "public_python": {key: interface[key] for key in ("import", "implementation", "python_call", "return_type",
                                                               "parameter_type", "direct_python_exception")},
            "command_adapter": {"module": cli["module"], **{key: interface[key] for key in (
                "command", "positional_arguments", "on_return", "on_invalid_arity_or_ValueError",
            )}},
            "other_callables": {other: owner for other, owner in layout.items() if other != name},
        },
        "glossary": GLOSSARY,
    }}
