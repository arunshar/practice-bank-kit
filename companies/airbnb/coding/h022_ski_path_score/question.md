# h022: Ski path with the best score

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** 45 minutes, stage not shown | **Reported month:** not shown | **Mentions:** 2 | **Frequency:** low

**Source:** a reported Airbnb interview (month not shown). Only a short summary of the task was available. The function signature, the examples, the variants and the follow-ups below are mine.

## Problem

A ski area is drawn as a directed graph without cycles. A node is a spot on the mountain, and you collect its reward when you stand on it. An edge is a run from one spot to another, and you pay its cost when you ski it.

You begin at one fixed node, `START`. You may finish at any node that is marked as an `END`. The score of a path is the sum of the rewards on its nodes minus the sum of the costs on its edges.

Write `max_ski_score(rewards, edges, start, ends)`. It returns the largest score of any path from `start` to a node in `ends`, or `None` when no such path exists.

- `rewards` maps each node name to its integer reward. Its keys are all the nodes of the graph.
- `edges` is a list of tuples `(source, target, cost)`.
- `start` is one node name, and `ends` is a collection of node names.

## Examples

The source shows no examples. All of these are mine.

```text
Example 1
rewards: START 0, ridge 5, bowl 8, glade 4, lodge 3, village 10
edges:   START -> ridge 2     START -> bowl 4
         ridge -> glade 1     ridge -> lodge 2
         bowl  -> glade 3     bowl  -> lodge 4
         glade -> village 7
ends:    lodge, village
answer:  9    START, ridge, glade, village: (0 + 5 + 4 + 10) - (2 + 1 + 7)

Example 2
rewards: START 1, END 2       edges: START -> END 10      ends: END
answer:  -7   the only path loses points, and it is still the best one

Example 3
rewards: START 1, END 2       edges: none                 ends: END
answer:  None

Example 4
rewards: START 4, low 1       edges: START -> low 3       ends: START, low
answer:  4    the path may consist of START alone

Example 5
rewards: START 0, hut 2, END 9
edges:   START -> hut 1       hut -> END 3                ends: hut, END
answer:  7    the path goes through one end node and stops at the next one
```

## Constraints

- The source states that the graph has no cycles. It gives no size limits.
- I assume up to about $10^5$ nodes and $10^5$ edges, and one path may run through all of the nodes.
- Rewards and costs are integers. My version also allows zero and negative values.

## Variants

The source shows no variants. These are mine.

1. **Return the path:** Implement `best_ski_path(rewards, edges, start, ends)`. It returns a pair with the best score and the list of node names on the path, or `None` when no path exists. Among paths with the same score, return the one whose list of names is smallest in Python's list order. In Example 1 the result is `(9, ["START", "ridge", "glade", "village"])`.
2. **Limited number of runs:** Implement `max_ski_score_with_limit(rewards, edges, start, ends, max_runs)`. The path may use at most `max_runs` edges. In Example 1 the answer is `None` for a limit of 1, 4 for a limit of 2, and 9 for a limit of 3.

## Follow-ups

The source shows no follow-ups. These are mine.

1. Can you use Dijkstra's algorithm here?
2. What changes when ski lifts add cycles to the graph?
3. How do you answer the question for many different start nodes?
4. One reward or one cost changes. How much work must you redo?
5. The graph does not fit in memory. What do you do?
6. How would you test this function in the interview?

## Assumptions

- **Rewards at both ends:** The rewards of the start node and of the final node count. Give a node the reward 0 if it should not count.
- **No path:** The result is `None`. It is not 0 or -1, because both are possible scores.
- **Path of one node:** When `start` is also in `ends`, a path with no edges is allowed, and its score is the reward of `start`.
- **Going through an end node:** A path may pass an end node and continue.
- **Negative best score:** The function returns it as it is. You may not decline to ski.
- **Parallel edges:** Two edges may join the same pair of nodes. Each one is a separate choice.
- **Ties:** The score alone needs no rule. Variant 1 takes the smallest list of names, so a path wins over a longer path that begins with it.
- **Cycles:** A cycle anywhere in the graph raises `ValueError`, even when `start` cannot reach it. An edge from a node to itself is a cycle.
- **Unknown names:** An edge, a start or an end that is not a key of `rewards` raises `ValueError`.
- **Ends:** An empty collection gives `None`, and repeated names are harmless. A single string raises `ValueError`, because Python would read it letter by letter.
- **Numbers:** A reward, a cost or a limit that is not an `int` raises `ValueError`. A `bool` counts as wrong too.
- **Limit:** A limit of 0 allows only the path of one node. A negative limit raises `ValueError`.
- **Inputs:** The functions do not change their arguments.
