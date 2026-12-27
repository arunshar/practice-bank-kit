"""s083: split n people into two groups so that no disliked pair shares a group.

Base problem:
  * possible_bipartition           the version to write first
  * possible_bipartition_second    the same answer in a second way
  * possible_bipartition_one_pass  the same answer in one pass, without storing the pairs
  * solve_text                     the same answer for the text input format

Extensions:
  * split_into_groups              return the two groups
  * find_conflict_proof            return a proof that no split exists
  * PairStream                     accept pairs one at a time
  * can_split_with_size            ask for a group with an exact number of people

Shared rules:
  * People are the integers 1 to n. A group may be empty.
  * A pair [a, a] cannot be satisfied, so it makes the answer False.
  * Repeated and reversed pairs have the same effect as one copy.
  * A bad count, a bad label or a malformed pair raises ValueError, whatever the other pairs say.
"""
from collections import deque
from collections.abc import Iterable, Sequence

Pair = Sequence[int]


def _check_count(n: int) -> None:
    """Reject a count that is not a non-negative integer."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be a non-negative integer")


def _check_label(person: int, n: int) -> None:
    """Reject a label outside 1..n. A label such as -1 would silently read a list from its end."""
    if isinstance(person, bool) or not isinstance(person, int) or not 1 <= person <= n:
        raise ValueError(f"person {person!r} is not an integer from 1 to {n}")


def _check_pair(pair: Pair, n: int) -> tuple[int, int]:
    """Return the two people of a valid pair. Anything but two valid labels raises ValueError."""
    if not isinstance(pair, Sequence) or len(pair) != 2:
        raise ValueError(f"expected two people in a pair, got {pair!r}")
    a, b = pair
    _check_label(a, n)
    _check_label(b, n)
    return a, b


def _build_graph(n: int, dislikes: Iterable[Pair]) -> list[list[int]]:
    """Validate every pair and return neighbor lists. Index 0 is unused."""
    _check_count(n)
    neighbors: list[list[int]] = [[] for _ in range(n + 1)]
    for pair in dislikes:
        a, b = _check_pair(pair, n)
        neighbors[a].append(b)
        neighbors[b].append(a)
    return neighbors


def possible_bipartition(n: int, dislikes: Iterable[Pair]) -> bool:
    """Return True when everyone fits into two groups with no listed pair in one group."""
    # People are vertices and pairs are edges. Breadth-first search (BFS) colors the graph with
    # two colors. Time and space are O(n + m) for m pairs.
    neighbors = _build_graph(n, dislikes)
    color = [0] * (n + 1)  # 0 means not placed yet, and 1 and -1 are the two groups

    for start in range(1, n + 1):  # the graph can have many separate components
        if color[start]:
            continue
        color[start] = 1  # a free choice, because nothing links this component to earlier ones
        queue = deque([start])
        while queue:
            person = queue.popleft()
            for other in neighbors[person]:
                if color[other] == 0:
                    color[other] = -color[person]  # this placement is forced
                    queue.append(other)
                elif color[other] == color[person]:
                    return False
    return True


def possible_bipartition_second(n: int, dislikes: Iterable[Pair]) -> bool:
    """Return the same answer as possible_bipartition, computed in a second way."""
    # Depth-first search (DFS). The explicit stack avoids Python's recursion limit.
    neighbors = _build_graph(n, dislikes)
    color = [0] * (n + 1)
    for start in range(1, n + 1):
        if color[start]:
            continue
        color[start] = 1
        stack = [start]
        while stack:
            person = stack.pop()
            for other in neighbors[person]:
                if color[other] == 0:
                    color[other] = -color[person]
                    stack.append(other)
                elif color[other] == color[person]:
                    return False
    return True


def possible_bipartition_one_pass(n: int, dislikes: Iterable[Pair]) -> bool:
    """Return the same answer as possible_bipartition, reading each pair once and storing none."""
    # Union-find. Time is O(n + m * alpha(n)) and working space is O(n).
    # The loop does not stop at the first conflict, so later malformed pairs still raise ValueError.
    stream = PairStream(n)
    possible = True
    for pair in dislikes:
        a, b = _check_pair(pair, n)
        if not stream.add(a, b):
            possible = False
    return possible


def split_into_groups(n: int, dislikes: Iterable[Pair]) -> tuple[list[int], list[int]] | None:
    """Return the two groups in increasing order, or None when no split exists.

    Pairs link people, directly or through others. The smallest person of each linked set goes to
    the first group, so the result is unique.
    """
    neighbors = _build_graph(n, dislikes)
    color, _, conflict = _color_with_parents(neighbors)
    if conflict is not None:
        return None
    first = [person for person in range(1, n + 1) if color[person] == 1]
    second = [person for person in range(1, n + 1) if color[person] == -1]
    return first, second


def find_conflict_proof(n: int, dislikes: Iterable[Pair]) -> list[int]:
    """Return an odd number of distinct people that rules out a split, or [] when a split exists.

    Each person is in a listed pair with the next one, and the last is in a listed pair with the
    first. A pair [a, a] may give [a].
    """
    neighbors = _build_graph(n, dislikes)
    _, parent, conflict = _color_with_parents(neighbors)
    if conflict is None:
        return []
    # BFS depths of neighbors differ by at most 1, so two neighbors of one color have equal depth.
    # Both walks therefore reach their first shared ancestor after the same number of steps.
    left, right = conflict
    left_path, right_path = [left], [right]
    while left != right:
        left, right = parent[left], parent[right]
        left_path.append(left)
        right_path.append(right)
    right_path.pop()  # the shared ancestor is already at the end of left_path
    return left_path + right_path[::-1]


def _color_with_parents(
    neighbors: list[list[int]],
) -> tuple[list[int], list[int], tuple[int, int] | None]:
    """Run the BFS coloring and also return BFS parents and the first conflicting pair, if any."""
    color = [0] * len(neighbors)
    parent = [0] * len(neighbors)
    for start in range(1, len(neighbors)):
        if color[start]:
            continue
        color[start] = 1
        queue = deque([start])
        while queue:
            person = queue.popleft()
            for other in neighbors[person]:
                if color[other] == 0:
                    color[other] = -color[person]
                    parent[other] = person
                    queue.append(other)
                elif color[other] == color[person]:
                    return color, parent, (person, other)
    return color, parent, None


class PairStream:
    """Accept disliked pairs one at a time and say whether each one still allows a split."""

    def __init__(self, n: int) -> None:
        """Start with n people and no accepted pairs."""
        _check_count(n)
        # Union-find. Two people are in one set exactly when the accepted pairs force them into
        # the same group. _rival[x] is one person opposite x, or 0 when x has no pair yet.
        self._n = n
        self._parent = list(range(n + 1))
        self._size = [1] * (n + 1)
        self._rival = [0] * (n + 1)

    def _find(self, person: int) -> int:
        parent = self._parent
        while parent[person] != person:
            parent[person] = parent[parent[person]]  # path halving keeps the trees shallow
            person = parent[person]
        return person

    def _union(self, a: int, b: int) -> None:
        a, b = self._find(a), self._find(b)
        if a == b:
            return
        if self._size[a] < self._size[b]:
            a, b = b, a
        self._parent[b] = a
        self._size[a] += self._size[b]

    def add(self, a: int, b: int) -> bool:
        """Accept the pair and return True, or refuse it and return False with no state change."""
        _check_label(a, self._n)
        _check_label(b, self._n)
        if self._find(a) == self._find(b):
            return False
        # Everyone opposite a belongs with b, and everyone opposite b belongs with a.
        if self._rival[a]:
            self._union(self._rival[a], b)
        else:
            self._rival[a] = b
        if self._rival[b]:
            self._union(self._rival[b], a)
        else:
            self._rival[b] = a
        return True


def can_split_with_size(n: int, dislikes: Iterable[Pair], size: int) -> bool:
    """Return True when a valid split exists in which one group has exactly size people."""
    neighbors = _build_graph(n, dislikes)
    if isinstance(size, bool) or not isinstance(size, int) or not 0 <= size <= n:
        raise ValueError(f"size must be an integer from 0 to {n}")
    color = [0] * (n + 1)
    reachable = 1  # bit k is set when the components so far can put k people into group one
    for start in range(1, n + 1):
        if color[start]:
            continue
        color[start] = 1
        counts = {1: 1, -1: 0}  # how many people of this component have each color
        queue = deque([start])
        while queue:
            person = queue.popleft()
            for other in neighbors[person]:
                if color[other] == 0:
                    color[other] = -color[person]
                    counts[color[other]] += 1
                    queue.append(other)
                elif color[other] == color[person]:
                    return False
        # Group one receives either the people of color 1 or the people of color -1.
        reachable = (reachable << counts[1]) | (reachable << counts[-1])
    return bool(reachable >> size & 1)


def _read_two_numbers(line: str) -> tuple[int, int]:
    """Parse a line with exactly two numbers. str.isdigit alone would accept non-ASCII digits."""
    tokens = line.split()
    if len(tokens) != 2 or not all(t.isascii() and t.isdigit() for t in tokens):
        raise ValueError(f"expected two whole numbers, got {line!r}")
    return int(tokens[0]), int(tokens[1])


def solve_text(text: str) -> str:
    """Read "n m" and then m lines "a b", and return "true" or "false".

    Blank lines are ignored. Any other departure from the format raises ValueError.
    """
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("the input is empty")
    n, m = _read_two_numbers(lines[0])
    if len(lines) - 1 != m:
        raise ValueError(f"expected {m} pairs, got {len(lines) - 1}")
    pairs = [_read_two_numbers(line) for line in lines[1:]]
    return "true" if possible_bipartition(n, pairs) else "false"


if __name__ == "__main__":
    print(solve_text("4 3\n1 2\n1 3\n2 4\n"))  # true
    print(possible_bipartition(3, [[1, 2], [2, 3], [1, 3]]))  # False
