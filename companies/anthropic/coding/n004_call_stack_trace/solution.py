"""Call stacks from a trace, and start and end events from sampled stacks."""

import math
from collections.abc import Iterable, Iterator, Sequence
from typing import NamedTuple

Stack = tuple[str, ...]

_ASCII_DIGITS = "0123456789"


class Sample(NamedTuple):
    """One observation of the program: a timestamp and the frames from outermost to innermost."""

    ts: float
    stack: Sequence[str]


class Event(NamedTuple):
    """One change: kind is "start" or "end"."""

    kind: str
    ts: float
    name: str


class CollapsedRun(NamedTuple):
    """Identical neighboring samples written as one entry."""

    stack: Stack
    first_ts: float
    last_ts: float
    count: int


# ---------------------------------------------------------------- validation


def _check_stack(stack: Sequence[str]) -> Stack:
    """Return the stack as a tuple, or raise ValueError."""
    # A bare string is a sequence too, and it would be read as one frame per character.
    if not isinstance(stack, (list, tuple)):
        raise ValueError("a stack must be a list or a tuple of names")
    for name in stack:
        if not isinstance(name, str) or not name:
            raise ValueError(f"a frame name must be a non-empty string, got {name!r}")
    return tuple(stack)


def _check_positive_int(value: int, label: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be an integer of at least 1")


def _is_real_number(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return isinstance(value, int) or math.isfinite(value)


def _checked_samples(samples: Iterable[Sample]) -> Iterator[tuple[float, Stack]]:
    """Yield (ts, stack) one sample at a time and check the order of the timestamps."""
    last_ts: float | None = None
    for ts, raw_stack in samples:
        if not _is_real_number(ts):
            raise ValueError(f"bad timestamp {ts!r}")
        if last_ts is not None and ts <= last_ts:
            raise ValueError("sample timestamps must strictly increase")
        last_ts = ts
        yield ts, _check_stack(raw_stack)


# ---------------------------------------------------------------- warm-up


class Tracer:
    """Record what a program does as "enter X" and "exit X" lines."""

    def __init__(self) -> None:
        self.lines: list[str] = []
        self._open: list[str] = []

    def enter(self, name: str) -> None:
        """Record that a call of name begins."""
        self._open.append(name)
        self.lines.append(f"enter {name}")

    def exit(self) -> None:
        """Record that the latest open call ends. Raise ValueError when nothing is open."""
        if not self._open:
            raise ValueError("exit without an open call")
        name = self._open.pop()
        # The buggy version appended this line only while other calls were open.
        self.lines.append(f"exit {name}")


# ---------------------------------------------------------------- base problem


def _parse_line(line: str) -> tuple[bool, str]:
    """Split "enter X" or "exit X" into (is it an enter, name)."""
    if not isinstance(line, str):
        raise ValueError("a trace line must be a string")
    # Split once, because a name such as "operator new" may contain a space.
    kind, space, name = line.partition(" ")
    if kind not in ("enter", "exit") or not space or not name or name != name.strip():
        raise ValueError(f"expected 'enter X' or 'exit X', got {line!r}")
    return kind == "enter", name


def _apply(stack: list[str], is_enter: bool, name: str) -> None:
    """Push or pop one frame, and check that an exit closes the latest open call."""
    if is_enter:
        stack.append(name)
    elif not stack:
        raise ValueError(f"exit of {name!r} with no open call")
    elif stack[-1] != name:
        raise ValueError(f"exit of {name!r} while {stack[-1]!r} is the latest open call")
    else:
        stack.pop()


def stacks_after_events(lines: Iterable[str]) -> list[Stack]:
    """Return one tuple of open calls, outermost first, for each trace line."""
    stack: list[str] = []
    result: list[Stack] = []
    for line in lines:
        _apply(stack, *_parse_line(line))
        result.append(tuple(stack))
    return result


def merge_stacks(stacks: Iterable[Sequence[str]]) -> list[tuple[Stack, int]]:
    """Return (stack, count) entries in which no two neighbors hold the same stack."""
    merged: list[tuple[Stack, int]] = []
    for raw_stack in stacks:
        stack = _check_stack(raw_stack)
        if merged and merged[-1][0] == stack:
            merged[-1] = (stack, merged[-1][1] + 1)
        else:
            merged.append((stack, 1))
    return merged


def compressed_trace(lines: Iterable[str]) -> list[tuple[Stack, int]]:
    """Return the open calls after each line, with equal neighbors merged and counted."""
    return merge_stacks(stacks_after_events(lines))


# ---------------------------------------------------------------- timed log


def _parse_timed(line: str) -> tuple[str, bool, int]:
    """Split "id:start|end:ts" into (id, is it a start, timestamp)."""
    if not isinstance(line, str):
        raise ValueError("a log line must be a string")
    # Split from the right, because an id such as "net::send" may contain colons.
    parts = line.rsplit(":", 2)
    if len(parts) != 3:
        raise ValueError(f"expected id:event:timestamp, got {line!r}")
    name, event, stamp = parts
    if not name or event not in ("start", "end"):
        raise ValueError(f"bad id or event in {line!r}")
    # str.isdigit would also accept digits from other alphabets.
    if not stamp or any(char not in _ASCII_DIGITS for char in stamp):
        raise ValueError(f"bad timestamp in {line!r}")
    return name, event == "start", int(stamp)


def _timed_gaps(logs: Iterable[str]) -> Iterator[tuple[int, list[str]]]:
    """Yield (gap, open calls during that gap), and one gap of 0 after the last line.

    The yielded list is the live working stack, so the caller must not keep it.
    """
    stack: list[str] = []
    last: int | None = None
    for line in logs:
        name, is_start, stamp = _parse_timed(line)
        if last is not None:
            if stamp < last:
                raise ValueError(f"time moves backward at {line!r}")
            yield stamp - last, stack  # The state before this line held for the gap.
        _apply(stack, is_start, name)
        last = stamp
    yield 0, stack  # Calls that are still open get no time after the last line.


def stack_durations(logs: Iterable[str]) -> list[tuple[Stack, int]]:
    """Return (stack, duration) entries in log sequence, with equal neighbors merged."""
    merged: list[tuple[Stack, int]] = []
    for gap, open_calls in _timed_gaps(logs):
        if gap == 0:
            continue  # A state that lasted no time gets no entry.
        stack = tuple(open_calls)
        if merged and merged[-1][0] == stack:
            merged[-1] = (stack, merged[-1][1] + gap)
        else:
            merged.append((stack, gap))
    return merged


def exclusive_times(logs: Iterable[str]) -> dict[str, int]:
    """Return, for each id in the log, how long it was the innermost open call."""
    totals: dict[str, int] = {}
    for gap, open_calls in _timed_gaps(logs):
        if open_calls:
            totals[open_calls[-1]] = totals.get(open_calls[-1], 0) + gap
    return totals


# ---------------------------------------------------------------- samples to events


def _common_prefix(old: Sequence[str], new: Sequence[str]) -> int:
    """Return how many frames match, position by position, from the outermost one."""
    length = 0
    for left, right in zip(old, new):
        if left != right:
            break
        length += 1
    return length


def stream_events(samples: Iterable[Sample]) -> Iterator[Event]:
    """Yield the events of samples_to_events while the samples are still arriving."""
    previous: Stack = ()
    for ts, stack in _checked_samples(samples):
        kept = _common_prefix(previous, stack)
        for depth in range(len(previous) - 1, kept - 1, -1):
            yield Event("end", ts, previous[depth])
        for depth in range(kept, len(stack)):
            yield Event("start", ts, stack[depth])
        previous = stack


def samples_to_events(samples: Iterable[Sample]) -> list[Event]:
    """Return the start and end events that explain the samples."""
    return list(stream_events(samples))


def stream_debounced_events(
    samples: Iterable[Sample], n: int, stamp: str = "first"
) -> Iterator[Event]:
    """Yield the events of samples_to_debounced_events while samples are still arriving."""
    # This outer function checks its arguments at once. A generator would wait.
    _check_positive_int(n, "n")
    if stamp not in ("first", "nth"):
        raise ValueError('stamp must be "first" or "nth"')
    return _debounce(samples, n, stamp == "first")


def _debounce(samples: Iterable[Sample], n: int, use_first: bool) -> Iterator[Event]:
    frames: list[str] = []
    # For each depth, the index and the time of the sample that opened the frame.
    born: list[tuple[int, float]] = []
    # Streaks never get longer with depth, so the reported frames are frames[:reported].
    reported = 0
    for index, (ts, stack) in enumerate(_checked_samples(samples)):
        kept = _common_prefix(frames, stack)
        while reported > kept:
            reported -= 1
            yield Event("end", ts, frames[reported])
        del frames[kept:], born[kept:]
        for name in stack[kept:]:
            frames.append(name)
            born.append((index, ts))
        while reported < len(frames) and index - born[reported][0] + 1 >= n:
            start = born[reported][1] if use_first else ts
            yield Event("start", start, frames[reported])
            reported += 1


def samples_to_debounced_events(
    samples: Iterable[Sample], n: int, stamp: str = "first"
) -> list[Event]:
    """Return the events of the frames that last for at least n samples in a row."""
    return list(stream_debounced_events(samples, n, stamp))


def events_in_window(window: Iterable[Sample]) -> tuple[Stack, list[Event]]:
    """Return (frames whose start is unknown, events seen after the first sample)."""
    items = [Sample(ts, stack) for ts, stack in _checked_samples(window)]
    if not items:
        return (), []
    left_edge = tuple(items[0].stack)
    # The events of the first sample only say "already open", so they are cut off.
    return left_edge, samples_to_events(items)[len(left_edge):]


# ---------------------------------------------------------------- comparing from the leaf


def _common_suffix(left: Stack, right: Stack) -> int:
    """Count equal frames from the leaf. The cost is bounded by the shorter stack."""
    length = 0
    for left_name, right_name in zip(reversed(left), reversed(right)):
        if left_name != right_name:
            break
        length += 1
    return length


def matching_leaf_frames(old: Sequence[str], new: Sequence[str]) -> int:
    """Return how many frames match, one by one, from the innermost frame outward."""
    return _common_suffix(_check_stack(old), _check_stack(new))


def merge_by_leaf(stacks: Iterable[Sequence[str]], k: int) -> list[tuple[Stack, int]]:
    """Return (last k frames, count) entries in which no two neighbors are equal."""
    _check_positive_int(k, "k")
    return merge_stacks(_check_stack(stack)[-k:] for stack in stacks)


def merge_visible_frames(visible: Iterable[Sequence[str]]) -> list[tuple[Stack, int]]:
    """Return the fewest (longest visible part, count) groups of neighbors that may be one stack."""
    groups: list[tuple[Stack, int]] = []
    for raw_stack in visible:
        stack = _check_stack(raw_stack)
        if groups:
            longest, count = groups[-1]
            shorter = min(len(longest), len(stack))
            # An empty capture means that nothing ran, so it fits only another one.
            both_or_neither_empty = bool(longest) == bool(stack)
            if both_or_neither_empty and _common_suffix(longest, stack) == shorter:
                # Keep the longest part, because it holds every constraint of the group.
                best = stack if len(stack) > len(longest) else longest
                groups[-1] = (best, count + 1)
                continue
        groups.append((stack, 1))
    return groups


def collapse_samples(
    samples: Iterable[Sample], max_count: int, max_elapsed: float
) -> list[CollapsedRun]:
    """Return runs of equal neighbors, each limited in its count and in its elapsed length."""
    _check_positive_int(max_count, "max_count")
    if not _is_real_number(max_elapsed) or max_elapsed < 0:
        raise ValueError("max_elapsed must be a finite number of at least 0")
    runs: list[CollapsedRun] = []
    for ts, stack in _checked_samples(samples):
        if runs:
            run = runs[-1]
            if (
                run.stack == stack
                and run.count < max_count
                and ts - run.first_ts <= max_elapsed
            ):
                runs[-1] = run._replace(last_ts=ts, count=run.count + 1)
                continue
        runs.append(CollapsedRun(stack, ts, ts, 1))
    return runs
