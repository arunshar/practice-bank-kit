# b034: Fewest stickers that spell a target word, solution

**Clarifying questions:**

1. Can letters from one sticker fill the target in any order? The interviewer confirmed that they can.
2. Can I use each type as often as I like? The question says yes, and variant 1 covers a limited supply.
3. Which characters can appear, and does case matter? I assume any character and an exact match.
4. How long is the target? The low teens is short enough for an exact exponential method.
5. What should I return for an empty target? I return 0.

**Brute force:** Try every multiset of 1 sticker, then of 2 stickers, and so on, and stop at the first one that covers the target. A target of length $n$ that can be built never needs more than $n$ stickers, because every sticker in a smallest set must supply at least one letter that the others do not. With $m$ types there are $\binom{m+n}{n}$ multisets of size at most $n$. For $m = 50$ and $n = 15$ that is more than $10^{14}$. The tests use this method on small inputs as the reference answer.

**Optimal approach:** Describe the situation only by how many of each target letter are still missing. This state is enough, because the order of the letters and the stickers used so far do not affect what is needed next.

Search the states in layers. Layer 0 holds the full target, and layer $k$ holds every new state that $k$ stickers can reach. The first layer that reaches "nothing missing" gives the answer.

The key insight is a pruning rule. Look at the first missing letter in a fixed order. Some sticker in the final set must supply it, and the order of stickers does not matter. We can therefore place that sticker now, and we only try the types that hold this letter. Without this rule, the search visits the same set of stickers in many different orders.

Four small steps make the search faster:

- Count the letters of each sticker once, and drop letters that the target does not have.
- Cut each count down to what the target needs. Types that now look the same become one type.
- Put the letters that the fewest types hold first, so the first missing letter leaves few choices.
- Return `-1` at the start when some target letter is on no sticker. In every other case the target can be built.

Here is a trace with stickers `let`, `tree`, `tile` and the target `letter`. The letter order is `r, l, e, t`, because only `tree` holds `r`. After the counts are cut, `let` and `tile` both become `(0,1,1,1)`, so they merge.

| Layer | Missing `(r, l, e, t)` | First missing | Types tried | Next state |
|---|---|---|---|---|
| 0 | `(1,1,2,2)` | `r` | `tree` | `(0,1,0,1)` |
| 1 | `(0,1,0,1)` | `l` | `let` | `(0,0,0,0)` |

The second sticker finishes the target, so the answer is 2.

**Another exact method:** The source also describes a table over bitmasks, and `fewest_stickers_alt` implements it. Bit $i$ says that target position $i$ is filled. For each reachable mask, try each type, fill the open positions from left to right, and update the new mask. A useful sticker only adds bits, so scanning masks in increasing order is safe. This version is easy to write, but it treats two equal letters as different positions. For `letter` it has $2^6 = 64$ masks, while the count version has $2 \cdot 2 \cdot 3 \cdot 3 = 36$ possible states.

**Why it is optimal:**

- **The answer is correct:** Take any state with something missing, and any smallest set of stickers that finishes it. One sticker in that set holds the first missing letter, because otherwise the letter would stay missing. Place that sticker first. The rest of the set finishes the new state, and it has one sticker fewer. By induction on the set size, the pruned search still contains a path of the smallest length. Layered search finds a shortest path, and every path is a real choice of stickers, so the result is exactly the minimum.
- **The running time is exponential for a good reason:** The problem contains set cover, which is NP-hard. Give each element of the set cover instance its own character. Each set becomes a sticker with its characters, and the target lists every element once. Then $k$ stickers build the target exactly when $k$ sets cover all elements. A polynomial-time algorithm for any letter set would therefore prove P = NP. This does not show that my running time is the best among exponential methods, and I do not claim that.

**Complexity:** Let $n$ be the target length, $m$ the number of types, $d$ the number of distinct target letters and $L$ the longest sticker. Let $c_i$ be the count of target letter $i$. The number of states is at most $S = \prod_i (c_i + 1)$. Since $c + 1 \le 2^c$, we have $S \le 2^n$. The two are equal when all target letters differ.

| Function | Time | Extra space |
|---|---|---|
| `fewest_stickers`, `sticker_plan` | $O(S m d)$ | $O(S d + m d)$ |
| `fewest_stickers_alt` | $O(2^n m (n + L))$ | $O(2^n + m L)$ |
| `fewest_stickers_limited` | $O(K S d)$, where $K \le m n$ is the number of useful copies | $O(S d + m d)$ |
| `cheapest_stickers` | $O(S m d \log(S m))$, because the heap compares two states when prices tie | $O(S m d)$ for up to $S m$ heap entries |
| `useful_stickers` | $O(m^2 d)$ | $O(m d)$ |

Counting the letters adds $O(m (L + d))$ to each count version, plus a small sort of the target letters. In local runs I used 15 distinct target letters and 50 random types of four letters. The layered search took less than 0.01 seconds, and the bitmask table took roughly half a second.

The source reports the bound $O(2^n m n)$ for the bitmask table, and the candidate gave the same bound. The extra $L$ in my table is there because this code copies the letter counts of the sticker each time. The candidate had time to run only one small case, so leave a few minutes for tests.

Every function is iterative, so Python's recursion limit does not matter. A memoized recursive version goes one level deeper per sticker. It can fail near Python's default limit of 1000 for a target such as 1,000 copies of `a` and the single sticker `a`. For a target in the low teens it is safe, and it is a good choice on a whiteboard.

**Variants:**

1. **Limited copies:** The missing letters alone no longer describe the situation, because we also need to know which copies are gone. Process the types one at a time, as in a knapsack. A dictionary maps each missing state to the fewest stickers used so far. For each copy, take a snapshot of the dictionary and try to add that copy to every state. The snapshot stops one pass from using the same copy twice. More than $\max_i \lceil c_i / h_i \rceil$ copies of a type never help, where $h_i > 0$ is its count of letter $i$, so a huge supply is safe. I do not use the first-missing-letter rule here, because the types come in a fixed order.
2. **Prices:** Layers count stickers, so they no longer match the price. Use Dijkstra's algorithm on the same states, with the sticker price as the edge cost. The pruning rule still holds, because reordering a set does not change its total price. Types with the same useful letters merge into the cheapest one. Prices must not be negative, because Dijkstra's algorithm needs that. A negative price with an unlimited supply would also have no lowest total.

**Follow-ups:**

1. **Return the stickers:** Store, for each new state, the state it came from and the sticker position that was used. When "nothing missing" appears, walk back to the start and collect the positions. This adds one dictionary entry per state and does not change the time bound.
2. **Types to throw away:** Compare the cut counts. If type $A$ holds at least as many of every target letter as type $B$, then replacing $B$ by $A$ in any solution keeps it valid with the same size. So $B$ is not needed. Equal types need a rule such as "keep the first", because otherwise they would remove each other. This rule is not safe for the variants. A dominated type can be cheaper, or its copies can still be needed when the supply is limited.
3. **Why greedy fails:** Take the stickers `abde`, `abc`, `def` and the target `abcdef`. The greedy choice takes `abde` first, because it covers four letters. Then `c` and `f` are missing, and no single sticker has both, so greedy uses three stickers. The best answer is `abc` and `def`, which is two. Greedy still gives a valid upper bound for an exact search.
4. **Many targets:** The smallest number of stickers for a set of missing letters does not depend on the word that led to it. So I would use a memo from the sorted missing letters to the answer, and share it across all targets. The layered search measures distance from one starting word, so its table cannot be shared in this way. I would also count the letters of each sticker once, and look up the stickers that hold a letter through an index.
5. **Polynomial time and longer targets:** For an unlimited letter set the problem is NP-hard, as shown above. For a fixed letter set of size $k$, the number of states is at most $(n/k + 1)^k$ by the inequality of arithmetic and geometric means. That is polynomial in $n$, but it is no real help for $k = 26$. For 30 letters I would first count the states, since repeated letters shrink them a lot. Then I would remove dominated types and run A* or iterative deepening. A safe lower bound is the number of missing letters divided by the most useful letters on one sticker, rounded up. The same bound for each single letter is also safe, so I would use the largest of them. If an exact answer is still too slow, I would ask whether an approximate greedy answer is acceptable.

**Pitfalls:**

- Trying every sticker in every state without a memo or the first-missing-letter rule grows too fast for a 45-minute round. The source says that a clear reason for the pruning is what the interviewer looks for.
- Forgetting repeated letters is a common slip. A set of letters is not enough, because `aaab` needs three `a` letters.
- Letting a count go below zero creates states that never match "nothing missing". Clip at zero.
- Some codes hang or recurse forever when a sticker changes nothing. The first-missing-letter rule prevents this, because each sticker tried removes at least one letter.
- A memo keyed on unsorted remaining letters splits one state into several. Sort the letters or use a tuple of counts.
- Subtracting `ord('a')` breaks on other characters. In a Python list of 26 counts, the letters `G` to `Z` give negative indexes that read from the end without an error, while `A` to `F` raise `IndexError`.
- Returning infinity or `None` in place of `-1` is an easy slip at the end.

**How to say it in the interview:**

1. "I want to confirm that letters can be used in any order, that each sticker type is unlimited, and that the target has around a dozen letters."
2. "Taking the sticker that covers the most letters can fail. With `abde`, `abc`, `def` and the target `abcdef`, it uses three stickers and the best is two. So I need an exact search."
3. "The only thing that matters is how many of each letter are still missing. That gives at most 2 to the n states, and fewer when letters repeat."
4. "Some sticker must supply the first missing letter, and order does not matter. So in each state I only try the stickers that hold that letter. This removes the repeated orders without losing the best answer."
5. "I search in layers, so the first time nothing is missing, the layer number is the answer. If a target letter is on no sticker, I return minus one at the start."
6. "The cost is at most 2 to the n, times the number of types, times the number of distinct letters." Then write the code, and trace one normal case, one with a repeated letter, and one that cannot be built.
