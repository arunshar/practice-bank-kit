"""Terrain rendering and water drop simulation (h011)."""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

GROUND = "+"
WATER = "W"
AIR = " "


def _check_heights(heights: Sequence[int], name: str = "heights") -> None:
    """Raise ValueError unless every entry is a whole number of at least 0."""
    for value in heights:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must hold whole numbers >= 0, got {value!r}")


def _check_drop(heights: Sequence[int], units: int, column: int) -> None:
    """Raise ValueError for a bad terrain, a bad amount or a bad column."""
    _check_heights(heights)
    _check_heights([units], "units")
    _check_heights([column], "column")  # a negative index would wrap around
    if column >= len(heights):
        raise ValueError(f"column {column} is outside 0..{len(heights) - 1}")


def render_terrain(heights: Sequence[int], water: Optional[Sequence[int]] = None) -> str:
    """Return the terrain as text, with the highest row first.

    Each column shows heights[i] GROUND characters from the bottom, then water[i]
    WATER characters, then AIR up to the top row. A full row of GROUND lies under all
    columns. Rows are joined with a newline, and every row has len(heights)
    characters. The top row holds the highest ground or water. An empty terrain
    gives "".
    With water=None the terrain is dry. Raise ValueError for a negative or
    non-integer entry, or when the two lengths differ.
    """
    _check_heights(heights)
    if water is None:
        water = [0] * len(heights)
    _check_heights(water, "water")
    if len(water) != len(heights):
        raise ValueError("water and heights must have the same length")

    top = max((h + w for h, w in zip(heights, water)), default=0)
    rows = []
    for level in range(top, 0, -1):  # level 1 is the bottom row
        rows.append("".join(
            GROUND if level <= h else WATER if level <= h + w else AIR
            for h, w in zip(heights, water)))
    if heights:
        rows.append(GROUND * len(heights))  # the base row, so a height of 0 shows one character
    return "\n".join(rows)


def _lowest_reachable(levels: Sequence[int], column: int, step: int) -> Tuple[int, bool]:
    """Walk from column in one direction for as long as the surface does not rise.

    Return the first column that has the lowest level seen (column itself when
    nothing is lower), and whether the walk ran past the end of the terrain.
    """
    best = here = column
    while 0 <= here + step < len(levels):
        if levels[here + step] > levels[here]:
            return best, False
        here += step
        if levels[here] < levels[best]:  # strict, so a tie keeps the nearer column
            best = here
    return best, True


def drop_water(heights: Sequence[int], units: int, column: int) -> List[int]:
    """Return how many units of water rest on each column after the drop.

    The units fall on `column` one at a time, and both ends of the terrain are
    walls. Each unit prefers a lower place on the left, then a lower place on the
    right, and otherwise rests on `column`. The input list is not changed.
    Raise ValueError for a bad height, a negative amount or a column outside the
    terrain.
    """
    _check_drop(heights, units, column)
    levels = list(heights)  # ground plus water
    for _ in range(units):
        place = column
        for step in (-1, 1):
            place, _past_end = _lowest_reachable(levels, column, step)
            if place != column:
                break
        levels[place] += 1
    return [level - ground for level, ground in zip(levels, heights)]


def dump_water(terrain: Sequence[int], water_amount: int, column: int) -> str:
    """Return the text picture of the terrain after the water of drop_water settles."""
    return render_terrain(terrain, drop_water(terrain, water_amount, column))


def drop_water_lower_side(heights: Sequence[int], units: int, column: int) -> List[int]:
    """Return the water on each column when every unit prefers the side with the lower place.

    The left side wins when the lowest places on both sides are equally low. All other
    rules and errors match drop_water.
    """
    _check_drop(heights, units, column)
    levels = list(heights)
    for _ in range(units):
        left, _past_end = _lowest_reachable(levels, column, -1)
        right, _past_end = _lowest_reachable(levels, column, 1)
        # When a side has nothing lower, its place is the drop column itself.
        levels[right if levels[right] < levels[left] else left] += 1
    return [level - ground for level, ground in zip(levels, heights)]


def drop_water_open_edges(
    heights: Sequence[int], units: int, column: int
) -> Tuple[List[int], int]:
    """Return (water per column, units lost) when the terrain has no end walls.

    The rules match drop_water, except that the ground outside the terrain is
    lower than everything. A unit that can reach an end without going up runs off
    and is lost. Raise ValueError in the same cases as drop_water.
    """
    _check_drop(heights, units, column)
    levels = list(heights)
    lost = 0
    for used in range(units):
        place, runs_off = column, False
        for step in (-1, 1):
            place, runs_off = _lowest_reachable(levels, column, step)
            if runs_off or place != column:
                break
        if runs_off:
            # A lost unit changes nothing, so every later unit is lost as well.
            lost = units - used
            break
        levels[place] += 1
    return [level - ground for level, ground in zip(levels, heights)], lost


class _Side:
    """The surface on one side of the drop column, as a stack of flat steps.

    steps[k] = [level, width]. Steps are listed from the drop column outward and
    each is lower than the one before it. Only the last step can receive water.
    """

    def __init__(self, ground: Sequence[int]) -> None:
        self.ground = ground  # nearest column first
        self.steps: List[List[int]] = []
        self.scanned = 0  # columns that already belong to a step

    def wall(self) -> Optional[int]:
        """Level of the next unscanned column, or None at the end of the terrain."""
        return self.ground[self.scanned] if self.scanned < len(self.ground) else None

    def extend(self, column_level: int) -> None:
        """Take in every column that water can now reach without going up."""
        while True:
            wall = self.wall()
            level = self.steps[-1][0] if self.steps else column_level
            if wall is None or wall > level:
                return
            if self.steps and wall == level:
                self.steps[-1][1] += 1
            else:
                self.steps.append([wall, 1])
            self.scanned += 1

    def fill(self, units: int, column_level: int) -> int:
        """Pour until this side is level with the drop column. Return what is left."""
        self.extend(column_level)
        while units and self.steps and self.steps[-1][0] < column_level:
            step = self.steps[-1]
            level, width = step
            before = self.steps[-2][0] if len(self.steps) > 1 else column_level
            wall = self.wall()
            target = before if wall is None else min(before, wall)
            layers = min(target - level, units // width)
            if layers == 0:
                return self._spread_part_layer(units)
            units -= layers * width
            step[0] += layers
            if len(self.steps) > 1 and step[0] == before:
                self.steps.pop()
                self.steps[-1][1] += width
            self.extend(column_level)
        return units

    def _spread_part_layer(self, units: int) -> int:
        """Put fewer units than one layer on the nearest columns of the last step."""
        level, width = self.steps.pop()
        self.steps.append([level + 1, units])
        self.steps.append([level, width - units])
        return 0

    def levels(self) -> List[int]:
        """Final surface level of each column, nearest first."""
        flat = [level for level, width in self.steps for _ in range(width)]
        return flat + list(self.ground[self.scanned:])


def drop_water_bulk(heights: Sequence[int], units: int, column: int) -> List[int]:
    """Return exactly what drop_water returns, for very large amounts of water.

    `units` can be as large as 10**18 and the terrain can have 10**5 columns.
    Raise ValueError in the same cases as drop_water.
    """
    _check_drop(heights, units, column)
    middle = heights[column]
    left = _Side(heights[:column][::-1])
    right = _Side(heights[column + 1:])
    while units:
        units = left.fill(units, middle)
        units = right.fill(units, middle)
        if not units:
            break
        # Both sides are now one flat step at level `middle`, or an immediate wall.
        width = 1 + left.scanned + right.scanned
        walls = [w for w in (left.wall(), right.wall()) if w is not None]
        layers = units // width
        if walls:
            # Stop one layer below the lower wall. During the layer that reaches a
            # left wall, water can cross it before the right side gets its share.
            layers = min(layers, min(walls) - middle - 1)
        if layers:
            units -= layers * width
            middle += layers
            for side in (left, right):
                if side.steps:
                    side.steps[0][0] += layers
        else:
            # Less than one layer is left, or the next layer reaches a wall. The
            # drop column takes one unit, and the next pass serves left, then right.
            middle += 1
            units -= 1
    levels = left.levels()[::-1] + [middle] + right.levels()
    return [level - ground for level, ground in zip(levels, heights)]


if __name__ == "__main__":
    demo = [5, 4, 3, 2, 1, 3, 4, 0, 3, 4]
    print(render_terrain(demo), end="\n\n")
    print(dump_water(demo, 8, 1))
