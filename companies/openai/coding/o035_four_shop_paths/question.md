# o035: Online assessment: count paths that visit four shop types

**Kind:** coding. **Topic:** backtracking and recursion. **Roles:** SWE. **Level:** new grad. **Round:** online assessment. **Reported month:** Oct 2026. **Mentions:** 1. **Difficulty:** medium.

**Source:** a reported OpenAI interview (Oct 2026). The full question page was available. It does not show a function name.

## Problem

A parent has to buy school supplies, and the supplies are sold in four kinds of shop. The best route comes later. This task only asks how many routes exist.

You get two lists:

- `shops[i]` is the type of shop `i`. Type 0 is a bookshop, 1 is a school shop, 2 is a sport store and 3 is a stationery shop.
- `roads` holds pairs `[a, b]`. Each pair is a road between shops `a` and `b` that can be used in both directions. Two shops share at most one road.

A valid path moves from shop to shop along roads and visits exactly one shop of each type. The types may come in any order, so a valid path has exactly four shops. Two paths are different when their shop sequences differ. The same four shops in another order count again, and so does a path walked backwards.

Return the number of valid paths.

```python
def count_shop_paths(shops: list[int], roads: list[list[int]]) -> int: ...
```

## Examples

**Example 1, from the source:**

```text
shops = [1, 0, 3, 2, 2]
roads = [[0, 1], [1, 2], [1, 4], [2, 3], [2, 4]]
answer = 6
valid paths: [0,1,2,3], [0,1,2,4], [0,1,4,2], [3,2,1,0], [4,2,1,0], [2,4,1,0]
```

**Example 2, mine:** All four types exist, but shop 3 has no road.

```text
shops = [0, 1, 2, 3]
roads = [[0, 1], [1, 2]]
answer = 0
```

**Example 3, mine:** Four shops of different types are all joined to each other, so every order works.

```text
shops = [0, 1, 2, 3]
roads = [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3], [2, 3]]
answer = 24
```

## Constraints

- There are at most 50 shops and at most 250 roads.
- Every shop type is an integer from 0 to 3.
- No pair of shops is joined by more than one road.

## Variants

The source reports no variants. These three are mine, for practice:

- **List the paths:** Return the valid paths themselves, sorted, through `list_shop_paths(shops, roads)`.
- **Any number of types:** The types run from 0 to `type_count - 1`, and a valid path visits exactly one shop of each. Count the paths through `count_paths_for_types(shops, roads, type_count)`.
- **Shortest path:** Road `i` has the length `road_lengths[i]`. Return the smallest total length of a valid path, or `None` when there is none, through `shortest_shop_path(shops, roads, road_lengths)`.

## Follow-ups

The source reports no follow-ups. These are likely ones that I wrote:

1. How much work does your solution do at 50 shops and 250 roads?
2. What changes if there are 200,000 shops and 1,000,000 roads?
3. What changes if a path and its reverse count once?
4. What changes if the roads are one-way?
5. What changes if the walk may pass through extra shops without buying anything?

## Assumptions

- **Function name:** The source shows no name, so this bank uses `count_shop_paths`.
- **Path length:** The listing summary says "length 4". This means four shops and three roads, as the example confirms.
- **Direction:** A path and its reverse are two paths, as the example confirms.
- **Stops:** Every shop on the path counts as visited. A path cannot pass through a second shop of a type it already has.
- **Empty or small input:** Fewer than four shops, a missing type or no roads gives 0.
- **Bad input:** A type outside the allowed range, a road end that is not a shop index, a road from a shop to itself, or a second road between the same two shops raises `ValueError`. The pair `[b, a]` repeats `[a, b]`. Negative indices are rejected too.
- **Size limits:** The code does not enforce the limits of 50 and 250.
- **One type only:** With `type_count` equal to 1, each shop alone is one valid path, and it counts once. A `type_count` below 1 raises `ValueError`.
- **Road lengths:** Lengths are integers of 0 or more, with one per road. Anything else raises `ValueError`. Paths that tie for shortest need no rule, because only the length is returned.
