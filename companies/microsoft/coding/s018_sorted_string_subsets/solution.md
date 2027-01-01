# s018: solution

**Clarifying questions:**

- Is the empty string part of the result? The phone screen form includes it, and the onsite form leaves it out.
- Are all characters different? The onsite report promises it, and I confirm it on the phone screen. If not, I ask whether equal results should appear once, and then I use variant 2.
- What does lexicographic order mean here? I use Unicode code points, and a string comes before its own extensions.
- How long can `s` be? The limits are 20 and 16 characters. That means at most 1,048,576 results in form 1 and 65,535 results in form 2.
- Should I return a list or print the lines? A generator serves both, and it also covers a result that is too large for memory.

**Brute force:** Make one choice per character, which is to take it or to skip it. Collect the $2^n$ strings and sort them. Generation costs $O(n \cdot 2^n)$. The sort makes $O(2^n \log 2^n) = O(n \cdot 2^n)$ comparisons, and each one reads at most $n$ characters. The bound is $O(n^2 \cdot 2^n)$ time and $O(n \cdot 2^n)$ space. This is correct and quick to write. The Core AI page shows this method. A loop over bit masks does the same work without recursion, and follow-up 8 covers its order.

**Optimal approach:** Generate the results in sorted order, so that the final sort disappears.

The key insight is that lexicographic order equals a preorder walk of the prefix tree. A string comes before everything that extends it. Among its extensions, those with a smaller next character come first.

1. Sort the positions of `s` once by their character. Call this list `order`.
2. Start with the empty prefix and `start = 0`. The value `start` is the first position that we may still use.
3. Record the current prefix.
4. Go through `order`. For each position that is at least `start`, append its character and repeat from step 3 with `start = position + 1`.

For `"cab"`, the order is `a` (position 1), `b` (position 2), `c` (position 0). The walk records `""`, then `a` and `ab`, then `b`, then `c`, `ca`, `cab` and `cb`. After `a`, the character `c` is skipped because its position is before `start`.

Each subsequence appears exactly once. The characters are different, so a subsequence fixes its positions, and those positions fix one path in the tree.

There is a second method without a sort of the results, and it is shorter. Read `s` from right to left and keep the sorted list for the suffix. A new character `c` is not in the suffix, so all results that start with `c` form one block. That block is `c` placed in front of every old item, and it is already sorted.

```python
from bisect import bisect_left

def by_insertion(s):
    result = [""]
    for c in reversed(s):
        cut = bisect_left(result, c)
        result[cut:cut] = [c + item for item in result]
    return result
```

I checked this function against `sorted_subsets` on random strings. It also runs in $O(n \cdot 2^n)$, but it must hold the whole list.

**Why it is optimal:** The result has $2^n$ strings. Each character appears in exactly half of them, so the total length is $n \cdot 2^{n-1}$ characters. A method that writes out every string must write that many characters, which gives $\Omega(n \cdot 2^n)$ for $n \ge 1$. The walk matches this bound. Form 2 drops only the empty string, so its output has the same number of characters. The bound does not cover a compact form of the result, such as a tree with shared prefixes.

**Complexity:** Take $n \ge 1$. Every visit records one result, so there are $2^n$ visits. Each visit scans `order` in $O(n)$ and builds a string of at most $n$ characters.

- **Time:** $O(n \cdot 2^n)$. The first sort of the positions adds only $O(n \log n)$.
- **Space:** The result takes $O(n \cdot 2^n)$. The recursion goes at most $n + 1$ levels deep, and its open prefixes hold $O(n^2)$ characters.
- **Form 2:** `buildSubsequences` runs the same walk and then copies the list without its first item, which adds $O(2^n)$. The bounds stay the same. At $n = 16$ it returns $2^{16} - 1 = 65{,}535$ strings with 524,288 characters in total. No method can return that many strings in polynomial time, so I state the cost in terms of the output size.

**Variants:**

1. **One at a time:** `iter_sorted_subsets` runs the same walk with an explicit stack. It keeps one shared path and one small frame per open prefix, so it uses $O(n)$ extra space. The full run still costs $O(n \cdot 2^n)$. One step can take $O(n^2)$ when many frames close together, but the average step takes $O(n)$. The stack also avoids Python's default recursion limit of 1000 on long strings.
2. **Repeated characters:** `sorted_unique_subsets` branches on characters instead of positions. For each different character, it takes the first copy at or after `start`. Any subsequence can be matched this way from left to right, and the match is unique, so nothing is lost or repeated. With $U$ different results and $\sigma$ different characters, the time is $O(nU + n^2 + n\sigma \log \sigma)$.
3. **Jump to one position:** `kth_subset` counts instead of listing. A prefix whose last character sits at position $j$ starts exactly $2^{n-j-1}$ results. Step over the current prefix, then skip whole blocks until `k` falls inside one. This takes $O(n^2)$ steps and $O(n)$ space. For long strings the counts are integers of up to $n$ bits, so each step is then no longer constant time.

**Follow-ups:**

1. **Results already in order:** Yes. Both methods above do it. I would explain the preorder walk first, because it also leads to the generator and to the k-th result.
2. **Repeated characters:** Two choices of positions can now give the same string, so I first ask whether each string should appear once. If so, I use variant 2, and for form 2 I drop its first item, the empty string. Adding everything to a set and sorting also works, but it still does the work for all $2^n$ choices. On 20 copies of `a`, variant 2 makes only 21 visits. If each choice of positions must appear, the list keeps $2^n$ items and equal strings stand side by side. The brute force with its final sort still works there. The walk over positions does not, because on `"aba"` it lists the second `"a"` after `"aba"`.
3. **Output size:** There are $2^n$ strings with $n \cdot 2^{n-1}$ characters. For $n = 20$ that is 1,048,576 strings and 10,485,760 characters. No method that writes them all can beat that amount of work.
4. **Result larger than memory:** Use the generator and write each line as it comes. The work can also be split. Workers take different first characters, and their files join in character order after the empty string. The blocks have very different sizes, because a first character at position $j$ gives $2^{n-j-1}$ results. Split the large blocks again by the second character.
5. **k-th result and index:** Variant 3 finds the k-th result. For the index of a result `t`, walk through its characters. For a character at position $p$, add 1 for the prefix that we leave. Then add $2^{n-j-1}$ for every position $j \ge$ `start` with $s_j < s_p$, and set `start` to $p + 1$. With repeated characters, replace the powers of two by counts of different subsequences, computed from right to left.
6. **Only length m:** Run the same walk and record a prefix only when it has $m$ characters. Skip a position when fewer characters remain than are still needed. Then every branch reaches a result, so the walk makes at most $m \binom{n}{m} + 1$ visits.
7. **Custom alphabet:** Sort the positions by the rank of their character in the new alphabet. Nothing else changes, because the walk only reads `order`.
8. **Bit masks:** A loop from 0 to $2^n - 1$ is short and easy to get right, but it needs the final sort, so its time bound is that of the brute force. In the usual form, bit 0 stands for the first character. The masks 1, 2 and 3 then give $s_0$, $s_1$ and $s_0 s_1$. Sorted order would need $s_0 < s_1$ for the first pair and $s_1 < s_0$ for the second pair, so this order is wrong for every string of two or more characters. The onsite report claims that a mask loop cannot give sorted order, and that is right for this form. When the top bit stands for the first character, the order is right exactly when the characters go down, as in `"cba"`.

The onsite report recommends an exercise for this problem. Code the mask loop and the take-or-skip recursion yourself, run both on `"zxy"`, and see how each order differs from the sorted one. I checked the statements below on every ordering of up to six letters.

```python
def by_masks(s):
    return ["".join(c for i, c in enumerate(s) if mask >> i & 1)
            for mask in range(1, 1 << len(s))]

def by_take_or_skip(s):
    result = []
    def visit(prefix, position):
        if position == len(s):
            return
        result.append(prefix + s[position])        # take it, and record at once
        visit(prefix + s[position], position + 1)
        visit(prefix, position + 1)                # skip it
    visit("", 0)
    return result
```

| Order for `"zxy"` | Result |
|---|---|
| Sorted | `x, xy, y, z, zx, zxy, zy` |
| `by_masks` | `z, x, zx, y, zy, xy, zxy` |
| `by_take_or_skip` | `z, zx, zxy, zy, x, xy, y` |

`by_take_or_skip` records a string as soon as it takes a character. Another common version records only after the choice for the last character. With the take branch first, that version puts `"xyz"` before `"xy"`. It is therefore unsorted for every string of two or more characters, even when the letters go up.

**Pitfalls:**

- Sorting the characters of `s` first gives wrong answers. For `"cab"` it would produce `ac`, which is not a subsequence.
- Recording a prefix after its extensions puts `abc` before `ab`.
- A search that follows the input order, such as `by_take_or_skip` above, gives sorted results only for a string whose letters go up. The reported example `"xyz"` is such a string, so it hides this mistake. Add a test with `"zxy"`.
- Leaving out the empty string breaks form 1, and including it breaks form 2. Say which form you are writing.
- The next call must start at `position + 1`. With `start + 1`, the walk can reuse earlier positions.
- Printing with `print("\n".join(result))` does print the blank first line. A step that strips the text afterwards removes it.
- Appending the shared path list itself stores one list many times. Join it into a string first.
- In the onsite round this problem came second, after Valid Parentheses. Finish the first one quickly, because this one needs most of the time.

**How to say it in the interview:**

1. "I want to confirm three things. The characters are different, the order is by code point, and the empty string is included."
2. "The direct way is to take or skip each character and then sort. That takes at most $O(n^2 \cdot 2^n)$ time. I can write it now, or I can avoid the sort."
3. "Sorted order is the preorder walk of a prefix tree. I record a prefix first, and then I extend it with the smallest usable character."
4. Write the walk, and trace `"cab"` or `"zxy"` aloud. Both are unsorted, so they show why the walk needs `order`. In `"cab"`, point out where `c` is skipped after `a`.
5. "The output alone has $n \cdot 2^{n-1}$ characters, so $O(n \cdot 2^n)$ is the best possible for a full listing."
6. "I can turn this into a generator, handle repeated characters, or jump to the k-th result. Is one of these what you had in mind?" This question matters, because one candidate felt that the interviewer wanted a different solution.
