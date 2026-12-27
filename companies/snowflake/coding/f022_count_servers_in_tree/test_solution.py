"""Tests for f022. The simulated networks live here, because the interviewer provides them."""
import contextlib
import io
import random
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

from solution import HostNode, RepeatSafeNode, Message, Node, ReliableNode

SAMPLE = {"1": ["2", "3", "4"], "2": [], "3": ["5", "6"], "4": [], "5": [], "6": []}
SINGLE = {"1": []}


def request(request_id="r1"):
    return Message("request_count", request_id, {})


def reply(child, count, request_id="r1"):
    return Message("reply_count", request_id, {"count": count, "child_id": child})


class Cluster:
    """Holds messages in flight. It refuses a message between servers that are not neighbors."""

    def __init__(self, tree, root="1", cls=Node, rng=None, drop=0.0, repeat=0.0):
        self.tree, self.root, self.cls = tree, root, cls
        self.rng, self.drop, self.repeat = rng, drop, repeat
        self.parent = {root: None}
        for node, children in tree.items():
            for child in children:
                self.parent[child] = node
        self.now = 0.0
        self.flight, self.log, self.printed = [], [], []
        self.nodes = {name: self.build(name) for name in tree}

    def build(self, name):
        def output(total):
            self.printed.append((name, total))

        children = list(self.tree[name])
        if self.cls is HostNode:
            return HostNode(name, children, self.network, output)
        extra = {"clock": lambda: self.now} if self.cls is ReliableNode else {}
        return self.cls(name, self.parent[name], children, self.network, output, **extra)

    def network(self, source, target, message):
        assert target in self.tree[source] or target == self.parent[source], "not a neighbor"
        self.log.append((source, target, message))
        copies = 1
        if self.rng is not None:
            if self.rng.random() < self.drop:
                copies = 0
            while copies and self.rng.random() < self.repeat:
                copies += 1
        self.flight.extend([(source, target, message)] * copies)

    def deliver(self, source, target, message):
        node = self.nodes[target]
        handler = node.receive if self.cls is HostNode else node.call
        handler(source, message)

    def drain(self):
        while self.flight:
            index = -1 if self.rng is None else self.rng.randrange(len(self.flight))
            self.deliver(*self.flight.pop(index))

    def start(self, request_id="r1"):
        self.deliver(None, self.root, request(request_id))

    def run(self, request_id="r1"):
        self.start(request_id)
        self.drain()
        return self.printed

    def run_with_timer(self, ticks=4000):
        """Advance the clock by 100 ms at a time until no server has work left."""
        for _ in range(ticks):
            self.drain()
            if all(node.is_idle() for node in self.nodes.values()):
                return
            self.now += 0.1
            for node in self.nodes.values():
                node.on_timer_tick()
        raise AssertionError("the cluster never finished")


def random_tree(rng, size):
    names = [f"s{i}" for i in range(size)]
    rng.shuffle(names)
    tree = {names[0]: []}
    for name in names[1:]:
        tree[rng.choice(list(tree))].append(name)
        tree[name] = []
    return tree, names[0]


def brute_count(tree, node):
    return 1 + sum(brute_count(tree, child) for child in tree[node])


def recorder():
    sent, printed = [], []
    return sent, printed, lambda a, b, m: sent.append((a, b, m)), printed.append


class SlowInt(int):
    """A count whose addition pauses, so an update without a lock loses a value."""

    def __radd__(self, other):
        time.sleep(0.002)
        return int(other) + int(self)

    def __add__(self, other):
        time.sleep(0.002)
        return int(self) + int(other)


class Part1(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(Cluster(SAMPLE).run(), [("1", 6)])

    def test_source_example_messages(self):
        cluster = Cluster(SAMPLE)
        cluster.run()
        got = sorted((a, b, m.kind, m.request_id, m.payload.get("count"), m.payload.get("child_id"))
                     for a, b, m in cluster.log if m.kind == "reply_count")
        self.assertEqual(got, [
            ("2", "1", "reply_count", "r1", 1, "2"), ("3", "1", "reply_count", "r1", 3, "3"),
            ("4", "1", "reply_count", "r1", 1, "4"), ("5", "3", "reply_count", "r1", 1, "5"),
            ("6", "3", "reply_count", "r1", 1, "6")])
        asked = sorted((a, b) for a, b, m in cluster.log if m.kind == "request_count")
        self.assertEqual(asked, [("1", "2"), ("1", "3"), ("1", "4"), ("3", "5"), ("3", "6")])

    def test_single_server(self):
        cluster = Cluster(SINGLE)
        self.assertEqual(cluster.run(), [("1", 1)])
        self.assertEqual(cluster.log, [])

    def test_default_output_is_print(self):
        node = Node("1", None, [], lambda *_: None)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            node.call(None, request())
        self.assertEqual(out.getvalue(), "1\n")

    def test_root_waits_for_every_child(self):
        sent, printed, net, out = recorder()
        node = Node("1", None, ["2", "3"], net, out)
        node.call(None, request())
        node.call("3", reply("3", 4))
        self.assertEqual(printed, [])
        node.call("2", reply("2", 2))
        self.assertEqual(printed, [7])

    def test_two_counts_at_the_same_time(self):
        sent, printed, net, out = recorder()
        node = Node("p", "top", ["a", "b"], net, out)
        node.call("top", request("x"))
        node.call("top", request("y"))
        node.call("a", reply("a", 1, "x"))
        node.call("b", reply("b", 10, "y"))
        self.assertEqual(len(sent), 4)
        node.call("a", reply("a", 1, "y"))
        self.assertEqual(sent[-1], ("p", "top", reply("p", 12, "y")))
        node.call("b", reply("b", 5, "x"))
        self.assertEqual(sent[-1], ("p", "top", reply("p", 7, "x")))
        self.assertEqual(printed, [])

    def test_reply_for_unknown_count_is_ignored(self):
        for cls in (Node, RepeatSafeNode):
            sent, printed, net, out = recorder()
            node = cls("1", None, ["2"], net, out)
            node.call("2", reply("2", 1, "never started"))
            self.assertEqual((sent, printed), ([], []))

    def test_random_trees_in_random_order(self):
        rng = random.Random(22)
        for _ in range(200):
            tree, root = random_tree(rng, rng.randint(1, 25))
            for cls in (Node, RepeatSafeNode, HostNode):
                cluster = Cluster(tree, root, cls, rng)
                self.assertEqual(cluster.run(), [(root, brute_count(tree, root))])
                self.assertEqual(len(cluster.log), 2 * (len(tree) - 1))

    def test_long_chain_and_wide_star(self):
        size = 3000
        chain = {str(i): [str(i + 1)] for i in range(1, size)}
        chain[str(size)] = []
        self.assertEqual(Cluster(chain).run(), [("1", size)])
        star = {"1": [str(i) for i in range(2, size + 1)]}
        star.update({name: [] for name in star["1"]})
        self.assertEqual(Cluster(star).run(), [("1", size)])


class Threads(unittest.TestCase):
    def test_replies_that_arrive_together(self):
        for cls in (Node, RepeatSafeNode):
            children = [f"c{i}" for i in range(20)]
            _, printed, net, out = recorder()
            node = cls("1", None, children, net, out)
            node.call(None, request())
            gate = threading.Barrier(len(children))

            def answer(child):
                gate.wait()
                node.call(child, reply(child, SlowInt(2)))

            with ThreadPoolExecutor(len(children)) as pool:
                list(pool.map(answer, children))
            self.assertEqual(printed, [41])

    def test_network_that_delivers_inside_send(self):
        # The reply comes back before send_async returns. A lock held during a send would block.
        for cls in (Node, RepeatSafeNode, ReliableNode):
            nodes, printed = {}, []

            def net(source, target, message):
                nodes[target].call(source, message)

            nodes["1"] = cls("1", None, ["2", "3"], net, printed.append)
            nodes["2"] = cls("2", "1", [], net, printed.append)
            nodes["3"] = cls("3", "1", [], net, printed.append)
            worker = threading.Thread(target=nodes["1"].call, args=(None, request()), daemon=True)
            worker.start()
            worker.join(3)
            self.assertFalse(worker.is_alive(), "a lock is held during a send")
            self.assertEqual(printed, [3])

    def test_thread_pool_network_with_copies(self):
        rng = random.Random(5)
        for _ in range(10):
            tree, root = random_tree(rng, 40)
            cluster = Cluster(tree, root, RepeatSafeNode)
            pool = ThreadPoolExecutor(8)
            left, guard, quiet = [0], threading.Lock(), threading.Event()

            def job(source, target, message):
                try:
                    cluster.nodes[target].call(source, message)
                finally:
                    with guard:
                        left[0] -= 1
                        if left[0] == 0:
                            quiet.set()

            def net(source, target, message, copies=2):
                with guard:
                    left[0] += copies
                for _ in range(copies):
                    pool.submit(job, source, target, message)

            cluster.network = net
            cluster.nodes = {name: cluster.build(name) for name in tree}
            net(None, root, request(), copies=4)
            self.assertTrue(quiet.wait(5))
            pool.shutdown()
            self.assertEqual(cluster.printed, [(root, 40)])


class Part2(unittest.TestCase):
    def test_repeated_reply_counts_once(self):
        _, printed, net, out = recorder()
        node = RepeatSafeNode("1", None, ["2", "3"], net, out)
        node.call(None, request())
        node.call("2", reply("2", 5))
        node.call("2", reply("2", 5))
        self.assertEqual(printed, [])
        node.call("3", reply("3", 1))
        node.call("3", reply("3", 1))
        self.assertEqual(printed, [7])

    def test_repeated_request_while_running_is_ignored(self):
        sent, _, net, out = recorder()
        node = RepeatSafeNode("p", "top", ["a", "b"], net, out)
        node.call("top", request())
        node.call("a", reply("a", 3))
        node.call("top", request())
        self.assertEqual(len(sent), 2)
        node.call("b", reply("b", 1))
        self.assertEqual(sent[2:], [("p", "top", reply("p", 5))])

    def test_repeated_request_after_the_end_gets_the_same_answer(self):
        sent, _, net, out = recorder()
        node = RepeatSafeNode("p", "top", ["a"], net, out)
        node.call("top", request())
        node.call("a", reply("a", 3))
        node.call("top", request())
        answer = ("p", "top", reply("p", 4))
        self.assertEqual(sent[1:], [answer, answer])

    def test_leaf_answers_every_copy(self):
        sent, _, net, out = recorder()
        node = RepeatSafeNode("p", "top", [], net, out)
        node.call("top", request())
        node.call("top", request())
        self.assertEqual(sent, [("p", "top", reply("p", 1))] * 2)

    def test_root_prints_once_per_request_id(self):
        for tree, total in ((SAMPLE, 6), (SINGLE, 1)):
            for cls in (RepeatSafeNode, ReliableNode, HostNode):
                cluster = Cluster(tree, cls=cls)
                cluster.start()
                cluster.start()
                cluster.drain()
                cluster.start()
                cluster.drain()
                self.assertEqual(cluster.printed, [("1", total)])
                cluster.run("r2")
                self.assertEqual(cluster.printed, [("1", total)] * 2)

    def test_random_copies(self):
        rng = random.Random(222)
        for _ in range(200):
            tree, root = random_tree(rng, rng.randint(1, 20))
            for cls in (RepeatSafeNode, HostNode):
                cluster = Cluster(tree, root, cls, rng, repeat=0.3)
                cluster.start("a")
                cluster.start("b")
                cluster.start("a")
                cluster.drain()
                self.assertEqual(cluster.printed, [(root, brute_count(tree, root))] * 2)


class Part3(unittest.TestCase):
    def test_no_loss(self):
        cluster = Cluster(SAMPLE, cls=ReliableNode)
        self.assertEqual(cluster.run(), [("1", 6)])
        self.assertTrue(all(node.is_idle() for node in cluster.nodes.values()))
        cluster.now = 100.0
        before = len(cluster.log)
        for node in cluster.nodes.values():
            node.on_timer_tick()
        self.assertEqual(len(cluster.log), before)

    def test_random_loss_copies_and_order(self):
        rng = random.Random(2222)
        for _ in range(120):
            tree, root = random_tree(rng, rng.randint(1, 15))
            cluster = Cluster(tree, root, ReliableNode, rng, drop=0.35, repeat=0.2)
            cluster.start("a")
            cluster.start("b")
            cluster.run_with_timer()
            self.assertEqual(cluster.printed, [(root, brute_count(tree, root))] * 2)

    def test_each_single_loss_is_repaired(self):
        # Lose the k-th message that is sent, for every k, and lose nothing else.
        clean = Cluster(SAMPLE, cls=ReliableNode)
        clean.run()
        for lost in range(len(clean.log)):
            cluster = Cluster(SAMPLE, cls=ReliableNode)
            plain = cluster.network

            def net(source, target, message):
                plain(source, target, message)
                if len(cluster.log) == lost + 1:
                    cluster.flight.pop()

            cluster.network = net
            cluster.nodes = {name: cluster.build(name) for name in SAMPLE}
            cluster.start()
            cluster.run_with_timer()
            self.assertEqual(cluster.printed, [("1", 6)])

    def test_retry_times(self):
        now = [0.0]
        sent, _, net, out = recorder()
        node = ReliableNode("1", None, ["2"], net, out, clock=lambda: now[0])
        node.call(None, request())
        self.assertEqual(len(sent), 1)
        due, count = 0.0, 1
        for wait in (0.2, 0.4, 0.8, 1.6, 2.0, 2.0):
            due += wait
            now[0] = due - 0.001
            node.on_timer_tick()
            self.assertEqual(len(sent), count)
            now[0] = due  # The exact due time counts as due.
            node.on_timer_tick()
            node.on_timer_tick()
            count += 1
            self.assertEqual(len(sent), count)
        self.assertFalse(node.is_idle())

    def test_silent_child_for_a_very_long_time(self):
        now = [0.0]
        sent, printed, net, out = recorder()
        node = ReliableNode("1", None, ["2"], net, out, clock=lambda: now[0])
        node.call(None, request())
        for _ in range(1200):
            now[0] += 2.0
            node.on_timer_tick()
        self.assertEqual(len(sent), 1201)
        self.assertEqual(printed, [])

    def test_failed_delivery_is_not_confirmed(self):
        # The child rejects a damaged copy and stays silent, so the parent will retry.
        now = [0.0]
        to_child, _, net, out = recorder()
        parent = ReliableNode("1", None, ["2"], net, out, clock=lambda: now[0])
        parent.call(None, request())
        from_child, _, net2, out2 = recorder()
        child = ReliableNode("2", "1", [], net2, out2, clock=lambda: now[0])
        good = to_child[0][2]
        with self.assertRaises(ValueError):
            child.call("1", Message(good.kind, "", good.payload))
        self.assertEqual(from_child, [])
        child.call("1", good)
        self.assertGreaterEqual(len(from_child), 1)

    def test_packets_without_a_usable_message_id_are_rejected(self):
        sent, _, net, out = recorder()
        node = ReliableNode("p", "top", ["a"], net, out)
        for kind in ("data", "ack"):
            for bad in (None, "", 7, ["x"]):
                packet = Message("transport", "r1", {
                    "type": kind, "message_id": bad,
                    "inner_kind": "request_count", "inner_payload": {}})
                with self.subTest(kind=kind, bad=bad), self.assertRaises(ValueError):
                    node.call("top", packet)
        self.assertEqual(sent, [])
        self.assertTrue(node.is_idle())

    def test_only_the_receiver_can_confirm_a_message(self):
        sent, _, net, out = recorder()
        node = ReliableNode("1", None, ["2", "3"], net, out)
        node.call(None, request())
        ids = {target: m.payload["message_id"] for _, target, m in sent}

        def ack(message_id):
            return Message("transport", "r1", {"type": "ack", "message_id": message_id})

        node.call("3", ack(ids["2"]))
        node.call("3", ack(ids["3"]))
        node.call("3", ack("unknown"))
        self.assertFalse(node.is_idle())
        node.call("2", ack(ids["2"]))
        self.assertTrue(node.is_idle())


class HostInterface(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(Cluster(SAMPLE, cls=HostNode).run(), [("1", 6)])

    def test_send_async_name(self):
        sent, _, net, out = recorder()
        HostNode("1", ["2"], net, out).sendAsync("2", request())
        self.assertEqual(sent, [("1", "2", request())])

    def test_parent_is_the_first_requester(self):
        sent, printed, net, out = recorder()
        node = HostNode("p", ["a"], net, out)
        for bad in ("a", "p", ""):
            with self.assertRaises(ValueError):
                node.receive(bad, request())
        node.receive("top", request())
        for bad in ("other", None, "a"):
            with self.assertRaises(ValueError):
                node.receive(bad, request("r2"))
        node.receive("a", reply("a", 1))
        self.assertEqual(sent[-1], ("p", "top", reply("p", 2)))
        self.assertEqual(printed, [])


class Validation(unittest.TestCase):
    def test_bad_wiring(self):
        for args in (("", None, []), ("1", "", []), ("1", None, [""]), ("1", None, ["1"]),
                     ("1", "1", []), ("1", None, ["2", "2"]), ("1", "2", ["2"]), (1, None, []),
                     ("1", None, [2])):
            for cls in (Node, RepeatSafeNode, ReliableNode):
                with self.assertRaises(ValueError, msg=str(args)):
                    cls(*args, lambda *_: None)
        with self.assertRaises(ValueError):
            HostNode("1", ["1"], lambda *_: None)

    def test_bad_messages_change_nothing(self):
        bad = [("9", reply("9", 1)), (None, reply("2", 1)), ("2", reply("3", 1)),
               ("2", Message("reply_count", "r1", {"count": 1})),
               ("2", Message("reply_count", "r1", {"child_id": "2"})),
               ("2", reply("2", 0)), ("2", reply("2", -1)), ("2", reply("2", "1")),
               ("2", reply("2", True)), ("2", reply("2", 1.0)), ("2", reply("2", 1, "")),
               ("2", Message("reply_count", "r1", None)), ("2", request()), (None, request("")), (None, Message("other", "r1", {}))]
        for cls in (Node, RepeatSafeNode):
            sent, printed, net, out = recorder()
            node = cls("1", None, ["2", "3"], net, out)
            node.call(None, request())
            for sender, message in bad:
                with self.assertRaises(ValueError, msg=str((sender, message))):
                    node.call(sender, message)
            node.call("2", reply("2", 1))
            node.call("3", reply("3", 1))
            self.assertEqual((len(sent), printed), (2, [3]))

    def test_request_must_come_from_the_parent(self):
        for cls in (Node, RepeatSafeNode, ReliableNode):
            node = cls("p", "top", [], lambda *_: None)
            for sender in (None, "other"):
                with self.assertRaises(ValueError):
                    node.call(sender, request())

    def test_reliable_node_rejects_unknown_packets(self):
        node = ReliableNode("p", "top", ["a"], lambda *_: None)
        for sender, message in (("top", request()), ("a", reply("a", 1)), ("zzz", request())):
            with self.assertRaises(ValueError):
                node.call(sender, message)


if __name__ == "__main__":
    unittest.main()
