# s025: solution

**Clarifying questions:**

- Does a shared endpoint count as an overlap? The report says that it does, and its second example depends on it.
- Must the other members overlap each other, or only the core? The report asks only about one member who overlaps all the others.
- Does the core count in the team size? The report counts 1 for the core plus every other member, so one person is a team of size 1.
- Can a window have zero length? The limits allow a start that equals its end, so yes.
- How large are $n$ and the times? The report gives $1 \le n \le 2 \cdot 10^5$ and times from 1 to $10^9$. A pairwise check is too slow, and an array indexed by time is too large, so sorting fits.

**Brute force:** Try each employee as the core and test every other window for overlap. Each core scores one point for itself and one point for each other window that it meets, and the best score is the answer. This takes $O(n^2)$ time and $O(1)$ extra space. At $n = 200{,}000$ it needs $4 \cdot 10^{10}$ checks, which is too slow.

**Optimal approach:** Fix a core with window $[s, e]$. The rules do not restrict the other members, so the best team for this core takes everybody who overlaps it. The task is then to count the overlaps of each core quickly.

The key insight is to count the people who do not overlap the core. There are two kinds:

- Some people left before the core arrived, so their end is less than $s$.
- Some people arrived after the core left, so their start is greater than $e$.

Nobody is in both groups, because such a person would start after $e$, end before $s$, and so start after their own end. The team size for this core is therefore

$$\#\{j : s_j \le e\} - \#\{j : e_j < s\}.$$

Each count depends on one list only. Sort all starts and sort all ends, separately. One binary search in each sorted list gives the two counts. The core is included in the result, because $s \le e$ puts it in the first count and keeps it out of the second. The answer is the largest value over all cores.

In the first reported example, the sorted starts are 1, 1, 3, 4, 6 and the sorted ends are 2, 2, 5, 7, 8. The core $[3, 8]$ sees five starts that are at most 8 and two ends below 3, so its team has size $5 - 2 = 3$. No other core reaches 3.

**Why it is optimal:** The method is correct because every valid team has a core, and that team is contained in the full overlap set of that core. The largest overlap set is also a valid team.

The running time matches a lower bound for algorithms that only compare times. Take windows $[x_i, x_i]$. The answer is at least 2 exactly when two of the $x_i$ are equal. Suppose that all values are distinct, and that the algorithm never compares two values that are neighbors in sorted order. Those two values could be made equal without changing any other comparison result, so the algorithm would give a wrong answer on one of the two inputs. The algorithm must therefore compare every neighboring pair, and its results then fix the whole sorted order. There are $n!$ orders, so some input needs at least $\log_2(n!) = \Omega(n \log n)$ comparisons. Counting methods on small integers do more than compare, so this bound does not apply to them.

**Complexity:** Sorting and the $2n$ binary searches take $O(n \log n)$ time. The two sorted copies and the list of team sizes take $O(n)$ space.

**Variants:**

1. **Name the team:** Compute the size for each core, take the first index with the largest size, and scan all windows once to list the members. The time stays $O(n \log n)$, and the scan adds only $O(n)$.
2. **Minimum shared time:** Two windows share at least $k$ units when $\min(e_i, e_j) - \max(s_i, s_j) \ge k$. That one condition means four things: both windows have length at least $k$, $s_j \le e_i - k$, and $s_i \le e_j - k$. Remove the windows shorter than $k$ and move each remaining end back by $k$. The last two conditions are now the plain closed overlap test, so the base method applies. If no window remains, the answer is 1 because one person is still a team. For integer times, $k = 1$ gives the rule in which touching windows do not overlap.
3. **One common moment:** Visit the starts in sorted order and move a pointer past each end that is strictly smaller than the current start. The number of people present is the starts seen minus the ends passed. The highest count occurs at some start, because the count can only rise when somebody arrives. This takes $O(n \log n)$ time.

**Follow-ups:**

1. **Base answer against variant 3:** A group that shares one moment is a valid team with any member as the core, so the base answer is at least as large. The gap can be large. One long window and $n - 1$ short, separate windows inside it give $n$ for the base problem and 2 for variant 3. A solution that reports the peak number of people in the office is therefore wrong for the base problem.
2. **Small integer times:** Let the times lie in a range of size $T$. Count the starts and ends at each time and build prefix sums. Each core then needs two array lookups, so the total is $O(n + T)$ time and $O(T)$ space beyond the input. One day in minutes has $T = 1440$, or 1441 if midnight at the end of the day is a separate value.
3. **Every pair must overlap:** This is variant 3. Take the member with the latest start. Every other member overlaps that window and started no later, so each one is still present at that latest start. All members therefore share that moment. The converse is immediate.
4. **Employees arrive one at a time:** For one given core, keep the starts and the ends in two Fenwick trees over compressed times. An arrival and a query each cost $O(\log n)$ when all times are known in advance. A balanced tree with subtree sizes removes that condition. The largest team is harder, because one arrival raises the count of every core that it overlaps. If each core is a point $(s_i, e_i)$, the new window $[a, b]$ adds 1 to all points with $s_i \le b$ and $e_i \ge a$. When all windows are known in advance, a balanced k-d tree over these points with lazy additions and subtree maxima handles one arrival in $O(\sqrt{n})$ time. Points that have not arrived yet stay inactive while they still collect their additions. If only a few updates arrive, I would rerun the batch method.
5. **The list does not fit in memory:** Sort the starts and the ends into two files with an external sort. The cores also need to be read in start order for one count and in end order for the other. Tag each record with the employee id, merge to get the two counts, then join the counts on the id with one more external sort. The cost is a constant number of external sorts. If the times fall in a small range, the two count arrays fit in memory and two passes over the data are enough.

**Pitfalls:**

- The peak number of people present solves variant 3. It gives 2, 2 and 3 on the three reported examples, where the correct answers are 3, 3 and 4. A solution that asks every pair of members to overlap gives the same wrong numbers.
- The two searches need opposite sides. Starts equal to the core's end count as arrived, so that search uses `bisect_right`. Ends equal to the core's start have not left, so that search uses `bisect_left`. With both sides swapped, the second and third reported examples give 2 and 3, and the right answers are 3 and 4. With only the first search wrong, all three reported examples still pass. The touching example in `question.md` catches that mistake, because it gives 2 where 3 is right. With only the second search wrong, the second reported example gives 2.
- Sorting the windows as pairs and then looking only at neighbors misses a long window that started much earlier.
- The core is already in the count, so adding 1 at the end is wrong.
- In variant 2, a window shorter than $k$ must be removed first. Without that step, moving its end back puts the end before the start, and the subtraction is no longer valid.

**Practice next:** The report advises timed practice on other overlap counts. In this bank, s062 (meeting rooms) counts the same peak as variant 3, but a meeting that ends at 3 there frees its room for one that starts at 3. Its own variant 1 uses inclusive ends, as this problem does. Solve both and compare the one comparison that differs.

**How to say it in the interview:**

1. "I will first confirm the rules. Endpoints are inclusive, so touching shifts overlap, the core counts, and the other members do not need to overlap each other."
2. "Once I fix the core, the best team is everybody who overlaps the core. Checking all pairs is $O(n^2)$, and that is my baseline."
3. "It is easier to count who does not overlap. Those people either left before the core arrived or arrived after the core left, and nobody can be in both groups."
4. "Each group depends on one sorted list. I sort starts and ends separately and do two binary searches per core, for $O(n \log n)$ time and $O(n)$ space."
5. "I will trace the first example. The core $[3, 8]$ gives $5 - 2 = 3$, while at most 2 people are present at any one moment. So this is a different problem from peak attendance."
6. "I will then test touching windows, zero-length windows, duplicates and a single employee. If the times are small integers, prefix counts bring the time down to $O(n + T)$."
