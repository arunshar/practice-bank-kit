"""Tests for o012. The mock file systems live here, so a blank exercise can import."""
import random
import unittest
from unittest import mock

from solution import (
    MAX_FILE_SIZE,
    KVStore,
    KVStoreChunked,
    KVStoreCrashSafe,
    KVStoreLog,
    SizeLimitedLog,
    deserialize_int,
    deserialize_str,
    serialize_int,
    serialize_str,
)

# These calls run at import time, so the blank exercise keeps the four given helpers complete.
GIVEN_INT = deserialize_int(serialize_int(258))
GIVEN_STR = deserialize_str(serialize_str("né"))

SOURCE_PAIRS = {"name": "John:Doe", "city": "New,York", "key\nwith\nnewlines": "value=with=equals"}
TRICKY_PAIRS = {
    "key:with:colons": "value,with,commas",
    "key\nwith\nnewlines": "value=with=equals",
    "": "empty key",
    "empty value": "",
}
SOURCE_LARGE_PAIRS = {f"key_{i}_" + "x" * 80: f"value_{i}_" + "y" * 80 for i in range(15)}
PIECES = ["", "a", "b", ":", ",", "=", "\n", "\0", '"', "'", "\\", "3:", "#", "é", "漢", "\U0001f600",
          "\x00\x00\x00\x01", "\r\n", "e\u0301", " "]


class Interrupted(Exception):
    """The mock storage raises this to imitate a crash."""


class OneBlob:
    def __init__(self):
        self.data = b""

    def save_blob(self, data):
        if type(data) is not bytes:
            raise AssertionError("the file system takes bytes only")
        self.data = data

    def get_blob(self):
        return self.data


class ManyFiles:
    """Each save replaces one file completely or does nothing."""

    def __init__(self, files=None):
        self.files = dict(files or {})
        self.saves_left = None   # None means no limit
        self.fail_after_write = False

    def save_blob(self, filename, data):
        if type(data) is not bytes:
            raise AssertionError("the file system takes bytes only")
        if len(data) > MAX_FILE_SIZE:
            raise AssertionError(f"{filename} would hold {len(data)} bytes")
        if self.saves_left == 0:
            if self.fail_after_write:
                self.files[filename] = data
            raise Interrupted
        if self.saves_left is not None:
            self.saves_left -= 1
        self.files[filename] = data

    def get_blob(self, filename):
        if filename not in self.files:
            raise FileNotFoundError(filename)
        return self.files[filename]

    def list_files(self):
        return sorted(self.files)


class MemoryLog:
    def __init__(self, data=b""):
        self.data = data
        self.accept = None   # with a number, the next append writes that many bytes and fails

    def append(self, data):
        if type(data) is not bytes:
            raise AssertionError("the log takes bytes only")
        if self.accept is not None:
            self.data += data[:self.accept]
            self.accept = None
            raise Interrupted
        self.data += data

    def read(self):
        return self.data

    def truncate(self, size):
        if not 0 <= size <= len(self.data):
            raise AssertionError("bad truncate size")
        self.data = self.data[:size]


def fill(store, pairs):
    for key, value in pairs.items():
        store.put(key, value)
    return store


def random_text(rng, most=6):
    return "".join(rng.choice(PIECES) for _ in range(rng.randrange(most)))


class SnapshotChecks:
    """Checks that every snapshot store must pass."""

    def new_files(self):
        raise NotImplementedError

    def new_store(self, files):
        raise NotImplementedError

    def assert_holds(self, store, pairs):
        for key, value in pairs.items():
            self.assertEqual(store.get(key), value)

    def round_trip(self, pairs):
        files = self.new_files()
        fill(self.new_store(files), pairs).shutdown()
        restored = self.new_store(files)
        restored.restore()
        self.assert_holds(restored, pairs)
        return files

    def test_source_example(self):
        self.round_trip(SOURCE_PAIRS)

    def test_source_tricky_pairs(self):
        self.round_trip(TRICKY_PAIRS)

    def test_large_pairs_from_source(self):
        self.round_trip(SOURCE_LARGE_PAIRS)

    def test_every_special_character(self):
        self.round_trip({f"{a}|{b}": b + a for a in PIECES for b in PIECES})

    def test_content_that_looks_like_encoded_data(self):
        self.round_trip({"5:hello": "3:a:b", "\0\0\0\1": "\0\0\0\0", "1": "2:ab3:xyz"})

    def test_both_empty(self):
        self.round_trip({"": ""})

    def test_very_long_value(self):
        self.round_trip({"long": "é\n" * 60_000, "after": "x"})

    def test_missing_key_gives_none(self):
        store = self.new_store(self.new_files())
        self.assertIsNone(store.get("absent"))
        store.put("empty", "")
        self.assertEqual(store.get("empty"), "")

    def test_put_replaces(self):
        files = self.new_files()
        store = self.new_store(files)
        store.put("k", "old")
        store.put("k", "new")
        store.shutdown()
        restored = self.new_store(files)
        restored.restore()
        self.assertEqual(restored.get("k"), "new")

    def test_restore_before_any_save_gives_an_empty_store(self):
        store = self.new_store(self.new_files())
        store.put("unsaved", "x")
        store.restore()
        self.assertIsNone(store.get("unsaved"))

    def test_restore_drops_unsaved_pairs(self):
        files = self.new_files()
        store = self.new_store(files)
        store.put("saved", "1")
        store.shutdown()
        store.put("saved", "2")
        store.put("unsaved", "3")
        self.assertEqual(store.get("saved"), "2")  # the store still works after shutdown
        store.restore()
        self.assertEqual(store.get("saved"), "1")
        self.assertIsNone(store.get("unsaved"))

    def test_empty_store_replaces_an_older_save(self):
        files = self.round_trip(SOURCE_LARGE_PAIRS)
        self.new_store(files).shutdown()
        restored = self.new_store(files)
        restored.put("unsaved", "x")
        restored.restore()
        for key in [*SOURCE_LARGE_PAIRS, "unsaved"]:
            self.assertIsNone(restored.get(key))

    def test_bad_text_is_refused_at_once(self):
        files = self.new_files()
        store = self.new_store(files)
        store.put("good", "1")
        for bad in (None, 7, b"bytes", ["x"], "\ud800"):
            with self.assertRaises(ValueError):
                store.put(bad, "v")
            with self.assertRaises(ValueError):
                store.put("good", bad)
            with self.assertRaises(ValueError):
                store.get(bad)
        store.shutdown()  # the refused pairs left nothing behind
        restored = self.new_store(files)
        restored.restore()
        self.assertEqual(restored.get("good"), "1")

    def test_json_and_pickle_are_not_used(self):
        names = ("json.dumps", "json.dump", "json.loads", "json.load",
                 "pickle.dumps", "pickle.dump", "pickle.loads", "pickle.load")
        patches = [mock.patch(name, side_effect=AssertionError(name)) for name in names]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.round_trip(TRICKY_PAIRS)

    def test_random_sessions_against_a_dict(self):
        rng = random.Random(12)
        for _ in range(60):
            files = self.new_files()
            store, model, saved, seen = self.new_store(files), {}, {}, set()
            for _ in range(40):
                action = rng.random()
                if action < 0.7:
                    key = random_text(rng)
                    value = random_text(rng) * rng.choice((1, 1, 1, 200))
                    store.put(key, value)
                    model[key] = value
                    seen.add(key)
                elif action < 0.85:
                    store.shutdown()
                    saved = dict(model)
                else:
                    store = self.new_store(files)
                    store.restore()
                    model = dict(saved)
                for key in seen:
                    self.assertEqual(store.get(key), model.get(key))


class TestKVStore(SnapshotChecks, unittest.TestCase):
    def new_files(self):
        return OneBlob()

    def new_store(self, files):
        return KVStore(files)

    def test_given_helpers(self):
        self.assertEqual((GIVEN_INT, GIVEN_STR), (258, "né"))
        self.assertEqual(serialize_int(2**32 - 1), b"\xff" * 4)
        for bad in (-1, 2**32):
            with self.assertRaises(ValueError):
                serialize_int(bad)
        for bad in (b"", b"\0" * 3, b"\0" * 5):
            with self.assertRaises(ValueError):
                deserialize_int(bad)

    def test_pair_cut_short_is_an_error_and_memory_survives(self):
        files = OneBlob()
        fill(KVStore(files), {"kéy": "välue"}).shutdown()
        whole = files.data
        store = fill(KVStore(files), {"in memory": "yes"})
        for size in range(1, len(whole)):
            files.data = whole[:size]
            with self.assertRaises(ValueError):
                store.restore()
            self.assertEqual(store.get("in memory"), "yes")

    def test_repeated_key_in_the_blob_is_an_error(self):
        files = OneBlob()
        fill(KVStore(files), {"k": "v"}).shutdown()
        files.data += files.data
        with self.assertRaises(ValueError):
            KVStore(files).restore()


class TestChunked(SnapshotChecks, unittest.TestCase):
    def new_files(self):
        return ManyFiles()

    def new_store(self, files):
        return KVStoreChunked(files)

    def test_source_data_needs_several_files(self):
        files = self.round_trip(SOURCE_LARGE_PAIRS)
        self.assertGreaterEqual(len(files.list_files()), 3)

    def test_every_size_around_the_limit(self):
        # The sizes cover more than one full file, so some save ends exactly on a boundary
        # for any encoding with a fixed overhead.
        for size in range(900, 900 + MAX_FILE_SIZE + 200):
            value = "v" * (size - 1) + "$"
            self.round_trip({"k": value})

    def test_more_than_ten_files_keep_their_order(self):
        self.round_trip({f"k{i}": f"{i:04d}" * 200 for i in range(40)})

    def test_smaller_save_after_a_larger_one(self):
        files = self.round_trip(SOURCE_LARGE_PAIRS)
        fill(self.new_store(files), {"small": "1"}).shutdown()
        restored = self.new_store(files)
        restored.restore()
        self.assertEqual(restored.get("small"), "1")
        for key in SOURCE_LARGE_PAIRS:
            self.assertIsNone(restored.get(key))

    def test_missing_file_is_an_error(self):
        whole = self.round_trip(SOURCE_LARGE_PAIRS).files
        largest = [name for name in whole if len(whole[name]) == MAX_FILE_SIZE]
        self.assertTrue(largest)
        for name in largest:
            store = self.new_store(ManyFiles({n: d for n, d in whole.items() if n != name}))
            store.put("in memory", "yes")
            with self.assertRaises(ValueError):
                store.restore()
            self.assertEqual(store.get("in memory"), "yes")


class TestCrashSafe(TestChunked):
    def new_store(self, files):
        return KVStoreCrashSafe(files)

    def saves_needed(self, files, pairs):
        trial = ManyFiles(files.files)
        trial.saves_left = 10_000
        fill(self.new_store(trial), pairs).shutdown()
        return 10_000 - trial.saves_left

    def test_stop_before_or_after_every_write(self):
        old = {"version": "old", "a": "1" * 3000, "only old": "x"}
        new = {"version": "new", "a": "2" * 5000}
        for rounds in (1, 2, 3):  # start from each position of any rotation between files
            files = ManyFiles()
            for _ in range(rounds):
                fill(self.new_store(files), old).shutdown()
            writes = self.saves_needed(files, new)
            self.assertGreater(writes, 4)
            for stop in range(writes):
                for lands in (False, True):
                    broken = ManyFiles(files.files)
                    broken.saves_left, broken.fail_after_write = stop, lands
                    with self.assertRaises(Interrupted):
                        fill(self.new_store(broken), new).shutdown()
                    broken.saves_left = None
                    store = self.new_store(broken)
                    store.restore()
                    finished = lands and stop == writes - 1
                    self.assert_holds(store, new if finished else old)
                    self.assertEqual(store.get("only old"), None if finished else "x")
                    # A later save still works.
                    fill(self.new_store(broken), new).shutdown()
                    store.restore()
                    self.assert_holds(store, new)

    def test_first_save_interrupted_gives_an_empty_store(self):
        files = ManyFiles()
        files.saves_left = 1
        with self.assertRaises(Interrupted):
            fill(self.new_store(files), SOURCE_LARGE_PAIRS).shutdown()
        store = self.new_store(files)
        store.restore()
        self.assertTrue(all(store.get(key) is None for key in SOURCE_LARGE_PAIRS))

    def test_changed_byte_never_gives_wrong_data(self):
        first = {"a": "1" * 1500}
        second = {"a": "2" * 1500, "b": "3"}
        files = ManyFiles()
        fill(self.new_store(files), first).shutdown()
        fill(self.new_store(files), second).shutdown()
        errors = 0
        for name, data in files.files.items():
            for i in range(0, len(data), 1 if len(data) < 200 else 37):
                changed = data[:i] + bytes([data[i] ^ 1]) + data[i + 1:]
                store = self.new_store(ManyFiles({**files.files, name: changed}))
                try:
                    store.restore()
                except ValueError:
                    errors += 1
                else:
                    self.assert_holds(store, second)
        self.assertGreater(errors, 40)

    def test_number_of_files_stays_bounded(self):
        files = ManyFiles()
        for i in range(30):
            fill(self.new_store(files), {"a": str(i) * 2000}).shutdown()
        self.assertLessEqual(len(files.list_files()), 12)


class TestLog(unittest.TestCase):
    def test_source_pairs_survive_without_shutdown(self):
        log = MemoryLog()
        fill(KVStoreLog(log), {**SOURCE_PAIRS, **TRICKY_PAIRS})
        rebuilt = KVStoreLog(log)
        for key, value in {**SOURCE_PAIRS, **TRICKY_PAIRS}.items():
            self.assertEqual(rebuilt.get(key), value)

    def test_empty_log(self):
        store = KVStoreLog(MemoryLog())
        self.assertIsNone(store.get("x"))
        self.assertFalse(store.delete("x"))

    def test_delete_is_recovered(self):
        log = MemoryLog()
        store = fill(KVStoreLog(log), {"a": "1", "b": "", "": "3"})
        self.assertTrue(store.delete("a"))
        self.assertFalse(store.delete("a"))
        self.assertTrue(store.delete("b"))  # an empty value is still present
        self.assertTrue(store.delete(""))
        store.put("b", "4")
        for current in (store, KVStoreLog(log)):
            self.assertEqual([current.get(k) for k in ("a", "b", "")], [None, "4", None])

    def test_log_cut_at_every_byte(self):
        log = MemoryLog()
        store, model = KVStoreLog(log), {}
        states = [(0, {})]
        for key, value in [("a", "1"), ("é", "\n" * 40), ("a", ""), ("", "z"), ("b", "2")]:
            store.put(key, value)
            model[key] = value
            states.append((len(log.data), dict(model)))
        store.delete("a")
        del model["a"]
        states.append((len(log.data), dict(model)))
        whole = log.data
        for size in range(len(whole) + 1):
            expected = [pairs for end, pairs in states if end <= size][-1]
            cut = MemoryLog(whole[:size])
            rebuilt = KVStoreLog(cut)
            rebuilt.restore()  # a second recovery changes nothing
            for key in ("a", "é", "", "b"):
                self.assertEqual(rebuilt.get(key), expected.get(key))
            rebuilt.put("later", "ok")  # the unfinished tail must not hide this record
            again = KVStoreLog(cut)
            self.assertEqual(again.get("later"), "ok")
            self.assertEqual(again.get("a"), expected.get("a"))

    def test_changed_byte_is_an_error(self):
        log = MemoryLog()
        store = fill(KVStoreLog(log), {"a": "1", "key": "value", "z": ""})
        store.delete("a")
        for i in range(len(log.data)):
            for flip in (1, 128, 255):
                data = log.data[:i] + bytes([log.data[i] ^ flip]) + log.data[i + 1:]
                with self.assertRaises(ValueError):
                    KVStoreLog(MemoryLog(data))

    def test_failed_append_changes_nothing_and_the_store_goes_on(self):
        probe = MemoryLog()
        KVStoreLog(probe).put("k", "new")
        for accepted in range(len(probe.data) + 1):
            log = MemoryLog()
            store = fill(KVStoreLog(log), {"k": "old"})
            log.accept = accepted
            with self.assertRaises(Interrupted):
                store.put("k", "new")
            self.assertEqual(store.get("k"), "old")
            store.put("other", "1")
            rebuilt = KVStoreLog(log)
            self.assertEqual((rebuilt.get("k"), rebuilt.get("other")), ("old", "1"))

    def test_bad_text_is_refused(self):
        log = MemoryLog()
        store = KVStoreLog(log)
        for bad in (None, 1, b"x", "\udfff"):
            for call in (lambda: store.put(bad, "v"), lambda: store.put("k", bad),
                         lambda: store.get(bad), lambda: store.delete(bad)):
                with self.assertRaises(ValueError):
                    call()
        self.assertEqual(log.data, b"")

    def test_random_sessions_against_a_dict(self):
        rng = random.Random(7)
        for _ in range(80):
            log, model = MemoryLog(), {}
            store = KVStoreLog(log)
            for _ in range(40):
                key, value = random_text(rng, 3), random_text(rng)
                action = rng.random()
                if action < 0.6:
                    store.put(key, value)
                    model[key] = value
                elif action < 0.8:
                    self.assertEqual(store.delete(key), key in model)
                    model.pop(key, None)
                else:
                    store = KVStoreLog(log)
                self.assertEqual(store.get(key), model.get(key))
            store = KVStoreLog(log)
            for key, value in model.items():
                self.assertEqual(store.get(key), value)


class TestSizeLimitedLog(unittest.TestCase):
    def test_random_calls_against_bytes(self):
        rng = random.Random(3)
        sizes = (0, 1, 5, 500, MAX_FILE_SIZE - 1, MAX_FILE_SIZE, MAX_FILE_SIZE + 1, 3000)
        for _ in range(60):
            files, model = ManyFiles(), b""
            log = SizeLimitedLog(files)
            for _ in range(25):
                action = rng.random()
                if action < 0.5:
                    data = rng.randbytes(rng.choice(sizes))
                    log.append(data)
                    model += data
                elif action < 0.8:
                    limit = len(model)
                    size = rng.choice((0, limit, limit // 2, limit // MAX_FILE_SIZE * MAX_FILE_SIZE))
                    log.truncate(size)
                    model = model[:size]
                else:
                    log = SizeLimitedLog(files)
                self.assertEqual(log.read(), model)
                self.assertEqual(SizeLimitedLog(files).read(), model)

    def test_truncate_bounds(self):
        log = SizeLimitedLog(ManyFiles())
        log.append(b"abc")
        for bad in (-1, 4):
            with self.assertRaises(ValueError):
                log.truncate(bad)
        self.assertEqual(log.read(), b"abc")

    def test_store_with_records_longer_than_a_file(self):
        files = ManyFiles()
        store = fill(KVStoreLog(SizeLimitedLog(files)), SOURCE_LARGE_PAIRS)
        store.put("long", "漢" * 2000)
        store.delete("key_3_" + "x" * 80)
        rebuilt = KVStoreLog(SizeLimitedLog(files))
        self.assertEqual(rebuilt.get("long"), "漢" * 2000)
        for i, (key, value) in enumerate(SOURCE_LARGE_PAIRS.items()):
            self.assertEqual(rebuilt.get(key), None if i == 3 else value)

    def test_interrupted_put_and_interrupted_repair(self):
        base = ManyFiles()
        fill(KVStoreLog(SizeLimitedLog(base)), {"k": "old", "pad": "p" * 700})
        new = "n" * 4000
        outcomes = set()
        for stop in range(5):
            for lands in (False, True):
                for same_object in (False, True):
                    files = ManyFiles(base.files)
                    store = KVStoreLog(SizeLimitedLog(files))
                    files.saves_left, files.fail_after_write = stop, lands
                    try:
                        store.put("k", new)
                    except Interrupted:
                        pass
                    if same_object:
                        # The cleanup is interrupted once more, and then the store reads again.
                        files.saves_left = 1
                        try:
                            store.put("x", "1")
                        except Interrupted:
                            pass
                        files.saves_left = None
                        store.restore()
                    else:
                        files.saves_left = None
                        store = KVStoreLog(SizeLimitedLog(files))
                    self.assertIn(store.get("k"), ("old", new))
                    outcomes.add(store.get("k"))
                    store.put("later", "ok")
                    rebuilt = KVStoreLog(SizeLimitedLog(files))
                    self.assertEqual(rebuilt.get("k"), store.get("k"))
                    self.assertEqual((rebuilt.get("later"), rebuilt.get("pad")), ("ok", "p" * 700))
        self.assertEqual(outcomes, {"old", new})

    def test_failed_append_then_restore_then_put(self):
        # The write lands, but the caller sees an error. A restore must accept the record.
        files = ManyFiles()
        store = KVStoreLog(SizeLimitedLog(files))
        files.saves_left, files.fail_after_write = 0, True
        with self.assertRaises(Interrupted):
            store.put("k", "new")
        files.saves_left = None
        store.restore()
        store.put("later", "ok")
        rebuilt = KVStoreLog(SizeLimitedLog(files))
        self.assertEqual((rebuilt.get("k"), rebuilt.get("later")), ("new", "ok"))


    def test_put_that_fails_before_a_new_file_exists(self):
        # With 0 or 1024 saved bytes, the next record starts in a file that does not exist.
        for full in (False, True):
            for lands in (False, True):
                with self.subTest(full=full, lands=lands):
                    files = ManyFiles()
                    store = KVStoreLog(SizeLimitedLog(files))
                    if full:
                        store.put("k", "")
                        overhead = len(files.files["log_0"])
                        files = ManyFiles()
                        store = KVStoreLog(SizeLimitedLog(files))
                        store.put("k", "v" * (MAX_FILE_SIZE - overhead))
                        self.assertEqual(len(files.files["log_0"]), MAX_FILE_SIZE)
                    files.saves_left, files.fail_after_write = 0, lands
                    with self.assertRaises(Interrupted):
                        store.put("a", "1")
                    self.assertIsNone(store.get("a"))
                    files.saves_left = None
                    store.put("b", "2")
                    for each in (store, KVStoreLog(SizeLimitedLog(files))):
                        self.assertIsNone(each.get("a"))
                        self.assertEqual(each.get("b"), "2")
                        self.assertEqual(each.get("k") is not None, full)

    def test_every_failure_point_with_the_same_object(self):
        rng = random.Random(29)
        for _ in range(300):
            files, model = ManyFiles(), {}
            store = KVStoreLog(SizeLimitedLog(files))
            for _ in range(12):
                key, value = rng.choice("abc"), "v" * rng.choice((0, 1, 500, 1000, 1005, 1006, 2500))
                files.saves_left = rng.choice((None, None, 0, 1, 2))
                files.fail_after_write = rng.random() < 0.5
                try:
                    store.put(key, value)
                    model[key] = value
                except Interrupted:
                    pass
                for name in "abc":
                    self.assertEqual(store.get(name), model.get(name))
            files.saves_left = None
            store.put("z", "end")
            model["z"] = "end"
            rebuilt = KVStoreLog(SizeLimitedLog(files))
            for name in "abcz":
                self.assertEqual(rebuilt.get(name), model.get(name))


if __name__ == "__main__":
    unittest.main()
