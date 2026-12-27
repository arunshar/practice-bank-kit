# a049: Print comments as a nested thread

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, 30 minutes | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Aug 2026). A short statement, preparation notes and a list of cases to test were visible. The source showed no worked example, no solution code and no follow-up list.

## Problem

A discussion page stores its comments in one flat array. Each entry is a map with three fields: the comment's own `id`, the `parentCommentId` of the comment it replies to, and the comment text. A reply can have replies of its own, and there is no limit on how deep this goes.

Print every comment so that the reader can see the conversation. Each comment comes before its replies, and all the replies under one comment are finished before the next comment at the same level starts.

The statement leaves four rules open on purpose, and you should settle them with the interviewer before you code:

1. How does the data mark a top-level comment?
2. In what order do replies to the same comment appear?
3. What does the indentation look like?
4. What happens when a comment names a parent that is not in the array?

This entry uses these functions. The text field is called `text`.

```python
def thread_lines(comments, indent="  ", orphans="root", sibling_key=None) -> list[str]: ...
def print_thread(comments, indent="  ", orphans="root", sibling_key=None) -> None: ...
```

## Examples

The source gives no examples. All of these were added for this bank.

**Example 1, two top-level comments and mixed input order:**

```text
id  parentCommentId  text
4   2                Same here
1   None             How was the loop?
2   1                Four rounds
3   None             Any system design?
5   1                Mostly behavioral
6   3                One round
```

```text
How was the loop?
  Four rounds
    Same here
  Mostly behavioral
Any system design?
  One round
```

Comment 4 appears in the array before its parent, and it still prints under its parent.

**Example 2, a missing parent:** Comment 8 replies to comment 99, which is not in the array.

```text
id  parentCommentId  text
7   None             First
8   99               Reply to a missing comment
9   8                Reply to 8
```

| `orphans` | Output lines |
|---|---|
| `"root"` | `First`, `Reply to a missing comment`, `··Reply to 8` (each `·` is one space) |
| `"skip"` | `First` |
| `"error"` | `ValueError` |

**Example 3, empty input:** `[]` gives `[]`, and `print_thread([])` prints nothing.

**Example 4, a loop of replies:** Comment 1 replies to 2, and comment 2 replies to 1. The result is a `ValueError`.

## Constraints

- The source gives no numeric limits. The tests here use up to 100,000 comments, and all of them can sit in one chain.
- Input order is arbitrary, so a reply can come before its parent.
- An id is an integer or a non-empty string.
- The input must not be changed.

## Variants

1. **Explicit objects:** Build nested comment objects first, and print from them. The source says this form is accepted. The functions are `nested_comments(comments, orphans="root")` and `nested_lines(roots, indent="  ")`.
2. **No intermediate objects:** Print from the flat array without building comment objects, and keep input order among siblings. The source suggests practicing this form next to the first one. The function is `thread_lines`.
3. **Structure only (added for this bank):** `thread_order(comments, orphans="root", sibling_key=None)` returns `(depth, id)` pairs in print order.
4. **Another sibling order (added for this bank):** `sibling_key` sorts the comments at each level, for example by time or by votes.

## Follow-ups

The source lists no follow-ups. It does say that the interviewer can question your representation while you code. These are likely questions, added for this bank:

1. Why did you choose this representation, and when would you choose the other one?
2. What happens on a chain of 100,000 replies?
3. What do you do about duplicate ids and reply loops?
4. How do you show the newest or the most voted replies first?
5. The thread has millions of comments in a database. How do you show the first page?
6. A user deletes a comment that has replies. What should the page show?
7. New comments arrive while the page is open. How do you add them?

## Assumptions

1. **Root marker:** A comment is top-level when `parentCommentId` is `None` or the key is absent. The value `0` is an ordinary id and does not mark a root.
2. **Sibling order:** Siblings keep their input order, and so do top-level comments. With `sibling_key`, each level is sorted in ascending order of the key, and equal keys keep input order. The key function receives the original map.
3. **Indentation:** A line is the indent string repeated once per level, followed by the text. Top-level comments have level 0. The default indent is two spaces, and an empty string is allowed.
4. **Line breaks in the text:** One comment gives one list entry. Each `\n` inside the text is followed by the same indentation, so the whole comment stays aligned.
5. **Missing parent:** The default `"root"` prints the comment at level 0, in its input position among the top-level comments, and keeps its replies under it. `"skip"` drops the comment and everything below it. `"error"` raises `ValueError`. Any other policy name raises `ValueError`.
6. **Duplicate ids:** They raise `ValueError`, even when the two entries are identical.
7. **Loops:** A comment that replies to itself, or a longer loop, raises `ValueError` under every policy.
8. **Id types:** `1` and `"1"` are different ids. Zero and negative integers are valid ids. Booleans, floats, `None` and the empty string raise `ValueError` as ids. The same rule holds for a parent id, except that `None` marks a root.
9. **Bad entries:** An entry that is not a map, has no `id`, or has no string `text` raises `ValueError`. A non-string indent also raises `ValueError`.
10. **Errors and printing:** All checks finish before the first line is printed, so a bad input prints nothing.
