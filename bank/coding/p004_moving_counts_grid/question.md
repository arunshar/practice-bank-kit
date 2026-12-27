# Live scooter counts on a map

A city has thousands of shared scooters. Each scooter reports its position again and again. An operator drags a rectangle on a map and wants to know at once how many scooters are inside it. The reports come over a mobile network, so an old report can arrive after a newer one.

Build an in-memory index that handles both the reports and the rectangle queries.

## Task

Write this class:

```python
class FleetGrid:
    def __init__(self, cell_size): ...
    def report(self, scooter, t, x, y): ...   # returns bool
    def remove(self, scooter): ...            # returns bool
    def count(self, x1, y1, x2, y2): ...      # returns int
    def occupied_cells(self): ...             # returns int
```

## Rules

- **Grid:** The plane is divided into squares with side `cell_size`. The cell with index `(i, j)` holds the integer points with `i * cell_size <= x < (i + 1) * cell_size`, and the same rule holds for `j` and `y`. Indexes can be negative.
- **`report`:** The scooter was at `(x, y)` at time `t`. If the index already holds a report for this scooter with a time greater than or equal to `t`, the new report is ignored and the method returns `False`. In every other case the position is stored, the old position is forgotten, and the method returns `True`.
- **`remove`:** The scooter leaves the index, together with its last report time. The method returns `True` if the scooter was in the index and `False` if it was not. A later report for the same scooter is accepted with any time.
- **`count`:** The method returns the number of scooters whose stored position satisfies `x1 <= x <= x2` and `y1 <= y <= y2`. All four edges belong to the rectangle. The result is 0 if `x1 > x2` or `y1 > y2`.
- **`occupied_cells`:** The method returns the number of cells that hold at least one scooter.

## Constraints

- Coordinates, times and `cell_size` are integers, and `cell_size >= 1`.
- Coordinates have an absolute value of at most 10^9.
- There are at most 10^5 scooters at any time and at most 10^6 calls.
- `report` and `remove` must take O(1) expected time.
- The memory must depend on the number of scooters now in the index. It must not depend on the size of the city or on the number of past reports.
- A `count` over the whole coordinate range must not visit every cell of the plane.

## Example

```text
grid = FleetGrid(10)
grid.report("a", 1, 3, 4)      -> True
grid.report("b", 1, 12, 4)     -> True
grid.report("c", 1, -1, -1)    -> True
grid.occupied_cells()          -> 3
grid.count(0, 0, 12, 9)        -> 2
grid.report("a", 5, 25, 4)     -> True
grid.report("a", 3, 0, 0)      -> False
grid.count(0, 0, 12, 9)        -> 1
grid.count(-1, -1, 25, 4)      -> 3
grid.remove("b")               -> True
grid.remove("b")               -> False
grid.occupied_cells()          -> 2
```

Scooter `a` moves to `(25, 4)` at time 5. The report with time 3 arrives late, so it is ignored. The last rectangle touches scooters `a` and `c` exactly on its edges, and both of them count.

## Follow-ups

1. How do you choose `cell_size`?
2. Most scooters stand downtown and few are in the suburbs. What happens to the grid, and what can you do about it?
3. The operator pins 500 rectangles and wants every count to update live. What would you change?
4. How would you support many threads, or more than one machine?
5. How would you drop scooters that have been silent for an hour?
