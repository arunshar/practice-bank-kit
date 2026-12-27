"""Tests for j008. They import only from the module named solution."""

import random
import unittest

from solution import IncidentMonitor, detect_incidents

PART1 = ["10,merchant1,500,2", "10,merchant2,500,1", "15,merchant1,500,2",
         "20,merchant1,500,1", "20,merchant2,500,4"]
PART2 = ["10,merchant1,200,600", "12,merchant1,500,6",
         "15,merchant2,200,599", "16,merchant2,500,6"]
PART3 = ["10,merchant1,500,6", "16,merchant2,500,6",
         "45,merchant1,200,1", "46,merchant2,200,1"]


def brute_force(logs, part, oldest_age):
    """Rescan the whole history after every log."""
    rows = []
    active = set()
    events = []
    for log in logs:
        t, merchant, status, count = log.split(",")
        now = int(t)
        rows.append((now, merchant, int(status), int(count)))
        window = [r for r in rows if r[1] == merchant and r[0] >= now - oldest_age]
        successes = sum(r[3] for r in window if r[2] == 200)
        for code in {r[2] for r in rows if r[1] == merchant and r[2] != 200}:
            failures = sum(r[3] for r in window if r[2] == code)
            holds = failures >= 5 and (part == 1 or failures * 100 > successes)
            pair = (merchant, code)
            if holds and pair not in active:
                active.add(pair)
                events.append((now, merchant, code, "TRIGGER"))
            if not holds and pair in active and part == 3:
                active.remove(pair)
                events.append((now, merchant, code, "RESOLVE"))
    return [f"{t},{kind},{m},{c}" for t, m, c, kind in sorted(events)]


def random_logs(rng, size):
    logs = []
    seen = set()
    now = rng.randint(0, 5)
    while len(logs) < size:
        now += rng.choice([0, 0, 0, 1, 1, 2, 5, 10, 14, 15, 29, 30, 31])
        merchant = rng.choice(["m1", "m10", "m2"])
        status = rng.choice([200, 200, 400, 404, 500])
        if (now, merchant, status) in seen:
            continue
        seen.add((now, merchant, status))
        if status == 200:
            count = rng.choice([0, 1, 99, 100, 399, 400, 499, 500, 501, 600])
        else:
            count = rng.randint(0, 7)
        logs.append(f"{now},{merchant},{status},{count}")
    return logs


class SourceExamples(unittest.TestCase):
    def test_part1(self):
        expected = ["20,TRIGGER,merchant1,500", "20,TRIGGER,merchant2,500"]
        for part in (1, 2, 3):
            self.assertEqual(detect_incidents(PART1, part=part), expected)

    def test_part2(self):
        for part in (2, 3):
            self.assertEqual(detect_incidents(PART2, part=part),
                             ["16,TRIGGER,merchant2,500"])

    def test_part2_input_under_part1_rules(self):
        self.assertEqual(detect_incidents(PART2, part=1),
                         ["12,TRIGGER,merchant1,500", "16,TRIGGER,merchant2,500"])

    def test_part3_is_the_default(self):
        self.assertEqual(detect_incidents(PART3),
                         ["10,TRIGGER,merchant1,500", "16,TRIGGER,merchant2,500",
                          "45,RESOLVE,merchant1,500"])

    def test_part3_input_under_the_written_window(self):
        self.assertEqual(detect_incidents(PART3, oldest_age=29),
                         ["10,TRIGGER,merchant1,500", "16,TRIGGER,merchant2,500",
                          "45,RESOLVE,merchant1,500", "46,RESOLVE,merchant2,500"])


class Window(unittest.TestCase):
    def test_default_boundary_before_at_after(self):
        for age, triggers in ((29, True), (30, True), (31, False)):
            logs = ["100,m,500,3", f"{100 + age},m,500,2"]
            expected = [f"{100 + age},TRIGGER,m,500"] if triggers else []
            self.assertEqual(detect_incidents(logs), expected, age)

    def test_written_boundary_before_at_after(self):
        for age, triggers in ((28, True), (29, True), (30, False)):
            logs = ["100,m,500,3", f"{100 + age},m,500,2"]
            expected = [f"{100 + age},TRIGGER,m,500"] if triggers else []
            self.assertEqual(detect_incidents(logs, oldest_age=29), expected, age)

    def test_zero_age_keeps_only_the_current_second(self):
        logs = ["1,m,500,4", "2,m,500,4", "2,m,200,0", "3,m,500,5"]
        self.assertEqual(detect_incidents(logs, oldest_age=0), ["3,TRIGGER,m,500"])


class Thresholds(unittest.TestCase):
    def test_four_failures_are_not_enough(self):
        self.assertEqual(detect_incidents(["1,m,500,4"]), [])
        self.assertEqual(detect_incidents(["1,m,500,5"]), ["1,TRIGGER,m,500"])

    def test_different_codes_are_not_added_together(self):
        self.assertEqual(detect_incidents(["1,m,500,4", "1,m,503,4"]), [])

    def test_exactly_one_percent_and_just_over(self):
        for successes, expected in ((501, []), (500, []), (499, ["2,TRIGGER,m,404"])):
            logs = [f"1,m,200,{successes}", "2,m,404,5"]
            self.assertEqual(detect_incidents(logs), expected, successes)

    def test_impact_uses_exact_arithmetic(self):
        big = 10 ** 18
        self.assertEqual(
            detect_incidents([f"1,m,200,{100 * big}", f"2,m,500,{big}"]), [])
        self.assertEqual(
            detect_incidents([f"1,m,200,{100 * big - 1}", f"2,m,500,{big}"]),
            ["2,TRIGGER,m,500"])

    def test_successes_of_another_merchant_do_not_count(self):
        self.assertEqual(detect_incidents(["1,a,200,9999", "1,b,500,5"]),
                         ["1,TRIGGER,b,500"])


class Transitions(unittest.TestCase):
    def test_no_second_trigger_while_active(self):
        logs = ["1,m,500,5", "2,m,500,5", "20,m,500,9"]
        self.assertEqual(detect_incidents(logs), ["1,TRIGGER,m,500"])

    def test_parts_1_and_2_trigger_a_pair_once(self):
        logs = ["1,m,500,5", "100,m,500,1", "200,m,500,5"]
        for part in (1, 2):
            self.assertEqual(detect_incidents(logs, part=part), ["1,TRIGGER,m,500"])

    def test_trigger_again_after_resolve(self):
        logs = ["1,m,500,5", "100,m,500,1", "101,m,500,4"]
        self.assertEqual(detect_incidents(logs),
                         ["1,TRIGGER,m,500", "100,RESOLVE,m,500", "101,TRIGGER,m,500"])

    def test_gap_without_a_new_merchant_log_changes_nothing(self):
        self.assertEqual(detect_incidents(["1,a,500,5", "900,b,200,1"]),
                         ["1,TRIGGER,a,500"])
        # The next log finds the pair eligible again, so nothing is emitted.
        self.assertEqual(detect_incidents(["1,a,500,5", "900,b,200,1", "901,a,500,5"]),
                         ["1,TRIGGER,a,500"])

    def test_new_successes_resolve_every_code(self):
        logs = ["1,m,500,5", "1,m,404,6", "2,m,200,600"]
        self.assertEqual(detect_incidents(logs),
                         ["1,TRIGGER,m,404", "1,TRIGGER,m,500",
                          "2,RESOLVE,m,404", "2,RESOLVE,m,500"])

    def test_error_log_of_another_code_resolves(self):
        self.assertEqual(detect_incidents(["1,m,500,5", "50,m,404,1"]),
                         ["1,TRIGGER,m,500", "50,RESOLVE,m,500"])

    def test_expired_successes_trigger_an_older_code(self):
        logs = ["5,m,200,1000", "20,m,404,6", "36,m,200,1"]
        self.assertEqual(detect_incidents(logs), ["36,TRIGGER,m,404"])

    def test_same_second_trigger_and_resolve(self):
        self.assertEqual(detect_incidents(["10,m,500,5", "10,m,200,500"]),
                         ["10,RESOLVE,m,500", "10,TRIGGER,m,500"])
        self.assertEqual(detect_incidents(["10,m,200,500", "10,m,500,5"]), [])


class OutputOrder(unittest.TestCase):
    def test_merchants_and_codes_sort_within_a_second(self):
        logs = ["7,m2,500,5", "7,m10,503,5", "7,m10,404,5"]
        self.assertEqual(detect_incidents(logs),
                         ["7,TRIGGER,m10,404", "7,TRIGGER,m10,503", "7,TRIGGER,m2,500"])

    def test_timestamps_sort_as_numbers(self):
        self.assertEqual(detect_incidents(["9,m2,500,5", "10,m1,500,5"]),
                         ["9,TRIGGER,m2,500", "10,TRIGGER,m1,500"])

    def test_merchant_is_compared_before_status(self):
        self.assertEqual(detect_incidents(["7,b,400,5", "7,a,500,5"]),
                         ["7,TRIGGER,a,500", "7,TRIGGER,b,400"])


class Inputs(unittest.TestCase):
    def test_empty_input(self):
        self.assertEqual(detect_incidents([]), [])

    def test_zero_count_and_repeated_triple(self):
        self.assertEqual(detect_incidents(["1,m,500,0"]), [])
        self.assertEqual(detect_incidents(["1,m,500,2", "1,m,500,3"]),
                         ["1,TRIGGER,m,500"])

    def test_status_range_ends(self):
        for status in (400, 599):
            self.assertEqual(detect_incidents([f"1,m,{status},5"]),
                             [f"1,TRIGGER,m,{status}"])

    def test_malformed_logs(self):
        bad = ["", "1,m,500", "1,m,500,5,6", "-1,m,500,5", "1,m,500,-5", "x,m,500,5",
               "1,,500,5", "1,m,399,5", "1,m,600,5", "1,m,201,5", "1,m,-500,5",
               "1,m,0,5", "1,m,500,\u0665", "\u00b2,m,500,5", "1,m,500,", "1,m, 500,5"]
        for log in bad:
            with self.subTest(log=log), self.assertRaises(ValueError):
                detect_incidents([log])

    def test_unsorted_logs(self):
        with self.assertRaises(ValueError):
            detect_incidents(["5,a,500,1", "4,b,500,1"])

    def test_bad_settings(self):
        for settings in ({"part": 0}, {"part": 4}, {"part": -1}, {"oldest_age": -1},
                         {"oldest_age": 1.5}):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                detect_incidents([], **settings)


class Streaming(unittest.TestCase):
    def test_observe_returns_events_of_one_log(self):
        monitor = IncidentMonitor()
        self.assertEqual([monitor.observe(log) for log in PART3],
                         [["10,TRIGGER,merchant1,500"], ["16,TRIGGER,merchant2,500"],
                          ["45,RESOLVE,merchant1,500"], []])

    def test_observe_sorts_by_status_code(self):
        monitor = IncidentMonitor()
        monitor.observe("1,m,503,5")
        monitor.observe("1,m,404,5")
        self.assertEqual(monitor.observe("2,m,200,900"),
                         ["2,RESOLVE,m,404", "2,RESOLVE,m,503"])


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(8)
        kinds = set()
        for _ in range(500):
            logs = random_logs(rng, rng.randint(1, 40))
            for part in (1, 2, 3):
                for age in (0, 29, 30):
                    expected = brute_force(logs, part, age)
                    self.assertEqual(detect_incidents(logs, part, age), expected,
                                     (part, age, logs))
                    kinds.update(line.split(",")[1] for line in expected)
            monitor = IncidentMonitor()
            streamed = [e for log in logs for e in monitor.observe(log)]
            self.assertEqual(sorted(streamed), sorted(brute_force(logs, 3, 30)))
        self.assertEqual(kinds, {"TRIGGER", "RESOLVE"})

    def test_long_input(self):
        logs = [f"{i // 4},m{i % 4},{200 if i % 8 < 4 else 500},{i % 7}"
                for i in range(40000)]
        result = detect_incidents(logs)
        self.assertEqual(result[0].split(",")[1], "TRIGGER")


class Adversarial(unittest.TestCase):
    def test_one_log_resolves_one_code_and_triggers_another(self):
        logs = ["0,m,404,9", "0,m,200,700", "5,m,500,6", "31,m,503,1"]
        self.assertEqual(detect_incidents(logs), [
            "0,TRIGGER,m,404", "31,RESOLVE,m,404", "31,TRIGGER,m,500"])

    def test_early_parts_stay_quiet_after_the_window_empties(self):
        logs = ["0,m,500,5", "100,m,200,1", "200,m,500,5"]
        for part in (1, 2):
            self.assertEqual(detect_incidents(logs, part=part), ["0,TRIGGER,m,500"])
        self.assertEqual(detect_incidents(logs), ["0,TRIGGER,m,500", "100,RESOLVE,m,500", "200,TRIGGER,m,500"])

    def test_zero_count_log_can_resolve(self):
        self.assertEqual(detect_incidents(["0,m,500,5", "31,m,500,0"]),
                         ["0,TRIGGER,m,500", "31,RESOLVE,m,500"])

    def test_non_ascii_digits_and_signs_are_rejected(self):
        for log in ("\u0661,m,500,5", "1,m,500,\u00b2", "1,m,500,-5", "+1,m,500,5", "1,m,500,1_0"):
            with self.assertRaises(ValueError):
                detect_incidents([log])


if __name__ == "__main__":
    unittest.main()
