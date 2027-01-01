"""p121: recolor the connected area around one pixel, and three variants."""

from collections.abc import Callable, Sequence

_SIDE_STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))
_ALL_STEPS = _SIDE_STEPS + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def recolor_area(image: list[list[int]], sr: int, sc: int, color: int) -> list[list[int]]:
    """Recolor the area of pixel (sr, sc) in place and return the same image.

    The area holds every pixel that can be reached from (sr, sc) by up, down,
    left and right steps over pixels of its original color. Raise ValueError for
    an empty image, rows of different lengths, or a start outside the image.
    """
    _check(image, sr, sc)
    original = image[sr][sc]
    if original == color:
        return image  # Recoloring could not mark visited pixels in this case.

    rows, cols = len(image), len(image[0])
    image[sr][sc] = color
    stack = [(sr, sc)]
    while stack:
        r, c = stack.pop()
        for dr, dc in _SIDE_STEPS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and image[nr][nc] == original:
                # Recolor before the push, so that no pixel is pushed twice.
                image[nr][nc] = color
                stack.append((nr, nc))
    return image


def recolor_area_with_corners(
    image: list[list[int]], sr: int, sc: int, color: int
) -> list[list[int]]:
    """Variant 1: do the same as recolor_area, but pixels also connect at corners.

    Change the image in place and return it. Raise ValueError in the same cases
    as recolor_area.
    """
    _check(image, sr, sc)
    original = image[sr][sc]
    for r, c in _area(image, sr, sc, lambda value: value == original, _ALL_STEPS):
        image[r][c] = color
    return image


def recolor_area_with_tolerance(
    image: list[list[int]], sr: int, sc: int, color: int, tolerance: int
) -> list[list[int]]:
    """Variant 2: recolor the connected pixels whose color is close to the start's.

    A pixel matches when its color differs from the original color of (sr, sc) by
    at most tolerance. Change the image in place and return it. Raise ValueError
    for a negative tolerance and in the same cases as recolor_area.
    """
    _check(image, sr, sc)
    if tolerance < 0:
        raise ValueError("tolerance must not be negative")
    original = image[sr][sc]
    # The new color may match too, so a recolored pixel cannot mark itself as
    # visited. _area keeps its own record, and all changes happen after the walk.
    area = _area(image, sr, sc, lambda value: abs(value - original) <= tolerance, _SIDE_STEPS)
    for r, c in area:
        image[r][c] = color
    return image


def cells_to_recolor(
    image: Sequence[Sequence[int]], sr: int, sc: int, color: int
) -> list[tuple[int, int]]:
    """Variant 3: return the sorted (row, column) pairs that recolor_area would change.

    The image is not modified. Raise ValueError in the same cases as recolor_area.
    """
    _check(image, sr, sc)
    original = image[sr][sc]
    if original == color:
        return []
    return sorted(_area(image, sr, sc, lambda value: value == original, _SIDE_STEPS))


def _check(image: Sequence[Sequence[int]], sr: int, sc: int) -> None:
    """Raise ValueError unless image is a nonempty rectangle that holds (sr, sc)."""
    if not image or not image[0]:
        raise ValueError("the image must have at least one pixel")
    width = len(image[0])
    if any(len(line) != width for line in image):
        raise ValueError("all rows must have the same length")
    # The lower bounds matter: Python would read a negative index from the end.
    if not (0 <= sr < len(image) and 0 <= sc < width):
        raise ValueError(f"pixel ({sr}, {sc}) is outside the image")


def _area(
    image: Sequence[Sequence[int]],
    sr: int,
    sc: int,
    matches: Callable[[int], bool],
    steps: Sequence[tuple[int, int]],
) -> set[tuple[int, int]]:
    """Return the matching pixels connected to (sr, sc). The image is only read."""
    rows, cols = len(image), len(image[0])
    seen = {(sr, sc)}
    stack = [(sr, sc)]
    while stack:
        r, c = stack.pop()
        for dr, dc in steps:
            nr, nc = r + dr, c + dc
            if (
                0 <= nr < rows
                and 0 <= nc < cols
                and (nr, nc) not in seen
                and matches(image[nr][nc])
            ):
                seen.add((nr, nc))
                stack.append((nr, nc))
    return seen
