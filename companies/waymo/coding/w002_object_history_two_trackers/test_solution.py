"""Tests for w002. Run with: practicebank test w002 --target solution"""
import random
import unittest

from solution import (
    FastQueryObjectTracker,
    Observation,
    ObjectTracker,
    OneToOneObjectTracker,
    build_histories,
)


def ob(system, object_id, timestamp, tag=""):
    return Observation(system, object_id, timestamp, {"tag": tag})


def tags(history):
    return [o.metadata["tag"] for o in history]


def brute_history(links, observations, system, object_id):
    """Grow the set of matching keys until no link adds one, then sort stably by time."""
    keys = {(system, object_id)}
    changed = True
    while changed:
        changed = False
        for a_id, b_id in links:
            pair = {("A", a_id), ("B", b_id)}
            if pair & keys and not pair <= keys:
                keys |= pair
                changed = True
    hits = [o for o in observations if (o.system, o.object_id) in keys]
    return sorted(hits, key=lambda o: o.timestamp)


class SharedCases:
    """Cases that hold under every link rule. The subclasses choose the tracker class."""

    make = None

    def setUp(self):
        self.t = self.make()

    def test_example_1_observations_before_link(self):
        self.t.addObservation(ob("A", "a1", 10, "x"))
        self.t.addObservation(ob("B", "b7", 5, "y"))
        self.assertEqual(tags(self.t.getHistory("A", "a1")), ["x"])
        self.assertEqual(tags(self.t.getHistory("B", "b7")), ["y"])
        self.t.addLink("a1", "b7")
        self.assertEqual(tags(self.t.getHistory("A", "a1")), ["y", "x"])
        self.assertEqual(tags(self.t.getHistory("B", "b7")), ["y", "x"])

    def test_example_2_late_link_interleaves(self):
        for o in [ob("A", "a1", 1, "p"), ob("A", "a1", 4, "q"),
                  ob("B", "b7", 2, "r"), ob("B", "b7", 3, "s")]:
            self.t.addObservation(o)
        self.t.addLink("a1", "b7")
        self.t.addObservation(ob("B", "b7", 0, "late"))
        for key in [("A", "a1"), ("B", "b7")]:
            self.assertEqual(tags(self.t.getHistory(*key)), ["late", "p", "r", "s", "q"])

    def test_example_4_unknown_and_unlinked(self):
        self.t.addObservation(ob("A", "a1", 1, "x"))
        self.assertEqual(self.t.getHistory("B", "zzz"), [])
        self.assertEqual(tags(self.t.getHistory("A", "a1")), ["x"])

    def test_link_before_any_observation(self):
        self.t.addLink("a1", "b7")
        self.assertEqual(self.t.getHistory("A", "a1"), [])
        self.t.addObservation(ob("B", "b7", 3, "x"))
        self.assertEqual(tags(self.t.getHistory("A", "a1")), ["x"])

    def test_same_text_in_both_systems_is_two_ids(self):
        self.t.addObservation(ob("A", "7", 1, "from A"))
        self.t.addObservation(ob("B", "7", 2, "from B"))
        self.assertEqual(tags(self.t.getHistory("A", "7")), ["from A"])
        self.assertEqual(tags(self.t.getHistory("B", "7")), ["from B"])

    def test_ties_keep_arrival_order_when_second_side_is_longer(self):
        self.t.addObservation(ob("A", "a", 5, "first"))
        self.t.addObservation(ob("B", "b", 5, "second"))
        self.t.addObservation(ob("B", "b", 5, "third"))
        self.t.addLink("a", "b")
        self.assertEqual(tags(self.t.getHistory("A", "a")), ["first", "second", "third"])

    def test_ties_keep_arrival_order_when_sides_alternate(self):
        self.t.addObservation(ob("B", "b", 5, "first"))
        self.t.addObservation(ob("A", "a", 5, "second"))
        self.t.addObservation(ob("B", "b", 5, "third"))
        self.t.addLink("a", "b")
        self.assertEqual(tags(self.t.getHistory("B", "b")), ["first", "second", "third"])

    def test_int_and_float_times_that_are_equal_count_as_a_tie(self):
        self.t.addObservation(ob("A", "a", 1.0, "first"))
        self.t.addObservation(ob("B", "b", 1, "second"))
        self.t.addObservation(ob("A", "a", 0.5, "early"))
        self.t.addObservation(ob("A", "a", 1, "third"))
        self.t.addLink("a", "b")
        self.assertEqual(tags(self.t.getHistory("B", "b")), ["early", "first", "second", "third"])

    def test_ids_that_look_alike_stay_apart(self):
        # The second ID is a full-width digit seven, and the third has a trailing space.
        for tag, object_id in (("plain", "7"), ("wide", "\uff17"), ("space", "7 ")):
            self.t.addObservation(ob("A", object_id, 1, tag))
        self.assertEqual(tags(self.t.getHistory("A", "7")), ["plain"])
        self.assertEqual(tags(self.t.getHistory("A", "\uff17")), ["wide"])

    def test_repeated_link_changes_nothing(self):
        self.t.addObservation(ob("A", "a", 1, "x"))
        self.t.addLink("a", "b")
        self.t.addLink("a", "b")
        self.assertEqual(tags(self.t.getHistory("B", "b")), ["x"])

    def test_repeated_observation_is_kept_twice(self):
        o = ob("A", "a", 1, "x")
        self.t.addObservation(o)
        self.t.addObservation(o)
        self.assertEqual(self.t.getHistory("A", "a"), [o, o])

    def test_source_fields_and_metadata_survive(self):
        o = Observation("B", "b", -2.5, {"speed": 3, "label": "truck"})
        self.t.addObservation(o)
        self.t.addLink("a", "b")
        got = self.t.getHistory("A", "a")[0]
        self.assertEqual((got.system, got.object_id, got.timestamp), ("B", "b", -2.5))
        self.assertEqual(got.metadata, {"speed": 3, "label": "truck"})

    def test_returned_list_is_a_copy(self):
        self.t.addObservation(ob("A", "a", 1, "x"))
        self.t.getHistory("A", "a").clear()
        self.assertEqual(tags(self.t.getHistory("A", "a")), ["x"])

    def test_bad_ids_and_systems_raise(self):
        for system in ["C", "a", "", None, 0]:
            with self.subTest(system=system):
                with self.assertRaises(ValueError):
                    self.t.getHistory(system, "x")
                with self.assertRaises(ValueError):
                    self.t.addObservation(ob(system, "x", 1))
        for bad in ["", None, 3, -1]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.t.getHistory("A", bad)
                with self.assertRaises(ValueError):
                    self.t.addObservation(ob("A", bad, 1))
                with self.assertRaises(ValueError):
                    self.t.addLink(bad, "b")
                with self.assertRaises(ValueError):
                    self.t.addLink("a", bad)

    def test_bad_timestamps_raise_and_store_nothing(self):
        for bad in [float("nan"), float("inf"), float("-inf"), "5", None, True]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.t.addObservation(ob("A", "a", bad))
        self.assertEqual(self.t.getHistory("A", "a"), [])

    def test_very_large_integer_timestamp(self):
        self.t.addObservation(ob("A", "a", 10 ** 400, "far"))
        self.t.addObservation(ob("A", "a", 1.5, "near"))
        self.assertEqual(tags(self.t.getHistory("A", "a")), ["near", "far"])


class ChainCases(SharedCases):
    """Extra cases for the trackers that accept many-to-many links."""

    def test_example_3_chain_of_three_ids(self):
        self.t.addObservation(ob("A", "A1", 3, "x"))
        self.t.addObservation(ob("B", "B1", 1, "y"))
        self.t.addObservation(ob("A", "A2", 2, "z"))
        self.t.addLink("A1", "B1")
        self.assertEqual(tags(self.t.getHistory("A", "A2")), ["z"])
        self.t.addLink("A2", "B1")
        for key in [("A", "A1"), ("B", "B1"), ("A", "A2")]:
            self.assertEqual(tags(self.t.getHistory(*key)), ["y", "z", "x"])

    def test_link_that_closes_a_cycle(self):
        self.t.addObservation(ob("A", "a1", 1, "x"))
        self.t.addObservation(ob("B", "b2", 2, "y"))
        for pair in [("a1", "b1"), ("a2", "b1"), ("a2", "b2"), ("a1", "b2")]:
            self.t.addLink(*pair)
        self.assertEqual(tags(self.t.getHistory("A", "a2")), ["x", "y"])

    def test_side_with_more_ids_has_fewer_records(self):
        # The group with more IDs and the group with more records are different groups here.
        for a_id in ("a1", "a2", "a3"):
            self.t.addLink(a_id, "b1")
        self.t.addObservation(ob("A", "a3", 5, "p"))
        for tag in "qrs":
            self.t.addObservation(ob("B", "b9", 5, tag))
        self.t.addLink("a2", "b9")
        self.t.addObservation(ob("A", "a1", 5, "t"))
        for key in [("A", "a1"), ("A", "a2"), ("A", "a3"), ("B", "b1"), ("B", "b9")]:
            self.assertEqual(tags(self.t.getHistory(*key)), list("pqrst"))

    def test_random_operations_match_brute_force(self):
        rng = random.Random(2002)
        for trial in range(250):
            tracker = self.make()
            links, seen = [], []
            ids = rng.randint(1, 7)
            for step in range(40):
                roll = rng.random()
                if roll < 0.2:
                    pair = (str(rng.randrange(ids)), str(rng.randrange(ids)))
                    links.append(pair)
                    tracker.addLink(*pair)
                elif roll < 0.65:
                    o = ob(rng.choice("AB"), str(rng.randrange(ids)), rng.randrange(6), step)
                    seen.append(o)
                    tracker.addObservation(o)
                else:
                    key = (rng.choice("AB"), str(rng.randrange(ids)))
                    self.assertEqual(tracker.getHistory(*key), brute_history(links, seen, *key))

    def test_long_chain(self):
        n = 20_000
        # The links run from the far end to the near end of a path.
        for i in reversed(range(n)):
            self.t.addLink(str(i), str(i))
            self.t.addLink(str(i + 1), str(i))
        self.t.addObservation(ob("A", "0", 2, "near end"))
        self.t.addObservation(ob("A", str(n), 1, "far end"))
        self.assertEqual(tags(self.t.getHistory("B", str(n // 2))), ["far end", "near end"])


class TestObjectTracker(ChainCases, unittest.TestCase):
    make = ObjectTracker


class TestFastQueryObjectTracker(ChainCases, unittest.TestCase):
    make = FastQueryObjectTracker


class TestOneToOneObjectTracker(SharedCases, unittest.TestCase):
    make = OneToOneObjectTracker

    def test_conflicting_links_raise_and_change_nothing(self):
        self.t.addObservation(ob("A", "a1", 1, "x"))
        self.t.addObservation(ob("A", "a2", 2, "y"))
        self.t.addObservation(ob("B", "b2", 3, "z"))
        self.t.addLink("a1", "b1")
        with self.assertRaises(ValueError):
            self.t.addLink("a1", "b2")
        with self.assertRaises(ValueError):
            self.t.addLink("a2", "b1")
        self.assertEqual(tags(self.t.getHistory("B", "b1")), ["x"])
        self.assertEqual(tags(self.t.getHistory("A", "a2")), ["y"])
        self.assertEqual(tags(self.t.getHistory("B", "b2")), ["z"])
        self.t.addLink("a2", "b2")
        self.assertEqual(tags(self.t.getHistory("A", "a2")), ["y", "z"])

    def test_random_one_to_one_matches_brute_force(self):
        rng = random.Random(7)
        for trial in range(150):
            tracker = self.make()
            partners = list(range(6))
            rng.shuffle(partners)
            pending = [(str(i), str(p)) for i, p in enumerate(partners)]
            links, seen = [], []
            for step in range(40):
                if pending and rng.random() < 0.2:
                    links.append(pending.pop())
                    tracker.addLink(*links[-1])
                o = ob(rng.choice("AB"), str(rng.randrange(6)), rng.randrange(6), step)
                seen.append(o)
                tracker.addObservation(o)
                key = (rng.choice("AB"), str(rng.randrange(6)))
                self.assertEqual(tracker.getHistory(*key), brute_history(links, seen, *key))


class TestBuildHistories(unittest.TestCase):
    def test_example_3_as_a_batch(self):
        records = [ob("A", "A1", 3, "x"), ob("B", "B1", 1, "y"), ob("A", "A2", 2, "z")]
        got = build_histories([("A1", "B1"), ("A2", "B1")], records)
        self.assertEqual(set(got), {("A", "A1"), ("B", "B1"), ("A", "A2")})
        for history in got.values():
            self.assertEqual(tags(history), ["y", "z", "x"])

    def test_empty_input(self):
        self.assertEqual(build_histories([], []), {})

    def test_ids_without_records_and_without_links(self):
        got = build_histories([("a", "b")], [ob("A", "solo", 1, "x")])
        self.assertEqual(tuple(got[("A", "a")]), ())
        self.assertEqual(tuple(got[("B", "b")]), ())
        self.assertEqual(tags(got[("A", "solo")]), ["x"])

    def test_generators_are_accepted(self):
        got = build_histories((p for p in [("a", "b")]), (o for o in [ob("B", "b", 1, "x")]))
        self.assertEqual(tags(got[("A", "a")]), ["x"])

    def test_bad_input_raises(self):
        with self.assertRaises(ValueError):
            build_histories([("", "b")], [])
        with self.assertRaises(ValueError):
            build_histories([], [ob("C", "x", 1)])
        with self.assertRaises(ValueError):
            build_histories([], [ob("A", "x", float("nan"))])

    def test_random_matches_brute_force(self):
        rng = random.Random(11)
        for trial in range(200):
            ids = rng.randint(1, 8)
            links = [(str(rng.randrange(ids)), str(rng.randrange(ids)))
                     for _ in range(rng.randrange(8))]
            records = [ob(rng.choice("AB"), str(rng.randrange(ids)), rng.randrange(5), i)
                       for i in range(rng.randrange(25))]
            got = build_histories(links, records)
            keys = {("A", a) for a, _ in links} | {("B", b) for _, b in links}
            keys |= {(o.system, o.object_id) for o in records}
            self.assertEqual(set(got), keys)
            for key in keys:
                self.assertEqual(list(got[key]), brute_history(links, records, *key))


if __name__ == "__main__":
    unittest.main()
