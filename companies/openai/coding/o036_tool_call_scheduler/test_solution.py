import random
import threading
import time
import unittest
from concurrent.futures import CancelledError, wait

from solution import (
    Dispatcher,
    PrerequisiteFailedError,
    Request,
    dummy_response,
    earliest_starts,
    simulate,
    solve,
)

WAIT = 5  # seconds before a stuck test gives up

CARD_INPUT = "2 2\n3\n3 0\n2 1 0\n4 1 0\n2\n5 0\n1 1 0\n"
CARD_OUTPUT = "0 0 0\n0 1 0\n3 0 1\n5 0 2\n5 1 1\nmakespan 9"
CARD_AGENTS = [
    [(3, []), (2, [0]), (4, [0])],
    [(5, []), (1, [0])],
]


def brute_force(agents, limit):
    """Step one time unit at a time and rescan every call at each step."""
    calls = {
        (a, i): call for a, agent in enumerate(agents) for i, call in enumerate(agent)
    }
    start = {}
    now = 0
    while True:
        ended = {c for c in start if start[c] + calls[c][0] <= now}
        if len(ended) == len(calls):
            break
        free = limit - (len(start) - len(ended))
        for call in sorted(calls):
            needed = {(call[0], p) for p in calls[call][1]}
            if free > 0 and call not in start and needed <= ended:
                start[call] = now
                free -= 1
        now += 1
    makespan = max((start[c] + calls[c][0] for c in calls), default=0)
    return sorted((s, a, i) for (a, i), s in start.items()), makespan


def random_agent(rng, size, chance, longest):
    """Ids are shuffled, so a prerequisite can have a larger id."""
    order = list(range(size))
    rng.shuffle(order)
    calls = [None] * size
    for place, tool in enumerate(order):
        needed = [p for p in order[:place] if rng.random() < chance]
        calls[tool] = (rng.randint(1, longest), needed)
    return calls


def to_text(agents, limit):
    lines = [f"{len(agents)} {limit}"]
    for calls in agents:
        lines.append(str(len(calls)))
        for duration, needed in calls:
            lines.append(" ".join(map(str, [duration, len(needed), *needed])))
    return "\n".join(lines)


class SimulateTest(unittest.TestCase):
    def test_card_example(self):
        self.assertEqual(solve(CARD_INPUT), CARD_OUTPUT)
        starts = [(0, 0, 0), (0, 1, 0), (3, 0, 1), (5, 0, 2), (5, 1, 1)]
        self.assertEqual(simulate(CARD_AGENTS, 2), (starts, 9))

    def test_card_example_with_other_limits(self):
        one = [(0, 0, 0), (3, 0, 1), (5, 0, 2), (9, 1, 0), (14, 1, 1)]
        self.assertEqual(simulate(CARD_AGENTS, 1), (one, 15))
        three = [(0, 0, 0), (0, 1, 0), (3, 0, 1), (3, 0, 2), (5, 1, 1)]
        self.assertEqual(simulate(CARD_AGENTS, 3), (three, 7))
        self.assertEqual(simulate(CARD_AGENTS, 100), (three, 7))

    def test_all_completions_come_before_any_start(self):
        # Both calls end at 2. The second end unlocks the smaller id (0, 0).
        agents = [[(1, [1]), (2, [])], [(2, []), (1, [])]]
        starts = [(0, 0, 1), (0, 1, 0), (2, 0, 0), (2, 1, 1)]
        self.assertEqual(simulate(agents, 2), (starts, 3))
        # Both slots free up at 2, and the smaller id takes the first one.
        agents = [[(2, []), (1, [2]), (2, [])], [(1, [])]]
        starts = [(0, 0, 0), (0, 0, 2), (2, 0, 1), (2, 1, 0)]
        self.assertEqual(simulate(agents, 2), (starts, 3))

    def test_running_call_is_not_interrupted(self):
        agents = [[(1, [1]), (1, [])], [(10, [])]]
        starts = [(0, 0, 1), (1, 0, 0), (2, 1, 0)]
        self.assertEqual(simulate(agents, 1), (starts, 12))
        agents = [[(3, []), (1, [0])], [(10, [])], [(1, [])]]
        starts = [(0, 0, 0), (0, 1, 0), (3, 0, 1), (4, 2, 0)]
        self.assertEqual(simulate(agents, 2), (starts, 10))

    def test_ids_compare_as_numbers(self):
        agents = [[(1, [])] * 11]
        self.assertEqual(simulate(agents, 1)[0], [(i, 0, i) for i in range(11)])

    def test_empty_agents(self):
        self.assertEqual(simulate([], 1), ([], 0))
        self.assertEqual(simulate([[], [(7, [])], []], 3), ([(0, 1, 0)], 7))
        self.assertEqual(solve("3 1\n0\n1\n7 0\n0"), "0 1 0\nmakespan 7")

    def test_repeated_prerequisite_counts_once(self):
        self.assertEqual(simulate([[(2, []), (1, [0, 0])]], 2)[1], 3)

    def test_more_slots_can_end_later(self):
        # A known scheduling anomaly: the start rule is not a makespan optimizer.
        needed = {4: [3], 5: [3], 6: [3], 7: [3], 8: [0]}
        durations = [3, 2, 2, 2, 4, 4, 4, 4, 9]
        calls = [(d, needed.get(i, [])) for i, d in enumerate(durations)]
        self.assertEqual(simulate([calls], 3)[1], 12)
        self.assertEqual(simulate([calls], 4)[1], 15)

    def test_wide_fan_out_and_fan_in(self):
        # Call 5 opens calls 0 to 4, and call 6 waits for all of them.
        calls = [(2, [5])] * 5 + [(1, []), (1, [4, 3, 2, 1, 0])]
        starts = [(0, 0, 5), (1, 0, 0), (1, 0, 1), (3, 0, 2), (3, 0, 3),
                  (5, 0, 4), (7, 0, 6)]
        self.assertEqual(simulate([calls], 2), (starts, 8))

    def test_large_durations(self):
        big = 10**9
        self.assertEqual(simulate([[(big, []), (big, [0])]], 1)[1], 2 * big)

    def test_bad_input(self):
        bad = [
            ([[(1, [])]], 0),
            ([[(1, [])]], -1),
            ([[(1, [])]], True),
            ([[(0, [])]], 1),
            ([[(-3, [])]], 1),
            ([[(1, []), (1, [-1])]], 1),
            ([[(1, [-1]), (1, [])]], 1),  # -1 must not mean the last call
            ([[(1, []), (1, [2])]], 1),
            ([[(1, []), (1, [])], [(1, [1])]], 1),  # id 1 exists only in agent 0
            ([[(1, [0])]], 1),
            ([[(1, [])], [(1, [1]), (1, [0])]], 1),
        ]
        for agents, limit in bad:
            with self.subTest(agents=agents, limit=limit):
                with self.assertRaises(ValueError):
                    simulate(agents, limit)

    def test_bad_text(self):
        for text in ("", "1", "1 1", "1 1 1 5", "1 1 1 5 1", "1 1 1 5 0 9",
                     "1 1 1 -5 0", "1 1 1 x 0", "1 1 1 \u0665 0", "1 1 1 \u00b2 0",
                     "1 1 1 1_0 0", "1 0 1 5 0"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)

    def test_random_against_brute_force(self):
        rng = random.Random(36)
        for _ in range(1500):
            agents = [
                random_agent(rng, rng.randint(0, 6), rng.choice((0.1, 0.4)), 4)
                for _ in range(rng.randint(0, 4))
            ]
            limit = rng.randint(1, 6)
            expected = brute_force(agents, limit)
            self.assertEqual(simulate(agents, limit), expected)
            starts, makespan = expected
            lines = [" ".join(map(str, s)) for s in starts] + [f"makespan {makespan}"]
            self.assertEqual(solve(to_text(agents, limit)), "\n".join(lines))

    def test_long_chain_and_large_input(self):
        size = 100_000
        chain = [(1, [i - 1] if i else []) for i in range(size)]
        starts, makespan = simulate([chain, chain], 2)
        self.assertEqual((len(starts), makespan), (2 * size, size))


class EarliestStartsTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(earliest_starts(CARD_AGENTS[0]), [0, 3, 3])
        self.assertEqual(earliest_starts([(1, [1, 2]), (2, []), (5, [1])]), [7, 0, 2])
        self.assertEqual(earliest_starts([]), [])

    def test_bad_input(self):
        for calls in ([(0, [])], [(1, [0])], [(1, [1])], [(1, []), (1, [-1])],
                      [(1, []), (1, [2]), (1, [1])]):
            with self.subTest(calls=calls), self.assertRaises(ValueError):
                earliest_starts(calls)

    def test_random_against_simulation_without_pressure(self):
        rng = random.Random(7)
        for _ in range(300):
            calls = random_agent(rng, rng.randint(1, 8), 0.3, 9)
            starts, _ = brute_force([calls], len(calls))
            by_tool = [s for s, _, _ in sorted(starts, key=lambda row: row[2])]
            self.assertEqual(earliest_starts(calls), by_tool)


class DispatcherTest(unittest.TestCase):
    def test_dummy_response_and_result(self):
        self.assertEqual(dummy_response(Request(1, 2)), "thread 1 task 2 done")
        with Dispatcher({4: {0: [], 9: [0]}}, 2) as dispatcher:
            futures = [dispatcher.process_request(Request(4, t)) for t in (0, 9)]
            texts = [f.result(WAIT) for f in futures]
        self.assertEqual(texts, ["thread 4 task 0 done", "thread 4 task 9 done"])

    def test_returns_before_the_work_is_done(self):
        gate = threading.Event()

        def handler(request):
            gate.wait(WAIT)
            return "ok"

        with Dispatcher({0: {0: []}}, 1, handler) as dispatcher:
            future = dispatcher.process_request(Request(0, 0))
            self.assertFalse(future.done())
            gate.set()
            self.assertEqual(future.result(WAIT), "ok")

    def test_blocked_call_holds_no_slot(self):
        # The dependent arrives first and there is only one slot.
        log = []

        def handler(request):
            log.append(request.task_id)
            return "ok"

        with Dispatcher({0: {0: [1], 1: []}}, 1, handler) as dispatcher:
            late = dispatcher.process_request(Request(0, 0))
            time.sleep(0.02)
            self.assertEqual(log, [])
            dispatcher.process_request(Request(0, 1))
            self.assertEqual(late.result(WAIT), "ok")
        self.assertEqual(log, [1, 0])

    def test_prerequisite_future_is_done_before_dependent_starts(self):
        futures = {}
        seen = []

        def handler(request):
            if request.task_id:
                seen.append(futures[request.task_id - 1].done())
            return "ok"

        plan = {t: [t - 1] if t else [] for t in range(50)}
        with Dispatcher({0: plan}, 3, handler) as dispatcher:
            for task in reversed(range(50)):
                futures[task] = dispatcher.process_request(Request(0, task))
        self.assertEqual(seen, [True] * 49)

    def test_agents_overlap_up_to_the_limit(self):
        barrier = threading.Barrier(3)

        def handler(request):
            barrier.wait(WAIT)  # needs three calls at the same time
            return "ok"

        with Dispatcher({a: {0: []} for a in range(3)}, 3, handler) as dispatcher:
            futures = [dispatcher.process_request(Request(a, 0)) for a in range(3)]
            self.assertEqual([f.result(WAIT) for f in futures], ["ok"] * 3)

    def test_smallest_ready_call_starts_first(self):
        gate, started = threading.Event(), threading.Event()
        log = []

        def handler(request):
            log.append(tuple(request))
            started.set()
            gate.wait(WAIT)
            return "ok"

        plans = {5: {0: []}, 1: {0: [3], 3: [], 10: []}, 0: {7: []}}
        with Dispatcher(plans, 1, handler) as dispatcher:
            dispatcher.process_request(Request(5, 0))
            self.assertTrue(started.wait(WAIT))
            for pair in ((1, 10), (1, 0), (1, 3), (0, 7)):
                dispatcher.process_request(Request(*pair))
            gate.set()
        # (1, 0) becomes ready after (1, 3) and then goes ahead of (1, 10).
        self.assertEqual(log, [(5, 0), (0, 7), (1, 3), (1, 0), (1, 10)])

    def test_failure_reaches_all_dependents_and_nothing_else(self):
        ran = []

        def handler(request):
            ran.append(request)
            if request == (0, 0):
                raise KeyError("boom")
            return "ok"

        plans = {0: {0: [], 1: [0], 2: [1, 3], 3: [], 4: [2]}, 1: {0: []}}
        with Dispatcher(plans, 2, handler) as dispatcher:
            early = {t: dispatcher.process_request(Request(0, t)) for t in (2, 1, 3, 0)}
            other = dispatcher.process_request(Request(1, 0))
            self.assertIsInstance(early[0].exception(WAIT), KeyError)
            for task in (1, 2):
                error = early[task].exception(WAIT)
                self.assertIsInstance(error, PrerequisiteFailedError)
                self.assertEqual(error.failed, Request(0, 0))
            late = dispatcher.process_request(Request(0, 4))
            self.assertIsInstance(late.exception(WAIT), PrerequisiteFailedError)
            self.assertEqual(early[3].result(WAIT), "ok")
            self.assertEqual(other.result(WAIT), "ok")
        self.assertEqual(sorted(ran), [(0, 0), (0, 3), (1, 0)])

    def test_system_exit_frees_the_slot(self):
        def handler(request):
            if request.task_id == 0:
                raise SystemExit
            return "ok"

        with Dispatcher({0: {0: [], 1: []}}, 1, handler) as dispatcher:
            bad = dispatcher.process_request(Request(0, 0))
            good = dispatcher.process_request(Request(0, 1))
            self.assertIsInstance(bad.exception(WAIT), SystemExit)
            self.assertEqual(good.result(WAIT), "ok")

    def test_repeated_request_runs_once(self):
        ran = []

        def handler(request):
            ran.append(request)
            return "ok"

        with Dispatcher({0: {0: []}}, 2, handler) as dispatcher:
            first = dispatcher.process_request(Request(0, 0))
            first.result(WAIT)
            self.assertIs(dispatcher.process_request(Request(0, 0)), first)
        self.assertEqual(len(ran), 1)

    def test_cancelled_call_blocks_its_dependents(self):
        gate = threading.Event()
        ran = []

        def handler(request):
            ran.append(request.task_id)
            gate.wait(WAIT)
            return "ok"

        with Dispatcher({0: {0: [], 1: [], 2: [1]}}, 1, handler) as dispatcher:
            futures = [dispatcher.process_request(Request(0, t)) for t in range(3)]
            self.assertTrue(futures[1].cancel())
            gate.set()
            error = futures[2].exception(WAIT)
            self.assertIsInstance(error, PrerequisiteFailedError)
            self.assertEqual(error.failed, Request(0, 1))
        self.assertEqual(ran, [0])

    def test_cancelled_dependent_of_a_failed_call(self):
        gate = threading.Event()

        def handler(request):
            gate.wait(WAIT)
            raise ValueError("boom")

        plans = {0: {0: [], 1: [0], 2: [0]}}
        with Dispatcher(plans, 1, handler) as dispatcher:
            futures = [dispatcher.process_request(Request(0, t)) for t in range(3)]
            self.assertTrue(futures[1].cancel())
            gate.set()
            self.assertIsInstance(futures[2].exception(WAIT), PrerequisiteFailedError)
        self.assertTrue(futures[1].cancelled())

    def test_callback_may_send_the_next_request(self):
        done = threading.Event()
        with Dispatcher({0: {0: [], 1: [0]}}, 1) as dispatcher:
            def send_next(_):
                following = dispatcher.process_request(Request(0, 1))
                following.add_done_callback(lambda _: done.set())

            dispatcher.process_request(Request(0, 0)).add_done_callback(send_next)
            self.assertTrue(done.wait(WAIT))

    def test_cancelled_call_that_could_never_start(self):
        # Nobody requests task 0, so close has to resolve the whole chain.
        dispatcher = Dispatcher({0: {0: [], 1: [0], 2: [1]}}, 1)
        futures = [dispatcher.process_request(Request(0, t)) for t in (1, 2)]
        self.assertTrue(futures[0].cancel())
        dispatcher.close()
        self.assertTrue(all(f.cancelled() for f in futures))

    def test_failure_travels_down_a_long_chain(self):
        def handler(request):
            raise KeyError("boom")

        size = 5000  # far beyond the default recursion limit
        plan = {t: [t - 1] if t else [] for t in range(size)}
        with Dispatcher({0: plan}, 2, handler) as dispatcher:
            futures = [dispatcher.process_request(Request(0, t))
                       for t in reversed(range(size))]
            error = futures[0].exception(WAIT)
        self.assertIsInstance(error, PrerequisiteFailedError)
        self.assertEqual(error.failed, Request(0, 0))
        self.assertTrue(all(f.done() for f in futures))

    def test_close(self):
        dispatcher = Dispatcher({0: {0: [], 1: [0], 2: []}}, 1)
        stuck = dispatcher.process_request(Request(0, 1))
        fine = dispatcher.process_request(Request(0, 2))
        dispatcher.close()
        dispatcher.close()
        self.assertEqual(fine.result(0), "thread 0 task 2 done")
        self.assertEqual(wait([stuck], timeout=WAIT).not_done, set())
        with self.assertRaises(CancelledError):
            stuck.result(0)
        with self.assertRaises(RuntimeError):
            dispatcher.process_request(Request(0, 0))

    def test_close_waits_for_running_and_queued_calls(self):
        def handler(request):
            time.sleep(0.01)
            return "ok"

        plan = {t: [t - 1] if t else [] for t in range(5)}
        with Dispatcher({0: plan}, 2, handler) as dispatcher:
            futures = [dispatcher.process_request(Request(0, t)) for t in range(5)]
        self.assertEqual([f.result(0) for f in futures], ["ok"] * 5)

    def test_bad_input(self):
        for plans, limit in (({0: {0: []}}, 0), ({0: {0: []}}, True),
                             ({0: {0: [1]}}, 1), ({0: {0: [-1]}}, 1),
                             ({0: {0: [0]}}, 1), ({0: {0: [1], 1: [0]}}, 1),
                             ({0: {0: []}, 1: {1: [0]}}, 1), ({"0": {}}, 1),
                             ({0: {"a": []}}, 1)):
            with self.subTest(plans=plans, limit=limit):
                with self.assertRaises(ValueError):
                    Dispatcher(plans, limit)
        with Dispatcher({0: {0: []}}, 1) as dispatcher:
            for pair in ((0, 1), (1, 0), (0, -1)):
                with self.subTest(pair=pair), self.assertRaises(ValueError):
                    dispatcher.process_request(Request(*pair))

    def test_random_agents_on_their_own_threads(self):
        rng = random.Random(360)
        for _ in range(15):
            limit = rng.randint(1, 5)
            plans = {
                a: {t: c[1] for t, c in enumerate(random_agent(rng, 12, 0.25, 1))}
                for a in range(6)
            }
            lock = threading.Lock()
            ended, problems, counts = set(), [], [0, 0]  # counts: now, peak

            def handler(request, plans=plans, lock=lock, ended=ended,
                        problems=problems, counts=counts):
                with lock:
                    needed = plans[request.thread_id][request.task_id]
                    if any((request.thread_id, n) not in ended for n in needed):
                        problems.append(request)
                    counts[0] += 1
                    counts[1] = max(counts)
                time.sleep(0.0005)
                with lock:
                    counts[0] -= 1
                    ended.add(tuple(request))
                return dummy_response(request)

            orders = {a: rng.sample(range(12), 12) for a in plans}
            answers = {}
            with Dispatcher(plans, limit, handler) as dispatcher:
                def agent(a):
                    mine = [dispatcher.process_request(Request(a, t)) for t in orders[a]]
                    answers[a] = [f.result(WAIT) for f in mine]

                threads = [threading.Thread(target=agent, args=(a,)) for a in plans]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join()
            self.assertEqual(problems, [])
            self.assertLessEqual(counts[1], limit)
            for a, order in orders.items():
                expected = [f"thread {a} task {t} done" for t in order]
                self.assertEqual(answers[a], expected)


if __name__ == "__main__":
    unittest.main()
