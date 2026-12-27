import faulthandler
import random
import sys
import threading
import time
import unittest
from unittest import mock

from solution import (
    DISCONNECT,
    DROP_NEWEST,
    DROP_OLDEST,
    ChatServer,
    ClosedError,
    DuplicateNameError,
    Message,
    NotMemberError,
)

DEADLINE = 8.0
HANG_LIMIT = 45.0


def setUpModule():
    # A deadlock in the main thread would hang the run without a message.
    # After the limit this prints every thread's stack and ends the process.
    faulthandler.dump_traceback_later(HANG_LIMIT, exit=True)


def tearDownModule():
    faulthandler.cancel_dump_traceback_later()


def drain(client):
    """Read everything that waits now, without blocking."""
    out = []
    while True:
        try:
            message = client.receive(timeout=0)
        except ClosedError:
            return out
        if message is None:
            return out
        out.append(message)


def texts(messages):
    return [m.text for m in messages]


def run_threads(case, *jobs):
    """Run all jobs at once. Fail on an exception or on a hang."""
    errors = []
    gate = threading.Barrier(len(jobs))

    def wrap(job):
        try:
            gate.wait(DEADLINE)
            job()
        except BaseException as error:  # reported in the main thread below
            errors.append(error)

    threads = [threading.Thread(target=wrap, args=(j,), daemon=True) for j in jobs]
    for t in threads:
        t.start()
    end = time.monotonic() + DEADLINE
    for t in threads:
        t.join(max(0.0, end - time.monotonic()))
    case.assertFalse(any(t.is_alive() for t in threads), "a thread is stuck")
    if errors:
        raise errors[0]


class ExampleTests(unittest.TestCase):
    def test_example_1_every_member_receives(self):
        server = ChatServer()
        ana, bo, cy = (server.connect(n) for n in ("ana", "bo", "cy"))
        ana.join("general")
        bo.join("general")
        cy.join("random")
        sent = ana.send("general", "hello")
        self.assertEqual(sent, Message("general", "ana", 1, "hello"))
        self.assertEqual(ana.receive(timeout=0), sent)
        self.assertEqual(bo.receive(timeout=0), sent)
        self.assertIsNone(cy.receive(timeout=0))

    def test_example_2_join_and_leave(self):
        server = ChatServer()
        ana, bo = server.connect("ana"), server.connect("bo")
        ana.join("general")
        ana.send("general", "one")
        self.assertEqual(bo.join("general"), [])
        ana.send("general", "two")
        self.assertTrue(bo.leave("general"))
        ana.send("general", "three")
        self.assertEqual([(m.seq, m.text) for m in drain(bo)], [(2, "two")])
        with self.assertRaises(NotMemberError):
            bo.send("general", "four")

    def test_example_3_full_inbox(self):
        expected = {
            DROP_OLDEST: (["b", "c"], 1),
            DROP_NEWEST: (["a", "b"], 1),
            DISCONNECT: (["a", "b"], 1),
        }
        for rule, (kept, lost) in expected.items():
            with self.subTest(rule=rule):
                server = ChatServer(inbox_capacity=2, when_full=rule, echo=False)
                ana, bo = server.connect("ana"), server.connect("bo")
                ana.join("x")
                bo.join("x")
                for text in "abc":
                    ana.send("x", text)
                self.assertEqual(bo.pending, 2)
                self.assertEqual(bo.dropped, lost)
                self.assertEqual(texts(drain(bo)), kept)
                in_channel = ["ana"] if rule == DISCONNECT else ["ana", "bo"]
                self.assertEqual(server.members("x"), in_channel)

    def test_example_4_history(self):
        server = ChatServer(history_size=2)
        ana, bo = server.connect("ana"), server.connect("bo")
        ana.join("x")
        for text in "abc":
            ana.send("x", text)
        self.assertEqual(texts(bo.join("x")), ["b", "c"])
        ana.send("x", "d")
        self.assertEqual([(m.seq, m.text) for m in drain(bo)], [(4, "d")])


class EdgeTests(unittest.TestCase):
    def test_bad_settings(self):
        for bad in (0, -1, 1.5, True, "3"):
            with self.subTest(capacity=bad), self.assertRaises(ValueError):
                ChatServer(inbox_capacity=bad)
        for bad in (-1, 1.5, True, None):
            with self.subTest(history=bad), self.assertRaises(ValueError):
                ChatServer(history_size=bad)
        with self.assertRaises(ValueError):
            ChatServer(when_full="block")
        for bad in (None, 0, "no"):
            with self.subTest(echo=bad), self.assertRaises(ValueError):
                ChatServer(echo=bad)

    def test_blank_names_and_text(self):
        server = ChatServer()
        ana = server.connect("ana")
        ana.join("x")
        for bad in ("", "  ", None, 7):
            with self.subTest(bad=bad):
                for call in (server.connect, server.members, ana.join, ana.leave):
                    with self.assertRaises(ValueError):
                        call(bad)
                with self.assertRaises(ValueError):
                    ana.send(bad, "hi")
                with self.assertRaises(ValueError):
                    ana.send("x", bad)
        self.assertEqual(ana.send("x", "ok").seq, 1)  # refused sends use no number

    def test_bad_timeouts(self):
        ana = ChatServer().connect("ana")
        for bad in (-1, -0.001, float("nan"), float("inf"), True, "1"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ana.receive(timeout=bad)

    def test_huge_timeout_is_accepted(self):
        ana = ChatServer().connect("ana")
        ana.join("x")
        ana.send("x", "hi")
        self.assertEqual(ana.receive(timeout=1e300).text, "hi")
        ana.send("x", "again")
        # This integer does not fit in a float.
        self.assertEqual(ana.receive(timeout=10**400).text, "again")

    def test_timeout_returns_none_after_the_wait(self):
        ana = ChatServer().connect("ana")
        start = time.monotonic()
        self.assertIsNone(ana.receive(timeout=0.05))
        self.assertGreaterEqual(time.monotonic() - start, 0.04)

    def test_join_twice_delivers_once(self):
        server = ChatServer(history_size=5)
        ana = server.connect("ana")
        ana.join("x")
        ana.send("x", "one")
        self.assertEqual(ana.join("x"), [])
        ana.send("x", "two")
        self.assertEqual(texts(drain(ana)), ["one", "two"])
        self.assertEqual(server.members("x"), ["ana"])

    def test_leave_when_not_a_member(self):
        ana = ChatServer().connect("ana")
        self.assertFalse(ana.leave("nowhere"))
        with self.assertRaises(NotMemberError):
            ana.send("nowhere", "hi")

    def test_members(self):
        server = ChatServer()
        self.assertEqual(server.members("x"), [])
        for name in ("cy", "ana", "bo"):
            server.connect(name).join("x")
        self.assertEqual(server.members("x"), ["ana", "bo", "cy"])

    def test_numbers_continue_when_a_channel_empties(self):
        server = ChatServer(history_size=1)
        ana = server.connect("ana")
        ana.join("x")
        ana.send("x", "one")
        ana.leave("x")
        self.assertEqual(texts(ana.join("x")), ["one"])
        self.assertEqual(ana.send("x", "two").seq, 2)

    def test_channels_number_separately(self):
        ana = ChatServer().connect("ana")
        ana.join("x")
        ana.join("y")
        self.assertEqual([ana.send(c, "m").seq for c in "xyxy"], [1, 1, 2, 2])

    def test_echo_off(self):
        server = ChatServer(echo=False)
        ana, bo = server.connect("ana"), server.connect("bo")
        ana.join("x")
        bo.join("x")
        ana.send("x", "hi")
        self.assertEqual(drain(ana), [])
        self.assertEqual(texts(drain(bo)), ["hi"])

    def test_exactly_full_inbox_loses_nothing(self):
        for rule in (DROP_OLDEST, DROP_NEWEST, DISCONNECT):
            with self.subTest(rule=rule):
                server = ChatServer(inbox_capacity=2, when_full=rule)
                ana = server.connect("ana")
                ana.join("x")
                ana.send("x", "a")
                ana.send("x", "b")
                self.assertEqual((ana.pending, ana.dropped), (2, 0))
                self.assertEqual(server.members("x"), ["ana"])

    def test_disconnect(self):
        server = ChatServer()
        ana, bo = server.connect("ana"), server.connect("bo")
        for client in (ana, bo):
            client.join("x")
            client.join("y")
        ana.send("x", "hi")
        with self.assertRaises(DuplicateNameError):
            server.connect("bo")
        bo.disconnect()
        bo.disconnect()  # no effect
        self.assertEqual(server.members("x"), ["ana"])
        self.assertEqual(server.members("y"), ["ana"])
        ana.send("x", "too late")
        self.assertEqual(bo.receive().text, "hi")  # what was delivered stays
        for call in (
            bo.receive,
            lambda: bo.join("x"),
            lambda: bo.leave("x"),
            lambda: bo.send("x", "hi"),
        ):
            with self.assertRaises(ClosedError):
                call()

    def test_old_session_does_not_touch_a_new_one(self):
        server = ChatServer()
        old = server.connect("ana")
        old.join("x")
        old.disconnect()
        new = server.connect("ana")
        new.join("x")
        old.disconnect()
        self.assertEqual(server.members("x"), ["ana"])
        with self.assertRaises(DuplicateNameError):
            server.connect("ana")

    def test_overflow_disconnect_frees_the_name(self):
        server = ChatServer(inbox_capacity=1, when_full=DISCONNECT)
        ana = server.connect("ana")
        ana.join("x")
        ana.send("x", "a")
        self.assertEqual(ana.send("x", "b").seq, 2)  # overflows its own inbox
        with self.assertRaises(ClosedError):
            ana.send("x", "c")
        server.connect("ana")

    def test_leave_or_disconnect_in_the_middle_of_a_send(self):
        # The wrapper ends the membership after send has looked up the channel
        # and before the message gets a number, which a race can also do.
        # It needs the inner parts of the reference solution. A different design
        # skips it, and test_send_races_with_leave checks the same promise.
        probe = ChatServer().connect("probe")
        probe.join("x")
        joined = getattr(probe, "_joined", None)
        inner = type(joined["x"]) if isinstance(joined, dict) and "x" in joined else None
        original = getattr(inner, "publish", None)
        if original is None:
            self.skipTest("this design has no step to wrap")
        for end, error in (("leave", NotMemberError), ("disconnect", ClosedError)):
            with self.subTest(end=end):
                server = ChatServer(history_size=5)
                ana, bo = server.connect("ana"), server.connect("bo")
                ana.join("x")
                bo.join("x")

                def late_publish(channel, sender, text, echo):
                    bo.leave("x") if end == "leave" else bo.disconnect()
                    return original(channel, sender, text, echo)

                with mock.patch.object(inner, "publish", late_publish):
                    with self.assertRaises(error):
                        bo.send("x", "ghost")
                self.assertEqual(drain(ana), [])
                self.assertEqual(ana.send("x", "real").seq, 1)

    def test_send_races_with_leave(self):
        # Each send either returns a message that ana gets, or fails and leaves no trace.
        server = ChatServer()
        ana, bo = server.connect("ana"), server.connect("bo")
        ana.join("x")
        expected = []
        for i in range(200):
            bo.join("x")

            def send():
                try:
                    expected.append(bo.send("x", str(i)))
                except NotMemberError:
                    pass

            run_threads(self, send, lambda: bo.leave("x"))
        self.assertEqual(drain(ana), expected)
        self.assertEqual([m.seq for m in expected], list(range(1, len(expected) + 1)))

    def test_one_send_can_disconnect_several_slow_clients(self):
        server = ChatServer(inbox_capacity=1, when_full=DISCONNECT, echo=False)
        ana = server.connect("ana")
        slow = [server.connect(f"s{i}") for i in range(4)]
        for c in (ana, *slow):
            c.join("x")
            c.join("y")
        ana.send("x", "a")
        self.assertEqual(texts(drain(slow[0])), ["a"])  # only this one keeps up
        ana.send("x", "b")
        self.assertEqual(server.members("x"), ["ana", "s0"])
        self.assertEqual(server.members("y"), ["ana", "s0"])
        self.assertEqual([c.dropped for c in slow], [0, 1, 1, 1])
        self.assertEqual([texts(drain(c)) for c in slow], [["b"], ["a"], ["a"], ["a"]])

    def test_server_close(self):
        server = ChatServer()
        ana = server.connect("ana")
        ana.join("x")
        ana.send("x", "last")
        server.close()
        server.close()
        self.assertEqual(texts(drain(ana)), ["last"])
        with self.assertRaises(ClosedError):
            ana.receive()
        with self.assertRaises(ClosedError):
            server.connect("bo")


class Model:
    """Slow single-threaded reference that uses only plain lists and dicts."""

    def __init__(self, capacity, rule, history, echo):
        self.capacity, self.rule, self.history, self.echo = capacity, rule, history, echo
        self.logs, self.member, self.inbox, self.lost = {}, {}, {}, {}

    def connect(self, who):
        self.inbox[who], self.lost[who] = [], 0

    def join(self, who, ch):
        if who in self.member.setdefault(ch, []):
            return []
        self.member[ch].append(who)
        log = self.logs.setdefault(ch, [])
        return log[max(0, len(log) - self.history):]

    def leave(self, who, ch):
        if who not in self.member.get(ch, []):
            return False
        self.member[ch].remove(who)
        return True

    def send(self, who, ch, text):
        """Return the message and the names that the full-inbox rule removes."""
        if who not in self.member.get(ch, []):
            return None, []
        message = (ch, who, len(self.logs[ch]) + 1, text)
        self.logs[ch].append(message)
        gone = []
        for name in self.member[ch]:
            if name == who and not self.echo:
                continue
            box = self.inbox[name]
            if self.capacity is not None and len(box) == self.capacity:
                self.lost[name] += 1
                if self.rule == DISCONNECT:
                    gone.append(name)
                if self.rule != DROP_OLDEST:
                    continue
                del box[0]
            box.append(message)
        for name in gone:
            self.remove(name)
        return message, gone

    def remove(self, who):
        for names in self.member.values():
            if who in names:
                names.remove(who)


def as_tuple(m):
    return None if m is None else (m.channel, m.sender, m.seq, m.text)


class RandomModelTests(unittest.TestCase):
    def test_random_operations_match_the_model(self):
        rng = random.Random(22)
        for round_number in range(250):
            capacity = rng.choice([None, 1, 2, 4])
            rule = rng.choice([DROP_OLDEST, DROP_NEWEST, DISCONNECT])
            history, echo = rng.choice([0, 1, 3]), rng.random() < 0.7
            server = ChatServer(capacity, rule, history, echo)
            model = Model(capacity, rule, history, echo)
            clients = {}
            for step in range(80):
                who, ch = rng.choice("abcd"), rng.choice("xyz")
                op = rng.choice("jjlsssssrrrd")
                where = (round_number, step, op, who, ch)
                if who not in clients:
                    clients[who] = server.connect(who)
                    model.connect(who)
                client = clients[who]
                gone = []
                if op == "j":
                    got = [as_tuple(m) for m in client.join(ch)]
                    self.assertEqual(got, model.join(who, ch), where)
                elif op == "l":
                    self.assertEqual(client.leave(ch), model.leave(who, ch), where)
                elif op == "s":
                    want, gone = model.send(who, ch, str(step))
                    if want is None:
                        with self.assertRaises(NotMemberError):
                            client.send(ch, str(step))
                    else:
                        self.assertEqual(as_tuple(client.send(ch, str(step))), want, where)
                elif op == "r":
                    want = model.inbox[who].pop(0) if model.inbox[who] else None
                    self.assertEqual(as_tuple(client.receive(timeout=0)), want, where)
                elif rng.random() < 0.3:
                    client.disconnect()
                    model.remove(who)
                    gone = [who]
                for name in gone:
                    dead = clients.pop(name)
                    self.assertEqual(dead.dropped, model.lost[name], where)
                    self.assertEqual([as_tuple(m) for m in drain(dead)], model.inbox[name])
                    with self.assertRaises(ClosedError):
                        dead.join(ch)
                self.assertEqual(server.members(ch), sorted(model.member.get(ch, [])), where)
                for name, c in clients.items():
                    self.assertEqual(c.pending, len(model.inbox[name]), where)
                    self.assertEqual(c.dropped, model.lost[name], where)


class ThreadTests(unittest.TestCase):
    def setUp(self):
        # Very frequent thread switches make races far more likely to show.
        self._interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        self.addCleanup(sys.setswitchinterval, self._interval)

    def test_all_members_see_one_order_and_lose_nothing(self):
        server = ChatServer()
        clients = [server.connect(f"c{i}") for i in range(6)]
        for c in clients:
            c.join("x")
        each = 150
        total = each * len(clients)
        seen = {c.name: [] for c in clients}

        def sender(c):
            return lambda: [c.send("x", str(i)) for i in range(each)]

        def reader(c):
            def job():
                for _ in range(total):
                    seen[c.name].append(c.receive(timeout=DEADLINE))
            return job

        run_threads(self, *[f(c) for c in clients for f in (sender, reader)])
        first = seen["c0"]
        self.assertEqual([m.seq for m in first], list(range(1, total + 1)))
        for c in clients:
            self.assertEqual(seen[c.name], first)
            mine = [m.text for m in first if m.sender == c.name]
            self.assertEqual(mine, [str(i) for i in range(each)])

    def test_history_meets_live_messages_without_gap_or_repeat(self):
        server = ChatServer(history_size=10_000)
        ana = server.connect("ana")
        ana.join("x")
        count = 400
        late = [server.connect(f"late{i}") for i in range(5)]
        got = {}

        def talk():
            for i in range(count):
                ana.send("x", str(i))

        def arrive(client, wait_for):
            def job():
                while ana.pending < wait_for:
                    time.sleep(0)
                got[client.name] = client.join("x")
            return job

        run_threads(self, talk, *[arrive(c, 60 * i) for i, c in enumerate(late)])
        for c in late:
            numbers = [m.seq for m in got[c.name] + drain(c)]
            self.assertEqual(numbers, list(range(1, count + 1)))

    def test_many_joins_each_meet_live_messages_exactly(self):
        server = ChatServer(history_size=2)
        talkers = [server.connect(f"t{i}") for i in range(3)]
        for c in talkers:
            c.join("x")
        done = threading.Event()

        def talk(c):
            def job():
                while not done.is_set():
                    c.send("x", "m")
                    drain(c)
            return job

        def visit():
            guest = server.connect("guest")
            try:
                for _ in range(1500):
                    old = guest.join("x")
                    time.sleep(0)
                    guest.leave("x")
                    numbers = [m.seq for m in old + drain(guest)]
                    if numbers:
                        want = list(range(numbers[0], numbers[0] + len(numbers)))
                        self.assertEqual(numbers, want)
            finally:
                done.set()

        run_threads(self, visit, *[talk(c) for c in talkers])

    def test_join_and_leave_during_sends(self):
        server = ChatServer()
        ana, bo = server.connect("ana"), server.connect("bo")
        ana.join("x")
        stays = []

        def talk():
            for i in range(600):
                ana.send("x", str(i))

        def visit():
            for _ in range(100):
                bo.join("x")
                time.sleep(0)
                bo.leave("x")
                stays.append([m.seq for m in drain(bo)])
                # Nothing may arrive once leave has returned.
                self.assertEqual(bo.pending, 0)

        run_threads(self, talk, visit)
        last = 0
        for stay in stays:
            if stay:
                self.assertGreater(stay[0], last)
                self.assertEqual(stay, list(range(stay[0], stay[0] + len(stay))))
                last = stay[-1]

    def test_concurrent_first_joins_share_one_channel(self):
        for _ in range(150):
            server = ChatServer()
            clients = [server.connect(str(i)) for i in range(6)]
            run_threads(self, *[lambda c=c: c.join("new") for c in clients])
            clients[0].send("new", "hi")
            self.assertEqual([c.pending for c in clients], [1] * 6)

    def test_one_winner_for_a_name(self):
        for _ in range(200):
            server, wins = ChatServer(), []

            def attempt():
                try:
                    wins.append(server.connect("ana"))
                except DuplicateNameError:
                    pass

            run_threads(self, *[attempt] * 6)
            self.assertEqual(len(wins), 1)

    def test_blocked_receivers_wake(self):
        for end in ("disconnect", "close"):
            with self.subTest(end=end):
                server = ChatServer()
                ana = server.connect("ana")
                closed = []

                def wait():
                    try:
                        ana.receive()
                    except ClosedError:
                        closed.append(True)

                def stop():
                    time.sleep(0.05)
                    ana.disconnect() if end == "disconnect" else server.close()

                run_threads(self, wait, wait, wait, stop)
                self.assertEqual(len(closed), 3)

    def test_blocked_receiver_gets_a_message(self):
        server = ChatServer()
        ana, bo = server.connect("ana"), server.connect("bo")
        ana.join("x")
        bo.join("x")
        got = []

        def later():
            time.sleep(0.05)
            ana.send("x", "hi")

        run_threads(self, lambda: got.append(bo.receive()), later)
        self.assertEqual(texts(got), ["hi"])

    def test_several_receivers_share_one_inbox(self):
        ana = ChatServer().connect("ana")
        ana.join("x")
        parts = [[], [], []]

        def reader(part):
            return lambda: part.extend(ana.receive(timeout=DEADLINE) for _ in range(100))

        def talk():
            for i in range(300):
                ana.send("x", str(i))

        run_threads(self, talk, *[reader(p) for p in parts])
        self.assertEqual(sorted(m.seq for p in parts for m in p), list(range(1, 301)))
        for part in parts:
            self.assertEqual([m.seq for m in part], sorted(m.seq for m in part))

    def test_short_timeouts_never_lose_a_message(self):
        # A reader may time out at the moment when a send wakes it.
        ana = ChatServer().connect("ana")
        ana.join("x")
        count, got, done = 400, [], threading.Event()

        def reader():
            while True:
                finished = done.is_set()  # read before the last check
                message = ana.receive(timeout=0.0001)
                if message is not None:
                    got.append(message.seq)
                elif finished:
                    return

        def talk():
            for i in range(count):
                ana.send("x", str(i))
                time.sleep(0.0001)
            done.set()

        run_threads(self, talk, reader, reader, reader)
        self.assertEqual(sorted(got), list(range(1, count + 1)))

    def test_idle_client_does_not_stop_senders(self):
        server = ChatServer(inbox_capacity=3)
        idle, a, b = (server.connect(n) for n in ("idle", "a", "b"))
        for c in (idle, a, b):
            c.join("x")
        run_threads(self, *[lambda c=c: [c.send("x", "m") for _ in range(200)] for c in (a, b)])
        self.assertEqual(idle.dropped, 397)
        self.assertEqual([m.seq for m in drain(idle)], [398, 399, 400])

    def test_chaos_ends_without_deadlock_or_ghost_members(self):
        for rule in (DROP_OLDEST, DISCONNECT):
            server = ChatServer(inbox_capacity=5, when_full=rule, history_size=3)

            def worker(number):
                def job():
                    rng = random.Random(number)
                    client = server.connect(f"w{number}")
                    for _ in range(250):
                        try:
                            op, ch = rng.random(), rng.choice("xyz")
                            if op < 0.25:
                                client.join(ch)
                            elif op < 0.35:
                                client.leave(ch)
                            elif op < 0.8:
                                client.send(ch, "m")
                            elif op < 0.97:
                                client.receive(timeout=0)
                            else:
                                client.disconnect()
                        except NotMemberError:
                            pass
                        except ClosedError:
                            # disconnect waits for a disconnect that is under way.
                            client.disconnect()
                            client = server.connect(f"w{number}")
                    client.disconnect()
                return job

            with self.subTest(rule=rule):
                run_threads(self, *[worker(i) for i in range(6)])
                self.assertEqual([server.members(c) for c in "xyz"], [[], [], []])

    def test_join_races_with_disconnect(self):
        server = ChatServer()
        for i in range(150):
            client = server.connect("ana")

            def join():
                try:
                    client.join("x")
                except ClosedError:
                    pass

            run_threads(self, join, client.disconnect)
            self.assertEqual(server.members("x"), [], i)


if __name__ == "__main__":
    unittest.main()
