# m078: Check whether brackets are balanced (solution)

The source gave only a title, so there is no source example to check. This solution covers the standard problem and my variants.

**Clarifying questions:**

- Can the string hold characters other than the six brackets? I assume not, and I raise `ValueError` if one appears.
- Is the empty string balanced? I assume yes.
- Does one type have to sit outside another? I assume no.
- How long can the string be, and how deep can it nest? I plan for 200000 characters, so I avoid recursion.
- Do you want only a yes or no answer, or also the position of the error?

**Brute force:**

Delete every adjacent pair `()`, `[]` or `{}`, and repeat until nothing changes. The string is balanced exactly when nothing is left. A nonempty balanced string has an innermost pair, and its two brackets are adjacent, so there is always a pair to delete. Deleting or inserting an adjacent pair does not change whether the string is balanced. One pass costs $O(n)$, and a deeply nested string needs about $n/2$ passes. The total is $O(n^2)$ time and $O(n)$ space.

**Optimal approach:**

The most recent open bracket must be closed first. A stack returns the most recent item first, so it fits this rule.

1. Read the string from left to right.
2. For an opening bracket, push the closing bracket that it needs.
3. For a closing bracket, pop the top of the stack. If the stack is empty or the popped value differs, the string is broken.
4. At the end, the string is balanced only if the stack is empty.

Pushing the needed closer keeps the comparison to one equality test. Pushing the opener and looking up its partner later works equally well.

After each step, the stack holds the exact text that would complete the prefix, read from top to bottom. This explains both checks. A closer that differs from the top cannot be repaired by later text, and a nonempty stack at the end means that closers are missing.

**Why it is optimal:**

- **Time:** Suppose a correct algorithm answers `True` on a balanced string without reading position $i$. Change that character to a bracket of another type. The original type now has unequal numbers of openers and closers, so the new string is not balanced. The algorithm sees the same characters and still answers `True`, which is wrong. So it must read all $n$ characters of a balanced string, and $O(n)$ time is optimal in the worst case.
- **Space for one pass:** Take the $2^{n/2}$ strings made of $n/2$ openers, each `(` or `[`. For two different strings $p$ and $q$, the closers that complete $p$ do not complete $q$. A deterministic one-pass algorithm must therefore be in different states after $p$ and $q$. It needs at least $n/2$ bits, so linear memory cannot be avoided in one pass.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `is_balanced`, `first_break_index` | $O(n)$ | $O(d)$ for largest depth $d \le n$ |
| `is_text_balanced` with $p$ pairs | $O(n + p)$ expected | $O(d + p)$ |
| `is_round_balanced` | $O(n)$ | $O(1)$ variables |
| `BracketChecker.feed` for a chunk of $m$ characters | $O(m)$ | $O(d)$ kept between calls |

**Variants:**

1. **Where it breaks:** The scan is the same, and it returns the current index at the first bad closer. If the scan ends with a nonempty stack, it returns `len(s)`. The base function calls this one and checks for `None`.
2. **Text with chosen bracket pairs:** The mapping becomes a parameter, and other characters are skipped. The code rejects a mapping that uses one character twice, because its role would be unclear.
3. **One bracket type:** All entries on the stack would be equal, so their count is enough. The count must never drop below zero, and it must end at zero.
4. **Input in chunks:** The stack and a broken flag become fields of an object. The code validates the whole chunk before it changes any field, so a rejected chunk has no effect.

**Follow-ups:**

1. **Less memory with three types:** One pass needs linear memory in the worst case, as shown above. With random access to the string, a slower method uses only a fixed number of counters. First check that the depth, counted over all types, never goes below zero and ends at zero. Then, for each closer, scan left with a counter to find its opener, and compare the types. This takes $O(n^2)$ time. If the input is a mutable list that I may overwrite, I can store the stack in its already read part, and the time stays $O(n)$.
2. **Why counts per type fail:** Counts lose the order between types. In `([)]`, each type is balanced alone, and its own count never goes below zero, but the pairs cross.
3. **A 50 GB file:** I read the file in chunks and keep the stack between chunks, as in variant 4. Memory depends on the nesting depth, and typical files are shallow. For very deep nesting, I can store runs such as `(` times 1000000, or write the lower part of the stack to disk. To run in parallel, I reduce each chunk to its unmatched closers followed by its unmatched openers. Neighboring chunks then merge by matching the openers of the left one with the closers of the right one. A type mismatch inside a chunk or in a merge means that the file is not balanced.
4. **Shortest text to append:** I run the scan. If a closer is bad, no text can help. Otherwise the answer is the stack read from top to bottom. It is the shortest because each open bracket needs its own closer.
5. **Source code:** Brackets inside string literals and comments do not count. I add a small tokenizer with states for code, string and comment, including escape characters. Only brackets in the code state reach the checker. A real parser for the language is safer when its string rules are complex.

**Pitfalls:**

- Popping from an empty stack crashes on input such as `")"`. Check for an empty stack first.
- Returning `True` after the loop without checking the stack accepts `"(("`.
- One shared counter for all types accepts `"(]"`.
- A recursive solution can pass Python's default limit of 1000 calls on deep input.
- An early exit for odd lengths is correct, but it must come after validation if invalid characters have to raise an error.

**How to say it in the interview:**

1. "I will confirm the input first: only the six bracket characters, and the empty string counts as balanced."
2. "A simple method deletes adjacent pairs until nothing changes. It takes quadratic time on deep nesting."
3. "The last bracket opened must be the first one closed, so I will use a stack of the closers that I still need."
4. "On an opener I push its closer. On a closer I pop and compare, and I return false if the stack is empty or the types differ."
5. "At the end the stack must be empty. The time is linear, and the space is the largest nesting depth."
6. "I will trace `([)]`, a lone `)`, and `((`, because they cover the three ways to fail."
