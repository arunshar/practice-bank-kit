# d008: Restaurant delivery heatmap

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** MLE, SWE | **Level:** untagged (senior and staff SWE onsites are also reported) | **Round:** onsite Code Craft coding round, 60 minutes, medium difficulty | **Reported month:** Mar 2026 | **Mentions:** 2 (low frequency)

**Source:** a reported DoorDash interview (Mar 2026). A full question page was available. It gives the grid, the restaurant fields, the square coverage rule, one example, one variant and a request for speed at larger scale. Each part below says whether it comes from the source or was written for this bank.

## Problem

A city is an `n` by `n` grid of cells. You also get a list of restaurants, and each one is a tuple `(i, j, r, d)`:

- `i` and `j` are the row and the column of the restaurant.
- `r` is its delivery range.
- `d` is the number of deliveries that it expects to make.

Build a heatmap of the same size as the grid. The value of a cell is the sum of `d` over every restaurant whose range covers that cell.

The range is a square. A restaurant covers cell `(x, y)` when both `|x - i| <= r` and `|y - j| <= r`. This is called Chebyshev distance at most `r`. The square has side `2r + 1`, and only its part inside the grid counts.

Write `delivery_heatmap(n, restaurants)`, which returns the heatmap as a list of `n` rows with `n` integers each.

## Examples

The source example comes from the question page. Examples 1 to 5 were written for this bank.

**Source example:** Rows and columns start at 0.

```text
n = 5
restaurants = [(2, 3, 1, 2), (4, 4, 1, 4)]

delivery_heatmap returns
[[0, 0, 0, 0, 0],
 [0, 0, 2, 2, 2],
 [0, 0, 2, 2, 2],
 [0, 0, 2, 6, 6],
 [0, 0, 0, 4, 4]]
```

**Example 1 (base problem):** Two restaurants overlap in two cells.

```text
n = 4
restaurants = [(1, 1, 1, 5), (2, 3, 1, 2)]

delivery_heatmap returns
[[5, 5, 5, 0],
 [5, 5, 7, 2],
 [5, 5, 7, 2],
 [0, 0, 2, 2]]
```

Cell `(1, 2)` is inside both squares, so its value is 5 + 2 = 7. The square of the second restaurant would reach column 4, and that part is off the grid.

**Example 2 (Variant 1, diamond):** The input is the same as in Example 1.

```text
delivery_heatmap_diamond returns
[[0, 5, 0, 0],
 [5, 5, 5, 2],
 [0, 5, 2, 2],
 [0, 0, 0, 2]]
```

**Example 3 (all three shapes):** One restaurant `(3, 3, 3, 1)` sits in the middle of a 7 by 7 grid.

```text
square: every cell is 1

diamond:            circle:
0 0 0 1 0 0 0       0 0 0 1 0 0 0
0 0 1 1 1 0 0       0 1 1 1 1 1 0
0 1 1 1 1 1 0       0 1 1 1 1 1 0
1 1 1 1 1 1 1       1 1 1 1 1 1 1
0 1 1 1 1 1 0       0 1 1 1 1 1 0
0 0 1 1 1 0 0       0 1 1 1 1 1 0
0 0 0 1 0 0 0       0 0 0 1 0 0 0
```

**Example 4 (Follow-up 1):** `busiest_cell` on the heatmap of Example 1 returns `(1, 2)`. Cell `(2, 2)` has the same value, and the smaller row wins.

**Example 5 (Follow-up 2):** Start a `LiveHeatmap(4)` and add both restaurants of Example 1. `value_at(1, 2)` returns 7. After `remove(1, 1, 1, 5)`, it returns 2.

## Constraints

The source gave no limits. These are practice targets for the base problem:

- `0 <= n <= 1000`
- There are up to 100,000 restaurants.
- `0 <= i, j < n`
- `r >= 0`, and `r` can be much larger than `n`.
- `d >= 0`
- All values are integers.

A solution that visits every covered cell for every restaurant is too slow at these sizes.

## Variants

The source reports Variant 1. Variant 2 was written for this bank.

1. **Diamond range (Manhattan distance):** Write `delivery_heatmap_diamond(n, restaurants)`. A cell is covered when `|x - i| + |y - j| <= r`. The source gives no example for it. For the input of the source example, the result written for this bank is:

   ```text
   [[0, 0, 0, 0, 0],
    [0, 0, 0, 2, 0],
    [0, 0, 2, 2, 2],
    [0, 0, 0, 2, 4],
    [0, 0, 0, 4, 4]]
   ```
2. **Circular range:** Write `delivery_heatmap_circle(n, restaurants)`. A cell is covered when `(x - i)^2 + (y - j)^2 <= r^2`.

## Follow-ups

Follow-up 7 comes from the source. Follow-ups 1 to 6 were written for this bank.

The source also says that senior and staff onsites typically add two follow-ups that you must implement fully, with passing tests. It does not name them. For a timed drill, implement follow-ups 1 and 2.

1. **Busiest cell:** Write `busiest_cell(heatmap)`, which returns `(row, column)` of the largest value.
2. **Live updates:** Restaurants open and close during the day, and a caller reads single cells between changes. Write the class `LiveHeatmap(n)` with `add(i, j, r, d)`, `remove(i, j, r, d)` and `value_at(x, y)`. It uses the square range.
3. **Very large grid:** What changes if `n` is one billion and there are only a few thousand restaurants?
4. **Fractional demand:** What changes if `d` is a forecast such as 12.7?
5. **More data than one machine:** How would you build the heatmap from billions of restaurant records?
6. **Better model:** Is it realistic to add the full `d` to every covered cell?
7. **Larger scale:** Your first version is correct on small inputs. Now there are many restaurants with wide ranges. Make it fast.

## Assumptions

1. **Coverage shape:** The source states the square, and it reports the diamond as a variant. The circle is an addition. Confirm the shape with the interviewer before you code.
2. **Edge of the range:** A cell at exactly distance `r` is covered.
3. **Zero range:** `r = 0` covers only the restaurant's own cell.
4. **Zero demand:** `d = 0` is valid and changes nothing.
5. **Off-grid cells:** The part of a range outside the grid is ignored.
6. **Full value:** Each covered cell receives the full `d`. The value is not divided among the cells.
7. **Coordinates:** `i` is the row and `j` is the column, and both start at 0. The source example agrees with this reading.
8. **Repeated restaurants:** Two entries with the same location, or fully equal entries, both count.
9. **Invalid input:** A location outside the grid, a negative `r`, `d` or `n`, a tuple of the wrong length, or a value that is not an integer raises `ValueError`. Booleans are rejected too.
10. **Empty grid:** `n = 0` returns `[]`, and any restaurant is then outside the grid.
11. **Busiest tie:** The smallest row wins, and then the smallest column. A heatmap with no cells raises `ValueError`.
12. **Live removal:** `remove` closes one open restaurant with exactly the same four values. It raises `ValueError` when none matches.
13. **Unnamed senior follow-ups:** The source does not say what the two senior and staff follow-ups are. Follow-ups 1 and 2 stand in for them, and this is a practice assumption.
