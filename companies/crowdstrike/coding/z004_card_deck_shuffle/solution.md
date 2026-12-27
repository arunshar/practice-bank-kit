# z004: solution

**Clarifying questions:**

1. May I call a library shuffle, or should I write the algorithm?
2. Should I shuffle in place or return a new list?
3. What random source may I assume, and must the result be unpredictable to players?
4. Does "equal probability in any position" mean that all $52!$ orders are equally likely? I would aim for that. It is stronger than the per-card condition, and it implies it.

The per-card condition alone is weak. Rotating the deck by a random offset from 0 to 51 puts each card in each position with probability $1/52$. It can produce only 52 orders, so it is not a real shuffle.

**Brute force:** Copy the deck into a pool. Draw a random index from the pool, move that card to the output, and delete it from the pool. This is fair. Deleting from the middle of a list shifts later cards, so the cost is $O(n^2)$ time and $O(n)$ extra space.

**Optimal approach:** This is the Fisher-Yates shuffle. Keep the pool and the output inside the same list. Walk `last` from the end down to position 1. Pick `pick` uniformly from $0$ to `last` inclusive, and swap the two cards. The cards after `last` are already final, so the cards up to `last` are the pool. The pick may equal `last`, which lets a card stay where it is.

**Why it is optimal:**

*Fairness:* The loop makes $52 \times 51 \times \dots \times 2 = 52!$ equally likely choice sequences. Two different sequences give different orders, because the first step where they differ puts different cards into a position that never changes again. There are $52!$ orders, so each order comes from exactly one sequence and has probability $1/52!$.

*Cost:* A uniformly random order leaves one card in place on average. It therefore moves $n - 1$ cards on average, so any in-place method needs at least that many writes on average. That gives a lower bound linear in $n$. The algorithm matches it.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$, assuming each draw costs constant time. For 52 cards it makes 51 draws and at most 51 swaps.

**Test cases:**

1. The result holds the same 52 cards, each once.
2. Decks of 0 and 1 cards stay unchanged.
3. A scripted source walks every choice sequence on decks up to 6 cards. Each order must have probability exactly $1/n!$. This test is exact and has no chance of a random failure.
4. A seeded run of 20,000 shuffles counts where each card lands. A chi-square statistic compares the counts with $20000/52$. This is a smoke test. It cannot prove fairness.
5. A source that returns a negative or too large value raises `ValueError`.
6. The default source does not repeat when the `random` module is reseeded.

**Variants:**

- **Copy:** Copy the list, then shuffle the copy. It costs $O(n)$ time and space.
- **Deal $k$ cards:** Run only the first $k$ steps, from the front. A dictionary records the few positions that changed, so the input stays unchanged. The time and extra space are $O(k)$ on average.
- **Only random bits:** Take $w = \lceil \log_2 n \rceil$ bits as a number. Keep it if it is below $n$, and otherwise draw again. This is called rejection sampling. Each attempt succeeds with probability above $1/2$, so fewer than 2 attempts are needed on average. For $n = 52$ it uses $6 \times 64/52 \approx 7.4$ bits on average. The loop has no fixed upper limit, but it ends with probability 1.

**Follow-ups:**

1. **Costs:** $O(n)$ time and $O(1)$ extra space, as above.
2. **Testing a random result:** I inject the random source. Small decks then get an exact check over all choice sequences. The full deck gets invariant checks and a seeded statistical check. I would not assert one fixed output order, because another correct implementation may use the draws differently.
3. **Proof:** Use the counting argument above. By induction, it also says that each of the $i + 1$ remaining cards reaches position $i$ with equal chance.
4. **Swapping with any position:** It is biased. It makes $n^n$ equally likely sequences over $n!$ orders. For $n \ge 3$, $n - 1$ divides $n!$ but shares no factor with $n^n$. So $n!$ cannot divide $n^n$, and the orders cannot all have the same count. For 3 cards there are 27 sequences and 6 orders.
5. **A random byte for 0 to 51:** `byte % 52` is biased, because $256 = 4 \times 52 + 48$. The results 0 to 47 get 5 byte values each, and 48 to 51 get 4. I reject bytes of 208 or more and draw again, then take the remainder.
6. **Real money game:** I use the operating system's secure source, such as `secrets`. An ordinary seeded generator can be predicted from its seed or output. The seed also limits the orders. $52!$ is about $8.07 \times 10^{67}$, which needs about 226 bits, while a 64-bit seed reaches at most $2^{64}$ orders. I would also log and audit the game without logging values that reveal future cards.
7. **Random keys and sorting:** It is fair when the keys are independent, uniform and all different. Ties bias the result under a stable sort, so I would redraw all keys on a tie. It costs $O(n \log n)$ time and $O(n)$ space. A comparator that answers at random is not a safe version of this idea.

**Pitfalls:**

- Picking from the whole deck at every step is biased.
- Picking only below `last` forces every card to move. That variant (Sattolo's algorithm) makes only single cycles.
- `randint(a, b)` includes `b`, while `randrange(a, b)` does not.
- A negative index in Python reads from the end without an error, so I check the source's value.
- Taking a remainder of a raw random number can bias the result.

**How to say it in the interview:**

1. Confirm the goal: all $52!$ orders equally likely, in place, with a stated random source.
2. Give the pool idea and say why deleting from a list makes it quadratic.
3. Move the pool into the front of the same list and swap. State that the pick includes the current position.
4. Write the loop and trace it on three cards.
5. Prove fairness by counting choice sequences, then state $O(n)$ time and $O(1)$ space.
6. List the tests, and raise the secure source and remainder bias without waiting to be asked.
