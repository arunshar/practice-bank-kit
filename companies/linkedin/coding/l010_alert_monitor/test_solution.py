import itertools
import random
import unittest

from solution import (
    SEVERITIES,
    AlertHistory,
    AlertMonitor,
    VolumeStream,
    next_higher_busy_minutes,
    next_higher_indices,
)

EXAMPLE = [
    (0, "LOW"), (30, "HIGH"), (60, "LOW"), (130, "HIGH"),
    (140, "HIGH"), (150, "LOW"), (240, "LOW"),
]
BAD_NUMBERS = [-1, 1.5, "3", None, True]


def counts(low=0, medium=0, high=0):
    return {"LOW": low, "MEDIUM": medium, "HIGH": high}


def filled(cls, alerts):
    monitor = cls()
    for timestamp, severity in alerts:
        monitor.record_alert(timestamp, severity)
    return monitor


def minute_alerts(volumes, first_minute=0):
    return [((first_minute + i) * 60 + k, "LOW")
            for i, volume in enumerate(volumes) for k in range(volume)]


def brute_count(alerts, now):
    return sum(1 for t, _ in alerts if now - 900 <= t <= now)


def brute_histogram(alerts, now):
    result = counts()
    seen = [(t, severity) for t, severity in alerts if t <= now]
    for t, severity in seen:
        if t // 3600 == seen[-1][0] // 3600:
            result[severity] += 1
    return result


def brute_next(volumes):
    result = []
    for i, volume in enumerate(volumes):
        later = [j for j in range(i + 1, len(volumes)) if volumes[j] > volume]
        result.append(later[0] if later else -1)
    return result


def brute_spike(alerts):
    if not alerts:
        return []
    minutes = [t // 60 for t, _ in alerts]
    first = max(minutes[0], minutes[-1] - 14)
    return brute_next([minutes.count(m) for m in range(first, minutes[-1] + 1)])


class ExampleTests(unittest.TestCase):
    def test_source_volume_example(self):
        monitor = filled(AlertMonitor, minute_alerts([1, 2, 5, 2, 2, 1]))
        # The source printed 4 at index 3. No later volume beats 2, so it is -1.
        self.assertEqual(
            monitor.detect_alert_volume_spike(), [1, 2, -1, -1, -1, -1])
        self.assertEqual(
            next_higher_indices([1, 2, 5, 2, 2, 1]), [1, 2, -1, -1, -1, -1])

    def test_source_hour_example(self):
        alerts = [(3599, "HIGH")]
        labels = ["LOW"] * 4 + ["MEDIUM"] * 6 + ["HIGH"] * 100
        alerts += [(3600 + i, label) for i, label in enumerate(labels[:-1])]
        alerts.append((3720, labels[-1]))
        monitor = filled(AlertMonitor, alerts)
        self.assertEqual(
            monitor.report_severity_distribution(3720), counts(4, 6, 100))

    def test_our_example(self):
        monitor = filled(AlertMonitor, EXAMPLE)
        self.assertEqual(monitor.detect_alert_volume_spike(), [2, 2, -1, 4, -1])
        self.assertEqual(monitor.report_alerts_last_15_min(240), 7)
        self.assertEqual(monitor.report_alerts_last_15_min(900), 7)
        self.assertEqual(monitor.report_alerts_last_15_min(901), 6)
        self.assertEqual(
            monitor.report_severity_distribution(3600), counts(low=4, high=3))
        monitor.record_alert(3600, "MEDIUM")
        self.assertEqual(
            monitor.report_severity_distribution(3600), counts(medium=1))

    def test_ties_example(self):
        self.assertEqual(next_higher_indices([3, 3, 1, 4]), [3, 3, 3, -1])

    def test_empty_monitor(self):
        monitor = AlertMonitor()
        self.assertEqual(monitor.report_alerts_last_15_min(50), 0)
        self.assertEqual(monitor.report_severity_distribution(50), counts())
        self.assertEqual(monitor.detect_alert_volume_spike(), [])
        self.assertEqual(SEVERITIES, ("LOW", "MEDIUM", "HIGH"))


class MonitorTests(unittest.TestCase):
    def test_same_second_alerts_enter_and_leave_together(self):
        monitor = filled(AlertMonitor, [
            (10, "LOW"), (10, "LOW"), (10, "HIGH"), (11, "LOW")])
        self.assertEqual(monitor.report_alerts_last_15_min(910), 4)
        self.assertEqual(monitor.report_alerts_last_15_min(911), 1)
        self.assertEqual(monitor.report_alerts_last_15_min(912), 0)

    def test_window_crosses_the_hour_but_the_histogram_does_not(self):
        monitor = filled(AlertMonitor, [(3599, "LOW"), (3600, "HIGH")])
        self.assertEqual(monitor.report_alerts_last_15_min(3600), 2)
        self.assertEqual(
            monitor.report_severity_distribution(3600), counts(high=1))

    def test_histogram_is_anchored_on_the_latest_alert(self):
        monitor = filled(AlertMonitor, [(100, "LOW")])
        self.assertEqual(
            monitor.report_severity_distribution(86400 + 100), counts(low=1))
        monitor.record_alert(86400 + 100, "HIGH")
        self.assertEqual(
            monitor.report_severity_distribution(86400 + 100), counts(high=1))

    def test_minutes_start_at_the_first_alert(self):
        monitor = filled(AlertMonitor, [(659, "LOW"), (660, "LOW"), (661, "LOW")])
        self.assertEqual(monitor.detect_alert_volume_spike(), [1, -1])

    def test_only_the_last_15_minutes(self):
        monitor = filled(AlertMonitor, minute_alerts([5] + [1] * 13 + [2]))
        self.assertEqual(
            monitor.detect_alert_volume_spike(), [-1] + [14] * 13 + [-1])
        monitor.record_alert(15 * 60, "LOW")  # Minute 0 now drops out.
        self.assertEqual(
            monitor.detect_alert_volume_spike(), [13] * 13 + [-1, -1])

    def test_silent_week_is_padded_with_zeros(self):
        monitor = filled(AlertMonitor, [(0, "LOW"), (7 * 86400, "LOW")])
        self.assertEqual(monitor.detect_alert_volume_spike(), [14] * 14 + [-1])

    def test_silent_minutes_and_later_queries(self):
        monitor = filled(AlertMonitor, [(0, "LOW"), (240, "LOW")])
        self.assertEqual(monitor.detect_alert_volume_spike(), [-1, 4, 4, 4, -1])
        monitor.report_alerts_last_15_min(5000)
        self.assertEqual(monitor.detect_alert_volume_spike(), [-1, 4, 4, 4, -1])

    def test_open_minute_keeps_growing(self):
        monitor = filled(AlertMonitor, [(0, "LOW"), (60, "LOW")])
        self.assertEqual(monitor.detect_alert_volume_spike(), [-1, -1])
        monitor.record_alert(61, "LOW")
        self.assertEqual(monitor.detect_alert_volume_spike(), [1, -1])

    def test_returned_histogram_is_a_copy(self):
        monitor = filled(AlertMonitor, [(0, "LOW")])
        monitor.report_severity_distribution(0)["LOW"] = 99
        self.assertEqual(monitor.report_severity_distribution(0), counts(low=1))

    def test_time_must_not_move_backward(self):
        monitor = filled(AlertMonitor, [(100, "LOW")])
        with self.assertRaises(ValueError):
            monitor.record_alert(99, "LOW")
        with self.assertRaises(ValueError):
            monitor.report_alerts_last_15_min(99)
        with self.assertRaises(ValueError):
            monitor.report_severity_distribution(99)
        monitor.report_alerts_last_15_min(200)
        with self.assertRaises(ValueError):
            monitor.record_alert(199, "LOW")
        monitor.record_alert(200, "LOW")  # An equal time is allowed.
        self.assertEqual(monitor.report_alerts_last_15_min(200), 2)

    def test_rejected_calls_change_nothing(self):
        monitor = filled(AlertMonitor, [(100, "LOW")])
        for severity in ("", None, 3, "low", "CRITICAL", ["LOW"]):
            with self.assertRaises(ValueError):
                monitor.record_alert(9000, severity)
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError):
                monitor.record_alert(bad, "LOW")
            with self.assertRaises(ValueError):
                monitor.report_alerts_last_15_min(bad)
            with self.assertRaises(ValueError):
                monitor.report_severity_distribution(bad)
        monitor.record_alert(101, "LOW")
        self.assertEqual(monitor.report_alerts_last_15_min(101), 2)
        self.assertEqual(monitor.report_severity_distribution(101), counts(low=2))
        self.assertEqual(monitor.detect_alert_volume_spike(), [-1])

    def test_random_against_brute_force(self):
        rng = random.Random(10)
        for _ in range(200):
            monitor, alerts = AlertMonitor(), []
            clock = rng.randrange(8000)
            for _ in range(rng.randrange(1, 80)):
                clock += rng.choice([0, 0, 1, 7, 59, 60, 300, 899, 900, 901])
                action = rng.randrange(6)
                if action < 3:
                    severity = rng.choice(["LOW", "MEDIUM", "HIGH"])
                    monitor.record_alert(clock, severity)
                    alerts.append((clock, severity))
                elif action == 3:
                    self.assertEqual(
                        monitor.report_alerts_last_15_min(clock),
                        brute_count(alerts, clock))
                elif action == 4:
                    self.assertEqual(
                        monitor.report_severity_distribution(clock),
                        brute_histogram(alerts, clock))
                else:
                    self.assertEqual(
                        monitor.detect_alert_volume_spike(), brute_spike(alerts))
            self.assertEqual(
                monitor.detect_alert_volume_spike(), brute_spike(alerts))

    def test_large_stream(self):
        monitor = AlertMonitor()
        for i in range(200_000):
            monitor.record_alert(i // 100, "LOW")
            if i % 2 == 0:
                monitor.report_alerts_last_15_min(i // 100)
        self.assertEqual(monitor.report_alerts_last_15_min(1999), 90_100)


class BusyMinuteTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(next_higher_busy_minutes([]), {})
        self.assertEqual(next_higher_busy_minutes([0, 240]), {0: -1, 4: -1})
        self.assertEqual(
            next_higher_busy_minutes([600, 780, 781]), {10: 13, 13: -1})

    def test_bad_timestamps(self):
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError):
                next_higher_busy_minutes([0, bad])
        with self.assertRaises(ValueError):
            next_higher_busy_minutes([5, 4])

    def test_random_against_padded_answer(self):
        rng = random.Random(14)
        for _ in range(300):
            times = sorted(rng.randrange(900) for _ in range(rng.randrange(1, 40)))
            minutes = [t // 60 for t in times]
            span = range(minutes[0], minutes[-1] + 1)
            padded = brute_next([minutes.count(m) for m in span])
            expected = {
                m: minutes[0] + j if j >= 0 else -1
                for m, j in zip(span, padded) if m in minutes}
            self.assertEqual(next_higher_busy_minutes(times), expected)


class NextHigherTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(next_higher_indices([]), [])
        self.assertEqual(next_higher_indices([5]), [-1])
        self.assertEqual(next_higher_indices([1, 2, 3]), [1, 2, -1])
        self.assertEqual(next_higher_indices([3, 2, 1]), [-1, -1, -1])
        self.assertEqual(next_higher_indices([2, 2, 2]), [-1, -1, -1])
        self.assertEqual(next_higher_indices([0, 0, 1]), [2, 2, -1])

    def test_bad_volumes(self):
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError):
                next_higher_indices([1, bad])

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(500):
            volumes = [rng.randrange(6) for _ in range(rng.randrange(25))]
            self.assertEqual(next_higher_indices(volumes), brute_next(volumes))

    def test_long_falling_run_then_a_peak(self):
        n = 100_000
        volumes = list(range(n, 0, -1)) + [n + 1]
        self.assertEqual(next_higher_indices(volumes), [n] * n + [-1])


class HistoryTests(unittest.TestCase):
    def test_past_times(self):
        history = filled(AlertHistory, EXAMPLE + [(3600, "HIGH")])
        self.assertEqual(history.report_alerts_last_15_min(3600), 1)
        self.assertEqual(history.report_alerts_last_15_min(900), 7)
        self.assertEqual(history.report_alerts_last_15_min(901), 6)
        self.assertEqual(history.report_alerts_last_15_min(130), 4)
        self.assertEqual(
            history.report_severity_distribution(130), counts(low=2, high=2))
        self.assertEqual(
            history.report_severity_distribution(3599), counts(low=4, high=3))
        self.assertEqual(
            history.report_severity_distribution(3600), counts(high=1))
        self.assertEqual(
            history.report_severity_distribution(0), counts(low=1))

    def test_empty_and_bad_input(self):
        history = AlertHistory()
        self.assertEqual(history.report_alerts_last_15_min(5), 0)
        self.assertEqual(history.report_severity_distribution(5), counts())
        history.record_alert(5, "LOW")
        self.assertEqual(history.report_severity_distribution(4), counts())
        for timestamp, severity in [(4, "LOW"), (6, ""), (-1, "LOW"), (True, "LOW")]:
            with self.assertRaises(ValueError):
                history.record_alert(timestamp, severity)
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError):
                history.report_alerts_last_15_min(bad)
            with self.assertRaises(ValueError):
                history.report_severity_distribution(bad)
        self.assertEqual(history.report_severity_distribution(6), counts(low=1))

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(100):
            times = sorted(rng.randrange(9000) for _ in range(rng.randrange(60)))
            alerts = [(t, rng.choice(["LOW", "MEDIUM", "HIGH"])) for t in times]
            history = filled(AlertHistory, alerts)
            probes = [rng.randrange(10000) for _ in range(20)] + [3599, 3600, 7200]
            probes += [t + 900 for t in times]
            for now in probes:
                self.assertEqual(
                    history.report_alerts_last_15_min(now),
                    brute_count(alerts, now))
                self.assertEqual(
                    history.report_severity_distribution(now),
                    brute_histogram(alerts, now))


class StreamTests(unittest.TestCase):
    def test_answers_arrive_in_order(self):
        stream = VolumeStream()
        self.assertEqual(stream.unanswered(), [])
        self.assertEqual(stream.close_minute(2), [])
        self.assertEqual(stream.close_minute(1), [])
        self.assertEqual(stream.close_minute(1), [])
        self.assertEqual(stream.unanswered(), [0, 1, 2])
        self.assertEqual(stream.close_minute(3), [(0, 3), (1, 3), (2, 3)])
        self.assertEqual(stream.unanswered(), [3])

    def test_bad_volume_changes_nothing(self):
        stream = VolumeStream()
        stream.close_minute(1)
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError):
                stream.close_minute(bad)
        self.assertEqual(stream.close_minute(2), [(0, 1)])

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(300):
            volumes = [rng.randrange(6) for _ in range(rng.randrange(25))]
            expected = brute_next(volumes)
            stream = VolumeStream()
            for minute, volume in enumerate(volumes):
                self.assertEqual(
                    stream.close_minute(volume),
                    [(i, minute) for i, j in enumerate(expected) if j == minute])
            self.assertEqual(
                stream.unanswered(), [i for i, j in enumerate(expected) if j == -1])


class AdversarialTests(unittest.TestCase):
    def test_full_window_with_one_alert_per_second(self):
        monitor = AlertMonitor()
        for second in range(2000):
            monitor.record_alert(second, "LOW")
            self.assertEqual(
                monitor.report_alerts_last_15_min(second), min(second + 1, 901))
        self.assertEqual(monitor.report_alerts_last_15_min(2899), 1)
        self.assertEqual(monitor.report_alerts_last_15_min(2900), 0)

    def test_queries_move_the_shared_clock(self):
        monitor = filled(AlertMonitor, [(3000, "LOW")])
        self.assertEqual(
            monitor.report_severity_distribution(3901), counts(low=1))
        with self.assertRaises(ValueError):
            monitor.record_alert(3900, "LOW")
        monitor.record_alert(3901, "HIGH")
        self.assertEqual(monitor.report_alerts_last_15_min(3901), 1)

    def test_rejected_label_does_not_move_the_clock(self):
        monitor = filled(AlertMonitor, [(100, "LOW")])
        for bad in ("", None, ["LOW"], b"LOW", "High"):
            with self.assertRaises(ValueError):
                monitor.record_alert(5000, bad)
        monitor.record_alert(101, "HIGH")
        self.assertEqual(
            monitor.report_severity_distribution(101), counts(low=1, high=1))

    def test_every_short_volume_list(self):
        for size in range(6):
            for volumes in itertools.product(range(4), repeat=size):
                self.assertEqual(next_higher_indices(volumes), brute_next(volumes))


class BoundaryAdversarialTests(unittest.TestCase):
    def test_minute_that_has_just_left_the_range(self):
        monitor = filled(AlertMonitor, [(119, "LOW"), (960, "LOW")])
        self.assertEqual(monitor.detect_alert_volume_spike(), [14] * 14 + [-1])
        self.assertEqual(monitor.report_alerts_last_15_min(1019), 2)
        self.assertEqual(monitor.report_alerts_last_15_min(1020), 1)

    def test_huge_timestamps(self):
        base = 3600 * 10**15
        monitor = filled(AlertMonitor, [(base - 1, "LOW"), (base, "HIGH")])
        self.assertEqual(monitor.report_alerts_last_15_min(base + 899), 2)
        self.assertEqual(monitor.report_alerts_last_15_min(base + 900), 1)
        self.assertEqual(
            monitor.report_severity_distribution(base + 900), counts(high=1))
        self.assertEqual(monitor.detect_alert_volume_spike(), [-1, -1])


if __name__ == "__main__":
    unittest.main()
