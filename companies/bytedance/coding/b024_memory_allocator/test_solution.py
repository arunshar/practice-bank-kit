"""Tests for b024. The reference model below keeps one owner per unit."""

import random
import unittest

from solution import (
    AlignedAllocator,
    BestFitAllocator,
    BasicMemoryAllocator,
    MemoryAllocator,
    run_operations,
    run_queries,
)

BASE_NAMES = ("gap list", "tree")


def make_base(name, n):
    return BasicMemoryAllocator(n) if name == "gap list" else MemoryAllocator(n)


class UnitArrayModel:
    """Brute force: one cell per unit, and every start is tried in turn."""

    def __init__(self, cells, alignment=1):
        self.cells = list(cells)  # None means free, else a block number
        self.alignment = alignment
        self.serial = 0
        self.owner_of = {}        # block number -> id
        self.start_of = {}        # block number -> first unit

    def fits(self, start, size):
        window = self.cells[start:start + size]
        return len(window) == size and all(cell is None for cell in window)

    def place(self, start, size, owner):
        self.serial += 1
        self.cells[start:start + size] = [self.serial] * size
        self.owner_of[self.serial] = owner
        self.start_of[self.serial] = start
        return start

    def first_fit(self, size, owner):
        for start in range(0, len(self.cells), self.alignment):
            if self.fits(start, size):
                return self.place(start, size, owner)
        return -1

    def best_fit(self, size, owner):
        choices = []
        start = 0
        while start < len(self.cells):
            end = start
            while end < len(self.cells) and self.cells[end] is None:
                end += 1
            if end - start >= size:
                choices.append((end - start, start))
            start = end + 1
        return self.place(min(choices)[1], size, owner) if choices else -1

    def release(self, wanted):
        """Clear every block whose number is in `wanted`."""
        count = 0
        for index, cell in enumerate(self.cells):
            if cell in wanted:
                self.cells[index] = None
                count += 1
        for block in wanted:
            del self.owner_of[block], self.start_of[block]
        return count

    def free(self, owner):
        return self.release({b for b, o in self.owner_of.items() if o == owner})

    def free_block(self, start):
        return self.release({b for b, s in self.start_of.items() if s == start})


class BaseExamples(unittest.TestCase):
    def test_example_1_split_blocks_and_fragmentation(self):
        for name in BASE_NAMES:
            with self.subTest(name):
                memory = make_base(name, 8)
                self.assertEqual(memory.allocate(3, 5), 0)
                self.assertEqual(memory.allocate(2, 7), 3)
                self.assertEqual(memory.allocate(2, 5), 5)
                self.assertEqual(memory.allocate(2, 9), -1)
                self.assertEqual(memory.free(5), 5)
                self.assertEqual(memory.allocate(4, 9), -1)
                self.assertEqual(memory.allocate(3, 9), 0)
                self.assertEqual(memory.free(7), 2)
                self.assertEqual(memory.allocate(5, 1), 3)
                self.assertEqual(memory.free(42), 0)

    def test_example_2_touching_gaps_join(self):
        for name in BASE_NAMES:
            with self.subTest(name):
                memory = make_base(name, 4)
                self.assertEqual(memory.allocate(2, 1), 0)
                self.assertEqual(memory.allocate(2, 2), 2)
                self.assertEqual(memory.free(1), 2)
                self.assertEqual(memory.free(2), 2)
                self.assertEqual(memory.allocate(4, 3), 0)

    def test_example_3_leftmost_gap_wins_over_tighter_gap(self):
        for name in BASE_NAMES:
            with self.subTest(name):
                memory = make_base(name, 7)
                self.assertEqual(memory.allocate(3, 1), 0)
                self.assertEqual(memory.allocate(1, 2), 3)
                self.assertEqual(memory.allocate(2, 3), 4)
                self.assertEqual(memory.allocate(1, 4), 6)
                self.assertEqual(memory.free(1), 3)
                self.assertEqual(memory.free(3), 2)
                self.assertEqual(memory.allocate(2, 5), 0)


class BaseEdgeCases(unittest.TestCase):
    def test_join_on_both_sides(self):
        for name in BASE_NAMES:
            with self.subTest(name):
                memory = make_base(name, 6)
                for owner in (1, 2, 3):
                    memory.allocate(2, owner)
                memory.free(1)
                memory.free(3)
                self.assertEqual(memory.allocate(3, 9), -1)
                memory.free(2)
                self.assertEqual(memory.allocate(6, 9), 0)

    def test_exact_fit_and_one_too_many(self):
        for name in BASE_NAMES:
            with self.subTest(name):
                memory = make_base(name, 5)
                self.assertEqual(memory.allocate(6, 1), -1)
                self.assertEqual(memory.free(1), 0)
                self.assertEqual(memory.allocate(5, 1), 0)
                self.assertEqual(memory.allocate(1, 1), -1)
                self.assertEqual(memory.free(1), 5)
                self.assertEqual(memory.free(1), 0)

    def test_tiny_memory(self):
        for name in BASE_NAMES:
            with self.subTest(name):
                self.assertEqual(make_base(name, 0).allocate(1, 1), -1)
                memory = make_base(name, 1)
                self.assertEqual(memory.allocate(1, 1), 0)
                self.assertEqual(memory.allocate(1, 2), -1)
                self.assertEqual(memory.free(1), 1)
                self.assertEqual(memory.allocate(1, 2), 0)

    def test_zero_negative_and_text_ids_are_separate(self):
        for name in BASE_NAMES:
            with self.subTest(name):
                memory = make_base(name, 4)
                for start, owner in enumerate((0, -1, "0", 3)):
                    self.assertEqual(memory.allocate(1, owner), start)
                self.assertEqual(memory.free(-1), 1)
                self.assertEqual(memory.free("0"), 1)
                self.assertEqual(memory.free(0), 1)
                self.assertEqual(memory.free(3), 1)

    def test_bad_arguments_raise_and_change_nothing(self):
        for name in BASE_NAMES:
            with self.subTest(name):
                for n in (-1, 2.0, True, "4", None):
                    with self.assertRaises(ValueError):
                        make_base(name, n)
                memory = make_base(name, 4)
                for size in (0, -1, 1.0, True, "1", None):
                    with self.assertRaises(ValueError):
                        memory.allocate(size, 1)
                for owner in (None, 1.0, True, [1], (1,)):
                    with self.assertRaises(ValueError):
                        memory.allocate(1, owner)
                    with self.assertRaises(ValueError):
                        memory.free(owner)
                self.assertEqual(memory.allocate(4, 1), 0)

    def test_huge_memory_uses_few_entries(self):
        n = 10 ** 15
        for name in BASE_NAMES:
            with self.subTest(name):
                memory = make_base(name, n)
                self.assertEqual(memory.allocate(n - 1, 1), 0)
                self.assertEqual(memory.allocate(2, 2), -1)
                self.assertEqual(memory.allocate(1, 2), n - 1)
                self.assertEqual(memory.free(1), n - 1)
                self.assertEqual(memory.free(2), 1)
                self.assertEqual(memory.allocate(n, 3), 0)

    def test_one_id_with_touching_and_scattered_blocks(self):
        for name in BASE_NAMES:
            with self.subTest(name):
                memory = make_base(name, 9)
                for owner in (1, 1, 2, 1, 2, 1):
                    memory.allocate(1, owner)
                self.assertEqual(memory.allocate(3, 1), 6)
                self.assertEqual(memory.free(1), 7)
                self.assertEqual(memory.allocate(5, 3), -1)
                self.assertEqual(memory.allocate(4, 3), 5)
                self.assertEqual(memory.free(2), 2)
                self.assertEqual(memory.allocate(5, 3), 0)

    def test_many_small_gaps(self):
        n = 40_000
        memory = MemoryAllocator(n)
        for unit in range(n):
            self.assertEqual(memory.allocate(1, unit % 2), unit)
        self.assertEqual(memory.free(0), n // 2)
        for _ in range(n):
            self.assertEqual(memory.allocate(2, 5), -1)
        self.assertEqual(memory.free(1), n // 2)
        self.assertEqual(memory.allocate(n, 5), 0)


class FreeBlockVariant(unittest.TestCase):
    def test_example_only_one_block_is_released(self):
        memory = MemoryAllocator(6)
        self.assertEqual(memory.allocate(2, 1), 0)
        self.assertEqual(memory.allocate(3, 1), 2)
        self.assertEqual(memory.free_block(3), 0)
        self.assertEqual(memory.free_block(2), 3)
        self.assertEqual(memory.free_block(2), 0)
        self.assertEqual(memory.allocate(4, 2), 2)
        self.assertEqual(memory.free(1), 2)
        self.assertEqual(memory.free(1), 0)

    def test_index_out_of_range(self):
        memory = MemoryAllocator(3)
        memory.allocate(3, 1)
        for start in (-1, -3, 3, 4, True, 0.0, None):
            with self.assertRaises(ValueError):
                memory.free_block(start)
        self.assertEqual(memory.free_block(0), 3)


class BestFitVariant(unittest.TestCase):
    def test_example(self):
        for kind, first, second in ((BestFitAllocator, 5, 0), (MemoryAllocator, 0, -1)):
            with self.subTest(kind.__name__):
                memory = kind(10)
                starts = [memory.allocate(size, owner)
                          for size, owner in ((4, 1), (1, 2), (2, 3), (1, 4))]
                self.assertEqual(starts, [0, 4, 5, 7])
                self.assertEqual(memory.free(1), 4)
                self.assertEqual(memory.free(3), 2)
                self.assertEqual(memory.allocate(2, 9), first)
                self.assertEqual(memory.allocate(4, 8), second)

    def test_first_fit_can_beat_best_fit(self):
        for kind, want in ((BestFitAllocator, [6, 0, -1]), (MemoryAllocator, [0, 3, 6])):
            with self.subTest(kind.__name__):
                memory = kind(10)
                for size, owner in ((5, 1), (1, 2), (4, 3)):
                    memory.allocate(size, owner)
                memory.free(1)
                memory.free(3)
                self.assertEqual([memory.allocate(size, 9) for size in (3, 2, 4)], want)

    def test_empty_memory_and_bad_size(self):
        self.assertEqual(BestFitAllocator(0).allocate(1, 1), -1)
        with self.assertRaises(ValueError):
            BestFitAllocator(3).allocate(0, 1)


class AlignedBase(unittest.TestCase):
    def test_example_1(self):
        memory = AlignedAllocator([0, 0, 1] + [0] * 21, alignment=8)
        self.assertEqual(memory.alloc(3), 8)    # id 1
        self.assertEqual(memory.alloc(2), 0)    # id 2
        self.assertEqual(memory.alloc(9), -1)   # no id is used
        self.assertEqual(memory.alloc(8), 16)   # id 3
        self.assertEqual(memory.erase(1), 3)
        self.assertEqual(memory.erase(1), 0)
        self.assertEqual(memory.alloc(6), 8)    # id 4
        self.assertEqual(memory.erase(3), 8)
        self.assertEqual(memory.erase(4), 6)

    def test_example_2_one_block_per_eight_cells(self):
        memory = AlignedAllocator([0] * 17)
        self.assertEqual([memory.alloc(1) for _ in range(4)], [0, 8, 16, -1])
        self.assertEqual(memory.erase(2), 1)
        self.assertEqual(memory.alloc(8), 8)    # id 4
        self.assertEqual(memory.erase(2), 0)    # an old id is never reused
        self.assertEqual(memory.erase(4), 8)

    def test_example_3_long_blocks_and_skipped_cells(self):
        memory = AlignedAllocator([0] * 32)
        self.assertEqual(memory.alloc(10), 0)   # id 1
        self.assertEqual(memory.alloc(10), 16)  # id 2
        self.assertEqual(memory.alloc(6), -1)   # cells 10 to 15 start at no multiple of 8
        self.assertEqual(memory.erase(1), 10)
        self.assertEqual(memory.alloc(16), 0)

    def test_first_id_does_not_match_a_cell_that_holds_one(self):
        memory = AlignedAllocator([1] * 8 + [0] * 8)
        self.assertEqual(memory.erase(1), 0)    # id 1 is not handed out yet
        self.assertEqual(memory.alloc(2), 8)
        self.assertEqual(memory.erase(1), 2)
        self.assertEqual(memory.alloc(9), -1)

    def test_exact_end_of_memory(self):
        memory = AlignedAllocator([0] * 11)
        self.assertEqual(memory.alloc(12), -1)
        self.assertEqual(memory.alloc(11), 0)
        self.assertEqual(memory.erase(1), 11)
        self.assertEqual(memory.alloc(8), 0)
        self.assertEqual(memory.alloc(4), -1)
        self.assertEqual(memory.alloc(3), 8)

    def test_input_list_is_not_needed_after_setup(self):
        units = [0] * 8
        memory = AlignedAllocator(units)
        units[0] = 1
        self.assertEqual(memory.alloc(8), 0)

    def test_default_alignment_is_eight(self):
        memory = AlignedAllocator([0] * 17)
        self.assertEqual([memory.alloc(1) for _ in range(4)], [0, 8, 16, -1])

    def test_skipped_units_join_again(self):
        # Unit 0 is occupied, so the block of 4 starts at 4 and units 1 to 3 stay free.
        memory = AlignedAllocator([1] + [0] * 11, alignment=4)
        self.assertEqual(memory.alloc(4), 4)    # id 1
        self.assertEqual(memory.alloc(4), 8)    # id 2
        self.assertEqual(memory.erase(1), 4)
        self.assertEqual(memory.erase(2), 4)
        self.assertEqual(memory.alloc(8), 4)

    def test_occupied_units_stay_occupied(self):
        memory = AlignedAllocator([1, 0, 0, 1], alignment=1)
        self.assertEqual(memory.alloc(2), 1)
        self.assertEqual(memory.erase(1), 2)
        self.assertEqual(memory.alloc(3), -1)

    def test_empty_memory(self):
        self.assertEqual(AlignedAllocator([]).alloc(1), -1)
        self.assertEqual(AlignedAllocator([1, 1]).alloc(1), -1)

    def test_bad_arguments(self):
        for units in ([0, 2], [-1], [None], [True]):
            with self.assertRaises(ValueError):
                AlignedAllocator(units)
        for alignment in (0, -8, 1.5, True):
            with self.assertRaises(ValueError):
                AlignedAllocator([0], alignment)
        memory = AlignedAllocator([0] * 8)
        for value in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                memory.alloc(value)
            with self.assertRaises(ValueError):
                memory.erase(value)


class QueryDriver(unittest.TestCase):
    def test_example_1_as_queries(self):
        queries = [
            ("alloc", 3), ("alloc", 2), ("alloc", 9), ("alloc", 8),
            ("erase", 1), ("erase", 1), ("alloc", 6),
        ]
        units = [0, 0, 1] + [0] * 21
        self.assertEqual(run_queries(units, queries), [8, 0, -1, 16, 3, 0, 8])
        self.assertEqual(run_queries(units, []), [])
        self.assertEqual(run_queries([0] * 4, [("alloc", 1), ("alloc", 1)], 2), [0, 2])

    def test_unknown_query(self):
        for query in (("free", 1), ("alloc",), ("erase", 1, 2), ()):
            with self.assertRaises(ValueError):
                run_queries([0] * 8, [query])


class BatchDriver(unittest.TestCase):
    def test_example_1_as_a_batch(self):
        operations = [
            ("allocate", 3, 5), ("allocate", 2, 7), ("allocate", 2, 5),
            ("allocate", 2, 9), ("free", 5), ("allocate", 4, 9),
            ("allocate", 3, 9), ("free", 7), ("allocate", 5, 1), ("free", 42),
        ]
        self.assertEqual(run_operations(8, operations),
                         [0, 3, 5, -1, 5, -1, 0, 2, 3, 0])
        self.assertEqual(run_operations(8, []), [])

    def test_unknown_operation(self):
        for operation in (("resize", 1), ("free",), ("free", 1, 2), ("allocate", 1), ()):
            with self.assertRaises(ValueError):
                run_operations(4, [operation])


class RandomizedAgainstUnitArray(unittest.TestCase):
    def test_base_and_free_block(self):
        rng = random.Random(24)
        for _ in range(500):
            n = rng.randint(0, 20)
            model = UnitArrayModel([None] * n)
            tree, gaps = MemoryAllocator(n), BasicMemoryAllocator(n)
            use_free_block = rng.random() < 0.5
            for _ in range(60):
                choice = rng.random()
                owner = rng.randint(-1, 4)
                if choice < 0.6:
                    size = rng.randint(1, 6)
                    want = model.first_fit(size, owner)
                    self.assertEqual(tree.allocate(size, owner), want)
                    if not use_free_block:
                        self.assertEqual(gaps.allocate(size, owner), want)
                elif use_free_block and n and choice < 0.85:
                    start = rng.randrange(n)
                    self.assertEqual(tree.free_block(start), model.free_block(start))
                else:
                    want = model.free(owner)
                    self.assertEqual(tree.free(owner), want)
                    if not use_free_block:
                        self.assertEqual(gaps.free(owner), want)

    def test_best_fit(self):
        rng = random.Random(25)
        for _ in range(400):
            n = rng.randint(0, 24)
            model, memory = UnitArrayModel([None] * n), BestFitAllocator(n)
            for _ in range(60):
                owner = rng.randint(0, 6)
                if rng.random() < 0.6:
                    size = rng.randint(1, 6)
                    self.assertEqual(memory.allocate(size, owner),
                                     model.best_fit(size, owner))
                else:
                    self.assertEqual(memory.free(owner), model.free(owner))

    def test_aligned(self):
        rng = random.Random(26)
        for _ in range(500):
            n = rng.randint(0, 30)
            units = [int(rng.random() < 0.15) for _ in range(n)]
            alignment = rng.choice((1, 2, 3, 4, 8))
            model = UnitArrayModel([0 if unit else None for unit in units], alignment)
            memory = AlignedAllocator(units, alignment)
            next_id = 1
            for _ in range(50):
                if rng.random() < 0.6:
                    size = rng.randint(1, 9)
                    want = model.first_fit(size, next_id)
                    self.assertEqual(memory.alloc(size), want)
                    next_id += want >= 0
                else:
                    block_id = rng.randint(1, next_id)
                    self.assertEqual(memory.erase(block_id), model.free(block_id))


class Adversarial(unittest.TestCase):
    def test_alignment_larger_than_memory(self):
        memory = AlignedAllocator([0] * 8, alignment=16)
        self.assertEqual(memory.alloc(8), 0)
        self.assertEqual(memory.alloc(1), -1)
        self.assertEqual(memory.erase(1), 8)
        self.assertEqual(memory.alloc(8), 0)

    def test_huge_request_and_huge_id(self):
        memory = AlignedAllocator([0] * 8)
        self.assertEqual(memory.alloc(10**18), -1)
        self.assertEqual(memory.erase(10**18), 0)
        self.assertEqual(memory.alloc(1), 0)
        self.assertEqual(memory.erase(1), 1)

    def test_long_alternating_memory_needs_no_recursion(self):
        memory = AlignedAllocator([0, 1] * 5_000, alignment=1)
        self.assertEqual(memory.alloc(2), -1)
        self.assertEqual(memory.alloc(1), 0)
        self.assertEqual(memory.alloc(1), 2)


if __name__ == "__main__":
    unittest.main()
