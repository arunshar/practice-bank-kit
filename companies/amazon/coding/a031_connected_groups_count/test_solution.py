import random
import unittest

from solution import (
    GroupTracker,
    closes_cycle,
    count_groups,
    count_groups_second_way,
    group_sizes,
    link_accounts,
)

COUNT_CASES = [
    (6, [(0, 1), (1, 2), (3, 4)], 3),
    (4, [], 4),
    (4, [(0, 1), (2, 3), (1, 2)], 1),
    (3, [(0, 1), (1, 0), (2, 2)], 2),
    (0, [], 0),
    (1, [], 1),
    (1, [(0, 0)], 1),
    (2, [(1, 0)], 1),
]

BAD_INPUTS = [
    (-1, []),
    (3, [(0, -1)]),
    (3, [(-1, 0)]),
    (3, [(0, 3)]),
    (3, [(3, 0)]),
    (0, [(0, 0)]),
    (3, [(0, True)]),
    (3, [(0, "1")]),
    (3, [(0, 1.0)]),
]


def brute_groups(n, links):
    """Transitive closure by repeated passes over a reachability matrix."""
    reach = [[i == j for j in range(n)] for i in range(n)]
    for a, b in links:
        reach[a][b] = reach[b][a] = True
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if reach[i][k] and reach[k][j]:
                    reach[i][j] = True
    return {frozenset(j for j in range(n) if reach[i][j]) for i in range(n)}


def brute_accounts(accounts):
    """Merge any two groups with a common attribute until nothing changes."""
    groups = [({name}, set(attrs)) for name, attrs in accounts.items()]
    changed = True
    while changed:
        changed = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if groups[i][1] & groups[j][1]:
                    names, attrs = groups.pop(j)
                    groups[i][0].update(names)
                    groups[i][1].update(attrs)
                    changed = True
                    break
            if changed:
                break
    return sorted(sorted(names) for names, _ in groups)


def random_case(rng):
    n = rng.randint(1, 8)
    links = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(0, 9))]
    return n, links


class CountTests(unittest.TestCase):
    def test_examples_and_edges(self):
        for n, links, expected in COUNT_CASES:
            with self.subTest(n=n, links=links):
                self.assertEqual(count_groups(n, links), expected)
                self.assertEqual(count_groups_second_way(n, links), expected)

    def test_invalid_input(self):
        functions = (count_groups, count_groups_second_way, group_sizes, closes_cycle)
        for function in functions:
            for n, links in BAD_INPUTS:
                with self.subTest(function=function.__name__, n=n, links=links):
                    with self.assertRaises(ValueError):
                        function(n, links)

    def test_links_may_be_a_one_pass_iterable(self):
        links = [(0, 1), (1, 2)]
        self.assertEqual(count_groups(4, iter(links)), 2)
        self.assertEqual(count_groups_second_way(4, iter(links)), 2)

    def test_input_is_not_changed(self):
        links = [(2, 1), (1, 0)]
        count_groups(3, links)
        count_groups_second_way(3, links)
        self.assertEqual(links, [(2, 1), (1, 0)])

    def test_long_chain(self):
        n = 100_000
        chain = [(i, i + 1) for i in range(n - 1)]
        for links in (chain, chain[::-1]):
            self.assertEqual(count_groups(n, links), 1)
            self.assertEqual(count_groups_second_way(n, links), 1)
        del chain[n // 2]
        self.assertEqual(count_groups(n, chain), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(1500):
            n, links = random_case(rng)
            expected = brute_groups(n, links)
            self.assertEqual(count_groups(n, links), len(expected), (n, links))
            self.assertEqual(count_groups_second_way(n, links), len(expected), (n, links))


class SizeTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(group_sizes(6, [(0, 1), (1, 2), (3, 4)]), [3, 2, 1])
        self.assertEqual(group_sizes(0, []), [])
        self.assertEqual(group_sizes(2, [(0, 0), (1, 1)]), [1, 1])

    def test_equal_sizes_all_appear(self):
        self.assertEqual(group_sizes(5, [(0, 4), (1, 3), (3, 1)]), [2, 2, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(1000):
            n, links = random_case(rng)
            expected = sorted(map(len, brute_groups(n, links)), reverse=True)
            self.assertEqual(group_sizes(n, links), expected, (n, links))


class CycleTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            closes_cycle(4, [(0, 1), (1, 2), (0, 2), (2, 3)]),
            [False, False, True, False],
        )

    def test_self_link_repeated_link_and_no_links(self):
        self.assertEqual(closes_cycle(2, [(0, 0)]), [True])
        self.assertEqual(closes_cycle(2, [(0, 1), (0, 1), (1, 0)]), [False, True, True])
        self.assertEqual(closes_cycle(3, []), [])

    def test_joining_two_groups_is_not_a_cycle(self):
        self.assertEqual(closes_cycle(4, [(0, 1), (2, 3), (1, 2), (3, 0)]),
                         [False, False, False, True])

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(700):
            n, links = random_case(rng)
            expected = [
                any(a in group and b in group for group in brute_groups(n, links[:i]))
                for i, (a, b) in enumerate(links)
            ]
            self.assertEqual(closes_cycle(n, links), expected, (n, links))


class AccountTests(unittest.TestCase):
    def test_example(self):
        accounts = {"ann": ["e:1", "p:7"], "bob": ["p:7", "e:2"],
                    "cat": ["e:2"], "dan": ["e:9"]}
        self.assertEqual(link_accounts(accounts), [["ann", "bob", "cat"], ["dan"]])

    def test_empty_and_no_attributes(self):
        self.assertEqual(link_accounts({}), [])
        self.assertEqual(link_accounts({"b": [], "a": []}), [["a"], ["b"]])

    def test_output_order_does_not_follow_input_order(self):
        accounts = {"z": ["1"], "m": ["2"], "a": ["1"], "b": ["2"]}
        self.assertEqual(link_accounts(accounts), [["a", "z"], ["b", "m"]])

    def test_exact_match_and_repeats(self):
        self.assertEqual(link_accounts({"a": ["X", "X"], "b": ["x"]}), [["a"], ["b"]])

    def test_attribute_equal_to_a_name_does_not_link(self):
        self.assertEqual(link_accounts({"a": ["b"], "b": ["q"]}), [["a"], ["b"]])

    def test_bare_string_is_rejected(self):
        with self.assertRaises(ValueError):
            link_accounts({"a": "e:1"})

    def test_popular_attribute(self):
        accounts = {f"u{i:05d}": ["shared"] for i in range(20_000)}
        self.assertEqual(link_accounts(accounts), [sorted(accounts)])

    def test_random_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(1000):
            names = rng.sample("abcdefgh", rng.randint(0, 8))
            accounts = {name: [str(rng.randrange(9)) for _ in range(rng.randint(0, 3))]
                        for name in names}
            self.assertEqual(link_accounts(accounts), brute_accounts(accounts), accounts)


class AdversarialTests(unittest.TestCase):
    def test_repeats_and_self_links_never_lower_the_count(self):
        links = [(1, 2), (2, 1), (1, 2), (0, 0), (3, 3)] * 50
        self.assertEqual(count_groups(4, links), 3)
        self.assertEqual(count_groups_second_way(4, links), 3)
        self.assertEqual(group_sizes(4, links), [2, 1, 1])
        self.assertEqual(closes_cycle(4, links), [False] + [True] * 249)

    def test_pairwise_merges_reach_the_deepest_trees(self):
        # Equal-sized trees are joined through their last items each round.
        n, step, links = 1024, 1, []
        while step < n:
            links += [(i + step - 1, i + 2 * step - 1) for i in range(0, n, 2 * step)]
            step *= 2
        self.assertEqual(group_sizes(n, links), [n])
        self.assertEqual(group_sizes(n, links[:-1]), [n // 2, n // 2])

    def test_late_account_joins_two_older_groups(self):
        accounts = {"a": ["1"], "b": ["2"], "c": ["3"], "z": iter(["3", "1"])}
        self.assertEqual(link_accounts(accounts), [["a", "c", "z"], ["b"]])

    def test_empty_and_non_ascii_attributes_match_exactly(self):
        accounts = {"a": [""], "b": [""], "c": ["1"], "d": ["\u0661"]}
        self.assertEqual(link_accounts(accounts), [["a", "b"], ["c"], ["d"]])


class TrackerTests(unittest.TestCase):
    def test_mixed_updates_and_queries(self):
        tracker = GroupTracker(4)
        self.assertEqual(tracker.group_count(), 4)
        self.assertFalse(tracker.same_group(0, 1))
        self.assertTrue(tracker.same_group(2, 2))
        self.assertTrue(tracker.add_link(0, 1))
        self.assertFalse(tracker.add_link(1, 0))
        self.assertEqual(tracker.group_count(), 3)
        self.assertEqual(tracker.group_size(1), 2)
        self.assertEqual(tracker.group_size(3), 1)
        self.assertTrue(tracker.same_group(1, 0))

    def test_invalid_labels_leave_state_alone(self):
        with self.assertRaises(ValueError):
            GroupTracker(-1)
        tracker = GroupTracker(3)
        for bad in (-1, 3):
            with self.assertRaises(ValueError):
                tracker.add_link(0, bad)
            with self.assertRaises(ValueError):
                tracker.group_size(bad)
            with self.assertRaises(ValueError):
                tracker.same_group(0, bad)
            with self.assertRaises(ValueError):
                tracker.same_group(bad, 0)
        self.assertEqual(tracker.group_count(), 3)

    def test_random_against_brute_force_after_every_link(self):
        rng = random.Random(35)
        for _ in range(200):
            n, links = random_case(rng)
            tracker = GroupTracker(n)
            for i, (a, b) in enumerate(links):
                tracker.add_link(a, b)
                groups = brute_groups(n, links[: i + 1])
                self.assertEqual(tracker.group_count(), len(groups))
                for x in range(n):
                    home = next(g for g in groups if x in g)
                    self.assertEqual(tracker.group_size(x), len(home))
                    for y in range(n):
                        self.assertEqual(tracker.same_group(x, y), y in home)


if __name__ == "__main__":
    unittest.main()
