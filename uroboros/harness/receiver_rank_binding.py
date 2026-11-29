"""License a bounded source substitution for an attested event-order contrast.

bind(source, class_name, entry, choose, reentry) recognizes one local ranking
idiom: iterate the active list, append (rank, other.index(item), item) keys,
sort by the first two components and select the third. It links direct list
storage, append and remove sites, and a typed formal feeding the rank key.
Other chooser effects and retry bookkeeping are not interpreted. This is a
candidate mapping, not a claim about every path or private runtime value.
Exact public replay and protected selection are the caller's responsibility.
"""

import ast

MAX_SOURCE_BYTES = 48_000


def _name(node):
    return node.id if isinstance(node, ast.Name) else None


def _attribute(node, owner):
    return node.attr if isinstance(node, ast.Attribute) and _name(node.value) == owner else None


def _literal(node, value):
    return isinstance(node, ast.Constant) and type(node.value) is type(value) and node.value == value


def _sub(node, index):
    return node.value if isinstance(node, ast.Subscript) and _literal(node.slice, index) else None


def _call(node, op, argc):
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == op
            and len(node.args) == argc and not node.keywords):
        return node.func.value
    return None


def _operations(fn, owner, field, op):
    return [n for n in ast.walk(fn) if _attribute(_call(n, op, 1), owner) == field]


def _assign(node):
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        return node.targets[0], node.value
    if isinstance(node, ast.AnnAssign):
        return node.target, node.value
    return None, None


def _formals(method):
    args = method.args
    if method.decorator_list or args.vararg or args.kwarg or args.kwonlyargs:
        raise ValueError('unsupported declaration')
    return {p.arg: ast.unparse(p.annotation) if p.annotation else None for p in args.posonlyargs + args.args}


def _local(method):
    # A nested scope, receiver rebinding or indirect control in these methods
    # defeats this small local binding analysis.
    params = _formals(method)
    if not params:
        raise ValueError('missing receiver')
    owner = next(iter(params))
    opaque = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Global, ast.Nonlocal,
              ast.Import, ast.ImportFrom, ast.Match, ast.NamedExpr, ast.Yield, ast.YieldFrom)
    for stmt in method.body:
        for parent in ast.walk(stmt):
            if (isinstance(parent, opaque) or isinstance(parent, ast.Call) and _attribute(parent.func, owner)
                    or isinstance(parent, ast.ExceptHandler) and parent.name == owner):
                raise ValueError('unsupported indirect effect')
            if any(_name(child) == owner and (
                not isinstance(child.ctx, ast.Load) or not isinstance(parent, ast.Attribute)
            ) for child in ast.iter_child_nodes(parent)):
                raise ValueError('receiver alias or rebinding')
    return owner, params


def _only_refs(method, owner, field, allowed):
    return {n for n in ast.walk(method) if _attribute(n, owner) == field} == set(allowed)


def _only_writes(method, name, allowed):
    return {n for n in ast.walk(method) if (
        isinstance(n, ast.Name) and n.id == name and not isinstance(n.ctx, ast.Load)
        or isinstance(n, ast.ExceptHandler) and n.name == name
    )} == set(allowed)


def _ranking(fn, owner, params):
    """Find a used second key, not just an incidental index or list read."""
    body = fn.body
    for li, loop in enumerate(body):
        if not isinstance(loop, ast.For):
            continue
        item, active = _name(loop.target), _attribute(loop.iter, owner)
        if not item or not active or item in params or not _only_writes(fn, item, [loop.target]):
            continue
        for append in ast.walk(loop):
            names = _name(_call(append, 'append', 1))
            if not names or names in params or names == item:
                continue
            triple = append.args[0]
            if not isinstance(triple, ast.Tuple) or len(triple.elts) != 3:
                continue
            rank, tie, identity = triple.elts
            original = _call(tie, 'index', 1)
            original_field = _attribute(original, owner)
            if not original_field or original_field == active or _name(identity) != item or _name(tie.args[0]) != item:
                continue
            if not (isinstance(rank, ast.Subscript) and isinstance(rank.slice, ast.Constant)
                    and type(rank.slice.value) is str and isinstance(rank.value, ast.Subscript)
                    and _name(rank.value.slice) == item):
                continue
            records = _attribute(rank.value.value, owner)
            if not records or records in {active, original_field}:
                continue
            inits = [target for s in body[:li] for target, value in [_assign(s)]
                     if _name(target) == names and isinstance(value, ast.List) and not value.elts]
            if len(inits) != 1 or not _only_writes(fn, names, inits):
                continue
            for si in range(li + 1, len(body)):
                expr = body[si]
                sort = expr.value if isinstance(expr, ast.Expr) else None
                if not (isinstance(sort, ast.Call) and isinstance(sort.func, ast.Attribute)
                        and sort.func.attr == 'sort' and _name(sort.func.value) == names
                        and not sort.args and len(sort.keywords) == 1 and sort.keywords[0].arg == 'key'):
                    continue
                key = sort.keywords[0].value
                if not (isinstance(key, ast.Lambda) and isinstance(key.body, ast.Tuple)
                        and len(key.body.elts) == 2 and len(key.args.args) == 1
                        and not (key.args.posonlyargs or key.args.kwonlyargs or key.args.defaults
                                 or key.args.vararg or key.args.kwarg)):
                    continue
                if [_name(_sub(e, i)) for i, e in enumerate(key.body.elts)] != [key.args.args[0].arg] * 2:
                    continue
                picked = [(target, value) for stmt in body[si + 1:] for target, value in [_assign(stmt)]
                          if _name(_sub(_sub(value, 2), 0)) == names and _name(target) not in {None, *params, item, names}]
                if len(picked) != 1:
                    continue
                target, value = picked[0]
                best = _name(target)
                remove = _operations(fn, owner, active, 'remove')
                if (not _only_writes(fn, best, [target]) or len(remove) != 1 or _name(remove[0].args[0]) != best
                        or not any(isinstance(s, ast.Return) and _name(s.value) == best for s in body[si + 1:])
                        or not _only_refs(fn, owner, active, [loop.iter, remove[0].func.value])
                        or not _only_refs(fn, owner, original_field, [original])):
                    continue
                # The key list cannot be escaped or populated elsewhere. Empty
                # checks and indexing are harmless; mutable primary reads aren't.
                parents = {child: n for n in ast.walk(fn) for child in ast.iter_child_nodes(n)}
                reads = (n for n in ast.walk(fn) if _name(n) == names and isinstance(n.ctx, ast.Load))
                if any(n not in {append.func.value, sort.func.value, _sub(_sub(value, 2), 0)}
                       and not (isinstance(parents[n], ast.UnaryOp) and isinstance(parents[n].op, ast.Not))
                       for n in reads):
                    continue
                yield {'current_entry': active, 'original_entry': original_field, 'nominal': records,
                       'rank_key': rank.slice.value, 'node': original}


def _fresh_lists(init, fields):
    owner, _ = _local(init)
    for field in fields:
        sites = [target for s in init.body for target, value in [_assign(s)]
                 if _attribute(target, owner) == field and isinstance(value, ast.List) and not value.elts]
        if len(sites) != 1 or not _only_refs(init, owner, field, sites):
            return False
    return True


def _enter(method, roles):
    owner, params = _local(method)
    items = [name for name, typ in params.items() if name != owner and typ == 'str']
    if len(items) != 1 or not _only_writes(method, items[0], []):
        return None
    item = items[0]
    for field in (roles['current_entry'], roles['original_entry']):
        calls = _operations(method, owner, field, 'append')
        if (len(calls) != 1 or _name(calls[0].args[0]) != item
                or not _only_refs(method, owner, field, [calls[0].func.value])):
            return None
    writes = [(s, value) for s in method.body for target, value in [_assign(s)]
              if isinstance(target, ast.Subscript) and _attribute(target.value, owner) == roles['nominal']
              and _name(target.slice) == item]
    if len(writes) != 1:
        return None
    store, record = writes[0]
    if name := _name(record):
        assignments = [(t, v) for s in method.body[:method.body.index(store)] for t, v in [_assign(s)]
                       if _name(t) == name]
        if len(assignments) != 1 or not _only_writes(method, name, [assignments[0][0]]):
            return None
        record = assignments[0][1]
    if not isinstance(record, ast.Dict) or not all(isinstance(k, ast.Constant) for k in record.keys):
        return None
    values = [value for key, value in zip(record.keys, record.values, strict=True) if _literal(key, roles['rank_key'])]
    rank = _name(values[0]) if len(values) == 1 else None
    if rank != owner and params.get(rank) == 'int' and _only_writes(method, rank, []):
        return {'identity': item, 'rank': rank}
    return None


def _reenter(method, roles):
    owner, params = _local(method)
    calls = _operations(method, owner, roles['current_entry'], 'append')
    if len(calls) != 1:
        return None
    append = calls[0]
    item = _name(append.args[0])
    if (item == owner or params.get(item) != 'str' or not _only_writes(method, item, [])
            or not _only_refs(method, owner, roles['current_entry'], [append.func.value])
            or not _only_refs(method, owner, roles['original_entry'], [])):
        return None
    # Confirm an append path to an affirmative return without interpreting
    # the surrounding conditions or the independent retry accounting.
    for node in ast.walk(method):
        for _, block in ast.iter_fields(node):
            if not isinstance(block, list):
                continue
            for i, stmt in enumerate(block):
                if isinstance(stmt, ast.Expr) and stmt.value is append:
                    terminal = next((s for s in block[i + 1:] if isinstance(s, (ast.Return, ast.Raise))), None)
                    if isinstance(terminal, ast.Return) and _literal(terminal.value, True):
                        return item
    return None


def _splice(source, node, field):
    if node.lineno != node.end_lineno:
        return None
    lines = source.encode().splitlines(keepends=True)
    line = lines[node.lineno - 1]
    spelling = node.attr.encode()
    start = node.end_col_offset - len(spelling)
    if line[start:node.end_col_offset] != spelling:
        return None
    lines[node.lineno - 1] = line[:start] + field.encode() + line[node.end_col_offset:]
    return b''.join(lines).decode()


def bind(source, class_name, entry, choose, reentry):
    """Return the unique local field mapping and exact operand splice, or None."""
    try:
        if len(source.encode()) > MAX_SOURCE_BYTES or len({entry, choose, reentry, '__init__'}) != 4:
            return None
        tree = ast.parse(source)
        cls, = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name]
        if cls.decorator_list or cls.keywords:
            return None
        methods = [n for n in cls.body if isinstance(n, ast.FunctionDef)]
        members = {n.name: n for n in methods}
        if len(members) != len(methods) or members.keys() & {'__getattribute__', '__getattr__', '__setattr__', '__new__'}:
            return None
        pick = members[choose]
        roles, = _ranking(pick, *_local(pick))
        if not _fresh_lists(members['__init__'], (roles['current_entry'], roles['original_entry'])):
            return None
        entry_roles = _enter(members[entry], roles)
        retry_identity = _reenter(members[reentry], roles)
        if entry_roles is None or retry_identity is None:
            return None
        site = roles.pop('node')
        candidate = _splice(source, site, roles['current_entry'])
        if candidate is None:
            return None
        span = [site.lineno, site.col_offset, site.end_lineno, site.end_col_offset]
        site.attr = roles['current_entry']
        if ast.dump(ast.parse(candidate)) != ast.dump(tree):
            return None
        return {**roles, **entry_roles, 'reentry_identity': retry_identity, 'site': span, 'source': candidate}
    except (AttributeError, KeyError, TypeError, ValueError, SyntaxError, RecursionError, UnicodeError):
        return None
