# g127 solution

Let $n$ be the number of active points, $K$ the group size and $d$ the distance.

**Clarifying questions:**

- Must every pair be within $d$, or must the points only be within $d$ of the new point? I would show the interviewer 1, 3 and then 2 with $d = 1$. The first rule gives no group, and the second rule gives one.
- Can the group lie on both sides of the new point? Yes, and this is the trap in the question.
- Does a distance of exactly $d$ count?
- If several groups qualify, which one do I output?
- Can two points have the same position?

**Brute force:** After each arrival, try every choice of $K$ active points and compare every pair. This takes $O\left(\binom{n}{K} K^2\right)$ time per arrival. The test file uses it as a check.

**Optimal approach:** Keep the active points sorted, and use three facts.

1. **The pair rule is an interval rule:** On a line, every pair is within $d$ exactly when the largest point minus the smallest is at most $d$.
2. **Consecutive points are enough:** If some group qualifies, take the $K$ consecutive points that start at its smallest member. They end no later than the group does, so they qualify as well.
3. **The new point $x$ is in every new group:** Every older qualifying group was removed when it became complete. So before $x$ arrived, no group of active points qualified.

An arrival then works like this.

1. Find the position of $x$ by binary search and insert it.
2. Look at each window of $K$ consecutive points that contains $x$. There are at most $K$ of them. The first starts $K - 1$ places before $x$, and the last starts at $x$.
3. Stop at the first window whose last point is at most $d$ after its first point. Remove its points and return them. If there is none, return `None`.

The windows are tried from left to right, so the group with the smallest first point wins. After the removal, no group qualifies, because every qualifying group had to contain $x$, and $x$ is gone.

Here is the trace for example 1, where $d = 1$.

| Arrival | Sorted points | Windows with the new point | Result |
|---|---|---|---|
| 1.0 | 1 | none has three points | `None` |
| 5.0 | 1, 5 | none has three points | `None` |
| 2.0 | 1, 2, 5 | 1 to 5 has spread 4 | `None` |
| 1.5 | 1, 1.5, 2, 5 | 1 to 2 has spread 1 | emit 1, 1.5, 2 |

The source describes the same idea through the range from $x - d$ to $x + d$. At most $2(K - 1)$ old points can lie there. Each half has length $d$, and $K$ points in one half would already have formed a group.

**Why it is optimal:** Take $K = 2$ and $d = 0$. A group appears exactly when two points are equal, so the stream decides whether $n$ numbers are all different. That problem needs $\Omega(n \log n)$ steps in the algebraic decision tree model, where a step compares simple functions of the inputs. So in this model an arrival cannot take $o(\log n)$ amortized time, and a balanced tree reaches this limit. Follow-up 3 uses rounding and hashing, which are outside the model. I do not claim that the $K$ part is the best possible.

**Complexity:**

| Version | Time for one arrival | Space |
|---|---|---|
| Balanced ordered structure | $O(\log n + K)$ for finding and testing, and $O(K \log n)$ for removing a group one point at a time | $O(n)$ |
| `ClosePointStream`, a sorted Python list | $O(\log n + K)$ for finding and testing, plus $O(n)$ for shifting items | $O(n)$ |
| `LargeClosePointStream` | $O(K \log K)$ expected | $O(n)$ |

A group of $K$ points is removed only after $K$ points have arrived. The removals in a balanced tree therefore add only $O(\log n)$ amortized time per arrival, and the total is $O(\log n + K)$ amortized. The source states $O(\log n + K)$ per insertion for a structure such as Java's `TreeSet`.

Python's standard library has no balanced tree, so the code uses a list with `bisect`. The shift is a fast memory move, and it is fine for about $10^5$ points. In two timing runs for this bank, 40,000 waiting points took at most 1 second in total, and 400,000 took 52 and 69 seconds. `LargeClosePointStream` took 2 and 4 seconds for the larger case. The laptop was running other jobs at the same time.

**Variants:**

1. **K points:** Nothing changes except the window length. This is why I would write the code with $K$ from the start. In words: find the new point's neighbors in the sorted order. Go through each run of $K$ neighbors that includes the new point, and compare its two ends. Remove only the points that are returned.
2. **Groups as an iterator:** `emitted_groups` is a generator around the class. It reads one point, yields a group if there is one, and then reads the next.

**Follow-ups:**

1. **Floats:** In floats, `0.8 - 0.7` is slightly more than `0.1`, so these two points do not qualify for $d = 0.1$.
   - **One test only:** Use the same expression, `last - first <= limit`, everywhere. If one place computes `x - d` and another computes `last - first`, they can round differently and disagree.
   - **Why the facts still hold:** A larger exact difference never rounds to a smaller float. If a window passes the test, every smaller window inside it passes too.
   - **Tolerance:** I add a tolerance only if the input has known noise, such as sensor error. I take its size from that noise. Another choice is to store positions as integers, for example in millimeters, and then the comparison is exact.
2. **Several groups:** The groups all contain $x$, so only one of them can be output. The leftmost group is simple and repeatable. Other rules are the tightest group or the group with the oldest points. All of them can use the same windows. No rule is best for every future stream, so the number of groups over time can depend on the choice. I would ask which one the caller wants.
3. **Millions of active points:** Cut the line into cells of width $d$ and keep a dictionary from a cell number to its points.
   - **Cost:** Two points in one cell are less than $d$ apart, so a cell holds at most $K - 1$ active points. Only the cells near $x$ matter, so the work does not depend on $n$.
   - **Which cells:** In exact arithmetic, one cell on each side is enough. A rounded difference can equal $d$ when the true difference is slightly larger, so the code looks at two cells on each side.
   - **Special case:** For $d = 0$ there is no cell width, so the position itself is the key.
   - **Memory:** If all points lie in a range of length $R$ and $d > 0$, at most $(K - 1)(\lfloor R/d \rfloor + 1)$ points can be active.
4. **Expiry:** Keep a queue of points in order of arrival. Before each arrival, remove the expired points from the queue and from the sorted structure. A point that was already emitted must be skipped, so give each point an id. Removing points cannot create a group, so fact 3 still holds.
5. **Points in a plane:** There is no sorted order that keeps a group together. The two wordings also differ now. Three points can be pairwise within $d$ and still not fit in a circle of diameter $d$. A grid with square cells of side $d$ still limits the search to the cells around $x$, and we then look for $K - 1$ neighbors that are also pairwise close. For a large $K$ this is a clique search, and trying all subsets is slow. A polynomial method is known for points in a plane, but it needs bipartite matching, so I would ask whether a simpler rule is acceptable.

**Pitfalls:**

- **Looking only to the right:** A search in `[x, x + d]` misses example 1, where 1.5 arrives between 1.0 and 2.0. The group can lie anywhere from $x - d$ to $x + d$.
- **Testing only against the new point:** In example 2 both points are close to 2.0 but not to each other.
- **A set that drops equal points:** Java's `TreeSet` keeps one copy of equal values. Store pairs of position and id, or a count for each position.
- **Strict comparison:** With `<`, a group with a spread of exactly $d$ is missed.
- **Removing by value:** Remove exactly $K$ entries. Removing every point equal to an emitted value loses points that should stay.
- **NaN:** A NaN compares as false with everything and breaks the sorted order, so reject it.

**How to say it in the interview:**

1. "Let me confirm the rule with an example. With $d = 1$ and the points 1 and 3, does 2 complete a group? If every pair must be within $d$, the answer is no."
2. "On a line, that rule means that the largest minus the smallest is at most $d$."
3. "I remove a group as soon as it exists, so the newest point is part of any new group."
4. "I keep the points sorted, insert the new one, and test the windows of $K$ consecutive points that contain it. There are at most $K$ of them."
5. "With a balanced tree that is $\log n + K$ amortized per point. Python has no such tree, so I use a sorted list and say that the insert shifts items."
6. "I will test a new point on the left, in the middle and on the right, a spread of exactly $d$, and equal points."
7. "If very many points stay active, I can use cells of width $d$, and then the cost does not depend on $n$."
