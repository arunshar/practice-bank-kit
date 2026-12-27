# g053: Minimum new connections for a hop-limited network

**Metadata:** kind coding | topic graph traversal, topological order and union-find | roles SWE | level not stated | round phone screen, 45 minutes, Google Doc with no code execution | reported Oct 2026 | mentions 1

Source: a reported Google interview (Oct 2026). The report places it among the common R1 questions of that window.

## Problem

You manage n machines with labels 1 through n. You also get a list of two-way links that already exist between pairs of machines. A message moves along links, and it may cross at most ttl links before it expires.

Return the smallest number of new links you must add so that every machine can send a message to every other machine within ttl hops. In graph terms, the graph after the additions must have diameter at most ttl.

## Examples

| n | connections | ttl | answer | reason |
|---|---|---|---|---|
| 4 | [[1,2],[2,3]] | 1 | 4 | Every pair needs a direct link. A complete graph on 4 machines has 6 links, 2 exist, so add (1,3), (1,4), (2,4) and (3,4). |
| 4 | [[1,2],[2,3]] | no limit | 1 | Machines {1,2,3} form one group and machine 4 is alone. Two groups need one link, such as (3,4). |

## Variants

1. **No hop limit:** Every pair only needs some path. The answer is the number of connected components minus 1.
2. **ttl = 1:** Every pair needs a direct link. The answer is $n(n-1)/2$ minus the number of distinct existing links.
3. **General ttl from 2 to n-2:** The report does not describe this case. It is the minimum diameter augmentation problem (see the solution notes).

## Follow-ups

1. Can the input hold duplicate links, reversed duplicates such as (1,2) and (2,1), or self-loops? How do you count them?
2. Write union-find with path compression and union by rank, and trace it by hand on a small input.
3. What happens when ttl is n-1 or larger?
4. What would you do for ttl = 2 or another middle value?
5. How would you also return which links to add, and not only the count?

## Assumptions

- **Labels:** Labels run from 1 to n. A link with a label outside that range is invalid input and raises an error.
- **Duplicates:** A link and its reverse are the same link, and repeats count once.
- **Self-loops:** A link from a machine to itself never helps and is ignored.
- **Small n:** With n = 0 or n = 1 the answer is 0 for any ttl.
- **ttl below 1:** With two or more machines and ttl below 1, no plan can work, so the function raises an error.
- **No limit:** A missing ttl (None) means no hop limit.
- **Large ttl:** Any ttl of n-1 or more behaves like no limit, because a connected graph on n nodes has diameter at most n-1.
- **Middle ttl:** For ttl from 2 to n-2 the bank gives an exact exponential search for small n plus a hub plan that is always valid but not always minimal.
