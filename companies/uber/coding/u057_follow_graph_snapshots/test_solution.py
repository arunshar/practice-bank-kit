import itertools
import random
import tracemalloc
import unittest

from solution import SocialNetwork, SocialNetworkWithLists, SocialNetworkWithRetention

ALL_CLASSES = (SocialNetwork, SocialNetworkWithLists, SocialNetworkWithRetention)


class CopyingNetwork:
    """Reference: keep a full copy of the edge set for every version."""

    def __init__(self):
        self.saved = []
        self.edges = set()

    def follow(self, a, b):
        self.edges.add((a, b))

    def unfollow(self, a, b):
        self.edges.discard((a, b))

    def createSnapshot(self):
        self.saved.append(frozenset(self.edges))
        return len(self.saved) - 1

    def at(self, version):
        return self.edges if version == len(self.saved) else self.saved[version]


def bytes_kept(action):
    """Return how much more memory is in use after action() than before it."""
    tracemalloc.start()
    try:
        before = tracemalloc.get_traced_memory()[0]
        action()
        return tracemalloc.get_traced_memory()[0] - before
    finally:
        tracemalloc.stop()


class BaseTests(unittest.TestCase):
    def each(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                yield cls()

    def test_example_1_source(self):
        for sn in self.each():
            self.assertIsNone(sn.follow(1, 2))
            self.assertEqual(sn.createSnapshot(), 0)
            self.assertIsNone(sn.unfollow(1, 2))
            self.assertIs(sn.isFollowing(1, 2, 0), True)
            self.assertIs(sn.isFollowing(1, 2, 1), False)

    def test_example_2_follow_again(self):
        for sn in self.each():
            sn.follow(1, 2)
            self.assertEqual(sn.createSnapshot(), 0)
            sn.unfollow(1, 2)
            self.assertEqual(sn.createSnapshot(), 1)
            self.assertEqual(sn.createSnapshot(), 2)
            sn.follow(1, 2)
            self.assertEqual(sn.createSnapshot(), 3)
            self.assertEqual([sn.isFollowing(1, 2, v) for v in range(5)],
                             [True, False, False, True, True])
            self.assertFalse(sn.isFollowing(2, 1, 3))

    def test_example_3_last_edit_wins(self):
        for sn in self.each():
            sn.follow(5, 6)
            sn.unfollow(5, 6)
            self.assertEqual(sn.createSnapshot(), 0)
            sn.follow(5, 6)
            sn.unfollow(5, 6)
            sn.follow(5, 6)
            self.assertEqual(sn.createSnapshot(), 1)
            self.assertFalse(sn.isFollowing(5, 6, 0))
            self.assertTrue(sn.isFollowing(5, 6, 1))

    def test_open_version_changes_until_saved(self):
        for sn in self.each():
            self.assertFalse(sn.isFollowing(1, 2, 0))
            sn.follow(1, 2)
            self.assertTrue(sn.isFollowing(1, 2, 0))
            sn.unfollow(1, 2)
            self.assertFalse(sn.isFollowing(1, 2, 0))

    def test_undo_in_later_version_keeps_old_state(self):
        for sn in self.each():
            sn.follow(1, 2)
            sn.createSnapshot()
            sn.unfollow(1, 2)
            sn.follow(1, 2)
            sn.createSnapshot()
            self.assertEqual([sn.isFollowing(1, 2, v) for v in range(3)], [True] * 3)

    def test_repeated_and_empty_edits(self):
        for sn in self.each():
            sn.unfollow(1, 2)
            sn.createSnapshot()
            sn.follow(1, 2)
            sn.follow(1, 2)
            sn.createSnapshot()
            sn.follow(1, 2)
            sn.createSnapshot()
            sn.unfollow(1, 2)
            sn.unfollow(1, 2)
            self.assertEqual([sn.isFollowing(1, 2, v) for v in range(4)],
                             [False, True, True, False])

    def test_user_zero_and_unknown_users(self):
        for sn in self.each():
            sn.follow(0, 10**12)
            self.assertTrue(sn.isFollowing(0, 10**12, 0))
            self.assertFalse(sn.isFollowing(7, 8, 0))
            self.assertFalse(sn.isFollowing(7, 7, 0))

    def test_unknown_version(self):
        for sn in self.each():
            sn.follow(1, 2)
            for bad in (1, 2, -1, True, "0", 0.0, None):
                with self.assertRaises(ValueError):
                    sn.isFollowing(1, 2, bad)
            sn.createSnapshot()
            self.assertTrue(sn.isFollowing(1, 2, 1))
            with self.assertRaises(ValueError):
                sn.isFollowing(1, 2, 2)

    def test_bad_user_ids_change_nothing(self):
        for sn in self.each():
            sn.follow(1, 2)
            for a, b in ((-1, 2), (1, -2), (True, 2), (1, False), ("1", 2), (1, None), (1.0, 2)):
                for method in (sn.follow, sn.unfollow):
                    with self.assertRaises(ValueError):
                        method(a, b)
                with self.assertRaises(ValueError):
                    sn.isFollowing(a, b, 0)
            for method in (sn.follow, sn.unfollow):
                with self.assertRaises(ValueError):
                    method(3, 3)
            self.assertFalse(sn.isFollowing(3, 3, 0))
            self.assertTrue(sn.isFollowing(1, 2, 0))

    def test_random_against_full_copies(self):
        rng = random.Random(57)
        for cls in ALL_CLASSES:
            for _ in range(60):
                sn, ref = cls(), CopyingNetwork()
                for _ in range(120):
                    a, b = rng.sample(range(4), 2)
                    roll = rng.random()
                    if roll < 0.4:
                        sn.follow(a, b)
                        ref.follow(a, b)
                    elif roll < 0.75:
                        sn.unfollow(a, b)
                        ref.unfollow(a, b)
                    else:
                        self.assertEqual(sn.createSnapshot(), ref.createSnapshot())
                for v in range(len(ref.saved) + 1):
                    for a in range(4):
                        for b in range(4):
                            self.assertEqual(sn.isFollowing(a, b, v), (a, b) in ref.at(v))

    def test_many_edges_and_many_snapshots(self):
        # A full copy per snapshot would store 400 million relations here.
        for sn in self.each():
            for user in range(1, 20001):
                sn.follow(user, 0)
            for expected in range(20000):
                self.assertEqual(sn.createSnapshot(), expected)
            sn.unfollow(1, 0)
            self.assertTrue(sn.isFollowing(1, 0, 19999))
            self.assertFalse(sn.isFollowing(1, 0, 20000))

    def test_long_history_of_one_edge(self):
        for sn in self.each():
            for v in range(20000):
                (sn.follow if v % 2 == 0 else sn.unfollow)(1, 2)
                sn.createSnapshot()
            for v in range(20000):
                self.assertEqual(sn.isFollowing(1, 2, v), v % 2 == 0)

    def test_every_short_sequence_on_one_edge(self):
        for calls in itertools.product("fus", repeat=6):
            for cls in ALL_CLASSES:
                sn, ref = cls(), CopyingNetwork()
                for call in calls:
                    for network in (sn, ref):
                        if call == "f":
                            network.follow(1, 2)
                        elif call == "u":
                            network.unfollow(1, 2)
                        else:
                            network.createSnapshot()
                for v in range(len(ref.saved) + 1):
                    self.assertEqual(sn.isFollowing(1, 2, v), (1, 2) in ref.at(v), calls)

    def test_edits_in_one_version_do_not_pile_up(self):
        for sn in self.each():
            sn.createSnapshot()

            def toggle_one_relation():
                for _ in range(20000):
                    sn.follow(1, 2)
                    sn.unfollow(1, 2)

            def touch_many_relations():
                for user in range(1, 10001):
                    sn.follow(user, 0)
                    sn.unfollow(user, 0)

            self.assertLess(bytes_kept(toggle_one_relation), 50000)
            self.assertLess(bytes_kept(touch_many_relations), 50000)


class ListTests(unittest.TestCase):
    def test_lists_by_version(self):
        sn = SocialNetworkWithLists()
        for a, b in ((1, 9), (1, 3), (4, 3), (3, 1)):
            sn.follow(a, b)
        sn.createSnapshot()
        sn.unfollow(1, 9)
        sn.follow(1, 5)
        self.assertEqual(sn.getFollowing(1, 0), [3, 9])
        self.assertEqual(sn.getFollowing(1, 1), [3, 5])
        self.assertEqual(sn.getFollowers(3, 0), [1, 4])
        self.assertEqual(sn.getFollowers(9, 1), [])
        self.assertEqual(sn.getFollowers(42, 0), [])

    def test_lists_validation(self):
        sn = SocialNetworkWithLists()
        for method in (sn.getFollowing, sn.getFollowers):
            for user, version in ((-1, 0), (True, 0), (1, 1), (1, -1)):
                with self.assertRaises(ValueError):
                    method(user, version)

    def test_lists_random(self):
        rng = random.Random(571)
        for _ in range(60):
            sn, ref = SocialNetworkWithLists(), CopyingNetwork()
            for _ in range(100):
                a, b = rng.sample(range(5), 2)
                roll = rng.random()
                if roll < 0.45:
                    sn.follow(a, b)
                    ref.follow(a, b)
                elif roll < 0.8:
                    sn.unfollow(a, b)
                    ref.unfollow(a, b)
                else:
                    sn.createSnapshot()
                    ref.createSnapshot()
            for v in range(len(ref.saved) + 1):
                for u in range(5):
                    self.assertEqual(sn.getFollowing(u, v),
                                     sorted(b for a, b in ref.at(v) if a == u))
                    self.assertEqual(sn.getFollowers(u, v),
                                     sorted(a for a, b in ref.at(v) if b == u))


class RetentionTests(unittest.TestCase):
    def test_drop_keeps_later_answers(self):
        sn = SocialNetworkWithRetention()
        sn.follow(1, 2)
        sn.createSnapshot()
        sn.createSnapshot()
        sn.unfollow(1, 2)
        sn.createSnapshot()
        self.assertIsNone(sn.dropSnapshotsBefore(1))
        with self.assertRaises(ValueError):
            sn.isFollowing(1, 2, 0)
        self.assertEqual([sn.isFollowing(1, 2, v) for v in (1, 2, 3)], [True, False, False])
        self.assertEqual(sn.createSnapshot(), 3)

    def test_drop_does_not_go_back(self):
        sn = SocialNetworkWithRetention()
        for _ in range(4):
            sn.createSnapshot()
        sn.dropSnapshotsBefore(3)
        sn.dropSnapshotsBefore(3)
        sn.dropSnapshotsBefore(0)
        with self.assertRaises(ValueError):
            sn.isFollowing(1, 2, 2)
        self.assertFalse(sn.isFollowing(1, 2, 3))

    def test_drop_to_open_version_then_undo_its_edit(self):
        # The open version already holds a flip when older versions are dropped.
        for starts_on in (True, False):
            with self.subTest(starts_on=starts_on):
                sn = SocialNetworkWithRetention()
                if starts_on:
                    sn.follow(1, 2)
                sn.createSnapshot()
                change, undo = ((sn.unfollow, sn.follow) if starts_on
                                else (sn.follow, sn.unfollow))
                change(1, 2)
                sn.dropSnapshotsBefore(1)
                self.assertIs(sn.isFollowing(1, 2, 1), not starts_on)
                undo(1, 2)
                self.assertIs(sn.isFollowing(1, 2, 1), starts_on)
                sn.createSnapshot()
                change(1, 2)
                self.assertEqual([sn.isFollowing(1, 2, v) for v in (1, 2)],
                                 [starts_on, not starts_on])

    def test_drop_frees_memory(self):
        sn = SocialNetworkWithRetention()

        def fill_and_drop():
            for v in range(20000):
                (sn.follow if v % 2 == 0 else sn.unfollow)(1, 2)
                sn.createSnapshot()
            sn.dropSnapshotsBefore(19999)

        self.assertLess(bytes_kept(fill_and_drop), 50000)
        self.assertFalse(sn.isFollowing(1, 2, 19999))

    def test_drop_forgets_relations_removed_in_the_oldest_kept_version(self):
        sn = SocialNetworkWithRetention()

        def fill_and_drop():
            for user in range(1, 5001):
                sn.follow(user, 0)
            sn.createSnapshot()
            for user in range(1, 5001):
                sn.unfollow(user, 0)
            sn.dropSnapshotsBefore(1)

        self.assertLess(bytes_kept(fill_and_drop), 50000)
        self.assertFalse(sn.isFollowing(1, 0, 1))

    def test_drop_validation(self):
        sn = SocialNetworkWithRetention()
        sn.createSnapshot()
        for bad in (-1, 2, True, "1"):
            with self.assertRaises(ValueError):
                sn.dropSnapshotsBefore(bad)
        self.assertFalse(sn.isFollowing(1, 2, 0))

    def test_drop_random_mixed_with_edits(self):
        rng = random.Random(572)
        for _ in range(150):
            sn, ref, oldest = SocialNetworkWithRetention(), CopyingNetwork(), 0
            for _ in range(80):
                a, b = rng.sample(range(3), 2)
                roll = rng.random()
                if roll < 0.35:
                    sn.follow(a, b)
                    ref.follow(a, b)
                elif roll < 0.7:
                    sn.unfollow(a, b)
                    ref.unfollow(a, b)
                elif roll < 0.93:
                    self.assertEqual(sn.createSnapshot(), ref.createSnapshot())
                else:
                    cut = rng.randint(0, len(ref.saved))
                    sn.dropSnapshotsBefore(cut)
                    oldest = max(oldest, cut)
                for v in range(len(ref.saved) + 1):
                    if v < oldest:
                        with self.assertRaises(ValueError):
                            sn.isFollowing(a, b, v)
                    else:
                        self.assertEqual(sn.isFollowing(a, b, v), (a, b) in ref.at(v))


if __name__ == "__main__":
    unittest.main()
