# m067: Solution

**Clarifying questions:**

- Do you want a yes or no answer, one split, or every split? The report is unclear here, and the answer changes the cost a lot.
- May a word be used more than once? The source says yes.
- Can the string or a word be empty? I return no split for an empty string, and I reject an empty word.
- Is matching case-sensitive, and which characters can appear? I match characters exactly.
- How long are the words compared with the string? The source caps words at 20 characters and the string at 300.

**Brute force:** Start at position 0, try every word that matches there, and recurse on the rest. The same suffix is solved again each time a different split reaches it. A string of length $n$ has $n - 1$ gaps, and each gap is cut or not cut, so there are up to $2^{n-1}$ splits. Building or checking one split costs $O(n)$ characters, so checking every split costs $O(n \cdot 2^n)$. This matches the bound in the candidate's account, which describes a backtracking solution.

**Optimal approach:** The key insight is that only the position matters. Once the first $e$ characters are covered, the rest of the work does not depend on which words covered them.

1. Let `reachable[e]` mean that the first $e$ characters can be split. Set `reachable[0]` to true, because nothing has to be covered yet.
2. For each end $e$ from 1 to $n$, look back by each distinct word length. The prefix is reachable when some earlier `start` is reachable and `s[start:e]` is in the word set.
3. The answer is `reachable[n]`.

On `"catsandog"`, the reachable positions are 0, 3 (`cat`), 4 (`cats`) and 7 (`cat` + `sand`, or `cats` + `and`). The last two characters are `og`, and no word that ends at position 9 starts at a reachable position. The answer is false, which agrees with the source.

**Why it is optimal:** The table is correct by induction on $e$. Any split of the first $e$ characters has a last word, and the text before that word is a shorter prefix that also splits. The loop tries every possible length for that last word.

For a lower bound in $n$, take a string of $n$ letters `a` and the word list `["a"]`. Changing any one character changes the answer from true to false, so a correct algorithm must read all $n$ characters in this case. With word length capped by a constant such as 20, our running time is linear in $n$ once the word set exists, so it matches this bound up to a constant. I do not claim that the dependence on word length is the best possible.

**Complexity:** Let $L$ be the longest word length, $m = \min(n, L)$, and $W$ the total number of characters in the word list.

- **Time:** Building the set costs $O(W)$. Each end looks at up to $m$ starts, which gives $O(nm)$ set lookups. Each lookup copies and hashes up to $m$ characters, so the character work is $O(nm^2)$, in the usual expected sense for a hash set.
- **Space:** The table and the word set take $O(n + W)$.
- **Note on the source:** The source quotes $O(n^2)$ time and $O(n)$ space. That time counts each lookup as one step, and that space leaves out the word set.

**Variants:**

1. **Every split (`all_segmentations`):** First work from right to left, and for each start keep only the ends that match a word and can still finish. Then walk these choices with a stack and undo each piece on the way back. Every branch now leads to at least one answer. With $K$ splits, the walk costs $O(nK)$ after the $O(nm^2)$ preparation, and the kept ends use $O(nm)$ space. The output alone holds $nK$ characters, so the walk is proportional to the output size.
2. **One split (`one_segmentation`):** Follow the first kept end from each position. No step can fail, because every kept end can finish.
3. **Count (`count_segmentations`):** Replace true or false with a sum, so `ways[start]` is the sum of `ways[end]` over the kept ends. The base value `ways[n]` is 1. This takes $O(nm)$ additions after the preparation. Python integers grow as needed, but a 64-bit counter can overflow.

**Follow-ups:**

1. **Character cost:** The slicing version costs $O(nm^2)$ character steps. A trie, which is a tree that stores the words letter by letter, removes one factor. From each reachable start, walk the trie along the string and mark every end where a word finishes. Each start then costs $O(m)$, so the total is $O(nm)$ after $O(W)$ to build the trie. For $L = 20$ in Python, the set version is shorter to write, and I would measure before I switch.
2. **Many strings, one dictionary:** Build the word set and the list of lengths once, or build the trie once, and keep it in an object. Each query then pays only for its own string. The structure is read-only after it is built, so many workers can share it.
3. **Size of the output:** If every length is in the list and all letters are equal, there are $2^{n-1}$ splits. I would return the count first, or a generator that yields splits one at a time, or a page with a limit. The right-to-left table also returns an empty result fast when no split exists.
4. **Each word at most once:** Position alone is no longer enough, because the words already used now matter. The state becomes the position plus the set of used words, so the table can grow exponentially with the number of words. For a small list I would memoize on that pair. I would first remove words that do not occur in the string.
5. **Streaming:** The forward table already works this way. Keep the last $L$ characters and the last $L$ reachable flags. When a character arrives, test each word length and report the new flag. Memory is $O(L + W)$ for a stream of any length.

**Pitfalls:**

- A greedy choice fails. Taking the longest word first breaks `"abcd"` with `["abc", "ab", "cd"]`. Taking the shortest first breaks `"abcd"` with `["ab", "abc", "d"]`.
- Plain recursion without a memo is exponential on inputs such as many `a` letters followed by one `b`.
- The candidate reported an index mistake of `i + 1` where `i` was right. The report does not show the code. Here the safe rule is to use half-open ranges, so the piece is `s[start:end]` and the next piece starts at `end`.
- The candidate also left a factor out of the first running-time estimate, and later gave $n \cdot 2^n$ as the right bound. The extra $n$ is the cost of building or checking each split.
- The table needs $n + 1$ entries, because position $n$ is a real state.
- An empty word would match everywhere and never move forward, so recursion on it would not end.
- The usual table returns true for an empty string. The problem asks for one or more pieces, so this code handles that case separately.
- Listing every split only to answer yes or no does exponential work for a one-bit answer.
- Recursion on a long string can pass Python's default limit of 1000 calls, so the code uses a loop and a stack.

**How to say it in the interview:**

1. "First I want to confirm the output. Do you need yes or no, or all the splits? I will start with yes or no."
2. "The direct approach tries every matching word and recurses. It can cost about n times two to the n, because it solves the same suffix many times."
3. "Only the position matters, so I store one flag per prefix. A prefix works if a shorter prefix works and the text between them is a word."
4. "I look back only by lengths that exist in the dictionary. That gives n times L lookups, and each lookup copies up to L characters."
5. "I will trace `catsandog`. Positions 3, 4 and 7 are reachable, position 9 is not, so the answer is false."
6. "If you want every split, I first mark the positions that can finish, and then I backtrack only through those, so no branch is wasted."
