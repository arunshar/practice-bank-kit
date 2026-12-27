"""g020: Mahjong winning hand detection.

Tile encoding (see question.md, Assumptions):
    0..8   are ranks 1..9 of suit 0 (characters)
    9..17  are ranks 1..9 of suit 1 (dots)
    18..26 are ranks 1..9 of suit 2 (bamboo)
    27..33 are the seven honor tiles (four winds, three dragons)
Honor tiles can form pairs and triplets but never runs.
Each tile value appears at most 4 times in a legal hand.

The core idea is to work on a 34-slot count array. The smallest tile that is
still present must be used by some group, and the only groups that can contain
it as their smallest member are a pair, a triplet, or a run that starts at it.
That turns a search over subsets into a short branch over at most three choices.
"""

from __future__ import annotations

from functools import lru_cache
from typing import List, Sequence, Tuple

NUM_TILE_TYPES = 34
NUM_SUITED = 27
MAX_COPIES = 4

# Terminals (rank 1 and rank 9 of each suit) plus all seven honors.
ORPHAN_TILES: Tuple[int, ...] = (0, 8, 9, 17, 18, 26) + tuple(range(27, 34))


def _counts(tiles: Sequence[int]) -> List[int]:
    """Validate the tiles and return a 34-slot frequency array."""
    counts = [0] * NUM_TILE_TYPES
    for t in tiles:
        if not isinstance(t, int) or not 0 <= t < NUM_TILE_TYPES:
            raise ValueError(f"tile value out of range: {t!r}")
        counts[t] += 1
        if counts[t] > MAX_COPIES:
            raise ValueError(f"tile {t} appears more than {MAX_COPIES} times")
    return counts


def _can_start_run(t: int) -> bool:
    """A run t, t+1, t+2 needs a suited tile with rank at most 7."""
    return t < NUM_SUITED and t % 9 <= 6


def _decompose(counts: List[int], start: int, melds_left: int, need_pair: bool) -> bool:
    """Backtracking core for an exact decomposition.

    counts is mutated in place and always restored before returning.
    start is a lower bound on the smallest index with a nonzero count.
    """
    i = start
    while i < NUM_TILE_TYPES and counts[i] == 0:
        i += 1
    if i == NUM_TILE_TYPES:
        return melds_left == 0 and not need_pair

    # Option 1: the smallest tile is the pair.
    if need_pair and counts[i] >= 2:
        counts[i] -= 2
        ok = _decompose(counts, i, melds_left, False)
        counts[i] += 2
        if ok:
            return True

    if melds_left == 0:
        return False

    # Option 2: the smallest tile starts a triplet.
    if counts[i] >= 3:
        counts[i] -= 3
        ok = _decompose(counts, i, melds_left - 1, need_pair)
        counts[i] += 3
        if ok:
            return True

    # Option 3: the smallest tile starts a run in its suit.
    if _can_start_run(i) and counts[i + 1] > 0 and counts[i + 2] > 0:
        counts[i] -= 1
        counts[i + 1] -= 1
        counts[i + 2] -= 1
        ok = _decompose(counts, i, melds_left - 1, need_pair)
        counts[i] += 1
        counts[i + 1] += 1
        counts[i + 2] += 1
        if ok:
            return True

    return False


def is_standard_win(tiles: Sequence[int], melds: int = 4) -> bool:
    """Base problem: exactly one pair plus `melds` melds, using every tile.

    With the default melds=4 the hand must hold 14 tiles.
    """
    if melds < 0 or len(tiles) != 3 * melds + 2:
        return False
    counts = _counts(tiles)
    return _decompose(counts, 0, melds, True)


def has_pair_and_melds_subset(tiles: Sequence[int], melds: int = 2) -> bool:
    """Variant: some subset of the tiles forms one pair plus `melds` melds.

    The remaining tiles are ignored. With 14 tiles and melds=2 this checks
    whether 8 of the 14 tiles form a valid small hand.
    """
    if melds < 0 or len(tiles) < 3 * melds + 2:
        return False
    counts = _counts(tiles)

    @lru_cache(maxsize=None)
    def go(state: Tuple[int, ...], melds_left: int, need_pair: bool) -> bool:
        if melds_left == 0 and not need_pair:
            return True
        i = 0
        while i < NUM_TILE_TYPES and state[i] == 0:
            i += 1
        if i == NUM_TILE_TYPES:
            return False
        c = list(state)
        # Option 0: drop one copy of the smallest tile (it is left over).
        c[i] -= 1
        if go(tuple(c), melds_left, need_pair):
            return True
        c[i] += 1
        if need_pair and c[i] >= 2:
            c[i] -= 2
            if go(tuple(c), melds_left, False):
                return True
            c[i] += 2
        if melds_left > 0 and c[i] >= 3:
            c[i] -= 3
            if go(tuple(c), melds_left - 1, need_pair):
                return True
            c[i] += 3
        if melds_left > 0 and _can_start_run(i) and c[i + 1] > 0 and c[i + 2] > 0:
            c[i] -= 1
            c[i + 1] -= 1
            c[i + 2] -= 1
            if go(tuple(c), melds_left - 1, need_pair):
                return True
        return False

    return go(tuple(counts), melds, True)


def is_seven_pairs(tiles: Sequence[int], allow_duplicate_pairs: bool = False) -> bool:
    """Follow-up: seven pairs.

    By default the seven pairs must be seven different tile values, so four
    copies of one tile do not count as two pairs. Set allow_duplicate_pairs
    to accept them.
    """
    if len(tiles) != 14:
        return False
    counts = _counts(tiles)
    if allow_duplicate_pairs:
        return all(c % 2 == 0 for c in counts)
    return sum(1 for c in counts if c == 2) == 7


def is_thirteen_orphans(tiles: Sequence[int]) -> bool:
    """Follow-up: one of each of the 13 orphan tiles plus one extra orphan."""
    if len(tiles) != 14:
        return False
    counts = _counts(tiles)
    if any(counts[t] for t in range(NUM_TILE_TYPES) if t not in ORPHAN_TILES):
        return False
    return all(counts[t] >= 1 for t in ORPHAN_TILES)


def is_winning_hand(tiles: Sequence[int], special_hands: bool = True) -> bool:
    """Full check: the standard shape, or a special hand when enabled."""
    if len(tiles) != 14:
        return False
    if is_standard_win(tiles, 4):
        return True
    return special_hands and (is_seven_pairs(tiles) or is_thirteen_orphans(tiles))


def winning_tiles(hand13: Sequence[int], special_hands: bool = True) -> List[int]:
    """Extra follow-up: list every tile that completes a 13-tile hand.

    A tile is skipped if the hand already holds all four copies of it.
    """
    if len(hand13) != 13:
        raise ValueError("a waiting hand must hold 13 tiles")
    counts = _counts(hand13)
    out: List[int] = []
    for t in range(NUM_TILE_TYPES):
        if counts[t] == MAX_COPIES:
            continue
        if is_winning_hand(list(hand13) + [t], special_hands):
            out.append(t)
    return out


def tile(suit: str, rank: int = 0) -> int:
    """Helper for readable tests: tile('m', 3) is 3 of characters.

    Suits are 'm' (characters), 'p' (dots), 's' (bamboo). Honors use 'z'
    with rank 1..7 (east, south, west, north, white, green, red).
    """
    if suit == "z":
        if not 1 <= rank <= 7:
            raise ValueError("honor rank must be 1..7")
        return 26 + rank
    base = {"m": 0, "p": 9, "s": 18}[suit]
    if not 1 <= rank <= 9:
        raise ValueError("suited rank must be 1..9")
    return base + rank - 1


def parse(hand: str) -> List[int]:
    """Parse compact notation such as '123m456p789s11z' into tile values."""
    out: List[int] = []
    digits: List[int] = []
    for ch in hand:
        if ch.isdigit():
            digits.append(int(ch))
        elif ch in "mpsz":
            out.extend(tile(ch, d) for d in digits)
            digits = []
        elif not ch.isspace():
            raise ValueError(f"bad character {ch!r}")
    if digits:
        raise ValueError("digits without a suit letter")
    return out
