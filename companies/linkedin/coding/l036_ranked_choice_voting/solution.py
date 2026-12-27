"""l036: ranked-choice voting, also called instant runoff."""

from collections import abc
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

Ranking = Sequence[str]


class RoundRecord(NamedTuple):
    """One round of the count.

    tallies maps each candidate still in the race to its votes, in list order.
    eliminated is the candidate who leaves after this round, or None.
    winner is the candidate who wins in this round, or None.
    """

    tallies: Dict[str, int]
    eliminated: Optional[str]
    winner: Optional[str]


def _check_candidates(candidates: Sequence[str]) -> None:
    is_list = isinstance(candidates, abc.Sequence) and not isinstance(candidates, str)
    if not is_list or not candidates:
        raise ValueError("candidates must be a non-empty list of names")
    for name in candidates:
        if not isinstance(name, str) or not name:
            raise ValueError("each candidate must be a non-empty string")
    if len(set(candidates)) != len(candidates):
        raise ValueError("candidate names must be distinct")


def _check_ranking(ranking: Ranking, known: Dict[str, int]) -> None:
    if isinstance(ranking, str) or not isinstance(ranking, abc.Sequence):
        raise ValueError("a ballot must be a list of names")
    for name in ranking:
        if not isinstance(name, str) or name not in known:
            raise ValueError(f"unknown candidate on a ballot: {name!r}")
    if len(set(ranking)) != len(ranking):
        raise ValueError("a ballot names a candidate twice")


class _Count:
    """The state of a count: who is in the race and which ballots each one holds."""

    def __init__(
        self, candidates: Sequence[str], groups: Sequence[Tuple[Ranking, int]]
    ) -> None:
        _check_candidates(candidates)
        # Votes per remaining candidate. The dict keeps the list order.
        self.tally: Dict[str, int] = {name: 0 for name in candidates}
        # Indices of the ballot groups that each remaining candidate holds.
        self._pile: Dict[str, List[int]] = {name: [] for name in candidates}
        self._rankings: List[Ranking] = []
        self._weights: List[int] = []
        # Position on each ballot of the choice that counts now.
        self._position: List[int] = []
        self.active = 0  # ballots that count in this round
        self.submitted = 0  # all ballots, including empty ones

        for ranking, weight in groups:
            _check_ranking(ranking, self.tally)
            self._rankings.append(ranking)
            self._weights.append(weight)
            self._position.append(0)
            self.submitted += weight
            self._place(len(self._rankings) - 1)

    def _place(self, ballot: int) -> None:
        """Give the ballot to its next remaining choice, or set it aside."""
        ranking = self._rankings[ballot]
        position = self._position[ballot]
        while position < len(ranking) and ranking[position] not in self.tally:
            position += 1
        self._position[ballot] = position
        if position < len(ranking):
            name = ranking[position]
            self._pile[name].append(ballot)
            self.tally[name] += self._weights[ballot]
            self.active += self._weights[ballot]

    def remove(self, names: Sequence[str]) -> None:
        """Take the names out of the race together, then move their ballots."""
        for name in names:
            self.active -= self.tally.pop(name)
        for name in names:
            for ballot in self._pile.pop(name):
                self._place(ballot)

    def drop_candidates_without_votes(self) -> None:
        """Take out everyone with no votes. No ballot moves, so no tally changes."""
        # A new dict matters here. Iterating over a dict also walks past the
        # slots of deleted keys, so popping would leave later scans slow.
        self.tally = {name: votes for name, votes in self.tally.items() if votes}

    def majority(self, total: int, half_is_enough: bool = False) -> Optional[str]:
        """The candidate with more than half of total, if there is one.

        With half_is_enough, exactly half also counts.
        """
        # max keeps the first maximum it meets, so the first listed wins a split.
        leader = max(self.tally, key=self.tally.__getitem__)
        doubled = 2 * self.tally[leader]
        if doubled > total or (half_is_enough and doubled == total):
            return leader
        return None

    def last_place(self) -> str:
        """The candidate with the fewest votes. The latest one listed loses a tie."""
        # min keeps the first minimum it meets, so walk the list backward.
        return min(reversed(self.tally), key=self.tally.__getitem__)


def _single(ballots: Sequence[Ranking]) -> List[Tuple[Ranking, int]]:
    return [(ranking, 1) for ranking in ballots]


def _find_winner(
    count: _Count, use_all_ballots: bool, half_is_enough: bool = False
) -> Optional[str]:
    if count.active == 0:
        return None
    count.drop_candidates_without_votes()
    while True:
        total = count.submitted if use_all_ballots else count.active
        winner = count.majority(total, half_is_enough)
        if winner is not None:
            return winner
        if len(count.tally) == 1:
            return None  # only possible when set-aside ballots stay in the total
        count.remove([count.last_place()])


def instant_runoff(preferences: Sequence[Ranking]) -> str:
    """Return the winner of the count when every ballot ranks every candidate.

    A winner needs more than half of the ballots. The candidate with the fewest
    votes leaves, and the name that sorts last loses a tie. Invalid input,
    including no ballots, raises ValueError.
    """
    is_list = isinstance(preferences, abc.Sequence) and not isinstance(preferences, str)
    if not is_list or not preferences:
        raise ValueError("preferences must be a non-empty list of ballots")
    first = preferences[0]
    _check_candidates(first)
    for ranking in preferences:
        # _Count rejects unknown and repeated names, so the length settles the rest.
        if not isinstance(ranking, abc.Sequence) or len(ranking) != len(first):
            raise ValueError("every ballot must rank every candidate")
    count = _Count(sorted(first), _single(preferences))
    winner = _find_winner(count, False)
    assert winner is not None  # full ballots never run out
    return winner


def winner_with_at_least_half(
    candidates: Sequence[str], ballots: Sequence[Ranking]
) -> Optional[str]:
    """Return the winner when half or more of the counting ballots is enough.

    Otherwise the rules are those of instant_runoff_winner, and the first listed
    wins when two candidates hold exactly half.
    """
    return _find_winner(_Count(candidates, _single(ballots)), False, True)


def instant_runoff_winner(
    candidates: Sequence[str], ballots: Sequence[Ranking]
) -> Optional[str]:
    """Return the winner of the count, or None when no ballot names anyone.

    A winner needs more than half of the ballots that count in a round. The
    candidate with the fewest votes leaves, and the latest listed loses a tie.
    Invalid input raises ValueError.
    """
    return _find_winner(_Count(candidates, _single(ballots)), False)


def instant_runoff_rounds(
    candidates: Sequence[str], ballots: Sequence[Ranking]
) -> List[RoundRecord]:
    """Return one RoundRecord per round, in order, ending with the winning round.

    The rules are those of instant_runoff_winner. Candidates with no votes
    appear in the tallies. Return [] when no ballot names anyone.
    """
    count = _Count(candidates, _single(ballots))
    records: List[RoundRecord] = []
    if count.active == 0:
        return records
    while True:
        tallies = dict(count.tally)
        winner = count.majority(count.active)
        if winner is not None:
            records.append(RoundRecord(tallies, None, winner))
            return records
        loser = count.last_place()
        records.append(RoundRecord(tallies, loser, None))
        count.remove([loser])


def winner_by_all_ballots(
    candidates: Sequence[str], ballots: Sequence[Ranking]
) -> Optional[str]:
    """Return the candidate who gets more than half of all submitted ballots.

    Empty ballots and ballots that were set aside stay in the total. Return
    None when nobody reaches the line, even as the last candidate.
    """
    return _find_winner(_Count(candidates, _single(ballots)), True)


def winners_with_joint_elimination(
    candidates: Sequence[str], ballots: Sequence[Ranking]
) -> List[str]:
    """Return the winners when all candidates tied for last place leave together.

    A majority winner is returned alone. If everyone still in the race has the
    same tally, return all of them in list order. Return [] when no ballot
    names anyone.
    """
    count = _Count(candidates, _single(ballots))
    if count.active == 0:
        return []
    while True:
        winner = count.majority(count.active)
        if winner is not None:
            return [winner]
        fewest = min(count.tally.values())
        losers = [name for name, votes in count.tally.items() if votes == fewest]
        if len(losers) == len(count.tally):
            return losers
        count.remove(losers)


def weighted_instant_runoff_winner(
    candidates: Sequence[str], groups: Sequence[Tuple[Ranking, int]]
) -> Optional[str]:
    """Return the winner when each pair (ranking, count) stands for count equal ballots.

    The rules are those of instant_runoff_winner. A count that is not an
    integer of at least 1 raises ValueError.
    """
    for _, weight in groups:
        if isinstance(weight, bool) or not isinstance(weight, int) or weight < 1:
            raise ValueError("each count must be an integer of at least 1")
    return _find_winner(_Count(candidates, groups), False)
