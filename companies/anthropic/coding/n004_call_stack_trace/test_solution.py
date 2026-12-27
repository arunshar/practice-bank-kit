import random
import time
import unittest

from solution import (
    CollapsedRun,
    Event,
    Sample,
    Tracer,
    collapse_samples,
    compressed_trace,
    events_in_window,
    exclusive_times,
    matching_leaf_frames,
    merge_by_leaf,
    merge_stacks,
    merge_visible_frames,
    samples_to_debounced_events,
    samples_to_events,
    stack_durations,
    stacks_after_events,
    stream_debounced_events,
    stream_events,
)


def random_lines(rng, length, names="abc"):
    """A valid trace that may end with open calls."""
    lines, open_calls = [], []
    for _ in range(length):
        if open_calls and rng.random() < 0.5:
            lines.append("exit " + open_calls.pop())
        else:
            open_calls.append(rng.choice(names))
            lines.append("enter " + open_calls[-1])
    return lines


def random_samples(rng, length, names="ab", depth=4):
    """Samples that often share frames with the sample before them."""
    samples, stack, ts = [], [], 0
    for _ in range(length):
        ts += rng.randint(1, 3)
        if rng.random() < 0.6:
            stack = stack[: rng.randint(0, len(stack))]
            while len(stack) < depth and rng.random() < 0.5:
                stack = stack + [rng.choice(names)]
        samples.append(Sample(ts, tuple(stack)))
    return samples


def brute_stacks(lines):
    """Call j is open after line i when the depth never drops below its own depth."""
    depths, depth = [], 0
    for line in lines:
        depth += 1 if line.startswith("enter") else -1
        depths.append(depth)
    return [
        tuple(
            lines[j][len("enter "):]
            for j in range(i + 1)
            if lines[j].startswith("enter") and min(depths[j : i + 1]) >= depths[j]
        )
        for i in range(len(lines))
    ]


def brute_debounced(samples, n, stamp="first"):
    """List every run of samples that share the frames down to one depth, then sort."""
    found = []
    deepest = max((len(s.stack) for s in samples), default=0)
    for depth in range(deepest):
        i = 0
        while i < len(samples):
            path = tuple(samples[i].stack[: depth + 1])
            if len(path) <= depth:
                i += 1
                continue
            j = i
            while j + 1 < len(samples) and tuple(samples[j + 1].stack[: depth + 1]) == path:
                j += 1
            if j - i + 1 >= n:
                begin = i if stamp == "first" else i + n - 1
                found.append((begin, 1, depth, Event("start", samples[begin].ts, path[-1])))
                if j + 1 < len(samples):
                    found.append((j + 1, 0, -depth, Event("end", samples[j + 1].ts, path[-1])))
            i = j + 1
    return [item[3] for item in sorted(found, key=lambda item: item[:3])]


def fewest_groups(visible):
    """Try every way to cut the list into groups that fit one stack."""
    def fits(group):
        longest = max(group, key=len)
        return all(
            (not part) == (not longest) and longest[len(longest) - len(part):] == part
            for part in group
        )
    best = [0]
    for end in range(1, len(visible) + 1):
        best.append(min(best[cut] + 1 for cut in range(end) if fits(visible[cut:end])))
    return best[-1]


class TracerTest(unittest.TestCase):
    def test_every_exit_is_recorded(self):
        tracer = Tracer()
        tracer.enter("main")
        tracer.enter("load")
        tracer.exit()
        tracer.exit()
        self.assertEqual(tracer.lines, ["enter main", "enter load", "exit load", "exit main"])

    def test_exit_with_nothing_open(self):
        with self.assertRaises(ValueError):
            Tracer().exit()


class TraceTest(unittest.TestCase):
    def test_example_1(self):
        lines = ["enter main", "enter f", "exit f", "enter f", "enter f", "exit f"]
        self.assertEqual(
            stacks_after_events(lines),
            [("main",), ("main", "f"), ("main",), ("main", "f"), ("main", "f", "f"), ("main", "f")],
        )

    def test_example_2_merge(self):
        stacks = [("main",), ("main", "f"), ("main", "f"), (), (), ("main",)]
        self.assertEqual(
            merge_stacks(stacks),
            [(("main",), 1), (("main", "f"), 2), ((), 2), (("main",), 1)],
        )

    def test_empty(self):
        self.assertEqual(stacks_after_events([]), [])
        self.assertEqual(compressed_trace([]), [])
        self.assertEqual(merge_stacks([]), [])

    def test_name_with_a_space(self):
        self.assertEqual(
            stacks_after_events(["enter operator new", "exit operator new"]),
            [("operator new",), ()],
        )

    def test_bad_traces(self):
        for lines in (
            ["exit f"],
            ["enter f", "exit g"],
            ["enter f", "enter g", "exit f"],
            ["enter f", "exit f", "exit f"],
            ["enter"],
            ["enter "],
            ["enter  f"],
            ["enter f "],
            ["Enter f"],
            ["call f"],
            [""],
            [None],
        ):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                stacks_after_events(lines)

    def test_bad_stacks(self):
        for stack in ("main", None, ("a", ""), ("a", 3)):
            with self.subTest(stack=stack), self.assertRaises(ValueError):
                merge_stacks([stack])

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(300):
            lines = random_lines(rng, rng.randint(0, 14))
            want = brute_stacks(lines)
            self.assertEqual(stacks_after_events(lines), want)
            # Each line changes the depth by one, so neighbors always differ.
            self.assertEqual(compressed_trace(lines), [(stack, 1) for stack in want])

    def test_deep_recursion(self):
        depth = 3000
        lines = ["enter f"] * depth + ["exit f"] * depth
        result = stacks_after_events(lines)
        self.assertEqual(len(result[depth - 1]), depth)
        self.assertEqual(result[-1], ())


class TimedTest(unittest.TestCase):
    LOGS = [
        "main:start:0", "f:start:2", "f:end:5", "f:start:5", "f:end:6",
        "g:start:8", "g:end:8", "main:end:9",
    ]

    def test_example_3(self):
        self.assertEqual(
            stack_durations(self.LOGS),
            [(("main",), 2), (("main", "f"), 4), (("main",), 3)],
        )
        self.assertEqual(exclusive_times(self.LOGS), {"main": 5, "f": 4, "g": 0})

    def test_recursion_and_idle_time(self):
        logs = ["f:start:1", "f:start:3", "f:end:4", "f:end:7", "g:start:9", "g:end:10"]
        self.assertEqual(
            stack_durations(logs),
            [(("f",), 2), (("f", "f"), 1), (("f",), 3), ((), 2), (("g",), 1)],
        )
        self.assertEqual(exclusive_times(logs), {"f": 6, "g": 1})

    def test_open_call_and_colons(self):
        logs = ["net::send:start:4", "x:start:6"]
        self.assertEqual(stack_durations(logs), [(("net::send",), 2)])
        self.assertEqual(exclusive_times(logs), {"net::send": 2, "x": 0})
        self.assertEqual(exclusive_times([]), {})

    def test_bad_logs(self):
        for logs in (
            ["f:start"], [":start:1"], ["f:begin:1"], ["f:start:"], ["f:start:-1"],
            ["f:start:\u0663"], ["f:start:\u00b2"], ["f:end:1"], [7],
            ["f:start:3", "f:end:2"], ["f:start:1", "g:end:2"],
        ):
            with self.subTest(logs=logs):
                with self.assertRaises(ValueError):
                    stack_durations(logs)
                with self.assertRaises(ValueError):
                    exclusive_times(logs)

    def test_random_against_unit_steps(self):
        rng = random.Random(40)
        for _ in range(300):
            lines = random_lines(rng, rng.randint(1, 12))
            stamps, now = [], rng.randint(0, 3)
            for _ in lines:
                stamps.append(now)
                now += rng.randint(0, 3)
            logs = [
                f"{line.split()[1]}:{'start' if line.startswith('enter') else 'end'}:{ts}"
                for line, ts in zip(lines, stamps)
            ]
            states = brute_stacks(lines)
            units = []
            for unit in range(stamps[0], stamps[-1]):
                units.append(states[max(i for i, ts in enumerate(stamps) if ts <= unit)])
            self.assertEqual(stack_durations(logs), merge_stacks(units))
            totals = exclusive_times(logs)
            for name in "abc":
                want = sum(1 for stack in units if stack and stack[-1] == name)
                self.assertEqual(totals.get(name, 0), want)


class SamplesTest(unittest.TestCase):
    def test_example_4(self):
        samples = [
            Sample(1.0, ["main"]),
            Sample(2.0, ["main", "a", "b"]),
            Sample(3.0, ["main", "a", "c"]),
            Sample(4.0, ["main"]),
        ]
        self.assertEqual(
            samples_to_events(samples),
            [
                Event("start", 1.0, "main"),
                Event("start", 2.0, "a"), Event("start", 2.0, "b"),
                Event("end", 3.0, "b"), Event("start", 3.0, "c"),
                Event("end", 4.0, "c"), Event("end", 4.0, "a"),
            ],
        )

    def test_example_5_recursion(self):
        samples = [Sample(1, ["f"]), Sample(2, ["f", "f", "f"]), Sample(3, ["f", "f"])]
        self.assertEqual(
            samples_to_events(samples),
            [("start", 1, "f"), ("start", 2, "f"), ("start", 2, "f"), ("end", 3, "f")],
        )

    def test_same_name_under_a_new_parent_is_a_new_frame(self):
        samples = [Sample(1, ["a", "x"]), Sample(2, ["b", "x"])]
        self.assertEqual(
            samples_to_events(samples)[2:],
            [("end", 2, "x"), ("end", 2, "a"), ("start", 2, "b"), ("start", 2, "x")],
        )

    def test_empty_identical_and_live(self):
        self.assertEqual(samples_to_events([]), [])
        self.assertEqual(samples_to_events([Sample(1, [])]), [])
        samples = [Sample(1, ["a"]), Sample(2, ["a"]), Sample(3, []), Sample(4, ["a"])]
        self.assertEqual(
            samples_to_events(samples), [("start", 1, "a"), ("end", 3, "a"), ("start", 4, "a")]
        )

    def test_bad_samples(self):
        for samples in (
            [Sample(1, ["a"]), Sample(1, ["a"])],
            [Sample(2, ["a"]), Sample(1, ["a"])],
            [Sample(float("nan"), ["a"])],
            [Sample(float("inf"), ["a"])],
            [Sample(True, ["a"])],
            [Sample("1", ["a"])],
            [Sample(1, "main")],
            [Sample(1, [""])],
        ):
            with self.subTest(samples=samples):
                with self.assertRaises(ValueError):
                    samples_to_events(samples)
                with self.assertRaises(ValueError):
                    samples_to_debounced_events(samples, 1)

    def test_replay_gives_the_samples_back(self):
        rng = random.Random(5)
        for _ in range(400):
            samples = random_samples(rng, rng.randint(0, 12))
            events = samples_to_events(samples)
            self.assertEqual(events, brute_debounced(samples, 1))
            for sample in samples:
                open_calls = []
                for kind, ts, name in events:
                    if ts > sample.ts:
                        break
                    if kind == "start":
                        open_calls.append(name)
                    else:
                        self.assertEqual(open_calls.pop(), name)
                self.assertEqual(tuple(open_calls), sample.stack)

    def test_stream_answers_before_it_reads_on(self):
        pulled = []

        def source():
            for ts, stack in ((1, ["a"]), (2, ["a", "b"]), (3, ["a"])):
                pulled.append(ts)
                yield Sample(ts, stack)

        events = stream_events(source())
        self.assertEqual(next(events), ("start", 1, "a"))
        self.assertEqual(pulled, [1])
        self.assertEqual(next(events), ("start", 2, "b"))
        self.assertEqual(pulled, [1, 2])
        pulled.clear()
        events = stream_debounced_events(source(), 2)
        self.assertEqual(next(events), ("start", 1, "a"))
        self.assertEqual(pulled, [1, 2])
        self.assertEqual(list(events), [])


class DebounceTest(unittest.TestCase):
    def test_example_6_kept_parents(self):
        samples = [Sample(1, ["a", "b"]), Sample(2, ["a", "b", "c"])]
        self.assertEqual(
            samples_to_debounced_events(samples, 2), [("start", 1, "a"), ("start", 1, "b")]
        )
        self.assertEqual(
            samples_to_debounced_events(samples, 2, stamp="nth"),
            [("start", 2, "a"), ("start", 2, "b")],
        )

    def test_example_7_reset(self):
        samples = [Sample(1, ["a", "b"]), Sample(2, ["c", "b", "a"])]
        self.assertEqual(samples_to_debounced_events(samples, 2), [])
        self.assertEqual(
            samples_to_debounced_events(samples, 1),
            [
                ("start", 1, "a"), ("start", 1, "b"),
                ("end", 2, "b"), ("end", 2, "a"),
                ("start", 2, "c"), ("start", 2, "b"), ("start", 2, "a"),
            ],
        )

    def test_example_8_runs_do_not_add_up(self):
        samples = [
            Sample(1, ["m", "x"]), Sample(2, ["m", "x"]), Sample(3, ["m"]),
            Sample(4, ["m", "x"]), Sample(5, ["m", "x"]),
        ]
        self.assertEqual(samples_to_debounced_events(samples, 3), [("start", 1, "m")])
        self.assertEqual(
            samples_to_debounced_events(samples, 2),
            [("start", 1, "m"), ("start", 1, "x"), ("end", 3, "x"), ("start", 4, "x")],
        )

    def test_exactly_n_then_gone(self):
        samples = [Sample(1, ["a"]), Sample(2, ["a"]), Sample(3, [])]
        self.assertEqual(
            samples_to_debounced_events(samples, 2), [("start", 1, "a"), ("end", 3, "a")]
        )
        self.assertEqual(samples_to_debounced_events(samples, 3), [])

    def test_bad_arguments(self):
        for n in (0, -1, True, 1.0, None):
            with self.subTest(n=n):
                with self.assertRaises(ValueError):
                    samples_to_debounced_events([], n)
                with self.assertRaises(ValueError):
                    stream_debounced_events([], n)
        with self.assertRaises(ValueError):
            samples_to_debounced_events([], 2, stamp="last")

    def test_random_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(1500):
            samples = random_samples(rng, rng.randint(0, 14))
            n = rng.randint(1, 5)
            for stamp in ("first", "nth"):
                got = samples_to_debounced_events(samples, n, stamp)
                self.assertEqual(got, brute_debounced(samples, n, stamp))
                times = [event.ts for event in got]
                self.assertEqual(times, sorted(times))
                self.assertEqual(got, list(stream_debounced_events(iter(samples), n, stamp)))


class WindowTest(unittest.TestCase):
    def test_example_9(self):
        window = [Sample(7, ["main", "a"]), Sample(8, ["main", "b"])]
        self.assertEqual(
            events_in_window(window),
            (("main", "a"), [("end", 8, "a"), ("start", 8, "b")]),
        )
        self.assertEqual(events_in_window([]), ((), []))
        self.assertEqual(events_in_window([Sample(1, ["a"])]), (("a",), []))

    def test_window_matches_the_full_history(self):
        rng = random.Random(7)
        for _ in range(300):
            samples = random_samples(rng, rng.randint(1, 12))
            cut = rng.randrange(len(samples))
            window = samples[cut:]
            open_calls, events = events_in_window(window)
            self.assertEqual(open_calls, window[0].stack)
            later = [e for e in samples_to_events(samples) if e.ts > window[0].ts]
            self.assertEqual(events, later)


class LeafTest(unittest.TestCase):
    def test_matching_leaf_frames(self):
        self.assertEqual(matching_leaf_frames(["m", "a", "f", "g"], ["m", "b", "f", "g"]), 2)
        self.assertEqual(matching_leaf_frames(["a", "b"], ["a", "b", "c"]), 0)
        self.assertEqual(matching_leaf_frames(["f", "f"], ["f", "f", "f"]), 2)
        self.assertEqual(matching_leaf_frames([], ["a"]), 0)
        with self.assertRaises(ValueError):
            matching_leaf_frames("ab", ["a"])

    def test_example_10_merge_by_leaf(self):
        stacks = [["m", "a", "f", "g"], ["m", "b", "f", "g"], ["m", "g"], ["g"], ["g"]]
        self.assertEqual(
            merge_by_leaf(stacks, 2), [(("f", "g"), 2), (("m", "g"), 1), (("g",), 2)]
        )
        self.assertEqual(merge_by_leaf(stacks, 1), [(("g",), 5)])
        for k in (0, -1, True):
            with self.subTest(k=k), self.assertRaises(ValueError):
                merge_by_leaf(stacks, k)

    def test_example_11_visible_frames(self):
        visible = [["f", "g"], ["g"], ["a", "f", "g"], ["b", "g"]]
        self.assertEqual(merge_visible_frames(visible), [(("a", "f", "g"), 3), (("b", "g"), 1)])

    def test_short_capture_does_not_link_two_stacks(self):
        self.assertEqual(
            merge_visible_frames([["a", "g"], ["g"], ["b", "g"]]),
            [(("a", "g"), 2), (("b", "g"), 1)],
        )

    def test_visible_recursion_and_empty(self):
        self.assertEqual(
            merge_visible_frames([["f", "f"], ["f", "f", "f"], ["f"]]), [(("f", "f", "f"), 3)]
        )
        self.assertEqual(
            merge_visible_frames([["a", "b", "a"], ["b", "a", "b"]]),
            [(("a", "b", "a"), 1), (("b", "a", "b"), 1)],
        )
        self.assertEqual(
            merge_visible_frames([[], [], ["a"], []]), [((), 2), (("a",), 1), ((), 1)]
        )
        self.assertEqual(merge_visible_frames([]), [])

    def test_random_fewest_groups(self):
        rng = random.Random(8)
        for _ in range(500):
            visible = [
                tuple(rng.choice("ab") for _ in range(rng.randint(0, 3)))
                for _ in range(rng.randint(0, 9))
            ]
            groups = merge_visible_frames(visible)
            self.assertEqual(len(groups), fewest_groups(visible))
            position = 0
            for longest, count in groups:
                part = visible[position : position + count]
                position += count
                self.assertEqual(longest, max(part, key=len))
                for stack in part:
                    self.assertEqual(longest[len(longest) - len(stack):], stack)
            self.assertEqual(position, len(visible))


    def test_one_deep_part_and_many_short_ones(self):
        # Work that grows with depth times samples needs 100 million steps here.
        deep = ("f",) * 50_000
        visible = [deep] + [("f",)] * 2000
        began = time.perf_counter()
        self.assertEqual(merge_visible_frames(visible), [(deep, 2001)])
        self.assertLess(time.perf_counter() - began, 1.0)

    def test_equal_leaf_but_empty_between(self):
        self.assertEqual(
            merge_visible_frames([["g"], [], ["g"], ["a", "g"], ["b", "a", "g"], ["b", "g"]]),
            [(("g",), 1), ((), 1), (("b", "a", "g"), 3), (("b", "g"), 1)],
        )


class CollapseTest(unittest.TestCase):
    def test_example_12(self):
        samples = [Sample(t, ["a"]) for t in (0, 1, 2, 3, 9)] + [Sample(10, ["b"])]
        self.assertEqual(
            collapse_samples(samples, 3, 5),
            [
                CollapsedRun(("a",), 0, 2, 3), CollapsedRun(("a",), 3, 3, 1),
                CollapsedRun(("a",), 9, 9, 1), CollapsedRun(("b",), 10, 10, 1),
            ],
        )

    def test_elapsed_limit_is_inclusive(self):
        samples = [Sample(0, ["a"]), Sample(5, ["a"]), Sample(6, ["a"])]
        self.assertEqual(
            collapse_samples(samples, 9, 5), [(("a",), 0, 5, 2), (("a",), 6, 6, 1)]
        )
        self.assertEqual(len(collapse_samples(samples, 9, 0)), 3)
        self.assertEqual(collapse_samples([], 1, 0), [])

    def test_bad_arguments(self):
        for count, elapsed in ((0, 1), (True, 1), (1, -1), (1, float("nan")), (1, True)):
            with self.subTest(count=count, elapsed=elapsed), self.assertRaises(ValueError):
                collapse_samples([], count, elapsed)


if __name__ == "__main__":
    unittest.main()
