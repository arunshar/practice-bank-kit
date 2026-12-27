# Supply sled through timed ice passages

Author: Arun Sharma

A polar field station moves supplies by sled between camps. The camps are joined by one-way ice passages. A safety team opens each passage only during fixed windows, because the ice shifts. A sled may wait at any camp for as long as it likes, but it may never be inside a passage while that passage is closed.

## Task

Write this function.

```python
def earliest_arrival(n, passages, source, target, start):
    ...
```

**Input:**

- `n` is the number of camps. The camps are numbered from 0 to `n - 1`.
- `passages` is a list of `(u, v, duration, windows)` tuples. The passage leads from camp `u` to camp `v` and takes exactly `duration` minutes.
- `windows` is a list of `(open, close)` pairs. The pairs may be unsorted, and they may overlap.
- `source` and `target` are camps, and `start` is the minute at which the sled is ready at `source`.

**Crossing rule:** A sled that departs at minute `d` needs one window with `open <= d` and `d + duration <= close`. The whole crossing must fit inside a single window. Two windows cannot be joined for one crossing, even when they touch, because the team clears the passage between windows.

**Output:** Return the earliest minute at which the sled can be at `target`. Return `None` if the sled can never get there. If `source == target`, return `start`.

## Constraints

- `1 <= n <= 50,000`.
- There are at most 100,000 passages and at most 300,000 windows in total.
- `0 <= duration <= 1,000,000`, and `0 <= open <= close <= 1,000,000,000`.
- `0 <= start <= 1,000,000,000`.
- Two camps may be joined by several passages. A passage may lead back to its own camp. A passage may have no windows.

## Examples

All three examples use the same network.

```text
n = 3
passages = [
    (0, 1, 4,  [(0, 3), (10, 20)]),
    (1, 2, 2,  [(5, 15), (14, 16)]),
    (0, 2, 30, [(0, 100)]),
]
source = 0, target = 2
```

**Example 1:** `start = 0` gives 16. The first window of the passage from 0 to 1 is too short for a crossing of 4 minutes. The sled departs at 10 and reaches camp 1 at 14. The window `(5, 15)` would close during the next crossing, but `(14, 16)` fits exactly. The direct passage would arrive at 30.

**Example 2:** `start = 17` gives 47. The passage from 0 to 1 needs a departure no later than 16. The sled takes the direct passage and arrives at 17 + 30 = 47.

**Example 3:** `start = 80` gives `None`. The direct crossing would end at 110, after the window closes at 100.

## Follow-ups

1. How would you also return the plan, with a departure time for each passage?
2. How would you find the latest time at which the sled can leave `source` and still arrive by a deadline?
3. What breaks if waiting at a camp is not allowed?
4. How would you handle windows that repeat every day?
