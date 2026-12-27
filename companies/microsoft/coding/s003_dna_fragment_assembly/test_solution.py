"""Tests for s003. Each brute force below follows question.md literally."""

import itertools
import random
import unittest

from solution import (
    Sequence,
    analyze_fragments,
    assemble_chains,
    assemble_directed_chains,
    assemble_undirected,
    reverse_complement,
    reverse_payload,
    shotgun_sequence,
)

PART1 = [("AAA", "AAC", "AAAA"), ("AGG", "ACC", "GGGG"),
         ("AAC", "ACT", "TTTT"), ("ACT", "AGG", "CCCC")]
PART2 = [("A", "B", "AAAA"), ("B", "C", "TTTT"), ("C", "D", "CCCC"), ("D", "B", "GGGG")]


def dedupe(records):
    out = []
    for record in records:
        if record not in out:
            out.append(record)
    return out


def brute_directed(records):
    """Every joined string over the orders in which all neighbors match."""
    found = []
    for order in itertools.permutations(records):
        if all(x[1] == y[0] for x, y in zip(order, order[1:])):
            found.append("".join(r[2] for r in order))
    return found


def brute_start(records):
    ends = [tag for r in records for tag in r[:2]]
    loose = [t for t in dict.fromkeys(ends) if ends.count(t) % 2 == 1]
    if not loose:
        return records[0][0]
    score = {t: sum(r[0] == t for r in records) - sum(r[1] == t for r in records)
             for t in loose}
    best = max(score.values())
    return next(t for t in loose if score[t] == best)


def brute_walk(records, start):
    """The first full walk from start, trying fragments in input order."""
    def go(tag, left):
        if not left:
            return ""
        for i in left:
            a, b, text = records[i]
            rest = [j for j in left if j != i]
            if tag == a:
                tail, piece = go(b, rest), text
            elif tag == b:
                tail, piece = go(a, rest), text[::-1]
            else:
                continue
            if tail is not None:
                return piece + tail
        return None
    return go(start, list(range(len(records))))


def brute_undirected(records):
    """The required string, or None when no start tag gives a full walk."""
    if not records:
        return ""
    if all(brute_walk(records, t) is None for r in records for t in r[:2]):
        return None
    return brute_walk(records, brute_start(records))


def brute_groups(records):
    """Merge tag sets until nothing changes."""
    label = list(range(len(records)))
    changed = True
    while changed:
        changed = False
        for i, j in itertools.combinations(range(len(records)), 2):
            if label[i] != label[j] and set(records[i][:2]) & set(records[j][:2]):
                low = min(label[i], label[j])
                label[i] = label[j] = low
                changed = True
    return [[r for r, l in zip(records, label) if l == g] for g in sorted(set(label))]


def random_records(rng, tags, count):
    return [(rng.choice(tags), rng.choice(tags),
             "".join(rng.choice("ACGT") for _ in range(rng.randint(0, 3))))
            for _ in range(count)]


class Part1Tests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(shotgun_sequence(PART1), "AAAATTTTCCCCGGGG")

    def test_every_input_order(self):
        for order in itertools.permutations(PART1):
            self.assertEqual(shotgun_sequence(order), "AAAATTTTCCCCGGGG")

    def test_empty_single_and_named_record(self):
        self.assertEqual(shotgun_sequence([]), "")
        self.assertEqual(shotgun_sequence([Sequence("A", "B", "GAT")]), "GAT")
        self.assertEqual(shotgun_sequence([("A", "B", "")]), "")

    def test_repeated_fragment_counts_once(self):
        self.assertEqual(shotgun_sequence(PART1 + [PART1[2]]), "AAAATTTTCCCCGGGG")

    def test_no_single_order(self):
        bad = {
            "repeated start": [("A", "B", "x"), ("A", "C", "y")],
            "repeated end": [("A", "C", "x"), ("B", "C", "y")],
            "same tags, other payload": [("A", "B", "x"), ("A", "B", "y")],
            "ring": [("A", "B", "x"), ("B", "A", "y")],
            "self ring": [("A", "A", "x")],
            "chain and ring": [("A", "B", "x"), ("P", "Q", "y"), ("Q", "P", "z")],
            "two chains": [("A", "B", "x"), ("C", "D", "y")],
        }
        for name, records in bad.items():
            with self.subTest(name), self.assertRaises(ValueError):
                shotgun_sequence(records)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(300):
            n = rng.randint(1, 6)
            tags = rng.sample([a + b for a in "ACGT" for b in "ACGT"], n + 1)
            records = [(tags[i], tags[i + 1], rng.choice("ACGT") * rng.randint(0, 3))
                       for i in range(n)]
            rng.shuffle(records)
            self.assertEqual([shotgun_sequence(records)], brute_directed(records))
            # Part 2 must agree on every valid Part 1 input.
            self.assertEqual(assemble_undirected(records), shotgun_sequence(records))


class Part2Tests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(assemble_undirected(PART2), "AAAATTTTCCCCGGGG")

    def test_backward_fragment(self):
        records = [("A", "B", "AC"), ("C", "B", "GT")]
        self.assertEqual(assemble_undirected(records), "ACTG")
        self.assertEqual(assemble_undirected(records, lambda text: text), "ACGT")
        self.assertEqual(assemble_undirected(records, reverse_complement), "ACAC")

    def test_start_rule(self):
        # A and C are loose. A is a start_id, so it wins although C comes first.
        self.assertEqual(assemble_undirected([("B", "C", "xy"), ("A", "B", "pq")]), "pqxy")
        # A and C tie at -1, and A appears first.
        self.assertEqual(assemble_undirected([("B", "A", "xy"), ("B", "C", "pq")]), "yxpq")
        # No loose tag: start at the first start_id.
        self.assertEqual(assemble_undirected([("B", "A", "xy"), ("B", "A", "pq")]), "xyqp")

    def test_start_when_every_tag_is_loose_and_when_the_walk_closes(self):
        # Only A and B exist and both can start. A is a start_id more often.
        records = [("B", "A", "12"), ("A", "B", "34"), ("A", "B", "56")]
        self.assertEqual(assemble_undirected(records), "214356")
        # A closed walk starts at the first start_id, whatever the balance says.
        records = [("B", "A", "12"), ("C", "A", "34"), ("C", "B", "56")]
        self.assertEqual(assemble_undirected(records), "124356")

    def test_ring_hangs_from_the_middle_of_a_line(self):
        records = [("A", "B", "1"), ("B", "E", "2"), ("C", "B", "34"),
                   ("C", "D", "5"), ("D", "B", "6")]
        self.assertEqual(assemble_undirected(records), "143562")

    def test_dead_end_is_left_for_last(self):
        # From A, the first fragment leads to the dead end D and must wait.
        records = [("A", "D", "1"), ("A", "B", "2"), ("B", "C", "3"), ("C", "A", "4")]
        self.assertEqual(assemble_undirected(records), "2341")

    def test_equal_tags_are_read_as_written(self):
        self.assertEqual(assemble_undirected([("A", "A", "xy")]), "xy")
        self.assertEqual(assemble_undirected([("A", "B", "pq"), ("B", "B", "xy")]), "pqxy")

    def test_repeats_and_mirrors(self):
        self.assertEqual(assemble_undirected(PART2 + PART2[:2]), "AAAATTTTCCCCGGGG")
        # A mirrored record is a second fragment.
        self.assertEqual(assemble_undirected([("A", "B", "xy"), ("B", "A", "yx")]), "xyyx")

    def test_no_walk(self):
        star = [("O", "A", "x"), ("O", "B", "y"), ("O", "C", "z")]
        apart = [("A", "B", "x"), ("C", "D", "y")]
        two_rings = [("A", "A", "x"), ("B", "B", "y")]
        line_and_ring = [("A", "B", "x"), ("P", "Q", "y"), ("Q", "P", "z")]
        for records in (star, apart, two_rings, line_and_ring):
            with self.subTest(records), self.assertRaises(ValueError):
                assemble_undirected(records)

    def test_random_against_brute_force(self):
        rng = random.Random(17)
        solved = failed = 0
        for _ in range(3000):
            records = random_records(rng, "ABCD"[:rng.randint(1, 4)], rng.randint(0, 6))
            expected = brute_undirected(dedupe(records))
            if expected is None:
                failed += 1
                with self.assertRaises(ValueError):
                    assemble_undirected(records)
            else:
                solved += 1
                self.assertEqual(assemble_undirected(records), expected, records)
        self.assertGreater(solved, 500)
        self.assertGreater(failed, 200)


class Part3Tests(unittest.TestCase):
    def test_example_and_empty(self):
        records = [("A", "B", "AC"), ("X", "Y", "GG"), ("C", "B", "GT")]
        self.assertEqual(assemble_chains(records), ["ACTG", "GG"])
        self.assertEqual(assemble_chains([]), [])
        self.assertEqual(assemble_directed_chains([]), [])

    def test_order_follows_the_earliest_fragment(self):
        records = [("B", "C", "2"), ("X", "Y", "9"), ("A", "B", "1")]
        self.assertEqual(assemble_chains(records), ["12", "9"])
        self.assertEqual(assemble_directed_chains(records), ["12", "9"])

    def test_empty_chain_text_is_kept(self):
        records = [("A", "B", ""), ("X", "Y", "")]
        self.assertEqual(assemble_chains(records), ["", ""])
        self.assertEqual(assemble_directed_chains(records), ["", ""])

    def test_one_bad_group_raises(self):
        with self.assertRaises(ValueError):
            assemble_chains([("P", "Q", "g"), ("O", "A", "x"), ("O", "B", "y"), ("O", "C", "z")])
        with self.assertRaises(ValueError):
            assemble_directed_chains([("A", "B", "x"), ("P", "Q", "y"), ("Q", "P", "z")])

    def test_read_backward_is_passed_on(self):
        records = [("A", "B", "AC"), ("C", "B", "GT")]
        self.assertEqual(assemble_chains(records, reverse_complement), ["ACAC"])

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(1500):
            records = random_records(rng, "ABCDEFGH", rng.randint(0, 6))
            expected = [brute_undirected(g) for g in brute_groups(dedupe(records))]
            if None in expected:
                with self.assertRaises(ValueError):
                    assemble_chains(records)
            else:
                self.assertEqual(assemble_chains(records), expected, records)

    def test_random_directed_chains(self):
        rng = random.Random(31)
        for _ in range(300):
            chains, serial = [], 0
            for _ in range(rng.randint(1, 4)):
                size = rng.randint(1, 4)
                chains.append([(f"t{serial + i}", f"t{serial + i + 1}", rng.choice("ACGT") * 2)
                               for i in range(size)])
                serial += size + 1
            records = [r for chain in chains for r in chain]
            rng.shuffle(records)
            chains.sort(key=lambda chain: min(records.index(r) for r in chain))
            expected = ["".join(r[2] for r in chain) for chain in chains]
            self.assertEqual(assemble_directed_chains(records), expected)
            self.assertEqual(assemble_chains(records), expected)


class ReportTests(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(tuple(analyze_fragments([])), (True, [], []))
        report = analyze_fragments([("A", "B", "AC"), ("X", "Y", "GG"), ("C", "B", "GT")])
        self.assertEqual(tuple(report), (True, ["ACTG", "GG"], []))

    def test_ring_example(self):
        records = [("A", "B", "AC"), ("P", "Q", "T"), ("Q", "P", "G")]
        self.assertEqual(tuple(analyze_fragments(records)), (False, ["AC"], records[1:]))

    def test_branch_ring_and_self_ring_are_ambiguous(self):
        star = [("O", "A", "x"), ("O", "B", "y"), ("O", "C", "z")]
        for records in (PART2, star, [("A", "A", "x")], [("A", "B", "x"), ("B", "B", "y")]):
            with self.subTest(records):
                self.assertEqual(tuple(analyze_fragments(records)), (False, [], records))

    def test_ambiguous_fragments_keep_input_order(self):
        records = [("P", "Q", "1"), ("R", "S", "2"), ("Q", "P", "3"), ("S", "R", "4")]
        self.assertEqual(analyze_fragments(records).ambiguous, records)

    def test_repeat_does_not_make_a_line_ambiguous(self):
        self.assertTrue(analyze_fragments([("A", "B", "x"), ("A", "B", "x")]).clean)

    def test_random_against_the_definition(self):
        rng = random.Random(41)
        for _ in range(1500):
            records = dedupe(random_records(rng, "ABCDEFGH", rng.randint(0, 6)))
            chains, bad = [], []
            for group in brute_groups(records):
                ends = [t for r in group for t in r[:2]]
                counts = sorted(ends.count(t) for t in set(ends))
                if counts == [1, 1] + [2] * (len(counts) - 2):
                    chains.append(brute_undirected(group))
                else:
                    bad += group
            bad.sort(key=records.index)
            self.assertEqual(tuple(analyze_fragments(records)), (not bad, chains, bad))


class InputTests(unittest.TestCase):
    def test_bad_records(self):
        functions = (shotgun_sequence, assemble_undirected, assemble_chains,
                     assemble_directed_chains, analyze_fragments)
        bad = [("A", "B"), ("A", "B", "x", "y"), ("", "B", "x"), ("A", "", "x"),
               (1, "B", "x"), ("A", None, "x"), ("A", "B", 5), "ABx", None]
        for function in functions:
            for record in bad:
                with self.subTest(function=function.__name__, record=record):
                    with self.assertRaises(ValueError):
                        function([record])

    def test_payload_helpers(self):
        self.assertEqual(reverse_payload("GAT"), "TAG")
        self.assertEqual(reverse_complement("GATC"), "GATC")
        self.assertEqual(reverse_complement("AAC"), "GTT")
        self.assertEqual(reverse_complement(""), "")
        with self.assertRaises(ValueError):
            reverse_complement("GAN")

    def test_long_chain_and_busy_tag(self):
        n = 100_000
        records = [(f"t{i}", f"t{i + 1}", "ACGT"[i % 4]) for i in range(n)]
        expected = "".join(r[2] for r in records)
        random.Random(5).shuffle(records)
        self.assertEqual(shotgun_sequence(records), expected)
        self.assertEqual(assemble_undirected(records), expected)
        self.assertEqual(assemble_chains(records), [expected])
        # One tag shared by many two-fragment loops must not cost quadratic time.
        loops = []
        for i in range(20_000):
            loops += [("O", f"p{i}", "A"), (f"p{i}", "O", "C")]
        self.assertEqual(assemble_chains(loops), ["AC" * 20_000])


if __name__ == "__main__":
    unittest.main()
