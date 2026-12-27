import random
import unittest
from fractions import Fraction

from solution import AdTree, ReadHeavyAdTree, run_commands

DAY = "2024-01-01"
OTHER = "2024-01-02"
CLASSES = (AdTree, ReadHeavyAdTree)

SOURCE_INPUT = """13
ADD C -
ADD G1 C
ADD A1 C
ADD A2 G1
ADD A3 G1
EVENT A1 2024-01-01 IMPRESSION
EVENT A1 2024-01-01 IMPRESSION
EVENT A1 2024-01-01 CLICK
EVENT A2 2024-01-01 IMPRESSION
EVENT A3 2024-01-01 IMPRESSION
EVENT A3 2024-01-01 CLICK
WORST C 2024-01-01 2
WORST G1 2024-01-01 1
"""


def build(cls, pairs):
    tree = cls()
    for node, parent in pairs:
        tree.add_ad_entity(node, parent)
    return tree


def feed(tree, ad, clicks, impressions, date=DAY):
    for _ in range(impressions):
        tree.consume_event(ad, date, "IMPRESSION")
    for _ in range(clicks):
        tree.consume_event(ad, date, "CLICK")


def example(cls):
    tree = build(cls, [("C", "-"), ("G1", "C"), ("A1", "C"), ("A2", "G1"), ("A3", "G1")])
    feed(tree, "A1", 1, 2)
    feed(tree, "A2", 0, 1)
    feed(tree, "A3", 1, 1)
    return tree


class TreeTests(unittest.TestCase):
    def test_source_example(self):
        for cls in CLASSES:
            tree = example(cls)
            self.assertEqual(tree.get_worst_k("C", DAY, 2), ["A2", "A1"])
            self.assertEqual(tree.get_worst_k("G1", DAY, 1), ["A2"])

    def test_other_date_leaf_query_and_large_k(self):
        for cls in CLASSES:
            tree = example(cls)
            self.assertEqual(tree.get_worst_k("C", OTHER, 5), ["A1", "A2", "A3"])
            self.assertEqual(tree.get_worst_k("A3", DAY, 4), ["A3"])
            self.assertEqual(tree.get_worst_k("C", DAY, 100), ["A2", "A1", "A3"])

    def test_k_zero_and_negative(self):
        for cls in CLASSES:
            tree = example(cls)
            self.assertEqual(tree.get_worst_k("C", DAY, 0), [])
            with self.assertRaises(ValueError):
                tree.get_worst_k("C", DAY, -1)

    def test_rollup_per_date(self):
        for cls in CLASSES:
            tree = example(cls)
            feed(tree, "A2", 2, 3, date=OTHER)
            self.assertEqual(tree.get_stats("C", DAY), (2, 4))
            self.assertEqual(tree.get_stats("G1", DAY), (1, 2))
            self.assertEqual(tree.get_stats("A1", DAY), (1, 2))
            self.assertEqual(tree.get_stats("C", OTHER), (2, 3))
            self.assertEqual(tree.get_stats("A1", OTHER), (0, 0))

    def test_equal_fractions_tie_by_string_order(self):
        for cls in CLASSES:
            tree = build(cls, [("C", "-"), ("A2", "C"), ("A10", "C"), ("B", "C")])
            feed(tree, "A2", 1, 2)
            feed(tree, "A10", 2, 4)
            feed(tree, "B", 1, 3)
            self.assertEqual(tree.get_worst_k("C", DAY, 3), ["B", "A10", "A2"])

    def test_close_fractions_are_not_tied(self):
        for cls in CLASSES:
            tree = build(cls, [("C", "-"), ("a", "C"), ("b", "C")])
            feed(tree, "a", 1000, 1001)
            feed(tree, "b", 999, 1000)
            self.assertEqual(tree.get_worst_k("C", DAY, 2), ["b", "a"])

    def test_clicks_without_impressions_are_ctr_zero(self):
        for cls in CLASSES:
            tree = build(cls, [("C", "-"), ("a", "C"), ("b", "C")])
            feed(tree, "b", 3, 0)
            feed(tree, "a", 1, 10)
            self.assertEqual(tree.get_worst_k("C", DAY, 2), ["b", "a"])
            feed(tree, "b", 0, 1)  # b jumps from CTR 0 to CTR 3
            self.assertEqual(tree.get_worst_k("C", DAY, 2), ["a", "b"])

    def test_positive_ctr_can_fall_back(self):
        for cls in CLASSES:
            tree = build(cls, [("C", "-"), ("a", "C"), ("b", "C")])
            feed(tree, "a", 1, 1)
            feed(tree, "b", 1, 2)
            feed(tree, "a", 0, 9)
            self.assertEqual(tree.get_worst_k("C", DAY, 2), ["a", "b"])

    def test_childless_group_counts_as_ad_until_it_gets_a_child(self):
        for cls in CLASSES:
            tree = build(cls, [("C", "-"), ("G", "C")])
            self.assertEqual(tree.get_worst_k("C", DAY, 5), ["G"])
            tree.add_ad_entity("z", "G")
            self.assertEqual(tree.get_worst_k("C", DAY, 5), ["z"])
            self.assertEqual(tree.get_worst_k("G", DAY, 5), ["z"])

    def test_group_that_got_events_as_ad_rejects_children(self):
        for cls in CLASSES:
            tree = build(cls, [("C", "-"), ("G", "C")])
            tree.consume_event("G", DAY, "IMPRESSION")
            with self.assertRaises(ValueError):
                tree.add_ad_entity("z", "G")
            self.assertEqual(tree.get_worst_k("C", DAY, 5), ["G"])

    def test_two_campaigns_stay_separate(self):
        for cls in CLASSES:
            tree = build(cls, [("C", "-"), ("D", "-"), ("a", "C"), ("b", "D")])
            feed(tree, "a", 1, 1)
            self.assertEqual(tree.get_worst_k("C", DAY, 5), ["a"])
            self.assertEqual(tree.get_stats("D", DAY), (0, 0))

    def test_bad_input_raises(self):
        for cls in CLASSES:
            tree = example(cls)
            bad = [
                (tree.add_ad_entity, ("", "C")),
                (tree.add_ad_entity, ("-", "C")),
                (tree.add_ad_entity, ("A1", "C")),
                (tree.add_ad_entity, ("x", "nope")),
                (tree.consume_event, ("nope", DAY, "CLICK")),
                (tree.consume_event, ("G1", DAY, "CLICK")),
                (tree.consume_event, ("A1", "", "CLICK")),
                (tree.consume_event, ("A1", DAY, "click")),
                (tree.get_worst_k, ("nope", DAY, 1)),
                (tree.get_stats, ("nope", DAY)),
            ]
            for func, args in bad:
                with self.subTest(cls=cls.__name__, args=args):
                    with self.assertRaises(ValueError):
                        func(*args)
            self.assertEqual(tree.get_stats("C", DAY), (2, 4))
            self.assertEqual(tree.get_worst_k("C", DAY, 9), ["A2", "A1", "A3"])

    def test_deep_chain_needs_no_recursion(self):
        for cls in CLASSES:
            tree = cls()
            tree.add_ad_entity("n0", "-")
            for i in range(1, 3000):
                tree.add_ad_entity(f"n{i}", f"n{i - 1}")
            tree.consume_event("n2999", DAY, "IMPRESSION")
            self.assertEqual(tree.get_stats("n0", DAY), (0, 1))
            self.assertEqual(tree.get_worst_k("n0", DAY, 1), ["n2999"])


class AdversarialTests(unittest.TestCase):
    def test_every_ad_positive_and_k_below_the_count(self):
        # No Ad has CTR 0, so the whole answer comes from the positive ones.
        for cls in CLASSES:
            tree = build(cls, [("C", "-"), ("9", "C"), ("10", "C"), ("\u00e9", "C")])
            for ad in ("9", "10", "\u00e9"):
                feed(tree, ad, 1, 1)
            self.assertEqual(tree.get_worst_k("C", DAY, 2), ["10", "9"])
            self.assertEqual(tree.get_worst_k("C", DAY, 1), ["10"])

    def test_zero_ctr_with_traffic_ties_with_no_traffic(self):
        for cls in CLASSES:
            tree = build(cls, [("C", "-"), ("c", "C"), ("b", "C"), ("a", "C")])
            feed(tree, "a", 1, 1)
            feed(tree, "b", 0, 5)
            self.assertEqual(tree.get_worst_k("C", DAY, 1), ["b"])
            self.assertEqual(tree.get_worst_k("C", DAY, 2), ["b", "c"])
            self.assertEqual(tree.get_worst_k("C", DAY, 3), ["b", "c", "a"])

    def test_root_that_got_events_stays_an_ad(self):
        for cls in CLASSES:
            tree = build(cls, [("x", "-")])
            tree.consume_event("x", DAY, "CLICK")
            with self.assertRaises(ValueError):
                tree.add_ad_entity("y", "x")
            self.assertEqual(tree.get_worst_k("x", OTHER, 3), ["x"])


class ProgramTests(unittest.TestCase):
    def test_source_input(self):
        self.assertEqual(run_commands(SOURCE_INPUT), "A2,A1\nA2")

    def test_windows_newlines_and_trailing_blank_lines(self):
        text = SOURCE_INPUT.replace("\n", "\r\n") + "\n\n"
        self.assertEqual(run_commands(text), "A2,A1\nA2")

    def test_k_zero_keeps_its_line(self):
        text = "3\nADD C -\nWORST C d 0\nWORST C d 1"
        self.assertEqual(run_commands(text), "\nC")

    def test_no_queries(self):
        self.assertEqual(run_commands("0"), "")
        self.assertEqual(run_commands("1\nADD C -"), "")

    def test_malformed(self):
        for text in (
            "",
            "2\nADD C -",
            "0\nADD C -",
            "-1",
            "\u0661\nADD C -",
            "1\nADD C",
            "1\nDROP C -",
            "2\nADD C -\nWORST C d -1",
            "2\nADD C -\nWORST C d \u0661",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    run_commands(text)


class RandomizedTests(unittest.TestCase):
    """Compare both classes with a brute force that replays the event log."""

    @staticmethod
    def brute(parents, events, node, date, k):
        def under(n):
            while n != "-":
                if n == node:
                    return True
                n = parents[n]
            return False

        inner = set(parents.values())
        rows = []
        for ad in parents:
            if ad in inner or not under(ad):
                continue
            kinds = [t for a, d, t in events if a == ad and d == date]
            shown = kinds.count("IMPRESSION")
            ctr = Fraction(kinds.count("CLICK"), shown) if shown else Fraction(0)
            rows.append((ctr, ad))
        return [ad for _, ad in sorted(rows)][:k]

    def test_random_operations(self):
        rng = random.Random(86)
        for _ in range(150):
            trees = [cls() for cls in CLASSES]
            parents, events, used = {}, [], set()
            for _ in range(120):
                roll = rng.random()
                if roll < 0.2 or not parents:
                    node = f"n{rng.randrange(1000)}"
                    open_parents = [p for p in parents if p not in used]
                    parent = rng.choice(open_parents) if open_parents and rng.random() < 0.9 else "-"
                    if node in parents:
                        continue
                    for tree in trees:
                        tree.add_ad_entity(node, parent)
                    parents[node] = parent
                elif roll < 0.7:
                    inner = set(parents.values())
                    ad = rng.choice([n for n in parents if n not in inner])
                    date = rng.choice((DAY, OTHER))
                    kind = rng.choice(("CLICK", "IMPRESSION"))
                    for tree in trees:
                        tree.consume_event(ad, date, kind)
                    events.append((ad, date, kind))
                    used.add(ad)
                else:
                    node = rng.choice(list(parents))
                    date = rng.choice((DAY, OTHER))
                    k = rng.randrange(8)
                    expected = self.brute(parents, events, node, date, k)
                    for tree in trees:
                        self.assertEqual(tree.get_worst_k(node, date, k), expected)


if __name__ == "__main__":
    unittest.main()
