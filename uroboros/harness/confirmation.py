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
"""

import hashlib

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
