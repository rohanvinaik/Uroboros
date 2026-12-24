"""Source-bound compiler-local rendering into the unchanged observer language.

Frozen stage-23 interface:
``prepare(unit, qualname, source) -> dict`` returns status ``prepared``, exact
original ``source``, actual ``rendered_source`` and an ``attestation``; or status
``refused`` with a named ``observer_bindings:*`` code. No execution occurs here.
``validate(unit, qualname, representation) -> dict`` recomputes the entire
prepared representation and returns an independent copy, or raises
ValueError('observer_bindings:attestation_invalid'). Claims cannot authorize names.
``policy_identity() -> dict`` binds this renderer, design allocator, catalogue and
contract-fill module bytes plus explicit policy constants for runtime cache scope.

The attestation records format, contract digest, target, exact original/rendered
source SHA256 and per-function allocator/scaffold identities and injective rename
maps. Public source is unchanged. Syntax errors remain unchanged for the real
compiler to diagnose. Identity rendering accepts a canonical dict and a nonempty
target label, so closed language probes need no project correctness oracle. Full
contract validation is required for any binding attestation. A private local is
eligible only when the declared design
reproduces a supported deterministic compiler allocation, its template equals the
catalogue expansion under the exact fixed interface, and the experiment function
matches that scaffold after recovering and admitting its typed holes through
ordinary contract.fill. The historical private allocator is reconstructed, never
trusted from a prefix or a supplied record. Current public allocation is unchanged.

Only verified local Name nodes are renamed; replacement identifiers are absent
from the whole experiment. No function, argument, attribute, free private name,
nested scope, dynamic binding or arbitrary Python alpha-normalization is admitted.
The normal observer still owns grammar, sandbox, resource bounds and observations;
the destination premises still own behavioral decisions. This representation is
provenance, not a correctness judgment. Original contracts and sources are never
mutated. Executed-source/runtime identity, rather than unrendered text alone,
must identify any observation cached by a consumer.
"""

from __future__ import annotations

import ast
import copy
import hashlib
from pathlib import Path

from . import archetypes, design
from . import contract as contracts
from .repair import candidate_key

FORMAT = 'uroboros.observer-bindings/1'
_INVALID = (KeyError, TypeError, ValueError, AttributeError, SyntaxError, RecursionError)


def _sha(source: str) -> str:
    return hashlib.sha256(source.encode()).hexdigest()


def policy_identity() -> dict:
    """Conservative preprocessing scope; no changed compiler silently reuses a fact."""
    root = Path(__file__).parent
    modules = {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
               for name in ('observer_bindings.py', 'design.py', 'archetypes.py', 'contract.py')}
    return {'format': FORMAT, 'module_sha256': modules,
            'allocation': copy.deepcopy(design.ALLOCATION_POLICY),
            'historical_allocation': copy.deepcopy(design.HISTORICAL_ALLOCATION),
            'catalogue_digest': _sha(candidate_key(archetypes.CATALOG)), 'supported': list(design.SUPPORTED),
            'literals': copy.deepcopy(design.LITERALS), 'arities': list(design.ARITIES)}


def _private(name: str) -> bool:
    return name.startswith('_') or '__' in name


def _identifiers(tree: ast.AST) -> set[str]:
    """All lexical identifiers, including names not bound by the candidate body."""
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.keyword) and node.arg is not None:
            names.add(node.arg)
        elif isinstance(node, ast.alias):
            names.add(node.asname or node.name)
    return names


def _plain_definition(node: dict, qualname: str) -> ast.FunctionDef:
    status, definition = contracts._function_def(node, qualname)
    if status != 'ok' or node.get('objects'):
        raise ValueError('observer_bindings:declaration_unsupported')
    # Contract metadata is not executable source; reflection is not an observer capability.
    definition.body = definition.body[1:]
    return definition


def _match(pattern: object, actual: object, marks: dict[str, str], holes: dict) -> bool:
    """Match fixed AST fields exactly, collecting only declared expression slots."""
    if isinstance(pattern, ast.Name) and pattern.id in marks:
        if not isinstance(actual, ast.expr):
            return False
        slot = marks[pattern.id]
        status, encoded = contracts.json_from_ast(actual)
        if status != 'ok' or (slot in holes and candidate_key(holes[slot]) != candidate_key(encoded)):
            return False
        holes[slot] = encoded
        return True
    if type(pattern) is not type(actual):
        return False
    if isinstance(pattern, ast.AST) and isinstance(actual, ast.AST):
        return all(_match(getattr(pattern, field), getattr(actual, field), marks, holes) for field in pattern._fields)
    if isinstance(pattern, list) and isinstance(actual, list):
        return len(pattern) == len(actual) and all(_match(left, right, marks, holes) for left, right in zip(pattern, actual, strict=True))
    return pattern == actual


def _admitted_body(unit: dict, qualname: str, definition: ast.FunctionDef, scaffold: dict) -> None:
    """Recover holes and verify the exact source through the ordinary writer boundary."""
    template = scaffold['template']
    if template.get('choices') or any(kind != 'expr' for kind in template['holes'].values()):
        raise ValueError('observer_bindings:scaffold_unsupported')
    marks = {f'__observer_hole_{index}__': slot for index, slot in enumerate(template['holes'])}
    marked = {'holes': {slot: {'_type': 'Name', 'id': mark, 'ctx': 'Load'} for mark, slot in marks.items()}}
    code, cells = contracts._expand_template(template, marked)
    if code != 'expanded':
        raise ValueError('observer_bindings:scaffold_unattested')
    node = contracts._find(unit, qualname)[0]
    pattern = _plain_definition({**node, **cells}, qualname)
    holes: dict = {}
    if not _match(pattern, definition, marks, holes) or set(holes) != set(template['holes']):
        raise ValueError('observer_bindings:source_scaffold_mismatch')
    unwritten = copy.deepcopy(unit)
    target = contracts._find(unwritten, qualname)[0]
    target.update(signature=None, code=None)
    status, filled = contracts.fill(unwritten, qualname, {'holes': holes})
    if status != 'filled':
        raise ValueError('observer_bindings:fill:' + status)
    admitted = _plain_definition(contracts._find(filled, qualname)[0], qualname)
    if ast.dump(admitted) != ast.dump(definition):
        raise ValueError('observer_bindings:source_fill_mismatch')


def _renames(bindings: list[str], occupied: set[str]) -> dict[str, str]:
    mapping = {}
    for binding in bindings:
        if not _private(binding):
            continue
        index = 0
        while f'observer_local_{index}' in occupied:
            index += 1
        replacement = f'observer_local_{index}'
        occupied.add(replacement)
        mapping[binding] = replacement
    return mapping


def _render_private(unit: dict, qualname: str, tree: ast.Module) -> list[dict]:
    """Rename verified compiler locals in their own flat function scope only."""
    available = {node['function']: name for name, kind, node, _ in contracts.elements(unit)
                 if kind == 'function' and (name == qualname or name.startswith(qualname + '.'))}
    occupied = _identifiers(tree)
    proofs = []
    for statement in tree.body:
        private = {name for name in _identifiers(statement) if _private(name)}
        if not private:
            continue
        if not isinstance(statement, ast.FunctionDef) or statement.name not in available:
            raise ValueError('observer_bindings:private_unattested')
        function = available[statement.name]
        scaffold = design.binding_scaffold(unit, function)
        if isinstance(scaffold, str):
            raise TypeError(scaffold)
        if not private <= set(scaffold['bindings']):
            raise ValueError('observer_bindings:private_unattested')
        _admitted_body(unit, function, statement, scaffold)
        mapping = _renames(scaffold['bindings'], occupied)
        for node in ast.walk(statement):
            if isinstance(node, ast.Name) and node.id in mapping:
                node.id = mapping[node.id]
        proofs.append({'function': function, 'allocator': scaffold['allocator'],
                       'scaffold_digest': scaffold['scaffold_digest'], 'renames': mapping})
    return proofs


def _prepared(unit: dict, qualname: str, source: str, rendered: str, bindings: list[dict]) -> dict:
    return {'status': 'prepared', 'source': source, 'rendered_source': rendered,
            'attestation': {'format': FORMAT, 'contract_digest': contracts.contract_digest(unit),
                            'target': qualname, 'source_sha256': _sha(source),
                            'rendered_sha256': _sha(rendered), 'bindings': bindings}}


def prepare(unit: dict, qualname: str, source: str) -> dict:
    """Produce a source-bound rendering; never execute or trust an asserted allowlist."""
    try:
        candidate_key(unit)
        if not isinstance(unit, dict) or type(qualname) is not str or not qualname:
            raise ValueError('observer_bindings:contract_invalid')
        if type(source) is not str:
            raise ValueError('observer_bindings:source_invalid')
        try:
            tree = ast.parse(source)
        except (SyntaxError, ValueError):
            return _prepared(unit, qualname, source, source, [])
        if any(isinstance(node, ast.Attribute) and _private(node.attr) for node in ast.walk(tree)):
            raise ValueError('observer_bindings:private_attribute')
        bindings = _render_private(unit, qualname, tree) if any(_private(name) for name in _identifiers(tree)) else []
        rendered = ast.unparse(ast.fix_missing_locations(tree)) if bindings else source
        return _prepared(unit, qualname, source, rendered, bindings)
    except _INVALID as exc:
        return {'status': 'refused', 'code': str(exc) if str(exc).startswith('observer_bindings:') else 'observer_bindings:input_invalid'}


def validate(unit: dict, qualname: str, representation: object) -> dict:
    """Recompute every provenance field under the exact contract and original source."""
    try:
        candidate_key(representation)
        if not isinstance(representation, dict) or representation.get('status') != 'prepared':
            raise ValueError
        expected = prepare(unit, qualname, representation['source'])
        if expected['status'] != 'prepared' or candidate_key(expected) != candidate_key(representation):
            raise ValueError
        return copy.deepcopy(expected)
    except _INVALID as exc:
        raise ValueError('observer_bindings:attestation_invalid') from exc
