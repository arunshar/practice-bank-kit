# f029: Sort colors through a RecordCollection API

**Clarifying questions:**

- How do I get the number of records? Is there a `len()` or `size()` method, or does the caller pass the count?
- Are `getColor` and `swap` both $O(1)$, and is `swap(i, i)` safe?
- Can a color outside 0, 1 and 2 appear? If so, should I raise an error?
- Must records of the same color keep their original order?
- Should I write the tests against the class itself, and should I trace them by hand?

**Brute force:** For each index i, read every later record, find the smallest color and swap it into i. This uses only the two methods and $O(1)$ extra space. It makes about $n^2/2$ reads, so the time is $O(n^2)$. The usual shortcut of counting the colors and then writing them back does not work here, because the class has no method that assigns a color.

**Optimal approach:** Keep three indices, `low`, `mid` and `high`. They cut the collection into four regions:

| Region | Content |
|---|---|
| $[0, low)$ | red (0) |
| $[low, mid)$ | green (1) |
| $[mid, high]$ | not read yet |
| $(high, n)$ | blue (2) |

Start with `low = mid = 0` and `high = n - 1`, so every record is unread. Read the color at `mid` and act on it:

- **Red:** Swap `low` with `mid`, and then advance both. The record that comes back to `mid` is green, because it came from the green region. If the green region is empty, then `low` equals `mid` and no swap is needed.
- **Green:** Advance `mid`.
- **Blue:** Swap `mid` with `high`, and then lower `high`. Do not advance `mid`, because the record that arrived there came from the unread region.

The loop ends when `mid` passes `high`. The unread region is then empty, and the other three regions are in the right order.

The key insight is that each step reads one unread record and puts it in its region. The unread region therefore shrinks by exactly one at each step.

Here is a trace on `[2, 1, 0, 2, 0]`:

| low, mid, high | Color at mid | Action | Collection after |
|---|---|---|---|
| 0, 0, 4 | 2 | swap(0, 4), lower high | `[0, 1, 0, 2, 2]` |
| 0, 0, 3 | 0 | advance low and mid | `[0, 1, 0, 2, 2]` |
| 1, 1, 3 | 1 | advance mid | `[0, 1, 0, 2, 2]` |
| 1, 2, 3 | 0 | swap(1, 2), advance low and mid | `[0, 0, 1, 2, 2]` |
| 2, 3, 3 | 2 | lower high | `[0, 0, 1, 2, 2]` |

Now `mid` is 3 and `high` is 2, so the loop stops after 5 reads and 2 swaps.

**Why it is optimal:** The method makes exactly n reads. In the worst case, no correct method can make fewer when $n \ge 2$. Take a collection where every record is green, and suppose that a method never reads record x. Its actions depend only on what it read, so it leaves x at one fixed final index p. If x were red, p would have to be the first index. If x were blue, p would have to be the last index. For $n \ge 2$ these are different indices, so the method gives a wrong answer for one of those two inputs.

**Complexity:** The time is $O(n)$, with exactly n reads. The number of swaps is at most the number of red and blue records, so it is at most n. The extra space is $O(1)$.

**Variants:**

- **Letter codes:** Replace the comparisons with `"R"`, `"G"` and `"B"`. The rest of the three-index loop stays the same. The tested code uses `sort_in_order(collection, count, "RGB")`.
- **Any order and k colors:** `sort_in_order` makes two passes.
  1. The first pass counts each color. The counts give the start and end of each color's final block. It also finds an unknown color before anything moves.
  2. The second pass keeps the next free slot of each block. It reads the record at the free slot of the current block. If the color belongs there, the slot advances. Otherwise the record is swapped into the free slot of its own block, and that slot advances.

  Each step of the second pass advances one slot, so it takes exactly n steps. The total is $2n$ reads and at most n swaps. The time is $O(n + k)$ and the extra space is $O(k)$. This method is known as American flag sort.

**Follow-ups:**

1. **Why is it still $O(n)$ when an index is read again?** I count steps and not index visits. Let the number of unread records be $high - mid + 1$. It starts at n, and every branch lowers it by exactly 1. After a blue swap the index `mid` is the same, but the record there is a new one. So the loop runs n times and reads each record once.
2. **What if there is no size method?** I ask the interviewer how the count is provided, and I take it as a parameter. If the only signal is an error from a read past the end, I can find the size myself. I probe indices 0, 1, 3, 7 and so on until a read fails, and then I binary search for the last valid index. This takes $O(\log n)$ extra reads.
3. **What changes with k colors?** I use the counting version above, which takes $O(n + k)$ time and $O(k)$ space. With only $O(1)$ extra space, I can run one pass per color and pull that color to the front of the rest. That takes $O(nk)$ time, which is fine for a small k.
4. **Is it stable?** It is not stable, because the swap with `high` moves a record past many others. For example, on `[2, 2', 0]` the result is `[0, 2', 2]`. If $O(n)$ extra space is allowed, I count the colors and compute the stable target index of each record. I then follow the cycles of that permutation with `swap`, which keeps $O(n)$ time. With $O(1)$ extra space, neighbor swaps in the style of insertion sort are stable but take $O(n^2)$ time.
5. **How few swaps are enough?** I count the colors to learn the three final blocks. Let $m_{ab}$ be the number of records of color b that sit in the block of color a. One swap can fix two records when an a and a b sit in each other's blocks. The records that remain form cycles of three, and each cycle needs two swaps. The minimum is $\min(m_{01}, m_{10}) + \min(m_{02}, m_{20}) + \min(m_{12}, m_{21}) + 2\,|m_{01} - m_{10}|$. The one-pass method can use more. On `[1, 0, 0]` it uses two swaps, and one is enough.

**Pitfalls:**

- Advancing `mid` after a blue swap skips an unread record. Short tests such as `[2, 0]` and `[2, 1, 0]` still pass with this bug. The inputs `[1, 2, 0]` and `[2, 1, 2]` expose it.
- Stopping at `mid < high` leaves the last unread record in the wrong place. The input `[1, 0]` shows it.
- Copying the colors into a list breaks the in-place rule, and the class gives no way to write them back.
- Writing `collection[i]` or `len(collection)` assumes methods that the question does not give.
- A color outside 0, 1 and 2 must raise an error. A bare `else` branch would treat it as blue.

**How to say it in the interview:**

1. "I only have `getColor` and `swap`, so I first want to ask how I get the number of records."
2. "A selection-style approach works through the API, but it takes quadratic time. Counting and rewriting is out, because I cannot assign a color."
3. "I will keep four regions: red, green, unread and blue. Three indices mark the borders."
4. "I read the record at `mid`. Red goes to the front, green stays, and blue goes to the back. After a blue swap I keep `mid` still, because the new record there is unread."
5. "Every step removes one record from the unread region, so there are exactly n reads and constant extra space."
6. "Now I will trace my tests by hand: empty, one color, sorted, reversed, and many greens in the middle."
