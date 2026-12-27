"""Tests for r007. Only the public API is used, so any correct design can pass."""
import random
import threading
import time
import unittest

from solution import (
    ArticleVotingSystem,
    LastThreeFlipsVotingSystem,
    ReadHeavyVotingSystem,
    StreamingVotingSystem,
    ThreadSafeVotingSystem,
)


class BruteForce:
    """Keeps the raw log of calls and replays all of it for each question."""

    def __init__(self):
        self.count = 0
        self.log = []

    def flips(self, user_id, k):
        state, out = {}, []
        for article, user, vote in self.log:
            if user != user_id:
                continue
            if vote * state.get(article, 0) == -1:
                out.append(article)
            state[article] = vote
        out.reverse()
        return out[:k]

    def top(self, k):
        state = {}
        for article, user, vote in self.log:
            state[article, user] = vote
        totals = {a: 0 for a in range(self.count)}
        for (article, _), vote in state.items():
            totals[article] += vote
        return sorted(totals, key=lambda a: (-totals[a], a))[:k]


class SlowUserId(int):
    """A user id that gives other threads a turn whenever it is hashed or compared."""

    def __hash__(self):
        time.sleep(0.0005)
        return int.__hash__(self)

    def __eq__(self, other):
        time.sleep(0.0005)
        return int(self) == int(other)


class VotingContract:
    """Rules shared by every version. Each subclass below runs them on one class."""

    system_class = ArticleVotingSystem
    largest_k = 12  # the largest flip count that the random test asks for

    def build(self, articles):
        system = self.system_class()
        return system, [system.add_article(f"Article {i}") for i in range(articles)]

    # source example
    def test_example(self):
        system, (a1, a2) = self.build(2)
        system.up_vote_article(a1, 100)
        system.down_vote_article(a1, 100)
        system.up_vote_article(a2, 100)
        system.down_vote_article(a2, 100)
        system.up_vote_article(a2, 100)
        self.assertEqual(system.get_most_recent_k_flips(100, 3), [a2, a2, a1])
        self.assertEqual(system.get_top_k(2), [a2, a1])

    # votes
    def test_ids_are_unique_integers_even_for_equal_names(self):
        system = self.system_class()
        ids = [system.add_article("Same") for _ in range(20)]
        self.assertTrue(all(isinstance(i, int) for i in ids))
        self.assertEqual(len(set(ids)), 20)

    def test_vote_methods_return_none(self):
        system, (a,) = self.build(1)
        self.assertIsNone(system.up_vote_article(a, 1))
        self.assertIsNone(system.down_vote_article(a, 1))
        self.assertIsNone(system.remove_vote(a, 1))

    def test_first_and_repeated_votes_are_not_flips(self):
        system, (a, b) = self.build(2)
        for _ in range(3):
            system.up_vote_article(a, 1)
            system.down_vote_article(b, 1)
        self.assertEqual(system.get_most_recent_k_flips(1, 3), [])

    def test_repeated_up_vote_counts_once(self):
        system, (a, b) = self.build(2)
        for _ in range(3):
            system.up_vote_article(b, 1)   # b = 1
        system.up_vote_article(a, 1)       # a = 1, so the smaller id wins the tie
        self.assertEqual(system.get_top_k(2), [a, b])

    def test_repeated_down_vote_counts_once(self):
        system, (a, b) = self.build(2)
        for _ in range(3):
            system.down_vote_article(a, 1)
        system.down_vote_article(b, 1)
        self.assertEqual(system.get_top_k(2), [a, b])

    def test_flip_up_moves_score_by_exactly_two(self):
        # x goes from -1 to +1. It must tie with +1, and beat 0.
        system, (zero, one, x, one_late) = self.build(4)
        system.up_vote_article(one, 1)
        system.up_vote_article(one_late, 1)
        system.down_vote_article(x, 1)
        system.up_vote_article(x, 1)
        self.assertEqual(system.get_top_k(4), [one, x, one_late, zero])

    def test_flip_down_moves_score_by_exactly_two(self):
        system, (low, x, low_late, zero) = self.build(4)
        system.down_vote_article(low, 1)
        system.down_vote_article(low_late, 1)
        system.up_vote_article(x, 1)
        system.down_vote_article(x, 1)
        self.assertEqual(system.get_top_k(4), [zero, low, x, low_late])

    def test_repeat_after_flip_is_not_another_flip(self):
        system, (a,) = self.build(1)
        system.up_vote_article(a, 1)
        system.down_vote_article(a, 1)
        system.down_vote_article(a, 1)
        self.assertEqual(system.get_most_recent_k_flips(1, 3), [a])

    def test_unknown_article_raises_and_changes_nothing(self):
        system, (a, b) = self.build(2)
        system.up_vote_article(b, 1)
        unused = next(i for i in range(1, 10) if i not in (a, b))
        for bad in (0, -1, -2, unused):
            for method in (system.up_vote_article, system.down_vote_article,
                           system.remove_vote):
                with self.assertRaises(ValueError):
                    method(bad, 1)
        self.assertEqual(system.get_top_k(9), [b, a])
        self.assertEqual(system.get_most_recent_k_flips(1, 3), [])

    # flips
    def test_more_than_k_flips_drops_the_oldest(self):
        system, ids = self.build(5)
        for a in ids:
            system.up_vote_article(a, 7)
            system.down_vote_article(a, 7)
        newest = ids[::-1]
        for k in range(4):
            self.assertEqual(system.get_most_recent_k_flips(7, k), newest[:k])

    def test_k_above_history_returns_everything(self):
        system, ids = self.build(5)
        for a in ids:
            system.down_vote_article(a, 7)
            system.up_vote_article(a, 7)
        for k in (4, 5, 6, 10**9):
            self.assertEqual(system.get_most_recent_k_flips(7, k), ids[::-1][:k])

    def test_users_are_separate_and_unknown_user_is_empty(self):
        system, (a, b) = self.build(2)
        system.up_vote_article(a, 1)
        system.down_vote_article(a, 2)     # another user's vote is not a flip
        system.down_vote_article(b, 2)
        system.up_vote_article(b, 2)
        self.assertEqual(system.get_most_recent_k_flips(1, 3), [])
        self.assertEqual(system.get_most_recent_k_flips(2, 3), [b])
        self.assertEqual(system.get_most_recent_k_flips(99, 3), [])

    def test_result_is_a_separate_list(self):
        system, (a,) = self.build(1)
        system.up_vote_article(a, 1)
        system.down_vote_article(a, 1)
        system.get_most_recent_k_flips(1, 3).append(-5)
        system.get_top_k(1).append(-5)
        self.assertEqual(system.get_most_recent_k_flips(1, 3), [a])
        self.assertEqual(system.get_top_k(3), [a])

    def test_negative_k_raises(self):
        system = self.system_class()
        with self.assertRaises(ValueError):
            system.get_most_recent_k_flips(1, -1)
        with self.assertRaises(ValueError):
            system.get_top_k(-1)

    def test_zero_and_negative_users_are_separate(self):
        # In CPython hash(-1) == hash(-2), so these keys also collide in a dictionary.
        system, (a, b) = self.build(2)
        for user in (0, -1, -2):
            system.up_vote_article(a, user)
        system.down_vote_article(a, -2)    # a = 1 + 1 - 1
        system.up_vote_article(b, 5)       # b = 1, so the smaller id wins the tie
        self.assertEqual([system.get_most_recent_k_flips(u, 3) for u in (0, -1, -2)],
                         [[], [], [a]])
        self.assertEqual(system.get_top_k(2), [a, b])

    # top k
    def test_empty_zero_and_large_k(self):
        system = self.system_class()
        self.assertEqual(system.get_top_k(3), [])
        a = system.add_article("A")
        self.assertEqual(system.get_top_k(0), [])
        self.assertEqual(system.get_top_k(50), [a])

    def test_unvoted_article_beats_negative_and_ties_use_smaller_id(self):
        system, (a, b, c, d) = self.build(4)
        system.down_vote_article(a, 1)
        system.up_vote_article(d, 1)
        self.assertEqual(system.get_top_k(4), [d, b, c, a])
        self.assertEqual(system.get_top_k(2), [d, b])

    def test_score_that_leaves_and_returns_is_listed_once(self):
        system, (a, b, c) = self.build(3)
        system.up_vote_article(a, 1)
        system.down_vote_article(a, 1)
        system.up_vote_article(a, 1)
        self.assertEqual(system.get_top_k(3), [a, b, c])

    def test_repeated_reads_agree(self):
        system, ids = self.build(6)
        for n, a in enumerate(ids):
            for user in range(n):
                system.up_vote_article(a, user)
        for _ in range(3):
            self.assertEqual(system.get_top_k(4), ids[::-1][:4])
        self.assertEqual(system.get_top_k(6), ids[::-1])

    def test_article_added_after_votes(self):
        system, (a,) = self.build(1)
        for _ in range(10):
            system.up_vote_article(a, 1)
            system.down_vote_article(a, 1)
        b = system.add_article("Late")
        self.assertEqual(system.get_top_k(2), [b, a])

    def test_new_articles_between_many_flips(self):
        system, ids = self.build(1)
        for user in range(30):
            system.down_vote_article(ids[0], user)
            system.up_vote_article(ids[0], user)
            system.down_vote_article(ids[0], user)
            ids.append(system.add_article("new"))
            self.assertEqual(system.get_top_k(2), ids[1:3] if user else [ids[1], ids[0]])
            self.assertEqual(system.get_top_k(99), ids[1:] + ids[:1])

    # remove vote
    def test_remove_restores_the_score(self):
        system, (a, b, c) = self.build(3)
        system.up_vote_article(c, 1)
        system.down_vote_article(a, 1)
        self.assertEqual(system.get_top_k(3), [c, b, a])
        system.remove_vote(c, 1)
        system.remove_vote(a, 1)
        self.assertEqual(system.get_top_k(3), [a, b, c])

    def test_remove_is_not_a_flip_and_next_vote_is_a_first_vote(self):
        system, (a,) = self.build(1)
        system.up_vote_article(a, 1)
        system.remove_vote(a, 1)
        system.down_vote_article(a, 1)
        self.assertEqual(system.get_most_recent_k_flips(1, 3), [])
        system.up_vote_article(a, 1)
        self.assertEqual(system.get_most_recent_k_flips(1, 3), [a])

    def test_remove_keeps_old_flips(self):
        system, (a,) = self.build(1)
        system.up_vote_article(a, 1)
        system.down_vote_article(a, 1)
        system.remove_vote(a, 1)
        self.assertEqual(system.get_most_recent_k_flips(1, 3), [a])

    def test_remove_without_a_vote_does_nothing(self):
        system, (a, b) = self.build(2)
        system.up_vote_article(b, 1)
        system.remove_vote(b, 2)
        system.remove_vote(a, 1)
        system.remove_vote(a, 1)
        self.assertEqual(system.get_top_k(2), [b, a])

    # randomized
    def test_random_calls_against_brute_force(self):
        rng = random.Random(7007)
        for _ in range(40):
            system, brute, ids = self.system_class(), BruteForce(), []
            for step in range(120):
                if not ids or (len(ids) < 7 and rng.random() < 0.06):
                    ids.append(system.add_article("x"))
                    brute.count += 1
                index, user = rng.randrange(len(ids)), rng.randrange(3)
                vote = rng.choice((1, 1, -1, -1, 0))
                method = {1: system.up_vote_article, -1: system.down_vote_article,
                          0: system.remove_vote}[vote]
                method(ids[index], user)
                brute.log.append((index, user, vote))
                if step % 3 == 0:
                    k = rng.randrange(len(ids) + 2)
                    self.assertEqual(system.get_top_k(k), [ids[i] for i in brute.top(k)])
                    k, who = rng.randrange(self.largest_k + 1), rng.randrange(4)
                    self.assertEqual(system.get_most_recent_k_flips(who, k),
                                     [ids[i] for i in brute.flips(who, k)])


class TestArticleVotingSystem(VotingContract, unittest.TestCase):
    system_class = ArticleVotingSystem


class TestReadHeavy(VotingContract, unittest.TestCase):
    system_class = ReadHeavyVotingSystem


class TestStreaming(VotingContract, unittest.TestCase):
    system_class = StreamingVotingSystem


class TestLastThree(VotingContract, unittest.TestCase):
    system_class = LastThreeFlipsVotingSystem
    largest_k = 3

    def test_k_above_history_returns_everything(self):
        system, (a, b) = self.build(2)  # k stops at 3 here, so the history is shorter
        for article in (a, b):
            system.up_vote_article(article, 7)
            system.down_vote_article(article, 7)
        self.assertEqual(system.get_most_recent_k_flips(7, 3), [b, a])

    def test_only_three_are_kept(self):
        system = LastThreeFlipsVotingSystem()
        ids = [system.add_article(str(i)) for i in range(4)]
        self.assertEqual(system.get_most_recent_3_flip_article(5), [])
        for n, a in enumerate(ids, start=1):
            system.up_vote_article(a, 5)
            system.down_vote_article(a, 5)
            self.assertEqual(system.get_most_recent_3_flip_article(5), ids[:n][::-1][:3])

    def test_k_above_three_raises(self):
        system = LastThreeFlipsVotingSystem()
        self.assertEqual(system.get_most_recent_k_flips(1, 3), [])
        with self.assertRaises(ValueError):
            system.get_most_recent_k_flips(1, 4)


class TestThreadSafe(VotingContract, unittest.TestCase):
    system_class = ThreadSafeVotingSystem

    def run_threads(self, targets):
        errors = []

        def guarded(target):
            try:
                target()
            except Exception as error:  # reported in the main thread below
                errors.append(error)

        threads = [threading.Thread(target=guarded, args=(t,)) for t in targets]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])

    def test_same_flip_down_from_many_threads_counts_once(self):
        for _ in range(5):
            system, (a, b) = self.build(2)
            system.down_vote_article(a, 1)
            system.up_vote_article(b, SlowUserId(9))
            self.run_threads([lambda: system.down_vote_article(b, SlowUserId(9))] * 8)
            self.assertEqual(system.get_most_recent_k_flips(9, 5), [b])
            system.down_vote_article(a, 2)
            self.assertEqual(system.get_top_k(2), [b, a])  # -1 and -2

    def test_same_flip_up_from_many_threads_counts_once(self):
        for _ in range(5):
            system, (a, b) = self.build(2)
            system.up_vote_article(a, 1)
            system.down_vote_article(b, SlowUserId(9))
            self.run_threads([lambda: system.up_vote_article(b, SlowUserId(9))] * 8)
            self.assertEqual(system.get_most_recent_k_flips(9, 5), [b])
            self.assertEqual(system.get_top_k(2), [a, b])  # 1 and 1, so a tie

    def test_same_removal_from_many_threads_counts_once(self):
        for _ in range(5):
            system, (a, b) = self.build(2)
            system.up_vote_article(b, SlowUserId(9))
            self.run_threads([lambda: system.remove_vote(b, SlowUserId(9))] * 8)
            system.up_vote_article(b, 1)
            self.assertEqual(system.get_top_k(2), [b, a])


if __name__ == "__main__":
    unittest.main()
