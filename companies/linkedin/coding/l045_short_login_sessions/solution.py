"""l045: Users with a short login session."""

from bisect import bisect_right
from typing import Iterable, Iterator, List, Tuple

Record = Tuple[int, str, str]  # (timestamp, user_id, action)

SIGN_IN = "signin"
SIGN_OUT = "signout"


def _check_limit(max_time: int) -> None:
    if max_time < 0:
        raise ValueError("max_time must not be negative")


def _finished_sessions(records: Iterable[Record]) -> Iterator[Tuple[str, int]]:
    """Yield (user_id, length) for each finished session, in sign-out order."""
    open_since: dict = {}  # user_id -> time of the sign-in that is still open
    previous_time = 0      # this start value also rejects negative timestamps
    for timestamp, user_id, action in records:
        if timestamp < previous_time:
            raise ValueError("timestamps must be non-negative and in time order")
        previous_time = timestamp
        if not user_id:
            raise ValueError("user_id must not be empty")

        if action == SIGN_IN:
            if user_id in open_since:
                raise ValueError(f"{user_id!r} signed in twice in a row")
            open_since[user_id] = timestamp
        elif action == SIGN_OUT:
            # Compare with None, because 0 is a real sign-in time.
            started = open_since.pop(user_id, None)
            if started is not None:
                yield user_id, timestamp - started
        else:
            raise ValueError(f"unknown action {action!r}")


def users_with_short_session(records: Iterable[Record], max_time: int) -> List[str]:
    """Return the sorted IDs of users with a finished session of length <= max_time.

    Each record is (timestamp, user_id, action), and records are in time order.
    A sign-out with no open sign-in is ignored. Raise ValueError when max_time is
    negative or when a record is invalid.
    """
    _check_limit(max_time)
    qualified = set()
    for user_id, length in _finished_sessions(records):
        if length <= max_time:
            qualified.add(user_id)
    return sorted(qualified)


def _parse_number(token: str) -> int:
    # int() alone would accept "+5", "1_0" and digits of other scripts.
    if not token or any(ch not in "0123456789" for ch in token):
        raise ValueError(f"not a non-negative integer: {token!r}")
    return int(token)


def answer_text(text: str) -> str:
    """Return the answer line for one text input, without a line break.

    The first line is "n maxTime", and n lines "timestamp userId action" follow.
    The answer holds the user IDs separated by single spaces, and it is an empty
    string when no user qualifies. Raise ValueError when the text is malformed.
    """
    lines = text.rstrip().split("\n")
    header = lines[0].split()
    if len(header) != 2:
        raise ValueError("the first line must be 'n maxTime'")
    count, max_time = _parse_number(header[0]), _parse_number(header[1])
    if len(lines) - 1 != count:
        raise ValueError("the number of record lines does not match n")

    records: List[Record] = []
    for line in lines[1:]:
        fields = line.split()
        if len(fields) != 3:
            raise ValueError(f"a record needs three fields: {line!r}")
        records.append((_parse_number(fields[0]), fields[1], fields[2]))
    return " ".join(users_with_short_session(records, max_time))


class SessionLog:
    """A fixed log that answers the short-session question for many limits."""

    def __init__(self, records: Iterable[Record]) -> None:
        """Read the records. Raise ValueError when a record is invalid."""
        shortest: dict = {}  # user_id -> length of that user's shortest session
        for user_id, length in _finished_sessions(records):
            if user_id not in shortest or length < shortest[user_id]:
                shortest[user_id] = length
        by_length = sorted((length, user_id) for user_id, length in shortest.items())
        self._lengths = [length for length, _ in by_length]
        self._users = [user_id for _, user_id in by_length]

    def users_within(self, max_time: int) -> List[str]:
        """Return the sorted IDs of users with a finished session of length <= max_time.

        Raise ValueError when max_time is negative.
        """
        _check_limit(max_time)
        return sorted(self._users[:bisect_right(self._lengths, max_time)])


if __name__ == "__main__":
    import sys

    print(answer_text(sys.stdin.read()))
