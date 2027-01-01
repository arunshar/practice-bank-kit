# h022: Ski path with the best score

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, 45 minutes | **Reported month:** Mar 2026 (last asked) and Feb 2026 | **Mentions:** 2 | **Frequency:** low

**Source:** a reported Airbnb interview (Mar 2026). The source gives the two input lists, the rule for the end nodes, one worked example and two follow-ups. The function names, the error rules, Examples 2 to 6 and the parts marked as mine come from this bank. The source suggests a target of under 25 minutes. It says that the prompt appears with several wordings and that the task behind them is the same.

## Problem

A ski area is drawn as a directed graph without cycles. A node is a spot on the mountain, and you collect its reward when you stand on it. An edge is a run from one spot to another, and you pay its cost when you ski it.

You begin at one fixed node, the start. You may finish at any node whose name begins with `END`, and there can be several of them. The score of a path is the sum of the rewards on its nodes minus the sum of the costs on its edges. Return the largest score of any path from the start to an end node.

Write `max_ski_score(travel, points, start="start")`.

- `travel` is a list of `[from, cost, to]`. Notice that the cost is in the middle.
- `points` is a list of `[node, reward]`. The start has no entry in the example, and it gives no reward.
- The numbers are strings in the example, such as `"3"`.
- The result is `None` when no path exists.

## Examples

Example 1 comes from the source. The others are mine.

```text
Example 1 (source)
travel:  [["start","3","A"], ["A","4","B"], ["B","5","END1"]]
points:  [["A","5"], ["B","6"], ["END1","3"]]
answer:  2    (5 + 6 + 3) - (3 + 4 + 5) = 14 - 12

Example 2
travel:  [["start","2","ridge"], ["start","4","bowl"], ["ridge","1","glade"],
          ["ridge","2","END_lodge"], ["bowl","3","glade"], ["bowl","4","END_lodge"],
          ["glade","7","END_village"]]
points:  [["ridge","5"], ["bowl","8"], ["glade","4"], ["END_lodge","3"], ["END_village","10"]]
answer:  9    start, ridge, glade, END_village: (5 + 4 + 10) - (2 + 1 + 7)

Example 3
travel:  [["start","10","END1"]]      points: [["END1","2"]]
answer:  -8   the only path loses points, and it is still the best one

Example 4
travel:  [["start","3","low"]]        points: [["low","1"]]
answer:  None

Example 5
travel:  [["start","1","END_hut"], ["END_hut","3","END2"]]
points:  [["END_hut","2"], ["END2","9"]]
answer:  7    the path goes through one end node and stops at the next one
```

## Constraints

- The source states that the graph has no cycles. It still wants you to ask about cycles first. It gives no size limits.
- I assume up to about $10^5$ nodes and $10^5$ edges, and one path may run through all of the nodes.
- Rewards and costs are whole numbers. My version also allows zero and negative values.

## Variants

1. **Return the path (mine):** Implement `best_ski_path(travel, points, start="start")`. It returns a pair with the best score and the list of node names on the path, or `None` when no path exists. Among paths with the same score, return the one whose list of names is smallest in Python's list order. In Example 2 the result is `(9, ["start", "ridge", "glade", "END_village"])`.
2. **Limited number of runs (mine):** Implement `max_ski_score_with_limit(travel, points, max_runs, start="start")`. The path may use at most `max_runs` edges. In Example 2 the answer is `None` for a limit of 1, 4 for a limit of 2, and 9 for a limit of 3.
3. **End nodes given by name (this bank's older version):** Implement `max_ski_score_to_ends(travel, points, ends, start="start")`. The end nodes are a collection of names, and the prefix `END` has no meaning. In Example 2 the answer is 6 when `ends` is `["glade"]`.
4. **A team of skiers (source):** Several skiers cross the graph at the same time and share the rewards and the costs. Each skier takes one path from the start to an end node, and two skiers may use the same path. The source does not define the word share, so ask. Here are two readings, and the team always gets the reward of a node only once:
   - **Each skier pays:** Implement `max_team_score(travel, points, skiers, start="start")`. Every skier pays for every run that they ski. Rewards are 0 or more in this version, and the graph and the team can be large. In Example 2 the answers for 1, 2 and 3 skiers are 9, 12 and 8.
   - **Small graph, both readings:** Implement `max_team_score_small(travel, points, skiers, start="start", share_costs=False)`. With `share_costs=True` the team pays for a run only once. Rewards may be negative. The function accepts at most 20 nodes, or 20 nodes and runs together when the costs are shared. In Example 2 the answer for 3 skiers is 8 without sharing and 12 with sharing.

## Follow-ups

The first two are reported, and the source says that the first one decides the senior signal. The third is the question that the source wants you to ask at the start. The others are mine.

1. Several skiers cross the graph at the same time and share the costs and rewards. What changes for a small team, and what changes for a large one?
2. Suppose that a node pays more or less when other nodes were visited before it. What changes? Answer in one sentence.
3. What changes when ski lifts add cycles to the graph?
4. Can you use Dijkstra's algorithm here?
5. How do you answer the question for many different start nodes?
6. One reward or one cost changes. How much work must you redo?
7. The graph does not fit in memory. What do you do?
8. How would you test this function in the interview?

## Assumptions

- **Missing rewards:** A node without an entry in `points` has the reward 0. The start may have an entry, and then its reward counts.
- **Start name:** The example writes `start` in small letters, so that is the default. The caller can pass another name. A start that appears in no run is valid.
- **End rule:** The prefix `END` must be in capital letters. `END` alone counts as an end node, and `end1` does not.
- **No path:** The result is `None`. It is not 0 or -1, because both are possible scores.
- **Path of one node:** When the start is also an end node, a path with no edges is allowed, and its score is the reward of the start.
- **Going through an end node:** A path may pass an end node and continue.
- **Negative best score:** The function returns it as it is. You may not decline to ski, and neither may a member of a team.
- **Parallel edges:** Two edges may join the same pair of nodes. Each one is a separate choice.
- **Ties:** The score alone needs no rule. Variant 1 takes the smallest list of names, so a path wins over a longer path that begins with it.
- **Cycles:** A cycle anywhere in the graph raises `ValueError`, even when the start cannot reach it. An edge from a node to itself is a cycle.
- **Numbers:** A reward or a cost is an `int`, or a string of ASCII digits with an optional sign. Anything else raises `ValueError`, and so does a `bool`.
- **Bad rows:** A row with the wrong length, a node name that is not a string, or two rewards for one node raises `ValueError`.
- **Ends in Variant 3:** An empty collection gives `None`, and unknown or repeated names are harmless. A single string raises `ValueError`, because Python would read it letter by letter.
- **Limits:** A run limit of 0 allows only the path of one node. A negative run limit or a team of fewer than 1 skier raises `ValueError`. So does a limit or a team size that is not an `int`.
- **Team limits:** `max_team_score` raises `ValueError` for a negative reward, and `max_team_score_small` raises it for a graph above its size limit.
- **Inputs:** The functions do not change their arguments.
