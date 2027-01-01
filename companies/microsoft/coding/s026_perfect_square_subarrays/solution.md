# s026: Solution

**Clarifying questions:**

- Is a subarray contiguous and nonempty? The source says contiguous, and its second example counts only the nonempty ones.
- Can values be 0 or negative? The source says that values run from 1 to 200, so they cannot.
- Do equal subarrays at different positions count separately? The source says that they do.
- How large can the answer be? With $n = 2 \cdot 10^5$ it can reach about $2 \cdot 10^{10}$, so the return type is a 64-bit integer.

**Brute force:** Try every start, extend the end one step at a time, and keep the exact product. Test each product with an integer square root. This checks $n(n+1)/2$ subarrays, which is about $2 \cdot 10^{10}$ for the largest input. The products also grow to more than a million bits, so each check becomes slow. Replacing the product with the parity state described below makes each check $O(1)$, but the total is still $O(n^2)$.

**Optimal approach:** The statement speaks only of an odd number of divisors, so the first step is to restate it. The divisors of $m$ pair up as $d$ and $m/d$, and a divisor pairs with itself only when $d^2 = m$. So the number of divisors is odd exactly when $m$ is a perfect square. I explain this step before I write any code. Follow-up 1 has the full proof.

A number is a perfect square exactly when every prime in its factorization has an even exponent. So I do not need the product. I need only one bit per prime, which says whether its exponent is odd.

1. **Mask for a value:** There are 46 primes up to 200, so a value fits in a 46-bit mask. Bit $i$ is 1 when prime $i$ has an odd exponent. For example, $12 = 2^2 \cdot 3$ has only the bit for 3, and 9 has mask 0. As a warm-up, write a small sieve that factors the numbers from 1 to 200. It should find these 46 primes, and the 200 values should give only 122 different masks.
2. **Mask for a product:** Multiplying numbers adds exponents, and adding exponents adds parities modulo 2. That is XOR. So the mask of a product is the XOR of the masks.
3. **Prefix masks:** Let $P_j$ be the XOR of the first $j$ masks, with $P_0 = 0$. The subarray from position $i$ to $j-1$ has mask $P_i \oplus P_j$. It is special exactly when $P_i = P_j$.
4. **Count equal pairs:** Scan from left to right and keep a dictionary from mask to the number of times it has appeared. At each step, add the count of the current mask, and then store the current mask. The dictionary starts with one 0 for the empty prefix.

For the reported example `[4, 3, 12]`, write each mask as a set of primes. The values have the masks `{}`, `{3}` and `{3}`, so the prefixes are `{}`, `{}`, `{3}`, `{}`. The empty set appears three times, which gives three equal pairs, and the answer is 3. For `[9, 9, 9]` all four prefixes are empty, which gives six pairs and the answer 6.

The same method counts the substrings in which every character appears an even number of times. It then keeps one bit per character.

**Why it is optimal:** Each special subarray matches one pair $i < j$ with $P_i = P_j$, and each such pair matches one special subarray. The scan counts each pair once, when it reaches $j$. For the lower bound, take an array of all ones, whose answer is $n(n+1)/2$. If an algorithm skips one element, that element could be 2. The answer would then be smaller, but the algorithm would return the same result. So any correct algorithm must read all $n$ elements on this input, and it needs $\Omega(n)$ time.

**Complexity:** Factoring touches at most 200 distinct values, which is constant work. The scan takes $O(n)$ expected time with a hash table. The space is $O(\min(n, 2^{46}))$, which is $O(n)$ here.

**Variants:**

1. **Longest special subarray:** Store the first prefix length at which each mask appears, and never overwrite it. When a mask appears again at length $j$, the best subarray that ends there has length $j$ minus the stored length. The time is $O(n)$ expected.
2. **Perfect powers:** The base task is the case $k = 2$. A number is a perfect $k$-th power exactly when every exponent is divisible by $k$. So keep each exponent modulo $k$ in place of its parity. The code stores these remainders as the digits of one number in base $k$. A value up to 200 has at most 3 distinct primes, because $2 \cdot 3 \cdot 5 \cdot 7 = 210$. Each step therefore changes at most 3 digits. For small $k$ the state is a short integer, and the time is $O(n)$ expected.
3. **Larger values:** There are 78498 primes up to $10^6$, so one bit per prime would make long masks. The code gives each prime a random 128-bit token and XORs the tokens. Equal prime sets give equal XORs, so no special subarray is missed. Two different prime sets collide with probability $2^{-128}$. By a union bound over about $2 \cdot 10^{10}$ pairs, the chance of any wrong match is below $10^{-27}$. A sieve up to the largest value $V$ gives the factors, so the total time is $O(V \log \log V + n \log V)$ expected.

**Follow-ups:**

1. **Odd number of divisors:** These are exactly the perfect squares. Divisors of $m$ come in pairs $(d, m/d)$. The two members differ unless $d^2 = m$. So the number of divisors is odd exactly when some $d$ pairs with itself, which means that $m$ is a perfect square. The formula agrees: $m = \prod p_i^{e_i}$ has $\prod (e_i + 1)$ divisors, and this is odd exactly when every $e_i$ is even.
2. **Multiplying the values:** Nine values of 200 already exceed a signed 64-bit integer, because $200^9 \approx 5 \cdot 10^{20}$. Python integers do not overflow, but they become very long. A floating-point square root also gives wrong answers for large products.
3. **Return type:** An array of $2 \cdot 10^5$ ones has 20,000,100,000 special subarrays. A signed 32-bit integer stops at 2,147,483,647. In Java or C++ the total must be 64-bit, and the 46-bit mask must be 64-bit too. The shift must be `1L << i` in Java.
4. **Even number of divisors:** Every product is a positive integer, so its number of divisors is either odd or even. The answer is $n(n+1)/2$ minus the base answer.
5. **Zeros and negatives:** The divisor rule and the perfect square rule stop agreeing, so I would ask which one applies. Zero is $0^2$, but every positive integer divides it, so it has no finite number of divisors. Under the perfect square rule, every subarray that contains a zero counts. I would split the array at the zeros, count inside each piece, and add the subarrays that contain a zero. A negative product is not a perfect square, so I would add one more bit for the sign. Under the divisor rule, a negative number has the same positive divisors as its absolute value, so I would ignore the sign.
6. **Many queries:** Store all prefix masks. The subarray `arr[l..r]` is special when $P_l = P_{r+1}$, which takes $O(1)$ time per query. To count the special subarrays inside a range, I need the equal pairs among $P_l, \dots, P_{r+1}$. If the queries are known in advance, Mo's algorithm sorts them by blocks and moves the two ends one step at a time. Each step changes the total by one frequency count. With $q$ queries this takes about $O((n + q)\sqrt{n})$ steps when $q$ is close to $n$.
7. **Stream:** Keep the current mask, the dictionary and the total. Each new value updates them in $O(1)$ expected time. The dictionary can gain one entry per value, so memory grows with the stream up to the number of possible masks.

**Pitfalls:**

- Multiplying the values does not work at this size. Nine values of 200 already overflow a signed 64-bit integer. An exact product over the largest input can pass 1.5 million bits, and every multiplication and square root takes longer as the product grows.
- A value of 1 has mask 0 and changes no prefix, but it must not be skipped. For example, `[2, 1, 2]` has two special subarrays, `[1]` and the whole array.
- The total needs 64 bits, because it can reach about $2 \cdot 10^{10}$.
- The dictionary must start with `{0: 1}`. Without it, every special subarray that starts at index 0 is missed.
- Add the count before storing the current mask. The other order also counts the empty subarray at each step.
- Use the parity of the exponent. A mask that only records which primes divide the value treats 4 like 2.
- Trial division leaves a prime behind when the loop ends. Forgetting it gives 7 the mask 0.
- A sliding window does not work here. In `[2, 2, 2]` the windows of length 1, 2 and 3 are not special, special and not special, so growing the window has no steady effect.
- A 32-bit mask is too short, because 46 primes are needed.

**How to say it in the interview:**

1. "A number has an odd number of divisors exactly when it is a perfect square, because divisors pair up as $d$ and $m/d$."
2. "Checking every subarray is quadratic, which is about $2 \cdot 10^{10}$ checks here. The products also overflow."
3. "A square needs even exponents, so I keep one parity bit per prime. There are 46 primes up to 200, so this fits in a 64-bit integer, and multiplying becomes XOR."
4. "A subarray is special when the prefix masks at its two ends are equal. So I count equal pairs with a hash map in one pass."
5. "I start the map with the empty prefix, and I return a 64-bit total because the answer can reach $2 \cdot 10^{10}$."
6. "I trace `[4, 3, 12]` and get 3. The time is linear, and that matches the lower bound, because every element can change the answer."
