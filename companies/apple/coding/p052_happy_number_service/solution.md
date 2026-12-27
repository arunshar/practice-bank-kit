# p052: Solution

**Clarifying questions:**

- How large can $n$ be? I assume 64 bits, and I ask whether longer numbers can arrive as text.
- What should zero or a negative number do? I raise an error.
- Is the traffic billions of requests in total or per second? Do callers send one number at a time, or can they send batches?

**Brute force:** Follow the values and keep them in a list. Stop at 1, or stop when a value is already in the list. If the path has $L$ distinct values, the list searches cost $O(L^2)$. A set makes each lookup $O(1)$ on average, so the walk costs $O(L)$ steps. `is_happy` uses the set. This is a good first answer, and it is fast enough for one call. For starts below 1,000, a run saw 11.65 distinct values on average and 19 at most.

**Optimal approach:** Store the answer for every value below 1,000 once, at startup. For each request, apply the replacement until the value is below 1,000, and then read the table.

Two facts make this work.

1. **The answer is stable:** One step never changes the answer. The number $n$ and its digit-square sum $S(n)$ lie on the same path. One reaches 1 exactly when the other does.
2. **The value shrinks:** Large values fall fast. A number with $d$ digits gives $S(n) \le 81d$, because each digit adds at most $9^2 = 81$. A number with $d \ge 4$ digits is at least $10^{d-1}$, and $81d < 10^{d-1}$ for every $d \ge 4$. The case $d = 4$ is $324 < 1000$. Each further digit adds 81 on the left and multiplies the right by 10. So every value of 1,000 or more gets strictly smaller.

The second fact also proves that `is_happy` stops. The value falls until it is below 1,000. After that, a value has at most three digits, so the next one is at most $3 \cdot 81 = 243$. The path then stays between 1 and 243, and it must repeat a value or reach 1.

For a 64-bit input the count is small. The largest value has 19 digits, so one step gives at most $19 \cdot 81 = 1539$. Any value up to 1539 then gives at most 243, which 999 reaches. So two steps are enough. One step is enough up to 12 digits, because $12 \cdot 81 = 972$.

**Why it is optimal:** Any correct method must read every digit in the worst case. Take $n = 10^{d-1}$, which is a 1 followed by zeros. It is happy, since its sum is 1. If a method skips one of the zeros, change that zero to 1. The sum becomes 2, and 2 is not happy. If it skips the leading 1, change it to 2. The sum becomes 4, and 4 is not happy. The method saw the same digits in both cases, so one of its answers is wrong. This gives a lower bound of $d$ digit reads, and the first step already matches it up to a constant factor.

**Complexity:** Let $d$ be the number of digits.

| Version | Time per request | Extra space |
| --- | --- | --- |
| `is_happy` with a set | $O(d)$ digit operations | $O(1)$, because few values fit in the final range |
| `is_happy_fixed_memory` | $O(d)$ digit operations | three integers |
| `HappyNumberService.answer` | $O(d)$ digit operations, then one table read | 1,000 bytes, shared |

The walk below 1,000 has a bounded length, so all three have the same growth rate. The table wins on the constant factor, since it removes the walk. The table takes $O(1)$ time to build because its size is fixed. These counts treat arithmetic on one machine word as one operation, and variant 4 covers numbers that do not fit.

**Variants:**

1. **Fixed memory:** Floyd's method moves one value by one step and another by two steps. Both enter the final cycle, and the gap between them shrinks by one each round, so they meet. The number is happy when they meet at 1. Another version stops at 1 or 4, because every unhappy number enters the cycle 4, 16, 37, 58, 89, 145, 42, 20. If you use the number 4, say how you know. It is enough to check all starts from 1 to 243, and I ran that check for 1 to 999.
2. **The service:** The constructor builds an immutable `bytes` table. `answer` reduces the number and reads the table. `answer_many` checks each number, so a bad one fails the batch.
3. **Count the replacements:** Apply the step until the value is below the bound. The bound must be at least 5, because the cycle never goes below 4.
4. **Very long numbers:** Count how often each digit appears, and add count times digit squared. This is one linear pass over the text. Repeated division by 10 on a huge Python integer takes quadratic time in $d$. Recent Python versions also refuse to convert an integer longer than 4,300 digits to text by default.

**Follow-ups:**

1. **Billions of requests:** The computation is tiny, so the network and request handling dominate the cost. I would do four things.
   - Ship the function and its table as a small library, so that most callers never send a request.
   - Offer a batch endpoint for the rest, because one round trip can then carry thousands of numbers.
   - Run stateless copies behind a load balancer, near the callers. Every copy holds the full table, so there is no sharding and no shared state.
   - Size the fleet from a load test. As an illustration, if one server handles a million single requests per second, then $10^9$ per second needs 1,000 servers plus spare capacity. That rate is an assumption, and I have not measured it.

   For more speed on each machine, store the digit-square sum of every three-digit group from 000 to 999. A 19-digit number then needs 7 lookups in place of 19 digit operations. I would measure this before keeping it.
2. **Why values fall quickly:** A number grows by a factor of 10 with each digit, but its digit-square sum grows by at most 81. So a $d$-digit number becomes at most $81d$ in one step. A value below $10^{18}$ has at most 18 digits, so it drops to at most 1458. That is above 1,000, so the claim "one step gets below 1,000" is false, and a second step is needed in some cases.
3. **Preparing answers:** The table covers a range that every path enters and never leaves. That turns a very large set of inputs into 1,000 stored answers. The same table serves every request, so there is no miss.
4. **Cache size and updates:** A table of 1,000 bytes is easy to read and fits in a normal first-level CPU cache. As a bit set it takes 125 bytes. A table for 1 to 243 also works, at the price of one more step for some inputs. A cache keyed by the original number is a poor choice, because there are up to $10^{18}$ keys and a miss costs very little to compute. The definition never changes, so there is no expiry and no invalidation. Build the table at startup or compile it in, and ship any fix as a normal release.
5. **Concurrency:** Finish the table before the server accepts traffic, and never write to it again. Threads that only read immutable data need no lock. If you build it on first use, publish it only once it is complete, for example with a one-time initializer. In CPython, use several processes for CPU-heavy work, because the standard build runs Python code in one thread at a time.
6. **A shared cache such as Redis:** I would not use one here. A network round trip costs far more than two digit sums and a local read. It also adds a dependency that can fail.
7. **Testing and monitoring:** Compare the table with a direct simulation, and test the values around 999, 1000, 1458 and $2^{63}-1$. At startup, check a few known answers and the count of happy numbers below 1,000, which is 142. In production, watch latency, error rate and CPU load, and limit the batch size so that one caller cannot use up a server.

**Pitfalls:**

- Taking exactly one step before the lookup reads past the end of a 1,000-entry table. For example, $10^{18}-1$ gives 1458. Use a loop.
- Writing `n > 1000` in that loop fails for exactly 1000, since the last index is 999.
- Forgetting the cycle makes the function run forever on 2.
- A negative number can loop forever with floor division, because `-1 // 10` is `-1` in Python. Validate first.
- `isinstance(True, int)` is true in Python, so reject `bool` on purpose if you validate types.
- `str.isdigit` accepts characters outside 0 to 9, such as a superscript two.

**How to say it in the interview:**

1. "I replace the number with its digit-square sum until I see 1 or a repeated value. A set finds the repeat."
2. "I will trace 19, which goes 82, 68, 100, 1, and then 2, which comes back to 4."
3. "If memory must be fixed, I use a slow and a fast pointer over the same sequence."
4. "For scale, I notice that a $d$-digit number falls to at most $81d$. A 64-bit input is below 1,000 after at most two steps."
5. "So I store 1,000 answers at startup, reduce each input with a loop, and read the table. The table never changes, so threads need no lock."
6. "The network now costs more than the math. I would ship this as a library, batch the remote calls and run stateless copies."
