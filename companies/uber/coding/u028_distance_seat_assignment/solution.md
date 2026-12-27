# u028: Seat assignment that maximizes distance (no leaving), solution

**Clarifying questions:** The prompt is short, so settle these points before you code.

- Does the first person always take seat 0?
- Which seat wins on a tie? The reported interviewer accepted either one, and I use the smallest index.
- What should `assign()` return when the row is full? I return -1.
- How large are `n` and the number of calls?
- Can people ever leave? Here they cannot.

**Brute force:** For each empty seat, compute the distance to every occupied seat and keep the best one. With $k$ people seated, one call costs $O(nk)$. One pass from each side lowers this to $O(n)$ per call. Both are too slow for $n = 10^9$.

**Optimal approach:** Look at gaps between neighbors who are already seated, because only one seat per gap matters.

Take two neighbors at seats $a < b$ with only empty seats between them, and let $w = b - a$. The best seat between them is the middle one. Its distance is $\lfloor w/2 \rfloor$, and the smallest such seat is $a + \lfloor w/2 \rfloor$.

The first two calls are special. The first person takes seat 0. The second takes seat $n - 1$, because it is the unique farthest seat from 0. After that both ends are occupied, so every empty seat lies in an inner gap. This removes the end-gap cases from the rest of the code.

1. Keep a heap of gaps ordered by larger distance first and then by smaller seat.
2. On each call, pop the best gap $(a, b)$ and seat the person at its middle seat $s$.
3. Push $(a, s)$ and $(s, b)$ when they still contain an empty seat, which means a width of at least 2.

No entry in the heap ever goes stale, because a gap changes only when it is popped.

A short trace for $n = 10$ shows the order. The gap $(0, 9)$ gives seat 4 at distance 4. The gaps $(0, 4)$ and $(4, 9)$ both offer distance 2, so seat 2 comes before seat 6. The remaining seats all have distance 1 and fill from left to right.

**Why it is optimal:** The choice is correct for two reasons.

- A seat $s$ inside $(a, b)$ has distance $\min(s - a, b - s)$, because everyone else sits farther away than $a$ or $b$. The two terms add up to $w$, so the smaller one is at most $\lfloor w/2 \rfloor$. The middle seat reaches that value.
- Every empty seat is in exactly one gap, so the best gap contains a best seat. The smallest best seat in the row is also the smallest best seat of its own gap, so the heap key finds it.

For the running time, every call must return a value, so $m$ calls need $\Omega(m)$ time. The heap is within a $\log m$ factor of that bound. I do not claim that $\log m$ is a lower bound. Variant 3 shows that constant work is possible when any tied seat is allowed.

**Complexity:** Here $m$ is the number of calls so far.

| Class | Time per call | Space |
|---|---|---|
| `AssignSeat` | $O(\log m)$ | $O(m)$ |
| `AssignSeatSimple` | $O(m)$ | $O(m)$ |
| `AssignSeatAnyTie` | $O(1)$ expected amortized | $O(m)$ |
| `ExamRoom` | $O(\log m)$ amortized, $m$ counts both operations | $O(m)$ |

None of these depends on $n$.

**Variants:**

1. **Simple version:** Keep the occupied seats in a sorted list and scan neighboring pairs. Use a strict comparison so that the leftmost gap wins a tie, and check the right end last. This is the safest version to write first under time pressure. With $2 \cdot 10^5$ calls it needs about $2 \cdot 10^{10}$ steps, so it does not meet the large limits.
2. **Largest index on a tie:** Two details change. The seat inside a gap becomes $b - \lfloor w/2 \rfloor$, and the heap compares the negated seat.
3. **Any tied seat:** Group the gaps by width and take any gap of the largest width. All gaps come from halving one gap, so few widths exist at once. Suppose the widths are $L$ and $L + 1$. Halving them gives only $\lfloor L/2 \rfloor$ and $\lfloor L/2 \rfloor + 1$. For $L \ge 2$, the larger of these is at most $L$, so all current gaps can be split before any new one of a smaller width. At most four widths therefore exist at a time, and finding the largest takes constant work.
4. **People can leave:** This is LeetCode 855. Store the next and previous occupied seat for each person. A leave removes one seat and joins the two gaps beside it. The heap may still hold the old gaps. When a popped gap $(a, b)$ no longer matches `next[a] == b`, skip it. End gaps matter again, because seat 0 or seat $n - 1$ can become free. A gap from seat $a$ to the right wall has distance $n - 1 - a$, and a gap from the left wall to seat $b$ has distance $b$.

**Follow-ups:**

1. **Rules change:** The first-seat rule is one line. The tie rule lives only in the seat formula and in the heap key, so nothing else moves.
2. **Large row:** Memory depends on the number of people, because the heap stores gaps and never the seats. An array of `n` flags would need about 1 GB at one byte per seat.
3. **Better than $O(\log m)$:** Yes, when any tied seat is allowed. Variant 3 needs only a dictionary with at most four widths. The smallest-index rule needs an order among gaps of equal distance, and the heap provides it.
4. **Leaving:** Heap entries go stale, and the two ends can open again. Lazy deletion handles the first problem and the wall rules handle the second. The heap can grow with the total number of operations, so rebuild it from the live gaps when it is several times larger than the number of people. The code here leaves out that rebuild.
5. **Seats occupied at the start:** Sort the $k$ occupied seats, build every gap including the two end gaps, and turn the list into a heap in $O(k)$. The sort costs $O(k \log k)$. The `ExamRoom` gap rules already cover the ends.
6. **Many threads:** Put one lock around the whole `assign()` call, because the pop and the two pushes must be one step. Each call is short, so one lock is a good start. Across several servers, let one owner per row hand out seats, or commit each choice with a uniqueness rule on (row, seat) and retry on a conflict.

**Pitfalls:**

- An end gap does not follow the halving rule. In `ExamRoom` a free end seat has the full gap as its distance.
- A gap with an odd width has two middle seats at the same distance. For $n = 10$ these are 4 and 5.
- Order the heap by distance and not by width. Widths 5 and 4 both give distance 2, so ordering by width returns 6 before 2 for $n = 10$.
- Neighboring halves can differ by one. For $n = 10^9$ the fourth call returns 749999999, because the right half is one seat wider and offers a larger distance.
- A gap of width 1 has no empty seat, so never push it.
- `n = 1` must return 0 and then -1. It must not seat a second person at $n - 1 = 0$.
- Python's heap is a min-heap, so negate the distance.

**How to say it in the interview:**

1. "I will confirm three rules first: the first person takes seat 0, ties go to the smallest index, and a full row returns -1."
2. "Checking every seat works, but it costs at least $O(n)$ per call. Only the gaps between seated people matter."
3. "Inside a gap of width $w$ the best seat is the middle one, at distance $w // 2$. The second person takes the far end, so after that every gap is an inner gap."
4. "I keep a max-heap of gaps by distance and then by index. Each call pops one gap and pushes two, so it takes $O(\log m)$ time."
5. "I will trace $n = 10$: 0, 9, 4, 2, 6. Then I will test $n = 1$, $n = 2$ and a full row."
6. "If people can leave, I add neighbor links, join the two gaps on a leave, and skip stale heap entries."
