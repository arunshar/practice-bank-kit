# o034: Endpoint of a network with single links

**Kind:** coding. **Topic:** graph traversal, topological order and union-find. **Roles:** SWE (new grad). **Level:** new grad. **Round:** online assessment, length not stated. **Reported month:** Oct 2026. **Mentions:** 1. **Difficulty:** easy.

**Source:** a reported OpenAI interview (Oct 2026). The source gives the function name and its arguments, the rules, the id limits and one example.

## Problem

A network is made of nodes and one-way links. Every node has a numeric id, and no node has more than one link going out. Two lists of equal length describe the links: position `i` says that node `from_ids[i]` points to node `to_ids[i]`.

Write this function:

```python
def compute(start_node_id: int, from_ids: list[int], to_ids: list[int]) -> int: ...
```

Begin at `start_node_id` and keep following links.

- If you reach a node with no outgoing link, return the id of that node.
- If the links lead you around a loop, stop just before you would step onto a node that you have already visited. Return the id of the node where you are standing at that moment.

## Examples

**Example 1 (from the source):**

```text
from_ids = [1, 7, 3, 4, 2, 6, 9]
to_ids   = [3, 3, 4, 6, 6, 9, 5]

compute(2, from_ids, to_ids) -> 5
```

The walk is 2, 6, 9, 5. The source adds that every other start in this network also ends at node 5.

**Example 2 (mine, a path that runs into a loop):**

```text
from_ids = [10, 20, 30, 40]
to_ids   = [20, 30, 40, 20]

compute(10, from_ids, to_ids) -> 40
compute(30, from_ids, to_ids) -> 20
```

From 10 the walk is 10, 20, 30, 40, and the next step would return to 20. From 30 the walk is 30, 40, 20, and the next step would return to 30.

**Example 3 (mine, no outgoing link):** `compute(8, [3], [8])` returns 8, and `compute(8, [], [])` also returns 8.

## Constraints

- `from_ids` and `to_ids` have the same length.
- The source writes the id limit as `1 < id < 5000`, but its own example uses id 1. This entry uses `1 <= id < 5000`.
- The ids can have gaps, and the links come in no special order.
- No node links to itself.
- Each id appears at most once in `from_ids`.

## Variants

The source reports no variants. Its opening sentence says that the goal is the endpoint, or the loop when there is one, and Variant 1 builds on that sentence. All three variants are mine.

**Variant 1, the loop itself:** Write `find_loop(start_node_id, from_ids, to_ids) -> list[int]`. Return the nodes of the loop that the walk runs into, in walking order, starting with the first loop node that the walk reaches. Return an empty list when the walk ends at a node with no outgoing link. In Example 2, start 10 gives `[20, 30, 40]` and start 30 gives `[30, 40, 20]`.

**Variant 2, every start at once:** Write `compute_all(from_ids, to_ids) -> dict[int, int]`. The keys are all ids that appear in either list, and each value is what `compute` returns for that start. Example 2 gives `{10: 40, 20: 40, 30: 20, 40: 30}`.

**Variant 3, very little memory:** Write `compute_with_lookup(start_node_id, next_node) -> int`. The two lists are gone. The only access to the network is the function `next_node(node_id)`, which returns the next id, or `None` when there is no outgoing link. The network may be huge, so you may store only a fixed number of ids. The answer is the same as for `compute`.

## Follow-ups

The source reports no follow-ups. I expect these questions, and they are all mine.

1. The ids are below 5000. Would you store the links differently because of that?
2. What changes if a node may have several outgoing links?
3. Links are added one at a time, and endpoint queries come in between. How do you avoid a full walk for each query?
4. Which tests would you write first in an online assessment that hides its test cases?

## Assumptions

- **Lower id limit:** Id 1 is valid, because the source example uses it. The valid ids are 1 to 4999.
- **Start with no outgoing link:** The start is its own endpoint. This also holds when the start id appears in neither list.
- **Loop through the start:** The start counts as visited from the beginning. In a loop that contains the start, the answer is therefore the node that links back to the start.
- **Loops elsewhere:** A loop that the walk never reaches has no effect on the answer.
- **Invalid input:** The source promises valid input. `compute`, `find_loop` and `compute_all` still raise `ValueError` for lists of different lengths, an id outside 1 to 4999, an id that is not an integer (a boolean counts as not an integer), a self-link, and an id that appears twice in `from_ids`. A repeated link is rejected even when both copies agree. The whole input is checked, including links that the walk does not use.
- **Input lists:** The functions do not change them.
- **Empty network in Variant 2:** The result is an empty dictionary.
- **Lookup in Variant 3:** `next_node` gives the same answer each time for the same id. The id limit does not apply there, so any integer ids are allowed and nothing is validated. A node that returns itself counts as a loop of one node, and the answer is that node.
