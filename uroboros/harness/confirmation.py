"""The neutral confirmation surface shared by local calls and review sheets.

``request(original, spec, qualname, restatement)`` emits only supplied intent,
declared input and optional return types, the generated restatement and the fixed instructions below.
No prior confirmation, author identity, generated implementation or repair history
is exposed. The glossary defines the harness's own notation, never a preferred
reading of a particular brief. Consumers: build._confirm and confirmation_sheet.
Only the translated-project path uses project_request after independent whole
review. Callable and dependency declarations supply the comparison scope. An
opaque digest binds the sheet to the persisted whole-project authority.
Project dissent cites an exact excerpt from one of those declarations or the
restatement. The check verifies the quoted words; the judgment is the model's.

Two presentations share these builders. The default (``view=False``) is the
legacy sheet: ``premises.restatement`` text and the glossary ``GLOSSARY``. Its
text is what ``premises.digest`` hashes, so interactive sheets
(scripts/confirmation_sheet.py) and any external sheet built the old way keep
working and every earlier confirmation stays valid. ``view=True`` is the review
presentation: the ``restatement`` field carries ``premises_review.view`` of the
same compiled premises (so a project dissent still quotes exactly the words
received), the glossary is ``REVIEW_GLOSSARY``, and the sheet names its mode
``premises_review.MODE``. build._confirm uses it for automated confirmation and
records the legacy digest, the view's and the wire request's hashes beside the
confirmation. The confirmer's decision and authority to dissent are unchanged.

``ordinary_review`` adds the compiled positional binding and a typed dissent
form to the complete automated sheet. ``check_objection`` checks literal
claims against that sheet before the caller acts on the independent review.
Citation checks establish what was displayed. Semantic judgment still comes
from the independent review, including judgments about omissions or additions.
"""

import hashlib
import re

from . import premises_review
from .repair import candidate_key

GLOSSARY = [
    "Glossary of the restatement's own terms (what the harness means by them; not guidance on reading any brief):",
    '- "These premises speak only where D": the premises decide calls satisfying D; a call outside D is recorded, never decided.',
    "- SILENT: a case the premises leave open on purpose; such a call becomes an unresolved intent question, never refuted.",
    '- "Not decided by these premises ... It is held by H": an obligation not decided by the witness record, with the separately stated test or evidence that holds it.',
    '- "Outside its refusals, it returns": a call no refusal condition covers must return rather than raise.',
    "- SILENT (inside a relation's own expression): that expression says nothing at that call.",
    "- refuses(f, ...): whether function f's own premises refuse that call.",
    '- after.<input>: the input object after the call; the input name alone denotes its before-call value. Effects require observations of that state.',
    "- Where a 'Not decided' line is held by an intent test, the restatement shows that test's code so whether it holds the obligation can be judged.",
]

REVIEW_GLOSSARY = [
    "Glossary of this review's own terms (what the harness means by them; not guidance on reading any brief):",
    "- Input scope: the typed inputs and declared domain; the calls these premises judge.",
    "- Where C: a clause that says where C applies says nothing at other calls.",
    '- "Not decided by these premises ... It is held by H": an obligation not decided by the witness record, with the separately stated test or evidence that holds it; the test code is shown.',
    '- "Outside its refusals, it returns": a call no refusal condition covers must return rather than raise.',
    "- refuses(f, ...): whether function f's own premises refuse that call.",
    "- after.<input>: the input object after the call; the input name alone denotes its before-call value.",
]

INSTRUCTIONS = """You are an independent confirmer for Uroboros. You are a fresh, separate call, and did not author the proposed premises. Compare the supplied intent with the generated restatement using only this sheet. Do not rely on earlier reviews, implementation code, or history. Rejecting is a correct and useful outcome wherever the restatement does not say what the brief means.

Confirm only if every stated outcome, refusal, formula and domain agrees, nothing the brief states is missing, and nothing contradicts it. If the restatement adds an obligation, misses one, leaves open something the brief decides, or decides something the brief leaves open, dissent and quote the disagreement. Use your own judgment about the brief's words. Abstain when the supplied text does not settle a material distinction. Return the requested decision and reason; the harness records your actual call identity and performs any confirmation."""

PROJECT_INSTRUCTIONS = """Independently compare this callable's approved declaration with the restatement. Consider direct Python calls, including its formula, domain, return values, exceptions, and any declared effects on inputs or streams. Use the dependency declarations to interpret its calls.

Confirm only if these obligations agree. To dissent, name the source of the disputed obligation and quote its exact words. If the declaration requires something the restatement omits, cite the declaration. If the restatement adds an obligation, cite the restatement. Include the spelling in your quote when claiming a particular exception, type or other name is explicitly listed. You may cite a declared dependency by its name. Explain the difference in your reason. Abstain when a material distinction remains unsettled."""

ORDINARY_POLICY = "ordinary-premise-review/1"

ORDINARY_INSTRUCTIONS = """Use the ordered lists in positional_binding for any positional-order objection. Copy both lists exactly into the objection and explain the changed binding. Operand order in a formula is a separate commitment. The declaration basis tells you whether the list came from supplied declarations or a reviewed frame.

For a semantic contradiction, quote the conflicting words from both the supplied intent and the candidate. For an omitted obligation, quote the supplied intent that requires it. For an added obligation, quote the candidate that requires it. Use a substantive excerpt and explain the disagreement in your reason. Cite original words from the callable or module passages shown in intent_citations. Cite candidate words from the restatement's scope or clauses, or from authored_scope_and_tests when present."""


def _declared_terms(declaration: dict) -> tuple[str, ...]:
    inputs = declaration["inputs"]
    return (declaration["name"], declaration["prose"], declaration.get("returns", ""), *inputs, *inputs.values())


def objection_sources(sheet: dict) -> dict[str, tuple[str, ...]]:
    """Only text the independent comparison actually received can ground a quotation."""
    return {"declaration": _declared_terms(sheet["supplied_intent"]),
            "restatement": (sheet["restatement"],),
            **{"dependency:" + row["name"]: _declared_terms(row) for row in sheet["declared_dependencies"]}}


def project_review_form(sources: dict) -> dict:
    reason = {"type": "string", "minLength": 1, "maxLength": 2000}
    ordinary = {"decision": {"enum": ["confirm", "abstain"]}, "reason": reason}
    objection = {"decision": {"enum": ["dissent"]}, "source": {"enum": list(sources)},
                 "quote": {"type": "string", "minLength": 1, "maxLength": 500}, "reason": reason}
    return {"anyOf": [{"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
                      for fields in (ordinary, objection)]}


def quote_present(quote: str, texts: tuple[str, ...]) -> bool:
    """An excerpt attests a claim's literal location inside its cited material."""
    return bool(quote.strip()) and any(quote in text for text in texts)


def _object(**fields: dict) -> dict:
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def intent_citations(original: dict, spec: dict, declaration: dict) -> dict:
    """Give each callable its own source and the prose outside all callable spans."""
    if "prose" not in original:
        supplied = next(item for item in original["functions"] if item["name"] == declaration["name"])
        return {"callable": {key: value for key, value in supplied.items() if key in {"name", "prose", "inputs", "returns"}},
                "module": [original["doc"]]}
    source = original["prose"]
    owned = sorted(match.span() for item in spec["functions"]
                   for match in re.finditer(re.escape(item["prose"]), source))
    free, end = [], 0
    for start, stop in owned:
        if source[end:start].strip():
            free.append(source[end:start])
        end = max(end, stop)
    if source[end:].strip():
        free.append(source[end:])
    return {"callable": declaration["prose"], "module": free}


def ordinary_review(prompt: dict, compiled: dict, declaration: dict, *, framed: bool, citations: dict, required: list[str]) -> dict:
    """Display the exact positional binding and return the reply form for this sheet."""
    sheet = prompt["sheet"]
    prompt["protocol"] = ORDINARY_POLICY
    sheet["intent_citations"] = citations
    sheet["positional_binding"] = {
        "declaration_basis": "reviewed frame" if framed else "supplied declaration",
        "declared": list(declaration["inputs"]),
        "compiled": compiled["signature"]["positional"],
        "compiled_keyword_only": compiled["signature"]["keyword"],
    }
    prompt["instructions"] += "\n\n" + ORDINARY_INSTRUCTIONS
    reason = {"type": "string", "minLength": 1, "maxLength": 2000}
    quote = {"type": "string", "minLength": 1, "maxLength": 500}
    names = {"type": "array", "items": {"type": "string", "minLength": 1}}
    source_fields = ["restatement"]
    if "authored_scope_and_tests" in sheet:
        source_fields.append("authored_scope_and_tests")
    candidate = _object(source={"enum": source_fields}, quote=quote)
    objections = {"anyOf": [
        _object(kind={"enum": ["positional_order"]}, declared=names, compiled=names),
        _object(kind={"enum": ["contradiction"]}, intent=quote, candidate=candidate),
        _object(kind={"enum": ["omission"]}, intent=quote),
        _object(kind={"enum": ["addition"]}, candidate=candidate),
    ]}
    coverage = {}
    if required:
        coverage["covered"] = {"type": "array", "items": {"enum": required},
                               "minItems": len(required), "maxItems": len(required)}
        prompt["instructions"] += ("\n\nA confirmation lists every behavioral source ID in covered. Compare the source and "
                                   "compiled meaning, including all outcome branches, refusals and the full domain.")
    return {"anyOf": [
        _object(decision={"enum": ["confirm"]}, reason=reason, **coverage),
        _object(decision={"enum": ["abstain"]}, reason=reason),
        _object(decision={"enum": ["dissent"]}, reason=reason, objection=objections),
    ]}


def _text_values(value: str | dict | list) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value,)
    if isinstance(value, dict):
        return tuple(text for item in value.values() for text in _text_values(item))
    if isinstance(value, list):
        return tuple(text for item in value for text in _text_values(item))
    return ()


def check_objection(sheet: dict, objection: dict) -> dict:
    """Return the standing of a dissent's support and the checked material."""
    if objection["kind"] == "positional_order":
        binding = sheet["positional_binding"]
        if any(objection[key] != binding[key] for key in ("declared", "compiled")):
            return {"code": "position_claim_absent", "evidence": binding}
        if binding["declared"] == binding["compiled"]:
            return {"code": "position_agrees", "evidence": binding}
        return {"code": "grounded", "evidence": binding}
    excerpts = []
    if "intent" in objection:
        source, quote = "intent_citations", objection["intent"]
        excerpts.append({"source": source, "quote": quote, "present": quote_present(quote, _text_values(sheet[source]))})
    if "candidate" in objection:
        source, quote = objection["candidate"]["source"], objection["candidate"]["quote"]
        # Positional claims have a typed comparison. The remaining restatement is its semantic scope and clauses.
        texts = (sheet[source].partition("\n")[2],) if source == "restatement" else _text_values(sheet[source])
        excerpts.append({"source": source, "quote": quote, "present": quote_present(quote, texts)})
    return {"code": "grounded" if all(item["present"] for item in excerpts) else "quote_absent", "evidence": excerpts}


def ordinary_decision(sheet: dict, value: dict, required: list[str], *, retry: bool) -> tuple[str, dict | None]:
    """Compile one valid review into the next permitted action and its evidence."""
    decision = value["decision"]
    grounding = check_objection(sheet, value["objection"]) if decision == "dissent" else None
    if grounding is not None and grounding["code"] != "grounded":
        return ("objection_unresolved" if retry else "recheck"), grounding
    if decision == "confirm" and required and sorted(value.get("covered", ())) != sorted(required):
        return "coverage_open", None
    return decision, grounding


def recheck(prompt: dict, grounding: dict) -> dict:
    """Render the checked basis for the one permitted full recheck."""
    return {**prompt, "recheck": {
        "finding": grounding,
        "task": "Use the displayed evidence to make a fresh comparison of the entire original sheet. "
                "Confirm, cite a material disagreement, or abstain.",
    }}


def request(original: dict, spec: dict, qualname: str, restatement: str, *, view: bool = False) -> dict:
    """Build a neutral sheet from supplied intent, stripping provenance and prior judgments. ``view`` marks that
    ``restatement`` is the review presentation (``premises_review.view``) rather than the legacy restatement."""
    brief = original.get("prose")
    if brief is None:
        brief = {"doc": original["doc"], "functions": [
            {key: function[key] for key in ("name", "prose", "inputs", "returns") if key in function}
            for function in original["functions"]
        ]}
    return {"instructions": INSTRUCTIONS, "sheet": {
        "supplied_intent": brief, "function": qualname, "restatement": restatement,
        "declared_frames": [{key: function[key] for key in ("name", "inputs", "returns", "operation") if key in function} for function in spec["functions"]],
        "glossary": REVIEW_GLOSSARY if view else GLOSSARY,
        **({"review_mode": premises_review.MODE} if view else {}),
    }}


def project_request(spec: dict, qualname: str, restatement: str, project: dict, *, view: bool = False) -> dict:
    """Compare one callable against the exact declaration covered by whole review."""
    functions = {function["name"]: function for function in spec["functions"]}
    name = qualname.rsplit(".", 1)[-1]
    authority = hashlib.sha256(candidate_key({"spec": spec, "project": project}).encode()).hexdigest()
    public_scope = ({"public_authority": project["public_authority"]}
                    if name == project["cli"]["function"] and "public_authority" in project else {})
    return {"instructions": PROJECT_INSTRUCTIONS, "sheet": {
        "supplied_intent": functions[name], "function": qualname, "restatement": restatement,
        "callable_role": {"kind": "public_callable" if name == project["cli"]["function"] else "helper"},
        "declared_dependencies": [functions[dependency] for dependency in project["graph"].get(qualname, [])],
        "authority_sha256": authority, **public_scope,
        "glossary": REVIEW_GLOSSARY if view else GLOSSARY,
        **({"review_mode": premises_review.MODE} if view else {}),
    }}
