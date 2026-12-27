import random
import unittest

from solution import (
    Change,
    MenuNode,
    count_changed_nodes,
    count_changed_nodes_by_index,
    count_changed_nodes_repeated_keys,
    count_changed_nodes_with_moves,
    list_changes,
)

ALL_COUNTERS = [
    count_changed_nodes,
    count_changed_nodes_by_index,
    count_changed_nodes_repeated_keys,
    count_changed_nodes_with_moves,
]
ALL_FUNCTIONS = ALL_COUNTERS + [list_changes]


def n(key, value=None, *children):
    return MenuNode(key, value, list(children))


def old_menu():
    return n("menu", "Lunch",
             n("mains", "Mains", n("burger", 10), n("pasta", 12)),
             n("drinks", "Drinks", n("tea", 3), n("cola", 2)))


def new_menu():
    return n("menu", "Lunch",
             n("mains", "Mains", n("burger", 11), n("pasta", 12), n("salad", 9)),
             n("desserts", "Desserts", n("cake", 6)))


def source_menus_1():
    old = n("a", 1, n("b", 2, n("d", 4), n("e", 5)), n("c", 3, n("f", 6)))
    new = n("a", 1, n("c", 3, n("f", 66)))
    return old, new


def source_menus_2():
    old = n("a", 1, n("b", 2, n("d", 4), n("e", 5)), n("c", 3, n("g", 7)))
    new = n("a", 1, n("b", 2, n("e", 5), n("d", 4), n("f", 6)), n("h", 8, n("g", 7)))
    return old, new


def chain(length, value=0):
    root = node = n("k0", value)
    for i in range(1, length):
        child = n(f"k{i}", value)
        node.children.append(child)
        node = child
    return root


def size(node):
    return 0 if node is None else 1 + sum(size(c) for c in node.children)


# ---- brute force: list every node with its address, then compare all pairs ----

def addresses(root, step):
    """List (address, value). `step(siblings, i)` names child i among its siblings."""
    out = []

    def visit(node, prefix, siblings, i):
        address = prefix + (step(siblings, i),)
        out.append((address, node.value))
        for j in range(len(node.children)):
            visit(node.children[j], address, node.children, j)

    if root is not None:
        visit(root, (), [root], 0)
    return out


def brute_count(old, new, step):
    a, b = addresses(old, step), addresses(new, step)
    total = 0
    for address, value in a:
        same = [v for other, v in b if other == address]
        assert len(same) <= 1
        total += not same or same[0] != value
    for address, _ in b:
        total += not any(other == address for other, _ in a)
    return total


def step_key(siblings, i):
    return siblings[i].key


def step_index(siblings, i):
    return (i, siblings[i].key)


def step_occurrence(siblings, i):
    return (siblings[i].key, sum(s.key == siblings[i].key for s in siblings[:i]))


def brute_moves(old, new):
    def rows(root):
        out = []

        def visit(node, parent):
            out.append((node.key, parent, node.value))
            for c in node.children:
                visit(c, node.key)

        if root is not None:
            visit(root, None)
        return out

    a, b = rows(old), rows(new)
    changed = {row[0] for row in a if row not in b} | {row[0] for row in b if row not in a}
    return len(changed)


def random_tree(rng, max_nodes, repeated):
    """Few keys and values, so matches are common. May return None."""
    count = rng.randrange(max_nodes + 1)
    if count == 0:
        return None
    root = n(rng.choice("rrrrs"), rng.randrange(2))
    nodes = [root]
    for _ in range(count - 1):
        parent = rng.choice(nodes)
        key = rng.choice("abcd")
        if not repeated and any(c.key == key for c in parent.children):
            continue
        child = n(key, rng.randrange(2))
        parent.children.insert(rng.randrange(len(parent.children) + 1), child)
        nodes.append(child)
    return root


def random_unique_tree(rng):
    keys = rng.sample("abcdefgh", rng.randrange(9))
    if rng.random() < 0.7:
        keys.sort()  # The same root is then more likely in both menus.
    nodes = [n(k, rng.randrange(2)) for k in keys]
    for i in range(1, len(nodes)):
        rng.choice(nodes[:i]).children.append(nodes[i])
    return nodes[0] if nodes else None


class ExampleTests(unittest.TestCase):
    def test_source_example_1(self):
        old, new = source_menus_1()
        self.assertEqual(count_changed_nodes(old, new), 4)
        self.assertEqual(list_changes(old, new), [
            Change("removed", ("a", "b"), 2, None),
            Change("removed", ("a", "b", "d"), 4, None),
            Change("removed", ("a", "b", "e"), 5, None),
            Change("changed", ("a", "c", "f"), 6, 66),
        ])

    def test_source_example_2(self):
        old, new = source_menus_2()
        self.assertEqual(count_changed_nodes(old, new), 5)
        self.assertEqual(list_changes(old, new), [
            Change("added", ("a", "b", "f"), None, 6),
            Change("removed", ("a", "c"), 3, None),
            Change("removed", ("a", "c", "g"), 7, None),
            Change("added", ("a", "h"), None, 8),
            Change("added", ("a", "h", "g"), None, 7),
        ])

    def test_source_examples_under_the_variant_rules(self):
        # The expected counts here are worked out by hand from my variant rules.
        for menus, by_index, repeated, moves in (
            (source_menus_1(), 7, 4, 4),
            (source_menus_2(), 9, 5, 4),
        ):
            self.assertEqual(count_changed_nodes_by_index(*menus), by_index)
            self.assertEqual(count_changed_nodes_repeated_keys(*menus), repeated)
            self.assertEqual(count_changed_nodes_with_moves(*menus), moves)

    def test_moved_branch_counts_every_node_twice(self):
        old = n("m", 0, n("x", 0, n("tea", 3, n("size", 1))), n("y", 0))
        new = n("m", 0, n("x", 0), n("y", 0, n("tea", 3, n("size", 1))))
        self.assertEqual(count_changed_nodes(old, new), 4)

    def test_mixed_update(self):
        self.assertEqual(count_changed_nodes(old_menu(), new_menu()), 7)

    def test_example_rows(self):
        leaf = lambda v: n("menu", v)
        cases = [
            (old_menu(), old_menu(), 0),
            (leaf("Lunch"), leaf("Dinner"), 1),
            (n("a", 1, n("b", 2)), n("z", 1, n("b", 2)), 4),
            (None, old_menu(), 7),
            (old_menu(), None, 7),
            (None, None, 0),
            (n("m", 0, n("a", 1), n("b", 2)), n("m", 0, n("b", 2), n("a", 1)), 0),
        ]
        for old, new, expected in cases:
            self.assertEqual(count_changed_nodes(old, new), expected)

    def test_list_example(self):
        self.assertEqual(list_changes(old_menu(), new_menu()), [
            Change("changed", ("menu", "mains", "burger"), 10, 11),
            Change("added", ("menu", "mains", "salad"), None, 9),
            Change("removed", ("menu", "drinks"), "Drinks", None),
            Change("removed", ("menu", "drinks", "tea"), 3, None),
            Change("removed", ("menu", "drinks", "cola"), 2, None),
            Change("added", ("menu", "desserts"), None, "Desserts"),
            Change("added", ("menu", "desserts", "cake"), None, 6),
        ])

    def test_index_example(self):
        old = n("m", 0, n("a", 1), n("b", 2), n("c", 3))
        self.assertEqual(count_changed_nodes_by_index(old, n("m", 0, n("b", 2), n("c", 3))), 5)
        self.assertEqual(count_changed_nodes(old, n("m", 0, n("b", 2), n("c", 3))), 1)
        self.assertEqual(count_changed_nodes_by_index(old, n("m", 0, n("a", 1), n("b", 9))), 2)

    def test_repeated_example(self):
        old = n("m", 0, n("a", 1), n("a", 2))
        self.assertEqual(count_changed_nodes_repeated_keys(old, n("m", 0, n("a", 2))), 2)
        self.assertEqual(
            count_changed_nodes_repeated_keys(old, n("m", 0, n("a", 1), n("b", 5), n("a", 2))), 1)

    def test_moves_example(self):
        old = n("m", 0, n("x", 0, n("tea", 3, n("size", 1))), n("y", 0))
        new = n("m", 0, n("x", 0), n("y", 0, n("tea", 3, n("size", 1))))
        self.assertEqual(count_changed_nodes_with_moves(old, new), 1)
        self.assertEqual(count_changed_nodes(old, new), 4)
        new.children[1].children[0].value = 4  # It moved and changed value.
        self.assertEqual(count_changed_nodes_with_moves(old, new), 1)


class EdgeTests(unittest.TestCase):
    def test_value_and_children_change_together(self):
        self.assertEqual(count_changed_nodes(n("m", 1, n("a", 1)), n("m", 2, n("a", 5))), 2)

    def test_changed_parent_does_not_charge_children(self):
        self.assertEqual(count_changed_nodes(n("m", 1, n("a", 1)), n("m", 2, n("a", 1))), 1)

    def test_same_key_under_another_parent_does_not_match(self):
        old = n("m", 0, n("x", 0, n("tea", 3)), n("y", 0))
        new = n("m", 0, n("x", 0), n("y", 0, n("tea", 3)))
        self.assertEqual(count_changed_nodes(old, new), 2)

    def test_key_case_matters(self):
        self.assertEqual(count_changed_nodes(n("m", 0, n("Tea", 1)), n("m", 0, n("tea", 1))), 2)

    def test_none_value_is_still_a_node(self):
        old, new = n("m", 0), n("m", 0, n("a", None))
        for count in ALL_COUNTERS:
            self.assertEqual(count(old, new), 1)
            self.assertEqual(count(new, old), 1)
        self.assertEqual(list_changes(old, new), [Change("added", ("m", "a"), None, None)])

    def test_values_use_python_equality(self):
        self.assertEqual(count_changed_nodes(n("m", 5), n("m", 5.0)), 0)
        self.assertEqual(count_changed_nodes(n("m", 5), n("m", "5")), 1)
        self.assertEqual(count_changed_nodes(n("m", 0), n("m", None)), 1)

    def test_empty_menus(self):
        for count in ALL_COUNTERS:
            self.assertEqual(count(None, None), 0)
            self.assertEqual(count(None, old_menu()), 7)
            self.assertEqual(count(old_menu(), None), 7)
        self.assertEqual(list_changes(None, None), [])

    def test_root_key_change_lists_removals_first(self):
        self.assertEqual(list_changes(n("a", 1, n("b", 2)), n("z", 1)), [
            Change("removed", ("a",), 1, None),
            Change("removed", ("a", "b"), 2, None),
            Change("added", ("z",), None, 1),
        ])

    def test_renamed_root_in_moves(self):
        old = n("a", 1, n("b", 2, n("c", 3)))
        new = n("z", 1, n("b", 2, n("c", 3)))
        self.assertEqual(count_changed_nodes_with_moves(old, new), 3)

    def test_inputs_are_not_modified(self):
        old, new = old_menu(), new_menu()
        before = addresses(old, step_index), addresses(new, step_index)
        for f in ALL_FUNCTIONS:
            f(old, new)
        self.assertEqual(before, (addresses(old, step_index), addresses(new, step_index)))

    def test_same_object_on_both_sides(self):
        menu = old_menu()
        for count in ALL_COUNTERS:
            self.assertEqual(count(menu, menu), 0)

    def test_deep_menu(self):
        depth = 20_000
        for count in ALL_COUNTERS:
            self.assertEqual(count(chain(depth), chain(depth)), 0)
            self.assertEqual(count(chain(depth), chain(depth, 1)), depth)
            self.assertEqual(count(chain(depth), chain(depth - 1)), 1)
        change, = list_changes(chain(depth), chain(depth - 1))
        self.assertEqual(len(change.path), depth)

    def test_wide_menu(self):
        width = 20_000
        old = n("m", 0, *(n(f"i{i}", i) for i in range(width)))
        new = n("m", 0, *(n(f"i{i}", i) for i in reversed(range(1, width + 1))))
        self.assertEqual(count_changed_nodes(old, new), 2)

    def test_one_key_on_every_level(self):
        # The same key may repeat down a branch, and depth decides the match.
        old = n("a", 0, n("a", 1, n("a", 2)))
        new = n("a", 0, n("a", 2))
        self.assertEqual(count_changed_nodes(old, new), 2)
        self.assertEqual(list_changes(old, new), [
            Change("changed", ("a", "a"), 1, 2),
            Change("removed", ("a", "a", "a"), 2, None),
        ])

    def test_menu_at_the_depth_limit(self):
        depth = 100_000
        self.assertEqual(count_changed_nodes(chain(depth), chain(depth, 1)), depth)

    def test_keys_that_look_like_joined_paths(self):
        old = n("m", 0, n("a/b", 1))
        new = n("m", 0, n("a", 1, n("b", 1)))
        self.assertEqual(count_changed_nodes(old, new), 3)


class AdversarialTests(unittest.TestCase):
    def test_parent_and_child_trade_places(self):
        old = n("r", 0, n("a", 1, n("b", 2)))
        new = n("r", 0, n("b", 2, n("a", 1)))
        self.assertEqual(count_changed_nodes(old, new), 4)
        self.assertEqual(count_changed_nodes_with_moves(old, new), 2)

    def test_child_that_shares_the_root_key(self):
        old, new = n("r", 0, n("r", 1)), n("r", 1)
        for count in ALL_COUNTERS[:3]:
            self.assertEqual(count(old, new), 2)
            self.assertEqual(count(new, old), 2)


class ValidationTests(unittest.TestCase):
    def assert_rejected(self, functions, bad):
        for f in functions:
            for pair in ((bad, n("m", 0)), (n("m", 0), bad), (bad, None), (None, bad)):
                with self.subTest(f=f.__name__), self.assertRaises(ValueError):
                    f(*pair)

    def test_repeated_sibling_key(self):
        bad = n("m", 0, n("a", 1), n("a", 1))
        strict = [count_changed_nodes, list_changes, count_changed_nodes_with_moves]
        self.assert_rejected(strict, bad)
        # The check also covers a part of the menu that has no partner.
        self.assert_rejected(strict, n("m", 0, n("gone", 0, n("a", 1), n("a", 1))))

    def test_moves_need_keys_unique_in_the_whole_menu(self):
        bad = n("m", 0, n("x", 0, n("tea", 1)), n("y", 0, n("tea", 1)))
        self.assert_rejected([count_changed_nodes_with_moves], bad)
        self.assertEqual(count_changed_nodes(bad, bad), 0)

    def test_bad_keys(self):
        for key in ("", None, 7, ["a"]):
            self.assert_rejected(ALL_FUNCTIONS, n(key, 0))
            self.assert_rejected(ALL_FUNCTIONS, n("m", 0, n(key, 0)))

    def test_not_a_node(self):
        for bad in ("menu", 0, {}, []):
            self.assert_rejected(ALL_FUNCTIONS, bad)
        self.assert_rejected(ALL_FUNCTIONS, n("m", 0, None))

    def test_cycle_and_shared_node(self):
        loop = n("m", 0, n("a", 1))
        loop.children[0].children.append(loop)
        self.assert_rejected(ALL_FUNCTIONS, loop)
        shared = n("s", 1)
        self.assert_rejected(ALL_FUNCTIONS, n("m", 0, n("a", 1, shared), n("b", 1, shared)))


class RandomTests(unittest.TestCase):
    def test_unique_siblings(self):
        rng = random.Random(24)
        for _ in range(3000):
            old, new = random_tree(rng, 12, False), random_tree(rng, 12, False)
            expected = brute_count(old, new, step_key)
            self.assertEqual(count_changed_nodes(old, new), expected)
            self.assertEqual(count_changed_nodes(new, old), expected)
            self.assertEqual(count_changed_nodes_repeated_keys(old, new), expected)
            self.assertLessEqual(expected, size(old) + size(new))

            changes = list_changes(old, new)
            self.assertEqual(len(changes), expected)
            # Replaying the list on the old menu must give the new menu.
            state = dict(addresses(old, step_key))
            for c in changes:
                if c.kind == "added":
                    self.assertNotIn(c.path, state)
                    self.assertIsNone(c.old_value)
                else:
                    self.assertEqual(state.pop(c.path), c.old_value)
                if c.kind != "removed":
                    state[c.path] = c.new_value
                else:
                    self.assertIsNone(c.new_value)
            self.assertEqual(state, dict(addresses(new, step_key)))

    def test_repeated_siblings(self):
        rng = random.Random(25)
        for _ in range(3000):
            old, new = random_tree(rng, 12, True), random_tree(rng, 12, True)
            self.assertEqual(count_changed_nodes_by_index(old, new),
                             brute_count(old, new, step_index))
            self.assertEqual(count_changed_nodes_repeated_keys(old, new),
                             brute_count(old, new, step_occurrence))

    def test_moves(self):
        rng = random.Random(26)
        for _ in range(3000):
            old, new = random_unique_tree(rng), random_unique_tree(rng)
            got = count_changed_nodes_with_moves(old, new)
            self.assertEqual(got, brute_moves(old, new))
            self.assertLessEqual(got, count_changed_nodes(old, new))


if __name__ == "__main__":
    unittest.main()
