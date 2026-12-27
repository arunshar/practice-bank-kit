# q023: Flatten a nested array

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported:** month untagged | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Roblox interview. Only a one-line summary was available. It says that a nested array becomes one flat list and that the left-to-right order stays. It shows no signature, example, limit, variant or follow-up. The rules below follow the standard form of the problem, and I filled the gaps.

## Problem

You receive an array, which is a Python list here. Each item is either an integer or another list of the same kind, so lists can sit inside lists to any depth. Any list may be empty.

Write `flatten(nested)`. It returns a new list that holds every integer in the order in which you would read them from left to right, with all inner brackets gone. The input must stay as it was.

## Examples

The source gives no example, so all of these are mine.

| Input | Output | What it covers |
|---|---|---|
| `[1, [2, 3], 4]` | `[1, 2, 3, 4]` | one inner list |
| `[1, [2, [3, [4]], 5], 6]` | `[1, 2, 3, 4, 5, 6]` | integers that follow a deeper list |
| `[[[]], [], [7, []]]` | `[7]` | empty lists add nothing |
| `[]` | `[]` | empty input |
| `[[0, -1], [0]]` | `[0, -1, 0]` | zero, a negative value and a repeated value |

## Constraints

The source states no limits. I chose these:

- The input holds up to $10^6$ items in total, where each inner list also counts as one item.
- The nesting can be 100,000 levels deep.
- Aim for time that grows linearly with the number of items.

## Variants

The summary describes none. The listing tags the question with the word "iterator", so an iterator version is a likely extension. Variant 1 is the well-known related problem LeetCode 341, and the others are mine.

1. **Iterator class:** Write `NestedIterator(nested)` with two methods. `hasNext()` tells whether another integer is waiting, and `next()` returns it. Calling `hasNext()` many times does not use up any integer. Do not flatten everything in the constructor.
2. **Python iterator:** Write `iter_flatten(nested)`, which returns the integers one at a time in the same order.
3. **Limited depth:** Write `flatten_to_depth(nested, depth)`, which removes at most `depth` levels of inner brackets. For `[1, [2, [3, [4]]]]`, depth 0 gives `[1, [2, [3, [4]]]]`, depth 1 gives `[1, 2, [3, [4]]]`, and depth 2 gives `[1, 2, 3, [4]]`.
4. **Change the caller's list:** Write `flatten_in_place(nested)`, which returns `None` and leaves the flat result in the same outer list object.

## Follow-ups

The source shows none. These are mine.

1. What happens to your code when the nesting is 100,000 levels deep?
2. The caller needs only the first ten integers of a huge input. Which version do you offer, and what does it cost?
3. What if a list contains itself?
4. What if the items can also be tuples, strings or other iterables?
5. What if the input arrives as text, such as `"[1,[2,3]]"`?
6. How would you write it in JavaScript, and what does the built-in method do?

## Assumptions

- **Function or iterator:** The summary asks for a single list, so the base problem is the function. Variants 1 and 2 cover the iterator.
- **Item type:** The summary does not name the type of the values. I chose integers.
- **Return value:** `flatten` returns a new list. The input and its inner lists do not change.
- **Order and repeats:** The order is left to right, and repeated integers all stay.
- **Allowed items:** An item is an integer or a list. A boolean, `None`, a float, a string, a tuple or any other type raises `ValueError`. An outer value that is not a list also raises `ValueError`, and the iterator versions raise it when they are created.
- **When a bad item is noticed:** `flatten` and `flatten_in_place` raise before they give any result, and `flatten_in_place` then leaves the list unchanged. The two iterator versions return the good integers first and raise when they reach the bad item. `NestedIterator` raises again on every later call.
- **After the last integer:** `NestedIterator.next()` raises `StopIteration`.
- **A list that contains itself:** This raises `ValueError`, whether the link is direct or goes through other lists.
- **The same list object in two places:** This is allowed when neither place is inside the other. Its integers appear once for each place.
- **Depth rule:** `depth` counts the levels of inner brackets to remove. Depth 0 returns a new outer list with the same items. A depth larger than the real nesting gives the same result as `flatten`. A negative number, a boolean or a value that is not an integer raises `ValueError`.
- **Lists that stay in Variant 3:** They are the caller's own list objects, not copies, and nothing inside them is checked.
- **Changes during a visit:** The caller does not change the input while an iterator is in use.
