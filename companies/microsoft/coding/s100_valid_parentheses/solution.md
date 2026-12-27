# s100: Valid parentheses, solution

The source gives only the title. The statement, limits and examples are the standard form or my own choices, and `question.md` labels them.

**Clarifying questions:**

- Which brackets can appear? The title says parentheses, but I assume all three kinds. With round brackets alone, one counter is enough.
- Is the empty string valid? I assume yes, because no bracket breaks a rule.
- Can other characters appear? I assume no. I raise `ValueError` for them, and a variant skips them instead.
- Must pairs nest, or is it enough that the counts agree? They must nest, so `([)]` is invalid.
- Is a yes or no answer enough, or should I report where the problem is? The base problem needs only `true` or `false`.

**Brute force:** Delete every adjacent pair `()`, `[]` or `{}`, and repeat until nothing changes. The string is valid exactly when nothing is left. Each pass costs $O(n)$. A fully nested string such as `((()))` loses one pair in each pass, so there can be $n/2$ passes. The total time is $O(n^2)$ and the space is $O(n)$. The tests use this method as the reference.

**Optimal approach:** A closing bracket has only one possible partner, which is the most recent opening bracket that is still unclosed. If it closed an older one, the pair would cross the newer one.

"Most recent first" is the order of a stack, so I scan from left to right and keep the unclosed opening brackets on a stack.

1. Push each opening bracket.
2. On a closing bracket, pop the top. Return `False` if the stack was empty or the kinds differ.
3. After the scan, return `True` only if the stack is empty, because anything left was never closed.

**Dry run:** For `([)]`, the scan pushes `(` and then `[`. The third character `)` needs `(`, but the top is `[`, so the answer is `False`.

**Why it is optimal:** Consider any valid string and change one character. A valid string has equal numbers of opening and closing brackets of each kind. The change breaks that balance for at least one kind, so the new string is invalid. An algorithm that skips a character of a valid string cannot tell the two strings apart. A correct deterministic algorithm must therefore read all $n$ characters of a valid string, so $O(n)$ time is the best possible.

The memory is also the best possible, up to a constant factor, for a deterministic algorithm that reads the string once from left to right. Take two different prefixes made of $k$ opening brackets. The closing sequence that completes one of them does not complete the other, so the algorithm must be in a different state after each prefix. There are $3^k$ such prefixes, so it needs at least $k \log_2 3$ bits. With $k = n/2$, this is $\Omega(n)$ bits. An algorithm that may reread the string can use less, as variant 4 shows.

**Complexity:** The time is $O(n)$, because each character is pushed at most once and popped at most once. The space is $O(n)$ in the worst case, for example when the string is all opening brackets. The code first checks the characters in a separate pass, which keeps the time at $O(n)$.

**Variants:**

1. **Report the problem:** `first_problem_index` stores indices on the stack, and the kind is read back from `s`. If the scan ends with entries on the stack, the bottom entry is the leftmost unclosed bracket. The cost is the same as the base.
2. **Brackets inside other text:** `is_valid_in_text` drops the other characters and calls the base function. The time is $O(n)$.
3. **Round brackets only:** With one kind, every stack entry is the same, so only the height matters. `is_valid_round` keeps that height as an integer. It fails if the height goes below 0 or does not end at 0. The time is $O(n)$ and the space is $O(1)$.
4. **Three kinds with fixed memory:** `is_valid_fixed_memory` first ignores the kinds and checks the height, as in variant 3. It then walks left from each closing bracket to the opening bracket at the same depth and compares the kinds. The time is $O(n^2)$ and the extra space is $O(1)$ integers. It trades time for memory, so I would use it only if the interviewer asks.
5. **Input in pieces:** `BracketStream` keeps the stack between chunks. The total time is linear in the input. The memory is proportional to the number of unclosed brackets. A flag remembers that the text is already broken.

**Follow-ups:**

1. **Why three counters are not enough:** Counters lose the order of the different kinds. The string `([)]` never takes a counter below 0 and ends with all three at 0, but it is invalid. One counter works only when there is one kind.
2. **A new pair such as `<` and `>`:** I would add one entry to the map from closing to opening brackets. The set of opening brackets is built from that map, so the scan does not change. A pair that uses the same character on both sides, such as quotes, needs a different rule because the character does not say whether it opens or closes.
3. **Testing without running code:** I would trace one string for each way to fail. `)` pops from an empty stack, `(]` has the wrong kind, and `(` leaves something on the stack. I would then trace the empty string and one valid nested string.
4. **Checking in parallel:** Yes. Each block can be reduced on its own to some closing brackets followed by some opening brackets, or to a definite mismatch. Two neighboring blocks merge by matching the opening brackets of the left one against the closing brackets of the right one. This merge is associative, so blocks can be combined in a tree. The reduced blocks can stay as large as the input for deeply nested text, so the speedup depends on the data.
5. **What a code editor needs:** It must skip brackets inside strings and comments, so it needs a tokenizer for the language. It should report positions, as variant 1 does, and continue after the first error. It should also avoid a full rescan after each keystroke. The block summaries from follow-up 4 can sit in a balanced tree, so that an edit rebuilds only the summaries above the changed block.

**Pitfalls:**

- The final check is easy to forget. Returning `True` after the loop accepts `((`.
- Popping without a check for an empty stack raises `IndexError` on `)`.
- A short version that treats every non-opening character as a closing one behaves oddly on bad input. In Python it can return `False` for `a` and raise `KeyError` for `(a`. This code checks the characters first.
- An odd length means invalid, so an early return is correct. It is only a shortcut and does not replace any other check.
- A recursive solution can pass Python's default recursion limit of 1000, because the nesting depth can reach 5,000 for a valid string of length $10^4$. The loop has no such limit.
- If the editor expects printed output, check the exact text. `answer_line` returns lowercase `true` or `false`, and Python prints `True` and `False` by default.

**How to say it in the interview:**

1. "I will confirm the input first. It has only six bracket characters, it can be empty, and I will treat an empty string as valid."
2. "A simple method removes adjacent pairs until nothing changes. That takes quadratic time on nested input."
3. "The key point is that a closing bracket must match the most recent unclosed opening bracket. A stack gives me exactly that one."
4. "I push opening brackets. On a closing bracket I pop and compare, and I fail if the stack is empty or the kinds differ. At the end the stack must be empty."
5. "I will trace `([)]`, then `)` and `((`, to cover the three ways to fail."
6. "This takes linear time and linear space in the worst case. If there were only one kind of bracket, a counter would replace the stack."

In the reported round, a harder problem came next. I would finish this one in about 10 minutes and tell the interviewer that I am ready to move on.
