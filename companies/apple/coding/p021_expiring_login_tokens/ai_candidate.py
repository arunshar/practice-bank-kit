"""Authentication manager for login tokens with a time to live.

Three builds are provided. `AuthenticationManager` keeps tokens in expiry order and
cleans up on every call. `AuthenticationManagerSimple` is a compact version for small
inputs. `FlexibleAuthenticationManager` lets each call choose its own lifetime.
"""
from __future__ import annotations

import heapq
from collections import OrderedDict


def _require_positive_int(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def _require_token_id(token_id: str) -> None:
    if not isinstance(token_id, str) or not token_id:
        raise ValueError(f"tokenId must be a nonempty string, got {token_id!r}")


def _require_later_time(current_time: int, last_time: int) -> None:
    _require_positive_int("currentTime", current_time)
    if current_time <= last_time:
        raise ValueError(f"currentTime {current_time} must be later than {last_time}")


class AuthenticationManager:
    """Tracks tokens that share one lifetime, in amortized O(1) time per call.

    The lifetime is constant and time only increases, so the ordered map stays sorted
    by expiry and expired tokens are always removed from the front.
    """

    def __init__(self, timeToLive: int) -> None:
        _require_positive_int("timeToLive", timeToLive)
        self._time_to_live = timeToLive
        self._last_time = 0
        self._tokens: OrderedDict[str, int] = OrderedDict()

    def generate(self, tokenId: str, currentTime: int) -> None:
        """Create a token that expires at `currentTime + timeToLive`."""
        _require_token_id(tokenId)
        _require_later_time(currentTime, self._last_time)
        if self._tokens.get(tokenId, 0) > currentTime:
            raise ValueError(f"token {tokenId!r} is still valid")
        self._remove_expired(currentTime)
        self._tokens[tokenId] = currentTime + self._time_to_live

    def renew(self, tokenId: str, currentTime: int) -> None:
        """Give an unexpired token a new expiry of `currentTime + timeToLive`."""
        _require_token_id(tokenId)
        _require_later_time(currentTime, self._last_time)
        self._remove_expired(currentTime)
        if tokenId in self._tokens:
            self._tokens[tokenId] = currentTime + self._time_to_live

    def countUnexpiredTokens(self, currentTime: int) -> int:
        """Return the number of tokens that are valid at `currentTime`."""
        _require_later_time(currentTime, self._last_time)
        self._remove_expired(currentTime)
        return len(self._tokens)

    def _remove_expired(self, now: int) -> None:
        """Record the time of this call and drop expired tokens from the front."""
        self._last_time = now
        while self._tokens:
            oldest = next(iter(self._tokens))
            if self._tokens[oldest] > now:
                break
            self._tokens.popitem(last=False)


class AuthenticationManagerSimple:
    """Compact build with a plain dictionary and a scan for each count."""

    def __init__(self, timeToLive: int) -> None:
        _require_positive_int("timeToLive", timeToLive)
        self._time_to_live = timeToLive
        self._last_time = 0
        self._expires_at: dict[str, int] = {}

    def generate(self, tokenId: str, currentTime: int) -> None:
        """Create a token that expires at `currentTime + timeToLive`."""
        _require_token_id(tokenId)
        _require_later_time(currentTime, self._last_time)
        if self._is_valid(tokenId, currentTime):
            raise ValueError(f"token {tokenId!r} is still valid")
        self._last_time = currentTime
        self._expires_at[tokenId] = currentTime + self._time_to_live

    def renew(self, tokenId: str, currentTime: int) -> None:
        """Give an unexpired token a new expiry of `currentTime + timeToLive`."""
        _require_token_id(tokenId)
        _require_later_time(currentTime, self._last_time)
        self._last_time = currentTime
        if self._is_valid(tokenId, currentTime):
            self._expires_at[tokenId] = currentTime + self._time_to_live

    def countUnexpiredTokens(self, currentTime: int) -> int:
        """Return the number of tokens that are valid at `currentTime`."""
        _require_later_time(currentTime, self._last_time)
        self._last_time = currentTime
        return sum(1 for expiry in self._expires_at.values() if expiry > currentTime)

    def _is_valid(self, token_id: str, now: int) -> bool:
        return self._expires_at.get(token_id, 0) > now


class FlexibleAuthenticationManager:
    """Tracks tokens whose lifetime is chosen on every call.

    A dictionary holds the current expiry of each token, and a min-heap finds the next
    token to expire. Every call takes amortized O(log v) time for v valid tokens, and
    memory stays proportional to v.
    """

    def __init__(self) -> None:
        self._last_time = 0
        self._expires_at: dict[str, int] = {}
        self._heap: list[tuple[int, str]] = []

    def generate(self, tokenId: str, currentTime: int, timeToLive: int) -> None:
        """Create a token that expires at `currentTime + timeToLive`."""
        self._check_call(tokenId, currentTime, timeToLive)
        if self._expires_at.get(tokenId, 0) > currentTime:
            raise ValueError(f"token {tokenId!r} is still valid")
        self._remove_expired(currentTime)
        self._schedule(tokenId, currentTime + timeToLive)

    def renew(self, tokenId: str, currentTime: int, timeToLive: int) -> None:
        """Give an unexpired token a new expiry of `currentTime + timeToLive`."""
        self._check_call(tokenId, currentTime, timeToLive)
        self._remove_expired(currentTime)
        if tokenId in self._expires_at:
            self._schedule(tokenId, currentTime + timeToLive)

    def countUnexpiredTokens(self, currentTime: int) -> int:
        """Return the number of tokens that are valid at `currentTime`."""
        _require_later_time(currentTime, self._last_time)
        self._remove_expired(currentTime)
        return len(self._expires_at)

    def _check_call(self, token_id: str, current_time: int, time_to_live: int) -> None:
        _require_token_id(token_id)
        _require_positive_int("timeToLive", time_to_live)
        _require_later_time(current_time, self._last_time)

    def _schedule(self, token_id: str, expiry: int) -> None:
        self._expires_at[token_id] = expiry
        heapq.heappush(self._heap, (expiry, token_id))
        self._compact()

    def _compact(self) -> None:
        """Rebuild the heap from the dictionary when it holds outdated entries."""
        if len(self._heap) > len(self._expires_at):
            self._heap = [(expiry, token_id) for token_id, expiry in self._expires_at.items()]
            heapq.heapify(self._heap)

    def _remove_expired(self, now: int) -> None:
        """Record the time of this call and drop every token that has expired."""
        self._last_time = now
        while self._heap and self._heap[0][0] <= now:
            expiry, token_id = heapq.heappop(self._heap)
            if self._expires_at.get(token_id) == expiry:
                del self._expires_at[token_id]
        self._compact()
