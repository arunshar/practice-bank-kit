"""a123: most equal-frequency blocks for every prefix."""

import random
from math import gcd
from typing import Hashable, Sequence

_PRIME = (1 << 61) - 1  # modulus for the random fingerprints


class _MixTracker:
    """Give each prefix an id, equal exactly when the character shares match.

    Counts are divided by their gcd, so (2, 4) and (3, 6) both become (1, 2).
    Every stored count is positive, so vectors of different lengths really do
    describe different mixes.
    """

    def __init__(self) -> None:
        self._slot: dict[str, int] = {}
        self._counts: list[int] = []
        self._ids: dict[tuple[int, ...], int] = {}

    def add(self, char: str) -> int:
        slot = self._slot.setdefault(char, len(self._counts))
        if slot == len(self._counts):
            self._counts.append(0)
        self._counts[slot] += 1
        divisor = gcd(*self._counts)
        reduced = tuple(count // divisor for count in self._counts)
        return self._ids.setdefault(reduced, len(self._ids))


def max_blocks_per_prefix(text: str) -> list[int]:
    """Return, for each prefix, the largest number of blocks in a valid cut."""
    n = len(text)
    tracker = _MixTracker()
    mix = [-1] + [tracker.add(char) for char in text]  # mix[i]: first i chars
    best = [0] * (n + 1)
    for block in range(1, n + 1):
        # Short blocks go first, so the first value written is the largest.
        blocks = 1
        for end in range(block, n + 1, block):
            if mix[end] != mix[block]:
                break  # this block is wrong, so every longer cut fails too
            if best[end] == 0:
                best[end] = blocks
            blocks += 1
    return best[1:]


def max_ratio_blocks_per_prefix(text: str) -> list[int]:
    """Return, for each prefix, the most blocks when block lengths may differ.

    Each character must make up the same share of every block.
    """
    tracker = _MixTracker()
    seen: dict[int, int] = {}
    result = []
    for char in text:
        mix = tracker.add(char)
        seen[mix] = seen.get(mix, 0) + 1
        result.append(seen[mix])
    return result


def max_blocks_after_reordering(text: str) -> list[int]:
    """Return, for each prefix, the most blocks when it may be rearranged first."""
    counts: dict[str, int] = {}
    result = []
    for char in text:
        counts[char] = counts.get(char, 0) + 1
        result.append(gcd(*counts.values()))
    return result


def max_blocks_large_alphabet(symbols: Sequence[Hashable]) -> list[int]:
    """Return the same answers as max_blocks_per_prefix, for any hashable symbols."""
    # Compare sums of random weights. A wrong answer is possible but very unlikely.
    weight: dict[Hashable, int] = {}
    n = len(symbols)
    total = [0] * (n + 1)  # total[i]: sum of the weights of the first i symbols
    for i, symbol in enumerate(symbols):
        if symbol not in weight:
            weight[symbol] = random.randrange(_PRIME)
        total[i + 1] = (total[i] + weight[symbol]) % _PRIME
    best = [0] * (n + 1)
    for block in range(1, n + 1):
        blocks = 1
        expected = total[block]
        for end in range(block, n + 1, block):
            if total[end] != expected:
                break
            if best[end] == 0:
                best[end] = blocks
            blocks += 1
            expected = (expected + total[block]) % _PRIME
    return best[1:]


class PrefixBlockCounter:
    """Report the largest number of blocks while characters arrive one by one."""

    def __init__(self) -> None:
        self._length = 0
        self._tracker = _MixTracker()
        # _due[e] lists (block length, mix id) pairs to check at length e.
        self._due: dict[int, list[tuple[int, int]]] = {}

    def add(self, char: str) -> int:
        """Append one character and return the answer for the text so far.

        Raise ValueError unless char is a string of exactly one character.
        """
        if not isinstance(char, str) or len(char) != 1:
            raise ValueError("char must be a string of exactly one character")
        self._length += 1
        end = self._length
        mix = self._tracker.add(char)
        shortest = end
        for block, block_mix in self._due.pop(end, []):
            if block_mix == mix:  # still valid, so look at its next end
                self._due.setdefault(end + block, []).append((block, block_mix))
                shortest = min(shortest, block)
        self._due.setdefault(2 * end, []).append((end, mix))
        return end // shortest
