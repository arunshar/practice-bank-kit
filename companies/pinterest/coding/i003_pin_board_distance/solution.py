"""i003: Pin and board graph distance."""

from __future__ import annotations

import heapq
from collections import deque
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

BoardEntry = Tuple[str, Sequence[str]]
WeightedLink = Tuple[str, str, float]
CostLink = Tuple[str, str, int]

NO_PATH = -1
PIN_HOPS = "pin_hops"
BOARD_MOVES = "board_moves"

# The limit keeps every total far below the largest float (about 1.8e308).
MAX_LINK_WEIGHT = 1e100


def _check_name(name: object, kind: str) -> None:
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"{kind} name must be a non-blank string: {name!r}")


def _build_index(
    entries: Iterable[BoardEntry],
) -> Tuple[Dict[str, Set[str]], Dict[str, Set[str]]]:
    """Return (board -> pins, pin -> boards). Sets remove repeated saves."""
    board_pins: Dict[str, Set[str]] = {}
    pin_boards: Dict[str, Set[str]] = {}
    for board, pins in entries:
        _check_name(board, "board")
        if isinstance(pins, str):
            # A bare string would otherwise be read as one pin per character.
            raise ValueError("pins must be a list of names, not one string")
        members = board_pins.setdefault(board, set())
        for pin in pins:
            _check_name(pin, "pin")
            members.add(pin)
            pin_boards.setdefault(pin, set()).add(board)
    return board_pins, pin_boards


def _require_known(name: str, known: Mapping[str, Set[str]], kind: str) -> None:
    _check_name(name, kind)
    if name not in known:
        raise ValueError(f"unknown {kind}: {name!r}")


def _fewest_hops(
    board_pins: Mapping[str, Set[str]],
    pin_boards: Mapping[str, Set[str]],
    sources: Set[str],
    targets: Set[str],
) -> int:
    """Multi-source BFS over pins. Boards are only used to find neighbors."""
    if sources & targets:
        return 0
    distance = {pin: 0 for pin in sources}
    queue = deque(sources)
    opened_boards: Set[str] = set()
    while queue:
        pin = queue.popleft()
        for board in pin_boards[pin]:
            # The first pin to open a board gives every pin on it its best
            # distance, so a second scan of the same board cannot help.
            if board in opened_boards:
                continue
            opened_boards.add(board)
            for neighbor in board_pins[board]:
                if neighbor in distance:
                    continue
                distance[neighbor] = distance[pin] + 1
                if neighbor in targets:
                    return distance[neighbor]
                queue.append(neighbor)
    return NO_PATH


def are_connected(
    entries: Iterable[BoardEntry], first_pin: str, second_pin: str
) -> bool:
    """Return True when some chain of hops links the two pins.

    A known pin is connected to itself. Raise ValueError for an unknown pin
    or a malformed entry.
    """
    return pin_distance(entries, first_pin, second_pin) != NO_PATH


def pin_distance(
    entries: Iterable[BoardEntry], first_pin: str, second_pin: str
) -> int:
    """Return the fewest pin-to-pin hops between two pins, or NO_PATH.

    Two different pins on one board are 1 hop apart, and a pin is 0 hops from
    itself. Raise ValueError for an unknown pin or a malformed entry.
    """
    board_pins, pin_boards = _build_index(entries)
    _require_known(first_pin, pin_boards, "pin")
    _require_known(second_pin, pin_boards, "pin")
    return _fewest_hops(board_pins, pin_boards, {first_pin}, {second_pin})


def board_distance(
    entries: Iterable[BoardEntry], first_board: str, second_board: str
) -> int:
    """Return the fewest hops from any pin of one board to any pin of the other.

    Return 0 when the boards share a pin, and NO_PATH when no chain exists or a
    board is empty. Raise ValueError for an unknown board or a malformed entry.
    """
    board_pins, pin_boards = _build_index(entries)
    _require_known(first_board, board_pins, "board")
    _require_known(second_board, board_pins, "board")
    return _fewest_hops(
        board_pins, pin_boards, board_pins[first_board], board_pins[second_board]
    )


def shortest_path_score(
    boards: Mapping[str, Sequence[str]],
    start: str,
    destination: str,
    unit: str = PIN_HOPS,
    unreachable: Optional[int] = NO_PATH,
) -> Optional[int]:
    """Return the smallest score from the start pin to the destination pin.

    PIN_HOPS counts pin-to-pin hops. BOARD_MOVES counts switches between
    boards, and the first board is free. The score is 0 when both pins are the
    same. Return `unreachable` when no chain exists. Raise ValueError for an
    unknown pin, an unknown unit, or an `unreachable` value that is neither
    None nor a negative integer.
    """
    if unit not in (PIN_HOPS, BOARD_MOVES):
        raise ValueError(f"unknown unit: {unit!r}")
    if unreachable is not None and (
        not isinstance(unreachable, int) or unreachable >= 0
    ):
        raise ValueError("unreachable must be None or a negative integer")
    hops = pin_distance(boards.items(), start, destination)
    if hops == NO_PATH:
        return unreachable
    if unit == PIN_HOPS:
        return hops
    # A shortest chain of h hops uses h boards, so it switches h - 1 times.
    return max(0, hops - 1)


def weighted_board_distance(
    entries: Iterable[BoardEntry],
    pin_links: Iterable[WeightedLink],
    first_board: str,
    second_board: str,
) -> float:
    """Return the cheapest total cost from a pin of one board to a pin of the other.

    `pin_links` holds two-way (pin, pin, weight) links, and only these links
    can be used. Return 0 when the boards share a pin and NO_PATH when no route
    exists. Raise ValueError for an unknown pin or board, or for a weight that
    is not a number from 0 to MAX_LINK_WEIGHT.
    """
    board_pins, pin_boards = _build_index(entries)
    _require_known(first_board, board_pins, "board")
    _require_known(second_board, board_pins, "board")

    neighbors: Dict[str, List[Tuple[str, float]]] = {pin: [] for pin in pin_boards}
    for left, right, weight in pin_links:
        _require_known(left, pin_boards, "pin")
        _require_known(right, pin_boards, "pin")
        if (
            isinstance(weight, bool)
            or not isinstance(weight, (int, float))
            or not 0 <= weight <= MAX_LINK_WEIGHT  # False for NaN as well
        ):
            raise ValueError(f"weight must be a number from 0 to {MAX_LINK_WEIGHT}")
        neighbors[left].append((right, weight))
        neighbors[right].append((left, weight))

    # Multi-source Dijkstra: every pin of the first board starts at cost 0.
    targets = board_pins[second_board]
    best: Dict[str, float] = {pin: 0 for pin in board_pins[first_board]}
    heap: List[Tuple[float, str]] = [(0, pin) for pin in best]
    heapq.heapify(heap)
    while heap:
        cost, pin = heapq.heappop(heap)
        if cost > best[pin]:
            continue  # A cheaper route to this pin was already handled.
        if pin in targets:
            return cost  # Costs are final when popped, not when pushed.
        for neighbor, weight in neighbors[pin]:
            new_cost = cost + weight
            if neighbor not in best or new_cost < best[neighbor]:
                best[neighbor] = new_cost
                heapq.heappush(heap, (new_cost, neighbor))
    return NO_PATH


def mixed_cost_distance(links: Iterable[CostLink], start: str, goal: str) -> int:
    """Return the cheapest total cost from start to goal, or NO_PATH.

    Each link is a one-way (from, to, cost) triple whose cost is the integer 0
    or 1. The cost from a node to itself is 0, even when no link mentions it.
    Raise ValueError for any other cost or for a malformed name.
    """
    _check_name(start, "node")
    _check_name(goal, "node")
    outgoing: Dict[str, List[Tuple[str, int]]] = {}
    for source, target, cost in links:
        _check_name(source, "node")
        _check_name(target, "node")
        if type(cost) is not int or cost not in (0, 1):
            raise ValueError(f"cost must be 0 or 1: {cost!r}")
        outgoing.setdefault(source, []).append((target, cost))

    # 0-1 BFS: the deque stays sorted by cost, with at most two cost values.
    best = {start: 0}
    settled: Set[str] = set()
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if node in settled:
            continue
        settled.add(node)
        if node == goal:
            return best[node]
        for target, cost in outgoing.get(node, ()):
            new_cost = best[node] + cost
            if target not in best or new_cost < best[target]:
                best[target] = new_cost
                if cost == 0:
                    queue.appendleft(target)
                else:
                    queue.append(target)
    return NO_PATH
