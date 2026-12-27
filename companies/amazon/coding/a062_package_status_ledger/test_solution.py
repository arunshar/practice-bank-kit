"""Tests for a062."""

import json
import random
import unittest

from solution import (
    LedgerRow,
    PackageTracker,
    ScanEvent,
    Shipment,
    build_ledger,
    classify,
    ledger_to_jsonl,
    parse_event,
    parse_shipments,
)

MASTER = json.dumps({"shipments": [
    {"tracking_id": "PKG9", "deadline": 100},
    {"tracking_id": "PKG10", "deadline": 100, "rules": {"grace_seconds": 20}},
    {"tracking_id": "PKG2", "deadline": 100},
    {"tracking_id": "PKG1", "deadline": 100},
]})


def ev(event_id, tracking_id, timestamp, location, kind="ARRIVED"):
    return json.dumps({"event_id": event_id, "tracking_id": tracking_id,
                       "timestamp": timestamp, "location": location, "type": kind})


EXAMPLE = [
    ev("e1", "PKG1", 10, "Reno", "PICKED_UP"),
    ev("e4", "PKG1", 90, "Fresno", "DELIVERED"),
    ev("e2", "PKG1", 50, "Sacramento"),
    ev("e5", "PKG10", 120, "Boise", "DELIVERED"),
    ev("e6", "PKG2", 121, "Provo", "DELIVERED"),
    "{broken",
    ev("e4", "PKG1", 90, "Fresno", "DELIVERED"),
    ev("e7", "PKG77", 30, "Elko"),
]


def one(lines, deadline=100, grace=0, as_of=None):
    """Return (location, status) for a single package named P."""
    tracker = PackageTracker({"P": Shipment("P", deadline, grace)})
    for line in lines:
        tracker.ingest_line(line)
    row = tracker.ledger(as_of)[0]
    return row.location, row.status


def brute(shipments, events, as_of=None):
    """Rescan and sort the full history of every package."""
    rows = []
    for s in sorted(shipments, key=lambda x: x[0]):
        tid, deadline, grace = s
        place, status = None, "PENDING"
        if as_of is not None and as_of > deadline + grace:
            status = "LATE"
        mine = [e for e in events if e[1] == tid]
        for eid, _, when, where, kind in sorted(mine, key=lambda e: (e[2], e[0], e[3])):
            place = where
            # At one timestamp a delivery ends the history too.
            if kind == "DELIVERED":
                status = "ON_TIME" if when <= deadline + grace else "LATE"
                break
        rows.append(LedgerRow(tid, place, status))
    return rows


class ExampleTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(build_ledger(MASTER, EXAMPLE), [
            LedgerRow("PKG1", "Fresno", "ON_TIME"),
            LedgerRow("PKG10", "Boise", "ON_TIME"),
            LedgerRow("PKG2", "Provo", "LATE"),
            LedgerRow("PKG9", None, "PENDING"),
        ])

    def test_example_1_counts_and_outcomes(self):
        tracker = PackageTracker(parse_shipments(MASTER))
        got = [tracker.ingest_line(x) for x in EXAMPLE + ["", "  \n"]]
        self.assertEqual(got, ["ACCEPTED"] * 5 + ["MALFORMED", "ACCEPTED",
                               "UNKNOWN_PACKAGE", "BLANK", "BLANK"])
        self.assertEqual(tracker.counts(),
                         {"ACCEPTED": 6, "MALFORMED": 1, "UNKNOWN_PACKAGE": 1})

    def test_example_2_scan_after_delivery(self):
        lines = [ev("a", "P", 60, "Porch", "DELIVERED"), ev("b", "P", 70, "Depot")]
        self.assertEqual(one(lines), ("Porch", "ON_TIME"))
        self.assertEqual(one(lines[::-1]), ("Porch", "ON_TIME"))

    def test_example_3_as_of(self):
        lines = [ev("a", "P", 60, "Depot")]
        self.assertEqual(one(lines), ("Depot", "PENDING"))
        self.assertEqual(one(lines, as_of=100), ("Depot", "PENDING"))
        self.assertEqual(one(lines, as_of=101), ("Depot", "LATE"))


class StatusTests(unittest.TestCase):
    def test_deadline_boundary(self):
        s = Shipment("P", 100, 20)
        self.assertEqual(classify(s, 119), "ON_TIME")
        self.assertEqual(classify(s, 120), "ON_TIME")
        self.assertEqual(classify(s, 121), "LATE")
        self.assertEqual(classify(s, None), "PENDING")
        self.assertEqual(classify(s, None, 120), "PENDING")
        self.assertEqual(classify(s, None, 121), "LATE")

    def test_zero_times(self):
        self.assertEqual(classify(Shipment("P", 0, 0), 0), "ON_TIME")
        self.assertEqual(classify(Shipment("P", 0, 0), 1), "LATE")
        self.assertEqual(one([ev("a", "P", 0, "X", "DELIVERED")], 0), ("X", "ON_TIME"))

    def test_as_of_does_not_change_a_delivered_package(self):
        lines = [ev("a", "P", 90, "X", "DELIVERED")]
        self.assertEqual(one(lines, as_of=500), ("X", "ON_TIME"))
        self.assertEqual(one(lines, as_of=1), ("X", "ON_TIME"))

    def test_bad_as_of(self):
        tracker = PackageTracker({"P": Shipment("P", 1)})
        for bad in (-1, True, 1.5, "3"):
            with self.assertRaises(ValueError):
                tracker.ledger(bad)

    def test_no_scans_with_as_of(self):
        self.assertEqual(one([], as_of=101), (None, "LATE"))


class OrderTests(unittest.TestCase):
    def test_late_arriving_scan_does_not_move_package_back(self):
        lines = [ev("b", "P", 20, "New"), ev("a", "P", 10, "Old")]
        self.assertEqual(one(lines), ("New", "PENDING"))

    def test_equal_timestamps_use_larger_event_id(self):
        lines = [ev("e9", "P", 10, "Nine"), ev("e10", "P", 10, "Ten")]
        self.assertEqual(one(lines), ("Nine", "PENDING"))
        self.assertEqual(one(lines[::-1]), ("Nine", "PENDING"))

    def test_same_id_and_time_uses_larger_location(self):
        lines = [ev("e", "P", 10, "A"), ev("e", "P", 10, "B")]
        self.assertEqual(one(lines), ("B", "PENDING"))
        self.assertEqual(one(lines[::-1]), ("B", "PENDING"))

    def test_earliest_delivery_counts(self):
        lines = [ev("b", "P", 130, "Office", "DELIVERED"),
                 ev("a", "P", 90, "Porch", "DELIVERED")]
        self.assertEqual(one(lines), ("Porch", "ON_TIME"))
        self.assertEqual(one(lines[::-1]), ("Porch", "ON_TIME"))

    def test_delivery_tie_uses_smaller_event_id(self):
        lines = [ev("b", "P", 90, "Office", "DELIVERED"),
                 ev("a", "P", 90, "Porch", "DELIVERED")]
        self.assertEqual(one(lines), ("Porch", "ON_TIME"))
        self.assertEqual(one(lines[::-1]), ("Porch", "ON_TIME"))

    def test_delivery_beats_other_scan_at_same_time(self):
        lines = [ev("z", "P", 90, "Van"), ev("a", "P", 90, "Porch", "DELIVERED")]
        self.assertEqual(one(lines), ("Porch", "ON_TIME"))

    def test_sort_is_plain_text_order(self):
        ids = ["b", "B", "a10", "a9", "\u00e9", "Z"]
        tracker = PackageTracker({i: Shipment(i, 1) for i in ids})
        self.assertEqual([r.tracking_id for r in tracker.ledger()],
                         ["B", "Z", "a10", "a9", "b", "\u00e9"])


class ParseTests(unittest.TestCase):
    def test_good_event_with_extra_field(self):
        line = ('{"event_id":"e","tracking_id":"P","timestamp":0,'
                '"location":"X","type":"DEPARTED","carrier":"c"}\n')
        self.assertEqual(parse_event(line), ScanEvent("e", "P", 0, "X", "DEPARTED"))

    def test_bad_events(self):
        good = {"event_id": "e", "tracking_id": "P", "timestamp": 5,
                "location": "X", "type": "ARRIVED"}
        self.assertIsNotNone(parse_event(json.dumps(good)))
        for field in good:
            missing = {k: v for k, v in good.items() if k != field}
            self.assertIsNone(parse_event(json.dumps(missing)), field)
        for field, bad in [("timestamp", -1), ("timestamp", True), ("timestamp", 5.0),
                           ("timestamp", "5"), ("timestamp", float("nan")),
                           ("event_id", ""), ("event_id", 3), ("tracking_id", ""),
                           ("tracking_id", ["P"]), ("location", ""), ("location", None),
                           ("type", "delivered"), ("type", "LOST"), ("type", ["ARRIVED"])]:
            self.assertIsNone(parse_event(json.dumps({**good, field: bad})), (field, bad))
        for line in ["", "null", "[]", "7", "{", '{"event_id": "e"} x', "[" * 200000]:
            self.assertIsNone(parse_event(line), line[:20])

    def test_bad_line_does_not_stop_the_stream(self):
        lines = ["[" * 200000, "oops", ev("a", "P", 5, "X")]
        self.assertEqual(one(lines), ("X", "PENDING"))

    def test_damaged_bytes_cost_one_line(self):
        good = json.dumps({"event_id": "e", "tracking_id": "P", "timestamp": 5,
                           "location": "Orl\u00e9ans", "type": "ARRIVED"},
                          ensure_ascii=False).encode("utf-8")
        self.assertEqual(parse_event(good + b"\n").location, "Orl\u00e9ans")
        self.assertIsNone(parse_event(good.decode("utf-8").encode("latin-1")))
        tracker = PackageTracker({"P": Shipment("P", 100)})
        got = [tracker.ingest_line(x) for x in [b"\xff\n", b" \n", good]]
        self.assertEqual(got, ["MALFORMED", "BLANK", "ACCEPTED"])
        self.assertEqual(tracker.ledger(), [LedgerRow("P", "Orl\u00e9ans", "PENDING")])

    def test_number_with_too_many_digits_is_a_bad_line(self):
        line = ev("a", "P", 5, "X").replace(": 5,", ": " + "9" * 5000 + ",")
        self.assertIn("9" * 5000, line)
        self.assertEqual(one([line, ev("b", "P", 1, "Y")]), ("Y", "PENDING"))

    def test_master(self):
        got = parse_shipments(MASTER)
        self.assertEqual(got["PKG10"], Shipment("PKG10", 100, 20))
        self.assertEqual(got["PKG1"], Shipment("PKG1", 100, 0))
        self.assertEqual(parse_shipments('{"shipments": []}'), {})
        self.assertEqual(build_ledger('{"shipments": []}', EXAMPLE), [])

    def test_bad_master(self):
        ok = {"tracking_id": "P", "deadline": 1}
        bad = ["", "{", "[]", "{}", '{"shipments": {}}', "[" * 200000]
        for item in [3, {}, {"tracking_id": "P"}, {"deadline": 1},
                     {**ok, "tracking_id": ""}, {**ok, "tracking_id": 5},
                     {**ok, "deadline": -1}, {**ok, "deadline": True},
                     {**ok, "deadline": "1"}, {**ok, "rules": []},
                     {**ok, "rules": {"grace_seconds": -1}},
                     {**ok, "rules": {"grace_seconds": None}}]:
            bad.append(json.dumps({"shipments": [item]}))
        bad.append(json.dumps({"shipments": [ok, ok]}))
        for text in bad:
            with self.assertRaises(ValueError, msg=text[:80]):
                parse_shipments(text)

    def test_apply_event_checks_fields(self):
        tracker = PackageTracker({"P": Shipment("P", 1)})
        for bad in [ScanEvent("", "P", 1, "X", "ARRIVED"),
                    ScanEvent("e", "P", -1, "X", "ARRIVED"),
                    ScanEvent("e", "P", 1, "X", "GONE")]:
            with self.assertRaises(ValueError):
                tracker.apply_event(bad)
        self.assertEqual(tracker.counts(),
                         {"ACCEPTED": 0, "MALFORMED": 0, "UNKNOWN_PACKAGE": 0})
        self.assertEqual(tracker.apply_event(ScanEvent("e", "P", 1, "X", "ARRIVED")),
                         "ACCEPTED")
        self.assertEqual(tracker.apply_event(ScanEvent("e", "Q", 1, "X", "ARRIVED")),
                         "UNKNOWN_PACKAGE")


class OutputTests(unittest.TestCase):
    def test_jsonl(self):
        rows = [LedgerRow("A", "Reno", "LATE"), LedgerRow("B", None, "PENDING")]
        self.assertEqual(
            ledger_to_jsonl(rows),
            '{"tracking_id": "A", "location": "Reno", "status": "LATE"}\n'
            '{"tracking_id": "B", "location": null, "status": "PENDING"}\n')
        self.assertEqual(ledger_to_jsonl([]), "")


class LiveAndMergeTests(unittest.TestCase):
    def test_ledger_can_be_read_between_events(self):
        tracker = PackageTracker({"P": Shipment("P", 100)})
        self.assertEqual(tracker.ledger(), [LedgerRow("P", None, "PENDING")])
        tracker.ingest_line(ev("b", "P", 120, "Office", "DELIVERED"))
        self.assertEqual(tracker.ledger(), [LedgerRow("P", "Office", "LATE")])
        tracker.ingest_line(ev("a", "P", 100, "Porch", "DELIVERED"))
        self.assertEqual(tracker.ledger(), [LedgerRow("P", "Porch", "ON_TIME")])

    def test_merge(self):
        ships = {"P": Shipment("P", 100), "Q": Shipment("Q", 100)}
        a, b = PackageTracker(ships), PackageTracker(ships)
        a.ingest_line(ev("1", "P", 10, "X"))
        a.ingest_line("junk")
        b.ingest_line(ev("2", "P", 5, "Y"))
        b.ingest_line(ev("3", "Q", 7, "Z", "DELIVERED"))
        before = b.ledger()
        a.merge(b)
        self.assertEqual(a.ledger(), [LedgerRow("P", "X", "PENDING"),
                                      LedgerRow("Q", "Z", "ON_TIME")])
        self.assertEqual(a.counts(),
                         {"ACCEPTED": 3, "MALFORMED": 1, "UNKNOWN_PACKAGE": 0})
        self.assertEqual(b.ledger(), before)
        rows = a.ledger()
        a.merge(a)
        self.assertEqual(a.ledger(), rows)

    def test_merge_needs_same_shipments(self):
        a = PackageTracker({"P": Shipment("P", 100)})
        with self.assertRaises(ValueError):
            a.merge(PackageTracker({"P": Shipment("P", 101)}))


class RandomTests(unittest.TestCase):
    def test_against_full_history(self):
        rng = random.Random(62)
        kinds = ["PICKED_UP", "ARRIVED", "DEPARTED", "OUT_FOR_DELIVERY", "DELIVERED"]
        for _ in range(1500):
            ids = rng.sample(["p1", "p2", "p10", "P3", "q"], rng.randint(0, 5))
            ships = [(i, rng.randint(0, 8), rng.randint(0, 3)) for i in ids]
            master = json.dumps({"shipments": [
                {"tracking_id": i, "deadline": d, "rules": {"grace_seconds": g}}
                for i, d, g in ships]})
            events = [(f"e{rng.randint(0, 12)}", rng.choice(["p1", "p2", "p10", "P3", "zz"]),
                       rng.randint(0, 12), rng.choice("ABC"), rng.choice(kinds))
                      for _ in range(rng.randint(0, 14))]
            lines = [ev(*e) for e in events]
            lines += rng.choices(lines, k=3) if lines else []
            lines += ["bad", ""]
            rng.shuffle(lines)
            self.assertEqual(build_ledger(master, lines), brute(ships, events))
            parsed = parse_shipments(master)
            a, b = PackageTracker(parsed), PackageTracker(parsed)
            for line in lines:
                rng.choice([a, b]).ingest_line(line)
            a.merge(b)
            now = rng.randint(0, 12)
            self.assertEqual(a.ledger(now), brute(ships, events, now))


if __name__ == "__main__":
    unittest.main()
