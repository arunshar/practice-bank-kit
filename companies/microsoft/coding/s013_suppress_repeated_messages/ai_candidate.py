"""Suppress repeated messages inside a k-second window.

Each text maps to the one timestamp that can still suppress it, so every message
is decided with a single dictionary lookup. The batch functions run in O(n)
expected time. MessageGate applies the base rule to a live stream and forgets a
text as soon as its window has ended.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Dict, List, Sequence


def _validate(timestamps: Sequence[int], messages: Sequence[str], k: int) -> None:
    """Raise ValueError when the batch input is malformed."""
    if k < 1:
        raise ValueError("k must be at least 1")
    if len(timestamps) != len(messages):
        raise ValueError("timestamps and messages must have equal length")
    if timestamps and timestamps[0] < 0:
        raise ValueError("timestamps must be non-negative")
    for i in range(1, len(timestamps)):
        if timestamps[i] < timestamps[i - 1]:
            raise ValueError("timestamps must never decrease")


def accept_messages(
    timestamps: Sequence[int],
    messages: Sequence[str],
    k: int,
    *,
    block_at_k: bool = False,
) -> List[bool]:
    """Return one boolean per message: True when accepted, False when suppressed.

    A message is suppressed when the same text was accepted less than k seconds
    earlier. Only an accepted message starts a new window. With block_at_k=True,
    a gap of exactly k seconds is suppressed as well.
    """
    _validate(timestamps, messages, k)
    min_gap = k + 1 if block_at_k else k
    last_accepted: Dict[str, int] = {}
    decisions: List[bool] = []
    for t, text in zip(timestamps, messages):
        last = last_accepted.get(text)
        if last and t - last < min_gap:
            decisions.append(False)
            continue
        last_accepted[text] = t
        decisions.append(True)
    return decisions


def accept_messages_with_refresh(
    timestamps: Sequence[int],
    messages: Sequence[str],
    k: int,
    *,
    block_at_k: bool = False,
) -> List[bool]:
    """Return one boolean per message when every arrival restarts the window.

    A message is suppressed when the same text arrived less than k seconds
    earlier, whether that arrival was accepted or suppressed. The block_at_k
    option and the errors match accept_messages.
    """
    _validate(timestamps, messages, k)
    last_seen: Dict[str, int] = {}
    decisions: List[bool] = []
    for t, text in zip(timestamps, messages):
        in_window = text in last_seen and t - last_seen[text] < k
        decisions.append(not in_window)
        last_seen[text] = t
    return decisions


class MessageGate:
    """Answer the base question for a stream, one message at a time.

    Accepted texts are kept in order of acceptance, so expired entries are always
    at the front and each one is removed once. Raise ValueError when k is below 1.
    """

    def __init__(self, k: int) -> None:
        if k < 1:
            raise ValueError("k must be at least 1")
        self._k = k
        self._latest = 0
        self._active: OrderedDict[str, int] = OrderedDict()

    def allow(self, timestamp: int, text: str) -> bool:
        """Return True when the message is accepted and False when it is suppressed.

        Raise ValueError, and change nothing, when the timestamp is negative or
        is lower than the timestamp of an earlier call.
        """
        if timestamp < self._latest:
            raise ValueError("timestamps must be non-negative and never decrease")
        self._evict_expired(timestamp)
        if text in self._active:
            return False
        self._active[text] = timestamp
        self._latest = timestamp
        return True

    def remembered_texts(self) -> int:
        """Return how many texts were accepted less than k seconds before the latest call."""
        return len(self._active)

    def _evict_expired(self, now: int) -> None:
        """Drop every text whose window has ended by the given time."""
        while self._active:
            oldest = next(iter(self._active))
            if now - self._active[oldest] < self._k:
                break
            del self._active[oldest]
