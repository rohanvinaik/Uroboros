"""uroboros.harness.answer — the teacher's questions, and the contract revision their answers make
(docs/ARCHITECTURE.md, The build, item 2).

By the automation boundary only the teacher supplies the teaching set. The junction finds exactly where it is
missing; this module asks there, and writes each answer back into the contract as an authored obligation.

questions  RUN/questions.json:
           {"format": "uroboros.questions/1", "contract": "<path of the filled snapshot the questions were asked of>",
            "contract_digest": "<contract.contract_digest of that snapshot>",
            "questions": [{"id": "q<i>", "kind": "ask" | "confirm", "function": <qualname>, "call": "<f(...)>",
                           "observed": {"returns": "<repr>"} | {"raises": "<Type>", "message": str | None},
                           "clauses": [str], "derived": <derived intent test> | None (confirm only),
                           "mutant_id": str, "coverage": int}
                          | {"id": "q<i>", "kind": "fence", "function": <qualname>, "mutant_id": str,
                             "verdict_class": "candidate_equivalent" | "killable", "meaning": str,
                             "witness": {"args": [...], "original": "<repr>", "mutant": "<repr>", "state_pins": [[attr, "<repr>"], ...] | null} | null}]}
           The asks and confirms come first, ordered by coverage, highest first (the completeness equation: teach the facts
           that resolve most). Then the fences (docs/BUILD.md §B3): one per μ⁻ survivor the person must settle, in contract
           call order then survivor order. A fence carries no coverage and no call.
answers    {"format": "uroboros.answers/1", "contract_digest": "<the same digest>",
            "answers": [{"id": "q<i>", "kind": "intended"}                     # ask: the observed value is meant
                        | {"id", "kind": "expected", "value": "<Python literal>"}  # ask: it should be this
                        | {"id", "kind": "outside_domain", "domain": "<boolean expression over the parameters>"}
                        | {"id", "kind": "confirmed"}                          # confirm: the derived test is meant
                        | {"id", "kind": "rejected", "value": "<Python literal>"}],  # confirm: it should be this
            "confirmer": <identity>}
           ``confirmer`` records who answered: a person or model identity (``contract._identity_ok``). Missing
           identity is ``premises:unattested``; a content digest cannot identify a person or a model call.
"""

from __future__ import annotations

import ast
import copy
import json
import re
from pathlib import Path

from . import contract as contracts
from . import decisions, premises
from .residual import _is_witness_fact

QUESTIONS_FORMAT = "uroboros.questions/1"
ANSWERS_FORMAT = "uroboros.answers/1"
# The answers each kind of question takes. "outside_domain" answers either: a confirm's call may lie outside the
# domain too, and then the judge's reading there is moot and its derived test is dropped.
TAKES = {"ask": ("intended", "expected", "outside_domain"), "confirm": ("confirmed", "rejected", "outside_domain")}
_DOTTED = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*")
_QID = re.compile(r"q\d+")  # an id names an authored test function, so it is never more than q<i>
# The μ⁻ survivor verdict classes the person must settle (docs/BUILD.md §B3): each raises a fence question. Every other
# class raises none. The line's write trigger reads this same tuple.
FENCE_VERDICTS = ("candidate_equivalent", "killable")


# ── The questions (pure) ─────────────────────────────────────────────────────────────────────────────────────────


def _call_key(call: str) -> str:
    """A call's identity: its syntax tree, so that spacing never splits one call in two; its text when it does not
    parse."""
    try:
        return ast.dump(ast.parse(call, mode="eval"))
    except (SyntaxError, ValueError):
        return call


def coverage(records: list, call: str) -> int:
    """κ for the fact a question asks (pure; 04, the completeness equation): how many of Detective's first-order
    neighbours its answer discriminates. Each pinned record separates the written code from one neighbour, and every
    record at the same call is decided by the same answer, so κ is the number of the function's pinned records at
    this call (the question's own witness among them when it was pinned this play), and at least 1. The observable is
    the record count, not a count of mutant ids: Detective's pinned-property store leaves ``mutant_id`` empty, so ids
    cannot tell two neighbours apart. It counts what Detective pinned and nothing it did not, so κ is a lower bound."""
    key = _call_key(call)
    pinned = [r for r in records if isinstance(r, dict) and isinstance(r.get("call"), str) and _call_key(r["call"]) == key]
    return max(1, len(pinned))


def _clauses(node: dict) -> list:
    """The intent the judge read for one function: its prose, then each coverage line as ``covers[<j>]: <json>``."""
    doc = node.get("doc") if isinstance(node.get("doc"), dict) else {}
    test = node.get("intent_test") if isinstance(node.get("intent_test"), dict) else {}
    covers = [c for c in test.get("covers") or [] if isinstance(c, dict)]
    prose = [doc["prose"]] if isinstance(doc.get("prose"), str) else []
    return prose + [f"covers[{j}]: {json.dumps(c, ensure_ascii=False)}" for j, c in enumerate(covers)]


def _asks(qualname: str, junction: dict, records: list, clauses: list) -> list:
    """One ``ask`` per call no confirmed premise decides (``intent:not_entailed``), in hand-back order; a second record
    at the same call is the same question. Only a junction whose check left verdicts (``check`` ``checked``) asks: one
    that did not hands the function back as a whole (premises missing or unconfirmed, for the contract author; a
    failed evaluation, ``intent:unchecked``), which is not a question for the teacher."""
    out: list = []
    asked: set = set()
    if junction.get("check") != "checked":
        return out
    for handback in junction.get("handbacks") or []:
        if not isinstance(handback, dict) or handback.get("ending") != decisions.INTENT_NOT_ENTAILED:
            continue
        evidence = handback.get("evidence") if isinstance(handback.get("evidence"), dict) else {}
        record = evidence.get("record")
        if not isinstance(record, dict) or not isinstance(record.get("call"), str) or _call_key(record["call"]) in asked:
            continue
        asked.add(_call_key(record["call"]))
        out.append({
            "kind": "ask", "function": qualname, "call": record["call"], "observed": record.get("observed"),
            "clauses": list(clauses), "derived": None, "mutant_id": str(record.get("mutant_id") or ""),
            "coverage": coverage(records, record["call"]),
        })
    return out


def _confirms(qualname: str, node: dict, records: list, clauses: list) -> list:
    """One ``confirm`` per derived intent test the first stage's model judge proposed (provenance ``judge``), each
    once; its observed value is the witness's (what the code returned when the judge read the intent otherwise), and
    the clause the judge cited comes first. A derived test computed from confirmed premises (provenance ``premise``) is
    never a question: the teacher confirmed the premises it was computed from."""
    out: list = []
    seen: list = []
    for item in (node.get("intent_test") or {}).get("derived") or []:
        if item in seen or item.get("provenance") != "judge":
            continue
        seen.append(item)
        witness = item["witness"]
        out.append({
            "kind": "confirm", "function": qualname, "call": item["call"], "observed": witness.get("observed"),
            "clauses": [item["clause"], *(c for c in clauses if c != item["clause"])], "derived": copy.deepcopy(item),
            "mutant_id": str(witness.get("mutant_id") or ""), "coverage": coverage(records, item["call"]),
        })
    return out


def _fences(qualname: str, entry: object) -> list:
    """One ``fence`` per survivor of the function's ``negative_survivors`` entry whose verdict class is in
    ``FENCE_VERDICTS``, in the entry's survivor order (docs/BUILD.md §B3); none for an entry that is not a dict (a function
    the line did not read). A fence carries no ``coverage`` and no ``call``, so it is never sorted with the asks and
    confirms."""
    if not isinstance(entry, dict):
        return []
    return [
        {"kind": "fence", "function": qualname, "mutant_id": survivor["mutant_id"], "verdict_class": survivor["verdict_class"],
         "meaning": survivor["meaning"], "witness": survivor["witness"]}
        for survivor in entry.get("survivors") or []
        if survivor["verdict_class"] in FENCE_VERDICTS
    ]


def questions(contract: dict, contract_path: str, junctions: dict, negative_survivors: dict | None = None) -> dict:
    """The questions a played unit leaves: an ``ask`` for each ``intent:not_entailed`` record and a ``confirm`` for each
    derived intent test a model judge proposed (``_confirms``), in the ``questions`` shape. ``junctions`` is
    play.json["junction"].

    ``contract`` is the snapshot the answers will revise (a contract ``contract_verdict`` passes), and its digest is
    the one the answers must carry. ``mutant_id`` is the witness's as recorded, and may be empty (Detective's store
    leaves it so). The questions are gathered function by function in the call order, a function's
    asks (one per distinct call) before its confirms (one per distinct derived test), then ordered by ``coverage``,
    highest first, ties kept in that order. ``negative_survivors`` is line.json's ``negative_survivors`` map
    (docs/BUILD.md §B2); its fences (``_fences``) are appended after all the asks and confirms, in contract call order
    then survivor order, and the whole list is numbered ``q0``, ``q1``, ... in the order asked. Without it, no fences."""
    junctions = junctions if isinstance(junctions, dict) else {}
    negative_survivors = negative_survivors if isinstance(negative_survivors, dict) else {}
    found: list = []
    for qualname in contracts.call_order(contract):
        node = contracts._find(contract, qualname)[0]
        junction = junctions.get(qualname) if isinstance(junctions.get(qualname), dict) else {}
        records = [r for r in junction.get("records") or [] if isinstance(r, dict)]
        clauses = _clauses(node)
        found += _asks(qualname, junction, records, clauses) + _confirms(qualname, node, records, clauses)
    found.sort(key=lambda question: -question["coverage"])
    for qualname in contracts.call_order(contract):
        found += _fences(qualname, negative_survivors.get(qualname))
    return {
        "format": QUESTIONS_FORMAT,
        "contract": str(contract_path),
        "contract_digest": contracts.contract_digest(contract),
        "questions": [{"id": f"q{i}", **question} for i, question in enumerate(found)],
    }


# ── The answers, written into the next revision (pure) ───────────────────────────────────────────────────────────


def _literal(text: object) -> str | None:
    """A Python literal as one canonical line of source, or None when ``text`` is not one."""
    if not isinstance(text, str):
        return None
    try:
        tree = ast.parse(text.strip(), mode="eval")
        ast.literal_eval(tree)
    except (SyntaxError, ValueError, TypeError, MemoryError, RecursionError):
        return None
    return ast.unparse(tree.body)


def _call(text: object, function: str) -> str | None:
    """A call of ``function`` (by its own name, or as an attribute of that name) as one canonical line of source, or
    None when ``text`` is not one."""
    if not isinstance(text, str):
        return None
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except (SyntaxError, ValueError):
        return None
    callee = tree.body.func if isinstance(tree.body, ast.Call) else None
    named = callee.id if isinstance(callee, ast.Name) else callee.attr if isinstance(callee, ast.Attribute) else None
    return ast.unparse(tree.body) if named == function else None


def _test_source(name: str, doc: str, lines: list) -> str:
    """One authored intent test as canonical pytest source: ``def <name>():``, its docstring, then ``lines``."""
    text = f"def {name}():\n    {doc!r}\n" + "".join(f"    {line}\n" for line in lines)
    return ast.unparse(ast.parse(text))


def _returns_lines(call: str, value: str) -> list:
    return [f"assert {call} == {value}"]


def _raises_lines(call: str, raised: str, message: object) -> list | None:
    """The call must raise ``raised`` (matched by the class's name, so a type the tests do not import still reads),
    with ``message`` when one was observed; None when ``raised`` is not a name."""
    if not isinstance(raised, str) or not _DOTTED.fullmatch(raised):
        return None
    short = raised.rpartition(".")[2]
    lines = ["try:", f"    {call}", "except BaseException as error:", f"    assert type(error).__name__ == {short!r}"]
    if isinstance(message, str):
        lines.append(f"    assert str(error) == {message!r}")
    return lines + ["else:", f"    raise AssertionError({f'{call} returned; {short} was intended'!r})"]


def _observed_lines(call: str, observed: object) -> tuple:
    """The lines asserting an observed outcome, and the outcome in words; ``(None, "")`` when it cannot be asserted
    (neither a literal return nor a named raise)."""
    if isinstance(observed, dict) and "returns" in observed:
        value = _literal(observed["returns"])
        return (_returns_lines(call, value), f"returning {value}") if value is not None else (None, "")
    if isinstance(observed, dict) and "raises" in observed:
        return _raises_lines(call, observed["raises"], observed.get("message")), f"raising {observed['raises']}"
    return None, ""


def _test_names(contract: dict) -> set:
    """Every test function the contract's intent tests define, across functions (they render into one module)."""
    names: set = set()
    for qualname in contracts.call_order(contract):
        try:
            tree = ast.parse(contracts._find(contract, qualname)[0]["intent_test"]["source"])
        except SyntaxError:
            continue
        names |= {n.name for n in tree.body if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)}
    return names


def _free_name(base: str, taken: set) -> str:
    """``base``, or ``base_<k>`` for the least k >= 2 not taken: a name already defined would shadow the earlier test."""
    if base not in taken:
        return base
    k = 2
    while f"{base}_{k}" in taken:
        k += 1
    return f"{base}_{k}"


def _drop_derived(test: dict, item: dict) -> None:
    """The derived test leaves ``derived``, the key with it when it was the last."""
    test["derived"] = [d for d in test.get("derived") or [] if d != item]
    if not test["derived"]:
        del test["derived"]


def _domain(node: dict, given: object, added: list) -> str | None:
    """The function's domain with ``given`` conjoined: ``given`` when none is declared, ``(<old>) and (<given>)``
    otherwise, unchanged when ``given`` is already the domain or was conjoined by this revision; None when ``given``
    is not a domain (``contract._domain_ok``)."""
    if not contracts._domain_ok(given):
        return None
    given = given.strip()
    old = node.get("domain")
    if old is None:
        added.append(given)
        return given
    if given == old or given in added:
        return old
    added.append(given)
    return f"({old}) and ({given})"


def _authored(question: dict, answer: dict, call: str) -> tuple:
    """The lines and the docstring of the authored test one answer writes; ``(None, "")`` when its value is not a
    literal, or the outcome it confirms cannot be asserted."""
    qid, kind = question["id"], answer["kind"]
    if kind == "intended":
        lines, said = _observed_lines(call, question.get("observed"))
        return lines, f"The teacher's answer to {qid}: {call} {said} is intended."
    if kind == "confirmed":
        value = _literal(question["derived"]["expected"])
        lines = _returns_lines(call, value) if value is not None else None
        return lines, f"The teacher's answer to {qid}: {call} returns {value}, confirming the judge's reading of {question['derived']['clause']!r}."
    value = _literal(answer.get("value"))
    lines = _returns_lines(call, value) if value is not None else None
    if kind == "expected":
        return lines, f"The teacher's answer to {qid}: {call} should return {value}."
    clause, read = question["derived"]["clause"], question["derived"]["expected"]
    return lines, f"The teacher's answer to {qid}: {call} should return {value}, not {read} as the judge read {clause!r}."


def _taught(question: dict, answer: dict) -> str | None:
    """The outcome an answer to an ask states, as a premise's outcome (``returns:<literal>`` or ``raises:<Name>``), or
    None for any other answer."""
    if question["kind"] != "ask" or answer["kind"] not in ("intended", "expected"):
        return None
    if answer["kind"] == "expected":
        value = _literal(answer.get("value"))
        return f"returns:{value}" if value is not None else None
    observed = question.get("observed") if isinstance(question.get("observed"), dict) else {}
    if "raises" in observed:
        short = str(observed["raises"]).rpartition(".")[2]
        return f"raises:{short}" if contracts._derived_raises(f"raises:{short}") else None
    value = _literal(observed.get("returns"))
    return f"returns:{value}" if value is not None else None


def _apply(new: dict, question: dict, answer: dict, added: dict, taught: dict) -> str:
    """One answer written into ``new`` (changed in place): ``ok``, ``bad_domain``, ``bad_value``, ``unbound`` (an
    answered call that cannot be stated as a premise), or ``unknown_question`` (a confirm whose derived test the
    contract does not hold). An answer to an ask also becomes a premise of the function (``premises.with_answer``),
    recorded in ``taught``, so the witness it answers is decided from then on."""
    node = contracts._find(new, question["function"])[0]
    test = node["intent_test"]
    if question["kind"] == "confirm" and question.get("derived") not in (test.get("derived") or []):
        return "unknown_question"
    if answer["kind"] == "outside_domain":
        domain = _domain(node, answer.get("domain"), added.setdefault(question["function"], []))
        if domain is None:
            return "bad_domain"
        node["domain"] = domain
        if isinstance(node.get("premises"), dict):  # the domain is part of what the premises say: the teacher re-confirms
            taught.setdefault(question["function"], []).append(question["id"])
    else:
        call = _call(question["derived"]["call"] if question["kind"] == "confirm" else question["call"], node["function"])
        lines, doc = _authored(question, answer, call) if call else (None, "")
        if lines is None:
            return "bad_value"
        name = _free_name(f"test_{node['function']}_answer_{question['id']}", _test_names(new))
        test["source"] = test["source"].rstrip() + "\n\n\n" + _test_source(name, doc, lines) + "\n"
        outcome = _taught(question, answer)
        if outcome is not None and isinstance(node.get("premises"), dict):
            code, stated = premises.with_answer(new, question["function"], question["id"], call, outcome, doc)
            if code != "added":
                return "unbound" if code == "unbound" else "bad_value"
            node["premises"] = contracts._find(stated, question["function"])[0]["premises"]
            taught.setdefault(question["function"], []).append(question["id"])
    if question["kind"] == "confirm":
        _drop_derived(test, question["derived"])
    return "ok"


def _question_ok(question: object, functions: set) -> bool:
    """One question in its shape, about a function of the contract. A fence (``_fences``) takes no call and no derived
    test: its ``mutant_id``, ``verdict_class`` and ``meaning`` are strings, and its ``witness`` is present and is a
    witness fact or None (``residual._is_witness_fact``). An ask or a confirm names its call, and a confirm its derived test."""
    if not (isinstance(question, dict) and isinstance(question.get("id"), str) and _QID.fullmatch(question["id"])
            and question.get("function") in functions):
        return False
    if question.get("kind") == "fence":
        return (isinstance(question.get("mutant_id"), str) and isinstance(question.get("verdict_class"), str)
                and isinstance(question.get("meaning"), str) and "witness" in question
                and _is_witness_fact(question["witness"]))
    return (question.get("kind") in TAKES and isinstance(question.get("call"), str)
            and (question["kind"] == "ask" or isinstance(question.get("derived"), dict)))


def _questions_ok(contract: dict, asked: object) -> bool:
    """Questions in their shape, each about a function of this contract (``_question_ok``)."""
    if not isinstance(asked, dict) or asked.get("format") != QUESTIONS_FORMAT or not isinstance(asked.get("questions"), list):
        return False
    functions = set(contracts.call_order(contract))
    return all(_question_ok(question, functions) for question in asked["questions"])


def _answers_ok(given: object) -> bool:
    return (
        isinstance(given, dict) and given.get("format") == ANSWERS_FORMAT and isinstance(given.get("answers"), list)
        and all(isinstance(a, dict) and isinstance(a.get("id"), str) for a in given["answers"])
        and ("confirmer" not in given or contracts._identity_ok(given["confirmer"]))
    )


def teacher_identity(answers: dict) -> dict | None:
    """The recorded answering person or model identity, copied; None when absent or malformed.

    Identity is never inferred from file contents. Whether a recorded identity is independent of the premises'
    author remains ``premises.confirm``'s decision.
    """
    identity = answers.get("confirmer")
    return copy.deepcopy(identity) if isinstance(identity, dict) and contracts._identity_ok(identity) else None


def apply_answers(contract: dict, questions: dict, answers: dict) -> tuple:
    """The next contract revision (pure): ``("revised", next)`` with each answer written back as an authored intent
    test or a domain, each confirmed derived test made authored, the filled cells kept, and the revision referencing
    the snapshot it revises; or ``(code, contract)``: ``digest_mismatch`` · ``unknown_question:<id>`` ·
    ``unanswered:<id>`` · ``bad_value:<id>`` · ``bad_domain:<id>`` · a contract verdict.

    Each answer, in the questions' order:
      intended, expected  an authored intent test appended to the function's ``intent_test.source``, named
                          ``test_<function>_answer_<qid>`` (with ``_<k>`` when that name is taken), asserting the call's
                          value as observed or given, or the exception it raised as observed (its class by name, and
                          its message when one was observed); and the premise the answer states, for that call alone
                          (``premises.with_answer``: a point rule, or a relation silent everywhere else). Premises
                          confirmed independently (``premises.state`` ``known``) are confirmed again, ``by`` the prior
                          confirmer followed by ``; answer <qid> by the teacher``, with the answering teacher as the
                          confirmer (``teacher_identity``): the answer is the teacher's word, and the rest was already
                          confirmed;
      confirmed           the derived test, written as such an authored test, leaves ``derived``;
      rejected            the derived test leaves ``derived``, replaced by an authored test of the teacher's value;
      outside_domain      the function's ``domain`` becomes the one given, or ``(<old>) and (<given>)`` when one is
                          declared; for a confirm, the derived test leaves ``derived`` too, since the judge's reading
                          outside the domain decides nothing.
    The cells stay as filled: the next play checks the kept code against the new obligations, and Detective's typed
    decision reissues it where they fail. ``revises`` is ``contract_digest`` of ``contract``, as ``seat --revises``
    records it, so admission can tell a replacement from a first placement. ``contract`` is never changed.

    Codes, checked in this order: ``bad_questions`` / ``bad_answers`` (not in their shape: a format, a question
    without an id ``q<i>``, a kind, a function of this contract or a call, a confirm without its derived test) ·
    ``digest_mismatch`` (the questions or the answers were not asked of this snapshot) ·
    ``premises:unattested`` (the answers do not record who answered, so nothing is revised) · ``unbound:<id>`` (an answered
    call that cannot be stated as a premise: it does not bind to the parameters as literals of their declared types) ·
    ``unknown_question:<id>`` (an
    answer to no question, or a confirm of a derived test the contract does not hold) · ``unanswered:<id>`` (no
    single answer of a kind the question takes, ``TAKES``; or any fence, which is not applied yet, docs/BUILD.md §B3)
    · ``bad_value:<id>`` (a value that is not a Python literal,
    an observed outcome that cannot be asserted, or a call that is not of the question's function) ·
    ``bad_domain:<id>`` (a domain ``contract._domain_ok`` refuses) · ``premises:not_independent:<id>`` (the answers
    name as their confirmer the call that wrote the premises: ``premises.confirm``) · the revision's own
    ``contract_verdict``."""
    if not _questions_ok(contract, questions):
        return "bad_questions", contract
    if not _answers_ok(answers):
        return "bad_answers", contract
    digest = contracts.contract_digest(contract)
    if questions.get("contract_digest") != digest or answers.get("contract_digest") != digest:
        return "digest_mismatch", contract
    teacher = teacher_identity(answers)
    if teacher is None:
        return "premises:unattested", contract
    asked = {q["id"]: q for q in questions["questions"]}
    given: dict = {}
    for answer in answers["answers"]:
        if answer["id"] not in asked:
            return f"unknown_question:{answer['id']}", contract
        given.setdefault(answer["id"], []).append(answer)
    for question in questions["questions"]:
        replies = given.get(question["id"], [])
        # A fence is not applied yet (docs/BUILD.md §B3): it is unanswered whatever its reply, and TAKES names no fence kind.
        if question["kind"] == "fence" or len(replies) != 1 or replies[0].get("kind") not in TAKES[question["kind"]]:
            return f"unanswered:{question['id']}", contract
    new = copy.deepcopy(contract)
    added: dict = {}
    taught: dict = {}
    for question in questions["questions"]:
        code = _apply(new, question, given[question["id"]][0], added, taught)
        if code != "ok":
            return f"{code}:{question['id']}", contract
    for function, qids in taught.items():
        if premises.state(contract, function) != "known":
            continue  # nothing else was confirmed: the teacher confirms the whole when they confirm it
        prior = contracts._find(contract, function)[0]["premises"]["confirmation"]["by"]
        code, new = premises.confirm(new, function, prior + "".join(f"; answer {qid} by the teacher" for qid in qids), teacher)
        if code != "confirmed":
            return f"{code}:{qids[0]}", contract
    new["revises"] = digest
    verdict = contracts.contract_verdict(new)
    if verdict != "ok":
        return verdict, contract
    return "revised", new


def answer_command(contract_path: Path, questions_path: Path, answers_path: Path, out_path: Path) -> int:
    """``answer CONTRACT QUESTIONS ANSWERS --out NEXT``: the teacher's answers written into the next revision
    (``apply_answers``). The code is printed; on ``revised`` the revision lands at ``NEXT`` and each answer is printed
    with its kind and function. ``line NEXT`` resumes from it. Exit codes: 0 revised · 1 refused (nothing is
    written) · 2 unreadable (a file that cannot be read as JSON)."""
    try:
        current, asked, given = (json.loads(Path(p).read_text()) for p in (contract_path, questions_path, answers_path))
    except (OSError, ValueError):
        print("unreadable")
        return 2
    code, revised = apply_answers(current, asked, given)
    print(code)
    if code != "revised":
        return 1
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(revised, indent=1, ensure_ascii=False))
    functions = {q["id"]: q["function"] for q in asked["questions"]}
    for answer in given["answers"]:
        print(f"  {answer['id']}\t{answer['kind']}\t{functions[answer['id']]}")
    return 0
