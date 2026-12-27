# o077: In-memory graph store with automatic reverse edges

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE (from the title of the one linked interview post). **Level:** not stated. **Round:** not stated. **Reported month:** Dec 2026. **Mentions:** 1. **Difficulty:** not stated. **Frequency label:** not stated. **Source:** a reported OpenAI interview (Dec 2026).

## Problem

Build an in-memory class named `GraphStore`.

- **Object:** A graph object (a node) has a string id and key-value properties.
- **Edge:** An edge is directed. It has a source id, a relation name, a target id and its own key-value properties.
- **Uniqueness:** Different objects may have different relations. One (source, target) pair holds at most one edge for each relation.

### Part 1

| Method | Behavior |
|---|---|
| `upsert(object_id, properties=None)` | Create the object if it is missing. Otherwise merge the new properties into it. |
| `connect(source_id, relation, target_id, properties=None)` | Create the edge. If it already exists, update its properties. Ignore the call when the source or the target object does not exist. |
| `disconnect(source_id, relation, target_id)` | Remove the edge. Do nothing when it is missing. |
| `outgoing(source_id, relation)` | Return a list of every target id that the source reaches through that relation, in lexicographic order. |
| `has_edge(source_id, relation, target_id)` | Return whether the edge exists. |
| `get_object(object_id)` | Return a copy of the object's properties, or `None` when the object is missing. |
| `get_edge(source_id, relation, target_id)` | Return a copy of the edge's properties, or `None` when the edge is missing. |

The source writes these names in camel case (for example `hasEdge`). The two `get_` methods are my additions, so that a test can read properties.

### Part 2: automatic reverse edges

`register_reverse(relation, reverse_relation)` registers two relations as a pair. The registration works in both directions. After it:

- `connect(a, relation, b, properties)` also creates the edge `(b, reverse_relation, a)` with the same properties.
- `disconnect(a, relation, b)` also removes the matching reverse edge.

### Text interface

Write `run_commands(text)`. The first line of `text` is an integer `N`, and `N` command lines follow. The function returns the output lines joined by newlines, with no trailing newline.

| Command | Output |
|---|---|
| `UPSERT id [k=v ...]` | none |
| `CONNECT src rel tgt [k=v ...]` | none |
| `DISCONNECT src rel tgt` | none |
| `OUTGOING id rel` | One line with the target ids in lexicographic order, separated by spaces, or `NONE` |
| `HASEDGE src rel tgt` | One line, `true` or `false` |
| `REVERSE rel reverseRel` | none |

## Examples

**Example 1, from the source:**

```text
Input
5
UPSERT a name=A
UPSERT b name=B
CONNECT a knows b since=2020
HASEDGE a knows b
HASEDGE b knows a

Output
true
false
```

**Example 2, mine (the source shows no example for Part 2):**

```text
Input
9
UPSERT ann
UPSERT bob
REVERSE follows followed_by
CONNECT ann follows bob since=2024
HASEDGE bob followed_by ann
OUTGOING bob followed_by
DISCONNECT bob followed_by ann
HASEDGE ann follows bob
OUTGOING ann follows

Output
true
ann
false
NONE
```

## Constraints

- $N \le 10^5$.
- Each command should run in amortized $O(1)$ time, or $O(k \log k)$ for a result of size $k$.

## Variants

- **Basic store:** Part 1 alone, with no registered pairs.
- **Reverse relations:** Part 2 adds the registered pairs.

## Follow-ups

The source shows no follow-ups. The ones below are my practice questions.

1. How would you make a new registration apply to edges that already exist?
2. How would you answer "which sources point to this object" for one relation?
3. How would you delete an object?
4. What changes if the same source and relation are queried very often and have many targets?
5. How would you make the store safe for many threads?
6. How would you keep the data after a restart?

## Assumptions

The source does not settle these points, so each one is a practice assumption.

1. **Old edges:** A registration changes only later `connect` and `disconnect` calls. It creates and removes no edge by itself.
2. **Property update:** `connect` on an existing edge merges the new keys into the old ones. A new value wins for a repeated key.
3. **Same properties:** After a `connect` on a paired relation, the reverse edge holds a copy of the forward edge's merged properties. Any other keys on an older reverse edge are dropped.
4. **Second registration:** A new pair replaces every earlier pair that used either name. The former partner is left with no pair.
5. **Self-reverse and self-loops:** `register_reverse("friend", "friend")` is allowed, and so is an edge from an object to itself.
6. **Either side:** The pairing is symmetric, so `disconnect(b, reverse_relation, a)` also removes `(a, relation, b)`.
7. **Missing forward edge:** On a paired relation, `disconnect` removes the reverse edge even when the forward edge is missing. This can happen with edges made before the registration.
8. **Names:** Ids and relation names are non-empty strings without whitespace. Property keys are non-empty strings. Anything else raises `ValueError`, even in a call that would otherwise be ignored.
9. **Order:** Lexicographic order is Python string order (by code point), so `B` comes before `a` and `n10` comes before `n2`.
10. **Property text:** Each `k=v` token is split at the first `=`. A token without `=` or with an empty key raises `ValueError`. Values cannot contain whitespace. The last repeat of a key wins.
11. **Bad input:** `N` must be written with the digits 0 to 9. A wrong line count, an unknown command or a wrong number of arguments raises `ValueError`. Blank lines after the last command are allowed.
