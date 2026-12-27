# b037: Nest a flat list of comments

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE (full-stack) | **Level:** experienced hire | **Round:** phone screen, with about 30 minutes of coding after a short resume talk and a check of React concepts | **Reported month:** Aug 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported ByteDance interview (Aug 2026). The full statement and one example were available, and the source had already cleaned the example up into valid JSON. The function names, the signatures and the variants below are mine.

## Problem

You receive the comments of one page as a flat list. Each comment is a record with three fields:

- `id` is a unique integer.
- `parent_id` is the `id` of the comment that this one replies to. It is `null` for a top-level comment.
- `text` is the text of the comment.

Turn the list into nested reply trees, and return the list of top-level comments. Replies can have replies of their own, to any depth.

- Each comment keeps all of its original fields.
- A comment that has direct replies also gets a `children` list that holds them. A comment without replies does not need this field.
- Top-level comments stay in input order, and so do the replies under one parent.

Write `build_comment_tree(comments) -> list[dict]`.

## Examples

**From the source:**

Input:

```json
[
  {"id": 1, "parent_id": null, "text": "This is the first root comment."},
  {"id": 2, "parent_id": null, "text": "This is the second root comment."},
  {"id": 3, "parent_id": 1, "text": "Reply to the first root comment."},
  {"id": 4, "parent_id": 2, "text": "Reply to the second root comment."},
  {"id": 5, "parent_id": 3, "text": "Reply to the first reply on the first root comment."}
]
```

Output:

```json
[
  {"id": 1, "parent_id": null, "text": "This is the first root comment.", "children": [
    {"id": 3, "parent_id": 1, "text": "Reply to the first root comment.", "children": [
      {"id": 5, "parent_id": 3, "text": "Reply to the first reply on the first root comment."}
    ]}
  ]},
  {"id": 2, "parent_id": null, "text": "This is the second root comment.", "children": [
    {"id": 4, "parent_id": 2, "text": "Reply to the second root comment."}
  ]}
]
```

The expected output in the interview had a mistake. It placed comment 4 under comment 2 but printed its `parent_id` as 1, while the input says 2. The output above uses 2 in both places. The original example also gives comment 4 the text "Another reply to the first root comment.", which does not fit `parent_id` 2 either. The source changed that text in its cleaned-up version, which is the one above.

**Mine:** These examples show only `(id, parent_id)` for the input and only the nesting for the output.

| input | output | what it covers |
|---|---|---|
| `(5,3) (4,1) (3,1) (1,null)` | `1 -> [4, 3 -> [5]]` | every reply comes before its parent, and sibling order follows the input |
| `(0,null) (-1,0) (7,-1)` | `0 -> [-1 -> [7]]` | the ids include zero and a negative number |
| `(2,null) (1,null)` | `2`, `1` | there are only top-level comments, and they are not sorted by id |
| no records | an empty list | the page has no comments |

## Constraints

- The target is $O(n)$ time and $O(n)$ extra space for $n$ comments (from the source).
- The cleaned-up statement promises that ids are unique and that every `parent_id` other than `null` names a comment in the list. The other page advises asking what to do when this fails.
- The source gives no limit on the number of comments or on the depth.

## Variants

The source lists no variants. These three are mine, and the first two grow out of its open points and its preparation advice.

1. **A list on every comment:** Some clients want `children` on every comment, with an empty list when there are no replies. Add an option, `build_comment_tree(comments, leaf_children=True)`.
2. **Records you cannot trust:** One bad record should not hide the whole page. Write `build_partial_forest(comments)`, which returns `(roots, unplaced)`. The first part holds every comment that connects to a top-level comment. The second part holds the other records in input order.

   For `(1,null) (2,9) (3,2) (1,null) (4,5) (5,4) (6,5) (7,1)`, the roots are `1 -> [7]`. The unplaced records are the other six:

   | record | why it is not placed |
   |---|---|
   | `(2,9)` | its parent is missing |
   | `(3,2)` | it is below a comment that was not placed |
   | second `(1,null)` | its id was already used |
   | `(4,5)` and `(5,4)` | they form a cycle |
   | `(6,5)` | it is below a cycle |

3. **The other direction:** Write `flatten_comment_tree(roots)`, which returns `(depth, comment)` pairs in the order a page shows them. For the source example, the depths and ids are `(0,1) (1,3) (2,5) (0,2) (1,4)`. Also write `tree_to_json(roots)`, which turns a forest into JSON text without recursion.

## Follow-ups

The source lists no follow-ups. The first four come from its hints and its preparation advice, and the rest are mine.

1. The expected output that you were shown does not match the input. What do you do?
2. Why do you use two passes? Would one pass work?
3. What do you do with missing parents, repeated ids, self-links and cycles?
4. What happens with a reply chain of 100,000 comments?
5. How do you show the newest replies first?
6. A post has a million comments. What should the server send?
7. How would you render the tree and add a new reply in React?
8. A user deletes a comment that has replies. What happens to the replies?
9. Which tests would you write in the last few minutes?

## Assumptions

- **Example mismatch:** The input is right, so comment 4 belongs under comment 2 and keeps `parent_id` 2.
- **Leaves:** A comment without replies has no `children` key, unless `leaf_children` is true.
- **Order:** Roots and siblings follow the input order. Ids are never sorted.
- **Bad links:** `build_comment_tree` raises `ValueError` for a repeated id, a missing parent, a self-link or a cycle. A repeated id is an error even when the two records are equal.
- **Partial forest:** The first record with an id wins, even when it cannot be placed itself. A self-link counts as a cycle. An orphan does not become a root.
- **Record shape:** A record is a dict with all three fields. An `id` is an integer, a `parent_id` is an integer or `None`, and `text` is a string that may be empty. Any other shape raises `ValueError` in both builders. `True` and `1.0` are not accepted as ids, because Python treats them as equal to `1`.
- **Legal ids:** Zero and negative ids are legal. They are hash map keys and never list indices.
- **Existing `children` field:** A flat record that already has a `children` field raises `ValueError`.
- **Extra fields:** Other fields, such as an author or a like count, are kept.
- **Mutation:** The input does not change. Each output comment is a shallow copy, so a nested value inside an extra field is still shared with the input.
- **Empty input:** The result is an empty list.
- **Depth:** No function in this entry recurses over the tree. Python's default limit is 1000 frames, and a reply chain can be longer than that.
