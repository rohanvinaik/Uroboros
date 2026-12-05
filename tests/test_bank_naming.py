"""Tests for uroboros/bank_naming.py: the naming bank (L6, unit 7), by Rohan's three tiers (prompt 092; rulings 2026-12-05).
The cases are the ones the lead's brief and the approved rulings name, plus the rules around them."""

from uroboros import bank_naming, codes

MODULE = "names"


def _vote(source: str, function: str):
    return {vote.region[-1]: vote for vote in bank_naming.votes(source, MODULE)}[function]


def _names_in_violation(vote) -> set[str]:
    return set(vote.raw.split(", ")) if vote.code == "-1" else set()


def test_a_persistent_counter_named_t_votes_minus_one():
    source = (
        "def count(xs):\n"
        "    t = 0\n"
        "    for x in xs:\n"
        "        t += 1\n"
        "    return t\n"
    )
    vote = _vote(source, "count")
    assert vote.code == "-1"
    assert vote.family == "rename"
    assert "t (tier 2): a persistent object named as a placeholder" in vote.detail


def test_a_loop_index_used_in_several_statements_is_a_placeholder_not_a_violation():
    source = (
        "def total(xs):\n"
        "    acc = 0\n"
        "    seen = set()\n"
        "    for i in range(len(xs)):\n"
        "        acc += xs[i]\n"
        "        seen.add(xs[i])\n"
        "    return acc, seen\n"
    )
    vote = _vote(source, "total")
    assert vote.code == "+1"
    assert "i" not in _names_in_violation(vote)
    assert vote.detail == "persistent objects read clean: acc, seen"


def test_a_loop_variable_the_loop_calls_methods_on_is_persistent_and_single_letter_votes_minus_one():
    source = (
        "def fill(documents, archive, n):\n"
        "    for d in documents:\n"
        "        d.extend(n)\n"
        "        archive.add(d)\n"
    )
    vote = _vote(source, "fill")
    assert vote.code == "-1"
    assert "d (tier 2): a persistent object named as a placeholder" in vote.detail


def test_a_lambda_parameter_is_a_placeholder_and_violates_nothing():
    source = (
        "def combine(xs):\n"
        "    add = lambda a, b: a + b\n"
        "    return add(xs[0], xs[1])\n"
    )
    vote = _vote(source, "combine")
    assert vote.code == "+1"
    assert _names_in_violation(vote) == set()


def test_a_parameter_copied_to_another_name_that_is_read_is_a_contract_role_under_a_second_name():
    source = "def clip(key):\n    k = key\n    return k + 1\n"
    vote = _vote(source, "clip")
    assert vote.code == "-1"
    assert vote.family == "rename"
    assert "k (tier 1): a contract role under a second name" in vote.detail


def test_one_name_bound_to_two_sorts_and_both_read_is_two_objects_one_name():
    source = (
        "def pair(v):\n"
        "    item = 1\n"
        "    print(item)\n"
        "    item = 'a'\n"
        "    print(item)\n"
        "    return v\n"
    )
    vote = _vote(source, "pair")
    assert vote.code == "-1"
    assert "item (tier 2): two objects, one name" in vote.detail


def test_a_pure_alias_of_a_persistent_object_with_both_names_read_is_one_object_two_names():
    source = (
        "def gather(v):\n"
        "    buf = []\n"
        "    alias = buf\n"
        "    alias.append(v)\n"
        "    return buf\n"
    )
    vote = _vote(source, "gather")
    assert vote.code == "-1"
    assert "alias (tier 2): one object, two names" in vote.detail


def test_a_placeholder_that_shadows_a_parameter_is_a_violation():
    source = "def squares(x):\n    return [x * x for x in range(3)]\n"
    vote = _vote(source, "squares")
    assert vote.code == "-1"
    assert "x (tier 3): a placeholder shadowing a parameter or a persistent object" in vote.detail


def test_a_one_character_self_attribute_is_a_persistent_object_named_as_a_placeholder():
    source = "class Box:\n    def put(self, v):\n        self.t = v\n        return self.t\n"
    vote = _vote(source, "put")
    assert vote.code == "-1"
    assert "self.t (tier 2)" in vote.detail


def test_nothing_persistent_is_no_opinion_not_clean():
    vote = _vote("def add(a, b):\n    return a + b\n", "add")
    assert vote.code == "0"
    assert vote.detail == "nothing persistent to read"


def test_a_loop_index_passed_to_a_call_is_persistent_by_the_stated_rule():
    source = "def collect(xs):\n    acc = []\n    for i in xs:\n        acc.append(i)\n    return acc\n"
    vote = _vote(source, "collect")
    assert vote.code == "-1"
    assert "i (tier 2)" in vote.detail


def test_a_loop_storing_its_value_into_a_container_makes_the_value_persistent():
    source = (
        "def index(pairs, store):\n"
        "    for k, v in pairs:\n"
        "        store[k] = v\n"
        "    return store\n"
    )
    vote = _vote(source, "index")
    assert vote.code == "-1"
    assert "v (tier 2)" in vote.detail
    assert "k (tier" not in vote.detail


def test_a_loop_target_passed_to_an_ordinary_call_is_not_stored_so_it_is_a_placeholder():
    source = "def run(xs, log):\n    for i in xs:\n        check(i)\n    return log\n"
    vote = _vote(source, "run")
    assert vote.code == "0"
    assert vote.detail == "nothing persistent to read"


def test_a_loop_target_stored_into_an_attribute_is_persistent():
    source = "class Box:\n    def put(self, xs):\n        for i in xs:\n            self.last = i\n"
    vote = _vote(source, "put")
    assert vote.code == "-1"
    assert "i (tier 2): a persistent object named as a placeholder" in vote.detail


def test_a_loop_target_passed_to_a_storing_method_is_persistent():
    source = "def gather(xs, seen):\n    for i in xs:\n        seen.insert(0, i)\n    return seen\n"
    vote = _vote(source, "gather")
    assert vote.code == "-1"
    assert "i (tier 2)" in vote.detail


def test_every_vote_code_is_in_the_taste_bank_table():
    source = "def count(xs):\n    t = 0\n    for x in xs:\n        t += 1\n    return t\n"
    for vote in bank_naming.votes(source, MODULE):
        assert codes.is_code("taste_bank", vote.code)


def test_a_none_binding_is_the_absence_of_an_object_not_a_second_one():
    source = (
        "def track(xs):\n"
        "    best = None\n"
        "    print(best)\n"
        "    best = 5\n"
        "    print(best)\n"
        "    return xs\n"
    )
    vote = _vote(source, "track")
    assert vote.code != "-1"
    assert "best" not in _names_in_violation(vote)


def test_a_loop_target_whose_attribute_is_assigned_in_a_tuple_is_persistent():
    source = "def pair(docs):\n    for d in docs:\n        d.a, d.b = 1, 2\n"
    vote = _vote(source, "pair")
    assert vote.code == "-1"
    assert "d (tier 2)" in vote.detail


def test_a_loop_target_whose_nested_attribute_is_assigned_is_persistent():
    source = "def tag(docs, x):\n    for d in docs:\n        d.meta.tags = x\n"
    vote = _vote(source, "tag")
    assert vote.code == "-1"
    assert "d (tier 2)" in vote.detail


def test_a_loop_target_on_which_a_method_of_a_nested_attribute_is_called_is_persistent():
    source = "def merge(docs, x):\n    for d in docs:\n        d.meta.update(x)\n"
    vote = _vote(source, "merge")
    assert vote.code == "-1"
    assert "d (tier 2)" in vote.detail


def test_a_comprehension_target_shadowing_a_persistent_local_is_a_placeholder_violation():
    source = (
        "def flag(rows):\n"
        "    count = len(rows)\n"
        "    flags = [count > 0 for count in rows]\n"
        "    return count, flags\n"
    )
    vote = _vote(source, "flag")
    assert vote.code == "-1"
    assert "count (tier 3): a placeholder shadowing a parameter or a persistent object" in vote.detail


def test_a_snapshot_taken_before_a_rebinding_is_not_one_object_two_names():
    source = (
        "def step(n):\n"
        "    count = len(n)\n"
        "    old = count\n"
        "    count = count + 1\n"
        "    return old, count\n"
    )
    vote = _vote(source, "step")
    assert vote.code != "-1"
    assert "old" not in _names_in_violation(vote)
    assert "count" not in _names_in_violation(vote)


def test_a_copy_of_a_parameter_kept_while_the_parameter_is_rebound_is_not_a_second_name():
    source = "def step(x):\n    orig = x\n    x = x + 1\n    return orig\n"
    vote = _vote(source, "step")
    assert vote.code != "-1"
    assert "orig" not in _names_in_violation(vote)
