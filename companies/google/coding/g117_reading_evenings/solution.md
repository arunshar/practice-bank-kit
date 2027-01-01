# g117: Count the evenings needed to read all chapters in order

**Clarifying questions:**

- Do evenings without reading count? The statement says yes, and example 1 shows it.
- Can a chapter take exactly the time that is left? Yes, because the time left is enough to finish it.
- What are the limits on the two lists and on the minutes? The source gives none.
- Can the book be empty, or can an evening have 0 minutes? I return 0 for an empty book, and I allow empty evenings.

**Brute force:** Try every way to cut the chapters, in order, into groups for the first $k$ evenings, for $k = 0, 1, \dots, N$. Return the first $k$ where every group fits. The number of cuts is $\binom{M + k - 1}{k - 1}$ for $k \ge 1$, so this works only for small inputs. The tests use it as the check.

**Optimal approach:** The rules already say what to do, so follow them with two positions. One position is the next chapter, and the other is the current evening. On each evening, read chapters while the next one fits in the minutes that are left. Return the number of the evening as soon as the last chapter is done. Return `-1` when the evenings run out.

Example 1 runs as follows.

| evening | minutes | read | chapters done |
|---|---|---|---|
| 1 | 2 | nothing, because 2 < 3 | 0 |
| 2 | 5 | chapters 1 and 2, because 3 + 2 = 5 | 2 |
| 3 | 3 | chapter 3 | 3, so the answer is 3 |

**Why it is optimal:** Both lists must be read in full on some inputs.

- **Chapters:** Take $M$ chapters of 1 minute and one evening of $M$ minutes. The answer is 1. If any one chapter becomes 2 minutes, the answer becomes `-1`. A method that skips a chapter cannot tell these apart.
- **Evenings:** Take one chapter of 1 minute and $N$ evenings of 0 minutes. The answer is `-1`. If any one evening becomes 1 minute, the answer changes.

The worst case is therefore $\Omega(M + N)$, and the two positions reach it.

**Complexity:** Time is $O(M + N)$, because each step of a loop moves one position forward and neither moves back. The input check also reads each list once. Extra space is $O(1)$.

**Variants:**

1. **A chapter may continue:** The chapter borders no longer matter. Subtract each evening from the total number of minutes, and return the first evening where nothing is left. Time is $O(M + N)$ and extra space is $O(1)$.
2. **Equal evenings:** If $t$ minutes are enough, then $t + 1$ minutes are also enough, so a binary search on $t$ works. The answer is at least the longest chapter and at most the total $S$. Each check runs the base method in $O(M)$ time, so the total is $O(M \log S)$ time and $O(1)$ extra space.

**Follow-ups:**

1. **Return the plan:** Record the first and last chapter of each evening in the same loop. The output holds each chapter once and one list per evening, so time and space are $O(M + N)$.
2. **Leaving a chapter for later never helps:** After every evening, the greedy reader has finished at least as many chapters as any other valid plan. This is true before evening 1. Suppose the greedy reader has done $g$ chapters before some evening and the other plan has done $p \le g$. Suppose the other plan reaches $q$ chapters that evening. If $q \le g$, nothing is left to prove. If $q > g$, chapters $g + 1$ to $q$ were all read by the other plan that evening. They fit together, so the greedy reader also reaches at least $q$.
3. **Many schedules for one book:** Store the running totals of the chapter times once in $O(M)$ time and space. They increase, so a binary search finds how far each evening reaches. A schedule of $N$ evenings costs $O(N \log M)$. This helps when $N \log M$ is much smaller than $M$. With many short evenings, the base method is the better choice.
4. **Any order:** The problem becomes much harder. With equal evenings, it is bin packing, which is NP-hard. For a small book, I would keep for each set of finished chapters the earliest evening and the fewest minutes used on it. This has $2^M$ sets and up to $M$ next chapters for each set.

**Pitfalls:**

- **Counting only evenings with reading:** Example 1 would give 2, and the right answer is 3.
- **Using `<` where `<=` is needed:** A chapter that fills the evening exactly must be read. Example 3 tests this.
- **Carrying minutes over:** The time left on one evening is lost. Example 5 would otherwise give 2.
- **Looping while the chapter does not fit:** A loop over chapters that waits for a long enough evening must also stop when the evenings run out. Looping over the evenings avoids this error.
- **Returning the number of evenings planned:** The answer is the evening that finishes the book. In example 4, the answer is 3 although 4 evenings are planned.

**How to say it in the interview:**

1. "The rules fix the reader's choices, so I can follow them directly."
2. "I keep the next chapter and the current evening. Both only move forward."
3. "On each evening I read while the next chapter fits, and equal time counts as a fit."
4. "When the last chapter is done, I return the evening number. If the evenings run out, I return minus one."
5. "I will trace the first example, and then test an exact fit, an evening of 0 minutes and a chapter that is too long."
6. "The time is linear in both lists, and the extra space is constant."
