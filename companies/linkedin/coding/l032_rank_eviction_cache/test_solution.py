import random
import tracemalloc
import unittest

from solution import (
    CompetingRankCache,
    LiveRankCache,
    RankCache,
    RecencyRankCache,
    RefreshableRankCache,
    StrictRankCache,
)

ADMITTING = (RankCache, RecencyRankCache, RefreshableRankCache, LiveRankCache, StrictRankCache)
ALL = ADMITTING + (CompetingRankCache,)
TIE_BY_RECENCY = (RecencyRankCache, RefreshableRankCache, LiveRankCache, StrictRankCache)


class V:
    """Test value with a rank that the test can change."""

    def __init__(self, rank):
        self.r = rank

    def rank(self):
        return self.r


class Brute:
    """List of [key, value, rank], ordered from the oldest seen to the newest."""

    def __init__(self, capacity, competing=False):
        self.capacity, self.competing, self.rows = capacity, competing, []

    def _find(self, key):
        for i, row in enumerate(self.rows):
            if row[0] == key:
                return i
        return -1

    def _drop_lowest(self):
        best = 0
        for i in range(1, len(self.rows)):
            if self.rows[i][2] < self.rows[best][2]:
                best = i
        del self.rows[best]

    def get(self, key):
        i = self._find(key)
        if i < 0:
            return None
        self.rows.append(self.rows.pop(i))
        return self.rows[-1][1]

    def put(self, key, value):
        i = self._find(key)
        if i >= 0:
            del self.rows[i]
        elif self.capacity == 0:
            return
        elif not self.competing and len(self.rows) == self.capacity:
            self._drop_lowest()
        self.rows.append([key, value, value.r])
        if len(self.rows) > self.capacity:
            self._drop_lowest()

    def refresh(self, key):
        i = self._find(key)
        if i >= 0:
            self.rows[i][2] = self.rows[i][1].r
        return i >= 0

    def refresh_all(self):
        for row in self.rows:
            row[2] = row[1].r


def stored(cache, keys):
    return {k for k in keys if k in cache}


class TestExamples(unittest.TestCase):
    def test_example_1(self):
        for cls in ADMITTING:
            with self.subTest(cls=cls.__name__):
                cache, b = cls(2), V(3)
                cache.put("a", V(5))
                cache.put("b", b)
                self.assertIs(cache.get("b"), b)
                cache.put("c", V(4))
                self.assertEqual(stored(cache, "abcd"), {"a", "c"})
                self.assertIsNone(cache.get("b"))
                cache.put("d", V(1))
                self.assertEqual(stored(cache, "abcd"), {"a", "d"})
                self.assertEqual(len(cache), 2)

    def test_example_2(self):
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache, low = cls(2), V(1)
                cache.put("a", V(5))
                cache.put("b", V(3))
                cache.put("b", V(9))
                cache.put("c", V(7))
                self.assertEqual(stored(cache, "abcd"), {"b", "c"})
                cache.put("b", low)
                self.assertEqual(stored(cache, "abcd"), {"b", "c"})
                self.assertIs(cache.get("b"), low)
                cache.put("d", V(2))
                self.assertEqual(stored(cache, "abcd"), {"c", "d"})

    def test_stable_ties_example(self):
        for cls in TIE_BY_RECENCY + (CompetingRankCache,):
            with self.subTest(cls=cls.__name__):
                cache = cls(2)
                cache.put("a", V(1))
                cache.put("b", V(1))
                cache.get("a")
                cache.put("c", V(1))
                self.assertEqual(stored(cache, "abc"), {"a", "c"})

    def test_new_entry_example_under_both_readings(self):
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache = cls(2)
                cache.put("a", V(5))
                cache.put("b", V(3))
                cache.put("c", V(1))
                kept = {"a", "b"} if cls is CompetingRankCache else {"a", "c"}
                self.assertEqual(stored(cache, "abc"), kept)

    def test_competing_new_entry_leaves_after_a_read(self):
        cache = CompetingRankCache(2)
        cache.put("a", V(5))
        cache.put("b", V(3))
        cache.get("b")
        cache.put("c", V(4))
        cache.put("d", V(1))
        self.assertEqual(stored(cache, "abcd"), {"a", "c"})


class TestEdges(unittest.TestCase):
    def test_bad_capacity(self):
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                with self.assertRaises(ValueError):
                    cls(-1)
                for bad in (True, 2.0, "2", None):
                    with self.assertRaises(TypeError):
                        cls(bad)

    def test_zero_capacity_stores_nothing_but_still_checks(self):
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache = cls(0)
                cache.put("a", V(1))
                self.assertEqual(len(cache), 0)
                self.assertIsNone(cache.get("a"))
                with self.assertRaises(TypeError):
                    cache.put("a", 7)

    def test_capacity_one(self):
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache = cls(1)
                cache.put("a", V(2))
                cache.put("b", V(3))
                self.assertEqual(stored(cache, "ab"), {"b"})

    def test_bad_rank_changes_nothing(self):
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache, a = cls(1), V(1)
                cache.put("a", a)
                for key in ("a", "b"):
                    with self.assertRaises(ValueError):
                        cache.put(key, V(float("nan")))
                    for bad in (V("9"), V(None), V(True), 5, None):
                        with self.assertRaises(TypeError):
                            cache.put(key, bad)
                self.assertIs(cache.get("a"), a)
                self.assertEqual(stored(cache, "ab"), {"a"})

    def test_infinite_negative_and_mixed_ranks(self):
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache = cls(3)
                cache.put(1, V(float("-inf")))
                cache.put(2, V(-2))
                cache.put(3, V(-1.5))
                cache.put(4, V(float("inf")))
                self.assertEqual(stored(cache, range(1, 6)), {2, 3, 4})
                cache.put(5, V(0))
                self.assertEqual(stored(cache, range(1, 6)), {3, 4, 5})

    def test_keys_that_cannot_be_ordered(self):
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache = cls(3)
                keys = [None, "a", 1, (2,)]
                for key in keys:
                    cache.put(key, V(4))
                self.assertEqual(len(cache), 3)
                self.assertIn((2,), cache)


class TestRecency(unittest.TestCase):
    def test_new_entry_wins_a_tie(self):
        for cls in TIE_BY_RECENCY:
            with self.subTest(cls=cls.__name__):
                cache = cls(2)
                cache.put("a", V(1))
                cache.put("b", V(1))
                cache.put("c", V(1))
                self.assertEqual(stored(cache, "abc"), {"b", "c"})

    def test_replacement_with_equal_rank_counts_as_seen(self):
        for cls in TIE_BY_RECENCY:
            with self.subTest(cls=cls.__name__):
                cache = cls(2)
                cache.put("a", V(1))
                cache.put("b", V(1))
                cache.put("a", V(1))
                cache.put("c", V(1))
                self.assertEqual(stored(cache, "abc"), {"a", "c"})

    def test_contains_and_misses_do_not_count_as_seen(self):
        for cls in TIE_BY_RECENCY:
            with self.subTest(cls=cls.__name__):
                cache = cls(2)
                cache.put("a", V(1))
                cache.put("b", V(1))
                self.assertIn("a", cache)
                self.assertIsNone(cache.get("z"))
                cache.put("c", V(1))
                self.assertEqual(stored(cache, "abcz"), {"b", "c"})

    def test_rank_comes_before_recency(self):
        for cls in TIE_BY_RECENCY:
            with self.subTest(cls=cls.__name__):
                cache = cls(2)
                cache.put("a", V(2))
                cache.put("b", V(1))
                cache.get("b")
                cache.put("c", V(3))
                self.assertEqual(stored(cache, "abc"), {"a", "c"})

    def test_equal_ranks_act_as_lru(self):
        rng, cache, order = random.Random(3), RecencyRankCache(4), []
        for _ in range(2000):
            key = rng.randrange(8)
            if rng.random() < 0.5:
                if cache.get(key) is not None:
                    order.remove(key)
                    order.append(key)
            else:
                cache.put(key, V(0))
                if key in order:
                    order.remove(key)
                order = (order + [key])[-4:]
            self.assertEqual(stored(cache, range(8)), set(order))


class TestChangingRanks(unittest.TestCase):
    def test_refresh_up_and_down(self):
        cache, a, b = RefreshableRankCache(2), V(1), V(5)
        cache.put("a", a)
        cache.put("b", b)
        a.r = 9
        self.assertIs(cache.refresh("a"), True)
        cache.put("c", V(6))
        self.assertEqual(stored(cache, "abc"), {"a", "c"})
        a.r = 0
        cache.refresh("a")
        cache.put("d", V(3))
        self.assertEqual(stored(cache, "abcd"), {"c", "d"})
        self.assertIs(cache.refresh("a"), False)

    def test_refresh_is_not_a_sighting(self):
        cache, a = RefreshableRankCache(2), V(1)
        cache.put("a", a)
        cache.put("b", V(1))
        for r in (7, 1, 7, 1):  # there and back, so the rank ends where it began
            a.r = r
            cache.refresh("a")
        cache.put("c", V(1))
        self.assertEqual(stored(cache, "abc"), {"b", "c"})

    def test_silent_change_waits_for_refresh(self):
        cache, a = RefreshableRankCache(2), V(1)
        cache.put("a", a)
        cache.put("b", V(5))
        a.r = 9
        cache.put("c", V(6))
        self.assertEqual(stored(cache, "abc"), {"b", "c"})

    def test_bad_refresh_changes_nothing(self):
        cache, a = RefreshableRankCache(2), V(4)
        cache.put("a", a)
        cache.put("b", V(3))
        a.r = float("nan")
        with self.assertRaises(ValueError):
            cache.refresh("a")
        cache.put("c", V(5))
        self.assertEqual(stored(cache, "abc"), {"a", "c"})

    def test_live_sees_silent_change(self):
        cache, a = LiveRankCache(2), V(1)
        cache.put("a", a)
        cache.put("b", V(5))
        a.r = 9
        cache.put("c", V(6))
        self.assertEqual(stored(cache, "abc"), {"a", "c"})

    def test_live_bad_stored_rank_changes_nothing(self):
        cache, a = LiveRankCache(2), V(1)
        cache.put("a", a)
        cache.put("b", V(5))
        a.r = "bad"
        with self.assertRaises(TypeError):
            cache.put("c", V(6))
        self.assertEqual(stored(cache, "abc"), {"a", "b"})


class TestRandom(unittest.TestCase):
    KEYS = range(9)

    def run_against_brute(self, cls, seed, distinct=False, change=None):
        rng = random.Random(seed)
        for _ in range(120):
            capacity = rng.randrange(7)
            cache = cls(capacity)
            brute = Brute(capacity, competing=cls is CompetingRankCache)
            values, count = [], 0
            for _ in range(120):
                key, roll = rng.choice(self.KEYS), rng.random()
                if roll < 0.35:
                    self.assertIs(cache.get(key), brute.get(key))
                elif roll < 0.5 and change and values:
                    rng.choice(values).r = rng.randrange(5)
                    if change == "refresh":
                        self.assertIs(cache.refresh(key), brute.refresh(key))
                    else:
                        brute.refresh_all()
                else:
                    count += 1
                    r = rng.randrange(1000) + count / 1000 if distinct else rng.randrange(5)
                    values.append(V(r))
                    cache.put(key, values[-1])
                    brute.put(key, values[-1])
                self.assertEqual(stored(cache, self.KEYS), {row[0] for row in brute.rows})
                self.assertEqual(len(cache), len(brute.rows))

    def test_base_with_distinct_ranks(self):
        self.run_against_brute(RankCache, 1, distinct=True)

    def test_recency(self):
        self.run_against_brute(RecencyRankCache, 2)

    def test_competing(self):
        self.run_against_brute(CompetingRankCache, 3)

    def test_strict(self):
        self.run_against_brute(StrictRankCache, 7)

    def test_strict_with_many_distinct_ranks(self):
        # Removals from the middle of a large set of ranks, checked call by call.
        rng = random.Random(8)
        for _ in range(60):
            capacity = rng.randrange(8, 40)
            cache, brute = StrictRankCache(capacity), Brute(capacity)
            for _ in range(600):
                key = rng.randrange(60)
                if rng.random() < 0.25:
                    self.assertIs(cache.get(key), brute.get(key))
                else:
                    value = V(rng.randrange(200))
                    cache.put(key, value)
                    brute.put(key, value)
                self.assertEqual(stored(cache, range(60)), {row[0] for row in brute.rows})

    def test_refreshable(self):
        self.run_against_brute(RefreshableRankCache, 4, change="refresh")

    def test_live(self):
        self.run_against_brute(LiveRankCache, 5, change="silent")

    def test_base_with_ties_keeps_the_right_ranks(self):
        rng = random.Random(6)
        for _ in range(200):
            capacity, kept_ranks = rng.randrange(1, 8), []
            ranks = [rng.randrange(4) for _ in range(20)]
            cache = RankCache(capacity)
            for key, r in enumerate(ranks):
                cache.put(key, V(r))
                if len(kept_ranks) == capacity:
                    kept_ranks.remove(min(kept_ranks))
                kept_ranks.append(r)
                self.assertIn(key, cache)
                kept = sorted(ranks[k] for k in stored(cache, range(20)))
                self.assertEqual(kept, sorted(kept_ranks))


class TestAdversarial(unittest.TestCase):
    def test_key_that_returns_does_not_inherit_old_records(self):
        # Key a leaves, comes back with a high rank, and its old records are low.
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache = cls(2)
                cache.put("a", V(1))
                cache.put("b", V(8))
                cache.put("c", V(9))
                self.assertNotIn("a", cache)
                cache.put("a", V(10))
                self.assertEqual(stored(cache, "abc"), {"a", "c"})
                cache.put("a", V(2))
                cache.put("a", V(10))
                cache.put("d", V(11))
                self.assertEqual(stored(cache, "abcd"), {"a", "d"})

    def test_all_entries_read_before_each_eviction(self):
        # Every heap record is out of date at every overflow.
        for cls in TIE_BY_RECENCY + (CompetingRankCache,):
            with self.subTest(cls=cls.__name__):
                cache, order = cls(50), list(range(50))
                rng = random.Random(9)
                for key in order:
                    cache.put(key, V(0))
                for new in range(50, 110):
                    rng.shuffle(order)
                    for key in order:
                        self.assertIsNotNone(cache.get(key))
                    cache.put(new, V(0))
                    order = order[1:] + [new]
                    self.assertEqual(stored(cache, range(110)), set(order))

    def test_integer_ranks_beyond_float_precision(self):
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache = cls(2)
                cache.put("a", V(2**53 + 1))
                cache.put("b", V(2**53))
                cache.put("c", V(10**400))
                self.assertEqual(stored(cache, "abc"), {"a", "c"})


class TestScale(unittest.TestCase):
    def test_every_single_put_compares_few_ranks(self):
        # Count order comparisons between ranks inside each call, not on average.
        # Half of the lowest ranks are replaced first, which leaves a design that
        # postpones its cleanup with a long chore for one later call.
        count = [0]

        class Counted(int):
            def __lt__(self, other):
                count[0] += 1
                return int(self) < int(other)

            def __gt__(self, other):
                count[0] += 1
                return int(self) > int(other)

            def __le__(self, other):
                count[0] += 1
                return int(self) <= int(other)

            def __ge__(self, other):
                count[0] += 1
                return int(self) >= int(other)

        n, rng = 1024, random.Random(11)
        ranks = list(range(n))
        rng.shuffle(ranks)
        cache, worst = StrictRankCache(n), 0
        calls = list(enumerate(ranks))
        calls += [(key, rank + 10 * n) for key, rank in enumerate(ranks) if rank < n // 2]
        calls += [(key, rng.randrange(100 * n)) for key in range(n, 4 * n)]
        for key, rank in calls:
            count[0] = 0
            cache.put(key, V(Counted(rank)))
            worst = max(worst, count[0])
        self.assertEqual(len(cache), n)
        self.assertGreater(worst, 0)
        self.assertLess(worst, 45)  # about 4 * log2(n)

    def test_memory_stays_bounded_under_replacement(self):
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache = cls(3)
                cache.put("x", V(-1))
                tracemalloc.start()
                try:
                    for i in range(20_000):
                        cache.put("y", V(i))
                    used, _ = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                self.assertLess(used, 100_000)

    def test_eviction_does_not_scan_everything(self):
        # 40,000 overflows of a cache with 20,000 entries. A full scan per
        # overflow would need 800 million steps.
        n, cache = 20_000, RecencyRankCache(20_000)
        for i in range(3 * n):
            cache.put(i, V(i))
        self.assertEqual(len(cache), n)
        self.assertNotIn(2 * n - 1, cache)
        self.assertIn(2 * n, cache)


class TestBoundaryAdversarial(unittest.TestCase):
    def test_rank_that_raises_changes_nothing(self):
        class Broken:
            def rank(self):
                raise RuntimeError("boom")

        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache, a = cls(1), V(1)
                cache.put("a", a)
                for key in ("a", "b"):
                    with self.assertRaises(RuntimeError):
                        cache.put(key, Broken())
                self.assertIs(cache.get("a"), a)
                self.assertEqual(stored(cache, "ab"), {"a"})

    def test_one_value_object_under_several_keys(self):
        for cls in ALL:
            with self.subTest(cls=cls.__name__):
                cache, shared = cls(3), V(2)
                for key in "abc":
                    cache.put(key, shared)
                for key in "abc":
                    cache.put(key, shared)
                cache.put("d", V(3))
                self.assertEqual(len(cache), 3)
                self.assertIn("d", cache)
                if cls is not RankCache:
                    self.assertEqual(stored(cache, "abcd"), {"b", "c", "d"})


if __name__ == "__main__":
    unittest.main()
