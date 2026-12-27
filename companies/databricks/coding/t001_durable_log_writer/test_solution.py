"""Tests for t001. They treat the record layout as the candidate's own choice."""
import errno
import itertools
import os
import random
import signal
import tempfile
import threading
import time
import unittest

from solution import (
    MAX_PAYLOAD_BYTES,
    CorruptLogError,
    DataWriter,
    RotatingDataWriter,
    WriterClosedError,
    WriterFailedError,
    encode_record,
    recover_directory,
    recover_file,
    scan_records,
)

WAIT = 5.0  # a broken writer must fail a test and not hang it


def read_bytes(path):
    with open(path, "rb") as stream:
        return stream.read()


def write_bytes(path, data):
    with open(path, "wb") as stream:
        stream.write(data)


def no_sync(fd):
    """A free stand-in for the slow device call."""


class Call:
    """Runs one function on its own daemon thread and keeps its outcome."""

    def __init__(self, function, *args):
        self.error = None
        self.function, self.args = function, args
        self.thread = threading.Thread(target=self.body, daemon=True)
        self.thread.start()

    def body(self):
        try:
            self.function(*self.args)
        except BaseException as error:
            self.error = error

    def finished(self, timeout=WAIT):
        self.thread.join(timeout)
        return not self.thread.is_alive()


class Disk:
    """A sync function that records how many bytes of the file are durable.

    The size is read before the simulated device time starts, because bytes that arrive
    during a sync are not covered by that sync."""

    def __init__(self, seconds=0.0):
        self.seconds = seconds
        self.durable = 0
        self.sizes = []

    def __call__(self, fd):
        size = os.fstat(fd).st_size
        time.sleep(self.seconds)
        self.sizes.append(size - self.durable)
        self.durable = size


class Gate:
    """A sync function that stops until the test opens it."""

    def __init__(self):
        self.entered = threading.Event()
        self.opened = threading.Event()
        self.calls = 0

    def __call__(self, fd):
        self.calls += 1
        self.entered.set()
        if not self.opened.wait(WAIT):
            raise OSError("the test never opened the gate")


class TempCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(self.folder, "events.log")

    def finish(self, calls):
        for call in calls:
            self.assertTrue(call.finished(), "a call is still blocked")
        for call in calls:
            if call.error is not None:
                raise call.error


class RecordFormatTest(unittest.TestCase):
    def test_round_trip(self):
        payloads = [b"a", b"", b"\x00" * 10, bytes(range(256)), b"x" * MAX_PAYLOAD_BYTES, b"a"]
        data = b"".join(encode_record(p) for p in payloads)
        self.assertEqual(scan_records(data), (payloads, len(data)))

    def test_empty_file(self):
        self.assertEqual(scan_records(b""), ([], 0))

    def test_every_cut_keeps_exactly_the_whole_records(self):
        payloads = [b"first", b"", b"third record"]
        records = [encode_record(p) for p in payloads]
        ends = list(itertools.accumulate(map(len, records)))
        data = b"".join(records)
        for cut in range(len(data) + 1):
            whole = sum(end <= cut for end in ends)
            expected = (payloads[:whole], ends[whole - 1] if whole else 0)
            self.assertEqual(scan_records(data[:cut]), expected, cut)

    def test_every_changed_byte_is_noticed(self):
        payloads = [b"first", b"second", b"third"]
        records = [encode_record(p) for p in payloads]
        ends = list(itertools.accumulate(map(len, records)))
        data = b"".join(records)
        for position in range(len(data)):
            damaged = bytearray(data)
            damaged[position] ^= 0x01
            whole = sum(end <= position for end in ends)
            self.assertEqual(scan_records(bytes(damaged))[0], payloads[:whole], position)

    def test_zero_filled_tail_holds_no_records(self):
        good = encode_record(b"good")
        for zeros in (1, 4, 8, 12, 16, 4096):
            self.assertEqual(scan_records(good + bytes(zeros)), ([b"good"], len(good)), zeros)

    def test_tail_of_ones_holds_no_records(self):
        good = encode_record(b"good")
        self.assertEqual(scan_records(good + b"\xff" * 4096), ([b"good"], len(good)))

    def test_random_tails_match_a_simple_model(self):
        rng = random.Random(1)
        for _ in range(400):
            payloads = [rng.randbytes(rng.choice([0, 1, 7, 60])) for _ in range(rng.randrange(8))]
            records = [encode_record(p) for p in payloads]
            data = b"".join(records)
            cut = rng.randint(0, len(data))
            # Model: take whole records from the front while they still fit in the cut.
            expected, used = [], 0
            for payload, record in zip(payloads, records):
                if used + len(record) > cut:
                    break
                expected.append(payload)
                used += len(record)
            # Random junk has a chance of about one in four billion to look valid. The seed is
            # fixed. A complete cut plus junk must also stop at the junk.
            tail = rng.randbytes(rng.randrange(1, 40)) if cut == used else b""
            self.assertEqual(scan_records(data[:cut] + tail), (expected, used))


class RecoverFileTest(TempCase):
    def test_cuts_the_torn_tail(self):
        good = encode_record(b"one") + encode_record(b"two")
        write_bytes(self.path, good + encode_record(b"three")[:-1])
        self.assertEqual(recover_file(self.path), [b"one", b"two"])
        self.assertEqual(read_bytes(self.path), good)
        self.assertEqual(recover_file(self.path), [b"one", b"two"])

    def test_clean_file_is_unchanged(self):
        good = encode_record(b"one")
        write_bytes(self.path, good)
        self.assertEqual(recover_file(self.path), [b"one"])
        self.assertEqual(read_bytes(self.path), good)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            recover_file(self.path)


class SourceExampleTest(TempCase):
    VALID = [("d1", "d2", "d3", "d4"), ("d1", "d3", "d4", "d2"), ("d3", "d1", "d2", "d4")]
    INVALID = ("d2", "d1", "d3", "d4")

    def test_the_valid_files_can_be_produced(self):
        for number, order in enumerate(self.VALID):
            path = f"{self.path}.{number}"
            with DataWriter(path, sync=no_sync) as writer:
                for name in order:  # one call at a time forces this arrival order
                    self.finish([Call(writer.push, name.encode())])
            self.assertEqual(recover_file(path), [name.encode() for name in order])

    def test_threads_never_produce_an_invalid_file(self):
        def send(writer, start, names):
            start.wait(WAIT)
            for name in names:
                writer.push(name.encode())

        for number in range(40):
            path = f"{self.path}.{number}"
            start = threading.Event()
            with DataWriter(path, sync=no_sync) as writer:
                calls = [Call(send, writer, start, ("d1", "d2")),
                         Call(send, writer, start, ("d3", "d4"))]
                start.set()
                self.finish(calls)
            order = tuple(p.decode() for p in recover_file(path))
            self.assertEqual(sorted(order), ["d1", "d2", "d3", "d4"])
            self.assertNotEqual(order, self.INVALID)
            self.assertLess(order.index("d1"), order.index("d2"))
            self.assertLess(order.index("d3"), order.index("d4"))


class DurabilityTest(TempCase):
    def test_push_waits_for_the_sync(self):
        gate = Gate()
        writer = DataWriter(self.path, sync=gate)
        call = Call(writer.push, b"event")
        self.assertTrue(gate.entered.wait(WAIT))
        self.assertEqual(read_bytes(self.path), encode_record(b"event"))  # written, not synced
        self.assertFalse(call.finished(0.1), "push returned before the sync ended")
        gate.opened.set()
        self.finish([call])
        writer.close()

    def test_a_record_that_arrives_during_a_sync_needs_the_next_sync(self):
        gate = Gate()
        writer = DataWriter(self.path, sync=gate)
        first = Call(writer.push, b"first")
        self.assertTrue(gate.entered.wait(WAIT))
        second = Call(writer.push, b"second")
        time.sleep(0.05)
        gate.opened.set()
        self.finish([first, second])
        writer.close()
        self.assertEqual(gate.calls, 2)
        self.assertEqual(recover_file(self.path), [b"first", b"second"])

    def test_random_load_against_a_disk_model(self):
        rng = random.Random(7)
        for round_number in range(6):
            path = f"{self.path}.{round_number}"
            disk = Disk(seconds=0.001)
            plans = [[f"{t}:{i}:".encode() + rng.randbytes(rng.choice([0, 3, 200]))
                      for i in range(rng.randint(1, 12))] for t in range(rng.randint(1, 16))]
            writer = DataWriter(path, sync=disk, max_batch_records=rng.choice([1, 3, 1000]),
                                max_batch_bytes=rng.choice([1, 500, 10**6]),
                                linger_seconds=rng.choice([0, 0.001]))

            def send(plan):
                for payload in plan:
                    writer.push(payload)
                    # Power loss right now would leave at least the synced bytes.
                    survivors, _ = scan_records(read_bytes(path)[:disk.durable])
                    if payload not in survivors:
                        raise AssertionError("push returned before the record was durable")

            self.finish([Call(send, plan) for plan in plans])
            writer.close()
            stored = recover_file(path)
            self.assertEqual(sorted(stored), sorted(itertools.chain(*plans)))
            for number, plan in enumerate(plans):
                own = [p for p in stored if p.startswith(f"{number}:".encode())]
                self.assertEqual(own, plan)

    def test_default_sync_on_the_real_disk(self):
        with DataWriter(self.path) as writer:
            writer.push(b"real")
            self.assertEqual(scan_records(read_bytes(self.path))[0], [b"real"])

    @unittest.skipUnless(hasattr(os, "fork"), "needs fork")
    def test_killed_process_keeps_every_acknowledged_record(self):
        read_end, write_end = os.pipe()
        child = os.fork()
        if child == 0:  # the child writes until it is killed, and reports each finished push
            try:
                writer = DataWriter(self.path)

                def send(thread):
                    for i in range(100_000):
                        writer.push(b"%d %d" % (thread, i))
                        os.write(write_end, b"%d %d\n" % (thread, i))

                calls = [Call(send, thread) for thread in range(8)]
                for call in calls:
                    call.finished(8)
            finally:
                os._exit(1)
        os.close(write_end)
        with open(read_end, "rb") as pipe:
            lines = list(itertools.islice(pipe, 100))
            os.kill(child, signal.SIGKILL)
            os.waitpid(child, 0)
            lines += pipe.readlines()
        self.assertGreaterEqual(len(lines), 100)
        stored = recover_file(self.path)
        self.assertLessEqual({line.strip() for line in lines}, set(stored))
        for thread in range(8):
            own = [int(p.split()[1]) for p in stored if p.split()[0] == b"%d" % thread]
            self.assertEqual(own, list(range(len(own))))


class BatchTest(TempCase):
    def run_load(self, threads, pushes, payload=b"12345678", seconds=0.01, **options):
        disk = Disk(seconds)

        def send():
            for _ in range(pushes):
                writer.push(payload)

        with DataWriter(self.path, sync=disk, **options) as writer:
            self.finish([Call(send) for _ in range(threads)])
        self.assertEqual(recover_file(self.path), [payload] * (threads * pushes))
        size = len(encode_record(payload))
        self.assertTrue(all(n % size == 0 for n in disk.sizes))
        return [n // size for n in disk.sizes]

    def test_many_records_share_one_sync(self):
        batches = self.run_load(threads=50, pushes=4)
        self.assertLessEqual(len(batches), 50)  # one sync for each record would need 200

    def test_no_sync_without_records(self):
        self.assertNotIn(0, self.run_load(threads=5, pushes=3))

    def test_record_limit(self):
        self.assertEqual(max(self.run_load(threads=20, pushes=3, max_batch_records=3)), 3)

    def test_record_limit_of_one(self):
        self.assertEqual(self.run_load(threads=5, pushes=2, max_batch_records=1), [1] * 10)

    def test_byte_limit_allows_an_exact_fit(self):
        size = len(encode_record(b"12345678"))
        self.assertEqual(max(self.run_load(threads=20, pushes=3, max_batch_bytes=2 * size)), 2)

    def test_byte_limit_is_not_exceeded(self):
        size = len(encode_record(b"12345678"))
        limit = 3 * size - 1
        self.assertEqual(max(self.run_load(threads=20, pushes=3, max_batch_bytes=limit)), 2)

    def test_a_record_above_the_byte_limit_travels_alone(self):
        self.assertEqual(self.run_load(threads=4, pushes=2, max_batch_bytes=1), [1] * 8)

    def test_linger_collects_a_group(self):
        self.assertEqual(self.run_load(threads=6, pushes=1, linger_seconds=0.4), [6])

    def test_linger_ends_early_when_a_limit_is_reached(self):
        size = len(encode_record(b"12345678"))
        for options in ({"max_batch_records": 5}, {"max_batch_bytes": 5 * size}):
            with self.subTest(options):
                started = time.monotonic()
                batches = self.run_load(threads=5, pushes=1, linger_seconds=4, **options)
                self.assertLess(time.monotonic() - started, 2)
                self.assertEqual(batches, [5])
                os.remove(self.path)

    def test_every_lone_push_lingers(self):
        # Three earlier records must not count toward the byte limit of a later batch.
        size = len(encode_record(b"12345678"))
        started = time.monotonic()
        self.run_load(threads=1, pushes=6, seconds=0, linger_seconds=0.1,
                      max_batch_bytes=3 * size)
        self.assertGreater(time.monotonic() - started, 0.55)

    def test_records_are_written_in_arrival_order(self):
        gate = Gate()
        with DataWriter(self.path, sync=gate, max_batch_records=2) as writer:
            pushes = [Call(writer.push, b"0")]
            self.assertTrue(gate.entered.wait(WAIT))
            for i in range(1, 6):
                pushes.append(Call(writer.push, b"%d" % i))
                time.sleep(0.05)
            gate.opened.set()
            self.finish(pushes)
        self.assertEqual(recover_file(self.path), [b"%d" % i for i in range(6)])

    def test_a_small_record_does_not_overtake_a_large_one(self):
        gate = Gate()
        small, large = b"s", b"L" * 500
        limit = len(encode_record(large))  # the small record no longer fits next to the large one
        with DataWriter(self.path, sync=gate, max_batch_bytes=limit) as writer:
            pushes = [Call(writer.push, b"0")]
            self.assertTrue(gate.entered.wait(WAIT))
            for payload in (small, large, small, small, large):
                pushes.append(Call(writer.push, payload))
                time.sleep(0.05)
            gate.opened.set()
            self.finish(pushes)
        self.assertEqual(recover_file(self.path), [b"0", small, large, small, small, large])
        self.assertEqual(gate.calls, 5)  # 0 / s / L / s s / L

    def test_a_buffer_that_changes_after_the_call_started_is_not_reread(self):
        gate = Gate()
        with DataWriter(self.path, sync=gate) as writer:
            pushes = [Call(writer.push, b"0")]
            self.assertTrue(gate.entered.wait(WAIT))
            buffer = bytearray(b"before")
            pushes.append(Call(writer.push, buffer))
            time.sleep(0.1)
            buffer[:] = b"after!"
            gate.opened.set()
            self.finish(pushes)
        self.assertEqual(recover_file(self.path), [b"0", b"before"])

    def test_close_ends_the_linger(self):
        writer = DataWriter(self.path, sync=no_sync, linger_seconds=60)
        push = Call(writer.push, b"x")
        time.sleep(0.1)
        self.finish([Call(writer.close), push])
        self.assertEqual(recover_file(self.path), [b"x"])


class FailureTest(TempCase):
    def test_failed_sync_stops_the_writer_for_good(self):
        entered, opened, calls = threading.Event(), threading.Event(), []

        def bad_sync(fd):
            calls.append(fd)
            entered.set()
            opened.wait(WAIT)
            if len(calls) == 1:  # a second try would claim success
                raise OSError(errno.EIO, "device error")

        writer = DataWriter(self.path, sync=bad_sync)
        pushes = [Call(writer.push, b"in the batch")]
        self.assertTrue(entered.wait(WAIT))
        pushes += [Call(writer.push, b"queued") for _ in range(5)]
        time.sleep(0.1)
        opened.set()
        for push in pushes:
            self.assertTrue(push.finished(), "a caller was left waiting")
            self.assertIsInstance(push.error, WriterFailedError)
            self.assertIsInstance(push.error.__cause__, OSError)
        late = Call(writer.push, b"late")
        self.assertTrue(late.finished())
        self.assertIsInstance(late.error, WriterFailedError)
        self.assertEqual(len(calls), 1)
        self.finish([Call(writer.close)])
        with self.assertRaises(WriterFailedError):
            writer.push(b"after close")

    def test_half_written_batch_is_repaired_on_reopen(self):
        with DataWriter(self.path, sync=no_sync) as writer:
            writer.push(b"kept")
        attempts = []

        def full_disk(fd, data):
            attempts.append(len(data))
            if len(attempts) == 1:
                return os.write(fd, data[:5])
            raise OSError(errno.ENOSPC, "disk full")

        writer = DataWriter(self.path, sync=no_sync, write=full_disk)
        push = Call(writer.push, b"lost")
        self.assertTrue(push.finished())
        self.assertIsInstance(push.error, WriterFailedError)
        writer.close()
        self.assertEqual(len(read_bytes(self.path)), len(encode_record(b"kept")) + 5)
        with DataWriter(self.path, sync=no_sync) as writer:
            writer.push(b"new")
        self.assertEqual(recover_file(self.path), [b"kept", b"new"])

    def test_short_writes_are_continued(self):
        rng = random.Random(3)

        def short_write(fd, data):
            return os.write(fd, data[:rng.randint(1, 7)])

        payloads = [bytes([i]) * 30 for i in range(20)]
        with DataWriter(self.path, sync=no_sync, write=short_write) as writer:
            for payload in payloads:
                self.finish([Call(writer.push, payload)])
        self.assertEqual(recover_file(self.path), payloads)

    def test_a_blocked_next_segment_fails_the_push_and_does_not_hang(self):
        log = os.path.join(self.folder, "log")
        size = len(encode_record(b"p" * MAX_PAYLOAD_BYTES))
        writer = RotatingDataWriter(log, size, sync=no_sync)
        self.finish([Call(writer.push, b"p" * MAX_PAYLOAD_BYTES)])
        # Something else already owns the name of the next file.
        write_bytes(os.path.join(log, "segment-00000002.log"), b"foreign")
        for payload in (b"next", b"later"):
            push = Call(writer.push, payload)
            self.assertTrue(push.finished(), "a caller was left waiting")
            self.assertIsInstance(push.error, WriterFailedError)
        self.finish([Call(writer.close)])
        self.assertEqual(read_bytes(os.path.join(log, "segment-00000002.log")), b"foreign")

    def test_a_write_without_progress_is_an_error(self):
        writer = DataWriter(self.path, sync=no_sync, write=lambda fd, data: 0)
        push = Call(writer.push, b"x")
        self.assertTrue(push.finished())
        self.assertIsInstance(push.error, WriterFailedError)
        writer.close()


class LifecycleTest(TempCase):
    def test_close_finishes_the_accepted_records(self):
        gate = Gate()
        writer = DataWriter(self.path, sync=gate, max_batch_records=2)
        pushes = [Call(writer.push, b"0")]
        self.assertTrue(gate.entered.wait(WAIT))
        pushes += [Call(writer.push, b"%d" % i) for i in range(1, 6)]
        time.sleep(0.1)
        close = Call(writer.close)
        self.assertFalse(close.finished(0.1), "close returned with records in flight")
        late = Call(writer.push, b"late")
        self.assertTrue(late.finished())
        self.assertIsInstance(late.error, WriterClosedError)
        gate.opened.set()
        self.finish(pushes + [close])
        self.assertEqual(sorted(recover_file(self.path)), [b"%d" % i for i in range(6)])

    def test_close_twice_and_push_after_close(self):
        writer = DataWriter(self.path, sync=no_sync)
        writer.close()
        writer.close()
        with self.assertRaises(WriterClosedError):
            writer.push(b"x")

    def test_reopen_continues_the_file(self):
        for payload in (b"one", b"two"):
            with DataWriter(self.path, sync=no_sync) as writer:
                writer.push(payload)
        self.assertEqual(recover_file(self.path), [b"one", b"two"])

    def test_open_cuts_a_torn_tail_before_it_appends(self):
        torn_tails = (encode_record(b"torn")[:-2], bytes(64), b"\xff" * 9)
        for number, tail in enumerate(torn_tails):
            path = f"{self.path}.{number}"
            write_bytes(path, encode_record(b"old") + tail)
            with DataWriter(path, sync=no_sync) as writer:
                writer.push(b"new")
            self.assertEqual(recover_file(path), [b"old", b"new"])

    def test_payload_sizes_and_types(self):
        largest = b"x" * MAX_PAYLOAD_BYTES
        self.assertEqual(MAX_PAYLOAD_BYTES, 1024)
        with DataWriter(self.path, sync=no_sync) as writer:
            for payload in (b"", bytearray(b"array"), memoryview(b"view"), largest):
                writer.push(payload)
            with self.assertRaises(ValueError):
                writer.push(largest + b"x")
            for wrong in ("text", 5, None, [1, 2]):
                with self.assertRaises(TypeError):
                    writer.push(wrong)
        self.assertEqual(recover_file(self.path), [b"", b"array", b"view", largest])

    def test_bad_options(self):
        for options in ({"max_batch_records": 0}, {"max_batch_bytes": 0},
                        {"max_batch_records": -1}, {"linger_seconds": -0.1},
                        {"linger_seconds": float("nan")}, {"linger_seconds": float("inf")}):
            with self.subTest(options), self.assertRaises(ValueError):
                DataWriter(self.path, **options)


class RotationTest(TempCase):
    PAYLOAD = b"p" * MAX_PAYLOAD_BYTES

    def setUp(self):
        super().setUp()
        self.log = os.path.join(self.folder, "log")

    def files(self):
        return sorted(os.listdir(self.log))

    def segment(self, number):
        return os.path.join(self.log, f"segment-{number:08d}.log")

    def fill(self, count, limit, start=0):
        payloads = [b"%06d" % i + self.PAYLOAD[6:] for i in range(start, start + count)]
        with RotatingDataWriter(self.log, limit, sync=no_sync) as writer:
            for payload in payloads:
                writer.push(payload)
        return payloads

    def test_exact_fit_stays_in_one_file(self):
        size = len(encode_record(self.PAYLOAD))
        payloads = self.fill(5, 2 * size)
        self.assertEqual([os.path.getsize(self.segment(i)) for i in (1, 2, 3)],
                         [2 * size, 2 * size, size])
        self.assertEqual(self.files(), [f"segment-0000000{i}.log" for i in (1, 2, 3)])
        self.assertEqual(recover_directory(self.log), payloads)

    def test_one_byte_less_starts_a_new_file(self):
        size = len(encode_record(self.PAYLOAD))
        self.fill(3, 2 * size - 1)
        self.assertEqual(len(self.files()), 3)

    def test_smallest_limit(self):
        size = len(encode_record(self.PAYLOAD))
        self.fill(2, size)
        self.assertEqual(len(self.files()), 2)
        with self.assertRaises(ValueError):
            RotatingDataWriter(self.log, size - 1)

    def test_reopen_continues_the_newest_file(self):
        size = len(encode_record(self.PAYLOAD))
        payloads = self.fill(3, 2 * size)
        payloads += self.fill(2, 2 * size, start=3)
        self.assertEqual(len(self.files()), 3)
        self.assertEqual(recover_directory(self.log), payloads)

    def test_threads_with_batches(self):
        limit = 3000

        def send(thread):
            for i in range(25):
                writer.push(b"%d %d " % (thread, i) + b"." * (400 + i))

        with RotatingDataWriter(self.log, limit, sync=Disk(0.001)) as writer:
            self.finish([Call(send, thread) for thread in range(12)])
        self.assertGreater(len(self.files()), 1)
        for name in self.files():
            self.assertLessEqual(os.path.getsize(os.path.join(self.log, name)), limit)
        stored = [p.split()[:2] for p in recover_directory(self.log)]
        self.assertEqual(len(stored), 12 * 25)
        for thread in range(12):
            own = [int(i) for t, i in stored if int(t) == thread]
            self.assertEqual(own, list(range(25)))

    def test_only_the_newest_file_may_be_torn(self):
        size = len(encode_record(self.PAYLOAD))
        payloads = self.fill(3, size)
        os.truncate(self.segment(3), size - 1)
        self.assertEqual(recover_directory(self.log), payloads[:2])
        os.truncate(self.segment(2), size - 1)
        with self.assertRaises(CorruptLogError):
            recover_directory(self.log)
        self.assertEqual(os.path.getsize(self.segment(2)), size - 1)  # evidence is kept

    def test_missing_file_in_the_middle(self):
        self.fill(3, len(encode_record(self.PAYLOAD)))
        os.remove(self.segment(2))
        with self.assertRaises(CorruptLogError):
            recover_directory(self.log)

    def test_oldest_files_may_be_deleted_and_other_files_are_ignored(self):
        payloads = self.fill(3, len(encode_record(self.PAYLOAD)))
        os.remove(self.segment(1))
        write_bytes(os.path.join(self.log, "notes.txt"), b"hello")
        self.assertEqual(recover_directory(self.log), payloads[1:])

    def test_empty_folder(self):
        os.mkdir(self.log)
        self.assertEqual(recover_directory(self.log), [])


if __name__ == "__main__":
    unittest.main()
