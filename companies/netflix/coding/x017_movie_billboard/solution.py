"""Billboard title picker without an immediate repeat (x017)."""

from __future__ import annotations

import heapq
import math
import re
from collections import deque
from collections.abc import Iterable

# Only the ten ASCII digits count, so float() never sees "nan", "1_0" or
# digits from another script.
_NUMBER = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")


def _check_title(title_id: object) -> None:
    """Raise ValueError unless title_id is a string with a visible character."""
    if not isinstance(title_id, str) or not title_id.strip():
        raise ValueError("title_id must be a non-blank string")


def _check_score(score: object) -> None:
    """Raise ValueError unless score is a finite int or float (bool is refused)."""
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ValueError("score must be a number")
    if isinstance(score, float) and not math.isfinite(score):
        raise ValueError("score must be finite")


class _TitleHeap:
    """Titles that may be shown, best first, with cheap re-scoring.

    A changed or discarded title leaves its old entry in the heap. The stamp
    tells old entries from the current one, and pop_best skips the old ones.
    """

    def __init__(self) -> None:
        self._entries: list[tuple[float, str, int]] = []  # (-score, title, stamp)
        self._live: dict[str, int] = {}  # title -> stamp of its current entry
        self._next_stamp = 0

    def set(self, title_id: str, score: float) -> None:
        """Add the title, or replace its score."""
        self._next_stamp += 1
        self._live[title_id] = self._next_stamp
        heapq.heappush(self._entries, (-score, title_id, self._next_stamp))
        self._shrink()

    def discard(self, title_id: str) -> None:
        """Drop the title if it is present."""
        if self._live.pop(title_id, None) is not None:
            self._shrink()

    def pop_best(self) -> str | None:
        """Remove and return the best title, or return None when empty."""
        while self._entries:
            _, title_id, stamp = heapq.heappop(self._entries)
            if self._live.get(title_id) == stamp:
                del self._live[title_id]
                return title_id
        return None

    def _shrink(self) -> None:
        """Rebuild once old entries outnumber the current ones."""
        if len(self._entries) > 2 * len(self._live) + 16:
            self._entries = [e for e in self._entries if self._live.get(e[1]) == e[2]]
            heapq.heapify(self._entries)


# ---------------------------------------------------------------------------
# Base problem, plus removal as an extension.
# ---------------------------------------------------------------------------


class BillboardPicker:
    """Chooses the title for one user's billboard.

    Each call to getTopTitle returns the title with the highest current score,
    except that it never returns the title of the previous getTopTitle call
    while another title exists. Among equal scores, the smaller title_id in
    Python string order comes first.
    """

    def __init__(self) -> None:
        """Start with no titles and no previous call."""
        self._scores: dict[str, float] = {}  # the source of truth
        self._last: str | None = None  # title of the previous call
        # Every stored title except _last is in here.
        self._ready = _TitleHeap()

    def upsertTitleScore(self, title_id: str, score: float) -> None:
        """Insert title_id with this score, or replace its old score.

        Raise ValueError when title_id is not a non-blank string, or when score
        is not a finite int or float. A bool is not a valid score. A refused
        call changes nothing.
        """
        _check_title(title_id)
        _check_score(score)
        self._scores[title_id] = score
        if title_id != self._last:
            self._ready.set(title_id, score)

    def getTopTitle(self) -> str:
        """Return the title to show now.

        Raise ValueError when no title is stored.
        """
        chosen = self._ready.pop_best()
        if chosen is None:
            if self._last in self._scores:
                return self._last  # the only title may repeat
            raise ValueError("no titles are stored")
        # The previous title is blocked for this one call only.
        if self._last in self._scores:
            self._ready.set(self._last, self._scores[self._last])
        self._last = chosen
        return chosen

    def removeTitle(self, title_id: str) -> bool:
        """Delete title_id. Return True if it was stored, and False if not.

        Deleting a title does not erase the memory of the previous call. If the
        title is inserted again before the next getTopTitle, it is still the
        previous title. Raise ValueError for a title_id that is not a non-blank
        string.
        """
        _check_title(title_id)
        if title_id not in self._scores:
            return False
        del self._scores[title_id]
        self._ready.discard(title_id)
        return True


# ---------------------------------------------------------------------------
# Variant 1: text commands.
# ---------------------------------------------------------------------------


def run_commands(lines: Iterable[str]) -> list[str]:
    """Run "UPSERT id score" and "GET" lines on a new, empty service.

    Return the title of each GET, in order. Skip blank lines. Raise ValueError
    for any other line, for a score that is not a plain finite decimal number in
    ASCII digits, and for a GET while no title is stored.
    """
    picker = BillboardPicker()
    shown: list[str] = []
    for line in lines:
        words = line.split()
        if not words:
            continue
        if words == ["GET"]:
            shown.append(picker.getTopTitle())
        elif len(words) == 3 and words[0] == "UPSERT" and _NUMBER.fullmatch(words[2]):
            picker.upsertTitleScore(words[1], float(words[2]))
        else:
            raise ValueError(f"bad command: {line!r}")
    return shown


# ---------------------------------------------------------------------------
# Variant 2: a longer gap between two showings of one title.
# ---------------------------------------------------------------------------


class CooldownBillboardPicker:
    """Chooses titles so that none was shown in the last `cooldown` calls.

    getTopTitle returns the highest score among the titles that the last
    `cooldown` calls did not return. When every stored title is blocked, it
    returns the one whose latest showing is the oldest. Among equal scores, the
    smaller title_id comes first. A cooldown of 1 is the base problem, and a
    cooldown of 0 has no blocking at all.
    """

    def __init__(self, cooldown: int) -> None:
        """Raise ValueError unless cooldown is an int of at least 0."""
        if isinstance(cooldown, bool) or not isinstance(cooldown, int) or cooldown < 0:
            raise ValueError("cooldown must be an integer that is at least 0")
        self._cooldown = cooldown
        self._scores: dict[str, float] = {}
        self._ready = _TitleHeap()
        # Blocked titles, the oldest showing first. A title is either ready or
        # blocked, never both.
        self._blocked: deque[str] = deque()
        self._blocked_set: set[str] = set()

    def upsertTitleScore(self, title_id: str, score: float) -> None:
        """Insert title_id with this score, or replace its old score.

        Raise ValueError for the same bad input as BillboardPicker.
        """
        _check_title(title_id)
        _check_score(score)
        self._scores[title_id] = score
        if title_id not in self._blocked_set:
            self._ready.set(title_id, score)

    def getTopTitle(self) -> str:
        """Return the title to show now. Raise ValueError when none is stored."""
        chosen = self._ready.pop_best()
        if chosen is None:
            if not self._blocked:
                raise ValueError("no titles are stored")
            chosen = self._blocked.popleft()
        self._blocked.append(chosen)
        self._blocked_set.add(chosen)
        if len(self._blocked) > self._cooldown:
            freed = self._blocked.popleft()
            self._blocked_set.remove(freed)
            self._ready.set(freed, self._scores[freed])
        return chosen


# ---------------------------------------------------------------------------
# Variant 3: every title gets a turn before any title comes back.
# ---------------------------------------------------------------------------


class RoundBillboardPicker:
    """Chooses titles in rounds, so that low scores are shown too.

    Within a round, getTopTitle returns the highest score among the titles not
    yet shown in that round. When every stored title has been shown, the next
    call starts a new round. The first title of a new round differs from the
    previous title when another title exists. A title inserted during a round
    joins that round. A new score does not give a title a second turn. Among
    equal scores, the smaller title_id comes first.
    """

    def __init__(self) -> None:
        """Start with no titles, before the first round."""
        self._scores: dict[str, float] = {}
        self._waiting = _TitleHeap()  # not shown yet in this round
        self._shown: list[str] = []  # shown in this round, in order
        self._shown_set: set[str] = set()

    def upsertTitleScore(self, title_id: str, score: float) -> None:
        """Insert title_id with this score, or replace its old score.

        Raise ValueError for the same bad input as BillboardPicker.
        """
        _check_title(title_id)
        _check_score(score)
        self._scores[title_id] = score
        if title_id not in self._shown_set:
            self._waiting.set(title_id, score)

    def getTopTitle(self) -> str:
        """Return the title to show now. Raise ValueError when none is stored."""
        chosen = self._waiting.pop_best()
        if chosen is None:
            if not self._shown:
                raise ValueError("no titles are stored")
            chosen = self._start_round()
        self._shown.append(chosen)
        self._shown_set.add(chosen)
        return chosen

    def _start_round(self) -> str:
        """Make every title wait again, and take out the first one to show."""
        previous = self._shown.pop()
        for title_id in self._shown:
            self._waiting.set(title_id, self._scores[title_id])
        self._shown.clear()
        self._shown_set.clear()
        chosen = self._waiting.pop_best()
        if chosen is None:
            return previous  # the only title may repeat
        self._waiting.set(previous, self._scores[previous])
        return chosen


# ---------------------------------------------------------------------------
# Variant 4: many more reads than writes.
# ---------------------------------------------------------------------------


class ReadHeavyBillboardPicker:
    """Follows the same rules as BillboardPicker, for a load that is mostly reads.

    The results are identical to those of BillboardPicker for the same calls.
    """

    def __init__(self) -> None:
        """Start with no titles and no previous call."""
        # A binary heap with exactly one (-score, title) entry per title.
        self._entries: list[tuple[float, str]] = []
        self._slot: dict[str, int] = {}  # title -> its index in _entries
        self._last: str | None = None

    def upsertTitleScore(self, title_id: str, score: float) -> None:
        """Insert title_id with this score, or replace its old score.

        Raise ValueError for the same bad input as BillboardPicker.
        """
        _check_title(title_id)
        _check_score(score)
        entry = (-score, title_id)
        if title_id in self._slot:
            slot = self._slot[title_id]
        else:
            slot = len(self._entries)
            self._entries.append(entry)
        # At most one of the two moves does anything.
        self._move_down(self._move_up(slot, entry), entry)

    def getTopTitle(self) -> str:
        """Return the title to show now. Raise ValueError when none is stored."""
        if not self._entries:
            raise ValueError("no titles are stored")
        best = self._entries[0]
        if best[1] == self._last and len(self._entries) > 1:
            # The runner-up is a child of the root, so slots 1 and 2 suffice.
            best = min(self._entries[1:3])
        self._last = best[1]
        return best[1]

    def _place(self, slot: int, entry: tuple[float, str]) -> None:
        self._entries[slot] = entry
        self._slot[entry[1]] = slot

    def _move_up(self, slot: int, entry: tuple[float, str]) -> int:
        """Shift worse parents down, place the entry, and return its slot."""
        while slot > 0:
            parent = (slot - 1) // 2
            if self._entries[parent] <= entry:
                break
            self._place(slot, self._entries[parent])
            slot = parent
        self._place(slot, entry)
        return slot

    def _move_down(self, slot: int, entry: tuple[float, str]) -> None:
        """Shift better children up, and place the entry."""
        size = len(self._entries)
        while True:
            child = 2 * slot + 1
            if child >= size:
                break
            if child + 1 < size and self._entries[child + 1] < self._entries[child]:
                child += 1
            if entry <= self._entries[child]:
                break
            self._place(slot, self._entries[child])
            slot = child
        self._place(slot, entry)
