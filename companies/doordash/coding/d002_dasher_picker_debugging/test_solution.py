"""Tests for d002. They import only public names from the module `solution`."""
import random
import threading
import unittest
from collections import Counter
from unittest import mock

from solution import (Backend, ConsistentHashRouter, DasherMap, DasherPicker,
                      DeliveryAssignmentService, FairDasherPicker, HashRing, HttpRequest, Pod,
                      TrafficRouter, WeightedDasherMap, assign_bounded)


def picks(picker, count):
    return [picker.pick() for _ in range(count)]


class BrutePicker:
    """A plain list that follows the slot rule in question.md with no index map."""

    def __init__(self):
        self.items, self.cursor = [], 0

    def add(self, d):
        self.items.append(d)

    def remove(self, d):
        slot = self.items.index(d)
        self.items[slot] = self.items[-1]
        self.items.pop()
        if self.cursor >= len(self.items):
            self.cursor = 0

    def pick(self):
        if not self.items:
            return None
        chosen = self.items[self.cursor]
        self.cursor = (self.cursor + 1) % len(self.items)
        return chosen


class TestDasherPicker(unittest.TestCase):
    def test_example_1_two_full_rotations(self):
        self.assertEqual(picks(DasherPicker(["a", "b", "c"]), 7), list("abcabca"))

    def test_example_2_remove_middle_then_moved_dasher(self):
        p = DasherPicker(["a", "b", "c", "d"])
        p.remove("b")
        self.assertEqual(p.slots(), {0: "a", 1: "d", 2: "c"})
        p.remove("d")  # d was moved, so a stale slot shows here
        self.assertEqual(p.slots(), {0: "a", 1: "c"})
        self.assertEqual(picks(p, 3), ["a", "c", "a"])

    def test_example_3_remove_tail_under_cursor(self):
        p = DasherPicker(["a", "b", "c"])
        self.assertEqual(picks(p, 2), ["a", "b"])
        p.remove("c")
        self.assertEqual(picks(p, 3), ["a", "b", "a"])

    def test_example_4_empty_and_one(self):
        p = DasherPicker()
        self.assertIsNone(p.pick())
        self.assertEqual(p.add("a"), 0)
        self.assertEqual(picks(p, 3), ["a"] * 3)
        p.remove("a")
        self.assertEqual((len(p), p.slots(), p.pick()), (0, {}, None))
        self.assertEqual(p.add("b"), 0)
        self.assertEqual(p.pick(), "b")

    def test_example_5_a_moved_dasher_can_wait(self):
        p = DasherPicker(["a", "b", "c", "d"])
        picks(p, 2)
        p.remove("b")
        self.assertEqual(picks(p, 4), ["c", "a", "d", "c"])

    def test_adjust_key(self):
        p = DasherPicker(["a", "b", "c"])
        self.assertEqual(p.adjust_key(0), "a")
        self.assertEqual(p.slots(), {0: "c", 1: "b"})
        self.assertEqual(p.adjust_key(1), "b")
        self.assertEqual(p.slots(), {0: "c"})
        for bad in (-1, 1, 5, True, "0", None):
            with self.assertRaises(ValueError):
                p.adjust_key(bad)
        p.remove("c")
        with self.assertRaises(ValueError):
            p.adjust_key(0)

    def test_bad_input(self):
        p = DasherPicker(["a"])
        for bad in ("a", "", None, 3):
            with self.assertRaises(ValueError):
                p.add(bad)
        with self.assertRaises(KeyError):
            p.remove("zz")
        self.assertEqual(p.slots(), {0: "a"})

    def test_slots_is_a_copy(self):
        p = DasherPicker(["a"])
        p.slots()[0] = "zz"
        self.assertEqual(p.pick(), "a")

    def test_random_against_brute(self):
        rng = random.Random(2)
        for _ in range(150):
            p, b, serial = DasherPicker(), BrutePicker(), 0
            for _ in range(80):
                roll = rng.random()
                if roll < 0.3:
                    serial += 1
                    p.add(f"d{serial}")
                    b.add(f"d{serial}")
                elif roll < 0.55 and b.items:
                    gone = rng.choice(b.items)
                    p.remove(gone)
                    b.remove(gone)
                else:
                    self.assertEqual(p.pick(), b.pick())
                self.assertEqual(p.slots(), dict(enumerate(b.items)))


class TestFairDasherPicker(unittest.TestCase):
    def test_no_one_is_skipped(self):
        p = FairDasherPicker(["a", "b", "c", "d"])
        picks(p, 2)
        p.remove("b")
        self.assertEqual(picks(p, 4), ["c", "d", "a", "c"])

    def test_newcomer_waits_for_everyone(self):
        p = FairDasherPicker(["a", "b"])
        p.pick()
        p.add("c")
        self.assertEqual(picks(p, 4), ["b", "a", "c", "b"])

    def test_edges(self):
        p = FairDasherPicker()
        self.assertIsNone(p.pick())
        p.add("a")
        with self.assertRaises(ValueError):
            p.add("a")
        with self.assertRaises(ValueError):
            p.add("")
        with self.assertRaises(KeyError):
            p.remove("b")
        self.assertEqual(len(p), 1)

    def test_random_against_list(self):
        rng = random.Random(3)
        p, line = FairDasherPicker(), []
        for serial in range(4000):
            roll = rng.random()
            if roll < 0.25:
                p.add(f"d{serial}")
                line.append(f"d{serial}")
            elif roll < 0.48 and line:
                gone = line.pop(rng.randrange(len(line)))
                p.remove(gone)
            else:
                want = None
                if line:
                    want = line.pop(0)
                    line.append(want)
                self.assertEqual(p.pick(), want)


class TestDasherMap(unittest.TestCase):
    def test_empty_and_one(self):
        m = DasherMap()
        self.assertIsNone(m.pick())
        self.assertIsNone(m.take())
        m.add("a")
        self.assertEqual(m.pick(), "a")
        self.assertEqual(len(m), 1)  # a pick keeps the dasher
        self.assertEqual(m.take(), "a")  # the drawn slot is also the last one
        self.assertEqual((len(m), m.slots()), (0, {}))
        m.add("a")
        self.assertEqual(m.pick(), "a")

    def test_pick_is_uniform(self):
        m = DasherMap("abcd", rng=random.Random(11))
        counts = Counter(picks(m, 20000))
        self.assertEqual(set(counts), set("abcd"))
        for n in counts.values():
            self.assertAlmostEqual(n / 20000, 0.25, delta=0.02)

    def test_default_generator_varies(self):
        self.assertGreater(len(set(picks(DasherMap("abcdefgh"), 200))), 1)

    def test_take_is_uniform_and_drains(self):
        rng = random.Random(12)
        firsts = Counter()
        for _ in range(6000):
            m = DasherMap("abc", rng=rng)
            drained = [m.take() for _ in range(3)]
            self.assertEqual(sorted(drained), list("abc"))
            self.assertIsNone(m.take())
            firsts[drained[0]] += 1
        for d in "abc":
            self.assertAlmostEqual(firsts[d] / 6000, 1 / 3, delta=0.03)

    def test_slots_stay_contiguous(self):
        rng = random.Random(13)
        m, alive = DasherMap(rng=rng), set()
        for serial in range(3000):
            roll = rng.random()
            if roll < 0.45:
                m.add(f"d{serial}")
                alive.add(f"d{serial}")
            elif roll < 0.7 and alive:
                gone = rng.choice(sorted(alive))
                m.remove(gone)
                alive.remove(gone)
            else:
                taken = m.take()
                if alive:
                    alive.remove(taken)
                else:
                    self.assertIsNone(taken)
            slots = m.slots()
            self.assertEqual(set(slots), set(range(len(alive))))
            self.assertEqual(set(slots.values()), alive)


class TestWeightedDasherMap(unittest.TestCase):
    def check_shares(self, m, weights, draws=12000):
        counts, total = Counter(picks(m, draws)), sum(weights.values())
        self.assertLessEqual(set(counts), set(weights))
        for d, w in weights.items():
            self.assertAlmostEqual(counts[d] / draws, w / total, delta=0.025, msg=d)

    def test_example_6_shares(self):
        m = WeightedDasherMap(rng=random.Random(5))
        m.add("a", 1)
        m.add("b", 3)
        self.check_shares(m, {"a": 1, "b": 3})

    def test_edges(self):
        m = WeightedDasherMap()
        self.assertIsNone(m.pick())
        for bad in (0, -1, 1.5, True, None):
            with self.assertRaises(ValueError):
                m.add("a", bad)
        m.add("a", 2)
        with self.assertRaises(ValueError):
            m.add("a", 2)
        with self.assertRaises(KeyError):
            m.remove("b")
        self.assertEqual((m.pick(), len(m)), ("a", 1))
        m.remove("a")
        self.assertIsNone(m.pick())

    def test_shares_after_churn(self):
        rng = random.Random(6)
        m, weights = WeightedDasherMap(rng=random.Random(7)), {}
        for round_no in range(8):
            for i in range(9):
                name = f"r{round_no}_{i}"
                weights[name] = rng.randint(1, 20)
                m.add(name, weights[name])
            for name in rng.sample(sorted(weights), 7):
                m.remove(name)
                del weights[name]
            self.assertEqual(len(m), len(weights))
            self.check_shares(m, weights)


class Recorder:
    def __init__(self, on_call=None):
        self.rows, self.on_call = [], on_call

    def record_delivery(self, delivery_id, dasher_id):
        if self.on_call:
            self.on_call(delivery_id, dasher_id)
        self.rows.append((delivery_id, dasher_id))


class TestDeliveryAssignmentService(unittest.TestCase):
    def test_assign_consumes_and_records(self):
        rec = Recorder()
        s = DeliveryAssignmentService(rec, rng=random.Random(1))
        self.assertIsNone(s.assign_delivery("o0"))
        self.assertEqual(rec.rows, [])
        for d in "abc":
            s.add_dasher(d)
        got = [s.assign_delivery(f"o{i}") for i in range(1, 5)]
        self.assertEqual(sorted(got[:3]), list("abc"))
        self.assertIsNone(got[3])
        self.assertEqual(rec.rows, [(f"o{i + 1}", got[i]) for i in range(3)])
        self.assertEqual(s.available_count(), 0)

    def test_pick_is_uniform(self):
        rng, firsts = random.Random(14), Counter()
        for _ in range(6000):
            s = DeliveryAssignmentService(Recorder(), rng=rng)
            for d in "abc":
                s.add_dasher(d)
            firsts[s.pick_dasher()] += 1
        for d in "abc":
            self.assertAlmostEqual(firsts[d] / 6000, 1 / 3, delta=0.03)

    def test_services_do_not_share_a_pool(self):
        one, two = (DeliveryAssignmentService(Recorder()) for _ in range(2))
        one.add_dasher("a")
        self.assertEqual((two.available_count(), two.pick_dasher()), (0, None))

    def test_bad_input_and_return_to_pool(self):
        s = DeliveryAssignmentService(Recorder())
        s.add_dasher("a")
        with self.assertRaises(ValueError):
            s.add_dasher("a")
        with self.assertRaises(ValueError):
            s.assign_delivery("")
        self.assertEqual(s.available_count(), 1)
        self.assertEqual(s.pick_dasher(), "a")
        s.add_dasher("a")
        self.assertEqual(s.pick_dasher(), "a")

    def test_failed_recording_returns_the_dasher(self):
        def fail(*_):
            raise TimeoutError("remote service is slow")
        s = DeliveryAssignmentService(Recorder(fail))
        s.add_dasher("a")
        with self.assertRaises(TimeoutError):
            s.assign_delivery("o1")
        self.assertEqual((s.available_count(), s.pick_dasher()), (1, "a"))

    def test_failed_recording_after_someone_else_returned_the_dasher(self):
        def on_call(_, dasher_id):
            s.add_dasher(dasher_id)
            raise TimeoutError("remote service is slow")
        s = DeliveryAssignmentService(Recorder(on_call))
        s.add_dasher("a")
        with self.assertRaises(TimeoutError):  # the first error is not replaced by another
            s.assign_delivery("o1")
        self.assertEqual((s.pick_dasher(), s.pick_dasher()), ("a", None))

    def test_pool_is_usable_during_the_remote_call(self):
        done = []

        def on_call(*_):
            helper = threading.Thread(target=lambda: (s.add_dasher("b"), done.append(1)), daemon=True)
            helper.start()
            helper.join(timeout=1.0)
            done.append(helper.is_alive())
        s = DeliveryAssignmentService(Recorder(on_call))
        s.add_dasher("a")
        self.assertEqual(s.assign_delivery("o1"), "a")
        self.assertEqual(done, [1, False])  # the helper finished while the call was open

    def test_threads_never_share_a_dasher(self):
        rec = Recorder()
        s = DeliveryAssignmentService(rec)
        for i in range(400):
            s.add_dasher(f"d{i}")
        workers = [threading.Thread(target=lambda w=w: [s.assign_delivery(f"o{w}_{i}") for i in range(60)])
                   for w in range(8)]
        for t in workers:
            t.start()
        for t in workers:
            t.join()
        self.assertEqual(len(rec.rows), 400)
        self.assertEqual(len({d for _, d in rec.rows}), 400)


class TestTrafficRouter(unittest.TestCase):
    def route_names(self, router, count):
        out = [router.route(HttpRequest("u")) for _ in range(count)]
        return [p.name if p else None for p in out]

    def test_example_7_down_pod_does_not_load_its_neighbor(self):
        r = TrafficRouter(Backend("api", [Pod("p0"), Pod("p1", available=False), Pod("p2")]))
        self.assertEqual(self.route_names(r, 6), ["p0", "p2"] * 3)

    def test_nothing_available(self):
        self.assertEqual(self.route_names(TrafficRouter(Backend("api")), 2), [None, None])
        r = TrafficRouter(Backend("api", [Pod("p0", False), Pod("p1", False)]))
        self.assertEqual(self.route_names(r, 2), [None, None])

    def test_recovery_and_membership_change(self):
        pods = [Pod("p0"), Pod("p1"), Pod("p2")]
        backend = Backend("api", pods)
        r = TrafficRouter(backend)
        self.assertEqual(self.route_names(r, 2), ["p0", "p1"])
        backend.pods.pop()  # the cursor now points past the end
        self.assertEqual(self.route_names(r, 2), ["p0", "p1"])
        pods[0].available = False
        self.assertEqual(self.route_names(r, 2), ["p1", "p1"])
        pods[0].available = True
        self.assertEqual(self.route_names(r, 2), ["p0", "p1"])

    def test_even_spread_for_every_down_pattern(self):
        for n in range(1, 6):
            for mask in range(1, 1 << n):
                pods = [Pod(f"p{i}", bool(mask >> i & 1)) for i in range(n)]
                up = [p.name for p in pods if p.available]
                got = self.route_names(TrafficRouter(Backend("api", pods)), 3 * len(up))
                self.assertEqual(got, up * 3)


def table_hash(table):
    return lambda text: table[text]


def brute_owner(nodes, virtual, hash_fn, key):
    """Try every point: the nearest one at or after the key, or else the smallest one."""
    points = [(hash_fn(f"{n}#{i}"), n) for n in nodes for i in range(virtual)]
    after = [p for p in points if p[0] >= hash_fn(key)]
    return min(after or points)[1]


class TestHashRing(unittest.TestCase):
    def test_example_8_touching_wrap_and_tie(self):
        table = {"A#0": 10, "B#0": 20, "C#0": 20, "low": 3, "at": 10, "mid": 11, "tie": 20, "high": 21}
        ring = HashRing(["C", "B", "A"], virtual_nodes=1, hash_fn=table_hash(table))
        got = {k: ring.get_node(k) for k in ("low", "at", "mid", "tie", "high")}
        self.assertEqual(got, {"low": "A", "at": "A", "mid": "B", "tie": "B", "high": "A"})
        ring.remove_node("B")
        self.assertEqual((ring.get_node("mid"), ring.get_node("low")), ("C", "A"))

    def test_edges(self):
        ring = HashRing()
        self.assertIsNone(ring.get_node("k"))
        ring.add_node("A")
        self.assertEqual((ring.get_node("k"), ring.get_node(""), len(ring)), ("A", "A", 1))
        for bad in ("A", "", None):
            with self.assertRaises(ValueError):
                ring.add_node(bad)
        with self.assertRaises(KeyError):
            ring.remove_node("B")
        with self.assertRaises(ValueError):
            ring.get_node(7)
        for bad in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                HashRing(virtual_nodes=bad)
        ring.remove_node("A")
        self.assertIsNone(ring.get_node("k"))

    def test_failed_add_leaves_the_ring_unchanged(self):
        ring = HashRing(["A", "B"], 1, table_hash({"A#0": 10, "B#0": 20, "k": 5}))
        with self.assertRaises(KeyError):
            ring.add_node("C")  # the hash function does not know this node
        self.assertEqual((len(ring), ring.get_node("k")), (2, "A"))

    def test_random_against_brute(self):
        rng = random.Random(21)
        for _ in range(200):
            virtual, nodes = rng.randint(1, 4), [f"n{i}" for i in range(rng.randint(1, 5))]
            table = {f"{n}#{i}": rng.randint(0, 25) for n in nodes for i in range(virtual)}
            table.update({f"k{j}": rng.randint(0, 27) for j in range(15)})
            rng.shuffle(nodes)
            ring = HashRing(nodes, virtual, table_hash(table))
            if len(nodes) > 1:
                ring.remove_node(nodes.pop())
            for j in range(15):
                want = brute_owner(nodes, virtual, table_hash(table), f"k{j}")
                self.assertEqual(ring.get_node(f"k{j}"), want)

    def test_only_a_small_share_moves(self):
        keys = [f"user{i}" for i in range(6000)]
        ring = HashRing([f"n{i}" for i in range(9)])
        before = {k: ring.get_node(k) for k in keys}
        ring.add_node("new")
        after = {k: ring.get_node(k) for k in keys}
        moved = [k for k in keys if before[k] != after[k]]
        self.assertEqual({after[k] for k in moved}, {"new"})
        self.assertTrue(0.05 < len(moved) / len(keys) < 0.17, len(moved))
        ring.remove_node("new")
        self.assertEqual({k: ring.get_node(k) for k in keys}, before)

    def test_layout_ignores_the_sequence_of_additions(self):
        one, two = HashRing(["a", "b", "c"]), HashRing(["c", "a", "b"])
        for i in range(500):
            self.assertEqual(one.get_node(f"k{i}"), two.get_node(f"k{i}"))

    def test_default_hash_is_not_the_salted_builtin(self):
        with mock.patch("builtins.hash", side_effect=AssertionError("hash() differs per process")):
            self.assertEqual(HashRing(["a"]).get_node("k"), "a")

    def test_virtual_nodes_reduce_the_spread(self):
        def worst(virtual):
            ring = HashRing([f"n{i}" for i in range(10)], virtual_nodes=virtual)
            loads = Counter(ring.get_node(f"user{i}") for i in range(10000))
            return max(loads.values()) / 1000
        self.assertLess(worst(200), 1.35)
        self.assertGreater(worst(1), worst(200))


class TestConsistentHashRouter(unittest.TestCase):
    def setUp(self):
        self.pods = [Pod(f"p{i}") for i in range(5)]
        self.router = ConsistentHashRouter(Backend("api", self.pods))
        self.users = [f"user{i}" for i in range(1500)]

    def where(self):
        return {u: self.router.route(HttpRequest(u)).name for u in self.users}

    def test_same_user_same_pod(self):
        first = self.where()
        self.assertEqual(self.where(), first)
        self.assertEqual(set(first.values()), {p.name for p in self.pods})
        self.assertIs(self.router.route(HttpRequest("user1", "/other")),
                      self.router.route(HttpRequest("user1", "/cart")))

    def test_down_pod_moves_only_its_own_users(self):
        before = self.where()
        self.pods[2].available = False
        during = self.where()
        self.assertNotIn("p2", during.values())
        for u in self.users:
            if before[u] != "p2":
                self.assertEqual(during[u], before[u])
        self.assertGreater(len({during[u] for u in self.users if before[u] == "p2"}), 1)
        self.pods[2].available = True
        self.assertEqual(self.where(), before)

    def test_add_and_remove_pod(self):
        before = self.where()
        self.router.add_pod(Pod("p5"))
        self.assertEqual({p for u, p in self.where().items() if p != before[u]}, {"p5"})
        self.router.remove_pod("p5")
        self.assertEqual(self.where(), before)
        with self.assertRaises(ValueError):
            self.router.add_pod(Pod("p1"))
        with self.assertRaises(KeyError):
            self.router.remove_pod("p9")

    def test_nothing_available(self):
        for p in self.pods:
            p.available = False
        self.assertIsNone(self.router.route(HttpRequest("u")))
        self.assertIsNone(ConsistentHashRouter(Backend("api")).route(HttpRequest("u")))


class TestAssignBounded(unittest.TestCase):
    def test_example_9_overflow_goes_clockwise(self):
        table = {"A#0": 10, "B#0": 20, "k1": 1, "k2": 2, "k3": 3, "k4": 4}
        ring = HashRing(["A", "B"], virtual_nodes=1, hash_fn=table_hash(table))
        self.assertEqual(assign_bounded(ring, ["k1", "k2", "k3", "k4"], 0), ["A", "A", "B", "B"])
        self.assertEqual(assign_bounded(ring, ["k1", "k2", "k3", "k4"], 50), ["A", "A", "A", "B"])
        self.assertEqual(assign_bounded(ring, ["k1", "k2", "k3", "k4"], 51), ["A"] * 4)

    def test_one_repeated_key_visits_the_nodes_in_ring_sequence(self):
        table = {"A#0": 10, "B#0": 20, "C#0": 20, "mid": 11}
        ring = HashRing(["C", "B", "A"], virtual_nodes=1, hash_fn=table_hash(table))
        self.assertEqual(assign_bounded(ring, ["mid"] * 3, 0), ["B", "C", "A"])

    def test_repeated_key_against_brute(self):
        rng = random.Random(22)
        for _ in range(200):
            virtual, nodes = rng.randint(1, 4), [f"n{i}" for i in range(rng.randint(1, 5))]
            table = {f"{n}#{i}": rng.randint(0, 25) for n in nodes for i in range(virtual)}
            table["k"] = rng.randint(0, 27)
            left, want = list(nodes), []
            while left:  # the next choice is the owner among the nodes that still have room
                want.append(brute_owner(left, virtual, table_hash(table), "k"))
                left.remove(want[-1])
            ring = HashRing(nodes, virtual, table_hash(table))
            self.assertEqual(assign_bounded(ring, ["k"] * len(nodes), 0), want)

    def test_limit_holds(self):
        ring = HashRing([f"n{i}" for i in range(7)], virtual_nodes=3)
        keys = [f"k{i}" for i in range(700)]
        for slack, limit in ((0, 100), (10, 110), (25, 125)):
            loads = Counter(assign_bounded(ring, keys, slack))
            self.assertEqual(sum(loads.values()), 700)
            self.assertLessEqual(max(loads.values()), limit)

    def test_large_slack_matches_the_plain_owner(self):
        ring = HashRing(["a", "b", "c"])
        keys = [f"k{i}" for i in range(200)]
        self.assertEqual(assign_bounded(ring, keys, 300), [ring.get_node(k) for k in keys])

    def test_edges(self):
        self.assertEqual(assign_bounded(HashRing(), [], 0), [])
        with self.assertRaises(ValueError):
            assign_bounded(HashRing(), ["k"], 0)
        for bad in (-1, 2.5, True):
            with self.assertRaises(ValueError):
                assign_bounded(HashRing(["a"]), ["k"], bad)


if __name__ == "__main__":
    unittest.main()
