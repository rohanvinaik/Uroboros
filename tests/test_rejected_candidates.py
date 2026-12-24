"""Only a recorded code_wrong judgment authorizes a restored candidate exclusion.

Detective's rejected_candidates report (policy 9.261d14e34119) left five mutants
in its positive restoration branch undistinguished. This authored obligation
requires decoded whole candidates, excludes unresolved diagnoses, and protects
the retained memory from mutation through a returned candidate.
"""

import copy

from uroboros.harness import repair


def test_only_warranted_whole_candidates_are_restored_as_independent_values():
    wrong = {"choices": {"side": "left"}, "holes": {"body": [1, True]}}
    unknown = {"choices": {"side": "right"}, "holes": {"body": [1, True]}}
    memory = repair.remember(None, "basis-a", wrong, {"ending": "intent:contradicts", "judgment": "code_wrong"})
    memory = repair.remember(memory, "basis-a", unknown, {"ending": "intent:cannot_tell", "judgment": "cannot_tell"})
    memory = repair.remember(memory, "basis-a", {}, {"ending": "unavailable"})
    saved = copy.deepcopy(memory)
    restored = repair.rejected_candidates(memory, "basis-a")
    assert restored == [wrong]
    restored[0]["holes"]["body"].clear()
    assert memory == saved
    assert repair.rejected_candidates(memory, "basis-a") == [wrong]
    assert repair.rejected_candidates(memory, "different-basis") == []
