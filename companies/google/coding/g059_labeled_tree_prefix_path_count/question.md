# g059: Path counting in a character-labeled tree for every prefix of a string

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE (useful for Research Engineer prep), level L5, round tech phone screen, reported Jul to Sep 2026, mentions 1. Source: a reported Google interview (Jul to Sep 2026, exact month not given).

## Problem

You get an undirected tree with n nodes numbered 0 to n-1. Each node carries one lowercase letter, so node i has the letter labels[i]. You also get a target string s.

A path starts at any node and moves along tree edges, and it never visits a node twice. Reading the letters of the visited nodes in order gives the path's string. A path with one node is allowed.

Return an array ans of length len(s). The entry ans[k-1] is the number of directed simple paths whose string equals the prefix s[:k]. A path and its reverse use the same nodes in opposite order, and they count as two different paths. Each one counts only when its own string matches the prefix.

## Input format in the practice version

The input gives n, then the label string, then n-1 lines "u v" for the edges, and then s. The output is the len(s) counts separated by spaces.

## Examples

**Example 1 (as reported):** n = 10, labels = "toreorteeo", edges 0-1, 0-2, 0-3, 1-4, 1-5, 4-7, 5-8, 3-6, 6-9, and s = "trees". The reported output is "2 2 1 1 0". The report lists these matches: "t" at [0] and [8], "tr" as [0,2] and [8,5], "tre" as [2,0,3], "tree" as [2,0,3,6], and no match for "trees".

**Data problem in Example 1:** The printed labels do not agree with the printed path lists. For instance, node 8 has the letter "e" in "toreorteeo", yet the report lists it as a "t" path, and [2,0,3] cannot spell "tre" when node 2 is "r". Running the printed input exactly gives [2, 1, 0, 0, 0].

**Example 1 (consistent labels):** Keep the same edges and s, and use labels = "roteoreoto". Then node 2 and node 8 are "t", nodes 0 and 5 are "r", and nodes 3 and 6 are "e". The output is [2, 2, 1, 1, 0]. The matches are "t" at [2] and [8], "tr" as [2,0] and [8,5], "tre" as [2,0,3] and "tree" as [2,0,3,6]. These agree with the report's lists for [8], [8,5], "tre" and "tree". The report's [0] and [0,2] cannot be right under any labels that also give [2,0,3] for "tre", because node 0 would need to be both "t" and "r". They look like the path [2,0] written from the wrong end.

**Example 2:** n = 2, labels = "aa", one edge 0-1, s = "aaa". The output is [2, 2, 0]. The walk 0-1-0 repeats node 0, so it is not a path.

**Example 3:** A star with center 0 and leaves 1 to 5, all labeled "a", and s = "aaaa". The output is [6, 10, 20, 0].

## Constraints

1 <= n <= 2000, 1 <= len(s) <= 2000, the edges form a tree, and every label and every character of s is a lowercase letter.

## Variants

1. **Undirected counting:** A path and its reverse count once.
2. **General graph, walks:** The graph may have cycles, and a walk may revisit nodes and edges.
3. **General graph, simple paths:** The graph may have cycles, and nodes may not repeat.
4. **Only the full string:** Return just the count for s itself.

## Follow-ups

1. What is the time complexity, and can you bound it in terms of n alone?
2. How would you avoid Python's recursion limit on a long path graph?
3. How does the solution change if n and len(s) grow to about 100,000?
4. How would you return the actual matching paths, and what does that cost?
5. Why does the tree structure make the "no repeated node" rule easy to enforce?

## Assumptions

- **Directed counting:** The base problem counts a path and its reverse separately, as the statement says.
- **Single nodes:** A one-node path counts for k = 1 and is its own reverse.
- **Empty string:** If s is empty, the answer is an empty list. The constraints rule this out, but the code handles it.
- **Prefixes longer than n:** Any prefix longer than n nodes has count 0, because a simple path has at most n nodes.
- **Count size:** Counts fit in Python integers. The total is at most n^2, which is 4,000,000 at the limits.
- **Example 1:** The tests use the consistent labels "roteoreoto" for the reported output, and they check the printed labels against the brute force.
- **Parallel edges in a general graph:** The simple-path variant treats repeated edges between the same two nodes as one edge.
