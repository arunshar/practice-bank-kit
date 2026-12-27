# u102: Minimum time to complete a number of trips

Only the title was available from the source. This answer solves the standard form stated in `question.md`.

**Clarifying questions:**

- Do all buses start at time 0, and can a bus start its next trip at once?
- Does a trip that ends exactly at time $T$ count at time $T$?
- Are the durations integers, and do you want an integer answer?
- How large are the number of buses, the durations and the number of trips? This decides whether replaying every trip is fast enough.

**Brute force:** Keep the next finish time of every bus in a min-heap. Pop the earliest finish `total_trips` times and push that bus back each time. The last popped time is the answer. With $n$ buses and $k$ trips this takes $O(n + k \log n)$ time and $O(n)$ space. Trying $T = 1, 2, 3, \dots$ and summing the trips at each $T$ also works, but it takes $O(n \cdot \text{answer})$ time, and the answer can reach $10^{14}$.

**Optimal approach:** It is easy to check a given time $T$. Bus $i$ has finished $\lfloor T / t_i \rfloor$ trips, so the fleet has finished $f(T) = \sum_i \lfloor T / t_i \rfloor$ trips. More time never removes a finished trip, so $f$ never decreases. The times that are long enough therefore form one unbroken block at the right end. We binary search for the first time in that block. The search can stop at $\min_i t_i \cdot k$, because the fastest bus alone finishes $k$ trips by then.

**Why it is optimal:** The search is correct because $f$ is non-decreasing and $f(\text{high}) \ge k$. It keeps the answer inside `[low, high]` and shrinks that range on every step. An exact method must also look at every bus in the worst case. Take $n$ buses that all have duration $M > n$, and ask for $n$ trips. The answer is $M$. A method that skips one bus cannot tell this input from one where that bus has duration 1, and there the answer is $n$. So $\Omega(n)$ is a lower bound. I do not claim that the logarithmic factor is needed. The last follow-up gives a bound that does not depend on the size of the answer.

**Complexity:** The time is $O(n \log(\min_i t_i \cdot k))$. With the usual limits this is $10^5$ buses times about 47 steps. The extra space is $O(1)$.

**Variants:** The source showed none. The same method applies to other questions of the form "what is the smallest capacity or time that is enough", as long as a larger value never does worse.

**Follow-ups:**

1. **Ready times:** Bus $i$ finishes $\lfloor \max(0, T - r_i) / t_i \rfloor$ trips by time $T$. The `max` matters, because floor division of a negative number would subtract trips. The count still never decreases. A safe upper end is $\min_i (r_i + t_i k)$. The code copies the pairs, so it uses $O(n)$ extra space.
2. **Rest between trips:** The $m$-th trip of a bus ends at $m t_i + (m - 1) r$. Solving for $m$ gives $\lfloor (T + r) / (t_i + r) \rfloor$ trips by time $T$. A safe upper end is $\min_i t_i \cdot k + r (k - 1)$.
3. **No dependence on the size of the answer:** Let $R = \sum_i 1 / t_i$ and $L = \lfloor k / R \rfloor$. We know $f(L - 1) \le (L - 1) R < k$, so the answer is at least $L$. Each floor loses less than 1, so $f(L) > L R - n > k - R - n$. Since $R \le n$, fewer than $2n$ trips are missing at time $L$. If $f(L) \ge k$, the answer is $L$. Otherwise we put each bus's next finish after $L$ into a min-heap and pop until the missing trips are done. This takes $O(n \log n)$ arithmetic operations. $L$ must be computed exactly, for example with `fractions.Fraction`, and those fractions can grow large. For that reason I would code the binary search first.

**Pitfalls:**

- In Java or C++, the upper end can overflow 32 bits, so use 64-bit integers. With the upper end $\min_i t_i \cdot k$, the sum is at most $n k = 10^{12}$. With a looser upper end such as $10^{14}$, the sum over $10^5$ fast buses can reach $10^{19}$ and pass the signed 64-bit limit. Stopping the sum once it reaches $k$ avoids this.
- Using `max(time) * total_trips` as the upper end is correct, but it is looser than using the minimum.
- Returning as soon as $f(T) = k$ is wrong, because a smaller $T$ may also reach $k$. Waiting for exact equality also fails, because $f$ skips counts when buses finish together.
- A loop that sets `low = middle` can run forever. Use `high = middle` and `low = middle + 1`.
- Estimating the answer with floating point can be off by one.

**How to say it in the interview:**

1. Restate the task and confirm that a trip ending exactly at $T$ counts.
2. Describe the heap replay and say that its cost grows with the number of trips.
3. Point out that checking one value of $T$ is a single pass over the buses.
4. Say that the count never decreases as $T$ grows, so the smallest good $T$ can be binary searched.
5. Give the two ends of the range, write the loop, and state the cost.
6. Test `[1, 2, 3]` with 5 trips, a single bus, and several buses that finish together.
