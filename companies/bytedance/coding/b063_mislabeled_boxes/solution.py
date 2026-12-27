"""b063: three boxes with wrong labels.

A box's contents are written as a string of one-letter colors, so "RR" is two red
balls and "RW" is one red and one white. The order of the letters carries no meaning,
and every function returns the letters in sorted order.

An "assignment" is a tuple that gives the true contents of box 0, box 1, and so on.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from fractions import Fraction
from functools import lru_cache
from itertools import permutations

Assignment = tuple[str, ...]

OTHER_COLOR = {"R": "W", "W": "R"}


# ----------------------------------------------------------------------------- checks


def _clean_labels(labels: Sequence[str]) -> Assignment:
    """Sort the letters of each label and reject label lists that make no sense."""
    if not isinstance(labels, (list, tuple)):
        raise ValueError("the labels must be a list or a tuple")
    if not labels:
        raise ValueError("there must be at least one box")
    if any(not isinstance(label, str) or not label for label in labels):
        raise ValueError("each label must be a non-empty string of color letters")
    cleaned = tuple("".join(sorted(label)) for label in labels)
    if len({len(label) for label in cleaned}) != 1:
        raise ValueError("every box must hold the same number of balls")
    if len(set(cleaned)) != len(cleaned):
        raise ValueError("the labels must name different contents")
    return cleaned


def _clean_three_labels(labels: Sequence[str]) -> Assignment:
    """Check that the labels are the three labels of the puzzle, in any order."""
    cleaned = _clean_labels(labels)
    if set(cleaned) != {"RR", "RW", "WW"}:
        raise ValueError("the labels must be RR, WW and RW, each used once")
    return cleaned


# ----------------------------------------------------------------------- base problem


def solve_boxes(labels: Sequence[str], draw: Callable[[int], str]) -> Assignment:
    """Return the true contents of all three boxes.

    `labels[i]` is the wrong label on box i. `draw(i)` takes one ball from box i and
    returns its color, "R" or "W".
    """
    cleaned = _clean_three_labels(labels)

    # The mixed label is wrong, so this box holds two balls of one color.
    mixed_label_box = cleaned.index("RW")
    color = draw(mixed_label_box)
    if not isinstance(color, str) or color not in OTHER_COLOR:
        raise ValueError("a drawn ball must be R or W")
    other = OTHER_COLOR[color]

    contents = [""] * 3
    contents[mixed_label_box] = color * 2
    # This box cannot match its label, and the box above already took color * 2.
    contents[cleaned.index(other * 2)] = "RW"
    # One box and one kind of contents are left.
    contents[cleaned.index(color * 2)] = other * 2
    return tuple(contents)


# ------------------------------------------------------ general model of the puzzle


def possible_assignments(
    labels: Sequence[str], every_label_wrong: bool = True
) -> list[Assignment]:
    """List every assignment that fits the labels, in sorted order.

    The true contents are the labels in some order. With `every_label_wrong` no box may
    match its own label. Without it, the labels say nothing about which box is which.
    """
    cleaned = _clean_labels(labels)
    return sorted(
        order
        for order in permutations(cleaned)
        if not every_label_wrong
        or all(true != label for true, label in zip(order, cleaned))
    )


def boxes_that_settle(labels: Sequence[str]) -> list[int]:
    """Return the boxes from which one draw is sure to settle all the contents.

    Every label is wrong. A box works when no color could come from two assignments.
    """
    assignments = possible_assignments(labels)
    if not assignments:
        raise ValueError("no assignment makes every label wrong")
    good_boxes = []
    for box in range(len(labels)):
        # A color counts once per assignment, however many balls have that color.
        colors = [color for order in assignments for color in set(order[box])]
        if len(colors) == len(set(colors)):
            good_boxes.append(box)
    return good_boxes


def chance_one_draw_settles(labels: Sequence[str], box: int) -> Fraction:
    """Return the chance that one draw from `box` settles all the contents.

    Every label is wrong, the assignments that remain are equally likely, and each
    ball in the box is equally likely to be drawn.
    """
    assignments = possible_assignments(labels)
    if not assignments:
        raise ValueError("no assignment makes every label wrong")
    if isinstance(box, bool) or not isinstance(box, int):
        raise ValueError("the box must be an integer index")
    if not 0 <= box < len(labels):
        raise ValueError("the box index is out of range")
    settled = 0
    for order in assignments:
        for color in order[box]:
            # The draw settles the puzzle when one assignment can produce this color.
            settled += sum(color in rival[box] for rival in assignments) == 1
    return Fraction(settled, len(assignments) * len(labels[box]))


def fewest_draws(assignments: Iterable[Assignment]) -> int:
    """Return the fewest draws that settle the contents in the worst case.

    `assignments` lists every assignment that is still possible. Each draw may depend on
    the earlier colors, and a drawn ball stays out of its box. The search tries every
    box and every color, so it is meant for a few small boxes. The recursion depth
    is at most the total number of balls plus one.
    """
    assignments = list(assignments)
    for order in assignments:
        # A plain string here is usually a one-box tuple with its comma missing.
        if not isinstance(order, (list, tuple)):
            raise ValueError("each assignment must be a tuple of boxes")
        if any(not isinstance(box, str) for box in order):
            raise ValueError("each box must be a string of color letters")
    worlds = {tuple("".join(sorted(box)) for box in order) for order in assignments}
    if not worlds:
        raise ValueError("there must be at least one possible assignment")
    if len({tuple(len(box) for box in order) for order in worlds}) != 1:
        raise ValueError("the assignments must agree on the size of each box")

    @lru_cache(maxsize=None)
    def search(state: frozenset[tuple[Assignment, Assignment]]) -> int:
        # Each pair is (full assignment, balls that would still be in the boxes).
        if len(state) == 1:
            return 0
        some_remaining = next(iter(state))[1]
        best: int | None = None
        for box in range(len(some_remaining)):
            if not some_remaining[box]:
                continue  # The box is empty.
            colors = {color for _, remaining in state for color in remaining[box]}
            worst = 0
            for color in colors:
                after = frozenset(
                    (full, _take(remaining, box, color))
                    for full, remaining in state
                    if color in remaining[box]
                )
                worst = max(worst, 1 + search(after))
            if best is None or worst < best:
                best = worst
        # Two different assignments differ in some box that is not yet empty.
        assert best is not None
        return best

    return search(frozenset((order, order) for order in worlds))


def _take(remaining: Assignment, box: int, color: str) -> Assignment:
    """Remove one ball of `color` from `box`."""
    smaller = remaining[box].replace(color, "", 1)
    return remaining[:box] + (smaller,) + remaining[box + 1 :]


if __name__ == "__main__":
    truth = ("WW", "RW", "RR")
    print(solve_boxes(["RR", "WW", "RW"], lambda box: truth[box][0]))
