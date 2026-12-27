# b096 solution: Fewest operations to make two arrays similar

Only the title of this question was available, so this solution answers the standard form in question.md.

**Clarifying questions:**

1. What exactly is one operation? I assume it adds 2 at one index and subtracts 2 at a different index of `nums`.
2. Does "similar" ignore the order? I assume yes, so only the count of each value matters.
3. Is a solution promised? I assume yes, and I can add a check that costs $O(n)$.
4. How large are the lists and the values? The limits decide between sorting and counting, and they decide the integer type.
5. Must the values stay positive while the operations run? The solution below respects this rule without extra work.

**Brute force:** Run a breadth-first search over sorted copies of `nums`. Each state has up to $n(n-1)$ next states, one for each ordered pair of indices. After $d$ levels the search may hold up to $(n(n-1))^d$ states before duplicates are removed, so it only works for tiny inputs. The tests use it as the oracle.

**Optimal approach:** Split the values by parity, sort each part, and pair the lists in order.

The first key insight is that adding or subtracting 2 never changes the parity of a value. An odd value of `nums` can only end as an odd value of `target`, and the same holds for even values. The two parities are therefore separate matching problems.

The second key insight is that the smallest value should go to the smallest goal of the same parity, the second smallest to the second smallest goal, and so on. This pairing gives the smallest total distance, as shown below.

The third key insight is that each operation supplies one increase and one decrease of size 2. The two sums are equal, so the total increase equals the total decrease. It is enough to add up the positive differences and divide by 2.

One sort handles both parities when the sort key is `(x % 2, x)`. Here is the first example, with `nums = [3,10,7,4]` and `target = [8,5,6,5]`:

| parity | sorted nums | sorted target | differences |
|---|---|---|---|
| even | 4, 10 | 6, 8 | +2, -2 |
| odd | 3, 7 | 5, 5 | +2, -2 |

The positive differences add up to 4, so the answer is $4 / 2 = 2$.

**Why it is optimal:** The proof counts how many elements must cross each level.

1. Take a parity class and a level $t$ in that class. Let $D(t)$ be the number of elements of `nums` in the class with value at least $t$, minus the same number for `target`. The lists are similar exactly when each parity has equally many elements in both lists and every $D(t)$ is zero.
2. When one element moves by 2, it crosses exactly one level of its class. One operation moves two elements, so it lowers $S = \sum_t |D(t)|$ by at most 2. Every solution therefore needs at least $S/2$ operations.
3. Now use the sorted pairing. At a level $t$, the sorted order means that no pair crosses upward while another pair of the same class crosses downward. The number of pairs that cross $t$ is then exactly $|D(t)|$. A pair at distance $|a-b|$ crosses $|a-b|/2$ levels, so the pairs need $S$ single moves in total.
4. The sums are equal, so $S/2$ of these moves are increases and $S/2$ are decreases. Match each increase with a decrease. This gives a solution with exactly $S/2$ operations, which meets the lower bound.

**Complexity:** The time is $O(n \log n)$ for the two sorts, and the extra space is $O(n)$ for the sorted copies. The check for a solution adds $O(n)$ time.

**Variants:**

1. **Any step size:** Replace the parity by the remainder modulo `step`, and divide the total increase by `step`. The proof is the same with levels that are `step` apart. In C++ and Java the remainder of a negative number can be negative, so normalize it. Python already returns a value from 0 to `step - 1`.
2. **No promise that a solution exists:** Check three facts, which are equal lengths, equal sums, and equal counts of each remainder. An operation never changes any of them, so they are necessary. They are also sufficient, because the pairing above then builds a solution.
3. **Return the operations:** Sort the indices of `nums` instead of the values. Collect the indices that must go up and the indices that must go down, with the number of moves for each. Two pointers then match them. Each entry of the plan finishes at least one index, and the last entry finishes two, so a nonempty plan has at most $n - 1$ entries. The repeat count matters, because the total number of operations can be far larger than $n$.
4. **Small value range:** Build an array of counts for `nums` minus counts for `target`. Walk it upward and carry the surplus from $v$ to $v + 2$. The sum of the absolute surpluses is $S$, so the answer is half of it. This takes $O(n + R)$ time and $O(R)$ memory, where $R$ is the width of the value range. It is a poor choice when a few values are very far apart.
5. **Fixed positions:** Do not sort. Each difference `target[p] - nums[p]` must be divisible by the step, and the sums must match. The answer is the sum of the positive differences divided by the step, in $O(n)$ time. It is never smaller than the base answer, because a sequence that reaches `target` in place also makes the lists similar.
6. **One index per operation:** Each operation now moves one element across one level. The answer is the full $S$, which is the sum of all absolute differences divided by the step. The sums no longer have to match.

**Follow-ups:**

1. **Why does the parity matter?** Parity never changes under an operation, so a pair with different parities can never be finished. In `[1,4,6]` and `[2,3,6]`, a plain sort pairs 1 with 2 and 4 with 3. Those differences are +1 and -1, and the formula then gives $1 // 2 = 0$, which is wrong. The parity split gives the correct answer 1.
2. **Why is the sorted pairing right?** The level argument above is the full proof. A shorter exchange argument also works. If $a \le b$ are matched to $c > d$, swapping the two goals never raises $|a-c| + |b-d|$, so any crossed pairing can be uncrossed without loss.
3. **How do I test whether a solution exists?** I compare the lengths, the sums, and the number of odd values. For a general step I compare the counts of every remainder. This takes $O(n)$ time.
4. **Could the rule that the two indices differ cost an extra operation?** No. In the sorted pairing each element only goes up or only goes down. An increase and a decrease that are matched therefore belong to different elements.
5. **Could a value become zero or negative on the way?** Not in this plan. Each element moves in one direction from its start to its goal, so it stays between two positive numbers.
6. **Can I avoid the sort?** Yes, when the value range is small. The counting version takes $O(n + R)$ time. With values up to $10^6$ its array is modest, and it beats a comparison sort in theory for large $n$. In Python the built-in sort is often fast enough, so I would measure before I switch.
7. **What can go wrong with integer size?** With $10^5$ elements and values up to $10^6$, the total increase can reach about $5 \times 10^{10}$. This is larger than a signed 32-bit integer can hold, so the sum needs 64 bits in C++ or Java. Python integers do not overflow.

**Pitfalls:**

- Sorting the full lists without the parity split pairs values that can never match.
- Adding all absolute differences and dividing by 2 counts each operation twice. Divide that sum by 4, or add only the positive differences and divide by 2.
- Checking only that the sums match is not enough. `[1,3]` and `[2,2]` have equal sums and no solution.
- The increases and decreases do not have to balance inside each parity. In `[1,4]` and `[3,2]` an odd value goes up and an even value goes down.
- A plan with one entry per operation can hold billions of entries, so store repeat counts.

**How to say it in the interview:**

1. "Let me confirm the operation. I add 2 at one index and subtract 2 at another index, and the order of the final values does not matter."
2. "Adding or subtracting 2 keeps the parity, so odd values and even values are matched separately."
3. "Inside each parity I sort both lists and pair them in order. Uncrossing two crossed pairs never increases the total distance."
4. "Every operation gives one increase of 2 and one decrease of 2. The sums match, so I add the positive differences and divide by 2."
5. "I will trace `[1,4,6]` and `[2,3,6]`. The evens are 4, 6 against 2, 6, and the odd is 1 against 3. The positive difference is 2, so the answer is 1."
6. "The time is $O(n \log n)$. If the values are small, I can count them and drop the sort. If a solution is not promised, I check the length, the sum and the parity counts first."
