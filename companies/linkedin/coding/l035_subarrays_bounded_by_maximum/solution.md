# l035: Solution

The source expects one pass with a stack of value and count pairs, and the code follows that plan. The proof, the variants and the other follow-up answers here are mine. The source says that this is not a published LeetCode problem. From general knowledge, LeetCode 3113 asks the same thing, so it is a good place to practice.

**Clarifying questions:**

- Does a single entry count? I assume yes.
- May the maximum also appear inside the block? I assume yes, so only a strictly larger entry spoils a block.
- Can the values be negative, and can the list be empty? I assume yes to both, and an empty list gives 0.
- Do I return only the count, or the blocks too? I assume the count. There can be about $n^2/2$ blocks, so listing them would change the cost.

**Brute force:** Fix a start $i$ and move the end $j$ to the right while tracking the running maximum. Add one when `arr[j] == arr[i]` and the maximum still equals `arr[i]`. The scan can stop at the first entry larger than `arr[i]`. This takes $O(n^2)$ time in the worst case, such as a list of equal values, and $O(1)$ extra space.

**Optimal approach:** A block from $i$ to $j$ is good exactly when `arr[i] == arr[j]` and no entry between them is strictly larger. So we count pairs of equal values that have nothing larger between them, plus one block for each single entry.

Read the list from left to right and treat each entry as the end of a block. We need the number of earlier starts that hold the same value and have not been passed by a larger entry. We call those starts open.

The key insight is that a new value $x$ closes every open start that is smaller than $x$, and it closes them for good. After those are removed, the open starts have values of at least $x$. If we keep open starts in a stack, their values never increase from bottom to top, so the starts equal to $x$ sit together at the top. We store one pair `[value, count]` for each distinct value, and the stored values then strictly decrease.

For each entry $x$ the steps are:

1. Pop every pair whose value is less than $x$.
2. If the top value equals $x$, add 1 to its count. Otherwise push `[x, 1]`.
3. Add the top count to the answer. It covers every good block that ends here, and it includes the single entry.

Here is a dry run on `[4, 2, 2, 4, 2]`:

| Entry | Stack after the step | Added | Total |
|---|---|---|---|
| 4 | (4,1) | 1 | 1 |
| 2 | (4,1) (2,1) | 1 | 2 |
| 2 | (4,1) (2,2) | 2 | 4 |
| 4 | (4,2) | 2 | 6 |
| 2 | (4,2) (2,1) | 1 | 7 |

The last 2 starts a new count, because the second 4 closed the earlier pair of 2s.

On the source example `[3, 1, 1, 3]` the added counts are 1, 1, 2 and 2, and the total is 6.

**The invariant to say before coding:** "After I process the entry at index $i$, the stack holds exactly the starts $s \le i$ for which no entry from $s$ to $i$ is larger than `arr[s]`. They are grouped by value, and the values strictly decrease from bottom to top."

**Proof of the invariant:** It holds for the empty stack. Suppose that it holds before the entry $x$ at index $i$.

1. A start with a value less than $x$ now has a larger entry after it, so it must leave. The values decrease toward the top, so these starts are exactly the pairs that step 1 pops.
2. A start with a value of at least $x$ still has nothing larger after it, so it must stay, and no pop touches it.
3. The new start $i$ belongs in the stack. After the pops, the stack is empty or its top value is at least $x$. So $i$ joins the top pair when the values are equal, and otherwise it opens a new pair with a smaller value. The order stays strictly decreasing.

**Why the count is right:** A block from $s$ to $i$ is good exactly when `arr[s]` equals $x$ and no entry between them is larger. By the invariant, the starts with this property are exactly the ones in the top pair. Each good block has one end, so adding the top count at every end counts each good block once.

**The next-larger version:** The source also describes the task in terms of the next strictly larger entry on the right. That leads to a second linear form, which I worked out myself. Let `greater[i]` be the index of the next strictly larger entry, or $n$ when there is none. Let `same[i]` be the index of the next entry with an equal value, which a hash map gives during a scan from the right. The number of good blocks that start at $i$ is `1 + count[same[i]]` when `same[i] < greater[i]`, and it is 1 otherwise. This needs a stack, a map and extra arrays, so I prefer the single stack with counts.

**Why it is optimal:** Any correct method must read all $n$ entries when $n \ge 2$. Take a strictly increasing list, whose answer is $n$. Suppose a method skips one entry. We could change that entry to equal a neighbor, and the answer would become $n + 1$. The method would see the same data in both cases, so it would be wrong in one of them. This gives a lower bound of $\Omega(n)$ time, and the stack method matches it. I do not claim that its $O(n)$ space is the smallest possible.

**Complexity:** Each entry causes at most one push, and each pair is popped at most once. The time is $O(n)$ in total, although one step may pop many pairs. The stack holds at most $n$ pairs, so the space is $O(n)$. A strictly decreasing list reaches that size.

**Variants:**

1. **Minimum length:** Keep the positions of the open starts in each group, in place of a bare count. For an end $j$, a start $i$ is valid when $i \le j - k + 1$, where $k$ is the minimum length. This bound only grows, so each group keeps a pointer to the number of valid starts, and the pointer never moves back. The time is still $O(n)$ and the space is $O(n)$.
2. **Longest block:** Keep only the earliest open start in each group, because it gives the longest block for each end. A strict comparison keeps the first block found. Among blocks of equal length, an earlier end also means an earlier start, so this gives the tie rule. The time and space are $O(n)$.
3. **Live feed:** The base method never looks ahead, so it already works on a feed. The class stores the stack and the total. One `add` can cost $O(n)$, but $n$ calls cost $O(n)$ together, so the amortized cost is $O(1)$. `total` costs $O(1)$.

**Follow-ups:**

1. **Defend it:** I stay calm and give the argument in a few sentences. The stack holds exactly the starts that no later entry has exceeded. A good block that ends here must start at one of them, and it must have the same value, so it starts in the top pair. Every start in the top pair gives a good block, so the count is exact. Then I offer a check: we pick any short list, I list the good blocks by hand, and we compare the two totals. If the interviewer has a list in mind, I trace that list first.
2. **Larger input:** With $n = 10^5$, checking every pair of ends can take about $n^2/2 = 5 \times 10^9$ steps on a list of equal values. The repeated work is the search for equal starts that are still usable. The stack keeps that information up to date, and each entry is pushed once and popped at most once.
3. **Same family:** The source names two relatives, the sum of all subarray minimums and the largest rectangle in a histogram. All three problems ask how far an entry can reach before a larger or smaller entry stops it. The sum of subarray minimums pops larger values, and it multiplies the distances to the nearest smaller entries on both sides. The largest rectangle also pops taller bars, and a popped bar has just met its right limit. Here the stack pops smaller values and stores a count of equal ones. In each case an entry that is popped can never matter again, which gives the linear time.
4. **Minimum in place of maximum:** Pop while the top value is larger than the new one, so the stored values strictly increase. Negating every entry and calling the same function also works, because negation swaps the maximum and the minimum.
5. **Overflow:** Yes, it can. A list of $n$ equal values has $n(n+1)/2$ good blocks. For $n = 10^5$ that is 5,000,050,000, which is above the signed 32-bit limit of 2,147,483,647. Use a 64-bit total in Java or C++. Python integers grow as needed.
6. **Strictly smaller interior:** Each end now pairs only with the nearest open start of the same value, because any earlier one would have an equal entry inside the block. So each entry adds 1 for itself, and 1 more when the top of the stack already holds the same value. The count per value is no longer needed. Blocks of two equal neighbors still count, because nothing lies between their ends.
7. **Many machines:** Each machine returns three things for its piece. The first is its own count. The second is its final stack, which lists the starts that nothing later in the piece exceeds. The third is the mirror list from a scan in the other direction, which holds the ends that nothing earlier in the piece exceeds. To join a left piece and a right piece, find the values that appear in both the left piece's stack and the right piece's mirror list, and add the product of their two counts. Both lists are sorted, so a two-pointer merge does this in linear time. The joined stack is the right stack plus the left pairs with values at least as large as the right piece's maximum, where equal values add their counts. The joined mirror list follows the same rule from the other side. The join is associative, so pieces can be combined in a tree as long as their order is kept. The weak case is a long decreasing list, because its stack is as large as the piece.
8. **Endless feed:** The stack holds one pair for each distinct open value. If the values come from a set of $d$ values, the stack never holds more than $d$ pairs. With no such limit, a decreasing feed makes it grow with the input. An exact counter cannot drop an open pair safely, because that value may return and form a new block. The total also keeps growing, so a fixed-width integer needs a plan for overflow.
9. **Testing:** I would compare the function with the brute force on short random lists drawn from very few values, because ties cause most mistakes. I would add equal, increasing and decreasing lists, where the answers are $n(n+1)/2$, $n$ and $n$.

**Pitfalls:**

- Popping on equal values loses the count of earlier starts, so `[5, 5, 5]` returns 3 in place of 6.
- Counting equal values with a hash map alone ignores the larger entry between them, so `[2, 3, 2]` returns 4 in place of 3.
- Pushing equal values as separate items and then walking over them for each end costs $O(n^2)$ on a list of equal values.
- There are two correct ways to count the single entries, and they must not be mixed. This code adds the top count after it includes the new entry, so single entries are already inside. The source adds the count before the new entry and adds $n$ at the end.
- In the minimum-length variant, an off-by-one in $j - k + 1$ shows up when $k$ equals the exact length of a block.

**How to say it in the interview:**

1. "I will confirm two rules first. A single entry counts, and equal values inside the block are fine."
2. "A block is good when its two ends are equal and nothing between them is strictly larger. Checking every start and end takes quadratic time."
3. "I will scan once and treat each entry as the end. I only need the number of earlier equal entries that no larger entry has passed."
4. "A larger entry closes all smaller starts for good. So I keep a stack of value and count pairs, and the values strictly decrease."
5. "For each entry I pop smaller values, raise or start the count, and add that count to the answer. Each entry is pushed and popped at most once, so the time is linear."
6. "Here is why this is exact. The stack holds precisely the starts that no later entry has exceeded, so the top pair holds precisely the starts of the good blocks that end here."
7. "I will dry run `[3, 1, 1, 3]` by hand and expect 6. Then I will check equal values, an increasing list, a decreasing list and the 64-bit total."
