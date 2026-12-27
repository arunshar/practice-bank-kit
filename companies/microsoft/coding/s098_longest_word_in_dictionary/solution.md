# s098 solution: Longest word in dictionary

Notation: $n$ is the number of words, $S$ is the total number of characters in all words, and $L$ is the length of the longest word.

**Clarifying questions:**

- Does "longest word" mean a word built one character at a time from other words in the list, or a word that is a subsequence of a given string? Two common problems share almost the same title.
- Can a new character go only at the end, or at any position?
- Which word wins a tie on length?
- What should I return when no word qualifies?
- Can the list hold duplicates, empty strings or upper case letters?

**Brute force:** For each word, check whether each of its prefixes is in the list with a linear scan. A word of length $L$ has $L$ prefixes, and each scan compares up to $n$ words. This costs $O(n^2 L^2)$ time in the worst case. A hash set removes the scan. The cost is then $O(nL^2)$, because slicing and hashing all prefixes of one word costs $O(L^2)$.

**Optimal approach:** A word is buildable exactly when the word without its last character is buildable. That one check replaces the check of every prefix, as long as shorter words are settled first.

1. Remove duplicates and group the words by length.
2. Start with a level that holds only the empty string.
3. For length 1, 2, 3 and so on, keep each word of that length whose first `len - 1` characters are in the previous level.
4. Stop when a level is empty. No longer word can be buildable, because it would need a buildable prefix of this length.
5. Return the smallest word of the last non-empty level. If no word was ever kept, that level holds only the empty string, so the result is `""`.

**Why it is optimal:** The method reads each character a constant number of times on average, so it takes $O(S)$ expected time. Some inputs force any correct algorithm to read all $S$ characters. Take the list `a`, `aa`, and so on up to $k$ letters, where the answer is the word with $k$ letters. Suppose an algorithm skips one character of the word with $i$ letters. An adversary changes that character to `b`. The word with $i$ letters is now missing, so the word with $k$ letters is no longer buildable and the answer changes. The algorithm cannot see the change, so it is wrong on one of the two lists. The worst case is therefore $\Omega(S)$, which matches.

**Complexity:**

- Time is $O(S)$ expected. Slicing, hashing and comparing a word all cost at most its length. The word "expected" is there because hash sets have bad worst cases.
- Space is $O(S)$ in the worst case for the set, the groups and the slices.
- Sorting the whole list first is a common shorter answer. It works too, and it adds the cost of the sort.

**Variants:**

1. **Subsequence reading:** Walk through `source` with one pointer into the word, and move the pointer on each match. Matching a character at its earliest place is safe, because it leaves the most text for the rest. Keep the best word so far, and skip the walk for any word that could not beat it. The cost is $O(n \cdot |source| + S)$ time in the worst case.
2. **Words arrive one at a time:** Keep the set of buildable words. If the prefix of a new word is not buildable yet, store the word in a waiting list under that prefix. When a word becomes buildable, release the words that wait for it, and repeat with a stack. Each word is stored once and released at most once, so all calls together cost $O(S)$ expected time. One call can still be slow when it releases a long chain.

**Follow-ups:**

1. **Return every step:** The steps are the prefixes of the answer, so return `[word[:i] for i in range(1, len(word) + 1)]`. No parent links are needed, because each word has only one possible parent.
2. **Insert at any position:** A word of length $m$ now has up to $m$ possible parents, one for each deleted character. Process words by length, and call a word buildable when any parent is buildable. The cost becomes $O(\sum m^2)$ expected time, since each parent string costs $O(m)$ to make. The answer no longer shows its own steps, so store one parent for each word.
3. **Another data structure:** The main alternative to the hash set is a trie, which is a tree of characters. It also takes time linear in $S$ when child lookup is constant. You walk only through nodes that end a word. It shares common prefixes, and it helps when the same list must also answer prefix queries. In Python, a node object usually needs more memory than the characters it saves, so I start with the set.
4. **One long source and many words:** Store the sorted positions of each character of `source` once. For each word, use binary search to find the next position after the last match. A word of length $m$ then costs $O(m \log |source|)$ and does not walk the whole string.
5. **List larger than memory:** Sort the words on disk in dictionary order. Every word then comes after all of its prefixes. Read the file once and keep a stack of the buildable prefixes of the current word. Pop until the top is a prefix of the new word, and push the word when the top is exactly one character shorter. The empty string stays at the bottom of the stack. Replace the best word only when a pushed word is strictly longer, because the file order already puts the smaller word of a tie first. The stack holds one chain, so the scan needs little memory.

**Pitfalls:**

- Checking only that `word[:-1]` is in the list is wrong. It must be buildable. With `["ab", "abc"]`, the word `abc` has its prefix `ab` in the list, yet nothing starts the chain.
- An empty string in the input must not count as a word. It also must not hide the case with no answer.
- Sorting by length in descending order and then reversing also reverses the tie rule. Compare length first, and compare the strings only on a tie.
- A recursive walk over a trie can hit the recursion limit of Python on a long word. The code here uses loops.
- A bare string passed as `words` would be read as a list of letters. The code raises `ValueError`.

**How to say it in the interview:**

1. "I want to confirm the task. A word counts when all of its prefixes are in the list, and ties go to the first word in dictionary order."
2. "The direct method checks every prefix of every word, which costs the square of the word length."
3. "A word is buildable exactly when it is one character longer than a buildable word. So I process words by length and keep one level of buildable words at a time."
4. "I stop at the first empty level and return the smallest word of the level before it."
5. "This is linear in the total number of characters on average, and some inputs force you to read them all."
6. "I will test a tie, a gap in the middle, a missing first letter and an empty list."
