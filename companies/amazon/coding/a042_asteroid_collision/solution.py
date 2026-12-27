"""a042: Asteroid collision.

Rules shared by every function (see Assumptions in question.md):
  * The absolute value is the size. Positive moves right, negative moves left.
  * Only a right-mover with a left-mover somewhere to its right can collide.
  * The smaller asteroid is destroyed, and equal sizes destroy both.
  * A zero or a non-integer entry raises ValueError.
"""

from __future__ import annotations

from typing import Iterable, Optional


# --------------------------------------------------------------------------
# Input checks
# --------------------------------------------------------------------------
def _check_one(value: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value == 0:
        raise ValueError(f"an asteroid must be a nonzero integer, got {value!r}")


def _checked(asteroids: Iterable[int]) -> list[int]:
    """Return a new list of the asteroids, or raise ValueError."""
    values = list(asteroids)
    for value in values:
        _check_one(value)
    return values


# --------------------------------------------------------------------------
# Base problem
# --------------------------------------------------------------------------
def asteroid_collision(asteroids: Iterable[int]) -> list[int]:
    """Return the asteroids left after all collisions, from left to right.

    The input is not changed. A zero or non-integer entry raises ValueError.
    """
    # Invariant: `stack` holds the survivors of the prefix read so far. It is
    # some left-movers followed by some right-movers, so nothing in it collides.
    stack: list[int] = []
    for current in _checked(asteroids):
        alive = True
        # Only a left-mover that faces a right-mover can collide.
        while alive and current < 0 and stack and stack[-1] > 0:
            top, size = stack[-1], -current
            if top <= size:
                stack.pop()          # the right-mover is destroyed
            if top >= size:
                alive = False        # the current asteroid is destroyed
        if alive:
            stack.append(current)
    return stack


# --------------------------------------------------------------------------
# Variant 1: the rule for one meeting in its own function
# --------------------------------------------------------------------------
def collide(right_mover: int, left_mover: int) -> Optional[int]:
    """Return the survivor of one meeting with its sign, or None for a tie.

    Raise ValueError unless right_mover is a positive integer and left_mover
    is a negative integer.
    """
    _check_one(right_mover)
    _check_one(left_mover)
    if right_mover < 0 or left_mover > 0:
        raise ValueError("collide needs a right-mover first and a left-mover second")
    total = right_mover + left_mover
    if total == 0:
        return None
    return right_mover if total > 0 else left_mover


def asteroid_collision_with_helper(asteroids: Iterable[int]) -> list[int]:
    """Return the same result as asteroid_collision, using collide."""
    stack: list[int] = []
    for value in _checked(asteroids):
        # `current` is whatever still has to be placed. None means nothing.
        current: Optional[int] = value
        while current is not None and current < 0 and stack and stack[-1] > 0:
            # Take the right-mover off. If it wins, it becomes `current`, the
            # loop ends because it is positive, and it goes back on.
            current = collide(stack.pop(), current)
        if current is not None:
            stack.append(current)
    return stack


# --------------------------------------------------------------------------
# Variant 2: the winner shrinks
# --------------------------------------------------------------------------
def asteroid_collision_with_damage(asteroids: Iterable[int]) -> list[int]:
    """Return the survivors when a winner shrinks by the size of the loser.

    Each survivor is given with its remaining size and its original sign.
    """
    stack: list[int] = []
    for current in _checked(asteroids):
        while current < 0 and stack and stack[-1] > 0:
            # The signs are opposite, so the sum is the winner's new value.
            current += stack.pop()
        if current != 0:             # zero means that both were destroyed
            stack.append(current)
    return stack


# --------------------------------------------------------------------------
# Variant 3: who destroyed whom
# --------------------------------------------------------------------------
def destroyed_by(asteroids: Iterable[int]) -> list[Optional[int]]:
    """Return, for each asteroid, the index of the one that destroyed it.

    A survivor gets None. In a tie, each of the two asteroids names the other.
    """
    values = _checked(asteroids)
    destroyer: list[Optional[int]] = [None] * len(values)
    right_movers: list[int] = []     # indices of right-movers still alive
    for i, value in enumerate(values):
        if value > 0:
            right_movers.append(i)
            continue
        while right_movers and destroyer[i] is None:
            j = right_movers[-1]
            if values[j] <= -value:
                destroyer[j] = i
                right_movers.pop()
            if values[j] >= -value:
                destroyer[i] = j
    return destroyer


# --------------------------------------------------------------------------
# Variant 4: reuse the input list
# --------------------------------------------------------------------------
def settle_in_place(asteroids: list[int]) -> None:
    """Change the list so that it holds only the survivors, and return None.

    On a bad entry, raise ValueError and leave the list as it was.
    """
    for value in asteroids:
        _check_one(value)
    # asteroids[:size] plays the role of the stack. size never passes the read
    # position, so no unread value is overwritten.
    size = 0
    for read in range(len(asteroids)):
        current = asteroids[read]
        alive = True
        while alive and current < 0 and size > 0 and asteroids[size - 1] > 0:
            top = asteroids[size - 1]
            if top <= -current:
                size -= 1
            if top >= -current:
                alive = False
        if alive:
            asteroids[size] = current
            size += 1
    del asteroids[size:]


# --------------------------------------------------------------------------
# Follow-up 3: asteroids that keep arriving
# --------------------------------------------------------------------------
class AsteroidStream:
    """Hold the survivors while new asteroids arrive at the right end."""

    def __init__(self) -> None:
        """Start with no asteroids."""
        self._stack: list[int] = []

    def add(self, asteroid: int) -> None:
        """Add one asteroid at the right end and settle all collisions.

        Raise ValueError for a zero or a non-integer, and change nothing.
        """
        _check_one(asteroid)
        while asteroid < 0 and self._stack and self._stack[-1] > 0:
            top = self._stack[-1]
            if top <= -asteroid:
                self._stack.pop()
            if top >= -asteroid:
                return
        self._stack.append(asteroid)

    def survivors(self) -> list[int]:
        """Return a new list of the current survivors, from left to right."""
        return list(self._stack)


# --------------------------------------------------------------------------
# Follow-up 4: join the answers of two neighboring parts
# --------------------------------------------------------------------------
def merge_survivors(left: Iterable[int], right: Iterable[int]) -> list[int]:
    """Return the survivors when `right` stands directly to the right of `left`.

    Both arguments must be settled already. Raise ValueError if a collision is
    still possible inside either one. The inputs are not changed.
    """
    result, incoming = _checked(left), _checked(right)
    for part in (result, incoming):
        if any(a > 0 > b for a, b in zip(part, part[1:])):
            raise ValueError("both parts must be settled before they are merged")
    for position, current in enumerate(incoming):
        if current > 0:
            # The rest of `right` moves right, so nothing else can collide.
            result.extend(incoming[position:])
            break
        alive = True
        while alive and result and result[-1] > 0:
            top = result[-1]
            if top <= -current:
                result.pop()
            if top >= -current:
                alive = False
        if alive:
            result.append(current)
    return result
