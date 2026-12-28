# m022 solution: Schedule dish steps across three chefs

The source describes the task but publishes no input format or data, so the contract is mine. The reported round is AI-assisted, with 4 to 5 sub-tasks and a code review step early on. That makes the checker and the explanation as valuable as the scheduler itself.

**Clarifying questions:**

- Do chefs differ by station, or does each chef have one speed? I assume a full table of seconds per chef and station.
- Can two chefs use the same station at once? I assume yes.
- May a dish change chefs between steps, and does a handover cost time? I assume that it may and that it is free.
- Do you need the exact best, or a good schedule within a time limit? The answer changes the algorithm, so I ask this first.
- How many dishes and steps are in the largest test?

**Brute force:** Try every order of placing the steps, and try every chef for each step. A placed step starts as soon as its chef and its dish are both free. With $N$ steps, dishes of length $k_1, k_2, \dots$ and $m$ chefs, this tries up to $\frac{N!}{k_1! \, k_2! \cdots} \cdot m^N$ plans. It is exact, and it is practical only for about 6 steps. The test file uses it as the referee.

**Optimal approach:** First make the kitchen run and check it on one example. `simulate_plan` does that. It keeps the time when each chef is free and the time when each dish is ready, and it places one decision at a time. The improvement then has three levels, and each one is useful in the interview.

1. **Baseline:** Give each step to its fastest chef, and plan one dish after another. This wastes time in two ways. A chef may wait for a dish although another dish has work ready. A slower chef may also stand idle while the fastest chef has a queue.
2. **Improved schedule for large orders:** Keep the time when each chef is free and the time when each dish is ready. Repeatedly take the next step of some dish and give it to the chef who would *finish* it first. The finish time counts both the wait and the speed, so a slower free chef can win. I run two priority rules, which are "earliest finish first" and "latest dish first". The second rule picks the dish with the largest sum of its ready time and its smallest remaining work. I keep the best of these two and the baseline. Then I run a local search that moves one step in the plan and gives a random chef to the step that lands there. It keeps the change when the finish time does not get worse.
3. **Exact schedule for small orders:** Many different plans lead to the same situation. A situation is the number of finished steps per dish, the time when each chef is free, and the time when each dish is ready. I build situations layer by layer, with one more placed step in each layer. I prune them in two ways.
   - **Dominance:** Take two situations with the same progress. If one is no later than the other in every time, I drop the other.
   - **Bound:** I drop a situation when even an optimistic completion cannot beat the best schedule found so far. The optimistic completion takes the largest of three times. They are the latest time at which a chef becomes free, the latest finish of any dish at its smallest remaining times, and the average load per chef.

The key insight is that the past matters only through these few times. How we reached them does not affect what remains.

`best_reordering` answers the narrow reading of the source, where each step keeps its fastest chef. A chef's time depends only on the station, so the baseline's chef for a station is fixed. I therefore give each chef only the stations where they are that choice, and I run the exact search on the smaller table. For large orders, `improved_schedule` on the same table looks for a good order without changing any chef.

In my 30-second example, the baseline plans one dish after another and finishes at 70. Chef 0 is the fastest at chopping, but it waits until second 20 for the fry of dish 0, and the other two chops queue behind that one. The better order lets chef 0 chop for dishes 1 and 2 while chef 1 fries for dish 0. It finishes at 40 with the same chef for every step.

In the first example, the baseline needs 12 seconds and the best schedule needs 8. Both use the fastest chef for every step. Only the order changes, because chef 0 chops for dish 2 while dish 0 is still frying. That is the effect that the source describes.

**Why it is optimal:** This argument covers `optimal_schedule`, and also `best_reordering` because it runs the same search on a smaller table of chefs. `improved_schedule` can miss the best finish time.

- **Earliest starts are enough:** Take any schedule and process its steps by start time. Moving each step as early as its chef's previous step and its dish's previous step allow never delays anything. Some best schedule therefore has only such starts.
- **Placing by start time is enough:** Among the best schedules of this form, take one with the smallest sum of start times, and list its steps by start time. Every step depends only on steps that start before it, because all durations are positive. The search can place the steps in exactly this order. It may therefore raise every free or ready time to the latest start placed so far.
- **Dominance is safe:** Suppose situation $A$ is no later than $B$ in every time. Any completion of $B$ also works from $A$ with the same step order, and no step finishes later. The best completion from $A$ is at least as good as the one from $B$. The previous point also applies when we start from $A$, so the search still reaches that completion.
- **The bound is safe:** A dish cannot finish before its ready time plus the smallest times of its remaining steps. The chefs together must also cover all remaining work, so the last chef cannot finish before the average.

No polynomial-time exact method is known, and one would prove P = NP. The proof is a reduction from the partition problem. Take positive integers $a_1, \dots, a_n$ with sum $2B$, and assume each $a_i \le B$, because a larger number makes an even split impossible. Make one single-step dish per number, with its own station that takes $a_i$ seconds for all three chefs. Add one more single-step dish that takes $B$ seconds. The total work is $3B$. All work finishes by time $B$ exactly when one chef cooks the extra dish and the numbers split into two halves of sum $B$. A fast exact scheduler would therefore solve partition.

**Complexity:** $N$ is the number of steps, $n$ the number of dishes, $m$ the number of chefs, and $R$ the value of `rounds`.

| Function | Time | Extra memory |
|---|---|---|
| `is_valid_schedule` | $O(N \log N)$ after the input check | $O(N + m)$ |
| `baseline_schedule` | $O(N m + N \log N)$ | $O(N + m)$ |
| `improved_schedule` | $O(N n m + N \log N)$ for the first schedules, then $O(R (N + n + m))$ | $O(N + n + m)$ |
| `optimal_schedule` | exponential in the worst case | exponential in the worst case |
| `simulate_plan` | $O(N m + N \log N)$ | $O(N + n + m)$ |
| `best_reordering` | exponential in the worst case | exponential in the worst case |
| `finish_time_floor` | $O(N m)$ | $O(N + n)$ |

The input check costs the size of the chef table plus $O(n + Nm)$, because it tests that some chef can work each step. Each polynomial time bound in the table also needs an added $O(n + m)$ term. That term matters when many dishes are empty or when there are many more chefs than steps. I timed `optimal_schedule` on random orders with three stations. On 150 orders of 4 dishes with 4 steps each, the median stayed under 0.2 seconds and the slowest under 1 second. On 40 orders of 12 single-step dishes, the median stayed under 2 seconds and the slowest under 6 seconds. Many short dishes are harder, because their steps can be mixed in more ways.

**Variants:**

- **Any number of chefs:** No function uses the number 3. The state of the exact search grows by one time per extra chef.
- **Missing skills:** A chef without the station is skipped when we choose. I check first that every needed station has at least one chef, so the choice is never empty.
- **Code review drill:** `ai_review.md` holds my practice version of the review step. It is not code from the source.
- **How good is the answer:** `finish_time_floor` returns a time that no schedule can beat. If a schedule reaches it, that schedule is best, and the local search stops. A gap proves nothing by itself. In the first example the floor is 6 and the best is 8.

**Follow-ups:**

1. **Reorder across dishes:** "A step blocks only its own dish, so a free chef can start a step of another dish. The baseline plans one dish completely before the next, so short early steps of later dishes can wait for no reason. I first keep the chefs fixed and change only the order, which isolates the effect of ordering. Then I allow other chefs, because a slower free chef can finish a step sooner than a fast chef with a queue." I then show both schedules side by side on the three-dish order.
2. **Exact and fast on every large order:** I would not promise that, because the reduction above shows that the problem is NP-hard. For large orders I return a good schedule together with the floor, so the caller sees the largest possible gap. With more time I would try a constraint solver with a time limit.
3. **How bad the baseline can be:** With $m$ chefs it is at most $m$ times the best finish time. Follow the last step backward. Each step started exactly when its chef or its dish became free, so an unbroken chain of steps leads back to time 0. The chain contains different steps at their smallest times, so its length is at most the sum $S$ of all smallest times. The best schedule needs at least $S / m$. The ratio can come close to 3 here. Take many single-step dishes where one chef needs 10 seconds and the other two need 11. The baseline gives everything to one chef.
4. **One unit per station:** Add a free time for each station. A step then starts at the latest of three times, which are the chef's, the dish's and the station's. The checker also tests overlaps per station. For $q$ units of a station, keep $q$ free times and take the earliest one. The exact search gains these times in its state, so it handles smaller orders.
5. **New dishes arrive:** Freeze the steps that have already started. Set each chef's free time and each dish's ready time from them, and then replan the rest with the same greedy method. Replanning everything can delay an old dish again and again, so I would add a priority that grows with waiting time.
6. **Checking AI code:** I write the checker first, and I keep it independent of the scheduler. Then I compare the scheduler with the brute force on hundreds of tiny random orders with a fixed seed. For large orders I check three facts: the schedule is valid, it is no later than the baseline, and it is no earlier than the floor. I also ask the assistant why a pruning rule is safe, because wrong pruning often passes the small examples.

**Pitfalls:**

- Do not optimize before the given example gives a correct result. The source reports that an E6 candidate was rejected on a companion prompt after missing a correctness bug. Run the example and check the schedule by hand first.
- Choosing the chef with the smallest working time ignores the queue. Compare finish times.
- A greedy schedule can be worse than the baseline on some orders. Keep the baseline as a candidate if you promise to beat or match it.
- The exact search must try slower chefs and busy chefs too. Trying only the earliest finish for each step can miss the best schedule.
- Dominance must compare the dish ready times as well as the chef free times. The mistake is rare on random orders, and the given tests pass without that comparison. Reason about the rule, and do not rely on a green run.
- Touching steps are legal. Using `>=` in the overlap test rejects good schedules.
- A chef number of -1 silently selects the last chef in a Python list, so the checker tests the range before it indexes.
- A local search without a fixed seed gives test failures that nobody can repeat.

**How to say it in the interview:**

1. "I will restate the rules: steps in a dish are ordered, a chef does one step at a time, and I minimize the finish of the last step. Do you need the exact best, and how large is the input?"
2. "First I read the code and run the example, and I fix any wrong result before I improve anything. A validity checker and the fastest-chef baseline give me a referee and a number to beat."
3. "The baseline wastes time because chefs wait. I will always pick by earliest finish, mix steps from all dishes, and keep the best of a few priority rules."
4. "The problem is NP-hard by a reduction from partition. For small orders I search over progress and free times, and I drop dominated states. For large orders I use the greedy method and local search."
5. "I test the exact search against brute force on tiny random orders, and I report the gap to a simple lower bound on large ones."
6. "If a station has limited units, I add a free time per station, and the rest of the code keeps its shape."
