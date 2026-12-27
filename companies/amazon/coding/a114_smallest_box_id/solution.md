# a114: Solution

The source gives one example, `"26547"` to `"24677"`, and the code reproduces it. The source offers no proven method. I checked mine in two ways: with the proof below and with an exhaustive search in the tests.

**A flaw in the source trace:** The source shows two steps for its example, and the steps do not produce its output. Its first step ends at `"26647"`. From there, removing a 6 leaves `"2647"`, and one insertion cannot put the 4 before the other 6. The output `"24677"` is still correct. A valid trace is `"26547"`, then `"26467"` (the 5 becomes 6), then `"24677"` (the first 6 becomes 7).

**Clarifying questions:**

- Is the number of operations unlimited, and may I do nothing? I assume yes to both.
- Can the new digit go anywhere, including the place it came from? I assume yes.
- Does a moved 9 stay a 9? The formula $\min(d+1, 9)$ says yes.
- Do leading zeros stay in the output? I assume yes, because the ids are strings.
- How long can the string be? I plan for about 200,000 digits.

**Brute force:** Run a breadth-first search from the input over every reachable string and return the smallest one. Each string has $n$ digits to remove and $n$ places to insert, so it has up to $n^2$ neighbors. There are up to $10^n$ strings, and building each neighbor costs $O(n)$. The time bound is $O(10^n n^3)$. This works only for very short strings, but it is a good test oracle.

**What stays true:** Every digit keeps its identity. A digit moved $m$ times ends with value $\min(d+m, 9)$, and it can sit anywhere. The digits that never move keep their relative order. So a plan is a choice of which digits to raise, how often, and where to put them.

**Optimal approach:** Look at one digit $d$ and ask whether a strictly smaller digit sits somewhere to its right.

- If no smaller digit follows, leave $d$ alone. Moving it could only make it larger or leave it equal.
- If a smaller digit follows, move $d$ once. The smaller digit should come first, and $d$ pays an increase of one to get out of the way.

The digits that stay are already in non-decreasing order, because each has nothing smaller after it. The moved digits can be inserted anywhere, so we can place them to make the whole string sorted. The answer is the sorted list of the kept digits and the increased digits.

The code scans from right to left and tracks the smallest original digit seen so far. It counts final digits in ten buckets, so it needs no comparison sort.

Here is a dry run on `"26547"`, from right to left:

| Digit | Smallest to the right | Action | Final value |
|---|---|---|---|
| 7 | none | stay | 7 |
| 4 | 7 | stay | 4 |
| 5 | 4 | move | 6 |
| 6 | 4 | move | 7 |
| 2 | 4 | stay | 2 |

The sorted final values give `"24677"`.

**The trade-off to say aloud:** Moving $d$ costs one operation and may raise it by one. In return, a smaller digit reaches an earlier position. The earlier position matters more in a lexicographic comparison, so the trade pays off exactly when a smaller digit follows.

**Why it is optimal:** Call the greedy answer $S$. A digit is "kept" if nothing smaller follows it in the input, and "exposed" otherwise. Let $m_u$ be the number of digits in $S$ with value at most $u$. For $u \le 8$, these are all input digits below $u$ plus the kept digits equal to $u$.

Suppose that some reachable string $T$ is smaller than $S$.

1. At the first difference, $T$ has a digit $w$ where $S$ has a larger digit. Both strings share the sorted prefix before that point, and this prefix holds every digit of $S$ that is at most $w$. So $T$ has at least $m_u$ digits of value at most $u$ for every $u \le w$, and strictly more than $m_w$ for $u = w$.
2. Let $w^*$ be the smallest value where $T$ has strictly more than $m_{w^*}$ such digits. For $u < w^*$ the counts are equal, so all the digits of $T$ below $w^*$ sit in sorted order at its front.
3. A digit of $T$ with final value at most $u$ either started below $u$, or started at $u$ and never moved. So at value $w^*$ there are more unmoved digits than kept digits. At least one unmoved digit $x$ is exposed.
4. Let $y$ be the last copy of the smallest digit to the right of $x$ in the input. Then $y$ is kept and is smaller than $x$. If $y$ never moved, it still follows $x$ in $T$. That breaks step 2, so $y$ must have moved.
5. Let $u$ be the value of $y$. The count at $u$ is exactly $m_u$, so $T$ has at least as many unmoved digits of value $u$ as there are kept ones. The kept digit $y$ moved, so some exposed digit of value $u$ did not move. Now repeat step 4 with that digit.

Each round finds an unmoved exposed digit with a strictly smaller value. This cannot continue below 0, and a 0 is never exposed. The contradiction shows that no reachable string is smaller than $S$. The argument allows any number of moves per digit, so repeated moves are covered.

Any correct method must also read all $n$ digits. If one digit of `"99...9"` is unread, changing it to 0 changes the answer. So $\Omega(n)$ time is needed, and the scan meets that bound.

**Complexity:** The time is $O(n)$. The code stores the parsed digits and the output, so it uses $O(n)$ space. The extra state for the scan itself is ten counters and one digit.

**Variants:**

1. **At most $k$ operations (`smallest_within`):** The greedy rule may need more than $k$ moves, so it does not apply directly. Moving a digit once is never worse than moving it several times, because one move gives a value that is no larger and allows the same position. So the code tries every set of at most $k$ digits. For one set, the other digits keep their order, and the raised digits are merged in from smallest to largest. A raised digit goes just before the first larger kept digit. This costs $O(n \log n)$ per set at most, and there are at most $2^n$ sets. The code limits $n$ to 16. I do not claim a fast method for large $n$. With a limit, it can pay to move a digit that has nothing smaller after it. For `"990"` with one operation, moving the 0 gives `"199"`, which beats `"909"`.

**Follow-ups:**

1. **Explain before coding:** "A move takes one digit out, raises it by one up to 9, and puts it anywhere. The length never changes. Digits that I do not move keep their relative order. So I only decide which digits to move."
2. **Check `"26547"` with up to 3 operations:** With 0 operations the best is `"26547"`. With 1 it is `"25477"` (move the 6). With 2 or 3 it is `"24677"`, which matches the greedy answer. The tests run this search.
3. **When is it optimal, and what is the trade-off:** It is optimal whenever the number of operations is unlimited, by the proof above. Each move trades at most one unit of value for an earlier place for a smaller digit. With a limit on operations, use the variant above.
4. **Fewest operations:** The answer is the number of exposed digits, and `fewest_operations` returns it. One move for each exposed digit is enough. Fewer moves cannot work. If an exposed digit never moved in some way of reaching $S$, steps 4 and 5 apply with $T = S$, since $S$ is sorted and its counts equal $m_u$. They lead to the same contradiction. This includes an exposed 9, which must move even though its value does not change.
5. **Digits that arrive one at a time:** `BoxIdStream` keeps ten counts of kept digits and ten counts of moved digits. A new digit $v$ exposes every kept digit above $v$, so those counts shift to the moved side at their value plus one. Digits that already moved never change again. An append costs at most ten steps, the state is 20 counters, and writing the answer costs $O(n)$.
6. **Moving a digit twice:** It never helps. The greedy plan moves each digit at most once, and the proof shows that no plan with repeated moves gives a smaller string.
7. **Larger alphabet:** The same rule works for $K$ ordered symbols, with a cap at the last symbol. The scan costs $O(n + K)$ time with $K$ buckets. The stream update can cost up to $K$ steps, but a stack of kept (value, count) groups makes it $O(1)$ amortized.

**Pitfalls:**

- Compare with a strict "smaller". An equal digit to the right is no reason to move, so `"55"` stays `"55"`.
- Track the smallest original digit. A moved digit never lowers that minimum, so it must not replace it.
- Apply the cap, or a moved 9 becomes 10 and breaks the string.
- Do not sort the input digits. For `"10"`, plain sorting gives `"01"`, which cannot be reached.
- Do not remove a digit and shift a Python string for every move. That simulation costs $O(n^2)$.
- `str.isdigit` accepts digits from other scripts, so the code compares with the ten ASCII characters.

**How to say it in the interview:**

1. "Let me confirm the operation. I can repeat it freely, insert anywhere, and a 9 stays a 9."
2. "A brute force would search all reachable strings. That is exponential, but I can use it to check small cases."
3. "The main question for each digit is whether a smaller digit sits to its right. If none does, I leave it. If one does, I move it once and it grows by one."
4. "The digits that stay are already in order, and the moved ones can go anywhere. So the answer is all the final digits in sorted order."
5. "I scan from the right with a running minimum and count the results in ten buckets. That takes linear time."
6. "I will trace `26547`. The 5 and the 6 move because of the 4, so I get `24677`. Then I check the empty string, equal digits and a moved 9."
