"""u012: Single-elimination tournament rounds."""

from __future__ import annotations

from heapq import nlargest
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


def _check_ranks(ranks: Sequence[int]) -> None:
    if len(ranks) == 0:
        raise ValueError("at least one player is required")
    for rank in ranks:
        if not isinstance(rank, int) or isinstance(rank, bool):
            raise ValueError("every rank must be an integer")


def _check_power_of_two(n: int) -> None:
    # A power of two has one set bit, so n & (n - 1) clears it to zero.
    if n < 1 or n & (n - 1):
        raise ValueError("the number of players must be a power of two")


def _check_player_count(n: int) -> None:
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("n must be a positive integer")


def tournament_rounds(
    ranks: Sequence[int], higher_wins: bool = True, allow_byes: bool = False
) -> list[list[int]]:
    """Return the starting ranks, then the surviving ranks after each round.

    Neighbors play in every round, and the last list holds one rank. The larger
    number wins when higher_wins is True, and the smaller number wins otherwise.
    With allow_byes, any positive length is legal, and the last player of an
    odd-length round advances without a match. Otherwise raise ValueError when
    the length is not a power of two. Raise ValueError for an empty list or a
    rank that is not an integer. The input is not changed.
    """
    _check_ranks(ranks)
    if not allow_byes:
        _check_power_of_two(len(ranks))
    better = max if higher_wins else min
    current = list(ranks)
    rounds = [current]
    while len(current) > 1:
        # The slice has one element when the last player has a bye.
        current = [better(current[i : i + 2]) for i in range(0, len(current), 2)]
        rounds.append(current)
    return rounds


def format_rounds(rounds: Sequence[Sequence[int]]) -> str:
    """Return one line per round, with the ranks separated by a comma and a space.

    There is no newline after the last line.
    """
    return "\n".join(", ".join(map(str, survivors)) for survivors in rounds)


def play_bracket(
    ranks: Sequence[int],
    first_wins: Optional[Callable[[int, int], bool]] = None,
) -> BracketResult:
    """Return the champion and every match as a BracketResult.

    first_wins(rank_a, rank_b) says whether the player listed first wins. The
    default rule is that the larger number wins and that the first player wins
    a tie. Raise ValueError when the length is not a power of two or a rank is
    not an integer.
    """
    _check_ranks(ranks)
    _check_power_of_two(len(ranks))
    if first_wins is None:
        first_wins = lambda rank_a, rank_b: rank_a >= rank_b  # noqa: E731

    # Carry original indices, because a rank alone cannot identify a player.
    alive = list(range(len(ranks)))
    rounds: list[list[tuple[int, int, int]]] = []
    while len(alive) > 1:
        matches = []
        for i in range(0, len(alive), 2):
            a, b = alive[i], alive[i + 1]
            matches.append((a, b, a if first_wins(ranks[a], ranks[b]) else b))
        rounds.append(matches)
        alive = [winner for _, _, winner in matches]
    return BracketResult(alive[0], ranks[alive[0]], rounds)


def _parse_number(token: str) -> int:
    # int() also accepts "1_0", "+5" and non-ASCII digits, so check first.
    if not all("0" <= ch <= "9" for ch in token):
        raise ValueError(f"not a non-negative decimal integer: {token!r}")
    return int(token)


def solve_text(text: str) -> str:
    """Return the full printed report for the text input form.

    The input is n and then n ranks, separated by whitespace. The first output
    line is "winner_index winner_rank". Each round then gives one line: the
    match count, followed by one "(a,b,w)" per match, separated by spaces.
    There is no newline at the end. Raise ValueError for malformed input, for
    a wrong number of ranks, or for a value outside the stated limits.
    """
    numbers = [_parse_number(token) for token in text.split()]
    if not numbers:
        raise ValueError("the input is empty")
    n, ranks = numbers[0], numbers[1:]
    if n > MAX_PLAYERS:
        raise ValueError("too many players")
    if len(ranks) != n:
        raise ValueError("the number of ranks does not match n")
    if any(rank > MAX_RANK for rank in ranks):
        raise ValueError("a rank is above the limit")
    result = play_bracket(ranks)
    lines = [f"{result.winner_index} {result.winner_rank}"]
    for matches in result.rounds:
        triples = [f"({a},{b},{w})" for a, b, w in matches]
        lines.append(" ".join([str(len(matches)), *triples]))
    return "\n".join(lines)


def _round_sizes(n: int) -> list[int]:
    """Return the player counts of the rounds, from 1 up to n."""
    sizes = [n]
    while sizes[-1] > 1:
        sizes.append((sizes[-1] + 1) // 2)
    return sizes[::-1]


def seeding_order(n: int) -> list[int]:
    """Return a starting order of the ranks 1..n, where rank 1 is the strongest.

    Neighbors play, the smaller number wins, and the last player of an
    odd-length round has a bye. When m players remain, the next survivors must
    be exactly the ranks 1..ceil(m / 2). Any order with this property is
    correct. Raise ValueError when n is not a positive integer.
    """
    _check_player_count(n)
    order = [1]
    for size in _round_sizes(n)[1:]:
        grown = [0] * size
        grown[0::2] = order  # Survivors of this round, in their known order.
        grown[1::2] = range(size, len(order), -1)  # Losers, weakest first.
        order = grown
    return order


def balanced_seeding_order(n: int) -> list[int]:
    """Return a starting order of 1..n that gives stronger seeds easier matches.

    The match rules are those of seeding_order. When m players remain and m is
    even, rank r must meet rank m + 1 - r. When m is odd, rank 1 must have the
    bye, and every other rank r must meet rank m + 2 - r. Any order with this
    property is correct. Raise ValueError when n is not a positive integer.
    """
    _check_player_count(n)
    order = [1]
    for size in _round_sizes(n)[1:]:
        pair_sum = 2 * len(order) + 1
        grown = []
        for seed in order[:-1]:
            grown += [seed, pair_sum - seed]
        # Seed 1 stays last at every level, which is where a bye falls.
        if size % 2 == 0:
            grown.append(size)
        grown.append(1)
        order = grown
    return order


def group_rounds(
    ranks: Sequence[int], group_size: int = 4, advance: int = 2
) -> list[list[int]]:
    """Return the starting ranks, then the surviving ranks after each round.

    Consecutive players form groups of group_size, and the last group may be
    smaller. The advance largest ranks of each group survive and keep their
    relative order. On a tie, the player listed earlier survives. A group with
    at most advance players survives whole. Stop when at most advance players
    remain. Raise ValueError unless 1 <= advance < group_size, for an empty
    list, or for a rank that is not an integer.
    """
    _check_ranks(ranks)
    if not 1 <= advance < group_size:
        raise ValueError("advance must be at least 1 and below group_size")
    current = list(ranks)
    rounds = [current]
    while len(current) > advance:
        survivors: list[int] = []
        for start in range(0, len(current), group_size):
            positions = range(start, min(start + group_size, len(current)))
            # nlargest is stable, so an earlier position wins a tie.
            best = nlargest(advance, positions, key=current.__getitem__)
            survivors.extend(current[p] for p in sorted(best))
        current = survivors
        rounds.append(current)
    return rounds


if __name__ == "__main__":
    print(format_rounds(tournament_rounds([1, 2, 3, 4, 5, 6, 7, 8])))
    print(solve_text("4\n5 1 3 7"))
