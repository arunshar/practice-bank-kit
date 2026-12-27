# q010 solution: Count pairs of integers that are digit rotations of each other

**Clarifying questions:**

1. Do two equal values at different positions count as a pair? The report counts index pairs, so I assume yes.
2. Does a rotation keep its leading zeros? I assume yes, so 110 rotates to the three digits 011 and does not match 11.
3. Can the input hold zero or negative numbers? The report does not say. I allow 0 and reject negative numbers.
4. How long is the array, and how large are the values? The report shows no limits, but it says that comparing all pairs was too slow.

**Brute force:** Compare every pair of positions. If the two texts have the same length, build every rotation of the first one and compare it with the second. This takes $O(N^2 L^2)$ time for $N$ numbers of at most $L$ digits.

The check for one pair can also run in $O(L)$ time. A text $y$ is a rotation of $x$ when both have the same length and $y$ appears inside $x$ written twice. A linear-time substring search then gives $O(N^2 L)$ in total. The report gives this same figure for trying every rotation of a pair, but that needs a check like this one or early mismatches. The factor $N^2$ remains. With $N = 100000$ there are about $5 \times 10^9$ pairs, which is too many. The tests use the simple version to check the answers.

**Optimal approach:** Give each number a key that is the same for all of its rotations. The key is the smallest rotation in dictionary order, kept as text. Then count how many earlier numbers have the same key.

The key works in both directions:

- If $x$ and $y$ are rotations of each other, they have the same set of rotations. The smallest member of that set is therefore the same.
- If $x$ and $y$ have the same key, each of them is a rotation of that key. Rotations can be undone and combined, so $x$ is a rotation of $y$.

The key has as many characters as the number has digits. Numbers of different lengths therefore never share a key.

The scan keeps a map from each key to the number of times it has appeared. A new number forms one pair with each earlier number that has its key. Add that count to the answer first, and then raise the count by one. Each pair is added once, when its later position is read.

This is the trace of the source example:

| position | value | key | earlier matches | total |
|---|---|---|---|---|
| 0 | 1001 | `0011` | 0 | 0 |
| 1 | 1100 | `0011` | 1 | 1 |
| 2 | 110 | `011` | 0 | 1 |
| 3 | 11 | `11` | 0 | 1 |

There are two ways to find the key:

1. **Try every rotation:** The line `min(s[c:] + s[:c] for c in range(len(s)))` takes $O(L^2)$ time for one number. It is short and hard to get wrong.
2. **Compare two candidate starts:** This method takes $O(L)$ time and meets the target in the report. Let $i$ and $j$ be two different starts, and let $k$ be the number of digits on which their rotations agree so far.
   - If the next digits also agree, raise $k$ by one.
   - If the digit on the side of $i$ is larger, start $i$ loses to start $j$. For each $t \le k$, start $i + t$ loses to start $j + t$ for the same reason. Move $i$ forward by $k + 1$ and reset $k$ to 0.
   - If the digit on the side of $j$ is larger, move $j$ forward in the same way.
   - If both starts become equal, move one of them by one.
   - Stop when a start reaches $L$ or when $k$ reaches $L$. The smaller start is the answer.

The second method is linear for this reason. A round that ends in a mismatch makes $k + 1$ comparisons and moves $i + j$ forward by at least $k + 1$. Both starts stay below $L$ until the loop ends, and the last round makes at most $L$ comparisons. The total is at most $3L$ comparisons.

The code uses the second method. For values of about ten digits, the first method is a reasonable choice in an assessment, because $L$ is a small constant.

**Why it is optimal:** Count each digit that the algorithm reads as one step. Take $N \ge 2$ numbers that each consist of $L$ ones. The correct answer is $N(N-1)/2$. Suppose a deterministic algorithm skips one digit. Changing that digit to 2 breaks every pair that uses this number, so the correct answer changes. The algorithm sees the same digits in both cases and must be wrong in one of them. Every correct deterministic algorithm therefore needs at least $NL$ steps on this input. The code matches this bound in expected time, up to a constant factor.

**Complexity:** Here $D$ is the total number of digits, $N$ is the number of values, $L$ is the largest digit count, and $u$ is the number of different keys. Times are expected values, because they rely on hashing. The conversion from integer to text is counted as linear, which is fair for values of machine size.

| Function | Time | Extra space |
|---|---|---|
| `count_rotation_pairs` | $O(D)$ | $O(uL)$ |
| `count_distinct_value_pairs` | $O(D)$ | $O(D)$ |
| `rotation_groups` | $O(D)$ | $O(uL + N)$ |
| `count_rotation_pairs_long` | $O(D)$ | $O(uL)$ |
| `count_rotation_pairs_no_text` | $O(D)$ integer steps | $O(u)$ map entries |
| `RotationPairCounter.add` | $O(L)$ for one number | $O(uL)$ in total |

All functions use loops, so Python's recursion limit does not matter.

**Variants:** These variants are mine. The source shows none.

1. **Different values only:** Remove duplicate values first and run the base method on the rest. Check the types before building the set, because Python treats `True` and `1` as equal and would hide a bad value.
2. **Return the groups:** Store a list of positions under each key in place of a count. Python dictionaries keep insertion order, so the groups are already ordered by their first position. Drop every group that has one member. Listing all pairs could take quadratic space, and the groups hold the same information in linear space.
3. **Very long numbers:** The two-start method matters here. For a number with 100000 digits, building every rotation would write $10^{10}$ characters. The base function shares the same key routine, so only the input check differs.

**Follow-ups:** These follow-ups are mine. The source shows none.

1. **How large can the answer be?** If all $N$ values match, the answer is $N(N-1)/2$. The signed 32-bit limit is 2147483647. With 65536 equal values the answer is 2147450880, which still fits. With 65537 equal values it is 2147516416, which does not. The reported signature returns an `int`, so I would ask about the array length. In C++ or Java I would keep the total in 64 bits. Python integers do not overflow.
2. **Can you avoid strings?** Yes. For a number with $d$ digits, one rotation is `(x % 10) * 10^(d-1) + x / 10` with integer division. Repeat it $d - 1$ times and keep the smallest value. The key must be the pair (digit count, smallest value), because 1 and 10 both reach the value 1. A rotation can be larger than the input. For example, 1000000009 fits in a signed 32-bit integer, but its rotation 9100000000 does not. Use 64 bits for the rotations.
3. **What if the numbers arrive one at a time?** The scan already works this way. Keep the map and the total between calls, as `RotationPairCounter` does. The memory grows with the number of different keys.
4. **How would you split the work across machines?** Each machine computes the keys of its own part and counts them. Send each key and its count to a machine chosen by a hash of the key, and add up the counts there. A key with total count $m$ gives $m(m-1)/2$ pairs. Local counts keep the network traffic small even when one key is very common.
5. **Which cases would you test?** The report suggests duplicates, periodic digit strings such as 1212, rotations with zeros, and similar values of different lengths such as 110 and 11. It also suggests writing both key methods and comparing them on random short strings. I would add an empty array, one element, and a large array of equal values for the size of the total.

**Pitfalls:**

- Converting a rotation to an integer drops its leading zeros. The key of 110 then becomes 11, and 110 wrongly matches 11. Keep text, or store the digit count in the key.
- Sorting the digits gives a key for all rearrangements, which is too loose. It would match 1212 with 1122.
- Looking up every rotation in a map of values counts repeating patterns too often. The number 1212 produces 2121 twice. The smallest-rotation key avoids this.
- Raising the count before adding it to the total pairs a position with itself.
- In the two-start method, forgetting to separate equal starts makes the code compare a rotation with itself. It then stops early with a wrong start for some inputs.
- A solution that passes the visible example can still fail the hidden tests on time. State the target cost before you code.

**How to say it in the interview:**

1. "I will confirm the rules first. I count positions, equal values match, and the digit count must be the same, so 110 does not match 11."
2. "Comparing all pairs is quadratic in the array length, and that is likely to time out. I want a key that groups rotations together."
3. "All rotations of a number share the same smallest rotation. I use that as the key, and I keep it as text so that leading zeros stay."
4. "I scan once with a map of counts. Each number adds the count of earlier numbers with its key, and then I raise that count."
5. "On the example, 1001 and 1100 both have the key 0011, so the total becomes 1. The keys 011 and 11 are different, so nothing is added."
6. "I can find the smallest rotation by trying every cut, which is fine for ten digits. Two candidate starts make it linear in the total number of digits."

**Practice plan:** The assessment gives 50 minutes for two questions. Aim to finish this one in about 20 minutes. Write the short key method first, check it on small cases, and then replace it with the two-start method.
