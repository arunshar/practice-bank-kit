"""o030: Guess a number when each response is one call late.

A checker answers call number i with the outcome of guess number i - 1:
-1 means that guess was above the secret, 0 means it was equal, 1 means below.
"""

from __future__ import annotations

from typing import Callable, Dict, Hashable, List, Optional

ABOVE = -1  # the previous guess was greater than the secret
EQUAL = 0  # the previous guess was the secret
BELOW = 1  # the previous guess was less than the secret
MAX_OFFLINE_N = 10**9

Check = Callable[[int], Optional[int]]
Batch = Dict[Hashable, int]
CheckBatch = Callable[[Batch], Optional[Batch]]


def _require_limit(n: int) -> None:
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"the upper bound must be an integer of at least 1, got {n!r}")


class DelayedChecker:
    """One game with a hidden secret in [1, n].

    check(x) returns None on the first call. Every later call returns -1, 0 or 1
    for the guess of the call before it. history lists every submitted guess.
    Raise ValueError when secret or x is outside [1, n].
    """

    def __init__(self, n: int, secret: int) -> None:
        _require_limit(n)
        if isinstance(secret, bool) or not isinstance(secret, int) or not 1 <= secret <= n:
            raise ValueError(f"secret must be an integer in [1, {n}], got {secret!r}")
        self._n = n
        self._secret = secret
        self.history: List[int] = []

    def check(self, x: int) -> Optional[int]:
        """Submit x and return the outcome of the previous guess, or None."""
        if isinstance(x, bool) or not isinstance(x, int) or not 1 <= x <= self._n:
            raise ValueError(f"a guess must be an integer in [1, {self._n}], got {x!r}")
        previous = self.history[-1] if self.history else None
        self.history.append(x)
        if previous is None:
            return None
        if previous > self._secret:
            return ABOVE
        return BELOW if previous < self._secret else EQUAL


class _Game:
    """What one player knows: the candidates low..high and the latest guess."""

    def __init__(self, n: int) -> None:
        _require_limit(n)
        self.low, self.high = 1, n
        self.last: Optional[int] = None
        # Two neighbors of the capacity sequence 1, 1, 3, 5, 9, 15, 25, ...
        # where next = current + previous + 1. Grow until n fits in _cap.
        self._cap, self._prev_cap = 3, 1
        while self._cap < n:
            self._cap, self._prev_cap = self._cap + self._prev_cap + 1, self._cap

    @property
    def solved(self) -> bool:
        return self.low == self.high

    @property
    def waiting(self) -> bool:
        """True when the latest guess is still a candidate, so its reply matters."""
        return self.last is not None and self.low <= self.last <= self.high

    def _sides(self) -> tuple[int, int]:
        """Count the candidates below and above the latest guess."""
        assert self.last is not None
        below = min(self.high, self.last - 1) - self.low + 1
        above = self.high - max(self.low, self.last + 1) + 1
        return max(0, below), max(0, above)

    def next_segment_size(self) -> int:
        """Size of the block that the next guess would split."""
        if self.last is None:
            return self.high - self.low + 1
        return max(self._sides())

    def _small_side(self, size: int) -> int:
        """How many candidates to leave on the smaller side of a guess."""
        # Block sizes never grow during a game, so we only step down.
        while self._prev_cap >= size:
            self._cap, self._prev_cap = self._prev_cap, self._cap - self._prev_cap - 1
        before_prev = self._cap - self._prev_cap - 1
        return min(before_prev, (size - 1) // 2)

    def choose(self) -> int:
        """Pick a fresh candidate in the larger block beside the latest guess."""
        small = self._small_side(self.next_segment_size())
        if self.last is None:
            return self.low + small
        below, above = self._sides()
        # Keep the smaller part at the far end, so the new guess is far from last.
        return self.low + small if below >= above else self.high - small

    def middle(self) -> int:
        return (self.low + self.high) // 2

    def learn(self, guess: int, reply: Optional[int]) -> None:
        """Apply a reply to the guess that it describes."""
        if reply == EQUAL:
            low, high = guess, guess
        elif reply == ABOVE:
            low, high = self.low, guess - 1
        elif reply == BELOW:
            low, high = guess + 1, self.high
        else:
            raise ValueError(f"unexpected reply {reply!r}")
        # max and min make a late reply about an excluded guess harmless.
        self.low, self.high = max(self.low, low), min(self.high, high)
        if self.low > self.high:
            raise ValueError("the replies contradict each other")


def find_secret(n: int, check: Check) -> int:
    """Return the secret in [1, n], and never submit the same number twice.

    Use at most calls_needed(n) calls. A secret that is known by elimination does
    not need to be submitted. Raise ValueError for a bad n or for bad replies.
    """
    game = _Game(n)
    while not game.solved:
        previous = game.last
        guess = game.choose()
        reply = check(guess)
        if previous is not None:
            game.learn(previous, reply)
        elif reply is not None:
            raise ValueError("the first call must return None")
        game.last = guess
    return game.low


def find_secret_with_repeats(n: int, check: Check) -> int:
    """Return the secret in [1, n] when submitting a number twice is allowed."""
    _require_limit(n)
    low, high = 1, n
    while low < high:
        guess = (low + high) // 2
        check(guess)  # this reply describes older work, so drop it
        reply = check(guess)
        if reply == EQUAL:
            return guess
        if reply == ABOVE:
            high = guess - 1
        elif reply == BELOW:
            low = guess + 1
        else:
            raise ValueError(f"unexpected reply {reply!r}")
        if low > high:
            raise ValueError("the replies contradict each other")
    return low


def _play_all(
    limits: Dict[Hashable, int],
    check_batch: CheckBatch,
    pick: Callable[[_Game], Optional[int]],
) -> Dict[Hashable, int]:
    games = {name: _Game(n) for name, n in limits.items()}
    previous: Optional[Batch] = None
    while not all(game.solved for game in games.values()):
        batch: Batch = {}
        for name, game in games.items():
            guess = None if game.solved else pick(game)
            if guess is not None:
                batch[name] = guess
        replies = check_batch(dict(batch))
        if previous is None:
            if replies is not None:
                raise ValueError("the first call must return None")
        else:
            if replies is None or replies.keys() != previous.keys():
                raise ValueError("replies must cover exactly the previous batch")
            for name, guess in previous.items():
                games[name].learn(guess, replies[name])
        for name, guess in batch.items():
            games[name].last = guess
        previous = batch
    return {name: game.low for name, game in games.items()}


def find_all_secrets(limits: Dict[Hashable, int], check_batch: CheckBatch) -> Dict[Hashable, int]:
    """Return {game: secret} with the fewest batch calls in the worst case.

    limits maps each game to its upper bound. check_batch takes {game: guess} and
    returns None on the first call, then the outcomes of the previous batch. A
    batch may leave games out, and it may be empty.
    """

    def pick(game: _Game) -> Optional[int]:
        # With at most one candidate on each side, the late reply settles the game.
        if game.waiting and game.next_segment_size() <= 1:
            return None
        return game.choose()

    return _play_all(limits, check_batch, pick)


def find_all_secrets_fewest_guesses(
    limits: Dict[Hashable, int], check_batch: CheckBatch
) -> Dict[Hashable, int]:
    """Return {game: secret} with the fewest guesses per game in the worst case.

    The interface is the one of find_all_secrets. Batch calls may be more numerous.
    """
    return _play_all(limits, check_batch, lambda game: None if game.waiting else game.middle())


def calls_needed(n: int) -> int:
    """Return the smallest number of calls that is enough for every secret in [1, n]."""
    _require_limit(n)
    calls, capacity, next_capacity = 0, 1, 1
    while capacity < n:
        calls += 1
        capacity, next_capacity = next_capacity, capacity + next_capacity + 1
    return calls


def solve(text: str) -> str:
    """Read "n secret", play the delayed game, and return the found secret as text.

    Raise ValueError unless 1 <= secret <= n <= MAX_OFFLINE_N.
    """
    parts = text.split()
    if len(parts) != 2 or any(set(part) - set("0123456789") for part in parts):
        raise ValueError("expected two whole numbers: n secret")
    n, secret = int(parts[0]), int(parts[1])
    if n > MAX_OFFLINE_N:
        raise ValueError(f"n must be at most {MAX_OFFLINE_N}")
    return str(find_secret(n, DelayedChecker(n, secret).check))
