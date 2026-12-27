# m062: Values that only the current user has

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty easy | roles Data Engineer | level IC6 target, as the recruiter told the candidate afterward | round technical phone screen, in a one-hour full-stack session | reported Sep 2026 | mentions 1

**Source:** a reported Meta interview (Sep 2026). The candidate gave only a one-line summary of the question. The source then expanded that summary into a full statement with an input format, limits and one example. A second page lists only a title and keywords. The interviewer's exact wording is therefore not known.

## Problem

You receive the name of one user, `current_user`, and a dictionary `user_values`. Each key in the dictionary is a user name, and each entry is a collection of integers that this user owns. Return the integers that `current_user` owns and that nobody else owns. Sort them from smallest to largest.

Write `values_only_user_has(current_user, user_values)`, which returns a list.

Also write `solve_text(text)`, which handles the source's text format and returns the output line:

- The first line holds the current user's name.
- The second line holds `n`, the number of user lines that follow.
- Each user line holds a name, then a count `k`, then `k` integers, all separated by spaces.
- The output is the answer with one space between numbers. It is an empty line when there is no such number.

## Examples

The first example comes from the source. The others are mine.

**Example 1 (source):**

```text
alice
3
alice 4 1 2 3 5
bob 3 2 4 6
carol 2 3 7
```

The output is `1 5`. Bob also owns 2 and Carol also owns 3, so only 1 and 5 remain.

| `current_user` | `user_values` | Result | Reason |
|---|---|---|---|
| `"a"` | `{"a": [9, -2, 9, 4]}` | `[-2, 4, 9]` | There is no other user, and the repeated 9 appears once. |
| `"a"` | `{"a": [1, 2], "b": [2, 1, 3]}` | `[]` | User b owns both values. |
| `"a"` | `{"a": [], "b": [1]}` | `[]` | The current user owns nothing. |
| `"a"` | `{"a": [5], "b": [8, 8]}` | `[5]` | Values that only b owns do not matter. |

## Constraints

These limits come from the source:

- There are $1 \le n \le 10^5$ users.
- All users together own at most $2 \cdot 10^5$ values.
- Each value is between $-10^9$ and $10^9$.
- The current user is guaranteed to appear in the input.

## Variants

The source shows no variants. These three are mine. The SQL one fits the round, because the same session also had a SQL question.

1. **Every user at once:** Write `all_exclusive_values(user_values)`. It returns a dictionary from every user to the sorted list of values that only this user owns. For the source example, the result is `{"alice": [1, 5], "bob": [4, 6], "carol": [7]}`.
2. **Live updates:** Write a class `ExclusiveValueTracker` with `add(user, value)`, `remove(user, value)` and `exclusive_values(user)`. Reads and changes can come in any order.
3. **SQL:** A table `user_values(user_id, value)` has one row per owned value. Write `exclusive_values_query()`, which returns one SQL query with the named parameter `:current_user`. The query returns one column with the base answer in ascending order.

## Follow-ups

The source shows no follow-ups. These five are mine:

1. How much extra memory do you need when the other users own far more values than the current user?
2. The product now asks this question for many users. What do you change?
3. The data has hundreds of billions of rows across many machines. How do you compute the answer for every user?
4. Your SQL returns no rows, although you can see an exclusive value in the table. What do you check first?
5. Which tests would you write?

## Assumptions

- **Repeats inside one user:** Owning a value twice is the same as owning it once. The value stays exclusive, and the output shows it once.
- **Missing current user:** The source guarantees that the user exists. The functions raise `ValueError` if this is broken, because an empty list would hide a misspelled name.
- **Empty collections:** A user may own nothing. That user still counts as present.
- **Names:** Names match exactly, including upper and lower case. A name in the text format has no spaces.
- **Input safety:** The functions never change `user_values`.
- **Repeated name in the text format:** Two lines with the same name describe one user, and their values are combined.
- **Bad text:** `solve_text` raises `ValueError` for a wrong `n`, a wrong `k`, a missing part, or extra nonblank lines. Numbers use the ten ASCII digits with an optional leading minus sign. Blank lines at the end are ignored.
- **Limits:** The code does not reject input that is larger than the stated limits.
- **Output text:** `solve_text` returns the line without a final newline, so an empty answer is the empty string.
- **All-users version:** Every user gets an entry, even when the list is empty.
- **Tracker:** Adding an owned value again changes nothing. Removing a value that the user does not own raises `ValueError`. Asking about a user who was never added raises `ValueError`. A user who lost every value stays known and gets an empty list.
- **SQL:** Rows may repeat. Rows with a NULL user or a NULL value are ignored. An unknown user gives no rows, because a query has no simple way to raise an error here.
