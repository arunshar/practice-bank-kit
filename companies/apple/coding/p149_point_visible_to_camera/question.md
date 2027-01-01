# p149: Decide whether a 3D point is visible to a camera

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** computer vision, video team | **Level:** PhD new graduate | **Round:** not stated | **Difficulty:** not stated | **Reported frequency:** not shown | **Reported:** Dec 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Dec 2026). The page gives a full statement, one example and constraints. It shows no variant and no follow-up. The role and level come from the title of the one interview report that the page links to this question.

## Problem

You have a pinhole camera and one point in the world. Decide whether the camera sees the point.

The inputs are:

- `W` and `H`, the width and height of the image in pixels.
- `K`, the 3x3 intrinsic matrix. It turns camera coordinates into pixel coordinates.
- `R` and `t`, a 3x3 rotation and a vector of 3 numbers. They turn world coordinates into camera coordinates: $X_c = R X + t$.
- `X`, the point in world coordinates, as 3 numbers.

The point is visible when both of these rules hold:

1. It lies in front of the camera. The third camera coordinate $z$ is greater than 0.
2. Its pixel lies inside the image. Compute $[u', v', w]^T = K X_c$, then $u = u'/w$ and $v = v'/w$. The pixel is inside when $0 \le u < W$ and $0 \le v < H$.

Ignore other objects that could block the view.

**Input as text:** Line 1 holds `W H`. Lines 2 to 4 hold the rows of `K`. Lines 5 to 7 hold the rows of `R`. Line 8 holds `t`, and line 9 holds `X`. The output is `True` or `False`.

For practice, write `is_visible(width, height, K, R, t, X) -> bool` and `check_from_text(text) -> str`.

## Examples

Row 1 comes from the source. The others are mine. All rows use `W = 640`, `H = 480` and `K = [[100,0,320],[0,100,240],[0,0,1]]`. `I` is the identity matrix, and `D` is the rotation `[[-1,0,0],[0,1,0],[0,0,-1]]`.

| # | R | t | X | Result | Reason |
|---|---|---|---|---|---|
| 1 | `I` | `(0,0,0)` | `(0,0,5)` | `True` | The pixel is (320, 240). |
| 2 | `I` | `(0,0,0)` | `(0,0,-5)` | `False` | The point is behind the camera, although the formula also gives (320, 240). |
| 3 | `I` | `(0,0,0)` | `(-16,0,5)` | `True` | The pixel has $u = 0$, and the left border counts as inside. |
| 4 | `I` | `(0,0,0)` | `(16,0,5)` | `False` | The pixel has $u = 640$, and the right border is outside. |
| 5 | `D` | `(0,0,0)` | `(0,0,-5)` | `True` | The camera looks the other way, so $X_c = (0,0,5)$. |
| 6 | `I` | `(0.1,0,0)` | `(-4.9,0,1.5)` | `True` | The exact value is $u = 0$. |

The source example as text:

```text
640 480
100 0 320
0 100 240
0 0 1
1 0 0
0 1 0
0 0 1
0 0 0
0 0 5
```

## Constraints

These come from the source.

- There is one query, and it should take constant time.
- Every number can be a decimal, and it lies between -10,000 and 10,000.

## Variants

All three are my own additions.

1. **Many points:** One camera sees a long list of points. Write `visible_points(width, height, K, R, t, points)`, which returns one answer per point. Do as little work per point as you can.
2. **The other pose convention:** You now get the pose of the camera in the world, so $X = Q X_c + c$. The rotation is $Q$, and the camera stands at $c$. Write `is_visible_from_pose(width, height, K, rotation, center, X)`.
3. **Blocked view:** You also get a depth map. The entry `depth[row][column]` is the camera $z$ of the nearest surface that this pixel sees, or infinity when there is none. The point is visible when it also lies no farther than that surface plus a tolerance. Write `is_visible_in_depth_map(depth, K, R, t, X, tolerance=0)`. The size of the map gives `W` and `H`.

## Follow-ups

These are my own practice questions.

1. Your numbers are floats, and a point lies exactly on the image border. Can you trust the answer?
2. How would you handle a million points per frame?
3. The lens bends straight lines. Where does the lens model go, and what can go wrong?
4. How do you decide whether a box is at least partly visible?
5. A library gives you a camera that looks along the negative $z$ axis. What changes?

## Assumptions

- **Borders:** A point with $z = 0$ is not visible. The pixel range includes 0 and excludes `W` and `H`.
- **General K:** The last row of `K` is usually `[0,0,1]`, and then $w = z$. My code accepts any 3x3 matrix. If $w = 0$, the pixel is not defined and the point is not visible.
- **R is a rotation:** The code does not check this. Variant 2 depends on it.
- **Exact text input:** `check_from_text` reads decimals as exact fractions. The function `is_visible` uses whatever number type it receives.
- **Bad input:** A matrix or vector of the wrong shape raises `ValueError`. So does text with a wrong number of lines or fields, or with a word that is not a number. Blank lines in the text are ignored. The limit of 10,000 is not checked.
- **Depth map:** An empty map has no pixels, so nothing is visible. Rows of different lengths or a negative tolerance raise `ValueError`.
