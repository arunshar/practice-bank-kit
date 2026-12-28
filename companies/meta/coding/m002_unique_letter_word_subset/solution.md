# m002 solution: Choose words with no repeated letters

**Clarifying questions:**

1. Do you want the words themselves, or only the total? The reports show both, so I return the words and derive the total.
2. Does "overlap" mean that two words share any letter? I assume yes.
3. Is a word with a repeated letter, such as `noon`, unusable? The card says yes.
4. Are the words only lowercase `a` to `z`? The fast method depends on a small fixed alphabet.
5. Is any best selection fine when several tie? I assume yes.
6. How long is the longest list, and does part 4 need a proven optimum?
7. Is there a given alphabet? If so, do other characters still cause conflicts, and may a word repeat a character?

**Part 1, the repair:** We wrote the practice starter in question.md, because the source does not show the real one. It has three faults.

- The stop test uses `len(words) - 1`, so the last word is never considered. For `["ab"]` it returns 0. The test must be `i == len(words)`.
- The code compares a word only with earlier words, so it accepts `noon`. For `["noon", "at", "x"]` it returns 6, and the right answer is 3. The fix also requires `len(set(word)) == len(word)`.
- An empty list never meets the stop test, so the recursion runs until Python raises RecursionError. The corrected stop test fixes this case too.

`covered_letters` is a small checker for any selection. I write it first, because it tests every later part.

**Brute force:** Try every subset and keep the longest one with no repeated letter. That costs $O(2^n \cdot L)$ time for $n$ words, where $L$ is the total input length. For 12 words there are 4,096 subsets. `best_subset_small` extends only valid selections, so it visits at most $2^n$ of them and scans at most $n$ words from each. Its bound is $O(n \cdot 2^n)$. The tests use a separate brute force for the alphabet variant, with the same $2^n$ subsets.

**Optimal approach:** The key insight is to branch on letters, because there are only 26 letters while there may be 50,000 words.

1. **Clean the list:** Turn each word into a 26-bit mask. Drop words that repeat a letter. Keep one word per mask, because anagrams are interchangeable.
2. **Pick a pivot:** Rank the letters once, from the rarest to the most common in the cleaned list. At each step, take the first letter in that order that the remaining words can still cover. In any solution, either exactly one chosen word holds this letter, or the letter stays uncovered. Try each word that holds it, and then try leaving it uncovered.
3. **Shrink the list:** After choosing a word, keep only the words that share no letter with it. The list gets short quickly.
4. **Count the target down:** Ask whether 26 letters are reachable, then 25, and so on. The first target that works is the best total.
5. **Remember failures:** Two different choices can leave the same usable letters. Store the smallest target that failed for that letter set, and skip the repeat.
6. **Bound each branch:** Stop when even an optimistic total misses the target. Two bounds help.
   - The total must be a sum of real word lengths. If every word has 5 letters, 26 cannot be reached and 25 is the limit.
   - Suppose every word uses at least $s$ letters of a set $S$. If $f$ letters of $S$ are free, at most $\lfloor f/s \rfloor$ more words fit. This matters when all words compete for five vowels.

**Why it is optimal:**

- **The search is complete:** The two pivot cases cover every valid selection, so no selection is lost.
- **The memory is safe:** At any call, the candidates are exactly the input words that avoid the removed letters. These are the same words as all input words inside the current letter set. A failure therefore depends only on that set and the target.
- **The bounds are safe:** Each bound is at least the true best, so a cut branch cannot reach the target.
- **The first success is best:** Every larger target has already failed or is above the bound.
- **General hardness:** With an unbounded alphabet the problem is NP-hard. Take exact cover by 3-sets, treat each element as a letter and each triple as a word. The best total equals the number of elements exactly when an exact cover exists. A polynomial method for any alphabet would therefore give P = NP. The fixed alphabet of 26 is what bounds the state count.
- **With a given alphabet:** The same two cases hold for a pivot taken from the alphabet. A word with no alphabet character can be dropped, because removing it from a selection keeps the selection valid and keeps its value.
- **Reading cost:** Every word must be read, because an unread word could be the only usable one.

**Complexity:** Let $N$ be the number of distinct usable masks, let $n$ be the number of words and let $L$ be their total length. Every method first checks all the words and builds their masks, which costs another $O(n + L)$ time. The table leaves out this cost, and it can dominate when duplicates make $N$ small.

| Method | Worst-case time | Extra space |
|---|---|---|
| `best_subset_small` | $O(n \cdot 2^n)$ | $O(n)$ |
| `best_subset_medium` | $O(N \cdot 2^N)$, with pruning in practice | $O(N)$ |
| Plain dynamic program over masks | $O(N \cdot 2^{26})$ | $O(2^{26})$ |
| `best_subset_large` | at most $26 \cdot 2^{26}$ expansions, each $O(N^2)$ | $O(2^{26} + N)$ |

The last bound is loose. Each letter set is expanded again only for a strictly smaller target, which gives the factor 26. The $N^2$ comes from filtering the list once per pivot word. The recursion removes at least one letter per level, so its depth is at most 27.

These are single timings on one laptop with Python 3.14. They were taken before `best_subset_large` moved its search into a helper shared with the alphabet variant, and they were not repeated.

| Input | Best total | Time |
|---|---|---|
| 10,000 random dictionary words | 23 | 0.06 s |
| 50,000 random dictionary words | 26 | 0.18 s |
| 210,773 dictionary words | 26 | 0.31 s |
| 205,124 dictionary words with 5 or more letters | 23 | 7.01 s |
| 30,000 random strings with 1 or 2 vowels and 1 to 3 consonants | not finished | over 60 s |

The last row is a real weak spot. Many near-solutions exist there, and the bounds are too loose to reject them. I would say this in the interview and offer the step-limited version.

**Variants:**

- **Size only:** `max_total_length` adds the lengths of the chosen words.
- **Text input:** `answer_from_text` checks the count and returns the total as text. It compares against the ten ASCII digits, because `str.isdigit` also accepts other digits.
- **Non-overlapping words:** This is the same problem once "overlap" means a shared letter.
- **Given alphabet:** `max_alphabet_coverage` gives each alphabet character a low bit. Every other character gets a higher bit, so it causes conflicts but adds no value. The value of a word is the bit count of `mask & counted`. The search picks pivots only from the alphabet, so the depth stays at most 27 even with thousands of outside characters. `max_coverage_from_text` reads the three-line form. With $k \le 26$ alphabet characters and $N$ usable masks, the search expands a remaining character set once per strictly smaller target. It is exponential in the worst case, and outside characters can raise the number of distinct sets above $2^k$. Each outside character also takes its own bit, so a mask can span many machine words. An AND or an OR then takes time in proportion to the mask length.
- **Partial answer:** `best_subset_with_limit` returns the best valid selection found so far and says whether it is proven optimal. On the hard 30,000-string input, one million steps took 0.13 s and reached only 14 letters. Its result is valid, but it can be far from the best.

`best_subset_medium` is the same search without a limit. It sorts long words first and stops when the current total plus every letter that later words could add cannot beat the best. It solved 200 random dictionary words in under 0.01 s. It needed 4.11 s on the 105 pairs of one vowel and one consonant, because its bound does not see that vowels are scarce.

**Follow-ups:**

1. **Why a bitmask helps:** A word becomes one integer. The conflict test is one AND, adding a word is one OR, and the total is a bit count. The mask is also a small dictionary key, so the search can recognize a state that it has seen.
2. **Why self-conflicting words can go:** Any selection that contains `noon` already repeats a letter. No other choice can repair it, so removing the word loses no valid answer.
3. **State and transition:** The state is the set of used letters, and the value is one selection that produces it. For each word $w$ and each known state $m$ with $m \mathbin{\&} w = 0$, add the state $m \mathbin{|} w$. The total of a state is its bit count. The best state is the one with the most bits. Loop over a snapshot of the states, so that one word is not combined with states that it just created.
4. **Worst case and pruned cost:** The plain dynamic program costs $O(N \cdot 2^{26})$, and $2^{26}$ is 67,108,864 states. That is too much for Python with a long list. Branching on the rarest letter visits far fewer states on dictionary words, as the timings show. The worst case stays exponential in the alphabet size.
5. **Directing the assistant:** I ask for one helper at a time and name the design up front: a 26-bit mask, dropped self-conflicts and one word per mask. I read each piece and run small cases that I solved by hand. I also compare it with brute force on random short lists before I optimize anything.
6. **If the large case does not finish:** I return the best valid selection and say plainly that it is not proven optimal. I also give the upper bound, so the interviewer can see the largest possible gap.

7. **Outside characters in the alphabet variant:** I say that the rule names any shared character, so `ax` and `bx` conflict. Each outside character needs its own bit, and only alphabet bits add value. If the interviewer says that outside characters should be ignored, I delete them from every word first and reuse the base search. If repeats inside a word are allowed, I also keep only one copy of each letter in each word. Otherwise the base search drops a word such as `aab`.
8. **Repeats inside a word:** If such words are not allowed, I filter them out with `len(set(word)) != len(word)`, which is what `drop_repeats=True` does. If they are allowed, the mask already counts each character once.

**Pitfalls:**

- Taking the longest word first can fail. For `abcd, aef, bgh, cij`, that choice gives 4 letters and the best total is 9.
- Every letter does not have to be covered. A search without the "leave it uncovered" case fails on `ab, acd`. The rarest letter is `b`, so it returns 2 letters, and the best total is 3.
- Using `set(word)` too early hides repeated letters.
- In the alphabet variant, removing outside characters before the conflict test changes the answer. For `ax, bx` over `ab`, it gives 2, and the stated rule gives 1.
- In the alphabet variant, the value of a word is not the bit count of its whole mask.
- A cap of 26 is not enough as a bound. With 5-letter words, the search would waste time trying to reach 26.
- The scarce-letter bound needs a default. My first draft had none, and it returned nothing on lists that mixed very short and very long words. The set of all letters works as the default.
- Optimizing before checking correctness is risky. One report describes a rejection after a bug in assistant code surfaced in the last 10 minutes.
- `int.bit_count` needs Python 3.10 or later. Use `bin(mask).count("1")` on older versions.

**Reported round notes:**

- A November 2026 E6 phone screen is linked to the alphabet form, which asks only for the number. The result is not stated.
- The closest public warm-up is LeetCode 1239. One card also lists Maximum Score Words Formed by Letters as a related problem.
- The assistant tends to write a long search that uses Python sets. Ask for the 26-bit mask and for dropped self-conflicts in the first prompt.
- One interviewer wanted a specific optimization and turned down other ideas. Be ready to change direction when you hear a strong hint.
- The hidden large case decides many rounds, so practice with a very large list.

**How to say it in the interview:**

1. "I will confirm the contract first. No letter repeats anywhere, I return the words, and any best selection is fine."
2. "I will fix the starter with three tiny tests: an empty list, one word, and a word with a repeated letter."
3. "For 12 words I extend valid selections with a letter mask. This version is my reference for later tests."
4. "For 200 words I remove duplicates, sort long words first, and stop when the letters still available cannot beat the best."
5. "For a long list I branch on the rarest letter, because the alphabet is small and the list is not. I count the target down from the bound and remember failed letter sets."
6. "I compare all versions on random lists and run a deliberately large input. Then I state the worst case and what I would return if time runs out."
