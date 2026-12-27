"""Heap-based byte tokenizer with budgeted token count estimators.

The tokenizer keeps the live tokens in a doubly linked list and the possible
merges in a priority queue, so it avoids rescanning the text after each merge.
The estimators treat the tokenizer as a black box and sample slices of the text.
"""

import heapq
import math
import random
from typing import Callable, Iterator, Optional, Sequence

NUM_BYTES = 256
DEFAULT_PIECE_SIZE = 256
REMOVED = -1

Tokenize = Callable[[str], Sequence[int]]


def _encode(text: str) -> bytes:
    if not isinstance(text, str):
        raise TypeError("text must be a str")
    return text.encode("utf-8")


class ByteTokenizer:
    """Byte-level tokenizer driven by an ordered list of merges.

    Ids 0 to 255 are single bytes, and `merges[k]` creates the id 256 + k.
    Raise ValueError when the merge list is malformed.
    """

    def __init__(self, merges: Sequence[tuple[int, int]]) -> None:
        self._pairs: list[tuple[int, int]] = []
        self._table: dict[tuple[int, int], int] = {}
        self._adjacent: set[tuple[int, int]] = set()
        first_byte = list(range(NUM_BYTES))
        last_byte = list(range(NUM_BYTES))

        for index, entry in enumerate(merges):
            if not isinstance(entry, (tuple, list)) or len(entry) != 2:
                raise ValueError(f"merge {index} must be a pair, got {entry!r}")
            left, right = entry
            new_id = NUM_BYTES + index
            for part in (left, right):
                if type(part) is not int or not 0 <= part < new_id:
                    raise ValueError(f"merge {index} refers to an invalid id: {part!r}")
            if (left, right) in self._table:
                raise ValueError(f"merge {index} is a duplicate of ({left}, {right})")

            self._table[(left, right)] = new_id
            self._pairs.append((left, right))
            self._adjacent.add((last_byte[left], first_byte[right]))
            first_byte.append(first_byte[left])
            last_byte.append(last_byte[right])

    def tokenize(self, text: str) -> list[int]:
        """Return the ids of `text`, applying the earliest merge first.

        Raise TypeError when `text` is not a str.
        """
        ids = list(_encode(text))
        n = len(ids)
        next_slot = list(range(1, n + 1))
        prev_slot = list(range(-1, n - 1))
        queue: list[tuple[int, int]] = []

        def push(left: int, right: int) -> None:
            new_id = self._table.get((ids[left], ids[right]))
            if new_id is not None:
                heapq.heappush(queue, (new_id, left))

        for slot in range(n - 1):
            push(slot, slot + 1)

        while queue:
            new_id, left = heapq.heappop(queue)
            right = next_slot[left]
            if ids[left] == REMOVED or right == n:
                continue

            ids[left] = new_id
            ids[right] = REMOVED
            after = next_slot[right]
            next_slot[left] = after
            if after < n:
                prev_slot[after] = left
                push(left, after)
            before = prev_slot[left]
            if before >= 0:
                push(before, left)

        return [token for token in ids if token != REMOVED]

    def decode(self, ids: Sequence[int]) -> bytes:
        """Return the bytes behind `ids`. Raise ValueError for an unknown id."""
        vocab_size = NUM_BYTES + len(self._pairs)
        output = bytearray()
        for token in ids:
            if type(token) is not int or not 0 <= token < vocab_size:
                raise ValueError(f"unknown token id: {token!r}")
            stack = [token]
            while stack:
                current = stack.pop()
                if current < NUM_BYTES:
                    output.append(current)
                else:
                    left, right = self._pairs[current - NUM_BYTES]
                    stack.extend((right, left))
        return bytes(output)

    def safe_cuts(self, text: str) -> list[int]:
        """Return the byte offsets that no token of the vocabulary can span.

        Raise TypeError when `text` is not a str.
        """
        data = _encode(text)
        return [
            offset
            for offset, pair in enumerate(zip(data, data[1:]), start=1)
            if pair not in self._adjacent
        ]


def _validate(budget: int, piece_size: int, min_piece: int = 1) -> None:
    if type(budget) is not int or budget < 1:
        raise ValueError("budget must be an int of at least 1")
    if type(piece_size) is not int or piece_size < min_piece:
        raise ValueError(f"piece_size must be an int of at least {min_piece}")


def _stratified_blocks(
    length: int, size: int, picks: int, rng: random.Random
) -> Iterator[tuple[int, int, int]]:
    """Split the text into `picks` runs of blocks and draw one block from each.

    Yield (start, end, weight), where weight is the number of characters in the run.
    """
    blocks = math.ceil(length / size)
    for run in range(picks):
        low = run * blocks // picks
        high = (run + 1) * blocks // picks
        start = rng.randrange(low, high) * size
        weight = min(high * size, length) - low * size
        yield start, min(start + size, length), weight


def estimate_token_count(
    text: str,
    tokenize: Tokenize,
    budget: int,
    piece_size: int = DEFAULT_PIECE_SIZE,
    rng: Optional[random.Random] = None,
) -> int:
    """Estimate len(tokenize(text)) while sending at most `budget` characters.

    The result is exact when the text fits in the budget.
    """
    _validate(budget, piece_size)
    if not text:
        return 0
    if len(text) <= budget:
        return len(tokenize(text))

    rng = rng or random.Random()
    size = min(piece_size, budget)
    picks = budget // size
    total = 0.0
    for start, end, weight in _stratified_blocks(len(text), size, picks, rng):
        total += weight * len(tokenize(text[start:end])) / (end - start)
    return max(1, round(total))


def estimate_token_count_corrected(
    text: str,
    tokenize: Tokenize,
    budget: int,
    piece_size: int = DEFAULT_PIECE_SIZE,
    rng: Optional[random.Random] = None,
) -> int:
    """Estimate the token count and remove the extra tokens caused by cutting.

    Each sampled block is also tokenized as two halves. The difference measures
    how many tokens one cut adds, and that amount is subtracted from the block.
    """
    _validate(budget, piece_size, min_piece=2)
    if not text:
        return 0
    if len(text) <= budget:
        return len(tokenize(text))
    if budget < 4:
        raise ValueError("budget must be at least 4 when the text does not fit")

    rng = rng or random.Random()
    size = min(piece_size, budget // 2)
    picks = budget // size
    total = 0.0
    for start, end, weight in _stratified_blocks(len(text), size, picks, rng):
        whole = len(tokenize(text[start:end]))
        cut_cost = 0
        if end - start > 1:
            middle = (start + end) // 2
            left = len(tokenize(text[start:middle]))
            right = len(tokenize(text[middle:end]))
            cut_cost = left + right - whole
        total += weight * (whole - cut_cost) / (end - start)
    return max(1, round(total))


def estimate_with_error(
    text: str,
    tokenize: Tokenize,
    budget: int,
    piece_size: int = DEFAULT_PIECE_SIZE,
    rng: Optional[random.Random] = None,
) -> tuple[float, float]:
    """Return (estimate, standard error) from a simple random sample of slices.

    The error is 0.0 when the text fits in the budget. Raise ValueError when the
    text does not fit and the budget covers fewer than two slices.
    """
    _validate(budget, piece_size)
    if not text:
        return 0.0, 0.0
    if len(text) <= budget:
        return float(len(tokenize(text))), 0.0
    picks = budget // piece_size
    if picks < 2:
        raise ValueError("budget must cover at least two slices")

    rng = rng or random.Random()
    blocks = math.ceil(len(text) / piece_size)
    samples: list[tuple[int, int]] = []
    for block in rng.sample(range(blocks), picks):
        piece = text[block * piece_size : (block + 1) * piece_size]
        samples.append((len(piece), len(tokenize(piece))))

    rate = sum(count / size for size, count in samples) / picks
    variance = sum((count - rate * size) ** 2 for size, count in samples) / (picks - 1)
    error = blocks * math.sqrt((1 - picks / blocks) * variance / picks)
    return rate * len(text), error
