"""Byte tokenizer with ranked merges, plus token count estimates under a budget."""

import heapq
import math
import random
from typing import Callable, Optional, Sequence

DEFAULT_PIECE_SIZE = 256


def _utf8(text: str) -> bytes:
    if not isinstance(text, str):
        raise TypeError("text must be a str")
    return text.encode("utf-8")


class ByteTokenizer:
    """Tokenizer whose ids 0 to 255 are single bytes and whose later ids are merges.

    `merges[k]` is a pair of existing ids, and joining that pair makes id 256 + k.
    Raise ValueError when an entry is not a pair of ints, when an id does not
    exist yet at that point of the list, or when a pair appears twice.
    """

    def __init__(self, merges: Sequence[tuple[int, int]]) -> None:
        self._merges: list[tuple[int, int]] = []
        self._new_id: dict[tuple[int, int], int] = {}
        for k, entry in enumerate(merges):
            if not isinstance(entry, (tuple, list)) or len(entry) != 2:
                raise ValueError(f"merge {k} is not a pair: {entry!r}")
            pair = (entry[0], entry[1])
            for part in pair:
                if type(part) is not int or not 0 <= part < 256 + k:
                    raise ValueError(f"merge {k} uses an unknown id: {part!r}")
            if pair in self._new_id:
                raise ValueError(f"merge {k} repeats the pair {pair}")
            self._new_id[pair] = 256 + k
            self._merges.append(pair)

        # Byte pairs that stand side by side inside at least one token. A merge
        # adds only one new inner pair: last byte of left, first byte of right.
        first = list(range(256))
        last = list(range(256))
        self._inner_pairs: set[tuple[int, int]] = set()
        for left, right in self._merges:
            self._inner_pairs.add((last[left], first[right]))
            first.append(first[left])
            last.append(last[right])

    def tokenize(self, text: str) -> list[int]:
        """Return exactly the ids that the reference tokenizer returns for `text`.

        Raise TypeError when `text` is not a str.
        """
        ids = list(_utf8(text))
        n = len(ids)
        new_id = self._new_id
        # Linked list over the original positions. A merged token keeps the
        # index of its left part, so index order stays left-to-right order.
        following = list(range(1, n + 1))  # n means "no right neighbor"
        previous = list(range(-1, n - 1))  # -1 means "no left neighbor"
        dead = -1

        heap: list[tuple[int, int]] = []
        for i in range(n - 1):
            candidate = new_id.get((ids[i], ids[i + 1]))
            if candidate is not None:
                heap.append((candidate, i))
        heapq.heapify(heap)

        while heap:
            merged, i = heapq.heappop(heap)
            j = following[i]
            # Skip an entry that no longer describes the live pair at i.
            # A dead slot holds -1, and no pair in the table contains -1.
            if j == n or new_id.get((ids[i], ids[j])) != merged:
                continue
            ids[i] = merged
            ids[j] = dead
            after = following[j]
            following[i] = after
            if after < n:
                previous[after] = i
                candidate = new_id.get((merged, ids[after]))
                if candidate is not None:
                    heapq.heappush(heap, (candidate, i))
            before = previous[i]
            if before >= 0:
                candidate = new_id.get((ids[before], merged))
                if candidate is not None:
                    heapq.heappush(heap, (candidate, before))
        return [token for token in ids if token != dead]

    def decode(self, ids: Sequence[int]) -> bytes:
        """Return the bytes that `ids` stand for.

        Raise ValueError when an id is not an int or does not exist.
        """
        limit = 256 + len(self._merges)
        out = bytearray()
        for token in ids:
            if type(token) is not int or not 0 <= token < limit:
                raise ValueError(f"unknown token id: {token!r}")
            stack = [token]  # explicit stack, because merges can nest deeply
            while stack:
                top = stack.pop()
                if top < 256:
                    out.append(top)
                else:
                    left, right = self._merges[top - 256]
                    stack.append(right)
                    stack.append(left)
        return bytes(out)

    def safe_cuts(self, text: str) -> list[int]:
        """Return, in increasing order, the safe offsets in the UTF-8 bytes of `text`.

        Offset i, with 0 < i < number of bytes, is safe when no token of the
        vocabulary holds byte i - 1 and byte i of the text side by side.
        Raise TypeError when `text` is not a str.
        """
        data = _utf8(text)
        return [
            i
            for i in range(1, len(data))
            if (data[i - 1], data[i]) not in self._inner_pairs
        ]


def _check_sizes(budget: int, piece_size: int, smallest_piece: int = 1) -> None:
    if type(budget) is not int or budget < 1:
        raise ValueError("budget must be an int of at least 1")
    if type(piece_size) is not int or piece_size < smallest_piece:
        raise ValueError(f"piece_size must be an int of at least {smallest_piece}")


def _one_block_per_stratum(
    length: int, size: int, picks: int, rng: random.Random
) -> list[tuple[int, int, int]]:
    """Cut [0, length) into blocks, group them into `picks` runs, draw one per run.

    Each result is (block start, block end, characters in the whole run).
    """
    blocks = math.ceil(length / size)
    chosen = []
    for s in range(picks):
        low = s * blocks // picks
        high = (s + 1) * blocks // picks
        block = rng.randrange(low, high)
        run_chars = min(high * size, length) - low * size
        chosen.append((block * size, min((block + 1) * size, length), run_chars))
    return chosen


def estimate_token_count(
    text: str,
    tokenize: Callable[[str], Sequence[int]],
    budget: int,
    piece_size: int = DEFAULT_PIECE_SIZE,
    rng: Optional[random.Random] = None,
) -> int:
    """Return an estimate of len(tokenize(text)) as an int.

    All calls to `tokenize` together receive at most `budget` characters. When
    the whole text fits in the budget, the result is exact. Otherwise each call
    receives a slice of `text` with at most `piece_size` characters.
    Raise ValueError when `budget` or `piece_size` is not an int of at least 1.
    """
    _check_sizes(budget, piece_size)
    if not text:
        return 0
    if len(text) <= budget:
        return len(tokenize(text))
    rng = rng or random.Random()
    size = min(piece_size, budget)
    total = 0.0
    for start, end, run_chars in _one_block_per_stratum(
        len(text), size, budget // size, rng
    ):
        total += run_chars * len(tokenize(text[start:end])) / (end - start)
    return max(1, round(total))


def estimate_token_count_corrected(
    text: str,
    tokenize: Callable[[str], Sequence[int]],
    budget: int,
    piece_size: int = DEFAULT_PIECE_SIZE,
    rng: Optional[random.Random] = None,
) -> int:
    """Return an estimate like estimate_token_count, without the cutting error.

    The estimate removes the average number of extra tokens that one cut adds.
    The budget rule, the exact case and the limit per call stay the same.
    Raise ValueError when `piece_size` is below 2, when `budget` is below 1, or
    when the text does not fit and `budget` is below 4.
    """
    _check_sizes(budget, piece_size, smallest_piece=2)
    if not text:
        return 0
    if len(text) <= budget:
        return len(tokenize(text))
    if budget < 4:
        raise ValueError("budget must be at least 4 when the text does not fit")
    rng = rng or random.Random()
    size = min(piece_size, budget // 2)  # every character is tokenized twice
    total = 0.0
    for start, end, run_chars in _one_block_per_stratum(
        len(text), size, budget // (2 * size), rng
    ):
        whole = len(tokenize(text[start:end]))
        middle = (start + end) // 2
        cut_cost = 0
        if start < middle:  # a block of one character has no inner cut
            halves = len(tokenize(text[start:middle])) + len(tokenize(text[middle:end]))
            cut_cost = halves - whole
        total += run_chars * (whole - cut_cost) / (end - start)
    return max(1, round(total))


def estimate_with_error(
    text: str,
    tokenize: Callable[[str], Sequence[int]],
    budget: int,
    piece_size: int = DEFAULT_PIECE_SIZE,
    rng: Optional[random.Random] = None,
) -> tuple[float, float]:
    """Return (estimate, standard error) for len(tokenize(text)).

    When the whole text fits in the budget, return (exact count, 0.0). Otherwise
    cut the text into consecutive slices of `piece_size` characters, where the
    last one may be shorter, and tokenize budget // piece_size different slices
    drawn at random. question.md gives both formulas.
    Raise ValueError when `budget` or `piece_size` is not an int of at least 1,
    or when the text does not fit and `budget` is below 2 * `piece_size`.
    """
    _check_sizes(budget, piece_size)
    if len(text) <= budget:
        return (float(len(tokenize(text))) if text else 0.0, 0.0)
    picks = budget // piece_size
    if picks < 2:
        raise ValueError("the budget must cover at least two slices")
    rng = rng or random.Random()
    blocks = math.ceil(len(text) / piece_size)
    sizes = []
    counts = []
    for block in rng.sample(range(blocks), picks):
        piece = text[block * piece_size : (block + 1) * piece_size]
        sizes.append(len(piece))
        counts.append(len(tokenize(piece)))
    rate = sum(counts) / sum(sizes)
    # Spread of the counts around the common rate, with the finite population
    # correction because blocks are drawn without replacement.
    spread = sum((c - rate * s) ** 2 for c, s in zip(counts, sizes)) / (picks - 1)
    error = blocks * math.sqrt((1 - picks / blocks) * spread / picks)
    return rate * len(text), error
