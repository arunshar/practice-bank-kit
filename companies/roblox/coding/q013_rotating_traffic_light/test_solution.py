"""Tests for q013. Time is faked, so no test sleeps."""
import random
import unittest

from solution import DEFAULT_PHASES, TimerTrafficLight, TrafficLight


class FakeTime:
    """A clock that moves by hand, with one-shot timers and a count of pending ones."""

    def __init__(self, now=0):
        self.now = now
        self.pending = {}
        self.next_handle = 0      # the first handle is 0, which is falsy on purpose
        self.most_pending = 0

    def clock(self):
        return self.now

    def set_timer(self, callback, delay):
        if delay < 0:
            raise AssertionError("negative delay")
        handle = self.next_handle
        self.next_handle += 1
        self.pending[handle] = (self.now + delay, callback)
        self.most_pending = max(self.most_pending, len(self.pending))
        return handle

    def clear_timer(self, handle):
        del self.pending[handle]  # KeyError when the handle is stale

    def advance(self, ms):
        """Move on by ms and fire every due timer exactly on time."""
        target = self.now + ms
        while self.pending:
            handle = min(self.pending, key=lambda h: self.pending[h][0])
            due, callback = self.pending[handle]
            if due > target:
                break
            self.now = due
            del self.pending[handle]
            callback()
        self.now = target

    def fire_now(self):
        """Fire the only pending timer at the current time, early or late."""
        (handle, (_, callback)), = self.pending.items()
        del self.pending[handle]
        callback()


class SlowLight:
    """Brute force: count down one millisecond at a time."""

    def __init__(self, phases):
        self.phases = phases
        self.running = True
        self.index, self.left = 0, phases[0][1]

    def step(self, ms):
        for _ in range(ms if self.running else 0):
            self.left -= 1
            if self.left == 0:
                self.index = (self.index + 1) % len(self.phases)
                self.left = self.phases[self.index][1]

    def start(self):
        self.running = True

    def pause(self):
        self.running = False

    def reset(self):
        self.running = False
        self.index, self.left = 0, self.phases[0][1]

    def state(self):
        return self.phases[self.index][0], self.left, self.running


def state(light):
    return light.light(), light.remaining(), light.is_running()


def build_plain(time, **options):
    return TrafficLight(time.clock, **options)


def build_timer(time, drawn=None, **options):
    drawn = [] if drawn is None else drawn
    return TimerTrafficLight(time.clock, time.set_timer, time.clear_timer,
                             drawn.append, **options)


class SharedRules:
    """Rules that both models obey when every timer is on time."""

    def test_defaults(self):
        self.assertEqual(tuple(DEFAULT_PHASES),
                         (("red", 3000), ("green", 3000), ("yellow", 1000)))

    def test_example_1_rotation_and_boundaries(self):
        time = FakeTime()
        light = self.build(time)
        seen = []
        for moment in (0, 2999, 3000, 5999, 6000, 6999, 7000, 10000):
            time.advance(moment - time.now)
            seen.append(light.light())
        self.assertEqual(seen, ["red", "red", "green", "green",
                                "yellow", "yellow", "red", "green"])

    def test_example_2_pause_and_resume(self):
        time = FakeTime()
        light = self.build(time)
        time.advance(4000)
        light.pause()
        self.assertEqual(state(light), ("green", 2000, False))
        time.advance(60000)
        self.assertEqual(state(light), ("green", 2000, False))
        light.start()
        time.advance(1999)
        self.assertEqual(state(light), ("green", 1, True))
        time.advance(1)
        self.assertEqual(state(light), ("yellow", 1000, True))

    def test_example_3_repeated_start(self):
        time = FakeTime()
        light = self.build(time)
        for _ in range(5):
            time.advance(500)
            light.start()
        self.assertEqual(state(light), ("red", 500, True))
        time.advance(500)
        self.assertEqual(state(light), ("green", 3000, True))

    def test_example_4_reset(self):
        time = FakeTime()
        light = self.build(time)
        time.advance(6500)
        light.reset()
        self.assertEqual(state(light), ("red", 3000, False))
        time.advance(9000)
        self.assertEqual(state(light), ("red", 3000, False))
        light.start()
        time.advance(2999)
        self.assertEqual(state(light), ("red", 1, True))

    def test_example_5_other_phases(self):
        time = FakeTime()
        phases = [("red", 20), ("red+yellow", 5), ("green", 30), ("yellow", 5)]
        light = self.build(time, phases=phases)
        seen = []
        for moment in (0, 20, 25, 55, 60):
            time.advance(moment - time.now)
            seen.append(light.light())
        self.assertEqual(seen, ["red", "red+yellow", "green", "yellow", "red"])

    def test_pause_on_a_boundary_keeps_the_new_light(self):
        time = FakeTime()
        light = self.build(time)
        time.advance(3000)
        light.pause()
        self.assertEqual(state(light), ("green", 3000, False))

    def test_pause_twice_and_reset_while_paused(self):
        time = FakeTime()
        light = self.build(time)
        time.advance(100)
        light.pause()
        time.advance(100)
        light.pause()
        self.assertEqual(state(light), ("red", 2900, False))
        light.reset()
        light.reset()
        light.pause()
        self.assertEqual(state(light), ("red", 3000, False))

    def test_clock_that_does_not_begin_at_zero(self):
        time = FakeTime(now=123456)
        light = self.build(time)
        self.assertEqual(state(light), ("red", 3000, True))
        time.advance(3000)
        self.assertEqual(state(light), ("green", 3000, True))

    def test_one_phase_and_a_repeated_name(self):
        time = FakeTime()
        single = self.build(time, phases=[("red", 2)])
        time.advance(5)
        self.assertEqual(state(single), ("red", 1, True))
        time = FakeTime()
        twice = self.build(time, phases=[("red", 2), ("off", 1), ("red", 4)])
        time.advance(3)
        self.assertEqual(state(twice), ("red", 4, True))

    def test_changing_the_input_list_later_has_no_effect(self):
        time = FakeTime()
        phases = [("red", 2), ("green", 2)]
        light = self.build(time, phases=phases)
        phases[1] = ("blue", 9)
        time.advance(2)
        self.assertEqual(state(light), ("green", 2, True))

    def test_pause_around_the_end_of_a_rotation(self):
        for moment, stopped in ((6999, ("yellow", 1, False)), (7000, ("red", 3000, False))):
            with self.subTest(moment=moment):
                time = FakeTime()
                light = self.build(time)
                time.advance(moment)
                light.pause()
                time.advance(12345)
                self.assertEqual(state(light), stopped)
                light.start()
                time.advance(stopped[1])
                after = ("red", 3000, True) if moment == 6999 else ("green", 3000, True)
                self.assertEqual(state(light), after)

    def test_many_pauses_do_not_lose_time(self):
        time = FakeTime()
        light = self.build(time)
        for _ in range(2999):  # one ms of running time, then a stop of 7 ms
            time.advance(1)
            light.pause()
            time.advance(7)
            light.start()
        self.assertEqual(state(light), ("red", 1, True))
        time.advance(1)
        self.assertEqual(state(light), ("green", 3000, True))

    def test_bad_phases(self):
        for phases in ([], [("red", 0)], [("red", -1)], [("red", 1.5)],
                       [("red", True)], [("red", "3")], [("", 5)], [(7, 5)],
                       [("red",)], [("red", 5, 5)], None, 5, [5], [None], [("red", 5), ("green", 0)]):
            with self.subTest(phases=phases), self.assertRaises(ValueError):
                self.build(FakeTime(), phases=phases)

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(400):
            phases = [(f"p{i}", rng.randint(1, 6)) for i in range(rng.randint(1, 5))]
            time = FakeTime(now=rng.randint(0, 50))
            fast, slow = self.build(time, phases=phases), SlowLight(phases)
            for _ in range(40):
                wait = rng.randint(0, 25)
                time.advance(wait)
                slow.step(wait)
                self.assertEqual(state(fast), slow.state())
                action = rng.choice(("start", "start", "pause", "reset", "none"))
                if action != "none":
                    getattr(fast, action)()
                    getattr(slow, action)()
                self.assertEqual(state(fast), slow.state())
            self.assertLessEqual(time.most_pending, 1)


class TestTrafficLight(SharedRules, unittest.TestCase):
    build = staticmethod(build_plain)

    def test_very_long_gap(self):
        time = FakeTime()
        light = self.build(time)
        time.advance(7000 * 10**12 + 3500)
        self.assertEqual(state(light), ("green", 2500, True))

    def test_bad_clock(self):
        for reading in (1.5, None, "0", True):
            with self.subTest(reading=reading), self.assertRaises(ValueError):
                TrafficLight(lambda: reading)
        time = FakeTime(now=10)
        light = self.build(time)
        time.now = 20
        light.light()
        time.now = 19
        with self.assertRaises(ValueError):
            light.light()


class TestTimerTrafficLight(SharedRules, unittest.TestCase):
    build = staticmethod(build_timer)

    def test_draws_once_per_change(self):
        time, drawn = FakeTime(), []
        light = build_timer(time, drawn)
        self.assertEqual(drawn, ["red"])
        time.advance(7000)
        self.assertEqual(drawn, ["red", "green", "yellow", "red"])
        light.pause()
        light.start()
        self.assertEqual(len(drawn), 4)
        light.reset()
        self.assertEqual(drawn[4:], ["red"])

    def test_one_timer_while_running_and_none_while_stopped(self):
        time = FakeTime()
        light = build_timer(time)
        for _ in range(10):
            light.start()
        self.assertEqual(len(time.pending), 1)
        light.pause()
        self.assertEqual(len(time.pending), 0)
        light.start()
        light.reset()
        self.assertEqual(len(time.pending), 0)

    def test_late_timer_does_not_shift_later_changes(self):
        time = FakeTime()
        light = build_timer(time)
        time.now = 3040
        self.assertEqual(state(light), ("red", 0, True))
        time.fire_now()
        self.assertEqual(state(light), ("green", 2960, True))

    def test_very_late_timer_skips_to_the_right_light(self):
        rng = random.Random(31)
        for _ in range(500):
            phases = [(f"p{i}", rng.randint(1, 6)) for i in range(rng.randint(1, 5))]
            time, slow, drawn = FakeTime(), SlowLight(phases), []
            light = build_timer(time, drawn, phases=phases)
            late_at = phases[0][1] + rng.randint(0, 60)
            time.now = late_at
            slow.step(late_at)
            time.fire_now()
            self.assertEqual(state(light), slow.state())
            self.assertEqual(len(drawn), 2)

    def test_early_timer_changes_nothing(self):
        time, drawn = FakeTime(), []
        light = build_timer(time, drawn)
        time.now = 2999
        time.fire_now()
        self.assertEqual(state(light), ("red", 1, True))
        self.assertEqual(drawn, ["red"])
        time.advance(1)
        self.assertEqual(light.light(), "green")

    def test_pause_while_a_change_is_late_keeps_the_shown_light(self):
        time = FakeTime()
        light = build_timer(time)
        time.now = 3040
        light.pause()
        self.assertEqual(state(light), ("red", 0, False))
        time.now = 9000
        light.start()
        time.advance(0)
        self.assertEqual(state(light), ("green", 3000, True))

    def test_draw_may_pause_the_light(self):
        time, holder = FakeTime(), []

        def draw(name):
            if name == "green":
                holder[0].pause()

        holder.append(TimerTrafficLight(time.clock, time.set_timer,
                                        time.clear_timer, draw))
        time.advance(20000)
        self.assertEqual(state(holder[0]), ("green", 3000, False))
        self.assertEqual(len(time.pending), 0)


if __name__ == "__main__":
    unittest.main()
