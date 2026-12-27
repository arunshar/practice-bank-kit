import json
import random
import tracemalloc
import unittest

from solution import (ActiveChatTracker, LateActiveChatTracker, LateMessageCounter,
                      PairAnchoredCounter, RecentMessageCounter, run_chat_operations,
                      run_message_operations)

I, E = "interact", "end"


def brute_count(log, user, chat, window, own_anchor=False):
    """Count from the full log of (user, chat, minute)."""
    times = [t for u, c, t in log if (u, c) == (user, chat)]
    anchors = times if own_anchor else [t for _, _, t in log]
    return sum(t >= max(anchors) - window for t in times)


def brute_active(log, user, window, reopen=True):
    """Count active chats from the full log of (user, chat, minute, type)."""
    total = 0
    for chat in {c for u, c, _, _ in log if u == user}:
        events = [(t, kind) for u, c, t, kind in log if (u, c) == (user, chat)]
        events.sort(key=lambda event: event[0])  # stable, so ties keep arrival order
        ends = [i for i, (_, kind) in enumerate(events) if kind == E]
        if ends and not reopen:
            continue
        after = events[ends[-1] + 1:] if ends else events
        cutoff = max(t for _, _, t, _ in log) - window
        total += any(t >= cutoff for t, _ in after)
    return total


def next_minute(rng, now, late):
    """Return a new minute: never earlier than now, or possibly late."""
    if late:
        return max(0, now + rng.randint(-9, 4))
    return now + rng.choice([0, 0, 1, 1, 2, 5, 9])


class MessageExamples(unittest.TestCase):
    def test_source_example(self):
        text = ('{"operations":[["process",1,10,0],["process",1,10,15],'
                '["get_recent_message",1,10],["process",2,20,16],["get_recent_message",1,10]]}')
        self.assertEqual(run_message_operations(text), [2, 1])

    def test_sample_log_entry(self):
        counter = RecentMessageCounter()
        counter.process_event(user_id=123, chat_id=235, timestamp=12)
        self.assertEqual(counter.get_count(123, 235), 1)
        self.assertEqual(counter.get_count(235, 123), 0)


class MessageCounterTests(unittest.TestCase):
    in_order = (RecentMessageCounter, LateMessageCounter)

    def test_empty_and_unknown(self):
        for cls in (*self.in_order, PairAnchoredCounter):
            counter = cls()
            self.assertEqual(counter.get_count(0, 0), 0)
            counter.process_event(1, 1, 5)
            self.assertEqual(counter.get_count(1, 2), 0)
            self.assertEqual(counter.get_count(2, 1), 0)

    def test_window_edge(self):
        for cls in self.in_order:
            for window in (0, 5, 14, 15):
                counter = cls(window)
                counter.process_event(1, 1, 100)
                counter.process_event(2, 2, 100 + window)
                self.assertEqual(counter.get_count(1, 1), 1)
                counter.process_event(2, 2, 101 + window)
                self.assertEqual(counter.get_count(1, 1), 0)

    def test_same_minute_messages_all_count(self):
        for cls in (*self.in_order, PairAnchoredCounter):
            counter = cls()
            for _ in range(4):
                counter.process_event(1, 1, 0)
            self.assertEqual(counter.get_count(1, 1), 4)
            counter.process_event(1, 1, 16)
            self.assertEqual(counter.get_count(1, 1), 1)

    def test_order_rules(self):
        counter = RecentMessageCounter()
        counter.process_event(1, 1, 20)
        with self.assertRaises(ValueError):
            counter.process_event(2, 2, 19)
        self.assertEqual(counter.get_count(2, 2), 0)
        self.assertEqual(counter.get_count(1, 1), 1)
        counter.process_event(2, 2, 20)
        self.assertEqual(counter.get_count(2, 2), 1)

    def test_bad_input_changes_nothing(self):
        for cls in (*self.in_order, PairAnchoredCounter):
            counter = cls()
            counter.process_event(1, 1, 0)
            for bad in (-1, True, 1.0, "1", None):
                for args in ((bad, 1, 99), (1, bad, 99), (1, 1, bad)):
                    with self.assertRaises(ValueError):
                        counter.process_event(*args)
                with self.assertRaises(ValueError):
                    counter.get_count(bad, 1)
                with self.assertRaises(ValueError):
                    counter.get_count(1, bad)
                with self.assertRaises(ValueError):
                    cls(bad)
            self.assertEqual(counter.get_count(1, 1), 1)

    def test_late_messages(self):
        counter = LateMessageCounter()
        counter.process_event(1, 1, 30)
        counter.process_event(1, 1, 15)  # exactly 15 minutes older, so it counts
        self.assertEqual(counter.get_count(1, 1), 2)
        counter.process_event(1, 1, 14)  # too old on arrival
        self.assertEqual(counter.get_count(1, 1), 2)
        counter.process_event(2, 2, 31)
        self.assertEqual(counter.get_count(1, 1), 1)

    def test_pair_anchor(self):
        counter = PairAnchoredCounter()
        counter.process_event(1, 1, 0)
        counter.process_event(1, 1, 15)
        counter.process_event(2, 2, 1000)
        self.assertEqual(counter.get_count(1, 1), 2)
        counter.process_event(1, 1, 16)  # behind the other pair, which is allowed
        self.assertEqual(counter.get_count(1, 1), 2)
        with self.assertRaises(ValueError):
            counter.process_event(1, 1, 15)
        self.assertEqual(counter.get_count(1, 1), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(18)
        cases = ((RecentMessageCounter, False, False), (LateMessageCounter, False, False),
                 (LateMessageCounter, True, False), (PairAnchoredCounter, False, True))
        for cls, late, own_anchor in cases:
            for _ in range(120):
                window = rng.randint(0, 6)
                counter, log, now = cls(window), [], 0
                for _ in range(35):
                    minute = next_minute(rng, now, late)
                    now = max(now, minute)
                    event = (rng.randrange(2), rng.randrange(3), minute)
                    log.append(event)
                    counter.process_event(*event)
                    for user in range(2):
                        for chat in range(3):
                            self.assertEqual(
                                counter.get_count(user, chat),
                                brute_count(log, user, chat, window, own_anchor),
                                (cls.__name__, window, log, user, chat))


class ActiveChatTests(unittest.TestCase):
    trackers = (ActiveChatTracker, LateActiveChatTracker)

    def play(self, cls, events, **options):
        tracker = cls(**options)
        for event in events:
            tracker.process_event(*event)
        return tracker

    def test_source_example(self):
        text = ('{"operations":[["process_event",1,10,0,"interact"],'
                '["process_event",1,11,1,"interact"],["get_active_chat_cnt",1],'
                '["process_event",1,10,2,"end"],["get_active_chat_cnt",1],'
                '["process_event",2,20,17,"interact"],["get_active_chat_cnt",1]]}')
        self.assertEqual(run_chat_operations(text), [2, 1, 0])

    def test_empty_and_unknown(self):
        for cls in self.trackers:
            self.assertEqual(cls().get_active_chat_cnt(7), 0)
            self.assertEqual(self.play(cls, [(1, 1, 0, I)]).get_active_chat_cnt(7), 0)

    def test_window_edge_and_refresh(self):
        for cls in self.trackers:
            tracker = self.play(cls, [(1, 1, 0, I), (2, 2, 15, I)])
            self.assertEqual(tracker.get_active_chat_cnt(1), 1)
            tracker.process_event(2, 2, 16, I)
            self.assertEqual(tracker.get_active_chat_cnt(1), 0)
            tracker = self.play(cls, [(1, 1, 0, I), (1, 1, 5, I), (2, 2, 20, I)])
            self.assertEqual(tracker.get_active_chat_cnt(1), 1)
            tracker.process_event(2, 2, 21, I)
            self.assertEqual(tracker.get_active_chat_cnt(1), 0)

    def test_repeated_interactions_are_one_chat(self):
        for cls in self.trackers:
            tracker = self.play(cls, [(1, 1, 0, I), (1, 1, 0, I), (1, 1, 1, I)])
            self.assertEqual(tracker.get_active_chat_cnt(1), 1)

    def test_same_chat_id_for_two_users(self):
        for cls in self.trackers:
            tracker = self.play(cls, [(1, 5, 0, I), (2, 5, 0, I), (1, 5, 1, E)])
            self.assertEqual(tracker.get_active_chat_cnt(1), 0)
            self.assertEqual(tracker.get_active_chat_cnt(2), 1)

    def test_end_advances_time(self):
        for cls in self.trackers:
            tracker = self.play(cls, [(1, 1, 0, I), (9, 9, 16, E)])
            self.assertEqual(tracker.get_active_chat_cnt(1), 0)
            self.assertEqual(tracker.get_active_chat_cnt(9), 0)

    def test_end_twice_and_end_first(self):
        for cls in self.trackers:
            tracker = self.play(cls, [(1, 1, 0, E), (1, 1, 1, I), (1, 2, 1, I),
                                      (1, 1, 2, E), (1, 1, 3, E)])
            self.assertEqual(tracker.get_active_chat_cnt(1), 1)

    def test_reopen_in_the_same_minute(self):
        for cls in self.trackers:
            tracker = self.play(cls, [(1, 1, 4, I), (1, 1, 4, E), (1, 1, 4, I)])
            self.assertEqual(tracker.get_active_chat_cnt(1), 1)
            tracker.process_event(2, 2, 19, I)
            self.assertEqual(tracker.get_active_chat_cnt(1), 1)
            tracker.process_event(2, 2, 20, I)
            self.assertEqual(tracker.get_active_chat_cnt(1), 0)

    def test_no_reopen(self):
        tracker = self.play(ActiveChatTracker, [(1, 1, 0, I), (1, 1, 1, E), (1, 1, 2, I)],
                            allow_reopen=False)
        self.assertEqual(tracker.get_active_chat_cnt(1), 0)
        tracker.process_event(1, 2, 500, I)
        tracker.process_event(1, 1, 500, I)
        self.assertEqual(tracker.get_active_chat_cnt(1), 1)

    def test_late_events_use_event_time(self):
        # An "end" that arrives late does not close a chat that was used after it.
        tracker = self.play(LateActiveChatTracker, [(1, 1, 10, I), (1, 1, 8, E)])
        self.assertEqual(tracker.get_active_chat_cnt(1), 1)
        # An "interact" that arrives late does not reopen a chat that ended after it.
        tracker = self.play(LateActiveChatTracker, [(1, 1, 10, E), (1, 1, 8, I)])
        self.assertEqual(tracker.get_active_chat_cnt(1), 0)
        # An "interact" that is too old on arrival changes nothing.
        tracker = self.play(LateActiveChatTracker, [(2, 2, 30, I), (1, 1, 14, I)])
        self.assertEqual(tracker.get_active_chat_cnt(1), 0)
        tracker.process_event(1, 1, 15, I)
        self.assertEqual(tracker.get_active_chat_cnt(1), 1)

    def test_late_events_between_known_ones(self):
        # The late "interact" at 11 lies between the "interact" at 10 and the "end" at 12.
        tracker = self.play(LateActiveChatTracker, [(1, 1, 10, I), (1, 1, 12, E), (1, 1, 11, I)])
        self.assertEqual(tracker.get_active_chat_cnt(1), 0)
        tracker.process_event(1, 1, 12, I)  # the same minute as the "end", but it came later
        self.assertEqual(tracker.get_active_chat_cnt(1), 1)
        tracker.process_event(2, 2, 27, E)  # minute 12 is exactly 15 minutes old
        self.assertEqual(tracker.get_active_chat_cnt(1), 1)
        tracker.process_event(2, 2, 28, E)
        self.assertEqual(tracker.get_active_chat_cnt(1), 0)

    def test_late_end_closes_the_whole_chat(self):
        tracker = self.play(LateActiveChatTracker, [(1, 1, 5, I), (1, 1, 7, I), (2, 2, 20, I)])
        tracker.process_event(1, 1, 6, E)
        self.assertEqual(tracker.get_active_chat_cnt(1), 1)
        tracker.process_event(1, 1, 7, E)
        self.assertEqual(tracker.get_active_chat_cnt(1), 0)

    def test_bad_input_changes_nothing(self):
        for cls in self.trackers:
            tracker = self.play(cls, [(1, 1, 0, I)])
            for bad in (-1, False, 2.0, "2", None):
                for args in ((bad, 1, 99, I), (1, bad, 99, I), (1, 1, bad, I)):
                    with self.assertRaises(ValueError):
                        tracker.process_event(*args)
                with self.assertRaises(ValueError):
                    tracker.get_active_chat_cnt(bad)
                with self.assertRaises(ValueError):
                    cls(bad)
            for bad_type in ("END", "", None, "message"):
                with self.assertRaises(ValueError):
                    tracker.process_event(1, 1, 99, bad_type)
            self.assertEqual(tracker.get_active_chat_cnt(1), 1)
        tracker = self.play(ActiveChatTracker, [(1, 1, 5, I)])
        with self.assertRaises(ValueError):
            tracker.process_event(1, 1, 4, E)
        self.assertEqual(tracker.get_active_chat_cnt(1), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(81)
        cases = ((ActiveChatTracker, False, {}), (LateActiveChatTracker, False, {}),
                 (LateActiveChatTracker, True, {}),
                 (ActiveChatTracker, False, {"allow_reopen": False}))
        for cls, late, options in cases:
            for _ in range(150):
                window = rng.randint(0, 6)
                tracker, log, now = cls(window, **options), [], 0
                for _ in range(35):
                    minute = next_minute(rng, now, late)
                    now = max(now, minute)
                    event = (rng.randrange(2), rng.randrange(3), minute, rng.choice([I, I, E]))
                    log.append(event)
                    tracker.process_event(*event)
                    for user in range(2):
                        self.assertEqual(
                            tracker.get_active_chat_cnt(user),
                            brute_active(log, user, window, options.get("allow_reopen", True)),
                            (cls.__name__, window, log, user))


class RunnerTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(run_message_operations('{"operations":[]}'), [])
        self.assertEqual(run_chat_operations('{"operations":[["get_active_chat_cnt",3]]}'), [0])

    def test_bad_documents(self):
        for text in ("", "[]", "{}", '{"operations":3}', '{"operations":[[]]}',
                     '{"operations":[5]}', '{"operations":[["drop",1,2]]}',
                     '{"operations":[[["process"],1,2,3]]}',
                     '{"operations":[["process",1,2]]}', '{"operations":[["process",1,2,"3"]]}',
                     '{"operations":[["process_event",1,2,3]]}'):
            for run in (run_message_operations, run_chat_operations):
                with self.assertRaises(ValueError):
                    run(text)


    def test_deep_nesting(self):
        for text in ("[" * 200_000, '{"operations":' + "[" * 200_000 + "]" * 200_000 + "}"):
            for run in (run_message_operations, run_chat_operations):
                with self.assertRaises(ValueError):
                    run(text)


class BoundedMemoryTests(unittest.TestCase):
    """Old chats must leave memory. Each minute here brings one chat that never returns."""

    EVENTS = 20000
    LIMIT_BYTES = 200_000  # one retained entry per chat would need well over 1 MB

    def retained(self, tracker, extra):
        tracemalloc.start()
        try:
            for minute in range(self.EVENTS):
                tracker.process_event(minute, minute, minute, *extra(minute))
            return tracemalloc.get_traced_memory()[0]
        finally:
            tracemalloc.stop()

    def test_counters(self):
        for cls in (RecentMessageCounter, LateMessageCounter):
            self.assertLess(self.retained(cls(), lambda _: ()), self.LIMIT_BYTES, cls.__name__)

    def test_trackers(self):
        for cls in (ActiveChatTracker, LateActiveChatTracker):
            for kinds in ((I,), (E,), (I, E)):
                used = self.retained(cls(), lambda minute: (kinds[minute % len(kinds)],))
                self.assertLess(used, self.LIMIT_BYTES, (cls.__name__, kinds))


class LargeInputTests(unittest.TestCase):
    def test_two_hundred_thousand_operations(self):
        # 1000 messages a minute go round 5000 chats, so 5000 chats stay in the window.
        operations = [["process", i % 5000, 1, i // 1000] for i in range(199_999)]
        operations.append(["get_recent_message", 0, 1])
        # Chat 0 speaks in minutes 0, 5, ..., 195. The window at the end is [184, 199].
        self.assertEqual(run_message_operations(json.dumps({"operations": operations})), [3])


if __name__ == "__main__":
    unittest.main()
