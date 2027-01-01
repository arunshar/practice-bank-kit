# g032 Solution: Locker Allocation That Hands Out the Smallest Free Locker

**Clarifying questions:**

1. Does STORE always take the smallest free number, or does it reuse the most recently freed locker? The sample output fits both rules, so I confirm the rule before coding.
2. Can I trust the input guarantees, or should I report errors for a double STORE, an unknown PICKUP, or a full building?
3. How large can N get? If N can reach $10^9$, I cannot load every locker into a heap at the start.
4. Do lockers differ in size, or are they all the same?
5. Is the output one number per operation, including PICKUP operations?

**Brute force:** I keep an array of N slots and a map from user to locker. A STORE scans the array from locker 1 until it finds an empty slot, and a PICKUP clears the slot through the map. A STORE costs $O(N)$ in the worst case, so Q operations cost $O(NQ)$. With $N = Q = 2 \cdot 10^5$, that is $4 \cdot 10^{10}$ steps, which is too slow.

**Optimal approach:** The key insight is that STORE only ever needs the minimum of a changing set of free lockers, and a min-heap gives that minimum in $O(\log N)$ time. The simple version pushes all N lockers into a heap at the start. STORE pops the top, and PICKUP pushes the freed number back. A hash map from user to locker makes PICKUP find its locker in $O(1)$.

The code uses a lazy refinement. Lockers are handed out in order 1, 2, 3, and so on until something is freed, so I keep a counter `next_fresh` for the smallest never-used locker. A min-heap holds only lockers that were used and then freed. Every freed locker is smaller than `next_fresh`, because it was handed out before the counter moved past it. So STORE pops the heap when it is non-empty and otherwise takes `next_fresh`. Start-up is $O(1)$ instead of $O(N)$, and memory depends only on how many lockers have been touched.

The example runs like this with N = 3. Alice gets 1 and Bob gets 2 from the counter. Alice frees 1, so the heap holds {1}. Carol pops 1. Bob frees 2, so the heap holds {2}. Dave pops 2. The output is 1, 2, 1, 1, 2, 2, which matches the reference.

**Why it is optimal:** Every operation must at least read its input and write one number, so $\Omega(Q)$ is a floor. The heap adds a $\log$ factor. A comparison-based structure that supports insert and extract-min on arbitrary keys can sort, so it needs $\Omega(\log n)$ amortized per operation in the comparison model. The keys here are small integers, so that bound does not strictly apply. A van Emde Boas tree gives $O(\log \log N)$ per operation on integer keys, and a bitset with word-level find-first-set scans $N/64$ words in the worst case, but $O(Q \log N)$ is the expected answer and runs well under a second at these limits.

**Complexity:** Each STORE and PICKUP costs $O(\log F)$ time, where $F \le N$ is the number of freed lockers in the heap. Q operations cost $O(Q \log N)$ total. Space is $O(\min(N, Q))$ for the heap and the two hash maps, because only touched lockers are ever stored. The eager version that heapifies all N lockers costs $O(N)$ extra time and space at start-up.

**Variants:**

- **Base (smallest free number):** I use the heap plus counter described above. This is `LockerSystem` in `solution.py`.
- **Most recently freed first:** I replace the min-heap with a stack, which is a plain Python list. PICKUP pushes the locker, and STORE pops it. When the stack is empty, STORE takes `next_fresh`. Every operation becomes $O(1)$. This is `LifoLockerSystem`. On the reference example both rules print 1, 2, 1, 1, 2, 2, which is why the example alone cannot settle the conflict in the record. A case that separates them is to fill lockers 1, 2 and 3, free 1 and then 3, and STORE again. The base rule returns 1, and the LIFO rule returns 3.
- **Sized lockers:** I keep one min-heap per size class. A STORE of size s scans classes from s upward and pops the first non-empty heap. With K classes, STORE costs $O(K + \log N)$ and PICKUP costs $O(\log N)$. When K is large, I can keep a sorted set of non-empty classes and binary search for the first class at or above s, which makes STORE $O(\log K + \log N)$. This is `SizedLockerSystem`.

**Follow-ups:**

1. **Huge N:** The lazy counter already solves this. Untouched lockers are implicit, so N = $10^9$ costs no memory until lockers are used. The tests check this case.
2. **Invalid input:** The class raises `LockerError` for a double STORE, an unknown PICKUP, and a full building. In a real service I would return a typed error to the kiosk rather than crash, and I would log the event because a double STORE often signals a retry bug upstream.
3. **Who holds locker k:** I keep a second hash map from locker to user and update it in both STORE and PICKUP. The lookup is $O(1)$, and `holder(k)` implements it.
4. **Concurrency:** The simplest correct answer is one lock around each STORE and PICKUP, because each critical section is only $O(\log N)$ long. For a building with many kiosks, I would shard by locker bank, with one heap and one lock per bank, and route a STORE to a bank with free space. The smallest-free-number rule still holds if the banks cover consecutive number ranges and each STORE goes to the lowest-numbered bank with free space, but then most STORE calls compete for the same bank. Spreading the calls over all banks reduces that waiting but breaks the rule, so I would do it only if the interviewer agrees to relax the rule. Across machines I would put the state behind one service or a database row lock so two kiosks cannot pop the same locker.
5. **Expiry:** I store a deadline with each assignment and push (deadline, user) onto a second min-heap. Before each operation, or on a timer, I pop every entry whose deadline has passed and run PICKUP for that user. If a user picked up early, the entry is stale, so I skip it when the user's current assignment does not match. This is the standard lazy-deletion pattern.

**Pitfalls:**

- Pushing a freed locker into the heap twice creates a duplicate, and two users would then share one locker. The user map prevents a double PICKUP, so guard it.
- Forgetting to delete the user from the map lets a stale entry block that user's next STORE.
- With the lazy counter, the code must check the heap before the counter. Checking the counter first would hand out a larger number while a smaller freed one waits.
- In Python, `heapq` is a min-heap. A version that negates numbers for a max-heap habit will return the largest free locker.
- Reading the input with `input()` per line is slow at $2 \cdot 10^5$ lines. Read all of stdin at once and split it.
- The record lists two rules. Ask which one applies, because the sample cannot tell them apart.

**Notes on the source:** The reporter described a min-heap of free lockers, a hash map from user to locker, and a variable for the last assigned locker, with $O(\log N)$ per operation. The lazy counter `next_fresh` above plays the role of that last-assigned variable. The reporter passed this round. The sized-locker variant and the follow-ups are bank additions.

**How to say it in the interview:**

1. "I want to confirm the rule first. Is it the smallest free number or the most recently freed one? I will assume smallest free, because that is what the statement says."
2. "A scan over an array works but costs $O(N)$ per STORE, which is $4 \cdot 10^{10}$ steps at the limits, so I need something faster."
3. "STORE only needs the minimum of a set that grows and shrinks, so a min-heap fits. I will add a hash map from user to locker so PICKUP is $O(1)$ to find."
4. "To avoid building a heap of N items, I hand out lockers from a counter and put only freed lockers in the heap. Freed lockers are always below the counter, so the heap wins when it is non-empty."
5. "Each operation is $O(\log N)$ and space is $O(\min(N, Q))$. Now I will walk the sample: 1, 2, 1, 1, 2, 2."
6. "If you want the most recently freed rule instead, I swap the heap for a stack and every operation becomes $O(1)$."
