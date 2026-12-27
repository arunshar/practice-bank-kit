"""Tests for x004. Every import comes from the module solution."""

import random
import threading
import time
import tracemalloc
import unittest

from solution import (
    MISS,
    Entry,
    ScoredWeightedCache,
    ThreadSafeCache,
    WeightedCache,
    WeightedLRUCache,
    fewest_uses,
    fewest_uses_per_weight,
    run_commands,
)


class BruteHeaviest:
    """Keep a list of [key, value, weight] in write order and scan it."""

    def __init__(self, capacity, newest_first=True):
        self.capacity, self.newest_first, self.rows = capacity, newest_first, []

    def get(self, key):
        return next((v for k, v, _ in self.rows if k == key), -1)

    def put(self, key, value, weight):
        if weight > self.capacity:
            return
        self.rows = [row for row in self.rows if row[0] != key]
        self.rows.append([key, value, weight])
        while sum(row[2] for row in self.rows) > self.capacity:
            top = max(row[2] for row in self.rows)
            ties = [row for row in self.rows if row[2] == top]
            self.rows.remove(ties[-1] if self.newest_first else ties[0])

    def entries(self):
        return {k: (v, w) for k, v, w in self.rows}


class BruteScored:
    """Keep a list of [key, value, weight, uses] in use order and scan it."""

    def __init__(self, max_weight, score):
        self.max_weight, self.score, self.rows = max_weight, score, []

    def _take(self, key):
        for index, row in enumerate(self.rows):
            if row[0] == key:
                return self.rows.pop(index)
        return None

    def get(self, key):
        row = self._take(key)
        if row is None:
            return None
        row[3] += 1
        self.rows.append(row)
        return row[1]

    def put(self, key, value, weight):
        if weight > self.max_weight:
            return
        old = self._take(key)
        while sum(row[2] for row in self.rows) + weight > self.max_weight:
            # min returns the first lowest row, which is the oldest use.
            self.rows.remove(min(self.rows, key=lambda row: self.score(Entry(*row))))
        self.rows.append([key, value, weight, 1 if old is None else old[3] + 1])

    def entries(self):
        return {k: (v, w) for k, v, w, _ in self.rows}


def all_caches(limit):
    """One cache of each kind with the same limit."""
    return [
        WeightedCache(limit),
        WeightedCache(limit, newest_first=False),
        WeightedLRUCache(limit),
        ScoredWeightedCache(limit, fewest_uses),
        ScoredWeightedCache(limit, fewest_uses_per_weight),
    ]


class SharedRules(unittest.TestCase):
    """Rules that hold for every eviction policy."""

    def test_source_example_total_fits(self):
        for cache in all_caches(10):
            cache.put("a", 1, 6)
            cache.put("b", 2, 5)
            self.assertLessEqual(cache.total_weight(), 10)
            self.assertEqual(cache.entries(), {"b": (2, 5)})

    def test_exactly_full_evicts_nothing(self):
        for cache in all_caches(10):
            cache.put("a", 1, 6)
            cache.put("b", 2, 4)
            self.assertEqual(cache.entries(), {"a": (1, 6), "b": (2, 4)})
            self.assertEqual(cache.total_weight(), 10)
            self.assertEqual(len(cache), 2)

    def test_item_as_heavy_as_the_limit_fits(self):
        for cache in all_caches(7):
            cache.put("a", 1, 7)
            self.assertEqual(cache.entries(), {"a": (1, 7)})

    def test_oversized_put_is_ignored(self):
        for cache in all_caches(10):
            cache.put("a", 1, 3)
            cache.put("b", 2, 11)
            cache.put("a", 9, 11)
            self.assertEqual(cache.entries(), {"a": (1, 3)})
            self.assertEqual(cache.total_weight(), 3)

    def test_update_replaces_the_old_weight(self):
        for cache in all_caches(10):
            cache.put("a", 1, 6)
            cache.put("b", 2, 4)
            cache.put("a", 3, 5)
            self.assertEqual(cache.entries(), {"a": (3, 5), "b": (2, 4)})
            self.assertEqual(cache.total_weight(), 9)

    def test_update_of_a_single_entry_up_to_the_limit(self):
        for cache in all_caches(10):
            cache.put("a", 1, 8)
            cache.put("a", 2, 10)
            self.assertEqual(cache.entries(), {"a": (2, 10)})

    def test_smallest_limit(self):
        for cache in all_caches(1):
            cache.put("a", 1, 1)
            self.assertEqual(cache.get("a"), 1)
            cache.put("b", 2, 2)
            self.assertEqual(cache.entries(), {"a": (1, 1)})

    def test_contains_and_len_on_empty_cache(self):
        for cache in all_caches(5):
            self.assertEqual(len(cache), 0)
            self.assertNotIn("a", cache)
            self.assertEqual(cache.total_weight(), 0)
            cache.put("a", 1, 1)
            self.assertIn("a", cache)

    def test_bad_weight_raises_and_changes_nothing(self):
        for cache in all_caches(10):
            cache.put("a", 1, 3)
            for weight in (0, -1, 2.0, "3", None, True):
                with self.assertRaises(ValueError):
                    cache.put("a", 9, weight)
            self.assertEqual(cache.entries(), {"a": (1, 3)})

    def test_bad_limit_raises(self):
        for limit in (0, -5, 1.5, "4", None, True):
            with self.assertRaises(ValueError):
                WeightedCache(limit)
            with self.assertRaises(ValueError):
                WeightedLRUCache(limit)
            with self.assertRaises(ValueError):
                ScoredWeightedCache(limit, fewest_uses)

    def test_keys_that_cannot_be_ordered(self):
        for cache in all_caches(4):
            for key in (1, "one", (1, 2), None, 2.5, frozenset({3})):
                cache.put(key, "v", 1)
            self.assertEqual(cache.total_weight(), 4)

    def test_entries_is_a_copy(self):
        for cache in all_caches(4):
            cache.put("a", 1, 1)
            cache.entries().clear()
            self.assertIn("a", cache)


class HeaviestFirst(unittest.TestCase):
    def test_source_example(self):
        cache = WeightedCache(10)
        cache.put("A", 1, 6)
        self.assertEqual(cache.total_weight(), 6)
        cache.put("B", 2, 5)
        self.assertEqual(cache.get("A"), -1)
        self.assertEqual(cache.get("B"), 2)
        self.assertEqual(MISS, -1)

    def test_the_new_entry_can_leave_at_once(self):
        cache = WeightedCache(10)
        cache.put("a", 1, 5)
        cache.put("b", 2, 6)
        self.assertEqual(cache.entries(), {"a": (1, 5)})

    def test_growing_update_can_remove_its_own_key(self):
        cache = WeightedCache(12)
        for key, weight in (("a", 5), ("b", 4), ("c", 3)):
            cache.put(key, key, weight)
        cache.put("c", "c2", 11)  # Total 20, and c itself is the heaviest.
        self.assertEqual(cache.entries(), {"a": ("a", 5), "b": ("b", 4)})

    def test_one_put_removes_at_most_one_key(self):
        rng = random.Random(5)
        cache = WeightedCache(60)
        for step in range(3000):
            before = set(cache.entries())
            key = rng.randrange(30)
            cache.put(key, step, rng.randint(1, 60))
            gone = (before | {key}) - set(cache.entries())
            self.assertLessEqual(len(gone), 1)

    def test_tie_newest_written_leaves(self):
        cache = WeightedCache(10)
        cache.put("a", 1, 5)
        cache.put("b", 2, 5)
        cache.put("c", 3, 1)
        self.assertEqual(cache.entries(), {"a": (1, 5), "c": (3, 1)})

    def test_tie_oldest_written_leaves(self):
        cache = WeightedCache(10, newest_first=False)
        cache.put("a", 1, 5)
        cache.put("b", 2, 5)
        cache.put("c", 3, 1)
        self.assertEqual(cache.entries(), {"b": (2, 5), "c": (3, 1)})

    def test_an_update_renews_the_write_time(self):
        for newest_first, survivor in ((True, "b"), (False, "a")):
            cache = WeightedCache(10, newest_first)
            cache.put("a", 1, 5)
            cache.put("b", 2, 5)
            cache.put("a", 3, 5)
            cache.put("c", 4, 1)
            self.assertEqual(set(cache.entries()), {survivor, "c"})

    def test_equal_weights_and_a_full_cache(self):
        frozen, moving = WeightedCache(3), WeightedCache(3, newest_first=False)
        for number in range(6):
            frozen.put(number, number, 1)
            moving.put(number, number, 1)
        self.assertEqual(set(frozen.entries()), {0, 1, 2})
        self.assertEqual(set(moving.entries()), {3, 4, 5})

    def test_get_does_not_change_the_order(self):
        cache = WeightedCache(10)
        cache.put("a", 1, 5)
        cache.put("b", 2, 5)
        cache.get("b")
        cache.get("a")
        cache.put("c", 3, 1)
        self.assertNotIn("b", cache)

    def test_old_weight_no_longer_counts(self):
        cache = WeightedCache(10)
        cache.put("a", 1, 9)
        cache.put("a", 1, 1)
        cache.put("b", 2, 6)
        cache.put("c", 3, 5)  # Total 12: b is the heaviest, and a stays.
        self.assertEqual(cache.entries(), {"a": (1, 1), "c": (3, 5)})

    def test_key_that_returns_after_eviction(self):
        cache = WeightedCache(10)
        cache.put("a", 1, 6)
        cache.put("b", 2, 5)
        cache.put("a", 3, 2)
        self.assertEqual(cache.entries(), {"a": (3, 2), "b": (2, 5)})
        cache.put("c", 4, 4)
        self.assertEqual(cache.entries(), {"a": (3, 2), "c": (4, 4)})

    def test_entries_leave_in_falling_weight_order(self):
        rng = random.Random(4)
        base = 100
        weights = rng.sample(range(base, base + 51), 40)
        cache = WeightedCache(sum(weights))
        for weight in weights:
            cache.put(weight, None, weight)
        left, alive, filler = [], set(weights), 0
        need = 1
        while alive:
            half = need // 2
            for part in (half, need - half):
                if part:
                    filler += 1
                    cache.put(("fill", filler), None, part)
            gone = [weight for weight in alive if weight not in cache]
            self.assertEqual(len(gone), 1)
            left += gone
            alive.remove(gone[0])
            need = gone[0]
        self.assertEqual(left, sorted(weights, reverse=True))

    def test_random_against_brute_force(self):
        rng = random.Random(20261226)
        for _ in range(300):
            capacity = rng.randint(1, 25)
            newest_first = rng.random() < 0.5
            cache = WeightedCache(capacity, newest_first)
            brute = BruteHeaviest(capacity, newest_first)
            for step in range(120):
                key = rng.randrange(9)
                if rng.random() < 0.3:
                    self.assertEqual(cache.get(key), brute.get(key))
                else:
                    weight = rng.randint(1, max(2, capacity // 2 + 2))
                    cache.put(key, step, weight)
                    brute.put(key, step, weight)
                self.assertEqual(cache.entries(), brute.entries())
                self.assertEqual(
                    cache.total_weight(), sum(w for _, w in brute.entries().values())
                )


class RecencyPolicy(unittest.TestCase):
    def test_oldest_use_leaves_first(self):
        cache = WeightedLRUCache(10)
        cache.put("a", 1, 2)
        cache.put("b", 2, 7)
        self.assertEqual(cache.get("a"), 1)
        cache.put("c", 3, 3)
        self.assertEqual(cache.entries(), {"a": (1, 2), "c": (3, 3)})

    def test_the_new_entry_stays_even_when_it_is_heaviest(self):
        cache = WeightedLRUCache(10)
        for key in "abcde":
            cache.put(key, key, 2)
        cache.put("z", "z", 9)
        self.assertEqual(cache.entries(), {"z": ("z", 9)})

    def test_growing_update_evicts_others(self):
        cache = WeightedLRUCache(10)
        cache.put("a", 1, 3)
        cache.put("b", 2, 3)
        cache.put("c", 3, 3)
        cache.put("a", 4, 5)
        self.assertEqual(cache.entries(), {"c": (3, 3), "a": (4, 5)})

    def test_miss_and_ignored_put_are_not_uses(self):
        cache = WeightedLRUCache(4)
        cache.put("a", 1, 2)
        cache.put("b", 2, 2)
        self.assertIsNone(cache.get("zzz"))
        cache.put("a", 9, 5)
        self.assertIn("a", cache)
        cache.put("c", 3, 1)
        self.assertEqual(set(cache.entries()), {"b", "c"})

    def test_stored_none_is_present(self):
        cache = WeightedLRUCache(2)
        cache.put("a", None, 1)
        cache.put("b", 1, 1)
        self.assertIsNone(cache.get("a"))
        self.assertIn("a", cache)
        cache.put("c", 1, 1)
        self.assertEqual(set(cache.entries()), {"a", "c"})

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(200):
            limit = rng.randint(1, 25)
            cache = WeightedLRUCache(limit)
            # With a constant score, only the time of the last use matters.
            compare_with_brute(self, rng, cache, BruteScored(limit, lambda _: 0), limit)


def compare_with_brute(case, rng, cache, brute, limit):
    for step in range(120):
        key = rng.randrange(9)
        if rng.random() < 0.5:
            case.assertEqual(cache.get(key), brute.get(key))
        else:
            weight = rng.randint(1, max(2, limit // 2 + 2))
            cache.put(key, step, weight)
            brute.put(key, step, weight)
        case.assertEqual(cache.entries(), brute.entries())
        case.assertEqual(
            cache.total_weight(), sum(w for _, w in brute.entries().values())
        )


class ScorePolicy(unittest.TestCase):
    def test_fewest_uses_leaves_first(self):
        cache = ScoredWeightedCache(10, fewest_uses)
        cache.put("a", 1, 5)
        cache.put("b", 2, 5)
        cache.get("a")
        cache.put("c", 3, 1)
        self.assertEqual(cache.entries(), {"a": (1, 5), "c": (3, 1)})

    def test_equal_scores_use_recency(self):
        cache = ScoredWeightedCache(4, fewest_uses)
        cache.put("a", 1, 2)
        cache.put("b", 2, 2)
        cache.get("b")
        cache.get("a")
        cache.put("c", 3, 1)
        self.assertEqual(set(cache.entries()), {"a", "c"})

    def test_weight_changes_the_choice(self):
        def fill(score):
            cache = ScoredWeightedCache(10, score)
            cache.put("big", 0, 8)
            for _ in range(3):
                cache.get("big")  # 4 uses, 0.5 per unit of weight.
            cache.put("small", 0, 2)  # 1 use, 0.5 per unit of weight.
            cache.get("small")  # 2 uses, 1.0 per unit of weight.
            cache.put("new", 0, 1)
            return set(cache.entries())

        self.assertEqual(fill(fewest_uses), {"big", "new"})
        self.assertEqual(fill(fewest_uses_per_weight), {"small", "new"})

    def test_written_key_never_leaves_itself(self):
        cache = ScoredWeightedCache(10, fewest_uses)
        cache.put("a", 1, 4)
        cache.put("b", 2, 4)
        for _ in range(5):
            cache.get("b")
        cache.put("a", 3, 7)  # a has fewer uses, but it is being written.
        self.assertEqual(cache.entries(), {"a": (3, 7)})

    def test_use_count_restarts_after_eviction(self):
        seen = []

        def score(entry):
            seen.append((entry.key, entry.use_count))
            return entry.use_count

        cache = ScoredWeightedCache(1, score)
        cache.put("a", 1, 1)
        cache.get("a")
        cache.put("a", 2, 1)
        cache.put("b", 1, 1)
        cache.put("a", 1, 1)
        self.assertEqual(seen, [("a", 1), ("a", 2), ("a", 3), ("b", 1), ("a", 1)])

    def test_nan_score_changes_nothing(self):
        cache = ScoredWeightedCache(
            4, lambda entry: float("nan") if entry.value == "bad" else 0.0
        )
        cache.put("a", 1, 4)
        with self.assertRaises(ValueError):
            cache.put("b", "bad", 2)
        self.assertEqual(cache.entries(), {"a": (1, 4)})

    def test_score_functions(self):
        entry = Entry("k", "v", 8, 2)
        self.assertEqual(fewest_uses(entry), 2)
        self.assertEqual(fewest_uses_per_weight(entry), 0.25)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for score in (fewest_uses, fewest_uses_per_weight, lambda e: -e.weight):
            for _ in range(100):
                limit = rng.randint(1, 25)
                compare_with_brute(
                    self, rng, ScoredWeightedCache(limit, score),
                    BruteScored(limit, score), limit,
                )


class ScaleAndMemory(unittest.TestCase):
    def test_hundred_thousand_operations(self):
        rng = random.Random(3)
        for cache in all_caches(10**9):
            started = time.perf_counter()
            for step in range(100_000):
                key = rng.randrange(20_000)
                if step % 2:
                    cache.get(key)
                else:
                    cache.put(key, step, rng.randint(1, 200_000))
            self.assertLessEqual(cache.total_weight(), 10**9)
            self.assertLess(time.perf_counter() - started, 3)

    def test_repeated_updates_do_not_grow_memory(self):
        for cache in all_caches(100):
            tracemalloc.start()
            try:
                for step in range(20_000):
                    cache.put("hot", 0, 1 + step % 50)
                    cache.get("hot")
                size, _ = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            self.assertLess(size, 50_000)


class OverlapDetector:
    """A fake cache that records whether two calls ever ran together."""

    def __init__(self):
        self.busy, self.overlapped, self.calls = False, False, 0

    def _visit(self):
        if self.busy:
            self.overlapped = True
        self.busy = True
        time.sleep(0.0005)
        self.calls += 1
        self.busy = False

    def get(self, key):
        self._visit()
        return key

    def put(self, key, value, weight):
        self._visit()


class SeveralThreads(unittest.TestCase):
    def run_threads(self, work):
        threads = [threading.Thread(target=work, args=(n,)) for n in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())

    def test_calls_never_overlap(self):
        for use_get, use_put in ((True, False), (False, True), (True, True)):
            fake = OverlapDetector()
            shared = ThreadSafeCache(fake)

            def work(number):
                for _ in range(10):
                    if use_get:
                        shared.get(number)
                    if use_put:
                        shared.put(number, 0, 1)

            self.run_threads(work)
            self.assertFalse(fake.overlapped)
            self.assertEqual(fake.calls, 60 * (use_get + use_put))

    def test_total_holds_after_mixed_work(self):
        inner = WeightedLRUCache(50)
        shared = ThreadSafeCache(inner)

        def work(number):
            rng = random.Random(number)
            for _ in range(2000):
                shared.put(rng.randrange(40), number, rng.randint(1, 20))
                shared.get(rng.randrange(40))

        self.run_threads(work)
        self.assertLessEqual(inner.total_weight(), 50)
        self.assertEqual(
            inner.total_weight(), sum(w for _, w in inner.entries().values())
        )

    def test_error_releases_the_cache(self):
        shared = ThreadSafeCache(WeightedCache(5))
        with self.assertRaises(ValueError):
            shared.put("a", 1, 0)
        done = []
        thread = threading.Thread(
            target=lambda: done.append(shared.get("a")), daemon=True
        )
        thread.start()
        thread.join(timeout=2)
        self.assertEqual(done, [-1])


class Commands(unittest.TestCase):
    def test_source_example_as_commands(self):
        script = "10\n4\nPUT A 1 6\nPUT B 2 5\nGET A\nGET B\n"
        self.assertEqual(run_commands(script), "-1\n2")

    def test_no_commands_and_blank_lines(self):
        self.assertEqual(run_commands("5\n0\n"), "")
        self.assertEqual(run_commands("\n5\n\n2\nPUT a -7 1\n\n  GET a\n"), "-7")

    def test_bad_scripts(self):
        for script in (
            "", "5", "0\n0", "-3\n0", "5\n2\nGET a", "5\n0\nGET a", "5\n-1",
            "5\n1\nget a", "5\n1\nGET", "5\n1\nGET a b", "5\n1\nPUT a 1",
            "5\n1\nPUT a 1 0", "5\n1\nPUT a 1 -2", "5\n1\nPUT a x 1",
            "5\n1\nPUT a 1 \u0663", "5\n1\nPUT a 1_0 1", "5\n1\nPUT a - 1",
            "5 5\n0", "5\n1\nDEL a",
        ):
            with self.subTest(script=script), self.assertRaises(ValueError):
                run_commands(script)


class Adversarial(unittest.TestCase):
    def test_rare_separator_does_not_start_a_new_command(self):
        with self.assertRaises(ValueError):
            run_commands("5\n2\nGET a\u2028GET b")
        self.assertEqual(run_commands("5\r\n1\r\nGET a\r\n"), "-1")

    def test_returning_key_with_its_old_weight(self):
        # The first heap item of "a" looks right by weight, but its write time is old.
        cache = WeightedCache(10)
        cache.put("a", 1, 5)
        cache.put("b", 2, 5)
        cache.put("a", 3, 1)
        cache.put("a", 4, 5)
        cache.put("c", 5, 1)
        self.assertEqual(cache.entries(), {"b": (2, 5), "c": (5, 1)})

    def test_shrinking_update_then_exact_fit(self):
        for cache in all_caches(10):
            cache.put("a", 1, 10)
            cache.put("a", 2, 1)
            cache.put("b", 3, 9)
            self.assertEqual(cache.entries(), {"a": (2, 1), "b": (3, 9)})

    def test_unhashable_key_changes_nothing(self):
        for cache in all_caches(5):
            cache.put("a", 1, 3)
            with self.assertRaises(TypeError):
                cache.put([], 2, 5)
            self.assertEqual(cache.entries(), {"a": (1, 3)})
            self.assertEqual(cache.total_weight(), 3)


if __name__ == "__main__":
    unittest.main()
