"""s013: suppress repeated messages inside a k-second window.

accept_messages: the base question, where only an accepted message starts a window.
accept_messages_with_refresh: the variant where every arrival restarts the window.
MessageGate: the same base rule, answered one message at a time.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Dict, List, Sequence


def _check_batch(timestamps: Sequence[int], messages: Sequence[str], k: int) -> None:
    """Raise ValueError when the batch input breaks the stated rules."""
    if k < 1:
        raise ValueError("k must be at least 1")
    if len(timestamps) != len(messages):
        raise ValueError("timestamps and messages must have equal length")
    previous = 0  # Starting at 0 also rejects a negative first timestamp.
    for t in timestamps:
        if t < previous:
            raise ValueError("timestamps must be non-negative and never decrease")
        previous = t


def accept_messages(
    timestamps: Sequence[int],
    messages: Sequence[str],
    k: int,
    *,
    block_at_k: bool = False,
) -> List[bool]:
    """Return one boolean per message: True when accepted, False when suppressed.

    A message is suppressed when the same text was accepted less than k seconds
    earlier. A suppressed message does not start a new window. With
    block_at_k=True, a gap of exactly k seconds is suppressed as well.
    Raise ValueError for lists of different lengths, a negative or decreasing
    timestamp, or k below 1.
    """
    _check_batch(timestamps, messages, k)
    # With integer times, "gap <= k" is the same test as "gap < k + 1".
    needed_gap = k + 1 if block_at_k else k
    last_accepted: Dict[str, int] = {}
    decisions: List[bool] = []
    for t, text in zip(timestamps, messages):
        last = last_accepted.get(text)
        accepted = last is None or t - last >= needed_gap
        if accepted:
            last_accepted[text] = t  # Only an acceptance changes the state.
        decisions.append(accepted)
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
    earlier, whether that earlier message was accepted or suppressed. The
    block_at_k option and the errors match accept_messages.
    """
    _check_batch(timestamps, messages, k)
    needed_gap = k + 1 if block_at_k else k
    last_seen: Dict[str, int] = {}
    decisions: List[bool] = []
    for t, text in zip(timestamps, messages):
        last = last_seen.get(text)
        decisions.append(last is None or t - last >= needed_gap)
        last_seen[text] = t  # Every arrival changes the state.
    return decisions


class MessageGate:
    """Answer the base question for a stream, one message at a time.

    A text is suppressed when it was accepted less than k seconds earlier.
    Raise ValueError when k is below 1.
    """

    def __init__(self, k: int) -> None:
        if k < 1:
            raise ValueError("k must be at least 1")
        self._k = k
        self._now = 0
        # Text to last accepted time. An entry is added only at the current time,
        # and never while the same text is present, so entries stay ordered from
        # the oldest acceptance to the newest.
        self._active: OrderedDict[str, int] = OrderedDict()

    def allow(self, timestamp: int, text: str) -> bool:
        """Return True when the message is accepted and False when it is suppressed.

        Raise ValueError, and change nothing, when the timestamp is negative or
        is lower than the timestamp of an earlier call.
        """
        if timestamp < self._now:
            raise ValueError("timestamps must be non-negative and never decrease")
        self._now = timestamp
        # Drop every text whose window has ended. It cannot suppress anything now.
        while self._active:
            oldest = next(iter(self._active))
            if timestamp - self._active[oldest] < self._k:
                break
            del self._active[oldest]
        if text in self._active:
            return False
        self._active[text] = timestamp
        return True

    def remembered_texts(self) -> int:
        """Return how many texts were accepted less than k seconds before the latest call.

        The text accepted by the latest call counts. Return 0 before any call.
        """
        return len(self._active)
