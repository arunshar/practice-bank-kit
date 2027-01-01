"""Run: python3 -m unittest test_upload_handler"""
import random
import threading
import time
import unittest
from unittest import mock

from upload_handler import MAX_BYTES, MAX_IMAGES, UploadHandler, UploadRejected, image_type

JPEG = b"\xff\xd8\xff"
PNG = b"\x89PNG\r\n\x1a\n"


def files(n, head=JPEG):
    return [(f"{i}.jpg", head + str(i).encode()) for i in range(n)]


class Memory:
    """A store that keeps bytes in a dict, counts calls and can fail for chosen images."""

    def __init__(self, fail=(), delay=None):
        self.data, self.calls, self.fail, self.delay = {}, [], set(fail), delay
        self.lock = threading.Lock()

    def __call__(self, image_id, data):
        if self.delay:
            time.sleep(self.delay())
        with self.lock:
            self.calls.append(image_id)
            if image_id in self.fail:
                raise OSError("storage_unavailable")
            self.data[image_id] = data


class UploadHandlerTest(unittest.TestCase):
    def test_source_example_two_stored_one_failed(self):
        store = Memory(fail={"s1-i2"})
        h = UploadHandler(store)
        sid, ids = h.submit("ana", "k1", files(3))
        self.assertEqual((sid, ids), ("s1", ["s1-i1", "s1-i2", "s1-i3"]))
        self.assertTrue(h.wait(sid, 2))
        self.assertEqual(h.state(sid), {"images": {"s1-i1": "STORED", "s1-i2": "FAILED", "s1-i3": "STORED"},
                                        "stored": 2, "failed": 1, "complete": True})
        self.assertEqual(store.data, {"s1-i1": JPEG + b"0", "s1-i3": JPEG + b"2"})

    def test_late_client_gets_the_final_state(self):
        h = UploadHandler(Memory())
        sid, _ = h.submit("ana", "k", files(2))
        self.assertTrue(h.wait(sid, 2))
        got = []
        h.connect(sid, got.append)
        self.assertEqual([e["type"] for e in got], ["SNAPSHOT"])
        self.assertTrue(got[0]["complete"])
        self.assertEqual((got[0]["stored"], got[0]["failed"]), (2, 0))

    def test_images_are_stored_at_the_same_time(self):
        meet = threading.Barrier(4, timeout=2)
        h = UploadHandler(lambda image_id, data: meet.wait(), threads_per_batch=4)
        sid, _ = h.submit("ana", "k", files(4))
        self.assertTrue(h.wait(sid, 3))
        self.assertEqual(h.state(sid)["stored"], 4)   # A serial handler would break the barrier.

    def test_thread_limit_holds(self):
        lock, now, peak = threading.Lock(), 0, 0

        def store(image_id, data):
            nonlocal now, peak
            with lock:
                now += 1
                peak = max(peak, now)
            time.sleep(0.005)
            with lock:
                now -= 1

        h = UploadHandler(store, threads_per_batch=3)
        sid, _ = h.submit("ana", "k", files(MAX_IMAGES))
        self.assertTrue(h.wait(sid, 3))
        self.assertEqual(h.state(sid)["stored"], MAX_IMAGES)
        self.assertEqual(peak, 3)

    def test_submit_does_not_wait_for_storage(self):
        gate = threading.Event()
        h = UploadHandler(lambda image_id, data: gate.wait(2))
        sid, _ = h.submit("ana", "k", files(1))
        self.assertFalse(h.state(sid)["complete"])
        self.assertFalse(h.wait(sid, 0))
        gate.set()
        self.assertTrue(h.wait(sid, 2))

    def test_same_key_stores_once(self):
        store = Memory()
        h = UploadHandler(store)
        first = h.submit("ana", "k", files(3))
        self.assertEqual(h.submit("ana", "k", files(3)), first)
        self.assertTrue(h.wait(first[0], 2))
        self.assertEqual(h.submit("ana", "k", files(3)), first)
        self.assertEqual(len(store.calls), 3)
        with self.assertRaises(UploadRejected):
            h.submit("ana", "k", files(2))
        self.assertNotEqual(h.submit("ben", "k", files(3))[0], first[0])   # Keys belong to one user.

    def test_retry_touches_only_a_failed_image(self):
        store = Memory(fail={"s1-i2"})
        h = UploadHandler(store)
        sid, _ = h.submit("ana", "k", files(3))
        self.assertTrue(h.wait(sid, 2))
        got = []
        h.connect(sid, got.append)
        self.assertFalse(h.retry(sid, "s1-i1"))
        store.fail.clear()
        self.assertTrue(h.retry(sid, "s1-i2"))
        self.assertTrue(h.wait(sid, 2))
        self.assertFalse(h.retry(sid, "s1-i2"))
        self.assertEqual(sorted(store.calls), ["s1-i1", "s1-i2", "s1-i2", "s1-i3"])
        self.assertEqual([e.get("status", e["type"]) for e in got],
                         ["SNAPSHOT", "PENDING", "STORING", "STORED", "COMPLETE"])
        self.assertEqual((got[-1]["stored"], got[-1]["failed"]), (3, 0))
        self.assertEqual(store.data["s1-i2"], JPEG + b"1")   # The retry stored the real bytes.
        versions = [e["version"] for e in got]                # Only COMPLETE shares a number.
        self.assertEqual(versions, [versions[0] + k for k in (0, 1, 2, 3, 3)])

    def test_rejected_batches_store_nothing(self):
        store = Memory()
        h = UploadHandler(store)
        bad = [[], files(MAX_IMAGES + 1), [("a.jpg", b"")], [("a.jpg", JPEG + bytes(MAX_BYTES))],
               files(1) + [("fake.jpg", b"<html>")]]
        for batch in bad:
            with self.subTest(size=len(batch)), self.assertRaises(UploadRejected):
                h.submit("ana", "k", batch)
        self.assertEqual(store.calls, [])
        sid, _ = h.submit("ana", "k", [("max.jpg", JPEG + bytes(MAX_BYTES - 3))])   # Exactly the limit.
        self.assertTrue(h.wait(sid, 2))
        with self.assertRaises(ValueError):
            UploadHandler(store, threads_per_batch=0)

    def test_image_type_reads_the_bytes(self):
        self.assertEqual([image_type(JPEG + b"x"), image_type(PNG), image_type(b"GIF89a"), image_type(b"")],
                         ["jpeg", "png", None, None])

    def test_broken_client_does_not_stop_storage(self):
        def send(event):
            raise ConnectionError("gone")

        h = UploadHandler(Memory(delay=lambda: 0.005))
        sid, _ = h.submit("ana", "k", files(4))
        h.connect(sid, send)
        self.assertTrue(h.wait(sid, 2))
        self.assertEqual(h.state(sid)["stored"], 4)

    def test_failed_event_names_the_error(self):
        def store(image_id, data):
            raise TimeoutError if image_id == "s1-i1" else OSError("disk_full")

        gate = threading.Event()
        h = UploadHandler(lambda image_id, data: gate.wait(2) and store(image_id, data))
        sid, _ = h.submit("ana", "k", files(2))
        got = []
        h.connect(sid, got.append)
        gate.set()
        self.assertTrue(h.wait(sid, 2))
        errors = {e["image_id"]: e["error"] for e in got if e.get("status") == "FAILED"}
        self.assertEqual(errors, {"s1-i1": "TimeoutError", "s1-i2": "disk_full"})
        self.assertTrue(all("error" not in e for e in got if e.get("status") != "FAILED"))

    def test_no_thread_available(self):
        store = Memory()
        h = UploadHandler(store)
        with mock.patch.object(threading.Thread, "start", side_effect=RuntimeError("limit")):
            sid, _ = h.submit("ana", "k", files(2))
        self.assertTrue(h.wait(sid, 0))
        self.assertEqual((h.state(sid)["failed"], store.calls), (2, []))
        self.assertTrue(h.retry(sid, "s1-i2"))
        self.assertTrue(h.wait(sid, 2))
        self.assertEqual(h.state(sid)["images"], {"s1-i1": "FAILED", "s1-i2": "STORED"})

    def test_random_schedules_keep_the_event_rules(self):
        rng = random.Random(7)
        for round_no in range(60):
            n = rng.randint(1, 8)
            fail = {f"s1-i{i}" for i in range(1, n + 1) if rng.random() < 0.3}
            waits = [rng.random() * 0.002 for _ in range(64)]
            store = Memory(fail, delay=lambda w=waits: w[threading.get_ident() % 64])
            h = UploadHandler(store, threads_per_batch=rng.randint(1, 4))
            sid, ids = h.submit("ana", "k", files(n))
            got = []
            time.sleep(rng.random() * 0.003)
            h.connect(sid, got.append)
            self.assertTrue(h.wait(sid, 2))
            with self.subTest(round=round_no):
                self.assertEqual(got[0]["type"], "SNAPSHOT")
                self.assertEqual([e["version"] for e in got], sorted(e["version"] for e in got))
                rank = {"PENDING": 0, "STORING": 1, "STORED": 2, "FAILED": 2}
                seen = dict(got[0]["images"])
                for e in got[1:]:
                    if e["type"] == "IMAGE":     # A status never moves backward for the client.
                        self.assertEqual(rank[e["status"]], rank[seen[e["image_id"]]] + 1)
                        seen[e["image_id"]] = e["status"]
                want = {i: "FAILED" if i in fail else "STORED" for i in ids}
                self.assertEqual(seen, want)
                ends = [e for e in got if e["type"] == "COMPLETE"]
                self.assertEqual(len(ends), 0 if got[0]["complete"] else 1)
                if ends:
                    self.assertIs(got[-1], ends[0])
                    self.assertEqual((ends[0]["stored"], ends[0]["failed"]), (n - len(fail), len(fail)))
                self.assertEqual(sorted(store.calls), sorted(ids))


if __name__ == "__main__":
    unittest.main()
