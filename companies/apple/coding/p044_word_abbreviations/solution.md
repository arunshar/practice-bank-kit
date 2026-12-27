# Solution p044: Shortest unique word abbreviations (LC 527)

**Clarifying questions:**

- Are all words distinct? Two equal words could never get different abbreviations.
- When words collide, does each of them grow its prefix? The rule says yes, so I may not leave one of them at its short form.
- If the abbreviation has the same length as the word, do I keep the word? The rule says "not shorter", so yes.
- Can words contain digits or uppercase letters? Digits would make an output such as `a2b` ambiguous.
- How many words are there, and how long are they? This decides whether the simulation is good enough.

**Brute force:** Follow the rules directly. Build every abbreviation, count equal ones, grow the prefix of each word in a tie, and repeat. Let $S$ be the total number of letters and $L$ the longest word. One round costs $O(S)$ and there are at most $L$ rounds, so the time is $O(S \cdot L)$. The test file uses this version to check the fast one.

**Optimal approach:** Two words can collide only if they have the same length, the same first letter and the same last letter. The words can therefore be split into groups by these three values, and each group is solved alone.

Inside a group, the hidden count and the last letter agree whenever the prefix lengths agree. Two words then collide at prefix length $p$ exactly when their first $p$ letters are equal. This is the key insight: each word needs the shortest prefix that no other word in its group shares.

1. Build one trie per group. Its root stands for the shared first letter. Each node counts the words that pass through it.
2. For each word, walk down from the root. Stop at the first node whose count is 1, because no other word has that prefix.
3. Stop earlier and return the word when fewer than two letters would be hidden.

Step 3 follows from lengths. Hiding $h$ letters replaces $h$ characters with the digits of $h$. For $h = 1$ nothing is saved, and for every $h \ge 2$ the number of digits is smaller than $h$.

The shortest prefix also gives the shortest result. One more prefix letter adds one character and removes at most one digit, so the total length never goes down as the prefix grows. It can stay equal, as with `a10l` and `ab9l`, and the rule then keeps the shorter prefix.

Two different words also get different outputs. The input has no digits, so an abbreviation splits in only one way into prefix, count and last letter. Equal outputs would mean the same group and the same prefix, and step 2 rules that out. A kept word has no digits, so it cannot equal an abbreviation.

**Why it is optimal:** Take two words of the same length that differ only in the second letter from the end. Both words must be returned whole, so the correct output depends on every letter of both. A program that skips a letter would give the same output after that letter changes, and that output would be wrong. Inputs of this kind therefore need $\Omega(S)$ letter reads. The trie does $O(S)$ expected work on every input, so no method has a better worst-case order of growth.

**Complexity:** Building the tries takes $O(S)$ expected time, because each letter costs one dictionary step. The walks and the output slices also add up to $O(S)$. Memory is $O(S)$ nodes in the worst case.

There is a lighter choice that uses sorting. Sort each group, and compare each word with its two neighbors. The needed prefix is one letter longer than the larger common prefix. Neighbors are enough because if $a \le b \le c$ in sorted order, every prefix that $a$ and $c$ share is also a prefix of $b$. Sorting costs $O(S \log n)$ letter comparisons in the worst case for $n$ words. It stores only $O(n)$ extra references and numbers. It is a good choice when Python's node objects take too much memory.

**Variants:**

- **Live list (mine):** `LiveAbbreviator` keeps the tries between calls. `add` and `abbreviation` each take $O(L)$ expected time for a word of length $L$. `abbreviate_words` adds all words first and then asks for each one, so both parts share the same code.

**Follow-ups:** All four are mine, because the report gives none.

1. **How many earlier words can change?** At most one can change. An earlier word changes only if the new word has that word's current unique prefix. That prefix is a node with count 1 on the new word's path. If two earlier words both had such nodes on that one path, the deeper node would lie below the higher one. The higher node would then hold both words, and its count would be at least 2. A randomized test also checks this. A service could therefore send one update per added word.
2. **What if the list does not fit on one machine?** Partition the words by length, first letter and last letter, because the groups never interact. Sort each group with an external sort, and then make one pass that compares neighbors. A very large group can be sorted across machines by ranges. Each machine then needs only the last word of the range before it and the first word of the range after it.
3. **How do you turn an abbreviation back into its word?** Build a dictionary from each output to its word in the same pass. The outputs are distinct, so the lookup has one answer. The abbreviation alone is not enough, because the hidden letters are lost. In the live version, an older abbreviation can become out of date, so store a version with it or send the update from follow-up 1.
4. **What if only distinct outputs with the smallest total length are needed?** That is a different problem. For `intension` and `intrusion`, one word may keep `i7n`, and only the other needs a longer form. Within a group, each word picks one of its prefixes or itself, and no two picks may be equal. This is a minimum-cost matching between words and possible outputs. The outputs are also harder to read, because `i7n` would fit both words. I would confirm that the interviewer wants this before I solve it.

**Pitfalls:**

- Growing only one word of a tie breaks the rule. Both words must grow.
- Grouping by length alone is correct only if the last letter is also checked later. Otherwise `abcde` and `abcdf` seem to collide.
- Testing "hidden count is at least 1" gives `c1t` for `cat`, which is not shorter.
- The hidden count can have several digits, so do not assume that it takes one character.
- A recursive trie walk fails on long words, because Python stops at about 1000 nested calls. The code uses loops.
- Comparing all pairs in a group costs $O(n \cdot S)$ when all words fall into one group.

**How to say it in the interview:**

1. "I will confirm the rules first: the words are distinct, every word in a tie grows, and I keep the word when nothing is saved."
2. "The direct method simulates the rounds. It is correct, and it costs about total letters times the longest word."
3. "Only words with the same length, first letter and last letter can collide, so I group by these."
4. "Inside a group, a word needs the shortest prefix that nobody else has. A trie with counts gives that at the first node with count one."
5. "I will code it with loops and then trace `intension` and `intrusion`. They share `int`, so they need four letters and become `inte4n` and `intr4n`."
6. "Time and memory are linear in the total letters. If memory matters, I would sort each group and compare neighbors."
