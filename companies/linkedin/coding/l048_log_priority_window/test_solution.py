import random
import unittest

from solution import (
    PRIORITY_ORDER,
    LogArchive,
    LogRecord,
    check_grouping,
    format_record,
    group_by_priority,
    logs_in_priority_windows,
    logs_in_trailing_window,
    logs_in_window,
    parse_log,
)

TEXT = """
100|INFO|web|request started
130|error|db|connection lost
60|WARN|web|slow response
119|DEBUG|api|cache miss
120|INFO|api|retry 1|2
130|ERROR|api|request failed
179|FATAL|db|disk full
180|INFO|web|request started
"""
# These run at import time, so a blank exercise keeps the existing parser and formatter.
LOGS = parse_log(TEXT)
LINES = [format_record(record) for record in LOGS]
START, LOST, SLOW, MISS, RETRY, FAILED, DISK, AGAIN = LOGS

LEVELS = ["FATAL", "ERROR", "WARN", "INFO", "DEBUG"]
BAD_TIMES = [-1, 1.5, "3", None, True]
BAD_LENGTHS = [0, -1, 1.5, "3", None, True]
BAD_RECORDS = [
    LogRecord(1, "NOTICE", "web", "m"),
    LogRecord(1, "error", "web", "m"),
    LogRecord(1, None, "web", "m"),
    LogRecord(-1, "INFO", "web", "m"),
    LogRecord(True, "INFO", "web", "m"),
    LogRecord(1.0, "INFO", "web", "m"),
]


def brute_order(records):
    """Repeatedly take the first record with the smallest timestamp."""
    left = list(records)
    result = []
    while left:
        best = 0
        for i in range(1, len(left)):
            if left[i].timestamp < left[best].timestamp:
                best = i
        result.append(left.pop(best))
    return result


def brute_groups(records):
    return {lv: brute_order([r for r in records if r.priority == lv]) for lv in LEVELS}


def brute_window(records, at, size):
    start = 0
    while start + size <= at:
        start += size
    seconds = range(start, start + size)
    return brute_order([r for r in records if r.timestamp in seconds])


def brute_trailing(records, at, size):
    seconds = [at - back for back in range(size)]
    return brute_order([r for r in records if r.timestamp in seconds])


def random_logs(rng, count, last):
    return [
        LogRecord(rng.randint(0, last), rng.choice(LEVELS), rng.choice("ab"), str(rng.randint(0, 3)))
        for _ in range(count)
    ]


def valid(records):
    for r in records:
        if type(r.timestamp) is not int or r.timestamp < 0 or r.priority not in LEVELS:
            raise ValueError("bad record")


# One correct grouping function and several wrong ones, used to judge check_grouping.
def right(records):
    valid(records)
    return brute_groups(records)


def drops_empty_levels(records):
    return {k: v for k, v in right(records).items() if v}


def alphabetical_keys(records):
    return dict(sorted(right(records).items()))


def least_urgent_first(records):
    return dict(reversed(list(right(records).items())))


def keeps_input_order(records):
    valid(records)
    return {lv: [r for r in records if r.priority == lv] for lv in LEVELS}


def ties_by_message(records):
    return {k: sorted(v, key=lambda r: (r.timestamp, r.message)) for k, v in right(records).items()}


def ties_reversed(records):
    return right(list(reversed(records)))


def latest_first(records):
    return {k: sorted(v, key=lambda r: -r.timestamp) for k, v in right(records).items()}


def removes_repeats(records):
    return right(list(dict.fromkeys(records)))


def ignores_unknown_level(records):
    return right([r for r in records if r.priority in LEVELS])


def accepts_lower_case(records):
    return right([LogRecord(r.timestamp, r.priority.upper(), r.service, r.message) for r in records])


def accepts_negative_time(records):
    return brute_groups(records) if all(r.priority in LEVELS for r in records) else right(records)


def sorts_the_input(records):
    result = right(records)
    records.sort(key=lambda r: r.timestamp)
    return result


def ties_by_message_descending(records):
    result = {}
    for level, group in right(records).items():
        by_message = sorted(group, key=lambda r: r.message, reverse=True)
        result[level] = sorted(by_message, key=lambda r: r.timestamp)
    return result


def times_as_text(records):
    return {k: sorted(v, key=lambda r: str(r.timestamp)) for k, v in right(records).items()}


def accepts_boolean_and_float_times(records):
    for r in records:
        if r.timestamp < 0 or r.priority not in LEVELS:
            raise ValueError("bad record")
    return brute_groups(records)


def checks_last_record_only(records):
    valid(records[-1:])
    return brute_groups(records)


def checks_first_record_only(records):
    valid(records[:1])
    return brute_groups(records)


def crashes_on_empty(records):
    records[0]
    return right(records)


WRONG = [
    drops_empty_levels, alphabetical_keys, least_urgent_first, keeps_input_order,
    ties_by_message, ties_reversed, latest_first, removes_repeats, ignores_unknown_level,
    accepts_lower_case, accepts_negative_time, sorts_the_input, crashes_on_empty,
    ties_by_message_descending, times_as_text, accepts_boolean_and_float_times,
    checks_last_record_only, checks_first_record_only,
]


class ExistingCodeTest(unittest.TestCase):
    def test_parser_and_formatter_still_work(self):
        self.assertEqual(tuple(PRIORITY_ORDER), tuple(LEVELS))
        self.assertEqual(LOST, LogRecord(130, "ERROR", "db", "connection lost"))
        self.assertEqual(RETRY.message, "retry 1|2")
        self.assertEqual(LINES[0], "100|INFO|web|request started")
        self.assertEqual(parse_log("\n".join(LINES)), LOGS)

    def test_parser_rejects_bad_lines(self):
        for line in ["5|INFO|web", "-5|INFO|web|m", "\u0665|INFO|web|m", "|INFO|web|m", "5|NOTICE|web|m"]:
            with self.subTest(line=line), self.assertRaises(ValueError):
                parse_log(line)


class GroupTest(unittest.TestCase):
    def test_example_1(self):
        result = group_by_priority(LOGS)
        self.assertEqual(result, {
            "FATAL": [DISK], "ERROR": [LOST, FAILED], "WARN": [SLOW],
            "INFO": [START, RETRY, AGAIN], "DEBUG": [MISS],
        })
        self.assertEqual(list(result), LEVELS)

    def test_example_2_empty(self):
        result = group_by_priority([])
        self.assertEqual(result, {level: [] for level in LEVELS})
        self.assertEqual(list(result), LEVELS)

    def test_lists_are_new_and_input_is_unchanged(self):
        given = list(LOGS)
        result = group_by_priority(given)
        self.assertEqual(given, LOGS)
        result["FATAL"].append(START)
        result["WARN"].clear()
        self.assertEqual(group_by_priority(given)["FATAL"], [DISK])
        self.assertEqual(group_by_priority(given)["WARN"], [SLOW])

    def test_accepts_an_iterator(self):
        self.assertEqual(group_by_priority(iter(LOGS)), group_by_priority(LOGS))

    def test_bad_records(self):
        for bad in BAD_RECORDS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                group_by_priority([START, bad])

    def test_random(self):
        rng = random.Random(48)
        for _ in range(300):
            logs = random_logs(rng, rng.randint(0, 25), 12)
            result = group_by_priority(logs)
            self.assertEqual(result, brute_groups(logs))
            self.assertEqual(list(result), LEVELS)


class CheckGroupingTest(unittest.TestCase):
    def test_accepts_correct_functions(self):
        self.assertIs(check_grouping(right), True)
        self.assertIs(check_grouping(group_by_priority), True)

    def test_rejects_wrong_functions(self):
        for wrong in WRONG:
            with self.subTest(wrong=wrong.__name__):
                self.assertIs(check_grouping(wrong), False)


class WindowTest(unittest.TestCase):
    def test_example_3(self):
        middle = [RETRY, LOST, FAILED, DISK]
        for at in (120, 150, 179):
            self.assertEqual(logs_in_window(LOGS, at, 60), middle)
        self.assertEqual(logs_in_window(LOGS, 119, 60), [SLOW, START, MISS])
        self.assertEqual(logs_in_window(LOGS, 180, 60), [AGAIN])
        self.assertEqual(logs_in_window(LOGS, 59, 60), [])

    def test_one_second_window_and_time_zero(self):
        self.assertEqual(logs_in_window(LOGS, 130, 1), [LOST, FAILED])
        zero = LogRecord(0, "INFO", "web", "boot")
        self.assertEqual(logs_in_window([zero], 0, 60), [zero])
        self.assertEqual(logs_in_window([], 0, 60), [])

    def test_bad_arguments(self):
        for function in (logs_in_window, logs_in_trailing_window):
            for at in BAD_TIMES:
                with self.subTest(at=at), self.assertRaises(ValueError):
                    function(LOGS, at, 60)
            for size in BAD_LENGTHS:
                with self.subTest(size=size), self.assertRaises(ValueError):
                    function(LOGS, 100, size)
            for bad in BAD_RECORDS:
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    function([START, bad], 100_000, 60)  # the bad record is outside the window

    def test_random(self):
        rng = random.Random(4803)
        for _ in range(500):
            logs = random_logs(rng, rng.randint(0, 25), 40)
            given = list(logs)
            at, size = rng.randint(0, 50), rng.randint(1, 15)
            self.assertEqual(logs_in_window(logs, at, size), brute_window(logs, at, size))
            self.assertEqual(logs_in_trailing_window(logs, at, size), brute_trailing(logs, at, size))
            self.assertEqual(logs, given)


class TrailingWindowTest(unittest.TestCase):
    def test_both_edges_and_time_zero(self):
        logs = [LogRecord(t, "INFO", "web", "m") for t in (0, 1, 4, 5, 6)]
        self.assertEqual(logs_in_trailing_window(logs, 5, 4), [logs[2], logs[3]])
        self.assertEqual(logs_in_trailing_window(logs, 5, 5), logs[1:4])
        self.assertEqual(logs_in_trailing_window(logs, 0, 1), [logs[0]])

    def test_example_4(self):
        self.assertEqual(logs_in_trailing_window(LOGS, 160, 60), [MISS, RETRY, LOST, FAILED])
        self.assertEqual(logs_in_trailing_window(LOGS, 159, 60), [START, MISS, RETRY, LOST, FAILED])

    def test_window_longer_than_history(self):
        self.assertEqual(logs_in_trailing_window(LOGS, 100, 10_000), [SLOW, START])


class PriorityWindowsTest(unittest.TestCase):
    SECONDS = {"DEBUG": 10, "INFO": 60, "WARN": 60, "ERROR": 600, "FATAL": 3600}

    def test_example_5(self):
        result = logs_in_priority_windows(LOGS, 180, self.SECONDS)
        self.assertEqual(result, {
            "FATAL": [DISK], "ERROR": [LOST, FAILED], "WARN": [], "INFO": [AGAIN], "DEBUG": [],
        })
        self.assertEqual(list(result), LEVELS)

    def test_bad_arguments(self):
        missing = {k: v for k, v in self.SECONDS.items() if k != "WARN"}
        for mapping in [missing, {**self.SECONDS, "NOTICE": 5}, {}]:
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                logs_in_priority_windows(LOGS, 180, mapping)
        for size in BAD_LENGTHS:
            with self.subTest(size=size), self.assertRaises(ValueError):
                logs_in_priority_windows(LOGS, 180, {**self.SECONDS, "INFO": size})
        for at in BAD_TIMES:
            with self.subTest(at=at), self.assertRaises(ValueError):
                logs_in_priority_windows(LOGS, at, self.SECONDS)
        for bad in BAD_RECORDS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                logs_in_priority_windows([bad], 180, self.SECONDS)

    def test_random(self):
        rng = random.Random(4805)
        for _ in range(300):
            logs = random_logs(rng, rng.randint(0, 25), 30)
            at = rng.randint(0, 35)
            seconds = {level: rng.randint(1, 20) for level in LEVELS}
            expected = {
                lv: brute_trailing([r for r in logs if r.priority == lv], at, seconds[lv])
                for lv in LEVELS
            }
            self.assertEqual(logs_in_priority_windows(logs, at, seconds), expected)


class ArchiveTest(unittest.TestCase):
    def filled(self, logs, size):
        archive = LogArchive(size)
        for record in logs:
            archive.add(record)
        return archive

    def test_example_6(self):
        archive = self.filled(LOGS, 60)
        self.assertEqual(archive.window(150), [RETRY, LOST, FAILED, DISK])
        self.assertEqual(archive.window(150, "ERROR"), [LOST, FAILED, DISK])
        self.assertEqual(archive.window(150, "FATAL"), [DISK])
        self.assertEqual(archive.window(0), [])
        late = LogRecord(125, "WARN", "web", "late")
        archive.add(late)
        self.assertEqual(archive.window(150), [RETRY, late, LOST, FAILED, DISK])

    def test_result_is_a_copy(self):
        archive = self.filled(LOGS, 60)
        archive.window(150).clear()
        self.assertEqual(archive.window(150), [RETRY, LOST, FAILED, DISK])

    def test_bad_arguments(self):
        for size in BAD_LENGTHS:
            with self.subTest(size=size), self.assertRaises(ValueError):
                LogArchive(size)
        archive = self.filled(LOGS, 60)
        for bad in BAD_RECORDS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                archive.add(bad)
        for at in BAD_TIMES:
            with self.subTest(at=at), self.assertRaises(ValueError):
                archive.window(at)
        for level in ["error", "NOTICE", None]:
            with self.subTest(level=level), self.assertRaises(ValueError):
                archive.window(150, level)
        self.assertEqual(archive.window(0), [])
        self.assertEqual(archive.window(150), [RETRY, LOST, FAILED, DISK])

    def test_random(self):
        rng = random.Random(4806)
        for _ in range(100):
            size = rng.randint(1, 12)
            archive, seen = LogArchive(size), []
            for record in random_logs(rng, 30, 40):
                archive.add(record)
                seen.append(record)
                at, rank = rng.randint(0, 45), rng.randrange(5)
                expected = [r for r in brute_window(seen, at, size) if r.priority in LEVELS[:rank + 1]]
                self.assertEqual(archive.window(at, LEVELS[rank]), expected)


if __name__ == "__main__":
    unittest.main()
