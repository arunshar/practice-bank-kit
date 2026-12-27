import random
import time
import unittest
from collections import Counter

from solution import (
    User,
    answer_text_query,
    build_users,
    precision_recall_at_k,
    random_recommend,
    random_recommend_one,
    recommend_from_pairs,
    top_k_jaccard,
    top_k_mutual_friends,
    top_k_popular,
    top_k_second_degree,
    top_k_with_fill,
    valid_recommend,
)

SOURCE_PAIRS = [(0, 1), (0, 2), (1, 3), (2, 3), (2, 4)]


def network(n, pairs):
    """Build linked users by hand, so these tests do not depend on build_users."""
    users = [User(i) for i in range(n)]
    for u, v in pairs:
        if u != v:
            users[u].friends.add(users[v])
            users[v].friends.add(users[u])
    return users


def ids(users):
    return [u.id for u in users]


def random_case(rng):
    n = rng.randint(1, 12)
    pairs = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(0, 30))]
    return n, pairs


def matrix(n, pairs):
    a = [[False] * n for _ in range(n)]
    for u, v in pairs:
        if u != v:
            a[u][v] = a[v][u] = True
    return a


def eligible(a, t):
    return [c for c in range(len(a)) if c != t and not a[t][c]]


def mutual(a, x, y):
    return sum(1 for z in range(len(a)) if a[x][z] and a[y][z])


class ValidRecommendTest(unittest.TestCase):
    def test_rejects_self_and_friends_only(self):
        users = network(6, SOURCE_PAIRS)
        self.assertEqual([valid_recommend(users[0], c) for c in users],
                         [False, False, False, True, True, True])

    def test_user_without_friends_is_still_rejected(self):
        users = network(2, [])
        self.assertIs(valid_recommend(users[0], users[0]), False)
        self.assertIs(valid_recommend(users[0], users[1]), True)


class RandomRecommendTest(unittest.TestCase):
    def test_valid_distinct_and_right_size(self):
        rng = random.Random(1)
        for _ in range(400):
            n, pairs = random_case(rng)
            users, a = network(n, pairs), matrix(n, pairs)
            t, k = rng.randrange(n), rng.randint(0, n + 2)
            got = ids(random_recommend(users[t], users, k, rng))
            allowed = eligible(a, t)
            self.assertEqual(len(got), min(k, len(allowed)))
            self.assertEqual(len(set(got)), len(got))
            self.assertLessEqual(set(got), set(allowed))

    def check_uniform(self, n, friends, k, trials):
        users = network(n, [(0, f) for f in friends])
        rng = random.Random(7)
        seen = Counter()
        for _ in range(trials):
            seen.update(ids(random_recommend(users[0], users, k, rng)))
        allowed = set(range(1, n)) - set(friends)
        self.assertEqual(set(seen), allowed)
        expected = trials * k / len(allowed)
        for c in allowed:
            self.assertLess(abs(seen[c] - expected), 0.12 * expected)

    def test_uniform_with_few_friends(self):
        self.check_uniform(12, [3, 4], 2, 20000)

    def test_uniform_with_many_friends(self):
        self.check_uniform(12, [1, 2, 3, 4, 5, 6, 7], 2, 10000)

    def test_same_seed_gives_same_answer(self):
        users = network(50, [(0, 1), (0, 2)])
        first = random_recommend(users[0], users, 5, random.Random(3))
        self.assertEqual(ids(first), ids(random_recommend(users[0], users, 5, random.Random(3))))

    def test_one(self):
        users = network(3, [(0, 1)])
        self.assertIs(random_recommend_one(users[0], users, random.Random(0)), users[2])
        users = network(3, [(0, 1), (0, 2)])
        self.assertIsNone(random_recommend_one(users[0], users, random.Random(0)))

    def test_negative_k(self):
        users = network(3, [])
        with self.assertRaises(ValueError):
            random_recommend(users[0], users, -1, random.Random(0))

    def test_many_calls_on_a_large_network(self):
        users = network(100_000, [(0, i) for i in range(1, 200)])
        rng = random.Random(5)
        start = time.perf_counter()
        for _ in range(3000):
            self.assertEqual(len(random_recommend(users[0], users, 5, rng)), 5)
        self.assertLess(time.perf_counter() - start, 2.0)


class RankingTest(unittest.TestCase):
    def test_source_example(self):
        users = network(6, SOURCE_PAIRS)
        self.assertEqual(ids(top_k_mutual_friends(users[0], 3)), [3, 4])
        self.assertEqual(ids(top_k_mutual_friends(users[0], 1)), [3])
        self.assertEqual(ids(top_k_mutual_friends(users[0], 0)), [])

    def test_tie_goes_to_smaller_id(self):
        users = network(6, [(0, 1), (1, 5), (1, 3), (1, 4)])
        self.assertEqual(ids(top_k_mutual_friends(users[0], 2)), [3, 4])

    def test_isolated_user(self):
        users = network(4, [(1, 2), (1, 3)])
        self.assertEqual(top_k_mutual_friends(users[0], 3), [])
        self.assertEqual(ids(top_k_with_fill(users[0], users, 3)), [1, 2, 3])

    def test_popular_and_fill_examples(self):
        users = network(7, SOURCE_PAIRS + [(5, 6)])
        self.assertEqual(ids(top_k_popular(users[0], users, 3)), [3, 4, 5])
        self.assertEqual(ids(top_k_with_fill(users[0], users, 3)), [3, 4, 5])
        self.assertEqual(ids(top_k_with_fill(users[0], users, 9)), [3, 4, 5, 6])

    def test_jaccard_differs_from_raw_count(self):
        # User 3 shares both friends but knows many others. User 4 shares one and knows nobody else.
        pairs = [(0, 1), (0, 2), (1, 3), (2, 3), (1, 4)] + [(3, i) for i in range(5, 10)]
        users = network(10, pairs)
        self.assertEqual(ids(top_k_mutual_friends(users[0], 2)), [3, 4])
        self.assertEqual(ids(top_k_jaccard(users[0], 2)), [4, 3])

    def test_second_degree_reaches_three_steps(self):
        users = network(5, [(0, 1), (1, 2), (2, 3), (3, 4)])
        self.assertEqual(ids(top_k_mutual_friends(users[0], 5)), [2])
        self.assertEqual(ids(top_k_second_degree(users[0], 5)), [2, 3])

    def test_negative_k(self):
        users = network(2, [])
        for call in (lambda: top_k_mutual_friends(users[0], -1),
                     lambda: top_k_popular(users[0], users, -1),
                     lambda: top_k_with_fill(users[0], users, -1),
                     lambda: top_k_jaccard(users[0], -1),
                     lambda: top_k_second_degree(users[0], -1)):
            with self.assertRaises(ValueError):
                call()

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(500):
            n, pairs = random_case(rng)
            users, a = network(n, pairs), matrix(n, pairs)
            t, k = rng.randrange(n), rng.randint(0, n + 1)
            pool = eligible(a, t)
            score = {c: mutual(a, t, c) for c in pool}
            degree = {c: sum(a[c]) for c in range(n)}
            positive = sorted((c for c in pool if score[c]), key=lambda c: (-score[c], c))
            popular = sorted(pool, key=lambda c: (-degree[c], c))
            rest = [c for c in popular if not score[c]]
            union = {c: sum(a[t][z] or a[c][z] for z in range(n)) for c in pool}
            jaccard = sorted(positive, key=lambda c: (-score[c] / union[c], c))
            links = {c: sum(1 for m in positive if a[m][c]) for c in pool}
            second = sorted((c for c in pool if score[c] or links[c]),
                            key=lambda c: (-score[c], -links[c], c))
            u = users[t]
            self.assertEqual(ids(top_k_mutual_friends(u, k)), positive[:k])
            self.assertEqual(ids(top_k_popular(u, users, k)), popular[:k])
            self.assertEqual(ids(top_k_with_fill(u, users, k)), (positive + rest)[:k])
            self.assertEqual(ids(top_k_jaccard(u, k)), jaccard[:k])
            self.assertEqual(ids(top_k_second_degree(u, k)), second[:k])
            self.assertEqual(recommend_from_pairs(n, pairs, t, k), positive[:k])


class HubTest(unittest.TestCase):
    def test_one_person_left_in_a_large_network(self):
        # Random draws alone would almost never find the one valid person.
        n = 5000
        users = network(n, [(0, i) for i in range(1, n) if i != 4321])
        for k in (1, 5):
            self.assertEqual(ids(random_recommend(users[0], users, k, random.Random(k))), [4321])

    def test_target_knows_everybody(self):
        n = 200
        pairs = [(0, i) for i in range(1, n)] + [(i, i + 1) for i in range(1, n - 1)]
        users = network(n, pairs)
        self.assertEqual(top_k_mutual_friends(users[0], 5), [])
        self.assertEqual(top_k_with_fill(users[0], users, 5), [])
        self.assertEqual(top_k_second_degree(users[0], 5), [])
        self.assertEqual(random_recommend(users[0], users, 5, random.Random(0)), [])
        self.assertEqual(recommend_from_pairs(n, pairs, 0, 5), [])

    def test_rankings_do_not_change_the_graph(self):
        users = network(6, SOURCE_PAIRS)
        before = [set(u.friends) for u in users]
        for call in (top_k_mutual_friends, top_k_jaccard, top_k_second_degree):
            call(users[0], 6)
        top_k_with_fill(users[0], users, 6)
        self.assertEqual([u.friends for u in users], before)


class PairsTest(unittest.TestCase):
    def test_build_users(self):
        users = build_users(4, [(0, 1), (1, 0), (0, 1), (2, 2)])
        self.assertEqual(ids(users), [0, 1, 2, 3])
        self.assertEqual([sorted(ids(u.friends)) for u in users], [[1], [0], [], []])

    def test_source_example(self):
        self.assertEqual(recommend_from_pairs(6, SOURCE_PAIRS, 0, 3), [3, 4])

    def test_duplicate_and_reversed_pairs_count_once(self):
        # User 3 repeats one friendship. User 4 has two real shared friends and must win.
        pairs = [(0, 1), (0, 2), (1, 3), (3, 1), (1, 3), (1, 4), (2, 4)]
        self.assertEqual(recommend_from_pairs(5, pairs, 0, 2), [4, 3])

    def test_self_pair_on_target_is_ignored(self):
        self.assertEqual(recommend_from_pairs(3, [(0, 0), (0, 1), (1, 2)], 0, 3), [2])
        self.assertEqual(recommend_from_pairs(1, [(0, 0)], 0, 1), [])

    def test_bad_ids(self):
        for n, pairs, target, k in ((3, [(0, -1)], 0, 1), (3, [(-1, 0)], 0, 1), (3, [(0, 3)], 0, 1),
                                    (3, [], -1, 1), (3, [], 3, 1), (0, [], 0, 1), (3, [], 0, -1)):
            with self.subTest(n=n, pairs=pairs, target=target, k=k):
                with self.assertRaises(ValueError):
                    recommend_from_pairs(n, pairs, target, k)
        for n, pairs in ((0, []), (2, [(0, 2)]), (2, [(-1, 0)]), (2, [(0, -1)])):
            with self.subTest(n=n, pairs=pairs):
                with self.assertRaises(ValueError):
                    build_users(n, pairs)

    def test_text(self):
        self.assertEqual(answer_text_query("6 5 0 3\n0 1\n0 2\n1 3\n2 3\n2 4\n"), "3 4")
        self.assertEqual(answer_text_query("1 0 0 1\n"), "")

    def test_bad_text(self):
        for text in ("", "3 1 0", "3 2 0 1\n0 1\n", "3 1 0 1\n0 1\n1 2\n", "3 1 0 1\n0 -1\n",
                     "3 1 0 1\n0 x\n", "3 1 0 1\n0 \u0661\n", "3 0 0 0\n", "3 0 0 4\n", "3 0 3 1\n",
                     "3 1 0 1\n0 +1\n", "3 1 0 1\n0 0_1\n", "3 1 0 1\n0 \u00b2\n", "3 -1 0 1\n"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    answer_text_query(text)

    def test_reported_scale(self):
        # Every user knows the 15 nearest ids on each side of a ring, so the answer is known:
        # distance 16 shares 15 friends, distance 17 shares 14, and so on.
        n = 100_000
        pairs = [(i, (i + d) % n) for i in range(n) for d in range(1, 16)]
        self.assertEqual(len(pairs), 1_500_000)
        want = [c for d in range(16, 31) for c in (d, n - d)]
        self.assertEqual(recommend_from_pairs(n, pairs, 0, 5), want[:5])
        self.assertEqual(recommend_from_pairs(n, pairs, 0, 100), want)


class EvaluationTest(unittest.TestCase):
    def test_values(self):
        self.assertEqual(precision_recall_at_k([3, 4, 5, 6], {4, 6, 9}, 3), (1 / 3, 1 / 3))
        self.assertEqual(precision_recall_at_k([3, 4, 5, 6], {4, 6, 9}, 4), (0.5, 2 / 3))
        self.assertEqual(precision_recall_at_k([4], {4}, 5), (0.2, 1.0))
        self.assertEqual(precision_recall_at_k([], {1}, 2), (0.0, 0.0))
        self.assertEqual(precision_recall_at_k([1], set(), 1), (0.0, 0.0))

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            precision_recall_at_k([1], {1}, 0)
        with self.assertRaises(ValueError):
            precision_recall_at_k([1, 1], {1}, 2)


if __name__ == "__main__":
    unittest.main()
