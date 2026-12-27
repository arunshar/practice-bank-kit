"""o034: endpoint of a network in which each node has at most one outgoing link.

compute               the endpoint for one start
find_loop             the loop that the walk runs into, if there is one
compute_all           the endpoint for every id in the network
compute_with_lookup   the endpoint when the network is only a function
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

MIN_ID = 1
MAX_ID = 4999


def _check_id(node_id: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if (
        not isinstance(node_id, int)
        or isinstance(node_id, bool)
        or not MIN_ID <= node_id <= MAX_ID
    ):
        raise ValueError(f"node id must be an integer in {MIN_ID}..{MAX_ID}: {node_id!r}")


def _build_links(from_ids: Sequence[int], to_ids: Sequence[int]) -> dict[int, int]:
    """Return {source: target} after checking every rule of the input."""
    if len(from_ids) != len(to_ids):
        raise ValueError("from_ids and to_ids must have the same length")
    links: dict[int, int] = {}
    for source, target in zip(from_ids, to_ids):
        _check_id(source)
        _check_id(target)
        if source == target:
            raise ValueError(f"node {source} links to itself")
        if source in links:
            raise ValueError(f"node {source} has more than one outgoing link")
        links[source] = target
    return links


def compute(start_node_id: int, from_ids: Sequence[int], to_ids: Sequence[int]) -> int:
    """Return the id of the last node reached from start_node_id.

    That is the node with no outgoing link, or, in a loop, the node visited
    just before the walk would step onto an already visited node.
    Raise ValueError for invalid input.
    """
    _check_id(start_node_id)
    links = _build_links(from_ids, to_ids)

    current = start_node_id
    visited = {current}
    while True:
        following = links.get(current)
        # Look one step ahead, so that `current` is still the answer on a stop.
        if following is None or following in visited:
            return current
        visited.add(following)
        current = following


def find_loop(
    start_node_id: int, from_ids: Sequence[int], to_ids: Sequence[int]
) -> list[int]:
    """Return the loop that the walk from start_node_id runs into.

    The nodes are in walking order, starting with the first loop node that the
    walk reaches. Return an empty list when the walk does not reach a loop.
    Raise ValueError for invalid input.
    """
    _check_id(start_node_id)
    links = _build_links(from_ids, to_ids)

    path: list[int] = []
    position: dict[int, int] = {}  # node -> its index in path
    current: int | None = start_node_id
    while current is not None and current not in position:
        position[current] = len(path)
        path.append(current)
        current = links.get(current)
    return [] if current is None else path[position[current]:]


def compute_all(from_ids: Sequence[int], to_ids: Sequence[int]) -> dict[int, int]:
    """Return {id: endpoint} for every id that appears in either list.

    Each endpoint equals what compute returns for that id as the start.
    Raise ValueError for invalid input.
    """
    links = _build_links(from_ids, to_ids)
    endpoint: dict[int, int] = {}

    for start in (*from_ids, *to_ids):
        # Walk until the end, a solved node, or a node of this same walk.
        path: list[int] = []
        position: dict[int, int] = {}
        current: int | None = start
        while (
            current is not None and current not in endpoint and current not in position
        ):
            position[current] = len(path)
            path.append(current)
            current = links.get(current)

        if not path:
            continue  # start was solved by an earlier walk
        if current is None:
            answer = path[-1]
        elif current in endpoint:
            answer = endpoint[current]
        else:
            # A new loop: each loop node ends at the loop node before it.
            loop = path[position[current]:]
            for index, node in enumerate(loop):
                endpoint[node] = loop[index - 1]  # index 0 wraps to the last node
            answer = endpoint[current]
            path = path[: position[current]]
        # A node outside a loop has the same endpoint as the node it links to.
        for node in path:
            endpoint[node] = answer
    return endpoint


def compute_with_lookup(
    start_node_id: int, next_node: Callable[[int], int | None]
) -> int:
    """Return the same endpoint as compute, using only calls to next_node.

    next_node(node_id) returns the next id, or None when there is no outgoing
    link. Store only a fixed number of ids.
    """
    # Phase 1 (Brent): a marker waits while a runner moves. The marker jumps to
    # the runner after 1, 2, 4, 8, ... steps. They meet only inside a loop, and
    # the steps since the last jump are then the loop length.
    marker = runner = start_node_id
    limit = 1
    steps = 0
    while True:
        following = next_node(runner)
        if following is None:
            return runner
        runner = following
        steps += 1
        if runner == marker:
            break
        if steps == limit:
            marker = runner
            limit *= 2
            steps = 0
    loop_length = steps

    # Phase 2: keep `ahead` exactly loop_length - 1 steps in front of `behind`.
    # The first time that `ahead` links to `behind`, `behind` is the first loop
    # node of the walk and `ahead` is the node just before the repeat.
    behind = ahead = start_node_id
    for _ in range(loop_length - 1):
        ahead = next_node(ahead)
    while True:
        following = next_node(ahead)
        if following == behind:
            return ahead
        ahead = following
        behind = next_node(behind)
