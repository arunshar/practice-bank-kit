import asyncio
import json
import os
import random
import tempfile
import unittest

from solution import (
    AsyncResumableFileIterator,
    AsyncResumableIterator,
    NestedIterator,
    PartsIterator,
    Resumable2DIterator,
    Resumable3DIterator,
    ResumableFileIterator,
    ResumableIterator,
    ResumableListIterator,
)


def flatten(data, depth):
    """Brute force for a fixed depth: build the whole answer as one list."""
    if depth == 1:
        return list(data)
    return [x for part in data for x in flatten(part, depth - 1)]


def flatten_nested(data):
    """Brute force for a nested list of small depth."""
    out = []
    for x in data:
        out.extend(flatten_nested(x) if isinstance(x, list) else [x])
    return out


def replace_ints(state, value):
    """Copy a JSON state and put value in the place of every integer."""
    if isinstance(state, int):
        return value
    if isinstance(state, list):
        return [replace_ints(x, value) for x in state]
    if isinstance(state, dict):
        return {k: replace_ints(v, value) for k, v in state.items()}
    return state


def take(iterator, count):
    return [next(iterator) for _ in range(count)]


def random_data(rng, depth):
    size = rng.choice([0, 0, 1, 2, 3])
    if depth == 1:
        return [rng.choice([None, 0, 1, "a", ""]) for _ in range(size)]
    return [random_data(rng, depth - 1) for _ in range(size)]


def random_nested(rng, depth):
    return [
        random_nested(rng, depth - 1) if depth and rng.random() < 0.5
        else rng.randrange(100)
        for _ in range(rng.randrange(4))
    ]


def list_parts(parts):
    return PartsIterator(len(parts), lambda i: ResumableListIterator(parts[i]))


class ResumeChecks(unittest.TestCase):
    def check_all_positions(self, make, expected):
        """Save at every position and resume in a new and in the old object."""
        source = make()
        self.assertIsInstance(source.get_state(), dict)
        states = [json.dumps(source.get_state())]
        for value in expected:
            self.assertEqual(next(source), value)
            states.append(json.dumps(source.get_state()))
        for _ in range(2):
            with self.assertRaises(StopIteration):
                next(source)
        states.append(json.dumps(source.get_state()))
        for k, text in enumerate(states):
            fresh = make()
            fresh.set_state(json.loads(text))
            self.assertEqual(list(fresh), expected[k:])
            source.set_state(json.loads(text))
            self.assertEqual(list(source), expected[k:])


class TestBase(unittest.TestCase):
    def test_base_is_abstract(self):
        with self.assertRaises(TypeError):
            ResumableIterator()

    def test_partial_subclass_is_abstract(self):
        class NoState(ResumableIterator):
            def __next__(self):
                raise StopIteration

        with self.assertRaises(TypeError):
            NoState()

    def test_all_share_the_interface(self):
        for it in (ResumableListIterator([]), Resumable2DIterator([]), Resumable3DIterator([]),
                   list_parts([]), NestedIterator([])):
            self.assertIsInstance(it, ResumableIterator)
            self.assertIs(iter(it), it)


class TestSourceExamples(unittest.TestCase):
    """The examples and test cases that the question page shows."""

    def test_list_saved_after_two_items(self):
        it = ResumableListIterator(["a", "b", "c", "d", "e"])
        self.assertEqual(take(it, 2), ["a", "b"])
        state = it.get_state()
        self.assertEqual(state, {"index": 2, "total_items": 5})
        self.assertEqual(next(it), "c")
        it.set_state(state)
        self.assertEqual(list(it), ["c", "d", "e"])

    def test_list_contract(self):
        it = ResumableListIterator([1, 2, 3])
        self.assertIsInstance(it.get_state(), dict)
        json.dumps(it.get_state())
        next(it)
        state = it.get_state()
        next(it)
        it.set_state(state)
        self.assertEqual(next(it), 2)
        first = ResumableListIterator([10, 20, 30, 40])
        self.assertEqual(take(first, 2), [10, 20])
        second = ResumableListIterator([10, 20, 30, 40])
        second.set_state(first.get_state())
        self.assertEqual(take(second, 2), [30, 40])

    def test_rows_saved_between_lists(self):
        for data, count, rest in (
            ([[1, 2, 3], [], [4, 5], [6]], 3, [4, 5, 6]),
            ([[1], [2], [3]], 1, [2, 3]),
            ([[1], [2, 3, 4, 5], [6, 7]], 3, [4, 5, 6, 7]),
            ([[1, 2], [3, 4]], 2, [3, 4]),
        ):
            it = Resumable2DIterator(data)
            take(it, count)
            state = it.get_state()
            next(it)
            it.set_state(state)
            self.assertEqual(list(it), rest)

    def test_rows_edge_cases(self):
        for data, expected in (
            ([[1, 2], [3, 4]], [1, 2, 3, 4]), ([[], [1], []], [1]), ([[], [], []], []),
            ([[1]], [1]), ([[1, 2, 3]], [1, 2, 3]), ([[1], [2], [3]], [1, 2, 3]),
            ([[], [1, 2], []], [1, 2]),
        ):
            self.assertEqual(list(Resumable2DIterator(data)), expected)

    def test_three_levels(self):
        it = Resumable3DIterator([[[1, 2], [3]], [[], [4, 5, 6]], [[7]]])
        self.assertEqual(take(it, 3), [1, 2, 3])
        state = it.get_state()
        self.assertEqual(next(it), 4)
        it.set_state(state)
        self.assertEqual(list(it), [4, 5, 6, 7])


class TestBankExamples(unittest.TestCase):
    def test_finished_iterator_can_go_back(self):
        it = ResumableListIterator([10, 20, 30])
        self.assertEqual(next(it), 10)
        state = it.get_state()
        self.assertEqual(take(it, 2), [20, 30])
        with self.assertRaises(StopIteration):
            next(it)
        it.set_state(state)
        self.assertEqual(next(it), 20)

    def test_new_object_over_rows_with_gaps(self):
        matrix = [[], [1, 2], [], [], [3]]
        a = Resumable2DIterator(matrix)
        self.assertEqual(take(a, 2), [1, 2])
        b = Resumable2DIterator(matrix)
        b.set_state(a.get_state())
        self.assertEqual(list(b), [3])
        self.assertEqual(list(a), [3])

    def test_empty_matrices(self):
        cube = [[[1], [2, 3]], [], [[]], [[4]]]
        self.assertEqual(list(Resumable3DIterator(cube)), [1, 2, 3, 4])
        self.assertEqual(list(Resumable3DIterator([])), [])

    def test_variant_2_example(self):
        self.assertEqual(
            list(NestedIterator([1, [2, [3, []]], [], 4])), [1, 2, 3, 4])


class TestRules(ResumeChecks):
    def test_every_position_with_empty_parts(self):
        self.check_all_positions(lambda: ResumableListIterator([]), [])
        self.check_all_positions(lambda: ResumableListIterator([None, 0, None]),
                                 [None, 0, None])
        matrix = [[], [], [1], [], [2, 3], []]
        self.check_all_positions(lambda: Resumable2DIterator(matrix), [1, 2, 3])
        self.check_all_positions(lambda: list_parts(matrix), [1, 2, 3])
        cube = [[], [[]], [[], [1, 2], []], [[], []], [[3]], []]
        self.check_all_positions(lambda: Resumable3DIterator(cube), [1, 2, 3])
        nested = [[], [[[]], 1], [[2], 3], [[]]]
        self.check_all_positions(lambda: NestedIterator(nested), [1, 2, 3])

    def test_get_state_does_not_move(self):
        it = Resumable2DIterator([[1], [2]])
        self.assertEqual(it.get_state(), it.get_state())
        self.assertEqual(next(it), 1)
        it.get_state()
        self.assertEqual(next(it), 2)

    def test_saved_state_is_independent(self):
        for it in (Resumable3DIterator([[[1, 2], [3]], [[4]]]),
                   NestedIterator([[[1, 2], [3]], [[4]]])):
            next(it)
            state = it.get_state()
            before = json.dumps(state)
            self.assertEqual(list(it), [2, 3, 4])
            self.assertEqual(json.dumps(state), before)
            for _ in range(2):  # one state can be used many times
                it.set_state(state)
                self.assertEqual(list(it), [2, 3, 4])
            self.assertEqual(json.dumps(state), before)

    def test_a_list_of_another_size_is_refused(self):
        items = [1, 2, 3]
        it = ResumableListIterator(items)
        state = it.get_state()
        next(it)
        items.append(4)
        with self.assertRaises(ValueError):
            it.set_state(state)
        self.assertEqual(list(it), [2, 3, 4])

    def test_items_added_to_the_last_part(self):
        matrix = [[1], [2]]
        it = Resumable2DIterator(matrix)
        take(it, 2)
        before_end = it.get_state()
        self.assertEqual(list(it), [])
        finished = it.get_state()
        matrix[-1].append(3)
        it.set_state(before_end)
        self.assertEqual(list(it), [3])
        it.set_state(finished)  # this state already points past the last part
        self.assertEqual(list(it), [])

    def test_failed_open_during_a_resume_keeps_the_position(self):
        broken = []

        def open_part(i):
            if i in broken:
                raise OSError("not ready")
            return ResumableListIterator([10 * i, 10 * i + 1])

        it = PartsIterator(3, open_part)
        take(it, 3)
        state = it.get_state()
        start = PartsIterator(3, open_part)
        next(start)
        it.set_state(start.get_state())
        broken.append(1)
        with self.assertRaises(OSError):
            it.set_state(state)
        broken.clear()
        self.assertEqual(list(it), [1, 10, 11, 20, 21])

    def test_loop_continues_and_state_in_body_is_after_the_item(self):
        it = Resumable2DIterator([[1, 2], [3, 4]])
        for value in it:
            if value == 2:
                state = it.get_state()
                break
        self.assertEqual(list(it), [3, 4])
        it.set_state(state)
        self.assertEqual(list(it), [3, 4])

    def test_two_iterators_do_not_share_a_position(self):
        matrix = [[1, 2], [3]]
        a, b = Resumable2DIterator(matrix), Resumable2DIterator(matrix)
        take(a, 2)
        self.assertEqual(next(b), 1)
        self.assertEqual(next(a), 3)

    def test_items_that_are_containers_are_kept_whole(self):
        self.assertEqual(list(ResumableListIterator([[1], [2]])), [[1], [2]])
        self.assertEqual(list(Resumable2DIterator([[[1], "ab"]])), [[1], "ab"])
        self.assertEqual(list(NestedIterator([(1, 2), ["ab"]])),
                         [(1, 2), "ab"])

    def test_large_state_stays_small(self):
        it = Resumable2DIterator([list(range(1000)) for _ in range(100)])
        take(it, 50_500)
        self.assertLess(len(json.dumps(it.get_state())), 200)


class TestBadStates(unittest.TestCase):
    MAKERS = [
        lambda: ResumableListIterator([7, 8, 9]),
        lambda: Resumable2DIterator([[7, 8], [9]]),
        lambda: Resumable3DIterator([[[7, 8]], [[9]]]),
        lambda: list_parts([[7, 8], [9]]),
        lambda: NestedIterator([[7, 8], 9]),
    ]

    def assert_rejected(self, make, state):
        it = make()
        next(it)
        with self.assertRaises(ValueError, msg=repr(state)):
            it.set_state(state)
        self.assertEqual(list(it), [8, 9])  # the old position is kept

    def test_wrong_types(self):
        for make in self.MAKERS:
            for state in (None, "0", 1.0, 0, [], {}, [None], True, [0, 0], {"other": 0}):
                self.assert_rejected(make, state)

    def test_wrong_keys(self):
        for state in ({"index": 1}, {"total_items": 3}, {"index": 1, "total_items": 3, "x": 0}):
            self.assert_rejected(self.MAKERS[0], state)

    def test_bad_indices_inside_a_real_state(self):
        for make in self.MAKERS:
            for count in range(4):
                it = make()
                take(it, count)
                state = it.get_state()
                for bad in (-1, True, 1000, 0.0, "1"):
                    self.assert_rejected(make, replace_ints(state, bad))

    def test_state_from_larger_data(self):
        cases = [
            (lambda: ResumableListIterator([7, 8, 9, 1]), 1, self.MAKERS[0]),
            (lambda: ResumableListIterator([7, 8, 9, 1]), 4, self.MAKERS[0]),
            (lambda: Resumable2DIterator([[7, 8], [9, 1, 2]]), 5, self.MAKERS[1]),
            (lambda: Resumable2DIterator([[7], [8], [9], [1]]), 4, self.MAKERS[1]),
            (lambda: Resumable3DIterator([[[7, 8]], [[9, 1, 2]]]), 5, self.MAKERS[2]),
            (lambda: NestedIterator([[7, 8, 9, 1], 9]), 4, self.MAKERS[4]),
            # These states are open in the first part that the small data lacks.
            (lambda: Resumable2DIterator([[7, 8], [9], [1, 2]]), 4, self.MAKERS[1]),
            (lambda: Resumable3DIterator([[[7, 8]], [[9]], [[1, 2]]]), 4,
             self.MAKERS[2]),
            (lambda: list_parts([[7, 8], [9], [1, 2]]), 4, self.MAKERS[3]),
            (lambda: NestedIterator([[7, 8], 9, [1, 2]]), 4, self.MAKERS[4]),
        ]
        for make_large, count, make_small in cases:
            large = make_large()
            take(large, count)
            self.assert_rejected(make_small, large.get_state())

    def test_one_past_the_end_in_one_dimension(self):
        source = ResumableListIterator([1, 2, 3, 4])
        take(source, 4)
        target = ResumableListIterator([1, 2, 3, 4])
        target.set_state(source.get_state())
        self.assertEqual(list(target), [])
        with self.assertRaises(ValueError):
            ResumableListIterator([1, 2, 3]).set_state(source.get_state())

    def test_only_real_positions_are_accepted_in_three_levels(self):
        cube = [[[1, 2], []], [], [[3]]]
        accepted = []
        for outer in range(-1, 5):
            for middle in range(-1, 4):
                for inner in range(-1, 4):
                    state = {"outer_index": outer, "middle_index": middle, "inner_index": inner}
                    it = Resumable3DIterator(cube)
                    take(it, 2)
                    try:
                        it.set_state(state)
                    except ValueError:
                        self.assertEqual(list(it), [3])  # the old position is kept
                    else:
                        accepted.append(((outer, middle, inner), list(it)))
        self.assertEqual(accepted, [
            ((0, 0, 0), [1, 2, 3]), ((0, 0, 1), [2, 3]), ((0, 0, 2), [3]), ((0, 1, 0), [3]),
            ((0, 2, 0), [3]), ((1, 0, 0), [3]), ((2, 0, 0), [3]), ((2, 0, 1), []),
            ((2, 1, 0), []), ((3, 0, 0), []),
        ])

    def test_path_of_a_nested_state_must_be_a_list_with_an_index(self):
        for path in ([], None, 0, "0", {"0": 0}):
            self.assert_rejected(self.MAKERS[4], {"path": path})

    def test_state_that_enters_a_plain_value(self):
        source = NestedIterator([5, [6, 7]])
        take(source, 2)
        with self.assertRaises(ValueError):
            NestedIterator([5, 6]).set_state(source.get_state())


class TestParts(unittest.TestCase):
    def setUp(self):
        self.opened = []

    def make(self):
        parts = [[1, 2], [], [3, 4], [5]]

        def open_part(i):
            self.opened.append(i)
            return ResumableListIterator(parts[i])

        return PartsIterator(len(parts), open_part)

    def test_parts_open_on_demand_and_once(self):
        it = self.make()
        it.get_state()
        self.assertEqual(self.opened, [])
        take(it, 2)
        self.assertEqual(self.opened, [0])
        next(it)
        self.assertEqual(self.opened, [0, 1, 2])
        self.assertEqual(list(it), [4, 5])
        self.assertEqual(self.opened, [0, 1, 2, 3])

    def test_resume_skips_earlier_parts(self):
        it = self.make()
        take(it, 3)
        state = it.get_state()
        self.opened.clear()
        resumed = self.make()
        resumed.set_state(state)
        self.assertEqual(next(resumed), 4)
        self.assertEqual(self.opened, [2])

    def test_parts_can_hold_other_iterators(self):
        data = [[[1], [2]], [[3, 4]]]
        it = PartsIterator(2, lambda i: Resumable2DIterator(data[i]))
        self.assertEqual(list(it), [1, 2, 3, 4])

    def test_failed_open_keeps_the_position(self):
        fail = [True]

        def open_part(i):
            if i == 1 and fail[0]:
                raise OSError("not ready")
            return ResumableListIterator([i])

        it = PartsIterator(3, open_part)
        self.assertEqual(next(it), 0)
        with self.assertRaises(OSError):
            next(it)
        fail[0] = False
        self.assertEqual(list(it), [1, 2])

    def test_part_count_is_validated(self):
        for bad in (-1, True, 1.0, "2", None):
            with self.assertRaises(ValueError):
                PartsIterator(bad, lambda i: ResumableListIterator([]))
        self.assertEqual(list(PartsIterator(0, lambda i: 1 // 0)), [])


class FileCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "data.txt")

    def write(self, content):
        with open(self.path, "wb") as file:
            file.write(content)

    def reader(self, kind=ResumableFileIterator):
        it = kind(self.path)
        if kind is ResumableFileIterator:
            self.addCleanup(it.close)
        return it


class TestFile(FileCase, ResumeChecks):
    """The reported file variant. Its state is a byte offset."""

    def test_every_position(self):
        for content, lines in (
            (b"", []),
            (b"\n", [""]),
            (b"one", ["one"]),
            (b"one\ntwo\n", ["one", "two"]),
            (b"one\n\n\ntwo", ["one", "", "", "two"]),
            ("h\u00e9\n\u65e5\u672c\nz\n".encode(), ["h\u00e9", "\u65e5\u672c", "z"]),
            (b"a\r\nb\n", ["a\r", "b"]),
        ):
            with self.subTest(content=content):
                self.write(content)
                self.check_all_positions(self.reader, lines)

    def test_the_state_counts_bytes(self):
        self.write("h\u00e9\nb\n".encode())
        it = self.reader()
        self.assertEqual(next(it), "h\u00e9")
        self.assertEqual(it.get_state(), {"offset": 4})

    def test_close_keeps_the_position(self):
        self.write(b"a\nb\nc\n")
        it = self.reader()
        it.close()
        self.assertEqual(next(it), "a")
        it.close()
        it.close()
        self.assertEqual(list(it), ["b", "c"])

    def test_bad_states_keep_the_position(self):
        self.write(b"ab\ncd\nef")
        it = self.reader()
        next(it)
        for offset in (-1, 1, 2, 4, 5, 7, 9, True, 3.0, "3", None):
            with self.assertRaises(ValueError, msg=repr(offset)):
                it.set_state({"offset": offset})
        for state in (None, 3, {}, {"index": 3}, {"offset": 3, "x": 1}):
            with self.assertRaises(ValueError, msg=repr(state)):
                it.set_state(state)
        self.assertEqual(list(it), ["cd", "ef"])
        for offset, rest in ((0, ["ab", "cd", "ef"]), (3, ["cd", "ef"]), (6, ["ef"]), (8, [])):
            it.set_state({"offset": offset})
            self.assertEqual(list(it), rest)

    def test_bad_bytes_do_not_skip_a_line(self):
        self.write(b"a\n\xff\nb\n")
        it = self.reader()
        self.assertEqual(next(it), "a")
        for _ in range(2):
            with self.assertRaises(UnicodeDecodeError):
                next(it)
        self.assertEqual(it.get_state(), {"offset": 2})

    def test_missing_file(self):
        it = self.reader()
        with self.assertRaises(FileNotFoundError):
            next(it)
        self.write(b"a\n")
        self.assertEqual(list(it), ["a"])


class TestAsyncFile(FileCase):
    """The reported async variant."""

    def test_base_is_abstract(self):
        with self.assertRaises(TypeError):
            AsyncResumableIterator()

    def test_break_save_and_resume_at_every_position(self):
        lines = ["one", "", "h\u00e9", "four"]
        self.write("\n".join(lines).encode())

        async def run():
            self.assertIsInstance(self.reader(AsyncResumableFileIterator), AsyncResumableIterator)
            self.assertEqual([x async for x in self.reader(AsyncResumableFileIterator)], lines)
            for count in range(1, len(lines) + 1):
                it, seen = self.reader(AsyncResumableFileIterator), []
                async for line in it:
                    seen.append(line)
                    if len(seen) == count:
                        state = json.dumps(it.get_state())
                        break
                self.assertEqual(seen, lines[:count])
                fresh = self.reader(AsyncResumableFileIterator)
                await fresh.set_state(json.loads(state))
                self.assertEqual([x async for x in fresh], lines[count:])

        asyncio.run(run())

    def test_states_fit_the_normal_file_iterator(self):
        self.write(b"a\nb\nc\n")

        async def first_state():
            it = self.reader(AsyncResumableFileIterator)
            await it.__anext__()
            return it.get_state()

        it = self.reader()
        it.set_state(asyncio.run(first_state()))
        self.assertEqual(list(it), ["b", "c"])

    def test_bad_state_and_cancelled_call_keep_the_position(self):
        self.write(b"ab\ncd\n")

        async def run():
            it = self.reader(AsyncResumableFileIterator)
            self.assertEqual(await it.__anext__(), "ab")
            for state in ({"offset": 1}, {"offset": 7}, {"offset": True}, {}, None):
                with self.assertRaises(ValueError):
                    await it.set_state(state)
            task = asyncio.ensure_future(it.__anext__())
            await asyncio.sleep(0)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertEqual([x async for x in it], ["cd"])
            with self.assertRaises(StopAsyncIteration):
                await it.__anext__()

        asyncio.run(run())


class TestScale(unittest.TestCase):
    def test_long_run_of_empty_parts(self):
        n = 50_000
        self.assertEqual(list(Resumable2DIterator([[]] * n + [[1]])), [1])
        self.assertEqual(
            list(Resumable3DIterator([[]] * n + [[[]] * n, [[1]]])), [1])

    def test_very_deep_nesting(self):
        data = [1, 2]
        for _ in range(20_000):
            data = [data]
        it = NestedIterator(data)
        self.assertEqual(next(it), 1)
        state = json.loads(json.dumps(it.get_state()))
        other = NestedIterator(data)
        other.set_state(state)
        self.assertEqual(list(other), [2])
        # Take the list apart in a loop, so no deep clean-up is needed.
        while isinstance(data[0], list):
            data = data.pop()


class TestRandom(ResumeChecks):
    def test_every_position_on_random_data(self):
        rng = random.Random(24)
        for _ in range(400):
            a, b, c = (random_data(rng, d) for d in (1, 2, 3))
            self.check_all_positions(lambda: ResumableListIterator(a), flatten(a, 1))
            self.check_all_positions(lambda: Resumable2DIterator(b), flatten(b, 2))
            self.check_all_positions(lambda: list_parts(b), flatten(b, 2))
            self.check_all_positions(lambda: Resumable3DIterator(c), flatten(c, 3))
            n = random_nested(rng, 4)
            self.check_all_positions(lambda: NestedIterator(n),
                                     flatten_nested(n))

    def test_random_mix_of_calls(self):
        rng = random.Random(2024)
        for _ in range(300):
            cube = random_data(rng, 3)
            expected = flatten(cube, 3)
            it, position, saved = Resumable3DIterator(cube), 0, []
            for _ in range(40):
                action = rng.randrange(4)
                if action <= 1:
                    if position < len(expected):
                        self.assertEqual(next(it), expected[position])
                        position += 1
                    else:
                        with self.assertRaises(StopIteration):
                            next(it)
                elif action == 2:
                    saved.append((position, it.get_state()))
                elif saved:
                    position, state = rng.choice(saved)
                    it.set_state(state)


if __name__ == "__main__":
    unittest.main()
