"""Tests for w011. The brute force below stores only a parent list and recomputes everything."""
import random
import unittest

from solution import DeepOrgTree, FastAddOrgTree, OrgTree, run_commands

SOURCE_INPUT = """3 2 5
1 -1
2 1
3 1
SCORE 1
ADD 4 1
SCORE 1
PARENT 4
SCORE 2
"""


class BruteForce:
    """A literal reading of the rules: no stored scores and no stored child lists."""

    def __init__(self, records, k):
        self.rows = list(records)
        self.k = k

    def reports(self, eid):
        return [e for e, m in self.rows if m == eid]

    def levels(self, eid):
        level = [eid]
        while level:
            yield level
            level = [r for e in level for r in self.reports(e)]

    def score(self, eid):
        return sum(len(level) for level in self.levels(eid))

    def parent(self, eid):
        return dict(self.rows)[eid]

    def add(self, new_eid, manager_eid):
        for level in self.levels(manager_eid):
            for eid in level:
                if len(self.reports(eid)) < self.k:
                    self.rows.append((new_eid, eid))
                    return eid
        raise AssertionError("a leaf has room because k >= 1")


def chain(n):
    return [(0, -1)] + [(i, i - 1) for i in range(1, n)]


def random_records(rng, n, k, eids):
    """A random valid tree whose rows are shuffled, so a report can precede its manager."""
    count = {}
    rows = []
    for i in range(n):
        if i == 0:
            rows.append((eids[0], -1))
        else:
            open_managers = [e for e in eids[:i] if count[e] < k]
            manager = rng.choice(open_managers[-3:] if rng.random() < 0.5 else open_managers)
            count[manager] += 1
            rows.append((eids[i], manager))
        count[eids[i]] = 0
    rng.shuffle(rows)
    return rows


class SharedTests:
    """Every tree type must pass each of these. The three small classes below run them."""

    tree_type = OrgTree

    def test_source_example(self):
        t = self.tree_type
        self.assertEqual(run_commands(SOURCE_INPUT, t), [3, 2, 4, 2, 2])

    def test_direct_room_wins_even_with_open_reports(self):
        t = self.tree_type
        tree = t([(1, -1), (2, 1), (3, 1)], 3)
        self.assertEqual(tree.add(4, 1), 1)
        self.assertEqual(tree.score(1), 4)

    def test_manager_exactly_at_limit_is_full(self):
        t = self.tree_type
        tree = t([(1, -1)], 2)
        self.assertEqual([tree.add(e, 1) for e in range(2, 9)], [1, 1, 2, 2, 3, 3, 4])
        self.assertEqual([tree.score(e) for e in range(1, 9)], [8, 4, 3, 2, 1, 1, 1, 1])

    def test_shallow_spot_beats_deeper_earlier_branch(self):
        # 2 is full and its report 4 has room, but 3 has room one level higher.
        t = self.tree_type
        tree = t([(1, -1), (2, 1), (3, 1), (4, 2), (5, 2)], 2)
        self.assertEqual(tree.add(6, 1), 3)
        self.assertEqual(tree.add(7, 1), 3)
        self.assertEqual(tree.add(8, 1), 4)

    def test_same_level_uses_insertion_order_and_not_eid_order(self):
        t = self.tree_type
        tree = t([(1, -1), (9, 1), (3, 1)], 2)
        self.assertEqual(tree.add(5, 1), 9)

    def test_added_report_comes_after_starting_reports(self):
        t = self.tree_type
        tree = t([(10, -1), (20, 10)], 2)
        self.assertEqual(tree.add(5, 10), 10)
        self.assertEqual([tree.add(e, 10) for e in (30, 31, 32)], [20, 20, 5])

    def test_search_stays_inside_the_managers_organization(self):
        t = self.tree_type
        tree = t([(1, -1), (2, 1), (3, 1), (4, 2), (5, 2)], 2)
        self.assertEqual(tree.add(6, 2), 4)
        self.assertEqual([tree.score(e) for e in (1, 2, 3, 4)], [6, 4, 1, 2])

    def test_parent(self):
        t = self.tree_type
        tree = t([(0, -1), (2, 0)], 1)
        self.assertEqual((tree.parent(0), tree.parent(2)), (-1, 0))
        self.assertEqual(tree.add(7, 0), 2)
        self.assertEqual(tree.parent(7), 2)

    def test_k_one_makes_a_chain(self):
        t = self.tree_type
        tree = t([(1, -1)], 1)
        self.assertEqual([tree.add(e, 1) for e in range(2, 7)], [1, 2, 3, 4, 5])
        self.assertEqual([tree.score(e) for e in range(1, 7)], [6, 5, 4, 3, 2, 1])

    def test_report_listed_before_manager(self):
        t = self.tree_type
        tree = t([(3, 2), (2, 1), (1, -1)], 2)
        self.assertEqual([tree.score(e) for e in (1, 2, 3)], [3, 2, 1])

    def test_invalid_starting_trees(self):
        bad = [
            ([], 1),
            ([(1, -1)], 0),
            ([(1, -1)], -1),
            ([(1, -1)], True),
            ([(1, -1), (2, -1)], 1),
            ([(1, -1), (1, -1)], 1),
            ([(1, -1), (2, 5)], 1),
            ([(1, -1), (2, 1), (3, 1)], 1),
            ([(1, -1), (2, 3), (3, 2)], 1),
            ([(1, 1)], 1),
            ([(-2, -1)], 1),
            ([(1, -1), (2, -2)], 1),
        ]
        t = self.tree_type
        for records, k in bad:
            with self.assertRaises(ValueError, msg=(records, k)):
                t(records, k)

    def test_invalid_operations_change_nothing(self):
        t = self.tree_type
        tree = t([(1, -1), (2, 1)], 1)
        for call in (lambda: tree.add(2, 1), lambda: tree.add(3, 99), lambda: tree.add(-1, 1),
                     lambda: tree.add(3, -1), lambda: tree.add(3, 3), lambda: tree.score(-1),
                     lambda: tree.score(3), lambda: tree.parent(-1), lambda: tree.parent(3)):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual((tree.score(1), tree.score(2)), (2, 1))
        self.assertEqual(tree.add(3, 1), 2)

    def test_long_chain_does_not_hit_the_recursion_limit(self):
        t = self.tree_type
        tree = t(chain(5000), 1)
        self.assertEqual(tree.score(0), 5000)
        self.assertEqual(tree.add(5000, 0), 4999)
        self.assertEqual((tree.score(0), tree.score(4999)), (5001, 2))

    def test_random_against_brute_force(self):
        rng = random.Random(20260812)
        for round_number in range(150):
            k = rng.randint(1, 4)
            n = rng.randint(1, 14)
            eids = rng.sample(range(100), 40)
            records = random_records(rng, n, k, eids)
            brute = BruteForce(records, k)
            tree = self.tree_type(records, k)
            # Low focus values send most ADDs to the CEO, which fills whole levels.
            focus = rng.choice([1, 3, 40])
            for i in range(n, 40):
                manager = eids[rng.randrange(min(i, focus))]
                expected = brute.add(eids[i], manager)
                probe = eids[rng.randrange(i + 1)]
                want = (expected, brute.score(probe), brute.parent(probe))
                got = (tree.add(eids[i], manager), tree.score(probe), tree.parent(probe))
                self.assertEqual(got, want, (round_number, records, k))
            self.assertEqual([tree.score(e) for e in eids], [brute.score(e) for e in eids])


class OrgTreeTests(SharedTests, unittest.TestCase):
    tree_type = OrgTree


class FastAddOrgTreeTests(SharedTests, unittest.TestCase):
    tree_type = FastAddOrgTree


class DeepOrgTreeTests(SharedTests, unittest.TestCase):
    tree_type = DeepOrgTree


class LargeInputs(unittest.TestCase):
    def test_fast_add_many_adds_to_the_ceo(self):
        # The starting tree is a full binary tree in level order, so the answers are known.
        n = 30000
        tree = FastAddOrgTree([(1, -1)] + [(i, i // 2) for i in range(2, n + 1)], 2)
        for new in range(n + 1, 2 * n + 1):
            self.assertEqual(tree.add(new, 1), new // 2)
        self.assertEqual(tree.score(1), 2 * n)

    def test_deep_tree_on_a_long_chain(self):
        n = 30000
        tree = DeepOrgTree(chain(n), 1)
        for new in range(n, n + 5000):
            self.assertEqual(tree.add(new, 0), new - 1)
        self.assertEqual(tree.score(0), n + 5000)
        self.assertEqual(tree.score(n), 5000)


class CrossChecks(unittest.TestCase):
    def test_three_types_agree_on_long_runs(self):
        # The brute force is too slow at this size, so the three types check each other.
        rng = random.Random(1107)
        for k in (1, 2, 3, 5):
            for focus in (1, 4, 400):
                trees = [t([(0, -1)], k) for t in (OrgTree, FastAddOrgTree, DeepOrgTree)]
                for new in range(1, 400):
                    manager = rng.randrange(min(new, focus))
                    spots = [tree.add(new, manager) for tree in trees]
                    self.assertEqual(len(set(spots)), 1, (k, focus, new, spots))
                for eid in range(400):
                    self.assertEqual(len({tree.score(eid) for tree in trees}), 1)

    def test_rejected_add_on_full_levels_changes_nothing(self):
        # The managers are full here, so a careless ADD could update a stored
        # search result before it notices the duplicate eid.
        for tree_type in (OrgTree, FastAddOrgTree, DeepOrgTree):
            with self.subTest(tree_type=tree_type.__name__):
                tree = tree_type([(0, -1), (1, 0), (2, 0)], 2)
                for bad in (0, 1, 2):
                    with self.assertRaises(ValueError):
                        tree.add(bad, 0)
                self.assertEqual([tree.add(e, 0) for e in (3, 4, 5, 6, 7)], [1, 1, 2, 2, 3])
                self.assertEqual([tree.score(e) for e in (0, 1, 2)], [8, 4, 3])


class TextInput(unittest.TestCase):
    def test_default_type_and_blank_lines(self):
        self.assertEqual(run_commands("\n" + SOURCE_INPUT + "\n"), [3, 2, 4, 2, 2])

    def test_no_operations(self):
        self.assertEqual(run_commands("1 1 0\n7 -1\n"), [])

    def test_bad_text(self):
        for text in ("", "1 1\n1 -1", "1 1 1\n1 -1", "1 1 0\n1 -1\nSCORE 1", "1 1 0\n1",
                     "1 1 1\n1 -1\nSCORE", "1 1 1\n1 -1\nADD 2", "1 1 1\n1 -1\nMOVE 1",
                     "1 1 1\n1 -1\nSCORE \u0661", "1 1 1\n1 -1\nSCORE 1_0", "1 1 1\n1 -1\nscore 1",
                     "0 1 0"):
            with self.assertRaises(ValueError, msg=repr(text)):
                run_commands(text)


if __name__ == "__main__":
    unittest.main()
