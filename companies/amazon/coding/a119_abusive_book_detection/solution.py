"""a119: find audiobooks whose listeners jump to the end."""

import threading
from collections.abc import Iterable

# (user, book, position_sec, duration_sec)
Event = tuple[str, str, int, int]

START_PERCENT = 10  # the mark near the start of a book
END_PERCENT = 95  # a position at or above this share is in the last 5%
SKIPPER_PERCENT = 20  # a book is abusive above this share
_STRIPES = 16


def abusive_books(
    events: Iterable[Event],
    *,
    start_percent: int = START_PERCENT,
    last_percent: int = 100 - END_PERCENT,
    limit_percent: int = SKIPPER_PERCENT,
    dedupe: bool = False,
) -> list[str]:
    """Return the abusive books in ascending order, for time-ordered events.

    An event is abusive when its position is in the last last_percent of the
    book and the same user had no earlier event on that book at or past the
    start_percent mark. A book is abusive when more than limit_percent of its
    events are abusive. With dedupe, an event that repeats the user, book and
    position of an earlier one is ignored. Raise ValueError on invalid input.
    """
    monitor = EventMonitor(
        start_percent=start_percent,
        last_percent=last_percent,
        limit_percent=limit_percent,
        dedupe=dedupe,
    )
    for event in events:
        monitor.add(*event)
    return monitor.abusive_books()


class EventMonitor:
    """Accept events one at a time and report the abusive books so far.

    The rule and the settings are the same as in abusive_books. All methods
    are safe to call from several threads.
    """

    def __init__(
        self,
        *,
        start_percent: int = START_PERCENT,
        last_percent: int = 100 - END_PERCENT,
        limit_percent: int = SKIPPER_PERCENT,
        dedupe: bool = False,
    ) -> None:
        """Start with no events.

        Raise ValueError unless each percentage is an int from 0 to 100.
        """
        _check_percent(start_percent, "start_percent")
        _check_percent(last_percent, "last_percent")
        _check_percent(limit_percent, "limit_percent")
        self._start = start_percent
        self._end = 100 - last_percent
        self._limit = limit_percent
        self._dedupe = dedupe
        # A book always maps to the same stripe, so one lock guards all of its
        # state. Books in different stripes do not wait for each other.
        self._stripes: list[tuple[threading.Lock, dict[str, _Book]]] = [
            (threading.Lock(), {}) for _ in range(_STRIPES)
        ]

    def add(
        self, user: str, book: str, position_sec: int, duration_sec: int
    ) -> None:
        """Record one event.

        Raise ValueError on an invalid event and leave the monitor unchanged.
        """
        _check_event(user, book, position_sec, duration_sec, {})
        lock, books = self._stripe(book)
        with lock:
            state = books.get(book)
            if state is None:
                state = books[book] = _Book(duration_sec)
            elif state.duration != duration_sec:
                raise ValueError("one book has two different durations")
            if self._dedupe:
                if (user, position_sec) in state.seen:
                    return
                state.seen.add((user, position_sec))
            # The verdict uses only what came before this event.
            if (
                100 * position_sec >= self._end * duration_sec
                and user not in state.reached
            ):
                state.abusive += 1
            state.total += 1
            if 100 * position_sec >= self._start * duration_sec:
                state.reached.add(user)

    def counts(self, book: str) -> tuple[int, int]:
        """Return (abusive events, all events) counted for the book."""
        if not isinstance(book, str):
            return (0, 0)
        lock, books = self._stripe(book)
        with lock:
            state = books.get(book)
            return (0, 0) if state is None else (state.abusive, state.total)

    def is_abusive(self, book: str) -> bool:
        """Return whether the book is abusive now. Unknown books are not."""
        abusive, total = self.counts(book)
        return 100 * abusive > self._limit * total

    def abusive_books(self) -> list[str]:
        """Return the books that are abusive now, in ascending order."""
        answer = []
        for lock, books in self._stripes:
            with lock:
                answer += [
                    book
                    for book, state in books.items()
                    if 100 * state.abusive > self._limit * state.total
                ]
        return sorted(answer)

    def _stripe(self, book: str) -> tuple[threading.Lock, dict]:
        return self._stripes[hash(book) % _STRIPES]


class _Book:
    """Everything the event rule remembers about one book."""

    def __init__(self, duration: int) -> None:
        self.duration = duration
        self.abusive = 0
        self.total = 0
        # Users who have had an event at or past the start mark. This one fact
        # is all the rule needs from a user's history.
        self.reached: set[str] = set()
        self.seen: set[tuple[str, int]] = set()  # filled only with dedupe


def abusive_books_by_users(
    events: Iterable[Event], min_readers: int = 1
) -> list[str]:
    """Return the abusive books in ascending order.

    A skipper has an event in the last 5% of the book and no event strictly
    between the 10% mark and the last 5%. A book is abusive when it has at
    least min_readers users and more than 20% of them are skippers.
    Raise ValueError on invalid input.
    """
    _check_positive_int(min_readers, "min_readers")
    durations: dict[str, int] = {}
    readers: dict[str, set[str]] = {}
    reached_end: dict[str, set[str]] = {}
    visited_middle: dict[str, set[str]] = {}

    for user, book, position, duration in events:
        _check_event(user, book, position, duration, durations)
        if book not in durations:
            durations[book] = duration
            readers[book] = set()
            reached_end[book] = set()
            visited_middle[book] = set()
        readers[book].add(user)
        if _in_end(position, duration):
            reached_end[book].add(user)
        elif _past_start(position, duration):
            visited_middle[book].add(user)

    return sorted(
        book
        for book in durations
        if _too_many_skippers(
            len(reached_end[book] - visited_middle[book]),
            len(readers[book]),
            min_readers,
        )
    )


def abusive_books_in_order(events: Iterable[Event]) -> list[str]:
    """Return the abusive books in ascending order, for time-ordered events.

    A user is a skipper of a book when no event before the user's first event
    in the last 5% was past the 10% mark. Later events change nothing.
    Raise ValueError on invalid input.
    """
    durations: dict[str, int] = {}
    # For each book: user -> None (undecided), True (skipper) or False.
    verdicts: dict[str, dict[str, bool | None]] = {}

    for user, book, position, duration in events:
        _check_event(user, book, position, duration, durations)
        durations[book] = duration
        users = verdicts.setdefault(book, {})
        if users.setdefault(user, None) is not None:
            continue  # the first event outside the start decided already
        if _in_end(position, duration):
            users[user] = True
        elif _past_start(position, duration):
            users[user] = False

    return sorted(
        book
        for book, users in verdicts.items()
        if _too_many_skippers(
            sum(verdict is True for verdict in users.values()), len(users), 1
        )
    )


def abusive_books_by_coverage(
    events: Iterable[Event], sample_sec: int
) -> list[str]:
    """Return the abusive books in ascending order, judged by audio heard.

    An event at position p means that the user heard the audio from p to
    p + sample_sec, cut off at the end of the book. A skipper has an event in
    the last 5% and heard at most 10% of the audio, counting replays once.
    Raise ValueError on invalid input.
    """
    _check_positive_int(sample_sec, "sample_sec")
    durations: dict[str, int] = {}
    positions: dict[str, dict[str, set[int]]] = {}

    for user, book, position, duration in events:
        _check_event(user, book, position, duration, durations)
        durations[book] = duration
        positions.setdefault(book, {}).setdefault(user, set()).add(position)

    answer = []
    for book, users in positions.items():
        duration = durations[book]
        skippers = 0
        for heard_at in users.values():
            if not _in_end(max(heard_at), duration):
                continue
            heard = _seconds_heard(heard_at, sample_sec, duration)
            if not _past_start(heard, duration):
                skippers += 1
        if _too_many_skippers(skippers, len(users), 1):
            answer.append(book)
    return sorted(answer)


class AbuseMonitor:
    """Accept events one at a time and report the abusive books so far.

    The rule is the same as in abusive_books_by_users.
    """

    def __init__(self, min_readers: int = 1) -> None:
        """Start with no events. Raise ValueError if min_readers is below 1."""
        _check_positive_int(min_readers, "min_readers")
        self._min_readers = min_readers
        self._durations: dict[str, int] = {}
        # For each book: user -> (reached the end, visited the middle).
        self._users: dict[str, dict[str, tuple[bool, bool]]] = {}
        self._skippers: dict[str, int] = {}
        self._abusive: set[str] = set()

    def add(
        self, user: str, book: str, position_sec: int, duration_sec: int
    ) -> None:
        """Record one event.

        Raise ValueError on an invalid event and leave the monitor unchanged.
        """
        _check_event(user, book, position_sec, duration_sec, self._durations)
        self._durations[book] = duration_sec
        users = self._users.setdefault(book, {})

        ended, middle = users.get(user, (False, False))
        was_skipper = ended and not middle
        if _in_end(position_sec, duration_sec):
            ended = True
        elif _past_start(position_sec, duration_sec):
            middle = True
        users[user] = (ended, middle)
        is_skipper = ended and not middle

        # Only this user's status can change, so the count moves by at most 1.
        self._skippers[book] = (
            self._skippers.get(book, 0) + is_skipper - was_skipper
        )
        if _too_many_skippers(
            self._skippers[book], len(users), self._min_readers
        ):
            self._abusive.add(book)
        else:
            self._abusive.discard(book)

    def is_abusive(self, book: str) -> bool:
        """Return whether the book is abusive now. Unknown books are not."""
        return book in self._abusive

    def abusive_books(self) -> list[str]:
        """Return the books that are abusive now, in ascending order."""
        return sorted(self._abusive)


# Limits are compared by cross-multiplying whole numbers, so nothing is rounded.


def _in_end(position: int, duration: int) -> bool:
    return 100 * position >= END_PERCENT * duration


def _past_start(amount: int, duration: int) -> bool:
    return 100 * amount > START_PERCENT * duration


def _too_many_skippers(skippers: int, readers: int, min_readers: int) -> bool:
    return readers >= min_readers and 100 * skippers > SKIPPER_PERCENT * readers


def _seconds_heard(heard_at: set[int], sample_sec: int, duration: int) -> int:
    """Total length of the union of [p, p + sample_sec), cut at duration."""
    total = 0
    covered_to = 0
    for start in sorted(heard_at):
        end = min(start + sample_sec, duration)
        total += max(0, end - max(start, covered_to))
        covered_to = max(covered_to, end)
    return total


def _check_percent(value: int, name: str) -> None:
    if type(value) is not int or not 0 <= value <= 100:
        raise ValueError(f"{name} must be an int from 0 to 100")


def _check_positive_int(value: int, name: str) -> None:
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be an int of at least 1")


def _check_event(
    user: str, book: str, position: int, duration: int, known: dict[str, int]
) -> None:
    """Raise ValueError unless the event is valid and matches the known lengths."""
    if not isinstance(user, str) or not user:
        raise ValueError("user must be a non-empty string")
    if not isinstance(book, str) or not book:
        raise ValueError("book must be a non-empty string")
    _check_positive_int(duration, "duration_sec")
    if type(position) is not int or not 0 <= position <= duration:
        raise ValueError("position_sec must be an int from 0 to duration_sec")
    # The lookup comes after the name check, so an unhashable name cannot reach it.
    if known.get(book, duration) != duration:
        raise ValueError("one book has two different durations")
