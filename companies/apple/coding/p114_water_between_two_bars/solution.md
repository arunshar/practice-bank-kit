# p114: solution

**Clarifying questions:**

- Do the bars between the two chosen ones take up space? I assume that they do not.
- Can a height be 0, and can the list hold fewer than two bars? I allow 0 and raise `ValueError` for fewer than two bars.
- Do you want the area or the two bars? The base problem returns the area, and the variant returns the bars.
- How long is the list? With the source's limit of 1000 bars there are 499,500 pairs, so checking every pair would still finish. With 100,000 bars there are about 5 billion pairs, and that is too slow.

**Brute force:** Compute the area of every pair and keep the largest. This takes $O(n^2)$ time and $O(1)$ extra space.

**Optimal approach:** Put one pointer on the first bar and one on the last bar. Record the area, then move the pointer at the shorter bar one step inward. Repeat until the pointers meet.

The key insight is about the shorter bar. Suppose that the left bar is the shorter one. Every other partner still available to it is closer, so the width is smaller. The water level cannot rise above the shorter bar, so the height does not improve either. The current pair is therefore the best one left for this bar, and we can drop the bar for good.

A trace on the first source example, `[1, 7, 2, 5, 4, 7, 3, 6]`, shows the steps.

| Left | Right | Area | Best | Move |
|---|---|---|---|---|
| 0 (1) | 7 (6) | 7 | 7 | left |
| 1 (7) | 7 (6) | 36 | 36 | right |
| 1 (7) | 6 (3) | 15 | 36 | right |
| 1 (7) | 5 (7) | 28 | 36 | left |
| 2 (2) | 5 (7) | 6 | 36 | left |
| 3 (5) | 5 (7) | 10 | 36 | left |
| 4 (4) | 5 (7) | 4 | 36 | left |

**Why it is optimal:**

*Correctness:* Let the pointers be at $l < r$ with $h_l \le h_r$. For any $k$ with $l < k < r$, the skipped pair $(l, k)$ has area

$$(k - l)\min(h_l, h_k) \le (k - l)\,h_l \le (r - l)\,h_l = \text{area}(l, r).$$

The area on the right was already recorded, so dropping bar $l$ loses nothing. The case $h_l > h_r$ is the mirror image. Each pair is either visited or dropped in this way, so the recorded maximum is the true maximum.

*Lower bound:* Take a list where every height is 0 except one bar $p$ of height 1. The answer is 0. If an algorithm never reads some other bar $k$, we can change $h_k$ to 1. The answer becomes $|k - p| > 0$, but the algorithm still prints 0. A correct algorithm must therefore read at least $n - 1$ bars on this input, so the time is $\Omega(n)$. The two-pointer method matches that bound.

**Complexity:** The gap shrinks by 1 on each step, so there are exactly $n - 1$ steps. The time is $O(n)$, and the extra space is $O(1)$. The input check adds one more pass, which keeps the time at $O(n)$.

**Variants:**

- **Return the bars:** store the pair whenever the area strictly improves. The visited gaps are $n-1, n-2, \dots, 1$, so the first best pair that we meet is the widest one we visit. No wider best pair was dropped. When $h_l > 0$, the second inequality above is strict, so a dropped pair is strictly worse than the recorded one. When $h_l = 0$, the dropped pairs hold 0, so they matter only if the best area is 0. In that case the first and last bars win, and we visit them first. This also shows that the widest best pair is unique when the best area is positive, because we visit only one pair per gap.

**Follow-ups:**

1. **What are the costs, and can we do better?** The time is $O(n)$ and the extra space is $O(1)$. The lower bound above shows that no correct algorithm beats linear time in the worst case.
2. **How do you prove that nothing is missed?** I show that each dropped bar is safe to drop. The discarded bar is the shorter of the two. Its remaining partners are all closer, and the water cannot rise above the bar itself. None of those pairs can beat the area that we just recorded.
3. **Do equal heights need special care?** They do not. Either pointer may move. The inequality needs only $h_l \le h_r$ or $h_r \le h_l$, and both hold here. A pair that beats the current one must use two taller bars, so it uses neither of these. My code moves the left one.
4. **How does this differ from trapped rain water?** That problem adds up the water above every bar, and its bars take up space. The water above a bar depends on the tallest bar on each side of it. Here we choose one pair, and the bars between do not matter. Both have a two-pointer solution, but the quantity tracked is different.
5. **Can we reduce the area computations further?** Yes. After a move, any bar that is no taller than the bar just dropped cannot improve the answer, because the gap is smaller and the level is no higher. An inner loop can pass over such bars. The worst case stays $O(n)$, so I mention it and keep the simpler code.

**Pitfalls:**

- Moving both pointers on every step is wrong. It checks only pairs that mirror each other around the center. On `[1, 1, 1, 10, 1, 10]` it finds 5, but the answer is 20.
- Moving the taller bar is wrong. The shorter bar limits the level, so that move drops pairs that may still win.
- The width is `j - i`. The formula `j - i + 1` counts bars and gives a wrong area.
- Sorting the heights loses the positions, and the width depends on them.
- In C++ or Swift, check the limits before you choose the integer type. With the source's limits the area is at most $999 \cdot 1000 = 999{,}000$, which fits in 32 bits.

**How to say it in the interview:**

1. "I will restate the task. I choose two bars, and the area is the distance times the shorter height. Bars between them do not matter."
2. "The direct method checks all pairs in quadratic time. That is fine for 1000 bars, and it is too slow for 100,000."
3. "I start with the widest pair. The shorter bar limits the water, and all its other partners are closer. So this is its best pair, and I can drop it."
4. "I will code that with two pointers and record the best area before each move."
5. "I will trace a small case, then test two bars, equal heights and zeros."
6. "Each step removes one bar, so the time is linear and the extra space is constant. Any correct method has to read nearly every bar, so linear time is the best possible."
