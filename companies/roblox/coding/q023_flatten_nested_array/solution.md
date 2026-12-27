# q023 solution: Flatten a nested array

Only a one-line summary was reported, so this answer covers the standard form and the choices listed in `question.md`.

**Clarifying questions:**

1. Do you want a function that returns a list, or an iterator that gives one integer at a time?
2. Can an item be anything other than an integer or a list, for example a tuple, a string or `None`?
3. How deep can the nesting be? This decides whether recursion is safe.
4. May I change the input, or must it stay as it was?
5. Can a list be empty, or contain itself?

**Brute force:** Remove one level of brackets per pass, and repeat until no inner list is left. Each pass copies every item that remains. With $N$ items in total and $D$ levels, this takes $O(N \cdot D)$ time. An input such as `[[[...], 1], 1]` has $N$ proportional to $D$, and the passes then take $\Theta(N^2)$ time.

**Optimal approach:** Read the input once, in the order in which a person reads it. When an integer appears, add it to the output. When an inner list appears, pause the current list, read the inner list to its end, and then resume the paused list at the next item.

The key insight is that the only thing to remember is where each open list was paused. The list opened last is finished first, so these positions belong on a stack. Each stack entry is a Python iterator, which already remembers its position.

Recursion does the same thing with the call stack:

```python
def flatten_recursive(nested):
    out = []

    def visit(items):
        for item in items:
            if isinstance(item, list):
                visit(item)
            else:
                out.append(item)

    visit(nested)
    return out
```

This short version is a fine first answer. It fails near 1,000 levels, because that is Python's default recursion limit. The explicit stack in `solution.py` has no such limit, and the tests run it on 100,000 levels.

The code also keeps the ids of the lists that are open now. If an inner list is already open, it contains itself, and the function raises `ValueError`. The id leaves the set when the list is finished, so the same list may appear in two separate places.

Here is a trace of `[1, [2, []], 3]`:

| Step | Item read | Open lists after the step | Output |
|---|---|---|---|
| 1 | `1` | outer | `1` |
| 2 | `[2, []]` | outer, inner | `1` |
| 3 | `2` | outer, inner | `1, 2` |
| 4 | `[]` | outer, inner, empty | `1, 2` |
| 5 | end of the empty list | outer, inner | `1, 2` |
| 6 | end of the inner list | outer | `1, 2` |
| 7 | `3` | outer | `1, 2, 3` |

**Why it is optimal:** Suppose that no list object appears twice. A correct algorithm must look at every item. If it skips an integer, that integer could have a different value, and the output would be wrong. If it never looks inside an inner list, that list could be empty or could hold a 7, and the two answers differ. So any correct algorithm needs $\Omega(N)$ time, and this one takes $O(N)$. I make no claim that the extra space is the smallest possible.

**Complexity:** Let $N$ be the number of items, where each inner list counts as one item, and let $D$ be the largest number of lists open at once.

- Each item is read once, and each list is opened and closed once. The time is $O(N)$ on average, because the set of ids uses hashing.
- The extra space is $O(D)$, plus the output list.
- A list object that appears in several places counts once for each place. Sharing can make $N$ far larger than the memory that the input uses.

**Variants:**

1. **Iterator class:** `NestedIterator` keeps one list and one index per open level. `hasNext()` moves forward through inner lists and ends of lists until it stands on an integer, and it does not move past that integer. `next()` calls `hasNext()`, returns the integer and moves the index by one. A single `hasNext()` can take $O(N)$ time on a long run of empty lists. A full pass still takes $O(N)$, because every move happens once, so the average per integer is $O(1)$ when most items are integers. LeetCode 341 wraps each item in an object, so there you replace the type checks with `isInteger()`, `getInteger()` and `getList()`.
2. **Python iterator:** `iter_flatten` returns a generator that runs the same loop with `yield`. A generator runs no code before the first `next()`, so the function checks the outer value before it creates the generator. After it raises `ValueError`, a generator is finished, and a later `next()` raises `StopIteration`. The class raises the error again, because it does not move past the bad item.
3. **Limited depth:** The number of open lists gives the current level. An inner list is opened only when `len(stack) <= depth`. Otherwise it goes to the output whole. At depth 0 only the outer list is ever open, so the result is a new outer list with the same items.
4. **Change the caller's list:** `flatten_in_place` builds the full result first and then assigns it to `nested[:]`. The slice matters, because `nested = ...` would only rename a local variable. An error in the input is raised before the assignment, so the list stays unchanged. This still uses $O(N)$ extra space.

**Follow-ups:**

1. **100,000 levels:** The recursive version raises `RecursionError`. Raising the limit only moves the problem. The explicit stack lives on the heap, so its depth is bounded by memory.
2. **Only the first ten integers:** Offer `iter_flatten` with `itertools.islice`. It reads only up to the tenth integer and keeps $O(D)$ state. Empty lists before that point still cost time, because each one must be opened.
3. **A list that contains itself:** The flat result would have no end, so the function raises `ValueError`. The check looks only at lists that are open now. A check against every list seen so far would wrongly reject `[x, x]`.
4. **Other item types:** Agree on which types count as containers. Opening every iterable goes wrong with strings, because a string of one character yields itself and the loop does not end. I would pass an explicit tuple of container types, such as `(list, tuple)`, and treat everything else as a value.
5. **Text input:** If the text is valid JSON, use `json.loads` and then `flatten`. With Python 3.14.6 it read 100,000 levels on my machine, but some older versions raise `RecursionError` on deep text. Without a parser, one pass over the characters is enough. Collect the digits and the sign, and finish a number at a comma or a closing bracket. Deleting every bracket and splitting at commas is not enough by itself, because `[[], 1]` leaves an empty piece and broken text is accepted.
6. **JavaScript:** The built-in call is `nested.flat(Infinity)`, and `flat()` with no argument removes only one level. An interviewer will usually want the loop written by hand. This version keeps the same stack of half-read arrays, and it uses no recursion. It leaves out the type checks and the loop check.

```javascript
function flatten(nested) {
  const out = [];
  const stack = [[nested, 0]]; // one [array, next index] pair per open level
  while (stack.length > 0) {
    const top = stack[stack.length - 1];
    if (top[1] === top[0].length) {
      stack.pop();
      continue;
    }
    const item = top[0][top[1]++];
    if (Array.isArray(item)) stack.push([item, 0]);
    else out.push(item);
  }
  return out;
}
```

I ran this code with Node 25.9.0 on the five examples and on 100,000 levels, and it passed. In the same run, `flat(Infinity)` raised a `RangeError` on the 100,000 levels.

**Pitfalls:**

- `isinstance(True, int)` is true in Python, so a boolean passes as an integer unless you check for it.
- `out = out + part` inside a loop copies the output each time and can take quadratic time. Use `append` or `extend`.
- A stack that receives the items of a list from left to right gives them back from right to left. Push them reversed, or store positions as this solution does.
- `hasNext()` must not use up an integer, and `next()` must work when the caller never calls `hasNext()`.
- An iterator can hold only empty lists, so `hasNext()` must look inside them before it returns `True`.
- An integer can follow a deep inner list, as in `[1, [2], 3]`. Forgetting to resume the outer list loses it.

**How to say it in the interview:**

1. "I will confirm the format first. Items are integers or lists, any list can be empty, and I return a new list from left to right."
2. "The direct solution is recursion. I visit each item, add integers to the output, and call the function again on inner lists."
3. "That takes linear time, but Python stops near 1,000 levels. I will keep my own stack of half-read lists, so deep input works."
4. "I trace `[1, [2, []], 3]` to show that the outer list resumes after the inner one ends."
5. "Time is linear in the number of items, and the extra space is the nesting depth plus the output."
6. "If you want one integer at a time, the same stack becomes an iterator. Then I run my own tests for empty lists, deep nesting, bad items and a list that contains itself, because hidden tests may cover them."
