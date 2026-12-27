"""Login tokens that expire: base problem and practice variants."""
from __future__ import annotations

import heapq
from collections import OrderedDict


def _check_positive_int(name: str, value: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")


def _check_token_id(token_id: str) -> None:
    if not isinstance(token_id, str) or not token_id:
        raise ValueError(f"token id must be a nonempty string, got {token_id!r}")


def _check_time(current_time: int, latest_time: int) -> None:
    _check_positive_int("currentTime", current_time)
    if current_time <= latest_time:
        raise ValueError(f"time {current_time} is not later than {latest_time}")


class AuthenticationManager:
    """Tracks login tokens that all live for `timeToLive` seconds.

    Raise ValueError if `timeToLive` is not an integer of at least 1.
    """

    def __init__(self, timeToLive: int) -> None:
        _check_positive_int("timeToLive", timeToLive)
        self._ttl = timeToLive
        self._latest = 0
        # token id -> expiry time, with the earliest expiry first. Every write uses
        # now + ttl and now only grows, so a new or renewed token belongs at the end.
        self._expiry: OrderedDict[str, int] = OrderedDict()

    def generate(self, tokenId: str, currentTime: int) -> None:
        """Create a token that expires at `currentTime + timeToLive`.

        Raise ValueError for a bad argument, a time that is not later than the
        previous call, or the id of a token that is still valid.
        """
        _check_token_id(tokenId)
        _check_time(currentTime, self._latest)
        # A missing id gives 0, which is never later than the current time.
        if self._expiry.get(tokenId, 0) > currentTime:
            raise ValueError(f"token {tokenId!r} is still valid")
        self._advance(currentTime)
        self._expiry[tokenId] = currentTime + self._ttl

    def renew(self, tokenId: str, currentTime: int) -> None:
        """Move the expiry of a valid token to `currentTime + timeToLive`.

        Do nothing if the token has expired or never existed. Raise ValueError for
        a bad argument or a time that is not later than the previous call.
        """
        _check_token_id(tokenId)
        _check_time(currentTime, self._latest)
        self._advance(currentTime)
        if tokenId in self._expiry:  # only valid tokens are left here
            self._expiry[tokenId] = currentTime + self._ttl
            self._expiry.move_to_end(tokenId)

    def countUnexpiredTokens(self, currentTime: int) -> int:
        """Return how many tokens are valid at `currentTime`.

        Raise ValueError for a time that is bad or not later than the previous call.
        """
        _check_time(currentTime, self._latest)
        self._advance(currentTime)
        return len(self._expiry)

    def _advance(self, now: int) -> None:
        """Move to time `now` and drop every token that has expired by then."""
        self._latest = now
        while self._expiry and next(iter(self._expiry.values())) <= now:
            self._expiry.popitem(last=False)


class AuthenticationManagerSimple:
    """Second build with the same methods and results as `AuthenticationManager`.

    Raise ValueError if `timeToLive` is not an integer of at least 1.
    """

    def __init__(self, timeToLive: int) -> None:
        _check_positive_int("timeToLive", timeToLive)
        self._ttl = timeToLive
        self._latest = 0
        self._expiry: dict[str, int] = {}

    def generate(self, tokenId: str, currentTime: int) -> None:
        """Create a token. The rules match `AuthenticationManager.generate`."""
        _check_token_id(tokenId)
        _check_time(currentTime, self._latest)
        if self._expiry.get(tokenId, 0) > currentTime:
            raise ValueError(f"token {tokenId!r} is still valid")
        self._latest = currentTime
        self._expiry[tokenId] = currentTime + self._ttl

    def renew(self, tokenId: str, currentTime: int) -> None:
        """Renew a valid token. The rules match `AuthenticationManager.renew`."""
        _check_token_id(tokenId)
        _check_time(currentTime, self._latest)
        self._latest = currentTime
        if self._expiry.get(tokenId, 0) > currentTime:
            self._expiry[tokenId] = currentTime + self._ttl

    def countUnexpiredTokens(self, currentTime: int) -> int:
        """Return how many tokens are valid at `currentTime`.

        Raise ValueError for a time that is bad or not later than the previous call.
        """
        _check_time(currentTime, self._latest)
        self._latest = currentTime
        return sum(expiry > currentTime for expiry in self._expiry.values())


class FlexibleAuthenticationManager:
    """Tracks login tokens when every call chooses its own lifetime."""

    def __init__(self) -> None:
        self._latest = 0
        self._expiry: dict[str, int] = {}  # the true expiry of each valid token
        # (expiry, token id) pairs. A renewal leaves its old pair behind as a stale one.
        self._heap: list[tuple[int, str]] = []

    def generate(self, tokenId: str, currentTime: int, timeToLive: int) -> None:
        """Create a token that expires at `currentTime + timeToLive`.

        Raise ValueError for a bad argument, a time that is not later than the
        previous call, or the id of a token that is still valid.
        """
        _check_token_id(tokenId)
        _check_positive_int("timeToLive", timeToLive)
        _check_time(currentTime, self._latest)
        if self._expiry.get(tokenId, 0) > currentTime:
            raise ValueError(f"token {tokenId!r} is still valid")
        self._advance(currentTime)
        self._set_expiry(tokenId, currentTime + timeToLive)

    def renew(self, tokenId: str, currentTime: int, timeToLive: int) -> None:
        """Move the expiry of a valid token to `currentTime + timeToLive` if that is later.

        Do nothing if the token has expired or never existed. Raise ValueError for
        a bad argument or a time that is not later than the previous call.
        """
        _check_token_id(tokenId)
        _check_positive_int("timeToLive", timeToLive)
        _check_time(currentTime, self._latest)
        self._advance(currentTime)
        new_expiry = currentTime + timeToLive
        if tokenId in self._expiry and new_expiry > self._expiry[tokenId]:
            self._set_expiry(tokenId, new_expiry)

    def countUnexpiredTokens(self, currentTime: int) -> int:
        """Return how many tokens are valid at `currentTime`.

        Raise ValueError for a time that is bad or not later than the previous call.
        """
        _check_time(currentTime, self._latest)
        self._advance(currentTime)
        return len(self._expiry)

    def _set_expiry(self, token_id: str, expiry: int) -> None:
        self._expiry[token_id] = expiry
        heapq.heappush(self._heap, (expiry, token_id))
        self._drop_stale_pairs()

    def _drop_stale_pairs(self) -> None:
        # Rebuild once stale pairs outnumber valid ones, so memory follows valid tokens.
        if len(self._heap) > 2 * len(self._expiry) + 8:
            self._heap = [(e, t) for t, e in self._expiry.items()]
            heapq.heapify(self._heap)

    def _advance(self, now: int) -> None:
        """Move to time `now` and drop every token that has expired by then."""
        self._latest = now
        while self._heap and self._heap[0][0] <= now:
            expiry, token_id = heapq.heappop(self._heap)
            # Skip a stale pair: the token was renewed or is already gone.
            if self._expiry.get(token_id) == expiry:
                del self._expiry[token_id]
        # Many tokens may have expired just now, so the stale share can jump here too.
        self._drop_stale_pairs()
