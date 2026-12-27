# s077: Container with most water, solution

**Clarifying questions:**

- Do the lines between the two chosen ones take up space? I assume that they do not.
- Can a height be 0, and can the list hold fewer than two lines? I allow 0 and raise `ValueError` for fewer than two lines.
- Do you want the area or the two lines? The base problem returns the area, and the variant returns the lines.
- How long is the list? With 100,000 lines there are about 5 billion pairs, so checking every pair is too slow.

**Brute force:** Compute the area of every pair and keep the largest. This takes $O(n^2)$ time and $O(1)$ extra space.

**Optimal approach:** Put one pointer on the first line and one on the last line. Record the area, then move the pointer at the shorter line one step inward. Repeat until the pointers meet.

The key insight is about the shorter line. Suppose that the left line is the shorter one. Every other partner still available to it is closer, so the width is smaller. The water level cannot rise above the shorter line, so the height does not improve either. The current pair is therefore the best one left for this line, and we can drop the line for good.

A short trace on `[2, 9, 1, 5, 8, 3]` shows the steps.

| Left | Right | Area | Best | Move |
|---|---|---|---|---|
| 0 (2) | 5 (3) | 10 | 10 | left |
| 1 (9) | 5 (3) | 12 | 12 | right |
| 1 (9) | 4 (8) | 24 | 24 | right |
| 1 (9) | 3 (5) | 10 | 24 | right |
| 1 (9) | 2 (1) | 1 | 24 | right |

**Why it is optimal:**

*Correctness.* Let the pointers be at $l < r$ with $h_l \le h_r$. For any $k$ with $l < k < r$, the skipped pair $(l, k)$ has area

$$(k - l)\min(h_l, h_k) \le (k - l)\,h_l \le (r - l)\,h_l = \text{area}(l, r).$$

The area on the right was already recorded, so dropping line $l$ loses nothing. The case $h_l > h_r$ is the mirror image. Each pair is either visited or dropped in this way, so the recorded maximum is the true maximum.

*Lower bound.* Take a list where every height is 0 except one line $p$ of height 1. The answer is 0. If an algorithm never reads some other line $k$, we can change $h_k$ to 1. The answer becomes $|k - p| > 0$, but the algorithm still prints 0. A correct algorithm must therefore read at least $n - 1$ lines on this input, so the time is $\Omega(n)$. The two-pointer method matches that bound.

**Complexity:** The gap shrinks by 1 on each step, so there are exactly $n - 1$ steps. The time is $O(n)$, and the extra space is $O(1)$. The input check adds one more pass, which keeps the time at $O(n)$.

**Variants:**

- **Return the lines:** store the pair whenever the area strictly improves. The visited gaps are $n-1, n-2, \dots, 1$, so the first best pair that we meet is the widest one we visit. No wider best pair was dropped. When $h_l > 0$, the second inequality above is strict, so a dropped pair is strictly worse than the recorded one. When $h_l = 0$, the dropped pairs hold 0, so they matter only if the best area is 0. In that case the first and last lines win, and we visit them first. This also shows that the widest best pair is unique when the best area is positive, because we visit only one pair per gap.

**Follow-ups:**

1. **What are the costs, and can we do better?** The time is $O(n)$ and the extra space is $O(1)$. The lower bound above shows that no correct algorithm beats linear time in the worst case.
2. **How do you prove that nothing is missed?** I show that each dropped line is safe to drop. The discarded line is the shorter of the two. Its remaining partners are all closer, and the water cannot rise above the line itself. None of those pairs can beat the area that we just recorded.
3. **Do equal heights need special care?** They do not. Either pointer may move. The inequality needs only $h_l \le h_r$ or $h_r \le h_l$, and both hold here. A pair that beats the current one must use two taller lines, so it uses neither of these. My code moves the left one.
4. **How does this differ from trapped rain water?** That problem adds up the water above every bar, and the bars take up space. The water above a bar depends on the tallest bar on each side of it. Here we choose one pair, and the lines between do not matter. Both have a two-pointer solution, but the quantity tracked is different.
5. **Can we reduce the area computations further?** Yes. After a move, any line that is no taller than the line just dropped cannot improve the answer, because the gap is smaller and the level is no higher. An inner loop can pass over such lines. The worst case stays $O(n)$, so I mention it and keep the simpler code.

**Pitfalls:**

- Moving both pointers on every step is wrong. It checks only pairs that mirror each other around the center. On `[1, 1, 1, 10, 1, 10]` it finds 5, but the answer is 20.
- Moving the taller line is wrong. The shorter line limits the level, so that move drops pairs that may still win.
- The width is `j - i`. The formula `j - i + 1` counts lines and gives a wrong area.
- Sorting the heights loses the positions, and the width depends on them.
- In C++ or C#, check the limits before you choose the integer type. With the assumed limits the area stays below $10^9$, which fits in 32 bits.

**How to say it in the interview:**

1. "I will restate the task. I choose two lines, and the area is the distance times the shorter height. Lines between them do not matter."
2. "The direct method checks all pairs in quadratic time. That is too slow for 100,000 lines."
3. "I start with the widest pair. The shorter line limits the water, and all its other partners are closer. So this is its best pair, and I can drop it."
4. "I will code that with two pointers and record the best area before each move."
5. "I will trace a small case, then test two lines, equal heights and zeros."
6. "Each step removes one line, so the time is linear and the extra space is constant. Any correct method has to read nearly every line, so linear time is the best possible."
