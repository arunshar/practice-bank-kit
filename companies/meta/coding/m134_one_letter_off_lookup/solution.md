# m134: Solution

**Source notes:** The source tags this problem as hash table, string and design, and names LeetCode 676 (Implement Magic Dictionary) as similar. The source gave no hint and no solution, so the approach below is mine.

**Clarifying questions:**

- Does a query that is itself a dictionary word count? Only another word at one differing position counts.
- Which characters can appear, and does case matter? This solution accepts any character and keeps case.
- Can the dictionary hold the same word twice? Here it is kept once.
- Is the dictionary fixed, or do words arrive between queries?
- How many queries are there compared with words? Many queries justify work done once up front.

**Brute force:** For each query, compare it with every word of the same length. Count the differing positions and stop at two. One query costs $O(nL)$, and all queries cost $O(qnL)$, where $L$ is the word length. At the limits this is $10^4 \cdot 10^4 \cdot 20 = 2 \cdot 10^9$ character comparisons in the worst case.

**Optimal approach:** Cut one position out of a word and keep the text before it and the text after it. Two words of equal length differ at most at position $i$ exactly when they leave the same pair after cutting $i$. So the program stores, for each pair, the set of characters that some word had in the gap. For a query, it tries every position. The answer is `True` when the set for that pair holds a character other than the query's own character.

The character set handles the tricky case. Suppose the query is `hello` and the dictionary holds only `hello`. Every pair is found, but each set holds only the query's own character, so the answer is `False`. Adding `hallo` puts `a` next to `e` in one set, and the answer becomes `True`.

**Why it is optimal:** A query must read all $L$ characters in the worst case. Take the single word `b` followed by $L-1$ copies of `a`, and query $L$ copies of `a`. The answer is `True`. If a program skipped position 0, we could change that character to `b` and the answer would become `False`. If it skipped a later position, we could change that character to `c` and the answer would again become `False`. So every query needs $\Omega(L)$ time. The version above takes $O(L^2)$, because it builds $L$ strings of length up to $L$. That is 400 character copies at $L = 20$. `CompactFuzzyDictionary` reaches expected $O(L)$, as the second follow-up explains.

**Complexity:**

| Version | Build | One query | Space |
|---|---|---|---|
| Compare every word | none | $O(nL)$ | $O(1)$ extra (this code copies the list to check it, so $O(n)$) |
| Cut one position (`FuzzyDictionary`) | $O(nL^2)$ | $O(L^2)$ | $O(nL^2)$ |
| Node pairs (`CompactFuzzyDictionary`) | $O(nL)$ expected | $O(L)$ expected | $O(nL)$ |

The bounds for the last two rows rely on hash tables with expected constant time per step. Hashing a string key also costs time in proportion to its length.

**Variants:**

- **List the words:** For each position, rebuild a word from the pair and each other character in the set. A word differs at one position only, so it appears once. Sort the result. The cost is $O(L^2)$ plus the cost of building and sorting the output.
- **Changing dictionary:** `add` inserts the $L$ pairs. `remove` takes the character out of each set and deletes empty sets. Only one word can contribute a given character to a given pair, so no counter is needed. Ignoring a repeated `add` keeps this true.
- **One edit:** A change is the base query. A shorter word is found by deleting each character of the query and looking the result up. A longer word is found by looking up the pair `(query[:i], query[i:])` for each $i$, because cutting one character out of that word leaves exactly this pair.
- **Exactly k positions:** Cutting $k$ positions would need about $\binom{L}{k}$ keys per word. `ExactDistanceDictionary` walks a prefix tree instead and counts wrong characters on each path. It drops a path when the count passes $k$, or when too few positions remain to reach $k$. The worst case visits the whole tree, which is $O(nL)$. The walk uses its own stack, so long words do not hit Python's recursion limit.

**Follow-ups:**

1. **Faster queries and cost:** The simple version pays $O(nL)$ per query. Storing each word with one position cut out costs $O(nL^2)$ once, and then a query costs $O(L^2)$. The query cost no longer depends on $n$.
2. **Very long words:** Build one prefix tree over the words and a second one over the reversed words, and give every node a number. The text before position $i$ is then one number, and the text after it is another. A query walks each tree once and makes $L$ lookups of number pairs, so it takes expected $O(L)$ time. A rolling hash is another choice, but it can collide, so each hit needs a check.
3. **Small alphabet:** Change each position of the query to every other character and look the result up in a set of words. With alphabet size $\sigma$, one query builds about $\sigma L$ strings and costs $O(\sigma L^2)$. The set needs only $O(nL)$ space, so this trades query time for memory.
4. **More than one machine:** Words of different lengths never match, so length is a first split, although the sizes may be uneven. A better split routes each pair by its hash. Each word is then sent to up to $L$ shards, and each query asks up to $L$ shards in parallel. Cache the answers to frequent queries.
5. **Concurrent updates:** One `add` changes many sets, so a reader could see half of a word. A reader-writer lock is the simple fix. When updates are rare, build a new index aside and swap one reference, and keep a small locked index for the newest words.

**Pitfalls:**

- Returning `True` because the query itself matched all of its own pairs. Check for a different character in the gap.
- Counting a repeated word twice. A version that keeps counts and subtracts one for the query then gives a wrong `True`.
- Using a marker such as `*` for the gap when words may contain `*`. The word `*ab` cut at position 1 and the word `a*b` cut at position 0 both give `**b`. A pair of strings avoids this.
- Forgetting that words of different lengths never qualify. The pair keys enforce this, because their total length is fixed by the word.
- Stating $O(L)$ per query for the version that slices strings.

**How to say it in the interview:**

1. "I will restate the rule. The lengths are equal and exactly one position differs, so an exact match alone is `False`."
2. "The simple version compares the query with every word, which costs $O(nL)$ per query, about $2 \cdot 10^9$ steps in total here."
3. "Queries should not depend on $n$. I will cut one position out of each word and store which characters appeared there."
4. "A query is `True` when some gap holds a character other than its own. I will test this with `hello` alone, and then with `hello` and `hallo`."
5. "The build costs $O(nL^2)$ and a query costs $O(L^2)$. With $L \le 20$ that is small."
6. "For long words I would number the prefixes and suffixes, which gives expected $O(L)$ per query."
