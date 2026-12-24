"""Finite alternative constructions under unchanged parent intent.

Frozen API:
  choice_form(contract, qualname) -> JSON schema | named refusal string.
  propose(contract, qualname, evidence, model_key, *, chat=None) -> result dict
    containing the actual local_calls.ask record under ``call`` and its proposed
    ``selection``; no model invocation when readiness or form construction fails.
  apply(contract, qualname, selection) -> {outcome: proposed|refused,
    contract: independent revised dict|None, residuals: [{code, ...}], basis,
    revision}. Refusals never return a changed contract.
  construction_key(contract) -> stable construction digest, independent of filled
    bodies and descriptive archetype metadata; malformed contracts raise ValueError.
  binding_scaffold(contract, qualname) -> verified scaffold dict | named refusal.
    Reconstruct the current or historical deterministic local allocation and exact
    catalogue template; metadata alone never attests a compiler binding. This
    structural reader neither changes a construction nor judges its behavior.

Selection is exactly {shape, params}. ``shape='abstain', params={}`` is explicit
abstention. Other shapes come only from the current archetypes.CATALOG. An arg
parameter chooses an actual function parameter; a names parameter chooses a
bounded unpacking arity (1..3, scan_merge fields fixed at 2); a literal parameter
chooses one typed label for None/False/True/-1/0/1/empty str/list/dict. All local
names are deterministic public ``design_<parameter>_<index>`` harness allocations,
never model choices. The allocation policy is included in the design basis;
indices select the first unused nonnegative value among protected/current names.
Existing private names and historical constructions are never renamed. Catalogue
patterns/rows and unknown kinds are explicitly unsupported; fixed catalogue
locals that collide with protected bindings are unavailable, never renamed.
The whole finite selection is enforced by an enum, with at most 256 alternatives.
The shared family omits a selection only when scaffold_applicability derives a
fixed pre-hole contradiction on its bounded, domain-admitted string witness.
Unknown applicability leaves the choice available. Exact exclusions retain the
selection, structural warrant and fresh confirmed-premise judgment; they neither
generalize a failed fill nor alter historical scaffold reconstruction.

Only target signature/code/ast_template/archetype may change. The new target is
unwritten and its template preserves the exact original signature, including
annotations, defaults and parameter kinds. All intent, confirmed premises,
domain, tests (authored and derived), objects, imports and dependencies remain
byte-for-byte JSON values. The original contract is never mutated. Readiness
and authoring checks run before proposing and on the resulting stored contract.
A repeat construction returns design:no_change even when its code was filled.
Typed identities use repair.candidate_key, scoped to the whole current contract,
target, catalogue and this policy; revisions record construction identities.

This is an untrusted construction proposal, never a correctness or confirmation
judgment, helper decomposition, or project controller. The parent must consume
it and run the ordinary coding/admission path. Existing seat_form re-expands
archetypes with a generic signature; use the returned stored contract directly
until that separate re-seating boundary preserves exact signatures.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import itertools
import json

from . import archetypes, local_calls, premises, repair, scaffold_applicability
from . import contract as contracts

SUPPORTED = ('scan_merge', 'fold', 'filter_map', 'guard_then_compute', 'search_first', 'collect_mapping')
LITERALS = {'none': None, 'false': False, 'true': True, 'minus_one': -1, 'zero': 0, 'one': 1,
            'empty_str': '', 'empty_list': [], 'empty_dict': {}}
ARITIES = (1, 2, 3)
MAX_CHOICES = 256
CHANGED_FIELDS = ('signature', 'code', 'ast_template', 'archetype')
ABSTAIN = {'shape': 'abstain', 'params': {}}
ALLOCATION_POLICY = {'format': 'uroboros.design-local-allocation/1', 'prefix': 'design_',
                     'collision': 'first_unused_nonnegative_index'}
HISTORICAL_ALLOCATION = {'format': 'uroboros.design-local-allocation/legacy-private', 'prefix': '_design_',
                         'collision': 'first_unused_nonnegative_index'}


def _digest(value):
    return hashlib.sha256(repair.candidate_key(value).encode()).hexdigest()


def construction_key(contract):
    """Construction-only identity; filled target bodies do not identify a design.

    Scoped by module path and function names, not a reusable correctness judgment.
    A template owns its fixed signature before and after filling. Unbound functions
    use their declared signature. Archetype metadata describes the scaffold but
    cannot make an identical scaffold a new construction. Invalid/non-JSON
    contracts raise ValueError.
    """
    try:
        repair.candidate_key(contract)
        if contracts.contract_verdict(contract) != 'ok':
            raise ValueError('design:contract_invalid')
        functions = []
        for name, kind, node, _lineage in contracts.elements(contract):
            if kind == 'function':
                template = node.get('ast_template')
                signature = template.get('signature') if isinstance(template, dict) else node.get('signature')
                functions.append({'function': name, 'signature': signature, 'template': template})
        return _digest({'format': 'uroboros.design-construction/1', 'path': contract['path'], 'functions': functions})
    except (KeyError, TypeError, ValueError, RecursionError):
        raise ValueError('design:contract_invalid') from None


def _refused(code, basis=None, **detail):
    return {'outcome': 'refused', 'contract': None, 'residuals': [{'code': code, **detail}],
            'basis': basis, 'revision': None}


def _readiness(unit, *, check_scaffolds=True):
    for name in contracts.call_order(unit):
        state = premises.state(unit, name)
        if state != 'known':
            return [{'code': state, 'function': name}]
    return [{'code': slip['code'], 'function': slip['function'], 'detail': slip['detail']}
            for slip in contracts._authoring_slips(unit, check_scaffolds=check_scaffolds)]


def _protected_names(unit, arguments):
    names = set(arguments)
    for _qualified, kind, node, _lineage in contracts.elements(unit):
        names.add(node[kind])
    imports = [contracts._parse_import(source) for source in [*unit['imports'], *unit.get('test_imports', [])]]
    imports += [contracts.ast_from_json(node, 'stmt')[1] for node in unit.get('added_imports', [])]
    for statement in imports:
        if not isinstance(statement, (ast.Import, ast.ImportFrom)):
            continue
        for alias in statement.names:
            if alias.name == '*':
                raise ValueError('design:star_import')
            names.add(alias.asname or (alias.name.split('.')[0] if isinstance(statement, ast.Import) else alias.name))
    return names


def _context(unit, qualname):
    try:
        repair.candidate_key(unit)
        verdict = contracts.contract_verdict(unit)
        if verdict != 'ok':
            return _refused('design:contract_invalid', detail=verdict)
        if not isinstance(qualname, str) or not qualname:
            return _refused('design:unknown_target')
        node, kind, _lineage = contracts._find(unit, qualname)
        if kind != 'function':
            return _refused('design:unknown_target')
        signature = node.get('signature')
        template_signature = (node.get('ast_template') or {}).get('signature')
        if signature is not None and template_signature is not None and repair.candidate_key(signature) != repair.candidate_key(template_signature):
            return _refused('design:signature_conflict')
        signature = signature if signature is not None else template_signature
        if not isinstance(signature, dict) or contracts._signature_verdict(signature) != 'ok':
            return _refused('design:signature_unfixed')
        args = contracts.ast_from_json(signature['args'], 'arguments')[1]
        arguments = [argument.arg for argument in [*args.posonlyargs, *args.args, args.vararg, *args.kwonlyargs, args.kwarg] if argument is not None]
        basis = _digest({'format': 'uroboros.design-basis/1', 'contract': unit, 'target': qualname,
                         'catalogue': archetypes.CATALOG, 'supported': list(SUPPORTED), 'literals': LITERALS,
                         'arities': list(ARITIES), 'max_choices': MAX_CHOICES,
                         'allocation_policy': ALLOCATION_POLICY,
                         'applicability_policy': scaffold_applicability.POLICY})
        findings = _readiness(unit, check_scaffolds=False)
        if findings:
            return _refused('design:unready', basis, findings=findings)
        return {'outcome': 'ready', 'basis': basis, 'node': node, 'signature': copy.deepcopy(signature),
                'arguments': arguments, 'protected': _protected_names(unit, arguments),
                'contract': unit, 'qualname': qualname}
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        code = str(exc) if str(exc).startswith('design:') else 'design:input_invalid'
        return _refused(code)
    except OSError as exc:
        return _refused('design:readiness_unavailable', error=type(exc).__name__)


def _fixed_locals(name):
    """Read bindings from this catalogue's own source, never arbitrary user Python."""
    values, allocated = {}, set()
    for parameter, kind in archetypes.CATALOG[name]['params'].items():
        placeholder = '_design_probe_' + parameter
        if kind in ('arg', 'name'):
            values[parameter] = placeholder
            allocated.add(placeholder)
        elif kind == 'names':
            values[parameter] = [placeholder]
            allocated.add(placeholder)
        elif kind == 'literal':
            values[parameter] = None
        else:
            raise ValueError('design:unsupported_parameter:' + kind)
    code, source, _notes = archetypes._substituted(name, values)
    if code != 'ok':
        raise ValueError('design:catalogue_invalid:' + code)
    stored = {node.id for node in ast.walk(ast.parse(source))
              if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del))}
    return stored - allocated


def _applicability(context, selection):
    """Check the same catalogue expansion apply uses; historical readers bypass it."""
    code, template = archetypes.expand(_parameters(selection, context), context['node'])
    if code != 'expanded':
        return {'status': 'unresolved', 'code': 'scaffold:expansion_unavailable', 'basis': None, 'warrant': None}
    template['signature'] = copy.deepcopy(context['signature'])
    return scaffold_applicability.assess(context['contract'], context['qualname'], template)


def _family(context):
    selections, excluded = [copy.deepcopy(ABSTAIN)], []
    for name, entry in archetypes.CATALOG.items():
        kinds = set(entry['params'].values())
        unsupported = sorted(kinds - {'arg', 'name', 'names', 'literal'})
        if unsupported or name not in SUPPORTED:
            excluded.append({'shape': name, 'code': 'design:unsupported_catalogue', 'parameter_kinds': unsupported})
            continue
        try:
            clashes = _fixed_locals(name) & context['protected']
        except (ValueError, SyntaxError) as exc:
            excluded.append({'shape': name, 'code': 'design:catalogue_invalid', 'detail': str(exc)})
            continue
        if clashes:
            excluded.append({'shape': name, 'code': 'design:local_collision', 'names': sorted(clashes)})
            continue
        fields, choices = [], []
        for parameter, kind in entry['params'].items():
            if kind == 'name':
                continue
            fields.append(parameter)
            choices.append(context['arguments'] if kind == 'arg' else list(LITERALS) if kind == 'literal'
                           else [2] if name == 'scan_merge' and parameter == 'fields' else list(ARITIES))
        if any(not values for values in choices):
            excluded.append({'shape': name, 'code': 'design:no_argument'})
            continue
        for values in itertools.product(*choices):
            selection = {'shape': name, 'params': dict(zip(fields, values, strict=True))}
            applicability = _applicability(context, selection)
            if applicability['status'] == 'ruled_out':
                excluded.append({'shape': name, 'selection': selection, 'code': applicability['code'],
                                 'applicability': applicability})
                continue
            selections.append(selection)
            if len(selections) > MAX_CHOICES:
                return None, [{'code': 'design:choice_bound', 'maximum': MAX_CHOICES}]
    return selections, excluded


def choice_form(contract, qualname):
    """A finite whole-selection schema; no free-form code, names or authority fields."""
    context = _context(contract, qualname)
    if context['outcome'] != 'ready':
        return context['residuals'][0]['code']
    selections, excluded = _family(context)
    return {'enum': selections} if selections is not None else excluded[0]['code']


def _parameters(selection, context):
    return _allocated_parameters(selection, context, ALLOCATION_POLICY['prefix'])


def _allocated_parameters(selection, context, prefix):
    """Reproduce one declared compiler allocator, with no arbitrary name input."""
    name, chosen = selection['shape'], selection['params']
    used = set(context['protected']) | _fixed_locals(name)
    parameters = {'args': list(context['arguments'])}
    for parameter, kind in archetypes.CATALOG[name]['params'].items():
        if kind == 'arg':
            parameters[parameter] = chosen[parameter]
        elif kind == 'literal':
            parameters[parameter] = copy.deepcopy(LITERALS[chosen[parameter]])
        else:
            width = chosen[parameter] if kind == 'names' else 1
            names = []
            stem = prefix + parameter + '_'
            for _ in range(width):
                index = 0
                while stem + str(index) in used:
                    index += 1
                local = stem + str(index)
                names.append(local)
                used.add(local)
            parameters[parameter] = names if kind == 'names' else names[0]
    return {'name': name, 'params': parameters}


def _declared_selection(archetype, arguments):
    """Invert finite design parameters before requiring a complete allocator round trip."""
    if not isinstance(archetype, dict) or set(archetype) != {'name', 'params'}:
        raise ValueError('observer_bindings:construction_unattested')
    name, params = archetype['name'], archetype['params']
    if not isinstance(name, str) or name not in SUPPORTED or not isinstance(params, dict):
        raise ValueError('observer_bindings:construction_unattested')
    specification = archetypes.CATALOG[name]['params']
    if set(params) != {'args', *specification} or params['args'] != arguments:
        raise ValueError('observer_bindings:allocation_unattested')
    chosen = {}
    for parameter, kind in specification.items():
        value = params[parameter]
        if kind == 'arg':
            if value not in arguments:
                raise ValueError('observer_bindings:allocation_unattested')
            chosen[parameter] = value
        elif kind == 'names':
            if not isinstance(value, list) or len(value) not in ARITIES or (name == 'scan_merge' and len(value) != 2):
                raise ValueError('observer_bindings:allocation_unattested')
            chosen[parameter] = len(value)
        elif kind == 'literal':
            label = next((key for key, literal in LITERALS.items() if repair.candidate_key(literal) == repair.candidate_key(value)), None)
            if label is None:
                raise ValueError('observer_bindings:allocation_unattested')
            chosen[parameter] = label
    return {'shape': name, 'params': chosen}


def _binding_context(contract, qualname):
    """Read a structurally valid target and its exact fixed signature, without a judge."""
    repair.candidate_key(contract)
    if contracts.contract_verdict(contract) != 'ok' or not isinstance(qualname, str):
        raise ValueError('observer_bindings:contract_invalid')
    node, kind, _ = contracts._find(contract, qualname)
    if kind != 'function':
        raise ValueError('observer_bindings:unknown_target')
    template = node.get('ast_template')
    if not isinstance(template, dict):
        raise TypeError('observer_bindings:construction_unattested')
    signature = template.get('signature')
    if contracts._signature_verdict(signature) != 'ok':
        raise ValueError('observer_bindings:signature_unfixed')
    if node.get('signature') is not None and repair.candidate_key(node['signature']) != repair.candidate_key(signature):
        raise ValueError('observer_bindings:signature_conflict')
    args = contracts.ast_from_json(signature['args'], 'arguments')[1]
    arguments = [argument.arg for argument in [*args.posonlyargs, *args.args, args.vararg, *args.kwonlyargs, args.kwarg] if argument is not None]
    return node, {'arguments': arguments, 'protected': _protected_names(contract, arguments)}


def binding_scaffold(contract, qualname):
    """Recompute scaffold and allocator evidence without trusting a provenance claim."""
    try:
        node, context = _binding_context(contract, qualname)
        selection = _declared_selection(node.get('archetype'), context['arguments'])
        if _fixed_locals(selection['shape']) & context['protected']:
            return 'observer_bindings:local_collision'
        allocator = next((policy for policy in (ALLOCATION_POLICY, HISTORICAL_ALLOCATION)
                          if repair.candidate_key(_allocated_parameters(selection, context, policy['prefix'])) == repair.candidate_key(node['archetype'])), None)
        if allocator is None:
            return 'observer_bindings:allocation_unattested'
        code, expanded = archetypes.expand(node['archetype'], node)
        if code != 'expanded':
            return 'observer_bindings:scaffold_unattested'
        template = node['ast_template']
        expanded['signature'] = copy.deepcopy(template['signature'])
        if repair.candidate_key(expanded) != repair.candidate_key(template):
            return 'observer_bindings:scaffold_unattested'
        params, allocated = node['archetype']['params'], []
        for parameter, kind in archetypes.CATALOG[selection['shape']]['params'].items():
            if kind == 'name':
                allocated.append(params[parameter])
            elif kind == 'names':
                allocated.extend(params[parameter])
        return {'allocator': copy.deepcopy(allocator), 'template': copy.deepcopy(template),
                'scaffold_digest': _digest(template), 'bindings': allocated}
    except (KeyError, TypeError, ValueError, SyntaxError, RecursionError, AttributeError) as exc:
        return str(exc) if str(exc).startswith('observer_bindings:') else 'observer_bindings:construction_unattested'


def _authority(unit, qualname):
    protected = copy.deepcopy(unit)
    node = contracts._find(protected, qualname)[0]
    for field in CHANGED_FIELDS:
        node.pop(field, None)
    return repair.candidate_key(protected)


def apply(contract, qualname, selection):
    """Replace only a target's construction, leaving all authority exactly intact."""
    context = _context(contract, qualname)
    if context['outcome'] != 'ready':
        return context
    basis = context['basis']
    try:
        key = repair.candidate_key(selection)
    except ValueError:
        return _refused('design:selection_invalid', basis)
    if key == repair.candidate_key(ABSTAIN):
        return _refused('design:abstained', basis)
    selections, excluded = _family(context)
    if selections is None:
        return _refused('design:choice_bound', basis, exclusions=excluded)
    if key not in {repair.candidate_key(value) for value in selections}:
        shape = selection.get('shape') if isinstance(selection, dict) else None
        finding = next((item for item in excluded if item.get('shape') == shape
                        and ('selection' not in item or repair.candidate_key(item['selection']) == key)), None)
        return _refused(finding['code'] if finding else 'design:selection_invalid', basis, exclusions=[finding] if finding else [])
    try:
        archetype = _parameters(selection, context)
        code, template = archetypes.expand(archetype, context['node'])
        if code != 'expanded':
            return _refused('design:expansion_refused', basis, detail=code)
        template['signature'] = copy.deepcopy(context['signature'])
        revised = copy.deepcopy(contract)
        target = contracts._find(revised, qualname)[0]
        target.update(signature=None, code=None, ast_template=template, archetype=archetype)
        if _authority(revised, qualname) != _authority(contract, qualname):
            return _refused('design:authority_changed', basis)
        verdict = contracts.contract_verdict(revised)
        if verdict != 'ok':
            return _refused('design:contract_invalid', basis, detail=verdict)
        before, after = construction_key(contract), construction_key(revised)
        if before == after:
            return _refused('design:no_change', basis)
        findings = _readiness(revised)
        if findings:
            return _refused('design:unready', basis, findings=findings)
        revision = {'kind': 'catalogue_construction', 'standing': 'proposed', 'target': qualname,
                    'basis': basis, 'from': before, 'to': after, 'selection': copy.deepcopy(selection)}
        revision['id'] = _digest(revision)
        return {'outcome': 'proposed', 'contract': revised, 'residuals': [], 'basis': basis, 'revision': revision}
    except (KeyError, TypeError, ValueError, SyntaxError, RecursionError) as exc:
        return _refused('design:construction_invalid', basis, error=type(exc).__name__)
    except OSError as exc:
        return _refused('design:readiness_unavailable', basis, error=type(exc).__name__)


def propose(contract, qualname, evidence, model_key, *, chat=None):
    """One actual bounded selection call; a proposed result has already passed apply."""
    context = _context(contract, qualname)
    if context['outcome'] != 'ready':
        return {**context, 'call': None, 'selection': None}
    basis = context['basis']
    if not isinstance(evidence, dict):
        return {**_refused('design:evidence_invalid', basis), 'call': None, 'selection': None}
    try:
        repair.candidate_key(evidence)
    except ValueError:
        return {**_refused('design:evidence_invalid', basis), 'call': None, 'selection': None}
    selections, excluded = _family(context)
    if selections is None:
        return {**_refused('design:choice_bound', basis, exclusions=excluded), 'call': None, 'selection': None}
    if not isinstance(model_key, str) or model_key not in contracts.MODELS:
        return {**_refused('design:unknown_model', basis), 'call': None, 'selection': None}
    prompt = {
        'task': 'Choose an alternative existing construction for this fixed function, or abstain. This is a proposal, not a correctness judgment. Do not change intent, tests, premises, confirmation, signature or dependencies.',
        'boundary': 'Only catalogue scaffolding changes. No helpers, arbitrary code, regexes, table rows or new obligations. The harness allocates locals. Do not repeat the current construction.',
        'contract': contract, 'function': qualname, 'evidence': evidence, 'basis': basis,
        'catalogue': {name: {'doc': entry['doc'], 'params': entry['params']} for name, entry in archetypes.CATALOG.items() if name in SUPPORTED},
        'parameters': {'arg': 'choose an actual argument', 'names': 'choose unpacking arity; scan_merge uses pairs', 'literal_labels': LITERALS, 'name': 'allocated by harness'},
        'advisory_design_guidance': 'Use the existing template metadata and parent obligations to prefer catalogue primitives that make stated state and effects explicit. Avoid unnecessary shared state or interfaces. This guidance is advisory, not a measurement, score or additional gate.',
        'exclusions': excluded,
    }
    try:
        call = local_calls.ask(model_key, json.dumps(prompt, ensure_ascii=False), {'enum': selections}, 'design', chat=chat)
    except (KeyError, ValueError, OSError) as exc:
        return {**_refused('design:selection_fault', basis, error=type(exc).__name__), 'call': None, 'selection': None}
    selected = call.get('value')
    if call.get('outcome') != 'admitted':
        result = _refused('design:selection:' + str(call.get('outcome', 'missing')), basis)
    else:
        result = apply(contract, qualname, selected)
    return {**result, 'call': copy.deepcopy(call), 'selection': copy.deepcopy(selected), 'exclusions': excluded}
