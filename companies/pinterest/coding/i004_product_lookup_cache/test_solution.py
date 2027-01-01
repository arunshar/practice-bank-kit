"""Tests for i004. Every fake lives here, so the tests need only the public names."""
import random
import threading
import time
import unittest

from solution import (
    DEFAULT_TTL_SECONDS,
    ConcurrentProductService,
    InMemoryCache,
    Product,
    ProductLoadTimeout,
    ProductService,
    cache_key,
)

WAIT = 5.0  # an upper bound for thread hand-offs, never reached when the code is right


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class FakeRepository:
    """Holds rows, logs calls and runs an optional hook after it reads a row."""

    def __init__(self, *products):
        self.rows = {p.product_id: p for p in products}
        self.reads = []
        self.error = None
        self.after_read = None
        self.save_then_fail = False

    def get(self, product_id):
        self.reads.append(product_id)
        if self.error is not None:
            raise self.error
        row = self.rows.get(product_id)
        if self.after_read is not None:
            self.after_read(product_id)
        return row

    def save(self, product):
        self.rows[product.product_id] = product
        if self.save_then_fail:
            raise TimeoutError("the reply was lost")

    def delete(self, product_id):
        self.rows.pop(product_id, None)


class FakeCache:
    """A dict with expiry, failure switches and hooks."""

    def __init__(self, clock=None):
        self.clock = clock or FakeClock()
        self.data = {}
        self.ttls = []
        self.failing = set()
        self.after_get = None
        self.before_set = None
        self.before_delete = None

    def get(self, key):
        if "get" in self.failing:
            raise ConnectionError("cache get")
        value, deadline = self.data.get(key, (None, 0.0))
        if self.clock() >= deadline:
            value = None
        if self.after_get is not None:
            return self.after_get(key, value)
        return value

    def set(self, key, value, ttl_seconds):
        if "set" in self.failing:
            raise ConnectionError("cache set")
        if self.before_set is not None:
            self.before_set(key)
        self.ttls.append(ttl_seconds)
        self.data[key] = (value, self.clock() + ttl_seconds)

    def delete(self, key):
        if "delete" in self.failing:
            raise ConnectionError("cache delete")
        if self.before_delete is not None:
            self.before_delete(key)
        self.data.pop(key, None)


class FalsyProduct(Product):
    def __bool__(self):
        return False


OLD, NEW = Product("p1", "old"), Product("p1", "new")


class KeyTests(unittest.TestCase):
    def test_key_text(self):
        self.assertEqual(cache_key("p1"), "product:p1")

    def test_different_ids_get_different_keys(self):
        ids = ["p1", "P1", " p1", "p1 ", "p:1", "product:p1", "1", "01"]
        self.assertEqual(len({cache_key(i) for i in ids}), len(ids))

    def test_bad_ids(self):
        for bad in ("", None, 1, b"p1"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cache_key(bad)


class InMemoryCacheTests(unittest.TestCase):
    def test_expires_at_the_exact_deadline(self):
        clock = FakeClock()
        cache = InMemoryCache(clock)
        cache.set("k", OLD, ttl_seconds=10)
        clock.now = 9.999
        self.assertEqual(cache.get("k"), OLD)
        clock.now = 10.0
        self.assertIsNone(cache.get("k"))

    def test_a_new_set_renews_and_a_read_does_not(self):
        clock = FakeClock()
        cache = InMemoryCache(clock)
        cache.set("k", OLD, ttl_seconds=10)
        clock.now = 6
        cache.set("k", NEW, ttl_seconds=10)
        clock.now = 15
        self.assertEqual(cache.get("k"), NEW)
        clock.now = 16
        self.assertIsNone(cache.get("k"))

    def test_delete_and_missing_key(self):
        cache = InMemoryCache(FakeClock())
        cache.delete("k")
        cache.set("k", OLD, ttl_seconds=1)
        cache.delete("k")
        self.assertIsNone(cache.get("k"))

    def test_bad_ttl(self):
        for bad in (0, -1, 1.5, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                InMemoryCache(FakeClock()).set("k", OLD, ttl_seconds=bad)


class ServiceRules:
    """Rules that both services must follow."""

    service_class = None

    def make(self, *products, **options):
        self.clock = FakeClock()
        self.repo = FakeRepository(*products)
        self.cache = FakeCache(self.clock)
        return self.service_class(self.repo, self.cache, **options)

    def test_source_example(self):
        service = self.make(OLD)
        self.assertEqual(service.get_product("p1"), OLD)
        self.assertEqual(self.repo.reads, ["p1"])
        self.assertEqual(self.cache.data["product:p1"][0], OLD)
        self.assertEqual(service.get_product("p1"), OLD)
        self.assertEqual(self.repo.reads, ["p1"])
        self.assertEqual(service.stats(), {"hits": 1, "misses": 1, "cache_errors": 0})

    def test_missing_product_is_not_stored(self):
        service = self.make()
        self.assertIsNone(service.get_product("p1"))
        self.assertEqual(self.cache.data, {})
        self.repo.rows["p1"] = OLD
        self.assertEqual(service.get_product("p1"), OLD)
        self.assertEqual(self.repo.reads, ["p1", "p1"])

    def test_falsy_product_is_still_a_hit(self):
        product = FalsyProduct("p1", "sample")
        service = self.make(product)
        self.assertIs(service.get_product("p1"), product)
        self.assertIs(service.get_product("p1"), product)
        self.assertEqual(self.repo.reads, ["p1"])

    def test_ids_do_not_mix(self):
        other = Product("p2", "other")
        service = self.make(OLD, other)
        for _ in range(2):
            self.assertEqual(service.get_product("p1"), OLD)
            self.assertEqual(service.get_product("p2"), other)
        self.assertEqual(self.repo.reads, ["p1", "p2"])

    def test_ttl_default_custom_and_boundary(self):
        self.assertEqual(DEFAULT_TTL_SECONDS, 300)
        self.make(OLD).get_product("p1")
        self.assertEqual(self.cache.ttls, [300])
        service = self.make(OLD, ttl_seconds=7)
        service.get_product("p1")
        self.repo.rows["p1"] = NEW  # a write that bypasses the service
        self.clock.now = 6.9
        self.assertEqual(service.get_product("p1"), OLD)
        self.clock.now = 7
        self.assertEqual(service.get_product("p1"), NEW)

    def test_bad_arguments(self):
        for bad in (0, -5, 1.5, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.make(ttl_seconds=bad)
        service = self.make(OLD)
        for call in (service.get_product, service.delete_product, service.invalidate_product):
            with self.assertRaises(ValueError):
                call("")
        with self.assertRaises(ValueError):
            service.update_product(Product("", "no id"))
        self.assertEqual(self.repo.reads, [])
        self.assertNotIn("", self.repo.rows)

    def test_cache_read_failure_uses_the_repository(self):
        service = self.make(OLD)
        self.cache.failing = {"get"}
        self.assertEqual(service.get_product("p1"), OLD)
        self.assertEqual(service.get_product("p1"), OLD)
        self.assertEqual(self.repo.reads, ["p1", "p1"])
        self.assertGreaterEqual(service.stats()["cache_errors"], 2)

    def test_cache_write_failure_still_returns_the_product(self):
        service = self.make(OLD)
        self.cache.failing = {"set"}
        self.assertEqual(service.get_product("p1"), OLD)
        self.assertEqual(service.stats()["cache_errors"], 1)
        self.cache.failing = set()
        service.get_product("p1")
        service.get_product("p1")
        self.assertEqual(self.repo.reads, ["p1", "p1"])

    def test_repository_failure_reaches_the_caller_and_is_not_stored(self):
        service = self.make(OLD)
        self.repo.error = TimeoutError("slow")
        with self.assertRaises(TimeoutError):
            service.get_product("p1")
        self.assertEqual(self.cache.data, {})
        self.repo.error = None
        self.assertEqual(service.get_product("p1"), OLD)

    def test_hit_works_while_the_repository_is_down(self):
        service = self.make(OLD)
        service.get_product("p1")
        self.repo.error = TimeoutError("down")
        self.assertEqual(service.get_product("p1"), OLD)

    def test_update_and_delete(self):
        service = self.make(OLD)
        service.get_product("p1")
        service.update_product(NEW)
        self.assertEqual(service.get_product("p1"), NEW)
        service.delete_product("p1")
        self.assertIsNone(service.get_product("p1"))

    def test_cache_is_dropped_after_the_row_is_written(self):
        service = self.make(OLD)
        service.get_product("p1")
        rows_seen = []
        self.cache.before_delete = lambda key: rows_seen.append(self.repo.rows.get("p1"))
        service.update_product(NEW)
        service.delete_product("p1")
        self.assertEqual(rows_seen, [NEW, None])

    def test_save_that_commits_and_then_fails(self):
        service = self.make(OLD)
        service.get_product("p1")
        self.repo.save_then_fail = True
        with self.assertRaises(TimeoutError):
            service.update_product(NEW)
        self.assertEqual(service.get_product("p1"), NEW)

    def test_failed_cache_delete_is_bounded_by_the_ttl(self):
        service = self.make(OLD, ttl_seconds=10)
        service.get_product("p1")
        self.cache.failing = {"delete"}
        service.update_product(NEW)  # must not raise
        self.assertEqual(service.stats()["cache_errors"], 1)
        self.assertEqual(service.get_product("p1"), OLD)
        self.clock.now = 10
        self.assertEqual(service.get_product("p1"), NEW)

    def test_random_operations_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(150):
            ttl = rng.randint(1, 5)
            service = self.make(ttl_seconds=ttl)
            history = []  # every store and drop: (id, product or None, time)
            rows, expected_reads = {}, []
            for step in range(60):
                pid = rng.choice(["a", "b", "c"])
                action = rng.random()
                if action < 0.55:
                    self.cache.failing = {n for n in ("get", "set") if rng.random() < 0.1}
                    # Brute force: scan the whole history for the last event of this id.
                    copy = None
                    for who, product, when in history:
                        if who == pid:
                            copy = product if self.clock.now - when < ttl else None
                    if "get" in self.cache.failing or copy is None:
                        expected_reads.append(pid)
                        want = rows.get(pid)
                        if want is not None and "set" not in self.cache.failing:
                            history.append((pid, want, self.clock.now))
                    else:
                        want = copy
                    self.assertEqual(service.get_product(pid), want)
                    self.cache.failing = set()
                elif action < 0.65:
                    rows[pid] = Product(pid, f"v{step}")
                    service.update_product(rows[pid])
                    history.append((pid, None, self.clock.now))
                elif action < 0.72:
                    rows.pop(pid, None)
                    service.delete_product(pid)
                    history.append((pid, None, self.clock.now))
                elif action < 0.80:  # a writer that skips the service
                    rows[pid] = self.repo.rows[pid] = Product(pid, f"direct{step}")
                else:
                    self.clock.now += rng.randint(1, 3)
                self.assertEqual(self.repo.reads, expected_reads)


class ProductServiceTests(ServiceRules, unittest.TestCase):
    service_class = ProductService


class ConcurrentProductServiceTests(ServiceRules, unittest.TestCase):
    service_class = ConcurrentProductService

    def start(self, work):
        """Run work in a thread. The returned box gets its result or its error."""
        box = {}

        def run():
            try:
                box["result"] = work()
            except Exception as exc:
                box["error"] = exc

        box["thread"] = threading.Thread(target=run, daemon=True)
        box["thread"].start()
        return box

    def finish(self, *boxes):
        for box in boxes:
            box["thread"].join(WAIT)
            self.assertFalse(box["thread"].is_alive(), "a thread is stuck")

    def crowd(self, service, size):
        """Start `size` lookups of p1. Release the repository after all of them missed."""
        missed, release, entered = {}, threading.Event(), threading.Event()
        inner_get = self.repo.get

        def slow_get(product_id):
            entered.set()
            release.wait(WAIT)
            return inner_get(product_id)

        def after_get(key, value):
            missed[threading.get_ident()] = True  # counts each caller once
            return value

        self.repo.get, self.cache.after_get = slow_get, after_get
        boxes = [self.start(lambda: service.get_product("p1")) for _ in range(size)]
        self.assertTrue(entered.wait(WAIT))
        stop = time.monotonic() + WAIT
        while len(missed) < size and time.monotonic() < stop:
            time.sleep(0.002)
        self.assertEqual(len(missed), size)
        time.sleep(0.1)  # let the last ones reach their wait
        release.set()
        self.finish(*boxes)
        self.repo.get, self.cache.after_get = inner_get, None
        return boxes

    def test_bad_wait_timeout(self):
        for bad in (0, -1, float("inf"), float("nan"), 1e300, 10 ** 400):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.make(wait_timeout=bad)

    def test_many_misses_cause_one_read(self):
        service = self.make(OLD)
        boxes = self.crowd(service, 12)
        self.assertEqual([b.get("result") for b in boxes], [OLD] * 12)
        self.assertEqual(self.repo.reads, ["p1"])

    def test_many_misses_on_a_missing_product(self):
        service = self.make()
        boxes = self.crowd(service, 6)
        self.assertEqual([b["result"] for b in boxes], [None] * 6)
        self.assertEqual(self.repo.reads, ["p1"])

    def test_an_error_reaches_every_waiter_and_the_next_call_retries(self):
        service = self.make(OLD)
        self.repo.error = TimeoutError("slow")
        boxes = self.crowd(service, 6)
        self.assertTrue(all(isinstance(b.get("error"), TimeoutError) for b in boxes))
        self.assertEqual(len(self.repo.reads), 1)
        self.repo.error = None
        self.assertEqual(service.get_product("p1"), OLD)

    def test_a_whole_lookup_between_the_miss_and_the_load(self):
        service = self.make(OLD)
        state = {"armed": True}

        def after_get(key, value):
            if state["armed"]:
                state["armed"] = False
                self.assertEqual(service.get_product("p1"), OLD)  # another caller finishes first
            return value

        self.cache.after_get = after_get
        self.assertEqual(service.get_product("p1"), OLD)
        self.assertEqual(self.repo.reads, ["p1"])

    def test_products_do_not_block_each_other_and_waiting_is_bounded(self):
        other = Product("p2", "other")
        service = self.make(OLD, other, wait_timeout=0.05)
        entered, release = threading.Event(), threading.Event()

        def after_read(product_id):
            if product_id == "p1":
                entered.set()
                release.wait(WAIT)

        self.repo.after_read = after_read
        slow = self.start(lambda: service.get_product("p1"))
        self.assertTrue(entered.wait(WAIT))
        fast = self.start(lambda: service.get_product("p2"))
        fast["thread"].join(1.0)
        self.assertEqual(fast.get("result"), other)
        with self.assertRaises(ProductLoadTimeout):
            service.get_product("p1")
        release.set()
        self.finish(slow)
        self.assertEqual(slow["result"], OLD)

    def test_update_during_a_load_leaves_no_old_copy(self):
        service = self.make(OLD)

        def after_read(product_id):
            self.repo.after_read = None
            service.update_product(NEW)  # runs after the old row was read

        self.repo.after_read = after_read
        self.assertIn(service.get_product("p1"), (OLD, NEW))  # the two calls overlap
        self.assertNotIn("product:p1", self.cache.data)
        self.assertEqual(service.get_product("p1"), NEW)

    def test_lookup_after_an_update_does_not_join_an_older_load(self):
        service = self.make(OLD)
        entered, release = threading.Event(), threading.Event()

        def after_read(product_id):
            self.repo.after_read = None
            entered.set()
            release.wait(WAIT)

        self.repo.after_read = after_read
        slow = self.start(lambda: service.get_product("p1"))
        self.assertTrue(entered.wait(WAIT))
        service.update_product(NEW)
        fresh = self.start(lambda: service.get_product("p1"))
        fresh["thread"].join(1.0)
        self.assertEqual(fresh.get("result"), NEW)
        release.set()
        self.finish(slow, fresh)
        self.assertEqual(self.cache.data["product:p1"][0], NEW)

    def test_longest_allowed_wait_works(self):
        service = self.make(OLD, wait_timeout=threading.TIMEOUT_MAX)
        boxes = self.crowd(service, 3)
        self.assertEqual([b.get("result") for b in boxes], [OLD] * 3)

    def test_no_lookup_goes_back_in_time_under_load(self):
        # A writer raises the version. A lookup that starts after version v was
        # saved must return v or a later one.
        self.repo = FakeRepository(Product("p1", "0"))
        service = ConcurrentProductService(self.repo, InMemoryCache())
        self.repo.after_read = lambda product_id: time.sleep(0.0002)
        finished, stop, stale = [0], threading.Event(), []

        def read():
            while not stop.is_set():
                least = finished[0]
                seen = int(service.get_product("p1").name)
                if seen < least:
                    stale.append((seen, least))

        readers = [self.start(read) for _ in range(4)]
        for version in range(1, 300):
            service.update_product(Product("p1", str(version)))
            finished[0] = version
            time.sleep(0.0002)
        stop.set()
        self.finish(*readers)
        self.assertTrue(all("error" not in box for box in readers))
        self.assertEqual(stale, [])

    def test_an_older_load_does_not_unregister_a_newer_one(self):
        service = self.make(OLD)
        gates = [(threading.Event(), threading.Event()) for _ in range(2)]
        calls = iter(gates)

        def after_read(product_id):
            entered, release = next(calls)
            entered.set()
            release.wait(WAIT)

        self.repo.after_read = after_read
        first = self.start(lambda: service.get_product("p1"))
        self.assertTrue(gates[0][0].wait(WAIT))
        service.update_product(NEW)
        second = self.start(lambda: service.get_product("p1"))
        self.assertTrue(gates[1][0].wait(WAIT))
        gates[0][1].set()
        self.finish(first)
        third = self.start(lambda: service.get_product("p1"))
        time.sleep(0.05)
        gates[1][1].set()
        self.finish(second, third)
        self.assertEqual((second.get("result"), third.get("result")), (NEW, NEW))
        self.assertEqual(len(self.repo.reads), 2)

    def test_update_waits_for_a_store_that_has_begun(self):
        service = self.make(OLD)
        boxes = []

        def before_set(key):
            self.cache.before_set = None
            boxes.append(self.start(lambda: service.update_product(NEW)))
            time.sleep(0.1)  # give the update time to overtake a store that is not guarded

        self.cache.before_set = before_set
        service.get_product("p1")
        self.finish(*boxes)
        self.assertEqual(service.get_product("p1"), NEW)

    def test_two_updates_wait_for_a_store_that_has_begun(self):
        service = self.make(OLD)
        last, release, boxes = Product("p1", "last"), threading.Event(), []
        self.addCleanup(release.set)

        def before_set(key):
            self.cache.before_set = None
            for product in (NEW, last):
                boxes.append(self.start(lambda product=product: service.update_product(product)))
                time.sleep(0.1)  # let each update finish or reach its wait
            if not boxes[1]["thread"].is_alive():
                # The second update has returned too early, so hold the delete of the first one.
                self.cache.before_delete = lambda key: release.wait(WAIT)

        self.cache.before_set = before_set
        service.get_product("p1")
        self.finish(boxes[1])
        self.assertEqual(service.get_product("p1"), last)
        release.set()
        self.finish(boxes[0])

    def test_lookup_that_picks_up_the_old_copy_during_an_update(self):
        service = self.make(OLD)
        service.get_product("p1")
        holding, release = threading.Event(), threading.Event()
        boxes, looks = [], []

        def after_get(key, value):
            looks.append(value)
            if len(looks) == 1:
                return None  # a dropped reply looks like a miss
            if len(looks) == 2:  # the same lookup looks again and sees the old copy
                holding.set()
                release.wait(WAIT)
            return value

        def before_delete(key):
            self.cache.before_delete = None
            self.cache.after_get = after_get
            boxes.append(self.start(lambda: service.get_product("p1")))
            holding.wait(1.0)

        self.cache.before_delete = before_delete
        service.update_product(NEW)
        fresh = self.start(lambda: service.get_product("p1"))
        fresh["thread"].join(1.0)
        release.set()
        self.finish(fresh, *boxes)
        self.assertEqual(fresh.get("result"), NEW)


if __name__ == "__main__":
    unittest.main()
