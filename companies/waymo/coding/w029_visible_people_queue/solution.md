# w029: Solution

**Clarifying questions:**

- Do people look only toward the back of the line? Yes, toward larger indices.
- Must the people between be shorter than both ends, or only shorter than the viewer? They must be shorter than both.
- Can two heights be equal? The source says no. I would still ask for the tie rule, because one comparison depends on it.
- How long can the line be? The source shows no limit, so I aim for linear time.

**Brute force:** For each person `i`, walk toward the back and keep the tallest height passed so far. Count person `j` when that maximum is below both `heights[i]` and `heights[j]`. Stop when somebody at least as tall as person `i` appears. This takes $O(n^2)$ time in the worst case, for example on a falling line, and $O(1)$ extra space.

**Optimal approach:** Scan from the back to the front and keep a stack of the people who are still visible to somebody further ahead.

The key insight is that a taller person permanently hides the shorter people behind them. Suppose person `i` is taller than person `j`, and `i` stands ahead of `j`. Then nobody ahead of `i` can see `j`, so `j` can be thrown away after `i` is processed. The people who remain get taller as we look further back.

For person `i`, with the nearest remaining person on top of the stack:

1. Pop every height shorter than `heights[i]`, and count each one. Person `i` sees all of them.
2. If the stack is not empty, count one more. This is the first taller person, who is visible and blocks everyone further back.
3. Store the count and push `heights[i]`.

This is the trace for `[10, 6, 8, 5, 11, 9]`. The top of the stack is on the right.

| Person | Height | Popped | Taller one left | Answer | Stack after |
|---|---|---|---|---|---|
| 5 | 9 | none | no | 0 | `[9]` |
| 4 | 11 | 9 | no | 1 | `[11]` |
| 3 | 5 | none | yes, 11 | 1 | `[11, 5]` |
| 2 | 8 | 5 | yes, 11 | 2 | `[11, 8]` |
| 1 | 6 | none | yes, 8 | 1 | `[11, 8, 6]` |
| 0 | 10 | 6, 8 | yes, 11 | 3 | `[11, 10]` |

**Why it is optimal:** The output holds $n$ numbers, and writing them takes $\Omega(n)$ time. The scan takes $O(n)$ time, so no algorithm is faster by more than a constant factor. This argument covers time only. Follow-up 5 discusses the space.

**Complexity:** The time is $O(n)$, because each height is pushed once and popped at most once. The stack uses $O(n)$ extra space in the worst case. A rising line causes it, because the scan starts at the tallest person and never pops anyone. The check for repeated heights uses a set, which adds expected $O(n)$ time and $O(n)$ space.

**Variants:**

1. **Equal heights:** The tie rule changes one step. Pop the strictly shorter people as before. If a person remains, count them, and pop them too when their height is equal. That equal person is now hidden from everyone further ahead. The time stays $O(n)$.
2. **Both directions:** The rule treats the two ends the same way, so `i` sees `j` exactly when `j` sees `i`. Run variant 1 on the line and on the reversed line, then add the two results for each person. The time is $O(n)$.
3. **People join over time:** Scan from front to back. The stack holds the people who can still see a newcomer. A newcomer adds 1 to the count of each shorter person and removes them, because the newcomer blocks their view. The newcomer then adds 1 to the next person left, who is at least as tall. That person is removed only if the heights are equal. One `join` can take $O(n)$ time, but $n$ joins take $O(n)$ in total. A call to `counts` copies the list in $O(n)$ time.
4. **Pair questions:** For each person, store the nearest person behind who is at least as tall, and the nearest such person ahead. Take `i < j`. If `heights[i] <= heights[j]`, they see each other exactly when `j` is the first blocker behind `i`. Otherwise they see each other exactly when `i` is the first blocker ahead of `j`. The code tests both conditions with an `or`, which is safe because either one alone implies visibility. Preparation takes $O(n)$ time, and each pair takes $O(1)$ time.

**Follow-ups:**

1. **Correctness:** Before person `i` is processed, the stack holds exactly the people behind `i` who are taller than everyone between `i` and them. This is true at the back, where the stack is empty.
   - Person `i` can only see people on the stack, because a visible person must be taller than everyone between.
   - Read the stack from the top as $t_1, t_2, \dots$, with rising heights. The tallest person between `i` and $t_m$ is $t_{m-1}$. So `i` sees $t_m$ exactly when $m = 1$ or $t_{m-1}$ is shorter than `i`.
   - The visible people are therefore all the shorter ones on the stack plus the first taller one. That is what the code counts.
   - After the count, person `i` stands between the next viewer and everyone on the stack. The people shorter than `i` no longer qualify, and the taller ones still do. Popping the shorter ones and pushing `i` keeps the statement true.
2. **Running time:** The code has a loop inside a loop. One person can pop many others, so a single step can cost $O(n)$. Every pop removes a height that was pushed once, so there are at most $n$ pops in the whole run. The total work is $O(n)$.
3. **Largest sum:** For $n \ge 2$ distinct heights, the sum is at most $2n - 3$. The sum equals the number of pops plus the number of people who still have a taller person on the stack. Let $s$ be the final stack size, so there are $n - s$ pops. The person at the back never has a taller person left. If $s = 1$, the person at the front has none left either, so the sum is at most $(n - 1) + (n - 2)$. If $s \ge 2$, it is at most $(n - 2) + (n - 1)$. The line `[5, 1, 2, 3, 6]` reaches the bound with a sum of 7.
4. **Front person leaves:** The other answers do not change, because each person counts only people behind them. Drop the first count. For the growing line of variant 3, also remove that person from the bottom of the stack if they are still there. A double-ended queue does this in $O(1)$ time, together with an offset for the indices.
5. **Less memory:** The brute force needs only $O(1)$ extra space, but it takes $O(n^2)$ time in the worst case. I do not know from memory a linear-time method with $O(1)$ extra space, so I would say that. If the input may be overwritten, the stack can live inside the input array. Position `i` is read before it is needed for storage, and the stack never holds more people than have been processed, so it fits in the back part of the array. This gives $O(n)$ time and $O(1)$ extra space, at the price of destroying the input.

**Pitfalls:**

- Forgetting the first taller person. The extra 1 applies only when the stack is not empty.
- Counting everyone left on the stack. The first taller person blocks the rest.
- Checking only the viewer's height. In `[10, 8, 5]`, person 0 is taller than everyone but cannot see height 5 behind height 8.
- Comparing with `<=` when heights repeat. In `[5, 5, 6]` that pops the equal person 1 as if they were short. Person 0 then also counts height 6, although person 1 blocks that view.
- Leaving an equal person on the stack in variant 1. In `[3, 1, 1, 5]` person 0 would count both people of height 1.
- Using a negative index in variant 4. Python would read from the end of the list without an error, so the code rejects it.

**How to say it in the interview:**

1. "Let me restate the rule. Person `i` sees person `j` when everyone between is shorter than both. I assume that the heights are distinct and that people look toward the back."
2. "The direct method walks back from each person with a running maximum. It is $O(n^2)$ on a falling line."
3. "A taller person hides shorter people behind them from everyone further ahead. So I scan from the back and keep only the people who are not hidden. Their heights rise as I look further back."
4. "For each person I pop and count the shorter ones, then add one if a taller person remains. Then I push the current height."
5. "Each height enters and leaves the stack at most once, so the time is $O(n)$ and the space is $O(n)$."
6. "I will check a rising line, a falling line, an up-and-down line and one person. If heights could repeat, I would agree on the tie rule and also pop the equal person."
