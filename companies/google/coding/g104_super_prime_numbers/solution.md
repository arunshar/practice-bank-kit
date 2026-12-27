# g104: Super primes

**Clarifying questions:**

- Is the range $[1, n]$ inclusive? I assume that it is.
- Should I return the count, the list, or a yes or no for one number? The three sources differ here.
- How large can the input be? The answer changes between testing each integer and building the numbers.
- Is this base 10? Is 1 treated as not prime? I assume yes to both.

**Brute force:** Test every integer from 1 to $n$. For each one, test every prefix for primality by trial division. A single primality test costs $O(\sqrt{m})$ for a number $m$. The total is at most about $O(n\sqrt{n})$, which is too slow for $n = 10^9$. A sieve of Eratosthenes up to $n$ is faster, but it still needs $O(n)$ memory and cannot reach $10^{18}$.

**Optimal approach:** The key insight is that deleting the last digit of a super prime gives another super prime. So every super prime with $d+1$ digits is some super prime with $d$ digits plus one more digit.

1. Start with 2, 3, 5 and 7.
2. Append 1, 3, 7 or 9 to each super prime of the current length. An even digit or 5 would give a number of at least 20 that is divisible by 2 or 5.
3. Keep a child if it is at most the limit and it is prime.
4. Stop when a length produces nothing.

This is a breadth-first search over a digit tree. It produces the values in ascending order without a sort. Shorter numbers come first, and within one length the parents and digits are both taken in increasing order.

The count is the length of that list. The check for one number does not need the list. It tests the prefixes from shortest to longest and stops at the first composite one.

**Why it is optimal:**

- The search only tests children of numbers that already passed. If $k$ values are found, it runs at most $4k$ primality tests after the four starting digits.
- Any method that returns the list must write $k$ numbers, so it needs $\Omega(k)$ time for the output.
- The tree is finite in base 10. Running the search to the end gives 83 super primes, and the largest is 73939133. No 9-digit super prime exists, so no longer one exists either, because its 9-digit prefix would be one.
- So with any limit the work is bounded by a constant. A stored table of the 83 values with binary search would answer faster. I would mention it and still write the search, because it shows the reasoning.

I do not claim that trial division is the best primality test. It is enough here because no tested number is above $10^9$.

**Complexity:**

| Task | Time | Space |
|---|---|---|
| List or count up to the limit | $O(k\sqrt{M})$, where $k \le 83$ and $M < 10^9$ is the largest candidate | $O(k)$ |
| Check one number with $d$ digits | $O(\sqrt{n})$ primality work for a super prime or a short input. The primality work is bounded by a constant for any value. Building the prefixes adds $O(d^2)$ digit work | $d$ stored prefixes, so $O(d^2)$ digits |

For a very long input, building the prefixes costs $O(d^2)$ digit work. That is irrelevant inside the stated bounds.

**Variants:**

- **A, count:** `count_super_primes(n)` returns the length of the list. $n = 100$ gives 13.
- **B, list:** `list_super_primes(limit)` returns the list, and `format_super_primes(limit)` returns the printed line.
- **C, check:** `is_super_prime(n)` and `format_check(n)` test the prefixes of one number.

**Follow-ups:**

1. **Very many count queries:** Build the full list once. There are only 83 values. Answer each query with a binary search (`bisect.bisect_right`), which takes $O(\log 83)$ time.
2. **Growing without bound:** The list stops at 73939133 after 83 values. The proof is the finished search. All ten digits after each parent are covered, because the skipped digits give multiples of 2 or 5. No 9-digit child is prime, so the tree has no more levels.
3. **Another base $b$:** Start from the primes below $b$. Append each digit from 0 to $b-1$ as `parent * b + digit`. You can skip digits that share a factor $g > 1$ with $b$, because $g$ then divides the child, and the child is larger than $g$. Larger bases can give much larger values, so use the Miller-Rabin test if trial division becomes slow.
4. **Deleting from the left:** These are left-truncatable primes. The tree now grows by adding a digit at the front, as `digit * 10**length + suffix`. Decide whether the digit 0 is allowed, because it changes the answer. The usual definition forbids it. I computed this set with a Miller-Rabin test. It is also finite, with 4260 members, and the largest is 357686312646216567629137. Miller-Rabin is then the better test. The values of one length still come out in order if the outer loop runs over the new digit.

**Pitfalls:**

- Treating 1 as prime makes 13 look like a super prime.
- Checking only that the number and its first digit are prime is wrong. Every prefix must be prime.
- Writing `divisor * divisor < n` in the primality test accepts squares of primes.
- Keeping a composite child for the next level lets numbers with a composite prefix into the answer.
- Sieving up to $10^{18}$ cannot fit in memory.
- Using `<` for the limit drops a super prime that equals the limit.
- Testing the longest prefix first can run for a very long time on a huge input.

**How to say it in the interview:**

1. "A super prime minus its last digit is again a super prime, so these numbers form a tree."
2. "The roots are 2, 3, 5 and 7. A child adds one digit, and only 1, 3, 7 or 9 can keep it prime."
3. "I will search level by level, keep the prime children that fit under the limit, and stop when a level is empty. The output is already sorted."
4. "The number of primality tests is at most four per value found, so it depends on the answer size and not on the limit."
5. "For one number I check its prefixes from shortest to longest and exit early."
6. "I will test 1, a limit equal to a super prime, the value 100 with 13 results, and a very large limit."
