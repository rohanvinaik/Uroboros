"""Tests for uroboros/scope.py: entry contexts and the scope formula (docs/INTENT_LANGUAGE.md, Entry contexts)."""

import pytest

from uroboros.scope import Scope, Unit, applies

STORE = Unit("module", ("store",))
DOCSTORE = Unit("class", ("store", "DocStore"))
RESTORE = Unit("method", ("store", "DocStore", "restore"))
OTHER = Unit("function", ("store", "other"))


def test_unit_rejects_unknown_kind():
    with pytest.raises(ValueError):
        Unit("package", ("store",))


def test_class_obligation_applies_to_its_methods():
    assert applies(Scope(DOCSTORE), RESTORE)
    assert applies(Scope(DOCSTORE), DOCSTORE)


def test_class_obligation_does_not_apply_outside_the_class():
    assert not applies(Scope(DOCSTORE), OTHER)
    assert not applies(Scope(DOCSTORE), STORE)


def test_module_obligation_applies_to_everything_inside_it():
    assert applies(Scope(STORE), RESTORE)
    assert applies(Scope(STORE), OTHER)


def test_method_obligation_applies_only_to_that_method_and_below():
    assert applies(Scope(RESTORE), RESTORE)
    assert not applies(Scope(RESTORE), DOCSTORE)


def test_prefix_is_by_path_element_not_by_string():
    # ("store", "Doc") is not a prefix of ("store", "DocStore", "restore"): the match is by whole names.
    assert not applies(Scope(Unit("class", ("store", "Doc"))), RESTORE)


def test_export_applies_only_to_its_own_path():
    export = Scope(Unit("export", ("store",)))
    assert applies(export, STORE)
    assert not applies(export, RESTORE)
    assert not applies(export, OTHER)


def test_event_does_not_change_applicability():
    assert applies(Scope(DOCSTORE, event="e1"), RESTORE)
