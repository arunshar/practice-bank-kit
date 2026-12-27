"""Tests for s083. Run: practicebank test s083 --target solution"""
import itertools
import random
import unittest

from solution import (
    PairStream,
    can_split_with_size,
    find_conflict_proof,
    possible_bipartition,
    possible_bipartition_one_pass,
    possible_bipartition_second,
    solve_text,
    split_into_groups,
)

DECIDERS = (possible_bipartition, possible_bipartition_second, possible_bipartition_one_pass)

# (name, n, pairs, answer)
CASES = [
    ("components joined late", 4, [[1, 3], [2, 4], [3, 4]], True),
    ("source example", 4, [[1, 2], [1, 3], [2, 4]], True),
    ("triangle", 3, [[1, 2], [1, 3], [2, 3]], False),
    ("cycle of five", 5, [[1, 2], [2, 3], [3, 4], [4, 5], [1, 5]], False),
    ("cycle of four", 4, [[1, 2], [2, 3], [3, 4], [4, 1]], True),
    ("nobody", 0, [], True),
    ("one person", 1, [], True),
    ("no pairs", 5, [], True),
    ("one pair", 2, [[1, 2]], True),
    ("repeated and reversed pair", 2, [[1, 2], [2, 1], [1, 2]], True),
    ("self pair", 1, [[1, 1]], False),
    ("self pair after a good pair", 3, [[1, 2], [3, 3]], False),
    ("conflict only in the last component", 6, [[1, 2], [4, 5], [5, 6], [4, 6]], False),
    ("largest label in the conflict", 5, [[3, 5], [4, 5], [3, 4]], False),
    ("pairs listed from high to low", 5, [[5, 4], [4, 3], [3, 2], [2, 1]], True),
]


def brute_force(n, pairs):
    """Try every assignment of people to two groups."""
    return any(
        all(sides[a - 1] != sides[b - 1] for a, b in pairs)
        for sides in itertools.product((0, 1), repeat=n)
    )


def one_pass_greedy(n, pairs):
    """The tempting wrong method. It fixes a new person's group as soon as a pair names them."""
    group = {}
    for a, b in pairs:
        if a not in group and b not in group:
            group[a], group[b] = 0, 1
        elif a not in group:
            group[a] = 1 - group[b]
        elif b not in group:
            group[b] = 1 - group[a]
        elif group[a] == group[b]:
            return False
    return True


def size_zero(n, pairs):
    """Call can_split_with_size with the two arguments that the validation test passes."""
    return can_split_with_size(n, pairs, 0)


def random_pairs(rng, n, m):
    return [[rng.randint(1, n), rng.randint(1, n)] for _ in range(m)]


class BaseProblemTest(unittest.TestCase):
    def test_cases(self):
        for decide in DECIDERS:
            for name, n, pairs, answer in CASES:
                with self.subTest(decide=decide.__name__, case=name):
                    self.assertIs(decide(n, pairs), answer)

    def test_late_join_breaks_the_one_pass_greedy(self):
        pairs = [[1, 3], [2, 4], [3, 4]]
        self.assertFalse(one_pass_greedy(4, pairs))
        self.assertTrue(brute_force(4, pairs))
        self.assertTrue(possible_bipartition(4, pairs))

    def test_every_small_graph(self):
        """All 1024 simple graphs on 5 people."""
        edges = [list(edge) for edge in itertools.combinations(range(1, 6), 2)]
        for mask in range(1 << len(edges)):
            pairs = [edge for i, edge in enumerate(edges) if mask >> i & 1]
            expected = brute_force(5, pairs)
            for decide in DECIDERS:
                self.assertIs(decide(5, pairs), expected, (decide.__name__, pairs))

    def test_random_against_brute_force(self):
        rng = random.Random(16)
        seen = {True: 0, False: 0}
        for _ in range(1500):
            n = rng.randint(1, 8)
            pairs = random_pairs(rng, n, rng.randint(0, 9))
            if rng.random() < 0.8:
                pairs = [pair for pair in pairs if pair[0] != pair[1]]
            expected = brute_force(n, pairs)
            seen[expected] += 1
            for decide in DECIDERS:
                self.assertIs(decide(n, pairs), expected, (decide.__name__, n, pairs))
        self.assertGreater(min(seen.values()), 200)  # both answers are well covered

    def test_long_path_and_long_cycles(self):
        n = 50_000
        path = [[i, i + 1] for i in range(1, n)]
        for decide in DECIDERS:
            with self.subTest(decide=decide.__name__):
                self.assertTrue(decide(n, path))
                self.assertTrue(decide(n, path + [[n, 1]]))  # even cycle
                self.assertFalse(decide(n, path + [[n - 1, 1]]))  # odd cycle

    def test_input_forms_and_no_mutation(self):
        pairs = [[1, 3], [2, 4], [3, 4]]
        for decide in DECIDERS:
            with self.subTest(decide=decide.__name__):
                decide(4, pairs)
                self.assertEqual(pairs, [[1, 3], [2, 4], [3, 4]])
                self.assertTrue(decide(4, ((a, b) for a, b in pairs)))

    def test_many_components_that_join_late(self):
        """Tree edges in random order create and merge thousands of separate components."""
        rng = random.Random(886)
        n = 20_000
        labels = list(range(1, n + 1))
        rng.shuffle(labels)
        side = {labels[0]: 0}
        pairs = []
        for i in range(1, n):
            parent = labels[rng.randrange(i)]
            side[labels[i]] = 1 - side[parent]
            pairs.append([labels[i], parent])
        rng.shuffle(pairs)
        same_side = [person for person in labels if side[person] == 0][:2]
        self.assertFalse(one_pass_greedy(n, pairs))
        for decide in DECIDERS:
            with self.subTest(decide=decide.__name__):
                self.assertTrue(decide(n, pairs))
                self.assertFalse(decide(n, pairs + [same_side]))
        first, _ = split_into_groups(n, pairs)
        self.assertEqual({side[person] for person in first}, {side[1]})

    def test_last_person_alone(self):
        for decide in DECIDERS:
            with self.subTest(decide=decide.__name__):
                self.assertFalse(decide(4, [[1, 2], [4, 4]]))
        self.assertEqual(split_into_groups(4, [[1, 2]]), ([1, 3, 4], [2]))


class ValidationTest(unittest.TestCase):
    def test_bad_input_raises(self):
        bad = [
            (-1, []),
            (True, []),
            (2.0, []),
            (0, [[1, 1]]),
            (3, [[0, 1]]),
            (3, [[1, 0]]),
            (3, [[-1, 2]]),
            (3, [[2, -1]]),
            (3, [[4, 1]]),
            (3, [[1, 4]]),
            (3, [["1", 2]]),
            (3, [[1, 2.0]]),
            (3, [[True, 2]]),
            (3, [[1]]),
            (3, [[1, 2, 3]]),
            (3, [5]),
            (3, [None]),
            (3, [{1, 2}]),  # a set has no order, so it is not a pair
            (3, ["12"]),
            (3, [["\u0661", 2]]),  # an Arabic-Indic digit is not a label
            (3, [[1, 1], [1, 9]]),  # a conflict first does not hide the bad label
        ]
        for function in DECIDERS + (split_into_groups, find_conflict_proof, size_zero):
            for n, pairs in bad:
                with self.subTest(function=function.__name__, n=n, pairs=pairs):
                    with self.assertRaises(ValueError):
                        function(n, pairs)


class GroupsTest(unittest.TestCase):
    def test_known_groups(self):
        self.assertEqual(split_into_groups(4, [[1, 3], [2, 4], [3, 4]]), ([1, 4], [2, 3]))
        self.assertEqual(split_into_groups(5, [[5, 2]]), ([1, 2, 3, 4], [5]))
        self.assertEqual(split_into_groups(1, []), ([1], []))
        self.assertEqual(split_into_groups(0, []), ([], []))
        self.assertIsNone(split_into_groups(3, [[1, 2], [2, 3], [3, 1]]))
        self.assertIsNone(split_into_groups(2, [[2, 2]]))

    def test_random_groups_and_cycles(self):
        """Exactly one certificate exists for each input, and each certificate is checked."""
        rng = random.Random(2026)
        cycle_lengths = set()
        for _ in range(1500):
            n = rng.randint(1, 9)
            pairs = random_pairs(rng, n, rng.randint(0, 12))
            if rng.random() < 0.8:
                pairs = [pair for pair in pairs if pair[0] != pair[1]]
            groups = split_into_groups(n, pairs)
            cycle = find_conflict_proof(n, pairs)
            if brute_force(n, pairs):
                self.assertEqual(cycle, [])
                first, second = groups
                self.assertEqual(sorted(first + second), list(range(1, n + 1)))
                self.assertEqual((first, second), (sorted(first), sorted(second)))
                for a, b in pairs:
                    self.assertNotEqual(a in first, b in first)
            else:
                self.assertIsNone(groups)
                self.check_odd_cycle(cycle, pairs)
                cycle_lengths.add(len(cycle))
        self.assertTrue({1, 3, 5} <= cycle_lengths, cycle_lengths)

    def check_odd_cycle(self, cycle, pairs):
        links = {(a, b) for a, b in pairs} | {(b, a) for a, b in pairs}
        self.assertEqual(len(cycle) % 2, 1)
        self.assertEqual(len(set(cycle)), len(cycle))
        for i, person in enumerate(cycle):
            self.assertIn((person, cycle[(i + 1) % len(cycle)]), links)

    def test_known_cycles(self):
        self.assertEqual(find_conflict_proof(2, [[1, 2], [2, 2]]), [2])
        self.assertEqual(sorted(find_conflict_proof(4, [[1, 4], [2, 3], [3, 4], [2, 4]])), [2, 3, 4])
        pairs = [[i, i % 101 + 1] for i in range(1, 102)]
        cycle = find_conflict_proof(101, pairs)
        self.assertEqual(len(cycle), 101)
        self.check_odd_cycle(cycle, pairs)


    def test_cycle_at_the_end_of_a_long_tail_in_a_later_component(self):
        """The people on the tail must not appear in the proof."""
        tail = [[i, i + 1] for i in range(3, 5000)]
        ring = [[5000, 5001], [5001, 5002], [5002, 5003], [5003, 5004], [5004, 5000]]
        proof = find_conflict_proof(5004, [[1, 2]] + tail + ring)
        self.assertEqual(sorted(proof), [5000, 5001, 5002, 5003, 5004])
        self.check_odd_cycle(proof, ring)


class PairStreamTest(unittest.TestCase):
    def test_refused_pair_changes_nothing(self):
        stream = PairStream(4)
        self.assertTrue(stream.add(1, 2))
        self.assertTrue(stream.add(2, 3))
        self.assertFalse(stream.add(1, 3))
        self.assertTrue(stream.add(3, 4))
        self.assertTrue(stream.add(4, 1))
        self.assertFalse(stream.add(2, 4))
        self.assertFalse(stream.add(4, 4))

    def test_random_stream(self):
        rng = random.Random(7)
        for _ in range(300):
            n = rng.randint(1, 7)
            stream = PairStream(n)
            accepted = []
            for a, b in random_pairs(rng, n, 12):
                fits = brute_force(n, accepted + [[a, b]])
                self.assertIs(stream.add(a, b), fits, (n, accepted, a, b))
                if fits:
                    accepted.append([a, b])

    def test_bad_labels_raise(self):
        stream = PairStream(3)
        for a, b in [(0, 1), (1, 0), (-1, 2), (1, 4), (1, "2"), (True, 2)]:
            with self.subTest(a=a, b=b):
                with self.assertRaises(ValueError):
                    stream.add(a, b)
        with self.assertRaises(ValueError):
            PairStream(-1)


class SizeTest(unittest.TestCase):
    def test_known_sizes(self):
        star = [[1, 2], [1, 3], [1, 4]]  # the groups are forced: one person and three people
        self.assertEqual(
            [can_split_with_size(4, star, k) for k in range(5)],
            [False, True, False, True, False],
        )
        # One extra person without pairs can join either side.
        self.assertEqual(
            [can_split_with_size(5, star, k) for k in range(6)],
            [False, True, True, True, True, False],
        )
        self.assertTrue(can_split_with_size(4, [[1, 2], [1, 3], [2, 4]], 2))
        self.assertTrue(can_split_with_size(3, [], 0))
        self.assertTrue(can_split_with_size(3, [], 3))
        self.assertTrue(can_split_with_size(0, [], 0))
        self.assertFalse(can_split_with_size(3, [[1, 2], [2, 3], [1, 3]], 1))

    def test_random_sizes(self):
        rng = random.Random(83)
        for _ in range(500):
            n = rng.randint(1, 7)
            pairs = random_pairs(rng, n, rng.randint(0, 6))
            sizes = set()
            for sides in itertools.product((0, 1), repeat=n):
                if all(sides[a - 1] != sides[b - 1] for a, b in pairs):
                    sizes.add(sum(sides))
            for size in range(n + 1):
                self.assertIs(can_split_with_size(n, pairs, size), size in sizes, (n, pairs, size))

    def test_many_components_against_a_set_of_sums(self):
        """Stars of different sizes at the largest n of the source, checked for every size."""
        n, pairs, sums, center = 2000, [], {0}, 1
        for leaves in itertools.cycle((6, 9, 14)):
            if center + leaves > n:
                break
            pairs += [[center, center + i] for i in range(1, leaves + 1)]
            sums = {s + part for s in sums for part in (1, leaves)}
            center += leaves + 1
        for _ in range(center, n + 1):  # the remaining people have no pair
            sums = {s + part for s in sums for part in (0, 1)}
        self.assertLess(len(sums), n + 1)  # some sizes are impossible
        for size in list(range(120)) + list(range(n - 120, n + 1)) + [n // 2]:
            self.assertIs(can_split_with_size(n, pairs, size), size in sums, size)

    def test_bad_size_raises(self):
        for size in (-1, 4, 1.0, "1", True, None):
            with self.subTest(size=size):
                with self.assertRaises(ValueError):
                    can_split_with_size(3, [], size)
        with self.assertRaises(ValueError):  # a conflict does not hide the bad size
            can_split_with_size(3, [[1, 1]], 4)


class TextTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_text("4 3\n1 2\n1 3\n2 4"), "true")

    def test_other_texts(self):
        self.assertEqual(solve_text("3 3\n1 2\n1 3\n2 3\n"), "false")
        self.assertEqual(solve_text("1 0"), "true")
        self.assertEqual(solve_text("\n 2  1 \r\n\n1\t2\n\n"), "true")

    def test_largest_source_limits(self):
        # 9,999 pairs between odd and even labels, and then one last pair that decides the answer.
        rng = random.Random(4)
        pairs = [(i, i + 1) for i in range(1, 2000)]
        while len(pairs) < 9_999:
            pairs.append((rng.randrange(1, 2000, 2), rng.randrange(2, 2001, 2)))
        for last, answer in (((1, 2000), "true"), ((1, 1999), "false")):
            lines = ["2000 10000"] + [f"{a} {b}" for a, b in pairs + [last]]
            self.assertEqual(solve_text("\n".join(lines)), answer)

    def test_bad_text_raises(self):
        bad = [
            "", " \n", "4", "4 1", "4 1\n1 2\n1 3", "4 1\n1", "4 1\n1 2 3", "4 1\n0 1",
            "4 1\n1 5", "4 1\n-1 2", "4 1\n1 x", "4 1\n\u0661 2", "4 1\n\u00b2 1", "4 -1",
            "4 1\n1.0 2",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


if __name__ == "__main__":
    unittest.main()
