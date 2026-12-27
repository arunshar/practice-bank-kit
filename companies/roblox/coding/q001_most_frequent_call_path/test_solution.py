import random
import unittest

from solution import (
    CallPathTracker,
    longest_call_stack,
    most_called,
    most_frequent_call_path,
    most_frequent_call_path_by_thread,
    most_frequent_call_path_deepest_tie,
    most_frequent_call_path_shallowest_tie,
    most_frequent_call_path_with_count,
    most_frequent_function_by_thread,
    smallest_most_frequent_path,
    smallest_most_frequent_path_all_threads,
)

CLICK = [
    "-> main", "-> handleEvents", "-> handleClickEvent", "<- handleClickEvent",
    "-> handleClickEvent", "<- handleClickEvent", "<- handleEvents", "<- main",
]
KEY_AND_CLICK = [
    "-> main", "-> handleEvents", "-> handleKeyEvent", "<- handleKeyEvent",
    "-> handleClickEvent", "<- handleClickEvent", "-> handleClickEvent",
    "<- handleClickEvent", "-> handleKeyEvent", "<- handleKeyEvent",
    "<- handleEvents", "<- main",
]
SINGLE_LINE_FUNCTIONS = [
    most_frequent_call_path,
    most_frequent_call_path_deepest_tie,
    most_frequent_call_path_shallowest_tie,
    most_frequent_call_path_with_count,
    longest_call_stack,
]
THREAD_FUNCTIONS = [most_frequent_call_path_by_thread, most_frequent_function_by_thread]


def calls(*names):
    """Trace lines for calls that each return before the next one starts."""
    return [line for name in names for line in ("-> " + name, "<- " + name)]


def as_text(entries):
    return "\n".join([str(len(entries))] + list(entries)) + "\n"


# ---- brute force: list every path in full, then rank the distinct ones ----

def brute_paths(events):
    """events holds (thread, is_enter, name). Return (thread, path) for each enter."""
    stacks, found = {}, []
    for thread, is_enter, name in events:
        stack = stacks.setdefault(thread, [])
        if is_enter:
            stack.append(name)
            found.append((thread, tuple(stack)))
        else:
            assert stack.pop() == name
    return found


def brute_best(items, extra_key):
    """The winner by count, then extra_key, then the position of its last occurrence.

    A path reaches its final count at its last occurrence, so among paths with
    equal counts the earliest last occurrence is the first to reach that count.
    """
    if not items:
        return None
    return min(
        set(items),
        key=lambda p: (-items.count(p), extra_key(p),
                       max(i for i, q in enumerate(items) if q == p)),
    )


def random_events(rng, threads, steps, names, close):
    stacks = {t: [] for t in threads}
    events = []
    for _ in range(steps):
        thread = rng.choice(threads)
        stack = stacks[thread]
        if stack and (rng.random() < 0.5 or len(stack) == 4):
            events.append((thread, False, stack.pop()))
        else:
            name = rng.choice(names)
            stack.append(name)
            events.append((thread, True, name))
    if close:
        for thread in threads:
            while stacks[thread]:
                events.append((thread, False, stacks[thread].pop()))
    return events


class SourceExamples(unittest.TestCase):
    def test_part1_click(self):
        self.assertEqual(most_frequent_call_path(CLICK), "main->handleEvents->handleClickEvent")

    def test_part1_empty(self):
        self.assertEqual(most_frequent_call_path([]), "")

    def test_part1_all_tied(self):
        traces = ["-> A", "-> B", "<- B", "-> C", "<- C", "<- A"]
        self.assertEqual(most_frequent_call_path(traces), "A")

    def test_part2_deeper(self):
        traces = ["-> A", "-> B", "<- B", "<- A"]
        self.assertEqual(most_frequent_call_path_deepest_tie(traces), "A->B")

    def test_part2_same_depth(self):
        self.assertEqual(
            most_frequent_call_path_deepest_tie(KEY_AND_CLICK),
            "main->handleEvents->handleClickEvent",
        )

    def test_part3(self):
        traces = [
            "0 -> main", "1 -> func_2", "0 -> func_1", "0 <- func_1",
            "1 -> func_3", "1 <- func_3", "1 <- func_2", "0 <- main",
        ]
        self.assertEqual(
            most_frequent_call_path_by_thread(traces),
            {"0": "main->func_1", "1": "func_2->func_3"},
        )

    def test_with_count(self):
        traces = ["-> main", "-> child", "<- child", "-> child", "<- child", "<- main"]
        self.assertEqual(most_frequent_call_path_with_count(traces), ("main->child", 2))

    def test_longest(self):
        traces = ["-> A", "-> B", "-> C", "<- C", "<- B", "<- A"]
        self.assertEqual(longest_call_stack(traces), "A->B->C")

    def test_function_by_thread(self):
        traces = ["0 -> A", "0 -> B", "0 <- B", "0 -> B", "0 <- B", "0 <- A"]
        self.assertEqual(most_frequent_function_by_thread(traces), {"0": "B"})

    def test_start_end_single(self):
        text = as_text([
            "START main", "START parse", "END parse", "START parse",
            "END parse", "START render", "END render", "END main",
        ])
        self.assertEqual(smallest_most_frequent_path(text), "main->parse")

    def test_start_end_threads(self):
        text = as_text([
            "START t1 main", "START t2 worker", "START t1 parse", "END t1 parse",
            "START t2 task", "END t2 task", "START t1 parse", "END t1 parse",
            "END t1 main", "END t2 worker",
        ])
        self.assertEqual(smallest_most_frequent_path_all_threads(text), "main->parse")


class TieRules(unittest.TestCase):
    def test_first_to_reach_is_not_first_seen(self):
        # A is seen first, but B reaches the count 2 first.
        traces = calls("A", "B", "B", "A")
        self.assertEqual(most_frequent_call_path(traces), "B")

    def test_an_early_lead_does_not_matter(self):
        # A reaches 2 first, but B is the first to reach the final top count 3.
        traces = calls("A", "A", "B", "B", "B", "A")
        self.assertEqual(most_frequent_call_path(traces), "B")

    def test_count_beats_depth(self):
        traces = ["-> A", "-> B", "<- B", "<- A"] + calls("A")
        self.assertEqual(most_frequent_call_path_deepest_tie(traces), "A")

    def test_three_rules_differ(self):
        # x, x->y and z all occur twice, and z gets there first.
        once = ["-> x", "-> y", "<- y", "<- x"]
        traces = calls("z", "z") + once + once
        self.assertEqual(most_frequent_call_path(traces), "z")
        self.assertEqual(most_frequent_call_path_deepest_tie(traces), "x->y")
        self.assertEqual(most_frequent_call_path_shallowest_tie(traces), "z")

    def test_shallower_wins_late(self):
        # a->b reaches 2 before c does, but c is shallower.
        traces = ["-> a", "-> b", "<- b", "-> b", "<- b", "<- a"] + calls("c", "c")
        self.assertEqual(most_frequent_call_path(traces), "a->b")
        self.assertEqual(most_frequent_call_path_shallowest_tie(traces), "c")

    def test_longest_tie_goes_to_the_first(self):
        traces = ["-> r", "-> b", "<- b", "-> a", "<- a", "<- r"]
        self.assertEqual(longest_call_stack(traces), "r->b")

    def test_function_by_thread_tie(self):
        traces = ["7 " + line for line in calls("A", "B", "B", "A")]
        self.assertEqual(most_frequent_function_by_thread(traces), {"7": "B"})

    def test_most_called_tie_uses_first_enter(self):
        logs = ["> A", "< A", "> B", "< B", "> B", "< B", "> A", "< A"]
        self.assertEqual(most_called(logs), "A")

    def test_lexicographic_ties(self):
        text = as_text(["START b", "END b", "START a", "START c", "END c", "END a"])
        self.assertEqual(smallest_most_frequent_path(text), "a")
        # a is entered once, while a->z and b are entered twice.
        text = as_text([
            "START b", "END b", "START b", "END b",
            "START a", "START z", "END z", "START z", "END z", "END a",
        ])
        self.assertEqual(smallest_most_frequent_path(text), "a->z")
        # Uppercase letters come before "_", and "_" comes before lowercase letters.
        text = as_text(["START a", "END a", "START _", "END _", "START Z", "END Z"])
        self.assertEqual(smallest_most_frequent_path(text), "Z")

    def test_lexicographic_compares_name_by_name(self):
        # As plain text "a!" sorts before "a->b", but the name "a" sorts before "a!".
        text = as_text([
            "START 1 a!", "END 1 a!", "START 1 a!", "END 1 a!",
            "START 1 a", "START 1 b", "END 1 b", "START 1 b", "END 1 b", "END 1 a",
        ])
        self.assertEqual(smallest_most_frequent_path_all_threads(text), "a->b")


class Adversarial(unittest.TestCase):
    def test_only_plain_whitespace_separates_fields(self):
        # U+00A0 and U+3000 are not plain spaces, so they belong to the name.
        text = "1\r\nSTART\t1  a\u00a0b\r\n"
        self.assertEqual(smallest_most_frequent_path_all_threads(text), "a\u00a0b")
        self.assertEqual(smallest_most_frequent_path_all_threads("1\nSTART 1 a\u3000"), "a\u3000")

    def test_zero_and_negative_labels(self):
        self.assertEqual(most_frequent_call_path(calls("0", "00", "00")), "00")
        text = as_text(["START -1 0", "START 0 -1", "END -1 0", "END 0 -1"])
        self.assertEqual(smallest_most_frequent_path_all_threads(text), "-1")

    def test_newest_path_can_win_the_lexicographic_tie(self):
        # The last new path is the answer, and its parent is entered once only.
        text = as_text(["START b", "END b", "START b", "END b", "START a", "START c", "END c",
                        "START c", "END c", "START b", "END b", "START b", "END b", "END a"])
        self.assertEqual(smallest_most_frequent_path(text), "a->b")

    def test_deeper_tie_after_a_shallow_lead(self):
        traces = calls("z", "z", "z") + ["-> a", "-> b"] + ["<- b", "-> b"] * 2
        self.assertEqual(most_frequent_call_path(traces), "z")
        self.assertEqual(most_frequent_call_path_deepest_tie(traces), "a->b")


class Behaviour(unittest.TestCase):
    def test_empty_inputs(self):
        self.assertEqual(most_frequent_call_path_deepest_tie([]), "")
        self.assertEqual(most_frequent_call_path_shallowest_tie([]), "")
        self.assertEqual(most_frequent_call_path_with_count([]), ("", 0))
        self.assertEqual(longest_call_stack([]), "")
        self.assertEqual(most_called([]), "")
        self.assertEqual(most_frequent_call_path_by_thread([]), {})
        self.assertEqual(most_frequent_function_by_thread([]), {})
        self.assertEqual(smallest_most_frequent_path("0\n"), "")
        self.assertEqual(smallest_most_frequent_path_all_threads("0"), "")

    def test_most_called_with_exits_only(self):
        self.assertEqual(most_called(["< A"]), "")

    def test_spacing(self):
        self.assertEqual(most_frequent_call_path(["->a", "->b", "<-b", "  ->  b\n", "<-\tb"]), "a->b")
        self.assertEqual(most_frequent_call_path_by_thread(["12 ->w", " 12 -> v "]), {"12": "w->v"})
        self.assertEqual(most_called([">f", "<f"]), "f")

    def test_recursion_gives_different_paths(self):
        traces = ["-> f", "-> f", "-> f", "<- f", "<- f", "<- f"]
        self.assertEqual(most_frequent_call_path_with_count(traces), ("f->f->f", 1))
        threaded = ["3 " + line for line in traces]
        self.assertEqual(most_frequent_function_by_thread(threaded), {"3": "f"})

    def test_same_leaf_under_different_parents(self):
        traces = ["-> a", "-> x", "<- x", "<- a", "-> b", "-> x", "<- x", "<- b"] + calls("c", "c")
        self.assertEqual(most_frequent_call_path_deepest_tie(traces), "c")

    def test_joined_names_do_not_collide(self):
        # a->bc and ab->c would share a key if the names were glued together.
        traces = ["-> a", "-> bc", "<- bc", "<- a", "-> ab", "-> c", "<- c", "<- ab"]
        self.assertEqual(most_frequent_call_path_with_count(traces), ("a->bc", 1))

    def test_calls_still_open_at_the_end(self):
        self.assertEqual(most_frequent_call_path_deepest_tie(["-> a", "-> b"]), "a->b")
        self.assertEqual(smallest_most_frequent_path("2\nSTART a\nSTART b"), "a")

    def test_ids_are_kept_as_written(self):
        self.assertEqual(
            most_frequent_call_path_by_thread(["0 -> a", "00 -> b"]), {"0": "a", "00": "b"}
        )

    def test_equal_paths_in_two_threads_add_up(self):
        text = as_text(["START 1 m", "START 2 m", "START 1 a", "END 1 a", "END 2 m", "END 1 m"])
        self.assertEqual(smallest_most_frequent_path_all_threads(text), "m")

    def test_tracker_reports_at_any_time(self):
        tracker = CallPathTracker("deeper")
        self.assertEqual((tracker.best_path(), tracker.best_count()), ("", 0))
        tracker.enter("a")
        tracker.enter("b")
        self.assertEqual((tracker.best_path(), tracker.best_count()), ("a->b", 1))
        tracker.exit("b")
        tracker.exit("a")
        tracker.enter("a")
        self.assertEqual((tracker.best_path(), tracker.best_count()), ("a", 2))

    def test_trackers_are_independent(self):
        one, two = CallPathTracker(), CallPathTracker()
        one.enter("a")
        two.enter("b")
        self.assertEqual((one.best_path(), two.best_path()), ("a", "b"))


class BadInput(unittest.TestCase):
    def test_bad_lines(self):
        for line in ["", "main", "-> ", "->", "=> a", "-> a b", "-> a-b", "0 -> a", "-> caf\u00e9", "-> \u0663"]:
            for function in SINGLE_LINE_FUNCTIONS:
                with self.subTest(line=line, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([line])

    def test_bad_threaded_lines(self):
        for line in ["", "-> a", "-1 -> a", "x -> a", "0-> a", "0 a", "0 -> ", "\u0663 -> a"]:
            for function in THREAD_FUNCTIONS:
                with self.subTest(line=line, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([line])

    def test_bad_short_lines(self):
        for line in ["-> a", "<- a", "a", ">", "> a b"]:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    most_called([line])

    def test_mismatched_returns(self):
        for traces in (["<- a"], ["-> a", "<- b"], ["-> a", "<- a", "<- a"], ["-> a", "-> b", "<- a"]):
            for function in SINGLE_LINE_FUNCTIONS:
                with self.subTest(traces=traces, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(traces)

    def test_return_in_the_wrong_thread(self):
        for function in THREAD_FUNCTIONS:
            with self.assertRaises(ValueError):
                function(["0 -> a", "1 <- a"])
        with self.assertRaises(ValueError):
            smallest_most_frequent_path_all_threads("2\nSTART 0 a\nEND 1 a")

    def test_bad_start_end_text(self):
        for text in ["", "x", "-1", "\u0661\nSTART a", "2\nSTART a", "1\nSTART a\nEND a",
                     "1\nBEGIN a", "1\nSTART", "1\nSTART a b", "1\nSTART a-b", "1\nEND a"]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    smallest_most_frequent_path(text)
        for text in ["1\nSTART a", "1\nBEGIN 0 a", "1\nSTART 0 a b", "1\nEND 0 a"]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    smallest_most_frequent_path_all_threads(text)

    def test_tracker_arguments(self):
        with self.assertRaises(ValueError):
            CallPathTracker("random")
        for name in ["", "a b", "a->b", "a\n"]:
            with self.assertRaises(ValueError):
                CallPathTracker().enter(name)


class AgainstBruteForce(unittest.TestCase):
    def test_random_single_thread(self):
        rng = random.Random(1)
        for _ in range(1500):
            events = random_events(rng, ["0"], rng.randint(0, 24), ["a", "b", "ab"], rng.random() < 0.5)
            traces = [("-> " if enter else "<- ") + name for _, enter, name in events]
            paths = [path for _, path in brute_paths(events)]

            def expected(extra_key):
                return "->".join(brute_best(paths, extra_key) or ())

            self.assertEqual(most_frequent_call_path(traces), expected(lambda p: 0))
            self.assertEqual(most_frequent_call_path_deepest_tie(traces), expected(lambda p: -len(p)))
            self.assertEqual(most_frequent_call_path_shallowest_tie(traces), expected(len))
            deepest = max(paths, key=len, default=())  # max keeps the first maximum
            self.assertEqual(longest_call_stack(traces), "->".join(deepest))
            text = as_text([("START " if enter else "END ") + name for _, enter, name in events])
            self.assertEqual(smallest_most_frequent_path(text), expected(lambda p: p))
            logs = [("> " if enter else "< ") + name for _, enter, name in events]
            names = [path[-1] for path in paths]
            first_max = min(set(names), key=lambda n: (-names.count(n), names.index(n)), default="")
            self.assertEqual(most_called(logs), first_max)

    def test_random_threads(self):
        rng = random.Random(2)
        for _ in range(1000):
            events = random_events(rng, ["0", "1", "12"], rng.randint(0, 36), ["a", "b", "c"], True)
            found = brute_paths(events)
            traces = [f"{t} {'->' if enter else '<-'} {name}" for t, enter, name in events]
            by_path, by_name = {}, {}
            for thread in {t for t, _ in found}:
                paths = [path for t, path in found if t == thread]
                by_path[thread] = "->".join(brute_best(paths, lambda p: -len(p)))
                by_name[thread] = brute_best([path[-1] for path in paths], lambda n: 0)
            self.assertEqual(most_frequent_call_path_by_thread(traces), by_path)
            self.assertEqual(most_frequent_function_by_thread(traces), by_name)
            text = as_text([f"{'START' if enter else 'END'} t{t} {name}" for t, enter, name in events])
            best = brute_best([path for _, path in found], lambda p: p)
            self.assertEqual(smallest_most_frequent_path_all_threads(text), "->".join(best or ()))


class DeepTrace(unittest.TestCase):
    def test_100000_nested_calls(self):
        depth = 100_000
        traces = ["-> f"] * depth + ["<- f"] * depth
        whole = "->".join(["f"] * depth)
        self.assertEqual(most_frequent_call_path(traces), "f")
        self.assertEqual(most_frequent_call_path_deepest_tie(traces), whole)
        self.assertEqual(longest_call_stack(traces), whole)
        self.assertEqual(most_frequent_call_path_by_thread(["5 " + t for t in traces]), {"5": whole})
        self.assertEqual(smallest_most_frequent_path(as_text(["START f"] * depth + ["END f"] * depth)), "f")


if __name__ == "__main__":
    unittest.main()
