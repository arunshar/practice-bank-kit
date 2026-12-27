import random
import unittest

from solution import (
    FriendNetwork,
    connections_at_distance,
    connections_within_two_hops,
    ranked_two_hop_connections,
    two_hop_connections,
    two_hop_from_service,
)

G = [("ana", "ben"), ("ana", "cara"), ("ben", "cara"), ("ben", "dan"),
     ("cara", "dan"), ("cara", "eve"), ("dan", "fay")]


class Service:
    """A fake friend-list service that records every request."""

    def __init__(self, pairs):
        self.lists = {}
        for a, b in pairs:
            self.lists.setdefault(a, []).append(b)
            self.lists.setdefault(b, []).append(a)
        self.calls = []

    def __call__(self, ids):
        self.calls.append(list(ids))
        return {i: list(self.lists[i]) for i in ids if i in self.lists}


def brute_distances(people, pairs):
    """All shortest distances by relaxing through every middle person."""
    far = 10**9
    d = {(a, b): 0 if a == b else far for a in people for b in people}
    for a, b in pairs:
        if a != b:
            d[a, b] = d[b, a] = 1
    for m in people:
        for a in people:
            for b in people:
                d[a, b] = min(d[a, b], d[a, m] + d[m, b])
    return d


def brute_friends(pairs, person):
    return {b if a == person else a for a, b in pairs if a != b and person in (a, b)}


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(two_hop_connections(G, "ana"), ["dan", "eve"])
        self.assertEqual(two_hop_connections(G, "fay"), ["ben", "cara"])
        self.assertEqual(two_hop_connections(G, "eve"), ["ana", "ben", "dan"])
        self.assertEqual(two_hop_connections(G, "zed"), [])
        self.assertEqual(two_hop_connections([("a", "b"), ("b", "c"), ("a", "c")], "a"), [])


class EdgeTests(unittest.TestCase):
    def test_empty_and_single_pair(self):
        self.assertEqual(two_hop_connections([], "a"), [])
        self.assertEqual(two_hop_connections([("a", "b")], "a"), [])

    def test_repeats_reversed_pairs_and_self_pairs(self):
        pairs = [("a", "b"), ("b", "a"), ("a", "b"), ("c", "b"), ("b", "c"), ("a", "a"), ("c", "c")]
        self.assertEqual(two_hop_connections(pairs, "a"), ["c"])
        self.assertEqual(ranked_two_hop_connections(pairs, "a"), [("c", 1)])

    def test_order_is_string_order(self):
        pairs = [("u", "f"), ("f", "b"), ("f", "B"), ("f", "10"), ("f", "9")]
        self.assertEqual(two_hop_connections(pairs, "u"), ["10", "9", "B", "b"])

    def test_one_pass_iterable_and_list_pairs(self):
        self.assertEqual(two_hop_connections(iter(G), "ana"), ["dan", "eve"])
        self.assertEqual(connections_within_two_hops(iter(G), "ana"), ["ben", "cara", "dan", "eve"])
        self.assertEqual(two_hop_connections([["a", "b"], ["b", "c"]], "a"), ["c"])

    def test_bad_input(self):
        for user in ("", None, 3):
            with self.assertRaises(ValueError):
                two_hop_connections(G, user)
            with self.assertRaises(ValueError):
                FriendNetwork().two_hop_connections(user)
        for bad in (["ab"], [("a",)], [("a", "b", "c")], [("a", "")], [(1, "b")]):
            with self.assertRaises(ValueError):
                two_hop_connections(bad, "a")


class VariantTests(unittest.TestCase):
    def test_within_two_hops(self):
        self.assertEqual(connections_within_two_hops(G, "ana"), ["ben", "cara", "dan", "eve"])
        self.assertEqual(connections_within_two_hops(G, "zed"), [])

    def test_ranked_counts_ties_and_limit(self):
        self.assertEqual(ranked_two_hop_connections(G, "ana"), [("dan", 2), ("eve", 1)])
        self.assertEqual(ranked_two_hop_connections(G, "fay"), [("ben", 1), ("cara", 1)])
        self.assertEqual(ranked_two_hop_connections(G, "fay", 1), [("ben", 1)])
        self.assertEqual(ranked_two_hop_connections(G, "ana", 0), [])
        self.assertEqual(ranked_two_hop_connections(G, "ana", 9), [("dan", 2), ("eve", 1)])
        with self.assertRaises(ValueError):
            ranked_two_hop_connections(G, "ana", -1)

    def test_at_distance(self):
        expected = [["ana"], ["ben", "cara"], ["dan", "eve"], ["fay"], [], []]
        for hops, people in enumerate(expected):
            self.assertEqual(connections_at_distance(G, "ana", hops), people)
        self.assertEqual(connections_at_distance(G, "zed", 0), ["zed"])
        self.assertEqual(connections_at_distance(G, "zed", 1), [])
        for hops in (-1, 1.5):
            with self.assertRaises(ValueError):
                connections_at_distance(G, "ana", hops)

    def test_network_changes(self):
        net = FriendNetwork()
        self.assertTrue(net.add_friendship("a", "b"))
        self.assertTrue(net.add_friendship("b", "c"))
        self.assertFalse(net.add_friendship("c", "b"))
        self.assertFalse(net.add_friendship("a", "a"))
        self.assertEqual(net.two_hop_connections("a"), ["c"])
        self.assertTrue(net.add_friendship("a", "c"))
        self.assertEqual(net.two_hop_connections("a"), [])
        self.assertTrue(net.remove_friendship("c", "a"))
        self.assertFalse(net.remove_friendship("a", "c"))
        self.assertFalse(net.remove_friendship("x", "y"))
        self.assertEqual(net.two_hop_connections("a"), ["c"])
        self.assertEqual(net.two_hop_connections("c"), ["a"])
        self.assertTrue(net.remove_friendship("b", "c"))
        self.assertEqual(net.two_hop_connections("a"), [])

    def test_service_batches(self):
        pairs = [("u", f"f{i}") for i in range(5)] + [(f"f{i}", f"x{i}") for i in range(5)]
        for size, calls in ((1, 6), (2, 4), (5, 2), (6, 2)):
            service = Service(pairs)
            self.assertEqual(two_hop_from_service(service, "u", size), [f"x{i}" for i in range(5)])
            self.assertEqual(len(service.calls), calls)
            self.assertTrue(all(len(c) <= size for c in service.calls))
            asked = [i for c in service.calls for i in c]
            self.assertEqual(len(asked), len(set(asked)))

    def test_service_edges(self):
        service = Service([("u", "u"), ("u", "f"), ("f", "g")])
        self.assertEqual(two_hop_from_service(service, "u", 10), ["g"])
        self.assertEqual([i for c in service.calls for i in c], ["u", "f"])
        self.assertEqual(two_hop_from_service(Service([]), "u", 1), [])
        with self.assertRaises(ValueError):
            two_hop_from_service(Service([]), "u", 0)


class AdversarialTests(unittest.TestCase):
    def test_counts_must_be_real_integers(self):
        for bad in (True, 1.5, "1"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    ranked_two_hop_connections(G, "ana", bad)
                with self.assertRaises(ValueError):
                    connections_at_distance(G, "ana", bad)
                with self.assertRaises(ValueError):
                    two_hop_from_service(Service(G), "ana", bad)

    def test_look_alike_digit_ids_stay_distinct(self):
        pairs = [("0", "-1"), ("-1", "1"), ("-1", "\u0661"), ("-1", "01")]
        self.assertEqual(two_hop_connections(pairs, "0"), ["01", "1", "\u0661"])

    def test_very_long_chain_and_huge_hops(self):
        pairs = [(f"u{i}", f"u{i + 1}") for i in range(5000)]
        self.assertEqual(connections_at_distance(pairs, "u0", 5000), ["u5000"])
        self.assertEqual(connections_at_distance(pairs, "u0", 10**12), [])

    def test_batch_that_exactly_fills(self):
        pairs = [("u", f"f{i}") for i in range(4)] + [(f"f{i}", f"x{i}") for i in range(4)]
        service = Service(pairs)
        self.assertEqual(two_hop_from_service(service, "u", 2), ["x0", "x1", "x2", "x3"])
        self.assertEqual([len(c) for c in service.calls], [1, 2, 2])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(90)
        people = list("abcdefgh")
        for _ in range(250):
            pairs = [(rng.choice(people), rng.choice(people)) for _ in range(rng.randrange(14))]
            d = brute_distances(people, pairs)
            user = rng.choice(people)
            two = sorted(p for p in people if d[user, p] == 2)
            self.assertEqual(two_hop_connections(pairs, user), two)
            self.assertEqual(connections_within_two_hops(pairs, user),
                             sorted(p for p in people if d[user, p] in (1, 2)))
            for hops in range(5):
                self.assertEqual(connections_at_distance(pairs, user, hops),
                                 sorted(p for p in people if d[user, p] == hops))
            mine = brute_friends(pairs, user)
            ranked = sorted(((p, len(mine & brute_friends(pairs, p))) for p in two),
                            key=lambda t: (-t[1], t[0]))
            self.assertEqual(ranked_two_hop_connections(pairs, user), ranked)
            self.assertEqual(ranked_two_hop_connections(pairs, user, 2), ranked[:2])
            self.assertEqual(two_hop_from_service(Service(pairs), user, rng.randrange(1, 4)), two)

    def test_network_against_brute_force(self):
        rng = random.Random(91)
        people = list("abcdef")
        net, live = FriendNetwork(), set()
        for _ in range(600):
            a, b = rng.choice(people), rng.choice(people)
            edge = tuple(sorted((a, b)))
            if rng.random() < 0.6:
                self.assertEqual(net.add_friendship(a, b), a != b and edge not in live)
                if a != b:
                    live.add(edge)
            else:
                self.assertEqual(net.remove_friendship(a, b), edge in live)
                live.discard(edge)
            user = rng.choice(people)
            d = brute_distances(people, live)
            self.assertEqual(net.two_hop_connections(user), [p for p in people if d[user, p] == 2])


if __name__ == "__main__":
    unittest.main()
