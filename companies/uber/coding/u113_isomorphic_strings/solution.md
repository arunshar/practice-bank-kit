# u113: solution

**Clarifying questions:**

- May two different characters of `s` share a replacement? No, the swap is one-to-one.
- May a character stay as it is? Yes, and that uses up this replacement.
- Are the lengths always equal? The source promises it. I return `False` otherwise.
- Which characters can appear? Any ASCII character can, so there are at most 128 different ones.
- Do I return only yes or no, or also the swap itself? Yes or no is enough here. The forward map is the swap, so I could return it at no extra cost.

**Brute force:** Compare every pair of positions. The strings match exactly when `s[i] == s[j]` and `t[i] == t[j]` have the same truth value for every pair. This takes $O(n^2)$ time for length $n$, which is about $1.25 \cdot 10^9$ pairs at the largest size. The tests use this rule as one of their reference answers.

**Optimal approach:** Read both strings together and remember the partner of each character in both directions.

1. Keep one map from characters of `s` to characters of `t`, and one map from `t` to `s`.
2. At each position, take the pair `(a, b)`.
3. If `a` already has a partner, it must be `b`. Otherwise store `b` as its partner.
4. If `b` already has a partner, it must be `a`. Otherwise store `a` as its partner.
5. Return `False` at the first conflict, and `True` after the last pair.

The key insight is that the rule has two halves. The forward map makes sure that one character never gets two replacements. The backward map makes sure that two characters never share one. With only the forward map, `ab` and `aa` would pass.

**The second build:** `is_isomorphic_alternative` stores, for each character, the last index at which it appeared. At every position, the last index of `s[i]` in `s` must equal the last index of `t[i]` in `t`. A character that has not appeared yet gets -1.

This check is correct for the following reason. If the strings match under a swap, both characters of a pair always appear at the same positions, so their last indexes agree. Now suppose that the strings do not match. Then some pair of positions $j < i$ has equal characters in one string and different characters in the other. Take the smallest such $i$, and say that `s[i] == s[j]` while `t[i] != t[j]`. Let $p \ge j$ be the last index of `s[i]` in `s` before $i$. If `t[i]` also had last index $p$, then `t[p] == t[i]`, so $p \ne j$. The positions $j$ and $p$ would then have equal characters in `s` and different ones in `t`, and both are smaller than $i$. That contradicts the choice of $i$. So the last indexes differ at $i$, and the check returns `False`.

**Why it is optimal:** A correct algorithm must read every character in the worst case. Let both strings be $n \ge 2$ copies of `a`, so the answer is `True`. Changing any single character to `b` makes the answer `False`. An algorithm that skips a character cannot tell these inputs apart, so $\Omega(n)$ time is needed. Both builds match this bound.

**Complexity:** Let $A$ be the number of different characters. The time of both builds is $O(n)$ on average with hash maps. The extra space is $O(\min(n, A))$, and $A$ is at most 128 for ASCII. With two arrays of 128 entries, the time is $O(n)$ in the worst case too.

**Variants:**

1. **Many words (`group_isomorphic`):** Give each word a shape that does not depend on its letters. Number the characters in the order of their first use, so `egg` and `foo` both become `(0, 1, 1)`. Two words have the same shape exactly when they are isomorphic, so the shape is a dictionary key. With $C$ characters in all words together and $w$ words, the time is $O(C + w)$ on average. The space is $O(C + w)$. Comparing every pair of words would need up to $O(w^2)$ comparisons.
2. **Letters and words (`matches_pattern`):** The same rule holds between characters and whole words. The code keeps one map from character to word and a set of the words that are in use. The set does the work of the backward map, because a new character may only take an unused word. The time is $O(n + C)$ on average for $n$ pattern characters and $C$ characters in the words. The extra space is $O(n)$ for references to words, because Python does not copy them.

**Follow-ups:**

1. **Symmetry:** Yes. A one-to-one replacement can be reversed, and the reversed rule turns `t` into `s`. The relation also holds from a string to itself, and it carries over from `s` to `t` to `u`. For this reason the groups in variant 1 are well defined, and comparing with any one member of a group is enough.
2. **Unicode:** The dictionary version works without a change, because Python compares code points. An array of 128 entries would not. Some visible characters consist of several code points, such as a letter with a separate accent. If the user means visible characters, normalize the text first and split it into those units.
3. **Larger than memory:** Both builds read the strings from left to right once, so two streams are enough. The memory holds only the maps, which are bounded by the alphabet. If one stream ends before the other, the lengths differ and the answer is `False`.
4. **Order does not matter:** Count the characters of each string, and sort the two lists of counts. The answer is yes exactly when the sorted lists are equal. Then the characters can be paired so that their counts agree, and the copies can be moved to the right places. This takes $O(n + A \log A)$ time.

**Pitfalls:**

- One map in one direction accepts `ab` and `aa`.
- Checking only that both strings have the same number of different characters accepts `aab` and `abb`, which do not match.
- In the second build, a default of 0 mixes up "not seen yet" with index 0. It then accepts `ab` and `aa`. Use -1, or store the index plus 1.
- Joining the numbers of a shape into plain digits is unsafe from the eleventh different character on, because 10 reads like 1 and 0. Keep a tuple, or use a separator.
- `zip` stops at the shorter string, so unequal lengths need their own check.
- `if b in forward.values()` scans the map at every step. It gives the right answer, but the cost grows with the alphabet.

**How to say it in the interview:**

1. "I will confirm the rule. One character gets one replacement, two characters never share one, and a character may stay the same."
2. "I could compare all pairs of positions, but that is quadratic."
3. "I read both strings together and keep the partner of each character in two maps, one per direction. Any conflict means no."
4. "I need both maps. With `ab` and `aa`, the forward map sees no problem, and the backward map finds that `a` is taken."
5. "This is linear time, and the space is bounded by the alphabet."
6. "I can also do it without partners, by comparing the last index at which each character of the pair appeared."
7. "I will test `egg` and `add`, `foo` and `bar`, `ab` and `aa` in both directions, and a conflict at the last position."
