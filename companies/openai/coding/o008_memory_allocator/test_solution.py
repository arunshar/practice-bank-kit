"""Tests for o008. The reference model below keeps one owner per unit."""

import random
import sys
import threading
import unittest

import solution
from solution import (
    AlignedAllocator,
    Allocator,
    BestFitAllocator,
    MemoryAllocator,
    ResizableAllocator,
    ThreadSafeAllocator,
)

# The reference solution also has a second class for the base problem. Its name is split here,
# so that the generated blank does not show it. Your file does not need it.
_SECOND = getattr(solution, "Simple" "Allocator", None)
BASE_CLASSES = (Allocator,) if _SECOND is None else (_SECOND, Allocator)
NOT_INTEGERS = (1.0, True, "1", None)


class UnitArrayModel:
    """Brute force: one cell per unit, and every start is tried in turn."""

    def __init__(self, size, alignment=1):
        self.cells = [None] * size  # None is free, else the block's pointer
        self.alignment = alignment

    def runs(self):
        """List the maximal free runs as (length, start)."""
        found, start = [], 0
        while start < len(self.cells):
            end = start
            while end < len(self.cells) and self.cells[end] is None:
                end += 1
            if end > start:
                found.append((end - start, start))
            start = end + 1
        return found

    def place(self, start, size):
        self.cells[start:start + size] = [start] * size
        return start

    def fits(self, start, size):
        window = self.cells[start:start + size]
        return len(window) == size and all(cell is None for cell in window)

    def first_fit(self, size):
        for start in range(0, len(self.cells), self.alignment):
            if self.fits(start, size):
                return self.place(start, size)
        return -1

    def best_fit(self, size):
        choices = [run for run in self.runs() if run[0] >= size]
        return self.place(min(choices)[1], size) if choices else -1

    def size_at(self, pointer):
        return self.cells.count(pointer)

    def free(self, pointer):
        live = pointer in self.cells
        self.cells = [None if cell == pointer else cell for cell in self.cells]
        return live

    def realloc(self, pointer, new_size):
        old_size = self.size_at(pointer)
        if new_size <= old_size:
            self.free(pointer)
            return self.place(pointer, new_size)
        if self.fits(pointer + old_size, new_size - old_size):
            return self.place(pointer, new_size)
        moved = self.first_fit(new_size)
        if moved >= 0:
            self.free(pointer)
        return moved


class SourceExample(unittest.TestCase):
    def test_explicit_size_example(self):
        memory = MemoryAllocator(100)
        self.assertEqual(memory.allocate(20), 0)
        self.assertEqual(memory.allocate(30), 20)
        self.assertEqual(memory.allocate(40), 50)
        self.assertEqual(memory.get_free_memory(), 10)
        self.assertIsNone(memory.free(20, 30))
        self.assertEqual(memory.get_free_memory(), 40)
        self.assertEqual(memory.get_largest_free_block(), 30)
        self.assertEqual(memory.allocate(25), 20)
        self.assertEqual(memory.get_largest_free_block(), 10)
        memory.free(0, 20)
        self.assertEqual(memory.get_free_memory(), 35)
        self.assertEqual(memory.get_largest_free_block(), 20)
        memory.free(20, 25)
        self.assertEqual(memory.get_free_memory(), 60)
        self.assertEqual(memory.get_largest_free_block(), 50)
        self.assertEqual(memory.allocate(50), 0)
        self.assertEqual(memory.allocate(10), 90)

    def test_same_calls_in_the_base_form(self):
        for kind in BASE_CLASSES:
            with self.subTest(kind.__name__):
                memory = kind(100)
                self.assertEqual([memory.malloc(s) for s in (20, 30, 40)], [0, 20, 50])
                self.assertIs(memory.free(20), True)
                self.assertEqual(memory.malloc(25), 20)
                self.assertIs(memory.free(0), True)
                self.assertIs(memory.free(20), True)
                self.assertEqual(memory.malloc(51), -1)
                self.assertEqual(memory.malloc(50), 0)


class BaseProblem(unittest.TestCase):
    def test_example_default_size_and_failures(self):
        for kind in BASE_CLASSES:
            with self.subTest(kind.__name__):
                memory = kind()
                self.assertEqual(memory.malloc(1001), -1)
                self.assertEqual(memory.malloc(400), 0)
                self.assertEqual(memory.malloc(600), 400)
                self.assertEqual(memory.malloc(1), -1)
                self.assertIs(memory.free(400), True)
                self.assertIs(memory.free(400), False)
                self.assertIs(memory.free(1), False)
                self.assertEqual(memory.malloc(600), 400)

    def test_leftmost_block_wins_over_tighter_block(self):
        for kind in BASE_CLASSES:
            with self.subTest(kind.__name__):
                memory = kind(7)
                self.assertEqual([memory.malloc(s) for s in (3, 1, 2, 1)], [0, 3, 4, 6])
                memory.free(0)
                memory.free(4)
                self.assertEqual(memory.malloc(2), 0)

    def test_four_merge_cases(self):
        # Blocks of 2 start at 0, 2, 4, 6 and 8. Each case frees them in order.
        cases = {
            "none": ([0, 4], 3, -1),
            "left": ([0, 2], 4, 0),
            "right": ([6, 4], 4, 4),
            "both": ([2, 6, 4], 6, 2),
            "both, at the edges": ([0, 8, 4, 2, 6], 10, 0),
        }
        for kind in BASE_CLASSES:
            for name, (order, size, want) in cases.items():
                with self.subTest(kind=kind.__name__, case=name):
                    memory = kind(10)
                    for _ in range(5):
                        memory.malloc(2)
                    for pointer in order:
                        self.assertIs(memory.free(pointer), True)
                    self.assertEqual(memory.malloc(size + 1), -1)
                    self.assertEqual(memory.malloc(size), want)

    def test_fragmentation_example_from_the_source(self):
        for kind in BASE_CLASSES:
            with self.subTest(kind.__name__):
                memory = kind(200)
                for _ in range(20):
                    memory.malloc(10)
                for pointer in range(0, 200, 20):
                    memory.free(pointer)
                self.assertEqual(memory.malloc(50), -1)
                self.assertEqual(memory.malloc(11), -1)
                self.assertEqual(memory.malloc(10), 0)

    def test_smallest_memory(self):
        for kind in BASE_CLASSES:
            with self.subTest(kind.__name__):
                memory = kind(1)
                self.assertEqual(memory.malloc(1), 0)
                self.assertEqual(memory.malloc(1), -1)
                self.assertIs(memory.free(0), True)
                self.assertEqual(memory.malloc(1), 0)

    def test_free_of_addresses_that_are_not_live(self):
        for kind in BASE_CLASSES:
            with self.subTest(kind.__name__):
                memory = kind(10)
                memory.malloc(4)
                memory.malloc(6)
                for pointer in (-1, -6, -10, 1, 3, 9, 10, 11):
                    self.assertIs(memory.free(pointer), False)
                self.assertEqual(memory.malloc(1), -1)

    def test_bad_arguments_raise_and_change_nothing(self):
        for kind in (*BASE_CLASSES, BestFitAllocator, AlignedAllocator,
                     ResizableAllocator, ThreadSafeAllocator):
            with self.subTest(kind.__name__):
                for size in (0, -1, *NOT_INTEGERS):
                    with self.assertRaises(ValueError):
                        kind(size)
                memory = kind(4)
                for size in (0, -1, *NOT_INTEGERS):
                    with self.assertRaises(ValueError):
                        memory.malloc(size)
                for pointer in NOT_INTEGERS:
                    with self.assertRaises(ValueError):
                        memory.free(pointer)
                self.assertEqual(memory.malloc(4), 0)

    def test_huge_memory(self):
        size = 10 ** 15
        for kind in BASE_CLASSES:
            with self.subTest(kind.__name__):
                memory = kind(size)
                self.assertEqual(memory.malloc(size - 1), 0)
                self.assertEqual(memory.malloc(2), -1)
                self.assertEqual(memory.malloc(1), size - 1)
                memory.free(0)
                memory.free(size - 1)
                self.assertEqual(memory.malloc(size), 0)

    def test_many_small_free_blocks(self):
        count = 20_000
        memory = Allocator(count)
        for pointer in range(count):
            self.assertEqual(memory.malloc(1), pointer)
        for pointer in range(0, count, 2):
            self.assertIs(memory.free(pointer), True)
        self.assertEqual(memory.get_free_memory(), count // 2)
        for _ in range(count):
            self.assertEqual(memory.malloc(2), -1)
        for pointer in range(1, count, 2):
            self.assertIs(memory.free(pointer), True)
        self.assertEqual(memory.malloc(count), 0)

    def test_free_memory_helpers(self):
        memory = Allocator(10)
        self.assertEqual((memory.get_free_memory(), memory.get_largest_free_block()), (10, 10))
        memory.malloc(3)
        memory.malloc(7)
        self.assertEqual((memory.get_free_memory(), memory.get_largest_free_block()), (0, 0))
        memory.free(0)
        self.assertEqual((memory.get_free_memory(), memory.get_largest_free_block()), (3, 3))


class ExplicitSizeVariant(unittest.TestCase):
    def test_capacity(self):
        for capacity in (0, -5, *NOT_INTEGERS):
            with self.assertRaises(ValueError):
                MemoryAllocator(capacity)

    def test_allocate_errors(self):
        memory = MemoryAllocator(10)
        for size in (0, -1, *NOT_INTEGERS):
            with self.assertRaises(ValueError):
                memory.allocate(size)
        with self.assertRaises(MemoryError):
            memory.allocate(11)
        self.assertEqual(memory.allocate(10), 0)
        with self.assertRaises(MemoryError):
            memory.allocate(1)

    def test_free_errors_change_nothing(self):
        memory = MemoryAllocator(10)
        memory.allocate(4)
        memory.allocate(6)
        bad = [(-1, 4), (-10, 4), (10, 1), (11, 1), (4, 7), (4, 5), (0, 3), (0, 5),
               (1, 3), (0, 0), (0, -4), (0.0, 4), (False, 4), (0, "4"), (None, 4)]
        for address, size in bad:
            with self.subTest(address=address, size=size):
                with self.assertRaises(ValueError):
                    memory.free(address, size)
                self.assertEqual(memory.get_free_memory(), 0)
        memory.free(4, 6)
        with self.assertRaises(ValueError):
            memory.free(4, 6)
        self.assertEqual(memory.get_free_memory(), 6)


class BestFitVariant(unittest.TestCase):
    def test_example_and_tie(self):
        for kind, want in ((BestFitAllocator, [5, 8, 0]), (Allocator, [0, 2, -1])):
            with self.subTest(kind.__name__):
                memory = kind(11)
                self.assertEqual([memory.malloc(s) for s in (4, 1, 2, 1, 2, 1)],
                                 [0, 4, 5, 7, 8, 10])
                for pointer in (0, 8, 5):
                    memory.free(pointer)
                self.assertEqual([memory.malloc(s) for s in (2, 2, 4)], want)

    def test_first_fit_can_beat_best_fit(self):
        for kind, want in ((BestFitAllocator, [6, 0, -1]), (Allocator, [0, 3, 6])):
            with self.subTest(kind.__name__):
                memory = kind(10)
                for size in (5, 1, 4):
                    memory.malloc(size)
                memory.free(0)
                memory.free(6)
                self.assertEqual([memory.malloc(s) for s in (3, 2, 4)], want)


class AlignedVariant(unittest.TestCase):
    def test_example(self):
        memory = AlignedAllocator(24, 8)
        self.assertEqual([memory.malloc(s) for s in (3, 9, 1)], [0, 8, -1])
        self.assertIs(memory.free(8), True)
        self.assertEqual(memory.malloc(16), 8)
        self.assertIs(memory.free(3), False)

    def test_default_alignment_is_eight(self):
        memory = AlignedAllocator(17)
        self.assertEqual([memory.malloc(1) for _ in range(4)], [0, 8, 16, -1])

    def test_skipped_units_join_again(self):
        memory = AlignedAllocator(12, 4)
        self.assertEqual([memory.malloc(s) for s in (1, 4, 4)], [0, 4, 8])
        for pointer in (4, 0, 8):
            memory.free(pointer)
        self.assertEqual(memory.malloc(12), 0)

    def test_bad_alignment(self):
        for alignment in (0, -8, *NOT_INTEGERS):
            with self.assertRaises(ValueError):
                AlignedAllocator(8, alignment)


class ResizableVariant(unittest.TestCase):
    def test_example(self):
        memory = ResizableAllocator(12)
        self.assertEqual(memory.malloc(4), 0)
        memory.write(0, b"abcd")
        self.assertEqual(memory.realloc(0, 6), 0)    # grows in place
        self.assertEqual(memory.read(0, 4), b"abcd")
        self.assertEqual(memory.malloc(2), 6)
        self.assertEqual(memory.realloc(0, 7), -1)   # no room, nothing changes
        self.assertEqual(memory.read(0, 4), b"abcd")
        self.assertEqual(memory.realloc(0, 3), 0)    # shrinks in place
        self.assertEqual(memory.malloc(3), 3)
        self.assertEqual(memory.realloc(0, 4), 8)    # moves
        self.assertEqual(memory.read(8, 3), b"abc")
        self.assertIs(memory.free(0), False)
        self.assertEqual(memory.malloc(3), 0)

    def test_exact_growth_and_same_size(self):
        memory = ResizableAllocator(5)
        memory.malloc(2)
        self.assertEqual(memory.realloc(0, 2), 0)
        self.assertEqual(memory.realloc(0, 5), 0)
        self.assertEqual(memory.get_free_memory(), 0)
        self.assertEqual(memory.realloc(0, 6), -1)
        self.assertIs(memory.free(0), True)
        self.assertEqual(memory.get_largest_free_block(), 5)

    def test_write_counts_bytes_and_not_items(self):
        memory = ResizableAllocator(16)
        self.assertEqual([memory.malloc(4), memory.malloc(4)], [0, 4])
        memory.write(4, b"next")
        wide = memoryview(bytes(8)).cast("Q")  # one item that holds eight bytes
        with self.assertRaises(ValueError):
            memory.write(0, wide)
        self.assertEqual(memory.read(4, 4), b"next")
        memory.write(0, bytearray(b"abcd"))
        self.assertEqual(memory.read(0, 4), b"abcd")

    def test_failed_growth_with_free_units_on_both_sides(self):
        memory = ResizableAllocator(9)
        self.assertEqual([memory.malloc(3) for _ in range(3)], [0, 3, 6])
        memory.write(3, b"xyz")
        memory.free(0)
        memory.free(6)
        self.assertEqual(memory.realloc(3, 7), -1)  # sliding left is not allowed
        self.assertEqual(memory.read(3, 3), b"xyz")
        self.assertEqual(memory.get_free_memory(), 6)
        self.assertEqual(memory.realloc(3, 6), 3)

    def test_bad_arguments(self):
        memory = ResizableAllocator(8)
        memory.malloc(4)
        for pointer in (-1, -8, 1, 4, 8, *NOT_INTEGERS, 0.0, False):
            with self.assertRaises(ValueError):
                memory.realloc(pointer, 2)
            with self.assertRaises(ValueError):
                memory.read(pointer, 1)
            with self.assertRaises(ValueError):
                memory.write(pointer, b"x")
        for size in (0, -1, *NOT_INTEGERS):
            with self.assertRaises(ValueError):
                memory.realloc(0, size)
        with self.assertRaises(ValueError):
            memory.write(0, b"abcde")
        with self.assertRaises(ValueError):
            memory.read(0, 5)
        with self.assertRaises(ValueError):
            memory.read(0, -1)
        memory.write(0, b"abcd")
        self.assertEqual(memory.read(0, 4), b"abcd")
        self.assertEqual(memory.read(0, 0), b"")


class ThreadSafeVariant(unittest.TestCase):
    def test_no_unit_has_two_owners(self):
        size = 64
        memory = ThreadSafeAllocator(size)
        owners = [None] * size
        problems = []

        def work(name):
            rng = random.Random(name)
            held = []
            try:
                for _ in range(1500):
                    if held and rng.random() < 0.5:
                        pointer, count = held.pop(rng.randrange(len(held)))
                        for unit in range(pointer, pointer + count):
                            if owners[unit] != name:
                                problems.append(("lost", unit))
                            owners[unit] = None
                        if memory.free(pointer) is not True:
                            problems.append(("free", pointer))
                    else:
                        count = rng.randint(1, 6)
                        pointer = memory.malloc(count)
                        if pointer < 0:
                            continue
                        for unit in range(pointer, pointer + count):
                            if owners[unit] is not None:
                                problems.append(("shared", unit))
                            owners[unit] = name
                        held.append((pointer, count))
                for pointer, count in held:
                    owners[pointer:pointer + count] = [None] * count
                    memory.free(pointer)
            except Exception as error:  # report it in the main thread
                problems.append(repr(error))

        interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            threads = [threading.Thread(target=work, args=(name,)) for name in range(6)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        finally:
            sys.setswitchinterval(interval)
        self.assertEqual(problems[:5], [])
        self.assertEqual(memory.malloc(size), 0)


class RandomizedAgainstUnitArray(unittest.TestCase):
    def run_pair(self, rng, memory, model, choose, steps=60, largest_size=7):
        """Drive both with the same calls. A third of the frees are guesses."""
        for _ in range(steps):
            if rng.random() < 0.55:
                size = rng.randint(1, largest_size)
                self.assertEqual(memory.malloc(size), choose(size))
            else:
                live = sorted({cell for cell in model.cells if cell is not None})
                guess = rng.randint(-2, len(model.cells) + 1)
                pointer = rng.choice(live) if live and rng.random() < 0.67 else guess
                self.assertEqual(memory.free(pointer), model.free(pointer))

    def test_base(self):
        rng = random.Random(8)
        for _ in range(400):
            size = rng.randint(1, 30)
            for kind in BASE_CLASSES:
                model = UnitArrayModel(size)
                memory = kind(size)
                self.run_pair(rng, memory, model, model.first_fit)
                if kind is Allocator:
                    runs = [length for length, _ in model.runs()]
                    self.assertEqual(memory.get_free_memory(), sum(runs))
                    self.assertEqual(memory.get_largest_free_block(), max(runs, default=0))

    def test_base_with_many_blocks(self):
        rng = random.Random(9)
        for _ in range(5):
            model = UnitArrayModel(300)
            self.run_pair(rng, Allocator(300), model, model.first_fit, 700, 6)

    def test_best_fit(self):
        rng = random.Random(10)
        for _ in range(500):
            size = rng.randint(1, 40)
            model = UnitArrayModel(size)
            self.run_pair(rng, BestFitAllocator(size), model, model.best_fit)

    def test_aligned(self):
        rng = random.Random(11)
        for _ in range(500):
            size, alignment = rng.randint(1, 40), rng.choice((1, 2, 3, 4, 8))
            model = UnitArrayModel(size, alignment)
            self.run_pair(rng, AlignedAllocator(size, alignment), model, model.first_fit)

    def test_explicit_size(self):
        rng = random.Random(12)
        for _ in range(300):
            capacity = rng.randint(1, 25)
            model, memory = UnitArrayModel(capacity), MemoryAllocator(capacity)
            for _ in range(50):
                if rng.random() < 0.55:
                    size = rng.randint(1, 7)
                    want = model.first_fit(size)
                    if want < 0:
                        with self.assertRaises(MemoryError):
                            memory.allocate(size)
                    else:
                        self.assertEqual(memory.allocate(size), want)
                else:
                    address = rng.randint(-1, capacity)
                    size = max(1, model.size_at(address) + rng.choice((0, 0, 0, 1, -1)))
                    if model.size_at(address) == size:
                        memory.free(address, size)
                        model.free(address)
                    else:
                        with self.assertRaises(ValueError):
                            memory.free(address, size)
                self.assertEqual(memory.get_free_memory(), model.cells.count(None))

    def test_realloc_keeps_contents(self):
        rng = random.Random(13)
        for _ in range(400):
            size = rng.randint(1, 30)
            model, memory = UnitArrayModel(size), ResizableAllocator(size)
            contents = {}  # live pointer -> bytes that must be there
            for _ in range(60):
                choice = rng.random()
                if contents and choice < 0.4:
                    pointer, new_size = rng.choice(sorted(contents)), rng.randint(1, 9)
                    want = model.realloc(pointer, new_size)
                    self.assertEqual(memory.realloc(pointer, new_size), want)
                    if want >= 0:
                        kept = contents.pop(pointer)[:new_size]
                        self.assertEqual(memory.read(want, len(kept)), kept)
                        contents[want] = kept + rng.randbytes(new_size - len(kept))
                        memory.write(want, contents[want])
                elif contents and choice < 0.6:
                    pointer = rng.choice(sorted(contents))
                    del contents[pointer]
                    self.assertEqual(memory.free(pointer), model.free(pointer))
                else:
                    count = rng.randint(1, 7)
                    want = model.first_fit(count)
                    self.assertEqual(memory.malloc(count), want)
                    if want >= 0:
                        contents[want] = rng.randbytes(count)
                        memory.write(want, contents[want])
                for pointer, data in contents.items():
                    self.assertEqual(memory.read(pointer, len(data)), data)


if __name__ == "__main__":
    unittest.main()
