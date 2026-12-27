import random
import threading
import time
import unittest
from concurrent.futures import CancelledError, wait

from solution import (
    EmbeddingService,
    ServiceClosedError,
    ServiceOverloadedError,
    plan_batches,
)

LONG = 30.0  # a wait that never expires inside a test
SOON = 5.0  # an upper bound on anything that should finish


def vector_of(tokens):
    return [float(sum(tokens)), float(len(tokens))]


class FakeModel:
    """Records each batch. Optionally blocks until the gate opens."""

    def __init__(self, gated=False):
        self.batches = []
        self.started = threading.Semaphore(0)
        self.gate = threading.Event()
        if not gated:
            self.gate.set()

    def __call__(self, batch):
        self.batches.append([list(tokens) for tokens in batch])
        self.started.release()
        if not self.gate.wait(SOON):
            raise TimeoutError("test gate never opened")
        return [vector_of(tokens) for tokens in batch]


def batch_cost(lengths, padded):
    return len(lengths) * max(lengths) if padded else sum(lengths)


def brute_force_plan(lengths, size, tokens, padded):
    """Try every split into consecutive groups. Prefer the fewest groups, then
    the longest earlier groups."""
    n = len(lengths)
    best = None
    for mask in range(1 << max(0, n - 1)):
        groups, current = [], [0]
        for i in range(1, n):
            if mask >> (i - 1) & 1:
                groups.append(current)
                current = []
            current.append(i)
        groups.append(current)
        if any(
            len(g) > size
            or (tokens is not None and batch_cost([lengths[i] for i in g], padded) > tokens)
            for g in groups
        ):
            continue
        key = (len(groups), [-len(g) for g in groups])
        if best is None or key < best[0]:
            best = (key, groups)
    return best[1]


class PlanBatchesTest(unittest.TestCase):
    def test_example_size_limit(self):
        self.assertEqual(plan_batches([1, 1, 1, 1, 1], 2), [[0, 1], [2, 3], [4]])

    def test_example_token_limit(self):
        self.assertEqual(plan_batches([3, 4, 2, 6, 1], 3, 8), [[0, 1], [2, 3], [4]])

    def test_example_padding(self):
        self.assertEqual(plan_batches([1, 1, 4, 4], 4, 8), [[0, 1, 2], [3]])
        self.assertEqual(plan_batches([1, 1, 4, 4], 4, 8, True), [[0, 1], [2, 3]])

    def test_exact_limit_is_allowed(self):
        self.assertEqual(plan_batches([4, 4], 5, 8), [[0, 1]])
        self.assertEqual(plan_batches([4, 5], 5, 8), [[0], [1]])
        self.assertEqual(plan_batches([8], 5, 8), [[0]])

    def test_empty(self):
        self.assertEqual(plan_batches([], 3, 8), [])

    def test_invalid(self):
        for args in (([1], 0), ([1], -1), ([1], True), ([1], 2, 0), ([0], 2),
                     ([-1], 2), ([9], 2, 8), ([1, 9], 2, 8, True)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                plan_batches(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(400):
            tokens = rng.choice([None, rng.randint(3, 12)])
            lengths = [rng.randint(1, min(tokens or 6, 6)) for _ in range(rng.randint(1, 8))]
            size, padded = rng.randint(1, 5), rng.random() < 0.5
            self.assertEqual(
                plan_batches(lengths, size, tokens, padded),
                brute_force_plan(lengths, size, tokens, padded),
                (lengths, size, tokens, padded),
            )


class ServiceTest(unittest.TestCase):
    def make(self, model, **settings):
        service = EmbeddingService(model, **settings)

        def clean_up():
            if isinstance(model, FakeModel):
                model.gate.set()
            service.shutdown(drain=False, timeout=SOON)

        self.addCleanup(clean_up)
        return service

    # ---- batching

    def test_example_full_batch_leaves_without_waiting(self):
        model = FakeModel()
        service = self.make(model, max_batch_size=3, max_wait_seconds=LONG)
        futures = [service.submit(t) for t in ([1, 2], [3], [4, 5, 6])]
        self.assertEqual(
            [f.result(SOON) for f in futures], [[3.0, 2.0], [3.0, 1.0], [15.0, 3.0]]
        )
        self.assertEqual(model.batches, [[[1, 2], [3], [4, 5, 6]]])

    def test_partial_batch_waits_for_company(self):
        model = FakeModel()
        service = self.make(model, max_batch_size=2, max_wait_seconds=LONG)
        first = service.submit([1])
        self.assertFalse(model.started.acquire(timeout=0.05))
        second = service.submit([2])
        self.assertEqual([first.result(SOON), second.result(SOON)], [[1.0, 1.0], [2.0, 1.0]])
        self.assertEqual(len(model.batches), 1)

    def test_batch_with_room_for_one_token_still_waits(self):
        model = FakeModel()
        service = self.make(model, max_batch_size=9, max_wait_seconds=LONG, max_batch_tokens=5)
        first = service.submit([1] * 4)
        self.assertFalse(model.started.acquire(timeout=0.05))
        service.submit([2])  # exactly full now
        self.assertEqual(first.result(SOON), [4.0, 4.0])
        self.assertEqual(model.batches, [[[1] * 4, [2]]])

    def test_partial_batch_leaves_after_wait(self):
        service = self.make(FakeModel(), max_batch_size=100, max_wait_seconds=0.02)
        self.assertEqual(service.embed([7], timeout=SOON), [7.0, 1.0])

    def test_zero_wait(self):
        service = self.make(FakeModel(), max_wait_seconds=0)
        self.assertEqual(service.embed([7], timeout=SOON), [7.0, 1.0])

    def test_later_arrivals_do_not_extend_the_wait(self):
        service = self.make(FakeModel(), max_batch_size=10_000, max_wait_seconds=0.2)
        start = time.monotonic()
        first = service.submit([1])
        while not first.done() and time.monotonic() - start < 3:
            service.submit([2])
            time.sleep(0.02)
        self.assertLess(time.monotonic() - start, 1.5)

    def test_exact_token_limit_leaves_at_once(self):
        model = FakeModel()
        service = self.make(model, max_batch_size=9, max_batch_tokens=5, max_wait_seconds=LONG)
        futures = [service.submit([1, 1]), service.submit([1, 1, 1])]
        for future in futures:
            future.result(SOON)
        self.assertEqual([len(b) for b in model.batches], [2])

    def test_refused_head_releases_batch_and_keeps_order(self):
        model = FakeModel()
        service = self.make(model, max_batch_size=9, max_batch_tokens=5, max_wait_seconds=LONG)
        futures = service.submit_many([[1] * 3, [2] * 4, [3]])
        for future in futures:
            future.result(SOON)
        # [3] would fit beside the first sequence, but it may not overtake.
        self.assertEqual(model.batches, [[[1] * 3], [[2] * 4, [3]]])

    def test_random_service_matches_plan(self):
        rng = random.Random(60)
        for _ in range(60):
            size, padded = rng.randint(1, 5), rng.random() < 0.5
            tokens = rng.choice([None, rng.randint(6, 15)])
            work = [[rng.randint(0, 9) for _ in range(rng.randint(1, 6))]
                    for _ in range(rng.randint(0, 25))]
            model = FakeModel()
            service = self.make(model, max_batch_size=size, max_batch_tokens=tokens,
                                count_padding=padded, max_wait_seconds=LONG)
            futures = service.submit_many(work)
            self.assertTrue(service.shutdown(timeout=SOON))
            self.assertEqual([f.result(0) for f in futures], [vector_of(t) for t in work])
            plan = plan_batches([len(t) for t in work], size, tokens, padded)
            self.assertEqual(model.batches, [[work[i] for i in group] for group in plan])

    # ---- concurrency

    def test_requests_pile_up_during_a_model_call(self):
        model = FakeModel(gated=True)
        service = self.make(model, max_batch_size=8, max_wait_seconds=0)
        first = service.submit([1])
        self.assertTrue(model.started.acquire(timeout=SOON))
        rest = [service.submit([i]) for i in range(2, 7)]  # submit is not blocked
        model.gate.set()
        for future in [first] + rest:
            future.result(SOON)
        self.assertEqual([len(b) for b in model.batches], [1, 5])

    def test_workers_run_the_model_at_the_same_time(self):
        barrier = threading.Barrier(3)

        def model(batch):
            barrier.wait(SOON)  # passes only when three calls overlap
            return [vector_of(t) for t in batch]

        service = self.make(model, max_batch_size=1, num_workers=3)
        futures = service.submit_many([[1], [2], [3]])
        self.assertEqual([f.result(SOON)[0] for f in futures], [1.0, 2.0, 3.0])

    def test_one_worker_never_overlaps(self):
        lock = threading.Lock()
        overlaps = []

        def model(batch):
            if not lock.acquire(blocking=False):
                overlaps.append(1)
                return [vector_of(t) for t in batch]
            time.sleep(0.002)
            lock.release()
            return [vector_of(t) for t in batch]

        service = self.make(model, max_batch_size=1)
        wait(service.submit_many([[i] for i in range(20)]), SOON)
        self.assertEqual(overlaps, [])

    def test_idle_workers_do_not_split_a_batch(self):
        model = FakeModel()
        service = self.make(model, max_batch_size=4, max_wait_seconds=LONG, num_workers=4)
        futures = []
        for i in range(4):
            futures.append(service.submit([i]))
            time.sleep(0.01)
        for future in futures:
            future.result(SOON)
        self.assertEqual([len(b) for b in model.batches], [4])

    def test_many_callers(self):
        model = FakeModel()
        service = self.make(model, max_batch_size=7, max_batch_tokens=20,
                            max_wait_seconds=0.001, num_workers=3)
        wrong = []

        def caller(seed):
            rng = random.Random(seed)
            for _ in range(40):
                tokens = [rng.randint(0, 99) for _ in range(rng.randint(1, 9))]
                if service.embed(tokens, timeout=SOON) != vector_of(tokens):
                    wrong.append(tokens)

        threads = [threading.Thread(target=caller, args=(s,)) for s in range(12)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(SOON)
        self.assertEqual(wrong, [])
        self.assertEqual(sum(len(b) for b in model.batches), 480)
        for batch in model.batches:
            self.assertLessEqual(len(batch), 7)
            self.assertLessEqual(sum(map(len, batch)), 20)

    # ---- errors and cancellation

    def test_model_error_reaches_its_batch_only(self):
        def model(batch):
            if any(13 in tokens for tokens in batch):
                raise KeyError("bad token")
            return [vector_of(t) for t in batch]

        service = self.make(model, max_batch_size=2, max_wait_seconds=LONG)
        futures = service.submit_many([[1], [13], [2], [3]])
        for future in futures[:2]:
            self.assertIsInstance(future.exception(SOON), KeyError)
        self.assertEqual([f.result(SOON)[0] for f in futures[2:]], [2.0, 3.0])

    def test_wrong_output_count_is_an_error(self):
        for output in ([], [[0.0]] * 3):
            service = self.make(lambda batch, out=output: out, max_batch_size=2)
            for future in service.submit_many([[1], [2]]):
                self.assertIsInstance(future.exception(SOON), RuntimeError)

    def test_cancelled_request_is_not_sent(self):
        model = FakeModel()
        service = self.make(model, max_batch_size=3, max_wait_seconds=LONG)
        futures = service.submit_many([[1], [2]])
        self.assertTrue(futures[0].cancel())
        last = service.submit([3])
        self.assertEqual(last.result(SOON), [3.0, 1.0])
        self.assertEqual(futures[1].result(SOON), [2.0, 1.0])
        self.assertEqual(model.batches, [[[2], [3]]])

    def test_fully_cancelled_batch_skips_the_model(self):
        model = FakeModel()
        service = self.make(model, max_batch_size=2, max_wait_seconds=LONG)
        self.assertTrue(service.submit([1]).cancel())
        self.assertTrue(service.shutdown(timeout=SOON))
        self.assertEqual(model.batches, [])

    # ---- shutdown

    def test_drain_answers_everything_accepted(self):
        model = FakeModel()
        service = self.make(model, max_batch_size=4, max_wait_seconds=LONG)
        futures = service.submit_many([[i] for i in range(10)])
        self.assertTrue(service.shutdown(timeout=SOON))
        self.assertEqual([f.result(0)[0] for f in futures], [float(i) for i in range(10)])
        self.assertEqual([len(b) for b in model.batches], [4, 4, 2])

    def test_no_drain_cancels_waiting_and_finishes_running(self):
        model = FakeModel(gated=True)
        service = self.make(model, max_batch_size=1)
        running, *waiting = service.submit_many([[1], [2], [3]])
        self.assertTrue(model.started.acquire(timeout=SOON))
        self.assertFalse(service.shutdown(drain=False, timeout=0.01))
        self.assertEqual(len(wait(waiting, SOON).done), 2)
        for future in waiting:
            with self.assertRaises(CancelledError):
                future.result(0)
        model.gate.set()
        self.assertEqual(running.result(SOON), [1.0, 1.0])
        self.assertTrue(service.shutdown(timeout=SOON))
        self.assertEqual(model.batches, [[[1]]])

    def test_no_drain_cancels_a_partial_batch(self):
        model = FakeModel()
        service = self.make(model, max_batch_size=5, max_wait_seconds=LONG)
        future = service.submit([1])
        time.sleep(0.03)  # the worker is now holding the request
        self.assertTrue(service.shutdown(drain=False, timeout=SOON))
        self.assertTrue(future.cancelled())
        self.assertEqual(model.batches, [])

    def test_closed_service_rejects_and_shutdown_repeats(self):
        service = self.make(FakeModel(), num_workers=3)
        self.assertTrue(service.shutdown(timeout=SOON))
        self.assertTrue(service.shutdown(timeout=SOON))
        with self.assertRaises(ServiceClosedError):
            service.submit([1])

    def test_context_manager_drains(self):
        with EmbeddingService(FakeModel(), max_wait_seconds=LONG) as service:
            future = service.submit([5])
        self.assertEqual(future.result(0), [5.0, 1.0])

    def test_shutdown_race_leaves_no_future_unresolved(self):
        for drain in (True, False):
            service = self.make(FakeModel(), max_batch_size=3, max_wait_seconds=0.001,
                                num_workers=2)
            accepted = [[] for _ in range(6)]

            def caller(mine):
                try:
                    while True:
                        mine.append(service.submit([1]))
                except ServiceClosedError:
                    pass

            threads = [threading.Thread(target=caller, args=(a,)) for a in accepted]
            for thread in threads:
                thread.start()
            time.sleep(0.02)
            self.assertTrue(service.shutdown(drain=drain, timeout=SOON))
            for thread in threads:
                thread.join(SOON)
            futures = [f for mine in accepted for f in mine]
            self.assertTrue(futures)
            self.assertTrue(all(f.done() for f in futures))
            if drain:
                self.assertFalse(any(f.cancelled() for f in futures))

    def test_shutdown_from_a_callback_does_not_hang(self):
        service = self.make(FakeModel(), max_batch_size=1)
        answers = []
        finished = threading.Event()

        def on_done(_future):
            answers.append(service.shutdown())
            finished.set()

        with_gate = service.submit([1])
        with_gate.add_done_callback(on_done)
        self.assertTrue(finished.wait(SOON))
        self.assertTrue(service.shutdown(timeout=SOON))

    def test_shutdown_from_two_callbacks_at_once(self):
        both = threading.Barrier(2)
        model = FakeModel(gated=True)
        service = self.make(model, max_batch_size=1, num_workers=2)
        answers = []

        def on_done(_future):
            both.wait(SOON)  # both workers are inside a callback now
            answers.append(service.shutdown())

        for future in service.submit_many([[1], [2]]):
            future.add_done_callback(on_done)
        model.gate.set()
        self.assertTrue(service.shutdown(timeout=SOON))
        self.assertEqual(answers, [False, False])

    def test_enormous_waits_do_not_kill_the_worker(self):
        service = self.make(FakeModel(), max_batch_size=2, max_wait_seconds=1e15)
        first = service.submit([1])
        time.sleep(0.03)  # the worker is now waiting for company
        service.submit([2])
        self.assertEqual(first.result(SOON), [1.0, 1.0])
        self.assertTrue(service.shutdown(timeout=1e15))

    # ---- validation and load

    def test_max_pending(self):
        model = FakeModel(gated=True)
        service = self.make(model, max_batch_size=1, max_pending=2)
        futures = [service.submit([1])]
        self.assertTrue(model.started.acquire(timeout=SOON))
        with self.assertRaises(ServiceOverloadedError):
            service.submit_many([[2], [3], [4]])  # accepted whole or not at all
        futures += service.submit_many([[2], [3]])
        with self.assertRaises(ServiceOverloadedError):
            service.submit([4])
        model.gate.set()
        self.assertEqual([f.result(SOON)[0] for f in futures], [1.0, 2.0, 3.0])

    def test_invalid_sequences(self):
        model = FakeModel()
        service = self.make(model, max_batch_tokens=3)
        for tokens in ([], [-1], [True], [1.5], "ab", [1, 2, 3, 4]):
            with self.subTest(tokens=tokens), self.assertRaises(ValueError):
                service.submit(tokens)
        with self.assertRaises(ValueError):
            service.submit_many([[1], []])
        self.assertEqual(service.submit_many([]), [])
        service.shutdown(timeout=SOON)
        self.assertEqual(model.batches, [])  # the valid [1] was not accepted alone

    def test_invalid_settings(self):
        for settings in ({"max_batch_size": 0}, {"max_batch_tokens": 0}, {"num_workers": 0},
                         {"max_pending": 0}, {"max_wait_seconds": -1},
                         {"max_wait_seconds": float("nan")}):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                EmbeddingService(FakeModel(), **settings)

    def test_input_is_copied(self):
        service = self.make(FakeModel(), max_batch_size=2, max_wait_seconds=LONG)
        tokens = [1, 2]
        future = service.submit(tokens)
        tokens.append(100)
        service.shutdown(timeout=SOON)
        self.assertEqual(future.result(0), [3.0, 2.0])


if __name__ == "__main__":
    unittest.main()
