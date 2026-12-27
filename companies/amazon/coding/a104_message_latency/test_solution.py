import contextlib
import io
import random
import unittest

from solution import (
    Latency,
    format_latency,
    iter_sorted_latencies,
    message_latencies,
    print_latencies,
    read_log,
    summarize_by_type,
    unmatched_messages,
)

HEAD = "message_type,id,synchronized_timestamp"

# The example from the source. Its files are shown without a header.
SOURCE_SEND = ["altitude, 0, 222", "altitude, 2, 224", "altitude, 1, 223", "altitude, 3, 230"]
SOURCE_RECEIVE = ["altitude, 0, 223", "altitude, 1, 225", "altitude, 2, 226"]

SEND = [HEAD, "order,1,100", "refund,1,105", "order,2,110", "order,3,120"]
RECEIVE = [HEAD, "order,2,150", "order,1,130", "refund,1,106", "order,9,200"]


def log(*rows):
    """Return a log with the header and the given data rows."""
    return [HEAD, *rows]


def printed(send, receive):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        print_latencies(send, receive)
    return out.getvalue()


def by_id_then_type(record):
    return record[1], record[0]


def brute_force(sends, receives):
    """Try every id and type, and scan both logs for each."""
    result = []
    for ident in range(25):
        for kind in ("a", "a b", "b"):
            sent = [t for k, i, t in sends if k == kind and i == ident]
            got = [t for k, i, t in receives if k == kind and i == ident]
            if sent and got:
                result.append((kind, ident, min(got) - min(sent)))
    return result


def random_records(rng, size):
    return [
        (rng.choice(["a", "b", "a b"]), rng.choice([0, 1, 2, 9, 10, 11]), rng.randint(0, 30))
        for _ in range(size)
    ]


def rows_of(records):
    return log(*(f"{k},{i},{t}" for k, i, t in records))


class ReadLogTests(unittest.TestCase):
    def assert_bad(self, lines, line_number=None):
        with self.assertRaises(ValueError) as caught:
            list(read_log(lines))
        if line_number is not None:
            self.assertIn(f"line {line_number}", str(caught.exception))

    def test_records_in_file_order(self):
        records = list(read_log(log("b,2,7", "a,1,0")))
        self.assertEqual(records, [("b", 2, 7), ("a", 1, 0)])
        self.assertEqual(records[0].message_id, 2)
        self.assertEqual(records[0].timestamp, 7)

    def test_empty_logs(self):
        for lines in ([], ["", "  \n"], [HEAD], [HEAD + "\n", "\n"]):
            self.assertEqual(list(read_log(lines)), [])

    def test_header_is_optional(self):
        spaced = "message_type, id, synchronized_timestamp"
        for lines in (["a,1,5"], [HEAD, "a,1,5"], ["", spaced, "a,1,5"]):
            with self.subTest(lines=lines):
                self.assertEqual(list(read_log(lines)), [("a", 1, 5)])

    def test_line_endings_and_blank_lines(self):
        lines = ["\n", HEAD + "\r\n", "a,1,5\r\n", " \n", "a,2,6\n"]
        self.assertEqual(list(read_log(lines)), [("a", 1, 5), ("a", 2, 6)])

    def test_quoted_fields(self):
        for row in ('"a,b","7",5', '"a,b", "7", 5'):
            with self.subTest(row=row):
                self.assertEqual(list(read_log(log(row))), [("a,b", 7, 5)])
        self.assertEqual(list(read_log(log('"say ""hi""",1,5'))), [('say "hi"', 1, 5)])

    def test_spaces_and_tabs_around_fields_are_trimmed(self):
        self.assertEqual(list(read_log(log(" A \t, 07 ,\t5 "))), [("A", 7, 5)])
        self.assertEqual(list(read_log(log("A b,1,5"))), [("A b", 1, 5)])

    def test_wrong_header(self):
        self.assert_bad(["message_id,message_type,timestamp", "1,a,5"], 1)
        self.assert_bad(["message_type,id,timestamp"], 1)

    def test_second_header_is_a_broken_row(self):
        self.assert_bad([HEAD, "a,1,1", HEAD], 3)

    def test_wrong_field_count(self):
        self.assert_bad(log("a,1"), 2)
        self.assert_bad(log("a,1,5", "", "a,1,5,6"), 4)

    def test_empty_type_or_id(self):
        self.assert_bad(log(",1,5"), 2)
        self.assert_bad(log("  ,1,5"), 2)
        self.assert_bad(log("a,,5"), 2)

    def test_bad_numbers(self):
        for bad in ("", "-1", "+1", "1.5", "1_0", "x", "1 0", "\u00b2", "\u0663", "\uff15"):
            with self.subTest(bad=bad):
                self.assert_bad(log("a,1," + bad), 2)
                self.assert_bad(log(f"a,{bad},1"), 2)

    def test_broken_quotes(self):
        self.assert_bad(log('"a,1,5', "b,1,5"), 2)
        self.assert_bad(log('"a"x,1,5'), 2)


class MessageLatencyTests(unittest.TestCase):
    def test_source_example(self):
        expected = [("altitude", 0, 1), ("altitude", 1, 2), ("altitude", 2, 2)]
        self.assertEqual(message_latencies(SOURCE_SEND, SOURCE_RECEIVE), expected)
        self.assertEqual(
            printed(SOURCE_SEND, SOURCE_RECEIVE),
            "altitude, 0, 1\naltitude, 1, 2\naltitude, 2, 2\n",
        )

    def test_example_2(self):
        result = message_latencies(SEND, RECEIVE)
        self.assertEqual(result, [("order", 1, 30), ("refund", 1, 1), ("order", 2, 40)])
        self.assertEqual(result[0].latency, 30)
        self.assertEqual(printed(SEND, RECEIVE), "order, 1, 30\nrefund, 1, 1\norder, 2, 40\n")

    def test_example_3(self):
        cases = [
            (["order,1,100", "order,1,90"], ["order,1,140", "order,1,125"], "order, 1, 35\n"),
            (["order,1,100"], ["order,1,97"], "order, 1, -3\n"),
            (["order,7,100"], ["order,07,130"], "order, 7, 30\n"),
            (['"a,b",1,5'], ['"a,b",1,5'], '"a,b", 1, 0\n'),
        ]
        for send, receive, expected in cases:
            with self.subTest(send=send):
                self.assertEqual(printed(log(*send), log(*receive)), expected)

    def test_earliest_time_when_it_comes_first(self):
        send = log("a,1,90", "a,1,100")
        receive = log("a,1,125", "a,1,140")
        self.assertEqual(message_latencies(send, receive), [("a", 1, 35)])

    def test_ids_sort_as_numbers_and_ties_by_type(self):
        rows = log("b,10,1", "c,2,1", "a,10,1", "z,9,1")
        self.assertEqual(
            [item[:2] for item in message_latencies(rows, rows)],
            [("c", 2), ("z", 9), ("a", 10), ("b", 10)],
        )

    def test_same_id_under_two_types_does_not_match(self):
        self.assertEqual(message_latencies(log("a,1,1"), log("b,1,2")), [])

    def test_time_zero(self):
        self.assertEqual(message_latencies(log("a,0,0"), log("a,0,0")), [("a", 0, 0)])

    def test_empty_sides(self):
        self.assertEqual(message_latencies([], []), [])
        self.assertEqual(message_latencies(SEND, []), [])
        self.assertEqual(message_latencies([], RECEIVE), [])

    def test_one_pass_iterables(self):
        self.assertEqual(len(message_latencies(iter(SEND), iter(RECEIVE))), 3)

    def test_unmatched_bad_rows_still_raise(self):
        with self.assertRaises(ValueError):
            message_latencies([], log("a,1,x"))
        with self.assertRaises(ValueError):
            message_latencies(log("a,1,x"), [])

    def test_error_names_the_line_and_counts_blank_lines(self):
        for bad in ("a,1,x", "a,1", '"",1,5', "a,1,5,"):
            with self.subTest(bad=bad), self.assertRaises(ValueError) as caught:
                message_latencies(SEND, ["", HEAD, " ", "a,1,1", "", bad])
            self.assertIn("line 6", str(caught.exception))

    def test_large_timestamps_are_exact(self):
        big = 2**63 - 1
        self.assertEqual(
            message_latencies(log("a,1,1"), log(f"a,1,{big}")), [("a", 1, big - 1)]
        )

    def test_format_quotes_only_when_needed(self):
        self.assertEqual(format_latency(Latency("a", 1, -3)), "a, 1, -3")
        self.assertEqual(format_latency(Latency("a,b", 2, 3)), '"a,b", 2, 3')
        self.assertEqual(format_latency(Latency('x"y', 2, 3)), '"x""y", 2, 3')

    def test_output_can_be_read_back(self):
        # Quotes, commas, inner spaces and unusual characters survive one round trip.
        rng = random.Random(4)
        alphabet = 'a", \u2028\u0663'
        for _ in range(500):
            kind = "x" + "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 5))) + "y"
            row = format_latency(Latency(kind, rng.randint(0, 99), rng.randint(0, 9)))
            with self.subTest(row=row):
                records = list(read_log(log(row)))
                self.assertEqual([r.message_type for r in records], [kind])
                self.assertEqual(format_latency(Latency(*records[0])), row)

    def test_repeats_mixed_with_other_messages(self):
        send = log("a,1,9", "b,1,4", "a,1,3", "b,1,6", "a,1,5")
        receive = log("b,1,9", "a,1,20", "c,1,0", "a,1,2", "b,1,7", "a,1,8")
        self.assertEqual(message_latencies(send, receive), [("a", 1, -1), ("b", 1, 3)])

    def test_random_against_brute_force(self):
        rng = random.Random(104)
        for _ in range(500):
            sends = random_records(rng, rng.randint(0, 14))
            receives = random_records(rng, rng.randint(0, 14))
            expected = brute_force(sends, receives)
            self.assertEqual(
                message_latencies(rows_of(sends), rows_of(receives)), expected
            )
            sends.sort(key=by_id_then_type)
            receives.sort(key=by_id_then_type)
            self.assertEqual(
                list(iter_sorted_latencies(rows_of(sends), rows_of(receives))), expected
            )

    def test_many_rows(self):
        count = 50_000
        send = log(*(f"t,{i},{i}" for i in range(count)))
        receive = log(*(f"t,{i},{2 * i}" for i in reversed(range(count))))
        result = message_latencies(send, receive)
        self.assertEqual(len(result), count)
        self.assertEqual(result[-1], ("t", count - 1, count - 1))


class UnmatchedTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            unmatched_messages(SEND, RECEIVE), ([("order", 3)], [("order", 9)])
        )

    def test_order_and_repeats(self):
        send = log("b,1,1", "a,1,1", "b,1,2")
        receive = log("d,1,1", "c,1,1", "d,1,0")
        self.assertEqual(
            unmatched_messages(send, receive),
            ([("b", 1), ("a", 1)], [("d", 1), ("c", 1)]),
        )

    def test_empty(self):
        self.assertEqual(unmatched_messages([], []), ([], []))


class SummaryTests(unittest.TestCase):
    def test_types_are_sorted_and_separate(self):
        items = [Latency("b", 1, 9), Latency("a", 1, 4), Latency("b", 2, -2)]
        result = summarize_by_type(items, 50)
        self.assertEqual(result, [("a", 1, 4, 4, 4), ("b", 2, -2, 9, -2)])
        self.assertEqual(result[1].percentile, -2)

    def test_percentile_positions(self):
        items = [Latency("a", v, v) for v in (40, 10, 30, 20)]
        for percent, value in [(1, 10), (25, 10), (26, 20), (50, 20), (75, 30), (76, 40), (100, 40)]:
            with self.subTest(percent=percent):
                self.assertEqual(summarize_by_type(items, percent)[0].percentile, value)

    def test_empty(self):
        self.assertEqual(summarize_by_type([], 99), [])

    def test_bad_percent(self):
        for bad in (0, -1, 101, 50.0, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                summarize_by_type([], bad)


class SortedLogTests(unittest.TestCase):
    def test_matches_in_id_order(self):
        send = log("c,0,1", "a,1,5", "a,2,9", "a,2,6", "b,3,1")
        receive = log("b,0,3", "a,2,10", "a,2,8", "b,3,4", "d,4,1")
        self.assertEqual(
            list(iter_sorted_latencies(send, receive)), [("a", 2, 2), ("b", 3, 3)]
        )

    def test_ids_sort_as_numbers(self):
        rows = log("a,9,1", "a,10,1")
        self.assertEqual(len(list(iter_sorted_latencies(rows, rows))), 2)

    def test_empty(self):
        self.assertEqual(list(iter_sorted_latencies([], SEND[:2])), [])
        self.assertEqual(list(iter_sorted_latencies([], [])), [])

    def test_unsorted_raises_on_either_side(self):
        for bad in (log("a,2,1", "a,1,1"), log("b,1,1", "a,1,1")):
            for send, receive in [(bad, []), ([], bad), (bad, log("b,1,1"))]:
                with self.subTest(send=send), self.assertRaises(ValueError):
                    list(iter_sorted_latencies(send, receive))

    def test_bad_rows_after_the_other_log_ends_still_raise(self):
        short = log("a,1,1")
        for bad in (log("a,1,1", "a,3,1", "a,4,1", "a,2,1"),
                    log("a,1,1", "a,3,1", "a,4,1", "a,5,x")):
            for send, receive in [(bad, short), (short, bad)]:
                with self.subTest(send=send), self.assertRaises(ValueError):
                    list(iter_sorted_latencies(send, receive))

    def test_split_repeats_raise(self):
        with self.assertRaises(ValueError):
            list(iter_sorted_latencies(log("a,1,1", "a,2,1", "a,1,1"), []))

    def test_does_not_read_everything_first(self):
        read = [0, 0]

        def counted(side):
            yield HEAD
            for number in range(1000, 2000):
                read[side] += 1
                yield f"a,{number},{number + side}"

        results = iter_sorted_latencies(counted(0), counted(1))
        self.assertEqual(next(results), ("a", 1000, 1))
        self.assertLess(max(read), 10)
        self.assertEqual(len(list(results)), 999)


class ReviewTests(unittest.TestCase):
    def test_leading_zeros_merge_into_one_message(self):
        send = log("a,007,50", "a,7,40")
        receive = log("a,07,90", "a,7,45")
        self.assertEqual(message_latencies(send, receive), [("a", 7, 5)])
        self.assertEqual(unmatched_messages(send, receive), ([], []))

    def test_types_that_differ_by_case_or_width(self):
        rows = log("b,1,1", "B,1,1", "\uff22,1,1")
        self.assertEqual(
            [item.message_type for item in message_latencies(rows, rows)],
            ["B", "b", "\uff22"],
        )


if __name__ == "__main__":
    unittest.main()
