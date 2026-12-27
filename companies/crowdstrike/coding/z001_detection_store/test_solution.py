import json
import random
import threading
import tracemalloc
import unittest

from solution import (BlockingDetectionStore, CancellableDetectionStore, Detection,
                      DetectionStore, run_operations)

TOP = 2**64 - 1


def det(uid, score, data=""):
    return Detection(uid, score, data)


def drain(store):
    out = []
    while (record := store.get_next()) is not None:
        out.append((record.unique_id, record.risk_score, record.data))
    return out


class Brute:
    """A plain list in put order. The first highest score wins."""

    def __init__(self):
        self.items = []

    def put(self, record):
        self.cancel(record.unique_id)
        self.items.append(record)

    def cancel(self, uid):
        before = len(self.items)
        self.items = [r for r in self.items if r.unique_id != uid]
        return len(self.items) != before

    def get_next(self):
        if not self.items:
            return None
        best = max(self.items, key=lambda r: r.risk_score)
        self.items.remove(best)
        return best


class BaseStoreTests(unittest.TestCase):
    def test_source_example_1(self):
        payload = ('{"operations":[{"op":"put","detection":{"unique_id":"a","risk_score":3,"data":"low"}},'
                   '{"op":"put","detection":{"unique_id":"b","risk_score":9,"data":"high"}},'
                   '{"op":"get"},{"op":"get"},{"op":"get"}]}')
        self.assertEqual(json.loads(run_operations(payload).strip()), [
            {"unique_id": "b", "risk_score": 9, "data": "high"},
            {"unique_id": "a", "risk_score": 3, "data": "low"}, None])

    def test_source_example_2(self):
        self.assertEqual(run_operations('{"operations":[{"op":"get"},{"op":"get"}]}'), "[null,null]")

    def test_no_operations_and_unknown_operation(self):
        self.assertEqual(run_operations('{"operations":[]}'), "[]")
        with self.assertRaises(ValueError):
            run_operations('{"operations":[{"op":"peek"}]}')

    def test_example_3_replacement_loses_its_place(self):
        store = DetectionStore()
        for record in (det("a", 5, "old"), det("b", 5, "x"), det("a", 5, "new")):
            store.put(record)
        self.assertEqual(store.waiting_count(), 2)
        self.assertEqual(drain(store), [("b", 5, "x"), ("a", 5, "new")])
        self.assertIsNone(store.get_next())

    def test_identical_replacement_is_a_new_insertion(self):
        store = DetectionStore()
        for uid in ("a", "b", "a"):
            store.put(det(uid, 1))
        self.assertEqual([r[0] for r in drain(store)], ["b", "a"])

    def test_equal_scores_keep_put_order_not_id_order(self):
        store = DetectionStore()
        for uid in ("z", "m", "a"):
            store.put(det(uid, 7))
        self.assertEqual([r[0] for r in drain(store)], ["z", "m", "a"])

    def test_replacement_can_lower_or_raise_a_score(self):
        store = DetectionStore()
        store.put(det("a", 10))
        store.put(det("b", 5))
        store.put(det("a", 1, "lowered"))
        self.assertEqual(drain(store), [("b", 5, ""), ("a", 1, "lowered")])
        store.put(det("a", 1))
        store.put(det("b", 2))
        store.put(det("a", 3, "raised"))
        self.assertEqual(drain(store), [("a", 3, "raised"), ("b", 2, "")])

    def test_id_can_be_reused_after_removal(self):
        store = DetectionStore()
        store.put(det("a", 4, "first"))
        self.assertEqual(store.get_next().data, "first")
        store.put(det("a", 2, "second"))
        self.assertEqual(drain(store), [("a", 2, "second")])

    def test_score_extremes_are_exact(self):
        store = DetectionStore()
        # A float cannot tell the two largest scores apart.
        store.put(det("zero", 0))
        store.put(det("below", TOP - 1))
        store.put(det("top", TOP))
        self.assertEqual([r[0] for r in drain(store)], ["top", "below", "zero"])

    def test_invalid_records_change_nothing(self):
        store = DetectionStore()
        store.put(det("a", 1, "keep"))
        bad = [det("", 1), det(5, 1), det("a", -1), det("a", TOP + 1), det("a", 1.0),
               det("a", True), det("a", "1"), det("a", 1, None)]
        for record in bad:
            with self.subTest(record=record), self.assertRaises(ValueError):
                store.put(record)
        self.assertEqual(store.waiting_count(), 1)
        self.assertEqual(drain(store), [("a", 1, "keep")])

    def test_record_cannot_be_changed(self):
        with self.assertRaises(AttributeError):
            det("a", 1).risk_score = 2

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(300):
            store, brute = DetectionStore(), Brute()
            ids = "abcdefghijklmnopqrst"[:rng.randint(1, 20)]
            for step in range(120):
                if rng.random() < 0.65:
                    record = det(rng.choice(ids), rng.choice([0, 1, 2, TOP - 1, TOP]), str(step))
                    store.put(record)
                    brute.put(record)
                else:
                    self.assertEqual(store.get_next(), brute.get_next())
                self.assertEqual(store.waiting_count(), len(brute.items))

    def test_large_input_is_fast(self):
        store = DetectionStore()
        for i in range(100_000):
            store.put(det(str(i), i % 1000))
        previous = 1000
        for _ in range(100_000):
            score = store.get_next().risk_score
            self.assertLessEqual(score, previous)
            previous = score
        self.assertIsNone(store.get_next())

    def test_memory_stays_small_under_repeated_replacement(self):
        store = DetectionStore()
        record = det("a", 3)
        tracemalloc.start()
        try:
            for _ in range(30_000):
                store.put(record)
            used, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(used, 500_000)
        self.assertEqual(drain(store), [("a", 3, "")])


class CancelTests(unittest.TestCase):
    def test_cancel(self):
        store = CancellableDetectionStore()
        self.assertFalse(store.cancel("a"))
        store.put(det("a", 9))
        store.put(det("b", 1))
        self.assertTrue(store.cancel("a"))
        self.assertFalse(store.cancel("a"))
        self.assertEqual(store.waiting_count(), 1)
        store.put(det("a", 0, "again"))
        self.assertEqual(drain(store), [("b", 1, ""), ("a", 0, "again")])
        self.assertFalse(store.cancel("b"))

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(300):
            store, brute = CancellableDetectionStore(), Brute()
            for step in range(120):
                uid, roll = str(rng.randrange(25)), rng.random()
                if roll < 0.55:
                    record = det(uid, rng.randrange(4), str(step))
                    store.put(record)
                    brute.put(record)
                elif roll < 0.85:
                    self.assertEqual(store.cancel(uid), brute.cancel(uid))
                else:
                    self.assertEqual(store.get_next(), brute.get_next())
                self.assertEqual(store.waiting_count(), len(brute.items))
            expected = []
            while (record := brute.get_next()) is not None:
                expected.append((record.unique_id, record.risk_score, record.data))
            self.assertEqual(drain(store), expected)

    def test_memory_stays_small_after_many_cancels(self):
        store = CancellableDetectionStore()
        tracemalloc.start()
        try:
            for i in range(30_000):
                store.put(det(str(i), 3))
                store.cancel(str(i))
            used, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(used, 500_000)


class BlockingTests(unittest.TestCase):
    def test_order_and_timeouts(self):
        store = BlockingDetectionStore()
        self.assertIsNone(store.get_next(timeout=0))
        self.assertIsNone(store.get_next(timeout=0.01))
        store.put(det("a", 1))
        store.put(det("b", 2))
        self.assertEqual(store.waiting_count(), 2)
        self.assertEqual(store.get_next().unique_id, "b")
        self.assertEqual(store.get_next(timeout=0).unique_id, "a")
        with self.assertRaises(ValueError):
            store.get_next(timeout=-1)
        with self.assertRaises(ValueError):
            store.put(det("", 1))

    def test_waiting_consumer_wakes_on_put(self):
        store, got = BlockingDetectionStore(), []
        consumer = threading.Thread(target=lambda: got.append(store.get_next(timeout=3)), daemon=True)
        consumer.start()
        consumer.join(0.05)
        self.assertTrue(consumer.is_alive(), "get_next must wait while the store is empty")
        store.put(det("a", 1))
        consumer.join(1)
        self.assertFalse(consumer.is_alive(), "put must wake a waiting consumer")
        self.assertEqual(got, [det("a", 1)])

    def test_many_producers_and_consumers(self):
        store, got = BlockingDetectionStore(), []

        def produce(base):
            for i in range(300):
                store.put(det(f"{base}-{i}", i % 5))

        def consume():
            for _ in range(300):
                record = store.get_next(timeout=2)
                if record is None:
                    return
                got.append(record)

        threads = [threading.Thread(target=consume, daemon=True) for _ in range(4)]
        threads += [threading.Thread(target=produce, args=(p,), daemon=True) for p in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(4)
        self.assertEqual(len(got), 1200)
        self.assertEqual(len({r.unique_id for r in got}), 1200)
        self.assertEqual(store.waiting_count(), 0)


class AdversarialTests(unittest.TestCase):
    def test_look_alike_ids_stay_separate(self):
        # A composed accent, a decomposed accent, a trailing space, a NUL and another case.
        ids = ["\u00e9", "e\u0301", "e", "E", "e ", "e\x00", "\u0665", "5"]
        store = DetectionStore()
        for uid in ids:
            store.put(det(uid, 1, uid))
        self.assertEqual(store.waiting_count(), len(ids))
        self.assertEqual([r[0] for r in drain(store)], ids)

    def test_harness_keeps_text_and_rejects_a_float_score(self):
        record = {"unique_id": "\u00fc", "risk_score": TOP, "data": "\u96ea \"q\""}
        payload = json.dumps({"operations": [{"op": "put", "detection": record}, {"op": "get"}]})
        self.assertEqual(json.loads(run_operations(payload)), [record])
        with self.assertRaises(ValueError):
            run_operations(payload.replace(str(TOP), "3.0"))

    def test_nan_and_infinite_timeouts(self):
        store = BlockingDetectionStore()
        store.put(det("a", 1))
        with self.assertRaises(ValueError):
            store.get_next(timeout=float("nan"))
        self.assertEqual(store.get_next(timeout=float("inf")), det("a", 1))
        got = []
        consumer = threading.Thread(target=lambda: got.append(store.get_next(timeout=float("inf"))),
                                    daemon=True)
        consumer.start()
        consumer.join(0.05)
        self.assertTrue(consumer.is_alive())
        store.put(det("b", 1))
        consumer.join(1)
        self.assertEqual(got, [det("b", 1)])


if __name__ == "__main__":
    unittest.main()
