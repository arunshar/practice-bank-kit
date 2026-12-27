import random
import unittest

from solution import NO_SEAT, AssignSeat, AssignSeatAnyTie, AssignSeatSimple, ExamRoom


def best_seats(n, taken):
    """Every empty seat with the largest distance, by checking all pairs."""
    if not taken:
        return [0]
    scores = {s: min(abs(s - t) for t in taken) for s in range(n) if s not in taken}
    if not scores:
        return []
    top = max(scores.values())
    return sorted(s for s in scores if scores[s] == top)


def brute_order(n, pick):
    taken = []
    while len(taken) < n:
        taken.append(pick(best_seats(n, taken)))
    return taken


def first(seats):
    return seats[0]


def last(seats):
    return seats[-1]


def take(room, count):
    return [room.assign() for _ in range(count)]


class SourceExample(unittest.TestCase):
    def test_ten_seats(self):
        self.assertEqual(take(AssignSeat(10), 3), [0, 9, 4])
        self.assertEqual(take(AssignSeat(10, "largest"), 3), [0, 9, 5])
        self.assertEqual(take(AssignSeatSimple(10), 3), [0, 9, 4])
        got = take(AssignSeatAnyTie(10), 3)
        self.assertEqual(got[:2], [0, 9])
        self.assertIn(got[2], (4, 5))


class OwnExamples(unittest.TestCase):
    def test_full_rows(self):
        self.assertEqual(take(AssignSeat(10), 11), [0, 9, 4, 2, 6, 1, 3, 5, 7, 8, -1])
        self.assertEqual(
            take(AssignSeat(10, "largest"), 11), [0, 9, 5, 7, 3, 8, 6, 4, 2, 1, -1]
        )
        self.assertEqual(take(AssignSeat(5), 6), [0, 4, 2, 1, 3, -1])

    def test_leave_example(self):
        room = ExamRoom(10)
        self.assertEqual([room.seat() for _ in range(4)], [0, 9, 4, 2])
        room.leave(4)
        self.assertEqual(room.seat(), 5)


class EdgeCases(unittest.TestCase):
    def test_tiny_rows_and_full_row(self):
        for cls in (AssignSeat, AssignSeatSimple, AssignSeatAnyTie):
            self.assertEqual(take(cls(1), 3), [0, NO_SEAT, NO_SEAT])
            self.assertEqual(take(cls(2), 4), [0, 1, NO_SEAT, NO_SEAT])
            self.assertEqual(take(cls(3), 4), [0, 2, 1, NO_SEAT])
        self.assertEqual(NO_SEAT, -1)

    def test_bad_size(self):
        for cls in (AssignSeat, AssignSeatSimple, AssignSeatAnyTie, ExamRoom):
            for bad in (0, -1, 2.0, "5", None, True):
                with self.assertRaises(ValueError):
                    cls(bad)

    def test_bad_tie(self):
        for bad in ("", "either", None):
            with self.assertRaises(ValueError):
                AssignSeat(5, bad)

    def test_huge_row(self):
        # Gaps 0..499999999 and 499999999..999999999 give distances 249999999
        # and 250000000, so the right one goes first.
        n = 10**9
        self.assertEqual(
            take(AssignSeat(n), 5), [0, n - 1, 499999999, 749999999, 249999999]
        )

    def test_huge_row_with_the_largest_index(self):
        # The third call takes the right middle seat, so the left gap is wider.
        n = 10**9
        self.assertEqual(
            take(AssignSeat(n, "largest"), 5), [0, n - 1, 500000000, 250000000, 750000000]
        )

    def test_few_gap_widths_exist_at_once(self):
        # The constant time claim for the any-tie class depends on this.
        for n in (*range(3, 400), 2**29 + 1, 2**30 - 1, 10**9):
            room, most = AssignSeatAnyTie(n), 0
            for _ in range(min(n, 1500)):
                room.assign()
                most = max(most, len(room._lefts))
            self.assertLessEqual(most, 4)

    def test_many_calls_are_fast_and_distinct(self):
        for cls in (AssignSeat, AssignSeatAnyTie):
            seats = take(cls(10**9), 200000)
            self.assertEqual(len(set(seats)), 200000)
            self.assertTrue(all(0 <= s < 10**9 for s in seats))


class AgainstBruteForce(unittest.TestCase):
    def test_every_small_row(self):
        for n in range(1, 50):
            small = brute_order(n, first) + [NO_SEAT]
            self.assertEqual(take(AssignSeat(n), n + 1), small)
            self.assertEqual(take(AssignSeatSimple(n), n + 1), small)
            large = brute_order(n, last) + [NO_SEAT]
            self.assertEqual(take(AssignSeat(n, "largest"), n + 1), large)

    def test_any_tie_is_a_best_seat(self):
        for n in range(1, 70):
            room, taken = AssignSeatAnyTie(n), []
            for _ in range(n):
                seat = room.assign()
                self.assertIn(seat, best_seats(n, taken))
                taken.append(seat)
            self.assertEqual(room.assign(), NO_SEAT)

    def test_simple_and_main_agree_on_larger_rows(self):
        rng = random.Random(28)
        for _ in range(20):
            n = rng.randint(1000, 10**6)
            self.assertEqual(take(AssignSeat(n), 300), take(AssignSeatSimple(n), 300))


class Leaving(unittest.TestCase):
    def test_without_leaving_it_matches_the_base(self):
        for n in range(1, 40):
            room = ExamRoom(n)
            self.assertEqual([room.seat() for _ in range(n + 1)], take(AssignSeat(n), n + 1))

    def test_empty_room_starts_at_zero_again(self):
        room = ExamRoom(6)
        self.assertEqual([room.seat(), room.seat()], [0, 5])
        room.leave(0)
        self.assertEqual(room.seat(), 0)
        room.leave(0)
        room.leave(5)
        self.assertEqual([room.seat(), room.seat()], [0, 5])

    def test_full_room_then_leave(self):
        room = ExamRoom(3)
        self.assertEqual([room.seat() for _ in range(4)], [0, 2, 1, NO_SEAT])
        room.leave(2)
        self.assertEqual([room.seat(), room.seat()], [2, NO_SEAT])

    def test_bad_leave_changes_nothing(self):
        room = ExamRoom(5)
        room.seat()
        for bad in (-1, 5, 3, True, "0", None, 0.0):
            with self.assertRaises(ValueError):
                room.leave(bad)
        room.leave(0)
        with self.assertRaises(ValueError):
            room.leave(0)
        self.assertEqual([room.seat(), room.seat()], [0, 4])

    def test_free_ends_of_a_huge_row(self):
        n = 10**9
        room = ExamRoom(n)
        self.assertEqual([room.seat() for _ in range(3)], [0, n - 1, 499999999])
        room.leave(0)
        room.leave(n - 1)
        # The right end is 500000000 away and the left end only 499999999.
        self.assertEqual([room.seat(), room.seat()], [n - 1, 0])

    def test_same_gap_opens_again_and_again(self):
        # Old heap entries describe the same gap, and each may be used only once.
        room = ExamRoom(5)
        self.assertEqual([room.seat() for _ in range(3)], [0, 4, 2])
        for _ in range(5):
            room.leave(2)
            self.assertEqual(room.seat(), 2)
        self.assertEqual([room.seat() for _ in range(3)], [1, 3, NO_SEAT])

    def test_random_operations(self):
        rng = random.Random(855)
        for _ in range(400):
            n = rng.randint(1, 16)
            room, taken = ExamRoom(n), []
            for _ in range(60):
                if taken and rng.random() < 0.45:
                    seat = taken.pop(rng.randrange(len(taken)))
                    room.leave(seat)
                else:
                    options = best_seats(n, taken)
                    seat = room.seat()
                    self.assertEqual(seat, options[0] if options else NO_SEAT)
                    if options:
                        taken.append(seat)


if __name__ == "__main__":
    unittest.main()
