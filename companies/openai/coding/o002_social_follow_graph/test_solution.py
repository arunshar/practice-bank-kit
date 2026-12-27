import random
import threading
import unittest

from solution import (
    ConcurrentSocialNetwork,
    FollowGraph,
    LargeSocialNetwork,
    SocialNetwork,
    latest_posts,
    recommend_by_distance,
)

SOURCE_EDGES = [("A", "B"), ("A", "C"), ("B", "D"), ("B", "E"), ("C", "D"), ("C", "F")]


def fill(network, users, edges):
    for user in users:
        network.add_user(user)
    for a, b in edges:
        network.follow(a, b)
    return network


class BruteTimeline:
    """Keeps a flat event log and scans all of it for every question."""

    def __init__(self):
        self.log = []

    def since(self, a, b, t):
        events = [(time, i, state) for i, (x, y, time, state) in enumerate(self.log)
                  if (x, y) == (a, b) and time <= t]
        if not events or a == b:
            return None
        time, _, state = max(events)
        return time if state else None

    def recommend(self, users, a, t, k):
        ranked = []
        for c in users:
            if c == a or self.since(a, c, t) is not None:
                continue
            starts = [self.since(m, c, t) for m in users
                      if self.since(a, m, t) is not None and self.since(m, c, t) is not None]
            if starts:
                ranked.append((-len(starts), -max(starts), c))
        return [c for _, _, c in sorted(ranked)[:k]]


def brute_recommend(users, edges, a, k):
    ranked = []
    for c in users:
        middles = sum((a, m) in edges and (m, c) in edges for m in users)
        if middles and c != a and (a, c) not in edges:
            ranked.append((-middles, c))
    return [c for _, c in sorted(ranked)[:k]]


class TestFollowGraph(unittest.TestCase):
    def test_source_example(self):
        g = FollowGraph()
        for t, (a, b) in enumerate(["AB", "BC", "BD", "AM", "MC"], start=1):
            g.update(a, b, t)
        self.assertEqual(g.recommend("A", 5, 10), ["C", "D"])
        self.assertEqual(g.recommend("A", 5, 1), ["C"])
        # At time 4 the edge M to C does not exist yet, so D wins on recency.
        self.assertEqual(g.recommend("A", 4, 10), ["D", "C"])
        self.assertEqual(g.recommend("A", 1, 10), [])

    def test_follow_starts_exactly_at_t(self):
        g = FollowGraph()
        g.update("A", "B", 5)
        self.assertEqual([g.check("A", "B", t) for t in (4, 5, 6)], [False, True, True])
        self.assertFalse(g.check("B", "A", 6))

    def test_unfollow_and_refollow(self):
        g = FollowGraph()
        g.update("A", "B", 2)
        g.unfollow("A", "B", 5)
        g.update("A", "B", 8)
        self.assertEqual([g.check("A", "B", t) for t in (1, 2, 4, 5, 7, 8)],
                         [False, True, True, False, False, True])
        self.assertEqual(g.get_followers("B", 4), ["A"])
        self.assertEqual(g.get_followers("B", 5), [])

    def test_late_arriving_events(self):
        g = FollowGraph()
        g.update("A", "B", 10)
        g.unfollow("A", "B", 6)
        g.update("A", "B", 3)
        self.assertEqual([g.check("A", "B", t) for t in (2, 3, 6, 9, 10)],
                         [False, True, False, False, True])

    def test_same_time_later_call_wins(self):
        g = FollowGraph()
        g.update("A", "B", 1)
        g.unfollow("A", "B", 1)
        self.assertFalse(g.check("A", "B", 1))
        g.update("A", "B", 1)
        self.assertTrue(g.check("A", "B", 1))

    def test_negative_time_self_follow_and_unknown_user(self):
        g = FollowGraph()
        g.update("A", "B", -3)
        g.update("A", "A", 0)
        g.unfollow("X", "Y", 0)
        self.assertTrue(g.check("A", "B", -3))
        self.assertFalse(g.check("A", "A", 1))
        self.assertFalse(g.check("X", "Y", 1))
        self.assertEqual(g.get_following("A", 1), ["B"])
        self.assertEqual(g.get_following("nobody", 1), [])
        self.assertEqual(g.get_followers("nobody", 1), [])
        self.assertEqual(g.recommend("nobody", 1, 3), [])

    def test_ties_by_recency_then_id(self):
        g = FollowGraph()
        g.update("A", "B", 1)
        g.update("B", "Z", 9)
        g.update("B", "Y", 4)
        g.update("B", "X", 4)
        self.assertEqual(g.recommend("A", 9, 5), ["Z", "X", "Y"])
        g.update("B", "Y", 6)  # a repeated follow refreshes the recency
        self.assertEqual(g.recommend("A", 8, 5), ["Y", "X"])

    def test_bad_arguments(self):
        g = FollowGraph()
        for bad in ("", None, 3):
            with self.assertRaises(ValueError):
                g.update(bad, "B", 1)
            with self.assertRaises(ValueError):
                g.update("B", bad, 1)
        for bad in (1.5, True, "1"):
            with self.assertRaises(ValueError):
                g.update("A", "B", bad)
            with self.assertRaises(ValueError):
                g.check("A", "B", bad)
        with self.assertRaises(ValueError):
            g.recommend("A", 1, -1)
        self.assertEqual(g.recommend("A", 1, 0), [])

    def test_counts_must_be_integers(self):
        g = FollowGraph()
        s = fill(SocialNetwork(), "A", []).create_snapshot()
        for bad in (-1, 1.0, True, None, "2"):
            for call in (lambda: g.recommend("A", 1, bad), lambda: s.recommend("A", bad),
                         lambda: latest_posts([], bad), lambda: recommend_by_distance(s, "A", bad, 2)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call()

    def test_unfollowed_middle_and_candidate_come_back(self):
        # M is dropped at 5, so its path to C is gone and M becomes a candidate through N.
        g = FollowGraph()
        for a, b, t in (("A", "M", 1), ("A", "N", 1), ("M", "C", 2), ("N", "C", 2), ("N", "M", 3)):
            g.update(a, b, t)
        self.assertEqual(g.recommend("A", 4, 9), ["C"])
        g.unfollow("A", "M", 5)
        self.assertEqual(g.recommend("A", 5, 9), ["M", "C"])  # one path each, M is newer
        g.unfollow("N", "M", 6)
        self.assertEqual(g.recommend("A", 6, 9), ["C"])
        self.assertEqual(g.recommend("A", 4, 9), ["C"])

    def test_ids_are_compared_as_plain_strings(self):
        g = FollowGraph()
        names = ["\u0663", "3", "e\u0301", "\u00e9"]  # look-alike ids stay separate users
        for name in names:
            g.update("A", name, 0)
        self.assertEqual(g.get_following("A", 0), sorted(names))
        self.assertFalse(g.check("\uff21", "3", 0))

    def test_random_against_event_log(self):
        rng = random.Random(2)
        users = "ABCDEF"
        for _ in range(60):
            g, brute = FollowGraph(), BruteTimeline()
            for _ in range(rng.randrange(1, 45)):
                a, b, t = rng.choice(users), rng.choice(users), rng.randrange(8)
                state = rng.random() < 0.75
                (g.update if state else g.unfollow)(a, b, t)
                brute.log.append((a, b, t, state))
            for t in range(-1, 9):
                for a in users:
                    following = [b for b in users if brute.since(a, b, t) is not None]
                    followers = [b for b in users if brute.since(b, a, t) is not None]
                    self.assertEqual(g.get_following(a, t), following)
                    self.assertEqual(g.get_followers(a, t), followers)
                    for b in users:
                        self.assertEqual(g.check(a, b, t), b in following)
                a, k = rng.choice(users), rng.randrange(5)
                self.assertEqual(g.recommend(a, t, k), brute.recommend(users, a, t, k))


class TestSnapshots(unittest.TestCase):
    kinds = (SocialNetwork, LargeSocialNetwork, ConcurrentSocialNetwork)

    def test_source_example(self):
        for kind in self.kinds:
            with self.subTest(kind=kind.__name__):
                s = fill(kind(), "ABCDEF", SOURCE_EDGES).create_snapshot()
                self.assertEqual(s.recommend("A", 2), ["D", "E"])
                self.assertEqual(s.recommend("A", 9), ["D", "E", "F"])
                self.assertEqual(s.recommend("A", 0), [])
                self.assertEqual(s.recommend("D", 3), [])
                self.assertEqual(s.get_following("A"), ["B", "C"])
                self.assertEqual(s.get_followers("D"), ["B", "C"])

    def test_snapshot_does_not_see_later_calls(self):
        for kind in self.kinds:
            with self.subTest(kind=kind.__name__):
                n = fill(kind(), "ABC", [("A", "B")])
                old = n.create_snapshot()
                n.follow("A", "C")
                n.follow("C", "B")
                n.add_user("D")
                n.follow("D", "B")
                middle = n.create_snapshot()
                n.follow("B", "A")
                self.assertTrue(old.is_following("A", "B"))
                self.assertFalse(old.is_following("A", "C"))
                self.assertFalse(old.is_following("D", "B"))
                self.assertEqual(old.get_following("A"), ["B"])
                self.assertEqual(old.get_followers("B"), ["A"])
                self.assertEqual(middle.get_followers("B"), ["A", "C", "D"])
                self.assertEqual(middle.get_followers("A"), [])
                with self.assertRaises(ValueError):
                    old.get_following("D")

    def test_returned_list_is_a_copy(self):
        for kind in self.kinds:
            s = fill(kind(), "AB", [("A", "B")]).create_snapshot()
            s.get_following("A").append("Q")
            s.get_followers("B").clear()
            self.assertEqual(s.get_following("A"), ["B"])
            self.assertEqual(s.get_followers("B"), ["A"])

    def test_no_op_follows(self):
        for kind in self.kinds:
            n = fill(kind(), "AB", [("A", "A"), ("A", "B"), ("A", "B")])
            s = n.create_snapshot()
            self.assertFalse(s.is_following("A", "A"))
            self.assertEqual(s.get_following("A"), ["B"])
            self.assertEqual(s.get_followers("A"), [])

    def test_excludes_self_and_direct_follows(self):
        for kind in self.kinds:
            edges = [("A", "B"), ("A", "C"), ("B", "A"), ("B", "C"), ("C", "D")]
            s = fill(kind(), "ABCD", edges).create_snapshot()
            self.assertEqual(s.recommend("A", 5), ["D"])

    def test_errors(self):
        for kind in self.kinds:
            with self.subTest(kind=kind.__name__):
                n = fill(kind(), "A", [])
                for bad in ("A", "", None):
                    with self.assertRaises(ValueError):
                        n.add_user(bad)
                for a, b in (("A", "X"), ("X", "A"), ("X", "X")):
                    with self.assertRaises(ValueError):
                        n.follow(a, b)
                s = n.create_snapshot()
                self.assertFalse(s.is_following("X", "A"))
                self.assertFalse(s.is_following("A", "X"))
                for call in (lambda: s.get_following("X"), lambda: s.get_followers("X"),
                             lambda: s.recommend("X", 1), lambda: s.recommend("A", -1)):
                    with self.assertRaises(ValueError):
                        call()

    def test_random_history_of_snapshots(self):
        rng = random.Random(7)
        users = "ABCDEFGH"
        for kind in self.kinds:
            for _ in range(25):
                n, edges, saved = fill(kind(), users, []), set(), []
                for _ in range(rng.randrange(1, 50)):
                    if rng.random() < 0.2:
                        saved.append((n.create_snapshot(), frozenset(edges)))
                    a, b = rng.choice(users), rng.choice(users)
                    n.follow(a, b)
                    if a != b:
                        edges.add((a, b))
                saved.append((n.create_snapshot(), frozenset(edges)))
                for s, then in saved:
                    for a in users:
                        self.assertEqual(s.get_following(a), [b for b in users if (a, b) in then])
                        self.assertEqual(s.get_followers(a), [b for b in users if (b, a) in then])
                        k = rng.randrange(6)
                        expected = brute_recommend(users, then, a, k)
                        self.assertEqual(s.recommend(a, k), expected)
                        self.assertEqual(recommend_by_distance(s, a, k, 2), expected)

    def test_threads(self):
        n = fill(ConcurrentSocialNetwork(), [f"u{i:02d}" for i in range(40)], [])
        problems = []

        def write(part):
            for i in range(part, 40, 4):
                for j in range(40):
                    n.follow(f"u{i:02d}", f"u{j:02d}")

        def read():
            for _ in range(40):
                s = n.create_snapshot()
                for i in range(0, 40, 7):
                    a = f"u{i:02d}"
                    first = s.get_following(a)
                    if any(a not in s.get_followers(b) for b in first):
                        problems.append("the two directions disagree")
                    if s.get_following(a) != first:
                        problems.append("a snapshot changed")

        threads = [threading.Thread(target=write, args=(p,)) for p in range(4)]
        threads += [threading.Thread(target=read) for _ in range(3)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(problems, [])
        final = n.create_snapshot()
        self.assertTrue(all(len(final.get_followers(f"u{i:02d}")) == 39 for i in range(40)))


class TestExtensions(unittest.TestCase):
    def test_distance(self):
        edges = [("A", "B"), ("A", "C"), ("B", "D"), ("B", "E"), ("C", "E"),
                 ("D", "F"), ("D", "G"), ("E", "G"), ("G", "H"), ("G", "A")]
        s = fill(SocialNetwork(), "ABCDEFGH", edges).create_snapshot()
        self.assertEqual(recommend_by_distance(s, "A", 9, 2), ["E", "D"])
        self.assertEqual(recommend_by_distance(s, "A", 9, 3), ["E", "D", "G", "F"])
        self.assertEqual(recommend_by_distance(s, "A", 3, 3), ["E", "D", "G"])
        self.assertEqual(recommend_by_distance(s, "A", 9, 50), ["E", "D", "G", "F", "H"])
        self.assertEqual(recommend_by_distance(s, "A", 0, 3), [])
        for user, k, hops in (("A", 1, 1), ("A", -1, 2), ("X", 1, 2)):
            with self.assertRaises(ValueError):
                recommend_by_distance(s, user, k, hops)

    def test_long_chain(self):
        users = [f"{i:05d}" for i in range(3000)]
        s = fill(SocialNetwork(), users, list(zip(users, users[1:]))).create_snapshot()
        self.assertEqual(recommend_by_distance(s, users[0], 5000, 5000), users[2:])

    def test_latest_posts(self):
        streams = [[(1, 10), (5, 11)], [], [(2, 20), (5, 21), (7, 22)]]
        self.assertEqual(latest_posts(streams, 3), [22, 21, 11])
        self.assertEqual(latest_posts(streams, 50), [22, 21, 11, 20, 10])
        self.assertEqual(latest_posts(streams, 0), [])
        self.assertEqual(latest_posts([], 4), [])
        with self.assertRaises(ValueError):
            latest_posts(streams, -1)

    def test_latest_posts_random(self):
        rng = random.Random(11)
        for _ in range(300):
            posts = [(rng.randrange(6), i) for i in range(rng.randrange(20))]
            streams = [[] for _ in range(rng.randrange(1, 6))]
            for post in sorted(posts):
                rng.choice(streams).append(post)
            n = rng.randrange(12)
            expected = [i for _, i in sorted(posts, reverse=True)[:n]]
            self.assertEqual(latest_posts(streams, n), expected)


if __name__ == "__main__":
    unittest.main()
