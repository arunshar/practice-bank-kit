import random
import unittest

from solution import (
    find_bursts,
    parse_login_lines,
    rank_failed_logins,
    rank_failed_pairs,
    top_failed_logins,
)

EXAMPLE_1 = [
    ["192.168.1.1", "server-a", "failed"],
    ["192.168.1.1", "server-b", "failed"],
    ["192.168.1.1", "server-a", "success"],
    ["10.0.0.2", "server-a", "failed"],
    ["10.0.0.2", "server-a", "failed"],
    ["10.0.0.2", "server-c", "failed"],
]


def slow_pairs(logs):
    """Count by rescanning the whole log for each pair, then pick the best row again and again."""
    left = []
    for entry in logs:
        pair = (entry[0], entry[1])
        count = sum(1 for e in logs if (e[0], e[1]) == pair and e[2] == "failed")
        row = (entry[0], entry[1], count)
        if count and row not in left:
            left.append(row)
    ordered = []
    while left:
        best = left[0]
        for row in left[1:]:
            if row[2] > best[2] or (row[2] == best[2] and row[:2] < best[:2]):
                best = row
        ordered.append(best)
        left.remove(best)
    return ordered


def slow_rank(logs):
    """Use the slow pair ranking on a log in which every machine has the same name."""
    return [ip for ip, _, _ in slow_pairs([[ip, "m", status] for ip, _, status in logs])]


def slow_bursts(events, window, threshold):
    found = set()
    for start, _, _ in events:
        for _, ip, _ in events:
            hits = [t for t, other, status in events
                    if other == ip and status == "failed" and start <= t < start + window]
            if len(hits) >= threshold:
                found.add(ip)
    return sorted(found)


class RankTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(rank_failed_logins(EXAMPLE_1), ["10.0.0.2", "192.168.1.1"])
        self.assertEqual(rank_failed_logins([["10.0.0.1", "server-a", "failed"],
                                             ["10.0.0.2", "server-a", "failed"]]),
                         ["10.0.0.1", "10.0.0.2"])
        self.assertEqual(rank_failed_logins([["192.168.1.1", "server-a", "success"]]), [])

    def test_empty_log(self):
        self.assertEqual(rank_failed_logins([]), [])

    def test_ties_use_text_order(self):
        logs = [[ip, "m", "failed"] for ip in ("10.0.0.9", "9.0.0.1", "10.0.0.10", "10.0.0.2")]
        self.assertEqual(rank_failed_logins(logs), ["10.0.0.10", "10.0.0.2", "10.0.0.9", "9.0.0.1"])

    def test_count_goes_before_text(self):
        logs = [["a", "m", "failed"]] + [["b", "m", "failed"]] * 2 + [["a", "m", "success"]] * 5
        self.assertEqual(rank_failed_logins(logs), ["b", "a"])

    def test_counts_are_numbers(self):
        logs = [["a", "m", "failed"]] * 9 + [["b", "m", "failed"]] * 10
        self.assertEqual(rank_failed_logins(logs), ["b", "a"])

    def test_input_unchanged_and_tuples_accepted(self):
        logs = [list(entry) for entry in EXAMPLE_1]
        rank_failed_logins(logs)
        self.assertEqual(logs, EXAMPLE_1)
        self.assertEqual(rank_failed_logins(tuple(map(tuple, logs))), ["10.0.0.2", "192.168.1.1"])

    def test_bad_entries(self):
        for bad in (["1.1.1.1", "m"], ["1.1.1.1", "m", "failed", "x"], [], ["1.1.1.1", "m", "FAILED"],
                    ["1.1.1.1", "m", ""], ["", "m", "failed"], ["1.1.1.1", "", "success"],
                    [1, "m", "failed"], ["1.1.1.1", None, "failed"], "abc", None, 7, ["1.1.1.1", "m", "fail"]):
            for fn in (rank_failed_logins, rank_failed_pairs, lambda logs: top_failed_logins(logs, 1)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    fn([["2.2.2.2", "m", "failed"], bad])

    def test_source_size_limit(self):
        logs = [[f"10.0.{i % 200}.{i % 250}", "m", "failed"] for i in range(10**5)]
        ranked = rank_failed_logins(logs)
        self.assertEqual(len(ranked), 1000)
        self.assertEqual(ranked, sorted(ranked))  # every IP has 100 failures


class PairTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(rank_failed_pairs(EXAMPLE_1),
                         [("10.0.0.2", "server-a", 2), ("10.0.0.2", "server-c", 1),
                          ("192.168.1.1", "server-a", 1), ("192.168.1.1", "server-b", 1)])

    def test_joined_text_is_not_a_key(self):
        logs = [["a", "bc", "failed"], ["ab", "c", "failed"]]
        self.assertEqual(rank_failed_pairs(logs), [("a", "bc", 1), ("ab", "c", 1)])
        self.assertEqual(rank_failed_pairs([]), [])


class ParseTests(unittest.TestCase):
    def test_valid_damaged_and_blank_lines(self):
        lines = ["10.0.0.1 server-a failed", "  10.0.0.2\tserver-b   success\n", "", "   ",
                 "10.0.0.3 server-a", "10.0.0.3 server-a failed now", "10.0.0.3 server-a Failed"]
        entries, skipped = parse_login_lines(lines)
        self.assertEqual(entries, [("10.0.0.1", "server-a", "failed"),
                                   ("10.0.0.2", "server-b", "success")])
        self.assertEqual(skipped, 5)
        self.assertEqual(rank_failed_logins(entries), ["10.0.0.1"])

    def test_empty_and_single_string(self):
        self.assertEqual(parse_login_lines([]), ([], 0))
        with self.assertRaises(ValueError):
            parse_login_lines("10.0.0.1 server-a failed")


class TopTests(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(top_failed_logins(EXAMPLE_1, 1), ["10.0.0.2"])
        self.assertEqual(top_failed_logins(EXAMPLE_1, 2), ["10.0.0.2", "192.168.1.1"])
        self.assertEqual(top_failed_logins(EXAMPLE_1, 9), ["10.0.0.2", "192.168.1.1"])
        self.assertEqual(top_failed_logins([], 3), [])
        tied = [[ip, "m", "failed"] for ip in "dbca"]
        self.assertEqual(top_failed_logins(tied, 2), ["a", "b"])

    def test_bad_k(self):
        for k in (0, -1, 1.0, True, None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                top_failed_logins(EXAMPLE_1, k)


class BurstTests(unittest.TestCase):
    def test_window_edge(self):
        events = [(0, "a", "failed"), (5, "a", "failed"), (10, "a", "failed")]
        self.assertEqual(find_bursts(events, 10, 3), [])
        self.assertEqual(find_bursts(events, 11, 3), ["a"])
        self.assertEqual(find_bursts(events, 5, 2), [])
        self.assertEqual(find_bursts(events, 6, 2), ["a"])

    def test_successes_and_other_ips_do_not_count(self):
        events = [(0, "b", "failed"), (0, "a", "failed"), (1, "a", "success"), (1, "b", "failed")]
        self.assertEqual(find_bursts(events, 60, 2), ["b"])
        self.assertEqual(find_bursts(events, 60, 1), ["a", "b"])
        self.assertEqual(find_bursts([], 60, 1), [])

    def test_same_second(self):
        self.assertEqual(find_bursts([(3, "a", "failed")] * 4, 1, 4), ["a"])
        self.assertEqual(find_bursts([(3, "a", "failed")] * 4, 1, 5), [])

    def test_bad_input(self):
        for events, window, threshold in [
            ([(5, "a", "failed"), (4, "a", "failed")], 10, 2),
            ([(5, "a", "maybe")], 10, 2), ([(5.5, "a", "failed")], 10, 2),
            ([("5", "a", "failed")], 10, 2), ([], 0, 2), ([], 10, 0), ([], 1.5, 2), ([], 10, True),
        ]:
            with self.subTest(events=events), self.assertRaises(ValueError):
                find_bursts(events, window, threshold)


class RandomTests(unittest.TestCase):
    def test_against_the_slow_versions(self):
        rng = random.Random(119)
        for _ in range(600):
            logs = [[rng.choice(["10.0.0.1", "10.0.0.10", "10.0.0.2", "9.9.9.9"]),
                     rng.choice(["web", "db"]), rng.choice(["failed", "failed", "success"])]
                    for _ in range(rng.randint(0, 16))]
            expected = slow_rank(logs)
            self.assertEqual(rank_failed_logins(logs), expected, logs)
            self.assertEqual(rank_failed_pairs(logs), slow_pairs(logs), logs)
            k = rng.randint(1, 5)
            self.assertEqual(top_failed_logins(logs, k), expected[:k], (logs, k))

    def test_bursts_against_the_slow_version(self):
        rng = random.Random(911)
        for _ in range(600):
            times = sorted(rng.randint(0, 15) for _ in range(rng.randint(0, 14)))
            events = [(t, rng.choice("abc"), rng.choice(["failed", "failed", "success"])) for t in times]
            window, threshold = rng.randint(1, 8), rng.randint(1, 4)
            self.assertEqual(find_bursts(events, window, threshold),
                             slow_bursts(events, window, threshold), (events, window, threshold))


class AdversarialTests(unittest.TestCase):
    def test_numbers_beyond_the_machine_word(self):
        huge = 10**30
        self.assertEqual(top_failed_logins(EXAMPLE_1, huge), ["10.0.0.2", "192.168.1.1"])
        events = [(t, "a", "failed") for t in (0, huge, huge + 1)]
        self.assertEqual(find_bursts(events, 2, 2), ["a"])
        self.assertEqual(find_bursts(events, huge, 3), [])
        self.assertEqual(find_bursts(events, huge + 2, 3), ["a"])
        self.assertEqual(find_bursts(events, huge, huge), [])

    def test_burst_that_crosses_a_fixed_block(self):
        # Blocks such as 0 to 9 and 10 to 19 would each see only two failures.
        events = [(8, "a", "failed"), (9, "b", "failed"), (9, "a", "failed"), (10, "b", "success"),
                  (10, "a", "failed"), (11, "a", "failed"), (30, "b", "failed")]
        self.assertEqual(find_bursts(events, 4, 4), ["a"])
        self.assertEqual(find_bursts(events, 3, 4), [])

    def test_log_from_a_generator_with_prefix_ties(self):
        ips = ["10.0.0.10", "10.0.0.1", "10.0.0.100", "10.0.0.1 ", "10.0.0.1"]
        ranked = ["10.0.0.1", "10.0.0.1 ", "10.0.0.10", "10.0.0.100"]
        self.assertEqual(rank_failed_logins([ip, "m", "failed"] for ip in ips), ranked)
        self.assertEqual(top_failed_logins(([ip, "m", "failed"] for ip in ips), 3), ranked[:3])


if __name__ == "__main__":
    unittest.main()
