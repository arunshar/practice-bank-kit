# o001: Infection spread on a grid, in five parts

**Metadata:** kind coding, topic shortest paths and grid search, roles SWE, MLE, RE, RS and EM, level not tagged, round phone screen and tech screen (60 minutes), difficulty medium, reported Nov 2026, 56 mentions, reported frequency very high.

**Source:** a reported OpenAI interview (Nov 2026). The question page gave the rules of all five parts and the examples for part 1. It gave no examples for parts 2 to 5, and its approach panel was closed.

**Round context:** The five parts come one after the other in 60 minutes. Finishing parts 1 to 3 with clean edge cases is usually enough for a strong verdict, although some interviewers say that all five are needed. A good practice target is parts 1 to 3 in 30 to 40 minutes. A trend report counted 14 reports from August to October 2026, the most for any coding question, but only about half of the count for the three months before. The same report says that interviewers now change the later parts of popular questions.

## Problem

A grid with `M` rows and `N` columns models a disease. Each cell is healthy (`0`), infected (`1`) or, from part 2 on, immune (`2`). Time moves in whole days, and all changes of one day happen together. Two cells are neighbors when they share a side.

**Part 1, basic spread:** On each day, every infected cell infects all of its healthy neighbors. A cell that is infected today starts to spread tomorrow. The start may hold several infected cells. Return the number of days until every cell is infected, or `-1` if that never happens.

```python
def time_to_full_infection(grid: list[list[int]]) -> int
```

**Part 2, immune cells:** A cell with the value `2` is never infected, never spreads the disease and does not count as an infected neighbor. Return the number of days until no healthy cell is left, or `-1` if some healthy cell can never be reached.

```python
def time_to_full_infection_with_immunity(grid: list[list[int]]) -> int
```

**Part 3, recovery:** An infected cell becomes immune after `D` days and then stops spreading. A cell infected on day `t` becomes immune on the first day with `current_day - t >= D`, and this happens before the spread of that day. The process ends when no infected cell remains, and some cells may stay healthy forever. Return the number of days until the end.

```python
def time_to_stable_state(grid: list[list[int]], D: int) -> int
```

**Part 4, threshold and death:** The source lists three versions, and an interviewer picks one.

- **Version A:** A healthy cell is infected on the next day only if at least `K` of its neighbors are infected. Return the same answer as in part 2. Write `time_to_full_infection_with_threshold(grid, K)`.
- **Version B, countdown form:** An infected cell that is alive and not yet immune starts a death countdown when at least `K` of its neighbors are infected. It dies `N` days later. Return the pair (days until the end, number of deaths). Write `outbreak_with_countdown(grid, D, K, N)`.
- **Version B, strict form:** A cell that had at least `K` infected neighbors when it was infected dies at the moment when it would have become immune. Return the same pair. Write `outbreak_with_marked_deaths(grid, D, K)`.
- **Version C:** Combine the rules of parts 1, 2 and 3 with death. In this bank, both functions of version B also accept immune cells and an optional `spread_threshold`, so they cover version C.

**Part 5, burning a line:** Few candidates reach this part. Each day you choose one row or one column and burn everything on it. Choose the lines so that the total number of deaths is as small as possible. Write `min_deaths_daily_burn(grid, D, K)`, where the disease follows the strict form of version B.

## Examples

**Part 1, from the source:**

| Grid | Answer |
|---|---|
| 3 by 3, only the center infected | `2` (sides on day 1, corners on day 2) |
| 3 by 3, two opposite corners infected | `2` |
| Every cell healthy | `-1` |
| `[[1,0,0,0,0]]` | `4` |
| 5 by 5, only the center infected | `4` |
| `[[1]]` | `0` |
| `[[0]]` | `-1` |

All examples below are mine, because the source shows none for parts 2 to 5.

**Part 2:**

- `[[1,2,0],[0,2,0],[0,0,0]]` gives `6`, because the disease walks around the wall.
- `[[1,2,0]]` gives `-1`.

**Part 3:**

- `[[1,0,0]]` gives `1` for `D = 1`, `4` for `D = 2` and `5` for `D = 3`. With `D = 1`, the first cell is immune before it can spread.
- `[[1,2,0]]` with `D = 3` gives `3`, and the last cell stays healthy.

**Part 4:**

- Version A: `[[1,0,1],[0,0,0],[1,0,1]]` with `K = 2` gives `2`. With `K = 3` it gives `-1`.
- Strict form: `[[1,1,1],[0,0,0]]` with `D = 2` and `K = 2` gives `(3, 1)`. Only the middle cell of the top row had two infected neighbors when it was infected.
- Countdown form: the same grid with `D = 3`, `K = 2` and `N = 1` gives `(3, 4)`. With `N = 4` it gives `(4, 0)`, because every cell recovers first.
- Version C: `[[1,0,1],[2,0,0]]` with `D = 2` and `K = 2` in the strict form gives `(4, 2)`. With `spread_threshold = 2` it gives `(3, 1)`.

**Part 5:**

- `[[1,0,0,0,0,0,1]]` with `D = 2` and `K = 0` gives `3`. With `K = 0`, every infected cell dies.
- `[[0,0,0],[1,0,0],[0,0,0]]` with `D = 2` and `K = 1` gives `3`, because burning the middle row stops the disease.

## Constraints

- All rows have the same length.
- Part 1 uses the values 0 and 1. The other parts use 0, 1 and 2.
- The source gives no limits on the size of the grid or on `D`, `K` and `N`.
- The source names these edge cases for part 1: an empty grid, no infected cell, all cells infected, a 1 by 1 grid, several sources, and a single row or column.

## Variants

Variants 1 to 5 come from the source.

1. **Eight directions:** Corner neighbors count too, and this changes the day counts. Every function of parts 1 to 4 takes `diagonal=True` for this. `[[1,0],[0,0]]` in part 1 then gives `1` and not `2`.
2. **Days until nothing changes:** Some rounds ask for the day on which the grid settles, and healthy cells may remain. Write `days_until_no_change(grid, K=1)`. `[[1,0,2,0]]` gives `1`.
3. **Other symbols:** Immune is sometimes `-1`. Some rounds use the letters `.` for healthy, `X` for infected and `I` for immune, and the page header also shows `*` for a healthy cell. Write `to_standard_grid(grid)`, which returns the grid with 0, 1 and 2. `[".*XI"]` gives `[[0,0,1,2]]`.
4. **Recovery first:** One recent phone screen started directly with part 3 and used all 8 directions. For a 3 by 3 grid with one infected corner and `D = 2`, the answer is `4` with 8 directions and `6` with 4 directions.
5. **One burn or no burn:** In part 5 you may be allowed to skip the burn, and you may have one choice in total. Write `best_single_burn(grid, D, K)`, which returns the fewest deaths and the choice. `[[1,0,0,0,0]]` with `D = 2` and `K = 1` gives `(1, ("col", 0))`. The parameter `may_skip` of `min_deaths_daily_burn` says whether a day may pass without a burn.

## Follow-ups

Follow-up 1 comes from the source, where it sometimes replaces part 5. The others are mine.

1. The grid is huge. How do you store it and process it?
2. The grid does not fit on one machine. What do you do?
3. How does the answer to part 3 depend on `D`?
4. Can you avoid a full scan of the grid on every day when `K` is larger than 1 and cells recover?
5. How would you test this code in the interview?

## Assumptions

- **Directions:** Four, unless `diagonal=True`. Part 5 uses four.
- **Day 0:** The starting grid is the state at the end of day 0, and its infected cells have `t = 0`.
- **Empty grid:** `[]` and `[[]]` give `0` in parts 1 and 2, because no healthy cell is left to infect. The source names this case without a value, so ask.
- **No healthy cell at the start:** Parts 1, 2 and 4A return `0`, even when all cells are immune.
- **Part 3 without an infected cell:** The answer is `0`, because the process has already ended. The source gives `-1` for no source only in part 1.
- **Part 3 end:** The answer is the day on which the last infected cell becomes immune. Immune cells in the starting grid are accepted.
- **Order inside a day:** First the timers end (death and recovery), then the spread happens. In the countdown form, new countdowns start last, from the grid at the end of the day.
- **At least K:** Exactly `K` infected neighbors are enough.
- **Meaning of K:** In version A, `K` is the infection threshold. In version B, it is the death threshold, and `spread_threshold` is the infection threshold.
- **Countdown form:** A countdown that starts on day `s` ends on day `s + N`. It does not stop when neighbors recover. The earlier of recovery and death wins, and a tie is a death.
- **Strict form:** The neighbors that count are those that were spreading when the cell was infected. Cells infected on the same day do not count. For a cell infected at the start, its infected neighbors in the starting grid count.
- **Dead cells:** They never spread, never count as infected and are never infected again.
- **Part 5 burn:** The burn is the first event of a day. It kills every living cell on the line, including healthy and immune cells, and each one counts as a death. Marks of the starting cells are set before the first burn.
- **Part 5 end:** Burning stops when no infected cell remains. By default a day may pass without a burn. With `may_skip=False`, one line must burn on each day that starts with an infected cell.
- **Part 5, one choice:** The burn happens on day 1. On a tie, no burn wins, then the lowest row, then the lowest column.
- **Valid numbers:** `D`, `N`, the `K` of version A and `spread_threshold` must be at least 1. The death threshold `K` may be 0. Other values, booleans and numbers that are not integers raise `ValueError`.
- **Valid grids:** A wrong cell value or rows of unequal length raise `ValueError`. The functions do not change the grid.
