import random
import unittest

from solution import (
    all_connection_paths,
    connection_path,
    connection_path_by_lookup,
    degrees_of_separation,
)

F = [("ana", "ben"), ("ben", "cal"), ("cal", "dee"), ("ana", "eve"),
     ("eve", "dee"), ("fay", "gus")]


def make_lookup(friendships):
    """Friend-list function plus the log of users that were fetched."""
    table = {}
    for a, b in friendships:
        table.setdefault(a, []).append(b)
        table.setdefault(b, []).append(a)
    calls = []

    def get_friends(user):
        calls.append(user)
        return list(table.get(user, []))

    return get_friends, calls


def brute_all_shortest(friendships, a, b):
    """Grow every simple chain one link at a time until one reaches b."""
    if a == b:
        return [[a]]
    links = {frozenset(p) for p in friendships if p[0] != p[1]}
    users = {u for p in friendships for u in p}
    chains = [[a]]
    while chains:
        chains = [c + [u] for c in chains for u in users
                  if u not in c and frozenset((c[-1], u)) in links]
        done = sorted(c for c in chains if c[-1] == b)
        if done:
            return done
    return []


def chain(n):
    return [("u%d" % i, "u%d" % (i + 1)) for i in range(n - 1)]


class Examples(unittest.TestCase):
    def test_table(self):
        self.assertEqual(connection_path(F, "ana", "dee"), ["ana", "eve", "dee"])
        self.assertEqual(connection_path(F, "dee", "ana"), ["dee", "eve", "ana"])
        self.assertEqual(connection_path(F, "ana", "gus"), [])
        self.assertEqual(connection_path(F, "ben", "ben"), ["ben"])
        self.assertEqual(connection_path([], "ana", "ben"), [])

    def test_variant_examples(self):
        diamond = [("ana", "ben"), ("ana", "cal"), ("ben", "dee"), ("cal", "dee")]
        self.assertEqual(all_connection_paths(diamond, "ana", "dee"),
                         [["ana", "ben", "dee"], ["ana", "cal", "dee"]])
        self.assertEqual(degrees_of_separation(F, "ana", "dee"), 2)
        self.assertEqual(degrees_of_separation(F, "ana", "ana"), 0)
        self.assertEqual(degrees_of_separation(F, "ana", "gus"), -1)


class Edges(unittest.TestCase):
    def test_direct_friends_and_unknown_users(self):
        self.assertEqual(connection_path(F, "ben", "ana"), ["ben", "ana"])
        self.assertEqual(connection_path(F, "ana", "zoe"), [])
        self.assertEqual(connection_path(F, "zoe", "ana"), [])
        self.assertEqual(connection_path(F, "zoe", "zoe"), ["zoe"])
        self.assertEqual(all_connection_paths([], "zoe", "zoe"), [["zoe"]])
        self.assertEqual(all_connection_paths(F, "ana", "gus"), [])

    def test_repeats_and_self_pairs(self):
        messy = [("a", "b"), ("b", "a"), ("a", "b"), ("a", "a"), ("b", "c")]
        self.assertEqual(connection_path(messy, "a", "c"), ["a", "b", "c"])
        self.assertEqual(all_connection_paths(messy, "a", "c"), [["a", "b", "c"]])

    def test_names_are_exact_and_lists_work_as_pairs(self):
        self.assertEqual(connection_path([["Ana", "ben"]], "ana", "ben"), [])
        self.assertEqual(connection_path([["Ana", "ben"]], "Ana", "ben"), ["Ana", "ben"])

    def test_generator_input(self):
        self.assertEqual(connection_path((p for p in F), "ana", "dee"),
                         ["ana", "eve", "dee"])

    def test_long_chain(self):
        n = 30_000
        path = connection_path(chain(n), "u0", "u%d" % (n - 1))
        self.assertEqual(path, ["u%d" % i for i in range(n)])
        self.assertEqual(all_connection_paths(chain(5_000), "u0", "u4999"),
                         [["u%d" % i for i in range(5_000)]])


class Lookup(unittest.TestCase):
    def test_limit_boundary(self):
        for length in range(1, 7):
            links = chain(length + 1)
            ends = ("u0", "u%d" % length)
            get_friends, _ = make_lookup(links)
            full = ["u%d" % i for i in range(length + 1)]
            self.assertEqual(connection_path_by_lookup(get_friends, *ends), full)
            self.assertEqual(connection_path_by_lookup(get_friends, *ends, length), full)
            self.assertEqual(connection_path_by_lookup(get_friends, *ends, length - 1), [])

    def test_no_fetch_when_answer_is_known(self):
        get_friends, calls = make_lookup(F)
        self.assertEqual(connection_path_by_lookup(get_friends, "ana", "ana", 0), ["ana"])
        self.assertEqual(connection_path_by_lookup(get_friends, "ana", "ben", 0), [])
        self.assertEqual(calls, [])

    def test_popular_user_is_not_expanded_needlessly(self):
        # hub has 500 fans, and each fan has 5 more friends. The other end is
        # a short tail, so the work should come from the tail side.
        links = [("start", "hub")]
        for i in range(500):
            links.append(("hub", "fan%d" % i))
            links.extend(("fan%d" % i, "far%d_%d" % (i, j)) for j in range(5))
        links += [("hub", "t1"), ("t1", "t2"), ("t2", "end")]
        get_friends, calls = make_lookup(links)
        self.assertEqual(connection_path_by_lookup(get_friends, "start", "end"),
                         ["start", "hub", "t1", "t2", "end"])
        self.assertLess(len(calls), 10)

    def test_isolated_target_stops_early(self):
        get_friends, calls = make_lookup(chain(1_000))
        self.assertEqual(connection_path_by_lookup(get_friends, "u0", "nobody"), [])
        self.assertLess(len(calls), 5)


class BadInput(unittest.TestCase):
    def test_bad_names(self):
        for bad in ("", None, 3):
            with self.assertRaises(ValueError):
                connection_path(F, bad, "ana")
            with self.assertRaises(ValueError):
                connection_path(F, "ana", bad)
            with self.assertRaises(ValueError):
                connection_path([("ana", bad)], "ana", "ana")
            with self.assertRaises(ValueError):
                all_connection_paths(F, bad, bad)
            with self.assertRaises(ValueError):
                connection_path_by_lookup(lambda u: [], bad, "ana")
            with self.assertRaises(ValueError):
                connection_path_by_lookup(lambda u: [bad], "ana", "ben")

    def test_bad_pairs(self):
        for bad in (("a",), ("a", "b", "c"), "ab", 7):
            with self.assertRaises(ValueError):
                connection_path([bad], "a", "b")

    def test_bad_limit(self):
        for bad in (-1, 1.5, True, "2"):
            with self.assertRaises(ValueError):
                connection_path_by_lookup(lambda u: [], "a", "b", bad)


class Adversarial(unittest.TestCase):
    def test_lazy_friend_lists_and_huge_limit(self):
        get_friends, _ = make_lookup(F)
        lazy = lambda user: (f for f in get_friends(user))
        self.assertEqual(connection_path_by_lookup(lazy, "ana", "dee", 10**12),
                         ["ana", "eve", "dee"])
        self.assertEqual(connection_path_by_lookup(lazy, "ana", "gus", 10**12), [])

    def test_look_alike_digit_names_stay_distinct(self):
        links = [("0", "-1"), ("-1", "\u0661"), ("1", "01")]
        self.assertEqual(connection_path(links, "0", "\u0661"), ["0", "-1", "\u0661"])
        self.assertEqual(connection_path(links, "0", "1"), [])

    def test_chain_read_from_either_end_of_a_lopsided_graph(self):
        links = chain(6) + [("u0", "x%d" % i) for i in range(20)]
        forward = ["u%d" % i for i in range(6)]
        self.assertEqual(connection_path(links, "u0", "u5"), forward)
        self.assertEqual(connection_path(links, "u5", "u0"), forward[::-1])


class Randomized(unittest.TestCase):
    def check_chain(self, path, friendships, a, b):
        self.assertEqual((path[0], path[-1]), (a, b))
        self.assertEqual(len(set(path)), len(path))
        links = {frozenset(p) for p in friendships}
        for x, y in zip(path, path[1:]):
            self.assertIn(frozenset((x, y)), links)

    def test_against_brute_force(self):
        rng = random.Random(89)
        for _ in range(1500):
            names = ["p%d" % i for i in range(rng.randint(1, 8))]
            pairs = [(rng.choice(names), rng.choice(names))
                     for _ in range(rng.randint(0, 12))]
            a, b = rng.choice(names), rng.choice(names)
            expected = brute_all_shortest(pairs, a, b)
            length = len(expected[0]) - 1 if expected else -1
            self.assertEqual(all_connection_paths(pairs, a, b), expected)
            self.assertEqual(degrees_of_separation(pairs, a, b), length)

            get_friends, calls = make_lookup(pairs)
            limit = rng.choice([None, 0, 1, 2, 3, 4])
            found = connection_path_by_lookup(get_friends, a, b, limit)
            self.assertEqual(len(calls), len(set(calls)))
            allowed = expected and (limit is None or length <= limit)
            if allowed:
                self.assertEqual(len(found), length + 1)
                self.check_chain(found, pairs, a, b)
            else:
                self.assertEqual(found, [])

            base = connection_path(pairs, a, b)
            if expected:
                self.assertIn(base, expected)
            else:
                self.assertEqual(base, [])


if __name__ == "__main__":
    unittest.main()
