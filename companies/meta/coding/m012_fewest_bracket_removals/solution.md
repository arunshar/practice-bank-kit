# m012 solution: fewest parentheses removals

**Clarifying questions:**

- Do I return the string, or only the number of deletions? The problem asks for the string.
- Is any minimum answer fine when there is a tie? I assume that it is.
- Are `[` and `{` ordinary characters in the first part? I assume that they are, until the follow-up.
- For several types, must the result be a true minimum? This matters, because the simple rule does not give one on every input.

**Brute force:** Try every set of parentheses to delete, from the smallest set up, and stop at the first valid result. With $p$ parentheses in a string of length $n$, this costs $O(2^p \cdot n)$ time. The tests use it as the reference on short strings.

**Optimal approach:** Read the string once and keep a stack with the indices of every `(` that has no partner yet.

1. On `(`, push its index.
2. On `)`, pop when the stack is not empty. The popped `(` is its partner. When the stack is empty, mark this `)` for removal.
3. At the end, mark every index that is still on the stack.
4. Build the output from the characters without a mark.

The key insight is that a `)` is hopeless exactly when no earlier `(` is free. Later characters cannot help it, so the decision is final. A `(` can still find a partner later, so its decision waits until the end.

A version with two passes also works. The forward pass drops each unmatched `)`, and the backward pass drops each unmatched `(` with the same counter logic mirrored.

**Why it is optimal:** Let $p$ be the position of the last `)` that the scan removes, and let $d$ be the number of removed `)`. No `(` is waiting at that moment, so the prefix through $p$ holds exactly $d$ more `)` than `(`. Every prefix of a valid string has at least as many `(` as `)`, so any solution must delete at least $d$ characters from this prefix.

After $p$, the scan removes only the $e$ leftover `(`. All of them lie after $p$, and every other parenthesis there has a partner that is also after $p$. That suffix therefore holds exactly $e$ more `(` than `)`. Every suffix of a valid string has at least as many `)` as `(`, so any solution must delete at least $e$ characters there. The two parts do not overlap, so $d + e$ is a lower bound, and the scan reaches it. When the scan removes no `)`, the prefix is empty and the same argument holds with $d = 0$.

**Complexity:** The scan takes $O(n)$ time, and each index is pushed and popped at most once. The stack, the marks and the output take $O(n)$ space. Any correct method must read all $n$ characters in the worst case, because changing one unread character can change the answer.

**Variants:**

- **The rule from the source:** `remove_by_reported_rule` stores (index, expected closer) and pops only when the type matches. It takes $O(n)$ time and its result is valid. The result is not a minimum on every input. For `([)`, the `)` meets `[` on top and is deleted, and then both openers are deleted. The rule deletes 3 characters, but deleting only `[` leaves `()`. The gap has no fixed bound: $k$ copies of `(`, then one `[`, then $k$ copies of `)` cost the rule $2k + 1$ deletions, and the minimum is 1.
- **True minimum for several types:** `min_remove_multi` uses interval dynamic programming. Let $B(i, j)$ be the largest number of pairs that can stay among brackets $i$ to $j - 1$. Either bracket $i$ is deleted, or it pairs with a matching closer $k$:

$$B(i, j) = \max\Big(B(i+1, j),\ \max_{k} \big(1 + B(i+1, k) + B(k+1, j)\big)\Big)$$

  The recurrence covers every case, because the partner $k$ splits the rest into an inside part and an outside part that cannot cross. The code stores the choice for each interval and walks the choices to find what to keep.
- **Shrinking the input first:** The code first cancels neighboring matching pairs, such as `[]`, again and again. This is safe. Suppose the opener and closer of such a pair are neighbors among the remaining brackets. If an optimal answer keeps neither, adding both would improve it, which is a contradiction. If it keeps both, they are already partners. If it keeps only one, swap that bracket's partner for the unused neighbor. The size stays the same and the string stays valid. So some optimal answer keeps the pair together, and the rest can be solved alone. A string that is already valid then takes $O(n)$ time.
- **Dropping hopeless brackets:** A closer with no earlier opener of its type can never stay, and neither can an opener with no later closer of its type. The code deletes these and cancels again, until nothing changes. A string with one bracket type is then solved without the interval table.
- **Cost for several types:** Let $m$ be the number of brackets left after the first cancelling step. The time is $O(n + m^3)$ and the space is $O(n + m^2)$ in the worst case. Each cleaning round costs $O(m)$ and removes at least one bracket, so all rounds together cost $O(m^2)$. I do not claim that the cubic term is the best possible.
- **Count only:** `count_min_removals` replaces the stack with a counter of waiting `(`. It takes $O(n)$ time and $O(1)$ extra space.

**Follow-ups:**

1. **Several bracket types:** Start with the stack of (index, expected closer), because the interviewer probably expects it. Then show `([)` and say that the rule returns a valid string but not the smallest edit. Ask whether a valid result is enough. If a true minimum is needed, move to the interval method. A counter for each type is wrong, because it accepts the crossing string `([)]`.
2. **Proof for the base problem:** Split the string at the last removed `)`. The part up to and including it has $d$ extra closers and the part after it has $e$ extra openers. Each part forces that many deletions, and the parts do not overlap.
3. **Streaming input:** The scan can reject an unmatched `)` at once. It cannot confirm a `(` until its partner arrives, so output after the earliest waiting `(` must be buffered. If only the count is needed, one counter for waiting openers and one for removed closers are enough.
4. **All distinct answers:** First compute how many `(` and how many `)` must go. Then backtrack over the string with those two budgets, and prune whenever the closers exceed the openers. Skip repeated choices inside a run of equal parentheses, or collect the results in a set. The number of answers can grow exponentially, so the running time depends on the output size.

**Pitfalls:**

- Comparing only the total counts fails on `)(`, where the counts are equal and both characters must go.
- Forgetting the openers that remain on the stack leaves `(()` unchanged.
- Deleting from a Python string inside the loop costs $O(n)$ per deletion and shifts the later indices. Mark first and build once.
- Testing `i in stack` with a list makes the build step quadratic. Use a set or a list of flags.
- Calling the typed stack rule "minimum" is a wrong claim, and `([)` disproves it.
- A recursive interval solution can pass Python's default recursion limit of 1000. The code here is iterative.

**How to say it in the interview:** The source suggests writing the base version in under 8 minutes, so keep the talk short.

1. "I will confirm that any minimum answer is fine and that other characters stay in place."
2. "A `)` with no free `(` before it can never be fixed, so I mark it right away. A `(` may still find a partner, so I decide those at the end."
3. "I keep the indices of waiting openers on a stack, mark the bad indices in a set, and build the output once. That is linear time and space."
4. Trace `)x(y)z(` by hand: mark index 0, pair 2 with 4, mark 6, and return `x(y)z`.
5. "It is a minimum because the part up to the last bad `)` has that many extra closers, and the part after it has that many extra openers."
6. "For several types, I store the expected closer. That gives a valid string in linear time, but `([)` shows that it can delete too much. If you want the true minimum, I would use interval dynamic programming in cubic time."
