# b038 solution: Count pairs of numbers that are digit rotations

**Clarifying questions:**

1. Do two equal values at different positions count as a pair? The problem says yes, because cutting zero digits is allowed.
2. Does a rotation keep its leading zeros? I assume yes, so 4560 rotates to the four digits 0456 and does not match 456.
3. Do I count positions or different values? The problem counts positions.
4. How large are the array and the values? The limits are 100000 numbers and ten digits, so comparing all pairs is too slow.

**Brute force:** Compare every pair of positions. If the two texts have the same length, try every cut of the first one and compare the result with the second. This takes $O(n^2 d^2)$ time for $n$ numbers of at most $d$ digits. With $n = 100000$ there are about $5 \times 10^9$ pairs, which is too many. The tests use this method as the oracle.

**Optimal approach:** Give each number a key that is the same for all of its rotations. The key is the smallest rotation in dictionary order, kept as text. Then count how many earlier numbers have the same key.

The key works in both directions:

- If $x$ and $y$ are rotations of each other, they have the same set of rotations. The smallest member of that set is therefore the same.
- If $x$ and $y$ have the same key, each of them is a rotation of that key. Rotations can be undone and combined, so $x$ is a rotation of $y$.

The key has as many characters as the number has digits. Numbers of different lengths therefore never share a key.

The scan keeps a map from each key to the number of times it has appeared. A new number forms one pair with each earlier number that has its key. Add that count to the answer first, and then raise the count by one. Each pair is added once, when its later position is read.

This is the trace of the source example:

| position | value | key | earlier matches | total |
|---|---|---|---|---|
| 0 | 13 | `13` | 0 | 0 |
| 1 | 5604 | `0456` | 0 | 0 |
| 2 | 31 | `13` | 1 | 1 |
| 3 | 2 | `2` | 0 | 1 |
| 4 | 13 | `13` | 2 | 3 |
| 5 | 4560 | `0456` | 1 | 4 |
| 6 | 546 | `465` | 0 | 4 |
| 7 | 654 | `465` | 1 | 5 |
| 8 | 456 | `456` | 0 | 5 |

The code agrees with the source example.

**Why it is optimal:** Count each digit that the algorithm reads as one step. Take $n \ge 2$ numbers that each consist of $d$ ones. The correct answer is $n(n-1)/2$. Suppose a deterministic algorithm skips one digit. Changing that digit to 2 breaks every pair that uses this number, so the correct answer changes. The algorithm sees the same digits in both cases and must be wrong in one of them. Every correct deterministic algorithm therefore needs at least $nd$ steps on this input.

The base code uses $O(nd^2)$ steps, so it is a factor of $d$ above this bound. Here $d$ is at most 10, and the short code is the better choice. Variant 3 removes the extra factor and meets the bound in expected time.

**Complexity:** Here $n$ is the number of values, $d$ is the largest digit count, $u$ is the number of different keys, and $L$ is the total number of digits. Times are expected values, because they rely on hashing.

| Function | Time | Extra space |
|---|---|---|
| `count_rotation_pairs` | $O(nd^2)$ | $O(ud)$ |
| `rotation_groups` | $O(nd^2)$ | $O(ud + n)$ |
| `count_distinct_value_pairs` | $O(nd^2)$ | $O(nd)$ in the worst case |
| `count_rotation_pairs_long` | $O(L)$ | $O(L)$ in the worst case |
| `RotationPairCounter.add` | $O(d)$ integer steps for one number | $O(u)$ map entries in total |

All functions use loops, so Python's recursion limit does not matter.

**Variants:** These variants are mine. The source shows none.

1. **Return the groups:** Store a list of positions under each key in place of a count. Python dictionaries keep insertion order, so the groups are already ordered by their first position. Drop every group that has one member. Listing all pairs could take quadratic space, and the groups hold the same information in linear space.

2. **Different values only:** Remove duplicate values first and run the base method on the rest. Check the types before building the set, because Python treats `True` and `1` as equal and would hide a bad value.

3. **Very long numbers:** Building all rotations of a text with $d$ digits takes $O(d^2)$ time. Two candidate starts, $i$ and $j$, find the smallest rotation in linear time. Let $k$ be the number of digits on which the two rotations agree so far.

   - If the next digits also agree, raise $k$ by one.
   - If the digit on the side of $i$ is larger, then start $i$ loses to start $j$. For each $t \le k$, start $i + t$ loses to start $j + t$ for the same reason. Move $i$ forward by $k + 1$.
   - If the digit on the side of $j$ is larger, move $j$ forward in the same way.
   - If both starts become equal, move one of them by one.

   A round with a mismatch makes $k + 1$ comparisons and moves $i + j$ forward by at least $k + 1$. Both starts stay below $d$ until the loop ends, and the last round makes at most $d$ comparisons. The total is at most $3d$ comparisons. If $k$ reaches $d$, the two rotations are equal and either one is an answer.

**Follow-ups:** These follow-ups are mine. The source shows no follow-up, but its notes warn about the overflow in the first one.

1. **How large can the answer be?** If all $n$ values match, the answer is $n(n-1)/2$. For $n = 100000$ that is 4999950000, which is above the signed 32-bit limit of 2147483647. Use `long long` in C++ or `long` in Java for the total. In C++, also make sure that the multiplication is done in 64 bits if you use the formula. Python integers do not overflow.

2. **Can you avoid strings?** Yes. For a number with $d$ digits, one rotation is `(x % 10) * 10^(d-1) + x / 10` with integer division. Repeat it $d - 1$ times and keep the smallest value. The key must be the pair (digit count, smallest value), because 1 and 10 both reach the value 1. Under the stated limit the only ten-digit value is 1000000000, so each rotation fits in a signed 32-bit integer. With a larger limit, a ten-digit rotation such as 9000000000 would need 64 bits. `integer_rotation_key` shows this method.

3. **What if the numbers arrive one at a time?** The scan already works this way. Keep the map and the total between calls, as `RotationPairCounter` does. The memory grows with the number of different keys.

4. **How would you split the work across machines?** Each machine computes the keys of its own part and counts them. Send each key and its count to a machine chosen by a hash of the key, and add up the counts there. A key with total count $m$ gives $m(m-1)/2$ pairs. Local counts keep the network traffic small even when one key is very common.

5. **Which tests would you write?** I would test the given example, one element, equal values, repeating patterns such as 1212, zeros inside numbers, and lengths such as 1, 10 and 100. I would add 100000 equal values to check the size of the total. Then I would compare random small arrays with the brute force, using few different digits so that matches are common.

**Pitfalls:**

- Converting a rotation to an integer drops its leading zeros. The key of 10 then becomes 1, and 10 wrongly matches 1. Keep text, or store the digit count in the key.
- Sorting the digits gives a key for all rearrangements, which is too loose. It would match 546 with 456.
- Looking up every rotation in a map of values counts repeating patterns too often. The number 1212 produces 2121 twice. The smallest-rotation key avoids this.
- Raising the count before adding it to the total pairs a position with itself.
- A 32-bit total overflows when many numbers match.

**How to say it in the interview:**

1. "I will confirm the rules first. Equal values at different positions count, and the digit count must match, so 4560 does not match 456."
2. "Comparing all pairs is quadratic. With 100000 numbers that is about five billion pairs, so I want a key that groups rotations together."
3. "All rotations of a number share the same smallest rotation. I use that as the key, and I keep it as text so that leading zeros stay."
4. "I scan once with a map of counts. Each number adds the count of earlier numbers with its key, and then I raise that count."
5. "I will trace 13, 31, 13. The running total goes 0, 1, 3."
6. "The time is n times d squared with d at most 10, and the total needs 64 bits. For very long numbers I can find the smallest rotation in linear time with two candidate starts."

**Practice plan:** The source suggests about 20 minutes to code this method and check it against a brute force. It then suggests about 10 minutes of small tests, ending with 100000 equal values.
