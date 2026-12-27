import itertools
import random
import unittest
from collections import Counter

from solution import (
    Apartment,
    DormRoom,
    Person,
    Student,
    assign_apartments,
    assign_dorm_rooms,
)


def apts(rooms):
    return [Apartment(number, count) for number, count in rooms.items()]


def folk(flags):
    return [Person(name, wants) for name, wants in flags]


def brute_apartments(rooms, wants):
    """Try every apartment for every person and keep the best happy count."""
    best = -1
    for choice in itertools.product(list(rooms), repeat=len(wants)):
        sizes = Counter(choice)
        if all(sizes[a] <= rooms[a] for a in sizes):
            happy = sum((sizes[c] >= 2) == w for c, w in zip(choice, wants))
            best = max(best, happy)
    return best


def brute_dorm(capacities, prefs):
    best = -1
    for choice in itertools.product(range(len(capacities)), repeat=len(prefs)):
        sizes = Counter(choice)
        if all(sizes[r] <= capacities[r] for r in sizes):
            best = max(best, sum(capacities[r] == p for r, p in zip(choice, prefs)))
    return best


class ApartmentTests(unittest.TestCase):
    def score(self, rooms, flags, result):
        """Check that the result is a legal assignment and count happy people."""
        wants = dict(flags)
        placed = [n for names in result.values() for n in names]
        self.assertEqual(sorted(placed), sorted(wants))
        happy = 0
        for number, names in result.items():
            self.assertIn(number, rooms)
            self.assertTrue(names)
            self.assertLessEqual(len(names), rooms[number])
            happy += sum((len(names) >= 2) == wants[n] for n in names)
        return happy

    def solve(self, rooms, flags):
        return self.score(rooms, flags, assign_apartments(apts(rooms), folk(flags)))

    def test_source_example(self):
        rooms = {101: 2, 102: 1, 103: 4}
        flags = [("Mary", True), ("John", False), ("Tim", True)]
        self.assertEqual(self.solve(rooms, flags), 3)
        printed = {101: ["Mary", "Tim"], 102: ["John"]}
        self.assertEqual(self.score(rooms, flags, printed), 3)

    def test_loners_cannot_all_be_private(self):
        flags = [("A", False), ("B", False), ("C", True), ("D", True)]
        self.assertEqual(self.solve({1: 2, 2: 2}, flags), 2)

    def test_exact_fit_for_private_loner(self):
        flags = [("A", False), ("B", True), ("C", True)]
        self.assertEqual(self.solve({1: 2, 2: 2}, flags), 3)

    def test_lone_social_person(self):
        self.assertEqual(
            assign_apartments([Apartment(7, 3)], [Person("Solo", True)]),
            {7: ["Solo"]},
        )

    def test_one_loner_in_big_apartment_counts(self):
        self.assertEqual(self.solve({5: 4}, [("A", False)]), 1)

    def test_social_needs_exactly_one_companion(self):
        self.assertEqual(self.solve({1: 1, 2: 2}, [("A", True), ("B", True)]), 2)

    def test_odd_social_count_with_pairs_only(self):
        flags = [("A", True), ("B", True), ("C", True)]
        self.assertEqual(self.solve({1: 2, 2: 2}, flags), 2)

    def test_odd_social_count_with_a_triple(self):
        flags = [("A", True), ("B", True), ("C", True)]
        self.assertEqual(self.solve({1: 3, 2: 2}, flags), 3)

    def test_only_single_rooms(self):
        flags = [("A", True), ("B", False)]
        self.assertEqual(self.solve({1: 1, 2: 1}, flags), 1)

    def test_empty(self):
        self.assertEqual(assign_apartments([], []), {})
        self.assertEqual(assign_apartments([Apartment(1, 1)], []), {})

    def test_bad_apartments(self):
        for bad in (
            [Apartment(0, 1)],
            [Apartment(-1, 1)],
            [Apartment(True, 1)],
            [Apartment(1, 0)],
            [Apartment(1, -2)],
            [Apartment(1, 1), Apartment(1, 2)],
            [],
        ):
            with self.assertRaises(ValueError, msg=bad):
                assign_apartments(bad, [Person("A", True)])
        # A zero room count is rejected even when the other rooms suffice.
        with self.assertRaises(ValueError):
            assign_apartments([Apartment(1, 0), Apartment(2, 2)], [])

    def test_bad_people(self):
        for bad in (
            [Person("", True)],
            [Person("A", True), Person("A", False)],
            [Person("A", True), Person("B", True), Person("C", True)],
        ):
            with self.assertRaises(ValueError, msg=bad):
                assign_apartments([Apartment(1, 2)], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(106)
        for _ in range(2500):
            rooms = {10 + i: rng.randint(1, 4) for i in range(rng.randint(1, 4))}
            total = sum(rooms.values())
            n = rng.randint(0, min(total, 6))
            if rng.random() < 0.3:
                n = min(total, 6)
            bias = rng.random()
            flags = [(f"p{i}", rng.random() < bias) for i in range(n)]
            want = brute_apartments(rooms, [w for _, w in flags])
            self.assertEqual(self.solve(rooms, flags), want, (rooms, flags))

    def test_large_input_is_legal_and_fully_happy(self):
        rooms = {i: 1 if i <= 3000 else 4 for i in range(1, 6001)}
        flags = [(f"a{i}", False) for i in range(3000)]
        flags += [(f"b{i}", True) for i in range(12000)]
        self.assertEqual(self.solve(rooms, flags), 15000)


class DormTests(unittest.TestCase):
    def solve(self, capacities, prefs):
        rooms = [DormRoom(f"r{i}", c) for i, c in enumerate(capacities)]
        students = [Student(f"s{i}", p) for i, p in enumerate(prefs)]
        result = assign_dorm_rooms(rooms, students)
        self.assertEqual(sorted(result), sorted(s.student_id for s in students))
        size = {r.room_id: r.capacity for r in rooms}
        for room_id, count in Counter(result.values()).items():
            self.assertLessEqual(count, size[room_id])
        return sum(size[result[s.student_id]] == s.preferred_size for s in students)

    def test_everyone_fits(self):
        self.assertEqual(self.solve([2, 4], [4, 2, 4, 2, 4, 4]), 6)

    def test_overflow_takes_other_size(self):
        self.assertEqual(self.solve([2, 4], [2, 2, 2, 4]), 3)
        self.assertEqual(self.solve([2, 4], [4, 4, 4, 4, 4, 2]), 5)

    def test_empty(self):
        self.assertEqual(assign_dorm_rooms([], []), {})

    def test_bad_input(self):
        room, student = DormRoom("r", 2), Student("s", 2)
        bad_cases = (
            ([DormRoom("r", 3)], [student]),
            ([DormRoom("r", 0)], []),
            ([DormRoom("", 2)], []),
            ([room, room], []),
            ([room], [Student("s", 3)]),
            ([room], [Student("", 2)]),
            ([room], [student, student]),
            ([room], [Student(f"s{i}", 2) for i in range(3)]),
        )
        for rooms, students in bad_cases:
            with self.assertRaises(ValueError, msg=(rooms, students)):
                assign_dorm_rooms(rooms, students)

    def test_random_against_brute_force(self):
        rng = random.Random(1060)
        for _ in range(300):
            capacities = [rng.choice((2, 4)) for _ in range(rng.randint(1, 3))]
            n = rng.randint(0, min(sum(capacities), 7))
            prefs = [rng.choice((2, 4)) for _ in range(n)]
            self.assertEqual(
                self.solve(capacities, prefs),
                brute_dorm(capacities, prefs),
                (capacities, prefs),
            )

class AdversarialTests(unittest.TestCase):
    score = ApartmentTests.score

    def test_preference_must_be_a_boolean(self):
        for bad in ("False", 0, 1, None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                assign_apartments([Apartment(1, 2)], [Person("A", bad)])

    def test_larger_cases_against_a_table_of_counts(self):
        def best(sizes, loners, social):
            table = {(0, 0): 0}
            for size in sizes:
                nxt = {}
                for (a, b), value in table.items():
                    for x in range(min(size, loners - a) + 1):
                        for y in range(min(size - x, social - b) + 1):
                            happy = value + (x if x + y == 1 else 0) + (y if x + y >= 2 else 0)
                            key = (a + x, b + y)
                            nxt[key] = max(happy, nxt.get(key, 0))
                table = nxt
            return table[(loners, social)]

        rng = random.Random(6)
        for _ in range(1500):
            sizes = [rng.choice((1, 1, 2, 2, 3, 4, 5, 7)) for _ in range(rng.randint(1, 7))]
            people = rng.choice((sum(sizes), rng.randint(0, sum(sizes))))
            people = min(people, 14)
            loners = rng.randint(0, people)
            flags = [(f"p{i}", i >= loners) for i in range(people)]
            rng.shuffle(flags)
            rooms = {i + 1: size for i, size in enumerate(sizes)}
            result = assign_apartments(apts(rooms), folk(flags))
            got = self.score(rooms, flags, result)
            self.assertEqual(got, best(sizes, loners, people - loners), (sizes, flags))


if __name__ == "__main__":
    unittest.main()
