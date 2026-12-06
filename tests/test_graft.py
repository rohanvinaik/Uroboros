"""Tests for uroboros/graft.py: the `isolate` graft (L5, unit 3). Each case grafts candidate procedures onto an incumbent
and checks the result by parsing it and comparing procedure bodies."""

import ast
from typing import cast

import pytest

from uroboros import graft, python_compiler

MODULE = "store"
INCUMBENT = """def size(xs):
    return len(xs)


def first(xs):
    return xs[0]
"""
CANDIDATE_SIZE = """def size(xs):
    return sum(1 for _ in xs)


def first(xs):
    return xs[0]
"""


def procedure_text(source, path):
    node = graft.procedures(source, MODULE)[path]
    return python_compiler.realization_key(node)


def test_procedures_lists_top_level_defs_and_direct_methods_only():
    source = """def top(x):
    def nested(y):
        return y
    return nested(x)


async def fetch(url):
    return url


class Store:
    def get(self, key):
        return key

    class Inner:
        def hidden(self):
            return 0
"""
    found = graft.procedures(source, MODULE)
    assert list(found) == [(MODULE, "top"), (MODULE, "fetch"), (MODULE, "Store", "get")]
    assert isinstance(found[(MODULE, "fetch")], ast.AsyncFunctionDef)


def test_changed_lists_a_body_edit_and_not_an_unchanged_procedure():
    assert graft.changed(INCUMBENT, CANDIDATE_SIZE, MODULE) == ((MODULE, "size"),)


def test_a_docstring_only_edit_is_not_a_changed_procedure():
    documented = INCUMBENT.replace("def size(xs):\n", 'def size(xs):\n    """Count."""\n')
    assert graft.changed(INCUMBENT, documented, MODULE) == ()


def test_an_identical_candidate_changes_nothing():
    assert graft.changed(INCUMBENT, INCUMBENT, MODULE) == ()


def test_changed_lists_the_incumbent_order_then_added_procedures():
    candidate = INCUMBENT.replace("return xs[0]", "return xs[-1]") + "\n\ndef last(xs):\n    return xs[-1]\n"
    assert graft.changed(INCUMBENT, candidate, MODULE) == ((MODULE, "first"), (MODULE, "last"))


def test_graft_replaces_only_the_named_body():
    result = graft.graft(INCUMBENT, CANDIDATE_SIZE, MODULE, ((MODULE, "size"),))
    assert procedure_text(result, (MODULE, "size")) == procedure_text(CANDIDATE_SIZE, (MODULE, "size"))
    assert procedure_text(result, (MODULE, "first")) == procedure_text(INCUMBENT, (MODULE, "first"))
    assert result.endswith("\n")


def test_a_graft_of_every_changed_path_gives_the_candidate_bodies():
    candidate = CANDIDATE_SIZE.replace("return xs[0]", "return min(xs)")
    paths = graft.changed(INCUMBENT, candidate, MODULE)
    result = graft.graft(INCUMBENT, candidate, MODULE, paths)
    assert graft.changed(result, candidate, MODULE) == ()


def test_decorators_are_carried_with_their_def_and_not_duplicated():
    incumbent = "def size(xs):\n    return len(xs)\n"
    candidate = "@cache\ndef size(xs):\n    return sum(1 for _ in xs)\n"
    result = graft.graft(incumbent, candidate, MODULE, ((MODULE, "size"),))
    assert result == candidate


def test_a_method_is_grafted_at_the_incumbent_indentation():
    incumbent = "class Store:\n    def get(self, key):\n        return key\n\n    def put(self, key):\n        return key\n"
    candidate = "class Store:\n    def get(self, key):\n        return key.upper()\n"
    result = graft.graft(incumbent, candidate, MODULE, ((MODULE, "Store", "get"),))
    assert result == incumbent.replace("return key\n", "return key.upper()\n", 1)
    assert procedure_text(result, (MODULE, "Store", "get")) == procedure_text(candidate, (MODULE, "Store", "get"))


def test_a_path_only_in_the_candidate_is_appended_at_the_end_of_the_module():
    candidate = INCUMBENT + "\n\ndef last(xs):\n    return xs[-1]\n"
    result = graft.graft(INCUMBENT, candidate, MODULE, ((MODULE, "last"),))
    assert procedures_of(result) == [MODULE + ".size", MODULE + ".first", MODULE + ".last"]
    assert procedure_text(result, (MODULE, "last")) == procedure_text(candidate, (MODULE, "last"))


def test_a_method_only_in_the_candidate_is_appended_to_its_class_body():
    incumbent = "class Store:\n    def get(self, key):\n        return key\n\nVALUE = 1\n"
    candidate = "class Store:\n    def get(self, key):\n        return key\n\n    def put(self, key, value):\n        return value\n\nVALUE = 1\n"
    result = graft.graft(incumbent, candidate, MODULE, ((MODULE, "Store", "put"),))
    tree = ast.parse(result)
    assert [type(stmt).__name__ for stmt in tree.body] == ["ClassDef", "Assign"]
    assert [cast(ast.FunctionDef, member).name for member in cast(ast.ClassDef, tree.body[0]).body] == ["get", "put"]
    assert procedure_text(result, (MODULE, "Store", "put")) == procedure_text(candidate, (MODULE, "Store", "put"))


def test_a_path_the_candidate_does_not_hold_is_a_value_error():
    with pytest.raises(ValueError):
        graft.graft(INCUMBENT, CANDIDATE_SIZE, MODULE, ((MODULE, "missing"),))


def test_a_method_appended_to_a_missing_class_is_a_value_error():
    candidate = "class Other:\n    def put(self):\n        return 1\n"
    with pytest.raises(ValueError):
        graft.graft("def size(xs):\n    return 0\n", candidate, MODULE, ((MODULE, "Other", "put"),))


def test_graft_is_deterministic():
    paths = graft.changed(INCUMBENT, CANDIDATE_SIZE, MODULE)
    assert graft.graft(INCUMBENT, CANDIDATE_SIZE, MODULE, paths) == graft.graft(INCUMBENT, CANDIDATE_SIZE, MODULE, paths)


def test_experiments_graft_each_changed_procedure_alone_in_changed_order():
    candidate = CANDIDATE_SIZE.replace("return xs[0]", "return xs[-1]") + "\n\ndef last(xs):\n    return xs[-1]\n"
    experiments = graft.experiments(INCUMBENT, candidate, MODULE)
    assert [paths for paths, _ in experiments] == [((MODULE, "size"),), ((MODULE, "first"),), ((MODULE, "last"),)]
    for paths, source in experiments:
        assert source == graft.graft(INCUMBENT, candidate, MODULE, paths)
    first_only = experiments[0][1]
    assert procedure_text(first_only, (MODULE, "first")) == procedure_text(INCUMBENT, (MODULE, "first"))


def procedures_of(source):
    return [f"{'.'.join(path)}" for path in graft.procedures(source, MODULE)]


def test_a_header_only_change_is_a_changed_procedure():
    candidate = INCUMBENT.replace("def size(xs):", "def size(xs, default=0):")
    assert graft.changed(INCUMBENT, candidate, MODULE) == ((MODULE, "size"),)


def test_a_decorator_only_change_is_a_changed_procedure():
    candidate = INCUMBENT.replace("def size(xs):", "@cache\ndef size(xs):")
    assert graft.changed(INCUMBENT, candidate, MODULE) == ((MODULE, "size"),)


def test_a_docstring_added_to_a_def_is_still_not_a_changed_procedure():
    candidate = INCUMBENT.replace("def size(xs):\n", 'def size(xs):\n    """Count."""\n')
    assert graft.changed(INCUMBENT, candidate, MODULE) == ()


def test_a_form_feed_between_defs_does_not_shift_the_lines():
    incumbent = "def a():\n    return 1\n\x0c\ndef b():\n    return 2\n"
    candidate = "def a():\n    return 1\n\x0c\ndef b():\n    return 3\n"
    result = graft.graft(incumbent, candidate, MODULE, ((MODULE, "b"),))
    assert result == candidate


def test_crlf_line_endings_are_kept_on_every_untouched_line():
    incumbent = "def a():\r\n    return 1\r\n\r\ndef b():\r\n    return 2\r\n"
    candidate = "def a():\n    return 1\n\ndef b():\n    return 3\n"
    result = graft.graft(incumbent, candidate, MODULE, ((MODULE, "b"),))
    assert result == "def a():\r\n    return 1\r\n\r\ndef b():\n    return 3\n"


def test_a_crlf_method_is_grafted_and_its_line_endings_kept():
    incumbent = "class Store:\r\n    def get(self):\r\n        return 1\r\n\r\n    def put(self):\r\n        return 2\r\n"
    candidate = "class Store:\n    def get(self):\n        return 9\n"
    result = graft.graft(incumbent, candidate, MODULE, ((MODULE, "Store", "get"),))
    assert result == "class Store:\r\n    def get(self):\n        return 9\n\r\n    def put(self):\r\n        return 2\r\n"


# Imports the writer's reply carried outside its defs, grafted at the module's top (the lead's decision).

def test_an_import_goes_after_the_existing_imports_and_before_the_code():
    text = "import os\nimport sys\n\n\ndef f():\n    return 1\n"
    assert graft.add_imports(text, ("import math",)) == "import os\nimport sys\nimport math\n\n\ndef f():\n    return 1\n"


def test_an_import_already_there_is_not_added_again_whatever_its_spelling_of_whitespace():
    text = "import os, sys\nfrom math import floor\n\ndef f():\n    return 1\n"
    assert graft.add_imports(text, ("import sys", "from math import  floor", "import os")) == text


def test_an_import_with_a_new_name_is_added_and_the_same_one_given_twice_once():
    text = "from math import floor\n\ndef f():\n    return 1\n"
    got = graft.add_imports(text, ("from math import ceil", "from math import ceil"))
    assert got == "from math import floor\nfrom math import ceil\n\ndef f():\n    return 1\n"


def test_with_no_import_it_goes_after_the_module_docstring_else_at_the_top():
    assert graft.add_imports('"""Doc."""\n\ndef f():\n    return 1\n', ("import math",)) == (
        '"""Doc."""\nimport math\n\ndef f():\n    return 1\n')
    assert graft.add_imports("def f():\n    return 1\n", ("import math",)) == "import math\n\ndef f():\n    return 1\n"


def test_no_imports_leave_the_text_as_it_is_and_the_result_parses():
    text = "def f():\n    return 1\n"
    assert graft.add_imports(text, ()) == text
    ast.parse(graft.add_imports(text, ("import math", "from os import path")))
