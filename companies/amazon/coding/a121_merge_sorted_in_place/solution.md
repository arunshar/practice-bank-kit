# a121: solution

The source summary names two pointers as the expected technique, and it gives the first two follow-up themes. The rest of this page is my own work.

**Clarifying questions:**

- Does the first array have spare slots at its end, and how do I learn how many values are real? I assume yes, with a count.
- Are both arrays ascending, and should the output be ascending too?
- Are duplicates kept, and does the order of equal values matter?
- Can either array be empty?
- Should I trust that the inputs are sorted, or check them?

**Brute force:** Let $m$ be the number of real values in the first array and $n$ the length of the second. Copy the second array into the spare slots and sort everything. This takes $O((m+n)\log(m+n))$ time and ignores the order we already have. Python's `list.sort` can also allocate up to about half the list as working space, so it breaks the rule about extra arrays.

Inserting the second array's values one at a time uses no extra array. Each insert can shift up to $m+n$ values, so the total is $O(n(m+n))$.

**Optimal approach:** Merge from the back, with one pointer on the last unread value of each array.

A merge from the front has a problem. The first output slot holds a value of `first` that we have not read yet, so writing there would destroy it. The spare slots are at the back, so we fill the output from its last slot and place the largest remaining value each time.

1. Set `i = m - 1`, `j = n - 1` and `write = m + n - 1`.
2. While `j >= 0`, compare `first[i]` with `second[j]`. Put the larger one in `first[write]`, then move that pointer and `write` down by one. If `i` is below zero, take from `second`.
3. Stop when `second` is used up.

The key fact is that `write = i + j + 1` before every step. While `second` still has a value, $j \ge 0$, so `write` is greater than `i`. A write therefore lands on a spare slot or on a slot that we have already read.

When `second` is used up, `write` equals `i`. The unread values of `first` are already in their final slots, so no second loop is needed. If `first` runs out before that, the loop copies the rest of `second`.

This is the trace for `first = [1, 4, 7, _, _, _]` and `second = [2, 4, 9]`:

| Step | Compare | Write | `first` after the step |
|---|---|---|---|
| 1 | 7 and 9 | 9 to slot 5 | `[1, 4, 7, _, _, 9]` |
| 2 | 7 and 4 | 7 to slot 4 | `[1, 4, 7, _, 7, 9]` |
| 3 | 4 and 4 | second's 4 to slot 3 | `[1, 4, 7, 4, 7, 9]` |
| 4 | 4 and 2 | first's 4 to slot 2 | `[1, 4, 4, 4, 7, 9]` |
| 5 | 1 and 2 | 2 to slot 1 | `[1, 2, 4, 4, 7, 9]` |

**Why it is optimal:** Take an input with $n \ge 1$ where every value of `second` is smaller than every value of `first`, and all values are distinct. Each of the $m$ values of `first` must move $n$ slots to the right, and each of the $n$ values of `second` must be written. Any correct method makes at least $m+n$ writes on this input. The merge makes at most $m+n$ writes on any input, so its worst-case time is optimal up to a constant factor. Its extra space is constant, which also cannot be improved beyond a constant factor.

**Complexity:** The loop runs at most $m+n$ times and does constant work each time. The time is $O(m+n)$ and the extra space is $O(1)$.

**Variants:**

- **Any direction:** We still fill the output from the back, so each step needs the value that goes last in the output order. In `second`, that value is at the end when its direction matches the output and at the front when it does not. We choose the start index and the step to suit. In `first`, the unread values must sit at the front, away from the write position. If its direction does not match the output, we reverse its real values in place first, which takes $O(m)$ time. The comparison flips for a descending output. The total stays at $O(m+n)$ time and $O(1)$ space.
- **Unsorted inputs:** We copy `second` into the spare slots and run heapsort on the whole range. Heapsort takes $O((m+n)\log(m+n))$ time and $O(1)$ extra space, and it is not stable.
- **Order check:** One pass compares each neighboring pair, so it takes $O(\text{count})$ time.

**Follow-ups:**

1. **The direction changes:** If both inputs and the output are descending, only the comparison flips. If `second` alone runs the other way, I read it from the front. If `first` runs the other way, I reverse its real values first. If the directions are not given, I can find each one by scanning for the first neighboring pair that differs. An array whose values are all equal fits both directions.
2. **The inputs are unsorted:** The base merge still stops after at most $m+n$ steps and keeps every value, because its index argument does not use the order. The output can be wrong, though. For `[7, 1]` and `[5, 0]` it leaves `[5, 0, 7, 1]`. Each step assumes that the last unread value is the largest one in its array, and that is false here. I would ask which behavior the caller wants.
   - A linear check that raises an error does not change the $O(m+n)$ total.
   - Sorting in place first costs $O((m+n)\log(m+n))$. A general comparison sort of $N$ values needs $\Omega(N\log N)$ comparisons in the worst case, because its decision tree must have at least $N!$ leaves.
   - If the values are integers in a small range of size $K$, counting takes $O(m+n+K)$ time, but it needs $O(K)$ extra space.
   - If only `first` is unsorted, I sort its real values in place and then merge. If only `second` is unsorted, sorting it in place changes the caller's second array, so I ask first. If that is not allowed, I copy it into the spare slots and sort the whole range there.
3. **There is no spare room:** The smallest $m$ values must end up in `first` and the rest in `second`. I treat the two arrays as one long array and use the gap method, which works like a Shell sort with gaps that halve and round up until 1. For each gap it makes one pass from left to right, and it swaps two values that are one gap apart when they are out of order. One pass per gap is enough only because both arrays start sorted. It takes $O((m+n)\log(m+n))$ time and $O(1)$ space. I did not code this one, because it changes the interface.
4. **One array is far longer:** If $n$ is much smaller than $m$, I can binary search in `first` for the place of each value of `second`. This cuts the comparisons to $O(n\log m)$. The values of `first` still have to shift, so the worst-case number of writes stays at $m+n$. A block move such as `memmove` makes those shifts cheap in practice.

**Pitfalls:**

- A merge from the front overwrites unread values of `first`.
- The loop must continue while `second` has values, even after `first` runs out. The case `first_count = 0` tests this.
- In Python, `first[-1]` is a valid read of the last slot. Without the `i >= 0` test, the code compares against the wrong value and raises no error.
- `len(first)` includes the spare slots, so it is not the number of real values.
- A spare slot often holds 0, and 0 can also be a real value. Use the count and never look for zeros.
- `first = sorted(...)` only rebinds the local name, so the caller sees no change.
- Using `>=` in the comparison puts the tied value of `second` first, which breaks the tie rule.

**How to say it in the interview:**

1. "I will confirm that the first array has spare room at its end, that both arrays are ascending, and that duplicates stay."
2. "The simple answer copies and sorts in $O((m+n)\log(m+n))$ time, but it wastes the order we have."
3. "Merging from the front would overwrite values that I have not read. The free space is at the back, so I place the largest values first."
4. "The write index equals `i + j + 1`, so it stays ahead of `i` while the second array has values. That is why nothing is lost."
5. "I will trace one example with a tie, then an empty first array and an empty second array."
6. "This takes $O(m+n)$ time and $O(1)$ space. If the directions differ, I change where I read from. If the inputs are unsorted, I either reject them or sort in place first."
