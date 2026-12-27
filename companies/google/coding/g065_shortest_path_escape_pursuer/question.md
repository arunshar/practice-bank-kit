# g065: Shortest path nodes and escaping a pursuer (Alice and Bob)

**Metadata:** kind coding | topic shortest paths and grid search | roles SWE | level L4 | round onsite coding, 45 minutes | reported Sep 2026, last asked Sep 2026 | mentions 1

Source: a reported Google interview (Sep 2026, L4 onsite).

## Problem

You receive an undirected, unweighted graph with `n` nodes labeled `0` to `n - 1` and a list of edges. Alice stands at node `start` and wants to reach node `target`. Each step moves her along one edge and takes one unit of time. Return the number of edges on a shortest path from `start` to `target`, or `-1` when the target cannot be reached.

The round then grows in two stages. The first stage asks which nodes can appear on a shortest path. The second stage adds a second walker, Bob, who tries to catch Alice.

## Examples

The source report gave no concrete data, so the examples below were built for this bank. All of them use the same graph unless the example says otherwise.

Graph G1 has `n = 6` and edges `[(0,1), (0,2), (1,3), (2,3), (3,4), (2,5)]`.

**Example 1 (base):** In G1 with `start = 0` and `target = 4`, the answer is `3`. Two routes have that length: `0-1-3-4` and `0-2-3-4`.

**Example 2 (follow-up 1):** In G1 with `start = 0` and `target = 4`, the nodes on at least one shortest path are `{0, 1, 2, 3, 4}`. Node `5` hangs off node `2` and never lies on a shortest route.

**Example 3 (follow-up 2):** In G1 with `start = 0`, `target = 4` and Bob at `5`, Alice is caught. Bob reaches node `2` at time `1` and node `3` at time `2`, and Alice reaches those nodes at the same times. Bob can also reach the target at time `3`, exactly when Alice does, so every shortest route fails.

**Example 4 (follow-up 2):** Graph G1b is G1 with one extra node: `n = 7` and edges `[(0,1), (0,2), (1,3), (2,3), (3,4), (2,6), (6,5)]`. With `start = 0`, `target = 4` and Bob at `5`, Bob now needs two steps to reach node `2`. Bob now reaches the target at time `4`, one step after Alice, so Alice escapes on either route.

**Example 5 (safe target, Variant 4):** Graph G2 has `n = 7` and edges `[(0,1), (1,2), (2,3), (0,4), (4,5), (5,3), (6,4)]`. With `start = 0`, `target = 3` and Bob at `6`, Bob ties Alice at node `4` (time `1`) and at the target (time `3`). Under the base rules Alice is caught. When a tie at the target counts as safe, the route `0-1-2-3` works, because Bob reaches nodes `1` and `2` only at times `3` and `4`.

**Example 6 (edge cases):** If the target is in a different component, the base answer is `-1`, the on-path set is empty and Alice cannot escape. If Bob starts on the target and Alice does not, Alice is always caught, because Bob can wait there.

## Variants

1. **Escape on any route:** Alice may take any walk, not only a shortest one. Decide whether she can reach the target without being caught.
2. **Ties go to Alice:** Bob catches Alice only when he arrives at a node strictly before her. A simultaneous arrival counts as an escape.
3. **Return the route:** When Alice can escape, return one safe shortest path as a list of nodes.
4. **Safe target:** Alice is safe once she steps onto the target, even if Bob arrives there at the same moment. Bob still catches her if he reaches the target strictly earlier and waits. This variant is the one where only some equally short routes are safe.

## Follow-ups

1. Find every node that lies on at least one shortest path from Alice to the target.
2. Bob starts at another node. Alice chooses one shortest path and starts walking, and Bob starts walking at the same moment. Decide whether Alice can reach the target without being caught.
3. (Interviewer probes) How does the answer change if the graph is weighted, if edges are directed, or if Bob moves faster than Alice? How would you count the number of shortest paths?

## Assumptions

- Nodes are integers `0` to `n - 1`, and the graph may have self-loops, parallel edges and several components.
- The base answer is `0` when `start == target`, and `-1` when the target is unreachable.
- Both walkers move at one edge per unit of time, and Bob may also stay still for any number of steps.
- Bob knows the whole graph and plays optimally. Alice knows Bob's starting node when she picks her route, and she commits to it before the walk begins.
- "Caught" means Bob is at the same node as Alice at the same moment, or the two meet on the same edge mid-step. Because Bob can wait, this is the same as Bob reaching some node of Alice's route no later than Alice does. Meeting on an edge never adds a new case, as `solution.md` shows.
- Reaching the target at the same time as Bob counts as caught. Variant 2 flips this rule.
- If Bob starts at Alice's start node, Alice is caught at time `0`. Under Variant 2 that shared start is only a tie, so it does not count as a catch.
