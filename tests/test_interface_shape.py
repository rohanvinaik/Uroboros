"""A supplied receiver keeps its public Python calling convention across method edits."""

import ast
import inspect
import sys
from types import ModuleType

import pytest

from uroboros.harness.interface_shape import apply_patch, inspect_interface

INTERFACE = """from abc import ABC, abstractmethod


class Queue(ABC):
    @abstractmethod
    def put(self, item: str, /, *, weight: int = 2) -> None: ...

    def take(self) -> str | None: ...
"""

STARTER = """from __future__ import annotations
from queue_api import Queue as Base


class Buffer(Base):
    def __init__(self):
        self.items = []
"""


def patch(code, original=STARTER, active=None):
    return apply_patch(INTERFACE, original, "queue_api", code, active)


def execute_fixture(source, namespace):
    """Execute only this module's static fixtures and the patches derived from them."""
    exec(source, namespace)  # noqa: S102


def test_scoped_implementation_preserves_signature_prior_methods_and_state(monkeypatch):
    shape = inspect_interface(INTERFACE, STARTER, "queue_api", active=["put"])
    assert shape["outcome"] == "ready"
    assert shape["signatures"] == {
        "put": "def put(self, item: str, /, *, weight: int=2) -> None:",
        "__init__": "def __init__(self):",
    }
    assert set(shape["all_signatures"]) == {"__init__", "put", "take"}
    first = patch("def put(self, item, /, *, weight=2):\n    self.items.extend([item] * weight)", active=["put"])
    assert first["outcome"] == "written"
    second = patch(
        "class Buffer(Base):\n    def take(self):\n        return self.items.pop() if self.items else None",
        first["source"],
        ["take"],
    )
    assert second["methods"] == ["take"]
    api = ModuleType("queue_api")
    execute_fixture(INTERFACE, api.__dict__)
    monkeypatch.setitem(sys.modules, "queue_api", api)
    namespace = {}
    execute_fixture(second["source"], namespace)
    cls = namespace["Buffer"]
    assert cls.__bases__ == (api.Queue,)
    assert inspect.signature(cls.put, eval_str=True) == inspect.signature(api.Queue.put, eval_str=True)
    obj = cls()
    obj.put("first")
    obj.put("second", weight=1)
    assert [obj.take(), obj.take(), obj.take(), obj.take()] == ["second", "first", "first", None]


@pytest.mark.parametrize(
    "signature",
    [
        "self, item, *, weight=2",  # moved positional-only boundary
        "self, item, /, weight=2",  # moved keyword-only boundary
        "self, item, /, *, weight=1",  # changed default
        "self, item, /, *, weight",  # removed default
        "self, item: bool, /, *, weight=2",  # altered annotation
        "self, item, /, *, scale=2",  # renamed keyword
        "self, item, /, *extra, weight=2",  # added vararg
        "self, item, /, *, weight=2, **options",  # added varkw
    ],
)
def test_proposed_signature_changes_refuse_atomically(signature):
    result = patch(f"def ok(self): return 1\ndef put({signature}): pass")
    assert result["code"] == "interface:signature_change"
    assert "source" not in result


def test_explicit_return_annotation_and_typed_default_distinctions():
    assert patch("def put(self, item, /, *, weight=2) -> int: pass")["code"] == "interface:signature_change"
    code = "class A:\n    def f(self, x=1): pass"
    base = "from mod import A\nclass B(A): pass"
    assert apply_patch(code, base, "mod", "def f(self, x=True): pass")["code"] == "interface:signature_change"


def test_varargs_keywords_and_imports():
    api = "class C:\n    def a(self, *items: str, **k: int): pass"
    base = "from __future__ import annotations\nimport services.api as api\nclass D(api.C): pass"
    result = apply_patch(
        api,
        base,
        "services.api",
        "```python\nfrom collections import deque\ndef a(self, *items, **k):\n    return deque(items)\n```",
    )
    assert result["outcome"] == "written"
    assert "def a(self, *items: str, **k: int):" in result["source"]
    assert apply_patch(api, base, "services.api", "def a(self, *other, **k): pass")["code"] == "interface:signature_change"


@pytest.mark.parametrize(
    ("source", "code"),
    [
        ("class Queue: pass", "class_change"),
        ("class Buffer(list):\n    def take(self): pass", "class_change"),
        ("from math import sin as Base\ndef take(self): pass", "import"),
        ("from collections import *\ndef take(self): pass", "import"),
        ("import os\ndef take(self): pass", "import"),
        ("def take(self):\n    import collections", "body_ast"),
        ("def take(self):\n    return globals()", "body_policy"),
        ("def take(self):\n    return self.__class__", "body_policy"),
        ("async def take(self): pass", "patch_member"),
        ("@staticmethod\ndef take(self): pass", "descriptor"),
        ("def take(self): pass\ndef take(self): pass", "duplicate_method"),
        ("value = 5", "patch_member"),
        ("# empty\n", "empty_patch"),
        ("", "empty_patch"),
        (None, "patch_source"),
        ("def", "syntax"),
    ],
)
def test_refusals_keep_the_input_available(source, code):
    result = patch(source)
    assert result["code"] == "interface:" + code
    assert "source" not in result


def test_private_helper_updates_preserve_its_signature_and_inactive_methods_stay_closed():
    first = patch("def _helper(self, value=1): return value")
    assert first["outcome"] == "written"
    assert patch("def _helper(self, value=2): return value", first["source"])["code"] == "interface:signature_change"
    assert patch("def take(self): pass", active=["put"])["code"] == "interface:inactive_method"
    assert inspect_interface(INTERFACE, STARTER, "queue_api", active=["typo"])["code"] == "interface:unknown_method"


def test_only_supported_class_declarations_and_actual_bound_base_are_accepted():
    assert inspect_interface(INTERFACE, STARTER, "elsewhere")["code"] == "interface:receiver_base"
    assert (
        inspect_interface(INTERFACE, STARTER.replace("Buffer(Base)", "Buffer(object)"), "queue_api")["code"]
        == "interface:receiver_base"
    )
    assert inspect_interface(INTERFACE, STARTER, "q.py!")["code"] == "interface:module_name"
    assert inspect_interface(INTERFACE, STARTER, "queue_api", active="put")["code"] == "interface:active_methods"
    for source in ("class A:\n    @property\n    def value(self): pass", "class A:\n    async def call(self): pass"):
        result = inspect_interface(source, "from m import A\nclass B(A):pass", "m")
        assert result["outcome"] == "refused"
    assert inspect_interface(None, STARTER, "queue_api")["code"] == "interface:source"


def test_previous_method_body_and_imports_retain_ast_identity():
    earlier = patch("def take(self):\n    answer = self.items.pop()\n    return answer")
    later = patch("import itertools\ndef _count(self): return itertools.count()", earlier["source"])

    def method(source):
        fn = next(n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef) and n.name == "take")
        return ast.dump(fn)

    assert method(earlier["source"]) == method(later["source"])


def test_header_annotation_binding_uses_its_definition_module(monkeypatch):
    api = ModuleType("api")
    declarations = "from typing import Optional as Maybe\nclass A:\n    def get(self, x: Maybe[int]) -> Maybe[int]: pass"
    execute_fixture(declarations, api.__dict__)
    monkeypatch.setitem(sys.modules, "api", api)
    impl = "from api import A\nclass B(A): pass"
    result = apply_patch(declarations, impl, "api", "def get(self, x): return x")
    assert result["outcome"] == "written"
    ns = {}
    execute_fixture(result["source"], ns)
    assert inspect.signature(ns["B"].get) == inspect.signature(api.A.get)
    conflict = "from math import sqrt as Maybe\n" + impl
    assert apply_patch(declarations, conflict, "api", "def get(self, x): return x")["code"] == "interface:signature_binding"


def test_rebinding_base_import_and_duplicate_class_binding_are_refused():
    for source in [
        "from queue_api import Queue as Base\nfrom elsewhere import Aliased as Base\nclass Buffer(Base): pass",
    ]:
        assert inspect_interface(INTERFACE, source, "queue_api")["code"] == "interface:ambiguous_binding"


def test_forward_types_bind_to_the_declaring_module_but_literal_strings_remain_data(monkeypatch):
    from typing import get_type_hints

    api = ModuleType("bound")
    interface = """from typing import Literal, Optional
from collections import deque as Inbox
class A:
    def peek(self, state: "Optional[Inbox]", kind: Literal['unbound string']) -> "A": ...
"""
    execute_fixture(interface, api.__dict__)
    monkeypatch.setitem(sys.modules, "bound", api)
    selected = "from bound import A as Base\nclass B(Base): pass"
    result = apply_patch(interface, selected, "bound", "def peek(self, state, kind): return self")
    namespace = {}
    execute_fixture(result["source"], namespace)
    assert get_type_hints(namespace["B"].peek) == get_type_hints(api.A.peek)
    broken = interface.replace('"Optional[Inbox]"', '"Optional[Unresolved]"')
    assert inspect_interface(broken, selected, "bound")["code"] == "interface:signature_binding"


def test_parameterized_constructor_boundary_is_preserved(monkeypatch):
    base = ModuleType("accounts")
    declarations = "class A:\n    def __init__(self, owner: str, /, *, balance: int=0): pass"
    execute_fixture(declarations, base.__dict__)
    monkeypatch.setitem(sys.modules, "accounts", base)
    original = "from accounts import A\nclass B(A): pass"
    unsigned = inspect_interface(declarations, original, "accounts")
    assert unsigned["signatures"]["__init__"] == "def __init__(self, owner: str, /, *, balance: int=0):"
    changed = apply_patch(declarations, original, "accounts", "def __init__(self): pass")
    assert changed["code"] == "interface:signature_change"
    written = apply_patch(
        declarations, original, "accounts", "def __init__(self, owner, /, *, balance=0): self.balance = balance"
    )
    ns = {}
    execute_fixture(written["source"], ns)
    assert ns["B"]("any", balance=2).balance == 2
    with pytest.raises(TypeError):
        ns["B"]()


def test_explicit_but_unimported_qualified_base_is_not_a_binding():
    assert inspect_interface("class A: pass", "class B(m.A): pass", "m")["code"] == "interface:receiver_base"
    assert (
        inspect_interface(INTERFACE, STARTER + "\nfrom elsewhere import Buffer", "queue_api")["code"]
        == "interface:late_import"
    )


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ("global Base\n    Base = object", "global_binding"),
        ("self.put = self.take", "dispatch_change"),
        ("Buffer.take = self.take", "dispatch_change"),
        ("del Base.take", "dispatch_change"),
    ],
)
def test_a_method_body_cannot_rebind_the_module_or_public_dispatch(body, code):
    assert patch("def take(self):\n    " + body)["code"] == "interface:" + code


CONCRETE = """from collections import deque
class Inbox:
    def __init__(self, name):
        self.name = name
        self.pending = deque()
    def push(self, message, *, urgent=False):
        pass
    def read(self):
        return self.pending.popleft() if self.pending else None
"""


def test_single_concrete_class_keeps_declarations_bindings_and_prior_implementation():
    shape = inspect_interface(CONCRETE, CONCRETE, None, active=["push"])
    assert shape["outcome"] == "ready"
    assert shape["class_name"] == "Inbox"
    assert shape["signatures"] == {
        "push": "def push(self, message, *, urgent=False):",
        "__init__": "def __init__(self, name):",
    }
    first = apply_patch(CONCRETE, CONCRETE, None, "def _store(self, x): self.pending.append(x)")
    second = apply_patch(
        CONCRETE, first["source"], None, "def push(self, message, *, urgent=False): self._store(message)", ["push"]
    )
    assert second["outcome"] == "written"
    ns = {}
    execute_fixture(second["source"], ns)
    inbox = ns["Inbox"]("alerts")
    inbox.push("hello")
    assert (inbox.name, inbox.read(), inbox.read()) == ("alerts", "hello", None)
    assert (
        apply_patch(CONCRETE, first["source"], None, "class Other:\n    def push(self, message, *, urgent=False): pass")[
            "code"
        ]
        == "interface:class_change"
    )


@pytest.mark.parametrize(
    ("starter", "code"),
    [
        (CONCRETE.replace("class Inbox:", "class Other:"), "class_change"),
        (CONCRETE.replace("class Inbox:", "class Inbox(object):"), "class_change"),
        (CONCRETE.replace("from collections import deque", "from math import sqrt as deque"), "supplied_import"),
        (
            CONCRETE.replace(
                "from collections import deque", "from collections import deque\nfrom math import sqrt as deque"
            ),
            "ambiguous_binding",
        ),
        (
            CONCRETE.replace("    def read(self):\n        return self.pending.popleft() if self.pending else None", ""),
            "missing_method",
        ),
    ],
)
def test_single_class_selected_baseline_must_still_match_original(starter, code):
    assert inspect_interface(CONCRETE, starter, None)["code"] == "interface:" + code


def test_single_class_refuses_abstract_method_protocol_or_external_decorator():
    for declaration, code in [
        ("from typing import Protocol\nclass A(Protocol): pass", "inherited_interface"),
        ("from abc import ABC, abstractmethod\nclass A(ABC):\n    @abstractmethod\n    def f(self): ...", "descriptor"),
        ("from dataclasses import dataclass\n@dataclass\nclass A: pass", "class_declaration"),
    ]:
        assert inspect_interface(declaration, declaration, None)["code"] == "interface:" + code


def test_single_class_implicit_constructor_is_pinned_when_implementation_gains_state():
    model = "class Ticket: pass"
    assert apply_patch(model, model, None, "def __init__(self, owner): pass")["code"] == "interface:signature_change"
    result = apply_patch(model, model, None, "def __init__(self): self.count = 0")
    assert result["outcome"] == "written"
    assert inspect_interface(model, result["source"], None)["outcome"] == "ready"
    assert (
        inspect_interface(model, "class Ticket:\n    def __init__(self, other): pass", None)["code"]
        == "interface:signature_change"
    )


@pytest.mark.parametrize(
    ("imports", "supplied", "proposed"),
    [
        ("from typing import Optional", "str | None", "Optional[str]"),
        ("import typing as t", "t.Optional[int]", "None | int"),
        ("from typing import Union as Either", "str | bytes | None", "Either[None, str, bytes]"),
        ("from typing import Union as Either", "Either[int, str, None]", "str | (int | None)"),
        ("from typing import Optional as Maybe", "list[bytes | None]", "list[Maybe[bytes]]"),
    ],
)
def test_patch_union_spellings_preserve_the_original_header(imports, supplied, proposed):
    header = f"def transform(self, value: {supplied}, /, *, scale=1) -> {supplied}:"
    declaration = f"{imports}\nclass Ledger:\n    {header} pass"
    edit = f"def transform(self, value: {proposed}, /, *, scale=1) -> {proposed}: return value"
    result = apply_patch(declaration, declaration, None, edit)
    assert result["outcome"] == "written", result
    original = inspect_interface(declaration, declaration, None)
    retained = inspect_interface(declaration, result["source"], None)
    assert retained["signatures"] == original["signatures"]


def test_patch_union_aliases_can_come_from_different_lexical_modules():
    declaration = "from typing import Optional as Missing\nclass Form:\n    def field(self) -> Missing[str]: ..."
    starter = "from forms import Form\nclass Draft(Form): pass"
    edit = "from typing import Union as Either\ndef field(self) -> Either[None, str]: return None"
    result = apply_patch(declaration, starter, "forms", edit)
    assert result["outcome"] == "written", result
    assert "from forms import Missing" in result["source"]
    assert "def field(self) -> Missing[str]:" in result["source"]


def test_union_alias_shadowed_inside_the_class_has_no_typing_authority():
    declaration = """from typing import Optional
class Ledger:
    def Optional(self): return None
    def field(self) -> str | None: pass"""
    result = apply_patch(declaration, declaration, None, "def field(self) -> Optional[str]: return None")
    assert result["code"] == "interface:signature_change"


@pytest.mark.parametrize(
    ("imports", "supplied", "proposed"),
    [
        ("from collections import deque as Optional", "str | None", "Optional[str]"),
        ("import collections as typing", "str | None", "typing.Optional[str]"),
        ("from typing import Optional", "Optional[str]", "Optional[bytes]"),
        ("from typing import Union", "int | str | None", "Union[int, None]"),
        ("from typing import Optional", "int | None", "Optional[str()]"),
        ("from typing import Literal", "Literal['int | None']", "Literal['Optional[int]']"),
        ("", "int | None", "Unbound[int]"),
    ],
)
def test_union_spelling_does_not_hide_a_changed_type_or_binding(imports, supplied, proposed):
    declaration = f"{imports}\nclass Ledger:\n    def field(self) -> {supplied}: pass"
    result = apply_patch(declaration, declaration, None, f"def field(self) -> {proposed}: return None")
    assert result["code"] == "interface:signature_change"
    assert "source" not in result


@pytest.mark.parametrize("params", ["self, other", "self, *, value=1", "self, value=True", "self, value: bytes=1"])
def test_an_equivalent_return_union_cannot_hide_a_changed_calling_convention(params):
    declaration = "from typing import Optional\nclass Amount:\n    def value(self, value=1) -> int | None: pass"
    result = apply_patch(declaration, declaration, None, f"def value({params}) -> Optional[int]: return 1")
    assert result["code"] == "interface:signature_change" and "source" not in result


def test_equivalence_never_rewrites_the_selected_baseline_or_a_new_helpers_signature():
    declaration = "from typing import Optional\nclass Amount:\n    def value(self) -> int | None: pass"
    changed = declaration.replace(" -> int | None", " -> Optional[int]")
    assert inspect_interface(declaration, changed, None)["code"] == "interface:signature_change"
    first = apply_patch(declaration, declaration, None, "def _helper(self) -> int | None: return None")
    assert first["outcome"] == "written"
    result = apply_patch(declaration, first["source"], None, "def _helper(self) -> Optional[int]: return None")
    assert result["code"] == "interface:signature_change"


@pytest.mark.parametrize(
    ("statement", "reason"),
    [
        ("from os import stat", "unlisted:os"),
        ("from typing import get_type_hints", "unlisted:typing.get_type_hints"),
        ("from math import sqrt as Buffer", "bound:Buffer"),
        ("from math import *", "wildcard"),
        ("from math import sin as trig, cos as trig", "duplicate_alias:trig"),
    ],
)
def test_import_refusal_reports_the_exact_binding_or_policy_reason(statement, reason):
    result = patch(statement + "\ndef take(self): return None")
    assert result == {"outcome": "refused", "code": "interface:import", "detail": statement, "reason": reason}


def test_regrouped_imports_keep_the_existing_bindings_and_check_new_members():
    starter = "from typing import Optional, List\nclass Record:\n    def value(self): pass"
    body = "\ndef value(self): return 1"
    result = apply_patch(starter, starter, None, "from typing import Optional, Tuple\nimport heapq" + body)
    assert result["outcome"] == "written", result
    assert [ast.unparse(n) for n in ast.parse(result["source"]).body[:-1]] == [
        "from typing import Optional, List",
        "from typing import Tuple",
        "import heapq",
    ]
    for statement, reason in (
        ("from typing import Optional, get_type_hints", "unlisted:typing.get_type_hints"),
        ("from typing import Optional, Tuple as List", "bound:List"),
    ):
        rejected = apply_patch(starter, starter, None, statement + body)
        assert rejected["reason"] == reason and "source" not in rejected
