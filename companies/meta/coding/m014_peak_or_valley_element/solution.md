# m014 solution: Find any peak, or any local minimum, in an array

**Clarifying questions:**

- Do the first and last positions count? I assume yes, with missing neighbors at negative infinity for a peak and positive infinity for a local minimum.
- Are the comparisons strict, and can adjacent values be equal? I assume strict comparisons and no adjacent ties. Ties change the answer, as the variants show.
- May I return any valid index? I assume yes. Asking for the first one would be a harder question.
- Is an empty list possible? I raise `ValueError` for it.

**Brute force:** Walk from the left and return the first index whose right neighbor is smaller. If there is none, return the last index. One comparison per step is enough, because reaching index $i$ means that the values have been rising so far. This takes $O(n)$ time and $O(1)$ memory.

**Optimal approach:** I use binary search on the slope between two adjacent values. The list does not need to be sorted.

1. Keep a range `[lo, hi]` that starts as the whole list.
2. Let `mid = (lo + hi) // 2` and compare `nums[mid]` with `nums[mid + 1]`.
3. If the values rise, set `lo = mid + 1`. If they fall, set `hi = mid`, because `mid` itself may be the peak.
4. Stop when `lo == hi` and return that index.

The key insight is that a rise guarantees a peak on its right. Follow the values to the right from `mid + 1`. Either they fall at some point, and the position before the first fall is a peak, or they rise to the end, and the last position is a peak. A fall guarantees a peak on the left side for the same reason.

The invariant is that the value just left of `lo` is smaller than `nums[lo]`, and the value just right of `hi` is smaller than `nums[hi]`. It holds at the start because both outside values are negative infinity. Step 3 moves one end only after a comparison that proves the invariant for the new end. When `lo == hi`, the two halves of the invariant say that this index is a peak.

**Why it is optimal:** Consider lists that rise up to position $p$ and then fall. Each such list has exactly one peak, and $p$ can be any of the $n$ positions. An algorithm that learns about values only through two-way comparisons must therefore have at least $n$ different outcomes. With $c$ comparisons it has at most $2^c$ outcomes, so $c \ge \lceil \log_2 n \rceil$ in the worst case. The code reaches this bound exactly. Each round uses one comparison and leaves at most $\lceil s/2 \rceil$ of $s$ positions.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `find_peak`, `find_local_minimum` | $O(\log n)$ | $O(1)$ |
| `find_local_minimum_fewest_branches` | $O(\log n)$ | $O(1)$ |
| `find_strict_local_minimum` | $O(n)$ | $O(1)$ |
| `find_peak_grid` | $O(R \log C)$ | $O(1)$ |
| `solve_local_minimum` | $O(n)$, because it must parse the text | $O(n)$ |

**Variants:**

- **Local minimum:** Flip the comparison. If `nums[mid] > nums[mid + 1]`, the values fall to the right, so a local minimum lies in `[mid + 1, hi]`. Otherwise one lies in `[lo, mid]`. On the source example `9 7 3 5 8`, the first round compares 3 with 5 and sets `hi = 2`. The second round compares 7 with 3 and sets `lo = 2`, so the answer is 2.
- **2D peak:** Binary search over the columns. Find the row `r` of the largest value in column `mid`, and compare that cell with its right neighbor.
  - If the right neighbor is larger, the maximum of column `mid + 1` is larger than every value in column `mid`, so move right.
  - Otherwise keep column `mid` and move left.
  - At the end, the column maximum is larger than its left and right neighbors by the invariant. It is larger than the cells above and below because it is the column maximum and neighbors never tie.
  - The code always searches the columns. When there are more rows than columns, you could search over the rows instead, and the cost would then be $O(C \log R)$.
- **Adjacent values may be equal:** A strict local minimum may not exist, and `[5, 5, 5]` has none. Binary search does not work here, because a flat step says nothing about either side. `find_strict_local_minimum` scans once and remembers whether the last step went down. This linear cost cannot be avoided for $n \ge 2$. Take a list of equal values, where the right answer is `None`. If the algorithm skips one position, that position could hold a smaller value and be a strict local minimum.

**Follow-ups:**

1. **Use as few conditional checks as possible:**
   - The direct version tests both neighbors of `mid` and has special cases at both ends. The invariant removes all of that. One comparison with the right neighbor is enough, and `mid + 1` is a valid index because `mid < hi`.
   - A pointer to the previous element gives the same saving in a linear scan. Return the previous index the first time that the current value is larger than the previous one. That scan is simple, but it takes $O(n)$ time.
   - `find_local_minimum_fewest_branches` also removes the `if` inside the loop. It turns the comparison into 0 or 1 and multiplies it by the step. The loop test is the only branch in the loop, and the number of rounds depends only on $n$. In C++ this form can avoid branch mispredictions, but the compiler decides the final machine code. In Python it has no clear speed benefit, so I would write the plain version first.
   - The window in that version can be one position too wide on the right. This is safe, because the comparison at the true right end was already made. Making it again gives the same result, so the search never crosses that end.
2. **State the invariant and dry-run it:** The invariant is given above. The loop ends because `lo <= mid < hi`, so both `lo = mid + 1` and `hi = mid` make the range smaller. For `[2, 1]` and a local minimum, `mid = 0` and $2 > 1$, so `lo` becomes 1 and the answer is 1. For `[1, 2]`, `hi` becomes 0 and the answer is 0. The source example above covers a minimum in the middle. The agreed rule excludes equal neighbors, so the search needs no equality case.
3. **Endpoints do not count:** An answer may not exist, and `[1, 2, 3]` has no interior local minimum. In the worst case this needs $\Omega(n)$ reads. In a long increasing list the right answer is "none". If the algorithm skips an interior position, that position could hold a value below both neighbors. When the list falls at its first step and rises at its last step, the same binary search works on the interior.
4. **Faster 2D search:** Yes, for grids that are close to square. Take the largest cell on the window border, the middle row and the middle column. If it has a larger neighbor, that neighbor lies inside one quadrant, so continue there and carry the best cell seen so far. The work is about $R + C$ in the first round and roughly halves each time, so the total is $O(R + C)$. I did not code it, because the bookkeeping is longer and the column search is the expected onsite answer.

**Pitfalls:**

- Writing `while lo <= hi` with `hi = mid` can loop forever when `lo == hi`. It can also read `nums[mid + 1]` past the end.
- Setting `hi = mid - 1` after a fall can throw away the only peak.
- Comparing with `nums[mid - 1]` in Python reads the last element when `mid` is 0. No error appears, and the answer can be wrong.
- Checking for adjacent ties inside the function costs $O(n)$ and removes the benefit of the search. State the promise instead.
- In the 2D version, comparing an arbitrary cell of the middle column is wrong. The move is justified only for the column maximum.
- A column maximum can appear in several rows. Pick the row by the same rule in the loop and in the final step, because the comparison with the right neighbor was made for that row only.
- Sorting destroys the neighbor relation, so it does not help.

**How to say it in the interview:**

1. "I will confirm three rules first. The ends count, comparisons are strict, and adjacent values never tie."
2. "A linear scan solves this in $O(n)$. I can do better, because one comparison of two neighbors tells me a side that must hold a peak."
3. "If the values rise from `mid` to `mid + 1`, then walking right must reach a fall or the end of the list, and either one gives a peak."
4. "My invariant is that the values just outside the range are smaller than the ends of the range. When one position is left, it is a peak."
5. "I will write the loop with `lo < hi`, so `mid + 1` is always valid. Then I will dry-run one value, two rising values and two falling values."
6. "This takes $O(\log n)$ time and $O(1)$ memory. For a local minimum I flip the comparison, and for a grid I search the columns by their maximum."
