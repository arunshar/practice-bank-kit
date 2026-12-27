# b004: Merge overlapping intervals, solution

**Clarifying questions:**

1. Are the endpoints closed, so that `[1,4]` and `[4,5]` merge? The source says yes.
2. Is the input sorted, and can it be empty? One reported screen promised sorted, non-empty input, but the usual form promises neither.
3. Can one interval lie fully inside another? Assume yes.
4. May I change the input, and which output order do you want? I leave the input alone and return the result sorted by start.
5. What should I do with an interval whose start is after its end? I raise `ValueError`.

**Brute force:** Look for any two intervals that share a point, replace them with their union, and start again until no such pair is left. One search costs $O(n^2)$ time, and at most $n-1$ merges can happen. The total is $O(n^3)$ time and $O(n)$ space. The tests use this method as one of their two reference answers.

**Optimal approach:** Sort the intervals by start, then read them once from left to right. Keep a list of merged intervals and compare each new interval only with the last one in that list.

- If `start <= last_end`, the two share a point. Set the last end to `max(last_end, end)`.
- Otherwise there is a gap, so append the new interval.

The key insight is that sorting makes one comparison enough. After sorting, every later interval starts at or after the current start. Suppose the current start is greater than the last merged end. Then no later interval can reach back across that gap, so the last merged interval is final. All earlier merged intervals end even further to the left, so they are final too.

Here is a trace on `[[1,10],[2,3],[9,12]]`:

| Interval read | Test | Merged list after the step |
|---|---|---|
| `[1,10]` | the list is empty | `[[1,10]]` |
| `[2,3]` | 2 <= 10 | `[[1,10]]`, because max(10, 3) is 10 |
| `[9,12]` | 9 <= 10 | `[[1,12]]` |

**Why it is optimal:** The lower bound depends on what the output order must be, and both cases give the same bound.

- **Sorted output:** Give the algorithm $n$ different single points $[x_i, x_i]$. Nothing merges, so the output lists the $x_i$ in sorted order. The algorithm has therefore sorted $n$ numbers, and a comparison sort needs at least $\log_2(n!) = \Omega(n \log n)$ comparisons in the worst case.
- **Any output order:** On the same kind of input, the output has fewer than $n$ intervals exactly when two of the $x_i$ are equal. This decides element uniqueness, which has a known $\Omega(n \log n)$ lower bound in the algebraic decision tree model.

These bounds hold for those models. Integers from a small range can be sorted faster with a counting or radix sort, and then the scan is the only other cost.

**Complexity:** Let $n$ be the number of intervals.

| Function | Time | Extra space without the output | Output |
|---|---|---|---|
| `merge_ranges` | $O(n \log n)$ | $O(n)$ for the sorted copy | up to $n$ intervals |
| `merge_sorted_ranges` | $O(n)$ | $O(1)$ | up to $n$ intervals |
| `merge_sorted_ranges_in_place` | $O(n)$ | $O(1)$ | reuses the input list |

**Variants:**

1. **Sorted, non-empty input:** Skip the sort and run only the scan, which takes $O(n)$ time. This is optimal, because any interval that the code skips could have a larger end that changes the answer. The code also checks the promised order in the same $O(n)$ time and raises `ValueError` when it is broken. An empty list needs no special case, because the scan tests `if merged` before it reads the last item.
2. **Merge in place:** Keep a `write` index for the last merged interval and a `read` index for the next input. The `write` index never passes `read`, so no unread interval is overwritten. Delete the tail after the loop. If the input is not sorted, call `intervals.sort()` first, but say that Python's sort can use $O(n)$ extra memory. A heap sort would keep the extra space at $O(1)$.

**Follow-ups:**

1. **Database update inside a transaction:** The source gives no detail, so I practice with my own prompt, which moves money between two accounts. Both updates must succeed or neither may take effect. The answer has four parts:
   - Open a transaction, make every change, then commit. Roll back on any error.
   - Avoid a lost update, which happens when two clients read the same old value and both write. Put the check inside the update (`SET balance = balance - ? WHERE id = ? AND balance >= ?`) and test the affected row count. The other common choice is `SELECT ... FOR UPDATE`, which locks the row before the read.
   - Lock rows in one fixed order, such as by id, to avoid a deadlock between two opposite transfers. Retry the whole transaction when the database reports a deadlock or a serialization failure.
   - Keep the transaction short, with no network calls inside it. Store a unique request id in the same transaction, so that a client retry does not apply the change twice.

   This version runs on SQLite, which locks the whole database for a writer, so it needs no row order:

   ```python
   import sqlite3

   def transfer(db: sqlite3.Connection, source: int, target: int, amount: int) -> None:
       """Move `amount` between two accounts. Open `db` with isolation_level=None."""
       if amount <= 0 or source == target:
           raise ValueError("need a positive amount and two different accounts")
       db.execute("BEGIN IMMEDIATE")  # take the write lock before the first change
       try:
           taken = db.execute(
               "UPDATE account SET balance = balance - ? WHERE id = ? AND balance >= ?",
               (amount, source, amount)).rowcount
           added = db.execute(
               "UPDATE account SET balance = balance + ? WHERE id = ?",
               (amount, target)).rowcount
           if taken != 1 or added != 1:
               raise ValueError("unknown account or not enough money")
           db.execute("COMMIT")
       except BaseException:
           if db.in_transaction:  # SQLite rolls back by itself after some errors
               db.execute("ROLLBACK")
           raise
   ```

2. **Space cost:** The output can hold $n$ intervals, so the total space is $O(n)$ in the worst case. By the usual convention the output does not count as extra space. The sorted copy still counts, so `merge_ranges` uses $O(n)$ extra space in Python. State which convention you use.
3. **Intervals that arrive one at a time:** Keep the merged intervals sorted by start. Use binary search to find the first stored interval whose end is at least the new start. Absorb intervals from there while their start is at most the new end. In a Python list, one insertion costs $O(\log n)$ for the search plus $O(n)$ for shifting items. In a balanced search tree, the insertion costs $O(\log n)$ amortized, because each stored interval is absorbed at most once.
4. **Input larger than memory:** On one machine, use an external merge sort by start and then scan the sorted stream. The scan needs only the current interval in memory. On many machines, split the number line into ranges, sort and merge inside each range, and cut any interval that crosses a range border. A last pass joins neighboring results that meet at a border. Choose the borders from a sample of the starts, so that no machine gets most of the data.
5. **Half-open intervals:** With $[start, end)$, the intervals `[1,4)` and `[4,5)` share no point, but their union has no gap. Ask which result is wanted. Keep `<=` to return the fewest intervals, or use `<` to merge only intervals that share a point. A zero-length interval `[3,3)` is empty, so drop it first.

**Pitfalls:**

- Setting the last end to `end` without `max` breaks nested intervals. For `[[1,10],[2,3]]` it would return `[[1,3]]`.
- Using `<` in the overlap test leaves `[1,4]` and `[4,5]` apart.
- Comparing the new interval with the previous input interval gives wrong answers. In `[[1,10],[2,3],[9,12]]`, the interval `[9,12]` must be compared with the merged end 10, and not with 3.
- Appending the input's own inner list and then changing its end also changes the caller's data.
- Sorting by end does not work with this scan, because a later interval can then start before an earlier one.
- Reading `merged[-1]` before testing for an empty list fails on the first interval.

Both source examples are correct under the closed-endpoint rule, and the code reproduces them.

**How to say it in the interview:**

1. "I will treat endpoints as closed, so touching intervals merge. Is the input sorted, and can it be empty?"
2. "Two intervals overlap when the later start is at most the earlier end. Comparing all pairs again and again works, but it is slow."
3. "If I sort by start, I only need to compare each interval with the last merged one. Once there is a gap, nothing later can reach back over it."
4. Write the loop, and say why it uses `<=` and why it uses `max`.
5. Trace a nested case and a touching case by hand, then name the single interval, the empty list and the reversed input.
6. "Sorting takes $O(n \log n)$ time and the scan takes $O(n)$. The sorted copy uses $O(n)$ extra space. With sorted input I can skip the sort and compact the list in place."

Some screens leave only about 25 minutes for code, and one reported screen judged hand-written code that runs. Aim to finish this task quickly, because a second exercise can follow.
