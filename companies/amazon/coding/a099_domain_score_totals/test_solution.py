import random
import unittest

from solution import DomainScores, best_leaf, leaf_scores, total_score

BAD_NAMES = ["", ".", ".com", "com.", "a..com", "a b.com", "a.com\n", None, 7, b"com"]


def slow_total(table, host):
    """Drop one label at a time and look each name up."""
    labels = host.split(".")
    return sum(table.get(".".join(labels[i:]), 0) for i in range(len(labels)))


def slow_leaves(table):
    """Compare every pair of names."""
    return {
        name: slow_total(table, name)
        for name in table
        if not any(other.endswith("." + name) for other in table)
    }


class LeafScores(unittest.TestCase):
    def test_source_formula(self):
        table = {"com": 1, "domain.com": 10, "mail.domain.com": 100}
        self.assertEqual(leaf_scores(table), {"mail.domain.com": 111})

    def test_branches(self):
        table = {"com": 1, "domain.com": 10, "mail.domain.com": 100,
                 "web.domain.com": 200, "org": 5}
        self.assertEqual(leaf_scores(table),
                         {"mail.domain.com": 111, "web.domain.com": 211, "org": 5})

    def test_missing_parent_adds_zero(self):
        self.assertEqual(leaf_scores({"com": 1, "a.b.com": 7}), {"a.b.com": 8})

    def test_whole_labels_only(self):
        table = {"domain.com": 10, "mydomain.com": 3}
        self.assertEqual(leaf_scores(table), table)

    def test_input_order_does_not_matter(self):
        self.assertEqual(leaf_scores({"x.a.com": 4, "com": 1, "a.com": 2}), {"x.a.com": 7})

    def test_empty_and_single(self):
        self.assertEqual(leaf_scores({}), {})
        self.assertEqual(leaf_scores({"com": 9}), {"com": 9})

    def test_zero_and_negative(self):
        self.assertEqual(leaf_scores({"com": -5, "a.com": 0, "b.com": 5}),
                         {"a.com": -5, "b.com": 0})

    def test_repeated_labels(self):
        self.assertEqual(leaf_scores({"com": 1, "com.com": 2, "com.com.com": 4}),
                         {"com.com.com": 7})

    def test_case(self):
        self.assertEqual(leaf_scores({"COM": 1, "Mail.Com": 2}), {"mail.com": 3})
        with self.assertRaises(ValueError):
            leaf_scores({"a.com": 1, "A.com": 1})

    def test_input_is_not_changed(self):
        table = {"com": 1, "a.com": 2}
        leaf_scores(table)
        self.assertEqual(table, {"com": 1, "a.com": 2})

    def test_bad_input(self):
        for name in BAD_NAMES:
            with self.subTest(name=name), self.assertRaises(ValueError):
                leaf_scores({name: 1})
        for score in (True, 1.5, "3", None):
            with self.subTest(score=score), self.assertRaises(ValueError):
                leaf_scores({"com": score})

    def test_very_deep_name(self):
        deep = ".".join(["a"] * 20_000)
        self.assertEqual(leaf_scores({"a": 1, "a.a": 2, deep: 4}), {deep: 7})

    def test_two_deep_names_that_split_at_the_end(self):
        shared = ".".join(["a"] * 5_000)
        table = {shared: 3, "x." + shared: 1, "y." + shared: -9}
        self.assertEqual(leaf_scores(table), {"x." + shared: 4, "y." + shared: -6})

    def test_child_listed_with_zero_hides_its_parent(self):
        self.assertEqual(leaf_scores({"a.com": 7, "x.y.a.com": 0}), {"x.y.a.com": 7})

    def test_non_ascii_names_and_digits(self):
        table = {"\u0663.com": 2, "3.com": 5, "com": 1, "\u00c9.com": 4}
        self.assertEqual(leaf_scores(table),
                         {"\u0663.com": 3, "3.com": 6, "\u00e9.com": 5})

    def test_large_table(self):
        table = {"com": 1}
        for i in range(300):
            table[f"d{i}.com"] = i
            for j in range(100):
                table[f"h{j}.d{i}.com"] = j
        result = leaf_scores(table)
        self.assertEqual(len(result), 30_000)
        self.assertEqual(result["h99.d299.com"], 399)


class TotalScore(unittest.TestCase):
    TABLE = {"com": 1, "domain.com": 10, "mail.domain.com": 100}

    def test_every_level(self):
        for host, want in [("com", 1), ("domain.com", 11), ("mail.domain.com", 111),
                           ("MAIL.domain.com", 111)]:
            self.assertEqual(total_score(self.TABLE, host), want)

    def test_unlisted_hosts(self):
        for host, want in [("x.y.domain.com", 11), ("other.com", 1), ("org", 0),
                           ("mail.org", 0), ("xdomain.com", 1)]:
            self.assertEqual(total_score(self.TABLE, host), want)
        self.assertEqual(total_score({}, "a.com"), 0)

    def test_gap_in_chain(self):
        self.assertEqual(total_score({"com": 1, "a.b.c.com": 5}, "z.a.b.c.com"), 6)

    def test_bad_host(self):
        for name in BAD_NAMES:
            with self.subTest(name=name), self.assertRaises(ValueError):
                total_score(self.TABLE, name)


class BestLeaf(unittest.TestCase):
    def test_largest(self):
        self.assertEqual(best_leaf({"com": 1, "a.com": 2, "org": 9}), ("org", 9))

    def test_middle_name_is_not_a_leaf(self):
        self.assertEqual(best_leaf({"com": 50, "a.com": -10}), ("a.com", 40))

    def test_tie_and_empty(self):
        self.assertEqual(best_leaf({"b.com": 3, "a.com": 3, "c.com": 3}), ("a.com", 3))
        self.assertIsNone(best_leaf({}))

    def test_all_negative(self):
        self.assertEqual(best_leaf({"a": -3, "b": -2}), ("b", -2))


class ChangingTable(unittest.TestCase):
    def test_starts_empty(self):
        table = DomainScores()
        self.assertEqual(table.leaf_totals(), {})
        self.assertEqual(table.total("com"), 0)

    def test_set_replaces(self):
        table = DomainScores({"com": 1, "a.com": 2})
        table.set_score("COM", 10)
        self.assertEqual(table.leaf_totals(), {"a.com": 12})

    def test_new_name_below_a_leaf(self):
        table = DomainScores({"com": 1})
        table.set_score("x.a.com", 5)
        self.assertEqual(table.leaf_totals(), {"x.a.com": 6})

    def test_remove_leaf_exposes_parent_across_a_gap(self):
        table = DomainScores({"com": 1, "x.y.com": 5})
        table.remove("x.y.com")
        self.assertEqual(table.leaf_totals(), {"com": 1})
        self.assertEqual(table.total("x.y.com"), 1)

    def test_remove_keeps_siblings_and_children(self):
        table = DomainScores({"com": 1, "a.com": 2, "x.a.com": 4, "y.a.com": 8})
        table.remove("x.a.com")
        self.assertEqual(table.leaf_totals(), {"y.a.com": 11})
        table.remove("a.com")
        self.assertEqual(table.leaf_totals(), {"y.a.com": 9})

    def test_removed_middle_name_can_be_listed_again(self):
        table = DomainScores({"com": 1, "a.com": 2, "x.a.com": 4})
        table.remove("a.com")
        with self.assertRaises(KeyError):
            table.remove("a.com")
        table.remove("x.a.com")
        self.assertEqual(table.leaf_totals(), {"com": 1})
        table.set_score("a.com", 0)
        self.assertEqual(table.leaf_totals(), {"a.com": 1})

    def test_remove_last_name(self):
        table = DomainScores({"a.b.c": 1})
        table.remove("a.b.c")
        self.assertEqual(table.leaf_totals(), {})

    def test_remove_missing(self):
        table = DomainScores({"a.b.com": 1})
        for name in ("org", "b.com", "x.a.b.com"):
            with self.subTest(name=name), self.assertRaises(KeyError):
                table.remove(name)
        self.assertEqual(table.leaf_totals(), {"a.b.com": 1})

    def test_bad_call_changes_nothing(self):
        table = DomainScores({"com": 1})
        with self.assertRaises(ValueError):
            table.set_score("a.com", 1.5)
        with self.assertRaises(ValueError):
            table.set_score("a..com", 1)
        with self.assertRaises(ValueError):
            table.remove("")
        self.assertEqual(table.leaf_totals(), {"com": 1})


class RandomAgainstBruteForce(unittest.TestCase):
    @staticmethod
    def name(rng):
        return ".".join(rng.choice(["a", "b", "ab", "com"]) for _ in range(rng.randint(1, 4)))

    def test_static(self):
        rng = random.Random(99)
        for _ in range(1500):
            table = {self.name(rng): rng.randint(-4, 4) for _ in range(rng.randint(0, 12))}
            want = slow_leaves(table)
            self.assertEqual(leaf_scores(table), want)
            best = min(((-t, n) for n, t in want.items()), default=None)
            self.assertEqual(best_leaf(table), best and (best[1], -best[0]))
            host = self.name(rng)
            self.assertEqual(total_score(table, host), slow_total(table, host))

    def test_changes(self):
        rng = random.Random(100)
        for _ in range(100):
            model, table = {}, DomainScores()
            for _ in range(60):
                name = self.name(rng)
                if rng.random() < 0.55:
                    model[name] = rng.randint(-4, 4)
                    table.set_score(name, model[name])
                else:
                    if model and rng.random() < 0.8:
                        name = rng.choice(sorted(model))
                    if name in model:
                        del model[name]
                        table.remove(name)
                    else:
                        with self.assertRaises(KeyError):
                            table.remove(name)
                self.assertEqual(table.leaf_totals(), slow_leaves(model))
                host = self.name(rng)
                self.assertEqual(table.total(host), slow_total(model, host))


if __name__ == "__main__":
    unittest.main()
