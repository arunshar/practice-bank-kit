# a042: Asteroid collision, solution

**Clarifying questions:**

- Is the list order the order on the line, and do all asteroids move at the same speed? I assume yes to both.
- What happens on a tie? Both asteroids are destroyed.
- Does the winner keep its full size? It does in the base problem.
- Can a value be zero? The source says that values are nonzero, so my code rejects a zero.
- Should I keep the input list unchanged? I return a new list unless you ask for the in-place version.

**Brute force:** Scan the list for a right-mover that stands directly before a left-mover. Settle that one collision, then scan again from the start. Stop when no such pair is left.

Each collision destroys at least one asteroid, so there are fewer than $n$ collisions. Each scan and each deletion costs $O(n)$, so the total is $O(n^2)$ time with $O(n)$ space for the working copy. The test file uses this method as its reference.

**Optimal approach:** Read the asteroids from left to right and keep the survivors of the part that you have read. Every list of survivors has the same shape, which is some left-movers followed by some right-movers.

The key insight is that a new asteroid can only fight the last survivor. A new right-mover fights nobody that you have read, so you append it. A new left-mover meets the nearest right-mover first, and that is the last survivor in the list. Adding and removing only at the end is what a stack does.

For a new left-mover, repeat these steps while the top of the stack moves right:

1. If the top is smaller, pop it and look at the next top.
2. If the sizes are equal, pop the top and drop the new asteroid.
3. If the top is larger, drop the new asteroid.

If the new asteroid is still alive at the end, push it. This happens when the stack is empty or when its top moves left.

This table traces `[10, 2, -5]`.

| Read | Action | Stack |
|---|---|---|
| `10` | It moves right, so push it. | `[10]` |
| `2` | It moves right, so push it. | `[10, 2]` |
| `-5` | 2 is smaller than 5, so pop 2. | `[10]` |
| `-5` | 10 is larger than 5, so drop the new asteroid. | `[10]` |

In `[-2, -1, 1, 2]`, no left-mover ever sees a right-mover on top of the stack. The loop body never runs, and all four values stay.

**Why it is optimal:** Any correct method must read every value. Take a list of positive numbers, where the answer is the list itself. If a method skips one value, I can change that value to another positive number. The correct answer changes, but the output of the method does not. So $\Omega(n)$ reads are needed, and the stack method matches that bound.

**Complexity:** The time is $O(n)$. Each asteroid is pushed at most once and popped at most once. Each pass of the inner loop either pops an asteroid or ends the loop, so there are at most $2n$ passes in total. The stack uses $O(n)$ space. When all asteroids move right, the output itself has $n$ values.

**Variants:**

1. **Separate collision helper:** `collide` returns the survivor of one meeting, or `None` for a tie. The main loop pops the top, calls the helper, and keeps the result as the value that still needs a place. If the right-mover wins, it is positive, so the loop ends and pushes it back. The helper removes the flag and lets you test the tie rule alone. The flag version avoids that extra pop and push. I find the helper version easier to explain because each loop pass has one meaning. The cost is the same.
2. **Damage:** The two signs are opposite, so the sum of the two values is the remaining value of the winner. A sum of zero means that both are gone. If the right-mover wins, the sum is positive and the loop ends. Each pass pops one asteroid, and each asteroid is pushed at most once, so the time stays $O(n)$. For `[5, -3, -3]`, the 5 shrinks to 2, and the second left-mover then wins with size 1. The answer is `[-1]`.
3. **Who destroyed whom:** Store indices in the stack so that each collision can record its destroyer. Survivors that move left never fight again, so the stack holds only right-movers. The cost is $O(n)$ time and space.
4. **Reuse the input list:** The front of the list acts as the stack, and a counter `size` marks its top. The stack never holds more values than you have read, so a write never lands on an unread value. This uses $O(1)$ extra space. Check all values first, so that a bad entry leaves the list unchanged.

**Follow-ups:**

1. **Loop inside a loop:** The time is linear. One left-mover may cause many pops, but each asteroid can be popped only once over the whole run. Every inner pass that does not pop ends its loop, and that happens at most once for each asteroid. The total is at most $2n$ inner passes.
2. **Order of collisions:** The order does not change the result. A right-mover can fight only its right neighbor, and a left-mover can fight only its left neighbor. So two facing neighbor pairs never share an asteroid. Settling one pair does not touch the other pair, which stays adjacent and still has to collide. Any two possible next collisions can therefore be swapped, and every full order contains the same collisions. The same argument covers the damage variant. The brute force in the tests picks a random pair each time, and the results agree.
3. **Arrivals at the right end:** Keep the stack between calls. One `add` can pop many asteroids, but $m$ calls cost $O(m)$ in total. That is $O(1)$ amortized for each call. Arrivals at both ends need a deque and the mirrored rule at the left end.
4. **Many machines:** Split the list into neighboring parts and settle each part alone. The order argument allows this, because collisions inside a part can go first. Each result has left-movers and then right-movers. To join two results, only the right-movers of the left part meet the left-movers of the right part. Join the parts in pairs, as a tree. The catch is that a result may be as long as its part, for example when nothing collides. The last join may then not fit on one machine, so the untouched ends should stay on disk where they are.
5. **Different speeds:** The method no longer works. A fast right-mover can catch a slow one, so we need a rule for that meeting. The time of each meeting now matters too, so the input needs positions and speeds. I would simulate events. A heap holds the meeting time of each neighboring pair, and a linked list holds the current neighbors. Each collision removes at least one asteroid and adds at most one new neighbor pair, so the time is $O(n \log n)$. Meetings of three or more at the same moment need their own rule.
6. **Cases to trace:** I trace a tie `[8, -8]`, repeated pops `[1, 2, 3, -9]`, a new asteroid that wins and then loses `[10, 2, -5]`, no collision `[-2, -1, 1, 2]`, and the empty list. I add `[5, 5, -5]`, because a wrong tie rule can remove both fives.

**Pitfalls:**

- Some solutions compare any two values with opposite signs. The pair `[-5, 5]` moves apart and must not collide.
- After a tie, the new asteroid is gone. If you forget to stop, it goes on to destroy the next one. The case `[5, 5, -5]` then gives a wrong result.
- An `if` in place of the `while` handles only one collision for each new asteroid. The case `[1, 2, 3, -9]` shows the error.
- The candidate in the report found it hard to keep track of when to push and when to pop. Decide the fate of the new asteroid first, and push in one place only, after the loop.
- A comparison that uses the signed value is wrong. Compare the top with `-current`.
- In the in-place version, `asteroids[size - 1]` reads the end of the list when `size` is 0. Check `size > 0` first.

**How to say it in the interview:**

1. "The sign is the direction and the absolute value is the size. Only a right-mover followed by a left-mover can meet. May I assume equal speeds and no zeros?"
2. "The direct method settles one facing pair at a time and rescans, which takes $O(n^2)$ time."
3. "The survivors so far are left-movers and then right-movers. A new asteroid can only fight the last one, so I will use a stack."
4. "For each left-mover, there are three outcomes against the top. It wins and continues, it ties and both go, or it loses. I push it only if it is still alive after the loop."
5. "Each asteroid is pushed once and popped at most once, so the time is $O(n)$ and the space is $O(n)$."
6. "Let me trace a tie, a chain of pops, and `[-2, -1, 1, 2]`, where nothing should collide." Do this without being asked, because the report says that the interviewer praised it.
