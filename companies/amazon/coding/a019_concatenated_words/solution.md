# Solution: a019 Concatenated words that return the actual splits

**Clarifying questions:**

- Can you give me one worked example with its expected output? This settles most of the points below.
- Must every part come from the list, or is there a separate dictionary?
- May a part appear twice in one split? If not, does a word that is listed twice count as two copies?
- Is there a limit on the number of parts? Would you like exactly two?
- Do you want all splits of a word, or is one enough? This choice changes the cost the most.
- How long can the words be, and which characters can they hold?

**Brute force:** A word of length $L$ has $L-1$ places to cut. Try all $2^{L-1}-1$ non-empty sets of cuts, and keep a set when every part is in a hash set of the list. Checking one set takes $O(L)$ character work, so one word costs $O(2^{L} \cdot L)$.

Backtracking with a hash set is better on most inputs, because it stops when a part is missing. It can still repeat work. Take the parts `a` and `aa` and the word `aaa...ab`. Many different ways of cutting the front reach the same position, and each one learns again that the tail cannot be covered. The number of calls grows like the Fibonacci numbers, and the answer is empty.

**Optimal approach:** There are two different kinds of wasted work, and each one needs its own fix.

1. **Dead prefixes:** Put all words into a trie, which is a tree where each edge is one letter. From a start position, walk down the trie one letter at a time. The walk finds every part that starts there, and it stops at the first letter that no word continues with.
2. **Dead tails:** Work through the start positions from right to left. For each one, store `cuts[start]`, which holds the ends `end` where `word[start:end]` is a part and `word[end:]` can itself be finished. Also store `fewest[start]`, the smallest number of parts that covers the rest of the word.

The key insight is that the trie alone does not remove the exponential waste. The right-to-left pass does. After that pass, every cut that the search follows leads to at least one real split.

Next, run a depth-first search from position 0 through the stored cuts and carry the path along. When the path reaches the end of the word, output its parts. Two details complete the method:

- The cut from 0 to the end of the word is skipped, because a word alone is not a combination. This also means that the word can stay in the trie while it is checked, since every other part is shorter than the word.
- With a limit on the number of parts, follow a cut only when the parts chosen so far, plus one for the part that ends at this cut, plus `fewest[end]` fit in the limit. The search still never enters a dead branch.

**Trace of one split:** Take `snowballfight` (length 13) with the list from Example 1.

| Start | `cuts[start]` | `fewest[start]` | Reason |
|---|---|---|---|
| 8 | `[13]` | 1 | `fight` reaches the end |
| 4 | `[8, 13]` | 1 | `ball` reaches 8, and `ballfight` reaches the end |
| 0 | `[4, 8]` | 2 | `snow` reaches 4 and `snowball` reaches 8, while the whole word is skipped |

All other starts have no cuts. The search follows 0, 4, 8, 13, then 0, 4, 13, then 0, 8, 13. These three paths are the three splits, in the required order.

**Why it is optimal:** Any correct program must write its output. If the list holds `a`, `aa`, and so on up to $L$ letters, then every set of cuts is valid, and the longest word has $2^{L-1}-1$ splits. So no method that lists all splits can be polynomial in $L$ in the worst case. The useful measure is the cost per split. Writing one split takes $L$ characters, and with no part limit the search spends $O(L)$ per split, so the listing step matches the output size up to a constant factor. I do not claim that the $O(L \cdot \min(L, M))$ planning step is a lower bound.

**Complexity:** Let $W$ be the total number of characters in the list, $L$ the length of the word being checked, $M$ the longest part, and $S$ the number of splits of that word. Dictionary lookups are expected $O(1)$.

| Step | Time | Extra space |
|---|---|---|
| Build the trie, once | $O(W)$ | $O(W)$ |
| Plan one word | $O(L \cdot \min(L, M))$ | $O(L \cdot \min(L, M))$ |
| List all splits of one word | $O(S \cdot L)$ | $O(L)$ beyond the plan and the output |
| List with `max_parts` | $O(S \cdot L \cdot \min(L, M))$ | the same |

The last row is larger because the search may look at cuts that the limit rules out before it finds one that fits.

**Variants:**

1. **Exactly two words (`two_word_splits`):** Put the list in a hash set and try each of the $L-1$ cut points. Slicing and hashing cost $O(L)$ per cut, so one word costs $O(L^2)$ character work. No trie or search is needed, and this is the version to write first when the scope is narrowed.
2. **No reuse (`concatenated_words_without_reuse`):** Keep a count of copies for each word. Take a copy when the search goes down and give it back when the search returns. The plan still removes tails that cannot be covered at all. However, a branch may now fail because a copy has run out, so the $O(S \cdot L)$ bound no longer holds and the worst case is exponential in $L$.
3. **Separate dictionary (`splits_from_dictionary`):** Build the trie from the dictionary and check each target against it. Nothing else changes.
4. **One split only (`first_splits`):** Take the first path of the search. The plan already guarantees that it succeeds, so the cost is the plan plus $O(L)$.
5. **Count only (`count_splits`):** Let `ways[end of word]` be 1, and let `ways[start]` be the sum of `ways[end]` over the stored cuts. This takes $O(L \cdot \min(L, M))$ additions, even when the count is close to $2^{L-1}$.

**Follow-ups:**

1. **Cost of the first idea:** Plain backtracking with a set is exponential in $L$, even when the answer is empty, as the word `aaa...ab` shows. Remembering which positions cannot be finished brings the yes or no question down to $O(L^2)$ set lookups. Each lookup slices and hashes up to $L$ characters, so that is $O(L^3)$ character work.
2. **What the trie saves:** It extends a prefix by one letter in $O(1)$, so all parts from one start cost $O(\min(L, M))$ steps in total. It also stops as soon as no word shares the prefix. It does not stop repeated work on the same tail, so I still need the right-to-left pass. The price is memory, because each trie node is a separate object.
3. **Three-minute version:** Use the talk track at the end of this file and the trace table above. State the worst case as "polynomial planning, then time proportional to the output, and the output can be exponential".
4. **Too many splits to hold:** Return an iterator, as `iter_splits` does. It keeps only the plan and one path in memory. Every branch leads to a split, so the wait between two results is also bounded by $O(L \cdot \min(L, M))$. I would call `count_splits` first to tell the caller how large the full answer is.
5. **New words keep arriving:** Insert the new word into the trie and plan it against the current trie. The new word can also create new splits for older words, but only for longer words that contain it. An index from short letter groups to words finds those candidates, and I re-plan only them. For a removal, unset the end mark in the trie and re-plan the same kind of candidates.
6. **The list does not fit on one machine:** If the parts fit in memory, send the trie to every worker and divide the words to be checked. If they do not fit, divide the parts by hash. Each target sends its substrings of length up to $M$ to the matching shard, and the shard returns the `(start, end)` pairs that are real parts. The pairs are grouped by target, and the same right-to-left pass runs locally. The cost is up to $L \cdot \min(L, M)$ messages per target, so I would first filter with a compact approximate set such as a Bloom filter.

**Pitfalls:**

- Many candidates code the yes or no version and then cannot recover the splits. Carry the path from the start.
- The whole word is in the trie, so a missing check reports every word as its own split.
- An empty string in the list matches everywhere and makes a naive search loop forever.
- A trie does not make the search polynomial by itself. Do not claim that it does.
- A cache that stores the full list of splits for each tail is correct, but it can hold an exponential number of lists for tails that the final answer does not need. Store cuts instead.
- Recursion goes one level deeper for each part. A word with 2,000 one-letter parts passes Python's default limit of 1,000, so the code uses an explicit stack.
- Sorting the list by length and adding words as you go also works. Words of equal length cannot build each other, so their order does not matter. It is not needed here.

**How to say it in the interview:**

1. "Let me fix the rules with one example. For `snowballfight` I would return `snow ball fight`, `snow ballfight` and `snowball fight`. Is that right, may parts repeat, and is there a limit on the number of parts?"
2. "If you want exactly two parts, I put the words in a set and try each cut point. That is a short solution, and I can write it first."
3. "For any number of parts, plain backtracking can be exponential even when there is no answer. I see two causes, which are dead prefixes and dead tails."
4. "A trie stops dead prefixes. A right-to-left pass over the positions removes dead tails, and it stores the cuts that can still reach the end."
5. "Then a depth-first search over those cuts carries the path. Every branch ends in a real split, so the time is proportional to the output after an $O(L^2)$ plan."
6. "The output itself can have $2^{L-1}-1$ splits, so for large cases I would return an iterator, one split, or only the count. Let me trace `snowballfight` by hand."
