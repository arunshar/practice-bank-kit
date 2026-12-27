# g046: License plate generation (solution)

## Clarifying questions:

- Is the index 0-based or 1-based?
- Inside a group, does the digit part or the letter part change fastest?
- Is the length fixed at 5, or should the code accept any length?
- Are some letters banned, such as I, O and Q?
- Do you want one plate per query, or the whole list?
- What should happen when the index is past the last plate?

## Brute force:

Generate the plates in order with nested loops or backtracking and stop at the n-th one. This takes $O(n \cdot L)$ time, which is about 19 million steps for the last plate when L is 5. Storing the full list costs $O(N \cdot L)$ space, where N is the total plate count.

## Optimal approach:

The key insight is that each group has a size that we can compute directly. A group with j letters holds $10^{L-j} \cdot 26^j$ plates, because each digit slot has 10 choices and each letter slot has 26.

1. Walk the groups from j = 0 to j = L. Subtract each group's size from n until n falls inside a group.
2. Inside group j, the plate is a two-part mixed-radix number. When the digit part changes fastest, `letter_value, digit_value = divmod(n, 10**(L-j))`.
3. Write `digit_value` in base 10 with L minus j characters and leading zeros. Write `letter_value` in base 26 with j characters, using A for 0 and Z for 25.
4. Join the two parts.

The inverse runs the same steps backward. Count the trailing letters to find j, decode both parts, combine them, and add the sizes of the earlier groups.

## Why it is optimal:

The output has L characters, so any algorithm must spend at least $\Omega(L)$ time to write it. The approach loops over L + 1 groups and does O(L) digit operations, so it matches the lower bound up to the cost of big-integer arithmetic. It also never touches the plates before n, which is the main cost of the brute force.

## Complexity:

- **Time:** $O(L)$ arithmetic steps per query. For very large L the numbers grow to about $L \log 26$ bits, so a careful bound is $O(L^2)$ bit operations with schoolbook division.
- **Space:** $O(L)$ for the output string.
- **Total count:** $\sum_{j=0}^{L} 10^{L-j} 26^j = \frac{26^{L+1} - 10^{L+1}}{16}$, which is 19,244,736 for L = 5.

## Variants:

1. **Letters fastest:** Swap the split to `digit_value, letter_value = divmod(n, 26**j)`. Everything else stays the same.
2. **Inverse:** `index_of` counts the trailing letters, decodes each part, and adds the earlier group sizes. It is O(L).
3. **Next plate:** Compute the index, add one, and call `plate_at`. A direct odometer increment also works, but it needs special handling at a group boundary such as 99999 to 0000A, so the index route has fewer bugs.
4. **Restricted alphabet:** Pass the allowed letters as a string. The base becomes the alphabet's length, so 23 letters gives group sizes $10^{L-j} \cdot 23^j$.
5. **Pattern plates:** Map each pattern slot to its alphabet. Backtracking fills slot i with each choice and recurses to slot i + 1, which yields plates in lexicographic order in $O(N \cdot L)$ total time. The k-th plate is a mixed-radix number, so peel off `k % len(slot)` from the rightmost slot leftward in O(L).
6. **All lengths:** Subtract `total_plates(length)` for length 1, 2, and so on until n fits, then call `plate_at` for that length.
7. **Generate all:** Call `plate_at` for each index, or nest the loops directly. Both are output-sensitive at $O(N \cdot L)$.

## Follow-ups:

1. **Closed form:** The sum is a geometric-like series. Use $\sum_{j} a^{L-j} b^j = \frac{b^{L+1} - a^{L+1}}{b - a}$ with a = 10 and b = 26, which gives the formula above.
2. **Query time:** The query takes O(L) time, independent of N. You can also binary search a prefix-sum array of group sizes, but with only L + 1 groups a linear walk is simpler.
3. **Many offices:** Give each office a disjoint index range, such as a block of 10,000 indices from a central counter. Each office calls `plate_at` on its own range, so no two offices can issue the same plate. The central counter is the only shared state, and it moves once per block.
4. **Huge n:** Python integers grow without limit, so the code already works. In C++ or Java you would use a big-integer type, or cap L so that the total fits in 64 bits. The total for L = 13 is about $4.0 \times 10^{18}$, which still fits in a signed 64-bit integer (limit about $9.2 \times 10^{18}$). At L = 14 the total is about $1.05 \times 10^{20}$, which overflows.
5. **Banned words:** Keep a set of banned letter strings. When a plate is banned, move to the next index and check again. If the banned set is large, precompute the banned indices in sorted order and map the n-th allowed plate to the real index with a binary search over the count of banned indices below each candidate.

## Pitfalls:

- An off-by-one at a group boundary, such as returning "100000" for n = 100000 when the answer is "0000A".
- Forgetting leading zeros, which turns "00042" into "42".
- Mixing up which part changes fastest. State the order before coding.
- Using 1-based letter digits (A = 1), which breaks the base-26 encoding. In this problem A stands for 0 inside its slot.
- Forgetting the all-letters group j = L, so "ZZZZZ" is missing.
- Not handling n past the end or a negative n.
- In `index_of`, accepting a plate such as "0A0A0" that mixes digits and letters.

## How to say it in the interview:

1. "I will confirm the order inside a group and whether the index is 0-based. Then I will note that listing 19 million plates is the brute force."
2. "A group with j letters holds $10^{L-j} \cdot 26^j$ plates, so I can skip whole groups by subtracting their sizes."
3. "Inside a group the plate is a mixed-radix number, so one divmod splits n into a letter value and a digit value."
4. "I encode the digit value in base 10 with leading zeros and the letter value in base 26 with A as zero."
5. "That is O(L) per query. I will test the boundaries 99999, 100000, 9999Z and ZZZZZ."
6. "If you want all plates or a pattern such as LLL-DDDD, backtracking generates them in order, and the same mixed-radix idea gives the k-th one directly."
