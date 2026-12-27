# a124: Valid Palindrome, solution

Only the title was available in the source. The statement, examples, variants and follow-ups are the standard form plus my own additions.

**Clarifying questions:**

- Which characters count? I assume the ASCII letters and digits, and I skip the rest.
- Does letter case matter? I assume that it does not.
- What should text with no letters or digits return? I assume `True`.
- Can the text contain accents or other scripts? I assume that the base version skips them, and I handle them in a variant.
- How long can the text be, and is extra memory a concern?

**Brute force:** Build a cleaned list of lowercase letters and digits, reverse it, and compare the two. This takes $O(n)$ time and $O(n)$ extra memory for a string of length $n$. It is short and correct, so it is a good first answer and a good test oracle.

**Optimal approach:** Use two pointers, one at each end of the original string.

1. If the left character does not count, move the left pointer one step right.
2. Otherwise, if the right character does not count, move the right pointer one step left.
3. Otherwise compare the two characters in lowercase. If they differ, return `False`. If they match, move both pointers inward.
4. Stop when the pointers meet or cross, and return `True`.

The key insight is that a palindrome only needs matching pairs: first with last, second with second to last, and so on. The two pointers find these pairs directly in the original string, so the cleaned copy is not needed. Each step skips one useless character or settles one pair.

**Why it is optimal:** Take $n$ copies of the letter `a` with $n$ even, where the answer is `True`. Suppose a deterministic algorithm answers without reading some position. Change that position to `b`. The algorithm sees the same characters and still answers `True`, but the correct answer is now `False`. It must therefore read all $n$ characters on this input, so the worst case is $\Omega(n)$ time. The two pointers match this bound and use a constant number of variables.

**Complexity:** Each loop step moves at least one pointer inward, so there are at most $n$ steps. The time is $O(n)$ and the extra memory is $O(1)$. An early mismatch returns sooner.

**Variants:**

1. **One removal allowed:** Run the same scan until the first mismatch at positions $l$ and $r$. Then check whether the text between $l+1$ and $r$ is a palindrome, or the text between $l$ and $r-1$. The time is $O(n)$, because there are at most three linear scans, and the extra memory is $O(1)$.

   These two choices are enough. Write the counted characters as $t$, and suppose that removing position $d$ gives a palindrome. There are two cases:
   - If $l < d < r$, then $t_l$ and $t_r$ are still paired with each other, and they differ. This is a contradiction.
   - If $d < l$, the characters after $d$ shift by one place. The new pairs then require $t_{p+1} = t_p$ for every $p$ from $d$ to $l-1$, because the original outer pairs already matched. Positions $d$ to $l$ hold one repeated character, so removing $d$ gives the same string as removing $l$. The case $d > r$ is the mirror image.

2. **International text:** Normalize to NFC, which joins a letter and its accent when a joined form exists. Apply `casefold`, normalize again, and keep the characters that `isalnum` accepts. The first normalization puts several marks on one letter into a standard order before folding. The second normalization is needed because folding can split a letter, such as U+0390, into a base letter and marks. The time is $O(n)$ for ordinary text and the extra memory is $O(n)$. Full folding can change the length (`ß` becomes `ss`), so the code builds the folded list first.

**Follow-ups:**

1. **How much memory, and can you reduce it?** The cleaned copy uses $O(n)$ memory. The two pointers reduce it to $O(1)$, because they read the original string in place.
2. **What if the text is a stream that you can read only once?** An exact deterministic answer needs linear memory. Two different prefixes of length $m$ must leave different memory states. If they shared a state, I could send the reverse of the first prefix, and the algorithm would give one answer to a palindrome and a non-palindrome. There are at least $2^m$ prefixes, so $m$ bits are needed. If a small error is acceptable, I keep a forward and a backward polynomial hash modulo a large prime $p$ with a random base. A palindrome always gives equal hashes. A non-palindrome with $n$ counted characters gives equal hashes with probability at most $(n-1)/p$, because a nonzero polynomial of degree at most $n-1$ has at most $n-1$ roots.
3. **What if the text is a huge file?** I read one block from the front and one block from the back, and I run the same scan over the two buffers. The memory is two blocks. For UTF-8 text, the backward reader must not split a character at a block boundary.
4. **What if up to $k$ characters can be removed?** The answer is yes when the counted length minus the longest palindromic subsequence is at most $k$. The full table takes $O(n^2)$ time. Only pairs of positions whose sum is within $k$ of $n-1$ can matter, so a banded table takes $O(nk)$ time. Trying both sides at every mismatch is simpler, but it takes $O(2^k n)$ time.
5. **How would you test it?** I test the empty string, text with only punctuation, one character, odd and even counts, mixed case, digits next to letters, and a mismatch in the innermost pair. I then compare random short strings with the reversed-copy version. A small alphabet makes both answers common.

**Pitfalls:**

- Skipping characters with inner loops that have no bounds check runs off the end on text such as `" .,!"`. This code skips one character per step under a single `left < right` test.
- Comparing characters by a code difference of 32 is wrong. The characters `0` and `P` have codes 48 and 80, so that test calls `"0P"` a palindrome.
- `str.isalnum` alone accepts accented letters and non-ASCII digits. The base code also requires `isascii`.
- Lowercasing before the filter changes the result for the Kelvin sign, which becomes an ordinary `k`.
- `str.isalpha` drops the digits, and an underscore does not count as a letter. The regular expression class `\w` keeps the underscore.
- In the first variant, trying only one side at the mismatch fails on inputs such as `"cuucu"` or `"ucuuc"`.

**How to say it in the interview:**

1. "I will confirm the rules first. Only ASCII letters and digits count, case is ignored, and an empty result is a palindrome."
2. "The simple version cleans the string and compares it with its reverse. It takes linear time and linear memory."
3. "I can avoid the copy. I put one pointer at each end, skip characters that do not count, and compare the rest in lowercase."
4. "Each step moves a pointer inward, so this takes linear time and constant memory. Any correct algorithm has to read the whole string in the worst case."
5. "I will trace `1a2, A1`. The pairs are 1 with 1 and a with A, and the pointers meet at 2, so the answer is true. I will also trace a string with only punctuation."
6. "If one removal is allowed, I continue from the first mismatch and try skipping the left or the right character once."
