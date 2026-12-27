"""Tests for o006. The simulated networks live here, because the interviewer provides them."""
import contextlib
import io
import json
import random
import unittest

from solution import Machine, ReliableMachine

SAMPLE = {"1": ["2", "3"], "2": ["4", "5"], "3": ["6"], "4": [], "5": [], "6": []}
SIMPLE = {"1": ["2", "3"], "2": [], "3": []}
CHAIN = {"1": ["2"], "2": ["3"], "3": []}
FULL = {"1": ["2", "3"], "2": ["4", "5"], "3": ["6", "7"], "4": [], "5": [], "6": [], "7": []}
SINGLE = {"1": []}


class Network:
    """Holds messages in flight and delivers them. It refuses a message between non-neighbors."""

    def __init__(self, tree, root="1", cls=Machine, rng=None, drop=0.0, repeat=0.0):
        self.tree, self.root, self.cls = tree, root, cls
        self.rng, self.drop, self.repeat = rng, drop, repeat
        self.parent = {root: None}
        for node, children in tree.items():
            for child in children:
                self.parent[child] = node
        self.flight, self.log, self.printed = [], [], []
        self.machines = {node: self.build(node) for node in tree}

    def build(self, node):
        def send(target, message):
            assert target in self.tree[node] or target == self.parent[node], "not a neighbor"
            assert isinstance(message, str)
            self.log.append((node, target, message))
            copies = 1
            if self.rng is not None:
                if self.rng.random() < self.drop:
                    copies = 0
                elif self.rng.random() < self.repeat:
                    copies = 2
            self.flight.extend([(node, target, message)] * copies)

        def output(text):
            self.printed.append((node, text))

        return self.cls(node, list(self.tree[node]), self.parent[node], send, output)

    def deliver_one(self):
        index = 0 if self.rng is None else self.rng.randrange(len(self.flight))
        sender, target, message = self.flight.pop(index)
        self.machines[target].receiveMessage(sender, message)

    def drain(self):
        while self.flight:
            self.deliver_one()

    def ask(self, kind):
        """Run one full round on a network that loses nothing and return the printed text."""
        before = len(self.printed)
        self.machines[self.root].receiveMessage(None, kind)
        self.drain()
        new = self.printed[before:]
        assert len(new) == 1 and new[0][0] == self.root, new
        return new[0][1]

    def tick(self):
        for machine in list(self.machines.values()):
            machine.on_timer()

    def run_until_printed(self, expected_lines, limit=5000):
        for _ in range(limit):
            self.drain()
            if len(self.printed) >= expected_lines:
                return
            self.tick()
        raise AssertionError("the cluster never finished")


def random_tree(rng, size):
    names = [f"m{i}" for i in range(size)]
    rng.shuffle(names)
    tree = {names[0]: []}
    for name in names[1:]:
        tree[rng.choice(list(tree))].append(name)
        tree[name] = []
    return tree, names[0]


def brute_count(tree, node):
    return 1 + sum(brute_count(tree, child) for child in tree[node])


def brute_map(tree, node, is_root=True):
    if not tree[node]:
        return node if is_root else node + "[]"
    return node + "(" + ",".join(brute_map(tree, c, False) for c in tree[node]) + ")"


def brute_json(tree, node):
    return {"node": node, "children": [brute_json(tree, c) for c in tree[node]]}


def ignore(*_args):
    return None


class SourceExamples(unittest.TestCase):
    def check(self, tree, count, topology):
        net = Network(tree)
        self.assertEqual(net.ask("count"), str(count))
        self.assertEqual(net.ask("topology"), topology)
        self.assertEqual(json.loads(net.ask("topologyJson")), brute_json(tree, "1"))

    def test_sample_tree(self):
        self.check(SAMPLE, 6, "1(2(4[],5[]),3(6[]))")

    def test_sample_tree_json_text(self):
        expected = {"node": "1", "children": [
            {"node": "2", "children": [{"node": "4", "children": []}, {"node": "5", "children": []}]},
            {"node": "3", "children": [{"node": "6", "children": []}]}]}
        self.assertEqual(json.loads(Network(SAMPLE).ask("topologyJson")), expected)

    def test_simple_tree(self):
        self.check(SIMPLE, 3, "1(2[],3[])")

    def test_chain(self):
        self.check(CHAIN, 3, "1(2(3[]))")

    def test_full_tree(self):
        self.check(FULL, 7, "1(2(4[],5[]),3(6[],7[]))")

    def test_single_machine(self):
        self.check(SINGLE, 1, "1")

    def test_count_flow(self):
        net = Network(SAMPLE)
        net.ask("count")
        self.assertEqual(sorted(net.log), sorted([
            ("1", "2", "count"), ("1", "3", "count"), ("2", "4", "count"), ("2", "5", "count"),
            ("3", "6", "count"), ("4", "2", "1"), ("5", "2", "1"), ("6", "3", "1"),
            ("2", "1", "3"), ("3", "1", "2")]))


class TasksOneAndTwo(unittest.TestCase):
    def test_default_output_is_print(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            Machine("solo", [], None, ignore).receiveMessage(None, "count")
        self.assertEqual(out.getvalue(), "1\n")

    def test_rounds_can_repeat(self):
        net = Network(SAMPLE)
        for _ in range(3):
            self.assertEqual(net.ask("count"), "6")
            self.assertEqual(net.ask("topology"), "1(2(4[],5[]),3(6[]))")

    def test_children_keep_listed_order_when_replies_arrive_backwards(self):
        printed = []
        root = Machine("r", ["a", "b"], None, ignore, printed.append)
        replies = {}
        for name in "ab":
            Machine(name, [], "r", lambda _t, m, n=name: replies.update({n: m})).receiveMessage(
                "r", "topology")
        root.receiveMessage(None, "topology")
        root.receiveMessage("b", replies["b"])
        self.assertEqual(printed, [])
        root.receiveMessage("a", replies["a"])
        self.assertEqual(printed, ["r(a[],b[])"])

    def test_count_and_topology_can_overlap(self):
        for seed in range(30):
            net = Network(SAMPLE, rng=random.Random(seed))
            net.machines["1"].receiveMessage(None, "count")
            net.machines["1"].receiveMessage(None, "topology")
            net.drain()
            self.assertEqual(sorted(net.printed), [("1", "1(2(4[],5[]),3(6[]))"), ("1", "6")])

    def test_second_start_during_a_round_prints_once(self):
        net = Network(SAMPLE)
        net.machines["1"].receiveMessage(None, "count")
        net.machines["1"].receiveMessage(None, "count")
        net.drain()
        self.assertEqual(net.printed, [("1", "6")])

    def test_repeated_child_reply_inside_a_round_is_ignored(self):
        printed = []
        root = Machine("r", ["a", "b"], None, ignore, printed.append)
        root.receiveMessage(None, "count")
        root.receiveMessage("a", "5")
        root.receiveMessage("a", "5")
        self.assertEqual(printed, [])
        root.receiveMessage("b", "2")
        self.assertEqual(printed, ["8"])
        root.receiveMessage("b", "2")
        self.assertEqual(printed, ["8"])

    def test_first_answer_of_a_child_wins(self):
        printed = []
        root = Machine("r", ["a", "b"], None, ignore, printed.append)
        root.receiveMessage(None, "count")
        for sender, message in [("a", "5"), ("a", "9"), ("b", "2")]:
            root.receiveMessage(sender, message)
        self.assertEqual(printed, ["8"])

    def test_second_start_keeps_the_answers_already_received(self):
        printed, sent = [], []
        root = Machine("r", ["a", "b"], None, lambda t, _m: sent.append(t), printed.append)
        root.receiveMessage(None, "count")
        root.receiveMessage("a", "5")
        root.receiveMessage(None, "count")
        root.receiveMessage("b", "2")
        self.assertEqual(printed, ["8"])
        self.assertEqual(sent, ["a", "b"])

    def test_delivery_inside_send(self):
        """A test harness may run the receiver at once, inside the send call."""
        machines, printed = {}, []
        parent = {c: n for n, cs in SAMPLE.items() for c in cs}
        for node, children in SAMPLE.items():
            machines[node] = Machine(
                node, children, parent.get(node),
                lambda target, message, me=node: machines[target].receiveMessage(me, message),
                printed.append)
        for _ in range(2):
            machines["1"].receiveMessage(None, "count")
            machines["1"].receiveMessage(None, "topology")
        self.assertEqual(printed, ["6", "1(2(4[],5[]),3(6[]))"] * 2)

    def test_new_round_can_start_inside_the_print_call(self):
        """The machine must be ready for a new round before it reports the old one."""
        printed = []

        def output(text):
            printed.append(text)
            if len(printed) < 4:
                solo.receiveMessage(None, "count")

        solo = Machine("solo", [], None, ignore, output)
        solo.receiveMessage(None, "count")
        self.assertEqual(printed, ["1"] * 4)

    def test_string_and_json_maps_can_overlap(self):
        for seed in range(30):
            net = Network(SAMPLE, rng=random.Random(seed))
            for kind in ("topology", "topologyJson"):
                net.machines["1"].receiveMessage(None, kind)
            net.drain()
            texts = sorted(text for _, text in net.printed)
            self.assertEqual(texts[0], "1(2(4[],5[]),3(6[]))")
            self.assertEqual(json.loads(texts[1]), brute_json(SAMPLE, "1"))
            self.assertEqual(len(texts), 2)

    def test_random_trees_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(300):
            size = rng.randint(1, 25)
            tree, root = random_tree(rng, size)
            net = Network(tree, root, rng=rng)
            self.assertEqual(net.ask("count"), str(brute_count(tree, root)))
            self.assertEqual(len(net.log), 2 * (size - 1))
            self.assertEqual(net.ask("topology"), brute_map(tree, root))
            self.assertEqual(json.loads(net.ask("topologyJson")), brute_json(tree, root))

    def test_long_chain(self):
        size = 3000
        tree = {str(i): [str(i + 1)] for i in range(1, size)}
        tree[str(size)] = []
        net = Network(tree)
        self.assertEqual(net.ask("count"), str(size))
        expected = "(".join(str(i) for i in range(1, size + 1)) + "[]" + ")" * (size - 1)
        self.assertEqual(net.ask("topology"), expected)
        self.assertEqual(net.ask("topologyJson").count('"node"'), size)

    def test_wide_tree(self):
        tree = {"1": [f"c{i}" for i in range(5000)]}
        tree.update({c: [] for c in tree["1"]})
        self.assertEqual(Network(tree).ask("count"), "5001")

    def test_ids_with_quotes_give_valid_json(self):
        tree = {'a"b': ["c\\d"], "c\\d": []}
        self.assertEqual(json.loads(Network(tree, 'a"b').ask("topologyJson")), brute_json(tree, 'a"b'))


class BadInput(unittest.TestCase):
    def test_bad_wiring(self):
        for cls in (Machine, ReliableMachine):
            for node, children, parent in [
                    ("", [], None), ("a|b", [], None), ("a(", [], None), ("a,b", [], None),
                    ("a", ["a"], None), ("a", ["b", "b"], None), ("a", ["b"], "b"),
                    ("a", [], "a"), ("a", [""], None), ("a", ["b]"], None), ("a", [], ""),
                    (1, [], None), ("a", [2], None)]:
                with self.subTest(cls=cls.__name__, node=node, children=children, parent=parent):
                    with self.assertRaises(ValueError):
                        cls(node, children, parent, ignore, ignore)

    def test_wrong_sender(self):
        middle = Machine("m", ["c"], "p", ignore, ignore)
        for sender, message in [(None, "count"), ("c", "count"), ("x", "topology"),
                                ("p", "3"), ("x", "3"), (None, "3")]:
            with self.subTest(sender=sender, message=message), self.assertRaises(ValueError):
                middle.receiveMessage(sender, message)

    def test_malformed_replies(self):
        for text in ["", "0", "-1", "+1", " 1", "1.5", "\u0663", "\u00b2", "hello"]:
            printed = []
            root = Machine("r", ["a"], None, ignore, printed.append)
            root.receiveMessage(None, "count")
            with self.subTest(text=text), self.assertRaises(ValueError):
                root.receiveMessage("a", text)
            root.receiveMessage("a", "1")  # The bad message changed nothing.
            self.assertEqual(printed, ["2"])

    def test_map_reply_must_come_from_the_machine_that_wrote_it(self):
        sent = []
        Machine("a", [], "r", lambda _t, m: sent.append(m)).receiveMessage("r", "topology")
        root = Machine("r", ["a", "b"], None, ignore, ignore)
        root.receiveMessage(None, "topology")
        with self.assertRaises(ValueError):
            root.receiveMessage("b", sent[0])

    def test_reliable_machine_rejects_bad_messages(self):
        root = ReliableMachine("r", ["a"], None, ignore, ignore)
        with self.assertRaises(ValueError):
            root.start("weigh", "q1")
        with self.assertRaises(ValueError):
            root.start("count", "")
        with self.assertRaises(ValueError):
            root.start("count", "q|1")
        with self.assertRaises(ValueError):
            root.receiveMessage("a", "???")
        with self.assertRaises(ValueError):
            ReliableMachine("m", [], "p", ignore, ignore).start("count", "q1")


class TaskThree(unittest.TestCase):
    def make(self, tree, root="1", **kwargs):
        return Network(tree, root, cls=ReliableMachine, **kwargs)

    def test_examples_without_faults(self):
        for tree, count, topology in [(SAMPLE, "6", "1(2(4[],5[]),3(6[]))"), (SINGLE, "1", "1"),
                                      (CHAIN, "3", "1(2(3[]))")]:
            net = self.make(tree)
            net.machines["1"].start("count", "q1")
            net.drain()
            net.machines["1"].start("topology", "q2")
            net.drain()
            self.assertEqual(net.printed, [("1", count), ("1", topology)])

    def test_every_message_delivered_twice(self):
        net = self.make(SAMPLE, rng=random.Random(1), repeat=1.0)
        net.machines["1"].start("count", "q1")
        net.drain()
        self.assertEqual(net.printed, [("1", "6")])

    def test_delivery_inside_send(self):
        machines, printed = {}, []
        parent = {c: n for n, cs in SAMPLE.items() for c in cs}
        for node, children in SAMPLE.items():
            machines[node] = ReliableMachine(
                node, children, parent.get(node),
                lambda target, message, me=node: machines[target].receiveMessage(me, message),
                printed.append)
        for request_id in ("q1", "q1", "q2"):
            machines["1"].start("count", request_id)
        self.assertEqual(printed, ["6", "6"])

    def test_each_single_loss_is_repaired(self):
        clean = self.make(SAMPLE)
        clean.machines["1"].start("count", "q1")
        clean.drain()
        self.assertEqual(len(clean.log), 10)
        for lost in range(10):
            net = self.make(SAMPLE)
            net.machines["1"].start("count", "q1")
            step = 0
            while net.flight:
                if step == lost:
                    net.flight.pop(0)
                else:
                    net.deliver_one()
                step += 1
            self.assertEqual(net.printed, [])
            net.run_until_printed(1)
            net.drain()
            self.assertEqual(net.printed, [("1", "6")], lost)

    def test_random_faults_against_brute_force(self):
        rng = random.Random(66)
        for _ in range(150):
            tree, root = random_tree(rng, rng.randint(1, 14))
            net = self.make(tree, root, rng=rng, drop=0.3, repeat=0.3)
            net.machines[root].start("count", "q1")
            net.machines[root].start("topology", "q1")
            net.machines[root].start("topologyJson", "q2")
            net.run_until_printed(3)
            net.drain()
            texts = [text for node, text in net.printed if node == root]
            self.assertEqual(len(net.printed), 3)
            expected_json = brute_json(tree, root)
            self.assertIn(str(brute_count(tree, root)), texts)
            self.assertIn(brute_map(tree, root), texts)
            self.assertTrue(any(t.startswith("{") and json.loads(t) == expected_json for t in texts))

    def test_late_reply_does_not_enter_a_newer_request(self):
        printed, sent = [], []
        root = ReliableMachine("r", ["a", "b"], None, ignore, printed.append)
        old = ReliableMachine("a", [], "r", lambda _t, m: sent.append(m))
        requests = []
        spy = ReliableMachine("r", ["a"], None, lambda _t, m: requests.append(m), ignore)
        spy.start("count", "old")
        old.receiveMessage("r", requests[0])
        root.start("count", "new")
        root.receiveMessage("a", sent[0])
        root.receiveMessage("b", sent[0].replace("old", "new"))
        self.assertEqual(printed, [])
        root.receiveMessage("a", sent[0].replace("old", "new"))
        self.assertEqual(printed, ["3"])

    def test_repeated_start_prints_once_and_a_new_id_prints_again(self):
        net = self.make(SAMPLE)
        for request_id in ("q1", "q1", "q2"):
            net.machines["1"].start("count", request_id)
            net.drain()
        self.assertEqual(net.printed, [("1", "6"), ("1", "6")])

    def test_timer_is_quiet_when_nothing_is_missing(self):
        net = self.make(SAMPLE)
        net.tick()
        self.assertEqual(net.log, [])
        net.machines["1"].start("count", "q1")
        net.drain()
        sent = len(net.log)
        net.tick()
        self.assertEqual(len(net.log), sent)

    def test_timer_asks_only_the_silent_child(self):
        sent = []
        root = ReliableMachine("r", ["a", "b"], None, lambda t, m: sent.append((t, m)), ignore)
        root.start("count", "q1")
        child_out = []
        child = ReliableMachine("a", [], "r", lambda _t, m: child_out.append(m))
        child.receiveMessage("r", sent[0][1])
        root.receiveMessage("a", child_out[0])
        sent.clear()
        root.on_timer()
        self.assertEqual([target for target, _ in sent], ["b"])

    def test_inner_machine_restarts_with_empty_memory(self):
        for steps in range(10):
            net = self.make(SAMPLE)
            net.machines["1"].start("count", "q1")
            for _ in range(steps):
                net.deliver_one()
            net.machines["2"] = net.build("2")
            net.run_until_printed(1)
            net.drain()
            self.assertEqual(net.printed, [("1", "6")])


if __name__ == "__main__":
    unittest.main()
