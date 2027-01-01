"""u099: palindrome-permutable paths in a tree with one letter per node or edge."""

from string import ascii_lowercase
from typing import Dict, List, Sequence, Tuple

# The lowercase English letters that a tree may carry.
LETTERS: str = ascii_lowercase

# One bit per letter. A "mask" records which letters occur an odd number of times.
_BIT: Dict[str, int] = {letter: 1 << i for i, letter in enumerate(LETTERS)}
# A target mask XOR one of these is a mask that differs in at most one letter.
_AT_MOST_ONE: Tuple[int, ...] = (0, *_BIT.values())


def _bit(letter: str) -> int:
    if letter not in _BIT:
        raise ValueError(f"not a lowercase English letter: {letter!r}")
    return _BIT[letter]


def _check_node(node: int, n: int) -> None:
    # Negative numbers would silently index a list from its end.
    if not 0 <= node < n:
        raise ValueError(f"node {node} is outside 0..{n - 1}")


def _children(n: int, edges: Sequence[Tuple[int, int]]) -> List[List[int]]:
    """Root the tree at node 0 without recursion and check that it is a tree."""
    if n < 1:
        raise ValueError("the tree needs at least one node")
    if len(edges) != n - 1:
        raise ValueError(f"a tree with {n} nodes has {n - 1} edges")
    adjacent: List[List[int]] = [[] for _ in range(n)]
    for a, b in edges:
        _check_node(a, n)
        _check_node(b, n)
        adjacent[a].append(b)
        adjacent[b].append(a)
    children: List[List[int]] = [[] for _ in range(n)]
    seen = [False] * n
    seen[0] = True
    stack = [0]
    while stack:
        node = stack.pop()
        for other in adjacent[node]:
            if not seen[other]:
                seen[other] = True
                children[node].append(other)
                stack.append(other)
    # n - 1 edges that reach every node cannot contain a cycle.
    if not all(seen):
        raise ValueError("the edges do not connect every node to node 0")
    return children


def count_palindrome_ancestors(
    labels: str,
    edges: Sequence[Tuple[int, int]],
    queries: Sequence[int],
) -> List[int]:
    """For each query node u, return how many nodes v on the path from u to the
    root (node 0) give a u-to-v path whose letters can be reordered into a
    palindrome. labels[i] is the letter of node i.
    """
    n = len(labels)
    children = _children(n, edges)
    bits = [_bit(letter) for letter in labels]
    for node in queries:
        _check_node(node, n)

    answer = [0] * n
    above = [0] * n  # mask of the path from the root to the parent
    on_path: Dict[int, int] = {}  # "above" masks of the nodes on the current path
    stack = [0]  # item >= 0 means enter that node, ~node means leave it
    while stack:
        item = stack.pop()
        if item < 0:
            on_path[above[~item]] -= 1
            continue
        start = above[item]
        here = start ^ bits[item]  # mask from the root down to this node
        # Add before counting, so that v = u is included.
        on_path[start] = on_path.get(start, 0) + 1
        # The mask of the u-to-v path is here ^ above[v].
        answer[item] = sum(on_path.get(here ^ d, 0) for d in _AT_MOST_ONE)
        stack.append(~item)
        for child in children[item]:
            above[child] = here
            stack.append(child)
    return [answer[node] for node in queries]


def palindrome_path_counts(
    tree_nodes: int,
    s: str,
    tree_from: Sequence[int],
    tree_to: Sequence[int],
    queries: Sequence[int],
) -> List[int]:
    """For each query node q, return how many nodes v on the path from q to the
    root (node 0) give a q-to-v path whose letters can be reordered into a
    palindrome. s[i] is the letter of node i, and edge i joins tree_from[i] and
    tree_to[i].
    """
    if len(s) != tree_nodes:
        raise ValueError("s needs one letter per node")
    if len(tree_from) != len(tree_to):
        raise ValueError("the two edge arrays differ in length")
    return count_palindrome_ancestors(s, list(zip(tree_from, tree_to)), queries)


def _ascii_int(token: str) -> int:
    # int() alone would also accept "+1", "1_0" and non-ASCII digits.
    if not token or any(ch not in "0123456789" for ch in token):
        raise ValueError(f"not a non-negative integer: {token!r}")
    return int(token)


def solve(text: str) -> str:
    """Read the whole input (n, the letters, n - 1 edges, q, q query nodes) and
    return one answer per line, in query order, with no final newline.
    """
    tokens = text.split()
    if len(tokens) < 2:
        raise ValueError("input is too short")
    n = _ascii_int(tokens[0])
    labels = tokens[1]
    if len(labels) != n:
        raise ValueError("the number of letters differs from n")
    q_at = 2 + 2 * (n - 1)
    if n < 1 or len(tokens) <= q_at:
        raise ValueError("input is too short")
    edges = [
        (_ascii_int(tokens[i]), _ascii_int(tokens[i + 1])) for i in range(2, q_at, 2)
    ]
    q = _ascii_int(tokens[q_at])
    if len(tokens) != q_at + 1 + q:
        raise ValueError("the number of query lines differs from q")
    queries = [_ascii_int(token) for token in tokens[q_at + 1 :]]
    return "\n".join(map(str, count_palindrome_ancestors(labels, edges, queries)))


def count_palindrome_leaf_paths(labels: str, edges: Sequence[Tuple[int, int]]) -> int:
    """Return how many leaves have a root-to-leaf path whose letters can be
    reordered into a palindrome. A leaf is a node with no children.
    """
    children = _children(len(labels), edges)
    bits = [_bit(letter) for letter in labels]
    total = 0
    stack = [(0, bits[0])]
    while stack:
        node, mask = stack.pop()
        # mask & (mask - 1) is zero when at most one bit is set.
        if not children[node] and mask & (mask - 1) == 0:
            total += 1
        stack.extend((child, mask ^ bits[child]) for child in children[node])
    return total


def count_palindrome_pairs(parent: Sequence[int], s: str) -> int:
    """Return how many unordered pairs of different nodes have path letters that
    can be reordered into a palindrome. parent[0] is -1, and s[i] is the letter
    on the edge from node i to parent[i]. s[0] is ignored.
    """
    n = len(parent)
    if n < 1 or parent[0] != -1 or len(s) != n:
        raise ValueError("need parent[0] == -1 and one letter slot per node")
    # A parent can have a larger number than its child, so walk from the root.
    children = _children(n, [(parent[i], i) for i in range(1, n)])
    seen: Dict[int, int] = {}
    total = 0
    stack = [(0, 0)]
    while stack:
        node, mask = stack.pop()
        # The shared part of two root paths cancels, so any two nodes compare.
        total += sum(seen.get(mask ^ d, 0) for d in _AT_MOST_ONE)
        seen[mask] = seen.get(mask, 0) + 1
        stack.extend((child, mask ^ _bit(s[child])) for child in children[node])
    return total
