"""Models of a traffic light that changes by itself and has Start, Pause and Reset."""
from __future__ import annotations

from bisect import bisect_right
from collections.abc import Callable, Sequence
from itertools import accumulate
from typing import Any

Phase = tuple[str, int]  # (name of the light, how long it stays on in milliseconds)

DEFAULT_PHASES: tuple[Phase, ...] = (("red", 3000), ("green", 3000), ("yellow", 1000))


def _checked_phases(phases: Sequence[Phase]) -> tuple[Phase, ...]:
    """Return the phases as a tuple, or raise ValueError when one is not usable."""
    try:
        checked = tuple(tuple(phase) for phase in phases)
    except TypeError:
        raise ValueError(f"phases is a list of (name, duration) pairs: {phases!r}") from None
    if not checked:
        raise ValueError("at least one phase is required")
    for phase in checked:
        if len(phase) != 2:
            raise ValueError(f"a phase is a (name, duration) pair: {phase!r}")
        name, duration = phase
        if not isinstance(name, str) or not name:
            raise ValueError(f"a light needs a name: {name!r}")
        # type() is used because bool is a subclass of int.
        if type(duration) is not int or duration <= 0:
            raise ValueError(f"a duration is a positive whole number of ms: {duration!r}")
    return checked


class TrafficLight:
    """A light that reads the time from clock() and starts running when it is built.

    clock takes no arguments and returns whole milliseconds that never decrease.
    phases lists (name, duration in ms) in the order of rotation.
    Raise ValueError for unusable phases, and for a clock value that is not a
    whole number or is lower than an earlier one.
    """

    def __init__(self, clock: Callable[[], int],
                 phases: Sequence[Phase] = DEFAULT_PHASES) -> None:
        self._phases = _checked_phases(phases)
        # For the defaults the phase ends are [3000, 6000, 7000].
        self._ends = list(accumulate(duration for _, duration in self._phases))
        self._clock = clock
        self._last_reading: int | None = None
        self._position = 0      # ms into the rotation at the moment _since
        self._since = 0
        self._running = False
        self.start()

    def _now(self) -> int:
        now = self._clock()
        if type(now) is not int:
            raise ValueError(f"the clock must return whole milliseconds: {now!r}")
        if self._last_reading is not None and now < self._last_reading:
            raise ValueError("the clock moved backwards")
        self._last_reading = now
        return now

    def _current_position(self) -> int:
        if not self._running:
            return self._position
        return (self._position + self._now() - self._since) % self._ends[-1]

    def light(self) -> str:
        """Return the name of the one light that is on now."""
        # bisect_right gives an exact boundary to the phase that begins there.
        return self._phases[bisect_right(self._ends, self._current_position())][0]

    def remaining(self) -> int:
        """Return how many ms of running time the current light still has."""
        position = self._current_position()
        return self._ends[bisect_right(self._ends, position)] - position

    def is_running(self) -> bool:
        """Return True while the light is rotating, and False after pause or reset."""
        return self._running

    def start(self) -> None:
        """Start or resume the rotation. Do nothing when it is already running."""
        if self._running:
            return
        self._since = self._now()
        self._running = True

    def pause(self) -> None:
        """Stop, and keep the current light and its unfinished time."""
        self._position = self._current_position()
        self._running = False

    def reset(self) -> None:
        """Stop, and go back to the first light with its full duration."""
        self._position = 0
        self._running = False


class TimerTrafficLight:
    """Variant 1: a light that wakes up through timers and draws each change.

    clock() returns the time in ms. set_timer(callback, delay_ms) returns a handle
    and calls callback() once, at or after the delay. clear_timer(handle) cancels it.
    draw(name) is called with the light to show: once when the object is built, once
    for each change of phase that a timer makes, and once for each reset.
    Raise ValueError for unusable phases.
    """

    def __init__(self, clock: Callable[[], int],
                 set_timer: Callable[[Callable[[], None], int], Any],
                 clear_timer: Callable[[Any], None],
                 draw: Callable[[str], None],
                 phases: Sequence[Phase] = DEFAULT_PHASES) -> None:
        self._phases = _checked_phases(phases)
        self._cycle = sum(duration for _, duration in self._phases)
        self._clock = clock
        self._set_timer = set_timer
        self._clear_timer = clear_timer
        self._draw = draw
        self._index = 0
        self._left = self._phases[0][1]  # valid while stopped
        self._deadline = 0               # valid while running
        self._handle: Any = None         # the only pending timer, or None
        self._running = False
        self._draw(self.light())
        self.start()

    def light(self) -> str:
        """Return the name of the light that is shown."""
        return self._phases[self._index][0]

    def remaining(self) -> int:
        """Return how many ms the shown light still has, or 0 when its change is late."""
        if not self._running:
            return self._left
        return max(0, self._deadline - self._clock())

    def is_running(self) -> bool:
        """Return True while the light is rotating, and False after pause or reset."""
        return self._running

    def start(self) -> None:
        """Start or resume the rotation. Do nothing when it is already running."""
        if self._running:
            return
        self._running = True
        self._deadline = self._clock() + self._left
        self._arm(self._left)

    def pause(self) -> None:
        """Stop, and keep the shown light and its unfinished time."""
        if not self._running:
            return
        self._left = self.remaining()
        self._running = False
        self._disarm()

    def reset(self) -> None:
        """Stop, and show the first light with its full duration."""
        self._running = False
        self._disarm()
        self._index = 0
        self._left = self._phases[0][1]
        self._draw(self.light())

    def _arm(self, delay: int) -> None:
        self._disarm()
        self._handle = self._set_timer(self._on_timer, delay)

    def _disarm(self) -> None:
        if self._handle is not None:
            self._clear_timer(self._handle)
            self._handle = None

    def _on_timer(self) -> None:
        self._handle = None
        now = self._clock()
        if now < self._deadline:         # the timer came early, so wait for the rest
            self._arm(self._deadline - now)
            return
        # Whole missed rotations change nothing, so at most one rotation is walked.
        late = (now - self._deadline) % self._cycle
        self._index = (self._index + 1) % len(self._phases)
        while late >= self._phases[self._index][1]:
            late -= self._phases[self._index][1]
            self._index = (self._index + 1) % len(self._phases)
        left = self._phases[self._index][1] - late
        self._deadline = now + left
        self._arm(left)                  # arm first, so draw() may call pause() safely
        self._draw(self.light())
