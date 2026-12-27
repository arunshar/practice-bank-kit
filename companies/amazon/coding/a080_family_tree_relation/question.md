# a080: Family tree: are two people related

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer | **Level:** SDE II | **Round:** onsite round 1 of 4, about 30 minutes of coding on a whiteboard plus behavioral questions | **Reported:** Oct 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Amazon interview (Oct 2026). The candidate gave only a short summary. It said that the prompt showed a family tree, that the task was to decide whether two people are related, and that the family tree representation was unfamiliar. The source page rebuilt a full problem from that summary. The exact rules, the input format and the size limits below come from that rebuilt version, and the interview did not confirm them. The hints and test cases were not available.

**Round context:** The interviewer did not ask for code that compiles. The candidate later said that something close to pseudocode was enough.

## Problem

You are given family records for `n` people, who are numbered from `0` to `n - 1`. Each record is a pair `[parent, child]`, where the first number is a parent and the second number is one of their children.

You are also given a list of queries. Each query is a pair of people `[a, b]`. For each query, decide whether the two people are related.

Use this meaning of "related". The ancestors of a person are that person, their parents, the parents of those parents, and so on. Two people are related when at least one person is an ancestor of both. This has three results:

- Every person is related to themselves.
- A person is related to each of their ancestors and descendants.
- Two people who only share a descendant are not related. For example, two parents of one child are not related through that child.

Implement `related_pairs(n, relations, queries)`. It returns a list of booleans in the order of the queries.

The rebuilt version reads one JSON object with the keys `n`, `relations` and `queries` from standard input, and it prints a JSON array of booleans. Implement `related_pairs_json(text)` for that format. It takes the input text and returns the output text.

## Examples

**Example 1 (source):**

```text
Input:  {"n":4,"relations":[[0,1],[0,2],[2,3]],"queries":[[1,3],[0,3]]}
Output: [true,true]
```

Person 0 is an ancestor of both 1 and 3. Person 0 is also a grandparent of 3.

**Example 2 (mine):** Use `n = 7` and `relations = [[0,2],[1,2],[1,3],[2,4],[3,5]]`.

```text
0     1      6
 \   / \
  \ /   \
   2     3
   |     |
   4     5
```

| query | answer | reason |
|---|---|---|
| [0,1] | false | They only share the child 2. |
| [2,3] | true | They are half-siblings through 1. |
| [4,5] | true | They share the grandparent 1. |
| [0,3] | false | Person 0 has no ancestor in common with 3. |
| [1,4] | true | Person 1 is a grandparent of 4. |
| [6,6] | true | Everyone is related to themselves. |
| [6,4] | false | Person 6 has no family records. |

## Constraints

These limits come from the rebuilt version, and the interview did not confirm them.

- `1 <= n <= 10000`
- `0 <= len(relations) <= 20000`
- `1 <= len(queries) <= 100`
- The records are consistent, so nobody is their own ancestor through one or more records.
- A person may have any number of recorded parents, and separate families may appear in one input.

## Variants

The source shows no variants. These two are mine. They cover other meanings of "related" that the interviewer could choose.

1. **One family by any link (mine):** Two people are now related when a chain of parent and child records joins them, in any mix of directions. Two parents of one child now count as related. Implement `same_family_pairs(n, relations, queries)`.
2. **How they are related (mine):** Return the closest shared ancestor of two people and how many generations each person is below that ancestor. Implement `closest_shared_ancestor(n, relations, a, b)`. It returns `(ancestor, generations_from_a, generations_from_b)`, or `None` when the two people are not related. In Example 2, the answer for 4 and 5 is `(1, 2, 2)`.

## Follow-ups

The source shows no follow-ups. These four are mine.

1. **Many queries:** The records are fixed and a very large number of queries arrives. What do you prepare in advance? Implement `related_pairs_large_batch(n, relations, queries)`, which returns the same answers as `related_pairs`.
2. **All relatives:** List every person who is related to one given person. Implement `all_relatives(n, relations, person)`, which returns the labels in increasing order.
3. **Another representation:** The interviewer hands you linked person objects, or a map from each person to their children. What changes?
4. **New records:** New births and newly found parents arrive between queries. What changes?

## Assumptions

- **Meaning of related:** Two people are related when they share an ancestor, and each person counts as their own ancestor. The source page chose this rule. Ask the interviewer to confirm it first.
- **Marriage:** The records hold no marriages, so a spouse is not related unless the two share an ancestor.
- **Direction:** The first person in a record is the parent.
- **Labels:** A label is an integer from 0 to `n - 1`. A negative label, a label of `n` or more, a boolean or any other type raises `ValueError`. The same check covers records, queries and single people.
- **Number of people:** `n` is an integer of at least 1, and anything else raises `ValueError`. The code does not enforce the upper limits.
- **Pairs:** Each record and each query is a list or tuple with exactly two labels. Anything else raises `ValueError`.
- **Repeated records:** The same record may appear twice, and the copy has no effect.
- **Impossible records:** Records that make a person their own ancestor raise `ValueError`. This includes a record such as `[2, 2]`. Every function applies this check.
- **Number of parents:** More than two parents is allowed.
- **No queries:** An empty query list returns an empty list, although the stated limits start at one query.
- **Same person twice:** The answer is true. The closest shared ancestor of a person with themselves is `(person, 0, 0)`.
- **Generations:** When several lines lead to one ancestor, the shortest line counts.
- **Ties for the closest ancestor:** The closest shared ancestor has the smallest sum of the two generation counts. If several people have that sum, the smallest label wins. Two full siblings tie on both parents, so the parent with the smaller label is returned.
- **All relatives:** The list includes the person themselves.
- **JSON text:** Text that is not valid JSON, that is not an object with all three keys, or that is nested too deeply to read, raises `ValueError`. Extra keys are ignored. The output has no spaces, as in Example 1.
