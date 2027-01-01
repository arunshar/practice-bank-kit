# f004: Inherited allow and disallow letter sets on a DAG

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** untagged, and one access-control version is reported at IC1 | **Round:** phone screen, 45 minutes | **Difficulty:** medium | **Reported month:** Sep 2026 | **Mentions:** 6

**Source:** a reported Snowflake interview (Sep 2026). The full page was available. It gives the rules, one worked example for the allow-only form, and no function signature. The signatures below are mine.

## Problem

You have a directed acyclic graph with nodes `0` to `n - 1`. An edge `[parent, child]` means that the child inherits from the parent.

Every node carries two sets of letters of its own. One set lists the letters that it allows, and the other lists the letters that it disallows. Both kinds of rule reach the node itself and all of its descendants, at any depth.

For each node, collect every letter allowed by the node or any of its ancestors. Then remove every letter disallowed by the node or any of its ancestors. The rest is the effective set of that node. If a letter is both allowed and disallowed in that group of nodes, it counts as disallowed. Some interviewers add that a disallowed letter can never come back further down.

Write `effective_letters(allow, disallow, edges)`. It returns one sorted list of letters per node, in node order.

## Examples

Example 1 comes from the source, and it uses the allow-only form (variant 1). The source also names the diamond shape of example 2 as the standard test, but the letters are mine. Example 3 is mine.

**Example 1:** `privileges = [["A"], ["B"], ["C"]]`, `grants = [[0, 1], [1, 2]]`. The output is `[["A"], ["A", "B"], ["A", "B", "C"]]`.

**Example 2:** The edges are `[[0, 1], [0, 2], [1, 3], [2, 3]]`. Node 1 disallows a letter that node 2 allows.

| Node | Allows | Disallows | Effective |
|---|---|---|---|
| 0 | x, y | | x, y |
| 1 | | x | y |
| 2 | x | | x, y |
| 3 | z | | y, z |

Node 3 loses `x`, because its ancestor node 1 disallows it.

**Example 3:** `allow = [["x", "y"], [], [], ["x"]]`, `disallow = [[], ["x"], [], []]`, `edges = [[0, 1], [1, 2], [2, 3]]`. The output is `[["x", "y"], ["y"], ["y"], ["y"]]`. Node 3 allows `x` itself, but its ancestor node 1 disallows it.

## Constraints

- The graph has no cycle.
- The source says that the usual framing has only 26 lowercase letters. It gives no limits on the number of nodes or edges.
- A node may have no parents, several parents that disagree, or no edges at all.

## Variants

All three variants come from the source. The numbers in the results are for example 3.

1. **Allow-only:** No letter is ever disallowed. `privileges[i]` holds the own privileges of role `i`, and `grants` holds `[parent, child]` pairs. Each role gets its own privileges and those of all its ancestors. Write `inherited_privileges(privileges, grants)`.
2. **Local-only disallow:** This is the IC1 access-control version. Allowed letters are inherited as before, but a disallow rule affects only the node that states it. The descendants of that node still inherit the letter. Ask whether this version has any disallow rules at all, because without them it is variant 1. Write `effective_letters_local_disallow(allow, disallow, edges)`. Example 3 gives `[["x", "y"], ["y"], ["x", "y"], ["x", "y"]]`.
3. **Final-state propagation:** A node passes only its own final result to its children. A node takes the final results of its parents, adds the letters that it allows, and removes the letters that it disallows. A descendant can therefore bring a letter back. Write `effective_letters_final_state(allow, disallow, edges)`. Example 3 gives `[["x", "y"], ["y"], ["y"], ["x", "y"]]`.

## Follow-ups

The first two come from the source. The last two are mine, for practice.

1. Write several test cases of your own after the code. The interviewer of the final-state version expected this.
2. Explain why one disallowing path beats all the allowing paths.
3. Suppose that you need the answer for only one node. What changes?
4. Suppose that rules and edges change often. How would you keep the answers up to date?

The source says that the IC1 interviewer asked no follow-up. Pseudocode was acceptable in that round, but the candidate still wrote the code, traced two examples and discussed the complexity.

## Assumptions

1. **Which rule:** The base problem inherits both sets. Ask about this first, because the variants give different answers.
2. **Input shape:** Nodes are the integers `0` to `n - 1`. `allow` and `disallow` each have one entry per node, and edges come as `[parent, child]` pairs.
3. **Output order:** Each list is sorted by Python string order and has no repeated letter, so uppercase ASCII comes before lowercase ASCII.
4. **Ties:** Disallow wins when the same node allows and disallows a letter. This holds in every variant.
5. **Final state with several parents:** The parents' final sets are joined by union. A letter that one parent lost still arrives if another parent kept it. The source does not spell this out, so confirm it.
6. **Alphabet:** No fixed alphabet is assumed. A letter is any non-empty string, and case matters, so role names such as `"SELECT"` work too. A bare string in place of a letter set raises `ValueError`, because `"SELECT"` would otherwise be read as single letters. A letter set that is not a collection, such as `None` or a generator, raises `ValueError` too.
7. **Unused rules:** Disallowing a letter that nobody allows has no effect.
8. **Repeats:** Repeated edges and repeated letters change nothing.
9. **Bad input:** A cycle, a self-edge, an unknown or negative node, an edge without exactly two ends, or lists of different lengths raise `ValueError`. An empty letter, a letter that is not a string, and a node label that is not an integer raise it too. `True` does not count as node 1.
10. **Empty input:** Zero nodes give an empty list.
