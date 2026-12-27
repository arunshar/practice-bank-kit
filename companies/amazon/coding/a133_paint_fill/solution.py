"""a133: paint a connected area of a picture, as a paint bucket tool does."""

from __future__ import annotations

from collections.abc import Callable, Sequence

_SIDE_STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))
_ALL_STEPS = _SIDE_STEPS + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _check(image: Sequence[Sequence[int]], row: int, col: int) -> None:
    """Raise ValueError unless image is a non-empty rectangle that holds (row, col)."""
    if not image or not image[0]:
        raise ValueError("the image must have at least one cell")
    width = len(image[0])
    if any(len(line) != width for line in image):
        raise ValueError("all rows must have the same length")
    # The lower bounds matter: Python would read a negative index from the end.
    if not (0 <= row < len(image) and 0 <= col < width):
        raise ValueError(f"cell ({row}, {col}) is outside the image")


def paint_fill(
    image: list[list[int]], row: int, col: int, new_color: int
) -> list[list[int]]:
    """Paint the area of the clicked cell in place and return the same image.

    The area holds every cell that can be reached from (row, col) by up, down,
    left and right steps over cells of the clicked cell's old color. Nothing
    changes when that color already equals new_color. Raise ValueError for an
    empty image, rows of different lengths, or a cell outside the image.
    """
    _check(image, row, col)
    old_color = image[row][col]
    if old_color == new_color:
        return image  # Painting could not mark visited cells in this case.

    rows, cols = len(image), len(image[0])
    image[row][col] = new_color
    stack = [(row, col)]
    while stack:
        r, c = stack.pop()
        for dr, dc in _SIDE_STEPS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and image[nr][nc] == old_color:
                # Paint before the push, so that no cell is pushed twice.
                image[nr][nc] = new_color
                stack.append((nr, nc))
    return image


def _area(
    image: Sequence[Sequence[int]],
    row: int,
    col: int,
    matches: Callable[[int], bool],
    steps: Sequence[tuple[int, int]],
) -> set[tuple[int, int]]:
    """Return the matching cells connected to (row, col); the image is only read."""
    rows, cols = len(image), len(image[0])
    seen = {(row, col)}
    stack = [(row, col)]
    while stack:
        r, c = stack.pop()
        for dr, dc in steps:
            cell = (nr, nc) = (r + dr, c + dc)
            if (
                0 <= nr < rows
                and 0 <= nc < cols
                and cell not in seen
                and matches(image[nr][nc])
            ):
                seen.add(cell)
                stack.append(cell)
    return seen


def paint_fill_with_corners(
    image: list[list[int]], row: int, col: int, new_color: int
) -> list[list[int]]:
    """Do the same as paint_fill, but let cells that touch at a corner connect.

    Paint in place and return the same image. Raise ValueError in the same cases
    as paint_fill.
    """
    _check(image, row, col)
    old_color = image[row][col]
    if old_color != new_color:
        for r, c in _area(image, row, col, lambda v: v == old_color, _ALL_STEPS):
            image[r][c] = new_color
    return image


def paint_fill_with_tolerance(
    image: list[list[int]], row: int, col: int, new_color: int, tolerance: int
) -> list[list[int]]:
    """Paint the connected cells whose color is close to the clicked cell's color.

    A cell matches when its color differs from the clicked cell's old color by at
    most tolerance. Steps go up, down, left and right over matching cells. Paint
    in place and return the same image. Raise ValueError for a negative tolerance
    and in the same cases as paint_fill.
    """
    _check(image, row, col)
    if tolerance < 0:
        raise ValueError("tolerance must not be negative")
    base = image[row][col]
    # The new color may match too, so a painted cell cannot mark itself as visited.
    # _area keeps its own record, and all painting happens after the walk.
    area = _area(image, row, col, lambda v: abs(v - base) <= tolerance, _SIDE_STEPS)
    for r, c in area:
        image[r][c] = new_color
    return image


def cells_to_paint(
    image: Sequence[Sequence[int]], row: int, col: int, new_color: int
) -> list[tuple[int, int]]:
    """Return the sorted (row, col) pairs whose color paint_fill would change.

    The image is not modified. The list is empty when the clicked cell already
    has new_color. Raise ValueError in the same cases as paint_fill.
    """
    _check(image, row, col)
    old_color = image[row][col]
    if old_color == new_color:
        return []
    return sorted(_area(image, row, col, lambda v: v == old_color, _SIDE_STEPS))
