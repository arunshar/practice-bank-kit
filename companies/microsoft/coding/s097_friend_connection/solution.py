"""s097: whether two people are connected through friendships.

Base problem: are_connected.
Practice variants: friend_chain, connected_within, FriendNetwork,
friendships_until_connected, can_reach_by_follows.
"""

from collections import deque
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

Friendship = Sequence[str]


# ---------------------------------------------------------------- validation

def _check_name(name: str) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError(f"a name must be a non-empty string, got {name!r}")


def _check_pair(pair: Friendship) -> Tuple[str, str]:
    # The type check matters: the string "ab" would unpack into two "names".
    if not isinstance(pair, (tuple, list)) or len(pair) != 2:
        raise ValueError(f"a friendship must be a pair of names, got {pair!r}")
    a, b = pair
    _check_name(a)
    _check_name(b)
    return a, b


def _build_friends(
    pairs: Iterable[Friendship], one_way: bool = False
) -> Dict[str, List[str]]:
    """Map each person to a list of friends, after checking every pair."""
    friends: Dict[str, List[str]] = {}
    for pair in pairs:
        a, b = _check_pair(pair)
        friends.setdefault(a, []).append(b)
        if not one_way:
            friends.setdefault(b, []).append(a)
    return friends


# --------------------------------------------------------------- the search

def _search(
    friends: Dict[str, List[str]],
    start: str,
    target: str,
    max_steps: Optional[int] = None,
) -> Optional[Dict[str, Optional[str]]]:
    """Breadth-first search that stops at target.

    Return who discovered each person, or None when target is not reached.
    The loop is iterative, so a long chain cannot hit the recursion limit.
    """
    found_by: Dict[str, Optional[str]] = {start: None}
    if start == target:
        return found_by
    queue = deque([(start, 0)])
    while queue:
        person, steps = queue.popleft()
        if max_steps is not None and steps == max_steps:
            break  # everyone still in the queue is at least this far away
        for friend in friends.get(person, ()):
            if friend not in found_by:
                # Record on push, so each person enters the queue at most once.
                found_by[friend] = person
                if friend == target:
                    return found_by
                queue.append((friend, steps + 1))
    return None


# -------------------------------------------------------------- base problem

def are_connected(
    friendships: Iterable[Friendship], person_a: str, person_b: str
) -> bool:
    """Return True when a chain of friendships links the two people.

    A person is connected to themselves. Raise ValueError for bad input.
    """
    friends = _build_friends(friendships)
    _check_name(person_a)
    _check_name(person_b)
    return _search(friends, person_a, person_b) is not None


# --------------------------------------------------------- practice variants

def friend_chain(
    friendships: Iterable[Friendship], person_a: str, person_b: str
) -> Optional[List[str]]:
    """Return a chain with the fewest friendships, from person_a to person_b.

    Return None when the two people are not connected. Raise ValueError for
    bad input.
    """
    friends = _build_friends(friendships)
    _check_name(person_a)
    _check_name(person_b)
    found_by = _search(friends, person_a, person_b)
    if found_by is None:
        return None
    chain: List[str] = []
    person: Optional[str] = person_b
    while person is not None:
        chain.append(person)
        person = found_by[person]
    chain.reverse()
    return chain


def connected_within(
    friendships: Iterable[Friendship],
    person_a: str,
    person_b: str,
    max_steps: int,
) -> bool:
    """Return True when a chain of at most max_steps friendships links them.

    Raise ValueError for bad input, including a negative max_steps.
    """
    if isinstance(max_steps, bool) or not isinstance(max_steps, int) or max_steps < 0:
        raise ValueError(f"max_steps must be an integer of at least 0, got {max_steps!r}")
    friends = _build_friends(friendships)
    _check_name(person_a)
    _check_name(person_b)
    return _search(friends, person_a, person_b, max_steps) is not None


class FriendNetwork:
    """People and friendships, where friendships can be added between queries."""

    def __init__(self) -> None:
        # Union-find in dictionaries. A person who is absent has no friends yet.
        self._parent: Dict[str, str] = {}
        self._size: Dict[str, int] = {}

    def _find(self, person: str) -> str:
        parent = self._parent
        if person not in parent:
            return person  # a query must not store unknown names
        while parent[person] != person:
            parent[person] = parent[parent[person]]  # path halving
            person = parent[person]
        return person

    def add_friendship(self, a: str, b: str) -> bool:
        """Record a friendship. Return True when a and b were not connected before.

        Raise ValueError for a bad name.
        """
        _check_name(a)
        _check_name(b)
        root_a, root_b = self._find(a), self._find(b)
        if root_a == root_b:
            return False
        for root in (root_a, root_b):
            self._parent.setdefault(root, root)
            self._size.setdefault(root, 1)
        if self._size[root_a] < self._size[root_b]:
            root_a, root_b = root_b, root_a
        self._parent[root_b] = root_a  # the smaller tree goes below
        self._size[root_a] += self._size.pop(root_b)
        return True

    def connected(self, a: str, b: str) -> bool:
        """Return True when a chain of recorded friendships links a and b.

        Raise ValueError for a bad name.
        """
        _check_name(a)
        _check_name(b)
        return self._find(a) == self._find(b)

    def group_size(self, person: str) -> int:
        """Return how many people are connected to person, including person.

        Raise ValueError for a bad name.
        """
        _check_name(person)
        return self._size.get(self._find(person), 1)


def friendships_until_connected(
    friendships: Iterable[Friendship], person_a: str, person_b: str
) -> Optional[int]:
    """Return how many friendships must arrive before the two are connected.

    Return 0 for the same person and None when they never connect. Stop
    reading at the friendship that connects them. Raise ValueError for bad
    input that was read.
    """
    network = FriendNetwork()
    if network.connected(person_a, person_b):
        return 0
    for count, pair in enumerate(friendships, start=1):
        a, b = _check_pair(pair)
        # Only a merge of two groups can change the answer.
        if network.add_friendship(a, b) and network.connected(person_a, person_b):
            return count
    return None


def can_reach_by_follows(
    follows: Iterable[Friendship], start: str, target: str
) -> bool:
    """Return True when a chain of follows leads from start to target.

    A pair (a, b) means that a follows b. A person reaches themselves. Raise
    ValueError for bad input.
    """
    following = _build_friends(follows, one_way=True)
    _check_name(start)
    _check_name(target)
    return _search(following, start, target) is not None
