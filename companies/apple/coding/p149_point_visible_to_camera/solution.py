"""p149: decide whether a 3D point is visible to a camera."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from fractions import Fraction

Vector = Sequence  # three real numbers
Matrix = Sequence[Sequence]  # three rows of three real numbers


def _check_matrix(name: str, matrix: Matrix) -> None:
    if len(matrix) != 3 or any(len(row) != 3 for row in matrix):
        raise ValueError(f"{name} must have 3 rows of 3 numbers")


def _check_vector(name: str, vector: Vector) -> None:
    if len(vector) != 3:
        raise ValueError(f"{name} must have 3 numbers")


def _dot(a: Vector, b: Vector):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _inside(width, height, u_w, v_w, w) -> bool:
    """Test 0 <= u_w / w < width and 0 <= v_w / w < height without dividing."""
    if w == 0:
        return False  # the pixel is not defined
    if w < 0:  # u and v do not change when all three numbers change sign
        u_w, v_w, w = -u_w, -v_w, -w
    return 0 <= u_w < width * w and 0 <= v_w < height * w


def is_visible(width, height, K: Matrix, R: Matrix, t: Vector, X: Vector) -> bool:
    """Return True when the world point X lies in front of the camera and in the image."""
    _check_matrix("K", K)
    _check_matrix("R", R)
    _check_vector("t", t)
    _check_vector("X", X)
    camera = [_dot(R[i], X) + t[i] for i in range(3)]
    if camera[2] <= 0:
        return False
    return _inside(width, height, *(_dot(K[i], camera) for i in range(3)))


def _number(word: str) -> Fraction:
    """Read a decimal exactly. Fractions keep 0.1 exact, so the image border is exact too."""
    if "/" in word:  # Fraction would accept 1/2 and fail in another way on 1/0
        raise ValueError(f"not a decimal number: {word}")
    return Fraction(word)


def check_from_text(text: str) -> str:
    """Return "True" or "False" for the nine input lines."""
    rows = [line.split() for line in text.split("\n") if line.strip()]
    if [len(row) for row in rows] != [2, 3, 3, 3, 3, 3, 3, 3, 3]:
        raise ValueError("expected 9 lines with 2, 3, 3, 3, 3, 3, 3, 3 and 3 numbers")
    numbers = [[_number(word) for word in row] for row in rows]
    (width, height), K, R, t, X = numbers[0], numbers[1:4], numbers[4:7], numbers[7], numbers[8]
    return str(is_visible(width, height, K, R, t, X))


def visible_points(width, height, K: Matrix, R: Matrix, t: Vector,
                   points: Sequence[Vector]) -> list[bool]:
    """Variant 1: return one answer per point, for one camera."""
    _check_matrix("K", K)
    _check_matrix("R", R)
    _check_vector("t", t)
    columns = list(zip(*R))
    KR = [[_dot(K[i], columns[j]) for j in range(3)] for i in range(3)]
    Kt = [_dot(K[i], t) for i in range(3)]
    result = []
    for X in points:
        _check_vector("point", X)
        result.append(_dot(R[2], X) + t[2] > 0
                      and _inside(width, height, *(_dot(KR[i], X) + Kt[i] for i in range(3))))
    return result


def is_visible_from_pose(width, height, K: Matrix, rotation: Matrix, center: Vector,
                         X: Vector) -> bool:
    """Variant 2: return the answer when the pose maps camera to world coordinates."""
    _check_matrix("rotation", rotation)
    _check_vector("center", center)
    _check_vector("X", X)
    # The inverse of a rotation is its transpose, so Xc = rotation^T (X - center).
    offset = [X[i] - center[i] for i in range(3)]
    return is_visible(width, height, K, list(zip(*rotation)), (0, 0, 0), offset)


def is_visible_in_depth_map(depth: Sequence[Sequence], K: Matrix, R: Matrix, t: Vector,
                            X: Vector, tolerance=0) -> bool:
    """Variant 3: return True when no surface in the depth map hides the point.

    depth[row][column] is the camera z of the nearest surface seen by that pixel.
    """
    height = len(depth)
    width = len(depth[0]) if height else 0
    if any(len(row) != width for row in depth):
        raise ValueError("all rows of the depth map must have the same length")
    if tolerance < 0:
        raise ValueError("tolerance must not be negative")
    if not is_visible(width, height, K, R, t, X):
        return False
    camera = [_dot(R[i], X) + t[i] for i in range(3)]
    u_w, v_w, w = (_dot(K[i], camera) for i in range(3))
    # With floats, a quotient just below the border can round up to it.
    column = min(int(u_w / w), width - 1)
    row = min(int(v_w / w), height - 1)
    return camera[2] <= depth[row][column] + tolerance


if __name__ == "__main__":
    print(check_from_text(sys.stdin.read()))
