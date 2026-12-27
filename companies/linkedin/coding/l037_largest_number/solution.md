# l037: Solution

**Clarifying questions:**

- Must I use every integer exactly once? I assume yes.
- Can the list be empty, or hold negative values? The source says no, so I raise `ValueError`.
- What should a list of only zeros return? I return "0".
- How long can the list and the values be? This decides whether a comparison sort is enough.
- Do you want the string only, or also the order? The string alone means that ties do not matter.

**Brute force:** Try all $n!$ orders, join each one and keep the largest. Every joined string has the same length $N$, which is the total number of digits. The time is $O(n! \cdot N)$. The tests use this method on lists of up to 6 values.

**Optimal approach:** Turn each integer into a decimal string and decide which of two strings should come first. Numeric order fails, because 10 is larger than 2 but "210" beats "102". Plain text order also fails, because "121" sorts above "12" but "12121" beats "12112".

The key insight is to compare the two joined results directly. Put `a` before `b` when `a + b` is larger than `b + a`. Both joins have the same length, so text order equals numeric order. Sort with this rule and join the pieces. If the first piece is "0", then every value is 0, so return a single "0".

The code sorts in ascending order and reverses the list, so that the smallest-number variants can share the same helper.

**Why it is optimal:** The proof has two steps.

1. The rule is a consistent order. Let $A$ be the value of string $a$ and $|a|$ its length. The join $ab$ has the value $A \cdot 10^{|b|} + B$. So $ab \ge ba$ holds exactly when $A(10^{|b|} - 1) \ge B(10^{|a|} - 1)$, which is the same as

$$\frac{A}{10^{|a|} - 1} \ge \frac{B}{10^{|b|} - 1}.$$

Each string therefore has one fixed score, and the rule compares the scores. Comparing numbers is transitive, so the sort is valid. The score is also the value of the string repeated forever after a decimal point. For example, "12" scores $12/99 = 0.1212\ldots$

2. The sorted order is the best one. Suppose that an order has two neighbors $a, b$ where $b$ has the higher score. Swapping them changes only those digits, and it makes the number strictly larger. So a largest order has no such pair, which means that its scores never increase. Orders of that kind differ only among equal scores. Swapping two neighbors with equal scores leaves the string the same, so all these orders give one string, and the sort finds it.

For the cost, every algorithm must read all $N$ digits in the worst case, because changing one unread digit can change the answer. An algorithm that learns the order only from yes-or-no comparisons of two values also needs at least $\log_2(n!)$ comparisons, which is $\Omega(n \log n)$. The reason is that $n$ distinct values of equal length can arrive in $n!$ arrangements, and each one needs a different output order. This second bound does not cover methods that look at single digits, as follow-up 4 shows.

**Complexity:** Let $n$ be the number of values and $k$ the largest digit length. The sort makes $O(n \log n)$ comparisons, and each one builds and compares two strings of at most $2k$ digits. The time is $O(nk \log n)$. The strings, the sort buffer and the output use $O(nk)$ space. This treats the conversion of one integer to text as $O(k)$ work, which is fair for machine-size integers.

**Variants:**

1. **Smallest number:** Sort in the opposite direction, join, and drop the leading zeros. All joins have the same length, so the same swap proof works. The cost is the same as in the base problem.
2. **Smallest number with a nonzero start:** Without a zero in the list, the answer is variant 1. With a zero, the tempting shortcut moves the first nonzero piece of the ascending order to the front. That shortcut is wrong. For `[0, 12, 121]` the ascending order is 0, 121, 12, so the shortcut gives "121012", but "120121" is smaller. The zero that follows the first piece changes which piece is best. For any fixed first piece, the ascending order is best for the others. Trying every distinct nonzero piece in front is correct, but it costs $O(nN)$ time in the worst case, which is about $10^{11}$ steps at the planned size. Most pieces can be ruled out. If two possible first pieces have the same length, the results already differ within that length, so the smaller piece wins. The code therefore tries only the smallest nonzero piece of each digit length. There are at most $k$ of them, so this step costs $O(kN)$ time after the sort.
3. **Use exactly `count` values:** Take the `count` numerically largest values, then solve the base problem on them. To prove this, suppose that a choice holds $a$ and leaves out some $b \ge a$. Put $b$ in the place of $a$. The digits after that place keep their value, the piece itself does not get smaller, and the digits before it shift left by zero or more places. So the number does not decrease. Repeating this step reaches the largest `count` values. The cost is $O(n \log n)$ value comparisons to choose, plus the base cost on the chosen values.

**Follow-ups:**

1. **Proof:** Use the two steps above. First show that the rule compares one fixed score per string, so it is transitive. Then use the swap of two neighbors.
2. **Cost:** The time is $O(nk \log n)$ and the space is $O(nk)$. Say that $k$ is at most 10 for 32-bit values, so the time is $O(n \log n)$ there.
3. **Sort by a key only:** Repeat each string until it has at least $2k$ digits and cut it to exactly $2k$. Then sort by that text in descending order. This works because two endless repetitions of strings with lengths $p$ and $q$ are equal if they agree on the first $p + q$ digits, and $p + q \le 2k$. (The theorem of Fine and Wilf gives an even shorter bound.) The exact key `Fraction(int(s), 10 ** len(s) - 1)` also works, and the large test uses it as an independent check.

```python
width = 2 * max(map(len, pieces))
pieces.sort(key=lambda s: (s * width)[:width], reverse=True)
```

4. **Better than comparison sorting:** With at most 10 digits, the key from follow-up 3 has 20 digits. A radix sort over those digits takes $O(20 \cdot (n + 10))$ steps, which is $O(n)$ for this fixed limit. In general it takes $O(k(n + 10))$. In Python the built-in sort is likely to be faster in practice, so I would measure before switching.
5. **More data than memory:** Use an external merge sort. Sort chunks that fit in memory with the same rule, write them to disk, and merge the sorted runs with a heap. For many machines, sample the keys to choose range boundaries, send each range to one machine, sort there, and write the ranges in descending order. The all-zero case needs one check on the first piece of the output.

**Pitfalls:**

- Sorting the integers, or sorting the strings as plain text, gives wrong answers on `[10, 2]` and `[12, 121]`.
- A list of zeros returns "00" when the zero check is missing.
- Converting the final result to an integer to remove zeros is wasteful. It also fails in Python by default when the result has more than 4300 digits.
- A comparison function must return a negative, zero or positive number. Returning a boolean to `cmp_to_key` breaks the order.
- In C++, the comparison must be strict. Using `>=` breaks the rules of `std::sort`, and the behavior is then undefined.
- Joining inside a loop with `+=` may copy the growing string many times, so use `"".join`.

**How to say it in the interview:**

1. "I will join all the integers once each and return a string. I will confirm the all-zero case and the empty case with you first."
2. "Sorting by value fails on 10 and 2, so I need a rule for which of two pieces goes first."
3. "I compare `a + b` with `b + a`. They have the same length, so text order is numeric order."
4. "This rule is safe to sort with, because it compares a fixed score for each string. Swapping any wrong pair of neighbors makes the number larger, so the sorted order is best."
5. "I write the comparison, the sort, the zero check and the join. Then I trace 7, 72, 70, 4 by hand and get 772704."
6. "The time is $O(nk \log n)$ and the space is $O(nk)$. I would test it against all orders on short lists with repeats, shared prefixes and zeros."
