"""Terrain rendering and water drop simulation.

The module draws a terrain as a text column chart, simulates water that falls one
unit at a time, and offers three variants: a rule that prefers the lower side, a
terrain without end walls, and a layer based version for very large amounts of water.
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

GROUND = "+"
WATER = "W"
AIR = " "

LEFT = -1
RIGHT = 1


def _require_whole(values: Sequence[int], name: str) -> None:
    """Raise ValueError unless every value is a whole number of at least 0."""
    for value in values:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be whole numbers >= 0, got {value!r}")


def _validate_drop(heights: Sequence[int], units: int, column: int) -> None:
    """Raise ValueError when a drop cannot be simulated."""
    _require_whole(heights, "heights")
    _require_whole([units], "units")
    _require_whole([column], "column")
    if column >= len(heights):
        raise ValueError(f"column {column} is outside a terrain of {len(heights)} columns")


def render_terrain(heights: Sequence[int], water: Optional[Sequence[int]] = None) -> str:
    """Return the terrain as text, highest row first.

    Every row has one character per column. Water is drawn on top of the ground, and a
    full row of ground lies under all columns.
    Raise ValueError for bad entries or when the two lengths differ.
    """
    _require_whole(heights, "heights")
    water = water or [0] * len(heights)
    _require_whole(water, "water")
    if len(water) != len(heights):
        raise ValueError("heights and water must have the same length")

    surface = [ground + wet for ground, wet in zip(heights, water)]
    rows = []
    for level in range(max(surface, default=0), 0, -1):
        row = []
        for ground, top in zip(heights, surface):
            if level <= ground:
                row.append(GROUND)
            elif level <= top:
                row.append(WATER)
            else:
                row.append(AIR)
        rows.append("".join(row))
    if heights:
        rows.append(GROUND * len(heights))
    return "\n".join(rows)


def _flow(levels: Sequence[int], column: int, step: int) -> Tuple[int, bool]:
    """Follow the surface from `column` in one direction while it does not rise.

    Return the nearest column with the lowest level on the path, and whether the
    path reaches the end of the terrain.
    """
    lowest = current = column
    while 0 <= current + step < len(levels):
        following = current + step
        if levels[following] > levels[current]:
            return lowest, False
        if levels[following] < levels[lowest]:
            lowest = following
        current = following
    return lowest, True


def drop_water(heights: Sequence[int], units: int, column: int) -> List[int]:
    """Return the water on each column after `units` units fall on `column`.

    Each unit tries the left side, then the right side, and otherwise stays. Both
    ends of the terrain are walls. The input is not changed.
    """
    _validate_drop(heights, units, column)
    levels = list(heights)
    for _ in range(units):
        target, _ = _flow(levels, column, LEFT)
        if target == column:
            target, _ = _flow(levels, column, RIGHT)
        levels[target] += 1
    return [level - ground for level, ground in zip(levels, heights)]


def dump_water(terrain: Sequence[int], water_amount: int, column: int) -> str:
    """Return the picture of the terrain after all the water has settled."""
    return render_terrain(terrain, drop_water(terrain, water_amount, column))


def drop_water_lower_side(heights: Sequence[int], units: int, column: int) -> List[int]:
    """Return the water on each column when each unit takes the side with the lower place.

    Equal places go to the left. The other rules are those of drop_water.
    """
    _validate_drop(heights, units, column)
    levels = list(heights)
    for _ in range(units):
        targets = [_flow(levels, column, step)[0] for step in (LEFT, RIGHT)]
        levels[min(targets, key=lambda place: levels[place])] += 1
    return [level - ground for level, ground in zip(levels, heights)]


def drop_water_open_edges(
    heights: Sequence[int], units: int, column: int
) -> Tuple[List[int], int]:
    """Return (water per column, lost units) for a terrain without end walls.

    A unit that can reach an end of the terrain without going up is lost.
    """
    _validate_drop(heights, units, column)
    levels = list(heights)
    lost = 0
    for poured in range(units):
        target, escaped = column, False
        for step in (LEFT, RIGHT):
            target, escaped = _flow(levels, column, step)
            if target != column or escaped:
                break
        if target == column and escaped:
            # The surface is unchanged, so the remaining units take the same path.
            lost = units - poured
            break
        levels[target] += 1
    return [level - ground for level, ground in zip(levels, heights)], lost


class _Slope:
    """The reachable surface on one side of the drop column.

    `steps` holds [level, width] pairs from the drop column outward. The levels go
    down along the list, so the last step is the one that receives water.
    """

    def __init__(self, ground: Sequence[int]) -> None:
        self.ground = ground
        self.steps: List[List[int]] = []
        self.reached = 0

    def barrier(self) -> Optional[int]:
        """Return the level of the first column not reached yet, or None at the end."""
        if self.reached == len(self.ground):
            return None
        return self.ground[self.reached]

    def advance(self, middle: int) -> None:
        """Add every column that water can reach without going up."""
        while self.reached < len(self.ground):
            level = self.steps[-1][0] if self.steps else middle
            following = self.ground[self.reached]
            if following > level:
                break
            if self.steps and following == level:
                self.steps[-1][1] += 1
            else:
                self.steps.append([following, 1])
            self.reached += 1

    def pour(self, units: int, middle: int) -> int:
        """Fill this side up to level `middle` and return the unused units."""
        self.advance(middle)
        while units and self.steps and self.steps[-1][0] < middle:
            level, width = self.steps[-1]
            above = self.steps[-2][0] if len(self.steps) > 1 else middle
            barrier = self.barrier()
            ceiling = above if barrier is None else min(above, barrier)
            layers = min(ceiling - level, units // width)
            if layers == 0:
                self.steps[-1:] = [[level + 1, units], [level, width - units]]
                return 0
            units -= layers * width
            self.steps[-1][0] += layers
            if len(self.steps) > 1 and self.steps[-1][0] == above:
                self.steps.pop()
                self.steps[-1][1] += width
            self.advance(middle)
        return units

    def surface(self) -> List[int]:
        """Return the level of every column on this side, nearest first."""
        levels = [level for level, width in self.steps for _ in range(width)]
        levels.extend(self.ground[self.reached:])
        return levels


def drop_water_bulk(heights: Sequence[int], units: int, column: int) -> List[int]:
    """Return the same list as drop_water in time linear in the number of columns.

    Water is added in whole layers, so `units` can be as large as 10**18.
    """
    _validate_drop(heights, units, column)
    middle = heights[column]
    left = _Slope(heights[:column][::-1])
    right = _Slope(heights[column + 1:])
    while units:
        units = left.pour(units, middle)
        units = right.pour(units, middle)
        if not units:
            break
        # Both sides are level with the drop column, so the pool rises as one.
        width = left.reached + 1 + right.reached
        layers = units // width
        barriers = [b for b in (left.barrier(), right.barrier()) if b is not None]
        if barriers:
            layers = min(layers, min(barriers) - middle)
        if layers > 0:
            units -= layers * width
            middle += layers
            for side in (left, right):
                if side.steps:
                    side.steps[0][0] += layers
        else:
            middle += 1
            units -= 1
    levels = left.surface()[::-1] + [middle] + right.surface()
    return [level - ground for level, ground in zip(levels, heights)]


if __name__ == "__main__":
    print(dump_water([5, 4, 3, 2, 1, 3, 4, 0, 3, 4], 8, 1))
