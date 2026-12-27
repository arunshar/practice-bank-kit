"""w030: Race car with the fewest instructions.

A program is a string over the letters A and R. The car starts at position 0
with speed +1. "A" adds the speed to the position and then doubles the speed.
"R" keeps the position and sets the speed to -1 when it was positive, or to +1
when it was negative.
"""

from __future__ import annotations

from collections import deque


def _check_target(target: int) -> None:
    """Reject anything that is not a plain non-negative integer."""
    # bool is a subclass of int, so True would otherwise pass as the target 1.
    if isinstance(target, bool) or not isinstance(target, int):
        raise ValueError("target must be an integer")
    if target < 0:
        raise ValueError("target must not be negative")


def _choices(distance: int) -> list[tuple[int, str, int]]:
    """List the useful openings for a distance that is not of the form 2^n - 1.

    Each entry is (cost, opening program, distance that is left). After the
    opening, the car has speed size 1 and faces the target again, so what is
    left is the same problem with a smaller distance.
    """
    n = distance.bit_length()
    # Opening 1: drive past the target with n A's, then turn around.
    options = [(n + 1, "A" * n + "R", (1 << n) - 1 - distance)]
    # Opening 2: stop short with n-1 A's, back up with m A's, and turn again.
    for m in range(n - 1):
        left = distance - (1 << (n - 1)) + (1 << m)
        options.append((n + 1 + m, "A" * (n - 1) + "R" + "A" * m + "R", left))
    return options


def _is_direct(distance: int) -> bool:
    """Tell whether distance is 2^n - 1 for some n >= 0, so only A's are needed."""
    return distance & (distance + 1) == 0


def _solve(target: int) -> dict[int, tuple[int, str, int]]:
    """Map every distance that target depends on to (total cost, opening, left)."""
    # Pass 1: collect the distances that can come up. The stack avoids recursion.
    needed = {target}
    stack = [target]
    while stack:
        distance = stack.pop()
        if _is_direct(distance):
            continue
        for _, _, left in _choices(distance):
            if left not in needed:
                needed.add(left)
                stack.append(left)

    # Pass 2: every "left" is smaller than its distance, so go in rising order.
    best: dict[int, tuple[int, str, int]] = {}
    for distance in sorted(needed):
        if _is_direct(distance):
            n = distance.bit_length()
            best[distance] = (n, "A" * n, 0)
        else:
            best[distance] = min(
                (cost + best[left][0], opening, left)
                for cost, opening, left in _choices(distance)
            )
    return best


def _search(target: int) -> tuple[int, int]:
    """Breadth-first search. Return (fewest instructions, states discovered)."""
    if target == 0:
        return 0, 1
    # Some optimal program stays inside 0..2*target (proved in solution.md).
    highest = 2 * target
    start = (0, 1)
    seen = {start}
    queue = deque([(0, 1, 0)])
    while queue:
        position, speed, steps = queue.popleft()
        moves = (
            (position + speed, 2 * speed),
            (position, -1 if speed > 0 else 1),
        )
        for state in moves:
            if state[0] == target:
                return steps + 1, len(seen) + 1
            if 0 <= state[0] <= highest and state not in seen:
                seen.add(state)
                queue.append((state[0], state[1], steps + 1))
    raise AssertionError("every target has a program inside the window")


def run_program(program: str) -> tuple[int, int]:
    """Return the car's (position, speed) after it runs the whole program.

    Raise ValueError if program is not a string or holds any character other
    than "A" and "R". The empty program returns (0, 1).
    """
    if not isinstance(program, str):
        raise ValueError("program must be a string")
    position, speed = 0, 1
    for letter in program:
        if letter == "A":
            position += speed
            speed *= 2
        elif letter == "R":
            speed = -1 if speed > 0 else 1
        else:
            raise ValueError("a program may hold only the letters A and R")
    return position, speed


def min_instructions(target: int) -> int:
    """Return the fewest instructions that leave the car exactly on target.

    Return 0 when target is 0. Raise ValueError if target is negative, is a
    bool, or is not an integer.
    """
    _check_target(target)
    return _solve(target)[target][0]


def shortest_program(target: int) -> str:
    """Return one program of the fewest instructions that ends on target.

    Any program of that length is acceptable. Return "" when target is 0.
    Raise ValueError if target is negative, is a bool, or is not an integer.
    """
    _check_target(target)
    best = _solve(target)
    pieces: list[str] = []
    distance = target
    while distance > 0:
        _, opening, distance = best[distance]
        pieces.append(opening)
    return "".join(pieces)


def min_instructions_cross_check(target: int) -> int:
    """Return the same value as min_instructions, found by a different method.

    It must not call min_instructions. Raise ValueError if target is negative,
    is a bool, or is not an integer.
    """
    _check_target(target)
    return _search(target)[0]


def work_counts(target: int) -> tuple[int, int]:
    """Return how many distinct states each of the two methods stores.

    The second count includes the start state and the state on the target.
    The first number belongs to min_instructions and the second belongs to
    min_instructions_cross_check. Raise ValueError if target is negative, is a
    bool, or is not an integer.
    """
    _check_target(target)
    return len(_solve(target)), _search(target)[1]
