# g128: Find the words that a swipe across a phone keyboard could spell

I use $n$ for the swipe length, $W$ for the number of words, $S$ for their total length, $T$ for the number of trie nodes below the root and $F$ for the number of words found. Each node is one distinct prefix, so $T \le S$.

**Clarifying questions:**

- Is the input one string of touched letters plus a list of words? I assume yes.
- May a word start in the middle of the swipe? The example with `sat` says yes.
- How does a doubled letter look in the swipe? Does the finger give one letter or two? I start with one swiped letter per typed letter, and I add sharing after that.
- Does the order of the result matter, and should each word appear once? I keep the list order and remove repeats.
- Is the word list fixed while many swipes arrive? This decides whether preparing the list is worth it.

**Brute force:** Check each word alone with two pointers. Walk through the swipe and move to the next letter of the word at each match. One word costs $O(n)$, so the list costs $O(Wn)$. This is short, correct and fast enough for a single swipe. It repeats the work for shared beginnings, such as `insert`, `inserts` and `inserted`.

**Optimal approach:** Put the words in a trie, so that each shared prefix is handled once. Then walk the trie and the swipe together.

1. Store the list of indexes of each letter in the swipe.
2. Start at the root with the first allowed index 0.
3. At a node, try every child letter. Find the earliest index of that letter that is still allowed, with binary search.
4. If there is no such index, drop the child and everything below it.
5. Otherwise continue from the child. The next allowed index is one after the match.
6. When a node ends a word, add the word to the result.

**The version the interviewer expects:** The page describes a depth-first search with two choices for each swiped letter. The search either takes the letter and moves to a trie child, or skips it.

```python
def search(node, i):                      # i is the next swiped letter
    if (node, i) in seen:
        return
    seen.add((node, i))
    if node.word is not None:
        found.add(node.word)
    if i == len(swipe):
        return
    child = node.children.get(swipe[i])
    if child is not None:
        search(child, i + 1)              # take the letter
    search(node, i + 1)                   # skip the letter
```

Write this first if it is the one you can write without errors. The set `seen` matters, because the same pair of node and index can be reached in many ways. With it, the search has at most $(T+1)(n+1)$ states, so it costs $O(nT)$. Without it, the swipe `aaaaaa` and the word `aaa` already give 20 different paths to one word. The recursion is as deep as the swipe is long, so Python's default limit of about 1000 calls matters for a long input.

**Why the earliest match is enough:** Suppose some choice of indexes $p_1 < p_2 < \dots < p_m$ spells a word. Let $g_1, g_2, \dots$ be the earliest matches.

- At the first letter, $g_1 \le p_1$, because $g_1$ is the earliest.
- If $g_i \le p_i$, then $p_{i+1}$ comes after $g_i$, so it is an allowed match. The earliest one therefore satisfies $g_{i+1} \le p_{i+1}$.

The walk never gets stuck when a valid choice exists. So it needs no skip branch, and every trie node is reached at most once with one index.

**Why it is optimal:** Take one word that is equal to the swipe. The word fits, but it stops fitting if any single letter of the word or of the swipe changes. A correct method must therefore read all letters of both inputs in this case. My bound is above that input size only by the factor $\log n$ for the binary search and by the sort of the found words. For a fixed alphabet of 26 letters, a table with the next index of every letter removes the factor $\log n$ and costs $26n$ entries.

**Complexity:**

| Step | Time | Space |
|---|---|---|
| Build the trie | $O(S)$ expected | $O(S)$ |
| One swipe | $O(n + T \log n + F \log F)$ expected | $O(n + T)$ |
| Take-or-skip search with `seen` | $O(nT)$ expected | $O(nT)$ |
| Two pointers for each word | $O(Wn)$ | $O(1)$ besides the result |

The times are expected times, because the code uses hash maps. The term $F \log F$ comes from putting the found words back into list order.

**Variants:**

1. **Many swipes, one word list:** `SwipeDictionary` builds the trie once. Each later swipe pays only for the second row of the table. A swipe that misses the first letters drops most of the trie at once.

**Follow-ups:**

1. **How does `gokgle` give `google`?** With the base rule, the word needs `o` twice, and the swipe has one `o` at index 1. So the match fails at the second `o`. I change the rule so that the next allowed index is the matched index itself, and not one after it. Only an equal letter can match at the same index, so only doubled letters profit.
   - The indexes for `google` are now 0, 1, 1, 3, 4 and 5. The letter `k` at index 2 is skipped.
   - In the code this is one number, `gap`, which is 0 or 1. The proof above still holds with $\le$ in place of $<$.
   - In the take-or-skip search, a taken letter may also move down through further children with the same letter.
   - The price is more matches. The swipe `to` now also gives `too`.
2. **Thread safety:** I do not store results in a field of the object. Two calls would then write into the same list. Each call builds its own list and returns it. The trie is shared, but nothing changes it after the constructor, so reading it from several threads is safe. If words can be added later, I would build a new dictionary and swap one reference.
3. **Downside of the approach:** The interviewer wanted to hear that the same word can be found more than once. An answer about wrong matches missed the point. In the take-or-skip search, different skip choices lead to the same word. A set of found words hides the repeats, and `seen` also avoids the repeated work. In the earliest-match walk, a node is entered only from its one parent and only once, so no word is reported twice.
4. **Which word comes first?** All results fit the letters, so I need more signals. I would use how common the word is, how well it fits the words before it, and how close the finger path is to the straight lines between its letters. Longer words that explain more of the swipe are also better candidates.
5. **Finger starts and ends on the word:** For words of two or more letters, I add two checks. The first letter of the word must equal the first swiped letter, and the last letter must equal the last swiped letter. At the root, this leaves only one child to follow. The source's example does not obey this rule, so I ask before I use it.

**Pitfalls:**

- Claiming that the skip rule handles `google` without tracing it. Trace `gokgle` by hand first.
- Keeping results in a field such as `self.found_words`.
- Starting the next search at the matched index in the base rule. Then the swipe `a` spells `aa`.
- Stopping at the first word end. The swipe `cart` must give both `car` and `cart`.
- Treating the words as substrings. The letters need not be next to each other in the swipe.
- Forgetting that `tac` does not spell `cat`, because the order counts.

**How to say it in the interview:**

1. "The input is the string of touched letters and a list of words. A word fits if its letters appear in order, with extra letters allowed."
2. "For one swipe, I could scan the swipe once per word. With a fixed dictionary, I build a trie so that shared prefixes are checked once."
3. "At each swiped letter I either take it or skip it. I remember which pairs of trie node and index I have seen."
4. "I can drop the skip branch, because the earliest match always leaves the most letters for the rest."
5. "Let me trace `cxsasert`. The word `cat` uses indexes 0, 3 and 7, and `sat` uses 2, 3 and 7. `insert` fails, because there is no `i`."
6. "For `google`, one swiped `o` must serve twice, so I allow the same index again for an equal letter."

**Time plan:** The page says that this interviewer asks for reasons every few lines, so coding time runs short and the follow-up may be only a discussion. Hints on the take-or-skip step cost the most. Practice the core walk until you can write it without hints, and then spend the remaining time on doubled letters.

**Related entries:** g115 covers building a trie and searching by prefix.
