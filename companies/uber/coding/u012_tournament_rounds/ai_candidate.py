"""Single-elimination tournament: simulation, match log, seeding and group play.

Every simulation feeds each round only the survivors of the previous one, so the
total work is linear in the number of players.
"""

from __future__ import annotations

from heapq import nlargest
from itertools import zip_longest
from typing import Callable, NamedTuple, Optional, Sequence

MAX_PLAYERS = 2**17
MAX_RANK = 10**9


class BracketResult(NamedTuple):
    """The champion and every match.

    winner_index is the champion's position in the original list.
    winner_rank is the champion's rank.
    rounds holds one list per round, and each match is (a, b, w): original
    index a met original index b, and original index w won.
    """

    winner_index: int
    winner_rank: int
    rounds: list[list[tuple[int, int, int]]]


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_ranks(ranks: Sequence[int], power_of_two: bool = False) -> None:
    n = len(ranks)
    if n == 0:
        raise ValueError("at least one player is required")
    if not all(_is_int(rank) for rank in ranks):
        raise ValueError("every rank must be an integer")
    if power_of_two and n & (n - 1):
        raise ValueError("the number of players must be a power of two")


def _bracket_sizes(n: int) -> list[int]:
    """Return the size of every round with at least one match, smallest first."""
    if not _is_int(n) or n < 1:
        raise ValueError("n must be a positive integer")
    sizes = []
    while n > 1:
        sizes.append(n)
        n = (n + 1) // 2
    sizes.reverse()
    return sizes


def tournament_rounds(
    ranks: Sequence[int], higher_wins: bool = True, allow_byes: bool = False
) -> list[list[int]]:
    """Return the starting ranks, then the surviving ranks after each round.

    The larger number wins when higher_wins is True, and the smaller number wins
    otherwise. With allow_byes, the last player of an odd-length round advances
    without a match. Raise ValueError for an empty list, a rank that is not an
    integer, or a length that is not a power of two when byes are not allowed.
    """
    _validate_ranks(ranks, power_of_two=not allow_byes)
    pick = max if higher_wins else min
    # A bye is a match against an opponent who always loses.
    bye = -1 if higher_wins else MAX_RANK + 1

    rounds = [list(ranks)]
    while len(rounds[-1]) > 1:
        current = rounds[-1]
        pairs = zip_longest(current[0::2], current[1::2], fillvalue=bye)
        rounds.append([pick(a, b) for a, b in pairs])
    return rounds


def format_rounds(rounds: Sequence[Sequence[int]]) -> str:
    """Return one line per round, with ", " between the ranks."""
    return "\n".join(", ".join(str(rank) for rank in row) for row in rounds)


def _larger_rank_wins(rank_a: int, rank_b: int) -> bool:
    return rank_a > rank_b


def play_bracket(
    ranks: Sequence[int],
    first_wins: Optional[Callable[[int, int], bool]] = None,
) -> BracketResult:
    """Return the champion and every match as a BracketResult.

    first_wins(rank_a, rank_b) says whether the player listed first wins. The
    larger rank wins by default. Raise ValueError when the length is not a power
    of two or a rank is not an integer.
    """
    _validate_ranks(ranks, power_of_two=True)
    rule = first_wins if first_wins is not None else _larger_rank_wins

    alive = list(range(len(ranks)))
    rounds: list[list[tuple[int, int, int]]] = []
    while len(alive) > 1:
        matches = [
            (a, b, a if rule(ranks[a], ranks[b]) else b)
            for a, b in zip(alive[0::2], alive[1::2])
        ]
        rounds.append(matches)
        alive = [winner for _, _, winner in matches]

    champion = alive[0]
    return BracketResult(champion, ranks[champion], rounds)


def _parse_number(token: str) -> int:
    if not (token.isascii() and token.isdigit()):
        raise ValueError(f"not a non-negative decimal integer: {token!r}")
    return int(token)


def solve_text(text: str) -> str:
    """Read n and the n ranks, and return the full printed report.

    The first line is "winner_index winner_rank". Each round then gives its match
    count and one "(a,b,w)" per match. Raise ValueError for malformed input.
    """
    numbers = [_parse_number(token) for token in text.split()]
    if not numbers:
        raise ValueError("the input is empty")
    n, *ranks = numbers
    if n > MAX_PLAYERS:
        raise ValueError("too many players")
    if len(ranks) != n:
        raise ValueError("the number of ranks does not match n")
    if any(rank > MAX_RANK for rank in ranks):
        raise ValueError("a rank is above the limit")

    winner_index, winner_rank, rounds = play_bracket(ranks)
    lines = [f"{winner_index} {winner_rank}"]
    for matches in rounds:
        triples = " ".join(f"({a},{b},{w})" for a, b, w in matches)
        lines.append(f"{len(matches)} {triples}")
    return "\n".join(lines)


def seeding_order(n: int) -> list[int]:
    """Return a starting order of 1..n in which the weakest players leave first.

    Rank 1 is the strongest. The order grows backward from the champion: the
    survivors of a round take the even positions and the losers the odd ones.
    Raise ValueError when n is not a positive integer.
    """
    order = [1]
    for size in _bracket_sizes(n):
        survivors = len(order)
        grown = [0] * size
        grown[0::2] = order
        grown[1::2] = range(survivors + 1, size + 1)
        order = grown
    return order


def balanced_seeding_order(n: int) -> list[int]:
    """Return a starting order of 1..n where the strongest meets the weakest.

    The rule holds in every round: the best remaining rank meets the worst, the
    second best meets the second worst, and so on. In an odd round, rank 1 sits
    at the end of the list and has the bye. Raise ValueError when n is not a
    positive integer.
    """
    order = [1]
    for size in _bracket_sizes(n):
        pair_sum = size + 1
        grown: list[int] = []
        for rank in order[:-1]:
            grown.extend((rank, pair_sum - rank))
        if size % 2 == 0:
            grown.append(size)
        grown.append(1)
        order = grown
    return order


def group_rounds(
    ranks: Sequence[int], group_size: int = 4, advance: int = 2
) -> list[list[int]]:
    """Return the starting ranks, then the surviving ranks after each round.

    Consecutive players form groups of group_size, and the best advance players
    of each group survive in their list order. An earlier player wins a tie. The
    rounds stop when at most advance players remain. Raise ValueError unless
    1 <= advance < group_size, or when the ranks are invalid.
    """
    _validate_ranks(ranks)
    if not 1 <= advance < group_size:
        raise ValueError("advance must be at least 1 and below group_size")

    rounds = [list(ranks)]
    while len(rounds[-1]) > advance:
        current = rounds[-1]
        survivors: list[int] = []
        for start in range(0, len(current), group_size):
            group = current[start : start + group_size]
            best = nlargest(advance, range(len(group)), key=group.__getitem__)
            survivors.extend(group[i] for i in sorted(best))
        rounds.append(survivors)
    return rounds


if __name__ == "__main__":
    print(format_rounds(tournament_rounds([1, 2, 3, 4, 5, 6, 7, 8])))
    print(solve_text("4\n5 1 3 7"))
