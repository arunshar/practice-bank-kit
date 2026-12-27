# g007: Merge two named trees under merge rules

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE (also useful for Research Engineer), level L4, round onsite coding round 1, reported Apr to Jun 2026 (report dated Sep 2026), with a second report dated Oct 2026, mentions 2.

## Problem

You are given two rooted trees, `t1` and `t2`. Every node carries three fields: a non-empty string `name`, an integer `value`, and an ordered list of `children`.

Build a brand new tree that merges `t2` into `t1`. The two roots always form a merged pair, even if their names differ.

A merged pair of nodes produces one output node. That node takes its `name` from the `t1` node and its `value` from the `t2` node.

The children of a merged pair are decided as follows:

1. Walk the children of the `t1` node from left to right.
2. For each such child, look for the leftmost child of the `t2` node that has the same name and has not been matched yet.
3. If one exists, the two children form a merged pair, and the same rules apply to them recursively.
4. If none exists, the `t1` child is copied into the output unchanged, with its whole subtree.
5. After all `t1` children are placed, every `t2` child that was never matched is appended at the end, in its original order, with its whole subtree.

Every `t1` child therefore keeps its position, and siblings may share a name. The input trees must not be modified.

**Input format:** Two lines. Line 1 is `t1` as JSON and line 2 is `t2` as JSON, for example `{"name":"a","value":1,"children":[]}`.

**Output format:** The merged tree as compact JSON, with keys in the order `name`, `value`, `children`.

**Constraints:** Each tree has at most 100,000 nodes. Both trees are non-empty. A tree may be a single path, so its depth can reach 100,000.

## Examples

**Example 1 (roots only):**

- t1 = `{"name":"a","value":1,"children":[]}`
- t2 = `{"name":"b","value":9,"children":[]}`
- Output = `{"name":"a","value":9,"children":[]}`

**Example 2 (match, keep, append):**

- t1 = `{"name":"r","value":1,"children":[{"name":"x","value":2,"children":[]},{"name":"y","value":3,"children":[]}]}`
- t2 = `{"name":"r","value":10,"children":[{"name":"z","value":40,"children":[]},{"name":"x","value":20,"children":[]}]}`
- Output = `{"name":"r","value":10,"children":[{"name":"x","value":20,"children":[]},{"name":"y","value":3,"children":[]},{"name":"z","value":40,"children":[]}]}`

**Example 3 (duplicate sibling names):**

- t1 root `r` has children `a(1)`, `a(2)`, `b(3)`.
- t2 root `r` has children `a(10)`, `b(30)`, `a(20)`, `a(99)`.
- The first `a(1)` pairs with `a(10)`, the second `a(2)` pairs with `a(20)`, and `b(3)` pairs with `b(30)`.
- The output children are `a(10)`, `a(20)`, `b(30)`, `a(99)`.

**Example 4 (recursive merge):**

- t1 = `r(0)` with child `cfg(1)`, which has children `port(80)` and `host(5)`.
- t2 = `r(0)` with child `cfg(2)`, which has children `port(8080)` and `tls(1)`.
- The output is `r(0)` with child `cfg(2)`, which has children `port(8080)`, `host(5)` and `tls(1)`.

## Variants

1. **Unique sibling names:** No two siblings share a name, so a plain hash map from name to node replaces the queue per name.
2. **Per-name merge rules (configuration merge):** A second report described a configuration-file tree merge where each node name carries its own rule. In this bank the rule decides the merged value: `t2` (override, the default), `t1` (keep), `sum`, `max` or `min`. A rule of `replace` makes the `t2` node win outright, so its whole subtree replaces the `t1` subtree. The exact rules from that report were not recorded, so this rule set is a stated reconstruction.
3. **Merge k trees:** Merge a list of trees left to right, so the result of merging the first two is merged with the third, and so on.
4. **In-place merge:** Mutate `t1` into the merged tree, reusing `t2` subtrees where it is safe.

## Follow-ups

1. The tree can be 100,000 levels deep. How do you avoid a stack overflow in recursion, in JSON parsing and in JSON output?
2. What is the time and space complexity, and can it be better?
3. Why does a plain dictionary from name to node give the wrong answer here?
4. If the trees arrive as a stream of JSON events, can you merge without building both trees in memory?
5. How would you test this code?

## Assumptions

- The roots always merge, even when their names differ. The output root takes the name of `t1`.
- Copied subtrees are deep copies, so the output shares no node objects with either input.
- Name comparison is exact and case-sensitive.
- Values are arbitrary Python integers, so large values need no overflow handling.
- Children whose names never appear among `t2` siblings keep their `t1` subtree with `t1` values.
- In the rules variant, a name with no rule uses the default `t2` rule, and the rule of a merged pair is looked up by the `t1` name, which equals the `t2` name for every non-root pair.
- In the k-tree variant, an empty list is an error and a list of one tree returns a copy of it.
