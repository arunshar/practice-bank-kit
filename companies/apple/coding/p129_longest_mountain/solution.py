"""p129: longest contiguous piece that strictly rises and then strictly falls."""
from __future__ import annotations

from typing import Iterator, Optional


def _widest_mountains(arr: list[int]) -> Iterator[tuple[int, int]]:
    """Yield (start, end), from left to right, for each mountain that cannot grow."""
    last = len(arr) - 1
    start = 0
    while start < last:
        end = start
        while end < last and arr[end] < arr[end + 1]:
            end += 1
        peak = end
        while end < last and arr[end] > arr[end + 1]:
            end += 1
        if start < peak < end:
            yield start, end
        # The foot of this mountain can be the start of the next one.
        # If nothing moved, arr[start] equals its neighbor, so step over it.
        start = end if end > start else start + 1


def longest_mountain(arr: list[int]) -> int:
    """Return the length of the longest contiguous mountain, or 0 if there is none."""
    return max((end - start + 1 for start, end in _widest_mountains(arr)), default=0)


def longest_mountain_span(arr: list[int]) -> Optional[tuple[int, int]]:
    """Return (start, end) of the leftmost longest mountain, or None if there is none."""
    best: Optional[tuple[int, int]] = None
    for start, end in _widest_mountains(arr):
        # A strict comparison keeps the earlier mountain on a tie.
        if best is None or end - start > best[1] - best[0]:
            best = (start, end)
    return best


class MountainStream:
    """Receive numbers one at a time and report the longest mountain so far."""

    def __init__(self) -> None:
        self._last: Optional[int] = None
        self._rise = 0  # steps up in the piece that ends at the last number
        self._fall = 0  # steps down after that rise
        self._best = 0

    def add(self, value: int) -> int:
        """Return the length of the longest mountain once value has been added."""
        last, self._last = self._last, value
        if last is None or value == last:
            self._rise = self._fall = 0
        elif value > last:
            if self._fall:
                self._rise = self._fall = 0  # the last number was a valley
            self._rise += 1
        elif self._rise:  # a step down counts only after a rise
            self._fall += 1
            self._best = max(self._best, self._rise + self._fall + 1)
        return self._best


def count_mountains(arr: list[int]) -> int:
    """Return how many contiguous pieces of arr are mountains."""
    total = rise = 0
    falling = False
    for left, right in zip(arr, arr[1:]):
        if right > left:
            rise = 1 if falling else rise + 1
            falling = False
        elif right < left:
            # Each item of the rise below the peak starts one mountain that ends here.
            total += rise
            falling = True
        else:
            rise = 0
            falling = False
    return total


def longest_flat_top_mountain(arr: list[int]) -> int:
    """Return the length of the longest mountain whose peak may be a run of equal items."""
    last = len(arr) - 1
    best = start = 0
    while start < last:
        end = start
        while end < last and arr[end] < arr[end + 1]:
            end += 1
        top_start = end
        while end < last and arr[end] == arr[end + 1]:
            end += 1
        top_end = end
        while end < last and arr[end] > arr[end + 1]:
            end += 1
        if start < top_start and top_end < end:
            best = max(best, end - start + 1)
        # One of the three loops moved, because start < last. The last item reached
        # is the earliest possible start of another mountain.
        start = end
    return best
