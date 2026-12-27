import random
import unittest

from solution import (
    build_graph,
    count_mutual_friends,
    friends_of_everyone,
    mutual_friends,
    mutual_friends_of_all_pairs,
    mutual_friends_page,
    shared_ids,
    suggest_friends,
)

PAIRS = [(1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (4, 5), (3, 5)]


def example():
    return build_graph(PAIRS, users=[6])


def are_friends(pairs, a, b):
    """Brute force: scan the raw pair list."""
    return (a, b) in pairs or (b, a) in pairs


def brute_common(pairs, users, group):
    return [u for u in sorted(users) if all(are_friends(pairs, u, g) for g in group)]


class BuildGraphTest(unittest.TestCase):
    def test_both_directions_and_repeats(self):
        graph = build_graph([(0, 1), (1, 0), (0, 1)], users=[2, 2, 0])
        self.assertEqual(graph, {0: {1}, 1: {0}, 2: set()})

    def test_listing_a_user_keeps_friends(self):
        self.assertEqual(build_graph([(1, 2)], users=[1])[1], {2})

    def test_empty(self):
        self.assertEqual(build_graph([]), {})

    def test_bad_input(self):
        for pair in [(1, 1), (-1, 2), (2, -1), (True, 2), (2, "3"), (1.0, 2)]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                build_graph([pair])
        for user in [-1, False, "1"]:
            with self.subTest(user=user), self.assertRaises(ValueError):
                build_graph([], users=[user])


class QueryTest(unittest.TestCase):
    def test_examples(self):
        graph = example()
        for a, b, want in [(1, 2, [3, 4]), (3, 4, [1, 2, 5]), (1, 5, [3, 4]), (1, 6, []), (1, 1, [2, 3, 4])]:
            with self.subTest(a=a, b=b):
                self.assertEqual(mutual_friends(graph, a, b), want)
                self.assertEqual(mutual_friends(graph, b, a), want)
                self.assertEqual(count_mutual_friends(graph, a, b), len(want))

    def test_user_zero_is_a_valid_id(self):
        self.assertEqual(mutual_friends(build_graph([(0, 1), (0, 2)]), 1, 2), [0])

    def test_numeric_order(self):
        graph = build_graph([(a, f) for a in (1, 2) for f in (100, 9, 33, 8, 1000)])
        self.assertEqual(mutual_friends(graph, 1, 2), [8, 9, 33, 100, 1000])

    def test_bad_query(self):
        graph = build_graph([(0, 1), (1, 2)])
        for bad in [7, -1, True, "1"]:
            for call in (
                lambda: mutual_friends(graph, bad, 0),
                lambda: mutual_friends(graph, 0, bad),
                lambda: count_mutual_friends(graph, bad, 0),
                lambda: count_mutual_friends(graph, 0, bad),
                lambda: friends_of_everyone(graph, [0, bad]),
                lambda: mutual_friends_page(graph, 0, bad, 1),
                lambda: suggest_friends(graph, bad, 1),
            ):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call()

    def test_queries_leave_the_graph_alone(self):
        graph = example()
        before = {u: set(f) for u, f in graph.items()}
        mutual_friends(graph, 1, 2)
        friends_of_everyone(graph, [1, 2, 5])
        friends_of_everyone(graph, [6])
        suggest_friends(graph, 1, 5)
        mutual_friends_of_all_pairs(graph)
        self.assertEqual(graph, before)


class SharedIdsTest(unittest.TestCase):
    def test_cases(self):
        for xs, ys, want in [
            ([2, 5, 9], [1, 2, 3, 9, 12], [2, 9]),
            ([], [1], []),
            ([1], [], []),
            ([], [], []),
            ([5], [5], [5]),
            ([1, 2, 3], [1, 2, 3], [1, 2, 3]),
            ([0], list(range(100)), [0]),
            ([99], list(range(100)), [99]),
            ([100], list(range(100)), []),
            ([1, 3, 5], [2, 4, 6], []),
        ]:
            with self.subTest(xs=xs, ys=ys[:8]):
                self.assertEqual(shared_ids(xs, ys), want)
                self.assertEqual(shared_ids(ys, xs), want)

    def test_every_single_position(self):
        for size in range(1, 40):
            ys = list(range(0, 2 * size, 2))
            for x in range(-1, 2 * size + 1):
                self.assertEqual(shared_ids([x], ys), [x] if x in ys else [], (x, size))

    def test_random(self):
        rng = random.Random(91)
        for _ in range(500):
            xs = sorted(rng.sample(range(120), rng.randrange(0, 12)))
            ys = sorted(rng.sample(range(120), rng.randrange(0, 90)))
            want = [x for x in xs if x in ys]
            self.assertEqual(shared_ids(xs, ys), want)
            self.assertEqual(shared_ids(ys, xs), want)


class VariantTest(unittest.TestCase):
    def test_group(self):
        graph = example()
        self.assertEqual(friends_of_everyone(graph, [1, 2, 5]), [3, 4])
        self.assertEqual(friends_of_everyone(graph, (u for u in [3, 4, 4])), [1, 2, 5])
        self.assertEqual(friends_of_everyone(graph, [5]), [3, 4])
        self.assertEqual(friends_of_everyone(graph, [6, 1]), [])
        with self.assertRaises(ValueError):
            friends_of_everyone(graph, [])
        with self.assertRaises(ValueError):
            friends_of_everyone(graph, [6, 99])  # a bad member after an empty one

    def test_pages(self):
        graph = example()
        self.assertEqual(mutual_friends_page(graph, 3, 4, 2), ([1, 2], 2))
        self.assertEqual(mutual_friends_page(graph, 3, 4, 2, after=2), ([5], None))
        self.assertEqual(mutual_friends_page(graph, 3, 4, 3), ([1, 2, 5], None))
        self.assertEqual(mutual_friends_page(graph, 3, 4, 1, after=0), ([1], 1))
        self.assertEqual(mutual_friends_page(graph, 3, 4, 1, after=3), ([5], None))
        self.assertEqual(mutual_friends_page(graph, 3, 4, 2, after=5), ([], None))
        self.assertEqual(mutual_friends_page(graph, 1, 6, 2), ([], None))

    def test_page_zero_cursor(self):
        graph = build_graph([(a, f) for a in (1, 2) for f in (0, 3)])
        self.assertEqual(mutual_friends_page(graph, 1, 2, 1), ([0], 0))
        self.assertEqual(mutual_friends_page(graph, 1, 2, 1, after=0), ([3], None))

    def test_page_bad_input(self):
        for limit, after in [(0, None), (-1, None), (1, -1), (1, True)]:
            with self.subTest(limit=limit, after=after), self.assertRaises(ValueError):
                mutual_friends_page(example(), 3, 4, limit, after)

    def test_suggestions(self):
        graph = example()
        self.assertEqual(suggest_friends(graph, 1, 2), [5])
        self.assertEqual(suggest_friends(graph, 1, 0), [])
        self.assertEqual(suggest_friends(graph, 6, 3), [])
        with self.assertRaises(ValueError):
            suggest_friends(graph, 1, -1)
        # User 9 shares two friends with user 0, while users 3 and 4 share one each.
        ranked = build_graph([(0, 1), (0, 2), (1, 9), (2, 9), (1, 4), (2, 3)])
        self.assertEqual(suggest_friends(ranked, 0, 9), [9, 3, 4])
        self.assertEqual(suggest_friends(ranked, 0, 2), [9, 3])

    def test_all_pairs(self):
        self.assertEqual(
            mutual_friends_of_all_pairs(build_graph([(2, 1), (3, 2), (1, 3), (3, 4)])),
            {(1, 2): [3], (1, 3): [2], (2, 3): [1], (3, 4): []},
        )


class AdversarialTest(unittest.TestCase):
    def test_counts_must_be_real_integers(self):
        graph = example()
        for bad in (True, 1.5, 2.0, "2", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    mutual_friends_page(graph, 3, 4, bad)
                with self.assertRaises(ValueError):
                    suggest_friends(graph, 1, bad)

    def test_page_that_ends_exactly_on_the_limit(self):
        graph = build_graph([(a, f) for a in (0, 1) for f in (2, 3, 4, 5)])
        self.assertEqual(mutual_friends_page(graph, 0, 1, 2), ([2, 3], 3))
        self.assertEqual(mutual_friends_page(graph, 0, 1, 2, after=3), ([4, 5], None))

    def test_long_list_hit_on_every_gallop_edge(self):
        ys = list(range(200))
        for gap in range(1, 70):
            xs = [0, gap, 2 * gap, 199, 200]
            self.assertEqual(shared_ids(xs, ys), [x for x in xs if x < 200])


class RandomizedTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(2026)
        for _ in range(250):
            users = rng.sample(range(40), rng.randrange(1, 10))
            density = rng.random()
            pairs = [(a, b) for i, a in enumerate(users) for b in users[i + 1:] if rng.random() < density]
            graph = build_graph(pairs, users=users)
            a, b = rng.choice(users), rng.choice(users)
            want = brute_common(pairs, users, [a, b])
            self.assertEqual(mutual_friends(graph, a, b), want)
            self.assertEqual(count_mutual_friends(graph, a, b), len(want))

            group = [rng.choice(users) for _ in range(rng.randrange(1, 4))]
            self.assertEqual(friends_of_everyone(graph, group), brute_common(pairs, users, group))

            limit, pages, after = rng.randrange(1, 4), [], None
            while True:
                page, after = mutual_friends_page(graph, a, b, limit, after)
                pages.extend(page)
                if after is None:
                    break
                self.assertEqual(len(page), limit)
            self.assertEqual(pages, want)

            score = {
                u: len(brute_common(pairs, users, [a, u]))
                for u in users if u != a and not are_friends(pairs, a, u)
            }
            ranked = sorted((u for u in score if score[u]), key=lambda u: (-score[u], u))
            k = rng.randrange(0, 5)
            self.assertEqual(suggest_friends(graph, a, k), ranked[:k])

            expected = {
                (x, y): brute_common(pairs, users, [x, y])
                for x in users for y in users if x < y and are_friends(pairs, x, y)
            }
            self.assertEqual(mutual_friends_of_all_pairs(graph), expected)


if __name__ == "__main__":
    unittest.main()
