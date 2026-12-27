# g011: Compute file system total size (tree walk, entity-by-ID query, cache and validity follow-ups)

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level early career (an L4 loop that the hiring committee down-leveled to L3), round phone screen and onsite coding in a 45-minute slot (round 1 of the L4 loop), reported Jul to Sep 2026 (a reported Google interview, Sep 2026), mentions 2.

## Problem

You are given the root of a file system. Every node is either a file or a directory. A file carries a non-negative size. A directory carries a list of child nodes, and each child is a file or another directory.

Write a function that returns the total size of all files that sit anywhere under the root. A directory contributes nothing by itself, so the answer is the sum of the sizes of every nested file.

The interviewer may hand you the tree in a second shape. In that shape each node is a plain record with three fields: a class that is either "file" or "directory", a size that only a file uses, and a "contains" list that only a directory uses. The task is the same.

## Examples

- The tree `Dir(Dir(File(10), File(20)), File(5), Dir(File(30)))` has total size 65.
- An empty directory `Dir()` has total size 0.
- A lone file `File(42)` has total size 42.
- The entity-list input below has 5 entities and the target "root". The answer is 37.

```
5
root D 2 docs photo
docs D 2 a b
a F 10
b F 20
photo F 7
root
```

For the same entities, the target "docs" gives 30, and the target "photo" gives 7.

## Variants

1. **Cycle-safe walk:** Hard links can make one node reachable from two parents, and they can even create cycles. Detect nodes that were already visited and count each file only once.
2. **Entity-by-ID query:** The file system arrives as a flat list of entities with unique string ids. Each line is either `id F size` for a file or `id D k child1 ... childk` for a directory. A directory has direct size 0. Given a target id, return its total size. For a file the answer is its own size, and for a directory it is the sum of all descendant file sizes. The input is a valid acyclic tree, every referenced child exists, and no entity has two parents. The bounds are $1 \le n \le 2 \cdot 10^5$, ids contain no whitespace, $0 \le \text{size} \le 10^9$, and the answer can exceed 32 bits.
3. **Iterative traversal:** Rewrite the walk with an explicit stack, because a chain of $2 \cdot 10^5$ nested directories overflows the default recursion limit.

## Follow-ups

1. State the time and space cost of the walk.
2. The same directory is queried many times. Add a cache from directory to total size so repeat queries are fast.
3. Files are added, removed or resized between queries. Keep the cache correct by invalidating or updating cached totals along the parent chain, and make that update cheaper than a full recompute.
4. Check whether a given entity list describes a valid file system. The reporter did not remember the exact rules, so clarify them first. Reasonable checks are unique ids, existing children, a single parent per entity, no cycles, and exactly one root.

## Related

- The source suggests the longest absolute file path parsing problem as a warm-up for this question.
- In the L4 report, the candidate passed this round and was invited to round 2 three days later. Entry g026 covers that round.

## Assumptions

- **Sizes:** Sizes are non-negative integers. Python integers do not overflow, and in Java or C++ the sum uses a 64-bit type.
- **Directory size:** A directory has direct size 0 and adds nothing beyond its contents.
- **Empty input:** An empty directory returns 0. A `None` root returns 0.
- **Shared nodes in the cycle-safe variant:** A file reachable through two hard links is counted once, because it occupies disk space once. Identity is the node object itself, or the id in the entity form.
- **Unknown target:** Querying an id that does not exist raises `KeyError`.
- **Cache follow-up:** The structure stays a tree, so each node has at most one parent, and the parent chain is well defined.
- **Validity rules:** A valid file system has unique ids, children that all exist, no file with children, at most one parent per entity, exactly one root (an entity with no parent), and every entity reachable from that root. Reachability from one root with single parents rules out cycles.
- **Record form:** In the record shape, a missing size on a file is treated as 0 and a missing "contains" on a directory is treated as empty.
