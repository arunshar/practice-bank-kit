"""g118: Most coins collected by tokens that move three cells right on a line."""

from __future__ import annotations

STEP = 3


def _check(board: str, step: int) -> None:
    if type(step) is not int or step < 1:
        raise ValueError("a move must cover at least one cell")
    for cell in board:
        if cell not in ".TC":
            raise ValueError(f"unknown cell: {cell!r}")


def max_coins(board: str) -> int:
    """Return the largest number of coins that the tokens can collect."""
    return max_coins_any_step(board, STEP)


def max_coins_any_step(board: str, step: int) -> int:
    """Return the base answer when each move covers step cells."""
    _check(board, step)
    # Cells i and i + step have the same remainder, so a token keeps its lane.
    lane_has_token = [False] * min(step, len(board))
    coins = 0
    for i, cell in enumerate(board):
        if cell == "T":
            lane_has_token[i % step] = True
        elif cell == "C" and lane_has_token[i % step]:
            coins += 1
    return coins


def _coin_distances(board: str) -> list[tuple[int, list[int]]]:
    """Return (start, distances) for each token, in board order.

    The distances count moves to the coins between this token and the next
    token in its lane. They increase.
    """
    _check(board, STEP)
    tokens: list[tuple[int, list[int]]] = []
    latest: list[tuple[int, list[int]] | None] = [None] * STEP
    for i, cell in enumerate(board):
        owner = latest[i % STEP]
        if cell == "T":
            latest[i % STEP] = (i, [])
            tokens.append(latest[i % STEP])
        elif cell == "C" and owner is not None:
            owner[1].append((i - owner[0]) // STEP)
    return tokens


def collecting_moves(board: str) -> list[int]:
    """Return a shortest list of moves that collects the largest number of coins.

    Each entry is the cell of the token just before it moves.
    """
    return [
        start + STEP * k
        for start, distances in _coin_distances(board)
        if distances
        for k in range(distances[-1])
    ]


def max_coins_with_budget(board: str, moves: int) -> int:
    """Return the largest number of coins with at most this many moves in total."""
    if type(moves) is not int or moves < 0:
        raise ValueError("the number of moves must be a non-negative integer")
    groups = [distances for _, distances in _coin_distances(board) if distances]
    # More moves than this cannot collect more coins.
    moves = min(moves, sum(distances[-1] for distances in groups))
    best = [0] * (moves + 1)  # best[b] uses the groups seen so far and b moves.
    for distances in groups:
        # Going down keeps best[b - d] at its value from before this group.
        for b in range(moves, 0, -1):
            for coins, distance in enumerate(distances, start=1):
                if distance > b:
                    break
                best[b] = max(best[b], best[b - distance] + coins)
    return best[moves]
