"""j065: maximum game score with fixed jumps.

A run starts at any index and moves forward exactly k positions at a time.
Its score is the sum of the values it lands on.
"""

from typing import List, Sequence, Tuple

_DIGITS = "0123456789"


def _check(game_val: Sequence[int], k: int) -> None:
    """Reject inputs that have no run or would index from the end of the list."""
    if len(game_val) == 0:
        raise ValueError("game_val must not be empty")
    if k < 1:
        raise ValueError("k must be at least 1")


def best_start(game_val: Sequence[int], k: int) -> Tuple[int, int]:
    """Return (largest score, smallest starting index that reaches it)."""
    _check(game_val, k)
    n = len(game_val)
    # scores[i] is the score of the run that starts at i.
    scores = list(game_val)
    # Indices from n - k upward have no jump, so their score is their own value.
    for i in range(n - k - 1, -1, -1):
        scores[i] += scores[i + k]
    top = max(scores)
    return top, scores.index(top)  # index() returns the first match


def max_game_score(game_val: Sequence[int], k: int) -> int:
    """Return the largest score of a run that continues until no jump fits."""
    return best_start(game_val, k)[0]


def max_game_score_constant_space(game_val: Sequence[int], k: int) -> int:
    """Return the same score as max_game_score, using O(1) extra memory."""
    _check(game_val, k)
    n = len(game_val)
    top = game_val[n - 1]  # the run that starts at the last index
    # Indices with the same remainder modulo k form one chain. Walk each chain
    # from its far end, so the running sum is always the score of the start i.
    for remainder in range(min(k, n)):
        last = remainder + (n - 1 - remainder) // k * k
        total = 0
        for i in range(last, -1, -k):
            total += game_val[i]
            top = max(top, total)
    return top


class ScoreStream:
    """Accept values one at a time and report the score for the values so far."""

    def __init__(self, k: int) -> None:
        """Start an empty list of values with jump length k (at least 1)."""
        if k < 1:
            raise ValueError("k must be at least 1")
        self._k = k
        self._count = 0
        # Entry r holds the best sum of a run that ends at the latest value
        # whose index leaves remainder r when divided by k.
        self._ending: List[int] = []

    def add(self, value: int) -> None:
        """Append one value to the end of the list."""
        slot = self._count % self._k
        if slot == len(self._ending):
            self._ending.append(value)  # first value with this remainder
        else:
            # Either extend the earlier run or start a new one here.
            self._ending[slot] = max(value, self._ending[slot] + value)
        self._count += 1

    def best(self) -> int:
        """Return the largest forced-run score for the values added so far."""
        if not self._ending:
            raise ValueError("no values have been added")
        return max(self._ending)


def max_game_score_with_stop(game_val: Sequence[int], k: int) -> int:
    """Return the largest score when a run may end after any landing."""
    _check(game_val, k)
    scores = list(game_val)
    for i in range(len(game_val) - k - 1, -1, -1):
        # Continue only when the rest of the run adds something.
        scores[i] += max(0, scores[i + k])
    return max(scores)


def _parse_int(token: str) -> int:
    """Parse an optional ASCII minus sign followed by ASCII digits."""
    body = token[1:] if token.startswith("-") else token
    if not body or any(ch not in _DIGITS for ch in body):
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


def solve_input(text: str) -> str:
    """Read "n k" and then n integers, and return the largest score as text."""
    tokens = text.split()
    if len(tokens) < 2:
        raise ValueError("input must start with n and k")
    n = _parse_int(tokens[0])
    k = _parse_int(tokens[1])
    values = [_parse_int(token) for token in tokens[2:]]
    if n != len(values):
        raise ValueError("the number of values does not match n")
    return str(max_game_score(values, k))


if __name__ == "__main__":
    import sys

    print(solve_input(sys.stdin.read()))
