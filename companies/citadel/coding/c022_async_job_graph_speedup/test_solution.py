"""Tests for c022. Run: practicebank test c022 --target solution"""
import asyncio
import random
import selectors
import unittest

from solution import (Job, Step, check_jobs, fastest_groups, finish_time, group_jobs,
                      group_jobs_repeatedly, group_only_children, merge_jobs, run_jobs)


async def no_start(name):
    return None


# The runner is given code. Calling it here marks it as a fixture for the blank exercise.
EMPTY_RUN = asyncio.run(run_jobs([], no_start))


async def collect(inputs):
    """Default work: return the sorted names and values it saw, so wrong inputs show up."""
    return tuple(sorted(inputs.items()))


def graph(parents, work=collect):
    """Build one-step jobs from {name: 'parent names'}. Every parent is also an input."""
    jobs = []
    for name, listed in parents.items():
        listed = tuple(listed)
        jobs.append(Job(name, listed, (Step(name, listed, work),)))
    return jobs


CHAIN = {"A": "", "B": "A", "C": "B"}
FORK = {"A": "", "B": "A", "C": "A"}
DIAMOND = {"A": "", "B": "A", "C": "A", "D": "BC"}
TWO_ROOTS = {"X": "", "Y": "", "Z": "XY", "W": "Z"}


def as_sets(groups):
    return {head: frozenset(members) for head, members in groups.items()}


def random_parents(rng, size):
    names = [f"n{i}" for i in range(size)]
    out = {}
    for i, name in enumerate(names):
        count = min(i, rng.choice([0, 1, 1, 1, 2, 3]))
        out[name] = tuple(rng.sample(names[:i], count))
    items = list(out.items())
    rng.shuffle(items)  # input order must not matter
    return dict(items)


def slow_base(parents):
    """Climb from each job while it has exactly one parent."""
    groups = {}
    for name in parents:
        head = name
        while len(parents[head]) == 1:
            head = parents[head][0]
        groups.setdefault(head, set()).add(name)
    return {h: frozenset(m) for h, m in groups.items()}


def slow_repeated(parents, rng):
    """Merge one legal pair at a time, in random order, until no pair is left."""
    groups = {name: {name} for name in parents}
    above = {name: set(ps) for name, ps in parents.items()}
    while True:
        legal = [n for n in groups if len(above[n]) == 1]
        if not legal:
            return {h: frozenset(m) for h, m in groups.items()}
        child = rng.choice(sorted(legal))
        (parent,) = above.pop(child)
        groups[parent] |= groups.pop(child)
        for ps in above.values():
            if child in ps:
                ps.remove(child)
                ps.add(parent)


def slow_only_child(parents):
    children = {n: [c for c in parents if n in parents[c]] for n in parents}
    groups = {}
    for name in parents:
        head = name
        while len(parents[head]) == 1 and len(children[parents[head][0]]) == 1:
            head = parents[head][0]
        groups.setdefault(head, set()).add(name)
    return {h: frozenset(m) for h, m in groups.items()}


def slow_finish(jobs, startup, seconds):
    """Follow every path upward."""
    by_name = {j.name: j for j in jobs}

    def end(name):
        job = by_name[name]
        own = startup + sum(seconds[s.name] for s in job.steps)
        return own + max([end(p) for p in job.parents], default=0)

    return max([end(j.name) for j in jobs], default=0)


class FakeTimeLoop(asyncio.SelectorEventLoop):
    """An event loop whose clock jumps forward, so sleeps cost no real time."""

    def __init__(self):
        self.now = 0.0
        loop = self

        class JumpSelector(selectors.DefaultSelector):
            def select(self, timeout=None):
                if timeout is not None and timeout > 0:
                    loop.now += timeout
                    timeout = 0
                return super().select(timeout)

        super().__init__(JumpSelector())

    def time(self):
        return self.now


def run_on_fake_clock(jobs, startup):
    """Return (outputs, end time, started names)."""
    started = []

    async def start(name):
        started.append(name)
        await asyncio.sleep(startup)

    async def main():
        outputs = await run_jobs(jobs, start)
        return outputs, asyncio.get_running_loop().time()

    with asyncio.Runner(loop_factory=FakeTimeLoop) as runner:
        outputs, end = runner.run(main())
    return outputs, end, started


class GroupTests(unittest.TestCase):
    def check_order(self, parents, groups):
        for head, members in groups.items():
            self.assertEqual(members[0], head)
            for i, name in enumerate(members[1:], 1):
                self.assertTrue(set(parents[name]) <= set(members[:i]))

    def test_examples_base(self):
        cases = [(CHAIN, {"A": "ABC"}), (FORK, {"A": "ABC"}), (DIAMOND, {"A": "ABC", "D": "D"}),
                 (TWO_ROOTS, {"X": "X", "Y": "Y", "Z": "ZW"})]
        for parents, want in cases:
            got = group_jobs(graph(parents))
            self.assertEqual(as_sets(got), {h: frozenset(m) for h, m in want.items()})
            self.check_order(parents, got)

    def test_examples_repeated(self):
        cases = [(CHAIN, {"A": "ABC"}), (FORK, {"A": "ABC"}), (DIAMOND, {"A": "ABCD"}),
                 (TWO_ROOTS, {"X": "X", "Y": "Y", "Z": "ZW"})]
        for parents, want in cases:
            got = group_jobs_repeatedly(graph(parents))
            self.assertEqual(as_sets(got), {h: frozenset(m) for h, m in want.items()})
            self.check_order(parents, got)

    def test_examples_only_child(self):
        cases = [(CHAIN, {"A": "ABC"}), (FORK, {"A": "A", "B": "B", "C": "C"}),
                 (DIAMOND, {"A": "A", "B": "B", "C": "C", "D": "D"}),
                 (TWO_ROOTS, {"X": "X", "Y": "Y", "Z": "ZW"})]
        for parents, want in cases:
            got = group_only_children(graph(parents))
            self.assertEqual(as_sets(got), {h: frozenset(m) for h, m in want.items()})
            self.check_order(parents, got)

    def test_empty_and_single(self):
        for rule in (group_jobs, group_jobs_repeatedly, group_only_children):
            self.assertEqual(rule([]), {})
            self.assertEqual({h: list(m) for h, m in rule(graph({"A": ""})).items()}, {"A": ["A"]})

    def test_child_listed_before_parent(self):
        parents = {"C": "B", "B": "A", "A": ""}
        for rule in (group_jobs, group_jobs_repeatedly, group_only_children):
            self.assertEqual({h: list(m) for h, m in rule(graph(parents)).items()},
                             {"A": ["A", "B", "C"]})

    def test_bad_graphs(self):
        bad = [
            {"A": "B", "B": "A"},             # a cycle where each job has one parent
            {"R": "", "A": "RB", "B": "A"},   # a cycle below a root
            {"A": "A"},                       # its own parent
            {"A": "Q"},                       # unknown parent
            {"A": "", "B": "AA"},             # repeated parent
        ]
        for rule in (group_jobs, group_jobs_repeatedly, group_only_children):
            for parents in bad:
                with self.subTest(rule=rule.__name__, parents=parents):
                    with self.assertRaises(ValueError):
                        rule(graph(parents))
            with self.assertRaises(ValueError):
                rule(graph({"A": ""}) + graph({"A": ""}))

    def test_long_chain(self):
        n = 20000
        parents = {f"n{i}": (f"n{i - 1}",) if i else () for i in range(n)}
        jobs = graph(parents)
        want = [f"n{i}" for i in range(n)]
        for rule in (group_jobs, group_jobs_repeatedly, group_only_children):
            self.assertEqual({h: list(m) for h, m in rule(jobs).items()}, {"n0": want})
        self.assertEqual(finish_time(jobs, 1, dict.fromkeys(want, 1)), 2 * n)

    def test_random_against_brute_force(self):
        rng = random.Random(22)
        for _ in range(500):
            parents = random_parents(rng, rng.randint(1, 12))
            jobs = graph(parents)
            pairs = [(group_jobs(jobs), slow_base(parents)),
                     (group_jobs_repeatedly(jobs), slow_repeated(parents, rng)),
                     (group_only_children(jobs), slow_only_child(parents))]
            for got, want in pairs:
                self.assertEqual(as_sets(got), want)
                self.check_order(parents, got)


class MergeTests(unittest.TestCase):
    def test_diamond_shape(self):
        merged = merge_jobs(graph(DIAMOND), {"A": ["A", "B", "C"], "D": ["D"]})
        shape = {j.name: (j.parents, [s.name for s in j.steps]) for j in merged}
        # D had parents B and C. Both now live in A, so A is listed once.
        self.assertEqual(shape, {"A": ((), ["A", "B", "C"]), "D": (("A",), ["D"])})
        check_jobs(merged)

    def test_groups_of_one_change_nothing(self):
        jobs = graph(TWO_ROOTS)
        merged = merge_jobs(jobs, {n: [n] for n in TWO_ROOTS})
        self.assertEqual(sorted(merged, key=lambda j: j.name), sorted(jobs, key=lambda j: j.name))

    def test_empty(self):
        self.assertEqual(merge_jobs([], {}), [])

    def test_input_jobs_with_several_steps(self):
        jobs = [Job("P", (), (Step("p1", (), collect), Step("p2", ("p1",), collect))),
                Job("Q", ("P",), (Step("q1", ("p1", "p2"), collect), Step("q2", ("q1",), collect)))]
        merged = merge_jobs(jobs, {"P": ["P", "Q"]})
        self.assertEqual([s.name for s in merged[0].steps], ["p1", "p2", "q1", "q2"])
        self.assertEqual(run_on_fake_clock(merged, 1)[0], run_on_fake_clock(jobs, 1)[0])

    def test_bad_groups(self):
        bad = [
            {"A": ["A", "B", "C"]},                          # D is missing
            {"A": ["A", "B", "C"], "D": ["D", "B"]},         # B appears twice
            {"A": ["A", "B", "C", "Q"], "D": ["D"]},         # unknown job
            {"A": ["B", "A", "C"], "D": ["D"]},              # the first member is not the key
            {"A": ["A", "B", "C"], "D": ["D"], "E": []},     # empty group
            {"A": ["A"], "B": ["B", "D"], "C": ["C"]},       # D also waits for C
            {"A": ["A", "B", "D", "C"]},                     # D runs before C
            {"A": ["A"], "B": ["B", "C"], "D": ["D"]},       # siblings with no parent inside
        ]
        for groups in bad:
            with self.subTest(groups=groups):
                with self.assertRaises(ValueError):
                    merge_jobs(graph(DIAMOND), groups)

    def test_two_roots_may_not_share_a_group(self):
        # Joining r and s would make the merged job wait for itself through m.
        parents = {"s": "", "m": "s", "r": "m", "t": ""}
        with self.assertRaises(ValueError):
            merge_jobs(graph(parents), {"r": ["r", "s"], "m": ["m"], "t": ["t"]})
        with self.assertRaises(ValueError):
            merge_jobs(graph({"X": "", "Y": ""}), {"X": ["X", "Y"]})

    def test_cycle_in_jobs(self):
        with self.assertRaises(ValueError):
            merge_jobs(graph({"A": "B", "B": "A"}), {"A": ["A"], "B": ["B"]})


class RunTests(unittest.TestCase):
    def test_empty_run(self):
        self.assertEqual(EMPTY_RUN, {})

    def test_diamond_starts_two_jobs_and_keeps_outputs(self):
        async def add_one(inputs):
            await asyncio.sleep(1)
            return 1 + sum(inputs.values())

        jobs = graph(DIAMOND, add_one)
        want = {"A": 1, "B": 2, "C": 2, "D": 5}
        before = run_on_fake_clock(jobs, 5)
        self.assertEqual((before[0], before[1], len(before[2])), (want, 18, 4))
        after = run_on_fake_clock(merge_jobs(jobs, {"A": ["A", "B", "C"], "D": ["D"]}), 5)
        self.assertEqual((after[0], after[1], sorted(after[2])), (want, 14, ["A", "D"]))

    def test_order_only_edge_is_kept(self):
        # B waits for A but reads nothing from it, and D waits for B and C the same way.
        log = []

        def step(name):
            async def work(inputs):
                log.append(name)
            return (Step(name, (), work),)

        jobs = [Job(n, tuple(ps), step(n)) for n, ps in DIAMOND.items()]
        run_on_fake_clock(merge_jobs(jobs, group_jobs(jobs)), 1)
        self.assertEqual((log[0], log[-1], sorted(log)), ("A", "D", list("ABCD")))

    def test_failure_stops_later_steps(self):
        seen = []

        async def work(inputs):
            seen.append(1)
            if len(seen) == 2:
                raise RuntimeError("step failed")

        jobs = graph(CHAIN, work)
        for plan in ({"A": ["A"], "B": ["B"], "C": ["C"]}, {"A": ["A", "B", "C"]}):
            seen.clear()
            with self.assertRaises(ExceptionGroup) as caught:
                run_on_fake_clock(merge_jobs(jobs, plan), 1)
            self.assertIsInstance(caught.exception.exceptions[0], RuntimeError)
            self.assertEqual(len(seen), 2)

    def test_random_runs_match(self):
        rng = random.Random(7)
        for _ in range(120):
            parents = random_parents(rng, rng.randint(1, 10))
            seconds = {n: rng.randint(0, 5) for n in parents}
            startup = rng.randint(0, 4)

            def timed(name):
                async def work(inputs):
                    await asyncio.sleep(seconds[name])
                    return name, tuple(sorted(inputs.items()))
                return work

            jobs = [Job(n, ps, (Step(n, ps, timed(n)),)) for n, ps in parents.items()]
            want, end, started = run_on_fake_clock(jobs, startup)
            self.assertEqual(len(started), len(jobs))
            self.assertAlmostEqual(end, finish_time(jobs, startup, seconds))
            for rule in (group_jobs, group_jobs_repeatedly, group_only_children):
                groups = rule(jobs)
                merged = merge_jobs(jobs, groups)
                got, end, started = run_on_fake_clock(merged, startup)
                self.assertEqual(got, want)
                self.assertEqual(sorted(started), sorted(groups))
                self.assertAlmostEqual(end, finish_time(merged, startup, seconds))


class TimeTests(unittest.TestCase):
    ONES = dict.fromkeys("ABCDXYZW", 1)

    def test_examples(self):
        self.assertEqual(finish_time(graph(CHAIN), 5, self.ONES), 18)
        self.assertEqual(finish_time(merge_jobs(graph(CHAIN), {"A": list("ABC")}), 5, self.ONES), 8)
        self.assertEqual(finish_time(graph(DIAMOND), 5, self.ONES), 18)
        self.assertEqual(finish_time(merge_jobs(graph(DIAMOND), {"A": list("ABCD")}), 5, self.ONES), 9)
        self.assertEqual(finish_time(graph(TWO_ROOTS), 5, self.ONES), 18)
        long_children = {"A": 1, "B": 10, "C": 10}
        self.assertEqual(finish_time(graph(FORK), 1, long_children), 13)
        self.assertEqual(finish_time(merge_jobs(graph(FORK), {"A": list("ABC")}), 1, long_children), 22)

    def test_edges(self):
        self.assertEqual(finish_time([], 5, {}), 0)
        self.assertEqual(finish_time(graph({"A": ""}), 0, {"A": 0}), 0)
        for startup, seconds in [(-1, {"A": 1}), (float("nan"), {"A": 1}), (float("inf"), {"A": 1}),
                                 (1, {}), (1, {"A": -1}), (1, {"A": float("nan")}),
                                 ("1", {"A": 1}), (None, {"A": 1}), (True, {"A": 1}),
                                 (1, {"A": "1"}), (1, {"A": None}), (1, {"A": False})]:
            for function in (finish_time, fastest_groups):
                with self.subTest(function=function.__name__, startup=startup, seconds=seconds):
                    with self.assertRaises(ValueError):
                        function(graph({"A": ""}), startup, seconds)
        with self.assertRaises(ValueError):
            finish_time(graph({"A": "B", "B": "A"}), 1, self.ONES)

    def test_fastest_groups_examples(self):
        long_children = {"A": 1, "B": 10, "C": 10}
        self.assertEqual(as_sets(fastest_groups(graph(FORK), 1, long_children)),
                         {n: frozenset(n) for n in "ABC"})
        self.assertEqual(as_sets(fastest_groups(graph(DIAMOND), 5, self.ONES)),
                         {"A": frozenset("ABCD")})
        # Startup 10 and children of 10 seconds tie at 31 seconds, so one start wins over three.
        self.assertEqual(as_sets(fastest_groups(graph(FORK), 10, long_children)),
                         {"A": frozenset("ABC")})
        self.assertEqual(fastest_groups([], 1, {}), {})

    def test_float_rounding_does_not_break_a_tie(self):
        # Both plans need a + c plus two times 0.1. Plain float sums give 0.7000000000000001
        # for the merged plan and 0.7 for the other one.
        jobs = graph({"A": "", "C": "A", "B": "A"})
        best = fastest_groups(jobs, 0.1, {"A": 0.2, "B": 0.1, "C": 0.3})
        self.assertEqual(as_sets(best), {"A": frozenset("ABC")})

    def test_wide_fan_in_after_a_merge_lists_the_parent_once(self):
        names = [f"m{i}" for i in range(300)]
        parents = {"end": names, "root": (), **{n: ("root",) for n in names}}
        jobs = graph(parents)
        merged = merge_jobs(jobs, group_jobs(jobs))
        self.assertEqual({j.name: j.parents for j in merged}, {"root": (), "end": ("root",)})
        self.assertEqual(as_sets(group_jobs_repeatedly(jobs)), {"root": frozenset(parents)})

    def test_random_times(self):
        rng = random.Random(99)
        for _ in range(400):
            parents = random_parents(rng, rng.randint(1, 10))
            jobs = graph(parents)
            seconds = {n: rng.randint(0, 9) for n in parents}
            startup = rng.randint(0, 9)
            plain = finish_time(jobs, startup, seconds)
            self.assertEqual(plain, slow_finish(jobs, startup, seconds))
            scores = []
            for groups in (slow_only_child(parents), slow_base(parents), slow_repeated(parents, rng)):
                rank = {}
                while len(rank) < len(parents):  # a legal order for the members
                    for n in parents:
                        if n not in rank and all(p in rank for p in parents[n]):
                            rank[n] = len(rank)
                plan = {h: sorted(m, key=rank.get) for h, m in groups.items()}
                scores.append((slow_finish(merge_jobs(jobs, plan), startup, seconds), len(plan)))
            self.assertLessEqual(scores[0][0], plain)  # only children never slow the run down
            best = fastest_groups(jobs, startup, seconds)
            self.assertEqual((slow_finish(merge_jobs(jobs, best), startup, seconds), len(best)),
                             min(scores))


class CheckTests(unittest.TestCase):
    def test_bad_steps(self):
        a = Step("a", (), collect)
        bad = [
            [Job("A", (), ())],
            [Job("A", (), (a,)), Job("B", (), (a,))],
            [Job("A", (), (a,)), Job("B", (), (Step("b", ("a",), collect),))],
            [Job("A", (), (Step("x", ("y",), collect), Step("y", (), collect)))],
        ]
        for jobs in bad:
            with self.assertRaises(ValueError):
                check_jobs(jobs)
            with self.assertRaises(ValueError):
                merge_jobs(jobs, {j.name: [j.name] for j in jobs})


if __name__ == "__main__":
    unittest.main()
