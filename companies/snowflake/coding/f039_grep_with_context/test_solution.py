import itertools
import random
import unittest
import weakref

from solution import (
    BLOCK_SEPARATOR,
    SelectedLine,
    context_per_match,
    find_blocks,
    grep_context,
    grep_report,
    stream_context,
)

DOC = [
    "INVOICE 1042",
    "Customer: Lake Foods",
    "Item: flour",
    "Total: 80",
    "Paid in full",
    "INVOICE 1043",
    "Customer: Hill Bakery",
    "Item: sugar",
    "Total: 45",
    "Payment late",
]


def pick(*numbers):
    return [DOC[number - 1] for number in numbers]


def brute_numbers(lines, pattern, before, after):
    """Test each line against every match, straight from the definition."""
    matches = [i for i, line in enumerate(lines, 1) if pattern in line]
    chosen = [
        n
        for n in range(1, len(lines) + 1)
        if any(m - before <= n <= m + after for m in matches)
    ]
    return chosen, set(matches)


class TestGrepContext(unittest.TestCase):
    def test_example_1_two_blocks(self):
        self.assertEqual(grep_context(DOC, "Total", 1, 1), pick(3, 4, 5, 8, 9, 10))

    def test_example_2_clipped_at_top(self):
        self.assertEqual(grep_context(DOC, "INVOICE", 1, 2), pick(1, 2, 3, 5, 6, 7, 8))

    def test_example_3_overlap_once(self):
        self.assertEqual(grep_context(DOC, "Item", 1, 4), DOC[1:])

    def test_example_4_case_matters(self):
        self.assertEqual(grep_context(DOC, "total", 3, 3), [])

    def test_defaults_give_matches_only(self):
        self.assertEqual(grep_context(DOC, "Customer"), pick(2, 7))

    def test_counts_are_not_swapped(self):
        self.assertEqual(grep_context(DOC, "Paid", 2, 0), pick(3, 4, 5))
        self.assertEqual(grep_context(DOC, "Paid", 0, 2), pick(5, 6, 7))

    def test_empty_document(self):
        self.assertEqual(grep_context([], "x", 2, 2), [])
        self.assertEqual(grep_context([], "", 2, 2), [])

    def test_empty_pattern_matches_every_line(self):
        self.assertEqual(grep_context(["a", "", "b"], ""), ["a", "", "b"])

    def test_equal_text_at_different_positions(self):
        lines = ["same", "hit", "same", "same"]
        self.assertEqual(grep_context(lines, "hit", 1, 2), lines)

    def test_neighboring_matches(self):
        lines = ["a", "hit 1", "hit 2", "b", "c"]
        self.assertEqual(grep_context(lines, "hit", 1, 1), ["a", "hit 1", "hit 2", "b"])

    def test_pattern_is_plain_text(self):
        self.assertEqual(grep_context(["a.c", "abc", "a*"], "a.c"), ["a.c"])
        self.assertEqual(grep_context(["(", "x"], "("), ["("])

    def test_counts_larger_than_document(self):
        self.assertEqual(grep_context(DOC, "Paid", 10**30, 10**30), DOC)

    def test_input_is_not_changed(self):
        lines = list(DOC)
        grep_context(lines, "Total", 2, 2)
        self.assertEqual(lines, DOC)

    def test_large_overlap_is_fast(self):
        lines = ["hit"] * 50_000
        self.assertEqual(len(grep_context(lines, "hit", 50_000, 50_000)), 50_000)


class TestInvalidCounts(unittest.TestCase):
    def test_every_function_rejects_bad_counts(self):
        functions = (grep_context, find_blocks, stream_context, grep_report, context_per_match)
        for function in functions:
            for before, after in ((-1, 0), (0, -1), (True, 0), (0, 1.5), ("1", 0), (0, None)):
                with self.subTest(function=function.__name__, before=before, after=after):
                    # stream_context must raise here, before any next() call.
                    with self.assertRaises(ValueError):
                        function(DOC, "Total", before, after)


class TestFindBlocks(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_blocks(DOC, "Total", 1, 1), [(3, 5), (8, 10)])
        self.assertEqual(find_blocks(DOC, "INVOICE", 1, 2), [(1, 3), (5, 8)])
        self.assertEqual(find_blocks(DOC, "Item", 1, 4), [(2, 10)])
        self.assertEqual(find_blocks(DOC, "total", 1, 4), [])

    def test_touching_blocks_join_and_a_gap_of_one_does_not(self):
        lines = ["", "hit", "", "", "hit", ""]
        self.assertEqual(find_blocks(lines, "hit", 1, 1), [(1, 6)])
        lines = ["", "hit", "", "", "", "hit", ""]
        self.assertEqual(find_blocks(lines, "hit", 1, 1), [(1, 3), (5, 7)])

    def test_zero_counts_join_neighbors(self):
        self.assertEqual(find_blocks(["hit", "hit", "", "hit"], "hit"), [(1, 2), (4, 4)])


class TestGrepReport(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(
            grep_report(DOC, "Total", 1, 1),
            [
                "3-Item: flour",
                "4:Total: 80",
                "5-Paid in full",
                "--",
                "8-Item: sugar",
                "9:Total: 45",
                "10-Payment late",
            ],
        )

    def test_separator_constant(self):
        self.assertEqual(BLOCK_SEPARATOR, "--")

    def test_touching_blocks_have_no_separator(self):
        lines = ["a", "hit", "b", "c", "hit", "d"]
        self.assertNotIn("--", grep_report(lines, "hit", 1, 1))

    def test_gap_of_one_has_a_separator(self):
        lines = ["hit", "a", "b", "hit"]
        self.assertEqual(grep_report(lines, "hit", 0, 1), ["1:hit", "2-a", "--", "4:hit"])

    def test_no_leading_separator(self):
        self.assertEqual(grep_report(["a", "b", "hit"], "hit", 1, 0), ["2-b", "3:hit"])

    def test_zero_counts_have_no_separator(self):
        self.assertEqual(grep_report(["hit", "", "hit"], "hit"), ["1:hit", "3:hit"])

    def test_match_inside_other_context_keeps_colon(self):
        self.assertEqual(
            grep_report(["hit", "hit", "a"], "hit", 2, 2), ["1:hit", "2:hit", "3-a"]
        )

    def test_options_pass_through(self):
        self.assertEqual(grep_report(DOC, "PAID", ignore_case=True), ["5:Paid in full"])
        self.assertEqual(grep_report(DOC, r"^Pay", use_regex=True), ["10:Payment late"])
        self.assertEqual(grep_report(["a", "b"], "a", invert=True), ["2:b"])


class TestStreamContext(unittest.TestCase):
    def test_records(self):
        self.assertEqual(
            list(stream_context(iter(["a", "b", "hit", "c", "d"]), "hit", 1, 1)),
            [
                SelectedLine(2, "b", False),
                SelectedLine(3, "hit", True),
                SelectedLine(4, "c", False),
            ],
        )

    def test_match_restarts_trailing_context(self):
        lines = ["hit", "a", "hit", "b", "c", "d"]
        numbers = [r.number for r in stream_context(lines, "hit", 0, 2)]
        self.assertEqual(numbers, [1, 2, 3, 4, 5])

    def test_trailing_lines_are_not_repeated_as_leading_context(self):
        lines = ["hit", "a", "b", "hit"]
        numbers = [r.number for r in stream_context(lines, "hit", 3, 1)]
        self.assertEqual(numbers, [1, 2, 3, 4])

    def test_yields_without_reading_ahead(self):
        reads = []

        def source():
            for number in itertools.count(1):
                reads.append(number)
                yield "hit" if number % 5 == 0 else "x"

        stream = stream_context(source(), "hit", 2, 1)
        self.assertEqual(reads, [])
        seen = [(next(stream).number, reads[-1]) for _ in range(8)]
        self.assertEqual(
            seen, [(3, 5), (4, 5), (5, 5), (6, 6), (8, 10), (9, 10), (10, 10), (11, 11)]
        )

    def test_does_not_keep_old_lines(self):
        class Text(str):
            """A str that supports weak references."""

        alive = weakref.WeakSet()
        peak = 0

        def source():
            nonlocal peak
            for number in range(2_000):
                line = Text(f"line {number}")
                alive.add(line)
                peak = max(peak, len(alive))
                yield line

        self.assertEqual(list(stream_context(source(), "absent", 10, 10)), [])
        self.assertLessEqual(peak, 20)

    def test_huge_counts(self):
        records = stream_context(DOC, "Paid", 10**30, 10**30)
        self.assertEqual([r.text for r in records], DOC)

    def test_ignore_case(self):
        records = stream_context(["TOTAL", "Stra\u00dfe", "x"], "total", ignore_case=True)
        self.assertEqual([r.number for r in records], [1])
        records = stream_context(["Stra\u00dfe", "x"], "STRASSE", ignore_case=True)
        self.assertEqual([r.number for r in records], [1])

    def test_regex(self):
        records = stream_context(DOC, r"\d{4}$", use_regex=True)
        self.assertEqual([r.number for r in records], [1, 6])
        records = stream_context(DOC, r"^invoice", use_regex=True, ignore_case=True)
        self.assertEqual([r.number for r in records], [1, 6])

    def test_regex_that_fails_without_re_error(self):
        for pattern in ("a{99999999999999999999}", "(" * 20_000 + ")" * 20_000):
            with self.subTest(size=len(pattern)), self.assertRaises(ValueError):
                stream_context(DOC, pattern, use_regex=True)

    def test_other_digits_are_different_plain_text(self):
        lines = ["Total: \u0664\u0665", "Total: 45"]
        records = stream_context(lines, "45", ignore_case=True)
        self.assertEqual([r.number for r in records], [2])
        self.assertEqual(grep_context(lines, "\u0664"), lines[:1])

    def test_bad_regex_raises_at_the_call(self):
        with self.assertRaises(ValueError):
            stream_context(DOC, "(", use_regex=True)

    def test_invert_with_context(self):
        records = list(stream_context(["a", "a", "b", "a"], "a", 1, 0, invert=True))
        self.assertEqual(records, [(2, "a", False), (3, "b", True)])


class TestContextPerMatch(unittest.TestCase):
    def test_lines_repeat_across_matches(self):
        self.assertEqual(
            context_per_match(DOC, "Item", 1, 4), [pick(2, 3, 4, 5, 6, 7), pick(7, 8, 9, 10)]
        )

    def test_clipped_at_top(self):
        self.assertEqual(context_per_match(["a", "hit", "b"], "hit", 5, 0), [["a", "hit"]])

    def test_no_match(self):
        self.assertEqual(context_per_match(DOC, "zzz", 1, 1), [])


class TestAgainstBruteForce(unittest.TestCase):
    def test_random_documents(self):
        rng = random.Random(39)
        for _ in range(4_000):
            size = rng.randrange(0, 16)
            alphabet = rng.choice(["ab", "abcdefgh"])
            lines = [
                "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 4)))
                for _ in range(size)
            ]
            pattern = rng.choice(["a", "b", "ab", "aa", ""])
            before, after = rng.randrange(0, 6), rng.randrange(0, 6)
            numbers, matches = brute_numbers(lines, pattern, before, after)
            case = (lines, pattern, before, after)

            self.assertEqual(
                grep_context(*case), [lines[n - 1] for n in numbers], case
            )
            self.assertEqual(
                list(stream_context(iter(lines), pattern, before, after)),
                [(n, lines[n - 1], n in matches) for n in numbers],
                case,
            )

            blocks = []
            report = []
            for n in numbers:
                if n - 1 in numbers:
                    blocks[-1][1] = n
                else:
                    if blocks and before + after > 0:
                        report.append("--")
                    blocks.append([n, n])
                report.append(str(n) + (":" if n in matches else "-") + lines[n - 1])
            self.assertEqual(find_blocks(*case), [tuple(b) for b in blocks], case)
            self.assertEqual(grep_report(*case), report, case)
            self.assertEqual(
                context_per_match(*case),
                [
                    [lines[n - 1] for n in range(1, size + 1) if m - before <= n <= m + after]
                    for m in sorted(matches)
                ],
                case,
            )


if __name__ == "__main__":
    unittest.main()
