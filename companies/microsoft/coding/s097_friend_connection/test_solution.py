"""Tests for s097. Run with: practicebank test s097 --target solution"""

import random
import unittest

from solution import (
    FriendNetwork,
    are_connected,
    can_reach_by_follows,
    connected_within,
    friend_chain,
    friendships_until_connected,
)

# (friendships, person_a, person_b, expected)
EXAMPLES = [
    ([("Ana", "Ben"), ("Ben", "Cal"), ("Dee", "Eli")], "Ana", "Cal", True),
    ([("Ana", "Ben"), ("Ben", "Cal"), ("Dee", "Eli")], "Ana", "Eli", False),
    ([("Dee", "Cal"), ("Cal", "Ben"), ("Ben", "Ana")], "Ana", "Dee", True),
    ([], "Ana", "Ana", True),
    ([("Ana", "Ben")], "Ana", "Zoe", False),
    ([("Ana", "Ben"), ("Ben", "Ana"), ("Cal", "Cal")], "Ana", "Cal", False),
]

FAR = 10 ** 9


def brute_distances(people, pairs, one_way=False):
    """Floyd-Warshall distances, keyed by a pair of names."""
    dist = {(a, b): 0 if a == b else FAR for a in people for b in people}
    for a, b in pairs:
        if a != b:
            dist[a, b] = 1
            if not one_way:
                dist[b, a] = 1
    for k in people:
        for a in people:
            for b in people:
                dist[a, b] = min(dist[a, b], dist[a, k] + dist[k, b])
    return dist


def random_network(rng):
    people = list("ABCDEFGH")[: rng.randint(1, 8)]
    pairs = [(rng.choice(people), rng.choice(people)) for _ in range(rng.randint(0, 10))]
    return people, pairs


class BaseProblemTest(unittest.TestCase):
    def test_examples(self):
        for pairs, a, b, expected in EXAMPLES:
            with self.subTest(pairs=pairs, a=a, b=b):
                self.assertIs(are_connected(pairs, a, b), expected)
                self.assertIs(are_connected(pairs, b, a), expected)

    def test_two_unknown_people(self):
        self.assertIs(are_connected([("Ana", "Ben")], "Yan", "Zoe"), False)
        self.assertIs(are_connected([("Ana", "Ben")], "Zoe", "Zoe"), True)

    def test_names_must_match_exactly(self):
        self.assertIs(are_connected([("Ana", "Ben")], "ana", "Ben"), False)
        self.assertIs(are_connected([("Ana", "Ben")], "Ana ", "Ben"), False)

    def test_input_is_unchanged_and_lists_are_accepted(self):
        pairs = [["Ana", "Ben"], ["Ben", "Cal"]]
        self.assertIs(are_connected(pairs, "Ana", "Cal"), True)
        self.assertEqual(pairs, [["Ana", "Ben"], ["Ben", "Cal"]])

    def test_random_against_brute_force(self):
        rng = random.Random(97)
        for _ in range(500):
            people, pairs = random_network(rng)
            dist = brute_distances(people, pairs)
            for a in people:
                for b in people:
                    self.assertIs(are_connected(pairs, a, b), dist[a, b] < FAR)

    def test_long_chain(self):
        # Deep enough to break a recursive search at Python's default limit.
        n = 100_000
        chain = [(f"p{i}", f"p{i + 1}") for i in range(n)]
        self.assertIs(are_connected(chain, "p0", f"p{n}"), True)
        del chain[n // 2]
        self.assertIs(are_connected(chain, "p0", f"p{n}"), False)

    def test_one_person_with_many_friends(self):
        star = [("hub", f"p{i}") for i in range(100_000)]
        self.assertIs(are_connected(star, "p0", "p99999"), True)
        self.assertIs(are_connected(star, "p0", "p100000"), False)


class ValidationTest(unittest.TestCase):
    FUNCTIONS = (
        are_connected,
        friend_chain,
        friendships_until_connected,
        can_reach_by_follows,
        lambda pairs, a, b: connected_within(pairs, a, b, 5),
    )

    def assert_all_reject(self, pairs, a, b):
        for index, function in enumerate(self.FUNCTIONS):
            with self.subTest(index=index, pairs=pairs, a=a, b=b):
                with self.assertRaises(ValueError):
                    function(pairs, a, b)

    def test_bad_names(self):
        for bad in ("", None, 7, True, b"Ana", ["Ana"]):
            self.assert_all_reject([("Ana", bad)], "Ana", "Zoe")
            self.assert_all_reject([(bad, "Ana")], "Ana", "Zoe")
            self.assert_all_reject([], bad, "Ana")
            self.assert_all_reject([], "Ana", bad)

    def test_bad_pairs(self):
        # "ab" is a string of length 2, and it must not count as two names.
        for bad in ("ab", ("Ana",), ("Ana", "Ben", "Cal"), (), None, 3, {"Ana", "Ben"}):
            self.assert_all_reject([bad], "Ana", "Zoe")

    def test_whole_list_is_checked_for_the_same_person(self):
        pairs = [("Ana", "Ben"), ("Ana", "")]
        for function in (are_connected, friend_chain, can_reach_by_follows):
            with self.assertRaises(ValueError):
                function(pairs, "Ana", "Ana")
        with self.assertRaises(ValueError):
            connected_within(pairs, "Ana", "Ana", 0)

    def test_bad_step_limit(self):
        for bad in (-1, True, 1.0, "1", None):
            with self.assertRaises(ValueError):
                connected_within([("Ana", "Ben")], "Ana", "Ben", bad)

    def test_network_rejects_bad_names(self):
        network = FriendNetwork()
        for bad in ("", None, 3):
            for call in (
                lambda: network.add_friendship("Ana", bad),
                lambda: network.add_friendship(bad, "Ana"),
                lambda: network.connected("Ana", bad),
                lambda: network.connected(bad, "Ana"),
                lambda: network.group_size(bad),
            ):
                with self.assertRaises(ValueError):
                    call()
        self.assertEqual(network.group_size("Ana"), 1)


class FriendChainTest(unittest.TestCase):
    def test_example(self):
        pairs = [("Ana", "Ben"), ("Ben", "Cal"), ("Cal", "Dee"), ("Ana", "Eli"), ("Eli", "Dee")]
        self.assertEqual(friend_chain(pairs, "Ana", "Dee"), ["Ana", "Eli", "Dee"])

    def test_same_person_and_no_chain(self):
        self.assertEqual(friend_chain([("Ana", "Ben")], "Zoe", "Zoe"), ["Zoe"])
        self.assertIsNone(friend_chain([("Ana", "Ben")], "Ana", "Zoe"))

    def test_random_chains_are_valid_and_shortest(self):
        rng = random.Random(1)
        for _ in range(300):
            people, pairs = random_network(rng)
            dist = brute_distances(people, pairs)
            steps = set(pairs) | {(b, a) for a, b in pairs}
            for a in people:
                for b in people:
                    chain = friend_chain(pairs, a, b)
                    if dist[a, b] >= FAR:
                        self.assertIsNone(chain)
                        continue
                    self.assertEqual((chain[0], chain[-1]), (a, b))
                    self.assertEqual(len(chain) - 1, dist[a, b])
                    for step in zip(chain, chain[1:]):
                        self.assertIn(step, steps)


class ConnectedWithinTest(unittest.TestCase):
    def test_example(self):
        pairs = [("Ana", "Ben"), ("Ben", "Cal")]
        self.assertIs(connected_within(pairs, "Ana", "Cal", 2), True)
        self.assertIs(connected_within(pairs, "Ana", "Cal", 1), False)

    def test_zero_steps(self):
        self.assertIs(connected_within([("Ana", "Ben")], "Ana", "Ana", 0), True)
        self.assertIs(connected_within([("Ana", "Ben")], "Ana", "Ben", 0), False)

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(200):
            people, pairs = random_network(rng)
            dist = brute_distances(people, pairs)
            for a in people:
                for b in people:
                    for limit in range(6):
                        self.assertIs(
                            connected_within(pairs, a, b, limit), dist[a, b] <= limit
                        )


class FriendNetworkTest(unittest.TestCase):
    def test_example(self):
        network = FriendNetwork()
        self.assertIs(network.add_friendship("Ana", "Ben"), True)
        self.assertIs(network.add_friendship("Cal", "Dee"), True)
        self.assertIs(network.connected("Ana", "Dee"), False)
        self.assertIs(network.add_friendship("Ben", "Cal"), True)
        self.assertIs(network.connected("Ana", "Dee"), True)
        self.assertEqual(network.group_size("Ana"), 4)

    def test_repeats_self_pairs_and_unknown_people(self):
        network = FriendNetwork()
        self.assertIs(network.add_friendship("Ana", "Ana"), False)
        self.assertEqual(network.group_size("Ana"), 1)
        self.assertIs(network.add_friendship("Ana", "Ben"), True)
        self.assertIs(network.add_friendship("Ben", "Ana"), False)
        self.assertEqual(network.group_size("Ben"), 2)
        self.assertIs(network.connected("Zoe", "Zoe"), True)
        self.assertIs(network.connected("Zoe", "Ana"), False)
        self.assertEqual(network.group_size("Zoe"), 1)

    def test_networks_do_not_share_state(self):
        first, second = FriendNetwork(), FriendNetwork()
        first.add_friendship("Ana", "Ben")
        self.assertIs(second.connected("Ana", "Ben"), False)

    def test_random_interleaving(self):
        rng = random.Random(3)
        for _ in range(120):
            people, pairs = random_network(rng)
            network = FriendNetwork()
            before = brute_distances(people, [])
            for count, (u, v) in enumerate(pairs, start=1):
                self.assertIs(network.add_friendship(u, v), before[u, v] >= FAR)
                dist = brute_distances(people, pairs[:count])
                for a in people:
                    size = sum(dist[a, b] < FAR for b in people)
                    self.assertEqual(network.group_size(a), size)
                    for b in people:
                        self.assertIs(network.connected(a, b), dist[a, b] < FAR)
                before = dist

    def test_long_chain_with_queries(self):
        network = FriendNetwork()
        for i in range(50_000):
            network.add_friendship(f"p{i + 1}", f"p{i}")
            self.assertIs(network.connected("p0", f"p{i + 1}"), True)
        self.assertEqual(network.group_size("p0"), 50_001)


class FriendshipsUntilConnectedTest(unittest.TestCase):
    def test_example_and_edge_cases(self):
        pairs = [("Ana", "Ben"), ("Cal", "Dee"), ("Ben", "Cal"), ("Ana", "Dee")]
        self.assertEqual(friendships_until_connected(pairs, "Ana", "Dee"), 3)
        self.assertEqual(friendships_until_connected(pairs, "Ben", "Ana"), 1)
        self.assertEqual(friendships_until_connected(pairs, "Zoe", "Zoe"), 0)
        self.assertIsNone(friendships_until_connected(pairs, "Ana", "Zoe"))
        self.assertIsNone(friendships_until_connected([], "Ana", "Ben"))

    def test_stops_reading_at_the_connecting_friendship(self):
        def stream():
            yield ("Ana", "Ben")
            yield ("Ben", "Cal")
            raise AssertionError("read past the connecting friendship")

        self.assertEqual(friendships_until_connected(stream(), "Ana", "Cal"), 2)

    def test_random_against_prefixes(self):
        rng = random.Random(4)
        for _ in range(200):
            people, pairs = random_network(rng)
            a, b = rng.choice(people), rng.choice(people)
            expected = None
            for count in range(len(pairs) + 1):
                if brute_distances(people, pairs[:count])[a, b] < FAR:
                    expected = count
                    break
            self.assertEqual(friendships_until_connected(pairs, a, b), expected)


class FollowsTest(unittest.TestCase):
    def test_example(self):
        follows = [("Ana", "Ben"), ("Ben", "Cal")]
        self.assertIs(can_reach_by_follows(follows, "Ana", "Cal"), True)
        self.assertIs(can_reach_by_follows(follows, "Cal", "Ana"), False)
        self.assertIs(can_reach_by_follows(follows, "Cal", "Cal"), True)

    def test_following_the_same_person_does_not_link_the_followers(self):
        follows = [("Ana", "Cal"), ("Ben", "Cal")]
        self.assertIs(can_reach_by_follows(follows, "Ana", "Ben"), False)
        self.assertIs(are_connected(follows, "Ana", "Ben"), True)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(300):
            people, follows = random_network(rng)
            dist = brute_distances(people, follows, one_way=True)
            for a in people:
                for b in people:
                    self.assertIs(can_reach_by_follows(follows, a, b), dist[a, b] < FAR)


class AdversarialTest(unittest.TestCase):
    def test_names_that_only_look_equal(self):
        composed, decomposed = "Jos\u00e9", "Jose\u0301"
        pairs = [(composed, "Ben"), (decomposed, "Cal"), ("1", "\u0661")]
        self.assertIs(are_connected(pairs, composed, decomposed), False)
        self.assertIs(are_connected(pairs, "1", "\u0661"), True)

    def test_short_route_wins_when_the_long_route_is_listed_first(self):
        pairs = [(f"p{i}", f"p{i + 1}") for i in range(50)] + [("p0", "x"), ("x", "p50")]
        self.assertEqual(friend_chain(pairs, "p0", "p50"), ["p0", "x", "p50"])
        self.assertIs(connected_within(pairs, "p0", "p50", 2), True)
        self.assertIs(connected_within(pairs, "p0", "p50", 1), False)
        # p25 is 25 steps away on one side and 27 on the other.
        self.assertIs(connected_within(pairs, "p0", "p25", 25), True)
        self.assertIs(connected_within(pairs, "p0", "p25", 24), False)

    def test_queries_before_a_friendship_do_not_change_the_group(self):
        network = FriendNetwork()
        for _ in range(3):
            self.assertIs(network.connected("Ana", "Ben"), False)
            self.assertEqual(network.group_size("Ana"), 1)
        self.assertIs(network.add_friendship("Ana", "Ben"), True)
        self.assertEqual(network.group_size("Ben"), 2)


if __name__ == "__main__":
    unittest.main()
