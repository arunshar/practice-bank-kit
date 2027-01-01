# o030: Guess a number when each response is one call late, solution

I wrote this answer from scratch.

**Clarifying questions:**

1. Is the delay exactly one call every time? The report says yes.
2. May I guess the same number twice? One candidate was told no, so I plan for no.
3. Do you count calls in the worst case, and does the last collecting call count? I assume yes to both.
4. Must I submit the secret, or is it enough to know it? I return it once one candidate is left.
5. In Part 2, do you want fewer batch calls or fewer guesses? May a batch leave a game out? The best method depends on these answers.

**Brute force:** Submit 1, 2, 3 and so on, and stop when a reply is `0`. This takes up to $n + 1$ calls, because the last reply is one call late, and it takes $O(1)$ space.

A better first version is ordinary binary search that submits each midpoint twice. The first reply is about older work, and the second reply is about the midpoint. It needs at most $2\lfloor \log_2 n \rfloor$ calls, which is 58 calls for $n = 10^9$. This is `find_secret_with_repeats`. It breaks the no-repeat rule, and it wastes every other call.

**Optimal approach:** Each call must carry a number anyway, so that number should be a useful guess. At any time I know two things: the candidate range, and one guess $p$ whose reply is still on its way. The next guess $q$ goes out before I know on which side of $p$ the secret lies.

- I place $q$ inside the larger side of $p$.
- If the secret is on that side, $q$ is already in progress, and no call was wasted.
- If the secret is on the other side, $q$ tells me nothing new. That side costs one extra call.

The key insight is that the two sides have different costs, so they should have different sizes. The side that holds $q$ may be larger. The other side must be smaller, because it starts one call behind.

Let $A(k)$ be the largest range that $k$ calls can solve when no useful guess is waiting. Let $B(k)$ be the same when a well-placed guess is already waiting. Then:

$$A(0) = B(0) = 1, \qquad A(k) = B(k-1), \qquad B(k) = B(k-1) + A(k-1) + 1.$$

The first rule spends one call to submit a guess. The second rule adds the side that holds $q$, the side that does not, and $p$ itself. With $B(-1) = 1$ this gives $B(k) = B(k-1) + B(k-2) + 1$, which is 1, 3, 5, 9, 15, 25 and so on. These numbers grow like Fibonacci numbers, and $A(k) = 2F_{k+1} - 1$ with $F_1 = F_2 = 1$.

To guess inside a block of $m$ candidates, take the smallest $k$ with $B(k) \ge m$. Leave $\min(B(k-2), \lfloor (m-1)/2 \rfloor)$ candidates on the small side. The other side then holds at most $B(k-1)$ candidates, so both sides fit their budgets.

Here is the game for $n = 10$ and secret 6:

| Call | Guess | Reply | Candidates after the reply |
|---|---|---|---|
| 1 | 5 | `None` | 1 to 10 |
| 2 | 9 | `1`, so 5 was too low | 6 to 10 |
| 3 | 7 | `-1`, so 9 was too high | 6 to 8 |
| 4 | 6 | `-1`, so 7 was too high | 6 |

Every guess is a current candidate other than $p$. All older guesses have already been answered, so they are out of the range. Therefore no number is ever submitted twice. The last collecting call follows the same rule. It happens only when at least two candidates remain, so an unused one exists.

**Why it is optimal:** I show by induction that no deterministic method beats $A(k)$ and $B(k)$ in the worst case.

1. With zero calls left, no reply can come, so one candidate is the limit. This gives $A(0) = B(0) = 1$.
2. Suppose $p$ is waiting and $k$ calls remain. The next guess $q$ is fixed before the reply about $p$ arrives.
3. The guess $q$ lies on at most one side of $p$. That side holds at most $B(k-1)$ candidates by induction. The other side has no useful guess waiting, so it holds at most $A(k-1)$.
4. If $q$ lies on neither side, both sides hold at most $A(k-1)$, and $A(k-1) \le B(k-1)$. The total is at most $B(k-1) + A(k-1) + 1$ in every case.
5. When nothing useful is waiting, the next call only submits a guess. Its reply carries no information, so $A(k) \le B(k-1)$.

The construction above reaches both limits, so `calls_needed(n)` is exact. The tests also compare it with an exhaustive search over all strategies for every $n$ up to 70.

Since $F_k$ grows like $\varphi^k$ with $\varphi \approx 1.618$, the worst case is about $\log_\varphi n \approx 1.44 \log_2 n$ calls. For $n = 10^9$ it is exactly 43 calls. This confirms the 1.44 figure that a commenter gave. I did not derive the 1.67 figure from the same discussion.

**Complexity:** `find_secret` makes about $1.44 \log_2 n$ calls and takes $O(\log n)$ time. The capacity numbers step down as the blocks shrink, so their total cost is also $O(\log n)$. Space is $O(1)$. For $g$ games, the batch version takes $O(g \log N)$ time for the largest bound $N$, and $O(g)$ space.

**Variants:**

- **Repeats allowed:** Submit each midpoint twice. This costs up to $2\lfloor \log_2 n \rfloor$ calls. The sample solution at the source has the same weakness. I ran a copy of that method, and its worst case was 20 calls for $n = 1000$. The worst case of `find_secret` is 14, and `find_secret_with_repeats` needs 18.
- **Part 2, fewest batch calls:** Keep one independent state per game, and advance all of them in each batch. The number of batch calls is the maximum of `calls_needed(n)` over the games. It cannot be lower, because the largest game alone needs that many and other games say nothing about it. A game sits out when its waiting reply will settle it, and this saves its last guess.
- **Part 2, fewest guesses:** A game sits out while its reply is on the way, and then it guesses the middle of its range. Each game makes at most $\lfloor \log_2 n \rfloor$ guesses. This is optimal, because $g$ guesses with three outcomes can separate at most $2^{g+1} - 1$ candidates. The price is up to $2\lfloor \log_2 N \rfloor$ batch calls.

**Follow-ups:**

1. **Many games at once:** I wrote the single game as a small state object with two steps, choose a guess and learn a reply. The batch version is then one loop over these objects. I store the previous batch, because a reply belongs to the guess in that batch and not to the current one.
2. **Repeats and neighbors:** Repeats cannot happen, as shown above. For neighbors, I put the smaller part of a block at the end that is far from the last guess, so the larger part lies between the two guesses. For $n = 1000$, the tests found at most two neighboring pairs in any game. When only a few adjacent numbers remain, a neighbor is often the only fresh candidate. The last collecting call could use a distant unused number if the interviewer wants that.
3. **Smallest number of calls:** `calls_needed(n)` returns the smallest $k$ with $A(k) \ge n$. The proof is above. Splitting into thirds with two probes takes three calls per round in the worst case, because the second probe also needs its reply. That is $3 / \log_2 3 \approx 1.89$ calls per halving, which is worse than 1.44.
4. **Several guesses per call, or threads:** Threads do not help with one checker, because the delay counts calls and not seconds. If one call could carry $b$ guesses for the same secret, each reply would cut the range into $b + 1$ parts. That would reduce the calls, but it would raise the total number of guesses.
5. **Delay of $d$ calls:** Keep a queue of the last $d$ guesses and match each reply to the oldest one. Asking one question and waiting costs about $(d + 1) \log_2 n$ calls. A better plan again fills the waiting calls with guesses inside the larger blocks. The state then holds up to $d$ waiting guesses, and I would find the best split with a small dynamic program first.
6. **Mixed goal for Part 2:** Games with small bounds have spare calls while the largest game finishes. They could wait for replies during those calls and save guesses. I did not implement this mix.

**Pitfalls:**

- Matching a reply to the current guess is the most common mistake. The reply belongs to the previous guess.
- A guess on the wrong side still gets a reply later. The code applies it with `max` and `min`, so it cannot widen the range.
- A plain midpoint is a poor choice for the next guess. It equals the waiting guess until the reply arrives.
- The last useful guess needs one more call to collect its reply.
- The sign can confuse you. Here `-1` means that the guess was too high.
- For $n = 1$ the answer is known at once, and no call is needed.

**How to say it in the interview:**

1. "Each reply describes my previous guess, so I will store that guess and always match the reply to it."
2. "The simple version asks each midpoint twice. It is correct and takes about $2 \log_2 n$ calls, but it repeats guesses."
3. "The second call is a free chance to guess. I will put the next guess in the larger side of the waiting guess before I know the answer."
4. "The side without the new guess is one call behind, so it must be smaller. That gives the rule: capacity equals the previous two capacities plus one, which grows like Fibonacci numbers."
5. "This takes about $1.44 \log_2 n$ calls, or 43 for a billion, and the same recurrence is a lower bound. No number repeats, because each guess is a live candidate."
6. "For the batch part I keep one state object per game. Before I code it, I want to ask whether you care more about batch calls or about total guesses."
