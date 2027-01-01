# s036: Solution

**Clarifying questions:**

- When several sentences are possible, may I return any one of them? The source does not say. I return the one with the shortest first word, then the shortest second word, and so on.
- Does "meaningful" mean anything beyond "every piece is in the dictionary"? I assume it does not, and I offer a scored version as an extension.
- May a word be used more than once? I assume yes.
- What should empty text return? I return an empty string, because `None` should mean only that no sentence exists.
- Is matching case-sensitive, and how long is the longest word? I match characters exactly.

**Brute force:** Start at position 0, try every word that matches there, and recurse on the rest. A text of length $n$ has $n - 1$ gaps, and each gap either gets a space or does not. There are up to $2^{n-1}$ placements, and checking one costs $O(n)$ characters, so the total is $O(n \cdot 2^n)$. The waste comes from solving the same suffix again each time a different choice reaches it.

**Optimal approach:** The key insight is that only the position matters. The part of the text after position $i$ can be finished or not, and the words used before $i$ do not change that.

1. Let `can_finish[i]` mean that the text from position $i$ to the end can be split into words. Set `can_finish[n]` to true, because nothing is left there.
2. Walk $i$ from $n - 1$ down to 0. For each word length, look at `text[i:end]`. The choice is good when that piece is a word and `can_finish[end]` is true.
3. Remember where the good word ends. The base problem needs only one end per position. The code keeps all good ends, because the variants use them.
4. If no word starts a finish at position 0, return `None`. Otherwise jump from 0 along the first stored ends and join the pieces with spaces.

Here is the trace for `"abcd"` with the words `abc`, `ab` and `cd`.

| Position | Rest of the text | Good word | Stored end |
|---|---|---|---|
| 3 | `d` | none | none |
| 2 | `cd` | `cd` | 4 |
| 1 | `bcd` | none | none |
| 0 | `abcd` | `ab` | 2 |

The word `abc` also matches at position 0, but position 3 cannot be finished, so it is dropped. The jumps go 0, 2, 4, and the result is `"ab cd"`.

Working from the right pays off when the answer is built. Every stored end is known to finish, so the forward walk never has to back up.

**Why it is optimal:** The table is correct by induction from the right. Any split of `text[i:]` has a first word, and the rest after it is a shorter suffix that also splits. The loop tries every length that a word can have, so it finds a split whenever one exists.

For a lower bound in $n$, take a text of $n$ letters `a` and the word list `["a"]`. Changing any one character to `b` changes the answer to `None`, so a correct algorithm must read all $n$ characters in this case. When the longest word has a fixed maximum length, the running time below is linear in $n$, so it matches this bound up to a constant. I do not claim that the dependence on word length is the best possible, and follow-up 2 improves it.

**Complexity:** Let $W$ be the longest word length, $m = \min(n, W)$, and $D$ the total number of characters in the word list.

- **Time:** Preparing the word set costs $O(D)$. Each position tries at most $m$ lengths, which gives $O(nm)$ lookups. Each lookup copies and hashes up to $m$ characters, so the total is $O(nm^2 + D)$, in the usual expected sense for a hash set. This agrees with the $O(nW^2)$ in the source.
- **Space:** The base problem needs $O(n)$ for the table plus $O(D)$ for the word set. The shared helper keeps every good end, which takes up to $O(nm)$. In an interview, store a single `next_end` per position when only one sentence is wanted.

**Variants:**

1. **Every sentence (`all_sentences`):** Walk the good ends with a stack and undo each word on the way back. Every branch leads to at least one answer. With $K$ sentences, the walk costs $O(nK)$ after the preparation. The output itself holds between $nK$ and $2nK$ characters, so the walk is proportional to the output size. The source suggests a memo from each suffix to its list of sentences, which also works. Fill that memo top-down from position 0. A bottom-up fill of `"b" + "a" * n` with the words `a` and `aa` would build exponentially many suffix sentences, although the answer is empty.
2. **Count (`count_sentences`):** Replace the flag with a sum, so `ways[i]` adds up `ways[end]` over the good ends, and `ways[n]` is 1. This takes $O(nm)$ additions after the preparation. Python integers grow as needed, but a 64-bit counter can overflow.
3. **Best score (`best_sentence`):** Store the largest total score for each suffix and the end that gives it. The best sentence from $i$ is one word plus the best finish of the rest, because the total is a plain sum. The cost stays at $O(nm^2 + D)$ when one addition counts as a constant step. Start the table at the integer 0, because a floating-point 0.0 would round integer totals above $2^{53}$.

**Follow-ups:**

1. **Complexity for one sentence and for all of them:** One sentence costs $O(nW^2)$ with hashing, or $O(nW)$ with a trie. All sentences add a cost that depends on the output. With the text `a` repeated $n$ times and every length in the list, there are $2^{n-1}$ sentences, so no method can list them in polynomial time. I would return the count first, or a generator that yields one sentence at a time.
2. **Fixed list, many texts:** Build the word set and the lengths once and reuse them. A trie is a tree that stores words letter by letter, and it removes one factor of $W$. From each position, walk the trie along the text and test `can_finish` at every word end. That costs $O(W)$ per position with no slicing. The structure does not change after it is built, so many workers can share it.
3. **The most likely sentence:** Give each word the log of its probability in real text and maximize the sum, which is what `best_sentence` does. Single-word scores ignore context. Scoring pairs of words is better, but the state must then hold the last word as well as the position. A larger language model could rerank the top few candidates.
4. **Words missing from the list:** The strict contract returns `None`. A more useful tool would let any piece count as an unknown word with a penalty that grows with its length, and then maximize the total score. Known words win where they fit, and a name survives as one unknown piece.
5. **Streaming:** Turn the table around, so a flag says whether the first $e$ characters can be split. A new flag depends only on the last $W$ characters and flags, so a yes or no per character needs $O(W)$ memory beyond the word list. Words can be printed early once every way forward passes through the same position. If all of the last $W$ flags are false, no later text can fix the sentence, and I can report failure at once.

**Pitfalls:**

- A greedy choice fails. Longest first breaks `"abcd"` with `["abc", "ab", "cd"]`, and shortest first breaks it with `["ab", "abc", "d"]`.
- Returning `True` or a list of words misses the contract. The result is one string or `None`.
- Testing the result with `if not sentence` confuses `""` with `None`. Use `is None`.
- With the words `a` and `aa`, plain recursion without a memo is exponential on many `a` letters followed by one `b`.
- The table needs $n + 1$ entries, because position $n$ is a real state.
- An empty word matches everywhere and never moves forward.
- Building a sentence string for every suffix copies up to $O(n^2)$ characters. Storing one end per position avoids that.
- Recursion on a long text can pass Python's default limit of 1000 calls, so the code uses loops and a stack.

**How to say it in the interview:**

1. "I will return one valid sentence, or `None`. If several exist, I will take the shortest first word unless you prefer another rule."
2. "The direct approach tries every matching word and recurses. It is exponential, because it solves the same suffix many times."
3. "Only the position matters, so I store for each position whether the rest can be finished, and where the next word ends. I fill this from the right."
4. "Then I jump from position 0 along the stored ends and join the pieces. I never back up, because each stored end is known to finish."
5. "I try lengths only up to the longest word W. That is n times W lookups, and hashing each slice makes it n times W squared."
6. "If you want every sentence, the output can be exponential, so the cost depends on the output size."

**Time plan:** The report says that each round in this loop was about half coding and half system design, with short ML questions in between. Aim to finish the base problem quickly and offer the variants only if asked.
