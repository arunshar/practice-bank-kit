import random
import sys
import threading
import time
import unittest
from unittest import mock

from solution import (
    BoundedBlockingQueue,
    ClosableBlockingQueue,
    FairBlockingQueue,
    QueueClosed,
)

LIMIT = 5.0  # A call that should finish gets this long before we fail.
PAUSE = 0.05  # A call that should block must still be blocked after this long.


class Call:
    """Run one function in a daemon thread and keep its result or its error."""

    def __init__(self, function, *args, **kwargs):
        self.result = None
        self.error = None

        def body():
            try:
                self.result = function(*args, **kwargs)
            except BaseException as error:  # Reported by finish().
                self.error = error

        self.thread = threading.Thread(target=body, daemon=True)
        self.thread.start()

    def blocked(self):
        self.thread.join(PAUSE)
        return self.thread.is_alive()

    def finish(self):
        self.thread.join(LIMIT)
        if self.thread.is_alive():
            raise AssertionError("a call is stuck")
        if self.error is not None:
            raise self.error
        return self.result


def all_blocked(calls):
    time.sleep(PAUSE)
    return all(call.thread.is_alive() for call in calls)


def wait_until(predicate):
    end = time.monotonic() + LIMIT
    while not predicate():
        if time.monotonic() > end:
            raise AssertionError("the expected state was not reached")
        time.sleep(0.0002)


class JumpyCondition(threading.Condition):
    """A condition variable whose untimed waits often return for no reason."""

    def wait(self, timeout=None):
        return super().wait(0.001 if timeout is None else min(timeout, 0.001))


class LateCondition(threading.Condition):
    """A condition variable whose timed waits return only after the time limit."""

    def wait(self, timeout=None):
        signaled = super().wait(LIMIT)
        time.sleep((timeout or 0) + 0.005)
        return signaled


class QueueContract:
    """Tests that every queue class must pass."""

    queue_class = None

    def test_bad_capacity(self):
        for capacity in (0, -1, 1.5, "2", None, True):
            with self.subTest(capacity=capacity), self.assertRaises(ValueError):
                self.queue_class(capacity)

    def test_order_in_one_thread(self):
        queue = self.queue_class(3)
        for value in (4, 1, 7):
            Call(queue.enqueue, value).finish()
        self.assertEqual([Call(queue.dequeue).finish() for _ in range(3)], [4, 1, 7])

    def test_size_counts_the_stored_values(self):
        queue = self.queue_class(2)
        self.assertEqual(queue.size(), 0)
        Call(queue.enqueue, None).finish()
        self.assertEqual(queue.size(), 1)
        Call(queue.enqueue, 5).finish()
        self.assertEqual(queue.size(), 2)
        late = Call(queue.enqueue, 6)
        self.assertTrue(late.blocked())
        self.assertEqual(Call(queue.size).finish(), 2)  # 6 is not stored yet.
        self.assertIsNone(Call(queue.dequeue).finish())
        late.finish()
        self.assertEqual(queue.size(), 2)
        self.assertEqual([Call(queue.dequeue).finish() for _ in range(2)], [5, 6])
        self.assertEqual(queue.size(), 0)
        waiting = Call(queue.dequeue)
        self.assertTrue(waiting.blocked())
        self.assertEqual(Call(queue.size).finish(), 0)
        Call(queue.enqueue, 7).finish()
        self.assertEqual(waiting.finish(), 7)
        self.assertEqual(queue.size(), 0)

    def test_one_producer_and_one_consumer_keep_the_order(self):
        for capacity, count in ((1, 500), (2, 3000), (10_000, 20_000)):
            with self.subTest(capacity=capacity):
                queue = self.queue_class(capacity)
                taker = Call(lambda: [queue.dequeue() for _ in range(count)])
                Call(lambda: [queue.enqueue(v) for v in range(count)]).finish()
                self.assertEqual(taker.finish(), list(range(count)))
                self.assertEqual(queue.size(), 0)

    def test_question_examples(self):
        queue = self.queue_class(2)  # Example 1
        Call(queue.enqueue, 4).finish()
        Call(queue.enqueue, 1).finish()
        self.assertEqual(queue.size(), 2)
        self.assertEqual([Call(queue.dequeue).finish() for _ in range(2)], [4, 1])
        self.assertEqual(queue.size(), 0)

        Call(queue.enqueue, 4).finish()  # Example 2
        Call(queue.enqueue, 1).finish()
        third = Call(queue.enqueue, 7)
        self.assertTrue(third.blocked())
        self.assertEqual(queue.size(), 2)
        self.assertEqual(Call(queue.dequeue).finish(), 4)
        third.finish()
        self.assertEqual([Call(queue.dequeue).finish() for _ in range(2)], [1, 7])

        early = Call(queue.dequeue)  # Example 3
        self.assertTrue(early.blocked())
        Call(queue.enqueue, 9).finish()
        self.assertEqual(early.finish(), 9)

    def test_falsy_and_duplicate_values(self):
        queue = self.queue_class(4)
        for value in (0, None, 0, -(2**31)):
            Call(queue.enqueue, value).finish()
        self.assertEqual(
            [Call(queue.dequeue).finish() for _ in range(4)], [0, None, 0, -(2**31)]
        )

    def test_enqueue_blocks_exactly_at_capacity(self):
        for capacity in (1, 2, 5):
            with self.subTest(capacity=capacity):
                queue = self.queue_class(capacity)
                for value in range(capacity):
                    Call(queue.enqueue, value).finish()
                late = Call(queue.enqueue, capacity)
                self.assertTrue(late.blocked())
                self.assertEqual(Call(queue.dequeue).finish(), 0)
                late.finish()
                rest = [Call(queue.dequeue).finish() for _ in range(capacity)]
                self.assertEqual(rest, list(range(1, capacity + 1)))

    def test_dequeue_blocks_while_empty(self):
        queue = self.queue_class(2)
        early = Call(queue.dequeue)
        self.assertTrue(early.blocked())
        Call(queue.enqueue, 9).finish()
        self.assertEqual(early.finish(), 9)
        self.assertTrue(Call(queue.dequeue).blocked())

    def test_every_blocked_consumer_is_served(self):
        queue = self.queue_class(8)
        consumers = [Call(queue.dequeue) for _ in range(8)]
        self.assertTrue(all_blocked(consumers))
        for value in range(8):
            Call(queue.enqueue, value).finish()
        self.assertEqual(sorted(call.finish() for call in consumers), list(range(8)))

    def test_every_blocked_producer_is_served(self):
        queue = self.queue_class(1)
        Call(queue.enqueue, 0).finish()
        producers = [Call(queue.enqueue, value) for value in range(1, 7)]
        self.assertTrue(all_blocked(producers))
        seen = [Call(queue.dequeue).finish() for _ in range(7)]
        for call in producers:
            call.finish()
        self.assertEqual(seen[0], 0)
        self.assertEqual(sorted(seen), list(range(7)))

    def test_burst_serves_every_waiter(self):
        """One thread does all the work before any woken thread can run.

        A signal sent only when the queue stops being empty, or stops being full,
        is a known bug. It leaves waiters asleep in this schedule.
        """
        old_interval = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, old_interval)
        queue = self.queue_class(8)
        consumers = [Call(queue.dequeue) for _ in range(8)]
        self.assertTrue(all_blocked(consumers))
        sys.setswitchinterval(1.0)
        Call(lambda: [queue.enqueue(value) for value in range(8)]).finish()
        sys.setswitchinterval(old_interval)
        self.assertEqual(sorted(call.finish() for call in consumers), list(range(8)))

        for value in range(8):
            Call(queue.enqueue, value).finish()
        producers = [Call(queue.enqueue, value) for value in range(8, 16)]
        self.assertTrue(all_blocked(producers))
        sys.setswitchinterval(1.0)
        first = Call(lambda: [queue.dequeue() for _ in range(8)]).finish()
        sys.setswitchinterval(old_interval)
        self.assertEqual(first, list(range(8)))
        for call in producers:
            call.finish()
        rest = [Call(queue.dequeue).finish() for _ in range(8)]
        self.assertEqual(sorted(rest), list(range(8, 16)))

    def stress(self, capacity, producers, consumers, each):
        """Many threads at once. Check loss, duplication and order."""
        queue = self.queue_class(capacity)
        total = producers * each
        shares = [total // consumers] * consumers
        shares[0] += total % consumers

        def produce(name):
            for number in range(each):
                queue.enqueue((name, number))

        def consume(count):
            return [queue.dequeue() for _ in range(count)]

        calls = [Call(consume, share) for share in shares]
        makers = [Call(produce, name) for name in range(producers)]
        sizes = [queue.size()]
        end = time.monotonic() + LIMIT
        while any(call.thread.is_alive() for call in makers):
            sizes.append(queue.size())
            if time.monotonic() > end:
                break  # finish() reports the stuck call below.
            time.sleep(0.0002)
        for call in makers:
            call.finish()
        outputs = [call.finish() for call in calls]
        self.assertEqual(
            sorted(value for output in outputs for value in output),
            [(name, number) for name in range(producers) for number in range(each)],
        )
        self.assertGreaterEqual(min(sizes), 0)
        self.assertLessEqual(max(sizes), capacity)
        self.assertEqual(queue.size(), 0)
        # One consumer must see the values of one producer in their enqueue order.
        for output in outputs:
            for name in range(producers):
                numbers = [number for maker, number in output if maker == name]
                self.assertEqual(numbers, sorted(numbers))

    def test_many_producers_and_consumers(self):
        for shape in ((1, 4, 4, 200), (2, 6, 3, 150), (3, 2, 7, 300), (50, 5, 5, 200)):
            with self.subTest(shape=shape):
                self.stress(*shape)

    def test_wake_ups_without_a_reason(self):
        # Has an effect only on a class that uses threading.Condition.
        # Patch only the constructor, because Thread.start() needs the real class.
        with mock.patch("threading.Condition", JumpyCondition):
            queue = self.queue_class(1)
        early = Call(queue.dequeue)
        self.assertTrue(early.blocked())
        Call(queue.enqueue, 1).finish()
        self.assertEqual(early.finish(), 1)
        Call(queue.enqueue, 2).finish()
        late = Call(queue.enqueue, 3)
        self.assertTrue(late.blocked())
        self.assertEqual(Call(queue.dequeue).finish(), 2)
        late.finish()
        self.assertEqual(Call(queue.dequeue).finish(), 3)

    def test_random_calls_against_a_list(self):
        rng = random.Random(17)

        def scenario():
            for _ in range(60):
                capacity = rng.randint(1, 5)
                queue, model = self.queue_class(capacity), []
                for _ in range(80):
                    if not model or (len(model) < capacity and rng.random() < 0.5):
                        value = rng.randint(-(2**31), 2**31 - 1)
                        queue.enqueue(value)
                        model.append(value)
                    else:
                        self.assertEqual(queue.dequeue(), model.pop(0))
                    self.assertEqual(queue.size(), len(model))

        Call(scenario).finish()


class BoundedBlockingQueueTest(QueueContract, unittest.TestCase):
    queue_class = BoundedBlockingQueue


class ClosableBlockingQueueTest(QueueContract, unittest.TestCase):
    queue_class = ClosableBlockingQueue

    def test_zero_timeout_makes_one_attempt(self):
        queue = ClosableBlockingQueue(1)
        with self.assertRaises(TimeoutError):
            Call(queue.dequeue, timeout=0).finish()
        Call(queue.enqueue, 5, timeout=0).finish()
        with self.assertRaises(TimeoutError):
            Call(queue.enqueue, 6, timeout=0).finish()
        self.assertEqual(Call(queue.dequeue, timeout=0).finish(), 5)

    def test_timeout_waits_and_leaves_the_queue_unchanged(self):
        queue = ClosableBlockingQueue(1)
        start = time.monotonic()
        with self.assertRaises(TimeoutError):
            Call(queue.dequeue, timeout=0.05).finish()
        self.assertGreaterEqual(time.monotonic() - start, 0.05)
        Call(queue.enqueue, 1).finish()
        with self.assertRaises(TimeoutError):
            Call(queue.enqueue, 2, timeout=0.05).finish()
        self.assertEqual(Call(queue.dequeue).finish(), 1)
        with self.assertRaises(TimeoutError):
            Call(queue.dequeue, timeout=0).finish()

    def test_value_arrives_before_the_limit(self):
        queue = ClosableBlockingQueue(1)
        early = Call(queue.dequeue, timeout=LIMIT)
        self.assertTrue(early.blocked())
        Call(queue.enqueue, 3).finish()
        self.assertEqual(early.finish(), 3)

    def test_wake_ups_do_not_extend_or_cut_the_limit(self):
        with mock.patch("threading.Condition", JumpyCondition):
            queue = ClosableBlockingQueue(1)
        start = time.monotonic()
        with self.assertRaises(TimeoutError):
            Call(queue.dequeue, timeout=0.08).finish()
        self.assertGreaterEqual(time.monotonic() - start, 0.08)

    def test_expired_waiters_do_not_swallow_a_signal(self):
        queue = ClosableBlockingQueue(1)
        hasty = [Call(queue.dequeue, timeout=0.01) for _ in range(5)]
        patient = Call(queue.dequeue)
        for call in hasty:
            with self.assertRaises(TimeoutError):
                call.finish()
        self.assertTrue(patient.blocked())
        Call(queue.enqueue, 4).finish()
        self.assertEqual(patient.finish(), 4)

    def test_expired_producers_do_not_swallow_a_signal(self):
        queue = ClosableBlockingQueue(1)
        Call(queue.enqueue, 0).finish()
        hasty = [Call(queue.enqueue, value, timeout=0.01) for value in range(1, 6)]
        patient = Call(queue.enqueue, 9)
        for call in hasty:
            with self.assertRaises(TimeoutError):
                call.finish()
        self.assertTrue(patient.blocked())
        self.assertEqual(Call(queue.dequeue).finish(), 0)
        patient.finish()
        self.assertEqual(Call(queue.dequeue).finish(), 9)
        self.assertEqual(queue.size(), 0)

    def test_call_that_wakes_after_its_limit_still_looks_at_the_queue(self):
        with mock.patch("threading.Condition", LateCondition):
            queue = ClosableBlockingQueue(1)
        consumer = Call(queue.dequeue, timeout=0.02)
        self.assertTrue(consumer.blocked())
        Call(queue.enqueue, 4).finish()
        self.assertEqual(consumer.finish(), 4)
        Call(queue.enqueue, 5).finish()
        producer = Call(queue.enqueue, 6, timeout=0.02)
        self.assertTrue(producer.blocked())
        self.assertEqual(Call(queue.dequeue).finish(), 5)
        producer.finish()
        self.assertEqual(Call(queue.dequeue).finish(), 6)

    def test_bad_timeout(self):
        queue = ClosableBlockingQueue(1)
        for timeout in (-1, -0.001, float("nan")):
            with self.subTest(timeout=timeout):
                with self.assertRaises(ValueError):
                    Call(queue.enqueue, 1, timeout=timeout).finish()
                with self.assertRaises(ValueError):
                    Call(queue.dequeue, timeout=timeout).finish()

    def test_infinite_timeout(self):
        queue = ClosableBlockingQueue(1)
        early = Call(queue.dequeue, timeout=float("inf"))
        self.assertTrue(early.blocked())
        Call(queue.enqueue, 8).finish()
        self.assertEqual(early.finish(), 8)

    def test_close_drains_then_refuses(self):
        queue = ClosableBlockingQueue(3)
        Call(queue.enqueue, 1).finish()
        Call(queue.enqueue, 2).finish()
        Call(queue.close).finish()
        Call(queue.close).finish()
        with self.assertRaises(QueueClosed):
            Call(queue.enqueue, 3).finish()
        self.assertEqual([Call(queue.dequeue).finish() for _ in range(2)], [1, 2])
        with self.assertRaises(QueueClosed):
            Call(queue.dequeue).finish()
        with self.assertRaises(QueueClosed):  # Closed wins over a time limit.
            Call(queue.dequeue, timeout=0).finish()

    def test_close_wins_over_time_limit_for_a_full_queue(self):
        queue = ClosableBlockingQueue(1)
        Call(queue.enqueue, 1).finish()
        Call(queue.close).finish()
        with self.assertRaises(QueueClosed):
            Call(queue.enqueue, 2, timeout=0).finish()

    def test_close_releases_every_blocked_consumer(self):
        queue = ClosableBlockingQueue(1)
        consumers = [Call(queue.dequeue) for _ in range(5)]
        self.assertTrue(all_blocked(consumers))
        Call(queue.close).finish()
        for call in consumers:
            with self.assertRaises(QueueClosed):
                call.finish()

    def test_close_releases_every_blocked_producer(self):
        queue = ClosableBlockingQueue(1)
        Call(queue.enqueue, 0).finish()
        producers = [Call(queue.enqueue, value) for value in range(1, 6)]
        self.assertTrue(all_blocked(producers))
        Call(queue.close).finish()
        for call in producers:
            with self.assertRaises(QueueClosed):
                call.finish()
        self.assertEqual(Call(queue.dequeue).finish(), 0)
        with self.assertRaises(QueueClosed):  # No refused value slipped in.
            Call(queue.dequeue).finish()


def brute_force_fair(capacity, operations):
    """Replay the calls slowly and return {call index: result} when done.

    After every new call, rescan all pending calls from the oldest and let the
    first one that can proceed do so, until nothing can proceed.
    """
    items, pending, done = [], [], {}
    for index, (kind, value) in enumerate(operations):
        pending.append((index, kind, value))
        progress = True
        while progress:
            progress = False
            for entry in pending:
                position, what, number = entry
                if what == "enqueue" and len(items) < capacity:
                    items.append(number)
                    done[position] = None
                elif what == "dequeue" and items:
                    done[position] = items.pop(0)
                else:
                    continue
                pending.remove(entry)
                progress = True
                break
    return done


class FairBlockingQueueTest(QueueContract, unittest.TestCase):
    queue_class = FairBlockingQueue

    def test_consumers_are_served_in_order(self):
        queue = FairBlockingQueue(2)
        consumers = []
        for count in range(1, 7):
            consumers.append(Call(queue.dequeue))
            wait_until(lambda: queue.waiting() == (0, count))
        for value in range(6):
            queue.enqueue(value)
        self.assertEqual([call.finish() for call in consumers], list(range(6)))
        self.assertEqual(queue.waiting(), (0, 0))

    def test_producers_are_served_in_order(self):
        queue = FairBlockingQueue(1)
        queue.enqueue(0)
        producers = []
        for value in range(1, 7):
            producers.append(Call(queue.enqueue, value))
            wait_until(lambda: queue.waiting() == (value, 0))
        for value in range(7):
            self.assertEqual(queue.dequeue(), value)
            if value < 6:
                producers[value].finish()
            self.assertEqual(queue.waiting(), (max(0, 5 - value), 0))

    def test_random_schedules_against_brute_force(self):
        rng = random.Random(1717)
        for round_number in range(60):
            capacity = rng.randint(1, 3)
            bias = rng.choice((0.3, 0.5, 0.7))
            operations = [
                ("enqueue" if rng.random() < bias else "dequeue", number)
                for number in range(rng.randint(1, 25))
            ]
            queue = FairBlockingQueue(capacity)
            calls = []
            for end, (kind, value) in enumerate(operations, 1):
                calls.append(
                    Call(queue.enqueue, value)
                    if kind == "enqueue"
                    else Call(queue.dequeue)
                )
                # Let the call finish or block before the next one starts.
                expected = brute_force_fair(capacity, operations[:end])
                blocked = [
                    operations[index][0] for index in range(end) if index not in expected
                ]
                wanted = (blocked.count("enqueue"), blocked.count("dequeue"))
                for index in expected:
                    calls[index].finish()
                wait_until(lambda: queue.waiting() == wanted)
            with self.subTest(round=round_number):
                self.assertEqual(
                    {index: calls[index].finish() for index in expected}, expected
                )
                for index, call in enumerate(calls):
                    self.assertEqual(call.thread.is_alive(), index not in expected)


if __name__ == "__main__":
    unittest.main()
