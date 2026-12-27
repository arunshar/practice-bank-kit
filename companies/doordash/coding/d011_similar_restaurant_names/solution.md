# d011: Similar restaurant names, solution

**Clarifying questions:**

1. Does `k = 2` mean two swaps, or two changed positions? The two readings disagree on `"abc"` and `"bca"`, so I settle this first. I use two positions, which is one swap.
2. Are equal names similar? I say yes, because the rule says "at most".
3. Can the names have different lengths? I return `False`, because a swap keeps the length.
4. Do case, spaces and punctuation matter? I compare exactly and offer normalization as a separate step.
5. Must the two positions be neighbors? I assume that any two positions may be swapped.

**Brute force:** Compare the names, then try every pair of positions in `first`, swap them and compare again. There are $n(n-1)/2$ pairs and each comparison costs up to $O(n)$. The total is $O(n^3)$ time and $O(n)$ space.

**Optimal approach:** Look only at the positions where the names differ. One swap changes at most two positions, so three or more mismatches mean `False`. Zero mismatches mean `True`. One mismatch means `False`, because a swap of two different characters changes two positions.

The remaining case has two mismatches at positions $i$ and $j$. Exactly one swap could help, and it must exchange $i$ and $j$. It works when `first[i] == second[j]` and `first[j] == second[i]`. The code keeps the first mismatch as a pair and checks that the second mismatch is the same pair reversed.

**Related problem:** The source points to Buddy Strings (LeetCode 859) for one swap. That problem requires exactly one swap, so equal names need the extra check in follow-up 2.

**Why it is optimal:** Take two equal names, where the right answer is `True`. Suppose an algorithm answers without reading some character of `second`. Change that character to one that appears nowhere in `first`. The algorithm sees the same input and still answers `True`, but the right answer is now `False`. The same argument covers `first`. A correct algorithm must therefore read all $2n$ characters of equal names, so $\Omega(n)$ time is needed in the worst case.

**Complexity:** The scan takes $O(n)$ time and $O(1)$ extra space. It stops early at the first mismatch that cannot be repaired.

**Variants:**

1. **General k-anagram form:** Count the characters of both names. For each character, take how many extra copies `first` holds, and add up these extras. Each extra copy must be changed, and one change removes at most one extra. The lengths are equal, so the extras match the shortages in number and each change can fix one of each. The answer is `True` when the sum is at most $k$. This takes $O(n)$ time and $O(\sigma)$ space, where $\sigma$ is the number of distinct characters. The reported hashmap tag fits this form.
2. **At most `k` swaps:** This form is much harder than the first one, because repeated letters give a choice of partner. The source suggests an anagram check plus a halved mismatch count, and that gives wrong answers here.
   - **Model:** Each mismatch is an arrow from the character present to the character wanted. When the names are anagrams, the arrows split into closed cycles. A cycle with $c$ arrows costs $c - 1$ swaps, so the fewest swaps come from the split with the most cycles.
   - **Why the cost is exact:** Give each copy of a letter a fixed target position. This makes a permutation, and one swap raises its number of cycles by at most one. A permutation of $n$ positions with $q$ cycles therefore needs $n - q$ swaps. We then choose the assignment with the largest $q$.
   - **Matched positions:** They can stay in place. Cutting a position that is already right out of a longer cycle adds a cycle, so it never hurts.
   - **Opposite arrows:** Arrows $x \to y$ and $y \to x$ can be paired at once. If they lie in two cycles, pairing them leaves the other arrows as one closed cycle, so the count does not drop. If they lie in one cycle, the count does not drop either.
   - **Search:** Take any remaining arrow $x \to y$. In the best split it is followed by some arrow $y \to z$. One swap merges the two into $x \to z$. The code tries every distinct $z$ and remembers the fewest swaps for each state.
   - **Pruning:** With no opposite pairs left, every cycle has at least three arrows. The $m$ remaining arrows then need at least $m - \lfloor m/3 \rfloor$ swaps.
   - **Cost:** The setup takes $O(n)$ time plus the cost of sorting the remaining arrows. Let $r$ be the swaps left after the opposite pairs are removed. The pruning keeps $m \le 3r/2$, so the search visits at most about $(3r/2)^r$ states. The work is linear in the name length but exponential in $r$ in the worst case. Finding the fewest swaps for strings with repeated letters is known to be NP-hard in general. I state that as a known result and do not prove it here.
   - **All letters distinct:** There is no choice of partner, so counting the cycles gives the answer in $O(n)$ time.
3. **At most `k` changed positions:** Count the mismatches and compare the character counts. This takes $O(n)$ time and $O(\sigma)$ space. For $k = 2$ it equals the base problem, and the randomized test checks this.

The versions give different answers on the same input. The names `"abc"` and `"bca"` are 0-anagrams, need two swaps and differ in three positions.

**Follow-ups:**

1. **Own tests:** I would write a table of `(first, second, expected)` rows and loop over it with `assert`. The rows are `("taco", "taco", True)`, `("cafe", "cave", False)` for one wrong character, and `("abc", "bca", False)` for an anagram that needs two swaps. I would add `("taco", "toca", True)`, `("taco", "tacos", False)` and `("", "", True)`. I would say what each row protects against while I type it. The source advises writing this harness in under 5 minutes, because edge-case follow-ups take much of the round.
2. **Exactly one swap:** Only the answer for equal names can change. Swapping two equal characters leaves a name as it is, so equal names pass only when some character repeats. The check is `are_similar(first, second) and (first != second or len(set(first)) < len(first))`. So `"aab"` with itself is `True`, and `"abc"` with itself is `False`.
3. **Real names:** I would normalize before the check and leave the check itself alone. The steps are Unicode NFC, `casefold`, trimming, and joining repeated spaces. NFC matters because an accented letter can be stored as one or two code points. Removing accents or punctuation is a product decision, because it can merge two different restaurants. I would store the original name for display.
4. **One million names:** Comparing all pairs is about $5 \times 10^{11}$ checks. Similar names are anagrams, so I would index each name by its sorted characters. A lookup sorts the query, fetches one bucket and runs the linear check on each name in it. Building the index costs $O(L \log L)$ for a name of length $L$. Buckets should be small for real names, but I would measure the largest one. The k-anagram form does not share a key for $k > 0$, so it needs a different filter, such as length plus character counts.
5. **Return the swap:** Save the index with each mismatch and return the pair `(i, j)`. Return an empty result for equal names and a separate "not similar" value, so the caller can tell the two cases apart.
6. **Only neighbors may swap:** One swap is allowed when the two mismatches are at `i` and `i + 1`. For up to `k` neighbor swaps, match the copies of each letter from left to right and count the inversions of the target positions. A merge sort does this in $O(n \log n)$ time.
7. **Missing or extra letters:** Swaps keep the length, so they cannot model this. I would use edit distance with a transposition step (Damerau-Levenshtein) and a small limit $d$. Filling only a band around the diagonal costs $O(nd)$ time. For duplicate detection I would also use the address and phone number, because the name alone is weak evidence.

**Pitfalls:**

- Coding two swaps when the interviewer means two positions is the main risk. Confirm it with `"abc"` and `"bca"`.
- Comparing only sorted characters accepts every anagram, so `"abcd"` and `"badc"` would pass.
- Counting only mismatches accepts `"ab"` and `"bc"`, where characters were replaced.
- `zip` stops at the shorter name, so the length check must come first.
- For the literal `k`-swap form, half the mismatch count, rounded up, is only a lower bound. The source page claims that this count is enough when the names are anagrams, and that claim is wrong in general. Turning `"abcd"` into `"bcda"` has four mismatches and needs three swaps. The names `"abcbde"` and `"bcadeb"` have six mismatches and need four.
- Taking the first matching partner in the `k`-swap form can waste a swap when letters repeat.

**How to say it in the interview:**

1. "I want to confirm what `k = 2` means. I read it as one swap of any two positions, so `abc` and `bca` are not similar. Is that right?"
2. "Trying every swap works but costs cubic time. I only need the positions that differ."
3. "One swap touches two positions. So I accept zero mismatches, or two mismatches that mirror each other."
4. "I check the length, scan once and keep the first mismatch. That is linear time and constant space."
5. "I will test equal names, a swap of the two ends, one replaced letter, a three-letter rotation and different lengths."
6. "If you want the general k-anagram form, I would compare character counts. If you want `k` real swaps, repeated letters make it a search, and I can explain the cycle view."
