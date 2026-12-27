"""Direct last-seen and stored-timestamp checks for the loggers."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def oracle_robot(events, window, block_boundary):
    last = {}
    out = []
    prev = None
    for time, message in events:
        if prev is not None and time < prev:
            raise ValueError("unordered")
        prev = time
        shown = last.get(message)
        if shown is not None:
            gap = time - shown
            hidden = gap <= window if block_boundary else gap < window
            if hidden:
                out.append(False)
                continue
        last[message] = time
        out.append(True)
    return out


def oracle_ooo(events, window):
    stored = {}
    out = []
    for time, message in events:
        times = stored.setdefault(message, [])
        blocked = any(time - window <= s <= time for s in times)
        out.append(not blocked)
        if not blocked:
            times.append(time)
    return out


class LoggerDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        messages = ["a", "b", "a"]
        while checked < 500:
            n = rng.randint(0, 8)
            t = 0
            events = []
            for _ in range(n):
                t += rng.randint(0, 4)
                events.append((t, rng.choice(messages)))
            window = rng.choice((0, 1, 2, 10))
            for block in (False, True):
                got = solution.filter_stream(events, window, block)
                want = oracle_robot(events, window, block)
                if got != want:
                    self.fail(f"robot seed {SEED} {(events, window, block)}")
            ooo = []
            for _ in range(n):
                ooo.append((rng.randint(0, 12), rng.choice(messages)))
            logger = solution.OutOfOrderLogger(window)
            got = [logger.should_print_message(t, m) for t, m in ooo]
            if got != oracle_ooo(ooo, window):
                self.fail(f"ooo seed {SEED} {(ooo, window)}")
            checked += 3


if __name__ == "__main__":
    unittest.main()
